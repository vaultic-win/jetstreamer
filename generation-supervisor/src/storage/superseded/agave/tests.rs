use super::*;
use crate::replay::{StorageDirs, tests::audit_fixture};
use std::{
    cell::Cell,
    fs,
    os::unix::fs::{MetadataExt, PermissionsExt, symlink},
};
use tempfile::TempDir;

struct Fixture {
    _inputs: TempDir,
    root: TempDir,
    db: Connection,
    id: Uuid,
    order: Order,
    pointer: PathBuf,
    farm: PathBuf,
    unpacked: PathBuf,
}

impl Fixture {
    fn new(attempt: u64) -> Result<Self> {
        let (inputs, mut plan, _, _) = audit_fixture()?;
        let root = tempfile::tempdir()?;
        fs::set_permissions(root.path(), fs::Permissions::from_mode(0o700))?;
        let db = Connection::open_in_memory()?;
        init(&db)?;
        db.execute(
            "CREATE TABLE settings(k TEXT PRIMARY KEY,v TEXT NOT NULL)",
            [],
        )?;
        state::put(&db, "generation", &1)?;
        let store = Store::open(&db, "fixture", root.path(), 1)?;
        let creator = format!("e{}-a{attempt}", plan.epoch);
        let id = store.allocate_epoch(plan.epoch, Kind::Cache, &creator)?;
        let path = store.begin(id)?;
        store.pin(id, &creator)?;
        drop(store);
        fs::copy(plan.cache_path().join(HASHES), path.join(HASHES))?;
        plan.storage = Some(StorageDirs {
            snapshot: plan.snapshot_dir(),
            cache: path.clone(),
            output: plan.output_dir(),
        });
        let order = Order {
            id: Uuid::new_v4(),
            generation: 1,
            attempt,
            plan,
            action: Action::Replay,
            node: "fixture".into(),
            boot: "boot".into(),
            dir: inputs.path().join("operation"),
            issued: now() - 60,
            cpus: vec![0],
            memory: 10,
            runtime: 60,
            disk_floor: 1,
            budget: 10,
            image: sha(b"fixture"),
            system_scope: None,
            host_ram_floor: None,
            trace_sender: None,
        };
        let cache = Cache::from_order(&order, now())?;
        let slot = cache.slot.to_string();
        let farm = path.join(ACCOUNTS).join("snapshot").join(&slot);
        let extract = path.join(format!("scratch/.snapshot-extract-{}", cache.archive));
        let bank = extract.join("snapshots").join(&slot);
        let links = bank.join("accounts_hardlinks");
        for dir in [
            path.join(RUN),
            path.join(INDEX),
            farm.clone(),
            links.clone(),
        ] {
            fs::create_dir_all(dir)?;
        }
        for dir in [
            path.join("scratch"),
            path.join(ACCOUNTS),
            path.join(RUN),
            path.join(INDEX),
            farm.parent().unwrap().to_owned(),
            farm.clone(),
            extract.clone(),
            links.clone(),
        ] {
            fs::set_permissions(dir, fs::Permissions::from_mode(0o700))?;
        }
        for dir in [extract.join("snapshots"), bank.clone()] {
            fs::set_permissions(dir, fs::Permissions::from_mode(0o755))?;
        }
        let write = |path: &std::path::Path, bytes: &[u8]| -> Result<()> {
            fs::write(path, bytes)?;
            fs::set_permissions(path, fs::Permissions::from_mode(0o600))?;
            Ok(())
        };
        let pointer = links.join("account_path_0");
        symlink(&farm, &pointer)?;
        let original = path.join(ACCOUNTS).join("34.5");
        write(&original, b"appendvec")?;
        fs::hard_link(&original, farm.join("34.5"))?;
        // Two distinct failed warmup layouts, with reduced file counts.
        // A1 linked the run copy but left an empty index. A2 built its
        // index and left the run directory empty.
        if attempt == 1 {
            fs::hard_link(&original, path.join(RUN).join("34.5"))?;
        } else {
            write(&path.join(INDEX).join("accounts_index_restart"), b"restart")?;
            write(&path.join(INDEX).join(u128::MAX.to_string()), b"index")?;
        }
        let unpacked = extract.join(".stage_unpacked");
        write(&unpacked, b"ok\n")?;
        write(&extract.join(".stage_meta_fixed"), b"ok\n")?;
        write(&bank.join(&slot), b"bank")?;
        for (base, leaf) in [
            (extract.clone(), "version"),
            (extract.join("snapshots"), "status_cache"),
        ] {
            write(&base.join(leaf), b"metadata")?;
            fs::hard_link(base.join(leaf), bank.join(leaf))?;
        }
        Ok(Self {
            _inputs: inputs,
            root,
            db,
            id,
            order,
            pointer,
            farm,
            unpacked,
        })
    }

    fn store(&self) -> Result<Store<'_>> {
        let mut store = Store::open(&self.db, "fixture", self.root.path(), 1)?;
        store.probe = Some(|_| Ok(()));
        Ok(store)
    }
}

#[test]
fn both_failed_attempts_require_a_fresh_census_then_an_ordinary_manifest() -> Result<()> {
    for attempt in [1, 2] {
        let f = Fixture::new(attempt)?;
        let s = f.store()?;
        let mut a = s.load(f.id)?;
        let cache = Cache::from_order(&f.order, now())?;
        let path = f.order.plan.cache_path();
        assert_eq!(fs::metadata(f.farm.join("34.5"))?.nlink(), 4 - attempt);
        assert_eq!(
            fs::read_dir(path.join(INDEX))?.count(),
            if attempt == 1 { 0 } else { 2 }
        );
        assert_eq!(
            fs::read_dir(path.join(RUN))?.count(),
            if attempt == 1 { 1 } else { 0 }
        );
        assert!(s.snapshot_tree(&a).is_err());
        let confirmed = Cell::new(false);
        let removed = cache.reduce(
            &s,
            &mut a,
            "review",
            || {
                confirmed.set(true);
                Ok(())
            },
            || Ok(()),
        )?;
        // Pointer, version and status aliases, plus either two or one
        // appendvec aliases. No index files count toward this number.
        assert_eq!(removed, 6 - attempt);
        assert!(confirmed.get());
        assert!(!f.pointer.is_symlink());
        assert!(!f.farm.join("34.5").exists());
        assert!(!path.join(RUN).join("34.5").exists());
        assert_eq!(fs::metadata(path.join(ACCOUNTS).join("34.5"))?.nlink(), 1);
        assert_eq!(
            fs::read(f.order.plan.cache_path().join(ACCOUNTS).join("34.5"))?,
            b"appendvec"
        );
        a.manifest = cache.freeze(&s, &a)?;
        check_members(&a, &f.order, a.dir.as_ref().unwrap(), now())?;
        // Even a half-removed attempt must pass the original full inventory.
        a.phase = Removing;
        a.manifest
            .0
            .iter_mut()
            .find(|e| e.path == HASHES)
            .unwrap()
            .hash = sha(b"other");
        assert!(check_members(&a, &f.order, a.dir.as_ref().unwrap(), now()).is_err());
        assert!(
            cache
                .reduce(&s, &mut a, "review", || panic!(), || panic!())
                .is_err()
        );
    }
    Ok(())
}

#[test]
fn unknown_members_and_foreign_links_block_even_the_first_alias() -> Result<()> {
    for case in [
        "agave-receipt.json",
        "scratch/archive-batch.json",
        "scratch/epoch-1001.jet",
        "scratch/accounts-run/03.6",
        "scratch/accounts-run/500000000.1",
        "scratch/accounts-run/run/9000000000.1",
        "scratch/accounts-index/00",
        "scratch/accounts-index/340282366920938463463374607431768211456",
        "other-bank",
        "staging",
        "external",
        "mode",
        "directory-mode",
        "checkpoint-mode",
        "hashes",
        "marker",
        "missing",
    ] {
        let f = Fixture::new(1)?;
        let s = f.store()?;
        let mut a = s.load(f.id)?;
        let path = f.order.plan.cache_path();
        match case {
            "other-bank" => fs::create_dir(f.farm.parent().unwrap().join("99"))?,
            "staging" => fs::create_dir(path.join("scratch/staged"))?,
            "external" => fs::hard_link(f.farm.join("34.5"), f.root.path().join("foreign"))?,
            "mode" => fs::set_permissions(f.farm.join("34.5"), fs::Permissions::from_mode(0o644))?,
            "directory-mode" => {
                fs::set_permissions(path.join(INDEX), fs::Permissions::from_mode(0o755))?
            }
            "checkpoint-mode" => {
                fs::set_permissions(path.join(HASHES), fs::Permissions::from_mode(0o600))?
            }
            "marker" => fs::write(&f.unpacked, b"no\n")?,
            "missing" => fs::remove_file(path.join(HASHES))?,
            "hashes" => {
                let name = path.join(HASHES);
                let mut bytes = fs::read(&name)?;
                bytes[0] ^= 1;
                fs::remove_file(&name)?;
                fs::write(&name, bytes)?;
                fs::set_permissions(&name, fs::Permissions::from_mode(0o400))?;
            }
            p => {
                fs::write(path.join(p), b"foreign")?;
                fs::set_permissions(path.join(p), fs::Permissions::from_mode(0o600))?;
            }
        }
        let cache = Cache::from_order(&f.order, now())?;
        assert!(
            cache
                .reduce(&s, &mut a, "review", || panic!(), || Ok(()))
                .is_err(),
            "{case}"
        );
        assert!(
            f.pointer.is_symlink() && f.farm.join("34.5").exists(),
            "{case}"
        );
    }
    Ok(())
}

#[test]
fn stale_landing_busy_cache_and_revocation_cannot_grant_a_restart() -> Result<()> {
    let f = Fixture::new(2)?;
    let cache = Cache::from_order(&f.order, now())?;
    let mut s = f.store()?;
    let mut a = s.load(f.id)?;
    let mut foreign = s.load(f.id)?;
    foreign.consumers.insert("other".into());
    assert!(
        cache
            .reduce(&s, &mut foreign, "review", || panic!(), || panic!())
            .is_err()
    );
    assert!(
        cache
            .reduce(&s, &mut a, "review", || bail!("pair changed"), || Ok(()))
            .is_err()
    );
    s.probe = Some(|_| bail!("still in use"));
    assert!(
        cache
            .reduce(&s, &mut a, "review", || Ok(()), || Ok(()))
            .is_err()
    );
    assert!(f.pointer.is_symlink());
    s.probe = Some(|_| Ok(()));
    let interrupted = cache.reduce(
        &s,
        &mut a,
        "review",
        || Ok(()),
        || {
            ensure!(f.pointer.is_symlink(), "lease revoked after pointer");
            Ok(())
        },
    );
    assert!(interrupted.is_err());
    assert!(!f.pointer.is_symlink() && f.farm.join("34.5").exists());
    drop(s);
    let mut s = f.store()?;
    let mut a = s.load(f.id)?;
    assert_eq!(a.phase, Writing);
    assert!(
        cache
            .reduce(&s, &mut a, "review", || bail!("offline"), || Ok(()))
            .is_err()
    );
    assert!(f.farm.join("34.5").exists());
    cache.reduce(&s, &mut a, "review", || Ok(()), || Ok(()))?;
    cache.check(&cache.freeze(&s, &a)?, None)?;
    // No aliases remain. A fresh census, control bytes and lifetime checks
    // are still mandatory before manifest capture.
    s.probe = Some(|_| bail!("new consumer"));
    assert!(cache.freeze(&s, &a).is_err());
    s.probe = Some(|_| Ok(()));
    let stale = Cache::from_order(&f.order, f.order.issued)?;
    assert!(stale.freeze(&s, &a).is_err());
    fs::write(f.order.plan.cache_path().join("agave-receipt.json"), b"new")?;
    assert!(cache.freeze(&s, &a).is_err());
    Ok(())
}
