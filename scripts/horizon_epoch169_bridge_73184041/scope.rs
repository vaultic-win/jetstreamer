//! Paths and ceilings shared by the independently compiled guard and admission.

pub const UNIT: &str = "horizon-qualify-169-bridge-73184041-20261202-v1.service";
pub const RUN: &str = "/home/sol/.jetstreamer-private/epoch169-bridge-73184041-20261202-v1";
pub const STATE: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch169-bridge-73184041-20261202-v1";
pub const RECEIPTS: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch169-bridge-73184041-20261202-v1/guard-receipts";
pub const WORKER_VMAS: u64 = 3_500_000;
pub const OUTPUT_CAP: u64 = 32 << 30;
