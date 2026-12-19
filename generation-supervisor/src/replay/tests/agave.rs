use super::*;

const MODERN: u64 = 1001;
const START: u64 = MODERN * SLOTS;
const END: u64 = START + SLOTS - 1;

fn inventory(epoch: u64) -> Value {
    let start = epoch * SLOTS;
    let mut doc = manifest();
    doc["first_epoch"] = json!(epoch);
    doc["last_epoch"] = json!(epoch);
    let entry = &mut doc["verification_cohorts"][0];
    entry["first_epoch"] = json!(epoch);
    entry["last_epoch"] = json!(epoch);
    entry["runtime"] = json!("agave-v3");
    entry["accepted_extensions"] = json!([".tar.zst", ".tar.lz4"]);
    entry["bootstrap"] = record(start - 4);
    entry["root_checkpoints"] = json!([record(start - 2), record(start + SLOTS - 2)]);
    doc
}

#[test]
fn verified_in_process_job_and_exact_checkpoint_encoding() -> Result<()> {
    for extension in [".tar.lz4", ".tar.zst"] {
        let dir = tempfile::tempdir()?;
        let mut doc = inventory(MODERN);
        let boot = &mut doc["verification_cohorts"][0]["bootstrap"];
        boot["extension"] = json!(extension);
        for key in ["uri", "versioned_uri"] {
            boot[key] = json!(boot[key].as_str().unwrap().replace(".tar.zst", extension));
        }
        let mut encoded = serde_json::to_value(template(dir.path(), doc))?;
        encoded.as_object_mut().unwrap().remove("workers");
        let mut t: ReplayTemplate = serde_json::from_value(encoded)?;
        let selected = bind(&dir.path().join("node-override"), b"specialized");
        fs::set_permissions(&selected.path, fs::Permissions::from_mode(0o500))?;
        t.nodes.insert(MODERN, selected.clone());
        let mut p = t.expand(MODERN, MODERN)?.pop().unwrap();
        assert_eq!(p.node, selected);
        assert_eq!(p.worker, selected);
        assert_eq!(p.runtime_selection()?["runtime"], "agave-v3");
        assert_eq!(p.staged_archives(1, 0)?, None);
        assert!(p.snapshot_uri().ends_with(&format!("{extension}#987")));
        p.accept_preflight(&raw(&metadata(&p)))?;
        assert_eq!(
            p.cohort()?.agave_hashes()?,
            [START - 4, START - 2, END - 1]
                .iter()
                .map(|slot| format!("snapshot-{slot}-{HASH}.tar.zst\n"))
                .collect::<String>()
        );
        let job = p.node_job()?;
        assert_eq!(job.program, selected.path);
        assert_eq!(
            job.args,
            [
                MODERN.to_string(),
                files::utf8(&p.output_dir())?.to_owned(),
                "--verify".into(),
                format!("--snapshot-archive={}", p.snapshot_path().display()),
                format!(
                    "--epoch-hashes={}/epoch-hashes.txt",
                    p.cache_path().display()
                ),
                format!("--replay-scratch={}/scratch", p.cache_path().display()),
                format!(
                    "--agave-receipt={}",
                    files::digest(&serde_json::to_vec(&p)?)
                ),
            ]
        );
        assert!(
            job.env
                .keys()
                .all(|k| !k.contains("HISTORICAL") && !k.contains("CANDIDATE"))
        );
        assert!(p.verify_reader().is_err());
        bind(&p.genesis, b"wrong genesis");
        assert!(
            p.verify_enrollment()
                .unwrap_err()
                .to_string()
                .contains("genesis")
        );
        t.workers.insert(AGAVE_V3.into(), selected);
        assert!(t.expand(MODERN, MODERN).is_err());
        p.private_tail = Some(MODERN + 1);
        assert!(p.validate().is_err());
        p.private_tail = None;
        p.worker = t.node;
        assert!(p.validate().is_err());
    }
    Ok(())
}

#[test]
fn modern_singletons_reject_foreign_profiles_and_missing_roots() -> Result<()> {
    for n in [203, 205, 208, 301, 999, 1_000_001, u64::MAX] {
        assert!(runtime(n).is_err(), "{n}");
    }
    for n in [1000, 1001] {
        let dir = tempfile::tempdir()?;
        let p = template(dir.path(), inventory(n))
            .expand(n, n)?
            .pop()
            .unwrap();
        assert_eq!(runtime(n)?, AGAVE_V3);
        assert!(
            p.snapshot_uri()
                .contains(&format!("snapshot-{}-", n * SLOTS - 4))
        );
        p.accept_preflight(&raw(&metadata(&p)))?;
        assert_eq!(p.node_job()?.args[0], n.to_string());
    }
    assert_eq!(runtime(1_000_000)?, AGAVE_V3);
    for (key, value) in [
        ("runtime", json!("solana-v1.8.11")),
        ("publication_gate", json!("none")),
        ("accepted_extensions", json!([".tar.zst", ".tar.bz2"])),
        ("accepted_extensions", json!([".tar.zst", ".tar.zst"])),
        ("last_epoch", json!(MODERN + 1)),
        ("bootstrap", record(START)),
        ("bootstrap", record(START - SLOTS - 1)),
        ("root_checkpoints", json!([])),
        ("root_checkpoints", json!([record(START - 1)])),
        ("root_checkpoints", json!([record(END), record(END)])),
        ("root_checkpoints", json!([record(END + 1)])),
    ] {
        let dir = tempfile::tempdir()?;
        let mut doc = inventory(MODERN);
        doc["verification_cohorts"][0][key] = value;
        assert!(
            template(dir.path(), doc).expand(MODERN, MODERN).is_err(),
            "{key}"
        );
    }
    let dir = tempfile::tempdir()?;
    let mut doc = inventory(MODERN);
    let bad = &mut doc["verification_cohorts"][0]["root_checkpoints"][1];
    bad["extension"] = json!(".tar.bz2");
    for key in ["uri", "versioned_uri"] {
        bad[key] = json!(bad[key].as_str().unwrap().replace(".tar.zst", ".tar.bz2"));
    }
    assert!(template(dir.path(), doc).expand(MODERN, MODERN).is_err());
    Ok(())
}

fn setup() -> Result<(TempDir, ReplayPlan, Value)> {
    setup_in(None)
}

fn setup_in(storage: Option<StorageDirs>) -> Result<(TempDir, ReplayPlan, Value)> {
    let dir = tempfile::tempdir()?;
    let mut p = template(dir.path(), inventory(MODERN))
        .expand(MODERN, MODERN)?
        .pop()
        .unwrap();
    p.storage = storage;
    for d in [p.root.clone(), p.cache_path(), p.output_dir()] {
        files::ensure_private(&d, true)?;
    }
    with_reader(&dir, &mut p, HASH);
    let provenance = files::digest(b"independent provenance");
    let evidence = bind(&dir.path().join("independent"), b"source");
    let expectation = bind_json(
        &dir.path().join("expect"),
        &json!({
            "schema":"horizon-current-reader-epoch-expectation-v1","epoch":MODERN,
            "parent_slot":START-1,"parent_blockhash":HASH,"terminal_slot":END,
            "terminal_blockhash":HASH,"provenance_sha256":provenance,"independent_evidence":[evidence]
        }),
    );
    let reader = p.reader.as_ref().unwrap();
    let mut doc: Value = serde_json::from_slice(&reader.read()?)?;
    doc["epoch_expectations"] = json!({"1001":expectation});
    p.reader = Some(bind_json(&reader.path, &doc));
    let hashes = p.cohort()?.agave_hashes()?;
    files::put_once(&p.agave_hashes_path(), hashes.as_bytes())?;
    let archive = bind(&p.archive_path(), b"local archive");
    fs::set_permissions(&archive.path, fs::Permissions::from_mode(0o440))?;
    let checksum = bind(
        &p.archive_path().with_extension("jet.sha256"),
        format!("{}  epoch-{MODERN}.jet\n", archive.sha256).as_bytes(),
    );
    let dest = fs::metadata(p.output_dir())?;
    let receipt = json!({
        "schema":"jetstreamer-agave-singleton-receipt-v1","epoch":MODERN,"runtime":AGAVE_V3,
        "runtime_revision":"1".repeat(40),"plan_sha256":p.agave_plan_digest()?,
        "epoch_hashes_sha256":files::digest(hashes.as_bytes()),"provenance_sha256":provenance,
        "bootstrap_slot":START-4,"bootstrap_hash":HASH,
        "destination_device":dest.dev(),"destination_inode":dest.ino(),
        "archive_path":archive.path,"archive_sha256":archive.sha256,
        "archive":files::identity(&archive.path)?,"checksum":files::identity(&checksum.path)?,
        "parent_slot":START-1,"parent_blockhash":HASH,"first_block_slot":START,
        "terminal_slot":END,"terminal_blockhash":HASH
    });
    Ok((dir, p, receipt))
}

pub(crate) fn audit_fixture() -> Result<(TempDir, ReplayPlan, Archive, FileProof)> {
    audit_fixture_in(None)
}

pub(crate) fn audit_fixture_in(
    storage: Option<StorageDirs>,
) -> Result<(TempDir, ReplayPlan, Archive, FileProof)> {
    let (dir, p, receipt) = setup_in(storage)?;
    files::put_once(&p.cache_path().join("agave-receipt.json"), &raw(&receipt))?;
    bind(&p.staging_path(), BODY);
    let snapshot = p.install_snapshot()?;
    let archive = p.finish()?;
    Ok((dir, p, archive, snapshot))
}

#[test]
fn checked_agave_finish_can_stop_at_eof_and_rebinds_the_sidecar() -> Result<()> {
    let (_tmp, p, expected, _) = audit_fixture()?;
    let mut calls = 0;
    let error = p
        .finish_checked(|epoch, read, total| {
            assert_eq!(
                (epoch, read, total),
                (p.epoch, calls * expected.bytes, expected.bytes)
            );
            calls += 1;
            ensure!(calls < 2, "archive stopped");
            Ok(())
        })
        .unwrap_err();
    assert_eq!(error.to_string(), "archive stopped");
    assert_eq!(p.finish_checked(|_, _, _| Ok(()))?, expected);
    let checksum = p.archive_path().with_extension("jet.sha256");
    let mut calls = 0;
    let error = p
        .finish_checked(|_, _, _| {
            calls += 1;
            if calls == 2 {
                fs::write(&checksum, b"changed")?;
            }
            Ok(())
        })
        .unwrap_err();
    assert!(error.to_string().contains("Agave archive pair"));
    Ok(())
}

#[test]
fn complete_receipt_is_revalidated_after_private_cache_disposal() -> Result<()> {
    let (dir, p, doc) = setup()?;
    let path = p.cache_path().join("agave-receipt.json");
    assert!(p.finish().is_err());
    files::put_once(&path, &raw(&doc))?;
    let mut archive = p.finish()?;
    assert_eq!(archive.transaction_id, files::digest(&raw(&doc)));
    let jobs = p.local_checks()?;
    assert_eq!(jobs[0].args[10], "--expected-provenance-sha256");
    assert_eq!(jobs[0].args[11], doc["provenance_sha256"]);
    assert_eq!(jobs[1].args[0], "1001");
    archive.receipt = bind(&dir.path().join("archive-batch.json"), &raw(&doc));
    fs::remove_dir_all(p.cache_path())?;
    p.revalidate_archive(&archive)?;
    fs::remove_file(p.archive_path())?;
    fs::write(p.archive_path(), b"changed")?;
    assert!(p.revalidate_archive(&archive).is_err());
    Ok(())
}

#[test]
fn missing_or_wrong_reader_provenance_and_anchor_are_rejected() -> Result<()> {
    for (key, value) in [
        ("provenance_sha256", Value::Null),
        ("provenance_sha256", json!("0".repeat(64))),
        ("provenance_sha256", json!("A".repeat(64))),
        ("parent_slot", json!(START - 5)),
        ("epoch", json!(EPOCH)),
    ] {
        let (dir, mut p, mut receipt) = setup()?;
        let path = dir.path().join("expect");
        let mut e: Value = serde_json::from_slice(&fs::read(&path)?)?;
        e[key] = value;
        let pin = bind_json(&path, &e);
        let reader = p.reader.as_ref().unwrap();
        let mut doc: Value = serde_json::from_slice(&reader.read()?)?;
        doc["epoch_expectations"]["1001"] = json!(pin);
        p.reader = Some(bind_json(&reader.path, &doc));
        receipt["plan_sha256"] = json!(p.agave_plan_digest()?);
        files::put_once(&p.cache_path().join("agave-receipt.json"), &raw(&receipt))?;
        assert!(p.local_checks().is_err(), "{key}");
        assert!(p.finish().is_err(), "{key}");
    }
    Ok(())
}

#[test]
fn receipt_binds_the_executable_checkpoint_plan_chain_and_pair() -> Result<()> {
    let (_tmp, p, receipt) = setup()?;
    let path = p.cache_path().join("agave-receipt.json");
    for (key, value) in [
        (
            "schema",
            json!("jetstreamer-root-cohort-publication-receipt-v2"),
        ),
        ("runtime", json!("solana-v1.7.15")),
        ("epoch", json!(EPOCH)),
        ("runtime_revision", json!("")),
        ("plan_sha256", json!("1".repeat(64))),
        ("epoch_hashes_sha256", json!("1".repeat(64))),
        ("provenance_sha256", json!("1".repeat(64))),
        ("bootstrap_slot", json!(START - 3)),
        ("bootstrap_hash", json!(bs58::encode([1; 32]).into_string())),
        ("first_block_slot", json!(START - 1)),
        ("parent_slot", json!(START - 2)),
        ("terminal_slot", json!(END - 1)),
        (
            "terminal_blockhash",
            json!(bs58::encode([2; 32]).into_string()),
        ),
        ("destination_inode", json!(0)),
        ("archive_sha256", json!("a".repeat(64))),
        ("checksum", receipt["archive"].clone()),
        ("unknown", json!(true)),
    ] {
        let mut doc = receipt.clone();
        doc[key] = value;
        files::put_once(&path, &raw(&doc))?;
        assert!(p.finish().is_err(), "{key}");
        fs::remove_file(&path)?;
    }
    bind_json(&path, &receipt);
    assert!(p.finish().is_err());
    fs::set_permissions(&path, fs::Permissions::from_mode(0o400))?;
    p.finish()?;
    fs::remove_file(p.agave_hashes_path())?;
    files::put_once(&p.agave_hashes_path(), b"substitution")?;
    assert!(p.finish().is_err());
    Ok(())
}

#[test]
fn forged_checksum_with_matching_sidecar_and_identity_needs_archive_rehash() -> Result<()> {
    let (_tmp, p, mut r) = setup()?;
    let forgery = "a".repeat(64);
    let checksum = bind(
        &p.archive_path().with_extension("jet.sha256"),
        format!("{forgery}  epoch-{MODERN}.jet\n").as_bytes(),
    );
    r["archive_sha256"] = json!(forgery);
    r["checksum"] = json!(files::identity(&checksum.path)?);
    files::put_once(&p.cache_path().join("agave-receipt.json"), &raw(&r))?;
    assert!(
        p.finish()
            .unwrap_err()
            .to_string()
            .contains("checksum mismatch")
    );
    Ok(())
}

#[test]
fn live_enrollment_is_independent_of_snapshot_and_car_and_binds_closed_pair() -> Result<()> {
    let (dir, mut p, _) = setup()?;
    fs::remove_file(&p.manifest)?;
    p.car_bytes = None;
    let output = dir.path().join("live");
    files::ensure_private(&output, true)?;
    let receipt = output.join("live-1001.json");
    let archive = bind(&output.join("epoch-1001.jet"), b"recorded stream");
    fs::set_permissions(&archive.path, fs::Permissions::from_mode(0o440))?;
    let sidecar = bind(
        &output.join("epoch-1001.jet.sha256"),
        format!("{}  epoch-1001.jet\n", archive.sha256).as_bytes(),
    );
    let id = files::identity(&archive.path)?;
    let plan = "a".repeat(64);
    let h = bs58::encode([1; 32]).into_string();
    let proof = json!({
        "schema":"jetstreamer-live-epoch-v1","epoch":MODERN,"plan_sha256":plan,
        "node_revision":"1".repeat(40),"provenance_sha256":files::digest(b"independent provenance"),
        "archive_path":archive.path,"archive_sha256":archive.sha256,"archive_length":id.length,
        "archive_dev":id.device,"archive_ino":id.inode,
        "archive_mtime":[id.modified_seconds,id.modified_nanoseconds],
        "first_slot":START,"last_slot":END,"parent_slot":START-1,"parent_blockhash":h,
        "first_block_slot":START+1,"first_blockhash":h,"terminal_slot":END,"terminal_blockhash":h,
        "terminal_bank_hash":h,"terminal_snapshot_hash":h,"terminal_height":50000000,
        "successor_slot":null,"finalized_slot":END,"blocks":400000,"transactions":100,
        "account_updates":20
    });
    let write_receipt = |body: &Value| -> Result<Bound> {
        if receipt.try_exists()? {
            fs::remove_file(&receipt)?;
        }
        let pin = bind_json(&receipt, body);
        fs::set_permissions(&receipt, fs::Permissions::from_mode(0o400))?;
        Ok(pin)
    };
    let expected_receipt = write_receipt(&proof)?;
    fs::set_permissions(&sidecar.path, fs::Permissions::from_mode(0o400))?;
    assert!(p.live_archive(&receipt, &plan).is_err()); // local fixtures lack sealed reader custody
    assert!(p.local_live_archive(&receipt, &plan).is_err()); // mismatched boundary
    let edge_path = dir.path().join("expect");
    let mut edge: Value = serde_json::from_slice(&fs::read(&edge_path)?)?;
    edge["parent_blockhash"] = json!(h);
    edge["terminal_blockhash"] = json!(h);
    let reader = p.reader.as_ref().unwrap();
    let mut doc: Value = serde_json::from_slice(&reader.read()?)?;
    doc["epoch_expectations"]["1001"] = json!(bind_json(&edge_path, &edge));
    p.reader = Some(bind_json(&reader.path, &doc));
    let enrolled = p.local_live_archive(&receipt, &plan)?;
    assert_eq!(enrolled.path, archive.path);
    assert_eq!(enrolled.identity, id);
    assert_eq!(enrolled.receipt, expected_receipt);
    assert_eq!(enrolled.manifest_fingerprint, format!("sha256:{plan}"));
    for (key, value) in [
        ("plan_sha256", json!("b".repeat(64))),
        ("node_revision", json!("")),
        ("provenance_sha256", json!("f".repeat(64))),
        ("epoch", json!(253)),
        ("first_slot", json!(START + 1)),
        ("blocks", json!(0)),
        ("blocks", json!(SLOTS)),
        ("first_blockhash", json!(HASH)),
        ("terminal_snapshot_hash", json!("bad")),
        ("parent_slot", json!(START - 2)),
        ("terminal_slot", json!(END - 1)),
        (
            "terminal_blockhash",
            json!(bs58::encode([2; 32]).into_string()),
        ),
        ("successor_slot", json!(END + 2)),
        ("finalized_slot", json!(END - 1)),
        ("archive_path", json!(p.archive_path())),
        ("archive_mtime", json!([0, 0])),
        ("archive_ino", json!(0)),
        ("archive_length", json!(0)),
    ] {
        let mut bad = proof.clone();
        bad[key] = value;
        write_receipt(&bad)?;
        assert!(p.local_live_archive(&receipt, &plan).is_err(), "{key}");
    }
    write_receipt(&proof)?;
    let alternative = bind_json(&output.join("live-1002.json"), &proof);
    assert!(p.local_live_archive(&alternative.path, &plan).is_err());
    fs::set_permissions(&receipt, fs::Permissions::from_mode(0o600))?;
    assert!(p.local_live_archive(&receipt, &plan).is_err());
    write_receipt(&proof)?;
    fs::set_permissions(&sidecar.path, fs::Permissions::from_mode(0o600))?;
    assert!(p.local_live_archive(&receipt, &plan).is_err());
    fs::write(&sidecar.path, b"changed")?;
    fs::set_permissions(&sidecar.path, fs::Permissions::from_mode(0o400))?;
    assert!(p.local_live_archive(&receipt, &plan).is_err());
    let mut bad = proof;
    bad["archive_sha256"] = json!("c".repeat(64));
    write_receipt(&bad)?;
    fs::remove_file(&sidecar.path)?;
    bind(
        &sidecar.path,
        format!("{}  epoch-1001.jet\n", "c".repeat(64)).as_bytes(),
    );
    fs::set_permissions(&sidecar.path, fs::Permissions::from_mode(0o400))?;
    assert!(p.local_live_archive(&receipt, &plan).is_err());
    Ok(())
}
