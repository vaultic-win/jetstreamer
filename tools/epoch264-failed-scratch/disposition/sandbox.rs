//! Identity-bound exception for one service-owned, same-path writable mount.
use super::*;
use std::sync::OnceLock;

struct View {
    ns: u64,
    target: PathBuf,
    graph_sha: String,
    unit: String,
    parent_pid: u32,
    native_pid: u32,
    parent_ticks: u64,
    native_ticks: u64,
    fragment: (PathBuf, String),
}
static OWN: OnceLock<View> = OnceLock::new();
pub(super) fn unit() -> Result<&'static str> {
    Ok(&OWN.get().context("transaction not initialized")?.unit)
}
pub(super) fn fragment() -> Result<(PathBuf, String)> {
    Ok(OWN.get().context("no active transaction")?.fragment.clone())
}
fn mount_table(text: &str) -> Result<Vec<Vec<&str>>> {
    text.lines()
        .map(|l| {
            let f = l.split_ascii_whitespace().collect::<Vec<_>>();
            ensure!(f.len() >= 10 && f.contains(&"-"), "malformed mount graph");
            Ok(f)
        })
        .collect()
}
fn effective<'a>(table: &'a [Vec<&'a str>], p: &Path) -> Result<&'a Vec<&'a str>> {
    let candidates = table.iter().filter(|r| p.starts_with(r[4]));
    let max = candidates
        .clone()
        .map(|r| Path::new(r[4]).components().count())
        .max()
        .context("mount absent")?;
    let mut hits = candidates.filter(|r| Path::new(r[4]).components().count() == max);
    let hit = hits.next().context("no covering mount")?;
    ensure!(hits.next().is_none(), "stacked mounts");
    Ok(hit)
}
fn mode(row: &[&str], k: &str) -> bool {
    row[5].split(',').any(|v| v == k)
}
fn exact_graph(own: &str, host: &str, path: &Path) -> Result<()> {
    let local = mount_table(own)?;
    let global = mount_table(host)?;
    let base = effective(&global, path)?;
    let hit = effective(&local, path)?;
    let parent = effective(&local, path.parent().context("target parent")?)?;
    let disk = format!("{}:{}", libc::major(DEVICE), libc::minor(DEVICE));
    let root = Path::new(base[3]).join(path.strip_prefix(base[4])?);
    ensure!(
        base[2] == disk
            && hit[2] == disk
            && hit[4] == path.to_str().context("non-UTF8 path")?
            && Path::new(hit[3]) == root
            && hit[0] != parent[0]
            && mode(hit, "rw")
            && mode(parent, "ro")
            && hit.iter().skip_while(|s| **s != "-").nth(1) == Some(&"ext4")
            && !global.iter().any(|r| Path::new(r[4]).starts_with(path)),
        "unexpected shard bind or writable parent"
    );
    ensure!(
        local
            .iter()
            .filter(|r| Path::new(r[4]).starts_with(path))
            .count()
            == 1,
        "nested shard mount"
    );
    ensure!(
        local
            .iter()
            .filter(|r| Path::new(r[4]).starts_with(RUN))
            .all(|r| Path::new(r[4]) == path || mode(r, "ro")),
        "extra writable mount below failed run"
    );
    Ok(())
}
fn ticks(pid: u32) -> Result<u64> {
    let s = fs::read_to_string(format!("/proc/{pid}/stat"))?;
    Ok(s.rsplit_once(')')
        .context("stat")?
        .1
        .split_ascii_whitespace()
        .nth(19)
        .context("ticks")?
        .parse()?)
}
fn pid1(unit: &str, k: &str) -> Result<String> {
    let r = std::process::Command::new("/usr/bin/systemctl")
        .args(["show", "--value", "--property", k, unit])
        .output()?;
    ensure!(r.status.success(), "PID1 property {k}");
    Ok(String::from_utf8(r.stdout)?.trim().into())
}
pub(super) fn install(i: usize, phase: &str, plan: &Value, kit: &Path) -> Result<()> {
    ensure!(
        i < 4
            && phase.starts_with(&format!("apply-{i}-"))
            && phase
                .rsplit('-')
                .next()
                .is_some_and(|n| n.len() == 16 && n.bytes().all(|x| x.is_ascii_digit() || matches!(x,b'a'..=b'f'))),
        "phase nonce/scope"
    );
    let unit = format!("qa-foundation-264-114149276-original-shard-disposition-{phase}-dec12-v1.service");
    let iid = std::env::var("INVOCATION_ID")?;
    let cgroup = format!("0::/system.slice/{unit}");
    let parent_pid = unsafe { libc::getppid() } as u32;
    let native_pid = std::process::id();
    ensure!(
        iid.len() == 32
            && iid == pid1(&unit, "InvocationID")?
            && pid1(&unit, "MainPID")? == parent_pid.to_string()
            && pid1(&unit, "Transient")? == "yes"
            && pid1(&unit, "Restart")? == "no"
            && pid1(&unit, "DropInPaths")?.is_empty()
            && pid1(&unit, "OnFailure")?.is_empty()
            && pid1(&unit, "OnSuccess")?.is_empty()
            && fs::read_to_string("/proc/self/cgroup")?.trim() == cgroup
            && fs::read_to_string(format!("/proc/{parent_pid}/cgroup"))?.trim() == cgroup,
        "foreign service"
    );
    let target = Path::new(RUN).join(PARENT).join(WORK).join(TARGETS[i].0);
    let ns = fs::metadata("/proc/self/ns/mnt")?.ino();
    ensure!(
        ns != fs::metadata("/proc/1/ns/mnt")?.ino()
            && ns == fs::metadata(format!("/proc/{parent_pid}/ns/mnt"))?.ino(),
        "foreign mount namespace"
    );
    let graph = fs::read_to_string("/proc/self/mountinfo")?;
    exact_graph(&graph, &fs::read_to_string("/proc/1/mountinfo")?, &target)?;
    let table = mount_table(&graph)?;
    for p in [
        Path::new(RUN),
        Path::new(STATE),
        Path::new(OUT).parent().unwrap(),
        kit,
    ] {
        ensure!(mode(effective(&table, p)?, "ro"), "outside anchor writable");
    }
    let mut allowed = pid1(&unit, "ReadWritePaths")?
        .split_whitespace()
        .map(PathBuf::from)
        .collect::<Vec<_>>();
    let mut want = vec![
        PathBuf::from(OUT),
        target.clone(),
        kit.join("output").join(phase),
    ];
    allowed.sort();
    want.sort();
    ensure!(
        allowed == want
            && pid1(&unit, "ProtectSystem")? == "strict"
            && pid1(&unit, "ProtectHome")? == "read-only",
        "write contract"
    );
    let f = PathBuf::from(pid1(&unit, "FragmentPath")?);
    ensure!(
        f == Path::new("/run/systemd/transient").join(&unit),
        "foreign fragment"
    );
    let launch: Value = serde_json::from_slice(&fs::read(
        kit.join("control").join(phase).join("launch.json"),
    )?)?;
    ensure!(
        launch["owner"]["InvocationID"] == iid
            && launch["admission"] == plan["admission"]
            && launch["service_fragment"]["path"] == json!(f),
        "launch identity"
    );
    let bytes = fs::read(&f)?;
    let h = format!("{:x}", Sha256::digest(bytes));
    ensure!(
        launch["service_fragment"]["sha256"] == h && fs::metadata(&f)?.uid() == 0,
        "fragment changed"
    );
    OWN.set(View {
        ns,
        target,
        graph_sha: format!("{:x}", Sha256::digest(graph)),
        unit,
        parent_pid,
        native_pid,
        parent_ticks: ticks(parent_pid)?,
        native_ticks: ticks(native_pid)?,
        fragment: (f, h),
    })
    .map_err(|_| anyhow::anyhow!("duplicate view"))?;
    Ok(())
}
pub(super) fn task(ns: u64, p: &Path) -> Result<()> {
    let Some(v) = OWN.get() else { return Ok(()) };
    if ns != v.ns {
        return Ok(());
    }
    let status = fs::read_to_string(p.join("status"))?;
    let tgid: u32 = status
        .lines()
        .find_map(|s| s.strip_prefix("Tgid:"))
        .context("missing tgid")?
        .trim()
        .parse()?;
    ensure!(
        (tgid == v.parent_pid && ticks(tgid)? == v.parent_ticks)
            || (tgid == v.native_pid && ticks(tgid)? == v.native_ticks),
        "foreign member in writer namespace"
    );
    ensure!(
        fs::read_to_string(p.join("cgroup"))?.trim() == format!("0::/system.slice/{}", v.unit),
        "cgroup changed"
    );
    Ok(())
}
pub(super) fn mount_exception(
    ns: u64,
    text: &str,
    target: &Path,
    src: &Path,
    dst: &Path,
    dev: &str,
    expected: &Path,
) -> bool {
    OWN.get().is_some_and(|v| {
        ns == v.ns
            && target == v.target
            && dst == target
            && src == expected
            && dev == format!("{}:{}", libc::major(DEVICE), libc::minor(DEVICE))
            && format!("{:x}", Sha256::digest(text)) == v.graph_sha
    })
}
pub(super) fn exact_target(work: &File, rel: &str, i: usize) -> Result<File> {
    ensure!(i < 4 && rel == TARGETS[i].0, "numeric target only");
    let p = Path::new(rel);
    match beneath(work, p, libc::O_DIRECTORY, true) {
        Ok(f) => Ok(f),
        Err(e) if e.raw_os_error() == Some(libc::EXDEV) => {
            let v = OWN.get().context("unqualified mount crossing")?;
            ensure!(
                i < 4 && v.target == Path::new(RUN).join(PARENT).join(WORK).join(rel),
                "wrong bind"
            );
            let graph = fs::read_to_string("/proc/self/mountinfo")?;
            ensure!(
                format!("{:x}", Sha256::digest(graph)) == v.graph_sha,
                "mount graph changed"
            );
            let parent = beneath(
                work,
                p.parent().context("shard parent")?,
                libc::O_DIRECTORY,
                true,
            )?;
            let f = beneath(
                &parent,
                Path::new(p.file_name().context("shard basename")?),
                libc::O_DIRECTORY,
                false,
            )?;
            ensure!(
                f.metadata()?.dev() == DEVICE && f.metadata()?.ino() == TARGETS[i].1,
                "foreign mount identity"
            );
            Ok(f)
        }
        Err(e) => Err(e.into()),
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn unpacked_scope_refused_before_any_open() {
        let root=File::open("/").unwrap();
        for (i,rel) in [(4,"unpacked/accounts"),(usize::MAX,"accounts-state/0"),(0,"accounts-state/1"),(0,"../accounts-state/0")] {
            assert!(exact_target(&root,rel,i).is_err());
        }
    }
    #[test]
    fn writable_scope_requires_the_single_canonical_ext4_mount_and_readonly_parent() {
        let d = format!("{}:{}", libc::major(DEVICE), libc::minor(DEVICE));
        let host = format!("1 0 {d} / / rw - ext4 /dev/root rw\n");
        let own = format!(
            "1 0 {d} / / ro - ext4 /dev/root rw\n2 1 {d} /a/0 /a/0 rw - ext4 /dev/root rw\n"
        );
        let p = Path::new("/a/0");
        assert!(exact_graph(&own, &host, p).is_ok());
        for bad in [
            own.replace("/ / ro", "/ / rw"),
            own.replace("/a/0 /a/0", "/a/1 /a/0"),
            own.replace("/a/0 rw", "/a/0 ro"),
            format!("{own}2 1 {d} /a/0 /a/0 rw - ext4 /dev/root rw\n"),
        ] {
            assert!(exact_graph(&bad, &host, p).is_err());
        }
    }
}
