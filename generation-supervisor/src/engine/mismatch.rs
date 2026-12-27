//! Only these exact failed replays left a reviewed diagnostic in their
//! attempt directory. Guardian and other attempt layouts stay closed.
use super::*;
use crate::storage::local::{self, Manifest};
use std::io::Read;

const N: u64 = 1000;

pub(super) struct Pins {
    pub(super) number: u64,
    pub(super) kind: &'static str,
    pub(super) coordinates: fn(&Value) -> Result<()>,
    pub(super) attempt: &'static str,
    pub(super) path: &'static str,
    pub(super) bytes: u64,
    pub(super) dump: &'static str,
    pub(super) ticket: &'static str,
    pub(super) repair: &'static str,
    pub(super) order: &'static str,
    pub(super) result: &'static str,
    pub(super) drain: &'static str,
    pub(super) failure: &'static str,
    pub(super) config: &'static str,
}

pub(super) fn for_order(digest: &str) -> Option<&'static Pins> {
    match digest {
        sbpf_dump::ORDER => Some(&sbpf_dump::PINS),
        vote_dump::ORDER => Some(&vote_dump::PINS),
        proof_dump::ORDER => Some(&proof_dump::PINS),
        _ => None,
    }
}
fn receipt(c: &Connection, kind: &str, pin: &str) -> Result<Value> {
    let raw: String = c.query_row(
        "SELECT data FROM evidence WHERE epoch=? AND kind=? AND sha=?",
        params![N, kind, pin],
        |r| r.get(0),
    )?;
    ensure!(sha(&raw) == pin, "changed E1000 {kind} evidence");
    Ok(serde_json::from_str(&raw)?)
}

impl Pins {
    // Validate names and modes before opening any contents. The same contract
    // applies to the archived manifest when an interrupted removal is resumed.
    pub(super) fn layout(&self, m: &Manifest) -> Result<()> {
        let [root, dir, file] = m.0.as_slice() else {
            bail!("expected only the replay mismatch dump")
        };
        ensure!(
            root.path.is_empty()
                && dir.path == "mismatch-dumps"
                && [root, dir]
                    .iter()
                    .all(|d| d.directory && d.mode == 0o700 && d.uid == 1000)
                && !file.directory
                && file.path == self.path
                && file.mode == 0o600
                && file.uid == 1000
                && file.gid == 1001
                && file.size == self.bytes,
            "unexpected replay mismatch file or directory"
        );
        Ok(())
    }

    pub(super) fn document(&self, m: &Manifest, raw: &str) -> Result<()> {
        self.layout(m)?;
        let file = &m.0[2];
        ensure!(
            file.hash == self.dump
                && file.parts == [self.dump]
                && raw.len() as u64 == self.bytes
                && sha(raw) == self.dump,
            "changed replay mismatch bytes"
        );
        (self.coordinates)(&serde_json::from_str(raw)?)
    }

    fn attempts(&self, root: &Path) -> Result<File> {
        let state = root
            .parent()
            .and_then(Path::parent)
            .context("missing state directory")?;
        ensure!(
            root.as_os_str() == state.join("attempts").join(self.attempt).as_os_str()
                && fs::canonicalize(root)?.as_os_str() == root.as_os_str(),
            "not the canonical E1000 replay root"
        );
        let dir = local::open_dir(&local::private_root(state)?, "attempts")?;
        let m = dir.metadata()?;
        ensure!(
            m.uid() == 1000 && m.mode() & 0o7777 == 0o700,
            "untrusted attempts directory"
        );
        Ok(dir)
    }

    pub(super) fn verify(&self, root: &Path) -> Result<()> {
        let parent = self.attempts(root)?;
        let original = local::portable_snapshot(&parent, self.attempt, |m| self.layout(m))?;
        let dir = local::open_dir(&parent, self.attempt)?;
        let mut raw = String::new();
        local::read_file(&dir, self.path)?
            .take(self.bytes + 1)
            .read_to_string(&mut raw)?;
        self.document(&original, &raw)?;
        ensure!(
            original
                == local::portable_snapshot(&self.attempts(root)?, self.attempt, |m| self
                    .layout(m))?,
            "replay attempt changed during inspection"
        );
        Ok(())
    }

    // A spent retry is not pending. Follow its retained evidence back to the
    // exact consumed operator ticket without re-authorizing or renewing it.
    pub(super) fn committed(&self, db: &State, order: &Order) -> Result<()> {
        ensure!(
            order.attempt == self.number && order.digest()? == self.order,
            "mismatched failed replay"
        );
        let c = &db.conn;
        let basis = receipt(c, "repair_failure", self.repair)?;
        let raw: String = c.query_row(
            "SELECT v FROM settings WHERE k=?",
            [format!("superseded:1000:{}", self.number)],
            |r| r.get(0),
        )?;
        ensure!(
            retirement::has_proof(c, N, "superseded", &sha(&raw), &raw)?,
            "unbound replay supersession"
        );
        let prior: Value = serde_json::from_str(&raw)?;
        let ids: [Uuid; 3] = serde_json::from_value(prior["artifacts"].clone())?;
        ensure!(
            prior["epoch"] == N
                && prior["attempt"] == self.number
                && prior["approval"] == self.config
                && prior["reason"] == repair::RETRY
                && basis["campaign"] == json!(db.config.id)
                && basis["attempt"] == self.number
                && basis["phase"] == "warmup"
                && basis["artifacts"] == json!(ids),
            "wrong replay supersession"
        );
        self.reviewed(
            c,
            db.config.id,
            order.id,
            &order.boot,
            db.generation,
            &prior,
        )
    }

    fn reviewed(
        &self,
        c: &Connection,
        campaign: Uuid,
        operation: Uuid,
        boot: &str,
        generation: i64,
        prior: &Value,
    ) -> Result<()> {
        let retry = prior["retry"].as_str().context("missing replay retry")?;
        let row = receipt(c, "lane_retry", retry)?;
        let g = &row["grant"];
        let fingerprint = g["fingerprint"]
            .as_str()
            .context("missing replay fingerprint")?;
        let review = g["operator_review"]
            .as_str()
            .context("missing replay operator review")?;
        let doc = receipt(c, "restore_review", review)?;
        let o = &doc["observation"];
        let next = doc["replacement"]["sha256"]
            .as_str()
            .context("missing replacement config")?;
        let created = row["generation"]
            .as_i64()
            .context("missing grant generation")?;
        let (request, result): (String, String) = c.query_row(
            "SELECT request,result FROM tickets WHERE epoch=? AND id=?",
            params![N, self.ticket],
            |r| Ok((r.get(0)?, r.get(1)?)),
        )?;
        let out: repair::Outcome = serde_json::from_str(&result)?;
        // A5 reached Attention with a final, non-retry review. Its
        // independently granted disposition leaves that outcome intact.
        let authorized = if self.ticket == proof_dump::TICKET {
            repair::proof_disposition(c, retry)?;
            !out.retry && out.diagnosis == "review" && out.retry_from == Phase::Reconcile
        } else {
            out.retry
                && out.diagnosis == repair::RETRY
                && out.retry_from == Phase::Warmup
                && g["reason"] == out.reason
        };
        ensure!(
            row["epoch"] == N
                && row["attempt"] == self.number
                && row["failure"] == self.repair
                && row["ticket"] == self.ticket
                && g["stage"] == "replay"
                && g["restart_stage"] == true
                && g["generation"] == created
                && created > 0
                && created <= generation
                && doc["generation"] == created - 1
                && out.epoch == N
                && out.attempt == self.number
                && out.ticket == self.ticket
                && authorized
                && out.patch.is_none()
                && out.proof.is_none(),
            "unverified replay ticket disposition"
        );
        ensure!(
            doc["schema"] == format!("generation-supervisor-{}-restore-approval-v1", self.kind)
                && doc["campaign"] == json!(campaign)
                && doc["boot"] == boot
                && doc["epoch"] == N
                && doc["one_time_handback"] == true
                && doc["ticket"] == self.ticket
                && doc["original"]["sha256"] == self.config
                && next != self.config
                && repair::digest(next, 64)
                && o["schema"]
                    == format!("generation-supervisor-{}-restore-observation-v1", self.kind)
                && o["campaign"] == doc["campaign"]
                && o["boot"] == boot
                && o["generation"] == doc["generation"]
                && o["epoch"] == N
                && o["attempt"] == self.number
                && o["operation"] == json!(operation)
                && o["ticket"] == self.ticket
                && o["ticket_sha256"] == sha(request)
                && o["artifacts"] == prior["artifacts"]
                && o["failure"] == self.repair
                && o["order_sha256"] == self.order
                && o["result_sha256"] == self.result
                && o["drain_sha256"] == self.drain
                && o["replay_failure_sha256"] == self.failure
                && o["dump_sha256"] == self.dump
                && o["replacement"]["attempt"] == self.number + 1
                && o["replacement"]["handoff"] == "gcs",
            "replay mismatch not covered by committed review"
        );
        ensure!(
        repair::digest(fingerprint,64)
        && get::<bool>(c,&format!("preserve-retry:{retry}"))?==Some(true)
        && get::<String>(c,&format!("lane-retry-used:{N}:{fingerprint}"))?.as_deref()==Some(retry)
        && c.query_row::<bool,_,_>(
            "SELECT (SELECT count(*) FROM events WHERE epoch=?1 AND kind='lane_retry_verified' AND data=?2)=1
                AND (SELECT count(*) FROM events WHERE epoch=?1 AND kind='restore_binding_complete' AND data=?3)=1
                AND (SELECT count(*) FROM events WHERE epoch=?1 AND kind='restore_reviewed'
                    AND json_extract(data,'$.review')=?4 AND json_extract(data,'$.retry')=?5)=1",
            params![N,serde_json::to_string(retry)?,serde_json::to_string(next)?,review,retry], |r|r.get(0))?,
        "missing committed replay handback"
    );
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn dump_layout_and_custody_are_closed_to_other_files_and_links() -> Result<()> {
        for pin in [&sbpf_dump::PINS, &vote_dump::PINS] {
            check_layout(pin)?;
        }
        Ok(())
    }

    fn check_layout(pin: &Pins) -> Result<()> {
        use std::os::unix::fs::symlink;
        let tmp = tempfile::tempdir()?;
        let state = tmp.path().join("state");
        let root = state.join("attempts").join(pin.attempt);
        private(&root.join("mismatch-dumps"))?;
        let path = root.join(pin.path);
        let other = tmp.path().join("aliased");
        let bytes = vec![b' '; pin.bytes as usize];
        publish(&path, &bytes)?;
        let parent = local::open_dir(&local::private_root(&state)?, "attempts")?;
        let snapshot = || local::portable_snapshot(&parent, pin.attempt, |_| Ok(()));
        let mut m = snapshot()?;
        // Test the recorded owner independently of the test process UID.
        for entry in &mut m.0 {
            entry.uid = 1000;
            entry.gid = 1001;
        }
        pin.layout(&m)?;
        assert!(pin.verify(&root).is_err());
        assert!(pin.verify(&state.join("attempts/1000-5")).is_err());
        m.0[2].hash = pin.dump.into();
        m.0[2].parts = vec![pin.dump.into()];
        assert!(pin.document(&m, std::str::from_utf8(&bytes)?).is_err());
        for i in 0..8 {
            let mut bad = m.clone();
            match i {
                0 => bad.0[0].mode = 0o755,
                1 => bad.0[1].path = "other".into(),
                2 => bad.0[2].path.push('1'),
                3 => bad.0[2].mode = 0o644,
                4 => bad.0[2].size -= 1,
                5 => bad.0[2].uid = 0,
                6 => bad.0[2].gid = 0,
                _ => bad.0.push(m.0[2].clone()),
            }
            assert!(pin.layout(&bad).is_err(), "{i}");
        }
        fs::hard_link(&path, &other)?;
        assert!(snapshot().is_err());
        fs::remove_file(&path)?;
        symlink(&other, &path)?;
        assert!(snapshot().is_err());
        assert_eq!(fs::read(other)?, bytes);
        Ok(())
    }

    #[test]
    fn committed_review_needs_both_consumption_and_the_original_attempt() -> Result<()> {
        check_review(&sbpf_dump::PINS, &vote_dump::PINS)?;
        check_review(&vote_dump::PINS, &sbpf_dump::PINS)
    }
    fn check_review(pin: &Pins, other: &Pins) -> Result<()> {
        let c = Connection::open_in_memory()?;
        c.execute_batch(
            "CREATE TABLE settings(k PRIMARY KEY,v);
            CREATE TABLE events(at,epoch,kind,data);
            CREATE TABLE tickets(epoch,id,request,result);
            CREATE TABLE evidence(epoch,kind,sha,data);",
        )?;
        let campaign = Uuid::new_v4();
        let operation = Uuid::new_v4();
        let artifacts = [Uuid::new_v4(), Uuid::new_v4(), Uuid::new_v4()];
        let next = sha("successor config");
        let fp = sha("fingerprint");
        let request = "original request";
        let out = repair::Outcome {
            epoch: N,
            ticket: pin.ticket.into(),
            attempt: pin.number,
            diagnosis: repair::RETRY.into(),
            retry_from: Phase::Warmup,
            reason: "approved".into(),
            patch: None,
            proof: None,
            retry: true,
        };
        c.execute(
            "INSERT INTO tickets VALUES(?,?,?,?)",
            params![N, pin.ticket, request, serde_json::to_string(&out)?],
        )?;
        let observation = json!({"schema":format!("generation-supervisor-{}-restore-observation-v1", pin.kind),
            "campaign":campaign,"boot":"boot","generation":14,"epoch":N,"attempt":pin.number,
            "ticket":pin.ticket,"ticket_sha256":sha(request),"operation":operation,"artifacts":artifacts,
            "order_sha256":pin.order,"result_sha256":pin.result,"drain_sha256":pin.drain,"failure":pin.repair,
            "replay_failure_sha256":pin.failure,"dump_sha256":pin.dump,"replacement":{"attempt":pin.number+1,"handoff":"gcs"}});
        let review = evidence(
            &c,
            N,
            "restore_review",
            &json!({
                "schema":format!("generation-supervisor-{}-restore-approval-v1", pin.kind),"campaign":campaign,"boot":"boot",
                "generation":14,"epoch":N,"ticket":pin.ticket,"one_time_handback":true,
                "original":{"sha256":pin.config},"replacement":{"sha256":next},"observation":observation
            }),
        )?;
        let retry = evidence(
            &c,
            N,
            "lane_retry",
            &json!({
                "epoch":N,"attempt":pin.number,"failure":pin.repair,"ticket":pin.ticket,"generation":15,
                "grant":{"fingerprint":fp,"operator_review":review,"stage":"replay",
                    "restart_stage":true,"generation":15,"reason":"approved"}
            }),
        )?;
        let prior = json!({"retry":retry,"artifacts":artifacts});
        let check = || pin.reviewed(&c, campaign, operation, "boot", 16, &prior);
        put(&c, &format!("preserve-retry:{retry}"), &true)?;
        put(&c, &format!("lane-retry-used:{N}:{fp}"), &retry)?;
        event(&c, Some(N), "lane_retry_verified", &retry)?;
        event(
            &c,
            Some(N),
            "restore_reviewed",
            &json!({"review":review,"retry":retry}),
        )?;
        assert!(check().is_err());
        event(&c, Some(N), "restore_binding_complete", &next)?;
        check()?;
        assert!(
            other
                .reviewed(&c, campaign, operation, "boot", 16, &prior)
                .is_err()
        );
        assert!(
            pin.reviewed(&c, campaign, Uuid::nil(), "boot", 16, &prior)
                .is_err()
        );
        assert!(
            pin.reviewed(&c, campaign, operation, "boot", 14, &prior)
                .is_err()
        );
        for fault in [
            "UPDATE tickets SET request='wrong'",
            "UPDATE tickets SET result=NULL",
            "DELETE FROM settings WHERE k LIKE 'preserve-retry:%'",
            "DELETE FROM settings WHERE k LIKE 'lane-retry-used:%'",
            "DELETE FROM events WHERE kind='lane_retry_verified'",
            "INSERT INTO events SELECT * FROM events WHERE kind='restore_reviewed'",
            "UPDATE evidence SET data=json_set(data,'$.observation.dump_sha256','wrong') WHERE kind='restore_review'",
            "DELETE FROM evidence WHERE kind='lane_retry'",
        ] {
            c.execute_batch("SAVEPOINT mutation")?;
            c.execute(fault, [])?;
            assert!(check().is_err(), "{fault}");
            c.execute_batch("ROLLBACK TO mutation; RELEASE mutation")?;
        }
        check()
    }
}
