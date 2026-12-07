//! Bind the Foundation checkpoint-only restore while admitting disjoint work.
use super::*;

pub(super) const UNIT: &str = "horizon-qualify-266-hourly-checkpoint-restore-v1.service";
pub(super) const RECEIPT_DISK: u64 = 64 << 20;
pub(super) const ADDITIONAL_MEMORY: u64 = 2 << 30;
const MEMORY: u64 = 192_000_000_000;
const BINARY: &str = "/var/lib/jetstreamer/horizon266-hourly-restore-probe-v1/probe";
const BINARY_SHA: &str = "4d14c33f1a5e9ba373a2e474bbe1926812140f7ec8586da68a67ad3cf7c7740a";
const STATE: &str = "/var/lib/jetstreamer/horizon266-hourly-checkpoint-runtime-v1";

pub(super) const ARCHIVE_UNIT: &str = "foundation-266-115063169-archive-restore-booked-v1.service";
pub(super) const ARCHIVE_RANGED_UNIT: &str =
    "foundation-266-115063169-archive-restore-ranged-v2.service";
pub(super) const ARCHIVE_DEADLINE_UNIT: &str =
    "foundation-266-115063169-archive-restore-deadline-v3.service";
pub(super) const ARCHIVE_SUBRANGE_UNIT: &str =
    "foundation-266-115063169-archive-restore-subrange-v4.service";
pub(super) const ARCHIVE_UNITS: [&str; 4] = [
    ARCHIVE_UNIT,
    ARCHIVE_RANGED_UNIT,
    ARCHIVE_DEADLINE_UNIT,
    ARCHIVE_SUBRANGE_UNIT,
];
pub(super) const ARCHIVE_CPUS: &str = "30-31";
pub(super) const ARCHIVE_EXCLUSIVE: &str = "30-31,94-95";
pub(super) const ARCHIVE_BYTES: u64 = 34_576_650_598;
pub(super) const ARCHIVE_DISK: u64 = ARCHIVE_BYTES + (64 << 20);
const HOLDING_RESTORE_ROOT: &str =
    "/var/lib/jetstreamer/horizon-foundation-closed-private-holding-v1/restores";
const ARCHIVE_MEMORY: u64 = 4 << 30;
const ARCHIVE_STATE: &str = "/var/lib/jetstreamer/horizon266-115063169-archive-restore-booked-v1";
const ARCHIVE_COMMAND: &str = "holding-foundation-266-115063169-restore-booked";

pub(super) fn active_archive(
    n: &mut Native,
    unit: &str,
) -> Result<(AuxiliaryOwner, Option<allocation::GrowingOutput>)> {
    let (state, command, max_memory, staging) = match unit {
        ARCHIVE_UNIT => (
            ARCHIVE_STATE,
            ARCHIVE_COMMAND,
            ARCHIVE_MEMORY,
            "archive266-115063169-booked-v1",
        ),
        ARCHIVE_RANGED_UNIT => (
            "/var/lib/jetstreamer/horizon266-115063169-archive-restore-ranged-v2",
            "holding-foundation-266-115063169-restore-ranged",
            6 << 30,
            "archive266-115063169-ranged-v2",
        ),
        ARCHIVE_DEADLINE_UNIT => (
            "/var/lib/jetstreamer/horizon266-115063169-archive-restore-deadline-v3",
            "holding-foundation-266-115063169-restore-deadline",
            6 << 30,
            "archive266-115063169-deadline-v3",
        ),
        ARCHIVE_SUBRANGE_UNIT => (
            "/var/lib/jetstreamer/horizon266-115063169-archive-restore-subrange-v4",
            "holding-foundation-266-115063169-restore-subrange",
            6 << 30,
            "archive266-115063169-subrange-v4",
        ),
        _ => bail!("foreign epoch 266 archive restore unit"),
    };
    let root = Path::new(state);
    let path = root.join("launch.json");
    trusted_parents(&path)?;
    let launch = Bound::new(&path, hash(&path)?);
    let record = launch.sealed()?;
    let owner = n.show_fields(unit, OWNER_FIELDS)?;
    let invocation = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, unit, invocation, max_memory)?;
    let admission = binding(&record["admission"])?;
    let plan = binding(&record["plan"])?;
    ensure!(admission.path == root.join("admission.json") && plan.path == root.join("plan.json"),
        "foreign epoch 266 archive restore admission");
    let terms = admission.sealed()?;
    let binary = binding(&terms["binary"])?;
    let route = plan.sealed()?;
    ensure!(
        record["schema"] == "foundation-epoch266-booked-restore-launch-v1"
            && record["unit"] == unit
            && ["ActiveState", "InvocationID", "MainPID", "ControlGroup", "AllowedCPUs", "MemoryMax", "MemorySwapMax"]
                .into_iter().all(|key| record["owner"][key] == owner[key])
            && owner["AllowedCPUs"] == ARCHIVE_CPUS
            && terms["schema"] == "foundation-epoch266-booked-restore-admission-v1"
            && terms["unit"] == unit
            && terms["plan"] == json!(plan)
            && terms["memory_bytes"] == max_memory
            && terms["disk_bytes"] == ARCHIVE_DISK
            && terms["publication_authorized"] == false
            && route["schema"] == "foundation-epoch266-115063169-encrypted-restore-plan-v1"
            && route["restore_roster"] == terms["roster"]
            && route["local_private_retirement_authorized"] == false,
        "epoch 266 archive restore does not match its recorded owner or charges"
    );
    binary.artifact()?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let argv = [
        binary.path.as_os_str(), std::ffi::OsStr::new(command),
        plan.path.as_os_str(), std::ffi::OsStr::new("--spec-sha256"),
        std::ffi::OsStr::new(&plan.sha256), std::ffi::OsStr::new("--self-sha256"),
        std::ffi::OsStr::new(&binary.sha256),
    ];
    use std::os::unix::ffi::OsStrExt;
    let argv: Vec<u8> = argv.iter().flat_map(|arg| arg.as_bytes().iter().copied().chain([0])).collect();
    ensure!(
        record["process_start_ticks"] == ticks
            && fs::read_link(proc.join("exe"))? == binary.path
            && metadata_identity(&fs::metadata(proc.join("exe"))?) == identity(&binary.path)?
            && fs::read(proc.join("cmdline"))? == argv
            && process_ticks(pid)? == ticks,
        "epoch 266 archive restore process changed"
    );
    // Take the first sample before the roster's free-space bracket. The file
    // must still be open by this invocation when the physical ranges are rechecked.
    let staging = Path::new(HOLDING_RESTORE_ROOT).join(staging);
    let output = allocation::GrowingOutput::first(
        &proc, &staging, fs::metadata(FILESYSTEM)?.dev(), 0,
    ).ok().flatten();
    Ok((AuxiliaryOwner { launch, owner, memory, ticks }, output))
}

fn match_owner(launch: &Value, owner: &Value) -> Result<()> {
    ensure!(
        launch["unit"] == UNIT
            && launch["checkpoint_slot"] == 114_923_430
            && launch["probe_sha256"] == BINARY_SHA
            && launch["entry_replay"] == false
            && launch["publication_authorized"] == false
            && launch["invocation_id"] == owner["InvocationID"]
            && num(launch, "main_pid")? == text(owner, "MainPID")?.parse::<u64>()?
            && launch["exec_start"] == owner["ExecStart"]
            && owner["AllowedCPUs"] == "32-39",
        "epoch 266 hourly restore ownership changed"
    );
    Ok(())
}

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let root = Path::new(STATE);
    let launch = Bound::new(
        root.join("launch.json"),
        "043d95bac6243a26eb4d9156fe90e8967b516ef16c76a0d662b9bc246c18f36c",
    );
    let body = launch.sealed()?;
    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    match_owner(&body, &owner)?;
    let admission = binding(&body["admission"])?;
    ensure!(
        admission.path == root.join("admission.json")
            && admission.sha256
                == "02ffc95da54757c1e5827a1e267a2901219ec2157c0377e80e9af784b9718e1e",
        "foreign checkpoint admission"
    );
    let fit = admission.sealed()?;
    ensure!(
        fit["unit"] == UNIT
            && fit["maximum_memory_bytes"] == MEMORY
            && fit["combined_charge_bytes"] == MEMORY + ADDITIONAL_MEMORY
            && fit["additional_home_allowance_bytes"] == RECEIPT_DISK
            && fit["noswap_tmpfs_bytes"] == 128u64 << 30
            && fit["temporary_compressed_snapshot_copy_bytes"] == 15_477_812_146u64,
        "checkpoint reservations differ"
    );
    let memory = live::finite_owner(&owner, UNIT, text(&body, "invocation_id")?, MEMORY)?;
    Bound::new(BINARY, BINARY_SHA).artifact()?;
    let pid = num(&body, "main_pid")?.try_into()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let exe = proc.join("exe");
    ensure!(
        fs::read_link(&exe)? == Path::new(BINARY)
            && metadata_identity(&fs::metadata(exe)?) == identity(Path::new(BINARY))?
            && fs::read(proc.join("cmdline"))? == format!("{BINARY}\0--epoch266\0").as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 266 restore executable changed"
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
    fn fails_on_new_pid_cpu_or_invocation_even_with_the_same_image() -> Result<()> {
        let launch = json!({"unit":UNIT, "probe_sha256":BINARY_SHA, "checkpoint_slot":114923430,
            "main_pid":123, "exec_start":"restore", "invocation_id":"original",
            "entry_replay":false, "publication_authorized":false});
        let owner = json!({"MainPID":"123", "ExecStart":"restore", "InvocationID":"original", "AllowedCPUs":"32-39"});
        match_owner(&launch, &owner)?;
        for field in ["MainPID", "ExecStart", "InvocationID", "AllowedCPUs"] {
            let mut changed = owner.clone();
            changed[field] = json!("other");
            assert!(match_owner(&launch, &changed).is_err());
        }
        Ok(())
    }
}
