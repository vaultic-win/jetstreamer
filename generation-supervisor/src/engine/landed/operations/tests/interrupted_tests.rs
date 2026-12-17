use super::*;
use std::os::unix::fs::PermissionsExt;

fn temporary(path: &Path, bytes: &[u8], mode: u32) -> Result<()> {
    publish(path, bytes)?;
    fs::set_permissions(path, fs::Permissions::from_mode(mode))?;
    Ok(())
}

fn status_proof(db: &State, id: Uuid) -> Result<()> {
    let journals =
        json!({"journals": {id.to_string(): {"manifest":[], "documents":{}}}, "predecessors":[]});
    let hash = evidence(&db.conn, N, "status_journal_archive", &journals)?;
    evidence(&db.conn, N, "status_journals_removed", &hash)?;
    Ok(())
}

#[test]
fn interrupted_writes_match_only_committed_bytes_and_resume_after_restart() -> Result<()> {
    let (_tmp, db, o, proof) = delivered(false)?;
    r2::save_delivery_evidence(&db.conn, &proof, N)?;
    let id: Uuid = "ff407353-9ef2-4eb0-83cc-0b3201ed694f".parse()?;
    status_proof(&db, id)?;
    let drain = fs::read(o.dir.join("drain.json"))?;
    let pending = |prefix: &str| o.dir.join(format!("{prefix}{}", Uuid::new_v4()));
    let mut temps = vec![];
    for (prefix, bytes, mode) in [
        ("delivery/.pending-", &id.as_bytes()[..], 0o400),
        ("delivery/.pending-", &id.as_bytes()[..5], 0o600),
        ("delivery/.pending-", &[][..], 0o600),
        (".new-", &drain[..], 0o600),
        (".new-", &drain[..13], 0o600),
    ] {
        let path = pending(prefix);
        temporary(&path, bytes, mode)?;
        temps.push((path, sha(bytes)));
    }
    let held = lock(&o.dir.join("run.lock"))?;
    assert_eq!(
        sweep(&db).unwrap_err().to_string(),
        "guardian still owns operation"
    );
    drop(held);
    let key = format!("operation_retired:{}", o.id);
    let hash: String = get(&db.conn, &format!("removing:{key}"))?.unwrap();
    let body: String = db.conn.query_row(
        "SELECT data FROM evidence WHERE epoch=? AND kind='operation_archive' AND sha=?",
        params![N, hash],
        |r| r.get(0),
    )?;
    let saved: Archive = serde_json::from_str(&body)?;
    for (path, digest) in temps {
        let name = path.strip_prefix(&o.dir)?.to_str().unwrap();
        assert!(path.is_file() && !saved.files.contains_key(name));
        assert!(
            saved
                .manifest
                .0
                .iter()
                .any(|f| f.path == name && f.hash == digest)
        );
    }
    let dir = db.dir.clone();
    drop(db);
    let db = State::open(&dir, None, true)?;
    sweep(&db)?;
    sweep(&db)?;
    assert!(missing(&o.dir));
    assert_eq!(get::<String>(&db.conn, &key)?, Some(hash));
    r2::checked_saved(&db.conn, &proof, N, None)?;
    Ok(())
}

#[test]
fn temporary_names_never_authorize_foreign_or_live_bytes() -> Result<()> {
    let (_tmp, db, o, proof) = delivered(false)?;
    r2::save_delivery_evidence(&db.conn, &proof, N)?;
    let id = Uuid::new_v4();
    let name = format!(".pending-{}", Uuid::new_v4());
    let path = o.dir.join("delivery").join(&name);
    temporary(&path, id.as_bytes(), 0o400)?;
    assert!(sweep(&db).is_err() && path.exists());
    fs::remove_file(&path)?;
    status_proof(&db, id)?;
    let body = id.as_bytes();
    for (name, bytes, mode) in [
        (
            format!("delivery/{name}"),
            &Uuid::new_v4().as_bytes()[..],
            0o400,
        ),
        (format!("delivery/{name}"), &body[..], 0o644),
        (format!("delivery/{name}"), &body[..4], 0o400),
        (format!("delivery/{name}"), &[0; 17][..], 0o600),
        (format!("delivery/{name}.json"), &body[..], 0o400),
        ("delivery/.pending-nonsense".into(), &body[..], 0o600),
        (
            format!("delivery/.pending-{}", Uuid::nil()),
            &body[..],
            0o600,
        ),
        (
            format!("delivery/.pending-{}", Uuid::new_v4().simple()),
            &body[..],
            0o600,
        ),
        ("delivery/status-pending".into(), &body[..], 0o400),
        (format!("receipts/{name}"), &body[..], 0o400),
        (name, &body[..], 0o400),
        (format!(".new-{}", Uuid::new_v4()), b"foreign", 0o600),
    ] {
        let file = o.dir.join(name);
        temporary(&file, bytes, mode)?;
        assert!(sweep(&db).is_err() && file.exists(), "{file:?}");
        fs::remove_file(file)?;
    }
    assert!(get::<String>(&db.conn, &format!("removing:operation_retired:{}", o.id))?.is_none());
    sweep(&db)?;
    Ok(())
}

#[test]
fn stale_barrier_needs_status_retirement_and_unchanged_inode_on_resume() -> Result<()> {
    let (_tmp, db, o, proof) = delivered(false)?;
    r2::save_delivery_evidence(&db.conn, &proof, N)?;
    let id = Uuid::new_v4();
    let path = o.dir.join(format!("delivery/.pending-{}", Uuid::new_v4()));
    temporary(&path, id.as_bytes(), 0o600)?;
    let index =
        json!({"journals": {id.to_string(): {"manifest":[], "documents":{}}}, "predecessors":[]});
    let hash = evidence(&db.conn, N, "status_journal_archive", &index)?;
    assert_eq!(
        sweep(&db).unwrap_err().to_string(),
        "unconfirmed status archive"
    );
    evidence(&db.conn, N, "status_journals_removed", &hash)?;
    let lock = lock(&o.dir.join("delivery/status-commit.lock"))?;
    assert_eq!(
        sweep(&db).unwrap_err().to_string(),
        "guardian still owns operation"
    );
    drop(lock);
    fs::rename(&path, db.dir.join("original"))?;
    temporary(&path, id.as_bytes(), 0o600)?;
    assert_eq!(
        sweep(&db).unwrap_err().to_string(),
        "tree changed before retirement"
    );
    assert!(path.exists());
    Ok(())
}
