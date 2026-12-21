//! Last step for a delivered epoch. The artifact parent is NOT another
//! disposable tree. Never recurse into an unregistered leftover.
use super::*;
use crate::{engine::landed::Permit, state};
use serde_json::json;

impl Store<'_> {
    /// The maintenance thread cannot finish the next status inventory while
    /// hashing a large remainder. Persist the scan separately so expiry during
    /// the scan requires only a fresh authorization.
    /// Only the exact prefix left by a journalled reverse-order unlink can
    /// reuse it. This is a content check and never a permit to unlink.
    pub(super) fn landing_remainder(
        &self,
        parent: &File,
        name: &str,
        a: &Artifact,
    ) -> Result<Manifest> {
        ensure!(
            a.kind == Kind::Archive && a.phase == Removing,
            "missing landing removal intent"
        );
        let mut current = local::portable_metadata(parent, name)?;
        ensure!(current.0.len() <= a.manifest.0.len(), "unregistered child");
        for (item, saved) in current.0.iter_mut().zip(&a.manifest.0) {
            ensure!(saved.same_metadata(item, true), "landing remainder changed");
            item.hash.clone_from(&saved.hash);
            item.parts.clone_from(&saved.parts);
        }
        let key = json!({
            "artifact":a.id, "intent_version":a.version, "manifest":a.manifest.digest()?,
            "remainder":current.digest()?,
        });
        let raw = key.to_string();
        let kind = "landing_remainder_verified";
        let verified: bool = self.db.query_row(
            "SELECT EXISTS(SELECT 1 FROM evidence WHERE epoch=? AND kind=? AND sha=? AND data=?)",
            params![a.epoch, kind, state::sha(&raw), raw],
            |r| r.get(0),
        )?;
        if !verified {
            ensure!(
                local::snapshot(parent, name)? == current,
                "landing remainder content changed"
            );
            local::check_metadata(parent, name, &current)?;
            self.fence()?;
            state::evidence(self.db, a.epoch, kind, &key)?;
        }
        Ok(current)
    }

    /// A crash after rmdir can leave only the original storage registration.
    /// Reopen the live location for every output that has not been removed.
    pub(crate) fn landing_path(&self, id: Uuid) -> Result<PathBuf> {
        let a = self.load(id)?;
        if a.phase != Removed {
            self.location(&a)?;
        }
        Ok(self.disk_path(&a))
    }

    pub(crate) fn check_finished(&self, permit: &Permit<'_>) -> Result<()> {
        let a = self.load(permit.id)?;
        ensure!(
            a.epoch == permit.archive.epoch && a.kind == Kind::Archive
            && a.creator == permit.creator && a.phase == Removed && a.consumers.is_empty()
            && a.proofs.get(&Gate::CanonicalLanding) == Some(&permit.proof)
            && a.proofs.get(&Gate::Obsolete) == permit.tail.as_ref().and_then(|t| t.obsolete.as_ref())
            && a.proofs.get(&Gate::RecoveryProved) == permit.tail.as_ref()
                .is_none_or(|t| t.obsolete.is_none()).then_some(&permit.proof)
            && a.proofs.get(&Gate::LeftBoundary) == Some(&permit.links[0])
            && a.proofs.get(&Gate::RightBoundary) == Some(&permit.links[1])
            && self.db.query_row::<bool,_,_>(
                "SELECT EXISTS(SELECT 1 FROM storage_journal WHERE id=? AND version=? AND event='removal confirmed')",
                params![a.id.to_string(),a.version],|r|r.get(0))?,
            "unconfirmed landing retirement"
        );
        permit.fence()
    }

    pub(crate) fn remove_finished_parent(&self, permit: &Permit<'_>) -> Result<()> {
        self.check_finished(permit)?;
        let output = self.load(permit.id)?;
        let n = output.epoch;
        let name = format!("epoch-{n}");
        let path = self.root.join(&name);
        let mut parent = output.epoch_dir.clone();
        let mut stmt = self.db.prepare(
            "SELECT data FROM storage_artifacts WHERE node=? AND json_extract(data,'$.epoch')=?",
        )?;
        for raw in stmt.query_map(params![self.node, n], |r| r.get::<_, String>(0))? {
            let a: Artifact = serde_json::from_str(&raw?)?;
            ensure!(
                a.phase == Removed && a.consumers.is_empty(),
                "epoch artifact still live"
            );
            if let Some(id) = a.epoch_dir {
                ensure!(
                    parent.get_or_insert(id.clone()) == &id,
                    "conflicting epoch root"
                );
            } else if a.lane.is_none() {
                ensure!(
                    !local::present(&self.lock, &a.id.to_string())?,
                    "flat artifact reappeared"
                );
            }
        }
        drop(stmt);
        // Older all-flat attempts never owned an epoch parent.
        let Some(identity) = parent else {
            return Ok(());
        };
        let intent =
            json!({"epoch":n,"directory":identity,"output":output.id,"landing":permit.proof});
        let hash = state::sha(serde_json::to_vec(&intent)?);
        if local::present(&self.lock, &name)? {
            let m = local::portable_snapshot(&self.lock, &name, |m| {
                ensure!(
                    m.0.len() == 1 && m.0[0].identity() == &identity && m.0[0].mode == 0o700,
                    "epoch directory replaced or not empty"
                );
                Ok(())
            })?;
            state::evidence(self.db, n, "epoch_rmdir_intent", &intent)?;
            local::remove_manifest(
                &self.lock,
                &name,
                &m,
                false,
                |_| {
                    #[cfg(test)]
                    if let Some(probe) = self.probe {
                        return probe(&path);
                    }
                    local::check_lane_processes(&path, &m, false)
                },
                || self.check_finished(permit),
            )?;
        } else {
            ensure!(self.db.query_row::<bool,_,_>(
                "SELECT EXISTS(SELECT 1 FROM evidence WHERE epoch=? AND kind='epoch_rmdir_intent' AND sha=? AND data=?)",
                params![n,hash, intent.to_string()], |r|r.get(0))?,
                "epoch root disappeared without removal intent");
        }
        self.lock.sync_all()?;
        ensure!(
            !local::present(&self.lock, &name)?,
            "epoch directory reappeared"
        );
        self.check_finished(permit)
    }
}
