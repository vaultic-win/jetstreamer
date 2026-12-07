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
