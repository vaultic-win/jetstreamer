//! Never execute a diff in the operator checkout. Git receives only a plain,
//! single-file unified diff. The test sees a sealed source bind and disposable
//! build directory in a fresh, unprivileged, networkless PID/mount namespace.
use super::*;
use crate::storage::{Kind, Phase as StoragePhase, Store};
use rusqlite::OpenFlags;
use std::{
    fs,
    io::Write,
    os::unix::{fs::MetadataExt, process::CommandExt},
    path::Path,
    process::{Command, Stdio},
    time::Duration,
};

pub(super) fn target<'a>(cfg: &'a Config, diff: &str) -> Result<&'a str> {
    ensure!(
        diff.len() <= 24 * 1024
            && diff.ends_with('\n')
            && !diff
                .chars()
                .any(|c| c.is_control() && !matches!(c, '\n' | '\t')),
        "invalid diff bytes"
    );
    let mut lines = diff.lines();
    let name = lines
        .next()
        .and_then(|l| l.strip_prefix("--- a/"))
        .context("single source change required")?;
    let path = cfg
        .allowed_files
        .iter()
        .find(|s| s.as_str() == name && EDITABLE.contains(&name))
        .context("forbidden path")?;
    ensure!(
        lines.next() == Some(&format!("+++ b/{name}")),
        "file creation, deletion or rename denied"
    );
    let mut hunks = 0;
    let mut changes = 0;
    for line in lines {
        ensure!(line.len() <= 2048, "oversized line");
        if line.starts_with("@@ -") && line.contains(" +") && line.contains(" @@") {
            hunks += 1;
            continue;
        }
        ensure!(
            hunks > 0
                && line.starts_with([' ', '+', '-'])
                && !line.starts_with("---")
                && !line.starts_with("+++"),
            "unexpected diff syntax"
        );
        if !line.starts_with(' ') {
            changes += 1;
            // These lexical checks reduce obvious bad proposals. Only OS
            // isolation and a separate release review confer any authority.
            let text = line.to_ascii_lowercase();
            ensure!(
                ![
                    "#[test",
                    "#[cfg",
                    "#[ignore",
                    "mod tests",
                    "unsafe",
                    "std::process",
                    "std::net",
                    "std::fs",
                    "libc::",
                    "include!",
                    "include_str!",
                    "include_bytes!",
                    "env!(",
                    "option_env!",
                    "assert!",
                    "assert_eq!",
                    "Command::new",
                    "/proc/",
                    "/sys/",
                    "extern \"",
                    "global_asm!"
                ]
                .iter()
                .any(|k| text.contains(&k.to_ascii_lowercase())),
                "restricted change"
            );
        }
    }
    ensure!(
        hunks > 0 && hunks <= 16 && (1..=200).contains(&changes),
        "unbounded change"
    );
    Ok(path)
}

fn git(root: &Path) -> Command {
    let mut cmd = Command::new("/usr/bin/git");
    cmd.env_clear()
        .env("PATH", "/usr/bin:/bin")
        .env("GIT_CONFIG_NOSYSTEM", "1")
        .env("GIT_CONFIG_GLOBAL", "/dev/null")
        .env("GIT_TERMINAL_PROMPT", "0")
        .env("GIT_NO_REPLACE_OBJECTS", "1")
        .env("GIT_NO_LAZY_FETCH", "1")
        .args([
            "-c",
            "protocol.allow=never",
            "-c",
            "core.hooksPath=/dev/null",
            "-c",
            "core.fsmonitor=false",
            "-C",
        ])
        .arg(root)
        .stdin(Stdio::null())
        .stderr(Stdio::null());
    cmd
}
pub(super) fn blob(cfg: &Config, file: &str) -> Result<String> {
    ensure!(
        digest(&cfg.revision, 40)
            && (file == ".codex/skills/horizon-r2/SKILL.md" || EDITABLE.contains(&file)),
        "unapproved blob"
    );
    let key = format!("{}:{file}", cfg.revision);
    let size = git(&cfg.repository)
        .args(["cat-file", "-s", &key])
        .output()?;
    ensure!(
        size.status.success()
            && std::str::from_utf8(&size.stdout)?.trim().parse::<usize>()? <= 256 * 1024,
        "blob unavailable"
    );
    let out = git(&cfg.repository)
        .args(["cat-file", "blob", &key])
        .output()?;
    ensure!(
        out.status.success() && out.stdout.len() <= 256 * 1024,
        "blob unavailable"
    );
    Ok(String::from_utf8(out.stdout)?)
}
pub(super) fn release(cfg: &Config, revision: &str, path: &str, expected: &str) -> Result<()> {
    ensure!(
        cfg.repository.canonicalize()? == cfg.repository
            && digest(revision, 40)
            && cfg.allowed_files.iter().any(|p| p == path)
            && digest(expected, 64),
        "invalid enrolled release"
    );
    ensure!(
        git(&cfg.repository)
            .args(["merge-base", "--is-ancestor", &cfg.revision, revision])
            .status()?
            .success(),
        "release does not descend from the tested base"
    );
    let candidate = Config {
        revision: revision.to_owned(),
        ..cfg.clone()
    };
    ensure!(
        sha(blob(&candidate, path)?) == expected,
        "release differs from reviewed source"
    );
    Ok(())
}
fn apply(dir: &Path, file: &str, diff: &str, mode: &str) -> Result<()> {
    let mut cmd = git(dir);
    cmd.args(["apply", "--index", "--whitespace=error-all"]);
    if !mode.is_empty() {
        cmd.arg(mode);
    }
    let mut child = cmd
        .arg(format!("--include={file}"))
        .arg("-")
        .stdin(Stdio::piped())
        .stdout(Stdio::null())
        .spawn()?;
    let write = child
        .stdin
        .take()
        .context("patch pipe")?
        .write_all(diff.as_bytes());
    ensure!(child.wait()?.success(), "invalid patch or workspace");
    write?;
    Ok(())
}

fn workspace(dir: &Path, cfg: &Config, path: &str) -> Result<()> {
    let p = dir.join(path);
    let m = p.symlink_metadata()?;
    ensure!(
        p.canonicalize()? == p
            && m.is_file()
            && m.nlink() == 1
            && m.mode() & 0o7111 == 0
            && fs::read(&p)? == blob(cfg, path)?.as_bytes(),
        "patch base drift"
    );
    // core.symlinks=false turns the historical link into an inert stub.
    // Exclude only the known blob, without ever following a filesystem link.
    let link = "historical-runtime/v1_8_14/worker/src/poh_backend.rs";
    let stub = dir.join(link);
    if stub.try_exists()? {
        let tracked = git(dir)
            .args(["ls-files", "--stage", "--", link])
            .output()?;
        ensure!(
            tracked.status.success()
                && tracked.stdout
                    == format!("120000 dae11c56018576521ff79c928da8869d2fac004a 0\t{link}\n")
                        .as_bytes()
                && stub.canonicalize()? == stub
                && stub.is_file()
                && fs::read(&stub)? == b"../../../v1_8_11/worker/src/poh_backend.rs",
            "unknown historical source stub"
        );
        fs::remove_file(stub)?;
    }
    Ok(())
}

fn command(task: &Task, dir: &Path, package: &str, unit: &str) -> Command {
    let mut cmd = Command::new("/usr/bin/systemd-run");
    cmd.env_clear()
        .env("PATH", "/usr/bin:/bin")
        .env(
            "XDG_RUNTIME_DIR",
            format!("/run/user/{}", unsafe { libc::geteuid() }),
        )
        .args([
            "--user",
            "--scope",
            "--quiet",
            "--collect",
            "--unit",
            unit,
            "--property=CPUQuota=100%",
            "--property=MemoryMax=8G",
            "--property=MemorySwapMax=0",
            "--property=TasksMax=128",
            &format!("--property=RuntimeMaxSec={}", task.cfg.timeout_secs),
            "--",
            "/usr/bin/bwrap",
            "--unshare-user",
            "--unshare-pid",
            "--unshare-net",
            "--unshare-ipc",
            "--unshare-uts",
            "--unshare-cgroup-try",
            "--disable-userns",
            "--die-with-parent",
            "--new-session",
            "--clearenv",
            "--cap-drop",
            "ALL",
            "--ro-bind",
        ])
        .arg(&task.cfg.sandbox_root)
        .args([
            "/",
            "--dev",
            "/dev",
            "--proc",
            "/proc",
            "--size",
            "4294967296",
            "--tmpfs",
            "/tmp",
            "--ro-bind",
        ])
        .arg(dir)
        .args([
            "/src",
            "--size",
            "4096",
            "--tmpfs",
            "/src/.git",
            "--remount-ro",
            "/src/.git",
            "--chdir",
            "/src",
            "--setenv",
            "HOME",
            "/tmp",
            "--setenv",
            "PATH",
            "/usr/bin:/bin",
            "--setenv",
            "CARGO_HOME",
            "/cargo",
            "--setenv",
            "CARGO_TARGET_DIR",
            "/tmp/build",
            "--setenv",
            "CARGO_NET_OFFLINE",
            "true",
            "--",
            "/usr/bin/cargo",
            "test",
            "--frozen",
            "--offline",
            "--lib",
            "-j1",
            "-p",
            package,
            "--",
            "--test-threads=1",
        ])
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null());
    // SAFETY: only async-signal-safe umask and prctl run between fork/exec.
    unsafe {
        cmd.pre_exec(|| {
            libc::umask(0o077);
            if libc::prctl(libc::PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0 {
                return Err(std::io::Error::last_os_error());
            }
            Ok(())
        });
    }
    cmd
}

#[derive(Debug, Serialize)]
pub(super) struct Proof {
    pub passed: bool,
    pub reason: &'static str,
    pub retry_turn: bool,
    pub(super) exhausted_disk: bool,
    pub(super) exhausted_ram: bool,
    pub(super) disk_bytes: u64,
    pub(super) ram_bytes: u64,
    worktree: Option<Uuid>,
    manifest: Option<String>,
    unit: String,
    command_sha: Option<String>,
    postimage: Option<String>,
    exit: Option<i32>,
    group: Option<PathBuf>,
    drained: bool,
    elapsed_ms: u128,
}

// A successful direct command exit is insufficient if descendants outlive
// the runner. The user scope must have the expected limits and be empty.
fn limits(dir: &Path) -> Result<u64> {
    let read =
        |file: &str| -> Result<u64> { Ok(fs::read_to_string(dir.join(file))?.trim().parse()?) };
    let ram = read("memory.max")?;
    ensure!(
        ram == 8u64 << 30 && read("memory.swap.max")? == 0 && read("pids.max")? == 128,
        "missing sandbox resource limits"
    );
    let quota = fs::read_to_string(dir.join("cpu.max"))?
        .split_whitespace()
        .map(str::parse::<u64>)
        .collect::<std::result::Result<Vec<_>, _>>()?;
    ensure!(
        quota.len() == 2 && quota[0] > 0 && quota[0] <= quota[1],
        "missing CPU quota"
    );
    Ok(ram)
}

// Only a kernel OOM event in this worktree's authenticated, unique scope
// is evidence. Hitting memory.high or memory.max alone can be recoverable.
fn observed_oom(group: &Path) -> Option<u64> {
    let events = fs::read_to_string(group.join("memory.events")).ok()?;
    let seen = events.lines().any(|line| {
        let mut fields = line.split_whitespace();
        matches!(fields.next(), Some("oom" | "oom_kill"))
            && fields
                .next()
                .and_then(|v| v.parse::<u64>().ok())
                .is_some_and(|n| n > 0)
            && fields.next().is_none()
    });
    if seen { limits(group).ok() } else { None }
}

// Cargo writes to a private tmpfs. Never treat its diagnostics, exit code,
// or a generic Git error as proof that the host ran out of disk.
fn out_of_disk(error: &anyhow::Error) -> bool {
    matches!(
        error
            .downcast_ref::<std::io::Error>()
            .and_then(|e| e.raw_os_error()),
        Some(libc::ENOSPC | libc::EDQUOT)
    )
}

// The failed worktree may not have a sealed manifest. Count allocated
// blocks, ignoring links and refusing to cross filesystems.
fn disk_usage(dir: &Path) -> std::io::Result<u64> {
    let device = fs::symlink_metadata(dir)?.dev();
    let mut pending = vec![dir.to_owned()];
    let mut seen = std::collections::HashSet::new();
    let mut bytes = 0_u64;
    while let Some(path) = pending.pop() {
        let m = fs::symlink_metadata(&path)?;
        if m.dev() != device || m.is_symlink() || !seen.insert(m.ino()) {
            continue;
        }
        bytes = bytes.saturating_add(m.blocks().saturating_mul(512));
        if m.is_dir() {
            for entry in fs::read_dir(path)? {
                pending.push(entry?.path());
            }
        }
    }
    Ok(bytes)
}

fn empty(group: &Path) -> Result<bool> {
    match fs::read_to_string(group.join("cgroup.events")) {
        Ok(text) => Ok(text.lines().any(|x| x == "populated 0")),
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(!group.try_exists()?),
        Err(e) => Err(e.into()),
    }
}
fn test_scope(cmd: &mut Command, proof: &mut Proof, timeout: u64) -> Result<()> {
    let start = std::time::Instant::now();
    let mut child = cmd.spawn()?;
    let path = format!("/proc/{}/cgroup", child.id());
    let status = loop {
        if proof.group.is_none()
            && let Ok(text) = fs::read_to_string(&path)
            && let Some(name) = text.trim().strip_prefix("0::/")
            && name.ends_with(&format!("/{}", proof.unit))
            && name.split('/').all(|s| !matches!(s, "" | "." | ".."))
        {
            let dir = Path::new("/sys/fs/cgroup").join(name);
            if limits(&dir).is_ok() {
                proof.group = Some(dir);
            }
        }
        // --collect can remove the scope immediately on exit.
        if !proof.exhausted_ram
            && let Some(bytes) = proof.group.as_deref().and_then(observed_oom)
        {
            proof.exhausted_ram = true;
            proof.ram_bytes = bytes;
        }
        if let Some(status) = child.try_wait()? {
            break status;
        }
        if start.elapsed() > Duration::from_secs(timeout + 10)
            || (proof.group.is_none() && start.elapsed() > Duration::from_secs(5))
        {
            let _ = child.kill();
            let _ = child.wait();
            anyhow::bail!("runner timed out or did not enter a qualified scope")
        }
        thread::sleep(Duration::from_millis(20));
    };
    proof.elapsed_ms = start.elapsed().as_millis();
    proof.exit = status.code();
    let group = proof
        .group
        .as_deref()
        .context("no authenticated test scope")?;
    for _ in 0..100 {
        if empty(group)? {
            thread::sleep(Duration::from_millis(20));
            if empty(group)? {
                proof.drained = true;
                return Ok(());
            }
        }
        thread::sleep(Duration::from_millis(50));
    }
    anyhow::bail!("test descendants have not drained")
}

fn image(task: &Task) -> Result<()> {
    ensure!(
        unsafe { libc::geteuid() } != 0,
        "repair sandbox requires unprivileged controller"
    );
    let root = &task.cfg.sandbox_root;
    ensure!(
        root.canonicalize()? == *root
            && root.parent().is_some()
            && !task.campaign.root.starts_with(root)
            && !root.starts_with(&task.campaign.root)
            && !task.db.starts_with(root)
            && !root.starts_with(task.db.parent().context("database")?),
        "sandbox must be distinct"
    );
    for item in ["", "cargo", "usr/bin/cargo", "proc", "tmp", "dev", "src"] {
        let p = root.join(item);
        let meta = p.symlink_metadata()?;
        ensure!(
            meta.uid() == 0
                && meta.mode() & 0o022 == 0
                && p.canonicalize()? == p
                && (if item == "usr/bin/cargo" {
                    meta.is_file() && meta.mode() & 0o111 != 0
                } else {
                    meta.is_dir()
                }),
            "untrusted repair image"
        );
    }
    for forbidden in [
        "home",
        "root",
        "run",
        "var/run",
        "cargo/credentials.toml",
        "cargo/credentials",
        ".git",
    ] {
        let p = root.join(forbidden);
        ensure!(
            !p.try_exists()? || (p.is_dir() && p.read_dir()?.next().is_none()),
            "sandbox contains private data"
        );
    }
    Ok(())
}
fn validate(task: &Task, diff: &str, proof: &mut Proof) -> Result<()> {
    task.cfg.validate()?;
    image(task)?;
    let cfg = &task.cfg;
    let path = target(cfg, diff)?;
    let package = path.split('/').next().context("package")?;
    let conn = Connection::open_with_flags(
        &task.db,
        OpenFlags::SQLITE_OPEN_READ_WRITE | OpenFlags::SQLITE_OPEN_NOFOLLOW,
    )?;
    conn.busy_timeout(Duration::from_secs(3))?;
    conn.pragma_update(None, "synchronous", "FULL")?;
    let fence = || -> Result<()> {
        ensure!(
            state::get::<Campaign>(&conn, "campaign")?.as_ref() == Some(&task.campaign)
                && state::get(&conn, "generation")? == Some(task.generation)
                && pending(&conn, &task.ticket)?
                && queue(&conn, &task.ticket.id)?.running == Some(task.generation),
            "stale repair"
        );
        Ok(())
    };
    fence()?;
    let root = task.campaign.root.join(".repair");
    state::private(&root)?;
    // Routine storage maintenance may briefly own this node. Never fall
    // back to an unregistered directory or retain the lock during inference.
    let node = format!("gs-repair-{}", task.campaign.id);
    let start = std::time::Instant::now();
    let store = loop {
        fence()?;
        match Store::open(&conn, &node, &root, task.generation.try_into()?) {
            Ok(store) => break store,
            Err(err)
                if start.elapsed() < Duration::from_secs(10)
                    && err
                        .downcast_ref::<std::io::Error>()
                        .is_some_and(|e| e.kind() == std::io::ErrorKind::WouldBlock) =>
            {
                thread::sleep(Duration::from_millis(150))
            }
            Err(err) => return Err(err),
        }
    };
    ensure!(
        !store
            .sweep_repositories()?
            .iter()
            .any(|r| r.epoch == task.ticket.epoch
                && r.kind == Kind::Worktree
                && r.phase != StoragePhase::Removed),
        "previous epoch checkout pending cleanup"
    );
    fence()?;
    let id = store.allocate_epoch(task.ticket.epoch, Kind::Worktree, &task.ticket.id)?;
    proof.worktree = Some(id);
    proof.unit = format!("gs-repair-{}.scope", id.simple());
    store.plan_repository(id, &cfg.revision, task.turn, diff)?;
    let result = (|| -> Result<()> {
        let dir = store.checkout(id, &cfg.repository, &cfg.revision)?;
        workspace(&dir, cfg, path)?;
        fence()?;
        let check = apply(&dir, path, diff, "--check");
        if check.as_ref().is_err_and(out_of_disk) {
            return check;
        }
        if check.is_ok() {
            apply(&dir, path, diff, "")?;
            let patched = fs::read(dir.join(path))?;
            ensure!(patched != blob(cfg, path)?.as_bytes(), "empty diff");
            proof.postimage = Some(sha(&patched));
            let mut cmd = command(task, &dir, package, &proof.unit);
            proof.command_sha = Some(sha(serde_json::to_vec(
                &cmd.get_args().collect::<Vec<_>>(),
            )?));
            // Freeze the exact tested postimage before handing out the
            // read-only bind. No reverse patch or Git cleanup is necessary.
            proof.manifest = Some(store.close(id)?);
            fence()?;
            test_scope(&mut cmd, proof, cfg.timeout_secs)?;
            proof.passed = proof.exit == Some(0) && !proof.exhausted_ram;
            proof.retry_turn = proof.exit == Some(101) && !proof.exhausted_ram;
            proof.reason = if proof.exhausted_ram {
                "The isolated test scope recorded an out-of-memory event"
            } else if proof.passed {
                "Offline tests passed. Review the patch and qualify a replacement release"
            } else if proof.retry_turn {
                "Offline Rust tests failed. Revise the proposed source fix"
            } else {
                "Isolated test failed or sandbox unavailable. Inspect the controller's repair evidence"
            };
        } else {
            proof.reason = "Diff does not apply to the pinned source";
            // git apply --check returned without spawning a compiler.
            proof.drained = true;
            proof.retry_turn = true;
        }
        fence()?;
        if proof.manifest.is_none() {
            proof.manifest = Some(store.close(id)?);
        }
        Ok(())
    })();
    if let Err(err) = &result {
        proof.passed = false;
        proof.retry_turn = false;
        if out_of_disk(err)
            && let Ok(dir) = store.path(id)
        {
            proof.disk_bytes = disk_usage(&dir).unwrap_or_default();
        }
    }
    state::evidence(
        &conn,
        task.ticket.epoch,
        "repair_worktree",
        &json!({"ticket":task.ticket.id,"revision":cfg.revision,"worktree":id,
            "diff":diff,"diff_sha":sha(diff),"evidence":proof,"interrupted":result.is_err()}),
    )?;
    let swept = store.sweep_repositories();
    result?;
    ensure!(
        swept?
            .iter()
            .any(|r| r.id == id && r.phase == StoragePhase::Removed),
        "repair repository cleanup pending"
    );
    Ok(())
}
pub(super) fn exercise(task: &Task, diff: &str) -> Proof {
    let mut p = Proof {
        passed: false,
        retry_turn: false,
        exhausted_disk: false,
        exhausted_ram: false,
        disk_bytes: 0,
        ram_bytes: 0,
        reason: "",
        worktree: None,
        manifest: None,
        unit: String::new(),
        command_sha: None,
        postimage: None,
        exit: None,
        group: None,
        drained: false,
        elapsed_ms: 0,
    };
    if let Err(err) = validate(task, diff, &mut p) {
        p.reason = if out_of_disk(&err) {
            p.exhausted_disk = true;
            if let Some(id) = p.worktree {
                let dir = task
                    .campaign
                    .root
                    .join(".repair")
                    .join(format!("epoch-{}", task.ticket.epoch))
                    .join(id.to_string());
                p.disk_bytes = disk_usage(&dir).unwrap_or(p.disk_bytes);
            }
            "The repair workspace exhausted available disk or quota"
        } else {
            "Sandbox or worktree validation failed. Review preserved evidence"
        };
        p.passed = false;
        p.retry_turn = false;
    }
    p
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn scoped_limits_and_drain_require_real_values() {
        let temp = tempfile::tempdir().unwrap();
        let p = temp.path();
        for (key, value) in [
            ("memory.max", "8589934592"),
            ("memory.swap.max", "0"),
            ("cpu.max", "100000 100000"),
            ("pids.max", "128"),
            ("cgroup.events", "populated 1\nfrozen 0\n"),
        ] {
            fs::write(p.join(key), value).unwrap();
        }
        limits(p).unwrap();
        assert_eq!(observed_oom(p), None);
        let events = p.join("memory.events");
        for text in [
            "max 1",
            "oom_kill 0",
            "oom -1",
            "oom 1 extra",
            "oom_group_kill 1",
        ] {
            fs::write(&events, text).unwrap();
            assert_eq!(observed_oom(p), None);
        }
        for text in ["oom 1", "oom 0\noom_kill 2\n"] {
            fs::write(&events, text).unwrap();
            assert_eq!(observed_oom(p), Some(8 << 30));
        }
        assert!(!empty(p).unwrap());
        fs::write(p.join("cgroup.events"), "populated 0\nfrozen 0\n").unwrap();
        assert!(empty(p).unwrap());
        for key in ["memory.max", "memory.swap.max", "cpu.max", "pids.max"] {
            let path = p.join(key);
            let original = fs::read(&path).unwrap();
            fs::write(&path, "max").unwrap();
            assert!(limits(p).is_err());
            assert_eq!(observed_oom(p), None);
            fs::write(&path, original).unwrap();
        }
    }

    #[test]
    fn disk_requires_kernel_error_and_measures_only_worktree_inodes() -> Result<()> {
        for code in [libc::ENOSPC, libc::EDQUOT] {
            let err = anyhow::Error::from(std::io::Error::from_raw_os_error(code));
            assert!(out_of_disk(&err.context("worktree")));
        }
        assert!(!out_of_disk(&anyhow::anyhow!("No space left on device")));
        assert!(!out_of_disk(
            &std::io::Error::from_raw_os_error(libc::EIO).into()
        ));
        let temp = tempfile::tempdir()?;
        let dir = temp.path().join("work");
        fs::create_dir(&dir)?;
        fs::write(dir.join("data"), [1; 4096])?;
        fs::hard_link(dir.join("data"), dir.join("alias"))?;
        std::os::unix::fs::symlink(temp.path(), dir.join("external"))?;
        let expected = fs::metadata(&dir)?.blocks() + fs::metadata(dir.join("data"))?.blocks();
        assert_eq!(disk_usage(&dir)?, expected * 512);
        Ok(())
    }

    #[test]
    fn real_git_apply_and_reverse_in_disposable_index() {
        let temp = tempfile::tempdir().unwrap();
        let dir = temp.path();
        assert!(
            git(dir)
                .args(["init", "--quiet"])
                .status()
                .unwrap()
                .success()
        );
        let name = EDITABLE[0];
        let p = dir.join(name);
        fs::create_dir_all(p.parent().unwrap()).unwrap();
        let before = "fn f(){\n    let i=1;\n}\n";
        fs::write(&p, before).unwrap();
        assert!(
            git(dir)
                .args(["add", "--", name])
                .status()
                .unwrap()
                .success()
        );
        let diff = format!(
            "--- a/{name}\n+++ b/{name}\n@@ -1,3 +1,3 @@\n fn f(){{\n-    let i=1;\n+    let i=2;\n }}\n"
        );
        apply(dir, name, &diff, "--check").unwrap();
        apply(dir, name, &diff, "").unwrap();
        assert_eq!(fs::read_to_string(&p).unwrap(), before.replace("=1", "=2"));
        assert!(apply(dir, name, &diff, "--check").is_err());
        apply(dir, name, &diff, "--reverse").unwrap();
        assert_eq!(fs::read_to_string(&p).unwrap(), before);
    }
}
