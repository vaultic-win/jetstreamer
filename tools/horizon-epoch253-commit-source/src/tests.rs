//! Synthetic, process-free tests except the final explicit static-controls test.
use super::*;

#[test]
fn actions_are_explicit_and_never_hand_off_to_a_publisher() {
    assert_eq!(
        select(&["--check-epoch253-custody".into()]).unwrap(),
        Mode::Custody
    );
    assert_eq!(select(&["--epoch253".into()]).unwrap(), Mode::Collect);
    assert_eq!(
        select(&["--reconcile-epoch253".into()]).unwrap(),
        Mode::Reconcile
    );
    for args in [
        vec![],
        vec!["--epoch257".into()],
        vec!["--launch-epoch253-delivery".into()],
        vec!["--reconcile-epoch253".into(), "other".into()],
    ] {
        assert!(select(&args).is_err());
    }
}

fn producer() -> Value {
    json!({"Id":PRODUCER,"ActiveState":"inactive","SubState":"dead","LoadState":"loaded",
        "InvocationID":IID,"MainPID":"0","ControlPID":"0","Job":"","ControlGroup":"",
        "NRestarts":"0","Result":"success","ExecMainPID":PID.to_string(),"ExecMainCode":"1","ExecMainStatus":"0"})
}

#[test]
fn clean_exit_rejects_failed_draining_foreign_and_reused_processes() -> Result<()> {
    let p = producer();
    assert!(!manager::check_producer(&p, false)?);
    assert!(manager::check_producer(&p, true).is_err());
    for (k, v) in [
        ("Id", GUARD),
        ("ActiveState", "failed"),
        ("InvocationID", "replacement"),
        ("SubState", "stop-sigterm"),
        ("MainPID", "123"),
        ("ControlPID", "123"),
        ("ControlGroup", "/x"),
        ("Job", "42"),
        ("NRestarts", "1"),
        ("Result", "signal"),
        ("ExecMainPID", "11"),
        ("ExecMainCode", "2"),
        ("ExecMainStatus", "1"),
    ] {
        let mut q = p.clone();
        q[k] = json!(v);
        assert!(manager::check_producer(&q, false).is_err(), "{k}");
    }
    let mut unloaded = p;
    for (k, v) in [
        ("LoadState", "not-found"),
        ("InvocationID", ""),
        ("ExecMainPID", "0"),
        ("ExecMainCode", "0"),
    ] {
        unloaded[k] = json!(v);
    }
    assert!(!manager::check_producer(&unloaded, false)?);
    Ok(())
}

#[test]
fn live_owner_is_only_a_pending_case() -> Result<()> {
    let mut p = producer();
    p["ActiveState"] = json!("active");
    p["SubState"] = json!("running");
    p["ExecMainCode"] = json!("0");
    p["ControlGroup"] = json!(format!("/system.slice/{PRODUCER}"));
    p["MainPID"] = json!(PID.to_string());
    assert!(manager::check_producer(&p, true)?);
    assert!(manager::check_producer(&p, false).is_err());
    p["MainPID"] = json!("123");
    assert!(manager::check_producer(&p, true).is_err());
    Ok(())
}

fn timer() -> Value {
    json!({"Id":TIMER,"Unit":GUARD,"LoadState":"loaded","ActiveState":"inactive","InvocationID":"","Job":""})
}
fn guard() -> Value {
    json!({"Id":GUARD,"LoadState":"loaded","ActiveState":"inactive","MainPID":"0","ControlPID":"0","ControlGroup":"","Job":""})
}

#[test]
fn original_timer_only_and_clean_unloaded_case() -> Result<()> {
    let mut t = timer();
    assert!(!manager::timer_active(&t)?);
    t["ActiveState"] = json!("active");
    t["InvocationID"] = json!(TIMER_IID);
    assert!(manager::timer_active(&t)?);
    for (k, v) in [
        ("Id", GUARD),
        ("Unit", PRODUCER),
        ("InvocationID", IID),
        ("LoadState", "not-found"),
        ("ActiveState", "activating"),
        ("Job", "3"),
    ] {
        let mut q = t.clone();
        q[k] = json!(v);
        assert!(manager::timer_active(&q).is_err(), "{k}");
    }
    let mut t = timer();
    t["LoadState"] = json!("not-found");
    t["Unit"] = json!("");
    assert!(!manager::timer_active(&t)?);
    t["InvocationID"] = json!("replacement");
    assert!(manager::timer_active(&t).is_err());
    Ok(())
}

#[test]
fn postterminal_guard_failure_requires_physical_drain() {
    let mut g = guard();
    assert!(manager::drained(&g, false));
    g["ActiveState"] = json!("failed");
    assert!(manager::drained(&g, false));
    assert!(!manager::drained(&g, true));
    for (k, v) in [
        ("Id", PRODUCER),
        ("ActiveState", "active"),
        ("MainPID", "1"),
        ("ControlPID", "3"),
        ("ControlGroup", "/system.slice/foreign"),
        ("Job", "2"),
    ] {
        let mut q = g.clone();
        q[k] = json!(v);
        assert!(!manager::drained(&q, false), "{k}");
    }
}

fn events() -> (Value, Value) {
    let n = json!({"_PID":PID.to_string(),"_UID":"1000","_EXE":NODE,"_BOOT_ID":BOOT,
        "_SYSTEMD_INVOCATION_ID":IID,"_SYSTEMD_UNIT":PRODUCER,"__CURSOR":format!("s=1;b={BOOT};m=1"),
        "__MONOTONIC_TIMESTAMP":"20000000000","__REALTIME_TIMESTAMP":"1797000000000000",
        "MESSAGE":format!("[node] root-checkpoint cohort 253-253 published 1 archive(s) with checksums in transaction {}; receipt /tmp/batch.json is durable","c".repeat(64))});
    let t = json!({"_PID":"1","_UID":"0","_BOOT_ID":BOOT,"UNIT":PRODUCER,"INVOCATION_ID":IID,
        "MESSAGE_ID":"7ad2d189f7e94e70a38c781354912448","MESSAGE":format!("{PRODUCER}: Deactivated successfully."),
        "__CURSOR":format!("s=2;b={BOOT};m=2"),"__MONOTONIC_TIMESTAMP":"21000000000","__REALTIME_TIMESTAMP":"1797000001000000"});
    (n, t)
}

#[test]
fn exact_pid1_and_native_events_on_the_admitted_boot() -> Result<()> {
    let (n, t) = events();
    manager::validate_events(&n, &t)?;
    for (k, v) in [
        ("_PID", "2"),
        ("_UID", "1000"),
        ("_BOOT_ID", IID),
        ("UNIT", GUARD),
        ("INVOCATION_ID", TIMER_IID),
        ("MESSAGE_ID", "wrong"),
        ("MESSAGE", "Failed"),
        ("UNIT_RESULT", "failed"),
        ("__CURSOR", ""),
        ("__MONOTONIC_TIMESTAMP", "1"),
        ("__REALTIME_TIMESTAMP", "1"),
    ] {
        let mut q = t.clone();
        q[k] = json!(v);
        assert!(manager::validate_events(&n, &q).is_err(), "{k}");
    }
    for (k, v) in [
        ("_PID", "1"),
        ("_UID", "0"),
        ("_BOOT_ID", IID),
        ("_EXE", "other"),
        ("_SYSTEMD_INVOCATION_ID", TIMER_IID),
        ("_SYSTEMD_UNIT", GUARD),
        ("__CURSOR", ""),
        ("__MONOTONIC_TIMESTAMP", "15764904935"),
        ("__REALTIME_TIMESTAMP", "1796885150773184"),
    ] {
        let mut q = n.clone();
        q[k] = json!(v);
        assert!(manager::validate_events(&q, &t).is_err(), "{k}");
    }
    Ok(())
}

#[test]
fn duplicate_or_truncated_commit_never_qualifies() -> Result<()> {
    let (n, _) = events();
    let line = text(&n, "MESSAGE")?;
    assert_eq!(manager::parse_one(format!("{n}\n").as_bytes())?, n);
    assert!(manager::parse_one(b"").is_err());
    assert!(manager::parse_one(format!("{n}\n{n}\n").as_bytes()).is_err());
    for q in [
        line.replace("253-253", "253-257"),
        line.replace("/tmp/", "relative/"),
        line.replace(" is durable", ""),
        line.replace(&"c".repeat(64), &"0".repeat(64)),
        line.replace(&"c".repeat(64), &"C".repeat(64)),
        format!("{line} {line}"),
    ] {
        assert!(manager::message(&q).is_err());
    }
    Ok(())
}

#[test]
fn state_directory_uses_the_registered_destination_identity() -> Result<()> {
    let tx = "d".repeat(64);
    assert_eq!(native::expected_receipt(&tx,66305,42)?.to_str(),Some(format!(
        "{ROOT}/state/destination-c8de3599a2519b9bae725aebea8278aff68598f0413eaad67e689f610751a118/evidence/archive-batches/destination-0000000000010301-000000000000002a/batch-{tx}.json").as_str()));
    assert!(native::expected_receipt("../receipt", 66305, 42).is_err());
    Ok(())
}

fn summary(slot: u64, accounts: Vec<u8>) -> Value {
    json!({"slot":slot,"bank_hash":vec![7u8;32],"accounts_hash":accounts,"last_blockhash":vec![8u8;32],
        "capitalization":100,"transaction_count":10,"tick_height":22,"slot_complete":true,
        "write_count":99,"next_write_version":1000})
}
fn gate() -> Value {
    json!({"kind":"sealed-root-checkpoint-cohort","version":1,
        "verified_manifest_checkpoints":[{"slot":CHECKPOINT,"accounts_hash":bs58::decode(CHECKPOINT_HASH).into_vec().unwrap()}],
        "members":[{"epoch":253,"bootstrap":summary(BOOTSTRAP,bs58::decode(BOOTSTRAP_HASH).into_vec().unwrap()),
        "terminal":summary(EPOCH_END-2,vec![9;32])}]})
}

#[test]
fn context_matches_node_struct_order_and_checkpoint_bounds() -> Result<()> {
    let g = gate();
    // Independently generated using Python json.dumps in producer field order.
    assert_eq!(
        sha256(&native::context(&g)?),
        "851c4fbd016540b71526cdf920636092c6d8f30fb80a01b3abe23cb2d54fa758"
    );
    for slot in [CHECKPOINT, EPOCH_END] {
        let mut q = g.clone();
        q["members"][0]["terminal"]["slot"] = json!(slot);
        native::context(&q)?;
    }
    for (path, v) in [
        ("/kind", json!("unsealed")),
        ("/version", json!(2)),
        ("/members/0/epoch", json!(257)),
        ("/members/0/bootstrap/slot", json!(BOOTSTRAP + 1)),
        ("/members/0/bootstrap/accounts_hash", json!(vec![1; 32])),
        ("/members/0/terminal/slot", json!(CHECKPOINT - 1)),
        ("/members/0/terminal/slot", json!(EPOCH_END + 1)),
        ("/members/0/terminal/slot_complete", json!(false)),
        ("/members/0/bootstrap/slot_complete", json!(false)),
        ("/members/0/terminal/next_write_version", Value::Null),
        ("/members/0/terminal/bank_hash", json!(vec![1; 31])),
        (
            "/verified_manifest_checkpoints/0/slot",
            json!(CHECKPOINT + 1),
        ),
        (
            "/verified_manifest_checkpoints/0/accounts_hash",
            json!(vec![1; 32]),
        ),
        ("/members", json!([])),
    ] {
        let mut q = g.clone();
        *q.pointer_mut(path).unwrap() = v;
        assert!(native::context(&q).is_err(), "{path}");
    }
    Ok(())
}

fn file_id(ino: u64, length: u64) -> Value {
    json!({"device":100,"inode":ino,"length":length,"mode":0o100440,"uid":1000,"gid":1000,
        "link_count":1,"modified_seconds":100,"modified_nanoseconds":1,"changed_seconds":200,"changed_nanoseconds":3})
}

fn fixture() -> (Value, Value, Value, Vec<u8>) {
    let sha = "c".repeat(64);
    let line = format!("{sha}  epoch-253.jet\n").into_bytes();
    let a = file_id(1, 1000);
    let s = file_id(2, line.len() as u64);
    let g = gate();
    let batch = json!({"schema":"jetstreamer-root-cohort-publication-receipt-v2",
        "transaction_id":"d".repeat(64),"manifest_fingerprint":format!("sha256:{FINGERPRINT}"),
        "destination":{"path_base64":STANDARD.encode(OUTPUT),"device":100,"inode":42},
        "epochs":[253],"root_checkpoint_gate":g,"publication_context_base64":STANDARD.encode(native::context(&g).unwrap()),
        "outcome":{"kind":"committed","members":[{"epoch":253,"archive_path_base64":STANDARD.encode(format!("{OUTPUT}/epoch-253.jet")),
            "manifest_path_base64":null,"checksum_path_base64":STANDARD.encode(format!("{OUTPUT}/epoch-253.jet.sha256")),
            "archive_sha256":sha,"initial_archive":null,"initial_manifest":null,"initial_checksum":null,
            "committed_archive":a,"committed_manifest":null,"committed_checksum":s}]}});
    (batch, a, s, line)
}

fn validate(batch: &Value, a: &Value, s: &Value, line: &[u8]) -> Result<String> {
    native::validate(batch, &"d".repeat(64), 100, 42, a, s, line)
}

#[test]
fn committed_batch_requires_single_original_member_and_canonical_context() -> Result<()> {
    let (b, a, s, line) = fixture();
    assert_eq!(validate(&b, &a, &s, &line)?, "c".repeat(64));
    for (path, v) in [
        (
            "/schema",
            json!("jetstreamer-root-cohort-publication-receipt-v1"),
        ),
        ("/epochs", json!([255, 253])),
        ("/destination/inode", json!(43)),
        ("/destination/device", json!(101)),
        ("/destination/path_base64", json!("other")),
        ("/transaction_id", json!("e".repeat(64))),
        ("/manifest_fingerprint", json!("f".repeat(64))),
        ("/outcome/kind", json!("rolled_back")),
        ("/publication_context_base64", json!(STANDARD.encode("{}"))),
        ("/outcome/members", json!([])),
        (
            "/root_checkpoint_gate/members/0/terminal/slot",
            json!(EPOCH_END - 1),
        ),
        ("/outcome/members/0/epoch", json!(255)),
        ("/outcome/members/0/archive_path_base64", json!("other")),
        ("/outcome/members/0/checksum_path_base64", json!("other")),
        ("/outcome/members/0/initial_archive", a.clone()),
        ("/outcome/members/0/committed_manifest", a.clone()),
        ("/outcome/members/0/initial_checksum", s.clone()),
        ("/outcome/members/0/archive_sha256", json!("F".repeat(64))),
    ] {
        let mut q = b.clone();
        *q.pointer_mut(path).unwrap() = v;
        assert!(validate(&q, &a, &s, &line).is_err(), "{path}");
    }
    let mut q = b.clone();
    q["outcome"]["members"]
        .as_array_mut()
        .unwrap()
        .push(b["outcome"]["members"][0].clone());
    assert!(validate(&q, &a, &s, &line).is_err());
    assert!(validate(&b, &a, &s, &line[..line.len() - 1]).is_err());
    Ok(())
}

#[test]
fn every_committed_identity_field_is_bound_even_when_the_digest_matches() {
    let (b, a, s, line) = fixture();
    for field in a.as_object().unwrap().keys() {
        let mut q = a.clone();
        q[field.as_str()] = json!(9999);
        assert!(validate(&b, &q, &s, &line).is_err(), "archive {field}");
        let mut q = s.clone();
        q[field.as_str()] = json!(9999);
        assert!(validate(&b, &a, &q, &line).is_err(), "sidecar {field}");
    }
    for (field, value) in [
        ("mode", 0o100640),
        ("uid", 0),
        ("gid", 0),
        ("link_count", 2),
        ("length", 0),
        ("device", 101),
    ] {
        let mut q = b.clone();
        let mut id = a.clone();
        id[field] = json!(value);
        q["outcome"]["members"][0]["committed_archive"] = id.clone();
        assert!(
            validate(&q, &id, &s, &line).is_err(),
            "unsafe matching {field}"
        );
    }
}

#[test]
fn retained_handoff_rejects_foreign_or_incomplete_claims() -> Result<()> {
    let c = json!({"state":"static-custody-verified","publication_authorized":false,
        "invocation_id":IID,"guard_timer_invocation":TIMER_IID,"registration":{"sha256":"test"},
        "guard_token":{"sha256":"token"},"control_pins_sha256":"pins"});
    let t = json!({"schema":"foundation-epoch253-committed-cohort-source-v1","epoch":253,"state":"local-cohort-committed",
        "verified_checkpoint":{"slot":CHECKPOINT,"generation":1_638_818_595_616_653u64,"accounts_hash":CHECKPOINT_HASH},
        "terminal_bank":{"slot":EPOCH_END-2,"slot_complete":true},
        "unit":PRODUCER,"invocation_id":IID,"boot_id":BOOT,"main_pid":PID,"publication_authorized":false});
    let saved = handoff::record(&c, &t, &timer(), &guard())?;
    handoff::validate_saved(&saved, &saved)?;
    let mut variant = saved.clone();
    variant["guard"]["owner"]["ActiveState"] = json!("failed");
    handoff::validate_saved(&variant, &saved)?;
    for (path, v) in [
        ("/registration/sha256", json!("foreign")),
        ("/terminal/state", json!("replay-active")),
        ("/terminal/verified_checkpoint/slot", json!(EPOCH_END)),
        ("/verification_requirement/positions", json!(431_999)),
        ("/verification_requirement/public_ready", json!(true)),
        (
            "/verification_requirement/full_local_verification_pending",
            json!(false),
        ),
        ("/guard/owner/MainPID", json!("44")),
        ("/timer/owner/Job", json!("2")),
        ("/timer/original_invocation_id", json!(IID)),
        ("/capacity_released", json!(false)),
        ("/publication_authorized", json!(true)),
        ("/fresh_fleet_admission_pending", json!(false)),
    ] {
        let mut q = saved.clone();
        *q.pointer_mut(path).unwrap() = v;
        assert!(handoff::validate_saved(&q, &saved).is_err(), "{path}");
    }
    Ok(())
}

#[test]
#[ignore = "requires only the 17 original root-held E253 control records"]
fn epoch253_actual_static_custody_rejects_changed_guards_mounts_and_checkpoint() -> Result<()> {
    let (pins, docs) = custody::load()?;
    custody::validate(&pins, &docs)?;
    for (path, v) in [
        ("/registration/invocation_id", json!(TIMER_IID)),
        ("/registration/main_pid", json!(1)),
        ("/token/guard_timer_invocation", json!(IID)),
        ("/token/first_guard/sha256", json!("other")),
        ("/active_guard/producer/pid", json!(99)),
        ("/progress_guard/guard_invocation_id", json!(IID)),
        (
            "/progress/active_guard",
            custody::reference(&pins, "active_guard"),
        ),
        ("/namespace/bindings/1/mount_read_only", json!(false)),
        ("/namespace/bindings/0/inode", json!(1)),
        ("/inputs/slot_ranges_override/sha256", json!("other")),
        ("/profile/guard_unit", json!(GUARD)),
        ("/first_guard/trip_reason", json!("guard failed")),
        ("/admission/boot_id", json!(IID)),
        ("/admission/publication_authorized", json!(true)),
        ("/guard_plan/minimum_free_bytes", json!(0)),
        (
            "/profile/environment/JETSTREAMER_PRIVATE_RUN_ROOT",
            json!(ROOT),
        ),
        ("/inputs/terminal_checkpoint/slot", json!(EPOCH_END)),
        ("/progress/first_native_samples/0/journal/_PID", json!("9")),
        ("/manifest/manifest_fingerprint", json!("other")),
    ] {
        let mut q = docs.clone();
        *q.pointer_mut(path).unwrap() = v;
        assert!(custody::validate(&pins, &q).is_err(), "{path}");
    }
    Ok(())
}

#[test]
fn coverage_requirement_distinguishes_checkpoint_warmup_and_recorded_slots() {
    let r = handoff::requirement();
    assert_eq!(r["first_slot"], 109_296_000);
    assert_eq!(r["last_slot"], 109_727_999);
    assert_eq!(r["positions"], 432_000);
    assert_eq!(r["warmup_positions"], 1_103);
    assert_eq!(r["checkpoint_slot"], 109_727_021);
    assert_eq!(r["post_checkpoint_positions"], 978);
    assert_eq!(r["full_local_verification_pending"], true);
    assert_eq!(r["local_playback_pending"], true);
    assert_eq!(r["archive_digest_readback_pending"], true);
    assert_eq!(r["public_ready"], false);
}
