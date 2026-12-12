//! Standalone epoch 229 comparison bounded by the two authenticated NY5 checkpoints.
pub(crate) const EPOCH: u64 = 229;
pub(crate) const BOOTSTRAP: u64 = 98_978_468;
pub(super) const FIRST: u64 = BOOTSTRAP + 1;
#[cfg(not(feature = "epoch229-hourly-window-98994104-retained-qualification"))]
pub(super) const END: u64 = 98_986_209;
#[cfg(all(feature = "epoch229-hourly-window-98994104-retained-qualification", not(feature = "epoch229-hourly-window-99001853-retained-qualification")))]
pub(super) const END: u64 = 98_994_104;
#[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
pub(super) const END: u64 = 99_001_853;
pub(crate) const DIVERGENT_SLOT: u64 = 98_979_572;
pub(crate) const BACKEND: &str = "solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate";
pub(super) const WORKER_ENV: &str = "JETSTREAMER_HISTORICAL_WORKER_EPOCH229_HOURLY_DEMOTION";
#[cfg(not(feature = "epoch229-hourly-window-98986209-bank98981869-qualification"))]
pub(super) const WORKER_SHA: Option<&str> = option_env!("JETSTREAMER_EPOCH229_98979572_WORKER_SHA256");
#[cfg(all(feature = "epoch229-hourly-window-98986209-bank98981869-qualification", not(feature = "epoch229-hourly-window-98986209-bank98984299-qualification")))]
pub(super) const WORKER_SHA: Option<&str> = option_env!("JETSTREAMER_EPOCH229_98981869_WORKER_SHA256");
#[cfg(all(feature = "epoch229-hourly-window-98986209-bank98984299-qualification", not(feature = "epoch229-hourly-window-98986209-bank98985338-qualification")))]
pub(super) const WORKER_SHA: Option<&str> = option_env!("JETSTREAMER_EPOCH229_98984299_WORKER_SHA256");
#[cfg(all(feature = "epoch229-hourly-window-98986209-bank98985338-qualification", not(feature = "epoch229-hourly-window-98994104-retained-qualification")))]
pub(super) const WORKER_SHA: Option<&str> = option_env!("JETSTREAMER_EPOCH229_98985338_WORKER_SHA256");
#[cfg(all(feature = "epoch229-hourly-window-98994104-retained-qualification", not(feature = "epoch229-hourly-window-98994104-bank98989414-qualification")))]
pub(super) const WORKER_SHA: Option<&str> = option_env!("JETSTREAMER_EPOCH229_98994104_WORKER_SHA256");
#[cfg(all(feature = "epoch229-hourly-window-98994104-bank98989414-qualification", not(feature = "epoch229-hourly-window-98994104-bank98989675-qualification")))]
pub(super) const WORKER_SHA: Option<&str> = option_env!("JETSTREAMER_EPOCH229_98989414_WORKER_SHA256");
#[cfg(all(feature = "epoch229-hourly-window-98994104-bank98989675-qualification", not(feature = "epoch229-hourly-window-99001853-retained-qualification")))]
pub(super) const WORKER_SHA: Option<&str> = option_env!("JETSTREAMER_EPOCH229_98989675_WORKER_SHA256");
#[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
pub(super) const WORKER_SHA: Option<&str> = option_env!("JETSTREAMER_EPOCH229_99001853_WORKER_SHA256");
#[cfg(not(feature = "epoch229-hourly-window-98986209-bank98981869-qualification"))]
pub(super) const RUN_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98979572-disk-v1";
#[cfg(all(feature = "epoch229-hourly-window-98986209-bank98981869-qualification", not(feature = "epoch229-hourly-window-98986209-bank98984299-qualification")))]
pub(super) const RUN_ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98981869-disk-v1";
#[cfg(all(feature = "epoch229-hourly-window-98986209-bank98984299-qualification", not(feature = "epoch229-hourly-window-98986209-bank98985338-qualification")))]
pub(super) const RUN_ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98984299-disk-v1";
#[cfg(all(feature = "epoch229-hourly-window-98986209-bank98985338-qualification", not(feature = "epoch229-hourly-window-98994104-retained-qualification")))]
pub(super) const RUN_ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98985338-disk-v1";
#[cfg(all(feature = "epoch229-hourly-window-98994104-retained-qualification", not(feature = "epoch229-hourly-window-98994104-bank98989414-qualification")))]
pub(super) const RUN_ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-229-98994104-retained-disk-v1";
#[cfg(all(feature = "epoch229-hourly-window-98994104-bank98989414-qualification", not(feature = "epoch229-hourly-window-98994104-bank98989675-qualification")))]
pub(super) const RUN_ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-229-98994104-bank98989414-disk-v1";
#[cfg(all(feature = "epoch229-hourly-window-98994104-bank98989675-qualification", not(feature = "epoch229-hourly-window-99001853-retained-qualification")))]
pub(super) const RUN_ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-229-98994104-bank98989675-disk-v1";
#[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
pub(super) const RUN_ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-disk-v1";
#[cfg(not(feature = "epoch229-hourly-window-98994104-retained-qualification"))]
pub(super) const OUTPUT: &str = "epoch-229-slots-98978469-98986209.jet";
#[cfg(all(feature = "epoch229-hourly-window-98994104-retained-qualification", not(feature = "epoch229-hourly-window-99001853-retained-qualification")))]
pub(super) const OUTPUT: &str = "epoch-229-slots-98978469-98994104.jet";
#[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
pub(super) const OUTPUT: &str = "epoch-229-slots-98978469-99001853.jet";
pub(super) const EPOCH_ARGS: [&str; 2] = ["229", "229-229"];
#[cfg(not(feature = "epoch229-hourly-window-98986209-bank98981869-qualification"))]
pub(crate) const CAPABILITY_ARG: &str = "--epoch229-cold-98979572-capability";
#[cfg(all(feature = "epoch229-hourly-window-98986209-bank98981869-qualification", not(feature = "epoch229-hourly-window-98986209-bank98984299-qualification")))]
pub(crate) const CAPABILITY_ARG: &str = "--epoch229-cold-98981869-capability";
#[cfg(all(feature = "epoch229-hourly-window-98986209-bank98984299-qualification", not(feature = "epoch229-hourly-window-98986209-bank98985338-qualification")))]
pub(crate) const CAPABILITY_ARG: &str = "--epoch229-cold-98984299-capability";
#[cfg(all(feature = "epoch229-hourly-window-98986209-bank98985338-qualification", not(feature = "epoch229-hourly-window-98994104-retained-qualification")))]
pub(crate) const CAPABILITY_ARG: &str = "--epoch229-cold-98985338-capability";
#[cfg(all(feature = "epoch229-hourly-window-98994104-retained-qualification", not(feature = "epoch229-hourly-window-98994104-bank98989414-qualification")))]
pub(crate) const CAPABILITY_ARG: &str = "--epoch229-retained-98994104-capability";
#[cfg(all(feature = "epoch229-hourly-window-98994104-bank98989414-qualification", not(feature = "epoch229-hourly-window-98994104-bank98989675-qualification")))]
pub(crate) const CAPABILITY_ARG: &str = "--epoch229-retained-98994104-bank98989414-capability";
#[cfg(all(feature = "epoch229-hourly-window-98994104-bank98989675-qualification", not(feature = "epoch229-hourly-window-99001853-retained-qualification")))]
pub(crate) const CAPABILITY_ARG: &str = "--epoch229-retained-98994104-bank98989675-capability";
#[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
pub(crate) const CAPABILITY_ARG: &str = "--epoch229-retained-99001853-capability";
#[cfg(not(feature = "epoch229-hourly-window-98986209-bank98981869-qualification"))]
pub(super) const CAPABILITY_SCHEMA: &str = "foundation-epoch229-cold-98979572-parent-capability-v1";
#[cfg(all(feature = "epoch229-hourly-window-98986209-bank98981869-qualification", not(feature = "epoch229-hourly-window-98986209-bank98984299-qualification")))]
pub(super) const CAPABILITY_SCHEMA: &str = "foundation-epoch229-cold-98981869-parent-capability-v1";
#[cfg(all(feature = "epoch229-hourly-window-98986209-bank98984299-qualification", not(feature = "epoch229-hourly-window-98986209-bank98985338-qualification")))]
pub(super) const CAPABILITY_SCHEMA: &str = "foundation-epoch229-cold-98984299-parent-capability-v1";
#[cfg(all(feature = "epoch229-hourly-window-98986209-bank98985338-qualification", not(feature = "epoch229-hourly-window-98994104-retained-qualification")))]
pub(super) const CAPABILITY_SCHEMA: &str = "foundation-epoch229-cold-98985338-parent-capability-v1";
#[cfg(all(feature = "epoch229-hourly-window-98994104-retained-qualification", not(feature = "epoch229-hourly-window-98994104-bank98989414-qualification")))]
pub(super) const CAPABILITY_SCHEMA: &str = "foundation-epoch229-retained-98994104-parent-capability-v1";
#[cfg(all(feature = "epoch229-hourly-window-98994104-bank98989414-qualification", not(feature = "epoch229-hourly-window-98994104-bank98989675-qualification")))]
pub(super) const CAPABILITY_SCHEMA: &str = "foundation-epoch229-retained-98994104-bank98989414-parent-capability-v1";
#[cfg(all(feature = "epoch229-hourly-window-98994104-bank98989675-qualification", not(feature = "epoch229-hourly-window-99001853-retained-qualification")))]
pub(super) const CAPABILITY_SCHEMA: &str = "foundation-epoch229-retained-98994104-bank98989675-parent-capability-v1";
#[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
pub(super) const CAPABILITY_SCHEMA: &str = "foundation-epoch229-retained-99001853-parent-capability-v1";

pub(super) const SNAPSHOT_SHA: &str =
    "6cd5b80906f67f5c81d19859374f3756e517978e52a97dfff77063a4357570eb";
pub(super) const SNAPSHOT_BYTES: u64 = 10_186_258_800;
pub(super) const BOOT_ACCOUNTS: &str = "45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU";
pub(super) const BOOT_BANK: &str = "5jeraB8mDeYYYVp33DGUBWMMpqQEWvDfuH8b25be6Gp7";
pub(super) const BOOT_POH: &str = "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ";
pub(super) const BOOT_CAPITALIZATION: u64 = 505_326_609_708_191_865;
pub(super) const BOOT_TRANSACTIONS: u64 = 30_450_432_023;
pub(super) const BOOT_TICK_HEIGHT: u64 = 6_334_622_016;
pub(super) const BOOT_WRITE_VERSION: u64 = 114_826_385_320;

pub(super) const PRIOR_BANK: &str = "74j5eB1SL4UFQXRJy1KWXc51B8q217iGfNkX47YjcNKj";
pub(super) const PRIOR_POH: &str = "A7pcrPBD9aMRcwX8cW24jFD4K7mJHGxajYmAQxefLXtW";
pub(super) const DIVERGENT_BANK: &str = "GX4nuyd3Z1UXdYCpFD5dS6R5YWDq8P5tZyRFpsoGFoQ";
pub(super) const DIVERGENT_POH: &str = "2NkfvQG8iPUp86soq7JSu78otSntw9zdJz8M9XUQ96HV";
#[cfg(not(feature = "epoch229-hourly-window-98994104-retained-qualification"))]
pub(super) const TERMINAL_ACCOUNTS: &str = "GbbpUwzwUvhiSFymZ6LzywzktrxTSLAag63iWntGq6AW";
#[cfg(all(feature = "epoch229-hourly-window-98994104-retained-qualification", not(feature = "epoch229-hourly-window-99001853-retained-qualification")))]
pub(super) const TERMINAL_ACCOUNTS: &str = "EusA6hXuDLDaRhoM5kMbPAE5iwASrxCB8ff1oijWHbJy";
#[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
pub(super) const TERMINAL_ACCOUNTS: &str = "HUt83HYMf7r2reuuCjgn15hJm3Zw4Py5D2pXMX7HAutz";
#[cfg(not(feature = "epoch229-hourly-window-98994104-retained-qualification"))]
pub(super) const TERMINAL_POH: &str = "7q5hf76unpBW2nkUVY4Nf6T33urzkbPQ1oH5BHs1sfcJ";
#[cfg(all(feature = "epoch229-hourly-window-98994104-retained-qualification", not(feature = "epoch229-hourly-window-99001853-retained-qualification")))]
pub(super) const TERMINAL_POH: &str = "Gr2KLxQVXdeHnQWSyt1C9cktFCGj3rAuhGVAaZGx72UW";
#[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
pub(super) const TERMINAL_POH: &str = "AUwWkpbU7omMbiUPtHSGriXF6an7QmocXCidFx7V5prh";
pub(super) const WIRE: &[u8] =
    include_bytes!("../../../historical-runtime/fixtures/epoch229-98979572-tx1060.bin");
pub(super) const TRANSACTION_INDEX: usize = 1060;
pub(super) const VOTE_WIRE: &[u8] =
    include_bytes!("../../../historical-runtime/fixtures/epoch229-98979573-tx38.bin");
pub(super) const VOTE_ENTRY: usize = 42;
pub(super) const VOTE_INDEX: usize = 38;

#[cfg(feature = "epoch229-hourly-window-98994104-retained-qualification")]
pub(super) const RETAINED_COLD_CHECKPOINT: u64 = 98_986_209;
#[cfg(feature = "epoch229-hourly-window-98994104-retained-qualification")]
pub(super) const RETAINED_COLD_BANK: &str = "HA2mVZjbQo1m8BDDNaL13RgP3YXfJQVotjVdZE9nKEQp";
#[cfg(feature = "epoch229-hourly-window-98994104-retained-qualification")]
pub(super) const RETAINED_COLD_ACCOUNTS: &str = "GbbpUwzwUvhiSFymZ6LzywzktrxTSLAag63iWntGq6AW";
#[cfg(feature = "epoch229-hourly-window-98994104-retained-qualification")]
pub(super) const RETAINED_COLD_POH: &str = "7q5hf76unpBW2nkUVY4Nf6T33urzkbPQ1oH5BHs1sfcJ";
#[cfg(feature = "epoch229-hourly-window-98994104-retained-qualification")]
pub(super) const RETAINED_COLD_CAPITALIZATION: u64 = 505_326_587_914_831_982;
#[cfg(feature = "epoch229-hourly-window-98994104-retained-qualification")]
pub(super) const RETAINED_COLD_TRANSACTIONS: u64 = 30_458_084_060;
#[cfg(feature = "epoch229-hourly-window-98994104-retained-qualification")]
pub(super) const RETAINED_COLD_TICK_HEIGHT: u64 = 6_335_117_440;
#[cfg(feature = "epoch229-hourly-window-98994104-retained-qualification")]
pub(super) const RETAINED_COLD_NEXT_WRITE_VERSION: u64 = 114_850_359_924;
#[cfg(feature = "epoch229-hourly-window-98994104-retained-qualification")]
pub(super) const RETAINED_COLD_WRITE_COUNT: usize = 187;

#[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
pub(super) const SECOND_COLD_CHECKPOINT: u64 = 98_994_104;
#[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
pub(super) const SECOND_COLD_BANK: &str = "5NoZrt3kFiHrzChWqkahDGUwttFa215NZepXcAgZPw5a";
#[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
pub(super) const SECOND_COLD_ACCOUNTS: &str = "EusA6hXuDLDaRhoM5kMbPAE5iwASrxCB8ff1oijWHbJy";
#[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
pub(super) const SECOND_COLD_POH: &str = "Gr2KLxQVXdeHnQWSyt1C9cktFCGj3rAuhGVAaZGx72UW";
#[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
pub(super) const SECOND_COLD_CAPITALIZATION: u64 = 505_326_565_343_253_045;
#[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
pub(super) const SECOND_COLD_TRANSACTIONS: u64 = 30_466_012_075;
#[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
pub(super) const SECOND_COLD_TICK_HEIGHT: u64 = 6_335_622_720;
#[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
pub(super) const SECOND_COLD_NEXT_WRITE_VERSION: u64 = 114_874_997_569;
#[cfg(feature = "epoch229-hourly-window-99001853-retained-qualification")]
pub(super) const SECOND_COLD_WRITE_COUNT: usize = 881;
