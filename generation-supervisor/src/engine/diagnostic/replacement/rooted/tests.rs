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

#[test]
fn fourth_attempt_requires_the_single_rooted_predecessor() -> Result<()> {
    let old = json!({"path":"/old","sha256":sha("old")});
    let mut a3: Config = serde_json::from_value(json!({
        "destination":{"account":"1".repeat(32),"bucket":r2::BUCKET,"public_origin":r2::PUBLIC_ORIGIN},
        "assigned":[1000],"rules":old,"ownership":old,"uploader":old,
        "replay":{"node":old,"reader":old,"threads":2,"root":"/root","genesis":"/genesis",
            "nodes":{"1000":{"path":"/a3","sha256":"3cb082d777e5f9601df51aa4c21559defd3ae70b61f766ffec0925a88b5bda85"}},
            "readers":{"1000":old},"manifests":{}}
    }))?;
    let mut next = a3.clone();
    let pin = replay::Bound {
        path: "/new-plan".into(),
        sha256: sha("sbpf"),
    };
    next.replay.readers.insert(EPOCH, pin.clone());
    let verify =
        |from: &Config, to: &Config| scoped(&Upgrade::Sbpf.reader(from, to, EPOCH, 3)?, to, EPOCH);
    next.replay.nodes.insert(
        EPOCH,
        replay::Bound {
            path: "/new-node".into(),
            sha256: sha("new node"),
        },
    );
    verify(&a3, &next)?;
    for (epoch, attempt) in [(999, 3), (1001, 3), (1000, 2), (1000, 4)] {
        assert!(Upgrade::Sbpf.reader(&a3, &next, epoch, attempt).is_err());
    }
    let mut foreign = next.clone();
    foreign.replay.readers.insert(1001, pin.clone());
    assert!(verify(&a3, &foreign).is_err());
    foreign = next.clone();
    foreign.replay.reader = Some(pin.clone());
    assert!(verify(&a3, &foreign).is_err());
    foreign = next.clone();
    foreign.replay.readers.clear();
    assert!(verify(&a3, &foreign).is_err());
    a3.assigned.insert(1001);
    assert!(verify(&a3, &next).is_err());
    a3.assigned.remove(&1001);
    a3.repairs.enabled = true;
    assert!(verify(&a3, &next).is_err());
    a3.repairs.enabled = false;
    a3.replay.readers.clear();
    assert!(verify(&a3, &next).is_err());
    a3.replay.readers.insert(EPOCH, pin.clone());
    a3.replay.nodes.insert(EPOCH, pin);
    assert!(verify(&a3, &next).is_err());
    Ok(())
}

#[test]
fn vote_scope_requires_only_the_approved_a4_predecessor() -> Result<()> {
    let old = json!({"path":"/old","sha256":sha("old")});
    let a4: Config = serde_json::from_value(json!({
        "destination":{"account":"1".repeat(32),"bucket":r2::BUCKET,"public_origin":r2::PUBLIC_ORIGIN},
        "assigned":[1000],"rules":old,"ownership":old,"uploader":old,
        "replay":{"node":old,"reader":old,"threads":2,"root":"/root","genesis":"/genesis",
            "nodes":{"1000":{"path":"/a4","sha256":ROOTED_SBPF}},
            "readers":{"1000":old},"manifests":{}}
    }))?;
    let mut next = a4.clone();
    for (map, key) in [
        (&mut next.replay.nodes, "vote-node"),
        (&mut next.replay.readers, "vote-plan"),
    ] {
        map.insert(
            EPOCH,
            replay::Bound {
                path: format!("/{key}").into(),
                sha256: sha(key),
            },
        );
    }
    let verify =
        |from: &Config, to: &Config| scoped(&Upgrade::Vote.reader(from, to, EPOCH, 4)?, to, EPOCH);
    verify(&a4, &next)?;
    for (epoch, attempt) in [(999, 4), (1001, 4), (1000, 3), (1000, 5)] {
        assert!(Upgrade::Vote.reader(&a4, &next, epoch, attempt).is_err());
    }
    assert!(Upgrade::Sbpf.reader(&a4, &next, EPOCH, 4).is_err());
    for prior in [INITIAL, ROOTED, ROOTED_SBPF, &a4.replay.node.sha256] {
        let mut bad = next.clone();
        bad.replay.nodes.get_mut(&EPOCH).unwrap().sha256 = prior.into();
        assert!(verify(&a4, &bad).is_err());
    }
    for change in [
        |c: &mut Config| c.repairs.enabled = true,
        |c: &mut Config| {
            c.assigned.insert(1001);
        },
        |c: &mut Config| {
            c.replay.readers.clear();
        },
        |c: &mut Config| {
            c.replay.nodes.clear();
        },
    ] {
        let mut bad = a4.clone();
        change(&mut bad);
        assert!(verify(&bad, &next).is_err());
        let mut bad = next.clone();
        change(&mut bad);
        assert!(verify(&a4, &bad).is_err());
    }
    Ok(())
}

#[test]
fn proof_correction_requires_the_retained_vote_runtime() -> Result<()> {
    let base = json!({"path":"/old","sha256":sha("old")});
    let old: Config = serde_json::from_value(json!({
        "destination":{"account":"1".repeat(32),"bucket":r2::BUCKET,"public_origin":r2::PUBLIC_ORIGIN},
        "assigned":[1000],"rules":base,"ownership":base,"uploader":base,
        "replay":{"node":base,"reader":base,"threads":2,"root":"/root","genesis":"/genesis",
            "nodes":{"1000":{"path":"/a5","sha256":VOTE_NODE}},
            "readers":{"1000":base},"manifests":{}}
    }))?;
    let mut next = old.clone();
    for (map, key) in [
        (&mut next.replay.nodes, "proof-runtime"),
        (&mut next.replay.readers, "proof-reader"),
    ] {
        map.insert(
            EPOCH,
            replay::Bound {
                path: format!("/{key}").into(),
                sha256: sha(key),
            },
        );
    }
    let check =
        |from: &Config, to: &Config| scoped(&Upgrade::Proof.reader(from, to, EPOCH, 5)?, to, EPOCH);
    check(&old, &next)?;
    for (epoch, attempt) in [(999, 5), (1001, 5), (1000, 4), (1000, 6)] {
        assert!(Upgrade::Proof.reader(&old, &next, epoch, attempt).is_err());
    }
    for hash in [
        INITIAL,
        ROOTED,
        ROOTED_SBPF,
        VOTE_NODE,
        &old.replay.node.sha256,
    ] {
        let mut changed = next.clone();
        changed.replay.nodes.get_mut(&EPOCH).unwrap().sha256 = hash.into();
        assert!(check(&old, &changed).is_err());
        assert!(check(&changed, &next).is_err());
    }
    assert!(Upgrade::Vote.reader(&old, &next, EPOCH, 4).is_err());
    Ok(())
}

#[test]
fn interrupted_replay_requires_the_exact_proof_runtime_and_memory_change() -> Result<()> {
    let base = json!({"path":"/old","sha256":sha("old")});
    let old: Config = serde_json::from_value(json!({
        "destination":{"account":"1".repeat(32),"bucket":r2::BUCKET,"public_origin":r2::PUBLIC_ORIGIN},
        "assigned":[1000],"rules":base,"ownership":base,"uploader":base,
        "replay":{"node":base,"reader":base,"threads":2,"root":"/root","genesis":"/genesis",
            "nodes":{"1000":{"path":"/a6","sha256":crate::engine::interruption::NODE}},
            "readers":{"1000":base},"manifests":{}}
    }))?;
    let mut next = old.clone();
    for (map, key) in [
        (&mut next.replay.nodes, "proof-runtime"),
        (&mut next.replay.readers, "proof-reader"),
    ] {
        map.insert(
            EPOCH,
            replay::Bound {
                path: format!("/{key}").into(),
                sha256: sha(key),
            },
        );
    }
    let check = |from: &Config, to: &Config| {
        scoped(&Upgrade::Interrupted.reader(from, to, EPOCH, 6)?, to, EPOCH)
    };
    assert!(check(&old, &next).is_err());
    next.limits.ram_per_lane = crate::engine::interruption::NEXT_RAM;
    check(&old, &next)?;
    for edit in [
        |c: &mut Config| c.limits.ram_per_lane += 1,
        |c: &mut Config| c.limits.cpu_per_lane += 1,
        |c: &mut Config| c.limits.floor -= 1,
        |c: &mut Config| c.limits.ram_floor += 1,
        |c: &mut Config| c.repairs.enabled = true,
    ] {
        let mut changed = next.clone();
        edit(&mut changed);
        assert!(check(&old, &changed).is_err());
    }
    for (epoch, attempt) in [(999, 6), (1001, 6), (1000, 5), (1000, 7)] {
        assert!(
            Upgrade::Interrupted
                .reader(&old, &next, epoch, attempt)
                .is_err()
        );
    }
    for hash in [
        INITIAL,
        ROOTED,
        ROOTED_SBPF,
        VOTE_NODE,
        &old.replay.node.sha256,
    ] {
        let mut changed = next.clone();
        changed.replay.nodes.get_mut(&EPOCH).unwrap().sha256 = hash.into();
        assert!(check(&old, &changed).is_err());
        assert!(check(&changed, &next).is_err());
    }
    assert!(Upgrade::Vote.reader(&old, &next, EPOCH, 4).is_err());
    Ok(())
}
