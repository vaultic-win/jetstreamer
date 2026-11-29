//! Admission and live ownership for the read-only epoch 288 retained stream.
use super::*;

pub const UNIT: &str = "foundation-288-retained-stream-v1.service";
pub const CPUS: &str = "12-13";
pub const EXCLUSIVE: &str = "12-13,76-77";
pub const MEMORY: u64 = 8 << 30;
pub const DISK: u64 = 64 << 20;
pub const SCHEMA: &str = "foundation-epoch288-retained-stream-roster-v1";
pub const RUN: &str = "/var/lib/jetstreamer/horizon288-retained-stream-run-v1";
pub const PACKAGE: &str = "/var/lib/jetstreamer/horizon-retained-buckets-verifier-633e6088-v1";
pub const PREPARATION_SHA: &str =
    "3292c895dd5f1324e2b5dc63eea9a4fee1e0358d34ffa54cfb928cb2dffe9e18";

fn preparation_ref() -> Bound {
    Bound::new(Path::new(PACKAGE).join("preparation.json"), PREPARATION_SHA)
}

pub(in crate::native262::foundation_roster) fn preparation() -> Result<Bound> {
    let reference = preparation_ref();
    let record = reference.sealed()?;
    ensure!(
        record["schema"] == "foundation-epoch288-retained-stream-preparation-v1"
            && record["epoch"] == 288
            && record["staging_archive_bytes"] == 0
            && record["publication_authorized"] == false,
        "foreign epoch 288 retained-stream preparation"
    );
    Ok(reference)
}

pub(in crate::native262::foundation_roster) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let invocation = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, invocation, MEMORY)?;
    ensure!(
        owner["AllowedCPUs"] == CPUS,
        "epoch 288 stream CPU scope changed"
    );

    let registration = Path::new(RUN).join(format!("registration-{invocation}.json"));
    let launch = Bound::new(&registration, hash(&registration)?);
    let saved = launch.sealed()?;
    let admission = binding(&saved["admission"])?;
    let fit = admission.sealed()?;
    ensure!(
        saved["schema"] == "foundation-epoch288-retained-stream-registration-v1"
            && saved["unit"] == UNIT
            && saved["invocation_id"] == invocation
            && saved["main_pid"].as_u64() == owner["MainPID"].as_str().and_then(|v| v.parse().ok())
            && fit["schema"] == SCHEMA
            && fit["capacity"]["fits"] == true
            && fit["retained_288_stream_quote"]["preparation"] == json!(preparation()?)
            && fit["capacity"]["candidate_total_memory_bytes"] == MEMORY
            && fit["capacity"]["candidate_disk_bytes"] == DISK,
        "epoch 288 stream lacks its admitted invocation"
    );
    let image = binding(&saved["executable"])?;
    image.artifact()?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let exe = PathBuf::from(format!("/proc/{pid}/exe"));
    ensure!(
        fs::read_link(&exe)? == image.path
            && metadata_identity(&fs::metadata(&exe)?) == identity(&image.path)?
            && process_ticks(pid)? == ticks,
        "epoch 288 retained stream process identity changed"
    );
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}
