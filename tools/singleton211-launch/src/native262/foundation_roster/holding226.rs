//! Native resource ownership for the disk-backed epoch 226 prefix transfer.
use super::*;

pub const UNIT: &str = "foundation-226-prefix-holding-v1.service";
pub const ROOT: &str = "/var/lib/jetstreamer/horizon226-prefix-holding-v1";
pub const SCHEMA: &str = "foundation-epoch226-prefix-holding-roster-v1";
pub const LAUNCH_SCHEMA: &str = "foundation-epoch226-prefix-holding-launch-v1";
pub const PARK: &str = "holding-foundation-226-prefix-park";
pub const MEMORY: u64 = 4 << 30;
pub const FILE_CAP: u64 = 134_942_325_537 + (128 << 20);
pub const DISK: u64 = FILE_CAP + (64 << 20);
pub const CPUS: &str = "12-13";
pub(super) const EXCLUSIVE: &str = "12-13,76-77";

pub(super) fn preparation() -> Result<Bound> {
    let path = Path::new(ROOT).join("disk-crypto-fixture.json");
    let proof = Bound::new(&path, hash(&path)?);
    let value = proof.sealed()?;
    ensure!(
        value["schema"] == "foundation-epoch226-prefix-disk-crypto-fixture-v1"
            && value["epoch"] == 226
            && value["file_size_cap"] == FILE_CAP
            && value["stage_device"] == fs::metadata(Path::new(ROOT).join("stage"))?.dev()
            && value["roundtrip"] == true
            && value["truncated_ciphertext_rejected"] == true,
        "epoch 226 disk-backed encryption fixture changed"
    );
    Ok(proof)
}

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let owner = n.show_fields(UNIT, &format!("{OWNER_FIELDS},LimitFSIZE,LimitFSIZESoft"))?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, iid, MEMORY)?;
    ensure!(
        owner["AllowedCPUs"] == CPUS
            && owner["LimitFSIZE"] == FILE_CAP.to_string()
            && owner["LimitFSIZESoft"] == owner["LimitFSIZE"],
        "epoch 226 prefix custody native caps changed"
    );
    let path = Path::new(ROOT).join("park-launch.json");
    let launch = Bound::new(&path, hash(&path)?);
    let row = launch.sealed()?;
    let spec = binding(&row["plan"])?;
    let image = binding(&row["image"])?;
    let roster = binding(&row["roster"])?;
    let plan = spec.sealed()?;
    let quoted = roster.sealed()?;
    ensure!(
        row["schema"] == LAUNCH_SCHEMA
            && row["unit"] == UNIT
            && row["invocation_id"] == iid
            && row["pid"] == owner["MainPID"]
            && row["stage_disk_bytes"] == DISK
            && spec.path == Path::new(ROOT).join("park.json")
            && plan["roster"] == json!(roster)
            && quoted["schema"] == SCHEMA
            && quoted["capacity"]["fits"] == true
            && quoted["capacity"]["candidate_disk_bytes"] == DISK,
        "epoch 226 prefix custody differs from its live booking"
    );
    image.artifact()?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let expected = [
        image
            .path
            .to_str()
            .context("epoch 226 custody image path")?,
        PARK,
        spec.path.to_str().context("epoch 226 custody plan path")?,
        "--spec-sha256",
        &spec.sha256,
        "--self-sha256",
        &image.sha256,
    ]
    .join("\0")
        + "\0";
    ensure!(
        fs::read_link(proc.join("exe"))? == image.path
            && fs::read(proc.join("cmdline"))? == expected.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 226 live custody binary or command changed"
    );
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}
