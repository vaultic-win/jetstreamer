use super::*;

pub(super) const UNIT: &str = "foundation-296-retained-prefix-stream-v1.service";
pub(super) const CPUS: &str = "48-55";
pub(super) const EXCLUSIVE: &str = "48-55,112-119";
pub(super) const DISK: u64 = 128 << 20;
const MEMORY: u64 = 16 << 30;
const ROOT: &str = "/var/lib/jetstreamer/horizon296-retained-prefix-stream-v1";
const ACTION: &str = "holding-foundation-296-codec-prefix-poh";

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let root = Path::new(ROOT);
    let path = root.join("launch.json");
    trusted_parents(&path)?;
    let launch = Bound::new(&path, hash(&path)?);
    let record = launch.sealed()?;
    let admission = binding(&record["admission"])?;
    let fit = admission.sealed()?;
    let plan = binding(&record["plan"])?;
    let spec = plan.sealed()?;
    let image = binding(&fit["image"])?;
    image.artifact()?;
    let owner = n.show_fields(UNIT, &format!("{OWNER_FIELDS},LimitFSIZE"))?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, iid, MEMORY)?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let expected = [
        image
            .path
            .to_str()
            .context("retained prefix executable path")?,
        ACTION,
        plan.path.to_str().context("retained prefix plan path")?,
        "--spec-sha256",
        &plan.sha256,
        "--self-sha256",
        &image.sha256,
    ]
    .join("\0")
        + "\0";
    ensure!(
        admission.path == root.join("admission.json")
            && plan.path == root.join("verify.json")
            && fit["schema"] == "foundation-epoch296-prefix-poh-admission-v1"
            && spec["schema"] == "foundation-epoch296-prefix-poh-plan-v1"
            && spec["admission"] == json!(admission)
            && spec["custody"] == fit["custody"]
            && fit["custody"]["sha256"]
                == "5f73481e53ee0dd416d2ea6b3162da2879dbffc824d8f3a92f43dd9f6a18c745"
            && fit["request"]["sha256"]
                == "9f99e8c98aa36d81af8a04a1fec1e71993ee8164886a063bf8ddedee58793bda"
            && fit["unit"] == UNIT
            && fit["publication_authorized"] == false
            && fit["disk_bytes"] == DISK
            && fit["ram_bytes"] == MEMORY
            && fit["cpus"] == CPUS
            && owner["AllowedCPUs"] == CPUS
            && owner["LimitFSIZE"] == (8_u64 << 20).to_string()
            && record["process_start_ticks"] == ticks
            && [
                "Id",
                "InvocationID",
                "MainPID",
                "ControlGroup",
                "MemoryMax",
                "MemorySwapMax"
            ]
            .into_iter()
            .all(|key| owner[key] == record["owner"][key])
            && fs::read_link(process.join("exe"))? == image.path
            && metadata_identity(&fs::metadata(process.join("exe"))?) == identity(&image.path)?
            && fs::read(process.join("cmdline"))? == expected.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 296 retained prefix verification changed its exact process or resource scope"
    );
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}

pub(super) const RESTORE_UNIT: &str = "foundation-296-retained-prefix-restore-v1.service";
const RESTORE_ROOT: &str = "/var/lib/jetstreamer/horizon296-retained-prefix-restore-v1";
pub(super) const RETRY_RESTORE_UNIT: &str = "foundation-296-retained-prefix-restore-v2.service";
pub(super) const RETRY_RESTORE_ROOT: &str =
    "/var/lib/jetstreamer/horizon296-retained-prefix-restore-v2";
pub(super) const RETRY_RESTORE_MOUNT: &str = "/run/foundation-296-retained-prefix-v2";
const RESTORE_ACTION: &str = "holding-foundation-296-codec-prefix-restore";
const RESTORE_MOUNT: &str = "/run/foundation-296-retained-prefix";
const RESTORE_BYTES: u64 = 128 << 30;
const RESTORE_MEMORY: u64 = 144 << 30;

pub(super) fn active_restore(n: &mut Native, unit: &str) -> Result<AuxiliaryOwner> {
    let (root, mount_path) = match unit {
        RESTORE_UNIT => (RESTORE_ROOT, RESTORE_MOUNT),
        RETRY_RESTORE_UNIT => (RETRY_RESTORE_ROOT, RETRY_RESTORE_MOUNT),
        _ => bail!("foreign epoch 296 restore unit"),
    };
    let root = Path::new(root);
    let path = root.join("launch.json");
    trusted_parents(&path)?;
    let launch = Bound::new(&path, hash(&path)?);
    let record = launch.sealed()?;
    let admission = binding(&record["admission"])?;
    let fit = admission.sealed()?;
    let plan = binding(&record["plan"])?;
    let request = plan.sealed()?;
    let image = binding(&fit["image"])?;
    image.artifact()?;
    let witness = binding(&record["mount_witness"])?;
    let mount = witness.sealed()?;
    let owner = n.show_fields(unit, &format!("{OWNER_FIELDS},LimitFSIZE,RuntimeMaxUSec"))?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, unit, iid, RESTORE_MEMORY)?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let host_mount = process.join("root").join(&mount_path[1..]);
    let observed_mount = fs::metadata(&host_mount)?;
    let runtime = text(&owner, "RuntimeMaxUSec")?;
    if runtime != "8h" {
        ensure!(
            unit == RETRY_RESTORE_UNIT && runtime == "16h",
            "foreign epoch 296 prefix holder runtime"
        );
        let extension_path = root.join("runtime-extension.json");
        let extension = Bound::new(&extension_path, hash(&extension_path)?).sealed()?;
        ensure!(
            extension["schema"] == "foundation-epoch296-prefix-holder-runtime-extension-v1"
                && extension["holder"] == json!(launch)
                && extension["invocation_id"] == iid
                && extension["process_start_ticks"] == ticks
                && extension["mount"] == json!(witness)
                && extension["prior_runtime_seconds"] == 28_800
                && extension["runtime_seconds"] == 57_600
                && extension["publication_authorized"] == false,
            "epoch 296 holder runtime extension changed its exact invocation"
        );
    }
    let expected = [
        image
            .path
            .to_str()
            .context("retained prefix restore executable")?,
        RESTORE_ACTION,
        plan.path.to_str().context("retained prefix restore plan")?,
        "--spec-sha256",
        &plan.sha256,
        "--self-sha256",
        &image.sha256,
    ]
    .join("\0")
        + "\0";
    ensure!(
        admission.path == root.join("admission.json")
            && plan.path == root.join("restore.json")
            && witness.path == root.join("mount.json")
            && fit["schema"] == "foundation-epoch296-prefix-restore-admission-v1"
            && request["schema"] == "foundation-epoch296-prefix-restore-plan-v1"
            && request["admission"] == json!(admission)
            && request["prerequisite"] == fit["prerequisite"]
            && request["custody"] == fit["custody"]
            && fit["custody"]["sha256"]
                == "5f73481e53ee0dd416d2ea6b3162da2879dbffc824d8f3a92f43dd9f6a18c745"
            && fit["unit"] == unit
            && fit["publication_authorized"] == false
            && fit["home_bytes"] == DISK
            && fit["ram_bytes"] == RESTORE_MEMORY
            && fit["mount_bytes"] == RESTORE_BYTES
            && fit["mount"] == mount_path
            && fit["cpus"] == CPUS
            && owner["AllowedCPUs"] == CPUS
            && owner["LimitFSIZE"] == RESTORE_BYTES.to_string()
            && record["process_start_ticks"] == ticks
            && [
                "Id",
                "InvocationID",
                "MainPID",
                "ControlGroup",
                "MemoryMax",
                "MemorySwapMax"
            ]
            .into_iter()
            .all(|key| owner[key] == record["owner"][key])
            && fs::read_link(process.join("exe"))? == image.path
            && metadata_identity(&fs::metadata(process.join("exe"))?) == identity(&image.path)?
            && fs::read(process.join("cmdline"))? == expected.as_bytes()
            && mount["schema"] == "foundation-epoch296-prefix-restore-mount-v1"
            && mount["admission"] == json!(admission)
            && mount["plan"] == json!(plan)
            && mount["producer_pid"] == pid
            && mount["invocation_id"] == iid
            && mount["mount"] == mount_path
            && mount["host_view"] == json!(host_mount)
            && mount["device"] == observed_mount.dev()
            && mount["inode"] == observed_mount.ino()
            && mount["mount_bytes"] == RESTORE_BYTES
            && mount["publication_authorized"] == false
            && observed_mount.is_dir()
            && observed_mount.uid() == 0
            && observed_mount.mode() & 0o777 == 0o700
            && process_ticks(pid)? == ticks,
        "epoch 296 restore changed its exact private mount, process or resource scope"
    );
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}
