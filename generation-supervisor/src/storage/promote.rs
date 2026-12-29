//! Move an already verified diagnostic ledger into its own archive allocation.
//! The engine owns the durable intent, pair proofs, run lock and process census.
//! A directory rename leaves both committed file identities intact.
use super::*;
use local::disposable::Scratch;

const LEDGER: &str = "ledger";
const ADOPTED: &str = "diagnostic output adopted";

fn output(parent: &File, name: &str, expected: &Identity, epoch: u64) -> Result<Manifest> {
    let tree = local::portable_metadata(parent, name)?;
    let root = tree.0.first().context("missing ledger root")?;
    ensure!(
        root.identity() == expected && root.mode == 0o700,
        "diagnostic ledger changed"
    );
    superseded::check_compact(&tree, epoch)?;
    let mut pair = BTreeSet::from([
        crate::r2::archive_key(epoch)?,
        crate::r2::checksum_key(epoch)?,
    ]);
    for item in tree.0.iter().skip(1) {
        if item.path == "compact-indexes" || item.path.starts_with("compact-indexes/") {
            continue;
        }
        ensure!(
            !item.directory
                && item.size > 0
                && item.mode & 0o022 == 0
                && (item.path == "genesis.bin" || pair.remove(&item.path)),
            "unexpected diagnostic output"
        );
    }
    ensure!(pair.is_empty(), "incomplete diagnostic archive pair");
    Ok(tree)
}

impl Store<'_> {
    // A file appearing between the engine check and the close must never be
    // included in an obsolete-input manifest. A subsequent change also fails
    // the ordinary exact-manifest retirement gate.
    pub(crate) fn close_empty_input(&self, id: Uuid) -> Result<()> {
        self.close_with(id, |a| {
            ensure!(
                matches!(a.kind, Kind::Snapshot | Kind::Cache)
                    && a.set.is_none()
                    && a.checkout.is_none()
                    && a.lane.is_none(),
                "not a delivery placeholder"
            );
            let (parent, name) = self.location(a)?;
            let tree = local::portable_metadata(&parent, &name)?;
            ensure!(
                tree.0.len() == 1 && tree.0[0].directory,
                "nonempty delivery placeholder"
            );
            self.snapshot_tree(a).and_then(|m| {
                ensure!(
                    m.0.len() == 1 && m.0[0].directory,
                    "changed delivery placeholder"
                );
                Ok(m)
            })
        })?;
        Ok(())
    }

    /// The caller's fence must cover either location during recovery. Never
    /// expose a new Writing path until both directory entries are durable.
    pub(crate) fn adopt_output(
        &self,
        id: Uuid,
        epoch: u64,
        creator: &str,
        source: &Path,
        pin: &Scratch,
        check: impl Fn() -> Result<()>,
    ) -> Result<PathBuf> {
        let mut a = self.load(id)?;
        let workspace = source.parent().context("missing diagnostic workspace")?;
        ensure!(
            source.as_os_str() == workspace.join(LEDGER).as_os_str()
                && a.kind == Kind::Archive
                && a.epoch == epoch
                && a.creator == creator
                && a.epoch_dir.is_some()
                && a.lane.is_none()
                && a.checkout.is_none()
                && a.set.is_none()
                && a.released.is_empty()
                && a.proofs.is_empty()
                && a.manifest.0.is_empty()
                && a.before.is_none()
                && a.after.is_none()
                && a.consumers.iter().all(|c| c == creator)
                && match a.phase {
                    Allocated => a.version == 1 && a.dir.is_none() && a.consumers.is_empty(),
                    Writing => a.version == 2 + a.consumers.len() as u64 && a.dir.is_some(),
                    _ => false,
                },
            "not an exclusive epoch archive allocation"
        );
        let name = id.to_string();
        let inspect = || -> Result<(File, File, bool, Manifest)> {
            self.fence()?;
            ensure!(
                self.db.query_row::<bool, _, _>(
                    "SELECT EXISTS(SELECT 1 FROM storage_artifacts WHERE node=? AND id=? AND version=? AND data=?)",
                    params![self.node, name, a.version, serde_json::to_string(&a)?], |r| r.get(0))?,
                "archive assignment changed"
            );
            let (from, expected) = pin.relocation_parent(workspace)?;
            let (to, _) = self.location(&a)?;
            local::require_same_mount(&from, &to)?;
            let pending = local::present(&from, LEDGER)?;
            ensure!(
                pending != local::present(&to, &name)?
                    && (!pending || a.phase == Allocated)
                    && a.dir.as_ref().is_none_or(|d| d == expected),
                "ambiguous diagnostic relocation"
            );
            let tree = if pending {
                output(&from, LEDGER, expected, epoch)?
            } else {
                output(&to, &name, expected, epoch)?
            };
            Ok((from, to, pending, tree))
        };

        // Drop even the workspace descriptor during a caller's census.
        let (_, _, pending, before) = inspect()?;
        check()?;
        {
            let (from, to, unmoved, current) = inspect()?;
            ensure!(
                pending == unmoved && current == before,
                "ledger changed during admission"
            );
            if pending {
                // RENAME_NOREPLACE and fsync of both parent descriptors.
                local::install_between(&from, LEDGER, &to, &name)?;
            } else {
                // A prior rename may have crashed before either fsync.
                let installed = to.sync_all();
                from.sync_all()?;
                installed?;
            }
        }
        if pending {
            check()?;
        }
        let (_, _, unmoved, after) = inspect()?;
        ensure!(
            !unmoved
                && if pending {
                    after.same_relocated_metadata(&before)
                } else {
                    after == before
                },
            "adopted ledger differs from the checked output"
        );
        let proof = serde_json::to_string(&(source, pin, after.digest()?))?;
        if a.phase == Allocated {
            a.dir = Some(after.0[0].identity().clone());
            self.save(&mut a, Writing, ADOPTED, &proof)?;
        } else {
            ensure!(
                self.db.query_row::<bool, _, _>(
                    "SELECT EXISTS(SELECT 1 FROM storage_journal WHERE id=? AND version=2 AND event=? AND proof=?)",
                    params![name, ADOPTED, proof], |r| r.get(0))?,
                "missing or changed adoption receipt"
            );
        }
        self.path(id)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::state::private;
    use std::{
        fs,
        os::unix::fs::{PermissionsExt, symlink},
    };

    const OWNER: &str = "e298-a2";
    const JET: &str = "epoch-298.jet";
    const SIDE: &str = "epoch-298.jet.sha256";

    struct Case {
        _temp: tempfile::TempDir,
        db: Connection,
        root: PathBuf,
        source: PathBuf,
        pin: Scratch,
        id: Uuid,
    }

    impl Case {
        fn new() -> Result<Self> {
            let temp = tempfile::tempdir()?;
            let db = Connection::open_in_memory()?;
            init(&db)?;
            let root = temp.path().join("storage");
            private(&root)?;
            let source = temp.path().join("diagnostic/ledger");
            private(&source)?;
            for leaf in ["genesis.bin", JET, SIDE] {
                let path = source.join(leaf);
                fs::write(&path, leaf)?;
                let mode = if leaf == "genesis.bin" { 0o400 } else { 0o440 };
                fs::set_permissions(path, fs::Permissions::from_mode(mode))?;
            }
            let pin = Scratch::capture(&source)?;
            let id =
                Store::open(&db, "node", &root, 1)?.allocate_epoch(298, Kind::Archive, OWNER)?;
            Ok(Self {
                _temp: temp,
                db,
                root,
                source,
                pin,
                id,
            })
        }

        fn open(&self, generation: u64) -> Result<Store<'_>> {
            Store::open(&self.db, "node", &self.root, generation)
        }

        fn adopt(&self, s: &Store<'_>) -> Result<PathBuf> {
            s.adopt_output(self.id, 298, OWNER, &self.source, &self.pin, || Ok(()))
        }
    }

    #[test]
    fn interruption_either_side_of_rename_preserves_the_committed_pair() -> Result<()> {
        let c = Case::new()?;
        let s = c.open(1)?;
        let dst = s.recorded_path(c.id)?;
        let members = |path: &Path| -> Result<Vec<crate::replay::Identity>> {
            [JET, SIDE]
                .iter()
                .map(|name| Ok((&fs::metadata(path.join(name))?).into()))
                .collect()
        };
        let original = members(&c.source)?;
        let interrupt = |at_source: bool| {
            s.adopt_output(c.id, 298, OWNER, &c.source, &c.pin, || {
                ensure!(c.source.exists() != at_source, "interrupted");
                Ok(())
            })
        };
        assert!(interrupt(true).is_err());
        assert!(c.source.exists() && !dst.exists());
        assert!(interrupt(false).is_err());
        assert!(!c.source.exists() && dst.exists());
        assert_eq!(s.load(c.id)?.phase, Allocated);
        assert_eq!(members(&dst)?, original);
        drop(s);
        let s = c.open(2)?;
        assert_eq!(c.adopt(&s)?, dst);
        assert_eq!(s.load(c.id)?.phase, Writing);
        assert_eq!(s.load(c.id)?.version, 2);
        drop(s);
        let s = c.open(3)?;
        assert_eq!(c.adopt(&s)?, dst);
        s.pin(c.id, OWNER)?;
        assert_eq!(c.adopt(&s)?, dst);
        assert_eq!(s.load(c.id)?.version, 3);
        assert_eq!(members(&dst)?, original);
        fs::set_permissions(dst.join(SIDE), fs::Permissions::from_mode(0o400))?;
        assert!(c.adopt(&s).is_err());
        Ok(())
    }

    #[test]
    fn only_a_fresh_epoch_archive_and_its_original_pin_are_eligible() -> Result<()> {
        let c = Case::new()?;
        let s = c.open(1)?;
        let attempt =
            |id, epoch, owner: &str| s.adopt_output(id, epoch, owner, &c.source, &c.pin, || Ok(()));
        assert!(attempt(c.id, 299, OWNER).is_err());
        assert!(attempt(c.id, 298, "e298-a1").is_err());
        let flat = s.allocate(298, Kind::Archive, OWNER)?;
        let cache = s.allocate_epoch(298, Kind::Cache, OWNER)?;
        let begun = s.allocate_epoch(298, Kind::Archive, OWNER)?;
        fs::remove_dir(s.begin(begun)?)?;
        for id in [flat, cache, begun] {
            assert!(attempt(id, 298, OWNER).is_err());
        }
        let dst = c.adopt(&s)?;
        assert_eq!(s.path(c.id)?, dst);
        s.pin(c.id, "reader")?;
        assert!(c.adopt(&s).is_err());
        s.release(c.id, "reader")?;
        assert!(c.adopt(&s).is_err());
        Ok(())
    }

    #[test]
    fn refuses_ambiguous_locations_replacements_and_links() -> Result<()> {
        let c = Case::new()?;
        let s = c.open(1)?;
        let dst = s.recorded_path(c.id)?;
        private(&dst)?;
        assert!(c.adopt(&s).is_err());
        fs::remove_dir(&dst)?;
        let saved = c.source.with_file_name("saved");
        fs::rename(&c.source, &saved)?;
        assert!(c.adopt(&s).is_err());
        private(&dst)?;
        assert!(c.adopt(&s).is_err());
        fs::remove_dir(&dst)?;
        symlink(&saved, &c.source)?;
        assert!(c.adopt(&s).is_err());
        fs::remove_file(&c.source)?;
        fs::rename(&saved, &c.source)?;
        fs::hard_link(c.source.join(JET), &saved)?;
        assert!(c.adopt(&s).is_err());
        fs::remove_file(&saved)?;
        fs::rename(c.source.join(SIDE), &saved)?;
        assert!(c.adopt(&s).is_err());
        symlink(&saved, c.source.join(SIDE))?;
        assert!(c.adopt(&s).is_err());
        assert!(!dst.exists());
        Ok(())
    }

    #[test]
    fn parent_exchanges_and_changed_members_during_census_fail_closed() -> Result<()> {
        let c = Case::new()?;
        let s = c.open(1)?;
        let dst = s.recorded_path(c.id)?;
        assert!(
            s.adopt_output(c.id, 298, OWNER, &c.source, &c.pin, || {
                fs::set_permissions(c.source.join(SIDE), fs::Permissions::from_mode(0o400))?;
                Ok(())
            })
            .is_err()
        );
        assert!(c.source.exists() && !dst.exists());
        let target = dst.parent().unwrap();
        let other = target.with_file_name("old");
        fs::rename(target, &other)?;
        private(target)?;
        assert!(c.adopt(&s).is_err());
        fs::remove_dir(target)?;
        fs::rename(other, target)?;
        fs::rename(&c.source, &dst)?;
        let parent = c.source.parent().unwrap();
        fs::rename(parent, parent.with_file_name("old"))?;
        private(parent)?;
        assert!(c.adopt(&s).is_err());
        assert_eq!(s.load(c.id)?.phase, Allocated);
        Ok(())
    }
}
