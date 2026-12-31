//! Durable cgroup observations. Keep one accumulator per operation and phase
//! so retries and controller restarts do not change the sampling weight.
use crate::{
    executor::{Action, Order},
    state::{Epoch, Phase, Sample, now},
};
use anyhow::{Result, ensure};
use rusqlite::{Connection, OptionalExtension, params};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Kind {
    Production,
    Diagnostic,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct EpochReport {
    pub epoch: u64,
    pub profile: String,
    pub kind: Kind,
    #[serde(flatten)]
    pub total: Summary,
    pub stages: Vec<Stage>,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Stage {
    pub phase: Phase,
    #[serde(flatten)]
    pub total: Summary,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Summary {
    pub samples: u64,
    pub first_at: i64,
    pub last_at: i64,
    pub working: Bytes,
    pub current: Bytes,
    pub anon: Bytes,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Bytes {
    pub low: u64,
    pub average: u64,
    pub high: u64,
}

pub(crate) fn init(c: &Connection) -> Result<()> {
    c.execute_batch(
        "CREATE TABLE IF NOT EXISTS memory_history (
            operation BLOB PRIMARY KEY, epoch INTEGER NOT NULL, attempt INTEGER NOT NULL,
            profile TEXT NOT NULL, diagnostic INTEGER NOT NULL, stages TEXT NOT NULL,
            replay_peak INTEGER NOT NULL, generated INTEGER NOT NULL
         ) WITHOUT ROWID;",
    )?;
    Ok(())
}

/// The caller has already matched the running guardian, installed its owner
/// and read the same scope's cgroup inside a single controller poll.
pub(crate) fn record(
    c: &Connection,
    e: &Epoch,
    order: &Order,
    phase: Phase,
    sample: &Sample,
) -> Result<()> {
    record_at(c, e, order, phase, sample, now())
}

/// An epoch qualifies once production reaches generation. Count the highest
/// working set in all production warmup and generation attempts for that epoch.
/// Include prior stage peaks from controller adoption, even though those
/// earlier observations are absent from the sample statistics.
pub(crate) fn replay_highs(c: &Connection) -> Result<BTreeMap<u64, u64>> {
    if !available(c)? {
        return Ok(BTreeMap::new());
    }
    let mut query = c.prepare(
        "SELECT epoch, max(replay_peak) FROM memory_history
         WHERE diagnostic=0 GROUP BY epoch HAVING max(generated)=1 AND max(replay_peak)>0",
    )?;
    let mut rows = query.query([])?;
    let mut highs = BTreeMap::new();
    while let Some(r) = rows.next()? {
        highs.insert(r.get(0)?, r.get(1)?);
    }
    Ok(highs)
}

/// Portable production data, one row per distinct epoch. The controller
/// reads these at build time. No database paths or worker identifiers travel.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Baseline {
    epoch: u64,
    replay_peak: u64,
    observed: Summary,
}

fn checked(rows: &[Baseline]) -> Result<BTreeMap<u64, u64>> {
    let mut peaks = BTreeMap::new();
    for row in rows {
        let s = &row.observed;
        ensure!(
            row.epoch > 0
                && s.samples > 0
                && s.first_at > 0
                && s.last_at >= s.first_at
                && row.replay_peak >= s.working.high
                && s.working.high > 0
                && s.working.high <= s.current.high
                && s.anon.high <= s.working.high
                && [&s.working, &s.current, &s.anon]
                    .iter()
                    .all(|m| m.low <= m.average && m.average <= m.high)
                && peaks.insert(row.epoch, row.replay_peak).is_none(),
            "invalid or duplicate replay memory baseline for epoch {}",
            row.epoch
        );
    }
    Ok(peaks)
}

fn published() -> Result<Vec<Baseline>> {
    Ok(serde_json::from_str(include_str!("epochs.json"))?)
}

pub(crate) fn shared() -> Result<BTreeMap<u64, u64>> {
    checked(&published()?)
}

pub(crate) fn load(c: &Connection) -> Result<BTreeMap<u64, u64>> {
    let mut peaks = shared()?;
    for (epoch, high) in replay_highs(c)? {
        let value = peaks.entry(epoch).or_default();
        *value = (*value).max(high);
    }
    Ok(peaks)
}

/// Preserve other hosts' epochs and the largest recorded peak. Publish the
/// newest complete window rather than double-counting overlapping samples.
pub fn baseline(c: &Connection, epoch: Option<u64>) -> Result<Vec<Baseline>> {
    let tx = c.unchecked_transaction()?;
    let peaks = replay_highs(&tx)?;
    let mut groups = BTreeMap::<u64, Stats>::new();
    if !peaks.is_empty() {
        let mut query = tx.prepare(
            "SELECT epoch, stages FROM memory_history WHERE diagnostic=0 AND (?1 IS NULL OR epoch=?1)",
        )?;
        let mut rows = query.query([epoch])?;
        while let Some(row) = rows.next()? {
            let n = row.get(0)?;
            if peaks.contains_key(&n) {
                for (phase, stats) in serde_json::from_str::<Stages>(&row.get::<_, String>(1)?)? {
                    if matches!(phase, Phase::Warmup | Phase::Generate) {
                        groups.entry(n).or_default().combine(&stats)?;
                    }
                }
            }
        }
    }
    tx.commit()?;
    let prior = published()?;
    checked(&prior)?;
    let mut rows: BTreeMap<_, _> = prior
        .into_iter()
        .filter(|r| epoch.is_none_or(|n| n == r.epoch))
        .map(|r| (r.epoch, r))
        .collect();
    for (epoch, stats) in groups {
        let mut row = Baseline {
            epoch,
            replay_peak: peaks[&epoch],
            observed: stats.summary(),
        };
        if let Some(previous) = rows.get(&epoch) {
            row.replay_peak = row.replay_peak.max(previous.replay_peak);
            if previous.observed.last_at >= row.observed.last_at {
                row.observed = previous.observed.clone();
            }
        }
        rows.insert(epoch, row);
    }
    let result: Vec<_> = rows.into_values().collect();
    checked(&result)?;
    Ok(result)
}

fn available(c: &Connection) -> Result<bool> {
    Ok(c.query_row(
        "SELECT EXISTS(SELECT 1 FROM sqlite_schema WHERE type='table' AND name='memory_history')",
        [],
        |r| r.get(0),
    )?)
}

fn record_at(
    c: &Connection,
    e: &Epoch,
    order: &Order,
    phase: Phase,
    sample: &Sample,
    at: i64,
) -> Result<()> {
    let (Some(o), Some(m)) = (&e.owner, sample.memory) else {
        return Ok(());
    };
    let diagnostic = matches!(order.action, Action::DiagnosticReplay { .. });
    if e.operation != Some(order.id)
        || e.epoch != order.plan.epoch
        || e.attempt != order.attempt
        || diagnostic != (e.phase == Phase::Repair)
        || !o.matched
        || o.remote
        || o.host != order.node
        || o.boot != order.boot
        || o.unit != order.unit()
        || !order.matches_group(&o.cgroup)
        || sample.at < order.issued
        || sample.fresh_through(at).is_none()
        || sample.ram != Some(m.current)
        || m.current == 0
        || m.anon > m.working
        || m.working > m.current
        || m.working > m.peak_working
        || m.file > m.current
    {
        return Ok(());
    }
    use Phase::*;
    let stage = match (&order.action, phase) {
        // The guardian keeps the producer phase while checking a snapshot
        // or archive. Charge this observation to verification separately.
        (Action::Replay, Warmup | Generate) if sample.local_scan.is_some() => LocalChecks,
        (Action::Probe(_), Preflight)
        | (Action::Download(..), Acquire)
        | (Action::Replay | Action::DiagnosticReplay { .. }, Warmup | Generate)
        | (Action::Deliver { .. }, LocalChecks | Upload | Readback | Playback | Commit) => phase,
        _ => return Ok(()),
    };
    let id = order.id.as_bytes().as_slice();
    let row: Option<(u64, u64, String, bool, String)> = c
        .query_row(
            "SELECT epoch, attempt, profile, diagnostic, stages
             FROM memory_history WHERE operation=?",
            [id],
            |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?, r.get(3)?, r.get(4)?)),
        )
        .optional()?;
    let mut stages = match row {
        Some((epoch, attempt, profile, diag, data)) => {
            if epoch != e.epoch
                || attempt != e.attempt
                || profile != e.profile
                || diag != diagnostic
            {
                return Ok(());
            }
            serde_json::from_str::<Stages>(&data)?
        }
        None => Stages::new(),
    };
    let stats = stages.entry(stage).or_default();
    if sample.at <= stats.last_at {
        return Ok(());
    }
    stats.combine(&Stats::point(sample.at, m))?;
    let replay = !diagnostic && matches!(stage, Warmup | Generate);
    let peak = if replay { m.peak_working } else { 0 };
    c.execute(
        "INSERT INTO memory_history(operation,epoch,attempt,profile,diagnostic,stages,replay_peak,generated)
         VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(operation) DO UPDATE SET
             stages=excluded.stages, replay_peak=max(replay_peak,excluded.replay_peak),
             generated=max(generated,excluded.generated)",
        params![
            id,
            e.epoch,
            e.attempt,
            e.profile,
            diagnostic,
            serde_json::to_string(&stages)?,
            peak,
            replay && stage == Generate && super::training(e, sample, m),
        ],
    )?;
    Ok(())
}

type Stages = BTreeMap<Phase, Stats>;

#[derive(Default, Serialize, Deserialize)]
struct Stats {
    samples: u64,
    first_at: i64,
    last_at: i64,
    working: Metric,
    current: Metric,
    anon: Metric,
}

// A sum of at most u64::MAX observations of u64 byte counts fits in u128.
// Keep the exact total through aggregation so short attempts have no extra weight.
#[derive(Default, Serialize, Deserialize)]
struct Metric {
    low: u64,
    sum: u128,
    high: u64,
}

impl Metric {
    fn point(n: u64) -> Self {
        Self {
            low: n,
            sum: n.into(),
            high: n,
        }
    }

    fn combine(&mut self, other: &Self, empty: bool) {
        self.low = if empty {
            other.low
        } else {
            self.low.min(other.low)
        };
        self.high = self.high.max(other.high);
        self.sum += other.sum;
    }

    fn bytes(&self, samples: u64) -> Bytes {
        Bytes {
            low: self.low,
            average: (self.sum / u128::from(samples)) as u64,
            high: self.high,
        }
    }
}

impl Stats {
    fn point(at: i64, m: super::Usage) -> Self {
        Self {
            samples: 1,
            first_at: at,
            last_at: at,
            working: Metric::point(m.working),
            current: Metric::point(m.current),
            anon: Metric::point(m.anon),
        }
    }

    fn combine(&mut self, other: &Self) -> Result<()> {
        let empty = self.samples == 0;
        ensure!(
            other.samples > 0 && other.samples <= u64::MAX - self.samples,
            "invalid RAM sample count"
        );
        self.samples += other.samples;
        self.first_at = if empty {
            other.first_at
        } else {
            self.first_at.min(other.first_at)
        };
        self.last_at = self.last_at.max(other.last_at);
        self.working.combine(&other.working, empty);
        self.current.combine(&other.current, empty);
        self.anon.combine(&other.anon, empty);
        Ok(())
    }

    fn summary(&self) -> Summary {
        Summary {
            samples: self.samples,
            first_at: self.first_at,
            last_at: self.last_at,
            working: self.working.bytes(self.samples),
            current: self.current.bytes(self.samples),
            anon: self.anon.bytes(self.samples),
        }
    }
}

/// Byte averages count each distinct observation once and round down.
pub fn report(c: &Connection, epoch: Option<u64>) -> Result<Vec<EpochReport>> {
    if !available(c)? {
        return Ok(vec![]);
    }
    let mut groups = BTreeMap::<(u64, String, Kind), Stages>::new();
    let mut query = c.prepare(
        "SELECT epoch, profile, diagnostic, stages FROM memory_history WHERE ?1 IS NULL OR epoch=?1",
    )?;
    let mut rows = query.query([epoch])?;
    while let Some(row) = rows.next()? {
        let kind = if row.get::<_, bool>(2)? {
            Kind::Diagnostic
        } else {
            Kind::Production
        };
        let merged = groups.entry((row.get(0)?, row.get(1)?, kind)).or_default();
        let stages = serde_json::from_str::<Stages>(&row.get::<_, String>(3)?)?;
        ensure!(!stages.is_empty(), "empty RAM history");
        for (phase, stats) in stages {
            merged.entry(phase).or_default().combine(&stats)?;
        }
    }
    let mut out = Vec::with_capacity(groups.len());
    for ((epoch, profile, kind), group) in groups {
        let mut total = Stats::default();
        let mut stages = Vec::with_capacity(group.len());
        for (phase, stats) in group {
            total.combine(&stats)?;
            stages.push(Stage {
                phase,
                total: stats.summary(),
            });
        }
        out.push(EpochReport {
            epoch,
            profile,
            kind,
            total: total.summary(),
            stages,
        });
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::memory::Usage;
    use crate::state::{LocalScan, Owner};
    use rusqlite::OpenFlags;
    use uuid::Uuid;

    fn order() -> Order {
        let (_tmp, plan) = crate::replay::tests::fixture();
        Order {
            id: Uuid::new_v4(),
            generation: 1,
            attempt: 1,
            plan,
            action: Action::Replay,
            node: "private-node".into(),
            boot: "private-boot".into(),
            dir: "/private".into(),
            issued: 100,
            cpus: vec![0],
            memory: 1 << 40,
            runtime: 5000,
            disk_floor: 1,
            budget: 1,
            image: "a".repeat(64),
            system_scope: None,
            host_ram_floor: None,
            trace_sender: None,
        }
    }

    fn lane(order: &Order) -> Epoch {
        let mut e = Epoch::new(order.plan.epoch, order.issued);
        e.profile = crate::replay::runtime(e.epoch).unwrap().into();
        e.phase = if matches!(order.action, Action::DiagnosticReplay { .. }) {
            Phase::Repair
        } else {
            order.action.initial()
        };
        e.attempt = order.attempt;
        e.operation = Some(order.id);
        e.owner = Some(Owner {
            host: order.node.clone(),
            unit: order.unit(),
            boot: order.boot.clone(),
            iid: "f".repeat(32),
            pid: 2,
            ticks: 1,
            cgroup: format!("/user.slice/fixture/{}", order.unit()),
            exe: "/private".into(),
            ram: order.memory,
            cpus: "0".into(),
            phase: order.action.initial().name().into(),
            observed: order.issued,
            matched: true,
            remote: false,
        });
        e
    }

    fn sample(at: i64, working: u64) -> Sample {
        let mut s = Sample {
            at,
            slot: Some(253 * crate::planner::SLOTS),
            ..Sample::default()
        };
        s.record_memory(
            Some(Usage {
                working,
                peak_working: working,
                current: working + 10,
                anon: working / 2,
                file: 10,
            }),
            None,
        );
        s
    }

    #[test]
    fn portable_history_retains_peaks_and_never_sums_overlapping_windows() -> Result<()> {
        let c = Connection::open_in_memory()?;
        let published = published()?;
        assert_eq!(baseline(&c, None)?, published);
        let prior = &published[0];
        let mut original = order();
        original.plan.epoch = prior.epoch;
        let mut o = original.clone();
        o.id = Uuid::new_v4();
        o.attempt += 1;
        init(&c)?;
        let t = prior.observed.last_at + 1;
        let mut point = sample(t, 50);
        point.slot = Some(prior.epoch * crate::planner::SLOTS);
        record_at(&c, &lane(&original), &original, Phase::Warmup, &point, t)?;
        point.at += 1;
        record_at(&c, &lane(&o), &o, Phase::Generate, &point, t + 1)?;
        let merged = baseline(&c, None)?;
        assert_eq!(merged[1..], published[1..]);
        assert_eq!(merged[0].replay_peak, prior.replay_peak);
        assert_eq!(merged[0].observed.samples, 2);
        assert_eq!(merged[0].observed.working.average, 50);
        assert_eq!(baseline(&c, None)?, merged);
        assert_eq!(load(&c)?, checked(&merged)?);
        let mut invalid = prior.clone();
        invalid.observed.current.average = 0;
        assert!(checked(&[invalid]).is_err());
        assert!(checked(&[prior.clone(), prior.clone()]).is_err());
        Ok(())
    }

    #[test]
    fn only_confirmed_production_slots_qualify_an_epoch() -> Result<()> {
        let o = order();
        for i in 0..7 {
            let mut e = lane(&o);
            let mut s = sample(120, 55);
            match i {
                0 => s.slot = None,
                1 => s.slot = Some(e.epoch * crate::planner::SLOTS - 1),
                2 => s.slot = Some((e.epoch + 1) * crate::planner::SLOTS),
                3 => s.memory.as_mut().unwrap().anon = 0,
                4 => e.held = true,
                5 => e.imported = true,
                _ => s.diagnostic_progress_at = Some(120),
            }
            let c = Connection::open_in_memory()?;
            init(&c)?;
            record_at(&c, &e, &o, Phase::Generate, &s, 120)?;
            assert!(replay_highs(&c)?.is_empty());
        }
        Ok(())
    }

    #[test]
    fn old_read_only_campaign_needs_no_migration_and_restart_deduplicates() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let path = tmp.path().join("state.sqlite");
        let o = order();
        let e = lane(&o);
        let read = || Connection::open_with_flags(&path, OpenFlags::SQLITE_OPEN_READ_ONLY);
        drop(Connection::open(&path)?);
        assert!(report(&read()?, None)?.is_empty());
        assert!(replay_highs(&read()?)?.is_empty());
        for n in [10, 500] {
            let c = Connection::open(&path)?;
            init(&c)?;
            record_at(&c, &e, &o, Phase::Warmup, &sample(102, n), 102)?;
            record_at(&c, &e, &o, Phase::Warmup, &sample(101, 999), 102)?;
            record_at(&c, &e, &o, Phase::Generate, &sample(102, n + 1), 102)?;
        }
        let rows = report(&read()?, Some(e.epoch))?;
        assert_eq!(rows.len(), 1);
        assert_eq!(rows[0].total.samples, 2);
        assert_eq!(rows[0].total.working.high, 11);
        assert_eq!(rows[0].stages.len(), 2);
        assert!(report(&read()?, Some(e.epoch + 1))?.is_empty());
        let raw = serde_json::to_string(&rows)?;
        assert!(!raw.contains("private") && !raw.contains(&o.id.to_string()));
        let restored: Vec<EpochReport> = serde_json::from_str(&raw)?;
        assert_eq!(restored, rows);
        assert_eq!(restored[0].stages[1].phase, Phase::Generate);
        Ok(())
    }

    #[test]
    fn weights_samples_across_attempts_and_phases_without_overflow() -> Result<()> {
        let c = Connection::open_in_memory()?;
        init(&c)?;
        let mut o = order();
        let n = i64::MAX as u64 - 100;
        for (t, w) in [(103, n + 2), (104, n + 5), (105, n + 8)] {
            record_at(&c, &lane(&o), &o, Phase::Generate, &sample(t, w), t)?;
        }
        o.id = Uuid::new_v4();
        o.attempt += 1;
        record_at(
            &c,
            &lane(&o),
            &o,
            Phase::Generate,
            &sample(110, n + 21),
            110,
        )?;
        record_at(&c, &lane(&o), &o, Phase::Warmup, &sample(109, n + 40), 109)?;
        o.id = Uuid::new_v4();
        let mut other = lane(&o);
        other.profile = "default".into();
        record_at(&c, &other, &o, Phase::Generate, &sample(123, 1), 123)?;
        let rows = report(&c, None)?;
        assert_eq!(rows.len(), 2);
        let r = rows.iter().find(|r| r.profile != "default").unwrap();
        let total = &r.total;
        assert_eq!(
            (total.samples, total.first_at, total.last_at),
            (5, 103, 110)
        );
        assert_eq!(
            (total.working.low, total.working.average, total.working.high),
            (n + 2, n + 15, n + 40)
        );
        assert_eq!(total.current.average, n + 25);
        assert_eq!(total.anon.low, (n + 2) / 2);
        assert_eq!(r.stages[1].total.working.average, n + 9);
        Ok(())
    }

    #[test]
    fn unusable_observations_cannot_train_or_change_the_watermark() -> Result<()> {
        let c = Connection::open_in_memory()?;
        init(&c)?;
        let o = order();
        for i in 0..16 {
            let mut e = lane(&o);
            let owner = e.owner.as_mut().unwrap();
            let mut s = sample(120, 1000);
            match i {
                0 => owner.remote = true,
                1 => owner.matched = false,
                2 => owner.host.clear(),
                3 => owner.boot.clear(),
                4 => owner.unit.clear(),
                5 => owner.cgroup.clear(),
                6 => e.owner = None,
                7 => e.epoch += 1,
                8 => e.attempt += 1,
                9 => e.operation = Some(Uuid::new_v4()),
                10 => e.phase = Phase::Repair,
                11 => s.record_memory(None, None),
                12 => s.at = 99,
                13 => s.at = 121,
                14 => s.ram = Some(1),
                _ => s.memory.as_mut().unwrap().working = 2,
            }
            record_at(&c, &e, &o, Phase::Generate, &s, 120)?;
        }
        record_at(&c, &lane(&o), &o, Phase::Generate, &sample(100, 999), 121)?;
        record_at(&c, &lane(&o), &o, Phase::Upload, &sample(120, 999), 120)?;
        assert!(report(&c, None)?.is_empty());
        let tx = c.unchecked_transaction()?;
        record_at(&tx, &lane(&o), &o, Phase::Generate, &sample(100, 2), 120)?;
        assert_eq!(replay_highs(&tx)?[&o.plan.epoch], 2);
        tx.rollback()?;
        assert!(replay_highs(&c)?.is_empty());
        Ok(())
    }

    #[test]
    fn forecast_requires_production_generation_and_preserves_only_the_replay_peak() -> Result<()> {
        let c = Connection::open_in_memory()?;
        init(&c)?;
        let mut o = order();
        let mut adopted = sample(105, 30);
        adopted.memory.as_mut().unwrap().peak_working = 150;
        record_at(&c, &lane(&o), &o, Phase::Warmup, &adopted, 105)?;
        let mut check = sample(106, 500);
        check.local_scan = Some(LocalScan {
            archive: Some(o.plan.epoch),
            read: 1,
            total: 2,
            since: 106,
        });
        record_at(&c, &lane(&o), &o, Phase::Generate, &check, 106)?;
        let (_tmp, _, proof) = crate::replay::tests::diagnostic_fixture()?;
        let diagnostic = Action::DiagnosticReplay {
            snapshot: Box::new(proof),
            stall_timeout_secs: None,
            stop_after_restore: false,
        };
        for (action, phase) in [
            (
                Action::Probe(crate::replay::tests::login()),
                Phase::Preflight,
            ),
            (
                Action::Download(crate::replay::tests::login(), serde_json::Value::Null),
                Phase::Acquire,
            ),
            (diagnostic, Phase::Generate),
        ] {
            o.id = Uuid::new_v4();
            o.action = action;
            record_at(&c, &lane(&o), &o, phase, &sample(107, 999), 107)?;
        }
        assert!(replay_highs(&c)?.is_empty());
        o.id = Uuid::new_v4();
        o.action = Action::Replay;
        o.attempt += 1;
        record_at(&c, &lane(&o), &o, Phase::Generate, &sample(110, 40), 110)?;
        assert_eq!(replay_highs(&c)?, BTreeMap::from([(o.plan.epoch, 150)]));
        let exports = baseline(&c, Some(o.plan.epoch))?;
        assert_eq!(exports.len(), 1);
        assert!(exports[0].replay_peak >= 150);
        if !shared()?.contains_key(&o.plan.epoch) {
            assert_eq!(
                exports[0].observed.working,
                Bytes {
                    low: 30,
                    average: 35,
                    high: 40
                }
            );
            assert_eq!(exports[0].observed.samples, 2);
        }
        let rows = report(&c, None)?;
        assert_eq!(rows.len(), 2);
        let p = &rows[0];
        assert_eq!((p.kind, p.total.samples), (Kind::Production, 5));
        assert_eq!(
            p.stages
                .iter()
                .find(|s| s.phase == Phase::Warmup)
                .unwrap()
                .total
                .working
                .high,
            30
        );
        assert_eq!(p.stages.last().unwrap().phase, Phase::LocalChecks);
        assert_eq!((rows[1].kind, rows[1].total.samples), (Kind::Diagnostic, 1));
        Ok(())
    }
}
