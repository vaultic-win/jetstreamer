//! Compare the entire retained epoch 266 window against its verified bridge.
use super::*;
use std::io::BufReader;

const FIRST: u64 = 114_988_961;
const SHARED_LAST: u64 = 114_995_346;
const BRIDGE_LAST: u64 = 115_002_263;
const ORIGINAL_DRAIN: &str =
    "/var/lib/jetstreamer/horizon266-window-114988961-114995346-runtime-v1/terminal.json";
const ORIGINAL_SHA: &str = "469ce6ba4dd92824bc4b115903d3f3bfca2fd04590e989732757a4804c72f132";
const BRIDGE_DRAIN: &str =
    "/var/lib/jetstreamer/horizon266-window-114988961-115002263-bridge-runtime-v1/terminal.json";
const ORIGINAL_UNIT: &str =
    "horizon-qualify-checkpoint-continuation-266-window-114995346-v1.service";
const BRIDGE_UNIT: &str =
    "horizon-qualify-checkpoint-continuation-266-window-115002263-bridge-v1.service";
const BRIDGE_DRAIN_SHA: &str = "b127afd84c055126964ead68b8b1d41975e00768edf01d0d6d30f233d473f167";
const EXTENSION_LAST: u64 = 115_008_107;
const EXTENSION_DRAIN: &str =
    "/var/lib/jetstreamer/horizon266-window-114988961-115008107-extension-runtime-v1/terminal.json";
const EXTENSION_UNIT: &str =
    "horizon-qualify-checkpoint-continuation-266-window-115008107-extension-v1.service";
const EXTENSION_SHA: &str = "9a42ba12982e66e77aa844f67d623a3577d558c34dd6f6d013cefaf08d84ff16";
const NEXT_LAST: u64 = 115_013_869;
const NEXT_DRAIN: &str =
    "/var/lib/jetstreamer/horizon266-window-114988961-115013869-extension-runtime-v1/terminal.json";
const NEXT_UNIT: &str =
    "horizon-qualify-checkpoint-continuation-266-window-115013869-extension-v1.service";
const NEXT_SHA: &str = "451764d1ca339eaa4e97a60ace94a546e096492db5a18ebf31d8cee827dad261";
const SUCCESSOR_LAST: u64 = 115_021_104;
const SUCCESSOR_DRAIN: &str =
    "/var/lib/jetstreamer/horizon266-window-114988961-115021104-extension-runtime-v1/terminal.json";
const SUCCESSOR_UNIT: &str =
    "horizon-qualify-checkpoint-continuation-266-window-115021104-extension-v1.service";

fn capture_window(
    drain_path: &str,
    drain_sha: &str,
    unit: &str,
    last: u64,
    shared_last: u64,
) -> Result<(Overlap, HistoricalSegmentManifest, Value)> {
    capture_window_from(FIRST, drain_path, drain_sha, unit, last, shared_last)
}

fn capture_window_from(
    first: u64,
    drain_path: &str,
    drain_sha: &str,
    unit: &str,
    last: u64,
    shared_last: u64,
) -> Result<(Overlap, HistoricalSegmentManifest, Value)> {
    ensure!(
        (first..=last).contains(&shared_last),
        "epoch 266 overlap ends outside the selected window"
    );
    let drain = bound_json(drain_path, drain_sha)?;
    ensure!(
        drain["schema"] == "foundation-epoch266-private-window-drain-v1"
            && drain["state"] == "local-segment-committed"
            && drain["epoch"] == EPOCH
            && drain["unit"] == unit
            && drain["guard_drained"] == true
            && drain["publication_authorized"] == false,
        "epoch 266 comparison requires both verified terminal drains"
    );
    let reference = &drain["native_terminal"];
    let string = |object: &'_ Value, field: &str| {
        object[field]
            .as_str()
            .map(str::to_owned)
            .with_context(|| format!("missing {field}"))
    };
    let terminal = bound_json(&string(reference, "path")?, &string(reference, "sha256")?)?;
    ensure!(
        terminal["schema"] == "foundation-epoch266-private-window-terminal-evidence-v1"
            && terminal["epoch"] == EPOCH
            && terminal["unit"] == unit
            && terminal["invocation_id"] == drain["invocation_id"]
            && terminal["launch"] == drain["launch"]
            && terminal["producer_exit_status"] == 0
            && terminal["native_manifest_complete_verified"] == true
            && terminal["producer_drained"] == true
            && terminal["publication_authorized"] == false
            && terminal["first_slot"] == first
            && terminal["last_slot"] == last,
        "epoch 266 terminal evidence does not match the selected window"
    );
    let archive = &terminal["archive"];
    let path = PathBuf::from(string(archive, "path")?);
    let sidecar = &terminal["segment_manifest"];
    let sidecar_path = PathBuf::from(string(sidecar, "path")?);
    let (source, actual) = open(&path)?;
    let (manifest_file, manifest_identity) = open(&sidecar_path)?;
    ensure!(
        json!(actual) == archive["identity"] && json!(manifest_identity) == sidecar["identity"],
        "epoch 266 archive or manifest identity changed after terminal validation"
    );
    let manifest: HistoricalSegmentManifest = serde_json::from_slice(&bound_bytes(
        &sidecar_path,
        &string(sidecar, "sha256")?,
        JSON_LIMIT,
        false,
    )?)?;
    ensure!(
        manifest.epoch == EPOCH
            && manifest.output_slot_start == first
            && manifest.output_slot_count == last - first + 1
            && manifest.bootstrap.slot == first - 1
            && manifest.terminal.slot == last
            && json!(manifest.bootstrap) == terminal["bootstrap_checkpoint"]
            && json!(manifest.terminal) == terminal["terminal_checkpoint"]
            && sha256_hex_string(&manifest.archive_sha256) == archive["sha256"]
            && sha256_hex_string(&manifest.worker_executable_sha256) == WORKER_SHA,
        "epoch 266 manifest differs from the verified native terminal"
    );
    let mut reader = ArchiveReader::open(BufReader::new(&source))?;
    validate_provenance(&mut reader, &manifest)?;
    reader.verify_chain = true;
    let shared_range = first..shared_last + 1;
    let mut overlap = Overlap::new(
        EPOCH,
        shared_range.clone(),
        &manifest.bootstrap.last_blockhash,
        Some(first..last + 1),
    );
    let visited = reader.read_slots(first, shared_range.end - first, &mut overlap)?;
    overlap.validate(visited, true)?;
    unchanged(&path, &source, actual)?;
    unchanged(&sidecar_path, &manifest_file, manifest_identity)?;
    Ok((overlap, manifest, terminal))
}

pub(super) fn compare(bridge_sha: &str) -> Result<Value> {
    let (bridge, bridge_manifest, bridge_terminal) = capture_window(
        BRIDGE_DRAIN,
        bridge_sha,
        BRIDGE_UNIT,
        BRIDGE_LAST,
        SHARED_LAST,
    )?;
    let (original, original_manifest, original_terminal) = capture_window(
        ORIGINAL_DRAIN,
        ORIGINAL_SHA,
        ORIGINAL_UNIT,
        SHARED_LAST,
        SHARED_LAST,
    )?;
    ensure!(
        bridge_manifest.bootstrap == original_manifest.bootstrap
            && bridge.parent_hash == original_manifest.terminal.last_blockhash,
        "epoch 266 bridge disagrees with the retained bootstrap or overlap checkpoint"
    );
    let digest = normalized::compare("epoch 266 retained-bootstrap bridge", &original, &bridge)?;
    Ok(json!({
        "schema": "foundation-epoch266-retained-bootstrap-bridge-overlap-v1", "epoch": EPOCH,
        "first_slot": FIRST, "last_slot": SHARED_LAST, "slot_count": SHARED_LAST - FIRST + 1,
        "normalized_sha256": sha256_hex_string(&digest), "overlap_blockhash": bridge.parent_hash,
        "original_drain": {"path": ORIGINAL_DRAIN, "sha256": ORIGINAL_SHA},
        "bridge_drain": {"path": BRIDGE_DRAIN, "sha256": bridge_sha},
        "original_archive": original_terminal["archive"], "bridge_archive": bridge_terminal["archive"],
        "original_raw_start": original.versions.first_raw, "bridge_raw_start": bridge.versions.first_raw,
        "original_raw_end_exclusive": original.versions.next_raw,
        "bridge_raw_end_exclusive": bridge.versions.next_raw,
        "original_epoch_root_still_required": true, "publication_authorized": false,
    }))
}

pub(super) fn compare_extension(extension_sha: &str) -> Result<Value> {
    let (extension, extension_manifest, extension_terminal) = capture_window(
        EXTENSION_DRAIN,
        extension_sha,
        EXTENSION_UNIT,
        EXTENSION_LAST,
        BRIDGE_LAST,
    )?;
    let (bridge, bridge_manifest, bridge_terminal) = capture_window(
        BRIDGE_DRAIN,
        BRIDGE_DRAIN_SHA,
        BRIDGE_UNIT,
        BRIDGE_LAST,
        BRIDGE_LAST,
    )?;
    ensure!(
        extension_manifest.bootstrap == bridge_manifest.bootstrap
            && extension.parent_hash == bridge_manifest.terminal.last_blockhash,
        "epoch 266 extension disagrees with the verified bridge at the overlap boundary"
    );
    let digest = normalized::compare(
        "epoch 266 retained-bootstrap extension",
        &bridge,
        &extension,
    )?;
    Ok(json!({
        "schema": "foundation-epoch266-retained-bootstrap-extension-overlap-v1", "epoch": EPOCH,
        "first_slot": FIRST, "last_slot": BRIDGE_LAST, "slot_count": BRIDGE_LAST - FIRST + 1,
        "normalized_sha256": sha256_hex_string(&digest), "overlap_blockhash": extension.parent_hash,
        "bridge_drain": {"path": BRIDGE_DRAIN, "sha256": BRIDGE_DRAIN_SHA},
        "extension_drain": {"path": EXTENSION_DRAIN, "sha256": extension_sha},
        "bridge_archive": bridge_terminal["archive"], "extension_archive": extension_terminal["archive"],
        "bridge_raw_start": bridge.versions.first_raw, "extension_raw_start": extension.versions.first_raw,
        "bridge_raw_end_exclusive": bridge.versions.next_raw,
        "extension_raw_end_exclusive": extension.versions.next_raw,
        "original_epoch_root_still_required": true, "publication_authorized": false,
    }))
}

struct Extension {
    drain: &'static str,
    unit: &'static str,
    last: u64,
}

fn compare_extensions(
    current: Extension,
    current_sha: &str,
    previous: Extension,
    previous_sha: &str,
    result_schema: &str,
) -> Result<Value> {
    let shared_last = previous.last;
    let (next, next_manifest, next_terminal) =
        capture_window(current.drain, current_sha, current.unit, current.last, shared_last)?;
    let (prior, prior_manifest, prior_terminal) =
        capture_window(previous.drain, previous_sha, previous.unit, shared_last, shared_last)?;
    ensure!(
        next_manifest.bootstrap == prior_manifest.bootstrap
            && next.parent_slot == shared_last
            && next.parent_hash == prior_manifest.terminal.last_blockhash,
        "epoch 266 next extension differs from the preceding verified overlap checkpoint"
    );
    let digest = normalized::compare(&format!("epoch 266 overlap through {shared_last}"), &prior, &next)?;
    Ok(json!({
        "schema": result_schema,
        "epoch": EPOCH,
        "first_slot": FIRST,
        "last_slot": shared_last,
        "slot_count": shared_last - FIRST + 1,
        "normalized_sha256": sha256_hex_string(&digest),
        "overlap_blockhash": next.parent_hash,
        "previous_drain": {"path": previous.drain, "sha256": previous_sha},
        "current_drain": {"path": current.drain, "sha256": current_sha},
        "previous_archive": prior_terminal["archive"],
        "current_archive": next_terminal["archive"],
        "previous_raw_end_exclusive": prior.versions.next_raw,
        "current_raw_end_exclusive": next.versions.next_raw,
        "original_epoch_root_still_required": true,
        "publication_authorized": false,
    }))
}

pub(super) fn compare_next_extension(drain_sha: &str) -> Result<Value> {
    compare_extensions(
        Extension { drain: NEXT_DRAIN, unit: NEXT_UNIT, last: NEXT_LAST },
        drain_sha,
        Extension { drain: EXTENSION_DRAIN, unit: EXTENSION_UNIT, last: EXTENSION_LAST },
        EXTENSION_SHA,
        "foundation-epoch266-retained-bootstrap-115013869-overlap-v1",
    )
}

pub(super) fn compare_successor_extension(drain_sha: &str) -> Result<Value> {
    compare_extensions(
        Extension { drain: SUCCESSOR_DRAIN, unit: SUCCESSOR_UNIT, last: SUCCESSOR_LAST },
        drain_sha,
        Extension { drain: NEXT_DRAIN, unit: NEXT_UNIT, last: NEXT_LAST },
        NEXT_SHA,
        "foundation-epoch266-retained-bootstrap-115021104-overlap-v1",
    )
}

pub(super) fn compare_115034707_extension(drain_sha: &str) -> Result<Value> {
    compare_extensions(
        Extension {
            drain: "/var/lib/jetstreamer/horizon266-window-114988961-115034707-extension-runtime-v1/terminal.json",
            unit: "horizon-qualify-checkpoint-continuation-266-window-115034707-extension-v1.service",
            last: 115_034_707,
        },
        drain_sha,
        Extension {
            drain: "/var/lib/jetstreamer/horizon266-window-114988961-115028054-extension-runtime-v1/terminal.json",
            unit: "horizon-qualify-checkpoint-continuation-266-window-115028054-extension-v1.service",
            last: 115_028_054,
        },
        "04b7d5b8f6c1837de4c292c9e4a4a2b26134864790df66ee6cc21034251e34db",
        "foundation-epoch266-retained-bootstrap-115034707-overlap-v1",
    )
}

pub(super) fn compare_115040225_extension(drain_sha: &str) -> Result<Value> {
    compare_extensions(
        Extension {
            drain: "/var/lib/jetstreamer/horizon266-window-114988961-115040225-extension-runtime-v1/terminal.json",
            unit: "horizon-qualify-checkpoint-continuation-266-window-115040225-extension-v1.service",
            last: 115_040_225,
        },
        drain_sha,
        Extension {
            drain: "/var/lib/jetstreamer/horizon266-window-114988961-115034707-extension-runtime-v1/terminal.json",
            unit: "horizon-qualify-checkpoint-continuation-266-window-115034707-extension-v1.service",
            last: 115_034_707,
        },
        "f9946ad15d77ed7afb2efe8375f0b87283434633fdeff338f9de3170230562fc",
        "foundation-epoch266-retained-bootstrap-115040225-overlap-v1",
    )
}

pub(super) fn compare_115046201_extension(drain_sha: &str) -> Result<Value> {
    compare_extensions(
        Extension {
            drain: "/var/lib/jetstreamer/horizon266-window-114988961-115046201-extension-runtime-v1/terminal.json",
            unit: "horizon-qualify-checkpoint-continuation-266-window-115046201-extension-v1.service",
            last: 115_046_201,
        },
        drain_sha,
        Extension {
            drain: "/var/lib/jetstreamer/horizon266-window-114988961-115040225-extension-runtime-v1/terminal.json",
            unit: "horizon-qualify-checkpoint-continuation-266-window-115040225-extension-v1.service",
            last: 115_040_225,
        },
        "5fd44efa155e6a91b36083fa955988d205f799abf5e52f59f0124785dca8e639",
        "foundation-epoch266-retained-bootstrap-115046201-overlap-v1",
    )
}

pub(super) fn compare_115052244_extension(drain_sha: &str) -> Result<Value> {
    compare_extensions(
        Extension {
            drain: "/var/lib/jetstreamer/horizon266-window-114988961-115052244-extension-runtime-v1/terminal.json",
            unit: "horizon-qualify-checkpoint-continuation-266-window-115052244-extension-v1.service",
            last: 115_052_244,
        },
        drain_sha,
        Extension {
            drain: "/var/lib/jetstreamer/horizon266-window-114988961-115046201-extension-runtime-v1/terminal.json",
            unit: "horizon-qualify-checkpoint-continuation-266-window-115046201-extension-v1.service",
            last: 115_046_201,
        },
        "bdcdcdb9bfee6606433f16cae845c98d6ea4e49a20b182a7ed736fc9a6e7ea53",
        "foundation-epoch266-retained-bootstrap-115052244-overlap-v1",
    )
}

pub(super) fn compare_115057217_extension(drain_sha: &str) -> Result<Value> {
    compare_extensions(
        Extension {
            drain: "/var/lib/jetstreamer/horizon266-window-114988961-115057217-extension-runtime-v1/terminal.json",
            unit: "horizon-qualify-checkpoint-continuation-266-window-115057217-extension-v1.service",
            last: 115_057_217,
        },
        drain_sha,
        Extension {
            drain: "/var/lib/jetstreamer/horizon266-window-114988961-115052244-extension-runtime-v1/terminal.json",
            unit: "horizon-qualify-checkpoint-continuation-266-window-115052244-extension-v1.service",
            last: 115_052_244,
        },
        "79f3947781819aa381dd5d4d64c29d2e16fa2d130f168a4b701a98a7bff42785",
        "foundation-epoch266-retained-bootstrap-115057217-overlap-v1",
    )
}

pub(super) fn compare_115063169_extension(drain_sha: &str) -> Result<Value> {
    compare_extensions(
        Extension {
            drain: "/var/lib/jetstreamer/horizon266-window-114988961-115063169-extension-runtime-v1/terminal.json",
            unit: "horizon-qualify-checkpoint-continuation-266-window-115063169-extension-v1.service",
            last: 115_063_169,
        },
        drain_sha,
        Extension {
            drain: "/var/lib/jetstreamer/horizon266-window-114988961-115057217-extension-runtime-v1/terminal.json",
            unit: "horizon-qualify-checkpoint-continuation-266-window-115057217-extension-v1.service",
            last: 115_057_217,
        },
        "fa7b85f44a42bdbb9c9a1363f79764f40d4e82cbfc0d75f39bb9d95fb4818c6d",
        "foundation-epoch266-retained-bootstrap-115063169-overlap-v1",
    )
}


struct RetainedWindow {
    drain: &'static str,
    verification: &'static str,
    unit: &'static str,
    last: u64,
    poh_blocks: u64,
}

const RETAINED_115069270: RetainedWindow = RetainedWindow {
    drain: "/var/lib/jetstreamer/horizon266-window-115063170-115069270-adjacent-runtime-v1/terminal.json",
    verification: "/var/lib/jetstreamer/horizon266-through-115069270-full-poh-v1/receipt.json",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115069270-adjacent-v1.service",
    last: 115_069_270,
    poh_blocks: 5_200,
};

const RETAINED_115075012: RetainedWindow = RetainedWindow {
    drain: "/var/lib/jetstreamer/horizon266-window-115063170-115075012-retained-runtime-v1/terminal.json",
    verification: "/var/lib/jetstreamer/horizon266-through-115075012-full-poh-v1/receipt.json",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115075012-retained-v1.service",
    last: 115_075_012,
    poh_blocks: 10_200,
};

const RETAINED_115080914: RetainedWindow = RetainedWindow {
    drain: "/var/lib/jetstreamer/horizon266-window-115063170-115080914-retained-runtime-v1/terminal.json",
    verification: "/var/lib/jetstreamer/horizon266-through-115080914-full-poh-v1/receipt.json",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115080914-retained-v1.service",
    last: 115_080_914,
    poh_blocks: 15_100,
};

const RETAINED_115087500: RetainedWindow = RetainedWindow {
    drain: "/var/lib/jetstreamer/horizon266-window-115063170-115087500-retained-runtime-v1/terminal.json",
    verification: "/var/lib/jetstreamer/horizon266-through-115087500-full-poh-v1/receipt.json",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115087500-retained-v1.service",
    last: 115_087_500,
    poh_blocks: 21_100,
};

const RETAINED_115093827: RetainedWindow = RetainedWindow {
    drain: "/var/lib/jetstreamer/horizon266-window-115063170-115093827-retained-runtime-v1/terminal.json",
    verification: "/var/lib/jetstreamer/horizon266-through-115093827-full-poh-v1/receipt.json",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115093827-retained-v1.service",
    last: 115_093_827,
    poh_blocks: 27_000,
};

const RETAINED_115100605: RetainedWindow = RetainedWindow {
    drain: "/var/lib/jetstreamer/horizon266-window-115063170-115100605-retained-runtime-v1/terminal.json",
    verification: "/var/lib/jetstreamer/horizon266-through-115100605-full-poh-v1/receipt.json",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115100605-retained-v1.service",
    last: 115_100_605,
    poh_blocks: 33_000,
};

const RETAINED_115107409_RETRY: RetainedWindow = RetainedWindow {
    drain: "/var/lib/jetstreamer/horizon266-window-115063170-115107409-retained-runtime-v2/terminal.json",
    verification: "/var/lib/jetstreamer/horizon266-through-115107409-full-poh-v1/receipt.json",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115107409-retained-v2.service",
    last: 115_107_409,
    poh_blocks: 39_100,
};

const RETAINED_115114663: RetainedWindow = RetainedWindow {
    drain: "/var/lib/jetstreamer/horizon266-window-115063170-115114663-retained-runtime-v1/terminal.json",
    verification: "/var/lib/jetstreamer/horizon266-through-115114663-full-poh-v1/receipt.json",
    unit: "horizon-qualify-checkpoint-continuation-266-window-115114663-retained-v1.service",
    last: 115_114_663,
    poh_blocks: 45_400,
};

pub(super) fn compare_115114663_retained(current_sha: &str, verification_sha: &str) -> Result<Value> {
    compare_retained(
        (
            &RETAINED_115107409_RETRY,
            "333b0c2ee37a9aeb53752ec9bee6d84bb631f7935446ef1467aa5260d2a7c733",
            "8d8be7eea4d90d4df140af851acbc89ec640ce0bfa419120391dd90274dc2c4c",
        ),
        (&RETAINED_115114663, current_sha, verification_sha),
    )
}

pub(super) fn compare_115075012_retained(current_sha: &str, verification_sha: &str) -> Result<Value> {
    compare_retained(
        (&RETAINED_115069270,
         "22bdd73566639ac8b65582f4c79408739208da455addd34e40e74dfc80a5f520",
         "02ca5064f2f31cc7b27b692ef310ff7e59f7fd352c45890c8a35e524a7f30495"),
        (&RETAINED_115075012, current_sha, verification_sha),
    )
}

pub(super) fn compare_115080914_retained(current_sha: &str, verification_sha: &str) -> Result<Value> {
    compare_retained(
        (&RETAINED_115075012,
         "82f5be22ce12332a1ad9045d11ea5cd8ef4a73d09cba16af9048c683b6551e75",
         "d122441c9393a848d9d8636effd85ef425b82d05de3a097f820005c08b0b8159"),
        (&RETAINED_115080914, current_sha, verification_sha),
    )
}

pub(super) fn compare_115087500_retained(current_sha: &str, verification_sha: &str) -> Result<Value> {
    compare_retained(
        (&RETAINED_115080914,
         "da66a1664299c97c28ce01eeb4e983e60b208e194e3ffa6636a03bf0883a97dd",
         "34f1f87ef9a070184927934b200dd194ea391eebf7257359468768fee03aaf69"),
        (&RETAINED_115087500, current_sha, verification_sha),
    )
}

pub(super) fn compare_115093827_retained(current_sha: &str, verification_sha: &str) -> Result<Value> {
    compare_retained(
        (&RETAINED_115087500,
         "acd853aac2f783261157fd91c9943f729a23ed68d6b7114a6a406f355e6d4961",
         "3064f82ef7f18ceef499ffdf64414f01fdd8e09e7b744a4feff9a409a47e9e93"),
        (&RETAINED_115093827, current_sha, verification_sha),
    )
}

pub(super) fn compare_115100605_retained(current_sha: &str, verification_sha: &str) -> Result<Value> {
    compare_retained(
        (&RETAINED_115093827,
         "fb3cfddb33aed084b37f60712396f0c838c470a4da76c56d3b9bb49c77d0d2dc",
         "75deb739417ff0c5bb58887f99140c93d2ba2011ebdcb2c802935db5353f6047"),
        (&RETAINED_115100605, current_sha, verification_sha),
    )
}

pub(super) fn compare_115107409_retained(current_sha: &str, verification_sha: &str) -> Result<Value> {
    compare_retained(
        (&RETAINED_115100605,
         "32d0ee7b9aebe02b013a078428ad44ee6ba9d250d10302fd0a4da0f3cb104b10",
         "a179cd6dbe60bd17340fa2d5b283fa615eec177c8547afe4db2db44c1a1b7533"),
        (&RETAINED_115107409_RETRY, current_sha, verification_sha),
    )
}

fn compare_retained(
    previous: (&RetainedWindow, &str, &str),
    current: (&RetainedWindow, &str, &str),
) -> Result<Value> {
    const FIRST: u64 = 115_063_170;
    terminal::require_root()?;
    let (previous, previous_sha, previous_poh_sha) = previous;
    let (current, current_sha, current_poh_sha) = current;
    for (window, drain_sha, proof_sha) in [
        (previous, previous_sha, previous_poh_sha),
        (current, current_sha, current_poh_sha),
    ] {
        let drain = bound_json(window.drain, drain_sha)?;
        let native = &drain["native_terminal"];
        let closure = bound_json(
            native["path"].as_str().context("native terminal path")?,
            native["sha256"].as_str().context("native terminal digest")?,
        )?;
        let verification = bound_json(window.verification, proof_sha)?;
        ensure!(
            verification["archive"] == closure["archive"]
                && verification["native_terminal"] == *native
                && verification["first_slot"] == FIRST
                && verification["last_slot"] == window.last
                && verification["positions"] == window.last - FIRST + 1
                && verification["poh_blocks"] == window.poh_blocks
                && verification["publication_authorized"] == false,
            "epoch 266 independent PoH receipt does not bind the selected window"
        );
    }
    let (prior, next) = std::thread::scope(|scope| -> Result<_> {
        let prior = scope.spawn(|| {
            capture_window_from(
                FIRST, previous.drain, previous_sha, previous.unit, previous.last, previous.last,
            )
        });
        let next = capture_window_from(
            FIRST, current.drain, current_sha, current.unit, current.last, previous.last,
        );
        let prior = prior
            .join()
            .map_err(|_| anyhow::anyhow!("epoch 266 predecessor reader panicked"))??;
        Ok((prior, next?))
    })?;
    let (prior, old_manifest, old_terminal) = prior;
    let (next, new_manifest, new_terminal) = next;
    ensure!(
        old_manifest.bootstrap == new_manifest.bootstrap
            && prior.versions.first_raw == next.versions.first_raw
            && prior.versions.next_raw == next.versions.next_raw
            && next.parent_hash == old_manifest.terminal.last_blockhash,
        "epoch 266 retained windows differ at bootstrap, write-version limits or terminal"
    );
    let digest = normalized::compare(&format!("epoch 266 overlap through {}", previous.last), &prior, &next)?;
    Ok(json!({
        "schema": format!("foundation-epoch266-{}-private-overlap-v1", current.last),
        "epoch": EPOCH, "first_slot": FIRST, "last_slot": previous.last,
        "positions": previous.last - FIRST + 1, "normalized_sha256": sha256_hex_string(&digest),
        "overlap_blockhash": next.parent_hash,
        "predecessor": {"path": previous.drain, "sha256": previous_sha},
        "successor": {"path": current.drain, "sha256": current_sha},
        "predecessor_full_poh": {"path": previous.verification, "sha256": previous_poh_sha},
        "successor_full_poh": {"path": current.verification, "sha256": current_poh_sha},
        "predecessor_archive": old_terminal["archive"], "successor_archive": new_terminal["archive"],
        "successor_invocation": new_terminal["invocation_id"], "publication_authorized": false,
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    #[ignore = "requires the sealed retained archive and root-owned terminal evidence"]
    fn retained_window_has_all_bridge_overlap_positions() -> Result<()> {
        let (overlap, manifest, _) = capture_window(
            ORIGINAL_DRAIN,
            ORIGINAL_SHA,
            ORIGINAL_UNIT,
            SHARED_LAST,
            SHARED_LAST,
        )?;
        assert_eq!(overlap.parent_slot, SHARED_LAST);
        assert_eq!(overlap.parent_hash, manifest.terminal.last_blockhash);
        assert_eq!(overlap.range, FIRST..SHARED_LAST + 1);
        Ok(())
    }
}
