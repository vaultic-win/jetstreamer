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
