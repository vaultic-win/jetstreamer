//! Last step for a delivered epoch. The artifact parent is NOT another
//! disposable tree. Never recurse into an unregistered leftover.
use super::*;
use crate::{engine::landed::Permit, state};
use serde_json::json;

impl Store<'_> {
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
