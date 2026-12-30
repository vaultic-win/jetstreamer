//! Hold completed ledgers until checked transfer. Keep all operation files,
//! chat, source inputs and original failure. Old flat copies need a separate
//! supersession record and identity checks before joining normal retirement.
pub(crate) mod accounts;
mod flat;
#[cfg(test)]
mod flat_tests;
#[cfg(test)]
pub(crate) mod worker_tests;
use super::*;
use storage::local::disposable::{Scratch, unused};

#[derive(Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Claim {
    operation: Uuid,
    epoch: u64,
    spec: String,
    directory: Scratch,
}
impl Claim {
    fn capture(order: &Order) -> Result<Self> {
        Ok(Self {
            operation: order.id,
            epoch: order.plan.epoch,
            spec: order.digest()?,
            directory: Scratch::capture(&order.plan.root)?,
        })
    }
}
/// Called by the guardian immediately after mkdir, before the first byte of
/// the private copy. An older guardian never provided this identity.
pub(crate) fn created(order: &Order) -> Result<()> {
    ensure!(
        matches!(order.action, Action::DiagnosticReplay { .. }),
        "not diagnostic"
    );
    let claim = Claim::capture(order)?;
    publish(
        &order.dir.join("workspace.json"),
        &serde_json::to_vec(&claim)?,
    )
}
fn marker(id: Uuid) -> String {
    format!("diagnostic_retired:{id}")
}
pub(super) fn retired(db: &State, order: &Order, prior: &Run) -> Result<bool> {
    let Some(proof) = get::<Value>(&db.conn, &marker(order.id))? else {
        return Ok(false);
    };
    let Some(hash) = prior.receipt.as_ref() else {
        return Ok(false);
    };
    let drain = receipt(&db.conn, order.plan.epoch, "diagnostic_drain", hash)?;
    let bytes = read_private(order, "workspace.json")?;
    let claim: Claim = serde_json::from_slice(&bytes)?;
    Ok(proof["drain"] == *hash
        && claim.operation == order.id
        && claim.epoch == order.plan.epoch
        && claim.spec == prior.spec
        && proof["workspace"] == json!(claim)
        && drain["workspace_sha256"] == sha(bytes)
        && !order.plan.root.try_exists()?)
}

// A scoped retirement pins its own workspace. A pre-claim flat one
// instead pins the exact successor that authorized physical disposal.
pub(super) fn retired_predecessor(
    db: &State,
    order: &Order,
    prior: &Run,
    link: &Value,
    hash: &str,
) -> Result<bool> {
    if order.plan.root == workspace(db, order.plan.epoch, order.id) {
        return retired(db, order, prior);
    }
    let Some(proof) = get::<Value>(&db.conn, &marker(order.id))? else {
        return Ok(false);
    };
    let Some(drain) = &prior.receipt else {
        return Ok(false);
    };
    let mut successor = json!({"replacement":link["replacement"],"evidence":hash,
        "drain":drain,"ticket":prior.ticket,"original":prior.original});
    if link["reason"] != "legacy_runtime_limit" {
        successor["reason"] = link["reason"].clone();
    }
    Ok(proof["drain"] == *drain
        && proof["successor"] == successor
        && serde_json::from_value::<Scratch>(proof["legacy_directory"].clone()).is_ok()
        && sha(read_private(order, "order.json")?) == prior.spec
        && sha(read_private(order, "diagnostic-drain.json")?) == *drain
        && !order.plan.root.try_exists()?)
}

fn intent(id: Uuid) -> String {
    format!("diagnostic_removing:{id}")
}

fn read_private(order: &Order, name: &str) -> Result<Vec<u8>> {
    use std::io::Read;
    let f = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(order.dir.join(name))?;
    let m = f.metadata()?;
    ensure!(
        m.is_file()
            && m.nlink() == 1
            && m.uid() == unsafe { libc::geteuid() }
            && m.mode() & 0o077 == 0
            && m.len() <= 16 << 20,
        "untrusted diagnostic receipt"
    );
    let mut bytes = vec![];
    f.take(m.len() + 1).read_to_end(&mut bytes)?;
    ensure!(bytes.len() as u64 == m.len(), "diagnostic receipt changed");
    Ok(bytes)
}
pub(super) fn intact(db: &State, order: &Order) -> Result<bool> {
    let (expected, _, _) = verified(db, order, None)?;
    Ok(Scratch::capture(&order.plan.root)? == expected)
}

pub(super) fn claim_hash(order: &Order) -> Result<String> {
    Ok(sha(read_private(order, "workspace.json")?))
}

pub(super) fn status_workspace(order: &Order, owner: &Owner) -> Result<()> {
    let claim = Claim::capture(order)?;
    ensure!(
        owner.matched
            && !owner.remote
            && owner.host == order.node
            && owner.boot == order.boot
            && owner.unit == order.unit()
            && order.matches_group(&owner.cgroup)
            && owner.phase == order.action.initial().name()
            && owner.observed >= order.issued
            && read_private(order, "owner.json")? == serde_json::to_vec(owner)?
            && sha(read_private(order, "order.json")?) == claim.spec
            && read_private(order, "workspace.json")? == serde_json::to_vec(&claim)?,
        "diagnostic status owner or workspace changed"
    );
    Ok(())
}

// The scoped branch of verified authenticates the creation receipt without
// opening the scratch directory. Never use the legacy supersession route.
pub(super) fn status_drain_hash(db: &State, order: &Order) -> Result<String> {
    ensure!(
        order.plan.root == workspace(db, order.plan.epoch, order.id)
            && !order.dir.join("drain.json").try_exists()?,
        "unexpected diagnostic status layout"
    );
    order.replay_node()?;
    let (_, digest, _) = verified(db, order, None)?;
    Ok(digest)
}

fn verified(db: &State, order: &Order, prior: Option<&Value>) -> Result<(Scratch, String, Value)> {
    let n = order.plan.epoch;
    let legacy = order.plan.root == flat::path(db, order.id);
    ensure!(
        (legacy || order.plan.root == workspace(db, n, order.id))
            && order.plan.storage.is_none()
            && order.dir == db.dir.join("ops").join(order.id.to_string())
            && order.node == db.config.node
            && matches!(order.action, Action::DiagnosticReplay { .. }),
        "unbound diagnostic root"
    );
    order.check_diagnostic_limits()?;
    let read = |name: &str| read_private(order, name);
    let id = order.id.to_string();
    let spec = order.digest()?;
    let raw:String=db.conn.query_row("SELECT result FROM effects WHERE id=? AND epoch=? AND kind='diagnostic' AND result IS NOT NULL",params![id,n],|r|r.get(0))?;
    ensure!(sha(read("order.json")?) == spec, "creation binding changed");
    let digest = sha(read("diagnostic-drain.json")?);
    let proof = receipt(&db.conn, n, "diagnostic_drain", &digest)?;
    let r: ResultFile = serde_json::from_str(&raw)?;
    let (status, _) = outcome(order, &r)?;
    ensure!(
        proof["operation"] == id
            && proof["epoch"] == n
            && proof["attempt"] == order.attempt
            && proof["spec_sha256"] == spec
            && proof["physically_drained"] == true
            && proof["lost"] == false
            && proof["state"] == status
            && proof["result_sha256"] == sha(&raw),
        "drain evidence mismatch"
    );
    if legacy {
        let successor = flat::successor(db, order)?.context("no verified successor")?;
        ensure!(
            proof.get("workspace_sha256").is_none()
                && !order.dir.join("workspace.json").try_exists()?
                && successor["drain"] == digest
                && successor["original"] == proof["original"]
                && successor["ticket"] == proof["ticket"]
                && !proof["ticket"].is_null()
                && (successor.get("replacement").is_none()
                    || status == "time_limit"
                    || (status == "failed"
                        && [
                            capture::Upgrade::Trace,
                            capture::Upgrade::Worker,
                            capture::Upgrade::Boundary,
                            capture::Upgrade::Freeze,
                            capture::Upgrade::Elf,
                            capture::Upgrade::Loader,
                            capture::Upgrade::Turbine,
                        ]
                        .iter()
                        .any(|u| successor["reason"] == u.reason()))),
            "legacy drain or supersession changed"
        );
        let directory = match prior {
            Some(p) => serde_json::from_value(p["legacy_directory"].clone())?,
            None => flat::capture(order, r.observed)?,
        };
        let intent = json!({"legacy_directory":directory,"successor":successor,"drain":digest});
        return Ok((directory, digest, intent));
    }
    let claim_bytes = read("workspace.json")?;
    let claim: Claim = serde_json::from_slice(&claim_bytes)?;
    ensure!(
        claim.operation == order.id
            && claim.epoch == n
            && claim.spec == spec
            && proof["workspace_sha256"] == sha(claim_bytes),
        "creation binding changed"
    );
    let intent = json!({"workspace":claim,"drain":digest});
    Ok((claim.directory, digest, intent))
}

pub(super) fn retire(
    db: &State,
    order: &Order,
    expires: i64,
    check: impl FnOnce() -> Result<()>,
) -> Result<()> {
    retire_checked(db, order, expires, check, || Ok(()))
}

fn retire_checked(
    db: &State,
    order: &Order,
    expires: i64,
    check: impl FnOnce() -> Result<()>,
    extra: impl Fn() -> Result<()>,
) -> Result<()> {
    let id = order.id;
    let n = order.plan.epoch;
    if get::<Value>(&db.conn, &marker(id))?.is_some() {
        return Ok(());
    }
    let fence = || -> Result<()> {
        extra()?;
        ensure!(
            now() < expires
                && !db.paused()?
                && !get::<bool>(&db.conn, "drain")?.unwrap_or(false)
                && get::<i64>(&db.conn, "generation")? == Some(db.generation),
            "diagnostic cleanup deferred"
        );
        Ok(())
    };
    fence()?;
    let path = &order.plan.root;
    ensure!(
        !promote::held(db, order)?,
        "diagnostic output awaiting verification"
    );
    let key = intent(id);
    let prior = get::<Value>(&db.conn, &key)?;
    let (directory, digest, proof) = verified(db, order, prior.as_ref())?;
    fence()?;
    if let Some(ref p) = prior {
        ensure!(p == &proof, "changed cleanup intent");
    } else {
        ensure!(
            directory == Scratch::capture(path)?,
            "diagnostic workspace changed before removal"
        );
        db.transaction(|c| put(c, &key, &proof))?;
    }
    directory.clear(path, check, fence)?;
    db.transaction(|c| {
        ensure!(
            get::<Value>(c, &key)?.as_ref() == Some(&proof),
            "lost cleanup intent"
        );
        put(c, &marker(id), &proof)?;
        c.execute("delete from settings where k=?", [key])?;
        event(
            c,
            Some(n),
            "diagnostic_workspace_retired",
            &json!({"operation":id,"drain":digest}),
        )
    })
}

fn run(db: &State, expires: i64, promoted_only: bool) -> Result<()> {
    let mut failures = BTreeSet::new();
    for n in (db.config.first..=db.config.last).filter(|_| !promoted_only) {
        if db
            .dir
            .join("lane-agents")
            .join(format!("epoch-{n}"))
            .try_exists()?
            && get::<String>(&db.conn, &format!("retire_home:lane-agents:{n}"))?.is_none()
            && crate::recovery::reset_idle(&db.dir, n).is_err()
        {
            failures.insert(n);
        }
    }
    let ids=db.conn.prepare("SELECT id FROM effects WHERE kind='diagnostic' AND result IS NOT NULL AND NOT EXISTS (SELECT 1 FROM settings WHERE k='diagnostic_retired:'||effects.id) ORDER BY started")?
   .query_map([],|row|row.get::<_,String>(0))?.collect::<rusqlite::Result<Vec<_>>>()?;
    for raw in ids {
        let order = effect(db, Uuid::parse_str(&raw)?)?;
        if (promoted_only && !promote::produced(&db.conn, &order)?) || promote::held(db, &order)? {
            continue;
        }
        let legacy = order.plan.root == flat::path(db, order.id);
        if !legacy && order.plan.root != workspace(db, order.plan.epoch, order.id) {
            continue;
        }
        if !order.dir.join("workspace.json").try_exists()?
            && !order.plan.root.try_exists()?
            && get::<Value>(&db.conn, &intent(order.id))?.is_none()
        {
            continue;
        }
        let result = (|| -> Result<()> {
            if legacy && flat::successor(db, &order)?.is_none() {
                return Ok(());
            }
            let _lock = lock(&order.dir.join("run.lock"))?;
            let Check::Closed(r) = order.check()? else {
                bail!("unconfirmed worker drain")
            };
            let saved: String =
                db.conn
                    .query_row("select result from effects where id=?", [&raw], |row| {
                        row.get(0)
                    })?;
            ensure!(
                serde_json::to_string(&r)? == saved,
                "guardian result changed"
            );
            retire(db, &order, expires, || unused(&order.plan.root))
        })();
        if result.is_err() {
            failures.insert(order.plan.epoch);
        }
    }
    ensure!(
        failures.is_empty(),
        "Agent or diagnostic cleanup pending for epochs {failures:?}"
    );
    Ok(())
}

#[derive(Default)]
pub(crate) struct Sweeper {
    task: Option<thread::JoinHandle<Result<()>>>,
    next: i64,
}
impl Sweeper {
    pub(crate) fn tick(&mut self, db: &State, expires: i64, promoted_only: bool) -> Result<bool> {
        let completed = self.task.as_ref().is_some_and(|h| h.is_finished());
        if completed {
            self.task
                .take()
                .unwrap()
                .join()
                .map_err(|_| anyhow::anyhow!("scratch cleanup interrupted"))??;
            put(&db.conn, "scratch_checked", &now())?;
        }
        if self.task.is_none() && now() >= self.next {
            self.next = now() + 60;
            if promoted_only
                && !db.conn.query_row(
                    "SELECT EXISTS(SELECT 1 FROM settings WHERE k GLOB 'diagnostic_adopted:*')",
                    [],
                    |r| r.get::<_, bool>(0),
                )?
            {
                return Ok(completed);
            }
            let db = db.maintenance()?;
            self.task = Some(
                thread::Builder::new()
                    .name("scratch-reconcile".into())
                    .spawn(move || {
                        unsafe {
                            libc::nice(19);
                        }
                        run(&db, expires, promoted_only)
                    })?,
            );
        }
        Ok(completed)
    }
    pub(crate) fn finish(self) -> Result<bool> {
        let Some(t) = self.task else { return Ok(false) };
        t.join()
            .map_err(|_| anyhow::anyhow!("scratch cleanup interrupted"))??;
        Ok(true)
    }
}

#[cfg(test)]
mod tests {
    use super::super::tests::fixture;
    use super::*;

    #[test]
    fn status_claim_requires_the_open_ticket_owner_and_original_scratch() -> Result<()> {
        let (_t, db, mut e, ticket, old, order, r) = fixture()?;
        reserve(&db, &mut e, &ticket, old.id, &order)?;
        publish(&order.dir.join("order.json"), &serde_json::to_vec(&order)?)?;
        publish(
            &order.dir.join("owner.json"),
            &serde_json::to_vec(&r.owner)?,
        )?;
        e.owner = Some(r.owner.clone());
        db.save(&mut e, "diagnostic_running")?;
        private(&order.plan.root)?;
        assert!(status_claim(&db, &e, &order).is_err());
        created(&order)?;
        assert_eq!(status_claim(&db, &e, &order)?, (old.id, ticket.clone()));
        let mut wrong = e.clone();
        wrong.since += 1;
        assert!(status_claim(&db, &wrong, &order).is_err());
        wrong = e.clone();
        wrong.owner.as_mut().unwrap().iid = Uuid::new_v4().simple().to_string();
        assert!(status_claim(&db, &wrong, &order).is_err());
        wrong = e.clone();
        wrong.held = true;
        assert!(status_claim(&db, &wrong, &order).is_err());
        let moved = order.plan.root.with_file_name("moved");
        fs::rename(&order.plan.root, &moved)?;
        private(&order.plan.root)?;
        assert!(status_claim(&db, &e, &order).is_err());
        fs::remove_dir(&order.plan.root)?;
        fs::rename(moved, &order.plan.root)?;
        assert!(status_claim(&db, &e, &order).is_ok());
        db.conn
            .execute("UPDATE tickets SET result='{}' WHERE id=?", [ticket])?;
        assert!(status_claim(&db, &e, &order).is_err());
        Ok(())
    }

    #[test]
    fn diagnostic_status_drain_survives_retirement_and_a_new_attempt() -> Result<()> {
        let (_t, db, mut e, ticket, old, order, r) = closed_status_fixture()?;
        let result_sha = sha(serde_json::to_vec(&r)?);
        let expected = status_drain(&db, &order, &result_sha, old.id, &ticket)?;
        assert_eq!(expected.path, order.dir.join("diagnostic-drain.json"));
        expected.verify()?;
        retire(&db, &order, i64::MAX, || Ok(()))?;
        assert!(!order.plan.root.exists());
        db.conn
            .execute("UPDATE tickets SET result='{}' WHERE id=?", [&ticket])?;
        e.attempt += 1;
        db.save(&mut e, "retry")?;
        assert_eq!(
            status_drain(&db, &order, &result_sha, old.id, &ticket)?,
            expected
        );
        assert!(status_drain(&db, &order, &sha("other"), old.id, &ticket).is_err());
        assert!(status_drain(&db, &order, &result_sha, order.id, &ticket).is_err());
        assert!(status_drain(&db, &order, &result_sha, old.id, "other").is_err());
        fs::rename(&expected.path, order.dir.join("drain.json"))?;
        assert!(status_drain(&db, &order, &result_sha, old.id, &ticket).is_err());
        Ok(())
    }

    #[test]
    fn restart_cannot_forget_disposal_or_delete_evidence_or_a_later_tree() -> Result<()> {
        let (_t, db, mut e, ticket, old, order, r) = fixture()?;
        let id = order.id;
        let n = e.epoch;
        reserve(&db, &mut e, &ticket, old.id, &order)?;
        private(&order.plan.root)?;
        created(&order)?;
        publish(&order.dir.join("order.json"), &serde_json::to_vec(&order)?)?;
        let test = order.plan.root.join("state");
        private(&test)?;
        fs::write(test.join("work"), b"scratch")?;
        assert!(retire(&db, &order, i64::MAX, || Ok(())).is_err());
        finish(&db, &mut e, &order, Some(&r))?;
        let before = evidence(&db, n, &ticket)?;
        assert!(retire(&db, &order, now() - 1, || Ok(())).is_err());
        assert!(retire(&db, &order, i64::MAX, || bail!("open consumer")).is_err());
        assert!(get::<Value>(&db.conn, &intent(id))?.is_some());
        assert!(test.exists());
        let path = db.dir.clone();
        drop(db);
        let db = State::open(&path, None, true)?;
        put(&db.conn, "pause", &true)?;
        assert!(retire(&db, &order, i64::MAX, || Ok(())).is_err());
        put(&db.conn, "pause", &false)?;
        retire(&db, &order, i64::MAX, || Ok(()))?;
        assert!(!test.exists());
        assert!(old.plan.snapshot_path().is_file());
        assert_eq!(evidence(&db, n, &ticket)?, before);
        assert!(get::<Value>(&db.conn, &marker(id))?.is_some());
        assert!(get::<Value>(&db.conn, &intent(id))?.is_none());
        private(&test)?;
        retire(&db, &order, i64::MAX, || panic!())?;
        assert!(test.exists());
        Ok(())
    }
    #[test]
    fn no_delete_on_missing_or_changed_proof_or_unmatched_exit() -> Result<()> {
        for i in 0..6 {
            let (_t, db, mut e, ticket, old, order, r) = fixture()?;
            reserve(&db, &mut e, &ticket, old.id, &order)?;
            private(&order.plan.root)?;
            created(&order)?;
            publish(&order.dir.join("order.json"), &serde_json::to_vec(&order)?)?;
            finish(&db, &mut e, &order, (i != 0).then_some(&r))?;
            match i {
                1 => fs::write(order.dir.join("order.json"), b"invalid")?,
                2 => fs::remove_file(order.dir.join("workspace.json"))?,
                3 => fs::write(order.dir.join("diagnostic-drain.json"), b"{}")?,
                4 => {
                    db.conn.execute(
                        "UPDATE effects SET result=result||' ' WHERE kind='diagnostic'",
                        [],
                    )?;
                }
                5 => {
                    let path = order.dir.join("workspace.json");
                    let mut bytes = fs::read(&path)?;
                    bytes.push(b' ');
                    fs::write(path, bytes)?;
                }
                _ => {}
            }
            assert!(
                status_drain(&db, &order, &sha(serde_json::to_vec(&r)?), old.id, &ticket).is_err()
            );
            assert!(retire(&db, &order, i64::MAX, || panic!()).is_err());
            assert!(order.plan.root.exists());
            assert!(get::<Value>(&db.conn, &marker(order.id))?.is_none());
        }
        Ok(())
    }
}
