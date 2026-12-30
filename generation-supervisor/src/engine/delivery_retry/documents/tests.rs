use super::*;
use crate::{
    r2, replay,
    state::{Campaign, Owner, evidence, private, publish},
};
use std::{
    fs,
    os::unix::fs::{PermissionsExt, symlink},
};
use tempfile::TempDir;
use uuid::Uuid;

const FILES: [&str; 10] = [
    "order.json",
    "spawn.json",
    "owner.json",
    "run.lock",
    "progress.json",
    "result.json",
    "drain.json",
    PLAN,
    START,
    "delivery/status-commit.lock",
];

fn mode(path: &Path, bits: u32) -> Result<()> {
    Ok(fs::set_permissions(path, fs::Permissions::from_mode(bits))?)
}

pub(in crate::engine::delivery_retry) fn fixture() -> Result<(TempDir, State, Order, String)> {
    let (tmp, mut replay) = replay::tests::fixture();
    let epoch = replay.epoch;
    let config = Campaign::new("fixture".into(), epoch, epoch, tmp.path().join("data"))?;
    let db = State::open(&tmp.path().join("state"), Some(config), true)?;
    let id = Uuid::new_v4();
    let dir = db.dir.join("ops").join(id.to_string());
    let journal = dir.join("delivery");
    let receipts = dir.join("receipts");
    private(&journal)?;
    private(&receipts)?;
    let reader = r2::Bound {
        path: tmp.path().join("reader.json"),
        sha256: sha("fixture"),
    };
    publish(&reader.path, b"fixture")?;
    replay.reader = Some(replay::Bound {
        path: reader.path.clone(),
        sha256: reader.sha256.clone(),
    });
    let publisher = r2::Bound {
        path: tmp.path().join("publisher"),
        sha256: sha("publisher"),
    };
    let plan = r2::SupervisorPlan {
        epoch,
        attempt_id: format!("{epoch}-2"),
        operation_id: id.to_string(),
        generation: db.generation as u64,
        destination: r2::Destination {
            account: "1".repeat(32),
            bucket: r2::BUCKET.into(),
            public_origin: r2::PUBLIC_ORIGIN.into(),
        },
        delivery: r2::Delivery {
            epoch,
            directory: replay.output_dir(),
            receipt_directory: receipts,
            reader_plan: reader,
            part_size_mib: 64,
            concurrency: 8,
        },
        archive_sha256: sha("archive"),
        archive_length: 1024,
        staged_etag: None,
        replace_archive: None,
        uploader_sha256: publisher.sha256.clone(),
    };
    let args = plan.prepare(&journal)?;
    let progress = Progress {
        phase: Phase::LocalChecks,
        child: 45,
        child_ticks: 456,
        exe: publisher.path.clone(),
        sample: Sample {
            at: 116,
            ram: Some(512),
            resident: 1024,
            peak: 1024,
            ..Sample::default()
        },
    };
    let mut started = json!({"event":"started","plan_sha256":args.last().unwrap(),
        "at_unix_millis":106090,"detail":{"pid":progress.child}});
    started.sort_all_objects();
    publish(&dir.join(START), &serde_json::to_vec(&started)?)?;
    mode(&dir.join(START), 0o400)?;
    let order = Order {
        id,
        generation: db.generation,
        attempt: 2,
        plan: replay,
        action: Action::Deliver {
            publisher,
            plan: Box::new(plan),
            verify: false,
        },
        node: db.config.node.clone(),
        boot: "boot".into(),
        dir,
        issued: 100,
        cpus: vec![0, 2],
        memory: 2048,
        runtime: 600,
        disk_floor: 1,
        budget: 2048,
        image: sha("guardian"),
        system_scope: Some(Default::default()),
        host_ram_floor: Some(1024),
        trace_sender: None,
    };
    let owner = Owner {
        host: order.node.clone(),
        unit: order.unit(),
        boot: order.boot.clone(),
        iid: id.simple().to_string(),
        pid: 42,
        ticks: 450,
        cgroup: format!("/system.slice/{}", order.unit()),
        exe: "/fixture/guardian".into(),
        ram: order.memory,
        cpus: "0,2".into(),
        phase: "Local checks".into(),
        observed: 104,
        matched: true,
        remote: false,
    };
    let result = ResultFile {
        id,
        owner,
        spec_sha256: order.digest()?,
        exit: Some(1),
        safe: false,
        result: Value::Null,
        replay_failure: None,
        bootstrap_parts: None,
        error: Some(
            "Local checks failed: Local checks engine returned Some(1), outputs retained".into(),
        ),
        observed: 116,
    };
    let raw = serde_json::to_string(&result)?;
    let spawn = json!({"pid":40,"ticks":440,"boot":order.boot});
    let drain = json!({"id":order.id,"epoch":epoch,"owner":result.owner,"exit":result.exit,
        "physically_drained":true,"result_sha256":sha(&raw)});
    evidence(&db.conn, epoch, "drain", &drain)?;
    for (name, body) in [
        ("order.json", serde_json::to_vec(&order)?),
        ("spawn.json", serde_json::to_vec(&spawn)?),
        ("owner.json", serde_json::to_vec(&result.owner)?),
        ("run.lock", vec![]),
        ("progress.json", serde_json::to_vec(&progress)?),
        ("result.json", raw.as_bytes().to_vec()),
        ("drain.json", serde_json::to_vec(&drain)?),
        ("delivery/status-commit.lock", vec![]),
    ] {
        publish(&order.dir.join(name), &body)?;
    }
    Ok((tmp, db, order, raw))
}

#[test]
fn only_the_ten_sealed_documents_are_hashed() -> Result<()> {
    let (_tmp, db, order, raw) = fixture()?;
    let hashes = collect(&db, &order, &raw)?;
    assert_eq!(hashes.len(), FILES.len());
    for name in FILES {
        assert_eq!(hashes[name], sha(fs::read(order.dir.join(name))?));
    }
    assert_eq!(hashes, collect(&db, &order, &raw)?);
    db.conn
        .execute("DELETE FROM evidence WHERE kind='drain'", [])?;
    assert!(collect(&db, &order, &raw).is_err());
    Ok(())
}

#[test]
fn missing_or_mutated_documents_and_changed_modes_fail() -> Result<()> {
    let (_tmp, db, order, raw) = fixture()?;
    for name in FILES {
        let path = order.dir.join(name);
        let old = fs::read(&path)?;
        let original = fs::metadata(&path)?.permissions();
        fs::remove_file(&path)?;
        assert!(collect(&db, &order, &raw).is_err(), "{name}");
        publish(&path, &old)?;
        mode(&path, 0o640)?;
        assert!(collect(&db, &order, &raw).is_err(), "{name}");
        mode(&path, 0o600)?;
        fs::write(&path, [old.as_slice(), b" "].concat())?;
        fs::set_permissions(&path, original.clone())?;
        assert!(collect(&db, &order, &raw).is_err(), "{name}");
        mode(&path, 0o600)?;
        fs::write(&path, old)?;
        fs::set_permissions(&path, original)?;
    }
    for path in [
        order.dir.clone(),
        order.dir.join("delivery"),
        order.dir.join("receipts"),
    ] {
        mode(&path, 0o750)?;
        assert!(collect(&db, &order, &raw).is_err());
        mode(&path, 0o700)?;
    }
    collect(&db, &order, &raw)?;
    Ok(())
}

#[test]
fn extra_journals_receipts_or_links_veto_the_retry() -> Result<()> {
    let (tmp, db, order, raw) = fixture()?;
    for name in [
        "yield",
        "delivery/local-accepted.json",
        "delivery/create-intent.json",
        "delivery/upload-id.json",
        "delivery/part-1.json",
        "receipts/epoch-253.r2.json",
    ] {
        let path = order.dir.join(name);
        publish(&path, b"")?;
        assert!(collect(&db, &order, &raw).is_err(), "{name}");
        fs::remove_file(path)?;
    }
    let outside = tmp.path().join("linked");
    let path = order.dir.join("progress.json");
    fs::hard_link(&path, &outside)?;
    assert!(collect(&db, &order, &raw).is_err());
    fs::remove_file(&path)?;
    symlink(&outside, &path)?;
    assert!(collect(&db, &order, &raw).is_err());
    fs::remove_file(&path)?;
    fs::rename(&outside, &path)?;
    fs::rename(order.dir.join("receipts"), &outside)?;
    symlink(&outside, order.dir.join("receipts"))?;
    assert!(collect(&db, &order, &raw).is_err());
    Ok(())
}

#[test]
fn reject_other_terminals_even_when_their_json_is_canonical() -> Result<()> {
    let (_tmp, _db, order, raw) = fixture()?;
    check_failure(&order, &raw)?;
    for (key, value) in [
        ("/id", json!(Uuid::new_v4())),
        ("/spec_sha256", json!(sha("other"))),
        ("/exit", json!(0)),
        ("/safe", json!(true)),
        ("/error", json!("another error")),
        ("/observed", json!(103)),
        ("/result", json!({})),
        ("/owner/remote", json!(true)),
        ("/owner/matched", json!(false)),
        ("/owner/observed", json!(99)),
        ("/owner/cpus", json!("2,0")),
        ("/owner/ram", json!(1)),
        ("/owner/iid", json!("0".repeat(32))),
        ("/owner/unit", json!("other.scope")),
        ("/owner/cgroup", json!("/system.slice/other.scope")),
        ("/owner/phase", json!("Upload")),
        ("/owner/host", json!("other")),
    ] {
        let mut altered: Value = serde_json::from_str(&raw)?;
        *altered.pointer_mut(key).unwrap() = value;
        let typed: ResultFile = serde_json::from_value(altered)?;
        assert!(
            check_failure(&order, &serde_json::to_string(&typed)?).is_err(),
            "{key}"
        );
    }
    let mut typed: ResultFile = serde_json::from_str(&raw)?;
    typed.replay_failure = Some(json!({}));
    assert!(check_failure(&order, &serde_json::to_string(&typed)?).is_err());
    typed.replay_failure = None;
    typed.bootstrap_parts = Some(vec![]);
    assert!(check_failure(&order, &serde_json::to_string(&typed)?).is_err());
    Ok(())
}

#[test]
fn check_launcher_uploader_progress_and_journal_order() -> Result<()> {
    let (_tmp, db, order, raw) = fixture()?;
    for (name, key, value) in [
        ("spawn.json", "/pid", json!(42)),
        ("spawn.json", "/ticks", json!(451)),
        ("spawn.json", "/boot", json!("wrong")),
        ("progress.json", "/phase", json!("upload")),
        ("progress.json", "/child", json!(40)),
        ("progress.json", "/child_ticks", json!(1)),
        ("progress.json", "/exe", json!("/other")),
        ("progress.json", "/sample/bytes", json!(1)),
        ("progress.json", "/sample/at", json!(117)),
        ("progress.json", "/sample/peak", json!(100)),
        (START, "/detail/pid", json!(41)),
        (START, "/at_unix_millis", json!(103999)),
        (START, "/at_unix_millis", json!(117000)),
        (START, "/event", json!("accepted")),
        (START, "/plan_sha256", json!(sha("wrong plan"))),
    ] {
        let path = order.dir.join(name);
        let old = fs::read(&path)?;
        let mut changed: Value = serde_json::from_slice(&old)?;
        *changed.pointer_mut(key).unwrap() = value;
        let bytes = if name == "progress.json" {
            serde_json::to_vec(&serde_json::from_value::<Progress>(changed)?)?
        } else {
            serde_json::to_vec(&changed)?
        };
        let original = fs::metadata(&path)?.permissions();
        mode(&path, 0o600)?;
        fs::write(&path, bytes)?;
        fs::set_permissions(&path, original.clone())?;
        assert!(collect(&db, &order, &raw).is_err(), "{name}: {key}");
        mode(&path, 0o600)?;
        fs::write(&path, old)?;
        fs::set_permissions(&path, original)?;
    }
    collect(&db, &order, &raw)?;
    Ok(())
}

#[test]
fn authenticated_order_still_needs_an_original_sync_for_this_attempt() -> Result<()> {
    let (_tmp, db, order, raw) = fixture()?;
    for key in [
        "verify",
        "staged",
        "generation",
        "operation",
        "attempt",
        "publisher",
        "concurrency",
        "reader",
        "output",
        "receipts",
        "action",
    ] {
        let mut changed = order.clone();
        let Action::Deliver { plan, verify, .. } = &mut changed.action else {
            unreachable!()
        };
        match key {
            "verify" => *verify = true,
            "staged" => plan.staged_etag = Some("existing".into()),
            "generation" => plan.generation += 1,
            "operation" => plan.operation_id = Uuid::new_v4().to_string(),
            "attempt" => plan.attempt_id = format!("{}-1", plan.epoch),
            "publisher" => plan.uploader_sha256 = sha("other"),
            "concurrency" => plan.delivery.concurrency = 4,
            "reader" => plan.delivery.reader_plan.sha256 = sha("other"),
            "output" => plan.delivery.directory.push("other"),
            "receipts" => plan.delivery.receipt_directory.push("other"),
            "action" => changed.action = Action::Replay,
            _ => unreachable!(),
        }
        let mut result: ResultFile = serde_json::from_str(&raw)?;
        result.spec_sha256 = changed.digest()?;
        let altered = serde_json::to_string(&result)?;
        check_failure(&changed, &altered)?;
        let err = collect(&db, &changed, &altered).unwrap_err();
        assert!(err.to_string().contains("original sync"), "{key}: {err}");
    }
    Ok(())
}
