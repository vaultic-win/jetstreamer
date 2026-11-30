//! Read-only mount check for the bounded epoch 227 producer's own namespace.
use super::{Unit, active, bound, identity, sample};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use serde_json::json;
use std::{
    fs::{self, File, OpenOptions},
    io::Read,
    os::{
        fd::AsRawFd,
        unix::fs::{MetadataExt, OpenOptionsExt},
    },
    path::{Component, Path, PathBuf},
};

const SCRATCH_BYTES: u64 = 96 << 30;
const SCRATCH_INODES: u64 = 1_048_576;
const HOME: &str = "/home/ubuntu";
// Linux 6.8 statx UAPI flag, absent from the pinned libc bindings.
const STATX_MNT_ID_UNIQUE: u32 = 0x4000;

#[derive(Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct MountPin {
    device: u64,
    inode: u64,
    mount_id: u64,
    unique_mount_id: u64,
    birth: (i64, u32),
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Scope {
    schema: String,
    unit: String,
    invocation_id: String,
    main_pid: u32,
    mount_namespace_inode: u64,
    scratch: MountPin,
    home_output: MountPin,
}

impl Scope {
    fn root(&self) -> Result<PathBuf> {
        let suffix = self
            .unit
            .strip_prefix("horizon-qualify-227-v1625-bounded-resource-")
            .and_then(|s| s.strip_suffix(".service"))
            .context("wrong epoch 227 unit")?;
        ensure!(
            self.schema == "jetstreamer-epoch227-split-layout-check-v1"
                && self.unit.len() <= 255
                && suffix
                    .as_bytes()
                    .first()
                    .is_some_and(u8::is_ascii_alphanumeric)
                && suffix
                    .bytes()
                    .all(|b| b.is_ascii_alphanumeric() || b"-_".contains(&b))
                && identity(&self.invocation_id)
                && (2..=i32::MAX as u32).contains(&self.main_pid)
                && self.mount_namespace_inode != 0
                && self.scratch.inode == 1
                && self.home_output.inode != 0
                && self.scratch.mount_id != 0
                && self.home_output.mount_id != 0
                && self.scratch.mount_id != self.home_output.mount_id
                && self.scratch.unique_mount_id != 0
                && self.home_output.unique_mount_id != 0
                && self.scratch.unique_mount_id != self.home_output.unique_mount_id
                && self.scratch.device != self.home_output.device,
            "invalid epoch 227 producer or split mount bindings"
        );
        Ok(Path::new(HOME)
            .join(".jetstreamer-private")
            .join(format!("bounded-resource-227-v1625-{suffix}")))
    }

    fn bound_unit(&self, unit: &Unit) -> Result<()> {
        bound(unit, &self.invocation_id)?;
        ensure!(
            active(unit)
                && unit.pid == u64::from(self.main_pid)
                && unit.cgroup == format!("/system.slice/{}", self.unit),
            "wrong epoch 227 process or cgroup"
        );
        Ok(())
    }
}

fn under(mut parent: File, relative: &Path) -> Result<File> {
    for part in relative.components() {
        let Component::Normal(part) = part else {
            anyhow::bail!("non-relative directory component")
        };
        parent = OpenOptions::new()
            .read(true)
            .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
            .open(PathBuf::from(format!("/proc/self/fd/{}", parent.as_raw_fd())).join(part))?;
    }
    Ok(parent)
}

fn descriptor_pin(fd: &File) -> Result<MountPin> {
    let st = fd.metadata()?;
    ensure!(
        st.is_dir() && st.uid() == 1000 && st.gid() == 1000 && st.mode() & 0o7777 == 0o700,
        "producer directory custody changed"
    );
    let info = fs::read_to_string(format!("/proc/self/fdinfo/{}", fd.as_raw_fd()))?;
    let mount_id = info
        .lines()
        .find_map(|l| l.strip_prefix("mnt_id:"))
        .context("descriptor mount ID missing")?
        .trim()
        .parse()?;
    // Both the device and the mountinfo ID can be reused immediately on unmount.
    let mask = STATX_MNT_ID_UNIQUE | libc::STATX_BTIME;
    let mut sx = std::mem::MaybeUninit::uninit();
    if unsafe {
        libc::statx(
            fd.as_raw_fd(),
            c"".as_ptr(),
            libc::AT_EMPTY_PATH,
            mask,
            sx.as_mut_ptr(),
        )
    } != 0
    {
        return Err(std::io::Error::last_os_error().into());
    }
    let sx = unsafe { sx.assume_init() };
    ensure!(
        sx.stx_mask & mask == mask && sx.stx_mnt_id != 0,
        "kernel did not return a unique mount ID and directory birth time"
    );
    Ok(MountPin {
        device: st.dev(),
        inode: st.ino(),
        mount_id,
        unique_mount_id: sx.stx_mnt_id,
        birth: (sx.stx_btime.tv_sec, sx.stx_btime.tv_nsec),
    })
}

fn check_mountinfo(table: &str, root: &Path, scratch: &MountPin, output: &MountPin) -> Result<()> {
    let scratch_path = root.join("scratch");
    let output_path = root.join("output");
    let device = |dev| format!("{}:{}", libc::major(dev), libc::minor(dev));
    let scratch_dev = device(scratch.device);
    let output_dev = device(output.device);
    let (mut saw_scratch, mut saw_output) = (false, false);
    for row in table.lines() {
        let (left, right) = row.split_once(" - ").context("incomplete mountinfo row")?;
        let fields: Vec<_> = left.split_whitespace().collect();
        let fs: Vec<_> = right.split_whitespace().collect();
        ensure!(
            fields.len() >= 6 && fs.len() == 3,
            "incomplete mountinfo fields"
        );
        let mount_id: u64 = fields[0].parse()?;
        let path = Path::new(fields[4]);
        let flag = |wanted| fields[5].split(',').any(|v| v == wanted);
        let super_flag = |wanted| fs[2].split(',').any(|v| v == wanted);
        if path.starts_with(&scratch_path) || mount_id == scratch.mount_id {
            ensure!(
                !saw_scratch
                    && path == scratch_path
                    && mount_id == scratch.mount_id
                    && fields[3] == "/"
                    && fields[2] == scratch_dev
                    && fs[0] == "tmpfs"
                    && flag("rw")
                    && !flag("ro")
                    && flag("nodev")
                    && flag("nosuid")
                    && !flag("noexec")
                    && super_flag("rw")
                    && super_flag("noswap"),
                "scratch mount identity, root, options or submounts changed"
            );
            saw_scratch = true;
        }
        if path.starts_with(&output_path) || mount_id == output.mount_id {
            ensure!(
                !saw_output
                    && output_path.starts_with(path)
                    && mount_id == output.mount_id
                    && fields[2] == output_dev
                    && !matches!(fs[0], "tmpfs" | "ramfs")
                    && flag("rw")
                    && !flag("ro")
                    && super_flag("rw"),
                "HOME output mount or submounts changed"
            );
            saw_output = true;
        }
    }
    ensure!(saw_scratch && saw_output, "producer mount binding absent");
    Ok(())
}

fn statvfs(fd: &File) -> Result<libc::statvfs> {
    let mut stats = std::mem::MaybeUninit::uninit();
    if unsafe { libc::fstatvfs(fd.as_raw_fd(), stats.as_mut_ptr()) } != 0 {
        return Err(std::io::Error::last_os_error().into());
    }
    Ok(unsafe { stats.assume_init() })
}

fn inspect(
    proc_dir: &Path,
    root: &Path,
    scope: &Scope,
    bytes: u64,
    inodes: u64,
) -> Result<(u64, u64, u64)> {
    let namespace = File::open(proc_dir.join("ns/mnt"))?;
    ensure!(
        namespace.metadata()?.ino() == scope.mount_namespace_inode,
        "producer mount namespace changed"
    );
    let relative = root.strip_prefix("/")?;
    let producer_root = under(File::open(proc_dir.join("root"))?, relative)?;
    let scratch = under(producer_root.try_clone()?, Path::new("scratch"))?;
    let output = under(producer_root, Path::new("output"))?;
    ensure!(
        descriptor_pin(&scratch)? == scope.scratch && descriptor_pin(&output)? == scope.home_output,
        "producer scratch or HOME output descriptor changed"
    );
    let host_output = under(File::open("/")?, &relative.join("output"))?.metadata()?;
    ensure!(
        host_output.dev() == fs::metadata(HOME)?.dev()
            && (host_output.dev(), host_output.ino())
                == (scope.home_output.device, scope.home_output.inode),
        "producer output does not resolve to the retained HOME directory"
    );
    let mut table = String::new();
    let limit = 4 << 20;
    File::open(proc_dir.join("mountinfo"))?
        .take(limit + 1)
        .read_to_string(&mut table)?;
    ensure!(
        table.len() as u64 <= limit,
        "producer mount table too large"
    );
    check_mountinfo(&table, root, &scope.scratch, &scope.home_output)?;
    let s = statvfs(&scratch)?;
    ensure!(
        s.f_blocks.checked_mul(s.f_frsize) == Some(bytes)
            && s.f_files == inodes
            && s.f_flag & (libc::ST_RDONLY | libc::ST_NOEXEC) == 0
            && s.f_flag & libc::ST_NOSUID != 0
            && s.f_flag & libc::ST_NODEV != 0
            && s.f_bavail <= s.f_blocks
            && s.f_ffree <= inodes,
        "scratch superblock size or inode limit changed"
    );
    let h = statvfs(&output)?;
    ensure!(
        h.f_flag & libc::ST_RDONLY == 0,
        "HOME output descriptor is read-only"
    );
    let home_free = h
        .f_bavail
        .checked_mul(h.f_frsize)
        .context("HOME free-space overflow")?;
    Ok(((s.f_blocks - s.f_bavail) * s.f_frsize, s.f_ffree, home_free))
}

pub(super) fn check(bytes: &[u8], plan_sha: &str, guard_sha: &str) -> Result<()> {
    let scope: Scope = serde_json::from_slice(bytes)?;
    let root = scope.root()?;
    let before = sample(&scope.unit)?;
    scope.bound_unit(&before)?;
    let process = File::open(format!("/proc/{}", scope.main_pid))?;
    let proc_dir = PathBuf::from(format!("/proc/self/fd/{}", process.as_raw_fd()));
    let observe = || -> Result<_> {
        ensure!(
            fs::read_to_string(proc_dir.join("cgroup"))?.trim() == format!("0::{}", before.cgroup),
            "producer escaped bound cgroup"
        );
        inspect(&proc_dir, &root, &scope, SCRATCH_BYTES, SCRATCH_INODES)
    };
    let _ = observe()?;
    let (scratch_used, free_inodes, home_free) = observe()?;
    ensure!(
        sample(&scope.unit)? == before,
        "producer changed during split layout check"
    );
    println!(
        "{}",
        json!({"schema":"jetstreamer-epoch227-split-layout-observation-v1", "unit":scope.unit,
        "producer_invocation_id":scope.invocation_id,"main_pid":scope.main_pid,"mount_namespace_inode":scope.mount_namespace_inode,
        "plan_sha256":plan_sha,"guard_sha256":guard_sha,"scratch":scope.scratch,"home_output":scope.home_output,
        "scratch_bytes":SCRATCH_BYTES,"scratch_used_bytes":scratch_used,"scratch_inodes":SCRATCH_INODES,
        "scratch_free_inodes":free_inodes,"home_available_bytes":home_free,"producer_signaled":false,"replay_launch_authorized":false})
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::{BufRead, BufReader, Write};
    use std::process::{Command, Stdio};

    fn scope() -> Scope {
        Scope {
            schema: "jetstreamer-epoch227-split-layout-check-v1".into(),
            unit: "horizon-qualify-227-v1625-bounded-resource-fixture.service".into(),
            invocation_id: "a".repeat(32),
            main_pid: 123,
            mount_namespace_inode: 21,
            scratch: MountPin {
                device: libc::makedev(0, 88),
                inode: 1,
                mount_id: 82,
                unique_mount_id: 10082,
                birth: (1, 0),
            },
            home_output: MountPin {
                device: libc::makedev(259, 1),
                inode: 111,
                mount_id: 23,
                unique_mount_id: 10023,
                birth: (2, 0),
            },
        }
    }

    #[test]
    fn only_the_bound_producer_and_its_private_paths_match() {
        let mut s = scope();
        assert_eq!(
            s.root().unwrap(),
            Path::new(HOME).join(".jetstreamer-private/bounded-resource-227-v1625-fixture")
        );
        let mut u = Unit {
            load_state: "loaded".into(),
            invocation_id: s.invocation_id.clone(),
            active: "active".into(),
            sub: "running".into(),
            result: "success".into(),
            restarts: 0,
            restart_policy: "no".into(),
            kill_mode: "control-group".into(),
            delegated: false,
            cgroup: format!("/system.slice/{}", s.unit),
            pid: u64::from(s.main_pid),
        };
        s.bound_unit(&u).unwrap();
        u.pid += 1;
        assert!(s.bound_unit(&u).is_err());
        u.pid -= 1;
        u.invocation_id = "b".repeat(32);
        assert!(s.bound_unit(&u).is_err());
        u.invocation_id = s.invocation_id.clone();
        u.cgroup = "/system.slice/foreign.service".into();
        assert!(s.bound_unit(&u).is_err());
        s.unit = s.unit.replace("fixture", "../fixture");
        assert!(s.root().is_err());
        let mut s = scope();
        s.scratch.device = s.home_output.device;
        assert!(s.root().is_err());
    }

    #[test]
    fn scratch_and_home_use_distinct_bound_mounts() {
        let s = scope();
        let root = s.root().unwrap();
        let table = format!(
            "23 1 259:1 / {} rw - ext4 /dev/root rw\n82 23 0:88 / {}/scratch rw,nosuid,nodev - tmpfs fixture rw,noswap",
            root.display(),
            root.display()
        );
        let check = |v: &str| check_mountinfo(v, &root, &s.scratch, &s.home_output);
        check(&table).unwrap();
        for bad in [
            table.replace("rw,nosuid,nodev", "rw,nosuid,nodev,noexec"),
            table.replace("rw,nosuid", "ro,nosuid"),
            table.replace(",nodev", ""),
            table.replace(",nosuid", ""),
            table.replace(",noswap", ""),
            table.replace("0:88 /", "0:88 /slice"),
            table.replace("0:88", "0:89"),
            table.replace("82 23", "83 23"),
            table.replace("23 1 259:1", "24 1 259:1"),
            table.replace("rw - ext4", "ro - ext4"),
            table.replace("ext4 /dev/root", "tmpfs tmpfs"),
            format!(
                "{table}\n26 23 259:1 / {}/output/archive.jet rw - ext4 /dev/root rw",
                root.display()
            ),
            format!(
                "{table}\n26 82 0:88 / {}/scratch/overmount rw - tmpfs fixture rw,noswap",
                root.display()
            ),
            format!("{table}\n{table}"),
        ] {
            assert!(check(&bad).is_err(), "accepted {bad}");
        }
    }

    #[test]
    #[ignore = "creates a 1 MiB tmpfs inside a short-lived private mount namespace; requires root"]
    fn producer_namespace_descriptor_and_replacement_fixture() -> Result<()> {
        let temp = tempfile::Builder::new()
            .prefix("epoch227-mount-fixture-")
            .tempdir_in(Path::new(HOME).join(".jetstreamer-private"))?;
        let root = temp.path();
        let scratch = root.join("scratch");
        let output = root.join("output");
        fs::create_dir(&scratch)?;
        fs::create_dir(&output)?;
        std::os::unix::fs::chown(&output, Some(1000), Some(1000))?;
        use std::os::unix::fs::PermissionsExt;
        fs::set_permissions(&output, fs::Permissions::from_mode(0o700))?;
        let script = r#"
            mount_scratch() {
                mount -t tmpfs -o size=1M,nr_inodes=128,uid=1000,gid=1000,mode=0700,exec,noswap,nodev,nosuid tmpfs "$1"
            }
            mount_scratch "$1"
            echo ready
            read -r command || exit 0
            test "$command" = replace
            umount "$1"
            mount_scratch "$1"
            echo replaced
            read -r command || exit 0
        "#;
        let mut child = Command::new("unshare")
            .args([
                "--mount",
                "--propagation",
                "private",
                "--",
                "timeout",
                "15s",
                "sh",
                "-ceu",
                script,
                "fixture",
            ])
            .arg(&scratch)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()?;
        let mut ready = BufReader::new(child.stdout.take().context("fixture stdout")?).lines();
        ensure!(
            ready.next().transpose()?.as_deref() == Some("ready"),
            "fixture mount failed"
        );
        let process = File::open(format!("/proc/{}", child.id()))?;
        let proc_dir = PathBuf::from(format!("/proc/self/fd/{}", process.as_raw_fd()));
        let ns = fs::metadata(proc_dir.join("ns/mnt"))?.ino();
        ensure!(
            ns != fs::metadata("/proc/self/ns/mnt")?.ino(),
            "fixture did not isolate its mount namespace"
        );
        let producer = under(File::open(proc_dir.join("root"))?, root.strip_prefix("/")?)?;
        let mut s = scope();
        s.scratch = descriptor_pin(&under(producer.try_clone()?, Path::new("scratch"))?)?;
        s.home_output = descriptor_pin(&under(producer, Path::new("output"))?)?;
        s.mount_namespace_inode = ns;
        ensure!(
            fs::metadata(&scratch)?.dev() == s.home_output.device,
            "fixture mount escaped to the host"
        );
        let (used, free, home) = inspect(&proc_dir, root, &s, 1 << 20, 128)?;
        assert!(used <= 4096 && (1..=128).contains(&free) && home > 0);
        assert!(inspect(&proc_dir, root, &s, SCRATCH_BYTES, SCRATCH_INODES).is_err());
        assert!(inspect(&proc_dir, root, &s, 1 << 20, 127).is_err());
        s.home_output.inode += 1;
        assert!(inspect(&proc_dir, root, &s, 1 << 20, 128).is_err());
        s.home_output.inode -= 1;
        s.mount_namespace_inode += 1;
        assert!(inspect(&proc_dir, root, &s, 1 << 20, 128).is_err());
        s.mount_namespace_inode = ns;
        writeln!(child.stdin.as_mut().context("fixture stdin")?, "replace")?;
        ensure!(
            ready.next().transpose()?.as_deref() == Some("replaced"),
            "fixture replacement failed"
        );
        let after = descriptor_pin(&under(
            File::open(proc_dir.join("root"))?,
            scratch.strip_prefix("/")?,
        )?)?;
        assert_ne!(after.unique_mount_id, s.scratch.unique_mount_id);
        eprintln!(
            "private fixture scratch mount before={:?} after={:?}",
            s.scratch, after
        );
        let error = inspect(&proc_dir, root, &s, 1 << 20, 128).unwrap_err();
        assert!(error.to_string().contains("descriptor changed"));
        drop(child.stdin.take());
        ensure!(child.wait()?.success(), "fixture process failed");
        Ok(())
    }
}
