//! Bind the adjacent snapshot to the preceding verified terminal Bank.

use crate::{
    checkpoint_continuation::{Evidence, require, sealed_bytes, sha},
    historical::HistoricalInitialization,
};
use jetstreamer_node::segment_manifest::{HistoricalSegmentManifest, SegmentCheckpointSummary};
use std::{env, path::PathBuf};

const SNAPSHOT_SHA: &str = "5a1bcd9387ee96d4bc82abde90eb154966446ddf6f0961cf681fe2d3e5571e8c";
const PREDECESSOR_WORKER_SHA: &str =
    "ed6365d9fe1f010dc681b71b76e531f05e1d4d15318adcfa127e564ab6dde719";
const PREDECESSOR_MANIFEST: &str = "/var/lib/jetstreamer/horizon227-checkpoint-98148166-runtime-inputs-v1/predecessor-segment.json";
const PREDECESSOR_ACCOUNTS: &str = "5YZx69PzFfGUv6CsiXTsVThvWCUUFvoP39hVXyqGTbQH";
const PREDECESSOR_BLOCK: &str = "7bvf5y6jqGRc2XPpUA2CjcLjuZpw9TzzByxoZTh3Ghdi";

pub(super) fn predecessor_checkpoint() -> Result<SegmentCheckpointSummary, String> {
    let evidence = Evidence {
        path: PathBuf::from(PREDECESSOR_MANIFEST),
        sha256: env::var("JETSTREAMER_EPOCH227_ADJACENT_PREDECESSOR_SHA256")
            .map_err(|_| "epoch 227 adjacent requires the sealed predecessor segment digest")?,
    };
    let manifest: HistoricalSegmentManifest =
        serde_json::from_slice(&sealed_bytes(&evidence, 1 << 20)?)
            .map_err(|error| error.to_string())?;
    require(
        manifest.epoch == 227
            && manifest.output_slot_start == 98_064_000
            && manifest.output_slot_count == super::BOOTSTRAP - 98_064_000 + 1
            && manifest.worker_executable_sha256 == sha(PREDECESSOR_WORKER_SHA)?
            && manifest.terminal.slot == super::BOOTSTRAP
            && manifest.terminal.slot_complete
            && manifest.terminal.accounts_hash == PREDECESSOR_ACCOUNTS
            && manifest.terminal.last_blockhash == PREDECESSOR_BLOCK,
        "epoch 227 adjacent predecessor differs from the verified terminal scope",
    )?;
    Ok(manifest.terminal)
}

pub(crate) fn bind_initialization(
    initialization: HistoricalInitialization,
) -> Result<HistoricalInitialization, String> {
    let HistoricalInitialization::SnapshotArchive(mut snapshot) = initialization else {
        return Err("epoch 227 adjacent replay requires its pinned snapshot".into());
    };
    require(
        snapshot.archive_path == PathBuf::from(super::SNAPSHOT)
            && snapshot.expected_slot == super::BOOTSTRAP,
        "epoch 227 adjacent initializer disagrees with its snapshot scope",
    )?;
    snapshot.expected_archive_sha256 = Some(sha(SNAPSHOT_SHA)?);
    snapshot.expected_archive_size = Some(super::SNAPSHOT_BYTES);
    Ok(HistoricalInitialization::SnapshotArchive(snapshot))
}
