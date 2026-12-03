//! Qualify the private short epoch 169 repair against the authenticated prefix.
mod history;

use super::{
    FileIdentity, JSON_LIMIT, archive_checksum, bound_bytes, bound_json, hex, open,
    original_view::{RetainedExtent, derive_for, open_for},
    segment_manifest::{HistoricalSegmentManifest, SegmentCheckpointSummary, sha256_hex_string},
    unchanged, validate_provenance,
};
use anyhow::{Context, Result, anyhow, ensure};
use history::History;
use jetstreamer_horizon::archive::ArchiveReader;
use serde::Deserialize;
use serde_json::{Value, json};
use solana_hash::Hash;
use std::{
    fs::OpenOptions,
    io::{Read, Seek},
    ops::Range,
    os::unix::fs::OpenOptionsExt,
    path::{Path, PathBuf},
};

const EPOCH: u64 = 169;
const ORIGIN: u64 = 73_184_042;
const BOOTSTRAP: u64 = 73_231_504;
const FIRST: u64 = BOOTSTRAP + 1;
const RETAINED_LAST: u64 = 73_238_313;
const LAST: u64 = 73_238_440;
const RETAINED_IDENTITY: FileIdentity = FileIdentity {
    device: 64512,
    inode: 119490871,
    bytes: 14_834_148_507,
    mtime_ns: 1796266129727643870,
    ctime_ns: 1796266129727643870,
};
const RETAINED: &str = "/home/sol/.jetstreamer-private/epoch169-bridge-73184041-20261202-v1/v158/epoch-169-through-73238440.jet";
const RETAINED_SHA: &str = "ba9ab9cb69019c42bf61e4641ac44ce8b57d6ad0bdc5d1aad2dd474e48056c1c";
const POH: &str =
    "/home/sol/.jetstreamer-private/anza-169-retained-poh-run-20261203-v1/RETAINED_FULL_POH.json";
const POH_SHA: &str = "9733d1f6f2d3ea242e82766ebcdd597a8b779cb3482ca9970d2e970fe0c9055d";
const EXTERNAL: &str =
    "/home/sol/.jetstreamer-private/anza-169-retained-bridge-handoff-20261203-v1/EXTERNAL.json";
const EXTERNAL_SHA: &str = "8db9d586e4b1334bc58b0739b014e1051e1a83f0cc393a98b347f67eec1f9cdd";
const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/anza-169-retained-poh-run-20261203-v1/VERIFIED_REPAIR_SNAPSHOT.json";
const SNAPSHOT_CUSTODY_SHA: &str =
    "fca3d5212f3e04aad0645531ebb46cc9a4a09d25b55d94139a1bbf3d457b8767";
const SNAPSHOT_SHA: &str = "ed23f0ff43a0926ac9ca305025fbb7080c7cf17797c06ba48a78deedc491e95a";
const GENERATION: &str = "1634787429423089";
const GENESIS_SHA: &str = "133f7eaefcd59466f3b291aadd1b0d3522432072cf5b539445218c6c125ea945";
const GENESIS_HASH: &str = "5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d";
const BOOTSTRAP_ACCOUNTS: &str = "4jiNtCChrz5ebNwEtFN1v3aqJLjKeFb51kYw6BXm97is";
const BOOTSTRAP_HASH: &str = "HSvQHXmWMcawS1qrHNYqGLkU2Ukx7JzJFAJ9T1LB55HW";
const RETAINED_END_HASH: &str = "TxU5Sbvfms7DwepFB4jAJyET7yR95ju8MfSya7ptn4g";
const RIGHT_BLOCKHASH: &str = "8YjG7mYyW8jrDt566potF63gYupcckkcQ71dzL1GmfCu";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Pin {
    path: String,
    sha256: String,
}

impl Pin {
    fn read(&self) -> Result<Value> {
        bound_json(&self.path, &self.sha256)
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    repair_archive: PathBuf,
    repair_identity: FileIdentity,
    repair_manifest: Pin,
    restore_probe: Pin,
    producer_exit: Pin,
    producer_unit: String,
    producer_invocation: String,
    producer_drained: bool,
    publication_authorized: bool,
}

fn validate_exit(plan: &Plan, exit: &Value) -> Result<()> {
    ensure!(
        plan.schema == "horizon-169-short-repair-overlap-plan-v1"
            && plan.producer_drained
            && !plan.publication_authorized
            && hex(&plan.producer_invocation, 32)
            && plan.producer_unit.ends_with(".service")
            && exit["_PID"] == "1"
            && exit["UNIT"] == plan.producer_unit
            && exit["INVOCATION_ID"] == plan.producer_invocation
            && exit["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
            && exit["_BOOT_ID"].as_str().is_some_and(|boot| hex(boot, 32))
            && exit["__CURSOR"]
                .as_str()
                .is_some_and(|cursor| !cursor.is_empty()),
        "repair plan requires the drained producer's clean PID 1 exit"
    );
    Ok(())
}

fn independent_inputs() -> Result<Vec<u64>> {
    let poh = bound_json(POH, POH_SHA)?;
    let evidence = &poh["result"]["result"];
    ensure!(
        poh["invocation"] == "aa33ef33319946549be2a1a013c79f36"
            && poh["payload_verified"] == true
            && poh["publication_authorized"] == false
            && poh["native_preflight"]["archive"] == RETAINED
            && poh["result"]["archive_stamp"]
                == json!([
                    RETAINED_IDENTITY.device,
                    RETAINED_IDENTITY.inode,
                    RETAINED_IDENTITY.bytes,
                    RETAINED_IDENTITY.mtime_ns,
                    RETAINED_IDENTITY.ctime_ns,
                    1001,
                    1003,
                    0o600,
                    1
                ])
            && evidence["schema"] == "horizon-retained-buckets-full-poh-v1"
            && evidence["epoch"] == EPOCH
            && evidence["first_slot"] == ORIGIN
            && evidence["declared_slots"] == LAST - ORIGIN + 1
            && evidence["retained_slots"] == RETAINED_LAST - ORIGIN + 1
            && evidence["retained_buckets"] == 424
            && evidence["retained_end_slot"] == RETAINED_LAST
            && evidence["retained_end_blockhash"] == RETAINED_END_HASH
            && evidence["plaintext_bytes"] == RETAINED_IDENTITY.bytes
            && evidence["plaintext_sha256"] == RETAINED_SHA
            && evidence["poh_recomputed_blocks"] == 48_510
            && evidence["produced_blocks"] == 48_510,
        "retained PoH proof does not bind the selected complete buckets"
    );
    let external = bound_json(EXTERNAL, EXTERNAL_SHA)?;
    let rpc = &external["rpc_blocks"];
    ensure!(
        external["rpc_commitment"] == "finalized"
            && rpc[BOOTSTRAP.to_string()]["result"]["blockhash"] == BOOTSTRAP_HASH
            && rpc[FIRST.to_string()]["result"]["parentSlot"] == BOOTSTRAP
            && rpc[FIRST.to_string()]["result"]["previousBlockhash"] == BOOTSTRAP_HASH
            && rpc[RETAINED_LAST.to_string()]["result"]["blockhash"] == RETAINED_END_HASH
            && rpc[LAST.to_string()]["result"]["blockhash"] == RIGHT_BLOCKHASH
            && rpc[(LAST + 1).to_string()]["result"]["parentSlot"] == LAST
            && rpc[(LAST + 1).to_string()]["result"]["previousBlockhash"] == RIGHT_BLOCKHASH,
        "independent finalized source does not bind all three seam commitments"
    );
    let snapshot = bound_json(SNAPSHOT, SNAPSHOT_CUSTODY_SHA)?;
    ensure!(
        snapshot["bootstrap_slot"] == BOOTSTRAP
            && snapshot["object"] == external["gcs_pinned_metadata"]
            && snapshot["object"]["generation"] == GENERATION
            && snapshot["file"]["sha256"] == SNAPSHOT_SHA
            && snapshot["publication_authorized"] == false,
        "authenticated repair snapshot custody differs"
    );
    let gap: Vec<u64> = serde_json::from_value(external["rpc_gap_slots"]["result"].clone())?;
    ensure!(
        gap.len() == 90
            && gap.windows(2).all(|pair| pair[0] < pair[1])
            && gap
                .iter()
                .all(|slot| (RETAINED_LAST + 1..=LAST).contains(slot)),
        "independent missing-position inventory differs"
    );
    Ok(gap)
}

fn validate_manifest(manifest: &HistoricalSegmentManifest, probe: &Value) -> Result<()> {
    manifest.validate()?;
    let bootstrap: SegmentCheckpointSummary =
        serde_json::from_value(probe["checkpoint"].clone()).context("restore-only Bank tuple")?;
    ensure!(
        probe["schema"] == "horizon-169-repair-native-bootstrap-v1"
            && probe["snapshot_sha256"] == SNAPSHOT_SHA
            && probe["custody_sha256"] == SNAPSHOT_CUSTODY_SHA
            && probe["genesis_sha256"] == GENESIS_SHA
            && probe["worker_sha256"] == sha256_hex_string(&manifest.worker_executable_sha256)
            && probe["natural_worker_exit"] == true
            && probe["entry_requests_sent"] == 0
            && bootstrap.slot == BOOTSTRAP
            && bootstrap.accounts_hash == BOOTSTRAP_ACCOUNTS
            && bootstrap.last_blockhash == BOOTSTRAP_HASH
            && bootstrap.slot_complete
            && bootstrap.write_count == 0
            && manifest.emitted_raw_write_versions.start == bootstrap.next_write_version
            && manifest.bootstrap == bootstrap
            && manifest
                .bootstrap_archive_sha256
                .map(|v| sha256_hex_string(&v))
                .as_deref()
                == Some(SNAPSHOT_SHA)
            && manifest.epoch == EPOCH
            && manifest.output_slot_start == FIRST
            && manifest.output_slot_end()? == LAST + 1
            && manifest.runtime.runtime_profile == "solana-v1.5.8"
            && manifest.runtime.genesis_hash == GENESIS_HASH,
        "manifest does not bind the independently restored repair Bank, worker or range"
    );
    let right = &manifest.terminal;
    ensure!(
        right.slot == LAST
            && right.slot_complete
            && right.bank_hash == "GMgP3JRAEbSDCS6You6XKvBK3wwwQu4VCFZLvNrGXSA9"
            && right.accounts_hash == "GDXFwepRMYKGWDv947uUN9cfoMpunPFDLJHn4cgJx5A5"
            && right.last_blockhash == RIGHT_BLOCKHASH
            && right.capitalization == 492_831_400_788_665_367
            && right.transaction_count == 15_190_102_167
            && right.tick_height == 4_687_260_224,
        "repair terminal does not reproduce the original right-hand Bank tuple"
    );
    Ok(())
}

struct Scope {
    epoch: u64,
    overlap: Range<u64>,
    repair: Range<u64>,
    bootstrap: Hash,
    retained_end: Hash,
    terminal: Hash,
    gap_produced: Vec<u64>,
}

fn compare_archives(
    scope: &Scope,
    mut retained: ArchiveReader<impl Read + Seek>,
    mut repair: ArchiveReader<impl Read + Seek>,
    repair_writes: &Range<u64>,
) -> Result<Value> {
    let count = scope.overlap.end - scope.overlap.start;
    let parent = (scope.overlap.start - 1, scope.bootstrap);
    retained.verify_chain = true;
    let mut original = History::new(scope.epoch, scope.overlap.clone(), parent, None);
    let seen = retained.read_slots(scope.overlap.start, count, &mut original)?;
    let original = original
        .finish(seen, (scope.overlap.end - 1, scope.retained_end))
        .context("retained overlap")?;

    repair.verify_chain = true;
    ensure!(
        repair.has_complete_slot_coverage()?,
        "repair archive does not cover its complete declared scope"
    );
    let mut candidate = History::new(
        scope.epoch,
        scope.repair.clone(),
        parent,
        Some(scope.repair.clone()),
    );
    let seen = repair.read_slots(
        scope.repair.start,
        scope.repair.end - scope.repair.start,
        &mut candidate,
    )?;
    let candidate = candidate
        .finish(seen, (scope.repair.end - 1, scope.terminal))
        .context("closed repair archive")?;
    ensure!(
        &candidate.raw_writes == repair_writes,
        "repair write cursor differs from its native terminal manifest"
    );

    ensure!(
        candidate
            .frames
            .iter()
            .filter(|frame| frame.slot >= scope.overlap.end && frame.produced)
            .map(|frame| frame.slot)
            .eq(scope.gap_produced.iter().copied()),
        "repair tail has different independently finalized produced positions"
    );
    let (digest, writes) =
        history::compare(&original.frames, &candidate.frames, scope.overlap.clone())?;
    Ok(json!({
        "sha256": sha256_hex_string(&digest),
        "positions": count,
        "tail_produced_positions": scope.gap_produced.len(),
        "tail_skipped_positions": scope.repair.end - scope.overlap.end - scope.gap_produced.len() as u64,
        "account_writes": writes,
        "retained_overlap_writes": original.raw_writes,
        "repair_overlap_writes": candidate.raw_writes.start..candidate.raw_writes.start + writes,
        "repair_all_writes": candidate.raw_writes,
        "retained_payload_buckets_loaded": retained.bucket_loads(),
        "repair_payload_buckets_loaded": repair.bucket_loads(),
    }))
}

pub(super) fn compare(plan_path: &Path, plan_sha256: &str) -> Result<Value> {
    let plan: Plan =
        serde_json::from_slice(&bound_bytes(plan_path, plan_sha256, JSON_LIMIT, true)?)?;
    validate_exit(&plan, &plan.producer_exit.read()?)?;
    let gap_produced = independent_inputs()?;
    let manifest_path = Path::new(&plan.repair_manifest.path);
    ensure!(
        manifest_path == plan.repair_archive.with_extension("jet.segment.json"),
        "repair manifest is not adjacent to the selected archive"
    );
    let manifest: HistoricalSegmentManifest = serde_json::from_slice(&bound_bytes(
        manifest_path,
        &plan.repair_manifest.sha256,
        JSON_LIMIT,
        false,
    )?)?;
    validate_manifest(&manifest, &plan.restore_probe.read()?)?;

    let retained_path = Path::new(RETAINED);
    ensure!(
        retained_path.canonicalize()? == retained_path,
        "indirect retained archive"
    );
    let retained = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOATIME | libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(retained_path)?;
    ensure!(
        FileIdentity::read(&retained)? == RETAINED_IDENTITY,
        "different retained bridge inode"
    );
    let extent = RetainedExtent {
        epoch: EPOCH,
        first: ORIGIN,
        declared: LAST - ORIGIN + 1,
        width: 128,
        buckets: 424,
        bytes: RETAINED_IDENTITY.bytes,
    };
    let trailer =
        derive_for(&retained, &extent).map_err(|error| anyhow!("retained index: {error}"))?;
    let indexed =
        open_for(&retained, &trailer, extent.bytes).map_err(|error| anyhow!("{error}"))?;

    let (repair, identity) = open(&plan.repair_archive)?;
    ensure!(
        identity == plan.repair_identity,
        "repair is not the accepted terminal inode"
    );
    let measured = archive_checksum::measure_open_archive(&repair)?;
    ensure!(
        measured.sha256 == manifest.archive_sha256,
        "repair archive digest differs from terminal"
    );
    let mut reader = ArchiveReader::open(&repair)?;
    validate_provenance(&mut reader, &manifest)?;

    let overlap = compare_archives(
        &Scope {
            epoch: EPOCH,
            overlap: FIRST..RETAINED_LAST + 1,
            repair: FIRST..LAST + 1,
            bootstrap: BOOTSTRAP_HASH.parse()?,
            retained_end: RETAINED_END_HASH.parse()?,
            terminal: RIGHT_BLOCKHASH.parse()?,
            gap_produced,
        },
        ArchiveReader::open(indexed)?,
        reader,
        &manifest.emitted_raw_write_versions,
    )?;
    unchanged(retained_path, &retained, RETAINED_IDENTITY)?;
    unchanged(&plan.repair_archive, &repair, identity)?;
    Ok(json!({
        "schema":"horizon-169-short-repair-retained-overlap-v1", "epoch":EPOCH,
        "first_slot":FIRST, "retained_last_slot":RETAINED_LAST, "repair_last_slot":LAST,
        "producer_invocation":plan.producer_invocation, "plan_sha256":plan_sha256,
        "producer_exit_sha256":plan.producer_exit.sha256,
        "retained_sha256": RETAINED_SHA, "retained_poh_receipt_sha256": POH_SHA,
        "external_source_sha256": EXTERNAL_SHA, "snapshot_generation": GENERATION,
        "snapshot_custody_sha256": SNAPSHOT_CUSTODY_SHA, "restore_probe_sha256": plan.restore_probe.sha256,
        "repair_manifest_sha256": plan.repair_manifest.sha256,
        "repair_archive_sha256": sha256_hex_string(&measured.sha256),
        "repair_identity":identity, "right_bank":manifest.terminal,
        "exact_per_account_histories":true, "overlap":overlap,
        "publication_authorized":false,
    }))
}

#[cfg(test)]
mod tests;
