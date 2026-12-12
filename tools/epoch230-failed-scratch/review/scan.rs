//! Live-reader checks for the exact stopped generation. Scheduler/registry dependencies
//! are resolved by the independently sealed operator review, not guessed from PID names.
#[path = "kernel_view.rs"]
mod kernel_view;
use super::*;
use std::{
    collections::HashSet,
    io::{BufRead, BufReader},
    process::Command,
};

const DEFINITIONS: &[&str] = &[
    "/etc/systemd/system",
    "/etc/systemd/user",
    "/run/systemd/system",
    "/run/systemd/transient",
    "/run/systemd/generator",
    "/run/systemd/generator.early",
    "/run/systemd/generator.late",
    "/usr/lib/systemd/system",
    "/usr/lib/systemd/user",
    "/usr/local/lib/systemd/system",
    "/usr/local/lib/systemd/user",
    "/run/systemd/system.control",
    "/etc/systemd/system.control",
    "/run/systemd/user",
    "/run/systemd/user.control",
    "/etc/systemd/user.control",
    "/home/ubuntu/.config/systemd/user",
    "/root/.config/systemd/user",
    "/run/user/1000/systemd/transient",
    "/run/user/1000/systemd/generator",
    "/run/user/1000/systemd/user.control",
    "/etc/crontab",
    "/etc/cron.d",
    "/var/spool/cron/crontabs",
    "/etc/cron.hourly",
    "/etc/cron.daily",
    "/etc/cron.weekly",
    "/etc/cron.monthly",
];
fn mentions(bytes: &[u8], needle: &str) -> bool {
    bytes.windows(needle.len()).any(|s| s == needle.as_bytes())
}
fn text_ref(b: &[u8]) -> bool {
    [RUN, STATE, UNIT, GUARD, TIMER, WATCHER]
        .iter()
        .any(|n| mentions(b, n))
}
fn read_limit(path: &Path, max: u64) -> Result<Vec<u8>> {
    let mut b = vec![];
    File::open(path)?.take(max + 1).read_to_end(&mut b)?;
    ensure!(
        b.len() as u64 <= max,
        "{} exceeds read budget",
        path.display()
    );
    Ok(b)
}

fn staged_walk(
    p: &Path,
    seen: &mut HashSet<PathBuf>,
    count: &mut usize,
    bytes: &mut usize,
    depth: usize,
    allow: &BTreeMap<PathBuf, String>,
) -> Result<()> {
    ensure!(
        depth < 32 && *count < 100_000 && *bytes <= 512 << 20,
        "definition budget exceeded"
    );
    *count += 1;
    let canonical = match p.canonicalize() {
        Ok(v) => v,
        Err(e) if e.kind() == io::ErrorKind::NotFound => {
            // A missing optional root has no definition; a dangling link can become live later.
            if fs::symlink_metadata(p).is_ok() {
                let target = fs::read_link(p)?;
                let dependency = p
                    .parent()
                    .and_then(Path::file_name)
                    .and_then(|n| n.to_str())
                    .is_some_and(|n| n.ends_with(".wants") || n.ends_with(".requires"));
                ensure!(
                    dependency
                        && p.file_name()
                            .is_some_and(|n| target == Path::new("..").join(n))
                        && !text_ref(p.as_os_str().as_bytes()),
                    "unresolved staged link {}",
                    p.display()
                );
            }
            return Ok(());
        }
        Err(e) => return Err(e.into()),
    };
    if canonical == Path::new("/dev/null") {
        return Ok(());
    }
    if allow.contains_key(&canonical) && p != canonical {
        ensure!(
            !p.components().any(|part| part
                .as_os_str()
                .to_str()
                .is_some_and(|s| s.ends_with(".wants")
                    || s.ends_with(".requires")
                    || s.ends_with(".upholds"))),
            "activation symlink to retained old definition"
        );
    }
    if !seen.insert(canonical.clone()) {
        return Ok(());
    }
    let m = fs::metadata(&canonical)?;
    if m.is_dir() {
        ensure!(
            DEFINITIONS.iter().any(|r| canonical.starts_with(*r)),
            "staged directory link leaves known definition roots"
        );
        for e in fs::read_dir(&canonical)? {
            staged_walk(&e?.path(), seen, count, bytes, depth + 1, allow)?;
        }
    } else {
        ensure!(
            m.is_file(),
            "unexpected scheduled definition {}",
            p.display()
        );
        ensure!(
            m.len() <= 16 << 20 && *bytes + m.len() as usize <= 512 << 20,
            "scheduled definition read budget"
        );
        let b = read_limit(&canonical, 16 << 20)?;
        *bytes += b.len();
        ensure!(
            (!text_ref(&b) && !text_ref(canonical.as_os_str().as_bytes()))
                || allow
                    .get(&canonical)
                    .is_some_and(|h| h == &format!("{:x}", Sha256::digest(&b))),
            "staged old generation {}",
            p.display()
        );
    }
    Ok(())
}
fn detached_fs(p: &Path) -> Result<bool> {
    let text = fs::read_to_string(p.join("stat"))?;
    let fields: Vec<_> = text
        .rsplit_once(')')
        .context("proc stat")?
        .1
        .split_whitespace()
        .collect();
    Ok(fields.first() == Some(&"Z")
        || fields.get(6).context("task flags")?.parse::<u64>()? & 0x00200000 != 0)
}
fn readonly_fd(info: &str) -> Result<bool> {
    let value = info
        .lines()
        .find_map(|s| s.strip_prefix("flags:"))
        .context("missing fd flags")?;
    let flags = u64::from_str_radix(value.trim(), 8)?;
    Ok(flags & libc::O_ACCMODE as u64 == 0)
}
fn observer_args(bin: &str, args: &[&str], metadata: &BTreeMap<PathBuf, (u64, u64)>) -> bool {
    let original = |s: &str| [UNIT, GUARD, TIMER, WATCHER].contains(&s);
    if ["cat", "stat", "sha256sum"].contains(&bin) {
        return !args.is_empty() && args.iter().all(|p| metadata.contains_key(Path::new(p)));
    }
    if bin == "systemctl" {
        return args.contains(&"show")
            && args.iter().any(|s| original(s))
            && args.iter().all(|s| {
                original(s)
                    || matches!(*s, "show" | "--system" | "--all" | "--no-pager")
                    || s.strip_prefix("--property=").is_some_and(|p| {
                        !p.is_empty() && p.bytes().all(|b| b.is_ascii_alphabetic() || b == b',')
                    })
            });
    }
    if bin == "journalctl" {
        let target = |a: &str| {
            a.strip_prefix("UNIT=")
                .or_else(|| a.strip_prefix("_SYSTEMD_UNIT="))
                .is_some_and(original)
                || a == format!("INVOCATION_ID={IID}")
        };
        return args.iter().any(|s| target(s))
            && args.iter().all(|s| {
                target(s)
                    || matches!(
                        *s,
                        "-b" | "--no-pager"
                            | "_PID=1"
                            | "-o"
                            | "json"
                            | "cat"
                            | "short-iso-precise"
                    )
                    || s.strip_prefix("-n")
                        .is_some_and(|n| n.parse::<u32>().is_ok())
            });
    }
    false
}
fn kernel_fdinfo(target: &Path, info: &str, inodes: &HashSet<u64>) -> Result<()> {
    let raw = target.as_os_str().as_bytes();
    if mentions(raw, "io_uring") {
        let count = info
            .lines()
            .find_map(|l| l.strip_prefix("UserFiles:"))
            .context("unresolved io_uring registered files")?;
        ensure!(
            count.trim().parse::<u64>()? == 0,
            "opaque io_uring registered files"
        );
    }
    for row in info.lines().filter(|l| {
        l.starts_with("inotify ") || l.starts_with("tfd:") || l.starts_with("fanotify ")
    }) {
        let v = |key: &str| row.split_whitespace().find_map(|x| x.strip_prefix(key));
        if let (Some(ino), Some(dev)) = (v("ino:"), v("sdev:")) {
            let ino = u64::from_str_radix(ino, 16)?;
            let dev = u64::from_str_radix(dev, 16)?;
            let kernel = (u64::from(libc::major(DEVICE)) << 20) | u64::from(libc::minor(DEVICE));
            ensure!(
                !inodes.contains(&ino) || (dev != kernel && dev != DEVICE),
                "kernel event handle references candidate"
            );
        } else if row.starts_with("fanotify flags:") {
            continue;
        } else {
            bail!("unresolved kernel event handle");
        }
    }
    Ok(())
}
fn approved_map(
    row: &str,
    perms: &str,
    dev: u64,
    inode: u64,
    metadata: &BTreeMap<PathBuf, (u64, u64)>,
) -> bool {
    if ![RUN, STATE].iter().any(|p| mentions(row.as_bytes(), p)) {
        return true;
    }
    // Only exact retained metadata mappings with read permission and neither write nor execute.
    let Some(name) = row.find('/').map(|i| row[i..].trim_end_matches('\n')) else {
        return false;
    };
    matches!(perms, "r--p" | "r--s") && metadata.get(Path::new(name)) == Some(&(dev, inode))
}
fn old_state(unit: &str, p: &BTreeMap<&str, &str>) -> bool {
    if p.get("ActiveState") == Some(&"inactive") {
        return true;
    }
    unit == UNIT
        && p.get("ActiveState") == Some(&"failed")
        && p.get("InvocationID") == Some(&IID)
        && p.get("ExecMainCode") == Some(&"2")
        && p.get("ExecMainStatus") == Some(&"15")
}
fn inactive(unit: &str) -> Result<()> {
    let o = Command::new("/usr/bin/systemctl")
        .args([
            "--system",
            "show",
            "--all",
            unit,
            "--property=Id,LoadState,ActiveState,MainPID,ControlPID,ControlGroup,Job,InvocationID,ExecMainCode,ExecMainStatus",
        ])
        .env_clear()
        .env("LC_ALL", "C")
        .output()?;
    let p = std::str::from_utf8(&o.stdout)?
        .lines()
        .map(|l| l.split_once('=').context("invalid systemd property"))
        .collect::<Result<BTreeMap<_, _>>>()?;
    ensure!(
        p.get("Id") == Some(&unit)
            && old_state(unit, &p)
            && matches!(p.get("LoadState"), Some(&"not-found") | Some(&"loaded"))
            && p.get("Job") == Some(&"")
            && (p.get("ControlGroup") == Some(&"")
                || unit == TIMER && !p.contains_key("ControlGroup")),
        "old unit still admitted {unit}"
    );
    if unit.ends_with(".service") {
        ensure!(
            p.get("MainPID") == Some(&"0") && p.get("ControlPID") == Some(&"0"),
            "old PID {unit}"
        );
    }
    ensure!(
        o.status.success() || p["LoadState"] == "not-found" && o.status.code() == Some(4),
        "systemctl failed {unit}"
    );
    ensure!(
        !Path::new("/sys/fs/cgroup/system.slice")
            .join(unit)
            .try_exists()?,
        "old cgroup still present {unit}"
    );
    Ok(())
}
fn manager(args: &[&str]) -> Result<String> {
    let o = Command::new("/usr/bin/systemctl")
        .args(args)
        .env_clear()
        .env("LC_ALL", "C")
        .output()?;
    ensure!(o.status.success(), "systemd manager query failed");
    Ok(String::from_utf8(o.stdout)?)
}
pub(super) fn owner_identities(
    owners: &serde_json::Map<String, Value>,
    guards: &Value,
    fit: &Value,
) -> Result<()> {
    let mut live = BTreeMap::new();
    for (name, row) in owners {
        live.insert(
            name.as_str(),
            row["systemd"]["InvocationID"]
                .as_str()
                .context("owner IID")?,
        );
    }
    for (name, row) in fit["auxiliary"].as_object().context("auxiliary owners")? {
        live.insert(
            name.as_str(),
            row["InvocationID"].as_str().context("aux IID")?,
        );
    }
    if let Some(o) = fit["registered_controller_227"]["owner"].as_object() {
        live.insert(
            "qa-227-checkpoint-98257605-retained-controller-v1.service",
            o["InvocationID"]
                .as_str()
                .context("registered controller IID")?,
        );
    }
    for row in guards.as_object().context("guard roster")?.values() {
        live.insert(
            row["timer"].as_str().context("guard timer")?,
            row["timer_invocation_id"]
                .as_str()
                .context("guard timer IID")?,
        );
    }
    let names = live.keys().copied().collect::<HashSet<_>>();
    let guard_names = fit["guards"]
        .as_array()
        .context("guard names")?
        .iter()
        .map(|x| x.as_str().context("guard unit"))
        .collect::<Result<HashSet<_>>>()?;
    let listed = manager(&[
        "--system",
        "list-units",
        "--type=service",
        "--state=running,activating",
        "--no-legend",
        "--plain",
        "--no-pager",
    ])?;
    for line in listed.lines() {
        let unit = line
            .split_whitespace()
            .next()
            .context("running unit name")?;
        if [
            "horizon-",
            "foundation-",
            "qa-",
            "jetstreamer-",
            "archive-",
            "epoch",
            "checkpoint-",
            "gent-foundation",
        ]
        .iter()
        .any(|p| unit.starts_with(*p))
        {
            ensure!(
                names.contains(unit)
                    || guard_names.contains(unit)
                    || unit
                        == "qa-foundation-230-99689371-original-reference-proof-dec12-v3.service",
                "new or unreviewed running owner {unit}"
            );
        }
    }
    for (unit, iid) in live {
        let txt = manager(&[
            "--system",
            "show",
            "--all",
            unit,
            "--property=ActiveState,InvocationID",
        ])?;
        ensure!(
            txt.lines().any(|s| s == "ActiveState=active")
                && txt
                    .lines()
                    .any(|s| s.strip_prefix("InvocationID=") == Some(iid)),
            "owner changed {unit}"
        );
    }
    let jobs = manager(&[
        "--system",
        "list-jobs",
        "--no-pager",
        "--no-legend",
        "--plain",
    ])?;
    ensure!(!text_ref(jobs.as_bytes()), "old generation queued job");
    Ok(())
}
fn mount_rows(b: &str) -> Result<Vec<(String, PathBuf, PathBuf)>> {
    b.lines()
        .map(|line| {
            let f = line.split_whitespace().collect::<Vec<_>>();
            ensure!(f.len() >= 10 && f.contains(&"-"), "mountinfo framing");
            let decode = |s: &str| {
                PathBuf::from(
                    s.replace("\\040", " ")
                        .replace("\\011", "\t")
                        .replace("\\012", "\n")
                        .replace("\\134", "\\"),
                )
            };
            Ok((f[2].into(), decode(f[3]), decode(f[4])))
        })
        .collect()
}
struct Aliases {
    dev: String,
    fs_target: PathBuf,
    host_fsroot: PathBuf,
    host_mount: PathBuf,
    target: PathBuf,
}
impl Aliases {
    fn from_host(target: &Path) -> Result<Self> {
        let rows = mount_rows(&fs::read_to_string("/proc/1/mountinfo")?)?;
        let (dev, root, mount) = rows
            .iter()
            .filter(|(_, _, m)| target.starts_with(m))
            .max_by_key(|(_, _, m)| m.components().count())
            .context("unmounted target")?;
        ensure!(
            dev == &format!("{}:{}", libc::major(DEVICE), libc::minor(DEVICE)),
            "mount device mismatch"
        );
        Ok(Self {
            dev: dev.clone(),
            fs_target: root.join(target.strip_prefix(mount)?),
            host_fsroot: root.clone(),
            host_mount: mount.clone(),
            target: target.into(),
        })
    }
    fn verify(&self, b: &str) -> Result<()> {
        for (dev, src, dst) in mount_rows(b)? {
            ensure!(
                !dst.starts_with(&self.target),
                "mount on or inside candidate"
            );
            if dev == self.dev {
                ensure!(
                    !src.starts_with(&self.fs_target),
                    "source bind exposes candidate"
                );
                if self.fs_target.starts_with(&src) {
                    let ordinary = src
                        .strip_prefix(&self.host_fsroot)
                        .ok()
                        .is_some_and(|rel| self.host_mount.join(rel) == dst);
                    ensure!(
                        ordinary,
                        "ancestor aliased in another mount namespace {} at {}",
                        src.display(),
                        dst.display()
                    );
                }
            }
        }
        Ok(())
    }
}
struct Live {
    inodes: HashSet<u64>,
    aliases: Vec<Aliases>,
    metadata: BTreeMap<PathBuf, (u64, u64)>,
    seen_ns: HashSet<u64>,
    whole_views: HashSet<u64>,
    host_root: (u64, u64),
    members: kernel_view::Members,
    seen_views: HashSet<(u64, u64, u64)>,
    held_ns: HashSet<u64>,
    readonly_commands: u64,
    metadata_fds: u64,
    threads: u64,
    processes: u64,
    loops: u64,
    maps_rows: u64,
}
fn id(path: &Path) -> Result<String> {
    let raw = fs::read_to_string(path.join("stat"))?;
    Ok(raw
        .rsplit_once(')')
        .context("proc stat")?
        .1
        .split_whitespace()
        .nth(19)
        .context("startticks")?
        .to_string())
}
fn numeric(p: &Path) -> Result<Vec<PathBuf>> {
    let mut paths = Vec::new();
    for e in fs::read_dir(p)? {
        let e = e?;
        if e.file_name()
            .to_str()
            .is_some_and(|s| s.bytes().all(|b| b.is_ascii_digit()))
        {
            ensure!(paths.len() < 1_000_000, "proc budget");
            paths.push(e.path());
        }
    }
    Ok(paths)
}
impl Live {
    fn link(&mut self, p: &Path) -> Result<()> {
        let target = match fs::read_link(p) {
            Ok(x) => x,
            Err(e) if e.kind() == io::ErrorKind::NotFound => return Ok(()),
            Err(e) => return Err(e.into()),
        };
        let raw = target.as_os_str().as_bytes();
        if ["inotify", "fanotify", "eventpoll", "io_uring"]
            .iter()
            .any(|kind| mentions(raw, kind))
            && p.parent()
                .and_then(Path::file_name)
                .is_some_and(|n| n == "fd")
        {
            let info = p
                .parent()
                .unwrap()
                .parent()
                .unwrap()
                .join("fdinfo")
                .join(p.file_name().context("fd")?);
            kernel_fdinfo(
                &target,
                std::str::from_utf8(&read_limit(&info, 32 << 20)?)?,
                &self.inodes,
            )?;
        }
        let candidate_path = self.aliases.iter().any(|a| target.starts_with(&a.target));
        ensure!(
            !candidate_path,
            "active path into selected shard {}",
            p.display()
        );
        if target.starts_with(RUN) || target.starts_with(STATE) {
            // Directories and worker executables can reach the old tree. Only a read-only,
            // exact-inode descriptor to an authenticated, retained metadata file is distinct.
            let allow = if let Some(&(dev, ino)) = self.metadata.get(&target) {
                if p.parent()
                    .and_then(Path::file_name)
                    .is_some_and(|n| n == "fd")
                {
                    let fd = p.file_name().context("descriptor")?;
                    let info = p
                        .parent()
                        .unwrap()
                        .parent()
                        .unwrap()
                        .join("fdinfo")
                        .join(fd);
                    let m = fs::metadata(p)?;
                    readonly_fd(&fs::read_to_string(info)?)?
                        && m.is_file()
                        && (dev, ino) == (m.dev(), m.ino())
                } else {
                    false
                }
            } else {
                false
            };
            ensure!(allow, "unqualified original process handle {}", p.display());
            self.metadata_fds += 1;
        }
        if let Some(n) = target
            .to_str()
            .and_then(|s| s.strip_prefix("mnt:["))
            .and_then(|s| s.strip_suffix(']'))
        {
            self.held_ns.insert(n.parse()?);
        }
        match fs::metadata(p) {
            Ok(m) => ensure!(
                m.dev() != DEVICE || !self.inodes.contains(&m.ino()),
                "active alias {}",
                p.display()
            ),
            Err(e) if e.kind() == io::ErrorKind::NotFound => (),
            Err(e) => return Err(e.into()),
        }
        Ok(())
    }
    fn mounts(&mut self, p: &Path) -> Result<()> {
        let ns = match fs::metadata(p.join("ns/mnt")) {
            Ok(m) => m.ino(),
            Err(e) if e.kind() == io::ErrorKind::NotFound => {
                // Kernel threads have no userspace mount namespace. Zombies have released it.
                let st = fs::read_to_string(p.join("stat"))?;
                let fields = st
                    .rsplit_once(')')
                    .context("task stat")?
                    .1
                    .split_whitespace()
                    .collect::<Vec<_>>();
                ensure!(
                    fields.first() == Some(&"Z")
                        || fields.get(6).context("task flags")?.parse::<u64>()? & 0x00200000 != 0,
                    "missing live task namespace"
                );
                return Ok(());
            }
            Err(e) => return Err(e.into()),
        };
        self.seen_ns.insert(ns);
        let kernel = self.members.observe_task(ns, p)?;
        let root = match fs::metadata(p.join("root")) {
            Ok(m) => m,
            Err(e) if e.kind() == io::ErrorKind::NotFound && detached_fs(p)? => {
                self.members
                    .unresolved(ns, format!("task {} has no inspectable root", p.display()));
                return Ok(());
            }
            Err(e) => return Err(e.into()),
        };
        if (root.dev(), root.ino()) == self.host_root {
            self.whole_views.insert(ns);
        }

        let non_host_kernel = kernel && (root.dev(), root.ino()) != self.host_root;
        if self.seen_views.insert((ns, root.dev(), root.ino())) || non_host_kernel {
            let b = read_limit(&p.join("mountinfo"), 32 << 20)?;
            let text = std::str::from_utf8(&b)?;
            if non_host_kernel {
                self.members
                    .observe_view(ns, p, (root.dev(), root.ino()), text)?;
            }
            for a in &self.aliases {
                a.verify(text)?;
            }
            for (_, source, _) in mount_rows(text)? {
                let s = source.to_string_lossy();
                if let Some(n) = s
                    .trim_start_matches('/')
                    .strip_prefix("mnt:[")
                    .and_then(|n| n.strip_suffix(']'))
                {
                    self.held_ns.insert(n.parse()?);
                }
            }
        }
        Ok(())
    }
    fn task(&mut self, p: &Path) -> Result<()> {
        self.threads += 1;
        let stamp = id(p)?;
        self.mounts(p)?;
        for key in ["cwd", "root", "exe"] {
            self.link(&p.join(key))?;
        }
        ensure!(
            !text_ref(&read_limit(&p.join("cgroup"), 64 << 10)?),
            "active old cgroup {}",
            p.display()
        );
        for fd in numeric(&p.join("fd"))? {
            self.link(&fd)?;
        }
        ensure!(id(p)? == stamp, "task reused");
        Ok(())
    }
    fn observer_argv(&self, p: &Path, raw: &[u8]) -> Result<bool> {
        let Some(binary) = raw
            .split(|b| *b == 0)
            .next()
            .and_then(|s| std::str::from_utf8(s).ok())
            .and_then(|s| Path::new(s).file_name())
            .and_then(|n| n.to_str())
        else {
            return Ok(false);
        };
        if !matches!(
            binary,
            "systemctl" | "journalctl" | "cat" | "stat" | "sha256sum"
        ) {
            return Ok(false);
        }
        let trusted = absolute(
            &Path::new("/usr/bin").join(binary).canonicalize()?,
            libc::O_PATH,
        )?
        .metadata()?;
        let observed = fs::metadata(p.join("exe"))?;
        if (trusted.dev(), trusted.ino()) != (observed.dev(), observed.ino())
            || trusted.uid() != 0
            || trusted.mode() & 0o022 != 0
        {
            return Ok(false);
        }
        let args = raw
            .strip_suffix(&[0])
            .unwrap_or(raw)
            .split(|b| *b == 0)
            .map(std::str::from_utf8)
            .collect::<std::result::Result<Vec<_>, _>>()?;
        Ok(observer_args(binary, &args[1..], &self.metadata))
    }
    fn process(&mut self, p: &Path) -> Result<()> {
        let stamp = id(p)?;
        self.processes += 1;
        let argv = read_limit(&p.join("cmdline"), 4 << 20)?;
        if text_ref(&argv) {
            ensure!(
                self.observer_argv(p, &argv)?,
                "process command references original {}",
                p.display()
            );
            self.readonly_commands += 1;
        }
        let tasks = numeric(&p.join("task"))?;
        let mut mm = None;
        for t in &tasks {
            match detached_fs(t) {
                Ok(false) => {
                    mm = Some(t);
                    break;
                }
                Ok(true) => (),
                Err(e) if t.try_exists()? => return Err(e),
                Err(_) => (),
            }
        }
        if let Some(t) = mm {
            let tid = id(t)?;
            let mut maps = BufReader::new(File::open(t.join("maps"))?);
            let mut row = String::new();
            let mut total = 0;
            while maps.read_line(&mut row)? > 0 {
                self.maps_rows += 1;
                total += row.len();
                ensure!(total <= 1 << 30 && row.len() < 1 << 20, "maps read bound");
                let cols = row.split_whitespace().take(5).collect::<Vec<_>>();
                ensure!(cols.len() == 5, "unexpected maps row");
                let (major, minor) = cols[3].split_once(':').context("maps device")?;
                let dev = libc::makedev(
                    u32::from_str_radix(major, 16)?,
                    u32::from_str_radix(minor, 16)?,
                );
                let inode: u64 = cols[4].parse()?;
                ensure!(
                    (dev != DEVICE || !self.inodes.contains(&inode))
                        && approved_map(&row, cols[1], dev, inode, &self.metadata),
                    "mapped candidate {}",
                    p.display()
                );
                row.clear();
            }
            if t.try_exists()? {
                ensure!(id(t)? == tid, "mapped TID reused");
            } else {
                ensure!(
                    !p.try_exists()?,
                    "mapped thread vanished with live group; repeat scan"
                );
            }
        } else {
            // All surviving tasks must individually prove zombie/PF_KTHREAD before allowing an empty mm.
            for t in &tasks {
                if t.try_exists()? {
                    ensure!(detached_fs(t)?, "live process without map census");
                }
            }
        }
        for thread in tasks {
            if let Err(e) = self.task(&thread) {
                if thread.try_exists()? {
                    return Err(e);
                }
            }
        }
        ensure!(id(p)? == stamp, "process reused");
        Ok(())
    }
}
// /proc/locks uses hex major/minor and decimal inode. A retained POSIX/OFD/flock
// record remains evidence even if no live fd path resolves through a task's view.
fn kernel_locks(raw: &str, inodes: &HashSet<u64>) -> Result<usize> {
    let mut n = 0;
    for row in raw.lines() {
        let mut identities = row
            .split_ascii_whitespace()
            .filter(|s| s.matches(':').count() == 2);
        let field = identities.next().context("lock inode identity")?;
        ensure!(identities.next().is_none(), "ambiguous lock identity");
        let f = field.split(':').collect::<Vec<_>>();
        let dev = libc::makedev(
            u32::from_str_radix(f[0], 16)?,
            u32::from_str_radix(f[1], 16)?,
        );
        let ino = f[2].parse::<u64>()?;
        ensure!(
            dev != DEVICE || !inodes.contains(&ino),
            "kernel lock on selected inode"
        );
        n += 1;
    }
    Ok(n)
}
fn kernel_swap(inodes: &HashSet<u64>) -> Result<usize> {
    let text = fs::read_to_string("/proc/swaps")?;
    let mut rows = text.lines();
    ensure!(
        rows.next()
            .context("missing swaps header")?
            .starts_with("Filename"),
        "swaps format"
    );
    let mut n = 0;
    for row in rows {
        let f = row.split_whitespace().collect::<Vec<_>>();
        ensure!(f.len() == 5, "swap format");
        let m = fs::metadata(Path::new("/proc/1/root").join(Path::new(f[0]).strip_prefix("/")?))?;
        ensure!(
            m.dev() != DEVICE || !inodes.contains(&m.ino()),
            "kernel swap candidate"
        );
        n += 1;
    }
    Ok(n)
}
pub(super) fn gates(
    inodes: HashSet<u64>,
    targets: &[PathBuf],
    r: &Value,
    metadata: BTreeMap<PathBuf, (u64, u64)>,
) -> Result<Value> {
    let mut allow = BTreeMap::new();
    if let Some(defs) = r.get("inactive_original_definitions") {
        for v in defs.as_array().context("old definition list")? {
            let p = PathBuf::from(v["path"].as_str().context("definition path")?);
            let u = v["unit"].as_str().context("unit name")?;
            ensure!(
                [UNIT, GUARD, TIMER, WATCHER].contains(&u)
                    && p.file_name().is_some_and(|s| s == u)
                    && p == p.canonicalize()?
                    && fs::metadata(&p)?.uid() == 0
                    && v["no_queued_or_indirect_activation"] == true,
                "unqualified old definition"
            );
            let h = v["sha256"].as_str().context("old definition digest")?;
            ensure!(
                format!("{:x}", Sha256::digest(read_limit(&p, 16 << 20)?)) == h
                    && allow.insert(p, h.to_string()).is_none(),
                "changed or repeated old definition"
            );
        }
    }
    for u in [UNIT, GUARD, TIMER, WATCHER] {
        inactive(u)?;
    }
    let mut count = 0;
    let mut bytes = 0;
    let mut seen = HashSet::new();
    for p in DEFINITIONS {
        staged_walk(Path::new(p), &mut seen, &mut count, &mut bytes, 0, &allow)?;
    }
    let h = fs::metadata("/proc/1/root")?;
    let mut c = Live {
        host_root: (h.dev(), h.ino()),
        members: kernel_view::Members::default(),
        whole_views: HashSet::new(),
        inodes,
        aliases: targets
            .iter()
            .map(|p| Aliases::from_host(p))
            .collect::<Result<_>>()?,
        metadata,
        seen_ns: HashSet::new(),
        seen_views: HashSet::new(),
        held_ns: HashSet::new(),
        loops: 0,
        metadata_fds: 0,
        readonly_commands: 0,
        threads: 0,
        processes: 0,
        maps_rows: 0,
    };
    ensure!(
        fs::metadata("/proc/1/ns/pid")?.ino() == fs::metadata("/proc/self/ns/pid")?.ino()
            && fs::read_link("/proc/1/exe")?
                .file_name()
                .is_some_and(|n| n == "systemd"),
        "host PID1 visibility required"
    );
    c.mounts(Path::new("/proc/self"))?;
    for d in fs::read_dir("/sys/block")? {
        let d = d?;
        if !d.file_name().to_str().is_some_and(|n| {
            n.strip_prefix("loop")
                .is_some_and(|x| !x.is_empty() && x.bytes().all(|b| b.is_ascii_digit()))
        }) {
            continue;
        }
        let b = d.path().join("loop/backing_file");
        if b.try_exists()? {
            c.loops += 1;
            let n = d
                .file_name()
                .to_string_lossy()
                .trim_start_matches("loop")
                .parse::<u32>()?;
            kernel_loop(n, &c.inodes)?;
        }
    }
    let locks = kernel_locks(&fs::read_to_string("/proc/locks")?, &c.inodes)?;
    let swaps = kernel_swap(&c.inodes)?;
    let self_pid = std::process::id().to_string();
    for p in numeric(Path::new("/proc"))? {
        if p.file_name().and_then(|x| x.to_str()) == Some(&self_pid) {
            continue;
        }
        if let Err(e) = c.process(&p) {
            if p.try_exists()? {
                return Err(e).with_context(|| format!("incomplete census {}", p.display()));
            }
        }
    }
    let kernel_only = c.members.classify(&c.seen_ns, &c.whole_views, &c.held_ns)?;
    kernel_view::recheck(&kernel_only)?;
    for u in [UNIT, GUARD, TIMER, WATCHER] {
        inactive(u)?;
    }
    Ok(
        json!({"kernel_only_devtmpfs_namespaces":kernel_only,"host_whole_root_namespaces":c.whole_views.len(),"scanned_groups":c.processes,"scanned_threads":c.threads,"mapped_rows":c.maps_rows,"mount_namespaces":c.seen_ns.len(),"mount_views":c.seen_views.len(),"held_namespace_handles":c.held_ns.len(),"kernel_lock_rows":locks,"kernel_swap_rows":swaps,"kernel_loop_status_checks":c.loops,"authenticated_readonly_metadata_descriptors":c.metadata_fds,"authenticated_observational_commands":c.readonly_commands,"staged_definitions":count,"staged_bytes":bytes,"exact_units":[UNIT,GUARD,TIMER,WATCHER]}),
    )
}
#[repr(C)]
#[derive(Default)]
struct LoopInfo {
    device: u64,
    inode: u64,
    rdevice: u64,
    offset: u64,
    limit: u64,
    number: u32,
    encrypt: u32,
    key_size: u32,
    flags: u32,
    opaque: [[u8; 16]; 10],
    init: [u64; 2],
}
const _: () = assert!(std::mem::size_of::<LoopInfo>() == 232);
fn kernel_loop(n: u32, inodes: &HashSet<u64>) -> Result<()> {
    let dev = absolute(
        Path::new(&format!("/dev/loop{n}")),
        libc::O_RDONLY | libc::O_NONBLOCK,
    )?;
    let m = dev.metadata()?;
    ensure!(
        m.mode() & libc::S_IFMT == libc::S_IFBLK && m.rdev() == libc::makedev(7, n),
        "unexpected loop identity"
    );
    let mut st = LoopInfo::default();
    if unsafe { libc::ioctl(dev.as_raw_fd(), 0x4c05, &mut st) } != 0 {
        return Err(io::Error::last_os_error()).context("incomplete kernel loop identity");
    }
    ensure!(
        st.number == n && st.inode > 0 && !(st.device == DEVICE && inodes.contains(&st.inode)),
        "kernel holds candidate"
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn exact_historical_sigterm_is_drained_only_with_its_original_iid() {
        let mut p = BTreeMap::from([
            ("ActiveState", "failed"),
            ("InvocationID", IID),
            ("ExecMainCode", "2"),
            ("ExecMainStatus", "15"),
        ]);
        assert!(old_state(UNIT, &p));
        assert!(!old_state(GUARD, &p));
        p.insert("InvocationID", "another");
        assert!(!old_state(UNIT, &p));
        p.insert("ActiveState", "active");
        assert!(!old_state(UNIT, &p));
        p.insert("ActiveState", "inactive");
        assert!(old_state(UNIT, &p));
    }
    #[test]
    fn disposable_ext4_fd_flags_and_kernel_alias_veto() {
        // Future bounded qualification uses the accepted ext4 TMPDIR on device 66305.
        let tmp = tempfile::NamedTempFile::new().unwrap();
        let reader = File::open(tmp.path()).unwrap();
        let info =
            |f: &File| fs::read_to_string(format!("/proc/self/fdinfo/{}", f.as_raw_fd())).unwrap();
        assert!(readonly_fd(&info(&reader)).unwrap());
        assert!(!readonly_fd(&info(tmp.as_file())).unwrap());
        let m = reader.metadata().unwrap();
        assert_eq!(m.dev(), DEVICE);
        let mut live = Live {
            inodes: HashSet::from([m.ino()]),
            aliases: vec![],
            metadata: BTreeMap::new(),
            seen_ns: HashSet::new(),
            whole_views: HashSet::new(),
            host_root: (0, 0),
            members: kernel_view::Members::default(),
            seen_views: HashSet::new(),
            held_ns: HashSet::new(),
            readonly_commands: 0,
            metadata_fds: 0,
            threads: 0,
            processes: 0,
            loops: 0,
            maps_rows: 0,
        };
        assert!(live.link(&procfd(&reader)).is_err());
        live.inodes.clear();
        assert!(live.link(&procfd(&reader)).is_ok());
    }
    #[test]
    fn rejects_unresolved_or_selected_indirect_kernel_handle() {
        let ids = HashSet::from([77]);
        let ep = Path::new("anon_inode:[eventpoll]");
        assert!(kernel_fdinfo(ep, "tfd: 9 events: 18 ino:4d sdev:10300001", &ids).is_err());
        assert!(kernel_fdinfo(ep, "tfd: 9 events: 18 ino:4e sdev:10300001", &ids).is_ok());
        let ring = Path::new("anon_inode:[io_uring]");
        assert!(kernel_fdinfo(ring, "UserFiles: 0", &ids).is_ok());
        assert!(kernel_fdinfo(ring, "UserFiles: 1", &ids).is_err());
        assert!(kernel_fdinfo(ring, "", &ids).is_err());
    }
    #[test]
    fn rejects_actual_kernel_device_inode_lock_not_unrelated_mount() {
        let ids = HashSet::from([77]);
        assert!(kernel_locks("1: FLOCK ADVISORY WRITE 124 103:1:77 0 EOF", &ids).is_err());
        assert_eq!(
            kernel_locks("1: OFDLCK ADVISORY READ -1 103:1:78 0 EOF", &ids).unwrap(),
            1
        );
        assert!(kernel_locks("2: unexpected data", &ids).is_err());
    }
    #[test]
    fn rejects_mount_inside_and_source_or_ancestor_aliases() {
        let a = Aliases {
            dev: "259:1".into(),
            fs_target: "/u/old/shard".into(),
            host_fsroot: "/".into(),
            host_mount: "/home".into(),
            target: "/home/u/old/shard".into(),
        };
        let line =
            |d: &str, root: &str, m: &str| format!("1 2 {d} {root} {m} rw - ext4 /dev/test rw");
        assert!(a.verify(&line("259:1", "/", "/home")).is_ok());
        assert!(a.verify(&line("259:1", "/u/new", "/other")).is_ok());
        for (dev, root, p) in [
            ("259:1", "/u/old", "/alias"),
            ("259:1", "/u/old/shard", "/alias"),
            ("259:1", "/u/old/shard/1.1", "/alias"),
            ("0:99", "/", "/home/u/old/shard/mounted"),
        ] {
            assert!(a.verify(&line(dev, root, p)).is_err());
        }
    }
    #[test]
    fn only_authenticated_readonly_metadata_is_observational() {
        let path = Path::new(STATE).join("terminal.json");
        let metadata = BTreeMap::from([(path.clone(), (DEVICE, 112))]);
        let file = path.to_str().unwrap();
        assert!(observer_args("cat", &[file], &metadata));
        assert!(observer_args(
            "systemctl",
            &["show", UNIT, "--property=MainPID,Job"],
            &metadata
        ));
        assert!(observer_args(
            "journalctl",
            &["-b", &format!("UNIT={UNIT}")],
            &metadata
        ));
        for (cmd, args) in [
            ("cat", vec![RUN]),
            ("bash", vec![file]),
            ("systemctl", vec!["start", UNIT]),
            ("systemctl", vec!["show", "--host=other", UNIT]),
            ("journalctl", vec!["--vacuum-time=1s", UNIT]),
        ] {
            assert!(!observer_args(cmd, &args, &metadata));
        }
        assert!(readonly_fd("flags:\t0100000").unwrap());
        assert!(!readonly_fd("flags:\t0100002").unwrap());
        assert!(readonly_fd("").is_err());
        let map = format!("r--p 0 103:1 112 {file}\n");
        assert!(approved_map(&map, "r--p", DEVICE, 112, &metadata));
        assert!(!approved_map(&map, "r-xp", DEVICE, 112, &metadata));
        assert!(!approved_map(&map, "r--p", DEVICE, 113, &metadata));
        assert!(!approved_map(
            &(map.trim_end().to_owned() + " (deleted)"),
            "r--p",
            DEVICE,
            112,
            &metadata
        ));
    }
    #[test]
    fn keeps_retry_generation_disjoint() {
        assert!(!text_ref(
            b"/home/ubuntu/.jetstreamer-private/qualification-230-99689371-retained-v2"
        ));
        assert!(text_ref(format!("--scratch={RUN}/scratch").as_bytes()));
        assert!(text_ref(GUARD.as_bytes()));
    }
}
