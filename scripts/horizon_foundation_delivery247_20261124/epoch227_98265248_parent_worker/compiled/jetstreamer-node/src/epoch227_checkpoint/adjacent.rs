//! Bind the adjacent snapshot to the preceding verified terminal Bank.

use crate::{
    checkpoint_continuation::{Evidence, require, sealed_bytes, sha},
    historical::HistoricalInitialization,
};
use jetstreamer_node::segment_manifest::{HistoricalSegmentManifest, SegmentCheckpointSummary};
use std::{env, path::PathBuf};

const SNAPSHOT_SHA: &str = if super::BOOTSTRAP_98217355 {
    "a9e2a85c403eb15a7f7c334eaa5657e293f7b8a0be6e43b18a544a8bc2f6b949"
} else if super::BOOTSTRAP_98155903 {
    "cb8dda20931e98cca67ee1a75478733da9ae9827e8ad10346a73e6d36e70632c"
} else if super::ADJACENT_98155903 {
    "59df055710eda49e6a9f2da5471c7afcf0be57e611d6c3a871dc06a875eb38c8"
} else {
    "5a1bcd9387ee96d4bc82abde90eb154966446ddf6f0961cf681fe2d3e5571e8c"
};
const PREDECESSOR_WORKER_SHA: &str = if super::BOOTSTRAP_98155903 {
    "9b09ee7973d3d85c3056f8a9b37db5c8b7d8ab8636766cdd99716d5913334910"
} else if super::ADJACENT_98155903 {
    "fbc2cbcf9bcce8bdba5c0714ee6cb076707c61696237547ceb7e08ad285255c5"
} else {
    "ed6365d9fe1f010dc681b71b76e531f05e1d4d15318adcfa127e564ab6dde719"
};
const PREDECESSOR_MANIFEST: &str = if super::BOOTSTRAP_98155903 {
    "/var/lib/jetstreamer/horizon227-checkpoint-98163407-runtime-inputs-v1/predecessor-segment.json"
} else if super::ADJACENT_98155903 {
    "/var/lib/jetstreamer/horizon227-checkpoint-98155903-runtime-inputs-v1/predecessor-segment.json"
} else {
    "/var/lib/jetstreamer/horizon227-checkpoint-98148166-runtime-inputs-v1/predecessor-segment.json"
};
const PREDECESSOR_ACCOUNTS: &str = if super::BOOTSTRAP_98155903 {
    "DpzMP8bCaUC4SshjszgXMKDRry76GNbrEwd3vVoYBv5D"
} else if super::ADJACENT_98155903 {
    "EeYVqCcspTsunPFJ2MbfH5RhNkdL8Vu3sPtMCMLt53MH"
} else {
    "5YZx69PzFfGUv6CsiXTsVThvWCUUFvoP39hVXyqGTbQH"
};
const PREDECESSOR_BLOCK: &str = if super::BOOTSTRAP_98155903 {
    "CxG5PttMyQBJHUMsPDuqAFPZMDt8i7g7EHtHFZ1StrEQ"
} else if super::ADJACENT_98155903 {
    "8QQPKgUTmoeFHspPQCMH81K7bnS17enPH8bzs9oqA1vV"
} else {
    "7bvf5y6jqGRc2XPpUA2CjcLjuZpw9TzzByxoZTh3Ghdi"
};
const PREDECESSOR_FIRST: u64 = if super::BOOTSTRAP_98155903 {
    98_148_167
} else if super::ADJACENT_98155903 {
    98_140_846
} else {
    98_064_000
};

fn retained_manifest() -> Result<HistoricalSegmentManifest, String> {
    #[cfg(feature = "epoch227-v1-6-25-retained-98265248")]
    let (path, digest, worker, archive, terminal_slot) = (
        "/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-runtime-inputs-v1/predecessor-segment.json",
        super::retained_98265248::MANIFEST_SHA,
        "141f213ab0454ccc15bb58f37fc340a409c75ff6b12bb551f3246ef0b6becd81",
        super::retained_98265248::ARCHIVE_SHA,
        98_257_605,
    );
    #[cfg(not(feature = "epoch227-v1-6-25-retained-98265248"))]
    let (path, digest, worker, archive, terminal_slot) = if super::RETAINED_98257605 {
        (
            "/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-runtime-inputs-v1/predecessor-segment.json",
            "5d3bd96d237132b5ffe24c14d8c89157b7e13b0bbc3b0d773aabc09663943d35",
            "a546add6fc856fa1c5a17da4a58330c379833b2222327bb42fa3b3d7c6a675e7",
            "1df7e2a5f6e0cd3988808f0b05daab2f2276c906c032423d77248ecefc970b07",
            98_249_569,
        )
    } else if super::RETAINED_98249569 {
        (
            "/var/lib/jetstreamer/horizon227-checkpoint-98249569-retained-runtime-inputs-v1/predecessor-segment.json",
            "782c62721edd9ef5deba039a6e1a4078b3dac15a309f014a4c144ef4ae695ac4",
            "10171d2d251fe26bd5fe3cff8379578ed83cde8d56a4692d75abe0fd0972d7a4",
            "d04ad8697da95f00ed928f72ee185d807e5414806b78c6beccd019577c2db831",
            98_241_655,
        )
    } else if super::RETAINED_98241655 {
        (
            "/var/lib/jetstreamer/horizon227-checkpoint-98241655-retained-runtime-inputs-v1/predecessor-segment.json",
            "6bd2a4f661dd543b05f0f5daefd0e48701a8c231bfd193dd6da23367e76da1a6",
            "7201e2b449158841eec4bd2997b04e0c578ca2cb4a7722a3e285ac6df0a5bebc",
            "b30acbe76c3fb068f7af0437d42e531c912b834cda14a5b3b98b42a4472d7819",
            98_233_224,
        )
    } else {
        (
            "/var/lib/jetstreamer/horizon227-checkpoint-98233224-runtime-inputs-v1/predecessor-segment.json",
            "c739acbfb93a3148fee054a2c69e7fb889aa2f9f302ce127be559b6c3b591b32",
            "bc61d9dd5baf4ffb0208b700550ae52078b4957e3964879cae360d7e8116d639",
            "305dd9d5671cc5bde03f6f52d947e1863af61efdb48490c119f4bf9cef3d3935",
            98_225_281,
        )
    };
    let evidence = Evidence {
        path: PathBuf::from(path),
        sha256: digest.into(),
    };
    let manifest: HistoricalSegmentManifest =
        serde_json::from_slice(&sealed_bytes(&evidence, 1 << 20)?)
            .map_err(|error| error.to_string())?;
    manifest.validate().map_err(|error| error.to_string())?;
    require(
        manifest.epoch == 227
            && manifest.output_slot_start == super::FIRST_ARCHIVE_SLOT
            && manifest.output_slot_count == terminal_slot - super::BOOTSTRAP
            && manifest.worker_executable_sha256 == sha(worker)?
            && manifest.archive_sha256 == sha(archive)?
            && manifest.bootstrap.slot == super::BOOTSTRAP
            && manifest.bootstrap.slot_complete
            && manifest.terminal.slot == terminal_slot
            && manifest.terminal.slot_complete,
        "epoch 227 retained manifest differs from the independently verified prior segment",
    )?;
    #[cfg(feature = "epoch227-v1-6-25-retained-98249569")]
    super::retained_98249569::validate_predecessor(&manifest)?;
    #[cfg(feature = "epoch227-v1-6-25-retained-98257605")]
    super::retained_98257605::validate_predecessor(&manifest)?;
    #[cfg(feature = "epoch227-v1-6-25-retained-98265248")]
    super::retained_98265248::validate_predecessor(&manifest)?;
    Ok(manifest)
}

pub(super) fn predecessor_checkpoint() -> Result<SegmentCheckpointSummary, String> {
    if super::BOOTSTRAP_98217355 {
        return Ok(retained_manifest()?.bootstrap);
    }
    let evidence = Evidence {
        path: PathBuf::from(PREDECESSOR_MANIFEST),
        sha256: if super::RETAINED_98170549 || super::RETAINED_98178132 || super::RETAINED_98186081 {
            "d5a41c613af0d48b5651bb56c18dcdb3bd74e989ad891da12a5aef33051d1795".into()
        } else {
            env::var("JETSTREAMER_EPOCH227_ADJACENT_PREDECESSOR_SHA256")
                .map_err(|_| "epoch 227 adjacent requires the sealed predecessor segment digest")?
        },
    };
    let manifest: HistoricalSegmentManifest =
        serde_json::from_slice(&sealed_bytes(&evidence, 1 << 20)?)
            .map_err(|error| error.to_string())?;
    require(
        manifest.epoch == 227
            && manifest.output_slot_start == PREDECESSOR_FIRST
            && manifest.output_slot_count == super::BOOTSTRAP - PREDECESSOR_FIRST + 1
            && manifest.worker_executable_sha256 == sha(PREDECESSOR_WORKER_SHA)?
            && manifest.terminal.slot == super::BOOTSTRAP
            && manifest.terminal.slot_complete
            && manifest.terminal.accounts_hash == PREDECESSOR_ACCOUNTS
            && manifest.terminal.last_blockhash == PREDECESSOR_BLOCK,
        "epoch 227 adjacent predecessor differs from the verified terminal scope",
    )?;
    Ok(manifest.terminal)
}

#[cfg(any(feature = "epoch227-v1-6-25-retained-98170549", feature = "epoch227-v1-6-25-retained-98178132", feature = "epoch227-v1-6-25-retained-98186081", feature = "epoch227-v1-6-25-retained-98233224", feature = "epoch227-v1-6-25-retained-98241655", feature = "epoch227-v1-6-25-retained-98249569", feature = "epoch227-v1-6-25-retained-98257605", feature = "epoch227-v1-6-25-retained-98265248"))]
pub(super) fn overlap_checkpoint() -> Result<SegmentCheckpointSummary, String> {
    if super::BOOTSTRAP_98217355 {
        return Ok(retained_manifest()?.terminal);
    }
    #[derive(serde::Deserialize)]
    struct RetainedWindow {
        overlap_checkpoint: SegmentCheckpointSummary,
    }

    let (path, digest) = if super::RETAINED_98186081 {
        (
            "/var/lib/jetstreamer/horizon227-checkpoint-98186081-runtime-inputs-v1/source-window.json",
            "7d8cc8419d137c6b46957e7275e451c70d2eafbb70508d7fb3a820f58ac229e3",
        )
    } else if super::RETAINED_98178132 {
        (
            "/var/lib/jetstreamer/horizon227-checkpoint-98178132-runtime-inputs-v1/source-window.json",
            "913c65b6e93af635845f82bb822de6d27b576919c8e7ef117bb438b52b6a6213",
        )
    } else {
        (
            "/var/lib/jetstreamer/horizon227-checkpoint-98170549-runtime-inputs-v1/source-window.json",
            "7bedda89d67c6bc6b3db6d86475d87e3faa51d48aa59b8644e972fd6929aeeb7",
        )
    };
    let evidence = Evidence { path: PathBuf::from(path), sha256: digest.into() };
    let window: RetainedWindow = serde_json::from_slice(&sealed_bytes(&evidence, 1 << 20)?)
        .map_err(|error| error.to_string())?;
    require(
        window.overlap_checkpoint.slot == super::OVERLAP_SLOT
            && window.overlap_checkpoint.slot_complete,
        "epoch 227 retained source lacks the complete prior checkpoint",
    )?;
    Ok(window.overlap_checkpoint)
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
