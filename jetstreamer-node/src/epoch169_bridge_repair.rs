use super::{BootstrapProof, proof_bytes, require};
use serde_json::Value;

#[cfg(not(feature = "epoch169-v1-5-8-repair-73231504-retry"))]
pub(super) const UNIT: &str = "horizon-qualify-169-repair-73231504-20261203-v1.service";
#[cfg(feature = "epoch169-v1-5-8-repair-73231504-retry")]
pub(super) const UNIT: &str = "horizon-qualify-169-repair-73231504-20261203-v2.service";
#[cfg(not(feature = "epoch169-v1-5-8-repair-73231504-retry"))]
pub(super) const DEST: &str =
    "/home/sol/.jetstreamer-private/epoch169-repair-73231504-replay-20261203-v1/v158";
#[cfg(feature = "epoch169-v1-5-8-repair-73231504-retry")]
pub(super) const DEST: &str =
    "/home/sol/.jetstreamer-private/epoch169-repair-73231504-replay-20261203-v2/v158";
#[cfg(not(feature = "epoch169-v1-5-8-repair-73231504-retry"))]
pub(super) const PROOFS: &str = "/run/horizon-169-repair-73231504-v1";
#[cfg(feature = "epoch169-v1-5-8-repair-73231504-retry")]
pub(super) const PROOFS: &str = "/run/horizon-169-repair-73231504-v2";
pub(super) const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch169-repair-73231504-intake-20261203-v1/snapshot/snapshot-73231504-4jiNtCChrz5ebNwEtFN1v3aqJLjKeFb51kYw6BXm97is.tar.zst";
pub(super) const SNAPSHOT_SHA: &str =
    "ed23f0ff43a0926ac9ca305025fbb7080c7cf17797c06ba48a78deedc491e95a";
pub(super) const SNAPSHOT_BYTES: u64 = 2_090_826_624;
pub(super) const CUSTODY_SHA: &str =
    "fca3d5212f3e04aad0645531ebb46cc9a4a09d25b55d94139a1bbf3d457b8767";
pub(super) const BOOT: u64 = 73_231_504;
pub(super) const BOOT_BANK: &str = "9CRbjUN24sn6bfzxRQmfwcLA3c4J2Gn7uff7W21cAfnH";
pub(super) const BOOT_ACCOUNTS: &str = "4jiNtCChrz5ebNwEtFN1v3aqJLjKeFb51kYw6BXm97is";
pub(super) const BOOT_POH: &str = "HSvQHXmWMcawS1qrHNYqGLkU2Ukx7JzJFAJ9T1LB55HW";

const RETAINED_PROOF_SHA: &str = "9733d1f6f2d3ea242e82766ebcdd597a8b779cb3482ca9970d2e970fe0c9055d";
const BOOTSTRAP_PROOF_SHA: &str =
    "15821574aa40fff36a523d36ffaed965cdb9a658107474bce0bdbb88172070a6";

pub(super) fn verify_bootstrap_witness(proof: &BootstrapProof) -> Result<(), String> {
    require(
        std::env::var("HORIZON169_BRIDGE_BOOTSTRAP_PROOF_SHA256").as_deref()
            == Ok(BOOTSTRAP_PROOF_SHA)
            && proof.schema == "horizon-169-repair-native-bootstrap-v1"
            && proof.worker_sha256
                == "4743c674ffd786926190c0f1955d3eae2af3c2102ba77c6122a7863d8d9e38aa"
            && proof.checkpoint.capitalization == 492_831_409_568_178_671
            && proof.checkpoint.transaction_count == 15_187_182_820
            && proof.checkpoint.next_write_version == 53_954_533_662,
        "unexpected epoch 169 repair restore proof or Bank counters",
    )
}

pub(super) fn verify_retained_proof() -> Result<(), String> {
    let digest_env = "HORIZON169_BRIDGE_PREFIX_PROOF_SHA256";
    require(
        std::env::var(digest_env).as_deref() == Ok(RETAINED_PROOF_SHA),
        "different epoch 169 retained PoH proof digest",
    )?;
    let proof: Value = serde_json::from_slice(&proof_bytes("RETAINED_FULL_POH.json", digest_env)?)
        .map_err(|error| error.to_string())?;
    let counts = &proof["result"]["result"];
    require(
        proof["payload_verified"] == true
            && proof["publication_authorized"] == false
            && counts["schema"] == "horizon-retained-buckets-full-poh-v1"
            && counts["epoch"] == 169
            && counts["first_slot"] == 73_184_042
            && counts["retained_end_slot"] == 73_238_313
            && counts["retained_slots"] == 54_272
            && counts["produced_blocks"] == 48_510
            && counts["poh_recomputed_blocks"] == 48_510
            && counts["complete_archive"] == false
            && counts["publication_authorized"] == false,
        "different independently verified epoch 169 retained bridge",
    )
}
