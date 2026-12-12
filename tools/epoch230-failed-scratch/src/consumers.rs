//! Live-reader checks for the exact stopped generation. Scheduler/registry dependencies
//! are resolved by the independently sealed operator review, not guessed from PID names.
use super::*;
use std::{
    collections::HashSet,
    io::{BufRead, BufReader},
    process::Command,
    time::{SystemTime, UNIX_EPOCH},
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
fn time() -> Result<u64> {
    Ok(SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs())
}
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
pub(super) fn operator_review(digest: &str, i: usize, run: u64, work: u64) -> Result<()> {
    ensure!(
        digest.len() == 64
            && digest
                .bytes()
                .all(|c| c.is_ascii_digit() || matches!(c, b'a'..=b'f')),
        "invalid review digest"
    );
    let p = Path::new(OUT).join(format!("review-{digest}.json"));
    let m = absolute(&p, libc::O_PATH)?.metadata()?;
    ensure!(
        m.uid() == 0 && m.nlink() == 1 && m.mode() & 0o222 == 0,
        "review custody"
    );
    let r = evidence::pinned_json(&p, 1 << 20, digest)?;
    let now = time()?;
    let t = r["recorded_unix_seconds"].as_u64().context("review time")?;
    ensure!(
        t <= now && now - t < 1800,
        "stale indirect-dependency review"
    );
    ensure!(
        r["schema"] == "foundation-230-original-failed-scratch-review-v1"
            && r["original_iid"] == IID
            && r["boot_id"] == fs::read_to_string("/proc/sys/kernel/random/boot_id")?.trim()
            && r["run_root"] == RUN
            && r["run_inode"] == run
            && r["work_inode"] == work
            && r["scope"] == TARGETS[i].0
            && r["target_inode"] == TARGETS[i].1,
        "review generation/scope mismatch"
    );
    let exe = Path::new("/proc/self/exe");
    let expected = r["qualified_binary_sha256"]
        .as_str()
        .context("binary digest")?;
    let bytes = read_limit(exe, 256 << 20)?;
    ensure!(
        format!("{:x}", Sha256::digest(bytes)) == expected,
        "binary outside reviewed qualification"
    );
    for key in [
        "no_staged_or_indirect_reader",
        "private_failed_generation_obsolete",
        "retained_inputs_sufficient_for_reproduction",
        "replay_owner_will_not_resume_failed_generation",
        "all_activation_sources_reviewed",
    ] {
        ensure!(r[key] == true, "review missing {key}");
    }
    // Bind the actual evidence used for indirect consumers, including installed
    // dispatchers that need not literally contain this replay path.
    for key in [
        "accepted_owner_roster",
        "staged_launch_review",
        "reproduction_review",
    ] {
        let v = &r[key];
        evidence::pinned_json(
            Path::new(v["path"].as_str().context("review ref path")?),
            16 << 20,
            v["sha256"].as_str().context("review ref digest")?,
        )?;
    }
    if i == 4 {
        let v = &r["unpacked_reproduction"];
        let a = evidence::pinned_json(
            Path::new(
                v["path"]
                    .as_str()
                    .context("missing unpacked reproduction path")?,
            ),
            16 << 20,
            v["sha256"]
                .as_str()
                .context("missing unpacked reproduction digest")?,
        )?;
        ensure!(
            a["schema"] == "foundation-230-original-unpacked-leaf-byte-comparison-v1"
                && a["target_inode"] == 57709246
                && a["original_iid"] == IID
                && a["snapshot_sha256"]
                    == "ef01265dae180f0c9eab165a63d609f69b9e94969387873e19c45b33b48f04a9"
                && a["all_files_match"] == true
                && a["different"] == json!([])
                && a["missing"] == json!([])
                && a["ledger_sha256"] == r["unpacked_ledger_sha256"]
                && a["ledger_sha256"].as_str().is_some_and(|s| s.len() == 64),
            "unpacked copy not proved reproducible"
        );
    }
    Ok(())
}
fn inactive(unit: &str) -> Result<()> {
    let o = Command::new("/usr/bin/systemctl")
        .args([
            "--system",
            "show",
            "--all",
            unit,
            "--property=Id,LoadState,ActiveState,MainPID,ControlPID,ControlGroup,Job",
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
            && p.get("ActiveState") == Some(&"inactive")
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
    aliases: Aliases,
    seen_ns: HashSet<u64>,
    seen_views: HashSet<(u64, u64, u64)>,
    held_ns: HashSet<u64>,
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
        ensure!(
            !target.starts_with(RUN),
            "active process path {}",
            p.display()
        );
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
        let root = fs::metadata(p.join("root"))?;
        self.seen_ns.insert(ns);
        if self.seen_views.insert((ns, root.dev(), root.ino())) {
            let b = read_limit(&p.join("mountinfo"), 32 << 20)?;
            let text = std::str::from_utf8(&b)?;
            self.aliases.verify(text)?;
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
    fn process(&mut self, p: &Path) -> Result<()> {
        let stamp = id(p)?;
        ensure!(
            !text_ref(&read_limit(&p.join("cmdline"), 4 << 20)?),
            "process command references original {}",
            p.display()
        );
        let mut maps = BufReader::new(File::open(p.join("maps"))?);
        let mut row = String::new();
        let mut total = 0;
        while maps.read_line(&mut row)? > 0 {
            total += row.len();
            ensure!(total <= 1 << 30 && row.len() < 1 << 20, "maps read bound");
            let cols = row.split_whitespace().take(5).collect::<Vec<_>>();
            ensure!(cols.len() == 5, "unexpected maps row");
            let (major, minor) = cols[3].split_once(':').context("maps device")?;
            let dev = libc::makedev(
                u32::from_str_radix(major, 16)?,
                u32::from_str_radix(minor, 16)?,
            );
            ensure!(
                !mentions(row.as_bytes(), RUN)
                    && (dev != DEVICE || !self.inodes.contains(&cols[4].parse()?)),
                "mapped candidate {}",
                p.display()
            );
            row.clear();
        }
        for thread in numeric(&p.join("task"))? {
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
pub(super) fn gates(l: &Ledger, review: &str) -> Result<()> {
    let r = evidence::pinned_json(
        &Path::new(OUT).join(format!("review-{review}.json")),
        1 << 20,
        review,
    )?;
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
    let target = Path::new(RUN).join(PARENT).join(WORK).join(&l.scope);
    let mut inodes: HashSet<_> = l.files.values().map(|f| f.ino).collect();
    inodes.extend([l.target.ino, l.run_inode, l.work_inode]);
    let mut c = Live {
        inodes,
        aliases: Aliases::from_host(&target)?,
        seen_ns: HashSet::new(),
        seen_views: HashSet::new(),
        held_ns: HashSet::new(),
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
            let raw = fs::read_to_string(b)?;
            ensure!(!mentions(raw.as_bytes(), RUN), "loop device holds original");
            let path = Path::new(raw.trim_end());
            let m = fs::metadata(path)
                .with_context(|| format!("cannot resolve loop backing {}", path.display()))?;
            ensure!(
                m.dev() != DEVICE || !c.inodes.contains(&m.ino()),
                "loop alias to original"
            );
        }
    }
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
    ensure!(
        c.held_ns.is_subset(&c.seen_ns),
        "uninspected detached mount namespace"
    );
    for u in [UNIT, GUARD, TIMER, WATCHER] {
        inactive(u)?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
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
    fn keeps_retry_generation_disjoint() {
        assert!(!text_ref(
            b"/home/ubuntu/.jetstreamer-private/qualification-230-99689371-retained-v2"
        ));
        assert!(text_ref(format!("--scratch={RUN}/scratch").as_bytes()));
        assert!(text_ref(GUARD.as_bytes()));
    }
}
