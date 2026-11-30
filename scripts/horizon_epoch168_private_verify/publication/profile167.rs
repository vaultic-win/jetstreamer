use super::*;

pub(super) const EPOCH: u64 = 167;
pub(super) const ALLOCATION: &str = "publication167_allocation";
pub(super) const STATE: &str = "epoch167-exact-publication-v1";
#[cfg(not(publication_epoch167_resume))]
pub(super) const TOOLS: &str = "admission-tools-v1";
#[cfg(publication_epoch167_resume)]
pub(super) const TOOLS: &str = "admission-tools-current-reader-v2";
pub(super) const UNIT: &str = "horizon-retained-publish-167-20261129-v1.service";
pub(super) const GROUP: &str = "/system.slice/horizon-retained-publish-167-20261129-v1.service";
pub(super) const ARCHIVE: &str = "/home/sol/.jetstreamer-private/epoch167-private-assembly-20261127-v1/output/accepted/epoch-167.jet";
pub(super) const ARCHIVE_SHA: &str =
    "36794abc2e5d96ea751fee8fc0272ac2facddd0d93b8468bd0ea34c4f8c55460";
pub(super) const LENGTH: u64 = 118_648_483_090;
pub(super) const WORKSPACE: &str =
    "4b7116fbcfbcdde4e15d7d7f9e3f9a9d887a7b892c5f1c5534edfa91a31ca7ba";
pub(super) const RECONCILED: &str =
    "4b37d48c92f0b65ceeb9c0ae3da55c580903f525b2d278b059df432b4a7021d4";
pub(super) const PAIR: &str = "ce5bbfafc2a67c1d1d1a714b96629aeff268319be8c973bd325d5f0a210071d4";
pub(super) const STATIC: &str = "8e51ccd961efc8b3f3edbaf7db1b0526d45512f2eabdc7d75e7f8d7bf7568f0a";
pub(super) const SCAN_ACCEPTED: &str =
    "457ed07968fb293171922d1a749f031989b8448ef01e3c22c700b2e31292ecdd";
pub(super) const RECON: &str =
    "epoch167-exact-private-verification-20261128-v1/scan-1795884116084473335/ACCEPTANCE.json";

const OLD_SCOPE: &str = "epoch168-exact-publication-v1/admission/CLOSED.json";
pub(super) const OLD_CLOSURE_SHA: &str =
    "93e41642c5235c5b0a3ffbb02b29a555b53e3b6b6896b46dabc9786aa0b4fa49";

fn private_acceptance() -> Result<Value> {
    let acceptance = fixed(Path::new(RT).join(RECON), RECONCILED);
    let doc = acceptance.json()?;
    let terminal = reference(&doc, "native_terminal")?.json()?;
    let plugin = reference(&doc, "local_plugin")?.json()?;
    ensure!(
        doc["schema"] == "horizon-private-v3-archive-acceptance-v1"
            && doc["epoch"] == EPOCH
            && doc["archive"] == ARCHIVE
            && doc["archive_bytes"] == LENGTH
            && doc["archive_sha256"] == ARCHIVE_SHA
            && doc["canonical_writes"] == false
            && doc["publication_authorized"] == false
            && doc["full"]["exit"] == 0
            && terminal["manager_message_id"] == "7ad2d189f7e94e70a38c781354912448"
            && terminal["invocation"] == "2e9bfc21af474447959a596fce35d35c"
            && plugin["full_epoch_verified"] == true
            && plugin["report"] == doc["counters"]
            && doc["counters"]["slots"] == 432_000
            && doc["counters"]["first_slot"] == 72_144_000
            && doc["counters"]["last_slot"] == 72_575_999
            && doc["counters"]["worker_count"] == 2,
        "different epoch 167 native acceptance or playback"
    );
    Ok(doc)
}

pub(super) fn private_counters() -> Result<Value> {
    Ok(private_acceptance()?["counters"].clone())
}

pub(super) fn scope(require_sidecar: bool) -> Result<Value> {
    private_directory(&root())?;
    for dir in ["publication-receipts", "publication-scratch"] {
        private_directory(&root().join(dir))?;
    }
    let ws = fixed(root().join("VERIFIED_INPUTS_FOR_ADMISSION.json"), WORKSPACE).json()?;
    let inputs = fixed(root().join("PUBLICATION_STATIC_INPUTS.json"), STATIC).json()?;
    let archive = Opened::open(Path::new(ARCHIVE))?;
    let rec = private_acceptance()?;
    let scan = fixed(
        Path::new(RT).join("epoch167-exact-private-verification-20261128-v1/ACCEPTED.json"),
        SCAN_ACCEPTED,
    );
    let branch = reference(&ws, "shared_source")?.json()?;
    let old = fixed(Path::new(RT).join(OLD_SCOPE), OLD_CLOSURE_SHA).json()?;
    let reader_plan = &inputs["plan_before_root_prices_minimum_free_bytes"];
    ensure!(
        ws["epoch"] == EPOCH
            && ws["original_archive"] == ARCHIVE
            && ws["archive_sha256"] == ARCHIVE_SHA
            && ws["archived_object_bytes"] == LENGTH
            && ws["archive_identity"] == serde_json::to_value(&archive.start)?
            && archive.start.len == LENGTH
            && ws["need_admission_before_sidecar_install"] == true
            && ws["publication_started"] == false
            && ws["r2_mutations"] == false
            && ws["verified_scan"]
                == serde_json::to_value(fixed(Path::new(RT).join(RECON), RECONCILED))?
            && ws["plugin"] == rec["local_plugin"]
            && ws["full"] == rec["full"]["stdout"]
            && scan.json()?["acceptance"] == ws["verified_scan"]
            && branch["accepted"] == serde_json::to_value(scan)?
            && branch["acceptance"] == ws["verified_scan"]
            && branch["reader_source_diff"]
                .as_array()
                .is_some_and(Vec::is_empty)
            && old["event"]["id"] == "7ad2d189f7e94e70a38c781354912448"
            && old["verified_native_ready_pair"] == true
            && inputs["epoch"] == EPOCH
            && inputs["archive"]["identity"] == ws["archive_identity"]
            && inputs["archive"]["assembly"] == rec["assembly"]
            && inputs["archive"]["path"] == ARCHIVE
            && inputs["archive"]["sha256"] == ARCHIVE_SHA
            && inputs["canonical_first_upload_argv"] == ws["upload_command_template"]
            && inputs["uploader"]["path"] == ws["upload_command_template"][0]
            && reader_plan == &ws["reader_plan_template"]
            && reader_plan["full_verifier"] == rec["full"]["program"]
            && reader_plan["threads"] == 2
            && inputs["streaming"]["archive_scratch_bytes"] == 0
            && inputs["streaming"]["best_effort_estimate_for_metadata_bytes"] == META,
        "epoch 167 workspace, archive inode, private scan or publisher predecessor changed"
    );
    let candidate = &ws["local_sidecar_candidate"];
    let sidecar = fixed(format!("{ARCHIVE}.sha256"), PAIR);
    let expected = format!("{ARCHIVE_SHA}  epoch-{EPOCH}.jet\n");
    ensure!(
        candidate == &inputs["verified_local_sidecar_candidate"]
            && candidate["installed"] == false
            && candidate["basename"] == format!("epoch-{EPOCH}.jet.sha256")
            && candidate["bytes_utf8"] == expected
            && candidate["length"] == expected.len()
            && candidate["sha256"] == custody::digest(expected.as_bytes())
            && candidate["sha256"] == PAIR,
        "different epoch 167 local sidecar candidate"
    );
    match fs::symlink_metadata(&sidecar.path) {
        Ok(_) => sidecar.binary()?,
        Err(e) if e.kind() == std::io::ErrorKind::NotFound && !require_sidecar => {}
        Err(e) => return Err(e).context("exact local sidecar required after admission"),
    }
    archive.unchanged()?;
    Ok(inputs)
}
