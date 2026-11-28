//! Resource-only sampling of the Foundation epoch 288 encrypted holding scope.
use super::*;

const UNIT: &str = "foundation-288-closed-partial-custody-v1.service";
const ROOT: &str = "/var/lib/jetstreamer/horizon288-full-partial-custody-hash-v1";
const RELEASE: &str = "/var/lib/jetstreamer/horizon288-closed-partial-custody-tools-v1";
const RELEASE_SHA: &str = "a2f615b0808834bf88f60450a0397dd4eb0965e9cf0a07db88f02981f159bf5f";
const ACCOUNTS_UNIT: &str = "foundation-288-accounts-custody-v1.service";
const ACCOUNTS_ROOT: &str = "/var/lib/jetstreamer/horizon288-full-accounts-custody-preparation-v1";
const ACCOUNTS_RELEASE: &str = "/var/lib/jetstreamer/horizon288-accounts-custody-fleet-v1";

pub(super) fn validate(n: &NativeConfig) -> Result<()> {
    let accounts = n.unit == ACCOUNTS_UNIT;
    let root = Path::new(if accounts { ACCOUNTS_RELEASE } else { RELEASE });
    let scratch = if accounts {
        let parent = n
            .scratch_path
            .parent()
            .context("missing 288 shard receipt root")?;
        let name = n.scratch_path.file_name().and_then(|name| name.to_str());
        parent == Path::new(ACCOUNTS_ROOT)
            && matches!(
                name,
                Some("shard-0-run" | "shard-1-run" | "shard-2-run" | "shard-3-run")
            )
    } else {
        n.unit == UNIT && n.scratch_path == Path::new(ROOT)
    };
    let receipt = root.join("acceptance.json");
    let meta = receipt.symlink_metadata()?;
    ensure!(
        n.epoch == 288
            && scratch
            && n.executable == root.join("jetstreamer-r2")
            && n.main_pid > 1
            && n.main_pid <= i32::MAX as u32
            && is_invocation_id(&n.expected_invocation_id)
            && receipt.canonicalize()? == receipt
            && meta.is_file()
            && meta.uid() == 0
            && meta.nlink() == 1
            && meta.mode() & 0o222 == 0
            && meta.len() <= 65_536,
        "epoch 288 custody resource scope differs"
    );
    let raw = fs::read(&receipt)?;
    let release: Value = serde_json::from_slice(&raw)?;
    let image = if accounts {
        ensure!(
            release["schema"] == "foundation-epoch288-accounts-custody-fleet-release-v1"
                && release["publication_authorized"] == false,
            "epoch 288 AccountsDb release differs"
        );
        &release["runner"]
    } else {
        ensure!(
            sha256(&raw) == RELEASE_SHA,
            "epoch 288 custody release differs"
        );
        &release["tools"]["jetstreamer-r2"]
    };
    ensure!(
        *image == serde_json::json!({"path":n.executable,"sha256":n.executable_sha256}),
        "epoch 288 custody resource image differs"
    );
    Ok(())
}

pub(super) fn processes(rss: &Value, n: &NativeConfig) -> Result<()> {
    let processes = rss["processes"]
        .as_array()
        .context("epoch 288 custody RSS census")?;
    ensure!(
        rss["census_stable"] == true
            && rss["error"].is_null()
            && (1..=3).contains(&processes.len())
            && processes.iter().filter(|p| p["pid"] == n.main_pid).count() == 1,
        "epoch 288 custody RSS owner differs"
    );
    let group = format!("0::/system.slice/{}", n.unit);
    for child in processes.iter().filter(|p| p["pid"] != n.main_pid) {
        let pid = child["pid"]
            .as_u64()
            .context("epoch 288 custody child PID")?;
        let proc = PathBuf::from(format!("/proc/{pid}"));
        let image = fs::read_link(proc.join("exe"))?;
        ensure!(
            (matches!(image.to_str(), Some("/usr/bin/gpg" | "/usr/bin/gpg-agent"))
                || (n.unit == ACCOUNTS_UNIT
                    && matches!(image.to_str(), Some("/usr/bin/tar" | "/usr/bin/zstd"))))
                && fs::read_to_string(proc.join("cgroup"))?.trim() == group,
            "foreign epoch 288 custody child or cgroup"
        );
    }
    Ok(())
}
