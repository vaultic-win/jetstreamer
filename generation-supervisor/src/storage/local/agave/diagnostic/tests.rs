use super::*;
use std::os::unix::fs::{PermissionsExt, symlink};
use tempfile::TempDir;

const ARCHIVE: &str = "snapshot-42-11111111111111111111111111111111.tar.zst";
struct Fixture {
    _dir: TempDir,
    workspace: Scratch,
    root: PathBuf,
    state: PathBuf,
    layout: Layout,
}
fn mode(path: &Path, bits: u32) -> Result<()> {
    fs::set_permissions(path, fs::Permissions::from_mode(bits))?;
    Ok(())
}
fn write(path: &Path, text: &str) -> Result<()> {
    fs::write(path, text)?;
    mode(path, 0o600)
}
impl Fixture {
    fn new(count: usize) -> Result<Self> {
        let dir = tempfile::tempdir()?;
        let root = dir
            .path()
            .canonicalize()?
            .join("diagnostics/epoch-1000")
            .join(Uuid::new_v4().to_string());
        let state = root.join("state");
        let layout = Layout::new(ARCHIVE, 42)?;
        for p in [
            "",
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
            let d = state.join(p);
            fs::create_dir_all(&d)?;
            mode(
                &d,
                if p == layout.snapshots || p == layout.bank {
                    0o755
                } else {
                    0o700
                },
            )?;
        }
        mode(&root, 0o700)?;
        mode(root.parent().unwrap(), 0o700)?;
        let workspace = Scratch::capture(&root)?;
        write(&root.join(ARCHIVE), "original")?;
        write(&state.join("epoch-hashes.txt"), "checked")?;
        mode(&state.join("epoch-hashes.txt"), 0o400)?;
        write(&state.join(&layout.bank).join("42"), "bank")?;
        for leaf in [".stage_unpacked", ".stage_meta_fixed"] {
            write(&state.join(&layout.extract).join(leaf), "ok\n")?;
        }
        for (base, name) in [
            (&layout.extract, "version"),
            (&layout.snapshots, "status_cache"),
        ] {
            let source = state.join(base).join(name);
            write(&source, name)?;
            fs::hard_link(&source, state.join(&layout.bank).join(name))?;
        }
        symlink(state.join(&layout.farm), state.join(&layout.pointer))?;
        for id in 0..count {
            let name = format!("41.{id}");
            let original = state.join(ACCOUNTS).join(&name);
            write(&original, "account")?;
            fs::hard_link(&original, state.join(&layout.farm).join(name))?;
        }
        for name in [
            "accounts_index_restart",
            "144432070597872954729324241309331189863",
        ] {
            write(&state.join(INDEX).join(name), "index")?;
        }
        Ok(Self {
            _dir: dir,
            root,
            state,
            layout,
            workspace,
        })
    }
    fn cache(&self) -> DiagnosticCache<'_> {
        DiagnosticCache {
            path: &self.root,
            workspace: &self.workspace,
            slot: 42,
            hashes: "checked".into(),
            archive: ARCHIVE.into(),
        }
    }
    fn before(&self) -> PathBuf {
        self.state.join(ACCOUNTS).join("41.0")
    }
    fn pair(&self) -> PathBuf {
        self.state.join(&self.layout.farm).join("41.0")
    }
    fn scan(&self, m: &Manifest) -> Result<()> {
        let request = self.cache().request(&m.0[0].id)?;
        let (root, ids) = census_tree(&parse_request(&request)?, unsafe { libc::geteuid() })?;
        ensure!(
            root == self.root && m.0.iter().all(|e| ids.contains(&(e.id.dev, e.id.inode))),
            "missing state"
        );
        let original = self.root.join(ARCHIVE).metadata()?;
        ensure!(
            ids.contains(&(original.dev(), original.ino())),
            "missing original"
        );
        Ok(())
    }
}
#[test]
fn only_duplicate_restore_account_data_goes_and_each_inode_counts_once() -> Result<()> {
    let f = Fixture::new(2)?;
    let state = &f.state;
    let original = state.join(&f.layout.bank).join("42").metadata()?.ino();
    let mut allocated = 0;
    for file in [
        f.before(),
        state.join(ACCOUNTS).join("41.1"),
        state.join(INDEX).join("accounts_index_restart"),
        state
            .join(INDEX)
            .join("144432070597872954729324241309331189863"),
    ] {
        allocated += file.metadata()?.blocks() * 512;
    }
    let mut entries = 0;
    let proof = f.cache().prune_checked(
        None,
        |_| {
            entries += 1;
            Ok(())
        },
        || Ok(()),
        |m| f.scan(m),
    )?;
    assert_eq!(
        (proof.accounts, proof.indexes, proof.allocated, entries),
        (2, 2, allocated, 1)
    );
    assert!(fs::read_dir(state.join(INDEX))?.next().is_none());
    assert!(!f.before().exists() && !f.pair().exists());
    assert_eq!(
        fs::read_link(state.join(&f.layout.pointer))?,
        state.join(&f.layout.farm)
    );
    assert!(state.join(&f.layout.farm).is_dir());
    assert_eq!(
        state.join(&f.layout.bank).join("42").metadata()?.ino(),
        original
    );
    for name in ["version", "status_cache"] {
        assert_eq!(state.join(&f.layout.bank).join(name).metadata()?.nlink(), 2);
    }
    assert_eq!(fs::read(f.root.join(ARCHIVE))?, b"original");
    assert_eq!(
        proof,
        f.cache()
            .prune_checked(Some(&proof), |_| panic!(), || Ok(()), |m| f.scan(m))?
    );
    Ok(())
}
#[test]
fn census_or_journal_failure_and_post_scan_drift_precede_every_unlink() -> Result<()> {
    for failure in 0..5 {
        let f = Fixture::new(1)?;
        let result = f.cache().prune_checked(
            None,
            |_| {
                ensure!(failure != 0, "simulated journal fault");
                Ok(())
            },
            || Ok(()),
            |m| {
                f.scan(m)?;
                match failure {
                    1 => bail!("busy reader"),
                    2 => fs::hard_link(f.before(), f.root.join("foreign"))?,
                    3 => fs::write(f.before(), b"different")?,
                    4 => write(&f.state.join(INDEX).join("nonmember"), "x")?,
                    _ => {}
                }
                Ok(())
            },
        );
        assert!(result.is_err());
        assert!(f.before().is_file() && f.pair().is_file());
        let index = f.state.join(INDEX);
        assert_eq!(fs::read_dir(&index)?.count(), 2 + usize::from(failure == 4));
        assert_eq!(index.join("nonmember").exists(), failure == 4);
    }
    Ok(())
}
#[test]
fn unknown_layout_and_foreign_links_never_become_scratch() -> Result<()> {
    for failure in 0..10 {
        let f = Fixture::new(1)?;
        match failure {
            0 => fs::hard_link(f.before(), f.root.join("external"))?,
            1 => fs::hard_link(f.before(), f.state.join(RUN).join("41.0"))?,
            2 => write(&f.state.join(INDEX).join("0002"), "unknown")?,
            3 => mode(&f.before(), 0o660)?,
            4 => {
                fs::remove_file(f.state.join(&f.layout.pointer))?;
                symlink(&f.root, f.state.join(&f.layout.pointer))?;
            }
            5 => write(&f.state.join(RUN).join("41.1"), "other run")?,
            6 => fs::remove_file(f.state.join(&f.layout.bank).join("42"))?,
            7 => fs::create_dir(f.state.join("extra"))?,
            8 => {
                let p = f.state.join("epoch-hashes.txt");
                mode(&p, 0o600)?;
                fs::write(&p, "changed")?;
                mode(&p, 0o400)?;
            }
            _ => fs::remove_file(f.pair())?,
        }
        assert!(
            f.cache()
                .prune_checked(None, |_| panic!(), || Ok(()), |_| panic!())
                .is_err()
        );
        assert!(f.before().exists());
    }
    Ok(())
}
#[test]
fn restart_accepts_only_the_exact_suffix_including_last_link_window() -> Result<()> {
    for tamper in 0..4 {
        let f = Fixture::new(3)?;
        let mut checkpoint = None;
        assert!(
            f.cache()
                .prune_checked(
                    None,
                    |record| {
                        checkpoint = Some(record.clone());
                        bail!("simulated exit")
                    },
                    || Ok(()),
                    |_| Ok(())
                )
                .is_err()
        );
        let mut checkpoint = checkpoint.unwrap();
        for item in fs::read_dir(f.state.join(INDEX))? {
            fs::remove_file(item?.path())?;
        }
        fs::remove_file(f.pair())?;
        match tamper {
            1 => {
                fs::rename(f.before(), f.root.join("old"))?;
                write(&f.before(), "account")?;
            }
            2 => {
                checkpoint.suffixes.clear();
            }
            3 => {
                fs::write(f.state.join(&f.layout.bank).join("42"), "changed proof")?;
            }
            _ => {}
        }
        let result =
            f.cache()
                .prune_checked(Some(&checkpoint), |_| Ok(()), || Ok(()), |m| f.scan(m));
        assert_eq!(result.is_ok(), tamper == 0);
        assert_eq!(f.before().exists(), tamper != 0);
    }
    Ok(())
}

#[test]
fn multiple_batches_recheck_fence_and_resume_with_original_price() -> Result<()> {
    let f = Fixture::new(BATCH + 5)?;
    let journal = std::cell::RefCell::new(None);
    let stopped = f.cache().prune_checked(
        None,
        |p| {
            journal.replace(Some(p.clone()));
            Ok(())
        },
        || {
            ensure!(
                !journal
                    .borrow()
                    .as_ref()
                    .is_some_and(|s: &AccountSweep| s.remaining < BATCH),
                "lease expired"
            );
            Ok(())
        },
        |_| Ok(()),
    );
    assert!(stopped.is_err());
    let saved = journal.into_inner().unwrap();
    assert_eq!(saved.remaining, 7);
    assert!(!saved.finished());
    let done = f
        .cache()
        .prune_checked(Some(&saved), |_| Ok(()), || Ok(()), |m| f.scan(m))?;
    assert_eq!(done.allocated, saved.allocated);
    assert_eq!(done.remaining, 0);
    assert!(done.finished());
    Ok(())
}

#[test]
fn final_retirement_rechecks_the_preserved_workspace_and_aliases() -> Result<()> {
    for prune in [false, true] {
        let f = Fixture::new(2)?;
        if prune {
            let done = f
                .cache()
                .prune_checked(None, |_| Ok(()), || Ok(()), |m| f.scan(m))?;
            assert!(done.finished());
        }
        let clear = || {
            f.workspace.clear(
                &f.root,
                || {
                    f.cache().prepare_final_checked(|| Ok(()), |m| f.scan(m))?;
                    let mut ids = BTreeSet::new();
                    owned_ids(
                        &private_root(&f.root)?,
                        unsafe { libc::geteuid() },
                        0,
                        &mut ids,
                    )
                },
                || Ok(()),
            )
        };
        let external = f.root.parent().unwrap().join("foreign");
        fs::hard_link(f.root.join(ARCHIVE), &external)?;
        assert!(clear().is_err());
        assert!(f.root.join(ARCHIVE).is_file());
        assert!(f.state.join(&f.layout.pointer).is_symlink());
        fs::remove_file(external)?;
        clear()?;
        assert!(!f.root.try_exists()?);
        clear()?;
    }
    Ok(())
}

#[test]
fn diagnostic_census_requires_exact_parent_and_both_identities() -> Result<()> {
    let f = Fixture::new(1)?;
    let state = identity(&private_root(&f.state)?)?;
    let request: serde_json::Value = serde_json::from_slice(&f.cache().request(&state)?)?;
    for (key, value) in [
        ("/canonical_root", serde_json::json!(f.root)),
        ("/directory/inode", serde_json::json!(state.inode)),
        (
            "/state/inode",
            serde_json::json!(f.workspace.directory.inode),
        ),
        ("/state/mount", serde_json::json!(0)),
        ("/bootstrap_slot", serde_json::json!(43)),
        ("/archive_name", serde_json::json!("../snapshot")),
    ] {
        let mut bad = request.clone();
        *bad.pointer_mut(key).unwrap() = value;
        let result = parse_request(&serde_json::to_vec(&bad)?)
            .and_then(|r| census_tree(&r, unsafe { libc::geteuid() }));
        assert!(result.is_err(), "{key}");
    }
    Ok(())
}
