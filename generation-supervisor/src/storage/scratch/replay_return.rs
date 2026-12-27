//! Bind a completed automatic restore to the later failed replay. Repeated
//! spills retain the initial parking proof, but only the final install owns
//! the current inodes. No other consumer may take over that replay pin.
use super::*;
use crate::{executor::Order, replay::FileProof, state};
use serde_json::{Value, json};

impl Store<'_> {
    pub(in crate::storage) fn check_pre_replay_return(
        &self,
        a: &Artifact,
        replay: &Order,
        file: &FileProof,
        consumer: &str,
    ) -> Result<()> {
        ensure!(
            a.set.as_ref().is_some_and(|s| s.repair.is_none()),
            "not a pre-replay return"
        );
        let (released, durable) = self.checked_snapshot_installation(a, replay, file)?;
        let id = a.id.to_string();
        // Clearing scratch, releasing the controller and pinning the replay
        // are separate durable transitions. Check version order even when
        // they share the same second or span a controller restart.
        let bound: bool = self.db.query_row(
            "SELECT EXISTS(
             SELECT 1 FROM storage_journal p
             JOIN storage_artifacts a ON a.id=p.id AND a.version=p.version
             JOIN storage_journal r ON r.id=p.id AND r.version=p.version-1
             JOIN storage_journal d ON d.id=p.id AND d.version=p.version-2
             JOIN effects e ON e.id=? AND e.epoch=? AND e.kind='warmup'
             WHERE p.id=? AND p.version=? AND p.event='pin' AND p.proof=?
             AND NOT EXISTS(SELECT 1 FROM storage_journal j WHERE j.id=p.id AND j.version>p.version)
             AND r.event='released restored snapshot' AND r.proof=?
             AND d.event='all scratch keys confirmed absent' AND d.proof=?
             AND p.generation<=e.generation AND p.at<=e.started
             AND e.generation=? AND e.started=? AND e.spec=? AND e.result IS NOT NULL)",
            params![
                replay.id.to_string(),
                a.epoch,
                id,
                a.version,
                consumer,
                released,
                durable,
                replay.generation,
                replay.issued,
                serde_json::to_string(replay)?
            ],
            |r| r.get(0),
        )?;
        ensure!(bound, "missing pre-replay snapshot handoff");
        Ok(())
    }

    // Both automatic return paths bind the original download, the parked
    // contents, and the accepted install. The caller separately checks how
    // the replay consumer acquired (or recovered) its pin.
    pub(in crate::storage) fn checked_snapshot_installation(
        &self,
        a: &Artifact,
        replay: &Order,
        file: &FileProof,
    ) -> Result<(String, String)> {
        let set = a.set.as_ref().context("missing snapshot return")?;
        let controller = set.controller()?.context("manual snapshot return")?;
        let scope: String = self.db.query_row(
            "SELECT scope FROM storage_nodes WHERE node=?",
            [&self.node],
            |r| r.get(0),
        )?;
        let c = set.contents(a, &serde_json::from_str(&scope)?)?;
        let receipt = |kind: &str, digest: &str| -> Result<Value> {
            let raw: String = self.db.query_row(
                "SELECT data FROM evidence WHERE epoch=? AND kind=? AND sha=?",
                params![a.epoch, kind, digest],
                |r| r.get(0),
            )?;
            ensure!(sha(raw.as_bytes()) == digest, "changed snapshot evidence");
            Ok(serde_json::from_str(&raw)?)
        };
        let id = a.id.to_string();
        let closed: String = self.db.query_row(
            "SELECT proof FROM storage_journal WHERE id=? AND event='closed'",
            [&id],
            |r| r.get(0),
        )?;
        let meta =
            state::get::<Value>(self.db, &format!("snapshot:{}:{}", a.epoch, replay.attempt))?
                .context("missing acquisition")?;
        ensure!(
            set.recipient.is_none()
                && a.proofs.get(&Gate::RestartQualified) == Some(&c.restart_cursor)
                && meta["file"] == sha(&serde_json::to_vec(file)?)
                && meta["drain"].as_str() == a.proofs.get(&Gate::Drained).map(String::as_str)
                && meta["manifest"] == replay.plan.manifest_fingerprint
                && receipt("parkable_snapshot", &c.restart_cursor)?
                    == json!({"artifact":a.id, "closed":sha(closed.as_bytes()), "snapshot":meta})
                && a.manifest.same_data(&serde_json::from_str(&closed)?),
            "snapshot return differs from the parked acquisition"
        );

        let accepted = set
            .accepted
            .get(&controller)
            .context("unaccepted restore")?;
        let proof = receipt("storage-restore-installed", accepted)?;
        let installed = a.manifest.digest()?;
        let durable = sha(&serde_json::to_vec(&(
            c.set,
            sha(set.manifest.as_bytes()),
            &installed,
            &set.accepted,
        ))?);
        ensure!(
            set.accepted.len() == 1
                && a.released.contains(&controller)
                && proof["epoch_version"].is_u64()
                && proof
                    == json!({"artifact":a.id, "consumer":controller, "node":self.node,
                    "installed":installed, "set":c.set, "epoch_version":proof["epoch_version"]})
                && set.receipt.as_ref() == Some(&durable),
            "unconfirmed snapshot installation"
        );

        let released = serde_json::to_string(&(&controller, c.source.digest()?, installed))?;
        Ok((released, durable))
    }
}
