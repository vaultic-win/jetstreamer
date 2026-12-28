//! Each failed replay remains pinned. Only the caller can authenticate a
//! review and commit progress. No storage row changes phase or ownership.
use super::*;
use crate::engine::{interruption, proof_dump, vote_dump};
use crate::storage::local::agave::reviewed::{self as scratch, Cursor, SweepPlan};

struct Pins {
    order: &'static str,
    artifacts: [Uuid; 3],
    versions: [u64; 3],
    directories: [u64; 3],
    jet_inode: u64,
    jet_bytes: u64,
    attempt: u64,
    generation: u64,
}

const VOTE: Pins = Pins {
    order: vote_dump::ORDER,
    artifacts: [
        Uuid::from_u128(0x95d0b43d_73d8_4b19_abc2_a38d60e9e642),
        Uuid::from_u128(0xa04a27b2_60a9_4826_86a7_e321bd4f58c2),
        Uuid::from_u128(0x16c3eab5_881a_4aaa_9f38_006606416db1),
    ],
    versions: [10, 3, 3],
    directories: [177_471_512, 177_471_513, 177_471_514],
    jet_inode: 177_471_527,
    jet_bytes: 0,
    attempt: 4,
    generation: 16,
};

const PROOF: Pins = Pins {
    order: proof_dump::ORDER,
    artifacts: [
        Uuid::from_u128(0x39b1b666_da82_4d5a_857e_f2fb94fd26d4),
        Uuid::from_u128(0x5be665a3_feda_4e11_ab7a_dc3fb7094138),
        Uuid::from_u128(0x9896faa3_b609_48f8_8480_e1715730df80),
    ],
    versions: [10, 3, 3],
    directories: [191_046_145, 191_046_146, 191_046_147],
    jet_inode: 191_046_160,
    jet_bytes: 0,
    attempt: 5,
    generation: 20,
};

const INTERRUPTED: Pins = Pins {
    order: interruption::ORDER,
    artifacts: interruption::ARTIFACTS,
    versions: [10, 3, 3],
    directories: [191_046_168, 191_046_169, 191_046_170],
    jet_inode: 191_046_183,
    jet_bytes: 2_391_808_853,
    attempt: 6,
    generation: 24,
};

impl Pins {
    fn for_order(attempt: u64, generation: i64, digest: &str) -> Result<&'static Self> {
        let pins = match attempt {
            4 => &VOTE,
            5 => &PROOF,
            6 => &INTERRUPTED,
            _ => bail!("no reviewed account cache for this attempt"),
        };
        pins.check(attempt, generation, digest)?;
        Ok(pins)
    }

    fn check(&self, attempt: u64, generation: i64, digest: &str) -> Result<()> {
        ensure!(
            attempt == self.attempt
                && generation == i64::try_from(self.generation)?
                && digest.len() == 64
                && digest == self.order
                && self.artifacts.iter().all(|id| !id.is_nil())
                && BTreeSet::from(self.artifacts).len() == 3
                && self.versions.iter().all(|v| *v > 0)
                && self
                    .directories
                    .iter()
                    .all(|v| *v > 0 && *v != self.jet_inode)
                && BTreeSet::from(self.directories).len() == 3,
            "different E1000 replay order"
        );
        Ok(())
    }

    fn check_output(&self, parent: &File) -> Result<()> {
        let output = local::open_dir(parent, &self.artifacts[2].to_string())?;
        let jet = local::read_file(&output, "epoch-1000.jet")?.metadata()?;
        ensure!(
            jet.dev() == 64512
                && jet.ino() == self.jet_inode
                && jet.uid() == 1000
                && jet.gid() == 1001
                && jet.mode() & 0o7777 == 0o600
                && jet.len() == self.jet_bytes,
            "changed E1000 A{} output",
            self.attempt
        );
        Ok(())
    }
}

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

    fn validate(&self, store: &Store<'_>, pins: &Pins, position: usize, path: &Path) -> Result<()> {
        let a = &self.row;
        let (kind, phase) = [
            (Kind::Snapshot, Retained),
            (Kind::Cache, Writing),
            (Kind::Archive, Writing),
        ][position];
        ensure!(
            a.id == pins.artifacts[position]
                && a.epoch == 1000
                && a.creator == format!("e1000-a{}", pins.attempt)
                && a.generation == pins.generation
                && (a.kind, a.phase, a.version) == (kind, phase, pins.versions[position])
                && a.lane.is_none()
                && a.checkout.is_none()
                && a.set.is_none()
                && a.epoch_dir.is_some()
                && a.consumers.len() == 1
                && store.disk_path(a) == path,
            "different E1000 storage assignment"
        );
        let (parent, name) = store.location(a)?;
        let dir = local::open_dir(&parent, &name)?;
        let m = dir.metadata()?;
        ensure!(
            a.dir == Some(local::identity(&dir)?)
                && m.dev() == 64512
                && m.ino() == pins.directories[position]
                && m.uid() == 1000
                && m.gid() == 1001
                && m.mode() & 0o7777 == 0o700,
            "untrusted E1000 storage directory"
        );
        if kind == Kind::Snapshot {
            ensure!(
                a.consumers
                    .contains(&format!("replay-1000-{}", pins.attempt))
                    && a.released.len() == 1
                    && a.released.contains(&a.creator)
                    && a.manifest.0.first().map(local::Entry::identity) == a.dir.as_ref(),
                "E1000 snapshot lost its replay pin"
            );
        } else {
            ensure!(
                a.consumers.contains(&a.creator)
                    && a.released.is_empty()
                    && a.proofs.is_empty()
                    && a.manifest.0.is_empty(),
                "E1000 cache or output no longer owned exclusively"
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

fn vote_input(operation: Uuid, device: u64, inode: u64, mount: u64) -> Result<()> {
    ensure!(
        operation == Uuid::from_u128(0x91660a75_b983_4acb_9d1d_ea62278a937b)
            && (device, inode, mount) == (64512, 177_471_516, 125),
        "different E1000 A4 operation or bootstrap"
    );
    Ok(())
}

impl<'a> ReviewedCache<'a> {
    fn bind(store: &Store<'_>, order: &'a Order, end: i64) -> Result<Self> {
        store.fence()?;
        let pins = Pins::for_order(order.attempt, order.generation, &order.digest()?)?;
        ensure!(
            order.node == store.node
                && order.plan.epoch == 1000
                && store.generation >= pins.generation
                && unsafe { libc::geteuid() } == 1000
                && unsafe { libc::getegid() } == 1001,
            "requires the original E1000 replay"
        );
        let input = Claim::capture(store, pins.artifacts[0])?;
        let work = Claim::capture(store, pins.artifacts[1])?;
        let output = Claim::capture(store, pins.artifacts[2])?;
        input.validate(store, pins, 0, &order.plan.snapshot_dir())?;
        work.validate(store, pins, 1, &order.plan.cache_path())?;
        output.validate(store, pins, 2, &order.plan.output_dir())?;
        let cache = Cache::from_order(
            order,
            end,
            output.row.dir.as_ref().context("no E1000 output")?,
        )?;
        let (parent, name) = store.location(&work.row)?;
        let bound = Self {
            cache,
            claims: [input, work, output],
            parent,
            name,
        };
        bound.fence(store)?;
        bound.check_siblings(pins)?;
        Ok(bound)
    }

    fn check_siblings(&self, pins: &Pins) -> Result<()> {
        if pins.attempt == VOTE.attempt {
            // All three directories open beneath the same epoch fd with
            // RESOLVE_NO_XDEV. Check the original mount at the snapshot.
            let input = local::open_dir(&self.parent, &pins.artifacts[0].to_string())?;
            let snapshot = local::read_file(&input, &self.cache.archive)?;
            let id = local::identity(&snapshot)?;
            let m = snapshot.metadata()?;
            vote_input(self.cache.order.id, m.dev(), m.ino(), id.mount())?;
            let manifest = &self.claims[0].row.manifest;
            ensure!(
                manifest.0.iter().any(|file| !file.directory
                    && file.path == self.cache.archive
                    && file.size == m.len()
                    && file.identity() == &id),
                "different E1000 A4 snapshot claim"
            );
        }
        pins.check_output(&self.parent)
    }

    fn fence(&self, store: &Store<'_>) -> Result<()> {
        store.fence()?;
        ensure!(
            state::get::<bool>(store.db, "pause")? == Some(true)
                && !state::get::<bool>(store.db, "drain")?.unwrap_or(false)
                && state::get::<serde_json::Value>(store.db, "controller")?.is_none(),
            "E1000 cache requires the stopped paused controller"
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
                "E1000 storage claim changed"
            );
            store.verify_dir(row)?;
        }
        Ok(())
    }
}

impl Cache<'_> {
    // Cache::check also accepts failures during startup. This replay loaded
    // its Bank. Its complete loader layout must survive every sweep prefix.
    pub(super) fn loaded(&self, m: &Manifest) -> Result<()> {
        let slot = self.slot;
        let extract = format!("scratch/.snapshot-extract-{}", self.archive);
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
            &self.scope,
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
        let lock = format!("{}/locks/epoch-{}.lock", self.scope, self.order.plan.epoch);
        ensure!(
            dirs.is_empty()
                && size(&lock) == Some(0)
                && size(HASHES) == Some(self.hashes.len() as u64)
                && size(&format!("{extract}/.stage_unpacked")) == Some(3)
                && size(&format!("{extract}/.stage_meta_fixed")) == Some(3)
                && size(&format!("{bank}/{slot}")).is_some_and(|n| n > 0)
                && size(&format!("{links}/account_path_0")).is_some_and(|n| n > 0),
            "missing loaded E1000 Bank, staging evidence or destination"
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
            "missing or inconsistent E1000 loader metadata"
        );
        Ok(())
    }
}

impl ReviewedCache<'_> {
    fn census(
        &self,
        _store: &Store<'_>,
        m: &Manifest,
        guard: &impl Fn() -> Result<()>,
    ) -> Result<()> {
        guard()?;
        ensure!(
            m.0.first().map(local::Entry::identity) == self.claims[1].row.dir.as_ref(),
            "E1000 cache changed"
        );
        self.cache
            .check(m, Some(&local::open_dir(&self.parent, &self.name)?))?;
        self.cache.loaded(m)?;
        guard()?;
        let path = self.cache.order.plan.cache_path();
        // The cache fd used for reading controls is closed before the probe.
        #[cfg(test)]
        if let Some(probe) = _store.probe {
            probe(&path)?;
            return guard();
        }
        // Recheck the retained siblings on both sides of the sweep.
        let order = self.cache.order;
        self.check_siblings(Pins::for_order(
            order.attempt,
            order.generation,
            &order.digest()?,
        )?)?;
        local::check_agave_processes(&path, m, &self.cache.archive, self.cache.slot)?;
        guard()
    }
}

impl Store<'_> {
    pub(crate) fn inspect_reviewed_cache(&self, order: &Order, end: i64) -> Result<SweepPlan> {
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
    pub(crate) fn sweep_reviewed_cache(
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

    #[test]
    fn vote_requires_the_original_order_storage_and_snapshot() -> Result<()> {
        let digest = "b4086d9dae540e7d245d66da7c393c178d7cb23312495c67ab14ff2eb4ffa99d";
        let vote = Pins::for_order(4, 16, digest)?;
        assert_eq!(vote.versions, [10, 3, 3]);
        assert_eq!(vote.directories, [177_471_512, 177_471_513, 177_471_514]);
        assert_eq!((vote.jet_inode, vote.jet_bytes), (177_471_527, 0));
        assert_eq!(
            vote.artifacts,
            [
                Uuid::parse_str("95d0b43d-73d8-4b19-abc2-a38d60e9e642")?,
                Uuid::parse_str("a04a27b2-60a9-4826-86a7-e321bd4f58c2")?,
                Uuid::parse_str("16c3eab5-881a-4aaa-9f38-006606416db1")?,
            ]
        );
        for (attempt, generation, order) in [
            (3, 16, digest),
            (4, 20, digest),
            (4, 16, proof_dump::ORDER),
            (4, 16, interruption::ORDER),
            (5, 20, digest),
            (6, 24, digest),
        ] {
            assert!(Pins::for_order(attempt, generation, order).is_err());
        }
        let operation = Uuid::parse_str("91660a75-b983-4acb-9d1d-ea62278a937b")?;
        vote_input(operation, 64512, 177_471_516, 125)?;
        assert!(vote_input(Uuid::nil(), 64512, 177_471_516, 125).is_err());
        assert!(vote_input(operation, 64513, 177_471_516, 125).is_err());
        assert!(vote_input(operation, 64512, vote.jet_inode, 125).is_err());
        assert!(vote_input(operation, 64512, 177_471_516, 126).is_err());
        Ok(())
    }

    #[test]
    fn proof_and_interruption_require_disjoint_orders_and_artifact_pins() -> Result<()> {
        let a5 = Pins::for_order(5, 20, proof_dump::ORDER)?;
        assert_eq!(a5.jet_bytes, 0);
        let fixture = Pins {
            order: "5ad3aa66835b5e3ca3d07fbf4bf7c57efc640d999a2455a272dfac8342170060",
            artifacts: [Uuid::from_u128(1), Uuid::from_u128(2), Uuid::from_u128(3)],
            versions: [10, 3, 3],
            directories: [5, 6, 7],
            ..INTERRUPTED
        };
        assert_eq!(fixture.jet_inode, 191_046_183);
        assert_eq!(fixture.jet_bytes, 2_391_808_853);
        fixture.check(6, 24, fixture.order)?;
        for (attempt, generation, digest) in [
            (5, 24, proof_dump::ORDER),
            (6, 20, fixture.order),
            (6, 24, proof_dump::ORDER),
            (5, 20, fixture.order),
            (7, 24, fixture.order),
            (4, 20, proof_dump::ORDER),
            (6, 24, ""),
        ] {
            assert!(Pins::for_order(attempt, generation, digest).is_err());
            assert!(fixture.check(attempt, generation, digest).is_err());
        }
        let blank = Pins {
            artifacts: [Uuid::nil(); 3],
            ..fixture
        };
        assert!(blank.check(6, 24, blank.order).is_err());
        let missing = Pins {
            directories: [1, 0, 3],
            ..fixture
        };
        assert!(missing.check(6, 24, missing.order).is_err());
        for bad in [
            Pins {
                directories: [1, 2, 2],
                ..fixture
            },
            Pins {
                directories: [1, 2, fixture.jet_inode],
                ..fixture
            },
            Pins {
                versions: [0, 3, 3],
                ..fixture
            },
            Pins {
                artifacts: [fixture.artifacts[0]; 3],
                ..fixture
            },
        ] {
            assert!(bad.check(6, 24, bad.order).is_err());
        }
        Ok(())
    }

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
        assert!(store.inspect_reviewed_cache(&order, now()).is_err());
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
                .sweep_reviewed_cache(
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
