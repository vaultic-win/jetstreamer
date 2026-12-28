//! Reclaim the disposable members of a failed, non-resumable proof replay.
//! The physical inventory is separate from the failed effect. It never
//! creates a retry, changes a status object or releases an artifact claim.
use super::*;
use crate::storage::superseded::agave::automatic::Disposal;

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Ticket {
    operation: Uuid,
    epoch: u64,
    attempt: u64,
    artifacts: [Uuid; 3],
    order: String,
    result: String,
    owner: String,
    progress: String,
    spawn: String,
    end: i64,
    jet: replay::Identity,
    closure: Closure,
}
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Closure {
    Guardian(String),
    ScopeOom { invocation: String, unit: String },
}
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Journal {
    ticket: Ticket,
    disposal: Option<Disposal>,
}

fn eligible(o: &Order) -> bool {
    o.plan.epoch >= 1000
        && replay::modern_epoch(o.plan.epoch)
        && o.attempt > 0
        && matches!(o.action, Action::Replay)
        && o.system_scope.is_some()
        && o.plan.storage.is_some()
        && o.plan.private_tail.is_none()
        && o.plan.bootstrap_handoff.is_none()
        && o.trace_sender.is_none()
}
fn key(n: u64, attempt: u64) -> String {
    format!("discard-replay:{n}:{attempt}")
}
fn read(c: &Connection, n: u64, attempt: u64) -> Result<Option<Journal>> {
    get(c, &key(n, attempt))
}
pub(in crate::engine) fn waiting(c: &Connection, e: &Epoch) -> Result<bool> {
    Ok(e.epoch >= 1000
        && read(c, e.epoch, e.attempt)?.is_some_and(|j| !j.disposal.is_some_and(|d| d.finished())))
}
fn absent(path: &Path) -> bool {
    matches!(fs::symlink_metadata(path),Err(e) if e.kind()==std::io::ErrorKind::NotFound)
}
fn failed_exit(order: &Order, r: &ResultFile) -> bool {
    !r.safe
        && r.result.is_null()
        && r.bootstrap_parts.is_none()
        && (executor::memory_guard::confirmed(order, r)
            || (matches!(r.exit, Some(1..=255))
                && r.error.as_deref()
                    == Some(
                        format!(
                            "Warm up failed: Warm up engine returned {:?}, outputs retained",
                            r.exit
                        )
                        .as_str(),
                    ))
            || (r.exit.is_none()
                && r.error.as_deref() == Some("Warm up failed: memory limit exceeded")
                && r.replay_failure.as_ref().is_some_and(|v| {
                    v["resources"]["memory_oom_kill_events"]
                        .as_u64()
                        .is_some_and(|n| n > 0)
                })))
}

fn failed_scope(s: &Value, o: &Owner) -> bool {
    s["Id"] == o.unit
        && s["InvocationID"] == o.iid
        && o.iid.len() == 32
        && o.iid.bytes().all(|b| b.is_ascii_hexdigit())
        && o.iid.bytes().any(|b| b != b'0')
        && s["ActiveState"] == "failed"
        && s["Result"] == "oom-kill"
        && s["LoadState"] == "loaded"
        && s["Job"] == ""
        && (s["ControlGroup"] == "" || s["ControlGroup"] == o.cgroup)
}

// Capture a manager result while the failed scope is still observable. A
// missing receipt alone is never permission to clean anything. No inference
// about a guardian exit code follows from the manager's OOM result.
pub(in crate::engine) fn oom(order: &Order, e: &Epoch) -> Option<Owner> {
    if !eligible(order) || e.phase != Phase::Generate {
        return None;
    }
    let owner = e.owner.as_ref()?;
    let state = executor::manager_status(&order.unit(), true).ok()?;
    failed_scope(&state, owner).then(|| owner.clone())
}
fn gone(pid: u32, start: u64) -> bool {
    pid > 1
        && start > 0
        && (absent(&Path::new("/proc").join(pid.to_string()))
            || ticks(pid).is_ok_and(|ticks| ticks != start))
}
enum ScopeCheck {
    Queue,
    Sweep,
}

impl ScopeCheck {
    fn ready(self, path: &Path) -> bool {
        // The executor can observe a terminal unit with an empty cgroup while
        // PID 1 is still removing the directory. The terminal transaction is
        // our only chance to queue this work. The sweep can wait another turn.
        if absent(path) {
            return true;
        }
        if matches!(self, Self::Sweep) {
            return false;
        }
        match fs::read_to_string(path.join("cgroup.events")) {
            Ok(events) => events
                .lines()
                .filter(|line| line.starts_with("populated "))
                .eq(["populated 0"]),
            Err(_) => absent(path),
        }
    }
}

fn files(
    order: &Order,
    owner: &Owner,
    end: i64,
    scope: ScopeCheck,
) -> Result<(String, String, String)> {
    let read = |name: &str| metadata(&order.dir.join(name));
    let raw = read("progress.json")?;
    let p: executor::Progress = serde_json::from_str(&raw)?;
    let spawned = read("spawn.json")?;
    let spawn: Value = serde_json::from_str(&spawned)?;
    let pid: u32 = spawn["pid"]
        .as_u64()
        .context("missing spawn pid")?
        .try_into()?;
    let start = spawn["ticks"].as_u64().context("missing start")?;
    let body = read("owner.json")?;
    let n = order.plan.epoch;
    let first = n.checked_mul(planner::SLOTS).context("bad epoch")?;
    let last = first.checked_add(planner::SLOTS - 1).context("bad end")?;
    ensure!(
        owner.matched
            && !owner.remote
            && owner.host == order.node
            && owner.boot == order.boot
            && owner.unit == order.unit()
            && order.matches_group(&owner.cgroup)
            && owner.ram == order.memory
            && owner.iid.len() == 32
            && body == serde_json::to_string(owner)?
            && read("order.json")? == serde_json::to_string(order)?
            && p.exe == order.plan.node.path
            && p.phase == Phase::Generate
            && p.sample.local_scan.is_none()
            && p.sample.target == Some(last)
            && (order.issued..=end).contains(&p.sample.at)
            && p.sample
                .execution
                .and_then(|x| x.applied)
                .is_some_and(|slot| (first..last).contains(&slot))
            && spawn["boot"] == order.boot
            && BTreeSet::from([pid, p.child, owner.pid]).len() == 3
            && gone(owner.pid, owner.ticks)
            && gone(p.child, p.child_ticks)
            && gone(pid, start)
            && scope.ready(&executor::groupdir(&owner.cgroup)?)
            && !order.scope_fault()?
            && absent(&order.dir.join("archive-batch.json"))
            && absent(&order.dir.join("delivery"))
            && absent(&order.dir.join("result.tmp")),
        "no conclusive local failed replay drain"
    );
    Ok((sha(body), sha(raw), sha(spawned)))
}
fn eligible_output(id: &replay::Identity, end: i64) -> bool {
    id.mode == 0o100600
        && id.link_count == 1
        && id.length > 0
        && id.inode > 0
        && id.uid == unsafe { libc::geteuid() }
        && id.gid == unsafe { libc::getegid() }
        && id.modified_seconds <= end
        && id.changed_seconds <= end
}

pub(in crate::engine) fn enroll(c: &Connection, order: &Order, e: &Epoch) -> Result<()> {
    if eligible(order)
        && !e.held
        && !e.audit
        && !e.imported
        && !e.prior_verified
        && e.inventory == "missing"
    {
        event(
            c,
            Some(e.epoch),
            "nonresumable_replay",
            &json!({"operation":order.id,"order":order.digest()?,"artifacts":e.artifacts}),
        )?;
    }
    Ok(())
}
fn exact_event(c: &Connection, n: u64, id: Uuid, kind: &str, body: &Value) -> Result<bool> {
    Ok(c.query_row("SELECT count(*)=1 AND min(data)=? FROM events WHERE epoch=? AND kind=? AND json_extract(data,'$.operation')=?",
        params![body.to_string(),n,kind,id.to_string()],|r|r.get::<_,Option<bool>>(0))?.unwrap_or(false))
}

pub(in crate::engine) fn queue(
    c: &Connection,
    e: &Epoch,
    order: &Order,
    owner: &Owner,
    closed: Option<(&ResultFile, &str)>,
) -> Result<()> {
    if !eligible(order)
        || e.phase != Phase::Generate
        || e.held
        || e.imported
        || e.audit
        || e.prior_verified
        || e.archive_bytes != 0
        || e.landed.is_some()
        || e.inventory != "missing"
        || e.attempt != order.attempt
        || !order.plan.archive_path().is_file()
    {
        return Ok(());
    }
    let n = e.epoch;
    let digest = order.digest()?;
    if !exact_event(
        c,
        n,
        order.id,
        "nonresumable_replay",
        &json!({"operation":order.id,"order":digest,"artifacts":e.artifacts}),
    )? {
        return Ok(());
    }
    let raw: String = c.query_row(
        "SELECT result FROM effects WHERE id=? AND epoch=? AND kind='warmup'",
        params![order.id.to_string(), n],
        |r| r.get(0),
    )?;
    let (closure, end) = match closed {
        Some((r, drain)) if failed_exit(order, r) && r.owner == *owner => {
            (Closure::Guardian(drain.into()), r.observed)
        }
        Some(_) => return Ok(()),
        None => {
            let lost: Value = serde_json::from_str(&raw)?;
            let end = lost["observed"]
                .as_i64()
                .context("missing interruption timestamp")?;
            if lost != json!({"error":LOST_JOB,"observed":end})
                || !absent(&order.dir.join("result.json"))
                || !absent(&order.dir.join("drain.json"))
            {
                return Ok(());
            }
            (
                Closure::ScopeOom {
                    unit: owner.unit.clone(),
                    invocation: owner.iid.clone(),
                },
                end,
            )
        }
    };
    // Never roll back a terminal state transition on an unavailable sample.
    let Ok((owner, progress, spawn)) = files(order, owner, end, ScopeCheck::Queue) else {
        return Ok(());
    };
    if let Some((result, _)) = closed
        && result.error.as_deref() == Some(executor::memory_guard::REASON)
        && !same_memory_child(order, result, &progress)
    {
        return Ok(());
    }
    let Ok(meta) = fs::symlink_metadata(order.plan.archive_path()) else {
        return Ok(());
    };
    let jet = (&meta).into();
    if !eligible_output(&jet, end) || !meta.is_file() {
        return Ok(());
    }
    let ticket = Ticket {
        operation: order.id,
        epoch: n,
        attempt: e.attempt,
        artifacts: e.artifacts.as_slice().try_into()?,
        order: digest,
        result: sha(raw),
        owner,
        progress,
        spawn,
        end,
        jet,
        closure,
    };
    let k = key(n, e.attempt);
    ensure!(
        get::<Value>(c, &k)?.is_none(),
        "duplicate non-resumable replay"
    );
    event(c, Some(n), "failed_replay_cleanup_queued", &json!(ticket))?;
    put(
        c,
        &k,
        &Journal {
            ticket,
            disposal: None,
        },
    )
}

fn same_memory_child(order: &Order, result: &ResultFile, expected: &str) -> bool {
    let Ok(raw) = metadata(&order.dir.join("progress.json")) else {
        return false;
    };
    let Ok(p) = serde_json::from_str::<executor::Progress>(&raw) else {
        return false;
    };
    sha(&raw) == expected
        && result.replay_failure.as_ref().is_some_and(|f| {
            f["memory_stop"]["child"] == p.child && f["memory_stop"]["ticks"] == p.child_ticks
        })
}

fn intent(d: &Disposal) -> Value {
    let mut start = d.summary();
    for k in [
        "disposal_sha256",
        "free_bytes_after",
        "finished",
        "removed_names",
        "removed_allocated_bytes",
    ] {
        start.as_object_mut().unwrap().remove(k);
    }
    start
}
fn validate(c: &Connection, order: &Order, j: &Journal) -> Result<()> {
    let t = &j.ticket;
    ensure!(
        eligible(order)
            && order.id == t.operation
            && order.attempt == t.attempt
            && t.epoch == order.plan.epoch
            && order.digest()? == t.order
            && exact_event(
                c,
                t.epoch,
                t.operation,
                "failed_replay_cleanup_queued",
                &json!(t)
            )?
            && exact_event(
                c,
                t.epoch,
                t.operation,
                "nonresumable_replay",
                &json!({"operation":order.id,"order":t.order,"artifacts":t.artifacts})
            )?,
        "changed failed replay cleanup receipt"
    );
    let raw: String = c.query_row(
        "SELECT result FROM effects WHERE id=? AND epoch=? AND kind='warmup' AND spec=?",
        params![order.id.to_string(), t.epoch, serde_json::to_string(order)?],
        |r| r.get(0),
    )?;
    ensure!(
        sha(&raw) == t.result && t.end >= order.issued,
        "changed failed replay effect"
    );
    match &t.closure {
        Closure::Guardian(pin) => {
            let r: ResultFile = serde_json::from_str(&raw)?;
            let body=json!({"id":order.id,"epoch":t.epoch,"owner":r.owner,"exit":r.exit,"physically_drained":true,"result_sha256":t.result}).to_string();
            ensure!(
                failed_exit(order, &r)
                    && r.id == order.id
                    && r.spec_sha256 == t.order
                    && r.observed == t.end
                    && sha(serde_json::to_vec(&r.owner)?) == t.owner
                    && sha(&body) == *pin
                    && has_proof(c, t.epoch, "drain", pin, &body)?,
                "changed failure or guardian drain"
            );
        }
        Closure::ScopeOom { invocation, unit } => ensure!(
            invocation.len() == 32
                && invocation.bytes().all(|b| b.is_ascii_hexdigit())
                && *unit == order.unit()
                && raw == json!({"error":LOST_JOB,"observed":t.end}).to_string(),
            "changed interrupted replay"
        ),
    }
    if let Some(d) = &j.disposal {
        d.check_order(order, t.artifacts, t.end)?;
        ensure!(d.original() == &t.jet, "different failed replay output");
        ensure!(
            exact_event(
                c,
                t.epoch,
                t.operation,
                "failed_replay_removing",
                &intent(d)
            )?,
            "changed removal intent"
        );
        if d.finished() {
            ensure!(
                exact_event(
                    c,
                    t.epoch,
                    t.operation,
                    "failed_replay_cleaned",
                    &d.summary()
                )?,
                "missing physical reclamation receipt"
            );
        }
    }
    Ok(())
}
pub(crate) fn completed(c: &Connection, order: &Order) -> Result<Option<Disposal>> {
    let Some(j) = read(c, order.plan.epoch, order.attempt)? else {
        ensure!(!c.query_row::<bool,_,_>("SELECT EXISTS(SELECT 1 FROM events WHERE epoch=? AND kind IN ('failed_replay_cleanup_queued','failed_replay_removing','failed_replay_cleaned') AND json_extract(data,'$.operation')=?)",params![order.plan.epoch,order.id.to_string()],|r|r.get(0))?,"orphaned replay disposal evidence");
        return Ok(None);
    };
    validate(c, order, &j)?;
    let d = j.disposal.context("pending failed replay cleanup")?;
    ensure!(d.finished(), "failed replay cleanup interrupted");
    Ok(Some(d))
}

// Revalidate the same persisted failure on both sides of storage work. A
// consumed dispatch, a new owner or any publication attempt stops reclamation.
fn verify(db: &State, e: &Epoch, order: &Order, j: &Journal) -> Result<()> {
    let c = &db.conn;
    let t = &j.ticket;
    validate(c, order, j)?;
    let raw: String = c.query_row(
        "SELECT result FROM effects WHERE id=? AND epoch=? AND kind='warmup' AND spec=?",
        params![order.id.to_string(), t.epoch, serde_json::to_string(order)?],
        |r| r.get(0),
    )?;
    ensure!(
        sha(&raw) == t.result
            && order.boot == boot()?
            && order.node == db.config.node
            && eligible_output(&t.jet, t.end)
            && t.end >= order.issued
            && t.end <= now(),
        "changed replay failure"
    );
    let owner: Owner = serde_json::from_str(&metadata(&order.dir.join("owner.json"))?)?;
    matches_status(e, t, &owner)?;
    let (o, p, s) = files(order, &owner, t.end, ScopeCheck::Sweep)?;
    ensure!(
        o == t.owner && p == t.progress && s == t.spawn,
        "changed failed process custody"
    );
    match &t.closure {
        Closure::Guardian(pin) => {
            let receipt: ResultFile = serde_json::from_str(&raw)?;
            ensure!(
                failed_exit(order, &receipt)
                    && (receipt.error.as_deref() != Some(executor::memory_guard::REASON)
                        || same_memory_child(order, &receipt, &t.progress))
                    && receipt.id == order.id
                    && receipt.owner == owner
                    && receipt.observed == t.end
                    && receipt.spec_sha256 == t.order
                    && checked_drain(c, order, &receipt, &raw)? == *pin
                    && metadata(&order.dir.join("result.json"))? == raw
                    && matches!(order.check()?, Check::Closed(_)),
                "changed failed guardian result"
            );
            executor::checked_failure(&receipt, order)?;
        }
        Closure::ScopeOom { invocation, unit } => {
            ensure!(
                *invocation == owner.iid
                    && *unit == owner.unit
                    && matches!(order.check()?, Check::Lost)
                    && raw == json!({"error":LOST_JOB,"observed":t.end}).to_string()
                    && absent(&order.dir.join("result.json"))
                    && absent(&order.dir.join("drain.json"))
                    && e.phase == Phase::Attention
                    && e.held
                    && e.reason == LOST_JOB
                    && get::<u64>(c, &format!("interrupted:{}:{}", t.epoch, t.attempt))? == Some(1),
                "unconfirmed interrupted scope"
            );
        }
    }
    let file =
        diagnostic::acquired_for_attempt(c, t.epoch, t.attempt, order.plan.snapshot.size, order)?;
    ensure!(
        file.identity == (&fs::symlink_metadata(&file.path)?).into(),
        "changed source snapshot"
    );
    Ok(())
}

fn matches_status(e: &Epoch, t: &Ticket, owner: &Owner) -> Result<()> {
    let Some(row) = &e.status else { return Ok(()) };
    if row["file"].is_null() {
        ensure!(
            row["operation_id"] != json!(t.operation) || row["payload"]["jet_size_bytes"] == 0,
            "unbound reported archive"
        );
        return Ok(());
    }
    let owned: r2::OwnedStatus = serde_json::from_value(row["owned"].clone())?;
    let body = owned.validated()?;
    ensure!(
        row["operation_id"] == json!(t.operation)
            && row["origin_attempt"] == t.attempt
            && row["origin_iid"] == owner.iid
            && row["owner_iid"] == owner.iid
            && row["producer_clock"] == true
            && row["file"]
                == json!({"dev":t.jet.device,"inode":t.jet.inode,"artifact":t.artifacts[2]})
            && owned.epoch == t.epoch
            && owned.owner == owner.iid
            && row["payload"] == json!(body)
            && row["etag"] == owned.object.etag
            && row["sha256"] == sha(&owned.object.bytes)
            && body.jet_size_bytes <= t.jet.length,
        "unrelated publication in failed replay"
    );
    Ok(())
}

fn protected(e: &Epoch, t: &Ticket) -> bool {
    e.epoch != t.epoch
        || e.attempt != t.attempt
        || e.artifacts != t.artifacts
        || e.imported
        || e.prior_verified
        || e.audit
        || e.owner.is_some()
        || e.operation.is_some()
        || e.landed.is_some()
        || e.inventory != "missing"
        || e.archive_bytes != 0
        || e.private_tail.is_some()
        || match t.closure {
            Closure::ScopeOom { .. } => {
                !e.held || e.phase != Phase::Attention || e.reason != LOST_JOB
            }
            Closure::Guardian(_) => e.held || !matches!(e.phase, Phase::Repair | Phase::Attention),
        }
}

fn run(db: &State, cfg: &Config, fence: &routes::Fence, mut j: Journal) -> Result<()> {
    let c = &db.conn;
    let t = j.ticket.clone();
    let n = t.epoch;
    let k = key(n, t.attempt);
    let order = effect(db, t.operation)?;
    let epoch = db.epoch(n)?;
    let expiry = fence.release(db)?.valid_until;
    let check = || -> Result<()> {
        let r = fence.release(db)?;
        let current = db.epoch(n)?;
        ensure!(r.valid_until==expiry && r.exclusive.contains(&n) && cfg.assigned.contains(&n)
            && current.version==epoch.version && !protected(&current,&t) && !db.paused()?
            && !get::<bool>(c,"drain")?.unwrap_or(false) && Intake::load(c,&db.config)?.includes(n)
            && !handoff::reserved(db,n)? && !status_pending(c,n)?
            && get::<Option<String>>(c,"gate:publication")?.flatten().is_none()
            && c.query_row::<bool,_,_>("SELECT NOT EXISTS(SELECT 1 FROM landings WHERE epoch=?1)
                AND NOT EXISTS(SELECT 1 FROM effects WHERE result IS NULL AND
                 (epoch=?1 OR instr(spec,?2) OR instr(spec,?3) OR instr(spec,?4)))
                AND NOT EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND json_extract(spec,'$.attempt')=?5
                  AND id!=?6 AND kind NOT IN ('acquire','preflight'))
                AND NOT EXISTS(SELECT 1 FROM settings WHERE k IN (?7,?8,?9,?10))",
                params![n,t.artifacts[0].to_string(),t.artifacts[1].to_string(),t.artifacts[2].to_string(),t.attempt,
                   order.id.to_string(),format!("archive:{n}"),format!("delivery:{n}"),
                   format!("cleanup:{n}:{}",t.attempt),format!("superseded:{n}:{}",t.attempt)],|r|r.get(0))?,
            "protected or changed replay reference");
        Ok(())
    };
    check()?;
    verify(db, &epoch, &order, &j)?;
    let storage = store(db)?;
    let _mutate = landed::local_mutation_lock()?;
    let run = order.dir.join("run.lock");
    ensure!(metadata(&run)?.is_empty(), "unexpected guardian lock");
    let _run = lock(&run)?;
    let _epoch = lock(&db.dir.join("ops").join(format!("epoch-{n}.lock")))?;
    let _host = lock(&executor::lock_root()?.join(format!("executing-{n}.lock")))?;
    check()?;
    verify(db, &epoch, &order, &j)?;
    let previous = j.disposal.clone();
    let done = storage.sweep_failed_agave(
        &order,
        t.end,
        t.artifacts,
        previous.as_ref(),
        now()..expiry,
        check,
        |next| {
            next.check_order(&order, t.artifacts, t.end)?;
            ensure!(next.original() == &t.jet, "unbound partial archive");
            let first = j.disposal.is_none();
            let mut updated = j.clone();
            updated.disposal = Some(next.clone());
            db.transaction(|c| {
                ensure!(
                    read(c, n, t.attempt)?.as_ref() == Some(&j),
                    "changed disposal cursor"
                );
                if first {
                    event(c, Some(n), "failed_replay_removing", &intent(next))?;
                }
                if next.finished() {
                    event(c, Some(n), "failed_replay_cleaned", &next.summary())?;
                }
                put(c, &k, &updated)
            })?;
            j = updated;
            Ok(())
        },
    )?;
    ensure!(
        done.finished() && completed(c, &order)? == Some(done),
        "incomplete replay cleanup"
    );
    Ok(())
}

pub(in crate::engine) fn sweep(db: &State, cfg: &Config, fence: &routes::Fence) -> Result<()> {
    for e in db
        .epochs()?
        .into_iter()
        .filter(|e| e.epoch >= 1000 && cfg.assigned.contains(&e.epoch))
    {
        if let Some(j) = read(&db.conn, e.epoch, e.attempt)?
            && !j.disposal.as_ref().is_some_and(Disposal::finished)
        {
            gate(
                &db.conn,
                &format!("replay_cleanup:{}", e.epoch),
                run(db, cfg, fence, j),
            )?;
        }
    }
    Ok(())
}

pub(in crate::engine) fn compact(c: &Connection, n: u64, keys: &mut Vec<String>) -> Result<()> {
    let mut q=c.prepare("SELECT DISTINCT json_extract(data,'$.operation') FROM events WHERE epoch=? AND kind IN ('failed_replay_cleanup_queued','failed_replay_removing','failed_replay_cleaned')")?;
    let mut found = BTreeSet::new();
    for row in q.query_map([n], |r| r.get::<_, String>(0))? {
        let id = row?;
        let spec: String = c.query_row(
            "SELECT spec FROM effects WHERE epoch=? AND id=? AND kind='warmup'",
            params![n, id],
            |r| r.get(0),
        )?;
        let order: Order = serde_json::from_str(&spec)?;
        ensure!(
            order.id.to_string() == id
                && order.plan.epoch == n
                && completed(c, &order)?.is_some()
                && found.insert(key(n, order.attempt)),
            "orphaned cleanup event"
        );
    }
    let mut pending = c.prepare("SELECT k FROM settings WHERE k GLOB ?")?;
    let records = pending
        .query_map([format!("discard-replay:{n}:*")], |r| r.get::<_, String>(0))?
        .collect::<rusqlite::Result<BTreeSet<_>>>()?;
    ensure!(records == found, "orphaned replay cleanup journal");
    keys.extend(found);
    keys.push(format!("gate:replay_cleanup:{n}"));
    Ok(())
}
pub(super) fn released_members(c: &Connection, e: &Epoch) -> Result<bool> {
    let Some(j) = read(c, e.epoch, e.attempt)? else {
        return Ok(false);
    };
    let raw: String = c.query_row(
        "SELECT spec FROM effects WHERE id=? AND epoch=?",
        params![j.ticket.operation.to_string(), e.epoch],
        |r| r.get(0),
    )?;
    let order: Order = serde_json::from_str(&raw)?;
    Ok(completed(c, &order)?.is_some())
}

#[cfg(test)]
mod tests;
