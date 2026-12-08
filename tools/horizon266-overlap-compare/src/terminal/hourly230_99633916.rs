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
pub(super) const RECOVERED_TERMINAL: &str = "terminal-manifest-recovery.json";
pub(super) const ORIGINAL_FAILURE: &str =
    "hourly replay manifest does not bind the recorded extent, bootstrap, worker and checkpoint";
pub(super) const UPSTREAM_REVISION: &str = "77bdb45d4af61fc687161ec06cc0178ff79726d5";
const FAILURE_SHA: &str = "88867f9a0d36065c658f8b1d0de7fca6694cc75594c33123e94c79fe5928a780";
const LAUNCH_SHA: &str = "642051033ea49a5208795f861068699183b95487a465d4b6c5a37528d854e7ca";
const DIAGNOSIS_SHA: &str = "479aec6229f362c1782947deeaa3d5a1ad6b40275b1ae7e50f25e797839f73a8";
const MANIFEST_SHA: &str = "ab5e44f77b084ade24350cf13df066734c1948d1b51cb857c03aeaa670366a4a";
const ARCHIVE_SHA: &str = "69e46868db071dd6d0371920d3ebf85da30b425e686a052a9b24b6c9a267f029";
const ARCHIVE_BYTES: u64 = 9_943_667_064;
const RECIPE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon230-99633916-retained-worker-preparation-v1/recipe.json",
    "fefcb00bdbe5bd253bd16366750c54c014c32d3a5b999ab757fb47e9f2fd3ac1",
);
const SOURCE_MANIFEST: &str =
    "/var/lib/jetstreamer/horizon230-99633916-retained-worker-preparation-v1/source.SHA256SUMS";
const ENVELOPE: &str = "historical-runtime/v1_6_20/qualification-envelope.json";
const ENVELOPE_SHA: &str = "18386026f0cabb1c1edd17510cc322999f1d592a6b8ccf7fffb8e82284968268";

fn original() -> Reference {
    Reference::new(
        Path::new(EPOCH230_99633916_DISK.state).join("terminal.json"),
        FAILURE_SHA,
    )
}

pub(super) fn diagnosis_binding() -> Reference {
    Reference::new(
        Path::new(EPOCH230_99633916_DISK.state).join("manifest-revision-diagnosis.json"),
        DIAGNOSIS_SHA,
    )
}

fn launch_binding() -> Reference {
    Reference::new(
        Path::new(EPOCH230_99633916_DISK.state).join("cadence-registration.json"),
        LAUNCH_SHA,
    )
}

pub(super) fn validate_runtime_provenance(
    scope: &Hourly,
    manifest: &HistoricalSegmentManifest,
) -> Result<()> {
    ensure!(
        manifest.runtime.generation_profile
            == format!(
                "jetstreamer-node/0.9.0/old-faithful-to-horizon-v2@{}",
                scope.revision
            ),
        "epoch 230 disk manifest has a foreign generating checkout"
    );
    Ok(())
}

pub(super) fn validate_exact_output(
    manifest: &HistoricalSegmentManifest,
    bytes: &[u8],
    archive_bytes: u64,
) -> Result<()> {
    ensure!(
        digest(bytes) == MANIFEST_SHA
            && sha256_hex_string(&manifest.archive_sha256) == ARCHIVE_SHA
            && archive_bytes == ARCHIVE_BYTES,
        "epoch 230 disk manifest or exact retained archive identity changed"
    );
    Ok(())
}

fn read_build_document(record: &Value, root_owned: bool) -> Result<Value> {
    let reference: Reference = serde_json::from_value(record.clone())?;
    Ok(serde_json::from_slice(&bound_bytes(
        &reference.path,
        &reference.sha256,
        JSON_LIMIT,
        root_owned,
    )?)?)
}

fn validate_diagnosis() -> Result<()> {
    let scope = &EPOCH230_99633916_DISK;
    let diagnosis = diagnosis_binding().read()?;
    ensure!(
        diagnosis["schema"] == "foundation-epoch230-99633916-manifest-revision-diagnosis-v1"
            && diagnosis["terminal"] == json!(original())
            && diagnosis["collector_expected_checkout_revision"] == scope.revision
            && diagnosis["pinned_upstream_runtime_revision"] == UPSTREAM_REVISION
            && diagnosis["archive_output_retained"] == true
            && diagnosis["running_producer"] == false
            && diagnosis["publication_authorized"] == false,
        "foreign epoch 230 manifest diagnosis"
    );
    let build = read_build_document(&diagnosis["worker_build"], false)?;
    let parent = read_build_document(&diagnosis["parent_build"], true)?;
    let recipe = Reference::new(RECIPE.0, RECIPE.1).read()?;
    ensure!(
        build["schema"] == "foundation-epoch230-99633916-retained-worker-build-v1"
            && build["source"] == scope.revision
            && build["worker_sha256"] == scope.worker_sha
            && build["native_tests_passed"] == 3
            && build["recipe_sha256"] == RECIPE.1
            && build["source_manifest_sha256"] == recipe["files"]["source.SHA256SUMS"]
            && build["publication_authorized"] == false
            && recipe["revision"] == scope.revision
            && recipe["publication_authorized"] == false
            && parent["source"] == scope.revision
            && parent["node"] == diagnosis["parent"]
            && parent["worker"]["sha256"] == diagnosis["worker"]["sha256"]
            && diagnosis["worker"]["sha256"] == scope.worker_sha
            && parent["publication_authorized"] == false,
        "epoch 230 worker or generating checkout no longer binds its drained build"
    );
    let source_manifest_sha = string(&build, "source_manifest_sha256")?;
    let files = bound_bytes(
        Path::new(SOURCE_MANIFEST),
        source_manifest_sha,
        JSON_LIMIT,
        true,
    )?;
    ensure!(
        std::str::from_utf8(&files)?
            .lines()
            .any(|line| line == format!("{ENVELOPE_SHA}  {ENVELOPE}")),
        "epoch 230 qualification envelope is absent from the sealed worker sources"
    );
    let envelope = Path::new(string(&recipe, "tree")?).join(ENVELOPE);
    let upstream: Value =
        serde_json::from_slice(&bound_bytes(&envelope, ENVELOPE_SHA, JSON_LIMIT, false)?)?;
    ensure!(
        upstream["upstream"]["commit"] == UPSTREAM_REVISION
            && upstream["candidate"] == "solana-v1.6.20",
        "epoch 230 worker source envelope has a foreign upstream revision"
    );
    Ok(())
}

fn validate_recovery_lineage(terminal: &Value, rejected: &Value) -> Result<()> {
    ensure!(
        rejected["state"] == "failed-needs-repair"
            && rejected["failure"] == ORIGINAL_FAILURE
            && rejected["private_output"].is_null()
            && terminal["state"] == "checkpoint-verified"
            && terminal["failure"].is_null()
            && terminal["supersedes_terminal"] == json!(original())
            && terminal["launch"] == json!(launch_binding())
            && terminal["invocation_id"] == INVOCATION
            && terminal["producer"]["ExecMainStatus"] == "0"
            && terminal["producer"]["Result"] == "success"
            && terminal["guard_drained"] == true
            && terminal["producer_drained"] == true
            && terminal["publication_authorized"] == false,
        "epoch 230 manifest recovery does not supersede its exact clean drained failure"
    );
    for field in [
        "schema",
        "epoch",
        "unit",
        "invocation_id",
        "launch",
        "pid1_exit",
        "producer",
        "producer_pid",
        "boot_id",
        "bootstrap_slot",
        "first_slot",
        "first_recorded_slot",
        "last_slot",
        "recorded_positions",
        "guard_drained",
        "producer_drained",
        "publication_authorized",
    ] {
        ensure!(
            terminal[field] == rejected[field],
            "epoch 230 manifest recovery changed {field}"
        );
    }
    let output = &terminal["private_output"];
    ensure!(
        output["native_manifest_complete_verified"] == true
            && output["independent_full_poh_verified"] == false
            && output["manifest"]["sha256"] == MANIFEST_SHA
            && output["archive"]["sha256"] == ARCHIVE_SHA
            && output["archive"]["identity"]["bytes"] == ARCHIVE_BYTES,
        "epoch 230 manifest recovery lacks its exact retained archive"
    );
    Ok(())
}

pub(super) fn validate_recovered(terminal: &Value) -> Result<()> {
    validate_recovery_lineage(terminal, &original().read()?)
}

pub(in crate::terminal) fn recover_epoch230_99633916_manifest(
    launch: &str,
    rejection: &str,
    diagnosis: &str,
) -> Result<Value> {
    require_root()?;
    ensure!(
        launch == LAUNCH_SHA && rejection == FAILURE_SHA && diagnosis == DIAGNOSIS_SHA,
        "foreign epoch 230 manifest recovery identity"
    );
    validate_diagnosis()?;
    monitor_terminal(&EPOCH230_99633916_DISK, launch, Some(original()))
}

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
    let terminal_ref: Reference = serde_json::from_value(drain["producer_terminal"].clone())?;
    let state = Path::new(scope.state);
    ensure!(
        terminal_ref.path == state.join("terminal.json")
            || terminal_ref.path == state.join(RECOVERED_TERMINAL),
        "foreign epoch 230 producer terminal receipt"
    );
    let terminal = terminal_ref.read()?;
    if terminal_ref.path == state.join(RECOVERED_TERMINAL) {
        ensure!(
            terminal["manifest_revision_diagnosis"] == json!(diagnosis_binding()),
            "epoch 230 overlap has a foreign manifest diagnosis"
        );
        validate_recovered(&terminal)?;
    } else {
        ensure!(
            terminal["supersedes_terminal"].is_null()
                && terminal["manifest_revision_diagnosis"].is_null(),
            "ordinary epoch 230 closure has recovery-only bindings"
        );
    }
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
