// Guard and root-budget walks see the fresh host directory. Only the producer
// sees it at the path compiled into the original node.
const RETRY_HOST: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v2";
const RETRY_VISIBLE: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v1";

fn producer_root_path<'a>(unit: &str, host: &'a Path) -> Result<&'a Path> {
    if unit != super::EPOCH227_98265248_RETRY_UNIT {
        ensure!(host != Path::new(RETRY_HOST), "foreign unit using retry root");
        return Ok(host);
    }
    ensure!(host.as_os_str() == RETRY_HOST, "retry host root mismatch");
    Ok(Path::new(RETRY_VISIBLE))
}

pub(super) fn retry_worker_root<'a>(group: &str, host: &'a Path) -> Result<&'a Path> {
    let exact = format!("/system.slice/{}", super::EPOCH227_98265248_RETRY_UNIT);
    if group == exact {
        producer_root_path(super::EPOCH227_98265248_RETRY_UNIT, host)?;
        Ok(Path::new("/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v1/scratch/.historical-runtime"))
    } else {
        ensure!(host != Path::new(RETRY_HOST), "foreign retry cgroup");
        Ok(host)
    }
}

fn alias_source(table: &str, host: &MountPin) -> Result<PathBuf> {
    let device = format!("{}:{}", libc::major(host.device), libc::minor(host.device));
    let mut found = None;
    for line in table.lines() {
        let (a, b) = line.split_once(" - ").context("short backing row")?;
        let fields: Vec<_> = a.split_whitespace().collect();
        ensure!(fields.len() >= 6, "short backing fields");
        if fields[0].parse::<u64>()? == host.mount_id {
            ensure!(found.is_none() && fields[2] == device && b.starts_with("ext4 "),
                "wrong backing mount");
            let source = Path::new(fields[3]);
            let mount = Path::new(fields[4]);
            ensure!(source.is_absolute() && mount.is_absolute(), "relative mount");
            let rel = Path::new(RETRY_HOST).strip_prefix(mount)?;
            found = Some(if rel.as_os_str().is_empty() {
                source.to_path_buf()
            } else {
                source.join(rel)
            });
        }
    }
    found.context("missing retry backing")
}

fn check_alias(
    table: &str, source: &Path, producer: &MountPin, output: &MountPin,
) -> Result<()> {
    let device = format!("{}:{}", libc::major(producer.device), libc::minor(producer.device));
    ensure!(
        producer.device == output.device && producer.inode != output.inode
            && producer.mount_id == output.mount_id
            && producer.unique_mount_id == output.unique_mount_id,
        "retry output has a different mount"
    );
    let mut found = false;
    for line in table.lines() {
        let (a, b) = line.split_once(" - ").context("short alias row")?;
        let fields: Vec<_> = a.split_whitespace().collect();
        let backing: Vec<_> = b.split_whitespace().collect();
        ensure!(fields.len() >= 6 && backing.len() == 3, "short alias fields");
        let path = Path::new(fields[4]);
        let mount_id: u64 = fields[0].parse()?;
        let flag = |name| fields[5].split(',').any(|x| x == name);
        if path == Path::new(RETRY_VISIBLE) || mount_id == producer.mount_id {
            ensure!(
                !found && fields[4] == RETRY_VISIBLE && mount_id == producer.mount_id
                    && fields[2] == device && source.as_os_str() == fields[3]
                    && backing[0] == "ext4" && flag("rw") && !flag("ro")
                    && backing[2].split(',').any(|x| x == "rw")
                    && !fields[6..].iter().any(|v| v.starts_with("shared:")),
                "retry alias identity, propagation or access"
            );
            found = true;
        } else if path.starts_with(RETRY_HOST)
            || (fields[2] == device && Path::new(fields[3]).starts_with(source)) {
            ensure!(flag("ro") && !flag("rw"), "secondary writable retry alias");
        }
    }
    ensure!(found, "private retry alias missing");
    Ok(())
}
