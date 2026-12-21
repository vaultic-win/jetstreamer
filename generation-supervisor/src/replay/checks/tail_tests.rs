//! Local node-shaped evidence for a private 259–260 replay. No reader or
//! producer is executed, and only epoch 259 has a playback expectation.
use super::*;
use crate::replay::tests::tail_fixture;
use std::os::unix::fs::PermissionsExt;

const FIRST: u64 = 259 * SLOTS;
const LAST: u64 = 260 * SLOTS - 1;
const ROOT: u64 = 261 * SLOTS - 2;

fn bind(path: &Path, value: &Value) -> Result<Bound> {
    let bytes = serde_json::to_vec(value)?;
    fs::write(path, &bytes)?;
    fs::set_permissions(path, fs::Permissions::from_mode(0o600))?;
    Ok(Bound {
        path: path.into(),
        sha256: files::digest(&bytes),
    })
}

fn output(p: &ReplayPlan, epoch: u64) -> Result<Value> {
    let archive = p.output_dir().join(format!("epoch-{epoch}.jet"));
    let checksum = archive.with_extension("jet.sha256");
    let content = format!("archive {epoch}");
    let hash = files::digest(content.as_bytes());
    fs::write(&archive, content)?;
    fs::write(&checksum, format!("{hash}  epoch-{epoch}.jet\n"))?;
    for path in [&archive, &checksum] {
        fs::set_permissions(path, fs::Permissions::from_mode(0o440))?;
    }
    Ok(json!({
        "epoch":epoch, "archive_path_base64":b64(&archive), "checksum_path_base64":b64(&checksum),
        "manifest_path_base64":null, "archive_sha256":hash,
        "initial_archive":null, "initial_manifest":null, "initial_checksum":null,
        "committed_archive":files::identity(&archive)?, "committed_manifest":null,
        "committed_checksum":files::identity(&checksum)?
    }))
}

fn committed(p: &ReplayPlan) -> Result<(PathBuf, Value)> {
    for dir in [p.root.clone(), p.output_dir(), p.cache_path()] {
        files::ensure_private(&dir, true)?;
    }
    let dir = p.receipt_dir()?;
    fs::create_dir_all(&dir)?;
    fs::set_permissions(&dir, fs::Permissions::from_mode(0o700))?;
    let meta = fs::metadata(p.output_dir())?;
    let bank = |slot, hash: u8| {
        json!({
            "slot":slot, "bank_hash":vec![1;32], "accounts_hash":vec![0;32],
            "last_blockhash":vec![hash;32], "capitalization":42, "transaction_count":slot,
            "tick_height":slot, "slot_complete":true, "write_count":1, "next_write_version":slot
        })
    };
    let gate = json!({
        "kind":"sealed-root-checkpoint-cohort", "version":1,
        "verified_manifest_checkpoints":[{"slot":ROOT,"accounts_hash":vec![0;32]}],
        "members":[
            {"epoch":259, "bootstrap":bank(FIRST-4, 1), "terminal":bank(LAST, 2)},
            {"epoch":260, "bootstrap":bank(LAST, 2), "terminal":bank(ROOT, 3)}
        ]
    });
    let id = "1".repeat(64);
    let path = dir.join(format!("batch-{id}.json"));
    let doc = json!({
        "schema":"jetstreamer-root-cohort-publication-receipt-v2","transaction_id":id,
        "manifest_fingerprint":p.manifest_fingerprint, "epochs":[259,260],
        "destination":{"path_base64":b64(&p.output_dir()), "device":meta.dev(), "inode":meta.ino()},
        "root_checkpoint_gate":gate, "publication_context_base64":p.test_context(gate.clone())?,
        "outcome":{"kind":"committed","members":[output(p,259)?,output(p,260)?]}
    });
    bind(&path, &doc)?;
    Ok((path, doc))
}

#[test]
fn checked_finish_guards_both_committed_archives_before_returning_the_first() -> Result<()> {
    let (_tmp, p) = tail_fixture();
    committed(&p)?;
    let mut calls = 0;
    let error = p
        .finish_checked(|_, _, _| {
            calls += 1;
            ensure!(calls < 3, "private tail stopped");
            Ok(())
        })
        .unwrap_err();
    assert_eq!(error.to_string(), "private tail stopped");
    let mut members = Vec::new();
    let archive = p.finish_checked(|epoch, read, total| {
        members.push((epoch, read, total));
        Ok(())
    })?;
    assert_eq!(
        members,
        [(259, 0, 11), (259, 11, 11), (260, 0, 11), (260, 11, 11)]
    );
    assert_eq!(archive, p.finish()?);
    Ok(())
}

#[test]
fn retained_receipt_rechecks_both_outputs_but_returns_only_259() -> Result<()> {
    let (tmp, p) = tail_fixture();
    let (_, doc) = committed(&p)?;
    let mut archive = p.finish()?;
    assert_eq!(archive.epoch, 259);
    assert_eq!(archive.path, p.archive_path());
    assert_eq!(archive.sha256, files::digest(b"archive 259"));
    assert_eq!(archive.terminal_slot, LAST);
    assert_eq!(
        archive.terminal_blockhash,
        bs58::encode([2; 32]).into_string()
    );
    assert_eq!(archive, p.finish()?);
    // The controller copies the exact receipt before reclaiming the cache.
    archive.receipt = bind(&tmp.path().join("archive-batch.json"), &doc)?;
    fs::remove_dir_all(p.cache_path())?;
    p.revalidate_archive(&archive)?;
    let digest = files::digest(b"archive 260");
    let size = b"archive 260".len() as u64;
    let member = archive.tail_member(false, 260, None)?;
    assert_eq!(member.sha256, digest);
    assert_eq!(member.archive.length, size);
    assert!(archive.tail_member(false, 259, None).is_err());
    let saved = archive.receipt.read()?;
    assert!(
        archive
            .tail_member(false, 260, Some(saved.clone()))
            .is_err()
    );
    assert!(archive.tail_member(true, 260, Some(vec![])).is_err());
    assert_eq!(archive.tail_member(true, 260, Some(saved))?, member);
    let mut promoted_tail = archive.clone();
    promoted_tail.epoch = 260;
    promoted_tail.path = p.output_dir().join("epoch-260.jet");
    assert!(p.revalidate_archive(&promoted_tail).is_err());
    fs::remove_file(p.output_dir().join("epoch-260.jet.sha256"))?;
    assert!(p.revalidate_archive(&archive).is_err());
    Ok(())
}

#[test]
fn full_context_and_exact_order_required_for_every_member_list() -> Result<()> {
    let (_tmp, p) = tail_fixture();
    let (path, good) = committed(&p)?;
    p.finish()?;
    for list in [
        "/epochs",
        "/root_checkpoint_gate/members",
        "/outcome/members",
    ] {
        for count in 0..=3 {
            let mut bad = good.clone();
            let members = bad.pointer_mut(list).unwrap().as_array_mut().unwrap();
            match count {
                0 | 1 => members.truncate(count),
                2 => members.reverse(),
                _ => members.push(members[1].clone()),
            }
            bad["publication_context_base64"] =
                json!(p.test_context(bad["root_checkpoint_gate"].clone())?);
            bind(&path, &bad)?;
            assert!(p.finish().is_err(), "{list} with count {count}");
        }
    }
    let mut bad = good.clone();
    let mut ctx: Value = serde_json::from_slice(
        &STANDARD.decode(good["publication_context_base64"].as_str().unwrap())?,
    )?;
    ctx["epochs"] = json!([259]);
    bad["publication_context_base64"] = json!(STANDARD.encode(serde_json::to_vec(&ctx)?));
    bind(&path, &bad)?;
    assert!(p.finish().is_err());
    Ok(())
}

#[test]
fn all_carried_fields_must_match_even_with_reencoded_context() -> Result<()> {
    let (_tmp, p) = tail_fixture();
    let (path, good) = committed(&p)?;
    for (field, value) in good["root_checkpoint_gate"]["members"][1]["bootstrap"]
        .as_object()
        .unwrap()
    {
        let mut bad = good.clone();
        bad["root_checkpoint_gate"]["members"][1]["bootstrap"][field] = match value {
            Value::Array(_) => json!(vec![9; 32]),
            Value::Bool(_) => json!(false),
            _ => json!(value.as_u64().unwrap() + 1),
        };
        bad["publication_context_base64"] =
            json!(p.test_context(bad["root_checkpoint_gate"].clone())?);
        bind(&path, &bad)?;
        assert!(p.finish().is_err(), "changed carried {field}");
    }
    Ok(())
}

#[test]
fn terminal_and_final_root_must_be_witnessed_inside_260() -> Result<()> {
    let (_tmp, p) = tail_fixture();
    let (path, good) = committed(&p)?;
    for (key, value) in [
        ("/verified_manifest_checkpoints/0/slot", json!(LAST)),
        (
            "/verified_manifest_checkpoints/0/accounts_hash",
            json!(vec![1; 32]),
        ),
        ("/verified_manifest_checkpoints", json!([])),
        ("/members/1/terminal/slot", json!(LAST)),
        ("/members/1/terminal/slot", json!(ROOT - 1)),
        ("/members/1/terminal/slot", json!(ROOT + 2)),
        ("/members/1/terminal/accounts_hash", json!(vec![1; 32])),
        ("/members/1/terminal/slot_complete", json!(false)),
        ("/members/1/terminal/tick_height", json!(LAST)),
        ("/members/1/terminal/next_write_version", json!(LAST - 1)),
        ("/members/1/terminal/transaction_count", json!(LAST - 1)),
    ] {
        let mut bad = good.clone();
        *bad["root_checkpoint_gate"].pointer_mut(key).unwrap() = value;
        bad["publication_context_base64"] =
            json!(p.test_context(bad["root_checkpoint_gate"].clone())?);
        bind(&path, &bad)?;
        assert!(p.finish().is_err(), "{key}");
    }
    Ok(())
}

#[test]
fn neither_private_file_can_be_replaced_or_forged() -> Result<()> {
    for suffix in ["jet", "jet.sha256"] {
        let (_tmp, p) = tail_fixture();
        let (path, mut doc) = committed(&p)?;
        let archive = p.finish()?;
        let target = p.output_dir().join(format!("epoch-260.{suffix}"));
        fs::rename(&target, p.root.join("old"))?;
        fs::copy(p.root.join("old"), &target)?;
        assert!(p.finish().is_err());
        assert!(p.revalidate_archive(&archive).is_err());
        // A forged identity alone must not defeat rehash or canonical checksum.
        fs::remove_file(&target)?;
        fs::write(&target, b"changed")?;
        fs::set_permissions(&target, fs::Permissions::from_mode(0o440))?;
        let key = if suffix == "jet" {
            "committed_archive"
        } else {
            "committed_checksum"
        };
        doc["outcome"]["members"][1][key] = json!(files::identity(&target)?);
        bind(&path, &doc)?;
        assert!(p.finish().is_err());
    }
    Ok(())
}

#[test]
fn local_acceptance_checks_tail_bytes_even_with_only_a_259_reader() -> Result<()> {
    let (_tmp, mut p) = tail_fixture();
    let (path, mut receipt) = committed(&p)?;
    let mut archive = p.finish()?;
    let evidence = bind(&p.root.join("evidence"), &json!({"closed":true}))?;
    let expectation = bind(
        &p.root.join("expectation"),
        &json!({
            "schema":"horizon-current-reader-epoch-expectation-v1", "epoch":259,
            "parent_slot":FIRST-1, "parent_blockhash":bs58::encode([1;32]).into_string(),
            "terminal_slot":LAST, "terminal_blockhash":archive.terminal_blockhash,
            "independent_evidence":[evidence]
        }),
    )?;
    let commit = "1".repeat(40);
    let qualification = bind(
        &p.root.join("qualification"),
        &json!({
            "schema":"horizon-current-reader-main-acceptance-v1", "reader_commit":commit,
            "pipeline":p.worker, "full_verifier":p.node, "cargo_features":[], "rustc_flags":[],
            "source_build_evidence":[evidence], "source_artifact_correspondence_accepted":true,
            "full_and_plugin_capabilities_accepted":true
        }),
    )?;
    p.reader = Some(bind(
        &p.root.join("reader"),
        &json!({
            "schema":"horizon-current-reader-plan-v1", "reader_commit":commit, "pipeline":p.worker,
            "repository":p.root, "scratch_directory":p.cache_path(), "minimum_free_bytes":1,
            "origin_url":"git@example.org:project/reader.git", "full_verifier":p.node,
            "qualification":qualification, "threads":4, "maximum_archive_bytes":1000,
            "epoch_expectations":{"259":expectation}
        }),
    )?);
    let jobs = p.local_checks()?;
    assert_eq!(jobs[1].args[0], "259");
    let mut invocation = vec![utf8(&jobs[1].program)?.to_owned()];
    invocation.extend(jobs[1].args.clone());
    bind(
        &p.report_path(),
        &json!({
            "schema":"jetstreamer-horizon-plugin-playback-v1", "full_epoch_verified":true,
            "source":p.output_dir(), "invocation":invocation, "expected_first_slot":FIRST,
            "expected_last_slot":LAST, "report":{
                "epoch":259, "first_slot":FIRST, "last_slot":LAST, "slots":SLOTS, "worker_count":4,
                "blocks":SLOTS-10, "skipped":10, "entries":10, "transactions":100,
                "transaction_updates":5, "orphan_updates":0, "epoch_updates":2,
                "account_data_bytes":300,"stream_digest":vec![1;32]
            }
        }),
    )?;
    assert_eq!(p.accept_local(&archive)?["archive"]["epoch"], 259);
    let tail = p.output_dir().join("epoch-260.jet");
    fs::remove_file(&tail)?;
    fs::write(&tail, b"archive BAD")?;
    fs::set_permissions(&tail, fs::Permissions::from_mode(0o440))?;
    assert!(p.revalidate_archive(&archive).is_err());
    // Even a self-consistent rewrite of metadata cannot fake the byte check.
    receipt["outcome"]["members"][1]["committed_archive"] = json!(files::identity(&tail)?);
    archive.receipt = bind(&path, &receipt)?;
    assert!(
        p.accept_local(&archive)
            .unwrap_err()
            .to_string()
            .contains("committed archive changed for epoch 260")
    );
    Ok(())
}
