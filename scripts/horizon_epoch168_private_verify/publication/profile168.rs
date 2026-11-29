use super::*;

pub(super) const EPOCH: u64 = 168;
pub(super) const ALLOCATION: &str = "publication168_allocation";
pub(super) const STATE: &str = "epoch168-exact-publication-v1";
pub(super) const TOOLS: &str = "admission-tools-v3";
pub(super) const UNIT: &str = "horizon-retained-publish-168-20261128-v1.service";
pub(super) const GROUP: &str = "/system.slice/horizon-retained-publish-168-20261128-v1.service";
pub(super) const ARCHIVE: &str =
    "/home/sol/.jetstreamer-private/epoch168-private-assembly-20261127-v1/output/epoch-168.jet";
pub(super) const ARCHIVE_SHA: &str =
    "311d78ee8e4ae91ed2e868e1b9de98f5edd6433b45796b2744374fbf47dfc994";
pub(super) const LENGTH: u64 = 121_787_223_572;
pub(super) const WORKSPACE: &str =
    "008436fe1b74606331262bf0f55166bd34f923adb3bcb3cacd14f96211fdaca8";
pub(super) const RECONCILED: &str =
    "b47871dcbdf07f32a729cf32b60375e7b1e8c2cb2d0028e7b0d672a95d5c9b7f";
pub(super) const PAIR: &str = "d66e2c6b8396600f08e25f58963939ebd4560697febf2d83a5c5b150312249d8";
pub(super) const RECON: &str = "epoch168-private-playback-reconciliation-20261128-v1/ORIGINAL_PRIVATE_PLAYBACK_RECONCILED.json";

pub(super) fn scope(_require_sidecar: bool) -> Result<Value> {
    private_directory(&root())?;
    let ws = fixed(
        root().join("PUBLICATION_WORKSPACE_PREPARED.json"),
        WORKSPACE,
    )
    .json()?;
    let rec = fixed(Path::new(RT).join(RECON), RECONCILED).json()?;
    let pair = fixed(root().join("PRIVATE_VERIFIED_PAIR.json"), PAIR).json()?;
    let archive = Opened::open(Path::new(ARCHIVE))?;
    ensure!(
        ws["epoch"] == 168
            && ws["comparison_memory_request_bytes"] == MEMORY
            && ws["metadata_allowance_bytes"] == META
            && ws["two_thread_publication_uses_zero_archive_scratch"] == true
            && ws["archive_identity"] == serde_json::to_value(&archive.start)?
            && archive.start.len == LENGTH
            && rec["private_native_reports_validated"] == true
            && rec["archive"] == ARCHIVE
            && rec["archive_sha256"] == ARCHIVE_SHA
            && rec["archive_stamp"] == ws["archive_identity"]
            && rec["assembly"] == ws["archive_assembly"]
            && rec["counters"]["slots"] == 432000
            && rec["counters"]["worker_count"] == 2
            && pair["validated_private_playback"]["sha256"] == RECONCILED
            && pair["archive_sha256"] == ARCHIVE_SHA
            && pair["unchanged_archive_identity"] == ws["archive_identity"],
        "workspace, private playback or pinned archive changed"
    );
    for dir in ["publication-receipts", "publication-scratch"] {
        private_directory(&root().join(dir))?;
    }
    let sidecar = &pair["local_sidecar"];
    ensure!(
        sidecar["path"] == format!("{ARCHIVE}.sha256") && sidecar["bytes"] == 80,
        "different local sidecar"
    );
    fixed(string(sidecar, "path")?, string(sidecar, "sha256")?).binary()?;
    let inputs = reference(&ws, "static_inputs")?.json()?;
    ensure!(
        inputs["uploader"]["path"]
            == format!("{RT}/epoch168-current-anza-reader-20261127-v1/jetstreamer-r2")
            && inputs["uploader"]["sha256"]
                == "6a3d88c17fc431e6611c790befa46aa193c7fc27ac0b917ec3e053fbfa34fb62"
            && inputs["plan_before_root_prices_minimum_free_bytes"]["threads"] == 2
            && inputs["canonical_first_upload_argv"][2]
                == Path::new(ARCHIVE).parent().unwrap().to_str().unwrap(),
        "different ordinary uploader or two-thread plan"
    );
    archive.unchanged()?;
    Ok(inputs)
}

pub(super) fn private_counters() -> Result<Value> {
    let private = fixed(Path::new(RT).join(RECON), RECONCILED).json()?;
    Ok(private["counters"].clone())
}
