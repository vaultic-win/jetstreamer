//! Local, display-only signals while the guardian has no replay slot yet.
//! Use only the matched operation and its assigned cache. Never enumerate
//! workers, open an archive, or count kernel I/O as replay or transfer credit.
use super::{Epoch, Phase, View, checking_local, diagnostic_replay, size, state};
use std::{collections::BTreeMap, fs, os::unix::fs::MetadataExt, path::Path, time::Instant};
use uuid::Uuid;

fn single<T>(mut values: impl Iterator<Item = T>) -> Option<T> {
    let value = values.next()?;
    values.next().is_none().then_some(value)
}

fn field<'a>(line: &'a str, prefix: &str) -> Option<&'a str> {
    single(
        line.split_ascii_whitespace()
            .filter_map(|s| s.strip_prefix(prefix)),
    )
}

pub(super) fn pressure(text: &str) -> Option<f64> {
    let line = single(text.lines().filter_map(|l| l.strip_prefix("some ")))?;
    let pct = field(line, "avg60=")?.parse().ok()?;
    (0.0..=100.0).contains(&pct).then_some(pct)
}

fn counters(text: &str, device: &str) -> Option<[u64; 2]> {
    // A mapper and its backing disks can report the same I/O. Select just
    // the campaign filesystem device (whole-disk queue for a partition).
    let line = single(
        text.lines()
            .filter(|l| l.split_ascii_whitespace().next() == Some(device)),
    )?;
    Some([
        field(line, "wbytes=")?.parse().ok()?,
        field(line, "rbytes=")?.parse().ok()?,
    ])
}

fn device(root: &Path) -> Option<String> {
    let dev = fs::metadata(root).ok()?.dev();
    let name = format!("{}:{}", libc::major(dev), libc::minor(dev));
    let sys = Path::new("/sys/dev/block").join(&name);
    if sys.join("partition").is_file() {
        return Some(
            fs::read_to_string(sys.join("../dev"))
                .ok()?
                .trim()
                .to_owned(),
        );
    }
    Some(name)
}

fn restoring(root: &Path, state_dir: &Path, e: &Epoch) -> bool {
    // Agave's archive loader creates accounts-run in the new attempt's
    // private scratch before extracting the snapshot. A cache byte count
    // alone could just be the hashes manifest or other setup work.
    if !crate::replay::modern_epoch(e.epoch) {
        return false;
    }
    let epoch = format!("epoch-{}", e.epoch);
    let cache = if let Some(op) = e.operation.filter(|_| diagnostic_replay(e)) {
        // The retained attempt can already have a populated accounts-run.
        // A diagnostic always owns a separate operation-specific workspace.
        state_dir
            .join("diagnostics")
            .join(epoch)
            .join(op.to_string())
            .join("state")
    } else if let Some(id) = e.artifacts.get(1) {
        root.join(epoch).join(id.to_string())
    } else {
        return false;
    };
    let path = cache.join("scratch/accounts-run");
    path.is_dir() && path.canonicalize().is_ok_and(|p| p == path)
}

#[derive(PartialEq, Eq)]
struct Scope {
    generation: i64,
    pid: u32,
    ticks: u64,
    iid: String,
    inode: u64,
    device: String,
}

struct Point {
    scope: Scope,
    time: Instant,
    bytes: [u64; 2],
}

impl Point {
    fn rates(&self, prior: &Self) -> Option<[u64; 2]> {
        let secs = self.time.checked_duration_since(prior.time)?.as_secs_f64();
        if self.scope != prior.scope || !(0.5..=5.).contains(&secs) {
            return None;
        }
        let rate = |i: usize| {
            Some((self.bytes[i].checked_sub(prior.bytes[i])? as f64 / secs).round() as u64)
        };
        Some([rate(0)?, rate(1)?])
    }
}

#[derive(Default)]
pub(super) struct Activity {
    pub restoring: bool,
    pub rates: Option<[u64; 2]>,
    pub psi: Option<f64>,
}

impl Activity {
    pub fn progress(&self) -> String {
        match self.rates {
            Some([write, read]) => format!("W {}/s R {}/s", size(write), size(read)),
            None if self.restoring => "I/O pending".into(),
            None => "Awaiting first slot".into(),
        }
    }
}

#[derive(Default)]
pub(super) struct Tracker(BTreeMap<Uuid, Point>);

impl Tracker {
    pub fn sample(&mut self, view: &mut View, db: &state::State) {
        let mut next = BTreeMap::new();
        view.activity.clear();
        for e in &view.epochs {
            if !view.pre_slot(e) {
                continue;
            }
            let Some((op, activity, point)) = Self::read(view, e, db) else {
                continue;
            };
            if let Some(point) = point {
                let rates = self.0.get(&op).and_then(|p| point.rates(p));
                next.insert(op, point);
                view.activity.insert(op, Activity { rates, ..activity });
            } else {
                view.activity.insert(op, activity);
            }
        }
        self.0 = next;
    }

    fn read(view: &View, e: &Epoch, db: &state::State) -> Option<(Uuid, Activity, Option<Point>)> {
        let op = e.operation?;
        let o = e.owner.as_ref()?;
        let group = crate::executor::groupdir(&o.cgroup).ok()?;
        let inode = group.metadata().ok()?.ino();
        let live = || {
            state::ticks(o.pid).ok() == Some(o.ticks)
                && fs::read_to_string(format!("/proc/{}/cgroup", o.pid))
                    .is_ok_and(|text| text.trim() == format!("0::{}", o.cgroup))
        };
        if o.unit != format!("generation-supervisor-{}-{}.scope", e.epoch, op.simple())
            || !group.ends_with(&o.unit)
            || o.boot != state::boot().ok()?
            || !live()
        {
            return None;
        }
        let psi = fs::read_to_string(group.join("io.pressure"))
            .ok()
            .and_then(|s| pressure(&s));
        let activity = Activity {
            restoring: restoring(&db.config.root, &db.dir, e),
            psi,
            rates: None,
        };
        let point = device(&db.config.root).and_then(|device| {
            let bytes = counters(&fs::read_to_string(group.join("io.stat")).ok()?, &device)?;
            let scope = Scope {
                generation: view.controller?,
                pid: o.pid,
                ticks: o.ticks,
                iid: o.iid.clone(),
                inode,
                device,
            };
            Some(Point {
                scope,
                time: Instant::now(),
                bytes,
            })
        });
        (live() && inode == group.metadata().ok()?.ino()).then_some((op, activity, point))
    }
}

impl View {
    pub(super) fn pre_slot(&self, e: &Epoch) -> bool {
        // A private snapshot copy and its integrity scan have their own
        // counters. Start sampling replay I/O only after both have ended.
        let diagnostic = diagnostic_replay(e)
            && crate::replay::modern_epoch(e.epoch)
            && e.sample
                .diagnostic_progress_at
                .is_some_and(|at| (e.since..=e.sample.at).contains(&at))
            && e.sample.bytes.is_none()
            && e.sample.total.is_none()
            && e.sample.verifying_since.is_none()
            && e.sample.local_scan.is_none()
            && e.sample.tx.is_none();
        (e.phase == Phase::Warmup || diagnostic)
            && e.sample.slot.is_none()
            && !checking_local(e)
            && self.fresh_replay_sample(e)
            && e.sample.fresh_through(self.at).is_some()
            && e.sample
                .execution
                .is_none_or(|s| s.current.is_none() && s.applied.is_none())
    }

    pub(super) fn startup(&self, e: &Epoch) -> Option<&Activity> {
        let a = self.activity.get(&e.operation?)?;
        self.pre_slot(e).then_some(a)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn some_pressure_and_mapper_bytes_only() {
        let psi = "some avg10=11.00 avg60=90.48 avg300=88.00 total=99\nfull avg60=35.9";
        assert_eq!(pressure(psi), Some(90.48));
        assert_eq!(pressure("some avg60=0.00"), Some(0.));
        for s in [
            "full avg60=2",
            "some avg60=NaN",
            "some avg60=101",
            "some avg60=0 avg60=0",
            "some avg60=1\nsome avg60=2",
            "",
        ] {
            assert_eq!(pressure(s), None);
        }
        let io =
            "259:4 rbytes=12 wbytes=70\n252:0 rbytes=0 wbytes=169000000\n259:5 wbytes=9 rbytes=12";
        assert_eq!(counters(io, "252:0"), Some([169000000, 0]));
        for s in [
            "252:01 wbytes=0 rbytes=1",
            "252:0 rbytes=2",
            "252:0 rbytes=1 wbytes=0\n252:0",
            "252:0 wbytes=0 rbytes=1 rbytes=1",
        ] {
            assert_eq!(counters(s, "252:0"), None);
        }
    }
    #[test]
    fn require_comparable_scope_samples() {
        let point = || Point {
            scope: Scope {
                generation: 3,
                pid: 42,
                ticks: 444,
                iid: "iid".into(),
                inode: 123,
                device: "252:0".into(),
            },
            time: Instant::now(),
            bytes: [1, 10],
        };
        let a = point();
        let mut b = point();
        b.time = a.time + std::time::Duration::from_secs(2);
        b.bytes = [338000001, 10];
        assert_eq!(b.rates(&a), Some([169000000, 0]));
        b.bytes[1] = 9;
        assert_eq!(b.rates(&a), None);
        b.bytes[1] = 11;
        b.scope.inode += 1;
        assert_eq!(b.rates(&a), None);
        b.scope.inode -= 1;
        b.scope.generation += 1;
        assert_eq!(b.rates(&a), None);
        b.scope.generation -= 1;
        b.time += std::time::Duration::from_secs(5);
        assert_eq!(b.rates(&a), None);
    }
    #[test]
    fn restore_needs_the_active_cache_and_real_loader_directory() {
        let dir = tempfile::tempdir().unwrap();
        let root = dir.path().canonicalize().unwrap();
        let mut e = Epoch::new(1000, 0);
        e.artifacts = vec![Uuid::new_v4(), Uuid::new_v4(), Uuid::new_v4()];
        let path = root
            .join("epoch-1000")
            .join(e.artifacts[1].to_string())
            .join("scratch/accounts-run");
        let state = root.join("controller");
        assert!(!restoring(&root, &state, &e));
        fs::create_dir_all(&path).unwrap();
        assert!(restoring(&root, &state, &e));
        e.artifacts[1] = Uuid::new_v4();
        assert!(!restoring(&root, &state, &e));
        let alias = root.join("epoch-1000").join(e.artifacts[1].to_string());
        std::os::unix::fs::symlink(path.parent().unwrap().parent().unwrap(), alias).unwrap();
        assert!(!restoring(&root, &state, &e));
    }

    #[test]
    fn private_restore_ignores_the_failed_attempt_and_other_diagnostics() {
        let dir = tempfile::tempdir().unwrap();
        let root = dir.path().canonicalize().unwrap();
        let state = root.join("controller");
        let mut e = Epoch::new(1000, 0);
        e.artifacts = vec![Uuid::new_v4(), Uuid::new_v4(), Uuid::new_v4()];
        fs::create_dir_all(
            root.join("epoch-1000")
                .join(e.artifacts[1].to_string())
                .join("scratch/accounts-run"),
        )
        .unwrap();
        e.phase = Phase::Repair;
        let id = Uuid::new_v4();
        e.operation = Some(id);
        assert!(!restoring(&root, &state, &e));
        fs::create_dir_all(
            state
                .join("diagnostics/epoch-1000")
                .join(id.to_string())
                .join("state/scratch/accounts-run"),
        )
        .unwrap();
        assert!(restoring(&root, &state, &e));
        e.operation = Some(Uuid::new_v4());
        assert!(!restoring(&root, &state, &e));
    }
}
