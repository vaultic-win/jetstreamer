//! Bind checkpoint-bounded replays to the ordinary fleet reserves.
use super::*;

pub(super) struct Focused {
    pub epoch: u64,
    pub unit: &'static str,
    pub guard: &'static str,
    pub cpus: &'static str,
    pub scratch_cap: u64,
    pub receipt_disk: u64,
    pub producer_memory: u64,
    pub(super) root: &'static str,
    pub(super) first: u64,
    pub(super) last: u64,
    pub(super) kind: &'static str,
    pub(super) preflight_schema: &'static str,
    pub(super) state: &'static str,
    pub(super) preflight_sha: &'static str,
    profile_sha: &'static str,
}

pub(super) const HOURLY_212: Focused = Focused {
    epoch: 212,
    unit: "horizon-qualify-212-hourly-91593602-v1.service",
    guard: "horizon-212-hourly-91593602-protective-v1",
    cpus: "40-47",
    scratch_cap: 72 << 30,
    receipt_disk: 256 << 20,
    producer_memory: 132 << 30,
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91593602-v1",
    first: 91_583_513,
    last: 91_593_602,
    kind: "epoch212-private-first-hourly-checkpoint",
    preflight_schema: "foundation-epoch212-hourly-runtime-preflight-v1",
    state: "/var/lib/jetstreamer/horizon212-hourly-91593602-runtime-v1",
    preflight_sha: "bcc388845d6ff09bca487c0b4a82144d5cc09ca09edb9063184bb4959beaf356",
    profile_sha: "cfaa978e86faf4e5b2336a559246e38768e556fa553b1d4e9e70e17008609b56",
};
pub(super) const HOURLY_212_OVERLAP: Focused = Focused {
    unit: "horizon-qualify-212-hourly-91600651-v1.service",
    guard: "horizon-212-hourly-91600651-protective-v1",
    scratch_cap: 82 << 30,
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91600651-v1",
    last: 91_600_651,
    kind: "epoch212-private-retained-hourly-overlap",
    state: "/var/lib/jetstreamer/horizon212-hourly-91600651-runtime-v1",
    preflight_sha: "722b53e1eb8a4b9e85353db73151aa48a5950ac9ea7d934da3ab35d676daf015",
    profile_sha: "4fb8c47a3dbba5ca57a95d65e8d27041416db95d6e53c6daaf651d98493df71c",
    ..HOURLY_212
};
pub(super) const HOURLY_212_91607497: Focused = Focused {
    unit: "horizon-qualify-212-hourly-91607497-v1.service",
    guard: "horizon-212-hourly-91607497-protective-v1",
    cpus: "32-39",
    scratch_cap: 96 << 30,
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91607497-v1",
    last: 91_607_497,
    state: "/var/lib/jetstreamer/horizon212-hourly-91607497-runtime-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH212_91607497_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH212_91607497_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    ..HOURLY_212_OVERLAP
};

pub(super) const HOURLY_212_91614338: Focused = Focused {
    unit: "horizon-qualify-212-hourly-91614338-v1.service",
    guard: "horizon-212-hourly-91614338-protective-v1",
    cpus: "32-39",
    scratch_cap: 88 << 30,
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91614338-v1",
    last: 91_614_338,
    state: "/var/lib/jetstreamer/horizon212-hourly-91614338-runtime-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH212_91614338_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH212_91614338_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    ..HOURLY_212_OVERLAP
};

pub(super) const HOURLY_212_91621382: Focused = Focused {
    unit: "horizon-qualify-212-hourly-91621382-v1.service",
    guard: "horizon-212-hourly-91621382-protective-v1",
    cpus: "32-39",
    scratch_cap: 88 << 30,
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91621382-v1",
    last: 91_621_382,
    state: "/var/lib/jetstreamer/horizon212-hourly-91621382-runtime-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH212_91621382_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH212_91621382_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    ..HOURLY_212_91614338
};

pub(super) const HOURLY_212_91628579: Focused = Focused {
    unit: "horizon-qualify-212-hourly-91628579-v1.service",
    guard: "horizon-212-hourly-91628579-protective-v1",
    scratch_cap: 96 << 30,
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91628579-v1",
    last: 91_628_579,
    state: "/var/lib/jetstreamer/horizon212-hourly-91628579-runtime-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH212_91628579_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    profile_sha: match option_env!("JETSTREAMER_EPOCH212_91628579_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    ..HOURLY_212_91621382
};

pub(super) const HOURLY_212_91635541: Focused = Focused {
    unit: "horizon-qualify-212-hourly-91635541-v1.service",
    guard: "horizon-212-hourly-91635541-protective-v1",
    cpus: "40-43",
    scratch_cap: 104 << 30,
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91635541-v1",
    last: 91_635_541,
    state: "/var/lib/jetstreamer/horizon212-hourly-91635541-runtime-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH212_91635541_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    profile_sha: match option_env!("JETSTREAMER_EPOCH212_91635541_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    ..HOURLY_212_91628579
};

pub(super) const HOURLY_212_91635541_RETRY: Focused = Focused {
    unit: "horizon-qualify-212-hourly-91635541-v2.service",
    guard: "horizon-212-hourly-91635541-protective-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91635541-v2",
    state: "/var/lib/jetstreamer/horizon212-hourly-91635541-runtime-v2",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH212_91635541_RETRY_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    profile_sha: match option_env!("JETSTREAMER_EPOCH212_91635541_RETRY_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    ..HOURLY_212_91635541
};

pub(super) fn corrected_212(unit: &str) -> bool {
    [HOURLY_212_91635541.unit, HOURLY_212_91635541_RETRY.unit].contains(&unit)
}

pub(super) const HOURLY_224: Focused = Focused {
    epoch: 224,
    unit: "horizon-qualify-224-hourly-96779826-v1.service",
    guard: "horizon-224-hourly-96779826-protective-v1",
    cpus: "56-63",
    scratch_cap: 78 << 30,
    receipt_disk: 256 << 20,
    producer_memory: 132 << 30,
    root: "/home/ubuntu/.jetstreamer-private/qualification-224-hourly-96779826-v1",
    first: 96_767_523,
    last: 96_779_826,
    kind: "epoch224-private-first-hourly-checkpoint",
    preflight_schema: "foundation-epoch224-hourly-runtime-preflight-v1",
    state: "/var/lib/jetstreamer/horizon224-hourly-96779826-runtime-v1",
    preflight_sha: "1e068a8f81e5f732d13f482889148238470af53bed6ed80efff2a7909f502b61",
    profile_sha: "30b0c21de87c0079ab3901d795db3e2182511b33d7bf493111d5ffb4a7bf3f2a",
};

pub(super) const HOURLY_224_OVERLAP: Focused = Focused {
    unit: "horizon-qualify-224-hourly-96788114-v1.service",
    guard: "horizon-224-hourly-96788114-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-224-hourly-96788114-v1",
    last: 96_788_114,
    kind: "epoch224-private-retained-hourly-overlap",
    state: "/var/lib/jetstreamer/horizon224-hourly-96788114-runtime-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH224_96788114_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    profile_sha: match option_env!("JETSTREAMER_EPOCH224_96788114_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    ..HOURLY_224
};

pub(super) const HOURLY_224_96804790: Focused = Focused {
    unit: "horizon-qualify-224-hourly-96804790-v1.service",
    guard: "horizon-224-hourly-96804790-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-224-hourly-96804790-v1",
    last: 96_804_790,
    kind: "epoch224-private-retained-hourly-overlap",
    state: "/var/lib/jetstreamer/horizon224-hourly-96804790-runtime-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH224_96804790_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    profile_sha: match option_env!("JETSTREAMER_EPOCH224_96804790_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    scratch_cap: 12 << 30,
    producer_memory: 228 << 30,
    ..HOURLY_224_OVERLAP
};

pub(super) const HOURLY_224_96804790_RETRY: Focused = Focused {
    unit: "horizon-qualify-224-hourly-96804790-v2.service",
    guard: "horizon-224-hourly-96804790-protective-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-224-hourly-96804790-v2",
    state: "/var/lib/jetstreamer/horizon224-hourly-96804790-runtime-v2",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH224_96804790_RETRY_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH224_96804790_RETRY_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    ..HOURLY_224_96804790
};

pub(super) const HOURLY_224_96813270: Focused = Focused {
    unit: "horizon-qualify-224-hourly-96813270-v1.service",
    guard: "horizon-224-hourly-96813270-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-224-hourly-96813270-v1",
    state: "/var/lib/jetstreamer/horizon224-hourly-96813270-runtime-v1",
    last: 96_813_270,
    preflight_sha: match option_env!("JETSTREAMER_EPOCH224_96813270_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH224_96813270_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    scratch_cap: 16 << 30,
    ..HOURLY_224_96804790_RETRY
};

pub(super) const HOURLY_224_96821478: Focused = Focused {
    unit: "horizon-qualify-224-hourly-96821478-v1.service",
    guard: "horizon-224-hourly-96821478-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-224-hourly-96821478-v1",
    state: "/var/lib/jetstreamer/horizon224-hourly-96821478-runtime-v1",
    last: 96_821_478,
    preflight_sha: match option_env!("JETSTREAMER_EPOCH224_96821478_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH224_96821478_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    scratch_cap: 18 << 30,
    ..HOURLY_224_96804790_RETRY
};

pub(super) const HOURLY_212_FLAG: &str = "--hourly212-91593602-quote";
pub(super) const HOURLY_212_OVERLAP_FLAG: &str = "--hourly212-91600651-quote";
pub(super) const HOURLY_212_91607497_FLAG: &str = "--hourly212-91607497-quote";
pub(super) const HOURLY_212_91614338_FLAG: &str = "--hourly212-91614338-quote";
pub(super) const HOURLY_212_91621382_FLAG: &str = "--hourly212-91621382-quote";
pub(super) const HOURLY_212_91628579_FLAG: &str = "--hourly212-91628579-quote";
pub(super) const HOURLY_212_91635541_FLAG: &str = "--hourly212-91635541-quote";
pub(super) const HOURLY_212_91635541_RETRY_FLAG: &str = "--hourly212-91635541-four-cpu-retry-quote";
pub(super) const HOURLY_224_FLAG: &str = "--hourly224-96779826-quote";
pub(super) const HOURLY_224_OVERLAP_FLAG: &str = "--hourly224-96788114-quote";
pub(super) const HOURLY_224_96804790_FLAG: &str = "--hourly224-96804790-quote";
pub(super) const HOURLY_224_96804790_RETRY_FLAG: &str = "--hourly224-96804790-retry-quote";
pub(super) const HOURLY_224_96813270_FLAG: &str = "--hourly224-96813270-quote";
pub(super) const HOURLY_224_96821478_FLAG: &str = "--hourly224-96821478-quote";

pub(super) struct FirstHourly {
    pub replay: &'static Focused,
    pub all_cpus: &'static str,
    pub exclusive: &'static str,
    pub guard_cpu: u64,
    pub terminal_cpu: u64,
    pub terminal_cores: &'static str,
    pub terminal_unit: &'static str,
    pub first_recorded: u64,
    pub roster_schema: &'static str,
    monitor_command: &'static str,
    custody_field: &'static str,
}

pub(super) static FIRST_HOURLY: &[FirstHourly] = &[
    FirstHourly {
        replay: &CHECKPOINT_264, all_cpus: "40-45", exclusive: "40-45,104-109",
        guard_cpu: 44, terminal_cpu: 45, terminal_cores: "45,109", first_recorded: 114_048_000,
        terminal_unit: "epoch264-114058310-split-terminal-v1.service",
        roster_schema: "foundation-epoch264-114058310-split-roster-binding-v1",
        monitor_command: "monitor-hourly264-114058310-split-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &CHECKPOINT_264_RETRY, all_cpus: "40-45", exclusive: "40-45,104-109",
        guard_cpu: 44, terminal_cpu: 45, terminal_cores: "45,109", first_recorded: 114_048_000,
        terminal_unit: "epoch264-114058310-split-terminal-v2.service",
        roster_schema: "foundation-epoch264-114058310-split-roster-binding-v1",
        monitor_command: "monitor-hourly264-114058310-split-terminal-v2", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &CHECKPOINT_264_LARGER, all_cpus: "40-45", exclusive: "40-45,104-109",
        guard_cpu: 44, terminal_cpu: 45, terminal_cores: "45,109", first_recorded: 114_048_000,
        terminal_unit: "epoch264-114058310-split-terminal-v3.service",
        roster_schema: "foundation-epoch264-114058310-split-roster-binding-v1",
        monitor_command: "monitor-hourly264-114058310-split-terminal-v3", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &CHECKPOINT_264_SCRATCH384, all_cpus: "40-45", exclusive: "40-45,104-109",
        guard_cpu: 44, terminal_cpu: 45, terminal_cores: "45,109", first_recorded: 114_048_000,
        terminal_unit: "epoch264-114058310-split-terminal-v4.service",
        roster_schema: "foundation-epoch264-114058310-split-roster-binding-v1",
        monitor_command: "monitor-hourly264-114058310-split-terminal-v4", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &CHECKPOINT_264_ADJACENT, all_cpus: "40-45", exclusive: "40-45,104-109",
        guard_cpu: 44, terminal_cpu: 45, terminal_cores: "45,109", first_recorded: 114_058_311,
        terminal_unit: "epoch264-114065309-split-terminal-v1.service",
        roster_schema: "foundation-epoch264-114065309-split-roster-binding-v1",
        monitor_command: "monitor-hourly264-114065309-split-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &CHECKPOINT_264_RETAINED, all_cpus: "40-45", exclusive: "40-45,104-109",
        guard_cpu: 44, terminal_cpu: 45, terminal_cores: "45,109", first_recorded: 114_058_311,
        terminal_unit: "epoch264-114072666-retained-split-terminal-v1.service",
        roster_schema: "foundation-epoch264-114072666-split-roster-binding-v1",
        monitor_command: "monitor-hourly264-114072666-split-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &CHECKPOINT_264_114079612, all_cpus: "40-45", exclusive: "40-45,104-109",
        guard_cpu: 44, terminal_cpu: 45, terminal_cores: "45,109", first_recorded: 114_058_311,
        terminal_unit: "epoch264-114079612-retained-split-terminal-v1.service",
        roster_schema: "foundation-epoch264-114079612-split-roster-binding-v1",
        monitor_command: "monitor-hourly264-114079612-split-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &CHECKPOINT_264_114079612_OOM_RETRY, all_cpus: "40-45", exclusive: "40-45,104-109",
        guard_cpu: 44, terminal_cpu: 45, terminal_cores: "45,109", first_recorded: 114_058_311,
        terminal_unit: "epoch264-114079612-retained-split-terminal-v2.service",
        roster_schema: "foundation-epoch264-114079612-split-roster-binding-v1",
        monitor_command: "monitor-hourly264-114079612-split-terminal-v2", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &HOURLY_212, all_cpus: "14-15,40-47", exclusive: "14-15,40-47,78-79,104-111",
        guard_cpu: 14, terminal_cpu: 15, terminal_cores: "15,79", first_recorded: 91_584_000,
        terminal_unit: "epoch212-hourly-91593602-terminal-v1.service",
        roster_schema: "foundation-epoch212-hourly-replay-roster-binding-v1",
        monitor_command: "monitor-hourly212-91593602-terminal", custody_field: "source",
    },
    FirstHourly {
        replay: &HOURLY_212_OVERLAP, all_cpus: "14-15,40-47", exclusive: "14-15,40-47,78-79,104-111",
        guard_cpu: 14, terminal_cpu: 15, terminal_cores: "15,79", first_recorded: 91_584_000,
        terminal_unit: "epoch212-hourly-91600651-terminal-v1.service",
        roster_schema: "foundation-epoch212-91600651-hourly-replay-roster-binding-v1",
        monitor_command: "monitor-hourly212-91600651-terminal", custody_field: "source",
    },
    FirstHourly {
        replay: &HOURLY_212_91607497, all_cpus: "28-29,32-39", exclusive: "28-29,32-39,92-93,96-103",
        guard_cpu: 28, terminal_cpu: 29, terminal_cores: "29,93", first_recorded: 91_584_000,
        terminal_unit: "epoch212-hourly-91607497-terminal-v1.service",
        roster_schema: "foundation-epoch212-91607497-hourly-replay-roster-binding-v1",
        monitor_command: "monitor-hourly212-91607497-terminal", custody_field: "source",
    },
    FirstHourly {
        replay: &HOURLY_212_91614338, all_cpus: "28-29,32-39", exclusive: "28-29,32-39,92-93,96-103",
        guard_cpu: 28, terminal_cpu: 29, terminal_cores: "29,93", first_recorded: 91_584_000,
        terminal_unit: "epoch212-hourly-91614338-terminal-v1.service",
        roster_schema: "foundation-epoch212-91614338-hourly-replay-roster-binding-v1",
        monitor_command: "monitor-hourly212-91614338-terminal", custody_field: "source",
    },
    FirstHourly {
        replay: &HOURLY_212_91621382, all_cpus: "28-29,32-39", exclusive: "28-29,32-39,92-93,96-103",
        guard_cpu: 28, terminal_cpu: 29, terminal_cores: "29,93", first_recorded: 91_584_000,
        terminal_unit: "epoch212-hourly-91621382-terminal-v1.service",
        roster_schema: "foundation-epoch212-91621382-hourly-replay-roster-binding-v1",
        monitor_command: "monitor-hourly212-91621382-terminal", custody_field: "source",
    },
    FirstHourly {
        replay: &HOURLY_212_91628579, all_cpus: "28-29,32-39", exclusive: "28-29,32-39,92-93,96-103",
        guard_cpu: 28, terminal_cpu: 29, terminal_cores: "29,93", first_recorded: 91_584_000,
        terminal_unit: "epoch212-hourly-91628579-terminal-v1.service",
        roster_schema: "foundation-epoch212-91628579-hourly-replay-roster-binding-v1",
        monitor_command: "monitor-hourly212-91628579-terminal", custody_field: "source",
    },
    FirstHourly {
        replay: &HOURLY_212_91635541, all_cpus: "40-45", exclusive: "40-45,104-109",
        guard_cpu: 44, terminal_cpu: 45, terminal_cores: "45,109", first_recorded: 91_584_000,
        terminal_unit: "epoch212-hourly-91635541-terminal-v1.service",
        roster_schema: "foundation-epoch212-91635541-hourly-replay-roster-binding-v1",
        monitor_command: "monitor-hourly212-91635541-terminal", custody_field: "source",
    },
    FirstHourly {
        replay: &HOURLY_212_91635541_RETRY, all_cpus: "40-45", exclusive: "40-45,104-109",
        guard_cpu: 44, terminal_cpu: 45, terminal_cores: "45,109", first_recorded: 91_584_000,
        terminal_unit: "epoch212-hourly-91635541-terminal-v2.service",
        roster_schema: "foundation-epoch212-91635541-hourly-replay-roster-binding-v2",
        monitor_command: "monitor-hourly212-91635541-retry-terminal", custody_field: "source",
    },
    FirstHourly {
        replay: &HOURLY_224, all_cpus: "16-17,56-63", exclusive: "16-17,56-63,80-81,120-127",
        guard_cpu: 16, terminal_cpu: 17, terminal_cores: "17,81", first_recorded: 96_768_000,
        terminal_unit: "epoch224-hourly-96779826-terminal-v1.service",
        roster_schema: "foundation-epoch224-hourly-replay-roster-binding-v1",
        monitor_command: "monitor-hourly224-96779826-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &HOURLY_224_OVERLAP, all_cpus: "16-17,56-63", exclusive: "16-17,56-63,80-81,120-127",
        guard_cpu: 16, terminal_cpu: 17, terminal_cores: "17,81", first_recorded: 96_768_000,
        terminal_unit: "epoch224-hourly-96788114-terminal-v1.service",
        roster_schema: "foundation-epoch224-96788114-hourly-replay-roster-binding-v1",
        monitor_command: "monitor-hourly224-96788114-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &HOURLY_224_96804790, all_cpus: "16-17,56-63", exclusive: "16-17,56-63,80-81,120-127",
        guard_cpu: 16, terminal_cpu: 17, terminal_cores: "17,81", first_recorded: 96_768_000,
        terminal_unit: "epoch224-hourly-96804790-terminal-v1.service",
        roster_schema: "foundation-epoch224-96804790-hourly-replay-roster-binding-v1",
        monitor_command: "monitor-hourly224-96804790-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &HOURLY_224_96804790_RETRY, all_cpus: "16-17,56-63", exclusive: "16-17,56-63,80-81,120-127",
        guard_cpu: 16, terminal_cpu: 17, terminal_cores: "17,81", first_recorded: 96_768_000,
        terminal_unit: "epoch224-hourly-96804790-terminal-v2.service",
        roster_schema: "foundation-epoch224-96804790-hourly-replay-roster-binding-v1",
        monitor_command: "monitor-hourly224-96804790-retry-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &HOURLY_224_96813270, all_cpus: "16-17,56-63", exclusive: "16-17,56-63,80-81,120-127",
        guard_cpu: 16, terminal_cpu: 17, terminal_cores: "17,81", first_recorded: 96_768_000,
        terminal_unit: "epoch224-hourly-96813270-terminal-v1.service",
        roster_schema: "foundation-epoch224-96813270-hourly-replay-roster-binding-v1",
        monitor_command: "monitor-hourly224-96813270-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &HOURLY_224_96821478, all_cpus: "16-17,56-63", exclusive: "16-17,56-63,80-81,120-127",
        guard_cpu: 16, terminal_cpu: 17, terminal_cores: "17,81", first_recorded: 96_768_000,
        terminal_unit: "epoch224-hourly-96821478-terminal-v1.service",
        roster_schema: "foundation-epoch224-96821478-hourly-replay-roster-binding-v1",
        monitor_command: "monitor-hourly224-96821478-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_99571829_230, all_cpus: "18-27", exclusive: "18-27,82-91",
        guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 99_556_008,
        terminal_unit: "epoch230-retained-99571829-terminal-v1.service",
        roster_schema: "foundation-epoch230-99571829-hourly-replay-roster-binding-v1",
        monitor_command: "monitor-hourly230-99571829-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_99579782_230, all_cpus: "18-27", exclusive: "18-27,82-91",
        guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 99_556_008,
        terminal_unit: "epoch230-retained-99579782-terminal-v1.service",
        roster_schema: "foundation-epoch230-99579782-hourly-replay-roster-binding-v1",
        monitor_command: "monitor-hourly230-99579782-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_99579782_RETRY_230, all_cpus: "18-27", exclusive: "18-27,82-91",
        guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 99_556_008,
        terminal_unit: "epoch230-retained-99579782-retry-terminal-v1.service",
        roster_schema: "foundation-epoch230-99579782-hourly-replay-roster-binding-v1",
        monitor_command: "monitor-hourly230-99579782-retry-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &ADJACENT_99587581_230, all_cpus: "6,11,56-63", exclusive: "6,11,56-63,70,75,120-127",
        guard_cpu: 6, terminal_cpu: 11, terminal_cores: "11,75", first_recorded: 99_579_783,
        terminal_unit: "epoch230-adjacent-99587581-terminal-v1.service",
        roster_schema: "foundation-epoch230-99587581-split-replay-roster-binding-v1",
        monitor_command: "monitor-hourly230-99587581-adjacent-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &ADJACENT_99595323_230, all_cpus: "6,11,56-63", exclusive: "6,11,56-63,70,75,120-127",
        guard_cpu: 6, terminal_cpu: 11, terminal_cores: "11,75", first_recorded: 99_587_582,
        terminal_unit: "epoch230-adjacent-99595323-terminal-v1.service",
        roster_schema: "foundation-epoch230-99595323-split-replay-roster-binding-v1",
        monitor_command: "monitor-hourly230-99595323-adjacent-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &ADJACENT_99603083_230, all_cpus: "6,11,56-63", exclusive: "6,11,56-63,70,75,120-127",
        guard_cpu: 6, terminal_cpu: 11, terminal_cores: "11,75", first_recorded: 99_595_324,
        terminal_unit: "epoch230-adjacent-99603083-terminal-v1.service",
        roster_schema: "foundation-epoch230-99603083-split-replay-roster-binding-v1",
        monitor_command: "monitor-hourly230-99603083-adjacent-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &ADJACENT_99610874_230, all_cpus: "6,11,56-63", exclusive: "6,11,56-63,70,75,120-127",
        guard_cpu: 6, terminal_cpu: 11, terminal_cores: "11,75", first_recorded: 99_603_084,
        terminal_unit: "epoch230-adjacent-99610874-terminal-v1.service",
        roster_schema: "foundation-epoch230-99610874-split-replay-roster-binding-v1",
        monitor_command: "monitor-hourly230-99610874-adjacent-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &TRACE_99610874_230, all_cpus: "6,11,56-63", exclusive: "6,11,56-63,70,75,120-127",
        guard_cpu: 6, terminal_cpu: 11, terminal_cores: "11,75", first_recorded: 99_603_084,
        terminal_unit: "epoch230-trace-99610874-terminal-v1.service",
        roster_schema: "foundation-epoch230-99610874-trace-split-replay-roster-binding-v1",
        monitor_command: "monitor-hourly230-99610874-trace-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &REPAIR_99610874_230, all_cpus: "6,11,56-63", exclusive: "6,11,56-63,70,75,120-127",
        guard_cpu: 6, terminal_cpu: 11, terminal_cores: "11,75", first_recorded: 99_603_084,
        terminal_unit: "epoch230-repair-99610874-terminal-v1.service",
        roster_schema: "foundation-epoch230-99610874-repair-split-replay-roster-binding-v1",
        monitor_command: "monitor-hourly230-99610874-repair-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &COLD_CURSOR_RETRY_99610874_230, all_cpus: "6,11,56-63", exclusive: "6,11,56-63,70,75,120-127",
        guard_cpu: 6, terminal_cpu: 11, terminal_cores: "11,75", first_recorded: 99_603_084,
        terminal_unit: "epoch230-cold-cursor-retry-99610874-terminal-v2.service",
        roster_schema: "foundation-epoch230-99610874-cold-cursor-retry-split-replay-roster-binding-v1",
        monitor_command: "monitor-hourly230-99610874-cold-cursor-retry-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &SCRATCH_RETRY_99610874_230, all_cpus: "6,11,56-63", exclusive: "6,11,56-63,70,75,120-127",
        guard_cpu: 6, terminal_cpu: 11, terminal_cores: "11,75", first_recorded: 99_603_084,
        terminal_unit: "epoch230-scratch-retry-99610874-terminal-v3.service",
        roster_schema: "foundation-epoch230-99610874-scratch-retry-split-replay-roster-binding-v1",
        monitor_command: "monitor-hourly230-99610874-scratch-retry-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &SCRATCH_RETRY_V4_99610874_230, all_cpus: "6,11,56-63", exclusive: "6,11,56-63,70,75,120-127",
        guard_cpu: 6, terminal_cpu: 11, terminal_cores: "11,75", first_recorded: 99_603_084,
        terminal_unit: "epoch230-scratch-retry-99610874-terminal-v4.service",
        roster_schema: "foundation-epoch230-99610874-scratch-retry-v4-split-replay-roster-binding-v1",
        monitor_command: "monitor-hourly230-99610874-scratch-retry-v4-terminal", custody_field: "bootstrap_custody",
    },

    FirstHourly {
        replay: &RETAINED_99618434_230, all_cpus: "6,11,56-63", exclusive: "6,11,56-63,70,75,120-127",
        guard_cpu: 6, terminal_cpu: 11, terminal_cores: "11,75", first_recorded: 99_603_084,
        terminal_unit: "epoch230-retained-99618434-terminal-v1.service",
        roster_schema: "foundation-epoch230-99618434-retained-split-replay-roster-binding-v1",
        monitor_command: "monitor-hourly230-99618434-retained-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_99625903_230, all_cpus: "6,11,56-63", exclusive: "6,11,56-63,70,75,120-127",
        guard_cpu: 6, terminal_cpu: 11, terminal_cores: "11,75", first_recorded: 99_603_084,
        terminal_unit: "epoch230-retained-99625903-terminal-v1.service",
        roster_schema: "foundation-epoch230-99625903-retained-split-replay-roster-binding-v1",
        monitor_command: "monitor-hourly230-99625903-retained-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_DISK_264, all_cpus: disk264::ALL_CPUS, exclusive: disk264::EXCLUSIVE,
        guard_cpu: 46, terminal_cpu: 47, terminal_cores: "47,111", first_recorded: disk264::FIRST,
        terminal_unit: disk264::TERMINAL, roster_schema: disk264::ROSTER_SCHEMA,
        monitor_command: disk264::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_DISK_264_SUCCESSOR, all_cpus: disk264::ALL_CPUS, exclusive: disk264::EXCLUSIVE,
        guard_cpu: 46, terminal_cpu: 47, terminal_cores: "47,111", first_recorded: disk264::successor::FIRST,
        terminal_unit: disk264::successor::TERMINAL, roster_schema: disk264::successor::ROSTER_SCHEMA,
        monitor_command: disk264::successor::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_114149276_RETRY_264, all_cpus: "28-35", exclusive: "28-35,92-99",
        guard_cpu: 34, terminal_cpu: 35, terminal_cores: "35,99", first_recorded: retained264_114149276_retry::FIRST,
        terminal_unit: retained264_114149276_retry::TERMINAL, roster_schema: retained264_114149276_retry::ROSTER_SCHEMA,
        monitor_command: retained264_114149276_retry::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_114149276_STARTUP3_264, all_cpus: "28-35", exclusive: "28-35,92-99",
        guard_cpu: 34, terminal_cpu: 35, terminal_cores: "35,99", first_recorded: retained264_114149276_startup3::FIRST,
        terminal_unit: retained264_114149276_startup3::TERMINAL, roster_schema: retained264_114149276_startup3::ROSTER_SCHEMA,
        monitor_command: retained264_114149276_startup3::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_114156709_264, all_cpus: "28-35", exclusive: "28-35,92-99",
        guard_cpu: 34, terminal_cpu: 35, terminal_cores: "35,99", first_recorded: retained264_114156709::FIRST,
        terminal_unit: retained264_114156709::TERMINAL, roster_schema: retained264_114156709::ROSTER_SCHEMA,
        monitor_command: retained264_114156709::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_114149276_264, all_cpus: "0-7", exclusive: "0-7,64-71",
        guard_cpu: 6, terminal_cpu: 7, terminal_cores: "7,71", first_recorded: retained264_114149276::FIRST,
        terminal_unit: retained264_114149276::TERMINAL, roster_schema: retained264_114149276::ROSTER_SCHEMA,
        monitor_command: retained264_114149276::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_114141852_264, all_cpus: "0-7", exclusive: "0-7,64-71",
        guard_cpu: 6, terminal_cpu: 7, terminal_cores: "7,71", first_recorded: retained264_114141852::FIRST,
        terminal_unit: retained264_114141852::TERMINAL, roster_schema: retained264_114141852::ROSTER_SCHEMA,
        monitor_command: retained264_114141852::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &STANDALONE_114135306_264, all_cpus: "42-47", exclusive: "42-47,106-111",
        guard_cpu: 46, terminal_cpu: 47, terminal_cores: "47,111", first_recorded: standalone264_114135306::FIRST,
        terminal_unit: standalone264_114135306::TERMINAL, roster_schema: standalone264_114135306::ROSTER_SCHEMA,
        monitor_command: standalone264_114135306::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &STANDALONE_114128536_264, all_cpus: "42-47", exclusive: "42-47,106-111",
        guard_cpu: 46, terminal_cpu: 47, terminal_cores: "47,111", first_recorded: standalone264_114128536::FIRST,
        terminal_unit: standalone264_114128536::TERMINAL, roster_schema: standalone264_114128536::ROSTER_SCHEMA,
        monitor_command: standalone264_114128536::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &STANDALONE_114121424_264, all_cpus: "42-47", exclusive: "42-47,106-111",
        guard_cpu: 46, terminal_cpu: 47, terminal_cores: "47,111", first_recorded: standalone264_114121424::FIRST,
        terminal_unit: standalone264_114121424::TERMINAL, roster_schema: standalone264_114121424::ROSTER_SCHEMA,
        monitor_command: standalone264_114121424::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RECOVERED_91642648_212, all_cpus: "40-45", exclusive: "40-45,104-109",
        guard_cpu: 44, terminal_cpu: 45, terminal_cores: "45,109", first_recorded: recovered212_91642648::FIRST,
        terminal_unit: recovered212_91642648::TERMINAL, roster_schema: recovered212_91642648::ROSTER_SCHEMA,
        monitor_command: recovered212_91642648::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_91649763_212, all_cpus: "40-45", exclusive: "40-45,104-109",
        guard_cpu: 44, terminal_cpu: 45, terminal_cores: "45,109", first_recorded: retained212_91649763::FIRST,
        terminal_unit: retained212_91649763::TERMINAL, roster_schema: retained212_91649763::ROSTER_SCHEMA,
        monitor_command: retained212_91649763::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_91656907_212, all_cpus: "40-45", exclusive: "40-45,104-109",
        guard_cpu: 44, terminal_cpu: 45, terminal_cores: "45,109", first_recorded: retained212_91656907::FIRST,
        terminal_unit: retained212_91656907::TERMINAL, roster_schema: retained212_91656907::ROSTER_SCHEMA,
        monitor_command: retained212_91656907::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_91664048_212, all_cpus: "40-45", exclusive: "40-45,104-109",
        guard_cpu: 44, terminal_cpu: 45, terminal_cores: "45,109", first_recorded: retained212_91664048::FIRST,
        terminal_unit: retained212_91664048::TERMINAL, roster_schema: retained212_91664048::ROSTER_SCHEMA,
        monitor_command: retained212_91664048::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_91685157_212, all_cpus: "20-25", exclusive: "20-25,84-89",
        guard_cpu: 24, terminal_cpu: 25, terminal_cores: "25,89", first_recorded: retained212_91685157::FIRST,
        terminal_unit: retained212_91685157::TERMINAL, roster_schema: retained212_91685157::ROSTER_SCHEMA,
        monitor_command: retained212_91685157::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_91692166_212, all_cpus: "20-25", exclusive: "20-25,84-89",
        guard_cpu: 24, terminal_cpu: 25, terminal_cores: "25,89", first_recorded: retained212_91692166::FIRST,
        terminal_unit: retained212_91692166::TERMINAL, roster_schema: retained212_91692166::ROSTER_SCHEMA,
        monitor_command: retained212_91692166::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_91692166_212_V2, all_cpus: "20-25", exclusive: "20-25,84-89",
        guard_cpu: 24, terminal_cpu: 25, terminal_cores: "25,89", first_recorded: retained212_91692166_v2::FIRST,
        terminal_unit: retained212_91692166_v2::TERMINAL, roster_schema: retained212_91692166_v2::ROSTER_SCHEMA,
        monitor_command: retained212_91692166_v2::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_91677935_212, all_cpus: "20-25", exclusive: "20-25,84-89",
        guard_cpu: 24, terminal_cpu: 25, terminal_cores: "25,89", first_recorded: retained212_91677935::FIRST,
        terminal_unit: retained212_91677935::TERMINAL, roster_schema: retained212_91677935::ROSTER_SCHEMA,
        monitor_command: retained212_91677935::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_91671049_212, all_cpus: "20-25", exclusive: "20-25,84-89",
        guard_cpu: 24, terminal_cpu: 25, terminal_cores: "25,89", first_recorded: retained212_91671049::FIRST,
        terminal_unit: retained212_91671049::TERMINAL, roster_schema: retained212_91671049::ROSTER_SCHEMA,
        monitor_command: retained212_91671049::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_99689371_230, all_cpus: "32-37,46-47", exclusive: "32-37,46-47,96-101,110-111",
        guard_cpu: 46, terminal_cpu: 47, terminal_cores: "47,111", first_recorded: retained230_99689371::FIRST,
        terminal_unit: retained230_99689371::TERMINAL, roster_schema: retained230_99689371::ROSTER_SCHEMA,
        monitor_command: retained230_99689371::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_99689371_RETRY_230, all_cpus: "32-37,46-47", exclusive: "32-37,46-47,96-101,110-111",
        guard_cpu: 46, terminal_cpu: 47, terminal_cores: "47,111", first_recorded: retained230_99689371_retry::FIRST,
        terminal_unit: retained230_99689371_retry::TERMINAL, roster_schema: retained230_99689371_retry::ROSTER_SCHEMA,
        monitor_command: retained230_99689371_retry::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_99698428_230, all_cpus: "38-45", exclusive: "38-45,102-109",
        guard_cpu: 44, terminal_cpu: 45, terminal_cores: "45,109", first_recorded: retained230_99698428::FIRST,
        terminal_unit: retained230_99698428::TERMINAL, roster_schema: retained230_99698428::ROSTER_SCHEMA,
        monitor_command: retained230_99698428::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_99681184_230, all_cpus: "18-25", exclusive: "18-25,82-89",
        guard_cpu: 24, terminal_cpu: 25, terminal_cores: "25,89", first_recorded: retained230_99681184::FIRST,
        terminal_unit: retained230_99681184::TERMINAL, roster_schema: retained230_99681184::ROSTER_SCHEMA,
        monitor_command: retained230_99681184::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &STOCK_99673304_230, all_cpus: "32-39", exclusive: "32-39,96-103",
        guard_cpu: 38, terminal_cpu: 39, terminal_cores: "39,103", first_recorded: stock230_99673304::FIRST,
        terminal_unit: stock230_99673304::TERMINAL, roster_schema: stock230_99673304::ROSTER_SCHEMA,
        monitor_command: stock230_99673304::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &STOCK_99665644_230, all_cpus: "32-39", exclusive: "32-39,96-103",
        guard_cpu: 38, terminal_cpu: 39, terminal_cores: "39,103", first_recorded: stock230_99665644::FIRST,
        terminal_unit: stock230_99665644::TERMINAL, roster_schema: stock230_99665644::ROSTER_SCHEMA,
        monitor_command: stock230_99665644::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &STOCK_99657573_230, all_cpus: "32-39", exclusive: "32-39,96-103",
        guard_cpu: 38, terminal_cpu: 39, terminal_cores: "39,103", first_recorded: stock230_99657573::FIRST,
        terminal_unit: stock230_99657573::TERMINAL, roster_schema: stock230_99657573::ROSTER_SCHEMA,
        monitor_command: stock230_99657573::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &STOCK_99649822_230, all_cpus: "32-39", exclusive: "32-39,96-103",
        guard_cpu: 38, terminal_cpu: 39, terminal_cores: "39,103", first_recorded: stock230_99649822::FIRST,
        terminal_unit: stock230_99649822::TERMINAL, roster_schema: stock230_99649822::ROSTER_SCHEMA,
        monitor_command: stock230_99649822::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &CORRECTED_DISK_230, all_cpus: "32-39", exclusive: "32-39,96-103",
        guard_cpu: 38, terminal_cpu: 39, terminal_cores: "39,103", first_recorded: disk230_corrected::FIRST,
        terminal_unit: disk230_corrected::TERMINAL, roster_schema: disk230_corrected::ROSTER_SCHEMA,
        monitor_command: disk230_corrected::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &STANDALONE_DISK_229, all_cpus: disk229_standalone::ALL_CPUS, exclusive: disk229_standalone::EXCLUSIVE,
        guard_cpu: 24, terminal_cpu: 25, terminal_cores: "25,89", first_recorded: disk229_standalone::FIRST,
        terminal_unit: disk229_standalone::TERMINAL, roster_schema: disk229_standalone::ROSTER_SCHEMA,
        monitor_command: disk229_standalone::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &CAUSAL_DISK_229, all_cpus: causal229_98986209::ALL_CPUS, exclusive: causal229_98986209::EXCLUSIVE,
        guard_cpu: 24, terminal_cpu: 25, terminal_cores: "25,89", first_recorded: causal229_98986209::FIRST,
        terminal_unit: causal229_98986209::TERMINAL, roster_schema: causal229_98986209::ROSTER_SCHEMA,
        monitor_command: causal229_98986209::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &LATER_CAUSAL_DISK_229, all_cpus: later229_98986209::ALL_CPUS, exclusive: later229_98986209::EXCLUSIVE,
        guard_cpu: 24, terminal_cpu: 25, terminal_cores: "25,89", first_recorded: later229_98986209::FIRST,
        terminal_unit: later229_98986209::TERMINAL, roster_schema: later229_98986209::ROSTER_SCHEMA,
        monitor_command: later229_98986209::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &THIRD_CAUSAL_DISK_229, all_cpus: third229_98986209::ALL_CPUS, exclusive: third229_98986209::EXCLUSIVE,
        guard_cpu: 24, terminal_cpu: 25, terminal_cores: "25,89", first_recorded: third229_98986209::FIRST,
        terminal_unit: third229_98986209::TERMINAL, roster_schema: third229_98986209::ROSTER_SCHEMA,
        monitor_command: third229_98986209::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &FOURTH_CAUSAL_DISK_229, all_cpus: fourth229_98986209::ALL_CPUS, exclusive: fourth229_98986209::EXCLUSIVE,
        guard_cpu: 24, terminal_cpu: 25, terminal_cores: "25,89", first_recorded: fourth229_98986209::FIRST,
        terminal_unit: fourth229_98986209::TERMINAL, roster_schema: fourth229_98986209::ROSTER_SCHEMA,
        monitor_command: fourth229_98986209::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_DISK_229, all_cpus: retained229_98994104::ALL_CPUS, exclusive: retained229_98994104::EXCLUSIVE,
        guard_cpu: 24, terminal_cpu: 25, terminal_cores: "25,89", first_recorded: retained229_98994104::FIRST,
        terminal_unit: retained229_98994104::TERMINAL, roster_schema: retained229_98994104::ROSTER_SCHEMA,
        monitor_command: retained229_98994104::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &FIFTH_DISK_229, all_cpus: fifth229_98994104::ALL_CPUS, exclusive: fifth229_98994104::EXCLUSIVE,
        guard_cpu: 4, terminal_cpu: 5, terminal_cores: "5,69", first_recorded: fifth229_98994104::FIRST,
        terminal_unit: fifth229_98994104::TERMINAL, roster_schema: fifth229_98994104::ROSTER_SCHEMA,
        monitor_command: fifth229_98994104::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &SIXTH_DISK_229, all_cpus: sixth229_98994104::ALL_CPUS, exclusive: sixth229_98994104::EXCLUSIVE,
        guard_cpu: 6, terminal_cpu: 7, terminal_cores: "7,71", first_recorded: sixth229_98994104::FIRST,
        terminal_unit: sixth229_98994104::TERMINAL, roster_schema: sixth229_98994104::ROSTER_SCHEMA,
        monitor_command: sixth229_98994104::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_99001853_DISK_229, all_cpus: retained229_99001853::ALL_CPUS, exclusive: retained229_99001853::EXCLUSIVE,
        guard_cpu: 6, terminal_cpu: 7, terminal_cores: "7,71", first_recorded: retained229_99001853::FIRST,
        terminal_unit: retained229_99001853::TERMINAL, roster_schema: retained229_99001853::ROSTER_SCHEMA,
        monitor_command: retained229_99001853::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &POSTINCIDENT_99001853_DISK_229, all_cpus: retained229_99001853_v5::ALL_CPUS, exclusive: retained229_99001853_v5::EXCLUSIVE,
        guard_cpu: 6, terminal_cpu: 7, terminal_cores: "7,71", first_recorded: retained229_99001853_v5::FIRST,
        terminal_unit: retained229_99001853_v5::TERMINAL, roster_schema: retained229_99001853_v5::ROSTER_SCHEMA,
        monitor_command: retained229_99001853_v5::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &TRACE_DISK_229, all_cpus: disk229_trace::ALL_CPUS, exclusive: disk229_trace::EXCLUSIVE,
        guard_cpu: 24, terminal_cpu: 25, terminal_cores: "25,89", first_recorded: disk229_trace::FIRST,
        terminal_unit: disk229_trace::TERMINAL, roster_schema: disk229_trace::ROSTER_SCHEMA,
        monitor_command: disk229_trace::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &STANDALONE_DISK_264, all_cpus: disk264_standalone::ALL_CPUS, exclusive: disk264_standalone::EXCLUSIVE,
        guard_cpu: 46, terminal_cpu: 47, terminal_cores: "47,111", first_recorded: disk264_standalone::FIRST,
        terminal_unit: disk264_standalone::TERMINAL, roster_schema: disk264_standalone::ROSTER_SCHEMA,
        monitor_command: disk264_standalone::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETRY_DISK_264, all_cpus: disk264_standalone::ALL_CPUS, exclusive: disk264_standalone::EXCLUSIVE,
        guard_cpu: 46, terminal_cpu: 47, terminal_cores: "47,111", first_recorded: disk264_standalone::FIRST,
        terminal_unit: disk264_standalone::RETRY_TERMINAL, roster_schema: disk264_standalone::ROSTER_SCHEMA,
        monitor_command: disk264_standalone::RETRY_MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &STANDALONE_DISK_266, all_cpus: disk266::ALL_CPUS, exclusive: disk266::EXCLUSIVE,
        guard_cpu: 38, terminal_cpu: 39, terminal_cores: "39,103", first_recorded: disk266::FIRST,
        terminal_unit: disk266::TERMINAL, roster_schema: disk266::ROSTER_SCHEMA,
        monitor_command: disk266::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RECORDER_DISK_266, all_cpus: disk266::recorder::ALL_CPUS, exclusive: disk266::recorder::EXCLUSIVE,
        guard_cpu: 62, terminal_cpu: 63, terminal_cores: "63,127", first_recorded: disk266::FIRST,
        terminal_unit: disk266::recorder::TERMINAL, roster_schema: disk266::recorder::ROSTER_SCHEMA,
        monitor_command: disk266::recorder::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &ADJACENT_RECORDER_266, all_cpus: recorder266_115127248::ALL_CPUS, exclusive: recorder266_115127248::EXCLUSIVE,
        guard_cpu: 62, terminal_cpu: 63, terminal_cores: "63,127", first_recorded: recorder266_115127248::FIRST,
        terminal_unit: recorder266_115127248::TERMINAL, roster_schema: recorder266_115127248::ROSTER_SCHEMA,
        monitor_command: recorder266_115127248::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &NEXT_RECORDER_266, all_cpus: recorder266_115133733::ALL_CPUS, exclusive: recorder266_115133733::EXCLUSIVE,
        guard_cpu: 62, terminal_cpu: 63, terminal_cores: "63,127", first_recorded: recorder266_115133733::FIRST,
        terminal_unit: recorder266_115133733::TERMINAL, roster_schema: recorder266_115133733::ROSTER_SCHEMA,
        monitor_command: recorder266_115133733::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_115155416_266, all_cpus: retained266_115155416::ALL_CPUS, exclusive: retained266_115155416::EXCLUSIVE,
        guard_cpu: 62, terminal_cpu: 63, terminal_cores: "63,127", first_recorded: retained266_115155416::FIRST,
        terminal_unit: retained266_115155416::TERMINAL, roster_schema: retained266_115155416::ROSTER_SCHEMA,
        monitor_command: retained266_115155416::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_115161723_266, all_cpus: retained266_115161723::ALL_CPUS, exclusive: retained266_115161723::EXCLUSIVE,
        guard_cpu: 62, terminal_cpu: 63, terminal_cores: "63,127", first_recorded: retained266_115161723::FIRST,
        terminal_unit: retained266_115161723::TERMINAL, roster_schema: retained266_115161723::ROSTER_SCHEMA,
        monitor_command: retained266_115161723::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_115167580_266, all_cpus: retained266_115167580::ALL_CPUS, exclusive: retained266_115167580::EXCLUSIVE,
        guard_cpu: 62, terminal_cpu: 63, terminal_cores: "63,127", first_recorded: retained266_115167580::FIRST,
        terminal_unit: retained266_115167580::TERMINAL, roster_schema: retained266_115167580::ROSTER_SCHEMA,
        monitor_command: retained266_115167580::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_115174703_266, all_cpus: retained266_115174703::ALL_CPUS, exclusive: retained266_115174703::EXCLUSIVE,
        guard_cpu: 62, terminal_cpu: 63, terminal_cores: "63,127", first_recorded: retained266_115174703::FIRST,
        terminal_unit: retained266_115174703::TERMINAL, roster_schema: retained266_115174703::ROSTER_SCHEMA,
        monitor_command: retained266_115174703::MONITOR, custody_field: "bootstrap_custody",
    },

    FirstHourly {
        replay: &RETAINED_115150480_266, all_cpus: retained266_115150480::ALL_CPUS, exclusive: retained266_115150480::EXCLUSIVE,
        guard_cpu: 62, terminal_cpu: 63, terminal_cores: "63,127", first_recorded: retained266_115150480::FIRST,
        terminal_unit: retained266_115150480::TERMINAL, roster_schema: retained266_115150480::ROSTER_SCHEMA,
        monitor_command: retained266_115150480::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_115143762_266, all_cpus: retained266_115143762::ALL_CPUS, exclusive: retained266_115143762::EXCLUSIVE,
        guard_cpu: 62, terminal_cpu: 63, terminal_cores: "63,127", first_recorded: retained266_115143762::FIRST,
        terminal_unit: retained266_115143762::TERMINAL, roster_schema: retained266_115143762::ROSTER_SCHEMA,
        monitor_command: retained266_115143762::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &FOLLOWING_RECORDER_266, all_cpus: recorder266_115139016::ALL_CPUS, exclusive: recorder266_115139016::EXCLUSIVE,
        guard_cpu: 62, terminal_cpu: 63, terminal_cores: "63,127", first_recorded: recorder266_115139016::FIRST,
        terminal_unit: recorder266_115139016::TERMINAL, roster_schema: recorder266_115139016::ROSTER_SCHEMA,
        monitor_command: recorder266_115139016::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &STOCK_DISK_230, all_cpus: disk230::stock::ALL_CPUS, exclusive: disk230::stock::EXCLUSIVE,
        guard_cpu: 22, terminal_cpu: 23, terminal_cores: "23,87", first_recorded: disk230::stock::FIRST,
        terminal_unit: disk230::stock::TERMINAL, roster_schema: disk230::stock::ROSTER_SCHEMA,
        monitor_command: disk230::stock::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_DISK_230, all_cpus: disk230::ALL_CPUS, exclusive: disk230::EXCLUSIVE,
        guard_cpu: 46, terminal_cpu: 47, terminal_cores: "47,111", first_recorded: disk230::FIRST,
        terminal_unit: disk230::TERMINAL, roster_schema: disk230::ROSTER_SCHEMA,
        monitor_command: disk230::MONITOR, custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &HELD_128186873_296, all_cpus: "18-27", exclusive: "18-27,82-91",
        guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 128_164_854,
        terminal_unit: "epoch296-codec-window-128186873-held-terminal-v1.service",
        roster_schema: "foundation-epoch296-128186873-held-roster-binding-v1",
        monitor_command: "monitor-hourly296-128186873-held-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &ADJACENT_128193392_296, all_cpus: "18-27", exclusive: "18-27,82-91",
        guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 128_186_874,
        terminal_unit: "epoch296-codec-window-128193392-adjacent-terminal-v1.service",
        roster_schema: "foundation-epoch296-128193392-adjacent-roster-binding-v1",
        monitor_command: "monitor-hourly296-128193392-adjacent-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &ADJACENT_128199943_296, all_cpus: "18-27", exclusive: "18-27,82-91",
        guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 128_193_393,
        terminal_unit: "epoch296-codec-window-128199943-adjacent-terminal-v1.service",
        roster_schema: "foundation-epoch296-128199943-adjacent-roster-binding-v1",
        monitor_command: "monitor-hourly296-128199943-adjacent-terminal", custody_field: "bootstrap_custody",
    },

    FirstHourly {
        replay: &ADJACENT_128207919_296, all_cpus: "18-27", exclusive: "18-27,82-91",
        guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 128_199_944,
        terminal_unit: "epoch296-codec-window-128207919-adjacent-terminal-v1.service",
        roster_schema: "foundation-epoch296-128207919-adjacent-roster-binding-v1",
        monitor_command: "monitor-hourly296-128207919-adjacent-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &ADJACENT_128215124_296, all_cpus: "18-27", exclusive: "18-27,82-91",
        guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 128_207_920,
        terminal_unit: "epoch296-codec-window-128215124-adjacent-terminal-v1.service",
        roster_schema: "foundation-epoch296-128215124-adjacent-roster-binding-v1",
        monitor_command: "monitor-hourly296-128215124-adjacent-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &ADJACENT_128221989_296, all_cpus: "18-27", exclusive: "18-27,82-91",
        guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 128_215_125,
        terminal_unit: "epoch296-codec-window-128221989-adjacent-terminal-v1.service",
        roster_schema: "foundation-epoch296-128221989-adjacent-roster-binding-v1",
        monitor_command: "monitor-hourly296-128221989-adjacent-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &ADJACENT_128229757_296, all_cpus: "18-27", exclusive: "18-27,82-91",
        guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 128_221_990,
        terminal_unit: "epoch296-codec-window-128229757-adjacent-terminal-v1.service",
        roster_schema: "foundation-epoch296-128229757-adjacent-roster-binding-v1",
        monitor_command: "monitor-hourly296-128229757-adjacent-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &ADJACENT_128237150_296, all_cpus: "18-27", exclusive: "18-27,82-91",
        guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 128_229_758,
        terminal_unit: "epoch296-codec-window-128237150-adjacent-terminal-v1.service",
        roster_schema: "foundation-epoch296-128237150-adjacent-roster-binding-v1",
        monitor_command: "monitor-hourly296-128237150-adjacent-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_128245311_296, all_cpus: "18-27", exclusive: "18-27,82-91",
        guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 128_229_758,
        terminal_unit: "epoch296-retained-128245311-split-terminal-v1.service",
        roster_schema: "foundation-epoch296-128245311-retained-split-roster-binding-v1",
        monitor_command: "monitor-hourly296-128245311-retained-split-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &RETAINED_128258593_296, all_cpus: "18-27", exclusive: "18-27,82-91",
        guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 128_229_758,
        terminal_unit: "epoch296-retained-128258593-split-terminal-v1.service",
        roster_schema: "foundation-epoch296-128258593-retained-split-roster-binding-v1",
        monitor_command: "monitor-hourly296-128258593-retained-split-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &DIRECT_128273877_296, all_cpus: "18-27", exclusive: "18-27,82-91",
        guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 128_258_594,
        terminal_unit: "epoch296-direct-128273877-split-terminal-v1.service",
        roster_schema: "foundation-epoch296-128273877-direct-split-roster-binding-v1",
        monitor_command: "monitor-hourly296-128273877-direct-split-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &DIRECT_128287189_296, all_cpus: "18-27", exclusive: "18-27,82-91",
        guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 128_273_878,
        terminal_unit: "epoch296-direct-128287189-split-terminal-v1.service",
        roster_schema: "foundation-epoch296-128287189-direct-split-roster-binding-v1",
        monitor_command: "monitor-hourly296-128287189-direct-split-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &DIRECT_128301969_296, all_cpus: "18-27", exclusive: "18-27,82-91",
        guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 128_287_190,
        terminal_unit: "epoch296-direct-128301969-split-terminal-v1.service",
        roster_schema: "foundation-epoch296-128301969-direct-split-roster-binding-v1",
        monitor_command: "monitor-hourly296-128301969-direct-split-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &DIRECT_128311552_296, all_cpus: "18-27", exclusive: "18-27,82-91",
        guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 128_301_970,
        terminal_unit: "epoch296-direct-128311552-split-terminal-v1.service",
        roster_schema: "foundation-epoch296-128311552-direct-split-roster-binding-v1",
        monitor_command: "monitor-hourly296-128311552-direct-split-terminal", custody_field: "bootstrap_custody",
    },
    FirstHourly {
        replay: &DIRECT_128311552_296_RETRY, all_cpus: "18-27", exclusive: "18-27,82-91",
        guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 128_301_970,
        terminal_unit: "epoch296-direct-128311552-split-terminal-v2.service",
        roster_schema: "foundation-epoch296-128311552-direct-split-roster-binding-v1",
        monitor_command: "monitor-hourly296-128311552-direct-split-retry-terminal", custody_field: "bootstrap_custody",
    },
];

pub(super) fn first_hourly(unit: &str) -> Option<&'static FirstHourly> {
    FIRST_HOURLY.iter().find(|scope| scope.replay.unit == unit)
}

pub(super) const HOURLY_231: Focused = Focused {
    epoch: 231,
    unit: "horizon-qualify-checkpoint-continuation-231-99811168-v1.service",
    guard: "horizon-231-hourly-99811168-protective-v1",
    cpus: "48-53",
    scratch_cap: 4 << 30,
    receipt_disk: 256 << 20,
    producer_memory: 100 << 30,
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99811168-v1",
    first: 99_803_090,
    last: 99_811_168,
    kind: "epoch231-private-hourly-checkpoint",
    preflight_schema: "foundation-epoch231-hourly-runtime-static-preflight-v1",
    state: "/var/lib/jetstreamer/horizon231-hourly-99811168-runtime-v1",
    preflight_sha: "45558de3f80de3bc328ae79bc624ab01547205a136555113fa981844d90a8e99",
    profile_sha: "708d1c5bd78a51f33c768ef2a03e259e6a794d484f78adbf61f2f176989504e4",
};
pub(super) const EXTENSION_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99819190-v1.service",
    guard: "horizon-231-hourly-99819190-protective-v1",
    scratch_cap: 8 << 30,
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99819190-v1",
    last: 99_819_190,
    state: "/var/lib/jetstreamer/horizon231-hourly-99819190-runtime-v1",
    preflight_sha: "382912a1593ab46c0e7b71556534a036f0c15ac8300d86bae9bc1a29880d2a6a",
    profile_sha: "7923171b4e49eed152e0397b01b5bdb9d6555888526d73c2e1a8567597dff22c",
    ..HOURLY_231
};
pub(super) const RETRY_EXTENSION_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99819190-v2.service",
    guard: "horizon-231-hourly-99819190-protective-v2",
    producer_memory: 144 << 30,
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99819190-v2",
    state: "/var/lib/jetstreamer/horizon231-hourly-99819190-runtime-v2",
    preflight_sha: "ae06023f799b97e28b331e2dea17c1660a0e8a3116ce1770ba8e4ac361230712",
    profile_sha: "b9d4f0d3a63faabcc56b15139938ae92ddac738f20e203a9f3ea82dde7b34e0f",
    ..EXTENSION_231
};
pub(super) const FOLLOWING_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99826585-v1.service",
    guard: "horizon-231-hourly-99826585-protective-v1",
    scratch_cap: 12 << 30,
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99826585-v1",
    last: 99_826_585,
    state: "/var/lib/jetstreamer/horizon231-hourly-99826585-runtime-v1",
    preflight_sha: "fa5c959f41cfcdf2e10be19920468c7f6909b6181945960153ad6024edfca85b",
    profile_sha: "cb2d3a61a993b3b490f180e74f34c0e720a33bf95e32a025461d2351a6c353c8",
    ..RETRY_EXTENSION_231
};
pub(super) const FOLLOWING_231_FLAG: &str = "--hourly231-99826585-quote";
pub(super) const HOURLY_99834333_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99834333-v1.service",
    guard: "horizon-231-hourly-99834333-protective-v1",
    scratch_cap: 16 << 30,
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99834333-v1",
    last: 99_834_333,
    state: "/var/lib/jetstreamer/horizon231-hourly-99834333-runtime-v1",
    preflight_sha: "5c62631815447fd02dbb56bfe1a9ff075d248c6aec906a75840db98f8a014e90",
    profile_sha: "b3ec44a2e6ffcb4e0aa40c5744ba8522d232c4aa6f5700ab85481725f5735087",
    ..FOLLOWING_231
};
pub(super) const HOURLY_99834333_231_FLAG: &str = "--hourly231-99834333-quote";
pub(super) const HOURLY_99841973_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99841973-v1.service",
    guard: "horizon-231-hourly-99841973-protective-v1",
    scratch_cap: 20 << 30,
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99841973-v1",
    last: 99_841_973,
    state: "/var/lib/jetstreamer/horizon231-hourly-99841973-runtime-v1",
    preflight_sha: "2b1753aa0f9a3d86c1c33e8360d0fb6be2a50d2a8a58b2974c0c1fb406c18302",
    profile_sha: "c50e8b999eeb33537509d2fab6c69061858a0d61d519ecb5b0a02b8210213dc8",
    ..HOURLY_99834333_231
};
pub(super) const HOURLY_99841973_231_FLAG: &str = "--hourly231-99841973-quote";

pub(super) const ADJACENT_99849803_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99849803-v1.service",
    guard: "horizon-231-adjacent-99849803-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99849803-v1",
    first: 99_841_974,
    last: 99_849_803,
    preflight_schema: "foundation-epoch231-adjacent-runtime-static-preflight-v1",
    state: "/var/lib/jetstreamer/horizon231-adjacent-99849803-runtime-v1",
    preflight_sha: "ac1b4674c9ec9c69d57fa7457a2dcd4ca1a74d8b25ace2b0e52519d5448e31e7",
    profile_sha: "8ead144b3edd311f189427427b69c781c6b977d7bbd1ac7b292787d430738327",
    ..HOURLY_99841973_231
};
pub(super) const ADJACENT_99849803_231_FLAG: &str = "--adjacent231-99849803-quote";

pub(super) const ADJACENT_RETRY_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99849803-v2.service",
    guard: "horizon-231-adjacent-99849803-protective-v2",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99849803-v2",
    state: "/var/lib/jetstreamer/horizon231-adjacent-99849803-runtime-v2",
    preflight_sha: "45a7a928aab174d242296685447a049ae5ae56c97ad154760d42008edb24f5e1",
    profile_sha: "53f4e4fde6e34981c4f969ec144918c427992f6dd30ce98bff9c023d906ef0ba",
    ..ADJACENT_99849803_231
};
pub(super) const ADJACENT_RETRY_231_FLAG: &str = "--adjacent231-99849803-retry-quote";

pub(super) const ADJACENT_99857650_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99857650-v1.service",
    guard: "horizon-231-adjacent-99857650-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99857650-v1",
    first: 99_849_804,
    last: 99_857_650,
    state: "/var/lib/jetstreamer/horizon231-adjacent-99857650-runtime-v1",
    preflight_sha: "207b2ea3b2f31c616e3950c0d0367bdca0ab7f7560d3921c304ebb67bc6a5e63",
    profile_sha: "4a62dcd013d04c51e32c9d508a892d89469a5b32b3555215491626401f7fd7a1",
    ..ADJACENT_99849803_231
};
pub(super) const ADJACENT_99857650_231_FLAG: &str = "--adjacent231-99857650-quote";
pub(super) const ADJACENT_99865367_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99865367-v1.service",
    guard: "horizon-231-adjacent-99865367-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99865367-v1",
    first: 99_857_651,
    last: 99_865_367,
    state: "/var/lib/jetstreamer/horizon231-adjacent-99865367-runtime-v1",
    preflight_sha: "6d7977527e4368c495ab645006a52cf0d281c95185470347d17c3973d085ddd1",
    profile_sha: "ff2a0d554907ed92931f6487919dedf9410a1677d2dd79ef7556136c338368c3",
    ..ADJACENT_99849803_231
};

pub(super) const ADJACENT_99873490_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99873490-v1.service",
    guard: "horizon-231-adjacent-99873490-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99873490-v1",
    first: 99_865_368,
    last: 99_873_490,
    state: "/var/lib/jetstreamer/horizon231-adjacent-99873490-runtime-v1",
    preflight_sha: "9bc591bae0d72e23ab8e5823c0504d0b2ac7166949c73098ea6b031f3a8fc9e6",
    profile_sha: "88336076e1b06181c884a42d0d3003769c4dc5061e24a9c946b132945dbbd743",
    ..ADJACENT_99849803_231
};

pub(super) const ADJACENT_99881173_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99881173-v1.service",
    guard: "horizon-231-adjacent-99881173-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99881173-v1",
    first: 99_873_491,
    last: 99_881_173,
    state: "/var/lib/jetstreamer/horizon231-adjacent-99881173-runtime-v1",
    preflight_sha: "afeaf4a86d4ffc3fdcc0ac2883da61ad4dfacf8dfa8ac507259d578b08a91a89",
    profile_sha: "b9598953155a979dde26df1037b7ae9109392d4aa7fce72c6a3dd009a500fb19",
    ..ADJACENT_99849803_231
};
pub(super) const RETAINED_99888826_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99888826-retained-v1.service",
    guard: "horizon-231-99888826-retained-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99888826-retained-v1",
    last: 99_888_826,
    scratch_cap: 24 << 30,
    state: "/var/lib/jetstreamer/horizon231-99888826-retained-runtime-v1",
    preflight_sha: "ba13c123dda2d7ad2d79c4d9d00e04f37894d26e7d0e4fd4a857caefc5da38a4",
    profile_sha: "1f4eca48a3ee5273d14a3fa9a1e8d2e18cc165423b313663b9a9bea04e22e767",
    ..ADJACENT_99881173_231
};
pub(super) const RETAINED_99888826_RETRY_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99888826-retained-retry-v2.service",
    guard: "horizon-231-99888826-retained-retry-protective-v2",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99888826-retained-retry-v2",
    state: "/var/lib/jetstreamer/horizon231-99888826-retained-retry-runtime-v2",
    scratch_cap: 12 << 30,
    preflight_sha: match option_env!("JETSTREAMER_EPOCH231_99888826_RETRY_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    profile_sha: match option_env!("JETSTREAMER_EPOCH231_99888826_RETRY_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    ..RETAINED_99888826_231
};
pub(super) const RETAINED_99896114_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99896114-retained-v1.service",
    guard: "horizon-231-99896114-retained-protective-v1",
    cpus: "0-5",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99896114-retained-v1",
    state: "/var/lib/jetstreamer/horizon231-99896114-retained-runtime-v1",
    last: 99_896_114,
    preflight_sha: match option_env!("JETSTREAMER_EPOCH231_99896114_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    profile_sha: match option_env!("JETSTREAMER_EPOCH231_99896114_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    ..RETAINED_99888826_RETRY_231
};
pub(super) const RETAINED_99896114_231_FLAG: &str = "--retained231-99896114-quote";
pub(super) const RETAINED_99904088_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99904088-retained-v1.service",
    guard: "horizon-231-99904088-retained-protective-v1",
    cpus: "0-5",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99904088-retained-v1",
    state: "/var/lib/jetstreamer/horizon231-99904088-retained-runtime-v1",
    last: 99_904_088,
    preflight_sha: match option_env!("JETSTREAMER_EPOCH231_99904088_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    profile_sha: match option_env!("JETSTREAMER_EPOCH231_99904088_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    ..RETAINED_99888826_RETRY_231
};
pub(super) const RETAINED_99904088_231_FLAG: &str = "--retained231-99904088-quote";
pub(super) const RETAINED_99911642_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99911642-retained-v1.service",
    guard: "horizon-231-99911642-retained-protective-v1",
    cpus: "0-5",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99911642-retained-v1",
    state: "/var/lib/jetstreamer/horizon231-99911642-retained-runtime-v1",
    last: 99_911_642,
    scratch_cap: 16 << 30,
    preflight_sha: match option_env!("JETSTREAMER_EPOCH231_99911642_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    profile_sha: match option_env!("JETSTREAMER_EPOCH231_99911642_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    ..RETAINED_99888826_RETRY_231
};
pub(super) const RETAINED_99911642_231_FLAG: &str = "--retained231-99911642-quote";

pub(super) const RETAINED_99919374_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99919374-retained-v1.service",
    guard: "horizon-231-99919374-retained-protective-v1",
    cpus: "0-5",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99919374-retained-v1",
    state: "/var/lib/jetstreamer/horizon231-99919374-retained-runtime-v1",
    last: 99_919_374,
    scratch_cap: 20 << 30,
    preflight_sha: match option_env!("JETSTREAMER_EPOCH231_99919374_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    profile_sha: match option_env!("JETSTREAMER_EPOCH231_99919374_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    ..RETAINED_99888826_RETRY_231
};

pub(super) const RETAINED_99926737_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99926737-retained-v1.service",
    guard: "horizon-231-99926737-retained-protective-v1",
    cpus: "0-5",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99926737-retained-v1",
    state: "/var/lib/jetstreamer/horizon231-99926737-retained-runtime-v1",
    last: 99_926_737,
    scratch_cap: 20 << 30,
    preflight_sha: match option_env!("JETSTREAMER_EPOCH231_99926737_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    profile_sha: match option_env!("JETSTREAMER_EPOCH231_99926737_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    ..RETAINED_99888826_RETRY_231
};

pub(super) const DIRECT_99926737_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99926737-direct-v1.service",
    guard: "horizon-231-99926737-direct-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99926737-direct-v1",
    state: "/var/lib/jetstreamer/horizon231-99926737-direct-runtime-v1",
    first: 99_919_375,
    scratch_cap: 6 << 30,
    receipt_disk: 128 << 20,
    producer_memory: 192 << 30,
    preflight_schema: "foundation-epoch231-direct-runtime-static-preflight-v1",
    preflight_sha: "666af6df40b9bdfc189b5d935744b404fd1a34be04f46beb38454421017466dc",
    profile_sha: "c91ead0e03209e51ac9dedfea44a4a866bfd6f8596d530a9ebfc4c780826a769",
    ..RETAINED_99926737_231
};
pub(super) const DIRECT_99926737_231_FLAG: &str = "--direct231-99926737-quote";

pub(super) const RETAINED_99934488_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99934488-retained-v1.service",
    guard: "horizon-231-99934488-retained-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99934488-retained-v1",
    state: "/var/lib/jetstreamer/horizon231-99934488-retained-runtime-v1",
    last: 99_934_488,
    scratch_cap: 8 << 30,
    preflight_schema: "foundation-epoch231-99934488-retained-static-preflight-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH231_99934488_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    profile_sha: match option_env!("JETSTREAMER_EPOCH231_99934488_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    ..DIRECT_99926737_231
};
pub(super) const RETAINED_99934488_231_FLAG: &str = "--retained231-99934488-quote";

pub(super) const RETAINED_99941839_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99941839-retained-dec11-v1.service",
    guard: "horizon-231-99941839-retained-protective-dec11-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99941839-retained-dec11-v1",
    state: "/var/lib/jetstreamer/horizon231-99941839-retained-runtime-dec11-v1",
    last: 99_941_839,
    scratch_cap: 16 << 30,
    preflight_schema: "foundation-epoch231-99941839-retained-static-preflight-v1",
    preflight_sha: "2d9c568a576bc81002f8bdef2ba9d64dcd0d7440aaa45c51343f05277eb9e47a",
    profile_sha: "008bbedcd906ac680fab03f2ed9cbb96422d441f37d3195e0089c0228de95151",
    ..DIRECT_99926737_231
};
pub(super) const RETAINED_99941839_231_FLAG: &str = "--retained231-99941839-quote";

pub(super) const RETAINED_99941839_231_WATCHER: FirstHourly = FirstHourly {
    replay: &RETAINED_99941839_231, all_cpus: "0-7", exclusive: "0-7,64-71",
    guard_cpu: 7, terminal_cpu: 6, terminal_cores: "6,70", first_recorded: 99_919_375,
    terminal_unit: "epoch231-99941839-retained-terminal-dec11-v1.service",
    roster_schema: "foundation-epoch231-99941839-retained-replay-roster-binding-v1",
    monitor_command: "monitor-hourly231-99941839-retained-terminal", custody_field: "source",
};
pub(super) const RETAINED_99950049_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99950049-retained-dec12-v1.service",
    guard: "horizon-231-99950049-retained-protective-dec12-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99950049-retained-dec12-v1",
    state: "/var/lib/jetstreamer/horizon231-99950049-retained-runtime-dec12-v1",
    last: 99_950_049,
    scratch_cap: 16 << 30,
    preflight_schema: "foundation-epoch231-99950049-retained-static-preflight-v1",
    preflight_sha: "a8ff23e429f8a97775f7bbfa60b99519ee264ba7d38c1ce35189c51caaee5e15",
    profile_sha: "437b8fa0784b3b49204b9b4b68add43227cd4cac3759c73dd70370708cc48447",
    cpus: "38-43", ..DIRECT_99926737_231
};
pub(super) const RETAINED_99950049_231_FLAG: &str = "--retained231-99950049-quote";

pub(super) const RETAINED_99950049_231_WATCHER: FirstHourly = FirstHourly {
    replay: &RETAINED_99950049_231, all_cpus: "38-45", exclusive: "38-45,102-109",
    guard_cpu: 45, terminal_cpu: 44, terminal_cores: "44,108", first_recorded: 99_919_375,
    terminal_unit: "epoch231-99950049-retained-terminal-dec12-v1.service",
    roster_schema: "foundation-epoch231-99950049-retained-replay-roster-binding-v1",
    monitor_command: "monitor-hourly231-99950049-retained-terminal", custody_field: "source",
};

pub(super) const RETAINED_99958116_231: Focused = Focused {
    unit: retained231_99958116::UNIT, guard: retained231_99958116::GUARD,
    root: retained231_99958116::ROOT, state: retained231_99958116::STATE,
    first: 99_919_375, last: 99_958_116, cpus: "16-19",
    scratch_cap: retained231_99958116::TREE,
    receipt_disk: retained231_99958116::RECEIPTS_AND_SAMPLING,
    producer_memory: retained231_99958116::RAM,
    preflight_schema: "foundation-231-99958116-production-preflight-v1",
    preflight_sha: retained231_99958116::PREFLIGHT_SHA,
    profile_sha: retained231_99958116::PROFILE_SHA,
    ..DIRECT_99926737_231
};
pub(super) const RETAINED_99958116_231_FLAG: &str = retained231_99958116::FLAG;
pub(super) const RETAINED_99958116_231_WATCHER: FirstHourly = FirstHourly {
    replay: &RETAINED_99958116_231, all_cpus: retained231_99958116::ALL_CPUS,
    exclusive: retained231_99958116::EXCLUSIVE,
    guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 99_919_375,
    terminal_unit: retained231_99958116::WATCHER,
    roster_schema: "foundation-epoch231-99958116-retained-replay-roster-binding-v1",
    monitor_command: "monitor-hourly231-99958116-retained-terminal", custody_field: "source",
};

pub(super) const RETAINED_99958116_RETRY_231: Focused = Focused {
    unit: retained231_99958116_retry::UNIT, guard: retained231_99958116_retry::GUARD,
    root: retained231_99958116_retry::ROOT, state: retained231_99958116_retry::STATE,
    first: 99_919_375, last: 99_958_116, cpus: "16-19",
    scratch_cap: retained231_99958116_retry::TREE,
    receipt_disk: retained231_99958116_retry::RECEIPTS_AND_SAMPLING,
    producer_memory: retained231_99958116_retry::RAM,
    preflight_schema: "foundation-231-99958116-production-preflight-retry-v3",
    preflight_sha: retained231_99958116_retry::PREFLIGHT_SHA,
    profile_sha: retained231_99958116_retry::PROFILE_SHA,
    ..DIRECT_99926737_231
};
pub(super) const RETAINED_99958116_RETRY_231_FLAG: &str = retained231_99958116_retry::FLAG;
pub(super) const RETAINED_99958116_RETRY_231_WATCHER: FirstHourly = FirstHourly {
    replay: &RETAINED_99958116_RETRY_231, all_cpus: retained231_99958116_retry::ALL_CPUS,
    exclusive: retained231_99958116_retry::EXCLUSIVE,
    guard_cpu: 26, terminal_cpu: 27, terminal_cores: "27,91", first_recorded: 99_919_375,
    terminal_unit: retained231_99958116_retry::WATCHER,
    roster_schema: "foundation-epoch231-99958116-retained-replay-roster-binding-v1",
    monitor_command: "monitor-hourly231-99958116-retained-retry-terminal", custody_field: "source",
};

pub(super) const RETAINED_99919374_REPAIR_231: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-231-99919374-retained-repair-v1.service",
    guard: "horizon-231-99919374-retained-repair-protective-v1",
    cpus: "0-5",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99919374-retained-repair-v1",
    state: "/var/lib/jetstreamer/horizon231-99919374-retained-repair-runtime-v1",
    last: 99_919_374,
    scratch_cap: 20 << 30,
    preflight_sha: match option_env!("JETSTREAMER_EPOCH231_99919374_REPAIR_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    profile_sha: match option_env!("JETSTREAMER_EPOCH231_99919374_REPAIR_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    ..RETAINED_99888826_RETRY_231
};
pub(super) const RETAINED_99919374_231_FLAG: &str = "--retained231-99919374-quote";
pub(super) const RETAINED_99926737_231_FLAG: &str = "--retained231-99926737-quote";
pub(super) const RETAINED_99919374_REPAIR_231_FLAG: &str = "--retained231-99919374-repair-quote";
pub(super) const RETAINED_99896114_231_CPUS: &str = "0-5,7,9";
pub(super) const RETAINED_99896114_231_EXCLUSIVE: &str = "0-5,7,9,64-69,71,73";

pub(super) const RETAINED_99888826_RETRY_231_FLAG: &str = "--retained231-99888826-retry-quote";
pub(super) const RETAINED_99888826_231_FLAG: &str = "--retained231-99888826-quote";
pub(super) const RETAINED_99888826_231_CPUS: &str = "48-55";
pub(super) const RETAINED_99888826_231_EXCLUSIVE: &str = "48-55,112-119";

pub(super) const ADJACENT_99865367_231_FLAG: &str = "--adjacent231-99865367-quote";
pub(super) const ADJACENT_99873490_231_FLAG: &str = "--adjacent231-99873490-quote";
pub(super) const ADJACENT_99881173_231_FLAG: &str = "--adjacent231-99881173-quote";

pub(super) const RETRY_EXTENSION_231_FLAG: &str = "--hourly231-99819190-retry-quote";
pub(super) const EXTENSION_231_FLAG: &str = "--hourly231-99819190-quote";
pub(super) const HOURLY_231_ALL_CPUS: &str = "48-54";
pub(super) const HOURLY_231_EXCLUSIVE: &str = "48-54,112-118";
pub(super) const HOURLY_231_FLAG: &str = "--hourly231-99811168-quote";

pub(super) fn by_unit(unit: &str) -> Option<&'static Focused> {
    SCOPES.iter().copied().find(|scope| scope.unit == unit)
}

pub(super) const LOADER_296: Focused = Focused {
    epoch: 296,
    unit: "horizon-qualify-296-loader-upgrade-focused-v2.service",
    guard: "horizon-296-loader-upgrade-focused-protective-v2",
    cpus: "56-63",
    scratch_cap: 160 << 30,
    receipt_disk: 64 << 20,
    producer_memory: 173_207_977_984,
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-loader-upgrade-focused-v2",
    first: 127_953_994,
    last: 127_961_108,
    kind: "epoch296-private-loader-upgrade-diagnostic",
    preflight_schema: "foundation-epoch296-focused-loader-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-loader-upgrade-focused-v2",
    preflight_sha: "d93ae64c1058439379dafd6e9ffe3c1622ffaa9c8bbf8f16c8d505704c54e260",
    profile_sha: "f6318333fc088dee3c6109cb6434eba0fddb916ed6ed143bfd7ffca27a59beba",
};

pub(super) const GAP_230: Focused = Focused {
    epoch: 230,
    unit: "horizon-qualify-230-short-gap-v1.service",
    guard: "horizon-230-short-gap-protective-v1",
    cpus: "72-79",
    scratch_cap: 208 << 30,
    receipt_disk: 256 << 20,
    producer_memory: 225_000_000_000,
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-short-gap-v1",
    first: 99_383_573,
    last: 99_430_284,
    kind: "epoch230-private-short-gap",
    preflight_schema: "foundation-epoch230-focused-short-gap-preflight-v1",
    state: "/var/lib/jetstreamer/horizon230-short-gap-runtime-v1",
    preflight_sha: "1b9a96e850cb4b050f2f64ee90665399dbddc7c9b2a71fe5afb32796b2518dcb",
    profile_sha: "95aebc954169426d79663a297b8c445a9c3ca5b759a84fc96e51cd5f77313982",
};

pub(super) const HOURLY_230: Focused = Focused {
    epoch: 230,
    unit: "horizon-qualify-230-middle-hourly-first-v1.service",
    guard: "horizon-230-middle-hourly-first-protective-v1",
    cpus: "72-79",
    scratch_cap: 208 << 30,
    receipt_disk: 256 << 20,
    producer_memory: 225_000_000_000,
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-middle-hourly-first-v1",
    first: 99_437_434,
    last: 99_476_782,
    kind: "epoch230-private-first-hourly-window",
    preflight_schema: "foundation-epoch230-middle-hourly-first-runtime-preflight-v1",
    state: "/var/lib/jetstreamer/horizon230-middle-hourly-first-runtime-v1",
    preflight_sha: "fae42b5f5183a21bed46786ddc0d23819ee1eadec8c84f9dd1a3f6debbec113b",
    profile_sha: "f54a68b09830f1ae8048b4a1db29ad63f0d10cba02d34a6a06b19dbeb3f7eaab",
};

pub(super) const SECOND_HOURLY_230: Focused = Focused {
    epoch: 230,
    unit: "horizon-qualify-230-middle-hourly-second-v1.service",
    guard: "horizon-230-middle-hourly-second-protective-v1",
    cpus: "48-55",
    scratch_cap: 208 << 30,
    receipt_disk: 256 << 20,
    producer_memory: 225_000_000_000,
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-middle-hourly-second-v1",
    first: 99_476_783,
    last: 99_516_304,
    kind: "epoch230-private-second-hourly-window",
    preflight_schema: "foundation-epoch230-middle-hourly-second-runtime-preflight-v1",
    state: "/var/lib/jetstreamer/horizon230-middle-hourly-second-runtime-v1",
    preflight_sha: "b7d2b77d99c3d42d6e85b9b724876ba700f6c598df75ade8bcc7db945907edda",
    profile_sha: "76787b9a49ef39f2ae2e7cb6053abdc4e1d075301527e72b1878f9165c9cfe38",
};

pub(super) const FIRST_7871_230: Focused = Focused {
    epoch: 230,
    unit: "horizon-qualify-230-first-7871-v1.service",
    guard: "horizon-230-first-7871-protective-v1",
    cpus: "48-55",
    scratch_cap: 90 << 30,
    receipt_disk: 256 << 20,
    producer_memory: 225_000_000_000,
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-first-7871-v1",
    first: 99_437_434,
    last: 99_445_304,
    kind: "epoch230-private-first-7871-window",
    preflight_schema: "foundation-epoch230-first-7871-runtime-preflight-v1",
    state: "/var/lib/jetstreamer/horizon230-first-7871-runtime-v1",
    preflight_sha: "3c0d5ac1c970cffa0473fa3c5d01ad2466f7d041b4fe25dc7cdb65039688a3ea",
    profile_sha: "7d3a7c8bad8d3b257622800874a92a278d287a6b1cd6d377f729c2e139e9f4fd",
};

pub(super) const SUCCESSOR_REPLAY_230: Focused = Focused {
    unit: "horizon-qualify-230-successor-99516304-v1.service",
    guard: "horizon-230-successor-99516304-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-successor-99516304-v1",
    first: 99_516_305,
    last: 99_524_336,
    kind: "epoch230-private-successor-99516304-window",
    preflight_schema: "foundation-epoch230-successor-runtime-preflight-v1",
    state: "/var/lib/jetstreamer/horizon230-successor-99516304-runtime-v1",
    preflight_sha: "a91b6d9623091e5e4e830f9889fc3d4d4f814947b804d5e01d5070845c594d0e",
    profile_sha: "5a3fbf5e9cc3289a374a2cf54b6b78f3dfa859bb92d54b75625ea1f3daa204a2",
    ..FIRST_7871_230
};

pub(super) const FOLLOWING_REPLAY_230: Focused = Focused {
    unit: "horizon-qualify-230-following-99524336-v1.service",
    guard: "horizon-230-following-99524336-protective-v1",
    cpus: "56-63",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-following-99524336-v1",
    first: 99_524_337,
    last: 99_532_078,
    kind: "epoch230-private-following-99524336-window",
    preflight_schema: "foundation-epoch230-following-runtime-preflight-v1",
    state: "/var/lib/jetstreamer/horizon230-following-99524336-runtime-v1",
    preflight_sha: "71c1218c2a81e272396f86ca9d91423b40e4ccdd0b122a387e8653d9b81a7c2b",
    profile_sha: "a2c08987ff645aefaff152f9e03a7e2f512c23ef2f2c5d3ea46fc6e11a586fe1",
    ..FIRST_7871_230
};
pub(super) const FOLLOWING_REPLAY_230_EXCLUSIVE: &str = "56-63,120-127";

pub(super) const FOLLOWING_99532078_230: Focused = Focused {
    unit: "horizon-qualify-230-following-99532078-v1.service",
    guard: "horizon-230-following-99532078-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-following-99532078-v1",
    first: 99_532_079,
    last: 99_540_161,
    kind: "epoch230-private-following-99532078-window",
    preflight_schema: "foundation-epoch230-following-runtime-preflight-v1",
    state: "/var/lib/jetstreamer/horizon230-following-99532078-runtime-v1",
    preflight_sha: "be697f6b1ff0850a750f55aa64f39348c9dbd43693c5cd802acc25ebf3e0b2ce",
    profile_sha: "10e4f6c3aba2b939dbf4f14d7f2ceae27f66b459c20a3355c7f2fdca9f83f638",
    ..FOLLOWING_REPLAY_230
};

pub(super) const FOLLOWING_99532078_230_FLAG: &str = "--following230-99540161-replay-quote";
pub(super) const FOLLOWING_99540161_230_FLAG: &str = "--following230-99547701-replay-quote";

pub(super) const FOLLOWING_99540161_230: Focused = Focused {
    unit: "horizon-qualify-230-following-99540161-v1.service",
    guard: "horizon-230-following-99540161-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-following-99540161-v1",
    first: 99_540_162,
    last: 99_547_701,
    kind: "epoch230-private-following-99540161-window",
    state: "/var/lib/jetstreamer/horizon230-following-99540161-runtime-v1",
    preflight_sha: "eea7d0a0c167f5533dcd6472d4c1932c2afa73897a02620d7f434e9124bec159",
    profile_sha: "a9e9804de6d5b9a2b6259d168e3c16a375caad97d75c2e6ed0e36120179756e5",
    ..FOLLOWING_99532078_230
};

pub(super) const FOLLOWING_99547701_230_FLAG: &str = "--following230-99556007-replay-quote";

pub(super) const FOLLOWING_99547701_230: Focused = Focused {
    unit: "horizon-qualify-230-following-99547701-v1.service",
    guard: "horizon-230-following-99547701-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-following-99547701-v1",
    first: 99_547_702,
    last: 99_556_007,
    kind: "epoch230-private-following-99547701-window",
    state: "/var/lib/jetstreamer/horizon230-following-99547701-runtime-v1",
    preflight_sha: "db8fd6d1531e829ab7d64d3d0497d9873d4c568c324b140d34e2ec5e026f9e31",
    profile_sha: "5dc2f2943b126055a20552238c7c436d82521cef089a218eb662759068a16ad2",
    ..FOLLOWING_99532078_230
};

pub(super) const FOLLOWING_99556007_230_FLAG: &str = "--following230-99563895-replay-quote";

pub(super) const FOLLOWING_99556007_230: Focused = Focused {
    unit: "horizon-qualify-230-following-99556007-v1.service",
    guard: "horizon-230-following-99556007-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-following-99556007-v1",
    first: 99_556_008,
    last: 99_563_895,
    kind: "epoch230-private-following-99556007-window",
    state: "/var/lib/jetstreamer/horizon230-following-99556007-runtime-v1",
    preflight_schema: "foundation-epoch230-following-replay-preflight-v1",
    preflight_sha: "37a6096f018cd538e250e82bc2340196b17fb44fa91ff0cd5e328ed09be83200",
    profile_sha: "bf18700890a394602a31bf7c77ca6a7a7de3601085906192355267f2a8ae712a",
    ..FOLLOWING_99532078_230
};

pub(super) const RETAINED_99571829_230_FLAG: &str = "--retained230-99571829-replay-quote";
pub(super) const RETAINED_99571829_230: Focused = Focused {
    unit: "horizon-qualify-230-retained-99571829-v1.service",
    guard: "horizon-230-retained-99571829-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-retained-99571829-v1",
    state: "/var/lib/jetstreamer/horizon230-retained-99571829-runtime-v1",
    kind: "epoch230-private-retained-99571829-window",
    first: 99_556_008,
    last: 99_571_829,
    cpus: "18-25",
    producer_memory: 144 << 30,
    preflight_schema: "foundation-epoch230-99571829-retained-runtime-preflight-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99571829_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99571829_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    ..FOLLOWING_99556007_230
};
pub(super) const RETAINED_99579782_230_FLAG: &str = "--retained230-99579782-replay-quote";
pub(super) const RETAINED_99579782_230: Focused = Focused {
    unit: "horizon-qualify-230-retained-99579782-v1.service",
    guard: "horizon-230-retained-99579782-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-retained-99579782-v1",
    state: "/var/lib/jetstreamer/horizon230-retained-99579782-runtime-v1",
    kind: "epoch230-private-retained-99579782-window",
    first: 99_556_008,
    last: 99_579_782,
    scratch_cap: 80 << 30,
    cpus: "18-25",
    producer_memory: 144 << 30,
    preflight_schema: "foundation-epoch230-99579782-retained-runtime-preflight-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99579782_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99579782_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    ..FOLLOWING_99556007_230
};

pub(super) const RETAINED_99579782_RETRY_230_FLAG: &str = "--retained230-99579782-retry-replay-quote";
pub(super) const RETAINED_99579782_RETRY_230: Focused = Focused {
    unit: "horizon-qualify-230-retained-99579782-retry-v1.service",
    guard: "horizon-230-retained-99579782-retry-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-retained-99579782-retry-v1",
    state: "/var/lib/jetstreamer/horizon230-retained-99579782-retry-runtime-v1",
    scratch_cap: 112 << 30,
    preflight_schema: "foundation-epoch230-hourly-runtime-preflight-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99579782_RETRY_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99579782_RETRY_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    ..RETAINED_99579782_230
};

pub(super) const ADJACENT_99587581_230_FLAG: &str = "--adjacent230-99587581-split-quote";
pub(super) const ADJACENT_99587581_230_GUARD: &str =
    "/var/lib/jetstreamer/horizon230-99587581-adjacent-guard-build-v2/output/guard";
pub(super) const ADJACENT_99587581_230: Focused = Focused {
    epoch: 230,
    unit: "horizon-qualify-230-adjacent-99587581-split-v1.service",
    guard: "horizon-230-adjacent-99587581-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99587581-split-v1",
    state: "/var/lib/jetstreamer/horizon230-99587581-adjacent-runtime-v1",
    kind: "epoch230-private-adjacent-99587581-split-window",
    first: 99_579_783,
    last: 99_587_581,
    cpus: "56-63",
    scratch_cap: 8 << 30,
    receipt_disk: 128 << 20,
    producer_memory: 192 << 30,
    preflight_schema: "foundation-epoch230-99587581-adjacent-exact-namespace-preflight-v1",
    preflight_sha: "0da5ff45961dc62a165600b52b02776ce48564d8651b757109ea3b1d237e3899",
    profile_sha: "3a0daa518ed9282d0e00498ef86531eada089ea522708641b571eac9d9cbfb26",
};

pub(super) const ADJACENT_99595323_230_FLAG: &str = "--adjacent230-99595323-split-quote";
pub(super) const ADJACENT_99595323_230_GUARD: &str =
    "/var/lib/jetstreamer/horizon230-99595323-adjacent-guard-build-v1/output/guard";
pub(super) const ADJACENT_99595323_230: Focused = Focused {
    epoch: 230,
    unit: "horizon-qualify-230-adjacent-99595323-split-v1.service",
    guard: "horizon-230-adjacent-99595323-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99595323-split-v1",
    state: "/var/lib/jetstreamer/horizon230-99595323-adjacent-runtime-v1",
    kind: "epoch230-private-adjacent-99595323-split-window",
    first: 99_587_582,
    last: 99_595_323,
    cpus: "56-63",
    scratch_cap: 8 << 30,
    receipt_disk: 128 << 20,
    producer_memory: 144 << 30,
    preflight_schema: "foundation-epoch230-99595323-adjacent-exact-namespace-preflight-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99595323_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99595323_PROFILE_SHA256") { Some(sha) => sha, None => "" },
};
pub(super) const ADJACENT_99603083_230_FLAG: &str = "--adjacent230-99603083-split-quote";
pub(super) const ADJACENT_99603083_230_GUARD: &str =
    "/var/lib/jetstreamer/horizon230-99603083-adjacent-guard-build-v1/output/guard";
pub(super) const ADJACENT_99603083_230: Focused = Focused {
    epoch: 230,
    unit: "horizon-qualify-230-adjacent-99603083-split-v1.service",
    guard: "horizon-230-adjacent-99603083-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99603083-split-v1",
    state: "/var/lib/jetstreamer/horizon230-99603083-adjacent-runtime-v1",
    kind: "epoch230-private-adjacent-99603083-split-window",
    first: 99_595_324,
    last: 99_603_083,
    cpus: "56-63",
    scratch_cap: 8 << 30,
    receipt_disk: 128 << 20,
    producer_memory: 144 << 30,
    preflight_schema: "foundation-epoch230-99603083-adjacent-exact-namespace-preflight-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99603083_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99603083_PROFILE_SHA256") { Some(sha) => sha, None => "" },
};
pub(super) const ADJACENT_99610874_230_FLAG: &str = "--adjacent230-99610874-split-quote";
pub(super) const ADJACENT_99610874_230_GUARD: &str =
    "/var/lib/jetstreamer/horizon230-99610874-adjacent-guard-build-v1/output/guard";
pub(super) const ADJACENT_99610874_230: Focused = Focused {
    epoch: 230,
    unit: "horizon-qualify-230-adjacent-99610874-split-v1.service",
    guard: "horizon-230-adjacent-99610874-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-split-v1",
    state: "/var/lib/jetstreamer/horizon230-99610874-adjacent-runtime-v1",
    kind: "epoch230-private-adjacent-99610874-split-window",
    first: 99_603_084,
    last: 99_610_874,
    cpus: "56-63",
    scratch_cap: 8 << 30,
    receipt_disk: 128 << 20,
    producer_memory: 144 << 30,
    preflight_schema: "foundation-epoch230-99610874-adjacent-exact-namespace-preflight-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_PROFILE_SHA256") { Some(sha) => sha, None => "" },
};
pub(super) const TRACE_99610874_230_FLAG: &str = "--adjacent230-99610874-trace-split-quote";
pub(super) const TRACE_99610874_230_GUARD: &str =
    "/var/lib/jetstreamer/horizon230-99610874-trace-guard-build-v1/output/guard";
pub(super) const TRACE_99610874_230: Focused = Focused {
    epoch: 230,
    unit: "horizon-qualify-230-adjacent-99610874-trace-split-v1.service",
    guard: "horizon-230-trace-99610874-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-trace-split-v1",
    state: "/var/lib/jetstreamer/horizon230-99610874-trace-runtime-v1",
    kind: "epoch230-private-adjacent-99610874-trace-split-window",
    first: 99_603_084,
    last: 99_610_874,
    cpus: "56-63",
    scratch_cap: 3 << 30,
    receipt_disk: 128 << 20,
    producer_memory: 144 << 30,
    preflight_schema: "foundation-epoch230-99610874-trace-exact-namespace-preflight-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_TRACE_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_TRACE_PROFILE_SHA256") { Some(sha) => sha, None => "" },
};
pub(super) const REPAIR_99610874_230_FLAG: &str = "--adjacent230-99610874-repair-split-quote";
pub(super) const REPAIR_99610874_230_GUARD: &str =
    "/var/lib/jetstreamer/horizon230-99610874-repair-guard-build-v1/output/guard";
pub(super) const REPAIR_99610874_230: Focused = Focused {
    epoch: 230,
    unit: "horizon-qualify-230-adjacent-99610874-repair-split-v1.service",
    guard: "horizon-230-repair-99610874-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-repair-split-v1",
    state: "/var/lib/jetstreamer/horizon230-99610874-repair-runtime-v1",
    kind: "epoch230-private-adjacent-99610874-repair-split-window",
    first: 99_603_084,
    last: 99_610_874,
    cpus: "56-63",
    scratch_cap: 3 << 30,
    receipt_disk: 128 << 20,
    producer_memory: 144 << 30,
    preflight_schema: "foundation-epoch230-99610874-repair-exact-namespace-preflight-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_REPAIR_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_REPAIR_PROFILE_SHA256") { Some(sha) => sha, None => "" },
};
pub(super) const COLD_CURSOR_RETRY_99610874_230_FLAG: &str = "--adjacent230-99610874-cold-cursor-retry-split-quote";
pub(super) const COLD_CURSOR_RETRY_99610874_230_GUARD: &str =
    "/var/lib/jetstreamer/horizon230-99610874-cold-cursor-retry-guard-build-v2/output/guard";
pub(super) const COLD_CURSOR_RETRY_99610874_230: Focused = Focused {
    epoch: 230,
    unit: "horizon-qualify-230-adjacent-99610874-cold-cursor-retry-split-v2.service",
    guard: "horizon-230-cold-cursor-retry-99610874-protective-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-cold-cursor-retry-split-v2",
    state: "/var/lib/jetstreamer/horizon230-99610874-cold-cursor-retry-runtime-v2",
    kind: "epoch230-private-adjacent-99610874-cold-cursor-retry-split-window",
    first: 99_603_084,
    last: 99_610_874,
    cpus: "56-63",
    scratch_cap: 3 << 30,
    receipt_disk: 128 << 20,
    producer_memory: 144 << 30,
    preflight_schema: "foundation-epoch230-99610874-cold-cursor-retry-exact-namespace-preflight-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_COLD_CURSOR_RETRY_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_COLD_CURSOR_RETRY_PROFILE_SHA256") { Some(sha) => sha, None => "" },
};

pub(super) const SCRATCH_RETRY_99610874_230_FLAG: &str = "--adjacent230-99610874-scratch-retry-split-quote";
pub(super) const SCRATCH_RETRY_99610874_230_GUARD: &str =
    "/var/lib/jetstreamer/horizon230-99610874-scratch-retry-guard-build-v3/output/guard";
pub(super) const SCRATCH_RETRY_99610874_230: Focused = Focused {
    epoch: 230,
    unit: "horizon-qualify-230-adjacent-99610874-scratch-retry-split-v3.service",
    guard: "horizon-230-scratch-retry-99610874-protective-v3",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-scratch-retry-split-v3",
    state: "/var/lib/jetstreamer/horizon230-99610874-scratch-retry-runtime-v3",
    kind: "epoch230-private-adjacent-99610874-scratch-retry-split-window",
    first: 99_603_084,
    last: 99_610_874,
    cpus: "56-63",
    scratch_cap: 3 << 30,
    receipt_disk: 128 << 20,
    producer_memory: 160 << 30,
    preflight_schema: "foundation-epoch230-99610874-scratch-retry-exact-namespace-preflight-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_SCRATCH_RETRY_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_SCRATCH_RETRY_PROFILE_SHA256") { Some(sha) => sha, None => "" },
};

pub(super) const SCRATCH_RETRY_V4_99610874_230_FLAG: &str = "--adjacent230-99610874-scratch-retry-v4-split-quote";
pub(super) const SCRATCH_RETRY_V4_99610874_230_GUARD: &str =
    "/var/lib/jetstreamer/horizon230-99610874-scratch-retry-guard-build-v4/output/guard";
pub(super) const SCRATCH_RETRY_V4_99610874_230: Focused = Focused {
    epoch: 230,
    unit: "horizon-qualify-230-adjacent-99610874-scratch-retry-split-v4.service",
    guard: "horizon-230-scratch-retry-99610874-protective-v4",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-scratch-retry-split-v4",
    state: "/var/lib/jetstreamer/horizon230-99610874-scratch-retry-runtime-v4",
    kind: "epoch230-private-adjacent-99610874-scratch-retry-v4-split-window",
    first: 99_603_084,
    last: 99_610_874,
    cpus: "56-63",
    scratch_cap: 4 << 30,
    receipt_disk: 128 << 20,
    producer_memory: 192 << 30,
    preflight_schema: "foundation-epoch230-99610874-scratch-retry-v4-exact-namespace-preflight-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_SCRATCH_RETRY_V4_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_SCRATCH_RETRY_V4_PROFILE_SHA256") { Some(sha) => sha, None => "" },
};

pub(super) const RETAINED_99618434_230_FLAG: &str = "--adjacent230-99618434-retained-split-quote";
pub(super) const RETAINED_99618434_230_GUARD: &str =
    "/var/lib/jetstreamer/horizon230-99618434-retained-guard-tools-v1/guard";
pub(super) const RETAINED_99618434_230: Focused = Focused {
    epoch: 230,
    unit: "horizon-qualify-230-retained-99618434-split-v1.service",
    guard: "horizon-230-retained-99618434-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-retained-99618434-split-v1",
    state: "/var/lib/jetstreamer/horizon230-99618434-retained-runtime-v1",
    kind: "epoch230-private-retained-99618434-split-window",
    first: 99_603_084,
    last: 99_618_434,
    cpus: "56-63",
    scratch_cap: 8 << 30,
    receipt_disk: 128 << 20,
    producer_memory: 320 << 30,
    preflight_schema: "foundation-epoch230-99618434-retained-exact-namespace-preflight-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99618434_RETAINED_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99618434_RETAINED_PROFILE_SHA256") { Some(sha) => sha, None => "" },
};

pub(super) const RETAINED_99625903_230_FLAG: &str = "--adjacent230-99625903-retained-split-quote";
pub(super) const RETAINED_99625903_230_GUARD: &str =
    "/var/lib/jetstreamer/horizon230-99625903-retained-guard-build-v1/output/guard";
pub(super) const RETAINED_99625903_230: Focused = Focused {
    epoch: 230,
    unit: "horizon-qualify-230-retained-99625903-split-v1.service",
    guard: "horizon-230-retained-99625903-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-retained-99625903-split-v1",
    state: "/var/lib/jetstreamer/horizon230-99625903-retained-runtime-v1",
    kind: "epoch230-private-retained-99625903-split-window",
    first: 99_603_084,
    last: 99_625_903,
    cpus: "56-63",
    scratch_cap: 10 << 30,
    receipt_disk: 128 << 20,
    producer_memory: 448 << 30,
    preflight_schema: "foundation-epoch230-99625903-retained-exact-namespace-preflight-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99625903_RETAINED_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99625903_RETAINED_PROFILE_SHA256") { Some(sha) => sha, None => "" },
};

pub(super) const RETAINED_DISK_264: Focused = Focused {
    epoch: 264, unit: disk264::UNIT, guard: disk264::GUARD, root: disk264::ROOT, state: disk264::STATE,
    kind: disk264::KIND, first: disk264::FIRST, last: disk264::LAST, cpus: disk264::CPUS,
    scratch_cap: disk264::TREE, receipt_disk: disk264::RECEIPTS, producer_memory: disk264::MEMORY,
    preflight_schema: "foundation-epoch264-114079612-disk-preflight-v1",
    preflight_sha: disk264::PREFLIGHT_SHA, profile_sha: disk264::PROFILE_SHA,
};

pub(super) const RETAINED_DISK_264_SUCCESSOR: Focused = Focused {
    epoch: 264, unit: disk264::successor::UNIT, guard: disk264::successor::GUARD, root: disk264::successor::ROOT, state: disk264::successor::STATE,
    kind: "epoch264-private-114086812-disk-window", first: disk264::successor::FIRST, last: disk264::successor::LAST, cpus: disk264::CPUS,
    scratch_cap: disk264::TREE, receipt_disk: disk264::RECEIPTS, producer_memory: disk264::MEMORY,
    preflight_schema: "foundation-epoch264-114086812-disk-preflight-v1",
    preflight_sha: disk264::successor::PREFLIGHT_SHA, profile_sha: disk264::successor::PROFILE_SHA,
};

pub(super) const RETAINED_114149276_RETRY_264: Focused = Focused {
    epoch: 264, unit: retained264_114149276_retry::UNIT, guard: retained264_114149276_retry::GUARD, root: retained264_114149276_retry::ROOT, state: retained264_114149276_retry::STATE,
    kind: retained264_114149276_retry::KIND, first: retained264_114149276_retry::FIRST, last: retained264_114149276_retry::LAST, cpus: retained264_114149276_retry::CPUS,
    scratch_cap: retained264_114149276_retry::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained264_114149276_retry::RAM,
    preflight_schema: retained264_114149276_retry::PREFLIGHT_SCHEMA,
    preflight_sha: retained264_114149276_retry::PREFLIGHT_SHA, profile_sha: retained264_114149276_retry::PROFILE_SHA,
};
pub(super) const RETAINED_114149276_STARTUP3_264: Focused = Focused {
    epoch: 264, unit: retained264_114149276_startup3::UNIT, guard: retained264_114149276_startup3::GUARD, root: retained264_114149276_startup3::ROOT, state: retained264_114149276_startup3::STATE,
    kind: retained264_114149276_startup3::KIND, first: retained264_114149276_startup3::FIRST, last: retained264_114149276_startup3::LAST, cpus: retained264_114149276_startup3::CPUS,
    scratch_cap: retained264_114149276_startup3::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained264_114149276_startup3::RAM,
    preflight_schema: retained264_114149276_startup3::PREFLIGHT_SCHEMA,
    preflight_sha: retained264_114149276_startup3::PREFLIGHT_SHA, profile_sha: retained264_114149276_startup3::PROFILE_SHA,
};
pub(super) const RETAINED_114156709_264: Focused = Focused {
    epoch: 264, unit: retained264_114156709::UNIT, guard: retained264_114156709::GUARD, root: retained264_114156709::ROOT, state: retained264_114156709::STATE,
    kind: retained264_114156709::KIND, first: retained264_114156709::FIRST, last: retained264_114156709::LAST, cpus: retained264_114156709::CPUS,
    scratch_cap: retained264_114156709::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained264_114156709::RAM,
    preflight_schema: retained264_114156709::PREFLIGHT_SCHEMA,
    preflight_sha: retained264_114156709::PREFLIGHT_SHA, profile_sha: retained264_114156709::PROFILE_SHA,
};
pub(super) const RETAINED_114149276_264: Focused = Focused {
    epoch: 264, unit: retained264_114149276::UNIT, guard: retained264_114149276::GUARD, root: retained264_114149276::ROOT, state: retained264_114149276::STATE,
    kind: retained264_114149276::KIND, first: retained264_114149276::FIRST, last: retained264_114149276::LAST, cpus: retained264_114149276::CPUS,
    scratch_cap: retained264_114149276::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained264_114149276::RAM,
    preflight_schema: retained264_114149276::PREFLIGHT_SCHEMA,
    preflight_sha: retained264_114149276::PREFLIGHT_SHA, profile_sha: retained264_114149276::PROFILE_SHA,
};
pub(super) const RETAINED_114141852_264: Focused = Focused {
    epoch: 264, unit: retained264_114141852::UNIT, guard: retained264_114141852::GUARD, root: retained264_114141852::ROOT, state: retained264_114141852::STATE,
    kind: retained264_114141852::KIND, first: retained264_114141852::FIRST, last: retained264_114141852::LAST, cpus: retained264_114141852::CPUS,
    scratch_cap: retained264_114141852::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained264_114141852::RAM,
    preflight_schema: retained264_114141852::PREFLIGHT_SCHEMA,
    preflight_sha: retained264_114141852::PREFLIGHT_SHA, profile_sha: retained264_114141852::PROFILE_SHA,
};
pub(super) const STANDALONE_114135306_264: Focused = Focused {
    epoch: 264, unit: standalone264_114135306::UNIT, guard: standalone264_114135306::GUARD, root: standalone264_114135306::ROOT, state: standalone264_114135306::STATE,
    kind: standalone264_114135306::KIND, first: standalone264_114135306::FIRST, last: standalone264_114135306::LAST, cpus: standalone264_114135306::CPUS,
    scratch_cap: standalone264_114135306::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: standalone264_114135306::RAM,
    preflight_schema: standalone264_114135306::PREFLIGHT_SCHEMA,
    preflight_sha: standalone264_114135306::PREFLIGHT_SHA, profile_sha: standalone264_114135306::PROFILE_SHA,
};

pub(super) const STANDALONE_114128536_264: Focused = Focused {
    epoch: 264, unit: standalone264_114128536::UNIT, guard: standalone264_114128536::GUARD, root: standalone264_114128536::ROOT, state: standalone264_114128536::STATE,
    kind: standalone264_114128536::KIND, first: standalone264_114128536::FIRST, last: standalone264_114128536::LAST, cpus: standalone264_114128536::CPUS,
    scratch_cap: standalone264_114128536::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: standalone264_114128536::RAM,
    preflight_schema: standalone264_114128536::PREFLIGHT_SCHEMA,
    preflight_sha: standalone264_114128536::PREFLIGHT_SHA, profile_sha: standalone264_114128536::PROFILE_SHA,
};

pub(super) const STANDALONE_114121424_264: Focused = Focused {
    epoch: 264, unit: standalone264_114121424::UNIT, guard: standalone264_114121424::GUARD, root: standalone264_114121424::ROOT, state: standalone264_114121424::STATE,
    kind: standalone264_114121424::KIND, first: standalone264_114121424::FIRST, last: standalone264_114121424::LAST, cpus: standalone264_114121424::CPUS,
    scratch_cap: standalone264_114121424::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: standalone264_114121424::RAM,
    preflight_schema: standalone264_114121424::PREFLIGHT_SCHEMA,
    preflight_sha: standalone264_114121424::PREFLIGHT_SHA, profile_sha: standalone264_114121424::PROFILE_SHA,
};

pub(super) const RECOVERED_91642648_212: Focused = Focused {
    epoch: 212, unit: recovered212_91642648::UNIT, guard: recovered212_91642648::GUARD, root: recovered212_91642648::ROOT, state: recovered212_91642648::STATE,
    kind: recovered212_91642648::KIND, first: recovered212_91642648::FIRST, last: recovered212_91642648::LAST, cpus: recovered212_91642648::CPUS,
    scratch_cap: recovered212_91642648::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: recovered212_91642648::RAM,
    preflight_schema: recovered212_91642648::PREFLIGHT_SCHEMA,
    preflight_sha: recovered212_91642648::PREFLIGHT_SHA, profile_sha: recovered212_91642648::PROFILE_SHA,
};
pub(super) const RETAINED_91649763_212: Focused = Focused {
    epoch: 212, unit: retained212_91649763::UNIT, guard: retained212_91649763::GUARD, root: retained212_91649763::ROOT, state: retained212_91649763::STATE,
    kind: retained212_91649763::KIND, first: retained212_91649763::FIRST, last: retained212_91649763::LAST, cpus: retained212_91649763::CPUS,
    scratch_cap: retained212_91649763::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained212_91649763::RAM,
    preflight_schema: retained212_91649763::PREFLIGHT_SCHEMA,
    preflight_sha: retained212_91649763::PREFLIGHT_SHA, profile_sha: retained212_91649763::PROFILE_SHA,
};
pub(super) const RETAINED_91656907_212: Focused = Focused {
    epoch: 212, unit: retained212_91656907::UNIT, guard: retained212_91656907::GUARD, root: retained212_91656907::ROOT, state: retained212_91656907::STATE,
    kind: retained212_91656907::KIND, first: retained212_91656907::FIRST, last: retained212_91656907::LAST, cpus: retained212_91656907::CPUS,
    scratch_cap: retained212_91656907::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained212_91656907::RAM,
    preflight_schema: retained212_91656907::PREFLIGHT_SCHEMA,
    preflight_sha: retained212_91656907::PREFLIGHT_SHA, profile_sha: retained212_91656907::PROFILE_SHA,
};
pub(super) const RETAINED_91664048_212: Focused = Focused {
    epoch: 212, unit: retained212_91664048::UNIT, guard: retained212_91664048::GUARD, root: retained212_91664048::ROOT, state: retained212_91664048::STATE,
    kind: retained212_91664048::KIND, first: retained212_91664048::FIRST, last: retained212_91664048::LAST, cpus: retained212_91664048::CPUS,
    scratch_cap: retained212_91664048::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained212_91664048::RAM,
    preflight_schema: retained212_91664048::PREFLIGHT_SCHEMA,
    preflight_sha: retained212_91664048::PREFLIGHT_SHA, profile_sha: retained212_91664048::PROFILE_SHA,
};
pub(super) const RETAINED_91685157_212: Focused = Focused {
    epoch: 212, unit: retained212_91685157::UNIT, guard: retained212_91685157::GUARD, root: retained212_91685157::ROOT, state: retained212_91685157::STATE,
    kind: retained212_91685157::KIND, first: retained212_91685157::FIRST, last: retained212_91685157::LAST, cpus: retained212_91685157::CPUS,
    scratch_cap: retained212_91685157::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained212_91685157::RAM,
    preflight_schema: retained212_91685157::PREFLIGHT_SCHEMA,
    preflight_sha: retained212_91685157::PREFLIGHT_SHA, profile_sha: retained212_91685157::PROFILE_SHA,
};
pub(super) const RETAINED_91692166_212: Focused = Focused {
    epoch: 212, unit: retained212_91692166::UNIT, guard: retained212_91692166::GUARD, root: retained212_91692166::ROOT, state: retained212_91692166::STATE,
    kind: retained212_91692166::KIND, first: retained212_91692166::FIRST, last: retained212_91692166::LAST, cpus: retained212_91692166::CPUS,
    scratch_cap: retained212_91692166::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained212_91692166::RAM,
    preflight_schema: retained212_91692166::PREFLIGHT_SCHEMA,
    preflight_sha: retained212_91692166::PREFLIGHT_SHA, profile_sha: retained212_91692166::PROFILE_SHA,
};
pub(super) const RETAINED_91692166_212_V2: Focused = Focused {
    epoch: 212, unit: retained212_91692166_v2::UNIT, guard: retained212_91692166_v2::GUARD, root: retained212_91692166_v2::ROOT, state: retained212_91692166_v2::STATE,
    kind: retained212_91692166_v2::KIND, first: retained212_91692166_v2::FIRST, last: retained212_91692166_v2::LAST, cpus: retained212_91692166_v2::CPUS,
    scratch_cap: retained212_91692166_v2::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained212_91692166_v2::RAM,
    preflight_schema: retained212_91692166_v2::PREFLIGHT_SCHEMA,
    preflight_sha: retained212_91692166_v2::PREFLIGHT_SHA, profile_sha: retained212_91692166_v2::PROFILE_SHA,
};
pub(super) const RETAINED_91677935_212: Focused = Focused {
    epoch: 212, unit: retained212_91677935::UNIT, guard: retained212_91677935::GUARD, root: retained212_91677935::ROOT, state: retained212_91677935::STATE,
    kind: retained212_91677935::KIND, first: retained212_91677935::FIRST, last: retained212_91677935::LAST, cpus: retained212_91677935::CPUS,
    scratch_cap: retained212_91677935::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained212_91677935::RAM,
    preflight_schema: retained212_91677935::PREFLIGHT_SCHEMA,
    preflight_sha: retained212_91677935::PREFLIGHT_SHA, profile_sha: retained212_91677935::PROFILE_SHA,
};
pub(super) const RETAINED_91671049_212: Focused = Focused {
    epoch: 212, unit: retained212_91671049::UNIT, guard: retained212_91671049::GUARD, root: retained212_91671049::ROOT, state: retained212_91671049::STATE,
    kind: retained212_91671049::KIND, first: retained212_91671049::FIRST, last: retained212_91671049::LAST, cpus: retained212_91671049::CPUS,
    scratch_cap: retained212_91671049::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained212_91671049::RAM,
    preflight_schema: retained212_91671049::PREFLIGHT_SCHEMA,
    preflight_sha: retained212_91671049::PREFLIGHT_SHA, profile_sha: retained212_91671049::PROFILE_SHA,
};

pub(super) const RETAINED_99689371_230: Focused = Focused {
    epoch: 230, unit: retained230_99689371::UNIT, guard: retained230_99689371::GUARD, root: retained230_99689371::ROOT, state: retained230_99689371::STATE,
    kind: retained230_99689371::KIND, first: retained230_99689371::FIRST, last: retained230_99689371::LAST, cpus: retained230_99689371::CPUS,
    scratch_cap: retained230_99689371::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained230_99689371::RAM,
    preflight_schema: retained230_99689371::PREFLIGHT_SCHEMA,
    preflight_sha: retained230_99689371::PREFLIGHT_SHA, profile_sha: retained230_99689371::PROFILE_SHA,
};
pub(super) const RETAINED_99689371_RETRY_230: Focused = Focused {
    epoch: 230, unit: retained230_99689371_retry::UNIT, guard: retained230_99689371_retry::GUARD, root: retained230_99689371_retry::ROOT, state: retained230_99689371_retry::STATE,
    kind: retained230_99689371_retry::KIND, first: retained230_99689371_retry::FIRST, last: retained230_99689371_retry::LAST, cpus: retained230_99689371_retry::CPUS,
    scratch_cap: retained230_99689371_retry::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained230_99689371_retry::RAM,
    preflight_schema: retained230_99689371_retry::PREFLIGHT_SCHEMA,
    preflight_sha: retained230_99689371_retry::PREFLIGHT_SHA, profile_sha: retained230_99689371_retry::PROFILE_SHA,
};
pub(super) const RETAINED_99698428_230: Focused = Focused {
    epoch: 230, unit: retained230_99698428::UNIT, guard: retained230_99698428::GUARD, root: retained230_99698428::ROOT, state: retained230_99698428::STATE,
    kind: retained230_99698428::KIND, first: retained230_99698428::FIRST, last: retained230_99698428::LAST, cpus: retained230_99698428::CPUS,
    scratch_cap: retained230_99698428::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained230_99698428::RAM,
    preflight_schema: retained230_99698428::PREFLIGHT_SCHEMA,
    preflight_sha: retained230_99698428::PREFLIGHT_SHA, profile_sha: retained230_99698428::PROFILE_SHA,
};
pub(super) const RETAINED_99681184_230: Focused = Focused {
    epoch: 230, unit: retained230_99681184::UNIT, guard: retained230_99681184::GUARD, root: retained230_99681184::ROOT, state: retained230_99681184::STATE,
    kind: retained230_99681184::KIND, first: retained230_99681184::FIRST, last: retained230_99681184::LAST, cpus: retained230_99681184::CPUS,
    scratch_cap: retained230_99681184::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained230_99681184::RAM,
    preflight_schema: retained230_99681184::PREFLIGHT_SCHEMA,
    preflight_sha: retained230_99681184::PREFLIGHT_SHA, profile_sha: retained230_99681184::PROFILE_SHA,
};
pub(super) const STOCK_99673304_230: Focused = Focused {
    epoch: 230, unit: stock230_99673304::UNIT, guard: stock230_99673304::GUARD, root: stock230_99673304::ROOT, state: stock230_99673304::STATE,
    kind: stock230_99673304::KIND, first: stock230_99673304::FIRST, last: stock230_99673304::LAST, cpus: stock230_99673304::CPUS,
    scratch_cap: stock230_99673304::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: stock230_99673304::RAM,
    preflight_schema: stock230_99673304::PREFLIGHT_SCHEMA,
    preflight_sha: stock230_99673304::PREFLIGHT_SHA, profile_sha: stock230_99673304::PROFILE_SHA,
};

pub(super) const STOCK_99665644_230: Focused = Focused {
    epoch: 230, unit: stock230_99665644::UNIT, guard: stock230_99665644::GUARD, root: stock230_99665644::ROOT, state: stock230_99665644::STATE,
    kind: stock230_99665644::KIND, first: stock230_99665644::FIRST, last: stock230_99665644::LAST, cpus: stock230_99665644::CPUS,
    scratch_cap: stock230_99665644::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: stock230_99665644::RAM,
    preflight_schema: stock230_99665644::PREFLIGHT_SCHEMA,
    preflight_sha: stock230_99665644::PREFLIGHT_SHA, profile_sha: stock230_99665644::PROFILE_SHA,
};

pub(super) const STOCK_99657573_230: Focused = Focused {
    epoch: 230, unit: stock230_99657573::UNIT, guard: stock230_99657573::GUARD, root: stock230_99657573::ROOT, state: stock230_99657573::STATE,
    kind: stock230_99657573::KIND, first: stock230_99657573::FIRST, last: stock230_99657573::LAST, cpus: stock230_99657573::CPUS,
    scratch_cap: stock230_99657573::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: stock230_99657573::RAM,
    preflight_schema: stock230_99657573::PREFLIGHT_SCHEMA,
    preflight_sha: stock230_99657573::PREFLIGHT_SHA, profile_sha: stock230_99657573::PROFILE_SHA,
};

pub(super) const STOCK_99649822_230: Focused = Focused {
    epoch: 230, unit: stock230_99649822::UNIT, guard: stock230_99649822::GUARD, root: stock230_99649822::ROOT, state: stock230_99649822::STATE,
    kind: stock230_99649822::KIND, first: stock230_99649822::FIRST, last: stock230_99649822::LAST, cpus: stock230_99649822::CPUS,
    scratch_cap: stock230_99649822::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: stock230_99649822::RAM,
    preflight_schema: stock230_99649822::PREFLIGHT_SCHEMA,
    preflight_sha: stock230_99649822::PREFLIGHT_SHA, profile_sha: stock230_99649822::PROFILE_SHA,
};

pub(super) const CORRECTED_DISK_230: Focused = Focused {
    epoch: 230, unit: disk230_corrected::UNIT, guard: disk230_corrected::GUARD, root: disk230_corrected::ROOT, state: disk230_corrected::STATE,
    kind: disk230_corrected::KIND, first: disk230_corrected::FIRST, last: disk230_corrected::LAST, cpus: disk230_corrected::CPUS,
    scratch_cap: disk230_corrected::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: disk230_corrected::RAM,
    preflight_schema: disk230_corrected::PREFLIGHT_SCHEMA,
    preflight_sha: disk230_corrected::PREFLIGHT_SHA, profile_sha: disk230_corrected::PROFILE_SHA,
};

pub(super) const STANDALONE_DISK_229: Focused = Focused {
    epoch: 229, unit: disk229_standalone::UNIT, guard: disk229_standalone::GUARD, root: disk229_standalone::ROOT, state: disk229_standalone::STATE,
    kind: disk229_standalone::KIND, first: disk229_standalone::FIRST, last: disk229_standalone::LAST, cpus: disk229_standalone::CPUS,
    scratch_cap: disk229_standalone::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: disk229_standalone::RAM,
    preflight_schema: disk229_standalone::PREFLIGHT_SCHEMA,
    preflight_sha: disk229_standalone::PREFLIGHT_SHA, profile_sha: disk229_standalone::PROFILE_SHA,
};
pub(super) const CAUSAL_DISK_229: Focused = Focused {
    epoch: 229, unit: causal229_98986209::UNIT, guard: causal229_98986209::GUARD, root: causal229_98986209::ROOT, state: causal229_98986209::STATE,
    kind: causal229_98986209::KIND, first: causal229_98986209::FIRST, last: causal229_98986209::LAST, cpus: causal229_98986209::CPUS,
    scratch_cap: causal229_98986209::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: causal229_98986209::RAM,
    preflight_schema: causal229_98986209::PREFLIGHT_SCHEMA,
    preflight_sha: causal229_98986209::PREFLIGHT_SHA, profile_sha: causal229_98986209::PROFILE_SHA,
};

pub(super) const LATER_CAUSAL_DISK_229: Focused = Focused {
    epoch: 229, unit: later229_98986209::UNIT, guard: later229_98986209::GUARD, root: later229_98986209::ROOT, state: later229_98986209::STATE,
    kind: later229_98986209::KIND, first: later229_98986209::FIRST, last: later229_98986209::LAST, cpus: later229_98986209::CPUS,
    scratch_cap: later229_98986209::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: later229_98986209::RAM,
    preflight_schema: later229_98986209::PREFLIGHT_SCHEMA,
    preflight_sha: later229_98986209::PREFLIGHT_SHA, profile_sha: later229_98986209::PROFILE_SHA,
};
pub(super) const THIRD_CAUSAL_DISK_229: Focused = Focused {
    epoch: 229, unit: third229_98986209::UNIT, guard: third229_98986209::GUARD, root: third229_98986209::ROOT, state: third229_98986209::STATE,
    kind: third229_98986209::KIND, first: third229_98986209::FIRST, last: third229_98986209::LAST, cpus: third229_98986209::CPUS,
    scratch_cap: third229_98986209::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: third229_98986209::RAM,
    preflight_schema: third229_98986209::PREFLIGHT_SCHEMA,
    preflight_sha: third229_98986209::PREFLIGHT_SHA, profile_sha: third229_98986209::PROFILE_SHA,
};
pub(super) const FOURTH_CAUSAL_DISK_229: Focused = Focused {
    epoch: 229, unit: fourth229_98986209::UNIT, guard: fourth229_98986209::GUARD, root: fourth229_98986209::ROOT, state: fourth229_98986209::STATE,
    kind: fourth229_98986209::KIND, first: fourth229_98986209::FIRST, last: fourth229_98986209::LAST, cpus: fourth229_98986209::CPUS,
    scratch_cap: fourth229_98986209::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: fourth229_98986209::RAM,
    preflight_schema: fourth229_98986209::PREFLIGHT_SCHEMA,
    preflight_sha: fourth229_98986209::PREFLIGHT_SHA, profile_sha: fourth229_98986209::PROFILE_SHA,
};
pub(super) const RETAINED_DISK_229: Focused = Focused {
    epoch: 229, unit: retained229_98994104::UNIT, guard: retained229_98994104::GUARD, root: retained229_98994104::ROOT, state: retained229_98994104::STATE,
    kind: retained229_98994104::KIND, first: retained229_98994104::FIRST, last: retained229_98994104::LAST, cpus: retained229_98994104::CPUS,
    scratch_cap: retained229_98994104::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained229_98994104::RAM,
    preflight_schema: retained229_98994104::PREFLIGHT_SCHEMA,
    preflight_sha: retained229_98994104::PREFLIGHT_SHA, profile_sha: retained229_98994104::PROFILE_SHA,
};
pub(super) const FIFTH_DISK_229: Focused = Focused {
    epoch: 229, unit: fifth229_98994104::UNIT, guard: fifth229_98994104::GUARD, root: fifth229_98994104::ROOT, state: fifth229_98994104::STATE,
    kind: fifth229_98994104::KIND, first: fifth229_98994104::FIRST, last: fifth229_98994104::LAST, cpus: fifth229_98994104::CPUS,
    scratch_cap: fifth229_98994104::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: fifth229_98994104::RAM,
    preflight_schema: fifth229_98994104::PREFLIGHT_SCHEMA,
    preflight_sha: fifth229_98994104::PREFLIGHT_SHA, profile_sha: fifth229_98994104::PROFILE_SHA,
};
pub(super) const SIXTH_DISK_229: Focused = Focused {
    epoch: 229, unit: sixth229_98994104::UNIT, guard: sixth229_98994104::GUARD, root: sixth229_98994104::ROOT, state: sixth229_98994104::STATE,
    kind: sixth229_98994104::KIND, first: sixth229_98994104::FIRST, last: sixth229_98994104::LAST, cpus: sixth229_98994104::CPUS,
    scratch_cap: sixth229_98994104::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: sixth229_98994104::RAM,
    preflight_schema: sixth229_98994104::PREFLIGHT_SCHEMA,
    preflight_sha: sixth229_98994104::PREFLIGHT_SHA, profile_sha: sixth229_98994104::PROFILE_SHA,
};
pub(super) const RETAINED_99001853_DISK_229: Focused = Focused {
    epoch: 229, unit: retained229_99001853::UNIT, guard: retained229_99001853::GUARD, root: retained229_99001853::ROOT, state: retained229_99001853::STATE,
    kind: retained229_99001853::KIND, first: retained229_99001853::FIRST, last: retained229_99001853::LAST, cpus: retained229_99001853::CPUS,
    scratch_cap: retained229_99001853::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained229_99001853::RAM,
    preflight_schema: retained229_99001853::PREFLIGHT_SCHEMA,
    preflight_sha: retained229_99001853::PREFLIGHT_SHA, profile_sha: retained229_99001853::PROFILE_SHA,
};
pub(super) const POSTINCIDENT_99001853_DISK_229: Focused = Focused {
    epoch: 229, unit: retained229_99001853_v5::UNIT, guard: retained229_99001853_v5::GUARD, root: retained229_99001853_v5::ROOT, state: retained229_99001853_v5::STATE,
    kind: retained229_99001853_v5::KIND, first: retained229_99001853_v5::FIRST, last: retained229_99001853_v5::LAST, cpus: retained229_99001853_v5::CPUS,
    scratch_cap: retained229_99001853_v5::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: retained229_99001853_v5::RAM,
    preflight_schema: retained229_99001853_v5::PREFLIGHT_SCHEMA,
    preflight_sha: retained229_99001853_v5::PREFLIGHT_SHA, profile_sha: retained229_99001853_v5::PROFILE_SHA,
};

pub(super) const TRACE_DISK_229: Focused = Focused {
    epoch: 229, unit: disk229_trace::UNIT, guard: disk229_trace::GUARD, root: disk229_trace::ROOT, state: disk229_trace::STATE,
    kind: disk229_trace::KIND, first: disk229_trace::FIRST, last: disk229_trace::LAST, cpus: disk229_trace::CPUS,
    scratch_cap: disk229_trace::TREE, receipt_disk: disk230::RECEIPTS, producer_memory: disk229_trace::RAM,
    preflight_schema: disk229_trace::PREFLIGHT_SCHEMA,
    preflight_sha: disk229_trace::PREFLIGHT_SHA, profile_sha: disk229_trace::PROFILE_SHA,
};

pub(super) const STANDALONE_DISK_264: Focused = Focused {
    epoch: 264, unit: disk264_standalone::UNIT, guard: disk264_standalone::GUARD, root: disk264_standalone::ROOT, state: disk264_standalone::STATE,
    kind: disk264_standalone::KIND, first: disk264_standalone::FIRST, last: disk264_standalone::LAST, cpus: disk264_standalone::CPUS,
    scratch_cap: disk264_standalone::TREE, receipt_disk: disk264_standalone::RECEIPTS, producer_memory: disk264_standalone::RAM,
    preflight_schema: disk264_standalone::PREFLIGHT_SCHEMA,
    preflight_sha: disk264_standalone::PREFLIGHT_SHA, profile_sha: disk264_standalone::PROFILE_SHA,
};

pub(super) const RETRY_DISK_264: Focused = Focused {
    unit: disk264_standalone::RETRY_UNIT,
    guard: disk264_standalone::RETRY_GUARD,
    root: disk264_standalone::RETRY_ROOT,
    state: disk264_standalone::RETRY_STATE,
    scratch_cap: disk264_standalone::RETRY_TREE,
    preflight_sha: "6bee70f4d6cacd58c6cf5c5ff5e7f03e98d89317c808f2054efb6543324fc034",
    profile_sha: "56c84f3e6ce7f0a043c5418cb5358de2224dfa063cfd29658d8ae6e4d4f42cc8",
    ..STANDALONE_DISK_264
};

pub(super) const STANDALONE_DISK_266: Focused = Focused {
    epoch: 266, unit: disk266::UNIT, guard: disk266::GUARD, root: disk266::ROOT, state: disk266::STATE,
    kind: disk266::KIND, first: disk266::FIRST, last: disk266::LAST, cpus: disk266::CPUS,
    scratch_cap: disk266::TREE, receipt_disk: disk266::RECEIPTS, producer_memory: disk266::RAM,
    preflight_schema: "foundation-epoch266-115121901-standalone-disk-preflight-v1",
    preflight_sha: disk266::PREFLIGHT_SHA, profile_sha: disk266::PROFILE_SHA,
};

pub(super) const RECORDER_DISK_266: Focused = Focused {
    epoch: 266, unit: disk266::recorder::UNIT, guard: disk266::recorder::GUARD, root: disk266::recorder::ROOT, state: disk266::recorder::STATE,
    kind: disk266::recorder::KIND, first: disk266::FIRST, last: disk266::LAST, cpus: disk266::recorder::CPUS,
    scratch_cap: disk266::recorder::TREE, receipt_disk: disk266::RECEIPTS, producer_memory: disk266::RAM,
    preflight_schema: "foundation-epoch266-115121901-recorder-disk-preflight-v1",
    preflight_sha: disk266::recorder::PREFLIGHT_SHA, profile_sha: disk266::recorder::PROFILE_SHA,
};

pub(super) const ADJACENT_RECORDER_266: Focused = Focused {
    epoch: 266, unit: recorder266_115127248::UNIT, guard: recorder266_115127248::GUARD, root: recorder266_115127248::ROOT, state: recorder266_115127248::STATE,
    kind: recorder266_115127248::KIND, first: recorder266_115127248::FIRST, last: recorder266_115127248::LAST, cpus: recorder266_115127248::CPUS,
    scratch_cap: recorder266_115127248::TREE, receipt_disk: disk266::RECEIPTS, producer_memory: disk266::RAM,
    preflight_schema: "foundation-epoch266-115127248-recorder-disk-preflight-v1",
    preflight_sha: recorder266_115127248::PREFLIGHT_SHA, profile_sha: recorder266_115127248::PROFILE_SHA,
};

pub(super) const NEXT_RECORDER_266: Focused = Focused {
    epoch: 266, unit: recorder266_115133733::UNIT, guard: recorder266_115133733::GUARD, root: recorder266_115133733::ROOT, state: recorder266_115133733::STATE,
    kind: recorder266_115133733::KIND, first: recorder266_115133733::FIRST, last: recorder266_115133733::LAST, cpus: recorder266_115133733::CPUS,
    scratch_cap: recorder266_115133733::TREE, receipt_disk: disk266::RECEIPTS, producer_memory: disk266::RAM,
    preflight_schema: "foundation-epoch266-115133733-recorder-disk-preflight-v1",
    preflight_sha: recorder266_115133733::PREFLIGHT_SHA, profile_sha: recorder266_115133733::PROFILE_SHA,
};

pub(super) const RETAINED_115155416_266: Focused = Focused {
    epoch: 266, unit: retained266_115155416::UNIT, guard: retained266_115155416::GUARD, root: retained266_115155416::ROOT, state: retained266_115155416::STATE,
    kind: retained266_115155416::KIND, first: retained266_115155416::FIRST, last: retained266_115155416::LAST, cpus: retained266_115155416::CPUS,
    scratch_cap: retained266_115155416::TREE, receipt_disk: disk266::RECEIPTS, producer_memory: disk266::RAM,
    preflight_schema: "foundation-epoch266-115155416-retained-disk-preflight-v1",
    preflight_sha: retained266_115155416::PREFLIGHT_SHA, profile_sha: retained266_115155416::PROFILE_SHA,
};
pub(super) const RETAINED_115161723_266: Focused = Focused {
    epoch: 266, unit: retained266_115161723::UNIT, guard: retained266_115161723::GUARD, root: retained266_115161723::ROOT, state: retained266_115161723::STATE,
    kind: retained266_115161723::KIND, first: retained266_115161723::FIRST, last: retained266_115161723::LAST, cpus: retained266_115161723::CPUS,
    scratch_cap: retained266_115161723::TREE, receipt_disk: disk266::RECEIPTS, producer_memory: retained266_115161723::RAM,
    preflight_schema: "foundation-epoch266-115161723-retained-disk-preflight-v1",
    preflight_sha: retained266_115161723::PREFLIGHT_SHA, profile_sha: retained266_115161723::PROFILE_SHA,
};
pub(super) const RETAINED_115167580_266: Focused = Focused {
    epoch: 266, unit: retained266_115167580::UNIT, guard: retained266_115167580::GUARD, root: retained266_115167580::ROOT, state: retained266_115167580::STATE,
    kind: retained266_115167580::KIND, first: retained266_115167580::FIRST, last: retained266_115167580::LAST, cpus: retained266_115167580::CPUS,
    scratch_cap: retained266_115167580::TREE, receipt_disk: disk266::RECEIPTS, producer_memory: retained266_115167580::RAM,
    preflight_schema: "foundation-epoch266-115167580-retained-disk-preflight-v1",
    preflight_sha: retained266_115167580::PREFLIGHT_SHA, profile_sha: retained266_115167580::PROFILE_SHA,
};
pub(super) const RETAINED_115174703_266: Focused = Focused {
    epoch: 266, unit: retained266_115174703::UNIT, guard: retained266_115174703::GUARD, root: retained266_115174703::ROOT, state: retained266_115174703::STATE,
    kind: retained266_115174703::KIND, first: retained266_115174703::FIRST, last: retained266_115174703::LAST, cpus: retained266_115174703::CPUS,
    scratch_cap: retained266_115174703::TREE, receipt_disk: disk266::RECEIPTS, producer_memory: retained266_115174703::RAM,
    preflight_schema: "foundation-epoch266-115174703-retained-disk-preflight-v1",
    preflight_sha: retained266_115174703::PREFLIGHT_SHA, profile_sha: retained266_115174703::PROFILE_SHA,
};
pub(super) const RETAINED_115150480_266: Focused = Focused {
    epoch: 266, unit: retained266_115150480::UNIT, guard: retained266_115150480::GUARD, root: retained266_115150480::ROOT, state: retained266_115150480::STATE,
    kind: retained266_115150480::KIND, first: retained266_115150480::FIRST, last: retained266_115150480::LAST, cpus: retained266_115150480::CPUS,
    scratch_cap: retained266_115150480::TREE, receipt_disk: disk266::RECEIPTS, producer_memory: disk266::RAM,
    preflight_schema: "foundation-epoch266-115150480-retained-disk-preflight-v1",
    preflight_sha: retained266_115150480::PREFLIGHT_SHA, profile_sha: retained266_115150480::PROFILE_SHA,
};
pub(super) const RETAINED_115143762_266: Focused = Focused {
    epoch: 266, unit: retained266_115143762::UNIT, guard: retained266_115143762::GUARD, root: retained266_115143762::ROOT, state: retained266_115143762::STATE,
    kind: retained266_115143762::KIND, first: retained266_115143762::FIRST, last: retained266_115143762::LAST, cpus: retained266_115143762::CPUS,
    scratch_cap: retained266_115143762::TREE, receipt_disk: disk266::RECEIPTS, producer_memory: disk266::RAM,
    preflight_schema: "foundation-epoch266-115143762-retained-disk-preflight-v1",
    preflight_sha: retained266_115143762::PREFLIGHT_SHA, profile_sha: retained266_115143762::PROFILE_SHA,
};
pub(super) const FOLLOWING_RECORDER_266: Focused = Focused {
    epoch: 266, unit: recorder266_115139016::UNIT, guard: recorder266_115139016::GUARD, root: recorder266_115139016::ROOT, state: recorder266_115139016::STATE,
    kind: recorder266_115139016::KIND, first: recorder266_115139016::FIRST, last: recorder266_115139016::LAST, cpus: recorder266_115139016::CPUS,
    scratch_cap: recorder266_115139016::TREE, receipt_disk: disk266::RECEIPTS, producer_memory: disk266::RAM,
    preflight_schema: "foundation-epoch266-115139016-recorder-disk-preflight-v1",
    preflight_sha: recorder266_115139016::PREFLIGHT_SHA, profile_sha: recorder266_115139016::PROFILE_SHA,
};

pub(super) const STOCK_DISK_230: Focused = Focused {
    epoch: 230,
    unit: disk230::stock::UNIT,
    guard: disk230::stock::GUARD,
    root: disk230::stock::ROOT,
    state: disk230::stock::STATE,
    kind: disk230::stock::KIND,
    first: disk230::stock::FIRST,
    last: disk230::stock::LAST,
    cpus: disk230::stock::CPUS,
    scratch_cap: disk230::TREE,
    receipt_disk: disk230::RECEIPTS,
    producer_memory: disk230::stock::RAM,
    preflight_schema: "foundation-epoch230-99641735-stock-disk-preflight-v1",
    preflight_sha: disk230::stock::PREFLIGHT_SHA,
    profile_sha: disk230::stock::PROFILE_SHA,
};

pub(super) const RETAINED_DISK_230: Focused = Focused {
    epoch: 230,
    unit: disk230::UNIT,
    guard: disk230::GUARD,
    root: disk230::ROOT,
    state: disk230::STATE,
    kind: disk230::KIND,
    first: disk230::FIRST,
    last: disk230::LAST,
    cpus: disk230::PRODUCER_CPUS,
    scratch_cap: disk230::TREE,
    receipt_disk: disk230::RECEIPTS,
    producer_memory: disk230::PRODUCER_MEMORY,
    preflight_schema: "foundation-epoch230-99633916-disk-namespace-fixture-v1",
    preflight_sha: disk230::PREFLIGHT_SHA,
    profile_sha: disk230::PROFILE_SHA,
};

pub(super) fn following_99532078_230_source() -> Result<Bound> {
    let source = Bound::new(
        "/var/lib/jetstreamer/horizon230-99540161-static-preparation-v1/source-finalized.json",
        "9e2aa3130d7b54f334fd39ff27f58b5d82024cacbfbca73df5458fcd2399bfb2",
    );
    source.sealed()?;
    Ok(source)
}

pub(super) fn following_99540161_230_source() -> Result<Bound> {
    let source = Bound::new(
        "/var/lib/jetstreamer/horizon230-99547701-static-preparation-v1/source-finalized.json",
        "031efe20715c2d9b2022746b5b3e7cfe3ac6404f57a6a7d3a52c7677eb985f78",
    );
    source.sealed()?;
    Ok(source)
}

pub(super) fn following_99547701_230_source() -> Result<Bound> {
    let source = Bound::new(
        "/var/lib/jetstreamer/horizon230-99556007-static-preparation-v1/source-finalized.json",
        "249ed5e2aff344da47dda7b4a6d0fc0686eb96c6cef9769f8a092bae8c6b8b85",
    );
    source.sealed()?;
    Ok(source)
}

pub(super) fn following_99556007_230_source() -> Result<Bound> {
    let source = Bound::new(
        "/var/lib/jetstreamer/horizon230-99563895-static-preparation-v1/source-finalized.json",
        "b32b739b5a626f75d350e69d8ca467234b3f7d3b42401bc41a5e30e2bdd9a04e",
    );
    source.sealed()?;
    Ok(source)
}

pub(super) const V1627_230: Focused = Focused {
    epoch: 230,
    unit: "horizon-qualify-230-v1627-window-v1.service",
    guard: "horizon-230-v1627-window-protective-v1",
    cpus: "48-55",
    scratch_cap: 90 << 30,
    receipt_disk: 256 << 20,
    producer_memory: 225_000_000_000,
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-v1627-window-v1",
    first: 99_461_592,
    last: 99_468_089,
    kind: "epoch230-private-v1627-window",
    preflight_schema: "foundation-epoch230-v1627-window-preflight-v1",
    state: "/var/lib/jetstreamer/horizon230-v1627-replay-runtime-v1",
    preflight_sha: "8301ba667e1f440365cc40dcdbe4b5f69fa6d224e2e754734738908345b35cca",
    profile_sha: "1e300ad51ba5f75a91af2f68c80241dd90a5c6d279b630de8f92f882655b43d5",
};

pub(super) const ADJACENT_230: Focused = Focused {
    epoch: 230,
    unit: "horizon-qualify-230-adjacent-99445304-v1.service",
    guard: "horizon-230-adjacent-99445304-protective-v1",
    cpus: "48-55",
    scratch_cap: 96 << 30,
    receipt_disk: 256 << 20,
    producer_memory: 225_000_000_000,
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99445304-v1",
    first: 99_445_305,
    last: 99_461_591,
    kind: "epoch230-private-adjacent-99445304-window",
    preflight_schema: "foundation-epoch230-adjacent-replay-preflight-v1",
    state: "/var/lib/jetstreamer/horizon230-adjacent-99445304-runtime-v1",
    preflight_sha: "e2482b9f1a94143620adae00bc4aef749b7004fa32fd2e7671643d62f7d9470a",
    profile_sha: "d01cf1c1a583c41e885ea74f57aea21a5e5178554e94bca16d01674a5bff1d1b",
};

pub(super) const NEXT_V1627_230: Focused = Focused {
    unit: "horizon-qualify-230-next-v1627-99468089-v1.service",
    guard: "horizon-230-next-v1627-99468089-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-next-v1627-99468089-v1",
    first: 99_468_090,
    last: 99_476_782,
    kind: "epoch230-private-next-v1627-window",
    preflight_schema: "foundation-epoch230-next-v1627-runtime-preflight-v1",
    state: "/var/lib/jetstreamer/horizon230-next-v1627-window-runtime-v1",
    preflight_sha: "c54b1b9fc120a920e23d220b3d223565b7e0a5cd92f6206103c426b545431c48",
    profile_sha: "f289cdf8e6c6d85f387a2deac22c2c7ef19fcb1b4b98bc75230162a2cbf71447",
    ..ADJACENT_230
};

pub(super) const RETRY_NEXT_V1627_230: Focused = Focused {
    unit: "horizon-qualify-230-next-v1627-99468089-v2.service",
    guard: "horizon-230-next-v1627-99468089-protective-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-next-v1627-99468089-v2",
    kind: "epoch230-private-next-v1627-worker-retry",
    preflight_schema: "foundation-epoch230-next-v1627-retry-runtime-preflight-v2",
    state: "/var/lib/jetstreamer/horizon230-next-v1627-retry-runtime-v2",
    preflight_sha: "c091acc448841a3051c5954347f478d749d1c9766ce0f8dfca88bea39cbe1cd9",
    profile_sha: "eaaff300d82fe6576331b49876b910e5f296efb61e19a5239505554ac209c95e",
    ..NEXT_V1627_230
};

fn next_v1627_failed_start() -> Bound {
    Bound::new(
        Path::new(NEXT_V1627_230.state).join("terminal.json"),
        "a97fc5e092e642ac61b3fca84e983d8b70c49a635392b60e3549e99c34f98852",
    )
}

pub(super) fn next_v1627_failed_start_drained(n: &mut Native) -> Result<Bound> {
    let reference = next_v1627_failed_start();
    let failed = reference.sealed()?;
    let invocation = "f6cc2515791d43f9991ef0247dbc3e9d";
    let launch = binding(&failed["launch"])?;
    let capture = binding(&failed["pid1_exit"])?.sealed()?;
    ensure!(
        failed["schema"] == "foundation-epoch230-next-v1627-failed-start-terminal-v1"
            && failed["state"] == "worker-startup-rejected"
            && failed["invocation_id"] == invocation
            && failed["unit"] == NEXT_V1627_230.unit
            && failed["guard_drained"] == true
            && failed["useful_replay_started"] == false
            && failed["archive_created"] == false
            && failed["publication_authorized"] == false
            && launch.sha256 == "49cfa9635cc01f94fe97bf5df23dc9794a1c2e8990f5495f648b9e3d1ef49c0c"
            && capture["launch"] == json!(launch)
            && capture["producer_invocation"] == invocation
            && capture["properties"]["ExecMainStatus"] == "1",
        "the exact rejected epoch 230 invocation has no verified closure"
    );
    let timer = n.show_fields(&format!("{}.timer", NEXT_V1627_230.guard), "ActiveState,Job")?;
    ensure!(timer["ActiveState"] == "inactive" && timer["Job"] == "", "prior epoch 230 guard timer remains armed");
    for unit in [NEXT_V1627_230.unit.to_owned(), format!("{}.service", NEXT_V1627_230.guard)] {
        let owner = n.show_fields(&unit, "ActiveState,InvocationID,MainPID,ControlPID,ControlGroup,Job,Result")?;
        ensure!(
            matches!(owner["ActiveState"].as_str(), Some("inactive" | "failed"))
                && owner["MainPID"] == "0" && owner["ControlPID"] == "0"
                && owner["ControlGroup"] == "" && owner["Job"] == ""
                && !Path::new("/sys/fs/cgroup/system.slice").join(&unit).exists(),
            "prior epoch 230 owner {unit} has not drained"
        );
        if unit == NEXT_V1627_230.unit && owner["InvocationID"] != "" {
            ensure!(owner["InvocationID"] == invocation && owner["Result"] == "exit-code",
                    "prior epoch 230 producer changed after the startup rejection");
        }
    }
    Ok(reference)
}

const V1627_INVOCATION: &str = "6c878d138821422d8a848d6bd16d63a9";
const V1627_LAUNCH_SHA: &str =
    "3a2f5a058c76a59707af77f98973c283d4542c8308d5a514a22ae1cb6534a7a6";
const V1627_TERMINAL: &str =
    "/var/lib/jetstreamer/horizon230-v1627-terminal-collector-state-v1/evidence/terminal-evidence.json";
const V1627_ARCHIVE: &str = "/home/ubuntu/.jetstreamer-private/qualification-230-v1627-window-v1/work/output/epoch-230-v1-6-27-diagnostic.jet";

pub(super) const RESTORE_258: Focused = Focused {
    epoch: 258,
    unit: "horizon-qualify-258-native-restore-v1.service",
    guard: "horizon-258-native-restore-protective-v1",
    cpus: "56-63",
    scratch_cap: 96 << 30,
    receipt_disk: 64 << 20,
    producer_memory: 160 << 30,
    root: "/home/ubuntu/.jetstreamer-private/qualification-258-native-restore-v1",
    first: 111_455_044,
    last: 111_455_044,
    kind: "epoch258-private-native-restore",
    preflight_schema: "foundation-epoch258-native-restore-preflight-v1",
    state: "/var/lib/jetstreamer/horizon258-native-restore-runtime-v1",
    preflight_sha: "ac7cef6418be874cf8437171323fa2f9f1c1cf84ce41917096df4c489f270c6d",
    profile_sha: "1cc91a3e939dd93920ddc6efbd720b9f558b00b3f27d2b6d654362068d2af035",
};

pub(super) const RESTORE_260: Focused = Focused {
    epoch: 260,
    unit: "horizon-qualify-260-native-restore-v1.service",
    guard: "horizon-260-native-restore-protective-v1",
    cpus: "56-63",
    scratch_cap: 96 << 30,
    receipt_disk: 64 << 20,
    producer_memory: 160 << 30,
    root: "/home/ubuntu/.jetstreamer-private/qualification-260-native-restore-v1",
    first: 112_316_757,
    last: 112_316_757,
    kind: "epoch260-private-native-restore",
    preflight_schema: "foundation-epoch260-native-restore-preflight-v1",
    state: "/var/lib/jetstreamer/horizon260-native-restore-runtime-v1",
    preflight_sha: "06e13588b0a57910215304785a2160dd94925a4f95dd9cbaa5951ddec153e04d",
    profile_sha: "8f8b33dd3aad7a27924d22bf8c28ffa061baf0a781c68aadb8d716be50c2be23",
};

pub(super) const OVERLAP_266: Focused = Focused {
    epoch: 266,
    unit: "horizon-qualify-266-hourly-overlap-114929697-v1.service",
    guard: "horizon-266-hourly-overlap-114929697-protective-v1",
    cpus: "32-39",
    scratch_cap: 16 << 30,
    receipt_disk: 256 << 20,
    producer_memory: 256 << 30,
    root: "/home/ubuntu/.jetstreamer-private/qualification-266-hourly-overlap-114929697-v1",
    first: 114_923_431,
    last: 114_929_697,
    kind: "epoch266-private-hourly-overlap",
    preflight_schema: "foundation-epoch266-hourly-overlap-preflight-v1",
    state: "/var/lib/jetstreamer/horizon266-hourly-overlap-114929697-runtime-v1",
    preflight_sha: "1e014dac29ed075242cccd2d226c75a3088712540a90a7358b1cecee4df04b65",
    profile_sha: "494849a05eb8b63f1770c5ae54dc63a1cc1dfadbd09b235c3938ee28393d08ea",
};

pub(super) const OVERLAP_266_EXCLUSIVE: &str = "30,32-39,94,96-103";

pub(super) const PREDECESSOR_266: Focused = Focused {
    epoch: 266,
    unit: "horizon-qualify-266-original-predecessor-v1.service",
    guard: "horizon-266-original-predecessor-protective-v1",
    cpus: OVERLAP_266.cpus,
    scratch_cap: OVERLAP_266.scratch_cap,
    receipt_disk: OVERLAP_266.receipt_disk,
    producer_memory: OVERLAP_266.producer_memory,
    root: "/home/ubuntu/.jetstreamer-private/qualification-266-original-predecessor-v1",
    first: 114_910_769,
    last: 114_923_430,
    kind: "epoch266-private-original-predecessor",
    preflight_schema: "foundation-epoch266-original-predecessor-static-preflight-v1",
    state: "/var/lib/jetstreamer/horizon266-original-predecessor-runtime-v1",
    preflight_sha: "de5680f4fc6634529348c9701f639a66cf333c7296f69a7645dc97f1297bc4ae",
    profile_sha: "7ed80c05ae0e1c706a271452d9b0dcb516c651fd0f97a2ec3f1c61a477a30f21",
};
const PREDECESSOR_PROFILE: &str =
    "/var/lib/jetstreamer/horizon266-original-predecessor-static-v1/profile.json";
pub(super) const WINDOW_266: Focused = Focused {
    epoch: 266,
    unit: "horizon-qualify-checkpoint-continuation-266-window-114936474-v1.service",
    guard: "horizon-266-window-114936474-protective-v1",
    cpus: OVERLAP_266.cpus,
    scratch_cap: OVERLAP_266.scratch_cap,
    receipt_disk: OVERLAP_266.receipt_disk,
    producer_memory: OVERLAP_266.producer_memory,
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114936474-v1",
    first: 114_929_698,
    last: 114_936_474,
    kind: "epoch266-private-hourly-window",
    preflight_schema: "foundation-epoch266-private-window-preflight-v1",
    state: "/var/lib/jetstreamer/horizon266-window-114929698-114936474-runtime-v1",
    preflight_sha: "9043e168fd2322c6c5e098bee42a40f69507fa9db7afd791ad59577354f3bed1",
    profile_sha: "f7562054a31277bc38747652f9a79e6967b393d8713499e6998841390cb4c5d6",
};
pub(super) const SUCCESSOR_WINDOW_266: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-114943135-v1.service",
    guard: "horizon-266-window-114943135-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114943135-v1",
    first: 114_936_475,
    last: 114_943_135,
    state: "/var/lib/jetstreamer/horizon266-window-114936475-114943135-runtime-v1",
    preflight_sha: "90a972850c9dd75ec6939a081f5b117513e563db3813a7b3e7e115c15ad8d476",
    profile_sha: "eacf3e685a72ad196734b20d7a8a00924176cb6e324aea6ce52f55a983e1fc30",
    ..WINDOW_266
};
pub(super) const FOLLOWING_WINDOW_266: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-114949777-v1.service",
    guard: "horizon-266-window-114949777-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114949777-v1",
    first: 114_943_136,
    last: 114_949_777,
    state: "/var/lib/jetstreamer/horizon266-window-114943136-114949777-runtime-v1",
    preflight_sha: "4b830983a43c0a90eeb1ade4c90664940d2b56152b93c73fd09df2582d28c700",
    profile_sha: "4709cbc3baf7d27acc46e2ea6d2aec7a658bf4ecc23a70f0f571c27ba61068f6",
    ..WINDOW_266
};
pub(super) const FOLLOWING_WINDOW_266_RETRY: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-114949777-v2.service",
    guard: "horizon-266-window-114949777-protective-v2",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114949777-v2",
    first: 114_943_136,
    last: 114_949_777,
    state: "/var/lib/jetstreamer/horizon266-window-114943136-114949777-runtime-v2",
    preflight_sha: "5d44090c466c4ed15251b784b35cbd0aebf34f679cbd77da3c5f693b2e3d5bf7",
    profile_sha: "b930774d546a33409b81273b413a6833e2220eabc3e9eb8f1b5cfae1dec35cfa",
    ..WINDOW_266
};
pub(super) const NEXT_HOURLY_266: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-114955253-v1.service",
    guard: "horizon-266-window-114955253-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114955253-v1",
    first: 114_949_778,
    last: 114_955_253,
    state: "/var/lib/jetstreamer/horizon266-window-114949778-114955253-runtime-v1",
    preflight_schema: "foundation-epoch266-next-hourly-preflight-v1",
    preflight_sha: "0bf170a0e7e9edca24929eeacb983d5d3c8297a1b18e2c9b626c8e947989d44e",
    profile_sha: "111c4ced36618dd2258cc73fe4f863ca0f66732b65f1ea49d2b64de444bcdae6",
    ..WINDOW_266
};
pub(super) const WINDOW_114961313: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-114961313-v1.service",
    guard: "horizon-266-window-114961313-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114961313-v1",
    first: 114_955_254,
    last: 114_961_313,
    state: "/var/lib/jetstreamer/horizon266-window-114955254-114961313-runtime-v1",
    preflight_schema: "foundation-epoch266-window-114961313-preflight-v1",
    preflight_sha: "e4643f6ab3db6da717252ad0c6fd518ac4d50e0e39a7ab575b3d082ea452af0a",
    profile_sha: "ced17a9abe3dd5594fd1bdff0580e014440a161e68aa95e596eca79b2b06d0ff",
    ..NEXT_HOURLY_266
};
pub(super) const WINDOW_114966869: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-114966869-v1.service",
    guard: "horizon-266-window-114966869-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114966869-v1",
    first: 114_961_314,
    last: 114_966_869,
    state: "/var/lib/jetstreamer/horizon266-window-114961314-114966869-runtime-v1",
    preflight_schema: "foundation-epoch266-window-114966869-preflight-v1",
    preflight_sha: "ce93a1bf2adb588c227f0355648d6754493e1cecd44f70c19bbf68f32512ed7c",
    profile_sha: "a7a8a0a9d8670498853f1348541a22c94b110bf7342c21daba091a5e73bd0ed1",
    ..WINDOW_114961313
};
pub(super) const WINDOW_114971743: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-114971743-v1.service",
    guard: "horizon-266-window-114971743-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114971743-v1",
    first: 114_966_870,
    last: 114_971_743,
    state: "/var/lib/jetstreamer/horizon266-window-114966870-114971743-runtime-v1",
    preflight_schema: "foundation-epoch266-window-114971743-preflight-v1",
    preflight_sha: "16bd3199a6241d33cf675f452a8753fb3b559e5fccac7cd3c42b14fcd5a72eba",
    profile_sha: "afff850b3b63f75d50818fa1c322e4b2344a8009ea8596f6c051901ab9e9cf8e",
    ..WINDOW_114966869
};
pub(super) const WINDOW_114977106: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-114977106-v1.service",
    guard: "horizon-266-window-114977106-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114977106-v1",
    first: 114_971_744,
    last: 114_977_106,
    state: "/var/lib/jetstreamer/horizon266-window-114971744-114977106-runtime-v1",
    preflight_schema: "foundation-epoch266-window-114977106-preflight-v1",
    preflight_sha: "71de9f9bbc0a4cfffeb1b5d3d917e703ed7442e6a4776b119aae0b788bd296b2",
    profile_sha: "653f645f78d7c1e5eb62bf70f120e1fe3878847a59adb6245821506c4edaa266",
    ..WINDOW_114971743
};
pub(super) const WINDOW_114982600: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-114982600-v1.service",
    guard: "horizon-266-window-114982600-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114982600-v1",
    first: 114_977_107,
    last: 114_982_600,
    state: "/var/lib/jetstreamer/horizon266-window-114977107-114982600-runtime-v1",
    preflight_schema: "foundation-epoch266-window-114982600-preflight-v1",
    preflight_sha: "d97b057c963168949a8ef28aeb477c1f99a1f6813c88a6eadbe5a2e588998b07",
    profile_sha: "0e0b64f0a45a274363bda60759d57aefdc34c8976c29a644ac5da7a3e2d12c7b",
    scratch_cap: 12 << 30,
    ..WINDOW_114977106
};
pub(super) const WINDOW_114988960: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-114988960-v1.service",
    guard: "horizon-266-window-114988960-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114988960-v1",
    first: 114_982_601,
    last: 114_988_960,
    state: "/var/lib/jetstreamer/horizon266-window-114982601-114988960-runtime-v1",
    preflight_schema: "foundation-epoch266-window-114988960-preflight-v1",
    preflight_sha: "b8ae41d2b9d90e40068e03a08474134bd67c1d477fabcd8b90b00f5b03d210d6",
    profile_sha: "ba906ab47bc4599d1cc74898c8cafaa67fbe253140615c7b6165574b57d56606",
    scratch_cap: 12 << 30,
    ..WINDOW_114982600
};
pub(super) const WINDOW_114995346: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-114995346-v1.service",
    guard: "horizon-266-window-114995346-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114995346-v1",
    first: 114_988_961,
    last: 114_995_346,
    state: "/var/lib/jetstreamer/horizon266-window-114988961-114995346-runtime-v1",
    preflight_schema: "foundation-epoch266-window-114995346-preflight-v1",
    preflight_sha: "57ba8dee33fc0e9e72cf39ba1b3976e60c4bf4791849d2972e6e789c65283ca2",
    profile_sha: "312d503a877e13f248f6cd6e9c731576de3be4f5b013120372080c96ea07a2d0",
    scratch_cap: 12 << 30,
    ..WINDOW_114988960
};
pub(super) const BRIDGE_115002263: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115002263-bridge-v1.service",
    guard: "horizon-266-window-115002263-bridge-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115002263-bridge-v1",
    last: 115_002_263,
    cpus: window266_next::CPUS,
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115002263-bridge-runtime-v1",
    preflight_schema: "foundation-epoch266-retained-bootstrap-bridge-preflight-v1",
    preflight_sha: "da08f7711b969081302c90b7b5f62e8d1eb54770fafebe4317daa0d0d6dead7a",
    profile_sha: "c7d90301ffb78ba04960e2c80c794e247d33353578b6ccf88599aa6098bc6acd",
    ..WINDOW_114995346
};
pub(super) const EXTENSION_115008107: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115008107-extension-v1.service",
    guard: "horizon-266-window-115008107-extension-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115008107-extension-v1",
    last: 115_008_107,
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115008107-extension-runtime-v1",
    preflight_schema: "foundation-epoch266-retained-bootstrap-extension-preflight-v1",
    preflight_sha: "bdce6f9e3b7bdc98936757782a436510658f7ad2800f875c1c1033f4e763f28c",
    profile_sha: "4a0ef720b3e98a2e1f6895ffae895c113cfd7fce8064cd78bd2dbd4e29ad7e84",
    scratch_cap: 16 << 30,
    ..BRIDGE_115002263
};
pub(super) const EXTENSION_115013869: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115013869-extension-v1.service",
    guard: "horizon-266-window-115013869-extension-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115013869-extension-v1",
    last: 115_013_869,
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115013869-extension-runtime-v1",
    preflight_schema: "foundation-epoch266-retained-bootstrap-extension-115013869-preflight-v1",
    preflight_sha: "30bf9aba9ed020525591e16685435224d11b10468266b28749350c5062bff321",
    profile_sha: "23f2c1a293ff456d630b19d3aa6d73120297d8163aa250d6fe4d548fdd367425",
    scratch_cap: 16 << 30,
    ..BRIDGE_115002263
};
pub(super) const EXTENSION_115021104: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115021104-extension-v1.service",
    guard: "horizon-266-window-115021104-extension-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115021104-extension-v1",
    last: window266_next::EXTENSION_115021104_LAST,
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115021104-extension-runtime-v1",
    preflight_schema: "foundation-epoch266-retained-bootstrap-extension-115021104-preflight-v1",
    preflight_sha: "052f3c39103ca7ba0b2193c3061e77a7b7f8bb4804ab9112fb3b43676f7c02dd",
    profile_sha: "300d20ed00c6915c4a55cfdd2fea32d90b541102b41bc377078931fbdfcae974",
    scratch_cap: 20 << 30,
    ..EXTENSION_115013869
};
pub(super) const EXTENSION_115028054: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115028054-extension-v1.service",
    guard: "horizon-266-window-115028054-extension-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115028054-extension-v1",
    last: window266_next::EXTENSION_115028054_LAST,
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115028054-extension-runtime-v1",
    preflight_schema: "foundation-epoch266-retained-bootstrap-extension-115028054-preflight-v1",
    preflight_sha: "453249264b24bfd4b528d53a23ba5df2b71349b8c01f9ced36344bf6bf8f97c0",
    profile_sha: "23be8e3cbb01fabcc5864ddcbda9542359221452b024c3567c2dcf9fe337394b",
    scratch_cap: 24 << 30,
    ..EXTENSION_115021104
};

pub(super) const EXTENSION_115034707: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115034707-extension-v1.service",
    guard: "horizon-266-window-115034707-extension-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115034707-extension-v1",
    last: window266_next::EXTENSION_115034707_LAST,
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115034707-extension-runtime-v1",
    preflight_schema: "foundation-epoch266-retained-bootstrap-extension-115034707-preflight-v1",
    preflight_sha: "a96370ee544ceafdc0a9893ef3683191f3865d4045a8264939edc9a0e7f1beb1",
    profile_sha: "93bac568cb180d85bb9240839951379cb3ce581bb8b0446ef4ae205093001558",
    scratch_cap: 26 << 30,
    ..EXTENSION_115028054
};
pub(super) const EXTENSION_115040225: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115040225-extension-v1.service",
    guard: "horizon-266-window-115040225-extension-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115040225-extension-v1",
    last: window266_next::EXTENSION_115040225_LAST,
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115040225-extension-runtime-v1",
    preflight_schema: "foundation-epoch266-retained-bootstrap-extension-115040225-preflight-v1",
    preflight_sha: "5bddfc9e0b62b378072cf42b1d1623b259cb5ff4719e3b82e98face31e9f3a4f",
    profile_sha: "d013d9ff0bbcc2e647c121279e876f271ec792ffc77813a54535b373f25b9a1a",
    scratch_cap: 28 << 30,
    ..EXTENSION_115034707
};
pub(super) const EXTENSION_115046201: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115046201-extension-v1.service",
    guard: "horizon-266-window-115046201-extension-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115046201-extension-v1",
    last: window266_next::EXTENSION_115046201_LAST,
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115046201-extension-runtime-v1",
    preflight_schema: "foundation-epoch266-retained-bootstrap-extension-115046201-preflight-v1",
    preflight_sha: "2881d2b555e0dc019d645ae85cb242c3ff53d39bbd38fea870ef1f3c0590d59c",
    profile_sha: "886badfead44b70b57047278236f7b7a8bebe33607b9a67d27b2c1440624ed9a",
    scratch_cap: 32 << 30,
    ..EXTENSION_115040225
};
pub(super) const EXTENSION_115052244: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115052244-extension-v1.service",
    guard: "horizon-266-window-115052244-extension-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115052244-extension-v1",
    last: window266_next::EXTENSION_115052244_LAST,
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115052244-extension-runtime-v1",
    preflight_schema: "foundation-epoch266-retained-bootstrap-extension-115052244-preflight-v1",
    preflight_sha: "8aba0eca39a06e00b675d3932eaafd651926392507b5a78cdfbc34b73410ccf8",
    profile_sha: "275dd96094cbc320cefb0e9c40f569efede70ed6f5f916ed7547017eae1566a9",
    scratch_cap: 36 << 30,
    ..EXTENSION_115046201
};
pub(super) const EXTENSION_115057217: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115057217-extension-v1.service",
    guard: "horizon-266-window-115057217-extension-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115057217-extension-v1",
    last: window266_next::EXTENSION_115057217_LAST,
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115057217-extension-runtime-v1",
    preflight_schema: "foundation-epoch266-retained-bootstrap-extension-115057217-preflight-v1",
    preflight_sha: "8ba64cac9657a0881aa0cd61bd3ad94ff129c82a818a6424f38adca6643b1936",
    profile_sha: "112dd91732cd6a85fe35a96e75646e794e519bd930e977da0a5f9abccfd6898b",
    ..EXTENSION_115052244
};

pub(super) const EXTENSION_115063169: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115063169-extension-v1.service",
    guard: "horizon-266-window-115063169-extension-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115063169-extension-v1",
    last: window266_next::EXTENSION_115063169_LAST,
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115063169-extension-runtime-v1",
    preflight_schema: "foundation-epoch266-retained-bootstrap-extension-115063169-preflight-v1",
    preflight_sha: "112250afa51f6f921f2f071f505774fe929632c716cd22069d09078f8ef2e741",
    profile_sha: "e9f52ebf9b07089da39a85d062b3445f2503adc5dbaf4edf98cf90ef748ca22a",
    scratch_cap: 40 << 30,
    ..EXTENSION_115057217
};
pub(super) const ADJACENT_115069270: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115069270-adjacent-v1.service",
    guard: "horizon-266-window-115069270-adjacent-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115069270-adjacent-v1",
    cpus: "16-23",
    first: 115_063_170,
    last: 115_069_270,
    state: "/var/lib/jetstreamer/horizon266-window-115063170-115069270-adjacent-runtime-v1",
    preflight_schema: "foundation-epoch266-adjacent-115069270-preflight-v1",
    preflight_sha: "3b392f89a986b5e993974677a73e1f4bc3cef157a4097fddd06775474fcc6dd3",
    profile_sha: "2563cf32e1dfe2f9aa2e1f4f592d1e2596034014193a1d46a9b0795118d6e5ce",
    scratch_cap: 8 << 30,
    ..EXTENSION_115063169
};
pub(super) const ADJACENT_115069270_EXCLUSIVE: &str = "16-23,80-87";
pub(super) const ADJACENT_115069270_GUARD: u64 = 80;

pub(super) const RETAINED_115075012: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115075012-retained-v1.service",
    guard: "horizon-266-window-115075012-retained-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115075012-retained-v1",
    cpus: "40-47",
    last: 115_075_012,
    state: "/var/lib/jetstreamer/horizon266-window-115063170-115075012-retained-runtime-v1",
    preflight_schema: "foundation-epoch266-retained-115075012-preflight-v1",
    preflight_sha: "77cc0c710b36225dcb16c7703a22cfde00a31342cf019b4be4ac9070c344347d",
    profile_sha: "823fb9e71f01f274611910d553f3d4cb9a8bd3610f8b1ca93f86ace4b2954c56",
    ..ADJACENT_115069270
};
pub(super) const RETAINED_115075012_PLACEMENT: &str = "14-15,40-47";
pub(super) const RETAINED_115075012_EXCLUSIVE: &str = "14-15,40-47,78-79,104-111";
pub(super) const RETAINED_115075012_GUARD: u64 = 14;


pub(super) const RETAINED_115080914: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115080914-retained-v1.service",
    guard: "horizon-266-window-115080914-retained-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115080914-retained-v1",
    cpus: "40-47",
    last: 115_080_914,
    state: "/var/lib/jetstreamer/horizon266-window-115063170-115080914-retained-runtime-v1",
    preflight_schema: "foundation-epoch266-retained-115080914-preflight-v1",
    preflight_sha: "3b2ed5114115a46495375a745a75f26e5cf298460d10510b7fd4753f85f56204",
    profile_sha: "fa3742b944ab9ce15bcfbe32ba83787792d5dd53f5ce5e16239ccf7e1d07405f",
    scratch_cap: 12 << 30,
    ..RETAINED_115075012
};

pub(super) const RETAINED_115087500: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115087500-retained-v1.service",
    guard: "horizon-266-window-115087500-retained-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115087500-retained-v1",
    cpus: "40-47",
    last: 115_087_500,
    state: "/var/lib/jetstreamer/horizon266-window-115063170-115087500-retained-runtime-v1",
    preflight_schema: "foundation-epoch266-retained-115087500-preflight-v1",
    preflight_sha: "9b7da17b2b755fa055779ab56dab3b49580d8010e9156f29c08f0f511cb5b210",
    profile_sha: "113767b4c94cea307b6e89110e33b36385b545cf0c5dd60c5e6665da0679ff4f",
    scratch_cap: 12 << 30,
    ..RETAINED_115075012
};

pub(super) const RETAINED_115093827: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115093827-retained-v1.service",
    guard: "horizon-266-window-115093827-retained-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115093827-retained-v1",
    cpus: "40-47",
    last: 115_093_827,
    state: "/var/lib/jetstreamer/horizon266-window-115063170-115093827-retained-runtime-v1",
    preflight_schema: "foundation-epoch266-retained-115093827-preflight-v1",
    preflight_sha: "196a2ce8cf576d46cda5145ba8e8a2d7b175a78f56cd01f6dd3042ba55613c66",
    profile_sha: "03b4a58d77624cbb734b476ba1e16b54f189af9e65b6cf402a05c15e93dc0f7b",
    scratch_cap: 20 << 30,
    ..RETAINED_115087500
};

pub(super) const RETAINED_115100605: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115100605-retained-v1.service",
    guard: "horizon-266-window-115100605-retained-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115100605-retained-v1",
    cpus: "40-47",
    last: 115_100_605,
    state: "/var/lib/jetstreamer/horizon266-window-115063170-115100605-retained-runtime-v1",
    preflight_schema: "foundation-epoch266-retained-115100605-preflight-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH266_115100605_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH266_115100605_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    scratch_cap: 22 << 30,
    ..RETAINED_115087500
};

pub(super) const RETAINED_115107409: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115107409-retained-v1.service",
    guard: "horizon-266-window-115107409-retained-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115107409-retained-v1",
    cpus: "40-47",
    last: 115_107_409,
    state: "/var/lib/jetstreamer/horizon266-window-115063170-115107409-retained-runtime-v1",
    preflight_schema: "foundation-epoch266-retained-115107409-preflight-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH266_115107409_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH266_115107409_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    scratch_cap: 22 << 30,
    ..RETAINED_115087500
};

pub(super) const RETRY_RETAINED_115107409: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115107409-retained-v2.service",
    guard: "horizon-266-window-115107409-retained-protective-v2",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115107409-retained-v2",
    state: "/var/lib/jetstreamer/horizon266-window-115063170-115107409-retained-runtime-v2",
    preflight_schema: "foundation-epoch266-retained-115107409-retry-preflight-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH266_115107409_RETRY_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    profile_sha: match option_env!("JETSTREAMER_EPOCH266_115107409_RETRY_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    ..RETAINED_115107409
};

pub(super) const RETAINED_115114663: Focused = Focused {
    unit: "horizon-qualify-checkpoint-continuation-266-window-115114663-retained-v1.service",
    guard: "horizon-266-window-115114663-retained-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115114663-retained-v1",
    state: "/var/lib/jetstreamer/horizon266-window-115063170-115114663-retained-runtime-v1",
    cpus: "32-39",
    last: 115_114_663,
    scratch_cap: 26 << 30,
    receipt_disk: 256 << 20,
    preflight_schema: "foundation-epoch266-retained-115114663-preflight-v1",
    preflight_sha: "9afca0107cc371816a2fe0a72d9b684fbb0b331a501e744e18f9783fcfb5b38d",
    profile_sha: "9523ebe152bdbcfe99c9fb75d4e79e8bb00ee6a5bcdf9ead229d7ed81773ff3b",
    ..RETAINED_115107409
};

pub(super) const RETAINED_115114663_PLACEMENT: &str = "14-15,32-39";
pub(super) const RETAINED_115114663_EXCLUSIVE: &str = "14-15,32-39,78-79,96-103";

pub(super) const NEXT_HOURLY_266_EXCLUSIVE: &str = "32-39,96-103";
const NEXT_HOURLY_266_CUSTODY: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-window-114949778-114955253-static-inputs-v1/custody.json",
    "cfc9225d68a20e6c83e8c2f2b09fcbf3b88c4c6f1a0fd7536efa2ac9bc1b983b",
);
const WINDOW_114961313_CUSTODY: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-window-114955254-114961313-static-inputs-v1/custody.json",
    "0f7a2e761150b42b2d229b8b06911e312599f82e88cedd219e931a7dbbd61c26",
);
const WINDOW_114971743_CUSTODY: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-window-114966870-114971743-static-inputs-v1/custody.json",
    "6d730a84664d5a55fdfd048225e14db97010f032fbb38349a574f7a3d142d63d",
);
const WINDOW_114977106_CUSTODY: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-window-114971744-114977106-static-inputs-v1/custody.json",
    "56394d9b043c42e685616d7eddf7d61138c1c7eb546e396a8f0699771b89736f",
);
const WINDOW_114982600_CUSTODY: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-window-114977107-114982600-static-inputs-v1/custody.json",
    "55ed1aade63355cfc7bc9bd2945b422e995f642bd8fd0d6de1e17569184ab1dd",
);
const WINDOW_114988960_CUSTODY: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-window-114982601-114988960-static-inputs-v1/custody.json",
    "87b8dfe4f00a887db695222f3769bb136f6032c4e2212c95fe3c96de3326a02c",
);
const WINDOW_114995346_CUSTODY: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-window-114988961-114995346-static-inputs-v1/custody.json",
    "d7f79f19e9266fc168c962609cced75e93772bcb6c5824b8b5ce621a6c881e0f",
);
const WINDOW_114966869_CUSTODY: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-window-114961314-114966869-static-inputs-v1/custody.json",
    "086934ca89edf6cfb0908b98afc849c120afaa77545901c2bac27ece82b39a84",
);
const NEXT_HOURLY_266_DRAIN_SHA: &str =
    "230c8e53c0000a60da401c556df9228a0d61628f58fbff2101d769215c471959";
pub(super) const FOLLOWING_WINDOW_266_DRAIN_SHA: &str =
    "9f94ec7c857052a5ad5d1772d469851434be066eb98b0631f875c82caa435600";
const FOLLOWING_WINDOW_266_CUSTODY: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-next-114943135-intake-v1/custody.json",
    "2e3e0c35c5775bd5efea97e282e5cfccb7b3374c6529646db76e029d8248ff0a",
);

pub(super) const SUCCESSOR_WINDOW_266_LAUNCH_SHA: &str =
    "e298867828c5d729d1e3a646f55cdfa3e67978e48ddc290bcc069ee6be8aa00c";

const WINDOW_266_CUSTODY: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-next-114929697-intake-v2/custody.json",
    "98c28740a2bdb0f707624a07046fa8a316dd37ea225f31770cf410d5fd0b7001",
);
const SUCCESSOR_WINDOW_266_CUSTODY: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-window-114936475-114943135-static-inputs-v1/bootstrap-custody.json",
    "9d5a46a8e72e3de25c2031c3debe3e0e28ad7fe6d67e2b1d860e0b6479189a3a",
);
const WINDOW_266_ADMISSION: &str = "foundation-epoch266-private-window-admission-v1";
const PREDECESSOR_CUSTODY: (&str, &str) = (
    "/var/lib/jetstreamer/horizon266-predecessor-intake-stage-v1/custody.json",
    "afd03e2258229848a2878f1c2ff75b424ebf810b79fec65788c75ac5111a5959",
);

pub(super) const TRACE_296: Focused = Focused {
    epoch: 296,
    unit: "horizon-qualify-296-loader-log-v3.service",
    guard: "horizon-296-loader-log-protective-v3",
    cpus: "56-63",
    scratch_cap: 112 << 30,
    receipt_disk: 64 << 20,
    producer_memory: 173_207_977_984,
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-loader-log-v3",
    first: 127_953_994,
    last: 127_961_108,
    kind: "epoch296-private-loader-log-diagnostic",
    preflight_schema: "foundation-epoch296-loader-log-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-loader-log-v3",
    preflight_sha: "6e8be02054f2d53f51636239e2372572892dd8571f318c9af5342c2f2fe22b3f",
    profile_sha: "a65a727024c8cc64796ce89daf0fe0ec134117a20907a8fa030526e1cfe7a073",
};

pub(super) const FEATURE_296: Focused = Focused {
    epoch: 296,
    unit: "horizon-qualify-296-feature-account-v4.service",
    guard: "horizon-296-feature-account-protective-v4",
    cpus: "56-63",
    scratch_cap: 112 << 30,
    receipt_disk: 64 << 20,
    producer_memory: 173_207_977_984,
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-feature-account-v4",
    first: 127_953_994,
    last: 127_961_108,
    kind: "epoch296-private-feature-account-qualification",
    preflight_schema: "foundation-epoch296-feature-account-preflight-v4",
    state: "/var/lib/jetstreamer/horizon296-feature-account-v4",
    preflight_sha: "76227fad5187badf638fff0220a12499f7133de851400e7b770fba712fdf05f7",
    profile_sha: "975056b8b99b13a3d43c5b118e9f2a2ba45b2f46f1bcb9f074f0509f28d8620d",
};

pub(super) const CODEC_WINDOW_296_FLAG: &str = "--codec-window296-quote";
pub(super) const CODEC_WINDOW_296: Focused = Focused {
    epoch: 296,
    unit: "horizon-qualify-296-codec-window-128109410-v1.service",
    guard: "horizon-296-codec-window-128109410-protective-v1",
    cpus: "32-39",
    scratch_cap: 128 << 30,
    receipt_disk: 64 << 20,
    producer_memory: 173_207_977_984,
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128109410-v1",
    first: 128_102_034,
    last: 128_109_410,
    kind: "epoch296-private-codec-window-qualification",
    preflight_schema: "foundation-epoch296-codec-window-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-codec-window-128109410-v1",
    preflight_sha: "24f62b4d604d379510aa86a5dee386c33cd12b8ed96934acab2efc2d7cec38c5",
    profile_sha: "a7158391a21404063ab226430eaddd45a8e8cb0f6b7ee1305fe1e4d8e3ac1b64",
};

pub(super) const ADJACENT_CODEC_296_FLAG: &str = "--codec-window296-128115710-quote";
pub(super) const ADJACENT_CODEC_296: Focused = Focused {
    unit: "horizon-qualify-296-codec-window-128115710-v1.service",
    guard: "horizon-296-codec-window-128115710-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128115710-v1",
    first: 128_109_411,
    last: 128_115_710,
    preflight_schema: "foundation-epoch296-128115710-adjacent-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-codec-window-128115710-v1",
    preflight_sha: "ab035917edcd8e4e11fde1d7ebca3e87cd15f211dd87e0bea5b44d20f74a333a",
    profile_sha: "7801d15ae68faf5fb15ec4b2d12e352f19e0ece972a5c5996cbfd405ecb6913b",
    ..CODEC_WINDOW_296
};

pub(super) const NEXT_CODEC_296_FLAG: &str = "--codec-window296-128122396-quote";
pub(super) const NEXT_CODEC_296: Focused = Focused {
    unit: "horizon-qualify-296-codec-window-128122396-v1.service",
    guard: "horizon-296-codec-window-128122396-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128122396-v1",
    first: 128_115_711,
    last: 128_122_396,
    preflight_schema: "foundation-epoch296-128122396-adjacent-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-codec-window-128122396-v1",
    preflight_sha: "f04c08918471bb3963cd4c96cb7d25cf2501b69756a6d86b9982de6338ad2950",
    profile_sha: "521d345e8db87df05d9aa312f71357daaeaa139da49031bdcb90ad14a3e8174b",
    cpus: "40-47",
    ..CODEC_WINDOW_296
};

pub(super) const CODEC_128129775_296_FLAG: &str = "--codec-window296-128129775-quote";
pub(super) const CODEC_128129775_296: Focused = Focused {
    unit: "horizon-qualify-296-codec-window-128129775-v1.service",
    guard: "horizon-296-codec-window-128129775-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128129775-v1",
    first: 128_122_397,
    last: 128_129_775,
    preflight_schema: "foundation-epoch296-128129775-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-codec-window-128129775-v1",
    preflight_sha: "73c50a736d1e65df050d7e18a755e1a7e6d4a2db71f71f51d21ccca0be4a8096",
    profile_sha: "080d51f111314e9dad058e6727476e57e8359a2ed3c548ba1e5c17c93172c539",
    cpus: "40-47",
    ..CODEC_WINDOW_296
};

pub(super) const CODEC_128136138_296_FLAG: &str = "--codec-window296-128136138-quote";
pub(super) const CODEC_128136138_296: Focused = Focused {
    unit: "horizon-qualify-296-codec-window-128136138-v1.service",
    guard: "horizon-296-codec-window-128136138-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128136138-v1",
    first: 128_129_776,
    last: 128_136_138,
    preflight_schema: "foundation-epoch296-128136138-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-codec-window-128136138-v1",
    preflight_sha: "33d85b368570da017d00cc69d37b6c3ebe0aa45c33b64bbbba2988ad998154c3",
    profile_sha: "ff04dfe4d31627b04b3c1559a123fc919fe255cddd7be9d4a3d42fc1795829fb",
    ..CODEC_128129775_296
};

pub(super) const CODEC_128143444_296_FLAG: &str = "--codec-window296-128143444-quote";
pub(super) const CODEC_128143444_296: Focused = Focused {
    unit: "horizon-qualify-296-codec-window-128143444-v1.service",
    guard: "horizon-296-codec-window-128143444-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128143444-v1",
    first: 128_136_139,
    last: 128_143_444,
    preflight_schema: "foundation-epoch296-128143444-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-codec-window-128143444-v1",
    preflight_sha: "af75e18f0f4600594aa9a8d3feee8a142e065359e367a3b69c816ac41c4c88d4",
    profile_sha: "2ad0ab7bc9e85367c1a765b0d91e1237c6c5096084db009e0e70d8049d8dc9b6",
    ..CODEC_128129775_296
};

pub(super) const CODEC_128157157_296_FLAG: &str = "--codec-window296-128157157-quote";
pub(super) const CODEC_128157157_296: Focused = Focused {
    unit: "horizon-qualify-296-codec-window-128157157-v1.service",
    guard: "horizon-296-codec-window-128157157-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128157157-v1",
    first: 128_143_445,
    last: 128_157_157,
    preflight_schema: "foundation-epoch296-128157157-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-codec-window-128157157-v1",
    preflight_sha: "7a05dd96051849bad6957f421766ddd610e2adf227b0f8e7e13b745abd6b0788",
    profile_sha: "fa86c90da48b6b4d9a439f28ba8fc53f93c3e24b6cfe65908d0f331bbec3577d",
    ..CODEC_128129775_296
};

pub(super) const CODEC_128164853_296_FLAG: &str = "--codec-window296-128164853-quote";
pub(super) const CODEC_128164853_296: Focused = Focused {
    unit: "horizon-qualify-296-codec-window-128164853-v1.service",
    guard: "horizon-296-codec-window-128164853-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128164853-v1",
    first: 128_157_158,
    last: 128_164_853,
    preflight_schema: "foundation-epoch296-128164853-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-codec-window-128164853-v1",
    preflight_sha: "fe7b3ad34412ea3556c927727fd18d65df722bc34a9b999ec4769d353dfee161",
    profile_sha: "6cbf2da008309c4c2a9ebc653e560a7bb5253ae54fa31e5706c8ce166e85d6b8",
    ..CODEC_128129775_296
};

pub(super) const CODEC_128179866_296_FLAG: &str = "--codec-window296-128179866-quote";
pub(super) const CODEC_128179866_296: Focused = Focused {
    unit: "horizon-qualify-296-codec-window-128179866-v1.service",
    guard: "horizon-296-codec-window-128179866-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128179866-v1",
    first: 128_164_854,
    last: 128_179_866,
    preflight_schema: "foundation-epoch296-128179866-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-codec-window-128179866-v1",
    preflight_sha: "1ed986bef8cb31458540b59394a7dbf850245d3a33d3c84d5f7ba5d4bdb614c3",
    profile_sha: "b443ff65a46acc8b923e5d3bf9dba791546d758669edee31e048db0825f1bc8e",
    ..CODEC_128129775_296
};

pub(super) const HELD_128186873_296_FLAG: &str = "--codec-window296-128186873-held-quote";
pub(super) const HELD_128186873_296: Focused = Focused {
    unit: "horizon-qualify-296-codec-window-128186873-held-v1.service",
    guard: "horizon-296-codec-window-128186873-held-protective-v1",
    cpus: "18-25",
    scratch_cap: 112 << 30,
    receipt_disk: 64 << 20,
    producer_memory: 173_207_977_984,
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128186873-held-v1",
    last: 128_186_873,
    preflight_schema: "foundation-epoch296-128186873-held-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-codec-window-128186873-held-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH296_128186873_HELD_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    profile_sha: match option_env!("JETSTREAMER_EPOCH296_128186873_HELD_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    ..CODEC_128179866_296
};
pub(super) const ADJACENT_128193392_296_FLAG: &str = "--codec-window296-128193392-adjacent-quote";
pub(super) const ADJACENT_128193392_296: Focused = Focused {
    unit: "horizon-qualify-296-codec-window-128193392-adjacent-v1.service",
    guard: "horizon-296-codec-window-128193392-adjacent-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128193392-adjacent-v1",
    first: 128_186_874,
    last: 128_193_392,
    preflight_schema: "foundation-epoch296-128193392-adjacent-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-codec-window-128193392-adjacent-v1",
    preflight_sha: "07f18a053d4659997f95cdf968ddcae238720688b1109c81ada9262f01e09b2f",
    profile_sha: "61deda02b29591a7e5560687867ed55347c5ba65319960f178dc3cfaca3e721e",
    ..HELD_128186873_296
};

pub(super) const ADJACENT_128199943_296_FLAG: &str = "--codec-window296-128199943-adjacent-quote";
pub(super) const ADJACENT_128199943_296: Focused = Focused {
    unit: "horizon-qualify-296-codec-window-128199943-adjacent-v1.service",
    guard: "horizon-296-codec-window-128199943-adjacent-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128199943-adjacent-v1",
    first: 128_193_393,
    last: 128_199_943,
    preflight_schema: "foundation-epoch296-128199943-adjacent-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-codec-window-128199943-adjacent-v1",
    preflight_sha: "2ddf4c5300351ba85c712bbcd487c7f98dcfef1ada3fe7ec522f4f41401ec408",
    profile_sha: "5fc692079fc2c11ea1720d2780381e26c7b68ad6cbc225ec5251764f5cc19edd",
    scratch_cap: 104 << 30,
    ..HELD_128186873_296
};

pub(super) const ADJACENT_128207919_296_FLAG: &str = "--codec-window296-128207919-adjacent-quote";
pub(super) const ADJACENT_128207919_296: Focused = Focused {
    unit: "horizon-qualify-296-codec-window-128207919-adjacent-v1.service",
    guard: "horizon-296-codec-window-128207919-adjacent-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128207919-adjacent-v1",
    first: 128_199_944,
    last: 128_207_919,
    preflight_schema: "foundation-epoch296-128207919-adjacent-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-codec-window-128207919-adjacent-v1",
    preflight_sha: "428dafda53d6bac09f0bcbd54a07b328a061ec10ca5e720e77b3b9661f7126c5",
    profile_sha: "37f75b7193bf9e603cd66a7e7cb36fa084abe1f005295a5c9c0fbfa0b9203164",
    scratch_cap: 104 << 30,
    ..HELD_128186873_296
};
pub(super) const ADJACENT_128215124_296_FLAG: &str = "--codec-window296-128215124-adjacent-quote";
pub(super) const ADJACENT_128221989_296_FLAG: &str = "--codec-window296-128221989-adjacent-quote";
pub(super) const ADJACENT_128229757_296_FLAG: &str = "--codec-window296-128229757-adjacent-quote";
pub(super) const ADJACENT_128237150_296_FLAG: &str = "--codec-window296-128237150-adjacent-quote";
pub(super) const ADJACENT_128215124_296: Focused = Focused {
    unit: "horizon-qualify-296-codec-window-128215124-adjacent-v1.service",
    guard: "horizon-296-codec-window-128215124-adjacent-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128215124-adjacent-v1",
    first: 128_207_920,
    last: 128_215_124,
    preflight_schema: "foundation-epoch296-128215124-adjacent-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-codec-window-128215124-adjacent-v1",
    preflight_sha: "64e5d08826937f1e6ec668210659e3ac4466827edd1a7790aea853092788e535",
    profile_sha: "018bf1d0e1b3ec1d099fd4d83cc9661a0975651192db4c3e85950ceb0bf44439",
    scratch_cap: 94 << 30,
    ..HELD_128186873_296
};
pub(super) const ADJACENT_128221989_296: Focused = Focused {
    unit: "horizon-qualify-296-codec-window-128221989-adjacent-v1.service",
    guard: "horizon-296-codec-window-128221989-adjacent-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128221989-adjacent-v1",
    first: 128_215_125,
    last: 128_221_989,
    preflight_schema: "foundation-epoch296-128221989-adjacent-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-codec-window-128221989-adjacent-v1",
    preflight_sha: "088cee5a42d96f741684d535c9431db4bbfd6f0cf1fd3c2341efc16c19fda973",
    profile_sha: "c32ab2f11c19d9e9d63b7d3985b10005d0f64af76675139462c403014c93521c",
    scratch_cap: 94 << 30,
    ..HELD_128186873_296
};
pub(super) const ADJACENT_128229757_296: Focused = Focused {
    unit: "horizon-qualify-296-codec-window-128229757-adjacent-v1.service",
    guard: "horizon-296-codec-window-128229757-adjacent-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128229757-adjacent-v1",
    first: 128_221_990,
    last: 128_229_757,
    preflight_schema: "foundation-epoch296-128229757-adjacent-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-codec-window-128229757-adjacent-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH296_128229757_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH296_128229757_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    scratch_cap: 94 << 30,
    ..HELD_128186873_296
};
pub(super) const ADJACENT_128237150_296: Focused = Focused {
    unit: "horizon-qualify-296-codec-window-128237150-adjacent-v1.service",
    guard: "horizon-296-codec-window-128237150-adjacent-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128237150-adjacent-v1",
    first: 128_229_758,
    last: 128_237_150,
    preflight_schema: "foundation-epoch296-128237150-adjacent-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-codec-window-128237150-adjacent-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH296_128237150_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH296_128237150_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    scratch_cap: 100 << 30,
    ..HELD_128186873_296
};

pub(super) const RETAINED_128245311_296_FLAG: &str =
    "--retained296-128245311-split-quote";
pub(super) const RETAINED_128245311_296_GUARD: &str =
    "/var/lib/jetstreamer/horizon296-128245311-guard-build-v1/output/guard";
pub(super) const RETAINED_128245311_296: Focused = Focused {
    unit: "horizon-qualify-296-retained-128245311-split-v1.service",
    guard: "horizon-296-retained-128245311-split-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-retained-128245311-split-v1",
    first: 128_229_758,
    last: 128_245_311,
    kind: "epoch296-private-retained-128245311-split-window",
    preflight_schema: "foundation-epoch296-128245311-retained-split-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-128245311-retained-split-v1",
    preflight_sha: "520c385afa072cd1c676b17163ddcaba6e1b7439f4ff0cdca0aec0f9af3acda4",
    profile_sha: "96351cd4a6b19d016fd7fe6495b52bd0983b5e61e84740cefdeec8e687d292c1",
    scratch_cap: (12 << 30) + (128 << 20),
    producer_memory: 289 << 30,
    ..ADJACENT_128237150_296
};
pub(super) const RETAINED_128258593_296_FLAG: &str =
    "--retained296-128258593-split-quote";
pub(super) const RETAINED_128258593_296_GUARD: &str =
    "/var/lib/jetstreamer/horizon296-128258593-guard-build-v1/output/guard";
pub(super) const RETAINED_128258593_296: Focused = Focused {
    unit: "horizon-qualify-296-retained-128258593-split-v1.service",
    guard: "horizon-296-retained-128258593-split-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-retained-128258593-split-v1",
    first: 128_229_758,
    last: 128_258_593,
    kind: "epoch296-private-retained-128258593-split-window",
    preflight_schema: "foundation-epoch296-128258593-retained-split-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-128258593-retained-split-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH296_128258593_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH296_128258593_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    scratch_cap: (18 << 30) + (128 << 20),
    producer_memory: 353 << 30,
    receipt_disk: 128 << 20,
    ..ADJACENT_128237150_296
};
pub(super) const DIRECT_128273877_296_FLAG: &str =
    "--direct296-128273877-split-quote";
pub(super) const DIRECT_128273877_296_GUARD: &str =
    "/var/lib/jetstreamer/horizon296-128273877-direct-guard-build-v1/output/guard";
pub(super) const DIRECT_128273877_296: Focused = Focused {
    unit: "horizon-qualify-296-direct-128273877-split-v1.service",
    guard: "horizon-296-direct-128273877-split-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-direct-128273877-split-v1",
    first: 128_258_594,
    last: 128_273_877,
    kind: "epoch296-private-direct-128273877-split-window",
    preflight_schema: "foundation-epoch296-128273877-direct-split-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-128273877-direct-split-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH296_128273877_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH296_128273877_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    scratch_cap: 10 << 30,
    producer_memory: 208 << 30,
    receipt_disk: 128 << 20,
    ..ADJACENT_128237150_296
};
pub(super) const DIRECT_128287189_296_FLAG: &str =
    "--direct296-128287189-split-quote";
pub(super) const DIRECT_128287189_296_GUARD: &str =
    "/var/lib/jetstreamer/horizon296-128287189-direct-guard-build-v1/output/guard";
pub(super) const DIRECT_128287189_296: Focused = Focused {
    unit: "horizon-qualify-296-direct-128287189-split-v1.service",
    guard: "horizon-296-direct-128287189-split-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-direct-128287189-split-v1",
    first: 128_273_878,
    last: 128_287_189,
    kind: "epoch296-private-direct-128287189-split-window",
    preflight_schema: "foundation-epoch296-128287189-direct-split-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-128287189-direct-split-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH296_128287189_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH296_128287189_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    scratch_cap: 10 << 30,
    producer_memory: 208 << 30,
    receipt_disk: 128 << 20,
    ..ADJACENT_128237150_296
};

pub(super) const DIRECT_128301969_296_FLAG: &str =
    "--direct296-128301969-split-quote";
pub(super) const DIRECT_128301969_296_GUARD: &str =
    "/var/lib/jetstreamer/horizon296-128301969-direct-guard-build-v1/output/guard";
pub(super) const DIRECT_128301969_296: Focused = Focused {
    unit: "horizon-qualify-296-direct-128301969-split-v1.service",
    guard: "horizon-296-direct-128301969-split-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-direct-128301969-split-v1",
    first: 128_287_190,
    last: 128_301_969,
    kind: "epoch296-private-direct-128301969-split-window",
    preflight_schema: "foundation-epoch296-128301969-direct-split-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-128301969-direct-split-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH296_128301969_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH296_128301969_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    scratch_cap: 10 << 30,
    producer_memory: 208 << 30,
    receipt_disk: 128 << 20,
    ..ADJACENT_128237150_296
};

pub(super) const DIRECT_128311552_296_FLAG: &str =
    "--direct296-128311552-split-quote";
pub(super) const DIRECT_128311552_296_GUARD: &str =
    "/var/lib/jetstreamer/horizon296-128311552-direct-guard-build-v2/output/guard";
pub(super) const DIRECT_128311552_296: Focused = Focused {
    unit: "horizon-qualify-296-direct-128311552-split-v1.service",
    guard: "horizon-296-direct-128311552-split-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-direct-128311552-split-v1",
    first: 128_301_970,
    last: 128_311_552,
    kind: "epoch296-private-direct-128311552-split-window",
    preflight_schema: "foundation-epoch296-128311552-direct-split-preflight-v1",
    state: "/var/lib/jetstreamer/horizon296-128311552-direct-split-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH296_128311552_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH296_128311552_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    scratch_cap: 10 << 30,
    producer_memory: 208 << 30,
    receipt_disk: 128 << 20,
    ..ADJACENT_128237150_296
};

pub(super) const DIRECT_128311552_296_RETRY_FLAG: &str = "--direct296-128311552-split-retry-quote";
pub(super) const DIRECT_128311552_296_RETRY_GUARD: &str =
    "/var/lib/jetstreamer/horizon296-128311552-direct-guard-build-v3/output/guard";
pub(super) const DIRECT_128311552_296_RETRY: Focused = Focused {
    unit: "horizon-qualify-296-direct-128311552-split-v2.service",
    guard: "horizon-296-direct-128311552-split-protective-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-direct-128311552-split-v2",
    state: "/var/lib/jetstreamer/horizon296-128311552-direct-split-v2",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH296_128311552_RETRY_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH296_128311552_RETRY_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    ..DIRECT_128311552_296
};

pub(super) const CHECKPOINT_264_FLAG: &str = "--checkpoint264-114058310-split-quote";
pub(super) const CHECKPOINT_264_GUARD: &str =
    "/var/lib/jetstreamer/horizon264-114058310-guard-build-v1/output/guard";
pub(super) const CHECKPOINT_264: Focused = Focused {
    epoch: 264,
    unit: "horizon-qualify-264-114058310-split-v1.service",
    guard: "horizon-264-114058310-split-protective-v1",
    cpus: "40-43",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114058310-split-v1",
    first: 114_047_033,
    last: 114_058_310,
    kind: "epoch264-private-114058310-split-window",
    preflight_schema: "foundation-epoch264-114058310-split-preflight-v1",
    state: "/var/lib/jetstreamer/horizon264-114058310-split-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH264_114058310_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH264_114058310_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    scratch_cap: (12 << 30) + (128 << 20),
    producer_memory: 192 << 30,
    receipt_disk: 128 << 20,
};

pub(super) const CHECKPOINT_264_RETRY_FLAG: &str = "--checkpoint264-114058310-split-retry-quote";
pub(super) const CHECKPOINT_264_RETRY_GUARD: &str =
    "/var/lib/jetstreamer/horizon264-114058310-guard-build-v2/output/guard";
pub(super) const CHECKPOINT_264_RETRY: Focused = Focused {
    unit: "horizon-qualify-264-114058310-split-v2.service",
    guard: "horizon-264-114058310-split-protective-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114058310-split-v2",
    state: "/var/lib/jetstreamer/horizon264-114058310-split-v2",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH264_114058310_RETRY_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH264_114058310_RETRY_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    ..CHECKPOINT_264
};
pub(super) const CHECKPOINT_264_LARGER_FLAG: &str = "--checkpoint264-114058310-split-larger-quote";
pub(super) const CHECKPOINT_264_LARGER_GUARD: &str =
    "/var/lib/jetstreamer/horizon264-114058310-guard-build-v3/output/guard";
pub(super) const CHECKPOINT_264_LARGER: Focused = Focused {
    unit: "horizon-qualify-264-114058310-split-v3.service",
    guard: "horizon-264-114058310-split-protective-v3",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114058310-split-v3",
    state: "/var/lib/jetstreamer/horizon264-114058310-split-v3",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH264_114058310_LARGER_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH264_114058310_LARGER_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    scratch_cap: 24 << 30,
    producer_memory: 352 << 30,
    ..CHECKPOINT_264_RETRY
};
pub(super) const CHECKPOINT_264_SCRATCH384_FLAG: &str = "--checkpoint264-114058310-split-384-quote";
pub(super) const CHECKPOINT_264_SCRATCH384_GUARD: &str =
    "/var/lib/jetstreamer/horizon264-114058310-guard-build-v4/output/guard";
pub(super) const CHECKPOINT_264_SCRATCH384: Focused = Focused {
    unit: "horizon-qualify-264-114058310-split-v4.service",
    guard: "horizon-264-114058310-split-protective-v4",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114058310-split-v4",
    state: "/var/lib/jetstreamer/horizon264-114058310-split-v4",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH264_114058310_SCRATCH384_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH264_114058310_SCRATCH384_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    scratch_cap: 20 << 30,
    producer_memory: 480 << 30,
    ..CHECKPOINT_264_RETRY
};

pub(super) const CHECKPOINT_264_ADJACENT_FLAG: &str = "--checkpoint264-114065309-split-quote";
pub(super) const CHECKPOINT_264_ADJACENT_GUARD: &str =
    "/var/lib/jetstreamer/horizon264-114065309-guard-build-v1/output/guard";
pub(super) const CHECKPOINT_264_ADJACENT: Focused = Focused {
    unit: "horizon-qualify-264-114065309-split-v1.service",
    guard: "horizon-264-114065309-split-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114065309-split-v1",
    first: 114_058_311,
    last: 114_065_309,
    kind: "epoch264-private-114065309-split-window",
    preflight_schema: "foundation-epoch264-114065309-split-preflight-v1",
    state: "/var/lib/jetstreamer/horizon264-114065309-split-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH264_114065309_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH264_114065309_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    scratch_cap: 10 << 30,
    producer_memory: 400 << 30,
    ..CHECKPOINT_264
};

pub(super) const CHECKPOINT_264_RETAINED_FLAG: &str = "--checkpoint264-114072666-retained-split-quote";
pub(super) const CHECKPOINT_264_RETAINED_GUARD: &str =
    "/var/lib/jetstreamer/horizon264-114072666-retained-guard-build-v1/output/guard";
pub(super) const CHECKPOINT_264_RETAINED: Focused = Focused {
    unit: "horizon-qualify-264-114072666-retained-split-v1.service",
    guard: "horizon-264-114072666-retained-split-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114072666-retained-split-v1",
    first: 114_058_311,
    last: 114_072_666,
    kind: "epoch264-private-114072666-split-window",
    preflight_schema: "foundation-epoch264-114072666-retained-split-preflight-v1",
    state: "/var/lib/jetstreamer/horizon264-114072666-retained-split-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH264_114072666_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH264_114072666_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    scratch_cap: 8 << 30,
    producer_memory: 320 << 30,
    ..CHECKPOINT_264
};
pub(super) const CHECKPOINT_264_114079612_FLAG: &str = "--checkpoint264-114079612-retained-split-quote";
pub(super) const CHECKPOINT_264_114079612_GUARD: &str =
    "/var/lib/jetstreamer/horizon264-114079612-retained-guard-build-v1/output/guard";
pub(super) const CHECKPOINT_264_114079612: Focused = Focused {
    unit: "horizon-qualify-264-114079612-retained-split-v1.service",
    guard: "horizon-264-114079612-retained-split-protective-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114079612-retained-split-v1",
    first: 114_058_311,
    last: 114_079_612,
    kind: "epoch264-private-114079612-split-window",
    preflight_schema: "foundation-epoch264-114079612-retained-split-preflight-v1",
    state: "/var/lib/jetstreamer/horizon264-114079612-retained-split-v1",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH264_114079612_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH264_114079612_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    ..CHECKPOINT_264_RETAINED
};

pub(super) const CHECKPOINT_264_114079612_OOM_RETRY_FLAG: &str = "--checkpoint264-114079612-retained-oom-retry-quote";
pub(super) const CHECKPOINT_264_114079612_OOM_RETRY_GUARD: &str =
    "/var/lib/jetstreamer/horizon264-114079612-oom-guard-build-v1/output/guard";
pub(super) const CHECKPOINT_264_114079612_OOM_RETRY: Focused = Focused {
    unit: "horizon-qualify-264-114079612-retained-split-v2.service",
    guard: "horizon-264-114079612-retained-split-protective-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114079612-retained-split-v2",
    state: "/var/lib/jetstreamer/horizon264-114079612-retained-split-v2",
    preflight_sha: match option_env!("JETSTREAMER_EPOCH264_114079612_OOM_RETRY_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    profile_sha: match option_env!("JETSTREAMER_EPOCH264_114079612_OOM_RETRY_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    producer_memory: 416 << 30,
    ..CHECKPOINT_264_114079612
};

pub(super) const SCOPES: &[&Focused] = &[
    &CHECKPOINT_264,
    &CHECKPOINT_264_RETRY,
    &CHECKPOINT_264_LARGER,
    &CHECKPOINT_264_SCRATCH384,
    &CHECKPOINT_264_ADJACENT,
    &CHECKPOINT_264_RETAINED,
    &CHECKPOINT_264_114079612,
    &CHECKPOINT_264_114079612_OOM_RETRY,
    &HOURLY_212,
    &HOURLY_212_OVERLAP,
    &HOURLY_212_91607497,
    &HOURLY_212_91614338,
    &HOURLY_212_91621382,
    &HOURLY_212_91628579,
    &HOURLY_212_91635541,
    &HOURLY_212_91635541_RETRY,
    &HOURLY_224,
    &HOURLY_224_OVERLAP,
    &HOURLY_224_96804790,
    &HOURLY_224_96804790_RETRY,
    &HOURLY_224_96813270,
    &HOURLY_224_96821478,
    &HOURLY_231,
    &EXTENSION_231,
    &RETRY_EXTENSION_231,
    &FOLLOWING_231,
    &HOURLY_99834333_231,
    &HOURLY_99841973_231,
    &ADJACENT_99849803_231,
    &ADJACENT_RETRY_231,
    &ADJACENT_99857650_231,
    &ADJACENT_99865367_231,
    &ADJACENT_99873490_231,
    &ADJACENT_99881173_231,
    &RETAINED_99888826_231,
    &RETAINED_99888826_RETRY_231,
    &RETAINED_99896114_231,
    &RETAINED_99904088_231,
    &RETAINED_99911642_231,
    &RETAINED_99919374_231,
    &RETAINED_99919374_REPAIR_231,
    &RETAINED_99926737_231,
    &DIRECT_99926737_231,
    &RETAINED_99934488_231,
    &RETAINED_99941839_231,
    &RETAINED_99950049_231,
    &RETAINED_99958116_231,
    &RETAINED_99958116_RETRY_231,
    &GAP_230,
    &HOURLY_230,
    &SECOND_HOURLY_230,
    &FIRST_7871_230,
    &SUCCESSOR_REPLAY_230,
    &FOLLOWING_REPLAY_230,
    &FOLLOWING_99532078_230,
    &FOLLOWING_99540161_230,
    &FOLLOWING_99547701_230,
    &FOLLOWING_99556007_230,
    &RETAINED_99571829_230,
    &RETAINED_99579782_230,
    &RETAINED_99579782_RETRY_230,
    &ADJACENT_99587581_230,
    &ADJACENT_99595323_230,
    &ADJACENT_99603083_230,
    &ADJACENT_99610874_230,
    &TRACE_99610874_230,
    &REPAIR_99610874_230,
    &COLD_CURSOR_RETRY_99610874_230,
    &SCRATCH_RETRY_99610874_230,
    &SCRATCH_RETRY_V4_99610874_230,
    &RETAINED_99618434_230,
    &RETAINED_99625903_230,
    &RETAINED_DISK_230,
    &STANDALONE_DISK_229,
    &CAUSAL_DISK_229,
    &LATER_CAUSAL_DISK_229,
    &THIRD_CAUSAL_DISK_229,
    &FOURTH_CAUSAL_DISK_229,
    &RETAINED_DISK_229,
    &FIFTH_DISK_229,
    &SIXTH_DISK_229,
    &RETAINED_99001853_DISK_229,
    &POSTINCIDENT_99001853_DISK_229,
    &TRACE_DISK_229,
    &CORRECTED_DISK_230,
    &STANDALONE_114128536_264,
    &RETAINED_114149276_RETRY_264,
    &RETAINED_114149276_STARTUP3_264,
    &RETAINED_114156709_264,
    &RETAINED_114149276_264,
    &RETAINED_114141852_264,
    &STANDALONE_114135306_264,
    &STANDALONE_114121424_264,
    &RECOVERED_91642648_212,
    &RETAINED_91649763_212,
    &RETAINED_91656907_212,
    &RETAINED_91664048_212,
    &RETAINED_91685157_212,
    &RETAINED_91692166_212,
    &RETAINED_91692166_212_V2,
    &RETAINED_91677935_212,
    &RETAINED_91671049_212,
    &RETAINED_99689371_230,
    &RETAINED_99689371_RETRY_230,
    &RETAINED_99698428_230,
    &RETAINED_99681184_230,
    &STOCK_99673304_230,
    &STOCK_99665644_230,
    &STOCK_99657573_230,
    &STOCK_99649822_230,
    &STANDALONE_DISK_264,
    &RETRY_DISK_264,
    &STANDALONE_DISK_266,
    &RECORDER_DISK_266,
    &ADJACENT_RECORDER_266,
    &NEXT_RECORDER_266,
    &RETAINED_115155416_266,
    &RETAINED_115161723_266,
    &RETAINED_115167580_266,
    &RETAINED_115174703_266,
    &RETAINED_115150480_266,
    &RETAINED_115143762_266,
    &FOLLOWING_RECORDER_266,
    &STOCK_DISK_230,
    &RETAINED_DISK_264,
    &RETAINED_DISK_264_SUCCESSOR,
    &V1627_230,
    &ADJACENT_230,
    &NEXT_V1627_230,
    &RETRY_NEXT_V1627_230,
    &RESTORE_258,
    &RESTORE_260,
    &OVERLAP_266,
    &PREDECESSOR_266,
    &WINDOW_266,
    &SUCCESSOR_WINDOW_266,
    &FOLLOWING_WINDOW_266,
    &FOLLOWING_WINDOW_266_RETRY,
    &NEXT_HOURLY_266,
    &WINDOW_114961313,
    &WINDOW_114966869,
    &WINDOW_114971743,
    &WINDOW_114977106,
    &WINDOW_114982600,
    &WINDOW_114988960,
    &WINDOW_114995346,
    &BRIDGE_115002263,
    &EXTENSION_115008107,
    &EXTENSION_115013869,
    &EXTENSION_115021104,
    &EXTENSION_115028054,
    &EXTENSION_115034707,
    &EXTENSION_115040225,
    &EXTENSION_115046201,
    &EXTENSION_115052244,
    &EXTENSION_115057217,
    &EXTENSION_115063169,
    &ADJACENT_115069270,
    &RETAINED_115075012,
    &RETAINED_115080914,
    &RETAINED_115087500,
    &RETAINED_115093827,
    &RETAINED_115100605,
    &RETAINED_115107409,
    &RETRY_RETAINED_115107409,
    &RETAINED_115114663,
    &LOADER_296,
    &TRACE_296,
    &FEATURE_296,
    &CODEC_WINDOW_296,
    &ADJACENT_CODEC_296,
    &NEXT_CODEC_296,
    &CODEC_128129775_296,
    &CODEC_128136138_296,
    &CODEC_128143444_296,
    &CODEC_128157157_296,
    &CODEC_128164853_296,
    &CODEC_128179866_296,
    &HELD_128186873_296,
    &ADJACENT_128193392_296,
    &ADJACENT_128199943_296,
    &ADJACENT_128207919_296,
    &ADJACENT_128215124_296,
    &ADJACENT_128221989_296,
    &ADJACENT_128229757_296,
    &ADJACENT_128237150_296,
    &RETAINED_128245311_296,
    &RETAINED_128258593_296,
    &DIRECT_128273877_296,
    &DIRECT_128287189_296,
    &DIRECT_128301969_296,
    &DIRECT_128311552_296,
    &DIRECT_128311552_296_RETRY,
];

pub(super) fn codec_window_296_drained_sample(n: &mut Native, row: &Value) -> Result<Value> {
    let observed = &row["producer"];
    let (scope, schema) = match text(observed, "Id")? {
        unit if unit == CODEC_WINDOW_296.unit => (
            &CODEC_WINDOW_296,
            "foundation-epoch296-codec-window-terminal-v1",
        ),
        unit if unit == ADJACENT_CODEC_296.unit => (
            &ADJACENT_CODEC_296,
            "foundation-epoch296-128115710-adjacent-terminal-v1",
        ),
        unit if unit == NEXT_CODEC_296.unit => (
            &NEXT_CODEC_296,
            "foundation-epoch296-128122396-adjacent-terminal-v1",
        ),
        unit if unit == CODEC_128129775_296.unit => (
            &CODEC_128129775_296,
            "foundation-epoch296-128129775-adjacent-terminal-v1",
        ),
        unit if unit == CODEC_128136138_296.unit => (
            &CODEC_128136138_296,
            "foundation-epoch296-128136138-adjacent-terminal-v1",
        ),
        unit if unit == CODEC_128143444_296.unit => (
            &CODEC_128143444_296,
            "foundation-epoch296-128143444-adjacent-terminal-v1",
        ),
        unit if unit == CODEC_128157157_296.unit => (
            &CODEC_128157157_296,
            "foundation-epoch296-128157157-adjacent-terminal-v1",
        ),
        unit if unit == CODEC_128164853_296.unit => (
            &CODEC_128164853_296,
            "foundation-epoch296-128164853-adjacent-terminal-v1",
        ),
        unit if unit == CODEC_128179866_296.unit => (
            &CODEC_128179866_296,
            "foundation-epoch296-128179866-adjacent-terminal-v1",
        ),
        _ => anyhow::bail!("unexpected Foundation epoch 296 codec producer"),
    };
    let state = Path::new(scope.state);
    let terminal_path = state.join("terminal.json");
    let terminal_ref = Bound::new(&terminal_path, hash(&terminal_path)?);
    let terminal = terminal_ref.sealed()?;
    let launch = binding(&terminal["launch"])?;
    let profile_ref = Bound::new(state.join("profile.json"), scope.profile_sha);
    let profile = profile_ref.sealed()?;
    ensure!(
        launch.path == state.join("cadence-registration.json"),
        "epoch 296 codec terminal points outside the admitted scope"
    );
    let registration = launch.sealed()?;
    if scope.is_codec_window_296() && scope.unit != CODEC_WINDOW_296.unit {
        let predecessor_schema = if scope.unit != ADJACENT_CODEC_296.unit {
            "foundation-epoch296-adjacent-private-verification-completion-v1"
        } else {
            "foundation-epoch296-codec-window-verification-completion-v1"
        };
        let predecessor = binding(&profile["predecessor_verification"])?;
        let verified = predecessor.sealed()?;
        ensure!(
            terminal["predecessor_verification"] == json!(predecessor)
                && verified["schema"] == predecessor_schema
                && verified["publication_authorized"] == false,
            "epoch 296 adjacent replay lost its qualified predecessor"
        );
    }
    let invocation = text(observed, "InvocationID")?;
    let success = &terminal["manager_success"];
    ensure!(
        row["epoch"] == scope.epoch
            && row["phase"] == "diagnostic-qualification"
            && row["ordinary_replay_claim"] == false
            && observed["Id"] == scope.unit
            && observed["ControlGroup"] == format!("/system.slice/{}", scope.unit)
            && registration["unit"] == scope.unit
            && registration["kind"] == scope.kind
            && registration["profile"] == json!(profile_ref)
            && registration["invocation_id"] == invocation
            && registration["main_pid"] == text(observed, "MainPID")?.parse::<u64>()?
            && terminal["schema"] == schema
            && terminal["state"] == "checkpoint-verified"
            && terminal["epoch"] == scope.epoch
            && terminal["checkpoint"] == profile["terminal_checkpoint"]
            && terminal["checkpoint"]["slot"] == scope.last
            && terminal["worker"] == registration["worker"]
            && terminal["invocation_id"] == invocation
            && terminal["guard_drained"] == true
            && terminal["canonical_epoch_publication_authorized"] == false
            && success["_PID"] == "1"
            && success["_UID"] == "0"
            && success["UNIT"] == scope.unit
            && success["INVOCATION_ID"] == invocation
            && success["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448",
        "epoch 296 codec window terminal does not match the sampled private producer"
    );
    drained(n, scope.unit, scope.guard, invocation)?;
    Ok(json!({"terminal":terminal_ref, "launch":launch, "sampled_owner":observed}))
}

pub(super) fn feature_296_terminal(n: &mut Native) -> Result<(Bound, Bound)> {
    let scope = &FEATURE_296;
    let state = Path::new(scope.state);
    let terminal_path = state.join("terminal.json");
    ensure!(
        terminal_path.try_exists()?,
        "epoch 296 full replay requires the corrected worker's verified checkpoint and drained guard"
    );
    let checkpoint = Bound::new(&terminal_path, hash(&terminal_path)?);
    let terminal = checkpoint.sealed()?;
    let launch_path = state.join("cadence-registration.json");
    let launch_ref = Bound::new(&launch_path, hash(&launch_path)?);
    let launch = launch_ref.sealed()?;
    let profile_ref = Bound::new(state.join("profile.json"), scope.profile_sha);
    let profile = profile_ref.sealed()?;
    let worker = binding(&profile["worker"])?;
    let worker_directory = worker
        .path
        .parent()
        .context("epoch 296 sealed worker directory")?;
    let build = binding(&profile["worker_build"])?.sealed()?;
    let deployment = binding(&profile["worker_deployment"])?.sealed()?;
    let invocation = text(&launch, "invocation_id")?;
    ensure!(
        terminal["schema"] == "foundation-epoch296-feature-account-terminal-v1"
            && terminal["epoch"] == scope.epoch
            && terminal["state"] == "checkpoint-verified"
            && terminal["invocation_id"] == invocation
            && terminal["guard_drained"] == true
            && terminal["canonical_epoch_publication_authorized"] == false
            && terminal["checkpoint"] == profile["terminal_checkpoint"]
            && terminal["checkpoint"]["slot"] == scope.last
            && terminal["launch"] == json!(launch_ref)
            && terminal["worker"] == json!(worker)
            && launch["profile"] == json!(profile_ref)
            && launch["worker"] == json!(worker)
            && launch["kind"] == scope.kind
            && launch["unit"] == scope.unit
            && build["exit_status"] == 0
            && build["canonical_feature_accounts_regression_passed"] == true
            && build["artifact"]["sha256"] == worker.sha256
            && deployment["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
            && worker
                .path
                .file_name()
                .is_some_and(|name| name == "jetstreamer-historical-worker-v1-8-11")
            && deployment["destination"] == json!(worker_directory)
            && deployment["members"]
                .as_array()
                .is_some_and(|members| members.iter().any(|member| {
                    member["name"] == "jetstreamer-historical-worker-v1-8-11"
                        && member["sha256"] == worker.sha256
                        && member["mode"] == "0555"
                })),
        "epoch 296 terminal qualification differs from the sealed corrected worker"
    );
    worker.artifact()?;
    feature_296_drained(n, invocation)?;
    Ok((worker, checkpoint))
}

pub(super) fn feature_296_drained(n: &mut Native, invocation: &str) -> Result<()> {
    drained(n, FEATURE_296.unit, FEATURE_296.guard, invocation)
}

pub(super) fn drained(n: &mut Native, producer: &str, guard: &str, invocation: &str) -> Result<()> {
    let timer = n.show_fields(&format!("{guard}.timer"), "ActiveState,Job")?;
    ensure!(
        timer["ActiveState"] == "inactive" && timer["Job"] == "",
        "{guard} timer is still active"
    );
    for unit in [producer.to_owned(), format!("{guard}.service")] {
        let row = n.show_fields(
            &unit,
            "ActiveState,InvocationID,MainPID,ControlPID,ControlGroup,Job,Result",
        )?;
        ensure!(
            matches!(row["ActiveState"].as_str(), Some("inactive" | "failed"))
                && row["MainPID"] == "0"
                && row["ControlPID"] == "0"
                && row["ControlGroup"] == ""
                && row["Job"] == ""
                && !Path::new("/sys/fs/cgroup/system.slice")
                    .join(&unit)
                    .exists(),
            "owner {unit} has not drained"
        );
        if unit == producer {
            ensure!(
                row["ActiveState"] == "inactive"
                    && row["Result"] == "success"
                    && (row["InvocationID"] == "" || row["InvocationID"] == invocation),
                "{producer} terminal invocation changed"
            );
        }
    }
    Ok(())
}

pub(super) fn first_hourly_live_control(n: &mut Native, hourly: &FirstHourly) -> Result<(Value, u64, u64)> {
    let owner = n.show_fields(hourly.terminal_unit, OWNER_FIELDS)?;
    let pid = text(&owner, "MainPID")?.parse::<u64>()?;
    let ticks = process_ticks(pid)?;
    let state = Path::new(hourly.replay.state);
    let path = state.join("terminal-watcher.json");
    let proof = Bound::new(&path, hash(&path)?).sealed()?;
    let launch = binding(&proof["registration"])?;
    let registration = launch.sealed()?;
    let artifact = binding(&proof["artifact"])?;
    artifact.artifact()?;
    let image = fs::metadata(&artifact.path)?;
    let running = fs::metadata(format!("/proc/{pid}/exe"))?;
    let argv = format!(
        "{}\0{}\0{}\0",
        artifact.path.display(), hourly.monitor_command, launch.sha256
    );
    ensure!(
        proof["schema"] == format!("foundation-epoch{}-hourly-terminal-watcher-v1", hourly.replay.epoch)
            && proof["unit"] == hourly.terminal_unit
            && proof["publication_authorized"] == false
            && proof["watcher"]["InvocationID"] == owner["InvocationID"]
            && proof["watcher"]["MainPID"] == owner["MainPID"]
            && launch.path == state.join("cadence-registration.json")
            && registration["schema"] == "jetstreamer-historical-performance-launch-receipt-v1"
            && registration["unit"] == hourly.replay.unit
            && registration["profile"] == json!(hourly.replay.profile())
            && owner["AllowedCPUs"] == hourly.terminal_cpu.to_string()
            && (running.dev(), running.ino()) == (image.dev(), image.ino())
            && fs::read(format!("/proc/{pid}/cmdline"))? == argv.as_bytes(),
        "first-hourly replay terminal watcher command, booking or producer registration changed"
    );
    let memory = live::finite_owner(
        &owner, hourly.terminal_unit, text(&owner, "InvocationID")?, hourly.replay.control_memory(),
    )?;
    Ok((owner, memory, ticks))
}

fn verify_epoch212_overlap_predecessor(receipt: &Value, profile: &Value) -> Result<bool> {
    let prior = Bound::new(
        "/var/lib/jetstreamer/horizon212-hourly-91593602-runtime-v1/terminal.json",
        "a516e0171c710c4de1bf7f5720fcdb68618e8c48e295f04d69452d953ed1b01f",
    );
    let drain = Bound::new(
        "/var/lib/jetstreamer/horizon212-hourly-91593602-runtime-v1/verification-run-v1/drain.json",
        "c2ed2efdf1b29c87959b52c56644a8837eb11e1ef2bab33638c7e40aef9cff61",
    );
    let source = binding(&receipt["successor_source"])?;
    let token = binding(&receipt["token_access"])?.sealed()?;
    let terminal = prior.sealed()?;
    let closed = drain.sealed()?;
    let verified = binding(&closed["completion"])?.sealed()?;
    Ok(receipt["predecessor_terminal"] == json!(prior)
        && receipt["predecessor_terminal"] == profile["predecessor_terminal"]
        && receipt["predecessor_verification_drain"] == json!(drain)
        && receipt["predecessor_verification_drain"] == profile["predecessor_verification_drain"]
        && receipt["successor_source"] == profile["successor_source"]
        && source.sha256 == "616e7a6630484029ebad1d7b0fd8daefda9f590c91fa7b97ac84c1b8996e40d9"
        && token["same_hook_reached_projected_token"] == true
        && token["worker_execution"] == false
        && closed["terminal"] == json!(prior)
        && closed["physically_drained"] == true
        && terminal["state"] == "checkpoint-verified"
        && terminal["last_slot"] == 91_593_602
        && terminal["producer_drained"] == true
        && terminal["guard_drained"] == true
        && verified["terminal"] == json!(prior)
        && verified["full_poh_verified"] == true
        && verified["publication_authorized"] == false
        && verified["positions"] == 9_603
        && verified["blocks"] == 8_274
        && verified["archive"] == terminal["private_output"]["archive"])
}

fn verify_epoch212_91607497_predecessor(receipt: &Value, profile: &Value) -> Result<bool> {
    let previous = Bound::new(
        "/var/lib/jetstreamer/horizon212-hourly-91600651-runtime-v1/terminal.json",
        "fd3e75ca00554081b738aae110c7ce97e2012744db4e39f82ef37446e5d03917",
    );
    let full_poh = Bound::new(
        "/var/lib/jetstreamer/horizon212-hourly-91600651-runtime-v1/verification-run-v1/completion.json",
        "10733d58c902e12d0d33758165dd8a7c5051b486bec0a655f8ddd0d7c41a627a",
    );
    let terminal = previous.sealed()?;
    let independent = full_poh.sealed()?;
    let source_ref = binding(&receipt["successor_source"])?;
    let source = Bound::new(
        "/var/lib/jetstreamer/horizon212-hourly-91607497-runtime-v1/successor-source.json",
        &source_ref.sha256,
    ).sealed()?;
    let witness_ref = binding(&receipt["predecessor_verification_drain"])?;
    let witness = witness_ref.sealed()?;
    let verified_boundary = binding(&witness["result"])?.sealed()?;
    let token = binding(&receipt["token_access"])?.sealed()?;
    let inert = binding(&receipt["inert_startup"])?.sealed()?;
    Ok(source_ref.sha256 == "51804c0217957a037a52e87cf01f00e66a9fb5060901e8d9adf68f732a6c16f0"
        && witness_ref.sha256 == "3bab17aa7565236c83c3180fb7dd464886493a4480d6f5161d70a3381e2d2922"
        && receipt["successor_source"] == profile["successor_source"]
        && receipt["predecessor_verification_drain"] == profile["predecessor_verification_drain"]
        && receipt["predecessor_verification_drain"] == source["overlap_witness"]
        && receipt["predecessor_full_poh"] == json!(full_poh)
        && receipt["predecessor_terminal"] == json!(previous)
        && receipt["predecessor_terminal"] == profile["predecessor_terminal"]
        && receipt["predecessor_terminal"] == source["prior_terminal"]
        && source["first_slot"] == 91_600_652 && source["last_slot"] == 91_607_497
        && source["positions"] == 6_846 && source["blocks"] == 5_900
        && terminal["state"] == "checkpoint-verified" && terminal["last_slot"] == 91_600_651
        && terminal["producer_drained"] == true && terminal["guard_drained"] == true
        && independent["terminal"] == json!(previous)
        && independent["producer_invocation"] == terminal["invocation_id"]
        && independent["archive"] == terminal["private_output"]["archive"]
        && independent["full_poh_verified"] == true
        && independent["positions"] == 16_652 && independent["blocks"] == 14_274
        && independent["publication_authorized"] == false
        && witness["cross_account_boundary_witness_passed"] == true
        && witness["strict_overlap_accepted"] == false
        && witness["manager"]["ActiveState"] == "inactive"
        && witness["manager"]["ControlGroup"] == ""
        && verified_boundary["successor"] == json!(previous)
        && verified_boundary["successor_archive"] == independent["archive"]
        && verified_boundary["overlap_accepted"] == false
        && verified_boundary["boundary_account_histories"]["slot"] == 91_584_001
        && verified_boundary["boundary_account_histories"]["retained_order_preserved_for_assembly"] == true
        && verified_boundary["positions"] == 9_603
        && token["same_hook_reached_projected_token"] == true
        && token["worker_execution"] == false
        && receipt["inert_startup"] == profile["inert_startup"]
        && inert["passed"] == true && inert["worker_started"] == false
        && inert["replay_admitted"] == false)
}

fn verify_epoch212_91614338_predecessor(receipt: &Value, profile: &Value) -> Result<bool> {
    let previous = Bound::new(
        "/var/lib/jetstreamer/horizon212-hourly-91607497-runtime-v1/terminal.json",
        "745c564024f4f84a34a8019094c609302a407aa9684bf755cd8f70818f7c6390",
    );
    let full_poh = Bound::new(
        "/var/lib/jetstreamer/horizon212-hourly-91607497-runtime-v1/verification-run-v1/completion.json",
        "132ff69809a554e3062cb8fb15122e43244832ffe572febe718d206247a94eac",
    );
    let terminal = previous.sealed()?;
    let independent = full_poh.sealed()?;
    let source_ref = binding(&receipt["successor_source"])?;
    let source = Bound::new(
        "/var/lib/jetstreamer/horizon212-hourly-91614338-runtime-v1/successor-source.json",
        &source_ref.sha256,
    ).sealed()?;
    let witness_ref = binding(&receipt["predecessor_verification_drain"])?;
    let witness = Bound::new(
        "/var/lib/jetstreamer/horizon212-hourly-91607497-runtime-v1/overlap-boundary-witness-v1/completion.json",
        &witness_ref.sha256,
    ).sealed()?;
    let boundary = binding(&witness["result"])?.sealed()?;
    let token = binding(&receipt["token_access"])?.sealed()?;
    let inert = binding(&receipt["inert_startup"])?.sealed()?;
    let checkpoint = &terminal["private_output"]["terminal_checkpoint"];
    Ok(source["source_preparation"]["sha256"] == "7c8ad6e628e1a1aef9993f8ee9dca295455cb06bc5b7cc570f5a0d5f20a6d96e"
        && receipt["successor_source"] == profile["successor_source"]
        && receipt["predecessor_terminal"] == profile["predecessor_terminal"]
        && receipt["predecessor_terminal"] == json!(previous)
        && receipt["predecessor_terminal"] == source["prior_terminal"]
        && receipt["predecessor_full_poh"] == json!(full_poh)
        && receipt["predecessor_full_poh"] == source["prior_full_poh"]
        && receipt["predecessor_verification_drain"] == profile["predecessor_verification_drain"]
        && receipt["predecessor_verification_drain"] == source["overlap_witness"]
        && source["prior_terminal_pending"] == false && source["publication_authorized"] == false
        && source["first_slot"] == 91_607_498 && source["last_slot"] == 91_614_338
        && source["positions"] == 6_841 && source["blocks"] == 5_900
        && source["prior_blockhash"] == checkpoint["last_blockhash"]
        && source["bootstrap"]["accounts_hash"] == checkpoint["accounts_hash"]
        && source["terminal"]["accounts_hash"] == "D3takasqK8XnJ8GMLb9cTETarPhUjFchocGmdRfrEM44"
        && source["terminal_blockhash"] == "8ZcSftjQo62Cm4vSgtrkkBYB36gCnC6ocJydthTNvpaM"
        && terminal["state"] == "checkpoint-verified" && terminal["last_slot"] == 91_607_497
        && terminal["producer_drained"] == true && terminal["guard_drained"] == true
        && independent["terminal"] == json!(previous)
        && independent["producer_invocation"] == terminal["invocation_id"]
        && independent["archive"] == terminal["private_output"]["archive"]
        && independent["full_poh_verified"] == true
        && independent["positions"] == 23_498 && independent["blocks"] == 20_174
        && independent["publication_authorized"] == false
        && witness["schema"] == "foundation-epoch212-91607497-retained-boundary-witness-completion-v1"
        && witness["cross_account_boundary_witness_passed"] == true
        && witness["strict_overlap_accepted"] == false && witness["publication_authorized"] == false
        && witness["manager"]["ActiveState"] == "inactive"
        && witness["manager"]["ControlGroup"] == ""
        && boundary["successor"] == json!(previous)
        && boundary["successor_archive"] == independent["archive"]
        && boundary["strict_overlap_accepted"] == false
        && boundary["boundary_account_histories"]["slot"] == 91_584_001
        && boundary["boundary_account_histories"]["strict_mismatch"]["sha256"]
            == "c66ca21489063689b437c684e78e5de83f1ccda73396756a3e82e3f8d395cc0a"
        && boundary["boundary_account_histories"]["retained_order_preserved_for_assembly"] == true
        && boundary["positions"] == 16_652
        && token["same_hook_reached_projected_token"] == true && token["worker_execution"] == false
        && receipt["inert_startup"] == profile["inert_startup"]
        && inert["passed"] == true && inert["worker_started"] == false
        && inert["replay_admitted"] == false)
}

fn verify_epoch212_91621382_predecessor(receipt: &Value, profile: &Value) -> Result<bool> {
    let prior = binding(&receipt["predecessor_terminal"])?;
    let poh = binding(&receipt["predecessor_full_poh"])?;
    let comparison = binding(&receipt["predecessor_verification_drain"])?;
    let source_ref = binding(&receipt["successor_source"])?;
    let current = Path::new(HOURLY_212_91621382.state);
    let previous = Path::new(HOURLY_212_91614338.state);
    ensure!(
        prior.path == previous.join("terminal.json")
            && poh.path == previous.join("verification-run-v1/completion.json")
            && comparison.path == previous.join("overlap-boundary-parallel-v1/completion.json")
            && source_ref.path == current.join("successor-source.json"),
        "foreign epoch 212 predecessor or successor proof"
    );
    let terminal = prior.sealed()?;
    let independent = poh.sealed()?;
    let closed = comparison.sealed()?;
    let result_ref = binding(&closed["result"])?;
    let result = result_ref.sealed()?;
    let mismatch = binding(&closed["strict_mismatch"])?;
    let history = &result["boundary_account_histories"];
    let source = source_ref.sealed()?;
    let token = binding(&receipt["token_access"])?.sealed()?;
    let inert = binding(&receipt["inert_startup"])?.sealed()?;
    let checkpoint = &terminal["private_output"]["terminal_checkpoint"];
    Ok(source["source_preparation"]["sha256"] == "243b5334c3e2b3ef7232eba9f808a068deab83457f11198578a50a446f7dce3a"
        && receipt["successor_source"] == profile["successor_source"]
        && receipt["predecessor_terminal"] == profile["predecessor_terminal"]
        && receipt["predecessor_terminal"] == source["prior_terminal"]
        && receipt["predecessor_full_poh"] == source["prior_full_poh"]
        && receipt["predecessor_verification_drain"] == profile["predecessor_verification_drain"]
        && receipt["predecessor_verification_drain"] == source["overlap_witness"]
        && source["prior_terminal_pending"] == false && source["publication_authorized"] == false
        && source["first_slot"] == 91_614_339 && source["last_slot"] == 91_621_382
        && source["positions"] == 7_044 && source["blocks"] == 6_000
        && source["prior_blockhash"] == checkpoint["last_blockhash"]
        && source["bootstrap"]["accounts_hash"] == checkpoint["accounts_hash"]
        && source["terminal"]["accounts_hash"] == "7P9c7duvCEGnBu2AhsKeoXjU35UHHpupkHVJm6hjNBhc"
        && source["terminal_blockhash"] == "7nvUuPM6s62kaFpMoNbkWvnc24Tk9KwD2btCYJEMe486"
        && terminal["state"] == "checkpoint-verified" && terminal["last_slot"] == 91_614_338
        && terminal["producer_drained"] == true && terminal["guard_drained"] == true
        && terminal["publication_authorized"] == false
        && independent["terminal"] == json!(prior)
        && independent["producer_invocation"] == terminal["invocation_id"]
        && independent["archive"] == terminal["private_output"]["archive"]
        && independent["full_poh_verified"] == true
        && independent["positions"] == 30_339 && independent["blocks"] == 26_074
        && independent["publication_authorized"] == false
        && closed["schema"] == "foundation-epoch212-91614338-retained-boundary-witness-completion-v1"
        && closed["cross_account_boundary_witness_passed"] == true
        && closed["strict_overlap_accepted"] == false
        && closed["unit"] == "qa-foundation-212-91614338-boundary-witness-v1.service"
        && closed["invocation_id"] == "4b71373fe00641f2869ad47bd51f1463"
        && closed["successor"] == json!(prior) && closed["successor_full_poh"] == json!(poh)
        && result_ref.path == previous.join("overlap-boundary-parallel-v1/result.json")
        && mismatch.path == previous.join("overlap-comparison-parallel-v1/mismatch.json")
        && mismatch.sha256 == "c6e8011425e642e17f14e66870dff440bb4fb5a3cd788a6e6416f0ccaa8084f9"
        && history["strict_mismatch"] == json!(mismatch)
        && history["slot"] == 91_584_001
        && history["sha256"] == "c8c3c49386ac9f968b98f149b2aafd7aeed30b931ea1ffed182f3c41a99d499a"
        && history["retained_order_preserved_for_assembly"] == true
        && result["normalized_sha256"] == "4f4b65f5fc5b48f53dc7cbeaafe8ce76d2f67ebf96e188a642423e20e6abe18a"
        && closed["manager"]["ActiveState"] == "inactive" && closed["manager"]["Result"] == "success"
        && closed["manager"]["ControlGroup"] == "" && closed["manager"]["MainPID"] == "0"
        && closed["manager"]["ExecMainStatus"] == "0" && closed["publication_authorized"] == false
        && result["schema"] == "foundation-epoch212-91614338-private-boundary-witness-v1"
        && result["strict_overlap_accepted"] == false
        && result["successor_invocation"] == terminal["invocation_id"]
        && result["successor"] == json!(prior) && result["successor_archive"] == independent["archive"]
        && result["positions"] == 23_498 && result["publication_authorized"] == false
        && token["same_hook_reached_projected_token"] == true && token["worker_execution"] == false
        && receipt["inert_startup"] == profile["inert_startup"]
        && inert["passed"] == true && inert["worker_started"] == false && inert["replay_admitted"] == false)
}

/// Reconstruct the retained epoch 212 worker's booked guard floor.
fn retained_212_guard_floor(quote: &Value, fit_receipt: &Value) -> Option<u64> {
    let booked = quote["focused_212_quote"]["minimum_free_bytes"].as_u64()?;
    let supplemental = fit_receipt["fit"]["additional_support_disk_bytes"].as_u64()?;
    booked.checked_add(supplemental)
}

#[test]
fn retained_212_guard_floor_binds_the_focused_quote_and_support() {
    let quote = json!({
        "capacity": {"guard_floor_bytes": 95_417_094_144_u64},
        "focused_212_quote": {"minimum_free_bytes": 733_120_180_224_u64},
    });
    let receipt = json!({"fit": {"additional_support_disk_bytes": 201_326_592}});
    assert_eq!(retained_212_guard_floor(&quote, &receipt), Some(733_321_506_816));
    assert_eq!(retained_212_guard_floor(&quote, &json!({})), None);
    let overflow = json!({"fit": {"additional_support_disk_bytes": u64::MAX}});
    assert_eq!(retained_212_guard_floor(&quote, &overflow), None);
}

fn verify_epoch212_91635541_source(scope: &Focused, receipt: &Value, profile: &Value) -> Result<bool> {
    let state = Path::new(scope.state);
    let root = Path::new(scope.root);
    let source_ref = Bound::new(
        state.join("source-qualification.json"),
        "bbab0729f47fc293b9de0796b93f4a7d9b4170fa46cebb4a75e58b70d15203b6",
    );
    let source = source_ref.sealed()?;
    let previous = binding(&source["predecessor_terminal"])?;
    let terminal = previous.sealed()?;
    let poh = binding(&source["predecessor_poh"])?.sealed()?;
    let witness = binding(&source["event_order_witness"])?.sealed()?;
    let build_ref = Bound::new(
        "/var/lib/jetstreamer/horizon212-91635541-corrected-node-build-v3/verified-drain.json",
        "d177092ab6557d27a5ee941d1948a07f41b55a7a74090b11aeb471e5b8cf4b63",
    );
    let build = build_ref.sealed()?;
    let token = binding(&receipt["token_access"])?.sealed()?;
    let inert = binding(&receipt["inert_startup"])?.sealed()?;
    let inputs = profile["readonly_bindings"].as_array().context("epoch 212 inputs")?;
    let warmup = Path::new(HOURLY_212_91628579.root).join(
        "output/compact-indexes/211/epoch-211-bafyreidlewpqlirgxyoh5i7myjiek5uzg7rg4x5xmjtqcmbyihzvxakj6m-mainnet-slot-to-cid.index",
    );
    let mut projections = Vec::with_capacity(5);
    for input in &inputs[..3] {
        projections.push(format!("{}:{}", text(input, "source")?, text(input, "target")?));
    }
    for (index, name, from, digest) in [
        (3, "slot-index-211", warmup.as_path(), "d1dabb46ce2c8852ad4d3fcff18b483b22c62f6b4655a87bfb4388987f448ecf"),
        (4, "slot-index-212", Path::new(text(&source["compact_slot_index"], "path")?), text(&source["compact_slot_index"], "sha256")?),
        (5, "cid-index-212", Path::new(text(&source["keeper_cid_index"], "path")?), text(&source["keeper_cid_index"], "sha256")?),
    ] {
        let input = &inputs[index];
        let from_dir = from.parent().context("epoch 212 index source directory")?;
        let target_dir = root.join("output/compact-indexes").join(from_dir.file_name().context("epoch 212 index epoch")?);
        ensure!(
            input["name"] == name && input["source"] == json!(from) && input["sha256"] == digest
                && input["target"] == json!(target_dir.join(from.file_name().context("epoch 212 index name")?)),
            "epoch 212 compact cache binding changed: {name}"
        );
        if index < 5 {
            projections.push(format!("{}:{}", from_dir.display(), target_dir.display()));
        }
    }
    let retry_proven = if scope.unit == HOURLY_212_91635541_RETRY.unit {
        let affinity_ref = Bound::new(
            "/var/lib/jetstreamer/horizon212-91635541-four-cpu-retry-preparation-v1/four-cpu-worker-qualified.json",
            "792730d73a7920ccab1b9db103c28aa417e035a955e6ae4cfb0cdf63ff0c018f",
        );
        let affinity = affinity_ref.sealed()?;
        let failed_ref = binding(&affinity["failed_invocation"])?;
        let failed = failed_ref.sealed()?;
        let failed_invocation = text(&failed["producer"], "InvocationID")?;
        ensure!(
            receipt["retry_worker_qualification"] == json!(affinity_ref)
                && profile["retry_worker_qualification"] == json!(affinity_ref)
                && receipt["previous_failed_invocation"] == json!(failed_ref)
                && profile["previous_failed_invocation"] == json!(failed_ref)
                && affinity["worker"] == profile["worker"] && affinity["genesis"] == profile["genesis"]
                && affinity["logical_cpus"] == 4 && affinity["historical_poh_threads"] == 4
                && affinity["old_setting_rejected"] == true
                && affinity["corrected_setting_reached_snapshot_gate"] == true
                && affinity["cgroup_drained"] == true && affinity["bank_replay_started"] == false
                && hex(failed_invocation, 32) && failed["producer_drained"] == true
                && failed["guard_drained"] == true && failed["first_protected_progress"] == false
                && profile["environment"]["JETSTREAMER_HISTORICAL_POH_THREADS"] == "4"
                && profile["properties"]["AllowedCPUs"] == scope.cpus,
            "epoch 212 retry affinity or first-attempt drain changed",
        );
        true
    } else {
        profile["environment"]["JETSTREAMER_HISTORICAL_POH_THREADS"] == "8"
    };
    Ok(retry_proven
        && profile["source"] == json!(source_ref)
        && receipt["node_build_drain"] == profile["node_build_drain"]
        && profile["node_build_drain"] == json!(build_ref)
        && build["artifact"] == profile["node"] && build["replay_admitted"] == false
        && profile["bootstrap"] == source["retained_bootstrap"]
        && profile["worker"] == source["worker"]
        && profile["genesis"] == source["genesis"]
        && profile["epoch_hashes"]["sha256"] == source["retained_checkpoint_file"]["sha256"]
        && receipt["predecessor_terminal"] == source["predecessor_terminal"]
        && receipt["predecessor_full_poh"] == source["predecessor_poh"]
        && receipt["boundary_witness"] == source["event_order_witness"]
        && terminal["state"] == "checkpoint-verified" && terminal["last_slot"] == 91_628_579
        && terminal["guard_drained"] == true && terminal["producer_drained"] == true
        && terminal["private_output"]["archive"] == source["predecessor_archive"]
        && poh["terminal"] == json!(previous) && poh["archive"] == source["predecessor_archive"]
        && poh["full_poh_verified"] == true && poh["positions"] == 44_580 && poh["blocks"] == 38_374
        && witness["boundary_account_history_verified"] == true && witness["strict_overlap_accepted"] == false
        && source["preserve_predecessor_event_order"] == true && source["strict_overlap_accepted"] == false
        && receipt["inert_startup"] == profile["inert_startup"] && inert["namespace"] == receipt["namespace"]
        && inert["passed"] == true && inert["worker_started"] == false && inert["replay_admitted"] == false
        && receipt["token_access"] == profile["token_access"] && token["same_hook_reached_projected_token"] == true
        && token["worker_execution"] == false && token["cgroup_drained"] == true
        && profile["index_readonly_bindings"] == json!(&projections[3..])
        && profile["properties"]["BindReadOnlyPaths"] == projections.join(" "))
}

fn hourly_212_namespace_proven(unit: &str, namespace: &Value) -> bool {
    let corrected = corrected_212(unit);
    let fixture = if corrected || unit == HOURLY_212_91628579.unit {
        let fixture = &namespace["namespace"];
        let manager = &namespace["manager"];
        if namespace["schema"] != "foundation-epoch212-hourly-namespace-drain-v1"
            || namespace["worker_started"] != false
            || !namespace["fixture_invocation"].as_str().is_some_and(|id| hex(id, 32))
            || fixture["invocation_id"] != namespace["fixture_invocation"]
            || fixture["uid"] != 1000
            || manager["ActiveState"] != "inactive"
            || manager["Result"] != "success"
            || manager["ExecMainStatus"] != "0"
            || manager["MainPID"] != "0"
            || manager["ControlGroup"] != ""
        {
            return false;
        }
        fixture
    } else {
        namespace
    };
    let expected = if corrected {
        json!(["bootstrap", "checkpoints", "genesis", "slot-index-211", "slot-index-212", "cid-index-212"])
    } else {
        json!(["bootstrap", "checkpoints", "genesis"])
    };
    namespace["cgroup_drained"] == true
        && namespace["publication_authorized"] == false
        && fixture["schema"] == "foundation-epoch212-hourly-namespace-fixture-v1"
        && fixture["readonly_bindings"] == expected
        && fixture["scratch_write_read_unlink"] == true
        && fixture["replay_started"] == false
        && fixture["publication_authorized"] == false
}

#[test]
fn hourly_212_91628579_namespace_requires_drained_wrapper_and_matching_fixture() {
    let invocation = "0".repeat(32);
    let mut receipt = json!({
        "schema": "foundation-epoch212-hourly-namespace-drain-v1",
        "fixture_invocation": invocation,
        "cgroup_drained": true,
        "worker_started": false,
        "publication_authorized": false,
        "manager": {
            "ActiveState": "inactive", "Result": "success", "ExecMainStatus": "0",
            "MainPID": "0", "ControlGroup": ""
        },
        "namespace": {
            "schema": "foundation-epoch212-hourly-namespace-fixture-v1",
            "invocation_id": invocation,
            "readonly_bindings": ["bootstrap", "checkpoints", "genesis"],
            "scratch_write_read_unlink": true,
            "replay_started": false,
            "publication_authorized": false,
            "uid": 1000
        }
    });
    let unit = HOURLY_212_91628579.unit;
    assert!(hourly_212_namespace_proven(unit, &receipt));
    assert!(!hourly_212_namespace_proven(HOURLY_212_91621382.unit, &receipt));
    let mut legacy_fixture = receipt["namespace"].clone();
    legacy_fixture["cgroup_drained"] = json!(true);
    assert!(hourly_212_namespace_proven(HOURLY_212_91621382.unit, &legacy_fixture));
    assert!(!hourly_212_namespace_proven(unit, &legacy_fixture));
    receipt["manager"]["MainPID"] = json!("42");
    assert!(!hourly_212_namespace_proven(unit, &receipt));
    receipt["manager"]["MainPID"] = json!("0");
    receipt["namespace"]["invocation_id"] = json!("1".repeat(32));
    assert!(!hourly_212_namespace_proven(unit, &receipt));
}

fn verify_epoch212_91628579_predecessor(receipt: &Value, profile: &Value) -> Result<bool> {
    let preparation = Bound::new(
        "/var/lib/jetstreamer/horizon212-91628579-retained-preparation-v1/preparation.json",
        "2930e442e570968840c59408c8d62064bf3b723c64be94d9b0f2154bc5bb3e41",
    );
    let prepared = preparation.sealed()?;
    let prior = binding(&prepared["prior_terminal"])?;
    let poh = binding(&prepared["prior_full_poh"])?;
    let previous = Path::new(HOURLY_212_91621382.state);
    let current = Path::new(HOURLY_212_91628579.state);
    let comparison = binding(&receipt["predecessor_verification_drain"])?;
    let source_ref = binding(&receipt["successor_source"])?;
    let strict = previous.join("overlap-comparison-parallel-v1");
    let witness = previous.join("overlap-boundary-parallel-v1");
    let strict_match = comparison.path == strict.join("completion.json");
    ensure!(
        prior.path == previous.join("terminal.json")
            && poh.path == previous.join("verification-run-v1/completion.json")
            && (strict_match || comparison.path == witness.join("completion.json"))
            && source_ref.path == current.join("successor-source.json"),
        "foreign epoch 212 slot 91628579 source or predecessor proof"
    );
    let terminal = prior.sealed()?;
    let independent = poh.sealed()?;
    let closed = comparison.sealed()?;
    let result_ref = binding(&closed["result"])?;
    let result = result_ref.sealed()?;
    let source = source_ref.sealed()?;
    let token = binding(&receipt["token_access"])?.sealed()?;
    let inert = binding(&receipt["inert_startup"])?.sealed()?;
    let previous_comparison_anchor = Bound::new(
        Path::new(HOURLY_212_91614338.state).join("terminal.json"),
        "489e9378576b51ccd5a8090ed8a3ba7a5232f5f1e983cfbcf5c90d212c56527a",
    );
    let overlap_accepted = if strict_match {
        result_ref.path == strict.join("result.json")
            && closed["schema"] == "foundation-epoch212-91621382-retained-overlap-completion-v1"
            && closed["strict_overlap_accepted"] == true
            && result["schema"] == "foundation-epoch212-91621382-private-overlap-v1"
            && result["boundary_account_histories"].is_null()
    } else {
        let mismatch = binding(&closed["strict_mismatch"])?;
        let rejected = mismatch.sealed()?;
        let history = &result["boundary_account_histories"];
        result_ref.path == witness.join("result.json")
            && closed["schema"] == "foundation-epoch212-91621382-retained-boundary-witness-completion-v1"
            && closed["cross_account_boundary_witness_passed"] == true
            && closed["strict_overlap_accepted"] == false
            && result["schema"] == "foundation-epoch212-91621382-private-boundary-witness-v1"
            && result["strict_overlap_accepted"] == false
            && mismatch.path == strict.join("mismatch.json")
            && rejected["schema"] == "foundation-epoch212-retained-prefix-semantic-mismatch-v1"
            && rejected["first_mismatch_slot"] == 91_584_001
            && rejected["overlap_accepted"] == false
            && rejected["publication_authorized"] == false
            && rejected["predecessor_terminal"] == json!(previous_comparison_anchor)
            && rejected["predecessor_full_poh"]["sha256"]
                == "afc6f233ddd71b9520a3d7dbca80b14422a22ce92183f98cb85eb95f7906b19b"
            && rejected["terminal"] == json!(prior)
            && rejected["successor_full_poh"] == json!(poh)
            && rejected["manager"]["Result"] == "exit-code"
            && rejected["manager"]["ExecMainStatus"] == "1"
            && rejected["manager"]["MainPID"] == "0"
            && rejected["manager"]["ControlGroup"] == ""
            && history["slot"] == 91_584_001
            && history["strict_mismatch"] == json!(mismatch)
            && hex(text(history, "sha256")?, 64)
            && history["retained_order_preserved_for_assembly"] == true
    };
    let checkpoint = &terminal["private_output"]["terminal_checkpoint"];
    let manager = &closed["manager"];
    Ok(
        overlap_accepted
            && prepared["schema"] == "foundation-epoch212-91628579-retained-checkpoint-preparation-v1"
            && prepared["publication_authorized"] == false && prepared["replay_admitted"] == false
            && profile["bootstrap"] == prepared["original_held_bootstrap"]
            && profile["node"] == prepared["reuse_node"] && profile["worker"] == prepared["reuse_worker"]
            && profile["epoch_hashes"]["sha256"] == prepared["checkpoint_names"]["sha256"]
            && profile["source_preparation"] == json!(preparation)
            && source["source_preparation"] == json!(preparation)
            && source["schema"] == "foundation-epoch212-91628579-retained-source-v1"
            && source["prior_terminal_pending"] == false && source["publication_authorized"] == false
            && source["first_slot"] == 91_621_383 && source["last_slot"] == 91_628_579
            && source["positions"] == 7_197 && source["blocks"] == 6_300
            && source["prior_blockhash"] == checkpoint["last_blockhash"]
            && source["terminal"]["accounts_hash"] == "5egZ4YzB2co5aC7SLtbSu33f8fhtyEK7W1VrDKzY6fVX"
            && source["terminal_blockhash"] == "3KDNm43rPykLZ1RgVoc15swjPebrwK6JofGTEUp4KtqP"
            && receipt["successor_source"] == profile["successor_source"]
            && receipt["predecessor_terminal"] == profile["predecessor_terminal"]
            && receipt["predecessor_terminal"] == source["prior_terminal"]
            && receipt["predecessor_terminal"] == json!(prior)
            && receipt["predecessor_full_poh"] == source["prior_full_poh"]
            && receipt["predecessor_full_poh"] == json!(poh)
            && receipt["predecessor_verification_drain"] == profile["predecessor_verification_drain"]
            && receipt["predecessor_verification_drain"] == source["overlap_witness"]
            && terminal["state"] == "checkpoint-verified" && terminal["last_slot"] == 91_621_382
            && terminal["guard_drained"] == true && terminal["producer_drained"] == true
            && terminal["publication_authorized"] == false && checkpoint == &prepared["prior_bank"]
            && independent["terminal"] == json!(prior)
            && independent["producer_invocation"] == terminal["invocation_id"]
            && independent["archive"] == terminal["private_output"]["archive"]
            && independent["full_poh_verified"] == true
            && independent["positions"] == 37_383 && independent["blocks"] == 32_074
            && independent["publication_authorized"] == false
            && closed["successor"] == json!(prior) && closed["successor_full_poh"] == json!(poh)
            && closed["publication_authorized"] == false
            && manager["ActiveState"] == "inactive" && manager["Result"] == "success"
            && manager["MainPID"] == "0" && manager["ControlGroup"] == "" && manager["ExecMainStatus"] == "0"
            && result["predecessor"] == json!(previous_comparison_anchor)
            && result["successor"] == json!(prior)
            && result["successor_invocation"] == terminal["invocation_id"]
            && result["successor_archive"] == independent["archive"]
            && result["first"] == 91_584_000 && result["last"] == 91_614_338
            && result["positions"] == 30_339
            && result["overlap_blockhash"] == "8ZcSftjQo62Cm4vSgtrkkBYB36gCnC6ocJydthTNvpaM"
            && hex(text(&result, "normalized_sha256")?, 64)
            && result["publication_authorized"] == false
            && token["same_hook_reached_projected_token"] == true && token["worker_execution"] == false
            && receipt["inert_startup"] == profile["inert_startup"]
            && inert["passed"] == true && inert["worker_started"] == false && inert["replay_admitted"] == false
    )
}

fn verify_epoch224_overlap_source(receipt: &Value) -> Result<bool> {
    let expected = Bound::new(
        "/var/lib/jetstreamer/horizon224-hourly-96788114-retained-source-v1/preparation.json",
        "babe69d6c54250de52d4aed07ef504c15fbee83d7bef37f89ad5843746f9e3b8",
    );
    let hold = expected.sealed()?;
    let terminal = binding(&hold["previous_terminal"])?.sealed()?;
    let verified = binding(&hold["previous_verification"])?.sealed()?;
    Ok(receipt["source"] == json!(expected)
        && hold["schema"] == "foundation-epoch224-96788114-retained-source-v1"
        && hold["previous_verifier_drain"]["ActiveState"] == "inactive"
        && hold["previous_verifier_drain"]["ControlGroup"] == ""
        && hold["required_overlap_positions"] == 11_827
        && terminal["state"] == "checkpoint-verified"
        && terminal["last_slot"] == 96_779_826
        && terminal["guard_drained"] == true
        && terminal["producer_drained"] == true
        && verified["terminal"] == hold["previous_terminal"]
        && verified["full_poh_verified"] == true
        && verified["publication_authorized"] == false
        && verified["positions"] == 11_827
        && verified["blocks"] == 11_343
        && verified["archive"] == terminal["private_output"]["archive"])
}

fn verify_epoch224_96804790_source(receipt: &Value, profile: &Value) -> Result<bool> {
    let expected = Bound::new(
        "/var/lib/jetstreamer/horizon224-hourly-96804790-retained-source-v1/preparation.json",
        "c004044f37996e32e4be4084a1de7116a0872e096861198e876ec6d4bd7b95db",
    );
    let layout_ref = Bound::new(
        "/var/lib/jetstreamer/horizon224-hourly-96804790-retained-source-v1/layout-arithmetic.json",
        "9faa02ec3504503d8b51adffdc9ec442c62b175e0d05c8c0a7a92af09fb795af",
    );
    let source = expected.sealed()?;
    let layout = layout_ref.sealed()?;
    let terminal = binding(&source["predecessor_terminal"])?.sealed()?;
    let poh = binding(&source["predecessor_full_poh"])?.sealed()?;
    let witness = binding(&source["predecessor_account_overlap"])?.sealed()?;
    let comparison = binding(&witness["result"])?.sealed()?;
    let namespace = binding(&receipt["namespace"])?.sealed()?;
    let image = binding(&profile["node_build"])?.sealed()?;
    Ok(receipt["source"] == json!(expected)
        && source["schema"] == "foundation-epoch224-96804790-retained-source-v1"
        && source["recorded_positions"] == 36_791
        && source["retained_overlap_positions"] == 20_115
        && source["expected_poh_blocks"] == 35_343
        && source["publication_authorized"] == false
        && terminal["last_slot"] == 96_788_114
        && terminal["state"] == "checkpoint-verified"
        && terminal["producer_drained"] == true && terminal["guard_drained"] == true
        && poh["terminal"] == source["predecessor_terminal"]
        && poh["archive"] == terminal["private_output"]["archive"]
        && poh["full_poh_verified"] == true
        && poh["positions"] == 20_115 && poh["blocks"] == 19_343
        && poh["publication_authorized"] == false
        && witness["pid1_success"] == true && witness["cgroup_drained"] == true
        && witness["strict_overlap_accepted"] == false
        && comparison["positions"] == 11_827
        && comparison["successor"] == source["predecessor_terminal"]
        && comparison["successor_archive"] == poh["archive"]
        && comparison["boundary_account_histories"]["retained_order_preserved_for_assembly"] == true
        && receipt["storage_charges"] == json!(layout_ref)
        && receipt["storage_charges"] == profile["storage_charges"]
        && layout["source"] == json!(expected)
        && layout["charged_home_bytes"] == (12_u64 << 30) + (256 << 20)
        && layout["producer_hard_memory_bytes"] == 228_u64 << 30
        && layout["scratch_noswap_tmpfs_limit_bytes"] == 96_u64 << 30
        && namespace["scratch_bytes"] == 96_u64 << 30 && namespace["scratch_noswap"] == true
        && namespace["physically_drained"] == true
        && namespace["inert_cli"] == receipt["inert_cli"]
        && image["node"] == profile["node"]
        && image["publication_authorized"] == false)
}

fn verify_epoch224_96813270_source(receipt: &Value, profile: &Value) -> Result<bool> {
    let source_ref = Bound::new(
        "/var/lib/jetstreamer/horizon224-after-96804790-source-preparation-v1/verified-predecessor.json",
        "7f7ecfe0ce1dc82bbb439c703b7bde4f93a7d5a11088f7a3fd0892f3ea9a5abc",
    );
    let source = source_ref.sealed()?;
    let verification = binding(&source["verification"])?.sealed()?;
    let terminal = binding(&verification["terminal"])?.sealed()?;
    let layout = binding(&receipt["storage_charges"])?.sealed()?;
    let namespace = binding(&receipt["namespace"])?.sealed()?;
    let build = binding(&profile["node_build"])?.sealed()?;
    let built_node = binding(&build["artifacts"][0])?;
    built_node.artifact()?;
    Ok(receipt["source"] == json!(source_ref)
        && source["first_new_slot"] == 96_804_791 && source["last_slot"] == 96_813_270
        && source["new_finalized_blocks"] == 8_100 && source["replay_admitted"] == false
        && profile["previous_terminal"] == verification["terminal"]
        && profile["previous_verification"] == source["verification"]
        && verification["verified"] == true && verification["full_poh_verified"] == true
        && verification["positions"] == 36_791 && verification["blocks"] == 35_343
        && verification["archive"] == terminal["private_output"]["archive"]
        && terminal["unit"] == HOURLY_224_96804790_RETRY.unit
        && terminal["private_output"]["terminal_checkpoint"]["slot"] == 96_804_790
        && terminal["producer_drained"] == true && terminal["guard_drained"] == true
        && terminal["failure"].is_null()
        && receipt["storage_charges"] == profile["storage_charges"]
        && layout["source"] == json!(source_ref)
        && layout["expected_positions"] == 45_271 && layout["expected_poh_blocks"] == 43_443
        && layout["proposed_whole_tree_cap_bytes"] == 16_u64 << 30
        && layout["additional_bootstrap_bytes"] == 0
        && namespace["scratch_bytes"] == 96_u64 << 30 && namespace["scratch_noswap"] == true
        && namespace["scratch_inodes"] == 2_000_000
        && namespace["available_scratch_inodes"].as_u64().is_some_and(|free| free > 1_900_000)
        && namespace["physically_drained"] == true
        && namespace["checkpoint_sha256"] == source["checkpoint_names"]["sha256"]
        && build["retained_candidate"] == receipt["storage_charges"]
        && build["verified_predecessor"] == json!(source_ref)
        && build["checkpoint_names"] == source["checkpoint_names"]
        && profile["node"]["sha256"] == built_node.sha256
        && [source, verification, terminal, layout, namespace, build].iter().all(|row| row["publication_authorized"] == false))
}

fn verify_epoch224_96821478_source(receipt: &Value, profile: &Value) -> Result<bool> {
    let source_ref = Bound::new(
        "/var/lib/jetstreamer/horizon224-after-96813270-source-preparation-v1/verified-predecessor-source.json",
        "638d057df8a12c2dffd5bc56edce96d213e9dd8ef12bc469fcddd6f8bd246860",
    );
    let source = source_ref.sealed()?;
    let verification = binding(&source["predecessor_verification"])?.sealed()?;
    let terminal = binding(&source["predecessor_terminal"])?.sealed()?;
    let layout = binding(&receipt["storage_charges"])?.sealed()?;
    let namespace = binding(&receipt["namespace"])?.sealed()?;
    let build = binding(&profile["node_build"])?.sealed()?;
    let built_node = binding(&build["artifacts"][0])?;
    built_node.artifact()?;
    Ok(receipt["source"] == json!(source_ref)
        && source["first_slot"] == 96_813_271 && source["last_slot"] == 96_821_478
        && source["retained_bootstrap_slot"] == 96_767_522 && source["admission_issued"] == false
        && source["strict_overlap_required"] == true
        && source["expected_positions"] == 53_479 && source["expected_finalized_blocks"] == 51_143
        && source["expected_overlap_positions"] == 45_271 && source["expected_overlap_blocks"] == 43_443
        && profile["previous_terminal"] == source["predecessor_terminal"]
        && profile["previous_verification"] == source["predecessor_verification"]
        && verification["terminal"] == source["predecessor_terminal"]
        && verification["verified"] == true && verification["full_poh_verified"] == true
        && verification["positions"] == source["expected_overlap_positions"]
        && verification["blocks"] == source["expected_overlap_blocks"]
        && verification["archive"] == terminal["private_output"]["archive"]
        && terminal["unit"] == HOURLY_224_96813270.unit
        && terminal["private_output"]["terminal_checkpoint"] == source["predecessor_full_bank"]
        && terminal["private_output"]["terminal_checkpoint"]["slot"] == 96_813_270
        && terminal["producer_drained"] == true && terminal["guard_drained"] == true
        && terminal["failure"].is_null()
        && receipt["storage_charges"] == profile["storage_charges"]
        && receipt["storage_charges"] == source["preparation"]
        && layout["new_first_slot"] == source["first_slot"] && layout["new_last_slot"] == source["last_slot"]
        && layout["new_finalized_blocks"] == 7_700 && layout["new_bootstrap_bytes"] == 0
        && layout["expected_recorded_positions"] == source["expected_positions"]
        && layout["expected_finalized_blocks"] == source["expected_finalized_blocks"]
        && profile["guarded_whole_tree_cap_bytes"] == 18_u64 << 30
        && namespace["scratch_bytes"] == 96_u64 << 30 && namespace["scratch_noswap"] == true
        && namespace["scratch_inodes"] == 2_000_000
        && namespace["available_scratch_inodes"].as_u64().is_some_and(|free| free > 1_900_000)
        && namespace["physically_drained"] == true
        && namespace["checkpoint_sha256"] == source["checkpoint_names"]["sha256"]
        && build["retained_candidate"] == receipt["storage_charges"]
        && build["verified_predecessor"] == json!(source_ref)
        && build["checkpoint_names"] == source["checkpoint_names"]
        && profile["node"]["sha256"] == built_node.sha256
        && [source, verification, terminal, layout, namespace, build].iter().all(|row| row["publication_authorized"] == false))
}

fn verify_epoch224_inode_retry(receipt: &Value, profile: &Value) -> Result<bool> {
    let terminal_ref = Bound::new(
        "/var/lib/jetstreamer/horizon224-hourly-96804790-runtime-v1/terminal.json",
        "18f9e14001b7ca294b7f60b27ba0fddc213dc0814dd678e34f433dee414040e1",
    );
    let diagnosis_ref = Bound::new(
        "/var/lib/jetstreamer/horizon224-hourly-96804790-runtime-v1/tmpfs-inode-diagnosis.json",
        "4e774b3b83b95da55f557d938a71eb49873bb70c490123894641dfc9da9607ad",
    );
    let failed = terminal_ref.sealed()?;
    let diagnosis = diagnosis_ref.sealed()?;
    let namespace = binding(&receipt["namespace"])?.sealed()?;
    Ok(profile["previous_terminal"] == json!(terminal_ref)
        && profile["scratch_inode_diagnosis"] == json!(diagnosis_ref)
        && failed["unit"] == HOURLY_224_96804790.unit
        && failed["state"] == "failed-needs-repair"
        && failed["producer_drained"] == true
        && failed["guard_drained"] == true
        && diagnosis["terminal"] == profile["previous_terminal"]
        && diagnosis["invocation_id"] == failed["invocation_id"]
        && diagnosis["default_mount"]["inodes"] == 409_600
        && diagnosis["proposed_mount"]["inodes"] == 2_000_000
        && profile["scratch_tmpfs_inodes"] == 2_000_000
        && namespace["scratch_inodes"] == profile["scratch_tmpfs_inodes"])
}

fn verify_epoch230_99579782_retry(profile: &Value) -> Result<bool> {
    let original = &RETAINED_99579782_230;
    let state = Path::new(original.state);
    let stop_ref = Bound::new(
        state.join("guard-stop-review.json"),
        "015586c35bb4a7ea6cb76ef3ffd0c26360c96ecb1a3f2282047c9f8033976e96",
    );
    let terminal_ref = Bound::new(
        state.join("terminal.json"),
        "0ade423f510a29dd4fb8f427cebf7c519d159cf652d3b0411d587f6d70e3cc34",
    );
    let original_profile = Bound::new(
        state.join("profile.json"),
        "7eafd7b07c0fbed4fbb75b9c9dab04033c1ccba6ae3fd0330ab890f5b21d4aed",
    );
    let original_profile_body = original_profile.sealed()?;
    let stop = stop_ref.sealed()?;
    let terminal = terminal_ref.sealed()?;
    let recorded = |key| -> Result<Bound> {
        let identity = &stop[key];
        Ok(Bound::new(text(identity, "path")?, text(identity, "sha256")?))
    };
    let sample_ref = recorded("guard_sample")?;
    let sample = sample_ref.json()?;
    Ok(profile["previous_attempt"] == json!(original_profile)
        && original_profile_body["unit"] == original.unit
        && profile["previous_guard_stop"] == json!(stop_ref)
        && stop["schema"] == "foundation-epoch230-99579782-guard-stop-review-v1"
        && stop["publication_authorized"] == false
        && recorded("terminal")? == terminal_ref
        && terminal["unit"] == original.unit
        && terminal["invocation_id"] == "97f2a0531a1b4419baa2bcc23b944e56"
        && terminal["state"] == "failed-needs-repair"
        && terminal["producer_drained"] == true
        && terminal["guard_drained"] == true
        && terminal["publication_authorized"] == false
        && sample_ref.sha256 == "211503589d27a658471c6c0a60a93ff0e3687fb6e8c8ada33586d39a89c7a29a"
        && sample["producer_invocation_id"] == terminal["invocation_id"]
        && sample["trip_reason"] == "root-physical-budget"
        && sample["maximum_root_physical_bytes"] == original.scratch_cap
        && sample["producer_stop_enabled"] == true)
}

fn first_hourly_terminal(hourly: &FirstHourly, row: &Value) -> Result<Bound> {
    let scope = hourly.replay;
    let state = Path::new(scope.state);
    let path = state.join("terminal.json");
    let terminal_ref = Bound::new(&path, hash(&path)?);
    let terminal = terminal_ref.sealed()?;
    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?.trim().replace('-', "");
    first_hourly_terminal_policy(hourly,row,&terminal,&boot)?;
    Ok(terminal_ref)
}

// Use the same production predicate for terminal acceptance and its regression tests.
fn disk_terminal_producer_drained(scope: &Focused, terminal: &Value) -> bool {
    (![disk264::UNIT, disk264::successor::UNIT, disk230::stock::UNIT, disk264_standalone::UNIT, disk264_standalone::RETRY_UNIT, standalone264_114121424::UNIT, standalone264_114128536::UNIT, standalone264_114135306::UNIT, disk266::UNIT, disk266::recorder::UNIT, recorder266_115127248::UNIT, recorder266_115133733::UNIT, retained266_115161723::UNIT, retained266_115167580::UNIT, retained266_115174703::UNIT, retained266_115155416::UNIT, retained266_115150480::UNIT, retained266_115143762::UNIT, recorder266_115139016::UNIT, disk229_standalone::UNIT, causal229_98986209::UNIT, later229_98986209::UNIT, third229_98986209::UNIT, fourth229_98986209::UNIT, retained229_98994104::UNIT, fifth229_98994104::UNIT, sixth229_98994104::UNIT, retained229_99001853::UNIT, retained229_99001853_v5::UNIT, disk229_trace::UNIT, disk230_corrected::UNIT, stock230_99649822::UNIT, stock230_99657573::UNIT, stock230_99665644::UNIT, retained264_114149276_retry::UNIT, retained264_114156709::UNIT, retained264_114149276_startup3::UNIT, retained264_114149276::UNIT, retained264_114141852::UNIT, retained230_99689371::UNIT, retained230_99689371_retry::UNIT, retained230_99698428::UNIT, retained230_99681184::UNIT, stock230_99673304::UNIT, recovered212_91642648::UNIT, retained212_91649763::UNIT, retained212_91656907::UNIT, retained212_91664048::UNIT, retained212_91671049::UNIT, retained212_91677935::UNIT, retained212_91685157::UNIT, retained212_91692166::UNIT, retained212_91692166_v2::UNIT].contains(&scope.unit) || terminal["producer_drained"] == true)
}

fn first_hourly_terminal_policy(hourly: &FirstHourly,row: &Value,terminal: &Value,boot: &str) -> Result<()> {
    let scope=hourly.replay;let state=Path::new(scope.state);
    let launch_ref = binding(&terminal["launch"])?;
    let launch = launch_ref.sealed()?;
    let exit_ref = binding(&terminal["pid1_exit"])?;
    let exit = exit_ref.sealed()?;
    let sampled = &row["producer"];
    let invocation = text(sampled, "InvocationID")?;
    let pid = text(sampled, "MainPID")?.parse::<u64>()?;
    let closed = match terminal["state"].as_str() {
        Some("checkpoint-verified") => {
            terminal["failure"].is_null()
                && terminal["private_output"]["terminal_checkpoint"]["slot"] == scope.last
                && terminal["private_output"]["native_manifest_complete_verified"] == true
                && exit["properties"]["Result"] == "success"
                && exit["properties"]["ExecMainStatus"] == "0"
        }
        Some("failed-needs-repair") => {
            terminal["failure"].as_str().is_some_and(|message| !message.is_empty())
                && terminal["private_output"].is_null()
        }
        _ => false,
    };
    ensure!(
        row["phase"] == "diagnostic-qualification"
            && row["ordinary_replay_claim"] == false
            && row["launch_receipt_sha256"] == launch_ref.sha256
            && launch_ref.path == state.join("cadence-registration.json")
            && launch["unit"] == scope.unit
            && launch["profile"] == json!(scope.profile())
            && launch["invocation_id"] == invocation
            && launch["main_pid"] == pid
            && launch["canonical_epoch_publication_authorized"] == false
            && exit_ref.path == state.join("exit/pid1-exit.json")
            && exit["schema"] == if scope.unit == HELD_128186873_296.unit {
                "foundation-epoch296-128186873-held-pid1-exit-v1".to_owned()
            } else if scope.unit == ADJACENT_128193392_296.unit {
                "foundation-epoch296-128193392-adjacent-pid1-exit-v1".to_owned()
            } else if scope.unit == ADJACENT_128199943_296.unit {
                "foundation-epoch296-128199943-adjacent-pid1-exit-v1".to_owned()
            } else if scope.unit == ADJACENT_128207919_296.unit {
                "foundation-epoch296-128207919-adjacent-pid1-exit-v1".to_owned()
            } else if scope.unit == ADJACENT_128215124_296.unit {
                "foundation-epoch296-128215124-adjacent-pid1-exit-v1".to_owned()
            } else if scope.unit == ADJACENT_128221989_296.unit {
                "foundation-epoch296-128221989-adjacent-pid1-exit-v1".to_owned()
            } else if scope.unit == ADJACENT_128229757_296.unit {
                "foundation-epoch296-128229757-adjacent-pid1-exit-v1".to_owned()
            } else if scope.unit == ADJACENT_128237150_296.unit {
                "foundation-epoch296-128237150-adjacent-pid1-exit-v1".to_owned()
            } else if scope.unit == RETAINED_128245311_296.unit {
                "foundation-epoch296-128245311-retained-split-pid1-exit-v1".to_owned()
            } else if [disk264::UNIT, disk264::successor::UNIT].contains(&scope.unit) {
                format!("foundation-epoch264-{}-disk-pid1-exit-v1", scope.last)
            } else if scope.unit == retained229_98994104::UNIT {
                format!("foundation-epoch229-{}-retained-disk-pid1-exit-v1", scope.last)
            } else if scope.unit == fifth229_98994104::UNIT {
                format!("foundation-epoch229-{}-bank98989414-disk-pid1-exit-v1", scope.last)
            } else if scope.unit == sixth229_98994104::UNIT {
                format!("foundation-epoch229-{}-bank98989675-disk-pid1-exit-v1", scope.last)
            } else if scope.unit == retained229_99001853::UNIT {
                format!("foundation-epoch229-{}-retained-disk-pid1-exit-v1", scope.last)
            } else if scope.unit == retained229_99001853_v5::UNIT {
                format!("foundation-epoch229-{}-retained-disk-pid1-exit-v5", scope.last)
            } else if [disk266::UNIT, disk264_standalone::UNIT, disk264_standalone::RETRY_UNIT, standalone264_114121424::UNIT, standalone264_114128536::UNIT, standalone264_114135306::UNIT, disk229_standalone::UNIT, causal229_98986209::UNIT, later229_98986209::UNIT, third229_98986209::UNIT, fourth229_98986209::UNIT, disk229_trace::UNIT].contains(&scope.unit) {
                format!("foundation-epoch{}-{}-standalone-disk-pid1-exit-v1", scope.epoch, scope.last)
            } else if [disk266::recorder::UNIT, recorder266_115127248::UNIT, recorder266_115133733::UNIT, recorder266_115139016::UNIT].contains(&scope.unit) {
                format!("foundation-epoch266-{}-recorder-disk-pid1-exit-v1", scope.last)
            } else if scope.unit == disk230_corrected::UNIT {
                format!("foundation-epoch230-{}-corrected-disk-pid1-exit-v1", scope.last)
            } else if [retained212_91649763::UNIT, retained212_91656907::UNIT, retained212_91664048::UNIT, retained212_91671049::UNIT, retained212_91677935::UNIT, retained212_91685157::UNIT, retained212_91692166::UNIT, retained212_91692166_v2::UNIT].contains(&scope.unit) {
                format!("foundation-epoch212-{}-retained-disk-pid1-exit-v1", scope.last)
            } else if scope.unit == recovered212_91642648::UNIT {
                format!("foundation-epoch212-{}-recovered-disk-pid1-exit-v1", scope.last)
            } else if [retained266_115161723::UNIT, retained266_115167580::UNIT, retained266_115174703::UNIT, retained266_115155416::UNIT, retained266_115150480::UNIT].contains(&scope.unit) {
                format!("foundation-epoch266-{}-retained-disk-pid1-exit-v1", scope.last)
            } else if scope.unit == retained266_115143762::UNIT {
                format!("foundation-epoch266-{}-retained-disk-pid1-exit-v1", scope.last)
            } else if scope.unit == retained264_114149276_retry::UNIT {
                format!("foundation-epoch264-{}-retained-disk-pid1-exit-v1", scope.last)
            } else if scope.unit == retained264_114149276_startup3::UNIT {
                format!("foundation-epoch264-{}-retained-disk-pid1-exit-v1", scope.last)
            } else if scope.unit == retained264_114156709::UNIT {
                format!("foundation-epoch264-{}-retained-disk-pid1-exit-v1", scope.last)
            } else if scope.unit == retained264_114149276::UNIT {
                format!("foundation-epoch264-{}-retained-disk-pid1-exit-v1", scope.last)
            } else if scope.unit == retained264_114141852::UNIT {
                format!("foundation-epoch264-{}-retained-disk-pid1-exit-v1", scope.last)
            } else if scope.unit == retained230_99689371::UNIT {
                format!("foundation-epoch230-{}-retained-disk-pid1-exit-v1", scope.last)
            } else if scope.unit == retained230_99689371_retry::UNIT {
                format!("foundation-epoch230-{}-retained-disk-pid1-exit-v1", scope.last)
            } else if scope.unit == retained230_99698428::UNIT {
                format!("foundation-epoch230-{}-retained-disk-pid1-exit-v1", scope.last)
            } else if scope.unit == retained230_99681184::UNIT {
                format!("foundation-epoch230-{}-retained-disk-pid1-exit-v1", scope.last)
            } else if [disk230::stock::UNIT,stock230_99649822::UNIT, stock230_99657573::UNIT, stock230_99665644::UNIT, stock230_99673304::UNIT].contains(&scope.unit) {
                format!("foundation-epoch230-{}-stock-disk-pid1-exit-v1", scope.last)
            } else if scope.is_checkpoint264() {
                format!("foundation-epoch264-{}-split-pid1-exit-v1", scope.last)
            } else if scope.unit == DIRECT_128287189_296.unit {
                "foundation-epoch296-128287189-direct-split-pid1-exit-v1".to_owned()
            } else if scope.unit == DIRECT_128301969_296.unit {
                "foundation-epoch296-128301969-direct-split-pid1-exit-v1".to_owned()
            } else if [DIRECT_128311552_296.unit, DIRECT_128311552_296_RETRY.unit].contains(&scope.unit) {
                "foundation-epoch296-128311552-direct-split-pid1-exit-v1".to_owned()
            } else if scope.unit == DIRECT_128273877_296.unit {
                "foundation-epoch296-128273877-direct-split-pid1-exit-v1".to_owned()
            } else if scope.unit == RETAINED_128258593_296.unit {
                "foundation-epoch296-128258593-retained-split-pid1-exit-v1".to_owned()
            } else {
                format!("foundation-epoch{}-hourly-pid1-exit-v1", scope.epoch)
            }
            && exit["boot_id"] == boot
            && exit["launch"] == terminal["launch"]
            && exit["producer_invocation"] == invocation
            && exit["producer_pid"] == pid
            && exit["properties"]["Id"] == scope.unit
            && exit["properties"]["InvocationID"] == invocation
            && exit["properties"]["ExecMainPID"] == sampled["MainPID"]
            && terminal["schema"] == if scope.unit == HELD_128186873_296.unit {
                "foundation-epoch296-128186873-held-terminal-v1".to_owned()
            } else if scope.unit == ADJACENT_128193392_296.unit {
                "foundation-epoch296-128193392-adjacent-terminal-v1".to_owned()
            } else if scope.unit == ADJACENT_128199943_296.unit {
                "foundation-epoch296-128199943-adjacent-terminal-v1".to_owned()
            } else if scope.unit == ADJACENT_128207919_296.unit {
                "foundation-epoch296-128207919-adjacent-terminal-v1".to_owned()
            } else if scope.unit == ADJACENT_128215124_296.unit {
                "foundation-epoch296-128215124-adjacent-terminal-v1".to_owned()
            } else if scope.unit == ADJACENT_128221989_296.unit {
                "foundation-epoch296-128221989-adjacent-terminal-v1".to_owned()
            } else if scope.unit == ADJACENT_128229757_296.unit {
                "foundation-epoch296-128229757-adjacent-terminal-v1".to_owned()
            } else if scope.unit == ADJACENT_128237150_296.unit {
                "foundation-epoch296-128237150-adjacent-terminal-v1".to_owned()
            } else if scope.unit == RETAINED_128245311_296.unit {
                "foundation-epoch296-128245311-retained-split-terminal-v1".to_owned()
            } else if [disk264::UNIT, disk264::successor::UNIT].contains(&scope.unit) {
                format!("foundation-epoch264-{}-disk-terminal-v1", scope.last)
            } else if scope.unit == retained229_98994104::UNIT {
                format!("foundation-epoch229-{}-retained-disk-terminal-v1", scope.last)
            } else if scope.unit == fifth229_98994104::UNIT {
                format!("foundation-epoch229-{}-bank98989414-disk-terminal-v1", scope.last)
            } else if scope.unit == sixth229_98994104::UNIT {
                format!("foundation-epoch229-{}-bank98989675-disk-terminal-v1", scope.last)
            } else if scope.unit == retained229_99001853::UNIT {
                format!("foundation-epoch229-{}-retained-disk-terminal-v1", scope.last)
            } else if scope.unit == retained229_99001853_v5::UNIT {
                format!("foundation-epoch229-{}-retained-disk-terminal-v5", scope.last)
            } else if [disk266::UNIT, disk264_standalone::UNIT, disk264_standalone::RETRY_UNIT, standalone264_114121424::UNIT, standalone264_114128536::UNIT, standalone264_114135306::UNIT, disk229_standalone::UNIT, causal229_98986209::UNIT, later229_98986209::UNIT, third229_98986209::UNIT, fourth229_98986209::UNIT, disk229_trace::UNIT].contains(&scope.unit) {
                format!("foundation-epoch{}-{}-standalone-disk-terminal-v1", scope.epoch, scope.last)
            } else if [disk266::recorder::UNIT, recorder266_115127248::UNIT, recorder266_115133733::UNIT, recorder266_115139016::UNIT].contains(&scope.unit) {
                format!("foundation-epoch266-{}-recorder-disk-terminal-v1", scope.last)
            } else if scope.unit == disk230_corrected::UNIT {
                format!("foundation-epoch230-{}-corrected-disk-terminal-v1", scope.last)
            } else if [retained212_91649763::UNIT, retained212_91656907::UNIT, retained212_91664048::UNIT, retained212_91671049::UNIT, retained212_91677935::UNIT, retained212_91685157::UNIT, retained212_91692166::UNIT, retained212_91692166_v2::UNIT].contains(&scope.unit) {
                format!("foundation-epoch212-{}-retained-disk-terminal-v1", scope.last)
            } else if scope.unit == recovered212_91642648::UNIT {
                format!("foundation-epoch212-{}-recovered-disk-terminal-v1", scope.last)
            } else if [retained266_115161723::UNIT, retained266_115167580::UNIT, retained266_115174703::UNIT, retained266_115155416::UNIT, retained266_115150480::UNIT].contains(&scope.unit) {
                format!("foundation-epoch266-{}-retained-disk-terminal-v1", scope.last)
            } else if scope.unit == retained266_115143762::UNIT {
                format!("foundation-epoch266-{}-retained-disk-terminal-v1", scope.last)
            } else if scope.unit == retained264_114149276_retry::UNIT {
                format!("foundation-epoch264-{}-retained-disk-terminal-v1", scope.last)
            } else if scope.unit == retained264_114149276_startup3::UNIT {
                format!("foundation-epoch264-{}-retained-disk-terminal-v3", scope.last)
            } else if scope.unit == retained264_114156709::UNIT {
                format!("foundation-epoch264-{}-retained-disk-terminal-v1", scope.last)
            } else if scope.unit == retained264_114149276::UNIT {
                format!("foundation-epoch264-{}-retained-disk-terminal-v1", scope.last)
            } else if scope.unit == retained264_114141852::UNIT {
                format!("foundation-epoch264-{}-retained-disk-terminal-v1", scope.last)
            } else if scope.unit == retained230_99689371::UNIT {
                format!("foundation-epoch230-{}-retained-disk-terminal-v1", scope.last)
            } else if scope.unit == retained230_99689371_retry::UNIT {
                format!("foundation-epoch230-{}-retained-disk-terminal-v2", scope.last)
            } else if scope.unit == retained230_99698428::UNIT {
                format!("foundation-epoch230-{}-retained-disk-terminal-v2", scope.last)
            } else if scope.unit == retained230_99681184::UNIT {
                format!("foundation-epoch230-{}-retained-disk-terminal-v1", scope.last)
            } else if [disk230::stock::UNIT,stock230_99649822::UNIT, stock230_99657573::UNIT, stock230_99665644::UNIT, stock230_99673304::UNIT].contains(&scope.unit) {
                format!("foundation-epoch230-{}-stock-disk-terminal-v1", scope.last)
            } else if scope.is_checkpoint264() {
                format!("foundation-epoch264-{}-split-terminal-v1", scope.last)
            } else if scope.unit == DIRECT_128287189_296.unit {
                "foundation-epoch296-128287189-direct-split-terminal-v1".to_owned()
            } else if scope.unit == DIRECT_128301969_296.unit {
                "foundation-epoch296-128301969-direct-split-terminal-v1".to_owned()
            } else if [DIRECT_128311552_296.unit, DIRECT_128311552_296_RETRY.unit].contains(&scope.unit) {
                "foundation-epoch296-128311552-direct-split-terminal-v1".to_owned()
            } else if scope.unit == DIRECT_128273877_296.unit {
                "foundation-epoch296-128273877-direct-split-terminal-v1".to_owned()
            } else if scope.unit == RETAINED_128258593_296.unit {
                "foundation-epoch296-128258593-retained-split-terminal-v1".to_owned()
            } else {
                format!("foundation-epoch{}-hourly-terminal-v1", scope.epoch)
            }
            && terminal["epoch"] == scope.epoch
            && terminal["unit"] == scope.unit
            && terminal["invocation_id"] == invocation
            && terminal["producer"] == exit["properties"]
            && terminal["first_slot"] == scope.first
            && terminal["first_recorded_slot"] == hourly.first_recorded
            && terminal["last_slot"] == scope.last
            && terminal["guard_drained"] == true
            && (![HELD_128186873_296.unit, ADJACENT_128193392_296.unit, ADJACENT_128199943_296.unit, ADJACENT_128207919_296.unit, ADJACENT_128215124_296.unit, ADJACENT_128221989_296.unit, ADJACENT_128229757_296.unit, ADJACENT_128237150_296.unit, RETAINED_128245311_296.unit, RETAINED_128258593_296.unit, DIRECT_128273877_296.unit, CHECKPOINT_264.unit, CHECKPOINT_264_RETRY.unit, CHECKPOINT_264_LARGER.unit, CHECKPOINT_264_SCRATCH384.unit, CHECKPOINT_264_ADJACENT.unit, CHECKPOINT_264_RETAINED.unit, CHECKPOINT_264_114079612.unit, CHECKPOINT_264_114079612_OOM_RETRY.unit].contains(&scope.unit) || terminal["producer_drained"] == true)
            && disk_terminal_producer_drained(scope, terminal)
            && terminal["publication_authorized"] == false
            && closed,
        "first-hourly replay terminal does not close the sampled private replay"
    );
    Ok(())
}

pub(super) fn first_hourly_drained(n: &mut Native, hourly: &FirstHourly, row: &Value) -> Result<Bound> {
    let scope = hourly.replay;
    let terminal_ref = first_hourly_terminal(hourly, row)?;
    let invocation = text(&row["producer"], "InvocationID")?;
    let timer = n.show_fields(&format!("{}.timer", scope.guard), "ActiveState,Job")?;
    ensure!(
        timer["ActiveState"] == "inactive" && timer["Job"] == "",
        "first-hourly replay guard timer has not drained"
    );
    let guard_unit = format!("{}.service", scope.guard);
    for unit in [scope.unit, guard_unit.as_str(), hourly.terminal_unit] {
        let status = n.show_fields(unit, "ActiveState,InvocationID,MainPID,ControlPID,ControlGroup,Job")?;
        ensure!(
            matches!(status["ActiveState"].as_str(), Some("inactive" | "failed"))
                && status["MainPID"] == "0"
                && status["ControlPID"] == "0"
                && status["ControlGroup"] == ""
                && status["Job"] == ""
                && !Path::new("/sys/fs/cgroup/system.slice").join(unit).exists()
                && (unit != scope.unit || status["InvocationID"] == "" || status["InvocationID"] == invocation),
            "first-hourly replay unit {unit} has not drained"
        );
    }
    Ok(terminal_ref)
}

fn overlap_private_tmpfs(path: &str, mountinfo: &str) -> bool {
    mountinfo.lines().any(|line| {
        let Some((left, right)) = line.split_once(" - ") else {
            return false;
        };
        let mut mount_fields = left.split_whitespace().skip(4);
        if mount_fields.next() != Some(path)
            || !mount_fields
                .next()
                .is_some_and(|options| options.split(',').any(|option| option == "rw"))
        {
            return false;
        }
        let mut superblock = right.split_whitespace();
        superblock.next() == Some("tmpfs")
            && superblock
                .nth(1)
                .is_some_and(|flags| flags.split(',').any(|flag| flag == "noswap"))
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retained264_114156709_control_memory_preserves_prior_producers() {
        let scope = by_unit(retained264_114156709::UNIT).expect("registered successor");
        let hourly = first_hourly(scope.unit).expect("registered successor watcher");
        assert_eq!(scope.control_memory(), 2_u64 << 30);
        assert_eq!(hourly.replay.control_memory(), disk230::TERMINAL_MEMORY);
        assert_eq!(scope.producer_memory, 160_u64 << 30);
        for unit in [retained264_114149276_retry::UNIT, retained264_114149276_startup3::UNIT] {
            let prior = by_unit(unit).expect("original retained route");
            assert_eq!(prior.control_memory(), 2_u64 << 30);
            assert_eq!(prior.producer_memory, 144_u64 << 30);
        }
    }

    #[test]
    fn retained264_114156709_terminal_requires_actual_producer_drain() {
        for unit in [retained264_114156709::UNIT, retained264_114149276_retry::UNIT,
                     retained264_114149276_startup3::UNIT] {
            let scope = by_unit(unit).expect("registered E264 generation");
            assert!(disk_terminal_producer_drained(scope, &json!({"producer_drained":true})));
            for bad in [json!({}), json!({"producer_drained":false}), json!({"producer_drained":null}),
                        json!({"producer_drained":"true"}), json!({"producer_drained":1})] {
                assert!(!disk_terminal_producer_drained(scope, &bad), "accepted {unit} {bad}");
            }
        }
    }

    #[test]
    #[ignore = "requires the original v1043 E264 sample and its sealed checkpoint terminal"]
    fn retained264_114156709_closes_exact_v1043_actor_and_rejects_startup3() {
        let path = Path::new("/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1043/fleet.json");
        let fleet = Bound::new(path, "cf3f97a817990f020da6f57679a81b7bdf3bb4f97082b38cd737038a3d7cc492").json().unwrap();
        let rows: Vec<_> = fleet["active"].as_array().unwrap().iter()
            .filter(|v| v["producer"]["Id"] == retained264_114156709::UNIT).collect();
        assert_eq!(rows.len(), 1);
        let row = rows[0];
        let hourly = first_hourly(retained264_114156709::UNIT).unwrap();
        let reference = Bound::new(Path::new(hourly.replay.state).join("terminal.json"),
            "0e91a50b6a5d26163c4fbf0113d17c5e85e2c2685fcb925bfe47c8c8c9b11a60");
        let terminal = reference.sealed().unwrap();
        let boot = text(&terminal, "boot_id").unwrap();
        assert_eq!(terminal["schema"], "foundation-epoch264-114156709-retained-disk-terminal-v1");
        assert_eq!(terminal["state"], "checkpoint-verified");
        assert_eq!(terminal["pid1_exit"]["sha256"], "cbb41fe6da985e1bfa101bb71065467a5cb5aaf54434f5d3146246b70a704633");
        assert_eq!(row["launch_receipt_sha256"], "0888d74a6cee9410198e675257cbba6754d9394f6f0606358df79be720ea4536");
        first_hourly_terminal_policy(hourly, row, &terminal, boot).unwrap();
        for (key, value) in [
            ("schema", json!("foundation-epoch264-114156709-retained-disk-terminal-v3")),
            ("schema", json!("foundation-epoch264-114149276-retained-disk-terminal-v3")),
            ("guard_drained", json!(false)), ("producer_drained", json!(false)),
            ("publication_authorized", json!(true)), ("last_slot", json!(114149276)),
        ] {
            let mut bad = terminal.clone();
            bad[key] = value;
            assert!(first_hourly_terminal_policy(hourly, row, &bad, boot).is_err());
        }
        for pointer in ["/producer/InvocationID", "/producer/MainPID", "/launch_receipt_sha256"] {
            let mut bad = row.clone();
            *bad.pointer_mut(pointer).unwrap() = json!("0");
            assert!(first_hourly_terminal_policy(hourly, &bad, &terminal, boot).is_err());
        }
    }

    #[test]
    fn startup264_control_memory_matches_the_exact_launch_and_retry() {
        for unit in [retained264_114149276_retry::UNIT, retained264_114149276_startup3::UNIT] {
            let scope = by_unit(unit).expect("registered E264 retained producer");
            let hourly = first_hourly(unit).expect("registered E264 terminal watcher");
            assert_eq!(scope.control_memory(), 2_u64 << 30);
            assert_eq!(hourly.replay.control_memory(), disk230::TERMINAL_MEMORY);
            assert_eq!(scope.producer_memory, 144_u64 << 30);
            let charged = scope.producer_memory + (1_u64 << 30)
                + scope.control_memory() + disk230::CONTROLLER_MEMORY;
            assert_eq!(charged, 158_376_919_040_u64);
            assert_ne!(charged, 157_303_177_216_u64);
        }
        for unit in [retained229_99001853::UNIT, retained229_99001853_v5::UNIT, sixth229_98994104::UNIT, retained230_99698428::UNIT,
                     retained266_115161723::UNIT, retained266_115167580::UNIT] {
            let scope = by_unit(unit).expect("registered current 192 GiB producer");
            assert_eq!(scope.producer_memory + (1_u64 << 30)
                + scope.control_memory() + disk230::CONTROLLER_MEMORY,
                209_916_526_592_u64);
        }
        let scope = by_unit(retained266_115174703::UNIT).expect("registered 224 GiB producer");
        let hourly = first_hourly(scope.unit).expect("registered E266 terminal watcher");
        assert_eq!(scope.producer_memory, 224_u64 << 30);
        assert_eq!(scope.control_memory(), 2_u64 << 30);
        assert_eq!(hourly.replay.control_memory(), disk230::TERMINAL_MEMORY);
        let charged = scope.producer_memory + (1_u64 << 30)
            + scope.control_memory() + disk230::CONTROLLER_MEMORY;
        assert_eq!(charged, 244_276_264_960_u64);
        assert_ne!(charged, 209_916_526_592_u64);
    }

    #[test]
    fn startup264_terminal_requires_actual_producer_drain_and_preserves_retry() {
        for unit in [retained264_114149276_retry::UNIT, retained264_114149276_startup3::UNIT] {
            let scope = by_unit(unit).expect("registered E264 retained producer");
            assert!(disk_terminal_producer_drained(scope, &json!({"producer_drained":true})));
            for terminal in [json!({"producer_drained":false}), json!({}),
                json!({"producer_drained":null}), json!({"producer_drained":"true"}),
                json!({"producer_drained":1})] {
                assert!(!disk_terminal_producer_drained(scope, &terminal), "{unit} {terminal}");
            }
        }
    }

    #[test]
    fn every_hourly_replay_is_registered_for_live_owner_accounting() {
        let mut units = std::collections::BTreeSet::new();
        for scope in SCOPES {
            assert!(units.insert(scope.unit), "duplicate replay registry unit: {}", scope.unit);
        }
        for hourly in FIRST_HOURLY {
            let expected = hourly.replay;
            let registered = by_unit(expected.unit)
                .unwrap_or_else(|| panic!("hourly replay missing from live census: {}", expected.unit));
            assert_eq!((registered.epoch, registered.root, registered.state),
                (expected.epoch, expected.root, expected.state));
            assert_eq!((registered.first, registered.last, registered.guard),
                (expected.first, expected.last, expected.guard));
            assert_eq!((registered.cpus, registered.producer_memory, registered.scratch_cap, registered.receipt_disk),
                (expected.cpus, expected.producer_memory, expected.scratch_cap, expected.receipt_disk));
        }
        assert!(by_unit("horizon-qualify-unregistered.service").is_none());
    }

    #[test]
    fn every_hourly_replay_has_one_global_scope_registration() {
        for hourly in FIRST_HOURLY {
            let matching: Vec<_> = SCOPES.iter()
                .filter(|scope| scope.unit == hourly.replay.unit).collect();
            assert_eq!(matching.len(), 1,
                "hourly replay {} is missing or duplicated in global census", hourly.replay.unit);
            let found = by_unit(hourly.replay.unit).expect("registered hourly replay");
            assert_eq!(found.guard, hourly.replay.guard);
            assert_eq!(found.root, hourly.replay.root);
            assert_eq!(found.state, hourly.replay.state);
            assert_eq!(found.profile_sha, hourly.replay.profile_sha);
            assert_eq!(found.preflight_sha, hourly.replay.preflight_sha);
            assert_eq!((found.epoch, found.first, found.last),
                       (hourly.replay.epoch, hourly.replay.first, hourly.replay.last));
        }
    }

    #[test]
    fn third_causal229_is_discoverable_by_the_generic_roster() {
        let scope = by_unit(third229_98986209::UNIT).expect("third causal229 registered");
        let hourly = first_hourly(scope.unit).expect("third causal229 terminal");
        assert_eq!(scope.kind, third229_98986209::KIND);
        assert_eq!(scope.state, third229_98986209::STATE);
        assert_eq!(scope.guard, third229_98986209::GUARD);
        assert_eq!(hourly.terminal_unit, third229_98986209::TERMINAL);
        assert_eq!(scope.profile_sha, third229_98986209::PROFILE_SHA);
        assert_eq!(scope.preflight_sha, third229_98986209::PREFLIGHT_SHA);
    }
    #[test]
    fn fourth_causal229_is_discoverable_by_the_generic_roster() {
        let scope = by_unit(fourth229_98986209::UNIT).expect("fourth causal229 registered");
        let hourly = first_hourly(scope.unit).expect("fourth causal229 terminal");
        assert_eq!(scope.kind, fourth229_98986209::KIND);
        assert_eq!(scope.state, fourth229_98986209::STATE);
        assert_eq!(scope.guard, fourth229_98986209::GUARD);
        assert_eq!(hourly.terminal_unit, fourth229_98986209::TERMINAL);
        assert_eq!(scope.profile_sha, fourth229_98986209::PROFILE_SHA);
        assert_eq!(scope.preflight_sha, fourth229_98986209::PREFLIGHT_SHA);
    }
    #[test]
    #[ignore = "requires the sealed v983 sample and original retained 229 terminal"]
    fn retained_229_terminal_closes_its_exact_sampled_owner() {
        let fleet_path = Path::new("/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v983/fleet.json");
        let fleet = Bound::new(fleet_path, "d327ecf991f02998ecd33a628a9a4cc40c5d109db13dae55b2df8d148670341e".to_string()).json().unwrap();
        let sample = fleet["active"].as_array().unwrap().iter()
            .find(|r| r["epoch"] == 229 && r["producer"]["Id"] == retained229_98994104::UNIT).unwrap();
        let scope = first_hourly(retained229_98994104::UNIT).unwrap();
        let terminal = first_hourly_terminal(scope, sample).unwrap();
        assert_eq!(terminal.sha256, "285bdd2993da0d48643cde28bd44815500038f2cbc9673f6e9042adbb4a516fa");
        let body = terminal.sealed().unwrap();
        assert_eq!(body["state"], "failed-needs-repair");
        assert!(body["private_output"].is_null());
        for pointer in ["/producer/InvocationID", "/producer/MainPID", "/launch_receipt_sha256"] {
            let mut foreign = sample.clone();
            *foreign.pointer_mut(pointer).unwrap() = json!("0");
            assert!(first_hourly_terminal(scope, &foreign).is_err());
        }
    }

    #[test]
    #[ignore="requires the sealed v1002 sampled E230 retry actor and actual terminal"]
    fn retained230_retry_v2_terminal_closes_exact_v1002_actor_and_rejects_v1() {
        let file=Path::new("/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1002/fleet.json");
        let fleet=Bound::new(file,"d1f94a471a2d22fafe71b628b5f7c0188fb5b2067ee9ba6625d61ba16e291d3c").json().unwrap();
        let row=fleet["active"].as_array().unwrap().iter().find(|r|r["producer"]["Id"]==retained230_99689371_retry::UNIT).unwrap();
        let hourly=first_hourly(retained230_99689371_retry::UNIT).unwrap();
        let reference=first_hourly_terminal(hourly,row).unwrap();
        assert_eq!(reference.sha256,"d816138b1d69a80cbdd41ae99fe8eb394bc3a17a3c030399027f1faf5ed491c7");
        let terminal=reference.sealed().unwrap();let boot=text(&terminal,"boot_id").unwrap();
        first_hourly_terminal_policy(hourly,row,&terminal,boot).unwrap();
        let mut bad=terminal.clone();bad["schema"]=json!("foundation-epoch230-99689371-retained-disk-terminal-v1");
        assert!(first_hourly_terminal_policy(hourly,row,&bad,boot).is_err());
        for pointer in ["/producer/InvocationID","/producer/MainPID","/launch_receipt_sha256"] {
            let mut bad=row.clone();*bad.pointer_mut(pointer).unwrap()=json!("0");
            assert!(first_hourly_terminal_policy(hourly,&bad,&terminal,boot).is_err());
        }
        assert_eq!(retained230_99689371::LAST,retained230_99689371_retry::LAST);
    }

    #[test]
    fn retained_causal229_is_discoverable_by_the_generic_roster() {
        let scope = by_unit(retained229_98994104::UNIT).expect("fourth causal229 registered");
        let hourly = first_hourly(scope.unit).expect("fourth causal229 terminal");
        assert_eq!(scope.kind, retained229_98994104::KIND);
        assert_eq!(scope.state, retained229_98994104::STATE);
        assert_eq!(scope.guard, retained229_98994104::GUARD);
        assert_eq!(hourly.terminal_unit, retained229_98994104::TERMINAL);
        assert_eq!(scope.profile_sha, retained229_98994104::PROFILE_SHA);
        assert_eq!(scope.preflight_sha, retained229_98994104::PREFLIGHT_SHA);
    }
    #[test]
    fn fifth_causal229_is_discoverable_by_the_generic_roster() {
        let scope = by_unit(fifth229_98994104::UNIT).expect("fourth causal229 registered");
        let hourly = first_hourly(scope.unit).expect("fourth causal229 terminal");
        assert_eq!(scope.kind, fifth229_98994104::KIND);
        assert_eq!(scope.state, fifth229_98994104::STATE);
        assert_eq!(scope.guard, fifth229_98994104::GUARD);
        assert_eq!(hourly.terminal_unit, fifth229_98994104::TERMINAL);
        assert_eq!(scope.profile_sha, fifth229_98994104::PROFILE_SHA);
        assert_eq!(scope.preflight_sha, fifth229_98994104::PREFLIGHT_SHA);
    }
    #[test]
    fn sixth_causal229_is_discoverable_by_the_generic_roster() {
        let scope = by_unit(sixth229_98994104::UNIT).expect("sixth causal229 registered");
        let hourly = first_hourly(scope.unit).expect("sixth causal229 terminal");
        assert_eq!(scope.kind, sixth229_98994104::KIND);
        assert_eq!(scope.state, sixth229_98994104::STATE);
        assert_eq!(scope.guard, sixth229_98994104::GUARD);
        assert_eq!(hourly.terminal_unit, sixth229_98994104::TERMINAL);
        assert_eq!(scope.profile_sha, sixth229_98994104::PROFILE_SHA);
        assert_eq!(scope.preflight_sha, sixth229_98994104::PREFLIGHT_SHA);
    }
    #[test]
    fn retained99001853_causal229_is_discoverable_by_the_generic_roster() {
        let scope = by_unit(retained229_99001853::UNIT).expect("retained 99001853 causal229 registered");
        let hourly = first_hourly(scope.unit).expect("retained 99001853 causal229 terminal");
        assert_eq!(scope.kind, retained229_99001853::KIND);
        assert_eq!(scope.state, retained229_99001853::STATE);
        assert_eq!(scope.guard, retained229_99001853::GUARD);
        assert_eq!(hourly.terminal_unit, retained229_99001853::TERMINAL);
        assert_eq!(scope.profile_sha, retained229_99001853::PROFILE_SHA);
        assert_eq!(scope.preflight_sha, retained229_99001853::PREFLIGHT_SHA);
    }
    #[test]
    fn postincident99001853_causal229_is_discoverable_by_the_generic_roster() {
        let scope = by_unit(retained229_99001853_v5::UNIT).expect("retained 99001853 causal229 registered");
        let hourly = first_hourly(scope.unit).expect("retained 99001853 causal229 terminal");
        assert_eq!(scope.kind, retained229_99001853_v5::KIND);
        assert_eq!(scope.state, retained229_99001853_v5::STATE);
        assert_eq!(scope.guard, retained229_99001853_v5::GUARD);
        assert_eq!(hourly.terminal_unit, retained229_99001853_v5::TERMINAL);
        assert_eq!(scope.profile_sha, retained229_99001853_v5::PROFILE_SHA);
        assert_eq!(scope.preflight_sha, retained229_99001853_v5::PREFLIGHT_SHA);
    }

    #[test]
    fn retained_296_split_prices_home_and_scratch_in_separate_budgets() {
        let scope = by_unit(RETAINED_128245311_296.unit).unwrap();
        let hourly = first_hourly(scope.unit).unwrap();
        assert!(scope.has_split_startup());
        assert_eq!(scope.scratch_cap + scope.receipt_disk, (12 << 30) + (192 << 20));
        assert_eq!(scope.producer_memory + scope.control_memory() + (1 << 30), 292 << 30);
        assert_eq!((scope.first, hourly.first_recorded, scope.last), (128_229_758, 128_229_758, 128_245_311));
        assert_eq!((hourly.guard_cpu, hourly.terminal_cpu, hourly.exclusive), (26, 27, "18-27,82-91"));
    }

    #[test]
    fn retained_296_successor_prices_both_home_allowances() {
        let scope = by_unit(RETAINED_128258593_296.unit).unwrap();
        let hourly = first_hourly(scope.unit).unwrap();
        assert!(scope.has_split_startup());
        assert_eq!(scope.scratch_cap, (18 << 30) + (128 << 20));
        assert_eq!(scope.receipt_disk, 128 << 20);
        assert_eq!(scope.producer_memory + scope.control_memory() + (1 << 30), 356 << 30);
        assert_eq!((scope.first, hourly.first_recorded, scope.last), (128_229_758, 128_229_758, 128_258_593));
        assert_eq!((hourly.guard_cpu, hourly.terminal_cpu, hourly.exclusive), (26, 27, "18-27,82-91"));
        assert_ne!(scope.guard, RETAINED_128245311_296.guard);
    }

    #[test]
    fn epoch230_scoped_repair_is_visible_to_the_live_roster() {
        let repair = by_unit(REPAIR_99610874_230.unit).unwrap();
        assert_eq!(repair.kind, REPAIR_99610874_230.kind);
        let watcher = first_hourly(repair.unit).unwrap();
        assert_eq!(watcher.replay.unit, repair.unit);
        let retry = by_unit(COLD_CURSOR_RETRY_99610874_230.unit).unwrap();
        let retry_watcher = first_hourly(retry.unit).unwrap();
        assert_eq!(retry_watcher.replay.unit, retry.unit);
        assert_ne!(retry.root, repair.root);
        assert_ne!(retry.state, repair.state);
        assert_ne!(retry.guard, repair.guard);
        assert_ne!(retry_watcher.terminal_unit, watcher.terminal_unit);
        assert_eq!((retry.first, retry.last), (repair.first, repair.last));
        let scratch_retry = by_unit(SCRATCH_RETRY_99610874_230.unit).unwrap();
        let scratch_watcher = first_hourly(scratch_retry.unit).unwrap();
        assert_eq!(scratch_watcher.replay.unit, scratch_retry.unit);
        assert_ne!(scratch_watcher.terminal_unit, retry_watcher.terminal_unit);
        assert_ne!(scratch_retry.root, retry.root);
        assert_ne!(scratch_retry.state, retry.state);
        assert_ne!(scratch_retry.guard, retry.guard);
        assert_eq!((scratch_retry.first, scratch_retry.last), (retry.first, retry.last));
        assert_eq!(scratch_retry.scratch_cap + scratch_retry.receipt_disk, (3 << 30) + (128 << 20));
        assert_eq!(scratch_retry.producer_memory + scratch_retry.control_memory() + (1 << 30), 163 << 30);
        let next_retry = by_unit(SCRATCH_RETRY_V4_99610874_230.unit).unwrap();
        assert_ne!(next_retry.root, scratch_retry.root);
        assert_ne!(next_retry.state, scratch_retry.state);
        assert_ne!(next_retry.guard, scratch_retry.guard);
        assert_ne!(first_hourly(next_retry.unit).unwrap().terminal_unit, scratch_watcher.terminal_unit);
        assert_eq!((next_retry.first, next_retry.last), (scratch_retry.first, scratch_retry.last));
        assert_eq!(next_retry.scratch_cap + next_retry.receipt_disk, (4 << 30) + (128 << 20));
        assert_eq!(next_retry.producer_memory + next_retry.control_memory() + (1 << 30), 195 << 30);
        let retained = by_unit(RETAINED_99618434_230.unit).unwrap();
        assert_eq!((retained.first, retained.last), (99_603_084, 99_618_434));
        assert_ne!(retained.root, next_retry.root);
        assert_ne!(retained.state, next_retry.state);
        assert_ne!(retained.guard, next_retry.guard);
        assert!(retained.has_split_startup());
        assert_eq!(retained.scratch_cap + retained.receipt_disk, (8 << 30) + (128 << 20));
        assert_eq!(retained.producer_memory + retained.control_memory() + (1 << 30), 323 << 30);
        let extended = by_unit(RETAINED_99625903_230.unit).unwrap();
        assert_eq!((extended.first, extended.last), (99_603_084, 99_625_903));
        assert!(extended.has_split_startup());
        assert_eq!(extended.scratch_cap + extended.receipt_disk, (10 << 30) + (128 << 20));
        assert_eq!(extended.producer_memory + extended.control_memory() + (1 << 30), 451 << 30);
        assert_ne!(retained.guard, extended.guard);
    }


    #[test]
    fn hourly_231_retry_charges_its_full_envelope() {
        let retry = by_unit(RETRY_EXTENSION_231.unit).unwrap();
        assert!(retry.is_hourly_231());
        assert_ne!(retry.root, EXTENSION_231.root);
        assert_ne!(retry.state, EXTENSION_231.state);
        assert_ne!(retry.guard, EXTENSION_231.guard);
        assert_eq!((retry.first, retry.last), (EXTENSION_231.first, EXTENSION_231.last));
        assert_eq!(retry.producer_memory, 144 << 30);
        assert_eq!(retry.control_memory(), 2 << 30);
        assert_eq!(retry.scratch_cap + retry.receipt_disk, 33 << 28);
    }

    #[test]
    fn hourly_231_following_charges_full_workspace_and_watcher() {
        let scope = by_unit(FOLLOWING_231.unit).unwrap();
        assert!(scope.is_hourly_231());
        assert_eq!((scope.first, scope.last), (99_803_090, 99_826_585));
        assert_eq!(scope.producer_memory, 144 << 30);
        assert_eq!(scope.control_memory(), 2 << 30);
        assert_eq!(scope.scratch_cap + scope.receipt_disk, (12 << 30) + (256 << 20));
        let next = by_unit(HOURLY_99834333_231.unit).unwrap();
        assert!(next.is_hourly_231());
        assert_eq!((next.first, next.last), (99_803_090, 99_834_333));
        assert_eq!(next.scratch_cap + next.receipt_disk, (16 << 30) + (256 << 20));
    }

    #[test]
    fn epoch231_extension_reserves_its_producer_guard_and_watcher_cores() {
        let scope = by_unit(RETAINED_99896114_231.unit).unwrap();
        assert!(scope.is_hourly_231());
        assert_eq!((scope.first, scope.last), (99_873_491, 99_896_114));
        assert_eq!(scope.producer_memory, 144 << 30);
        assert_eq!(scope.control_memory(), 2 << 30);
        assert_eq!(scope.scratch_cap + scope.receipt_disk, (12 << 30) + (256 << 20));
        let producer = units::parse_cpu_list(scope.cpus).unwrap();
        let booked = units::parse_cpu_list(RETAINED_99896114_231_CPUS).unwrap();
        let exclusive = units::parse_cpu_list(RETAINED_99896114_231_EXCLUSIVE).unwrap();
        assert_eq!(booked.difference(&producer).copied().collect::<Vec<_>>(), [7, 9]);
        assert!(booked.iter().all(|cpu| exclusive.contains(&(*cpu + 64))));
        assert!(exclusive.is_disjoint(&units::parse_cpu_list(RETAINED_99888826_231_EXCLUSIVE).unwrap()));

        let successor = by_unit(RETAINED_99911642_231.unit).unwrap();
        assert!(successor.is_hourly_231() && successor.is_adjacent_231());
        assert_eq!((successor.first, successor.last), (99_873_491, 99_911_642));
        assert_eq!(successor.cpus, scope.cpus);
        assert_eq!(successor.producer_memory + successor.control_memory(), 146 << 30);
        assert_eq!(successor.scratch_cap + successor.receipt_disk, (16 << 30) + (256 << 20));
        let next = by_unit(RETAINED_99919374_231.unit).unwrap();
        assert!(next.is_hourly_231() && next.is_adjacent_231());
        assert_eq!((next.first, next.last), (99_873_491, 99_919_374));
        assert_eq!(next.cpus, scope.cpus);
        assert_eq!(next.scratch_cap + next.receipt_disk, (20 << 30) + (256 << 20));
    }

    #[test]
    fn retained_99941839_scope_reserves_all_roles_and_new_paths() {
        let scope=by_unit(RETAINED_99941839_231.unit).unwrap();
        assert!(scope.is_hourly_231() && scope.is_adjacent_231());
        assert_eq!((scope.first,scope.last),(99_919_375,99_941_839));
        assert_eq!(scope.last-scope.first+1,22_465);
        assert_eq!(scope.producer_memory+scope.control_memory()+(1<<30),195<<30);
        assert_eq!(scope.scratch_cap+scope.receipt_disk,(16<<30)+(128<<20));
        assert_eq!(RETAINED_99941839_231_WATCHER.replay.unit,scope.unit);
        assert_eq!(RETAINED_99941839_231_WATCHER.terminal_cpu,6);
        assert_eq!(RETAINED_99941839_231_WATCHER.guard_cpu,7);
        assert_eq!(RETAINED_99941839_231_WATCHER.exclusive,"0-7,64-71");
        let selected=units::parse_cpu_list(RETAINED_99941839_231_WATCHER.exclusive).unwrap();
        assert_eq!(selected.len(),16);
        for cpu in 0..8 { assert!(selected.contains(&cpu) && selected.contains(&(cpu+64))); }
        for peer in ["8-15,72-79", "48-55,112-119"] {
            require_disjoint_cpus(231,&selected,"preserved singleton",&json!({"AllowedCPUs":peer})).unwrap();
        }
        let old=units::parse_cpu_list(RETAINED_99896114_231_EXCLUSIVE).unwrap();
        assert!(require_disjoint_cpus(231,&old,"253",&json!({"AllowedCPUs":"8-15"})).is_err());
        for cpu in ["6","70","7","71"] {
            assert!(require_disjoint_cpus(231,&selected,"occupied role",&json!({"AllowedCPUs":cpu})).is_err());
        }
        assert_ne!(scope.root,RETAINED_99934488_231.root);
        assert_ne!(scope.guard,RETAINED_99934488_231.guard);
        assert!(!scope.profile_sha.is_empty() && !scope.preflight_sha.is_empty());
    }
    #[test]
    fn retained_99958116_scope_prices_startup_once_and_preserves_noexec_profile() {
        let s=by_unit(RETAINED_99958116_231.unit).unwrap();
        assert_eq!((s.first,s.last),(99919375,99958116));
        assert_eq!(s.producer_memory,192u64<<30);
        assert_eq!(s.control_memory(),2u64<<30);
        assert_eq!(s.scratch_cap+s.receipt_disk,26038239232u64);
        assert_eq!(s.producer_memory+s.control_memory()+(1u64<<30)+retained231_99958116::STARTUP_RAM,209916526592u64);
        assert!(first_hourly(s.unit).is_none(),"node-plan route must not use static argv branch");
        let watcher=&RETAINED_99958116_231_WATCHER;
        assert_eq!((watcher.guard_cpu,watcher.terminal_cpu),(26,27));
        assert_eq!(watcher.exclusive,"16-19,26-27,80-83,90-91");
        assert_eq!(s.profile().sha256,retained231_99958116::PROFILE_SHA);
        assert!(s.is_adjacent_231());
    }
    #[test]
    fn retry_99958116_scope_prices_startup_once_and_preserves_noexec_profile() {
        let s=by_unit(RETAINED_99958116_RETRY_231.unit).unwrap();
        assert_eq!((s.first,s.last),(99919375,99958116));
        assert_eq!(s.producer_memory,192u64<<30);
        assert_eq!(s.control_memory(),2u64<<30);
        assert_eq!(s.scratch_cap+s.receipt_disk,26038239232u64);
        assert_eq!(s.producer_memory+s.control_memory()+(1u64<<30)+retained231_99958116_retry::STARTUP_RAM,209916526592u64);
        assert!(first_hourly(s.unit).is_none(),"node-plan route must not use static argv branch");
        let watcher=&RETAINED_99958116_RETRY_231_WATCHER;
        assert_eq!((watcher.guard_cpu,watcher.terminal_cpu),(26,27));
        assert_eq!(watcher.exclusive,"16-19,26-27,80-83,90-91");
        assert_eq!(s.profile().sha256,retained231_99958116_retry::PROFILE_SHA);
        assert!(s.is_adjacent_231());
    }
    #[test]
    fn retained_99950049_scope_reserves_all_roles_and_new_paths() {
        let scope=by_unit(RETAINED_99950049_231.unit).unwrap();
        assert!(scope.is_hourly_231() && scope.is_adjacent_231());
        assert_eq!((scope.first,scope.last),(99_919_375,99_950_049));
        assert_eq!(scope.last-scope.first+1,30_675);
        assert_eq!(scope.producer_memory+scope.control_memory()+(1<<30),195<<30);
        assert_eq!(scope.scratch_cap+scope.receipt_disk,(16<<30)+(128<<20));
        assert_eq!(RETAINED_99950049_231_WATCHER.replay.unit,scope.unit);
        assert_eq!(RETAINED_99950049_231_WATCHER.terminal_cpu,44);
        assert_eq!(RETAINED_99950049_231_WATCHER.guard_cpu,45);
        assert_eq!(RETAINED_99950049_231_WATCHER.exclusive,"38-45,102-109");
        let selected=units::parse_cpu_list(RETAINED_99950049_231_WATCHER.exclusive).unwrap();
        assert_eq!(selected.len(),16);
        for cpu in 38..46 { assert!(selected.contains(&cpu) && selected.contains(&(cpu+64))); }
        for peer in ["8-15,72-79", "48-55,112-119"] {
            require_disjoint_cpus(231,&selected,"preserved singleton",&json!({"AllowedCPUs":peer})).unwrap();
        }
        let old=units::parse_cpu_list(RETAINED_99896114_231_EXCLUSIVE).unwrap();
        assert!(require_disjoint_cpus(231,&old,"253",&json!({"AllowedCPUs":"8-15"})).is_err());
        for cpu in ["44","108","45","109"] {
            assert!(require_disjoint_cpus(231,&selected,"occupied role",&json!({"AllowedCPUs":cpu})).is_err());
        }
        assert_ne!(scope.root,RETAINED_99934488_231.root);
        assert_ne!(scope.guard,RETAINED_99934488_231.guard);
        assert!(!scope.profile_sha.is_empty() && !scope.preflight_sha.is_empty());
    }

    #[test]
    fn retained_99934488_scope_reserves_its_actual_window_and_roles() {
        let scope = by_unit(RETAINED_99934488_231.unit).unwrap();
        assert!(scope.is_hourly_231() && scope.is_adjacent_231());
        assert_eq!((scope.first, scope.last), (99_919_375, 99_934_488));
        assert_eq!(scope.last - scope.first + 1, 15_114);
        assert_eq!(scope.cpus, "0-5");
        assert_eq!(scope.scratch_cap + scope.receipt_disk, (8 << 30) + (128 << 20));
        assert_eq!(scope.producer_memory + scope.control_memory() + (1 << 30), 195 << 30);
        assert_ne!(scope.state, DIRECT_99926737_231.state);
    }

    #[test]
    fn adjacent_230_split_reserves_home_separately_from_noswap_scratch() {
        let scope = by_unit(ADJACENT_99587581_230.unit).unwrap();
        let hourly = first_hourly(scope.unit).unwrap();
        assert_eq!((scope.first, hourly.first_recorded, scope.last), (99_579_783, 99_579_783, 99_587_581));
        assert_eq!(scope.scratch_cap + scope.receipt_disk, (8 << 30) + (128 << 20));
        assert_eq!(scope.producer_memory + scope.control_memory() + (1 << 30), 195 << 30);
        assert_eq!((scope.cpus, hourly.guard_cpu, hourly.terminal_cpu), ("56-63", 6, 11));
    }

    #[test]
    fn held_296_retains_the_full_protected_envelope_through_the_hourly_lifecycle() {
        let replay = by_unit(HELD_128186873_296.unit).unwrap();
        let hourly = first_hourly(replay.unit).unwrap();
        assert!(!replay.is_codec_window_296());
        assert_eq!((replay.first, hourly.first_recorded, replay.last), (128_164_854, 128_164_854, 128_186_873));
        assert_eq!(replay.scratch_cap + replay.receipt_disk, 120_326_193_152);
        assert_eq!(replay.producer_memory + replay.control_memory() + (1 << 30), 176_429_203_456);
        assert_eq!((replay.cpus, hourly.guard_cpu, hourly.terminal_cpu), ("18-25", 26, 27));
        assert_eq!(hourly.exclusive, "18-27,82-91");
    }

    #[test]
    fn adjacent_296_uses_the_verified_seam_and_retains_the_protected_envelope() {
        for (prior, successor, last, cap, profile_name) in [
            (&HELD_128186873_296, &ADJACENT_128193392_296, 128_193_392, 112, "profile.json"),
            (&ADJACENT_128193392_296, &ADJACENT_128199943_296, 128_199_943, 104, "profile-104G-native.json"),
            (&ADJACENT_128199943_296, &ADJACENT_128207919_296, 128_207_919, 104, "profile.json"),
            (&ADJACENT_128207919_296, &ADJACENT_128215124_296, 128_215_124, 94, "profile.json"),
            (&ADJACENT_128215124_296, &ADJACENT_128221989_296, 128_221_989, 94, "profile.json"),
            (&ADJACENT_128221989_296, &ADJACENT_128229757_296, 128_229_757, 94, "profile-guard-bound.json"),
            (&ADJACENT_128229757_296, &ADJACENT_128237150_296, 128_237_150, 100, "profile-guard-bound.json"),
        ] {
            let replay = by_unit(successor.unit).unwrap();
            let hourly = first_hourly(replay.unit).unwrap();
            assert_eq!((replay.first, hourly.first_recorded, replay.last), (prior.last + 1, prior.last + 1, last));
            assert_eq!(replay.scratch_cap + replay.receipt_disk, (cap << 30) + (64 << 20));
            assert_eq!(replay.producer_memory + replay.control_memory() + (1 << 30), 176_429_203_456);
            assert_eq!((replay.cpus, hourly.guard_cpu, hourly.terminal_cpu), ("18-25", 26, 27));
            assert_eq!(hourly.exclusive, "18-27,82-91");
            assert_eq!(replay.profile().path, Path::new(replay.state).join(profile_name));
        }
    }

    #[test]
    fn focused_guard_stems_allow_service_and_timer_lookup() {
        for scope in SCOPES {
            assert!(
                !scope.guard.ends_with(".service") && !scope.guard.ends_with(".timer"),
                "expected a guard unit stem for {}",
                scope.unit
            );
        }
    }

    #[test]
    fn overlap_requires_exact_writable_no_swap_tmpfs() {
        let line = "29 1 0:47 / /scope/work/scratch rw,nosuid,nodev - tmpfs tmpfs rw,size=134217728k,noswap";
        assert!(overlap_private_tmpfs("/scope/work/scratch", line));
        assert!(!overlap_private_tmpfs("/scope/work", line));
        assert!(!overlap_private_tmpfs(
            "/scope/work/scratch",
            &line.replace(",noswap", "")
        ));
        assert!(!overlap_private_tmpfs(
            "/scope/work/scratch",
            &line.replace("rw,nosuid", "ro,nosuid")
        ));
        assert!(!overlap_private_tmpfs(
            "/scope/work/scratch",
            &line.replace("- tmpfs ", "- ext4 ")
        ));
    }

    #[test]
    fn overlap_prices_simultaneous_tmpfs_and_resident_output() {
        assert_eq!(
            OVERLAP_266.producer_memory + OVERLAP_266.control_memory() + (1 << 30),
            258 << 30
        );
        assert_eq!(
            OVERLAP_266.scratch_cap + OVERLAP_266.receipt_disk,
            17_448_304_640
        );
        assert_eq!(OVERLAP_266.last - OVERLAP_266.first + 1, 6267);
    }
}

pub(super) fn second_hourly_drained(n: &mut Native) -> Result<()> {
    let state = Path::new(SECOND_HOURLY_230.state);
    let terminal = Bound::new(state.join("terminal.json"),
        "2ed2322cffebec1575bc9ba4dea1894e9e710c3b970c9db504153869f70a9b56").sealed()?;
    let launch = Bound::new(state.join("cadence-registration.json"),
        "c2aea886494f66ed6e2077422894abf68f644a346181da989ac869d9aba43cac");
    let registered = launch.sealed()?;
    let invocation = "a0a94d2d42984804877c1a80fc934585";
    ensure!(
        terminal["schema"] == "foundation-epoch230-middle-hourly-second-terminal-v1"
            && terminal["unit"] == SECOND_HOURLY_230.unit
            && terminal["state"] == "local-segment-committed"
            && terminal["launch"] == json!(launch)
            && terminal["invocation_id"] == invocation
            && terminal["checkpoint"]["slot"] == SECOND_HOURLY_230.last
            && terminal["guard_drained"] == true
            && registered["unit"] == SECOND_HOURLY_230.unit
            && registered["invocation_id"] == invocation,
        "epoch 230 replacement lacks the exact prior terminal and launch"
    );
    drained(n, SECOND_HOURLY_230.unit, SECOND_HOURLY_230.guard, invocation)
}

pub(super) fn first_7871_drained(n: &mut Native) -> Result<Bound> {
    let reference = Bound::new(Path::new(FIRST_7871_230.state).join("terminal.json"),
        "16d546332a37fccd20a7b2609908288b426276a01908c6e255db886aba6ea8d2");
    let receipt = reference.sealed()?;
    let invocation = "02b7dd1683d24efbabf6b5c2f8ff6a43";
    ensure!(
        receipt["schema"] == "foundation-epoch230-first-7871-terminal-v1"
            && receipt["unit"] == FIRST_7871_230.unit
            && receipt["invocation_id"] == invocation
            && receipt["state"] == "local-segment-committed"
            && receipt["guard_drained"] == true
            && receipt["checkpoint"]["slot"] == FIRST_7871_230.last,
        "epoch 230 checkpoint window requires the verified closure of its predecessor"
    );
    drained(n, FIRST_7871_230.unit, FIRST_7871_230.guard, invocation)?;
    Ok(reference)
}

fn v1627_terminal_matches(
    row: &Value,
    receipt: &Value,
    terminal: &Value,
    launch: &Bound,
    boot: &str,
) -> Result<()> {
    let pid = text(&row["producer"], "MainPID")?.parse::<u64>()?;
    ensure!(
        row["epoch"] == V1627_230.epoch
            && row["phase"] == "diagnostic-qualification"
            && row["producer"]["Id"] == V1627_230.unit
            && row["producer"]["InvocationID"] == V1627_INVOCATION
            && row["launch_receipt"] == json!(launch.path)
            && row["launch_receipt_sha256"] == launch.sha256
            && receipt["schema"] == "foundation-epoch230-v1627-private-drain-v1"
            && receipt["unit"] == V1627_230.unit
            && receipt["invocation_id"] == V1627_INVOCATION
            && receipt["state"] == "local-segment-committed"
            && receipt["launch"] == json!(launch)
            && receipt["guard_drained"] == true
            && receipt["publication_authorized"] == false
            && terminal["schema"] == "foundation-epoch230-v1627-private-terminal-evidence-v1"
            && terminal["epoch"] == V1627_230.epoch
            && terminal["unit"] == V1627_230.unit
            && terminal["invocation_id"] == V1627_INVOCATION
            && terminal["launch"] == json!(launch)
            && terminal["producer_pid"] == pid
            && terminal["boot_id"] == boot
            && terminal["producer_drained"] == true
            && terminal["producer_exit_status"] == 0
            && terminal["native_manifest_complete_verified"] == true
            && terminal["first_slot"] == V1627_230.first
            && terminal["last_slot"] == V1627_230.last
            && terminal["slot_count"] == V1627_230.last - V1627_230.first + 1
            && terminal["terminal_checkpoint"]["slot"] == V1627_230.last
            && terminal["archive"]["path"] == V1627_ARCHIVE
            && terminal["publication_authorized"] == false,
        "closed epoch 230 evidence does not bind the sampled v1.6.27 window"
    );
    Ok(())
}

pub(super) fn v1627_230_drained(n: &mut Native, row: &Value) -> Result<Option<Bound>> {
    let state = Path::new(V1627_230.state);
    let path = state.join("terminal.json");
    if !path.try_exists()? {
        return Ok(None);
    }
    let reference = Bound::new(&path, hash(&path)?);
    let receipt = reference.sealed()?;
    let launch = Bound::new(state.join("cadence-registration.json"), V1627_LAUNCH_SHA);
    launch.sealed()?;
    let terminal_ref = binding(&receipt["native_terminal"])?;
    ensure!(
        terminal_ref.path == Path::new(V1627_TERMINAL),
        "foreign epoch 230 v1.6.27 terminal evidence"
    );
    let terminal = terminal_ref.sealed()?;
    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?;
    v1627_terminal_matches(row, &receipt, &terminal, &launch, &boot.trim().replace('-', ""))?;
    check_terminal_output(Path::new(V1627_ARCHIVE), &terminal["archive"])?;
    drained(n, V1627_230.unit, V1627_230.guard, V1627_INVOCATION)?;
    Ok(Some(reference))
}

pub(super) fn window_230_drained(n: &mut Native, row: &Value) -> Result<Option<Bound>> {
    let (spec, invocation, launch_sha, terminal_path, drain_schema, terminal_schema) =
        match text(&row["producer"], "Id")? {
            unit if unit == SUCCESSOR_REPLAY_230.unit => (
                &SUCCESSOR_REPLAY_230,
                "83570f51464941abad92787617653423",
                "043da087225df5553bb91007b97e857d4d43549747f5953e8774bb7f7a6e9ad5",
                "/var/lib/jetstreamer/horizon230-successor-terminal-collector-v1/evidence/terminal-evidence.json",
                "foundation-epoch230-successor-drain-v1",
                "foundation-epoch230-successor-terminal-evidence-v1",
            ),
            unit if unit == FOLLOWING_REPLAY_230.unit => (
                &FOLLOWING_REPLAY_230,
                text(&row["producer"], "InvocationID")?,
                text(row, "launch_receipt_sha256")?,
                "/var/lib/jetstreamer/horizon230-following-terminal-collector-v1/evidence/terminal-evidence.json",
                "foundation-epoch230-following-drain-v1",
                "foundation-epoch230-following-terminal-evidence-v1",
            ),
            unit if unit == FOLLOWING_99532078_230.unit => (
                &FOLLOWING_99532078_230,
                text(&row["producer"], "InvocationID")?,
                text(row, "launch_receipt_sha256")?,
                "/var/lib/jetstreamer/horizon230-following-99532078-terminal-collector-v1/evidence/terminal-evidence.json",
                "foundation-epoch230-following-99532078-drain-v1",
                "foundation-epoch230-following-99532078-terminal-evidence-v1",
            ),
            unit if unit == FOLLOWING_99540161_230.unit => (
                &FOLLOWING_99540161_230,
                text(&row["producer"], "InvocationID")?,
                text(row, "launch_receipt_sha256")?,
                "/var/lib/jetstreamer/horizon230-following-99540161-terminal-collector-v1/evidence/terminal-evidence.json",
                "foundation-epoch230-following-99540161-drain-v1",
                "foundation-epoch230-following-99540161-terminal-evidence-v1",
            ),
            unit if unit == FOLLOWING_99547701_230.unit => (
                &FOLLOWING_99547701_230,
                text(&row["producer"], "InvocationID")?,
                text(row, "launch_receipt_sha256")?,
                "/var/lib/jetstreamer/horizon230-following-99547701-terminal-collector-v1/evidence/terminal-evidence.json",
                "foundation-epoch230-following-99547701-drain-v1",
                "foundation-epoch230-following-99547701-terminal-evidence-v1",
            ),
            unit if unit == FOLLOWING_99556007_230.unit => (
                &FOLLOWING_99556007_230,
                text(&row["producer"], "InvocationID")?,
                text(row, "launch_receipt_sha256")?,
                "/var/lib/jetstreamer/horizon230-following-99556007-terminal-collector-v1/evidence/terminal-evidence.json",
                "foundation-epoch230-following-99556007-drain-v1",
                "foundation-epoch230-following-99556007-terminal-evidence-v1",
            ),
            unit if unit == RETRY_NEXT_V1627_230.unit => (
                &RETRY_NEXT_V1627_230,
                "a90c6797427a495894f69eb5b496767f",
                "ef63ef51cdc5c44a7315b56f9696116295090b06e55db806261c56c40f5bc20d",
                "/var/lib/jetstreamer/horizon230-next-v1627-retry-terminal-collector-v2/evidence/terminal-evidence.json",
                "foundation-epoch230-next-v1627-retry-drain-v2",
                "foundation-epoch230-next-v1627-retry-terminal-evidence-v2",
            ),
            _ => bail!("foreign epoch 230 window"),
        };
    let state = Path::new(spec.state);
    let path = state.join("terminal.json");
    if !path.try_exists()? {
        return Ok(None);
    }
    let reference = Bound::new(&path, hash(&path)?);
    let receipt = reference.sealed()?;
    let launch = Bound::new(state.join("cadence-registration.json"), launch_sha);
    launch.sealed()?;
    let terminal_ref = binding(&receipt["native_terminal"])?;
    ensure!(terminal_ref.path == Path::new(terminal_path), "foreign epoch 230 window terminal");
    let terminal = terminal_ref.sealed()?;
    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?.trim().replace('-', "");
    let pid = text(&row["producer"], "MainPID")?.parse::<u64>()?;
    ensure!(
        row["epoch"] == spec.epoch
            && row["phase"] == "diagnostic-qualification"
            && row["producer"]["Id"] == spec.unit
            && row["producer"]["InvocationID"] == invocation
            && row["launch_receipt"] == json!(launch.path)
            && row["launch_receipt_sha256"] == launch.sha256
            && receipt["schema"] == drain_schema
            && receipt["state"] == "local-segment-committed"
            && receipt["epoch"] == spec.epoch
            && receipt["unit"] == spec.unit
            && receipt["invocation_id"] == invocation
            && receipt["launch"] == json!(launch)
            && receipt["guard_drained"] == true
            && receipt["publication_authorized"] == false
            && terminal["schema"] == terminal_schema
            && terminal["epoch"] == spec.epoch
            && terminal["unit"] == spec.unit
            && terminal["invocation_id"] == invocation
            && terminal["producer_pid"] == pid
            && terminal["boot_id"] == boot
            && terminal["launch"] == json!(launch)
            && terminal["producer_exit_status"] == 0
            && terminal["producer_drained"] == true
            && terminal["native_manifest_complete_verified"] == true
            && terminal["first_slot"] == spec.first
            && terminal["last_slot"] == spec.last
            && terminal["slot_count"] == spec.last - spec.first + 1
            && terminal["terminal_checkpoint"]["slot"] == spec.last
            && if spec.is_following_230() || spec.unit == SUCCESSOR_REPLAY_230.unit {
                terminal["adjacent_checkpoints"]["bootstrap_consensus_fields_match"] == true
                    && terminal["adjacent_checkpoints"]["terminal_blockhash_matches"] == true
            } else {
                terminal["adjacent_checkpoints"]["consensus_fields_match"] == true
            }
            && terminal["publication_authorized"] == false,
        "closed epoch 230 window no longer binds the accepted fleet and verified endpoint"
    );
    let archive = Path::new(spec.root)
        .join(format!("work/output/epoch-230-slots-{}-{}.jet", spec.first, spec.last));
    check_terminal_output(&archive, &terminal["archive"])?;
    check_terminal_output(&archive.with_extension("jet.segment.json"), &terminal["segment_manifest"])?;
    drained(n, spec.unit, spec.guard, invocation)?;
    Ok(Some(reference))
}

pub(super) fn following_230_predecessor(n: &mut Native, source: &Value) -> Result<Bound> {
    let (spec, drain_schema, terminal_path, terminal_schema) =
        if source["schema"] == "foundation-epoch230-99563895-finalized-window-v1" {
            (
                &FOLLOWING_99547701_230,
                "foundation-epoch230-following-99547701-drain-v1",
                "/var/lib/jetstreamer/horizon230-following-99547701-terminal-collector-v1/evidence/terminal-evidence.json",
                "foundation-epoch230-following-99547701-terminal-evidence-v1",
            )
        } else if source["schema"] == "foundation-epoch230-99556007-finalized-window-v1" {
            (
                &FOLLOWING_99540161_230,
                "foundation-epoch230-following-99540161-drain-v1",
                "/var/lib/jetstreamer/horizon230-following-99540161-terminal-collector-v1/evidence/terminal-evidence.json",
                "foundation-epoch230-following-99540161-terminal-evidence-v1",
            )
        } else if source["schema"] == "foundation-epoch230-99547701-finalized-window-v1" {
            (
                &FOLLOWING_99532078_230,
                "foundation-epoch230-following-99532078-drain-v1",
                "/var/lib/jetstreamer/horizon230-following-99532078-terminal-collector-v1/evidence/terminal-evidence.json",
                "foundation-epoch230-following-99532078-terminal-evidence-v1",
            )
        } else if source["schema"] == "foundation-epoch230-99540161-finalized-window-v1" {
            (
                &FOLLOWING_REPLAY_230,
                "foundation-epoch230-following-drain-v1",
                "/var/lib/jetstreamer/horizon230-following-terminal-collector-v1/evidence/terminal-evidence.json",
                "foundation-epoch230-following-terminal-evidence-v1",
            )
        } else {
            (
                &SUCCESSOR_REPLAY_230,
                "foundation-epoch230-successor-drain-v1",
                "/var/lib/jetstreamer/horizon230-successor-terminal-collector-v1/evidence/terminal-evidence.json",
                "foundation-epoch230-successor-terminal-evidence-v1",
            )
        };
    let drain = binding(&source["predecessor_drain"])?;
    ensure!(drain.path == Path::new(spec.state).join("terminal.json"), "foreign epoch 230 preceding drain");
    let receipt = drain.sealed()?;
    let native = binding(&receipt["native_terminal"])?;
    let terminal = native.sealed()?;
    let invocation = text(&receipt, "invocation_id")?;
    let edge = &terminal["terminal_checkpoint"];
    let bootstrap = &source["bootstrap"];
    let successor = [FOLLOWING_99540161_230.unit, FOLLOWING_99547701_230.unit].contains(&spec.unit);
    let bootstrap_slot = if successor { &source["native_bootstrap_consensus"]["slot"] } else { &bootstrap["slot"] };
    let finalized_blockhash = if successor {
        &source["first_finalized"]["block"]["previousBlockhash"]
    } else {
        &bootstrap["finalized_blockhash"]
    };
    ensure!(
        receipt["schema"] == drain_schema
            && receipt["unit"] == spec.unit
            && receipt["guard_drained"] == true
            && receipt["state"] == "local-segment-committed"
            && receipt["publication_authorized"] == false
            && source[if successor { "predecessor_native_terminal" } else { "predecessor_terminal" }] == json!(native)
            && native.path == Path::new(terminal_path)
            && terminal["schema"] == terminal_schema
            && terminal["unit"] == spec.unit
            && terminal["invocation_id"] == invocation
            && terminal["launch"] == receipt["launch"]
            && terminal["producer_exit_status"] == 0
            && terminal["producer_drained"] == true
            && terminal["native_manifest_complete_verified"] == true
            && terminal["first_slot"] == spec.first
            && terminal["last_slot"] == spec.last
            && terminal["slot_count"] == spec.last - spec.first + 1
            && terminal["publication_authorized"] == false
            && edge["slot"] == spec.last
            && &edge["slot"] == bootstrap_slot
            && edge["slot_complete"] == true
            && if spec.unit == FOLLOWING_REPLAY_230.unit {
                edge["accounts_hash"] == "8nNV7U6BVy4XyiwETZ4AAwqniFM7HsSb3e8uBt2s81Sf"
            } else if spec.unit == FOLLOWING_99532078_230.unit || successor {
                edge == &source["native_bootstrap_consensus"]
            } else {
                edge["accounts_hash"] == bootstrap["accounts_hash"]
            }
            && &edge["last_blockhash"] == finalized_blockhash,
        "epoch 230 preceding drain does not prove the next bootstrap"
    );
    let archive = Path::new(spec.root)
        .join(format!("work/output/epoch-230-slots-{}-{}.jet", spec.first, spec.last));
    check_terminal_output(&archive, &terminal["archive"])?;
    check_terminal_output(&archive.with_extension("jet.segment.json"), &terminal["segment_manifest"])?;
    drained(n, spec.unit, spec.guard, invocation)?;
    Ok(drain)
}

fn check_terminal_output(path: &Path, output: &Value) -> Result<()> {
    let archive = fs::symlink_metadata(path)?;
    let identity = &output["identity"];
    let nanos =
        |seconds: i64, fraction: i64| seconds.checked_mul(1_000_000_000)?.checked_add(fraction);
    ensure!(
        output["path"] == json!(path)
            && archive.is_file()
            && archive.dev() == num(identity, "device")?
            && archive.ino() == num(identity, "inode")?
            && archive.len() == num(identity, "bytes")?
            && nanos(archive.mtime(), archive.mtime_nsec()).context("archive mtime overflow")?
                == identity["mtime_ns"].as_i64().context("archive mtime missing")?
            && nanos(archive.ctime(), archive.ctime_nsec()).context("archive ctime overflow")?
                == identity["ctime_ns"].as_i64().context("archive ctime missing")?,
        "retained terminal output changed after verification: {}", path.display()
    );
    Ok(())
}

const ADJACENT_230_INVOCATION: &str = "f7f7aec34ae04d10bf41261ec552273b";
const ADJACENT_230_LAUNCH_SHA: &str =
    "aeaa1889903df19f737eed77bcd38e0df66f61b268ee1b38afe834b6bb28964f";
const ADJACENT_230_TERMINAL: &str =
    "/var/lib/jetstreamer/horizon230-adjacent-terminal-collector-state-v1/evidence/terminal-evidence.json";
const ADJACENT_230_ARCHIVE: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99445304-v1/work/output/epoch-230-slots-99445305-99461591.jet";

fn adjacent_230_terminal_matches(row: &Value, terminal: &Value, launch: &Bound, boot: &str) -> Result<()> {
    let pid = text(&row["producer"], "MainPID")?.parse::<u64>()?;
    ensure!(
        row["epoch"] == 230
            && row["phase"] == "diagnostic-qualification"
            && row["producer"]["Id"] == ADJACENT_230.unit
            && row["producer"]["InvocationID"] == ADJACENT_230_INVOCATION
            && row["launch_receipt"] == json!(launch.path)
            && row["launch_receipt_sha256"] == launch.sha256
            && terminal["schema"] == "foundation-epoch230-adjacent-private-terminal-evidence-v1"
            && terminal["epoch"] == 230
            && terminal["unit"] == ADJACENT_230.unit
            && terminal["invocation_id"] == ADJACENT_230_INVOCATION
            && terminal["producer_pid"] == pid
            && terminal["boot_id"] == boot
            && terminal["launch"] == json!(launch)
            && terminal["producer_exit_status"] == 0
            && terminal["producer_drained"] == true
            && terminal["native_manifest_complete_verified"] == true
            && terminal["first_slot"] == ADJACENT_230.first
            && terminal["last_slot"] == ADJACENT_230.last
            && terminal["slot_count"] == ADJACENT_230.last - ADJACENT_230.first + 1
            && terminal["terminal_checkpoint"]["slot"] == ADJACENT_230.last
            && terminal["publication_authorized"] == false,
        "closed epoch 230 evidence does not bind the sampled adjacent window"
    );
    Ok(())
}

pub(super) fn adjacent_230_drained(n: &mut Native, row: &Value) -> Result<Option<Bound>> {
    let path = Path::new(ADJACENT_230_TERMINAL);
    if !path.try_exists()? {
        return Ok(None);
    }
    let reference = Bound::new(path, hash(path)?);
    let terminal = reference.sealed()?;
    let launch = Bound::new(
        Path::new(ADJACENT_230.state).join("cadence-registration.json"),
        ADJACENT_230_LAUNCH_SHA,
    );
    launch.sealed()?;
    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?.trim().replace('-', "");
    adjacent_230_terminal_matches(row, &terminal, &launch, &boot)?;
    check_terminal_output(Path::new(ADJACENT_230_ARCHIVE), &terminal["archive"])?;
    check_terminal_output(
        Path::new(&format!("{ADJACENT_230_ARCHIVE}.segment.json")),
        &terminal["segment_manifest"],
    )?;
    drained(n, ADJACENT_230.unit, ADJACENT_230.guard, ADJACENT_230_INVOCATION)?;
    Ok(Some(reference))
}

pub(super) fn next_v1627_predecessor(n: &mut Native) -> Result<Bound> {
    let reference = Bound::new(
        Path::new(V1627_230.state).join("terminal.json"),
        "db618cf906b39ffe64f80b7a0c90febaa4d54054cac4a74e2fed12cea772846e",
    );
    let receipt = reference.sealed()?;
    let native_ref = binding(&receipt["native_terminal"])?;
    let native = native_ref.sealed()?;
    ensure!(
        receipt["unit"] == V1627_230.unit
            && receipt["invocation_id"] == V1627_INVOCATION
            && receipt["guard_drained"] == true
            && receipt["state"] == "local-segment-committed"
            && native_ref.path == Path::new(V1627_TERMINAL)
            && native["invocation_id"] == V1627_INVOCATION
            && native["last_slot"] == NEXT_V1627_230.first - 1
            && native["terminal_checkpoint"]["slot"] == NEXT_V1627_230.first - 1
            && native["native_manifest_complete_verified"] == true,
        "next epoch 230 window lacks its verified v1.6.27 predecessor"
    );
    check_terminal_output(Path::new(V1627_ARCHIVE), &native["archive"])?;
    drained(n, V1627_230.unit, V1627_230.guard, V1627_INVOCATION)?;
    Ok(reference)
}

pub(super) fn window_266_drained(
    n: &mut Native,
    spec: &Focused,
    row: Option<&Value>,
) -> Result<Option<Bound>> {
    let state = Path::new(spec.state);
    let path = state.join("terminal.json");
    if !path.try_exists()? {
        return Ok(None);
    }
    let launch_path = state.join("cadence-registration.json");
    let (launch_identity, native, accounts_hash) = match spec.unit {
        unit if unit == WINDOW_266.unit => (
            Some(("b092a57c368a46a6bb367359b9fd7aae", "6a60c3ca7b40c7b7ef9e7f6235b1168ad2dc863a60ca49aa4dff993da94b7e73")),
            "/var/lib/jetstreamer/horizon266-window-terminal-collector-v1/evidence/terminal-evidence.json",
            "GqAWTNQiWMCFTZLC1N3SXe2NmykFDcMQdn4Saj4ALSCA",
        ),
        unit if unit == SUCCESSOR_WINDOW_266.unit => (
            Some(("30d5c22c2aeb486f9936264b89c33008", SUCCESSOR_WINDOW_266_LAUNCH_SHA)),
            "/var/lib/jetstreamer/horizon266-successor-window-terminal-collector-v1/evidence/terminal-evidence.json",
            "6yDbxQ1pi5QgyLa7byJ7SnRRbh3ekSHeYkSVUDCnbyDt",
        ),
        unit if unit == FOLLOWING_WINDOW_266_RETRY.unit => (
            Some(("668494c0315b4be4b0ca87038ac3b90d", "8761e063a74800dd3f9471281e707be178609ce1882f10b8655813a716eeb1ab")),
            "/var/lib/jetstreamer/horizon266-following-window-terminal-collector-v2/evidence/terminal-evidence.json",
            "2P1wpm3BgAxTEZ13B5dFR6iWvqiN63LLNV6Yf61Qw9Zd",
        ),
        unit if unit == NEXT_HOURLY_266.unit => (
            Some(("43d0badea84e4a57b828bcd109378729", "c1584b4094253f9088f3f19013564198bfc96715bf36fff91258dd69f85365e6")),
            "/var/lib/jetstreamer/horizon266-next-hourly-terminal-collector-v1/evidence/terminal-evidence.json",
            "CbR9xSYoPYqfHU4C4MpbmxqkWUv8sSU9Dw1h12qGPhUa",
        ),
        unit if unit == WINDOW_114961313.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-114961313-terminal-v1/evidence/terminal-evidence.json",
            "DSH75T3DpX9nXbwYY78aZZ6kQAZfw7432Y4hCrGjtawB",
        ),
        unit if unit == WINDOW_114971743.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-114971743-terminal-v1/evidence/terminal-evidence.json",
            "7GkhX111JribRLqYn7jxpGsdMJ9jQ39PAHq1G19LEtpU",
        ),
        unit if unit == WINDOW_114977106.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-114977106-terminal-v1/evidence/terminal-evidence.json",
            "AorZZVBhV5QwCTCUPb9h2R12Y8eRT8XuQSKvJ1Mo7tcU",
        ),
        unit if unit == WINDOW_114982600.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-114982600-terminal-v1/evidence/terminal-evidence.json",
            "98SMhQ52XTxF65FZAwAoKUtxJ8jCo3ZoanQFzLguo36T",
        ),
        unit if unit == WINDOW_114988960.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-114988960-terminal-v1/evidence/terminal-evidence.json",
            "D8ceQyp4gagBVCsaBz4FhvKiKM5Wd8SppnpfDKp4jzUJ",
        ),
        unit if unit == WINDOW_114995346.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-114995346-terminal-v1/evidence/terminal-evidence.json",
            "2MfRz5YBXrBQweAQxe6jRG3hxwdgiToAvTJCiMJ8ecYC",
        ),
        unit if unit == BRIDGE_115002263.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115002263-bridge-terminal-v1/evidence/terminal-evidence.json",
            "7kSP4Ua3n39nQpXxsgTUBtx8YeN2Reg1fvCdXp4ApWhv",
        ),
        unit if unit == EXTENSION_115028054.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115028054-extension-terminal-v1/evidence/terminal-evidence.json",
            "2CN83zaBHyFn6NKwXovnvHJNstYg5hi1wFhWFf6C9ZJ3",
        ),
        unit if unit == EXTENSION_115034707.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115034707-extension-terminal-v1/evidence/terminal-evidence.json",
            "BqzFyofZnK3d4qCC66QmyUMXK4M5pa4jdUGbKgB4bDa3",
        ),
        unit if unit == EXTENSION_115040225.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115040225-extension-terminal-v1/evidence/terminal-evidence.json",
            "4pPEm81HaDTPpFra9M2E5YSVFPth8jsQoDuJ7zYCrNU1",
        ),
        unit if unit == EXTENSION_115046201.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115046201-extension-terminal-v1/evidence/terminal-evidence.json",
            "4z9rJiohpdsxBn5YedwmuWu5kWrTcMjLD8EZo7fGCDxG",
        ),
        unit if unit == EXTENSION_115052244.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115052244-extension-terminal-v1/evidence/terminal-evidence.json",
            "6vMEqAEPs5so4MwwToiRDmbYgBN7wDioU45FuebXt96L",
        ),
        unit if unit == EXTENSION_115057217.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115057217-extension-terminal-v1/evidence/terminal-evidence.json",
            "AAsk2zpcxJvoXpFj1gZFZqYbAyEDKTBcZuZCqtwg2YyQ",
        ),
        unit if unit == ADJACENT_115069270.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115069270-adjacent-terminal-v1/evidence/terminal-evidence.json",
            "9mTEB3aJ8iY92cyEHXHBBBza5dzRPAM2wz133aSZqA2L",
        ),
        unit if unit == RETAINED_115075012.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115075012-retained-terminal-v1/evidence/terminal-evidence.json",
            "33HtF4Qcx1mXxxYHJAknoeCcZhnS4qVjLTcav7opedde",
        ),
        unit if unit == RETAINED_115080914.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115080914-retained-terminal-v1/evidence/terminal-evidence.json",
            "DutJzuPYENNpPkk8eMXmhaniAq8pyTENs7X9d8cKDcLB",
        ),
        unit if unit == RETAINED_115087500.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115087500-retained-terminal-v1/evidence/terminal-evidence.json",
            "H9JrEP4Yj2ZJkFYax2NCyL5iDevku1kBhbpdCCiXuKEL",
        ),
        unit if unit == RETAINED_115093827.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115093827-retained-terminal-v1/evidence/terminal-evidence.json",
            "CvhcXBJCoZLFrCQX4tCHNv9Lp1SdkvqrQH3hvediUJ1u",
        ),
        unit if unit == RETAINED_115100605.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115100605-retained-terminal-v1/evidence/terminal-evidence.json",
            "9WWMXJLpgsQDFGjze976udJC9P87FAT2YBTfHNRFhBW9",
        ),
        unit if unit == RETAINED_115107409.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115107409-retained-terminal-v1/evidence/terminal-evidence.json",
            "E4Pf9jT1ZA4tdMd4V44MmNQim9PDpM1gyFDYg7tnnout",
        ),
        unit if unit == RETAINED_115114663.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115114663-retained-terminal-v1/evidence/terminal-evidence.json",
            "FMwq43eoQ74Ypx6fnMvjiR5cafxeiQWU2pzZgtEsNMPd",
        ),
        unit if unit == RETRY_RETAINED_115107409.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115107409-retained-terminal-v2/evidence/terminal-evidence.json",
            "E4Pf9jT1ZA4tdMd4V44MmNQim9PDpM1gyFDYg7tnnout",
        ),
        unit if unit == EXTENSION_115063169.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115063169-extension-terminal-v1/evidence/terminal-evidence.json",
            "6VJt67hSp1TgfuqSSHriXqsx484zVRW1gaEygACScBUP",
        ),
        unit if unit == EXTENSION_115021104.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115021104-extension-terminal-v1/evidence/terminal-evidence.json",
            "7DLvNhGzDpx9Hn2pLCDoHrBVxKjcbcbofB8rGt8aD1cW",
        ),
        unit if unit == EXTENSION_115013869.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115013869-extension-terminal-v1/evidence/terminal-evidence.json",
            "AkwU15QTVV3SPLkY4d2Vhv8TUo9JwVm5uWnAbqZxRq7N",
        ),
        unit if unit == EXTENSION_115008107.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-115008107-extension-terminal-v1/evidence/terminal-evidence.json",
            "82YD1gpGGGyRAjTnZSrjMjFDmqGEcXprd68MXQbiMPPF",
        ),
        unit if unit == WINDOW_114966869.unit => (
            None,
            "/var/lib/jetstreamer/horizon266-window-114966869-terminal-v1/evidence/terminal-evidence.json",
            "HaypPSnY5mSwnVXTysfq3CGjHNdoX9ZFNS8eWn9gB91d",
        ),
        _ => bail!("unsupported epoch 266 checkpoint window"),
    };
    let reference = Bound::new(&path, hash(&path)?);
    if spec.unit == FOLLOWING_WINDOW_266_RETRY.unit {
        ensure!(reference.sha256 == FOLLOWING_WINDOW_266_DRAIN_SHA, "epoch 266 predecessor drain changed");
    }
    if spec.unit == NEXT_HOURLY_266.unit {
        ensure!(reference.sha256 == NEXT_HOURLY_266_DRAIN_SHA, "epoch 266 hourly drain changed");
    }
    let receipt = reference.sealed()?;
    let launch = match launch_identity {
        Some((_, launch_sha)) => Bound::new(&launch_path, launch_sha),
        None => Bound::new(&launch_path, hash(&launch_path)?),
    };
    let registration = launch.sealed()?;
    let invocation = match launch_identity {
        Some((invocation, _)) => invocation,
        None => text(&registration, "invocation_id")?,
    };
    let pid = num(&registration, "main_pid")?;
    ensure!(
        registration["unit"] == spec.unit && registration["invocation_id"] == invocation && pid > 0,
        "epoch 266 window registration differs from the closed owner"
    );
    if let Some(row) = row {
        ensure!(
            row["epoch"] == spec.epoch
                && row["phase"] == "diagnostic-qualification"
                && row["producer"]["Id"] == spec.unit
                && row["producer"]["InvocationID"] == invocation
                && text(&row["producer"], "MainPID")?.parse::<u64>()? == pid
                && row["launch_receipt"] == json!(launch.path)
                && row["launch_receipt_sha256"] == launch.sha256,
            "closed epoch 266 evidence does not bind the sampled checkpoint window"
        );
    }
    let terminal_ref = binding(&receipt["native_terminal"])?;
    ensure!(
        terminal_ref.path == Path::new(native),
        "foreign epoch 266 window terminal source"
    );
    let terminal = terminal_ref.sealed()?;
    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?
        .trim()
        .replace('-', "");
    ensure!(
        receipt["schema"] == "foundation-epoch266-private-window-drain-v1"
            && receipt["state"] == "local-segment-committed"
            && receipt["unit"] == spec.unit
            && receipt["invocation_id"] == invocation
            && receipt["launch"] == json!(launch)
            && receipt["guard_drained"] == true
            && receipt["publication_authorized"] == false
            && terminal["schema"] == "foundation-epoch266-private-window-terminal-evidence-v1"
            && terminal["launch"] == json!(launch)
            && terminal["unit"] == spec.unit
            && terminal["invocation_id"] == invocation
            && terminal["producer_pid"] == pid
            && terminal["boot_id"] == boot
            && terminal["producer_exit_status"] == 0
            && terminal["producer_drained"] == true
            && terminal["native_manifest_complete_verified"] == true
            && terminal["predecessor_consensus_fields_match"] == true
            && terminal["first_slot"] == spec.first
            && terminal["last_slot"] == spec.last
            && terminal["slot_count"] == spec.last - spec.first + 1
            && terminal["terminal_checkpoint"]["slot"] == spec.last
            && terminal["terminal_checkpoint"]["accounts_hash"] == accounts_hash
            && terminal["original_epoch_root_still_required"] == true
            && terminal["publication_authorized"] == false,
        "epoch 266 checkpoint window did not verify and drain"
    );
    let archive = Path::new(spec.root).join(format!(
        "output/epoch-266-slots-{}-{}.jet", spec.first, spec.last
    ));
    check_terminal_output(&archive, &terminal["archive"])?;
    check_terminal_output(
        &archive.with_extension("jet.segment.json"),
        &terminal["segment_manifest"],
    )?;
    drained(n, spec.unit, spec.guard, invocation)?;
    Ok(Some(reference))
}

#[cfg(test)]
#[test]
fn adjacent_230_release_requires_the_exact_successful_terminal() {
    let launch = Bound::new(
        Path::new(ADJACENT_230.state).join("cadence-registration.json"),
        ADJACENT_230_LAUNCH_SHA,
    );
    let boot = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
    let row = json!({
        "epoch":230, "phase":"diagnostic-qualification", "launch_receipt":launch.path,
        "launch_receipt_sha256":launch.sha256, "producer":{
            "Id":ADJACENT_230.unit,"InvocationID":ADJACENT_230_INVOCATION,"MainPID":"3034376"
        }
    });
    let mut terminal = json!({
        "schema":"foundation-epoch230-adjacent-private-terminal-evidence-v1",
        "epoch":230,"unit":ADJACENT_230.unit,"invocation_id":ADJACENT_230_INVOCATION,
        "producer_pid":3034376,"boot_id":boot,"launch":launch,
        "producer_exit_status":0,"producer_drained":true,
        "native_manifest_complete_verified":true,"first_slot":ADJACENT_230.first,
        "last_slot":ADJACENT_230.last,"slot_count":ADJACENT_230.last-ADJACENT_230.first+1,
        "terminal_checkpoint":{"slot":ADJACENT_230.last},"publication_authorized":false
    });
    assert!(adjacent_230_terminal_matches(&row, &terminal, &launch, boot).is_ok());
    terminal["producer_exit_status"] = json!(1);
    assert!(adjacent_230_terminal_matches(&row, &terminal, &launch, boot).is_err());
    terminal["producer_exit_status"] = json!(0);
    terminal["terminal_checkpoint"]["slot"] = json!(ADJACENT_230.last - 1);
    assert!(adjacent_230_terminal_matches(&row, &terminal, &launch, boot).is_err());
}

#[cfg(test)]
#[test]
fn v1627_releases_only_the_exact_verified_private_window() {
    let launch = Bound::new(
        Path::new(V1627_230.state).join("cadence-registration.json"),
        V1627_LAUNCH_SHA,
    );
    let boot = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
    let row = json!({
        "epoch": 230, "phase": "diagnostic-qualification", "launch_receipt": launch.path,
        "launch_receipt_sha256": launch.sha256,
        "producer": {"Id": V1627_230.unit, "InvocationID": V1627_INVOCATION, "MainPID": "1234"},
    });
    let receipt = json!({
        "schema": "foundation-epoch230-v1627-private-drain-v1", "unit": V1627_230.unit,
        "invocation_id": V1627_INVOCATION, "state": "local-segment-committed",
        "guard_drained": true, "launch": launch, "publication_authorized": false,
    });
    let mut terminal = json!({
        "schema": "foundation-epoch230-v1627-private-terminal-evidence-v1",
        "epoch": 230, "unit": V1627_230.unit, "invocation_id": V1627_INVOCATION,
        "launch": launch, "producer_pid": 1234, "boot_id": boot, "producer_drained": true,
        "producer_exit_status": 0, "native_manifest_complete_verified": true,
        "first_slot": 99_461_592, "last_slot": 99_468_089, "slot_count": 6_498,
        "terminal_checkpoint": {"slot": 99_468_089},
        "archive": {"path": V1627_ARCHIVE}, "publication_authorized": false,
    });
    v1627_terminal_matches(&row, &receipt, &terminal, &launch, boot).unwrap();
    let mut undrained = receipt.clone();
    undrained["guard_drained"] = json!(false);
    assert!(v1627_terminal_matches(&row, &undrained, &terminal, &launch, boot).is_err());
    assert!(v1627_terminal_matches(&row, &receipt, &terminal, &launch, "other").is_err());
    terminal["slot_count"] = json!(6497);
    assert!(v1627_terminal_matches(&row, &receipt, &terminal, &launch, boot).is_err());
}

pub(super) fn overlap_266_drained(n: &mut Native, row: &Value) -> Result<Option<Bound>> {
    const INVOCATION: &str = "08c5881b215e45c8b0c257a6a417535a";
    const LAUNCH_SHA: &str = "0c7965332b7f1fe9be70eca870d15f6d6a33eaa683f72eb449b22578ea839404";
    const NATIVE_TERMINAL: &str =
        "/var/lib/jetstreamer/horizon266-hourly-overlap-114929697-terminal-v1/terminal-evidence.json";
    let state = Path::new(OVERLAP_266.state);
    let path = state.join("terminal.json");
    if !path.try_exists()? {
        return Ok(None);
    }
    let reference = Bound::new(&path, hash(&path)?);
    let receipt = reference.sealed()?;
    let launch = Bound::new(state.join("cadence-registration.json"), LAUNCH_SHA);
    let terminal_ref: Bound = serde_json::from_value(receipt["native_terminal"].clone())?;
    ensure!(terminal_ref.path == Path::new(NATIVE_TERMINAL), "foreign epoch 266 terminal evidence");
    let terminal = terminal_ref.sealed()?;
    let boot_id = fs::read_to_string("/proc/sys/kernel/random/boot_id")?
        .trim()
        .replace('-', "");
    let original_pid = text(&row["producer"], "MainPID")?.parse::<u64>()?;
    ensure!(
        row["phase"] == "diagnostic-qualification"
            && row["producer"]["InvocationID"] == INVOCATION
            && row["launch_receipt"] == json!(launch.path)
            && row["launch_receipt_sha256"] == LAUNCH_SHA
            && receipt["schema"] == "foundation-epoch266-private-overlap-drain-v1"
            && receipt["unit"] == OVERLAP_266.unit
            && receipt["invocation_id"] == INVOCATION
            && receipt["launch"] == json!(launch)
            && receipt["guard_drained"] == true
            && terminal["schema"] == "foundation-epoch266-private-overlap-terminal-evidence-v1"
            && terminal["unit"] == OVERLAP_266.unit
            && terminal["launch"] == json!(launch)
            && terminal["producer_invocation"] == INVOCATION
            && terminal["producer_pid"] == original_pid
            && terminal["boot_id"] == boot_id
            && terminal["producer_drained"] == true
            && terminal["producer_exit_status"] == 0
            && terminal["native_manifest_complete_verified"] == true
            && terminal["first_slot"] == OVERLAP_266.first
            && terminal["last_slot"] == OVERLAP_266.last
            && terminal["publication_authorized"] == false,
        "closed epoch 266 evidence does not bind the sampled overlap"
    );
    drained(n, OVERLAP_266.unit, OVERLAP_266.guard, INVOCATION)?;
    Ok(Some(reference))
}

fn validate_predecessor_266_drain(
    row: &Value,
    launch_ref: &Bound,
    launch: &Value,
    receipt: &Value,
    native: &Value,
    boot: &str,
) -> Result<()> {
    let invocation = text(launch, "invocation_id")?;
    let pid = text(&row["producer"], "MainPID")?.parse::<u64>()?;
    ensure!(
        row["epoch"] == 266
            && row["phase"] == "diagnostic-qualification"
            && row["producer"]["Id"] == PREDECESSOR_266.unit
            && row["producer"]["InvocationID"] == invocation
            && row["launch_receipt"] == json!(launch_ref.path)
            && row["launch_receipt_sha256"] == launch_ref.sha256
            && launch["main_pid"] == pid
            && launch["unit"] == PREDECESSOR_266.unit
            && receipt["schema"] == "foundation-epoch266-private-predecessor-drain-v1"
            && receipt["epoch"] == 266
            && receipt["unit"] == PREDECESSOR_266.unit
            && receipt["invocation_id"] == invocation
            && receipt["launch"] == json!(launch_ref)
            && receipt["guard_drained"] == true
            && receipt["state"] == "local-segment-committed"
            && receipt["publication_authorized"] == false
            && native["schema"] == "foundation-epoch266-private-predecessor-terminal-evidence-v1"
            && native["epoch"] == 266
            && native["unit"] == PREDECESSOR_266.unit
            && native["launch"] == json!(launch_ref)
            && native["invocation_id"] == invocation
            && native["boot_id"] == boot
            && native["producer_drained"] == true
            && native["producer_exit_status"] == 0
            && native["replay_first_slot"] == PREDECESSOR_266.first
            && native["first_slot"] == 114_912_000
            && native["last_slot"] == PREDECESSOR_266.last
            && native["positions"] == PREDECESSOR_266.last - 114_912_000 + 1
            && native["native_manifest_complete_verified"] == true
            && native["full_prefix_normalized_match"] == true
            && native["terminal_consensus_fields_match"] == true
            && native["publication_authorized"] == false,
        "closed epoch 266 evidence does not bind the sampled predecessor"
    );
    Ok(())
}

#[cfg(test)]
#[test]
fn predecessor_drain_cannot_release_an_unverified_or_replaced_owner() {
    let launch_ref = Bound::new("/launch.json", "a".repeat(64));
    let iid = "b".repeat(32);
    let boot = "c".repeat(32);
    let unit = PREDECESSOR_266.unit;
    let row = json!({
        "epoch":266, "phase":"diagnostic-qualification",
        "producer":{"Id":unit, "InvocationID":iid, "MainPID":"123"},
        "launch_receipt":launch_ref.path, "launch_receipt_sha256":launch_ref.sha256,
    });
    let launch = json!({"main_pid":123, "unit":unit, "invocation_id":iid});
    let mut receipt = json!({
        "schema":"foundation-epoch266-private-predecessor-drain-v1",
        "epoch":266, "unit":unit, "invocation_id":iid, "launch":launch_ref,
        "guard_drained":true, "state":"local-segment-committed", "publication_authorized":false,
    });
    let mut native = json!({
        "schema":"foundation-epoch266-private-predecessor-terminal-evidence-v1",
        "epoch":266, "unit":unit, "launch":launch_ref, "invocation_id":iid, "boot_id":boot,
        "producer_drained":true, "producer_exit_status":0,
        "replay_first_slot":PREDECESSOR_266.first, "first_slot":114_912_000,
        "last_slot":PREDECESSOR_266.last, "positions":11_431,
        "native_manifest_complete_verified":true, "full_prefix_normalized_match":true,
        "terminal_consensus_fields_match":true, "publication_authorized":false,
    });
    let check = |receipt: &Value, native: &Value, boot: &str| {
        validate_predecessor_266_drain(&row, &launch_ref, &launch, receipt, native, boot)
    };
    check(&receipt, &native, &boot).unwrap();
    assert!(check(&receipt, &native, "replaced-boot").is_err());
    native["full_prefix_normalized_match"] = json!(false);
    assert!(check(&receipt, &native, &boot).is_err());
    native["full_prefix_normalized_match"] = json!(true);
    receipt["guard_drained"] = json!(false);
    assert!(check(&receipt, &native, &boot).is_err());
}

pub(super) fn predecessor_266_drained(n: &mut Native, row: &Value) -> Result<Option<Bound>> {
    let state = Path::new(PREDECESSOR_266.state);
    let path = state.join("terminal.json");
    if !path.try_exists()? {
        return Ok(None);
    }
    let reference = Bound::new(&path, hash(&path)?);
    let receipt = reference.sealed()?;
    let launch_ref = binding(&receipt["launch"])?;
    let native = binding(&receipt["native_terminal"])?;
    ensure!(
        launch_ref.path == state.join("cadence-registration.json")
            && native.path == Path::new("/var/lib/jetstreamer/horizon266-predecessor-terminal-collector-state-v1/evidence/terminal-evidence.json"),
        "foreign epoch 266 predecessor drain paths"
    );
    let launch = launch_ref.sealed()?;
    let native = native.sealed()?;
    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?.trim().replace('-', "");
    validate_predecessor_266_drain(row, &launch_ref, &launch, &receipt, &native, &boot)?;
    drained(n, PREDECESSOR_266.unit, PREDECESSOR_266.guard, text(&launch, "invocation_id")?)?;
    Ok(Some(reference))
}

fn verify_epoch231_retained_retry(receipt: &Value, layout: &Value, namespace: &Value) -> Result<bool> {
    let source = binding(&layout["inputs"]["hourly_source"])?.sealed()?;
    let failed = binding(&source["failed_terminal"])?;
    let terminal = failed.sealed()?;
    let failure = binding(&source["worker_range_failure"])?.sealed()?;
    let corrected = binding(&source["corrected_worker"])?.sealed()?;
    Ok(source["schema"] == "foundation-epoch231-99888826-retained-retry-source-v1"
        && source["failed_invocation"] == "19039c16dafb49c59695905acf0c6eb0"
        && failed.sha256 == "57add3f00323953d0d0a79cb4665e4ca5277a6fc70f34cc28fa14c686c5fdd7b"
        && terminal["guard_drained"] == true
        && terminal["private_output"].is_null()
        && terminal["producer"]["ExecMainStatus"] == "1"
        && failure["terminal"] == json!(failed)
        && failure["first_refused_slot"] == 99_881_174
        && corrected["feature"] == "epoch231-checkpoint-99888826"
        && corrected["worker"] == layout["inputs"]["worker"]
        && corrected["first_slot"] == 99_873_491 && corrected["last_slot"] == 99_888_826
        && corrected["cgroup_drained"] == true
        && corrected["publication_authorized"] == false
        && source["publication_authorized"] == false
        && namespace["sealed_input_sha256"] == receipt["namespace_input"]["sha256"]
        && verify_epoch231_retained_intermediate(receipt, layout)?)
}

fn verify_epoch231_retained_extension(receipt: &Value, layout: &Value, namespace: &Value) -> Result<bool> {
    let source = binding(&layout["inputs"]["hourly_source"])?;
    let window = source.sealed()?;
    let terminal = binding(&window["prior_terminal"])?;
    let proof = binding(&window["prior_verification"])?;
    let overlap = binding(&window["strict_overlap"])?;
    let previous = terminal.sealed()?;
    let verified = proof.sealed()?;
    let comparison = overlap.sealed()?;
    let worker = binding(&receipt["worker_acceptance"])?.sealed()?;
    Ok(source.sha256 == "e3f67eaede8f9670be22256d37e76c836d61af26b9b9914cdf4e79b3c6526a2c"
        && window["schema"] == "foundation-epoch231-99896114-retained-source-v1"
        && window["first_slot"] == 99_873_491
        && window["terminal_slot"] == 99_896_114
        && window["expected_blocks"] == 20_800
        && window["publication_authorized"] == false
        && namespace["sealed_input_sha256"] == receipt["namespace_input"]["sha256"]
        && worker["feature"] == "epoch231-checkpoint-99896114"
        && worker["worker"] == layout["inputs"]["worker"]
        && worker["last_slot"] == 99_896_114
        && worker["cgroup_drained"] == true
        && worker["publication_authorized"] == false
        && previous["guard_drained"] == true
        && previous["failure"].is_null()
        && previous["private_output"]["terminal_checkpoint"] == window["intermediate_checkpoints"][1]
        && verified["terminal"] == json!(terminal)
        && verified["archive"] == previous["private_output"]["archive"]
        && verified["positions"] == 15_336
        && verified["blocks"] == 14_100
        && verified["verified"] == true
        && verified["publication_authorized"] == false
        && comparison["strict_overlap_accepted"] == true
        && comparison["successor"] == json!(terminal)
        && comparison["publication_authorized"] == false)
}
fn verify_epoch231_retained_next_extension(receipt: &Value, layout: &Value, namespace: &Value) -> Result<bool> {
    let source = binding(&layout["inputs"]["hourly_source"])?;
    let window = source.sealed()?;
    let terminal = binding(&window["prior_terminal"])?;
    let proof = binding(&window["prior_verification"])?;
    let overlap = binding(&window["strict_overlap"])?;
    let previous = terminal.sealed()?;
    let verified = proof.sealed()?;
    let comparison = overlap.sealed()?;
    let worker = binding(&receipt["worker_acceptance"])?.sealed()?;
    Ok(source.sha256 == "8d3053d0a8ed9693478d72e272ca1dca99aa98ea8b54d946a6a91dd3085dc04a"
        && window["schema"] == "foundation-epoch231-99904088-retained-source-v1"
        && window["first_slot"] == 99_873_491
        && window["terminal_slot"] == 99_904_088
        && window["expected_blocks"] == 28_200
        && window["publication_authorized"] == false
        && namespace["sealed_input_sha256"] == receipt["namespace_input"]["sha256"]
        && worker["feature"] == "epoch231-checkpoint-99904088"
        && worker["worker"] == layout["inputs"]["worker"]
        && worker["last_slot"] == 99_904_088
        && worker["cgroup_drained"] == true
        && worker["publication_authorized"] == false
        && previous["guard_drained"] == true
        && previous["failure"].is_null()
        && previous["private_output"]["terminal_checkpoint"] == window["intermediate_checkpoints"][2]
        && verified["terminal"] == json!(terminal)
        && verified["archive"] == previous["private_output"]["archive"]
        && verified["positions"] == 22_624
        && verified["blocks"] == 20_800
        && verified["verified"] == true
        && verified["publication_authorized"] == false
        && comparison["strict_overlap_accepted"] == true
        && comparison["successor"] == json!(terminal)
        && comparison["publication_authorized"] == false)
}

fn verify_epoch231_retained_99911642(receipt: &Value, layout: &Value, namespace: &Value) -> Result<bool> {
    let source = binding(&layout["inputs"]["hourly_source"])?;
    let window = source.sealed()?;
    let terminal = binding(&window["prior_terminal"])?;
    let proof = binding(&window["prior_verification"])?;
    let overlap = binding(&window["strict_overlap"])?;
    let previous = terminal.sealed()?;
    let verified = proof.sealed()?;
    let comparison = overlap.sealed()?;
    let worker = binding(&receipt["worker_acceptance"])?.sealed()?;
    Ok(source.sha256 == "3e58b95f62139d559c2f8a9fca6290558053af6084e4d56559bff15893a37254"
        && window["schema"] == "foundation-epoch231-99911642-retained-source-v1"
        && window["first_slot"] == 99_873_491
        && window["terminal_slot"] == 99_911_642
        && window["expected_blocks"] == 35_200
        && window["publication_authorized"] == false
        && namespace["sealed_input_sha256"] == receipt["namespace_input"]["sha256"]
        && worker["feature"] == "epoch231-checkpoint-99911642"
        && worker["worker"] == layout["inputs"]["worker"]
        && worker["last_slot"] == 99_911_642
        && worker["cgroup_drained"] == true
        && worker["publication_authorized"] == false
        && previous["guard_drained"] == true
        && previous["failure"].is_null()
        && previous["private_output"]["terminal_checkpoint"] == window["intermediate_checkpoints"][3]
        && verified["terminal"] == json!(terminal)
        && verified["archive"] == previous["private_output"]["archive"]
        && verified["positions"] == 30_598
        && verified["blocks"] == 28_200
        && verified["verified"] == true
        && verified["publication_authorized"] == false
        && comparison["strict_overlap_accepted"] == true
        && comparison["successor"] == json!(terminal)
        && comparison["publication_authorized"] == false)
}

fn retained_231_projection_node(scope: &Focused, profile: &Value, node: &Bound) -> Result<Bound> {
    let qualifier = binding(&profile["canonical_static_projection"])?;
    ensure!(
        if scope.unit == RETAINED_99919374_REPAIR_231.unit {
            qualifier.path == Path::new(scope.state).join("projection.json")
        } else {
            qualifier.sha256 == "0725ebff8f822dd5a01a39ccbd487c47f17b7fffb5058389e582376ea52c2a94"
        },
        "unqualified retained epoch 231 static projection"
    );
    let projection = qualifier.sealed()?;
    let entries = projection["mount"]["members"].as_array().context("static projection members")?;
    let member = entries.iter().find(|entry| entry["canonical"] == json!(node))
        .context("retained epoch 231 node projection")?;
    let deployed = binding(&member["deployed"])?;
    ensure!(deployed.sha256 == node.sha256, "retained epoch 231 deployed node differs");
    deployed.artifact()?;
    Ok(deployed)
}

fn verify_epoch231_retained_99919374(receipt: &Value, layout: &Value, namespace: &Value) -> Result<bool> {
    let source = binding(&layout["inputs"]["hourly_source"])?;
    let window = source.sealed()?;
    let terminal = binding(&window["prior_terminal"])?;
    let proof = binding(&window["prior_verification"])?;
    let overlap = binding(&window["strict_overlap"])?;
    let previous = terminal.sealed()?;
    let verified = proof.sealed()?;
    let completion = overlap.sealed()?;
    let comparison = binding(&completion["result"])?.sealed()?;
    let projection = binding(&layout["canonical_static_projection"])?.sealed()?;
    let deployed = binding(&projection["layout"])?.sealed()?;
    let worker = binding(&receipt["worker_acceptance"])?.sealed()?;
    Ok(source.sha256 == "d2b3a11e50fdbc456669b94a2fa1ad253159de2a83d2fbdc591ec95c2581bebd"
        && window["schema"] == "foundation-epoch231-99919374-retained-source-v1"
        && window["first_slot"] == 99_873_491
        && window["terminal_slot"] == 99_919_374
        && window["expected_blocks"] == 42_500
        && window["publication_authorized"] == false
        && projection["canonical_layout"] == receipt["namespace_input"]
        && projection["layout"] == layout["namespace_view"]
        && namespace["sealed_input_sha256"] == projection["layout"]["sha256"]
        && deployed["canonical_layout"] == receipt["namespace_input"]
        && deployed["canonical_static_mount"] == projection["mount"]
        && worker["feature"] == "epoch231-checkpoint-99919374"
        && worker["worker"] == layout["inputs"]["worker"]
        && worker["last_slot"] == 99_919_374
        && worker["cgroup_drained"] == true
        && worker["publication_authorized"] == false
        && previous["guard_drained"] == true
        && previous["failure"].is_null()
        && previous["private_output"]["terminal_checkpoint"] == window["intermediate_checkpoints"][4]
        && verified["terminal"] == json!(terminal)
        && verified["archive"] == previous["private_output"]["archive"]
        && verified["positions"] == 38_152
        && verified["blocks"] == 35_200
        && verified["verified"] == true
        && verified["publication_authorized"] == false
        && completion["strict_overlap_accepted"] == true
        && completion["publication_authorized"] == false
        && comparison["successor"] == json!(terminal)
        && comparison["successor_verification"] == json!(proof)
        && comparison["publication_authorized"] == false)
}

fn verify_epoch231_retained_intermediate(receipt: &Value, layout: &Value) -> Result<bool> {
    let previous = binding(&receipt["intermediate_terminal"])?;
    let verified = binding(&receipt["intermediate_verification"])?;
    ensure!(
        previous == Bound::new(
            "/var/lib/jetstreamer/horizon231-adjacent-99881173-runtime-v1/terminal.json",
            "99c73765e14ff17635547f52ce757ad247452969369d8b4fd8ee48266a3a3ddd",
        ) && verified == Bound::new(
            "/var/lib/jetstreamer/horizon231-adjacent-99881173-runtime-v1/verification-run-v1/completion.json",
            "6e0640caf38fe163fc49ff1a0a5c64d7ac901109cc3b0766c604c325857c28a2",
        ),
        "epoch 231 retained replay requires the exact independently verified prior checkpoint"
    );
    let terminal = previous.sealed()?;
    let proof = verified.sealed()?;
    let source = binding(&layout["inputs"]["hourly_source"])?.sealed()?;
    Ok(terminal["guard_drained"] == true
        && terminal["failure"].is_null()
        && terminal["private_output"]["terminal_checkpoint"]["slot"] == 99_881_173
        && terminal["private_output"]["terminal_checkpoint"] == source["intermediate_checkpoint_all_fields"]
        && proof["terminal"] == json!(previous)
        && proof["producer_invocation"] == terminal["invocation_id"]
        && proof["archive"] == terminal["private_output"]["archive"]
        && proof["verified"] == true
        && proof["positions"] == 7_683
        && proof["blocks"] == 7_200
        && proof["publication_authorized"] == false)
}

fn verify_epoch231_retained_99926737(
    receipt: &Value,
    layout: &Value,
    namespace: &Value,
    profile: &Value,
    parent: &Value,
) -> Result<bool> {
    let source = binding(&layout["inputs"]["hourly_source"])?;
    let window = source.sealed()?;
    let terminal = binding(&window["prior_terminal"])?;
    let proof = binding(&window["prior_verification"])?;
    let overlap = binding(&window["strict_overlap"])?;
    let previous = terminal.sealed()?;
    let verified = proof.sealed()?;
    let completion = overlap.sealed()?;
    let comparison = binding(&completion["result"])?.sealed()?;
    let worker = binding(&receipt["worker_acceptance"])?.sealed()?;
    let namespace_input = binding(&receipt["namespace_input"])?;
    let staged = namespace_input.sealed()?;
    let preparation = binding(&layout["layout_source"])?;
    let deployed = preparation.sealed()?;
    let native = binding(&namespace["native_completion"])?.sealed()?;
    Ok(source.sha256 == "d83a6332d321e4ae1e5927b689e86637f7b5d2136e535ae0a812244a78184034"
        && window["schema"] == "foundation-epoch231-99926737-retained-source-v1"
        && window["first_slot"] == 99_873_491
        && window["terminal_slot"] == 99_926_737
        && window["expected_blocks"] == 49_200
        && window["publication_authorized"] == false
        && staged["layout_source"] == json!(preparation)
        && layout["namespace_input"] == json!(namespace_input)
        && namespace["sealed_input_sha256"] == namespace_input.sha256
        && namespace["cgroup_drained"] == true
        && native["observed"]["invocation_id"] == namespace["invocation_id"]
        && native["observed"]["sealed_input_sha256"] == namespace_input.sha256
        && native["observed"]["bound_inputs"] == namespace["bound_inputs"]
        && native["replay_admitted"] == false
        && deployed["deployed"]["node"] == profile["node"]
        && deployed["deployed"]["worker"] == profile["worker"]
        && deployed["deployed"]["hourly_source"] == json!(source)
        && parent["node"]["sha256"] == profile["node"]["sha256"]
        && parent["source"]["sha256"] == source.sha256
        && parent["worker"] == worker["worker"]
        && parent["replay_admitted"] == false
        && parent["publication_authorized"] == false
        && worker["schema"] == "foundation-epoch231-99926737-retained-worker-acceptance-v1"
        && worker["worker"]["sha256"] == profile["worker"]["sha256"]
        && worker["manager"]["Result"] == "success"
        && worker["manager"]["ControlGroup"] == ""
        && worker["tests_passed"] == 3
        && worker["replay_admitted"] == false
        && worker["publication_authorized"] == false
        && receipt["prior_terminal"] == json!(terminal)
        && receipt["strict_overlap"] == json!(overlap)
        && previous["guard_drained"] == true
        && previous["failure"].is_null()
        && previous["private_output"]["terminal_checkpoint"] == window["intermediate_checkpoints"][5]
        && verified["terminal"] == json!(terminal)
        && verified["archive"] == previous["private_output"]["archive"]
        && verified["positions"] == 45_884
        && verified["blocks"] == 42_500
        && verified["verified"] == true
        && verified["publication_authorized"] == false
        && completion["strict_overlap_accepted"] == true
        && completion["publication_authorized"] == false
        && comparison["successor"] == json!(terminal)
        && comparison["successor_verification"] == json!(proof)
        && comparison["publication_authorized"] == false)
}

impl Focused {
    pub(super) fn is_following_230(&self) -> bool {
        [FOLLOWING_REPLAY_230.unit, FOLLOWING_99532078_230.unit, FOLLOWING_99540161_230.unit, FOLLOWING_99547701_230.unit, FOLLOWING_99556007_230.unit]
            .contains(&self.unit)
    }

    pub(super) fn is_codec_window_296(&self) -> bool {
        [CODEC_WINDOW_296.unit, ADJACENT_CODEC_296.unit, NEXT_CODEC_296.unit, CODEC_128129775_296.unit,
            CODEC_128136138_296.unit, CODEC_128143444_296.unit, CODEC_128157157_296.unit, CODEC_128164853_296.unit, CODEC_128179866_296.unit].contains(&self.unit)
    }

    pub(super) fn is_window_266(&self) -> bool {
        [WINDOW_266.unit, SUCCESSOR_WINDOW_266.unit].contains(&self.unit)
            || self.is_following_window_266()
            || self.is_sibling_guard_window_266()
    }

    pub(super) fn is_sibling_guard_window_266(&self) -> bool {
        [NEXT_HOURLY_266.unit, WINDOW_114961313.unit, WINDOW_114966869.unit, WINDOW_114971743.unit, WINDOW_114977106.unit, WINDOW_114982600.unit, WINDOW_114988960.unit, WINDOW_114995346.unit].contains(&self.unit) || self.uses_retained_bootstrap_266() || self.uses_115063169_custody()
    }

    fn uses_115063169_custody(&self) -> bool {
        self.unit == ADJACENT_115069270.unit || self.retained_115063169_source().is_some()
    }

    fn retained_115063169_source(&self) -> Option<Bound> {
        match self.unit {
            unit if unit == RETAINED_115075012.unit => Some(window266_next::retained_115075012_source()),
            unit if unit == RETAINED_115080914.unit => Some(window266_next::retained_115080914_source()),
            unit if unit == RETAINED_115087500.unit => Some(window266_next::retained_115087500_source()),
            unit if unit == RETAINED_115093827.unit => Some(window266_next::retained_115093827_source()),
            unit if unit == RETAINED_115100605.unit => Some(window266_next::retained_115100605_source()),
            unit if [RETAINED_115107409.unit, RETRY_RETAINED_115107409.unit].contains(&unit) =>
                Some(window266_next::retained_115107409_source()),
            unit if unit == RETAINED_115114663.unit => Some(window266_next::retained_115114663_source()),
            _ => None,
        }
    }

    pub(super) fn uses_retained_bootstrap_266(&self) -> bool {
        [BRIDGE_115002263.unit, EXTENSION_115008107.unit, EXTENSION_115013869.unit, EXTENSION_115021104.unit, EXTENSION_115028054.unit, EXTENSION_115034707.unit, EXTENSION_115040225.unit, EXTENSION_115046201.unit, EXTENSION_115052244.unit, EXTENSION_115057217.unit, EXTENSION_115063169.unit].contains(&self.unit)
    }

    pub(super) fn is_following_window_266(&self) -> bool {
        [FOLLOWING_WINDOW_266.unit, FOLLOWING_WINDOW_266_RETRY.unit].contains(&self.unit)
    }

    fn is_adjacent_231(&self) -> bool {
        [ADJACENT_99849803_231.unit, ADJACENT_RETRY_231.unit, ADJACENT_99857650_231.unit, ADJACENT_99865367_231.unit, ADJACENT_99873490_231.unit, ADJACENT_99881173_231.unit, RETAINED_99888826_231.unit, RETAINED_99888826_RETRY_231.unit, RETAINED_99896114_231.unit, RETAINED_99904088_231.unit, RETAINED_99911642_231.unit, RETAINED_99919374_231.unit, RETAINED_99919374_REPAIR_231.unit, RETAINED_99926737_231.unit, DIRECT_99926737_231.unit, RETAINED_99934488_231.unit, RETAINED_99941839_231.unit, RETAINED_99950049_231.unit, RETAINED_99958116_231.unit, RETAINED_99958116_RETRY_231.unit]
            .contains(&self.unit)
    }

    pub(super) fn is_hourly_231(&self) -> bool {
        self.is_adjacent_231() || [HOURLY_231.unit, EXTENSION_231.unit, RETRY_EXTENSION_231.unit, FOLLOWING_231.unit, HOURLY_99834333_231.unit, HOURLY_99841973_231.unit]
            .contains(&self.unit)
    }

    pub(super) fn is_checkpoint264(&self) -> bool {
        [CHECKPOINT_264.unit, CHECKPOINT_264_RETRY.unit, CHECKPOINT_264_LARGER.unit, CHECKPOINT_264_SCRATCH384.unit, CHECKPOINT_264_ADJACENT.unit, CHECKPOINT_264_RETAINED.unit, CHECKPOINT_264_114079612.unit, CHECKPOINT_264_114079612_OOM_RETRY.unit].contains(&self.unit)
    }

    pub(super) fn control_memory(&self) -> u64 {
        if [disk230::UNIT, disk230::stock::UNIT, disk264::UNIT, disk264::successor::UNIT, disk264_standalone::UNIT, disk264_standalone::RETRY_UNIT, standalone264_114121424::UNIT, standalone264_114128536::UNIT, standalone264_114135306::UNIT, disk266::UNIT, disk266::recorder::UNIT, recorder266_115127248::UNIT, recorder266_115133733::UNIT, retained266_115161723::UNIT, retained266_115167580::UNIT, retained266_115174703::UNIT, retained266_115155416::UNIT, retained266_115150480::UNIT, retained266_115143762::UNIT, recorder266_115139016::UNIT, disk229_standalone::UNIT, causal229_98986209::UNIT, later229_98986209::UNIT, third229_98986209::UNIT, fourth229_98986209::UNIT, retained229_98994104::UNIT, fifth229_98994104::UNIT, sixth229_98994104::UNIT, retained229_99001853::UNIT, retained229_99001853_v5::UNIT, disk229_trace::UNIT, disk230_corrected::UNIT, stock230_99649822::UNIT, stock230_99657573::UNIT, stock230_99665644::UNIT, retained264_114149276_retry::UNIT, retained264_114156709::UNIT, retained264_114149276_startup3::UNIT, retained264_114149276::UNIT, retained264_114141852::UNIT, retained230_99689371::UNIT, retained230_99689371_retry::UNIT, retained230_99698428::UNIT, retained230_99681184::UNIT, stock230_99673304::UNIT, recovered212_91642648::UNIT, retained212_91649763::UNIT, retained212_91656907::UNIT, retained212_91664048::UNIT, retained212_91671049::UNIT, retained212_91677935::UNIT, retained212_91685157::UNIT, retained212_91692166::UNIT, retained212_91692166_v2::UNIT].contains(&self.unit) {
            return disk230::TERMINAL_MEMORY;
        }
        if self.is_checkpoint264() {
            return 2 << 30;
        }
        if [RETAINED_99579782_230.unit, RETAINED_99579782_RETRY_230.unit, ADJACENT_99587581_230.unit, ADJACENT_99595323_230.unit, ADJACENT_99603083_230.unit, ADJACENT_99610874_230.unit, TRACE_99610874_230.unit, REPAIR_99610874_230.unit, COLD_CURSOR_RETRY_99610874_230.unit, SCRATCH_RETRY_99610874_230.unit, SCRATCH_RETRY_V4_99610874_230.unit, RETAINED_99618434_230.unit, RETAINED_99625903_230.unit, HELD_128186873_296.unit, ADJACENT_128193392_296.unit, ADJACENT_128199943_296.unit, ADJACENT_128207919_296.unit, ADJACENT_128215124_296.unit, ADJACENT_128221989_296.unit, ADJACENT_128229757_296.unit, ADJACENT_128237150_296.unit, RETAINED_128245311_296.unit, RETAINED_128258593_296.unit, DIRECT_128273877_296.unit, DIRECT_128287189_296.unit, DIRECT_128301969_296.unit, DIRECT_128311552_296.unit, DIRECT_128311552_296_RETRY.unit].contains(&self.unit) {
            return 2 << 30;
        }
        if self.unit == RETAINED_99571829_230.unit {
            return CONTROLLER_MEMORY;
        }
        if self.is_adjacent_231() || [EXTENSION_231.unit, RETRY_EXTENSION_231.unit, FOLLOWING_231.unit, HOURLY_99834333_231.unit, HOURLY_99841973_231.unit].contains(&self.unit) {
            2 << 30
        } else if self.epoch == 266 || first_hourly(self.unit).is_some() {
            1 << 30
        } else {
            CONTROLLER_MEMORY
        }
    }

    pub(super) fn quote_key(&self) -> String {
        format!("focused_{}_quote", self.epoch)
    }

    pub(super) fn profile(&self) -> Bound {
        let path = if self.unit == disk230::UNIT {
            PathBuf::from(disk230::PROFILE)
        } else if self.unit == PREDECESSOR_266.unit {
            PathBuf::from(PREDECESSOR_PROFILE)
        } else if self.unit == ADJACENT_128199943_296.unit {
            Path::new(self.state).join("profile-104G-native.json")
        } else if self.unit == ADJACENT_128229757_296.unit || self.unit == ADJACENT_128237150_296.unit {
            Path::new(self.state).join("profile-guard-bound.json")
        } else {
            Path::new(self.state).join("profile.json")
        };
        Bound::new(path, self.profile_sha)
    }

    pub(super) fn predecessor_custody(&self) -> Result<Bound> {
        ensure!(self.unit == PREDECESSOR_266.unit, "foreign predecessor scope");
        let reference = Bound::new(PREDECESSOR_CUSTODY.0, PREDECESSOR_CUSTODY.1);
        let custody = reference.sealed()?;
        let profile = self.profile().sealed()?;
        let input = &custody["input"];
        let snapshot = &profile["bootstrap"];
        let path = Path::new(text(input, "path")?);
        let meta = fs::symlink_metadata(path)?;
        let identity = &input["identity"];
        ensure!(
            custody["schema"] == "foundation-epoch266-predecessor-input-custody-v1"
                && custody["profile"] == json!(self.profile())
                && custody["whole_file_sha256_rechecked"] == true
                && custody["actual_readonly_projection_verified"] == true
                && custody["publication_authorized"] == false
                && input["root_sealed"] == true
                && input["path"] == snapshot["path"]
                && input["sha256"] == snapshot["sha256"]
                && input["generation"] == snapshot["generation"]
                && input["bytes"] == snapshot["bytes"]
                && meta.is_file()
                && meta.uid() == 0
                && meta.mode() & 0o222 == 0
                && meta.nlink() == 1
                && path.canonicalize()? == path
                && num(identity, "device")? == meta.dev()
                && num(identity, "inode")? == meta.ino()
                && num(input, "bytes")? == meta.len()
                && identity["mtime"] == json!([meta.mtime(), meta.mtime_nsec()])
                && identity["ctime"] == json!([meta.ctime(), meta.ctime_nsec()]),
            "epoch 266 predecessor bootstrap custody changed"
        );
        Ok(reference)
    }

    pub(super) fn window_266_custody(&self) -> Result<Bound> {
        ensure!(self.is_window_266(), "foreign epoch 266 checkpoint window");
        let adjacent = self.uses_115063169_custody();
        let ((path, digest), schema, remote) = if adjacent {
            (
                ("/var/lib/jetstreamer/horizon266-window-115063170-115069270-static-inputs-v1/bootstrap-custody.json", "b6fb8b6223e90bf498a8d00574a4ee551459ef79edfa4a613995642f5803ed11"),
                "foundation-epoch266-adjacent-bootstrap-custody-v1",
                Some(("1641767226621553", 16_176_477_435_u64)),
            )
        } else if self.unit == WINDOW_114988960.unit {
            (
                WINDOW_114988960_CUSTODY,
                "foundation-epoch266-next-window-bootstrap-private-custody-v1",
                Some(("1641767214660434", 15_842_297_251_u64)),
            )
        } else if self.unit == WINDOW_114995346.unit || self.uses_retained_bootstrap_266() {
            (
                WINDOW_114995346_CUSTODY,
                "foundation-epoch266-next-window-bootstrap-private-custody-v1",
                Some(("1641767218592431", 15_874_347_369_u64)),
            )
        } else if self.unit == WINDOW_114982600.unit {
            (
                WINDOW_114982600_CUSTODY,
                "foundation-epoch266-next-window-bootstrap-private-custody-v1",
                Some(("1641767208933713", 15_803_588_060_u64)),
            )
        } else if self.unit == WINDOW_114977106.unit {
            (
                WINDOW_114977106_CUSTODY,
                "foundation-epoch266-next-window-bootstrap-private-custody-v1",
                Some(("1641767208210212", 15_769_535_089_u64)),
            )
        } else if self.unit == WINDOW_114971743.unit {
            (
                WINDOW_114971743_CUSTODY,
                "foundation-epoch266-next-window-bootstrap-private-custody-v1",
                Some(("1641767217378506", 15_758_365_841_u64)),
            )
        } else if self.unit == WINDOW_114966869.unit {
            (
                WINDOW_114966869_CUSTODY,
                "foundation-epoch266-next-window-bootstrap-private-custody-v1",
                Some(("1641767203640998", 15_708_689_022_u64)),
            )
        } else if self.unit == WINDOW_114961313.unit {
            (
                WINDOW_114961313_CUSTODY,
                "foundation-epoch266-next-window-bootstrap-private-custody-v1",
                Some(("1641767205254031", 15_684_662_238_u64)),
            )
        } else if self.unit == NEXT_HOURLY_266.unit {
            (
                NEXT_HOURLY_266_CUSTODY,
                "foundation-epoch266-next-window-bootstrap-private-custody-v1",
                Some(("1641767200804610", 15_649_407_168_u64)),
            )
        } else if self.is_following_window_266() {
            (
                FOLLOWING_WINDOW_266_CUSTODY,
                "foundation-epoch266-following-bootstrap-private-custody-v1",
                Some(("1641767202392427", 15_608_791_637_u64)),
            )
        } else if self.unit == SUCCESSOR_WINDOW_266.unit {
            (
                SUCCESSOR_WINDOW_266_CUSTODY,
                "foundation-epoch266-successor-bootstrap-private-custody-v1",
                Some(("1641767207323715", 15_568_220_095)),
            )
        } else {
            (
                WINDOW_266_CUSTODY,
                "foundation-epoch266-next-bootstrap-private-custody-v1",
                None,
            )
        };
        let reference = Bound::new(path, digest);
        let custody = reference.sealed()?;
        let profile = self.profile().sealed()?;
        let input = &custody["input"];
        let snapshot = &profile["node_plan_inputs"]["snapshot"];
        let path = Path::new(text(input, "path")?);
        let meta = fs::symlink_metadata(path)?;
        let projections = profile["readonly_bindings"].as_array().context("window input bindings")?;
        ensure!(
            custody["schema"] == schema
                && custody["epoch"] == 266
                && custody["bootstrap_slot"] == self.first - 1
                && custody["copy_drained"] == true
                && if adjacent {
                    custody["whole_file_sha256_verified_by_restore"] == true
                        && custody["replay_admitted"] == false
                } else {
                    custody["whole_file_sha256_rechecked"] == true
                }
                && custody["publication_authorized"] == false
                && profile["bootstrap_custody"] == json!(reference)
                && snapshot["sha256"] == input["sha256"]
                && projections.iter().filter(|view| view["role"] == "snapshot").count() == 1
                && projections.iter().any(|view| {
                    view["role"] == "snapshot" && view["path"] == input["path"]
                        && view["sha256"] == input["sha256"] && view["target"] == snapshot["path"]
                })
                && meta.is_file() && meta.uid() == 0 && meta.mode() & 0o222 == 0
                && meta.nlink() == 1 && path.canonicalize()? == path
                && meta.len() == num(input, "bytes")?
                && meta.dev() == num(input, "device")?
                && meta.ino() == num(input, "inode")?,
            "private epoch 266 checkpoint window lacks its exact retained bootstrap"
        );
        if let Some((generation, bytes)) = remote {
            let nanos = |seconds, fraction| i128::from(seconds) * 1_000_000_000 + i128::from(fraction);
            let source_digest = if adjacent {
                let source = window266_next::adjacent_115069270_source();
                let packet = source.sealed()?;
                ensure!(
                    (self.retained_115063169_source().is_some()
                        || profile["node_plan_inputs"]["source_window"] == json!(source))
                        && packet["bootstrap_custody"] == json!(reference),
                    "epoch 266 adjacent profile lost its pinned custody"
                );
                if let Some(retained) = self.retained_115063169_source() {
                    let retained_packet = retained.sealed()?;
                    ensure!(
                        profile["node_plan_inputs"]["source_window"] == json!(retained)
                            && retained_packet["bootstrap_custody"]["sha256"] == reference.sha256,
                        "epoch 266 retained profile lost its pinned custody"
                    );
                }
                packet["source_preparation"]["sha256"].clone()
            } else if self.unit == EXTENSION_115008107.unit {
                let (extension, previous) = window266_next::extension_source()?;
                ensure!(profile["node_plan_inputs"]["source_window"] == json!(extension),
                    "epoch 266 extension profile changed");
                json!(previous.sha256)
            } else if self.unit == EXTENSION_115028054.unit {
                let extension = window266_next::extension_115028054_source();
                let inputs = extension.sealed()?;
                let previous = window266_next::extension_115021104_source();
                let (_, original) = window266_next::extension_source()?;
                ensure!(
                    profile["node_plan_inputs"]["source_window"] == json!(extension)
                        && inputs["predecessor_source"] == json!(previous)
                        && inputs["retained_source_window"] == previous.sealed()?["retained_source_window"],
                    "epoch 266 115028054 extension profile changed"
                );
                json!(original.sha256)
            } else if self.unit == EXTENSION_115034707.unit {
                let extension = window266_next::extension_115034707_source();
                let inputs = extension.sealed()?;
                let previous = window266_next::extension_115028054_source();
                let (_, original) = window266_next::extension_source()?;
                ensure!(
                    profile["node_plan_inputs"]["source_window"] == json!(extension)
                        && inputs["predecessor_source"] == json!(previous)
                        && inputs["retained_source_window"] == previous.sealed()?["retained_source_window"],
                    "epoch 266 115034707 extension profile changed"
                );
                json!(original.sha256)
            } else if self.unit == EXTENSION_115040225.unit {
                let extension = window266_next::extension_115040225_source();
                let inputs = extension.sealed()?;
                let previous = window266_next::extension_115034707_source();
                let (_, original) = window266_next::extension_source()?;
                ensure!(
                    profile["node_plan_inputs"]["source_window"] == json!(extension)
                        && inputs["predecessor_source"] == json!(previous)
                        && inputs["retained_source_window"] == previous.sealed()?["retained_source_window"],
                    "epoch 266 115040225 extension profile changed"
                );
                json!(original.sha256)
            } else if self.unit == EXTENSION_115046201.unit {
                let extension = window266_next::extension_115046201_source();
                let inputs = extension.sealed()?;
                let previous = window266_next::extension_115040225_source();
                let (_, original) = window266_next::extension_source()?;
                ensure!(
                    profile["node_plan_inputs"]["source_window"] == json!(extension)
                        && inputs["predecessor_source"] == json!(previous)
                        && inputs["retained_source_window"] == previous.sealed()?["retained_source_window"],
                    "epoch 266 115046201 extension profile changed"
                );
                json!(original.sha256)
            } else if self.unit == EXTENSION_115052244.unit {
                let extension = window266_next::extension_115052244_source();
                let inputs = extension.sealed()?;
                let previous = window266_next::extension_115046201_source();
                let (_, original) = window266_next::extension_source()?;
                ensure!(
                    profile["node_plan_inputs"]["source_window"] == json!(extension)
                        && inputs["predecessor_source"] == json!(previous)
                        && inputs["retained_source_window"] == previous.sealed()?["retained_source_window"],
                    "epoch 266 115052244 extension profile changed"
                );
                json!(original.sha256)
            } else if self.unit == EXTENSION_115057217.unit {
                let extension = window266_next::extension_115057217_source();
                let inputs = extension.sealed()?;
                let previous = window266_next::extension_115052244_source();
                let (_, original) = window266_next::extension_source()?;
                ensure!(
                    profile["node_plan_inputs"]["source_window"] == json!(extension)
                        && inputs["predecessor_source"] == json!(previous)
                        && inputs["retained_source_window"] == previous.sealed()?["retained_source_window"],
                    "epoch 266 115057217 extension profile changed"
                );
                json!(original.sha256)
            } else if self.unit == EXTENSION_115063169.unit {
                let extension = window266_next::extension_115063169_source();
                let inputs = extension.sealed()?;
                let previous = window266_next::extension_115057217_source();
                let (_, original) = window266_next::extension_source()?;
                ensure!(
                    profile["node_plan_inputs"]["source_window"] == json!(extension)
                        && inputs["predecessor_source"] == json!(previous)
                        && inputs["retained_source_window"] == previous.sealed()?["retained_source_window"],
                    "epoch 266 115063169 extension profile changed"
                );
                json!(original.sha256)
            } else if self.unit == EXTENSION_115021104.unit {
                let extension = window266_next::extension_115021104_source();
                let inputs = extension.sealed()?;
                let previous = window266_next::next_extension_source()?;
                let (_, original) = window266_next::extension_source()?;
                ensure!(
                    profile["node_plan_inputs"]["source_window"] == json!(extension)
                        && inputs["predecessor_source"] == json!(previous)
                        && inputs["retained_source_window"] == previous.sealed()?["retained_source_window"],
                    "epoch 266 successor extension profile changed"
                );
                json!(original.sha256)
            } else if self.unit == EXTENSION_115013869.unit {
                let extension = window266_next::next_extension_source()?;
                let inputs = extension.sealed()?;
                let (previous, original) = window266_next::extension_source()?;
                ensure!(
                    profile["node_plan_inputs"]["source_window"] == json!(extension)
                        && inputs["predecessor_source"] == json!(previous)
                        && inputs["retained_source_window"] == previous.sealed()?["retained_source_window"],
                    "epoch 266 next extension profile changed"
                );
                json!(original.sha256)
            } else if self.unit == BRIDGE_115002263.unit {
                let bridge = window266_next::bridge_source()?;
                ensure!(profile["node_plan_inputs"]["source_window"] == json!(bridge), "epoch 266 bridge profile changed");
                bridge.sealed()?["previous_window"]["sha256"].clone()
            } else {
                profile["node_plan_inputs"]["source_window"]["sha256"].clone()
            };
            ensure!(
                input["generation"] == generation
                    && input["bytes"] == bytes
                    && input["mtime_ns"] == json!(nanos(meta.mtime(), meta.mtime_nsec()))
                    && input["ctime_ns"] == json!(nanos(meta.ctime(), meta.ctime_nsec()))
                    && custody[if adjacent { "source_preparation" } else { "source_window" }]["sha256"] == source_digest
                    && profile["node_plan_inputs"]["bootstrap_custody"] == json!(reference),
                "epoch 266 successor bootstrap generation, identity or source scope changed"
            );
        }
        Ok(reference)
    }

    fn hourly_212_preflight(&self, receipt: &Value, profile: &Value) -> Result<bool> {
        let guard = binding(&receipt["guard_validation"])?.sealed()?;
        let namespace = binding(&receipt["namespace"])?.sealed()?;
        for key in ["node", "worker", "genesis", "epoch_hashes", "guard"] {
            binding(&profile[key])?.artifact()?;
        }
        let inputs = profile["readonly_bindings"].as_array().context("epoch 212 inputs")?;
        let corrected = corrected_212(self.unit);
        ensure!(inputs.len() == if corrected { 6 } else { 3 }, "epoch 212 read-only input count changed");
        for (index, input) in inputs.iter().enumerate() {
            let path = Path::new(text(input, "source")?);
            let reused_index = corrected && index >= 3;
            if !reused_index {
                trusted_parents(path)?;
            }
            let meta = fs::symlink_metadata(path)?;
            let (uid, writable_bits) = if reused_index { (1000, 0o077) } else { (0, 0o222) };
            ensure!(
                path.canonicalize()? == path
                    && meta.is_file()
                    && meta.uid() == uid
                    && meta.nlink() == 1
                    && meta.mode() & writable_bits == 0
                    && meta.dev() == num(input, "device")?
                    && meta.ino() == num(input, "inode")?
                    && meta.len() == num(input, "bytes")?
                    && meta.mtime() as i128 * 1_000_000_000 + meta.mtime_nsec() as i128
                        == num(input, "mtime_ns")? as i128
                    && meta.ctime() as i128 * 1_000_000_000 + meta.ctime_nsec() as i128
                        == num(input, "ctime_ns")? as i128,
                "epoch 212 input identity changed: {}",
                path.display()
            );
        }
        Ok(receipt["profile"] == json!(self.profile())
            && receipt["source"] == profile["source"]
            && receipt["bootstrap_custody"] == profile["source"]
            && receipt["storage_charges"] == profile["resource_proposal"]
            && receipt["first_slot"] == self.first
            && receipt["first_recorded_slot"] == 91_584_000
            && receipt["worker_execution"] == false
            && receipt["guard_validation"] == profile["static_guard_validation"]
            && guard["validated"] == true
            && guard["unit"] == self.unit
            && guard["plan_sha256"] == profile["static_guard_plan"]["sha256"]
            && guard["self_sha256"] == profile["guard"]["sha256"]
            && (!(corrected || self.unit == HOURLY_212_91628579.unit)
                || receipt["namespace"] == profile["namespace"])
            && hourly_212_namespace_proven(self.unit, &namespace)
            && profile["schema"] == "foundation-epoch212-hourly-runtime-profile-v1"
            && profile["first_slot"] == self.first
            && profile["first_recorded_slot"] == 91_584_000
            && profile["last_slot"] == self.last
            && first_hourly(self.unit).is_some_and(|hourly| {
                profile["guard_cpu"] == hourly.guard_cpu && profile["terminal_cpu"] == hourly.terminal_cpu
            }))
    }

    fn hourly_224_preflight(&self, receipt: &Value, profile: &Value) -> Result<bool> {
        let guard = binding(&receipt["guard_validation"])?.sealed()?;
        let namespace = binding(&receipt["namespace"])?.sealed()?;
        let token = binding(&receipt["token_access"])?.sealed()?;
        let custody = binding(&receipt["bootstrap_custody"])?.sealed()?;
        for key in ["node", "guard"] {
            binding(&profile[key])?.artifact()?;
        }
        let worker = &profile["worker"];
        let worker_artifact = Bound::new(text(worker, "path")?, text(worker, "sha256")?);
        worker_artifact.artifact()?;
        let metadata = fs::symlink_metadata(&worker_artifact.path)?;
        ensure!(
            metadata.dev() == num(worker, "device")?
                && metadata.ino() == num(worker, "inode")?
                && metadata.len() == num(worker, "size")?,
            "epoch 224 historical worker identity changed"
        );
        let inputs = profile["readonly_bindings"].as_array().context("epoch 224 inputs")?;
        let mut names = BTreeSet::new();
        for input in inputs {
            let name = text(input, "name")?;
            ensure!(names.insert(name), "duplicate epoch 224 projected input");
            let path = Path::new(text(input, "source")?);
            let target = Path::new(text(input, "target")?);
            let meta = fs::symlink_metadata(path)?;
            let placeholder = fs::symlink_metadata(target)?;
            let legacy_index = matches!(name, "compact_223" | "compact_224" | "cid_offsets_223");
            if !legacy_index {
                trusted_parents(path)?;
            }
            ensure!(
                path.canonicalize()? == path
                    && meta.is_file() && meta.nlink() == 1
                    && if legacy_index { meta.uid() == 1000 && meta.mode() & 0o022 == 0 }
                        else { meta.uid() == 0 && meta.mode() & 0o222 == 0 },
                "epoch 224 projected source custody changed: {}", path.display()
            );
            ensure!(
                target.starts_with(self.root) && target.canonicalize()? == target
                    && placeholder.is_file() && placeholder.uid() == 0 && placeholder.len() == 0
                    && meta.dev() == num(input, "device")?
                    && meta.ino() == num(input, "inode")?
                    && meta.len() == num(input, "bytes")?
                    && meta.mtime() as i128 * 1_000_000_000 + meta.mtime_nsec() as i128 == num(input, "mtime_ns")? as i128
                    && meta.ctime() as i128 * 1_000_000_000 + meta.ctime_nsec() as i128 == num(input, "ctime_ns")? as i128,
                "epoch 224 projected input identity changed: {}", path.display()
            );
            let opened = &namespace["opened_assets"][name];
            if name == "checkpoints" {
                ensure!(namespace["checkpoint_sha256"] == input["sha256"], "epoch 224 checkpoints changed");
            } else {
                ensure!(opened["read_only"] == true && opened["inode"] == input["inode"]
                    && opened["device"] == input["device"] && opened["size"] == input["bytes"],
                    "epoch 224 observed mount differs: {name}");
            }
            if name == "bootstrap" {
                let retained = &custody["retained"];
                ensure!(retained["path"] == input["source"] && retained["sha256"] == input["sha256"]
                    && retained["inode"] == input["inode"] && retained["length"] == input["bytes"]
                    && retained["generation"] == 1_632_093_412_056_045_u64,
                    "epoch 224 bootstrap custody changed");
            }
        }
        Ok(names == BTreeSet::from(["bootstrap", "checkpoints", "genesis", "compact_223", "compact_224", "cid_offsets_223"])
            && receipt["profile"] == json!(self.profile())
            && receipt["source"] == profile["source"]
            && receipt["bootstrap_custody"] == profile["bootstrap_custody"]
            && receipt["guard_validation"] == profile["static_guard_validation"]
            && receipt["namespace"] == profile["namespace"]
            && receipt["inert_cli"] == profile["inert_cli"]
            && receipt["first_slot"] == self.first && receipt["first_recorded_slot"] == 96_768_000
            && receipt["worker_execution"] == false
            && guard["validated"] == true && guard["unit"] == self.unit
            && guard["plan_sha256"] == profile["static_guard_plan"]["sha256"]
            && guard["self_sha256"] == profile["guard"]["sha256"]
            && namespace["uid"] == 1000 && namespace["writable_scratch"] == true
            && namespace["worker_started"] == false
            && namespace["publication_authorized"] == false
            && token["worker_execution"] == false && token["same_hook_reached_projected_token"] == true
            && profile["schema"] == "foundation-epoch224-hourly-runtime-profile-v1"
            && profile["first_slot"] == self.first && profile["first_recorded_slot"] == 96_768_000
            && profile["last_slot"] == self.last
            && profile["guard_cpu"] == 16 && profile["terminal_cpu"] == 17)
    }

    fn retained_99571829_230_preflight(&self, receipt: &Value, profile: &Value) -> Result<bool> {
        let source = binding(&receipt["source"])?;
        let prepared = source.sealed()?;
        let verification = binding(&receipt["prior_playback"])?.sealed()?;
        let drain = binding(&prepared["prior_drain"])?.sealed()?;
        let terminal = binding(&prepared["prior_terminal"])?.sealed()?;
        let namespace = binding(&receipt["namespace"])?.sealed()?;
        let guard = binding(&receipt["guard_validation"])?.sealed()?;
        let token = binding(&receipt["token_access"])?.sealed()?;
        let custody = binding(&receipt["bootstrap_custody"])?.sealed()?;
        let placement = binding(&receipt["cpu_trial"])?.sealed()?;
        let ram = binding(&receipt["ram_trial"])?.sealed()?;
        let node = Bound::new(text(&profile["node"], "path")?, text(&profile["node"], "sha256")?);
        node.artifact()?;
        ensure!(fs::metadata(&node.path)?.len() == num(&profile["node"], "bytes")?,
            "epoch 230 retained node length changed");
        for key in ["worker", "guard"] {
            binding(&profile[key])?.artifact()?;
        }
        let checkpoint_names = binding(&profile["epoch_hashes"])?;
        ensure!(checkpoint_names.sha256 == text(&prepared["checkpoint_names"], "sha256")?
            && hash(&checkpoint_names.path)? == checkpoint_names.sha256, "epoch 230 checkpoint names changed");
        let inputs = profile["readonly_bindings"].as_array().context("epoch 230 retained inputs")?;
        ensure!(inputs.len() == 2, "epoch 230 retained bootstrap or genesis is missing");
        for entry in inputs {
            let path = Path::new(text(entry, "path")?);
            let target = Path::new(text(entry, "destination")?);
            let meta = fs::symlink_metadata(path)?;
            let placeholder = fs::symlink_metadata(target)?;
            ensure!(
                path.canonicalize()? == path && target.canonicalize()? == target
                    && target.starts_with(self.root)
                    && meta.uid() == 0 && meta.mode() & 0o222 == 0 && meta.is_file() && meta.nlink() == 1
                    && placeholder.uid() == 0 && placeholder.is_file() && placeholder.len() == 0
                    && meta.dev() == num(entry, "device")? && meta.ino() == num(entry, "inode")?
                    && meta.len() == num(entry, "bytes")?
                    && meta.mtime() as i128 * 1_000_000_000 + meta.mtime_nsec() as i128 == num(entry, "mtime_ns")? as i128
                    && meta.ctime() as i128 * 1_000_000_000 + meta.ctime_nsec() as i128 == num(entry, "ctime_ns")? as i128,
                "epoch 230 retained input projection changed: {}", target.display()
            );
        }
        let input = &custody["input"];
        Ok(source.sha256 == "0296510e6538363c136ebf040cf1214588db6485ff61b19287c881d8d3a6502a"
            && receipt["profile"] == json!(self.profile())
            && receipt["source"] == profile["source_window"]
            && prepared["schema"] == "foundation-epoch230-99571829-retained-source-v1"
            && prepared["first_slot"] == self.first && prepared["last_slot"] == self.last
            && prepared["bootstrap_slot"] == self.first - 1
            && prepared["replay_positions"] == 15_822 && prepared["replay_finalized_blocks"] == 14_800
            && prepared["additional_bootstrap_bytes"] == 0 && prepared["replay_admitted"] == false
            && profile["schema"] == "foundation-epoch230-hourly-runtime-profile-v1"
            && receipt["first_slot"] == self.first && receipt["first_recorded_slot"] == self.first
            && profile["first_slot"] == self.first && profile["first_recorded_slot"] == self.first
            && profile["last_slot"] == self.last && profile["range"] == json!([self.first, self.last])
            && receipt["prior_playback"] == profile["prior_playback"]
            && receipt["prior_playback"] == prepared["prior_verification"]
            && profile["prior_terminal"] == prepared["prior_drain"]
            && drain["state"] == "local-segment-committed" && drain["guard_drained"] == true
            && terminal["producer_drained"] == true && terminal["producer_exit_status"] == 0
            && drain["native_terminal"] == prepared["prior_terminal"]
            && verification["native_terminal"] == prepared["prior_terminal"]
            && verification["archive"] == terminal["archive"]
            && verification["last_slot"] == 99_563_895
            && verification["positions"] == 7_888 && verification["poh_blocks"] == 7_400
            && terminal["terminal_checkpoint"] == prepared["overlap_checkpoint"]
            && receipt["namespace"] == profile["namespace"] && namespace["source"] == receipt["source"]
            && namespace["same_inode_readonly_bindings_verified"] == 3
            && namespace["parent_cli_bound_verified"] == true && namespace["snapshot_names_verified"] == 3
            && namespace["worker_executed"] == false && receipt["worker_execution"] == false
            && receipt["cpu_trial"] == profile["cpu_trial"]
            && placement["guard_cpu"] == profile["guard_cpu"] && profile["guard_cpu"] == 26
            && placement["watcher_cpu"] == profile["terminal_cpu"] && profile["terminal_cpu"] == 27
            && receipt["ram_trial"] == profile["ram_trial"]
            && ram["proposed_producer_ram_bytes"] == self.producer_memory
            && ram["proposed_combined_ram_bytes"] == self.producer_memory + self.control_memory() + (1 << 30)
                        + if [RETAINED_99958116_231.unit, RETAINED_99958116_RETRY_231.unit].contains(&self.unit) { retained231_99958116::STARTUP_RAM } else { 0 }
            && receipt["bootstrap_custody"] == profile["bootstrap_custody"]
            && receipt["bootstrap_custody"] == prepared["retained_bootstrap_custody"]
            && custody["bootstrap_slot"] == self.first - 1 && custody["whole_file_sha256_verified_by_restore"] == true
            && custody["copy_drained"] == true && input["generation"] == "1633495977978079"
            && ["path", "inode", "device", "bytes", "sha256", "ctime_ns", "mtime_ns"].iter()
                .all(|field| inputs[0][*field] == input[*field] && inputs[0][*field] == prepared["retained_bootstrap"][*field])
            && receipt["guard_validation"] == profile["static_guard_validation"]
            && guard["validated"] == true && guard["unit"] == self.unit
            && guard["plan_sha256"] == profile["static_guard_plan"]["sha256"]
            && guard["self_sha256"] == profile["guard"]["sha256"]
            && token["same_hook_reached_projected_token"] == true && token["worker_execution"] == false
            && [prepared, verification, drain, terminal, namespace, token, custody, placement, ram]
                .iter().all(|proof| proof["publication_authorized"] == false))
    }

    fn retained_99579782_230_preflight(&self, receipt: &Value, profile: &Value) -> Result<bool> {
        let source = binding(&receipt["source"])?;
        let prepared = source.sealed()?;
        let terminal = binding(&prepared["predecessor_terminal"])?.sealed()?;
        let verification = binding(&receipt["prior_playback"])?.sealed()?;
        let namespace = binding(&receipt["namespace"])?.sealed()?;
        let scope = binding(&namespace["scope"])?.sealed()?;
        let checked_guard = binding(&receipt["guard_validation"])?.sealed()?;
        let plan = binding(&profile["static_guard_plan"])?.sealed()?;
        let token = binding(&receipt["token_access"])?.sealed()?;
        let custody = binding(&receipt["bootstrap_custody"])?.sealed()?;
        let checkpoint_names = binding(&profile["epoch_hashes"])?;
        let node = Bound::new(text(&profile["node"], "path")?, text(&profile["node"], "sha256")?);
        node.artifact()?;
        ensure!(fs::metadata(&node.path)?.len() == num(&profile["node"], "bytes")?,
            "epoch 230 retained node length changed");
        for key in ["worker", "guard"] {
            binding(&profile[key])?.artifact()?;
        }
        ensure!(hash(&checkpoint_names.path)? == checkpoint_names.sha256
            && checkpoint_names.sha256 == text(&prepared["checkpoint_names"], "sha256")?
            && scope["checkpoint"] == profile["epoch_hashes"], "epoch 230 checkpoint names changed");

        let entries = profile["readonly_bindings"].as_array().context("epoch 230 recorded inputs")?;
        let fixtures = scope["bindings"].as_array().context("epoch 230 fixture bindings")?;
        let indexes = scope["indexes"].as_array().context("epoch 230 fixture indexes")?;
        let identities = namespace["index_identities"].as_array().context("epoch 230 hashed indexes")?;
        let mounted = token["readonly_destinations"].as_array().context("epoch 230 mount proof")?;
        ensure!(entries.len() == 4 && fixtures.len() == 5 && indexes.len() == 2
            && identities.len() == 2 && mounted.len() == entries.len(),
            "epoch 230 bootstrap, genesis or index proof is missing");
        let mut bound_views = Vec::with_capacity(entries.len());
        for (i, entry) in entries.iter().enumerate() {
            let path = Path::new(text(entry, "path")?);
            let target = Path::new(text(entry, "destination")?);
            let meta = fs::symlink_metadata(path)?;
            let placeholder = fs::symlink_metadata(target)?;
            let fixture = if i < 2 { &fixtures[i] } else { &indexes[i - 2] };
            let target_field = if i < 2 { "destination" } else { "production_destination" };
            ensure!(
                path.canonicalize()? == path && target.canonicalize()? == target
                    && target.starts_with(self.root)
                    && entry["destination"] == fixture[target_field] && entry["destination"] == mounted[i]
                    && entry["path"] == fixture["path"] && entry["bytes"] == fixture["size"]
                    && meta.is_file() && meta.nlink() == 1
                    && placeholder.uid() == 0 && placeholder.is_file() && placeholder.len() == 0
                    && meta.dev() == num(entry, "device")? && meta.ino() == num(entry, "inode")?
                    && meta.len() == num(entry, "bytes")?
                    && meta.mtime() as i128 * 1_000_000_000 + meta.mtime_nsec() as i128 == num(entry, "mtime_ns")? as i128
                    && meta.ctime() as i128 * 1_000_000_000 + meta.ctime_nsec() as i128 == num(entry, "ctime_ns")? as i128
                    && ["device", "inode", "mtime_ns", "ctime_ns"].iter().all(|field| entry[*field] == fixture[*field]),
                "epoch 230 retained input projection changed: {}", target.display()
            );
            if i < 2 {
                ensure!(meta.uid() == 0 && meta.mode() & 0o222 == 0,
                    "epoch 230 bootstrap or genesis source is writable");
            } else {
                let identity = &identities[i - 2];
                ensure!(meta.uid() == 1000 && meta.mode() & 0o777 == 0o600
                    && entry["path"] == identity["source"]
                    && fixture["destination"] == identity["destination"]
                    && entry["kind"] == fixture["kind"]
                    && ["device", "inode", "bytes", "sha256"].iter().all(|field| entry[*field] == identity[*field]),
                    "epoch 230 retained index differs from the immutable fixture evidence");
            }
            bound_views.push(format!("{}:{}", path.display(), target.display()));
        }
        let input = &custody["input"];
        let guard = &checked_guard["validation"];
        let guard_scope_matches = if self.unit == RETAINED_99579782_RETRY_230.unit {
            let retirement = Bound::new(
                "/var/lib/jetstreamer/horizon230-99579782-stopped-accounts-retirement-v1/completion.json",
                "6f3b8ad6fca7dbca2e2681250bb0a6a02aaced862a73f93c8f9040c4e537fe23",
            );
            retirement.sealed()?;
            checked_guard["schema"] == "foundation-epoch230-99579782-retry-static-guard-v1"
                && checked_guard["retirement"] == json!(retirement)
                && profile["closed_accounts_retirement"] == checked_guard["retirement"]
                && plan["unit"] == self.unit
        } else {
            checked_guard["namespace"] == profile["namespace"]
                && checked_guard["predecessor_source"] == receipt["source"]
        };
        Ok(source.sha256 == "734aa5ab2ac9e7ce41a2382c36135e018d46f8d53d96659e5c33d5501793e453"
            && receipt["profile"] == json!(self.profile())
            && receipt["source"] == profile["source_window"] && receipt["source"] == scope["source"]
            && prepared["schema"] == "foundation-epoch230-99579782-verified-predecessor-source-v1"
            && prepared["bootstrap_slot"] == self.first - 1
            && prepared["first_slot"] == self.first && prepared["last_slot"] == self.last
            && prepared["positions"] == 23_775 && prepared["expected_finalized_blocks"] == 22_200
            && prepared["expected_overlap_positions"] == 15_822 && prepared["expected_overlap_blocks"] == 14_800
            && prepared["new_bootstrap_transfer_bytes"] == 0 && prepared["strict_overlap_required"] == true
            && profile["schema"] == "foundation-epoch230-hourly-runtime-profile-v1"
            && receipt["first_slot"] == self.first && receipt["first_recorded_slot"] == self.first
            && profile["first_slot"] == self.first && profile["first_recorded_slot"] == self.first
            && profile["last_slot"] == self.last && profile["range"] == json!([self.first, self.last])
            && profile["node"] == prepared["candidate_node"] && profile["worker"] == prepared["candidate_worker"]
            && profile["properties"]["BindReadOnlyPaths"] == bound_views.join(" ")
            && profile["properties"]["MemoryMax"] == self.producer_memory.to_string()
            && profile["properties"]["MemorySwapMax"] == "0"
            && profile["control_memory_bytes"] == self.control_memory()
            && profile["guarded_whole_tree_cap_bytes"] == self.scratch_cap
            && profile["guard_cpu"] == 26 && profile["terminal_cpu"] == 27
            && receipt["prior_playback"] == profile["prior_playback"]
            && receipt["prior_playback"] == prepared["predecessor_verification"]
            && profile["prior_terminal"] == prepared["predecessor_terminal"]
            && terminal["guard_drained"] == true && terminal["failure"].is_null()
            && terminal["invocation_id"] == prepared["predecessor_invocation"]
            && terminal["private_output"]["terminal_checkpoint"] == prepared["prior_full_bank"]
            && verification["terminal"] == prepared["predecessor_terminal"]
            && verification["verified"] == true && verification["positions"] == 15_822 && verification["blocks"] == 14_800
            && receipt["namespace"] == profile["namespace"]
            && namespace["namespace_drained"] == true && namespace["worker_started"] == false
            && receipt["bootstrap_custody"] == profile["bootstrap_custody"]
            && receipt["bootstrap_custody"] == prepared["retained_bootstrap_custody"]
            && custody["bootstrap_slot"] == self.first - 1 && custody["whole_file_sha256_verified_by_restore"] == true
            && custody["copy_drained"] == true && input["generation"] == "1633495977978079"
            && ["path", "inode", "device", "bytes", "sha256", "ctime_ns", "mtime_ns"].iter()
                .all(|field| entries[0][*field] == input[*field] && entries[0][*field] == prepared["retained_bootstrap"][*field])
            && receipt["guard_validation"] == profile["static_guard_validation"]
            && guard_scope_matches
            && checked_guard["plan"] == profile["static_guard_plan"]
            && plan["worker_root"] == self.root && plan["maximum_root_physical_bytes"] == self.scratch_cap
            && guard["validated"] == true && guard["unit"] == self.unit
            && guard["plan_sha256"] == profile["static_guard_plan"]["sha256"]
            && guard["self_sha256"] == profile["guard"]["sha256"]
            && token["same_hook_reached_projected_token"] == true && token["worker_execution"] == false
            && receipt["worker_execution"] == false
            && [prepared, verification, terminal, namespace, checked_guard, token, custody]
                .iter().all(|proof| proof["publication_authorized"] == false))
    }

    pub(super) fn verify_live_readonly_inputs(profile: &Value, pid: u64) -> Result<()> {
        let process = PathBuf::from(format!("/proc/{pid}"));
        let mounts = fs::read_to_string(process.join("mountinfo"))?;
        let inputs = profile["readonly_bindings"].as_array().context("focused replay input list")?;
        for input in inputs {
            let destination = text(input, "destination")?;
            let metadata = fs::metadata(process.join("root").join(destination.trim_start_matches('/')))?;
            let read_only = mounts.lines().any(|line| {
                let mut fields = line.split_whitespace();
                fields.nth(4) == Some(destination)
                    && fields.next().is_some_and(|options| options.split(',').any(|option| option == "ro"))
            });
            ensure!(
                read_only && metadata.dev() == num(input, "device")?
                    && metadata.ino() == num(input, "inode")? && metadata.len() == num(input, "size")?,
                "focused producer lost its read-only input view at {destination}"
            );
        }
        Ok(())
    }

    fn held_128186873_296_preflight(&self, receipt: &Value, profile: &Value) -> Result<bool> {
        let source = Bound::new(
            "/var/lib/jetstreamer/horizon296-128186873-held-runtime-preparation-v1/preparation.json",
            "14e6a16da6d9077e2fdd1c103dd88f8d14d11e01e622dd0c31bb05df0fc16012",
        );
        let verification = Bound::new(
            "/var/lib/jetstreamer/horizon296-codec-window-128179866-v1/verification-run-v1/completion.json",
            "ea7d20425f563f16544d65a6f752ce45878f7c94fa01c679dc3bddf1bd6441b9",
        );
        let namespace = Bound::new(
            "/var/lib/jetstreamer/horizon296-128186873-held-namespace-v1/namespace-completion.json",
            "58d178817f991736a23a382b6e56d03f8e875888c2d75917fea65325398d19a0",
        );
        let state = Path::new(self.state);
        let guard_validation = Bound::new(
            state.join("static-guard-validation.json"),
            "3fabf6d141a15e9c0c170b6c0e144085cad1c833cc628ccef02fe09d087342be",
        );
        let prepared = source.sealed()?;
        let prior = verification.sealed()?;
        let namespace_body = namespace.sealed()?;
        let checked_guard = guard_validation.sealed()?;
        let plan_ref = binding(&checked_guard["plan"])?;
        let plan = plan_ref.sealed()?;
        let custody = binding(&prepared["bootstrap_custody"])?.sealed()?;
        let checkpoint_names = binding(&profile["epoch_hashes"])?;
        checkpoint_names.bytes(true)?;

        for key in ["node", "worker", "guard"] {
            ensure!(profile[key] == prepared["candidate_images"][key],
                "epoch 296 held {key} does not match runtime preparation");
            binding(&profile[key])?.artifact()?;
        }

        let inputs = prepared["readonly_bindings"].as_array().context("epoch 296 held inputs")?;
        let views = namespace_body["bound_read_only_views"].as_array().context("epoch 296 namespace views")?;
        ensure!(profile["readonly_bindings"] == prepared["readonly_bindings"],
            "epoch 296 held bootstrap, genesis or compact index binding changed");
        self.verify_296_fixture_mounts(inputs, views)?;
        let validation = &checked_guard["validation"];
        let bootstrap = &custody["input"];
        Ok(receipt["profile"] == json!(self.profile())
            && receipt["first_slot"] == self.first && receipt["worker_execution"] == false
            && profile["schema"] == "foundation-epoch296-hourly-runtime-profile-v1"
            && profile["epoch"] == self.epoch && profile["publication_authorized"] == false
            && profile["first_slot"] == self.first && profile["first_recorded_slot"] == self.first
            && profile["last_slot"] == self.last
            && profile["guard_cpu"] == 26 && profile["terminal_cpu"] == 27
            && profile["properties"]["MemorySwapMax"] == "0"
            && profile["source"] == json!(source)
            && profile["predecessor_verification"] == json!(verification)
            && profile["bootstrap_custody"] == prepared["bootstrap_custody"]
            && profile["static_guard_plan"] == json!(plan_ref)
            && profile["static_guard_validation"] == json!(guard_validation)
            && checkpoint_names.sha256 == text(&prepared["checkpoint_names"], "sha256")?
            && namespace_body["checkpoint_names"]["sha256"] == checkpoint_names.sha256
            && namespace_body["first_slot"] == self.first && namespace_body["last_slot"] == self.last
            && namespace_body["namespace_drained"] == true && namespace_body["worker_started"] == false
            && namespace_body["manager"]["Result"] == "success"
            && namespace_body["production_replay_authorized"] == false
            && prepared["prior_verification"] == json!(verification)
            && prior["terminal"] == prepared["prior_terminal"] && prior["verified"] == true
            && prior["positions"] == 15_013 && prior["blocks"] == 14_700
            && prepared["first_slot"] == self.first && prepared["last_slot"] == self.last
            && prepared["expected_positions"] == self.last - self.first + 1
            && prepared["new_bootstrap_transfer_bytes"] == 0
            && prepared["proposed_home_bytes"] == self.scratch_cap
            && prepared["proposal_evidence_bytes"] == self.receipt_disk
            && prepared["proposed_producer_ram_bytes"] == self.producer_memory
            && prepared["proposed_guard_ram_bytes"] == 1_u64 << 30
            && custody["bootstrap_slot"] == self.first - 1
            && custody["copy_drained"] == true && custody["whole_file_sha256_verified_by_restore"] == true
            && bootstrap["generation"] == "1649156952278227" && bootstrap["bytes"] == inputs[0]["size"]
            && ["path", "sha256", "device", "inode", "mtime_ns", "ctime_ns"]
                .into_iter().all(|key| bootstrap[key] == inputs[0][key])
            && plan_ref.path == state.join("static-guard-plan.json")
            && plan["unit"] == self.unit && plan["worker_root"] == self.root
            && plan["maximum_root_physical_bytes"] == self.scratch_cap
            && plan["minimum_free_bytes"] == 3_770_104_987_645_u64
            && checked_guard["namespace"] == json!(namespace)
            && checked_guard["preparation"] == json!(source)
            && checked_guard["guard"] == profile["guard"]
            && validation["plan_sha256"] == plan_ref.sha256 && validation["validated"] == true
            && validation["self_sha256"] == profile["guard"]["sha256"]
            && [prepared, prior, namespace_body, checked_guard, custody]
                .iter().all(|proof| proof["publication_authorized"] == false))
    }

    fn verify_296_fixture_mounts(&self, inputs: &[Value], views: &[Value]) -> Result<()> {
        ensure!(inputs.len() == 5 && views.len() == 6, "epoch 296 fixture mount count changed");
        let nanos = |seconds: i64, fraction: i64| {
            seconds.checked_mul(1_000_000_000)?.checked_add(fraction)
        };
        for (input, view) in inputs.iter().zip(views) {
            let source_path = Path::new(text(input, "path")?);
            let destination = Path::new(text(input, "destination")?);
            let metadata = fs::symlink_metadata(source_path)?;
            let placeholder = fs::symlink_metadata(destination)?;
            let id = format!("{}:{}:{}", metadata.dev(), metadata.ino(), metadata.len());
            ensure!(
                source_path.canonicalize()? == source_path
                    && destination.starts_with(self.root) && destination.canonicalize()? == destination
                    && metadata.is_file() && metadata.nlink() == 1
                    && metadata.dev() == num(input, "device")? && metadata.ino() == num(input, "inode")?
                    && metadata.len() == num(input, "size")? && u64::from(metadata.uid()) == num(input, "uid")?
                    && u64::from(metadata.mode() & 0o7777) == num(input, "mode")?
                    && nanos(metadata.mtime(), metadata.mtime_nsec()) == input["mtime_ns"].as_i64()
                    && nanos(metadata.ctime(), metadata.ctime_nsec()) == input["ctime_ns"].as_i64()
                    && *view == id
                    && placeholder.is_file() && placeholder.uid() == 0
                    && placeholder.nlink() == 1 && placeholder.len() == 0
                    && placeholder.mode() & 0o222 == 0,
                "epoch 296 read-only binding differs from the namespace proof: {}", destination.display()
            );
        }
        Ok(())
    }

    fn adjacent_296_preflight(&self, receipt: &Value, profile: &Value) -> Result<()> {
        let (profile_schema, input_schema, namespace_schema, generation, footprint_bytes, prior_positions, prior_blocks) =
            if self.unit == ADJACENT_128237150_296.unit {
                (
                    "foundation-epoch296-128237150-adjacent-prepared-profile-v1",
                    "foundation-epoch296-128237150-verified-adjacent-inputs-v1",
                    "foundation-epoch296-128237150-adjacent-namespace-completion-v1",
                    "1649156948089100",
                    72_487_878_656_u64,
                    7_768,
                    7_600,
                )
            } else if self.unit == ADJACENT_128229757_296.unit {
                (
                    "foundation-epoch296-128229757-adjacent-prepared-profile-v1",
                    "foundation-epoch296-128229757-adjacent-verified-inputs-v1",
                    "foundation-epoch296-128229757-adjacent-namespace-completion-v1",
                    "1649156950141055",
                    72_380_862_464_u64,
                    6_865,
                    6_700,
                )
            } else if self.unit == ADJACENT_128221989_296.unit {
                (
                    "foundation-epoch296-128221989-adjacent-prepared-profile-v1",
                    "foundation-epoch296-128221989-adjacent-verified-inputs-v1",
                    "foundation-epoch296-128221989-adjacent-namespace-completion-v1",
                    "1649156954832268",
                    72_345_567_232_u64,
                    7_205,
                    7_000,
                )
            } else if self.unit == ADJACENT_128215124_296.unit {
                (
                    "foundation-epoch296-128215124-adjacent-prepared-profile-v1",
                    "foundation-epoch296-128215124-verified-adjacent-inputs-v1",
                    "foundation-epoch296-128215124-adjacent-namespace-completion-v1",
                    "1649156947295907",
                    72_222_564_352_u64,
                    7_976,
                    7_800,
                )
            } else if self.unit == ADJACENT_128207919_296.unit {
                (
                    "foundation-epoch296-128207919-adjacent-prepared-profile-v1",
                    "foundation-epoch296-128207919-verified-adjacent-inputs-v1",
                    "foundation-epoch296-128207919-adjacent-namespace-completion-v1",
                    "1649156954150647",
                    72_111_673_344_u64,
                    6_551,
                    6_400,
                )
            } else if self.unit == ADJACENT_128199943_296.unit {
                (
                    "foundation-epoch296-128199943-adjacent-prepared-profile-v1",
                    "foundation-epoch296-128199943-verified-adjacent-inputs-v1",
                    "foundation-epoch296-128199943-adjacent-namespace-completion-v1",
                    "1649156953304230",
                    72_001_032_192_u64,
                    6_519,
                    6_400,
                )
            } else {
                (
                    "foundation-epoch296-hourly-runtime-profile-v1",
                    "foundation-epoch296-128193392-verified-adjacent-inputs-v1",
                    "foundation-epoch296-128193392-workerless-namespace-v1",
                    "1649156945697755",
                    71_894_339_584_u64,
                    22_020,
                    21_600,
                )
            };
        let verified = binding(&receipt["verified_adjacent_inputs"])?;
        let inputs = verified.sealed()?;
        let prior = binding(&inputs["predecessor_full_poh"])?.sealed()?;
        let terminal = binding(&inputs["predecessor_terminal"])?.sealed()?;
        let custody = binding(&receipt["bootstrap_custody"])?.sealed()?;
        let footprint = binding(&receipt["bootstrap_footprint"])?.sealed()?;
        let projection = binding(&receipt["bootstrap_projection"])?.sealed()?;
        let namespace = binding(&receipt["namespace"])?.sealed()?;
        let checked_guard = binding(&receipt["guard_validation"])?.sealed()?;
        let guard_plan = binding(&profile["static_guard_plan"])?.sealed()?;
        let checkpoint_names = binding(&profile["epoch_hashes"])?;
        checkpoint_names.bytes(true)?;
        for image in ["node", "worker", "guard"] {
            binding(&profile[image])?.artifact()?;
        }

        let mounts = profile["readonly_bindings"].as_array().context("epoch 296 adjacent mount plan")?;
        let views = namespace["result"]["binds"].as_array().context("epoch 296 adjacent fixture mounts")?;
        self.verify_296_fixture_mounts(mounts, views)?;
        let projected = &mounts[0];
        let restored = &custody["input"];
        let inspected = &footprint["independently_rehashed_snapshot"];
        let metadata = fs::symlink_metadata(text(projected, "path")?)?;
        ensure!(
            receipt["schema"] == self.preflight_schema
                && receipt["profile"] == json!(self.profile())
                && receipt["epoch"] == self.epoch
                && receipt["first_recorded_slot"] == self.first
                && receipt["first_slot"] == self.first && receipt["last_slot"] == self.last
                && receipt["worker_execution"] == false && receipt["replay_admitted"] == false
                && profile["schema"] == profile_schema
                && profile["epoch"] == self.epoch && profile["unit"] == self.unit
                && profile["run_root"] == self.root && profile["first_slot"] == self.first
                && profile["first_recorded_slot"] == self.first && profile["last_slot"] == self.last
                && profile["properties"]["MemorySwapMax"] == "0"
                && profile["properties"]["AllowedCPUs"] == self.cpus
                && profile["producer_memory_bytes"] == self.producer_memory
                && profile["guard_memory_bytes"] == 1_u64 << 30
                && profile["terminal_memory_bytes"] == self.control_memory()
                && profile["guard_cpu"] == 26 && profile["terminal_cpu"] == 27
                && profile["guarded_whole_tree_cap_bytes"] == self.scratch_cap
                && profile["external_receipts_bytes"] == self.receipt_disk
                && profile["namespace"] == receipt["namespace"]
                && profile["verified_inputs"] == json!(verified)
                && profile["bootstrap_custody"] == receipt["bootstrap_custody"]
                && profile["bootstrap_projection"] == receipt["bootstrap_projection"]
                && profile["bootstrap_footprint"] == receipt["bootstrap_footprint"]
                && profile["static_guard_validation"] == receipt["guard_validation"]
                && profile["predecessor_verification"] == inputs["predecessor_full_poh"]
                && [receipt, profile, &inputs, &prior, &terminal, &custody, &projection, &namespace]
                    .iter().all(|item| item["publication_authorized"] == false),
            "epoch 296 adjacent profile or admission scope changed",
        );
        ensure!(
            inputs["schema"] == input_schema
                && inputs["first_slot"] == self.first && inputs["last_slot"] == self.last
                && inputs["expected_positions"] == self.last - self.first + 1
                && inputs["expected_positions"] == profile["expected_positions"]
                && inputs["expected_poH_blocks"] == if self.unit == ADJACENT_128237150_296.unit { 7_200 } else if self.unit == ADJACENT_128229757_296.unit { 7_600 } else if self.unit == ADJACENT_128221989_296.unit { 6_700 } else if self.unit == ADJACENT_128215124_296.unit { 7_000 } else if self.unit == ADJACENT_128207919_296.unit { 7_800 } else { 6_400 }
                && profile["expected_poh_blocks"] == inputs["expected_poH_blocks"]
                && profile["terminal_blockhash"] == inputs["terminal_blockhash"]
                && inputs["bootstrap_custody"] == receipt["bootstrap_custody"]
                && inputs["bootstrap_footprint"] == receipt["bootstrap_footprint"]
                && inputs["checkpoint_names"]["sha256"] == checkpoint_names.sha256
                && prior["verified"] == true && prior["positions"] == prior_positions && prior["blocks"] == prior_blocks
                && prior["terminal"] == inputs["predecessor_terminal"]
                && prior["producer_invocation"] == terminal["invocation_id"]
                && terminal["state"] == "checkpoint-verified"
                && terminal["producer_drained"] == true && terminal["guard_drained"] == true
                && terminal["private_output"]["terminal_checkpoint"] == inputs["predecessor_checkpoint"]
                && inputs["predecessor_checkpoint"]["slot"] == self.first - 1
                && inputs["predecessor_checkpoint"]["last_blockhash"] == inputs["bootstrap_blockhash"],
            "epoch 296 adjacent range does not extend the independently verified predecessor",
        );
        ensure!(
            custody["bootstrap_slot"] == self.first - 1 && custody["copy_drained"] == true
                && custody["whole_file_sha256_verified_by_restore"] == true
                && restored["generation"] == generation && restored["bytes"] == projected["size"]
                && footprint["bootstrap"] == receipt["bootstrap_custody"]
                && footprint["block_rounded_regular_bytes"] == footprint_bytes
                && footprint["verified_snapshot_sha256"] == restored["sha256"]
                && projection["custody"] == receipt["bootstrap_custody"]
                && projection["rehash"] == receipt["bootstrap_footprint"]
                && projection["previous_ctime_ns"] == restored["ctime_ns"]
                && projection["previous_ctime_ns"] == inspected["ctime_ns"]
                && &projection["projected_identity"] == projected
                && ["path", "sha256", "device", "inode", "mtime_ns"]
                    .into_iter().all(|key| restored[key] == projected[key] && restored[key] == inspected[key])
                && projected["gid"] == 1000 && metadata.gid() == 1000 && projected["mode"] == 0o440
                && namespace["schema"] == namespace_schema
                && namespace["namespace_drained"] == true && namespace["worker_execution"] == false
                && namespace["pid1_success_cursor"].as_str().is_some_and(|cursor| !cursor.is_empty())
                && views[5] == views[1],
            "epoch 296 adjacent bootstrap, read-only projection or namespace fixture changed",
        );
        ensure!(
            guard_plan["unit"] == self.unit && guard_plan["worker_root"] == self.root
                && guard_plan["maximum_root_physical_bytes"] == self.scratch_cap
                && guard_plan["minimum_free_bytes"] == 3_770_104_987_645_u64
                && checked_guard["validated"] == true && checked_guard["unit"] == self.unit
                && checked_guard["plan_sha256"] == profile["static_guard_plan"]["sha256"]
                && checked_guard["self_sha256"] == profile["guard"]["sha256"],
            "epoch 296 adjacent static guard or protected floor changed",
        );
        Ok(())
    }

    fn adjacent230_preflight(&self, receipt: &Value, profile: &Value) -> Result<()> {
        let (scratch, guard) = if self.unit == ADJACENT_99603083_230.unit {
            (96_u64 << 30, ADJACENT_99603083_230_GUARD)
        } else if self.unit == ADJACENT_99610874_230.unit {
            (96_u64 << 30, ADJACENT_99610874_230_GUARD)
        } else if self.unit == COLD_CURSOR_RETRY_99610874_230.unit {
            (96_u64 << 30, COLD_CURSOR_RETRY_99610874_230_GUARD)
        } else if self.unit == SCRATCH_RETRY_99610874_230.unit {
            (112_u64 << 30, SCRATCH_RETRY_99610874_230_GUARD)
        } else if self.unit == RETAINED_99625903_230.unit {
            (384_u64 << 30, RETAINED_99625903_230_GUARD)
        } else if self.unit == RETAINED_99618434_230.unit {
            (256_u64 << 30, RETAINED_99618434_230_GUARD)
        } else if self.unit == SCRATCH_RETRY_V4_99610874_230.unit {
            (144_u64 << 30, SCRATCH_RETRY_V4_99610874_230_GUARD)
        } else if self.unit == REPAIR_99610874_230.unit {
            (96_u64 << 30, REPAIR_99610874_230_GUARD)
        } else if self.unit == TRACE_99610874_230.unit {
            (96_u64 << 30, TRACE_99610874_230_GUARD)
        } else if self.unit == ADJACENT_99595323_230.unit {
            (96_u64 << 30, ADJACENT_99595323_230_GUARD)
        } else {
            (128_u64 << 30, ADJACENT_99587581_230_GUARD)
        };
        for name in ["node", "worker", "guard", "runner", "issuer"] {
            binding(&profile[name])?.artifact()?;
        }
        if self.unit == TRACE_99610874_230.unit {
            ensure!(
                profile["environment"]["JETSTREAMER_HISTORICAL_TRACE"] == "1",
                "epoch 230 trace must enable the historical trace environment",
            );
        }
        let namespace_receipt = binding(&receipt["namespace_report"])?.sealed()?;
        let extended = self.unit == RETAINED_99625903_230.unit;
        let retained = self.unit == RETAINED_99618434_230.unit || extended;
        let namespace = if retained {
            ensure!(namespace_receipt["returncode"] == 0, "retained epoch 230 namespace probe failed");
            let required = binding(&profile["required_predecessor"])?;
            if extended {
                ensure!(
                    required == binding(&profile["source_window"])?
                        && required.sha256 == "a9ee9a354aeca3797270006b5ff0afaa06c19577a77a1603ad609b5d76e9e961",
                    "extended epoch 230 source scope differs",
                );
                let source = required.sealed()?;
                let terminal = binding(&source["predecessor_terminal"])?.sealed()?;
                let drain = binding(&source["predecessor_drain"])?.sealed()?;
                let completion = binding(&drain["completion"])?.sealed()?;
                ensure!(
                    source["predecessor_bank"]["slot"] == 99_618_434
                        && terminal["state"] == "checkpoint-verified"
                        && terminal["producer_drained"] == true && terminal["guard_drained"] == true
                        && terminal["private_output"]["terminal_checkpoint"] == source["predecessor_bank"]
                        && drain["pid1_success_cursor"].as_str().is_some_and(|cursor| !cursor.is_empty())
                        && completion["full_poh_verified"] == true
                        && completion["producer_invocation"] == terminal["invocation_id"]
                        && completion["terminal"] == source["predecessor_terminal"],
                    "extended epoch 230 predecessor lacks a verified terminal and PoH drain",
                );
            } else {
                ensure!(
                    required.sha256 == "b3ffbd8fe4bd8267de24c8212d269a633bd353425e55ea5a96b550fa0de5efb8"
                        && required.sealed()?["checkpoint"]["slot"] == 99_610_874,
                    "retained epoch 230 predecessor differs",
                );
            }
            serde_json::from_str(text(&namespace_receipt, "stdout")?)?
        } else {
            namespace_receipt
        };
        let fixture = binding(&profile["startup_fixture"])?.sealed()?;
        let custody = binding(&profile["bootstrap_custody"])?.sealed()?;
        let bank = binding(&profile["bootstrap_bank"])?.sealed()?;
        binding(&profile["source_window"])?.sealed()?;
        binding(&profile["checkpoint_names"])?.bytes(true)?;
        let inputs = profile["readonly_bindings"].as_array().context("epoch 230 input bindings")?;
        let repair = retained || [REPAIR_99610874_230.unit, SCRATCH_RETRY_99610874_230.unit, SCRATCH_RETRY_V4_99610874_230.unit, COLD_CURSOR_RETRY_99610874_230.unit].contains(&self.unit);
        let projections = if repair { 5 } else { 4 };
        ensure!(
            receipt["schema"] == self.preflight_schema
                && receipt["first_slot"] == self.first && receipt["last_slot"] == self.last
                && receipt["worker_started"] == false && receipt["namespace_drained"] == true
                && receipt["replay_admitted"] == false && receipt["publication_authorized"] == false
                && binding(&profile["exact_namespace"])?.sealed()? == *receipt
                && receipt["readonly_projection_count"] == projections && inputs.len() == projections
                && namespace["scratch_tmpfs_noswap"] == true
                && profile["first_slot"] == self.first && profile["last_slot"] == self.last
                && profile["epoch"] == self.epoch && profile["unit"] == self.unit
                && profile["run_root"] == self.root && profile["producer_cpu_set"] == self.cpus
                && profile["guard_cpu"] == 6 && profile["terminal_cpu"] == 11
                && profile["producer_memory_bytes"] == self.producer_memory
                && profile["guard_memory_bytes"] == (1_u64 << 30)
                && profile["terminal_memory_bytes"] == self.control_memory()
                && profile["memory_swap_max_bytes"] == 0
                && profile["home_tree_cap_bytes"] == self.scratch_cap
                && profile["external_home_reserve_bytes"] == self.receipt_disk
                && profile["scratch_tmpfs_noswap_bytes"] == scratch
                && profile["scratch_trip_bytes"] == scratch - (64_u64 << 20)
                && receipt["scratch_tmpfs_noswap_bytes"] == profile["scratch_tmpfs_noswap_bytes"]
                && profile["guard"]["path"] == guard
                && profile["guard"] == fixture["guard"]
                && fixture["fixture_drained"] == true
                && fixture["actual_historical_worker_started"] == false
                && bank["matched"]["slot"] == self.first - 1 && bank["reader_drained"] == true
                && custody["copy_drained"] == true
                && custody["input"]["sha256"] == inputs[3]["sha256"]
                && custody["input"]["path"] == inputs[3]["path"]
                && profile["publication_authorized"] == false,
            "epoch 230 split replay differs from its qualified resource and input scope",
        );
        if repair {
            let ledger = Path::new(self.root).join("ledger");
            let worker = ledger.join("historical-worker");
            let snapshot_name = Path::new(text(&inputs[3], "path")?)
                .file_name().context("epoch 230 repair snapshot filename")?;
            let parent = if extended {
                Bound::new(
                    "/var/lib/jetstreamer/horizon230-99625903-retained-parent-deployment-v1/acceptance.json",
                    "598fae4db372909decffd513fe63b0e3d1ec64e12663149df2c9b252c1ebef4d",
                )
            } else if retained {
                Bound::new(
                    "/var/lib/jetstreamer/horizon230-99618434-retained-parent-deployment-v1/acceptance.json",
                    "31d4c60f854a7cb179112adfabb2ddbcf21b66c99314d424a812135d9fa51e76",
                )
            } else if self.unit == SCRATCH_RETRY_V4_99610874_230.unit {
                let pressure = Bound::new(
                    "/var/lib/jetstreamer/horizon230-99610874-scratch-retry-pressure-v4/retry-pressure.json",
                    "da11b503cc24d4e3dcfdb9e331953beb468f3864dd312e46c8626b12935d6144",
                );
                let sizing = pressure.sealed()?;
                ensure!(
                    profile["retry_pressure"] == json!(pressure)
                        && sizing["checkpoint"] == self.last
                        && sizing["proposed_scratch_tmpfs_noswap_bytes"] == scratch
                        && sizing["proposed_home_tree_cap_bytes"] == self.scratch_cap
                        && sizing["proposed_producer_memory_bytes"] == self.producer_memory
                        && sizing["worker"] == profile["worker"],
                    "epoch 230 retry mount, output or retained worker differs from the pressure receipt",
                );
                Bound::new(
                    "/var/lib/jetstreamer/horizon230-99605380-scratch-retry-parent-deployment-v4/acceptance.json",
                    option_env!("JETSTREAMER_EPOCH230_99610874_SCRATCH_RETRY_V4_PARENT_SHA256").unwrap_or_default(),
                )
            } else if self.unit == SCRATCH_RETRY_99610874_230.unit {
                let evidence = Bound::new(
                    "/var/lib/jetstreamer/horizon230-99610874-post-scratch-stop-v1/retry-pressure-evidence.json",
                    "e8a7a332882ccbc67ffc5111cd29897a4b711537c4cc5fbce5b4efbbc56f6e97",
                );
                let sizing = evidence.sealed()?;
                ensure!(
                    profile["retry_pressure"] == json!(evidence)
                        && sizing["proposal"]["scratch_tmpfs_noswap_bytes"] == scratch
                        && sizing["proposal"]["producer_memory_bytes"] == self.producer_memory
                        && sizing["source"]["worker"] == profile["worker"],
                    "epoch 230 retry sizing, worker or prior closure evidence changed",
                );
                Bound::new(
                    "/var/lib/jetstreamer/horizon230-99605380-scratch-retry-parent-deployment-v3/acceptance.json",
                    option_env!("JETSTREAMER_EPOCH230_99610874_SCRATCH_RETRY_PARENT_SHA256").unwrap_or_default(),
                )
            } else if self.unit == COLD_CURSOR_RETRY_99610874_230.unit {
                Bound::new(
                    "/var/lib/jetstreamer/horizon230-99605380-cold-cursor-distinct-parent-deployment-v3/acceptance.json",
                    "7ceecf7069786f48075dc19493c75d156f0454af8e58181963995a21c0c79950",
                )
            } else {
                Bound::new(
                    "/var/lib/jetstreamer/horizon230-99605380-scoped-parent-deployment-v1/acceptance.json",
                    "08818541266640a79108835afe94d0bd6649e7c6d6e9a685a4dde717c890fdd5",
                )
            };
            let accepted = parent.sealed()?;
            let bound_mounts = namespace["binds"].as_array().context("epoch 230 repair namespace mounts")?;
            let input_mounts = inputs.iter().map(|input| {
                Ok(json!(format!("{}:{}:{}", num(input, "device")?, num(input, "inode")?, num(input, "size")?)))
            }).collect::<Result<Vec<_>>>()?;
            ensure!(
                binding(&profile["parent_acceptance"])? == parent
                    && profile["node"] == accepted["node"]
                    && profile["worker"] == accepted["worker"]
                    && bound_mounts == &input_mounts
                    && inputs[3]["destination"] == json!(ledger.join(snapshot_name))
                    && inputs[4]["destination"] == json!(worker)
                    && inputs[4]["kind"] == "historical-worker"
                    && inputs[4]["path"] == profile["worker"]["path"]
                    && inputs[4]["sha256"] == profile["worker"]["sha256"]
                    && inputs[4]["sha256"] == if extended {
                        "403b9c93c6c6876e8b8987b1ec20b65ee106eb46b9403f007d104243d70b25fd"
                    } else if retained {
                        "49ddd332a960b1d6c9a3a90bca6d85491cb97ca3e9b0fa43bd3f021bb704b9cd"
                    } else {
                        "d3a95668d141ede8e78f393adf6d8a924e5525ffec986df38af2709f3997dc71"
                    }
                    && profile["environment"]["JETSTREAMER_HISTORICAL_WORKER_EPOCH230_HOURLY_TRANSACTION_DEMOTION"]
                        == json!(worker),
                "epoch 230 repair snapshot or accepted worker projection differs",
            );
        }
        let nanos = |seconds: i64, subsec: i64| seconds.checked_mul(1_000_000_000)?.checked_add(subsec);
        for input in inputs {
            let path = Path::new(text(input, "path")?);
            let stamp = fs::symlink_metadata(path)?;
            ensure!(
                path.canonicalize()? == path && stamp.is_file() && stamp.nlink() == 1
                    && stamp.dev() == num(input, "device")? && stamp.ino() == num(input, "inode")?
                    && stamp.len() == num(input, "size")?
                    && nanos(stamp.mtime(), stamp.mtime_nsec()) == input["mtime_ns"].as_i64()
                    && nanos(stamp.ctime(), stamp.ctime_nsec()) == input["ctime_ns"].as_i64(),
                "epoch 230 split replay input identity changed: {}", path.display(),
            );
        }
        Ok(())
    }

    fn has_split_startup(&self) -> bool {
        [
            CHECKPOINT_264.unit,
            CHECKPOINT_264_RETRY.unit,
            CHECKPOINT_264_LARGER.unit,
            CHECKPOINT_264_SCRATCH384.unit,
            CHECKPOINT_264_ADJACENT.unit,
            CHECKPOINT_264_RETAINED.unit,
            CHECKPOINT_264_114079612.unit,
            CHECKPOINT_264_114079612_OOM_RETRY.unit,
            ADJACENT_99587581_230.unit,
            ADJACENT_99595323_230.unit,
            ADJACENT_99603083_230.unit,
            ADJACENT_99610874_230.unit,
            TRACE_99610874_230.unit,
            REPAIR_99610874_230.unit,
            COLD_CURSOR_RETRY_99610874_230.unit,
            SCRATCH_RETRY_99610874_230.unit,
            SCRATCH_RETRY_V4_99610874_230.unit,
            RETAINED_99618434_230.unit,
            RETAINED_99625903_230.unit,
            RETAINED_128245311_296.unit,
            RETAINED_128258593_296.unit,
            DIRECT_128273877_296.unit,
            DIRECT_128287189_296.unit,
            DIRECT_128301969_296.unit,
            DIRECT_128311552_296.unit,
            DIRECT_128311552_296_RETRY.unit,
        ].contains(&self.unit)
    }

    fn checkpoint264_preflight(&self, receipt: &Value, profile: &Value) -> Result<()> {
        let source = binding(&profile["source"])?.sealed()?;
        let extent = binding(&profile["extent"])?.sealed()?;
        let custody = binding(&profile["bootstrap_custody"])?.sealed()?;
        let footprint = binding(&profile["bootstrap_footprint"])?.sealed()?;
        let cli = binding(&profile["native_cli_qualification"])?.sealed()?;
        let fixture = binding(&profile["startup_fixture"])?.sealed()?;
        let hourly = first_hourly(self.unit).context("missing epoch 264 roster scope")?;
        let adjacent = self.unit == CHECKPOINT_264_ADJACENT.unit;
        let oom_retry = self.unit == CHECKPOINT_264_114079612_OOM_RETRY.unit;
        let extended = self.unit == CHECKPOINT_264_114079612.unit || oom_retry;
        let retained = extended || self.unit == CHECKPOINT_264_RETAINED.unit;
        let input_count = if adjacent || retained { 7 } else { 4 };
        let (scratch, guard) = match self.unit {
            unit if unit == CHECKPOINT_264_ADJACENT.unit => (384_u64 << 30, CHECKPOINT_264_ADJACENT_GUARD),
            unit if unit == CHECKPOINT_264_114079612.unit => (288_u64 << 30, CHECKPOINT_264_114079612_GUARD),
            unit if unit == CHECKPOINT_264_114079612_OOM_RETRY.unit => (320_u64 << 30, CHECKPOINT_264_114079612_OOM_RETRY_GUARD),
            unit if unit == CHECKPOINT_264_RETAINED.unit => (288_u64 << 30, CHECKPOINT_264_RETAINED_GUARD),
            unit if unit == CHECKPOINT_264_SCRATCH384.unit => (384_u64 << 30, CHECKPOINT_264_SCRATCH384_GUARD),
            unit if unit == CHECKPOINT_264_LARGER.unit => (256_u64 << 30, CHECKPOINT_264_LARGER_GUARD),
            unit if unit == CHECKPOINT_264_RETRY.unit => (96_u64 << 30, CHECKPOINT_264_RETRY_GUARD),
            _ => (96_u64 << 30, CHECKPOINT_264_GUARD),
        };
        ensure!(
            receipt["schema"] == self.preflight_schema
                && receipt["epoch"] == self.epoch && receipt["unit"] == self.unit
                && receipt["first_slot"] == self.first && receipt["last_slot"] == self.last
                && receipt["recorded_first_slot"] == hourly.first_recorded
                && receipt["profile"] == json!(self.profile())
                && receipt["source"] == profile["source"]
                && receipt["startup_fixture"] == profile["startup_fixture"]
                && receipt["native_cli_qualification"] == profile["native_cli_qualification"]
                && receipt["worker_execution"] == false && receipt["publication_authorized"] == false
                && profile["schema"] == if retained {
                    format!("foundation-epoch264-{}-retained-split-profile-v1", self.last)
                } else {
                    format!("foundation-epoch264-{}-split-profile-v1", self.last)
                }
                && profile["epoch"] == self.epoch && profile["unit"] == self.unit
                && profile["run_root"] == self.root
                && profile["first_slot"] == self.first && profile["last_slot"] == self.last
                && profile["recorded_first_slot"] == hourly.first_recorded
                && (if adjacent {
                    source["bootstrap_checkpoint"]["slot"] == self.first - 1
                        && source["first_slot"] == self.first && source["last_slot"] == self.last
                } else if retained {
                    source["bootstrap_slot"] == self.first - 1
                        && source["first_slot"] == self.first && source["last_slot"] == self.last
                        && source["input_bytes_to_download"] == 0
                        && source["node_candidate"] == profile["node"]
                        && source["historical_worker"] == profile["worker"]
                } else {
                    source["bootstrap_slot"] == self.first - 1
                        && source["first_replay_slot"] == self.first && source["terminal_slot"] == self.last
                })
                && source["terminal_blockhash"] == profile["expected_terminal_blockhash"]
                && source["positions"] == profile["expected_positions"]
                && source[if retained { "expected_finalized_blocks" } else { "finalized_blocks" }]
                    == profile["expected_poh_blocks"]
                && extent["source"] == profile["source"]
                && extent["recorded_start_slot"] == hourly.first_recorded
                && extent["recorded_end_slot"] == self.last
                && extent["recorded_positions"] == profile["expected_recorded_positions"]
                && extent["recorded_poh_blocks"] == profile["expected_recorded_poh_blocks"]
                && extent["warmup_positions"] == profile["expected_warmup_positions"]
                && extent["warmup_blocks"] == profile["expected_warmup_blocks"]
                && profile["home_tree_cap_bytes"] == self.scratch_cap
                && profile["external_home_reserve_bytes"] == self.receipt_disk
                && profile["producer_cpu_set"] == self.cpus
                && profile["producer_memory_bytes"] == self.producer_memory
                && profile["guard_memory_bytes"] == 1_u64 << 30
                && profile["terminal_memory_bytes"] == self.control_memory()
                && profile["scratch_tmpfs_noswap_bytes"] == scratch
                && profile["scratch_trip_bytes"] == scratch - (64 << 20)
                && profile["memory_swap_max_bytes"] == 0
                && profile["replay_admitted"] == false && profile["publication_authorized"] == false
                && profile["guard"]["path"] == guard
                && footprint["bootstrap"] == profile["bootstrap_custody"]
                && footprint["block_rounded_regular_bytes"] == if adjacent || retained { 52_207_144_960_u64 } else { 62_340_427_776_u64 }
                && custody["bootstrap_slot"] == self.first - 1 && custody["copy_drained"] == true
                && custody["whole_file_sha256_verified_by_restore"] == true
                && (if adjacent || retained {
                    (retained || source["bootstrap_custody"] == profile["bootstrap_custody"])
                        && custody["input"]["generation"] == "1641252985592552"
                        && custody["input"]["bytes"] == 15_220_020_490_u64
                } else {
                    custody["input"]["generation"] == source["bootstrap"]["generation"]
                        && custody["input"]["bytes"] == source["bootstrap"]["size"]
                })
                && cli["closed"] == true && cli["worker_started"] == false
                && cli["native_mount_and_cli_preflight_passed"] == true
                && cli["scratch_tmpfs_noswap_bytes"] == scratch && cli["read_only_projections"] == input_count
                && fixture["fixture_drained"] == true && fixture["actual_historical_worker_started"] == false
                && fixture["guard"] == profile["guard"] && fixture["readonly_input_count"] == input_count,
            "epoch 264 checkpoint, fixture or split resource scope changed",
        );
        if oom_retry {
            let predecessor = binding(&profile["oom_predecessor"])?;
            let terminal = predecessor.sealed()?;
            let pid1 = binding(&terminal["pid1_exit"])?;
            let exit = pid1.sealed()?;
            ensure!(
                predecessor.path == Path::new(CHECKPOINT_264_114079612.state).join("terminal.json")
                    && receipt["oom_predecessor"] == profile["oom_predecessor"]
                    && terminal["unit"] == CHECKPOINT_264_114079612.unit
                    && terminal["state"] == "failed-needs-repair"
                    && terminal["invocation_id"] == "db160f76284043629a03d42d3bff3784"
                    && terminal["producer_drained"] == true && terminal["guard_drained"] == true
                    && terminal["publication_authorized"] == false && terminal["private_output"].is_null()
                    && pid1.path == Path::new(CHECKPOINT_264_114079612.state).join("exit/pid1-exit.json")
                    && exit["producer_invocation"] == terminal["invocation_id"]
                    && exit["properties"] == terminal["producer"]
                    && exit["properties"]["Result"] == "oom-kill"
                    && exit["properties"]["ExecMainCode"] == "2" && exit["properties"]["ExecMainStatus"] == "9",
                "epoch 264 OOM retry lacks the original drained kernel kill",
            );
        }
        let inputs = profile["readonly_bindings"].as_array().context("epoch 264 input list")?;
        let fixture_scope = binding(&cli["scope"])?.sealed()?;
        ensure!(
            fixture_scope["node"] == profile["node"] && fixture_scope["worker"] == profile["worker"],
            "epoch 264 fixture executable differs from the replay profile",
        );
        if [CHECKPOINT_264_RETRY.unit, CHECKPOINT_264_LARGER.unit, CHECKPOINT_264_SCRATCH384.unit].contains(&self.unit) {
            let preparation_ref = binding(&profile["recorder_repair"])?;
            let preparation = preparation_ref.sealed()?;
            let prior_ref = binding(&preparation["prior_terminal"])?;
            let prior = prior_ref.sealed()?;
            ensure!(
                preparation_ref.path == Path::new(CHECKPOINT_264.state).join("recorder-repair-preparation.json")
                    && receipt["recorder_repair"] == profile["recorder_repair"]
                    && fixture_scope["recorder_repair"] == profile["recorder_repair"]
                    && preparation["candidate_default_feature_node"] == profile["node"]
                    && preparation["publication_authorized"] == false
                    && prior_ref.path == Path::new(CHECKPOINT_264.state).join("terminal.json")
                    && prior["unit"] == CHECKPOINT_264.unit
                    && prior["state"] == "failed-needs-repair"
                    && prior["producer_drained"] == true && prior["guard_drained"] == true
                    && prior["publication_authorized"] == false,
                "epoch 264 retry lacks the prior recorder failure or its qualified replacement",
            );
        }
        if self.unit == CHECKPOINT_264_LARGER.unit {
            let sizing = &profile["sizing_retry"];
            let prior_ref = binding(&sizing["previous_terminal"])?;
            let prior = prior_ref.sealed()?;
            let stop_ref = binding(&sizing["previous_guard_stop"])?;
            trusted_parents(&stop_ref.path)?;
            let stop = stop_ref.json()?;
            let quote_ref = binding(&sizing["quote"])?;
            let quote = quote_ref.sealed()?;
            ensure!(
                prior_ref.path == Path::new(CHECKPOINT_264_RETRY.state).join("terminal.json")
                    && stop_ref.path == Path::new(CHECKPOINT_264_RETRY.state).join("guard-receipts/stop-intent.json")
                    && prior["unit"] == CHECKPOINT_264_RETRY.unit
                    && prior["state"] == "failed-needs-repair"
                    && prior["producer_drained"] == true && prior["guard_drained"] == true
                    && prior["publication_authorized"] == false
                    && stop["reason"] == "scratch-physical-budget"
                    && stop["sample"]["producer_invocation_id"] == prior["invocation_id"]
                    && quote["terminal"] == sizing["previous_terminal"]
                    && quote["guard_stop"] == sizing["previous_guard_stop"]
                    && quote["fits_after_compiler_drains"] == true
                    && quote["candidate"]["noswap_scratch_bytes"] == scratch
                    && quote["candidate"]["combined_ram_bytes"] == self.producer_memory + (3 << 30)
                    && quote["candidate"]["home_bytes"] == self.scratch_cap + self.receipt_disk
                    && quote["admission_issued"] == false,
                "epoch 264 larger scratch trial lacks the measured guard stop and sizing quote",
            );
        }
        if self.unit == CHECKPOINT_264_SCRATCH384.unit {
            let sizing = &profile["sizing_retry"];
            let prior_ref = binding(&sizing["previous_terminal"])?;
            let prior = prior_ref.sealed()?;
            let stop_ref = binding(&sizing["previous_guard_stop"])?;
            trusted_parents(&stop_ref.path)?;
            let stop = stop_ref.json()?;
            let quote_ref = binding(&sizing["quote"])?;
            let quote = quote_ref.sealed()?;
            let observed = &stop["sample"]["epoch227_split_storage"];
            let proposed = &quote["proposed_production"];
            ensure!(
                prior_ref.path == Path::new(CHECKPOINT_264_LARGER.state).join("terminal.json")
                    && stop_ref.path == Path::new(CHECKPOINT_264_LARGER.state).join("guard-receipts/stop-intent.json")
                    && prior["unit"] == CHECKPOINT_264_LARGER.unit
                    && prior["state"] == "failed-needs-repair"
                    && prior["producer_drained"] == true && prior["guard_drained"] == true
                    && prior["publication_authorized"] == false
                    && stop["reason"] == "scratch-physical-budget"
                    && stop["sample"]["producer_invocation_id"] == prior["invocation_id"]
                    && observed["binding"]["maximum_scratch_used_bytes"] == (256_u64 << 30) - (64 << 20)
                    && observed["observation"]["scratch_used_bytes"] == 256_u64 << 30
                    && quote["schema"] == "foundation-epoch264-114058310-inert-fixture-fit-v1"
                    && quote["guard"] == profile["guard"]
                    && quote["production_authorized"] == false
                    && proposed["memory_bytes"] == self.producer_memory + (3 << 30)
                    && proposed["home_bytes"] == self.scratch_cap + self.receipt_disk
                    && proposed["cpus"] == hourly.all_cpus,
                "epoch 264 384 GiB trial lacks its measured predecessor stop or matching fixture quote",
            );
        }
        let qualified = fixture_scope["bindings"].as_array().context("epoch 264 qualified input list")?;
        let fixture_root = Path::new(text(&fixture_scope, "fixture")?);
        ensure!(inputs.len() == input_count && qualified.len() == input_count, "epoch 264 read-only input count changed");
        if adjacent {
            let prior_ref = binding(&source["prior_terminal"])?;
            let predecessor = prior_ref.sealed()?;
            let verified = binding(&source["prior_full_poh"])?.sealed()?;
            ensure!(
                prior_ref.path == Path::new(CHECKPOINT_264_SCRATCH384.state).join("terminal.json")
                    && predecessor["unit"] == CHECKPOINT_264_SCRATCH384.unit
                    && predecessor["state"] == "checkpoint-verified" && predecessor["failure"].is_null()
                    && predecessor["guard_drained"] == true && predecessor["producer_drained"] == true
                    && predecessor["private_output"]["terminal_checkpoint"] == source["bootstrap_checkpoint"]
                    && verified["terminal"] == source["prior_terminal"]
                    && verified["producer_invocation"] == predecessor["invocation_id"]
                    && verified["archive"] == predecessor["private_output"]["archive"]
                    && verified["verified"] == true && verified["full_poh_verified"] == true
                    && verified["positions"] == 10_311 && verified["blocks"] == 9_305,
                "epoch 264 adjacent scope lacks verified predecessor",
            );
        } else if retained {
            let (prior, proof_schema, verifier, prior_counts, expected_counts) = if extended {
                (&CHECKPOINT_264_RETAINED,
                 "foundation-epoch264-114072666-retained-private-poh-completion-v1",
                 "qa-foundation-264-114072666-retained-private-verification-v1.service",
                 (14_356_u64, 13_400_u64), (21_302_u64, 20_000_u64))
            } else {
                (&CHECKPOINT_264_ADJACENT,
                 "foundation-epoch264-114065309-adjacent-private-poh-completion-v1",
                 "qa-foundation-264-114065309-adjacent-private-verification-v1.service",
                 (6_999_u64, 6_400_u64), (14_356_u64, 13_400_u64))
            };
            let prior_root = Path::new(prior.state);
            let prior_ref = binding(&source["predecessor_terminal"])?;
            let drain_ref = binding(&source["predecessor_poh_drain"])?;
            let predecessor = prior_ref.sealed()?;
            let drain = drain_ref.sealed()?;
            let launch_ref = binding(&drain["launch"])?;
            let completion_ref = binding(&drain["completion"])?;
            let launch = launch_ref.sealed()?;
            let completion = completion_ref.sealed()?;
            let verification = prior_root.join("verification-run-v1");
            let checkpoint = &predecessor["private_output"]["terminal_checkpoint"];
            let checkpoints = binding(&profile["checkpoint_names"])?;
            let candidate_names = binding(&source["checkpoint_names"])?;
            ensure!(
                source["schema"] == format!("foundation-epoch264-{}-retained-source-preparation-v1", self.last)
                    && source["epoch"] == self.epoch
                    && source["publication_authorized"] == false
                    && source["prior_profile"] == json!(prior.profile())
                    && prior_ref.path == prior_root.join("terminal.json")
                    && drain_ref.path == verification.join("verified-drain.json")
                    && launch_ref.path == verification.join("launch.json")
                    && completion_ref.path == verification.join("completion.json")
                    && profile["predecessor_terminal"] == source["predecessor_terminal"]
                    && profile["predecessor_poh_drain"] == source["predecessor_poh_drain"]
                    && predecessor["unit"] == prior.unit
                    && predecessor["state"] == "checkpoint-verified"
                    && predecessor["failure"].is_null()
                    && predecessor["guard_drained"] == true && predecessor["producer_drained"] == true
                    && predecessor["publication_authorized"] == false
                    && checkpoint == &source["predecessor_frozen_bank"]
                    && checkpoint["slot"] == prior.last
                    && !text(&drain, "pid1_success_cursor")?.is_empty()
                    && drain["publication_authorized"] == false
                    && completion["schema"] == proof_schema
                    && launch["owner"]["Id"] == verifier
                    && completion["verifier_invocation"] == launch["owner"]["InvocationID"]
                    && completion["terminal"] == source["predecessor_terminal"]
                    && completion["producer_invocation"] == predecessor["invocation_id"]
                    && completion["archive"] == predecessor["private_output"]["archive"]
                    && completion["verified"] == true && completion["full_poh_verified"] == true
                    && completion["publication_authorized"] == false
                    && completion["positions"] == prior_counts.0 && completion["blocks"] == prior_counts.1
                    && checkpoints.sha256 == candidate_names.sha256
                    && fixture_scope["checkpoint"]["sha256"] == checkpoints.sha256
                    && fixture_scope["custody"] == profile["bootstrap_custody"]
                    && source["terminal_accounts_hash"] == profile["expected_terminal_accounts_hash"]
                    && profile["expected_positions"] == expected_counts.0 && profile["expected_poh_blocks"] == expected_counts.1,
                "epoch 264 retained scope lacks the exact intermediate Bank, full PoH or checkpoint names",
            );
            candidate_names.artifact()?;
        }
        if adjacent || retained {
            let cache = binding(&profile["retained_compact_indexes"])?.sealed()?;
            let rows = cache["items"].as_array().context("epoch 264 compact index projection")?;
            ensure!(
                cache["write_open_refused"] == true && cache["replay_admitted"] == false
                    && fixture_scope["retained_compact_indexes"] == profile["retained_compact_indexes"]
                    && rows.len() == 3,
                "epoch 264 split scope lacks retained compact index qualification",
            );
            for (retained, input) in rows.iter().zip(&inputs[4..]) {
                let relative = Path::new(text(retained, "relative")?);
                ensure!(
                    input["destination"] == json!(Path::new(self.root).join("ledger/compact-indexes").join(relative))
                        && input["size"] == retained["bytes"]
                        && ["path", "device", "inode", "sha256", "mtime_ns", "ctime_ns"]
                            .into_iter().all(|key| input[key] == retained[key]),
                    "epoch 264 retained compact index changed",
                );
            }
        }
        for (input, original) in inputs.iter().zip(qualified) {
            let path = Path::new(text(input, "path")?);
            let metadata = fs::symlink_metadata(path)?;
            let nanos = |seconds: i64, subsec: i64| seconds.checked_mul(1_000_000_000)?.checked_add(subsec);
            let relative = Path::new(text(original, "destination")?).strip_prefix(fixture_root)?;
            ensure!(
                path.canonicalize()? == path && metadata.is_file() && metadata.nlink() == 1
                    && metadata.dev() == num(input, "device")? && metadata.ino() == num(input, "inode")?
                    && metadata.len() == num(input, "size")? && u64::from(metadata.uid()) == num(input, "uid")?
                    && nanos(metadata.mtime(), metadata.mtime_nsec()) == input["mtime_ns"].as_i64()
                    && nanos(metadata.ctime(), metadata.ctime_nsec()) == input["ctime_ns"].as_i64()
                    && ["path", "device", "inode", "size", "sha256", "mtime_ns", "ctime_ns"]
                        .into_iter().all(|key| input[key] == original[key])
                    && Path::new(text(input, "destination")?) == Path::new(self.root).join(relative),
                "epoch 264 read-only input changed: {}", path.display(),
            );
        }
        ensure!(
            inputs[0]["path"] == custody["input"]["path"]
                && inputs[0]["sha256"] == custody["input"]["sha256"]
                && inputs[0]["sha256"] == footprint["independently_rehashed_snapshot"]["sha256"]
                && profile["environment"]["JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST"] == profile["slot_ranges_manifest"]["path"]
                && profile["environment"]["JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256"] == profile["slot_ranges_manifest"]["sha256"],
            "epoch 264 bootstrap or index manifest changed",
        );
        for key in ["node", "worker", "guard", "runner", "issuer", "checkpoint_names", "slot_ranges_manifest"] {
            binding(&profile[key])?.artifact()?;
        }
        Ok(())
    }

    fn retained_296_split_preflight(&self, receipt: &Value, profile: &Value) -> Result<()> {
        let successor = self.unit == RETAINED_128258593_296.unit;
        let next_direct = self.unit == DIRECT_128287189_296.unit;
        let hourly_direct = self.unit == DIRECT_128301969_296.unit;
        let retry = self.unit == DIRECT_128311552_296_RETRY.unit;
        let final_tail = retry || self.unit == DIRECT_128311552_296.unit;
        let direct = final_tail || hourly_direct || next_direct || self.unit == DIRECT_128273877_296.unit;
        let (scratch, guard) = if retry {
            (144_u64 << 30, DIRECT_128311552_296_RETRY_GUARD)
        } else if final_tail {
            (144_u64 << 30, DIRECT_128311552_296_GUARD)
        } else if hourly_direct {
            (144_u64 << 30, DIRECT_128301969_296_GUARD)
        } else if next_direct {
            (144_u64 << 30, DIRECT_128287189_296_GUARD)
        } else if direct {
            (144_u64 << 30, DIRECT_128273877_296_GUARD)
        } else if successor {
            (192_u64 << 30, RETAINED_128258593_296_GUARD)
        } else {
            (128_u64 << 30, RETAINED_128245311_296_GUARD)
        };
        let source = binding(&profile["source"])?.sealed()?;
        if successor {
            let comparison = binding(&source["strict_overlap"])?.sealed()?;
            let outcome = binding(&comparison["result"])?.sealed()?;
            ensure!(
                comparison["schema"] == "foundation-epoch296-128245311-strict-overlap-completion-v1"
                    && comparison["publication_authorized"] == false
                    && comparison["positions"] == 7_393 && comparison["blocks"] == 7_200
                    && outcome["successor"] == profile["predecessor_terminal"]
                    && outcome["successor_verification"] == profile["predecessor_full_poh"],
                "epoch 296 successor lacks its verified predecessor overlap",
            );
        }
        if final_tail || hourly_direct || next_direct {
            let footprint = binding(&profile["bootstrap_footprint"])?.sealed()?;
            let child = binding(&source["bootstrap_child"])?.sealed()?;
            let prior = binding(&profile["predecessor_terminal"])?.sealed()?;
            let checkpoint = &prior["private_output"]["terminal_checkpoint"];
            ensure!(
                prior["schema"] == if final_tail {
                    "foundation-epoch296-128301969-direct-split-terminal-v1"
                } else if hourly_direct {
                    "foundation-epoch296-128287189-direct-split-terminal-v1"
                } else {
                    "foundation-epoch296-128273877-direct-split-terminal-v1"
                }
                    && checkpoint == &source["predecessor_checkpoint"]
                    && checkpoint["slot"] == self.first - 1 && checkpoint["slot_complete"] == true
                    && child["result"]["parentSlot"] == checkpoint["slot"]
                    && child["result"]["previousBlockhash"] == checkpoint["last_blockhash"]
                    && footprint["bootstrap"] == profile["bootstrap_custody"]
                    && footprint["independently_rehashed_snapshot"]["sha256"] == source["bootstrap"]["sha256"]
                    && footprint["snapshot_extracted"] == false
                    && footprint["block_rounded_regular_bytes"].as_u64()
                        .is_some_and(|bytes| bytes > 0 && bytes < scratch - (64 << 20)),
                "epoch 296 adjacent replay lacks the verified Bank, finalized child or measured footprint",
            );
        } else if direct {
            let comparison = binding(&source["strict_overlap"])?.sealed()?;
            let outcome = binding(&comparison["result"])?.sealed()?;
            let footprint = binding(&profile["bootstrap_footprint"])?.sealed()?;
            ensure!(
                comparison["schema"] == "foundation-epoch296-128258593-strict-overlap-completion-v1"
                    && comparison["publication_authorized"] == false
                    && comparison["positions"] == 15_554 && comparison["blocks"] == 15_200
                    && outcome["successor"] == profile["predecessor_terminal"]
                    && outcome["successor_verification"] == profile["predecessor_full_poh"]
                    && footprint["bootstrap"] == profile["bootstrap_custody"]
                    && footprint["independently_rehashed_snapshot"]["sha256"] == source["bootstrap"]["sha256"]
                    && footprint["snapshot_extracted"] == false
                    && footprint["block_rounded_regular_bytes"].as_u64()
                        .is_some_and(|bytes| bytes > 0 && bytes < scratch - (64 << 20)),
                "direct epoch 296 replay lacks the predecessor overlap or measured bootstrap footprint",
            );
        }
        let fixture = binding(&profile["startup_fixture"])?.sealed()?;
        let cli = binding(&profile["native_cli_qualification"])?.sealed()?;
        let previous = binding(&profile["predecessor_terminal"])?.sealed()?;
        let verified = binding(&profile["predecessor_full_poh"])?.sealed()?;
        let input = binding(&profile["bootstrap_custody"])?.sealed()?;
        if final_tail {
            let final_source_ref = binding(&source["final_tail_source"])?;
            let final_source = final_source_ref.sealed()?;
            let ranges = binding(&profile["slot_ranges_manifest"])?;
            let checkpoints = binding(&profile["checkpoint_names"])?;
            ensure!(
                final_source_ref.sha256 == "f5d01469d63d9c5645e236ec780cbfe723521d537b41567db32e007f81654c22"
                    && ranges.sha256 == "34142d3172c068a5247940c0eacbb9f7ee9aa85c372bc0de6737837cc0b72048"
                    && checkpoints.sha256 == "68f5090b7aecfea381c388c307dbd70933297d530679f3caeb0f2acbd5ec2671"
                    && final_source["target_epoch_output"] == json!([128_301_970, 128_303_999])
                    && final_source["qualified_replay_span"] == json!([128_301_970, 128_311_552])
                    && final_source["target_finalized_blocks"] == 1_956
                    && final_source["verification_tail"]["finalized_blocks"] == 7_344
                    && profile["canonical_selection"] == final_source["target_epoch_output"]
                    && profile["environment"]["JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST"] == json!(ranges.path)
                    && profile["environment"]["JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256"] == ranges.sha256,
                "epoch 296 final tail lacks the verified canonical cut and successor index",
            );
            ranges.artifact()?;
            checkpoints.artifact()?;
        }
        ensure!(
            receipt["schema"] == self.preflight_schema
                && receipt["epoch"] == self.epoch && receipt["unit"] == self.unit
                && receipt["first_slot"] == self.first && receipt["last_slot"] == self.last
                && receipt["profile"] == json!(self.profile())
                && receipt["source"] == profile["source"]
                && receipt["startup_fixture"] == profile["startup_fixture"]
                && receipt["native_cli_qualification"] == profile["native_cli_qualification"]
                && receipt["worker_execution"] == false && receipt["publication_authorized"] == false
                && profile["schema"] == format!("foundation-epoch296-{}-{}-split-profile-v1", self.last, if direct { "direct" } else { "retained" })
                && profile["epoch"] == self.epoch && profile["unit"] == self.unit
                && profile["run_root"] == self.root
                && profile["first_slot"] == self.first && profile["last_slot"] == self.last
                && profile["expected_positions"] == self.last - self.first + 1
                && profile["expected_poh_blocks"] == source[if direct { "direct_window" } else { "retained_window" }]["finalized_blocks"]
                && profile["expected_overlap_positions"] == if direct { json!(0) } else { source["retained_window"]["overlap_positions"].clone() }
                && profile["expected_terminal_blockhash"] == source["terminal"]["blockhash"]
                && profile["home_tree_cap_bytes"] == self.scratch_cap
                && profile["external_home_reserve_bytes"] == self.receipt_disk
                && profile["producer_cpu_set"] == self.cpus
                && profile["producer_memory_bytes"] == self.producer_memory
                && profile["guard_memory_bytes"] == 1_u64 << 30
                && profile["terminal_memory_bytes"] == self.control_memory()
                && profile["scratch_tmpfs_noswap_bytes"] == scratch
                && profile["scratch_trip_bytes"] == scratch - (64 << 20)
                && profile["memory_swap_max_bytes"] == 0
                && profile["guard"]["path"] == guard
                && profile["native_cli_qualified"] == true
                && profile["replay_admitted"] == false && profile["publication_authorized"] == false
                && source["bootstrap_custody"] == profile["bootstrap_custody"]
                && source["bootstrap"] == input["input"]
                && if final_tail {
                    source["new_bootstrap_bytes"] == 21_618_545_922_u64
                        && input["input"]["bytes"] == 21_618_545_922_u64
                        && input["input"]["generation"] == "1649156952202007"
                        && profile["expected_poh_blocks"] == 9_300
                } else if hourly_direct {
                    source["new_bootstrap_bytes"] == 21_566_500_335_u64
                        && input["input"]["bytes"] == 21_566_500_335_u64
                        && input["input"]["generation"] == "1649156945100212"
                        && profile["expected_poh_blocks"] == 14_400
                } else if next_direct {
                    source["new_bootstrap_bytes"] == 21_506_700_255_u64
                        && input["input"]["bytes"] == 21_506_700_255_u64
                        && input["input"]["generation"] == "1649156940861569"
                        && profile["expected_poh_blocks"] == 13_000
                } else if direct {
                    source["new_bootstrap_bytes"] == 21_443_773_004_u64
                        && input["input"]["bytes"] == 21_443_773_004_u64
                        && input["input"]["generation"] == "1649156947609567"
                        && profile["expected_poh_blocks"] == 14_900
                } else {
                    source["new_bootstrap_bytes"] == 0
                }
                && input["bootstrap_slot"] == self.first - 1
                && input["copy_drained"] == true && input["whole_file_sha256_verified_by_restore"] == true
                && source["predecessor_terminal"] == profile["predecessor_terminal"]
                && source["predecessor_full_poh"] == profile["predecessor_full_poh"]
                && previous["state"] == "checkpoint-verified"
                && previous["last_slot"] == source["first_slot"].as_u64().context("new epoch 296 first slot")? - 1
                && previous["producer_drained"] == true && previous["guard_drained"] == true
                && verified["verified"] == true && verified["full_poh_verified"] == true
                && verified["terminal"] == profile["predecessor_terminal"]
                && if final_tail {
                    verified["positions"] == 14_780 && verified["blocks"] == 14_400
                        && verified["producer_invocation"] == previous["invocation_id"]
                        && verified["archive"] == previous["private_output"]["archive"]
                } else if hourly_direct {
                    verified["positions"] == 13_312 && verified["blocks"] == 13_000
                        && verified["producer_invocation"] == previous["invocation_id"]
                } else if next_direct {
                    verified["positions"] == 15_284 && verified["blocks"] == 14_900
                        && verified["producer_invocation"] == previous["invocation_id"]
                        && verified["archive"] == previous["private_output"]["archive"]
                } else if direct {
                    verified["positions"] == 28_836 && verified["blocks"] == 28_200
                } else {
                    verified["positions"] == profile["expected_overlap_positions"]
                }
                && verified["publication_authorized"] == false
                && fixture["fixture_drained"] == true && fixture["actual_historical_worker_started"] == false
                && fixture["guard"] == profile["guard"]
                && fixture["readonly_input_count"] == if final_tail { 6 } else { 5 }
                && cli["worker_absent_before_exec"] == true && cli["production_authorized"] == false
                && cli["node"] == profile["node"]
                && cli["first_slot"] == self.first && cli["last_slot"] == self.last
                && cli["scratch_noswap_bytes"] == profile["scratch_tmpfs_noswap_bytes"],
            "retained epoch 296 replay profile, prerequisite or split budget differs",
        );
        let inputs = profile["readonly_bindings"].as_array().context("epoch 296 split input list")?;
        let views = cli["readonly_bindings"].as_array().context("epoch 296 CLI input views")?;
        ensure!(views.len() == 5, "epoch 296 original CLI input count");
        let retry_mounts = if retry {
            let proof = binding(&profile["retry_mount_qualification"])?.sealed()?;
            let layout = binding(&proof["layout"])?.sealed()?;
            let index = binding(&layout["index_qualification"])?.sealed()?;
            let original_profile = DIRECT_128311552_296.profile();
            let failed = binding(&index["failed_terminal"])?.sealed()?;
            let failed_launch = binding(&failed["launch"])?.sealed()?;
            let final_source = binding(&source["final_tail_source"])?.sealed()?;
            let mounts = &proof["read_only_mounts"];
            let index_input = inputs.last().context("epoch 296 successor index mount")?;
            let relative = Path::new("ledger/compact-indexes/297").join(
                Path::new(text(&index["index"], "path")?).file_name().context("epoch 297 index basename")?,
            );
            ensure!(
                receipt["retry_mount_qualification"] == profile["retry_mount_qualification"]
                    && layout["schema"] == "foundation-296-final-tail-epoch297-retry-layout-v1"
                    && layout["prior_profile"] == json!(original_profile)
                    && failed_launch["profile"] == json!(original_profile)
                    && failed_launch["invocation_id"] == failed["invocation_id"]
                    && layout["run_root"] == self.root
                    && layout["readonly_bindings"] == profile["readonly_bindings"]
                    && layout["producer_admitted"] == false
                    && mounts["compact_cache_read_only"] == true
                    && mounts["existing_epoch297_directory"] == true
                    && mounts["actual_node_executed"] == false
                    && index["schema"] == "foundation-296-final-tail-epoch297-slot-index-qualification-v1"
                    && index["source"] == source["final_tail_source"]
                    && index["raw_ranges"] == final_source["verification_tail"]["index"]
                    && index["first_slot"] == 128_304_000 && index["last_slot"] == self.last
                    && index["present"] == 7_344 && index["absent"] == 209
                    && index["presence_matches_finalized"] == true
                    && failed["unit"] == DIRECT_128311552_296.unit
                    && failed["state"] == "failed-needs-repair"
                    && failed["producer_drained"] == true && failed["guard_drained"] == true
                    && failed["publication_authorized"] == false
                    && ["path", "sha256", "size"].into_iter().all(|key| index_input[key] == index["index"][key])
                    && Path::new(text(index_input, "destination")?) == Path::new(self.root).join(relative),
                "epoch 296 final-tail retry lacks the proven read-only successor index",
            );
            let index_descriptor = &index["index"];
            Bound::new(text(index_descriptor, "path")?, text(index_descriptor, "sha256")?).artifact()?;
            let measured = mounts["checked_bindings"].as_array().context("epoch 296 retry mount identities")?;
            ensure!(measured.len() == 6 && measured[..5] == views[..], "epoch 296 retry dropped an original input");
            Some(measured.clone())
        } else {
            None
        };
        let views = retry_mounts.as_ref().unwrap_or(views);
        ensure!(inputs.len() == views.len(), "epoch 296 split input count");
        for (input, view) in inputs.iter().zip(views) {
            let path = Path::new(text(input, "path")?);
            let meta = fs::symlink_metadata(path)?;
            let nanos = |sec: i64, ns: i64| sec.checked_mul(1_000_000_000)?.checked_add(ns);
            ensure!(
                path.canonicalize()? == path && meta.is_file() && meta.nlink() == 1
                    && meta.dev() == num(input, "device")? && meta.ino() == num(input, "inode")?
                    && meta.len() == num(input, "size")? && u64::from(meta.uid()) == num(input, "uid")?
                    && nanos(meta.mtime(), meta.mtime_nsec()) == input["mtime_ns"].as_i64()
                    && nanos(meta.ctime(), meta.ctime_nsec()) == input["ctime_ns"].as_i64()
                    && *view == format!("{}:{}:{}", meta.dev(), meta.ino(), meta.len())
                    && Path::new(text(input, "destination")?).starts_with(Path::new(self.root).join("ledger")),
                "retained epoch 296 input identity differs: {}", path.display(),
            );
        }
        binding(&profile["node"])?.artifact()?;
        binding(&profile["worker"])?.artifact()?;
        binding(&profile["guard"])?.artifact()?;
        Ok(())
    }

    fn direct_231_preflight(
        &self,
        profile_ref: &Bound,
        receipt: &Value,
        profile: &Value,
    ) -> Result<()> {
        let layout_ref = binding(&receipt["layout"])?;
        let layout = layout_ref.sealed()?;
        let namespace_ref = binding(&receipt["namespace"])?;
        let namespace = namespace_ref.sealed()?;
        let observed = &namespace["observed"];
        let guard = binding(&receipt["guard_validation"])?.sealed()?;
        let previous = binding(&receipt["predecessor_verification"])?.sealed()?;
        let terminal = binding(&layout["inputs"]["predecessor_terminal"])?.sealed()?;
        let source = binding(&receipt["adjacent_source"])?.sealed()?;
        let snapshot = binding(&layout["snapshot"])?;
        let local = snapshot.path.symlink_metadata()?;
        let stamp = &layout["snapshot_identity"];
        let node = binding(&profile["node"])?;
        node.artifact()?;
        binding(&profile["worker"])?.artifact()?;
        ensure!(
            receipt["schema"] == self.preflight_schema
                && receipt["profile"] == json!(profile_ref)
                && receipt["epoch"] == self.epoch
                && receipt["first_slot"] == self.first
                && receipt["last_slot"] == self.last
                && receipt["worker_execution"] == false
                && receipt["production_admission"] == false
                && receipt["publication_authorized"] == false
                && profile["unit"] == self.unit
                && profile["run_root"] == self.root
                && profile["properties"]["MemoryMax"] == self.producer_memory.to_string()
                && profile["properties"]["MemorySwapMax"] == "0"
                && profile["properties"]["AllowedCPUs"] == self.cpus
                && profile["guarded_whole_tree_cap_bytes"] == self.scratch_cap
                && profile["receipt_disk_bytes"] == self.receipt_disk
                && profile["adjacent_layout"] == json!(layout_ref)
                && profile["namespace"] == json!(namespace_ref)
                && profile["node_plan_inputs"] == layout["inputs"]
                && profile["readonly_bindings"] == layout["indices"]
                && observed["sealed_input_sha256"] == layout_ref.sha256
                && observed["node_sha256"] == node.sha256
                && observed["uid"] == 1000
                && observed["scratch_no_swap_bytes"] == profile["scratch_tmpfs_bytes"]
                && observed["predecessor_verification_readonly"] == true
                && observed["terminal_readonly"] == true
                && observed["worker_readonly"] == true
                && observed["replay_started"] == false
                && namespace["replay_admitted"] == false
                && guard["validated"] == true
                && guard["unit"] == self.unit
                && guard["self_sha256"] == profile["guard"]["sha256"]
                && guard["plan_sha256"] == profile["static_guard_plan"]["sha256"]
                && guard["resource_samples_taken"] == 0
                && guard["producer_signaled"] == false
                && receipt["predecessor_verification"] == profile["predecessor_verification"]
                && previous["full_poh_verified"] == true
                && previous["verified"] == true
                && previous["publication_authorized"] == false
                && previous["producer_invocation"] == terminal["invocation_id"]
                && previous["archive"] == terminal["private_output"]["archive"]
                && terminal["guard_drained"] == true
                && terminal["failure"].is_null()
                && source["bootstrap_checkpoint"] == terminal["private_output"]["terminal_checkpoint"]
                && source["first_slot"] == self.first
                && source["last_slot"] == self.last
                && source["positions"] == self.last - self.first + 1
                && source["blocks"] == 6_700
                && local.is_file()
                && local.uid() == 0
                && local.nlink() == 1
                && local.mode() & 0o022 == 0
                && snapshot.path.canonicalize()? == snapshot.path
                && local.dev() == num(stamp, "device")?
                && local.ino() == num(stamp, "inode")?
                && local.len() == num(stamp, "length")?
                && i128::from(local.ctime()) * 1_000_000_000 + i128::from(local.ctime_nsec())
                    == i128::from(num(stamp, "ctime_ns")?),
            "epoch 231 direct restart preflight differs from the sealed runtime or native namespace"
        );
        Ok(())
    }

    fn retained_99934488_preflight(
        &self,
        profile_ref: &Bound,
        receipt: &Value,
        profile: &Value,
    ) -> Result<()> {
        let layout_ref = binding(&receipt["layout"])?;
        let layout = layout_ref.sealed()?;
        let namespace_ref = binding(&receipt["namespace"])?;
        let namespace = namespace_ref.sealed()?;
        let qualification = binding(&receipt["guard_qualification"])?.sealed()?;
        let guard = binding(&qualification["guard_validation"])?.sealed()?;
        let guard_plan = binding(&qualification["guard_plan"])?.sealed()?;
        let prospect_ref = binding(&layout["prospect"])?;
        let prospect = prospect_ref.sealed()?;
        let source_ref = binding(&layout["small_inputs"]["source"])?;
        let source = source_ref.sealed()?;
        let bootstrap =
            binding(&layout["small_inputs"]["bootstrap_terminal"])?.sealed()?;
        let bootstrap_verification =
            binding(&layout["small_inputs"]["bootstrap_verification"])?.sealed()?;
        let seam = binding(&prospect["seam_terminal"])?.sealed()?;
        let seam_exit = binding(&source["predecessor_producer_exit"])?.sealed()?;
        let overlap = binding(&prospect["overlap"]["verified_drain"])?.sealed()?;
        let verification = binding(&overlap["completion"])?.sealed()?;
        let snapshot_stamp = &layout["snapshot"]["identity"];
        let snapshot = Path::new(text(&layout["snapshot"], "target")?);
        let local = snapshot.symlink_metadata()?;
        let node = binding(&profile["node"])?;
        let worker = binding(&profile["worker"])?;
        node.artifact()?;
        worker.artifact()?;
        binding(&profile["guard"])?.artifact()?;
        let inputs = json!({
            "genesis": layout["small_inputs"]["genesis"],
            "hourly_source": source_ref,
            "index_projection": layout["small_inputs"]["projection"],
            "predecessor_terminal": layout["small_inputs"]["bootstrap_terminal"],
            "predecessor_verification": layout["small_inputs"]["bootstrap_verification"],
            "snapshot": {"path": snapshot, "sha256": snapshot_stamp["sha256"]},
            "worker": worker,
        });
        ensure!(
            receipt["schema"] == self.preflight_schema
                && receipt["profile"] == json!(profile_ref)
                && receipt["epoch"] == self.epoch
                && receipt["first_slot"] == self.first
                && receipt["last_slot"] == self.last
                && receipt["worker_execution"] == false
                && receipt["production_admission"] == false
                && receipt["publication_authorized"] == false
                && profile["schema"] == "foundation-epoch231-adjacent-runtime-profile-v1"
                && profile["unit"] == self.unit
                && profile["run_root"] == self.root
                && profile["properties"]["MemoryMax"] == self.producer_memory.to_string()
                && profile["properties"]["MemorySwapMax"] == "0"
                && profile["properties"]["AllowedCPUs"] == self.cpus
                && profile["guarded_whole_tree_cap_bytes"] == self.scratch_cap
                && profile["receipt_disk_bytes"] == self.receipt_disk
                && profile["adjacent_layout"] == json!(layout_ref)
                && profile["namespace"] == json!(namespace_ref)
                && layout["run_root"] == self.root
                && profile["node_plan_inputs"] == inputs
                && layout["images"]["node"] == json!(node)
                && layout["images"]["worker"] == json!(worker)
                && profile["readonly_bindings"] == layout["indices"]
                && profile["predecessor_verification"] == inputs["predecessor_verification"]
                && profile["runtime_guard"] == receipt["guard_qualification"]
                && profile["guard"] == qualification["guard"]
                && profile["static_guard_plan"] == qualification["guard_plan"]
                && qualification["namespace"] == json!(namespace_ref)
                && qualification["layout"] == json!(layout_ref)
                && qualification["replay_admitted"] == false
                && qualification["publication_authorized"] == false
                && qualification["profile_bound_to_invocation"] == false
                && guard_plan["unit"] == self.unit
                && guard_plan["worker_root"] == self.root
                && guard_plan["maximum_root_physical_bytes"] == self.scratch_cap
                && guard["validated"] == true
                && guard["unit"] == self.unit
                && guard["self_sha256"] == profile["guard"]["sha256"]
                && guard["plan_sha256"] == profile["static_guard_plan"]["sha256"]
                && guard["resource_samples_taken"] == 0
                && guard["producer_signaled"] == false
                && namespace["schema"] == "foundation-epoch231-99934488-retained-namespace-completion-v1"
                && namespace["layout"] == json!(layout_ref)
                && namespace["replay_admitted"] == false
                && namespace["fixture"]["uid"] == 1000
                && namespace["fixture"]["indices"] == 3
                && namespace["fixture"]["images"] == layout["images"]
                && namespace["fixture"]["layout_sha256"] == layout_ref.sha256
                && namespace["fixture"]["scratch_no_swap_bytes"] == profile["scratch_tmpfs_bytes"]
                && profile["scratch_tmpfs_bytes"] == (96_u64 << 30)
                && namespace["fixture"]["replay_started"] == false,
            "epoch 231 retained namespace, guard or admission profile differs"
        );
        ensure!(
            source_ref.sha256 == "1b5f4087c090532c94b4d789566cebc93e15ad5bcf55c3b3b50ad8456328a9d3"
                && source["first_slot"] == self.first
                && source["last_slot"] == self.last
                && source["positions"] == self.last - self.first + 1
                && source["total_recorded_blocks"] == 13_900
                && source["retained_bootstrap_custody"] == prospect["snapshot_custody"]
                && source["predecessor_terminal"] == prospect["seam_terminal"]
                && source["predecessor_verified_drain"] == prospect["overlap"]["verified_drain"]
                && source["checkpoint"] == seam["private_output"]["terminal_checkpoint"]
                && source["checkpoint"]["slot"] == 99_926_737_u64
                && seam_exit["schema"] == "foundation-epoch231-hourly-pid1-exit-v1"
                && seam_exit["launch"] == seam["launch"]
                && seam_exit["producer_invocation"] == seam["invocation_id"]
                && seam_exit["properties"] == seam["producer"]
                && seam["producer"]["ActiveState"] == "inactive"
                && seam["producer"]["MainPID"] == "0"
                && seam["producer"]["ControlGroup"] == ""
                && seam["producer"]["Result"] == "success"
                && seam["producer"]["ExecMainStatus"] == "0"
                && seam["guard_drained"] == true
                && seam["failure"].is_null()
                && verification["terminal"] == prospect["seam_terminal"]
                && verification["archive"] == seam["private_output"]["archive"]
                && verification["archive"] == prospect["overlap"]["archive"]
                && verification["manifest"] == prospect["overlap"]["manifest"]
                && verification["producer_invocation"] == seam["invocation_id"]
                && verification["positions"] == 7_363
                && verification["blocks"] == 6_700
                && verification["full_poh_verified"] == true
                && verification["verified"] == true
                && verification["publication_authorized"] == false
                && bootstrap["private_output"]["terminal_checkpoint"]["slot"] == self.first - 1
                && bootstrap["guard_drained"] == true
                && bootstrap_verification["producer_invocation"] == bootstrap["invocation_id"]
                && bootstrap_verification["archive"] == bootstrap["private_output"]["archive"]
                && bootstrap_verification["full_poh_verified"] == true
                && bootstrap_verification["verified"] == true
                && !prospect["snapshot"].is_null()
                && layout["snapshot"]["target"] == prospect["snapshot"]["path"]
                && snapshot_stamp == &prospect["snapshot"]
                && local.is_file()
                && local.uid() == 0
                && local.nlink() == 1
                && local.mode() & 0o022 == 0
                && snapshot.canonicalize()? == snapshot
                && local.dev() == num(snapshot_stamp, "device")?
                && local.ino() == num(snapshot_stamp, "inode")?
                && local.len() == num(snapshot_stamp, "bytes")?
                && i128::from(local.ctime()) * 1_000_000_000 + i128::from(local.ctime_nsec())
                    == i128::from(num(snapshot_stamp, "ctime_ns")?),
            "epoch 231 retained bootstrap or verified Bank seam differs"
        );
        Ok(())
    }

    pub(super) fn preflight(&self) -> Result<Bound> {
        if self.unit == disk230::UNIT {
            return disk230::preflight();
        }
        if self.unit == disk229_standalone::UNIT {
            return disk229_standalone::preflight();
        }
        if self.unit == causal229_98986209::UNIT {
            return causal229_98986209::preflight();
        }
        if self.unit == later229_98986209::UNIT {
            return later229_98986209::preflight();
        }
        if self.unit == third229_98986209::UNIT {
            return third229_98986209::preflight();
        }
        if self.unit == fourth229_98986209::UNIT {
            return fourth229_98986209::preflight();
        }
        if self.unit == retained229_98994104::UNIT {
            return retained229_98994104::preflight();
        }
        if self.unit == fifth229_98994104::UNIT {
            return fifth229_98994104::preflight();
        }
        if self.unit == sixth229_98994104::UNIT {
            return sixth229_98994104::preflight();
        }
        if self.unit == retained229_99001853::UNIT {
            return retained229_99001853::preflight();
        }
        if self.unit == retained229_99001853_v5::UNIT {
            return retained229_99001853_v5::preflight();
        }
        if self.unit == disk229_trace::UNIT {
            return disk229_trace::preflight();
        }
        if self.unit == disk230_corrected::UNIT {
            return disk230_corrected::preflight();
        }
        if self.unit == standalone264_114128536::UNIT {
            return standalone264_114128536::preflight();
        }
        if self.unit == retained264_114149276_retry::UNIT {
            return retained264_114149276_retry::preflight();
        }
        if self.unit == retained264_114149276_startup3::UNIT {
            return retained264_114149276_startup3::preflight();
        }
        if self.unit == retained264_114156709::UNIT {
            return retained264_114156709::preflight();
        }
        if self.unit == retained264_114149276::UNIT {
            return retained264_114149276::preflight();
        }
        if self.unit == retained264_114141852::UNIT {
            return retained264_114141852::preflight();
        }
        if self.unit == standalone264_114135306::UNIT {
            return standalone264_114135306::preflight();
        }
        if self.unit == standalone264_114121424::UNIT {
            return standalone264_114121424::preflight();
        }
        if self.unit == recovered212_91642648::UNIT {
            return recovered212_91642648::preflight();
        }
        if self.unit == retained212_91649763::UNIT {
            return retained212_91649763::preflight();
        }
        if self.unit == retained212_91656907::UNIT {
            return retained212_91656907::preflight();
        }
        if self.unit == retained212_91664048::UNIT {
            return retained212_91664048::preflight();
        }
        if self.unit == retained212_91671049::UNIT {
            return retained212_91671049::preflight();
        }
        if self.unit == retained212_91685157::UNIT {
            return retained212_91685157::preflight();
        }
        if self.unit == retained212_91692166::UNIT {
            return retained212_91692166::preflight();
        }
        if self.unit == retained212_91692166_v2::UNIT {
            return retained212_91692166_v2::preflight();
        }
        if self.unit == retained212_91677935::UNIT {
            return retained212_91677935::preflight();
        }
        if self.unit == retained230_99689371::UNIT {
            return retained230_99689371::preflight();
        }
        if self.unit == retained230_99689371_retry::UNIT {
            return retained230_99689371_retry::preflight();
        }
        if self.unit == retained230_99698428::UNIT {
            return retained230_99698428::preflight();
        }
        if self.unit == retained230_99681184::UNIT {
            return retained230_99681184::preflight();
        }
        if self.unit == stock230_99673304::UNIT {
            return stock230_99673304::preflight();
        }
        if self.unit == stock230_99665644::UNIT {
            return stock230_99665644::preflight();
        }
        if self.unit == stock230_99657573::UNIT {
            return stock230_99657573::preflight();
        }
        if self.unit == stock230_99649822::UNIT {
            return stock230_99649822::preflight();
        }
        if matches!(self.unit, disk264_standalone::UNIT | disk264_standalone::RETRY_UNIT) {
            return disk264_standalone::preflight(self);
        }
        if self.unit == disk266::UNIT {
            return disk266::preflight();
        }
        if self.unit == disk266::recorder::UNIT {
            return disk266::recorder::preflight();
        }
        if self.unit == recorder266_115127248::UNIT {
            return recorder266_115127248::preflight();
        }
        if self.unit == recorder266_115133733::UNIT {
            return recorder266_115133733::preflight();
        }
        if self.unit == retained266_115155416::UNIT {
            return retained266_115155416::preflight();
        }
        if self.unit == retained266_115161723::UNIT {
            return retained266_115161723::preflight();
        }
        if self.unit == retained266_115167580::UNIT {
            return retained266_115167580::preflight();
        }
        if self.unit == retained266_115174703::UNIT {
            return retained266_115174703::preflight();
        }
        if self.unit == retained266_115150480::UNIT {
            return retained266_115150480::preflight();
        }
        if self.unit == retained266_115143762::UNIT {
            return retained266_115143762::preflight();
        }
        if self.unit == recorder266_115139016::UNIT {
            return recorder266_115139016::preflight();
        }
        if self.unit == disk230::stock::UNIT {
            return disk230::stock::preflight();
        }
        if self.unit == disk264::UNIT {
            return disk264::preflight();
        }
        if self.unit == disk264::successor::UNIT {
            return disk264::successor::preflight();
        }
        let state = Path::new(self.state);
        let name = if self.unit == RETAINED_99958116_231.unit {
            "production-preflight.json"
        } else if [RETAINED_99618434_230.unit, RETAINED_99625903_230.unit].contains(&self.unit) {
            "exact-namespace-preflight.json"
        } else if self.unit == ADJACENT_128199943_296.unit {
            "preflight-104G-native.json"
        } else if self.unit == ADJACENT_128229757_296.unit || self.unit == ADJACENT_128237150_296.unit {
            "preflight-guard-bound.json"
        } else {
            "preflight.json"
        };
        let reference = Bound::new(state.join(name), self.preflight_sha);
        let receipt = reference.sealed()?;
        let profile_ref = self.profile();
        let profile = profile_ref.sealed()?;
        if self.unit == DIRECT_99926737_231.unit {
            self.direct_231_preflight(&profile_ref, &receipt, &profile)?;
            return Ok(reference);
        }
        if self.unit == RETAINED_99941839_231.unit {
            super::retained231_99941839::preflight(&reference, &receipt, &profile_ref, &profile)?;
            return Ok(reference);
        }
        if self.unit == RETAINED_99958116_231.unit {
            super::retained231_99958116::preflight(&reference, &receipt, &profile_ref, &profile)?;
            return Ok(reference);
        }
        if self.unit == RETAINED_99958116_RETRY_231.unit {
            super::retained231_99958116_retry::preflight(&reference, &receipt, &profile_ref, &profile)?;
            return Ok(reference);
        }
        if self.unit == RETAINED_99950049_231.unit {
            super::retained231_99950049::preflight(&reference, &receipt, &profile_ref, &profile)?;
            return Ok(reference);
        }
        if self.unit == RETAINED_99934488_231.unit {
            self.retained_99934488_preflight(&profile_ref, &receipt, &profile)?;
            return Ok(reference);
        }
        if self.is_checkpoint264() {
            self.checkpoint264_preflight(&receipt, &profile)?;
            return Ok(reference);
        }
        if [RETAINED_128245311_296.unit, RETAINED_128258593_296.unit, DIRECT_128273877_296.unit, DIRECT_128287189_296.unit, DIRECT_128301969_296.unit, DIRECT_128311552_296.unit, DIRECT_128311552_296_RETRY.unit].contains(&self.unit) {
            self.retained_296_split_preflight(&receipt, &profile)?;
            return Ok(reference);
        }
        if [ADJACENT_99587581_230.unit, ADJACENT_99595323_230.unit, ADJACENT_99603083_230.unit, ADJACENT_99610874_230.unit, TRACE_99610874_230.unit, REPAIR_99610874_230.unit, SCRATCH_RETRY_99610874_230.unit, SCRATCH_RETRY_V4_99610874_230.unit, RETAINED_99618434_230.unit, RETAINED_99625903_230.unit, COLD_CURSOR_RETRY_99610874_230.unit].contains(&self.unit) {
            self.adjacent230_preflight(&receipt, &profile)?;
            return Ok(reference);
        }
        if [ADJACENT_128193392_296.unit, ADJACENT_128199943_296.unit, ADJACENT_128207919_296.unit, ADJACENT_128215124_296.unit, ADJACENT_128221989_296.unit, ADJACENT_128229757_296.unit, ADJACENT_128237150_296.unit].contains(&self.unit) {
            self.adjacent_296_preflight(&receipt, &profile)?;
            return Ok(reference);
        }
        let proven_inputs = if self.unit == HOURLY_212_OVERLAP.unit {
            self.hourly_212_preflight(&receipt, &profile)?
                && verify_epoch212_overlap_predecessor(&receipt, &profile)?
        } else if self.unit == HOURLY_212_91607497.unit {
            self.hourly_212_preflight(&receipt, &profile)?
                && verify_epoch212_91607497_predecessor(&receipt, &profile)?
        } else if self.unit == HOURLY_212_91614338.unit {
            self.hourly_212_preflight(&receipt, &profile)?
                && verify_epoch212_91614338_predecessor(&receipt, &profile)?
        } else if self.unit == HOURLY_212.unit {
            self.hourly_212_preflight(&receipt, &profile)?
        } else if self.unit == HOURLY_212_91621382.unit {
            self.hourly_212_preflight(&receipt, &profile)?
                && verify_epoch212_91621382_predecessor(&receipt, &profile)?
        } else if self.unit == HOURLY_212_91628579.unit {
            self.hourly_212_preflight(&receipt, &profile)?
                && verify_epoch212_91628579_predecessor(&receipt, &profile)?
        } else if corrected_212(self.unit) {
            self.hourly_212_preflight(&receipt, &profile)?
                && verify_epoch212_91635541_source(self, &receipt, &profile)?
        } else if self.unit == RETAINED_99571829_230.unit {
            self.retained_99571829_230_preflight(&receipt, &profile)?
        } else if self.unit == RETAINED_99579782_RETRY_230.unit {
            self.retained_99579782_230_preflight(&receipt, &profile)?
                && verify_epoch230_99579782_retry(&profile)?
        } else if self.unit == RETAINED_99579782_230.unit {
            self.retained_99579782_230_preflight(&receipt, &profile)?
        } else if self.unit == HELD_128186873_296.unit {
            self.held_128186873_296_preflight(&receipt, &profile)?
        } else if self.unit == HOURLY_224_OVERLAP.unit {
            self.hourly_224_preflight(&receipt, &profile)?
                && verify_epoch224_overlap_source(&receipt)?
        } else if self.unit == HOURLY_224_96813270.unit {
            self.hourly_224_preflight(&receipt, &profile)?
                && verify_epoch224_96813270_source(&receipt, &profile)?
        } else if self.unit == HOURLY_224_96821478.unit {
            self.hourly_224_preflight(&receipt, &profile)?
                && verify_epoch224_96821478_source(&receipt, &profile)?
        } else if self.unit == HOURLY_224_96804790_RETRY.unit {
            self.hourly_224_preflight(&receipt, &profile)?
                && verify_epoch224_96804790_source(&receipt, &profile)?
                && verify_epoch224_inode_retry(&receipt, &profile)?
        } else if self.unit == HOURLY_224_96804790.unit {
            self.hourly_224_preflight(&receipt, &profile)?
                && verify_epoch224_96804790_source(&receipt, &profile)?
        } else if self.unit == HOURLY_224.unit {
            self.hourly_224_preflight(&receipt, &profile)?
        } else if self.is_hourly_231() {
            let guard = binding(&receipt["static_guard_validation"])?.sealed()?;
            let layout = binding(&receipt["layout"])?.sealed()?;
            let namespace = binding(&receipt["namespace"])?.sealed()?;
            let assets = binding(&receipt["assets"])?.sealed()?;
            let node = binding(&profile["node"])?;
            if self.unit == RETAINED_99919374_REPAIR_231.unit {
                retained_231_projection_node(self, &profile, &node)?;
            } else {
                node.artifact()?;
            }
            binding(&profile["worker"])?.artifact()?;
            let snapshot = Path::new(text(&layout["inputs"]["snapshot"], "path")?);
            let metadata = fs::symlink_metadata(snapshot)?;
            let retained = &layout["snapshot_identity"];
            let adjacent = self.is_adjacent_231();
            let namespace_proven = if adjacent {
                let parent = binding(&assets["parent_acceptance"])?.sealed()?;
                let verification = binding(&receipt["predecessor_verification"])?;
                let completed = verification.sealed()?;
                let history_verified = if [ADJACENT_99857650_231.unit, ADJACENT_99865367_231.unit, ADJACENT_99873490_231.unit, ADJACENT_99881173_231.unit, RETAINED_99888826_231.unit, RETAINED_99888826_RETRY_231.unit, RETAINED_99896114_231.unit, RETAINED_99904088_231.unit, RETAINED_99911642_231.unit, RETAINED_99919374_231.unit, RETAINED_99919374_REPAIR_231.unit, RETAINED_99926737_231.unit]
                    .contains(&self.unit)
                {
                    let (expected_proof, expected_positions, expected_blocks) =
                        if [ADJACENT_99881173_231.unit, RETAINED_99888826_231.unit, RETAINED_99888826_RETRY_231.unit, RETAINED_99896114_231.unit, RETAINED_99904088_231.unit, RETAINED_99911642_231.unit, RETAINED_99919374_231.unit, RETAINED_99919374_REPAIR_231.unit, RETAINED_99926737_231.unit].contains(&self.unit) {
                            ("5afb2491d3240fd27594e16db5d50873044255ce5a42a6fa53c04d5ae97a0174", 8_123, 7_700)
                        } else if self.unit == ADJACENT_99873490_231.unit {
                            ("e882318a343480abf4519a6221565887d1536e4b3d37850dfc41c6dda7167781", 7_717, 7_200)
                        } else if self.unit == ADJACENT_99865367_231.unit {
                            ("c89a67cf76191ab07fd68b7a5c7930a26a697a8101c85707b01a5eee276b8748", 7_847, 7_400)
                        } else {
                            ("fa6c52396288b85352ac9ebe4851be076a6bcab7b80ef7352b8accbd8581909e", 7_830, 7_300)
                        };
                    let terminal = binding(&layout["inputs"]["predecessor_terminal"])?.sealed()?;
                    completed["schema"] == "foundation-epoch231-adjacent-private-verification-completion-v1"
                        && verification.sha256 == expected_proof
                        && layout["inputs"]["predecessor_verification"] == json!(verification)
                        && completed["epoch"] == 231
                        && completed["verified"] == true
                        && completed["positions"] == expected_positions
                        && completed["blocks"] == expected_blocks
                        && completed["terminal"] == layout["inputs"]["predecessor_terminal"]
                        && completed["producer_invocation"] == terminal["invocation_id"]
                        && completed["archive"] == terminal["private_output"]["archive"]
                        && terminal["guard_drained"] == true
                        && terminal["failure"].is_null()
                        && terminal["private_output"]["terminal_checkpoint"]["slot"] == self.first - 1
                        && namespace["predecessor_verification_readonly"] == true
                        && namespace["worker_readonly"] == true
                        && namespace["terminal_readonly"] == true
                } else {
                    completed["schema"] == "foundation-epoch231-99841973-overlap-completion-v1"
                        && completed["compared_slots"] == 31_244
                        && layout["inputs"]["predecessor_overlap"] == completed["result"]
                };
                history_verified
                    && completed["publication_authorized"] == false
                    && profile["predecessor_verification"] == receipt["predecessor_verification"]
                    && if self.unit == RETAINED_99919374_REPAIR_231.unit {
                        let failed = binding(&receipt["failed_start"])?.sealed()?;
                        let deployed = retained_231_projection_node(self, &profile, &node)?;
                        parent["schema"] == "foundation-epoch231-99919374-retained-parent-build-v1"
                            && parent["hourly_source"] == layout["inputs"]["hourly_source"]
                            && parent["node"]["sha256"] == deployed.sha256
                            && parent["worker"]["sha256"] == profile["worker"]["sha256"]
                            && parent["runtime_started"] == false
                            && parent["publication_authorized"] == false
                            && namespace["cgroup_drained"] == true
                            && failed["unit"] == RETAINED_99919374_231.unit
                            && failed["invocation_id"] == "c62a4348f95f4532a3bc01ba6adec922"
                            && failed["producer_drained"] == true
                            && failed["guard_drained"] == true
                            && failed["historical_worker_started"] == false
                            && verify_epoch231_retained_99919374(&receipt, &layout, &namespace)?
                    } else if self.unit == RETAINED_99926737_231.unit {
                        verify_epoch231_retained_99926737(&receipt, &layout, &namespace, &profile, &parent)?
                    } else if self.unit == RETAINED_99919374_231.unit {
                        parent["schema"] == "foundation-epoch231-99919374-retained-parent-accepted-v1"
                            && parent["source"] == layout["inputs"]["hourly_source"]
                            && parent["node"] == profile["node"]
                            && parent["runtime_started"] == false
                            && parent["publication_authorized"] == false
                            && verify_epoch231_retained_99919374(&receipt, &layout, &namespace)?
                    } else if self.unit == RETAINED_99911642_231.unit {
                        parent["input_preparation"] == layout["inputs"]["hourly_source"]
                            && verify_epoch231_retained_99911642(&receipt, &layout, &namespace)?
                    } else if self.unit == RETAINED_99904088_231.unit {
                        parent["input_preparation"] == layout["inputs"]["hourly_source"]
                            && verify_epoch231_retained_next_extension(&receipt, &layout, &namespace)?
                    } else if self.unit == RETAINED_99896114_231.unit {
                        parent["input_preparation"] == layout["inputs"]["hourly_source"]
                            && verify_epoch231_retained_extension(&receipt, &layout, &namespace)?
                    } else if self.unit == RETAINED_99888826_RETRY_231.unit {
                        parent["input_preparation"] == layout["inputs"]["hourly_source"]
                            && verify_epoch231_retained_retry(&receipt, &layout, &namespace)?
                    } else if self.unit == RETAINED_99888826_231.unit {
                        namespace["sealed_input_sha256"] == "c00c8d1919379ea5b0aceef2bde50fb35ad82c963283f6683723c2912e6b5b38"
                            && parent["input_preparation"] == layout["inputs"]["hourly_source"]
                            && verify_epoch231_retained_intermediate(&receipt, &layout)?
                    } else if self.unit == ADJACENT_99881173_231.unit {
                        namespace["sealed_input_sha256"] == "6a9e15890bb9a2d9d65e06de647378f0ee4356f3bff385c16370cfac606f9ac1"
                            && parent["input_preparation"] == layout["inputs"]["hourly_source"]
                    } else if self.unit == ADJACENT_99873490_231.unit {
                        namespace["sealed_input_sha256"] == "9c3c5f250d011850da0af1a62b6276e6f56d3c998d272d62880ac99475248e20"
                            && parent["input_preparation"] == layout["inputs"]["hourly_source"]
                    } else if self.unit == ADJACENT_99865367_231.unit {
                        namespace["sealed_input_sha256"] == "cb10f9810d5b5b4f9ffb07c57edefdf95050397a41a9330a7aa8f26208655833"
                            && parent["input_preparation"] == layout["inputs"]["hourly_source"]
                    } else {
                        namespace["sealed_input_sha256"] == parent["input_preparation"]["sha256"]
                    }
                    && namespace["node_sha256"] == profile["node"]["sha256"]
                    && namespace["uid"] == 1000
                    && namespace["scratch_no_swap_bytes"] == profile["scratch_tmpfs_bytes"]
            } else {
                namespace["layout_sha256"] == receipt["layout"]["sha256"]
                    && namespace["effective_uid"] == 1000
                    && namespace["scratch_mount_bytes"] == profile["scratch_tmpfs_bytes"]
                    && namespace["swap_max_bytes"] == 0
                    && namespace["scratch_write_read_unlink_passed"] == true
            };
            let footprint = if adjacent { "length" } else { "bytes" };
            let worker_bound = if [RETAINED_99919374_231.unit, RETAINED_99919374_REPAIR_231.unit, RETAINED_99926737_231.unit].contains(&self.unit) {
                assets["worker"] == receipt["worker_acceptance"]
                    && layout["inputs"]["worker"] == profile["worker"]
            } else {
                assets["worker"] == profile["worker"]
            };
            receipt["profile"] == json!(profile_ref)
                && receipt["first_slot"] == self.first
                && receipt["worker_execution"] == false
                && receipt["production_admission"] == false
                && assets["node"] == profile["node"]
                && worker_bound
                && assets["namespace"] == receipt["namespace"]
                && assets["layout"] == receipt["layout"]
                && guard["validated"] == true
                && guard["unit"] == self.unit
                && guard["plan_sha256"] == profile["static_guard_plan"]["sha256"]
                && guard["self_sha256"] == profile["guard"]["sha256"]
                && namespace_proven
                && namespace["replay_started"] == false
                && layout["inputs"] == profile["node_plan_inputs"]
                && layout["indices"] == profile["readonly_bindings"]
                && layout["run_root"] == self.root
                && metadata.is_file()
                && metadata.nlink() == 1
                && metadata.mode() & 0o022 == 0
                && metadata.uid() == if adjacent { 0 } else { 1000 }
                && snapshot.canonicalize()? == snapshot
                && metadata.dev() == num(retained, "device")?
                && metadata.ino() == num(retained, "inode")?
                && metadata.len() == num(retained, footprint)?
                && metadata.mtime() as i128 * 1_000_000_000 + metadata.mtime_nsec() as i128
                    == num(retained, "mtime_ns")? as i128
                && metadata.ctime() as i128 * 1_000_000_000 + metadata.ctime_nsec() as i128
                    == num(retained, "ctime_ns")? as i128
        } else if self.is_window_266() {
            self.window_266_custody()?;
            let guard = binding(&receipt["static_guard_validation"])?.sealed()?;
            let mount = binding(&receipt["mount_preflight"])?.sealed()?;
            let build = binding(&receipt["node_build"])?.sealed()?;
            let seal = binding(&receipt["node_seal"])?.sealed()?;
            if self.unit == FOLLOWING_WINDOW_266_RETRY.unit {
                let node_created_paths = json!(["output", "receipts", "ledger/genesis.tar.bz2"]);
                let failure = binding(&receipt["prior_failed_start"])?.sealed()?;
                ensure!(
                    receipt["producer_created_paths_absent"] == node_created_paths
                        && mount["producer_created_paths_absent"] == node_created_paths
                        && failure["schema"] == "foundation-epoch266-private-window-failed-start-v1"
                        && failure["failed_unit"] == FOLLOWING_WINDOW_266.unit
                        && failure["failure_before_first_bank"] == true
                        && failure["guard_drained"] == true
                        && failure["pid1"]["ExecMainStatus"] == "1",
                    "epoch 266 retry requires the failed start and a fresh producer layout"
                );
            }
            if self.is_following_window_266() {
                let projection = &profile["bootstrap_custody_projection"];
                let host = binding(&projection["host_custody"])?;
                let staged = binding(&projection["source_custody"])?;
                ensure!(
                    profile["bootstrap_custody"] == json!(host)
                        && mount["custody_mount"]["host_custody"] == json!(host)
                        && mount["custody_mount"]["source_custody"] == json!(staged)
                        && mount["custody_mount"]["readonly"] == true
                        && mount["custody_mount"]["exact_bytes"] == true
                        && mount["custody_mount"]["source"] == projection["source"]
                        && mount["custody_mount"]["target"] == projection["target"]
                        && staged.sha256 == host.sha256
                        && staged.sealed()? == host.sealed()?,
                    "epoch 266 following window lost its read-only custody projection"
                );
            }
            if self.is_sibling_guard_window_266() {
                let guard_cpu = if self.retained_115063169_source().is_some() {
                    RETAINED_115075012_GUARD
                } else if self.unit == ADJACENT_115069270.unit {
                    ADJACENT_115069270_GUARD
                } else if self.uses_retained_bootstrap_266() {
                    window266_next::GUARD_CPU
                } else {
                    96
                };
                ensure!(
                    mount["input_views"] == profile["readonly_bindings"]
                        && profile["guard_cpu"] == guard_cpu,
                    "epoch 266 next hourly window lost its preflight input views or guard CPU"
                );
            }
            Bound::new(text(&profile["node"], "path")?, text(&profile["node"], "sha256")?)
                .artifact()?;
            receipt["first_slot"] == self.first
                && receipt["profile"] == json!(profile_ref)
                && receipt["worker_execution"] == false
                && guard["validated"] == true
                && guard["unit"] == self.unit
                && guard["plan_sha256"] == profile["static_guard_plan"]["sha256"]
                && if self.uses_115063169_custody() {
                    let booked = binding(&mount["admission"])?.sealed()?;
                    let token = binding(&receipt["prestart_token_probe"])?.sealed()?;
                    booked["profile"] == json!(profile_ref)
                        && token["qualification_only"] == true
                        && token["missing_token_rejected"] == true
                        && token["stale_token_rejected"] == true
                        && token["same_hook_reached_projected_token"] == true
                } else {
                    mount["run_root"] == self.root
                }
                && mount["all_input_mounts_readonly"] == true
                && mount["scratch_bytes"] == profile["scratch_tmpfs_bytes"]
                && mount["scratch_noswap"] == true
                && mount["worker_execution"] == false
                && build["feature"] == "epoch266-checkpoint-continuation-diagnostic"
                && build["exact_entrypoint_reached_plan_loader"] == true
                && build["artifacts"].as_array().and_then(|items| items.last())
                    .is_some_and(|artifact| artifact["sha256"] == profile["node"]["sha256"])
                && if self.uses_115063169_custody() {
                    let schema = if self.unit == RETAINED_115114663.unit {
                        "foundation-epoch266-115114663-retained-node-seal-v1"
                    } else if [RETAINED_115107409.unit, RETRY_RETAINED_115107409.unit].contains(&self.unit) {
                        "foundation-epoch266-115107409-retained-node-seal-v1"
                    } else if self.unit == RETAINED_115100605.unit {
                        "foundation-epoch266-115100605-retained-node-seal-v1"
                    } else if self.unit == RETAINED_115093827.unit {
                        "foundation-epoch266-115093827-retained-node-seal-v1"
                    } else if self.unit == RETAINED_115087500.unit {
                        "foundation-epoch266-115087500-retained-node-seal-v1"
                    } else if self.unit == RETAINED_115080914.unit {
                        "foundation-epoch266-115080914-retained-node-seal-v1"
                    } else if self.unit == RETAINED_115075012.unit {
                        "foundation-epoch266-115075012-retained-node-seal-v1"
                    } else {
                        "foundation-epoch266-adjacent-node-seal-v1"
                    };
                    seal["schema"] == schema
                        && seal["node"] == profile["node"]
                        && seal["build"] == receipt["node_build"]
                        && seal["source_window"] == profile["node_plan_inputs"]["source_window"]
                        && seal["replay_admitted"] == false
                } else if [EXTENSION_115034707.unit, EXTENSION_115040225.unit, EXTENSION_115046201.unit, EXTENSION_115052244.unit].contains(&self.unit) {
                    seal["schema"] == "foundation-epoch266-next-node-deployment-seal-v1"
                        && seal["node_sha256"] == profile["node"]["sha256"]
                        && seal["build_sha256"] == receipt["node_build"]["sha256"]
                        && seal["source"] == profile["node_plan_inputs"]["source_window"]
                        && seal["replay_launch_authorized"] == false
                } else {
                    seal["members"].as_array().is_some_and(|members| members.iter().any(|item| {
                        item["name"] == "jetstreamer-node"
                            && item["sha256"] == profile["node"]["sha256"]
                    }))
                }
        } else if self.unit == PREDECESSOR_266.unit {
            self.predecessor_custody()?;
            let guard = binding(&receipt["static_guard_validation"])?.sealed()?;
            receipt["replay_first_slot"] == self.first
                && receipt["output_first_slot"] == 114_912_000
                && receipt["profile"] == json!(profile_ref)
                && guard["validated"] == true
                && guard["plan_sha256"] == profile["static_guard_plan"]["sha256"]
        } else if [NEXT_V1627_230.unit, RETRY_NEXT_V1627_230.unit].contains(&self.unit) {
            let custody = binding(&receipt["bootstrap_custody"])?;
            // This copy receipt is sealed in the private HOME staging namespace.
            ensure!(
                custody.path == Path::new("/home/ubuntu/.jetstreamer-private/epoch230-next-v1627.tgZPOmPP/source-evidence/bootstrap-custody.json")
                    && custody.sha256 == "1c205232c283ef1748202da048b50406aeaffdc7f3f1b4e22887ac73941de8af"
                    && custody.path.canonicalize()? == custody.path,
                "epoch 230 bootstrap receipt differs from the admitted transfer"
            );
            let held: Value = serde_json::from_slice(&custody.bytes(true)?)?;
            let bootstrap = &held["bootstrap"];
            let snapshot = Path::new(text(bootstrap, "path")?);
            let metadata = fs::symlink_metadata(snapshot)?;
            let guard = binding(&receipt["static_guard_validation"])?.sealed()?;
            let mount = binding(&receipt["mount_preflight"])?.sealed()?;
            let image = binding(&profile["node"])?;
            image.artifact()?;
            if self.unit == RETRY_NEXT_V1627_230.unit {
                let failed = next_v1627_failed_start();
                failed.sealed()?;
                let worker = binding(&profile["worker"])?;
                let build = binding(&receipt["worker_build"])?;
                let worker_build = build.sealed()?;
                worker.artifact()?;
                ensure!(
                    receipt["prior_failed_start"] == json!(failed)
                        && profile["prior_failed_start"] == json!(failed)
                        && profile["worker_build"] == json!(build)
                        && worker_build["artifact_sha256"] == worker.sha256
                        && worker_build["bootstrap"] == self.first - 1
                        && worker_build["last_slot"] == self.last,
                    "epoch 230 worker retry differs from its sealed build and prior closure"
                );
            }
            receipt["first_slot"] == self.first
                && receipt["profile"] == json!(profile_ref)
                && receipt["worker_execution"] == false
                && receipt["private_namespace_validated"] == true
                && receipt["writable_private_state_validated"] == true
                && mount["worker_execution"] == false
                && mount["views"].as_array().is_some_and(|views| {
                    views.len() == 4 && views.iter().all(|view| view["readonly"] == true)
                })
                && guard["validated"] == true
                && guard["unit"] == self.unit
                && guard["plan_sha256"] == profile["static_guard_plan"]["sha256"]
                && profile["bootstrap_custody"] == receipt["bootstrap_custody"]
                && held["schema"] == "foundation-epoch230-next-v1627-bootstrap-custody-v1"
                && held["replay_admitted"] == false
                && held["publication_authorized"] == false
                && bootstrap["generation"] == "1633487072511006"
                && bootstrap["sha256"]
                    == "a1dcd477a8bd99c7ff52876e8b268d4392b31207bc99f2799f46c732644fb45d"
                && metadata.is_file()
                && metadata.nlink() == 1
                && metadata.uid() == 0
                && metadata.mode() & 0o222 == 0
                && snapshot.canonicalize()? == snapshot
                && metadata.dev() == num(bootstrap, "device")?
                && metadata.ino() == num(bootstrap, "inode")?
                && metadata.len() == num(bootstrap, "size")?
        } else if self.is_following_230() {
            let latest = self.unit == FOLLOWING_99556007_230.unit;
            let successor = self.unit == FOLLOWING_99547701_230.unit || latest;
            let adjacent = self.unit == FOLLOWING_99540161_230.unit || successor;
            let next = self.unit == FOLLOWING_99532078_230.unit || adjacent;
            let source_ref = if latest {
                following_99556007_230_source()?
            } else if successor {
                following_99547701_230_source()?
            } else if adjacent {
                following_99540161_230_source()?
            } else if next {
                following_99532078_230_source()?
            } else {
                following_230_intake()?
            };
            let source = source_ref.sealed()?;
            let custody_ref = binding(&profile["bootstrap_custody"])?;
            let custody = custody_ref.sealed()?;
            let bootstrap = &custody["input"];
            let alternate = binding(&receipt["alternate_namespace"])?.sealed()?;
            let guard = binding(&receipt["guard_validation"])?.sealed()?;
            let plan = binding(&profile["static_guard_plan"])?.sealed()?;
            let playback = binding(&profile["prior_playback"])?.sealed()?;
            let predecessor_ref = if successor {
                &source["predecessor_native_terminal"]
            } else {
                &source["predecessor_terminal"]
            };
            let predecessor = binding(predecessor_ref)?.sealed()?;
            let snapshot = Path::new(text(bootstrap, "path")?);
            let metadata = fs::symlink_metadata(snapshot)?;
            let nanos = |seconds: i64, fraction: i64| {
                seconds.checked_mul(1_000_000_000)?.checked_add(fraction)
            };
            Bound::new(text(&profile["node"], "path")?, text(&profile["node"], "sha256")?)
                .artifact()?;
            binding(&profile["worker"])?.artifact()?;
            binding(&profile["epoch_hashes"])?.artifact()?;
            let custody_matches = if next {
                let source_preparation = if adjacent {
                    source["source_identities"].clone()
                } else {
                    binding(&source["static_source"])?.sealed()?["source"].clone()
                };
                source["bootstrap_custody"] == json!(custody_ref)
                    && custody["source_preparation"] == source_preparation
                    && custody["schema"] == "foundation-epoch230-adjacent-bootstrap-custody-v1"
                    && custody["whole_file_sha256_verified_by_restore"] == true
                    && custody["replay_admitted"] == false
                    && custody["publication_authorized"] == false
                    && bootstrap["bytes"] == source["bootstrap"][if successor { "size" } else { "bytes" }]
                    && &playback["native_terminal"] == predecessor_ref
                    && profile["prior_playback"] == source["predecessor_full_poh"]
            } else {
                custody["source_window"] == profile["source_window"]
                    && custody["schema"] == "foundation-epoch230-following-bootstrap-private-custody-v1"
                    && custody["whole_file_sha256_rechecked"] == true
                    && custody["copy_count"] == 1
                    && bootstrap["bytes"] == source["bootstrap"]["size"]
            };
            let playback_verified = if adjacent {
                let start = binding(&playback["start"])?.sealed()?;
                let (schema, blocks, finalized_blockhash) = if latest {
                    ("foundation-epoch230-99556007-full-poh-v1", 7_800,
                     &source["first_finalized"]["block"]["previousBlockhash"])
                } else if successor {
                    ("foundation-epoch230-99547701-full-poh-v1", 7_000,
                     &source["first_finalized"]["block"]["previousBlockhash"])
                } else {
                    ("foundation-epoch230-99540161-full-poh-v1", 7_600,
                     &source["bootstrap"]["finalized_blockhash"])
                };
                playback["schema"] == schema
                    && playback["positions"] == predecessor["slot_count"]
                    && playback["poh_blocks"] == blocks
                    && playback["archive"] == predecessor["archive"]
                    && &playback["native_terminal"] == predecessor_ref
                    && start["invocation_id"] == playback["invocation_id"]
                    && start["archive"] == playback["archive"]
                    && start["native_terminal"] == playback["native_terminal"]
                    && &predecessor["terminal_checkpoint"]["last_blockhash"] == finalized_blockhash
            } else {
                playback["all_positions_read"] == true
                    && playback["full_poh_verified"] == true
                    && playback["archive_sha256"] == predecessor["archive"]["sha256"]
                    && playback["terminal_blockhash"] == source["bootstrap"]["finalized_blockhash"]
            };
            receipt["profile"] == json!(profile_ref)
                && receipt["first_slot"] == self.first
                && receipt["worker_execution"] == false
                && profile["source_window"] == json!(source_ref)
                && receipt["source_window"] == profile["source_window"]
                && receipt["bootstrap_custody"] == json!(custody_ref)
                && custody_matches
                && custody["copy_drained"] == true
                && custody["bootstrap_slot"] == self.first - 1
                && bootstrap["generation"] == source["bootstrap"]["generation"]
                && alternate["worker_execution"] == false
                && alternate["worker_cpus"] == self.cpus
                && alternate["exclusive_cpus"] == FOLLOWING_REPLAY_230_EXCLUSIVE
                && alternate["guard_cpu"] == 120
                && profile["guard_cpu"] == alternate["guard_cpu"]
                && alternate["replay_ram_bytes"] == self.producer_memory
                && alternate["guard_ram_bytes"] == 1 << 30
                && alternate["bootstrap_custody"] == json!(custody_ref)
                && guard["validated"] == true
                && guard["unit"] == self.unit
                && receipt["guard_validation"] == profile["static_guard_validation"]
                && guard["plan_sha256"] == profile["static_guard_plan"]["sha256"]
                && plan["maximum_root_physical_bytes"] == self.scratch_cap
                && plan["minimum_free_bytes"] == alternate["protected_floor_bytes"]
                && profile["epoch_hashes"] == source["checkpoint_names"]
                && profile["prior_terminal"] == source["predecessor_drain"]
                && receipt["prior_playback"] == profile["prior_playback"]
                && playback_verified
                && playback["last_slot"] == self.first - 1
                && metadata.is_file()
                && metadata.nlink() == 1
                && metadata.uid() == 0
                && metadata.mode() & 0o222 == 0
                && metadata.dev() == num(bootstrap, "device")?
                && metadata.ino() == num(bootstrap, "inode")?
                && metadata.len() == num(bootstrap, "bytes")?
                && nanos(metadata.mtime(), metadata.mtime_nsec()) == bootstrap["mtime_ns"].as_i64()
                && nanos(metadata.ctime(), metadata.ctime_nsec()) == bootstrap["ctime_ns"].as_i64()
                && snapshot.canonicalize()? == snapshot
        } else if self.unit == SUCCESSOR_REPLAY_230.unit {
            let custody = binding(&receipt["bootstrap_custody"])?;
            let held = custody.sealed()?;
            let bootstrap = &held["input"];
            let snapshot = Path::new(text(bootstrap, "path")?);
            let metadata = fs::symlink_metadata(snapshot)?;
            let guard_plan = binding(&profile["static_guard_plan"])?.sealed()?;
            let guard = binding(&receipt["guard_validation"])?.sealed()?;
            receipt["first_slot"] == self.first
                && receipt["profile"] == json!(profile_ref)
                && receipt["worker_execution"] == false
                && receipt["private_namespace_validated"] == true
                && receipt["writable_private_state_validated"] == true
                && profile["bootstrap_custody"] == receipt["bootstrap_custody"]
                && profile["source_window"] == receipt["source_window"]
                && held["schema"] == "foundation-epoch230-successor-bootstrap-private-custody-v1"
                && held["bootstrap_slot"] == self.first - 1
                && held["source_window"] == receipt["source_window"]
                && held["copy_drained"] == true
                && held["whole_file_sha256_rechecked"] == true
                && held["copy_count"] == 1
                && guard["validated"] == true
                && guard["unit"] == self.unit
                && guard["plan_sha256"] == profile["static_guard_plan"]["sha256"]
                && guard_plan["maximum_root_physical_bytes"] == self.scratch_cap
                && metadata.is_file()
                && metadata.nlink() == 1
                && metadata.uid() == 0
                && metadata.mode() & 0o222 == 0
                && metadata.dev() == num(bootstrap, "device")?
                && metadata.ino() == num(bootstrap, "inode")?
                && metadata.len() == num(bootstrap, "bytes")?
                && snapshot.canonicalize()? == snapshot
        } else if self.unit == ADJACENT_230.unit {
            let custody = Bound::new(
                "/var/lib/jetstreamer/horizon230-adjacent-input-99445304-v1/custody.json",
                "5fa272e357fb8c8f2b939f3ea332ff3b241a3a2d2252e225ff763bd479d27ca2",
            );
            let source = custody.sealed()?;
            let guard = binding(&receipt["guard_validation"])?.sealed()?;
            receipt["first_slot"] == self.first
                && receipt["profile"] == json!(profile_ref)
                && receipt["bootstrap_custody"] == json!(custody)
                && profile["bootstrap_custody"] == receipt["bootstrap_custody"]
                && source["snapshot"]["slot"] == self.first - 1
                && source["prepared_window"]["last_slot"] == self.last
                && receipt["host_guard_sees_empty_placeholders"] == true
                && receipt["worker_execution"] == false
                && guard["validated"] == true
                && guard["plan_sha256"] == profile["static_guard_plan"]["sha256"]
        } else {
            receipt["first_slot"] == self.first
                && receipt["snapshot_sha256_rechecked"] == true
                && receipt["private_namespace_validated"] == true
                && receipt["static_guard_validated"] == true
                && receipt["writable_private_state_validated"] == true
        };
        ensure!(
            receipt["schema"] == self.preflight_schema
                && receipt["epoch"] == self.epoch
                && receipt["last_slot"] == self.last
                && proven_inputs
                && receipt["publication_authorized"] == false
                && profile["unit"] == self.unit
                && profile["run_root"] == self.root
                && profile["guarded_whole_tree_cap_bytes"] == self.scratch_cap
                && profile["properties"]["AllowedCPUs"] == self.cpus
                && profile["properties"]["MemoryMax"] == self.producer_memory.to_string()
                && profile["guard"]["path"] == STANDARD_GUARD,
            "epoch {} focused preflight or profile differs from the measured scope",
            self.epoch
        );
        Ok(reference)
    }

    pub(super) fn live(&self, n: &mut Native) -> Result<LiveReplay> {
        if self.unit == disk230::UNIT {
            return disk230::live(n);
        }
        if self.unit == disk229_standalone::UNIT {
            return disk229_standalone::live(n);
        }
        if self.unit == causal229_98986209::UNIT {
            return causal229_98986209::live(n);
        }
        if self.unit == later229_98986209::UNIT {
            return later229_98986209::live(n);
        }
        if self.unit == third229_98986209::UNIT {
            return third229_98986209::live(n);
        }
        if self.unit == fourth229_98986209::UNIT {
            return fourth229_98986209::live(n);
        }
        if self.unit == retained229_98994104::UNIT {
            return retained229_98994104::live(n);
        }
        if self.unit == fifth229_98994104::UNIT {
            return fifth229_98994104::live(n);
        }
        if self.unit == sixth229_98994104::UNIT {
            return sixth229_98994104::live(n);
        }
        if self.unit == retained229_99001853::UNIT {
            return retained229_99001853::live(n);
        }
        if self.unit == retained229_99001853_v5::UNIT {
            return retained229_99001853_v5::live(n);
        }
        if self.unit == disk229_trace::UNIT {
            return disk229_trace::live(n);
        }
        if self.unit == disk230_corrected::UNIT {
            return disk230_corrected::live(n);
        }
        if self.unit == standalone264_114128536::UNIT {
            return standalone264_114128536::live(n);
        }
        if self.unit == retained264_114149276_retry::UNIT {
            return retained264_114149276_retry::live(n);
        }
        if self.unit == retained264_114149276_startup3::UNIT {
            return retained264_114149276_startup3::live(n);
        }
        if self.unit == retained264_114156709::UNIT {
            return retained264_114156709::live(n);
        }
        if self.unit == retained264_114149276::UNIT {
            return retained264_114149276::live(n);
        }
        if self.unit == retained264_114141852::UNIT {
            return retained264_114141852::live(n);
        }
        if self.unit == standalone264_114135306::UNIT {
            return standalone264_114135306::live(n);
        }
        if self.unit == standalone264_114121424::UNIT {
            return standalone264_114121424::live(n);
        }
        if self.unit == recovered212_91642648::UNIT {
            return recovered212_91642648::live(n);
        }
        if self.unit == retained212_91649763::UNIT {
            return retained212_91649763::live(n);
        }
        if self.unit == retained212_91656907::UNIT {
            return retained212_91656907::live(n);
        }
        if self.unit == retained212_91664048::UNIT {
            return retained212_91664048::live(n);
        }
        if self.unit == retained212_91671049::UNIT {
            return retained212_91671049::live(n);
        }
        if self.unit == retained212_91685157::UNIT {
            return retained212_91685157::live(n);
        }
        if self.unit == retained212_91692166::UNIT {
            return retained212_91692166::live(n);
        }
        if self.unit == retained212_91692166_v2::UNIT {
            return retained212_91692166_v2::live(n);
        }
        if self.unit == retained212_91677935::UNIT {
            return retained212_91677935::live(n);
        }
        if self.unit == retained230_99689371::UNIT {
            return retained230_99689371::live(n);
        }
        if self.unit == retained230_99689371_retry::UNIT {
            return retained230_99689371_retry::live(n);
        }
        if self.unit == retained230_99698428::UNIT {
            return retained230_99698428::live(n);
        }
        if self.unit == retained230_99681184::UNIT {
            return retained230_99681184::live(n);
        }
        if self.unit == stock230_99673304::UNIT {
            return stock230_99673304::live(n);
        }
        if self.unit == stock230_99665644::UNIT {
            return stock230_99665644::live(n);
        }
        if self.unit == stock230_99657573::UNIT {
            return stock230_99657573::live(n);
        }
        if self.unit == stock230_99649822::UNIT {
            return stock230_99649822::live(n);
        }
        if matches!(self.unit, disk264_standalone::UNIT | disk264_standalone::RETRY_UNIT) {
            return disk264_standalone::live(n, self);
        }
        if self.unit == disk266::UNIT {
            return disk266::live(n);
        }
        if self.unit == disk266::recorder::UNIT {
            return disk266::recorder::live(n);
        }
        if self.unit == recorder266_115127248::UNIT {
            return recorder266_115127248::live(n);
        }
        if self.unit == recorder266_115133733::UNIT {
            return recorder266_115133733::live(n);
        }
        if self.unit == retained266_115155416::UNIT {
            return retained266_115155416::live(n);
        }
        if self.unit == retained266_115161723::UNIT {
            return retained266_115161723::live(n);
        }
        if self.unit == retained266_115167580::UNIT {
            return retained266_115167580::live(n);
        }
        if self.unit == retained266_115174703::UNIT {
            return retained266_115174703::live(n);
        }
        if self.unit == retained266_115150480::UNIT {
            return retained266_115150480::live(n);
        }
        if self.unit == retained266_115143762::UNIT {
            return retained266_115143762::live(n);
        }
        if self.unit == recorder266_115139016::UNIT {
            return recorder266_115139016::live(n);
        }
        if self.unit == disk230::stock::UNIT {
            return disk230::stock::live(n);
        }
        if self.unit == disk264::UNIT {
            return disk264::live(n);
        }
        if self.unit == disk264::successor::UNIT {
            return disk264::successor::live(n);
        }
        let preflight = self.preflight()?;
        let state = Path::new(self.state);
        let registration = state.join("cadence-registration.json");
        let reference = Bound::new(&registration, hash(&registration)?);
        let launch = reference.sealed()?;
        let profile_ref = binding(&launch["profile"])?;
        let profile = profile_ref.sealed()?;
        let admission = binding(&launch["admission"])?.sealed()?;
        let quote = binding(&admission["roster"])?.sealed()?;
        let plan = binding(&launch["guard_plan"])?;
        let body = plan.sealed()?;
        let sample_ref = binding(&launch["active_guard"])?;
        let sample = sample_ref.json()?;
        let node = Bound::new(
            text(&profile["node"], "path")?,
            text(&profile["node"], "sha256")?,
        );
        if self.unit != RETAINED_99919374_REPAIR_231.unit {
            node.artifact()?;
        }
        let owner = n.show_fields(self.unit, OWNER_FIELDS)?;
        let invocation = text(&launch, "invocation_id")?;
        let pid = text(&owner, "MainPID")?.parse::<u64>()?;
        let ticks = process_ticks(pid)?;
        let running = fs::metadata(format!("/proc/{pid}/exe"))?;
        let sealed = if [RETAINED_99919374_231.unit, RETAINED_99919374_REPAIR_231.unit].contains(&self.unit) {
            let deployed = retained_231_projection_node(self, &profile, &node)?;
            let visible = PathBuf::from(format!("/proc/{pid}/root")).join(node.path.strip_prefix("/")?);
            let inode = fs::metadata(&deployed.path)?;
            let mapped = fs::metadata(visible)?;
            ensure!(
                (mapped.dev(), mapped.ino()) == (inode.dev(), inode.ino()),
                "retained epoch 231 node is missing its qualified namespace projection"
            );
            inode
        } else {
            fs::metadata(&node.path)?
        };
        if let Some(bytes) = profile["node"]["bytes"].as_u64() {
            ensure!(sealed.len() == bytes, "focused replay node size changed");
        }
        let floor = num(&body, "minimum_free_bytes")?;
        let admitted_floor = if corrected_212(self.unit) {
            retained_212_guard_floor(&quote, &admission)
        } else if self.unit == CHECKPOINT_264_114079612_OOM_RETRY.unit {
            quote["capacity"]["checkpoint_264_worker_guard_floor_bytes"].as_u64()
        } else {
            quote["capacity"]["guard_floor_bytes"].as_u64()
        };
        ensure!(
            launch["schema"] == "jetstreamer-historical-performance-launch-receipt-v1"
                && launch["kind"] == self.kind
                && launch["epoch"] == self.epoch
                && launch["unit"] == self.unit
                && launch["run_root"] == self.root
                && launch["launched"] == true
                && launch["canonical_epoch_publication_authorized"] == false
                && launch["node_path"] == json!(node.path)
                && launch["worker"] == profile["worker"]
                && launch["main_pid"] == pid
                && profile_ref == self.profile()
                && admission["schema"] == if self.is_window_266() {
                    WINDOW_266_ADMISSION.to_owned()
                } else if self.is_adjacent_231() {
                    "jetstreamer-epoch231-adjacent-admission-v1".to_owned()
                } else if self.is_hourly_231() {
                    "jetstreamer-epoch231-hourly-admission-v1".to_owned()
                } else {
                    format!("foundation-epoch{}-focused-admission-v1", self.epoch)
                }
                && admission["profile"] == launch["profile"]
                && admission["admitted"] == true
                && admission["publication_authorized"] == false
                && quote[self.quote_key()]["preflight"] == json!(preflight)
                && quote["capacity"]["fits"] == true
                && quote["capacity"]["candidate_disk_bytes"]
                    == self.scratch_cap + self.receipt_disk
                && quote["capacity"]["candidate_total_memory_bytes"]
                    == self.producer_memory + self.control_memory() + (1 << 30)
                        + if [RETAINED_99958116_231.unit, RETAINED_99958116_RETRY_231.unit].contains(&self.unit) { retained231_99958116::STARTUP_RAM } else { 0 }
                && admitted_floor == Some(floor)
                && body["filesystem"] == if self.has_split_startup() || self.unit == RETAINED_99958116_231.unit || self.unit == RETAINED_99958116_RETRY_231.unit { "/home/ubuntu" } else { "/" }
                && body["worker_root"] == self.root
                && body["unit"] == self.unit
                && body["invocation_id"] == invocation
                && body["maximum_root_physical_bytes"] == self.scratch_cap
                && sample["plan"] == json!(plan.path)
                && sample["plan_sha256"] == plan.sha256
                && sample["guard_sha256"] == profile["guard"]["sha256"]
                && owner["AllowedCPUs"] == if self.has_split_startup() {
                    json!(self.cpus)
                } else {
                    profile["properties"]["AllowedCPUs"].clone()
                }
                && (running.dev(), running.ino()) == (sealed.dev(), sealed.ino()),
            "epoch {} focused replay booking or invocation changed",
            self.epoch
        );
        if let Some(hourly) = first_hourly(self.unit) {
            let released = binding(&launch["guard_release_fit"])?.sealed()?;
            let token = binding(&launch["launch_token"])?.sealed()?;
            let timer = n.show_fields(&format!("{}.timer", self.guard), "InvocationID")?;
            let mut argv = Vec::new();
            for value in profile["argv"].as_array().context("first-hourly replay argv")? {
                argv.extend_from_slice(value.as_str().context("first-hourly replay argument")?.as_bytes());
                argv.push(0);
            }
            ensure!(
                fs::read(format!("/proc/{pid}/cmdline"))? == argv
                    && launch["bootstrap_custody"] == profile[hourly.custody_field]
                    && admission["bootstrap_custody"] == launch["bootstrap_custody"]
                    && admission["preflight"] == json!(preflight)
                    && admission["first_slot"] == self.first
                    && admission["first_recorded_slot"] == hourly.first_recorded
                    && admission["last_slot"] == self.last
                    && admission["minimum_free_bytes"] == floor
                    && quote["schema"] == hourly.roster_schema
                    && body["receipt_directory"] == format!("{}/guard-receipts", self.state)
                    && body["maximum_worker_vmas"] == 3_500_000
                    && token["unit"] == self.unit
                    && token["invocation_id"] == invocation
                    && token["guard_plan"] == launch["guard_plan"]
                    && token["admission"] == launch["admission"]
                    && token["guard_timer_invocation"] == timer["InvocationID"]
                    && token["publication_authorized"] == false
                    && released["schema"] == if self.is_checkpoint264() {
                        format!("foundation-epoch264-{}-split-guard-release-fit-v1", self.last)
                    } else if [RETAINED_128245311_296.unit, RETAINED_128258593_296.unit, DIRECT_128273877_296.unit, DIRECT_128287189_296.unit, DIRECT_128301969_296.unit, DIRECT_128311552_296.unit, DIRECT_128311552_296_RETRY.unit].contains(&self.unit) {
                        format!("foundation-epoch296-{}-{}-split-guard-release-fit-v1", self.last, if [DIRECT_128273877_296.unit, DIRECT_128287189_296.unit, DIRECT_128301969_296.unit, DIRECT_128311552_296.unit, DIRECT_128311552_296_RETRY.unit].contains(&self.unit) { "direct" } else { "retained" })
                    } else if [HELD_128186873_296.unit, ADJACENT_128193392_296.unit, ADJACENT_128199943_296.unit, ADJACENT_128207919_296.unit, ADJACENT_128215124_296.unit, ADJACENT_128221989_296.unit, ADJACENT_128229757_296.unit, ADJACENT_128237150_296.unit].contains(&self.unit) {
                        "foundation-epoch296-codec-window-guard-release-fit-v1".to_owned()
                    } else if self.has_split_startup() {
                        format!("foundation-epoch230-{}-split-guard-release-fit-v1", self.last)
                    } else {
                        format!("foundation-epoch{}-hourly-guard-release-fit-v1", self.epoch)
                    }
                    && released["invocation_id"] == invocation
                    && released["roster"] == admission["roster"]
                    && released["guard_plan"] == launch["guard_plan"]
                    && (!corrected_212(self.unit)
                        || (retained_212_guard_floor(&quote, &released) == Some(floor)
                            && released["fit"]["support"] == admission["fit"]["support"]))
                    && released["publication_authorized"] == false,
                "first-hourly replay hourly command, guard release or replay bounds changed"
            );
        }
        if self.has_split_startup() {
            Self::verify_live_readonly_inputs(&profile, pid)?;
            let scratch = format!("{}/scratch", self.root);
            let mountinfo = fs::read_to_string(format!("/proc/{pid}/mountinfo"))?;
            let limits = n.show_fields(self.unit, "MemorySwapMax")?;
            let released = binding(&launch["guard_release_fit"])?.sealed()?;
            let startup_ref = binding(&released["startup_release"])?;
            let startup = startup_ref.sealed()?;
            let startup_sample = binding(&startup["source_sample"])?.json()?;
            ensure!(
                limits["MemorySwapMax"] == "0" && overlap_private_tmpfs(&scratch, &mountinfo)
                    && body["epoch227_split_storage"]["maximum_scratch_used_bytes"] == profile["scratch_trip_bytes"]
                    && body["epoch227_split_storage"]["scope"]["mount_namespace_inode"] ==
                        fs::metadata(format!("/proc/{pid}/ns/mnt"))?.ino()
                    && startup_ref.path == state.join("startup-release.json")
                    && startup["guard_plan"] == launch["guard_plan"]
                    && startup["producer"]["unit"] == self.unit
                    && startup["producer"]["producer_invocation_id"] == invocation
                    && startup["producer"]["main_pid"] == pid
                    && startup_sample["epoch227_startup"]["main_pid"] == pid
                    && startup_sample["guard_sha256"] == profile["guard"]["sha256"]
                    && startup_sample["plan_sha256"] == plan.sha256
                    && startup_sample["producer_invocation_id"] == invocation
                    && startup_sample["trip_reason"].is_null()
                    && startup_sample["producer_stop_enabled"] == true,
                "focused live split storage or startup binding changed",
            );
        }
        if [HELD_128186873_296.unit, ADJACENT_128193392_296.unit, ADJACENT_128199943_296.unit, ADJACENT_128207919_296.unit, ADJACENT_128215124_296.unit, ADJACENT_128221989_296.unit, ADJACENT_128229757_296.unit, ADJACENT_128237150_296.unit].contains(&self.unit) {
            Self::verify_live_readonly_inputs(&profile, pid)?;
            let limits = n.show_fields(self.unit, "MemorySwapMax")?;
            ensure!(limits["MemorySwapMax"] == "0", "held epoch 296 producer swap limit changed");
        }
        if self.unit == RETAINED_99958116_231.unit {
            retained231_99958116::live_views(&profile, &launch, &admission, &body, pid)?;
        }
        if self.unit == RETAINED_99958116_RETRY_231.unit {
            retained231_99958116_retry::live_views(&profile, &launch, &admission, &body, pid)?;
        }
        if self.is_hourly_231() {
            let node_plan_ref = binding(&launch["node_plan"])?;
            let node_plan = node_plan_ref.sealed()?;
            let released = binding(&launch["guard_release_fit"])?.sealed()?;
            let mut expected = profile["node_plan_inputs"].clone();
            expected["schema"] = json!(if self.is_adjacent_231() {
                "jetstreamer-private-epoch231-adjacent-plan-v1"
            } else {
                "jetstreamer-private-epoch231-hourly-plan-v1"
            });
            expected["producer_unit"] = json!(self.unit);
            expected["node_sha256"] = json!(node.sha256);
            expected["admission"] = launch["admission"].clone();
            expected["run_root"] = json!(self.root);
            expected["minimum_free_bytes"] = json!(floor);
            let expected_argv = format!(
                "{}\0{}\0{}/ledger\0--verify\0--checkpoint-continuation-plan={}\0--checkpoint-continuation-plan-sha256={}\0",
                node.path.display(), self.epoch, self.root, node_plan_ref.path.display(), node_plan_ref.sha256,
            );
            let scratch = format!("{}/scratch", self.root);
            let mountinfo = fs::read_to_string(format!("/proc/{pid}/mountinfo"))?;
            ensure!(
                node_plan == expected
                    && fs::read(format!("/proc/{pid}/cmdline"))? == expected_argv.as_bytes()
                    && admission["minimum_free_bytes"] == floor
                    && admission["first_slot"] == self.first
                    && admission["last_slot"] == self.last
                    && released["schema"] == "foundation-epoch231-hourly-guard-release-fit-v1"
                    && released["invocation_id"] == invocation
                    && released["node_plan"] == launch["node_plan"]
                    && released["roster"] == admission["roster"]
                    && released["guard_plan"] == launch["guard_plan"]
                    && released["publication_authorized"] == false
                    && overlap_private_tmpfs(&scratch, &mountinfo),
                "epoch 231 hourly plan, guard release or private tmpfs changed"
            );
        }
        if self.is_following_230() {
            let released = binding(&launch["guard_release_fit"])?.sealed()?;
            ensure!(
                launch["bootstrap_custody"] == profile["bootstrap_custody"]
                    && released["schema"] == "foundation-epoch230-following-guard-release-fit-v1"
                    && released["invocation_id"] == invocation
                    && released["roster"] == admission["roster"]
                    && released["guard_plan"] == launch["guard_plan"]
                    && released["publication_authorized"] == false,
                "epoch 230 following guard release differs"
            );
        }
        if self.epoch == 266 {
            let released = binding(&launch["guard_release_fit"])?.sealed()?;
            let mount = if self.is_window_266() {
                format!("{}/scratch", self.root)
            } else {
                format!("{}/work/scratch", self.root)
            };
            let mountinfo = fs::read_to_string(format!("/proc/{pid}/mountinfo"))?;

            let scope_bound = if self.is_window_266() {
                let custody = json!(self.window_266_custody()?);
                let node_plan = binding(&launch["node_plan"])?;
                let plan = node_plan.sealed()?;
                let mut expected = profile["node_plan_inputs"].clone();
                expected["admission"] = launch["admission"].clone();
                expected["minimum_free_bytes"] = admission["minimum_free_bytes"].clone();
                let cmdline = fs::read(format!("/proc/{pid}/cmdline"))?;
                let expected_argv = format!(
                    "{}\0{}\0{}/ledger\0--verify\0--checkpoint-continuation-plan={}\0--checkpoint-continuation-plan-sha256={}\0",
                    node.path.display(), self.epoch, self.root, node_plan.path.display(), node_plan.sha256
                );
                launch["bootstrap_custody"] == custody
                    && quote[self.quote_key()]["bootstrap_custody"] == custody
                    && plan == expected
                    && cmdline == expected_argv.as_bytes()
                    && released["schema"] == "foundation-epoch266-private-window-guard-release-fit-v1"
                    && released["node_plan"] == launch["node_plan"]
            } else if self.unit == PREDECESSOR_266.unit {
                let custody = json!(self.predecessor_custody()?);
                launch["bootstrap_custody"] == custody
                    && quote[self.quote_key()]["bootstrap_custody"] == custody
                    && released["schema"] == "foundation-epoch266-original-predecessor-guard-release-fit-v1"
            } else {
                launch["lossless_restore"] == profile["restore_receipt"]
                    && released["schema"] == "foundation-epoch266-hourly-overlap-guard-release-fit-v1"
            };
            ensure!(
                launch["diagnostic_only"] == true
                    && launch["predecessor_native_tuple_qualified"] == false
                    && launch["cursor_normalization_qualified"] == false
                    && scope_bound
                    && released["invocation_id"] == invocation
                    && released["roster"] == admission["roster"]
                    && released["guard_plan"] == launch["guard_plan"]
                    && released["publication_authorized"] == false
                    && overlap_private_tmpfs(&mount, &mountinfo),
                "epoch 266 diagnostic guard release or private tmpfs changed"
            );
        }
        let memory =
            super::live::finite_owner(&owner, self.unit, invocation, self.producer_memory)?;
        Ok(LiveReplay {
            reference,
            unit: self.unit,
            owner,
            memory,
            ticks,
            guard_booking: json!({"sample":sample_ref,"floor_bytes":floor,"cap_bytes":self.scratch_cap}),
            receipt_disk: self.receipt_disk,
        })
    }
}
