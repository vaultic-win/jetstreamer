use super::*;
use std::os::unix::fs::PermissionsExt;

pub(in crate::engine) fn restored(
    rotations: usize,
) -> Result<(TempDir, State, Epoch, Order, replay::FileProof)> {
    campaign_with_reader(rotations, false)
}

pub(in crate::engine) fn campaign_with_reader(
    rotations: usize,
    reader: bool,
) -> Result<(TempDir, State, Epoch, Order, replay::FileProof)> {
    let (tmp, db, mut e, mut p) = campaign()?;
    if reader {
        replay::tests::with_reader(&tmp, &mut p, &bs58::encode([7; 32]).into_string());
    }
    let n = e.epoch;
    e.inventory = "missing".into();
    let (probe, mut result) = intent(&db, &mut e, &p, Action::Probe(login()))?;
    result.result = metadata(&p);
    finished(&db, &mut e, &probe, &result)?;
    let (download, mut result) = intent(&db, &mut e, &p, Action::Download(login(), metadata(&p)))?;
    p.download(&login(), &serde_json::to_vec(&metadata(&p))?)?;
    fs::write(p.staging_path(), b"snapshot bytes")?;
    fs::set_permissions(p.staging_path(), fs::Permissions::from_mode(0o600))?;
    let file = p.install_snapshot()?;
    result.result = json!(file);
    finished(&db, &mut e, &download, &result)?;
    let id = e.artifacts[0];
    let retained =
        get::<Value>(&db.conn, &format!("snapshot:{n}:{}", e.attempt))?.context("no snapshot")?;
    {
        let mut s = store(&db)?;
        let closed = s.close(id)?;
        let restart = evidence(
            &db.conn,
            n,
            "parkable_snapshot",
            &json!({
                "artifact":id, "snapshot":retained, "closed":closed
            }),
        )?;
        for gate in [Gate::Drained, Gate::NoStagedUsers] {
            s.prove(id, gate, retained["drain"].as_str().unwrap())?;
        }
        for gate in [Gate::SafeForScratch, Gate::RestartQualified] {
            s.prove(id, gate, &restart)?;
        }
        s.release(id, &format!("e{n}-a1"))?;
        for _ in 0..rotations {
            s.restore_before_replay(&e, &restart)?;
        }
        s.pin(id, &format!("replay-{n}-1"))?;
    }
    let (old, mut result) = intent(&db, &mut e, &p, Action::Replay)?;
    result.owner.unit = old.unit();
    result.owner.cgroup = format!("/user.slice/{}", result.owner.unit);
    result.exit = Some(1);
    result.safe = false;
    result.error = Some("Warm up failed: Warm up engine returned Some(1), outputs retained".into());
    e.transition(Phase::Generate, "producing")?;
    finished(&db, &mut e, &old, &result)?;
    Ok((tmp, db, e, old, file))
}

#[test]
fn diagnostic_copies_only_the_final_automatic_restore() -> Result<()> {
    for rotations in [1, 2] {
        let (_tmp, db, e, old, file) = restored(rotations)?;
        let s = store(&db)?;
        let rebound = diagnostic::snapshot(&db, &e, &old, &s)?;
        assert_ne!(rebound.identity, file.identity);
        assert_eq!(rebound, old.plan.verify_snapshot()?);
        assert_eq!(file, diagnostic::acquired_snapshot(&db, &e, &old)?);
        assert!(s.checked_repair_return(e.artifacts[0], old.id).is_err());
        let mut copy = old.plan.clone();
        copy.storage = None;
        copy.root = db.dir.join("diagnostic");
        replay::tests::check_diagnostic_copy(&copy, rebound.clone())?;
        assert_eq!(old.plan.verify_snapshot()?, rebound);
    }
    Ok(())
}

#[test]
fn restore_requires_unbroken_controller_and_consumer_history() -> Result<()> {
    let handoff = "missing pre-replay snapshot handoff";
    let parked = "snapshot return differs from the parked acquisition";
    for (sql, expected) in [
        (
            "UPDATE storage_journal SET proof='[]' WHERE event='closed'",
            parked,
        ),
        (
            "UPDATE storage_journal SET proof='[]' WHERE event='all scratch keys confirmed absent'",
            handoff,
        ),
        (
            "UPDATE storage_journal SET proof='[]' WHERE event='released restored snapshot'",
            handoff,
        ),
        (
            "UPDATE storage_journal SET at=at+3600 WHERE event='pin'",
            handoff,
        ),
        (
            "UPDATE effects SET started=started+3600 WHERE kind='warmup'",
            handoff,
        ),
        (
            "UPDATE storage_artifacts SET data=json_set(data,'$.set.receipt','wrong') WHERE json_type(data,'$.set.receipt')='text'",
            "unconfirmed snapshot installation",
        ),
        (
            "UPDATE storage_artifacts SET data=json_set(data,'$.proofs.Drained','wrong') WHERE json_type(data,'$.proofs.Drained')='text'",
            "unrelated pre-replay snapshot",
        ),
        (
            "UPDATE evidence SET data='{}' WHERE kind='parkable_snapshot'",
            "changed snapshot evidence",
        ),
        (
            "UPDATE evidence SET data='{}' WHERE kind='storage-restore-installed'",
            "changed snapshot evidence",
        ),
    ] {
        // A transaction would trip the store fence before reaching these gates.
        let (_tmp, db, e, old, _) = restored(2)?;
        let s = store(&db)?;
        diagnostic::snapshot(&db, &e, &old, &s)?;
        assert!(db.conn.execute(sql, [])? > 0);
        let err = diagnostic::snapshot(&db, &e, &old, &s).unwrap_err();
        assert_eq!(err.to_string(), expected, "{sql}");
    }
    let (_tmp, db, e, old, _) = restored(1)?;
    let s = store(&db)?;
    let id = e.artifacts[0].to_string();
    let stale: String = db.conn.query_row(
        "SELECT data FROM storage_artifacts WHERE id=?",
        [&id],
        |row| row.get(0),
    )?;
    s.pin(e.artifacts[0], "other")?;
    assert!(diagnostic::snapshot(&db, &e, &old, &s).is_err());
    s.release(e.artifacts[0], "other")?;
    assert!(diagnostic::snapshot(&db, &e, &old, &s).is_err());
    // Reverting the row cannot erase the later consumer from the journal.
    for sql in [
        "UPDATE storage_artifacts SET data=?1 WHERE id=?2",
        "UPDATE storage_artifacts SET data=?1,version=json_extract(?1,'$.version') WHERE id=?2",
    ] {
        assert_eq!(db.conn.execute(sql, params![stale, id])?, 1);
        assert_eq!(
            diagnostic::snapshot(&db, &e, &old, &s)
                .unwrap_err()
                .to_string(),
            "missing pre-replay snapshot handoff"
        );
    }
    Ok(())
}

#[test]
fn restore_rejects_wrong_replay_and_same_byte_inode_swap() -> Result<()> {
    let (_tmp, db, e, old, file) = restored(1)?;
    let s = store(&db)?;
    let mut wrong = old.clone();
    wrong.id = Uuid::new_v4();
    assert!(diagnostic::snapshot(&db, &e, &wrong, &s).is_err());
    let mut other = e.clone();
    other.artifacts.swap(1, 2);
    assert!(diagnostic::snapshot(&db, &other, &old, &s).is_err());
    let mut held = e.clone();
    held.held = true;
    assert!(diagnostic::snapshot(&db, &held, &old, &s).is_err());
    diagnostic::snapshot(&db, &e, &old, &s)?;
    let substitute = db.dir.join("other");
    fs::copy(&file.path, &substitute)?;
    fs::rename(substitute, &file.path)?;
    assert_eq!(old.plan.verify_snapshot()?.sha256, file.sha256);
    assert!(diagnostic::snapshot(&db, &e, &old, &s).is_err());
    Ok(())
}
