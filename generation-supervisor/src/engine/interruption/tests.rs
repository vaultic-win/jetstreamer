use super::*;
use std::os::unix::fs::PermissionsExt;

#[test]
fn only_one_new_attempt_and_no_artifact_aliases() {
    let prior: Vec<_> = (0..18).map(|_| Uuid::new_v4()).collect();
    let mut e = Epoch::new(N, 0);
    e.attempt = 6;
    assert!(admitted(&e, &prior));
    e.held = true;
    assert!(!admitted(&e, &prior));
    e.held = false;
    e.artifacts = (0..3).map(|_| Uuid::new_v4()).collect();
    assert!(!admitted(&e, &prior));
    e.attempt = 7;
    for phase in [
        Phase::Reconcile,
        Phase::Planned,
        Phase::Preflight,
        Phase::Acquire,
        Phase::Warmup,
    ] {
        e.phase = phase;
        assert!(admitted(&e, &prior));
    }
    for phase in [
        Phase::Attention,
        Phase::LocalChecks,
        Phase::Generate,
        Phase::Landed,
    ] {
        e.phase = phase;
        assert!(!admitted(&e, &prior));
    }
    e.phase = Phase::Warmup;
    e.attempt = 8;
    assert!(!admitted(&e, &prior));
    e.attempt = 7;
    e.artifacts[1] = e.artifacts[2];
    assert!(!admitted(&e, &prior));
    for &used in &prior {
        e.artifacts[1] = used;
        assert!(!admitted(&e, &prior));
    }
}

#[test]
fn no_synthetic_guardian_exit_or_ambiguous_scope() -> Result<()> {
    let root = tempfile::tempdir()?;
    fs::set_permissions(root.path(), fs::Permissions::from_mode(0o700))?;
    let path = root.path().join("journal");
    publish(&path, b"synthetic reviewed journal")?;
    let mut cause = json!({"schema":"generation-supervisor-a6-kernel-review-v1","boot":BOOT,"operation":OPERATION,
        "invocation":IID,"victim":1653665,"kernel_oom_unix_ms":1798442974592_i64,
        "memory_max_bytes":MEMORY,"pid1_result":"oom-kill","pid1_failed_unix_ms":1798442981907_i64,
        "guardian_exit_known":false,"journal":{"path":path,"sha256":sha("synthetic reviewed journal")}});
    decision::check_cause(&cause)?;
    for field in [
        "boot",
        "operation",
        "invocation",
        "victim",
        "kernel_oom_unix_ms",
        "pid1_result",
        "pid1_failed_unix_ms",
        "guardian_exit_known",
        "memory_max_bytes",
        "exit",
        "journal",
    ] {
        let mut wrong = cause.clone();
        wrong[field] = json!(1);
        assert!(decision::check_cause(&wrong).is_err(), "{field}");
    }
    cause["journal"]["sha256"] = json!(sha("substitute"));
    assert!(decision::check_cause(&cause).is_err());
    Ok(())
}

#[test]
fn interruption_cannot_promote_an_empty_or_replaced_jet() {
    let id = replay::Identity {
        device: 64512,
        inode: 191046183,
        mode: 0o100600,
        uid: 1000,
        gid: 1001,
        link_count: 1,
        length: 2391808853,
        modified_seconds: 1798442948,
        modified_nanoseconds: 542573430,
        changed_seconds: 1798442948,
        changed_nanoseconds: 542573430,
    };
    assert!(incident::partial(&id));
    for field in [
        "device",
        "inode",
        "mode",
        "uid",
        "gid",
        "link_count",
        "length",
        "modified_seconds",
        "modified_nanoseconds",
        "changed_seconds",
        "changed_nanoseconds",
    ] {
        let mut bad = json!(id);
        bad[field] = json!(0);
        assert!(!incident::partial(&serde_json::from_value(bad).unwrap()));
    }
}

#[test]
fn exact_scope_and_release_cannot_share_a_dispatch_receipt() {
    let mut d = Decision {
        review: sha("review"),
        retry: String::new(),
        drain: sha("closure"),
        generation: 25,
        dispatch: sha("A7"),
    };
    let pin = sha(serde_json::to_vec(&grant(&d)).unwrap());
    d.retry = pin.clone();
    assert_eq!(pin, sha(serde_json::to_vec(&grant(&d)).unwrap()));
    for field in [&mut d.review, &mut d.drain, &mut d.dispatch] {
        *field = sha("other");
    }
    assert_ne!(pin, sha(serde_json::to_vec(&grant(&d)).unwrap()));
}

#[test]
fn the_consumed_handoff_only_covers_the_successful_successor() -> Result<()> {
    let (tmp, mut plan) = replay::tests::fixture();
    plan.epoch = N;
    plan.storage = Some(replay::StorageDirs {
        snapshot: tmp.path().join("snapshot"),
        cache: tmp.path().join("cache"),
        output: tmp.path().join("output"),
    });
    let d = Decision {
        review: sha("review"),
        retry: sha("grant"),
        drain: sha("interruption"),
        generation: 25,
        dispatch: sha("scope"),
    };
    let order = Order {
        id: Uuid::new_v4(),
        generation: 30,
        attempt: 7,
        plan,
        action: Action::Replay,
        node: "fixture".into(),
        boot: BOOT.into(),
        dir: tmp.path().join("op"),
        issued: OBSERVED + 100,
        cpus: vec![0, 1, 2, 3],
        memory: NEXT_RAM,
        runtime: 604800,
        disk_floor: 1,
        budget: 100,
        image: sha("executor"),
        system_scope: Some(Default::default()),
        host_ram_floor: Some(112 << 30),
        trace_sender: None,
    };
    let pin = sha("A7 drain");
    let body = spent_body(&d, &order, &pin)?;
    assert_eq!(body["retry"], d.retry);
    assert_eq!(body["order"], order.digest()?);
    assert_ne!(body, spent_body(&d, &order, &d.drain)?);
    for (key, val) in [
        ("attempt", json!(6)),
        ("attempt", json!(8)),
        ("memory", json!(MEMORY)),
        ("generation", json!(24)),
        ("boot", json!("foreign")),
        ("system_scope", Value::Null),
    ] {
        let mut wrong = json!(order);
        wrong[key] = val;
        assert!(spent_body(&d, &serde_json::from_value(wrong)?, &pin).is_err());
    }
    Ok(())
}
