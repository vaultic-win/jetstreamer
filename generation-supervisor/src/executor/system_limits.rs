//! Hard limits for a historical worker's system scope. The caller binds the
//! cgroup to the live guardian and supplies the CPUs from the same order.
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs::{self, File},
    io::Read,
    num::NonZeroU64,
    os::unix::fs::{FileTypeExt, MetadataExt, OpenOptionsExt},
    path::{Path, PathBuf},
};

#[derive(Clone, Debug, Default, Eq, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct SystemLimits {
    /// 100 represents one CPU's worth of time across the whole scope.
    pub cpu_quota_percent: u32,
    /// Include each mapper and its backing disks. Use the whole disk for a partition.
    pub devices: Vec<DeviceLimit>,
    /// Optional host full I/O PSI avg10 trigger in hundredths of a percent.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub snapshot_io_pause_bp: Option<u16>,
}

#[derive(Clone, Debug, Default, Eq, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct DeviceLimit {
    pub path: PathBuf,
    pub major: u32,
    pub minor: u32,
    /// Bytes per second, as reported by io.max.
    pub read_bps: u64,
    pub write_bps: u64,
}

// Linux dev_t uses a 12-bit major and a 20-bit minor.
fn valid_device(major: u32, minor: u32) -> bool {
    (1..1 << 12).contains(&major) && minor < 1 << 20
}

type DeviceId = (u32, u32);

fn device_id(s: &str) -> Result<DeviceId> {
    let (major, minor) = s.split_once(':').context("missing device number")?;
    let id = (
        u32::try_from(number(major)?)?,
        u32::try_from(number(minor)?)?,
    );
    ensure!(valid_device(id.0, id.1), "invalid block device {s}");
    Ok(id)
}

fn sysfs_id(node: &Path) -> Result<DeviceId> {
    let text = control(node, "dev")?;
    device_id(text.strip_suffix('\n').unwrap_or(&text))
}

// The sysfs block graph can be a DAG. For example two RAID members may
// resolve through different partitions on the same disk.
#[derive(Default)]
struct BlockGraph {
    visiting: BTreeSet<DeviceId>,
    visited: BTreeSet<DeviceId>,
    required: BTreeSet<DeviceId>,
}

impl BlockGraph {
    fn visit(&mut self, sys: &Path, id: DeviceId, via: Option<&Path>) -> Result<()> {
        let (major, minor) = id;
        ensure!(
            valid_device(major, minor),
            "filesystem has no local block device"
        );
        let index = sys.join("dev/block").join(format!("{major}:{minor}"));
        let node = fs::canonicalize(&index)
            .with_context(|| format!("missing block device {major}:{minor}"))?;
        ensure!(
            node.starts_with(sys.join("devices"))
                && via.is_none_or(|expected| expected == node.as_path())
                && sysfs_id(&node)? == id,
            "inconsistent sysfs identity for {major}:{minor}"
        );
        if self.visited.contains(&id) {
            return Ok(());
        }
        ensure!(
            self.visiting.len() < 64 && self.visiting.insert(id),
            "cyclic or excessively deep block topology at {major}:{minor}"
        );

        if node.join("partition").try_exists()? {
            // The kernel's blkcg bandwidth interface addresses whole devices.
            // A partition usually has no slaves/ of its own.
            let part = control(&node, "partition")?;
            ensure!(
                number(part.strip_suffix('\n').unwrap_or(&part))? > 0
                    && (!node.join("slaves").try_exists()?
                        || fs::read_dir(node.join("slaves"))?.next().is_none()),
                "invalid partition"
            );
            let parent = node.parent().context("partition without parent")?;
            self.visit(sys, sysfs_id(parent)?, Some(parent))?;
        } else {
            self.required.insert(id);
            let dir = node.join("slaves");
            ensure!(
                fs::symlink_metadata(&dir)?.is_dir(),
                "invalid slaves directory"
            );
            let mut children = BTreeSet::new();
            for entry in fs::read_dir(&dir)? {
                let entry = entry?;
                let child = fs::canonicalize(entry.path())?;
                ensure!(
                    child.starts_with(sys.join("devices"))
                        && child.file_name() == Some(entry.file_name().as_os_str()),
                    "invalid sysfs slave of {major}:{minor}"
                );
                let child_id = sysfs_id(&child)?;
                ensure!(children.insert(child_id), "duplicate block slave");
                self.visit(sys, child_id, Some(&child))?;
            }
            // An empty or file-backed virtual device cannot establish which
            // disks carry the traffic using the block graph alone.
            ensure!(
                !children.is_empty() || !node.starts_with(sys.join("devices/virtual/block")),
                "no backing devices for virtual block device {major}:{minor}"
            );
        }
        self.visiting.remove(&id);
        self.visited.insert(id);
        Ok(())
    }
}

fn device_path(path: &Path) -> bool {
    // Keep each systemd path literal, with no specifiers or extra tokens.
    // /dev/fd and standard streams would resolve in the manager's process.
    if path.starts_with("/dev/fd")
        || matches!(
            path.to_str(),
            Some("/dev/stdin" | "/dev/stdout" | "/dev/stderr")
        )
    {
        return false;
    }
    path.to_str()
        .and_then(|s| s.strip_prefix("/dev/"))
        .is_some_and(|s| {
            s.len() + 5 < libc::PATH_MAX as usize
                && s.split('/').all(|part| {
                    !matches!(part, "" | "." | "..")
                        && part.len() <= 255
                        && part
                            .bytes()
                            .all(|b| b.is_ascii_alphanumeric() || b"_.-+:@".contains(&b))
                })
        })
}

impl DeviceLimit {
    fn check_node(&self, is_block: bool, rdev: libc::dev_t) -> Result<()> {
        ensure!(
            is_block && rdev == libc::makedev(self.major, self.minor),
            "wrong block device for {}",
            self.path.display()
        );
        Ok(())
    }
}

impl SystemLimits {
    /// The guardian paces logical snapshot reads even on cache hits.
    pub(crate) fn snapshot_read_rate(&self) -> Option<NonZeroU64> {
        self.devices
            .iter()
            .map(|d| d.read_bps)
            .min()
            .and_then(NonZeroU64::new)
    }

    /// Structural checks only, also usable when loading a saved order.
    pub fn validate(&self) -> Result<()> {
        ensure!(
            (1..=libc::CPU_SETSIZE as u32 * 100).contains(&self.cpu_quota_percent),
            "invalid CPU quota"
        );
        if let Some(bp) = self.snapshot_io_pause_bp {
            ensure!(
                (1..=10_000).contains(&bp),
                "invalid snapshot I/O pause threshold"
            );
        }
        ensure!(!self.devices.is_empty(), "no I/O limits");
        let mut paths = BTreeSet::new();
        let mut ids = BTreeSet::new();
        for d in &self.devices {
            ensure!(
                device_path(&d.path) && paths.insert(&d.path),
                "invalid or duplicate device path"
            );
            ensure!(
                valid_device(d.major, d.minor) && ids.insert((d.major, d.minor)),
                "invalid or duplicate block device"
            );
            ensure!(
                (1..u64::MAX).contains(&d.read_bps) && (1..u64::MAX).contains(&d.write_bps),
                "expected finite positive read and write limits"
            );
        }
        Ok(())
    }

    /// Exact aggregate of identical historical scopes. Only the rate and
    /// CPU allowances scale. The pause threshold applies to the host.
    pub(crate) fn aggregate(&self, lanes: u32) -> Result<Self> {
        let mut total = self.clone();
        total.cpu_quota_percent = total
            .cpu_quota_percent
            .checked_mul(lanes)
            .context("CPU quota overflow")?;
        for d in &mut total.devices {
            d.read_bps = d
                .read_bps
                .checked_mul(u64::from(lanes))
                .context("read budget overflow")?;
            d.write_bps = d
                .write_bps
                .checked_mul(u64::from(lanes))
                .context("write budget overflow")?;
        }
        self.check_budget(usize::try_from(lanes)?, &total)?;
        Ok(total)
    }

    /// Check the worst case with every lane using its full scope allowance.
    /// Each mapper and backing device has its own aggregate ceiling.
    pub fn check_budget(&self, lanes: usize, budget: &Self) -> Result<()> {
        self.validate()?;
        budget.validate()?;
        let lanes = u32::try_from(lanes).context("invalid system scope count")?;
        ensure!(lanes > 0, "expected at least one system scope");
        ensure!(
            self.snapshot_io_pause_bp == budget.snapshot_io_pause_bp,
            "snapshot I/O pause policy differs from the scope budget"
        );
        ensure!(
            self.cpu_quota_percent
                .checked_mul(lanes)
                .is_some_and(|total| total <= budget.cpu_quota_percent),
            "system scopes exceed the aggregate CPU quota"
        );
        let devices: BTreeMap<_, _> = budget
            .devices
            .iter()
            .map(|d| ((d.major, d.minor, &d.path), d))
            .collect();
        ensure!(
            self.devices.len() == devices.len(),
            "scope and budget cover different devices"
        );
        let lanes = u64::from(lanes);
        for d in &self.devices {
            let cap = devices
                .get(&(d.major, d.minor, &d.path))
                .with_context(|| format!("missing scope budget for {}", d.path.display()))?;
            ensure!(
                d.read_bps
                    .checked_mul(lanes)
                    .is_some_and(|r| r <= cap.read_bps)
                    && d.write_bps
                        .checked_mul(lanes)
                        .is_some_and(|w| w <= cap.write_bps),
                "system scopes exceed the aggregate I/O budget for {}",
                d.path.display()
            );
        }
        Ok(())
    }

    /// Check aliases such as /dev/mapper/* without opening a block device.
    /// Every configured whole device must include its entire backing stack.
    pub fn preflight(&self) -> Result<()> {
        self.validate()?;
        for d in &self.devices {
            let resolved = fs::canonicalize(&d.path)
                .with_context(|| format!("resolve {}", d.path.display()))?;
            ensure!(device_path(&resolved), "device alias escaped /dev");
            let meta = fs::symlink_metadata(&resolved)?;
            d.check_node(meta.file_type().is_block_device(), meta.rdev())?;
        }
        self.coverage(Path::new("/sys"), None)
    }

    /// Each path can be on a separate local filesystem. Require both its
    /// filesystem device (or partition parent) and every underlying queue.
    pub(crate) fn check_volume(&self, path: &Path) -> Result<()> {
        self.validate()?;
        let dev = fs::metadata(path)?.dev();
        self.coverage(
            Path::new("/sys"),
            Some((libc::major(dev), libc::minor(dev))),
        )
        .with_context(|| format!("missing I/O coverage for {}", path.display()))
    }

    fn coverage(&self, sys: &Path, volume: Option<DeviceId>) -> Result<()> {
        let configured: BTreeSet<_> = self.devices.iter().map(|d| (d.major, d.minor)).collect();
        let mut graph = BlockGraph::default();
        if let Some(id) = volume {
            graph.visit(sys, id, None)?;
        } else {
            for &id in &configured {
                graph.visit(sys, id, None)?;
            }
            ensure!(
                configured.is_subset(&graph.required),
                "set I/O limits on whole devices, not partitions"
            );
        }
        if let Some((major, minor)) = graph.required.difference(&configured).next() {
            anyhow::bail!("missing I/O limit for block device {major}:{minor}");
        }
        Ok(())
    }

    /// One argv entry per property. Call preflight before dispatch.
    pub fn properties(&self, cpus: &[usize]) -> Vec<String> {
        let cpus = cpus
            .iter()
            .map(usize::to_string)
            .collect::<Vec<_>>()
            .join(",");
        let mut args = vec![
            format!("--property=CPUQuota={}%", self.cpu_quota_percent),
            format!("--property=AllowedCPUs={cpus}"),
        ];
        for d in &self.devices {
            let path = d.path.display();
            args.push(format!(
                "--property=IOReadBandwidthMax={path} {}",
                d.read_bps
            ));
            args.push(format!(
                "--property=IOWriteBandwidthMax={path} {}",
                d.write_bps
            ));
        }
        args
    }

    /// Check actual cgroup v2 state before any payload work, and on recheck.
    pub fn verify(&self, group: &Path, cpus: &[usize]) -> Result<()> {
        self.preflight()?;
        self.check_controls(group, cpus)
    }

    fn check_controls(&self, group: &Path, cpus: &[usize]) -> Result<()> {
        check_cpus(&control(group, "cpuset.cpus.effective")?, cpus)?;
        check_quota(&control(group, "cpu.max")?, self.cpu_quota_percent)?;
        self.check_io(&control(group, "io.max")?)
    }

    fn check_io(&self, text: &str) -> Result<()> {
        let mut expected: BTreeMap<_, _> = self
            .devices
            .iter()
            .map(|d| ((d.major, d.minor), (d.read_bps, d.write_bps)))
            .collect();
        let mut seen = BTreeSet::new();
        for line in text.lines() {
            let mut fields = line.split_ascii_whitespace();
            let id = device_id(fields.next().context("missing device in io.max")?)?;
            let (major, minor) = id;
            ensure!(seen.insert(id), "duplicate io.max device");
            let mut row = BTreeMap::new();
            for field in fields {
                let (key, value) = field.split_once('=').context("invalid io.max field")?;
                ensure!(row.insert(key, value).is_none(), "duplicate io.max field");
            }
            ensure!(
                row.len() == 4
                    && row.get("riops") == Some(&"max")
                    && row.get("wiops") == Some(&"max"),
                "unexpected io.max fields or IOPS limits"
            );
            let read = row.get("rbps").context("missing rbps")?;
            let write = row.get("wbps").context("missing wbps")?;
            match expected.remove(&id) {
                Some((r, w)) => ensure!(
                    number(read)? == r && number(write)? == w,
                    "wrong bandwidth limits on {major}:{minor}"
                ),
                None => ensure!(
                    *read == "max" && *write == "max",
                    "unexpected bandwidth limit on {major}:{minor}"
                ),
            }
        }
        ensure!(
            expected.is_empty(),
            "missing io.max devices {:?}",
            expected.keys()
        );
        Ok(())
    }
}

fn control(group: &Path, name: &str) -> Result<String> {
    let file = File::options()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(group.join(name))
        .with_context(|| format!("open {name}"))?;
    ensure!(file.metadata()?.is_file(), "invalid {name}");
    let mut text = String::new();
    const MAX: u64 = 1 << 20;
    let n = file.take(MAX + 1).read_to_string(&mut text)?;
    ensure!(n > 0 && n as u64 <= MAX, "empty or oversized {name}");
    Ok(text)
}

fn number(s: &str) -> Result<u64> {
    ensure!(
        !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit()) && (s == "0" || !s.starts_with('0')),
        "invalid kernel number {s:?}"
    );
    Ok(s.parse()?)
}

fn check_cpus(text: &str, cpus: &[usize]) -> Result<()> {
    ensure!(!cpus.is_empty(), "empty CPU allocation");
    let mut want = cpus.iter().copied();
    let mut previous = None;
    for span in text.strip_suffix('\n').unwrap_or(text).split(',') {
        let (first, last) = match span.split_once('-') {
            Some((a, b)) => (number(a)?, number(b)?),
            None => {
                let n = number(span)?;
                (n, n)
            }
        };
        ensure!(
            first <= last && last < libc::CPU_SETSIZE as u64 && previous.is_none_or(|n| n < first),
            "invalid effective CPU range"
        );
        for cpu in first..=last {
            ensure!(want.next() == Some(cpu as usize), "wrong effective cpuset");
        }
        previous = Some(last);
    }
    ensure!(want.next().is_none(), "incomplete effective cpuset");
    Ok(())
}

fn check_quota(text: &str, percent: u32) -> Result<()> {
    let mut fields = text.strip_suffix('\n').unwrap_or(text).split(' ');
    let quota = number(fields.next().context("missing CPU quota")?)?;
    let period = number(fields.next().context("missing CPU period")?)?;
    ensure!(
        fields.next().is_none()
            && quota >= 1_000
            && (1_000..=1_000_000).contains(&period)
            && u128::from(quota) * 100 == u128::from(period) * u128::from(percent),
        "wrong cpu.max quota or period"
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::os::unix::fs::symlink;

    const CPUS: &[usize] = &[2, 3, 8];
    const MAPPER: &str = "253:0 rbps=10000 wbps=7000 riops=max wiops=max";
    const LEAF: &str = "259:3 wbps=4000 riops=max rbps=5000 wiops=max";
    const OTHER: &str = "8:1 rbps=max wbps=max riops=max wiops=max";

    fn profile() -> SystemLimits {
        SystemLimits {
            cpu_quota_percent: 150,
            snapshot_io_pause_bp: None,
            devices: vec![
                DeviceLimit {
                    path: "/dev/mapper/scratch".into(),
                    major: 253,
                    minor: 0,
                    read_bps: 10000,
                    write_bps: 7000,
                },
                DeviceLimit {
                    path: "/dev/nvme0n1".into(),
                    major: 259,
                    minor: 3,
                    read_bps: 5000,
                    write_bps: 4000,
                },
            ],
        }
    }

    #[test]
    fn parallel_budget_checks_every_device_and_both_directions() -> Result<()> {
        let mut lane = profile();
        lane.snapshot_io_pause_bp = Some(25);
        let mut budget = lane.clone();
        budget.cpu_quota_percent *= 4;
        for d in &mut budget.devices {
            d.read_bps *= 4;
            d.write_bps *= 4;
        }
        budget.devices.reverse();
        lane.check_budget(4, &budget)?;
        lane.check_budget(3, &budget)?;
        assert!(lane.check_budget(5, &budget).is_err());
        let mut short = budget.clone();
        short.cpu_quota_percent -= 1;
        assert!(lane.check_budget(4, &short).is_err());
        for i in 0..budget.devices.len() {
            let mut short = budget.clone();
            short.devices[i].read_bps -= 1;
            assert!(lane.check_budget(4, &short).is_err());
            let mut short = budget.clone();
            short.devices[i].write_bps -= 1;
            assert!(lane.check_budget(4, &short).is_err());
        }
        Ok(())
    }

    #[test]
    fn parallel_budget_requires_the_same_devices_and_pause_policy() {
        let lane = profile();
        for change in [
            |p: &mut SystemLimits| p.devices[0].path = "/dev/dm-0".into(),
            |p: &mut SystemLimits| p.devices[0].major += 1,
            |p: &mut SystemLimits| p.devices[0].minor += 1,
            |p: &mut SystemLimits| p.devices[0].path = "/dev/nvme0n1".into(),
            |p: &mut SystemLimits| (p.devices[0].major, p.devices[0].minor) = (259, 3),
            |p: &mut SystemLimits| {
                p.devices.pop();
            },
            |p: &mut SystemLimits| p.snapshot_io_pause_bp = Some(25),
            |p: &mut SystemLimits| p.devices[0].read_bps = 0,
            |p: &mut SystemLimits| p.devices[1].write_bps = u64::MAX,
            |p: &mut SystemLimits| p.cpu_quota_percent = 0,
        ] {
            let mut changed = lane.clone();
            change(&mut changed);
            assert!(lane.check_budget(1, &changed).is_err());
            assert!(changed.check_budget(1, &lane).is_err());
        }
    }

    #[test]
    fn parallel_budget_rejects_zero_lanes_and_overflow() -> Result<()> {
        let mut lane = profile();
        let mut budget = lane.clone();
        budget.cpu_quota_percent *= 2;
        for d in &mut budget.devices {
            d.read_bps = u64::MAX - 1;
            d.write_bps = u64::MAX - 1;
        }
        for lanes in [0, 1 << 31, usize::MAX] {
            assert!(lane.check_budget(lanes, &budget).is_err());
        }
        lane.devices[0].read_bps = u64::MAX / 2;
        lane.devices[1].write_bps = u64::MAX / 2;
        lane.check_budget(2, &budget)?;
        lane.devices[0].read_bps += 1;
        assert!(lane.check_budget(2, &budget).is_err());
        lane.devices[0].read_bps -= 1;
        lane.devices[1].write_bps += 1;
        assert!(lane.check_budget(2, &budget).is_err());
        Ok(())
    }

    #[test]
    fn strict_profile_and_literal_systemd_arguments() -> Result<()> {
        let p = profile();
        p.validate()?;
        let json = serde_json::to_value(&p)?;
        assert_eq!(p, serde_json::from_value::<SystemLimits>(json.clone())?);
        let mut unknown = json.clone();
        unknown["cpus"] = serde_json::json!([1]);
        assert!(serde_json::from_value::<SystemLimits>(unknown).is_err());
        let mut unknown = json;
        unknown["devices"][0]["rbps"] = serde_json::json!(10);
        assert!(serde_json::from_value::<SystemLimits>(unknown).is_err());
        assert_eq!(
            p.properties(CPUS),
            [
                "--property=CPUQuota=150%",
                "--property=AllowedCPUs=2,3,8",
                "--property=IOReadBandwidthMax=/dev/mapper/scratch 10000",
                "--property=IOWriteBandwidthMax=/dev/mapper/scratch 7000",
                "--property=IOReadBandwidthMax=/dev/nvme0n1 5000",
                "--property=IOWriteBandwidthMax=/dev/nvme0n1 4000",
            ]
        );
        Ok(())
    }

    #[test]
    fn block_node_type_and_both_device_numbers_are_pinned() -> Result<()> {
        let p = profile();
        let device = &p.devices[1];
        device.check_node(true, libc::makedev(259, 3))?;
        assert!(device.check_node(false, libc::makedev(259, 3)).is_err());
        assert!(device.check_node(true, libc::makedev(259, 4)).is_err());
        assert!(device.check_node(true, libc::makedev(3, 3)).is_err());
        assert!(device_path(Path::new("/dev/dm-0")));
        assert!(device_path(Path::new("/dev/block/259:3")));
        assert!(!device_path(Path::new("/proc/self/fd/3")));
        Ok(())
    }

    #[test]
    fn invalid_limits_or_duplicate_device_aliases_fail_closed() {
        assert!(SystemLimits::default().validate().is_err());
        for bad in [
            "",
            "/dev",
            "dev/foo",
            "/devil/x",
            "/dev/fd/3",
            "/dev/stdin",
            "/dev/./x",
            "/dev//x",
            "/dev/foo/../x",
            "/dev/x/",
            "/dev/x y",
            "/dev/x\ny",
            "/dev/%i",
            "/dev/x\0y",
            "/dev/x\\x20",
            "/dev/nvme0n1",
        ] {
            let mut p = profile();
            p.devices[0].path = bad.into();
            assert!(p.validate().is_err(), "{bad:?}");
        }
        for (major, minor) in [(0, 1), (4096, 0), (8, 1 << 20), (259, 3)] {
            let mut p = profile();
            p.devices[0].major = major;
            p.devices[0].minor = minor;
            assert!(p.validate().is_err());
        }
        for n in [0, u64::MAX] {
            let mut p = profile();
            p.devices[0].read_bps = n;
            assert!(p.validate().is_err());
            p.devices[0].read_bps = 1;
            p.devices[1].write_bps = n;
            assert!(p.validate().is_err());
        }
        for percent in [0, u32::MAX] {
            let mut p = profile();
            p.cpu_quota_percent = percent;
            assert!(p.validate().is_err());
        }
        let mut p = profile();
        p.devices.clear();
        assert!(p.validate().is_err());
    }

    #[test]
    fn effective_cpuset_must_match_the_whole_order() -> Result<()> {
        check_cpus("2-3,8\n", CPUS)?;
        check_cpus("2,3,8", CPUS)?;
        for bad in [
            "",
            ",2-3,8",
            "2-3,8,",
            "2-3,,8",
            "2-3",
            "2-4,8",
            "2-3,7",
            "2-3,3,8",
            "2-3,8\n\n",
            "8,2-3",
            "3-2,8",
            "2-3,+8",
            "2-4294967295",
        ] {
            assert!(check_cpus(bad, CPUS).is_err(), "{bad:?}");
        }
        assert!(check_cpus("2,2", &[2, 2]).is_err());
        assert!(check_cpus("8,2", &[8, 2]).is_err());
        assert!(check_cpus("", &[]).is_err());
        Ok(())
    }

    #[test]
    fn finite_cpu_quota_uses_exact_ratio() -> Result<()> {
        check_quota("150000 100000\n", 150)?;
        check_quota("75000 50000", 150)?;
        for bad in [
            "max 100000",
            "0 0",
            "150000",
            "150000 100000 extra",
            "150001 100000",
            "149999 100000",
            "150 100",
            "15000000 10000000",
            "18446744073709551615 100000",
            "+150000 100000",
            "150000\n100000",
        ] {
            assert!(check_quota(bad, 150).is_err(), "{bad:?}");
        }
        Ok(())
    }

    #[test]
    fn exact_all_device_io_limits_are_required() -> Result<()> {
        let p = profile();
        p.check_io(&format!("{LEAF}\n{OTHER}\n{MAPPER}\n"))?;
        for bad in [
            String::new(),
            LEAF.into(),
            MAPPER.into(),
            format!("{LEAF}\n{MAPPER}\n{MAPPER}"),
            format!("{MAPPER}\n{LEAF}\n{OTHER}\n{OTHER}"),
            format!("{MAPPER}\n{LEAF}\n{}", OTHER.replace("wbps=max", "wbps=1")),
            format!(
                "{MAPPER}\n{LEAF}\n{}",
                OTHER.replace("riops=max", "riops=1")
            ),
            format!("{MAPPER}\n{LEAF}\n8:0 rbps=max wbps=max"),
        ] {
            assert!(p.check_io(&bad).is_err(), "{bad:?}");
        }
        for (from, to) in [
            ("253:0", "253:1"),
            ("253:0", "253::0"),
            ("253:0", "0253:0"),
            ("rbps=10000", "rbps=max"),
            ("rbps=10000", "rbps=10001"),
            ("wbps=7000", "wbps=6999"),
            ("wbps=7000", "wbps=+7000"),
            ("riops=max", "riops=42"),
            ("wiops=max", "wiops=0"),
            ("wiops=max", "unknown=max"),
            ("wiops=max", "wiops=max rbps=10000"),
            ("wiops=max", ""),
            ("wbps=7000", "rbps=10000"),
        ] {
            let bad = format!("{}\n{LEAF}\n", MAPPER.replace(from, to));
            assert!(p.check_io(&bad).is_err(), "{bad:?}");
        }
        Ok(())
    }

    fn block(sys: &Path, rel: &str, id: &str) -> Result<PathBuf> {
        let node = sys.join("devices").join(rel);
        fs::create_dir_all(node.join("slaves"))?;
        fs::write(node.join("dev"), format!("{id}\n"))?;
        fs::create_dir_all(sys.join("dev/block"))?;
        symlink(&node, sys.join("dev/block").join(id))?;
        Ok(node)
    }

    fn slave(parent: &Path, child: &Path) -> Result<()> {
        symlink(
            child,
            parent.join("slaves").join(child.file_name().unwrap()),
        )?;
        Ok(())
    }

    fn partition(sys: &Path, rel: &str, id: &str) -> Result<PathBuf> {
        let node = block(sys, rel, id)?;
        fs::remove_dir(node.join("slaves"))?;
        fs::write(node.join("partition"), "1\n")?;
        Ok(node)
    }

    #[test]
    fn covers_mapper_partition_and_parent_and_rechecks_leaf_changes() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let sys = tmp.path();
        let dm = block(sys, "virtual/block/dm-0", "253:0")?;
        block(sys, "pci/nvme0n1", "259:3")?;
        let part = partition(sys, "pci/nvme0n1/nvme0n1p1", "259:4")?;
        slave(&dm, &part)?;
        let p = profile();
        p.coverage(sys, None)?;
        p.coverage(sys, Some((253, 0)))?;
        p.coverage(sys, Some((259, 4)))?;

        let mut incomplete = p.clone();
        incomplete.devices.pop();
        assert!(incomplete.coverage(sys, None).is_err());
        assert!(incomplete.coverage(sys, Some((253, 0))).is_err());
        let mut leaf = p.clone();
        leaf.devices.remove(0);
        leaf.coverage(sys, Some((259, 4)))?;
        assert!(leaf.coverage(sys, Some((253, 0))).is_err());
        let mut wrong = p.clone();
        wrong.devices[1].minor = 4;
        assert!(wrong.coverage(sys, None).is_err());

        let foreign = block(sys, "pci/nvme1n1", "259:7")?;
        assert!(p.coverage(sys, Some((259, 7))).is_err());
        slave(&dm, &foreign)?;
        assert!(p.coverage(sys, None).is_err());
        assert!(p.coverage(sys, Some((253, 0))).is_err());
        Ok(())
    }

    #[test]
    fn all_intermediate_queues_and_shared_leaves_are_checked() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let sys = tmp.path();
        let dm = block(sys, "virtual/block/dm-0", "253:0")?;
        let md = block(sys, "virtual/block/md1", "9:1")?;
        let disk = block(sys, "pci/nvme0n1", "259:3")?;
        slave(&dm, &md)?;
        slave(&md, &disk)?;
        slave(&dm, &disk)?;
        let mut p = profile();
        assert!(p.coverage(sys, None).is_err());
        p.devices.push(DeviceLimit {
            path: "/dev/md1".into(),
            major: 9,
            minor: 1,
            read_bps: 5000,
            write_bps: 4000,
        });
        p.coverage(sys, None)?;
        p.coverage(sys, Some((253, 0)))?;
        slave(&md, &dm)?;
        assert!(p.coverage(sys, None).is_err());
        Ok(())
    }

    #[test]
    fn fails_closed_on_incomplete_or_substituted_sysfs_evidence() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let sys = tmp.path();
        let p = profile();
        let dm = block(sys, "virtual/block/dm-0", "253:0")?;
        let disk = block(sys, "pci/nvme0n1", "259:3")?;
        assert!(p.coverage(sys, None).is_err());
        assert!(p.coverage(sys, Some((0, 1))).is_err());
        slave(&dm, &disk)?;
        p.coverage(sys, None)?;
        for bad in ["259:4\n", "259:3:1", "259:3\n259:3", "0:0", ""] {
            fs::write(disk.join("dev"), bad)?;
            assert!(p.coverage(sys, None).is_err());
        }
        fs::write(disk.join("dev"), "259:3\n")?;
        fs::remove_dir(disk.join("slaves"))?;
        assert!(p.coverage(sys, None).is_err());
        fs::create_dir(disk.join("slaves"))?;
        let entry = sys.join("dev/block/259:3");
        fs::remove_file(&entry)?;
        assert!(p.coverage(sys, None).is_err());
        let imposter = sys.join("devices/other/nvme0n1");
        fs::create_dir_all(imposter.join("slaves"))?;
        fs::write(imposter.join("dev"), "259:3\n")?;
        symlink(imposter, &entry)?;
        assert!(p.coverage(sys, None).is_err());
        Ok(())
    }

    #[test]
    fn kernel_readback_rejects_missing_symlinked_or_changed_controls() -> Result<()> {
        let p = profile();
        let tmp = tempfile::tempdir()?;
        let group = tmp.path();
        let io = format!("{MAPPER}\n{LEAF}\n");
        for (key, content) in [
            ("cpuset.cpus.effective", "2-3,8\n"),
            ("cpu.max", "150000 100000\n"),
            ("io.max", io.as_str()),
        ] {
            assert!(p.check_controls(group, CPUS).is_err());
            fs::write(group.join(key), content)?;
        }
        p.check_controls(group, CPUS)?;
        fs::write(group.join("io.max"), MAPPER)?;
        assert!(p.check_controls(group, CPUS).is_err());
        fs::rename(group.join("io.max"), group.join("other"))?;
        fs::write(group.join("other"), io)?;
        symlink("other", group.join("io.max"))?;
        assert!(p.check_controls(group, CPUS).is_err());
        Ok(())
    }
}
