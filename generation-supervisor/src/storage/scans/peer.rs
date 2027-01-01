//! During an ordinary local fingerprint the storage worker owns the flock
//! but makes no changes. Let the controller measure a different live output.
//! The worker may keep reading. It cannot commit the manifest, start an
//! unlink, or release the lock until the report drops its guard.
use super::{Batch, SCAN};
use crate::{
    executor::{Action, Order},
    state::{self, Epoch, State},
    storage::{Artifact, Gate, Kind, Phase, Store, local},
};
use anyhow::{Context, Result, ensure};
use rusqlite::params;
use std::{
    fs::File,
    os::unix::fs::MetadataExt,
    path::PathBuf,
    sync::{Arc, Mutex, MutexGuard},
};
use uuid::Uuid;

#[cfg(test)]
mod tests;

#[derive(Clone, Default)]
pub(super) struct Window {
    active: Arc<Mutex<Option<Hashing>>>,
}

struct Hashing {
    root: File,
    expiry: i64,
    node: String,
    generation: u64,
    epoch: u64,
    id: Uuid,
    kind: Kind,
    input: Option<Input>,
}

// Capture only the input identity under the worker's flock. Fetching a
// retained cache manifest on the controller thread can stall every poll.
struct Input {
    parent: local::Identity,
    dir: local::Identity,
    version: u64,
    drain: Option<String>,
}

impl Input {
    fn capture(a: &Artifact) -> Option<Self> {
        if a.creator != format!("e{}-a1", a.epoch)
            || a.before.is_some()
            || a.after.is_some()
            || a.version == 0
        {
            return None;
        }
        let drain = match (a.kind, a.phase) {
            (Kind::Cache, Phase::Writing)
                if a.manifest.0.is_empty()
                    && a.proofs.is_empty()
                    && a.consumers.len() == 1
                    && a.consumers.contains(&a.creator)
                    && a.released.is_empty() =>
            {
                None
            }
            (Kind::Cache | Kind::Snapshot, Phase::Retained)
                if !a.manifest.0.is_empty() && a.blocker(false).is_none() =>
            {
                let drain = a.proofs.get(&Gate::Obsolete)?;
                if a.proofs.get(&Gate::NoStagedUsers) != Some(drain)
                    || !a.released.contains(&a.creator)
                    || (a.kind == Kind::Cache && a.proofs.get(&Gate::Drained) != Some(drain))
                    || (a.kind == Kind::Snapshot
                        && !a.released.contains(&format!("replay-{}-1", a.epoch)))
                {
                    return None;
                }
                Some(drain.clone())
            }
            _ => return None,
        };
        Some(Self {
            parent: a.epoch_dir.clone()?,
            dir: a.dir.clone()?,
            version: a.version,
            drain,
        })
    }
}

struct End<'a>(&'a Window);

impl Drop for End<'_> {
    fn drop(&mut self) {
        self.0
            .active
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .take();
    }
}

pub(in crate::storage) fn fingerprint<T>(
    store: &Store<'_>,
    a: &Artifact,
    run: impl FnOnce() -> Result<T>,
) -> Result<T> {
    SCAN.with(|cell| {
        let Some(budget) = cell.get() else {
            return run();
        };
        if a.epoch_dir.is_none()
            || a.lane.is_some()
            || a.set.is_some()
            || a.checkout.is_some()
            || !matches!(a.kind, Kind::Cache | Kind::Archive | Kind::Snapshot)
        {
            return run();
        }
        // A missing extra descriptor only prevents concurrent reporting.
        let Ok(root) = store.lock.try_clone() else {
            return run();
        };
        let window = &budget.window;
        {
            let mut active = window
                .active
                .lock()
                .map_err(|_| anyhow::anyhow!("interrupted status read"))?;
            ensure!(active.is_none(), "overlapping manifest hashes");
            *active = Some(Hashing {
                root,
                expiry: budget.expiry,
                node: store.node.clone(),
                generation: store.generation,
                epoch: a.epoch,
                id: a.id,
                kind: a.kind,
                input: Input::capture(a),
            });
        }
        let end = End(window);
        let result = run();
        drop(end);
        // The final read may have finished before the report did.
        budget.check()?;
        result
    })
}

pub(crate) struct Peer<'a> {
    active: MutexGuard<'a, Option<Hashing>>,
    batch: &'a Batch,
    delivery: Option<String>,
}

impl Batch {
    pub(crate) fn peer(&self) -> Option<Peer<'_>> {
        let active = self.window.active.try_lock().ok()?;
        active.as_ref()?;
        Some(Peer {
            active,
            batch: self,
            delivery: None,
        })
    }
}

impl Peer<'_> {
    fn hash(&self) -> &Hashing {
        self.active.as_ref().expect("guarded manifest hash")
    }

    pub(crate) fn current(&self) -> Result<()> {
        ensure!(
            !self
                .batch
                .cancelled
                .load(std::sync::atomic::Ordering::Acquire)
                && state::now() < self.hash().expiry,
            "peer scan cancelled or expired"
        );
        Ok(())
    }

    pub(crate) fn source(&self) -> (u64, Uuid, Kind) {
        let h = self.hash();
        (h.epoch, h.id, h.kind)
    }

    // The engine has verified the producer's terminal receipts. Bind the
    // exception to this guard and its exact live delivery order only.
    pub(crate) fn allow_delivery(
        &mut self,
        db: &State,
        e: &Epoch,
        order: &Order,
        drain: &str,
    ) -> Result<()> {
        let h = self.hash();
        let input = h.input.as_ref().context("not a replay input hash")?;
        crate::storage::check_hash(drain)?;
        ensure!(
            self.delivery.is_none()
                && h.epoch == e.epoch
                && matches!(order.action, Action::Deliver { verify: false, .. })
                && input.drain.as_deref().is_none_or(|d| d == drain),
            "wrong input disposal or delivery"
        );
        if input.drain.is_none() {
            ensure!(
                db.conn.query_row::<bool, _, _>(
                    "SELECT EXISTS(SELECT 1 FROM storage_journal WHERE id=? AND version=?
                 AND event='Agave cache aliases checked' AND json_extract(proof,'$.drain')=?)",
                    params![h.id.to_string(), input.version, drain],
                    |r| r.get(0)
                )?,
                "missing Agave cache alias check"
            );
        }
        let digest = order.digest()?;
        self.claims(db, e, order, Some(&digest))?;
        self.delivery = Some(digest);
        Ok(())
    }

    // A duplicate of the original directory descriptor is held by this
    // window. Never flock or unlock it here. Check both name and identity
    // against the active storage generation on every measurement.
    pub(crate) fn check(&self, db: &State, e: &Epoch, order: &Order) -> Result<[String; 2]> {
        self.claims(db, e, order, self.delivery.as_deref())
    }

    fn claims(
        &self,
        db: &State,
        e: &Epoch,
        order: &Order,
        delivery: Option<&str>,
    ) -> Result<[String; 2]> {
        let h = self.hash();
        let c = &db.conn;
        let n = e.epoch;
        let root = &db.config.root;
        let [snapshot, cache, output] = e.artifacts.as_slice() else {
            anyhow::bail!("missing peer artifacts")
        };
        self.current()?;
        ensure!(
            h.node == db.config.node
                && h.generation == u64::try_from(db.generation)?
                && c.is_autocommit()
                && state::get::<i64>(c, "generation")? == Some(db.generation)
                && e.attempt == 1
                && order.attempt == 1
                && order.plan.epoch == n
                && e.operation == Some(order.id)
                && (1..=db.generation).contains(&order.generation)
                && order.node == h.node
                && output != cache
                && cache != snapshot
                && output != snapshot
                && e.artifacts.iter().all(|id| !id.is_nil())
                && (n == h.epoch || !e.artifacts.contains(&h.id)),
            "status outside active peer hash"
        );
        let id = local::identity(&h.root)?;
        ensure!(local::identity(&local::private_root(root)?)? == id
            && c.query_row::<bool,_,_>(
                "SELECT EXISTS(SELECT 1 FROM storage_nodes WHERE node=? AND root=? AND identity=? AND generation=?)",
                params![h.node, root.to_str(), serde_json::to_string(&id)?, h.generation], |r|r.get(0))?,
            "changed peer storage root"
        );
        let name = format!("epoch-{n}");
        let dir = local::open_dir(&h.root, &name)?;
        let parent = local::identity(&dir)?;
        ensure!(
            local::identity(&local::private_root(&root.join(&name))?)? == parent,
            "changed peer epoch directory"
        );
        let creator = format!("e{n}-a1");
        if n == h.epoch {
            let input = h.input.as_ref().context("not a replay input hash")?;
            let expected = root.join(&name);
            ensure!(
                delivery == Some(order.digest()?.as_str())
                    && e.archive_bytes > 0
                    && matches!(&order.action, Action::Deliver { verify: false, plan, .. }
                        if plan.archive_length == e.archive_bytes && plan.delivery.directory == order.plan.output_dir())
                    && match h.kind {
                        Kind::Snapshot => h.id == *snapshot,
                        Kind::Cache => h.id == *cache,
                        _ => false,
                    }
                    && order.plan.snapshot_dir() == expected.join(snapshot.to_string())
                    && order.plan.cache_path() == expected.join(cache.to_string())
                    && input.parent == parent
                    && local::identity(&local::open_dir(&dir, &h.id.to_string())?)? == input.dir
                    && c.query_row::<bool,_,_>(
                        "SELECT EXISTS(SELECT 1 FROM storage_artifacts WHERE node=? AND id=? AND version=?)",
                        params![h.node, h.id.to_string(), input.version], |r| r.get(0))?,
                "delivery does not own a distinct sibling of the hashed input"
            );
        }
        let member = |id: &Uuid, kind: Kind, path: PathBuf| -> Result<String> {
            let (version, raw): (u64, String) = c.query_row(
                "SELECT version,data FROM storage_artifacts WHERE node=? AND id=?",
                params![h.node, id.to_string()],
                |r| Ok((r.get(0)?, r.get(1)?)),
            )?;
            let a: Artifact = serde_json::from_str(&raw)?;
            let file = local::open_dir(&dir, &id.to_string())?;
            let m = file.metadata()?;
            ensure!(
                path == root.join(&name).join(id.to_string())
                    && m.uid() == unsafe { libc::geteuid() }
                    && m.mode() & 0o7777 == 0o700
                    && a.id == *id
                    && version > 0
                    && a.version == version
                    && a.epoch == n
                    && a.kind == kind
                    && a.creator == creator
                    && a.phase == Phase::Writing
                    && (1..=u64::try_from(order.generation)?).contains(&a.generation)
                    && a.epoch_dir.as_ref() == Some(&parent)
                    && a.dir == Some(local::identity(&file)?)
                    && (n != h.epoch
                        || h.input
                            .as_ref()
                            .is_some_and(|i| a.dir.as_ref() != Some(&i.dir)))
                    && a.lane.is_none()
                    && a.checkout.is_none()
                    && a.set.is_none()
                    && a.before.is_none()
                    && a.after.is_none()
                    && a.manifest.0.is_empty()
                    && a.consumers.len() == 1
                    && a.consumers.contains(&creator)
                    && a.released.is_empty()
                    && a.proofs.is_empty(),
                "changed peer storage claim"
            );
            Ok(raw)
        };
        // A delivery reads only the sealed output. Its cache may already
        // have closed or been removed, just as in a foreground measurement.
        let cache_claim = match (&order.action, e.phase) {
            (Action::Replay, state::Phase::Warmup | state::Phase::Generate) => {
                member(cache, Kind::Cache, order.plan.cache_path())?
            }
            (
                Action::Deliver { verify: false, .. },
                state::Phase::LocalChecks
                | state::Phase::Upload
                | state::Phase::Readback
                | state::Phase::Playback
                | state::Phase::Commit,
            ) => String::new(),
            _ => anyhow::bail!("unexpected peer operation"),
        };
        Ok([
            cache_claim,
            member(output, Kind::Archive, order.plan.output_dir())?,
        ])
    }
}
