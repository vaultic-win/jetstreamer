//! Classify failed replay scratch by descriptor identity. See README for custody and disposition.
use anyhow::{Context, Result, bail, ensure};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeMap,
    ffi::CString,
    fs::{self, File},
    io::{self, Read},
    os::{
        fd::{AsRawFd, FromRawFd},
        unix::{ffi::OsStrExt, fs::MetadataExt},
    },
    path::{Path, PathBuf},
};
mod consumers;
mod evidence;
mod retire;

const RUN: &str = "/home/ubuntu/.jetstreamer-private/qualification-230-99689371-retained-v1";
const STATE: &str = "/var/lib/jetstreamer/horizon230-99689371-retained-disk-dec12-v1";
const PARENT: &str = "scratch/.historical-runtime/jetstreamer-historical-parent-ty268r";
const WORK: &str = "jetstreamer-historical-v1.6.20-XMazJ8";
const IID: &str = "1d77cf51874f4131bfee8d78491abc84";
const DEVICE: u64 = 66305;
const UNIT: &str = "horizon-qualify-230-99689371-retained-disk-v1.service";
const GUARD: &str = "horizon-230-99689371-retained-disk-protective-v1.service";
const TIMER: &str = "horizon-230-99689371-retained-disk-protective-v1.timer";
const WATCHER: &str = "epoch230-99689371-retained-disk-terminal-v1.service";
const TARGETS: [(&str, u64, u32); 5] = [
    ("accounts-state/0", 58204261, 0o700),
    ("accounts-state/1", 58204264, 0o700),
    ("accounts-state/2", 58204265, 0o700),
    ("accounts-state/3", 58204267, 0o700),
    ("unpacked/accounts", 57709246, 0o755),
];
const OUT: &str = "/var/lib/jetstreamer/horizon230-99689371-original-failed-scratch-dec12-v1";
const CYCLE: &str = "/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock";
const LOCAL: &str = "/home/ubuntu/.jetstreamer-private/r2-receipts/local-mutation.lock";

#[repr(C)]
struct OpenHow {
    flags: u64,
    mode: u64,
    resolve: u64,
}
// From scripts/horizon_epoch145_guarded_export_20261121_v1/stable.rs.
fn beneath(base: &File, path: &Path, flags: i32, no_xdev: bool) -> io::Result<File> {
    let name = CString::new(path.as_os_str().as_bytes())?;
    let how = OpenHow {
        flags: (flags | libc::O_CLOEXEC) as u64,
        mode: 0,
        resolve: 0x08 | 0x04 | u64::from(no_xdev),
    };
    let fd = unsafe {
        libc::syscall(
            libc::SYS_openat2,
            base.as_raw_fd(),
            name.as_ptr(),
            &how,
            std::mem::size_of::<OpenHow>(),
        )
    };
    if fd < 0 {
        return Err(io::Error::last_os_error());
    }
    Ok(unsafe { File::from_raw_fd(fd as i32) })
}
fn absolute(path: &Path, flags: i32) -> Result<File> {
    let root = File::open("/")?;
    Ok(beneath(&root, path.strip_prefix("/")?, flags, false)
        .with_context(|| format!("open {}", path.display()))?)
}
fn procfd(f: &File) -> PathBuf {
    format!("/proc/self/fd/{}", f.as_raw_fd()).into()
}
fn lock(p: &str) -> Result<File> {
    let f = absolute(Path::new(p), libc::O_RDONLY)?;
    ensure!(
        f.metadata()?.is_file() && f.metadata()?.nlink() == 1,
        "invalid lock {p}"
    );
    ensure!(
        unsafe { libc::flock(f.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) } == 0,
        "coordination lock busy {p}"
    );
    Ok(f)
}
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
struct Stamp {
    dev: u64,
    ino: u64,
    mode: u32,
    uid: u32,
    gid: u32,
    links: u64,
    size: u64,
    blocks: u64,
    mtime: (i64, i64),
    ctime: (i64, i64),
}
impl Stamp {
    fn from(m: &fs::Metadata) -> Self {
        Self {
            dev: m.dev(),
            ino: m.ino(),
            mode: m.mode(),
            uid: m.uid(),
            gid: m.gid(),
            links: m.nlink(),
            size: m.len(),
            blocks: m.blocks(),
            mtime: (m.mtime(), m.mtime_nsec()),
            ctime: (m.ctime(), m.ctime_nsec()),
        }
    }
    fn of(f: &File) -> Result<Self> {
        Ok(Self::from(&f.metadata()?))
    }
    fn after_move(&self, original: &Self) -> bool {
        let mut copy = self.clone();
        copy.ctime = original.ctime;
        copy == *original
    }
    fn regular(&self) -> bool {
        self.mode & libc::S_IFMT == libc::S_IFREG
    }
}
#[derive(Debug, Serialize, Deserialize, PartialEq, Eq)]
struct Ledger {
    schema: String,
    scope: String,
    iid: String,
    run_inode: u64,
    work_inode: u64,
    target: Stamp,
    files: BTreeMap<String, Stamp>,
    allocated_leaf_bytes: u64,
}
fn target(i: usize) -> Result<(File, File, File)> {
    let run = absolute(Path::new(RUN), libc::O_DIRECTORY)?;
    let anchor = |f: &File, ino: u64| -> Result<()> {
        let m = f.metadata()?;
        ensure!(
            m.dev() == DEVICE
                && m.ino() == ino
                && m.uid() == 1000
                && m.gid() == 1000
                && m.mode() & 0o7777 == 0o700,
            "original ancestor identity changed"
        );
        Ok(())
    };
    anchor(&run, 57709206)?;
    for (p, ino) in [
        ("scratch", 57709211),
        ("scratch/.historical-runtime", 57709238),
        (PARENT, 57709239),
    ] {
        anchor(&beneath(&run, Path::new(p), libc::O_DIRECTORY, true)?, ino)?;
    }
    let work = beneath(&run, &Path::new(PARENT).join(WORK), libc::O_DIRECTORY, true)?;
    anchor(&work, 57709242)?;
    let (rel, ino, mode) = TARGETS[i];
    let dir = beneath(&work, Path::new(rel), libc::O_DIRECTORY, true)?;
    let m = dir.metadata()?;
    ensure!(
        m.is_dir()
            && m.dev() == DEVICE
            && m.ino() == ino
            && m.mode() & 0o7777 == mode
            && m.uid() == 1000
            && m.gid() == 1000,
        "wrong target {rel}"
    );
    Ok((run, work, dir))
}
fn member(name: &str, unpacked: bool) -> bool {
    let number = |s: &str| s.parse::<u64>().ok().filter(|n| n.to_string() == s);
    name.split_once('.').is_some_and(|(s, i)| {
        number(s).is_some_and(|n| n <= if unpacked { 99665644 } else { 99689371 })
            && number(i).is_some()
    })
}
fn eligible(name: &str, id: &Stamp, unpacked: bool) -> Result<()> {
    ensure!(
        member(name, unpacked)
            && id.regular()
            && id.dev == DEVICE
            && id.links == 1
            && id.uid == 1000
            && id.gid == 1000
            && id.mode & 0o7022 == 0,
        "unqualified member {name}"
    );
    Ok(())
}
fn classify(i: usize) -> Result<Ledger> {
    let (run, work, dir) = target(i)?;
    let before = Stamp::of(&dir)?;
    let mut files = BTreeMap::new();
    let mut sum = 0u64;
    let mut inodes = std::collections::HashSet::new();
    for e in fs::read_dir(procfd(&dir))? {
        let name = e?
            .file_name()
            .into_string()
            .map_err(|_| anyhow::anyhow!("non-UTF8 leaf"))?;
        ensure!(
            files.len() < 1_000_000 && member(&name, i == 4),
            "unexpected leaf or oversized target {name}"
        );
        let f = beneath(&dir, Path::new(&name), libc::O_PATH, true)?;
        let id = Stamp::of(&f)?;
        eligible(&name, &id, i == 4)?;
        ensure!(inodes.insert(id.ino), "duplicate inode");
        sum = sum
            .checked_add(id.blocks.checked_mul(512).context("block overflow")?)
            .context("sum overflow")?;
        ensure!(files.insert(name, id).is_none(), "duplicate entry");
    }
    ensure!(
        Stamp::of(&dir)? == before && Stamp::of(&target(i)?.2)? == before,
        "target changed during classification"
    );
    ensure!(!files.is_empty(), "empty candidate");
    Ok(Ledger {
        schema: "foundation-230-original-failed-scratch-ledger-v1".into(),
        scope: TARGETS[i].0.into(),
        iid: IID.into(),
        run_inode: run.metadata()?.ino(),
        work_inode: work.metadata()?.ino(),
        target: before,
        files,
        allocated_leaf_bytes: sum,
    })
}
fn main() -> Result<()> {
    let args = std::env::args().skip(1).collect::<Vec<_>>();
    let (verb, scope, extra) = match args.as_slice() {
        [v, s, rest @ ..] => (v.as_str(), s.as_str(), rest),
        _ => bail!("expected classify|check|retire SCOPE ...; see README"),
    };
    let i = TARGETS
        .iter()
        .position(|t| t.0 == scope)
        .context("not an approved original-generation scope")?;
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "root qualification required"
    );
    let _cycle = lock(CYCLE)?;
    let _local = lock(LOCAL)?;
    evidence::failed()?;
    match (verb, extra) {
        ("classify", []) => {
            let l = classify(i)?;
            println!(
                "{}",
                json!({"scope":scope,"candidate_files":l.files.len(),"leaf_allocated_bytes":l.allocated_leaf_bytes,"directory_blocks":l.target.blocks,"ledger_sha256":format!("{:x}",Sha256::digest(serde_json::to_vec(&l)?)),"disposition_authorized":false})
            );
        }
        ("check", [review]) => retire::check(i, review)?,
        ("retire", [review, ledger]) => retire::apply(i, review, ledger)?,
        _ => bail!("invalid mode or arguments"),
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn numeric_generation_bounds() {
        for s in [
            "",
            "1",
            "1.2.3",
            "../1.2",
            "1/2.3",
            "+1.1",
            "01.3",
            "1.02",
            "99689372.1",
            "18446744073709551616.2",
        ] {
            assert!(!member(s, false), "{s}")
        }
        assert!(member("0.0", true));
        assert!(member("99689371.100", false));
        assert!(!member("99689371.100", true));
    }
    #[test]
    fn custody_and_post_rename_fields() {
        let d = tempfile::tempdir().unwrap();
        let file = File::create(d.path().join("file")).unwrap();
        let mut a = Stamp::of(&file).unwrap();
        a.dev = DEVICE;
        a.uid = 1000;
        a.gid = 1000;
        a.mode = 0o100600;
        assert!(eligible("1.1", &a, false).is_ok());
        for edit in [0, 1, 2, 3, 4] {
            let mut b = a.clone();
            match edit {
                0 => b.links = 2,
                1 => b.mode = 0o120777,
                2 => b.dev = 1,
                3 => b.uid = 0,
                _ => b.mode = 0o100666,
            };
            assert!(eligible("1.1", &b, false).is_err());
        }
        let mut b = a.clone();
        b.ctime.0 += 1;
        assert!(b.after_move(&a));
        b.ino += 1;
        assert!(!b.after_move(&a));
    }
}
