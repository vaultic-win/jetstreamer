//! Exact E253 terminal collection. The producer, publisher and current reader
//! are separate programs. This binary never opens the archive for reading.
mod custody;
mod handoff;
mod manager;
mod native;
#[cfg(test)]
mod tests;

use anyhow::{Context, Result, bail, ensure};
use base64::{Engine, engine::general_purpose::STANDARD};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    ffi::CString,
    fs::{self, File, Metadata},
    io::{ErrorKind, Read},
    os::{
        fd::{AsRawFd, FromRawFd},
        unix::fs::MetadataExt,
    },
    path::Path,
};

const PRODUCER: &str = "horizon-qualify-253-singleton-v1.service";
const IID: &str = "00e28e2e5b2448018371d93079d949c9";
const PID: u64 = 143_455;
const BOOT: &str = "6d947943ee2d44eaa0b5bf86f46c9f1f";
const BOOT_UUID: &str = "6d947943-ee2d-44ea-a0b5-bf86f46c9f1f";
const TIMER: &str = "horizon-253-singleton-protective-v1.timer";
const TIMER_IID: &str = "7aa6999a69fc4eaaae43ab687ae9437a";
const GUARD: &str = "horizon-253-singleton-protective-v1.service";
const NODE: &str = "/var/lib/jetstreamer/horizon252-regional-node-v268/jetstreamer-node";
const ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-253-singleton-v1";
const OUTPUT: &str = "/home/ubuntu/.jetstreamer-private/qualification-253-singleton-v1/output";
const FINGERPRINT: &str = "7ce2b88baf51e71773090e4616401ac9c64c678570ee8aede7e617c0401814a3";
const BOOTSTRAP: u64 = 109_294_896;
const BOOTSTRAP_HASH: &str = "CVotk65WwvXrTNwtEwifysnmTKU5SR4rkvnPvKyq8fNQ";
const CHECKPOINT: u64 = 109_727_021;
const CHECKPOINT_HASH: &str = "7EGrk6PbFbfESkcdSVbkMAjKBjKDStxL6EeQsTv2icQo";
const EPOCH_START: u64 = 109_296_000;
const EPOCH_END: u64 = 109_727_999;

fn sha256(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn digest(s: &str) -> bool {
    s.len() == 64
        && s.bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
        && s.bytes().any(|b| b != b'0')
}

fn text<'a>(doc: &'a Value, key: &str) -> Result<&'a str> {
    doc[key]
        .as_str()
        .filter(|s| !s.is_empty())
        .with_context(|| format!("invalid {key}"))
}

fn identity(meta: &Metadata) -> Value {
    json!({
        "device": meta.dev(), "inode": meta.ino(), "length": meta.len(),
        "mode": meta.mode(), "uid": meta.uid(), "gid": meta.gid(), "link_count": meta.nlink(),
        "modified_seconds": meta.mtime(), "modified_nanoseconds": meta.mtime_nsec(),
        "changed_seconds": meta.ctime(), "changed_nanoseconds": meta.ctime_nsec()
    })
}

// Every argument is a compiled absolute path or derived from verified numeric
// identifiers. Refuse symlinks in any component, including on the final restat.
fn open_bound(path: &Path, flags: i32) -> Result<File> {
    ensure!(path.is_absolute(), "nonabsolute path");
    let name = CString::new(path.as_os_str().as_encoded_bytes())?;
    // SAFETY: all-zero open_how is the Linux empty options structure.
    let mut how: libc::open_how = unsafe { std::mem::zeroed() };
    how.flags = (flags | libc::O_CLOEXEC) as u64;
    how.resolve = libc::RESOLVE_NO_SYMLINKS | libc::RESOLVE_NO_MAGICLINKS;
    // SAFETY: name and how are valid for this syscall. A nonnegative return
    // creates a new fd which is transferred exactly once into File.
    let fd = unsafe {
        libc::syscall(
            libc::SYS_openat2,
            libc::AT_FDCWD,
            name.as_ptr(),
            &how,
            std::mem::size_of::<libc::open_how>(),
        )
    };
    if fd < 0 {
        return Err(std::io::Error::last_os_error())
            .with_context(|| format!("open {}", path.display()));
    }
    Ok(unsafe { File::from_raw_fd(fd as i32) })
}

fn restat(path: &Path, expected: &Value) -> Result<()> {
    ensure!(
        identity(&open_bound(path, libc::O_PATH)?.metadata()?) == *expected,
        "identity changed at {}",
        path.display()
    );
    Ok(())
}

fn read_bound(path: &Path, limit: u64, uid: u32, mode: u32) -> Result<(Vec<u8>, Value)> {
    let file = open_bound(path, libc::O_RDONLY | libc::O_NONBLOCK | libc::O_NOFOLLOW)?;
    let meta = file.metadata()?;
    ensure!(
        meta.is_file()
            && meta.uid() == uid
            && meta.gid() == uid
            && meta.nlink() == 1
            && meta.mode() & 0o7777 == mode
            && (1..=limit).contains(&meta.len()),
        "metadata custody at {}",
        path.display()
    );
    let before = identity(&meta);
    let mut bytes = Vec::new();
    (&file).take(limit + 1).read_to_end(&mut bytes)?;
    ensure!(
        bytes.len() as u64 == meta.len() && identity(&file.metadata()?) == before,
        "metadata changed at {}",
        path.display()
    );
    restat(path, &before)?;
    Ok((bytes, before))
}

fn lock(file: &File, kind: i32) -> Result<()> {
    // SAFETY: flock does not borrow the descriptor past the call.
    ensure!(
        unsafe { libc::flock(file.as_raw_fd(), kind | libc::LOCK_NB) } == 0,
        "lock unavailable: {}",
        std::io::Error::last_os_error()
    );
    Ok(())
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Mode {
    Custody,
    Collect,
    Reconcile,
}

fn select(args: &[String]) -> Result<Mode> {
    let [arg] = args else {
        bail!("expected exactly one E253 action")
    };
    match arg.as_str() {
        "--check-epoch253-custody" => Ok(Mode::Custody),
        "--epoch253" => Ok(Mode::Collect),
        "--reconcile-epoch253" => Ok(Mode::Reconcile),
        _ => bail!("unsupported E253 action"),
    }
}

fn main() -> Result<()> {
    let mode = select(&std::env::args().skip(1).collect::<Vec<_>>())?;
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "E253 control evidence requires root"
    );
    let pinned = custody::check()?;
    let report = match mode {
        Mode::Custody => pinned,
        Mode::Collect => handoff::run(false, &pinned)?,
        Mode::Reconcile => handoff::run(true, &pinned)?,
    };
    println!("{}", serde_json::to_string_pretty(&report)?);
    Ok(())
}
