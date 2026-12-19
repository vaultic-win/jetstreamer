//! Retire explicitly selected obsolete local files after complete R2 delivery.
//! This is not a canonical-archive verifier: obsolete partial bodies need not
//! equal the complete archive. The operator must establish epoch association and
//! absence of staged dependencies before authorizing the exact immutable plan.
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeSet,
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    os::fd::AsRawFd,
    os::unix::{
        ffi::OsStrExt,
        fs::{MetadataExt, OpenOptionsExt},
    },
    path::{Path, PathBuf},
    process::Command,
    time::{SystemTime, UNIX_EPOCH},
};

const HOME_ROOT: &str = "/home/ubuntu";
const LIMIT: u64 = 16 << 20;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Bound {
    path: PathBuf,
    sha256: String,
}
#[derive(Deserialize, Serialize, Debug, PartialEq, Eq, Clone)]
#[serde(deny_unknown_fields)]
struct Stamp {
    dev: u64,
    ino: u64,
    len: u64,
    blocks: u64,
    uid: u32,
    gid: u32,
    mode: u32,
    nlink: u64,
    mtime: i64,
    mtime_ns: i64,
    ctime: i64,
    ctime_ns: i64,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Target {
    epoch: u64,
    path: PathBuf,
    identity: Stamp,
    reason: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Proof {
    epoch: u64,
    receipt: Bound,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    obsolete_local_files_authorized: bool,
    no_staged_consumers_confirmed: bool,
    remote_mutations: bool,
    inventory_binary: Bound,
    proofs: Vec<Proof>,
    targets: Vec<Target>,
    inactive_units: Vec<String>,
    audit: PathBuf,
}
fn stamp(m: &fs::Metadata) -> Stamp {
    Stamp {
        dev: m.dev(),
        ino: m.ino(),
        len: m.len(),
        blocks: m.blocks(),
        uid: m.uid(),
        gid: m.gid(),
        mode: m.mode(),
        nlink: m.nlink(),
        mtime: m.mtime(),
        mtime_ns: m.mtime_nsec(),
        ctime: m.ctime(),
        ctime_ns: m.ctime_nsec(),
    }
}
fn exact_regular(path: &Path) -> Result<fs::Metadata> {
    ensure!(
        path.is_absolute() && path.canonicalize()? == path,
        "aliased/relative path: {}",
        path.display()
    );
    let m = fs::symlink_metadata(path)?;
    ensure!(m.is_file(), "not a regular file: {}", path.display());
    Ok(m)
}
fn exact(path: &Path) -> Result<fs::Metadata> {
    let m = exact_regular(path)?;
    ensure!(
        m.nlink() == 1,
        "not a singly linked regular file: {}",
        path.display()
    );
    Ok(m)
}
fn digest(path: &Path) -> Result<String> {
    // The kernel's own executable handle is deliberately a procfs magic link.
    // All ordinary evidence paths still refuse symlinks.
    let mut f = if path == Path::new("/proc/self/exe") {
        File::open(path)?
    } else {
        OpenOptions::new()
            .read(true)
            .custom_flags(libc::O_NOFOLLOW)
            .open(path)?
    };
    let mut h = Sha256::new();
    let mut buf = [0u8; 65536];
    loop {
        let n = f.read(&mut buf)?;
        if n == 0 {
            break;
        }
        h.update(&buf[..n]);
    }
    Ok(format!("{:x}", h.finalize()))
}
fn bound(b: &Bound, limit: u64) -> Result<Vec<u8>> {
    let before = stamp(&exact(&b.path)?);
    ensure!(before.len <= limit, "oversized evidence");
    let bytes = fs::read(&b.path)?;
    ensure!(
        format!("{:x}", Sha256::digest(&bytes)) == b.sha256 && stamp(&exact(&b.path)?) == before,
        "changed evidence: {}",
        b.path.display()
    );
    Ok(bytes)
}
fn ready(epoch: u64, receipt: &Value, inventory: &Value) -> Result<()> {
    let entries = inventory["entries"]
        .as_array()
        .context("missing inventory entries")?;
    let matching: Vec<_> = entries.iter().filter(|e| e["epoch"] == epoch).collect();
    ensure!(matching.len() == 1, "ambiguous/missing remote epoch");
    let e = matching[0];
    ensure!(
        inventory["schema"] == "jetstreamer-horizon-r2-inventory-v1" && e["state"] == "ready-pair",
        "remote pair not ready"
    );
    let sha = receipt["archive_sha256"]
        .as_str()
        .context("receipt SHA missing")?;
    ensure!(
        sha.len() == 64
            && sha
                .bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b)),
        "bad SHA"
    );
    ensure!(
        receipt["schema"] == "jetstreamer-horizon-r2-receipt-v1"
            && receipt["bucket"] == "solana-archive-with-accounts-data"
            && receipt["epoch"] == epoch
            && receipt["remote_sha256_readback"] == true
            && receipt["archive_key"] == format!("epoch-{epoch}.jet")
            && receipt["checksum_key"] == format!("epoch-{epoch}.jet.sha256"),
        "receipt lacks whole-object delivery proof"
    );
    ensure!(
        receipt["archive_length"].as_u64().is_some_and(|n| n > 0)
            && receipt["archive_etag"]
                .as_str()
                .is_some_and(|s| !s.is_empty()),
        "incomplete receipt"
    );
    ensure!(
        receipt["archive_length"] == e["archive_length"]
            && receipt["archive_etag"] == e["archive_etag"]
            && e["sidecar_sha256"] == sha
            && e["archive_metadata_sha256"] == sha,
        "remote pair differs from durable receipt"
    );
    Ok(())
}
fn authenticated_inventory(
    binary: &Bound,
    horizon: &Path,
    receipts: &Path,
    range: (u64, u64),
) -> Result<Value> {
    let bm = exact(&binary.path)?;
    ensure!(
        bm.uid() == 0 && bm.mode() & 0o022 == 0 && digest(&binary.path)? == binary.sha256,
        "unqualified inventory binary"
    );
    let output = Command::new(&binary.path)
        .env("TOKIO_WORKER_THREADS", "2")
        .arg("inventory")
        .arg(horizon)
        .arg("--epochs")
        .arg(format!("{}-{}", range.0, range.1))
        .arg("--receipt-directory")
        .arg(receipts)
        .output()?;
    ensure!(
        output.status.success(),
        "authenticated inventory failed: {}",
        String::from_utf8_lossy(&output.stderr)
    );
    ensure!(output.stdout.len() <= LIMIT as usize, "oversized inventory");
    Ok(serde_json::from_slice(&output.stdout)?)
}

fn ordinary_private_path(path: &Path) -> bool {
    let private = Path::new(HOME_ROOT).join(".jetstreamer-private");
    path.starts_with(&private) && !path.starts_with(private.join("r2-receipts"))
}

fn check_private_target(t: &Target) -> Result<()> {
    ensure!(
        (201..=300).contains(&t.epoch) && !t.reason.trim().is_empty(),
        "invalid target authorization"
    );
    ensure!(
        ordinary_private_path(&t.path),
        "target outside private data"
    );
    ensure!(t.identity.len > 1 << 20, "retain compact metadata");
    Ok(())
}

fn check_target(t: &Target) -> Result<()> {
    check_private_target(t)?;
    ensure!(
        stamp(&exact(&t.path)?) == t.identity,
        "target changed: {}",
        t.path.display()
    );
    Ok(())
}

fn inactive(units: &[String]) -> Result<()> {
    check_units(units, false)
}

fn check_units(units: &[String], untriggered: bool) -> Result<()> {
    for unit in units {
        ensure!(
            unit.ends_with(".service") || unit.ends_with(".timer"),
            "invalid unit"
        );
        ensure!(
            unit.bytes()
                .all(|b| b.is_ascii_alphanumeric() || b"_.@-".contains(&b)),
            "unsafe unit name"
        );
        let o = Command::new("/usr/bin/systemctl")
            .args([
                "show",
                unit,
                "-p",
                "ActiveState",
                "-p",
                "MainPID",
                "-p",
                "Job",
                "-p",
                "TriggeredBy",
                "-p",
                "Triggers",
                "-p",
                "WantedBy",
                "-p",
                "RequiredBy",
            ])
            .output()?;
        ensure!(o.status.success(), "cannot inspect unit {unit}");
        let s = String::from_utf8(o.stdout)?;
        ensure!(
            s.lines()
                .any(|s| s == "ActiveState=inactive" || s == "ActiveState=failed")
                && !s
                    .lines()
                    .any(|s| s.starts_with("MainPID=") && s != "MainPID=0")
                && s.lines().any(|s| s == "Job=")
                && (!untriggered
                    || ["TriggeredBy=", "Triggers=", "WantedBy=", "RequiredBy="]
                        .into_iter()
                        .all(|property| s.lines().any(|line| line == property))),
            "unit is live: {unit}"
        );
    }
    Ok(())
}
fn contains(hay: &[u8], needle: &[u8]) -> bool {
    hay.windows(needle.len()).any(|w| w == needle)
}

fn has_mapping(maps: &[u8], t: &Target) -> bool {
    let dev = format!(
        "{:02x}:{:02x}",
        libc::major(t.identity.dev),
        libc::minor(t.identity.dev)
    );
    let ino = t.identity.ino.to_string();
    maps.split(|&b| b == b'\n').any(|line| {
        let mut fields = line
            .split(|b| b.is_ascii_whitespace())
            .filter(|part| !part.is_empty())
            .skip(3);
        fields.next() == Some(dev.as_bytes()) && fields.next() == Some(ino.as_bytes())
    })
}

fn scan_consumers(targets: &[Target]) -> Result<()> {
    let me = std::process::id().to_string();
    for entry in fs::read_dir("/proc")? {
        let entry = entry?;
        let pid = entry.file_name();
        let pid = pid.to_string_lossy();
        if pid == me || !pid.bytes().all(|b| b.is_ascii_digit()) {
            continue;
        }
        let root = entry.path();
        let check = || -> Result<()> {
            for name in ["cmdline", "maps"] {
                let data = fs::read(root.join(name))?;
                for t in targets {
                    ensure!(
                        !contains(&data, t.path.as_os_str().as_bytes()),
                        "PID {pid} references {} in {name}",
                        t.path.display()
                    );
                    ensure!(
                        name != "maps" || !has_mapping(&data, t),
                        "PID {pid} maps the selected archive inode"
                    );
                }
            }
            for name in ["cwd", "root", "exe"] {
                match fs::read_link(root.join(name)) {
                    Ok(p) => {
                        for t in targets {
                            ensure!(p != t.path, "PID {pid} uses {}", t.path.display());
                        }
                    }
                    Err(e) if e.kind() == std::io::ErrorKind::NotFound => {}
                    Err(e) => return Err(e.into()),
                }
            }
            for fd in fs::read_dir(root.join("fd"))? {
                let fd = fd?;
                match fs::metadata(fd.path()) {
                    Ok(m) => {
                        for t in targets {
                            ensure!(
                                (m.dev(), m.ino()) != (t.identity.dev, t.identity.ino),
                                "PID {pid} has {} open",
                                t.path.display()
                            );
                        }
                    }
                    Err(e) if e.kind() == std::io::ErrorKind::NotFound => {}
                    Err(e) => return Err(e.into()),
                }
            }
            Ok(())
        };
        if let Err(e) = check()
            && root.exists()
        {
            return Err(e);
        }
    }
    Ok(())
}
fn event(log: &mut File, v: Value) -> Result<()> {
    serde_json::to_writer(&mut *log, &v)?;
    log.write_all(b"\n")?;
    log.sync_all()?;
    Ok(())
}
fn remove_exact(t: &Target) -> Result<()> {
    check_target(t)?;
    unlink_identity(&t.path, &t.identity)
}

fn check_hardlink_group(targets: &[Target]) -> Result<()> {
    let first = targets.first().context("empty hardlink group")?;
    ensure!(
        targets.len() > 1 && first.identity.nlink == targets.len() as u64,
        "selection does not cover every link of one inode"
    );
    for t in targets {
        check_private_target(t)?;
        ensure!(
            t.identity == first.identity,
            "invalid private hardlink group member: {}",
            t.path.display()
        );
        ensure!(
            stamp(&exact_regular(&t.path)?) == t.identity,
            "hardlink identity changed: {}",
            t.path.display()
        );
    }
    Ok(())
}

fn check_hardlink_unlink(before: &Stamp, after: &Stamp) -> Result<()> {
    let mut expected = before.clone();
    expected.nlink = before
        .nlink
        .checked_sub(1)
        .context("zero links before unlink")?;
    // The unlink changes ctime. Take it from the held descriptor of the same inode.
    expected.ctime = after.ctime;
    expected.ctime_ns = after.ctime_ns;
    ensure!(*after == expected, "hardlink inode changed during unlink");
    Ok(())
}

fn retire_hardlink_group(p: &Plan, log: &mut File) -> Result<u64> {
    check_hardlink_group(&p.targets)?;
    let first = &p.targets[0];
    let inode = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(&first.path)?;
    let mut current = first.identity.clone();
    for (index, t) in p.targets.iter().enumerate() {
        check_units(&p.inactive_units, true)?;
        scan_consumers(&p.targets)?;
        ensure!(
            stamp(&inode.metadata()?) == current
                && current.nlink == (p.targets.len() - index) as u64,
            "hardlink group changed since last check"
        );
        for remaining in &p.targets[index..] {
            ensure!(
                stamp(&exact_regular(&remaining.path)?) == current,
                "remaining hardlink changed: {}",
                remaining.path.display()
            );
        }
        event(
            log,
            json!({"event":"intent","epoch":t.epoch,"path":t.path,"identity":current,"reason":t.reason}),
        )?;
        unlink_identity(&t.path, &current)?;
        let after = stamp(&inode.metadata()?);
        check_hardlink_unlink(&current, &after)?;
        current = after;
        event(
            log,
            json!({"event":"removed","epoch":t.epoch,"path":t.path,"remaining_links":current.nlink,"allocated_bytes":if current.nlink == 0 {current.blocks * 512} else {0}}),
        )?;
    }
    drop(inode);
    Ok(current.blocks * 512)
}
fn unlink_identity(path: &Path, expected: &Stamp) -> Result<()> {
    let parent = path.parent().context("no parent")?;
    let dir = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
        .open(parent)?;
    let projected = PathBuf::from(format!(
        "/proc/self/fd/{}/{}",
        dir.as_raw_fd(),
        path.file_name().unwrap().to_string_lossy()
    ));
    ensure!(
        stamp(&fs::symlink_metadata(&projected)?) == *expected,
        "changed directory entry"
    );
    let name = std::ffi::CString::new(path.file_name().unwrap().as_bytes())?;
    ensure!(
        unsafe { libc::unlinkat(dir.as_raw_fd(), name.as_ptr(), 0) } == 0,
        "unlink failed: {}",
        std::io::Error::last_os_error()
    );
    dir.sync_all()?;
    Ok(())
}
fn run() -> Result<()> {
    let args: Vec<_> = std::env::args().collect();
    ensure!(
        args.len() == 4 || args.len() == 5,
        "usage: horizon-retire-completed PLAN PLAN_SHA256 SELF_SHA256 [--check-only]"
    );
    let check_only = args.len() == 5;
    ensure!(!check_only || args[4] == "--check-only", "unknown argument");
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "requires root for complete consumer inspection"
    );
    ensure!(
        digest(Path::new("/proc/self/exe"))? == args[3],
        "self digest mismatch"
    );
    let plan_path = PathBuf::from(&args[1]);
    let pm = exact(&plan_path)?;
    ensure!(
        pm.uid() == 0 && pm.mode() & 0o022 == 0,
        "plan not immutable root-owned evidence"
    );
    let bytes = bound(
        &Bound {
            path: plan_path,
            sha256: args[2].clone(),
        },
        LIMIT,
    )?;
    let p: Plan = serde_json::from_slice(&bytes)?;
    let hardlink_group = p.schema == "horizon-retire-completed-hardlink-group-v1";
    ensure!(
        (p.schema == "horizon-retire-completed-v1" || hardlink_group)
            && p.obsolete_local_files_authorized
            && p.no_staged_consumers_confirmed
            && !p.remote_mutations,
        "unauthorized plan"
    );
    ensure!(
        !p.targets.is_empty() && !p.proofs.is_empty(),
        "empty selection"
    );
    let mut paths = BTreeSet::new();
    let mut epochs = BTreeSet::new();
    if hardlink_group {
        check_hardlink_group(&p.targets)?;
    }
    for t in &p.targets {
        ensure!(paths.insert(&t.path), "duplicate target");
        epochs.insert(t.epoch);
        if !hardlink_group {
            check_target(t)?;
        }
    }
    let proof_epochs: BTreeSet<_> = p.proofs.iter().map(|x| x.epoch).collect();
    ensure!(
        proof_epochs == epochs && p.proofs.len() == epochs.len(),
        "proof/target epoch mismatch"
    );
    let receipts = Path::new(HOME_ROOT).join(".jetstreamer-private/r2-receipts");
    let lock = OpenOptions::new()
        .read(true)
        .write(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(receipts.join("local-mutation.lock"))?;
    ensure!(
        lock.metadata()?.is_file() && lock.metadata()?.nlink() == 1,
        "unsafe lock"
    );
    ensure!(
        unsafe { libc::flock(lock.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) } == 0,
        "mutation lock busy"
    );
    inactive(&p.inactive_units)?;
    scan_consumers(&p.targets)?;
    let horizon = Path::new(HOME_ROOT).join("horizon");
    let range = (*epochs.first().unwrap(), *epochs.last().unwrap());
    let inventory = authenticated_inventory(&p.inventory_binary, &horizon, &receipts, range)?;
    for proof in &p.proofs {
        let r: Value = serde_json::from_slice(&bound(&proof.receipt, LIMIT)?)?;
        ready(proof.epoch, &r, &inventory)?;
    }
    inactive(&p.inactive_units)?;
    scan_consumers(&p.targets)?;
    if hardlink_group {
        check_units(&p.inactive_units, true)?;
        check_hardlink_group(&p.targets)?;
    } else {
        for t in &p.targets {
            check_target(t)?;
        }
    }
    if check_only {
        println!(
            "checked {} exact files, {} verified R2 epochs; no deletion",
            p.targets.len(),
            epochs.len()
        );
        return Ok(());
    }
    ensure!(
        p.audit.is_absolute()
            && p.audit.parent().context("audit parent")?.canonicalize()?
                == p.audit.parent().unwrap(),
        "aliased audit path"
    );
    let mut log = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .custom_flags(libc::O_NOFOLLOW)
        .open(&p.audit)?;
    event(
        &mut log,
        json!({"event":"authorized","plan_sha256":args[2],"self_sha256":args[3],"unix_seconds":SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs(),"inventory":inventory}),
    )?;
    File::open(p.audit.parent().unwrap())?.sync_all()?;
    if hardlink_group {
        let bytes = retire_hardlink_group(&p, &mut log)?;
        event(
            &mut log,
            json!({"event":"complete","allocated_bytes_removed":bytes,"remote_mutations":false}),
        )?;
        println!(
            "removed {} links, {} allocated bytes; receipt {}",
            p.targets.len(),
            bytes,
            p.audit.display()
        );
        return Ok(());
    }
    let mut bytes = 0;
    for t in &p.targets {
        inactive(&p.inactive_units)?;
        scan_consumers(std::slice::from_ref(t))?;
        event(
            &mut log,
            json!({"event":"intent","epoch":t.epoch,"path":t.path,"identity":t.identity,"reason":t.reason}),
        )?;
        remove_exact(t)?;
        bytes += t.identity.blocks * 512;
        event(
            &mut log,
            json!({"event":"removed","epoch":t.epoch,"path":t.path,"allocated_bytes":t.identity.blocks*512}),
        )?;
    }
    event(
        &mut log,
        json!({"event":"complete","allocated_bytes_removed":bytes,"remote_mutations":false}),
    )?;
    println!(
        "removed {} files, {} allocated bytes; receipt {}",
        p.targets.len(),
        bytes,
        p.audit.display()
    );
    Ok(())
}
fn main() {
    if let Err(e) = run() {
        eprintln!("{e:#}");
        std::process::exit(1)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn hardlink_removal_tracks_the_same_inode_until_the_last_name() {
        let dir = std::env::temp_dir().join(format!("retire-hardlinks-{}", std::process::id()));
        fs::create_dir(&dir).unwrap();
        let first = dir.join("first");
        let second = dir.join("second");
        fs::write(&first, b"fixture").unwrap();
        fs::hard_link(&first, &second).unwrap();
        let inode = File::open(&first).unwrap();
        assert!(exact(&first).is_err());
        let before = stamp(&inode.metadata().unwrap());
        assert_eq!(before.nlink, 2);
        unlink_identity(&first, &before).unwrap();
        assert!(unlink_identity(&second, &before).is_err());
        let remaining = stamp(&inode.metadata().unwrap());
        check_hardlink_unlink(&before, &remaining).unwrap();
        unlink_identity(&second, &remaining).unwrap();
        let drained = stamp(&inode.metadata().unwrap());
        check_hardlink_unlink(&remaining, &drained).unwrap();
        assert_eq!(drained.nlink, 0);
        drop(inode);
        fs::remove_dir(dir).unwrap();
    }

    fn private_target() -> Value {
        json!({
            "epoch": 201,
            "path": "/home/ubuntu/.jetstreamer-private/old/archive",
            "reason": "superseded partial archive",
            "identity": {
                "dev": 1, "ino": 2, "len": 2097152, "blocks": 4096,
                "uid": 1000, "gid": 1000, "mode": 33152, "nlink": 1,
                "mtime": 1, "mtime_ns": 0, "ctime": 1, "ctime_ns": 0
            }
        })
    }

    #[test]
    fn private_targets_exclude_receipts_and_external_paths() {
        let mut t: Target = serde_json::from_value(private_target()).unwrap();
        check_private_target(&t).unwrap();
        for path in [
            "/home/ubuntu/.jetstreamer-private/r2-receipts/epoch-201.r2.json",
            "/home/ubuntu/.jetstreamer-private/r2-receipts/local-mutation.lock",
            "/home/ubuntu/.jetstreamer-private-other/archive",
            "/home/ubuntu/horizon/epoch-201.jet",
            "/var/lib/jetstreamer/bootstrap/snapshot.tar.zst",
            "old/archive",
        ] {
            t.path = path.into();
            assert!(check_private_target(&t).is_err(), "{path}");
        }
    }

    #[test]
    fn private_targets_require_supported_epoch_reason_and_size() {
        let mut t: Target = serde_json::from_value(private_target()).unwrap();
        for epoch in [200, 301] {
            t.epoch = epoch;
            assert!(check_private_target(&t).is_err());
        }
        t.epoch = 300;
        check_private_target(&t).unwrap();
        t.identity.len = 1 << 20;
        assert!(check_private_target(&t).is_err());
        t.identity.len += 1;
        t.reason = " ".into();
        assert!(check_private_target(&t).is_err());
    }

    #[test]
    fn unknown_target_authorizations_are_rejected() {
        let mut target = private_target();
        target["external_bootstrap_review"] = json!({"path": "/review", "sha256": "a".repeat(64)});
        assert!(serde_json::from_value::<Target>(target).is_err());
    }

    #[test]
    fn running_executable_can_be_hashed() {
        assert_eq!(
            digest(Path::new("/proc/self/exe")).unwrap(),
            digest(&std::env::current_exe().unwrap()).unwrap()
        );
    }
    fn pair() -> (Value, Value) {
        let sha = "a".repeat(64);
        (
            json!({"schema":"jetstreamer-horizon-r2-receipt-v1","bucket":"solana-archive-with-accounts-data","epoch":202,"remote_sha256_readback":true,"archive_key":"epoch-202.jet","checksum_key":"epoch-202.jet.sha256","archive_length":100,"archive_etag":"etag","archive_sha256":sha}),
            json!({"schema":"jetstreamer-horizon-r2-inventory-v1","entries":[{"epoch":202,"state":"ready-pair","archive_length":100,"archive_etag":"etag","sidecar_sha256":sha,"archive_metadata_sha256":sha}]}),
        )
    }
    #[test]
    fn authentic_complete_pair() {
        let (r, i) = pair();
        ready(202, &r, &i).unwrap();
    }
    #[test]
    fn no_readback_rejected() {
        let (mut r, i) = pair();
        r["remote_sha256_readback"] = json!(false);
        assert!(ready(202, &r, &i).is_err());
    }
    #[test]
    fn remote_changes_rejected() {
        for field in [
            "archive_length",
            "archive_etag",
            "sidecar_sha256",
            "archive_metadata_sha256",
            "state",
        ] {
            let (r, mut i) = pair();
            i["entries"][0][field] = json!("changed");
            assert!(ready(202, &r, &i).is_err(), "{field}");
        }
    }
    #[test]
    fn wrong_epoch_and_duplicate_rejected() {
        let (r, mut i) = pair();
        assert!(ready(203, &r, &i).is_err());
        let e = i["entries"][0].clone();
        i["entries"].as_array_mut().unwrap().push(e);
        assert!(ready(202, &r, &i).is_err());
    }
    #[test]
    fn aliases_and_hardlinks_rejected() {
        let p = std::env::temp_dir().join(format!("retire-test-{}", std::process::id()));
        fs::create_dir(&p).unwrap();
        let f = p.join("data");
        fs::write(&f, b"test").unwrap();
        exact(&f).unwrap();
        let link = p.join("link");
        std::os::unix::fs::symlink(&f, &link).unwrap();
        assert!(exact(&link).is_err());
        fs::remove_file(&link).unwrap();
        fs::hard_link(&f, &link).unwrap();
        assert!(exact(&f).is_err());
        fs::remove_dir_all(p).unwrap();
    }
    #[test]
    fn deletion_rejects_changed_file_and_preserves_neighbor() {
        let p = std::env::temp_dir().join(format!("retire-unlink-test-{}", std::process::id()));
        fs::create_dir(&p).unwrap();
        let f = p.join("selected");
        let other = p.join("preserved");
        fs::write(&f, b"old").unwrap();
        fs::write(&other, b"evidence").unwrap();
        let before = stamp(&exact(&f).unwrap());
        fs::write(&f, b"changed content").unwrap();
        assert!(unlink_identity(&f, &before).is_err());
        assert_eq!(fs::read(&f).unwrap(), b"changed content");
        unlink_identity(&f, &stamp(&exact(&f).unwrap())).unwrap();
        assert!(!f.exists());
        assert_eq!(fs::read(&other).unwrap(), b"evidence");
        fs::remove_dir_all(p).unwrap();
    }
}
