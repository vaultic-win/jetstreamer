use super::*;

pub(super) fn replay_order() -> Result<(Config, Order, Owner)> {
    let (_, _, mut cfg, _) = super::super::tests::configs()?;
    cfg.limits.cpu_per_lane = 2;
    let limits = &cfg.limits;
    let (_tmp, mut plan) = replay::tests::fixture();
    plan.epoch = N;
    plan.worker = plan.node.clone();
    let o = Order {
        id: Uuid::new_v4(),
        generation: 36,
        attempt: 1,
        plan,
        action: Action::Replay,
        node: "host".into(),
        boot: "boot".into(),
        dir: "/ops".into(),
        issued: 100,
        cpus: vec![2, 7],
        memory: limits.ram_per_lane,
        runtime: limits.runtime(Phase::Warmup),
        disk_floor: limits.floor,
        budget: 100,
        image: sha("issuer"),
        system_scope: limits.system_scope.clone(),
        host_ram_floor: limits.scope_ram_floor(),
        trace_sender: None,
    };
    let owner = Owner {
        host: o.node.clone(),
        boot: o.boot.clone(),
        unit: o.unit(),
        iid: "a".repeat(32),
        pid: 101,
        ticks: 500,
        cgroup: format!("/system.slice/{}", o.unit()),
        exe: "/issuer".into(),
        ram: o.memory,
        cpus: "2,7".into(),
        phase: "Warm up".into(),
        observed: 102,
        matched: true,
        remote: false,
    };
    Ok((cfg, o, owner))
}

#[test]
fn only_original_replay_order_and_scope_can_survive() -> Result<()> {
    let (cfg, o, owner) = replay_order()?;
    let check = |o: &Order, owner: &Owner| binding(o, owner, N, 36, &cfg.limits);
    check(&o, &owner)?;
    for change in [
        |o: &mut Order| o.generation += 1,
        |o: &mut Order| o.attempt += 1,
        |o: &mut Order| o.plan.epoch += 1,
        |o: &mut Order| o.plan.private_tail = Some(N + 1),
        |o: &mut Order| o.system_scope = None,
        |o: &mut Order| o.host_ram_floor = None,
        |o: &mut Order| o.disk_floor += 1,
        |o: &mut Order| o.runtime += 1,
        |o: &mut Order| o.memory += 1,
        |o: &mut Order| o.cpus.reverse(),
        |o: &mut Order| o.issued += 5,
        |o: &mut Order| o.id = Uuid::new_v4(),
    ] {
        let mut other = o.clone();
        change(&mut other);
        assert!(check(&other, &owner).is_err());
    }
    for change in [
        |p: &mut Owner| p.iid = "0".repeat(32),
        |p: &mut Owner| p.pid = 1,
        |p: &mut Owner| p.boot.push('x'),
        |p: &mut Owner| p.host.push('x'),
        |p: &mut Owner| p.ram -= 1,
        |p: &mut Owner| p.cpus = "2-7".into(),
        |p: &mut Owner| p.cgroup.push('x'),
        |p: &mut Owner| p.unit.push('x'),
        |p: &mut Owner| p.phase = "Generate".into(),
        |p: &mut Owner| p.matched = false,
        |p: &mut Owner| p.remote = true,
    ] {
        let mut other = owner.clone();
        change(&mut other);
        assert!(check(&o, &other).is_err());
    }
    Ok(())
}

#[test]
fn launcher_must_predate_guardian_on_this_boot() -> Result<()> {
    let (_, _, p) = replay_order()?;
    let s = json!({"boot":p.boot,"pid":99,"ticks":p.ticks});
    check_spawn(&s, &p)?;
    for (key, value) in [
        ("pid", json!(0)),
        ("pid", json!(u64::MAX)),
        ("ticks", json!(0)),
        ("ticks", json!(501)),
        ("ticks", json!("500")),
        ("boot", json!("other")),
        ("another", json!(true)),
    ] {
        let mut other = s.clone();
        other[key] = value;
        assert!(check_spawn(&other, &p).is_err());
    }
    Ok(())
}

#[test]
fn every_managed_tree_stays_on_its_only_original_claim() -> Result<()> {
    let epoch = json!({"dev":42,"inode":100,"mount":2});
    let dir = json!({"dev":42,"inode":104,"mount":2});
    for kind in [Kind::Cache, Kind::Archive, Kind::Snapshot] {
        let id = Uuid::new_v4();
        let mut a = json!({"epoch":N,"id":id,"generation":36,"version":3,"kind":kind,"creator":"e1001-a1",
            "phase":"Writing","consumers":["e1001-a1"],"released":[],"proofs":{},"manifest":[],
            "dir":dir,"epoch_dir":epoch});
        if kind == Kind::Snapshot {
            a["phase"] = json!("Retained");
            a["consumers"] = json!(["replay-1001-1"]);
            a["released"] = json!(["e1001-a1"]);
        }
        let check = |a: &Value| artifacts::member(a, kind, id, 3, (N, 36), &epoch, &dir);
        check(&a)?;
        for (field, value) in [
            ("epoch", json!(N + 1)),
            ("id", json!(Uuid::new_v4())),
            ("generation", json!(37)),
            ("version", json!(4)),
            ("creator", json!("e1001-a2")),
            ("consumers", json!([])),
            ("released", json!(["other"])),
            ("kind", json!("Ledger")),
            ("phase", json!("Cleared")),
            ("lane", json!({})),
            ("set", json!({})),
            ("dir", epoch.clone()),
            ("epoch_dir", dir.clone()),
        ] {
            let mut changed = a.clone();
            changed[field] = value;
            assert!(check(&changed).is_err(), "{field}");
        }
    }
    Ok(())
}

#[test]
fn publication_uses_guardian_origin_and_exact_forecast() -> Result<()> {
    let (cfg, o, p) = replay_order()?;
    let campaign = Uuid::new_v4();
    let sample = r2::EpochStatus {
        epoch: N,
        jet_size_bytes: 1000,
        elapsed_execution_millis: 8000,
        estimated_remaining_millis: 11000,
        sampled_at_utc: "1970-01-01T00:01:50Z".into(),
        phase: r2::StatusPhase::Replay,
    };
    let mut e = Epoch::new(N, 100);
    e.version = 42;
    e.owner = Some(p.clone());
    e.operation = Some(o.id);
    e.phase = Phase::Generate;
    let mut op = r2::StatusOperation {
        epoch: N,
        generation: 36,
        operation_id: Uuid::new_v4().to_string(),
        owner: p.iid.clone(),
        origin: p.iid.clone(),
        evidence_sha256: sha("event"),
        model_sha256: sha("model"),
        plan_sha256: sha("plan"),
        handoff_sha256: None,
    };
    let owned = r2::OwnedStatus {
        epoch: N,
        owner: p.iid.clone(),
        object: r2::Object {
            etag: "1".repeat(32),
            bytes: sample.encode()?,
            version: None,
        },
        receipt: cfg.ownership.clone(),
    };
    let last = json!({"owned":owned,"origin_iid":p.iid,"origin_attempt":1,"origin_started":p.observed,
        "producer_clock":true,"owner_iid":p.iid,"operation_id":o.id,"payload":sample,
        "sampled_at_utc":sample.sampled_at_utc,"sha256":sha(&owned.object.bytes),
        "etag":owned.object.etag,"file":{"dev":3,"inode":32,"artifact":Uuid::new_v4()}});
    let result = json!({"schema":"generation-supervisor-status-publication-v1",
        "destination":cfg.destination,"marker_observed":false,"authenticated_readback":true,"request_journaled":true});
    let check = |last: &Value, result: &Value, op: &r2::StatusOperation| {
        status::publication(
            last,
            op,
            &owned,
            &sample,
            result,
            &cfg.destination,
            &o,
            &p,
            36,
        )
    };
    check(&last, &result, &op)?;
    for key in [
        "producer_clock",
        "origin_started",
        "operation_id",
        "origin_attempt",
        "origin_iid",
        "owner_iid",
        "sha256",
        "etag",
        "sampled_at_utc",
        "payload",
    ] {
        let mut wrong = last.clone();
        wrong[key] = Value::Null;
        assert!(check(&wrong, &result, &op).is_err(), "{key}");
    }
    for key in [
        "schema",
        "destination",
        "marker_observed",
        "authenticated_readback",
        "request_journaled",
    ] {
        let mut wrong = result.clone();
        wrong[key] = Value::Null;
        assert!(check(&last, &wrong, &op).is_err(), "{key}");
    }
    op.generation += 1;
    assert!(check(&last, &result, &op).is_err());
    let event = json!({"campaign":campaign,"epoch":N,"operation":o.id,"attempt":1,"owner":p,
        "sample":sample,"origin":p.iid,"file":last["file"],"version":41,"phase":Phase::Generate});
    let model = json!({"epoch":N,"eta":121});
    let validate =
        |a: &Value, m: &Value| status::sample_evidence(campaign, &e, &last, a, m, &sample);
    validate(&event, &model)?;
    for key in [
        "campaign",
        "epoch",
        "operation",
        "attempt",
        "owner",
        "sample",
        "origin",
        "file",
        "version",
        "phase",
    ] {
        let mut wrong = event.clone();
        wrong[key] = Value::Null;
        assert!(validate(&wrong, &model).is_err(), "{key}");
    }
    assert!(validate(&event, &json!({"epoch":N,"eta":122})).is_err());
    Ok(())
}
