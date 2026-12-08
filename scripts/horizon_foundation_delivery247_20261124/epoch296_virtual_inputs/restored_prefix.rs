//! Verify the live retained prefix through the new holder's exact read-only file.
use super::{Result, ensure, invalid, selected_prefix::hex, verify_prefix};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    env, fs,
    fs::{File, OpenOptions},
    io::{Read, Write},
    os::{
        fd::AsRawFd,
        unix::fs::{MetadataExt, OpenOptionsExt, PermissionsExt},
    },
    path::{Path, PathBuf},
    process::{self, Command},
    time::{SystemTime, UNIX_EPOCH},
};

const STATE: &str = "/var/lib/jetstreamer/horizon296-retained-prefix-selection-v3";
const UNIT: &str = "foundation-296-retained-prefix-selection-v3.service";
const HOLDER_STATE: &str = "/var/lib/jetstreamer/horizon296-retained-prefix-restore-v2";
const HOLDER_UNIT: &str = "foundation-296-retained-prefix-restore-v2.service";
const MOUNT: &str = "/run/foundation-296-retained-prefix-v2";
const OWNER_FIELDS: &str =
    "Id,ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax";
const CLEAR_SHA: &str = "a9b0e1361ee33a8dcef7fc11d5a1f25f2ee810c6790ebedc423d0e3e4a875bc5";
const CUSTODY_SHA: &str = "5f73481e53ee0dd416d2ea6b3162da2879dbffc824d8f3a92f43dd9f6a18c745";
const CLEAR_BYTES: u64 = 113_854_038_222;
const MOUNT_BYTES: u64 = 128 << 30;
const RAM: u64 = 8 << 30;
const DISK: u64 = 64 << 20;

fn trusted(path: &Path) -> Result<()> {
    ensure(
        path.starts_with("/var/lib/jetstreamer") && path.canonicalize()? == path,
        "foreign or indirect selector evidence path",
    )?;
    for parent in path.ancestors().skip(1) {
        let stamp = parent.symlink_metadata()?;
        ensure(
            stamp.is_dir() && stamp.uid() == 0 && stamp.mode() & 0o022 == 0,
            "selector evidence has an untrusted parent",
        )?;
    }
    Ok(())
}

pub(super) fn stamp(md: &fs::Metadata) -> Value {
    json!({
        "device":md.dev(), "inode":md.ino(), "length":md.len(), "uid":md.uid(), "gid":md.gid(),
        "mode":md.mode() & 0o7777, "links":md.nlink(),
        "mtime_ns":i128::from(md.mtime()) * 1_000_000_000 + i128::from(md.mtime_nsec()),
        "ctime_ns":i128::from(md.ctime()) * 1_000_000_000 + i128::from(md.ctime_nsec()),
    })
}

fn read(path: &Path, limit: u64) -> Result<(Value, Vec<u8>)> {
    trusted(path)?;
    let file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(path)?;
    let md = file.metadata()?;
    let identity = stamp(&md);
    ensure(
        md.is_file() && md.uid() == 0 && md.mode() & 0o222 == 0 && md.len() <= limit,
        "selector evidence is not sealed",
    )?;
    let mut body = Vec::new();
    (&file).take(limit + 1).read_to_end(&mut body)?;
    ensure(
        body.len() as u64 == md.len()
            && identity == stamp(&file.metadata()?)
            && identity == stamp(&path.symlink_metadata()?),
        "selector evidence changed while reading",
    )?;
    Ok((
        json!({"path":path,"sha256":hex(&Sha256::digest(&body))}),
        body,
    ))
}

fn sealed(path: &Path) -> Result<(Value, Value)> {
    let (reference, body) = read(path, 16 << 20)?;
    Ok((reference, serde_json::from_slice(&body)?))
}

pub(super) fn bound(reference: &Value) -> Result<Value> {
    let (observed, row) = sealed(Path::new(field(reference, "path")?))?;
    ensure(observed == *reference, "selector evidence digest mismatch")?;
    Ok(row)
}

pub(super) fn field<'a>(row: &'a Value, key: &str) -> Result<&'a str> {
    row[key]
        .as_str()
        .ok_or_else(|| invalid("missing selector receipt field").into())
}

pub(super) fn integer(row: &Value, key: &str) -> Result<u64> {
    row[key]
        .as_u64()
        .ok_or_else(|| invalid("missing selector receipt integer").into())
}

fn seal(path: &Path, row: &Value) -> Result<Value> {
    let parent = path
        .parent()
        .ok_or_else(|| invalid("missing selector receipt directory"))?;
    let mut pending = tempfile::NamedTempFile::new_in(parent)?;
    serde_json::to_writer(&mut pending, row)?;
    pending.write_all(b"\n")?;
    pending
        .as_file()
        .set_permissions(fs::Permissions::from_mode(0o400))?;
    pending.as_file().sync_all()?;
    pending.persist_noclobber(path)?;
    File::open(parent)?.sync_all()?;
    Ok(sealed(path)?.0)
}

fn properties(unit: &str, fields: &str) -> Result<Value> {
    let output = Command::new("/usr/bin/systemctl")
        .args(["show", "--property", fields, unit])
        .output()?;
    ensure(output.status.success(), "selector PID 1 state unavailable")?;
    Ok(Value::Object(
        std::str::from_utf8(&output.stdout)?
            .lines()
            .filter_map(|line| {
                line.split_once('=')
                    .map(|(k, v)| (k.to_string(), Value::String(v.to_string())))
            })
            .collect(),
    ))
}

fn process_start(pid: u64) -> Result<u64> {
    let body = fs::read_to_string(format!("/proc/{pid}/stat"))?;
    let ticks = body
        .rsplit_once(')')
        .and_then(|(_, tail)| tail.split_whitespace().nth(19))
        .ok_or_else(|| invalid("selector process start time unavailable"))?;
    Ok(ticks.parse()?)
}

pub(super) fn live_holder(launch: &Value, mount: &Value, current: &str) -> Result<PathBuf> {
    let holder = properties(HOLDER_UNIT, OWNER_FIELDS)?;
    let pid: u64 = field(&holder, "MainPID")?.parse()?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let host_path = process.join("root").join(MOUNT.trim_start_matches('/'));
    let metadata = host_path.metadata()?;
    let mountinfo = fs::read_to_string(process.join("mountinfo"))?;
    let mut layers = mountinfo.lines().filter_map(|line| {
        let (fields, info) = line.split_once(" - ")?;
        (fields.split_whitespace().nth(4) == Some(MOUNT)).then_some(info)
    });
    let layer = layers
        .next()
        .ok_or_else(|| invalid("selector holder mount missing"))?;
    ensure(
        holder == launch["owner"]
            && holder["Id"] == HOLDER_UNIT
            && holder["ActiveState"] == "active"
            && holder["InvocationID"] == current
            && holder["ControlGroup"] == format!("/system.slice/{HOLDER_UNIT}")
            && holder["AllowedCPUs"] == "48-55"
            && holder["MemoryMax"] == (144_u64 << 30).to_string()
            && holder["MemorySwapMax"] == "0"
            && launch["process_start_ticks"] == process_start(pid)?
            && mount["producer_pid"] == pid
            && mount["invocation_id"] == current
            && mount["mount"] == MOUNT
            && mount["host_view"] == json!(&host_path)
            && mount["device"] == metadata.dev()
            && mount["inode"] == metadata.ino()
            && mount["mount_bytes"] == MOUNT_BYTES
            && mount["publication_authorized"] == false
            && metadata.is_dir()
            && metadata.uid() == 0
            && metadata.mode() & 0o7777 == 0o700
            && layers.next().is_none()
            && layer.starts_with("tmpfs ")
            && layer
                .split_whitespace()
                .nth(2)
                .is_some_and(|flags| flags.split(',').any(|f| f == "noswap")),
        "retained-prefix holder lost its live tmpfs scope",
    )?;
    Ok(host_path)
}

fn check_fit(
    admission: &Value,
    roster: &Value,
    holder: &Value,
    holder_owner: &Value,
    now: u64,
) -> Result<()> {
    let recorded = integer(roster, "recorded_unix_seconds")?;
    let booked = integer(admission, "recorded_unix_seconds")?;
    let capacity = &roster["capacity"];
    let disk = integer(capacity, "required_disk_bytes")?.checked_add(DISK);
    let hard = integer(capacity, "required_hard_memory_bytes")?.checked_add(RAM);
    let live = integer(capacity, "required_remaining_memory_bytes")?.checked_add(RAM);
    let owners = &roster["owners"];
    ensure(
        roster["schema"] == "foundation-active-capacity-census-v1"
            && roster["admission_issued"] == false
            && roster["publication_authorized"] == false
            && capacity["fits"] == true
            && roster["active_prefix_restore_296_launch"] == *holder
            && roster["active_prefix_selection_296_launch"].is_null()
            && owners.as_object().is_some()
            && holder_owner.as_object().is_some_and(|fields| {
                fields
                    .iter()
                    .all(|(key, value)| owners[HOLDER_UNIT]["systemd"][key] == *value)
            })
            && recorded <= booked
            && now.checked_sub(booked).is_some()
            && now.checked_sub(recorded).is_some_and(|age| age < 90)
            && disk.is_some_and(|n| {
                capacity["available_disk_bytes"]
                    .as_u64()
                    .is_some_and(|v| v >= n)
            })
            && hard.is_some_and(|n| {
                capacity["host_total_memory_bytes"]
                    .as_u64()
                    .is_some_and(|v| v >= n)
            })
            && live.is_some_and(|n| {
                capacity["available_memory_bytes"]
                    .as_u64()
                    .is_some_and(|v| v >= n)
            }),
        "long selector requires a fresh holder-inclusive native fit",
    )?;
    for (unit, owner) in owners.as_object().into_iter().flatten() {
        let cpus = field(&owner["systemd"], "AllowedCPUs")?;
        let groups = cpus.split_ascii_whitespace();
        ensure(
            groups.clone().next().is_some(),
            "native selector owner has no CPU scope"
        )?;
        for item in groups.flat_map(|group| group.split(',')) {
            let (first, last) = item.split_once('-').unwrap_or((item, item));
            let (first, last) = (first.parse::<u32>()?, last.parse::<u32>()?);
            ensure(
                first <= last
                    && [30, 31, 94, 95]
                        .into_iter()
                        .all(|cpu| cpu < first || cpu > last),
                "long selector physical CPUs overlap another native owner",
            )?;
        }
        ensure(unit != UNIT, "selector already has a native owner")?;
    }
    Ok(())
}

fn self_rchar() -> Result<u64> {
    let counters = fs::read_to_string("/proc/self/io")?;
    let rchar = counters
        .lines()
        .find_map(|line| line.strip_prefix("rchar:"))
        .ok_or_else(|| invalid("selector read counter unavailable"))?;
    Ok(rchar.trim().parse()?)
}

pub(super) fn run() -> Result<()> {
    ensure(
        unsafe { libc::geteuid() } == 0,
        "selector requires private root custody",
    )?;
    let state = Path::new(STATE);
    let holder_state = Path::new(HOLDER_STATE);
    let (admission_ref, admission) = sealed(&state.join("admission.json"))?;
    let (image, _) = read(&state.join("output/verify-virtual-inputs"), 256 << 20)?;
    let build = bound(&admission["build"])?;
    let drain = bound(&admission["build_drain"])?;
    let (holder_ref, holder) = sealed(&holder_state.join("launch.json"))?;
    let (mount_ref, mount) = sealed(&holder_state.join("mount.json"))?;
    let (restored_ref, restored) = sealed(&holder_state.join("restored.json"))?;
    let source_base = Path::new("/var/lib/jetstreamer/horizon296-assembly-sources-v1");
    let (catalog, source) = sealed(&source_base.join("source-segments.json"))?;
    let (seam_ref, seam) = sealed(&source_base.join("v4-first-seam.json"))?;
    let holder_iid = field(&holder["owner"], "InvocationID")?;
    let host = live_holder(&holder, &mount, holder_iid)?;
    let archive_path = host.join("epoch-296-retained-prefix.jet");
    let iid = env::var("INVOCATION_ID")?;
    let self_pid = u64::from(process::id());
    let owner = properties(UNIT, OWNER_FIELDS)?;
    let envelope = properties(UNIT, "RuntimeMaxUSec,Type,LimitFSIZE")?;
    let cgroup = PathBuf::from(format!("/sys/fs/cgroup/system.slice/{UNIT}"));
    let roster = bound(&admission["census"])?;
    check_fit(
        &admission,
        &roster,
        &holder_ref,
        &holder["owner"],
        SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs(),
    )?;
    ensure(
        admission["schema"] == "foundation-epoch296-long-prefix-selection-admission-v1"
            && admission["unit"] == UNIT
            && admission["image"] == image
            && admission["holder"] == holder_ref
            && admission["holder_invocation"] == holder_iid
            && admission["mount"] == mount_ref
            && admission["restored"] == restored_ref
            && admission["catalog"] == catalog
            && admission["seam"] == seam_ref
            && admission["cpus"] == "30-31"
            && admission["ram_bytes"] == RAM
            && admission["disk_bytes"] == DISK
            && admission["runtime_seconds"] == 9000
            && admission["publication_authorized"] == false
            && build["verifier"] == image
            && drain["build"] == admission["build"]
            && drain["publication_authorized"] == false
            && drain["cursor"]
                .as_str()
                .is_some_and(|cursor| !cursor.is_empty())
            && holder["mount_witness"] == mount_ref
            && holder["admission"] == mount["admission"]
            && holder["plan"] == mount["plan"]
            && holder["publication_authorized"] == false
            && restored["schema"] == "foundation-epoch296-prefix-restore-completion-v1"
            && restored["epoch"] == 296
            && restored["invocation_id"] == holder_iid
            && restored["admission"] == holder["admission"]
            && restored["plan"] == holder["plan"]
            && restored["mount"]
                == json!({"path":MOUNT,"device":mount["device"],
                "inode":mount["inode"],"bytes":MOUNT_BYTES})
            && restored["custody"] == source["prefix"]["custody"]
            && restored["custody"]["sha256"] == CUSTODY_SHA
            && restored["authenticated_ciphertext_and_plaintext_verified"] == true
            && restored["independent_local_reread_verified"] == true
            && restored["full_poh_verified"] == true
            && restored["plaintext_copies"] == 1
            && restored["ciphertext_staged"] == false
            && restored["publication_authorized"] == false
            && restored["archive"]["host_view"] == json!(&archive_path)
            && restored["archive"]["sha256"] == CLEAR_SHA
            && restored["archive"]["length"] == CLEAR_BYTES
            && catalog["sha256"]
                == "d852437940cf8755f080ef4cc6750e0eb41d77910bb35e38e87adf736b235817"
            && seam_ref["sha256"]
                == "622db064bd958ef75106c98f483b040a461c1ebf1b94fc74acf53d491b5d7fc4"
            && seam["selection"] == catalog
            && seam["archive_provenance_v4_candidate"] == true
            && seam["raw_end_exclusive"] == source["prefix"]["raw_end_exclusive"]
            && owner["Id"] == UNIT
            && owner["ActiveState"] == "active"
            && owner["InvocationID"] == iid
            && owner["MainPID"] == self_pid.to_string()
            && owner["ControlGroup"] == format!("/system.slice/{UNIT}")
            && owner["AllowedCPUs"] == "30-31"
            && owner["MemoryMax"] == RAM.to_string()
            && owner["MemorySwapMax"] == "0"
            && envelope["RuntimeMaxUSec"] == "2h 30min"
            && envelope["Type"] == "exec"
            && envelope["LimitFSIZE"] == (8_u64 << 20).to_string()
            && fs::read_to_string(cgroup.join("memory.max"))?.trim() == RAM.to_string()
            && fs::read_to_string(cgroup.join("memory.swap.max"))?.trim() == "0"
            && fs::read_to_string(cgroup.join("cpuset.cpus.effective"))?.trim() == "30-31"
            && fs::read_link("/proc/self/exe")? == state.join("output/verify-virtual-inputs"),
        "long prefix selector admission or live scope changed",
    )?;

    let archive = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(&archive_path)?;
    let fd = archive.as_raw_fd();
    let md = archive.metadata()?;
    let identity = stamp(&md);
    ensure(
        identity == restored["archive"]["identity"]
            && identity == stamp(&archive_path.symlink_metadata()?)
            && fd > 2
            && md.is_file()
            && md.dev() == integer(&mount, "device")?
            && md.uid() == 0
            && md.gid() == 0
            && md.nlink() == 1
            && md.mode() & 0o7777 == 0o400
            && md.len() == CLEAR_BYTES,
        "selector archive descriptor differs from the restored object",
    )?;
    let launch = seal(
        &state.join("launch.json"),
        &json!({
            "schema":"foundation-epoch296-long-prefix-selection-launch-v1",
            "admission":admission_ref,"owner":owner,"process_start_ticks":process_start(self_pid)?,
            "publication_authorized":false,
        }),
    )?;
    let opened = seal(
        &state.join("opened.json"),
        &json!({
            "schema":"foundation-epoch296-long-prefix-selection-open-v1",
            "launch":launch,"restored":restored_ref,"holder_invocation":holder_iid,
            "verification_invocation":iid,"source_fd":fd,"object_identity":identity,
            "process_rchar_at_open":self_rchar()?,
            "opened_unix_seconds":SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs(),
            "publication_authorized":false,
        }),
    )?;
    let proof = verify_prefix(&archive)?;
    let prefix = &source["prefix"];
    ensure(
        proof["schema"] == "foundation-epoch296-virtual-assembly-source-v1"
            && proof["epoch"] == 296
            && proof["first"] == prefix["first"]
            && proof["last"] == prefix["last"]
            && proof["raw_end_exclusive"] == prefix["raw_end_exclusive"]
            && proof["last_blockhash"]
                == prefix["checkpoint_reference_from_first_suffix"]["last_blockhash"]
            && proof["source_sha256"] == CLEAR_SHA
            && proof["worker_sha256"] == seam["retained_prefix_worker"]["sha256"]
            && proof["archive_bytes_written"] == 0
            && proof["publication_authorized"] == false
            && integer(&proof, "virtual_bytes")? > 0
            && integer(&proof, "virtual_bytes")? <= integer(&proof, "indexed_bytes")?
            && integer(&proof, "raw_start")? < integer(&proof, "raw_end_exclusive")?
            && live_holder(&holder, &mount, holder_iid)? == host
            && sealed(&holder_state.join("restored.json"))?.0 == restored_ref
            && stamp(&archive.metadata()?) == identity
            && stamp(&archive_path.symlink_metadata()?) == identity,
        "selector result changed its source or exact semantic target",
    )?;
    let completion = seal(
        &state.join("completion.json"),
        &json!({
            "schema":"foundation-epoch296-long-prefix-selection-completion-v1",
            "launch":launch,"opened":opened,"admission":admission_ref,"restored":restored_ref,
            "holder_invocation":holder_iid,"verification_invocation":iid,"object_identity":identity,
            "virtual_prefix":proof,"assembly_admitted":false,"publication_authorized":false,
        }),
    )?;
    println!("{completion}");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn long_selector_fit_requires_live_holder_and_unoccupied_siblings() {
        let owner = json!({"InvocationID":"holder", "AllowedCPUs":"48-55"});
        let holder = json!({"path":"/held/launch.json","sha256":"holder"});
        let admission = json!({"recorded_unix_seconds":110});
        let mut roster = json!({
            "schema":"foundation-active-capacity-census-v1",
            "recorded_unix_seconds":105, "admission_issued":false, "publication_authorized":false,
            "active_prefix_restore_296_launch":holder,
            "owners":{(HOLDER_UNIT):{"systemd":owner}},
            "capacity":{
                "fits":true, "required_disk_bytes":12, "available_disk_bytes":12 + DISK,
                "required_hard_memory_bytes":13, "host_total_memory_bytes":13 + RAM,
                "required_remaining_memory_bytes":14, "available_memory_bytes":14 + RAM,
            },
        });
        assert!(check_fit(&admission, &roster, &holder, &owner, 125).is_ok());
        assert!(check_fit(&admission, &roster, &holder, &owner, 195).is_err());
        assert!(
            check_fit(
                &admission,
                &roster,
                &holder,
                &json!({"InvocationID":"other"}),
                125
            )
            .is_err()
        );
        roster["owners"]["trace.service"] = json!({"systemd":{"AllowedCPUs":"0-5 24-25"}});
        assert!(check_fit(&admission, &roster, &holder, &owner, 125).is_ok());
        roster["owners"]["trace.service"]["systemd"]["AllowedCPUs"] = json!("0-5 94-95");
        assert!(check_fit(&admission, &roster, &holder, &owner, 125).is_err());
        roster["owners"]
            .as_object_mut()
            .unwrap()
            .remove("trace.service");
        roster["owners"]["other.service"] = json!({"systemd":{"AllowedCPUs":"94-95"}});
        assert!(check_fit(&admission, &roster, &holder, &owner, 125).is_err());
        roster["owners"]
            .as_object_mut()
            .unwrap()
            .remove("other.service");
        roster["capacity"]["available_disk_bytes"] = json!(11 + DISK);
        assert!(check_fit(&admission, &roster, &holder, &owner, 125).is_err());
    }
}
