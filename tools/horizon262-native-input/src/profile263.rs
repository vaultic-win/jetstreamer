use anyhow::{Context, Result, ensure};
use serde_json::Value;
use std::path::Path;

pub(crate) const MEMORY: u64 = 192_000_000_000;
pub(crate) const ROOT_CAP: u64 = 124 << 30;
pub(crate) const RESERVATION: u64 = 256 << 20;
pub(crate) const GUARD_UNIT: &str = "horizon-native263-protective-v1.service";
pub(crate) const UNIT: &str = "horizon-263-native-cold-v1.service";
pub(crate) const TOKENS: &str = "/var/lib/jetstreamer/horizon-native263-startup-tokens";
pub(crate) const ROOT: &str = "/run/horizon263-native-cold-v1";
pub(crate) const TOKEN_SCHEMA: &str = "horizon-native263-first-guard-token-v1";
pub(crate) const PLAN_SCHEMA: &str = "horizon-native263-startup-plan-v1";
pub(crate) const ADMISSION_SCHEMA: &str = "horizon-native263-current-fleet-admission-v1";
pub(crate) const PLAN_ENV: &str = "JETSTREAMER_EPOCH263_STARTUP_PLAN";
pub(crate) const PLAN_SHA_ENV: &str = "JETSTREAMER_EPOCH263_STARTUP_PLAN_SHA256";
pub(crate) const PLAN_PREFIX: &str = "horizon-native263-startup-plan-";
pub(crate) const RESULT: &str = "horizon263-exact-worker-cold-input-result-v1";
pub(crate) const EPOCH: u64 = 263;
pub(crate) const SLOT: u64 = 113_615_476;
pub(crate) const SNAPSHOT_SIZE: u64 = 16_066_569_549;
pub(crate) const ACCOUNTS_HASH: &str = "9VhNZirsXzcu2X1P3PE9TbB9XNHJ383LVFuaMtDFguAo";
pub(crate) const SNAPSHOT_SHA: &str =
    "5d3793647d6dfcbfca909a42ae2c9d2b694078f45ff3e8b5b0b6322e8a04ae8b";
pub(crate) const SNAPSHOT: &str = "/home/ubuntu/.jetstreamer-private/epoch263-113615476-intake-v1/snapshot-113615476-9VhNZirsXzcu2X1P3PE9TbB9XNHJ383LVFuaMtDFguAo.tar.zst";
pub(crate) const PACKET: &str = "/var/lib/jetstreamer/horizon263-native-input-cold-v1/inputs.json";
pub(crate) const PACKET_SHA: &str =
    "55522d195e719bc31d988320242ed6bd4862695268d5b55db1a285ef49529c6c";
pub(crate) const INPUT_SCHEMA: &str = "horizon263-native-input-packet-v1";
pub(crate) const HARNESS: &str =
    "/var/lib/jetstreamer/horizon263-native-input-cold-v1/horizon263-native-input";
pub(crate) const FILESYSTEM: &str = "/var/lib/jetstreamer";

const GENERATION: u64 = 1_641_012_878_403_786;
const FINGERPRINT: &str = "sha256:18b45e5e4c601bc20c473bdc4d234d2e2bd64f9d7f0efe1f97b0527f82819bbc";
const END_SOURCE_SLOT: u64 = 114_047_032;

pub(crate) fn measurement_verified(packet: &Value) -> bool {
    packet["custody_identity_verified"] == true
}

pub(crate) fn harness_allowed(path: &Path) -> bool {
    path == Path::new(HARNESS)
}

fn receipt(packet: &Value, name: &str) -> Result<Value> {
    let original = &packet["original_proofs"][name];
    let digest = original["sha256"]
        .as_str()
        .context("missing original receipt SHA-256")?;
    let directory = Path::new(PACKET).parent().context("packet directory")?;
    let path = directory.join(name);
    let projection = &packet["proofs"][name];
    ensure!(
        projection["path"] == serde_json::json!(&path) && projection["sha256"] == digest,
        "epoch 263 receipt projection differs from its original"
    );
    Ok(serde_json::from_slice(&super::read_small(
        &path,
        digest,
        2 << 20,
    )?)?)
}

fn source_matches(source: &Value) -> bool {
    let boot = &source["bootstrap"];
    source["schema"] == "horizon-foundation-epoch263-source-qualification-v1"
        && source["epoch"] == EPOCH
        && source["runtime"] == super::BACKEND
        && source["manifest_fingerprint"] == FINGERPRINT
        && source["first_slot"] == 113_616_000
        && source["last_slot"] == 114_047_999
        && source["publication_authorized"] == false
        && boot["slot"] == SLOT
        && boot["accounts_hash"] == ACCOUNTS_HASH
        && boot["generation"] == GENERATION
        && boot["size"] == SNAPSHOT_SIZE
        && boot["crc32c"] == "ggT7HA=="
        && boot["md5_hash"] == "HgYempdQck0/2yCF456I7w=="
        && source["checkpoints"][0]["slot"] == END_SOURCE_SLOT
}

pub(crate) fn validate_extra(packet: &Value) -> Result<()> {
    ensure!(
        packet["bootstrap_slot"] == SLOT
            && packet["bootstrap_generation"] == GENERATION
            && packet["manifest_fingerprint"] == FINGERPRINT
            && packet["snapshot_extracted"] == false
            && packet["native_runtime_qualified"] == false
            && packet["replay_admitted"] == false
            && packet["publication_authorized"] == false,
        "wrong epoch 263 input scope"
    );
    let source = receipt(packet, "source.json")?;
    let custody = receipt(packet, "custody.json")?;
    let parser = receipt(packet, "node-parser.json")?;
    let prior = receipt(packet, "comparable-restore.json")?;
    let originals = &packet["original_proofs"];
    let snapshot = &custody["input"];
    let source_boot = &source["bootstrap"];
    ensure!(
        source_matches(&source)
            && custody["schema"] == "foundation-epoch263-bootstrap-private-custody-v1"
            && custody["epoch"] == EPOCH
            && custody["bootstrap_slot"] == SLOT
            && custody["source"] == originals["source.json"]
            && custody["copy_drained"] == true
            && custody["whole_file_sha256_rechecked"] == true
            && custody["replay_launch_authorized"] == false
            && custody["publication_authorized"] == false
            && snapshot["path"] == SNAPSHOT
            && snapshot["sha256"] == SNAPSHOT_SHA
            && snapshot["bytes"] == SNAPSHOT_SIZE
            && snapshot["generation"] == GENERATION
            && snapshot["crc32c"] == source_boot["crc32c"]
            && snapshot["md5"] == source_boot["md5_hash"]
            && parser["schema"] == "foundation-epoch263-cohort-input-preflight-v1"
            && parser["epoch"] == EPOCH
            && parser["source"] == originals["source.json"]
            && parser["custody"] == originals["custody.json"]
            && parser["bootstrap_slot"] == SLOT
            && parser["canonical_accounts_checkpoint_slot"] == END_SOURCE_SLOT
            && parser["existing_node_accepted_sealed_263_manifest"] == true
            && parser["worker_started"] == false
            && parser["native_bootstrap_restore_verified"] == false
            && parser["replay_launch_authorized"] == false
            && parser["publication_authorized"] == false
            && parser["worker"]["path"] == super::WORKER
            && parser["worker"]["sha256"] == super::WORKER_SHA
            && parser["genesis"]["path"] == super::GENESIS
            && parser["genesis"]["sha256"] == super::GENESIS_SHA
            && prior["epoch"] == 262
            && prior["native_input_qualified"] == true
            && prior["entry_replay"] == false
            && prior["native_result"]["worker"] == parser["worker"]
            && prior["native_result"]["genesis_sha256"] == super::GENESIS_SHA,
        "epoch 263 source, custody and parser receipts do not agree"
    );
    Ok(())
}
