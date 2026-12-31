use super::super::tests::{configs, edges, save};
use super::*;

fn log() -> String {
    let mut s = SELECTORS
        .iter()
        .map(|n| format!("test live_rooted::{n} ... ok\n"))
        .collect::<String>();
    s.push_str("test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 494 filtered out; finished in 0.13s\n\n");
    s.push_str("test result: ok. 443 passed; 0 failed; 52 ignored; 0 measured; 0 filtered out; finished in 20.20s\n\n");
    s
}

#[test]
fn transcript_keeps_the_nested_loader_and_requires_every_successor_test() -> Result<()> {
    let text = log();
    transcript(text.as_bytes())?;
    for selector in SELECTORS {
        assert!(transcript(text.replace(selector, "absent").as_bytes()).is_err());
    }
    for mutation in [
        text.replace(" ... ok", " ... FAILED"),
        text.replace(" 0 filtered", " 3 filtered"),
        text.replace("0 failed", "1 failed"),
        text.repeat(2),
        format!("{text}changed"),
    ] {
        assert!(transcript(mutation.as_bytes()).is_err());
    }
    Ok(())
}

fn inputs(dir: &Path) -> Result<(ReplayPlan, ReplayPlan, Release)> {
    let (_, _, mut cfg, mut release) = configs()?;
    release.source_revision = "b".repeat(40);
    cfg.replay.nodes.get_mut(&NEXT).unwrap().sha256 = sha("new");
    cfg.replay.manifests.clear();
    let bucket = "gs://mainnet-beta-ledger-us-ny5";
    let object = |slot| {
        let uri = format!("{bucket}/{slot}/snapshot-{slot}-{HASH}.tar.zst");
        json!({"slot":slot,"anchor_slot":slot,"source":"root","accounts_hash":HASH,
        "generation":1784043085614708u64,"size":108358906929u64,"uri":uri,
        "versioned_uri":format!("{uri}#1784043085614708"),"crc32c":"AQIDBA==",
        "md5_hash":null,"extension":".tar.zst"})
    };
    for (n, boot, last) in [(FIRST, 431_981_560u64, SLOT), (NEXT, SLOT, 432_863_795)] {
        let mut m = json!({"schema":"jetstreamer-gcs-snapshot-preflight-v4",
        "bucket":bucket,"first_epoch":n,"last_epoch":n,"epoch_slots":432000,
        "verification_cohorts":[{"first_epoch":n,"last_epoch":n,"bootstrap":object(boot),
        "accepted_extensions":[".tar.zst",".tar.lz4"],"runtime":"agave-v3",
        "publication_gate":"all-archives-validated-and-final-root-verified",
        "root_checkpoints":[object(last)]}]});
        m.sort_all_objects();
        let fingerprint = format!("sha256:{}", sha(serde_json::to_vec(&m)?));
        let path = save(
            dir,
            &format!("epoch-{n}"),
            &json!({"manifest":m,"manifest_fingerprint":fingerprint}),
        )?
        .path;
        cfg.replay.manifest_for.insert(n, path.clone());
        cfg.replay.manifests.insert(path, fingerprint);
    }
    Ok((cfg.plan(FIRST)?, cfg.plan(NEXT)?, release))
}

#[test]
fn independent_qualification_binds_the_root_object_plan_image_and_all_receipts() -> Result<()> {
    exercise(None)
}

#[test]
#[ignore = "requires the E1001 node unit test stdout and private Proof overlay lock"]
fn real_loader_transcript_and_overlay_in_a_synthetic_enrollment() -> Result<()> {
    let lock = fs::read(std::env::var("E1001_TEST_OVERLAY_LOCK")?)?;
    let log = fs::read(std::env::var("E1001_TEST_NODE_LOG")?)?;
    exercise(Some((&lock, &log)))
}

fn exercise(real: Option<(&[u8], &[u8])>) -> Result<()> {
    let t = tempfile::tempdir()?;
    let d = t.path();
    let (prev, plan, grant) = inputs(d)?;
    let revision = &grant.source_revision;
    let mut edge = edges(d, NEXT, 10, 4)?;
    let hash = sha("provenance");
    edge["provenance_sha256"] = json!(hash);
    let write = |name: &str, b: &[u8]| -> Result<r2::Bound> {
        let path = d.join(name);
        publish(&path, b)?;
        Ok(r2::Bound {
            path,
            sha256: sha(b),
        })
    };
    let mut metadata = json!(plan.snapshot);
    metadata["storage_url"] = json!(plan.snapshot.uri());
    let recipe = json!({"schema":"tip-provenance-v1","epoch":NEXT,"node_version":"0.9.0",
        "genesis_hash":"5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d",
        "build_revision":revision,"build_rustc":RUSTC,"build_target":"x86_64-unknown-linux-gnu",
        "origin":{"kind":"car-rooted-e1001","slot":SLOT,"snapshot_hash":HASH}});
    let synthetic = log();
    let (lock_bytes, transcript) = real.unwrap_or((b"stand-in", synthetic.as_bytes()));
    let lock = write("lock", lock_bytes)?;
    let q = json!({"schema":"generation-supervisor-e1001-producer-v1","source_revision":revision,
        "node_sha256":plan.node.sha256,"epoch":NEXT,"manifest_fingerprint":plan.manifest_fingerprint,
        "generation_profile":format!("jetstreamer-node/0.9.0/{ROUTE}@{revision}"),
        "reader_plan_sha256":plan.reader.as_ref().unwrap().sha256,
        "bootstrap":plan.snapshot,"metadata":save(d,"sdk",&metadata)?,"overlay_lock":lock,
        "transcript":write("log",transcript)?,"provenance_sha256":hash,
        "provenance_input":save(d,"input",&recipe)?,
        "provenance_output":write("output",format!("{hash}\n").as_bytes())?,
        "exit":0,"physically_drained":true,"production":false});
    let pin = save(d, "approval", &q)?;
    let read = |p: &r2::Bound| enrollment(p, &prev, &plan, &grant, &edge);
    assert_eq!(read(&pin)?, lock.sha256);
    if real.is_some() {
        verify(&pin, &prev, &plan, &grant, &edge)?;
    } else {
        assert!(
            verify(&pin, &prev, &plan, &grant, &edge)
                .unwrap_err()
                .to_string()
                .contains("overlay lock")
        );
    }
    let changed = |field: &str, value: Value| -> Result<()> {
        let mut bad = q.clone();
        bad[field] = value;
        let p = save(d, &Uuid::new_v4().to_string(), &bad)?;
        assert!(read(&p).is_err(), "{field}");
        Ok(())
    };
    for field in [
        "node_sha256",
        "reader_plan_sha256",
        "manifest_fingerprint",
        "source_revision",
        "generation_profile",
        "provenance_sha256",
    ] {
        changed(field, json!(sha("wrong")))?;
    }
    changed("production", json!(true))?;
    changed("exit", json!(1))?;
    changed("physically_drained", json!(false))?;
    changed("other", json!(true))?;
    changed("epoch", json!(1002))?;
    let mut other = recipe.clone();
    other["origin"]["kind"] = json!("car-rooted-build");
    changed("provenance_input", json!(save(d, "other", &other)?))?;
    changed(
        "provenance_output",
        json!(write("forged", sha("wrong").as_bytes())?),
    )?;
    metadata["generation"] = json!("1784043085614709");
    changed("metadata", json!(save(d, "new-sdk", &metadata)?))?;
    let mut new = plan.clone();
    new.snapshot.crc32c = "AgMEBQ==".into();
    assert!(enrollment(&pin, &prev, &new, &grant, &edge).is_err());
    let mut missing = edge.clone();
    missing["independent_evidence"]
        .as_array_mut()
        .unwrap()
        .truncate(10);
    assert!(enrollment(&pin, &prev, &plan, &grant, &missing).is_err());
    fs::remove_file(d.join("log"))?;
    assert!(read(&pin).is_err());
    Ok(())
}

#[test]
fn v3_replaces_the_e1001_producer_and_no_other() -> Result<()> {
    let (_, _, cfg, active) = configs()?;
    let mut grant = active.clone();
    grant.exclusive.insert(E1002);
    grant.source_revision = "c".repeat(40);
    let prior = &cfg.replay.nodes[&NEXT];
    let node = replay::Bound {
        path: "/e1002".into(),
        sha256: sha("e1002"),
    };
    replacement(E1002, &active, &grant, prior, &node)?;
    for n in [FIRST, E1002 + 1] {
        assert!(replacement(n, &active, &grant, prior, &node).is_err());
    }
    assert!(replacement(E1002, &active, &active, prior, &node).is_err());
    for same in [
        replay::Bound {
            path: prior.path.clone(),
            ..node.clone()
        },
        replay::Bound {
            sha256: prior.sha256.clone(),
            ..node.clone()
        },
    ] {
        assert!(replacement(E1002, &active, &grant, prior, &same).is_err());
    }
    Ok(())
}

fn loader_log() -> String {
    let mut log = String::from("\nrunning 6 tests\n");
    for test in LOADER_TESTS {
        log.push_str(&format!("test {test} ... ok\n"));
    }
    log.push_str("\ntest result: ok. 6 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s\n\n");
    log
}

fn node_log() -> String {
    let mut log = String::from("\nrunning 10 tests\n");
    log.push_str("test live_rooted::manifest::rooted_test::directory_loader_child ... ignored, invoked in a child by the full archive test\n");
    log.push_str("test live_rooted::manifest::rooted_test::full_archive_restores_rooted_bank_and_rejects_inconsistent_fields ... \nrunning 1 test\n");
    log.push_str("test live_rooted::manifest::rooted_test::directory_loader_child ... ok\n");
    log.push_str("\ntest result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 9 filtered out; finished in 0.01s\n\nok\n");
    for test in &SELECTORS[1..] {
        log.push_str(&format!(
            "test live_rooted::{} ... ok\n",
            test.replace("e1001", "e1002")
        ));
    }
    log.push_str("\ntest result: ok. 9 passed; 0 failed; 1 ignored; 0 measured; 0 filtered out; finished in 0.77s\n\n");
    log
}

#[test]
fn v3_requires_both_complete_suites_with_exact_test_names() -> Result<()> {
    let loader = loader_log();
    loader_transcript(loader.as_bytes())?;
    for name in LOADER_TESTS {
        assert!(loader_transcript(loader.replace(name, "extra").as_bytes()).is_err());
    }
    for bad in [
        loader.replace("running 6 tests", "running 7 tests"),
        loader.replace(LOADER_TESTS[0], LOADER_TESTS[1]),
        loader.replace(" ... ok", " ... ignored"),
        loader.replace("6 passed", "5 passed"),
        loader.replace("0 failed", "1 failed"),
        loader.replace("0 filtered", "1 filtered"),
        loader.repeat(2),
        format!("{loader}changed"),
    ] {
        assert!(loader_transcript(bad.as_bytes()).is_err());
    }
    let node = node_log();
    node_transcript(node.as_bytes(), E1002)?;
    assert!(transcript(node.as_bytes()).is_err());
    assert!(node_transcript(log().as_bytes(), E1002).is_err());
    for name in SELECTORS {
        let bad = node.replace(&name.replace("e1001", "e1002"), "foreign");
        assert!(node_transcript(bad.as_bytes(), E1002).is_err(), "{name}");
    }
    for bad in [
        node.replace("running 10 tests", "running 9 tests"),
        node.replace("9 passed", "8 passed"),
        node.replace("9 filtered", "8 filtered"),
        node.replace("0 filtered", "1 filtered"),
        node.replace("0 failed", "1 failed"),
        node.replace(" ... ok", " ... FAILED"),
        node.repeat(2),
        format!("{node}changed"),
    ] {
        assert!(node_transcript(bad.as_bytes(), E1002).is_err());
    }
    Ok(())
}

#[test]
fn v3_checks_prior_root_and_independent_loader_evidence() -> Result<()> {
    exercise_v3(None)
}

#[test]
#[ignore = "requires the E1002 node and standalone loader stdout and private Proof overlay lock"]
fn real_e1002_transcripts_and_overlay_in_a_synthetic_enrollment() -> Result<()> {
    let lock = fs::read(std::env::var("E1002_TEST_OVERLAY_LOCK")?)?;
    let node = fs::read(std::env::var("E1002_TEST_NODE_LOG")?)?;
    let loader = fs::read(std::env::var("E1002_TEST_LOADER_LOG")?)?;
    exercise_v3(Some((&lock, &node, &loader)))
}

fn exercise_v3(real: Option<(&[u8], &[u8], &[u8])>) -> Result<()> {
    let t = tempfile::tempdir()?;
    let d = t.path();
    let (first, mut prior, mut grant) = inputs(d)?;
    let different = prior.clone();
    // Recompute the prior manifest, including the exact terminal object.
    let mut previous: Value = serde_json::from_slice(&fs::read(&prior.manifest)?)?;
    let m = &mut previous["manifest"];
    let uri = format!(
        "gs://mainnet-beta-ledger-us-ny5/{SLOT_1002}/snapshot-{SLOT_1002}-{HASH_1002}.tar.zst"
    );
    m["verification_cohorts"][0]["root_checkpoints"][0] = json!({
        "slot":SLOT_1002,"anchor_slot":SLOT_1002,"source":"root","accounts_hash":HASH_1002,
        "generation":1784222594075132u64,"size":108524744355u64,"uri":uri,
        "versioned_uri":format!("{uri}#1784222594075132"),"crc32c":"AQIDBA==",
        "md5_hash":null,"extension":".tar.zst"
    });
    m.sort_all_objects();
    prior.manifest_fingerprint = format!("sha256:{}", sha(serde_json::to_vec(m)?));
    previous["manifest_fingerprint"] = json!(prior.manifest_fingerprint);
    prior.manifest = save(d, "previous", &previous)?.path;
    // This unit exercises the fields of the already selected E1002 plan.
    // Selection of the actual E1002 report remains a separate input check.
    let mut plan = prior.clone();
    plan.epoch = E1002;
    plan.snapshot = prior.last_agave_root()?;
    plan.manifest = d.join("current");
    plan.manifest_fingerprint = MANIFEST_1002.to_owned();
    plan.node = replay::Bound {
        path: "/e1002".into(),
        sha256: sha("e1002"),
    };
    plan.worker = plan.node.clone();
    plan.reader = Some(replay::Bound {
        path: "/reader-1002".into(),
        sha256: sha("reader-1002"),
    });
    grant.source_revision = "c".repeat(40);
    grant.exclusive.insert(E1002);
    let revision = &grant.source_revision;
    let mut edge = edges(d, E1002, 10, 4)?;
    let hash = sha("e1002 provenance");
    edge["provenance_sha256"] = json!(hash);
    let mut metadata = json!(plan.snapshot);
    metadata["storage_url"] = json!(plan.snapshot.uri());
    let mut recipe = json!({"schema":"tip-provenance-v1","epoch":1002,"node_version":"0.9.0",
        "genesis_hash":"5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d",
        "build_revision":revision,"build_rustc":RUSTC,"build_target":"x86_64-unknown-linux-gnu",
        "origin":{"kind":"car-rooted-e1002","slot":SLOT_1002,"snapshot_hash":HASH_1002}});
    let write = |name: &str, bytes: &[u8]| -> Result<r2::Bound> {
        let path = d.join(name);
        publish(&path, bytes)?;
        Ok(r2::Bound {
            path,
            sha256: sha(bytes),
        })
    };
    let node = node_log();
    let loader = loader_log();
    let (lock, unit, standalone) =
        real.unwrap_or((b"stand-in", node.as_bytes(), loader.as_bytes()));
    let lock = write("overlay", lock)?;
    let q = json!({"schema":"generation-supervisor-e1002-producer-v1","source_revision":revision,
        "node_sha256":plan.node.sha256,"epoch":E1002,"manifest_fingerprint":plan.manifest_fingerprint,
        "generation_profile":format!("jetstreamer-node/0.9.0/{ROUTE_1002}@{revision}"),
        "reader_plan_sha256":plan.reader.as_ref().unwrap().sha256,
        "bootstrap":plan.snapshot,"metadata":save(d,"sdk",&metadata)?,"overlay_lock":lock,
        "transcript":write("unit",unit)?,"loader_transcript":write("standalone",standalone)?,
        "provenance_sha256":hash,"provenance_input":save(d,"input",&recipe)?,
        "provenance_output":write("output",format!("{hash}\n").as_bytes())?,
        "exit":0,"physically_drained":true,"production":false});
    let pin = save(d, "v3", &q)?;
    let read = |p: &r2::Bound| enrollment(p, &prior, &plan, &grant, &edge);
    assert_eq!(read(&pin)?, lock.sha256);
    if real.is_some() {
        verify(&pin, &prior, &plan, &grant, &edge)?;
    } else {
        assert!(
            verify(&pin, &prior, &plan, &grant, &edge)
                .unwrap_err()
                .to_string()
                .contains("overlay lock")
        );
    }
    for prev in [first, different, plan.clone()] {
        assert!(enrollment(&pin, &prev, &plan, &grant, &edge).is_err());
    }
    assert!(enrollment(&pin, &plan, &prior, &grant, &edge).is_err());
    let mut wrong_plan = plan.clone();
    wrong_plan.manifest_fingerprint = format!("sha256:{}", sha("another manifest"));
    let mut wrong_q = q.clone();
    wrong_q["manifest_fingerprint"] = json!(wrong_plan.manifest_fingerprint);
    assert!(
        enrollment(
            &save(d, "wrong-manifest", &wrong_q)?,
            &prior,
            &wrong_plan,
            &grant,
            &edge
        )
        .is_err()
    );
    let mut bad = q.clone();
    bad.as_object_mut().unwrap().remove("loader_transcript");
    assert!(read(&save(d, "missing-loader", &bad)?).is_err());
    bad["loader_transcript"] = q["transcript"].clone();
    bad["transcript"] = q["loader_transcript"].clone();
    assert!(read(&save(d, "swapped", &bad)?).is_err());
    recipe["origin"]["kind"] = json!("car-rooted-e1001");
    metadata["generation"] = json!("1784222594075133");
    for (field, value) in [
        ("schema", json!("generation-supervisor-e1001-producer-v1")),
        ("epoch", json!(1001)),
        ("loader_transcript", Value::Null),
        ("loader_transcript", q["transcript"].clone()),
        (
            "loader_transcript",
            json!(write(
                "filtered",
                loader.replace("0 filtered", "1 filtered").as_bytes()
            )?),
        ),
        ("transcript", json!(write("old-log", log().as_bytes())?)),
        ("metadata", json!(save(d, "changed-sdk", &metadata)?)),
        (
            "provenance_input",
            json!(save(d, "changed-recipe", &recipe)?),
        ),
        (
            "generation_profile",
            json!(format!("jetstreamer-node/0.9.0/{ROUTE}@{revision}")),
        ),
    ] {
        let mut bad = q.clone();
        bad[field] = value;
        assert!(
            read(&save(d, &Uuid::new_v4().to_string(), &bad)?).is_err(),
            "{field}"
        );
    }
    fs::remove_file(d.join("standalone"))?;
    assert!(read(&pin).is_err());
    Ok(())
}
