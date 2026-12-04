//! Capacity and source identity for the closed, complete epoch 271 replay with its epoch 272 tail.
use super::*;

pub(super) const FLAG: &str = "--archive271-tail-custody-quote";
pub const UNIT: &str = "foundation-271-verification-tail-custody-v1.service";
pub const ROOT: &str = "/var/lib/jetstreamer/horizon271-verification-tail-custody-v1";
pub const SOURCE: &str = "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v3/output/epoch-271-with-verification-tail.jet";
pub const SOURCE_BYTES: u64 = 195_918_413_191;
pub const SOURCE_SHA: &str = "3bc8e47a2d794e4aaedff804c00ae263394ad72d893a5009a35020dc0e88166c";
pub const PROOF_SHA: &str = "d0f81d0113503678332b138dcffee70d3ccf60c85f03c1f13d3eb3f26250dc75";
pub const FIRST_TAIL_SLOT: u64 = 117_504_000;
pub const LAST_TAIL_SLOT: u64 = 117_515_824;
pub const TAIL_POSITIONS: u64 = LAST_TAIL_SLOT - FIRST_TAIL_SLOT + 1;
pub const TMPFS_BYTES: u64 = 188 << 30;
pub const MEMORY: u64 = 200 << 30;
pub const DISK: u64 = 64 << 20;
pub const CPUS: &str = "20-21";
pub const CPU_IDS: [u32; 2] = [20, 21];
pub(super) const EXCLUSIVE: &str = "20-21,84-85";
pub const SCHEMA: &str = "foundation-epoch271-verification-tail-custody-roster-v1";
pub const ADMISSION_SCHEMA: &str = "foundation-epoch271-verification-tail-custody-admission-v1";
pub const PLAN_SCHEMA: &str = "foundation-epoch271-verification-tail-custody-plan-v1";
pub const LAUNCH_SCHEMA: &str = "foundation-epoch271-verification-tail-custody-launch-v1";
pub const PARK: &str = "holding-foundation-271-verification-tail-park";
pub const QUOTE_KEY: &str = "epoch271_verification_tail_custody_quote";

fn proof() -> Bound {
    Bound::new(Path::new(ROOT).join("closed-source.json"), PROOF_SHA)
}

pub(super) fn source() -> Result<Bound> {
    let reference = proof();
    let body = reference.sealed()?;
    let archive = &body["archive"];
    let path = Path::new(SOURCE);
    let (device, inode, bytes, uid, mode, links, mtime, mtime_ns, ctime, ctime_ns) =
        identity(path)?;
    ensure!(
        body["schema"] == "foundation-epoch271-verification-tail-closed-source-v1"
            && body["retirement_authorized"] == false
            && body["publication_authorized"] == false
            && body["unique_retained_tail"]
                == json!({
                    "first_slot":FIRST_TAIL_SLOT,"last_slot":LAST_TAIL_SLOT,"positions":TAIL_POSITIONS
                })
            && archive["path"] == SOURCE
            && archive["sha256"] == SOURCE_SHA
            && path.canonicalize()? == path
            && (bytes, uid, mode, links) == (SOURCE_BYTES, 1000, 0o100400, 1)
            && archive["identity"]
                == json!({
                    "device":device,"inode":inode,"bytes":bytes,
                    "mtime_ns":i128::from(mtime) * 1_000_000_000 + i128::from(mtime_ns),
                    "ctime_ns":i128::from(ctime) * 1_000_000_000 + i128::from(ctime_ns),
                }),
        "epoch 271 verification tail differs from its closed source proof"
    );
    Ok(reference)
}

pub(super) fn ready_archive(row: &Value) -> bool {
    const SHA: &str = "d30ed8f8296de29cd67833432ffb831475307777093f225a08a14ec8256c70f4";
    row["epoch"] == 271
        && row["state"] == "ready-pair"
        && row["archive_etag"] == "ec09b9670b08bd9739bf36c2f0c0b91b-2829"
        && row["archive_length"] == 189_832_541_336_u64
        && row["archive_metadata_sha256"] == SHA
        && row["sidecar_sha256"] == SHA
}

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let root = Path::new(ROOT);
    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let memory = live::finite_owner(&owner, UNIT, text(&owner, "InvocationID")?, MEMORY)?;
    let launch_path = root.join("launch.json");
    let launch = Bound::new(&launch_path, hash(&launch_path)?);
    let record = launch.sealed()?;
    let admission = binding(&record["admission"])?;
    let admitted = admission.sealed()?;
    let plan = binding(&record["plan"])?;
    let body = plan.sealed()?;
    let fit = binding(&admitted["roster"])?.sealed()?;
    let image = binding(&admitted["binary"])?;
    ensure!(
        record["schema"] == LAUNCH_SCHEMA
            && owner["AllowedCPUs"] == CPUS
            && admission.path == root.join("admission.json")
            && plan.path == root.join("park.json")
            && admitted["schema"] == ADMISSION_SCHEMA
            && admitted["unit"] == UNIT
            && admitted["source"] == json!(source()?)
            && admitted["retirement_authorized"] == false
            && body["schema"] == PLAN_SCHEMA
            && body["admission"] == json!(admission)
            && fit["schema"] == SCHEMA
            && fit[QUOTE_KEY]["source"] == json!(proof())
            && fit[QUOTE_KEY]["unit"] == UNIT
            && fit[QUOTE_KEY]["tmpfs_bytes"] == TMPFS_BYTES
            && fit["capacity"]["fits"] == true
            && fit["capacity"]["candidate_disk_bytes"] == DISK
            && fit["capacity"]["candidate_total_memory_bytes"] == MEMORY,
        "epoch 271 verification tail custody does not match its admission"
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
            record["actual"][field] == owner[field] && !owner[field].is_null(),
            "epoch 271 verification tail custody changed {field}"
        );
    }
    image.artifact()?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let expected = [
        image.path.to_str().context("invalid custody image")?,
        PARK,
        plan.path.to_str().context("invalid custody plan")?,
        "--spec-sha256",
        &plan.sha256,
        "--self-sha256",
        &image.sha256,
    ]
    .join("\0")
        + "\0";
    ensure!(
        fs::read_link(proc.join("exe"))? == image.path
            && metadata_identity(&fs::metadata(proc.join("exe"))?) == identity(&image.path)?
            && fs::read(proc.join("cmdline"))? == expected.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 271 verification tail custody executable or command changed"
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
    fn canonical_prefix_is_required_but_does_not_cover_the_private_tail() {
        let mut row = json!({
            "epoch":271,"state":"ready-pair",
            "archive_etag":"ec09b9670b08bd9739bf36c2f0c0b91b-2829",
            "archive_length":189_832_541_336_u64,
            "archive_metadata_sha256":"d30ed8f8296de29cd67833432ffb831475307777093f225a08a14ec8256c70f4",
            "sidecar_sha256":"d30ed8f8296de29cd67833432ffb831475307777093f225a08a14ec8256c70f4"
        });
        assert!(ready_archive(&row));
        row["sidecar_sha256"] = json!(SOURCE_SHA);
        assert!(!ready_archive(&row));
        assert_eq!(TAIL_POSITIONS, 11_825);
    }
}
