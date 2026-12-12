//! Inspect the kernel devtmpfs view independently of the host-root inode.
use super::*;
use std::collections::BTreeSet;

#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub(super) struct Graph {
    root_device: u64,
    root_inode: u64,
    mountinfo_sha256: String,
}
fn graph(root: (u64, u64), text: &str) -> Result<Graph> {
    ensure!(
        root.0 != DEVICE && libc::major(root.0) == 0 && root.1 == 1,
        "root is not the devtmpfs superblock root"
    );
    let mut lines = text.lines();
    let line = lines.next().context("empty kernel mountinfo")?;
    ensure!(lines.next().is_none(), "multiple kernel mounts");
    let f: Vec<_> = line.split_ascii_whitespace().collect();
    ensure!(
        f.len() == 10
            && f[0].parse::<u64>().is_ok_and(|i| i != 0)
            && f[1].parse::<u64>().is_ok_and(|i| i != 0)
            && f[2] == format!("{}:{}", libc::major(root.0), libc::minor(root.0))
            && f[3] == "/"
            && f[4] == "/"
            && f[6] == "-"
            && f[7] == "devtmpfs"
            && f[8] == "devtmpfs",
        "unexpected root, device, propagation, mount or filesystem"
    );
    let options = f[5].split(',').collect::<BTreeSet<_>>();
    ensure!(
        options.contains("rw") && options.contains("nosuid") && options.contains("noexec"),
        "unexpected devtmpfs root flags"
    );
    Ok(Graph {
        root_device: root.0,
        root_inode: root.1,
        mountinfo_sha256: format!("{:x}", Sha256::digest(text.as_bytes())),
    })
}
const PF_KTHREAD: u64 = 0x00200000;
fn kernel_flags(p: &Path) -> Result<bool> {
    flags_from_stat(&fs::read_to_string(p.join("stat"))?)
}
fn flags_from_stat(st: &str) -> Result<bool> {
    let fields = st
        .rsplit_once(')')
        .context("task stat")?
        .1
        .split_ascii_whitespace()
        .collect::<Vec<_>>();
    Ok(fields.get(6).context("missing flags")?.parse::<u64>()? & PF_KTHREAD != 0)
}

#[derive(Default)]
pub(super) struct Members {
    userspace: BTreeMap<u64, PathBuf>,
    incomplete: BTreeMap<u64, String>,
    kernel: BTreeMap<u64, (Graph, BTreeMap<PathBuf, String>)>,
}
type Tasks = BTreeMap<PathBuf, String>;
type Resolved = BTreeMap<u64, (Graph, Tasks)>;
fn same_graph(ns: u64, before: &Graph, after: &Graph) -> Result<()> {
    ensure!(
        before == after,
        "kernel root or mount graph changed in namespace {ns}: {before:?} -> {after:?}"
    );
    Ok(())
}
fn same_members(wanted: &Resolved, present: &BTreeMap<u64, Tasks>) -> Result<()> {
    for (ns, (_, members)) in wanted {
        ensure!(
            present.get(ns) == Some(members),
            "kernel-thread membership/startticks changed in namespace {ns}"
        );
    }
    Ok(())
}
impl Members {
    pub(super) fn observe_task(&mut self, ns: u64, p: &Path) -> Result<bool> {
        let kernel = kernel_flags(p)?;
        if !kernel {
            self.userspace.entry(ns).or_insert_with(|| p.into());
        }
        Ok(kernel)
    }
    pub(super) fn unresolved(&mut self, ns: u64, why: String) {
        self.incomplete.entry(ns).or_insert(why);
    }
    pub(super) fn observe_view(
        &mut self,
        ns: u64,
        p: &Path,
        root: (u64, u64),
        text: &str,
    ) -> Result<()> {
        match graph(root, text) {
            Ok(g) => {
                let (first, members) = self
                    .kernel
                    .entry(ns)
                    .or_insert_with(|| (g.clone(), BTreeMap::new()));
                same_graph(ns, first, &g)?;
                members.insert(p.into(), id(p)?);
            }
            Err(e) => self.unresolved(ns, format!("{}: {e}", p.display())),
        }
        Ok(())
    }
    pub(super) fn classify(
        &self,
        seen: &HashSet<u64>,
        whole: &HashSet<u64>,
        held: &HashSet<u64>,
    ) -> Result<BTreeMap<u64, (Graph, BTreeMap<PathBuf, String>)>> {
        let detached = held.difference(seen).copied().collect::<BTreeSet<_>>();
        let mut issues = Vec::new();
        if !detached.is_empty() {
            issues.push(format!(
                "held namespace without an inspected task: {detached:?}"
            ));
        }
        let mut resolved = BTreeMap::new();
        for ns in seen.difference(whole).copied().collect::<BTreeSet<_>>() {
            if let Some(p) = self.userspace.get(&ns) {
                issues.push(format!(
                    "userspace chroot namespace {ns}, task {}",
                    p.display()
                ));
            } else if held.contains(&ns) {
                issues.push(format!(
                    "kernel-only namespace {ns} also has a held namespace reference"
                ));
            } else if let Some(why) = self.incomplete.get(&ns) {
                issues.push(format!("unresolved kernel mount namespace {ns}: {why}"));
            } else if let Some(graph) = self.kernel.get(&ns) {
                resolved.insert(ns, graph.clone());
            } else {
                issues.push(format!("namespace {ns} has no complete devtmpfs view"));
            }
        }
        ensure!(issues.is_empty(), "{}", issues.join(" | "));
        Ok(resolved)
    }
}
fn member_again(
    p: &Path,
    wanted: &BTreeMap<u64, (Graph, BTreeMap<PathBuf, String>)>,
    members: &mut BTreeMap<u64, BTreeMap<PathBuf, String>>,
) -> Result<()> {
    let ns = match fs::metadata(p.join("ns/mnt")) {
        Ok(m) => m.ino(),
        Err(e) if e.kind() == io::ErrorKind::NotFound && detached_fs(p)? => return Ok(()),
        Err(e) => return Err(e.into()),
    };
    if let Some((expected, _)) = wanted.get(&ns) {
        let before = id(p)?;
        ensure!(
            kernel_flags(p)?,
            "userspace entered kernel namespace {ns} at {}",
            p.display()
        );
        let root = fs::metadata(p.join("root"))?;
        let data = read_limit(&p.join("mountinfo"), 32 << 20)?;
        let current = graph((root.dev(), root.ino()), std::str::from_utf8(&data)?)
            .with_context(|| format!("kernel namespace {ns} at {}", p.display()))?;
        same_graph(ns, expected, &current)?;
        ensure!(
            id(p)? == before && fs::metadata(p.join("ns/mnt"))?.ino() == ns,
            "kernel namespace {ns} changed at {}",
            p.display()
        );
        members.entry(ns).or_default().insert(p.into(), before);
    }
    Ok(())
}
pub(super) fn recheck(wanted: &BTreeMap<u64, (Graph, BTreeMap<PathBuf, String>)>) -> Result<()> {
    if wanted.is_empty() {
        return Ok(());
    }
    let mut present = BTreeMap::new();
    for p in numeric(Path::new("/proc"))? {
        let tasks = match numeric(&p.join("task")) {
            Ok(t) => t,
            Err(e) if p.try_exists()? => return Err(e),
            Err(_) => continue,
        };
        for t in tasks {
            if let Err(e) = member_again(&t, wanted, &mut present) {
                let vanished = e.downcast_ref::<io::Error>().is_some_and(|err| {
                    matches!(err.raw_os_error(), Some(libc::ENOENT) | Some(libc::ESRCH))
                });
                if !vanished || t.try_exists()? {
                    return Err(e);
                }
            }
        }
    }
    same_members(wanted, &present)
}

#[cfg(test)]
mod tests {
    use super::*;
    const SAMPLE: &str = "9 8 0:7 / / rw,nosuid,noexec,relatime - devtmpfs devtmpfs rw,size=4096k,nr_inodes=138360573,mode=755,inode64\n";
    #[test]
    fn kernel_devtmpfs_accepts_only_single_verified_disjoint_root() {
        assert!(flags_from_stat("4 (ordinary) S 0 0 0 0 0 2130240").unwrap());
        assert!(!flags_from_stat("4 (kdevtmpfs) S 0 0 0 0 0 64").unwrap());
        assert!(flags_from_stat("4 (kdevtmpfs) S 0 0").is_err());
        let g = graph((7, 1), SAMPLE).unwrap();
        for txt in [
            SAMPLE.repeat(2),
            SAMPLE.replace("0:7", "259:1"),
            SAMPLE.replace(" / / ", " /dir / "),
            SAMPLE.replace(" / / ", " / /else "),
            SAMPLE.replace("devtmpfs devtmpfs", "tmpfs tmpfs"),
            SAMPLE.replace(" - ", " shared:1 - "),
            SAMPLE.replace("noexec,", ""),
        ] {
            assert!(graph((7, 1), &txt).is_err());
        }
        assert!(graph((DEVICE, 1), SAMPLE).is_err());
        assert!(graph((7, 2), SAMPLE).is_err());
        assert!(
            same_graph(
                11,
                &g,
                &graph((7, 1), &SAMPLE.replace("9 8", "10 8")).unwrap()
            )
            .is_err()
        );
    }
    #[test]
    fn unresolved_userspace_detached_and_changed_graph_stay_blocked() {
        let ns = 101;
        let observed = HashSet::from([ns, 9]);
        let whole = HashSet::from([9]);
        let held = HashSet::new();
        let mut m = Members::default();
        assert!(m.classify(&observed, &whole, &held).is_err());
        m.kernel.insert(
            ns,
            (
                graph((7, 1), SAMPLE).unwrap(),
                BTreeMap::from([(PathBuf::from("/task/3"), "44".into())]),
            ),
        );
        assert_eq!(m.classify(&observed, &whole, &held).unwrap().len(), 1);
        m.userspace.insert(ns, PathBuf::from("/task/4"));
        assert!(
            m.classify(&observed, &whole, &held)
                .unwrap_err()
                .to_string()
                .contains("userspace chroot")
        );
        m.userspace.clear();
        assert!(m.classify(&observed, &whole, &HashSet::from([ns])).is_err());
        assert!(
            m.classify(&observed, &whole, &HashSet::from([102]))
                .unwrap_err()
                .to_string()
                .contains("without an inspected task")
        );
        m.unresolved(ns, "changed root".into());
        assert!(m.classify(&observed, &whole, &held).is_err());
    }
    #[test]
    fn changed_kernel_thread_startticks_membership_or_mount_policy_refuses() {
        let ns = 27;
        let path = PathBuf::from("/proc/27/task/27");
        let subjects = BTreeMap::from([(path.clone(), "991".into())]);
        let original = graph((7, 1), SAMPLE).unwrap();
        let expected = BTreeMap::from([(ns, (original.clone(), subjects.clone()))]);
        assert!(same_members(&expected, &BTreeMap::from([(ns, subjects)])).is_ok());
        assert!(same_members(&expected, &BTreeMap::new()).is_err());
        assert!(
            same_members(
                &expected,
                &BTreeMap::from([(ns, BTreeMap::from([(path, "992".into())]))])
            )
            .is_err()
        );
        let changed = graph((7, 1), &SAMPLE.replace("size=4096k", "size=2048k")).unwrap();
        assert!(same_graph(ns, &original, &changed).is_err());
    }
    #[test]
    #[ignore = "reads only the pinned historical namespace diagnostics and failed drain"]
    fn actual_v2_negative_was_the_disjoint_kernel_devtmpfs_graph() {
        let dir = Path::new(
            "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/original-230-staging-review-v991-dec12-v4",
        );
        let k = evidence::pinned_json(
            &dir.join("kthread-topology.json"),
            8192,
            "b06dff012c10af07dfa6ee7b490a76a05aad146e808c4e9e15859f2f127531dc",
        )
        .unwrap();
        let topology = evidence::pinned_json(
            &dir.join("mount-topology.json"),
            16384,
            "30d36b3961c48b31be2ec932fe0368680ef0253e91bd51f588bb09396506030f",
        )
        .unwrap();
        let failure = evidence::pinned_json(
            &dir.join("failed-drain.json"),
            8192,
            "029e0cb2c357549bc6b79e497384223261a7effb0f218f18abf70b8158f7dd66",
        )
        .unwrap();
        assert_eq!(failure["bytes_retired"], 0);
        assert_eq!(
            failure["actor"]["InvocationID"],
            "b18f94396d1d46e5befd9cd4598fc1a6"
        );
        let views = topology["views"].as_object().unwrap();
        let distinct = views
            .iter()
            .filter(|(_, v)| v["matches"] == false)
            .collect::<Vec<_>>();
        assert_eq!(distinct.len(), 1);
        let (ns, v) = distinct[0];
        assert_eq!(ns, &k["ns"].as_u64().unwrap().to_string());
        assert_eq!(v["pid"], k["pid"].as_u64().unwrap().to_string());
        assert_eq!(v["has_campaign_device"], false);
        assert_eq!(k["unseen"], json!([]));
        assert_eq!(k["held_refs"], json!({}));
        assert!(k["flags"].as_u64().unwrap() & PF_KTHREAD != 0);
        graph(
            (v["dev"].as_u64().unwrap(), v["inode"].as_u64().unwrap()),
            k["mountinfo"].as_str().unwrap(),
        )
        .unwrap();
    }
}
