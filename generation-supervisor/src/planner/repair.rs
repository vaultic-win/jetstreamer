//! Estimate time to a repair decision separately from any executing
//! diagnostic. Waiting for a release or review does not occupy a lane.
use super::*;

#[derive(Clone, Copy)]
pub(super) struct Wait {
    pub seconds: i64,
    pub basis: &'static str,
    pub delivery: bool,
    // Peer durations span the whole open ticket. An agent's estimate
    // instead prices the work still needed after the diagnostic.
    pub includes_diagnostic: bool,
}

impl Wait {
    pub(super) fn ready_in(self, diagnostic: i64) -> i64 {
        if self.includes_diagnostic {
            self.seconds.max(diagnostic)
        } else {
            self.seconds + diagnostic
        }
    }
}

#[derive(Deserialize)]
struct Request {
    id: String,
    epoch: u64,
    attempt: u64,
    class: String,
    failed_phase: Phase,
    created: i64,
}

impl Request {
    fn matches(&self, id: &str, epoch: u64, attempt: u64, at: i64) -> bool {
        self.id == id
            && self.epoch == epoch
            && self.attempt == attempt
            && (1..=at).contains(&self.created)
    }
}

// Look only at recent decisions, and only those with a matching retained
// ticket. A refusal or an escalation does not measure time to a retry.
fn history(c: &Connection, at: i64) -> Result<Vec<(Request, i64)>> {
    let mut events = c.prepare(
        "SELECT at,epoch,data FROM events
         WHERE seq > (SELECT max(seq)-8192 FROM events) AND kind='repair_result'
         AND at<=? AND epoch IS NOT NULL ORDER BY seq",
    )?;
    let mut tickets =
        c.prepare("SELECT request FROM tickets WHERE id=? AND epoch=? AND result=?")?;
    let mut times = Vec::new();
    let mut rows = events.query([at])?;
    while let Some(row) = rows.next()? {
        let closed: i64 = row.get(0)?;
        let epoch: u64 = row.get(1)?;
        let raw: String = row.get(2)?;
        if let Ok(outcome) = serde_json::from_str::<crate::repair::Outcome>(&raw)
            && outcome.retry
            && outcome.epoch == epoch
            && let Some(request) = tickets
                .query_row(params![outcome.ticket, epoch, raw], |r| {
                    r.get::<_, String>(0)
                })
                .optional()?
            && let Ok(t) = serde_json::from_str::<Request>(&request)
            && t.matches(&outcome.ticket, epoch, outcome.attempt, closed)
            && closed > t.created
        {
            times.push((t, closed));
        }
    }
    Ok(times)
}

fn fallback(prior: i64, age: i64, current: Option<&Request>, history: &[(Request, i64)]) -> Wait {
    let mut peers = BTreeMap::new();
    if let Some(ticket) = current {
        for (t, end) in history {
            if t.class == ticket.class && t.failed_phase == ticket.failed_phase {
                let duration = end - t.created;
                peers.insert(t.epoch, duration);
            }
        }
    }
    // Condition on being unfinished at this age. Once comparable runs
    // are exhausted, an overdue incident still needs time for a decision.
    let mut remaining: Vec<_> = peers.into_values().filter(|&s| s > age).collect();
    if remaining.len() >= 3 {
        remaining.sort_unstable();
        return Wait {
            seconds: (remaining[remaining.len() / 2] - age).min(315_360_000),
            basis: "Repair estimate from comparable retry decisions",
            delivery: false,
            includes_diagnostic: true,
        };
    }
    // A ticket still waiting after days of investigation is unlikely to
    // clear on the same horizon as a fresh retry. In the absence of a
    // current estimate or surviving peers, allow a quarter of its age,
    // capped at the same seven-day horizon as an agent estimate.
    Wait {
        seconds: (prior - age).max((age / 4).min(7 * 86_400)).max(1),
        basis: "Repair estimate from ticket age and configured release allowance",
        delivery: false,
        includes_diagnostic: false,
    }
}

pub(super) fn estimates(
    c: &Connection,
    rows: &[Epoch],
    l: &Limits,
    at: i64,
) -> Result<BTreeMap<u64, Wait>> {
    let mut result = BTreeMap::new();
    if !rows.iter().any(|e| e.phase == Phase::Repair) {
        return Ok(result);
    }
    let mut tickets = c.prepare(
        "SELECT id,request FROM tickets WHERE epoch=? AND result IS NULL ORDER BY rowid DESC LIMIT 2",
    )?;
    let mut recent = None;
    for e in rows.iter().filter(|e| e.phase == Phase::Repair) {
        let mut open = tickets.query([e.epoch])?;
        let Some(row) = open.next()? else { continue };
        let id: String = row.get(0)?;
        let raw: String = row.get(1)?;
        let Ok(ticket) = serde_json::from_str::<Request>(&raw) else {
            continue;
        };
        if !ticket.matches(&id, e.epoch, e.attempt, at) || open.next()?.is_some() {
            continue;
        }
        let mut wait = if let Some(ready) = crate::recovery::lane::repair_ready_at(c, &id, at)?
            && ready > at
        {
            Wait {
                seconds: (ready - at).min(315_360_000),
                basis: "Repair estimate from the active ticket",
                delivery: false,
                includes_diagnostic: false,
            }
        } else {
            if recent.is_none() {
                recent = Some(history(c, at)?);
            }
            fallback(
                l.assume_unblock_secs,
                at - ticket.created,
                Some(&ticket),
                recent.as_deref().unwrap_or_default(),
            )
        };
        // The production retry enters LocalChecks only with the original
        // sealed archive. A stale byte count or ready-pair label is insufficient.
        if is_delivery(ticket.failed_phase)
            && !live(e)
            && !e.imported
            && e.archive_bytes > 0
            && let [_, _, output] = e.artifacts.as_slice()
            && let Some(pin) = c
                .query_row(
                    "SELECT v FROM settings WHERE k=?",
                    [format!("archive:{}", e.epoch)],
                    |r| r.get::<_, String>(0),
                )
                .optional()?
            && let Ok(a) = serde_json::from_str::<crate::replay::Archive>(&pin)
            && a.epoch == e.epoch
            && a.bytes == e.archive_bytes
            && a.identity.length == a.bytes
            && a.path.is_absolute()
            && a.path.ends_with(format!("{output}/epoch-{}.jet", e.epoch))
        {
            wait.delivery = true;
        }
        result.insert(e.epoch, wait);
    }
    Ok(result)
}

pub(super) fn assumed(e: &Epoch, l: &Limits, at: i64) -> Wait {
    let age = if (1..=at).contains(&e.since) {
        at - e.since
    } else {
        0
    };
    fallback(l.assume_unblock_secs, age, None, &[])
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn open_ticket_uses_its_own_decision_then_comparable_successes() -> Result<()> {
        let c = Connection::open_in_memory()?;
        c.execute_batch(
            "CREATE TABLE events(seq INTEGER PRIMARY KEY,epoch,at,kind,data);
             CREATE TABLE tickets(id TEXT PRIMARY KEY,epoch,request,result);
             CREATE TABLE settings(k TEXT PRIMARY KEY,v);",
        )?;
        let at = 1_800_000_000;
        let mut e = Epoch::new(1000, at - 5);
        e.phase = Phase::Repair;
        e.attempt = 5;
        let request = |n: u64| {
            json!({"id":format!("t{n}"),"epoch":n,"class":"replay","failed_phase":"warmup",
                "created":at-120,"attempt":5})
            .to_string()
        };
        let current = request(e.epoch);
        c.execute(
            "INSERT INTO tickets VALUES('t1000',1000,?,NULL)",
            [&current],
        )?;
        let limits = Limits::default();
        let waits = |at| estimates(&c, std::slice::from_ref(&e), &limits, at);
        assert_eq!(waits(at)?[&1000].seconds, limits.assume_unblock_secs - 120);
        for (n, elapsed) in [(200, 800), (201, 600), (202, 700), (203, 210), (204, 80)] {
            let closed = json!({"epoch":n,"ticket":format!("t{n}"),"attempt":5,
                "diagnosis":"tested","reason":"fixture","retry":n!=203,
                "retry_from":"reconcile"})
            .to_string();
            c.execute(
                "INSERT INTO tickets VALUES(?,?,?,?)",
                params![format!("t{n}"), n, request(n), closed],
            )?;
            c.execute(
                "INSERT INTO events(epoch,at,kind,data) VALUES(?,?,'repair_result',?)",
                params![n, at, closed],
            )?;
            c.execute(
                "UPDATE tickets SET request=json_set(request,'$.created',?) WHERE epoch=?",
                params![at - elapsed, n],
            )?;
        }
        let peer = waits(at)?[&1000];
        assert_eq!(peer.seconds, 580);
        assert_eq!(peer.ready_in(0), 580);
        assert_eq!(peer.ready_in(300), 580);
        assert_eq!(peer.ready_in(900), 900);
        put(
            &c,
            "lane-agent:t1000",
            &json!({"decisions":7,
            "repair_eta":{"estimated_at":at-1,"ready_at":at+500,
                "decision":7,"ticket_sha256":sha(&current)}}),
        )?;
        assert_eq!(waits(at)?[&1000].seconds, 500);
        assert_eq!(waits(at)?[&1000].ready_in(300), 800);
        assert_eq!(waits(at + 70)?[&1000].seconds, 430);
        c.execute(
            "UPDATE tickets SET request=request || ' ' WHERE epoch=1000",
            [],
        )?;
        assert_eq!(waits(at)?[&1000].seconds, 580);
        c.execute("UPDATE tickets SET result='{}' WHERE epoch=201", [])?;
        assert_eq!(waits(at)?[&1000].seconds, limits.assume_unblock_secs - 120);
        assert_eq!(waits(at + 5 * 86_400 - 120)?[&1000].seconds, 30 * 3600);
        assert_eq!(waits(at + 90 * 86_400)?[&1000].seconds, 7 * 86_400);
        c.execute(
            "UPDATE tickets SET request=json_set(request,'$.attempt',4) WHERE epoch=1000",
            [],
        )?;
        assert!(waits(at)?.is_empty());
        Ok(())
    }

    #[test]
    fn delivery_retry_needs_a_matching_archive_from_this_attempt() -> Result<()> {
        let c = Connection::open_in_memory()?;
        c.execute_batch(
            "CREATE TABLE events(seq INTEGER PRIMARY KEY,epoch,at,kind,data);
             CREATE TABLE tickets(id TEXT PRIMARY KEY,epoch,request,result);
             CREATE TABLE settings(k TEXT PRIMARY KEY,v);",
        )?;
        let at = 1_800_000_000;
        let mut e = Epoch::new(1000, at - 5);
        e.phase = Phase::Repair;
        e.attempt = 7;
        e.archive_bytes = 200 * GB;
        e.artifacts = (0..3).map(|_| uuid::Uuid::new_v4()).collect();
        let request = json!({"id":"deliver","epoch":1000,"class":"delivery",
            "failed_phase":"playback","created":at-60,"attempt":7});
        c.execute(
            "INSERT INTO tickets VALUES('deliver',1000,?,NULL)",
            [request.to_string()],
        )?;
        let delivery = || -> Result<bool> {
            Ok(estimates(&c, std::slice::from_ref(&e), &Limits::default(), at)?[&1000].delivery)
        };
        assert!(!delivery()?);
        let pin = json!({
            "epoch":1000,"path":format!("/root/{}/epoch-1000.jet",e.artifacts[2]),
            "bytes":e.archive_bytes,"sha256":sha("archive"),"transaction_id":"fixture",
            "identity":{"device":1,"inode":2,"uid":3,"gid":3,"mode":33152,"link_count":1,
                "length":e.archive_bytes,"modified_seconds":1,"modified_nanoseconds":0,
                "changed_seconds":1,"changed_nanoseconds":0},
            "receipt":{"path":"/root/receipt","sha256":sha("receipt")},
            "terminal_slot":1001*SLOTS-1,"terminal_blockhash":"fixture",
            "manifest_fingerprint":sha("manifest"),
        });
        put(&c, "archive:1000", &pin)?;
        assert!(delivery()?);
        for (key, value) in [
            (
                "/path",
                json!(format!("/root/{}/epoch-1000.jet", e.artifacts[0])),
            ),
            ("/epoch", json!(1001)),
            ("/bytes", json!(1)),
            ("/identity/length", json!(2)),
        ] {
            let mut bad = pin.clone();
            *bad.pointer_mut(key).unwrap() = value;
            put(&c, "archive:1000", &bad)?;
            assert!(!delivery()?);
        }
        c.execute("UPDATE settings SET v='bad pin'", [])?;
        assert!(!delivery()?);
        put(&c, "archive:1000", &pin)?;
        c.execute(
            "UPDATE tickets SET request=json_set(request,'$.failed_phase','warmup')",
            [],
        )?;
        assert!(!delivery()?);
        Ok(())
    }
}
