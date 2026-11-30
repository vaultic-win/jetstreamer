//! Continue only the staged epoch 167 object with the qualified current reader.
use super::*;

const READER: &str = "bc853db9d046b8a53fc6036f22266a5e4eb7c664";
const READER_ROOT: &str = "epoch167-current-reader-20261130-v1";
const READBACK_SHA: &str = "4461aefcf9aaccc8b9902b5dc65d59bfb30c3736dd47a272faa7933a7cd5745d";
const ORIGINAL_INVOCATION: &str = "d1dde540c741446098f917d284a6c0a6";
const ETAG: &str = "5a84c4144dacdeba3ed602df7519b4cd-1769";

pub(super) fn staged(template: &mut Value, qualification: &Bound, inventory: &Value) -> Result<()> {
    let root = Path::new(RT).join(READER_ROOT);
    private_directory(&root)?;
    let row = &inventory["entries"][0];
    ensure!(
        row["epoch"] == EPOCH
            && row["state"] == "archive-only"
            && row["archive_etag"] == ETAG
            && row["archive_length"] == LENGTH
            && row["sidecar_sha256"].is_null(),
        "epoch 167 continuation requires the original staged object"
    );
    let auth = fixed(
        root.join("AUTHENTICATED_ORIGINAL_READBACK.json"),
        READBACK_SHA,
    )
    .json()?;
    let start = &auth["start"];
    let finish = &auth["finish"];
    ensure!(
        auth["schema"] == "horizon-167-completed-authenticated-readback-v1"
            && auth["ready_pair_accepted"] == false
            && start["invocation"] == ORIGINAL_INVOCATION
            && finish["invocation"] == ORIGINAL_INVOCATION
            && start["unit"] == UNIT
            && finish["unit"] == UNIT
            && start["pid"] == finish["pid"]
            && start["boot"] == finish["boot"]
            && start["message"]["key"] == finish["message"]["key"]
            && start["message"]["expected_etag"] == ETAG
            && start["message"]["expected_sha256"] == ARCHIVE_SHA
            && finish["message"]["event"] == "r2-readback-verified"
            && finish["message"]["hashed_bytes"] == LENGTH
            && finish["message"]["whole_file_sha256_verified"] == true,
        "original authenticated readback differs"
    );
    let folder = qualification
        .path
        .parent()
        .context("qualification directory")?;
    ensure!(
        folder.parent() == Some(root.as_path())
            && folder
                .file_name()
                .and_then(|name| name.to_str())
                .is_some_and(|name| {
                    name.strip_prefix("qa-").is_some_and(|stamp| {
                        stamp.len() == 19 && stamp.bytes().all(|byte| byte.is_ascii_digit())
                    })
                })
            && qualification
                .path
                .file_name()
                .is_some_and(|name| name == "acceptance.json"),
        "use the funded native reader qualification"
    );
    private_directory(folder)?;
    let acceptance = qualification.json()?;
    ensure!(
        acceptance["schema"] == "horizon-current-reader-main-acceptance-v1"
            && acceptance["reader_commit"] == READER
            && acceptance["minimum_thread_stack_bytes"] == 67_108_864
            && acceptance["source_artifact_correspondence_accepted"] == true
            && acceptance["full_and_plugin_capabilities_accepted"] == true,
        "current reader qualification is incomplete"
    );
    for (field, name) in [
        ("pipeline", "horizon_pipeline"),
        ("full_verifier", "verify_archive"),
    ] {
        let exe = reference(&acceptance, field)?;
        ensure!(
            exe.path == root.join("output").join(name),
            "different {field}"
        );
        exe.binary()?;
        template[field] = serde_json::to_value(exe)?;
    }
    template["reader_commit"] = json!(READER);
    template["qualification"] = serde_json::to_value(qualification)?;
    Ok(())
}
