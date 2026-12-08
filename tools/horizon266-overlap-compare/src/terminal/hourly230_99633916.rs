//! Compare the drained disk successor with the previously verified epoch 230 prefix.
use super::*;

const PRIOR_COMPARISON: &str = "/var/lib/jetstreamer/horizon230-99625903-retained-overlap-prospect-v1/comparison-v2/verified-drain.json";
const PRIOR_COMPARISON_SHA: &str =
    "1e1cff2190c0b2bfe0975948f2269c01fa12af2b83197f01516e64b4e674858f";
const PRIOR_TERMINAL_SHA: &str = "dbc76230f7998c8e1a6affada072b8239c02d0d71a5800e4d7931490f0f5e424";
const PRIOR_POH_SHA: &str = "c6ad2813355a7fac28411399fc227ed431d0aa43a9c8cc63b6eb0b05535bd363";
const PLAN: &str = "/var/lib/jetstreamer/horizon230-99633916-post-exit-verification-preparation-v1/verify-segment-plan.json";
const PLAN_SHA: &str = "cc3d0f2f5be8b8e3fe922d955721bca31487eaeb2cf8a02b162cc99d8d1eeadd";
const VERIFICATION: &str = "/var/lib/jetstreamer/horizon230-99633916-private-verification-v1";
const VERIFIER: &str = "qa-foundation-230-99633916-private-verification-v1.service";
const INVOCATION: &str = "3774ef6c9dec4343a37029ac01e29af4";
const PREDECESSOR_IID: &str = "cd662d954e2d4bd89a16633cad4a66fe";
const POSITIONS: u64 = 22_820;
const BLOCKS: u64 = 21_200;
const TOTAL_POSITIONS: u64 = 30_833;
const TOTAL_BLOCKS: u64 = 28_800;

fn member(row: &Value, key: &str, path: &Path) -> Result<Reference> {
    let reference: Reference = serde_json::from_value(row[key].clone())?;
    ensure!(reference.path == path, "foreign epoch 230 {key} receipt");
    Ok(reference)
}

fn previous_inputs() -> Result<(Reference, Reference, Reference, SegmentCheckpointSummary)> {
    let previous = &EPOCH230_99625903_RETAINED;
    let state = Path::new(previous.state);
    let comparison = Reference::new(PRIOR_COMPARISON, PRIOR_COMPARISON_SHA);
    let compared = comparison.read()?;
    let report_ref = member(
        &compared,
        "completion",
        &Path::new(PRIOR_COMPARISON).with_file_name("completion.json"),
    )?;
    let report = report_ref.read()?;
    let terminal_ref = Reference::new(state.join("terminal.json"), PRIOR_TERMINAL_SHA);
    let terminal = terminal_ref.read()?;
    let poh_dir = state.join("verification-run-v1");
    let verified_ref = Reference::new(poh_dir.join("verified-drain.json"), PRIOR_POH_SHA);
    let verified = verified_ref.read()?;
    let proof = member(&verified, "completion", &poh_dir.join("completion.json"))?;
    let completed = proof.read()?;
    let launch = member(&verified, "launch", &poh_dir.join("launch.json"))?.read()?;
    ensure!(
        compared["publication_authorized"] == false
            && !string(&compared, "pid1_success_cursor")?.is_empty()
            && report["schema"] == "foundation-epoch230-99625903-private-overlap-v1"
            && report["successor"] == json!(terminal_ref)
            && report["successor_verification"] == json!(proof)
            && report["epoch"] == 230
            && report["positions"] == 15_351
            && report["blocks"] == 14_200
            && report["publication_authorized"] == false
            && terminal["invocation_id"] == PREDECESSOR_IID
            && verified["publication_authorized"] == false
            && !string(&verified, "pid1_success_cursor")?.is_empty()
            && completed["terminal"] == json!(terminal_ref)
            && completed["verifier_invocation"] == launch["owner"]["InvocationID"]
            && completed["producer_invocation"] == PREDECESSOR_IID
            && completed["positions"] == POSITIONS
            && completed["blocks"] == BLOCKS,
        "epoch 230 predecessor no longer binds the accepted retained comparison"
    );
    let seam = serde_json::from_value(terminal["private_output"]["terminal_checkpoint"].clone())?;
    Ok((comparison, terminal_ref, proof, seam))
}

fn successor_inputs(
    drain_ref: &Reference,
    seam: &SegmentCheckpointSummary,
) -> Result<(Reference, Reference, Value)> {
    let scope = &EPOCH230_99633916_DISK;
    let root = Path::new(VERIFICATION);
    let drain = drain_ref.read()?;
    let terminal_ref = member(
        &drain,
        "producer_terminal",
        &Path::new(scope.state).join("terminal.json"),
    )?;
    let terminal = terminal_ref.read()?;
    let proof = member(&drain, "completion", &root.join("completion.json"))?;
    let completed = proof.read()?;
    let launch_ref = member(&drain, "launch", &root.join("launch.json"))?;
    let launch = launch_ref.read()?;
    let plan_ref = Reference::new(PLAN, PLAN_SHA);
    let plan = plan_ref.read()?;
    let private = &terminal["private_output"];
    ensure!(
        drain["full_poh_verified"] == true
            && !string(&drain, "pid1_success_cursor")?.is_empty()
            && drain["publication_authorized"] == false
            && terminal["invocation_id"] == INVOCATION
            && terminal["launch"] == plan["producer"]
            && completed["schema"]
                == "foundation-epoch230-99633916-retained-private-verification-completion-v1"
            && completed["epoch"] == 230
            && completed["preparation"] == json!(plan_ref)
            && completed["producer_invocation"] == INVOCATION
            && completed["verifier_invocation"] == launch["owner"]["InvocationID"]
            && launch["owner"]["Id"] == VERIFIER
            && launch["publication_authorized"] == false
            && completed["launch"] == json!(launch_ref)
            && completed["terminal"] == json!(terminal_ref)
            && completed["archive"] == private["archive"]
            && completed["manifest"] == private["manifest"]
            && completed["verifier"] == plan["reader"]
            && completed["blocks"] == TOTAL_BLOCKS
            && completed["positions"] == TOTAL_POSITIONS
            && completed["publication_authorized"] == false,
        "epoch 230 successor lacks the exact independent full-PoH drain"
    );
    let events = private["native_events"]
        .as_array()
        .context("missing epoch 230 native Bank records")?;
    let exact = checkpoint_message(seam);
    let pid = terminal["producer_pid"]
        .as_u64()
        .context("epoch 230 producer PID")?
        .to_string();
    let matching = events
        .iter()
        .filter(|row| {
            row["MESSAGE"]
                .as_str()
                .and_then(|message| message.split_once("] "))
                .is_some_and(|(prefix, body)| {
                    prefix.ends_with(" INFO  jetstreamer_node::historical_replay")
                        && body == exact.as_str()
                })
                && row["_SYSTEMD_INVOCATION_ID"] == INVOCATION
                && row["_SYSTEMD_UNIT"] == scope.unit
                && row["_BOOT_ID"] == terminal["boot_id"]
                && row["_EXE"] == scope.node
                && row["_PID"] == pid
                && row["_UID"] == "1000"
        })
        .collect::<Vec<_>>();
    let [bank] = matching.as_slice() else {
        bail!("epoch 230 successor does not reproduce the exact predecessor Bank");
    };
    Ok((terminal_ref, proof, (**bank).clone()))
}

pub(in crate::terminal) fn compare_epoch230_99633916_overlap(drain_sha: &str) -> Result<Value> {
    require_root()?;
    let prior = &EPOCH230_99625903_RETAINED;
    let next = &EPOCH230_99633916_DISK;
    let (comparison, old_ref, old_poh, seam) = previous_inputs()?;
    let drain = Reference::new(
        Path::new(VERIFICATION).join("verified-drain.json"),
        drain_sha,
    );
    let (new_ref, new_poh, bank) = successor_inputs(&drain, &seam)?;
    let (old, new) = thread::scope(|threads| -> Result<_> {
        let prior_reader = threads.spawn(|| {
            capture_hourly_verified_overlap(
                prior,
                prior,
                prior.bootstrap_block,
                old_ref,
                &old_poh,
                None,
            )
        });
        let successor_reader = capture_hourly_verified_overlap(
            next,
            prior,
            prior.bootstrap_block,
            new_ref,
            &new_poh,
            None,
        );
        let old = prior_reader
            .join()
            .map_err(|_| anyhow::anyhow!("epoch 230 predecessor reader panicked"))??;
        Ok((old, successor_reader?))
    })?;
    let (old, old_manifest, old_terminal, _) = old;
    let (new, new_manifest, new_terminal, _) = new;
    ensure!(
        old_manifest.terminal == seam
            && old_manifest.bootstrap == new_manifest.bootstrap
            && old.versions.first_raw == new.versions.first_raw
            && old.versions.next_raw == new.versions.next_raw,
        "epoch 230 retained bootstrap or normalized raw-write endpoints differ"
    );
    let digest = normalized::compare("epoch 230 retained 99625903 prefix", &old, &new)?;
    Ok(json!({
        "schema": "foundation-epoch230-99633916-private-overlap-v1",
        "epoch": 230,
        "prior_comparison": comparison,
        "predecessor": old_terminal,
        "successor": new_terminal,
        "predecessor_verification": old_poh,
        "successor_verification": new_poh,
        "successor_verification_drain": drain,
        "first": prior.first_record,
        "last": prior.last,
        "positions": POSITIONS,
        "blocks": BLOCKS,
        "bank": seam,
        "successor_bank_event": bank,
        "normalized_sha256": sha256_hex_string(&digest),
        "strict_overlap_accepted": true,
        "publication_authorized": false,
    }))
}
