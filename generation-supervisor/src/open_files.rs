//! Open-file limits for Agave replay. Setup can run in a different shell from the
//! controller, and a systemd scope inherits limits from its launcher.
use std::{fs, io};

const NR_OPEN: &str = "/proc/sys/fs/nr_open";

#[derive(Clone, Copy)]
pub enum Launcher {
    Shell,
    Controller,
}

pub(crate) fn maximum() -> io::Result<libc::rlim_t> {
    fs::read_to_string(NR_OPEN)?
        .trim()
        .parse::<libc::rlim_t>()
        .ok()
        .filter(|n| *n > 0 && *n <= i32::MAX as libc::rlim_t)
        .ok_or_else(|| io::Error::new(io::ErrorKind::InvalidData, "invalid fs.nr_open"))
}

fn observe() -> io::Result<(libc::rlim_t, libc::rlim_t, libc::rlim_t)> {
    let ceiling = maximum()?;
    let mut r = libc::rlimit {
        rlim_cur: 0,
        rlim_max: 0,
    };
    // SAFETY: getrlimit writes a single rlimit and does not retain the pointer.
    if unsafe { libc::getrlimit(libc::RLIMIT_NOFILE, &mut r) } != 0 {
        return Err(io::Error::last_os_error());
    }
    Ok((r.rlim_cur, r.rlim_max, ceiling))
}

pub(crate) fn verify_replay() -> anyhow::Result<()> {
    let (soft, hard, maximum) = observe()?;
    anyhow::ensure!(
        soft == maximum && hard == maximum,
        "Agave replay scope did not apply RLIMIT_NOFILE={maximum}:{maximum} (soft={soft} hard={hard})"
    );
    Ok(())
}

fn guidance(
    launcher: Launcher,
    soft: libc::rlim_t,
    hard: libc::rlim_t,
    max: libc::rlim_t,
) -> String {
    let who = match launcher {
        Launcher::Shell => "current command",
        Launcher::Controller => "controller",
    };
    let observed =
        format!("Agave replay · {who} RLIMIT_NOFILE soft={soft} hard={hard} fs.nr_open={max}");
    if soft >= max && hard >= max {
        return format!("{observed}. Verify the worker inherits these limits.");
    }
    let reason = if hard < max {
        "The hard limit may prevent opening all snapshot files."
    } else {
        "The soft limit is low. An updated replay node can raise it within the hard limit."
    };
    let (where_to_run, pid) = match launcher {
        Launcher::Shell => (
            "In the shell that will start the controller, run",
            "\"$$\"".to_owned(),
        ),
        Launcher::Controller => (
            "After confirming this PID still owns the campaign, run",
            std::process::id().to_string(),
        ),
    };
    // Raising the hard cap requires privilege. Do not reduce higher limits.
    let command = if hard > max {
        "Check why the inherited hard limit exceeds fs.nr_open before changing it.".to_owned()
    } else {
        let prefix = if hard < max { "sudo " } else { "" };
        format!("{where_to_run}\n  {prefix}/usr/bin/prlimit --pid {pid} --nofile={max}:{max}")
    };
    format!(
        "WARNING · {observed}. {reason}\nPID 1 Agave replay scopes automatically set and verify both limits at {max}. For inherited limits only, use the fallback below.\n{command}\nFor inherited service limits, use LimitNOFILE={max}:{max} where the manager permits it. Check /proc/<worker-pid>/limits after launch. Existing workers keep their limits."
    )
}

pub fn report(epoch: u64, launcher: Launcher) {
    if !crate::replay::modern_epoch(epoch) {
        return;
    }
    match observe() {
        Ok((soft, hard, maximum)) => eprintln!("{}", guidance(launcher, soft, hard, maximum)),
        Err(e) => eprintln!(
            "WARNING · Cannot verify Agave replay open-file limits ({e}). Check {NR_OPEN} and /proc/self/limits before replay."
        ),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn setup_prints_shell_command_with_real_kernel_maximum() {
        for limit in [1000000, 1048576, 2147483584] {
            let message = guidance(Launcher::Shell, 4096, 524288, limit);
            assert!(message.contains("WARNING"));
            assert!(message.contains("automatically set and verify"));
            assert!(message.contains("soft=4096 hard=524288"));
            assert!(message.contains(&format!(
                "sudo /usr/bin/prlimit --pid \"$$\" --nofile={limit}:{limit}"
            )));
            assert!(message.contains(&format!("LimitNOFILE={limit}:{limit}")));
        }
    }

    #[test]
    fn controller_names_its_process_and_soft_only_needs_no_sudo() {
        let message = guidance(Launcher::Controller, 1024, 1048576, 1048576);
        assert!(message.contains(&format!(
            "--pid {} --nofile=1048576:1048576",
            std::process::id()
        )));
        assert!(!message.contains("sudo"));
        assert!(!message.contains("$$"));
        assert!(guidance(Launcher::Controller, 4096, 524288, 1048576).contains("sudo "));
    }

    #[test]
    fn do_not_lower_limits_or_run_a_command() {
        for (soft, hard) in [(100, 100), (200, 200), (32, 200)] {
            let message = guidance(Launcher::Shell, soft, hard, 100);
            assert_eq!(message.contains("WARNING"), soft < 100);
            assert!(!message.contains("prlimit"));
        }
        let (soft, hard, maximum) = observe().unwrap();
        assert!(soft <= hard && maximum > 0);
        assert_eq!(verify_replay().is_ok(), soft == maximum && hard == maximum);
        report(1000, Launcher::Shell);
        assert_eq!((soft, hard, maximum), observe().unwrap());
    }
}
