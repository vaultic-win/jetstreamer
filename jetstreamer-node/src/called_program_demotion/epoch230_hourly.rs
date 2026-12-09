//! Epoch 230 signed Token transaction and the finalized vote on the repaired Bank.
pub(crate) const EPOCH: u64 = 230;
const ADJACENT_230: bool = cfg!(feature = "epoch230-hourly-99641735-qualification");
pub(crate) const BOOTSTRAP: u64 = if ADJACENT_230 { 99_633_916 } else { 99_603_083 };
pub(super) const FIRST: u64 = BOOTSTRAP + 1;
pub(super) const NEXT_230: bool =
    !ADJACENT_230 && option_env!("JETSTREAMER_EPOCH230_99633916_RETAINED").is_some();
pub(super) const EXTENDED_230: bool =
    NEXT_230 || (!ADJACENT_230 && option_env!("JETSTREAMER_EPOCH230_99625903_RETAINED").is_some());
pub(super) const RETAINED_230: bool = EXTENDED_230
    || (!ADJACENT_230 && option_env!("JETSTREAMER_EPOCH230_99618434_RETAINED").is_some());
pub(super) const RETAINED_CHECKPOINT: u64 = 99_610_874;
pub(super) const SECOND_RETAINED_CHECKPOINT: u64 = 99_618_434;
pub(super) const THIRD_RETAINED_CHECKPOINT: u64 = 99_625_903;
pub(super) const END: u64 = if ADJACENT_230 {
    99_641_735
} else if NEXT_230 {
    99_633_916
} else if EXTENDED_230 {
    THIRD_RETAINED_CHECKPOINT
} else if RETAINED_230 {
    SECOND_RETAINED_CHECKPOINT
} else {
    RETAINED_CHECKPOINT
};
pub(crate) const DIVERGENT_SLOT: u64 = if ADJACENT_230 { 99_635_808 } else { 99_605_380 };
pub(crate) const BACKEND: &str = if ADJACENT_230 {
    "solana-v1.6.20-epoch230-hourly-99641735-candidate"
} else {
    "solana-v1.6.20-epoch230-hourly-transaction-demotion-candidate"
};
pub(super) const WORKER_ENV: &str =
    "JETSTREAMER_HISTORICAL_WORKER_EPOCH230_HOURLY_TRANSACTION_DEMOTION";
pub(super) const WORKER_SHA: Option<&str> = if ADJACENT_230 {
    option_env!("JETSTREAMER_EPOCH230_99635808_WORKER_SHA256")
} else {
    option_env!("JETSTREAMER_EPOCH230_99605380_WORKER_SHA256")
};
pub(super) const RUN_ROOT: &str = if ADJACENT_230 {
    "/home/ubuntu/.jetstreamer-private/qualification-230-99641735-demotion-disk-v1"
} else if NEXT_230 {
    "/home/ubuntu/.jetstreamer-private/qualification-230-retained-99633916-split-v1"
} else if EXTENDED_230 {
    "/home/ubuntu/.jetstreamer-private/qualification-230-retained-99625903-split-v1"
} else if RETAINED_230 {
    "/home/ubuntu/.jetstreamer-private/qualification-230-retained-99618434-split-v1"
} else if option_env!("JETSTREAMER_EPOCH230_99605380_SCRATCH_RETRY_V4").is_some() {
    "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-scratch-retry-split-v4"
} else if option_env!("JETSTREAMER_EPOCH230_99605380_SCRATCH_RETRY").is_some() {
    "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-scratch-retry-split-v3"
} else if option_env!("JETSTREAMER_EPOCH230_99605380_COLD_CURSOR_RETRY").is_some() {
    "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-cold-cursor-retry-split-v2"
} else {
    "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-repair-split-v1"
};
pub(super) const OUTPUT: &str = if ADJACENT_230 {
    "epoch-230-slots-99633917-99641735.jet"
} else if NEXT_230 {
    "epoch-230-slots-99603084-99633916.jet"
} else if EXTENDED_230 {
    "epoch-230-slots-99603084-99625903.jet"
} else if RETAINED_230 {
    "epoch-230-slots-99603084-99618434.jet"
} else {
    "epoch-230-slots-99603084-99610874.jet"
};
pub(super) const BOOT_ACCOUNTS: &str = if ADJACENT_230 {
    "8NFJpEqj2JyfjuUj94KheJgL7vHunVEX6KhZezF38p3F"
} else {
    "CPz1S9tsXBqLBSRR7amYJ8X4z7jEh4x7Mc2PFNA49cBK"
};
pub(super) const BOOT_BANK: &str = if ADJACENT_230 {
    "DVvs6FHz5tFvGFnMAFc3bBkHh1vz3G85QbbCwcUdqEHP"
} else {
    "64uJwkt6r8qEJtY9NpkYVb9C2zisLvfHysQ5PNZ3KTtC"
};
pub(super) const BOOT_POH: &str = if ADJACENT_230 {
    "2YD7KLvR792VeJpkxhcLrjnNFViYkGgT212RYmaE74Fe"
} else {
    "235iqRrC5WwEXVMLqihf5ByLH8yAuesYRNTppTMHNp1B"
};
pub(super) const BOOT_CAPITALIZATION: u64 = if ADJACENT_230 {
    505_530_648_400_324_382
} else {
    505_530_739_680_608_232
};
pub(super) const BOOT_TRANSACTIONS: u64 = if ADJACENT_230 {
    31_123_354_316
} else {
    31_091_715_349
};
pub(super) const BOOT_TICK_HEIGHT: u64 = if ADJACENT_230 {
    6_376_570_688
} else {
    6_374_597_376
};
// Raw cursors from the cold restores of the exact snapshots.
pub(super) const BOOT_WRITE_VERSION: u64 = if ADJACENT_230 {
    117_206_087_111
} else {
    117_090_537_410
};
pub(super) const PRIOR_BANK: &str = if ADJACENT_230 {
    "GrAEtz6LZYgapRuUKBSzNtbwRn8NKy6SzSqwZDirWMiG"
} else {
    "HPHFtBRX874bExypa7srPhSpSqDkUG6WCfT19k827tRs"
};
pub(super) const PRIOR_POH: &str = if ADJACENT_230 {
    "8tHfuJENHWMKzD6yEsi6dfxoYogKjBUdkqmJnkWfGVzD"
} else {
    "FFzphyLxM3fummfCavzVcyxanHuiKeAeHLpmPux3H42Q"
};
pub(super) const DIVERGENT_BANK: &str = if ADJACENT_230 {
    "HkNwsXjeFduFv8Twn5i5ixnjYtHNJnjjzfd9czRCswtu"
} else {
    "AFJaeMaUdFPUdnKdGECMWmw1PMfb3uJmZLbP69HohmkU"
};
pub(super) const DIVERGENT_POH: &str = if ADJACENT_230 {
    "Bkfrk7ujtabboUmPFicp188hvfFYojrPSChMNFc4hLop"
} else {
    "39RrXnJzc29oPtnw6TkYr3NJAbsdCcw5URECausQjWBy"
};
pub(super) const RETAINED_ACCOUNTS: &str = "ASRTXKiFvHpx9PtKwDQAZUYGtWqZTmAW1tx9YSuQqnRy";
pub(super) const RETAINED_POH: &str = "CYtXd7y2zHp2q6srZyZvALKJ3huXvAvCN1ciEqgheTEk";
pub(super) const RETAINED_BANK: &str = "BA5xFcvwi2TPgCH92eakMDhvCArJH9xooxVmjyL2EANV";
pub(super) const RETAINED_CAPITALIZATION: u64 = 505_530_716_713_996_588;
pub(super) const RETAINED_TRANSACTIONS: u64 = 31_099_657_284;
pub(super) const RETAINED_TICK_HEIGHT: u64 = 6_375_096_000;
pub(super) const RETAINED_WRITE_COUNT: usize = 1_127;
pub(super) const RETAINED_NEXT_WRITE_VERSION: u64 = 117_115_737_999;
// Exact bank tuple from the completed 99,618,434 replay, independently verified for PoH.
pub(super) const SECOND_RETAINED_ACCOUNTS: &str = "3z9619fVGXtnBmKq9zzLysu9XBJ22vs1wD1WogjrkXoE";
pub(super) const SECOND_RETAINED_POH: &str = "348fa31Rr4pkVSpmGcD12dmAc86okxToZVtf8VTCwUaK";
pub(super) const SECOND_RETAINED_BANK: &str = "46JqSvZ1zKYJAJw7qLfvuvT476NuiAc1yZBxFMzRhwqx";
pub(super) const SECOND_RETAINED_CAPITALIZATION: u64 = 505_530_695_463_336_110;
pub(super) const SECOND_RETAINED_TRANSACTIONS: u64 = 31_106_990_963;
pub(super) const SECOND_RETAINED_TICK_HEIGHT: u64 = 6_375_579_840;
pub(super) const SECOND_RETAINED_WRITE_COUNT: usize = 237;
pub(super) const SECOND_RETAINED_NEXT_WRITE_VERSION: u64 = 117_139_817_675;
// Exact Bank tuple from the verified 99,625,903 retained segment.
pub(super) const THIRD_RETAINED_ACCOUNTS: &str = "HXpSNzruxMvZxH5N7Khn9f9GSTUAq6oFiMEefJgvAs2N";
pub(super) const THIRD_RETAINED_POH: &str = "EuU3rE9iRT3q4DLiwXDDXYSDVLx2zXVDJTbR7wbksLo7";
pub(super) const THIRD_RETAINED_BANK: &str = "5XEWn2kzsbk2AvMPwmh23ix7kJLZ8EXftyjoHLX5rrv2";
pub(super) const THIRD_RETAINED_CAPITALIZATION: u64 = 505_530_673_049_507_919;
pub(super) const THIRD_RETAINED_TRANSACTIONS: u64 = 31_114_797_643;
pub(super) const THIRD_RETAINED_TICK_HEIGHT: u64 = 6_376_057_856;
pub(super) const THIRD_RETAINED_WRITE_COUNT: usize = 257;
pub(super) const THIRD_RETAINED_NEXT_WRITE_VERSION: u64 = 117_164_921_427;
pub(super) const TERMINAL_ACCOUNTS: &str = if ADJACENT_230 {
    "CTdEjkNvkFLXmqmyenxcURgMKw79pHcUbCcV2etWLeVC"
} else if NEXT_230 {
    "8NFJpEqj2JyfjuUj94KheJgL7vHunVEX6KhZezF38p3F"
} else if EXTENDED_230 {
    THIRD_RETAINED_ACCOUNTS
} else if RETAINED_230 {
    SECOND_RETAINED_ACCOUNTS
} else {
    RETAINED_ACCOUNTS
};
pub(super) const TERMINAL_POH: &str = if ADJACENT_230 {
    "FBiuBK93wD2ZjjEXNfu96GsPW87Q1E1UptLfwDFnk5hz"
} else if NEXT_230 {
    "2YD7KLvR792VeJpkxhcLrjnNFViYkGgT212RYmaE74Fe"
} else if EXTENDED_230 {
    THIRD_RETAINED_POH
} else if RETAINED_230 {
    SECOND_RETAINED_POH
} else {
    RETAINED_POH
};
pub(super) const SNAPSHOT_SHA: &str = if ADJACENT_230 {
    "47659a6831411044e7b5f7c0e071610ed9918bca051a8d98882889ce8a394cd7"
} else {
    "6dde7612c870cd57d214150856ad653ade8158fd0ce6a9ae0fd4e56e253624e2"
};
pub(super) const SNAPSHOT_BYTES: u64 = if ADJACENT_230 {
    10_459_933_072
} else {
    10_401_252_126
};
pub(super) const WIRE: &[u8] = if ADJACENT_230 {
    include_bytes!("../../../historical-runtime/fixtures/epoch230-99635808-tx1370.bin")
} else {
    include_bytes!("../../../historical-runtime/fixtures/epoch230-99605380-tx1275.bin")
};
pub(super) const TRANSACTION_INDEX: usize = if ADJACENT_230 { 1_370 } else { 1_275 };
pub(super) const VOTE_WIRE: &[u8] = if ADJACENT_230 {
    include_bytes!("../../../historical-runtime/fixtures/epoch230-99635809-tx190.bin")
} else {
    include_bytes!("../../../historical-runtime/fixtures/epoch230-99605381-tx214.bin")
};
pub(super) const VOTE_ENTRY: usize = if ADJACENT_230 { 137 } else { 198 };
pub(super) const VOTE_INDEX: usize = if ADJACENT_230 { 190 } else { 214 };
pub(super) const EPOCH_ARGS: [&str; 2] = ["230", "230-230"];
pub(crate) const CAPABILITY_ARG: &str = "--epoch230-hourly-transaction-demotion-capability";
pub(super) const CAPABILITY_SCHEMA: &str =
    "jetstreamer-private-epoch230-hourly-transaction-demotion-parent-capability-v1";
