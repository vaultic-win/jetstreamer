//! Verify the exact private epoch 266 restart window after its producer exits.

use super::*;
pub(super) struct Window {
    pub(super) state: &'static str,
    pub(super) unit: &'static str,
    pub(super) node: &'static str,
    pub(super) profile_sha: &'static str,
    root: &'static str,
    pid1_exit: &'static str,
    terminal: &'static str,
    guard: &'static str,
    timer: &'static str,
    bootstrap: u64,
    last: u64,
    bootstrap_accounts: &'static str,
    terminal_accounts: &'static str,
    snapshot_sha: &'static str,
}

pub(super) const WINDOW: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114929698-114936474-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-114936474-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-node-10fe8f2f-v1/jetstreamer-node",
    profile_sha: "f7562054a31277bc38747652f9a79e6967b393d8713499e6998841390cb4c5d6",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114936474-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-terminal-collector-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-114936474-protective-v1.service",
    timer: "horizon-266-window-114936474-protective-v1.timer",
    bootstrap: 114_929_697,
    last: 114_936_474,
    bootstrap_accounts: "BevfHbX1MRE8ySXdbzp8WZB5i4W1spPhbsZ8UEUhU7di",
    terminal_accounts: "GqAWTNQiWMCFTZLC1N3SXe2NmykFDcMQdn4Saj4ALSCA",
    snapshot_sha: "6712b4359e3513c9fd76751e85e2fad23fb73bc55e034dec60bc77ade27c6d10",
};

pub(super) const SUCCESSOR: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114936475-114943135-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-114943135-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-node-cafc9416-v1/jetstreamer-node",
    profile_sha: "eacf3e685a72ad196734b20d7a8a00924176cb6e324aea6ce52f55a983e1fc30",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114943135-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-successor-window-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-successor-window-terminal-collector-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-114943135-protective-v1.service",
    timer: "horizon-266-window-114943135-protective-v1.timer",
    bootstrap: 114_936_474,
    last: 114_943_135,
    bootstrap_accounts: "GqAWTNQiWMCFTZLC1N3SXe2NmykFDcMQdn4Saj4ALSCA",
    terminal_accounts: "6yDbxQ1pi5QgyLa7byJ7SnRRbh3ekSHeYkSVUDCnbyDt",
    snapshot_sha: "95acb06384414d38adb6d576a4de1e4f5233a654521fc0f18b5c1a530af6d444",
};

pub(super) const FOLLOWING: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114943136-114949777-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-114949777-v1.service",
    node: "/var/lib/jetstreamer/horizon266-following-window-node-42f2a7c3-v1/jetstreamer-node",
    profile_sha: "4709cbc3baf7d27acc46e2ea6d2aec7a658bf4ecc23a70f0f571c27ba61068f6",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114949777-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-following-window-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-following-window-terminal-collector-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-114949777-protective-v1.service",
    timer: "horizon-266-window-114949777-protective-v1.timer",
    bootstrap: 114_943_135,
    last: 114_949_777,
    bootstrap_accounts: SUCCESSOR.terminal_accounts,
    terminal_accounts: "2P1wpm3BgAxTEZ13B5dFR6iWvqiN63LLNV6Yf61Qw9Zd",
    snapshot_sha: "7ea9fcd83d72dc205719ecc683c2394076746505795227bec1312216590d07c2",
};

pub(super) const FOLLOWING_RETRY: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114943136-114949777-runtime-v2",
    unit: "horizon-qualify-checkpoint-continuation-266-window-114949777-v2.service",
    profile_sha: "b930774d546a33409b81273b413a6833e2220eabc3e9eb8f1b5cfae1dec35cfa",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114949777-v2",
    pid1_exit: "/var/lib/jetstreamer/horizon266-following-window-pid1-exit-v2/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-following-window-terminal-collector-v2/evidence/terminal-evidence.json",
    guard: "horizon-266-window-114949777-protective-v2.service",
    timer: "horizon-266-window-114949777-protective-v2.timer",
    ..FOLLOWING
};

pub(super) const NEXT_HOURLY: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114949778-114955253-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-114955253-v1.service",
    node: "/var/lib/jetstreamer/horizon266-next-hourly-node-2644152a-v1/jetstreamer-node",
    profile_sha: "111c4ced36618dd2258cc73fe4f863ca0f66732b65f1ea49d2b64de444bcdae6",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114955253-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-next-hourly-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-next-hourly-terminal-collector-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-114955253-protective-v1.service",
    timer: "horizon-266-window-114955253-protective-v1.timer",
    bootstrap: 114_949_777,
    last: 114_955_253,
    bootstrap_accounts: FOLLOWING_RETRY.terminal_accounts,
    terminal_accounts: "CbR9xSYoPYqfHU4C4MpbmxqkWUv8sSU9Dw1h12qGPhUa",
    snapshot_sha: "b55ba753ce5df507099fcb8c5871e198d6e6103e66c9b933b15aba27fbf78e8e",
};

pub(super) const WINDOW_114961313: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114955254-114961313-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-114961313-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-114961313-node-87bcef65-v1/jetstreamer-node",
    profile_sha: "ced17a9abe3dd5594fd1bdff0580e014440a161e68aa95e596eca79b2b06d0ff",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114961313-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-114961313-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-114961313-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-114961313-protective-v1.service",
    timer: "horizon-266-window-114961313-protective-v1.timer",
    bootstrap: 114_955_253,
    last: 114_961_313,
    bootstrap_accounts: NEXT_HOURLY.terminal_accounts,
    terminal_accounts: "DSH75T3DpX9nXbwYY78aZZ6kQAZfw7432Y4hCrGjtawB",
    snapshot_sha: "eb1d35f9c47154c0f5edfcf8639d17078b5dcd703c257226f623e42873547360",
};

pub(super) const WINDOW_114966869: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114961314-114966869-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-114966869-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-114966869-node-d6a49ca6-v1/jetstreamer-node",
    profile_sha: "a7a8a0a9d8670498853f1348541a22c94b110bf7342c21daba091a5e73bd0ed1",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114966869-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-114966869-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-114966869-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-114966869-protective-v1.service",
    timer: "horizon-266-window-114966869-protective-v1.timer",
    bootstrap: 114_961_313,
    last: 114_966_869,
    bootstrap_accounts: WINDOW_114961313.terminal_accounts,
    terminal_accounts: "HaypPSnY5mSwnVXTysfq3CGjHNdoX9ZFNS8eWn9gB91d",
    snapshot_sha: "9e871daa0dfe55aa6b0b74dbd8142cd71ac94d7244ac86d14c01caca9c8dd800",
};

pub(super) const WINDOW_114971743: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114966870-114971743-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-114971743-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-114971743-node-08cf1448-v1/jetstreamer-node",
    profile_sha: "afff850b3b63f75d50818fa1c322e4b2344a8009ea8596f6c051901ab9e9cf8e",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114971743-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-114971743-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-114971743-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-114971743-protective-v1.service",
    timer: "horizon-266-window-114971743-protective-v1.timer",
    bootstrap: 114_966_869,
    last: 114_971_743,
    bootstrap_accounts: WINDOW_114966869.terminal_accounts,
    terminal_accounts: "7GkhX111JribRLqYn7jxpGsdMJ9jQ39PAHq1G19LEtpU",
    snapshot_sha: "02ed73f3cd963a3b1e15fc2aa5df4427e63c03d10013512ce1ab543a21fb0299",
};

pub(super) const WINDOW_114977106: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114971744-114977106-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-114977106-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-114977106-node-10f5d423-v1/jetstreamer-node",
    profile_sha: "653f645f78d7c1e5eb62bf70f120e1fe3878847a59adb6245821506c4edaa266",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114977106-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-114977106-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-114977106-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-114977106-protective-v1.service",
    timer: "horizon-266-window-114977106-protective-v1.timer",
    bootstrap: 114_971_743,
    last: 114_977_106,
    bootstrap_accounts: WINDOW_114971743.terminal_accounts,
    terminal_accounts: "AorZZVBhV5QwCTCUPb9h2R12Y8eRT8XuQSKvJ1Mo7tcU",
    snapshot_sha: "ae83b82249930aed5c29e3d6af3b0094ba70d42987a13e567d86855859aa3803",
};

pub(super) const WINDOW_114982600: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114977107-114982600-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-114982600-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-114982600-node-6150b05e-v1/jetstreamer-node",
    profile_sha: "0e0b64f0a45a274363bda60759d57aefdc34c8976c29a644ac5da7a3e2d12c7b",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114982600-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-114982600-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-114982600-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-114982600-protective-v1.service",
    timer: "horizon-266-window-114982600-protective-v1.timer",
    bootstrap: 114_977_106,
    last: 114_982_600,
    bootstrap_accounts: WINDOW_114977106.terminal_accounts,
    terminal_accounts: "98SMhQ52XTxF65FZAwAoKUtxJ8jCo3ZoanQFzLguo36T",
    snapshot_sha: "205d4c9adebee255e2e82b67ca3e5ff5347c18c5896aa01e8c723769a599c988",
};

pub(super) const WINDOW_114988960: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114982601-114988960-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-114988960-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-114988960-node-cec6999f-v1/jetstreamer-node",
    profile_sha: "ba906ab47bc4599d1cc74898c8cafaa67fbe253140615c7b6165574b57d56606",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114988960-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-114988960-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-114988960-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-114988960-protective-v1.service",
    timer: "horizon-266-window-114988960-protective-v1.timer",
    bootstrap: 114_982_600,
    last: 114_988_960,
    bootstrap_accounts: WINDOW_114982600.terminal_accounts,
    terminal_accounts: "D8ceQyp4gagBVCsaBz4FhvKiKM5Wd8SppnpfDKp4jzUJ",
    snapshot_sha: "61a52a5ddf37c40aa826f0c2d32df9baf4d4d883be56bc94770188b99c114716",
};
pub(super) const WINDOW_114995346: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114988961-114995346-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-114995346-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-114995346-node-66b96f8e-v1/jetstreamer-node",
    profile_sha: "312d503a877e13f248f6cd6e9c731576de3be4f5b013120372080c96ea07a2d0",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-114995346-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-114995346-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-114995346-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-114995346-protective-v1.service",
    timer: "horizon-266-window-114995346-protective-v1.timer",
    bootstrap: 114_988_960,
    last: 114_995_346,
    bootstrap_accounts: WINDOW_114988960.terminal_accounts,
    terminal_accounts: "2MfRz5YBXrBQweAQxe6jRG3hxwdgiToAvTJCiMJ8ecYC",
    snapshot_sha: "f86d64d3ec95a25ae5b138c789eb54f85c46306abc78ac013c6edf30054bcd0e",
};

pub(super) const BRIDGE_115002263: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115002263-bridge-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115002263-bridge-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-115002263-bridge-node-b8e5aabc6-v1/jetstreamer-node",
    profile_sha: "c7d90301ffb78ba04960e2c80c794e247d33353578b6ccf88599aa6098bc6acd",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115002263-bridge-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115002263-bridge-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115002263-bridge-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115002263-bridge-protective-v1.service",
    timer: "horizon-266-window-115002263-bridge-protective-v1.timer",
    last: 115_002_263,
    terminal_accounts: "7kSP4Ua3n39nQpXxsgTUBtx8YeN2Reg1fvCdXp4ApWhv",
    ..WINDOW_114995346
};

pub(super) const EXTENSION_115008107: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115008107-extension-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115008107-extension-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-115008107-extension-node-2f1394d9e-v1/jetstreamer-node",
    profile_sha: "4a0ef720b3e98a2e1f6895ffae895c113cfd7fce8064cd78bd2dbd4e29ad7e84",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115008107-extension-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115008107-extension-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115008107-extension-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115008107-extension-protective-v1.service",
    timer: "horizon-266-window-115008107-extension-protective-v1.timer",
    last: 115_008_107,
    terminal_accounts: "82YD1gpGGGyRAjTnZSrjMjFDmqGEcXprd68MXQbiMPPF",
    ..BRIDGE_115002263
};
pub(super) const EXTENSION_115013869: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115013869-extension-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115013869-extension-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-115013869-extension-node-d3567fcff-v1/jetstreamer-node",
    profile_sha: "23f2c1a293ff456d630b19d3aa6d73120297d8163aa250d6fe4d548fdd367425",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115013869-extension-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115013869-extension-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115013869-extension-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115013869-extension-protective-v1.service",
    timer: "horizon-266-window-115013869-extension-protective-v1.timer",
    last: 115_013_869,
    terminal_accounts: "AkwU15QTVV3SPLkY4d2Vhv8TUo9JwVm5uWnAbqZxRq7N",
    ..BRIDGE_115002263
};
const EXTENSION_BLOCKHASH: &str = "DxEMDkNdKUcsw5TJrPyA7uy4NiHcheMvEb87iZvCXpkG";
pub(super) const EXTENSION_115021104: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115021104-extension-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115021104-extension-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-115021104-extension-node-e98996c44-v1/jetstreamer-node",
    profile_sha: "300d20ed00c6915c4a55cfdd2fea32d90b541102b41bc377078931fbdfcae974",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115021104-extension-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115021104-extension-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115021104-extension-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115021104-extension-protective-v1.service",
    timer: "horizon-266-window-115021104-extension-protective-v1.timer",
    last: 115_021_104,
    terminal_accounts: "7DLvNhGzDpx9Hn2pLCDoHrBVxKjcbcbofB8rGt8aD1cW",
    ..BRIDGE_115002263
};

pub(super) const EXTENSION_115028054: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115028054-extension-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115028054-extension-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-115028054-extension-node-2498b0b66-v1/jetstreamer-node",
    profile_sha: "23be8e3cbb01fabcc5864ddcbda9542359221452b024c3567c2dcf9fe337394b",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115028054-extension-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115028054-extension-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115028054-extension-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115028054-extension-protective-v1.service",
    timer: "horizon-266-window-115028054-extension-protective-v1.timer",
    last: 115_028_054,
    terminal_accounts: "2CN83zaBHyFn6NKwXovnvHJNstYg5hi1wFhWFf6C9ZJ3",
    ..EXTENSION_115021104
};

pub(super) const EXTENSION_115034707: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115034707-extension-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115034707-extension-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-115034707-extension-node-ea3a5b613-v1/jetstreamer-node",
    profile_sha: "93bac568cb180d85bb9240839951379cb3ce581bb8b0446ef4ae205093001558",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115034707-extension-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115034707-extension-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115034707-extension-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115034707-extension-protective-v1.service",
    timer: "horizon-266-window-115034707-extension-protective-v1.timer",
    last: 115_034_707,
    terminal_accounts: "BqzFyofZnK3d4qCC66QmyUMXK4M5pa4jdUGbKgB4bDa3",
    ..EXTENSION_115028054
};

pub(super) const EXTENSION_115040225: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115040225-extension-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115040225-extension-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-115040225-extension-node-4cdae1385-v1/jetstreamer-node",
    profile_sha: "d013d9ff0bbcc2e647c121279e876f271ec792ffc77813a54535b373f25b9a1a",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115040225-extension-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115040225-extension-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115040225-extension-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115040225-extension-protective-v1.service",
    timer: "horizon-266-window-115040225-extension-protective-v1.timer",
    last: 115_040_225,
    terminal_accounts: "4pPEm81HaDTPpFra9M2E5YSVFPth8jsQoDuJ7zYCrNU1",
    ..EXTENSION_115034707
};

pub(super) const EXTENSION_115046201: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115046201-extension-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115046201-extension-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-115046201-extension-node-76c2e7666-v1/jetstreamer-node",
    profile_sha: "886badfead44b70b57047278236f7b7a8bebe33607b9a67d27b2c1440624ed9a",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115046201-extension-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115046201-extension-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115046201-extension-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115046201-extension-protective-v1.service",
    timer: "horizon-266-window-115046201-extension-protective-v1.timer",
    last: 115_046_201,
    terminal_accounts: "4z9rJiohpdsxBn5YedwmuWu5kWrTcMjLD8EZo7fGCDxG",
    ..EXTENSION_115040225
};

pub(super) const EXTENSION_115052244: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115052244-extension-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115052244-extension-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-115052244-extension-node-04cccbb18-v1/jetstreamer-node",
    profile_sha: "275dd96094cbc320cefb0e9c40f569efede70ed6f5f916ed7547017eae1566a9",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115052244-extension-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115052244-extension-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115052244-extension-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115052244-extension-protective-v1.service",
    timer: "horizon-266-window-115052244-extension-protective-v1.timer",
    last: 115_052_244,
    terminal_accounts: "6vMEqAEPs5so4MwwToiRDmbYgBN7wDioU45FuebXt96L",
    ..EXTENSION_115046201
};

pub(super) const EXTENSION_115057217: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115057217-extension-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115057217-extension-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-115057217-extension-node-2d22176ff-v1/jetstreamer-node",
    profile_sha: "112dd91732cd6a85fe35a96e75646e794e519bd930e977da0a5f9abccfd6898b",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115057217-extension-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115057217-extension-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115057217-extension-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115057217-extension-protective-v1.service",
    timer: "horizon-266-window-115057217-extension-protective-v1.timer",
    last: 115_057_217,
    terminal_accounts: "AAsk2zpcxJvoXpFj1gZFZqYbAyEDKTBcZuZCqtwg2YyQ",
    ..EXTENSION_115052244
};

pub(super) const EXTENSION_115063169: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-114988961-115063169-extension-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115063169-extension-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-115063169-extension-node-a512f8235-v1/jetstreamer-node",
    profile_sha: "e9f52ebf9b07089da39a85d062b3445f2503adc5dbaf4edf98cf90ef748ca22a",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115063169-extension-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115063169-extension-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115063169-extension-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115063169-extension-protective-v1.service",
    timer: "horizon-266-window-115063169-extension-protective-v1.timer",
    last: 115_063_169,
    terminal_accounts: "6VJt67hSp1TgfuqSSHriXqsx484zVRW1gaEygACScBUP",
    ..EXTENSION_115057217
};

pub(super) const ADJACENT_115069270: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-115063170-115069270-adjacent-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115069270-adjacent-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-115069270-adjacent-node-v1/jetstreamer-node",
    profile_sha: "2563cf32e1dfe2f9aa2e1f4f592d1e2596034014193a1d46a9b0795118d6e5ce",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115069270-adjacent-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115069270-adjacent-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115069270-adjacent-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115069270-adjacent-protective-v1.service",
    timer: "horizon-266-window-115069270-adjacent-protective-v1.timer",
    bootstrap: 115_063_169,
    last: 115_069_270,
    bootstrap_accounts: EXTENSION_115063169.terminal_accounts,
    terminal_accounts: "9mTEB3aJ8iY92cyEHXHBBBza5dzRPAM2wz133aSZqA2L",
    snapshot_sha: "4d7aa42bc208c5668ccf36c90ce737a0065e6d966c16091548e056cd73566acd",
};

pub(super) const RETAINED_115075012: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-115063170-115075012-retained-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115075012-retained-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-115075012-retained-node-v1/jetstreamer-node",
    profile_sha: "823fb9e71f01f274611910d553f3d4cb9a8bd3610f8b1ca93f86ace4b2954c56",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115075012-retained-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115075012-retained-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115075012-retained-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115075012-retained-protective-v1.service",
    timer: "horizon-266-window-115075012-retained-protective-v1.timer",
    last: 115_075_012,
    terminal_accounts: "33HtF4Qcx1mXxxYHJAknoeCcZhnS4qVjLTcav7opedde",
    ..ADJACENT_115069270
};

pub(super) const RETAINED_115080914: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-115063170-115080914-retained-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115080914-retained-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-115080914-retained-node-v1/jetstreamer-node",
    profile_sha: "fa3742b944ab9ce15bcfbe32ba83787792d5dd53f5ce5e16239ccf7e1d07405f",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115080914-retained-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115080914-retained-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115080914-retained-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115080914-retained-protective-v1.service",
    timer: "horizon-266-window-115080914-retained-protective-v1.timer",
    last: 115_080_914,
    terminal_accounts: "DutJzuPYENNpPkk8eMXmhaniAq8pyTENs7X9d8cKDcLB",
    ..ADJACENT_115069270
};

pub(super) const RETAINED_115087500: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-115063170-115087500-retained-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115087500-retained-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-115087500-retained-node-v1/jetstreamer-node",
    profile_sha: "113767b4c94cea307b6e89110e33b36385b545cf0c5dd60c5e6665da0679ff4f",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115087500-retained-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115087500-retained-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115087500-retained-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115087500-retained-protective-v1.service",
    timer: "horizon-266-window-115087500-retained-protective-v1.timer",
    last: 115_087_500,
    terminal_accounts: "H9JrEP4Yj2ZJkFYax2NCyL5iDevku1kBhbpdCCiXuKEL",
    ..ADJACENT_115069270
};

pub(super) const RETAINED_115093827: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-115063170-115093827-retained-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115093827-retained-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-115063170-115093827-retained-runtime-v1/node-deployment/jetstreamer-node",
    profile_sha: "03b4a58d77624cbb734b476ba1e16b54f189af9e65b6cf402a05c15e93dc0f7b",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115093827-retained-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115093827-retained-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115093827-retained-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115093827-retained-protective-v1.service",
    timer: "horizon-266-window-115093827-retained-protective-v1.timer",
    last: 115_093_827,
    terminal_accounts: "CvhcXBJCoZLFrCQX4tCHNv9Lp1SdkvqrQH3hvediUJ1u",
    ..ADJACENT_115069270
};

pub(super) const RETAINED_115100605: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-115063170-115100605-retained-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115100605-retained-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-115063170-115100605-retained-runtime-v1/node-deployment/jetstreamer-node",
    profile_sha: match option_env!("JETSTREAMER_EPOCH266_115100605_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115100605-retained-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115100605-retained-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115100605-retained-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115100605-retained-protective-v1.service",
    timer: "horizon-266-window-115100605-retained-protective-v1.timer",
    last: 115_100_605,
    terminal_accounts: "9WWMXJLpgsQDFGjze976udJC9P87FAT2YBTfHNRFhBW9",
    ..ADJACENT_115069270
};

pub(super) const RETAINED_115107409: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-115063170-115107409-retained-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115107409-retained-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-115063170-115107409-retained-runtime-v1/node-deployment/jetstreamer-node",
    profile_sha: match option_env!("JETSTREAMER_EPOCH266_115107409_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115107409-retained-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115107409-retained-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115107409-retained-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115107409-retained-protective-v1.service",
    timer: "horizon-266-window-115107409-retained-protective-v1.timer",
    last: 115_107_409,
    terminal_accounts: "E4Pf9jT1ZA4tdMd4V44MmNQim9PDpM1gyFDYg7tnnout",
    ..ADJACENT_115069270
};


pub(super) const RETRY_RETAINED_115107409: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-115063170-115107409-retained-runtime-v2",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115107409-retained-v2.service",
    profile_sha: match option_env!("JETSTREAMER_EPOCH266_115107409_RETRY_PROFILE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115107409-retained-v2",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115107409-retained-pid1-exit-v2/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115107409-retained-terminal-v2/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115107409-retained-protective-v2.service",
    timer: "horizon-266-window-115107409-retained-protective-v2.timer",
    ..RETAINED_115107409
};

pub(super) const RETAINED_115114663: Window = Window {
    state: "/var/lib/jetstreamer/horizon266-window-115063170-115114663-retained-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115114663-retained-v1.service",
    node: "/var/lib/jetstreamer/horizon266-window-115063170-115114663-retained-runtime-v1/node-deployment/jetstreamer-node",
    profile_sha: match option_env!("JETSTREAMER_EPOCH266_115114663_PROFILE_SHA256") { Some(sha) => sha, None => "" },
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115114663-retained-v1",
    pid1_exit: "/var/lib/jetstreamer/horizon266-window-115114663-retained-pid1-exit-v1/evidence/pid1-exit.json",
    terminal: "/var/lib/jetstreamer/horizon266-window-115114663-retained-terminal-v1/evidence/terminal-evidence.json",
    guard: "horizon-266-window-115114663-retained-protective-v1.service",
    timer: "horizon-266-window-115114663-retained-protective-v1.timer",
    last: 115_114_663,
    terminal_accounts: "FMwq43eoQ74Ypx6fnMvjiR5cafxeiQWU2pzZgtEsNMPd",
    ..RETAINED_115107409
};

#[test]
fn retained_115114663_requires_seven_checkpoints_and_its_finalized_blockhash() {
    let scope = &RETAINED_115114663;
    let mut checkpoints = RETAINED_115107409.intermediate_checkpoints().to_vec();
    checkpoints.push(&RETAINED_115107409);
    let mut result = json!({
        "verified_intermediate_accounts_checkpoints": checkpoints.iter().map(|checkpoint|
            json!({"slot": checkpoint.last, "accounts_hash": checkpoint.terminal_accounts})
        ).collect::<Vec<_>>(),
        "verified_finalized_terminal_blockhash": "7Wdon3qSjz7Ln6WHTY6s1hpLYqShdAGeYtiHoTMrhTkm",
    });
    assert_eq!(scope.last - scope.bootstrap, 51_494);
    assert!(scope.checkpoints_match_result(&result));
    result["verified_intermediate_accounts_checkpoints"].as_array_mut().unwrap().pop();
    assert!(!scope.checkpoints_match_result(&result));
}

#[test]
fn retained_115107409_retry_preserves_lineage_with_a_distinct_nine_hour_scope() {
    let original = &RETAINED_115107409;
    let retry = &RETRY_RETAINED_115107409;
    assert_eq!((retry.bootstrap, retry.last), (original.bootstrap, original.last));
    assert_eq!(retry.terminal_accounts, original.terminal_accounts);
    assert_eq!(retry.finalized_blockhash(), original.finalized_blockhash());
    assert_eq!(
        retry.intermediate_checkpoints().iter().map(|scope| scope.last).collect::<Vec<_>>(),
        original.intermediate_checkpoints().iter().map(|scope| scope.last).collect::<Vec<_>>()
    );
    assert_eq!(retry.intermediate_checkpoints().len(), 6);
    assert_ne!(retry.root, original.root);
    assert_ne!(retry.state, original.state);
    assert_ne!(retry.unit, original.unit);
    assert_ne!(retry.pid1_exit, original.pid1_exit);
    assert_ne!(retry.terminal, original.terminal);
    assert_ne!(retry.timer, original.timer);
    assert_ne!(retry.guard, original.guard);
    assert_eq!(retry.exit_capture_timeout_ms(), 32_500_000);
    assert_eq!(original.exit_capture_timeout_ms(), 21_700_000);
}

#[test]
fn retained_115075012_requires_the_intermediate_checkpoint_and_finalized_blockhash() {
    let scope = &RETAINED_115075012;
    let checkpoint = json!({"slot": ADJACENT_115069270.last,
        "accounts_hash": ADJACENT_115069270.terminal_accounts});
    let blockhash = "8cQpPxyJty6Xtz9Wmf7r7vXW7uwWKXGGSyT33GkKhyGW";
    assert!(!scope.checkpoints_match_result(&json!({
        "verified_intermediate_accounts_checkpoint": checkpoint
    })));
    assert!(!scope.checkpoints_match_result(&json!({
        "verified_finalized_terminal_blockhash": blockhash
    })));
    assert!(scope.checkpoints_match_result(&json!({
        "verified_intermediate_accounts_checkpoint": checkpoint,
        "verified_finalized_terminal_blockhash": blockhash
    })));
}

#[test]
fn retained_115080914_requires_both_intermediate_checkpoints_and_finalized_blockhash() {
    let scope = &RETAINED_115080914;
    let first = json!({"slot": ADJACENT_115069270.last, "accounts_hash": ADJACENT_115069270.terminal_accounts});
    let second = json!({"slot": RETAINED_115075012.last, "accounts_hash": RETAINED_115075012.terminal_accounts});
    let blockhash = "76BMLSjfDTKrMEy4TYDLLMtfnGNjfxjoUv1p16vGHWKR";
    assert!(!scope.checkpoints_match_result(&json!({
        "verified_intermediate_accounts_checkpoints": [second],
        "verified_finalized_terminal_blockhash": blockhash
    })));
    assert!(!scope.checkpoints_match_result(&json!({
        "verified_intermediate_accounts_checkpoints": [first, second],
        "verified_finalized_terminal_blockhash": "8cQpPxyJty6Xtz9Wmf7r7vXW7uwWKXGGSyT33GkKhyGW"
    })));
    assert!(scope.checkpoints_match_result(&json!({
        "verified_intermediate_accounts_checkpoints": [first, second],
        "verified_finalized_terminal_blockhash": blockhash
    })));
}

#[test]
fn retained_115087500_requires_all_three_intermediate_checkpoints() {
    let scope = &RETAINED_115087500;
    let checkpoints = [&ADJACENT_115069270, &RETAINED_115075012, &RETAINED_115080914]
        .map(|window| json!({"slot": window.last, "accounts_hash": window.terminal_accounts}));
    let result = |intermediates: &[Value], blockhash: &str| json!({
        "verified_intermediate_accounts_checkpoints": intermediates,
        "verified_finalized_terminal_blockhash": blockhash,
    });
    assert!(!scope.checkpoints_match_result(&result(&checkpoints[..2], "2L27MZ48DCt6P4W61WC7cGhWNLeNV19t8h66VjXUJKW6")));
    assert!(!scope.checkpoints_match_result(&result(&checkpoints, "76BMLSjfDTKrMEy4TYDLLMtfnGNjfxjoUv1p16vGHWKR")));
    assert!(scope.checkpoints_match_result(&result(&checkpoints, "2L27MZ48DCt6P4W61WC7cGhWNLeNV19t8h66VjXUJKW6")));
}

#[test]
fn retained_115093827_requires_all_four_intermediate_checkpoints() {
    let scope = &RETAINED_115093827;
    let checkpoints = [&ADJACENT_115069270, &RETAINED_115075012, &RETAINED_115080914, &RETAINED_115087500]
        .map(|window| json!({"slot": window.last, "accounts_hash": window.terminal_accounts}));
    let result = |intermediates: &[Value], blockhash: &str| json!({
        "verified_intermediate_accounts_checkpoints": intermediates,
        "verified_finalized_terminal_blockhash": blockhash,
    });
    assert!(!scope.checkpoints_match_result(&result(&checkpoints[..3], "3o1nrL11aX77tGafVefEFdpRyp2ip7RaySsmcVM98MJz")));
    assert!(!scope.checkpoints_match_result(&result(&checkpoints, "76BMLSjfDTKrMEy4TYDLLMtfnGNjfxjoUv1p16vGHWKR")));
    assert!(scope.checkpoints_match_result(&result(&checkpoints, "3o1nrL11aX77tGafVefEFdpRyp2ip7RaySsmcVM98MJz")));
}

#[test]
fn retained_115100605_requires_all_five_intermediate_checkpoints() {
    let scope = &RETAINED_115100605;
    let checkpoints = [&ADJACENT_115069270, &RETAINED_115075012, &RETAINED_115080914, &RETAINED_115087500, &RETAINED_115093827]
        .map(|window| json!({"slot": window.last, "accounts_hash": window.terminal_accounts}));
    let result = |intermediates: &[Value], blockhash: &str| json!({
        "verified_intermediate_accounts_checkpoints": intermediates,
        "verified_finalized_terminal_blockhash": blockhash,
    });
    assert!(!scope.checkpoints_match_result(&result(&checkpoints[..4], "14EDVz8W5joz3SMe1o5ewVaS96oyuS8X2YS2rmCtoBVd")));
    assert!(!scope.checkpoints_match_result(&result(&checkpoints, "76BMLSjfDTKrMEy4TYDLLMtfnGNjfxjoUv1p16vGHWKR")));
    assert!(scope.checkpoints_match_result(&result(&checkpoints, "14EDVz8W5joz3SMe1o5ewVaS96oyuS8X2YS2rmCtoBVd")));
}

#[test]
fn retained_115107409_requires_all_six_intermediate_checkpoints() {
    let scope = &RETAINED_115107409;
    let checkpoints = [&ADJACENT_115069270, &RETAINED_115075012, &RETAINED_115080914, &RETAINED_115087500, &RETAINED_115093827, &RETAINED_115100605]
        .map(|window| json!({"slot": window.last, "accounts_hash": window.terminal_accounts}));
    let result = |intermediates: &[Value], blockhash: &str| json!({
        "verified_intermediate_accounts_checkpoints": intermediates,
        "verified_finalized_terminal_blockhash": blockhash,
    });
    assert!(!scope.checkpoints_match_result(&result(&checkpoints[..5], "5WkDNSC6fveh5BTfoB4RQb6savEffJQ4pabBeweg2UHv")));
    assert!(!scope.checkpoints_match_result(&result(&checkpoints, "76BMLSjfDTKrMEy4TYDLLMtfnGNjfxjoUv1p16vGHWKR")));
    assert!(scope.checkpoints_match_result(&result(&checkpoints, "5WkDNSC6fveh5BTfoB4RQb6savEffJQ4pabBeweg2UHv")));
}

#[test]
fn adjacent_115069270_requires_its_finalized_blockhash_without_intermediate_checkpoints() {
    let scope = &ADJACENT_115069270;
    assert_eq!(scope.bootstrap, EXTENSION_115063169.last);
    assert!(scope.intermediate_checkpoints().is_empty());
    assert!(!scope.checkpoints_match_result(&json!({})));
    assert!(!scope.checkpoints_match_result(&json!({
        "verified_finalized_terminal_blockhash": EXTENSION_115063169.finalized_blockhash()
    })));
    assert!(scope.checkpoints_match_result(&json!({
        "verified_finalized_terminal_blockhash": "GtrfqDK6S37KTu9kPeRt3eqbnVgXSC4w1a57LFGFVCuM"
    })));
}

#[test]
fn extension_115057217_requires_the_last_verified_checkpoint() {
    let scope = &EXTENSION_115057217;
    let checkpoints = scope.intermediate_checkpoints();
    assert_eq!(checkpoints.len(), 10);
    assert_eq!(checkpoints.last().unwrap().last, 115_052_244);
    let verified: Vec<_> = checkpoints
        .iter()
        .map(|checkpoint| json!({"slot": checkpoint.last, "accounts_hash": checkpoint.terminal_accounts}))
        .collect();
    let mut result = json!({
        "verified_intermediate_accounts_checkpoints": verified,
        "verified_finalized_terminal_blockhash": "5gXCnKR5XZg8UFTgxjLibeff43TQE95EyfATCGDGh1rH",
    });
    assert!(scope.checkpoints_match_result(&result));
    result["verified_finalized_terminal_blockhash"] = json!(EXTENSION_115052244.finalized_blockhash());
    assert!(!scope.checkpoints_match_result(&result));
    result["verified_finalized_terminal_blockhash"] = json!(scope.finalized_blockhash());
    result["verified_intermediate_accounts_checkpoints"].as_array_mut().unwrap().pop();
    assert!(!scope.checkpoints_match_result(&result));
}

#[test]
fn extension_115063169_requires_the_last_verified_checkpoint() {
    let scope = &EXTENSION_115063169;
    let checkpoints = scope.intermediate_checkpoints();
    assert_eq!(checkpoints.len(), 11);
    assert_eq!(checkpoints.last().unwrap().last, 115_057_217);
    let verified: Vec<_> = checkpoints
        .iter()
        .map(|checkpoint| json!({"slot": checkpoint.last, "accounts_hash": checkpoint.terminal_accounts}))
        .collect();
    let mut result = json!({
        "verified_intermediate_accounts_checkpoints": verified,
        "verified_finalized_terminal_blockhash": "7i9mkA1yZ4HgjUW3u6N146R1idp7pEztNkicJsoFPHQ8",
    });
    assert!(scope.checkpoints_match_result(&result));
    result["verified_finalized_terminal_blockhash"] = json!(EXTENSION_115057217.finalized_blockhash());
    assert!(!scope.checkpoints_match_result(&result));
    result["verified_finalized_terminal_blockhash"] = json!(scope.finalized_blockhash());
    result["verified_intermediate_accounts_checkpoints"].as_array_mut().unwrap().pop();
    assert!(!scope.checkpoints_match_result(&result));
}

#[test]
fn retained_bootstrap_extension_requires_both_verified_intermediate_accounts_hashes() {
    let mut result = json!({
        "verified_intermediate_accounts_checkpoints": [
            {"slot": 114_995_346, "accounts_hash": WINDOW_114995346.terminal_accounts},
            {"slot": 115_002_263, "accounts_hash": BRIDGE_115002263.terminal_accounts},
        ],
        "verified_finalized_terminal_blockhash": EXTENSION_BLOCKHASH,
    });
    assert!(EXTENSION_115008107.checkpoints_match_result(&result));
    result["verified_finalized_terminal_blockhash"] = json!("unexpected");
    assert!(!EXTENSION_115008107.checkpoints_match_result(&result));
    result["verified_finalized_terminal_blockhash"] = json!(EXTENSION_BLOCKHASH);
    result["verified_intermediate_accounts_checkpoints"]
        .as_array_mut()
        .unwrap()
        .pop();
    assert!(!EXTENSION_115008107.checkpoints_match_result(&result));
}

#[test]
fn successor_requires_four_intermediate_checkpoints_and_its_finalized_blockhash() {
    let mut result = json!({
        "verified_intermediate_accounts_checkpoints": [
            {"slot": 114_995_346, "accounts_hash": WINDOW_114995346.terminal_accounts},
            {"slot": 115_002_263, "accounts_hash": BRIDGE_115002263.terminal_accounts},
            {"slot": 115_008_107, "accounts_hash": EXTENSION_115008107.terminal_accounts},
            {"slot": 115_013_869, "accounts_hash": EXTENSION_115013869.terminal_accounts},
        ],
        "verified_finalized_terminal_blockhash": EXTENSION_115021104.finalized_blockhash(),
    });
    assert!(EXTENSION_115021104.checkpoints_match_result(&result));
    result["verified_finalized_terminal_blockhash"] = json!(EXTENSION_115013869.finalized_blockhash());
    assert!(!EXTENSION_115021104.checkpoints_match_result(&result));
    result["verified_finalized_terminal_blockhash"] = json!(EXTENSION_115021104.finalized_blockhash());
    result["verified_intermediate_accounts_checkpoints"]
        .as_array_mut()
        .unwrap()
        .pop();
    assert!(!EXTENSION_115021104.checkpoints_match_result(&result));
}

#[test]
fn next_successor_requires_the_previous_terminal_as_a_fifth_checkpoint() {
    let mut checkpoints = EXTENSION_115021104.intermediate_checkpoints().iter()
        .map(|scope| json!({"slot": scope.last, "accounts_hash": scope.terminal_accounts}))
        .collect::<Vec<_>>();
    let result = json!({
        "verified_intermediate_accounts_checkpoints": &checkpoints,
        "verified_finalized_terminal_blockhash": EXTENSION_115028054.finalized_blockhash(),
    });
    assert!(!EXTENSION_115028054.checkpoints_match_result(&result));
    checkpoints.push(json!({"slot":115_021_104,"accounts_hash":EXTENSION_115021104.terminal_accounts}));
    let mut result = result;
    result["verified_intermediate_accounts_checkpoints"] = json!(checkpoints);
    assert!(EXTENSION_115028054.checkpoints_match_result(&result));
    result["verified_finalized_terminal_blockhash"] = json!(EXTENSION_115021104.finalized_blockhash());
    assert!(!EXTENSION_115028054.checkpoints_match_result(&result));
}

#[test]
fn extension_115046201_requires_the_full_eight_checkpoint_chain() {
    let mut checkpoints = EXTENSION_115040225.intermediate_checkpoints().to_vec();
    checkpoints.push(&EXTENSION_115040225);
    let mut result = json!({
        "verified_intermediate_accounts_checkpoints": checkpoints.iter().map(|scope|
            json!({"slot": scope.last, "accounts_hash": scope.terminal_accounts})
        ).collect::<Vec<_>>(),
        "verified_finalized_terminal_blockhash": EXTENSION_115046201.finalized_blockhash(),
    });
    assert!(EXTENSION_115046201.checkpoints_match_result(&result));
    let checkpoints = result["verified_intermediate_accounts_checkpoints"].as_array_mut().unwrap();
    assert_eq!(checkpoints.remove(5)["slot"], 115_028_054);
    assert!(!EXTENSION_115046201.checkpoints_match_result(&result));
}

impl Window {
    fn intermediate_checkpoints(&self) -> &'static [&'static Window] {
        match self.unit {
            unit if unit == BRIDGE_115002263.unit => &[&WINDOW_114995346],
            unit if unit == EXTENSION_115008107.unit => &[&WINDOW_114995346, &BRIDGE_115002263],
            unit if unit == EXTENSION_115013869.unit =>
                &[&WINDOW_114995346, &BRIDGE_115002263, &EXTENSION_115008107],
            unit if unit == EXTENSION_115021104.unit =>
                &[&WINDOW_114995346, &BRIDGE_115002263, &EXTENSION_115008107, &EXTENSION_115013869],
            unit if unit == EXTENSION_115028054.unit => &[
                &WINDOW_114995346, &BRIDGE_115002263, &EXTENSION_115008107,
                &EXTENSION_115013869, &EXTENSION_115021104,
            ],
            unit if unit == EXTENSION_115034707.unit => &[
                &WINDOW_114995346, &BRIDGE_115002263, &EXTENSION_115008107,
                &EXTENSION_115013869, &EXTENSION_115021104, &EXTENSION_115028054,
            ],
            unit if unit == EXTENSION_115040225.unit => &[
                &WINDOW_114995346, &BRIDGE_115002263, &EXTENSION_115008107,
                &EXTENSION_115013869, &EXTENSION_115021104, &EXTENSION_115028054,
                &EXTENSION_115034707,
            ],
            unit if unit == EXTENSION_115046201.unit => &[
                &WINDOW_114995346, &BRIDGE_115002263, &EXTENSION_115008107,
                &EXTENSION_115013869, &EXTENSION_115021104, &EXTENSION_115028054,
                &EXTENSION_115034707, &EXTENSION_115040225,
            ],
            unit if unit == EXTENSION_115052244.unit => &[
                &WINDOW_114995346, &BRIDGE_115002263, &EXTENSION_115008107,
                &EXTENSION_115013869, &EXTENSION_115021104, &EXTENSION_115028054,
                &EXTENSION_115034707, &EXTENSION_115040225,
                &EXTENSION_115046201,
            ],
            unit if unit == EXTENSION_115057217.unit => &[
                &WINDOW_114995346, &BRIDGE_115002263, &EXTENSION_115008107,
                &EXTENSION_115013869, &EXTENSION_115021104, &EXTENSION_115028054,
                &EXTENSION_115034707, &EXTENSION_115040225,
                &EXTENSION_115046201, &EXTENSION_115052244,
            ],
            unit if unit == EXTENSION_115063169.unit => &[
                &WINDOW_114995346, &BRIDGE_115002263, &EXTENSION_115008107,
                &EXTENSION_115013869, &EXTENSION_115021104, &EXTENSION_115028054,
                &EXTENSION_115034707, &EXTENSION_115040225,
                &EXTENSION_115046201, &EXTENSION_115052244, &EXTENSION_115057217,
            ],
            unit if unit == RETAINED_115075012.unit => &[&ADJACENT_115069270],
            unit if unit == RETAINED_115080914.unit => &[&ADJACENT_115069270, &RETAINED_115075012],
            unit if unit == RETAINED_115087500.unit => &[&ADJACENT_115069270, &RETAINED_115075012, &RETAINED_115080914],
            unit if unit == RETAINED_115093827.unit => &[&ADJACENT_115069270, &RETAINED_115075012, &RETAINED_115080914, &RETAINED_115087500],
            unit if unit == RETAINED_115100605.unit => &[&ADJACENT_115069270, &RETAINED_115075012, &RETAINED_115080914, &RETAINED_115087500, &RETAINED_115093827],
            unit if [RETAINED_115107409.unit, RETRY_RETAINED_115107409.unit].contains(&unit) => &[&ADJACENT_115069270, &RETAINED_115075012, &RETAINED_115080914, &RETAINED_115087500, &RETAINED_115093827, &RETAINED_115100605],
            unit if unit == RETAINED_115114663.unit => &[
                &ADJACENT_115069270, &RETAINED_115075012, &RETAINED_115080914,
                &RETAINED_115087500, &RETAINED_115093827, &RETAINED_115100605,
                &RETAINED_115107409,
            ],
            _ => &[],
        }
    }

    pub(super) fn uses_retained_bootstrap(&self) -> bool {
        !self.intermediate_checkpoints().is_empty()
    }

    pub(super) fn exit_capture_timeout_ms(&self) -> i32 {
        if [RETRY_RETAINED_115107409.unit, RETAINED_115114663.unit].contains(&self.unit) {
            32_500_000
        } else if [RETAINED_115075012.unit, RETAINED_115080914.unit, RETAINED_115087500.unit, RETAINED_115093827.unit, RETAINED_115100605.unit, RETAINED_115107409.unit].contains(&self.unit) {
            21_700_000
        } else if self.unit == ADJACENT_115069270.unit {
            14_500_000
        } else if self.unit == EXTENSION_115063169.unit {
            57_700_000
        } else if [EXTENSION_115052244.unit, EXTENSION_115057217.unit].contains(&self.unit) {
            50_500_000
        } else if self.unit == EXTENSION_115046201.unit {
            43_300_000
        } else if self.unit == EXTENSION_115040225.unit {
            39_700_000
        } else if self.unit == EXTENSION_115034707.unit {
            36_100_000
        } else if self.unit == EXTENSION_115028054.unit {
            28_900_000
        } else if self.unit == EXTENSION_115021104.unit {
            25_300_000
        } else if self.unit == EXTENSION_115013869.unit {
            18_100_000
        } else if self.uses_retained_bootstrap() {
            14_500_000
        } else {
            7_300_000
        }
    }

    fn finalized_blockhash(&self) -> Option<&'static str> {
        match self.unit {
            unit if unit == EXTENSION_115008107.unit => Some(EXTENSION_BLOCKHASH),
            unit if unit == EXTENSION_115013869.unit =>
                Some("7SN26rrs9vCKeZZjtmBvuxG4GzTREz4aXFpkrA1bQhPF"),
            unit if unit == EXTENSION_115021104.unit =>
                Some("9s7QCuWefayTZw6SPLt6qKsGmN3iLEHTeeMWV9wqBKuY"),
            unit if unit == EXTENSION_115028054.unit =>
                Some("CFzohmTnBMzvLnE4A39ELaW9LoHia3GCVHt4uJRAZiop"),
            unit if unit == EXTENSION_115034707.unit =>
                Some("CMuXMxiLpwyopf2eMcsHDD4rgj4BpGcGwB1sJfsqCmZy"),
            unit if unit == EXTENSION_115040225.unit =>
                Some("CwZaGAQrvfAZUq5NP9PvaLDDxcX1VqvZW2Tz9WNgsfHz"),
            unit if unit == EXTENSION_115046201.unit =>
                Some("G6gANYCNbyjJALjQT8x2NqDhYcAghvECATZwwS66GULw"),
            unit if unit == EXTENSION_115052244.unit =>
                Some("ETXoDW3q2GwH9JYijaFzC3kwy13GDnmjjZegTFt2bHuA"),
            unit if unit == EXTENSION_115057217.unit =>
                Some("5gXCnKR5XZg8UFTgxjLibeff43TQE95EyfATCGDGh1rH"),
            unit if unit == EXTENSION_115063169.unit =>
                Some("7i9mkA1yZ4HgjUW3u6N146R1idp7pEztNkicJsoFPHQ8"),
            unit if unit == ADJACENT_115069270.unit =>
                Some("GtrfqDK6S37KTu9kPeRt3eqbnVgXSC4w1a57LFGFVCuM"),
            unit if unit == RETAINED_115075012.unit =>
                Some("8cQpPxyJty6Xtz9Wmf7r7vXW7uwWKXGGSyT33GkKhyGW"),
            unit if unit == RETAINED_115080914.unit =>
                Some("76BMLSjfDTKrMEy4TYDLLMtfnGNjfxjoUv1p16vGHWKR"),
            unit if unit == RETAINED_115087500.unit =>
                Some("2L27MZ48DCt6P4W61WC7cGhWNLeNV19t8h66VjXUJKW6"),
            unit if unit == RETAINED_115093827.unit =>
                Some("3o1nrL11aX77tGafVefEFdpRyp2ip7RaySsmcVM98MJz"),
            unit if unit == RETAINED_115100605.unit =>
                Some("14EDVz8W5joz3SMe1o5ewVaS96oyuS8X2YS2rmCtoBVd"),
            unit if [RETAINED_115107409.unit, RETRY_RETAINED_115107409.unit].contains(&unit) =>
                Some("5WkDNSC6fveh5BTfoB4RQb6savEffJQ4pabBeweg2UHv"),
            unit if unit == RETAINED_115114663.unit =>
                Some("7Wdon3qSjz7Ln6WHTY6s1hpLYqShdAGeYtiHoTMrhTkm"),
            _ => None,
        }
    }

    fn checkpoints_match_result(&self, result: &Value) -> bool {
        let checkpoint = |scope: &Window| {
            json!({"slot":scope.last, "accounts_hash":scope.terminal_accounts})
        };
        match self.intermediate_checkpoints() {
            [] => self.finalized_blockhash().is_none_or(|hash|
                result["verified_finalized_terminal_blockhash"] == hash),
            [one] => result["verified_intermediate_accounts_checkpoint"] == checkpoint(one)
                && (self.unit != RETAINED_115075012.unit
                    || self.finalized_blockhash().is_some_and(|hash|
                        result["verified_finalized_terminal_blockhash"] == hash)),
            checkpoints => {
                result["verified_intermediate_accounts_checkpoints"]
                    == json!(checkpoints.iter().map(|scope| checkpoint(scope)).collect::<Vec<_>>())
                    && self.finalized_blockhash().is_some_and(|hash|
                        result["verified_finalized_terminal_blockhash"] == hash)
            }
        }
    }

    fn archive(&self) -> PathBuf {
        Path::new(self.root).join(format!(
            "output/epoch-266-slots-{}-{}.jet",
            self.bootstrap + 1,
            self.last,
        ))
    }
}

const WORKER_SHA: &str = "763f1aff1f752f0d9886f0f2324a73c9c66a154269d28931575744316bb2f220";

fn check_manifest(scope: &Window, manifest: &HistoricalSegmentManifest) -> Result<()> {
    ensure!(
        manifest.epoch == EPOCH
            && manifest.output_slot_start == (scope.bootstrap + 1)
            && manifest.output_slot_count == scope.last - scope.bootstrap
            && manifest.bootstrap.slot == scope.bootstrap
            && manifest.bootstrap.accounts_hash == scope.bootstrap_accounts
            && manifest.bootstrap.slot_complete
            && manifest.terminal.slot == scope.last
            && manifest.terminal.accounts_hash == scope.terminal_accounts
            && scope.finalized_blockhash().is_none_or(|hash| manifest.terminal.last_blockhash == hash)
            && manifest.terminal.slot_complete
            && manifest.runtime.runtime_profile == "solana-v1.8.11"
            && manifest.runtime.runtime_revision == "423a4d65461e36fefb371a2f164c20c4e7ed5afa"
            && sha256_hex_string(&manifest.worker_executable_sha256) == WORKER_SHA
            && manifest
                .bootstrap_archive_sha256
                .as_ref()
                .map(sha256_hex_string)
                .as_deref()
                == Some(scope.snapshot_sha),
        "foreign epoch 266 archive, worker, snapshot, or accounts checkpoint"
    );
    Ok(())
}

fn events(scope: &Window, invocation: &str) -> Result<Vec<Value>> {
    let (unit, bootstrap, last) = (scope.unit, scope.bootstrap, scope.last);
    let intermediate = scope.intermediate_checkpoints();
    let patterns = intermediate.iter()
        .map(|item| format!("|verified legacy accounts hash at slot {}$", item.last))
        .collect::<String>();
    journal_rows(&[
        &format!("--lines={}", 5 + intermediate.len()),
        "--output-fields=MESSAGE,_SYSTEMD_INVOCATION_ID,_SYSTEMD_UNIT,_SYSTEMD_CGROUP,_PID,_UID,_EXE,_BOOT_ID",
        &format!(
            "--grep=verified epoch 266 native restart at slot {bootstrap} before replay entries|historical checkpoint slot={last} |snapshot verification complete|published verified historical segment evidence {patterns}"
        ),
        &format!("_SYSTEMD_UNIT={unit}"),
        &format!("_SYSTEMD_INVOCATION_ID={invocation}"),
    ])
}

fn check_events(
    scope: &Window,
    rows: &[Value],
    captured: &UnitState,
    manifest: &HistoricalSegmentManifest,
    manifest_path: &Path,
    invocation: &str,
    pid: u32,
    boot: &str,
) -> Result<()> {
    let (unit, bootstrap) = (scope.unit, scope.bootstrap);
    let mut expected = vec![format!("verified epoch 266 native restart at slot {bootstrap} before replay entries")];
    expected.extend(scope.intermediate_checkpoints().iter()
        .map(|item| format!("verified legacy accounts hash at slot {}", item.last)));
    expected.extend([
        checkpoint_message(&manifest.terminal),
        "snapshot verification complete".to_owned(),
        format!(
            "published verified historical segment evidence {}",
            manifest_path.display()
        ),
    ]);
    ensure!(
        rows.len() == expected.len(),
        "epoch 266 verification markers are incomplete or repeated"
    );
    let mut previous = state_timestamp(captured, "ExecMainStartTimestampMonotonic")?;
    let end = state_timestamp(captured, "ExecMainExitTimestampMonotonic")?;
    let group = format!("/system.slice/{unit}");
    let pid = pid.to_string();
    for (row, message) in rows.iter().zip(expected) {
        let stamp = timestamp(row)?;
        let (_, body) = string(row, "MESSAGE")?
            .split_once("] ")
            .context("missing native log prefix")?;
        ensure!(
            row["_SYSTEMD_UNIT"] == unit
                && row["_SYSTEMD_INVOCATION_ID"] == invocation
                && row["_SYSTEMD_CGROUP"] == group
                && row["_PID"] == pid
                && row["_UID"] == "1000"
                && row["_BOOT_ID"] == boot
                && row["_EXE"] == scope.node
                && previous < stamp
                && stamp < end
                && body == message,
            "foreign, out-of-order, or mismatching epoch 266 native marker: {message}"
        );
        previous = stamp;
    }
    Ok(())
}

pub(super) fn collect(scope: &Window, launch_sha: &str, exit_sha: &str, destination: &Path) -> Result<Value> {
    require_root()?;
    let unit = scope.unit;
    let parent = destination_parent(destination)?;
    let (launch_ref, launch, pid) = exit::window266_launch(scope, launch_sha)?;
    let invocation = string(&launch, "invocation_id")?;
    ensure!(
        launch["run_root"] == scope.root,
        "foreign epoch 266 output root"
    );
    let group = format!("/system.slice/{unit}");
    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?
        .trim()
        .replace('-', "");
    ensure!(hex(&boot, 32), "invalid running boot ID");
    let exit_ref = Reference::new(scope.pid1_exit, exit_sha);
    let captured = exit::read_window266(scope, &exit_ref, &launch_ref, invocation, pid, &boot)?;
    let state = unit_state(unit)?;
    let finished = clean_exit(
        &state,
        Some(&captured),
        unit,
        invocation,
        pid,
        producer_drained(&group)?,
    )?;
    let manager = manager_events(unit)?;
    window230::check_manager(
        unit,
        invocation,
        &manager,
        &boot,
        state_timestamp(finished, "ExecMainExitTimestampMonotonic")?,
    )?;

    let root = Path::new(scope.root);
    let archive_path = scope.archive();
    let manifest_path = archive_path.with_extension("jet.segment.json");
    let result_path = root.join("receipts/window.json");
    let (archive, archive_id) = open_source(&archive_path)?;
    let (manifest_file, manifest_id) = open_source(&manifest_path)?;
    let (result_file, result_id) = open_source(&result_path)?;
    let manifest_bytes = read_small(&manifest_file, manifest_id)?;
    let result_bytes = read_small(&result_file, result_id)?;
    let manifest: HistoricalSegmentManifest = serde_json::from_slice(&manifest_bytes)?;
    let result: Value = serde_json::from_slice(&result_bytes)?;
    check_manifest(scope, &manifest)?;
    let node_plan: Reference = serde_json::from_value(launch["node_plan"].clone())?;
    let plan = node_plan.read()?;
    let predecessor: Reference = serde_json::from_value(plan["predecessor_terminal"].clone())?;
    let previous = predecessor.read()?;
    let archive_sha = sha256_hex_string(&manifest.archive_sha256);
    ensure!(
        result["schema"] == "foundation-epoch266-private-window-result-v1"
            && result["epoch"] == EPOCH
            && result["invocation_id"] == invocation
            && result["plan"] == json!(node_plan)
            && result["first_slot"] == (scope.bootstrap + 1)
            && result["last_slot"] == scope.last
            && result["archive"] == json!(archive_path)
            && result["archive_sha256"] == archive_sha
            && result["predecessor_terminal"] == previous["terminal_checkpoint"]
            && result["native_bootstrap"] == json!(manifest.bootstrap)
            && result["native_terminal"] == json!(manifest.terminal)
            && window230::same_checkpoint(
                &previous["terminal_checkpoint"],
                &result["native_bootstrap"]
            )
            && result["whole_prefix_reread"] == true
            && result["actual_native_restart_verified"] == true
            && result["canonical_terminal_verified"] == true
            && scope.checkpoints_match_result(&result)
            && result["original_epoch_root_still_required"] == true
            && result["publication_authorized"] == false,
        "epoch 266 result does not bind the exact native segment and predecessor checkpoint"
    );
    let native = events(scope, invocation)?;
    check_events(
        scope,
        &native,
        finished,
        &manifest,
        &manifest_path,
        invocation,
        pid,
        &boot,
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
        "native validator read a different epoch 266 manifest"
    );
    verify_archive_terminal(&archive, &manifest)?;
    let final_state = unit_state(unit)?;
    clean_exit(
        &final_state,
        Some(&captured),
        unit,
        invocation,
        pid,
        producer_drained(&group)?,
    )?;
    ensure!(
        !archive_path.with_extension("jet.sha256").try_exists()?
            && manager_events(unit)? == manager
            && events(scope, invocation)? == native
            && launch_ref.read()? == launch
            && node_plan.read()? == plan
            && predecessor.read()? == previous,
        "epoch 266 terminal evidence changed during native verification"
    );
    unchanged(&archive_path, &archive, archive_id)?;
    unchanged(&manifest_path, &manifest_file, manifest_id)?;
    unchanged(&result_path, &result_file, result_id)?;

    let staging = stage_package(parent)?;
    let receipt = write_sealed(
        &staging.path().join("terminal-evidence.json"),
        &json!({
            "schema": "foundation-epoch266-private-window-terminal-evidence-v1",
            "epoch": EPOCH, "unit": unit, "invocation_id": invocation, "producer_pid": pid,
            "launch": launch_ref, "pid1_exit": exit_ref, "boot_id": boot,
            "producer_exit_status": 0, "producer_drained": true,
            "native_manifest_complete_verified": true, "predecessor_consensus_fields_match": true,
            "first_slot": (scope.bootstrap + 1), "last_slot": scope.last, "slot_count": scope.last - scope.bootstrap,
            "bootstrap_checkpoint": manifest.bootstrap, "terminal_checkpoint": manifest.terminal,
            "predecessor_terminal": predecessor,
            "producer_result": Reference::new(result_path, &digest(&result_bytes)),
            "archive": {"path": archive_path, "identity": archive_id, "sha256": archive_sha},
            "segment_manifest": {"path": manifest_path, "identity": manifest_id, "sha256": digest(&manifest_bytes)},
            "manager_events": manager, "native_events": native,
            "original_epoch_root_still_required": true, "publication_authorized": false,
        }),
    )?;
    persist_package(staging, destination, parent)?;
    Ok(
        json!({"terminal_evidence": Reference::new(destination.join("terminal-evidence.json"), &receipt.sha256)}),
    )
}

pub(in crate::terminal) fn close_retained_window(scope: &Window, launch_sha: &str) -> Result<Value> {
    require_root()?;
    ensure!(scope.uses_retained_bootstrap(), "expected an epoch 266 retained-bootstrap window");
    let terminal = Path::new(scope.terminal);
    if !terminal.try_exists()? {
        let (exit, _) = predecessor::sealed_document(Path::new(scope.pid1_exit))?;
        collect(
            scope,
            launch_sha,
            &exit.sha256,
            terminal.parent().context("retained-bootstrap terminal directory")?,
        )?;
    }
    finish(scope, launch_sha)
}

pub(super) fn finish(scope: &Window, launch_sha: &str) -> Result<Value> {
    require_root()?;
    let unit = scope.unit;
    let _lock = predecessor::lock_cadence()?;
    let (launch_ref, launch, pid) = exit::window266_launch(scope, launch_sha)?;
    let invocation = string(&launch, "invocation_id")?;
    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?
        .trim()
        .replace('-', "");
    let (native, terminal) = predecessor::sealed_document(Path::new(scope.terminal))?;
    let archive = scope.archive();
    ensure!(
        terminal["schema"] == "foundation-epoch266-private-window-terminal-evidence-v1"
            && terminal["epoch"] == EPOCH
            && terminal["unit"] == unit
            && terminal["invocation_id"] == invocation
            && terminal["producer_pid"] == pid
            && terminal["launch"] == json!(launch_ref)
            && terminal["boot_id"] == boot
            && terminal["producer_exit_status"] == 0
            && terminal["producer_drained"] == true
            && terminal["native_manifest_complete_verified"] == true
            && terminal["predecessor_consensus_fields_match"] == true
            && terminal["first_slot"] == (scope.bootstrap + 1)
            && terminal["last_slot"] == scope.last
            && terminal["slot_count"] == scope.last - scope.bootstrap
            && terminal["terminal_checkpoint"]["slot"] == scope.last
            && terminal["original_epoch_root_still_required"] == true
            && terminal["publication_authorized"] == false,
        "epoch 266 window terminal does not bind the original guarded producer"
    );
    let exit_ref: Reference = serde_json::from_value(terminal["pid1_exit"].clone())?;
    ensure!(
        exit_ref.path == Path::new(scope.pid1_exit),
        "foreign epoch 266 PID1 proof"
    );
    let captured = exit::read_window266(scope, &exit_ref, &launch_ref, invocation, pid, &boot)?;
    let group = format!("/system.slice/{unit}");
    let verify = || -> Result<UnitState> {
        let current = unit_state(unit)?;
        clean_exit(
            &current,
            Some(&captured),
            unit,
            invocation,
            pid,
            producer_drained(&group)?,
        )?;
        for (key, path) in [
            ("archive", archive.clone()),
            (
                "segment_manifest",
                archive.with_extension("jet.segment.json"),
            ),
        ] {
            let identity: FileIdentity = serde_json::from_value(terminal[key]["identity"].clone())?;
            ensure!(
                terminal[key]["path"] == json!(path)
                    && hex(string(&terminal[key], "sha256")?, 64)
                    && open_source(&path)?.1 == identity,
                "epoch 266 window {key} changed after native readback"
            );
        }
        ensure!(
            native.read()? == terminal,
            "epoch 266 native terminal changed"
        );
        Ok(current)
    };
    verify()?;

    let token_ref: Reference = serde_json::from_value(launch["launch_token"].clone())?;
    let token = token_ref.read()?;
    let timer_invocation = string(&token, "guard_timer_invocation")?;
    ensure!(
        token["unit"] == unit
            && token["invocation_id"] == invocation
            && token["guard_plan"] == launch["guard_plan"]
            && hex(timer_invocation, 32),
        "epoch 266 window guard token differs"
    );
    let state = Path::new(scope.state);
    let completion = state.join("terminal.json");
    let intent = state.join("terminal-drain-intent.json");
    let expected = json!({
        "schema":"foundation-epoch266-private-window-drain-intent-v1",
        "unit":unit, "invocation_id":invocation, "launch":launch_ref, "pid1_exit":exit_ref,
        "native_terminal":native, "guard_plan":launch["guard_plan"],
        "guard_timer_invocation":timer_invocation, "publication_authorized":false,
    });
    let timer = predecessor::timer_state(scope.timer)?;
    let active = timer
        .get("ActiveState")
        .is_some_and(|value| value == "active");
    ensure!(
        timer.get("Id").is_some_and(|value| value == scope.timer)
            && timer.get("Job").is_some_and(String::is_empty)
            && if active {
                timer.get("Unit").is_some_and(|value| value == scope.guard)
                    && timer
                        .get("InvocationID")
                        .is_some_and(|value| value == timer_invocation)
            } else {
                timer
                    .get("ActiveState")
                    .is_some_and(|value| value == "inactive")
            },
        "epoch 266 window guard timer ownership changed"
    );
    if completion.try_exists()? {
        let (receipt, done) = predecessor::sealed_document(&completion)?;
        ensure!(
            timer
                .get("ActiveState")
                .is_some_and(|value| value == "inactive")
                && done["schema"] == "foundation-epoch266-private-window-drain-v1"
                && done["launch"] == json!(launch_ref)
                && done["native_terminal"] == json!(native)
                && done["invocation_id"] == invocation
                && done["guard_drained"] == true,
            "existing epoch 266 window closure or guard changed"
        );
        predecessor::guard_drained(scope.guard)?;
        return Ok(json!({"terminal":receipt, "already_completed":true}));
    }
    let intent = if intent.try_exists()? {
        let (receipt, prior) = predecessor::sealed_document(&intent)?;
        ensure!(prior == expected, "epoch 266 window stop intent changed");
        receipt
    } else {
        ensure!(
            active,
            "epoch 266 window guard timer stopped without a recorded intent"
        );
        predecessor::seal_in_state(&intent, &expected)?
    };
    if active {
        command("/usr/bin/systemctl", &["--system", "stop", scope.timer])?;
    }
    let timer_after = predecessor::timer_state(scope.timer)?;
    ensure!(
        timer_after
            .get("ActiveState")
            .is_some_and(|value| value == "inactive")
            && timer_after.get("Job").is_some_and(String::is_empty),
        "epoch 266 window guard timer has not drained"
    );
    let guard_after = {
        let mut observation = predecessor::guard_drained(scope.guard);
        for _ in 0..12 {
            if observation.is_ok() {
                break;
            }
            std::thread::sleep(std::time::Duration::from_millis(250));
            observation = predecessor::guard_drained(scope.guard);
        }
        observation?
    };
    let producer = verify()?;
    let terminal = predecessor::seal_in_state(
        &completion,
        &json!({
            "schema":"foundation-epoch266-private-window-drain-v1",
            "epoch":EPOCH, "unit":unit, "invocation_id":invocation, "launch":launch_ref,
            "pid1_exit":exit_ref, "native_terminal":native, "intent":intent,
            "timer_after":timer_after, "guard_after":guard_after, "producer":producer,
            "guard_drained":true, "state":"local-segment-committed", "publication_authorized":false,
            "next_action":"Bind the verified private window to the epoch 266 continuation and retain original-epoch-root verification.",
        }),
    )?;
    Ok(json!({"terminal":terminal, "already_completed":false}))
}
