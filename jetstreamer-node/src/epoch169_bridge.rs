//! Exact private v1.5.8 replay bridging epoch 169's two retained sources.

use super::{
    QualificationPlan, SegmentCheckpointSummary,
    checkpoint_continuation::{Evidence, authenticate_service, require, sealed_bytes, sha},
    historical::{HistoricalCheckpoint, HistoricalInitialization},
};
use serde::Deserialize;
use solana_hash::Hash;
use std::{
    env, fs,
    io::ErrorKind,
    path::{Path, PathBuf},
    sync::OnceLock,
};

const UNIT: &str = "horizon-qualify-169-bridge-73184041-20261202-v1.service";
const DEST: &str = "/home/sol/.jetstreamer-private/epoch169-bridge-73184041-20261202-v1/v158";
const PROOFS: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch169-bridge-73184041-20261202-v1";
const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch169-overlap-73184041-intake-20261202-v1/snapshot-73184041-jTxf3pF1kACoTMCiL9UjZ97vmAa5RftohvVL6djGVbJ.tar.zst";
const SNAPSHOT_SHA: &str = "2c2addcfa16d757ab6a885656e1a7e4da5ce1da6c39aa4d9de348cb348b03990";
const SNAPSHOT_BYTES: u64 = 2_069_409_395;
const CUSTODY_SHA: &str = "8a121f4c8d1f503193c8f4ecb08fa276535ca06b4b331cf164efcf3e1d2d60d3";
const GENESIS_SHA: &str = "133f7eaefcd59466f3b291aadd1b0d3522432072cf5b539445218c6c125ea945";
const PREFIX_SHA: &str = "af9f54f33da5d4fed061ab696495a9067c42c76933ebcbad01b72942389a77e4";
const BOOT: u64 = 73_184_041;
const END: u64 = 73_238_440;
const BOOT_BANK: &str = "DrW7vcEKy19m4ymD5F7MnexqbKz4q4t3jLpqAApZ6v1E";
const BOOT_ACCOUNTS: &str = "jTxf3pF1kACoTMCiL9UjZ97vmAa5RftohvVL6djGVbJ";
const BOOT_POH: &str = "3jgK2ovFPPDYgH6x4QhfnF4SKNPqSqm5n5xTpSACWTYz";
const END_BANK: &str = "GMgP3JRAEbSDCS6You6XKvBK3wwwQu4VCZLvNrGXSA9";
const END_ACCOUNTS: &str = "GDXFwepRMYKGWDv947uUN9cfoMpunPFDLJHn4cgJx5A5";
const END_POH: &str = "8YjG7mYyW8jrDt566potF63gYupcckkcQ71dzL1GmfCu";

const QUALIFICATION: QualificationPlan = QualificationPlan {
    epoch: 169,
    bootstrap_slot: BOOT,
    replay_start: BOOT + 1,
    output_slot_start: BOOT + 1,
    end_inclusive: END,
};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct BootstrapProof {
    schema: String,
    snapshot_sha256: String,
    custody_sha256: String,
    genesis_sha256: String,
    worker_sha256: String,
    entry_requests_sent: u64,
    natural_worker_exit: bool,
    checkpoint: SegmentCheckpointSummary,
}

#[derive(Deserialize)]
struct PrefixProof {
    schema: String,
    source_archive_sha256: String,
    selected_archive_sha256: String,
    selected_semantic_sha256: String,
    selected_archive_bytes: u64,
    first_slot: u64,
    last_slot: u64,
    terminal_blockhash: String,
    raw_end_exclusive: u64,
    independently_decoded: bool,
    physical_archive_bytes_written: u64,
}

static PROOF: OnceLock<BootstrapProof> = OnceLock::new();

fn proof_bytes(name: &str, digest_env: &str) -> Result<Vec<u8>, String> {
    let sha256 = env::var(digest_env).map_err(|_| format!("missing {digest_env}"))?;
    let path = Path::new(PROOFS).join(name);
    sealed_bytes(&Evidence { path, sha256 }, 32 << 10)
}

fn verify_bootstrap_proof(proof: &BootstrapProof) -> Result<(), String> {
    let checkpoint = &proof.checkpoint;
    require(
        proof.schema == "horizon-169-bridge-native-bootstrap-v1"
            && proof.snapshot_sha256 == SNAPSHOT_SHA
            && proof.custody_sha256 == CUSTODY_SHA
            && proof.genesis_sha256 == GENESIS_SHA
            && sha(&proof.worker_sha256)? != [0; 32]
            && proof.entry_requests_sent == 0
            && proof.natural_worker_exit
            && checkpoint.slot == BOOT
            && checkpoint.bank_hash == BOOT_BANK
            && checkpoint.accounts_hash == BOOT_ACCOUNTS
            && checkpoint.last_blockhash == BOOT_POH
            && checkpoint.capitalization > 0
            && checkpoint.transaction_count > 0
            && checkpoint.tick_height == (BOOT + 1) * 64
            && checkpoint.slot_complete
            && checkpoint.write_count == 0,
        "unexpected independent epoch 169 bridge bootstrap proof",
    )
}

pub(super) fn validate_launch(
    qualification: Option<QualificationPlan>,
    allow_candidate_runtime: bool,
    incompatible_mode: bool,
    dest_dir: &Path,
    snapshot_archive: Option<&Path>,
    epoch_hashes: Option<&Path>,
    horizon_output: Option<&Path>,
    replay_scratch: Option<&Path>,
) -> Result<(), String> {
    let dest = Path::new(DEST);
    require(
        qualification == Some(QUALIFICATION)
            && allow_candidate_runtime
            && !incompatible_mode
            && dest_dir == dest
            && snapshot_archive == Some(Path::new(SNAPSHOT))
            && epoch_hashes == Some(dest.join("epoch-hashes-169-bridge.txt").as_path())
            && horizon_output == Some(dest.join("epoch-169-through-73238440.jet").as_path())
            && replay_scratch == Some(dest.join("scratch").as_path()),
        "epoch 169 bridge requires the exact private snapshot, interval and output paths",
    )?;
    authenticate_service(UNIT)?;
    let output = dest.join("epoch-169-through-73238440.jet");
    for path in [
        output.clone(),
        output.with_extension("jet.segment.json"),
        output.with_extension("jet.sha256"),
    ] {
        match fs::symlink_metadata(&path) {
            Err(error) if error.kind() == ErrorKind::NotFound => {}
            Err(error) => return Err(format!("cannot inspect {}: {error}", path.display())),
            Ok(_) => {
                return Err(format!(
                    "private bridge output already exists: {}",
                    path.display()
                ));
            }
        }
    }
    let prefix: PrefixProof = serde_json::from_slice(&proof_bytes(
        "PREFIX_PROOF.json",
        "HORIZON169_BRIDGE_PREFIX_PROOF_SHA256",
    )?)
    .map_err(|e| e.to_string())?;
    require(
        prefix.schema == "horizon-epoch169-private-selected-prefix-evidence-v1"
            && prefix.source_archive_sha256 == PREFIX_SHA
            && sha(&prefix.selected_archive_sha256)? != [0; 32]
            && sha(&prefix.selected_semantic_sha256)? != [0; 32]
            && prefix.selected_archive_bytes > 0
            && prefix.selected_archive_bytes < 50_432_191_681
            && prefix.first_slot == 73_008_000
            && prefix.last_slot == BOOT
            && prefix.terminal_blockhash == BOOT_POH
            && prefix.raw_end_exclusive == 53_841_982_802
            && prefix.independently_decoded
            && prefix.physical_archive_bytes_written == 0,
        "unexpected independent epoch 169 selected prefix proof",
    )?;
    let proof: BootstrapProof = serde_json::from_slice(&proof_bytes(
        "BOOTSTRAP_PROOF.json",
        "HORIZON169_BRIDGE_BOOTSTRAP_PROOF_SHA256",
    )?)
    .map_err(|e| e.to_string())?;
    verify_bootstrap_proof(&proof)?;
    PROOF
        .set(proof)
        .map_err(|_| "bootstrap proof already set".into())
}

fn expected() -> Result<&'static BootstrapProof, String> {
    PROOF
        .get()
        .ok_or_else(|| "missing sealed epoch 169 bridge bootstrap proof".into())
}

pub(super) fn snapshot_digest() -> [u8; 32] {
    sha(SNAPSHOT_SHA).expect("valid registered snapshot SHA-256")
}

pub(super) fn bind_initialization(
    initialization: HistoricalInitialization,
) -> Result<HistoricalInitialization, String> {
    let HistoricalInitialization::SnapshotArchive(mut snapshot) = initialization else {
        return Err("epoch 169 bridge requires snapshot initialization".into());
    };
    require(
        snapshot.archive_path == PathBuf::from(SNAPSHOT) && snapshot.expected_slot == BOOT,
        "epoch 169 bridge initialization disagrees with its snapshot scope",
    )?;
    snapshot.expected_archive_size = Some(SNAPSHOT_BYTES);
    snapshot.expected_archive_sha256 = Some(snapshot_digest());
    Ok(HistoricalInitialization::SnapshotArchive(snapshot))
}

pub(super) fn verify_worker(digest: [u8; 32]) -> Result<(), String> {
    require(
        digest == sha(&expected()?.worker_sha256)?,
        "epoch 169 bridge worker differs from its independent restore probe",
    )
}

pub(super) fn verify_checkpoint(checkpoint: &HistoricalCheckpoint) -> Result<(), String> {
    let bank = Hash::new_from_array(checkpoint.bank_hash).to_string();
    let accounts = Hash::new_from_array(checkpoint.accounts_hash).to_string();
    let poh = Hash::new_from_array(checkpoint.last_blockhash).to_string();
    if checkpoint.slot == BOOT {
        let expected = &expected()?.checkpoint;
        return require(
            checkpoint.slot_complete
                && checkpoint.writes.is_empty()
                && bank == expected.bank_hash
                && accounts == expected.accounts_hash
                && poh == expected.last_blockhash
                && checkpoint.capitalization == expected.capitalization
                && checkpoint.transaction_count == expected.transaction_count
                && checkpoint.tick_height == expected.tick_height,
            "fresh epoch 169 bootstrap differs from the independently frozen Bank",
        );
    }
    require(
        checkpoint.slot == END
            && checkpoint.slot_complete
            && bank == END_BANK
            && accounts == END_ACCOUNTS
            && poh == END_POH
            && checkpoint.capitalization == 492_831_400_788_665_367
            && checkpoint.transaction_count == 15_190_102_167
            && checkpoint.tick_height == 4_687_260_224,
        "epoch 169 bridge terminal differs from the retained right-hand Bank",
    )
}
