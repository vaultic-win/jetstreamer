//! A separate, build-only sandbox for an explicitly requested worker.
//! The caller must first run the ordinary checks on this exact export.
use super::*;
use crate::replay::{Bound, Identity};
use sha2::{Digest, Sha256};
use std::{
    fs::{File, Permissions},
    io,
    os::{
        fd::AsRawFd,
        unix::fs::{DirBuilderExt, PermissionsExt},
    },
    path::PathBuf,
    process::{Child, ChildStdout, ExitStatus},
};
use tempfile::NamedTempFile;

const MAX_BYTES: u64 = 128 << 20;
const HEADER: usize = 64;

// Keep only the shared toolchain/dependency checks and configuration from
// worker.sh. The proposal cannot select the binary, features or arguments.
fn job() -> Result<String> {
    let (setup, _) = include_str!("worker.sh")
        .split_once("\nhistorical_worker() (\n")
        .context("missing historical worker setup")?;
    Ok([setup, r#"
set -eu
test "$$" -eq 1
test ! -e /home/ubuntu
test ! -e /run/user
test ! -e /src/.git
test ! -w /src
test "$(awk 'NR>2 {gsub(":", "", $1); print $1}' /proc/net/dev)" = lo
test "$WORKER_VERSION" = 1.52.1
test "$2" = historical-runtime/v1_8_11/Cargo.toml
test "$4" = jetstreamer-historical-worker-v1-8-11
mkdir -m700 /tmp/home
# Start outside the export to avoid any project-specific Cargo config.
cd /tmp
setup_worker "$1" "/src/$2" "$3" "$4" >/dev/null 2>&1
test "$RUSTC" = /worker-rust/bin/rustc
test "$(command -v rustc)" = "$RUSTC"
test ! -e "$CARGO_TARGET_DIR"
/worker-rust/bin/cargo build --offline --frozen --release -j8 --manifest-path "/src/$2" -p "$4" --bin "$4" >/dev/null 2>&1
image="$CARGO_TARGET_DIR/release/$4"
test -f "$image"
test ! -L "$image"
test -x "$image"
test "$(stat -c %s -- "$image")" -le 134217728
exec /bin/cat -- "$image"
"#].concat())
}

fn suite(file: &str) -> Result<&'static str> {
    let selected = target(file).context("unrecognized release target")?;
    ensure!(
        historical::for_suite(selected).is_some()
            && selected == target(Focus::Worker18.source().0).context("missing worker target")?,
        "only the historical 1.8.11 worker can be qualified"
    );
    Ok(selected)
}

fn build_command(checkout: &Path, suite: &str, unit: &str, seconds: u64) -> Result<Command> {
    let worker = historical::for_suite(suite).context("missing historical compiler")?;
    let mut cmd = sandbox(unit, seconds)?;
    cmd.arg("-p")
        .arg(format!("BindReadOnlyPaths={}:/src", bind_source(checkout)?));
    worker.mounts(&mut cmd)?;
    cmd.args([
        "--",
        "/usr/bin/env",
        "-i",
        "HOME=/tmp/home",
        "PATH=/bin:/usr/bin",
        "CARGO_NET_OFFLINE=true",
        "CARGO_INCREMENTAL=0",
        "RUST_MIN_STACK=67108864",
        "TMPDIR=/tmp",
    ]);
    worker.variables(&mut cmd);
    cmd.args(["/bin/sh", "-c", &job()?, "worker-build"])
        .args(suite.split_ascii_whitespace())
        .stdout(Stdio::piped());
    Ok(cmd)
}

pub(crate) fn release_path(root: &Path, tree: &str) -> PathBuf {
    if !root.is_absolute()
        || tree.len() != 40
        || !tree.bytes().all(|b| matches!(b, b'0'..=b'9' | b'a'..=b'f'))
    {
        return PathBuf::new();
    }
    root.join("qualified-workers").join(tree).join("worker")
}

fn private_directory(path: &Path) -> Result<()> {
    let m = path.symlink_metadata()?;
    ensure!(
        m.is_dir()
            && m.uid() == unsafe { libc::geteuid() }
            && m.mode() & 0o7777 == 0o700
            && path.canonicalize()?.as_os_str() == path.as_os_str(),
        "unsafe worker directory"
    );
    Ok(())
}

// Record a prior installation before starting the build. A concurrent
// publisher cannot turn an initially vacant path into a restart.
struct Destination {
    path: PathBuf,
    directory: (u64, u64),
    previous: Option<Identity>,
}

fn installed(path: &Path) -> Result<Option<Identity>> {
    let m = match path.symlink_metadata() {
        Ok(m) => m,
        Err(e) if e.kind() == io::ErrorKind::NotFound => return Ok(None),
        Err(e) => return Err(e.into()),
    };
    ensure!(
        m.is_file()
            && m.nlink() == 1
            && m.uid() == unsafe { libc::geteuid() }
            && m.gid() == unsafe { libc::getegid() }
            && m.mode() & 0o7777 == 0o500
            && (HEADER as u64..=MAX_BYTES).contains(&m.len())
            && path.canonicalize()?.as_os_str() == path.as_os_str(),
        "unsafe installed worker"
    );
    Ok(Some(Identity::from(&m)))
}

impl Destination {
    fn directory(&self) -> Result<File> {
        // Recheck the private state root, qualified-workers and tree.
        for dir in self.path.ancestors().skip(1).take(3) {
            private_directory(dir)?;
        }
        let dir = OpenOptions::new()
            .read(true)
            .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
            .open(self.path.parent().unwrap())?;
        let stamp = dir.metadata()?;
        ensure!(
            (stamp.dev(), stamp.ino()) == self.directory,
            "worker directory changed"
        );
        Ok(dir)
    }
}

fn destination(root: &Path, tree: &str) -> Result<Destination> {
    let path = super::release_path(root, tree);
    ensure!(path.is_absolute(), "invalid release tree");
    private_directory(root)?;
    for dir in [
        root.join("qualified-workers"),
        path.parent().unwrap().to_owned(),
    ] {
        match fs::DirBuilder::new().mode(0o700).create(&dir) {
            Ok(()) => File::open(dir.parent().unwrap())?.sync_all()?,
            Err(e) if e.kind() == io::ErrorKind::AlreadyExists => {}
            Err(e) => return Err(e.into()),
        }
        private_directory(&dir)?;
    }
    let parent = path.parent().unwrap().symlink_metadata()?;
    Ok(Destination {
        previous: installed(&path)?,
        directory: (parent.dev(), parent.ino()),
        path,
    })
}

#[derive(Clone, Copy)]
struct Budget<'a> {
    cancel: &'a AtomicBool,
    until: Instant,
}

impl Budget<'_> {
    fn check(self) -> io::Result<()> {
        if self.cancel.load(Ordering::Acquire) || Instant::now() >= self.until {
            return Err(io::Error::new(
                io::ErrorKind::TimedOut,
                "worker qualification interrupted",
            ));
        }
        Ok(())
    }
}

// Drain while systemd-run is still running. The single reader polls so a
// quiet compiler, an incomplete frame or a retained pipe cannot freeze it.
struct Pipe<'a> {
    input: ChildStdout,
    budget: Budget<'a>,
}

impl Read for Pipe<'_> {
    fn read(&mut self, out: &mut [u8]) -> io::Result<usize> {
        let mut fd = libc::pollfd {
            fd: self.input.as_raw_fd(),
            events: libc::POLLIN,
            revents: 0,
        };
        loop {
            self.budget.check()?;
            // SAFETY: fd describes the one owned, open stdout pipe above.
            match unsafe { libc::poll(&mut fd, 1, 50) } {
                0 => continue,
                -1 => {
                    let err = io::Error::last_os_error();
                    if err.kind() != io::ErrorKind::Interrupted {
                        return Err(err);
                    }
                }
                _ => return self.input.read(out),
            }
        }
    }
}

// The pinned x86_64 Linux GNU linker puts the section table at EOF.
// Require an executable (including PIE), with bounded tables and a real
// entry point. This is framing, not a substitute for the reviewed source.
fn elf_length(h: &[u8; HEADER]) -> Result<u64> {
    let u16_at = |i: usize| u16::from_le_bytes(h[i..i + 2].try_into().unwrap());
    let u64_at = |i: usize| u64::from_le_bytes(h[i..i + 8].try_into().unwrap());
    let ph = u64_at(32);
    let sh = u64_at(40);
    let sections = u16_at(60);
    ensure!(
        &h[..7] == b"\x7fELF\x02\x01\x01"
            && matches!(u16_at(16), 2 | 3)
            && u16_at(18) == 62
            && h[20..24] == 1u32.to_le_bytes()
            && u64_at(24) != 0
            && u16_at(52) == HEADER as u16
            && u16_at(54) == 56
            && (1..=128).contains(&u16_at(56))
            && u16_at(58) == 64
            && u16_at(62) < sections
            && ph >= HEADER as u64
            && ph < sh
            && sh <= MAX_BYTES
            && sh - ph >= u64::from(u16_at(56)) * 56,
        "unexpected worker ELF header"
    );
    let bytes = sh + u64::from(sections) * 64;
    ensure!(bytes <= MAX_BYTES, "worker exceeds byte limit");
    Ok(bytes)
}

fn receive(mut input: impl Read, file: &mut File, budget: Budget<'_>) -> Result<String> {
    let mut header = [0u8; HEADER];
    budget.check()?;
    input.read_exact(&mut header)?;
    let mut left = elf_length(&header)? - HEADER as u64;
    file.write_all(&header)?;
    let mut hash = Sha256::new().chain_update(header);
    let mut buf = [0u8; 64 * 1024];
    while left != 0 {
        budget.check()?;
        let n = left.min(buf.len() as u64) as usize;
        input.read_exact(&mut buf[..n])?;
        hash.update(&buf[..n]);
        file.write_all(&buf[..n])?;
        left -= n as u64;
    }
    ensure!(input.read(&mut buf[..1])? == 0, "unexpected worker output");
    budget.check()?;
    Ok(hex::encode(hash.finalize()))
}

fn collect(child: &mut Child, file: &mut File, budget: Budget<'_>) -> Result<(String, ExitStatus)> {
    let pipe = Pipe {
        input: child.stdout.take().context("missing worker output")?,
        budget,
    };
    let hash = receive(pipe, file, budget)?;
    loop {
        budget.check()?;
        if let Some(status) = child.try_wait()? {
            return Ok((hash, status));
        }
        thread::sleep(Duration::from_millis(25));
    }
}

fn publish(
    temp: NamedTempFile,
    target: &Destination,
    hash: String,
    status: ExitStatus,
    budget: Budget<'_>,
) -> Result<Bound> {
    ensure!(status.code() == Some(0), "worker compiler failed");
    budget.check()?;
    let path = target.path.clone();
    let parent = path.parent().context("missing worker directory")?;
    let dir = target.directory()?;
    let file = temp.as_file();
    let staging = file.metadata()?;
    ensure!(
        staging.is_file()
            && staging.nlink() == 1
            && staging.uid() == unsafe { libc::geteuid() }
            && staging.gid() == unsafe { libc::getegid() }
            && staging.mode() & 0o7777 == 0o600
            && staging.len() <= MAX_BYTES,
        "unsafe worker staging file"
    );
    file.set_permissions(Permissions::from_mode(0o500))?;
    file.sync_all()?;
    let before = file.metadata()?;
    let same = |m: &fs::Metadata| {
        m.is_file()
            && m.dev() == before.dev()
            && m.ino() == before.ino()
            && m.nlink() == 1
            && m.uid() == unsafe { libc::geteuid() }
            && m.gid() == unsafe { libc::getegid() }
            && m.mode() & 0o7777 == 0o500
    };
    ensure!(
        temp.path().parent() == Some(parent) && same(&temp.path().symlink_metadata()?),
        "changed temporary worker"
    );
    Bound {
        path: temp.path().to_owned(),
        sha256: hash.clone(),
    }
    .executable()?;
    budget.check()?;
    if let Some(previous) = &target.previous {
        // An interruption after publication may have left a complete worker.
        // Verify it against this fresh build without ever replacing it.
        ensure!(
            previous.length == before.len() && installed(&path)?.as_ref() == Some(previous),
            "installed worker changed during rebuild"
        );
        let bound = Bound { path, sha256: hash };
        let retained = bound.open_executable()?;
        temp.close()?;
        dir.sync_all()?;
        target.directory()?;
        ensure!(
            &Identity::from(&retained.metadata()?) == previous
                && installed(&bound.path)?.as_ref() == Some(previous),
            "installed worker changed after rebuild"
        );
        budget.check()?;
        return Ok(bound);
    }
    drop(temp.persist_noclobber(&path).map_err(|e| e.error)?);
    let confirmed = (|| -> Result<()> {
        dir.sync_all()?;
        target.directory()?;
        ensure!(
            same(&path.symlink_metadata()?) && path.canonicalize()? == path,
            "changed published worker"
        );
        budget.check()?;
        Ok(())
    })();
    if let Err(err) = confirmed {
        if path.symlink_metadata().is_ok_and(|m| same(&m)) {
            fs::remove_file(&path)?;
            dir.sync_all()?;
        }
        return Err(err);
    }
    Ok(Bound { path, sha256: hash })
}

pub(in crate::recovery::agent) fn qualify(
    cfg: &Config,
    file: &str,
    tree: &str,
    checkout: &Path,
    samples: &Path,
    cancel: &AtomicBool,
    deadline: Instant,
) -> Result<Bound> {
    let selected = suite(file)?;
    let budget = Budget {
        cancel,
        until: deadline.min(Instant::now() + Duration::from_secs(TIMEOUT)),
    };
    budget.check()?;
    ensure!(
        release_path(&cfg.root, tree).is_absolute(),
        "invalid release tree"
    );
    inputs(cfg, checkout, samples)?;
    let target = destination(&cfg.root, tree)?;
    // This tree can have a different mount from the campaign artifacts.
    crate::engine::executable_volume(target.path.parent().unwrap())?;
    let mut temp = NamedTempFile::new_in(target.path.parent().unwrap())?;
    let seconds = budget
        .until
        .saturating_duration_since(Instant::now())
        .as_secs();
    ensure!(seconds > 0, "insufficient worker build time");
    let unit = format!("gs-check-{}.service", Uuid::new_v4().simple());
    let mut cmd = build_command(checkout, selected, &unit, seconds)?;
    budget.check()?;
    let mut child = cmd.spawn().context("cannot start worker build")?;
    match collect(&mut child, temp.as_file_mut(), budget) {
        Ok((hash, status)) => publish(temp, &target, hash, status, budget),
        Err(err) => {
            let _ = child.kill();
            let _ = child.wait();
            stop(&unit);
            Err(err)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::os::unix::{fs::symlink, process::ExitStatusExt};

    fn fixture() -> Vec<u8> {
        // Header and inert padding only. This fixture is never executed.
        let mut image = vec![0; 192];
        image[..7].copy_from_slice(b"\x7fELF\x02\x01\x01");
        for (i, n) in [
            (16, 3u16),
            (18, 62),
            (20, 1),
            (24, 128),
            (32, 64),
            (40, 128),
            (52, 64),
            (54, 56),
            (56, 1),
            (58, 64),
            (60, 1),
        ] {
            image[i..i + 2].copy_from_slice(&n.to_le_bytes());
        }
        image
    }

    fn budget(cancel: &AtomicBool) -> Budget<'_> {
        Budget {
            cancel,
            until: Instant::now() + Duration::from_secs(60),
        }
    }

    fn root() -> Result<tempfile::TempDir> {
        let root = tempfile::tempdir()?;
        fs::set_permissions(root.path(), Permissions::from_mode(0o700))?;
        Ok(root)
    }

    fn stage(path: &Path, budget: Budget<'_>) -> Result<(NamedTempFile, String)> {
        let mut temp = NamedTempFile::new_in(path.parent().unwrap())?;
        let hash = receive(&fixture()[..], temp.as_file_mut(), budget)?;
        Ok((temp, hash))
    }

    #[test]
    fn only_allowlisted_historical_18_uses_the_separate_release_job() -> Result<()> {
        for focus in Focus::ALL {
            let file = focus.source().0;
            assert_eq!(
                suite(file).is_ok(),
                file.starts_with("historical-runtime/v1_8_11/")
            );
        }
        assert!(suite("historical-runtime/v1_8_11/worker/build.rs").is_err());
        let script = job()?;
        for required in [
            "check_worker_sources",
            "$WORKER_LOCK",
            "$WORKER_DEPS",
            "rustc --version",
            "test ! -w /worker-deps",
            "test ! -w /worker-rust",
            "test ! -w /src",
            "test \"$RUSTC\" = /worker-rust/bin/rustc",
            "/worker-rust/bin/cargo build --offline --frozen --release",
            "--bin \"$4\" >/dev/null 2>&1",
            "exec /bin/cat -- \"$image\"",
        ] {
            assert!(script.contains(required), "{required}");
        }
        for never in [
            "cargo test",
            "build_and_test",
            "--features",
            "verify_samples",
            "/samples",
            "/registry",
        ] {
            assert!(!script.contains(never), "{never}");
        }
        assert!(JOB.contains("cargo test --offline --frozen"));
        assert!(JOB.contains("verify_samples /samples"));
        assert!(!JOB.contains("cargo build --offline --frozen --release"));
        Ok(())
    }

    #[test]
    fn no_qualification_with_aliases_or_noncanonical_trees() -> Result<()> {
        let root = root()?;
        let dir = root.path().canonicalize()?;
        for tree in [
            "".into(),
            "a".repeat(39),
            "B".repeat(40),
            format!("/{}", "a".repeat(39)),
            format!("../{}", "a".repeat(37)),
        ] {
            assert!(release_path(&dir, &tree).as_os_str().is_empty());
            assert!(destination(&dir, &tree).is_err());
        }
        assert!(!dir.join("qualified-workers").exists());
        let other = root.path().join("other");
        fs::create_dir(&other)?;
        symlink(&other, dir.join("qualified-workers"))?;
        assert!(destination(&dir, &"a".repeat(40)).is_err());
        assert_eq!(other.read_dir()?.count(), 0);
        Ok(())
    }

    #[test]
    fn no_compiler_diagnostics_wrong_architecture_truncation_or_trailing_bytes() -> Result<()> {
        let cancel = AtomicBool::new(false);
        let parse = |buf: &[u8]| receive(buf, &mut tempfile::tempfile().unwrap(), budget(&cancel));
        let valid = fixture();
        assert_eq!(parse(&valid)?, crate::state::sha(&valid));
        for i in [0, 4, 5, 6, 16, 18, 20, 24, 32, 40, 52, 54, 56, 58, 60] {
            let mut bad = valid.clone();
            bad[i] = 0;
            assert!(parse(&bad).is_err(), "{i}");
        }
        for len in [0, 1, 63, 64, valid.len() - 1] {
            assert!(parse(&valid[..len]).is_err());
        }
        for bad in [
            [b"warning\n".as_slice(), &valid].concat(),
            [&valid[..], b"\n"].concat(),
        ] {
            assert!(parse(&bad).is_err());
        }
        let mut big = valid;
        big[40..48].copy_from_slice(&MAX_BYTES.to_le_bytes());
        let mut tmp = tempfile::tempfile()?;
        assert!(receive(&big[..], &mut tmp, budget(&cancel)).is_err());
        assert_eq!(tmp.metadata()?.len(), 0);
        cancel.store(true, Ordering::Release);
        assert!(parse(&fixture()).is_err());
        Ok(())
    }

    #[test]
    fn only_wait_zero_with_time_remaining_can_publish() -> Result<()> {
        let root = root()?;
        let target = destination(&root.path().canonicalize()?, &"b".repeat(40))?;
        let cancel = AtomicBool::new(false);
        for (raw, expired, stopped) in [
            (256, false, false),
            (9, false, false),
            (0, true, false),
            (0, false, true),
        ] {
            let mut b = budget(&cancel);
            let (file, sha) = stage(&target.path, b)?;
            if expired {
                b.until = Instant::now();
            }
            cancel.store(stopped, Ordering::Release);
            assert!(publish(file, &target, sha, ExitStatus::from_raw(raw), b).is_err());
            assert_eq!(target.path.parent().unwrap().read_dir()?.count(), 0);
        }
        Ok(())
    }

    #[test]
    fn digest_and_single_link_required_before_no_replace_installation() -> Result<()> {
        let root = root()?;
        let dir = root.path().canonicalize()?;
        let tree = "a".repeat(40);
        let target = destination(&dir, &tree)?;
        let path = target.path.clone();
        assert_eq!(
            path,
            dir.join("qualified-workers").join(&tree).join("worker")
        );
        let cancel = AtomicBool::new(false);
        let b = budget(&cancel);
        let ok = ExitStatus::from_raw(0);
        let (file, _) = stage(&path, b)?;
        assert!(publish(file, &target, crate::state::sha("wrong"), ok, b).is_err());
        let (file, sha) = stage(&path, b)?;
        let alias = dir.join("alias");
        fs::hard_link(file.path(), &alias)?;
        assert!(publish(file, &target, sha, ok, b).is_err());
        assert_eq!(alias.metadata()?.mode() & 0o7777, 0o600);
        let (file, sha) = stage(&path, b)?;
        let (race, other) = stage(&path, b)?;
        let bound = publish(file, &target, sha, ok, b)?;
        assert_eq!(bound.path, path);
        let before = path.symlink_metadata()?;
        assert_eq!(before.mode() & 0o7777, 0o500);
        assert_eq!(before.nlink(), 1);
        assert!(publish(race, &target, other, ok, b).is_err());
        assert_eq!(before.ino(), path.symlink_metadata()?.ino());
        bound.executable()?;
        Ok(())
    }

    #[test]
    fn restart_requires_a_fresh_successful_matching_build_and_keeps_original_inode() -> Result<()> {
        let root = root()?;
        let dir = root.path().canonicalize()?;
        let tree = "b".repeat(40);
        let cancel = AtomicBool::new(false);
        let b = budget(&cancel);
        let ok = ExitStatus::from_raw(0);
        let first = destination(&dir, &tree)?;
        let (file, sha) = stage(&first.path, b)?;
        let original = publish(file, &first, sha, ok, b)?;
        let retry = destination(&dir, &tree)?;
        let stamp = retry.previous.as_ref().unwrap();
        for raw in [256, 9] {
            let (file, sha) = stage(&retry.path, b)?;
            assert!(publish(file, &retry, sha, ExitStatus::from_raw(raw), b).is_err());
        }
        let (file, sha) = stage(&retry.path, b)?;
        cancel.store(true, Ordering::Release);
        assert!(publish(file, &retry, sha, ok, b).is_err());
        cancel.store(false, Ordering::Release);
        let mut changed = fixture();
        changed[100] ^= 1;
        let mut file = NamedTempFile::new_in(retry.path.parent().unwrap())?;
        let other = receive(&changed[..], file.as_file_mut(), b)?;
        assert!(publish(file, &retry, other, ok, b).is_err());
        let (file, sha) = stage(&retry.path, b)?;
        assert_ne!(file.as_file().metadata()?.ino(), stamp.inode);
        assert_eq!(publish(file, &retry, sha, ok, b)?, original);
        assert_eq!(installed(&original.path)?, retry.previous);
        assert_eq!(original.path.parent().unwrap().read_dir()?.count(), 1);
        Ok(())
    }

    #[test]
    fn restart_rejects_aliases_permissions_and_even_identical_replacements() -> Result<()> {
        let root = root()?;
        let dir = root.path().canonicalize()?;
        let tree = "c".repeat(40);
        let cancel = AtomicBool::new(false);
        let b = budget(&cancel);
        let ok = ExitStatus::from_raw(0);
        let first = destination(&dir, &tree)?;
        let path = &first.path;
        let (file, sha) = stage(path, b)?;
        publish(file, &first, sha, ok, b)?;
        let alias = dir.join("alias");
        fs::hard_link(path, &alias)?;
        assert!(destination(&dir, &tree).is_err());
        fs::remove_file(&alias)?;
        for mode in [0o400, 0o555, 0o700, 0o4500] {
            fs::set_permissions(path, Permissions::from_mode(mode))?;
            assert!(destination(&dir, &tree).is_err());
        }
        fs::set_permissions(path, Permissions::from_mode(0o500))?;
        let retry = destination(&dir, &tree)?;
        let (file, sha) = stage(path, b)?;
        fs::rename(path, &alias)?;
        symlink(&alias, path)?;
        assert!(destination(&dir, &tree).is_err());
        fs::remove_file(path)?;
        fs::copy(&alias, path)?;
        let replacement = installed(path)?.unwrap();
        assert_ne!(replacement.inode, retry.previous.as_ref().unwrap().inode);
        assert!(publish(file, &retry, sha, ok, b).is_err());
        assert_eq!(installed(path)?, Some(replacement));
        let retry = destination(&dir, &tree)?;
        let (file, sha) = stage(path, b)?;
        fs::set_permissions(dir.join("qualified-workers"), Permissions::from_mode(0o750))?;
        assert!(publish(file, &retry, sha, ok, b).is_err());
        assert_eq!(installed(path)?, retry.previous);
        Ok(())
    }
}
