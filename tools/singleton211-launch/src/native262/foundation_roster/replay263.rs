//! Price the complete epoch 263 singleton from its authenticated restore and source.
use super::*;

pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch263-full-replay-roster-binding-v1";
const CHECKPOINT: u64 = 114_047_032;
const LAST: u64 = 114_047_999;
const INPUTS: &str = "/var/lib/jetstreamer/horizon263-source-qualified-v1";
const FINGERPRINT: &str = "sha256:18b45e5e4c601bc20c473bdc4d234d2e2bd64f9d7f0efe1f97b0527f82819bbc";

pub(super) fn restore_receipt() -> Bound {
    Bound::new(
        "/var/lib/jetstreamer/horizon262-foundation-roster-263-restore-v493-v3/restore-completion.json",
        "100747555d006ca78adf594f4f07d4d4c392b8cbdd9fca831f03f225471a4c87",
    )
}

pub(super) fn quote() -> Result<FullReplayQuote> {
    let source_ref = bootstrap_263_intake()?;
    let source = source_ref.sealed()?;
    let static_scope = restore263::preparation()?.sealed()?;
    let input_packet = binding(&static_scope["input_packet"])?.sealed()?;
    let parser = binding(&input_packet["proofs"]["node-parser.json"])?.sealed()?;
    let node = binding(&parser["node"])?;
    let manifest_ref = binding(&parser["preflight"])?;
    let manifest = manifest_ref.sealed()?;
    let cohort = &manifest["manifest"]["verification_cohorts"][0];
    let restore = restore_receipt().sealed()?;
    let terminal = &restore["terminal"];
    let result = binding(&terminal["native_result"])?.sealed()?;
    let bootstrap = &source["bootstrap"];
    let checkpoint = &source["checkpoints"][0];
    ensure!(
        restore["schema"] == "foundation-epoch263-guarded-restore-v1"
            && restore["epoch"] == 263
            && restore["units_drained"] == true
            && restore["worker_started"] == true
            && restore["publication_authorized"] == false
            && terminal["native_input_qualified"] == true
            && terminal["terminal_manager"]["Result"] == "success"
            && terminal["entry_replay"] == false
            && result["bootstrap_sha256"] == input_packet["files"][0]["sha256"]
            && result["bootstrap_slot"] == BOOTSTRAP_263_SLOT
            && result["accounts_hash"] == bootstrap["accounts_hash"]
            && result["worker"] == parser["worker"]
            && result["genesis_sha256"] == parser["genesis"]["sha256"]
            && result["full_accounts_commitment_verified"] == true
            && result["worker_reaped"] == true
            && manifest["manifest_fingerprint"] == FINGERPRINT
            && source["manifest_fingerprint"] == FINGERPRINT
            && parser["existing_node_accepted_sealed_263_manifest"] == true
            && cohort["first_epoch"] == 263
            && cohort["last_epoch"] == 263
            && cohort["runtime"] == source["runtime"]
            && cohort["bootstrap"]["generation"] == bootstrap["generation"]
            && cohort["root_checkpoints"][0]["generation"] == checkpoint["generation"]
            && cohort["root_checkpoints"][0]["accounts_hash"] == checkpoint["accounts_hash"]
            && checkpoint["slot"] == CHECKPOINT
            && source["first_slot"] == 113_616_000u64
            && source["last_slot"] == LAST,
        "epoch 263 replay source differs from the authenticated bootstrap restore"
    );
    for artifact in [
        node,
        binding(&parser["worker"])?,
        binding(&parser["genesis"])?,
    ] {
        artifact.artifact()?;
    }
    let overrides = binding(&parser["slot_ranges_override"])?;
    let ranges = overrides.sealed()?;
    ensure!(
        overrides.sha256 == text(&source, "override_sha256")?
            && ranges["entries"]
                .as_array()
                .is_some_and(|rows| rows.len() == 2)
            && ranges["entries"][0]["epoch"] == 262
            && ranges["entries"][1]["epoch"] == 263
            && ranges["entries"][1]["sha256"] == source["candidate_sha256"],
        "epoch 263 replay slot range bindings changed"
    );
    for entry in ranges["entries"].as_array().context("slot ranges")? {
        Bound::new(text(entry, "path")?, text(entry, "sha256")?).artifact()?;
    }
    let prior = Bound::new(FULL_REPLAY_INPUTS.0, FULL_REPLAY_INPUTS.1).sealed()?;
    let prior_index = &prior["read_only_caches"][1];
    ensure!(
        prior["epoch"] == 262
            && text(prior_index, "output_relative")?.starts_with("compact-indexes/262/"),
        "missing indexed warmup source for epoch 263"
    );
    Bound::new(text(prior_index, "path")?, text(prior_index, "sha256")?).artifact()?;
    Bound::new(
        format!("{INPUTS}/epoch-263-bafyreigxrmfqit5ucwl5kvsoqzxsy5cac2zythn24mqaszbyup7xb75erm-mainnet-slot-to-cid.index"),
        "123335ab6bdb05eb3072e0cf02ecb7a3f9201f4af17b39592a554f0aaf48dc92",
    ).artifact()?;

    // Use the same first funding envelope as the completed epoch 262 route on this worker.
    let reference = Bound::new(SIZING_REFERENCE.0, SIZING_REFERENCE.1);
    let sizing = reference.sealed()?;
    ensure!(
        sizing["unit"] == REPLAY_261,
        "epoch 263 historical sizing reference changed"
    );
    Ok(FullReplayQuote {
        epoch: 263,
        reference,
        inputs: source_ref,
        working_disk: num(&sizing, "maximum_root_physical_bytes")?,
        producer_memory: num(&sizing, "maximum_memory_bytes")?,
    })
}
