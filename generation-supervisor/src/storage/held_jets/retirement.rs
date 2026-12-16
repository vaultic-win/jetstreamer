//! A held import has no producer content manifest. A separate, verified full
//! delivery supersedes its use as recovery material, never as a publication
//! source. Keep the recovery pin through every unlink and the final fsync.
use super::*;
use crate::engine::landed::held::Permit;

const INTENT: &str = "held import removal intent";

impl Store<'_> {
    pub(super) fn confirmed_import(&self, a: &Artifact) -> Result<String> {
        let scope = match a.kind {
            Kind::Archive => Scope::Jets,
            Kind::Ledger | Kind::Snapshot => Scope::Inputs,
            _ => bail!("unexpected held artifact kind"),
        };
        let plan = a
            .creator
            .strip_prefix(scope.prefix())
            .context("wrong held creator")?;
        check_hash(plan)?;
        ensure!(
            matches!(a.phase, Retained | Removing)
                && a.epoch_dir.is_some()
                && a.dir.is_some()
                && a.checkout.is_none()
                && a.lane.is_none()
                && a.set.is_none()
                && a.proofs.is_empty()
                && a.consumers == [PIN.to_owned()].into()
                && !a.released.contains(PIN)
                && a.manifest.0.len() > 1
                && a.manifest.0[0].directory
                && a.manifest.0[0].path.is_empty()
                && Some(a.manifest.0[0].identity()) == a.dir.as_ref(),
            "held import still in use or not confirmed"
        );
        let (intent, confirmed, kind) = scope.labels();
        let id = a.id.to_string();
        let original = self.original_manifest(a)?;
        let metadata = original.digest()?;
        // Reconstruct the confirmation from the independently persisted
        // per-file move intent, not a caller-supplied creator prefix.
        let raw: String = self
            .db
            .query_row(
                "SELECT i.proof FROM storage_journal i JOIN storage_journal f ON f.id=i.id
             JOIN storage_journal a ON a.id=i.id AND a.version=1
             WHERE i.id=? AND i.event=? AND f.event=? AND f.proof=? AND i.version<f.version
               AND a.event='allocate' AND a.proof=? AND f.version<=?",
                params![id, intent, confirmed, metadata, a.creator, a.version],
                |r| r.get(0),
            )
            .context("missing import journal")?;
        let sources: BTreeMap<String, Source> = serde_json::from_str(&raw)?;
        ensure!(
            sources.len() + 1 == original.0.len(),
            "incomplete import journal"
        );
        for entry in &original.0[1..] {
            let saved = sources
                .get(&entry.path)
                .context("unknown recovery member")?;
            let (index, name) = entry
                .path
                .split_once('-')
                .context("invalid recovery name")?;
            ensure!(
                index == format!("{:06}", index.parse::<usize>()?)
                    && saved.epoch == a.epoch
                    && saved.original.is_absolute()
                    && saved.original.file_name().and_then(|s| s.to_str()) == Some(name)
                    && scope.kind(name, a.epoch) == Some(a.kind)
                    && entry.matches_recovery_file(&saved.stamp),
                "recovery member differs from import"
            );
        }
        let mapping = json!({"epoch":a.epoch,"artifact":a.id,"directory":self.disk_path(a),
            "identity":a.dir,"files":sources,"plan_sha256":plan,"content_verified":false});
        let bytes = serde_json::to_string(&mapping)?;
        let digest = state::sha(&bytes);
        ensure!(self.db.query_row(
            "SELECT EXISTS(SELECT 1 FROM evidence WHERE epoch=? AND kind=? AND sha=? AND data=?)",
            params![a.epoch, kind, digest, bytes], |r| r.get::<_, bool>(0))?,
            "missing or changed import evidence");
        Ok(digest)
    }

    pub(super) fn unused_import(&self, a: &Artifact, absent: bool) -> Result<()> {
        self.fence()?;
        let target = self.disk_path(a);
        #[cfg(test)]
        if let Some(probe) = self.probe {
            return probe(&target);
        }
        local::check_held_processes(&target, &a.manifest, absent)
    }

    pub(crate) fn retire_imports(&self, permit: &Permit<'_>) -> Result<()> {
        let mut work = vec![];
        let epoch = permit.epoch();
        self.fence()?;
        permit.fence()?;
        for row in explain(self.db, &self.node)?
            .iter()
            .filter(|r| r.epoch == epoch && r.phase != Removed)
        {
            let a = self.load(row.id)?;
            if !a.recovery_import() {
                ensure!(
                    a.consumers.is_empty() && matches!(a.phase, Retained | Cleared),
                    "related artifact still in use"
                );
                continue;
            }
            ensure!(
                !self.compaction_pending(&a)?,
                "finish interrupted held compaction first"
            );
            let import = self.confirmed_import(&a)?;
            let detail = serde_json::to_string(&json!({"import": import,
                "manifest":a.manifest.digest()?, "replacement":permit.replacement()}))?;
            if a.phase == Removing {
                ensure!(self.db.query_row(
                    "SELECT EXISTS(SELECT 1 FROM storage_journal WHERE id=? AND version=? AND event=? AND proof=?)",
                    params![a.id.to_string(), a.version, INTENT, detail], |r|r.get::<_, bool>(0))?,
                    "unbound or changed recovery retirement");
            }
            let (parent, name) = self.location(&a)?;
            let remaining =
                local::recovery_remainder(&parent, &name, &a.manifest, a.phase == Removing)?;
            self.unused_import(&a, remaining == 0)?;
            work.push((a, detail));
        }
        // A changed sibling or a live reader protects the whole recovery set.
        if work.is_empty() {
            return Ok(());
        }
        permit.confirm()?;
        for (mut a, detail) in work {
            let (parent, name) = self.location(&a)?;
            let partial = a.phase == Removing;
            if !partial {
                local::recovery_remainder(&parent, &name, &a.manifest, false)?;
                self.unused_import(&a, false)?;
                permit.fence()?;
                a.before = Some(fs2::available_space(&self.root)?);
                self.save(&mut a, Removing, INTENT, &detail)?;
            }
            local::remove_recovery(
                &parent,
                &name,
                &a.manifest,
                partial,
                |absent| self.unused_import(&a, absent),
                || {
                    self.fence()?;
                    self.verify_dir(&a)?;
                    permit.fence()
                },
            )?;
            parent.sync_all()?;
            self.location(&a)?;
            ensure!(!local::present(&parent, &name)?, "held import reappeared");
            permit.fence()?;
            a.after = Some(fs2::available_space(&self.root)?);
            let release = json!({"artifact":a.id, "intent":state::sha(&detail),
                "replacement":permit.replacement(), "before":a.before, "after":a.after});
            ensure!(a.consumers.remove(PIN), "missing recovery pin");
            a.released.insert(PIN.into());
            self.save_with(
                &mut a,
                Removed,
                "held import removal confirmed",
                &release.to_string(),
                |tx| {
                    let digest = state::evidence(tx, epoch, "held_import_retired", &release)?;
                    state::event(tx, Some(epoch), "held_import_retired", &digest)
                },
            )?;
        }
        Ok(())
    }
}
