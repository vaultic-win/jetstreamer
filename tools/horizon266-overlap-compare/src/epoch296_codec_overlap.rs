//! Compare complete retained buckets with the independently verified epoch 296 codec replay.
use super::*;
use crate::original_view::{RetainedExtent, derive_for, open_for};
use jetstreamer_horizon::{
    archive::{Consumption, SlotVisitor},
    block_metas::BlockNotification,
    entries::EntryRecord,
    transactions::{Transaction, VersionedMessage},
};
use lencode::prelude::Encode as _;

const FIRST: u64 = 128_102_034;
const LAST: u64 = 128_108_671;
const TERMINAL: u64 = 128_109_410;
const EPOCH_FIRST: u64 = 127_872_000;
const EPOCH_SLOTS: u64 = 432_000;
const WIDTH: u64 = 128;
const ANCHOR: &str = "5eWvmTZ2g9vHxpGi2stW1cc8xtAtWPadqzA3ZXEvLyAJ";
const OVERLAP_END_HASH: &str = "ADfDTsScy43RYUXFNdYZxxPvYnJM1sf7K9ku9F37ZK6N";
const TERMINAL_HASH: &str = "6e1dbF9GAFFMDZ7obUAyNfJPJYs534BgFaeo4qDY1fED";
const BOOTSTRAP_ACCOUNTS: &str = "B7dHpFNokFEEJP8QTebUA82xVKNCUUkWAAXrsT2zat3L";
const TERMINAL_ACCOUNTS: &str = "H2xdbNRoewUCzgHoaFFeR8QauBAJBz3XHYT9b3Uhq2zu";
const OLD_INVOCATION: &str = "e8729175fa9b434db033b87a4a557ad7";
const NEW_INVOCATION: &str = "35f121b60ddf4936b76170d8ee82b49b";
const WORKER: &str = "f548675bc4d9a35f21c54c6acfeb67f9ea3c5d8cce76cf1b6abb9d6d92357523";
const OLD_TERMINAL: &str = "/var/lib/jetstreamer/horizon296-full-retry-v2/terminal.json";
const OLD_TERMINAL_SHA: &str = "09b6539ac6bdc157dbb42c7159be99df5515093011774b260ffa331c3966c243";
const NEW_TERMINAL: &str =
    "/var/lib/jetstreamer/horizon296-codec-window-128109410-v1/terminal.json";
const NEW_LAUNCH: &str =
    "/var/lib/jetstreamer/horizon296-codec-window-128109410-v1/cadence-registration.json";
const NEW_LAUNCH_SHA: &str = "c6c88f45c8be5df53b318cb620afb38c90cc38ae7954e2ed1e45d474e27a8480";
const NEW_ARCHIVE: &str = "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128109410-v1/work/output/epoch-296-slots-128102034-128109410.jet";
const PAYLOAD_LIMIT: u64 = 4 << 30;
const CODEC_SLOT: u64 = 128_108_698;
const CODEC_BLOCKHASH: &str = "64EKiqy6k4ngS5e7tncj5xsuFFeQimmJjRRLhJdfEp6Q";
const CODEC_SIGNATURE: &str =
    "5B1J2jtgCq7VRTWZVRvuVoXdBiT42zD3HE2GCrSNBaofpAA3QjDYC93PCcMd26SHPCR1VwqgWy2TxkWhtYBzUKKb";
const CODEC_WITNESS_SHA: &str = "fdb3fbb1d1a9b4a13628a78a7e7953091982ccb72bdace143cfc4801937086b5";
const INSTRUCTION_INDEX: usize = 4;
const ACCOUNT_REFERENCES: usize = 266;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Binding {
    path: String,
    sha256: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    terminal: Binding,
    manifest: Binding,
    verification: Binding,
    segment_identity: FileIdentity,
    publication_authorized: bool,
}

fn capture<R: Read + Seek>(
    mut reader: ArchiveReader<R>,
    first: u64,
    count: u64,
    focused: bool,
) -> Result<(Overlap, u64)> {
    let header = reader.header();
    ensure!(
        header.epoch == 296
            && header.format_version == 2
            && header.slot_start == first
            && header.slot_count == count,
        "unexpected epoch 296 archive extent"
    );
    let width = u64::from(header.bucket_slots);
    let stored = reader
        .bucket_index()
        .iter()
        .filter(|bucket| {
            bucket.first_slot <= LAST && FIRST < bucket.first_slot.saturating_add(width)
        })
        .try_fold(0u64, |bytes, bucket| bytes.checked_add(bucket.len))
        .context("selected bucket bytes overflowed")?;
    ensure!(
        (1..=PAYLOAD_LIMIT).contains(&stored),
        "selected overlap buckets exceed the read budget"
    );
    reader.verify_chain = true;
    let mut result = Overlap::new(
        296,
        FIRST..LAST + 1,
        ANCHOR,
        focused.then_some(FIRST..TERMINAL + 1),
    );
    let visited = reader.read_slots(FIRST, LAST - FIRST + 1, &mut result)?;
    result.validate(visited, true)?;
    ensure!(
        result.parent_slot == LAST && result.parent_hash == OVERLAP_END_HASH,
        "overlap end differs from finalized slot 128108671"
    );
    Ok((result, stored))
}

#[derive(Default)]
struct CodecWitness {
    matching_signature: usize,
    verified_index: Option<u32>,
    canonical_block: bool,
}

impl SlotVisitor for CodecWitness {
    fn consumption(&self) -> Consumption {
        Consumption::all().without_account_updates()
    }

    fn on_transaction(&mut self, slot: u64, index: u32, tx: &Transaction) {
        if slot != CODEC_SLOT
            || tx.signatures.first().map(ToString::to_string).as_deref() != Some(CODEC_SIGNATURE)
        {
            return;
        }
        self.matching_signature += 1;
        let VersionedMessage::Legacy(message) = &tx.message else {
            return;
        };
        let Some(instruction) = message.instructions.iter().nth(INSTRUCTION_INDEX) else {
            return;
        };
        if instruction.accounts.len() != ACCOUNT_REFERENCES || tx.signatures.len() != 2 {
            return;
        }

        // The witness was encoded from the independently verified Solana wire message
        // and its finalized status, using the same native archive types.
        let mut witness = Vec::with_capacity(2048);
        if tx.signatures.encode_ext(&mut witness, None).is_ok()
            && tx.message.encode_ext(&mut witness, None).is_ok()
            && tx.status.encode_ext(&mut witness, None).is_ok()
            && sha256_hex_string(&Sha256::digest(&witness).into()) == CODEC_WITNESS_SHA
        {
            self.verified_index = Some(index);
        }
    }

    fn on_block(&mut self, block: &BlockNotification, _: &[EntryRecord]) {
        if let BlockNotification::Block(block) = block {
            self.canonical_block =
                block.slot == CODEC_SLOT && block.blockhash.to_string() == CODEC_BLOCKHASH;
        }
    }
}

fn verify_codec_transaction(file: &File) -> Result<u32> {
    let mut reader = ArchiveReader::open(file)?;
    reader.verify_chain = true;
    let mut witness = CodecWitness::default();
    let visited = reader.read_slots(CODEC_SLOT, 1, &mut witness)?;
    ensure!(
        visited == 1 && witness.matching_signature == 1 && witness.canonical_block,
        "expected one independently identified codec transaction in its finalized block"
    );
    witness
        .verified_index
        .context("codec transaction signature list, message, instruction or status differs")
}

fn terminal_role() -> Result<(Value, FileIdentity)> {
    let terminal = bound_json(OLD_TERMINAL, OLD_TERMINAL_SHA)?;
    ensure!(
        terminal["epoch"] == 296
            && terminal["invocation_id"] == OLD_INVOCATION
            && terminal["failure"]["slot"] == 128_108_698
            && terminal["guard_drained"] == true
            && terminal["publication_authorized"] == false,
        "wrong stopped epoch 296 invocation"
    );
    let signed = &terminal["evidence"]["transaction"];
    let transaction: Value = serde_json::from_slice(&bound_bytes(
        Path::new(
            signed["path"]
                .as_str()
                .context("retained transaction receipt path")?,
        ),
        signed["sha256"]
            .as_str()
            .context("retained transaction receipt SHA-256")?,
        JSON_LIMIT,
        false,
    )?)?;
    ensure!(
        transaction["slot"] == terminal["failure"]["slot"]
            && transaction["signature"] == terminal["failure"]["transaction"],
        "stopped archive identity is not bound to the recorded codec failure"
    );
    let old = transaction["failed_archive"].clone();
    let identity = serde_json::from_value(json!({
        "device":old["device"],"inode":old["inode"],"bytes":old["length"],
        "mtime_ns":old["mtime_ns"],"ctime_ns":old["ctime_ns"]
    }))?;
    Ok((old, identity))
}

pub(super) fn compare(plan_path: &Path, plan_sha: &str) -> Result<Value> {
    let plan: Plan = serde_json::from_slice(&bound_bytes(plan_path, plan_sha, JSON_LIMIT, true)?)?;
    ensure!(
        plan.schema == "foundation-epoch296-codec-window-overlap-plan-v1"
            && !plan.publication_authorized
            && plan.terminal.path == NEW_TERMINAL
            && plan.manifest.path == format!("{NEW_ARCHIVE}.segment.json"),
        "comparison plan does not bind the private codec window"
    );
    let launch = bound_json(NEW_LAUNCH, NEW_LAUNCH_SHA)?;
    let terminal = bound_json(&plan.terminal.path, &plan.terminal.sha256)?;
    ensure!(
        launch["epoch"] == 296
            && launch["invocation_id"] == NEW_INVOCATION
            && launch["worker"]["sha256"] == WORKER
            && launch["canonical_epoch_publication_authorized"] == false
            && terminal["schema"] == "foundation-epoch296-codec-window-terminal-v1"
            && terminal["state"] == "checkpoint-verified"
            && terminal["invocation_id"] == NEW_INVOCATION
            && terminal["launch"] == json!({"path":NEW_LAUNCH,"sha256":NEW_LAUNCH_SHA})
            && terminal["guard_drained"] == true
            && terminal["canonical_epoch_publication_authorized"] == false,
        "bounded producer has not passed the checkpoint and guard drain"
    );
    let manifest: HistoricalSegmentManifest = serde_json::from_slice(&bound_bytes(
        Path::new(&plan.manifest.path),
        &plan.manifest.sha256,
        JSON_LIMIT,
        false,
    )?)?;
    manifest.validate()?;
    ensure!(
        manifest.epoch == 296
            && manifest.output_slot_start == FIRST
            && manifest.output_slot_end()? == TERMINAL + 1
            && manifest.bootstrap.slot == FIRST - 1
            && manifest.bootstrap.accounts_hash == BOOTSTRAP_ACCOUNTS
            && manifest.bootstrap.last_blockhash == ANCHOR
            && manifest.terminal.slot == TERMINAL
            && manifest.terminal.accounts_hash == TERMINAL_ACCOUNTS
            && manifest.terminal.last_blockhash == TERMINAL_HASH
            && manifest.runtime.runtime_profile == "solana-v1.8.11"
            && manifest.runtime.runtime_revision == RUNTIME_REVISION
            && manifest.runtime.runtime_admission == SegmentRuntimeAdmission::Candidate
            && manifest.runtime.genesis_hash == GENESIS
            && sha256_hex_string(&manifest.worker_executable_sha256) == WORKER,
        "segment manifest differs from the bound bootstrap, worker or terminal"
    );
    let segment_sha = sha256_hex_string(&manifest.archive_sha256);
    let full = bound_json(&plan.verification.path, &plan.verification.sha256)?;
    ensure!(
        full["schema"] == "foundation-epoch296-codec-window-full-verification-v1"
            && full["epoch"] == 296
            && full["producer_invocation"] == NEW_INVOCATION
            && full["verified"] == true
            && full["publication_authorized"] == false
            && full["archive"]["path"] == NEW_ARCHIVE
            && full["archive"]["sha256"] == segment_sha
            && full["archive"]["identity"] == serde_json::to_value(plan.segment_identity)?
            && full["manifest"] == json!({"path":plan.manifest.path,"sha256":plan.manifest.sha256})
            && full["terminal"] == json!({"path":plan.terminal.path,"sha256":plan.terminal.sha256}),
        "independent full verification does not bind the same segment"
    );

    let path = Path::new(NEW_ARCHIVE);
    let (file, identity) = open(path)?;
    ensure!(
        identity == plan.segment_identity,
        "verified segment inode changed"
    );
    let mut reader = ArchiveReader::open(&file)?;
    validate_provenance(&mut reader, &manifest)?;
    let (new, new_bytes) = capture(reader, FIRST, TERMINAL - FIRST + 1, true)?;
    ensure!(
        new.versions.first_raw == Some(manifest.emitted_raw_write_versions.start)
            && new
                .versions
                .next_raw
                .is_some_and(|next| next <= manifest.emitted_raw_write_versions.end),
        "candidate write versions disagree with its independently verified manifest"
    );
    unchanged(path, &file, identity)?;

    let (source, expected) = terminal_role()?;
    let raw = Path::new(source["path"].as_str().context("retained archive path")?);
    let (old_file, actual) = open(raw)?;
    ensure!(actual == expected, "retained archive inode changed");
    let extent = RetainedExtent {
        epoch: 296,
        first: EPOCH_FIRST,
        declared: EPOCH_SLOTS,
        width: WIDTH,
        buckets: (LAST + 1 - EPOCH_FIRST) / WIDTH,
        bytes: actual.bytes,
    };
    let trailer = derive_for(&old_file, &extent).map_err(|error| anyhow::anyhow!("{error}"))?;
    let view =
        open_for(&old_file, &trailer, actual.bytes).map_err(|error| anyhow::anyhow!("{error}"))?;
    let (old, old_bytes) = capture(ArchiveReader::open(view)?, EPOCH_FIRST, EPOCH_SLOTS, false)?;
    let normalized = normalized::compare("epoch 296 codec overlap", &old, &new)?;
    let codec_transaction_index = verify_codec_transaction(&file)?;
    unchanged(raw, &old_file, expected)?;
    unchanged(path, &file, identity)?;

    Ok(json!({
        "schema":"foundation-epoch296-codec-window-overlap-v1","epoch":296,
        "first_slot":FIRST,"last_slot":LAST,"positions":LAST-FIRST+1,
        "terminal_blockhash":new.parent_hash,"normalized_sha256":sha256_hex_string(&normalized),
        "retained_invocation":OLD_INVOCATION,"producer_invocation":NEW_INVOCATION,
        "retained_selected_bucket_bytes":old_bytes,"segment_selected_bucket_bytes":new_bytes,
        "retained_raw_start":old.versions.first_raw,"retained_raw_end_exclusive":old.versions.next_raw,
        "segment_raw_start":new.versions.first_raw,"segment_raw_end_exclusive":new.versions.next_raw,
        "retained_archive_identity":expected,"segment_archive_identity":identity,
        "full_segment_verification_sha256":plan.verification.sha256,
        "retained_full_file_rehashed":false,"comparison_plan_sha256":plan_sha,
        "codec_transaction":{
            "slot":CODEC_SLOT,"sig":CODEC_SIGNATURE,"index":codec_transaction_index,
            "blockhash":CODEC_BLOCKHASH,"account_references":ACCOUNT_REFERENCES,
            "status":{"InstructionError":[INSTRUCTION_INDEX,{"Custom":6011}]},
            "encoded_signature_message_status_sha256":CODEC_WITNESS_SHA
        },
        "publication_authorized":false
    }))
}
