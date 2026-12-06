//! Epoch 230 signed Token transaction and the finalized vote on the repaired Bank.
pub(crate) const EPOCH: u64 = 230;
pub(crate) const BOOTSTRAP: u64 = 99_603_083;
pub(super) const FIRST: u64 = BOOTSTRAP + 1;
pub(super) const END: u64 = 99_610_874;
pub(crate) const DIVERGENT_SLOT: u64 = 99_605_380;
pub(crate) const BACKEND: &str = "solana-v1.6.20-epoch230-hourly-transaction-demotion-candidate";
pub(super) const WORKER_ENV: &str = "JETSTREAMER_HISTORICAL_WORKER_EPOCH230_HOURLY_TRANSACTION_DEMOTION";
pub(super) const WORKER_SHA: Option<&str> = option_env!("JETSTREAMER_EPOCH230_99605380_WORKER_SHA256");
pub(super) const RUN_ROOT: &str = if option_env!("JETSTREAMER_EPOCH230_99605380_SCRATCH_RETRY_V4").is_some() {
    "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-scratch-retry-split-v4"
} else if option_env!("JETSTREAMER_EPOCH230_99605380_SCRATCH_RETRY").is_some() {
    "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-scratch-retry-split-v3"
} else if option_env!("JETSTREAMER_EPOCH230_99605380_COLD_CURSOR_RETRY").is_some() {
    "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-cold-cursor-retry-split-v2"
} else {
    "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-repair-split-v1"
};
pub(super) const OUTPUT: &str = "epoch-230-slots-99603084-99610874.jet";
pub(super) const BOOT_ACCOUNTS: &str = "CPz1S9tsXBqLBSRR7amYJ8X4z7jEh4x7Mc2PFNA49cBK";
pub(super) const BOOT_BANK: &str = "64uJwkt6r8qEJtY9NpkYVb9C2zisLvfHysQ5PNZ3KTtC";
pub(super) const BOOT_POH: &str = "235iqRrC5WwEXVMLqihf5ByLH8yAuesYRNTppTMHNp1B";
pub(super) const BOOT_CAPITALIZATION: u64 = 505_530_739_680_608_232;
pub(super) const BOOT_TRANSACTIONS: u64 = 31_091_715_349;
pub(super) const BOOT_TICK_HEIGHT: u64 = 6_374_597_376;
// Both cold restores of this snapshot report the same next write version.
pub(super) const BOOT_WRITE_VERSION: u64 = 117_090_537_410;
pub(super) const PRIOR_BANK: &str = "HPHFtBRX874bExypa7srPhSpSqDkUG6WCfT19k827tRs";
pub(super) const PRIOR_POH: &str = "FFzphyLxM3fummfCavzVcyxanHuiKeAeHLpmPux3H42Q";
pub(super) const DIVERGENT_BANK: &str = "AFJaeMaUdFPUdnKdGECMWmw1PMfb3uJmZLbP69HohmkU";
pub(super) const DIVERGENT_POH: &str = "39RrXnJzc29oPtnw6TkYr3NJAbsdCcw5URECausQjWBy";
pub(super) const TERMINAL_ACCOUNTS: &str = "ASRTXKiFvHpx9PtKwDQAZUYGtWqZTmAW1tx9YSuQqnRy";
pub(super) const TERMINAL_POH: &str = "CYtXd7y2zHp2q6srZyZvALKJ3huXvAvCN1ciEqgheTEk";
pub(super) const SNAPSHOT_SHA: &str =
    "6dde7612c870cd57d214150856ad653ade8158fd0ce6a9ae0fd4e56e253624e2";
pub(super) const SNAPSHOT_BYTES: u64 = 10_401_252_126;
pub(super) const WIRE: &[u8] =
    include_bytes!("../../../historical-runtime/fixtures/epoch230-99605380-tx1275.bin");
pub(super) const TRANSACTION_INDEX: usize = 1_275;
pub(super) const VOTE_WIRE: &[u8] =
    include_bytes!("../../../historical-runtime/fixtures/epoch230-99605381-tx214.bin");
pub(super) const VOTE_ENTRY: usize = 198;
pub(super) const VOTE_INDEX: usize = 214;
pub(super) const EPOCH_ARGS: [&str; 2] = ["230", "230-230"];
pub(crate) const CAPABILITY_ARG: &str = "--epoch230-hourly-transaction-demotion-capability";
pub(super) const CAPABILITY_SCHEMA: &str =
    "jetstreamer-private-epoch230-hourly-transaction-demotion-parent-capability-v1";
