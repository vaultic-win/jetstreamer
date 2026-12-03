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

#[path = "epoch169_bridge_terminal.rs"]
mod terminal;

#[cfg(not(feature = "epoch169-v1-5-8-repair-73231504"))]
#[path = "epoch169_bridge_original.rs"]
mod scope;
#[cfg(feature = "epoch169-v1-5-8-repair-73231504")]
#[path = "epoch169_bridge_repair.rs"]
mod scope;
use scope::{
    BOOT, BOOT_ACCOUNTS, BOOT_BANK, BOOT_POH, CUSTODY_SHA, DEST, PROOFS, SNAPSHOT, SNAPSHOT_BYTES,
    SNAPSHOT_SHA, UNIT, verify_bootstrap_witness, verify_retained_proof,
};

const GENESIS_SHA: &str = "133f7eaefcd59466f3b291aadd1b0d3522432072cf5b539445218c6c125ea945";
const END: u64 = terminal::END;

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

static PROOF: OnceLock<BootstrapProof> = OnceLock::new();

fn proof_bytes(name: &str, digest_env: &str) -> Result<Vec<u8>, String> {
    let sha256 = env::var(digest_env).map_err(|_| format!("missing {digest_env}"))?;
    let path = Path::new(PROOFS).join(name);
    sealed_bytes(&Evidence { path, sha256 }, 32 << 10)
}

fn verify_bootstrap_proof(proof: &BootstrapProof) -> Result<(), String> {
    let checkpoint = &proof.checkpoint;
    require(
        proof.snapshot_sha256 == SNAPSHOT_SHA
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
    )?;
    verify_bootstrap_witness(proof)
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
    verify_retained_proof()?;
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
                && (!cfg!(feature = "epoch169-v1-5-8-repair-73231504")
                    || checkpoint.next_write_version == expected.next_write_version)
                && checkpoint.tick_height == expected.tick_height,
            "fresh epoch 169 bootstrap differs from the independently frozen Bank",
        );
    }
    terminal::verify(&terminal::Summary {
        slot: checkpoint.slot,
        complete: checkpoint.slot_complete,
        bank_hash: &bank,
        accounts_hash: &accounts,
        last_blockhash: &poh,
        capitalization: checkpoint.capitalization,
        transaction_count: checkpoint.transaction_count,
        tick_height: checkpoint.tick_height,
    })
}
