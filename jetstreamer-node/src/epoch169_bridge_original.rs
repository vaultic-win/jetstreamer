use super::{BootstrapProof, proof_bytes, require, sha};
use serde::Deserialize;

pub(super) const UNIT: &str = "horizon-qualify-169-bridge-73184041-20261202-v1.service";
pub(super) const DEST: &str =
    "/home/sol/.jetstreamer-private/epoch169-bridge-73184041-20261202-v1/v158";
pub(super) const PROOFS: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch169-bridge-73184041-20261202-v1";
pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch169-overlap-73184041-intake-20261202-v1/snapshot-73184041-jTxf3pF1kACoTMCiL9UjZ97vmAa5RftohvVL6djGVbJ.tar.zst";
pub(super) const SNAPSHOT_SHA: &str =
    "2c2addcfa16d757ab6a885656e1a7e4da5ce1da6c39aa4d9de348cb348b03990";
pub(super) const SNAPSHOT_BYTES: u64 = 2_069_409_395;
pub(super) const CUSTODY_SHA: &str =
    "8a121f4c8d1f503193c8f4ecb08fa276535ca06b4b331cf164efcf3e1d2d60d3";
pub(super) const BOOT: u64 = 73_184_041;
pub(super) const BOOT_BANK: &str = "DrW7vcEKy19m4ymD5F7MnexqbKz4q4t3jLpqAApZ6v1E";
pub(super) const BOOT_ACCOUNTS: &str = "jTxf3pF1kACoTMCiL9UjZ97vmAa5RftohvVL6djGVbJ";
pub(super) const BOOT_POH: &str = "3jgK2ovFPPDYgH6x4QhfnF4SKNPqSqm5n5xTpSACWTYz";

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

pub(super) fn verify_bootstrap_witness(proof: &BootstrapProof) -> Result<(), String> {
    require(
        proof.schema == "horizon-169-bridge-native-bootstrap-v1",
        "unexpected independent epoch 169 bridge bootstrap schema",
    )
}

pub(super) fn verify_retained_proof() -> Result<(), String> {
    let prefix: PrefixProof = serde_json::from_slice(&proof_bytes(
        "PREFIX_PROOF.json",
        "HORIZON169_BRIDGE_PREFIX_PROOF_SHA256",
    )?)
    .map_err(|error| error.to_string())?;
    require(
        prefix.schema == "horizon-epoch169-private-selected-prefix-evidence-v1"
            && prefix.source_archive_sha256
                == "af9f54f33da5d4fed061ab696495a9067c42c76933ebcbad01b72942389a77e4"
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
    )
}
