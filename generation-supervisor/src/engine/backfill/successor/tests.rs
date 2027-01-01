use super::super::tests::{configs, edges, edges_at_heights, save};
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
    for (field, tests) in [
        ("vote_transcript", VOTE_TESTS.as_slice()),
        ("rewards_transcript", REWARDS_TESTS.as_slice()),
        ("admission_transcript", ADMISSION_TESTS.as_slice()),
        ("ltds_transcript", LTDS_TESTS.as_slice()),
    ] {
        changed(field, json!(write(field, suite_log(tests).as_bytes())?))?;
        changed(field, Value::Null)?;
    }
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

#[test]
fn v4_replaces_only_the_terminal_e1002_image() -> Result<()> {
    let (_, _, _, mut active) = configs()?;
    let prior = replay::Bound {
        path: "/e1002".into(),
        sha256: sha("e1002"),
    };
    let node = replay::Bound {
        path: "/e1003".into(),
        sha256: sha("e1003"),
    };
    let mut grant = active.clone();
    grant.source_revision = "d".repeat(40);
    grant.exclusive.extend([E1002, E1003]);
    let check = |release: &Release, replacement_node: &replay::Bound| {
        replacement(E1003, release, &grant, &prior, replacement_node)
    };
    assert!(check(&active, &node).is_err());
    active.exclusive.insert(E1002);
    check(&active, &node)?;
    assert!(
        check(
            &active,
            &replay::Bound {
                path: prior.path.clone(),
                ..node.clone()
            }
        )
        .is_err()
    );
    assert!(
        check(
            &active,
            &replay::Bound {
                sha256: prior.sha256.clone(),
                ..node.clone()
            }
        )
        .is_err()
    );
    assert!(replacement(E1003, &active, &active, &prior, &node).is_err());
    active.exclusive.insert(E1003);
    assert!(check(&active, &node).is_err());
    assert!(replacement(E1003 + 1, &active, &grant, &prior, &node).is_err());
    Ok(())
}

#[test]
fn v5_requires_exclusive_e1004_with_a_new_producer_after_e1003() -> Result<()> {
    let (_, _, _, mut active) = configs()?;
    active.exclusive.extend([E1002, E1003]);
    let mut grant = active.clone();
    grant.source_revision = "e".repeat(40);
    grant.exclusive.insert(E1004);
    let prior = replay::Bound {
        path: "/e1003".into(),
        sha256: sha("e1003"),
    };
    let node = replay::Bound {
        path: "/e1004".into(),
        sha256: sha("e1004"),
    };
    replacement(E1004, &active, &grant, &prior, &node)?;
    for stale in [
        replay::Bound {
            path: prior.path.clone(),
            ..node.clone()
        },
        replay::Bound {
            sha256: prior.sha256.clone(),
            ..node.clone()
        },
    ] {
        assert!(replacement(E1004, &active, &grant, &prior, &stale).is_err());
    }
    let mut bad = grant.clone();
    bad.source_revision.clone_from(&active.source_revision);
    assert!(replacement(E1004, &active, &bad, &prior, &node).is_err());
    bad = grant.clone();
    bad.exclusive.remove(&E1004);
    assert!(replacement(E1004, &active, &bad, &prior, &node).is_err());
    for last in [E1002, E1004] {
        let mut wrong = active.clone();
        wrong.exclusive = (FIRST..=last).collect();
        assert!(replacement(E1004, &wrong, &grant, &prior, &node).is_err());
    }
    let mut later = grant.clone();
    later.source_revision = "f".repeat(40);
    later.exclusive.insert(E1005);
    // E1004's approved producer cannot become E1005's producer.
    assert!(replacement(E1005, &grant, &later, &node, &node).is_err());
    replacement(
        E1005,
        &grant,
        &later,
        &node,
        &replay::Bound {
            path: "/e1005".into(),
            sha256: sha("e1005"),
        },
    )?;
    Ok(())
}

#[test]
fn v5_e1005_requires_an_unbroken_assignment_and_a_new_producer_after_e1004() -> Result<()> {
    check_v5_assignment(E1005)
}

#[test]
fn v5_e1006_requires_an_unbroken_assignment_and_a_new_producer_after_e1005() -> Result<()> {
    check_v5_assignment(E1006)
}

#[test]
fn v5_e1007_requires_an_unbroken_assignment_and_a_new_producer_after_e1006() -> Result<()> {
    check_v5_assignment(E1007)
}

#[test]
fn v5_e1008_requires_an_unbroken_assignment_and_a_new_producer_after_e1007() -> Result<()> {
    check_v5_assignment(E1008)
}

#[test]
fn v5_e1009_requires_an_unbroken_assignment_and_a_new_producer_after_e1008() -> Result<()> {
    check_v5_assignment(E1009)
}

fn check_v5_assignment(n: u64) -> Result<()> {
    let (_, _, _, mut active) = configs()?;
    active.exclusive.extend(E1002..n);
    let mut grant = active.clone();
    grant.exclusive.insert(n);
    grant.source_revision = "f".repeat(40);
    let producer = |epoch| replay::Bound {
        path: format!("/e{epoch}").into(),
        sha256: sha(format!("e{epoch}")),
    };
    let prior = producer(n - 1);
    let node = producer(n);
    let check = |old: &Release, new: &Release, image: &replay::Bound| {
        replacement(n, old, new, &prior, image)
    };
    check(&active, &grant, &node)?;
    for absent in FIRST..=n {
        let mut incomplete = grant.clone();
        incomplete.exclusive.remove(&absent);
        assert!(
            check(&active, &incomplete, &node).is_err(),
            "grant E{absent}"
        );
        if absent < n {
            let mut incomplete = active.clone();
            incomplete.exclusive.remove(&absent);
            assert!(
                check(&incomplete, &grant, &node).is_err(),
                "active E{absent}"
            );
        }
    }
    for extra in [FIRST - 1, n + 1] {
        let mut overbroad = grant.clone();
        overbroad.exclusive.insert(extra);
        assert!(check(&active, &overbroad, &node).is_err());
    }
    for extra in [FIRST - 1, n] {
        let mut overbroad = active.clone();
        overbroad.exclusive.insert(extra);
        assert!(check(&overbroad, &grant, &node).is_err());
    }
    let mut later = grant.clone();
    later.exclusive.insert(n + 1);
    later.source_revision = "b".repeat(40);
    if n < E1009 {
        replacement(n + 1, &grant, &later, &node, &producer(n + 1))?;
    } else {
        assert!(replacement(1010, &grant, &later, &node, &producer(1010)).is_err());
    }
    for revision in [active.source_revision.clone(), "0".repeat(40)] {
        let mut bad = grant.clone();
        bad.source_revision = revision;
        assert!(check(&active, &bad, &node).is_err());
    }
    let mut reused = node.clone();
    reused.path.clone_from(&prior.path);
    assert!(check(&active, &grant, &reused).is_err());
    for digest in [prior.sha256.clone(), "0".repeat(64), String::new()] {
        let mut bad = node.clone();
        bad.sha256 = digest;
        assert!(check(&active, &grant, &bad).is_err());
    }
    Ok(())
}

fn suite_log(tests: &[&str]) -> String {
    let count = tests.len();
    let mut log = format!("\nrunning {count} tests\n");
    for test in tests {
        log.push_str(&format!("test {test} ... ok\n"));
    }
    log.push_str(&format!("\ntest result: ok. {count} passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s\n\n"));
    log
}

fn extra_tests(epoch: u64) -> &'static [&'static str] {
    match epoch {
        E1004 => &[
            "manifest::successor::tests::e1004_refuses_pending_commission_or_new_features_on_the_frozen_parent",
        ],
        E1005 => &[
            "manifest::successor::tests::e1005_restore_accepts_absent_or_pending_request_only",
            "manifest::successor::tests::e1005_requires_exactly_one_canonical_request_on_the_frozen_parent",
        ],
        E1006 => &[
            "manifest::successor::tests::e1006_restore_accepts_absent_or_pending_request_only",
            "manifest::successor::tests::e1006_requires_exactly_one_canonical_request_on_the_frozen_parent",
        ],
        E1007 => &[
            "manifest::successor::tests::e1007_retains_admission_without_an_opening_activation",
            "manifest::successor::tests::e1007_requires_pending_ltds_at_the_frozen_terminal",
        ],
        E1008 => &[
            "manifest::successor::tests::e1008_restore_accepts_absent_or_pending_request_only",
            "manifest::successor::tests::e1008_requires_exactly_one_canonical_request_on_the_frozen_parent",
            "manifest::successor::tests::e1008_activates_ltds_and_requires_pending_block_limit_at_the_frozen_terminal",
        ],
        E1009 => &[
            "manifest::successor::tests::e1009_restore_accepts_absent_or_pending_request_only",
            "manifest::successor::tests::e1009_requires_exactly_one_canonical_request_on_the_frozen_parent",
            "manifest::successor::tests::e1009_checks_cost_limits_from_restore_through_the_frozen_terminal",
        ],
        _ => &[],
    }
}

fn node_log(epoch: u64) -> String {
    let passed = SELECTORS.len() + extra_tests(epoch).len();
    let mut log = format!("\nrunning {} tests\n", passed + 1);
    log.push_str("test live_rooted::manifest::rooted_test::directory_loader_child ... ignored, invoked in a child by the full archive test\n");
    log.push_str("test live_rooted::manifest::rooted_test::full_archive_restores_rooted_bank_and_rejects_inconsistent_fields ... \nrunning 1 test\n");
    log.push_str("test live_rooted::manifest::rooted_test::directory_loader_child ... ok\n");
    log.push_str(&format!("\ntest result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; {passed} filtered out; finished in 0.01s\n\nok\n"));
    for test in &SELECTORS[1..] {
        log.push_str(&format!(
            "test live_rooted::{} ... ok\n",
            test.replace("e1001", &format!("e{epoch}"))
        ));
    }
    for test in extra_tests(epoch) {
        log.push_str(&format!("test live_rooted::{test} ... ok\n"));
    }
    log.push_str(&format!("\ntest result: ok. {passed} passed; 0 failed; 1 ignored; 0 measured; 0 filtered out; finished in 0.77s\n\n"));
    log
}

#[test]
fn v3_requires_both_complete_suites_with_exact_test_names() -> Result<()> {
    check_suite("loader", &LOADER_TESTS)?;
    check_node(E1002)
}

#[test]
fn v4_requires_the_activated_node_and_independent_vote_and_reward_suites() -> Result<()> {
    check_suite("vote", &VOTE_TESTS)?;
    check_suite("rewards", &REWARDS_TESTS)?;
    check_node(E1003)?;
    assert!(node_transcript(node_log(E1002).as_bytes(), E1003).is_err());
    assert!(node_transcript(node_log(E1003).as_bytes(), E1002).is_err());
    Ok(())
}

#[test]
fn v5_requires_the_frozen_parent_test_in_the_complete_e1004_node_suite() -> Result<()> {
    check_node(E1004)?;
    let current = node_log(E1004);
    let old = node_log(E1003);
    let relabeled = old.replace("e1003", "e1004");
    for bad in [
        old,
        relabeled,
        current.replace(FROZEN_PARENT, "other"),
        current.replace(
            FROZEN_PARENT,
            &format!("{FROZEN_PARENT} ... ok\ntest live_rooted::{FROZEN_PARENT}"),
        ),
        current.replace(
            &format!("{FROZEN_PARENT} ... ok"),
            &format!("{FROZEN_PARENT} ... ignored"),
        ),
    ] {
        assert!(node_transcript(bad.as_bytes(), E1004).is_err());
    }
    assert!(node_transcript(current.as_bytes(), E1003).is_err());
    Ok(())
}

#[test]
fn v5_e1005_requires_both_restore_and_frozen_parent_tests_even_on_relabeled_logs() -> Result<()> {
    check_node(E1005)?;
    let current = node_log(E1005);
    let old = node_log(E1004);
    let relabeled = old.replace("e1004", "e1005");
    assert!(node_transcript(old.as_bytes(), E1005).is_err());
    assert!(node_transcript(relabeled.as_bytes(), E1005).is_err());
    assert!(node_transcript(current.as_bytes(), E1004).is_err());
    for &test in extra_tests(E1005) {
        // Keep a consistent suite count, with just one of the required tests.
        let partial = relabeled.replace(&FROZEN_PARENT.replace("e1004", "e1005"), test);
        for bad in [
            partial,
            current.replace(test, FROZEN_PARENT),
            current.replace(test, &format!("{test} ... ok\ntest live_rooted::{test}")),
            current.replace(&format!("{test} ... ok"), &format!("{test} ... ignored")),
        ] {
            assert!(node_transcript(bad.as_bytes(), E1005).is_err(), "{test}");
        }
    }
    Ok(())
}

#[test]
fn v5_e1006_requires_restore_frozen_parent_and_independent_admission_tests() -> Result<()> {
    check_node(E1006)?;
    let current = node_log(E1006);
    assert!(node_transcript(node_log(E1005).as_bytes(), E1006).is_err());
    assert!(node_transcript(current.as_bytes(), E1005).is_err());
    assert!(node_transcript(node_log(E1007).as_bytes(), E1006).is_err());
    assert!(node_transcript(current.replace("e1006", "e1007").as_bytes(), E1007).is_err());
    for &test in extra_tests(E1006) {
        for bad in [
            current.replace(test, &test.replace("e1006", "e1005")),
            current.replace(test, &format!("{test} ... ok\ntest live_rooted::{test}")),
            current.replace(&format!("{test} ... ok"), &format!("{test} ... ignored")),
        ] {
            assert!(node_transcript(bad.as_bytes(), E1006).is_err(), "{test}");
        }
    }
    let admission = [
        "pending_admission_filters_points_and_payouts_but_keeps_the_live_cache",
        "admission_uses_bank_rent_inclusively_and_requires_nonzero_stake",
        "an_overflowing_tie_can_exclude_every_vote_account",
    ];
    standalone_transcript(
        suite_log(&admission).as_bytes(),
        "admission",
        &ADMISSION_TESTS,
    )?;
    check_suite("admission", &ADMISSION_TESTS)
}

#[test]
fn v5_e1007_requires_retained_admission_and_pending_ltds_at_the_frozen_terminal() -> Result<()> {
    check_node(E1007)?;
    let current = node_log(E1007);
    let prior = node_log(E1006);
    assert!(node_transcript(prior.as_bytes(), E1007).is_err());
    assert!(node_transcript(current.replace("e1007", "e1006").as_bytes(), E1006).is_err());
    assert!(node_transcript(current.replace("e1007", "e1008").as_bytes(), 1008).is_err());
    for (&test, &old) in extra_tests(E1007).iter().zip(extra_tests(E1006)) {
        // Even a full suite with the same count cannot substitute E1006's opening checks.
        for bad in [
            current.replace(test, &old.replace("e1006", "e1007")),
            current.replace(test, &format!("{test} ... ok\ntest live_rooted::{test}")),
            current.replace(&format!("{test} ... ok"), &format!("{test} ... ignored")),
        ] {
            assert!(node_transcript(bad.as_bytes(), E1007).is_err(), "{test}");
        }
    }
    Ok(())
}

#[test]
fn v5_e1008_requires_ltds_activation_and_the_next_block_limit_request() -> Result<()> {
    check_node(E1008)?;
    check_suite("LTDS", &LTDS_TESTS)?;
    let current = node_log(E1008);
    for n in [E1006, E1007] {
        let relabeled = node_log(n).replace(&format!("e{n}"), "e1008");
        assert!(node_transcript(relabeled.as_bytes(), E1008).is_err());
    }
    for &test in extra_tests(E1008) {
        for bad in [
            current.replace(test, "unrelated_test"),
            current.replace(test, &format!("{test} ... ok\ntest live_rooted::{test}")),
            current.replace(&format!("{test} ... ok"), &format!("{test} ... ignored")),
        ] {
            assert!(node_transcript(bad.as_bytes(), E1008).is_err(), "{test}");
        }
    }
    assert!(node_transcript(current.replace("e1008", "e1009").as_bytes(), 1009).is_err());
    Ok(())
}

#[test]
fn v5_e1009_requires_block_limit_checks_through_the_frozen_terminal() -> Result<()> {
    check_node(E1009)?;
    let current = node_log(E1009);
    // E1008 has the same number of selectors and the same first two checks.
    let old = node_log(E1008).replace("e1008", "e1009");
    assert!(node_transcript(old.as_bytes(), E1009).is_err());
    assert!(node_transcript(current.replace("e1009", "e1008").as_bytes(), E1008).is_err());
    assert!(node_transcript(current.replace("e1009", "e1010").as_bytes(), 1010).is_err());
    for &test in extra_tests(E1009) {
        for bad in [
            current.replace(test, "unrelated_test"),
            current.replace(test, &format!("{test} ... ok\ntest live_rooted::{test}")),
            current.replace(&format!("{test} ... ok"), &format!("{test} ... ignored")),
        ] {
            assert!(node_transcript(bad.as_bytes(), E1009).is_err(), "{test}");
        }
    }
    Ok(())
}

fn check_suite(name: &str, tests: &[&str]) -> Result<()> {
    let log = suite_log(tests);
    let check = |s: &str| standalone_transcript(s.as_bytes(), name, tests);
    check(&log)?;
    for test in tests {
        assert!(check(&log.replace(*test, "extra")).is_err(), "{test}");
    }
    for bad in [
        log.replace("running ", "running 1"),
        log.replace(tests[0], tests[1]),
        log.replace(" ... ok", " ... ignored"),
        log.replace(" ... ok", " ... FAILED"),
        log.replace(&format!("{} passed", tests.len()), "0 passed"),
        log.replace("0 failed", "1 failed"),
        log.replace("0 ignored", "1 ignored"),
        log.replace("0 filtered", "1 filtered"),
        log.repeat(2),
        format!("{log}changed"),
    ] {
        assert!(check(&bad).is_err(), "{name}");
    }
    Ok(())
}

fn check_node(epoch: u64) -> Result<()> {
    let node = node_log(epoch);
    node_transcript(node.as_bytes(), epoch)?;
    assert!(transcript(node.as_bytes()).is_err());
    assert!(node_transcript(log().as_bytes(), epoch).is_err());
    for name in SELECTORS {
        let bad = node.replace(&name.replace("e1001", &format!("e{epoch}")), "foreign");
        assert!(node_transcript(bad.as_bytes(), epoch).is_err(), "{name}");
    }
    let passed = SELECTORS.len() + extra_tests(epoch).len();
    for bad in [
        node.replace(&format!("running {} tests", passed + 1), "running 9 tests"),
        node.replace(&format!("{passed} passed"), "8 passed"),
        node.replace(&format!("{passed} filtered"), "8 filtered"),
        node.replace("0 filtered", "1 filtered"),
        node.replace("0 failed", "1 failed"),
        node.replace(" ... ok", " ... FAILED"),
        node.repeat(2),
        format!("{node}changed"),
    ] {
        assert!(node_transcript(bad.as_bytes(), epoch).is_err());
    }
    Ok(())
}

#[test]
fn v3_checks_prior_root_and_independent_loader_evidence() -> Result<()> {
    exercise_later(E1002, false)
}

#[test]
#[ignore = "requires the E1002 node and standalone loader stdout and private Proof overlay lock"]
fn real_e1002_transcripts_and_overlay_in_a_synthetic_enrollment() -> Result<()> {
    exercise_later(E1002, true)
}

#[test]
fn v4_checks_the_e1002_terminal_root_and_all_four_transcripts() -> Result<()> {
    exercise_later(E1003, false)
}

#[test]
#[ignore = "requires the E1003 node, loader, vote and rewards stdout and private Proof overlay lock"]
fn real_e1003_transcripts_and_overlay_in_a_synthetic_enrollment() -> Result<()> {
    exercise_later(E1003, true)
}

#[test]
fn v5_checks_the_e1003_terminal_root_and_all_four_transcripts() -> Result<()> {
    exercise_later(E1004, false)
}

#[test]
#[ignore = "requires the E1004 node, loader, vote and rewards stdout and private Proof overlay lock"]
fn real_e1004_transcripts_and_overlay_in_a_synthetic_enrollment() -> Result<()> {
    exercise_later(E1004, true)
}

#[test]
fn v5_e1005_checks_the_e1004_terminal_root_and_all_four_transcripts() -> Result<()> {
    exercise_later(E1005, false)
}

#[test]
#[ignore = "requires the E1005 node, loader, vote and rewards stdout and private Proof overlay lock"]
fn real_e1005_transcripts_and_overlay_in_a_synthetic_enrollment() -> Result<()> {
    exercise_later(E1005, true)
}

#[test]
fn v5_e1006_checks_the_e1005_terminal_root_and_all_five_transcripts() -> Result<()> {
    exercise_later(E1006, false)
}

#[test]
#[ignore = "requires E1006 node, loader, vote, rewards and admission stdout and private Proof overlay lock"]
fn real_e1006_transcripts_and_overlay_in_a_synthetic_enrollment() -> Result<()> {
    exercise_later(E1006, true)
}

#[test]
fn v5_e1007_checks_the_e1006_terminal_root_and_all_five_transcripts() -> Result<()> {
    exercise_later(E1007, false)
}

#[test]
#[ignore = "requires E1007 node, loader, vote, rewards and admission stdout and private Proof overlay lock"]
fn real_e1007_transcripts_and_overlay_in_a_synthetic_enrollment() -> Result<()> {
    exercise_later(E1007, true)
}

#[test]
fn v5_e1008_checks_the_e1007_terminal_root_and_all_six_transcripts() -> Result<()> {
    exercise_later(E1008, false)
}

#[test]
#[ignore = "requires E1008 node, loader, vote, rewards, admission and LTDS stdout and private Proof overlay lock"]
fn real_e1008_transcripts_and_overlay_in_a_synthetic_enrollment() -> Result<()> {
    exercise_later(E1008, true)
}

#[test]
fn v5_e1009_checks_the_e1008_terminal_root_and_all_six_transcripts() -> Result<()> {
    exercise_later(E1009, false)
}

#[test]
#[ignore = "requires E1009 node, loader, vote, rewards, admission and LTDS stdout and private Proof overlay lock"]
fn real_e1009_transcripts_and_overlay_in_a_synthetic_enrollment() -> Result<()> {
    exercise_later(E1009, true)
}

fn exercise_later(n: u64, real: bool) -> Result<()> {
    let t = tempfile::tempdir()?;
    let d = t.path();
    let (first, mut prior, mut grant) = inputs(d)?;
    let different = prior.clone();
    let (slot, accounts_hash, generation, size, manifest, route) = match n {
        E1002 => (
            SLOT_1002,
            HASH_1002,
            1784222594075132u64,
            108524744355u64,
            MANIFEST_1002,
            ROUTE_1002,
        ),
        E1003 => (
            433_284_232,
            "N63s7D2MsJPEc3s8uPwDGBLEjRBZ1yor9yZs3jDhBYb",
            1784401069322364,
            108284812129,
            MANIFEST_1003,
            ROUTE_1003,
        ),
        E1004 => (
            433_688_166,
            "2YatncGhiVfcAAVCit2z1svuVNwtMg3Uidv2Ghs3bxsS",
            1784581536008652,
            107786131830,
            "sha256:16fc9871c5a20926532d17fd280da4da065a0caee60c509a13b52f35aeacc2d0",
            "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1004",
        ),
        E1005 => (
            434_139_094,
            "2wzAaD5PwdPLyF3tkyL9nuXtYzLViieuKVKhQ88qcUr8",
            1784765304668982,
            107948746293,
            "sha256:7e405d49e6a165e9b6149114d757bdcd6ef7ba0efcee907da19c99414ab9f474",
            "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1005",
        ),
        E1006 => (
            434_589_727,
            "2CPgW8WVvh1ERHgaJ6QcJBVgwWGu2LbdH8RrGHCkqPov",
            1784945508367231,
            108069852306,
            "sha256:c3330d1139f4fb5e3b0dbdb196c7cce05a705cb5849017b0d3c48e4c6a950041",
            "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1006",
        ),
        E1007 => (
            434_990_666,
            "GfUXitjjD1Mm8C4s6r2b59f1etRZyTbLqKfjzEw8wjmh",
            1785128434331578,
            108201030476,
            "sha256:a6b4f4a80494073f96865cc15d77f31172e3bd8ed5c240b1fd8de8874c9ceeb7",
            "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1007",
        ),
        E1008 => (
            435_441_013,
            "6Tcrey6oFxDpH16v8w9GCH9kAbqwC8erKPpPv3XzMwku",
            1785310206786031,
            108317951967,
            "sha256:1fb508b35f7a07f68c04ec6f3f8fd64ad6f52580f9d638f9bd8fbd3ca5001779",
            "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1008",
        ),
        E1009 => (
            435_841_528,
            "HzQEGE39ndnbfD9vqrd6vnXn9GoSPpHdnWM8eHmRmiNr",
            1785493349213869,
            108485662072,
            "sha256:7cca75a1832745addc34452642911555f7a734e19ee29385e1f88e5248189244",
            "old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1009",
        ),
        _ => unreachable!(),
    };
    // Recompute the prior manifest, including the exact terminal object.
    let mut previous: Value = serde_json::from_slice(&fs::read(&prior.manifest)?)?;
    let m = &mut previous["manifest"];
    let object = |slot: u64, hash: &str, generation: u64, size: u64| {
        let uri = format!("gs://mainnet-beta-ledger-us-ny5/{slot}/snapshot-{slot}-{hash}.tar.zst");
        json!({
            "slot":slot,"anchor_slot":slot,"source":"root","accounts_hash":hash,
            "generation":generation,"size":size,"uri":uri,
            "versioned_uri":format!("{uri}#{generation}"),"crc32c":"AQIDBA==",
            "md5_hash":null,"extension":".tar.zst"
        })
    };
    if n >= E1003 {
        let (root, hash, version, bytes) = match n {
            E1003 => (SLOT_1002, HASH_1002, 1784222594075132, 108524744355),
            E1004 => (SLOT_1003, HASH_1003, 1784401069322364, 108284812129),
            E1005 => (SLOT_1004, HASH_1004, 1784581536008652, 107786131830),
            E1006 => (SLOT_1005, HASH_1005, 1784765304668982, 107948746293),
            E1007 => (SLOT_1006, HASH_1006, 1784945508367231, 108069852306),
            E1008 => (SLOT_1007, HASH_1007, 1785128434331578, 108201030476),
            E1009 => (SLOT_1008, HASH_1008, 1785310206786031, 108317951967),
            _ => unreachable!(),
        };
        prior.epoch = n - 1;
        prior.node = replay::Bound {
            path: format!("/e{}", prior.epoch).into(),
            sha256: sha(format!("e{}", prior.epoch)),
        };
        prior.worker = prior.node.clone();
        prior.snapshot.name = format!("{root}/snapshot-{root}-{hash}.tar.zst");
        prior.snapshot.generation = version.to_string();
        prior.snapshot.size = bytes;
        for field in ["first_epoch", "last_epoch"] {
            m[field] = json!(prior.epoch);
            m["verification_cohorts"][0][field] = json!(prior.epoch);
        }
        m["verification_cohorts"][0]["bootstrap"] = object(root, hash, version, bytes);
    }
    m["verification_cohorts"][0]["root_checkpoints"][0] =
        object(slot, accounts_hash, generation, size);
    m.sort_all_objects();
    prior.manifest_fingerprint = format!("sha256:{}", sha(serde_json::to_vec(m)?));
    previous["manifest_fingerprint"] = json!(prior.manifest_fingerprint);
    prior.manifest = save(d, "previous", &previous)?.path;
    // Selection of the current manifest is an independent input check.
    let mut plan = prior.clone();
    plan.epoch = n;
    plan.snapshot = prior.last_agave_root()?;
    plan.manifest = d.join("current");
    plan.manifest_fingerprint = manifest.to_owned();
    plan.node = replay::Bound {
        path: format!("/e{n}").into(),
        sha256: sha(format!("e{n}")),
    };
    plan.worker = plan.node.clone();
    plan.reader = Some(replay::Bound {
        path: format!("/reader-{n}").into(),
        sha256: sha(format!("reader-{n}")),
    });
    grant.source_revision = "c".repeat(40);
    grant.exclusive.extend(E1002..=n);
    let revision = &grant.source_revision;
    let expected_heights = match n {
        E1007 => Some([413_083_304, 413_514_974]),
        E1008 => Some([413_514_974, 413_946_422]),
        E1009 => Some([413_946_422, 414_376_871]),
        _ => None,
    };
    let mut edge = if let Some(heights) = expected_heights {
        edges_at_heights(d, n, 10, 4, heights)?
    } else {
        edges(d, n, 10, 4)?
    };
    let hash = sha(format!("e{n} provenance"));
    edge["provenance_sha256"] = json!(hash);
    let mut metadata = json!(plan.snapshot);
    metadata["storage_url"] = json!(plan.snapshot.uri());
    let mut recipe = json!({"schema":"tip-provenance-v1","epoch":n,"node_version":"0.9.0",
        "genesis_hash":"5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d",
        "build_revision":revision,"build_rustc":RUSTC,"build_target":"x86_64-unknown-linux-gnu",
        "origin":{"kind":format!("car-rooted-e{n}"),"slot":slot,"snapshot_hash":accounts_hash}});
    let write = |name: &str, bytes: &[u8]| -> Result<r2::Bound> {
        let path = d.join(name);
        publish(&path, bytes)?;
        Ok(r2::Bound {
            path,
            sha256: sha(bytes),
        })
    };
    let receipt = |name: &str, env: &str, fallback: &str| -> Result<r2::Bound> {
        if real {
            let file = std::env::var(format!("E{n}_TEST_{env}"))?;
            write(name, &fs::read(file)?)
        } else {
            write(name, fallback.as_bytes())
        }
    };
    let loader = suite_log(&LOADER_TESTS);
    let lock = receipt("overlay", "OVERLAY_LOCK", "stand-in")?;
    let mut q = json!({"schema":format!("generation-supervisor-e{n}-producer-v1"),"source_revision":revision,
        "node_sha256":plan.node.sha256,"epoch":n,"manifest_fingerprint":plan.manifest_fingerprint,
        "generation_profile":format!("jetstreamer-node/0.9.0/{route}@{revision}"),
        "reader_plan_sha256":plan.reader.as_ref().unwrap().sha256,
        "bootstrap":plan.snapshot,"metadata":save(d,"sdk",&metadata)?,"overlay_lock":lock,
        "transcript":receipt("unit","NODE_LOG",&node_log(n))?,
        "loader_transcript":receipt("standalone","LOADER_LOG",&loader)?,
        "provenance_sha256":hash,"provenance_input":save(d,"input",&recipe)?,
        "provenance_output":write("output",format!("{hash}\n").as_bytes())?,
        "exit":0,"physically_drained":true,"production":false});
    if n >= E1003 {
        q["vote_transcript"] = json!(receipt("vote", "VOTE_LOG", &suite_log(&VOTE_TESTS))?);
        q["rewards_transcript"] = json!(receipt(
            "rewards",
            "REWARDS_LOG",
            &suite_log(&REWARDS_TESTS)
        )?);
    }
    if n >= E1006 {
        q["admission_transcript"] = json!(receipt(
            "admission",
            "ADMISSION_LOG",
            &suite_log(&ADMISSION_TESTS)
        )?);
    }
    if n >= E1008 {
        q["ltds_transcript"] = json!(receipt("ltds", "LTDS_LOG", &suite_log(&LTDS_TESTS))?);
    }
    let pin = save(d, "approval", &q)?;
    let read = |p: &r2::Bound| enrollment(p, &prior, &plan, &grant, &edge);
    assert_eq!(read(&pin)?, lock.sha256);
    if let Some([a, b]) = expected_heights {
        // Both links remain internally valid even when the pair is shifted together.
        for heights in [[a + 1, b], [a, b + 1], [a + 1, b + 1]] {
            let other = tempfile::tempdir()?;
            let mut shifted = edges_at_heights(other.path(), n, 10, 4, heights)?;
            shifted["provenance_sha256"] = edge["provenance_sha256"].clone();
            let err = enrollment(&pin, &prior, &plan, &grant, &shifted).unwrap_err();
            assert!(err.to_string().contains("finalized block heights"));
        }
    }
    if real {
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
    if n >= E1004 {
        let mut unassigned = grant.clone();
        unassigned.exclusive.remove(&n);
        assert!(enrollment(&pin, &prior, &plan, &unassigned, &edge).is_err());
        let mut extended = plan.clone();
        extended.private_tail = Some(n + 1);
        assert!(enrollment(&pin, &prior, &extended, &grant, &edge).is_err());
        for node in [
            replay::Bound {
                path: plan.node.path.clone(),
                ..prior.node.clone()
            },
            replay::Bound {
                sha256: plan.node.sha256.clone(),
                ..prior.node.clone()
            },
        ] {
            let mut reused = prior.clone();
            reused.node = node;
            reused.worker = reused.node.clone();
            assert!(enrollment(&pin, &reused, &plan, &grant, &edge).is_err());
        }
    }
    if n >= E1006 {
        for absent in FIRST..n {
            let mut incomplete = grant.clone();
            incomplete.exclusive.remove(&absent);
            assert!(
                enrollment(&pin, &prior, &plan, &incomplete, &edge).is_err(),
                "missing E{absent}"
            );
        }
        for extra in [FIRST - 1, n + 1] {
            let mut overbroad = grant.clone();
            overbroad.exclusive.insert(extra);
            assert!(
                enrollment(&pin, &prior, &plan, &overbroad, &edge).is_err(),
                "extra E{extra}"
            );
        }
        // Preserve duplicate JSON fields in the raw approval bytes.
        let duplicate = format!(
            r#"{{"admission_transcript":{},{}"#,
            q["admission_transcript"],
            &q.to_string()[1..]
        );
        assert!(read(&write("duplicate-field", duplicate.as_bytes())?).is_err());
        // The admission log passes its own parser. It cannot double as another
        // receipt, even if the same bytes come from a separate path.
        let mut repeated = q.clone();
        repeated["overlay_lock"] = json!(write("other-lock", &fs::read(d.join("admission"))?)?);
        assert!(read(&save(d, "same-bytes", &repeated)?).is_err());
    }
    if n >= E1005 {
        let mut no_reader = plan.clone();
        no_reader.reader = None;
        assert!(enrollment(&pin, &prior, &no_reader, &grant, &edge).is_err());
        let mut missing = q.clone();
        missing.as_object_mut().unwrap().remove("transcript");
        assert!(read(&save(d, "missing-node", &missing)?).is_err());
        if matches!(n, E1005 | E1007..=E1009) {
            let mut reused = q.clone();
            let relabeled = node_log(n - 1).replace(&format!("e{}", n - 1), &format!("e{n}"));
            reused["transcript"] = json!(write("relabeled", relabeled.as_bytes())?);
            assert!(read(&save(d, "reused-node", &reused)?).is_err());
        }
        for field in ["node_sha256", "reader_plan_sha256", "provenance_sha256"] {
            let mut bad = q.clone();
            bad[field] = json!(sha("wrong"));
            assert!(read(&save(d, field, &bad)?).is_err(), "{field}");
        }
        for field in [
            "transcript",
            "loader_transcript",
            "vote_transcript",
            "rewards_transcript",
        ]
        .into_iter()
        .chain((n >= E1006).then_some("admission_transcript"))
        .chain((n >= E1008).then_some("ltds_transcript"))
        {
            for attr in ["path", "sha256"] {
                let mut bad = q.clone();
                bad[field][attr] = if attr == "path" {
                    json!(d.join("absent"))
                } else {
                    json!(sha("wrong"))
                };
                assert!(
                    read(&save(d, &format!("{field}-{attr}"), &bad)?).is_err(),
                    "{field}.{attr}"
                );
            }
        }
    }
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
    for (field, tests, other, required_from) in [
        (
            "vote_transcript",
            VOTE_TESTS.as_slice(),
            "rewards_transcript",
            E1003,
        ),
        (
            "rewards_transcript",
            REWARDS_TESTS.as_slice(),
            "vote_transcript",
            E1003,
        ),
        (
            "admission_transcript",
            ADMISSION_TESTS.as_slice(),
            "rewards_transcript",
            E1006,
        ),
        (
            "ltds_transcript",
            LTDS_TESTS.as_slice(),
            "admission_transcript",
            E1008,
        ),
    ] {
        let mut bad = q.clone();
        let check = |obj: &Value| -> Result<()> {
            assert!(
                read(&save(d, &Uuid::new_v4().to_string(), obj)?).is_err(),
                "{field}"
            );
            Ok(())
        };
        bad[field] = Value::Null;
        check(&bad)?;
        if n < required_from {
            bad[field] = json!(write(field, suite_log(tests).as_bytes())?);
            check(&bad)?;
        } else {
            bad.as_object_mut().unwrap().remove(field);
            check(&bad)?;
            bad[field] = q[other].clone();
            check(&bad)?;
            bad[other] = q[field].clone();
            check(&bad)?;
            bad = q.clone();
            let repeated = suite_log(tests).repeat(2);
            bad[field] = json!(write(&format!("{field}-repeated"), repeated.as_bytes())?);
            check(&bad)?;
            let filtered = suite_log(tests).replace("0 filtered", "1 filtered");
            bad[field] = json!(write(field, filtered.as_bytes())?);
            check(&bad)?;
            bad[field]["sha256"] = json!(sha("unbound"));
            check(&bad)?;
        }
    }
    let old = n - 1;
    recipe["origin"]["kind"] = json!(format!("car-rooted-e{old}"));
    metadata["generation"] = json!((generation + 1).to_string());
    for (field, value) in [
        (
            "schema",
            json!(format!("generation-supervisor-e{old}-producer-v1")),
        ),
        ("epoch", json!(old)),
        ("loader_transcript", Value::Null),
        ("loader_transcript", q["transcript"].clone()),
        (
            "loader_transcript",
            json!(write(
                "filtered",
                loader.replace("0 filtered", "1 filtered").as_bytes()
            )?),
        ),
        (
            "transcript",
            json!(write("old-log", node_log(old).as_bytes())?),
        ),
        ("metadata", json!(save(d, "changed-sdk", &metadata)?)),
        (
            "provenance_input",
            json!(save(d, "changed-recipe", &recipe)?),
        ),
        (
            "generation_profile",
            json!(format!(
                "jetstreamer-node/0.9.0/{}@{revision}",
                match n {
                    E1009 => ROUTE_1008,
                    E1008 => ROUTE_1007,
                    E1007 => ROUTE_1006,
                    E1006 => ROUTE_1005,
                    E1005 => ROUTE_1004,
                    E1004 => ROUTE_1003,
                    E1003 => ROUTE_1002,
                    _ => ROUTE,
                }
            )),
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
