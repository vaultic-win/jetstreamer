//! Filesystem boundary for both managed Codex entry points. Resolve and pin
//! the policy before fork. Only the child enters the Landlock domain.
use std::{
    fs::{File, OpenOptions},
    io,
    os::{
        fd::{AsRawFd, FromRawFd, OwnedFd},
        unix::{
            fs::{MetadataExt, OpenOptionsExt},
            process::CommandExt,
        },
    },
    path::Path,
    process::Command,
};

// linux/landlock.h. ABI 3 adds TRUNCATE, required even for an existing
// file opened without WRITE_FILE. Handle every earlier bit, including REFER.
const EXECUTE: u64 = 1 << 0;
const WRITE_FILE: u64 = 1 << 1;
const READ_FILE: u64 = 1 << 2;
const READ_DIR: u64 = 1 << 3;
const REMOVE_DIR: u64 = 1 << 4;
const REMOVE_FILE: u64 = 1 << 5;
const MAKE_DIR: u64 = 1 << 7;
const MAKE_REG: u64 = 1 << 8;
const MAKE_SOCK: u64 = 1 << 9;
const MAKE_SYM: u64 = 1 << 12;
const REFER: u64 = 1 << 13;
const TRUNCATE: u64 = 1 << 14;
const IOCTL_DEV: u64 = 1 << 15;
const HOME: u64 = READ_FILE
    | READ_DIR
    | WRITE_FILE
    | MAKE_DIR
    | MAKE_REG
    | MAKE_SYM
    | MAKE_SOCK
    | REMOVE_DIR
    | REMOVE_FILE
    | REFER
    | TRUNCATE;

#[repr(C, packed)]
struct PathBeneath {
    access: u64,
    parent_fd: i32,
}

fn policy() -> io::Result<OwnedFd> {
    // SAFETY: the version query has no attributes. Passing only the first
    // u64 on creation requests filesystem rules and leaves provider HTTPS
    // and DNS available, including on kernels with newer networking ABIs.
    unsafe {
        let abi = libc::syscall(libc::SYS_landlock_create_ruleset, 0usize, 0usize, 1u32);
        if abi < 0 {
            return Err(io::Error::last_os_error());
        }
        if abi < 3 {
            return Err(io::Error::from_raw_os_error(libc::EOPNOTSUPP));
        }
        let handled = if abi >= 5 {
            2 * IOCTL_DEV - 1
        } else {
            IOCTL_DEV - 1
        };
        let fd = libc::syscall(
            libc::SYS_landlock_create_ruleset,
            &handled,
            size_of::<u64>(),
            0u32,
        );
        if fd < 0 {
            return Err(io::Error::last_os_error());
        }
        Ok(OwnedFd::from_raw_fd(fd as i32))
    }
}

fn allow(rules: &OwnedFd, file: &File, access: u64) -> io::Result<()> {
    let attr = PathBeneath {
        access,
        parent_fd: file.as_raw_fd(),
    };
    // SAFETY: the packed 12-byte ABI record and both fds outlive this call.
    if unsafe {
        libc::syscall(
            libc::SYS_landlock_add_rule,
            rules.as_raw_fd(),
            1u32,
            &attr,
            0u32,
        )
    } < 0
    {
        return Err(io::Error::last_os_error());
    }
    Ok(())
}

fn pin(path: &Path) -> io::Result<File> {
    let file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_PATH | libc::O_NOFOLLOW)
        .open(path)?;
    // Check the descriptor actually supplied to Landlock. No symlinked
    // ancestors, relative paths or parent traversal in an agent grant.
    if !path.is_absolute()
        || std::fs::read_link(format!("/proc/self/fd/{}", file.as_raw_fd()))?.as_os_str()
            != path.as_os_str()
    {
        return Err(io::ErrorKind::PermissionDenied.into());
    }
    Ok(file)
}

fn prepare(cli: &Path, home: &Path, work: &Path, scratch: &Path) -> io::Result<OwnedFd> {
    let rules = policy()?;
    let uid = unsafe { libc::geteuid() };
    for path in [home, work, scratch] {
        let dir = pin(path)?;
        let meta = dir.metadata()?;
        if !path.starts_with(home)
            || path.parent().is_none()
            || !meta.is_dir()
            || meta.uid() != uid
            || meta.mode() & 0o7777 != 0o700
        {
            return Err(io::ErrorKind::PermissionDenied.into());
        }
        if path == home {
            allow(&rules, &dir, HOME)?;
        }
    }
    // The caller has already checked the enrolled CLI hash. No other
    // executable, including a copy in the writable workspace, gets EXECUTE.
    let program = pin(cli)?;
    let meta = program.metadata()?;
    if cli.starts_with(home)
        || !meta.is_file()
        || meta.mode() & 0o6022 != 0
        || meta.mode() & 0o111 == 0
        || (meta.uid() != 0 && meta.uid() != uid)
    {
        return Err(io::ErrorKind::PermissionDenied.into());
    }
    allow(&rules, &program, EXECUTE | READ_FILE)?;

    // The enrolled Codex is statically linked. Pin individual public
    // files, including the systemd-resolved target, never /etc or /run.
    for path in [
        "/etc/resolv.conf",
        "/etc/hosts",
        "/etc/nsswitch.conf",
        "/etc/gai.conf",
        "/etc/host.conf",
        "/etc/ssl/certs/ca-certificates.crt",
        "/etc/localtime",
    ] {
        let path = match std::fs::canonicalize(path) {
            Ok(p) => p,
            Err(e) if e.kind() == io::ErrorKind::NotFound => continue,
            Err(e) => return Err(e),
        };
        let public = pin(&path)?;
        let meta = public.metadata()?;
        if !meta.is_file() || meta.mode() & 0o026 != 0o004 {
            return Err(io::ErrorKind::PermissionDenied.into());
        }
        allow(&rules, &public, READ_FILE)?;
    }
    Ok(rules)
}

pub(super) fn confine(cmd: &mut Command, cli: &Path, home: &Path, work: &Path, scratch: &Path) {
    // Keep the command builder infallible for both existing callers. A
    // failed setup must fail spawn, even if a caller retries this Command.
    let prepared =
        prepare(cli, home, work, scratch).map_err(|e| e.raw_os_error().unwrap_or(libc::EACCES));
    let parent = std::process::id() as libc::pid_t;
    // SAFETY: after fork use only raw syscalls and errno. CLOEXEC closes
    // inherited files (which predate Landlock) at exec while preserving
    // the Rust exec-error pipe until then and the three stdio channels.
    unsafe {
        cmd.pre_exec(move || {
            let rules = prepared
                .as_ref()
                .map_err(|&code| io::Error::from_raw_os_error(code))?;
            libc::umask(0o077);
            if libc::prctl(libc::PR_SET_PDEATHSIG, libc::SIGKILL, 0, 0, 0) != 0
                || libc::syscall(
                    libc::SYS_close_range,
                    3u32,
                    u32::MAX,
                    libc::CLOSE_RANGE_CLOEXEC,
                ) != 0
                || libc::prctl(libc::PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0
                || libc::syscall(libc::SYS_landlock_restrict_self, rules.as_raw_fd(), 0u32) != 0
            {
                return Err(io::Error::last_os_error());
            }
            if libc::getppid() != parent {
                return Err(io::Error::from_raw_os_error(libc::ESRCH));
            }
            Ok(())
        });
    }
}

#[cfg(test)]
mod tests {
    use super::super::{Purpose, codex, command, private_home, scratch};
    use super::*;
    use std::{ffi::CString, fs, os::unix::fs::symlink};

    fn c(path: impl AsRef<Path>) -> CString {
        CString::new(path.as_ref().as_os_str().as_encoded_bytes()).unwrap()
    }

    #[test]
    fn child_can_update_own_thread_but_cannot_cross_epoch_boundary() -> anyhow::Result<()> {
        let t = tempfile::tempdir()?;
        let root = t.path().join("state");
        let home = private_home(&root, 231)?;
        let other = private_home(&root, 232)?;
        let tmp = scratch(&root, 231, Purpose::Goal)?;
        let work = home.join("workspace");
        crate::state::private(&work)?;
        let sibling = other.join("thread");
        let outside = t.path().join("supervisor");
        fs::write(&sibling, "sibling")?;
        fs::write(&outside, "outside")?;
        symlink(&other, work.join("escape"))?;
        let cli = Path::new("/usr/bin/false").canonicalize()?;
        let mut cmd = command(&cli, tmp.path());
        cmd.current_dir(&work);
        let inherited = File::open(&outside)?;
        let fd = inherited.as_raw_fd();
        // SAFETY: simulate an inherited non-CLOEXEC file only in this fork.
        unsafe {
            cmd.pre_exec(move || {
                if libc::fcntl(fd, libc::F_SETFD, 0) < 0 {
                    return Err(io::Error::last_os_error());
                }
                Ok(())
            });
        }
        confine(&mut cmd, &cli, &home, &work, tmp.path());
        let permitted = [
            c(&cli),
            c("/etc/hosts"),
            c("/etc/ssl/certs/ca-certificates.crt"),
        ];
        let denied = [
            c(&sibling),
            c(&outside),
            c("escape/thread"),
            c("../../epoch-232/thread"),
            c(format!("/proc/self/fd/{fd}")),
        ];
        let scratch_file = c(tmp.path().join("new"));
        let thread = c(home.join("thread"));
        let escape = c("escape/other");
        let parent = c(&other);
        let cwd = c("proof");
        // Exercise the real child domain before exec. This avoids granting
        // access to a shell or dynamic libraries just to run the tests.
        // SAFETY: all path allocations are complete before fork. The child
        // uses only raw system calls and exits without running destructors.
        unsafe {
            cmd.pre_exec(move || {
                if libc::fcntl(fd, libc::F_GETFD) != libc::FD_CLOEXEC
                    || libc::prctl(libc::PR_GET_NO_NEW_PRIVS, 0, 0, 0, 0) != 1
                {
                    libc::_exit(1);
                }
                for path in &permitted {
                    let read = libc::open(path.as_ptr(), libc::O_RDONLY);
                    if read < 0 {
                        libc::_exit(2);
                    }
                    libc::close(read);
                }
                for path in [&scratch_file, &cwd] {
                    let write = libc::open(path.as_ptr(), libc::O_WRONLY | libc::O_CREAT, 0o600u32);
                    if write < 0 || libc::write(write, b"x".as_ptr().cast(), 1) != 1 {
                        libc::_exit(3);
                    }
                    libc::close(write);
                }
                if libc::rename(scratch_file.as_ptr(), thread.as_ptr()) != 0
                    || libc::open(thread.as_ptr(), libc::O_RDONLY) < 0
                {
                    libc::_exit(4);
                }
                for path in &denied {
                    for mode in [libc::O_RDONLY, libc::O_WRONLY] {
                        if libc::open(path.as_ptr(), mode) != -1
                            || *libc::__errno_location() != libc::EACCES
                        {
                            libc::_exit(5);
                        }
                    }
                }
                if libc::open(parent.as_ptr(), libc::O_RDONLY | libc::O_DIRECTORY) != -1
                    || libc::open(escape.as_ptr(), libc::O_CREAT | libc::O_WRONLY, 0o600u32) != -1
                    || libc::truncate(denied[0].as_ptr(), 0) != -1
                    || libc::link(denied[0].as_ptr(), scratch_file.as_ptr()) != -1
                    || libc::rename(cwd.as_ptr(), escape.as_ptr()) != -1
                    || libc::unlink(denied[0].as_ptr()) != -1
                {
                    libc::_exit(6);
                }
                libc::_exit(0);
            });
        }
        let result = cmd.status()?;
        assert!(result.success(), "child policy check failed at {result}");
        assert_eq!(fs::read(home.join("thread"))?, b"x");
        assert_eq!(fs::read(work.join("proof"))?, b"x");
        assert_eq!(fs::read(&sibling)?, b"sibling");
        assert_eq!(fs::read(&outside)?, b"outside");
        assert!(!other.join("other").try_exists()?);
        Ok(())
    }

    #[test]
    fn invalid_grants_and_other_executables_fail_at_spawn() -> anyhow::Result<()> {
        let t = tempfile::tempdir()?;
        let root = t.path().join("state");
        let home = private_home(&root, 231)?;
        let other = private_home(&root, 232)?;
        let cli = Path::new("/usr/bin/false").canonicalize()?;
        let link = home.join("other");
        symlink(&other, &link)?;
        let expect_denied = |cmd: &mut Command| {
            assert_eq!(
                cmd.spawn().unwrap_err().kind(),
                io::ErrorKind::PermissionDenied
            );
        };
        expect_denied(&mut codex(&cli, &home, &other, &home));
        expect_denied(&mut codex(&cli, &home, &home, &link));
        expect_denied(&mut codex(&cli, &link, &link, &link));
        let copy = home.join("true");
        fs::copy("/usr/bin/true", &copy)?;
        for path in [Path::new("/usr/bin/true"), &copy] {
            let mut cmd = command(path, &home);
            confine(&mut cmd, &cli, &home, &home, &home);
            expect_denied(&mut cmd);
        }
        Ok(())
    }

    #[test]
    fn installed_static_codex_can_parse_app_server_cli_offline() -> anyhow::Result<()> {
        let path = Path::new("/home/ubuntu/.local/bin/codex");
        if !path.try_exists()? {
            return Ok(());
        }
        let cli = path.canonicalize()?;
        let t = tempfile::tempdir()?;
        let root = t.path().join("state");
        let home = private_home(&root, 231)?;
        let tmp = scratch(&root, 231, Purpose::Goal)?;
        // --help exits during argument parsing, before provider setup.
        let output = codex(&cli, &home, &home, tmp.path())
            .args(["app-server", "--help"])
            .output()?;
        assert!(
            output.status.success(),
            "Codex CLI exited {}",
            output.status
        );
        assert!(String::from_utf8_lossy(&output.stdout).contains("app-server"));
        Ok(())
    }

    // No network sockets even if a future app-server version starts a
    // background updater. The test uses only its inherited stdio pipes.
    fn offline(cmd: &mut Command) {
        // SAFETY: confine() sets NO_NEW_PRIVS first. The kernel copies the
        // stack-resident BPF program synchronously, before exec.
        unsafe {
            cmd.pre_exec(|| {
                let op = |code, k, jf| libc::sock_filter { code, jt: 0, jf, k };
                let mut filter = [
                    op((libc::BPF_LD | libc::BPF_W | libc::BPF_ABS) as u16, 0, 0),
                    op(
                        (libc::BPF_JMP | libc::BPF_JEQ | libc::BPF_K) as u16,
                        libc::SYS_socket as u32,
                        1,
                    ),
                    op(
                        libc::BPF_RET as u16,
                        libc::SECCOMP_RET_ERRNO | libc::EPERM as u32,
                        0,
                    ),
                    op(libc::BPF_RET as u16, libc::SECCOMP_RET_ALLOW, 0),
                ];
                let prog = libc::sock_fprog {
                    len: filter.len() as u16,
                    filter: filter.as_mut_ptr(),
                };
                if libc::prctl(libc::PR_SET_SECCOMP, libc::SECCOMP_MODE_FILTER, &prog, 0, 0) != 0 {
                    return Err(io::Error::last_os_error());
                }
                Ok(())
            });
        }
    }

    #[test]
    fn installed_codex_starts_read_only_thread_offline() -> anyhow::Result<()> {
        use crate::recovery::agent::MODEL;
        use serde_json::{Value, json};
        use std::{
            io::{BufRead, BufReader, Write},
            process::{Child, Stdio},
            sync::mpsc::sync_channel,
            time::{Duration, Instant},
        };

        struct Server(Child);
        impl Drop for Server {
            fn drop(&mut self) {
                self.0.stdin.take();
                let _ = self.0.kill();
                let _ = self.0.wait();
            }
        }

        let path = Path::new("/home/ubuntu/.local/bin/codex");
        if !path.try_exists()? {
            return Ok(());
        }
        let cli = path.canonicalize()?;
        let t = tempfile::tempdir()?;
        let root = t.path().join("state");
        let home = private_home(&root, 231)?;
        let work = home.join("workspace");
        crate::state::private(&work)?;
        let tmp = scratch(&root, 231, Purpose::Goal)?;
        let mut cmd = codex(&cli, &home, &work, tmp.path());
        offline(&mut cmd);
        cmd.args(["app-server", "--stdio", "--enable", "goals"]);
        for feature in ["shell_tool", "shell_snapshot", "apps"] {
            cmd.args(["--disable", feature]);
        }
        for setting in [
            r#"model_reasoning_effort="ultra""#,
            r#"model_provider="codex-lb""#,
            r#"model_providers.codex-lb={name="codex-lb",base_url="http://127.0.0.1:1/v1",wire_api="responses",supports_websockets=false}"#,
            r#"approval_policy="never""#,
            r#"sandbox_mode="read-only""#,
            r#"web_search="disabled""#,
            "project_doc_max_bytes=0",
            "agents.enabled=false",
            "analytics.enabled=false",
            "check_for_update_on_startup=false",
            "model_providers.codex-lb.request_max_retries=0",
            "model_providers.codex-lb.stream_max_retries=0",
        ] {
            cmd.args(["-c", setting]);
        }
        let mut server = Server(
            cmd.stdin(Stdio::piped())
                .stdout(Stdio::piped())
                .stderr(Stdio::null())
                .spawn()?,
        );
        let output = server.0.stdout.take().unwrap();
        let input = server.0.stdin.as_mut().unwrap();
        let (send, events) = sync_channel(16);
        std::thread::spawn(move || {
            for line in BufReader::new(output).lines() {
                if send.send(line).is_err() {
                    break;
                }
            }
        });
        let deadline = Instant::now() + Duration::from_secs(15);
        let response = |id: u32| -> anyhow::Result<Value> {
            loop {
                let remaining = deadline
                    .checked_duration_since(Instant::now())
                    .ok_or_else(|| anyhow::anyhow!("app-server timed out"))?;
                let event: Value = serde_json::from_str(&events.recv_timeout(remaining)??)?;
                assert_ne!(event["method"], "turn/started");
                if event.get("id").is_some() {
                    assert_eq!(event["id"], id);
                    assert!(
                        event["result"].is_object(),
                        "RPC {id} failed: {}",
                        event["error"]
                    );
                    return Ok(event["result"].clone());
                }
            }
        };
        writeln!(
            input,
            "{}",
            json!({"id":1,"method":"initialize","params":{
                "clientInfo":{"name":"generation-supervisor","version":env!("CARGO_PKG_VERSION")},
                "capabilities":{"experimentalApi":true}
            }})
        )?;
        response(1)?;
        writeln!(input, "{}", json!({"method":"initialized","params":{}}))?;
        writeln!(
            input,
            "{}",
            json!({"id":2,"method":"thread/start","params":{
                "cwd":work,"model":MODEL,"modelProvider":"codex-lb","approvalPolicy":"never",
                "sandbox":"read-only","developerInstructions":"Offline isolation test.","ephemeral":false
            }})
        )?;
        let result = response(2)?;
        let _: uuid::Uuid = serde_json::from_value(result["thread"]["id"].clone())?;
        assert_eq!(result["model"], MODEL);
        assert_eq!(result["modelProvider"], "codex-lb");
        assert_eq!(result["reasoningEffort"], "ultra");
        assert_eq!(result["approvalPolicy"], "never");
        assert_eq!(result["sandbox"]["type"], "readOnly");
        assert_eq!(result["sandbox"]["networkAccess"], false);
        assert_eq!(result["cwd"], json!(work));
        Ok(())
    }
}
