use super::*;
use std::cell::Cell;
use std::os::unix::fs::{PermissionsExt, symlink};

const ARCHIVE: &str = "snapshot-42-11111111111111111111111111111111.tar.zst";

struct Fixture {
    _dir: tempfile::TempDir,
    root: File,
    path: PathBuf,
    layout: Layout,
}

fn write(path: &Path) -> Result<()> {
    fs::write(path, b"data")?;
    fs::set_permissions(path, fs::Permissions::from_mode(0o600))?;
    Ok(())
}

impl Fixture {
    fn new() -> Result<Self> {
        let tmp = tempfile::tempdir()?;
        let root = File::open(tmp.path())?;
        let path = tmp.path().canonicalize()?.join("cache");
        mkdir(&root, "cache")?;
        let layout = Layout::new(ARCHIVE, 42)?;
        for p in [
            "scratch",
            ACCOUNTS,
            RUN,
            "scratch/accounts-run/snapshot",
            &layout.farm,
            INDEX,
            &layout.extract,
            &layout.snapshots,
            &layout.bank,
            &format!("{}/accounts_hardlinks", layout.bank),
        ] {
            let dir = path.join(p);
            fs::create_dir(&dir)?;
            fs::set_permissions(&dir, fs::Permissions::from_mode(0o700))?;
        }
        write(&path.join("epoch-hashes.txt"))?;
        fs::set_permissions(
            path.join("epoch-hashes.txt"),
            fs::Permissions::from_mode(0o400),
        )?;
        write(&path.join(&layout.bank).join("42"))?;
        for (p, leaf) in [
            (&layout.extract, "version"),
            (&layout.snapshots, "status_cache"),
        ] {
            let file = path.join(p).join(leaf);
            write(&file)?;
            fs::hard_link(file, path.join(&layout.bank).join(leaf))?;
        }
        symlink(path.join(&layout.farm), path.join(&layout.pointer))?;
        Ok(Self {
            _dir: tmp,
            root,
            path,
            layout,
        })
    }

    fn triple(&self, i: usize) -> Result<()> {
        let name = format!("41.{i}");
        let original = self.path.join(ACCOUNTS).join(&name);
        write(&original)?;
        for p in [RUN, &self.layout.farm] {
            fs::hard_link(&original, self.path.join(p).join(&name))?;
        }
        Ok(())
    }

    fn mixed() -> Result<Self> {
        let f = Self::new()?;
        f.triple(0)?;
        let original = f.path.join(ACCOUNTS).join("41.1");
        write(&original)?;
        fs::hard_link(&original, f.path.join(RUN).join("41.1"))?;
        // Snapshot copy fallback, separate from the linked run and original.
        write(&f.path.join(&f.layout.farm).join("41.1"))?;
        write(&f.path.join(RUN).join("43.2"))?;
        write(&f.path.join(INDEX).join("accounts_index_restart"))?;
        write(&f.path.join(INDEX).join(u128::MAX.to_string()))?;
        Ok(f)
    }

    fn census(&self, m: &Manifest) -> Result<()> {
        for entry in fs::read_dir("/proc/self/fd")? {
            if let Ok(p) = fs::read_link(entry?.path()) {
                ensure!(!p.starts_with(&self.path), "open cache fd during census");
            }
        }
        let ids = super::super::census(&open_dir(&self.root, "cache")?, ARCHIVE, 42, unsafe {
            libc::geteuid()
        })?;
        ensure!(
            m.0.iter().all(|e| ids.contains(&(e.id.dev, e.id.inode))),
            "incomplete census"
        );
        Ok(())
    }

    fn plan(&self) -> Result<SweepPlan> {
        inspect(&self.root, "cache", ARCHIVE, 42, |m| self.census(m))
    }

    fn run(
        &self,
        plan: &SweepPlan,
        prior: Option<&Cursor>,
        journal: impl FnMut(&Cursor) -> Result<()>,
    ) -> Result<Cursor> {
        sweep(
            &self.root,
            "cache",
            ARCHIVE,
            42,
            plan,
            prior,
            0..i64::MAX,
            |m| self.census(m),
            || Ok(()),
            journal,
        )
    }

    fn paths(&self) -> Result<Vec<PathBuf>> {
        let s = Scan::read(&self.root, "cache", ARCHIVE, 42, &self.layout, &|m| {
            self.census(m)
        })?;
        Ok(s.targets
            .iter()
            .map(|t| self.path.join(&s.tree.manifest.0[t.victim].path))
            .collect())
    }

    fn stop(&self, plan: &SweepPlan) -> Result<Cursor> {
        let mut cursor = None;
        let err = self
            .run(plan, None, |next| {
                cursor = Some(serde_json::from_slice(&serde_json::to_vec(next)?)?);
                bail!("power loss")
            })
            .unwrap_err();
        assert_eq!(err.to_string(), "power loss");
        Ok(cursor.unwrap())
    }
}

#[test]
fn distinct_prices_and_original_bank_survive() -> Result<()> {
    let f = Fixture::mixed()?;
    let plan = f.plan()?;
    assert_eq!((plan.accounts, plan.indexes, plan.names), (4, 2, 9));
    let mut ids = BTreeSet::new();
    let mut allocated = 0;
    for p in f.paths()? {
        let m = p.metadata()?;
        if ids.insert(m.ino()) {
            allocated += m.blocks() * 512;
        }
    }
    assert_eq!(plan.allocated, allocated);
    let mut records = Vec::new();
    let done = f.run(&plan, None, |c| {
        records.push(c.clone());
        Ok(())
    })?;
    assert_eq!(records.len(), 2);
    assert!(!records[0].finished());
    assert!(done.finished());
    assert_eq!(records[1], done);
    assert_eq!(done.plan, plan);
    assert_eq!(f.run(&plan, Some(&done), |_| panic!())?, done);
    assert!(f.paths()?.is_empty());
    assert_eq!(f.plan()?.preserved, plan.preserved);
    assert_eq!(
        fs::read_link(f.path.join(&f.layout.pointer))?,
        f.path.join(&f.layout.farm)
    );
    let bank = f.path.join(&f.layout.bank);
    assert_eq!(fs::read(bank.join("42"))?, b"data");
    for name in ["status_cache", "version"] {
        assert_eq!(bank.join(name).metadata()?.nlink(), 2);
    }
    write(&f.path.join(RUN).join("43.2"))?;
    assert!(f.run(&plan, Some(&done), |_| panic!()).is_err());
    Ok(())
}

#[test]
fn every_interrupted_prefix_including_inside_alias_groups_resumes() -> Result<()> {
    for n in 0..=9 {
        let f = Fixture::mixed()?;
        let plan = f.plan()?;
        let paths = f.paths()?;
        let cursor = f.stop(&plan)?;
        for p in &paths[..n] {
            fs::remove_file(p)?;
        }
        if n != 0 {
            assert!(f.run(&plan, None, |_| panic!()).is_err());
        }
        let mut last = None;
        let done = f.run(&plan, Some(&cursor), |p| {
            last = Some(p.clone());
            Ok(())
        })?;
        assert!(done.finished());
        assert_eq!(done.plan, plan);
        assert_eq!(last, Some(done));
    }
    Ok(())
}

#[test]
fn early_census_fence_and_journal_refusals_precede_unlink() -> Result<()> {
    for case in [
        "busy", "swap", "links", "expired", "journal", "plan", "drift",
    ] {
        let f = Fixture::mixed()?;
        let mut plan = f.plan()?;
        let paths = f.paths()?;
        let entered = Cell::new(false);
        if case == "plan" {
            plan.names += 1;
        }
        let r = sweep(
            &f.root,
            "cache",
            ARCHIVE,
            42,
            &plan,
            None,
            0..i64::MAX,
            |m| {
                f.census(m)?;
                match case {
                    "busy" => bail!("reader"),
                    "swap" => {
                        fs::rename(&paths[0], f.path.parent().unwrap().join("old"))?;
                        write(&paths[0])?;
                    }
                    "links" => fs::hard_link(&paths[0], f.path.parent().unwrap().join("extra"))?,
                    _ => {}
                }
                Ok(())
            },
            || {
                if entered.get() {
                    ensure!(case != "expired", "revoked");
                    if case == "drift" {
                        fs::write(&paths[0], b"drift")?;
                    }
                }
                Ok(())
            },
            |_| {
                ensure!(case != "journal", "no journal");
                entered.set(true);
                Ok(())
            },
        );
        assert!(r.is_err(), "{case}");
        assert!(paths.iter().all(|p| p.exists()), "{case}");
    }
    Ok(())
}

#[test]
fn changed_suffix_and_preserved_evidence_cannot_be_adopted_on_restart() -> Result<()> {
    for case in [
        "replaced", "hole", "write", "bank", "marker", "alias", "journal", "cursor",
    ] {
        let f = Fixture::new()?;
        f.triple(0)?;
        f.triple(1)?;
        let p = f.plan()?;
        let paths = f.paths()?;
        let mut old = f.stop(&p)?;
        fs::remove_file(&paths[0])?;
        match case {
            "replaced" => {
                fs::rename(&paths[1], f.path.parent().unwrap().join("retired"))?;
                fs::remove_file(&paths[2])?;
                write(&paths[1])?;
                fs::hard_link(&paths[1], &paths[2])?;
            }
            "hole" => fs::remove_file(&paths[4])?,
            "write" => fs::write(&paths[1], b"different bytes")?,
            "bank" => fs::write(f.path.join(&f.layout.bank).join("42"), b"changed")?,
            "marker" => write(&f.path.join(&f.layout.extract).join(".stage_unpacked"))?,
            "alias" => fs::hard_link(&paths[1], f.path.parent().unwrap().join("other"))?,
            "journal" => old.prefixes[1].hash = "0".repeat(64),
            "cursor" => old.plan.indexes += 1,
            _ => unreachable!(),
        }
        assert!(f.run(&p, Some(&old), |_| panic!()).is_err(), "{case}");
        assert!(paths[1].exists() && paths[2].exists());
    }
    Ok(())
}

#[test]
fn batch_boundary_inside_a_triple_and_final_journal_failure_both_resume() -> Result<()> {
    let f = Fixture::new()?;
    for n in 0..=(BATCH / 3) {
        f.triple(n)?;
    }
    let plan = f.plan()?;
    let mut prior = None;
    let err = f
        .run(&plan, None, |c| {
            prior = Some(c.clone());
            ensure!(c.remaining > 2, "first batch synced");
            Ok(())
        })
        .unwrap_err();
    assert_eq!(err.to_string(), "first batch synced");
    assert_eq!(f.paths()?.len(), 2);
    let prior = prior.unwrap();
    assert!(prior.prefixes[0].partial);
    let mut resumed = None;
    let err = f
        .run(&plan, Some(&prior), |c| {
            ensure!(!c.finished(), "final write failed");
            resumed = Some(c.clone());
            Ok(())
        })
        .unwrap_err();
    assert_eq!(err.to_string(), "final write failed");
    assert!(f.paths()?.is_empty());
    assert!(f.run(&plan, resumed.as_ref(), |_| Ok(()))?.finished());
    Ok(())
}

#[test]
fn no_invalid_names_or_external_aliases() -> Result<()> {
    for (parent, name) in [
        (INDEX, "001"),
        (INDEX, "+1"),
        (ACCOUNTS, "43.1"),
        (RUN, "01.1"),
        (RUN, "43.-1"),
        (RUN, "43.1.bak"),
    ] {
        let f = Fixture::mixed()?;
        write(&f.path.join(parent).join(name))?;
        assert!(f.plan().is_err(), "{parent}/{name}");
    }
    let f = Fixture::mixed()?;
    let account = f.path.join(RUN).join("43.2");
    fs::hard_link(account, f.path.join(&f.layout.bank).join("43.2"))?;
    assert!(f.plan().is_err());
    assert!(inspect(&f.root, "../cache", ARCHIVE, 42, |_| panic!()).is_err());
    Ok(())
}

#[test]
fn revoked_mid_batch_keeps_the_previous_cursor_and_rechecks_after_sync() -> Result<()> {
    let f = Fixture::new()?;
    for n in 0..50 {
        f.triple(n)?;
    }
    let plan = f.plan()?;
    let started = Cell::new(false);
    let ticks = Cell::new(0);
    let mut journal = None;
    let err = sweep(
        &f.root,
        "cache",
        ARCHIVE,
        42,
        &plan,
        None,
        0..i64::MAX,
        |m| f.census(m),
        || {
            if started.get() {
                ensure!(ticks.get() == 0, "revoked");
                ticks.set(1);
            }
            Ok(())
        },
        |c| {
            started.set(true);
            journal = Some(c.clone());
            Ok(())
        },
    )
    .unwrap_err();
    assert_eq!(err.to_string(), "revoked");
    assert_eq!(f.paths()?.len(), 150 - 128);
    let checks = Cell::new(0);
    let mut finished = false;
    let err = sweep(
        &f.root,
        "cache",
        ARCHIVE,
        42,
        &plan,
        journal.as_ref(),
        0..i64::MAX,
        |m| {
            f.census(m)?;
            if checks.replace(1) == 1 {
                write(&f.path.join(RUN).join("43.7"))?;
            }
            Ok(())
        },
        || Ok(()),
        |c| {
            finished = c.finished();
            Ok(())
        },
    )
    .unwrap_err();
    assert!(err.to_string().contains("changed"));
    assert!(!finished);
    assert_eq!(f.paths()?.len(), 1);
    Ok(())
}

#[test]
fn expired_between_approval_and_first_unlink_leaves_the_whole_set() -> Result<()> {
    let f = Fixture::mixed()?;
    let plan = f.plan()?;
    let names = f.paths()?;
    assert!(plan.names > 0 && !names.is_empty());
    let err = sweep(
        &f.root,
        "cache",
        ARCHIVE,
        42,
        &plan,
        None,
        0..crate::state::now(),
        |m| f.census(m),
        || Ok(()),
        |_| Ok(()),
    )
    .unwrap_err();
    assert_eq!(err.to_string(), "account sweep authority expired");
    assert_eq!(f.paths()?, names);
    Ok(())
}
