//! Offline, per-proposal build and regression check. The runner gets an
//! exported tree, never a Git worktree, controller home or authentication.
mod historical;
mod qualified;
pub(super) use qualified::qualify;
pub(crate) use qualified::release_path;

use super::{Config, goal::Focus};
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
use std::{
    fs::{self, OpenOptions},
    io::{Read, Write},
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::Path,
    process::{Command, Stdio},
    sync::atomic::{AtomicBool, Ordering},
    thread,
    time::{Duration, Instant},
};
use uuid::Uuid;

const TIMEOUT: u64 = 1800;
const REGISTRY: &str = "/home/ubuntu/.cargo/registry";
const INDEX: &str = "index.crates.io-1949cf8c6b5b557f";

// Keep the allowed input paths in goal::Focus. In particular, cargo test
// --lib for node would silently skip both editable historical modules.
fn target(file: &str) -> Option<&'static str> {
    use Focus::*;
    let focus = Focus::ALL
        .iter()
        .copied()
        .find(|focus| focus.source().0 == file)?;
    Some(match focus {
        Replay | Exchange | Response => "-p jetstreamer-node --bin jetstreamer-node",
        Reader => "-p jetstreamer-firehose --lib",
        Delivery => "-p jetstreamer-r2 --bin jetstreamer-r2",
        Guard => "--manifest-path generation-supervisor/Cargo.toml --lib",
        _ if file == "jetstreamer-horizon/src/message_instructions.rs" => {
            "-p jetstreamer-horizon --lib"
        }
        _ => historical::target(file)?,
    })
}

pub(super) fn worker_receipt(file: &str) -> Option<(&'static str, Value)> {
    let suite = target(file)?;
    Some((suite, historical::for_suite(suite)?.receipt()))
}

fn clean(program: &str) -> Command {
    let mut cmd = Command::new(program);
    cmd.env_clear()
        .env("PATH", "/usr/bin:/bin")
        .env(
            "XDG_RUNTIME_DIR",
            format!("/run/user/{}", unsafe { libc::geteuid() }),
        )
        .current_dir("/")
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null());
    cmd
}

fn bind_source(path: &Path) -> Result<&str> {
    let text = path.to_str().context("mount path")?;
    ensure!(
        path.is_absolute()
            && path.parent().is_some()
            && text
                .bytes()
                .all(|b| b.is_ascii_alphanumeric() || b"/._-".contains(&b))
            && path.canonicalize()?.as_os_str() == path.as_os_str()
            && path.is_dir(),
        "unsafe mount source"
    );
    Ok(text)
}

fn inputs<'a>(cfg: &'a Config, checkout: &Path, samples: &Path) -> Result<&'a Path> {
    let uid = unsafe { libc::geteuid() };
    let lanes = cfg.root.join("lane-agents");
    ensure!(
        uid != 0 && cfg.rustfmt.file_name().is_some_and(|n| n == "rustfmt"),
        "runner identity"
    );
    for p in [checkout, samples] {
        bind_source(p)?;
        let meta = fs::metadata(p)?;
        ensure!(
            p.starts_with(&lanes)
                && meta.uid() == uid
                && meta.mode() & 0o022 == 0
                && !p.join(".git").try_exists()?,
            "private input required"
        );
    }
    ensure!(
        !samples.starts_with(checkout) && !checkout.starts_with(samples),
        "overlapping inputs"
    );
    let sample_parent = samples.parent().context("sample root")?;
    let lane = sample_parent.strip_prefix(&lanes)?;
    let mut parts = lane.iter();
    let epoch = parts
        .next()
        .and_then(|s| s.to_str())
        .and_then(|s| s.strip_prefix("epoch-"));
    ensure!(
        epoch.is_some_and(|s| !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit()))
            && parts.next().is_some_and(|s| s == "scratch")
            && parts.next().is_some()
            && samples.file_name().is_some_and(|s| s == "samples")
            && checkout.starts_with(sample_parent),
        "different proposal workspaces"
    );
    let toolchain = cfg
        .rustfmt
        .parent()
        .and_then(Path::parent)
        .context("toolchain")?;
    tools(toolchain)?;
    Ok(toolchain)
}

fn tools(toolchain: &Path) -> Result<()> {
    let uid = unsafe { libc::geteuid() };
    bind_source(toolchain)?;
    for tool in ["cargo", "rustc", "rustfmt"] {
        let file = toolchain.join("bin").join(tool);
        let meta = file.symlink_metadata()?;
        ensure!(
            meta.is_file()
                && (meta.uid() == uid || meta.uid() == 0)
                && meta.mode() & 0o6022 == 0
                && meta.mode() & 0o111 != 0,
            "untrusted tool"
        );
    }
    Ok(())
}

#[derive(Debug)]
pub(super) struct CodeFailure(pub String);

impl std::fmt::Display for CodeFailure {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(&self.0)
    }
}

impl std::error::Error for CodeFailure {}

// Only constant, controller-selected targets reach the shell. Do not
// forward arbitrary compiler output, source excerpts or paths. Allow a few
// test identifiers and numeric compiler codes/locations for corrective turns.
// Cargo and its build scripts see a fresh HOME. Their only writeable
// filesystem (aside from private devices) is a size-limited tmpfs.
const JOB: &str = concat!(
    r#"
set -eu
test "$$" -eq 1
test ! -e /home/ubuntu
test ! -e /run/user
test ! -e /src/.git
test ! -w /src
test ! -w /samples
test ! -w /toolchain
test ! -w /registry/cache
test ! -w /registry/index
test ! -w /registry/src
test "$(awk 'NR>2 {gsub(":", "", $1); print $1}' /proc/net/dev)" = lo
mkdir -m 700 /tmp/cargo /tmp/home
ln -s /registry /tmp/cargo/registry
cd /src
# Return only a small diagnostic vocabulary. No excerpts, paths, test
# stdout, arbitrary build output, or raw errors leave this namespace.
failure() {
    if grep -q '^error\[E[0-9]\{4\}\]:' "$1"; then
        awk '/^error\[E[0-9]+\]:/{print substr($1,7,5)}
             /^ +--> [^ ]+\.rs:[0-9]+:[0-9]+$/ {n=split($2,v,":"); print "line", v[n-1]}' "$1" | head -6
        exit 41
    fi
    if grep -q '^test result: FAILED' "$1"; then
        awk '/^test [A-Za-z0-9_:]+ \.\.\. FAILED$/ {print "test",substr($2,1,120)}' "$1" | head -3
        exit 42
    fi
    exit 40
}
build_and_test() {
cargo build --offline --frozen -j8 "$@" >/tmp/build-log 2>&1 || failure /tmp/build-log
# The node creates tempdirs in its cwd. Keep the export read-only.
# Exercise the edited supervisor and delivery modules without requiring
# access to the host's Git repository, identity or worker accounts.
case "$2" in
    jetstreamer-node)
        mkdir -m700 /tmp/node-tests
        printf '%s\n' 'cd /tmp/node-tests || exit 1' 'exec "$@"' > /tmp/run-test
        export CARGO_TARGET_X86_64_UNKNOWN_LINUX_GNU_RUNNER="/bin/sh /tmp/run-test"
        ;;
    jetstreamer-r2) set -- "$@" supervised:: ;;
    generation-supervisor/Cargo.toml) set -- "$@" repair::incident::tests ;;
esac
cargo test --offline --frozen -j8 "$@" -- --test-threads=1 >/tmp/test-log 2>&1 || failure /tmp/test-log
grep -q '^test result: ok\. [1-9]' /tmp/test-log
}
"#,
    include_str!("merge_tests/worker.sh"),
    r#"
if [ -n "${WORKER_LOCK:-}" ]; then
    historical_worker "$@"
else
    build_and_test "$@"
fi
unset CARGO_TARGET_X86_64_UNKNOWN_LINUX_GNU_RUNNER
cargo test --offline --frozen -j8 -p jetstreamer-horizon --example verify_archive --example reencode_archive -- --test-threads=1 >/tmp/archive-log 2>&1 || failure /tmp/archive-log
grep -q '^test result: ok\. [1-9]' /tmp/archive-log
cargo build --offline --frozen -j8 -p jetstreamer-horizon --example verify_samples >/tmp/example-log 2>&1 || failure /tmp/example-log
/tmp/build/debug/examples/verify_samples /samples >/dev/null 2>&1 || exit 43
"#
);

fn sandbox(unit: &str, timeout: u64) -> Result<Command> {
    // Only the manager creates the namespaces. No part of the proposed tree
    // can run with elevated privileges, or influence properties/arguments.
    let uid = unsafe { libc::geteuid() };
    ensure!(
        uid != 0,
        "merge worker requires an unprivileged coordinator"
    );
    let mut cmd = clean("/usr/bin/sudo");
    cmd.args([
        "-n", "/usr/bin/systemd-run", "--pipe", "-p", &format!("User={uid}"), "--quiet", "--collect", "--wait", "--service-type=exec",
        "--expand-environment=no", "--unit", unit,
        "-p", "PrivateUsers=yes",
        "-p", "PrivatePIDs=yes",
        "-p", "PrivateIPC=yes",
        "-p", "PrivateNetwork=yes",
        "-p", "PrivateDevices=yes",
        "-p", "ProtectKernelTunables=yes",
        "-p", "ProtectControlGroups=yes",
        "-p", "ProtectKernelModules=yes",
        "-p", "RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6",
        "-p", "NoNewPrivileges=yes",
        "-p", "RestrictNamespaces=yes",
        "-p", "CapabilityBoundingSet=",
        "-p", "UMask=0077",
        "-p", "LimitCORE=0",
        "-p", "LimitSTACK=64M",
        "-p", "CPUQuota=800%",
        "-p", "Nice=15",
        "-p", "CPUWeight=10",
        "-p", "MemoryMax=24G",
        "-p", "MemorySwapMax=0",
        "-p", "TasksMax=512",
        "-p", "KillMode=control-group",
        "-p", "TimeoutStopSec=5s",
        "-p", &format!("RuntimeMaxSec={timeout}s"),
        "-p", "TemporaryFileSystem=/:ro",
        "-p", "TemporaryFileSystem=/tmp:rw,nosuid,nodev,size=16G,mode=1777",
        "-p", "BindReadOnlyPaths=/usr/bin /usr/libexec /usr/lib /usr/lib64 /usr/include /usr/share /usr/bin:/bin /usr/lib:/lib /usr/lib64:/lib64",
        "-p", "BindReadOnlyPaths=/etc/alternatives /etc/hosts /etc/ssl/certs/ca-certificates.crt",
    ]);
    Ok(cmd)
}

fn command(
    toolchain: &Path,
    checkout: &Path,
    samples: &Path,
    suite: &str,
    unit: &str,
    timeout: u64,
) -> Result<Command> {
    let mut cmd = sandbox(unit, timeout)?;
    for (from, to) in [
        (toolchain, "/toolchain"),
        (checkout, "/src"),
        (samples, "/samples"),
    ] {
        cmd.arg("-p")
            .arg(format!("BindReadOnlyPaths={}:{}", bind_source(from)?, to));
    }
    for kind in ["cache", "index", "src"] {
        let dir = Path::new(REGISTRY).join(kind).join(INDEX);
        cmd.arg("-p").arg(format!(
            "BindReadOnlyPaths={}:/registry/{kind}/{INDEX}",
            bind_source(&dir)?
        ));
    }
    let worker = historical::for_suite(suite);
    if let Some(worker) = worker {
        worker.mounts(&mut cmd)?;
    }
    cmd.args([
        "--",
        "/usr/bin/env",
        "-i",
        "HOME=/tmp/home",
        "PATH=/toolchain/bin:/bin:/usr/bin",
        "RUSTC=/toolchain/bin/rustc",
        "CARGO_HOME=/tmp/cargo",
        "CARGO_NET_OFFLINE=true",
        "CARGO_TARGET_DIR=/tmp/build",
        "CARGO_INCREMENTAL=0",
        "CARGO_PROFILE_TEST_DEBUG=0",
        "CARGO_PROFILE_DEV_DEBUG=0",
        "RUST_MIN_STACK=67108864",
        "TMPDIR=/tmp",
    ]);
    if let Some(worker) = worker {
        worker.variables(&mut cmd);
    }
    cmd.args(["/bin/sh", "-c", JOB, "merge-checks"])
        .args(suite.split_ascii_whitespace());
    Ok(cmd)
}

fn diagnostic(output: &[u8]) -> String {
    let mut result = String::new();
    for line in String::from_utf8_lossy(output).lines().take(6) {
        let valid = line
            .strip_prefix('E')
            .is_some_and(|n| n.len() == 4 && n.bytes().all(|c| c.is_ascii_digit()))
            || line
                .strip_prefix("line ")
                .is_some_and(|n| n.len() <= 7 && n.parse::<u32>().is_ok())
            || line.strip_prefix("test ").is_some_and(|name| {
                !name.is_empty()
                    && name.len() <= 120
                    && super::safe(name)
                    && name
                        .bytes()
                        .all(|c| c.is_ascii_alphanumeric() || b"_:".contains(&c))
            });
        if valid {
            result.push(' ');
            result.push_str(line);
        }
    }
    result
}

fn completed(code: Option<i32>, suite: &str, output: &[u8]) -> Result<()> {
    let hint = diagnostic(output);
    match code {
        Some(0) => Ok(()),
        Some(41) => Err(CodeFailure(format!("Compilation failed for {suite}{hint}")).into()),
        Some(42) => Err(CodeFailure(format!("Regression tests failed for {suite}{hint}")).into()),
        Some(43) => Err(CodeFailure("Archive sample regression failed".into()).into()),
        _ => anyhow::bail!("isolated check worker unavailable"),
    }
}

// Add the trusted, coordinator-authored archive example as a fresh source
// file only in the disposable export. The candidate cannot supply, replace
// or modify it, and neither the index nor the proposal commit includes it.
fn attach_validator(checkout: &Path, samples: &Path) -> Result<()> {
    let examples = checkout.join("jetstreamer-horizon/examples");
    bind_source(&examples)?;
    let src = samples.join("verify_samples.rs");
    let meta = src.symlink_metadata()?;
    ensure!(
        meta.is_file()
            && meta.nlink() == 1
            && (1..=65536).contains(&meta.len())
            && meta.mode() & 0o022 == 0
            && meta.uid() == unsafe { libc::geteuid() },
        "invalid archive validator"
    );
    let mut example = OpenOptions::new()
        .create_new(true)
        .write(true)
        .mode(0o400)
        .open(examples.join("verify_samples.rs"))?;
    example.write_all(&fs::read(src)?)?;
    Ok(())
}

fn stop(unit: &str) {
    if let Ok(mut killer) = clean("/usr/bin/sudo")
        .args(["-n", "/usr/bin/systemctl", "stop", unit])
        .spawn()
    {
        let start = Instant::now();
        while matches!(killer.try_wait(), Ok(None)) && start.elapsed() < Duration::from_secs(8) {
            thread::sleep(Duration::from_millis(50));
        }
        let _ = killer.kill();
        let _ = killer.wait();
    }
}

pub(super) fn run(
    cfg: &Config,
    file: &str,
    tree: &str,
    checkout: &Path,
    samples: &Path,
    cancel: &AtomicBool,
    deadline: Instant,
) -> Result<Value> {
    let suite = target(file).context("unrecognized repair path")?;
    ensure!(
        tree.len() == 40
            && tree
                .bytes()
                .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase()),
        "invalid tree"
    );
    let seconds = deadline
        .saturating_duration_since(Instant::now())
        .as_secs()
        .min(TIMEOUT);
    ensure!(
        !cancel.load(Ordering::Acquire) && seconds > 0,
        "check cancelled"
    );
    let toolchain = inputs(cfg, checkout, samples)?;
    attach_validator(checkout, samples)?;
    let unit = format!("gs-check-{}.service", Uuid::new_v4().simple());
    let mut cmd = command(toolchain, checkout, samples, suite, &unit, seconds)?;
    let start = Instant::now();
    let mut child = cmd
        .stdout(Stdio::piped())
        .spawn()
        .context("cannot start isolated checks")?;
    loop {
        if !cancel.load(Ordering::Acquire) && Instant::now() < deadline {
            match child.try_wait() {
                Ok(Some(status)) => {
                    let mut output = Vec::new();
                    child
                        .stdout
                        .take()
                        .context("check output")?
                        .take(1024)
                        .read_to_end(&mut output)?;
                    completed(status.code(), suite, &output)?;
                    let mut checks = json!({"status":"passed", "tree":tree, "target":suite,
                        "offline":true, "archive_regression":true, "unit":unit,
                        "elapsed_ms":start.elapsed().as_millis()});
                    if let Some(worker) = historical::for_suite(suite) {
                        checks["historical_worker"] = worker.receipt();
                    }
                    return Ok(checks);
                }
                Ok(None) => {
                    thread::sleep(Duration::from_millis(100));
                    continue;
                }
                Err(_) => (),
            }
        }
        let _ = child.kill();
        let _ = child.wait();
        stop(&unit);
        anyhow::bail!("isolated check interrupted");
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_proposal_builds_its_own_target() {
        for focus in Focus::ALL {
            assert!(target(focus.source().0).is_some(), "{focus:?}");
        }
        assert_eq!(
            target("jetstreamer-horizon/src/message_instructions.rs"),
            Some("-p jetstreamer-horizon --lib")
        );
        assert_eq!(
            target("jetstreamer-node/src/historical_replay.rs"),
            Some("-p jetstreamer-node --bin jetstreamer-node")
        );
        assert_eq!(
            target("jetstreamer-node/src/historical.rs"),
            target("jetstreamer-node/src/historical_replay.rs")
        );
        assert_eq!(
            target("jetstreamer-r2/src/supervised.rs"),
            Some("-p jetstreamer-r2 --bin jetstreamer-r2")
        );
        assert_eq!(
            target("jetstreamer-firehose/src/firehose.rs"),
            Some("-p jetstreamer-firehose --lib")
        );
        assert_eq!(
            target("generation-supervisor/src/repair/incident.rs"),
            Some("--manifest-path generation-supervisor/Cargo.toml --lib")
        );
        for file in [
            "Cargo.toml",
            "jetstreamer-node/src/lib.rs",
            "generation-supervisor/src/repair.rs",
            "jetstreamer-r2/src/supervised.rs --all",
        ] {
            assert!(target(file).is_none());
        }
    }

    #[test]
    fn archive_harness_cannot_overwrite_source_or_follow_a_symlink() -> Result<()> {
        let temp = tempfile::tempdir()?;
        let path = temp.path().canonicalize()?;
        let examples = path.join("jetstreamer-horizon/examples");
        fs::create_dir_all(&examples)?;
        let sample = path.join("verify_samples.rs");
        fs::write(&sample, b"fn main() {}")?;
        attach_validator(&path, &path)?;
        assert!(attach_validator(&path, &path).is_err());
        fs::remove_file(examples.join("verify_samples.rs"))?;
        fs::remove_file(&sample)?;
        std::os::unix::fs::symlink("/dev/null", sample)?;
        assert!(attach_validator(&path, &path).is_err());
        Ok(())
    }

    #[test]
    fn diagnostics_exclude_source_paths_and_arbitrary_output() {
        assert_eq!(
            diagnostic(
                b"E0308\nline 41\ntest epochs::tests::verify\n/home/x\ntest --evil\nE1234 message"
            ),
            " E0308 line 41 test epochs::tests::verify"
        );
        assert!(diagnostic(b"test /x\nline 1 message\ntest secret_access_key").is_empty());
    }

    #[test]
    fn launch_failure_is_not_a_code_failure() {
        let suite = target(Focus::Guard.source().0).unwrap();
        assert!(completed(Some(0), suite, b"").is_ok());
        for code in [41, 42, 43] {
            assert!(
                completed(Some(code), suite, b"")
                    .unwrap_err()
                    .is::<CodeFailure>()
            );
        }
        for code in [None, Some(1), Some(40), Some(137), Some(203), Some(226)] {
            assert!(!completed(code, suite, b"").unwrap_err().is::<CodeFailure>());
        }
    }

    #[test]
    fn cancellation_and_bad_trees_cannot_start_a_unit() {
        let cfg = Config {
            root: "/not-present".into(),
            repo: Default::default(),
            revision: String::new(),
            cli: Default::default(),
            cli_hash: String::new(),
            rule_hash: String::new(),
            rustfmt: Default::default(),
        };
        let path = Path::new("/not-present");
        let check = |tree: &str, cancelled, deadline| {
            run(
                &cfg,
                Focus::Reader.source().0,
                tree,
                path,
                path,
                &AtomicBool::new(cancelled),
                deadline,
            )
            .unwrap_err()
            .to_string()
        };
        let future = Instant::now() + Duration::from_secs(60);
        let tree = "a".repeat(40);
        assert_eq!(check(&tree, true, future), "check cancelled");
        assert_eq!(check(&tree, false, Instant::now()), "check cancelled");
        assert_eq!(check("head", false, future), "invalid tree");
        assert_eq!(check(&"F".repeat(40), false, future), "invalid tree");
    }

    #[test]
    fn no_mount_specifier_or_alias_in_source_paths() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let root = tmp.path().canonicalize()?;
        for component in ["bad%u", "bad path", "bad:mount", "bad\\mount"] {
            let dir = root.join(component);
            fs::create_dir(&dir)?;
            assert!(bind_source(&dir).is_err());
        }
        let link = root.join("alias");
        std::os::unix::fs::symlink(root.as_path(), &link)?;
        assert!(bind_source(&link).is_err());
        Ok(())
    }
}
