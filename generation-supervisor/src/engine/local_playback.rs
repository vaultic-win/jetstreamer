//! Read-only estimates for the local plugin within supervised delivery.
//! A reader can prefetch buckets. These cursors are never replay positions,
//! transfer counters, stall evidence, or proof that any checks have passed.
use super::public_playback::{ReaderSample, recorded_transactions};
use crate::{
    executor::{self, Action, Order, Progress},
    r2, replay,
    state::{Epoch, Owner, Phase, State, get, now},
};
use serde::{Deserialize, Serialize};
use std::{
    fs::{self, File},
    io::Read,
    ops::Range,
    os::unix::fs::OpenOptionsExt,
    path::{Path, PathBuf},
    sync::Mutex,
};

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
struct Partition {
    read: u64,
    total: u64,
    advanced: Option<i64>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub enum LocalPlayback {
    Reading(Reading),
    /// Don't fall back to a previous estimate if the reader disappears.
    Unavailable,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Reading {
    pid: u32,
    ticks: u64,
    at: i64,
    age: u64,
    parts: Vec<Partition>,
}

const FRESH: i64 = 45;
const MOVING: i64 = 180;

impl Epoch {
    pub(crate) fn local_playback(&self, at: i64) -> Option<&Reading> {
        let LocalPlayback::Reading(p) = self.sample.local_playback.as_ref()? else {
            return None;
        };
        (self.phase == Phase::LocalChecks
            && self.operation.is_some()
            && !self.imported
            && self.owner.as_ref().is_some_and(|o| o.matched && !o.remote)
            && self.sample.at >= self.since
            && (0..=FRESH).contains(&at.checked_sub(self.sample.at)?)
            && (0..=FRESH).contains(&at.checked_sub(p.at)?))
        .then_some(p)
    }
}

impl LocalPlayback {
    /// Remove the projection immediately on a missing owner or progress file.
    /// Leave the operation, reservation and authoritative counters alone.
    pub(super) fn invalidate(sample: &mut crate::state::Sample) -> bool {
        if matches!(sample.local_playback, Some(Self::Reading(_))) {
            sample.local_playback = Some(Self::Unavailable);
            return true;
        }
        false
    }

    pub(super) fn update(
        phase: Phase,
        observed: Option<Reading>,
        prior: Option<&Self>,
    ) -> Option<Self> {
        if phase != Phase::LocalChecks {
            return None;
        }
        let Some(mut p) = observed else {
            return prior.map(|_| Self::Unavailable);
        };
        if let Some(Self::Reading(old)) = prior {
            p.advance(old);
        }
        Some(Self::Reading(p))
    }
}

impl Reading {
    pub(super) fn read_rate(&self, at: i64) -> Option<f64> {
        self.remaining(at)?;
        Some(self.percent() / 100. / self.age as f64)
    }

    pub(crate) fn percent(&self) -> f64 {
        let read: f64 = self.parts.iter().map(|p| p.read as f64).sum();
        let total: f64 = self.parts.iter().map(|p| p.total as f64).sum();
        (100. * read / total.max(1.)).min(99.9)
    }

    // The previous hash and PoH checks belong to the same stage. Time just
    // this child, including its setup, and wait for each open range to move.
    pub(crate) fn remaining(&self, at: i64) -> Option<i64> {
        if self.age < 60 {
            return None;
        }
        let mut slowest = 0;
        for p in self.parts.iter().filter(|p| p.read != p.total) {
            if p.read == 0 || !(0..=MOVING).contains(&at.checked_sub(p.advanced?)?) {
                return None;
            }
            let left = u128::from(p.total.checked_sub(p.read)?);
            let secs = (left * u128::from(self.age)).div_ceil(u128::from(p.read));
            slowest = slowest.max(i64::try_from(secs).ok()?);
        }
        // Once the fetchers finish, only the real acceptance can finish the stage.
        let seconds = self.at.checked_add(slowest)?.checked_sub(at)?;
        (seconds > 0 && seconds <= 86400).then_some(seconds)
    }

    fn advance(&mut self, previous: &Self) {
        if (self.pid, self.ticks) != (previous.pid, previous.ticks)
            || self.parts.len() != previous.parts.len()
            || !(1..=FRESH).contains(&self.at.saturating_sub(previous.at))
            || self.age < previous.age
            || self
                .parts
                .iter()
                .zip(&previous.parts)
                .any(|(a, b)| a.total != b.total || a.read < b.read)
        {
            return;
        }
        for (p, old) in self.parts.iter_mut().zip(&previous.parts) {
            p.advanced = if p.read > old.read {
                Some(self.at)
            } else {
                old.advanced
            };
        }
    }
}

#[derive(Deserialize)]
struct Reader {
    schema: String,
    pipeline: r2::Bound,
    scratch_directory: PathBuf,
    threads: usize,
}

fn command(
    raw: &[u8],
    reader: &Reader,
    d: &r2::Delivery,
    parent: u32,
    phase: Phase,
) -> Option<(PathBuf, u64)> {
    let args = std::str::from_utf8(raw)
        .ok()?
        .strip_suffix('\0')?
        .split('\0')
        .collect::<Vec<_>>();
    let prefix = format!("epoch-{}-{parent}-", d.epoch);
    let nonce = Path::new(args.get(7)?)
        .parent()?
        .file_name()?
        .to_str()?
        .strip_prefix(&prefix)?
        .parse::<std::num::NonZeroU64>()
        .ok()?;
    let dir = reader.scratch_directory.join(format!("{prefix}{nonce}"));
    let (source, report) = match phase {
        Phase::LocalChecks => (d.directory.to_str()?, "local-plugin.json"),
        Phase::Playback => (r2::PUBLIC_ORIGIN, "remote-plugin.json"),
        _ => return None,
    };
    let report = dir.join(report);
    let inventory = dir.join("public-archive-inventory.json");
    let epoch = d.epoch.to_string();
    let threads = reader.threads.to_string();
    let mut expected = vec![
        reader.pipeline.path.to_str()?,
        &epoch,
        source,
        "--verify-only",
        "--threads",
        &threads,
        "--verification-report",
        report.to_str()?,
    ];
    if phase == Phase::Playback {
        expected.extend(["--archive-inventory", inventory.to_str()?]);
    }
    (args == expected).then_some((dir, nonce.get()))
}

fn child_pid(rows: &str, guardian: u32, uploader: u32) -> Option<u32> {
    let ids = rows
        .lines()
        .map(str::parse::<u32>)
        .collect::<Result<Vec<_>, _>>()
        .ok()?;
    (ids.len() == 3 && guardian != uploader && ids.contains(&guardian) && ids.contains(&uploader))
        .then_some(())?;
    ids.into_iter()
        .find(|p| *p > 1 && *p != guardian && *p != uploader)
}

fn start(stat: &str, parent: &Progress) -> Option<u64> {
    let mut fields = stat.rsplit_once(')')?.1.split_ascii_whitespace();
    if !matches!(fields.next()?, "R" | "S" | "D")
        || fields.next()?.parse::<u32>().ok()? != parent.child
    {
        return None;
    }
    fields
        .nth(17)?
        .parse()
        .ok()
        .filter(|t| *t >= parent.child_ticks)
}

fn identify(
    owner: &Owner,
    parent: &Progress,
    reader: &Reader,
    d: &r2::Delivery,
) -> Option<(u32, u64, replay::Identity, PathBuf, u64)> {
    let members = executor::groupdir(&owner.cgroup).ok()?.join("cgroup.procs");
    let pid = child_pid(&fs::read_to_string(members).ok()?, owner.pid, parent.child)?;
    let root = Path::new("/proc").join(pid.to_string());
    let ticks = start(&fs::read_to_string(root.join("stat")).ok()?, parent)?;
    let exe = root.join("exe");
    let image = replay::Identity::from(&fs::symlink_metadata(&reader.pipeline.path).ok()?);
    if !parent.live_child(owner).ok()?
        || fs::read_to_string(root.join("cgroup")).ok()?.trim() != format!("0::{}", owner.cgroup)
        || fs::read_link(&exe).ok()? != reader.pipeline.path
        || image != replay::Identity::from(&fs::metadata(exe).ok()?)
        || image.uid != 0
        || image.mode & 0o7222 != 0
        || image.mode & 0o111 == 0
        || image.link_count != 1
    {
        return None;
    }
    let mut raw = Vec::new();
    File::open(root.join("cmdline"))
        .ok()?
        .take(8193)
        .read_to_end(&mut raw)
        .ok()?;
    (raw.len() <= 8192).then_some(())?;
    let (dir, nonce) = command(&raw, reader, d, parent.child, parent.phase)?;
    Some((pid, ticks, image, dir, nonce))
}

// Each descriptor reads one contiguous partition. The kernel reports the
// next byte, so a cursor exactly on a boundary belongs to the preceding span.
fn partitions(spans: &[Range<u64>], positions: &[u64], io: u64) -> Option<Vec<Partition>> {
    if positions.is_empty() || positions.len() > spans.len() {
        return None;
    }
    let mut read = vec![None; spans.len()];
    for pos in positions {
        let i = spans.iter().position(|s| s.start < *pos && *pos <= s.end)?;
        if read[i].replace(*pos - spans[i].start).is_some() {
            return None;
        }
    }
    let parts: Vec<_> = spans
        .iter()
        .zip(read)
        .map(|(s, offset)| {
            let total = s.end - s.start;
            Partition {
                read: offset.unwrap_or(total),
                total,
                advanced: None,
            }
        })
        .collect();
    // A finished fetcher closes its FD before the slowest sibling. Require
    // independent agreement with process reads before including such spans.
    // rchar counts other reads too (header, index and loader), never use it
    // as a progress counter or infer anything from a remote reader's I/O.
    if positions.len() < spans.len() {
        let total = parts.iter().try_fold(0u64, |n, p| n.checked_add(p.read))?;
        if io.checked_sub(total)? > 32 << 20 {
            return None;
        }
    }
    Some(parts)
}

fn cursors(pid: u32, archive: &replay::Archive, spans: &[Range<u64>]) -> Option<Vec<Partition>> {
    let root = Path::new("/proc").join(pid.to_string());
    let mut positions = Vec::new();
    for fd in fs::read_dir(root.join("fd")).ok()? {
        let fd = fd.ok()?;
        if fs::read_link(fd.path()).ok()? != archive.path {
            continue;
        }
        if replay::Identity::from(&fs::metadata(fd.path()).ok()?) != archive.identity {
            return None;
        }
        let info = fs::read_to_string(root.join("fdinfo").join(fd.file_name())).ok()?;
        positions.push(
            info.strip_prefix("pos:")?
                .split_whitespace()
                .next()?
                .parse()
                .ok()?,
        );
    }
    let io = fs::read_to_string(root.join("io")).ok()?;
    let reads = io
        .strip_prefix("rchar:")?
        .split_whitespace()
        .next()?
        .parse()
        .ok()?;
    partitions(spans, &positions, reads)
}

pub(super) fn sample(
    db: &State,
    order: &Order,
    owner: &Owner,
    p: &Progress,
) -> Option<(Option<Reading>, ReaderSample)> {
    let Action::Deliver { plan, verify, .. } = &order.action else {
        return None;
    };
    if !matches!(p.phase, Phase::LocalChecks | Phase::Playback)
        || !owner.matched
        || owner.remote
        || plan.operation_id != order.id.to_string()
        || plan.epoch != order.plan.epoch
        || plan.delivery.epoch != plan.epoch
        || !p.live_child(owner).ok()?
    {
        return None;
    }
    let archive = get::<replay::Archive>(&db.conn, &format!("archive:{}", plan.epoch)).ok()??;
    if archive.epoch != plan.epoch
        || archive.bytes != plan.archive_length
        || archive.identity.length != plan.archive_length
        || archive.sha256 != plan.archive_sha256
        || archive.path != order.plan.archive_path()
        || archive.path.parent()? != plan.delivery.directory
    {
        return None;
    }
    let reader: Reader = serde_json::from_slice(&plan.delivery.reader_plan.read().ok()?).ok()?;
    if reader.schema != "horizon-current-reader-plan-v1" || !(1..=32).contains(&reader.threads) {
        return None;
    }
    let (pid, ticks, stamp, scratch, nonce) = identify(owner, p, &reader, &plan.delivery)?;
    // Rehash only on a new image, including any ctime or binding change.
    static PINS: Mutex<Vec<(r2::Bound, replay::Identity)>> = Mutex::new(Vec::new());
    let key = (reader.pipeline.clone(), stamp.clone());
    if !PINS.lock().ok()?.contains(&key) {
        reader.pipeline.verify().ok()?;
        let mut pins = PINS.lock().ok()?;
        if pins.len() >= 32 {
            pins.remove(0);
        }
        pins.push(key);
    }
    let file = File::options()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(&archive.path)
        .ok()?;
    if replay::Identity::from(&file.metadata().ok()?) != archive.identity {
        return None;
    }
    let (parts, transactions) = if p.phase == Phase::Playback {
        let tx = r2::public_playback_inputs(
            plan,
            *verify,
            p.child,
            &order.dir.join("delivery"),
            &scratch,
        )
        .ok()?;
        (None, Some(tx))
    } else {
        let spans =
            crate::recovery::local_playback_extents(&file, plan.epoch, reader.threads).ok()?;
        (
            Some(cursors(pid, &archive, &spans)?),
            recorded_transactions(db, &archive),
        )
    };
    let uptime = fs::read_to_string("/proc/uptime").ok()?;
    let seconds = uptime.split_once('.')?.0.parse::<u64>().ok()?;
    let hz = u64::try_from(unsafe { libc::sysconf(libc::_SC_CLK_TCK) }).ok()?;
    let age = seconds.checked_sub(ticks.checked_div(hz)?)?;
    if replay::Identity::from(&file.metadata().ok()?) != archive.identity
        || replay::Identity::from(&fs::symlink_metadata(&archive.path).ok()?) != archive.identity
        || identify(owner, p, &reader, &plan.delivery)? != (pid, ticks, stamp, scratch, nonce)
        || !executor::is_live(owner)
    {
        return None;
    }
    Some((
        parts.map(|parts| Reading {
            pid,
            ticks,
            at: now(),
            age,
            parts,
        }),
        ReaderSample {
            pid,
            ticks,
            nonce,
            age,
            transactions,
        },
    ))
}

#[cfg(test)]
pub(crate) fn example(at: i64) -> LocalPlayback {
    LocalPlayback::Reading(Reading {
        pid: 47,
        ticks: 800,
        at,
        age: 900,
        parts: vec![
            Partition {
                read: 900,
                total: 1000,
                advanced: Some(at),
            },
            Partition {
                read: 150,
                total: 300,
                advanced: Some(at),
            },
        ],
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::state::Sample;

    fn fresh(at: i64, positions: &[u64]) -> Reading {
        Reading {
            pid: 13,
            ticks: 40,
            at,
            age: (at - 1000) as u64,
            parts: partitions(&[100..1100, 1100..1400], positions, 1300).unwrap(),
        }
    }

    #[test]
    fn slowest_reader_sets_eta_only_after_each_remaining_partition_moves() {
        let a = fresh(1890, &[1240, 990]);
        let mut b = fresh(1900, &[990, 1250]);
        b.advance(&a);
        assert_eq!(b.remaining(1900), None);
        let mut c = fresh(1910, &[1000, 1250]);
        c.advance(&b);
        assert_eq!(c.remaining(1910), Some(910));
        assert_eq!(c.remaining(1919), Some(901));
        assert!((c.percent() - 80.7692).abs() < 0.001);
        let mut one = fresh(1920, &[1250]);
        one.advance(&c);
        assert_eq!(one.remaining(1920), Some(920));
        assert_eq!(one.remaining(2081), None);
        let mut last = fresh(1930, &[1400]);
        last.advance(&one);
        assert_eq!(last.percent(), 99.9);
        assert_eq!(last.remaining(1930), None);
    }

    #[test]
    fn old_samples_load_and_only_the_same_reader_can_continue_after_restart() {
        let old = fresh(1890, &[990, 1240]);
        let a = LocalPlayback::Reading(old.clone());
        let mut s = serde_json::to_value(Sample::default()).unwrap();
        assert!(s.get("local_playback").is_none());
        let old_sample: Sample = serde_json::from_value(s.clone()).unwrap();
        assert!(old_sample.local_playback.is_none());
        s["local_playback"] = serde_json::to_value(&a).unwrap();
        let resumed: Sample = serde_json::from_value(s).unwrap();
        let mut lost = resumed.clone();
        assert!(LocalPlayback::invalidate(&mut lost));
        assert_eq!(lost.local_playback, Some(LocalPlayback::Unavailable));
        assert!(!LocalPlayback::invalidate(&mut lost));
        let prev = resumed.local_playback.as_ref();
        let new = fresh(1900, &[1000, 1250]);
        assert_eq!(
            LocalPlayback::update(Phase::LocalChecks, None, prev),
            Some(LocalPlayback::Unavailable)
        );
        assert_eq!(
            LocalPlayback::update(Phase::Playback, Some(new.clone()), prev),
            None
        );
        let Some(LocalPlayback::Reading(p)) =
            LocalPlayback::update(Phase::LocalChecks, Some(new.clone()), prev)
        else {
            panic!()
        };
        assert_eq!(p.remaining(1900), Some(900));
        for mut other in [
            Reading {
                pid: 14,
                ..new.clone()
            },
            Reading {
                ticks: 41,
                ..new.clone()
            },
            Reading {
                at: 2000,
                ..new.clone()
            },
            Reading {
                age: 59,
                ..new.clone()
            },
            fresh(1900, &[980, 1250]),
            fresh(1900, &[1000, 1240]),
        ] {
            other.advance(&old);
            assert_eq!(other.remaining(other.at), None);
        }
    }

    #[test]
    fn ambiguous_cursors_or_unsupported_closed_ranges_do_not_count() {
        let spans = [100..1100, 1100..1400];
        for positions in [
            &[][..],
            &[90, 1200],
            &[100, 1101],
            &[101, 102],
            &[1101, 1400],
            &[1001, 1401],
            &[101, 102, 103],
        ] {
            assert!(partitions(&spans, positions, 1300).is_none());
        }
        assert!(partitions(&spans, &[1250], 1149).is_none());
        assert!(partitions(&spans, &[1250], 1 << 30).is_none());
        assert!(partitions(&spans, &[1250], 1150).is_some());
        assert_eq!(partitions(&spans, &[1100, 1101], 1001).unwrap()[1].read, 1);
    }

    #[test]
    fn reader_requires_a_single_child_of_the_current_uploader() {
        assert_eq!(child_pid("15\n40\n19\n", 19, 15), Some(40));
        for rows in [
            "15\n40\n40",
            "15\n40\n19\n51",
            "15\n17\n13",
            "15\n19",
            "19\n15\n0",
        ] {
            assert_eq!(child_pid(rows, 19, 15), None);
        }
        let p = Progress {
            phase: Phase::LocalChecks,
            child: 15,
            child_ticks: 129,
            exe: "/uploader".into(),
            sample: Sample::default(),
        };
        let stat = format!("40 (a name)) S 15 {}140 800", "0 ".repeat(17));
        assert_eq!(start(&stat, &p), Some(140));
        for bad in [
            stat.replace("S 15", "S 14"),
            stat.replace("140", "128"),
            stat.replace("S 15", "Z 15"),
        ] {
            assert!(start(&bad, &p).is_none());
        }
    }

    #[test]
    fn invocation_binds_epoch_parent_scratch_source_threads_and_local_mode() {
        let pipeline = r2::Bound {
            path: "/x/pipeline".into(),
            sha256: "b".repeat(64),
        };
        let d = r2::Delivery {
            epoch: 289,
            directory: "/data".into(),
            receipt_directory: "/r".into(),
            reader_plan: pipeline.clone(),
            part_size_mib: 64,
            concurrency: 4,
        };
        let r = Reader {
            schema: String::new(),
            pipeline,
            scratch_directory: "/work".into(),
            threads: 4,
        };
        let cmd="/x/pipeline 289 /data --verify-only --threads 4 --verification-report /work/epoch-289-81-4321/local-plugin.json ".replace(' ',"\0");
        assert!(command(cmd.as_bytes(), &r, &d, 81, Phase::LocalChecks).is_some());
        let public = cmd
            .replace("/data", r2::PUBLIC_ORIGIN)
            .replace("local-", "remote-")
            + "--archive-inventory\0/work/epoch-289-81-4321/public-archive-inventory.json\0";
        assert!(command(public.as_bytes(), &r, &d, 81, Phase::Playback).is_some());
        for bad in [
            cmd.clone(),
            public.replace("4321/public", "4322/public"),
            public.replace(r2::PUBLIC_ORIGIN, "https://other/"),
            public.replace("remote-plugin", "local-plugin"),
            public.replace("threads\x004", "threads\x005"),
            format!("{public}x\0"),
        ] {
            assert!(command(bad.as_bytes(), &r, &d, 81, Phase::Playback).is_none());
        }
        for bad in [
            cmd.replace("289", "290"),
            cmd.replace("/data", "/other"),
            cmd.replace("/work", "/other"),
            cmd.replace("local-", "remote-"),
            cmd.replace("-81-", "-82-"),
            cmd.replace("4321", "bad"),
            cmd.replace("4321", "0"),
            cmd.replace("threads\x004", "threads\x005"),
            format!("{cmd}extra\0"),
        ] {
            assert!(command(bad.as_bytes(), &r, &d, 81, Phase::LocalChecks).is_none());
        }
    }

    #[test]
    #[ignore = "requires a running local playback and a read-only supervisor state"]
    fn observe_live_local_playback() -> anyhow::Result<()> {
        let path =
            std::env::var_os("GS_LOCAL_PLAYBACK_STATE").expect("set GS_LOCAL_PLAYBACK_STATE");
        let db = State::open(Path::new(&path), None, false)?;
        let mut found = 0;
        for e in db
            .epochs()?
            .into_iter()
            .filter(|e| e.phase == Phase::LocalChecks)
        {
            let Some(id) = e.operation else { continue };
            let order = crate::engine::effect(&db, id)?;
            let executor::Check::Running(o, Some(p)) = order.check()? else {
                continue;
            };
            if let Some((Some(reading), metadata)) = sample(&db, &order, &o, &p) {
                println!("generation transactions {:?}", metadata.transactions);
                println!(
                    "epoch {} reader {} age {}s parts {} read {:.1}%",
                    e.epoch,
                    reading.pid,
                    reading.age,
                    reading.parts.len(),
                    reading.percent()
                );
                found += 1;
            }
        }
        anyhow::ensure!(found > 0, "no matching reader");
        Ok(())
    }
}
