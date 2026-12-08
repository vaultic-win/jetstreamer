//! Book the long retained-prefix verification alongside its live tmpfs holder.
use super::{holding296_prefix_poh as holder, *};

pub(super) const UNIT: &str = "foundation-296-retained-prefix-selection-v3.service";
pub(super) const CPUS: &str = "30-31";
pub(super) const EXCLUSIVE: &str = "30-31,94-95";
pub(super) const DISK: u64 = 64 << 20;
const MEMORY: u64 = 8 << 30;
const RUNTIME_SECONDS: u64 = 9_000;
const LIMIT: u64 = 8 << 20;
const STATE: &str = "/var/lib/jetstreamer/horizon296-retained-prefix-selection-v3";
const CATALOG: (&str, &str) = (
    "/var/lib/jetstreamer/horizon296-assembly-sources-v1/source-segments.json",
    "d852437940cf8755f080ef4cc6750e0eb41d77910bb35e38e87adf736b235817",
);
const SEAM: (&str, &str) = (
    "/var/lib/jetstreamer/horizon296-assembly-sources-v1/v4-first-seam.json",
    "622db064bd958ef75106c98f483b040a461c1ebf1b94fc74acf53d491b5d7fc4",
);
const CLEAR_SHA: &str = "a9b0e1361ee33a8dcef7fc11d5a1f25f2ee810c6790ebedc423d0e3e4a875bc5";
const CLEAR_BYTES: u64 = 113_854_038_222;

fn stamp(metadata: &fs::Metadata) -> Value {
    let mtime_ns = i128::from(metadata.mtime()) * 1_000_000_000 + i128::from(metadata.mtime_nsec());
    let ctime_ns = i128::from(metadata.ctime()) * 1_000_000_000 + i128::from(metadata.ctime_nsec());
    json!({
        "device": metadata.dev(), "inode": metadata.ino(), "length": metadata.len(),
        "uid": metadata.uid(), "gid": metadata.gid(), "mode": metadata.mode() & 0o7777,
        "links": metadata.nlink(), "mtime_ns": mtime_ns, "ctime_ns": ctime_ns,
    })
}

fn sealed_at(path: &Path) -> Result<Bound> {
    trusted_parents(path)?;
    Ok(Bound::new(path, hash(path)?))
}

pub(super) fn active(
    n: &mut Native,
    holder: &AuxiliaryOwner,
) -> Result<(AuxiliaryOwner, Option<Value>)> {
    let state = Path::new(STATE);
    let launch = sealed_at(&state.join("launch.json"))?;
    let record = launch.sealed()?;
    let admission = binding(&record["admission"])?;
    let fit = admission.sealed()?;
    let image = binding(&fit["image"])?;
    image.artifact()?;
    let restored = binding(&fit["restored"])?;
    let restore = restored.sealed()?;
    let holder_record = holder.launch.sealed()?;
    let mount = binding(&fit["mount"])?;
    let mount_record = mount.sealed()?;
    let catalog = Bound::new(CATALOG.0, CATALOG.1);
    let source = catalog.sealed()?;
    let seam = Bound::new(SEAM.0, SEAM.1);
    let first_seam = seam.sealed()?;
    let holder_iid = text(&holder.owner, "InvocationID")?;
    let owner = n.show_fields(
        UNIT,
        &format!("{OWNER_FIELDS},LimitFSIZE,RuntimeMaxUSec,Type"),
    )?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, iid, MEMORY)?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let exe = process.join("exe");
    let argv = [
        image.path.to_str().context("selector image path")?,
        "verify-restored-prefix",
    ];
    let expected = argv.join("\0") + "\0";
    let host_path =
        Path::new(text(&mount_record, "host_view")?).join("epoch-296-retained-prefix.jet");
    let metadata = host_path.symlink_metadata()?;
    let source_stamp = stamp(&metadata);

    ensure!(
        admission.path == state.join("admission.json")
            && image.path == state.join("output/verify-virtual-inputs")
            && restored.path == Path::new(holder::RETRY_RESTORE_ROOT).join("restored.json")
            && mount.path == Path::new(holder::RETRY_RESTORE_ROOT).join("mount.json")
            && holder.owner["Id"] == holder::RETRY_RESTORE_UNIT
            && fit["schema"] == "foundation-epoch296-long-prefix-selection-admission-v1"
            && fit["unit"] == UNIT
            && fit["holder"] == json!(holder.launch)
            && fit["holder_invocation"] == holder_iid
            && fit["catalog"] == json!(catalog)
            && fit["seam"] == json!(seam)
            && fit["cpus"] == CPUS
            && fit["ram_bytes"] == MEMORY
            && fit["disk_bytes"] == DISK
            && fit["runtime_seconds"] == RUNTIME_SECONDS
            && fit["publication_authorized"] == false
            && first_seam["selection"] == json!(catalog)
            && holder_record["mount_witness"] == json!(mount)
            && restore["schema"] == "foundation-epoch296-prefix-restore-completion-v1"
            && restore["invocation_id"] == holder_iid
            && restore["plan"] == holder_record["plan"]
            && restore["admission"] == holder_record["admission"]
            && restore["custody"] == source["prefix"]["custody"]
            && restore["authenticated_ciphertext_and_plaintext_verified"] == true
            && restore["independent_local_reread_verified"] == true
            && restore["full_poh_verified"] == true
            && restore["plaintext_copies"] == 1
            && restore["ciphertext_staged"] == false
            && restore["publication_authorized"] == false
            && restore["archive"]["host_view"] == json!(host_path)
            && restore["archive"]["identity"] == source_stamp
            && restore["archive"]["length"] == CLEAR_BYTES
            && restore["archive"]["sha256"] == CLEAR_SHA
            && metadata.is_file()
            && metadata.len() == CLEAR_BYTES
            && metadata.dev() == num(&mount_record, "device")?
            && metadata.uid() == 0
            && metadata.gid() == 0
            && metadata.nlink() == 1
            && metadata.mode() & 0o7777 == 0o400
            && owner["AllowedCPUs"] == CPUS
            && owner["Type"] == "exec"
            && owner["RuntimeMaxUSec"] == "2h 30min"
            && owner["LimitFSIZE"] == LIMIT.to_string()
            && record["schema"] == "foundation-epoch296-long-prefix-selection-launch-v1"
            && record["publication_authorized"] == false
            && record["process_start_ticks"] == ticks
            && [
                "Id",
                "InvocationID",
                "MainPID",
                "ControlGroup",
                "AllowedCPUs",
                "MemoryMax",
                "MemorySwapMax"
            ]
            .into_iter()
            .all(|key| owner[key] == record["owner"][key])
            && fs::read_link(&exe)? == image.path
            && metadata_identity(&fs::metadata(&exe)?) == identity(&image.path)?
            && fs::read(process.join("cmdline"))? == expected.as_bytes(),
        "epoch 296 long selector changed its holder, source, executable, or resource scope"
    );

    let opened_path = state.join("opened.json");
    let progress = if opened_path.try_exists()? {
        let opened = sealed_at(&opened_path)?;
        let open = opened.sealed()?;
        let fd = num(&open, "source_fd")?;
        let fd_path = process.join("fd").join(fd.to_string());
        let fd_info = fs::read_to_string(process.join("fdinfo").join(fd.to_string()))?;
        let flags = proc_value(&fd_info, "flags:")?;
        let io = fs::read_to_string(process.join("io"))?;
        let process_rchar = proc_value(&io, "rchar:")?.parse::<u64>()?;
        let read_at_open = num(&open, "process_rchar_at_open")?;
        let opened_at = num(&open, "opened_unix_seconds")?;
        let sampled_at = now()?;
        ensure!(
            open["schema"] == "foundation-epoch296-long-prefix-selection-open-v1"
                && open["launch"] == json!(launch)
                && open["restored"] == json!(restored)
                && open["holder_invocation"] == holder_iid
                && open["verification_invocation"] == iid
                && open["object_identity"] == source_stamp
                && open["publication_authorized"] == false
                && read_at_open <= process_rchar
                && opened_at <= sampled_at
                && fd > 2
                && i32::from_str_radix(flags, 8)? & libc::O_ACCMODE == libc::O_RDONLY
                && stamp(&fd_path.metadata()?) == source_stamp,
            "epoch 296 long selector does not hold the pinned read-only descriptor"
        );
        Some(json!({
            "invocation_id": iid, "holder_invocation_id": holder_iid, "pid": pid,
            "process_start_ticks": ticks, "launch": launch, "opened": opened,
            "process_rchar": process_rchar, "process_rchar_at_open": read_at_open,
            "opened_unix_seconds": opened_at, "sampled_unix_seconds": sampled_at,
            "counter_tracks_reads_across_passes": true, "publication_authorized": false,
        }))
    } else {
        None
    };
    ensure!(
        process_ticks(pid)? == ticks && stamp(&host_path.symlink_metadata()?) == source_stamp,
        "epoch 296 selector or held source changed during sampling"
    );
    Ok((
        AuxiliaryOwner {
            launch,
            owner,
            memory,
            ticks,
        },
        progress,
    ))
}

fn proc_value<'a>(body: &'a str, field: &str) -> Result<&'a str> {
    body.lines()
        .find_map(|line| line.strip_prefix(field))
        .map(str::trim)
        .context("expected process counter or descriptor field")
}
