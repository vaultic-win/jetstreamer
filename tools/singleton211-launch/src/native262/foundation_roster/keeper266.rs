//! Retain the exact protected capacity of the local epoch 266 predecessor keeper.
use super::*;

pub(super) const UNIT: &str = "foundation-266-115063169-ram-keeper-v1.service";
pub(super) const CPUS: &str = "58";
pub(super) const EXCLUSIVE: &str = "58,122";
pub(super) const DISK: u64 = 128 << 20;
const MEMORY: u64 = 36 << 30;
const MOUNT_BYTES: u64 = 34 << 30;
const ROOT: &str = "/var/lib/jetstreamer/horizon266-115063169-keeper-v1";
const MOUNT: &str = "/run/jetstreamer266keeper";
const SCRIPT: &str = "/var/lib/jetstreamer/horizon266-115063169-keeper-v1/keeper.py";
const SCRIPT_SHA: &str = "fe5b5ba8124a7956031faa21fa66f6dbb009812cf7525cff731251621650e7bc";
const SCOPE_SHA: &str = "50dcf66e1defe768e6481d814494877ab8a98a5d81516439e6584b4384d0078d";

fn matches_mount(mountinfo: &str) -> bool {
    mountinfo.lines().any(|line| {
        let Some((left, right)) = line.split_once(" - ") else {
            return false;
        };
        let mut fields = left.split_whitespace().skip(4);
        if fields.next() != Some(MOUNT) {
            return false;
        }
        let Some(flags) = fields.next() else {
            return false;
        };
        let mut filesystem = right.split_whitespace();
        filesystem.next() == Some("tmpfs")
            && filesystem.next() == Some("horizon266-115063169-keeper")
            && filesystem
                .next()
                .is_some_and(|options| options.split(',').any(|flag| flag == "noswap"))
            && ["nosuid", "nodev", "noexec"]
                .into_iter()
                .all(|expected| flags.split(',').any(|flag| flag == expected))
    })
}

fn mount_matches_process(process: &Path) -> Result<()> {
    let path = Path::new(MOUNT);
    let host = fs::symlink_metadata(path)?;
    let view = fs::metadata(process.join("root").join(&MOUNT[1..]))?;
    let mount_path = std::ffi::CString::new(MOUNT)?;
    let mut stat = std::mem::MaybeUninit::<libc::statvfs>::uninit();
    // statvfs initializes the structure on a successful return.
    ensure!(
        unsafe { libc::statvfs(mount_path.as_ptr(), stat.as_mut_ptr()) } == 0,
        "measure epoch 266 keeper tmpfs"
    );
    let stat = unsafe { stat.assume_init() };
    ensure!(
        host.is_dir()
            && host.uid() == 0
            && host.gid() == 1000
            && host.mode() & 0o7777 == 0o750
            && (host.dev(), host.ino()) == (view.dev(), view.ino())
            && (stat.f_blocks as u64).checked_mul(stat.f_frsize as u64) == Some(MOUNT_BYTES)
            && matches_mount(&fs::read_to_string("/proc/self/mountinfo")?)
            && matches_mount(&fs::read_to_string(process.join("mountinfo"))?),
        "epoch 266 keeper does not hold the exact protected no-swap tmpfs"
    );
    Ok(())
}

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let root = Path::new(ROOT);
    let path = root.join("copy-release.json");
    trusted_parents(&path)?;
    let launch = Bound::new(&path, hash(&path)?);
    let release = launch.sealed()?;
    let admission = binding(&release["admission"])?;
    let terms = admission.sealed()?;
    let script = Bound::new(SCRIPT, SCRIPT_SHA);
    let scope = Bound::new(root.join("scope.json"), SCOPE_SHA);
    script.artifact()?;
    scope.sealed()?;
    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let invocation = text(&release, "invocation_id")?;
    let memory = live::finite_owner(&owner, UNIT, invocation, MEMORY)?;
    let pid: u64 = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let python = Path::new("/usr/bin/python3");
    let command = ["/usr/bin/python3", "-IB", SCRIPT, "copy"].join("\0") + "\0";
    ensure!(
        release["schema"] == "foundation-epoch266-keeper-copy-release-v1"
            && release["pid"] == pid
            && release["publication_authorized"] == false
            && admission.path == root.join("admission.json")
            && terms["schema"] == "foundation-epoch266-keeper-admission-v1"
            && terms["scope"] == json!(scope)
            && terms["keeper"] == json!(script)
            && terms["copy_authorized"] == true
            && terms["publication_authorized"] == false
            && owner["AllowedCPUs"] == CPUS
            && fs::read_link(proc.join("exe"))? == python.canonicalize()?
            && metadata_identity(&fs::metadata(proc.join("exe"))?)
                == identity(&python.canonicalize()?)?
            && fs::read(proc.join("cmdline"))? == command.as_bytes(),
        "epoch 266 keeper does not match its exact admission and PID 1 invocation"
    );
    mount_matches_process(&proc)?;
    ensure!(
        process_ticks(pid)? == ticks,
        "epoch 266 keeper process changed"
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
    fn keeper_mount_accepts_both_copy_and_readonly_states() {
        let mount = "17 1 0:57 / /run/jetstreamer266keeper rw,nosuid,nodev,noexec - tmpfs horizon266-115063169-keeper rw,size=35651584k,noswap";
        assert!(matches_mount(mount));
        assert!(matches_mount(&mount.replace("rw", "ro")));
        for foreign in [
            mount.replace(",noswap", ""),
            mount.replace(",noexec", ""),
            mount.replace("horizon266-115063169-keeper", "tmpfs"),
            mount.replace("/run/jetstreamer266keeper", "/run/elsewhere"),
        ] {
            assert!(!matches_mount(&foreign));
        }
    }
}
