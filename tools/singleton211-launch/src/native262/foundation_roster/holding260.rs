//! Native resource accounting for the consumed epoch 260 bootstrap custody.
use super::*;

pub const UNIT: &str = "foundation-260-bootstrap-custody-v1.service";
pub const ROOT: &str = "/var/lib/jetstreamer/horizon260-bootstrap-custody-v1";
pub const RETRY_UNIT: &str = "foundation-260-bootstrap-custody-v2.service";
pub const RETRY_ROOT: &str = "/var/lib/jetstreamer/horizon260-bootstrap-custody-v2";
pub const SCHEMA: &str = "foundation-epoch260-bootstrap-custody-roster-v1";
pub const ADMISSION_SCHEMA: &str = "foundation-epoch260-bootstrap-custody-admission-v1";
pub const PLAN_SCHEMA: &str = "foundation-epoch260-bootstrap-custody-plan-v1";
pub const LAUNCH_SCHEMA: &str = "foundation-epoch260-bootstrap-custody-launch-v1";
pub const PARK: &str = "holding-foundation-260-bootstrap-park";
pub const RETRY: &str = "holding-foundation-260-bootstrap-retry";
pub const CPUS: &str = "8-9";
pub(super) const EXCLUSIVE: &str = "8-9,72-73";
pub const TMPFS_BYTES: u64 = 16 << 30;
pub const MEMORY: u64 = 20 << 30;
pub const DISK: u64 = 64 << 20;

const STAGE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon260-bootstrap-stage-v1/completion.json",
    "e5c61d796c684f6d71c41873cf7b9720c0eb877ca44a729fbd5cf57d752cf024",
);
const PUBLICATION: (&str, &str) = (
    "/var/lib/jetstreamer/horizon260-current-reader-delivery-v1/receipts/epoch-260.r2.json",
    "4ecf131f751cb70a5a7638f407935532fae0a0619412721a5b3a442fabbc25cc",
);
const SOURCE_BYTES: u64 = 15_521_275_444;
const SOURCE_SHA: &str = "13da2e1b74ae44e2e6fc154cc9a74a1252820b668a4c668c94e3e4710a700704";
const SOURCE_PATH: &str = "/home/ubuntu/.jetstreamer-private/epoch260-bootstrap-1640052082141103-v1/snapshot-112316757-7bFgHyuoXhyvqhxdZ9bog5i6MrQanLNakePzbmhCLivi.tar.zst";

pub(super) fn source() -> Result<Bound> {
    let stage = Bound::new(STAGE.0, STAGE.1);
    let staged = stage.sealed()?;
    let restore = binding(&staged["restore"])?;
    let restored = restore.sealed()?;
    let file = &restored["file"];
    let path = Path::new(SOURCE_PATH);
    let (device, inode, size, uid, mode, links, mtime, nanos, _, _) = identity(path)?;
    ensure!(
        staged["schema"] == "foundation-epoch260-pinned-bootstrap-stage-completion-v1"
            && staged["epoch"] == 260
            && staged["ready_for_input_binding"] == true
            && staged["snapshot"]["path"] == SOURCE_PATH
            && staged["snapshot"]["bytes"] == SOURCE_BYTES
            && staged["snapshot"]["sha256"] == SOURCE_SHA
            && restored["destination"] == SOURCE_PATH
            && restored["generation"] == 1_640_052_082_141_103_u64
            && file["device"] == device
            && file["inode"] == inode
            && file["size"] == size
            && size == SOURCE_BYTES
            && file["sha256"] == SOURCE_SHA
            && file["uid"] == uid
            && file["mode"] == (mode & 0o777)
            && links == 1
            && file["mtime_ns"].as_i64().map(i128::from)
                == Some(i128::from(mtime) * 1_000_000_000 + i128::from(nanos)),
        "epoch 260 custody does not bind the pinned local bootstrap inode"
    );
    Ok(stage)
}

pub(super) fn archive_matches(row: &Value) -> Result<bool> {
    let publication = Bound::new(PUBLICATION.0, PUBLICATION.1).json()?;
    Ok(publication["schema"] == "jetstreamer-horizon-r2-receipt-v1"
        && publication["epoch"] == 260
        && publication["remote_sha256_readback"] == true
        && row["state"] == "ready-pair"
        && row["archive_etag"] == publication["archive_etag"]
        && row["archive_length"] == publication["archive_length"]
        && row["archive_metadata_sha256"] == publication["archive_sha256"]
        && row["sidecar_sha256"] == publication["archive_sha256"])
}

pub(super) fn active(n: &mut Native, unit: &str) -> Result<AuxiliaryOwner> {
    let (root, action) = match unit {
        UNIT => (ROOT, PARK),
        RETRY_UNIT => (RETRY_ROOT, RETRY),
        _ => bail!("foreign epoch 260 bootstrap custody unit"),
    };
    let root = Path::new(root);
    let owner = n.show_fields(unit, OWNER_FIELDS)?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, unit, iid, MEMORY)?;
    let launch_path = root.join("launch.json");
    let launch = Bound::new(&launch_path, hash(&launch_path)?);
    let launched = launch.sealed()?;
    let admission = binding(&launched["admission"])?;
    let plan = binding(&launched["plan"])?;
    let admitted = admission.sealed()?;
    let image = binding(&admitted["binary"])?;
    let body = plan.sealed()?;
    let quote = binding(&admitted["roster"])?.sealed()?;
    ensure!(
        launched["schema"] == LAUNCH_SCHEMA
            && owner["AllowedCPUs"] == CPUS
            && admission.path == root.join("admission.json")
            && plan.path == root.join("park.json")
            && admitted["schema"] == ADMISSION_SCHEMA
            && admitted["unit"] == unit
            && admitted["source"] == json!(source()?)
            && admitted["retirement_authorized"] == false
            && admitted["publication_authorized"] == false
            && body["schema"] == PLAN_SCHEMA
            && body["admission"] == json!(admission)
            && quote["schema"] == SCHEMA
            && quote["epoch260_bootstrap_custody_quote"]["unit"] == unit
            && quote["capacity"]["fits"] == true
            && quote["capacity"]["candidate_disk_bytes"] == DISK
            && quote["capacity"]["candidate_total_memory_bytes"] == MEMORY,
        "epoch 260 bootstrap custody differs from its native fit or plan"
    );
    for field in ["Id", "InvocationID", "MainPID", "AllowedCPUs", "MemoryMax", "MemorySwapMax"] {
        ensure!(
            !owner[field].is_null() && launched["actual"][field] == owner[field],
            "epoch 260 bootstrap custody owner changed {field}"
        );
    }
    image.artifact()?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let expected = [
        image.path.to_str().context("invalid epoch 260 custody image")?,
        action,
        plan.path.to_str().context("invalid epoch 260 custody plan path")?,
        "--spec-sha256",
        &plan.sha256,
        "--self-sha256",
        &image.sha256,
    ].join("\0") + "\0";
    ensure!(
        fs::read_link(proc.join("exe"))? == image.path
            && metadata_identity(&fs::metadata(proc.join("exe"))?) == identity(&image.path)?
            && fs::read(proc.join("cmdline"))? == expected.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 260 bootstrap custody executable or arguments changed"
    );
    Ok(AuxiliaryOwner { launch, owner, memory, ticks })
}
