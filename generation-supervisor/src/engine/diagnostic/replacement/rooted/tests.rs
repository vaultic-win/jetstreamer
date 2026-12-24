use super::*;
use std::os::unix::fs::PermissionsExt;

fn pin(root: &Path, name: &str, doc: &Value) -> Result<replay::Bound> {
    let path = root.join(name);
    let bytes = serde_json::to_vec(doc)?;
    fs::write(&path, &bytes)?;
    fs::set_permissions(&path, fs::Permissions::from_mode(0o600))?;
    Ok(replay::Bound {
        path,
        sha256: sha(bytes),
    })
}

// Exercise the narrow document comparison independently of enrollment, which
// requires real root-owned binaries and mainnet genesis.
fn reader(
    root: &Path,
    name: &str,
    edit: impl FnOnce(&mut Value, &mut Value),
) -> Result<replay::Bound> {
    let proof = json!({"path":"/evidence","sha256":sha("proof")});
    let mut edge = json!({
        "schema":"horizon-current-reader-epoch-expectation-v2", "epoch":1000,
        "parent_slot":431999999,"parent_blockhash":"1".repeat(32),
        "terminal_slot":432431998,"terminal_blockhash":"1".repeat(32),
        "independent_evidence":[proof],"provenance_sha256":sha(name),
        "successor":{"slot":432432000,"request":proof,"response":proof}
    });
    let mut plan = json!({
        "schema":"horizon-current-reader-plan-v1","reader_commit":"a".repeat(40),
        "qualification":proof,"pipeline":proof,"full_verifier":proof,
        "repository":"/repo","origin_url":"git@origin","scratch_directory":"/scratch",
        "threads":4,"minimum_free_bytes":1,"maximum_archive_bytes":100,
        "epoch_expectations":{"1001":proof}
    });
    edit(&mut plan, &mut edge);
    plan["epoch_expectations"]["1000"] = json!(pin(root, &format!("{name}-edge"), &edge)?);
    pin(root, name, &plan)
}

#[test]
fn only_a_fresh_provenance_pin_can_change() -> Result<()> {
    let root = tempfile::tempdir()?;
    let old = reader(root.path(), "old", |_, _| {})?;
    let next = reader(root.path(), "rooted", |_, _| {})?;
    assert_eq!(reader_change(&old, &next)?, sha("rooted"));
    assert!(reader_change(&old, &old).is_err());
    for bad in [
        Value::Null,
        json!(sha("old")),
        json!("0".repeat(64)),
        json!("a".repeat(63)),
        json!("A".repeat(64)),
    ] {
        let other = reader(root.path(), "bad", |_, e| e["provenance_sha256"] = bad)?;
        assert!(reader_change(&old, &other).is_err());
    }
    for field in [
        "/epoch",
        "/schema",
        "/parent_slot",
        "/parent_blockhash",
        "/terminal_slot",
        "/terminal_blockhash",
        "/independent_evidence/0/path",
        "/successor/slot",
        "/successor/response/sha256",
    ] {
        let other = reader(root.path(), "bad", |_, e| {
            *e.pointer_mut(field).unwrap() = Value::Null;
        })?;
        assert!(reader_change(&old, &other).is_err(), "{field}");
    }
    fs::write(root.path().join("rooted-edge"), b"{}")?;
    assert!(reader_change(&old, &next).is_err());
    Ok(())
}

#[test]
fn reader_identity_and_other_epochs_are_immutable() -> Result<()> {
    let root = tempfile::tempdir()?;
    let old = reader(root.path(), "old", |_, _| {})?;
    for field in [
        "/reader_commit",
        "/qualification/path",
        "/full_verifier/sha256",
        "/pipeline/path",
        "/origin_url",
        "/repository",
        "/scratch_directory",
        "/threads",
        "/minimum_free_bytes",
        "/maximum_archive_bytes",
        "/epoch_expectations/1001/sha256",
    ] {
        let other = reader(root.path(), "bad", |p, _| {
            *p.pointer_mut(field).unwrap() = Value::Null;
        })?;
        assert!(reader_change(&old, &other).is_err(), "{field}");
    }
    let alias = reader(root.path(), "ambiguous", |p, _| {
        p["epoch_expectations"]["01000"] = p["epoch_expectations"]["1001"].clone();
    })?;
    assert!(reader_change(&alias, &reader(root.path(), "next", |_, _| {})?).is_err());
    Ok(())
}

#[test]
fn only_attempt_three_can_use_a_scoped_reader_override() -> Result<()> {
    let old = json!({"path":"/old","sha256":sha("old")});
    let original: Config = serde_json::from_value(json!({
        "destination":{"account":"1".repeat(32),"bucket":r2::BUCKET,"public_origin":r2::PUBLIC_ORIGIN},
        "assigned":[1000],"rules":old,"ownership":old,"uploader":old,
        "replay":{"node":old,"reader":old,"threads":2,"root":"/root","genesis":"/genesis","manifests":{}}
    }))?;
    let mut next = original.clone();
    next.replay.nodes.insert(
        EPOCH,
        replay::Bound {
            path: "/rooted-node".into(),
            sha256: sha("new node"),
        },
    );
    assert!(with_reader(&original, &next, EPOCH, 2).is_err());
    let pin = replay::Bound {
        path: "/rooted-plan".into(),
        sha256: sha("new reader"),
    };
    next.replay.readers.insert(EPOCH, pin.clone());
    assert!(scoped(&original, &next, EPOCH).is_err());
    let verify = |c: &Config| scoped(&with_reader(&original, c, EPOCH, 2)?, c, EPOCH);
    verify(&next)?;
    for (epoch, attempt) in [(999, 2), (1001, 2), (1000, 1), (1000, 3)] {
        assert!(with_reader(&original, &next, epoch, attempt).is_err());
    }
    let mut changed = next.clone();
    changed.replay.reader = Some(pin.clone());
    assert!(verify(&changed).is_err());
    changed = next.clone();
    changed.replay.readers.insert(1001, pin);
    assert!(verify(&changed).is_err());
    changed = next.clone();
    changed.repairs.enabled = true;
    assert!(verify(&changed).is_err());
    Ok(())
}
