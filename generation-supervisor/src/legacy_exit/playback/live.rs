//! Read-only phase evidence for the imported E256 owner. No progress,
//! authorization or successful exit can be inferred from a running reader.
use super::{PLUGIN, PLUGIN_SHA, invocation, reader_dir};
use crate::{foundation, state::Owner};
use serde::{Deserialize, Serialize};
use std::{fs, io::Read, path::Path, process::Command, sync::OnceLock};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub(crate) struct Reader {
    pub pid: u32,
    pub ticks: u64,
}

fn only_child(rows: &str, parent: u32) -> Option<u32> {
    let mut rows = rows.lines();
    let a = rows.next()?.parse::<u32>().ok()?;
    let b = rows.next()?.parse::<u32>().ok()?;
    if rows.next().is_some() || a == b || a <= 1 || b <= 1 {
        return None;
    }
    if a == parent {
        Some(b)
    } else {
        (b == parent).then_some(a)
    }
}

fn process_ticks(stat: &str, parent: u32, parent_ticks: u64) -> Option<(u64, Option<u64>)> {
    let fields = stat
        .rsplit_once(')')?
        .1
        .split_ascii_whitespace()
        .collect::<Vec<_>>();
    if !matches!(*fields.first()?, "S" | "R" | "D") || fields.get(1)?.parse::<u32>().ok()? != parent
    {
        return None;
    }
    let ticks = fields.get(19)?.parse::<u64>().ok()?;
    // Fields 14 and 15 cover the process's own user and system time across
    // threads. Never add its children or include CPU time in process identity.
    let cpu = fields[11]
        .parse::<u64>()
        .ok()
        .and_then(|user| user.checked_add(fields[12].parse().ok()?));
    (ticks >= parent_ticks && ticks != 0).then_some((ticks, cpu))
}

fn public_command(raw: &[u8], parent: u32) -> Option<&str> {
    let args = std::str::from_utf8(raw)
        .ok()?
        .strip_suffix('\0')?
        .split('\0')
        .collect::<Vec<_>>();
    let dir = reader_dir(args.get(7)?, parent, "/remote-plugin.json")?;
    (args == invocation(dir, true)).then_some(dir)
}

fn command(program: &str, sudo: bool) -> Command {
    if sudo {
        let mut cmd = Command::new("/usr/bin/sudo");
        cmd.args(["-n", program]);
        cmd
    } else {
        Command::new(program)
    }
}

// Match the running inode and the fixed qualified image before and after
// hashing. Cache only its root-owned, read-only, single-link file identity,
// including nanosecond ctime, to avoid rereading the 255 MB binary each tick.
fn image_stamp(pid: u32, sudo: bool) -> Option<String> {
    let out = command("/usr/bin/stat", sudo)
        .args([
            "-Lc",
            "%d %i %f %u %h %s %z",
            "--",
            PLUGIN,
            &format!("/proc/{pid}/exe"),
        ])
        .env("LC_ALL", "C")
        .output()
        .ok()?;
    if !out.status.success() {
        return None;
    }
    parse_stamp(std::str::from_utf8(&out.stdout).ok()?).map(str::to_owned)
}

fn parse_stamp(text: &str) -> Option<&str> {
    let mut lines = text.lines();
    let stamp = lines.next()?;
    if lines.next()? != stamp || lines.next().is_some() {
        return None;
    }
    let mut fields = stamp.split_ascii_whitespace().skip(2);
    let mode = u32::from_str_radix(fields.next()?, 16).ok()?;
    (mode & libc::S_IFMT == libc::S_IFREG
        && mode & 0o7222 == 0
        && mode & 0o100 != 0
        && fields.next()? == "0"
        && fields.next()? == "1"
        && fields.next()?.parse::<u64>().ok()? > 0
        && fields.next().is_some())
    .then_some(stamp)
}

#[derive(PartialEq, Eq)]
struct Identity {
    reader: Reader,
    directory: String,
    image: String,
}

fn observe(owner: &Owner, sudo: bool) -> Option<(Identity, Option<u64>)> {
    let rows = fs::read_to_string(format!("/sys/fs/cgroup{}/cgroup.procs", owner.cgroup)).ok()?;
    let pid = only_child(&rows, owner.pid)?;
    let proc = Path::new("/proc").join(pid.to_string());
    let stat = fs::read_to_string(proc.join("stat")).ok()?;
    let (ticks, cpu) = process_ticks(&stat, owner.pid, owner.ticks)?;
    if fs::read_to_string(proc.join("cgroup")).ok()?.trim() != format!("0::{}", owner.cgroup)
        || foundation::process_exe(pid, sudo).ok()? != Path::new(PLUGIN)
    {
        return None;
    }
    let mut argv = Vec::new();
    fs::File::open(proc.join("cmdline"))
        .ok()?
        .take(4097)
        .read_to_end(&mut argv)
        .ok()?;
    if argv.len() > 4096 {
        return None;
    }
    let dir = public_command(&argv, owner.pid)?;
    Some((
        Identity {
            reader: Reader { pid, ticks },
            directory: dir.to_owned(),
            image: image_stamp(pid, sudo)?,
        },
        cpu,
    ))
}

/// Called between the two full owner checks in the E256 transport sampler.
/// Missing, ambiguous or changing evidence simply suppresses the phase label.
pub(crate) fn sample(owner: &Owner, sudo: bool) -> Option<(Reader, Option<u64>)> {
    static QUALIFIED: OnceLock<String> = OnceLock::new();
    let (before, _) = observe(owner, sudo)?;
    if QUALIFIED.get() != Some(&before.image) {
        let out = command("/usr/bin/sha256sum", sudo)
            .args(["--", PLUGIN])
            .output()
            .ok()?;
        if !out.status.success() || out.stdout != format!("{PLUGIN_SHA}  {PLUGIN}\n").as_bytes() {
            return None;
        }
    }
    let (after, cpu) = observe(owner, sudo)?;
    if after != before {
        return None;
    }
    let _ = QUALIFIED.set(before.image);
    Some((after.reader, cpu))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_live_direct_child_in_the_exact_group() {
        assert_eq!(only_child("45\n17\n", 17), Some(45));
        assert_eq!(only_child("17\n45\n", 17), Some(45));
        for rows in ["17", "17\n17", "1\n17", "17\n45\n46", "45\n46", "17\nabc"] {
            assert_eq!(only_child(rows, 17), None);
        }
        let row = format!("45 (a ) b) S 17 {}52 0", "0 ".repeat(17));
        assert_eq!(process_ticks(&row, 17, 51), Some((52, Some(0))));
        for bad in ["Z", "X", "T"] {
            assert!(process_ticks(&row.replace(" S ", &format!(" {bad} ")), 17, 51).is_none());
        }
        assert!(process_ticks(&row, 18, 51).is_none());
        assert!(process_ticks(&row, 17, 53).is_none());
        assert!(process_ticks("bad", 17, 51).is_none());
    }

    #[test]
    fn cpu_excludes_children_and_missing_counters_preserve_identity() {
        let row = format!("45 (a ) b) R 17 {}300 17 800 50 0 0 7 0 52", "0 ".repeat(9));
        assert_eq!(process_ticks(&row, 17, 51), Some((52, Some(317))));
        for bad in ["?", "-1", "18446744073709551615"] {
            assert_eq!(
                process_ticks(&row.replace("300", bad), 17, 51),
                Some((52, None))
            );
        }
    }

    #[test]
    fn public_reader_requires_the_exact_origin_arguments_and_shared_directory() {
        let dir = format!("{}/epoch-256-17-42", super::super::SCRATCH);
        let args = invocation(&dir, true);
        let raw = |args: &[String]| format!("{}\0", args.join("\0")).into_bytes();
        let canonical = raw(&args);
        assert_eq!(public_command(&canonical, 17), Some(dir.as_str()));
        assert!(public_command(&canonical, 18).is_none());
        assert!(public_command(&canonical[..canonical.len() - 1], 17).is_none());
        assert!(public_command(&raw(&invocation(&dir, false)), 17).is_none());
        for i in 0..args.len() {
            let mut other = args.clone();
            other[i].push('x');
            assert!(public_command(&raw(&other), 17).is_none());
        }
        let mut other = args;
        other[9] = other[9].replace("-42/", "-43/");
        assert!(public_command(&raw(&other), 17).is_none());
        for tag in ["042", "0", "../42", "+42", "42/../42"] {
            assert!(
                public_command(
                    &raw(&invocation(&dir.replace("-42", &format!("-{tag}")), true)),
                    17
                )
                .is_none()
            );
        }
    }

    #[test]
    fn executable_identity_rejects_writable_linked_or_changed_files() {
        let stamp = "1 43 8140 0 1 254697168 2026-12-08 11:00:58.244448863 +0000";
        let pair = |row: &str| format!("{row}\n{row}\n");
        assert_eq!(parse_stamp(&pair(stamp)), Some(stamp));
        assert!(parse_stamp(&format!("{stamp}\n{stamp}x")).is_none());
        assert!(parse_stamp(stamp).is_none());
        for altered in [
            "81c0 0 1",
            "8140 1000 1",
            "8140 0 2",
            "4140 0 1",
            "8100 0 1",
            "8940 0 1",
        ] {
            assert!(parse_stamp(&pair(&stamp.replace("8140 0 1", altered))).is_none());
        }
    }
}
