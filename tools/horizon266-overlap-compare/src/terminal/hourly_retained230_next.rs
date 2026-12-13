//! Close Foundation's first-hourly private replays and its exact guard.
#[path = "hourly264_114141852_retained.rs"]
mod retained264_114141852;
#[path = "hourly229_causal.rs"]
mod hourly229_causal;
#[path = "hourly229_later_causal.rs"]
mod hourly229_later_causal;
#[path = "hourly229_third_causal.rs"]
mod hourly229_third_causal;
#[path = "hourly229_fourth_causal.rs"]
mod hourly229_fourth_causal;
#[path = "hourly229_retained_causal.rs"]
mod hourly229_retained_causal;
#[path = "hourly229_fifth_causal.rs"]
mod hourly229_fifth_causal;
#[path = "hourly229_sixth_causal.rs"]
mod hourly229_sixth_causal;
#[path = "hourly229_99001853_causal.rs"]
mod hourly229_99001853_causal;
#[path = "hourly229_99001853_causal_v5.rs"]
mod hourly229_99001853_causal_v5;
#[path = "hourly229_98994104_retained.rs"]
mod hourly229_98994104_retained;
#[path = "hourly229_98994104_fifth.rs"]
mod hourly229_98994104_fifth;
#[path = "hourly229_98994104_sixth.rs"]
mod hourly229_98994104_sixth;
#[path = "hourly229_99001853_retained.rs"]
mod hourly229_99001853_retained;
#[path = "hourly229_99001853_retained_v5.rs"]
mod hourly229_99001853_retained_v5;
use super::*;
#[path = "hourly212_91649763.rs"]
pub(crate) mod retained212_poh;
#[path = "hourly266_115155416.rs"]
pub(crate) mod retained266_115155416_poh;
#[path = "hourly266_115161723.rs"]
pub(crate) mod retained266_115161723_poh;
#[path = "hourly266_115167580.rs"]
pub(crate) mod retained266_115167580_poh;
#[path = "hourly266_115174703.rs"]
pub(crate) mod retained266_115174703_poh;
#[path = "hourly266_115150480.rs"]
pub(crate) mod retained266_115150480_poh;
#[path = "hourly266_115143762.rs"]
pub(crate) mod retained266_115143762_poh;
#[path = "hourly264_114149276_retry.rs"]
pub(crate) mod retained264_114149276_retry_poh;
#[path = "hourly264_114149276_startup3.rs"]
pub(crate) mod retained264_114149276_startup3_poh;
#[path = "hourly264_114156709.rs"]
pub(crate) mod retained264_114156709_poh;
#[path = "hourly264_114149276.rs"]
pub(crate) mod retained264_114149276_poh;
#[path = "hourly264_114141852.rs"]
pub(crate) mod retained264_114141852_poh;
#[path = "hourly230_99689371.rs"]
pub(crate) mod retained230_99689371_poh;
#[path = "hourly230_99689371_retry.rs"]
pub(crate) mod retained230_99689371_retry_poh;
#[path = "hourly230_99698428.rs"]
pub(crate) mod retained230_99698428_poh;
#[path = "hourly230_99681184.rs"]
pub(crate) mod retained230_99681184_poh;
#[path = "hourly212_91656907.rs"]
pub(crate) mod retained212_91656907_poh;
#[path = "hourly212_91664048.rs"]
pub(crate) mod retained212_91664048_poh;
#[path = "hourly212_91685157.rs"]
pub(crate) mod retained212_91685157_poh;
#[path = "hourly212_91692166.rs"]
pub(crate) mod retained212_91692166_poh;
#[path = "hourly212_91692166_v2.rs"]
pub(crate) mod retained212_91692166_v2_poh;
#[path = "hourly212_91677935.rs"]
pub(crate) mod retained212_91677935_poh;
#[path = "hourly212_91671049.rs"]
pub(crate) mod retained212_91671049_poh;
#[path = "hourly229_trace.rs"]
mod hourly229_trace;
#[path = "hourly266_115121901_recorder.rs"]
mod hourly266_115121901_recorder;
#[path = "hourly230_99641735_corrected.rs"]
mod hourly230_99641735_corrected;
#[path = "hourly212_91635541.rs"]
mod epoch212_91635541;
pub(in crate::terminal) use epoch212_91635541::compare_epoch212_91635541_overlap;
#[path = "hourly230_99633916.rs"]
mod epoch230_99633916;
pub(super) use epoch230_99633916::{
    compare_epoch230_99633916_overlap, recover_epoch230_99633916_manifest,
};
#[path = "hourly264_114079612.rs"]
mod epoch264_114079612;
pub(in crate::terminal) use epoch264_114079612::compare_epoch264_114079612_overlap;
use std::io::BufRead;
use std::{
    thread,
    time::{Duration, Instant},
};

pub(super) struct Hourly {
    state: &'static str,
    root: &'static str,
    unit: &'static str,
    guard: &'static str,
    timer: &'static str,
    node: &'static str,
    worker: &'static str,
    worker_sha: &'static str,
    profile_sha: &'static str,
    preflight_sha: &'static str,
    bootstrap: u64,
    first_record: u64,
    last: u64,
    bootstrap_accounts: &'static str,
    bootstrap_block: &'static str,
    intermediate: &'static [(u64, &'static str)],
    terminal_accounts: &'static str,
    terminal_block: &'static str,
    revision: &'static str,
    exit_schema: &'static str,
    terminal_schema: &'static str,
    epoch: u64,
    kind: &'static str,
    admission_schema: &'static str,
    release_schema: &'static str,
    runtime: &'static str,
    archive: &'static str,
    custody_field: &'static str,
    cap: u64,
}

pub(super) const EPOCH212: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon212-hourly-91593602-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91593602-v1",
    unit: "horizon-qualify-212-hourly-91593602-v1.service",
    guard: "horizon-212-hourly-91593602-protective-v1.service",
    timer: "horizon-212-hourly-91593602-protective-v1.timer",
    node: "/var/lib/jetstreamer/horizon-focused-212-complete-span-store8-ca2e38b-v1/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon-focused-212-complete-span-store8-ca2e38b-v1/jetstreamer-historical-worker-v1-6-16-store8",
    worker_sha: "3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a",
    profile_sha: "cfaa978e86faf4e5b2336a559246e38768e556fa553b1d4e9e70e17008609b56",
    preflight_sha: "bcc388845d6ff09bca487c0b4a82144d5cc09ca09edb9063184bb4959beaf356",
    bootstrap: 91_583_512,
    first_record: 91_584_000,
    last: 91_593_602,
    bootstrap_accounts: "548ThATYndZ7kSzuEgkRx9eVd4MD4hbLgU9ydtjZbbKV",
    bootstrap_block: "CYucBrvCbrXDUztH94De58FiRCDKXLgBV3kDPNKKXVpM",
    intermediate: &[],
    terminal_accounts: "F7fkXZognMMDL73R5Ai92eqc7yMZCSRnyxwUbWc3feS1",
    terminal_block: "6bsMXbDc6Vzs55PFwaGiTW777WhiPtVJ5ATHuND5Y2Dy",
    revision: "86c26f843276581509c3434acc2efbf4202c44e0",
    exit_schema: "foundation-epoch212-hourly-pid1-exit-v1",
    terminal_schema: "foundation-epoch212-hourly-terminal-v1",
    epoch: 212,
    kind: "epoch212-private-first-hourly-checkpoint",
    admission_schema: "foundation-epoch212-focused-admission-v1",
    release_schema: "foundation-epoch212-hourly-guard-release-fit-v1",
    runtime: "solana-v1.6.16",
    archive: "output/epoch-212-through-91593602.jet",
    custody_field: "source",
    cap: 72 << 30,
};

pub(super) const EPOCH212_OVERLAP: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon212-hourly-91600651-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91600651-v1",
    unit: "horizon-qualify-212-hourly-91600651-v1.service",
    guard: "horizon-212-hourly-91600651-protective-v1.service",
    timer: "horizon-212-hourly-91600651-protective-v1.timer",
    profile_sha: "4fb8c47a3dbba5ca57a95d65e8d27041416db95d6e53c6daaf651d98493df71c",
    preflight_sha: "722b53e1eb8a4b9e85353db73151aa48a5950ac9ea7d934da3ab35d676daf015",
    last: 91_600_651,
    intermediate: &[(91_593_602, concat!(
        "historical checkpoint slot=91593602 bank_hash=H2pqVNCRJLCKEisjxyz99WUWPJ1WMC6yTQfGku6ySmGb ",
        "accounts_hash=F7fkXZognMMDL73R5Ai92eqc7yMZCSRnyxwUbWc3feS1 last_blockhash=6bsMXbDc6Vzs55PFwaGiTW777WhiPtVJ5ATHuND5Y2Dy ",
        "capitalization=501828526723145470 transactions=23957996855 tick_height=5861990592 ",
        "complete=true writes=179 next_write_version=91908809210",
    ))],
    terminal_accounts: "5jtFmoqzNwBqzVjdJ7G9MvKCtmSZ96RGqVmDKDCXYgeJ",
    terminal_block: "3B2e232VAmBqeXCzyk3Q7oWMs1oCbP7SkBYCcYdjXbiV",
    kind: "epoch212-private-retained-hourly-overlap",
    archive: "output/epoch-212-through-91600651.jet",
    cap: 82 << 30,
    ..EPOCH212
};

pub(super) const EPOCH212_91607497: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon212-hourly-91607497-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91607497-v1",
    unit: "horizon-qualify-212-hourly-91607497-v1.service",
    guard: "horizon-212-hourly-91607497-protective-v1.service",
    timer: "horizon-212-hourly-91607497-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH212_91607497_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH212_91607497_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    last: 91_607_497,
    intermediate: &[(91_600_651, concat!(
        "historical checkpoint slot=91600651 bank_hash=TWdwFSQJmX9Rb2eGTrHMRVAgPueuQ35B6F647q9YQRW ",
        "accounts_hash=5jtFmoqzNwBqzVjdJ7G9MvKCtmSZ96RGqVmDKDCXYgeJ last_blockhash=3B2e232VAmBqeXCzyk3Q7oWMs1oCbP7SkBYCcYdjXbiV ",
        "capitalization=501828513069103579 transactions=23962790588 tick_height=5862441728 ",
        "complete=true writes=172 next_write_version=91924172439",
    ))],
    terminal_accounts: "As2W6fasJpNGpPEsUxtP7Zui3vmcQ4sAeZXiEfTh9MR",
    terminal_block: "2sMLVaxWiy82ToFDW7Ue8ppEpjpHoTNpkY44tq1Aitzd",
    archive: "output/epoch-212-through-91607497.jet",
    cap: 96 << 30,
    ..EPOCH212_OVERLAP
};

pub(super) const EPOCH212_91614338: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon212-hourly-91614338-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91614338-v1",
    unit: "horizon-qualify-212-hourly-91614338-v1.service",
    guard: "horizon-212-hourly-91614338-protective-v1.service",
    timer: "horizon-212-hourly-91614338-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH212_91614338_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH212_91614338_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    last: 91_614_338,
    intermediate: &[(91_593_602, concat!(
        "historical checkpoint slot=91593602 bank_hash=H2pqVNCRJLCKEisjxyz99WUWPJ1WMC6yTQfGku6ySmGb ",
        "accounts_hash=F7fkXZognMMDL73R5Ai92eqc7yMZCSRnyxwUbWc3feS1 last_blockhash=6bsMXbDc6Vzs55PFwaGiTW777WhiPtVJ5ATHuND5Y2Dy ",
        "capitalization=501828526723145470 transactions=23957996855 tick_height=5861990592 ",
        "complete=true writes=179 next_write_version=91908809210",
    )), (91_600_651, concat!(
        "historical checkpoint slot=91600651 bank_hash=TWdwFSQJmX9Rb2eGTrHMRVAgPueuQ35B6F647q9YQRW ",
        "accounts_hash=5jtFmoqzNwBqzVjdJ7G9MvKCtmSZ96RGqVmDKDCXYgeJ last_blockhash=3B2e232VAmBqeXCzyk3Q7oWMs1oCbP7SkBYCcYdjXbiV ",
        "capitalization=501828513069103579 transactions=23962790588 tick_height=5862441728 ",
        "complete=true writes=172 next_write_version=91924172439",
    )), (91_607_497, concat!(
        "historical checkpoint slot=91607497 bank_hash=5CFmtrspqq8joABSRrqS7g5fd6oR2qoBeZPajmm5ze72 ",
        "accounts_hash=As2W6fasJpNGpPEsUxtP7Zui3vmcQ4sAeZXiEfTh9MR last_blockhash=2sMLVaxWiy82ToFDW7Ue8ppEpjpHoTNpkY44tq1Aitzd ",
        "capitalization=501828499343912234 transactions=23967619491 tick_height=5862879872 ",
        "complete=true writes=210 next_write_version=91939565289",
    ))],
    terminal_accounts: "D3takasqK8XnJ8GMLb9cTETarPhUjFchocGmdRfrEM44",
    terminal_block: "8ZcSftjQo62Cm4vSgtrkkBYB36gCnC6ocJydthTNvpaM",
    archive: "output/epoch-212-through-91614338.jet",
    cap: 88 << 30,
    ..EPOCH212_OVERLAP
};

pub(super) const EPOCH212_91621382: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon212-hourly-91621382-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91621382-v1",
    unit: "horizon-qualify-212-hourly-91621382-v1.service",
    guard: "horizon-212-hourly-91621382-protective-v1.service",
    timer: "horizon-212-hourly-91621382-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH212_91621382_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH212_91621382_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    last: 91_621_382,
    intermediate: &[(91_593_602, concat!(
        "historical checkpoint slot=91593602 bank_hash=H2pqVNCRJLCKEisjxyz99WUWPJ1WMC6yTQfGku6ySmGb ",
        "accounts_hash=F7fkXZognMMDL73R5Ai92eqc7yMZCSRnyxwUbWc3feS1 last_blockhash=6bsMXbDc6Vzs55PFwaGiTW777WhiPtVJ5ATHuND5Y2Dy ",
        "capitalization=501828526723145470 transactions=23957996855 tick_height=5861990592 ",
        "complete=true writes=179 next_write_version=91908809210",
    )), (91_600_651, concat!(
        "historical checkpoint slot=91600651 bank_hash=TWdwFSQJmX9Rb2eGTrHMRVAgPueuQ35B6F647q9YQRW ",
        "accounts_hash=5jtFmoqzNwBqzVjdJ7G9MvKCtmSZ96RGqVmDKDCXYgeJ last_blockhash=3B2e232VAmBqeXCzyk3Q7oWMs1oCbP7SkBYCcYdjXbiV ",
        "capitalization=501828513069103579 transactions=23962790588 tick_height=5862441728 ",
        "complete=true writes=172 next_write_version=91924172439",
    )), (91_607_497, concat!(
        "historical checkpoint slot=91607497 bank_hash=5CFmtrspqq8joABSRrqS7g5fd6oR2qoBeZPajmm5ze72 ",
        "accounts_hash=As2W6fasJpNGpPEsUxtP7Zui3vmcQ4sAeZXiEfTh9MR last_blockhash=2sMLVaxWiy82ToFDW7Ue8ppEpjpHoTNpkY44tq1Aitzd ",
        "capitalization=501828499343912234 transactions=23967619491 tick_height=5862879872 ",
        "complete=true writes=210 next_write_version=91939565289",
    )), (91_614_338, concat!(
        "historical checkpoint slot=91614338 bank_hash=CrD5y4GvV9Kz9p5mEqaqEMKuiwFi8dxxdDqM3sjV1eAP ",
        "accounts_hash=D3takasqK8XnJ8GMLb9cTETarPhUjFchocGmdRfrEM44 last_blockhash=8ZcSftjQo62Cm4vSgtrkkBYB36gCnC6ocJydthTNvpaM ",
        "capitalization=501828485503373767 transactions=23972520406 tick_height=5863317696 ",
        "complete=true writes=193 next_write_version=91955117215",
    ))],
    terminal_accounts: "7P9c7duvCEGnBu2AhsKeoXjU35UHHpupkHVJm6hjNBhc",
    terminal_block: "7nvUuPM6s62kaFpMoNbkWvnc24Tk9KwD2btCYJEMe486",
    archive: "output/epoch-212-through-91621382.jet",
    cap: 88 << 30,
    ..EPOCH212_91614338
};

pub(super) const EPOCH212_91628579: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon212-hourly-91628579-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91628579-v1",
    unit: "horizon-qualify-212-hourly-91628579-v1.service",
    guard: "horizon-212-hourly-91628579-protective-v1.service",
    timer: "horizon-212-hourly-91628579-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH212_91628579_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH212_91628579_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    last: 91_628_579,
    intermediate: &[(91_593_602, concat!(
        "historical checkpoint slot=91593602 bank_hash=H2pqVNCRJLCKEisjxyz99WUWPJ1WMC6yTQfGku6ySmGb ",
        "accounts_hash=F7fkXZognMMDL73R5Ai92eqc7yMZCSRnyxwUbWc3feS1 last_blockhash=6bsMXbDc6Vzs55PFwaGiTW777WhiPtVJ5ATHuND5Y2Dy ",
        "capitalization=501828526723145470 transactions=23957996855 tick_height=5861990592 ",
        "complete=true writes=179 next_write_version=91908809210",
    )), (91_600_651, concat!(
        "historical checkpoint slot=91600651 bank_hash=TWdwFSQJmX9Rb2eGTrHMRVAgPueuQ35B6F647q9YQRW ",
        "accounts_hash=5jtFmoqzNwBqzVjdJ7G9MvKCtmSZ96RGqVmDKDCXYgeJ last_blockhash=3B2e232VAmBqeXCzyk3Q7oWMs1oCbP7SkBYCcYdjXbiV ",
        "capitalization=501828513069103579 transactions=23962790588 tick_height=5862441728 ",
        "complete=true writes=172 next_write_version=91924172439",
    )), (91_607_497, concat!(
        "historical checkpoint slot=91607497 bank_hash=5CFmtrspqq8joABSRrqS7g5fd6oR2qoBeZPajmm5ze72 ",
        "accounts_hash=As2W6fasJpNGpPEsUxtP7Zui3vmcQ4sAeZXiEfTh9MR last_blockhash=2sMLVaxWiy82ToFDW7Ue8ppEpjpHoTNpkY44tq1Aitzd ",
        "capitalization=501828499343912234 transactions=23967619491 tick_height=5862879872 ",
        "complete=true writes=210 next_write_version=91939565289",
    )), (91_614_338, concat!(
        "historical checkpoint slot=91614338 bank_hash=CrD5y4GvV9Kz9p5mEqaqEMKuiwFi8dxxdDqM3sjV1eAP ",
        "accounts_hash=D3takasqK8XnJ8GMLb9cTETarPhUjFchocGmdRfrEM44 last_blockhash=8ZcSftjQo62Cm4vSgtrkkBYB36gCnC6ocJydthTNvpaM ",
        "capitalization=501828485503373767 transactions=23972520406 tick_height=5863317696 ",
        "complete=true writes=193 next_write_version=91955117215",
    )), (91_621_382, concat!(
        "historical checkpoint slot=91621382 bank_hash=CoUP7VYeBWnQAAu49j5cutLJm26LA85T9EeusZcyTcTu ",
        "accounts_hash=7P9c7duvCEGnBu2AhsKeoXjU35UHHpupkHVJm6hjNBhc last_blockhash=7nvUuPM6s62kaFpMoNbkWvnc24Tk9KwD2btCYJEMe486 ",
        "capitalization=501828471444549388 transactions=23977493998 tick_height=5863768512 ",
        "complete=true writes=871 next_write_version=91970994957",
    ))],
    terminal_accounts: "5egZ4YzB2co5aC7SLtbSu33f8fhtyEK7W1VrDKzY6fVX",
    terminal_block: "3KDNm43rPykLZ1RgVoc15swjPebrwK6JofGTEUp4KtqP",
    archive: "output/epoch-212-through-91628579.jet",
    cap: 96 << 30,
    ..EPOCH212_91621382
};

pub(super) const EPOCH212_91635541: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon212-hourly-91635541-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91635541-v1",
    unit: "horizon-qualify-212-hourly-91635541-v1.service",
    guard: "horizon-212-hourly-91635541-protective-v1.service",
    timer: "horizon-212-hourly-91635541-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH212_91635541_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH212_91635541_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    last: 91_635_541,
    node: "/var/lib/jetstreamer/horizon212-91635541-corrected-node-build-v3/output/jetstreamer-node",
    intermediate: &[
        EPOCH212_91628579.intermediate[0],
        EPOCH212_91628579.intermediate[1],
        EPOCH212_91628579.intermediate[2],
        EPOCH212_91628579.intermediate[3],
        EPOCH212_91628579.intermediate[4],
        (91_628_579, concat!(
        "historical checkpoint slot=91628579 bank_hash=GwYWdbsxuYSCZYUaLxUr74PbRnvWAmBotrSArCebtUaC ",
        "accounts_hash=5egZ4YzB2co5aC7SLtbSu33f8fhtyEK7W1VrDKzY6fVX last_blockhash=3KDNm43rPykLZ1RgVoc15swjPebrwK6JofGTEUp4KtqP ",
        "capitalization=501828457176660208 transactions=23982353023 tick_height=5864229120 ",
        "complete=true writes=872 next_write_version=91986274788",
    ))],
    terminal_accounts: "FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4",
    terminal_block: "J1ENJgBHz2eMXYZYJ2ugBTvFNdZpNtEsXJSqJNr4m1Js",
    archive: "output/epoch-212-through-91635541.jet",
    cap: 104 << 30,
    ..EPOCH212_91628579
};

pub(super) const EPOCH212_91635541_RETRY: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon212-hourly-91635541-runtime-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91635541-v2",
    unit: "horizon-qualify-212-hourly-91635541-v2.service",
    guard: "horizon-212-hourly-91635541-protective-v2.service",
    timer: "horizon-212-hourly-91635541-protective-v2.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH212_91635541_RETRY_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH212_91635541_RETRY_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    ..EPOCH212_91635541
};

pub(super) const EPOCH224: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon224-hourly-96779826-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-224-hourly-96779826-v1",
    unit: "horizon-qualify-224-hourly-96779826-v1.service",
    guard: "horizon-224-hourly-96779826-protective-v1.service",
    timer: "horizon-224-hourly-96779826-protective-v1.timer",
    node: "/var/lib/jetstreamer/horizon224-hourly-96779826-runtime-v1/static/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon-focused-224-complete-span-v1-6-25-01879c4-v1/jetstreamer-historical-worker-v1-6-25",
    worker_sha: "f26fb8598aef4091356be31a0ee322c2e428609f201390cce26ec60df9c62c45",
    profile_sha: "30b0c21de87c0079ab3901d795db3e2182511b33d7bf493111d5ffb4a7bf3f2a",
    preflight_sha: "1e068a8f81e5f732d13f482889148238470af53bed6ed80efff2a7909f502b61",
    bootstrap: 96_767_522,
    first_record: 96_768_000,
    last: 96_779_826,
    bootstrap_accounts: "3SdyhqCuei4esVf8imz8A2rPB1z83sAK3KHbtKefJDS7",
    bootstrap_block: "GQt4KimbvHnCHhz8qm98dJo91BwNeBakuKCEHYpRvXNM",
    intermediate: &[],
    terminal_accounts: "7PjK3mYMxgozyjXtZvBj3MUn2ESZCk7h7x5tsLqaDJTi",
    terminal_block: "4kVAenVS19VDtuwBNtv5mkmnEVCXwZV2WiEC6zq2UqKK",
    revision: "7de8a55b54d3e11058b82f9483bb405d143b455c",
    exit_schema: "foundation-epoch224-hourly-pid1-exit-v1",
    terminal_schema: "foundation-epoch224-hourly-terminal-v1",
    epoch: 224,
    kind: "epoch224-private-first-hourly-checkpoint",
    admission_schema: "foundation-epoch224-focused-admission-v1",
    release_schema: "foundation-epoch224-hourly-guard-release-fit-v1",
    runtime: "solana-v1.6.25",
    archive: "output/epoch-224-through-96779826.jet",
    custody_field: "bootstrap_custody",
    cap: 78 << 30,
};

pub(super) const EPOCH224_OVERLAP: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon224-hourly-96788114-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-224-hourly-96788114-v1",
    unit: "horizon-qualify-224-hourly-96788114-v1.service",
    guard: "horizon-224-hourly-96788114-protective-v1.service",
    timer: "horizon-224-hourly-96788114-protective-v1.timer",
    node: "/var/lib/jetstreamer/horizon224-hourly-96788114-runtime-v1/static/jetstreamer-node",
    profile_sha: match option_env!("JETSTREAMER_EPOCH224_96788114_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH224_96788114_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    last: 96_788_114,
    intermediate: &[(96_779_826, concat!(
        "historical checkpoint slot=96779826 bank_hash=6uvHxWHipKyV13ZLdu6GnECwN3Gqy5WxB5us9Ggb2RVg ",
        "accounts_hash=7PjK3mYMxgozyjXtZvBj3MUn2ESZCk7h7x5tsLqaDJTi last_blockhash=4kVAenVS19VDtuwBNtv5mkmnEVCXwZV2WiEC6zq2UqKK ",
        "capitalization=504301603713579800 transactions=28231842730 tick_height=6193908928 ",
        "complete=true writes=625 next_write_version=107302227603",
    ))],
    terminal_accounts: "DJEYMjdN61HUm1uZR5QykKCALWLRiz8Q4WjbKmsnJ2fJ",
    terminal_block: "7A8uhLcFZhPF1mtTzNXmHNVPdBdxbTEgHq9tVC4PiNzK",
    kind: "epoch224-private-retained-hourly-overlap",
    archive: "output/epoch-224-through-96788114.jet",
    ..EPOCH224
};

pub(super) const EPOCH224_96804790: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon224-hourly-96804790-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-224-hourly-96804790-v1",
    unit: "horizon-qualify-224-hourly-96804790-v1.service",
    guard: "horizon-224-hourly-96804790-protective-v1.service",
    timer: "horizon-224-hourly-96804790-protective-v1.timer",
    node: "/var/lib/jetstreamer/horizon224-hourly-96804790-runtime-v1/static/jetstreamer-node",
    profile_sha: match option_env!("JETSTREAMER_EPOCH224_96804790_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH224_96804790_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    last: 96_804_790,
    intermediate: &[
        EPOCH224_OVERLAP.intermediate[0],
        (96_788_114, concat!(
            "historical checkpoint slot=96788114 bank_hash=92n4ADFLRPxM4i67wJ3FFPYqzQqPyRwUeMVhGF4EkGvA ",
            "accounts_hash=DJEYMjdN61HUm1uZR5QykKCALWLRiz8Q4WjbKmsnJ2fJ last_blockhash=7A8uhLcFZhPF1mtTzNXmHNVPdBdxbTEgHq9tVC4PiNzK ",
            "capitalization=504301579725289983 transactions=28240233634 tick_height=6194439360 ",
            "complete=true writes=202 next_write_version=107326663577",
        )),
    ],
    terminal_accounts: "6HRYyvCjhBEGEv4ZaAjSkc9yufYv8wtwwa9mCh42CgVS",
    terminal_block: "EuwdrcWEcw2Ur2CY7MXyq9Y1om2eo4cmSHgksWEE76qF",
    archive: "output/epoch-224-through-96804790.jet",
    cap: 12 << 30,
    ..EPOCH224_OVERLAP
};

pub(super) const EPOCH224_96804790_RETRY: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon224-hourly-96804790-runtime-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-224-hourly-96804790-v2",
    unit: "horizon-qualify-224-hourly-96804790-v2.service",
    guard: "horizon-224-hourly-96804790-protective-v2.service",
    timer: "horizon-224-hourly-96804790-protective-v2.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH224_96804790_RETRY_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH224_96804790_RETRY_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    ..EPOCH224_96804790
};

pub(super) const EPOCH224_96813270: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon224-hourly-96813270-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-224-hourly-96813270-v1",
    unit: "horizon-qualify-224-hourly-96813270-v1.service",
    guard: "horizon-224-hourly-96813270-protective-v1.service",
    timer: "horizon-224-hourly-96813270-protective-v1.timer",
    node: "/var/lib/jetstreamer/horizon224-hourly-96813270-runtime-v1/static/jetstreamer-node",
    profile_sha: match option_env!("JETSTREAMER_EPOCH224_96813270_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH224_96813270_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    last: 96_813_270,
    intermediate: &[
        EPOCH224_96804790.intermediate[0],
        EPOCH224_96804790.intermediate[1],
        (96_804_790, concat!(
            "historical checkpoint slot=96804790 bank_hash=6pAJqGCGzxZNbtTcZEx9tmuwvWWD91z17GhhpKNNrFUT ",
            "accounts_hash=6HRYyvCjhBEGEv4ZaAjSkc9yufYv8wtwwa9mCh42CgVS last_blockhash=EuwdrcWEcw2Ur2CY7MXyq9Y1om2eo4cmSHgksWEE76qF ",
            "capitalization=504301531568115205 transactions=28257111038 tick_height=6195506624 ",
            "complete=true writes=635 next_write_version=107375679502",
        )),
    ],
    terminal_accounts: "EieHHdSMsBNY7aWUbV3HCbKVqCrLy9YFThMqC3deNDoo",
    terminal_block: "8CJrTzqeaoPmyfzAPUXNVQD3r9znHNASUwgscz6LGPbK",
    archive: "output/epoch-224-through-96813270.jet",
    cap: 16 << 30,
    ..EPOCH224_96804790_RETRY
};

pub(super) const EPOCH224_96821478: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon224-hourly-96821478-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-224-hourly-96821478-v1",
    unit: "horizon-qualify-224-hourly-96821478-v1.service",
    guard: "horizon-224-hourly-96821478-protective-v1.service",
    timer: "horizon-224-hourly-96821478-protective-v1.timer",
    node: "/var/lib/jetstreamer/horizon224-hourly-96821478-runtime-v1/static/jetstreamer-node",
    profile_sha: match option_env!("JETSTREAMER_EPOCH224_96821478_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH224_96821478_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    last: 96_821_478,
    intermediate: &[
        EPOCH224_96813270.intermediate[0],
        EPOCH224_96813270.intermediate[1],
        EPOCH224_96813270.intermediate[2],
        (96_813_270, concat!(
            "historical checkpoint slot=96813270 bank_hash=21hCNfgqsX2zGFeULRemKnSuQc3m1waPkt5zTw69ML3a ",
            "accounts_hash=EieHHdSMsBNY7aWUbV3HCbKVqCrLy9YFThMqC3deNDoo last_blockhash=8CJrTzqeaoPmyfzAPUXNVQD3r9znHNASUwgscz6LGPbK ",
            "capitalization=504301507070703879 transactions=28265787010 tick_height=6196049344 ",
            "complete=true writes=183 next_write_version=107400513454",
        )),
    ],
    terminal_accounts: "CxZkfAxUsbeFPif9wuQrw8XzwkEcZraQtyuxr8V2HDyT",
    terminal_block: "GvxBc2kJNbYahbtecngNXd6PiSDJQV57xMKqSHYgWgvY",
    archive: "output/epoch-224-through-96821478.jet",
    cap: 18 << 30,
    ..EPOCH224_96804790_RETRY
};

pub(super) const EPOCH230_99571829: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-retained-99571829-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-retained-99571829-v1",
    unit: "horizon-qualify-230-retained-99571829-v1.service",
    guard: "horizon-230-retained-99571829-protective-v1.service",
    timer: "horizon-230-retained-99571829-protective-v1.timer",
    node: "/var/lib/jetstreamer/horizon230-continuation-stock-10eaffb0-v1/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon-supported-228-229-target1-46b4b4a-v1/jetstreamer-historical-worker-v1-6-20",
    worker_sha: "f39140b9a9659e7c6e8207076a2d0c560a6b69df42cc92e19a421cf46c2b761c",
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99571829_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99571829_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    bootstrap: 99_556_007,
    first_record: 99_556_008,
    last: 99_571_829,
    bootstrap_accounts: "Gd6BbS8v8UG2c2HUG3fu5rk9D6JrEqE5C9oKfTSNBU7E",
    bootstrap_block: "2n7QKBWpfEmC5hNzDWdvDEco5ehJBiegu9iqRzzCVj6E",
    intermediate: &[(99_563_895, concat!(
        "historical checkpoint slot=99563895 bank_hash=DKpeSXZPaekKC4hHUaTP7YNdU2MoKogxVysyJV6SeXF2 ",
        "accounts_hash=3YGJBqeJDkfCKSjKKVYKHwyGhLm6txQbn6JFz2XxP6sm last_blockhash=DxMpGXLKgEo4SpMcrwjdBAq62wWwgG3iRGboEbh1PWNN ",
        "capitalization=505530856599085713 transactions=31051156898 tick_height=6372089344 ",
        "complete=true writes=199 next_write_version=116942115858",
    ))],
    terminal_accounts: "GjBhSoEZRKQ4iy9hV6DBe32VyojFbx6Bn8U1QgWddgob",
    terminal_block: "144ks5GJMXJTjbrVty9aDHXQkBAUjcGDAw8ELt76qsBz",
    revision: "77bdb45d4af61fc687161ec06cc0178ff79726d5",
    exit_schema: "foundation-epoch230-hourly-pid1-exit-v1",
    terminal_schema: "foundation-epoch230-hourly-terminal-v1",
    epoch: 230,
    kind: "epoch230-private-retained-99571829-window",
    admission_schema: "foundation-epoch230-focused-admission-v1",
    release_schema: "foundation-epoch230-hourly-guard-release-fit-v1",
    runtime: "solana-v1.6.20",
    archive: "work/output/epoch-230-slots-99556008-99571829.jet",
    custody_field: "bootstrap_custody",
    cap: 90 << 30,
};

pub(super) const EPOCH230_99579782: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-retained-99579782-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-retained-99579782-v1",
    unit: "horizon-qualify-230-retained-99579782-v1.service",
    guard: "horizon-230-retained-99579782-protective-v1.service",
    timer: "horizon-230-retained-99579782-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99579782_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99579782_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    last: 99_579_782,
    intermediate: &[
        EPOCH230_99571829.intermediate[0],
        (99_571_829, concat!(
            "historical checkpoint slot=99571829 bank_hash=9bwjCiLz5GRR4v2FmkH7V8APhVV3AnnzTtAWWDtTPPZT ",
            "accounts_hash=GjBhSoEZRKQ4iy9hV6DBe32VyojFbx6Bn8U1QgWddgob last_blockhash=144ks5GJMXJTjbrVty9aDHXQkBAUjcGDAw8ELt76qsBz ",
            "capitalization=505530833010562317 transactions=31059396124 tick_height=6372597120 ",
            "complete=true writes=826 next_write_version=116967935555",
        )),
    ],
    terminal_accounts: "Yfzq9vYo2W2wS7CBGMUHobzYVyacyb7T9P3xuSVPSZj",
    terminal_block: "7X8nD3iTYypFPp4techp9vJv6cV5T3iBDrzBjfmpEfwa",
    kind: "epoch230-private-retained-99579782-window",
    archive: "work/output/epoch-230-slots-99556008-99579782.jet",
    cap: 80 << 30,
    ..EPOCH230_99571829
};

pub(super) const EPOCH230_99579782_RETRY: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-retained-99579782-retry-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-retained-99579782-retry-v1",
    unit: "horizon-qualify-230-retained-99579782-retry-v1.service",
    guard: "horizon-230-retained-99579782-retry-protective-v1.service",
    timer: "horizon-230-retained-99579782-retry-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99579782_RETRY_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99579782_RETRY_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    cap: 112 << 30,
    ..EPOCH230_99579782
};

pub(super) const EPOCH230_99587581_ADJACENT: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99587581-adjacent-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99587581-split-v1",
    unit: "horizon-qualify-230-adjacent-99587581-split-v1.service",
    guard: "horizon-230-adjacent-99587581-protective-v1.service",
    timer: "horizon-230-adjacent-99587581-protective-v1.timer",
    profile_sha: "3a0daa518ed9282d0e00498ef86531eada089ea522708641b571eac9d9cbfb26",
    preflight_sha: "0da5ff45961dc62a165600b52b02776ce48564d8651b757109ea3b1d237e3899",
    bootstrap: 99_579_782,
    first_record: 99_579_783,
    last: 99_587_581,
    bootstrap_accounts: "Yfzq9vYo2W2wS7CBGMUHobzYVyacyb7T9P3xuSVPSZj",
    bootstrap_block: "7X8nD3iTYypFPp4techp9vJv6cV5T3iBDrzBjfmpEfwa",
    intermediate: &[],
    terminal_accounts: "Cg6KR3HJziCLvmxEnTaYKG2ALJV3hwg2krK743EbQVNV",
    terminal_block: "GxZcvZYEM99cnJNNPsbmDjrjnZAiiZxMP7bMWomokCEz",
    kind: "epoch230-private-adjacent-99587581-split-window",
    release_schema: "foundation-epoch230-99587581-split-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99579783-99587581.jet",
    cap: 8 << 30,
    ..EPOCH230_99579782
};

pub(super) const EPOCH230_99595323_ADJACENT: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99595323-adjacent-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99595323-split-v1",
    unit: "horizon-qualify-230-adjacent-99595323-split-v1.service",
    guard: "horizon-230-adjacent-99595323-protective-v1.service",
    timer: "horizon-230-adjacent-99595323-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99595323_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99595323_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    bootstrap: 99_587_581,
    first_record: 99_587_582,
    last: 99_595_323,
    bootstrap_accounts: "Cg6KR3HJziCLvmxEnTaYKG2ALJV3hwg2krK743EbQVNV",
    bootstrap_block: "GxZcvZYEM99cnJNNPsbmDjrjnZAiiZxMP7bMWomokCEz",
    intermediate: &[],
    terminal_accounts: "5ifFpUmCoLfG6kRXmTtWvcgZGAB9UFVRwy6h5c2r8GCJ",
    terminal_block: "Y4sScPsuoKJgTfF6AHmQ69HjA7T5E9E2ucvv5JUFp5K",
    kind: "epoch230-private-adjacent-99595323-split-window",
    release_schema: "foundation-epoch230-99595323-split-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99587582-99595323.jet",
    cap: 8 << 30,
    ..EPOCH230_99579782
};
pub(super) const EPOCH230_99603083_ADJACENT: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99603083-adjacent-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99603083-split-v1",
    unit: "horizon-qualify-230-adjacent-99603083-split-v1.service",
    guard: "horizon-230-adjacent-99603083-protective-v1.service",
    timer: "horizon-230-adjacent-99603083-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99603083_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99603083_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    bootstrap: 99_595_323,
    first_record: 99_595_324,
    last: 99_603_083,
    bootstrap_accounts: "5ifFpUmCoLfG6kRXmTtWvcgZGAB9UFVRwy6h5c2r8GCJ",
    bootstrap_block: "Y4sScPsuoKJgTfF6AHmQ69HjA7T5E9E2ucvv5JUFp5K",
    intermediate: &[],
    terminal_accounts: "CPz1S9tsXBqLBSRR7amYJ8X4z7jEh4x7Mc2PFNA49cBK",
    terminal_block: "235iqRrC5WwEXVMLqihf5ByLH8yAuesYRNTppTMHNp1B",
    kind: "epoch230-private-adjacent-99603083-split-window",
    release_schema: "foundation-epoch230-99603083-split-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99595324-99603083.jet",
    cap: 8 << 30,
    ..EPOCH230_99579782
};
pub(super) const EPOCH230_99610874_ADJACENT: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99610874-adjacent-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-split-v1",
    unit: "horizon-qualify-230-adjacent-99610874-split-v1.service",
    guard: "horizon-230-adjacent-99610874-protective-v1.service",
    timer: "horizon-230-adjacent-99610874-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    bootstrap: 99_603_083,
    first_record: 99_603_084,
    last: 99_610_874,
    bootstrap_accounts: "CPz1S9tsXBqLBSRR7amYJ8X4z7jEh4x7Mc2PFNA49cBK",
    bootstrap_block: "235iqRrC5WwEXVMLqihf5ByLH8yAuesYRNTppTMHNp1B",
    intermediate: &[],
    terminal_accounts: "ASRTXKiFvHpx9PtKwDQAZUYGtWqZTmAW1tx9YSuQqnRy",
    terminal_block: "CYtXd7y2zHp2q6srZyZvALKJ3huXvAvCN1ciEqgheTEk",
    kind: "epoch230-private-adjacent-99610874-split-window",
    release_schema: "foundation-epoch230-99610874-split-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99603084-99610874.jet",
    cap: 8 << 30,
    ..EPOCH230_99579782
};
pub(super) const EPOCH230_99610874_TRACE: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99610874-trace-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-trace-split-v1",
    unit: "horizon-qualify-230-adjacent-99610874-trace-split-v1.service",
    guard: "horizon-230-trace-99610874-protective-v1.service",
    timer: "horizon-230-trace-99610874-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_TRACE_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_TRACE_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    bootstrap: 99_603_083,
    first_record: 99_603_084,
    last: 99_610_874,
    bootstrap_accounts: "CPz1S9tsXBqLBSRR7amYJ8X4z7jEh4x7Mc2PFNA49cBK",
    bootstrap_block: "235iqRrC5WwEXVMLqihf5ByLH8yAuesYRNTppTMHNp1B",
    intermediate: &[],
    terminal_accounts: "ASRTXKiFvHpx9PtKwDQAZUYGtWqZTmAW1tx9YSuQqnRy",
    terminal_block: "CYtXd7y2zHp2q6srZyZvALKJ3huXvAvCN1ciEqgheTEk",
    kind: "epoch230-private-adjacent-99610874-trace-split-window",
    release_schema: "foundation-epoch230-99610874-split-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99603084-99610874.jet",
    cap: 3 << 30,
    ..EPOCH230_99579782
};
pub(super) const EPOCH230_99610874_REPAIR: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99610874-repair-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-repair-split-v1",
    unit: "horizon-qualify-230-adjacent-99610874-repair-split-v1.service",
    guard: "horizon-230-repair-99610874-protective-v1.service",
    timer: "horizon-230-repair-99610874-protective-v1.timer",
    node: "/var/lib/jetstreamer/horizon230-99605380-scoped-parent-deployment-v1/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon230-99605380-scoped-parent-deployment-v1/historical-worker",
    worker_sha: "d3a95668d141ede8e78f393adf6d8a924e5525ffec986df38af2709f3997dc71",
    runtime: "solana-v1.6.20-epoch230-hourly-transaction-demotion-candidate",
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_REPAIR_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_REPAIR_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    bootstrap: 99_603_083,
    first_record: 99_603_084,
    last: 99_610_874,
    bootstrap_accounts: "CPz1S9tsXBqLBSRR7amYJ8X4z7jEh4x7Mc2PFNA49cBK",
    bootstrap_block: "235iqRrC5WwEXVMLqihf5ByLH8yAuesYRNTppTMHNp1B",
    intermediate: &[],
    terminal_accounts: "ASRTXKiFvHpx9PtKwDQAZUYGtWqZTmAW1tx9YSuQqnRy",
    terminal_block: "CYtXd7y2zHp2q6srZyZvALKJ3huXvAvCN1ciEqgheTEk",
    kind: "epoch230-private-adjacent-99610874-repair-split-window",
    release_schema: "foundation-epoch230-99610874-split-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99603084-99610874.jet",
    cap: 3 << 30,
    ..EPOCH230_99579782
};
pub(super) const EPOCH230_99610874_COLD_CURSOR_RETRY: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99610874-cold-cursor-retry-runtime-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-cold-cursor-retry-split-v2",
    unit: "horizon-qualify-230-adjacent-99610874-cold-cursor-retry-split-v2.service",
    guard: "horizon-230-cold-cursor-retry-99610874-protective-v2.service",
    timer: "horizon-230-cold-cursor-retry-99610874-protective-v2.timer",
    node: "/var/lib/jetstreamer/horizon230-99605380-cold-cursor-distinct-parent-deployment-v3/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon230-99605380-scoped-parent-deployment-v1/historical-worker",
    worker_sha: "d3a95668d141ede8e78f393adf6d8a924e5525ffec986df38af2709f3997dc71",
    runtime: "solana-v1.6.20-epoch230-hourly-transaction-demotion-candidate",
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_COLD_CURSOR_RETRY_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_COLD_CURSOR_RETRY_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    bootstrap: 99_603_083,
    first_record: 99_603_084,
    last: 99_610_874,
    bootstrap_accounts: "CPz1S9tsXBqLBSRR7amYJ8X4z7jEh4x7Mc2PFNA49cBK",
    bootstrap_block: "235iqRrC5WwEXVMLqihf5ByLH8yAuesYRNTppTMHNp1B",
    intermediate: &[],
    terminal_accounts: "ASRTXKiFvHpx9PtKwDQAZUYGtWqZTmAW1tx9YSuQqnRy",
    terminal_block: "CYtXd7y2zHp2q6srZyZvALKJ3huXvAvCN1ciEqgheTEk",
    kind: "epoch230-private-adjacent-99610874-cold-cursor-retry-split-window",
    release_schema: "foundation-epoch230-99610874-split-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99603084-99610874.jet",
    cap: 3 << 30,
    ..EPOCH230_99579782
};

pub(super) const EPOCH230_99610874_SCRATCH_RETRY: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99610874-scratch-retry-runtime-v3",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-scratch-retry-split-v3",
    unit: "horizon-qualify-230-adjacent-99610874-scratch-retry-split-v3.service",
    guard: "horizon-230-scratch-retry-99610874-protective-v3.service",
    timer: "horizon-230-scratch-retry-99610874-protective-v3.timer",
    node: "/var/lib/jetstreamer/horizon230-99605380-scratch-retry-parent-deployment-v3/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon230-99605380-scoped-parent-deployment-v1/historical-worker",
    worker_sha: "d3a95668d141ede8e78f393adf6d8a924e5525ffec986df38af2709f3997dc71",
    runtime: "solana-v1.6.20-epoch230-hourly-transaction-demotion-candidate",
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_SCRATCH_RETRY_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_SCRATCH_RETRY_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    bootstrap: 99_603_083,
    first_record: 99_603_084,
    last: 99_610_874,
    bootstrap_accounts: "CPz1S9tsXBqLBSRR7amYJ8X4z7jEh4x7Mc2PFNA49cBK",
    bootstrap_block: "235iqRrC5WwEXVMLqihf5ByLH8yAuesYRNTppTMHNp1B",
    intermediate: &[],
    terminal_accounts: "ASRTXKiFvHpx9PtKwDQAZUYGtWqZTmAW1tx9YSuQqnRy",
    terminal_block: "CYtXd7y2zHp2q6srZyZvALKJ3huXvAvCN1ciEqgheTEk",
    kind: "epoch230-private-adjacent-99610874-scratch-retry-split-window",
    release_schema: "foundation-epoch230-99610874-split-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99603084-99610874.jet",
    cap: 3 << 30,
    ..EPOCH230_99579782
};


pub(super) const EPOCH230_99610874_SCRATCH_RETRY_V4: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99610874-scratch-retry-runtime-v4",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-scratch-retry-split-v4",
    unit: "horizon-qualify-230-adjacent-99610874-scratch-retry-split-v4.service",
    guard: "horizon-230-scratch-retry-99610874-protective-v4.service",
    timer: "horizon-230-scratch-retry-99610874-protective-v4.timer",
    node: "/var/lib/jetstreamer/horizon230-99605380-scratch-retry-parent-deployment-v4/jetstreamer-node",
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_SCRATCH_RETRY_V4_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99610874_SCRATCH_RETRY_V4_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    kind: "epoch230-private-adjacent-99610874-scratch-retry-v4-split-window",
    cap: 4 << 30,
    ..EPOCH230_99610874_SCRATCH_RETRY
};

pub(super) const EPOCH230_99618434_RETAINED: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99618434-retained-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-retained-99618434-split-v1",
    unit: "horizon-qualify-230-retained-99618434-split-v1.service",
    guard: "horizon-230-retained-99618434-protective-v1.service",
    timer: "horizon-230-retained-99618434-protective-v1.timer",
    node: "/var/lib/jetstreamer/horizon230-99618434-retained-parent-deployment-v1/jetstreamer-node",
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99618434_RETAINED_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99618434_RETAINED_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    kind: "epoch230-private-retained-99618434-split-window",
    worker: "/var/lib/jetstreamer/horizon230-99618434-retained-worker-deployment-v1/jetstreamer-historical-worker-v1-6-20",
    worker_sha: "49ddd332a960b1d6c9a3a90bca6d85491cb97ca3e9b0fa43bd3f021bb704b9cd",
    intermediate: &[(99_610_874, concat!(
        "historical checkpoint slot=99610874 bank_hash=BA5xFcvwi2TPgCH92eakMDhvCArJH9xooxVmjyL2EANV ",
        "accounts_hash=ASRTXKiFvHpx9PtKwDQAZUYGtWqZTmAW1tx9YSuQqnRy ",
        "last_blockhash=CYtXd7y2zHp2q6srZyZvALKJ3huXvAvCN1ciEqgheTEk capitalization=505530716713996588 ",
        "transactions=31099657284 tick_height=6375096000 complete=true writes=1127 next_write_version=117115737999",
    ))],
    cap: 8 << 30,
    last: 99_618_434,
    terminal_accounts: "3z9619fVGXtnBmKq9zzLysu9XBJ22vs1wD1WogjrkXoE",
    terminal_block: "348fa31Rr4pkVSpmGcD12dmAc86okxToZVtf8VTCwUaK",
    release_schema: "foundation-epoch230-99618434-split-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99603084-99618434.jet",
    ..EPOCH230_99610874_SCRATCH_RETRY
};

pub(super) const EPOCH230_99625903_RETAINED: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99625903-retained-runtime-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-retained-99625903-split-v1",
    unit: "horizon-qualify-230-retained-99625903-split-v1.service",
    guard: "horizon-230-retained-99625903-protective-v1.service",
    timer: "horizon-230-retained-99625903-protective-v1.timer",
    node: "/var/lib/jetstreamer/horizon230-99625903-retained-parent-deployment-v1/jetstreamer-node",
    profile_sha: match option_env!("JETSTREAMER_EPOCH230_99625903_RETAINED_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH230_99625903_RETAINED_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    kind: "epoch230-private-retained-99625903-split-window",
    worker: "/var/lib/jetstreamer/horizon230-99625903-retained-worker-deployment-v1/jetstreamer-historical-worker-v1-6-20",
    worker_sha: "403b9c93c6c6876e8b8987b1ec20b65ee106eb46b9403f007d104243d70b25fd",
    intermediate: &[(99_610_874, concat!(
        "historical checkpoint slot=99610874 bank_hash=BA5xFcvwi2TPgCH92eakMDhvCArJH9xooxVmjyL2EANV ",
        "accounts_hash=ASRTXKiFvHpx9PtKwDQAZUYGtWqZTmAW1tx9YSuQqnRy ",
        "last_blockhash=CYtXd7y2zHp2q6srZyZvALKJ3huXvAvCN1ciEqgheTEk capitalization=505530716713996588 ",
        "transactions=31099657284 tick_height=6375096000 complete=true writes=1127 next_write_version=117115737999",
    )), (99_618_434, concat!(
        "historical checkpoint slot=99618434 bank_hash=46JqSvZ1zKYJAJw7qLfvuvT476NuiAc1yZBxFMzRhwqx ",
        "accounts_hash=3z9619fVGXtnBmKq9zzLysu9XBJ22vs1wD1WogjrkXoE ",
        "last_blockhash=348fa31Rr4pkVSpmGcD12dmAc86okxToZVtf8VTCwUaK capitalization=505530695463336110 ",
        "transactions=31106990963 tick_height=6375579840 complete=true writes=237 next_write_version=117139817675",
    ))],
    cap: 10 << 30,
    last: 99_625_903,
    terminal_accounts: "HXpSNzruxMvZxH5N7Khn9f9GSTUAq6oFiMEefJgvAs2N",
    terminal_block: "EuU3rE9iRT3q4DLiwXDDXYSDVLx2zXVDJTbR7wbksLo7",
    release_schema: "foundation-epoch230-99625903-split-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99603084-99625903.jet",
    ..EPOCH230_99610874_SCRATCH_RETRY
};

const EPOCH230_DISK_PROFILE: &str =
    "/var/lib/jetstreamer/horizon230-99633916-disk-preparation-v1/runtime-profile.json";
const EPOCH230_DISK_PREFLIGHT: &str =
    "/var/lib/jetstreamer/horizon230-99633916-disk-exact-namespace-fixture-v1/verified-drain.json";

pub(super) const EPOCH230_99633916_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99633916-disk-production-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-retained-99633916-split-v1",
    unit: "horizon-qualify-230-retained-99633916-disk-v1.service",
    guard: "horizon-230-retained-99633916-disk-protective-v1.service",
    timer: "horizon-230-retained-99633916-disk-protective-v1.timer",
    kind: "epoch230-private-retained-99633916-disk-window",
    node: "/var/lib/jetstreamer/horizon230-99633916-retained-namespace-fixture-v1/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon230-99633916-retained-namespace-fixture-v1/jetstreamer-historical-worker-v1-6-20",
    worker_sha: "b2d30cfbbddfdddd1903fdeb8efb3c94491fa10fa87a0a467a750e126dab9147",
    profile_sha: "73d67a29327c050bb1f98d06af6e62dcf2300c4d8985167c7a15d67b18d24b93",
    preflight_sha: "9439ebcb05ad9edd31c57223d14e2e273bf796dc483c0b9c9f4f236e6d73d6d0",
    intermediate: &[
        EPOCH230_99625903_RETAINED.intermediate[0],
        EPOCH230_99625903_RETAINED.intermediate[1],
        (99_625_903, concat!(
            "historical checkpoint slot=99625903 bank_hash=5XEWn2kzsbk2AvMPwmh23ix7kJLZ8EXftyjoHLX5rrv2 ",
            "accounts_hash=HXpSNzruxMvZxH5N7Khn9f9GSTUAq6oFiMEefJgvAs2N ",
            "last_blockhash=EuU3rE9iRT3q4DLiwXDDXYSDVLx2zXVDJTbR7wbksLo7 capitalization=505530673049507919 ",
            "transactions=31114797643 tick_height=6376057856 complete=true writes=257 next_write_version=117164921427",
        )),
    ],
    cap: 464 << 30,
    last: 99_633_916,
    terminal_accounts: "8NFJpEqj2JyfjuUj94KheJgL7vHunVEX6KhZezF38p3F",
    terminal_block: "2YD7KLvR792VeJpkxhcLrjnNFViYkGgT212RYmaE74Fe",
    revision: "afbb84baaf053dfd77fc5b54ac9cc7cf34fd8eec",
    release_schema: "foundation-epoch230-99633916-disk-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99603084-99633916.jet",
    ..EPOCH230_99625903_RETAINED
};

pub(super) const EPOCH230_99641735_CORRECTED: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99641735-corrected-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-99641735-demotion-disk-v1",
    unit: "horizon-qualify-230-99641735-corrected-disk-v1.service",
    guard: "horizon-230-99641735-corrected-disk-protective-v1.service",
    timer: "horizon-230-99641735-corrected-disk-protective-v1.timer",
    kind: "epoch266-private-115121901-recorder-disk-window",
    node: "/var/lib/jetstreamer/horizon230-99641735-corrected-workerless-dec10-v1/node",
    worker: "/var/lib/jetstreamer/horizon230-99641735-corrected-workerless-dec10-v1/worker",
    worker_sha: "cf40f86ce315a1a0731382669e02efbf9050a399478522985f70a4144c86cc5c",
    profile_sha: "56d837fd85d8d78534b98e821f90ad3e2eca74d83bc5067b84988d2749c6d4d3",
    preflight_sha: "4cab9f39ddd7187f49208b69ae7f2a5f0491e8ba96968b699d682305c1bd468e",
    runtime: "solana-v1.6.20-epoch230-hourly-99641735-candidate",
    exit_schema: "foundation-epoch230-99641735-corrected-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch230-99641735-corrected-disk-terminal-v1",
    admission_schema: "foundation-epoch230-99641735-corrected-disk-admission-v1",
    release_schema: "foundation-epoch230-99641735-corrected-disk-guard-release-fit-v1",
    custody_field: "bootstrap_custody",
    cap: 256 << 30,
    ..EPOCH230_99641735_STOCK_DISK
};

pub(super) const EPOCH264_114149276_RETRY_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114149276-retained-disk-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v2",
    unit: "horizon-qualify-264-114149276-retained-disk-v2.service",
    guard: "horizon-264-114149276-retained-disk-protective-v2.service",
    timer: "horizon-264-114149276-retained-disk-protective-v2.timer",
    kind: "epoch264-private-114149276-retained-retry-disk-window",
    profile_sha: "0909d478ea35249444246ed260570b73df59828469b2489eadb52d7e666fcfba",
    preflight_sha: "d1b2ccf64535fef5320bc150f566399bc901033b3afa8171143dd52d110b2a01",
    bootstrap: 114_128_536,
    first_record: 114_128_537,
    last: 114_149_276,
    bootstrap_accounts: EPOCH264_114128536_STANDALONE_DISK.terminal_accounts,
    bootstrap_block: EPOCH264_114128536_STANDALONE_DISK.terminal_block,
    terminal_accounts: "3YMXU9ESaBYJUNSfbNv22h4dycNrFi3uV1uELpBs13bD",
    terminal_block: "E9xUvXjrDE78Xuf55fXHoAVqKkbwSfCcTMXddKtd9A2Q",
    admission_schema: "foundation-epoch264-focused-admission-v1",
    exit_schema: "foundation-epoch264-114149276-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch264-114149276-retained-disk-terminal-v2",
    release_schema: "foundation-epoch264-114149276-disk-guard-release-fit-v1",
    archive: "output/epoch-264-slots-114128537-114149276.jet",
    custody_field: "bootstrap_custody",
    cap: 484 << 30,
    intermediate: &[EPOCH264_114141852_RETAINED_DISK.intermediate[0], (114_141_852, "historical checkpoint slot=114141852 bank_hash=7vZWCjD8yNohrrz171wUYKqWdAZM15CuCQoFPm7R2VFy accounts_hash=LacY7qRov96jHS8ztPiskqJrq8AvTc7qzww83VpEHrd last_blockhash=A9crjHUQ842Aw4P6vVszhxtE6hUwZJdRVM7fejiGKkgM capitalization=512421727871223237 transactions=48728738912 tick_height=7305078592 complete=true writes=1576 next_write_version=183010474163")],
    ..EPOCH264_114141852_RETAINED_DISK
};
pub(super) const EPOCH264_114149276_STARTUP3_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114149276-retained-disk-v3",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v3",
    unit: "horizon-qualify-264-114149276-retained-disk-v3.service",
    guard: "horizon-264-114149276-retained-disk-protective-v3.service",
    timer: "horizon-264-114149276-retained-disk-protective-v3.timer",
    kind: "epoch264-private-114149276-retained-startup3-disk-window",
    profile_sha: "c98249c84aa6236bf4b110cc06f5cb0f5a91fece1c5ca899480301204b3df7d8",
    preflight_sha: "bcd6948c78c7f43da43de6c28e531cb27630b683c45a7ceadb88154f8ba1372c",
    bootstrap: 114_128_536,
    first_record: 114_128_537,
    last: 114_149_276,
    bootstrap_accounts: EPOCH264_114128536_STANDALONE_DISK.terminal_accounts,
    bootstrap_block: EPOCH264_114128536_STANDALONE_DISK.terminal_block,
    terminal_accounts: "3YMXU9ESaBYJUNSfbNv22h4dycNrFi3uV1uELpBs13bD",
    terminal_block: "E9xUvXjrDE78Xuf55fXHoAVqKkbwSfCcTMXddKtd9A2Q",
    admission_schema: "foundation-epoch264-focused-admission-v1",
    exit_schema: "foundation-epoch264-114149276-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch264-114149276-retained-disk-terminal-v3",
    release_schema: "foundation-epoch264-114149276-disk-guard-release-fit-v1",
    archive: "output/epoch-264-slots-114128537-114149276.jet",
    custody_field: "bootstrap_custody",
    cap: 484 << 30,
    intermediate: &[EPOCH264_114141852_RETAINED_DISK.intermediate[0], (114_141_852, "historical checkpoint slot=114141852 bank_hash=7vZWCjD8yNohrrz171wUYKqWdAZM15CuCQoFPm7R2VFy accounts_hash=LacY7qRov96jHS8ztPiskqJrq8AvTc7qzww83VpEHrd last_blockhash=A9crjHUQ842Aw4P6vVszhxtE6hUwZJdRVM7fejiGKkgM capitalization=512421727871223237 transactions=48728738912 tick_height=7305078592 complete=true writes=1576 next_write_version=183010474163")],
    ..EPOCH264_114141852_RETAINED_DISK
};
pub(super) const EPOCH264_114156709_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114156709-retained-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114156709-retained-v1",
    unit: "horizon-qualify-264-114156709-retained-disk-v1.service",
    guard: "horizon-264-114156709-retained-disk-protective-v1.service",
    timer: "horizon-264-114156709-retained-disk-protective-v1.timer",
    kind: "epoch264-private-114156709-retained-disk-window",
    profile_sha: "32181df1e7e5ede8e8734421e221769acbe049bff10d9e5fec01b56ae09ba8e0",
    preflight_sha: "98c0e8d83820885bc3bb997390318ccb876c9868188f60044af2b104640a7bfc",
    bootstrap: 114_128_536,
    first_record: 114_128_537,
    last: 114_156_709,
    bootstrap_accounts: EPOCH264_114128536_STANDALONE_DISK.terminal_accounts,
    bootstrap_block: EPOCH264_114128536_STANDALONE_DISK.terminal_block,
    terminal_accounts: "9HjkCAtLR4K8Qt6fdsuPCeHvusa1nfBm9vMb6HNVa35B",
    terminal_block: "GcpAUFdRDDrsSrtuAR3iAvReQv9yD9fswMzHrBD8aUNp",
    admission_schema: "foundation-epoch264-focused-admission-v1",
    exit_schema: "foundation-epoch264-114156709-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch264-114156709-retained-disk-terminal-v1",
    release_schema: "foundation-epoch264-114156709-disk-guard-release-fit-v1",
    archive: "output/epoch-264-slots-114128537-114156709.jet",
    custody_field: "bootstrap_custody",
    cap: 704 << 30,
    intermediate: &[EPOCH264_114149276_STARTUP3_RETAINED_DISK.intermediate[0], EPOCH264_114149276_STARTUP3_RETAINED_DISK.intermediate[1], (114_149_276, "historical checkpoint slot=114149276 bank_hash=2fsJ84fxgtMyj7mmVrxFkFiYNiPubZL8sYsehcxFrkTo accounts_hash=3YMXU9ESaBYJUNSfbNv22h4dycNrFi3uV1uELpBs13bD last_blockhash=E9xUvXjrDE78Xuf55fXHoAVqKkbwSfCcTMXddKtd9A2Q capitalization=512421695646171724 transactions=48739594875 tick_height=7305553728 complete=true writes=1587 next_write_version=183047151723")],
    ..EPOCH264_114149276_STARTUP3_RETAINED_DISK
};
pub(super) const EPOCH264_114149276_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114149276-retained-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v1",
    unit: "horizon-qualify-264-114149276-retained-disk-v1.service",
    guard: "horizon-264-114149276-retained-disk-protective-v1.service",
    timer: "horizon-264-114149276-retained-disk-protective-v1.timer",
    kind: "epoch264-private-114149276-retained-disk-window",
    profile_sha: "fb287351cd7d5f401b826590ec6aec716c0db286384ef7451cd99eb0cf1a8bfc",
    preflight_sha: "c0cb6054a82de08a7b38d31af9c98410e10994f6662a8bef64b140fdf14927b2",
    bootstrap: 114_128_536,
    first_record: 114_128_537,
    last: 114_149_276,
    bootstrap_accounts: EPOCH264_114128536_STANDALONE_DISK.terminal_accounts,
    bootstrap_block: EPOCH264_114128536_STANDALONE_DISK.terminal_block,
    terminal_accounts: "3YMXU9ESaBYJUNSfbNv22h4dycNrFi3uV1uELpBs13bD",
    terminal_block: "E9xUvXjrDE78Xuf55fXHoAVqKkbwSfCcTMXddKtd9A2Q",
    admission_schema: "foundation-epoch264-focused-admission-v1",
    exit_schema: "foundation-epoch264-114149276-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch264-114149276-retained-disk-terminal-v1",
    release_schema: "foundation-epoch264-114149276-disk-guard-release-fit-v1",
    archive: "output/epoch-264-slots-114128537-114149276.jet",
    custody_field: "bootstrap_custody",
    cap: 384 << 30,
    intermediate: &[EPOCH264_114141852_RETAINED_DISK.intermediate[0], (114_141_852, "historical checkpoint slot=114141852 bank_hash=7vZWCjD8yNohrrz171wUYKqWdAZM15CuCQoFPm7R2VFy accounts_hash=LacY7qRov96jHS8ztPiskqJrq8AvTc7qzww83VpEHrd last_blockhash=A9crjHUQ842Aw4P6vVszhxtE6hUwZJdRVM7fejiGKkgM capitalization=512421727871223237 transactions=48728738912 tick_height=7305078592 complete=true writes=1576 next_write_version=183010474163")],
    ..EPOCH264_114141852_RETAINED_DISK
};
pub(super) const EPOCH264_114141852_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114141852-retained-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114141852-retained-v1",
    unit: "horizon-qualify-264-114141852-retained-disk-v1.service",
    guard: "horizon-264-114141852-retained-disk-protective-v1.service",
    timer: "horizon-264-114141852-retained-disk-protective-v1.timer",
    kind: "epoch264-private-114141852-retained-disk-window",
    profile_sha: "7070a6f9de0d6177fc30bd5d4078e6e0506f7e5d2759a7681b367d92290383f8",
    preflight_sha: "8e241bf714c3f35ff616d062bb1015053e7b9a4a78bc5389df9fd97c34597cb3",
    bootstrap: 114_128_536,
    first_record: 114_128_537,
    last: 114_141_852,
    bootstrap_accounts: EPOCH264_114128536_STANDALONE_DISK.terminal_accounts,
    bootstrap_block: EPOCH264_114128536_STANDALONE_DISK.terminal_block,
    terminal_accounts: "LacY7qRov96jHS8ztPiskqJrq8AvTc7qzww83VpEHrd",
    terminal_block: "A9crjHUQ842Aw4P6vVszhxtE6hUwZJdRVM7fejiGKkgM",
    admission_schema: "foundation-epoch264-focused-admission-v1",
    exit_schema: "foundation-epoch264-114141852-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch264-114141852-retained-disk-terminal-v1",
    release_schema: "foundation-epoch264-114141852-disk-guard-release-fit-v1",
    archive: "output/epoch-264-slots-114128537-114141852.jet",
    custody_field: "bootstrap_custody",
    cap: 384 << 30,
    intermediate: &[(114_135_306, "historical checkpoint slot=114135306 bank_hash=Ebn8gQP68o8Y8pWzSi8yJZ5Ty1HC8VbgVDkibzqGcfa6 accounts_hash=3tqEN2Quk6piSnbj3fdYbr5eMb6RziP5ghp27gy9qHHi last_blockhash=3c8GE9nYzyGf825MSDvTwSJsghvnUUThRFrL6ywFRqCc capitalization=512421756803099552 transactions=48718848124 tick_height=7304659648 complete=true writes=1533 next_write_version=182977348015")],
    ..EPOCH264_114135306_STANDALONE_DISK
};
pub(super) const EPOCH264_114135306_STANDALONE_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114135306-standalone-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114135306-standalone-v1",
    unit: "horizon-qualify-264-114135306-standalone-disk-v1.service",
    guard: "horizon-264-114135306-standalone-disk-protective-v1.service",
    timer: "horizon-264-114135306-standalone-disk-protective-v1.timer",
    kind: "epoch264-private-114135306-standalone-disk-window",
    profile_sha: "3b8a33c0a6dd82891b8951b3fd93be19e4414813eacc102307bd859051884ba5",
    preflight_sha: "fdfbe9fa10ae2b79f0edaf5be7f4c5d7a834b0a55ad902d1ff8aeafba1fcf3d5",
    bootstrap: 114_128_536,
    first_record: 114_128_537,
    last: 114_135_306,
    bootstrap_accounts: EPOCH264_114128536_STANDALONE_DISK.terminal_accounts,
    bootstrap_block: EPOCH264_114128536_STANDALONE_DISK.terminal_block,
    terminal_accounts: "3tqEN2Quk6piSnbj3fdYbr5eMb6RziP5ghp27gy9qHHi",
    terminal_block: "3c8GE9nYzyGf825MSDvTwSJsghvnUUThRFrL6ywFRqCc",
    admission_schema: "foundation-epoch264-focused-admission-v1",
    exit_schema: "foundation-epoch264-114135306-standalone-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch264-114135306-standalone-disk-terminal-v1",
    release_schema: "foundation-epoch264-114135306-disk-guard-release-fit-v1",
    archive: "output/epoch-264-slots-114128537-114135306.jet",
    custody_field: "bootstrap_custody",
    cap: 384 << 30,
    ..EPOCH264_114128536_STANDALONE_DISK
};

pub(super) const EPOCH264_114128536_STANDALONE_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114128536-standalone-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114128536-standalone-v1",
    unit: "horizon-qualify-264-114128536-standalone-disk-v1.service",
    guard: "horizon-264-114128536-standalone-disk-protective-v1.service",
    timer: "horizon-264-114128536-standalone-disk-protective-v1.timer",
    kind: "epoch264-private-114128536-standalone-disk-window",
    profile_sha: "4a6f83dd39037a42af0e0103ebc6f5466a8b610d7941d2d87aaf4b57e16ad79f",
    preflight_sha: "803bc755bb85d9e24fece3cd843f77b3244c30d4afd721b9f8101cec1b6c6af5",
    bootstrap: 114_121_424,
    first_record: 114_121_425,
    last: 114_128_536,
    bootstrap_accounts: EPOCH264_114121424_STANDALONE_DISK.terminal_accounts,
    bootstrap_block: EPOCH264_114121424_STANDALONE_DISK.terminal_block,
    terminal_accounts: "8RAsqGL6Z5sW26dJebY1BCNGswogb6wGt4eDxZm3Xfh2",
    terminal_block: "77UZQxn3VSBPdcsfPmhML15PjotZcWx9KJzF6w5eMuxG",
    admission_schema: "foundation-epoch264-focused-admission-v1",
    exit_schema: "foundation-epoch264-114128536-standalone-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch264-114128536-standalone-disk-terminal-v1",
    release_schema: "foundation-epoch264-114128536-disk-guard-release-fit-v1",
    archive: "output/epoch-264-slots-114121425-114128536.jet",
    custody_field: "bootstrap_custody",
    cap: 384 << 30,
    ..EPOCH264_114121424_STANDALONE_DISK
};

pub(super) const EPOCH264_114121424_STANDALONE_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114121424-standalone-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114121424-standalone-v1",
    unit: "horizon-qualify-264-114121424-standalone-disk-v1.service",
    guard: "horizon-264-114121424-standalone-disk-protective-v1.service",
    timer: "horizon-264-114121424-standalone-disk-protective-v1.timer",
    kind: "epoch264-private-114121424-standalone-disk-window",
    profile_sha: "b7d2b8355bfa3c673fa2d2d01b95b9d05514726d4d3a44d5bce58b98bbcd2854",
    preflight_sha: "4f1ddf34675c2836c609d04fdb17773ce7a483b07324b4c5c9dd1436b0a6bc78",
    bootstrap: 114_114_098,
    first_record: 114_114_099,
    last: 114_121_424,
    bootstrap_accounts: EPOCH264_114114098_RETRY_DISK.terminal_accounts,
    bootstrap_block: EPOCH264_114114098_RETRY_DISK.terminal_block,
    terminal_accounts: "AdESgWHHRTsCUR4XRXgBikx2EKdB5Y2e4fndizskxksK",
    terminal_block: "AJ4FKuD8tyze7qrPKiCNoxnnZ314LV7GWLVZFZLQgvDm",
    admission_schema: "foundation-epoch264-focused-admission-v1",
    exit_schema: "foundation-epoch264-114121424-standalone-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch264-114121424-standalone-disk-terminal-v1",
    release_schema: "foundation-epoch264-114121424-disk-guard-release-fit-v1",
    archive: "output/epoch-264-slots-114114099-114121424.jet",
    custody_field: "bootstrap_custody",
    cap: 384 << 30,
    ..EPOCH264_114114098_RETRY_DISK
};

pub(super) const EPOCH212_91664048_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon212-91664048-retained-disk-dec11-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-91664048-retained-v1",
    unit: "horizon-qualify-212-91664048-retained-disk-v1.service",
    guard: "horizon-212-91664048-retained-disk-protective-v1.service",
    timer: "horizon-212-91664048-retained-disk-protective-v1.timer",
    kind: "epoch212-private-91664048-retained-disk-window",
    profile_sha: "833e4d5dd584adae89c8f59811a2e4acc50709978a3309bddf95dae8aacf7ce8",
    preflight_sha: "cd5747bd7a7f13cb30c40c975886e5c0440658e0756ae812527eba759ad0986b",
    bootstrap: 91_635_541,
    first_record: 91_635_542,
    last: 91_664_048,
    bootstrap_accounts: "FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4",
    bootstrap_block: "J1ENJgBHz2eMXYZYJ2ugBTvFNdZpNtEsXJSqJNr4m1Js",
    terminal_accounts: "HeDnUEcZAnJR5GiSRyTgv42TE2fdPWiRVoC4HHUCamuz",
    terminal_block: "6Di3Q9EuiMQd7cr1DGqPf67UdHWSbRQ7poYw3kvd6opH",
    admission_schema: "foundation-epoch212-focused-admission-v1",
    exit_schema: "foundation-epoch212-91664048-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch212-91664048-retained-disk-terminal-v1",
    release_schema: "foundation-epoch212-91664048-disk-guard-release-fit-v1",
    archive: "output/epoch-212-slots-91635542-91664048.jet",
    custody_field: "bootstrap_custody",
    cap: 320 << 30,
    node: "/var/lib/jetstreamer/horizon212-91664048-workerless-dec11-v1/node",
    intermediate: &[
        EPOCH212_91656907_RETAINED_DISK.intermediate[0],
        EPOCH212_91656907_RETAINED_DISK.intermediate[1],
        (91_656_907, concat!(
            "historical checkpoint slot=91656907 bank_hash=2VjY7XgfZ5MptSmJL5tS7bDo5NipmiWtKpwkq7JoJeEr ",
            "accounts_hash=7E1tXvqcRziVUJ7RkodBHPgTvxkHg8AJkMjYBmJwp3RN last_blockhash=3scJNdSk68LAF1X3KRbKSGGTrPpt8CXuyFgjRDSjCUdc ",
            "capitalization=501828399796563486 transactions=24002237065 tick_height=5866042112 ",
            "complete=true writes=607 next_write_version=92071525255",
        )),
    ],
    ..EPOCH212
};
pub(super) const EPOCH212_91685157_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon212-91685157-retained-disk-dec12-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-91685157-retained-v1",
    unit: "horizon-qualify-212-91685157-retained-disk-v1.service",
    guard: "horizon-212-91685157-retained-disk-protective-v1.service",
    timer: "horizon-212-91685157-retained-disk-protective-v1.timer",
    kind: "epoch212-private-91685157-retained-disk-window",
    profile_sha: "489de47930ed288d2515d1e8b64cc32756f94ca35a54f361dbba330ebc475e40",
    preflight_sha: "13de8a6e226fd44e356589c4880050cebc51ea7a0e12f04db371ad659edcb27d",
    bootstrap: 91_635_541,
    first_record: 91_635_542,
    last: 91_685_157,
    bootstrap_accounts: "FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4",
    bootstrap_block: "J1ENJgBHz2eMXYZYJ2ugBTvFNdZpNtEsXJSqJNr4m1Js",
    terminal_accounts: "GcoNPvZGV2UMG4zxrNKpk2Ne6rgXmYjYZ7QVewGMDKVG",
    terminal_block: "5ShUefjqEzrQchwCqT4f5Lp9ZP642EuSV93YdPWrdMaS",
    admission_schema: "foundation-epoch212-focused-admission-v1",
    exit_schema: "foundation-epoch212-91685157-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch212-91685157-retained-disk-terminal-v1",
    release_schema: "foundation-epoch212-91685157-disk-guard-release-fit-v1",
    archive: "output/epoch-212-slots-91635542-91685157.jet",
    custody_field: "bootstrap_custody",
    cap: 160 << 30,
    node: "/var/lib/jetstreamer/horizon212-91685157-workerless-joint-dec12-v1/node",
    intermediate: &[
        EPOCH212_91677935_RETAINED_DISK.intermediate[0],
        EPOCH212_91677935_RETAINED_DISK.intermediate[1],
        EPOCH212_91677935_RETAINED_DISK.intermediate[2],
        EPOCH212_91677935_RETAINED_DISK.intermediate[3],
        EPOCH212_91677935_RETAINED_DISK.intermediate[4],
        (91_677_935, "historical checkpoint slot=91677935 bank_hash=AV35hFRKf9nJYJ2s3gFYyPSinxNwhnoojMsxjHQVNKum accounts_hash=3cpU6paXhwpZjMGAJY4xhqCMrAimgxDa3Csn34uFtZBe last_blockhash=7g8r7adSscK8sCLKHQRGqgmyxsz9ScJs8Adq8exfS65B capitalization=501828356966834471 transactions=24017276722 tick_height=5867387904 complete=true writes=591 next_write_version=92118811955"),
    ],
    ..EPOCH212
};
pub(super) const EPOCH212_91692166_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon212-91692166-retained-disk-dec13-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-91692166-retained-v1",
    unit: "horizon-qualify-212-91692166-retained-disk-v1.service",
    guard: "horizon-212-91692166-retained-disk-protective-v1.service",
    timer: "horizon-212-91692166-retained-disk-protective-v1.timer",
    kind: "epoch212-private-91692166-retained-disk-window",
    profile_sha: "4d09c3bbb8f2334102dcdcf4930365d0372f80d1b042707178f0740b949301f8",
    preflight_sha: "58037abbb1d3b7261ab9ee843c27ff8221b4fec96ac763dde013467503d17d61",
    bootstrap: 91_635_541,
    first_record: 91_635_542,
    last: 91_692_166,
    bootstrap_accounts: "FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4",
    bootstrap_block: "J1ENJgBHz2eMXYZYJ2ugBTvFNdZpNtEsXJSqJNr4m1Js",
    terminal_accounts: "5FXBLFkMpTiTTJjDhZxsd2prANdjUbWPkiq9D2x2Jy2t",
    terminal_block: "61dUtY75QELp8WJ9kGZ6kmu5PvEQyv1ChjN5hCWX931d",
    admission_schema: "foundation-epoch212-focused-admission-v1",
    exit_schema: "foundation-epoch212-91692166-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch212-91692166-retained-disk-terminal-v1",
    release_schema: "foundation-epoch212-91692166-disk-guard-release-fit-v1",
    archive: "output/epoch-212-slots-91635542-91692166.jet",
    custody_field: "bootstrap_custody",
    cap: 160 << 30,
    node: "/var/lib/jetstreamer/horizon212-91692166-workerless-joint-dec13-v1/node",
    intermediate: &[
        EPOCH212_91685157_RETAINED_DISK.intermediate[0],
        EPOCH212_91685157_RETAINED_DISK.intermediate[1],
        EPOCH212_91685157_RETAINED_DISK.intermediate[2],
        EPOCH212_91685157_RETAINED_DISK.intermediate[3],
        EPOCH212_91685157_RETAINED_DISK.intermediate[4],
        EPOCH212_91685157_RETAINED_DISK.intermediate[5],
        (91_685_157, "historical checkpoint slot=91685157 bank_hash=sAPQnUjyMThLt43kbpFJQHD9V5dRKTFQFTGYbvLCnWa accounts_hash=GcoNPvZGV2UMG4zxrNKpk2Ne6rgXmYjYZ7QVewGMDKVG last_blockhash=5ShUefjqEzrQchwCqT4f5Lp9ZP642EuSV93YdPWrdMaS capitalization=501828342304546011 transactions=24022442487 tick_height=5867850112 complete=true writes=381 next_write_version=92134885252"),
    ],
    ..EPOCH212
};
pub(super) const EPOCH212_91692166_RETAINED_DISK_V2: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon212-91692166-retained-disk-dec13-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-91692166-retained-v2",
    unit: "horizon-qualify-212-91692166-retained-disk-v2.service",
    guard: "horizon-212-91692166-retained-disk-protective-v2.service",
    timer: "horizon-212-91692166-retained-disk-protective-v2.timer",
    kind: "epoch212-private-91692166-retained-disk-retry-window",
    profile_sha: "7ccac78193418352a88366e050bcd837da1054f904002a1e39d1ea6fefb17bcb",
    preflight_sha: "971a7730557cf87e3ef7664c7b515aaeefb84812983d0f84f8d2aff63702a4b1",
    bootstrap: 91_635_541,
    first_record: 91_635_542,
    last: 91_692_166,
    bootstrap_accounts: "FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4",
    bootstrap_block: "J1ENJgBHz2eMXYZYJ2ugBTvFNdZpNtEsXJSqJNr4m1Js",
    terminal_accounts: "5FXBLFkMpTiTTJjDhZxsd2prANdjUbWPkiq9D2x2Jy2t",
    terminal_block: "61dUtY75QELp8WJ9kGZ6kmu5PvEQyv1ChjN5hCWX931d",
    admission_schema: "foundation-epoch212-focused-admission-v1",
    exit_schema: "foundation-epoch212-91692166-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch212-91692166-retained-disk-terminal-v1",
    release_schema: "foundation-epoch212-91692166-disk-guard-release-fit-v1",
    archive: "output/epoch-212-slots-91635542-91692166.jet",
    custody_field: "bootstrap_custody",
    cap: 160 << 30,
    node: "/var/lib/jetstreamer/horizon212-91692166-workerless-joint-dec13-v2/node",
    intermediate: &[
        EPOCH212_91685157_RETAINED_DISK.intermediate[0],
        EPOCH212_91685157_RETAINED_DISK.intermediate[1],
        EPOCH212_91685157_RETAINED_DISK.intermediate[2],
        EPOCH212_91685157_RETAINED_DISK.intermediate[3],
        EPOCH212_91685157_RETAINED_DISK.intermediate[4],
        EPOCH212_91685157_RETAINED_DISK.intermediate[5],
        (91_685_157, "historical checkpoint slot=91685157 bank_hash=sAPQnUjyMThLt43kbpFJQHD9V5dRKTFQFTGYbvLCnWa accounts_hash=GcoNPvZGV2UMG4zxrNKpk2Ne6rgXmYjYZ7QVewGMDKVG last_blockhash=5ShUefjqEzrQchwCqT4f5Lp9ZP642EuSV93YdPWrdMaS capitalization=501828342304546011 transactions=24022442487 tick_height=5867850112 complete=true writes=381 next_write_version=92134885252"),
    ],
    ..EPOCH212
};

pub(super) const EPOCH212_91677935_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon212-91677935-retained-disk-dec12-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-91677935-retained-v1",
    unit: "horizon-qualify-212-91677935-retained-disk-v1.service",
    guard: "horizon-212-91677935-retained-disk-protective-v1.service",
    timer: "horizon-212-91677935-retained-disk-protective-v1.timer",
    kind: "epoch212-private-91677935-retained-disk-window",
    profile_sha: "30987cba760e3d62a4ed99f8b3c9797a95807962961478a6511f49804011f4c1",
    preflight_sha: "9225914f256411a8972abc5144a75788a2fbc6ce58300ad1af393e7072c79ebe",
    bootstrap: 91_635_541,
    first_record: 91_635_542,
    last: 91_677_935,
    bootstrap_accounts: "FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4",
    bootstrap_block: "J1ENJgBHz2eMXYZYJ2ugBTvFNdZpNtEsXJSqJNr4m1Js",
    terminal_accounts: "3cpU6paXhwpZjMGAJY4xhqCMrAimgxDa3Csn34uFtZBe",
    terminal_block: "7g8r7adSscK8sCLKHQRGqgmyxsz9ScJs8Adq8exfS65B",
    admission_schema: "foundation-epoch212-focused-admission-v1",
    exit_schema: "foundation-epoch212-91677935-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch212-91677935-retained-disk-terminal-v1",
    release_schema: "foundation-epoch212-91677935-disk-guard-release-fit-v1",
    archive: "output/epoch-212-slots-91635542-91677935.jet",
    custody_field: "bootstrap_custody",
    cap: 128 << 30,
    node: "/var/lib/jetstreamer/horizon212-91677935-workerless-dec12-v1/node",
    intermediate: &[
        EPOCH212_91671049_RETAINED_DISK.intermediate[0],
        EPOCH212_91671049_RETAINED_DISK.intermediate[1],
        EPOCH212_91671049_RETAINED_DISK.intermediate[2],
        EPOCH212_91671049_RETAINED_DISK.intermediate[3],
        (91_671_049, "historical checkpoint slot=91671049 bank_hash=D7TFENa6r2TqXGtbCwhUVxwaWR5TMqR1s3zbfuqJoTR9 accounts_hash=32Z3mKoFxobUUN5G8N9Xfc9Si2NBAi3eTLsEo6B4fShR last_blockhash=7x5nFEx6fbqx6ysMANxSvbbnci4vabY3xp4T94JoHenh capitalization=501828370998159762 transactions=24012347723 tick_height=5866947200 complete=true writes=168 next_write_version=92103290853"),
    ],
    ..EPOCH212
};

pub(super) const EPOCH212_91671049_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon212-91671049-retained-disk-dec12-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-91671049-retained-v1",
    unit: "horizon-qualify-212-91671049-retained-disk-v1.service",
    guard: "horizon-212-91671049-retained-disk-protective-v1.service",
    timer: "horizon-212-91671049-retained-disk-protective-v1.timer",
    kind: "epoch212-private-91671049-retained-disk-window",
    profile_sha: "011eb997909c78fcd089bb49a5a580bc4da6ac589ac85e15fd8d5b203014d65a",
    preflight_sha: "6ca26aee0783f7ffd3b83896a51e8faa304b8b810078ade433c1e3423c1985c3",
    bootstrap: 91_635_541,
    first_record: 91_635_542,
    last: 91_671_049,
    bootstrap_accounts: "FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4",
    bootstrap_block: "J1ENJgBHz2eMXYZYJ2ugBTvFNdZpNtEsXJSqJNr4m1Js",
    terminal_accounts: "32Z3mKoFxobUUN5G8N9Xfc9Si2NBAi3eTLsEo6B4fShR",
    terminal_block: "7x5nFEx6fbqx6ysMANxSvbbnci4vabY3xp4T94JoHenh",
    admission_schema: "foundation-epoch212-focused-admission-v1",
    exit_schema: "foundation-epoch212-91671049-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch212-91671049-retained-disk-terminal-v1",
    release_schema: "foundation-epoch212-91671049-disk-guard-release-fit-v1",
    archive: "output/epoch-212-slots-91635542-91671049.jet",
    custody_field: "bootstrap_custody",
    cap: 320 << 30,
    node: "/var/lib/jetstreamer/horizon212-91671049-workerless-dec12-v1/node",
    intermediate: &[
        EPOCH212_91664048_RETAINED_DISK.intermediate[0],
        EPOCH212_91664048_RETAINED_DISK.intermediate[1],
        EPOCH212_91664048_RETAINED_DISK.intermediate[2],
        (91_664_048, "historical checkpoint slot=91664048 bank_hash=74eXEe6JxHxGCAzN3aA3nSketvfWvUWXeTXFd8rNozWP accounts_hash=HeDnUEcZAnJR5GiSRyTgv42TE2fdPWiRVoC4HHUCamuz last_blockhash=6Di3Q9EuiMQd7cr1DGqPf67UdHWSbRQ7poYw3kvd6opH capitalization=501828385394000867 transactions=24007286546 tick_height=5866499136 complete=true writes=173 next_write_version=92087357381"),
    ],
    ..EPOCH212
};

pub(super) const EPOCH212_91656907_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon212-91656907-retained-disk-dec11-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-91656907-retained-v1",
    unit: "horizon-qualify-212-91656907-retained-disk-v1.service",
    guard: "horizon-212-91656907-retained-disk-protective-v1.service",
    timer: "horizon-212-91656907-retained-disk-protective-v1.timer",
    kind: "epoch212-private-91656907-retained-disk-window",
    profile_sha: "f1a15b2712a03bb08fb8e6294241329c44841d472a03d68245ea3946bdb24a95",
    preflight_sha: "7af3db5cefe38fe9c9ed3c85a1d9c05b09b132aa7d2ae8f3ffab653e354f608a",
    bootstrap: 91_635_541,
    first_record: 91_635_542,
    last: 91_656_907,
    bootstrap_accounts: "FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4",
    bootstrap_block: "J1ENJgBHz2eMXYZYJ2ugBTvFNdZpNtEsXJSqJNr4m1Js",
    terminal_accounts: "7E1tXvqcRziVUJ7RkodBHPgTvxkHg8AJkMjYBmJwp3RN",
    terminal_block: "3scJNdSk68LAF1X3KRbKSGGTrPpt8CXuyFgjRDSjCUdc",
    admission_schema: "foundation-epoch212-focused-admission-v1",
    exit_schema: "foundation-epoch212-91656907-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch212-91656907-retained-disk-terminal-v1",
    release_schema: "foundation-epoch212-91656907-disk-guard-release-fit-v1",
    archive: "output/epoch-212-slots-91635542-91656907.jet",
    custody_field: "bootstrap_custody",
    cap: 320 << 30,
    node: "/var/lib/jetstreamer/horizon212-91656907-workerless-dec11-v1/node",
    intermediate: &[
        EPOCH212_91649763_RETAINED_DISK.intermediate[0],
        (91_649_763, concat!(
            "historical checkpoint slot=91649763 bank_hash=FkHaEHvtKyAY27r5b9vVawNDQeF84pX7fiMWo7oVzaJe ",
            "accounts_hash=BTG5t8meqsasTXvbiM431oAUWh4Pew1sGWrhWbjD1YiE last_blockhash=9rkncL58KyV2MwPbEyFykjpd8EGCWGBS1F3Yadqso9pr ",
            "capitalization=501828414054654318 transactions=23997213201 tick_height=5865584896 ",
            "complete=true writes=189 next_write_version=92055904684",
        )),
    ],
    ..EPOCH212
};

pub(super) const EPOCH212_91649763_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon212-91649763-retained-disk-dec11-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-91649763-retained-v1",
    unit: "horizon-qualify-212-91649763-retained-disk-v1.service",
    guard: "horizon-212-91649763-retained-disk-protective-v1.service",
    timer: "horizon-212-91649763-retained-disk-protective-v1.timer",
    kind: "epoch212-private-91649763-retained-disk-window",
    profile_sha: "28efad02fc96ac8fb1f47c83a044eb6a765a42ee655c4275fa75c377105550a1",
    preflight_sha: "5089fef54ecc48df663719bc03ec2cba4f7ac26f65e55ba07c1e333eabcf82ee",
    bootstrap: 91_635_541,
    first_record: 91_635_542,
    last: 91_649_763,
    bootstrap_accounts: "FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4",
    bootstrap_block: "J1ENJgBHz2eMXYZYJ2ugBTvFNdZpNtEsXJSqJNr4m1Js",
    terminal_accounts: "BTG5t8meqsasTXvbiM431oAUWh4Pew1sGWrhWbjD1YiE",
    terminal_block: "9rkncL58KyV2MwPbEyFykjpd8EGCWGBS1F3Yadqso9pr",
    admission_schema: "foundation-epoch212-focused-admission-v1",
    exit_schema: "foundation-epoch212-91649763-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch212-91649763-retained-disk-terminal-v1",
    release_schema: "foundation-epoch212-91649763-disk-guard-release-fit-v1",
    archive: "output/epoch-212-slots-91635542-91649763.jet",
    custody_field: "bootstrap_custody",
    cap: 320 << 30,
    node: "/var/lib/jetstreamer/horizon212-91649763-workerless-dec11-v1/node",
    intermediate: &[(91_642_648, concat!(
        "historical checkpoint slot=91642648 bank_hash=HumHVscGX6vTAwU1zmx647L1b2GLk9UHpMdu3aE34VBx ",
        "accounts_hash=6wNCfEE4AbYLwAC6wErPUJoG4X8UrCfsV45Kqc1TtSiV last_blockhash=2pJVcMm9QfBatt3vyLZq8XqWBYaLRrd2kcHpA1P8EBdY ",
        "capitalization=501828428675968836 transactions=23992052087 tick_height=5865129536 ",
        "complete=true writes=193 next_write_version=92039891862",
    ))],
    ..EPOCH212
};

pub(super) const EPOCH212_91642648_RECOVERED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon212-91642648-recovered-disk-dec11-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-212-91642648-recovered-v1",
    unit: "horizon-qualify-212-91642648-recovered-disk-v1.service",
    guard: "horizon-212-91642648-recovered-disk-protective-v1.service",
    timer: "horizon-212-91642648-recovered-disk-protective-v1.timer",
    kind: "epoch212-private-91642648-recovered-disk-window",
    profile_sha: "1049bba38d91eefa049eef0c7f003d53d1ff25f74b9baedf8fda07445897298a",
    preflight_sha: "655e6518f34b6de89d37a735d6d9bdacffcdcedf0b7d5b1935395a8a4b8122a9",
    bootstrap: 91_635_541,
    first_record: 91_635_542,
    last: 91_642_648,
    bootstrap_accounts: "FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4",
    bootstrap_block: "J1ENJgBHz2eMXYZYJ2ugBTvFNdZpNtEsXJSqJNr4m1Js",
    terminal_accounts: "6wNCfEE4AbYLwAC6wErPUJoG4X8UrCfsV45Kqc1TtSiV",
    terminal_block: "2pJVcMm9QfBatt3vyLZq8XqWBYaLRrd2kcHpA1P8EBdY",
    admission_schema: "foundation-epoch212-focused-admission-v1",
    exit_schema: "foundation-epoch212-91642648-recovered-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch212-91642648-recovered-disk-terminal-v1",
    release_schema: "foundation-epoch212-91642648-disk-guard-release-fit-v1",
    archive: "output/epoch-212-slots-91635542-91642648.jet",
    custody_field: "bootstrap_custody",
    cap: 192 << 30,
    node: "/var/lib/jetstreamer/horizon212-91642648-workerless-dec11-v2/node",
    ..EPOCH212
};

pub(super) const EPOCH230_99689371_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99689371-retained-disk-dec12-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-99689371-retained-v1",
    unit: "horizon-qualify-230-99689371-retained-disk-v1.service",
    guard: "horizon-230-99689371-retained-disk-protective-v1.service",
    timer: "horizon-230-99689371-retained-disk-protective-v1.timer",
    kind: "epoch230-private-99689371-retained-disk-window",
    profile_sha: "22d979e92321bfd3072d8af0b6029a2e599f8f416c751e856431a0c370027e18",
    preflight_sha: "df003b83bc7afe415237183075c3937e496c893217e1cf838db5fa9ac088665d",
    bootstrap: 99_665_644,
    first_record: 99_665_645,
    last: 99_689_371,
    bootstrap_accounts: EPOCH230_99665644_STOCK_DISK.terminal_accounts,
    bootstrap_block: EPOCH230_99665644_STOCK_DISK.terminal_block,
    terminal_accounts: "2n92BMm9XpfsVwGnjYawRvfKcnpJiGbd9WAsx4JRniMN",
    terminal_block: "372axwQeHB5beBxB8kRDcUNkeAhCA4bY1a9NQdkfbtbM",
    admission_schema: "foundation-epoch230-focused-admission-v1",
    exit_schema: "foundation-epoch230-99689371-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch230-99689371-retained-disk-terminal-v1",
    release_schema: "foundation-epoch230-99689371-disk-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99665645-99689371.jet",
    custody_field: "bootstrap_custody",
    cap: 192 << 30,
    intermediate: &[(99_673_304, concat!(
        "historical checkpoint slot=99673304 bank_hash=BcDZw8pV2EpBjPc4HCjtws9SpMZSnAZbSVvyA3Ctqc9N ",
        "accounts_hash=9YHP4eDpztXcQ6XxSMxFPy8oJRHMViSatj8hZemybPtw last_blockhash=9FmfhTBaom8DWuoF6F9KeU8LMjZaqpGSABkdFMEpicaH ",
        "capitalization=505530528136144401 transactions=31165149516 tick_height=6379091520 ",
        "complete=true writes=215 next_write_version=117351168029",
    )), (99_681_184, "historical checkpoint slot=99681184 bank_hash=6k4ixkqStgaxwRpaT4z5Buck7HDwTfgf2vDRhHvGYvU5 accounts_hash=77V7YqjqZeNFv7YAvZb6e2MAbHuTErKYBc32ACLKTeo6 last_blockhash=E3EsRKtj9Wfj4YeABHrixz7nEnB52LGq1AekYxAbmfC2 capitalization=505530504252458361 transactions=31173477425 tick_height=6379595840 complete=true writes=653 next_write_version=117377034019")],
    ..EPOCH230_99681184_RETAINED_DISK
};
pub(super) const EPOCH230_99689371_RETRY_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99689371-retained-disk-dec12-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-99689371-retained-v2",
    unit: "horizon-qualify-230-99689371-retained-disk-v2.service",
    guard: "horizon-230-99689371-retained-disk-protective-v2.service",
    timer: "horizon-230-99689371-retained-disk-protective-v2.timer",
    kind: "epoch230-private-99689371-retained-retry-disk-window",
    profile_sha: "9cea3795a897fa81481503a3e202b41b982b02fb5b67083f2dc03cf897a222f1",
    preflight_sha: "77321fea51ecffaaf4b224e231c21ad1d6c04791482113c4c2c0151f8365a4c9",
    bootstrap: 99_665_644,
    first_record: 99_665_645,
    last: 99_689_371,
    bootstrap_accounts: EPOCH230_99665644_STOCK_DISK.terminal_accounts,
    bootstrap_block: EPOCH230_99665644_STOCK_DISK.terminal_block,
    terminal_accounts: "2n92BMm9XpfsVwGnjYawRvfKcnpJiGbd9WAsx4JRniMN",
    terminal_block: "372axwQeHB5beBxB8kRDcUNkeAhCA4bY1a9NQdkfbtbM",
    admission_schema: "foundation-epoch230-focused-admission-v1",
    exit_schema: "foundation-epoch230-99689371-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch230-99689371-retained-disk-terminal-v2",
    release_schema: "foundation-epoch230-99689371-disk-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99665645-99689371.jet",
    custody_field: "bootstrap_custody",
    cap: 288 << 30,
    intermediate: &[(99_673_304, concat!(
        "historical checkpoint slot=99673304 bank_hash=BcDZw8pV2EpBjPc4HCjtws9SpMZSnAZbSVvyA3Ctqc9N ",
        "accounts_hash=9YHP4eDpztXcQ6XxSMxFPy8oJRHMViSatj8hZemybPtw last_blockhash=9FmfhTBaom8DWuoF6F9KeU8LMjZaqpGSABkdFMEpicaH ",
        "capitalization=505530528136144401 transactions=31165149516 tick_height=6379091520 ",
        "complete=true writes=215 next_write_version=117351168029",
    )), (99_681_184, "historical checkpoint slot=99681184 bank_hash=6k4ixkqStgaxwRpaT4z5Buck7HDwTfgf2vDRhHvGYvU5 accounts_hash=77V7YqjqZeNFv7YAvZb6e2MAbHuTErKYBc32ACLKTeo6 last_blockhash=E3EsRKtj9Wfj4YeABHrixz7nEnB52LGq1AekYxAbmfC2 capitalization=505530504252458361 transactions=31173477425 tick_height=6379595840 complete=true writes=653 next_write_version=117377034019")],
    ..EPOCH230_99681184_RETAINED_DISK
};
pub(super) const EPOCH230_99698428_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99698428-retained-disk-dec12-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-99698428-retained-v2",
    unit: "horizon-qualify-230-99698428-retained-disk-v2.service",
    guard: "horizon-230-99698428-retained-disk-protective-v2.service",
    timer: "horizon-230-99698428-retained-disk-protective-v2.timer",
    kind: "epoch230-private-99698428-retained-disk-window",
    profile_sha: "5aaffe46184e6e7029c1b3931306f4fbc432b2623115731a6618d24e53cbf560",
    preflight_sha: "e9c13c9b263c2112b92fd7c9bc4f03a3b3b1a26a1f4e04a27046d0113dbd36ab",
    bootstrap: 99_665_644,
    first_record: 99_665_645,
    last: 99_698_428,
    bootstrap_accounts: EPOCH230_99665644_STOCK_DISK.terminal_accounts,
    bootstrap_block: EPOCH230_99665644_STOCK_DISK.terminal_block,
    terminal_accounts: "DCqUXsRBPb7XEmsXFNkCu737g1cbgKD5aN36rWvtQWiJ",
    terminal_block: "a511BKLZBwhdoddSWVxbEWAfVR4wWLar9744tR99SGX",
    admission_schema: "foundation-epoch230-focused-admission-v1",
    exit_schema: "foundation-epoch230-99698428-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch230-99698428-retained-disk-terminal-v2",
    release_schema: "foundation-epoch230-99698428-disk-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99665645-99698428.jet",
    custody_field: "bootstrap_custody",
    cap: 384 << 30,
    intermediate: &[(99_673_304, concat!(
        "historical checkpoint slot=99673304 bank_hash=BcDZw8pV2EpBjPc4HCjtws9SpMZSnAZbSVvyA3Ctqc9N ",
        "accounts_hash=9YHP4eDpztXcQ6XxSMxFPy8oJRHMViSatj8hZemybPtw last_blockhash=9FmfhTBaom8DWuoF6F9KeU8LMjZaqpGSABkdFMEpicaH ",
        "capitalization=505530528136144401 transactions=31165149516 tick_height=6379091520 ",
        "complete=true writes=215 next_write_version=117351168029",
    )), (99_681_184, "historical checkpoint slot=99681184 bank_hash=6k4ixkqStgaxwRpaT4z5Buck7HDwTfgf2vDRhHvGYvU5 accounts_hash=77V7YqjqZeNFv7YAvZb6e2MAbHuTErKYBc32ACLKTeo6 last_blockhash=E3EsRKtj9Wfj4YeABHrixz7nEnB52LGq1AekYxAbmfC2 capitalization=505530504252458361 transactions=31173477425 tick_height=6379595840 complete=true writes=653 next_write_version=117377034019"), (99_689_371, "historical checkpoint slot=99689371 bank_hash=GGWyQ73zc92JL7FY1N3wow3rciM79bRDJiQtD44XkKqv accounts_hash=2n92BMm9XpfsVwGnjYawRvfKcnpJiGbd9WAsx4JRniMN last_blockhash=372axwQeHB5beBxB8kRDcUNkeAhCA4bY1a9NQdkfbtbM capitalization=505530479070614612 transactions=31182239098 tick_height=6380119808 complete=true writes=662 next_write_version=117404387187")],
    ..EPOCH230_99689371_RETRY_RETAINED_DISK
};
pub(super) const EPOCH230_99681184_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99681184-retained-disk-dec11-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-99681184-retained-v1",
    unit: "horizon-qualify-230-99681184-retained-disk-v1.service",
    guard: "horizon-230-99681184-retained-disk-protective-v1.service",
    timer: "horizon-230-99681184-retained-disk-protective-v1.timer",
    kind: "epoch230-private-99681184-retained-disk-window",
    profile_sha: "2eeb45913c3429d3d3147aa1d222b0406851afe7326208a7a46ee2cd2ffb6a01",
    preflight_sha: "1fe386d6ebf851824550fa6287ba0f87e426caf2744e3c192fa363f578906a05",
    bootstrap: 99_665_644,
    first_record: 99_665_645,
    last: 99_681_184,
    bootstrap_accounts: EPOCH230_99665644_STOCK_DISK.terminal_accounts,
    bootstrap_block: EPOCH230_99665644_STOCK_DISK.terminal_block,
    terminal_accounts: "77V7YqjqZeNFv7YAvZb6e2MAbHuTErKYBc32ACLKTeo6",
    terminal_block: "E3EsRKtj9Wfj4YeABHrixz7nEnB52LGq1AekYxAbmfC2",
    admission_schema: "foundation-epoch230-focused-admission-v1",
    exit_schema: "foundation-epoch230-99681184-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch230-99681184-retained-disk-terminal-v1",
    release_schema: "foundation-epoch230-99681184-disk-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99665645-99681184.jet",
    custody_field: "bootstrap_custody",
    cap: 192 << 30,
    intermediate: &[(99_673_304, concat!(
        "historical checkpoint slot=99673304 bank_hash=BcDZw8pV2EpBjPc4HCjtws9SpMZSnAZbSVvyA3Ctqc9N ",
        "accounts_hash=9YHP4eDpztXcQ6XxSMxFPy8oJRHMViSatj8hZemybPtw last_blockhash=9FmfhTBaom8DWuoF6F9KeU8LMjZaqpGSABkdFMEpicaH ",
        "capitalization=505530528136144401 transactions=31165149516 tick_height=6379091520 ",
        "complete=true writes=215 next_write_version=117351168029",
    ))],
    ..EPOCH230_99673304_STOCK_DISK
};
pub(super) const EPOCH230_99673304_STOCK_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99673304-stock-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-99673304-stock-v1",
    unit: "horizon-qualify-230-99673304-stock-disk-v1.service",
    guard: "horizon-230-99673304-stock-disk-protective-v1.service",
    timer: "horizon-230-99673304-stock-disk-protective-v1.timer",
    kind: "epoch230-private-99673304-stock-disk-window",
    profile_sha: "d7fa6bdc5d30c0539d2345181ad78b4105423f2e605f4c474d26b02853de906a",
    preflight_sha: "5e4c3e5b4fecd76789fcd5d9ef76dc7c04131232bc40113bb1f5acf545e58a97",
    bootstrap: 99_665_644,
    first_record: 99_665_645,
    last: 99_673_304,
    bootstrap_accounts: EPOCH230_99665644_STOCK_DISK.terminal_accounts,
    bootstrap_block: EPOCH230_99665644_STOCK_DISK.terminal_block,
    terminal_accounts: "9YHP4eDpztXcQ6XxSMxFPy8oJRHMViSatj8hZemybPtw",
    terminal_block: "9FmfhTBaom8DWuoF6F9KeU8LMjZaqpGSABkdFMEpicaH",
    admission_schema: "foundation-epoch230-focused-admission-v1",
    exit_schema: "foundation-epoch230-99673304-stock-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch230-99673304-stock-disk-terminal-v1",
    release_schema: "foundation-epoch230-99673304-disk-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99665645-99673304.jet",
    custody_field: "bootstrap_custody",
    cap: 192 << 30,
    ..EPOCH230_99665644_STOCK_DISK
};

pub(super) const EPOCH230_99665644_STOCK_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99665644-stock-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-99665644-stock-v1",
    unit: "horizon-qualify-230-99665644-stock-disk-v1.service",
    guard: "horizon-230-99665644-stock-disk-protective-v1.service",
    timer: "horizon-230-99665644-stock-disk-protective-v1.timer",
    kind: "epoch230-private-99665644-stock-disk-window",
    profile_sha: "17ee8c99b46dbfa305f7e63303da3b6c3d21697c0a6bf61f62154b2e18cad80b",
    preflight_sha: "81af9abbba9a06f94d7e85a66a23300c92a722fd90f9b722c4d2e1614bd7f35e",
    bootstrap: 99_657_573,
    first_record: 99_657_574,
    last: 99_665_644,
    bootstrap_accounts: EPOCH230_99657573_STOCK_DISK.terminal_accounts,
    bootstrap_block: EPOCH230_99657573_STOCK_DISK.terminal_block,
    terminal_accounts: "2RzhQHYnDqtmBU96L9AZWXyqQvueaKanehcNhYZNGJTZ",
    terminal_block: "5RnP4tgWFkQpNGBH4E6DHgmtuioo7Px8Us4uXdnbrYf2",
    admission_schema: "foundation-epoch230-focused-admission-v1",
    exit_schema: "foundation-epoch230-99665644-stock-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch230-99665644-stock-disk-terminal-v1",
    release_schema: "foundation-epoch230-99665644-disk-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99657574-99665644.jet",
    custody_field: "bootstrap_custody",
    cap: 192 << 30,
    ..EPOCH230_99657573_STOCK_DISK
};

pub(super) const EPOCH230_99657573_STOCK_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99657573-stock-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-99657573-stock-v1",
    unit: "horizon-qualify-230-99657573-stock-disk-v1.service",
    guard: "horizon-230-99657573-stock-disk-protective-v1.service",
    timer: "horizon-230-99657573-stock-disk-protective-v1.timer",
    kind: "epoch230-private-99657573-stock-disk-window",
    profile_sha: "0f65d167bd2b63d6bd551ff4e0554388d7c22ac237077a7d9b2f045923f096b0",
    preflight_sha: "6354a9707c401577f676e8297c227dd8ae51177a8afde3e11aeb7ee5bf51467a",
    bootstrap: 99_649_822,
    first_record: 99_649_823,
    last: 99_657_573,
    bootstrap_accounts: EPOCH230_99649822_STOCK_DISK.terminal_accounts,
    bootstrap_block: EPOCH230_99649822_STOCK_DISK.terminal_block,
    terminal_accounts: "ABFku71jd9F7tkWVLo6y1y3ydkdX7J3MSuhymRG4x8vd",
    terminal_block: "84o15F4wqchcGGQHnbjj9J6MBs6vcHeCMGLokrakou3r",
    admission_schema: "foundation-epoch230-focused-admission-v1",
    exit_schema: "foundation-epoch230-99657573-stock-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch230-99657573-stock-disk-terminal-v1",
    release_schema: "foundation-epoch230-99657573-disk-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99649823-99657573.jet",
    custody_field: "bootstrap_custody",
    cap: 192 << 30,
    ..EPOCH230_99649822_STOCK_DISK
};

pub(super) const EPOCH230_99649822_STOCK_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99649822-stock-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-99649822-stock-v1",
    unit: "horizon-qualify-230-99649822-stock-disk-v1.service",
    guard: "horizon-230-99649822-stock-disk-protective-v1.service",
    timer: "horizon-230-99649822-stock-disk-protective-v1.timer",
    kind: "epoch230-private-99649822-stock-disk-window",
    profile_sha: "a26e46cb3d0fb001ed8f2c9edcafa863b005cbfa8491a3b5f96eba906a1ce91a",
    preflight_sha: "f91ad0e0bed126e0be58a2b7035cce7247e9099a3170915c5667595a60f59409",
    bootstrap: 99_641_735,
    first_record: 99_641_736,
    last: 99_649_822,
    bootstrap_accounts: EPOCH230_99641735_STOCK_DISK.terminal_accounts,
    bootstrap_block: EPOCH230_99641735_STOCK_DISK.terminal_block,
    terminal_accounts: "HwLor9XsJ2QtpZRcjYcKzkedjZb25JbMHDCReGZzx7pK",
    terminal_block: "6ELvruXBXeAT1e7jmkuaYp61F44fuG4oBySarj8YepPt",
    admission_schema: "foundation-epoch230-focused-admission-v1",
    exit_schema: "foundation-epoch230-99649822-stock-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch230-99649822-stock-disk-terminal-v1",
    release_schema: "foundation-epoch230-99649822-disk-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99641736-99649822.jet",
    custody_field: "bootstrap_custody",
    cap: 192 << 30,
    ..EPOCH230_99641735_STOCK_DISK
};

pub(super) const EPOCH230_99641735_STOCK_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon230-99641735-stock-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-230-99641735-stock-v1",
    unit: "horizon-qualify-230-99641735-stock-disk-v1.service",
    guard: "horizon-230-99641735-stock-disk-protective-v1.service",
    timer: "horizon-230-99641735-stock-disk-protective-v1.timer",
    kind: "epoch230-private-99641735-stock-disk-window",
    node: "/var/lib/jetstreamer/horizon-contiguous-228-230-current-46b4b4a-v1/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon-contiguous-228-230-current-46b4b4a-v1/jetstreamer-historical-worker-v1-6-20",
    worker_sha: "f39140b9a9659e7c6e8207076a2d0c560a6b69df42cc92e19a421cf46c2b761c",
    profile_sha: "4b2d1e7b51ce2cf71754c3f361f847ae2cded4b884c8b90836126dd0b70f8446",
    preflight_sha: "7d3005a8f2316c21cae6c0c212cd694bbf18915a4290ed5b6f9e263578486c27",
    bootstrap: 99_633_916,
    first_record: 99_633_917,
    last: 99_641_735,
    bootstrap_accounts: "8NFJpEqj2JyfjuUj94KheJgL7vHunVEX6KhZezF38p3F",
    bootstrap_block: "2YD7KLvR792VeJpkxhcLrjnNFViYkGgT212RYmaE74Fe",
    intermediate: &[],
    terminal_accounts: "CTdEjkNvkFLXmqmyenxcURgMKw79pHcUbCcV2etWLeVC",
    terminal_block: "FBiuBK93wD2ZjjEXNfu96GsPW87Q1E1UptLfwDFnk5hz",
    runtime: "solana-v1.6.20",
    revision: "77bdb45d4af61fc687161ec06cc0178ff79726d5",
    exit_schema: "foundation-epoch230-99641735-stock-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch230-99641735-stock-disk-terminal-v1",
    release_schema: "foundation-epoch230-99641735-disk-guard-release-fit-v1",
    archive: "output/epoch-230-slots-99633917-99641735.jet",
    ..EPOCH230_99633916_DISK
};

pub(super) const EPOCH229_98986209_CAUSAL_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon229-98986209-bank98979572-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98979572-disk-v1",
    unit: "horizon-qualify-229-98986209-bank98979572-disk-v1.service",
    guard: "horizon-229-98986209-bank98979572-disk-protective-v1.service",
    timer: "horizon-229-98986209-bank98979572-disk-protective-v1.timer",
    kind: "epoch229-private-98986209-bank98979572-disk-window",
    epoch: 229,
    node: "/var/lib/jetstreamer/horizon229-98979572-causal-namespace-dec10-v2/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon229-98979572-worker-build-dec10-v4/handback/jetstreamer-historical-worker-v1-6-20",
    worker_sha: "6b174f9d510bfef7e40d756c0a02dcfca3aa045255350763a80595d62694cf14",
    runtime: "solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate",
    revision: "77bdb45d4af61fc687161ec06cc0178ff79726d5",
    profile_sha: "e3482e9f5636aebf298cbd9daa2cd85ca02338b698bd6d689d34befebc88c0cd",
    preflight_sha: "7cc220c44b65ed9445ddaacc580429fcdf3d43d28419a81b4a125cbe1afa7ce0",
    bootstrap: 98_978_468,
    first_record: 98_978_469,
    last: 98_986_209,
    bootstrap_accounts: "45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU",
    bootstrap_block: "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ",
    terminal_accounts: "GbbpUwzwUvhiSFymZ6LzywzktrxTSLAag63iWntGq6AW",
    terminal_block: "7q5hf76unpBW2nkUVY4Nf6T33urzkbPQ1oH5BHs1sfcJ",
    admission_schema: "foundation-epoch229-focused-admission-v1",
    exit_schema: "foundation-epoch229-98986209-standalone-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch229-98986209-standalone-disk-terminal-v1",
    release_schema: "foundation-epoch229-98986209-disk-guard-release-fit-v1",
    archive: "output/epoch-229-slots-98978469-98986209.jet",
    custody_field: "bootstrap_custody",
    cap: 256 << 30,
    ..EPOCH230_99641735_STOCK_DISK
};

pub(super) const EPOCH229_98986209_LATER_CAUSAL_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon229-98986209-bank98981869-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98981869-disk-v1",
    unit: "horizon-qualify-229-98986209-bank98981869-disk-v1.service",
    guard: "horizon-229-98986209-bank98981869-disk-protective-v1.service",
    timer: "horizon-229-98986209-bank98981869-disk-protective-v1.timer",
    kind: "epoch229-private-98986209-bank98981869-disk-window",
    epoch: 229,
    node: "/var/lib/jetstreamer/horizon229-98981869-causal-namespace-dec10-v1/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon229-98981869-worker-build-dec10-v1/handback/jetstreamer-historical-worker-v1-6-20",
    worker_sha: "f4821419a32f2e07d2a615e4e485d1a9922b72de9f1622da82699c4673a9203e",
    runtime: "solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate",
    revision: "77bdb45d4af61fc687161ec06cc0178ff79726d5",
    profile_sha: "4485f707f9bf77e84314959f8436dba6c3885d18afc01842d7e8367c9318bdcf",
    preflight_sha: "3875add330500959e3dd7582122822fa48a15660aadc6383fd990b74fc43fa0f",
    bootstrap: 98_978_468,
    first_record: 98_978_469,
    last: 98_986_209,
    bootstrap_accounts: "45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU",
    bootstrap_block: "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ",
    terminal_accounts: "GbbpUwzwUvhiSFymZ6LzywzktrxTSLAag63iWntGq6AW",
    terminal_block: "7q5hf76unpBW2nkUVY4Nf6T33urzkbPQ1oH5BHs1sfcJ",
    admission_schema: "foundation-epoch229-focused-admission-v1",
    exit_schema: "foundation-epoch229-98986209-standalone-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch229-98986209-standalone-disk-terminal-v1",
    release_schema: "foundation-epoch229-98986209-disk-guard-release-fit-v1",
    archive: "output/epoch-229-slots-98978469-98986209.jet",
    custody_field: "bootstrap_custody",
    cap: 256 << 30,
    ..EPOCH230_99641735_STOCK_DISK
};
pub(super) const EPOCH229_98986209_THIRD_CAUSAL_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon229-98986209-bank98984299-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98984299-disk-v1",
    unit: "horizon-qualify-229-98986209-bank98984299-disk-v1.service",
    guard: "horizon-229-98986209-bank98984299-disk-protective-v1.service",
    timer: "horizon-229-98986209-bank98984299-disk-protective-v1.timer",
    kind: "epoch229-private-98986209-bank98984299-disk-window",
    epoch: 229,
    node: "/var/lib/jetstreamer/horizon229-98984299-causal-namespace-dec11-v1/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon229-98984299-worker-build-dec11-v4/handback/jetstreamer-historical-worker-v1-6-20",
    worker_sha: "b40f7efd4bb319ecded3adc41c6d1f3212414d2090cb789c31ad06750aad6520",
    runtime: "solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate",
    revision: "77bdb45d4af61fc687161ec06cc0178ff79726d5",
    profile_sha: "b2e064abb9a89a3a54943eac9c5d02171fe1bf1166225b79bbea7af96cdfc5f8",
    preflight_sha: "8e8c8b3a4ef27dbe41109089201b05764c8adfde348942bb3cc1850190129788",
    bootstrap: 98_978_468,
    first_record: 98_978_469,
    last: 98_986_209,
    bootstrap_accounts: "45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU",
    bootstrap_block: "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ",
    terminal_accounts: "GbbpUwzwUvhiSFymZ6LzywzktrxTSLAag63iWntGq6AW",
    terminal_block: "7q5hf76unpBW2nkUVY4Nf6T33urzkbPQ1oH5BHs1sfcJ",
    admission_schema: "foundation-epoch229-focused-admission-v1",
    exit_schema: "foundation-epoch229-98986209-standalone-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch229-98986209-standalone-disk-terminal-v1",
    release_schema: "foundation-epoch229-98986209-disk-guard-release-fit-v1",
    archive: "output/epoch-229-slots-98978469-98986209.jet",
    custody_field: "bootstrap_custody",
    cap: 256 << 30,
    ..EPOCH230_99641735_STOCK_DISK
};
pub(super) const EPOCH229_98986209_FOURTH_CAUSAL_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon229-98986209-bank98985338-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98985338-disk-v1",
    unit: "horizon-qualify-229-98986209-bank98985338-disk-v1.service",
    guard: "horizon-229-98986209-bank98985338-disk-protective-v1.service",
    timer: "horizon-229-98986209-bank98985338-disk-protective-v1.timer",
    kind: "epoch229-private-98986209-bank98985338-disk-window",
    epoch: 229,
    node: "/var/lib/jetstreamer/horizon229-98985338-causal-namespace-dec11-v1/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon229-98985338-worker-build-dec11-v1/handback/jetstreamer-historical-worker-v1-6-20",
    worker_sha: "331b03bead9584e86cbd3eea6e56ecdc43a5899636d9e9b25c0bfb438877aea8",
    runtime: "solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate",
    revision: "77bdb45d4af61fc687161ec06cc0178ff79726d5",
    profile_sha: "35eef3b93d817cd8f6dccd10eacde4b8a6f1f19160c2dc2bb813139932755b1f",
    preflight_sha: "5c7dc13e3500fddfd2bec78db032c7e53dfe0a8e13f19a2e9487c24c723903a3",
    bootstrap: 98_978_468,
    first_record: 98_978_469,
    last: 98_986_209,
    bootstrap_accounts: "45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU",
    bootstrap_block: "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ",
    terminal_accounts: "GbbpUwzwUvhiSFymZ6LzywzktrxTSLAag63iWntGq6AW",
    terminal_block: "7q5hf76unpBW2nkUVY4Nf6T33urzkbPQ1oH5BHs1sfcJ",
    admission_schema: "foundation-epoch229-focused-admission-v1",
    exit_schema: "foundation-epoch229-98986209-standalone-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch229-98986209-standalone-disk-terminal-v1",
    release_schema: "foundation-epoch229-98986209-disk-guard-release-fit-v1",
    archive: "output/epoch-229-slots-98978469-98986209.jet",
    custody_field: "bootstrap_custody",
    cap: 256 << 30,
    ..EPOCH230_99641735_STOCK_DISK
};
pub(super) const EPOCH229_98994104_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon229-98994104-retained-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-229-98994104-retained-disk-v1",
    unit: "horizon-qualify-229-98994104-retained-disk-v1.service",
    guard: "horizon-229-98994104-retained-disk-protective-v1.service",
    timer: "horizon-229-98994104-retained-disk-protective-v1.timer",
    kind: "epoch229-private-98994104-retained-disk-window",
    epoch: 229,
    node: "/var/lib/jetstreamer/horizon229-98994104-retained-namespace-dec12-v1/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon229-98994104-worker-build-dec12-v1/handback/jetstreamer-historical-worker-v1-6-20",
    worker_sha: "25b7c8ed1db13703ebb46a47db0c85e5cf0a4badd5b43ae96955ad7e0e2973ed",
    runtime: "solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate",
    revision: "77bdb45d4af61fc687161ec06cc0178ff79726d5",
    profile_sha: "6a0976c6cff87ee6c57aea0f93933ef6054019fa911857dc8da74f27d73725fb",
    preflight_sha: "9873353e7b0abd15bb7990117bc0f24c9995400c7063f5cb3f9a1ab89bbf758a",
    bootstrap: 98_978_468,
    first_record: 98_978_469,
    last: 98_994_104,
    bootstrap_accounts: "45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU",
    bootstrap_block: "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ",
    terminal_accounts: "EusA6hXuDLDaRhoM5kMbPAE5iwASrxCB8ff1oijWHbJy",
    terminal_block: "Gr2KLxQVXdeHnQWSyt1C9cktFCGj3rAuhGVAaZGx72UW",
    admission_schema: "foundation-epoch229-focused-admission-v1",
    exit_schema: "foundation-epoch229-98994104-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch229-98994104-retained-disk-terminal-v1",
    release_schema: "foundation-epoch229-98994104-disk-guard-release-fit-v1",
    archive: "output/epoch-229-slots-98978469-98994104.jet",
    custody_field: "bootstrap_custody",
    intermediate: &[(98_986_209, "historical checkpoint slot=98986209 bank_hash=HA2mVZjbQo1m8BDDNaL13RgP3YXfJQVotjVdZE9nKEQp accounts_hash=GbbpUwzwUvhiSFymZ6LzywzktrxTSLAag63iWntGq6AW last_blockhash=7q5hf76unpBW2nkUVY4Nf6T33urzkbPQ1oH5BHs1sfcJ capitalization=505326587914831982 transactions=30458084060 tick_height=6335117440 complete=true writes=187 next_write_version=114850359924")],
    cap: 256 << 30,
    ..EPOCH230_99641735_STOCK_DISK
};
pub(super) const EPOCH229_98994104_FIFTH_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon229-98994104-bank98989414-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-229-98994104-bank98989414-disk-v1",
    unit: "horizon-qualify-229-98994104-bank98989414-disk-v1.service",
    guard: "horizon-229-98994104-bank98989414-disk-protective-v1.service",
    timer: "horizon-229-98994104-bank98989414-disk-protective-v1.timer",
    kind: "epoch229-private-98994104-bank98989414-disk-window",
    epoch: 229,
    node: "/var/lib/jetstreamer/horizon229-98994104-bank98989414-namespace-dec12-v1/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon229-98994104-bank98989414-worker-build-dec12-v1/handback/jetstreamer-historical-worker-v1-6-20",
    worker_sha: "ffe83e7cb65aef5e615f88925824a89600f12c660836e56c489edcde03ecd3ac",
    runtime: "solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate",
    revision: "77bdb45d4af61fc687161ec06cc0178ff79726d5",
    profile_sha: "535e79a3d1c47d271a636fe60c7d1b0e09a7a52b351e3c60a9572d2a975d9f4f",
    preflight_sha: "21cf706f2e2974da91ded8ce4ff6eb4cfe347c61f361db5d838bad068369dcf3",
    bootstrap: 98_978_468,
    first_record: 98_978_469,
    last: 98_994_104,
    bootstrap_accounts: "45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU",
    bootstrap_block: "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ",
    terminal_accounts: "EusA6hXuDLDaRhoM5kMbPAE5iwASrxCB8ff1oijWHbJy",
    terminal_block: "Gr2KLxQVXdeHnQWSyt1C9cktFCGj3rAuhGVAaZGx72UW",
    admission_schema: "foundation-epoch229-focused-admission-v1",
    exit_schema: "foundation-epoch229-98994104-bank98989414-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch229-98994104-bank98989414-disk-terminal-v1",
    release_schema: "foundation-epoch229-98994104-disk-guard-release-fit-v1",
    archive: "output/epoch-229-slots-98978469-98994104.jet",
    custody_field: "bootstrap_custody",
    intermediate: &[(98_986_209, "historical checkpoint slot=98986209 bank_hash=HA2mVZjbQo1m8BDDNaL13RgP3YXfJQVotjVdZE9nKEQp accounts_hash=GbbpUwzwUvhiSFymZ6LzywzktrxTSLAag63iWntGq6AW last_blockhash=7q5hf76unpBW2nkUVY4Nf6T33urzkbPQ1oH5BHs1sfcJ capitalization=505326587914831982 transactions=30458084060 tick_height=6335117440 complete=true writes=187 next_write_version=114850359924")],
    cap: 256 << 30,
    ..EPOCH230_99641735_STOCK_DISK
};
pub(super) const EPOCH229_98994104_SIXTH_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon229-98994104-bank98989675-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-229-98994104-bank98989675-disk-v1",
    unit: "horizon-qualify-229-98994104-bank98989675-disk-v1.service",
    guard: "horizon-229-98994104-bank98989675-disk-protective-v1.service",
    timer: "horizon-229-98994104-bank98989675-disk-protective-v1.timer",
    kind: "epoch229-private-98994104-bank98989675-disk-window",
    epoch: 229,
    node: "/var/lib/jetstreamer/horizon229-98994104-bank98989675-namespace-dec12-v1/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon229-98994104-bank98989675-worker-build-dec12-v1/handback/jetstreamer-historical-worker-v1-6-20",
    worker_sha: "ff32a25d30901ff55e6b51715da87ed5b88f92996f6eabc196076de3aa40d63f",
    runtime: "solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate",
    revision: "77bdb45d4af61fc687161ec06cc0178ff79726d5",
    profile_sha: "a021c4cbb1f4d8348fb63d89fbf5c29b7c40a9e11eef201fad34215328fbc455",
    preflight_sha: "4c25f69f6504efada3ea42e97e851f96aab9af22ee5ec491824a53913e26a0f1",
    bootstrap: 98_978_468,
    first_record: 98_978_469,
    last: 98_994_104,
    bootstrap_accounts: "45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU",
    bootstrap_block: "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ",
    terminal_accounts: "EusA6hXuDLDaRhoM5kMbPAE5iwASrxCB8ff1oijWHbJy",
    terminal_block: "Gr2KLxQVXdeHnQWSyt1C9cktFCGj3rAuhGVAaZGx72UW",
    admission_schema: "foundation-epoch229-focused-admission-v1",
    exit_schema: "foundation-epoch229-98994104-bank98989675-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch229-98994104-bank98989675-disk-terminal-v1",
    release_schema: "foundation-epoch229-98994104-disk-guard-release-fit-v1",
    archive: "output/epoch-229-slots-98978469-98994104.jet",
    custody_field: "bootstrap_custody",
    intermediate: &[(98_986_209, "historical checkpoint slot=98986209 bank_hash=HA2mVZjbQo1m8BDDNaL13RgP3YXfJQVotjVdZE9nKEQp accounts_hash=GbbpUwzwUvhiSFymZ6LzywzktrxTSLAag63iWntGq6AW last_blockhash=7q5hf76unpBW2nkUVY4Nf6T33urzkbPQ1oH5BHs1sfcJ capitalization=505326587914831982 transactions=30458084060 tick_height=6335117440 complete=true writes=187 next_write_version=114850359924")],
    cap: 256 << 30,
    ..EPOCH230_99641735_STOCK_DISK
};
pub(super) const EPOCH229_99001853_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon229-99001853-retained-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-disk-v1",
    unit: "horizon-qualify-229-99001853-retained-disk-v1.service",
    guard: "horizon-229-99001853-retained-disk-protective-v1.service",
    timer: "horizon-229-99001853-retained-disk-protective-v1.timer",
    kind: "epoch229-private-99001853-retained-disk-window",
    epoch: 229,
    node: "/var/lib/jetstreamer/horizon229-99001853-retained-namespace-dec13-v1/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon229-99001853-retained-worker-build-dec12-v2/handback/jetstreamer-historical-worker-v1-6-20",
    worker_sha: "eb59b2564a6139341df9c4001632430d958ddf7ba5f6bf9768fbfd484fcba017",
    runtime: "solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate",
    revision: "77bdb45d4af61fc687161ec06cc0178ff79726d5",
    profile_sha: "643f06a71023377edb8d8886b80a4a54814f9913f377bbb71f647dd4799afb99",
    preflight_sha: "768d20c40c93d227104af0eb145eceb86126211803817f26185adec8b63cf671",
    bootstrap: 98_978_468,
    first_record: 98_978_469,
    last: 99_001_853,
    bootstrap_accounts: "45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU",
    bootstrap_block: "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ",
    terminal_accounts: "HUt83HYMf7r2reuuCjgn15hJm3Zw4Py5D2pXMX7HAutz",
    terminal_block: "AUwWkpbU7omMbiUPtHSGriXF6an7QmocXCidFx7V5prh",
    admission_schema: "foundation-epoch229-focused-admission-v1",
    exit_schema: "foundation-epoch229-99001853-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch229-99001853-retained-disk-terminal-v1",
    release_schema: "foundation-epoch229-99001853-disk-guard-release-fit-v1",
    archive: "output/epoch-229-slots-98978469-99001853.jet",
    custody_field: "bootstrap_custody",
    intermediate: &[(98_986_209, "historical checkpoint slot=98986209 bank_hash=HA2mVZjbQo1m8BDDNaL13RgP3YXfJQVotjVdZE9nKEQp accounts_hash=GbbpUwzwUvhiSFymZ6LzywzktrxTSLAag63iWntGq6AW last_blockhash=7q5hf76unpBW2nkUVY4Nf6T33urzkbPQ1oH5BHs1sfcJ capitalization=505326587914831982 transactions=30458084060 tick_height=6335117440 complete=true writes=187 next_write_version=114850359924"),
        (98_994_104, "historical checkpoint slot=98994104 bank_hash=5NoZrt3kFiHrzChWqkahDGUwttFa215NZepXcAgZPw5a accounts_hash=EusA6hXuDLDaRhoM5kMbPAE5iwASrxCB8ff1oijWHbJy last_blockhash=Gr2KLxQVXdeHnQWSyt1C9cktFCGj3rAuhGVAaZGx72UW capitalization=505326565343253045 transactions=30466012075 tick_height=6335622720 complete=true writes=881 next_write_version=114874997569")],
    cap: 384 << 30,
    ..EPOCH230_99641735_STOCK_DISK
};
pub(super) const EPOCH229_99001853_POSTINCIDENT_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon229-99001853-retained-disk-v5",
    root: "/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-disk-v5",
    unit: "horizon-qualify-229-99001853-retained-disk-v5.service",
    guard: "horizon-229-99001853-retained-disk-protective-v5.service",
    timer: "horizon-229-99001853-retained-disk-protective-v5.timer",
    kind: "epoch229-private-99001853-postincident-disk-window",
    epoch: 229,
    node: "/var/lib/jetstreamer/horizon229-99001853-retained-namespace-dec13-v1/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon229-99001853-retained-worker-build-dec12-v2/handback/jetstreamer-historical-worker-v1-6-20",
    worker_sha: "eb59b2564a6139341df9c4001632430d958ddf7ba5f6bf9768fbfd484fcba017",
    runtime: "solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate",
    revision: "77bdb45d4af61fc687161ec06cc0178ff79726d5",
    profile_sha: "19c7f6f5d6b8cab3aecf8ec1f3e3910b1d0789d9addd7fbabdb41d5afcae86c1",
    preflight_sha: "4e8dc9038c1e041eb8747d8d68f5a86b9ad956069ac736a76e7c7ce6b330aff4",
    bootstrap: 98_978_468,
    first_record: 98_978_469,
    last: 99_001_853,
    bootstrap_accounts: "45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU",
    bootstrap_block: "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ",
    terminal_accounts: "HUt83HYMf7r2reuuCjgn15hJm3Zw4Py5D2pXMX7HAutz",
    terminal_block: "AUwWkpbU7omMbiUPtHSGriXF6an7QmocXCidFx7V5prh",
    admission_schema: "foundation-epoch229-focused-admission-v1",
    exit_schema: "foundation-epoch229-99001853-retained-disk-pid1-exit-v5",
    terminal_schema: "foundation-epoch229-99001853-retained-disk-terminal-v5",
    release_schema: "foundation-epoch229-99001853-disk-guard-release-fit-v1",
    archive: "output/epoch-229-slots-98978469-99001853.jet",
    custody_field: "bootstrap_custody",
    intermediate: &[(98_986_209, "historical checkpoint slot=98986209 bank_hash=HA2mVZjbQo1m8BDDNaL13RgP3YXfJQVotjVdZE9nKEQp accounts_hash=GbbpUwzwUvhiSFymZ6LzywzktrxTSLAag63iWntGq6AW last_blockhash=7q5hf76unpBW2nkUVY4Nf6T33urzkbPQ1oH5BHs1sfcJ capitalization=505326587914831982 transactions=30458084060 tick_height=6335117440 complete=true writes=187 next_write_version=114850359924"),
        (98_994_104, "historical checkpoint slot=98994104 bank_hash=5NoZrt3kFiHrzChWqkahDGUwttFa215NZepXcAgZPw5a accounts_hash=EusA6hXuDLDaRhoM5kMbPAE5iwASrxCB8ff1oijWHbJy last_blockhash=Gr2KLxQVXdeHnQWSyt1C9cktFCGj3rAuhGVAaZGx72UW capitalization=505326565343253045 transactions=30466012075 tick_height=6335622720 complete=true writes=881 next_write_version=114874997569")],
    cap: 384 << 30,
    ..EPOCH230_99641735_STOCK_DISK
};

pub(super) const EPOCH229_98986209_STANDALONE_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon229-98986209-standalone-disk-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-standalone-v2",
    unit: "horizon-qualify-229-98986209-standalone-disk-v1.service",
    guard: "horizon-229-98986209-standalone-disk-protective-v1.service",
    timer: "horizon-229-98986209-standalone-disk-protective-v1.timer",
    kind: "epoch229-private-98986209-standalone-disk-window",
    epoch: 229,
    node: "/var/lib/jetstreamer/horizon-supported-228-229-target1-46b4b4a-v1/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon-supported-228-229-target1-46b4b4a-v1/jetstreamer-historical-worker-v1-6-20",
    profile_sha: "8e23713299e492225fae1bfdb2332e16fd36ae9ad1f4b646561da11259d2efae",
    preflight_sha: "9da47b0cabd4a131218a7855933df53e7ab6c73a709e3096f9c03658291150fd",
    bootstrap: 98_978_468,
    first_record: 98_978_469,
    last: 98_986_209,
    bootstrap_accounts: "45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU",
    bootstrap_block: "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ",
    terminal_accounts: "GbbpUwzwUvhiSFymZ6LzywzktrxTSLAag63iWntGq6AW",
    terminal_block: "7q5hf76unpBW2nkUVY4Nf6T33urzkbPQ1oH5BHs1sfcJ",
    admission_schema: "foundation-epoch229-focused-admission-v1",
    exit_schema: "foundation-epoch229-98986209-standalone-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch229-98986209-standalone-disk-terminal-v1",
    release_schema: "foundation-epoch229-98986209-disk-guard-release-fit-v1",
    archive: "output/epoch-229-slots-98978469-98986209.jet",
    custody_field: "bootstrap_custody",
    cap: 256 << 30,
    ..EPOCH230_99641735_STOCK_DISK
};

pub(super) const EPOCH229_98986209_TRACE_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon229-98986209-trace-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-229-98986209-trace-v1",
    unit: "horizon-qualify-229-98986209-trace-disk-v1.service",
    guard: "horizon-229-98986209-trace-disk-protective-v1.service",
    timer: "horizon-229-98986209-trace-disk-protective-v1.timer",
    kind: "epoch229-private-98986209-trace-disk-window",
    epoch: 229,
    node: "/var/lib/jetstreamer/horizon-supported-228-229-target1-46b4b4a-v1/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon-supported-228-229-target1-46b4b4a-v1/jetstreamer-historical-worker-v1-6-20",
    profile_sha: "2df5d7e5c53df0a5fb46b2c46231b2525b0014915f214586a0791bb3f6194e13",
    preflight_sha: "840ea15fa16759fa6423f8904af9a5178d99d371f43b0f2119713b84dc277de8",
    bootstrap: 98_978_468,
    first_record: 98_978_469,
    last: 98_986_209,
    bootstrap_accounts: "45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU",
    bootstrap_block: "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ",
    terminal_accounts: "GbbpUwzwUvhiSFymZ6LzywzktrxTSLAag63iWntGq6AW",
    terminal_block: "7q5hf76unpBW2nkUVY4Nf6T33urzkbPQ1oH5BHs1sfcJ",
    admission_schema: "foundation-epoch229-focused-admission-v1",
    exit_schema: "foundation-epoch229-98986209-standalone-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch229-98986209-standalone-disk-terminal-v1",
    release_schema: "foundation-epoch229-98986209-disk-guard-release-fit-v1",
    archive: "output/epoch-229-slots-98978469-98986209.jet",
    custody_field: "bootstrap_custody",
    cap: 64 << 30,
    ..EPOCH230_99641735_STOCK_DISK
};

pub(super) const EPOCH266_115155416_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon266-115155416-retained-disk-dec12-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-266-115155416-retained-v2",
    unit: "horizon-qualify-266-115155416-retained-disk-v1.service",
    guard: "horizon-266-115155416-retained-disk-protective-v1.service",
    timer: "horizon-266-115155416-retained-disk-protective-v1.timer",
    kind: "epoch266-private-115155416-retained-disk-window",
    node: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/node",
    worker: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/worker",
    profile_sha: "1d037258af4ca9e239d6c39acd6c9ed5c10ea4ef7c89aa39b408781e56eb44e2",
    preflight_sha: "f644b417790fc18172a297b976996acbc6e01f897e195b8fcfecdae4180db5a2",
    exit_schema: "foundation-epoch266-115155416-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch266-115155416-retained-disk-terminal-v1",
    admission_schema: "foundation-epoch266-115155416-retained-disk-admission-v1",
    release_schema: "foundation-epoch266-115155416-retained-disk-guard-release-fit-v1",
    bootstrap: 115_133_733,
    first_record: 115_133_734,
    last: 115_155_416,
    bootstrap_accounts: "SRsecfKeWwM78dEJWopuTWussjjjeHtRMm7Kr32vutR",
    bootstrap_block: "6VTMvAicfXjQb25av4uQRATANSTBwP6y6Kw6e1ZvvPYd",
    terminal_accounts: "HGTCpSDBsESkrGitfPv3rMkaXtWUV2RzKSWko425r2Qu",
    terminal_block: "CgFJ3J4szP84h7KfbEGKKduLAzPANWhpwBicSdhpLqrH",
    archive: "output/epoch-266-slots-115133734-115155416.jet",
    cap: 192 << 30,
    intermediate: &[(115_139_016, "historical checkpoint slot=115139016 bank_hash=G1q6zgK3DtCYeu4sFioNGwy5zfhxhW1bTBVwL9SRw9NY accounts_hash=EXpr8NDEmUqwqofAJym25nvkvyZrmwt5i1k2PHideb6N last_blockhash=CAySg74t9gpKMGcsj5Z3jUnJKVzAdvwQFoZnDMjJT7JY capitalization=512822608603743859 transactions=50031845814 tick_height=7368897088 complete=true writes=2793 next_write_version=188211659243"), (115_143_762, "historical checkpoint slot=115143762 bank_hash=G6BALiQeQYhXYfQM6Q1ZBbk1PEmEyva1mK5YMZNngPoz accounts_hash=FGGSPiTbwXNWZS9ZBrx1NJuMRZnpe3gu3GqYVf88GXYo last_blockhash=GPnruXAywSCFNQSgdj3oLfCTVeHRsGTLXbduvrTwyQ3L capitalization=512822599087768694 transactions=50034614610 tick_height=7369200832 complete=true writes=1603 next_write_version=188224526877"), (115_150_480, "historical checkpoint slot=115150480 bank_hash=8pxiwKu3TW79NdRmKBz6oJ2LFqAgRmuXZtNzqoFAF9bq accounts_hash=GqHUR2h7JH8RzCGZyZ71PEqGzXcUnZFKZtQMudUgLoMH last_blockhash=J1yLyX8qqDxmmtXHew1xumB1LFdenNUF6hS6puUTEXTA capitalization=512822575887587861 transactions=50041740210 tick_height=7369630784 complete=true writes=1606 next_write_version=188252779262")],
    ..EPOCH266_115150480_RETAINED_DISK
};
pub(super) const EPOCH266_115161723_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon266-115161723-retained-disk-dec12-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-266-115161723-retained-v2",
    unit: "horizon-qualify-266-115161723-retained-disk-v1.service",
    guard: "horizon-266-115161723-retained-disk-protective-v1.service",
    timer: "horizon-266-115161723-retained-disk-protective-v1.timer",
    kind: "epoch266-private-115161723-retained-disk-window",
    node: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/node",
    worker: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/worker",
    profile_sha: "e67d673d1c7ad2025b4879115788f62a7313ad7f5172ba781ec3dcc786de17b8",
    preflight_sha: "7cd5a378dba80ce825cc9f6d92760170e93f4f8ba1211d466e142314c7144e08",
    exit_schema: "foundation-epoch266-115161723-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch266-115161723-retained-disk-terminal-v1",
    admission_schema: "foundation-epoch266-115161723-retained-disk-admission-v1",
    release_schema: "foundation-epoch266-115161723-retained-disk-guard-release-fit-v1",
    bootstrap: 115_133_733,
    first_record: 115_133_734,
    last: 115_161_723,
    bootstrap_accounts: "SRsecfKeWwM78dEJWopuTWussjjjeHtRMm7Kr32vutR",
    bootstrap_block: "6VTMvAicfXjQb25av4uQRATANSTBwP6y6Kw6e1ZvvPYd",
    terminal_accounts: "7KZi6rKZB1kQfts5pW1dSCA7jnaXWE21h6fDaeQdfcqm",
    terminal_block: "7q5DjxiyaxLttMmtrZQogdFNsANjRb7Drsz7Amtqh81c",
    archive: "output/epoch-266-slots-115133734-115161723.jet",
    cap: 160 << 30,
    intermediate: &[(115_139_016, "historical checkpoint slot=115139016 bank_hash=G1q6zgK3DtCYeu4sFioNGwy5zfhxhW1bTBVwL9SRw9NY accounts_hash=EXpr8NDEmUqwqofAJym25nvkvyZrmwt5i1k2PHideb6N last_blockhash=CAySg74t9gpKMGcsj5Z3jUnJKVzAdvwQFoZnDMjJT7JY capitalization=512822608603743859 transactions=50031845814 tick_height=7368897088 complete=true writes=2793 next_write_version=188211659243"), (115_143_762, "historical checkpoint slot=115143762 bank_hash=G6BALiQeQYhXYfQM6Q1ZBbk1PEmEyva1mK5YMZNngPoz accounts_hash=FGGSPiTbwXNWZS9ZBrx1NJuMRZnpe3gu3GqYVf88GXYo last_blockhash=GPnruXAywSCFNQSgdj3oLfCTVeHRsGTLXbduvrTwyQ3L capitalization=512822599087768694 transactions=50034614610 tick_height=7369200832 complete=true writes=1603 next_write_version=188224526877"), (115_150_480, "historical checkpoint slot=115150480 bank_hash=8pxiwKu3TW79NdRmKBz6oJ2LFqAgRmuXZtNzqoFAF9bq accounts_hash=GqHUR2h7JH8RzCGZyZ71PEqGzXcUnZFKZtQMudUgLoMH last_blockhash=J1yLyX8qqDxmmtXHew1xumB1LFdenNUF6hS6puUTEXTA capitalization=512822575887587861 transactions=50041740210 tick_height=7369630784 complete=true writes=1606 next_write_version=188252779262"), (115_155_416, "historical checkpoint slot=115155416 bank_hash=HX4v9dmAYKKmYzkwZbj1XyLfjiGokLX9RcPZKEKkmi9o accounts_hash=HGTCpSDBsESkrGitfPv3rMkaXtWUV2RzKSWko425r2Qu last_blockhash=CgFJ3J4szP84h7KfbEGKKduLAzPANWhpwBicSdhpLqrH capitalization=512822562652129614 transactions=50045688581 tick_height=7369946688 complete=true writes=1573 next_write_version=188269652132")],
    ..EPOCH266_115155416_RETAINED_DISK
};
pub(super) const EPOCH266_115167580_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon266-115167580-retained-disk-dec12-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-266-115167580-retained-v1",
    unit: "horizon-qualify-266-115167580-retained-disk-v1.service",
    guard: "horizon-266-115167580-retained-disk-protective-v1.service",
    timer: "horizon-266-115167580-retained-disk-protective-v1.timer",
    kind: "epoch266-private-115167580-retained-disk-window",
    node: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/node",
    worker: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/worker",
    profile_sha: "b102a2561a740baeffd2ff253c5d3a4690be9674f1d525906fa81fbcbd55a381",
    preflight_sha: "42280f32ef4ff3272237abcad0b074f69cb1685c8b0312e08f4246613fd3cf48",
    exit_schema: "foundation-epoch266-115167580-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch266-115167580-retained-disk-terminal-v1",
    admission_schema: "foundation-epoch266-115167580-retained-disk-admission-v1",
    release_schema: "foundation-epoch266-115167580-retained-disk-guard-release-fit-v1",
    bootstrap: 115_133_733,
    first_record: 115_133_734,
    last: 115_167_580,
    bootstrap_accounts: "SRsecfKeWwM78dEJWopuTWussjjjeHtRMm7Kr32vutR",
    bootstrap_block: "6VTMvAicfXjQb25av4uQRATANSTBwP6y6Kw6e1ZvvPYd",
    terminal_accounts: "GDpwM5cr8gLtKUbu2RL5ebccKv6772Pf97A2Zc1cohLs",
    terminal_block: "DoYByMoXYK8KTxehATCHacbJZzCq5Pjv9k1rRkZzWibQ",
    archive: "output/epoch-266-slots-115133734-115167580.jet",
    cap: 208 << 30,
    intermediate: &[(115_139_016, "historical checkpoint slot=115139016 bank_hash=G1q6zgK3DtCYeu4sFioNGwy5zfhxhW1bTBVwL9SRw9NY accounts_hash=EXpr8NDEmUqwqofAJym25nvkvyZrmwt5i1k2PHideb6N last_blockhash=CAySg74t9gpKMGcsj5Z3jUnJKVzAdvwQFoZnDMjJT7JY capitalization=512822608603743859 transactions=50031845814 tick_height=7368897088 complete=true writes=2793 next_write_version=188211659243"), (115_143_762, "historical checkpoint slot=115143762 bank_hash=G6BALiQeQYhXYfQM6Q1ZBbk1PEmEyva1mK5YMZNngPoz accounts_hash=FGGSPiTbwXNWZS9ZBrx1NJuMRZnpe3gu3GqYVf88GXYo last_blockhash=GPnruXAywSCFNQSgdj3oLfCTVeHRsGTLXbduvrTwyQ3L capitalization=512822599087768694 transactions=50034614610 tick_height=7369200832 complete=true writes=1603 next_write_version=188224526877"), (115_150_480, "historical checkpoint slot=115150480 bank_hash=8pxiwKu3TW79NdRmKBz6oJ2LFqAgRmuXZtNzqoFAF9bq accounts_hash=GqHUR2h7JH8RzCGZyZ71PEqGzXcUnZFKZtQMudUgLoMH last_blockhash=J1yLyX8qqDxmmtXHew1xumB1LFdenNUF6hS6puUTEXTA capitalization=512822575887587861 transactions=50041740210 tick_height=7369630784 complete=true writes=1606 next_write_version=188252779262"), (115_155_416, "historical checkpoint slot=115155416 bank_hash=HX4v9dmAYKKmYzkwZbj1XyLfjiGokLX9RcPZKEKkmi9o accounts_hash=HGTCpSDBsESkrGitfPv3rMkaXtWUV2RzKSWko425r2Qu last_blockhash=CgFJ3J4szP84h7KfbEGKKduLAzPANWhpwBicSdhpLqrH capitalization=512822562652129614 transactions=50045688581 tick_height=7369946688 complete=true writes=1573 next_write_version=188269652132"),
        (115_161_723, "historical checkpoint slot=115161723 bank_hash=9gZuFGw5mA2DxbJswfvpAeG933nmFBdc2JEVdGbpZxtD accounts_hash=7KZi6rKZB1kQfts5pW1dSCA7jnaXWE21h6fDaeQdfcqm last_blockhash=7q5DjxiyaxLttMmtrZQogdFNsANjRb7Drsz7Amtqh81c capitalization=512822544575860371 transactions=50051125035 tick_height=7370350336 complete=true writes=1558 next_write_version=188292340613")],
    ..EPOCH266_115161723_RETAINED_DISK
};
pub(super) const EPOCH266_115174703_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon266-115174703-retained-disk-dec13-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-266-115174703-retained-v1",
    unit: "horizon-qualify-266-115174703-retained-disk-v1.service",
    guard: "horizon-266-115174703-retained-disk-protective-v1.service",
    timer: "horizon-266-115174703-retained-disk-protective-v1.timer",
    kind: "epoch266-private-115174703-retained-disk-window",
    node: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/node",
    worker: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/worker",
    profile_sha: "8572c18eabef0ea3a95a92e8dd5987792148fcd46078ac41520053b23dcd5c48",
    preflight_sha: "dfc173e0fb59dfb6830860ebe8291d2b4558d2ac125809e75d11bdab52c7df1c",
    exit_schema: "foundation-epoch266-115174703-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch266-115174703-retained-disk-terminal-v1",
    admission_schema: "foundation-epoch266-115174703-retained-disk-admission-v1",
    release_schema: "foundation-epoch266-115174703-retained-disk-guard-release-fit-v1",
    bootstrap: 115_133_733,
    first_record: 115_133_734,
    last: 115_174_703,
    bootstrap_accounts: "SRsecfKeWwM78dEJWopuTWussjjjeHtRMm7Kr32vutR",
    bootstrap_block: "6VTMvAicfXjQb25av4uQRATANSTBwP6y6Kw6e1ZvvPYd",
    terminal_accounts: "7aPm2ekTfjVfZpbKPx1EVLGVaGBYzWJCo6264hzYseRv",
    terminal_block: "6Ntwmsk5qKkEeQs6Y5HkEmoksV7zFDGChrTmoeQGiBnc",
    archive: "output/epoch-266-slots-115133734-115174703.jet",
    cap: 272 << 30,
    intermediate: &[
        (115_139_016, "historical checkpoint slot=115139016 bank_hash=G1q6zgK3DtCYeu4sFioNGwy5zfhxhW1bTBVwL9SRw9NY accounts_hash=EXpr8NDEmUqwqofAJym25nvkvyZrmwt5i1k2PHideb6N last_blockhash=CAySg74t9gpKMGcsj5Z3jUnJKVzAdvwQFoZnDMjJT7JY capitalization=512822608603743859 transactions=50031845814 tick_height=7368897088 complete=true writes=2793 next_write_version=188211659243"),
        (115_143_762, "historical checkpoint slot=115143762 bank_hash=G6BALiQeQYhXYfQM6Q1ZBbk1PEmEyva1mK5YMZNngPoz accounts_hash=FGGSPiTbwXNWZS9ZBrx1NJuMRZnpe3gu3GqYVf88GXYo last_blockhash=GPnruXAywSCFNQSgdj3oLfCTVeHRsGTLXbduvrTwyQ3L capitalization=512822599087768694 transactions=50034614610 tick_height=7369200832 complete=true writes=1603 next_write_version=188224526877"),
        (115_150_480, "historical checkpoint slot=115150480 bank_hash=8pxiwKu3TW79NdRmKBz6oJ2LFqAgRmuXZtNzqoFAF9bq accounts_hash=GqHUR2h7JH8RzCGZyZ71PEqGzXcUnZFKZtQMudUgLoMH last_blockhash=J1yLyX8qqDxmmtXHew1xumB1LFdenNUF6hS6puUTEXTA capitalization=512822575887587861 transactions=50041740210 tick_height=7369630784 complete=true writes=1606 next_write_version=188252779262"),
        (115_155_416, "historical checkpoint slot=115155416 bank_hash=HX4v9dmAYKKmYzkwZbj1XyLfjiGokLX9RcPZKEKkmi9o accounts_hash=HGTCpSDBsESkrGitfPv3rMkaXtWUV2RzKSWko425r2Qu last_blockhash=CgFJ3J4szP84h7KfbEGKKduLAzPANWhpwBicSdhpLqrH capitalization=512822562652129614 transactions=50045688581 tick_height=7369946688 complete=true writes=1573 next_write_version=188269652132"),
        (115_161_723, "historical checkpoint slot=115161723 bank_hash=9gZuFGw5mA2DxbJswfvpAeG933nmFBdc2JEVdGbpZxtD accounts_hash=7KZi6rKZB1kQfts5pW1dSCA7jnaXWE21h6fDaeQdfcqm last_blockhash=7q5DjxiyaxLttMmtrZQogdFNsANjRb7Drsz7Amtqh81c capitalization=512822544575860371 transactions=50051125035 tick_height=7370350336 complete=true writes=1558 next_write_version=188292340613"),
        (115_167_580, "historical checkpoint slot=115167580 bank_hash=FUbWbuxsHWMHDau6vxj2QcHmDJqwdUxqsGM7fm3uZARK accounts_hash=GDpwM5cr8gLtKUbu2RL5ebccKv6772Pf97A2Zc1cohLs last_blockhash=DoYByMoXYK8KTxehATCHacbJZzCq5Pjv9k1rRkZzWibQ capitalization=512822522790300802 transactions=50058106231 tick_height=7370725184 complete=true writes=1611 next_write_version=188318781042")
    ],
    ..EPOCH266_115167580_RETAINED_DISK
};
pub(super) const EPOCH266_115150480_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon266-115150480-retained-disk-dec12-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-266-115150480-retained-v1",
    unit: "horizon-qualify-266-115150480-retained-disk-v1.service",
    guard: "horizon-266-115150480-retained-disk-protective-v1.service",
    timer: "horizon-266-115150480-retained-disk-protective-v1.timer",
    kind: "epoch266-private-115150480-retained-disk-window",
    node: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/node",
    worker: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/worker",
    profile_sha: "800a5b45f0ed5cc87eaba2dd305b4c07cef7d6af8172da0ea29d915a3f2cc78f",
    preflight_sha: "abf8ee17bf2d914f56feba7c78b28d96138122771557b6d2b99ffb4202dbbd55",
    exit_schema: "foundation-epoch266-115150480-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch266-115150480-retained-disk-terminal-v1",
    admission_schema: "foundation-epoch266-115150480-retained-disk-admission-v1",
    release_schema: "foundation-epoch266-115150480-retained-disk-guard-release-fit-v1",
    bootstrap: 115_133_733,
    first_record: 115_133_734,
    last: 115_150_480,
    bootstrap_accounts: "SRsecfKeWwM78dEJWopuTWussjjjeHtRMm7Kr32vutR",
    bootstrap_block: "6VTMvAicfXjQb25av4uQRATANSTBwP6y6Kw6e1ZvvPYd",
    terminal_accounts: "GqHUR2h7JH8RzCGZyZ71PEqGzXcUnZFKZtQMudUgLoMH",
    terminal_block: "J1yLyX8qqDxmmtXHew1xumB1LFdenNUF6hS6puUTEXTA",
    archive: "output/epoch-266-slots-115133734-115150480.jet",
    cap: 192 << 30,
    intermediate: &[(115_139_016, "historical checkpoint slot=115139016 bank_hash=G1q6zgK3DtCYeu4sFioNGwy5zfhxhW1bTBVwL9SRw9NY accounts_hash=EXpr8NDEmUqwqofAJym25nvkvyZrmwt5i1k2PHideb6N last_blockhash=CAySg74t9gpKMGcsj5Z3jUnJKVzAdvwQFoZnDMjJT7JY capitalization=512822608603743859 transactions=50031845814 tick_height=7368897088 complete=true writes=2793 next_write_version=188211659243"), (115_143_762, "historical checkpoint slot=115143762 bank_hash=G6BALiQeQYhXYfQM6Q1ZBbk1PEmEyva1mK5YMZNngPoz accounts_hash=FGGSPiTbwXNWZS9ZBrx1NJuMRZnpe3gu3GqYVf88GXYo last_blockhash=GPnruXAywSCFNQSgdj3oLfCTVeHRsGTLXbduvrTwyQ3L capitalization=512822599087768694 transactions=50034614610 tick_height=7369200832 complete=true writes=1603 next_write_version=188224526877")],
    ..EPOCH266_115143762_RETAINED_DISK
};
pub(super) const EPOCH266_115143762_RETAINED_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon266-115143762-retained-disk-dec11-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-266-115143762-retained-v1",
    unit: "horizon-qualify-266-115143762-retained-disk-v1.service",
    guard: "horizon-266-115143762-retained-disk-protective-v1.service",
    timer: "horizon-266-115143762-retained-disk-protective-v1.timer",
    kind: "epoch266-private-115143762-retained-disk-window",
    node: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/node",
    worker: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/worker",
    profile_sha: "116527555588ba1f1ab7f3090d639a3444a4bfd7ea0dfa72ad29a17d0b4b1de1",
    preflight_sha: "9da6ef83b67f15d2c86a14acb8c75227c6c6180b497cea2e7d120f0dac511304",
    exit_schema: "foundation-epoch266-115143762-retained-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch266-115143762-retained-disk-terminal-v1",
    admission_schema: "foundation-epoch266-115143762-retained-disk-admission-v1",
    release_schema: "foundation-epoch266-115143762-retained-disk-guard-release-fit-v1",
    bootstrap: 115_133_733,
    first_record: 115_133_734,
    last: 115_143_762,
    bootstrap_accounts: "SRsecfKeWwM78dEJWopuTWussjjjeHtRMm7Kr32vutR",
    bootstrap_block: "6VTMvAicfXjQb25av4uQRATANSTBwP6y6Kw6e1ZvvPYd",
    terminal_accounts: "FGGSPiTbwXNWZS9ZBrx1NJuMRZnpe3gu3GqYVf88GXYo",
    terminal_block: "GPnruXAywSCFNQSgdj3oLfCTVeHRsGTLXbduvrTwyQ3L",
    archive: "output/epoch-266-slots-115133734-115143762.jet",
    cap: 192 << 30,
    intermediate: &[(115_139_016, "historical checkpoint slot=115139016 bank_hash=G1q6zgK3DtCYeu4sFioNGwy5zfhxhW1bTBVwL9SRw9NY accounts_hash=EXpr8NDEmUqwqofAJym25nvkvyZrmwt5i1k2PHideb6N last_blockhash=CAySg74t9gpKMGcsj5Z3jUnJKVzAdvwQFoZnDMjJT7JY capitalization=512822608603743859 transactions=50031845814 tick_height=7368897088 complete=true writes=2793 next_write_version=188211659243")],
    ..EPOCH266_115139016_RECORDER_DISK
};
pub(super) const EPOCH266_115139016_RECORDER_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon266-115139016-recorder-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-266-115139016-recorder-v1",
    unit: "horizon-qualify-266-115139016-recorder-disk-v1.service",
    guard: "horizon-266-115139016-recorder-disk-protective-v1.service",
    timer: "horizon-266-115139016-recorder-disk-protective-v1.timer",
    kind: "epoch266-private-115139016-recorder-disk-window",
    node: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/node",
    worker: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/worker",
    profile_sha: "ee5fd84e64a228fcf21b7f9210c7d3ca341304573dc769c5083314049ea61e89",
    preflight_sha: "16b01108577e86ac2bc04d01745985431f160364f098c180a305f1e5dbe00a3f",
    exit_schema: "foundation-epoch266-115139016-recorder-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch266-115139016-recorder-disk-terminal-v1",
    admission_schema: "foundation-epoch266-115139016-recorder-disk-admission-v1",
    release_schema: "foundation-epoch266-115139016-recorder-disk-guard-release-fit-v1",
    bootstrap: 115_133_733,
    first_record: 115_133_734,
    last: 115_139_016,
    bootstrap_accounts: "SRsecfKeWwM78dEJWopuTWussjjjeHtRMm7Kr32vutR",
    bootstrap_block: "6VTMvAicfXjQb25av4uQRATANSTBwP6y6Kw6e1ZvvPYd",
    terminal_accounts: "EXpr8NDEmUqwqofAJym25nvkvyZrmwt5i1k2PHideb6N",
    terminal_block: "CAySg74t9gpKMGcsj5Z3jUnJKVzAdvwQFoZnDMjJT7JY",
    archive: "output/epoch-266-slots-115133734-115139016.jet",
    cap: 192 << 30,
    ..EPOCH266_115133733_RECORDER_DISK
};

pub(super) const EPOCH266_115133733_RECORDER_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon266-115133733-recorder-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-266-115133733-recorder-v1",
    unit: "horizon-qualify-266-115133733-recorder-disk-v1.service",
    guard: "horizon-266-115133733-recorder-disk-protective-v1.service",
    timer: "horizon-266-115133733-recorder-disk-protective-v1.timer",
    kind: "epoch266-private-115133733-recorder-disk-window",
    node: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/node",
    worker: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/worker",
    profile_sha: "4116ae78586ad8185d28b46007d0e1be2806017f69dec001eb67d07b1b03571e",
    preflight_sha: "156ad108b157448fa336b8b4b9ab3b02adf87939cc409140885a184e85819340",
    exit_schema: "foundation-epoch266-115133733-recorder-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch266-115133733-recorder-disk-terminal-v1",
    admission_schema: "foundation-epoch266-115133733-recorder-disk-admission-v1",
    release_schema: "foundation-epoch266-115133733-recorder-disk-guard-release-fit-v1",
    bootstrap: 115_127_248,
    first_record: 115_127_249,
    last: 115_133_733,
    bootstrap_accounts: "5tZqhNWEPBdAyW1NTFu41vjCnjJQ9tuEBQ2FvtBXgTt8",
    bootstrap_block: "6jTjazZULHXJ3Ue3JRdnTpoBmsR4R92deBfrqMEkBn9G",
    terminal_accounts: "SRsecfKeWwM78dEJWopuTWussjjjeHtRMm7Kr32vutR",
    terminal_block: "6VTMvAicfXjQb25av4uQRATANSTBwP6y6Kw6e1ZvvPYd",
    archive: "output/epoch-266-slots-115127249-115133733.jet",
    cap: 192 << 30,
    ..EPOCH266_115127248_RECORDER_DISK
};

pub(super) const EPOCH266_115127248_RECORDER_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon266-115127248-recorder-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-266-115127248-recorder-v1",
    unit: "horizon-qualify-266-115127248-recorder-disk-v1.service",
    guard: "horizon-266-115127248-recorder-disk-protective-v1.service",
    timer: "horizon-266-115127248-recorder-disk-protective-v1.timer",
    kind: "epoch266-private-115127248-recorder-disk-window",
    node: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/node",
    worker: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/worker",
    profile_sha: "f1d07147b633927c90cc758abbfefa09863dc38afc703b4b1c01e9b1edf77976",
    preflight_sha: "675f66d5fe064406a68ca9070720ea8edd45f93010539eee398325589707caee",
    exit_schema: "foundation-epoch266-115127248-recorder-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch266-115127248-recorder-disk-terminal-v1",
    admission_schema: "foundation-epoch266-115127248-recorder-disk-admission-v1",
    release_schema: "foundation-epoch266-115127248-recorder-disk-guard-release-fit-v1",
    bootstrap: 115_121_901,
    first_record: 115_121_902,
    last: 115_127_248,
    bootstrap_accounts: "5xuxdkNBAZmVRHcTy8txsLpQkTWo7rVgJDCvLf2qbgJp",
    bootstrap_block: "2LvZKLGYLPt1hBQeNArAhmdt2SPrVjPtKs89EyA5KF6H",
    terminal_accounts: "5tZqhNWEPBdAyW1NTFu41vjCnjJQ9tuEBQ2FvtBXgTt8",
    terminal_block: "6jTjazZULHXJ3Ue3JRdnTpoBmsR4R92deBfrqMEkBn9G",
    archive: "output/epoch-266-slots-115121902-115127248.jet",
    cap: 192 << 30,
    ..EPOCH266_115121901_RECORDER_DISK
};

pub(super) const EPOCH266_115121901_RECORDER_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon266-115121901-recorder-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-266-115121901-recorder-v1",
    unit: "horizon-qualify-266-115121901-recorder-disk-v1.service",
    guard: "horizon-266-115121901-recorder-disk-protective-v1.service",
    timer: "horizon-266-115121901-recorder-disk-protective-v1.timer",
    kind: "epoch266-private-115121901-recorder-disk-window",
    node: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/node",
    worker: "/var/lib/jetstreamer/horizon266-115121901-recorder-workerless-dec10-v1/worker",
    profile_sha: "5b9722d98e084636f255f0a5f7f2195bdcd37db8a45ba285e5b3b61b70930771",
    preflight_sha: "91aaf02ff29feaa701380ad50716ffb245242069612582301da5b7ab8912a003",
    exit_schema: "foundation-epoch266-115121901-recorder-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch266-115121901-recorder-disk-terminal-v1",
    admission_schema: "foundation-epoch266-115121901-recorder-disk-admission-v1",
    release_schema: "foundation-epoch266-115121901-recorder-disk-guard-release-fit-v1",
    cap: 256 << 30,
    ..EPOCH266_115121901_STANDALONE_DISK
};

pub(super) const EPOCH266_115121901_STANDALONE_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon266-115121901-standalone-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-266-115121901-standalone-v1",
    unit: "horizon-qualify-266-115121901-standalone-disk-v1.service",
    guard: "horizon-266-115121901-standalone-disk-protective-v1.service",
    timer: "horizon-266-115121901-standalone-disk-protective-v1.timer",
    kind: "epoch266-private-115121901-standalone-disk-window",
    epoch: 266,
    node: "/var/lib/jetstreamer/horizon-contiguous-266-266-current-46b4b4a-v1/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon266-capped-worker-package-v199-a1/jetstreamer-historical-worker-v1-8-11",
    worker_sha: "763f1aff1f752f0d9886f0f2324a73c9c66a154269d28931575744316bb2f220",
    profile_sha: "c4f235b6daece19bb278e32b61121bbca6cb051c10723fe520728d628f306b3b",
    preflight_sha: "9c92f7ab9d11384ac28227d1e4edf56458136078b282ecfcffadb5c9028ce73e",
    bootstrap: 115_114_663,
    first_record: 115_114_664,
    last: 115_121_901,
    bootstrap_accounts: "FMwq43eoQ74Ypx6fnMvjiR5cafxeiQWU2pzZgtEsNMPd",
    bootstrap_block: "7Wdon3qSjz7Ln6WHTY6s1hpLYqShdAGeYtiHoTMrhTkm",
    intermediate: &[],
    terminal_accounts: "5xuxdkNBAZmVRHcTy8txsLpQkTWo7rVgJDCvLf2qbgJp",
    terminal_block: "2LvZKLGYLPt1hBQeNArAhmdt2SPrVjPtKs89EyA5KF6H",
    runtime: "solana-v1.8.11",
    revision: "423a4d65461e36fefb371a2f164c20c4e7ed5afa",
    admission_schema: "foundation-epoch266-focused-admission-v1",
    exit_schema: "foundation-epoch266-115121901-standalone-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch266-115121901-standalone-disk-terminal-v1",
    release_schema: "foundation-epoch266-115121901-disk-guard-release-fit-v1",
    archive: "output/epoch-266-slots-115114664-115121901.jet",
    ..EPOCH230_99641735_STOCK_DISK
};

const EPOCH296_128186873_PREPARATION: &str =
    "/var/lib/jetstreamer/horizon296-128186873-held-runtime-preparation-v1/preparation.json";
const EPOCH296_128186873_PREPARATION_SHA: &str =
    "14e6a16da6d9077e2fdd1c103dd88f8d14d11e01e622dd0c31bb05df0fc16012";
const EPOCH296_128179866_VERIFICATION: &str =
    "/var/lib/jetstreamer/horizon296-codec-window-128179866-v1/verification-run-v1/completion.json";
const EPOCH296_128179866_VERIFICATION_SHA: &str =
    "ea7d20425f563f16544d65a6f752ce45878f7c94fa01c679dc3bddf1bd6441b9";

pub(super) const EPOCH296_128186873_HELD: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon296-codec-window-128186873-held-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128186873-held-v1",
    unit: "horizon-qualify-296-codec-window-128186873-held-v1.service",
    guard: "horizon-296-codec-window-128186873-held-protective-v1.service",
    timer: "horizon-296-codec-window-128186873-held-protective-v1.timer",
    node: "/var/lib/jetstreamer/horizon296-codec-full-retry-preparation-v3/node/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon296-feature-worker-v4/jetstreamer-historical-worker-v1-8-11",
    worker_sha: "f548675bc4d9a35f21c54c6acfeb67f9ea3c5d8cce76cf1b6abb9d6d92357523",
    profile_sha: match option_env!("JETSTREAMER_EPOCH296_128186873_HELD_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH296_128186873_HELD_PREFLIGHT_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    bootstrap: 128_164_853,
    first_record: 128_164_854,
    last: 128_186_873,
    bootstrap_accounts: "GqNX2SghpyUFTejiyvHM3AdvbV4hvMFnrNuR9Uir1Yuj",
    bootstrap_block: "PGN2Tkt1v8ML5azECrLW8vytYpLZo5DcVvxQCxitkXD",
    intermediate: &[(128_179_866, concat!(
        "historical checkpoint slot=128179866 bank_hash=61EG6uCEuuvXVdR33R1RTznKXn3Z431ZhCS7xgT3C8n4 ",
        "accounts_hash=E6Uj3hX2LZHonqAp33VBjoWdLpNnsBcuXmc8LVnTtJSE last_blockhash=8wieGE9FLyQMVP2rNsw4dab4PGehYauAxB9ZEozdVEpc ",
        "capitalization=518793704435174923 transactions=67144117865 tick_height=8203511488 ",
        "complete=true writes=1206 next_write_version=262974922754",
    ))],
    terminal_accounts: "BfmVcNEzyuaTfbKfRtsJPtKCA2BBjR7xfupQWBbauKeQ",
    terminal_block: "Gic4BSPSpPYzM2V1J2aFvuLqBJ98xqLHLDebqcNkkFtF",
    revision: "423a4d65461e36fefb371a2f164c20c4e7ed5afa",
    exit_schema: "foundation-epoch296-128186873-held-pid1-exit-v1",
    terminal_schema: "foundation-epoch296-128186873-held-terminal-v1",
    epoch: 296,
    kind: "epoch296-private-codec-window-qualification",
    admission_schema: "foundation-epoch296-focused-admission-v1",
    release_schema: "foundation-epoch296-codec-window-guard-release-fit-v1",
    runtime: "solana-v1.8.11",
    archive: "work/output/epoch-296-slots-128164854-128186873.jet",
    custody_field: "bootstrap_custody",
    cap: 112 << 30,
};

pub(super) const EPOCH296_128193392_ADJACENT: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon296-codec-window-128193392-adjacent-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128193392-adjacent-v1",
    unit: "horizon-qualify-296-codec-window-128193392-adjacent-v1.service",
    guard: "horizon-296-codec-window-128193392-adjacent-protective-v1.service",
    timer: "horizon-296-codec-window-128193392-adjacent-protective-v1.timer",
    profile_sha: "61deda02b29591a7e5560687867ed55347c5ba65319960f178dc3cfaca3e721e",
    preflight_sha: "07f18a053d4659997f95cdf968ddcae238720688b1109c81ada9262f01e09b2f",
    bootstrap: 128_186_873,
    first_record: 128_186_874,
    last: 128_193_392,
    bootstrap_accounts: "BfmVcNEzyuaTfbKfRtsJPtKCA2BBjR7xfupQWBbauKeQ",
    bootstrap_block: "Gic4BSPSpPYzM2V1J2aFvuLqBJ98xqLHLDebqcNkkFtF",
    intermediate: &[],
    terminal_accounts: "9efAcjU3Fd7PHW4Tofddhqy5GfbgQiDbUHx3iGnWS8St",
    terminal_block: "4dRxPwAPMkfeSDfTjN82RLZNmoGDv5TosU5MtzifSjcZ",
    exit_schema: "foundation-epoch296-128193392-adjacent-pid1-exit-v1",
    terminal_schema: "foundation-epoch296-128193392-adjacent-terminal-v1",
    archive: "work/output/epoch-296-slots-128186874-128193392.jet",
    ..EPOCH296_128186873_HELD
};

pub(super) const EPOCH296_128199943_ADJACENT: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon296-codec-window-128199943-adjacent-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128199943-adjacent-v1",
    unit: "horizon-qualify-296-codec-window-128199943-adjacent-v1.service",
    guard: "horizon-296-codec-window-128199943-adjacent-protective-v1.service",
    timer: "horizon-296-codec-window-128199943-adjacent-protective-v1.timer",
    profile_sha: "5fc692079fc2c11ea1720d2780381e26c7b68ad6cbc225ec5251764f5cc19edd",
    preflight_sha: "2ddf4c5300351ba85c712bbcd487c7f98dcfef1ada3fe7ec522f4f41401ec408",
    bootstrap: EPOCH296_128193392_ADJACENT.last,
    first_record: 128_193_393,
    last: 128_199_943,
    bootstrap_accounts: "9efAcjU3Fd7PHW4Tofddhqy5GfbgQiDbUHx3iGnWS8St",
    bootstrap_block: "4dRxPwAPMkfeSDfTjN82RLZNmoGDv5TosU5MtzifSjcZ",
    intermediate: &[],
    terminal_accounts: "Ev5GGHcZwxdcfpbKJiuhbbn6cEAPe8u6A2iPEnRS8DYe",
    terminal_block: "7UU8zyf1E6eTWseQBC8DNei3ZxNXroZveB6WLWmrFSkC",
    exit_schema: "foundation-epoch296-128199943-adjacent-pid1-exit-v1",
    terminal_schema: "foundation-epoch296-128199943-adjacent-terminal-v1",
    archive: "work/output/epoch-296-slots-128193393-128199943.jet",
    cap: 104 << 30,
    ..EPOCH296_128186873_HELD
};

pub(super) const EPOCH296_128207919_ADJACENT: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon296-codec-window-128207919-adjacent-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128207919-adjacent-v1",
    unit: "horizon-qualify-296-codec-window-128207919-adjacent-v1.service",
    guard: "horizon-296-codec-window-128207919-adjacent-protective-v1.service",
    timer: "horizon-296-codec-window-128207919-adjacent-protective-v1.timer",
    profile_sha: "37f75b7193bf9e603cd66a7e7cb36fa084abe1f005295a5c9c0fbfa0b9203164",
    preflight_sha: "428dafda53d6bac09f0bcbd54a07b328a061ec10ca5e720e77b3b9661f7126c5",
    bootstrap: EPOCH296_128199943_ADJACENT.last,
    first_record: 128_199_944,
    last: 128_207_919,
    bootstrap_accounts: EPOCH296_128199943_ADJACENT.terminal_accounts,
    bootstrap_block: EPOCH296_128199943_ADJACENT.terminal_block,
    intermediate: &[],
    terminal_accounts: "Av3fAYcEef1mnGnoZHrn2xnudk9vTz2uSuJwtoWbkHFf",
    terminal_block: "3ncStA1BKG26327YDGaZ3rUXnfqbxkRWo8dCZ18HBY3t",
    exit_schema: "foundation-epoch296-128207919-adjacent-pid1-exit-v1",
    terminal_schema: "foundation-epoch296-128207919-adjacent-terminal-v1",
    archive: "work/output/epoch-296-slots-128199944-128207919.jet",
    cap: 104 << 30,
    ..EPOCH296_128186873_HELD
};
pub(super) const EPOCH296_128215124_ADJACENT: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon296-codec-window-128215124-adjacent-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128215124-adjacent-v1",
    unit: "horizon-qualify-296-codec-window-128215124-adjacent-v1.service",
    guard: "horizon-296-codec-window-128215124-adjacent-protective-v1.service",
    timer: "horizon-296-codec-window-128215124-adjacent-protective-v1.timer",
    profile_sha: "018bf1d0e1b3ec1d099fd4d83cc9661a0975651192db4c3e85950ceb0bf44439",
    preflight_sha: "64e5d08826937f1e6ec668210659e3ac4466827edd1a7790aea853092788e535",
    bootstrap: EPOCH296_128207919_ADJACENT.last,
    first_record: 128_207_920,
    last: 128_215_124,
    bootstrap_accounts: EPOCH296_128207919_ADJACENT.terminal_accounts,
    bootstrap_block: EPOCH296_128207919_ADJACENT.terminal_block,
    intermediate: &[],
    terminal_accounts: "4SkK7pkjro9gLHfWNZisA9Fj1YmZbov9782ybZ7GjntG",
    terminal_block: "9QAiQi7uiKAYqooGeeqNm8eJdoWJgkQg7WGUx2vv2vns",
    exit_schema: "foundation-epoch296-128215124-adjacent-pid1-exit-v1",
    terminal_schema: "foundation-epoch296-128215124-adjacent-terminal-v1",
    archive: "work/output/epoch-296-slots-128207920-128215124.jet",
    cap: 94 << 30,
    ..EPOCH296_128186873_HELD
};
pub(super) const EPOCH296_128221989_ADJACENT: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon296-codec-window-128221989-adjacent-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128221989-adjacent-v1",
    unit: "horizon-qualify-296-codec-window-128221989-adjacent-v1.service",
    guard: "horizon-296-codec-window-128221989-adjacent-protective-v1.service",
    timer: "horizon-296-codec-window-128221989-adjacent-protective-v1.timer",
    profile_sha: "c32ab2f11c19d9e9d63b7d3985b10005d0f64af76675139462c403014c93521c",
    preflight_sha: "088cee5a42d96f741684d535c9431db4bbfd6f0cf1fd3c2341efc16c19fda973",
    bootstrap: EPOCH296_128215124_ADJACENT.last,
    first_record: 128_215_125,
    last: 128_221_989,
    bootstrap_accounts: EPOCH296_128215124_ADJACENT.terminal_accounts,
    bootstrap_block: EPOCH296_128215124_ADJACENT.terminal_block,
    intermediate: &[],
    terminal_accounts: "CzXuJt6paWQ6ULHEc8r6hZcmgRVsC8LZJMnnwi4ZWMTF",
    terminal_block: "ERUth2yrHiDGPHAS4eAS9saxSz6vr3E31r1ZKXXjakdk",
    exit_schema: "foundation-epoch296-128221989-adjacent-pid1-exit-v1",
    terminal_schema: "foundation-epoch296-128221989-adjacent-terminal-v1",
    archive: "work/output/epoch-296-slots-128215125-128221989.jet",
    cap: 94 << 30,
    ..EPOCH296_128186873_HELD
};
pub(super) const EPOCH296_128229757_ADJACENT: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon296-codec-window-128229757-adjacent-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128229757-adjacent-v1",
    unit: "horizon-qualify-296-codec-window-128229757-adjacent-v1.service",
    guard: "horizon-296-codec-window-128229757-adjacent-protective-v1.service",
    timer: "horizon-296-codec-window-128229757-adjacent-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH296_128229757_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH296_128229757_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    bootstrap: EPOCH296_128221989_ADJACENT.last,
    first_record: 128_221_990,
    last: 128_229_757,
    bootstrap_accounts: EPOCH296_128221989_ADJACENT.terminal_accounts,
    bootstrap_block: EPOCH296_128221989_ADJACENT.terminal_block,
    intermediate: &[],
    terminal_accounts: "ELTTZHhjn9ETqLzHa6ShqHEYTwgUMvy4UDbbziAEp1po",
    terminal_block: "68hqt4UuBirnyGFdZQFiktDR47FMntPhYrPJvjXQ2ZNE",
    exit_schema: "foundation-epoch296-128229757-adjacent-pid1-exit-v1",
    terminal_schema: "foundation-epoch296-128229757-adjacent-terminal-v1",
    archive: "work/output/epoch-296-slots-128221990-128229757.jet",
    cap: 94 << 30,
    ..EPOCH296_128186873_HELD
};
pub(super) const EPOCH296_128237150_ADJACENT: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon296-codec-window-128237150-adjacent-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128237150-adjacent-v1",
    unit: "horizon-qualify-296-codec-window-128237150-adjacent-v1.service",
    guard: "horizon-296-codec-window-128237150-adjacent-protective-v1.service",
    timer: "horizon-296-codec-window-128237150-adjacent-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH296_128237150_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH296_128237150_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    bootstrap: EPOCH296_128229757_ADJACENT.last,
    first_record: 128_229_758,
    last: 128_237_150,
    bootstrap_accounts: EPOCH296_128229757_ADJACENT.terminal_accounts,
    bootstrap_block: EPOCH296_128229757_ADJACENT.terminal_block,
    intermediate: &[],
    terminal_accounts: "G1BYuwi14r269zv3p1SHEYGFU52zhixRPh4ivC5aM64L",
    terminal_block: "5wkyiGd1eacnig4NCBiX2VSQw3gXbQEXfhDHerEebvXc",
    exit_schema: "foundation-epoch296-128237150-adjacent-pid1-exit-v1",
    terminal_schema: "foundation-epoch296-128237150-adjacent-terminal-v1",
    archive: "work/output/epoch-296-slots-128229758-128237150.jet",
    cap: 100 << 30,
    ..EPOCH296_128186873_HELD
};

pub(super) const EPOCH296_128245311_RETAINED_SPLIT: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon296-128245311-retained-split-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-retained-128245311-split-v1",
    unit: "horizon-qualify-296-retained-128245311-split-v1.service",
    guard: "horizon-296-retained-128245311-split-protective-v1.service",
    timer: "horizon-296-retained-128245311-split-protective-v1.timer",
    profile_sha: "96351cd4a6b19d016fd7fe6495b52bd0983b5e61e84740cefdeec8e687d292c1",
    preflight_sha: "520c385afa072cd1c676b17163ddcaba6e1b7439f4ff0cdca0aec0f9af3acda4",
    last: 128_245_311,
    intermediate: &[(128_237_150, concat!(
        "historical checkpoint slot=128237150 bank_hash=DDaCHQaxzgLRMPBUUr2ytN2puPLrfwS6kb6MVVT7yBm7 ",
        "accounts_hash=G1BYuwi14r269zv3p1SHEYGFU52zhixRPh4ivC5aM64L last_blockhash=5wkyiGd1eacnig4NCBiX2VSQw3gXbQEXfhDHerEebvXc ",
        "capitalization=518793521578830377 transactions=67193046540 tick_height=8207177664 ",
        "complete=true writes=1952 next_write_version=263253063351",
    ))],
    terminal_accounts: "3ZHHMQqqvd1HokDEkGvLhQf1tFUZhDMB2qnh2Tuz7Tgw",
    terminal_block: "4oP3Ey9TwAdDw4JibxHjqjBixKAmKiTWwXD2WGBhXQC2",
    kind: "epoch296-private-retained-128245311-split-window",
    exit_schema: "foundation-epoch296-128245311-retained-split-pid1-exit-v1",
    terminal_schema: "foundation-epoch296-128245311-retained-split-terminal-v1",
    release_schema: "foundation-epoch296-128245311-retained-split-guard-release-fit-v1",
    archive: "output/epoch-296-slots-128229758-128245311.jet",
    cap: (12 << 30) + (128 << 20),
    ..EPOCH296_128237150_ADJACENT
};
pub(super) const EPOCH296_128258593_RETAINED_SPLIT: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon296-128258593-retained-split-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-retained-128258593-split-v1",
    unit: "horizon-qualify-296-retained-128258593-split-v1.service",
    guard: "horizon-296-retained-128258593-split-protective-v1.service",
    timer: "horizon-296-retained-128258593-split-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH296_128258593_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH296_128258593_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    last: 128_258_593,
    intermediate: &[EPOCH296_128245311_RETAINED_SPLIT.intermediate[0], (128_245_311, concat!(
        "historical checkpoint slot=128245311 bank_hash=HCuh3idSJMsXkHHdpQ1cyH3jF7srq4PDpPkWTmzGuXyi ",
        "accounts_hash=3ZHHMQqqvd1HokDEkGvLhQf1tFUZhDMB2qnh2Tuz7Tgw last_blockhash=4oP3Ey9TwAdDw4JibxHjqjBixKAmKiTWwXD2WGBhXQC2 ",
        "capitalization=518793491288273826 transactions=67201023455 tick_height=8207699968 ",
        "complete=true writes=1962 next_write_version=263291030504",
    ))],
    terminal_accounts: "2HkzhdkngA982w6A3HkiUQvr3CeLhPWS2jDv84BSo8DS",
    terminal_block: "AXvborbyH5qV1ceDUugDKPmdAFk47fPX5o4YowNVhMtw",
    kind: "epoch296-private-retained-128258593-split-window",
    exit_schema: "foundation-epoch296-128258593-retained-split-pid1-exit-v1",
    terminal_schema: "foundation-epoch296-128258593-retained-split-terminal-v1",
    release_schema: "foundation-epoch296-128258593-retained-split-guard-release-fit-v1",
    archive: "output/epoch-296-slots-128229758-128258593.jet",
    cap: (18 << 30) + (128 << 20),
    ..EPOCH296_128237150_ADJACENT
};

pub(super) const EPOCH296_128273877_DIRECT_SPLIT: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon296-128273877-direct-split-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-direct-128273877-split-v1",
    unit: "horizon-qualify-296-direct-128273877-split-v1.service",
    guard: "horizon-296-direct-128273877-split-protective-v1.service",
    timer: "horizon-296-direct-128273877-split-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH296_128273877_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH296_128273877_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    bootstrap: 128_258_593,
    first_record: 128_258_594,
    last: 128_273_877,
    bootstrap_accounts: EPOCH296_128258593_RETAINED_SPLIT.terminal_accounts,
    bootstrap_block: EPOCH296_128258593_RETAINED_SPLIT.terminal_block,
    intermediate: &[],
    terminal_accounts: "EWwAusAqnZ4fMpjVyQJTJmD8eNitJEwH6uxXSgCjchBm",
    terminal_block: "Dju9HXGwVayLggL6oSxKMELkA84QPv2TfDiAc31noVdc",
    kind: "epoch296-private-direct-128273877-split-window",
    exit_schema: "foundation-epoch296-128273877-direct-split-pid1-exit-v1",
    terminal_schema: "foundation-epoch296-128273877-direct-split-terminal-v1",
    release_schema: "foundation-epoch296-128273877-direct-split-guard-release-fit-v1",
    archive: "output/epoch-296-slots-128258594-128273877.jet",
    cap: 10 << 30,
    ..EPOCH296_128258593_RETAINED_SPLIT
};
pub(super) const EPOCH296_128287189_DIRECT_SPLIT: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon296-128287189-direct-split-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-direct-128287189-split-v1",
    unit: "horizon-qualify-296-direct-128287189-split-v1.service",
    guard: "horizon-296-direct-128287189-split-protective-v1.service",
    timer: "horizon-296-direct-128287189-split-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH296_128287189_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH296_128287189_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    bootstrap: 128_273_877,
    first_record: 128_273_878,
    last: 128_287_189,
    bootstrap_accounts: EPOCH296_128273877_DIRECT_SPLIT.terminal_accounts,
    bootstrap_block: EPOCH296_128273877_DIRECT_SPLIT.terminal_block,
    intermediate: &[],
    terminal_accounts: "6Go3h1YcqoyVeYwJedQNDps127vxcuLX2xvXQqJHrFeN",
    terminal_block: "GnTYKVLzgmudX6nLK7r2quoCYCB3Zec9ixDz6F1Gq64G",
    kind: "epoch296-private-direct-128287189-split-window",
    exit_schema: "foundation-epoch296-128287189-direct-split-pid1-exit-v1",
    terminal_schema: "foundation-epoch296-128287189-direct-split-terminal-v1",
    release_schema: "foundation-epoch296-128287189-direct-split-guard-release-fit-v1",
    archive: "output/epoch-296-slots-128273878-128287189.jet",
    cap: 10 << 30,
    ..EPOCH296_128258593_RETAINED_SPLIT
};
pub(super) const EPOCH296_128301969_DIRECT_SPLIT: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon296-128301969-direct-split-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-direct-128301969-split-v1",
    unit: "horizon-qualify-296-direct-128301969-split-v1.service",
    guard: "horizon-296-direct-128301969-split-protective-v1.service",
    timer: "horizon-296-direct-128301969-split-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH296_128301969_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH296_128301969_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    bootstrap: 128_287_189,
    first_record: 128_287_190,
    last: 128_301_969,
    bootstrap_accounts: EPOCH296_128287189_DIRECT_SPLIT.terminal_accounts,
    bootstrap_block: EPOCH296_128287189_DIRECT_SPLIT.terminal_block,
    intermediate: &[],
    terminal_accounts: "3qGon6VcXppAXLmEVDcgb5zd2vqBt1gjC79bWeeG4uGk",
    terminal_block: "Hhu81g6DKuFWGXDjiDCcGBWSpbsF21W2LvsfGHiBxAj2",
    kind: "epoch296-private-direct-128301969-split-window",
    exit_schema: "foundation-epoch296-128301969-direct-split-pid1-exit-v1",
    terminal_schema: "foundation-epoch296-128301969-direct-split-terminal-v1",
    release_schema: "foundation-epoch296-128301969-direct-split-guard-release-fit-v1",
    archive: "output/epoch-296-slots-128287190-128301969.jet",
    cap: 10 << 30,
    ..EPOCH296_128258593_RETAINED_SPLIT
};

pub(super) const EPOCH296_128311552_DIRECT_SPLIT: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon296-128311552-direct-split-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-direct-128311552-split-v1",
    unit: "horizon-qualify-296-direct-128311552-split-v1.service",
    guard: "horizon-296-direct-128311552-split-protective-v1.service",
    timer: "horizon-296-direct-128311552-split-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH296_128311552_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH296_128311552_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    bootstrap: 128_301_969,
    first_record: 128_301_970,
    last: 128_311_552,
    bootstrap_accounts: EPOCH296_128301969_DIRECT_SPLIT.terminal_accounts,
    bootstrap_block: EPOCH296_128301969_DIRECT_SPLIT.terminal_block,
    intermediate: &[],
    terminal_accounts: "wu1Q7RYm74HckEctM6XTQZKuRRHq1Nk4pTJ5hwiXgQ8",
    terminal_block: "88ZbG5mwmwtWVHbc6ZUAJSnn7DACpmRr2jxNBKj2WNDo",
    kind: "epoch296-private-direct-128311552-split-window",
    exit_schema: "foundation-epoch296-128311552-direct-split-pid1-exit-v1",
    terminal_schema: "foundation-epoch296-128311552-direct-split-terminal-v1",
    release_schema: "foundation-epoch296-128311552-direct-split-guard-release-fit-v1",
    archive: "output/epoch-296-slots-128301970-128311552.jet",
    cap: 10 << 30,
    ..EPOCH296_128258593_RETAINED_SPLIT
};

pub(super) const EPOCH296_128311552_DIRECT_SPLIT_RETRY: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon296-128311552-direct-split-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-296-direct-128311552-split-v2",
    unit: "horizon-qualify-296-direct-128311552-split-v2.service",
    guard: "horizon-296-direct-128311552-split-protective-v2.service",
    timer: "horizon-296-direct-128311552-split-protective-v2.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH296_128311552_RETRY_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH296_128311552_RETRY_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    ..EPOCH296_128311552_DIRECT_SPLIT
};

pub(super) const EPOCH264_CHECKPOINT: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114058310-split-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114058310-split-v1",
    unit: "horizon-qualify-264-114058310-split-v1.service",
    guard: "horizon-264-114058310-split-protective-v1.service",
    timer: "horizon-264-114058310-split-protective-v1.timer",
    node: "/var/lib/jetstreamer/horizon-contiguous-261-264-current-46b4b4a-v1/jetstreamer-node",
    worker: "/var/lib/jetstreamer/horizon-contiguous-261-264-current-46b4b4a-v1/jetstreamer-historical-worker-v1-7-15",
    worker_sha: "88581898fb68efa52bbb2415eeb0c229c68d32cd36ee40d124c87761ba2b7486",
    profile_sha: match option_env!("JETSTREAMER_EPOCH264_114058310_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH264_114058310_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    bootstrap: 114_047_032,
    first_record: 114_048_000,
    last: 114_058_310,
    bootstrap_accounts: "283UdvPS41JrDcCCzGVMz2CXKSAVLBtb3SytGPHjTwRf",
    bootstrap_block: "ZVUiq1RuyVRsGWGv7VvbyLVyppcXYapsY1m2icarN6A",
    intermediate: &[],
    terminal_accounts: "B2XZo1fTjb7XatfQFuaTqnf3PBH8Hvr46cZ1F5m9Tkqv",
    terminal_block: "28WVRbfkJvFu5ipAeRXArK8vTHA1tfeJ1rojVrMZJeBW",
    revision: "4892eb4e1ad278d5249b6cda8983f88effb3e98b",
    exit_schema: "foundation-epoch264-114058310-split-pid1-exit-v1",
    terminal_schema: "foundation-epoch264-114058310-split-terminal-v1",
    epoch: 264,
    kind: "epoch264-private-114058310-split-window",
    admission_schema: "foundation-epoch264-focused-admission-v1",
    release_schema: "foundation-epoch264-114058310-split-guard-release-fit-v1",
    runtime: "solana-v1.7.15",
    archive: "output/epoch-264-slots-114048000-114058310.jet",
    custody_field: "bootstrap_custody",
    cap: (12 << 30) + (128 << 20),
};

pub(super) const EPOCH264_CHECKPOINT_RETRY: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114058310-split-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114058310-split-v2",
    unit: "horizon-qualify-264-114058310-split-v2.service",
    guard: "horizon-264-114058310-split-protective-v2.service",
    timer: "horizon-264-114058310-split-protective-v2.timer",
    node: "/var/lib/jetstreamer/horizon296-codec-full-retry-preparation-v3/node/jetstreamer-node",
    profile_sha: match option_env!("JETSTREAMER_EPOCH264_114058310_RETRY_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH264_114058310_RETRY_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    ..EPOCH264_CHECKPOINT
};
pub(super) const EPOCH264_CHECKPOINT_LARGER: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114058310-split-v3",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114058310-split-v3",
    unit: "horizon-qualify-264-114058310-split-v3.service",
    guard: "horizon-264-114058310-split-protective-v3.service",
    timer: "horizon-264-114058310-split-protective-v3.timer",
    node: "/var/lib/jetstreamer/horizon296-codec-full-retry-preparation-v3/node/jetstreamer-node",
    profile_sha: match option_env!("JETSTREAMER_EPOCH264_114058310_LARGER_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH264_114058310_LARGER_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    cap: 24 << 30,
    ..EPOCH264_CHECKPOINT_RETRY
};
pub(super) const EPOCH264_CHECKPOINT_SCRATCH384: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114058310-split-v4",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114058310-split-v4",
    unit: "horizon-qualify-264-114058310-split-v4.service",
    guard: "horizon-264-114058310-split-protective-v4.service",
    timer: "horizon-264-114058310-split-protective-v4.timer",
    node: "/var/lib/jetstreamer/horizon296-codec-full-retry-preparation-v3/node/jetstreamer-node",
    profile_sha: match option_env!("JETSTREAMER_EPOCH264_114058310_SCRATCH384_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH264_114058310_SCRATCH384_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    cap: 20 << 30,
    ..EPOCH264_CHECKPOINT_RETRY
};

pub(super) const EPOCH264_CHECKPOINT_ADJACENT: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114065309-split-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114065309-split-v1",
    unit: "horizon-qualify-264-114065309-split-v1.service",
    guard: "horizon-264-114065309-split-protective-v1.service",
    timer: "horizon-264-114065309-split-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH264_114065309_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH264_114065309_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    bootstrap: 114_058_310,
    first_record: 114_058_311,
    last: 114_065_309,
    bootstrap_accounts: "B2XZo1fTjb7XatfQFuaTqnf3PBH8Hvr46cZ1F5m9Tkqv",
    bootstrap_block: "28WVRbfkJvFu5ipAeRXArK8vTHA1tfeJ1rojVrMZJeBW",
    terminal_accounts: "3ug3CzFMMJ8fgGQKr5q4YNyeAQZWWrmTCTtQcQ1Ephu3",
    terminal_block: "5hM5fp7bmgGATN56tLym6mA9qeEX66MpxNWYiSFwsVQW",
    exit_schema: "foundation-epoch264-114065309-split-pid1-exit-v1",
    terminal_schema: "foundation-epoch264-114065309-split-terminal-v1",
    release_schema: "foundation-epoch264-114065309-split-guard-release-fit-v1",
    kind: "epoch264-private-114065309-split-window",
    archive: "output/epoch-264-slots-114058311-114065309.jet",
    cap: 10 << 30,
    ..EPOCH264_CHECKPOINT_SCRATCH384
};

pub(super) const EPOCH264_CHECKPOINT_RETAINED: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114072666-retained-split-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114072666-retained-split-v1",
    unit: "horizon-qualify-264-114072666-retained-split-v1.service",
    guard: "horizon-264-114072666-retained-split-protective-v1.service",
    timer: "horizon-264-114072666-retained-split-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH264_114072666_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH264_114072666_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    last: 114_072_666,
    intermediate: &[(114_065_309, concat!(
        "historical checkpoint slot=114065309 bank_hash=2qCdmK3WXvaUySpmD7aaKNf4gWZB5YeyMMz3nA5uDcsJ ",
        "accounts_hash=3ug3CzFMMJ8fgGQKr5q4YNyeAQZWWrmTCTtQcQ1Ephu3 ",
        "last_blockhash=5hM5fp7bmgGATN56tLym6mA9qeEX66MpxNWYiSFwsVQW capitalization=512422052556381575 ",
        "transactions=48619507425 tick_height=7300179840 complete=true writes=1635 next_write_version=182599553587",
    ))],
    terminal_accounts: "4GqivJWceSfrAFMgW4jYeNBFjsZRNPRAjAxt1kmhxXAF",
    terminal_block: "EvYH157W2SAnYsEouugQYKab54UXKU7e43Q8Tf9xExB1",
    exit_schema: "foundation-epoch264-114072666-split-pid1-exit-v1",
    terminal_schema: "foundation-epoch264-114072666-split-terminal-v1",
    release_schema: "foundation-epoch264-114072666-split-guard-release-fit-v1",
    kind: "epoch264-private-114072666-split-window",
    archive: "output/epoch-264-slots-114058311-114072666.jet",
    cap: 8 << 30,
    ..EPOCH264_CHECKPOINT_ADJACENT
};

pub(super) const EPOCH264_CHECKPOINT_RETAINED_114079612: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114079612-retained-split-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114079612-retained-split-v1",
    unit: "horizon-qualify-264-114079612-retained-split-v1.service",
    guard: "horizon-264-114079612-retained-split-protective-v1.service",
    timer: "horizon-264-114079612-retained-split-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH264_114079612_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH264_114079612_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    last: 114_079_612,
    intermediate: &[EPOCH264_CHECKPOINT_RETAINED.intermediate[0], (114_072_666, concat!(
        "historical checkpoint slot=114072666 bank_hash=BV9tYLnk9FLbgn7DthnDQC27QoNxcBaUQ7nA5LF1Z7oP ",
        "accounts_hash=4GqivJWceSfrAFMgW4jYeNBFjsZRNPRAjAxt1kmhxXAF ",
        "last_blockhash=EvYH157W2SAnYsEouugQYKab54UXKU7e43Q8Tf9xExB1 capitalization=512422021820490117 ",
        "transactions=48629993208 tick_height=7300650688 complete=true writes=1554 next_write_version=182633858655",
    ))],
    terminal_accounts: "8e4B8mPSouVmbuntAFgWu1Jq4THGouWo4LdV2TtTqW3N",
    terminal_block: "3P2zcUMWqb2v6zUfL8sUmuCBaq4CRdifYNEZdUxhQz74",
    exit_schema: "foundation-epoch264-114079612-split-pid1-exit-v1",
    terminal_schema: "foundation-epoch264-114079612-split-terminal-v1",
    release_schema: "foundation-epoch264-114079612-split-guard-release-fit-v1",
    kind: "epoch264-private-114079612-split-window",
    archive: "output/epoch-264-slots-114058311-114079612.jet",
    ..EPOCH264_CHECKPOINT_RETAINED
};

pub(super) const EPOCH264_CHECKPOINT_RETAINED_114079612_OOM_RETRY: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114079612-retained-split-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114079612-retained-split-v2",
    unit: "horizon-qualify-264-114079612-retained-split-v2.service",
    guard: "horizon-264-114079612-retained-split-protective-v2.service",
    timer: "horizon-264-114079612-retained-split-protective-v2.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH264_114079612_OOM_RETRY_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH264_114079612_OOM_RETRY_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    ..EPOCH264_CHECKPOINT_RETAINED_114079612
};

pub(super) const EPOCH264_CHECKPOINT_RETAINED_114079612_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114079612-retained-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114079612-retained-disk-v1",
    unit: "horizon-qualify-264-114079612-retained-disk-v1.service",
    guard: "horizon-264-114079612-retained-disk-protective-v1.service",
    timer: "horizon-264-114079612-retained-disk-protective-v1.timer",
    profile_sha: "8b7a75a527e6b7387491be67e58e2fe5256f02595ce6ab4ac04c69bf297b7ea3",
    preflight_sha: "bfcccaf9ed06d82135dbf30746ba3cd8d8d3be40d0fbee1b2478fb48699939fd",
    kind: "epoch264-private-114079612-disk-window",
    cap: 424 << 30,
    exit_schema: "foundation-epoch264-114079612-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch264-114079612-disk-terminal-v1",
    release_schema: "foundation-epoch264-114079612-disk-guard-release-fit-v1",
    ..EPOCH264_CHECKPOINT_RETAINED_114079612
};

pub(super) const EPOCH264_CHECKPOINT_RETAINED_114086812_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114086812-retained-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114086812-retained-disk-v1",
    unit: "horizon-qualify-264-114086812-retained-disk-v1.service",
    guard: "horizon-264-114086812-retained-disk-protective-v1.service",
    timer: "horizon-264-114086812-retained-disk-protective-v1.timer",
    profile_sha: match option_env!("JETSTREAMER_EPOCH264_114086812_DISK_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    preflight_sha: match option_env!("JETSTREAMER_EPOCH264_114086812_DISK_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" },
    kind: "epoch264-private-114086812-disk-window",
    cap: 424 << 30,
    exit_schema: "foundation-epoch264-114086812-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch264-114086812-disk-terminal-v1",
    release_schema: "foundation-epoch264-114086812-disk-guard-release-fit-v1",
    bootstrap: 114_079_612,
    first_record: 114_079_613,
    bootstrap_accounts: "8e4B8mPSouVmbuntAFgWu1Jq4THGouWo4LdV2TtTqW3N",
    bootstrap_block: "3P2zcUMWqb2v6zUfL8sUmuCBaq4CRdifYNEZdUxhQz74",
    last: 114_086_812,
    intermediate: &[],
    terminal_accounts: "3ZxNN7GK2ABCCCuTHGNcbjzu8ECofE1Nieigv8sMKxnE",
    terminal_block: "9cZvgY2EH4mrkKXLpStUruCExi8t6ZkTyuE8mKe7yyia",
    archive: "output/epoch-264-slots-114079613-114086812.jet",
    ..EPOCH264_CHECKPOINT_RETAINED_114079612_DISK
};

pub(super) const EPOCH264_114114098_STANDALONE_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114114098-standalone-disk-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114114098-standalone-v1",
    unit: "horizon-qualify-264-114114098-standalone-disk-v1.service",
    guard: "horizon-264-114114098-standalone-disk-protective-v1.service",
    timer: "horizon-264-114114098-standalone-disk-protective-v1.timer",
    kind: "epoch264-private-114114098-standalone-disk-window",
    profile_sha: "6a6bb7496bb0713410c57224d40aed1a665825056949c443844aea23e3cddbcc",
    preflight_sha: "8ac4c8c04b8562d126ac4a9fa9a34a26401c63c0121ca60927679fd0a951bdfc",
    bootstrap: 114_086_812,
    first_record: 114_086_813,
    last: 114_114_098,
    bootstrap_accounts: EPOCH264_CHECKPOINT_RETAINED_114086812_DISK.terminal_accounts,
    bootstrap_block: EPOCH264_CHECKPOINT_RETAINED_114086812_DISK.terminal_block,
    terminal_accounts: "EGxfCZYyjhD7q7HZPmkcHc2E9fFf7XnQ9BJ135wLeD9s",
    terminal_block: "ApL6Cx25zjP5uKZVRPwaK53z6CRKhGeAAqSFcR6BrUyB",
    cap: 464 << 30,
    exit_schema: "foundation-epoch264-114114098-standalone-disk-pid1-exit-v1",
    terminal_schema: "foundation-epoch264-114114098-standalone-disk-terminal-v1",
    release_schema: "foundation-epoch264-114114098-disk-guard-release-fit-v1",
    archive: "output/epoch-264-slots-114086813-114114098.jet",
    ..EPOCH264_CHECKPOINT_RETAINED_114086812_DISK
};

pub(super) const EPOCH264_114114098_RETRY_DISK: Hourly = Hourly {
    state: "/var/lib/jetstreamer/horizon264-114114098-standalone-disk-v2",
    root: "/home/ubuntu/.jetstreamer-private/qualification-264-114114098-standalone-v2",
    unit: "horizon-qualify-264-114114098-standalone-disk-v2.service",
    guard: "horizon-264-114114098-standalone-disk-protective-v2.service",
    timer: "horizon-264-114114098-standalone-disk-protective-v2.timer",
    profile_sha: "56c84f3e6ce7f0a043c5418cb5358de2224dfa063cfd29658d8ae6e4d4f42cc8",
    preflight_sha: "6bee70f4d6cacd58c6cf5c5ff5e7f03e98d89317c808f2054efb6543324fc034",
    cap: 768 << 30,
    ..EPOCH264_114114098_STANDALONE_DISK
};

fn bind_adjacent_296_predecessor(scope: &Hourly, profile: &Value) -> Result<()> {
    let (prior_positions, prior_blocks) = if scope.unit == EPOCH296_128237150_ADJACENT.unit {
        (7_768, 7_600)
    } else if scope.unit == EPOCH296_128229757_ADJACENT.unit {
        (6_865, 6_700)
    } else if scope.unit == EPOCH296_128221989_ADJACENT.unit {
        (7_205, 7_000)
    } else if scope.unit == EPOCH296_128215124_ADJACENT.unit {
        (7_976, 7_800)
    } else if scope.unit == EPOCH296_128207919_ADJACENT.unit {
        (6_551, 6_400)
    } else if scope.unit == EPOCH296_128199943_ADJACENT.unit {
        (6_519, 6_400)
    } else {
        (22_020, 21_600)
    };
    let reference: Reference = serde_json::from_value(profile["verified_inputs"].clone())?;
    let inputs = reference.read()?;
    let verification: Reference = serde_json::from_value(inputs["predecessor_full_poh"].clone())?;
    let terminal: Reference = serde_json::from_value(inputs["predecessor_terminal"].clone())?;
    let proof = verification.read()?;
    let closed = terminal.read()?;
    let bank = &closed["private_output"]["terminal_checkpoint"];
    ensure!(
        inputs["first_slot"] == scope.first_record && inputs["last_slot"] == scope.last
            && inputs["expected_positions"] == scope.last - scope.first_record + 1
            && inputs["expected_poH_blocks"] == if scope.unit == EPOCH296_128237150_ADJACENT.unit { 7_200 } else if scope.unit == EPOCH296_128229757_ADJACENT.unit { 7_600 } else if scope.unit == EPOCH296_128221989_ADJACENT.unit { 6_700 } else if scope.unit == EPOCH296_128215124_ADJACENT.unit { 7_000 } else if scope.unit == EPOCH296_128207919_ADJACENT.unit { 7_800 } else { 6_400 }
            && inputs["terminal_blockhash"] == scope.terminal_block
            && inputs["bootstrap_custody"] == profile["bootstrap_custody"]
            && inputs["predecessor_full_poh"] == profile["predecessor_verification"]
            && proof["verified"] == true && proof["terminal"] == json!(terminal)
            && proof["producer_invocation"] == closed["invocation_id"]
            && proof["positions"] == prior_positions && proof["blocks"] == prior_blocks
            && closed["producer_drained"] == true && closed["guard_drained"] == true
            && bank == &inputs["predecessor_checkpoint"]
            && bank["slot"] == scope.bootstrap && bank["slot_complete"] == true
            && bank["accounts_hash"] == scope.bootstrap_accounts
            && bank["last_blockhash"] == scope.bootstrap_block
            && [inputs, proof, closed].iter().all(|item| item["publication_authorized"] == false),
        "adjacent epoch 296 terminal must bind the verified 128186873 Bank",
    );
    Ok(())
}

fn bind_held_296_preparation(profile: &Value) -> Result<()> {
    let scope = &EPOCH296_128186873_HELD;
    let preparation = Reference::new(
        EPOCH296_128186873_PREPARATION,
        EPOCH296_128186873_PREPARATION_SHA,
    );
    let prior_verification = Reference::new(
        EPOCH296_128179866_VERIFICATION,
        EPOCH296_128179866_VERIFICATION_SHA,
    );
    let inputs = preparation.read()?;
    let prior = prior_verification.read()?;
    let bank: SegmentCheckpointSummary = serde_json::from_value(inputs["prior_full_bank"].clone())?;
    ensure!(
        profile["source"] == json!(preparation)
            && profile["bootstrap_custody"] == inputs["bootstrap_custody"]
            && profile["predecessor_verification"] == json!(prior_verification)
            && inputs["prior_verification"] == profile["predecessor_verification"]
            && profile["node"] == inputs["candidate_images"]["node"]
            && profile["guard"] == inputs["candidate_images"]["guard"]
            && profile["worker"] == inputs["candidate_images"]["worker"]
            && inputs["first_slot"] == scope.first_record
            && inputs["last_slot"] == scope.last
            && inputs["expected_positions"] == scope.last - scope.first_record + 1
            && inputs["expected_terminal_blockhash"] == scope.terminal_block
            && bank.slot == scope.intermediate[0].0
            && bank.slot_complete
            && checkpoint_message(&bank) == scope.intermediate[0].1
            && prior["schema"] == "foundation-epoch296-adjacent-private-verification-completion-v1"
            && prior["epoch"] == scope.epoch
            && prior["terminal"] == inputs["prior_terminal"]
            && prior["positions"] == bank.slot - scope.bootstrap
            && prior["blocks"] == 14_700
            && prior["verified"] == true
            && prior["publication_authorized"] == false,
        "held epoch 296 preparation does not bind the verified 128179866 checkpoint"
    );
    Ok(())
}

// The producer is bounded at 14,400 seconds. Keep a small allowance for
// watcher startup and the producer's terminal state settling.
const CAPTURE_MS: i32 = 14_450_000;

fn load(scope: &Hourly, launch: &Reference) -> Result<(Value, Reference, Value)> {
    let state = Path::new(scope.state);
    let row = launch.read()?;
    let invocation = string(&row, "invocation_id")?;
    let profile_ref: Reference = serde_json::from_value(row["profile"].clone())?;
    let admission_ref: Reference = serde_json::from_value(row["admission"].clone())?;
    let plan_ref: Reference = serde_json::from_value(row["guard_plan"].clone())?;
    let guard_ref: Reference = serde_json::from_value(row["active_guard"].clone())?;
    let token_ref: Reference = serde_json::from_value(row["launch_token"].clone())?;
    let release_ref: Reference = serde_json::from_value(row["guard_release_fit"].clone())?;
    let token_root = if scope.unit == EPOCH296_128193392_ADJACENT.unit {
        Path::new("/var/lib/jetstreamer/horizon296-codec-window-128193392-adjacent-tokens-v1").to_path_buf()
    } else if scope.unit == EPOCH296_128207919_ADJACENT.unit {
        Path::new("/var/lib/jetstreamer/horizon296-codec-window-128207919-adjacent-tokens-v1").to_path_buf()
    } else if scope.unit == EPOCH296_128215124_ADJACENT.unit {
        Path::new("/var/lib/jetstreamer/horizon296-codec-window-128215124-adjacent-tokens-v1").to_path_buf()
    } else if scope.unit == EPOCH296_128221989_ADJACENT.unit {
        Path::new("/var/lib/jetstreamer/horizon296-codec-window-128221989-adjacent-tokens-v1").to_path_buf()
    } else if scope.unit == EPOCH296_128229757_ADJACENT.unit {
        Path::new("/var/lib/jetstreamer/horizon296-codec-window-128229757-adjacent-tokens-v1").to_path_buf()
    } else if scope.unit == EPOCH296_128237150_ADJACENT.unit {
        Path::new("/var/lib/jetstreamer/horizon296-codec-window-128237150-adjacent-tokens-v1").to_path_buf()
    } else if scope.unit == EPOCH296_128199943_ADJACENT.unit {
        Path::new("/var/lib/jetstreamer/horizon296-codec-window-128199943-adjacent-tokens-v1").to_path_buf()
    } else {
        state.join("tokens")
    };
    let (profile_name, preflight_name) = if scope.unit == EPOCH296_128199943_ADJACENT.unit {
        ("profile-104G-native.json", "preflight-104G-native.json")
    } else if scope.unit == EPOCH296_128229757_ADJACENT.unit || scope.unit == EPOCH296_128237150_ADJACENT.unit {
        ("profile-guard-bound.json", "preflight-guard-bound.json")
    } else if [EPOCH230_99618434_RETAINED.unit, EPOCH230_99625903_RETAINED.unit].contains(&scope.unit) {
        ("profile.json", "exact-namespace-preflight.json")
    } else {
        ("profile.json", "preflight.json")
    };
    let (profile_path, preflight_path) = if scope.unit == EPOCH230_99633916_DISK.unit {
        (PathBuf::from(EPOCH230_DISK_PROFILE), PathBuf::from(EPOCH230_DISK_PREFLIGHT))
    } else {
        (state.join(profile_name), state.join(preflight_name))
    };
    ensure!(
        row["schema"] == "jetstreamer-historical-performance-launch-receipt-v1"
            && row["epoch"] == scope.epoch
            && row["kind"] == scope.kind
            && row["unit"] == scope.unit
            && row["run_root"] == scope.root
            && row["node_path"] == scope.node
            && row["worker"]["path"] == scope.worker
            && row["worker"]["sha256"] == scope.worker_sha
            && row["launched"] == true
            && row["canonical_epoch_publication_authorized"] == false
            && row["remote_mutations"] == false
            && row["r2_mutations"] == false
            && hex(invocation, 32)
            && row["main_pid"]
                .as_u64()
                .is_some_and(|pid| (2..=u64::from(u32::MAX)).contains(&pid))
            && profile_ref == Reference::new(profile_path, scope.profile_sha)
            && admission_ref.path == state.join(if scope.unit == EPOCH229_99001853_POSTINCIDENT_DISK.unit {"focused-admission.json"} else {"admission.json"})
            && plan_ref.path == state.join("guard-plan.json")
            && release_ref.path == state.join("guard-release-fit.json")
            && token_ref.path == token_root.join(invocation).join("guard-admission.json"),
        "hourly replay launch scope differs"
    );
    let profile = profile_ref.read()?;
    let admission = admission_ref.read()?;
    let plan = plan_ref.read()?;
    let guard = guard_ref.read_guard_sample(&state.join("guard-receipts"))?;
    let token = token_ref.read()?;
    let release = release_ref.read()?;
    ensure!(
        profile[scope.custody_field] == row["bootstrap_custody"]
            && profile["worker"] == row["worker"]
            && admission["schema"] == scope.admission_schema
            && admission["epoch"] == scope.epoch
            && admission["profile"] == row["profile"]
            && admission["bootstrap_custody"] == profile[scope.custody_field]
            && admission["preflight"]
                == json!(Reference::new(
                    preflight_path,
                    scope.preflight_sha
                ))
            && admission["first_slot"] == scope.bootstrap + 1
            && admission["first_recorded_slot"] == scope.first_record
            && admission["last_slot"] == scope.last
            && admission["minimum_free_bytes"] == plan["minimum_free_bytes"]
            && admission["minimum_free_bytes"]
                .as_u64()
                .is_some_and(|bytes| bytes > 0)
            && admission["admitted"] == true
            && admission["publication_authorized"] == false
            && plan["unit"] == scope.unit
            && plan["invocation_id"] == invocation
            && plan["worker_root"] == (if scope.unit == EPOCH229_99001853_POSTINCIDENT_DISK.unit { EPOCH229_99001853_RETAINED_DISK.root } else { scope.root })
            && plan["receipt_directory"] == json!(state.join("guard-receipts"))
            && plan["maximum_root_physical_bytes"] == scope.cap
            && guard["producer_invocation_id"] == invocation
            && guard["producer"]["pid"] == row["main_pid"]
            && guard["producer"]["active"] == "active"
            && guard["guard_sha256"] == profile["guard"]["sha256"]
            && guard["plan_sha256"] == plan_ref.sha256
            && guard["producer_stop_enabled"] == true
            && guard["trip_reason"].is_null()
            && token["unit"] == scope.unit
            && token["invocation_id"] == invocation
            && token["guard_plan"] == row["guard_plan"]
            && token["admission"] == row["admission"]
            && hex(string(&token, "guard_timer_invocation")?, 32)
            && release["schema"] == scope.release_schema
            && release["invocation_id"] == invocation
            && release["roster"] == admission["roster"]
            && release["guard_plan"] == row["guard_plan"]
            && release["publication_authorized"] == false
            && (![EPOCH224_96804790_RETRY.unit, EPOCH224_96813270.unit, EPOCH224_96821478.unit].contains(&scope.unit)
                || (release["scratch_tmpfs_inodes"] == 2_000_000
                    && release["scratch_tmpfs_inodes"] == profile["scratch_tmpfs_inodes"]
                    && release["scratch_tmpfs_free_inodes"].as_u64()
                        .is_some_and(|free| (1_900_001..=2_000_000).contains(&free)))),
        "hourly replay profile, admission, guard or release does not bind the producer"
    );
    if scope.unit == EPOCH296_128186873_HELD.unit {
        bind_held_296_preparation(&profile)?;
    } else if [EPOCH296_128193392_ADJACENT.unit, EPOCH296_128199943_ADJACENT.unit, EPOCH296_128207919_ADJACENT.unit, EPOCH296_128215124_ADJACENT.unit, EPOCH296_128221989_ADJACENT.unit, EPOCH296_128229757_ADJACENT.unit, EPOCH296_128237150_ADJACENT.unit].contains(&scope.unit) {
        bind_adjacent_296_predecessor(scope, &profile)?;
    } else if [EPOCH296_128245311_RETAINED_SPLIT.unit, EPOCH296_128258593_RETAINED_SPLIT.unit].contains(&scope.unit) {
        let extended = scope.unit == EPOCH296_128258593_RETAINED_SPLIT.unit;
        let (positions, blocks, slot, anchor) = if extended {
            (15_554, 15_200, 128_245_311, scope.intermediate[1].1)
        } else {
            (7_393, 7_200, 128_237_150, scope.intermediate[0].1)
        };
        let proof: Reference = serde_json::from_value(profile["predecessor_full_poh"].clone())?;
        let result = proof.read()?;
        let terminal: Reference = serde_json::from_value(profile["predecessor_terminal"].clone())?;
        let prior = terminal.read()?;
        ensure!(
            result["terminal"] == json!(terminal)
                && result["verified"] == true && result["full_poh_verified"] == true
                && result["positions"] == positions && result["blocks"] == blocks
                && prior["last_slot"] == slot && prior["state"] == "checkpoint-verified"
                && prior["guard_drained"] == true && prior["producer_drained"] == true
                && checkpoint_message(&serde_json::from_value(
                    prior["private_output"]["terminal_checkpoint"].clone()
                )?) == anchor,
            "retained epoch 296 predecessor checkpoint differs",
        );
    } else if [EPOCH296_128301969_DIRECT_SPLIT.unit, EPOCH296_128311552_DIRECT_SPLIT.unit, EPOCH296_128311552_DIRECT_SPLIT_RETRY.unit].contains(&scope.unit) {
        let (prior_scope, positions, blocks) = if [EPOCH296_128311552_DIRECT_SPLIT.unit, EPOCH296_128311552_DIRECT_SPLIT_RETRY.unit].contains(&scope.unit) {
            (&EPOCH296_128301969_DIRECT_SPLIT, 14_780, 14_400)
        } else {
            (&EPOCH296_128287189_DIRECT_SPLIT, 13_312, 13_000)
        };
        let predecessor: Reference = serde_json::from_value(profile["predecessor_terminal"].clone())?;
        let verification: Reference = serde_json::from_value(profile["predecessor_full_poh"].clone())?;
        let prior = predecessor.read()?;
        let verified = verification.read()?;
        ensure!(
            predecessor.path == Path::new(prior_scope.state).join("terminal.json")
                && prior["schema"] == prior_scope.terminal_schema
                && prior["last_slot"] == scope.bootstrap
                && prior["state"] == "checkpoint-verified"
                && prior["producer_drained"] == true && prior["guard_drained"] == true
                && prior["publication_authorized"] == false
                && verified["terminal"] == json!(predecessor)
                && verified["producer_invocation"] == prior["invocation_id"]
                && verified["positions"] == positions && verified["blocks"] == blocks
                && verified["verified"] == true && verified["full_poh_verified"] == true
                && verified["publication_authorized"] == false,
            "epoch 296 replay lacks its verified predecessor Bank and full PoH proof",
        );
    } else if scope.unit == EPOCH296_128287189_DIRECT_SPLIT.unit {
        verify_direct_296_recovered_predecessor(&profile)?;
    } else if scope.unit == EPOCH296_128273877_DIRECT_SPLIT.unit {
        let predecessor: Reference = serde_json::from_value(profile["predecessor_terminal"].clone())?;
        let verification: Reference = serde_json::from_value(profile["predecessor_full_poh"].clone())?;
        let prior = predecessor.read()?;
        let verified = verification.read()?;
        ensure!(
            predecessor.sha256 == "7cea54c68d9e7d9c5bcd0140d8234108404bb8d73dcdce497d3c9382efbc55c0"
                && prior["last_slot"] == scope.bootstrap
                && prior["state"] == "checkpoint-verified"
                && prior["producer_drained"] == true && prior["guard_drained"] == true
                && verified["terminal"] == json!(predecessor)
                && verified["producer_invocation"] == prior["invocation_id"]
                && verified["positions"] == 28_836 && verified["blocks"] == 28_200
                && verified["verified"] == true && verified["full_poh_verified"] == true
                && verified["publication_authorized"] == false,
            "direct epoch 296 replay lacks the exact prior Bank and full PoH proof",
        );
    }
    if [EPOCH264_CHECKPOINT.unit, EPOCH264_CHECKPOINT_RETRY.unit, EPOCH264_CHECKPOINT_LARGER.unit, EPOCH264_CHECKPOINT_SCRATCH384.unit, EPOCH264_CHECKPOINT_ADJACENT.unit, EPOCH264_CHECKPOINT_RETAINED.unit, EPOCH264_CHECKPOINT_RETAINED_114079612.unit, EPOCH264_CHECKPOINT_RETAINED_114079612_OOM_RETRY.unit, EPOCH230_99587581_ADJACENT.unit, EPOCH230_99595323_ADJACENT.unit, EPOCH230_99603083_ADJACENT.unit, EPOCH230_99610874_ADJACENT.unit, EPOCH230_99610874_TRACE.unit, EPOCH230_99610874_REPAIR.unit, EPOCH230_99610874_COLD_CURSOR_RETRY.unit, EPOCH230_99610874_SCRATCH_RETRY.unit, EPOCH230_99610874_SCRATCH_RETRY_V4.unit, EPOCH230_99618434_RETAINED.unit, EPOCH230_99625903_RETAINED.unit, EPOCH296_128245311_RETAINED_SPLIT.unit, EPOCH296_128258593_RETAINED_SPLIT.unit, EPOCH296_128273877_DIRECT_SPLIT.unit, EPOCH296_128287189_DIRECT_SPLIT.unit, EPOCH296_128301969_DIRECT_SPLIT.unit, EPOCH296_128311552_DIRECT_SPLIT.unit, EPOCH296_128311552_DIRECT_SPLIT_RETRY.unit].contains(&scope.unit) {
        let startup_ref: Reference = serde_json::from_value(release["startup_release"].clone())?;
        let startup = startup_ref.read()?;
        let startup_sample_ref: Reference = serde_json::from_value(startup["source_sample"].clone())?;
        let startup_sample = startup_sample_ref.read_guard_sample(&state.join("guard-receipts"))?;
        let published_ref: Reference = serde_json::from_value(startup["published_sample"].clone())?;
        ensure!(
            startup_ref.path == state.join("startup-release.json")
                && startup["guard_plan"] == row["guard_plan"]
                && startup["producer"]["unit"] == scope.unit
                && startup["producer"]["producer_invocation_id"] == invocation
                && startup["producer"]["main_pid"] == row["main_pid"]
                && startup["timer"]["Id"] == scope.timer
                && startup["timer"]["InvocationID"] == token["guard_timer_invocation"]
                && startup["timer"]["Triggers"] == scope.guard
                && published_ref.path == state.join("startup").join(invocation).join("guard-sample.json")
                && published_ref.sha256 == startup_sample_ref.sha256
                && published_ref.read()? == startup_sample
                && startup_sample["producer_invocation_id"] == invocation
                && startup_sample["plan_sha256"] == plan_ref.sha256
                && startup_sample["guard_sha256"] == profile["guard"]["sha256"]
                && startup_sample["trip_reason"].is_null()
                && startup_sample["producer_stop_enabled"] == true
                && startup_sample["epoch227_startup"]["main_pid"] == row["main_pid"]
                && plan["filesystem"] == "/home/ubuntu"
                && plan["epoch227_split_storage"]["maximum_scratch_used_bytes"] ==
                    if [EPOCH264_CHECKPOINT_RETAINED.unit, EPOCH264_CHECKPOINT_RETAINED_114079612.unit, EPOCH264_CHECKPOINT_RETAINED_114079612_OOM_RETRY.unit].contains(&scope.unit) {
                        (288_u64 << 30) - (64 << 20)
                    } else if [EPOCH264_CHECKPOINT_SCRATCH384.unit, EPOCH264_CHECKPOINT_ADJACENT.unit].contains(&scope.unit) {
                        (384_u64 << 30) - (64 << 20)
                    } else if scope.unit == EPOCH264_CHECKPOINT_LARGER.unit {
                        (256_u64 << 30) - (64 << 20)
                    } else if [EPOCH264_CHECKPOINT.unit, EPOCH264_CHECKPOINT_RETRY.unit].contains(&scope.unit) {
                        (96_u64 << 30) - (64 << 20)
                    } else if [EPOCH296_128273877_DIRECT_SPLIT.unit, EPOCH296_128287189_DIRECT_SPLIT.unit, EPOCH296_128301969_DIRECT_SPLIT.unit, EPOCH296_128311552_DIRECT_SPLIT.unit, EPOCH296_128311552_DIRECT_SPLIT_RETRY.unit].contains(&scope.unit) {
                        (144_u64 << 30) - (64 << 20)
                    } else if scope.unit == EPOCH296_128258593_RETAINED_SPLIT.unit {
                        (192_u64 << 30) - (64 << 20)
                    } else if scope.unit == EPOCH296_128245311_RETAINED_SPLIT.unit {
                        (128_u64 << 30) - (64 << 20)
                    } else if scope.unit == EPOCH230_99625903_RETAINED.unit { (384_u64 << 30) - (64 << 20) } else if scope.unit == EPOCH230_99618434_RETAINED.unit { (256_u64 << 30) - (64 << 20) } else if scope.unit == EPOCH230_99610874_SCRATCH_RETRY_V4.unit { (144_u64 << 30) - (64 << 20) } else if scope.unit == EPOCH230_99610874_SCRATCH_RETRY.unit { (112_u64 << 30) - (64 << 20) } else if [EPOCH230_99595323_ADJACENT.unit, EPOCH230_99603083_ADJACENT.unit, EPOCH230_99610874_ADJACENT.unit, EPOCH230_99610874_TRACE.unit, EPOCH230_99610874_REPAIR.unit, EPOCH230_99610874_COLD_CURSOR_RETRY.unit].contains(&scope.unit) { (96_u64 << 30) - (64 << 20) } else { 137_371_844_608_u64 },
            "focused split replay lacks its exact guarded startup release"
        );
    }

    if [EPOCH230_99633916_DISK.unit, EPOCH230_99649822_STOCK_DISK.unit, EPOCH230_99657573_STOCK_DISK.unit, EPOCH230_99665644_STOCK_DISK.unit, EPOCH230_99689371_RETAINED_DISK.unit, EPOCH230_99689371_RETRY_RETAINED_DISK.unit, EPOCH230_99698428_RETAINED_DISK.unit, EPOCH230_99681184_RETAINED_DISK.unit, EPOCH230_99673304_STOCK_DISK.unit, EPOCH212_91642648_RECOVERED_DISK.unit, EPOCH212_91649763_RETAINED_DISK.unit, EPOCH212_91656907_RETAINED_DISK.unit, EPOCH212_91664048_RETAINED_DISK.unit, EPOCH212_91671049_RETAINED_DISK.unit, EPOCH212_91685157_RETAINED_DISK.unit, EPOCH212_91692166_RETAINED_DISK.unit, EPOCH212_91692166_RETAINED_DISK_V2.unit, EPOCH212_91677935_RETAINED_DISK.unit, EPOCH264_114121424_STANDALONE_DISK.unit, EPOCH264_114128536_STANDALONE_DISK.unit, EPOCH264_114149276_RETRY_RETAINED_DISK.unit, EPOCH264_114149276_STARTUP3_RETAINED_DISK.unit, EPOCH264_114156709_RETAINED_DISK.unit, EPOCH264_114149276_RETAINED_DISK.unit, EPOCH264_114141852_RETAINED_DISK.unit, EPOCH264_114135306_STANDALONE_DISK.unit, EPOCH230_99641735_CORRECTED.unit, EPOCH230_99641735_STOCK_DISK.unit, EPOCH264_CHECKPOINT_RETAINED_114079612_DISK.unit, EPOCH264_CHECKPOINT_RETAINED_114086812_DISK.unit, EPOCH229_98986209_STANDALONE_DISK.unit, EPOCH229_98986209_CAUSAL_DISK.unit, EPOCH229_98986209_LATER_CAUSAL_DISK.unit, EPOCH229_98986209_THIRD_CAUSAL_DISK.unit, EPOCH229_98986209_FOURTH_CAUSAL_DISK.unit, EPOCH229_98994104_RETAINED_DISK.unit, EPOCH229_98994104_FIFTH_DISK.unit, EPOCH229_98994104_SIXTH_DISK.unit, EPOCH229_99001853_RETAINED_DISK.unit, EPOCH229_99001853_POSTINCIDENT_DISK.unit, EPOCH229_98986209_TRACE_DISK.unit, EPOCH264_114114098_STANDALONE_DISK.unit, EPOCH264_114114098_RETRY_DISK.unit, EPOCH266_115121901_STANDALONE_DISK.unit, EPOCH266_115121901_RECORDER_DISK.unit, EPOCH266_115127248_RECORDER_DISK.unit, EPOCH266_115133733_RECORDER_DISK.unit, EPOCH266_115139016_RECORDER_DISK.unit,EPOCH266_115155416_RETAINED_DISK.unit, EPOCH266_115161723_RETAINED_DISK.unit, EPOCH266_115167580_RETAINED_DISK.unit, EPOCH266_115174703_RETAINED_DISK.unit, EPOCH266_115150480_RETAINED_DISK.unit, EPOCH266_115143762_RETAINED_DISK.unit].contains(&scope.unit) {
        let startup_ref: Reference = serde_json::from_value(release["startup_release"].clone())?;
        let startup = startup_ref.read()?;
        let held_ref: Reference = serde_json::from_value(startup["source_sample"].clone())?;
        let held = held_ref.read_guard_sample(&state.join("guard-receipts"))?;
        let published: Reference = serde_json::from_value(startup["published_sample"].clone())?;
        ensure!(
            startup_ref.path == state.join("startup-release.json")
                && startup["guard_plan"] == row["guard_plan"]
                && startup["producer"]["unit"] == scope.unit
                && startup["producer"]["producer_invocation_id"] == invocation
                && startup["producer"]["main_pid"] == row["main_pid"]
                && startup["timer"]["InvocationID"] == token["guard_timer_invocation"]
                && startup["timer"]["Triggers"] == scope.guard
                && startup["disk_layout"]["filesystem"] == "ext4"
                && published.path == state.join("startup").join(invocation).join("guard-sample.json")
                && published.sha256 == held_ref.sha256
                && published.read()? == held
                && held["producer_invocation_id"] == invocation
                && held["plan_sha256"] == plan_ref.sha256 && held["guard_sha256"] == profile["guard"]["sha256"]
                && held["trip_reason"].is_null() && held["producer_stop_enabled"] == true
                && plan["filesystem"] == "/home/ubuntu" && plan["epoch227_split_storage"].is_null(),
            "disk collector lacks its exact ext4 startup and invocation-bound guard"
        );
        if scope.unit==EPOCH229_99001853_POSTINCIDENT_DISK.unit {
            let scope_ref:Reference=serde_json::from_value(row["runner_plan"].clone())?;
            let s=scope_ref.read()?;
            let attempt_ref:Reference=serde_json::from_value(startup["attempt"].clone())?;
            let attempt=attempt_ref.read()?;
            let guard_token:Reference=serde_json::from_value(startup["guard_admission"].clone())?;
            let accepted=guard_token.read()?;
            let first:Reference=serde_json::from_value(accepted["alias"].clone())?;
            let alias=first.read()?;
            ensure!(scope_ref.path==state.join("scope.json") && startup["scope"]==row["runner_plan"]
                && s["phase"]=="production" && s["runtime_profile"]==row["profile"]
                && s["release"]==row["release"] && s["argv"]==profile["argv"]
                && s["replay_admitted"]==true && s["parent_rehearsal"]==profile["parent_rehearsal"]
                && s["host_identity"]==alias["view"]["host_identity"]
                && alias["view"]["root"]["target"]==plan["worker_root"]
                && alias["view"]["root"]["root"]==scope.root
                && alias["invocation"]==held["guard_invocation_id"]
                && alias["scope_sha256"]==scope_ref.sha256
                && guard_token.path==state.join("guard-admission.json")
                && accepted["timer"]["InvocationID"]==token["guard_timer_invocation"]
                && accepted["sample"]["sha256"]==held_ref.sha256 && accepted["plan"]==row["guard_plan"]
                && accepted["admission"]==startup["cold_admission"] && accepted["admission"]==s["admission"]
                && attempt_ref.path==state.join("attempt-attested.json")
                && attempt["invocation"]==invocation && attempt["pid"]==row["main_pid"]
                && attempt["ticks"]==row["process_start_ticks"] && attempt["argv"]==profile["argv"]
                && attempt["scope_sha256"]==scope_ref.sha256 && attempt["release"]==startup["guard_admission"],
                "V5 alias, production decision or invocation differs");
        }
    }
    Ok((row, token_ref, token))
}

fn verify_direct_296_recovered_predecessor(profile: &Value) -> Result<()> {
    let predecessor: Reference = serde_json::from_value(profile["predecessor_terminal"].clone())?;
    let verification: Reference = serde_json::from_value(profile["predecessor_full_poh"].clone())?;
    let prior_scope = &EPOCH296_128273877_DIRECT_SPLIT;
    let root = Path::new(prior_scope.state);
    let prior = predecessor.read()?;
    let verified = verification.read()?;
    let rejected: Reference = serde_json::from_value(prior["supersedes_terminal"].clone())?;
    let rejection = rejected.read()?;
    ensure!(
        predecessor.path == root.join("terminal-cursor-recovery.json")
            && rejected.path == root.join("terminal.json")
            && prior["schema"] == prior_scope.terminal_schema
            && prior["last_slot"] == EPOCH296_128287189_DIRECT_SPLIT.bootstrap
            && prior["state"] == "checkpoint-verified"
            && prior["producer_drained"] == true && prior["guard_drained"] == true
            && prior["publication_authorized"] == false
            && rejection["schema"] == prior["schema"]
            && rejection["state"] == "failed-needs-repair"
            && rejection["failure"] == "restored epoch 296 bootstrap Bank differs from the verified predecessor"
            && rejection["invocation_id"] == prior["invocation_id"]
            && rejection["launch"] == prior["launch"]
            && rejection["pid1_exit"] == prior["pid1_exit"]
            && verification.path == root.join("verification-run-v1/completion.json")
            && verified["terminal"] == json!(predecessor)
            && verified["producer_invocation"] == prior["invocation_id"]
            && verified["archive"] == prior["private_output"]["archive"]
            && verified["positions"] == 15_284 && verified["blocks"] == 14_900
            && verified["verified"] == true && verified["full_poh_verified"] == true
            && verified["publication_authorized"] == false,
        "adjacent epoch 296 replay lacks the exact recovered predecessor Bank and full PoH proof",
    );
    Ok(())
}

pub(super) fn check_296_recovered_predecessor(profile_sha: &str) -> Result<Value> {
    let scope = &EPOCH296_128287189_DIRECT_SPLIT;
    ensure!(scope.profile_sha == profile_sha, "unexpected epoch 296 successor profile");
    let profile = Reference::new(Path::new(scope.state).join("profile.json"), profile_sha);
    verify_direct_296_recovered_predecessor(&profile.read()?)?;
    Ok(json!({"profile": profile, "verified_predecessor": true, "publication_authorized": false}))
}

fn authorize_manifest(scope: &Hourly, manifest: &HistoricalSegmentManifest) -> Result<()> {
    let revision = if scope.unit == EPOCH230_99633916_DISK.unit {
        epoch230_99633916::validate_runtime_provenance(scope, manifest)?;
        epoch230_99633916::UPSTREAM_REVISION
    } else {
        scope.revision
    };
    ensure!(
        manifest.epoch == scope.epoch
            && manifest.output_slot_start == scope.first_record
            && manifest.output_slot_count == scope.last - scope.first_record + 1
            && manifest.bootstrap.slot == scope.bootstrap
            && manifest.bootstrap.accounts_hash == scope.bootstrap_accounts
            && manifest.bootstrap.last_blockhash == scope.bootstrap_block
            && manifest.bootstrap.slot_complete
            && manifest.terminal.slot == scope.last
            && manifest.terminal.accounts_hash == scope.terminal_accounts
            && manifest.terminal.last_blockhash == scope.terminal_block
            && manifest.terminal.slot_complete
            && manifest.runtime.runtime_profile == scope.runtime
            && manifest.runtime.runtime_revision == revision
            && manifest.runtime.runtime_admission == SegmentRuntimeAdmission::Candidate
            && manifest.runtime.genesis_hash == GENESIS
            && sha256_hex_string(&manifest.worker_executable_sha256) == scope.worker_sha,
        "hourly replay manifest does not bind the recorded extent, bootstrap, worker and checkpoint"
    );
    Ok(())
}

fn check_native_events(
    scope: &Hourly,
    rows: &[Value],
    producer: &exit::Producer<'_>,
    boot: &str,
    captured: &UnitState,
    manifest: &HistoricalSegmentManifest,
    manifest_path: &Path,
) -> Result<()> {
    ensure!(
        rows.len() == 4 + scope.intermediate.len(),
        "unexpected count of hourly replay checkpoint and archive markers"
    );
    let pid = producer.pid.to_string();
    let group = format!("/system.slice/{}", scope.unit);
    let mut previous = state_timestamp(captured, "ExecMainStartTimestampMonotonic")?;
    let exit = state_timestamp(captured, "ExecMainExitTimestampMonotonic")?;
    let mut markers = vec![
        (
            "jetstreamer_node::historical_replay",
            checkpoint_message(&manifest.bootstrap),
        ),
        (
            "jetstreamer_node::historical_replay",
            checkpoint_message(&manifest.terminal),
        ),
        (
            "jetstreamer_node",
            "snapshot verification complete".to_owned(),
        ),
        (
            "jetstreamer_node",
            format!(
                "published verified historical segment evidence {}",
                manifest_path.display()
            ),
        ),
    ];
    markers.splice(
        1..1,
        scope.intermediate.iter().map(|(_, message)| ("jetstreamer_node::historical_replay", (*message).to_owned())),
    );
    for (row, (module, message)) in rows.iter().zip(markers) {
        let stamp = timestamp(row)?;
        let (prefix, body) = string(row, "MESSAGE")?
            .split_once("] ")
            .context("missing native log prefix")?;
        ensure!(
            row["_SYSTEMD_UNIT"] == scope.unit
                && row["_SYSTEMD_INVOCATION_ID"] == producer.invocation
                && row["_SYSTEMD_CGROUP"] == group
                && row["_PID"] == pid
                && row["_UID"] == "1000"
                && row["_EXE"] == json!(producer.node)
                && row["_BOOT_ID"] == boot
                && previous < stamp
                && stamp < exit
                && prefix.starts_with('[')
                && prefix.ends_with(&format!(" INFO  {module}"))
                && body == message,
            "foreign or out-of-order hourly replay native marker: {message}"
        );
        previous = stamp;
    }
    Ok(())
}

fn output(
    scope: &Hourly,
    launch: &Value,
    producer: &exit::Producer<'_>,
    boot: &str,
    captured: &UnitState,
) -> Result<Value> {
    let archive_path = Path::new(scope.root).join(scope.archive);
    let manifest_path = archive_path.with_extension("jet.segment.json");
    ensure!(
        !archive_path.with_extension("jet.sha256").try_exists()?,
        "private hourly replay output has a canonical checksum sidecar"
    );
    let (archive, archive_id) = open_source(&archive_path)?;
    let (manifest_file, manifest_id) = open_source(&manifest_path)?;
    let manifest_bytes = read_small(&manifest_file, manifest_id)?;
    let manifest: HistoricalSegmentManifest = serde_json::from_slice(&manifest_bytes)?;
    authorize_manifest(scope, &manifest)?;
    if [EPOCH230_99649822_STOCK_DISK.unit, EPOCH230_99657573_STOCK_DISK.unit, EPOCH230_99665644_STOCK_DISK.unit, EPOCH230_99689371_RETAINED_DISK.unit, EPOCH230_99689371_RETRY_RETAINED_DISK.unit, EPOCH230_99698428_RETAINED_DISK.unit, EPOCH230_99681184_RETAINED_DISK.unit, EPOCH230_99673304_STOCK_DISK.unit, EPOCH212_91642648_RECOVERED_DISK.unit, EPOCH212_91649763_RETAINED_DISK.unit, EPOCH212_91656907_RETAINED_DISK.unit, EPOCH212_91664048_RETAINED_DISK.unit, EPOCH212_91671049_RETAINED_DISK.unit, EPOCH212_91685157_RETAINED_DISK.unit, EPOCH212_91692166_RETAINED_DISK.unit, EPOCH212_91692166_RETAINED_DISK_V2.unit, EPOCH212_91677935_RETAINED_DISK.unit, EPOCH264_114121424_STANDALONE_DISK.unit, EPOCH264_114128536_STANDALONE_DISK.unit, EPOCH264_114149276_RETRY_RETAINED_DISK.unit, EPOCH264_114149276_STARTUP3_RETAINED_DISK.unit, EPOCH264_114156709_RETAINED_DISK.unit, EPOCH264_114149276_RETAINED_DISK.unit, EPOCH264_114141852_RETAINED_DISK.unit, EPOCH264_114135306_STANDALONE_DISK.unit, EPOCH230_99641735_CORRECTED.unit, EPOCH230_99641735_STOCK_DISK.unit, EPOCH229_98986209_STANDALONE_DISK.unit, EPOCH229_98986209_CAUSAL_DISK.unit, EPOCH229_98986209_LATER_CAUSAL_DISK.unit, EPOCH229_98986209_THIRD_CAUSAL_DISK.unit, EPOCH229_98986209_FOURTH_CAUSAL_DISK.unit, EPOCH229_98994104_RETAINED_DISK.unit, EPOCH229_98994104_FIFTH_DISK.unit, EPOCH229_98994104_SIXTH_DISK.unit, EPOCH229_99001853_RETAINED_DISK.unit, EPOCH229_99001853_POSTINCIDENT_DISK.unit, EPOCH229_98986209_TRACE_DISK.unit, EPOCH264_114114098_STANDALONE_DISK.unit, EPOCH264_114114098_RETRY_DISK.unit, EPOCH266_115121901_STANDALONE_DISK.unit, EPOCH266_115121901_RECORDER_DISK.unit, EPOCH266_115127248_RECORDER_DISK.unit, EPOCH266_115133733_RECORDER_DISK.unit, EPOCH266_115139016_RECORDER_DISK.unit,EPOCH266_115155416_RETAINED_DISK.unit, EPOCH266_115161723_RETAINED_DISK.unit, EPOCH266_115167580_RETAINED_DISK.unit, EPOCH266_115174703_RETAINED_DISK.unit, EPOCH266_115150480_RETAINED_DISK.unit, EPOCH266_115143762_RETAINED_DISK.unit].contains(&scope.unit) {
        let profile: Reference = serde_json::from_value(launch["profile"].clone())?;
        let witness: Reference = serde_json::from_value(profile.read()?["bootstrap_bank_witness"].clone())?;
        let proof = witness.read()?;
        ensure!(
            (if scope.unit != EPOCH230_99641735_STOCK_DISK.unit {
                proof["result"]["comparison"]["consensus_match"] == true
            } else {
                proof["consensus_match"] == true
            })
                && proof["producer_drained"] == true && proof["guard_drained"] == true
                && proof["publication_authorized"] == false
                && serde_json::to_value(&manifest.bootstrap)? == proof["result"]["checkpoint"],
            "stock ext4 output does not begin at the independently verified restored Bank cursor"
        );
    }

    if scope.unit == EPOCH230_99633916_DISK.unit {
        epoch230_99633916::validate_exact_output(&manifest, &manifest_bytes, archive_id.bytes)?;
    }
    if [EPOCH296_128273877_DIRECT_SPLIT.unit, EPOCH296_128287189_DIRECT_SPLIT.unit, EPOCH296_128301969_DIRECT_SPLIT.unit, EPOCH296_128311552_DIRECT_SPLIT.unit, EPOCH296_128311552_DIRECT_SPLIT_RETRY.unit]
        .contains(&scope.unit)
    {
        let profile: Reference = serde_json::from_value(launch["profile"].clone())?;
        let predecessor: Reference =
            serde_json::from_value(profile.read()?["predecessor_terminal"].clone())?;
        let verified = predecessor.read()?;
        let prior = serde_json::from_value(verified["private_output"]["terminal_checkpoint"].clone())?;
        verify_direct_296_bootstrap(&manifest, prior)?;
    }
    let checkpoints: Vec<_> = scope.intermediate.iter().map(|(slot, _)| *slot).collect();
    let events = producer_events_with_checkpoints(
        scope.unit, producer.invocation, scope.bootstrap, &checkpoints, scope.last,
    )?;
    check_native_events(
        scope,
        &events,
        producer,
        boot,
        captured,
        &manifest,
        &manifest_path,
    )?;
    ensure!(
        native_archive(
            &archive_path,
            &manifest_path,
            &archive,
            archive_id,
            &manifest_file,
            manifest_id
        )? == manifest,
        "native hourly replay validator opened a different manifest"
    );
    verify_archive_terminal(&archive, &manifest)?;
    unchanged(&archive_path, &archive, archive_id)?;
    unchanged(&manifest_path, &manifest_file, manifest_id)?;
    let corrected_evidence = if scope.unit == EPOCH230_99641735_CORRECTED.unit {
        Some(hourly230_99641735_corrected::verify(&manifest, &archive_path, archive_id, producer, boot, &events)?)
    } else {
        None
    };
    let mut report = json!({
        "archive": {"path": archive_path, "sha256": sha256_hex_string(&manifest.archive_sha256), "identity": archive_id},
        "manifest": {"path": manifest_path, "sha256": digest(&manifest_bytes), "identity": manifest_id},
        "bootstrap_checkpoint": manifest.bootstrap,
        "terminal_checkpoint": manifest.terminal,
        "native_events": events,
        "native_manifest_complete_verified": true,
        "independent_full_poh_verified": false,
    });
    if scope.unit == EPOCH229_98986209_CAUSAL_DISK.unit {
        report["causal_229_evidence"] = hourly229_causal::verify(&archive_path, archive_id, producer, boot, &events, launch)?;
    }
    if scope.unit == EPOCH229_98986209_LATER_CAUSAL_DISK.unit {
        report["causal_229_evidence"] = hourly229_later_causal::verify(&archive_path, archive_id, producer, boot, &events, launch)?;
    }
    if scope.unit == EPOCH229_98986209_THIRD_CAUSAL_DISK.unit {
        report["causal_229_evidence"] = hourly229_third_causal::verify(&archive_path, archive_id, producer, boot, &events, launch)?;
    }
    if scope.unit == EPOCH229_98986209_FOURTH_CAUSAL_DISK.unit {
        report["causal_229_evidence"] = hourly229_fourth_causal::verify(&archive_path, archive_id, producer, boot, &events, launch)?;
    }
    if scope.unit == EPOCH229_98994104_RETAINED_DISK.unit {
        report["causal_229_evidence"] = hourly229_retained_causal::verify(&archive_path, archive_id, producer, boot, &events, launch)?;
    }
    if scope.unit == EPOCH229_98994104_FIFTH_DISK.unit {
        report["causal_229_evidence"] = hourly229_fifth_causal::verify(&archive_path, archive_id, producer, boot, &events, launch)?;
    }
    if scope.unit == EPOCH229_98994104_SIXTH_DISK.unit {
        report["causal_229_evidence"] = hourly229_sixth_causal::verify(&archive_path, archive_id, producer, boot, &events, launch)?;
    }
    if scope.unit == EPOCH229_99001853_RETAINED_DISK.unit {
        report["causal_229_evidence"] = hourly229_99001853_causal::verify(&archive_path, archive_id, producer, boot, &events, launch)?;
    }
    if scope.unit == EPOCH229_99001853_POSTINCIDENT_DISK.unit {
        report["causal_229_evidence"] = hourly229_99001853_causal_v5::verify(&archive_path, archive_id, producer, boot, &events, launch)?;
    }
    if let Some(evidence) = corrected_evidence {
        report["corrected_230_evidence"] = evidence;
    }
    if scope.unit == EPOCH266_115121901_RECORDER_DISK.unit {
        report["recorder_266_evidence"] = hourly266_115121901_recorder::verify(&manifest, &archive_path, archive_id)?;
    }
    if scope.unit == EPOCH266_115127248_RECORDER_DISK.unit {
        let seam = Reference::new(
            "/var/lib/jetstreamer/horizon266-115127248-recorder-disk-v1/bootstrap-continuity.json",
            "7f025f2f8e5a3524c1cc1ca05e10679ee9df648b1e2e209e95b4a534af3a5280",
        );
        let continuity = seam.read()?;
        let predecessor: Reference = serde_json::from_value(continuity["predecessor"]["terminal"].clone())?;
        let prior = predecessor.read()?;
        let warm = &prior["private_output"]["terminal_checkpoint"];
        ensure!(
            prior["producer_drained"] == true && prior["guard_drained"] == true
                && prior["state"] == "checkpoint-verified"
                && warm == &continuity["bootstrap_checkpoint"]
                && warm["next_write_version"] == 188_134_174_978_u64 && warm["write_count"] == 1_621
                && json!(&manifest.bootstrap) == continuity["worker_restored_checkpoint"],
            "epoch 266 predecessor or independently restored Bank changed",
        );
        verify_adjacent266_manifest(&manifest, serde_json::from_value(warm.clone())?)?;
        report["adjacent_266_boundary"] = json!({
            "continuity": seam, "predecessor": predecessor, "matching_consensus_fields": 8,
            "warm_cursor": 188_134_174_978_u64, "restored_cursor": 188_138_669_098_u64,
            "common_output_positions": 0, "normalized_archive_join_verified": false,
        });
    }
    if scope.unit == EPOCH266_115133733_RECORDER_DISK.unit {
        let seam = Reference::new(
            "/var/lib/jetstreamer/horizon266-115133733-recorder-disk-v1/bootstrap-continuity.json",
            "2e36cc9b661b4e14c12a001baed91f44748b6ac24d0ce12c3a4b63ccd088d5cb",
        );
        let continuity = seam.read()?;
        let predecessor: Reference = serde_json::from_value(continuity["predecessor"]["terminal"].clone())?;
        let prior = predecessor.read()?;
        let warm = &prior["private_output"]["terminal_checkpoint"];
        ensure!(
            prior["producer_drained"] == true && prior["guard_drained"] == true
                && prior["state"] == "checkpoint-verified"
                && warm == &continuity["bootstrap_checkpoint"]
                && warm["next_write_version"] == 188_159_712_781_u64 && warm["write_count"] == 1_589
                && json!(&manifest.bootstrap) == continuity["worker_restored_checkpoint"],
            "epoch 266 predecessor or independently restored Bank changed",
        );
        verify_next266_manifest(&manifest, serde_json::from_value(warm.clone())?)?;
        report["adjacent_266_boundary"] = json!({
            "continuity": seam, "predecessor": predecessor, "matching_consensus_fields": 8,
            "warm_cursor": 188_159_712_781_u64, "restored_cursor": 188_164_248_568_u64,
            "common_output_positions": 0, "normalized_archive_join_verified": false,
        });
    }
    if scope.unit == EPOCH266_115139016_RECORDER_DISK.unit {
        let seam = Reference::new(
            "/var/lib/jetstreamer/horizon266-115139016-recorder-disk-v1/bootstrap-continuity.json",
            "76234e40756a6346501ebb32186c1abc4b61b71e27e34a1b585477632f1f6aee",
        );
        let continuity = seam.read()?;
        let predecessor: Reference = serde_json::from_value(continuity["predecessor"]["terminal"].clone())?;
        let prior = predecessor.read()?;
        let warm = &prior["private_output"]["terminal_checkpoint"];
        ensure!(
            prior["producer_drained"] == true && prior["guard_drained"] == true
                && prior["state"] == "checkpoint-verified"
                && warm == &continuity["bootstrap_checkpoint"]
                && warm["next_write_version"] == 188_191_376_711_u64 && warm["write_count"] == 1_559
                && json!(&manifest.bootstrap) == continuity["worker_restored_checkpoint"],
            "epoch 266 predecessor or independently restored Bank changed",
        );
        verify_following266_manifest(&manifest, serde_json::from_value(warm.clone())?)?;
        report["adjacent_266_boundary"] = json!({
            "continuity": seam, "predecessor": predecessor, "matching_consensus_fields": 8,
            "warm_cursor": 188_191_376_711_u64, "restored_cursor": 188_195_934_302_u64,
            "common_output_positions": 0, "normalized_archive_join_verified": false,
        });
    }
    Ok(report)
}

fn verify_adjacent266_manifest(
    manifest: &HistoricalSegmentManifest,
    warm: SegmentCheckpointSummary,
) -> Result<()> {
    ensure!(
        manifest.output_slot_start == 115_121_902 && warm.slot == 115_121_901
            && warm.next_write_version == 188_134_174_978 && warm.write_count == 1_621
            && manifest.bootstrap.next_write_version == 188_138_669_098
            && manifest.bootstrap.write_count == 0
            && manifest.runtime.generation_profile
                == "jetstreamer-node/0.9.0/old-faithful-to-horizon-v2@6763de72d34a2fbb146401b6cca330d8e19f657a"
            && manifest.bootstrap_archive_sha256.is_none_or(|hash|
                sha256_hex_string(&hash) == "1b4fff9be7ee381af82fa7f9f55584bf293f378c949f228cc93a66bc53e07b13"),
        "epoch 266 recorder generation, snapshot or raw boundary cursor differs",
    );
    verify_direct_296_bootstrap(manifest, warm)
}

fn verify_next266_manifest(
    manifest: &HistoricalSegmentManifest,
    warm: SegmentCheckpointSummary,
) -> Result<()> {
    authorize_manifest(&EPOCH266_115133733_RECORDER_DISK, manifest)?;
    ensure!(
        manifest.output_slot_start == 115_127_249 && warm.slot == 115_127_248
            && warm.next_write_version == 188_159_712_781 && warm.write_count == 1_589
            && manifest.bootstrap.next_write_version == 188_164_248_568
            && manifest.bootstrap.write_count == 0
            && manifest.runtime.generation_profile
                == "jetstreamer-node/0.9.0/old-faithful-to-horizon-v2@6763de72d34a2fbb146401b6cca330d8e19f657a"
            && manifest.bootstrap_archive_sha256.is_none_or(|hash|
                sha256_hex_string(&hash) == "2bd187017ca8499a9cee5b5d04c2e28d5c1a47d1ecddeeccfbe42ea09e2d7c15"),
        "epoch 266 recorder generation, snapshot or raw boundary cursor differs",
    );
    verify_direct_296_bootstrap(manifest, warm)
}

fn verify_following266_manifest(
    manifest: &HistoricalSegmentManifest,
    warm: SegmentCheckpointSummary,
) -> Result<()> {
    authorize_manifest(&EPOCH266_115139016_RECORDER_DISK, manifest)?;
    ensure!(
        manifest.output_slot_start == 115_133_734 && warm.slot == 115_133_733
            && warm.next_write_version == 188_191_376_711 && warm.write_count == 1_559
            && manifest.bootstrap.next_write_version == 188_195_934_302
            && manifest.bootstrap.write_count == 0
            && manifest.runtime.generation_profile
                == "jetstreamer-node/0.9.0/old-faithful-to-horizon-v2@6763de72d34a2fbb146401b6cca330d8e19f657a"
            && manifest.bootstrap_archive_sha256.is_none_or(|hash|
                sha256_hex_string(&hash) == "1ecf04147e8fa7515a2a280af63aeac567c45a8a57b8ab0771a07bb50749eea2"),
        "epoch 266 recorder generation, snapshot or raw boundary cursor differs",
    );
    verify_direct_296_bootstrap(manifest, warm)
}

fn verify_direct_296_bootstrap(
    manifest: &HistoricalSegmentManifest,
    mut prior: SegmentCheckpointSummary,
) -> Result<()> {
    // The predecessor's frozen Bank and the restored snapshot have independent
    // validator-local cursors. The new segment binds its own cursor to its raw
    // writes, while the hash-bound predecessor retains its original cursor.
    prior.next_write_version = manifest.bootstrap.next_write_version;
    prior.write_count = 0;
    ensure!(
        manifest.bootstrap == prior,
        "restored epoch 296 bootstrap consensus fields differ from the verified predecessor",
    );
    ensure!(
        manifest.emitted_raw_write_versions
            == (manifest.bootstrap.next_write_version..manifest.terminal.next_write_version)
            && manifest.bootstrap.next_write_version < manifest.terminal.next_write_version,
        "restored epoch 296 cursor does not bind the successor's raw write range",
    );
    Ok(())
}

const EPOCH212_ARCHIVE_ANCHOR: &str = "D15wVRaK29q3LQfWgUcmMmMZxKhxecCQ831CfcDcaeDH";
const EPOCH212_PREDECESSOR: &str = "a516e0171c710c4de1bf7f5720fcdb68618e8c48e295f04d69452d953ed1b01f";
const EPOCH212_PREDECESSOR_VERIFICATION: &str =
    "5ecd89dbdd1e15374f0ea04c414af03b31ab1499a9f718a07d59fea23843ab60";

fn capture_hourly_overlap(
    scope: &Hourly,
    predecessor: &Hourly,
    anchor: &str,
    terminal_sha: &str,
    verification_sha: &str,
) -> Result<(Overlap, HistoricalSegmentManifest, Reference, Value)> {
    capture_hourly_overlap_with_history(scope, predecessor, anchor, terminal_sha, verification_sha, None)
}

fn capture_hourly_overlap_with_history(
    scope: &Hourly,
    predecessor: &Hourly,
    anchor: &str,
    terminal_sha: &str,
    verification_sha: &str,
    history: Option<crate::boundary::AccountHistoryScope>,
) -> Result<(Overlap, HistoricalSegmentManifest, Reference, Value)> {
    let state = Path::new(scope.state);
    capture_hourly_verified_overlap(
        scope,
        predecessor,
        anchor,
        Reference::new(state.join("terminal.json"), terminal_sha),
        &Reference::new(state.join("verification-run-v1/completion.json"), verification_sha),
        history,
    )
}

fn capture_hourly_verified_overlap(
    scope: &Hourly,
    predecessor: &Hourly,
    anchor: &str,
    terminal_ref: Reference,
    verification_ref: &Reference,
    history: Option<crate::boundary::AccountHistoryScope>,
) -> Result<(Overlap, HistoricalSegmentManifest, Reference, Value)> {
    let terminal = terminal_ref.read()?;
    let private = &terminal["private_output"];
    let verification = verification_ref.read()?;
    let poh_binding = if scope.unit == EPOCH212_91635541_RETRY.unit {
        epoch212_91635541::validate_poh(&terminal_ref, &terminal, verification_ref, &verification)?;
        true
    } else {
        verification["terminal"] == json!(terminal_ref)
            && verification["producer_invocation"] == terminal["invocation_id"]
            && verification["archive"] == private["archive"]
            && verification["verified"] == true
            && verification["full_poh_verified"] == true
            && verification["positions"] == scope.last - scope.first_record + 1
            && verification["publication_authorized"] == false
    };
    ensure!(
        terminal["schema"] == scope.terminal_schema
            && terminal["epoch"] == scope.epoch
            && terminal["unit"] == scope.unit
            && terminal["state"] == "checkpoint-verified"
            && terminal["last_slot"] == scope.last
            && terminal["first_recorded_slot"] == scope.first_record
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && terminal["publication_authorized"] == false
            && private["native_manifest_complete_verified"] == true
            && poh_binding,
        "epoch {} overlap requires both exact private native and full PoH closure", scope.epoch
    );
    let bound = open_hourly_overlap(scope, private)?;
    let (overlap, manifest) = capture_bound_hourly_overlap(scope, predecessor, anchor, bound, history)?;
    Ok((overlap, manifest, terminal_ref, terminal))
}

struct HourlyOverlapInput {
    archive_path: PathBuf,
    archive: File,
    archive_id: FileIdentity,
    manifest_path: PathBuf,
    manifest_file: File,
    manifest_id: FileIdentity,
    manifest: HistoricalSegmentManifest,
}

fn open_hourly_overlap(scope: &Hourly, private: &Value) -> Result<HourlyOverlapInput> {
    let archive_path = Path::new(scope.root).join(scope.archive);
    let manifest_path = archive_path.with_extension("jet.segment.json");
    let (archive, archive_id) = open_source(&archive_path)?;
    let (manifest_file, manifest_id) = open_source(&manifest_path)?;
    let manifest_bytes = read_small(&manifest_file, manifest_id)?;
    let manifest: HistoricalSegmentManifest = serde_json::from_slice(&manifest_bytes)?;
    authorize_manifest(scope, &manifest)?;
    let archive_sha = sha256_hex_string(&manifest.archive_sha256);
    ensure!(
        private["archive"] == json!({"path": archive_path, "identity": archive_id, "sha256": archive_sha})
            && private["manifest"] == json!({"path": manifest_path, "identity": manifest_id, "sha256": digest(&manifest_bytes)})
            && private["bootstrap_checkpoint"] == json!(manifest.bootstrap)
            && private["terminal_checkpoint"] == json!(manifest.terminal),
        "epoch {} archive and manifest custody changed", scope.epoch
    );
    Ok(HourlyOverlapInput {
        archive_path, archive, archive_id, manifest_path, manifest_file, manifest_id, manifest,
    })
}

fn capture_bound_hourly_overlap(
    scope: &Hourly,
    predecessor: &Hourly,
    anchor: &str,
    input: HourlyOverlapInput,
    history: Option<crate::boundary::AccountHistoryScope>,
) -> Result<(Overlap, HistoricalSegmentManifest)> {
    let HourlyOverlapInput {
        archive_path, archive, archive_id, manifest_path, manifest_file, manifest_id, manifest,
    } = input;
    let archive_sha = sha256_hex_string(&manifest.archive_sha256);
    let mut input = BufReader::with_capacity(1 << 20, &archive);
    let mut digest = Sha256::new();
    loop {
        let buffer = input.fill_buf()?;
        if buffer.is_empty() {
            break;
        }
        digest.update(buffer);
        let count = buffer.len();
        input.consume(count);
    }
    ensure!(sha256_hex_string(&digest.finalize().into()) == archive_sha,
        "epoch {} overlap archive digest differs from the full verifier", scope.epoch);
    input.rewind()?;
    let mut reader = ArchiveReader::open(input)?;
    validate_provenance(&mut reader, &manifest)?;
    reader.verify_chain = true;
    ensure!(
        scope.epoch == predecessor.epoch
            && scope.first_record == predecessor.first_record
            && scope.last >= predecessor.last,
        "hourly overlap predecessor does not bound the candidate"
    );
    let first = predecessor.first_record;
    let end = predecessor.last + 1;
    let mut overlap = Overlap::new(scope.epoch, first..end, anchor, Some(first..scope.last + 1));
    if let Some(history) = history {
        ensure!((first..end).contains(&history.slot), "account history slot outside overlap");
        overlap.retain_boundary_account_histories(history);
    }
    let visited = reader.read_slots(first, end - first, &mut overlap)?;
    overlap.validate(visited, true)?;
    ensure!(
        overlap.parent_hash == predecessor.terminal_block,
        "epoch {} overlap ends at another block", scope.epoch,
    );
    unchanged(&archive_path, &archive, archive_id)?;
    unchanged(&manifest_path, &manifest_file, manifest_id)?;
    Ok((overlap, manifest))
}

pub(in crate::terminal) fn compare_epoch230_99625903_overlap(prospect_sha: &str) -> Result<Value> {
    require_root()?;
    let prospect = Reference::new(
        Path::new("/var/lib/jetstreamer/horizon230-99625903-retained-overlap-prospect-v1/scope.json"),
        prospect_sha,
    );
    ensure!(
        prospect_sha == "78689457f32d9644e74221ec770510e517a41040dd7df6604994b4680a8d9346",
        "foreign epoch 230 overlap scope"
    );
    let scope = prospect.read()?;
    let prior = &EPOCH230_99618434_RETAINED;
    let next = &EPOCH230_99625903_RETAINED;
    let positions = prior.last - prior.first_record + 1;
    ensure!(
        scope["epoch"] == 230 && scope["first_slot"] == prior.first_record
            && scope["last_overlap_slot"] == prior.last && scope["positions"] == positions
            && scope["blocks"] == 14_200 && scope["publication_authorized"] == false,
        "epoch 230 overlap scope differs"
    );
    let verify = |window: &Hourly, planned: &Value, blocks: u64| -> Result<(Reference, Reference)> {
        let state = Path::new(window.state);
        let terminal: Reference = serde_json::from_value(planned["terminal"].clone())?;
        let drain: Reference = serde_json::from_value(planned["drain"].clone())?;
        let verification = state.join("verification-run-v1");
        ensure!(
            terminal.path == state.join("terminal.json")
                && drain.path == verification.join("verified-drain.json"),
            "epoch 230 overlap receipt paths differ"
        );
        let drained = drain.read()?;
        let completion: Reference = serde_json::from_value(drained["completion"].clone())?;
        let launch: Reference = serde_json::from_value(drained["launch"].clone())?;
        ensure!(
            completion.path == verification.join("completion.json")
                && launch.path == verification.join("launch.json")
                && drained["pid1_success_cursor"].as_str().is_some_and(|cursor| !cursor.is_empty())
                && drained["publication_authorized"] == false,
            "epoch 230 overlap requires the exact verifier drain"
        );
        let receipt = completion.read()?;
        let launched = launch.read()?;
        let checkpoint = terminal.read()?;
        ensure!(
            checkpoint["invocation_id"] == planned["producer_invocation"]
                && planned["archive"] == checkpoint["private_output"]["archive"]
                && planned["manifest"] == checkpoint["private_output"]["manifest"]
                && receipt["terminal"] == json!(terminal)
                && receipt["archive"] == planned["archive"]
                && receipt["producer_invocation"] == checkpoint["invocation_id"]
                && receipt["verifier_invocation"] == launched["owner"]["InvocationID"]
                && receipt["blocks"] == blocks
                && receipt["verified"] == true
                && receipt["full_poh_verified"] == true
                && receipt["publication_authorized"] == false,
            "epoch 230 overlap verifier evidence differs"
        );
        if window.last == prior.last {
            ensure!(
                checkpoint["private_output"]["terminal_checkpoint"] == scope["verified_seam"],
                "epoch 230 predecessor Bank differs"
            );
        } else {
            let events = checkpoint["private_output"]["native_events"]
                .as_array().context("epoch 230 native Bank events")?;
            ensure!(
                events.contains(&scope["successor_bank_event"])
                    && scope["successor_bank_event"]["_SYSTEMD_INVOCATION_ID"] == checkpoint["invocation_id"],
                "epoch 230 successor Bank witness differs"
            );
        }
        Ok((terminal, completion))
    };
    let (old_terminal, old_poh) = verify(prior, &scope["preceding_window"], 14_200)?;
    let (new_terminal, new_poh) = verify(next, &scope["following_window"], 21_200)?;
    let (old, new) = std::thread::scope(|threads| -> Result<_> {
        let predecessor = threads.spawn(|| {
            capture_hourly_overlap(prior, prior, prior.bootstrap_block, &old_terminal.sha256, &old_poh.sha256)
        });
        let successor = capture_hourly_overlap(next, prior, prior.bootstrap_block, &new_terminal.sha256, &new_poh.sha256);
        let predecessor = predecessor.join().map_err(|_| anyhow::anyhow!("epoch 230 predecessor reader panicked"))??;
        Ok((predecessor, successor?))
    })?;
    let (old, old_manifest, _, _) = old;
    let (new, new_manifest, _, _) = new;
    ensure!(
        old_manifest.bootstrap == new_manifest.bootstrap
            && json!(old_manifest.bootstrap) == scope["bootstrap"]
            && old.versions.first_raw == new.versions.first_raw
            && old.versions.next_raw == new.versions.next_raw,
        "epoch 230 bootstrap or write-version boundaries differ"
    );
    let digest = normalized::compare("epoch 230 retained prefix", &old, &new)?;
    Ok(json!({
        "schema": "foundation-epoch230-99625903-private-overlap-v1",
        "epoch": 230, "scope": prospect, "predecessor": old_terminal, "successor": new_terminal,
        "predecessor_verification": old_poh, "successor_verification": new_poh,
        "first": prior.first_record, "last": prior.last, "positions": positions, "blocks": 14_200,
        "bank": scope["verified_seam"], "normalized_sha256": sha256_hex_string(&digest),
        "publication_authorized": false,
    }))
}

pub(in crate::terminal) fn qualify_epoch212_overlap_source() -> Result<Value> {
    require_root()?;
    let (prefix, _, terminal, evidence) =
        capture_hourly_overlap(
            &EPOCH212, &EPOCH212, EPOCH212_ARCHIVE_ANCHOR,
            EPOCH212_PREDECESSOR, EPOCH212_PREDECESSOR_VERIFICATION,
        )?;
    let normalized = normalized::compare("epoch 212 retained overlap source", &prefix, &prefix)?;
    Ok(json!({
        "schema": "foundation-epoch212-91593602-overlap-source-v1",
        "terminal": terminal, "archive": evidence["private_output"]["archive"],
        "first": EPOCH212.first_record, "last": EPOCH212.last,
        "positions": EPOCH212.last - EPOCH212.first_record + 1,
        "normalized_sha256": sha256_hex_string(&normalized), "publication_authorized": false,
    }))
}

pub(in crate::terminal) fn compare_epoch296_128245311_overlap(
    terminal_sha: &str,
    verification_sha: &str,
) -> Result<Value> {
    compare_epoch296_retained_overlap(
        &EPOCH296_128237150_ADJACENT,
        &EPOCH296_128245311_RETAINED_SPLIT,
        (
            "67e029ac35ae095c260b46a4f339a9a221bc88cf9da0f85e0226a473930fe8ad",
            "8636d604322258c43aee4fdca083dec83e2945bbcc6b5ab0fe27f6d0750fa1a0",
            7_200,
        ),
        (terminal_sha, verification_sha, "22718226c16f4297bdf6d36f7a83e748", 15_200),
    )
}

pub(in crate::terminal) fn compare_epoch296_128258593_overlap(
    terminal_sha: &str,
    verification_sha: &str,
) -> Result<Value> {
    compare_epoch296_retained_overlap(
        &EPOCH296_128245311_RETAINED_SPLIT,
        &EPOCH296_128258593_RETAINED_SPLIT,
        (
            "53a153a1032d2ddc488c8f18e7aed67979b9757392d4194aca703d7de7bb6a22",
            "a8f3d9a5b21848a075e84ffcc6c74d096963632ef7d09f05de8ea134df2f9558",
            15_200,
        ),
        (terminal_sha, verification_sha, "06c9cd6056174daeae2aebdd28dea91d", 28_200),
    )
}

fn compare_epoch296_retained_overlap(
    prior: &Hourly,
    scope: &Hourly,
    (prior_terminal, prior_verification, prior_blocks): (&str, &str, u64),
    (terminal_sha, verification_sha, invocation, blocks): (&str, &str, &str, u64),
) -> Result<Value> {
    require_root()?;
    const ANCHOR: &str = "68hqt4UuBirnyGFdZQFiktDR47FMntPhYrPJvjXQ2ZNE";
    let verification = Reference::new(
        Path::new(scope.state).join("verification-run-v1/completion.json"),
        verification_sha,
    );
    let qualified = verification.read()?;
    ensure!(
        qualified["schema"] == format!(
            "foundation-epoch296-{}-retained-private-verification-completion-v1", scope.last
        )
            && qualified["epoch"] == 296
            && qualified["producer_invocation"] == invocation
            && qualified["blocks"] == blocks,
        "epoch 296 overlap requires the exact independent retained-window verification"
    );
    let (original, candidate) = std::thread::scope(|threads| -> Result<_> {
        let original = threads.spawn(|| {
            capture_hourly_overlap(prior, prior, ANCHOR, prior_terminal, prior_verification)
        });
        let candidate = capture_hourly_overlap(scope, prior, ANCHOR, terminal_sha, verification_sha);
        let original = original
            .join()
            .map_err(|_| anyhow::anyhow!("epoch 296 predecessor reader panicked"))??;
        Ok((original, candidate?))
    })?;
    let (original, old_manifest, predecessor, old) = original;
    let (candidate, new_manifest, successor, next) = candidate;
    ensure!(
        old_manifest.bootstrap == new_manifest.bootstrap
            && original.versions.first_raw == candidate.versions.first_raw
            && original.versions.next_raw == candidate.versions.next_raw,
        "epoch 296 overlap bootstrap or raw write-version boundaries differ"
    );
    let normalized = normalized::compare("epoch 296 retained checkpoint", &original, &candidate)?;
    Ok(json!({
        "schema": format!("foundation-epoch296-{}-private-overlap-v1", scope.last), "epoch": 296,
        "predecessor": predecessor,
        "predecessor_verification": Reference::new(
            Path::new(prior.state).join("verification-run-v1/completion.json"), prior_verification,
        ),
        "successor": successor, "successor_verification": verification,
        "predecessor_archive": old["private_output"]["archive"],
        "successor_archive": next["private_output"]["archive"],
        "successor_invocation": next["invocation_id"],
        "first": prior.first_record, "last": prior.last,
        "positions": prior.last - prior.first_record + 1, "blocks": prior_blocks,
        "overlap_blockhash": prior.terminal_block,
        "normalized_sha256": sha256_hex_string(&normalized), "publication_authorized": false,
    }))
}

pub(in crate::terminal) fn compare_epoch212_overlap(terminal_sha: &str, verification_sha: &str) -> Result<Value> {
    compare_epoch212_retained(
        &EPOCH212,
        &EPOCH212_OVERLAP,
        (EPOCH212_PREDECESSOR, EPOCH212_PREDECESSOR_VERIFICATION),
        (terminal_sha, verification_sha),
        "foundation-epoch212-91600651-private-overlap-v1",
        None,
    )
}

pub(in crate::terminal) fn compare_epoch212_91614338_overlap(
    terminal_sha: &str,
    verification_sha: &str,
) -> Result<Value> {
    compare_epoch212_retained(
        &EPOCH212_91607497,
        &EPOCH212_91614338,
        (
            "745c564024f4f84a34a8019094c609302a407aa9684bf755cd8f70818f7c6390",
            "132ff69809a554e3062cb8fb15122e43244832ffe572febe718d206247a94eac",
        ),
        (terminal_sha, verification_sha),
        "foundation-epoch212-91614338-private-overlap-v1",
        None,
    )
}

pub(in crate::terminal) fn compare_epoch212_91628579_overlap(
    terminal_sha: &str,
    verification_sha: &str,
) -> Result<Value> {
    ensure!(
        terminal_sha == "5bf4bbc395d517c9b8292e50b4a373dd444429418e0712f8ca4583321967a7a3",
        "epoch 212 successor terminal differs from the retained 91,628,579 invocation"
    );
    compare_epoch212_retained(
        &EPOCH212_91621382,
        &EPOCH212_91628579,
        (
            "6d4c7810e28c1aa803d4a80abc7eb33f6ab5d94929faa2bb37c1e4a6b9ad11d0",
            "e145b35adfbbfbd275b978cc29fecb0ef30ece76a7ea961df6950533f4c3532e",
        ),
        (terminal_sha, verification_sha),
        "foundation-epoch212-91628579-private-overlap-v1",
        None,
    )
}

pub(in crate::terminal) fn qualify_epoch212_91628579_boundary(
    terminal_sha: &str,
    verification_sha: &str,
    mismatch_sha: &str,
) -> Result<Value> {
    ensure!(
        terminal_sha == "5bf4bbc395d517c9b8292e50b4a373dd444429418e0712f8ca4583321967a7a3"
            && verification_sha == "3af4b76a9ba3418c40d366941e0b3cbc13b924b4070922e7fb4fe4006c735eb2"
            && mismatch_sha == "3835da3cb82177db4a537453bdc1492b1e5909b0a290c5b20f789956abf76d9b",
        "epoch 212 boundary witness needs the exact sealed 91,628,579 mismatch"
    );
    let mismatch = Reference::new(
        Path::new(EPOCH212_91628579.state).join("overlap-comparison-parallel-v2/mismatch.json"),
        mismatch_sha,
    );
    compare_epoch212_retained(
        &EPOCH212_91621382,
        &EPOCH212_91628579,
        (
            "6d4c7810e28c1aa803d4a80abc7eb33f6ab5d94929faa2bb37c1e4a6b9ad11d0",
            "e145b35adfbbfbd275b978cc29fecb0ef30ece76a7ea961df6950533f4c3532e",
        ),
        (terminal_sha, verification_sha),
        "foundation-epoch212-91628579-private-boundary-witness-v1",
        Some(mismatch),
    )
}

pub(in crate::terminal) fn qualify_epoch212_91614338_boundary(
    terminal_sha: &str,
    verification_sha: &str,
    mismatch_sha: &str,
) -> Result<Value> {
    let strict_mismatch = Reference::new(
        Path::new(EPOCH212_91614338.state).join("overlap-comparison-parallel-v1/mismatch.json"),
        mismatch_sha,
    );
    compare_epoch212_retained(
        &EPOCH212_91607497,
        &EPOCH212_91614338,
        (
            "745c564024f4f84a34a8019094c609302a407aa9684bf755cd8f70818f7c6390",
            "132ff69809a554e3062cb8fb15122e43244832ffe572febe718d206247a94eac",
        ),
        (terminal_sha, verification_sha),
        "foundation-epoch212-91614338-private-boundary-witness-v1",
        Some(strict_mismatch),
    )
}

fn compare_epoch212_retained(
    predecessor: &Hourly,
    successor_scope: &Hourly,
    prior_sha: (&str, &str),
    current_sha: (&str, &str),
    schema: &str,
    strict_mismatch: Option<Reference>,
) -> Result<Value> {
    require_root()?;
    let history = strict_mismatch.as_ref().map(|_| crate::boundary::EPOCH_212);
    if let (Some(reference), Some(history)) = (&strict_mismatch, history) {
        let mismatch = reference.read()?;
        let expected_prior = Reference::new(
            Path::new(predecessor.state).join("terminal.json"), prior_sha.0,
        );
        let expected_terminal = Reference::new(
            Path::new(successor_scope.state).join("terminal.json"), current_sha.0,
        );
        let expected_poh = Reference::new(
            Path::new(successor_scope.state).join("verification-run-v1/completion.json"), current_sha.1,
        );
        ensure!(
            mismatch["schema"] == "foundation-epoch212-retained-prefix-semantic-mismatch-v1"
                && mismatch["first_mismatch_slot"] == history.slot
                && mismatch["overlap_accepted"] == false
                && mismatch["publication_authorized"] == false
                && mismatch["predecessor_terminal"] == json!(expected_prior)
                && mismatch["predecessor_full_poh"]["sha256"] == prior_sha.1
                && mismatch["terminal"] == json!(expected_terminal)
                && mismatch["successor_full_poh"] == json!(expected_poh)
                && mismatch["manager"]["Result"] == "exit-code"
                && mismatch["manager"]["ExecMainStatus"] == "1"
                && mismatch["manager"]["ControlGroup"] == ""
                && mismatch["manager"]["MainPID"] == "0",
            "epoch 212 account history witness requires the exact drained strict mismatch"
        );
    }
    let (original, candidate) = std::thread::scope(|scope| -> Result<_> {
        let prior = scope.spawn(|| {
            capture_hourly_overlap_with_history(
                predecessor, predecessor, EPOCH212_ARCHIVE_ANCHOR, prior_sha.0, prior_sha.1, history,
            )
        });
        let current = capture_hourly_overlap_with_history(
            successor_scope, predecessor, EPOCH212_ARCHIVE_ANCHOR, current_sha.0, current_sha.1, history,
        );
        let prior = prior
            .join()
            .map_err(|_| anyhow::anyhow!("epoch 212 predecessor reader panicked"))??;
        Ok((prior, current?))
    })?;
    let (original, old_manifest, prior, old) = original;
    let (candidate, new_manifest, successor, next) = candidate;
    ensure!(
        old_manifest.bootstrap == new_manifest.bootstrap
            && original.versions.first_raw == candidate.versions.first_raw
            && original.versions.next_raw == candidate.versions.next_raw,
        "epoch 212 compared archives have different bootstrap or write-version boundaries"
    );
    let normalized = normalized::compare("epoch 212 retained prefix", &original, &candidate)?;
    let mut result = json!({
        "schema": schema,
        "predecessor": prior, "successor": successor,
        "predecessor_archive": old["private_output"]["archive"],
        "successor_archive": next["private_output"]["archive"],
        "successor_invocation": next["invocation_id"],
        "first": predecessor.first_record, "last": predecessor.last,
        "positions": predecessor.last - predecessor.first_record + 1,
        "overlap_blockhash": predecessor.terminal_block,
        "normalized_sha256": sha256_hex_string(&normalized), "publication_authorized": false,
    });
    if let (Some(history), Some(reference)) = (history, strict_mismatch) {
        let digest = original.boundary_account_digest()
            .context("epoch 212 retained archive has no complete boundary history")?;
        ensure!(
            candidate.boundary_account_digest() == Some(digest)
                && original.versions.first_raw == history.anchor_write_version,
            "epoch 212 boundary histories or raw write-version anchor differ"
        );
        result["strict_overlap_accepted"] = json!(false);
        result["boundary_account_histories"] = json!({
            "slot": history.slot,
            "sha256": sha256_hex_string(&digest),
            "strict_mismatch": reference,
            "retained_order_preserved_for_assembly": true
        });
    }
    Ok(result)
}

pub(in crate::terminal) fn compare_epoch224_overlap(
    terminal_sha: &str,
    verification_sha: &str,
) -> Result<Value> {
    compare_epoch224(terminal_sha, verification_sha, false)
}

pub(in crate::terminal) fn compare_epoch224_history_overlap(
    terminal_sha: &str,
    verification_sha: &str,
) -> Result<Value> {
    compare_epoch224(terminal_sha, verification_sha, true)
}

fn compare_epoch224(terminal_sha: &str, verification_sha: &str, with_history: bool) -> Result<Value> {
    require_root()?;
    const ANCHOR: &str = "FoQQ2aee2RRZnc94GSr3KnAWCw3DDshKuAer3HpJDHg";
    let history = with_history.then_some(crate::boundary::EPOCH_224);
    let (original, old_manifest, prior, old) = capture_hourly_overlap_with_history(
        &EPOCH224, &EPOCH224, ANCHOR,
        "d86fa8bcd515386a614ec08828d38fad459ce57d76263e1de56f014d21454652",
        "4064a755d7e1bfed2393056d677a3024ffcb8ab2152c0ba50958cbf155cffc5c",
        history,
    )?;
    let (candidate, new_manifest, successor, next) = capture_hourly_overlap_with_history(
        &EPOCH224_OVERLAP, &EPOCH224, ANCHOR, terminal_sha, verification_sha, history,
    )?;
    ensure!(
        old_manifest.bootstrap == new_manifest.bootstrap
            && original.versions.first_raw == candidate.versions.first_raw
            && original.versions.next_raw == candidate.versions.next_raw,
        "epoch 224 compared archives have different bootstrap or write-version boundaries"
    );
    let prior_archive = &old["private_output"]["archive"];
    let next_archive = &next["private_output"]["archive"];
    let normalized = normalized::compare("epoch 224 retained prefix", &original, &candidate)?;
    let mut result = json!({
        "schema": "foundation-epoch224-96788114-private-overlap-v1",
        "predecessor": prior, "successor": successor,
        "predecessor_archive": prior_archive, "successor_archive": next_archive,
        "successor_invocation": next["invocation_id"],
        "first": EPOCH224.first_record, "last": EPOCH224.last,
        "positions": EPOCH224.last - EPOCH224.first_record + 1,
        "overlap_blockhash": EPOCH224.terminal_block,
        "normalized_sha256": sha256_hex_string(&normalized), "publication_authorized": false,
    });
    if let Some(history) = history {
        const WITNESS: &str = "/var/lib/jetstreamer/horizon224-96768008-account-history-v1/output/completion.json";
        const WITNESS_SHA: &str = "5ac7b773a3ff42ced5d519d82db988f8bc806df13838518b7992236320eca7f4";
        let witness_ref = Reference::new(WITNESS, WITNESS_SHA);
        let witness = witness_ref.read()?;
        let proof = &witness["result"];
        let report = bound_json(
            proof["path"].as_str().context("account histories result path")?,
            proof["sha256"].as_str().context("account histories result digest")?,
        )?;
        let boundary_digest = original.boundary_account_digest().context("missing epoch 224 account histories")?;
        ensure!(
            candidate.boundary_account_digest() == Some(boundary_digest)
                && report["schema"] == "foundation-epoch224-retained-prefix-account-history-v1"
                && report["archive_sha256"] == json!([prior_archive["sha256"], next_archive["sha256"]])
                && report["boundary"]["same_contiguous_raw_versions"] == true
                && report["boundary"]["per_account_histories_match"] == true
                && report["boundary"]["slot"] == history.slot
                && report["boundary"]["writes"] == json!([205_517, 205_517])
                && report["publication_authorized"] == false,
            "epoch 224 boundary proof does not bind both exact archives and histories"
        );
        result["schema"] = json!("foundation-epoch224-96788114-private-account-history-overlap-v1");
        result["strict_overlap_accepted"] = json!(false);
        result["boundary_account_histories"] = json!({"slot": history.slot,
            "sha256": sha256_hex_string(&boundary_digest), "witness": witness_ref,
            "retained_order_preserved_for_assembly": true});
    }
    Ok(result)
}

pub(super) fn compare_epoch224_96821478_overlap(
    terminal_sha: &str,
    verification_sha: &str,
) -> Result<Value> {
    require_root()?;
    const ANCHOR: &str = "FoQQ2aee2RRZnc94GSr3KnAWCw3DDshKuAer3HpJDHg";
    const INVOCATION: &str = "b64a5e3998444e0cb004e000fa565e92";
    const LAUNCH: &str = "129671b00017633b3c922fc5c8894669622d8d043577bfaa9f3e242dc77c926c";
    const PRIOR_TERMINAL: &str = "043e8599e40003ba71ab4389d266c11cc10393aab6da4b3a017d461a6aa2d590";
    const PRIOR_POH: &str = "f5b6803f902b23a4361c12e3734fed3e880240dee73bc1ebc14e46dfd005570a";
    let predecessor = &EPOCH224_96813270;
    let successor = &EPOCH224_96821478;
    let state = Path::new(successor.state);
    let launch = Reference::new(state.join("cadence-registration.json"), LAUNCH);
    let terminal = Reference::new(state.join("terminal.json"), terminal_sha);
    let verification = Reference::new(state.join("verification-run-v1/completion.json"), verification_sha);
    let predecessor_verification = Reference::new(
        Path::new(predecessor.state).join("verification-run-v1/completion.json"),
        PRIOR_POH,
    );
    let evidence = terminal.read()?;
    let full = verification.read()?;
    ensure!(
        launch.read()?["invocation_id"] == INVOCATION
            && evidence["launch"] == json!(launch)
            && evidence["invocation_id"] == INVOCATION
            && evidence["failure"].is_null()
            && full["schema"] == "foundation-epoch224-96821478-private-verification-completion-v1"
            && full["blocks"] == 51_143
            && predecessor_verification.read()?["blocks"] == 43_443,
        "epoch 224 overlap requires the admitted successor and both independent block counts"
    );
    let (before, before_manifest, before_terminal, before_evidence) =
        capture_hourly_overlap(predecessor, predecessor, ANCHOR, PRIOR_TERMINAL, PRIOR_POH)?;
    let (after, after_manifest, after_terminal, after_evidence) =
        capture_hourly_overlap(successor, predecessor, ANCHOR, terminal_sha, verification_sha)?;
    ensure!(
        before_manifest.bootstrap == after_manifest.bootstrap
            && before.versions.first_raw == after.versions.first_raw
            && before.versions.next_raw == after.versions.next_raw,
        "epoch 224 overlap bootstrap or raw write-version boundaries differ"
    );
    let normalized = normalized::compare("epoch 224 retained prefix", &before, &after)?;
    Ok(json!({
        "schema": "foundation-epoch224-96821478-private-overlap-v1",
        "epoch": successor.epoch,
        "predecessor": before_terminal,
        "predecessor_full_poh": predecessor_verification,
        "predecessor_archive": before_evidence["private_output"]["archive"],
        "successor": after_terminal,
        "successor_full_poh": verification,
        "successor_archive": after_evidence["private_output"]["archive"],
        "successor_invocation": INVOCATION,
        "first_slot": predecessor.first_record,
        "last_slot": predecessor.last,
        "positions": predecessor.last - predecessor.first_record + 1,
        "blocks": 43_443,
        "overlap_blockhash": predecessor.terminal_block,
        "normalized_sha256": sha256_hex_string(&normalized),
        "raw_write_start": before.versions.first_raw,
        "raw_write_end_exclusive": before.versions.next_raw,
        "strict_overlap_accepted": true,
        "publication_authorized": false,
    }))
}

fn check_timer(scope: &Hourly, timer: &UnitState, invocation: &str) -> Result<bool> {
    ensure!(
        timer["Id"] == scope.timer && timer["Job"].is_empty(),
        "hourly replay guard timer identity or job differs"
    );
    match timer["ActiveState"].as_str() {
        "active" if timer["Unit"] == scope.guard && timer["InvocationID"] == invocation => Ok(true),
        "inactive"
            if (timer["Unit"].is_empty() || timer["Unit"] == scope.guard)
                && (timer["InvocationID"].is_empty() || timer["InvocationID"] == invocation) =>
        {
            Ok(false)
        }
        _ => bail!("foreign hourly replay guard timer"),
    }
}

pub(super) fn monitor(scope: &Hourly, launch_sha: &str) -> Result<Value> {
    monitor_terminal(scope, launch_sha, None)
}

pub(super) fn recover_296_cursor(launch_sha: &str, failure_sha: &str) -> Result<Value> {
    let scope = &EPOCH296_128273877_DIRECT_SPLIT;
    let failure = Reference::new(Path::new(scope.state).join("terminal.json"), failure_sha);
    monitor_terminal(scope, launch_sha, Some(failure))
}

fn monitor_terminal(scope: &Hourly, launch_sha: &str, recovery: Option<Reference>) -> Result<Value> {
    require_root()?;
    let state = Path::new(scope.state);
    let manifest_recovery = recovery.is_some() && scope.unit == EPOCH230_99633916_DISK.unit;
    let completion = state.join(if recovery.is_some() {
        if manifest_recovery {
            epoch230_99633916::RECOVERED_TERMINAL
        } else {
            "terminal-cursor-recovery.json"
        }
    } else {
        "terminal.json"
    });
    let launch_ref = Reference::new(state.join("cadence-registration.json"), launch_sha);
    let (launch, token_ref, token) = load(scope, &launch_ref)?;
    let invocation = string(&launch, "invocation_id")?;
    let producer = exit::Producer {
        unit: scope.unit,
        invocation,
        pid: serde_json::from_value(launch["main_pid"].clone())?,
        node: Path::new(scope.node),
    };
    let timer_iid = string(&token, "guard_timer_invocation")?;
    if let Some(failure) = &recovery {
        let rejected = failure.read()?;
        ensure!(
            rejected["schema"] == scope.terminal_schema
                && rejected["launch"] == json!(launch_ref)
                && rejected["invocation_id"] == invocation
                && rejected["state"] == "failed-needs-repair"
                && rejected["failure"] == if manifest_recovery {
                    epoch230_99633916::ORIGINAL_FAILURE
                } else {
                    "restored epoch 296 bootstrap Bank differs from the verified predecessor"
                }
                && rejected["guard_drained"] == true
                && rejected["producer_drained"] == true
                && rejected["publication_authorized"] == false,
            "terminal recovery requires the original drained rejection",
        );
    }
    if completion.try_exists()? {
        let (reference, done) = predecessor::sealed_document(&completion)?;
        ensure!(
            done["schema"] == scope.terminal_schema
                && done["launch"] == json!(launch_ref)
                && done["invocation_id"] == invocation
                && done["guard_drained"] == true
                && done["supersedes_terminal"] == json!(recovery)
                && (!manifest_recovery
                    || done["manifest_revision_diagnosis"] == json!(epoch230_99633916::diagnosis_binding()))
                && done["publication_authorized"] == false,
            "foreign hourly replay terminal receipt"
        );
        if manifest_recovery {
            epoch230_99633916::validate_recovered(&done)?;
        }
        return Ok(json!({"terminal": reference}));
    }

    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?
        .trim()
        .replace('-', "");
    let exit_dir = state.join("exit");
    if !exit_dir.try_exists()? {
        ensure!(recovery.is_none(), "terminal recovery requires the saved PID 1 exit");
        exit::capture_registered(
            &producer,
            &launch_ref,
            &launch,
            scope.exit_schema,
            if [EPOCH212_91649763_RETAINED_DISK.unit, EPOCH212_91656907_RETAINED_DISK.unit, EPOCH212_91664048_RETAINED_DISK.unit, EPOCH212_91671049_RETAINED_DISK.unit, EPOCH212_91685157_RETAINED_DISK.unit, EPOCH212_91692166_RETAINED_DISK.unit, EPOCH212_91692166_RETAINED_DISK_V2.unit, EPOCH212_91677935_RETAINED_DISK.unit].contains(&scope.unit) {
                36_050_000
            } else if [EPOCH264_CHECKPOINT_RETAINED_114079612_DISK.unit, EPOCH264_CHECKPOINT_RETAINED_114086812_DISK.unit, EPOCH230_99649822_STOCK_DISK.unit, EPOCH230_99657573_STOCK_DISK.unit, EPOCH230_99665644_STOCK_DISK.unit, EPOCH230_99689371_RETAINED_DISK.unit, EPOCH230_99689371_RETRY_RETAINED_DISK.unit, EPOCH230_99698428_RETAINED_DISK.unit, EPOCH230_99681184_RETAINED_DISK.unit, EPOCH230_99673304_STOCK_DISK.unit, EPOCH212_91642648_RECOVERED_DISK.unit, EPOCH212_91649763_RETAINED_DISK.unit, EPOCH212_91656907_RETAINED_DISK.unit, EPOCH212_91664048_RETAINED_DISK.unit, EPOCH212_91671049_RETAINED_DISK.unit, EPOCH212_91685157_RETAINED_DISK.unit, EPOCH212_91692166_RETAINED_DISK.unit, EPOCH212_91692166_RETAINED_DISK_V2.unit, EPOCH212_91677935_RETAINED_DISK.unit, EPOCH264_114121424_STANDALONE_DISK.unit, EPOCH264_114128536_STANDALONE_DISK.unit, EPOCH264_114149276_RETRY_RETAINED_DISK.unit, EPOCH264_114149276_STARTUP3_RETAINED_DISK.unit, EPOCH264_114156709_RETAINED_DISK.unit, EPOCH264_114149276_RETAINED_DISK.unit, EPOCH264_114141852_RETAINED_DISK.unit, EPOCH264_114135306_STANDALONE_DISK.unit, EPOCH230_99641735_CORRECTED.unit, EPOCH230_99641735_STOCK_DISK.unit, EPOCH229_98986209_STANDALONE_DISK.unit, EPOCH229_98986209_CAUSAL_DISK.unit, EPOCH229_98986209_LATER_CAUSAL_DISK.unit, EPOCH229_98986209_THIRD_CAUSAL_DISK.unit, EPOCH229_98986209_FOURTH_CAUSAL_DISK.unit, EPOCH229_98994104_RETAINED_DISK.unit, EPOCH229_98994104_FIFTH_DISK.unit, EPOCH229_98994104_SIXTH_DISK.unit, EPOCH229_99001853_RETAINED_DISK.unit, EPOCH229_99001853_POSTINCIDENT_DISK.unit, EPOCH229_98986209_TRACE_DISK.unit, EPOCH264_114114098_STANDALONE_DISK.unit, EPOCH264_114114098_RETRY_DISK.unit, EPOCH266_115121901_STANDALONE_DISK.unit, EPOCH266_115121901_RECORDER_DISK.unit, EPOCH266_115127248_RECORDER_DISK.unit, EPOCH266_115133733_RECORDER_DISK.unit, EPOCH266_115139016_RECORDER_DISK.unit,EPOCH266_115155416_RETAINED_DISK.unit, EPOCH266_115161723_RETAINED_DISK.unit, EPOCH266_115167580_RETAINED_DISK.unit, EPOCH266_115174703_RETAINED_DISK.unit, EPOCH266_115150480_RETAINED_DISK.unit, EPOCH266_115143762_RETAINED_DISK.unit].contains(&scope.unit) {
                21_650_000
            } else if scope.unit == EPOCH230_99633916_DISK.unit {
                28_850_000
            } else if scope.unit == EPOCH212_91621382.unit {
                18_050_000
            } else if [EPOCH264_CHECKPOINT_RETAINED.unit, EPOCH264_CHECKPOINT_RETAINED_114079612.unit, EPOCH264_CHECKPOINT_RETAINED_114079612_OOM_RETRY.unit, EPOCH212_91628579.unit, EPOCH212_91635541.unit, EPOCH212_91635541_RETRY.unit, EPOCH224_96804790.unit, EPOCH224_96804790_RETRY.unit, EPOCH224_96813270.unit, EPOCH224_96821478.unit, EPOCH230_99571829.unit, EPOCH230_99579782.unit, EPOCH230_99579782_RETRY.unit, EPOCH230_99587581_ADJACENT.unit, EPOCH230_99595323_ADJACENT.unit, EPOCH230_99603083_ADJACENT.unit, EPOCH230_99610874_ADJACENT.unit, EPOCH230_99610874_TRACE.unit, EPOCH230_99610874_REPAIR.unit, EPOCH230_99610874_COLD_CURSOR_RETRY.unit, EPOCH230_99610874_SCRATCH_RETRY.unit, EPOCH230_99610874_SCRATCH_RETRY_V4.unit, EPOCH230_99618434_RETAINED.unit, EPOCH230_99625903_RETAINED.unit].contains(&scope.unit) {
                21_650_000
            } else {
                CAPTURE_MS
            },
            &exit_dir,
        )?;
    }
    let exit_ref = predecessor::sealed_document(&exit_dir.join("pid1-exit.json"))?.0;
    let captured =
        exit::read_registered(&exit_ref, &launch_ref, &producer, scope.exit_schema, &boot)?;
    let drained = || -> Result<UnitState> {
        let row = predecessor::guard_drained(scope.unit)?;
        ensure!(
            row["Id"] == scope.unit
                && ((row["LoadState"] == "not-found" && row["InvocationID"].is_empty())
                    || row == captured),
            "hourly replay producer was replaced during closure"
        );
        Ok(row)
    };
    let group = format!("/system.slice/{}", scope.unit);
    let producer_state = drained()?;
    let manager = manager_events(scope.unit)?;
    ensure!(
        manager
            .last()
            .is_some_and(|row| row["INVOCATION_ID"] == invocation
                && row["_PID"] == "1"
                && row["_UID"] == "0"
                && row["_BOOT_ID"] == boot),
        "latest hourly replay PID1 lifecycle differs"
    );
    let checked = (|| -> Result<Value> {
        ensure!(scope.unit != EPOCH229_98986209_TRACE_DISK.unit,
            "bounded vote diagnostic: retain trace evidence without accepting a replay checkpoint");
        clean_exit(
            &producer_state,
            Some(&captured),
            scope.unit,
            invocation,
            producer.pid,
            producer_drained(&group)?,
        )?;
        window230::check_manager(
            scope.unit,
            invocation,
            &manager,
            &boot,
            state_timestamp(&captured, "ExecMainExitTimestampMonotonic")?,
        )?;
        output(scope, &launch, &producer, &boot, &captured)
    })();
    let check_owner = || -> Result<()> {
        drained()?;
        ensure!(
            manager_events(scope.unit)? == manager
                && launch_ref.read()? == launch
                && token_ref.read()? == token,
            "hourly replay producer or launch evidence changed during closure"
        );
        Ok(())
    };

    let intent = state.join("terminal-drain-intent.json");
    let intent_body =
        json!({"launch": launch_ref, "pid1_exit": exit_ref, "timer_invocation_id": timer_iid});
    {
        let _lock = predecessor::lock_cadence()?;
        check_owner()?;
        let active = check_timer(scope, &predecessor::timer_state(scope.timer)?, timer_iid)?;
        ensure!(recovery.is_none() || (!active && intent.try_exists()?),
            "terminal recovery requires the existing guard drain");
        if intent.try_exists()? {
            ensure!(
                predecessor::sealed_document(&intent)?.1 == intent_body,
                "hourly replay guard drain intent differs"
            );
        } else {
            ensure!(
                active,
                "hourly replay guard timer stopped outside its terminal drain"
            );
            predecessor::seal_in_state(&intent, &intent_body)?;
        }
        if active {
            command("/usr/bin/systemctl", &["--system", "stop", scope.timer])?;
        }
    }
    // A guard firing can outlive the timer stop. Never hold the cadence lock
    // while waiting for that protective actor to finish.
    let deadline = Instant::now() + Duration::from_secs(95);
    loop {
        match predecessor::guard_drained(scope.guard) {
            Ok(_) => break,
            Err(error) if Instant::now() >= deadline => {
                return Err(error.context("hourly replay guard drain timed out"));
            }
            Err(_) => thread::sleep(Duration::from_millis(250)),
        }
    }
    let _lock = predecessor::lock_cadence()?;
    check_owner()?;
    let timer = predecessor::timer_state(scope.timer)?;
    ensure!(
        !check_timer(scope, &timer, timer_iid)?,
        "hourly replay guard timer rearmed during drain"
    );
    let guard = predecessor::guard_drained(scope.guard)?;
    let checked = checked.and_then(|output| {
        for field in ["archive", "manifest"] {
            let evidence = &output[field];
            let path = Path::new(string(evidence, "path")?);
            let identity: FileIdentity = serde_json::from_value(evidence["identity"].clone())?;
            ensure!(
                open_source(path)?.1 == identity,
                "hourly replay {field} changed before terminal commit"
            );
        }
        Ok(output)
    });
    let (status, private_output, failure, next) = match checked {
        Ok(output) => (
            "checkpoint-verified",
            Some(output),
            None,
            "Independently verify the private hourly replay archive's full PoH.",
        ),
        Err(error) if recovery.is_some() => return Err(error),
        Err(error) => (
            "failed-needs-repair",
            None,
            Some(format!("{error:#}")),
            "Inspect the retained hourly replay exit and private output before readmission.",
        ),
    };
    let mut body = json!({
            "schema": scope.terminal_schema, "epoch": scope.epoch, "unit": scope.unit, "invocation_id": invocation,
            "state": status, "launch": launch_ref, "pid1_exit": exit_ref, "producer": captured,
        "producer_pid": producer.pid, "producer_drained": true, "boot_id": boot,
            "bootstrap_slot": scope.bootstrap, "first_slot": scope.bootstrap + 1,
            "first_recorded_slot": scope.first_record, "last_slot": scope.last,
            "recorded_positions": scope.last - scope.first_record + 1, "warmup_positions": scope.first_record - scope.bootstrap - 1,
            "manager_events": manager, "guard_drained": true, "guard": guard, "timer": timer,
            "private_output": private_output, "failure": failure, "next_action": next,
            "publication_authorized": false,
    });
    if let Some(failure) = recovery {
        body["supersedes_terminal"] = json!(failure);
    }
    if manifest_recovery {
        epoch230_99633916::validate_recovered(&body)?;
        body["manifest_revision_diagnosis"] = json!(epoch230_99633916::diagnosis_binding());
    }
    if scope.unit == EPOCH229_98986209_TRACE_DISK.unit {
        let trace = match hourly229_trace::capture(scope.unit, invocation, &boot, &captured) {
            Ok(evidence) => evidence,
            Err(error) => json!({"outcome":"trace-capture-rejected","error":format!("{error:#}"),
                "checkpoint_verified":false,"publication_authorized":false}),
        };
        body["diagnostic_trace"] = json!(predecessor::seal_in_state(
            &state.join("diagnostic-trace.json"), &json!({
                "schema":"foundation-epoch229-vote-diagnostic-trace-v1",
                "launch":launch_ref,"pid1_exit":exit_ref,"profile":launch["profile"],
                "trace":trace,"publication_authorized":false,"checkpoint_verified":false,
            }))?);
        body["next_action"] = json!("Compare the invocation-bound parent Bank and SlotHashes with the original signed vote.");
    }
    let terminal = predecessor::seal_in_state(&completion, &body)?;
    Ok(json!({"terminal": terminal}))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn successor266_accepts_local_cursor_translation_only_at_the_verified_bank() {
        let mut m = fixture_manifest(&EPOCH266_115127248_RECORDER_DISK);
        m.bootstrap.write_count = 0;
        m.bootstrap.next_write_version = 188_138_669_098;
        m.terminal.next_write_version = m.bootstrap.next_write_version + 10;
        m.emitted_raw_write_versions = m.bootstrap.next_write_version..m.terminal.next_write_version;
        m.bootstrap_archive_sha256 = None;
        m.runtime.generation_profile =
            "jetstreamer-node/0.9.0/old-faithful-to-horizon-v2@6763de72d34a2fbb146401b6cca330d8e19f657a".into();
        let mut warm = m.bootstrap.clone();
        warm.next_write_version = 188_134_174_978;
        warm.write_count = 1_621;
        verify_adjacent266_manifest(&m, warm.clone()).unwrap();
        let mut wrong_bank = warm.clone();
        wrong_bank.bank_hash = "foreign".into();
        assert!(verify_adjacent266_manifest(&m, wrong_bank).is_err());
        m.emitted_raw_write_versions.start += 1;
        assert!(verify_adjacent266_manifest(&m, warm.clone()).is_err());
        m.emitted_raw_write_versions.start -= 1;
        m.bootstrap_archive_sha256 = Some([0xff; 32]);
        assert!(verify_adjacent266_manifest(&m, warm).is_err());
    }

    #[test]
    fn next266_accepts_local_cursor_translation_only_at_the_verified_bank() {
        let mut m = fixture_manifest(&EPOCH266_115133733_RECORDER_DISK);
        m.bootstrap.write_count = 0;
        m.bootstrap.next_write_version = 188_164_248_568;
        m.terminal.next_write_version = m.bootstrap.next_write_version + 10;
        m.emitted_raw_write_versions = m.bootstrap.next_write_version..m.terminal.next_write_version;
        m.bootstrap_archive_sha256 = None;
        m.runtime.generation_profile =
            "jetstreamer-node/0.9.0/old-faithful-to-horizon-v2@6763de72d34a2fbb146401b6cca330d8e19f657a".into();
        let mut warm = m.bootstrap.clone();
        warm.next_write_version = 188_159_712_781;
        warm.write_count = 1_589;
        verify_next266_manifest(&m, warm.clone()).unwrap();
        m.bootstrap_archive_sha256 = Some([
            0x2b, 0xd1, 0x87, 0x01, 0x7c, 0xa8, 0x49, 0x9a,
            0x9c, 0xee, 0x5b, 0x5d, 0x04, 0xc2, 0xe2, 0x8d,
            0x5c, 0x1a, 0x47, 0xd1, 0xec, 0xdd, 0xee, 0xcc,
            0xfb, 0xe4, 0x2e, 0xa0, 0x9e, 0x2d, 0x7c, 0x15,
        ]);
        verify_next266_manifest(&m, warm.clone()).unwrap();
        let mut wrong_bank = warm.clone();
        wrong_bank.bank_hash = "foreign".into();
        assert!(verify_next266_manifest(&m, wrong_bank).is_err());
        let mut wrong_warm_cursor = warm.clone();
        wrong_warm_cursor.next_write_version += 1;
        assert!(verify_next266_manifest(&m, wrong_warm_cursor).is_err());
        let mut wrong_cold_cursor = m.clone();
        wrong_cold_cursor.bootstrap.next_write_version += 1;
        wrong_cold_cursor.emitted_raw_write_versions.start += 1;
        assert!(verify_next266_manifest(&wrong_cold_cursor, warm.clone()).is_err());
        m.emitted_raw_write_versions.start += 1;
        assert!(verify_next266_manifest(&m, warm.clone()).is_err());
        m.emitted_raw_write_versions.start -= 1;
        m.bootstrap_archive_sha256 = Some([0xff; 32]);
        assert!(verify_next266_manifest(&m, warm.clone()).is_err());
        m.bootstrap_archive_sha256 = None;
        m.output_slot_count -= 1;
        assert!(verify_next266_manifest(&m, warm.clone()).is_err());
        assert!(verify_next266_manifest(
            &fixture_manifest(&EPOCH266_115127248_RECORDER_DISK), warm
        ).is_err());
    }

    #[test]
    fn following266_accepts_local_cursor_translation_only_at_the_verified_bank() {
        let mut m = fixture_manifest(&EPOCH266_115139016_RECORDER_DISK);
        m.bootstrap.write_count = 0;
        m.bootstrap.next_write_version = 188_195_934_302;
        m.terminal.next_write_version = m.bootstrap.next_write_version + 10;
        m.emitted_raw_write_versions = m.bootstrap.next_write_version..m.terminal.next_write_version;
        m.bootstrap_archive_sha256 = None;
        m.runtime.generation_profile =
            "jetstreamer-node/0.9.0/old-faithful-to-horizon-v2@6763de72d34a2fbb146401b6cca330d8e19f657a".into();
        let mut warm = m.bootstrap.clone();
        warm.next_write_version = 188_191_376_711;
        warm.write_count = 1_559;
        verify_following266_manifest(&m, warm.clone()).unwrap();
        m.bootstrap_archive_sha256 = Some([
            0x1e, 0xcf, 0x04, 0x14, 0x7e, 0x8f, 0xa7, 0x51,
            0x5a, 0x2a, 0x28, 0x0a, 0xf6, 0x3a, 0xea, 0xc5,
            0x67, 0xc4, 0x5a, 0x8a, 0x57, 0xb8, 0xab, 0x07,
            0x71, 0xa0, 0x7b, 0xb5, 0x07, 0x49, 0xee, 0xa2,
        ]);
        verify_following266_manifest(&m, warm.clone()).unwrap();
        for (field, changed) in [
            ("slot", json!(115_133_732)),
            ("bank_hash", json!("foreign")),
            ("accounts_hash", json!("foreign")),
            ("last_blockhash", json!("foreign")),
            ("capitalization", json!(6)),
            ("transaction_count", json!(3)),
            ("tick_height", json!(5)),
            ("slot_complete", json!(false)),
        ] {
            let mut changed_warm = json!(&warm);
            changed_warm[field] = changed;
            let changed_warm = serde_json::from_value(changed_warm).unwrap();
            assert!(verify_following266_manifest(&m, changed_warm).is_err(), "{field}");
        }
        let mut wrong_warm_cursor = warm.clone();
        wrong_warm_cursor.next_write_version += 1;
        assert!(verify_following266_manifest(&m, wrong_warm_cursor).is_err());
        let mut wrong_cold_cursor = m.clone();
        wrong_cold_cursor.bootstrap.next_write_version += 1;
        wrong_cold_cursor.emitted_raw_write_versions.start += 1;
        assert!(verify_following266_manifest(&wrong_cold_cursor, warm.clone()).is_err());
        m.emitted_raw_write_versions.start += 1;
        assert!(verify_following266_manifest(&m, warm.clone()).is_err());
        m.emitted_raw_write_versions.start -= 1;
        m.bootstrap_archive_sha256 = Some([0xff; 32]);
        assert!(verify_following266_manifest(&m, warm.clone()).is_err());
        m.bootstrap_archive_sha256 = None;
        m.output_slot_count -= 1;
        assert!(verify_following266_manifest(&m, warm.clone()).is_err());
        assert!(verify_following266_manifest(
            &fixture_manifest(&EPOCH266_115133733_RECORDER_DISK), warm
        ).is_err());
    }

    #[test]
    fn standalone_229_rejects_foreign_and_truncated_manifests() {
        let scope = &EPOCH229_98986209_STANDALONE_DISK;
        authorize_manifest(scope, &fixture_manifest(scope)).unwrap();
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH230_99641735_STOCK_DISK)).is_err());

        let mut changed = fixture_manifest(scope);
        changed.terminal.slot -= 1;
        assert!(authorize_manifest(scope, &changed).is_err());

        let mut changed = fixture_manifest(scope);
        changed.bootstrap.slot -= 1;
        assert!(authorize_manifest(scope, &changed).is_err());

        let mut changed = fixture_manifest(scope);
        changed.runtime.runtime_profile = "solana-v1.8.11".to_owned();
        assert!(authorize_manifest(scope, &changed).is_err());
    }

    #[test]
    fn epoch296_128199943_uses_the_verified_predecessor_checkpoint() {
        let scope = &EPOCH296_128199943_ADJACENT;
        assert_eq!(scope.bootstrap, 128_193_392);
        assert_eq!(scope.first_record, scope.bootstrap + 1);
        assert_eq!(scope.last - scope.bootstrap, 6_551);
        assert_eq!(scope.bootstrap_accounts, EPOCH296_128193392_ADJACENT.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH296_128193392_ADJACENT.terminal_block);
    }

    #[test]
    fn standalone_264_retry_preserves_checkpoints_in_a_disjoint_768_gib_tree() {
        let original = &EPOCH264_114114098_STANDALONE_DISK;
        let retry = &EPOCH264_114114098_RETRY_DISK;
        assert_ne!(retry.root, original.root);
        assert_ne!(retry.state, original.state);
        assert_ne!(retry.unit, original.unit);
        assert_ne!(retry.guard, original.guard);
        assert_ne!(retry.timer, original.timer);
        assert_eq!(retry.cap, 768 << 30);
        assert_eq!(retry.worker_sha, original.worker_sha);
        assert_eq!((retry.bootstrap, retry.first_record, retry.last), (114_086_812, 114_086_813, 114_114_098));
        assert_eq!(retry.bootstrap_accounts, original.bootstrap_accounts);
        assert_eq!(retry.terminal_accounts, original.terminal_accounts);
        let mut manifest = fixture_manifest(retry);
        authorize_manifest(retry, &manifest).unwrap();
        manifest.terminal.slot -= 1;
        assert!(authorize_manifest(retry, &manifest).is_err());
    }

    #[test]
    fn standalone_264_keeps_the_verified_boundary_and_output_extent() {
        let scope = &EPOCH264_114114098_STANDALONE_DISK;
        let predecessor = &EPOCH264_CHECKPOINT_RETAINED_114086812_DISK;
        assert_eq!(scope.bootstrap, predecessor.last);
        assert_eq!(scope.bootstrap_accounts, predecessor.terminal_accounts);
        assert_eq!(scope.bootstrap_block, predecessor.terminal_block);
        assert_eq!(scope.worker_sha, predecessor.worker_sha);
        assert_eq!(scope.first_record, scope.bootstrap + 1);
        assert_eq!(scope.last - scope.first_record + 1, 27_286);
        let mut manifest = fixture_manifest(scope);
        authorize_manifest(scope, &manifest).unwrap();
        manifest.terminal.slot -= 1;
        assert!(authorize_manifest(scope, &manifest).is_err());
    }

    #[test]
    fn disk_264_retains_the_original_checkpoint_and_archive_identity() {
        let disk = &EPOCH264_CHECKPOINT_RETAINED_114079612_DISK;
        let prior = &EPOCH264_CHECKPOINT_RETAINED_114079612;
        assert_eq!((disk.bootstrap, disk.first_record, disk.last), (114_058_310, 114_058_311, 114_079_612));
        assert_eq!(disk.bootstrap_accounts, prior.bootstrap_accounts);
        assert_eq!(disk.terminal_accounts, prior.terminal_accounts);
        assert_eq!(disk.terminal_block, prior.terminal_block);
        assert_eq!(disk.intermediate, prior.intermediate);
        assert_eq!((disk.node, disk.worker, disk.worker_sha, disk.archive),
                   (prior.node, prior.worker, prior.worker_sha, prior.archive));
        assert_ne!(disk.root, prior.root);
        assert_eq!(disk.cap, 424_u64 << 30);
    }

    #[test]
    fn retained_266_115155416_requires_exact_warm_seam_and_full_extent() {
        let scope = &EPOCH266_115155416_RETAINED_DISK;
        assert_eq!(scope.first_record, EPOCH266_115133733_RECORDER_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 21683);
        assert_eq!(scope.worker_sha, EPOCH266_115133733_RECORDER_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH266_115133733_RECORDER_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH266_115133733_RECORDER_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH266_115133733_RECORDER_DISK.terminal_block);
        assert_eq!(scope.intermediate.len(), 3);
        assert_eq!(scope.intermediate[2].0, EPOCH266_115150480_RETAINED_DISK.last);
        assert_eq!(&scope.intermediate[..2], EPOCH266_115150480_RETAINED_DISK.intermediate);
        assert_eq!(scope.cap, 192 << 30);
    }
    #[test]
    fn retained_266_115161723_requires_exact_warm_seam_and_full_extent() {
        let scope = &EPOCH266_115161723_RETAINED_DISK;
        assert_eq!(scope.first_record, EPOCH266_115133733_RECORDER_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 27990);
        assert_eq!(scope.worker_sha, EPOCH266_115133733_RECORDER_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH266_115133733_RECORDER_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH266_115133733_RECORDER_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH266_115133733_RECORDER_DISK.terminal_block);
        assert_eq!(scope.intermediate.len(), 4);
        assert_eq!(scope.intermediate[3].0, EPOCH266_115155416_RETAINED_DISK.last);
        assert_eq!(&scope.intermediate[..3], EPOCH266_115155416_RETAINED_DISK.intermediate);
        assert_eq!(scope.cap, 160 << 30);
    }
    #[test]
    fn retained_266_115167580_requires_exact_warm_seam_and_full_extent() {
        let scope = &EPOCH266_115167580_RETAINED_DISK;
        assert_eq!(scope.first_record, EPOCH266_115133733_RECORDER_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 33847);
        assert_eq!(scope.worker_sha, EPOCH266_115133733_RECORDER_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH266_115133733_RECORDER_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH266_115133733_RECORDER_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH266_115133733_RECORDER_DISK.terminal_block);
        assert_eq!(scope.intermediate.len(), 5);
        assert_eq!(scope.intermediate[4].0, EPOCH266_115161723_RETAINED_DISK.last);
        assert_eq!(&scope.intermediate[..4], EPOCH266_115161723_RETAINED_DISK.intermediate);
        assert_eq!(scope.cap, 208 << 30);
    }
    #[test]
    fn retained_266_115174703_requires_exact_warm_seam_and_full_extent() {
        let scope = &EPOCH266_115174703_RETAINED_DISK;
        assert_eq!(scope.first_record, EPOCH266_115133733_RECORDER_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 40970);
        assert_eq!(scope.worker_sha, EPOCH266_115133733_RECORDER_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH266_115133733_RECORDER_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH266_115133733_RECORDER_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH266_115133733_RECORDER_DISK.terminal_block);
        assert_eq!(scope.intermediate.len(), 6);
        assert_eq!(scope.intermediate[5].0, EPOCH266_115167580_RETAINED_DISK.last);
        assert_eq!(&scope.intermediate[..5], EPOCH266_115167580_RETAINED_DISK.intermediate);
        assert_eq!(scope.cap, 272 << 30);
    }
    #[test]
    fn retained_266_115150480_requires_exact_warm_seam_and_full_extent() {
        let scope = &EPOCH266_115150480_RETAINED_DISK;
        assert_eq!(scope.first_record, EPOCH266_115133733_RECORDER_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 16747);
        assert_eq!(scope.worker_sha, EPOCH266_115133733_RECORDER_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH266_115133733_RECORDER_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH266_115133733_RECORDER_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH266_115133733_RECORDER_DISK.terminal_block);
        assert_eq!(scope.intermediate.len(), 2);
        assert_eq!(scope.intermediate[1].0, EPOCH266_115143762_RETAINED_DISK.last);
        assert_eq!(scope.cap, 192 << 30);
    }
    #[test]
    fn retained_266_115143762_requires_exact_warm_seam_and_full_extent() {
        let scope = &EPOCH266_115143762_RETAINED_DISK;
        assert_eq!(scope.first_record, EPOCH266_115133733_RECORDER_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 10029);
        assert_eq!(scope.worker_sha, EPOCH266_115133733_RECORDER_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH266_115133733_RECORDER_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH266_115133733_RECORDER_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH266_115133733_RECORDER_DISK.terminal_block);
        assert_eq!(scope.intermediate.len(), 1);
        assert_eq!(scope.intermediate[0].0, EPOCH266_115139016_RECORDER_DISK.last);
        assert_eq!(scope.cap, 192 << 30);
    }
    #[test]
    fn retained_264_114149276_retry_requires_exact_warm_seam_and_full_extent() {
        let scope = &EPOCH264_114149276_RETRY_RETAINED_DISK;
        assert_eq!(scope.first_record, EPOCH264_114128536_STANDALONE_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 20740);
        assert_eq!(scope.worker_sha, EPOCH264_114128536_STANDALONE_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH264_114128536_STANDALONE_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH264_114128536_STANDALONE_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH264_114128536_STANDALONE_DISK.terminal_block);
        assert_eq!(scope.intermediate.len(), 2);
        assert_eq!(scope.intermediate[0], EPOCH264_114141852_RETAINED_DISK.intermediate[0]);
        assert_eq!(scope.intermediate[1].0, EPOCH264_114141852_RETAINED_DISK.last);
        assert_eq!(scope.cap, 484 << 30);
    }
    #[test]
    fn retained_264_114149276_startup3_requires_exact_warm_seam_and_full_extent() {
        let scope = &EPOCH264_114149276_STARTUP3_RETAINED_DISK;
        assert_eq!(scope.first_record, EPOCH264_114128536_STANDALONE_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 20740);
        assert_eq!(scope.worker_sha, EPOCH264_114128536_STANDALONE_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH264_114128536_STANDALONE_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH264_114128536_STANDALONE_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH264_114128536_STANDALONE_DISK.terminal_block);
        assert_eq!(scope.intermediate.len(), 2);
        assert_eq!(scope.intermediate[0], EPOCH264_114141852_RETAINED_DISK.intermediate[0]);
        assert_eq!(scope.intermediate[1].0, EPOCH264_114141852_RETAINED_DISK.last);
        assert_eq!(scope.cap, 484 << 30);
    }
    #[test]
    fn retained_264_114156709_requires_exact_warm_seam_and_full_extent() {
        let scope = &EPOCH264_114156709_RETAINED_DISK;
        assert_eq!(scope.first_record, EPOCH264_114128536_STANDALONE_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 28173);
        assert_eq!(scope.worker_sha, EPOCH264_114128536_STANDALONE_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH264_114128536_STANDALONE_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH264_114128536_STANDALONE_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH264_114128536_STANDALONE_DISK.terminal_block);
        assert_eq!(scope.intermediate.len(), 3);
        assert_eq!(scope.intermediate[0], EPOCH264_114141852_RETAINED_DISK.intermediate[0]);
        assert_eq!(scope.intermediate[1].0, EPOCH264_114141852_RETAINED_DISK.last);
        assert_eq!(scope.cap, 704 << 30);
        assert_eq!(scope.intermediate[2].0, 114_149_276);
    }
    #[test]
    fn retained_264_114149276_requires_exact_warm_seam_and_full_extent() {
        let scope = &EPOCH264_114149276_RETAINED_DISK;
        assert_eq!(scope.first_record, EPOCH264_114128536_STANDALONE_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 20740);
        assert_eq!(scope.worker_sha, EPOCH264_114128536_STANDALONE_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH264_114128536_STANDALONE_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH264_114128536_STANDALONE_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH264_114128536_STANDALONE_DISK.terminal_block);
        assert_eq!(scope.intermediate.len(), 2);
        assert_eq!(scope.intermediate[0], EPOCH264_114141852_RETAINED_DISK.intermediate[0]);
        assert_eq!(scope.intermediate[1].0, EPOCH264_114141852_RETAINED_DISK.last);
        assert_eq!(scope.cap, 384 << 30);
    }
    #[test]
    fn retained_264_114141852_requires_exact_warm_seam_and_full_extent() {
        let scope = &EPOCH264_114141852_RETAINED_DISK;
        assert_eq!(scope.first_record, EPOCH264_114128536_STANDALONE_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 13316);
        assert_eq!(scope.worker_sha, EPOCH264_114128536_STANDALONE_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH264_114128536_STANDALONE_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH264_114128536_STANDALONE_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH264_114128536_STANDALONE_DISK.terminal_block);
        assert_eq!(scope.intermediate.len(), 1);
        assert_eq!(scope.intermediate[0].0, EPOCH264_114135306_STANDALONE_DISK.last);
        assert_eq!(scope.cap, 384 << 30);
    }
    #[test]
    fn standalone_264_114135306_enforces_the_next_disjoint_segment() {
        let scope = &EPOCH264_114135306_STANDALONE_DISK;
        assert_eq!(scope.first_record, EPOCH264_114128536_STANDALONE_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 6770);
        assert_eq!(scope.worker_sha, EPOCH264_114128536_STANDALONE_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH264_114128536_STANDALONE_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH264_114128536_STANDALONE_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH264_114128536_STANDALONE_DISK.terminal_block);
        assert_eq!(scope.cap, 384 << 30);
    }

    #[test]
    fn standalone_264_114128536_enforces_the_next_disjoint_segment() {
        let scope = &EPOCH264_114128536_STANDALONE_DISK;
        assert_eq!(scope.first_record, EPOCH264_114121424_STANDALONE_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 7112);
        assert_eq!(scope.worker_sha, EPOCH264_114121424_STANDALONE_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH264_114121424_STANDALONE_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH264_114121424_STANDALONE_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH264_114121424_STANDALONE_DISK.terminal_block);
        assert_eq!(scope.cap, 384 << 30);
    }

    #[test]
    fn standalone_264_114121424_enforces_the_next_disjoint_segment() {
        let scope = &EPOCH264_114121424_STANDALONE_DISK;
        assert_eq!(scope.first_record, EPOCH264_114114098_RETRY_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 7326);
        assert_eq!(scope.worker_sha, EPOCH264_114114098_RETRY_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH264_114114098_RETRY_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH264_114114098_RETRY_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH264_114114098_RETRY_DISK.terminal_block);
        assert_eq!(scope.cap, 384 << 30);
    }

    #[test]
    fn retained_212_91664048_requires_the_complete_extent_and_five_checkpoints() {
        let scope = &EPOCH212_91664048_RETAINED_DISK;
        assert_eq!(scope.first_record, 91_635_542);
        assert_eq!(scope.last - scope.first_record + 1, 28_507);
        assert_eq!(scope.intermediate.len(), 3);
        assert_eq!(scope.intermediate[0], EPOCH212_91649763_RETAINED_DISK.intermediate[0]);
        assert_eq!(scope.intermediate[1].0, 91_649_763);
        assert_eq!(scope.intermediate[2].0, 91_656_907);
        assert!(scope.intermediate[2].1.ends_with("next_write_version=92071525255"));
        assert!(scope.intermediate[1].1.ends_with("next_write_version=92055904684"));
        assert_eq!(scope.worker_sha, EPOCH212_91649763_RETAINED_DISK.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH212_91649763_RETAINED_DISK)).is_err());
        for terminal in [false, true] {
            let mut changed = fixture_manifest(scope);
            if terminal { changed.terminal.accounts_hash = "foreign".into(); }
            else { changed.bootstrap.accounts_hash = "foreign".into(); }
            assert!(authorize_manifest(scope, &changed).is_err());
        }
    }

    #[test]
    fn retained_212_91685157_requires_the_complete_extent_and_eight_checkpoints() {
        let scope = &EPOCH212_91685157_RETAINED_DISK;
        assert_eq!(scope.first_record, 91_635_542);
        assert_eq!(scope.last - scope.first_record + 1, 49_616);
        assert_eq!(scope.intermediate.len(), 6);
        assert_eq!(&scope.intermediate[..5], EPOCH212_91677935_RETAINED_DISK.intermediate);
        assert_eq!(scope.intermediate[5].0,91_677_935);
        assert!(scope.intermediate[5].1.ends_with("next_write_version=92118811955"));
        let example: Value=serde_json::from_slice(include_bytes!("../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_source/source-prospect.json")).unwrap();
        for (slot,message) in scope.intermediate {
            let key=slot.to_string();
            let cp = &example["obligations"][key.as_str()];
            assert_eq!(cp.as_object().unwrap().len(),10);
            assert_eq!(cp["slot"],*slot);
            assert_eq!(*message,format!(
                "historical checkpoint slot={slot} bank_hash={} accounts_hash={} last_blockhash={} capitalization={} transactions={} tick_height={} complete={} writes={} next_write_version={}",
                cp["bank_hash"].as_str().unwrap(),cp["accounts_hash"].as_str().unwrap(),cp["last_blockhash"].as_str().unwrap(),
                cp["capitalization"],cp["transaction_count"],cp["tick_height"],cp["slot_complete"],cp["write_count"],cp["next_write_version"]));
        }
        assert_eq!(scope.worker_sha, EPOCH212_91649763_RETAINED_DISK.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH212_91649763_RETAINED_DISK)).is_err());
        for terminal in [false, true] {
            let mut changed = fixture_manifest(scope);
            if terminal { changed.terminal.accounts_hash = "foreign".into(); }
            else { changed.bootstrap.accounts_hash = "foreign".into(); }
            assert!(authorize_manifest(scope, &changed).is_err());
        }
    }
    #[test]
    fn retained_212_91692166_requires_the_complete_extent_and_eight_checkpoints() {
        let scope = &EPOCH212_91692166_RETAINED_DISK;
        assert_eq!(scope.first_record, 91_635_542);
        assert_eq!(scope.last - scope.first_record + 1, 56_625);
        assert_eq!(scope.intermediate.len(), 7);
        assert_eq!(&scope.intermediate[..6], EPOCH212_91685157_RETAINED_DISK.intermediate);
        assert_eq!(scope.intermediate[6].0,91_685_157);
        assert!(scope.intermediate[6].1.ends_with("next_write_version=92134885252"));
        let example: Value=serde_json::from_slice(include_bytes!("../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_retained/basis.json")).unwrap();
        for (slot,message) in scope.intermediate {
            let key=slot.to_string();
            let cp = &example["documents"]["profile.json"]["checkpoint_obligations"][key.as_str()];
            assert_eq!(cp.as_object().unwrap().len(),10);
            assert_eq!(cp["slot"],*slot);
            assert_eq!(*message,format!(
                "historical checkpoint slot={slot} bank_hash={} accounts_hash={} last_blockhash={} capitalization={} transactions={} tick_height={} complete={} writes={} next_write_version={}",
                cp["bank_hash"].as_str().unwrap(),cp["accounts_hash"].as_str().unwrap(),cp["last_blockhash"].as_str().unwrap(),
                cp["capitalization"],cp["transaction_count"],cp["tick_height"],cp["slot_complete"],cp["write_count"],cp["next_write_version"]));
        }
        assert_eq!(scope.worker_sha, EPOCH212_91649763_RETAINED_DISK.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH212_91649763_RETAINED_DISK)).is_err());
        for terminal in [false, true] {
            let mut changed = fixture_manifest(scope);
            if terminal { changed.terminal.accounts_hash = "foreign".into(); }
            else { changed.bootstrap.accounts_hash = "foreign".into(); }
            assert!(authorize_manifest(scope, &changed).is_err());
        }
    }
    #[test]
    fn retained_212_91692166_v2_requires_the_complete_extent_and_eight_checkpoints() {
        let scope = &EPOCH212_91692166_RETAINED_DISK_V2;
        assert_eq!(scope.first_record, 91_635_542);
        assert_eq!(scope.last - scope.first_record + 1, 56_625);
        assert_eq!(scope.intermediate.len(), 7);
        assert_eq!(&scope.intermediate[..6], EPOCH212_91685157_RETAINED_DISK.intermediate);
        assert_eq!(scope.intermediate[6].0,91_685_157);
        assert!(scope.intermediate[6].1.ends_with("next_write_version=92134885252"));
        let example: Value=serde_json::from_slice(include_bytes!("../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_retained_retry_v2/basis.json")).unwrap();
        for (slot,message) in scope.intermediate {
            let key=slot.to_string();
            let cp = &example["documents"]["profile.json"]["checkpoint_obligations"][key.as_str()];
            assert_eq!(cp.as_object().unwrap().len(),10);
            assert_eq!(cp["slot"],*slot);
            assert_eq!(*message,format!(
                "historical checkpoint slot={slot} bank_hash={} accounts_hash={} last_blockhash={} capitalization={} transactions={} tick_height={} complete={} writes={} next_write_version={}",
                cp["bank_hash"].as_str().unwrap(),cp["accounts_hash"].as_str().unwrap(),cp["last_blockhash"].as_str().unwrap(),
                cp["capitalization"],cp["transaction_count"],cp["tick_height"],cp["slot_complete"],cp["write_count"],cp["next_write_version"]));
        }
        assert_eq!(scope.worker_sha, EPOCH212_91649763_RETAINED_DISK.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH212_91649763_RETAINED_DISK)).is_err());
        for terminal in [false, true] {
            let mut changed = fixture_manifest(scope);
            if terminal { changed.terminal.accounts_hash = "foreign".into(); }
            else { changed.bootstrap.accounts_hash = "foreign".into(); }
            assert!(authorize_manifest(scope, &changed).is_err());
        }
    }

    #[test]
    fn retained_212_91677935_requires_the_complete_extent_and_seven_checkpoints() {
        let scope = &EPOCH212_91677935_RETAINED_DISK;
        assert_eq!(scope.first_record, 91_635_542);
        assert_eq!(scope.last - scope.first_record + 1, 42_394);
        assert_eq!(scope.intermediate.len(), 5);
        assert_eq!(&scope.intermediate[..4], EPOCH212_91671049_RETAINED_DISK.intermediate);
        assert_eq!(scope.intermediate[4].0,91_671_049);
        assert!(scope.intermediate[4].1.ends_with("next_write_version=92103290853"));
        let example: Value=serde_json::from_slice(include_bytes!("../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_retained/verified-prefix-example.json")).unwrap();
        for (slot,message) in scope.intermediate {
            let key=slot.to_string();
            let cp = &example["profile"]["checkpoint_obligations"][key.as_str()];
            assert_eq!(cp.as_object().unwrap().len(),10);
            assert_eq!(cp["slot"],*slot);
            assert_eq!(*message,format!(
                "historical checkpoint slot={slot} bank_hash={} accounts_hash={} last_blockhash={} capitalization={} transactions={} tick_height={} complete={} writes={} next_write_version={}",
                cp["bank_hash"].as_str().unwrap(),cp["accounts_hash"].as_str().unwrap(),cp["last_blockhash"].as_str().unwrap(),
                cp["capitalization"],cp["transaction_count"],cp["tick_height"],cp["slot_complete"],cp["write_count"],cp["next_write_version"]));
        }
        assert_eq!(scope.worker_sha, EPOCH212_91649763_RETAINED_DISK.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH212_91649763_RETAINED_DISK)).is_err());
        for terminal in [false, true] {
            let mut changed = fixture_manifest(scope);
            if terminal { changed.terminal.accounts_hash = "foreign".into(); }
            else { changed.bootstrap.accounts_hash = "foreign".into(); }
            assert!(authorize_manifest(scope, &changed).is_err());
        }
    }

    #[test]
    fn retained_212_91671049_requires_the_complete_extent_and_six_checkpoints() {
        let scope = &EPOCH212_91671049_RETAINED_DISK;
        assert_eq!(scope.first_record, 91_635_542);
        assert_eq!(scope.last - scope.first_record + 1, 35_508);
        assert_eq!(scope.intermediate.len(), 4);
        assert_eq!(scope.intermediate[0], EPOCH212_91649763_RETAINED_DISK.intermediate[0]);
        assert_eq!(scope.intermediate[1].0, 91_649_763);
        assert_eq!(scope.intermediate[2].0, 91_656_907);
        assert!(scope.intermediate[2].1.ends_with("next_write_version=92071525255"));
        assert!(scope.intermediate[1].1.ends_with("next_write_version=92055904684"));
        assert_eq!(scope.intermediate[3].0,91_664_048);
        assert!(scope.intermediate[3].1.ends_with("next_write_version=92087357381"));
        assert_eq!(scope.worker_sha, EPOCH212_91649763_RETAINED_DISK.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH212_91649763_RETAINED_DISK)).is_err());
        for terminal in [false, true] {
            let mut changed = fixture_manifest(scope);
            if terminal { changed.terminal.accounts_hash = "foreign".into(); }
            else { changed.bootstrap.accounts_hash = "foreign".into(); }
            assert!(authorize_manifest(scope, &changed).is_err());
        }
    }

    #[test]
    fn retained_212_91656907_requires_the_complete_extent_and_four_checkpoints() {
        let scope = &EPOCH212_91656907_RETAINED_DISK;
        assert_eq!(scope.first_record, 91_635_542);
        assert_eq!(scope.last - scope.first_record + 1, 21_366);
        assert_eq!(scope.intermediate.len(), 2);
        assert_eq!(scope.intermediate[0], EPOCH212_91649763_RETAINED_DISK.intermediate[0]);
        assert_eq!(scope.intermediate[1].0, 91_649_763);
        assert!(scope.intermediate[1].1.ends_with("next_write_version=92055904684"));
        assert_eq!(scope.worker_sha, EPOCH212_91649763_RETAINED_DISK.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH212_91649763_RETAINED_DISK)).is_err());
        for terminal in [false, true] {
            let mut changed = fixture_manifest(scope);
            if terminal { changed.terminal.accounts_hash = "foreign".into(); }
            else { changed.bootstrap.accounts_hash = "foreign".into(); }
            assert!(authorize_manifest(scope, &changed).is_err());
        }
    }

    #[test]
    fn retained_212_91649763_requires_the_complete_extent_and_three_checkpoints() {
        let scope = &EPOCH212_91649763_RETAINED_DISK;
        assert_eq!(scope.first_record, 91_635_542);
        assert_eq!(scope.last - scope.first_record + 1, 14_222);
        assert_eq!(scope.intermediate.len(), 1);
        assert_eq!(scope.intermediate[0].0, 91_642_648);
        assert_eq!(scope.worker_sha, EPOCH212_91642648_RECOVERED_DISK.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH212_91642648_RECOVERED_DISK)).is_err());
        let mut changed = fixture_manifest(scope);
        changed.bootstrap.accounts_hash = "foreign".into();
        assert!(authorize_manifest(scope, &changed).is_err());
        changed = fixture_manifest(scope);
        changed.terminal.accounts_hash = "foreign".into();
        assert!(authorize_manifest(scope, &changed).is_err());
    }

    #[test]
    fn recovered_212_91642648_enforces_the_disjoint_segment() {
        let scope = &EPOCH212_91642648_RECOVERED_DISK;
        assert_eq!(scope.first_record, 91_635_542);
        assert_eq!(scope.last - scope.first_record + 1, 7107);
        assert_eq!(scope.epoch, 212);
        assert_eq!(scope.runtime, "solana-v1.6.16");
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH212)).is_err());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH230_99673304_STOCK_DISK)).is_err());
        // Full cold-cursor equality is bound to the actual Bank at collection.
        assert_eq!(scope.cap, 192 << 30);
    }

    #[test]
    fn retained_230_99689371_requires_exact_warm_seam_and_full_extent() {
        let scope = &EPOCH230_99689371_RETAINED_DISK;
        assert_eq!(scope.first_record, EPOCH230_99665644_STOCK_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 23727);
        assert_eq!(scope.worker_sha, EPOCH230_99665644_STOCK_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH230_99665644_STOCK_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH230_99665644_STOCK_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH230_99665644_STOCK_DISK.terminal_block);
        assert_eq!(scope.intermediate.len(), 2);
        assert_eq!(scope.intermediate[1].0, EPOCH230_99681184_RETAINED_DISK.last);
        assert!(scope.intermediate[1].1.ends_with("writes=653 next_write_version=117377034019"));
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH230_99681184_RETAINED_DISK)).is_err());
        assert_eq!(scope.intermediate[0], EPOCH230_99681184_RETAINED_DISK.intermediate[0]);
        assert_eq!(scope.cap, 192 << 30);
    }
    #[test]
    fn retained_230_99689371_retry_requires_exact_warm_seam_and_full_extent() {
        let scope = &EPOCH230_99689371_RETRY_RETAINED_DISK;
        assert_eq!(scope.first_record, EPOCH230_99665644_STOCK_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 23727);
        assert_eq!(scope.worker_sha, EPOCH230_99665644_STOCK_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH230_99665644_STOCK_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH230_99665644_STOCK_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH230_99665644_STOCK_DISK.terminal_block);
        assert_eq!(scope.intermediate.len(), 2);
        assert_eq!(scope.intermediate[1].0, EPOCH230_99681184_RETAINED_DISK.last);
        assert!(scope.intermediate[1].1.ends_with("writes=653 next_write_version=117377034019"));
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH230_99681184_RETAINED_DISK)).is_err());
        assert_eq!(scope.intermediate[0], EPOCH230_99681184_RETAINED_DISK.intermediate[0]);
        assert_eq!(scope.cap, 288 << 30);
    }
    #[test]
    fn retained_230_99698428_requires_exact_warm_seam_and_full_extent() {
        let scope = &EPOCH230_99698428_RETAINED_DISK;
        assert_eq!(scope.first_record, EPOCH230_99665644_STOCK_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 32784);
        assert_eq!(scope.worker_sha, EPOCH230_99665644_STOCK_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH230_99665644_STOCK_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH230_99665644_STOCK_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH230_99665644_STOCK_DISK.terminal_block);
        assert_eq!(scope.intermediate.len(), 3);
        let prior=&EPOCH230_99689371_RETRY_RETAINED_DISK;
        assert_eq!(&scope.intermediate[..2], prior.intermediate);
        assert_eq!(scope.intermediate[2].0, prior.last);
        assert!(scope.intermediate[2].1.ends_with("writes=662 next_write_version=117404387187"));
        assert!(authorize_manifest(scope, &fixture_manifest(prior)).is_err());
        assert_eq!(scope.intermediate[1].0, EPOCH230_99681184_RETAINED_DISK.last);
        assert!(scope.intermediate[1].1.ends_with("writes=653 next_write_version=117377034019"));
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH230_99681184_RETAINED_DISK)).is_err());
        assert_eq!(scope.intermediate[0], EPOCH230_99681184_RETAINED_DISK.intermediate[0]);
        assert_eq!(scope.cap, 384 << 30);
    }
    #[test]
    fn retained_230_99681184_requires_exact_warm_seam_and_full_extent() {
        let scope = &EPOCH230_99681184_RETAINED_DISK;
        assert_eq!(scope.first_record, EPOCH230_99665644_STOCK_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 15540);
        assert_eq!(scope.worker_sha, EPOCH230_99665644_STOCK_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH230_99665644_STOCK_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH230_99665644_STOCK_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH230_99665644_STOCK_DISK.terminal_block);
        assert_eq!(scope.intermediate.len(), 1);
        assert_eq!(scope.intermediate[0].0, EPOCH230_99673304_STOCK_DISK.last);
        assert!(scope.intermediate[0].1.ends_with("writes=215 next_write_version=117351168029"));
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH230_99673304_STOCK_DISK)).is_err());
        assert_eq!(scope.cap, 192 << 30);
    }
    #[test]
    fn stock_230_99673304_enforces_the_next_disjoint_segment() {
        let scope = &EPOCH230_99673304_STOCK_DISK;
        assert_eq!(scope.first_record, EPOCH230_99665644_STOCK_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 7660);
        assert_eq!(scope.worker_sha, EPOCH230_99665644_STOCK_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH230_99665644_STOCK_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH230_99665644_STOCK_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH230_99665644_STOCK_DISK.terminal_block);
        assert_eq!(scope.cap, 192 << 30);
    }

    #[test]
    fn stock_230_99665644_enforces_the_next_disjoint_segment() {
        let scope = &EPOCH230_99665644_STOCK_DISK;
        assert_eq!(scope.first_record, EPOCH230_99657573_STOCK_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 8071);
        assert_eq!(scope.worker_sha, EPOCH230_99657573_STOCK_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH230_99657573_STOCK_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH230_99657573_STOCK_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH230_99657573_STOCK_DISK.terminal_block);
        assert_eq!(scope.cap, 192 << 30);
    }

    #[test]
    fn stock_230_99657573_enforces_the_next_disjoint_segment() {
        let scope = &EPOCH230_99657573_STOCK_DISK;
        assert_eq!(scope.first_record, EPOCH230_99649822_STOCK_DISK.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 7751);
        assert_eq!(scope.worker_sha, EPOCH230_99649822_STOCK_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH230_99649822_STOCK_DISK)).is_err());
        assert_eq!(scope.bootstrap_accounts, EPOCH230_99649822_STOCK_DISK.terminal_accounts);
        assert_eq!(scope.bootstrap_block, EPOCH230_99649822_STOCK_DISK.terminal_block);
        assert_eq!(scope.cap, 192 << 30);
    }

    #[test]
    fn stock_230_99649822_enforces_the_next_disjoint_segment() {
        let scope = &EPOCH230_99649822_STOCK_DISK;
        assert_eq!(scope.first_record, EPOCH230_99641735_CORRECTED.last + 1);
        assert_eq!(scope.last - scope.first_record + 1, 8087);
        assert_eq!(scope.worker_sha, EPOCH230_99641735_STOCK_DISK.worker_sha);
        assert_ne!(scope.worker_sha, EPOCH230_99641735_CORRECTED.worker_sha);
        assert!(authorize_manifest(scope, &fixture_manifest(scope)).is_ok());
        assert!(authorize_manifest(scope, &fixture_manifest(&EPOCH230_99641735_CORRECTED)).is_err());
        assert_eq!(scope.cap, 192 << 30);
    }

    #[test]
    fn hourly_manifests_exclude_warmup_and_bind_their_terminal() {
        for scope in [
            &EPOCH212,
            &EPOCH212_91621382,
            &EPOCH212_91628579,
            &EPOCH224,
            &EPOCH230_99571829,
            &EPOCH230_99579782,
            &EPOCH230_99579782_RETRY,
            &EPOCH230_99587581_ADJACENT,
            &EPOCH230_99595323_ADJACENT,
            &EPOCH230_99603083_ADJACENT,
            &EPOCH230_99610874_ADJACENT,
            &EPOCH230_99610874_TRACE,
            &EPOCH230_99610874_REPAIR,
            &EPOCH230_99610874_COLD_CURSOR_RETRY,
            &EPOCH230_99610874_SCRATCH_RETRY,
            &EPOCH230_99610874_SCRATCH_RETRY_V4,
            &EPOCH230_99618434_RETAINED,
            &EPOCH230_99625903_RETAINED,
            &EPOCH296_128186873_HELD,
            &EPOCH296_128193392_ADJACENT,
            &EPOCH296_128199943_ADJACENT,
            &EPOCH296_128207919_ADJACENT,
            &EPOCH296_128215124_ADJACENT,
            &EPOCH296_128221989_ADJACENT,
            &EPOCH296_128229757_ADJACENT,
            &EPOCH296_128237150_ADJACENT,
            &EPOCH296_128245311_RETAINED_SPLIT,
            &EPOCH296_128258593_RETAINED_SPLIT,
            &EPOCH296_128273877_DIRECT_SPLIT,
            &EPOCH296_128287189_DIRECT_SPLIT,
            &EPOCH296_128301969_DIRECT_SPLIT,
            &EPOCH296_128311552_DIRECT_SPLIT,
            &EPOCH296_128311552_DIRECT_SPLIT_RETRY,
        ] {
            check_extent(scope);
        }
    }

    pub(super) fn fixture_manifest(scope: &Hourly) -> HistoricalSegmentManifest {
        let checkpoint = |slot, accounts_hash, last_blockhash| {
            json!({
                "slot": slot,
                "bank_hash": scope.bootstrap_block,
                "accounts_hash": accounts_hash,
                "last_blockhash": last_blockhash,
                "capitalization": 5,
                "transaction_count": 2,
                "tick_height": 4,
                "slot_complete": true,
                "write_count": 1,
                "next_write_version": 2
            })
        };
        serde_json::from_value(json!({
            "schema_version": 1,
            "epoch": scope.epoch,
            "output_slot_start": scope.first_record,
            "output_slot_count": scope.last - scope.first_record + 1,
            "runtime": {
                "generation_profile": "mainnet-historical",
                "runtime_profile": scope.runtime,
                "runtime_admission": "candidate",
                "runtime_revision": scope.revision,
                "runtime_toolchain": "rustc 1.51.0",
                "runtime_target": "x86_64-unknown-linux-gnu",
                "genesis_hash": GENESIS,
            },
            "worker_executable_sha256": scope.worker_sha,
            "archive_sha256": scope.worker_sha,
            "bootstrap": checkpoint(scope.bootstrap, scope.bootstrap_accounts, scope.bootstrap_block),
            "terminal": checkpoint(scope.last, scope.terminal_accounts, scope.terminal_block),
            "emitted_raw_write_versions": {"start": 1, "end": 2}
        }))
        .unwrap()
    }

    #[test]
    fn disk_epoch230_manifest_distinguishes_upstream_from_generating_checkout() {
        let scope = &EPOCH230_99633916_DISK;
        let mut manifest = fixture_manifest(scope);
        manifest.runtime.generation_profile =
            format!("jetstreamer-node/0.9.0/old-faithful-to-horizon-v2@{}", scope.revision);
        assert!(authorize_manifest(scope, &manifest).is_err());
        manifest.runtime.runtime_revision = epoch230_99633916::UPSTREAM_REVISION.to_owned();
        assert!(authorize_manifest(scope, &manifest).is_ok());
        manifest.runtime.generation_profile.push_str("-foreign");
        assert!(authorize_manifest(scope, &manifest).is_err());
    }

    #[test]
    fn direct_296_handoff_binds_each_segments_local_cursor() {
        let mut manifest = fixture_manifest(&EPOCH296_128273877_DIRECT_SPLIT);
        let prior = manifest.bootstrap.clone();
        manifest.bootstrap.write_count = 0;
        manifest.bootstrap.next_write_version = 100;
        manifest.terminal.next_write_version = 200;
        manifest.emitted_raw_write_versions = 100..200;
        assert!(verify_direct_296_bootstrap(&manifest, prior.clone()).is_ok());

        let mut altered = manifest.clone();
        altered.emitted_raw_write_versions.start += 1;
        assert!(verify_direct_296_bootstrap(&altered, prior.clone()).is_err());
        let mut altered = manifest.clone();
        altered.bootstrap.write_count = 1;
        assert!(verify_direct_296_bootstrap(&altered, prior.clone()).is_err());
        manifest.bootstrap.capitalization += 1;
        assert!(verify_direct_296_bootstrap(&manifest, prior).is_err());
    }

    fn check_extent(scope: &Hourly) {
        let mut manifest = fixture_manifest(scope);
        assert!(authorize_manifest(scope, &manifest).is_ok());
        manifest.output_slot_start = scope.first_record - 1;
        manifest.output_slot_count = scope.last - scope.first_record + 2;
        assert!(authorize_manifest(scope, &manifest).is_err());
        manifest.output_slot_start = scope.first_record;
        manifest.output_slot_count = scope.last - scope.first_record + 1;
        manifest.terminal.last_blockhash = scope.bootstrap_block.into();
        assert!(authorize_manifest(scope, &manifest).is_err());
    }

    #[test]
    fn held_epoch296_requires_the_complete_prior_bank_in_order() {
        let scope = &EPOCH296_128186873_HELD;
        let manifest = fixture_manifest(scope);
        let producer = exit::Producer {
            unit: scope.unit,
            invocation: "1234567890abcdef1234567890abcdef",
            pid: 212,
            node: Path::new(scope.node),
        };
        let boot = "0123456789abcdef0123456789abcdef";
        let captured = UnitState::from([
            ("ExecMainStartTimestampMonotonic".into(), "1".into()),
            ("ExecMainExitTimestampMonotonic".into(), "9".into()),
        ]);
        let manifest_path = Path::new(scope.root).join(scope.archive).with_extension("jet.segment.json");
        let marker = |timestamp: u64, module: &str, message: &str| json!({
            "_BOOT_ID": boot, "_SYSTEMD_UNIT": scope.unit, "_SYSTEMD_INVOCATION_ID": producer.invocation,
            "_SYSTEMD_CGROUP": format!("/system.slice/{}", scope.unit),
            "_PID": producer.pid.to_string(), "_UID": "1000", "_EXE": scope.node,
            "__MONOTONIC_TIMESTAMP": timestamp.to_string(),
            "MESSAGE": format!("[fixture INFO  {module}] {message}"),
        });
        let replay_module = "jetstreamer_node::historical_replay";
        let mut events = vec![
            marker(2, replay_module, &checkpoint_message(&manifest.bootstrap)),
            marker(3, replay_module, scope.intermediate[0].1),
            marker(4, replay_module, &checkpoint_message(&manifest.terminal)),
            marker(5, "jetstreamer_node", "snapshot verification complete"),
            marker(6, "jetstreamer_node", &format!("published verified historical segment evidence {}", manifest_path.display())),
        ];
        let check = |events: &[Value]| check_native_events(
            scope, events, &producer, boot, &captured, &manifest, &manifest_path,
        );
        assert!(check(&events).is_ok());
        events.swap(1, 2);
        assert!(check(&events).is_err());
        events.swap(1, 2);
        let altered = scope.intermediate[0].1.replace("next_write_version=262974922754", "next_write_version=262974922755");
        events[1] = marker(3, replay_module, &altered);
        assert!(check(&events).is_err());
        events.remove(1);
        assert!(check(&events).is_err());
    }

    #[test]
    fn foreign_or_unexpected_timer_never_authorizes_stop() {
        let scope = &EPOCH212;
        let invocation = "1234567890abcdef1234567890abcdef";
        let mut timer = UnitState::from([
            ("Id".into(), scope.timer.into()),
            ("Job".into(), "".into()),
            ("ActiveState".into(), "active".into()),
            ("Unit".into(), scope.guard.into()),
            ("InvocationID".into(), invocation.into()),
        ]);
        assert!(check_timer(scope, &timer, invocation).unwrap());
        assert!(check_timer(scope, &timer, "00000000000000000000000000000000").is_err());
        timer.insert("ActiveState".into(), "inactive".into());
        assert!(!check_timer(scope, &timer, invocation).unwrap());
        assert!(check_timer(scope, &timer, "00000000000000000000000000000000").is_err());
    }
}

pub(super) fn retained229_strict(sha: &str) -> Result<Value> {
    let plan = Reference::new(Path::new(EPOCH229_98994104_RETAINED_DISK.state).join("strict-overlap-plan.json"),sha);
    hourly229_98994104_retained::compare(&EPOCH229_98986209_FOURTH_CAUSAL_DISK,&EPOCH229_98994104_RETAINED_DISK,&plan)
}
pub(super) fn fifth229_strict(sha: &str) -> Result<Value> {
    let plan = Reference::new(Path::new(EPOCH229_98994104_FIFTH_DISK.state).join("strict-overlap-plan.json"),sha);
    hourly229_98994104_fifth::compare(&EPOCH229_98986209_FOURTH_CAUSAL_DISK,&EPOCH229_98994104_FIFTH_DISK,&plan)
}
pub(super) fn sixth229_strict(sha: &str) -> Result<Value> {
    let plan = Reference::new(Path::new(EPOCH229_98994104_SIXTH_DISK.state).join("strict-overlap-plan.json"),sha);
    hourly229_98994104_sixth::compare(&EPOCH229_98986209_FOURTH_CAUSAL_DISK,&EPOCH229_98994104_SIXTH_DISK,&plan)
}
pub(super) fn retained229_99001853_strict(sha: &str) -> Result<Value> {
    let plan = Reference::new(Path::new(EPOCH229_99001853_RETAINED_DISK.state).join("strict-overlap-plan.json"),sha);
    hourly229_99001853_retained::compare(&EPOCH229_98994104_SIXTH_DISK,&EPOCH229_99001853_RETAINED_DISK,&plan)
}
pub(super) fn retained229_99001853_v5_strict(sha: &str) -> Result<Value> {
    let plan = Reference::new(Path::new(EPOCH229_99001853_POSTINCIDENT_DISK.state).join("strict-overlap-plan.json"),sha);
    hourly229_99001853_retained_v5::compare(&EPOCH229_98994104_SIXTH_DISK,&EPOCH229_99001853_POSTINCIDENT_DISK,&plan)
}
