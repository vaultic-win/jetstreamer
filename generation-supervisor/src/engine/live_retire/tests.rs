use super::*;
use crate::tip::progressive;
use std::{
    cell::Cell,
    os::unix::fs::{PermissionsExt, symlink},
};

fn private_temp() -> Result<tempfile::TempDir> {
    let tmp = tempfile::tempdir()?;
    fs::set_permissions(tmp.path(), fs::Permissions::from_mode(0o700))?;
    Ok(tmp)
}

fn create(path: &Path, data: &[u8]) -> Result<Member> {
    fs::write(path, data)?;
    fs::set_permissions(path, fs::Permissions::from_mode(0o400))?;
    Member::new(
        path.to_owned(),
        sha(data),
        (&path.symlink_metadata()?).into(),
    )
}

#[test]
fn single_file_census_and_last_fence_protect_other_epochs() -> Result<()> {
    let root = private_temp()?;
    let held = create(&root.path().join("epoch-1001.jet"), b"recorded")?;
    let neighbor = create(&root.path().join("epoch-1002.jet"), b"new")?;
    held.verify()?;
    assert!(
        held.remove(&|_, _| bail!("census unavailable"), &|| panic!())
            .is_err()
    );
    assert!(held.remove(&|_, _| Ok(()), &|| bail!("paused")).is_err());
    held.verify()?;
    let outside = root.path().join("unrelated");
    assert!(
        held.remove(
            &|path, _| {
                fs::rename(path, &outside)?;
                create(path, b"recorded")?;
                Ok(())
            },
            &|| Ok(())
        )
        .is_err()
    );
    assert_eq!(fs::read(&outside)?, b"recorded");
    assert_eq!(fs::read(&held.path)?, b"recorded");
    assert!(held.verify().is_err());
    fs::remove_file(&held.path)?;
    symlink(&outside, &held.path)?;
    assert!(held.remove(&|_, _| panic!(), &|| panic!()).is_err());
    assert_eq!(fs::read(&outside)?, b"recorded");
    neighbor.verify()
}

#[test]
fn restart_is_limited_to_the_journaled_prefix() -> Result<()> {
    let root = private_temp()?;
    let members = (1..=5)
        .map(|i| {
            create(
                &root.path().join(format!("epoch-{}.jet", 1000 + i)),
                &[i as u8],
            )
        })
        .collect::<Result<Vec<_>>>()?;
    assert_eq!(remaining(&members, 0)?, 0);
    assert!(remaining(&members, 2).is_err());
    for i in 0..members.len() {
        let files: Vec<Member> = serde_json::from_slice(&serde_json::to_vec(&members)?)?;
        assert_eq!(remaining(&files, i + 1)?, i);
        files[i].remove(&|_, _| Ok(()), &|| Ok(()))?;
        assert!(remaining(&files, i).is_err());
        assert_eq!(remaining(&files, i + 1)?, i + 1);
    }
    create(&members[0].path, b"restored")?;
    assert!(remaining(&members, 5).is_err());
    Ok(())
}

#[test]
fn marker_is_immutable_or_refuses_even_for_a_correct_hash() -> Result<()> {
    let root = private_temp()?;
    let path = root.path().join("live-1001.retired.json");
    let raw = br#"{"schema":"jetstreamer-live-retired-v1","epoch":1001}"#;
    assert!(files::marker(&path, raw, false).is_err());
    files::marker(&path, raw, true)?;
    files::marker(&path, raw, false)?;
    assert_eq!(path.metadata()?.mode() & 0o777, 0o400);
    assert!(files::marker(&path, b"foreign", true).is_err());
    fs::set_permissions(&path, fs::Permissions::from_mode(0o600))?;
    assert!(files::marker(&path, raw, false).is_err());
    assert_eq!(fs::read(&path)?, raw);
    Ok(())
}

#[test]
fn scope_is_exact_including_orphaned_partial_and_remote_progress() -> Result<()> {
    let tmp = private_temp()?;
    let path = tmp.path().join("epoch-1001.jet");
    let (jet, _) = progressive::tests::fixture();
    let original = create(&path, &jet)?;
    let epoch = 1001;
    let archive = replay::Archive {
        epoch,
        path: path.clone(),
        bytes: jet.len() as u64,
        sha256: sha(&jet),
        identity: original.stamp.clone(),
        transaction_id: sha("tx"),
        receipt: replay::Bound {
            path: tmp.path().join("live-1001.json"),
            sha256: sha("tx"),
        },
        terminal_slot: 1002 * 432_000 - 1,
        terminal_blockhash: "hash".into(),
        manifest_fingerprint: sha("manifest"),
    };
    let root = tmp.path().join("early");
    let c = Connection::open_in_memory()?;
    c.execute_batch("CREATE TABLE settings (k TEXT PRIMARY KEY,v TEXT NOT NULL)")?;
    assert!(Spool::bind(&c, Some(&root), &archive, false).is_err());
    let first = progressive::publish(&root, &path, epoch, 1001 * 432_000 + 54_000 - 1)?.unwrap();
    put(&c, "early:1001", &first)?;
    assert!(Spool::bind(&c, Some(&root), &archive, false).is_err());
    let full = progressive::publish(&root, &path, epoch, archive.terminal_slot)?.unwrap();
    put(&c, "early:1001", &full)?;
    assert!(Spool::bind(&c, Some(&root), &archive, true).is_err());
    let spool = Spool::bind(&c, Some(&root), &archive, false)?.unwrap();
    let checkpoint = root.join(&full.manifest_key).with_file_name(".checkpoint");
    let pending = checkpoint.with_file_name(".next");
    fs::rename(&checkpoint, &pending)?;
    assert!(spool.snap().is_err());
    assert!(pending.exists() && !checkpoint.exists());
    fs::rename(&pending, &checkpoint)?;
    let mut foreign = archive.clone();
    foreign.identity.inode += 1;
    assert!(
        Spool::bind(&c, Some(&root), &foreign, false)?
            .unwrap()
            .snap()
            .is_err()
    );
    let outside = create(&root.join("keep"), b"other evidence")?;
    let within = root.join(&full.manifest_key).with_file_name("extra");
    create(&within, b"unknown")?;
    assert!(spool.snap().is_err());
    assert!(within.exists());
    fs::remove_file(&within)?;
    let manifest = spool.snap()?;
    assert!(
        spool
            .remove(
                &manifest,
                false,
                &|| bail!("remote changed"),
                &|| panic!(),
                |_, _, _| panic!()
            )
            .is_err()
    );
    assert!(
        spool
            .remove(&manifest, false, &|| Ok(()), &|| panic!(), |_, _, _| bail!(
                "busy"
            ))
            .is_err()
    );
    let count = Cell::new(0);
    let stop = || {
        count.set(count.get() + 1);
        ensure!(count.get() < 4, "crash");
        Ok(())
    };
    assert!(
        spool
            .remove(&manifest, false, &|| Ok(()), &stop, |_, _, _| Ok(()))
            .is_err()
    );
    assert_eq!(count.get(), 4);
    spool.remove(&manifest, true, &|| Ok(()), &|| Ok(()), |_, _, _| Ok(()))?;
    spool.gone()?;
    assert!(spool.snap().is_err());
    spool.gone()?;
    outside.verify()?;
    original.verify()
}
