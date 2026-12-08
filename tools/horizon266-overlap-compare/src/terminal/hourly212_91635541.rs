//! Verify the retained prefix and exact cut for the closed epoch 212 replay.
use super::*;

const PRIOR_TERMINAL_SHA: &str = "5bf4bbc395d517c9b8292e50b4a373dd444429418e0712f8ca4583321967a7a3";
const PRIOR_POH_SHA: &str = "3af4b76a9ba3418c40d366941e0b3cbc13b924b4070922e7fb4fe4006c735eb2";
const PRIOR_WITNESS_SHA: &str = "c97c0ed8ede4b01354d5c337adae7da8cae7bdf36db5f464cfefd0a5bf1f9227";
const TERMINAL_SHA: &str = "1133332e91be92896addce70b69c3a3ae215377d91454b78ccabf64a312705e2";
const DRAIN_SHA: &str = "4946c9945bf33e86a5a08b9211d5c7cc90fab899ed7ca959f100808191829bd9";
const VERIFICATION: &str = "/var/lib/jetstreamer/horizon212-91635541-private-verification-v1";
const PLAN: &str = "/var/lib/jetstreamer/horizon212-91635541-post-exit-verification-preparation-v1/verify-segment-plan.json";
const PLAN_SHA: &str = "ba744e42aa41232f5b2c9d5b043ecfd7bd2ada115ec42b2eaeaa7a5ef975668d";
const PRODUCER: &str = "1c9ce45593334e12b4c276f89346e30e";
const VERIFIER: &str = "qa-foundation-212-91635541-private-verification-v1.service";
const VERIFIER_INVOCATION: &str = "503c3713045d42ceb4eb7c1964c786c6";
const POSITIONS: u64 = 51_542;
const BLOCKS: u64 = 44_574;
const PRIOR_BLOCKS: u64 = 38_374;
const STRICT_FAILURE: &str = "/var/lib/jetstreamer/horizon212-91635541-private-overlap-v1/failed-drain.json";
const STRICT_FAILURE_SHA: &str = "bb207da2002adcac5ad9b50fd4e9125c1bc940613a7800105cb22b9116da6259";
const STRICT_LAUNCH_SHA: &str = "a0f2ad97a7fe31bf865d82a27ac2d1d5d461328bf2ba8d56a5a20f82e3b6eabb";

fn member(record: &Value, key: &str, expected: &Path) -> Result<Reference> {
    let reference: Reference = serde_json::from_value(record[key].clone())?;
    ensure!(
        reference.path == expected,
        "foreign epoch 212 {key} reference"
    );
    Ok(reference)
}

pub(super) fn validate_poh(
    terminal_ref: &Reference,
    terminal: &Value,
    proof: &Reference,
    completion: &Value,
) -> Result<()> {
    let root = Path::new(VERIFICATION);
    let admission_plan = Reference::new(PLAN, PLAN_SHA);
    let plan = admission_plan.read()?;
    let launch_ref = member(completion, "launch", &root.join("launch.json"))?;
    let launch = launch_ref.read()?;
    let admission = member(&launch, "admission", &root.join("admission.json"))?.read()?;
    let private = &terminal["private_output"];
    let manifest: Reference = serde_json::from_value(completion["closure"]["manifest"].clone())?;
    ensure!(
        terminal_ref.sha256 == TERMINAL_SHA
            && terminal["invocation_id"] == PRODUCER
            && proof.path == root.join("completion.json")
            && plan["producer_registration"] == terminal["launch"]
            && completion["closure"]["terminal"] == json!(terminal_ref)
            && completion["closure"]["archive"] == private["archive"]
            && json!(manifest.path) == private["manifest"]["path"]
            && manifest.sha256 == string(&private["manifest"], "sha256")?
            && completion["expected"] == plan["expected"]
            && completion["expected"]["positions"] == POSITIONS
            && completion["expected"]["blocks"] == BLOCKS
            && completion["expected"]["first_slot"] == EPOCH212_91635541_RETRY.first_record
            && completion["expected"]["last_slot"] == EPOCH212_91635541_RETRY.last
            && completion["full_poh_verified"] == true
            && completion["publication_authorized"] == false
            && launch["publication_authorized"] == false
            && launch["owner"]["Id"] == VERIFIER
            && launch["owner"]["InvocationID"] == VERIFIER_INVOCATION
            && admission["plan"] == json!(admission_plan)
            && admission["closure"] == completion["closure"]
            && admission["publication_authorized"] == false,
        "epoch 212 successor lacks the exact anchored full-PoH closure"
    );
    for (key, name) in [("stdout", "full.stdout"), ("stderr", "full.stderr")] {
        let transcript = member(completion, key, &root.join(name))?;
        bound_bytes(&transcript.path, &transcript.sha256, 24 << 20, false)?;
    }
    Ok(())
}

fn successor_seam(terminal: &Value, checkpoint: &SegmentCheckpointSummary) -> Result<Value> {
    let expected = checkpoint_message(checkpoint);
    let pid = terminal["producer_pid"]
        .as_u64()
        .context("epoch 212 producer pid")?
        .to_string();
    let exact = terminal["private_output"]["native_events"]
        .as_array()
        .context("missing epoch 212 native Bank records")?
        .iter()
        .filter(|row| {
            row["MESSAGE"]
                .as_str()
                .and_then(|message| message.split_once("] "))
                .is_some_and(|(prefix, body)| {
                    prefix.ends_with(" INFO  jetstreamer_node::historical_replay")
                        && body == expected.as_str()
                })
                && row["_SYSTEMD_INVOCATION_ID"] == PRODUCER
                && row["_SYSTEMD_UNIT"] == EPOCH212_91635541_RETRY.unit
                && row["_BOOT_ID"] == terminal["boot_id"]
                && row["_EXE"] == EPOCH212_91635541_RETRY.node
                && row["_PID"] == pid
                && row["_UID"] == "1000"
        })
        .collect::<Vec<_>>();
    let [event] = exact.as_slice() else {
        bail!("epoch 212 successor did not emit the exact retained predecessor Bank");
    };
    Ok((**event).clone())
}

fn verify_suffix(
    archive: &Value,
    manifest: &HistoricalSegmentManifest,
    seam: &SegmentCheckpointSummary,
) -> Result<Value> {
    let archive_path = Path::new(string(archive, "path")?);
    let (file, identity) = open_source(archive_path)?;
    ensure!(
        archive["identity"] == json!(identity),
        "epoch 212 suffix reread opened a changed archive"
    );
    let mut reader = ArchiveReader::open(BufReader::with_capacity(1 << 20, &file))?;
    validate_provenance(&mut reader, manifest)?;
    reader.verify_chain = true;
    let first = seam.slot + 1;
    let end = manifest.terminal.slot + 1;
    let mut suffix = Overlap::new(212, first..end, &seam.last_blockhash, None);
    let visited = reader.read_slots(first, end - first, &mut suffix)?;
    suffix.validate(visited, true)?;
    ensure!(
        suffix.blocks == BLOCKS - PRIOR_BLOCKS
            && suffix.parent_slot == manifest.terminal.slot
            && suffix.parent_hash == manifest.terminal.last_blockhash
            && suffix.versions.first_raw == Some(seam.next_write_version)
            && suffix.versions.next_raw == Some(manifest.terminal.next_write_version)
            && suffix.versions.next_raw == Some(manifest.emitted_raw_write_versions.end),
        "epoch 212 cut changes block ancestry or raw write-version continuity"
    );
    unchanged(archive_path, &file, identity)?;
    Ok(json!({
        "first": first, "last": end - 1, "positions": visited, "blocks": suffix.blocks,
        "anchor_slot": seam.slot, "anchor_blockhash": seam.last_blockhash,
        "terminal_blockhash": suffix.parent_hash,
        "raw_write_start": suffix.versions.first_raw,
        "raw_write_end_exclusive": suffix.versions.next_raw,
        "normalized_sha256": sha256_hex_string(&suffix.normalized_digest()),
    }))
}

pub(in crate::terminal) fn compare_epoch212_91635541_overlap(
    drain_sha: &str,
    qualify_only: bool,
    failure_sha: Option<&str>,
) -> Result<Value> {
    require_root()?;
    ensure!(drain_sha == DRAIN_SHA, "foreign epoch 212 verifier drain");
    let prior = &EPOCH212_91628579;
    let next = &EPOCH212_91635541_RETRY;
    let root = Path::new(VERIFICATION);
    let old_state = Path::new(prior.state);
    let old_terminal = Reference::new(old_state.join("terminal.json"), PRIOR_TERMINAL_SHA);
    let old_poh = Reference::new(
        old_state.join("verification-run-v1/completion.json"),
        PRIOR_POH_SHA,
    );
    let old_witness = Reference::new(
        old_state.join("boundary-witness-v1/completion.json"),
        PRIOR_WITNESS_SHA,
    );
    let old = old_terminal.read()?;
    let previous = old_poh.read()?;
    let witness = old_witness.read()?;
    let witness_result = member(
        &witness,
        "result",
        &old_state.join("boundary-witness-v1/result.json"),
    )?;
    // The retained witness collector sealed the transcript's exact bytes in
    // its root-owned completion. The original result itself is mode 0600.
    let witness_result: Value = serde_json::from_slice(&bound_bytes(
        &witness_result.path,
        &witness_result.sha256,
        JSON_LIMIT,
        false,
    )?)?;
    ensure!(
        previous["blocks"] == PRIOR_BLOCKS
            && witness["boundary_account_history_verified"] == true
            && witness["strict_overlap_accepted"] == false
            && witness["publication_authorized"] == false
            && witness_result["successor"] == json!(old_terminal)
            && witness_result["successor_archive"] == old["private_output"]["archive"],
        "epoch 212 predecessor order witness or prior PoH is foreign"
    );
    let seam: SegmentCheckpointSummary =
        serde_json::from_value(old["private_output"]["terminal_checkpoint"].clone())?;
    let new_terminal = Reference::new(Path::new(next.state).join("terminal.json"), TERMINAL_SHA);
    let new = new_terminal.read()?;
    let drain_ref = Reference::new(root.join("verified-drain.json"), drain_sha);
    let drain = drain_ref.read()?;
    let new_poh = member(&drain, "completion", &root.join("completion.json"))?;
    let completion = new_poh.read()?;
    let launch = member(&drain, "launch", &root.join("launch.json"))?;
    ensure!(
        drain["verifier_invocation"] == VERIFIER_INVOCATION
            && drain["publication_authorized"] == false
            && completion["launch"] == json!(launch)
            && !string(&drain, "pid1_success")?.is_empty(),
        "epoch 212 successor verifier did not drain cleanly"
    );
    validate_poh(&new_terminal, &new, &new_poh, &completion)?;
    let seam_event = successor_seam(&new, &seam)?;
    let boundary = if let Some(failure_sha) = failure_sha {
        ensure!(failure_sha == STRICT_FAILURE_SHA, "foreign epoch 212 strict mismatch");
        let reference = Reference::new(STRICT_FAILURE, failure_sha);
        let failed = reference.read()?;
        let history = crate::boundary::EPOCH_212;
        ensure!(
            failed["schema"] == "foundation-epoch212-91635541-private-overlap-failed-drain-v1"
                && failed["strict_overlap_accepted"] == false
                && failed["publication_authorized"] == false
                && failed["first_mismatch_slot"] == history.slot
                && failed["launch"]["sha256"] == STRICT_LAUNCH_SHA
                && failed["verification_drain"] == json!(drain_ref)
                && failed["manager"]["Result"] == "exit-code"
                && failed["manager"]["ControlGroup"] == ""
                && failed["manager"]["MainPID"] == "0"
                && !string(&failed, "pid1_cursor")?.is_empty(),
            "epoch 212 account history requires its exact drained strict mismatch"
        );
        Some((history, reference))
    } else {
        None
    };
    if qualify_only {
        return Ok(json!({
            "schema": "foundation-epoch212-91635541-private-overlap-preflight-v1",
            "epoch": 212, "predecessor": old_terminal, "predecessor_full_poh": old_poh,
            "predecessor_order_witness": old_witness, "predecessor_archive": old["private_output"]["archive"],
            "successor": new_terminal, "successor_verification_drain": drain_ref,
            "successor_archive": new["private_output"]["archive"],
            "bank": seam, "successor_bank_event": seam_event,
            "strict_overlap_verified": false, "suffix_bytes_verified": false,
            "publication_authorized": false,
        }));
    }
    let history = boundary.as_ref().map(|(scope, _)| *scope);
    let (left, right) = thread::scope(|scope| -> Result<_> {
        let left = scope.spawn(|| {
            capture_hourly_verified_overlap(
                prior,
                prior,
                EPOCH212_ARCHIVE_ANCHOR,
                old_terminal.clone(),
                &old_poh,
                history,
            )
        });
        let right = capture_hourly_verified_overlap(
            next,
            prior,
            EPOCH212_ARCHIVE_ANCHOR,
            new_terminal.clone(),
            &new_poh,
            history,
        );
        let left = left
            .join()
            .map_err(|_| anyhow::anyhow!("epoch 212 predecessor reader panicked"))??;
        Ok((left, right?))
    })?;
    let (left, old_manifest, _, _) = left;
    let (right, new_manifest, _, _) = right;
    ensure!(
        old_manifest.terminal == seam
            && old_manifest.bootstrap == new_manifest.bootstrap
            && left.blocks == PRIOR_BLOCKS
            && right.blocks == PRIOR_BLOCKS
            && left.versions.first_raw == right.versions.first_raw
            && left.versions.next_raw == Some(seam.next_write_version)
            && left.versions.next_raw == right.versions.next_raw
            && old_manifest.emitted_raw_write_versions.end == seam.next_write_version,
        "epoch 212 bootstrap or exact pre-cut raw-write boundary differs"
    );
    let digest = normalized::compare("epoch 212 retained 91628579 prefix", &left, &right)?;
    let suffix = verify_suffix(&new["private_output"]["archive"], &new_manifest, &seam)?;
    let boundary_proof = if let Some((history, strict_mismatch)) = boundary {
        let account_digest = left.boundary_account_digest()
            .context("epoch 212 retained boundary account histories are incomplete")?;
        let digest = sha256_hex_string(&account_digest);
        ensure!(
            right.boundary_account_digest() == Some(account_digest)
                && left.versions.first_raw == history.anchor_write_version
                && witness_result["boundary_account_histories"]["sha256"] == digest
                && witness_result["boundary_account_histories"]["slot"] == history.slot
                && witness_result["boundary_account_histories"]["retained_order_preserved_for_assembly"] == true,
            "epoch 212 boundary account histories differ from the retained witness"
        );
        Some(json!({
            "slot": history.slot, "sha256": digest, "strict_mismatch": strict_mismatch,
            "retained_order_preserved_for_assembly": true,
        }))
    } else {
        None
    };
    let mut result = json!({
        "schema": "foundation-epoch212-91635541-private-overlap-v1",
        "epoch": 212, "predecessor": old_terminal, "predecessor_verification": old_poh,
        "predecessor_order_witness": old_witness, "predecessor_archive": old["private_output"]["archive"],
        "successor": new_terminal, "successor_verification_drain": drain_ref,
        "successor_archive": new["private_output"]["archive"],
        "first": prior.first_record, "last": prior.last, "positions": prior.last - prior.first_record + 1,
        "blocks": PRIOR_BLOCKS, "normalized_sha256": sha256_hex_string(&digest),
        "bank": seam, "successor_bank_event": seam_event, "suffix": suffix,
        "strict_overlap_accepted": boundary_proof.is_none(), "publication_authorized": false,
    });
    if let Some(proof) = boundary_proof {
        result["schema"] = json!("foundation-epoch212-91635541-private-boundary-witness-v1");
        result["boundary_account_histories"] = proof;
    }
    Ok(result)
}
