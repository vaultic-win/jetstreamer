//! Private terminal evidence and bounded overlap comparison for epoch 266.

#[allow(dead_code)]
#[path = "../../../jetstreamer-node/src/archive_checksum.rs"]
mod archive_checksum;
mod boundary;
mod bridge266_overlap;
mod checkpoint227_overlap;
mod epoch169_overlap;
mod epoch229_signed_overlap;
mod epoch288_overlap;
mod epoch296_codec_overlap;
mod normalized {
    include!(concat!(env!("OUT_DIR"), "/normalized.rs"));
}
#[allow(dead_code)]
#[path = "../../horizon266-dense-prefix/src/original_view.rs"]
mod original_view;
mod retained_prefix;
#[allow(dead_code)]
#[path = "../../../jetstreamer-node/src/segment_manifest.rs"]
mod segment_manifest;
#[allow(dead_code)]
#[path = "../../../jetstreamer-node/src/segment_progress.rs"]
mod segment_progress;
#[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
#[path = "terminal_retained230_next.rs"]
mod terminal;

use anyhow::{Context, Result, ensure};
use archive_checksum::open_regular_nofollow;
use jetstreamer_horizon::archive::{
    ArchiveProvenance, ArchiveReader, BootstrapStateKind, RuntimeAdmission,
};
use normalized::Overlap;
use segment_manifest::{
    HistoricalSegmentManifest, SegmentCheckpointSummary, SegmentRuntimeAdmission, sha256_hex_string,
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    fs::File,
    io::{self, Read, Seek, SeekFrom},
    os::unix::fs::MetadataExt,
    path::{Path, PathBuf},
};

const EPOCH: u64 = 266;
const START: u64 = 114_923_431;
const OVERLAP_END: u64 = 114_923_520;
const SEGMENT_END: u64 = 114_929_698;
const OLD_CURSOR: u64 = 187_121_877_105;
const RESTART_CURSOR: u64 = 187_129_398_665;
const SEAM_BLOCK: &str = "2AVLhEfu6PZDrYe2UC3y1G6S1QSjySS97HpdvDMB1cC6";
const WORKER_SHA: &str = "763f1aff1f752f0d9886f0f2324a73c9c66a154269d28931575744316bb2f220";
const SNAPSHOT_SHA: &str = "2eb5ef470f76a742907165d6c72d4e543c513294dc3ca6200fa3d560705fd023";
const RUNTIME_REVISION: &str = "423a4d65461e36fefb371a2f164c20c4e7ed5afa";
const GENESIS: &str = "5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d";
const RAW: &str = "/home/ubuntu/.jetstreamer-private/qualification-266-capped-bounded-v210/state/destination-3b3d36405c6940de810510759e829af5e5ec72ffc8e54a1d5eb7ba63860cfc4f/work/root-cohort-266-266/run-3483521-1795402817505873578/archives/epoch-266.jet";
const TRAILER: &str =
    "/home/ubuntu/.jetstreamer-private/epoch266-indexed-prefix.VzRlYb/index-footer.bin";
const TRAILER_SHA: &str = "7209682c763e597309eeea097c0d5f226bfe201c04e600f790c6708eb6d13bb1";
const DENSE: &str = "/home/ubuntu/.jetstreamer-private/epoch266-dense-prefix.UyIG1i/output/epoch-266-prefix-through-114923430.jet";
const DENSE_PARENT: &str = "5FMSUYMxSSJDvnSZtg6fjR5CWPyCyPSUMBLDED5QQKw1";
const SEGMENT: &str = "/home/ubuntu/.jetstreamer-private/qualification-266-hourly-overlap-114929697-v1/work/output/epoch-266-slots-114923431-114929697.jet";
const LAUNCH: &str =
    "/var/lib/jetstreamer/horizon266-hourly-overlap-114929697-runtime-v1/cadence-registration.json";
const UNIT: &str = "horizon-qualify-266-hourly-overlap-114929697-v1.service";
const RESTORE: &str =
    "/var/lib/jetstreamer/horizon266-hourly-checkpoint-runtime-v1/completion-v2.json";
const RESTORE_SHA: &str = "acc63b4e817648d1a04b83bf371088c038d27b7b98d916290110b80976812e30";
const JOURNAL: &str =
    "/var/lib/jetstreamer/horizon266-hourly-checkpoint-runtime-v1/native-result.json";
const JOURNAL_SHA: &str = "780e4fca701f28b0cee5157f975b73240a5a0be1b27584764079e6699076f8e4";
const TERMINAL_ACCOUNTS: &str = "BevfHbX1MRE8ySXdbzp8WZB5i4W1spPhbsZ8UEUhU7di";
const TERMINAL_BLOCK: &str = "2kMwZAMPiphaQsWPNKgtRrpwraXwyatcXfnEY2tHQaMm";
const ARCHIVE_READ_LIMIT: u64 = 128 << 20;
const JSON_LIMIT: u64 = 1 << 20;

#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct FileIdentity {
    device: u64,
    inode: u64,
    bytes: u64,
    mtime_ns: i64,
    ctime_ns: i64,
}

impl FileIdentity {
    fn read(file: &File) -> Result<Self> {
        let meta = file.metadata()?;
        ensure!(
            meta.is_file() && meta.nlink() == 1,
            "file is not single-link and regular"
        );
        let nanos =
            |seconds: i64, fraction: i64| seconds.checked_mul(1_000_000_000)?.checked_add(fraction);
        Ok(Self {
            device: meta.dev(),
            inode: meta.ino(),
            bytes: meta.len(),
            mtime_ns: nanos(meta.mtime(), meta.mtime_nsec()).context("mtime overflow")?,
            ctime_ns: nanos(meta.ctime(), meta.ctime_nsec()).context("ctime overflow")?,
        })
    }
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct ComparePlan {
    schema: String,
    producer_invocation: String,
    launch_sha256: String,
    segment_manifest_sha256: String,
    segment_sha256: String,
    segment_identity: FileIdentity,
    producer_exit_status: u64,
    producer_drained: bool,
    native_manifest_complete_verified: bool,
    publication_authorized: bool,
}

#[derive(Deserialize)]
struct NativeRestore {
    slot: u64,
    bank_hash: String,
    accounts_hash: String,
    last_blockhash: String,
    capitalization: u64,
    transactions_at_root: u64,
    tick_height: u64,
    slot_complete: bool,
    initialization_writes: u64,
    initialized_cursor: u64,
    next_write_version: u64,
    ticks_per_slot: u64,
    snapshot_generation: u64,
    snapshot_sha256: String,
    worker_sha256: String,
    replay_entries_sent: u64,
}

struct LimitedArchive<R> {
    source: R,
    read: u64,
}

impl<R: Read> Read for LimitedArchive<R> {
    fn read(&mut self, output: &mut [u8]) -> io::Result<usize> {
        if output.is_empty() {
            return Ok(0);
        }
        let available = usize::try_from(ARCHIVE_READ_LIMIT - self.read).unwrap();
        if available == 0 {
            return Err(io::Error::other("archive overlap read budget exhausted"));
        }
        let limit = output.len().min(available);
        let fetched = self.source.read(&mut output[..limit])?;
        self.read += fetched as u64;
        Ok(fetched)
    }
}

impl<R: Seek> Seek for LimitedArchive<R> {
    fn seek(&mut self, position: SeekFrom) -> io::Result<u64> {
        self.source.seek(position)
    }
}

fn open(path: &Path) -> Result<(File, FileIdentity)> {
    ensure!(
        path.canonicalize()? == path,
        "path is indirect: {}",
        path.display()
    );
    let file = open_regular_nofollow(path)?;
    let identity = FileIdentity::read(&file)?;
    Ok((file, identity))
}

fn unchanged(path: &Path, file: &File, expected: FileIdentity) -> Result<()> {
    ensure!(
        FileIdentity::read(file)? == expected && open(path)?.1 == expected,
        "file identity changed: {}",
        path.display()
    );
    Ok(())
}

fn hex(text: &str, length: usize) -> bool {
    text.len() == length
        && text
            .bytes()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
}

fn bound_bytes(path: &Path, expected: &str, bytes_limit: u64, root_owned: bool) -> Result<Vec<u8>> {
    ensure!(hex(expected, 64), "expected a lowercase SHA-256");
    let (file, identity) = open(path)?;
    let metadata = file.metadata()?;
    ensure!(
        !root_owned || (metadata.uid() == 0 && metadata.mode() & 0o222 == 0),
        "unsealed root evidence: {}",
        path.display()
    );
    ensure!(identity.bytes <= bytes_limit, "evidence exceeds size bound");
    let mut bytes = Vec::with_capacity(identity.bytes as usize);
    (&file).take(bytes_limit + 1).read_to_end(&mut bytes)?;
    ensure!(
        bytes.len() as u64 == identity.bytes
            && sha256_hex_string(&Sha256::digest(&bytes).into()) == expected,
        "evidence hash or length differs: {}",
        path.display()
    );
    unchanged(path, &file, identity)?;
    Ok(bytes)
}

fn bound_json(path: &str, expected: &str) -> Result<Value> {
    Ok(serde_json::from_slice(&bound_bytes(
        Path::new(path),
        expected,
        JSON_LIMIT,
        true,
    )?)?)
}

fn capture<R: Read + Seek>(
    archive: &mut ArchiveReader<LimitedArchive<R>>,
    first: u64,
    end: u64,
    anchor: &str,
    focused_envelope: bool,
) -> Result<Overlap> {
    archive.verify_chain = true;
    let envelope = focused_envelope.then_some(START..SEGMENT_END);
    let mut result = Overlap::new(EPOCH, first..end, anchor, envelope);
    let count = archive.read_slots(first, end - first, &mut result)?;
    result.validate(count, false)?;
    Ok(result)
}

fn retained() -> Result<Overlap> {
    let raw_path = Path::new(RAW);
    let (raw, raw_id) = open(raw_path)?;
    original_view::pinned_source(&raw, raw_path).map_err(|err| anyhow::anyhow!("{err}"))?;
    let trailer = bound_bytes(Path::new(TRAILER), TRAILER_SHA, 1_410, false)?;
    // Derivation reads just 90 short headers and checks the original,
    // already authenticated body identity. The indexed view never writes it.
    original_view::verify_trailer(&raw, &trailer).map_err(|err| anyhow::anyhow!("{err}"))?;
    let view = original_view::open(&raw, &trailer).map_err(|err| anyhow::anyhow!("{err}"))?;
    let mut archive = ArchiveReader::open(LimitedArchive {
        source: view,
        read: 0,
    })?;
    let raw_seam = capture(&mut archive, START - 1, START, DENSE_PARENT, false)?;
    // A second read of the final original bucket is avoided by read_slots'
    // forward continuation. It skips nonselected frame callbacks.
    let overlap = capture(&mut archive, START, OVERLAP_END, SEAM_BLOCK, false)?;
    drop(archive);
    let mut dense = open(Path::new(DENSE))?;
    ensure!(
        dense.1
            == (FileIdentity {
                device: 66305,
                inode: 21898787,
                bytes: 5060736774,
                mtime_ns: 1795775292569156586,
                ctime_ns: 1795775773813666566,
            }),
        "dense prefix no longer names the sealed conversion output"
    );
    let mut dense_reader = ArchiveReader::open(LimitedArchive {
        source: &mut dense.0,
        read: 0,
    })?;
    ensure!(
        dense_reader.header().epoch == EPOCH && dense_reader.header().slot_count == 11_431,
        "foreign dense prefix range"
    );
    let dense_seam = capture(&mut dense_reader, START - 1, START, DENSE_PARENT, false)?;
    normalized::compare("retained dense endpoint", &raw_seam, &dense_seam)?;
    ensure!(
        raw_seam.parent_hash == SEAM_BLOCK
            && raw_seam.versions.next_raw == Some(OLD_CURSOR)
            && raw_seam.versions.first_raw == dense_seam.versions.first_raw
            && raw_seam.versions.next_raw == dense_seam.versions.next_raw,
        "the dense endpoint no longer binds the retained raw cursor"
    );
    ensure!(
        overlap.versions.first_raw == Some(OLD_CURSOR),
        "original overlap does not follow its dense endpoint"
    );
    unchanged(raw_path, &raw, raw_id)?;
    unchanged(Path::new(DENSE), &dense.0, dense.1)?;
    Ok(overlap)
}

fn validate_checkpoint(
    bootstrap: &SegmentCheckpointSummary,
    restore: &NativeRestore,
) -> Result<()> {
    ensure!(
        restore.slot == START - 1
            && restore.snapshot_generation == 1641767192954871
            && restore.snapshot_sha256 == SNAPSHOT_SHA
            && restore.worker_sha256 == WORKER_SHA
            && restore.last_blockhash == SEAM_BLOCK
            && restore.capitalization == 512823375441850375
            && restore.ticks_per_slot == 64
            && restore.slot_complete
            && restore.replay_entries_sent == 0
            && restore.initialization_writes == 0
            && restore.initialized_cursor == RESTART_CURSOR
            && restore.next_write_version == RESTART_CURSOR,
        "lossless same-snapshot restore changed"
    );
    ensure!(
        bootstrap.slot == restore.slot
            && bootstrap.bank_hash == restore.bank_hash
            && bootstrap.accounts_hash == restore.accounts_hash
            && bootstrap.last_blockhash == restore.last_blockhash
            && bootstrap.capitalization == restore.capitalization
            && bootstrap.transaction_count == restore.transactions_at_root
            && bootstrap.tick_height == restore.tick_height
            && bootstrap.slot_complete
            && bootstrap.write_count == 0
            && bootstrap.next_write_version == restore.next_write_version,
        "replay bootstrap differs from the separately executed hourly restore"
    );
    Ok(())
}

fn validate_manifest(manifest: &HistoricalSegmentManifest) -> Result<()> {
    manifest.validate()?;
    ensure!(
        manifest.epoch == EPOCH
            && manifest.output_slot_start == START
            && manifest.output_slot_end()? == SEGMENT_END
            && manifest.runtime.runtime_profile == "solana-v1.8.11"
            && manifest.runtime.runtime_revision == RUNTIME_REVISION
            && manifest.runtime.runtime_admission == SegmentRuntimeAdmission::Candidate
            && manifest.runtime.genesis_hash == GENESIS
            && sha256_hex_string(&manifest.worker_executable_sha256) == WORKER_SHA
            && manifest
                .bootstrap_archive_sha256
                .is_none_or(|sha| sha256_hex_string(&sha) == SNAPSHOT_SHA)
            && manifest.terminal.slot == SEGMENT_END - 1
            && manifest.terminal.accounts_hash == TERMINAL_ACCOUNTS
            && manifest.terminal.last_blockhash == TERMINAL_BLOCK,
        "native segment manifest differs from the selected runtime or canonical terminal reference"
    );
    let restore = bound_json(RESTORE, RESTORE_SHA)?;
    let native = bound_json(JOURNAL, JOURNAL_SHA)?;
    ensure!(
        restore["native_result"] == native
            && restore["native_result_journal_bytes"]
                == json!({"path": JOURNAL, "sha256": JOURNAL_SHA}),
        "lossless restore receipt and journal differ"
    );
    validate_checkpoint(&manifest.bootstrap, &serde_json::from_value(native)?)
}

fn validate_provenance<R: Read + Seek>(
    reader: &mut ArchiveReader<R>,
    manifest: &HistoricalSegmentManifest,
) -> Result<()> {
    let Some(ArchiveProvenance::V2(provenance)) = reader.provenance()? else {
        anyhow::bail!("expected single-runtime V2 segment provenance");
    };
    let header = reader.header();
    ensure!(
        header.epoch == manifest.epoch
            && header.format_version == 2
            && header.slot_start == manifest.output_slot_start
            && header.slot_count == manifest.output_slot_count
            && provenance.base.requested_slot_start == manifest.output_slot_start
            && provenance.base.requested_slot_count == manifest.output_slot_count
            && provenance.base.runtime_profile == manifest.runtime.runtime_profile
            && provenance.base.runtime_revision == manifest.runtime.runtime_revision
            && provenance.base.runtime_admission == RuntimeAdmission::Candidate
            && provenance.base.runtime_toolchain == manifest.runtime.runtime_toolchain
            && provenance.base.genesis_hash.to_string() == manifest.runtime.genesis_hash
            && provenance.base.generation_profile == manifest.runtime.generation_profile
            && provenance.base.bootstrap_slot == manifest.bootstrap.slot
            && provenance.base.bootstrap_state_kind == BootstrapStateKind::SnapshotArchive
            && provenance.base.bootstrap_state_hash.to_string() == manifest.bootstrap.accounts_hash
            && provenance.worker_executable_sha256 == manifest.worker_executable_sha256,
        "selected archive does not carry the bound segment range and bootstrap provenance"
    );
    Ok(())
}

fn compare(plan_path: &Path, plan_sha: &str) -> Result<Value> {
    let plan: ComparePlan =
        serde_json::from_slice(&bound_bytes(plan_path, plan_sha, JSON_LIMIT, true)?)?;
    ensure!(
        plan.schema == "foundation-epoch266-private-overlap-comparison-plan-v1"
            && hex(&plan.producer_invocation, 32)
            && plan.producer_exit_status == 0
            && plan.producer_drained
            && plan.native_manifest_complete_verified
            && !plan.publication_authorized,
        "a closed, privately accepted native segment is required"
    );
    let launch = bound_json(LAUNCH, &plan.launch_sha256)?;
    ensure!(
        launch["epoch"] == EPOCH
            && launch["kind"] == "epoch266-private-hourly-overlap"
            && launch["unit"] == UNIT
            && launch["invocation_id"] == plan.producer_invocation
            && launch["worker"]["sha256"] == WORKER_SHA
            && launch["lossless_restore"]["sha256"] == RESTORE_SHA
            && launch["launched"] == true
            && launch["diagnostic_only"] == true
            && launch["canonical_epoch_publication_authorized"] == false,
        "launch does not bind this private producer and lossless restore"
    );
    let manifest_path = PathBuf::from(format!("{SEGMENT}.segment.json"));
    let manifest_bytes = bound_bytes(
        &manifest_path,
        &plan.segment_manifest_sha256,
        JSON_LIMIT,
        false,
    )?;
    let manifest: HistoricalSegmentManifest = serde_json::from_slice(&manifest_bytes)?;
    validate_manifest(&manifest)?;
    ensure!(
        sha256_hex_string(&manifest.archive_sha256) == plan.segment_sha256,
        "manifest does not carry the accepted archive digest"
    );
    let (segment, identity) = open(Path::new(SEGMENT))?;
    ensure!(
        identity == plan.segment_identity,
        "segment no longer matches its accepted immutable identity"
    );
    let mut reader = ArchiveReader::open(LimitedArchive {
        source: &segment,
        read: 0,
    })?;
    validate_provenance(&mut reader, &manifest)?;
    let new = capture(&mut reader, START, OVERLAP_END, SEAM_BLOCK, true)?;
    drop(reader);
    ensure!(
        new.versions.first_raw == Some(manifest.emitted_raw_write_versions.start)
            && new.versions.first_raw == Some(RESTART_CURSOR)
            && new
                .versions
                .next_raw
                .is_some_and(|cursor| cursor <= manifest.emitted_raw_write_versions.end),
        "restarted writes do not match the native segment's independent raw range"
    );
    let old = retained()?;
    let normalized = normalized::compare("epoch 266 overlap", &old, &new)?;
    unchanged(Path::new(SEGMENT), &segment, identity)?;
    Ok(json!({
        "schema": "foundation-epoch266-private-overlap-comparison-v1",
        "epoch": EPOCH, "first_slot": START, "last_slot": OVERLAP_END - 1,
        "slots": OVERLAP_END - START, "terminal_block_slot": new.parent_slot,
        "terminal_blockhash": new.parent_hash,
        "normalized_sha256": sha256_hex_string(&normalized),
        "recorded_predecessor_raw_start": old.versions.first_raw,
        "recorded_predecessor_raw_end_exclusive": old.versions.next_raw,
        "restarted_segment_raw_start": new.versions.first_raw,
        "restarted_segment_raw_end_exclusive": new.versions.next_raw,
        "predecessor_first_event_cursor": old.versions.first_event,
        "restarted_first_event_cursor": new.versions.first_event,
        "bootstrap_checkpoint": manifest.bootstrap, "accounts_hash_kind": "legacy_accounts_hash",
        "bootstrap_tuple_matches_separate_same_snapshot_restore": true,
        "predecessor_native_tuple_qualified": false, "full_prefix_poh_verified": false,
        "complete_segment_archive_sha256_independently_reread": false,
        "segment_manifest_sha256": plan.segment_manifest_sha256,
        "accepted_segment_archive_sha256": plan.segment_sha256,
        "comparison_plan_sha256": plan_sha, "invocation": plan.producer_invocation,
        "canonical_continuation_qualified": false, "publication_authorized": false,
    }))
}

fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let output = match args.as_slice() {
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-retained212-91664048-full-overlap-completion" => terminal::retained212_91664048_poh::completion(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-retained212-91685157-full-overlap-completion" => terminal::retained212_91685157_poh::completion(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-retained212-91692166-full-overlap-completion" => terminal::retained212_91692166_poh::completion(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-retained212-91692166-v2-full-overlap-completion" => terminal::retained212_91692166_v2_poh::completion(sha)?,
        [command, sha] if command == "check-retained212-91677935-full-overlap-completion" => terminal::retained212_91677935_poh::completion(sha)?,
        [command, sha] if command == "check-retained212-91671049-full-overlap-completion" => terminal::retained212_91671049_poh::completion(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command] if command == "qualify-retained212-91664048-poh-source" => terminal::retained212_91664048_poh::source()?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command] if command == "qualify-retained212-91685157-poh-source" => terminal::retained212_91685157_poh::source()?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command] if command == "qualify-retained212-91692166-poh-source" => terminal::retained212_91692166_poh::source()?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command] if command == "qualify-retained212-91692166-v2-poh-source" => terminal::retained212_91692166_v2_poh::source()?,
        [command] if command == "qualify-retained212-91677935-poh-source" => terminal::retained212_91677935_poh::source()?,
        [command] if command == "qualify-retained212-91671049-poh-source" => terminal::retained212_91671049_poh::source()?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-retained212-91664048-poh-terminal" => terminal::retained212_91664048_poh::terminal(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-retained212-91685157-poh-terminal" => terminal::retained212_91685157_poh::terminal(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-retained212-91692166-poh-terminal" => terminal::retained212_91692166_poh::terminal(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-retained212-91692166-v2-poh-terminal" => terminal::retained212_91692166_v2_poh::terminal(sha)?,
        [command, sha] if command == "check-retained212-91677935-poh-terminal" => terminal::retained212_91677935_poh::terminal(sha)?,
        [command, sha] if command == "check-retained212-91671049-poh-terminal" => terminal::retained212_91671049_poh::terminal(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, path, sha] if command == "check-retained212-91664048-poh-transcript" => terminal::retained212_91664048_poh::transcript(Path::new(path), sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, path, sha] if command == "check-retained212-91685157-poh-transcript" => terminal::retained212_91685157_poh::transcript(Path::new(path), sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, path, sha] if command == "check-retained212-91692166-poh-transcript" => terminal::retained212_91692166_poh::transcript(Path::new(path), sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, path, sha] if command == "check-retained212-91692166-v2-poh-transcript" => terminal::retained212_91692166_v2_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained212-91677935-poh-transcript" => terminal::retained212_91677935_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained212-91671049-poh-transcript" => terminal::retained212_91671049_poh::transcript(Path::new(path), sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, terminal_sha, poh_sha] if command == "compare-retained212-91664048-strict-overlap" => terminal::retained212_91664048_poh::overlap(terminal_sha, poh_sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, terminal_sha, poh_sha] if command == "compare-retained212-91685157-strict-overlap" => terminal::retained212_91685157_poh::overlap(terminal_sha, poh_sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, terminal_sha, poh_sha] if command == "compare-retained212-91692166-strict-overlap" => terminal::retained212_91692166_poh::overlap(terminal_sha, poh_sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, terminal_sha, poh_sha] if command == "compare-retained212-91692166-v2-strict-overlap" => terminal::retained212_91692166_v2_poh::overlap(terminal_sha, poh_sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained212-91677935-strict-overlap" => terminal::retained212_91677935_poh::overlap(terminal_sha, poh_sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained212-91671049-strict-overlap" => terminal::retained212_91671049_poh::overlap(terminal_sha, poh_sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly212-91664048-retained-disk-terminal" => terminal::monitor_hourly212_91664048_retained_disk_terminal(digest)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly212-91685157-retained-disk-terminal" => terminal::monitor_hourly212_91685157_retained_disk_terminal(digest)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly212-91692166-retained-disk-terminal" => terminal::monitor_hourly212_91692166_retained_disk_terminal(digest)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly212-91692166-retained-disk-terminal-v2" => terminal::monitor_hourly212_91692166_v2_retained_disk_terminal(digest)?,
        [command, digest] if command == "monitor-hourly212-91677935-retained-disk-terminal" => terminal::monitor_hourly212_91677935_retained_disk_terminal(digest)?,
        [command, digest] if command == "monitor-hourly212-91671049-retained-disk-terminal" => terminal::monitor_hourly212_91671049_retained_disk_terminal(digest)?,

        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-retained231-full-overlap-completion" => terminal::retained231_poh::completion(sha)?,
        [command] if command == "qualify-retained231-poh-source" => terminal::retained231_poh::source()?,
        [command, sha] if command == "check-retained231-poh-terminal" => terminal::retained231_poh::terminal(sha)?,
        [command, path, sha] if command == "check-retained231-poh-transcript" => terminal::retained231_poh::transcript(Path::new(path), sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained231-99941839-strict-overlap" => terminal::retained231_poh::overlap(terminal_sha, poh_sha)?,
        [command, sha] if ["monitor-hourly231-99941839-retained-terminal", "monitor-retained231-99941839-terminal"].contains(&command.as_str()) => terminal::monitor_hourly231_99941839_retained(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-retained231-99950049-full-overlap-completion" => terminal::retained231_99950049_poh::completion(sha)?,
        [command] if command == "qualify-retained231-99950049-poh-source" => terminal::retained231_99950049_poh::source()?,
        [command, sha] if command == "check-retained231-99950049-poh-terminal" => terminal::retained231_99950049_poh::terminal(sha)?,
        [command, path, sha] if command == "check-retained231-99950049-poh-transcript" => terminal::retained231_99950049_poh::transcript(Path::new(path), sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained231-99950049-strict-overlap" => terminal::retained231_99950049_poh::overlap(terminal_sha, poh_sha)?,
        [command, sha] if ["monitor-hourly231-99950049-retained-terminal", "monitor-retained231-99950049-terminal"].contains(&command.as_str()) => terminal::monitor_hourly231_99950049_retained(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-retained231-99958116-full-overlap-completion" => terminal::retained231_99958116_poh::completion(sha)?,
        [command] if command == "qualify-retained231-99958116-poh-source" => terminal::retained231_99958116_poh::source()?,
        [command, sha] if command == "check-retained231-99958116-poh-terminal" => terminal::retained231_99958116_poh::terminal(sha)?,
        [command, path, sha] if command == "check-retained231-99958116-poh-transcript" => terminal::retained231_99958116_poh::transcript(Path::new(path), sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained231-99958116-strict-overlap" => terminal::retained231_99958116_poh::overlap(terminal_sha, poh_sha)?,
        [command, sha] if ["monitor-hourly231-99958116-retained-terminal", "monitor-retained231-99958116-terminal"].contains(&command.as_str()) => terminal::monitor_hourly231_99958116_retained(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-retained231-99958116-retry-full-overlap-completion" => terminal::retained231_99958116_retry_poh::completion(sha)?,
        [command] if command == "qualify-retained231-99958116-retry-poh-source" => terminal::retained231_99958116_retry_poh::source()?,
        [command, sha] if command == "check-retained231-99958116-retry-poh-terminal" => terminal::retained231_99958116_retry_poh::terminal(sha)?,
        [command, path, sha] if command == "check-retained231-99958116-retry-poh-transcript" => terminal::retained231_99958116_retry_poh::transcript(Path::new(path), sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained231-99958116-retry-strict-overlap" => terminal::retained231_99958116_retry_poh::overlap(terminal_sha, poh_sha)?,
        [command, sha] if ["monitor-hourly231-99958116-retained-retry-terminal", "monitor-retained231-99958116-retry-terminal"].contains(&command.as_str()) => terminal::monitor_hourly231_99958116_retry(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-retained212-91656907-recovered-full-overlap" => terminal::strict212_recovery::completion(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-retained231-99941839-recovered-full-overlap" => terminal::strict231_recovery::completion(sha)?,
        [command, sha] if command == "check-retained212-91656907-full-overlap-completion" => terminal::retained212_91656907_poh::completion(sha)?,
        [command, sha] if command == "check-retained230-99689371-full-overlap-completion" => terminal::retained230_99689371_poh::completion(sha)?,
        [command, sha] if command == "check-retained230-99689371-retry-full-overlap-completion" => terminal::retained230_99689371_retry_poh::completion(sha)?,
        [command, sha] if command == "check-retained230-99698428-full-overlap-completion" => terminal::retained230_99698428_poh::completion(sha)?,
        [command, sha] if command == "check-retained230-99681184-full-overlap-completion" => terminal::retained230_99681184_poh::completion(sha)?,
        [command, sha] if command == "check-retained264-114149276-retry-full-overlap-completion" => terminal::retained264_114149276_retry_poh::completion(sha)?,
        [command, sha] if command == "check-retained264-114149276-startup3-full-overlap-completion" => terminal::retained264_114149276_startup3_poh::completion(sha)?,
        [command, sha] if command == "check-retained264-114156709-full-overlap-completion" => terminal::retained264_114156709_poh::completion(sha)?,
        [command, sha] if command == "check-retained264-114149276-full-overlap-completion" => terminal::retained264_114149276_poh::completion(sha)?,
        [command, sha] if command == "check-retained264-114141852-full-overlap-completion" => terminal::retained264_114141852_poh::completion(sha)?,
        [command, sha] if command == "check-retained266-115155416-full-overlap-completion" => terminal::retained266_115155416_poh::completion(sha)?,
        [command, sha] if command == "check-retained266-115161723-full-overlap-completion" => terminal::retained266_115161723_poh::completion(sha)?,
        [command, sha] if command == "check-retained266-115167580-full-overlap-completion" => terminal::retained266_115167580_poh::completion(sha)?,
        [command, sha] if command == "check-retained266-115174703-full-overlap-completion" => terminal::retained266_115174703_poh::completion(sha)?,
        [command, sha] if command == "check-retained266-115150480-full-overlap-completion" => terminal::retained266_115150480_poh::completion(sha)?,
        [command, sha] if command == "check-retained266-115143762-full-overlap-completion" => terminal::retained266_115143762_poh::completion(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command] if command == "qualify-retained212-91656907-poh-source" => terminal::retained212_91656907_poh::source()?,
        [command] if command == "qualify-retained230-99689371-poh-source" => terminal::retained230_99689371_poh::source()?,
        [command] if command == "qualify-retained230-99689371-retry-poh-source" => terminal::retained230_99689371_retry_poh::source()?,
        [command] if command == "qualify-retained230-99698428-poh-source" => terminal::retained230_99698428_poh::source()?,
        [command] if command == "qualify-retained230-99681184-poh-source" => terminal::retained230_99681184_poh::source()?,
        [command] if command == "qualify-retained264-114149276-retry-poh-source" => terminal::retained264_114149276_retry_poh::source()?,
        [command] if command == "qualify-retained264-114149276-startup3-poh-source" => terminal::retained264_114149276_startup3_poh::source()?,
        [command] if command == "qualify-retained264-114156709-poh-source" => terminal::retained264_114156709_poh::source()?,
        [command] if command == "qualify-retained264-114149276-poh-source" => terminal::retained264_114149276_poh::source()?,
        [command] if command == "qualify-retained264-114141852-poh-source" => terminal::retained264_114141852_poh::source()?,
        [command] if command == "qualify-retained266-115155416-poh-source" => terminal::retained266_115155416_poh::source()?,
        [command] if command == "qualify-retained266-115161723-poh-source" => terminal::retained266_115161723_poh::source()?,
        [command] if command == "qualify-retained266-115167580-poh-source" => terminal::retained266_115167580_poh::source()?,
        [command] if command == "qualify-retained266-115174703-poh-source" => terminal::retained266_115174703_poh::source()?,
        [command] if command == "qualify-retained266-115150480-poh-source" => terminal::retained266_115150480_poh::source()?,
        [command] if command == "qualify-retained266-115143762-poh-source" => terminal::retained266_115143762_poh::source()?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-retained212-91656907-poh-terminal" => terminal::retained212_91656907_poh::terminal(sha)?,
        [command, sha] if command == "check-retained230-99689371-poh-terminal" => terminal::retained230_99689371_poh::terminal(sha)?,
        [command, sha] if command == "check-retained230-99689371-retry-poh-terminal" => terminal::retained230_99689371_retry_poh::terminal(sha)?,
        [command, sha] if command == "check-retained230-99698428-poh-terminal" => terminal::retained230_99698428_poh::terminal(sha)?,
        [command, sha] if command == "check-retained230-99681184-poh-terminal" => terminal::retained230_99681184_poh::terminal(sha)?,
        [command, sha] if command == "check-retained264-114149276-retry-poh-terminal" => terminal::retained264_114149276_retry_poh::terminal(sha)?,
        [command, sha] if command == "check-retained264-114149276-startup3-poh-terminal" => terminal::retained264_114149276_startup3_poh::terminal(sha)?,
        [command, sha] if command == "check-retained264-114156709-poh-terminal" => terminal::retained264_114156709_poh::terminal(sha)?,
        [command, sha] if command == "check-retained264-114149276-poh-terminal" => terminal::retained264_114149276_poh::terminal(sha)?,
        [command, sha] if command == "check-retained264-114141852-poh-terminal" => terminal::retained264_114141852_poh::terminal(sha)?,
        [command, sha] if command == "check-retained266-115155416-poh-terminal" => terminal::retained266_115155416_poh::terminal(sha)?,
        [command, sha] if command == "check-retained266-115161723-poh-terminal" => terminal::retained266_115161723_poh::terminal(sha)?,
        [command, sha] if command == "check-retained266-115167580-poh-terminal" => terminal::retained266_115167580_poh::terminal(sha)?,
        [command, sha] if command == "check-retained266-115174703-poh-terminal" => terminal::retained266_115174703_poh::terminal(sha)?,
        [command, sha] if command == "check-retained266-115150480-poh-terminal" => terminal::retained266_115150480_poh::terminal(sha)?,
        [command, sha] if command == "check-retained266-115143762-poh-terminal" => terminal::retained266_115143762_poh::terminal(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, path, sha] if command == "check-retained212-91656907-poh-transcript" => terminal::retained212_91656907_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained230-99689371-poh-transcript" => terminal::retained230_99689371_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained230-99689371-retry-poh-transcript" => terminal::retained230_99689371_retry_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained230-99698428-poh-transcript" => terminal::retained230_99698428_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained230-99681184-poh-transcript" => terminal::retained230_99681184_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained264-114149276-retry-poh-transcript" => terminal::retained264_114149276_retry_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained264-114149276-startup3-poh-transcript" => terminal::retained264_114149276_startup3_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained264-114156709-poh-transcript" => terminal::retained264_114156709_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained264-114149276-poh-transcript" => terminal::retained264_114149276_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained264-114141852-poh-transcript" => terminal::retained264_114141852_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained266-115155416-poh-transcript" => terminal::retained266_115155416_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained266-115161723-poh-transcript" => terminal::retained266_115161723_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained266-115167580-poh-transcript" => terminal::retained266_115167580_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained266-115174703-poh-transcript" => terminal::retained266_115174703_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained266-115150480-poh-transcript" => terminal::retained266_115150480_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained266-115143762-poh-transcript" => terminal::retained266_115143762_poh::transcript(Path::new(path), sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, terminal_sha, poh_sha] if command == "compare-retained212-91656907-strict-overlap" => terminal::retained212_91656907_poh::overlap(terminal_sha, poh_sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained230-99689371-strict-overlap" => terminal::retained230_99689371_poh::overlap(terminal_sha, poh_sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained230-99689371-retry-strict-overlap" => terminal::retained230_99689371_retry_poh::overlap(terminal_sha, poh_sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained230-99698428-strict-overlap" => terminal::retained230_99698428_poh::overlap(terminal_sha, poh_sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained230-99681184-strict-overlap" => terminal::retained230_99681184_poh::overlap(terminal_sha, poh_sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained264-114149276-retry-strict-overlap" => terminal::retained264_114149276_retry_poh::overlap(terminal_sha, poh_sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained264-114149276-startup3-strict-overlap" => terminal::retained264_114149276_startup3_poh::overlap(terminal_sha, poh_sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained264-114156709-strict-overlap" => terminal::retained264_114156709_poh::overlap(terminal_sha, poh_sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained264-114149276-strict-overlap" => terminal::retained264_114149276_poh::overlap(terminal_sha, poh_sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained264-114141852-strict-overlap" => terminal::retained264_114141852_poh::overlap(terminal_sha, poh_sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained266-115155416-strict-overlap" => terminal::retained266_115155416_poh::overlap(terminal_sha, poh_sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained266-115161723-strict-overlap" => terminal::retained266_115161723_poh::overlap(terminal_sha, poh_sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained266-115167580-strict-overlap" => terminal::retained266_115167580_poh::overlap(terminal_sha, poh_sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained266-115174703-strict-overlap" => terminal::retained266_115174703_poh::overlap(terminal_sha, poh_sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained266-115150480-strict-overlap" => terminal::retained266_115150480_poh::overlap(terminal_sha, poh_sha)?,
        [command, terminal_sha, poh_sha] if command == "compare-retained266-115143762-strict-overlap" => terminal::retained266_115143762_poh::overlap(terminal_sha, poh_sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly212-91656907-retained-disk-terminal" => terminal::monitor_hourly212_91656907_retained_disk_terminal(digest)?,
        [command, digest] if command == "monitor-hourly230-99689371-retained-disk-terminal" => terminal::monitor_hourly230_99689371_retained_disk_terminal(digest)?,
        [command, digest] if command == "monitor-hourly230-99689371-retry-retained-disk-terminal" => terminal::monitor_hourly230_99689371_retry_retained_disk_terminal(digest)?,
        [command, digest] if command == "monitor-hourly230-99698428-retained-disk-terminal" => terminal::monitor_hourly230_99698428_retained_disk_terminal(digest)?,
        [command, digest] if command == "monitor-hourly230-99681184-retained-disk-terminal" => terminal::monitor_hourly230_99681184_retained_disk_terminal(digest)?,
        [command, digest] if command == "monitor-hourly264-114149276-retry-retained-disk-terminal" => terminal::monitor_hourly264_114149276_retry_retained_disk_terminal(digest)?,
        [command, digest] if command == "monitor-hourly264-114149276-startup3-retained-disk-terminal" => terminal::monitor_hourly264_114149276_startup3_retained_disk_terminal(digest)?,
        [command, digest] if command == "monitor-hourly264-114156709-retained-disk-terminal" => terminal::monitor_hourly264_114156709_retained_disk_terminal(digest)?,
        [command, digest] if command == "monitor-hourly264-114149276-retained-disk-terminal" => terminal::monitor_hourly264_114149276_retained_disk_terminal(digest)?,
        [command, digest] if command == "monitor-hourly264-114141852-retained-disk-terminal" => terminal::monitor_hourly264_114141852_retained_disk_terminal(digest)?,
        [command, digest] if command == "monitor-hourly266-115155416-retained-disk-terminal" => terminal::monitor_hourly266_115155416_retained_disk_terminal(digest)?,
        [command, digest] if command == "monitor-hourly266-115161723-retained-disk-terminal" => terminal::monitor_hourly266_115161723_retained_disk_terminal(digest)?,
        [command, digest] if command == "monitor-hourly266-115167580-retained-disk-terminal" => terminal::monitor_hourly266_115167580_retained_disk_terminal(digest)?,
        [command, digest] if command == "monitor-hourly266-115174703-retained-disk-terminal" => terminal::monitor_hourly266_115174703_retained_disk_terminal(digest)?,
        [command, digest] if command == "monitor-hourly266-115150480-retained-disk-terminal" => terminal::monitor_hourly266_115150480_retained_disk_terminal(digest)?,
        [command, digest] if command == "monitor-hourly266-115143762-retained-disk-terminal" => terminal::monitor_hourly266_115143762_retained_disk_terminal(digest)?,

        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-retained212-full-overlap-completion" => terminal::retained212_poh::completion(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command] if command == "qualify-retained212-poh-source" => terminal::retained212_poh::source()?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-retained212-poh-terminal" => terminal::retained212_poh::terminal(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, path, sha] if command == "check-retained212-poh-transcript" => terminal::retained212_poh::transcript(Path::new(path), sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, terminal_sha, poh_sha] if command == "compare-retained212-91649763-strict-overlap" => terminal::retained212_poh::overlap(terminal_sha, poh_sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly212-91649763-retained-disk-terminal" => terminal::monitor_hourly212_91649763_retained_disk_terminal(digest)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command] if command == "qualify-causal229-poh-source" => terminal::causal229_poh::source()?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command] if command == "qualify-later229-poh-source" => terminal::causal229_later_poh::source()?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command] if command == "qualify-third229-poh-source" => terminal::causal229_third_poh::source()?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command] if command == "qualify-fourth229-poh-source" => terminal::causal229_fourth_poh::source()?,
        [command] if command == "qualify-retained229-poh-source" => terminal::causal229_retained_poh::source()?,
        [command] if command == "qualify-fifth229-poh-source" => terminal::causal229_fifth_poh::source()?,
        [command] if command == "qualify-sixth229-poh-source" => terminal::causal229_sixth_poh::source()?,
        [command] if command == "qualify-retained229-99001853-poh-source" => terminal::causal229_99001853_poh::source()?,
        [command] if command == "qualify-retained229-99001853-v5-poh-source" => terminal::causal229_99001853_poh_v5::source()?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-causal229-poh-terminal" => terminal::causal229_poh::terminal(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-later229-poh-terminal" => terminal::causal229_later_poh::terminal(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-third229-poh-terminal" => terminal::causal229_third_poh::terminal(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "check-fourth229-poh-terminal" => terminal::causal229_fourth_poh::terminal(sha)?,
        [command, sha] if command == "check-retained229-poh-terminal" => terminal::causal229_retained_poh::terminal(sha)?,
        [command, sha] if command == "check-fifth229-poh-terminal" => terminal::causal229_fifth_poh::terminal(sha)?,
        [command, sha] if command == "check-sixth229-poh-terminal" => terminal::causal229_sixth_poh::terminal(sha)?,
        [command, sha] if command == "check-retained229-99001853-poh-terminal" => terminal::causal229_99001853_poh::terminal(sha)?,
        [command, sha] if command == "check-retained229-99001853-v5-poh-terminal" => terminal::causal229_99001853_poh_v5::terminal(sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, path, sha] if command == "check-causal229-poh-transcript" => terminal::causal229_poh::transcript(Path::new(path), sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, path, sha] if command == "check-later229-poh-transcript" => terminal::causal229_later_poh::transcript(Path::new(path), sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, path, sha] if command == "check-third229-poh-transcript" => terminal::causal229_third_poh::transcript(Path::new(path), sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, path, sha] if command == "check-fourth229-poh-transcript" => terminal::causal229_fourth_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained229-poh-transcript" => terminal::causal229_retained_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-fifth229-poh-transcript" => terminal::causal229_fifth_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-sixth229-poh-transcript" => terminal::causal229_sixth_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained229-99001853-poh-transcript" => terminal::causal229_99001853_poh::transcript(Path::new(path), sha)?,
        [command, path, sha] if command == "check-retained229-99001853-v5-poh-transcript" => terminal::causal229_99001853_poh_v5::transcript(Path::new(path), sha)?,
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly212-91593602-terminal" => {
            terminal::monitor_hourly212_91593602(digest)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command] if command == "qualify-hourly212-91593602-overlap-source" => {
            terminal::qualify_epoch212_overlap_source()?
        }

        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, terminal_sha, verification_sha] if command == "compare-hourly212-91600651-overlap" => {
            terminal::compare_epoch212_overlap(terminal_sha, verification_sha)?
        }

        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly212-91600651-terminal" => {
            terminal::monitor_hourly212_91600651(digest)?
        }

        [command, digest] if command == "monitor-hourly212-91607497-terminal" => {
            terminal::monitor_hourly212_91607497(digest)?
        }
        [command, digest] if command == "monitor-hourly212-91614338-terminal" => {
            terminal::monitor_hourly212_91614338(digest)?
        }
        [command, terminal_sha, verification_sha]
            if command == "compare-hourly212-91614338-overlap" =>
        {
            terminal::compare_hourly212_91614338_overlap(terminal_sha, verification_sha)?
        }
        [command, digest] if command == "monitor-hourly212-91621382-terminal" => {
            terminal::monitor_hourly212_91621382(digest)?
        }
        [command, digest] if command == "monitor-hourly212-91628579-terminal" => {
            terminal::monitor_hourly212_91628579(digest)?
        }
        [command, digest] if command == "monitor-hourly212-91635541-terminal" => {
            terminal::monitor_hourly212_91635541(digest)?
        }
        [command, digest] if command == "monitor-hourly212-91635541-retry-terminal" => {
            terminal::monitor_hourly212_91635541_retry(digest)?
        }
        [command, terminal_sha, verification_sha]
            if command == "compare-hourly212-91628579-overlap" =>
        {
            terminal::compare_hourly212_91628579_overlap(terminal_sha, verification_sha)?
        }
        [command, drain_sha] if command == "compare-hourly212-91635541-retained-overlap" => {
            terminal::compare_hourly212_91635541_overlap(drain_sha, false)?
        }
        [command, drain_sha, failure_sha] if command == "compare-hourly212-91635541-boundary" => {
            terminal::compare_hourly212_91635541_boundary(drain_sha, failure_sha)?
        }
        [command, drain_sha] if command == "qualify-hourly212-91635541-retained-overlap" => {
            terminal::compare_hourly212_91635541_overlap(drain_sha, true)?
        }
        [command, terminal_sha, verification_sha, mismatch_sha]
            if command == "qualify-hourly212-91628579-boundary" =>
        {
            terminal::qualify_hourly212_91628579_boundary(terminal_sha, verification_sha, mismatch_sha)?
        }
        [command, terminal_sha, verification_sha, mismatch_sha]
            if command == "qualify-hourly212-91614338-boundary" =>
        {
            terminal::qualify_epoch212_91614338_boundary(terminal_sha, verification_sha, mismatch_sha)?
        }
        [command, drain_sha] if command == "qualify-hourly264-114079612-ext4-overlap" => {
            terminal::compare_hourly264_114079612_overlap(drain_sha, true)?
        }
        [command, drain_sha] if command == "compare-hourly264-114079612-ext4-overlap" => {
            terminal::compare_hourly264_114079612_overlap(drain_sha, false)?
        }
        [command, digest] if command == "monitor-hourly224-96779826-terminal" => {
            terminal::monitor_hourly224_96779826(digest)?
        }
        [command, terminal_sha, verification_sha] if command == "compare-hourly224-96788114-overlap" => {
            terminal::compare_epoch224_overlap(terminal_sha, verification_sha)?
        }
        [command, terminal_sha, verification_sha] if command == "compare-hourly224-96788114-account-history-overlap" => {
            terminal::compare_epoch224_history_overlap(terminal_sha, verification_sha)?
        }
        [command, terminal_sha, verification_sha] if command == "compare-266-115075012-retained-overlap" => {
            bridge266_overlap::compare_115075012_retained(terminal_sha, verification_sha)?
        }
        [command, terminal_sha, verification_sha] if command == "compare-266-115080914-retained-overlap" => {
            bridge266_overlap::compare_115080914_retained(terminal_sha, verification_sha)?
        }
        [command, terminal_sha, verification_sha] if command == "compare-266-115087500-retained-overlap" => {
            bridge266_overlap::compare_115087500_retained(terminal_sha, verification_sha)?
        }
        [command, terminal_sha, verification_sha] if command == "compare-266-115093827-retained-overlap" => {
            bridge266_overlap::compare_115093827_retained(terminal_sha, verification_sha)?
        }
        [command, terminal_sha, verification_sha] if command == "compare-266-115107409-retained-overlap" => {
            bridge266_overlap::compare_115107409_retained(terminal_sha, verification_sha)?
        }
        [command, terminal_sha, verification_sha] if command == "compare-266-115114663-retained-overlap" => {
            bridge266_overlap::compare_115114663_retained(terminal_sha, verification_sha)?
        }
        [command, terminal_sha, verification_sha] if command == "compare-266-115100605-retained-overlap" => {
            bridge266_overlap::compare_115100605_retained(terminal_sha, verification_sha)?
        }
        [command, digest] if command == "monitor-hourly224-96788114-terminal" => {
            terminal::monitor_hourly224_96788114(digest)?
        }
        [command, digest] if command == "monitor-hourly224-96804790-terminal" => {
            terminal::monitor_hourly224_96804790_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly224-96804790-retry-terminal" => {
            terminal::monitor_hourly224_96804790_retry_terminal(digest)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly296-128186873-held-terminal" => {
            terminal::monitor_hourly296_128186873_held_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly296-128193392-adjacent-terminal" => {
            terminal::monitor_hourly296_128193392_adjacent_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly296-128199943-adjacent-terminal" => {
            terminal::monitor_hourly296_128199943_adjacent_terminal(digest)?
        }

        [command, digest] if command == "monitor-hourly296-128207919-adjacent-terminal" => {
            terminal::monitor_hourly296_128207919_adjacent_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly296-128215124-adjacent-terminal" => {
            terminal::monitor_hourly296_128215124_adjacent_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly296-128221989-adjacent-terminal" => {
            terminal::monitor_hourly296_128221989_adjacent_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly296-128229757-adjacent-terminal" => {
            terminal::monitor_hourly296_128229757_adjacent_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly296-128237150-adjacent-terminal" => {
            terminal::monitor_hourly296_128237150_adjacent_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly296-128245311-retained-split-terminal" => {
            terminal::monitor_hourly296_128245311_retained_split_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly264-114058310-split-terminal" => {
            terminal::monitor_hourly264_114058310_split_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly264-114058310-split-terminal-v2" => {
            terminal::monitor_hourly264_114058310_split_terminal_v2(digest)?
        }
        [command, digest] if command == "monitor-hourly264-114058310-split-terminal-v3" => {
            terminal::monitor_hourly264_114058310_split_terminal_v3(digest)?
        }
        [command, digest] if command == "monitor-hourly264-114058310-split-terminal-v4" => {
            terminal::monitor_hourly264_114058310_split_terminal_v4(digest)?
        }
        [command, digest] if command == "monitor-hourly264-114065309-split-terminal" => {
            terminal::monitor_hourly264_114065309_split_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly264-114079612-split-terminal" => {
            terminal::monitor_hourly264_114079612_split_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly264-114079612-split-terminal-v2" => {
            terminal::monitor_hourly264_114079612_oom_retry_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly264-114079612-disk-terminal" => {
            terminal::monitor_hourly264_114079612_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly264-114086812-disk-terminal" => {
            terminal::monitor_hourly264_114086812_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly264-114072666-split-terminal" => {
            terminal::monitor_hourly264_114072666_split_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly296-128258593-retained-split-terminal" => {
            terminal::monitor_hourly296_128258593_retained_split_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly296-128273877-direct-split-terminal" => {
            terminal::monitor_hourly296_128273877_direct_split_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly296-128287189-direct-split-terminal" => {
            terminal::monitor_hourly296_128287189_direct_split_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly296-128301969-direct-split-terminal" => {
            terminal::monitor_hourly296_128301969_direct_split_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly296-128311552-direct-split-terminal" => {
            terminal::monitor_hourly296_128311552_direct_split_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly296-128311552-direct-split-retry-terminal" => {
            terminal::monitor_hourly296_128311552_direct_split_retry_terminal(digest)?
        }
        [command, profile] if command == "check-hourly296-128287189-recovered-predecessor" => {
            terminal::check_hourly296_128287189_recovered_predecessor(profile)?
        }
        [command, launch, failure] if command == "recover-hourly296-128273877-cursor" => {
            terminal::recover_hourly296_128273877_cursor(launch, failure)?
        }
        [command, terminal, verification] if command == "compare-hourly296-128245311-overlap" => {
            terminal::compare_hourly296_128245311_overlap(terminal, verification)?
        }
        [command, terminal, verification] if command == "compare-hourly296-128258593-overlap" => {
            terminal::compare_hourly296_128258593_overlap(terminal, verification)?
        }
        [command, digest] if command == "monitor-hourly230-99571829-terminal" => {
            terminal::monitor_hourly230_99571829_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly230-99579782-terminal" => {
            terminal::monitor_hourly230_99579782_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly230-99579782-retry-terminal" => {
            terminal::monitor_hourly230_99579782_retry_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly230-99587581-adjacent-terminal" => {
            terminal::monitor_hourly230_99587581_adjacent_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly230-99595323-adjacent-terminal" => {
            terminal::monitor_hourly230_99595323_adjacent_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly230-99603083-adjacent-terminal" => {
            terminal::monitor_hourly230_99603083_adjacent_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly230-99610874-adjacent-terminal" => {
            terminal::monitor_hourly230_99610874_adjacent_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly230-99610874-trace-terminal" => {
            terminal::monitor_hourly230_99610874_trace_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly230-99610874-repair-terminal" => {
            terminal::monitor_hourly230_99610874_repair_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly230-99610874-cold-cursor-retry-terminal" => {
            terminal::monitor_hourly230_99610874_cold_cursor_retry_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly230-99610874-scratch-retry-terminal" => {
            terminal::monitor_hourly230_99610874_scratch_retry_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly230-99610874-scratch-retry-v4-terminal" => {
            terminal::monitor_hourly230_99610874_scratch_retry_v4_terminal(digest)?
        }

        [command, digest] if command == "monitor-hourly230-99618434-retained-terminal" => {
            terminal::monitor_hourly230_99618434_retained_terminal(digest)?
        }
        [command, digest] if command == "compare-hourly230-99625903-retained-overlap" => {
            terminal::compare_hourly230_99625903_retained_overlap(digest)?
        }
        [command, digest] if command == "monitor-hourly230-99625903-retained-terminal" => {
            terminal::monitor_hourly230_99625903_retained_terminal(digest)?
        }
        [command, digest] if command == "compare-hourly230-99633916-retained-overlap" => {
            terminal::compare_hourly230_99633916_retained_overlap(digest)?
        }
        [command, digest] if command == "monitor-hourly229-98986209-bank98979572-disk-terminal" => {
            terminal::monitor_hourly229_98986209_causal_disk_terminal(digest)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly229-98986209-bank98981869-disk-terminal" => {
            terminal::monitor_hourly229_98986209_later_causal_disk_terminal(digest)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly229-98986209-bank98984299-disk-terminal" => {
            terminal::monitor_hourly229_98986209_third_causal_disk_terminal(digest)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, sha] if command == "compare-retained229-98994104-strict-prefix" => terminal::compare_retained229_prefix(sha)?,
        [command, sha] if command == "compare-fifth229-98994104-bank98989414-strict-prefix" => terminal::compare_fifth229_prefix(sha)?,
        [command, sha] if command == "compare-sixth229-98994104-bank98989675-strict-prefix" => terminal::compare_sixth229_prefix(sha)?,
        [command, sha] if command == "compare-retained229-99001853-retained-strict-prefix" => terminal::compare_99001853_229_prefix(sha)?,
        [command, sha] if command == "compare-retained229-99001853-v5-retained-strict-prefix" => terminal::compare_99001853_229_v5_prefix(sha)?,
        [command, digest] if command == "monitor-hourly229-98986209-bank98985338-disk-terminal" => {
            terminal::monitor_hourly229_98986209_fourth_causal_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly229-98994104-retained-disk-terminal" => {
            terminal::monitor_hourly229_98994104_retained_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly229-98994104-bank98989414-disk-terminal" => {
            terminal::monitor_hourly229_98994104_fifth_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly229-98994104-bank98989675-disk-terminal" => {
            terminal::monitor_hourly229_98994104_sixth_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly229-99001853-retained-disk-terminal" => {
            terminal::monitor_hourly229_99001853_retained_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly229-99001853-retained-v5-disk-terminal" => {
            terminal::monitor_hourly229_99001853_postincident_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly229-98986209-standalone-disk-terminal" => {
            terminal::monitor_hourly229_98986209_standalone_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly229-98986209-trace-disk-terminal" => {
            terminal::monitor_hourly229_98986209_trace_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly264-114114098-standalone-disk-retry-terminal" => {
            terminal::monitor_hourly264_114114098_retry_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly264-114114098-standalone-disk-terminal" => {
            terminal::monitor_hourly264_114114098_standalone_disk_terminal(digest)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly266-115127248-recorder-disk-terminal" => {
            terminal::monitor_hourly266_115127248_recorder_disk_terminal(digest)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly266-115133733-recorder-disk-terminal" => {
            terminal::monitor_hourly266_115133733_recorder_disk_terminal(digest)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly266-115139016-recorder-disk-terminal" => {
            terminal::monitor_hourly266_115139016_recorder_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly266-115121901-recorder-disk-terminal" => {
            terminal::monitor_hourly266_115121901_recorder_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly266-115121901-standalone-disk-terminal" => {
            terminal::monitor_hourly266_115121901_standalone_disk_terminal(digest)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly230-99641735-corrected-disk-terminal" => {
            terminal::monitor_hourly230_99641735_corrected_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly264-114135306-standalone-disk-terminal" => {
            terminal::monitor_hourly264_114135306_standalone_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly264-114128536-standalone-disk-terminal" => {
            terminal::monitor_hourly264_114128536_standalone_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly264-114121424-standalone-disk-terminal" => {
            terminal::monitor_hourly264_114121424_standalone_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly212-91642648-recovered-disk-terminal" => {
            terminal::monitor_hourly212_91642648_recovered_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly230-99673304-stock-disk-terminal" => {
            terminal::monitor_hourly230_99673304_stock_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly230-99665644-stock-disk-terminal" => {
            terminal::monitor_hourly230_99665644_stock_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly230-99657573-stock-disk-terminal" => {
            terminal::monitor_hourly230_99657573_stock_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly230-99649822-stock-disk-terminal" => {
            terminal::monitor_hourly230_99649822_stock_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly230-99641735-stock-disk-terminal" => {
            terminal::monitor_hourly230_99641735_stock_disk_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly230-99633916-disk-terminal" => {
            terminal::monitor_hourly230_99633916_disk_terminal(digest)?
        }
        [command, launch, failure, diagnosis]
            if command == "recover-hourly230-99633916-manifest-terminal" =>
        {
            terminal::recover_hourly230_99633916_manifest(launch, failure, diagnosis)?
        }
        [command, digest] if command == "monitor-hourly224-96813270-terminal" => {
            terminal::monitor_hourly224_96813270_terminal(digest)?
        }
        [command, digest] if command == "monitor-hourly224-96821478-terminal" => {
            terminal::monitor_hourly224_96821478_terminal(digest)?
        }
        [command, terminal_sha, verification_sha] if command == "compare-hourly224-96821478-overlap" => {
            terminal::compare_hourly224_96821478_overlap(terminal_sha, verification_sha)?
        }
        [command, digest] if command == "compare-266-bridge-overlap" => {
            bridge266_overlap::compare(digest)?
        }
        [command, digest] if command == "compare-266-extension-overlap" => {
            bridge266_overlap::compare_extension(digest)?
        }
        [command, digest] if command == "compare-266-115013869-overlap" => {
            bridge266_overlap::compare_next_extension(digest)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "compare-266-115021104-overlap" => {
            bridge266_overlap::compare_successor_extension(digest)?
        }
        [command, digest] if command == "compare-266-115034707-overlap" => {
            bridge266_overlap::compare_115034707_extension(digest)?
        }
        [command, digest] if command == "compare-266-115040225-overlap" => {
            bridge266_overlap::compare_115040225_extension(digest)?
        }
        [command, digest] if command == "compare-266-115046201-overlap" => {
            bridge266_overlap::compare_115046201_extension(digest)?
        }
        [command, digest] if command == "compare-266-115052244-overlap" => {
            bridge266_overlap::compare_115052244_extension(digest)?
        }
        [command, digest] if command == "compare-266-115057217-overlap" => {
            bridge266_overlap::compare_115057217_extension(digest)?
        }
        [command, digest] if command == "compare-266-115063169-overlap" => {
            bridge266_overlap::compare_115063169_extension(digest)?
        }
        [command, plan, digest] if command == "compare-169-73231504-repair-overlap" => {
            epoch169_overlap::compare(Path::new(plan), digest)?
        }
        [command, tail] if command == "compare-288-retained-overlap" => {
            epoch288_overlap::compare(Path::new(tail))?
        }
        [command, predecessor, successor] if command == "compare-227-retained-overlap" => {
            checkpoint227_overlap::compare(predecessor, successor)?
        }
        [command, predecessor, successor] if command == "compare-227-repair-retained-overlap" => {
            checkpoint227_overlap::compare_repair(predecessor, successor)?
        }
        [command, predecessor, successor] if command == "compare-227-repair-boundary-overlap" => {
            checkpoint227_overlap::compare_repair_boundary(predecessor, successor)?
        }
        [command, terminal] if command == "compare-227-98111185-retained-overlap" => {
            checkpoint227_overlap::compare_98111185(terminal)?
        }
        [command, terminal] if command == "compare-227-98118328-retained-overlap" => {
            checkpoint227_overlap::compare_98118328(terminal)?
        }
        [command, terminal] if command == "compare-227-98125998-retained-overlap" => {
            checkpoint227_overlap::compare_98125998(terminal)?
        }
        [command, terminal] if command == "compare-227-98133478-retained-overlap" => {
            checkpoint227_overlap::compare_98133478(terminal)?
        }
        [command, terminal, verification] if command == "compare-227-98193743-retained-overlap" => {
            checkpoint227_overlap::compare_98193743(terminal, verification)?
        }
        [command, terminal, verification] if command == "compare-227-98201772-retained-overlap" => {
            checkpoint227_overlap::compare_98201772(terminal, verification)?
        }
        [command, terminal, verification] if command == "compare-227-98233224-retained-overlap" => {
            checkpoint227_overlap::compare_98233224(terminal, verification)?
        }
        [command, terminal, verification] if command == "compare-227-98241655-retained-overlap" => {
            checkpoint227_overlap::compare_98241655(terminal, verification)?
        }
        [command, plan, digest] if command == "compare-227-98249569-retained-overlap" => {
            checkpoint227_overlap::compare_98249569(Path::new(plan), digest)?
        }
        [command, plan, digest] if command == "compare-227-98257605-retained-overlap" => {
            checkpoint227_overlap::compare_98257605(Path::new(plan), digest)?
        }
        [command, plan, digest] if command == "compare-227-98265248-retained-overlap" => {
            checkpoint227_overlap::compare_98265248(Path::new(plan), digest)?
        }
        [command, plan, digest] if command == "compare-227-98265248-retained-overlap-v7" => {
            checkpoint227_overlap::compare_98265248_v7(Path::new(plan), digest)?
        }
        [command, terminal, verification] if command == "compare-227-98209556-retained-overlap" => {
            checkpoint227_overlap::compare_98209556(terminal, verification)?
        }
        [command, terminal] if command == "compare-227-98140845-retained-overlap" => {
            checkpoint227_overlap::compare_98140845(terminal)?
        }
        [command, digest] if command == "compare-229-signed-retained-overlap" => {
            epoch229_signed_overlap::compare(digest)?
        }
        [command, terminal, old_vote, new_vote]
            if command == "compare-229-98962939-second-repair-overlap" =>
        {
            epoch229_signed_overlap::compare_second_repair(terminal, old_vote, new_vote)?
        }
        [command, terminal, boundary] if command == "compare-229-98970796-third-repair-overlap" => {
            epoch229_signed_overlap::compare_current_repair(terminal, boundary)?
        }
        [command, terminal, boundary] if command == "compare-229-98970796-fourth-repair-overlap" => {
            epoch229_signed_overlap::compare_fourth_repair(terminal, boundary)?
        }
        [command, terminal, drain] if command == "compare-229-98978313-token-retained-overlap" => {
            epoch229_signed_overlap::compare_98978313_token(terminal, drain)?
        }
        [command, terminal, drain] if command == "compare-229-98977566-trace-retained-overlap" => {
            epoch229_signed_overlap::compare_98977566_trace(terminal, drain)?
        }
        [command, terminal] if command == "compare-229-98978468-retained-overlap" => {
            epoch229_signed_overlap::compare_98978468(terminal)?
        }
        [command, terminal] if command == "compare-229-98971814-retained-overlap" => {
            epoch229_signed_overlap::compare_98971814(terminal)?
        }
        [command] if command == "retained" => {
            let old = retained()?;
            json!({
                "schema": "foundation-epoch266-private-retained-overlap-v1",
                "epoch": EPOCH, "first_slot": START, "last_slot": OVERLAP_END - 1,
                "slots": OVERLAP_END - START, "terminal_block_slot": old.parent_slot,
                "terminal_blockhash": old.parent_hash, "dense_endpoint_matches_original": true,
                "recorded_raw_start": old.versions.first_raw, "recorded_raw_end_exclusive": old.versions.next_raw,
                "normalized_sha256": sha256_hex_string(&normalized::compare("retained scope", &old, &old)?),
                "predecessor_native_tuple_qualified": false, "publication_authorized": false,
            })
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest, destination] if command == "collect-terminal" => {
            terminal::collect(digest, Path::new(destination), None)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest, destination, exit, exit_digest] if command == "collect-terminal" => {
            terminal::collect(
                digest,
                Path::new(destination),
                Some((Path::new(exit), exit_digest)),
            )?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly231-terminal" => {
            terminal::monitor_hourly231(digest)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly231-extension-terminal" => {
            terminal::monitor_hourly231_extension(digest)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly231-extension-retry-terminal" => {
            terminal::monitor_hourly231_extension_retry(digest)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly231-following-terminal" => {
            terminal::monitor_hourly231_following(digest)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-hourly231-99841973-terminal" => {
            terminal::monitor_hourly231_99841973(digest)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "monitor-adjacent231-99849803-terminal" => {
            terminal::monitor_adjacent231_99849803(digest)?
        }
        [command, digest] if command == "monitor-adjacent231-99849803-retry-terminal" => {
            terminal::monitor_adjacent231_99849803_retry(digest)?
        }
        [command, digest] if command == "monitor-adjacent231-99857650-terminal" => {
            terminal::monitor_adjacent231_99857650(digest)?
        }
        [command, digest] if command == "monitor-adjacent231-99865367-terminal" => {
            terminal::monitor_adjacent231_99865367(digest)?
        }
        [command, digest] if command == "monitor-adjacent231-99873490-terminal" => {
            terminal::monitor_adjacent231_99873490(digest)?
        }
        [command, digest] if command == "monitor-adjacent231-99881173-terminal" => {
            terminal::monitor_adjacent231_99881173(digest)?
        }
        [command, digest] if command == "monitor-retained231-99888826-terminal" => {
            terminal::monitor_retained231_99888826(digest)?
        }
        [command, digest] if command == "monitor-retained231-99896114-terminal" => {
            terminal::monitor_retained231_99896114(digest)?
        }
        [command, digest] if command == "monitor-retained231-99904088-terminal" => {
            terminal::monitor_retained231_99904088(digest)?
        }
        [command, digest] if command == "monitor-retained231-99911642-terminal" => {
            terminal::monitor_retained231_99911642(digest)?
        }

        [command, digest] if command == "monitor-retained231-99919374-terminal" => {
            terminal::monitor_retained231_99919374(digest)?
        }
        [command, digest] if command == "monitor-retained231-99919374-repair-terminal" => {
            terminal::monitor_retained231_99919374_repair(digest)?
        }
        [command, digest] if command == "monitor-direct231-99926737-terminal" => {
            terminal::monitor_direct231_99926737(digest)?
        }
        [command, terminal, launch, verified_drain] if command == "compare-hourly231-99934488-overlap" => {
            terminal::compare_hourly231_99934488_overlap(terminal, launch, verified_drain)?
        }
        [command, digest] if command == "monitor-retained231-99934488-terminal" => {
            terminal::monitor_retained231_99934488(digest)?
        }
        [command, digest] if command == "monitor-retained231-99926737-terminal" => {
            terminal::monitor_retained231_99926737(digest)?
        }
        [command, terminal, launch, verification] if command == "compare-hourly231-99896114-overlap" => {
            terminal::compare_hourly231_99896114_overlap(terminal, launch, verification)?
        }
        [command, terminal, launch, verification] if command == "compare-hourly231-99904088-overlap" => {
            terminal::compare_hourly231_99904088_overlap(terminal, launch, verification)?
        }
        [command, terminal, launch, verification] if command == "compare-hourly231-99911642-overlap" => {
            terminal::compare_hourly231_99911642_overlap(terminal, launch, verification)?
        }

        [command, terminal, launch, verification] if command == "compare-hourly231-99919374-overlap" => {
            terminal::compare_hourly231_99919374_overlap(terminal, launch, verification)?
        }
        [command, terminal, launch, verification] if command == "compare-hourly231-99919374-repair-overlap" => {
            terminal::compare_hourly231_99919374_repair_overlap(terminal, launch, verification)?
        }
        [command, digest] if command == "monitor-retained231-99888826-retry-terminal" => {
            terminal::monitor_retained231_99888826_retry(digest)?
        }
        [command, terminal, launch, verification] if command == "compare-hourly231-99888826-retry-overlap" => {
            terminal::compare_hourly231_99888826_retry_overlap(terminal, launch, verification)?
        }
        [command, terminal, launch, verification] if command == "compare-hourly231-99888826-overlap" => {
            terminal::compare_hourly231_99888826_overlap(terminal, launch, verification)?
        }
        [command, terminal, launch] if command == "compare-hourly231-99841973-overlap" => {
            terminal::compare_hourly231_99841973_overlap(terminal, launch)?
        }
        [command, digest] if command == "monitor-hourly231-99834333-terminal" => {
            terminal::monitor_hourly231_99834333(digest)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, terminal, launch] if command == "compare-hourly231-99834333-overlap" => {
            terminal::compare_hourly231_99834333_overlap(terminal, launch)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, terminal, launch] if command == "compare-hourly231-following-overlap" => {
            terminal::compare_hourly231_following_overlap(terminal, launch)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command] if command == "qualify-hourly231-overlap-source" => {
            terminal::qualify_hourly231_overlap_source()?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest] if command == "compare-hourly231-retained-overlap" => {
            terminal::compare_hourly231_retained_overlap(digest)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, terminal, launch] if command == "compare-hourly231-retry-overlap" => {
            terminal::compare_hourly231_retry_overlap(terminal, launch)?
        }
        [command, digest, destination] if command == "capture-exit" => {
            terminal::capture_exit(digest, Path::new(destination))?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest, destination] if command == "capture-adjacent230-exit" => {
            terminal::capture_adjacent230_exit(digest, Path::new(destination))?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest, destination]
            if matches!(command.as_str(), "capture-271-streaming-exit" | "capture-271-tail-exit" | "capture-271-tail-retry-exit" | "capture-271-tail-codec-exit") =>
        {
            terminal::capture_271_exit(digest, Path::new(destination), command)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest]
            if matches!(command.as_str(), "finish-271-streaming" | "finish-271-tail" | "finish-271-tail-retry" | "finish-271-tail-codec") =>
        {
            terminal::finish_271(digest, command)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest, destination]
            if matches!(command.as_str(), "capture-window266-exit" | "capture-successor266-exit" | "capture-following266-exit" | "capture-following266-retry-exit" | "capture-next-hourly266-exit" | "capture-window114961313-exit" | "capture-window114966869-exit" | "capture-window114971743-exit" | "capture-window114977106-exit" | "capture-window114982600-exit" | "capture-window114988960-exit" | "capture-window114995346-exit" | "capture-window115002263-bridge-exit" | "capture-window115008107-extension-exit" | "capture-window115013869-extension-exit" | "capture-window115021104-extension-exit" | "capture-window115028054-extension-exit" | "capture-window115034707-extension-exit" | "capture-window115040225-extension-exit" | "capture-window115046201-extension-exit" | "capture-window115052244-extension-exit" | "capture-window115057217-extension-exit" | "capture-window115063169-extension-exit" | "capture-window115069270-adjacent-exit" | "capture-window115075012-retained-exit" | "capture-window115080914-retained-exit" | "capture-window115087500-retained-exit" | "capture-window115093827-retained-exit" | "capture-window115100605-retained-exit" | "capture-window115107409-retained-exit" | "capture-window115107409-retained-retry-exit" | "capture-window115114663-retained-exit") =>
        {
            terminal::capture_window266_exit(digest, Path::new(destination), command)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, exit, destination]
            if matches!(command.as_str(), "collect-window266-terminal" | "collect-successor266-terminal" | "collect-following266-terminal" | "collect-following266-retry-terminal" | "collect-next-hourly266-terminal" | "collect-window114961313-terminal" | "collect-window114966869-terminal" | "collect-window114971743-terminal" | "collect-window114977106-terminal" | "collect-window114982600-terminal" | "collect-window114988960-terminal" | "collect-window114995346-terminal" | "collect-window115002263-bridge-terminal" | "collect-window115008107-extension-terminal" | "collect-window115013869-extension-terminal" | "collect-window115021104-extension-terminal" | "collect-window115028054-extension-terminal" | "collect-window115034707-extension-terminal" | "collect-window115040225-extension-terminal" | "collect-window115046201-extension-terminal" | "collect-window115052244-extension-terminal" | "collect-window115057217-extension-terminal" | "collect-window115063169-extension-terminal" | "collect-window115069270-adjacent-terminal" | "collect-window115075012-retained-terminal" | "collect-window115080914-retained-terminal" | "collect-window115087500-retained-terminal" | "collect-window115093827-retained-terminal" | "collect-window115100605-retained-terminal" | "collect-window115107409-retained-terminal" | "collect-window115107409-retained-retry-terminal" | "collect-window115114663-retained-terminal") =>
        {
            terminal::collect_window266_terminal(launch, exit, Path::new(destination), command)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch]
            if command == "close-window115002263-bridge" =>
        {
            terminal::close_bridge266(launch)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch] if command == "close-window115008107-extension" => {
            terminal::close_extension266(launch)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch] if command == "close-window115013869-extension" => {
            terminal::close_next_extension266(launch)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch] if command == "close-window115021104-extension" => {
            terminal::close_extension115021104(launch)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch] if command == "close-window115028054-extension" => {
            terminal::close_extension115028054(launch)?
        }
        [command, launch] if command == "close-window115034707-extension" => {
            terminal::close_extension115034707(launch)?
        }
        [command, launch] if command == "close-window115040225-extension" => {
            terminal::close_extension115040225(launch)?
        }
        [command, launch] if command == "close-window115046201-extension" => {
            terminal::close_extension115046201(launch)?
        }
        [command, launch] if command == "close-window115052244-extension" => {
            terminal::close_extension115052244(launch)?
        }
        [command, launch] if command == "close-window115057217-extension" => {
            terminal::close_extension115057217(launch)?
        }
        [command, launch] if command == "close-window115063169-extension" => {
            terminal::close_extension115063169(launch)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch]
            if matches!(command.as_str(), "finish-window266-terminal" | "finish-successor266-terminal" | "finish-following266-terminal" | "finish-following266-retry-terminal" | "finish-next-hourly266-terminal" | "finish-window114961313-terminal" | "finish-window114966869-terminal" | "finish-window114971743-terminal" | "finish-window114977106-terminal" | "finish-window114982600-terminal" | "finish-window114988960-terminal" | "finish-window114995346-terminal" | "finish-window115002263-bridge-terminal" | "finish-window115008107-extension-terminal" | "finish-window115013869-extension-terminal" | "finish-window115021104-extension-terminal" | "finish-window115028054-extension-terminal" | "finish-window115034707-extension-terminal" | "finish-window115040225-extension-terminal" | "finish-window115046201-extension-terminal" | "finish-window115052244-extension-terminal" | "finish-window115057217-extension-terminal" | "finish-window115063169-extension-terminal" | "finish-window115069270-adjacent-terminal" | "finish-window115075012-retained-terminal" | "finish-window115080914-retained-terminal" | "finish-window115087500-retained-terminal" | "finish-window115093827-retained-terminal" | "finish-window115100605-retained-terminal" | "finish-window115107409-retained-terminal" | "finish-window115107409-retained-retry-terminal" | "finish-window115114663-retained-terminal") =>
        {
            terminal::finish_window266_terminal(launch, command)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest, destination] if command == "capture-v1627-exit" => {
            terminal::capture_v1627_exit(digest, Path::new(destination))?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation, destination] if command == "capture-next-v1627-exit" => {
            terminal::capture_next_v1627_exit(launch, invocation, Path::new(destination))?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation] if command == "finish-retry-next-v1627-terminal" => {
            terminal::finish_retry_next_v1627_terminal(launch, invocation)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation, exit, digest, destination] if command == "collect-next-v1627-terminal" => {
            terminal::collect_next_v1627_terminal(launch, invocation, Path::new(exit), digest, Path::new(destination))?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation, destination] if command == "capture-retry-next-v1627-exit" => {
            terminal::capture_retry_next_v1627_exit(launch, invocation, Path::new(destination))?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation, exit, digest, destination]
            if command == "collect-retry-next-v1627-terminal" =>
        {
            terminal::collect_retry_next_v1627_terminal(launch, invocation, Path::new(exit), digest, Path::new(destination))?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation, destination] if command == "capture-successor230-exit" => {
            terminal::capture_successor230_exit(launch, invocation, Path::new(destination))?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation, exit, digest, destination]
            if command == "collect-successor230-terminal" =>
        {
            terminal::collect_successor230_terminal(
                launch, invocation, Path::new(exit), digest, Path::new(destination),
            )?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation] if command == "finish-successor230-terminal" => {
            terminal::finish_successor230_terminal(launch, invocation)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation, destination] if command == "capture-following230-exit" => {
            terminal::capture_following230_exit(launch, invocation, Path::new(destination))?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation, exit, digest, destination]
            if command == "collect-following230-terminal" =>
        {
            terminal::collect_following230_terminal(
                launch, invocation, Path::new(exit), digest, Path::new(destination),
            )?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation] if command == "finish-following230-terminal" => {
            terminal::finish_following230_terminal(launch, invocation)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation, destination] if command == "capture-hourly230-99540161-exit" => {
            terminal::capture_hourly_99540161_230_exit(launch, invocation, Path::new(destination))?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation, exit, digest, destination]
            if command == "collect-hourly230-99540161-terminal" =>
        {
            terminal::collect_hourly_99540161_230_terminal(
                launch, invocation, Path::new(exit), digest, Path::new(destination),
            )?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation] if command == "finish-hourly230-99540161-terminal" => {
            terminal::finish_hourly_99540161_230_terminal(launch, invocation)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation, destination] if command == "capture-hourly230-99547701-exit" => {
            terminal::capture_hourly_99547701_230_exit(launch, invocation, Path::new(destination))?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation, exit, digest, destination]
            if command == "collect-hourly230-99547701-terminal" =>
        {
            terminal::collect_hourly_99547701_230_terminal(
                launch, invocation, Path::new(exit), digest, Path::new(destination),
            )?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation] if command == "finish-hourly230-99547701-terminal" => {
            terminal::finish_hourly_99547701_230_terminal(launch, invocation)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation, destination] if command == "capture-hourly230-99556007-exit" => {
            terminal::capture_hourly_99556007_230_exit(launch, invocation, Path::new(destination))?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation, exit, digest, destination]
            if command == "collect-hourly230-99556007-terminal" =>
        {
            terminal::collect_hourly_99556007_230_terminal(
                launch, invocation, Path::new(exit), digest, Path::new(destination),
            )?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation] if command == "finish-hourly230-99556007-terminal" => {
            terminal::finish_hourly_99556007_230_terminal(launch, invocation)?
        }
        [command, launch, invocation, destination] if command == "capture-hourly230-99563895-exit" => {
            terminal::capture_hourly_99563895_230_exit(launch, invocation, Path::new(destination))?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation, exit, digest, destination]
            if command == "collect-hourly230-99563895-terminal" =>
        {
            terminal::collect_hourly_99563895_230_terminal(
                launch, invocation, Path::new(exit), digest, Path::new(destination),
            )?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, invocation] if command == "finish-hourly230-99563895-terminal" => {
            terminal::finish_hourly_99563895_230_terminal(launch, invocation)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, digest, destination] if command == "capture-predecessor-exit" => {
            terminal::capture_predecessor_exit(digest, Path::new(destination))?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, exit, destination] if command == "collect-predecessor-account-histories" => {
            terminal::collect_predecessor_account_histories(launch, exit, Path::new(destination))?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch, exit, destination] if command == "collect-predecessor-terminal" => {
            terminal::collect_predecessor(launch, exit, Path::new(destination))?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch] if command == "drain-failed-predecessor-terminal" => {
            terminal::drain_failed_predecessor(launch)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, launch] if command == "finish-predecessor-terminal" => {
            terminal::finish_predecessor(launch)?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, exit, digest, destination] if command == "collect-adjacent230-terminal" => {
            terminal::collect_adjacent230_terminal(Path::new(exit), digest, Path::new(destination))?
        }
        #[cfg(feature = "epoch226-checkpoint-continuation-diagnostic")]
        [command, exit, digest, destination] if command == "collect-v1627-terminal" => {
            terminal::collect_v1627_terminal(Path::new(exit), digest, Path::new(destination))?
        }
        [command, plan, digest] if command == "compare-296-codec-window-overlap" => {
            epoch296_codec_overlap::compare(Path::new(plan), digest)?
        }
        [command, plan, digest] if command == "compare" => compare(Path::new(plan), digest)?,
        _ => anyhow::bail!(
            "usage: horizon266-overlap-compare retained | capture-exit LAUNCH_SHA256 NEW_EXIT_DIRECTORY | capture-271-streaming-exit LAUNCH_SHA256 NEW_EXIT_DIRECTORY | capture-v1627-exit LAUNCH_SHA256 NEW_EXIT_DIRECTORY | capture-next-v1627-exit LAUNCH_SHA256 INVOCATION NEW_EXIT_DIRECTORY | collect-next-v1627-terminal LAUNCH_SHA256 INVOCATION EXIT_RECEIPT EXIT_SHA256 NEW_OUTPUT_DIRECTORY | capture-retry-next-v1627-exit LAUNCH_SHA256 INVOCATION NEW_EXIT_DIRECTORY | collect-retry-next-v1627-terminal LAUNCH_SHA256 INVOCATION EXIT_RECEIPT EXIT_SHA256 NEW_OUTPUT_DIRECTORY | finish-retry-next-v1627-terminal LAUNCH_SHA256 INVOCATION | capture-adjacent230-exit LAUNCH_SHA256 NEW_EXIT_DIRECTORY | capture-window266-exit LAUNCH_SHA256 NEW_EXIT_DIRECTORY | collect-window266-terminal LAUNCH_SHA256 EXIT_SHA256 NEW_OUTPUT_DIRECTORY | finish-window266-terminal LAUNCH_SHA256 | capture-successor266-exit LAUNCH_SHA256 NEW_EXIT_DIRECTORY | collect-successor266-terminal LAUNCH_SHA256 EXIT_SHA256 NEW_OUTPUT_DIRECTORY | finish-successor266-terminal LAUNCH_SHA256 | capture-predecessor-exit LAUNCH_SHA256 NEW_EXIT_DIRECTORY | collect-predecessor-terminal LAUNCH_SHA256 EXIT_SHA256 NEW_OUTPUT_DIRECTORY | collect-predecessor-account-histories LAUNCH_SHA256 EXIT_SHA256 NEW_OUTPUT_DIRECTORY | finish-predecessor-terminal LAUNCH_SHA256 | drain-failed-predecessor-terminal LAUNCH_SHA256 | collect-v1627-terminal EXIT_RECEIPT EXIT_SHA256 NEW_OUTPUT_DIRECTORY | collect-adjacent230-terminal EXIT_RECEIPT EXIT_SHA256 NEW_OUTPUT_DIRECTORY | collect-terminal LAUNCH_SHA256 NEW_OUTPUT_DIRECTORY [EXIT_RECEIPT EXIT_SHA256] | compare-296-codec-window-overlap PLAN PLAN_SHA256 | monitor-hourly212-91593602-terminal LAUNCH_SHA256 | qualify-hourly212-91593602-overlap-source | compare-hourly212-91600651-overlap TERMINAL_SHA256 VERIFICATION_SHA256 | monitor-hourly212-91600651-terminal LAUNCH_SHA256 | compare-hourly212-91628579-overlap TERMINAL_SHA256 VERIFICATION_SHA256 | compare-hourly212-91635541-retained-overlap VERIFIED_DRAIN_SHA256 | compare-hourly212-91635541-boundary VERIFIED_DRAIN_SHA256 STRICT_FAILURE_SHA256 | qualify-hourly212-91635541-retained-overlap VERIFIED_DRAIN_SHA256 | monitor-hourly224-96779826-terminal LAUNCH_SHA256 | monitor-hourly296-128186873-held-terminal LAUNCH_SHA256 | monitor-hourly296-128193392-adjacent-terminal LAUNCH_SHA256 | monitor-hourly296-128199943-adjacent-terminal LAUNCH_SHA256 | monitor-hourly296-128207919-adjacent-terminal LAUNCH_SHA256 | monitor-hourly296-128215124-adjacent-terminal LAUNCH_SHA256 | monitor-hourly296-128221989-adjacent-terminal LAUNCH_SHA256 | monitor-hourly296-128229757-adjacent-terminal LAUNCH_SHA256 | compare PLAN PLAN_SHA256"
        ),
    };
    println!("{}", serde_json::to_string_pretty(&output)?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn restore() -> NativeRestore {
        NativeRestore {
            slot: START - 1,
            bank_hash: "bank".to_owned(),
            accounts_hash: "accounts".to_owned(),
            last_blockhash: SEAM_BLOCK.to_owned(),
            capitalization: 512823375441850375,
            transactions_at_root: 49787614573,
            tick_height: 7355099584,
            slot_complete: true,
            initialization_writes: 0,
            initialized_cursor: RESTART_CURSOR,
            next_write_version: RESTART_CURSOR,
            ticks_per_slot: 64,
            snapshot_generation: 1641767192954871,
            snapshot_sha256: SNAPSHOT_SHA.to_owned(),
            worker_sha256: WORKER_SHA.to_owned(),
            replay_entries_sent: 0,
        }
    }

    fn bootstrap(restore: &NativeRestore) -> SegmentCheckpointSummary {
        SegmentCheckpointSummary {
            slot: restore.slot,
            bank_hash: restore.bank_hash.clone(),
            accounts_hash: restore.accounts_hash.clone(),
            last_blockhash: restore.last_blockhash.clone(),
            capitalization: restore.capitalization,
            transaction_count: restore.transactions_at_root,
            tick_height: restore.tick_height,
            slot_complete: true,
            write_count: 0,
            next_write_version: restore.next_write_version,
        }
    }

    #[test]
    fn checkpoint_refuses_rounded_capitalization_and_foreign_cursor() {
        let restore = restore();
        let mut checkpoint = bootstrap(&restore);
        assert!(validate_checkpoint(&checkpoint, &restore).is_ok());
        checkpoint.capitalization += 25;
        assert!(validate_checkpoint(&checkpoint, &restore).is_err());
        checkpoint.capitalization -= 25;
        checkpoint.next_write_version = OLD_CURSOR;
        assert!(validate_checkpoint(&checkpoint, &restore).is_err());
    }

    #[test]
    fn seeking_does_not_restore_the_read_budget() {
        let mut archive = LimitedArchive {
            source: std::io::Cursor::new([1, 2, 3]),
            read: ARCHIVE_READ_LIMIT - 1,
        };
        let mut buf = [0; 3];
        assert_eq!(archive.read(&mut buf).unwrap(), 1);
        archive.seek(SeekFrom::Start(0)).unwrap();
        assert!(archive.read(&mut buf).is_err());
    }
}
