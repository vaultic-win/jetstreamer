//! The validator is observed only. The caller independently verifies the boot.
use anyhow::{Context, Result, bail, ensure};
use std::{
    cell::Cell,
    fs::{self, File},
    io::{self, Read},
    os::{
        fd::{AsRawFd, FromRawFd, OwnedFd},
        unix::fs::{MetadataExt, OpenOptionsExt},
    },
    process::{Child, Command, ExitStatus, Stdio},
    thread,
    time::{Duration, Instant},
};

const UNIT: &str = "foundation-agave-450-mainnet-no-vote.service";
const MANAGER_PERIOD: Duration = Duration::from_secs(5);
const MANAGER_TIMEOUT: Duration = Duration::from_millis(500);

struct Expected {
    iid: String,
    pid: u32,
    ticks: u64,
}

impl Expected {
    fn from_plan(unit: &str, iid: &str, pid: u32, ticks: u64) -> Result<Self> {
        ensure!(
            unit == UNIT
                && (2..=i32::MAX as u32).contains(&pid)
                && ticks > 0
                && iid.len() == 32
                && iid.bytes().any(|b| b != b'0')
                && iid.bytes().all(|b| matches!(b, b'0'..=b'9' | b'a'..=b'f')),
            "invalid validator identity"
        );
        Ok(Self {
            iid: iid.to_owned(),
            pid,
            ticks,
        })
    }
}

struct Member {
    expected: Expected,
    process: OwnedFd,
    pgrp: u32,
}

impl Member {
    fn bind(expected: Expected) -> Result<Self> {
        let pid = expected.pid;
        // SAFETY: pidfd_open with zero flags returns a new descriptor or -1.
        let raw = unsafe { libc::syscall(libc::SYS_pidfd_open, pid, 0) };
        if raw < 0 {
            return Err(io::Error::last_os_error()).context("open validator pidfd");
        }
        // SAFETY: ownership of the successful syscall's descriptor passes to us.
        let process = unsafe { OwnedFd::from_raw_fd(raw as i32) };

        Ok(Self {
            process,
            pgrp: read_process(&expected)?,
            expected,
        })
    }

    fn check(&self) -> Result<()> {
        ensure!(poll_now(&self.process)? == 0, "validator member exited");
        ensure!(
            read_process(&self.expected)? == self.pgrp,
            "validator process group changed"
        );
        ensure!(
            poll_now(&self.process)? == 0,
            "validator exited during observation"
        );
        Ok(())
    }
}

pub(crate) struct Validator {
    main: Member,
    validator: Member,
    cgroup: File,
    last_manager: Cell<Option<Instant>>,
}

impl Validator {
    pub fn start(
        unit: &str,
        iid: &str,
        pid: u32,
        ticks: u64,
        validator_pid: u32,
        validator_ticks: u64,
    ) -> Result<Self> {
        let main = Member::bind(Expected::from_plan(unit, iid, pid, ticks)?)?;
        let validator = Member::bind(Expected::from_plan(
            unit,
            iid,
            validator_pid,
            validator_ticks,
        )?)?;
        let cgroup = File::options()
            .read(true)
            .custom_flags(libc::O_PATH | libc::O_DIRECTORY | libc::O_NOFOLLOW)
            .open(group_path())?;
        let watch = Self {
            main,
            validator,
            cgroup,
            last_manager: Cell::new(None),
        };
        watch.check()?;
        Ok(watch)
    }

    pub fn check(&self) -> Result<()> {
        self.kernel()?;
        let now = Instant::now();
        if self
            .last_manager
            .get()
            .is_none_or(|last| now.duration_since(last) >= MANAGER_PERIOD)
        {
            query_manager(&self.main.expected)?;
            self.kernel()?;
            self.last_manager.set(Some(now));
        }
        Ok(())
    }

    fn kernel(&self) -> Result<()> {
        self.main.check()?;
        self.validator.check()?;
        let held = self.cgroup.metadata()?;
        let named = fs::symlink_metadata(group_path())?;
        ensure!(
            named.is_dir() && (named.dev(), named.ino()) == (held.dev(), held.ino()),
            "validator cgroup replaced"
        );
        Ok(())
    }
}

fn group_path() -> String {
    format!("/sys/fs/cgroup/system.slice/{UNIT}")
}

fn poll_now(fd: &impl AsRawFd) -> io::Result<libc::c_short> {
    let mut event = libc::pollfd {
        fd: fd.as_raw_fd(),
        events: libc::POLLIN,
        revents: 0,
    };
    // SAFETY: one initialized pollfd remains valid for this nonblocking call.
    if unsafe { libc::poll(&mut event, 1, 0) } < 0 {
        return Err(io::Error::last_os_error());
    }
    Ok(event.revents)
}

fn bounded(input: impl Read) -> Result<String> {
    let mut text = String::new();
    input.take(4097).read_to_string(&mut text)?;
    ensure!(
        !text.is_empty() && text.len() <= 4096,
        "validator identity input size"
    );
    Ok(text)
}

fn read_process(pin: &Expected) -> Result<u32> {
    let stat = bounded(File::open(format!("/proc/{}/stat", pin.pid))?)?;
    let cgroup = bounded(File::open(format!("/proc/{}/cgroup", pin.pid))?)?;
    process_group(pin, &stat, &cgroup)
}

fn process_group(pin: &Expected, stat: &str, cgroup: &str) -> Result<u32> {
    ensure!(
        cgroup == format!("0::/system.slice/{UNIT}\n"),
        "validator left service cgroup"
    );
    // comm can contain spaces and closing parentheses. Field 3 follows its final ')'.
    let (_, fields) = stat
        .strip_prefix(&format!("{} (", pin.pid))
        .and_then(|s| s.rsplit_once(") "))
        .context("invalid validator stat")?;
    let mut fields = fields.split_ascii_whitespace();
    ensure!(
        matches!(fields.next(), Some("R" | "S" | "D" | "I")),
        "validator is not live"
    );
    let pgrp = fields
        .nth(1)
        .context("missing validator process group")?
        .parse::<u32>()?;
    // Fields 5 and 22 are the process group and the boot-relative start tick.
    ensure!(
        pgrp > 0 && fields.nth(16) == Some(pin.ticks.to_string().as_str()),
        "validator start or group changed"
    );
    Ok(pgrp)
}

fn wait_until(child: &mut Child, until: Instant) -> io::Result<Option<ExitStatus>> {
    while Instant::now() < until {
        if let Some(status) = child.try_wait()? {
            return Ok(Some(status));
        }
        thread::sleep(Duration::from_millis(5));
    }
    Ok(None)
}

fn query_manager(pin: &Expected) -> Result<()> {
    let until = Instant::now() + MANAGER_TIMEOUT;
    let mut child = Command::new("/usr/bin/systemctl")
        .args([
            "--system",
            "--no-pager",
            "--no-ask-password",
            "show",
            "--property=Id,InvocationID,MainPID,ActiveState,ControlGroup",
            UNIT,
        ])
        .env_clear()
        .env("LC_ALL", "C")
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()?;
    let Some(status) = wait_until(&mut child, until)? else {
        // Only the manager query we spawned can be signalled. Bound cleanup too.
        let _ = child.kill();
        let _ = wait_until(&mut child, Instant::now() + Duration::from_millis(100));
        bail!("validator manager query timed out");
    };
    ensure!(status.success(), "validator manager query failed");
    let pipe = child.stdout.take().context("missing manager pipe")?;
    // Require every writer gone before reading, even if the query leaked its pipe.
    ensure!(
        poll_now(&pipe)? & libc::POLLHUP != 0,
        "manager pipe still open"
    );
    check_manager(pin, &bounded(pipe)?)
}

fn check_manager(pin: &Expected, text: &str) -> Result<()> {
    let expected = [
        format!("Id={UNIT}"),
        format!("InvocationID={}", pin.iid),
        format!("MainPID={}", pin.pid),
        "ActiveState=active".to_owned(),
        format!("ControlGroup=/system.slice/{UNIT}"),
    ];
    ensure!(
        text.lines().count() == expected.len()
            && expected
                .iter()
                .all(|want| text.lines().any(|line| line == want)),
        "validator manager identity changed"
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    const PID: u32 = 2468;
    const TICKS: u64 = 123456;
    const IID: &str = "0123456789abcdef0123456789abcdef";

    #[test]
    fn only_the_service_is_fixed_across_plans() {
        let pin = Expected::from_plan(UNIT, IID, PID, TICKS).unwrap();
        let other = Expected::from_plan(UNIT, &"b".repeat(32), PID + 1, TICKS + 1).unwrap();
        assert_ne!(pin.iid, other.iid);
        assert_eq!((other.pid, other.ticks), (PID + 1, TICKS + 1));
        assert!(Expected::from_plan("other.service", IID, PID, TICKS).is_err());
        for id in [
            "",
            "abc",
            &"0".repeat(32),
            &"x".repeat(32),
            &IID.to_uppercase(),
        ] {
            assert!(Expected::from_plan(UNIT, id, PID, TICKS).is_err());
        }
        for (pid, ticks) in [(0, TICKS), (1, TICKS), (u32::MAX, TICKS), (PID, 0)] {
            assert!(Expected::from_plan(UNIT, IID, pid, ticks).is_err());
        }
    }

    fn stat() -> String {
        // State, parent, pgrp, fields 6..21, start time and two following fields.
        format!(
            "{PID} (name) with ) spaces) S 1 45 {}{TICKS} 8 9\n",
            "0 ".repeat(16)
        )
    }

    #[test]
    fn process_start_and_exact_unified_membership() {
        let pin = Expected::from_plan(UNIT, IID, PID, TICKS).unwrap();
        let group = format!("0::/system.slice/{UNIT}\n");
        assert_eq!(process_group(&pin, &stat(), &group).unwrap(), 45);
        for other in [
            stat().replace(&PID.to_string(), "1"),
            stat().replace(&TICKS.to_string(), "0"),
            stat().replace(" S ", " Z "),
            stat().replace(" S ", " T "),
            stat().replace(" 45 ", " 0 "),
            stat().replace(" 45 ", " bad "),
            stat().replace(") S ", " S "),
            format!("{PID} (truncated) S 1 45"),
        ] {
            assert!(process_group(&pin, &other, &group).is_err());
        }
        for other in [
            group.replace("0::", "1::"),
            group.replace(".service", ".service/subgroup"),
            format!("{group}{group}"),
            group.replace(UNIT, "other.service"),
        ] {
            assert!(process_group(&pin, &stat(), &other).is_err());
        }
    }

    #[test]
    fn manager_fields_are_exact_unique_and_order_independent() {
        let pin = Expected::from_plan(UNIT, IID, PID, TICKS).unwrap();
        let ok = format!(
            "ActiveState=active\nMainPID={PID}\nControlGroup=/system.slice/{UNIT}\nId={UNIT}\nInvocationID={IID}\n"
        );
        check_manager(&pin, &ok).unwrap();
        for other in [
            ok.replace("=active", "=inactive"),
            ok.replace(IID, "00000000000000000000000000000000"),
            ok.replace(&PID.to_string(), "0"),
            ok.replace("Id=", "Alias="),
            ok.replace("/system.slice/", "/other.slice/"),
            ok.replace("ActiveState=active\n", ""),
            ok.replace("ActiveState=active", &format!("MainPID={PID}")),
            format!("{ok}MainPID={PID}\n"),
            format!("{ok}Description=unexpected\n"),
        ] {
            assert!(check_manager(&pin, &other).is_err());
        }
    }

    #[test]
    fn inputs_have_a_byte_limit() {
        assert!(bounded(&b""[..]).is_err());
        assert_eq!(bounded(&[b'x'; 4096][..]).unwrap().len(), 4096);
        assert!(bounded(&[b'x'; 4097][..]).is_err());
        assert!(bounded(&[0xff][..]).is_err());
    }
}
