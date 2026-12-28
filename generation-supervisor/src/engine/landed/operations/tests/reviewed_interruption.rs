use super::*;

fn fixture() -> Result<(TempDir, Order, interruption::Closed)> {
    let (tmp, mut plan) = replay::tests::fixture();
    plan.epoch = 1000;
    plan.root = tmp.path().join("state/attempts/1000-6");
    plan.storage = Some(replay::StorageDirs {
        snapshot: tmp.path().join("snapshot"),
        cache: tmp.path().join("cache"),
        output: tmp.path().join("output"),
    });
    let order = Order {
        id: interruption::OPERATION.parse()?,
        generation: 24,
        attempt: 6,
        action: Action::Replay,
        plan,
        node: "fixture".into(),
        boot: "test".into(),
        dir: tmp.path().join("state/ops").join(interruption::OPERATION),
        issued: 41,
        cpus: vec![0],
        memory: 1,
        runtime: 1,
        disk_floor: 1,
        budget: 1,
        image: sha("test"),
        system_scope: None,
        host_ram_floor: None,
        trace_sender: None,
    };
    private(&order.dir)?;
    let closed = interruption::Closed {
        drain: sha("independent"),
        artifacts: std::array::from_fn(|_| Uuid::new_v4()),
        observed: 42,
        order_sha256: order.digest()?,
        owner_sha256: sha("owner"),
        progress_sha256: sha("progress"),
        spawn_sha256: sha("spawn"),
    };
    publish(&order.dir.join("order.json"), &serde_json::to_vec(&order)?)?;
    for (name, text) in [
        ("owner.json", "owner"),
        ("progress.json", "progress"),
        ("spawn.json", "spawn"),
        ("run.lock", ""),
    ] {
        publish(&order.dir.join(name), text.as_bytes())?;
    }
    Ok((tmp, order, closed))
}

const RAW: &str = r#"{"error":"lost","observed":42}"#;

#[test]
fn interruption_locks_the_guardian_and_excludes_reader_references() -> Result<()> {
    let (tmp, order, closed) = fixture()?;
    private(&order.plan.root)?;
    let state = tmp.path().join("state");
    let out = tmp.path().join("successor");
    private(&out)?;
    let proof = r2::test_peer_landing(tmp.path(), &out, 1000, b"verified successor")?;
    let check = |p: &Value| check_interrupted_files(&state, &order, RAW, &closed, p);
    let held = check(&proof)?;
    assert!(check(&proof).is_err());
    drop(held);
    for path in [order.dir.join("order.json"), order.plan.root.join("reader")] {
        let mut changed = proof.clone();
        changed["receipt"]["path"] = json!(path);
        assert!(check(&changed).is_err());
    }
    let dump = order.plan.root.join("mismatch-dumps");
    private(&dump)?;
    assert!(check(&proof).is_err() && dump.exists());
    fs::remove_dir(dump)?;
    drop(check(&proof)?);
    Ok(())
}

#[test]
fn only_the_recorded_interruption_files_can_be_archived() -> Result<()> {
    let (_tmp, order, closed) = fixture()?;
    let parent = local::private_root(order.dir.parent().unwrap())?;
    let capture = || {
        Archive::capture(
            &parent,
            &order.dir,
            interruption::OPERATION,
            Target::Interrupted(&order, RAW),
        )
    };
    let a = capture()?;
    a.interruption_files(&order, &closed)?;
    assert!(
        a.verify(&Connection::open_in_memory()?, &order, RAW, true)
            .is_err()
    );
    let raw = serde_json::to_vec(&a)?;
    for name in a.files.keys() {
        let mut altered: Archive = serde_json::from_slice(&raw)?;
        altered.files.get_mut(name).unwrap().push('!');
        assert!(altered.interruption_files(&order, &closed).is_err());
        let file = order.dir.join(name);
        let backup = order.dir.parent().unwrap().join(name);
        fs::rename(&file, &backup)?;
        assert!(capture().is_err());
        fs::rename(backup, file)?;
    }
    for name in [
        "result.json",
        "drain.json",
        "archive-batch.json",
        "diagnostic-drain.json",
        "replay-failure.json",
        "scope-fault",
        "yield",
        "progress.tmp",
        ".new-ff407353-9ef2-4eb0-83cc-0b3201ed694f",
    ] {
        let path = order.dir.join(name);
        publish(&path, b"unexpected")?;
        assert!(capture().is_err() && path.exists(), "{name}");
        fs::remove_file(path)?;
    }
    capture()?.interruption_files(&order, &closed)?;
    Ok(())
}

#[test]
fn resume_requires_the_original_prefix_and_reviewed_files() -> Result<()> {
    let (_tmp, order, closed) = fixture()?;
    let name = interruption::OPERATION;
    let parent = local::private_root(order.dir.parent().unwrap())?;
    let a = Archive::capture(&parent, &order.dir, name, Target::Interrupted(&order, RAW))?;
    let saved = serde_json::to_vec(&a)?;
    let count = Cell::new(0);
    let result = local::remove_manifest(
        &parent,
        name,
        &a.manifest,
        false,
        |_| Ok(()),
        || {
            ensure!(count.replace(1) == 0, "interrupted after first file");
            Ok(())
        },
    );
    assert_eq!(
        result.unwrap_err().to_string(),
        "interrupted after first file"
    );
    let saved: Archive = serde_json::from_slice(&saved)?;
    saved.interruption_files(&order, &closed)?;
    let resume =
        || local::remove_manifest(&parent, name, &saved.manifest, true, |_| Ok(()), || Ok(()));
    let foreign = order.dir.join("result.json");
    publish(&foreign, b"conflicting successful result")?;
    assert!(resume().is_err() && foreign.exists());
    fs::remove_file(foreign)?;
    resume()?;
    assert!(missing(&order.dir));
    Ok(())
}

#[test]
fn conflicting_terminal_or_delivery_for_attempt_six_is_a_veto() -> Result<()> {
    let (_tmp, order, _) = fixture()?;
    let c = Connection::open_in_memory()?;
    c.execute_batch(
        "CREATE TABLE settings(k TEXT PRIMARY KEY,v TEXT);
        CREATE TABLE effects(id TEXT PRIMARY KEY,epoch,generation,started,kind,spec,result);
        CREATE TABLE evidence(epoch,kind,data);",
    )?;
    c.execute(
        "INSERT INTO effects VALUES(?,1000,24,41,'warmup',?,?)",
        params![interruption::OPERATION, serde_json::to_string(&order)?, RAW],
    )?;
    let check = || superseded::interrupted_attempt(&c, &order, RAW);
    check()?;
    assert!(superseded::interrupted_attempt(&c, &order, "{}").is_err());
    c.execute(
        "INSERT INTO effects VALUES('other',1000,25,42,'local_checks','{\"attempt\":7}','{}')",
        [],
    )?;
    check()?;
    c.execute(
        "UPDATE effects SET spec='{\"attempt\":6}' WHERE id='other'",
        [],
    )?;
    assert!(check().is_err());
    c.execute("DELETE FROM effects WHERE id='other'", [])?;
    for (kind, data) in [
        ("archive", json!({"path":order.plan.archive_path()})),
        (
            "archive",
            json!({"receipt":{"path":order.dir.join("archive-batch.json")}}),
        ),
        ("drain", json!({"id":order.id})),
    ] {
        c.execute(
            "INSERT INTO evidence VALUES(1000,?,?)",
            params![kind, data.to_string()],
        )?;
        assert!(check().is_err());
        c.execute("DELETE FROM evidence", [])?;
    }
    check()?;
    put(&c, "cleanup:1000:6", &sha("unexpected"))?;
    assert!(check().is_err());
    Ok(())
}
