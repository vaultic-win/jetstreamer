//! Capacity and byte identity for the partial left by the epoch 296 codec failure.
use super::*;

pub const UNIT: &str = "foundation-296-codec-partial-custody-v1.service";
pub const ROOT: &str = "/var/lib/jetstreamer/horizon296-codec-partial-custody-v1";
pub const TMPFS: &str = "/tmp/foundation-296-codec-partial-custody";
pub const CPUS: &str = "36-37";
pub const MEMORY: u64 = 112 << 30;
pub const SCRATCH: u64 = 107 << 30;
pub const DISK: u64 = 64 << 20;
pub const OVERHEAD: u64 = 128 << 20;
pub const BYTES: u64 = 113_854_038_222;
pub const PARK: &str = "holding-foundation-296-codec-partial-park";
pub const PLAN_SCHEMA: &str = "foundation-epoch296-codec-partial-custody-plan-v1";
pub const LAUNCH_SCHEMA: &str = "foundation-epoch296-codec-partial-custody-launch-v1";
pub const ADMISSION_SCHEMA: &str = "foundation-epoch296-codec-partial-custody-admission-v1";
pub const PRODUCER: &str = "horizon-qualify-296-full-retry-v2.service";
pub const PRODUCER_ID: &str = "e8729175fa9b434db033b87a4a557ad7";
pub const REHASH: &str = "qa-foundation-296-codec-failed-archive-rehash-v1.service";
pub const REHASH_ID: &str = "4577c80b446b4d99bcbe1479190052cd";
pub const SOURCE_ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-296-full-retry-v2";
pub const SOURCE: &str = concat!(
    "/home/ubuntu/.jetstreamer-private/qualification-296-full-retry-v2/work/private/",
    "destination-7e5b92129eaf9f8e601afe02bd2cdffc51c780da9cc421212576600002d26261/",
    "work/root-cohort-296-296/run-1610970-1796227748332551697/archives/epoch-296.jet"
);
pub const EVIDENCE: &str =
    "/var/lib/jetstreamer/horizon296-codec-failed-archive-rehash-v1/output/byte-evidence.json";
pub const EVIDENCE_SHA: Option<&str> =
    option_env!("JETSTREAMER_EPOCH296_CODEC_PARTIAL_EVIDENCE_SHA256");

const _: () = assert!(BYTES + OVERHEAD < SCRATCH && SCRATCH < MEMORY);

pub fn validate_evidence(value: &Value) -> Result<()> {
    let sha = text(value, "sha256")?;
    ensure!(
        sha.len() == 64
            && sha
                .bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
            && value["schema"] == "foundation-epoch296-codec-failed-archive-byte-evidence-v1"
            && value["source"]["path"] == SOURCE
            && value["source"]["length"] == BYTES
            && value["producer_invocation_id"] == PRODUCER_ID
            && value["invocation_id"] == REHASH_ID
            && value["retained_as_private_partial"] == true
            && value["verified_epoch_archive"] == false
            && value["local_retirement_authorized"] == false,
        "epoch 296 byte evidence is outside the closed private partial scope"
    );
    Ok(())
}

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let evidence = Bound::new(
        EVIDENCE,
        EVIDENCE_SHA.context("epoch 296 byte evidence is unsealed")?,
    );
    validate_evidence(&evidence.sealed()?)?;
    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, iid, MEMORY)?;
    let root = Path::new(ROOT);
    let launch_path = root.join("launch.json");
    let launch = Bound::new(&launch_path, hash(&launch_path)?);
    let record = launch.sealed()?;
    let admission = binding(&record["admission"])?;
    let admitted = admission.sealed()?;
    let plan = binding(&record["plan"])?;
    let prepared = plan.sealed()?;
    let image = binding(&admitted["binary"])?;
    ensure!(
        record["schema"] == LAUNCH_SCHEMA
            && owner["AllowedCPUs"] == CPUS
            && admission.path == root.join("admission.json")
            && plan.path == root.join("park.json")
            && admitted["schema"] == ADMISSION_SCHEMA
            && admitted["unit"] == UNIT
            && admitted["evidence"] == json!(evidence)
            && admitted["tmpfs_bytes"] == SCRATCH
            && admitted["disk_bytes"] == DISK
            && admitted["retirement_authorized"] == false
            && prepared["schema"] == PLAN_SCHEMA
            && prepared["admission"] == json!(admission),
        "epoch 296 partial custody does not match its admission"
    );
    for field in [
        "Id",
        "InvocationID",
        "MainPID",
        "AllowedCPUs",
        "MemoryMax",
        "MemorySwapMax",
    ] {
        ensure!(
            !owner[field].is_null() && record["actual"][field] == owner[field],
            "epoch 296 custody changed {field}"
        );
    }
    image.artifact()?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let executable = process.join("exe");
    let expected = [
        image.path.to_str().context("custody executable path")?,
        PARK,
        plan.path.to_str().context("custody plan path")?,
        "--spec-sha256",
        &plan.sha256,
        "--self-sha256",
        &image.sha256,
    ]
    .join("\0")
        + "\0";
    ensure!(
        fs::read_link(&executable)? == image.path
            && metadata_identity(&fs::metadata(&executable)?) == identity(&image.path)?
            && fs::read(process.join("cmdline"))? == expected.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 296 custody image or invocation changed"
    );
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rejects_changed_partial_or_rehash_identity() {
        let mut value = json!({"schema":"foundation-epoch296-codec-failed-archive-byte-evidence-v1",
            "source":{"path":SOURCE,"length":BYTES},"sha256":"a".repeat(64),
            "producer_invocation_id":PRODUCER_ID,"invocation_id":REHASH_ID,
            "retained_as_private_partial":true,"verified_epoch_archive":false,"local_retirement_authorized":false});
        assert!(validate_evidence(&value).is_ok());
        value["source"]["length"] = json!(BYTES - 1);
        assert!(validate_evidence(&value).is_err());
        value["source"]["length"] = json!(BYTES);
        value["invocation_id"] = json!(PRODUCER_ID);
        assert!(validate_evidence(&value).is_err());
    }
}
