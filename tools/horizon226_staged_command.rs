//! Exact staged epoch 226 uploader command shared by the launcher and observer.
use std::path::Path;

pub const STATE: &str = "/home/sol/.jetstreamer-private/horizon226-publication-staged-v1";
pub const UNIT: &str = "horizon-upload-226-staged-current-reader-v1.service";
pub const ETAG: &str = "8be09b56b2e49d027ff476c20dd6ca90-2013";
pub const LENGTH: u64 = 135_031_127_325;

pub fn arguments(uploader: &str, plan_sha: &str) -> Vec<String> {
    let state = Path::new(STATE);
    [
        uploader,
        "sync",
        &state.join("view").display().to_string(),
        "--epochs",
        "226-226",
        "--current-reader-plan",
        &state.join("reader-plan.json").display().to_string(),
        "--current-reader-plan-sha256",
        plan_sha,
        "--receipt-directory",
        &state.join("receipts").display().to_string(),
        "--concurrency",
        "1",
        "--staged-archive-etag",
        ETAG,
        "--staged-archive-bytes",
        &LENGTH.to_string(),
    ]
    .into_iter()
    .map(str::to_owned)
    .collect()
}
