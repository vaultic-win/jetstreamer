//! Bounded observations from the production replay stderr pipe. Untrusted
//! diagnostic frames never feed admission, progress, repair or delivery.
use crate::state::{event, now};
use anyhow::Result;
use rusqlite::Connection;
use serde::{Deserialize, Serialize};
use serde_json::json;
use std::{collections::VecDeque, fs, path::Path};

pub(super) const PREFIX: &[u8] = b"ROOTED_MEMORY_V1 ";
const HISTORY: usize = 16;

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Stage {
    Sample,
    BeforeRoot,
    AfterRoot,
    AfterFlush,
    AfterClean,
    AfterShrink,
}

macro_rules! numeric {
    ($name:ident, $($field:ident),+) => {
        #[derive(Debug,Clone,PartialEq,Eq,Serialize,Deserialize)]
        #[serde(deny_unknown_fields)]
        struct $name { $($field:u64,)+ }
    }
}
numeric!(Heap, allocated, active, resident, retained, metadata);
numeric!(Process, rss, anon, file, shmem, peak);
numeric!(Queue, slots, head, highest);
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Observation {
    stage: Stage,
    slot: u64,
    root: u64,
    banks: u64,
    max_flush_root: u64,
    accounts_cache_bytes: u64,
    cache_slots: u64,
    index_entries: Option<u64>,
    index_capacity: Option<u64>,
    tx_count: u64,
    queue: Option<Queue>,
    process: Option<Process>,
    heap: Option<Heap>,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Point {
    seq: u64,
    received: i64,
    sample: Observation,
}

#[derive(Default, Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct History {
    points: VecDeque<Point>,
}
impl History {
    pub(super) fn push(&mut self, line: &[u8]) -> bool {
        let Some(body) = line.strip_prefix(PREFIX) else {
            return false;
        };
        if line.len() >= 1024 {
            return false;
        }
        let Ok(sample) = serde_json::from_slice::<Observation>(body) else {
            return false;
        };
        if sample.root > sample.slot || sample.banks == 0 {
            return false;
        }
        let seq = self.last().saturating_add(1);
        if self.points.len() == HISTORY {
            self.points.pop_front();
        }
        self.points.push_back(Point {
            seq,
            received: now(),
            sample,
        });
        true
    }

    fn last(&self) -> u64 {
        self.points.back().map_or(0, |p| p.seq)
    }
    pub(super) fn snapshot(&self) -> Option<Self> {
        (!self.points.is_empty()).then(|| self.clone())
    }
    fn delta(&self, prior: u64) -> (u64, Vec<&Point>) {
        let points: Vec<_> = self.points.iter().filter(|p| p.seq > prior).collect();
        let missing = points
            .first()
            .map_or(0, |p| p.seq.saturating_sub(prior).saturating_sub(1));
        (missing, points)
    }
}

// Keep these separate from memory::Usage. Some kernel figures are subsets
// of others. No summation, pressure override, or free-memory credit.
#[derive(Debug, Serialize)]
pub(crate) struct Scope {
    current: Option<u64>,
    peak: Option<u64>,
    anon: Option<u64>,
    file: Option<u64>,
    kernel: Option<u64>,
    shmem: Option<u64>,
    file_dirty: Option<u64>,
    file_writeback: Option<u64>,
    inactive_file: Option<u64>,
    slab: Option<u64>,
    pagetables: Option<u64>,
    sock: Option<u64>,
    high: Option<u64>,
    max: Option<u64>,
    oom: Option<u64>,
    oom_kill: Option<u64>,
}

pub(super) fn value(input: &str, name: &str) -> Option<u64> {
    let mut found = input.lines().filter_map(|line| {
        let (field, data) = line.split_once(' ')?;
        (field == name).then_some(data)
    });
    let v = found.next()?.parse().ok()?;
    found.next().is_none().then_some(v)
}
pub(crate) fn scope(group: &Path) -> Scope {
    let read = |name: &str| fs::read_to_string(group.join(name)).ok();
    let stat = read("memory.stat").unwrap_or_default();
    let events = read("memory.events").unwrap_or_default();
    Scope {
        current: read("memory.current").and_then(|s| s.trim().parse().ok()),
        peak: read("memory.peak").and_then(|s| s.trim().parse().ok()),
        anon: value(&stat, "anon"),
        file: value(&stat, "file"),
        kernel: value(&stat, "kernel"),
        shmem: value(&stat, "shmem"),
        file_dirty: value(&stat, "file_dirty"),
        file_writeback: value(&stat, "file_writeback"),
        inactive_file: value(&stat, "inactive_file"),
        slab: value(&stat, "slab"),
        pagetables: value(&stat, "pagetables"),
        sock: value(&stat, "sock"),
        high: value(&events, "high"),
        max: value(&events, "max"),
        oom: value(&events, "oom"),
        oom_kill: value(&events, "oom_kill"),
    }
}
/// Include future qualified Agave backfills. This selects telemetry only
/// and never expands the assignment or the set of supported transactions.
pub(crate) fn selected(order: &super::Order) -> bool {
    matches!(order.action, super::Action::Replay) && crate::replay::modern_epoch(order.plan.epoch)
}

pub(crate) fn persist(
    c: &Connection,
    order: &super::Order,
    owner: &crate::state::Owner,
    p: &mut super::Progress,
    previous: Option<&History>,
    scope: Option<&Scope>,
) -> Result<()> {
    let mut empty = History::default();
    let history = p.sample.rooted_memory.as_mut().unwrap_or(&mut empty);
    let prior = previous.map_or(0, History::last);
    let (missing, points) = history.delta(prior);
    if (scope.is_some() || !points.is_empty())
        && points.len() <= HISTORY
        && selected(order)
        && owner.matched
        && !owner.remote
        && owner.boot == order.boot
        && owner.host == order.node
        && owner.unit == order.unit()
        && p.child > 1
        && p.child != owner.pid
        && p.child_ticks > 0
        && p.sample.local_scan.is_none()
        && matches!(
            p.phase,
            crate::state::Phase::Warmup | crate::state::Phase::Generate
        )
        && p.exe == order.plan.node.path
        && order.matches_group(&owner.cgroup)
    {
        event(
            c,
            Some(order.plan.epoch),
            "replay_memory",
            &json!({
               "operation":order.id,"attempt":order.attempt,"iid":owner.iid,
               "pid":p.child,"ticks":p.child_ticks,"missing":missing,"points":points,
               "guardian_at":p.sample.at,"scope_at":now(),"scope":scope
            }),
        )?;
    }
    // The rolling window is local to progress.json. Keep one watermark for
    // restart deduplication in SQLite. Do not copy it into an R2 status.
    if let Some(last) = history.points.pop_back() {
        history.points.clear();
        history.points.push_back(last);
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::executor::{
        Action, Progress,
        telemetry::{Counters, ReplayHint, stream},
        tests::{diagnostic_order, stopped_fixture},
    };
    use serde_json::Value;
    use std::io::Read;

    fn line(slot: u64) -> Vec<u8> {
        let mut b = PREFIX.to_vec();
        b.extend(
            json!({"slot":slot,"root":1,"stage":"after_flush","banks":2,
            "max_flush_root":1,"cache_slots":1,"accounts_cache_bytes":280,
            "index_entries":47,"index_capacity":112,"tx_count":378,
            "queue":null,"process":{"rss":32,"anon":22,"file":10,"peak":42,"shmem":0},
            "heap":{"allocated":7,"active":9,"resident":12,"retained":42,"metadata":2}})
            .to_string()
            .as_bytes(),
        );
        b
    }
    #[test]
    fn only_numeric_bounded_closed_records() {
        let mut h = History::default();
        let valid = line(12);
        for bad in [line(0), vec![1; 1024], valid[..valid.len() - 1].to_vec()] {
            h.push(&bad);
        }
        let text = String::from_utf8(valid.clone()).unwrap();
        for bad in [
            text.replace("after_flush", "error"),
            text.replace("280", "-1"),
            text.replace("280", "1.5"),
            text.replace("280", "null"),
            text.replace("280", "280,\"private\":12"),
            text.replace("280", "280,\"banks\":2"),
        ] {
            h.push(bad.as_bytes());
        }
        assert!(h.snapshot().is_none());
        h.push(&valid);
        assert_eq!(h.last(), 1);
        let r = &h.points[0].sample;
        assert_eq!(r.heap.as_ref().unwrap().allocated, 7);
        assert_eq!(r.process.as_ref().unwrap().anon, 22);
    }
    #[test]
    fn bounded_history_reports_gaps_without_duplicating_samples() {
        let mut h = History::default();
        for n in 1..=50 {
            h.push(&line(n));
        }
        assert_eq!(h.points.len(), 16);
        assert_eq!(h.delta(1).0, 33);
        assert_eq!(h.delta(47).1.len(), 3);
        assert_eq!(h.delta(47).1[0].sample.slot, 48);
        assert!(h.delta(50).1.is_empty());
    }
    #[test]
    fn optional_scope_counters_are_independent() {
        let dir = tempfile::tempdir().unwrap();
        fs::write(
            dir.path().join("memory.stat"),
            "file 10\nanon 22\nfile_dirty 3\nslab 2\nslab 3\n",
        )
        .unwrap();
        fs::write(
            dir.path().join("memory.events"),
            "max 3\noom 1\noom_kill 0\n",
        )
        .unwrap();
        let s = scope(dir.path());
        assert_eq!(
            (s.file, s.anon, s.slab, s.peak),
            (Some(10), Some(22), None, None)
        );
        assert_eq!((s.max, s.oom, s.oom_kill), (Some(3), Some(1), Some(0)));
    }

    #[test]
    fn replay_pipe_persists_each_observation_once_and_reports_overrun() -> Result<()> {
        let (_tmp, mut order) = diagnostic_order()?;
        order.plan.epoch = 1000;
        order.action = Action::Replay;
        let (result, mut progress) = stopped_fixture(&order)?;
        let mut owner = result.owner;
        owner.cgroup = format!("/user.slice/fixture/{}", order.unit());
        let counters = Counters::for_order(&order);
        let c = Connection::open_in_memory()?;
        c.execute_batch("CREATE TABLE events(at,epoch,kind,data);")?;
        let count = || c.query_row("SELECT count(*) FROM events", [], |r| r.get::<_, u64>(0));
        let read = |row: u64| -> Result<Value> {
            let data: String = c.query_row(
                "SELECT data FROM events WHERE rowid=? AND epoch=1000 AND kind='replay_memory'",
                [row],
                |r| r.get(0),
            )?;
            Ok(serde_json::from_str(&data)?)
        };
        let sample = |start, end| -> Result<History> {
            let mut bytes = Vec::new();
            for slot in start..=end {
                bytes.extend(line(slot));
                bytes.push(b'\n');
            }
            let (a, b) = bytes.split_at(7);
            assert!(stream(a.chain(b), counters.clone(), true, true).is_empty());
            Ok(counters.lock().unwrap().rooted_memory.snapshot().unwrap())
        };
        progress.sample.at = order.issued;
        progress.sample.rooted_memory = Some(sample(431_999_744, 431_999_745)?);
        // Reproduce the guardian's progress file and the controller's watermark.
        let mut current: Progress = serde_json::from_slice(&serde_json::to_vec(&progress)?)?;
        persist(&c, &order, &owner, &mut current, None, None)?;
        let row = read(1)?;
        assert_eq!(row["operation"], json!(order.id));
        assert_eq!(row["iid"], owner.iid);
        assert_eq!(row["pid"], current.child);
        assert_eq!(row["ticks"], current.child_ticks);
        assert_eq!(row["guardian_at"], order.issued);
        assert_eq!(row["missing"], 0);
        assert_eq!(row["points"].as_array().unwrap().len(), 2);
        assert_eq!(row["points"][0]["sample"]["stage"], "after_flush");
        assert_eq!(row["points"][1]["sample"]["slot"], 431_999_745);
        assert_eq!(row["points"][1]["sample"]["heap"]["allocated"], 7);
        assert!(row["scope"].is_null());
        assert!(current.sample.slot.is_none() && current.sample.tx.is_none());
        let previous: History = serde_json::from_slice(&serde_json::to_vec(
            current.sample.rooted_memory.as_ref().unwrap(),
        )?)?;
        assert_eq!((previous.points.len(), previous.last()), (1, 2));
        persist(&c, &order, &owner, &mut progress, Some(&previous), None)?;
        assert_eq!(count()?, 1);
        let tmp = tempfile::tempdir()?;
        fs::write(tmp.path().join("memory.current"), "333\n")?;
        fs::write(tmp.path().join("memory.stat"), "anon 290\nfile 23\n")?;
        fs::write(tmp.path().join("memory.events"), "oom 0\n")?;
        let resources = scope(tmp.path());
        current.sample.rooted_memory = Some(sample(431_999_746, 431_999_765)?);
        persist(
            &c,
            &order,
            &owner,
            &mut current,
            Some(&previous),
            Some(&resources),
        )?;
        let second = read(2)?;
        assert_eq!(second["missing"], 4);
        assert_eq!(second["points"].as_array().unwrap().len(), HISTORY);
        assert_eq!(second["points"][0]["seq"], 7);
        assert_eq!(second["points"][15]["seq"], 22);
        assert_eq!(second["scope"]["current"], 333);
        assert_eq!(second["scope"]["anon"], 290);
        assert_eq!(second["scope"]["oom"], 0);
        assert!(second["scope"]["kernel"].is_null() && second["scope"]["oom_kill"].is_null());
        let last = current.sample.rooted_memory.take().unwrap();
        current.sample.rooted_memory = Some(sample(431_999_766, 431_999_766)?);
        persist(&c, &order, &owner, &mut current, Some(&last), None)?;
        assert_eq!(read(3)?["points"].as_array().unwrap().len(), 1);
        assert_eq!(read(3)?["points"][0]["seq"], 23);
        let mut foreign = owner.clone();
        foreign.unit.push('x');
        persist(&c, &order, &foreign, &mut current, None, Some(&resources))?;
        current.child = owner.pid;
        persist(&c, &order, &owner, &mut current, None, Some(&resources))?;
        assert_eq!(count()?, 3);
        Ok(())
    }

    #[test]
    fn memory_frames_leave_other_stderr_and_failure_hints_intact() -> Result<()> {
        let (_tmp, mut order) = diagnostic_order()?;
        order.plan.epoch = 1001;
        let diagnostic = Counters::for_order(&order);
        order.action = Action::Replay;
        let counters = Counters::for_order(&order);
        order.plan.epoch = 294;
        let historical = Counters::for_order(&order);
        let mut memory = line(432_000_128);
        memory.extend(b"\r\n");
        let failure = b"error: firehose error at slot 127008028: Timeout while waiting for operation: read_until_block\n";
        let mut input = memory.repeat(256);
        input.extend(failure);
        input.extend(&memory);
        assert!(input.len() > 65_537);
        assert_eq!(
            stream(input.as_slice(), counters.clone(), true, true),
            failure.as_slice()
        );
        let result = counters.lock().unwrap();
        assert_eq!(result.replay_hint, ReplayHint::FirehoseTimeout);
        assert!(result.replay.is_none());
        assert!(!result.replay_stderr.contains("ROOTED_MEMORY"));
        assert_eq!(result.rooted_memory.last(), 257);
        drop(result);
        for (job, stderr) in [
            (diagnostic, true),
            (historical, true),
            (counters.clone(), false),
        ] {
            let original = job.lock().unwrap().rooted_memory.clone();
            assert_eq!(stream(memory.as_slice(), job.clone(), true, stderr), memory);
            assert_eq!(original, job.lock().unwrap().rooted_memory);
        }
        for bad in [
            b"ROOTED_MEMORY_V1 {}\n".to_vec(),
            b"ROOTED_MEMORY_V1 {".to_vec(),
            [PREFIX, vec![b'x'; 20_000].as_slice(), b"\n"].concat(),
        ] {
            let mixed = [failure.as_slice(), bad.as_slice()].concat();
            assert_eq!(
                stream(mixed.as_slice(), counters.clone(), true, true),
                mixed
            );
            let c = counters.lock().unwrap();
            assert_eq!(c.replay_hint, ReplayHint::FirehoseTimeout);
            assert_eq!(c.rooted_memory.last(), 257);
        }
        let arbitrary = [b"\r\n\0\xff\t\r".as_slice(), vec![b'x'; 100_000].as_slice()].concat();
        assert_eq!(
            stream(arbitrary.as_slice(), counters, true, true),
            &arbitrary[..65_537]
        );
        Ok(())
    }
}
