//! The failed A5 replay remains pinned. Only the caller can authenticate a
//! review and commit progress. No storage row changes phase or ownership.
use super::*;
use crate::storage::local::agave::reviewed::{self as scratch, Cursor, SweepPlan};

const INPUT: Uuid = Uuid::from_u128(0x39b1b666_da82_4d5a_857e_f2fb94fd26d4);
const CACHE: Uuid = Uuid::from_u128(0x5be665a3_feda_4e11_ab7a_dc3fb7094138);
const OUTPUT: Uuid = Uuid::from_u128(0x9896faa3_b609_48f8_8480_e1715730df80);

struct Claim {
    row: Artifact,
    data: String,
}

impl Claim {
    fn capture(store: &Store<'_>, id: Uuid) -> Result<Self> {
        let row = store.load(id)?;
        let data = serde_json::to_string(&row)?;
        Ok(Self { row, data })
    }

    fn validate(&self, store: &Store<'_>, path: &Path) -> Result<()> {
        let a = &self.row;
        let (kind, phase, version, inode) = match a.id {
            INPUT => (Kind::Snapshot, Retained, 10, 191_046_145),
            CACHE => (Kind::Cache, Writing, 3, 191_046_146),
            OUTPUT => (Kind::Archive, Writing, 3, 191_046_147),
            _ => bail!("foreign A5 artifact"),
        };
        ensure!(
            a.epoch == 1000
                && a.creator == "e1000-a5"
                && a.generation == 20
                && (a.kind, a.phase, a.version) == (kind, phase, version)
                && a.lane.is_none()
                && a.checkout.is_none()
                && a.set.is_none()
                && a.epoch_dir.is_some()
                && a.consumers.len() == 1
                && store.disk_path(a) == path,
            "different A5 storage assignment"
        );
        let (parent, name) = store.location(a)?;
        let dir = local::open_dir(&parent, &name)?;
        let m = dir.metadata()?;
        ensure!(
            a.dir == Some(local::identity(&dir)?)
                && m.dev() == 64512
                && m.ino() == inode
                && m.uid() == 1000
                && m.gid() == 1001
                && m.mode() & 0o7777 == 0o700,
            "untrusted A5 storage directory"
        );
        if a.id == INPUT {
            ensure!(
                a.consumers.contains("replay-1000-5")
                    && a.released.len() == 1
                    && a.released.contains(&a.creator)
                    && a.manifest.0.first().map(local::Entry::identity) == a.dir.as_ref(),
                "A5 snapshot lost its replay pin"
            );
        } else {
            ensure!(
                a.consumers.contains(&a.creator)
                    && a.released.is_empty()
                    && a.proofs.is_empty()
                    && a.manifest.0.is_empty(),
                "A5 cache or output no longer owned exclusively"
            );
        }
        Ok(())
    }
}

struct ReviewedCache<'a> {
    cache: Cache<'a>,
    claims: [Claim; 3],
    parent: File,
    name: String,
}

impl<'a> ReviewedCache<'a> {
    fn bind(store: &Store<'_>, order: &'a Order, end: i64) -> Result<Self> {
        store.fence()?;
        ensure!(
            order.node == store.node
                && order.generation == 20
                && store.generation >= 20
                && order.attempt == 5
                && order.plan.epoch == 1000
                && order.digest()? == crate::engine::proof_dump::ORDER
                && unsafe { libc::geteuid() } == 1000
                && unsafe { libc::getegid() } == 1001,
            "requires the original E1000 A5 replay"
        );
        let input = Claim::capture(store, INPUT)?;
        let work = Claim::capture(store, CACHE)?;
        let output = Claim::capture(store, OUTPUT)?;
        input.validate(store, &order.plan.snapshot_dir())?;
        work.validate(store, &order.plan.cache_path())?;
        output.validate(store, &order.plan.output_dir())?;
        let cache =
            Cache::from_order(order, end, output.row.dir.as_ref().context("no A5 output")?)?;
        let (parent, name) = store.location(&work.row)?;
        let bound = Self {
            cache,
            claims: [input, work, output],
            parent,
            name,
        };
        bound.fence(store)?;
        let output = local::open_dir(&bound.parent, &OUTPUT.to_string())?;
        let jet = local::read_file(&output, "epoch-1000.jet")?.metadata()?;
        ensure!(
            jet.dev() == 64512
                && jet.ino() == 191_046_160
                && jet.uid() == 1000
                && jet.gid() == 1001
                && jet.mode() & 0o7777 == 0o600
                && jet.len() == 0,
            "changed A5 output"
        );
        Ok(bound)
    }

    fn fence(&self, store: &Store<'_>) -> Result<()> {
        store.fence()?;
        ensure!(
            state::get::<bool>(store.db, "pause")? == Some(true)
                && !state::get::<bool>(store.db, "drain")?.unwrap_or(false)
                && state::get::<serde_json::Value>(store.db, "controller")?.is_none(),
            "A5 cache requires the stopped paused controller"
        );
        let mut current = store.db.prepare_cached(
            "SELECT EXISTS(SELECT 1 FROM storage_artifacts
               WHERE node=? AND id=? AND version=? AND data=?)",
        )?;
        let parent = local::identity(&self.parent)?;
        for Claim { row, data } in &self.claims {
            ensure!(
                row.epoch_dir.as_ref() == Some(&parent)
                    && current.query_row::<bool, _, _>(
                        params![store.node, row.id.to_string(), row.version, data],
                        |r| r.get(0)
                    )?,
                "A5 storage claim changed"
            );
            store.verify_dir(row)?;
        }
        Ok(())
    }

    // Cache::check also accepts failures during startup. This replay loaded
    // its Bank. Its complete loader layout must survive every sweep prefix.
    fn loaded(&self, m: &Manifest) -> Result<()> {
        let slot = self.cache.slot;
        let extract = format!("scratch/.snapshot-extract-{}", self.cache.archive);
        let snapshots = format!("{extract}/snapshots");
        let bank = format!("{snapshots}/{slot}");
        let links = format!("{bank}/accounts_hardlinks");
        let farm = format!("{ACCOUNTS}/snapshot/{slot}");
        let mut dirs = BTreeSet::from([
            "scratch",
            ACCOUNTS,
            RUN,
            INDEX,
            "scratch/accounts-run/snapshot",
            &farm,
            &extract,
            &snapshots,
            &bank,
            &links,
            &self.cache.scope,
        ]);
        // Only retain the small set of non-account records. The preceding
        // checks verified modes, controls, pointer target, and the entire
        // destination subtree whenever the destination is present.
        let mut files = BTreeMap::new();
        for entry in &m.0 {
            let path = entry.path.as_str();
            if entry.directory {
                dirs.remove(path);
            } else if !path.starts_with(ACCOUNTS) && !path.starts_with(INDEX) {
                files.insert(path, entry.size);
            }
        }
        let size = |name: &str| files.get(name).copied();
        let lock = format!(
            "{}/locks/epoch-{}.lock",
            self.cache.scope, self.cache.order.plan.epoch
        );
        ensure!(
            dirs.is_empty()
                && size(&lock) == Some(0)
                && size(HASHES) == Some(self.cache.hashes.len() as u64)
                && size(&format!("{extract}/.stage_unpacked")) == Some(3)
                && size(&format!("{extract}/.stage_meta_fixed")) == Some(3)
                && size(&format!("{bank}/{slot}")).is_some_and(|n| n > 0)
                && size(&format!("{links}/account_path_0")).is_some_and(|n| n > 0),
            "missing loaded A5 Bank, staging evidence or destination"
        );
        // Match ensure_snapshot_meta_files' source precedence. link_or_copy
        // may have produced a different inode, but the sizes must agree.
        let version =
            size(&format!("{extract}/version")).or_else(|| size(&format!("{snapshots}/version")));
        let status = size(&format!("{snapshots}/status_cache"));
        ensure!(
            version.is_some_and(|n| n > 0 && size(&format!("{bank}/version")) == Some(n))
                && status
                    .is_some_and(|n| n > 0 && size(&format!("{bank}/status_cache")) == Some(n)),
            "missing or inconsistent A5 loader metadata"
        );
        Ok(())
    }

    fn census(
        &self,
        _store: &Store<'_>,
        m: &Manifest,
        guard: &impl Fn() -> Result<()>,
    ) -> Result<()> {
        guard()?;
        ensure!(
            m.0.first().map(local::Entry::identity) == self.claims[1].row.dir.as_ref(),
            "A5 cache changed"
        );
        self.cache
            .check(m, Some(&local::open_dir(&self.parent, &self.name)?))?;
        self.loaded(m)?;
        guard()?;
        let path = self.cache.order.plan.cache_path();
        // The cache fd used for reading controls is closed before the probe.
        #[cfg(test)]
        if let Some(probe) = _store.probe {
            probe(&path)?;
            return guard();
        }
        local::check_agave_processes(&path, m, &self.cache.archive, self.cache.slot)?;
        guard()
    }
}

impl Store<'_> {
    pub(crate) fn inspect_proof_cache(&self, order: &Order, end: i64) -> Result<SweepPlan> {
        let bound = ReviewedCache::bind(self, order, end)?;
        let guard = || bound.fence(self);
        let plan = scratch::inspect(
            &bound.parent,
            &bound.name,
            &bound.cache.archive,
            bound.cache.slot,
            |m| bound.census(self, m, &guard),
        )?;
        guard()?;
        Ok(plan)
    }

    #[allow(clippy::too_many_arguments)]
    pub(crate) fn sweep_proof_cache(
        &self,
        order: &Order,
        end: i64,
        expected: &SweepPlan,
        prior: Option<&Cursor>,
        window: std::ops::Range<i64>,
        fence: impl Fn() -> Result<()>,
        journal: impl FnMut(&Cursor) -> Result<()>,
    ) -> Result<Cursor> {
        ReviewedCache::bind(self, order, end)?.sweep(self, expected, prior, window, fence, journal)
    }
}

impl ReviewedCache<'_> {
    fn sweep(
        &self,
        store: &Store<'_>,
        expected: &SweepPlan,
        prior: Option<&Cursor>,
        window: std::ops::Range<i64>,
        fence: impl Fn() -> Result<()>,
        mut journal: impl FnMut(&Cursor) -> Result<()>,
    ) -> Result<Cursor> {
        let guard = || {
            fence()?;
            self.fence(store)
        };
        let done = scratch::sweep(
            &self.parent,
            &self.name,
            &self.cache.archive,
            self.cache.slot,
            expected,
            prior,
            window,
            |m| self.census(store, m, &guard),
            &guard,
            |next| {
                guard()?;
                journal(next)?;
                guard()
            },
        )?;
        guard()?;
        Ok(done)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::replay::{StorageDirs, tests::audit_fixture};
    use std::{fs, os::unix::fs::PermissionsExt};

    fn complete_layout(cache: &Cache<'_>) -> Result<()> {
        let base = cache.order.plan.cache_path();
        let extract = base.join(format!("scratch/.snapshot-extract-{}", cache.archive));
        let snapshots = extract.join("snapshots");
        let slot = cache.slot.to_string();
        let bank = snapshots.join(&slot);
        let links = bank.join("accounts_hardlinks");
        let farm = base.join(ACCOUNTS).join("snapshot").join(&slot);
        let destination = base.join(&cache.scope);
        for p in [
            base.join(INDEX),
            base.join(ACCOUNTS).join("snapshot"),
            farm.clone(),
            extract.clone(),
            snapshots.clone(),
            bank.clone(),
            links.clone(),
            destination.clone(),
            destination.join("evidence"),
            destination.join("evidence/archive-batches"),
            destination.join(&cache.receipts),
            destination.join("locks"),
            destination.join("work"),
        ] {
            fs::create_dir(&p)?;
            fs::set_permissions(&p, fs::Permissions::from_mode(0o700))?;
        }
        let write = |p: PathBuf, data: &[u8]| -> Result<()> {
            fs::write(&p, data)?;
            fs::set_permissions(p, fs::Permissions::from_mode(0o600))?;
            Ok(())
        };
        write(
            destination.join(format!("locks/epoch-{}.lock", cache.order.plan.epoch)),
            b"",
        )?;
        for marker in [".stage_unpacked", ".stage_meta_fixed"] {
            write(extract.join(marker), b"ok\n")?;
        }
        write(bank.join(slot), b"bank")?;
        for (dir, name) in [(extract, "version"), (snapshots, "status_cache")] {
            write(dir.join(name), name.as_bytes())?;
            fs::hard_link(dir.join(name), bank.join(name))?;
        }
        std::os::unix::fs::symlink(farm, links.join("account_path_0"))?;
        Ok(())
    }

    fn fixture(
        test: impl FnOnce(&mut Store<'_>, &ReviewedCache<'_>, &SweepPlan) -> Result<()>,
    ) -> Result<()> {
        let (_inputs, mut plan, _, _) = audit_fixture()?;
        let tmp = tempfile::tempdir()?;
        fs::set_permissions(tmp.path(), fs::Permissions::from_mode(0o700))?;
        let db = Connection::open_in_memory()?;
        init(&db)?;
        db.execute(
            "CREATE TABLE settings(k TEXT PRIMARY KEY, v TEXT NOT NULL)",
            [],
        )?;
        state::put(&db, "generation", &20)?;
        state::put(&db, "pause", &true)?;
        let mut store = Store::open(&db, "fixture", tmp.path(), 20)?;
        store.probe = Some(|_| Ok(()));
        let create = |kind| -> Result<Claim> {
            let id = store.allocate_epoch(plan.epoch, kind, "fixture")?;
            store.begin(id)?;
            store.pin(id, "fixture")?;
            Claim::capture(&store, id)
        };
        let input = create(Kind::Snapshot)?;
        let work = create(Kind::Cache)?;
        let output = create(Kind::Archive)?;
        let cache = store.disk_path(&work.row);
        fs::copy(plan.cache_path().join(HASHES), cache.join(HASHES))?;
        fs::set_permissions(cache.join(HASHES), fs::Permissions::from_mode(0o400))?;
        let file = cache.join(RUN).join("43.1");
        fs::create_dir_all(cache.join(RUN))?;
        for p in ["scratch", ACCOUNTS, RUN] {
            fs::set_permissions(cache.join(p), fs::Permissions::from_mode(0o700))?;
        }
        fs::write(&file, b"account")?;
        fs::set_permissions(&file, fs::Permissions::from_mode(0o600))?;
        plan.storage = Some(StorageDirs {
            snapshot: store.disk_path(&input.row),
            cache,
            output: store.disk_path(&output.row),
        });
        let order = Order {
            id: Uuid::new_v4(),
            generation: 20,
            attempt: 5,
            plan,
            action: Action::Replay,
            node: "fixture".into(),
            boot: "fixture".into(),
            dir: tmp.path().join("ops"),
            issued: now() - 60,
            cpus: vec![0],
            memory: 10,
            runtime: 60,
            disk_floor: 1,
            budget: 10,
            image: sha(b"image"),
            system_scope: None,
            host_ram_floor: None,
            trace_sender: None,
        };
        // Public entry points must never admit the synthetic fixture.
        assert!(store.inspect_proof_cache(&order, now()).is_err());
        let (parent, name) = store.location(&work.row)?;
        let cache = Cache::from_order(&order, now() + 60, output.row.dir.as_ref().unwrap())?;
        complete_layout(&cache)?;
        let bound = ReviewedCache {
            cache,
            claims: [input, work, output],
            parent,
            name,
        };
        let expected = scratch::inspect(
            &bound.parent,
            &bound.name,
            &bound.cache.archive,
            bound.cache.slot,
            |m| bound.census(&store, m, &|| bound.fence(&store)),
        )?;
        assert!(
            store
                .sweep_proof_cache(
                    &order,
                    now(),
                    &expected,
                    None,
                    0..i64::MAX,
                    || panic!(),
                    |_| panic!()
                )
                .is_err()
        );
        test(&mut store, &bound, &expected)
    }

    #[test]
    fn only_the_external_cursor_changes() -> Result<()> {
        fixture(|store, bound, expected| {
            let before = store.db.total_changes();
            let done = bound.sweep(
                store,
                expected,
                None,
                0..i64::MAX,
                || Ok(()),
                |c| state::put(store.db, "cursor", c),
            )?;
            assert!(done.finished());
            assert_eq!(
                state::get::<Cursor>(store.db, "cursor")?,
                Some(done.clone())
            );
            assert_eq!(
                bound.sweep(
                    store,
                    expected,
                    Some(&done),
                    0..i64::MAX,
                    || Ok(()),
                    |_| panic!()
                )?,
                done
            );
            assert_eq!(store.db.total_changes(), before + 2);
            bound.fence(store)
        })
    }

    #[test]
    fn journal_cannot_change_a_sibling_generation_or_storage_claim() -> Result<()> {
        for fault in [
            "input",
            "cache",
            "output",
            "data",
            "dir",
            "generation",
            "pause",
            "drain",
            "controller",
            "tx",
        ] {
            fixture(|store, bound, expected| {
                let cache = bound.cache.order.plan.cache_path();
                let result = bound.sweep(
                    store,
                    expected,
                    None,
                    0..i64::MAX,
                    || Ok(()),
                    |_| {
                        let db = store.db;
                        match fault {
                            "input" | "cache" | "output" => {
                                let i = match fault {
                                    "input" => 0,
                                    "cache" => 1,
                                    _ => 2,
                                };
                                db.execute(
                                    "UPDATE storage_artifacts SET version=version+1 WHERE id=?",
                                    [bound.claims[i].row.id.to_string()],
                                )?;
                            }
                            "data" => {
                                db.execute("UPDATE storage_artifacts SET data='{}'", [])?;
                            }
                            "dir" => {
                                let p = bound.cache.order.plan.output_dir();
                                fs::rename(&p, p.with_file_name("old"))?;
                                fs::create_dir(p)?;
                            }
                            "generation" => state::put(db, "generation", &21)?,
                            "pause" => state::put(db, "pause", &false)?,
                            "drain" => state::put(db, "drain", &true)?,
                            "controller" => state::put(db, "controller", &1)?,
                            "tx" => db.execute_batch("BEGIN")?,
                            _ => unreachable!(),
                        }
                        Ok(())
                    },
                );
                assert!(result.is_err(), "{fault}");
                assert!(cache.join(RUN).join("43.1").is_file());
                Ok(())
            })?;
        }
        Ok(())
    }

    #[test]
    fn busy_cache_changed_controls_or_external_revocation_precede_journal() -> Result<()> {
        for fault in ["busy", "controls", "revoked"] {
            fixture(|store, bound, expected| {
                let cache = bound.cache.order.plan.cache_path();
                match fault {
                    "busy" => store.probe = Some(|_| bail!("reader")),
                    "controls" => {
                        fs::remove_file(cache.join(HASHES))?;
                        fs::write(cache.join(HASHES), b"wrong")?;
                        fs::set_permissions(cache.join(HASHES), fs::Permissions::from_mode(0o400))?;
                    }
                    _ => {}
                }
                assert!(
                    bound
                        .sweep(
                            store,
                            expected,
                            None,
                            0..i64::MAX,
                            || {
                                ensure!(fault != "revoked", "expired");
                                Ok(())
                            },
                            |_| panic!()
                        )
                        .is_err(),
                    "{fault}"
                );
                assert!(cache.join(RUN).join("43.1").is_file());
                Ok(())
            })?;
        }
        Ok(())
    }

    #[test]
    fn early_failure_layouts_never_qualify_as_loaded() -> Result<()> {
        fixture(|store, bound, _| {
            let cache = &bound.cache;
            let root = cache.order.plan.cache_path();
            let extract = root.join(format!("scratch/.snapshot-extract-{}", cache.archive));
            let snapshots = extract.join("snapshots");
            let bank = snapshots.join(cache.slot.to_string());
            let hold = root.parent().unwrap().join("held");
            // Use separate inodes so external links cannot mask a missing
            // source or a missing destination in the presence check.
            for (dir, name) in [(&extract, "version"), (&snapshots, "status_cache")] {
                fs::remove_file(bank.join(name))?;
                fs::copy(dir.join(name), bank.join(name))?;
            }
            let inspect = || {
                scratch::inspect(
                    &bound.parent,
                    &bound.name,
                    &cache.archive,
                    cache.slot,
                    |m| bound.census(store, m, &|| bound.fence(store)),
                )
            };
            inspect()?;
            for path in [
                root.join(&cache.scope),
                root.join(INDEX),
                root.join(RUN),
                root.join(HASHES),
                root.join(ACCOUNTS)
                    .join("snapshot")
                    .join(cache.slot.to_string()),
                extract.join(".stage_unpacked"),
                extract.join(".stage_meta_fixed"),
                extract.join("version"),
                snapshots.join("status_cache"),
                bank.join("version"),
                bank.join("status_cache"),
                bank.join(cache.slot.to_string()),
                bank.join("accounts_hardlinks/account_path_0"),
                root.join(&cache.scope)
                    .join(format!("locks/epoch-{}.lock", cache.order.plan.epoch)),
            ] {
                fs::rename(&path, &hold)?;
                let result = inspect();
                fs::rename(&hold, &path)?;
                assert!(result.is_err(), "{}", path.display());
                inspect()?;
            }
            Ok(())
        })
    }

    #[test]
    fn secondary_version_and_independent_copies_survive_with_original_sizes() -> Result<()> {
        fixture(|store, bound, _| {
            let cache = &bound.cache;
            let root = cache.order.plan.cache_path();
            let extract = root.join(format!("scratch/.snapshot-extract-{}", cache.archive));
            let snapshots = extract.join("snapshots");
            let bank = snapshots.join(cache.slot.to_string());
            fs::rename(extract.join("version"), snapshots.join("version"))?;
            for name in ["version", "status_cache"] {
                fs::remove_file(bank.join(name))?;
                fs::copy(snapshots.join(name), bank.join(name))?;
            }
            let inspect = || {
                scratch::inspect(
                    &bound.parent,
                    &bound.name,
                    &cache.archive,
                    cache.slot,
                    |m| bound.census(store, m, &|| bound.fence(store)),
                )
            };
            let plan = inspect()?;
            assert!(
                bound
                    .sweep(store, &plan, None, 0..i64::MAX, || Ok(()), |_| Ok(()))?
                    .finished()
            );
            assert_eq!(inspect()?.preserved, plan.preserved);
            fs::write(bank.join("status_cache"), b"short")?;
            assert!(inspect().is_err());
            Ok(())
        })
    }
}
