//! An agent can lend one acquired snapshot to the encrypted scratch controller.
//! The replay's logical hold travels with that set. It never becomes a release
//! or permits retirement of any other member of the failed attempt.
use super::*;
use crate::{
    engine::diagnostic,
    executor::{Action, Check, Order},
    recovery::lane,
    replay::FileProof,
};
use state::{Epoch, Phase as Stage, get};
use std::fs;
use std::time::{Duration, Instant};

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(in crate::storage) struct Pin {
    ticket: String,
    original: Uuid,
    attempt: u64,
    epoch: u64,
    artifacts: [Uuid; 3],
    drain: String,
    input: String,
    manifest: String,
    generation: i64,
}

impl Pin {
    fn consumer(&self) -> String {
        format!("replay-{}-{}", self.epoch, self.attempt)
    }

    fn matches(&self, a: &Artifact) -> bool {
        self.artifacts[0] == a.id
            && self.epoch == a.epoch
            && a.creator == format!("e{}-a{}", self.epoch, self.attempt)
            && a.kind == Kind::Snapshot
            && a.lane.is_none()
            && a.epoch_dir.is_some()
            && !a.released.contains(&self.consumer())
    }

    // Bind the same open incident across controller generations. Admission of
    // a new set also needs a current-generation request, checked separately.
    pub(in crate::storage) fn current(&self, db: &State, e: &Epoch, a: &Artifact) -> Result<bool> {
        if !self.matches(a)
            || !idle(e)
            || e.epoch != self.epoch
            || e.attempt != self.attempt
            || e.artifacts != self.artifacts
            || self.generation > db.generation
        {
            return Ok(false);
        }
        let Some(case) = crate::repair::lane_incident(db, self.epoch, &self.ticket)? else {
            return Ok(false);
        };
        Ok(case["operation"] == json!(self.original)
            && case["drain_sha256"] == self.drain
            && case["attempt"] == self.attempt
            && case["exhausted"].is_null()
            && case["capture"]["action"]["guard_safe"] == false)
    }

    pub(in crate::storage) fn outbound_fence(&self, s: &Store<'_>, a: &Artifact) -> Result<()> {
        s.fence()?;
        let permit = s
            .repair_batch
            .context("repair requires a fresh controller batch")?;
        let row: String =
            s.db.query_row("SELECT data FROM epochs WHERE epoch=?", [a.epoch], |r| {
                r.get(0)
            })?;
        let e: Epoch = serde_json::from_str(&row)?;
        let open: bool = s.db.query_row(
            "SELECT EXISTS(SELECT 1 FROM tickets WHERE id=? AND epoch=?
             AND result IS NULL AND json_extract(request,'$.attempt')=?)",
            params![self.ticket, a.epoch, e.attempt],
            |r| r.get(0),
        )?;
        ensure!(
            open && permit.id == a.id
                && self.matches(a)
                && (1..=archive::BATCH).contains(&permit.parts)
                && s.parts_left.get().is_some_and(|n| n <= permit.parts)
                && now() < permit.until
                && Instant::now() < permit.end
                && !lanes::paused(s.db)?
                && !get::<bool>(s.db, "drain")?.unwrap_or(false)
                && idle(&e)
                && self.attempt == e.attempt
                && e.artifacts == self.artifacts,
            "repair batch expired, paused or superseded"
        );
        Ok(())
    }

    pub(in crate::storage) fn suspend(&self, a: &mut Artifact) -> Result<()> {
        check_hash(&self.drain)?;
        check_hash(&self.input)?;
        ensure!(
            self.matches(a)
                && a.phase == Retained
                && a.set.is_none()
                && a.manifest.digest()? == self.manifest
                && qualified_pin(a, &self.consumer()),
            "unqualified repair pin"
        );
        a.consumers.remove(&self.consumer());
        a.proofs
            .insert(Gate::NoStagedUsers, sha(&serde_json::to_vec(self)?));
        Ok(())
    }

    pub(super) fn resume(
        &self,
        a: &mut Artifact,
        prior: &BTreeMap<Gate, String>,
        source: &str,
    ) -> Result<()> {
        ensure!(
            self.matches(a)
                && self.manifest == source
                && a.consumers.is_empty()
                && prior.get(&Gate::NoStagedUsers) == Some(&sha(&serde_json::to_vec(self)?)),
            "changed repair pin"
        );
        a.proofs.remove(&Gate::NoStagedUsers);
        a.consumers.insert(self.consumer());
        Ok(())
    }
}

pub(in crate::storage) fn returning(c: &Connection, id: Uuid) -> Result<bool> {
    Ok(c.query_row("SELECT json_extract(data,'$.set.repair.ticket') IS NOT NULL FROM storage_artifacts WHERE id=?", [id.to_string()],|r|r.get(0))?)
}

// A restart without lane agents must not let the ordinary queue resolve
// the ticket while its pin is still carried by storage.
pub(crate) fn in_transit(c: &Connection, epoch: u64, ticket: &str) -> Result<bool> {
    Ok(c.query_row(
        "SELECT EXISTS(SELECT 1 FROM storage_artifacts
        WHERE id=(SELECT json_extract(data,'$.artifacts[0]') FROM epochs WHERE epoch=?)
          AND json_extract(data,'$.set.repair.ticket')=? AND
        (json_extract(data,'$.phase')!='Cleared' OR EXISTS
         (SELECT 1 FROM json_each(data,'$.consumers') WHERE value GLOB 'controller-*')))",
        params![epoch, ticket],
        |r| r.get(0),
    )?)
}

fn qualified_pin(a: &Artifact, consumer: &str) -> bool {
    a.consumers.len() == 1
        && a.consumers.contains(consumer)
        && !a.released.contains(consumer)
        && a.proofs.len() == 3
        && a.proofs.contains_key(&Gate::Drained)
        && a.proofs.contains_key(&Gate::RestartQualified)
        && a.proofs.get(&Gate::SafeForScratch) == a.proofs.get(&Gate::RestartQualified)
        && a.proofs.values().all(|v| check_hash(v).is_ok())
}

// Inventory never grants authority. The agent, source receipt and physical
// identity are rechecked at selection, independently of the displayed queue.
pub(in crate::storage) fn candidate(a: &Artifact, e: &Epoch) -> bool {
    idle(e)
        && e.artifacts[0] == a.id
        && e.epoch == a.epoch
        && a.epoch_dir.is_some()
        && a.lane.is_none()
        && a.creator == format!("e{}-a{}", e.epoch, e.attempt)
        && a.phase == Retained
        && a.kind == Kind::Snapshot
        && a.set.is_none()
        && qualified_pin(a, &format!("replay-{}-{}", e.epoch, e.attempt))
}

fn idle(e: &Epoch) -> bool {
    e.phase == Stage::Repair
        && !e.imported
        && !e.held
        && !e.audit
        && !e.prior_verified
        && e.operation.is_none()
        && e.owner.is_none()
        && e.inventory == "missing"
        && e.landed.is_none()
        && e.archive_bytes == 0
        && e.artifacts.len() == 3
}

fn request(db: &State, s: &Store<'_>, a: &Artifact) -> Result<Option<Pin>> {
    let e = db.epoch(a.epoch)?;
    if !candidate(a, &e)
        || !crate::engine::ready_for_dispatch(db, &e)?
        || lane::local_until(db, &e, now())? != Some(0)
    {
        return Ok(None);
    }
    let ticket:String = db.conn.query_row(
        "SELECT id FROM tickets WHERE epoch=? AND result IS NULL AND json_extract(request,'$.attempt')=?",
        params![e.epoch,e.attempt], |r|r.get(0))?;
    let queue =
        get::<serde_json::Value>(&db.conn, &format!("repair:{ticket}"))?.unwrap_or_default();
    let session =
        get::<serde_json::Value>(&db.conn, &format!("lane-agent:{ticket}"))?.unwrap_or_default();
    if !queue["ready"].is_null()
        || !queue["running"].is_null()
        || !queue["handback"].is_null()
        || !session["review"].is_null()
        || !session["generation"].is_null()
        || session["status"] != "capacity offload requested"
        || diagnostic::evidence(db, e.epoch, &ticket)?.is_some_and(|d| {
            !matches!(
                d["state"].as_str(),
                Some(
                    "failed"
                        | "completed"
                        | "time_limit"
                        | "stalled"
                        | "memory_limit"
                        | "disk_limit"
                        | "pressure_yield"
                        | "setup_failed"
                )
            )
        })
    {
        return Ok(None);
    }
    let Some(old) = crate::repair::diagnostic_source(db, &e, &ticket)? else {
        return Ok(None);
    };
    let Some(case) = crate::repair::lane_incident(db, e.epoch, &ticket)? else {
        return Ok(None);
    };
    let file = diagnostic::acquired_snapshot(db, &e, &old)?;
    let pin = Pin {
        ticket,
        original: old.id,
        attempt: e.attempt,
        epoch: e.epoch,
        artifacts: e.artifacts.as_slice().try_into()?,
        drain: case["drain_sha256"]
            .as_str()
            .context("missing repair drain")?
            .into(),
        input: sha(&serde_json::to_vec(&file)?),
        manifest: a.manifest.digest()?,
        generation: db.generation,
    };
    if let Some(status) = &e.status {
        if !status["file"].is_null() || status["origin_attempt"] != e.attempt {
            return Ok(None);
        }
        if let Some(diag) = status.get("diagnostic") {
            // A private reproduction can own dashboard progress while the
            // original failed replay still owns the recoverable input.
            if diag["original"] != json!(old.id)
                || diag["ticket"] != pin.ticket
                || status.get("predecessor_sha256").is_some()
                || crate::r2::export_predecessor(db, &e)?["drain"]["diagnostic_drain_sha256"]
                    .is_null()
            {
                return Ok(None);
            }
        } else if status["operation_id"] != json!(old.id) {
            return Ok(None);
        }
    }
    if !pin.current(db, &e, a)? {
        return Ok(None);
    }
    s.verify_dir(a)?;
    s.check_tree(a)?;
    ensure!(
        file.identity == (&fs::symlink_metadata(&file.path)?).into()
            && s.snapshot_matches(a, &file),
        "changed repair snapshot"
    );
    Ok(Some(pin))
}

impl Store<'_> {
    fn snapshot_matches(&self, a: &Artifact, file: &FileProof) -> bool {
        self.disk_path(a) == file.path.parent().unwrap_or(Path::new(""))
            && a.manifest.0.iter().all(|entry| {
                entry.directory
                    || entry.path == ".snapshot-intent-v1.json"
                    || file.path.file_name().and_then(|v| v.to_str()) == Some(entry.path.as_str())
            })
            && a.manifest.0.iter().any(|entry| {
                !entry.directory
                    && entry.path.as_str()
                        == file.path.file_name().and_then(|x| x.to_str()).unwrap_or("")
                    && entry.size == file.bytes
                    && entry.hash == file.sha256
                    && entry.mode == file.identity.mode & 0o777
                    && entry.mode & 0o222 == 0
            })
    }

    pub(crate) fn checked_repair_return(&self, id: Uuid, original: Uuid) -> Result<()> {
        let a = self.load(id)?;
        let set = a.set.as_ref().context("missing restored snapshot set")?;
        let pin = set.repair.as_ref().context("missing restored replay pin")?;
        let controller = set.controller()?.context("manual snapshot return")?;
        ensure!(
            a.phase == Cleared
                && pin.matches(&a)
                && pin.original == original
                && set.accepted(&controller)
                && a.released.contains(&controller)
                && a.consumers == BTreeSet::from([pin.consumer()])
                && !a.proofs.contains_key(&Gate::NoStagedUsers),
            "unconfirmed repair return"
        );
        self.verify_dir(&a)?;
        self.check_tree(&a)
    }

    // A snapshot can rotate through scratch while waiting for its first
    // replay. No replay consumer existed then, so there was no suspended
    // repair pin. This path only supplies a private diagnostic copy.
    pub(crate) fn rebind_diagnostic_snapshot(
        &self,
        e: &Epoch,
        replay: &Order,
        file: &mut FileProof,
    ) -> Result<()> {
        let id = *e.artifacts.first().context("no snapshot")?;
        let a = self.load(id)?;
        let set = a.set.as_ref().context("missing restored snapshot set")?;
        if set.repair.is_some() {
            return self.rebind_repair_snapshot(e, replay.id, file);
        }
        ensure!(idle(e), "unrelated pre-replay snapshot");
        self.bind_pre_replay(&a, e, &e.artifacts, replay, file)
    }

    // The diagnostic passes the current assignment. A restart has already
    // detached its original triplet, so its caller must supply the exact
    // assignment from the supersession and failed operation instead.
    fn bind_pre_replay(
        &self,
        a: &Artifact,
        e: &Epoch,
        ids: &[Uuid],
        replay: &Order,
        file: &mut FileProof,
    ) -> Result<()> {
        let consumer = format!("replay-{}-{}", e.epoch, e.attempt);
        ensure!(
            ids.len() == 3
                && a.id == ids[0]
                && a.phase == Cleared
                && a.epoch == e.epoch
                && a.creator == format!("e{}-a{}", e.epoch, e.attempt)
                && a.released.contains(&a.creator)
                && a.kind == Kind::Snapshot
                && a.epoch_dir.is_some()
                && a.lane.is_none()
                && qualified_pin(a, &consumer)
                && matches!(replay.action, Action::Replay)
                && replay.node == self.node
                && replay.attempt == e.attempt
                && replay.plan.epoch == e.epoch
                && replay.plan.snapshot_path() == file.path
                && replay.plan.cache_path() == self.recorded_path(ids[1])?
                && replay.plan.output_dir() == self.recorded_path(ids[2])?
                && self.snapshot_matches(a, file),
            "unrelated pre-replay snapshot"
        );
        self.check_pre_replay_return(a, replay, file, &consumer)?;
        self.verify_dir(a)?;
        self.check_tree(a)?;
        let identity = (&fs::symlink_metadata(&file.path)?).into();
        self.check_tree(a)?;
        file.identity = identity;
        Ok(())
    }

    /// Check a superseded snapshot without changing its pin or its old
    /// acquisition receipt. Repair loans still need their own original pin.
    /// Only the first ordinary replay can have a pre-replay return instead.
    pub(crate) fn checked_retry_return(
        &self,
        db: &State,
        e: &Epoch,
        ids: &[Uuid; 3],
        replay: &Order,
    ) -> Result<Option<FileProof>> {
        let a = self.load(ids[0])?;
        if a.set
            .as_ref()
            .context("missing restored snapshot set")?
            .repair
            .is_some()
        {
            self.checked_repair_return(ids[0], replay.id)?;
            return Ok(None);
        }
        let file = self.returned_first_input(db, e, ids, replay, &a)?;
        // This runs on the paced storage thread. Re-read the whole archive
        // (including every part digest) under its scan/cancellation budget.
        ensure!(
            self.snapshot_tree(&a)? == a.manifest,
            "changed returned snapshot"
        );
        self.check_tree(&a)?;
        Ok(Some(file))
    }

    pub(crate) fn confirm_retry_return(
        &self,
        db: &State,
        e: &Epoch,
        ids: &[Uuid; 3],
        replay: &Order,
        expected: &FileProof,
    ) -> Result<()> {
        let a = self.load(ids[0])?;
        ensure!(
            self.returned_first_input(db, e, ids, replay, &a)? == *expected,
            "returned snapshot changed during cache review"
        );
        Ok(())
    }

    fn returned_first_input(
        &self,
        db: &State,
        e: &Epoch,
        ids: &[Uuid; 3],
        replay: &Order,
        a: &Artifact,
    ) -> Result<FileProof> {
        ensure!(
            e.attempt == 1
                && !crate::replay::modern_epoch(e.epoch)
                && replay.plan.bootstrap_handoff.is_none()
                && matches!(e.phase, Stage::Reconcile | Stage::Planned)
                && e.artifacts.is_empty()
                && db.epoch(e.epoch)? == *e
                && !self.db.query_row::<bool, _, _>(
                    "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND
                     (result IS NULL OR kind NOT IN ('preflight','acquire','warmup','diagnostic')
                      OR (kind='warmup' AND id<>?2)))",
                    params![e.epoch, replay.id.to_string()],
                    |row| row.get(0),
                )?,
            "not the sole superseded first replay"
        );
        let mut file = diagnostic::acquired_snapshot(db, e, replay)?;
        self.bind_pre_replay(a, e, ids, replay, &mut file)?;
        self.cleared_before(a, replay.issued)?;
        Ok(file)
    }

    // A fresh spill must not hide an unfinished predecessor. Use the same
    // complete key reconstruction as final compaction for every rotation.
    pub(in crate::storage) fn cleared_before(
        &self,
        a: &Artifact,
        cutoff: i64,
    ) -> Result<BTreeMap<Uuid, usize>> {
        let mut sets = BTreeMap::new();
        crate::storage::forget::cleared_sets(self.db, &self.node, a, &mut sets)?;
        ensure!(!sets.is_empty(), "missing cleared snapshot history");
        for (set, count) in &sets {
            ensure!(
                *count >= 2
                    && self.db.query_row::<usize, _, _>(
                        "SELECT count(*) FROM storage_objects WHERE set_id=?1
                 AND absent_at BETWEEN 1 AND ?2 AND uploaded_at BETWEEN 1 AND absent_at",
                        params![set.to_string(), cutoff],
                        |row| row.get(0)
                    )? == *count,
                "unconfirmed pre-replay scratch cleanup"
            );
        }
        Ok(sets)
    }

    // This is a read-only review of a closed loan. The original ticket
    // cannot be reopened to authorize a second transfer.
    pub(in crate::storage) fn landed_return(
        &self,
        a: &Artifact,
        replay: &Order,
        ids: &[Uuid; 3],
        drain: &str,
    ) -> Result<()> {
        let n = a.epoch;
        let consumer = format!("replay-{n}-1");
        let file =
            diagnostic::acquired_for_attempt(self.db, n, 1, replay.plan.snapshot.size, replay)?;
        ensure!(
            a.id == ids[0]
                && a.kind == Kind::Snapshot
                && a.epoch_dir.is_some()
                && replay.attempt == 1
                && replay.plan.epoch == n
                && replay.node == self.node
                && matches!(replay.action, Action::Replay)
                && !crate::replay::modern_epoch(n)
                && replay.plan.bootstrap_handoff.is_none()
                && a.creator == format!("e{n}-a1")
                && a.released.contains(&a.creator)
                && self.snapshot_matches(a, &file)
                && !a.released.contains(&consumer)
                && a.consumers.contains(&consumer)
                && a.proofs.len() == 3
                && a.proofs.contains_key(&Gate::Drained)
                && a.proofs.contains_key(&Gate::RestartQualified)
                && a.proofs.get(&Gate::SafeForScratch) == a.proofs.get(&Gate::RestartQualified)
                && a.proofs.values().all(|v| check_hash(v).is_ok()),
            "unrelated superseded snapshot return"
        );
        let set = a.set.as_ref().context("missing returned snapshot")?;
        let Some(pin) = &set.repair else {
            if a.phase == Cleared {
                self.check_pre_replay_return(a, replay, &file, &consumer)?;
            } else {
                // Recovery rechecks the installation. The original pin was
                // the journal head before the immutable removal intent.
                self.checked_snapshot_installation(a, replay, &file)?;
            }
            self.cleared_before(a, replay.issued)?;
            return Ok(());
        };
        let (released, durable) = self.checked_snapshot_installation(a, replay, &file)?;
        let (controller, source, _): (String, String, String) = serde_json::from_str(&released)?;
        let at = a
            .version
            .checked_sub(u64::from(a.phase == Removing))
            .context("missing restore version")?;
        let raw:String=self.db.query_row(
            "SELECT i.proof FROM storage_journal i
             JOIN storage_journal r ON r.id=i.id AND r.version=?2 AND r.event='released restored snapshot'
             JOIN storage_journal d ON d.id=i.id AND d.version=r.version-1 AND d.event='all scratch keys confirmed absent'
             JOIN tickets t ON t.id=?5 AND t.epoch=?6 AND t.result IS NOT NULL
             WHERE i.id=?1 AND i.event='local removal intent' AND i.version < d.version
               AND r.proof=?3 AND d.proof=?4 AND json_extract(t.request,'$.attempt')=1
             ORDER BY i.version DESC LIMIT 1",
            params![a.id.to_string(),at,released,durable,pin.ticket,n],|r|r.get(0))?;
        let (prior, _, mut proofs): (String, Option<u64>, BTreeMap<Gate, String>) =
            serde_json::from_str(&raw)?;
        ensure!(
            pin.matches(a)
                && pin.original == replay.id
                && pin.artifacts == *ids
                && pin.drain == drain
                && pin.input == sha(&serde_json::to_vec(&file)?)
                && pin.manifest == source
                && prior == source
                && set.accepted(&controller)
                && a.released.contains(&controller)
                && proofs.remove(&Gate::NoStagedUsers) == Some(sha(&serde_json::to_vec(pin)?))
                && proofs == a.proofs,
            "changed superseded repair loan"
        );
        let landed: i64 = self
            .db
            .query_row("SELECT at FROM landings WHERE epoch=?", [n], |r| r.get(0))?;
        self.cleared_before(a, landed)?;
        Ok(())
    }

    // Only an accepted controller restore may replace the download's inode.
    // The original receipt remains immutable. The child hashes the copy again.
    pub(crate) fn rebind_repair_snapshot(
        &self,
        e: &Epoch,
        original: Uuid,
        file: &mut FileProof,
    ) -> Result<()> {
        let id = *e.artifacts.first().context("no snapshot")?;
        self.checked_repair_return(id, original)?;
        let a = self.load(id)?;
        let pin = a
            .set
            .as_ref()
            .and_then(|s| s.repair.as_ref())
            .context("no repair pin")?;
        ensure!(
            e.epoch == pin.epoch
                && e.attempt == pin.attempt
                && e.artifacts == pin.artifacts
                && pin.input == sha(&serde_json::to_vec(&*file)?)
                && self.snapshot_matches(&a, file),
            "unrelated repair input"
        );
        file.identity = (&fs::symlink_metadata(&file.path)?).into();
        self.check_tree(&a)
    }
}

const WINDOW: u64 = 60;
const WIDTH: &str = "repair_outbound_width";
// Local block buffers, authenticated readback, encryption and compression
// can coexist. Charge six full volume buffers per slot above the RAM floor.
const PART_RAM: u64 = 6 * archive::VOLUME as u64;

#[derive(Clone, Copy)]
pub(in crate::storage) struct Permit {
    id: Uuid,
    until: i64,
    end: Instant,
    parts: usize,
}

fn batch_width(ram: u64, floor: u64, target: usize) -> usize {
    let slots = ram.saturating_sub(floor) / PART_RAM;
    target.clamp(1, archive::BATCH).min(slots as usize)
}

// Only tune the next wave. Unknown PUT outcomes must first go through
// ordinary exact-key reconciliation. A full wave never gets extra time.
fn next_width(parts: usize, elapsed: Duration, success: bool) -> usize {
    if !success || elapsed.as_secs() >= WINDOW * 3 / 4 {
        (parts / 2).max(1)
    } else if elapsed.as_secs() < WINDOW / 2 {
        (parts + 1).min(archive::BATCH)
    } else {
        parts
    }
}

#[derive(Default, Serialize, Deserialize)]
struct Writers {
    generation: i64,
    at: i64,
    rates: BTreeMap<Uuid, (i64, u64, Option<u64>)>,
}

// Use the positive changes for individual workers as well as the filesystem
// delta. A concurrent truncation must not cancel a different writer's growth.
fn measured_rate(db: &State, t: i64) -> Result<Option<u64>> {
    let previous = get::<Writers>(&db.conn, "repair_outbound_writers")?.unwrap_or_default();
    let mut current = Writers {
        generation: db.generation,
        at: t,
        ..Default::default()
    };
    let mut complete =
        previous.generation == db.generation && (0..=60).contains(&(t - previous.at));
    let mut rate = 0u64;
    for e in db.epochs()? {
        let Some(id) = e.operation else {
            if e.owner.as_ref().is_some_and(|o| !o.remote)
                && !crate::legacy_exit::idle_claim(db, &e)
            {
                return Ok(None);
            }
            continue;
        };
        let Some(owner) = e.owner.as_ref().filter(|o| o.matched && !o.remote) else {
            return Ok(None);
        };
        let text: String = db.conn.query_row(
            "SELECT spec FROM effects WHERE id=? AND epoch=? AND result IS NULL",
            params![id.to_string(), e.epoch],
            |r| r.get(0),
        )?;
        let order: Order = serde_json::from_str(&text)?;
        if order.id != id
            || order.plan.epoch != e.epoch
            || order.attempt != e.attempt
            || order.node != db.config.node
            || order.dir != db.dir.join("ops").join(id.to_string())
            || !matches!(
                (&order.action, e.phase),
                (Action::Replay, Stage::Generate)
                    | (Action::DiagnosticReplay { .. }, Stage::Repair)
            )
        {
            return Ok(None);
        }
        let Check::Running(live, Some(progress)) = order.check()? else {
            return Ok(None);
        };
        if *live != *owner
            || progress.phase != Stage::Generate
            || !progress.live_child(&live)?
            || progress.sample.fresh_through(now()).is_none()
        {
            return Ok(None);
        }
        let at = progress.sample.at;
        let used = progress.sample.resident;
        let bytes = match previous.rates.get(&id).copied() {
            Some((last, prior, prior_rate)) if (1..=60).contains(&(at - last)) => Some(
                used.saturating_sub(prior)
                    .div_ceil((at - last) as u64)
                    .max(prior_rate.unwrap_or(0) / 2),
            ),
            Some((last, prior, prior_rate)) if last == at && prior == used => prior_rate,
            _ => None,
        };
        current.rates.insert(id, (at, used, bytes));
        complete &= bytes.is_some();
        rate = rate.saturating_add(bytes.unwrap_or(0));
    }
    state::put(&db.conn, "repair_outbound_writers", &current)?;
    Ok(complete.then_some(rate))
}

// This is a read-only stream of an existing file, never a restore or a
// production fit. Give one set a bounded network window. Keep the full host
// floor including guard, staging, and at least one further guard for growth.
// Charge twice the measured aggregate over the entire window if larger.
fn outbound_growth(d: &DiskPressure, l: &Limits, rate: u64, repair_active: bool) -> u64 {
    d.write_bytes_per_sec
        .max(rate)
        .saturating_mul(2 * WINDOW)
        .max(l.guard_margin)
        .saturating_add(if repair_active { l.staging } else { 0 })
}

pub(super) struct Batch {
    id: Uuid,
    pin: Pin,
    fresh: bool,
    until: i64,
}

// No admission or restore can borrow this fit. An existing repair upload must
// not be merged into the normal parallel group, even if its request expired.
pub(super) fn select(
    s: &Store<'_>,
    db: &State,
    rows: &[StorageSummary],
    d: &DiskPressure,
    assigned: Option<&BTreeSet<u64>>,
    intake: &state::Intake,
    until: i64,
) -> Result<Option<Batch>> {
    let mut pending = 0;
    let mut resumed = None;
    for r in rows.iter().filter(|r| r.phase.transfer_pending()) {
        pending += 1;
        if matches!(
            r.phase,
            Reserved | Uploading | Verifying | Parked | Evicting
        ) && let Some(pin) = s.load(r.id)?.set.and_then(|set| set.repair)
        {
            resumed = Some(Batch {
                id: r.id,
                pin,
                fresh: false,
                until,
            });
        }
    }
    if resumed.is_some() {
        ensure!(pending == 1, "concurrent repair transfer");
        return Ok(resumed);
    }
    if pending > 0
        || d.restore_overlap != 0
        || d.available > d.floor.saturating_add(d.committed_growth)
        || db.paused()?
        || get::<bool>(&db.conn, "drain")?.unwrap_or(false)
    {
        return Ok(None);
    }
    // Prefer a snapshot that already had a reproduction. Ties use size then UUID.
    let mut best = None;
    for r in rows.iter().filter(|r| {
        r.kind == Kind::Snapshot
            && r.phase == Retained
            && r.consumers.len() == 1
            && intake.includes(r.epoch)
            && assigned.is_some_and(|set| set.contains(&r.epoch))
    }) {
        let a = s.load(r.id)?;
        if let Some(pin) = request(db, s, &a)? {
            let reproduced=db.conn.query_row::<bool,_,_>(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=? AND kind='diagnostic' AND json_extract(spec,'$.attempt')=?)",
                params![pin.epoch,pin.attempt],|r|r.get(0))?;
            let score = (reproduced, r.bytes, r.id);
            if best.as_ref().is_none_or(|(k, _)| *k < score) {
                best = Some((
                    score,
                    Batch {
                        id: a.id,
                        pin,
                        fresh: true,
                        until,
                    },
                ));
            }
        }
    }
    Ok(best.map(|(_, b)| b))
}

pub(super) fn restore(a: &Artifact, l: &Limits, t: i64, objects: Option<u64>) -> Result<Restore> {
    // Repatriation also leaves a full spare diagnostic copy and guard.
    // An expiring request alone must not trigger a pressure/restore loop.
    let bytes = a.manifest.logical();
    let peak = bytes
        .checked_mul(2)
        .and_then(|v| v.checked_add(l.staging))
        .and_then(|v| v.checked_add(l.guard_margin.max(l.staging)))
        .context("repair return overflow")?;
    Ok(Restore {
        id: a.id,
        start: t,
        seconds: scratch_seconds(bytes, objects, l),
        peak,
    })
}

impl Batch {
    pub(super) fn epoch(&self) -> u64 {
        self.pin.epoch
    }
    pub(super) fn issue(
        &self,
        s: &mut Store<'_>,
        db: &State,
        plan: &Plan,
        l: &Limits,
        d: &DiskPressure,
        b: &mut R2Scratch,
    ) -> Result<bool> {
        let t = now();
        let deferred = |reason: &str| -> Result<bool> {
            state::put(
                &db.conn,
                "rotation_decisions",
                &json!({"generation":db.generation,
                "items":{(self.id.to_string()):reason}}),
            )?;
            Ok(false)
        };
        let mut a = s.load(self.id)?;
        let e = db.epoch(self.pin.epoch)?;
        ensure!(
            self.pin.current(db, &e, &a)?
                && !lanes::paused(&db.conn)?
                && a.controller_manifest_fits(b.scope())?,
            "repair custody changed"
        );
        if db.paused()? || get::<bool>(&db.conn, "drain")?.unwrap_or(false) {
            return Ok(false);
        }
        b.cleanup_authority()?;
        let Some(rate) = measured_rate(db, t)? else {
            return deferred("awaiting two fresh samples from every active writer");
        };
        let growth = outbound_growth(d, l, rate, crate::repair::active(db) > 0);
        if !(0..=70).contains(&(now() - plan.at))
            || d.overrun
            || (fs2::available_space(&s.root)? as u128)
                < d.floor as u128 + growth as u128 + l.staging as u128
        {
            return deferred("awaiting outbound staging and measured writer headroom");
        }
        let target = get::<(Uuid, usize)>(&db.conn, WIDTH)?
            .filter(|(id, _)| *id == self.id)
            .map_or(2, |(_, width)| width);
        let ram = planner::host(&s.root)?.ram;
        let parts = batch_width(ram, l.ram_floor, target);
        if parts == 0 {
            return deferred("awaiting outbound memory headroom");
        }
        let start = Instant::now();
        let end = start + Duration::from_secs(WINDOW);
        b.deadline = Some(end);
        s.repair_batch = Some(Permit {
            id: a.id,
            until: self.until.min(t + WINDOW as i64),
            end,
            parts,
        });
        s.parts_left.set(Some(parts));
        let r = Reservation {
            receipt: state::evidence(
                &db.conn,
                e.epoch,
                "repair-outbound-batch",
                &json!({"id":self.id,"pin":self.pin,"plan":plan.id,"at":t,"generation":db.generation,
                    "floor":d.floor,"growth":growth,"staging":l.staging,"seconds":WINDOW,
                    "parts":parts,"available_ram":ram,"ram_floor":l.ram_floor,"ram_per_part":PART_RAM}),
            )?,
            expires_at: t + WINDOW as i64,
            other_growth: growth,
            floor: d.floor,
            staging: l.staging,
        };
        if self.fresh {
            // Only a current offload request may reclaim idle build output.
            // If that clears the pressure, leave the snapshot in place.
            if lane::local_until(db, &e, now())? != Some(0) {
                return deferred("repair request expired or critical pressure cleared");
            }
            crate::recovery::clear_idle_targets(&db.dir, e.epoch)?;
            if lane::local_until(db, &e, now())? != Some(0) {
                return deferred("repair request expired or critical pressure cleared");
            }
            let cursor = a
                .proofs
                .get(&Gate::RestartQualified)
                .context("missing snapshot proof")?
                .clone();
            a = s.reserve_automatic(a.id, cursor, r, b, Some(self.pin.clone()))?;
            state::put(
                &db.conn,
                "storage_choice",
                &json!({"action":"spill","artifact":a.id,
                "epoch":e.epoch,"at":t,"plan":plan.id,"allocated_bytes":a.manifest.allocated(),
                "spill_group":[a.id],"repair":true}),
            )?;
        } else {
            ensure!(
                a.set
                    .as_ref()
                    .context("lost repair set")?
                    .automatic(&a, b.scope())?,
                "manual repair return"
            );
            s.renew(&mut a, r)?;
        }
        state::put(
            &db.conn,
            "rotation_decisions",
            &json!({"generation":db.generation,"items":{}}),
        )?;
        let result = s.resume(&mut a, b);
        let success = result.is_ok()
            || result
                .as_ref()
                .is_err_and(|err| err.is::<scratch::BatchComplete>());
        let next = next_width(parts, start.elapsed(), success);
        db.transaction(|c| state::put(c, WIDTH, &(self.id, next)))?;
        result?;
        Ok(true)
    }
}

#[cfg(test)]
impl Store<'_> {
    // Exercise a real repair parking/return round trip against the in-memory
    // scratch backend while the failed ticket still owns its replay input.
    pub(crate) fn test_return_loan(
        &mut self,
        e: &Epoch,
        replay: &Order,
        ticket: String,
        drain: String,
    ) -> Result<()> {
        use crate::storage::tests::{Backend, reserve};
        self.probe = Some(|_| Ok(()));
        let id = e.artifacts[0];
        let file = diagnostic::acquired_for_attempt(
            self.db,
            e.epoch,
            e.attempt,
            e.snapshot_bytes,
            replay,
        )?;
        let a = self.load(id)?;
        let pin = Pin {
            ticket,
            original: replay.id,
            attempt: e.attempt,
            epoch: e.epoch,
            artifacts: e.artifacts.as_slice().try_into()?,
            drain,
            input: sha(&serde_json::to_vec(&file)?),
            manifest: a.manifest.digest()?,
            generation: replay.generation,
        };
        let mut scope = Backend::new().scope().clone();
        scope.node.clone_from(&self.node);
        let b = Backend::for_scope(scope);
        let cursor = a.proofs[&Gate::RestartQualified].clone();
        self.repair_batch = Some(Permit {
            id,
            until: now() + 60,
            end: Instant::now() + Duration::from_secs(60),
            parts: archive::BATCH,
        });
        self.parts_left.set(Some(archive::BATCH));
        let mut a = self.reserve_automatic(id, cursor, reserve(), &b, Some(pin))?;
        for _ in 0..6 {
            self.parts_left.set(Some(archive::BATCH));
            match self.resume(&mut a, &b) {
                Err(error) if error.is::<scratch::BatchComplete>() => continue,
                result => {
                    result?;
                    break;
                }
            }
        }
        self.parts_left.set(None);
        self.repair_batch = None;
        assert_eq!(a.phase, RemoteOnly);
        let set = a.set.as_ref().unwrap().id()?;
        self.restore(id, set, reserve(), &b)?;
        let consumer = format!("controller-{set}");
        let receipt = state::evidence(
            self.db,
            e.epoch,
            "storage-restore-installed",
            &json!({
            "consumer":consumer,"epoch_version":e.version,"set":set,"artifact":id,
            "installed":self.load(id)?.manifest.digest()?,"node":self.node}),
        )?;
        self.accept_restore(id, set, &consumer, &receipt, &b)?;
        release_cleared(self, &self.sweep()?)?;
        assert_eq!(b.object_count(), 0);
        self.checked_repair_return(id, replay.id)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::storage::tests::{Backend, reserve};
    use std::os::unix::fs::PermissionsExt;

    #[test]
    fn repair_wave_shares_ram_and_backs_off_on_slow_or_failed_requests() {
        let floor = Limits::default().ram_floor;
        assert_eq!(batch_width(0, floor, 4), 0);
        assert_eq!(batch_width(floor + PART_RAM - 1, floor, 4), 0);
        for n in 1..=archive::BATCH {
            assert_eq!(
                batch_width(floor + n as u64 * PART_RAM, floor, usize::MAX),
                n
            );
        }
        assert_eq!(batch_width(u64::MAX, floor, usize::MAX), archive::BATCH);
        assert_eq!(batch_width(u64::MAX, floor, 2), 2);
        let fast = Duration::from_secs(20);
        assert_eq!(next_width(2, fast, true), 3);
        assert_eq!(next_width(4, fast, true), 4);
        assert_eq!(next_width(3, Duration::from_secs(35), true), 3);
        assert_eq!(next_width(4, Duration::from_secs(45), true), 2);
        assert_eq!(next_width(4, fast, false), 2);
        assert_eq!(next_width(2, fast, false), 1);
        assert_eq!(next_width(1, fast, false), 1);
    }

    #[test]
    fn outbound_window_does_not_spend_the_floor_or_admit_a_restore() {
        let l = Limits::default();
        let mut disk = DiskPressure {
            floor: 232_000_000_000,
            committed_growth: 264_116_530_246,
            available: 360_000_000_000,
            write_bytes_per_sec: 140_000_000,
            ..Default::default()
        };
        let growth = outbound_growth(&disk, &l, 357_260_086, false);
        assert_eq!(growth, 357_260_086 * 120);
        assert!(disk.floor + growth + l.staging < disk.available);
        assert!(disk.floor + disk.committed_growth > disk.available);
        assert_eq!(
            outbound_growth(&disk, &l, 0, true),
            l.guard_margin + l.staging
        );
        disk.write_bytes_per_sec = 1_400_000_000;
        assert!(disk.floor + outbound_growth(&disk, &l, 0, false) > disk.available);
        assert_eq!(outbound_growth(&disk, &l, u64::MAX, true), u64::MAX);
    }

    #[test]
    fn only_one_drained_attempt_can_lend_its_input_and_get_it_back() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let campaign =
            state::Campaign::new("test-node".into(), 296, 296, tmp.path().join("managed"))?;
        let db = State::open(&tmp.path().join("state"), Some(campaign), true)?;
        state::put(&db.conn, "pause", &false)?;
        let mut s = managed_store(&db)?;
        s.probe = Some(|_| Ok(()));
        let id = s.allocate_epoch(296, Kind::Snapshot, "e296-a1")?;
        let path = s.begin(id)?.join("snapshot");
        let bytes = b"checked input";
        fs::write(&path, bytes)?;
        fs::set_permissions(&path, fs::Permissions::from_mode(0o400))?;
        let mut file = FileProof {
            path: path.clone(),
            bytes: bytes.len() as u64,
            sha256: sha(bytes),
            identity: (&fs::symlink_metadata(&path)?).into(),
        };
        let mut e = db.epoch(296)?;
        e.artifacts = vec![id, Uuid::new_v4(), Uuid::new_v4()];
        e.attempt = 1;
        e.phase = Stage::Repair;
        e.inventory = "missing".into();
        let pin = Pin {
            ticket: "open".into(),
            original: Uuid::new_v4(),
            attempt: e.attempt,
            epoch: e.epoch,
            artifacts: e.artifacts.as_slice().try_into()?,
            drain: sha(b"drained"),
            input: sha(&serde_json::to_vec(&file)?),
            manifest: s.close(id)?,
            generation: db.generation,
        };
        let cursor = sha(b"cursor");
        for gate in [
            Gate::Drained,
            Gate::NoStagedUsers,
            Gate::SafeForScratch,
            Gate::RestartQualified,
        ] {
            s.prove(id, gate, &cursor)?;
        }
        db.save(&mut e, "failed attempt")?;
        db.conn.execute(
            "INSERT INTO tickets VALUES('open',296,'incident',?,NULL)",
            [json!({"attempt":1}).to_string()],
        )?;
        s.pin(id, &pin.consumer())?;
        let b = Backend::new();
        assert!(candidate(&s.load(id)?, &e));
        let mut changed = e.clone();
        changed.held = true;
        assert!(!candidate(&s.load(id)?, &changed));
        changed = e.clone();
        changed.operation = Some(Uuid::new_v4());
        assert!(!candidate(&s.load(id)?, &changed));
        changed = e.clone();
        changed.imported = true;
        assert!(!candidate(&s.load(id)?, &changed));
        changed = e.clone();
        changed.archive_bytes = 1;
        assert!(!candidate(&s.load(id)?, &changed));
        let lease = Permit {
            id,
            until: now() + 60,
            end: Instant::now() + Duration::from_secs(60),
            parts: 1,
        };
        s.repair_batch = Some(lease);
        s.parts_left.set(Some(1));
        let lend = |p| s.reserve_automatic(id, cursor.clone(), reserve(), &b, Some(p));
        assert!(
            s.reserve_automatic(id, cursor.clone(), reserve(), &b, None)
                .is_err()
        );
        assert!(
            lend(Pin {
                attempt: 2,
                ..pin.clone()
            })
            .is_err()
        );
        assert!(
            lend(Pin {
                manifest: sha(b"wrong"),
                ..pin.clone()
            })
            .is_err()
        );
        let mut a = s.load(id)?;
        a.proofs.remove(&Gate::RestartQualified);
        assert!(pin.suspend(&mut a).is_err());
        assert!(!candidate(&a, &e));
        assert!(a.consumers.contains(&pin.consumer()));
        s.pin(id, "independent-user")?;
        assert!(lend(pin.clone()).is_err());
        s.release(id, "independent-user")?;
        assert_eq!(s.load(id)?.consumers, BTreeSet::from([pin.consumer()]));
        let mut a = lend(pin.clone())?;
        assert!(returning(&db.conn, id)?);
        let set = a.set.as_ref().unwrap().id()?;
        assert!(a.consumers.is_empty());
        assert!(!a.released.contains(&pin.consumer()));
        s.parts_left.set(Some(1));
        assert!(
            s.resume(&mut a, &b)
                .unwrap_err()
                .is::<scratch::BatchComplete>()
        );
        assert_eq!(b.object_count(), 1);
        assert!(path.exists());
        drop(s);
        let mut s = managed_store(&db)?;
        s.probe = Some(|_| Ok(()));
        assert!(in_transit(&db.conn, 296, "open")?);
        assert!(!in_transit(&db.conn, 296, "other")?);
        s.parts_left.set(Some(1));
        assert!(s.resume(&mut s.load(id)?, &b).is_err());
        for bad in [
            Permit {
                until: now() - 1,
                ..lease
            },
            Permit {
                end: Instant::now(),
                ..lease
            },
            Permit { parts: 0, ..lease },
            Permit {
                parts: archive::BATCH + 1,
                ..lease
            },
            Permit {
                id: Uuid::new_v4(),
                ..lease
            },
        ] {
            s.repair_batch = Some(bad);
            assert!(s.resume(&mut s.load(id)?, &b).is_err());
        }
        s.repair_batch = Some(lease);
        s.parts_left.set(Some(2));
        assert!(s.resume(&mut s.load(id)?, &b).is_err());
        s.parts_left.set(Some(1));
        s.repair_batch = Some(lease);
        state::put(&db.conn, "pause", &true)?;
        assert!(s.resume(&mut s.load(id)?, &b).is_err());
        state::put(&db.conn, "pause", &false)?;
        state::put(&db.conn, "drain", &true)?;
        assert!(s.resume(&mut s.load(id)?, &b).is_err());
        state::put(&db.conn, "drain", &false)?;
        assert_eq!(b.object_count(), 1);
        assert!(
            s.resume(&mut s.load(id)?, &b)
                .unwrap_err()
                .is::<scratch::BatchComplete>()
        );
        assert_eq!(s.load(id)?.phase, Verifying);
        s.parts_left.set(Some(1));
        b.corrupt_next_readback();
        let err = s.resume(&mut s.load(id)?, &b).unwrap_err();
        assert!(!err.is::<scratch::BatchComplete>());
        assert!(path.exists());
        let mut a = s.load(id)?;
        s.repair_batch = Some(Permit {
            parts: archive::BATCH,
            ..lease
        });
        s.parts_left.set(Some(archive::BATCH));
        let result = s.resume(&mut a, &b);
        assert!(
            result
                .as_ref()
                .is_err_and(|e| e.is::<scratch::BatchComplete>())
        );
        assert_eq!(a.phase, Verifying);
        assert_eq!(s.parts_left.get(), Some(archive::BATCH - 2));
        let mut plan = crate::storage::tests::maintenance_plan();
        plan.epochs[0].epoch = e.epoch;
        db.conn.execute(
            "INSERT INTO plans VALUES(1,?,?)",
            params![plan.at, serde_json::to_string(&plan)?],
        )?;
        assert_eq!(
            finish_batch(
                &db,
                &s,
                &Limits::default(),
                Some(Retry::Spill),
                true,
                result
            )?,
            Maintenance::MoreParts
        );
        assert_eq!(get::<u64>(&db.conn, OVERLAP)?, Some(reserve().staging));
        assert!(path.exists());
        s.repair_batch = None;
        assert!(s.resume(&mut a, &b).is_err());
        assert!(path.exists());
        a = s.load(id)?;
        s.repair_batch = Some(lease);
        s.parts_left.set(Some(1));
        s.resume(&mut a, &b)?;
        assert_eq!(s.parts_left.get(), Some(1));
        s.parts_left.set(None);
        assert_eq!(a.phase, RemoteOnly);
        assert!(!path.exists());
        assert_eq!(a.set.as_ref().unwrap().id()?, set);
        let l = Limits::default();
        let r = restore(&a, &l, now(), None)?;
        assert!(r.peak >= 2 * file.bytes + l.staging + l.guard_margin);
        let mut d = DiskPressure {
            floor: 100,
            committed_growth: 300,
            available: r.peak + 399,
            ..Default::default()
        };
        assert!(!r.fits(&d));
        d.available += 1;
        assert!(r.fits(&d));
        s.restore(id, set, reserve(), &b)?;
        assert!(s.checked_repair_return(id, pin.original).is_err());
        s.accept_restore(
            id,
            set,
            &format!("controller-{set}"),
            &sha(b"installed"),
            &b,
        )?;
        assert!(s.checked_repair_return(id, pin.original).is_err());
        release_cleared(&s, &s.sweep()?)?;
        release_cleared(&s, &s.sweep()?)?;
        assert_eq!(s.load(id)?.consumers, BTreeSet::from([pin.consumer()]));
        assert!(!s.load(id)?.released.contains(&pin.consumer()));
        assert!(!in_transit(&db.conn, 296, "open")?);
        assert!(s.checked_repair_return(id, Uuid::new_v4()).is_err());
        assert_eq!(fs::read(&path)?, bytes);
        let mut wrong = file.clone();
        wrong.sha256 = sha(b"wrong");
        assert!(
            s.rebind_repair_snapshot(&e, pin.original, &mut wrong)
                .is_err()
        );
        s.rebind_repair_snapshot(&e, pin.original, &mut file)?;
        assert!(file.identity == (&fs::symlink_metadata(&path)?).into());
        fs::set_permissions(&path, fs::Permissions::from_mode(0o600))?;
        assert!(s.checked_repair_return(id, pin.original).is_err());
        Ok(())
    }
}
