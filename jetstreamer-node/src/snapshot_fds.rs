//! Linux preflight for Agave's file-backed snapshot storages.
use std::{fs, io, path::Path};

const NR_OPEN: &str = "/proc/sys/fs/nr_open";
// Leave room beyond the current open files for concurrent rebuilds, index
// creation, network connections and logging. This is a startup allowance,
// with future AppendVec growth depending on the replay workload.
const SPARE: libc::rlim_t = 4096;

fn limits() -> Result<libc::rlimit, String> {
    let mut value = libc::rlimit {
        rlim_cur: 0,
        rlim_max: 0,
    };
    // SAFETY: value is writable and getrlimit does not retain the pointer.
    if unsafe { libc::getrlimit(libc::RLIMIT_NOFILE, &mut value) } != 0 {
        return Err(format!(
            "getrlimit(RLIMIT_NOFILE): {}",
            io::Error::last_os_error()
        ));
    }
    Ok(value)
}

fn parse_maximum(raw: &str) -> Result<libc::rlim_t, String> {
    raw.trim()
        .parse::<libc::rlim_t>()
        .ok()
        .filter(|n| *n > 0 && *n <= i32::MAX as libc::rlim_t)
        .ok_or_else(|| format!("invalid descriptor ceiling in {NR_OPEN}"))
}

fn target(
    soft: libc::rlim_t,
    hard: libc::rlim_t,
    maximum: libc::rlim_t,
    required: libc::rlim_t,
) -> Result<libc::rlim_t, String> {
    // A host may have lowered nr_open since launch. Keep an existing higher
    // limit. Never try to resubmit a hard limit above the new kernel ceiling.
    let goal = soft.max(hard.min(maximum));
    if goal < required {
        return Err(format!(
            "Agave snapshot requires RLIMIT_NOFILE >= {required} (soft={soft}, hard={hard}, fs.nr_open={maximum}). Check the storage count and the launching service's LimitNOFILE before retrying"
        ));
    }
    if goal > soft && hard > maximum {
        return Err(format!(
            "RLIMIT_NOFILE hard={hard} exceeds current fs.nr_open={maximum}. Check the launcher limits"
        ));
    }
    Ok(goal)
}

fn count(path: &Path) -> io::Result<libc::rlim_t> {
    fs::read_dir(path)?.try_fold(0, |n, entry| entry.map(|_| n + 1))
}

// Run before unpack, then recheck with the actual storage count. The
// optional archive progress counter can be disabled or skipped on restart.
pub(super) fn prepare(append_vecs: libc::rlim_t) -> Result<(), String> {
    let old = limits()?;
    let held = count(Path::new("/proc/self/fd"))
        .map_err(|e| format!("counting file descriptors for Agave snapshot: {e}"))?;
    let required = append_vecs
        .checked_add(held)
        .and_then(|n| n.checked_add(SPARE))
        .ok_or_else(|| "Agave snapshot descriptor count overflow".to_string())?;
    let maximum = parse_maximum(
        &fs::read_to_string(NR_OPEN).map_err(|e| format!("reading {NR_OPEN}: {e}"))?,
    )?;
    if old.rlim_max < maximum {
        log::warn!(
            "Agave replay inherited RLIMIT_NOFILE hard={} below fs.nr_open={maximum}. Set LimitNOFILE={maximum} on the launcher for future workers",
            old.rlim_max
        );
    }
    let soft = target(old.rlim_cur, old.rlim_max, maximum, required)?;
    if soft != old.rlim_cur {
        let new = libc::rlimit {
            rlim_cur: soft,
            rlim_max: old.rlim_max,
        };
        // SAFETY: new is initialized, and only this process's soft limit changes.
        if unsafe { libc::setrlimit(libc::RLIMIT_NOFILE, &new) } != 0 {
            return Err(format!(
                "raising RLIMIT_NOFILE from {} to {soft} (hard={}): {}",
                old.rlim_cur,
                old.rlim_max,
                io::Error::last_os_error()
            ));
        }
        let effective = limits()?;
        if effective.rlim_cur != soft || effective.rlim_max != old.rlim_max {
            return Err(format!(
                "unexpected RLIMIT_NOFILE after raise: soft={}, hard={}",
                effective.rlim_cur, effective.rlim_max
            ));
        }
    }
    log::info!(
        "Agave snapshot RLIMIT_NOFILE: soft={} -> {soft} hard={} fs.nr_open={maximum} open={held} appendvecs={append_vecs} spare={SPARE}",
        old.rlim_cur,
        old.rlim_max
    );
    Ok(())
}

pub(super) fn check_farm(hardlinks: &Path) -> Result<(), String> {
    // Visit the snapshot link targets only. A pristine file and its run/
    // link refer to the same storage and require no extra descriptors.
    let entries = fs::read_dir(hardlinks)
        .and_then(|dirs| dirs.map(|dir| count(&dir?.path())).sum::<io::Result<_>>())
        .map_err(|e| format!("counting snapshot storages in {}: {e}", hardlinks.display()))?;
    prepare(entries)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{os::unix::process::CommandExt, process::Command};

    #[test]
    fn descriptor_budget() {
        let maximum = 2_147_483_584;
        assert_eq!(
            target(4096, 524288, maximum, 421344 + 16 + SPARE).unwrap(),
            524288
        );
        assert_eq!(
            target(4096, maximum, maximum, 421344 + 450439 + SPARE).unwrap(),
            maximum
        );
        assert!(target(4096, 524288, maximum, 524289).is_err());
        assert!(target(4096, maximum, maximum, maximum + 1).is_err());
        assert_eq!(target(700000, 800000, 600000, 10).unwrap(), 700000);
        assert!(target(32, 800000, 600000, 10).is_err());
    }

    #[test]
    fn kernel_ceiling_is_not_a_fixed_preference() {
        assert_eq!(parse_maximum("2147483584\n").unwrap(), 2_147_483_584);
        assert_eq!(parse_maximum("524288").unwrap(), 524288);
        for raw in ["", "0", "max", "-1", "2147483648", "1000 2000"] {
            assert!(parse_maximum(raw).is_err(), "{raw}");
        }
    }

    #[test]
    fn raises_only_the_child_soft_limit() {
        const CHILD: &str = "JETSTREAMER_TEST_SNAPSHOT_NOFILE_CHILD";
        let original = limits().unwrap();
        if std::env::var_os(CHILD).is_none() {
            let hard = original
                .rlim_max
                .min(524288)
                .min(parse_maximum(&fs::read_to_string(NR_OPEN).unwrap()).unwrap());
            let mut child = Command::new(std::env::current_exe().unwrap());
            child
                .args([
                    "--exact",
                    "snapshot_fds::tests::raises_only_the_child_soft_limit",
                    "--nocapture",
                ])
                .env(CHILD, "1");
            // SAFETY: only an async-signal-safe syscall between fork and exec.
            unsafe {
                child.pre_exec(move || {
                    let limit = libc::rlimit {
                        rlim_cur: 32,
                        rlim_max: hard,
                    };
                    if libc::setrlimit(libc::RLIMIT_NOFILE, &limit) != 0 {
                        return Err(io::Error::last_os_error());
                    }
                    Ok(())
                });
            }
            let result = child.output().unwrap();
            assert!(result.status.success(), "{result:?}");
            assert!(String::from_utf8_lossy(&result.stdout).contains("descriptor test complete"));
            let now = limits().unwrap();
            assert_eq!(
                (now.rlim_cur, now.rlim_max),
                (original.rlim_cur, original.rlim_max)
            );
            return;
        }

        assert_eq!(original.rlim_cur, 32);
        let hard = original.rlim_max;
        assert!(prepare(hard).unwrap_err().contains("hard="));
        assert_eq!(limits().unwrap().rlim_cur, 32);
        if hard > SPARE + 128 {
            prepare(0).unwrap();
            if hard >= 524288 {
                prepare(421344).unwrap();
            }
            let opened: Vec<_> = (0..64)
                .map(|_| fs::File::open("/dev/null").unwrap())
                .collect();
            assert_eq!(opened.len(), 64);
            prepare(hard - SPARE - 128).unwrap();
            assert!(prepare(hard - SPARE - 64).is_err());
            let now = limits().unwrap();
            assert_eq!((now.rlim_cur, now.rlim_max), (hard, hard));
        } else if hard <= SPARE {
            assert!(prepare(0).is_err());
            assert_eq!(limits().unwrap().rlim_cur, 32);
        }
        println!("descriptor test complete");
    }

    #[test]
    fn rejects_unreadable_farm_before_bank_restore() {
        let bad_path = std::env::current_exe().unwrap();
        assert!(
            check_farm(&bad_path)
                .unwrap_err()
                .contains("counting snapshot storages")
        );
    }
}
