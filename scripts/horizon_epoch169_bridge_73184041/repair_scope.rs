//! Sealed short epoch 169 replay scope.
#[cfg(not(feature = "epoch169-short-repair-retry"))]
pub const UNIT: &str = "horizon-qualify-169-repair-73231504-20261203-v1.service";
#[cfg(feature = "epoch169-short-repair-retry")]
pub const UNIT: &str = "horizon-qualify-169-repair-73231504-20261203-v2.service";
#[cfg(not(feature = "epoch169-short-repair-retry"))]
pub const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-repair-73231504-replay-20261203-v1";
#[cfg(feature = "epoch169-short-repair-retry")]
pub const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-repair-73231504-replay-20261203-v2";
#[cfg(not(feature = "epoch169-short-repair-retry"))]
pub const STATE: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch169-repair-73231504-20261203-v1";
#[cfg(feature = "epoch169-short-repair-retry")]
pub const STATE: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch169-repair-73231504-20261203-v2";
#[cfg(not(feature = "epoch169-short-repair-retry"))]
pub const RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch169-repair-73231504-20261203-v1/guard-receipts";
#[cfg(feature = "epoch169-short-repair-retry")]
pub const RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch169-repair-73231504-20261203-v2/guard-receipts";
pub const OUTPUT_CAP: u64 = 8 << 30;
pub const FIRST: u64 = 73_231_505;
#[cfg(not(feature = "epoch169-short-repair-retry"))]
pub const ALIAS: &str = "/run/horizon-169-repair-73231504-v1";
#[cfg(feature = "epoch169-short-repair-retry")]
pub const ALIAS: &str = "/run/horizon-169-repair-73231504-v2";
pub const SNAPSHOT: &str = "/home/sol/.jetstreamer-private/epoch169-repair-73231504-intake-20261203-v1/snapshot/snapshot-73231504-4jiNtCChrz5ebNwEtFN1v3aqJLjKeFb51kYw6BXm97is.tar.zst";
pub const SNAPSHOT_BYTES: u64 = 2_090_826_624;
pub const SNAPSHOT_SHA: &str = "ed23f0ff43a0926ac9ca305025fbb7080c7cf17797c06ba48a78deedc491e95a";
pub const CUSTODY_SHA: &str = "fca3d5212f3e04aad0645531ebb46cc9a4a09d25b55d94139a1bbf3d457b8767";
#[cfg(not(feature = "epoch169-short-repair-retry"))]
pub const PARENT_SHA: &str = "dcb8c28c1b205b85c938acdf5a38cf42c5a75928ac52360621fb0e4f63c3f33d";
#[cfg(feature = "epoch169-short-repair-retry")]
pub const PARENT_SHA: &str = env!("HORIZON169_RETRY_PARENT_SHA");
pub const WORKER_SHA: &str = "4743c674ffd786926190c0f1955d3eae2af3c2102ba77c6122a7863d8d9e38aa";
#[cfg(not(feature = "epoch169-short-repair-retry"))]
pub const PARENT_SEAL: &str = "91ff6fbd484450b1700c076d6fc6ad029a3aaeefb32c3701e9af7c36ed1218c9";
#[cfg(feature = "epoch169-short-repair-retry")]
pub const PARENT_SEAL: &str = env!("HORIZON169_RETRY_PARENT_SEAL");
pub const WORKER_SEAL: &str = "ecedcb00781d0e42ef5f30d4fae991d811bd4a8d68eefaf93f8aca88d8530188";
pub const PARENT_DIR: &str = "short-parent-tools-v1";
#[cfg(not(feature = "epoch169-short-repair-retry"))]
pub const WORKER_DIR: &str = "native-tools-v1";
#[cfg(feature = "epoch169-short-repair-retry")]
pub const WORKER_DIR: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch169-repair-73231504-20261203-v1/native-tools-v1";
pub const BOOT_BANK: &str = "9CRbjUN24sn6bfzxRQmfwcLA3c4J2Gn7uff7W21cAfnH";
pub const BOOT_ACCOUNTS: &str = "4jiNtCChrz5ebNwEtFN1v3aqJLjKeFb51kYw6BXm97is";
pub const BOOT_POH: &str = "HSvQHXmWMcawS1qrHNYqGLkU2Ukx7JzJFAJ9T1LB55HW";
pub const BOOT_SCHEMA: &str = "horizon-169-repair-native-bootstrap-v1";
#[cfg(not(feature = "epoch169-short-repair-retry"))]
pub const GUARD: &str = "horizon-guard-169-repair-73231504-20261203-v1.service";
#[cfg(feature = "epoch169-short-repair-retry")]
pub const GUARD: &str = "horizon-guard-169-repair-73231504-20261203-v2.service";
#[cfg(not(feature = "epoch169-short-repair-retry"))]
pub const TERMINAL_UNIT: &str = "horizon-bridge-terminal-169-repair-73231504-20261203-v1.service";
#[cfg(feature = "epoch169-short-repair-retry")]
pub const TERMINAL_UNIT: &str = "horizon-bridge-terminal-169-repair-73231504-20261203-v2.service";
#[cfg(not(feature = "epoch169-short-repair-retry"))]
pub const GUARD_TIMER: &str = "horizon-guard-169-repair-73231504-20261203-v1.timer";
#[cfg(feature = "epoch169-short-repair-retry")]
pub const GUARD_TIMER: &str = "horizon-guard-169-repair-73231504-20261203-v2.timer";
pub const RUNTIME: u64 = 5 * 3600;
#[cfg(not(feature = "epoch169-short-repair-retry"))]
pub const ACCOUNT: &str = "epoch169_short_repair_accounting";
#[cfg(feature = "epoch169-short-repair-retry")]
pub const ACCOUNT: &str = "epoch169_short_repair_retry_accounting";
#[cfg(not(feature = "epoch169-short-repair-retry"))]
pub const SCRATCH_IMAGE: &str =
    "/home/sol/.jetstreamer-private/epoch169-repair-73231504-replay-20261203-v1.scratch.ext4";
#[cfg(feature = "epoch169-short-repair-retry")]
pub const SCRATCH_IMAGE: &str =
    "/home/sol/.jetstreamer-private/epoch169-repair-73231504-replay-20261203-v2.scratch.ext4";
pub const EPOCH_HASHES: &str = concat!(
    "snapshot-73231504-4jiNtCChrz5ebNwEtFN1v3aqJLjKeFb51kYw6BXm97is.tar.zst\n",
    "snapshot-73238440-GDXFwepRMYKGWDv947uUN9cfoMpunPFDLJHn4cgJx5A5.tar.zst\n",
);

pub const RETAINED: &str =
    "/home/sol/.jetstreamer-private/anza-169-retained-poh-run-20261203-v1/RETAINED_FULL_POH.json";
pub const RETAINED_SHA: &str = "9733d1f6f2d3ea242e82766ebcdd597a8b779cb3482ca9970d2e970fe0c9055d";
pub const RETAINED_BOOKING: &str =
    "/home/sol/.jetstreamer-private/anza-169-retained-poh-run-20261203-v1/BOOKING.json";
pub const RETAINED_BOOKING_SHA: &str =
    "cd69ed75de25eae94692f2f5316b24b5f42acd07fe4f5953b10c556a8ad5477b";
pub const BOOT_PROOF: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch169-repair-73231504-20261203-v1/restore-probe-v5/RESTORE_PROBE.json";
pub const BOOT_PROOF_SHA: &str = "15821574aa40fff36a523d36ffaed965cdb9a658107474bce0bdbb88172070a6";
pub const BOOT_ACCEPTED: &str = "/var/lib/jetstreamer/horizon_runtime_data/epoch169-repair-73231504-20261203-v1/restore-probe-v5/RESTORE_PROBE_ACCEPTED.json";
pub const BOOT_ACCEPTED_SHA: &str =
    "058ac8868c1778a2951b0b07b38c51525b8020c6448fa3245427f18a70d18cd2";
pub const ORIGINAL_BOOKING: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch169-bridge-73184041-20261202-v1/BOOKING.json";
pub const ORIGINAL_BOOKING_SHA: &str =
    "2afaebb60bafbf688dd9d8de866d5861976cb304645e33d67220aec373108f96";
pub const ORIGINAL_UNIT: &str = "horizon-qualify-169-bridge-73184041-20261202-v1.service";
pub const ORIGINAL_FAILURE: &str = "/home/sol/.jetstreamer-private/anza-169-retained-bridge-handoff-20261203-v1/FAILED_INVOCATION.json";
pub const ORIGINAL_FAILURE_SHA: &str =
    "6c345e68645ee47d73a3816a88025d7a1f630242ed94d44d47e7248c845876fc";
pub const ORIGINAL_INVOCATION: &str = "bb63ea1b5d9646679d5badc881c080ee";
pub const ADMISSION_DIR: &str = "guard-tools-v3";
