//! Controller-only projections. A remote reader emits no transaction or byte
//! cursor until it finishes. Compare its process CPU time with the same
//! archive's local plugin, never with network bytes (retries and read-ahead).
use super::*;
use crate::executor::Progress;

const FRESH: i64 = 45;

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct DeliveryPace {
    operation: Uuid,
    uploader: (u32, u64),
    // Waited-child CPU before the local plugin exits. This excludes the full
    // verifier from the later public estimate, even across a controller restart.
    baseline: Option<(u64, u64)>,
    transactions: Option<u64>,
    // Last ordered advance observed by the controller for an older guardian.
    // Never populate the worker's readback_clock from a supervisor poll.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    readback_at: Option<i64>,
    public: Option<PublicReading>,
}

pub(crate) struct ReadbackEstimate {
    pub bps: f64,
    pub transactions: Option<u64>,
    pub fresh: bool,
    pub reserve_secs: i64,
    pub remaining: Option<i64>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub(crate) struct PublicReading {
    pid: u32,
    ticks: u64,
    at: i64,
    age: u64,
    cpu: u64,
    budget: u64,
    moving: bool,
}

impl PublicReading {
    pub(crate) fn percent(&self) -> f64 {
        (100. * self.cpu as f64 / self.budget.max(1) as f64).min(99.9)
    }
    pub(crate) fn remaining(&self, at: i64) -> Option<i64> {
        let work = self.budget.checked_sub(self.cpu)?;
        let secs = (u128::from(work) * u128::from(self.age)).div_ceil(u128::from(self.cpu.max(1)));
        let left = self
            .at
            .checked_add(i64::try_from(secs).ok()?)?
            .checked_sub(at)?;
        (1..=86400).contains(&left).then_some(left)
    }
    fn advances(&self, previous: &Self) -> bool {
        self.pid == previous.pid
            && self.ticks == previous.ticks
            && self.budget == previous.budget
            && self.age >= previous.age
            && self.cpu > previous.cpu
            && (1..=FRESH).contains(&self.at.saturating_sub(previous.at))
    }
}

// Linux stat fields 14/15 (process) and 16/17 (reaped children). Split
// after the final ')' because comm can itself contain spaces or parentheses.
fn cpu(stat: &str, ticks: u64, waited: bool) -> Option<u64> {
    let fields: Vec<_> = stat.rsplit_once(')')?.1.split_ascii_whitespace().collect();
    if fields.get(19)?.parse::<u64>().ok()? != ticks || !matches!(*fields.first()?, "R" | "S" | "D")
    {
        return None;
    }
    let i = if waited { 13 } else { 11 };
    fields[i]
        .parse::<u64>()
        .ok()?
        .checked_add(fields[i + 1].parse().ok()?)
}
fn process_cpu(pid: u32, ticks: u64, waited: bool) -> Option<u64> {
    cpu(
        &fs::read_to_string(format!("/proc/{pid}/stat")).ok()?,
        ticks,
        waited,
    )
}

// Until local playback finishes the last near-terminal production sample
// gives a transaction estimate. Bind it to the *producing* order, never to
// the latest diagnostic or a neighbouring archive.
pub(super) fn recorded_transactions(db: &State, archive: &replay::Archive) -> Option<u64> {
    if db.config.track_tip
        && let Some(live) =
            get::<replay::Archive>(&db.conn, &format!("live_archive:{}", archive.epoch)).ok()?
    {
        if live.receipt != archive.receipt
            || live.sha256 != archive.sha256
            || live.epoch != archive.epoch
            || live.bytes != archive.bytes
        {
            return None;
        }
        let pin = r2::Bound {
            path: live.receipt.path,
            sha256: live.receipt.sha256,
        };
        let data: Value = serde_json::from_slice(&pin.read().ok()?).ok()?;
        return data["transactions"].as_u64().filter(|n| {
            *n > 0 && data["archive_sha256"] == archive.sha256 && data["epoch"] == archive.epoch
        });
    }
    let id = Uuid::parse_str(archive.receipt.path.parent()?.file_name()?.to_str()?).ok()?;
    let produce = effect(db, id).ok()?;
    if !matches!(produce.action, Action::Replay)
        || produce.plan.epoch != archive.epoch
        || produce.dir.join("archive-batch.json") != archive.receipt.path
    {
        return None;
    }
    let raw: String = db
        .conn
        .query_row(
            "SELECT result FROM effects WHERE id=? AND epoch=?",
            params![id.to_string(), archive.epoch],
            |r| r.get(0),
        )
        .ok()?;
    let done: ResultFile = serde_json::from_str(&raw).ok()?;
    let mut sealed: replay::Archive = serde_json::from_value(done.result).ok()?;
    if !done.safe
        || done.exit != Some(0)
        || done.id != id
        || sealed.receipt.sha256 != archive.receipt.sha256
    {
        return None;
    }
    sealed.receipt.path.clone_from(&archive.receipt.path);
    if sealed != *archive {
        return None;
    }
    let p: Progress = executor::read(&produce.dir.join("progress.json")).ok()?;
    let end = archive
        .epoch
        .checked_add(1)?
        .checked_mul(planner::SLOTS)?
        .checked_sub(1)?;
    if p.phase != Phase::Generate
        || p.sample.target != Some(end)
        || end.checked_sub(p.sample.slot?)? > 128
        || !(produce.issued..=done.observed).contains(&p.sample.at)
    {
        return None;
    }
    p.sample.tx.filter(|n| *n > 0)
}

pub(super) struct ReaderSample {
    pub pid: u32,
    pub ticks: u64,
    pub nonce: u64,
    pub age: u64,
    pub transactions: Option<u64>,
}

impl DeliveryPace {
    pub(super) fn observe(
        order: &Order,
        owner: &Owner,
        p: &Progress,
        reader: Option<&ReaderSample>,
        old: Option<&Self>,
    ) -> Option<Self> {
        let Action::Deliver { plan, verify, .. } = &order.action else {
            return None;
        };
        if !matches!(
            p.phase,
            Phase::LocalChecks | Phase::Upload | Phase::Readback | Phase::Playback | Phase::Commit
        ) || !owner.matched
            || owner.remote
            || plan.operation_id != order.id.to_string()
            || plan.epoch != order.plan.epoch
            || (p.phase != Phase::Commit && !p.live_child(owner).ok()?)
        {
            return None;
        }
        let uploader = (p.child, p.child_ticks);
        let prior = old.filter(|v| v.operation == order.id && v.uploader == uploader);
        let mut pace = Self {
            operation: order.id,
            uploader,
            baseline: prior.and_then(|v| v.baseline),
            transactions: None,
            readback_at: None,
            public: None,
        };
        match (p.phase, reader) {
            (Phase::LocalChecks, Some(s)) => {
                pace.baseline =
                    process_cpu(p.child, p.child_ticks, true).map(|waited| (s.nonce, waited));
                pace.transactions = s.transactions;
            }
            (Phase::Readback, _) => {
                pace.transactions =
                    r2::readback_transactions(plan, *verify, p.child, &order.dir.join("delivery"))
                        .ok();
            }
            (Phase::Playback, Some(s)) => {
                let waited = process_cpu(p.child, p.child_ticks, true)?;
                let offset = pace
                    .baseline
                    .filter(|(nonce, _)| *nonce == s.nonce)
                    .map_or(0, |(_, ticks)| ticks);
                let budget = waited.checked_sub(offset).filter(|v| *v > 0)?;
                let mut public = PublicReading {
                    pid: s.pid,
                    ticks: s.ticks,
                    at: now(),
                    age: s.age,
                    cpu: process_cpu(s.pid, s.ticks, false)?,
                    budget,
                    moving: false,
                };
                public.moving = prior
                    .and_then(|v| v.public.as_ref())
                    .is_some_and(|prev| public.advances(prev));
                pace.transactions = s.transactions;
                pace.public = Some(public);
            }
            (Phase::Commit | Phase::Playback, None) => {
                pace.transactions = prior.and_then(|p| p.transactions);
            }
            _ => {}
        }
        ((if p.phase == Phase::Commit {
            executor::is_live(owner)
        } else {
            p.live_child(owner).ok()?
        }) && (pace.baseline.is_some() || pace.transactions.is_some() || pace.public.is_some()))
        .then_some(pace)
    }
}

impl Epoch {
    fn current_delivery(&self, at: i64) -> bool {
        self.operation.is_some()
            && !self.imported
            && !self.held
            && self.owner.as_ref().is_some_and(|o| o.matched && !o.remote)
            && self.sample.at >= self.since
            && (0..=FRESH).contains(&at.saturating_sub(self.sample.at))
            && self
                .sample
                .delivery_pace
                .as_ref()
                .is_none_or(|p| self.operation == Some(p.operation))
    }

    pub(crate) fn needs_readback_timing(&self) -> bool {
        self.phase == Phase::Readback
            && !self.imported
            && self.operation.is_some()
            && self.sample.readback_clock.is_none()
    }

    // Some already-running guardians report ordered hashed bytes without
    // elapsed time. We may time an advance between snapshots, but
    // never let a repeated poll, another uploader or a new stage refresh it.
    fn untimed_readback(&self, at: i64) -> Option<(u64, Option<u64>)> {
        let p = self.sample.delivery_pace.as_ref()?;
        let bytes = self.sample.bytes?;
        (self.phase == Phase::Readback
            && self.current_delivery(at)
            && self.since > 0
            && self.sample.readback_clock.is_none()
            && self.sample.total == Some(self.archive_bytes)
            && self.sample.jet_bytes == Some(self.archive_bytes)
            && bytes > 0
            && bytes < self.archive_bytes)
            .then_some((bytes, p.transactions))
    }

    pub(crate) fn readback_advance(&self, old: &Self, last: Option<i64>, at: i64) -> Option<i64> {
        let (bytes, _) = self.untimed_readback(at)?;
        let (previous, _) = old.untimed_readback(at)?;
        let a = self.owner.as_ref()?;
        let b = old.owner.as_ref()?;
        if self.epoch != old.epoch
            || self.operation != old.operation
            || self.since != old.since
            || self.archive_bytes != old.archive_bytes
            || a.iid != b.iid
            || a.boot != b.boot
            || a.cgroup != b.cgroup
            || (a.pid, a.ticks) != (b.pid, b.ticks)
            || self.sample.delivery_pace.as_ref()?.uploader
                != old.sample.delivery_pace.as_ref()?.uploader
            || self.sample.at < old.sample.at
        {
            return None;
        }
        if bytes == previous {
            return last;
        }
        (bytes > previous && self.sample.at > old.sample.at).then_some(self.sample.at)
    }

    pub(crate) fn track_readback(&mut self, old: &Self, at: i64) {
        let last = old
            .sample
            .delivery_pace
            .as_ref()
            .and_then(|p| p.readback_at);
        let advanced = self.readback_advance(old, last, at);
        if let Some(pace) = &mut self.sample.delivery_pace {
            pace.readback_at = advanced;
        }
    }

    // A monitor attached to an older controller can still time its own
    // snapshots. Both use the same stage start and freshness requirements.
    pub(crate) fn estimated_readback(
        &self,
        at: i64,
        viewer_advance: Option<i64>,
    ) -> Option<ReadbackEstimate> {
        let (bytes, transactions) = self.untimed_readback(at)?;
        let advanced = self
            .sample
            .delivery_pace
            .as_ref()?
            .readback_at
            .or(viewer_advance)?;
        let elapsed = advanced.checked_sub(self.since)?;
        if elapsed < 60 || advanced > self.sample.at {
            return None;
        }
        let bps = bytes as f64 / elapsed as f64;
        let work = u128::from(self.archive_bytes - bytes) * elapsed as u128;
        let reserve_secs = i64::try_from(work.div_ceil(u128::from(bytes))).ok()?;
        let fresh = at - advanced <= 180;
        let remaining = reserve_secs
            .checked_sub(at - advanced)
            .filter(|t| fresh && *t > 0);
        Some(ReadbackEstimate {
            bps,
            transactions,
            fresh,
            reserve_secs,
            remaining,
        })
    }

    pub(crate) fn public_playback(&self, at: i64) -> Option<&PublicReading> {
        let r = self.sample.delivery_pace.as_ref()?.public.as_ref()?;
        (self.current_delivery(at)
            && self.phase == Phase::Playback
            && r.moving
            && r.age >= 60
            && r.cpu > 0
            && r.budget > 0
            && (0..=FRESH).contains(&at.checked_sub(r.at)?))
        .then_some(r)
    }
    pub(crate) fn combined_baseline(&self) -> bool {
        self.sample
            .delivery_pace
            .as_ref()
            .is_some_and(|p| p.baseline.is_none())
    }
    // One JET spans one epoch even when replay needed a private tail.
    // Convert work into an epoch fraction per second for display only.
    fn delivery_fraction_per_second(&self, at: i64) -> Option<f64> {
        if !self.current_delivery(at)
            || self
                .sample
                .jet_bytes
                .is_some_and(|bytes| bytes != self.archive_bytes)
        {
            return None;
        }
        if let Some(h) = self.final_check(at) {
            return Some(h.bps()? / self.archive_bytes as f64);
        }
        Some(match self.phase {
            Phase::Playback => {
                let r = self.public_playback(at)?;
                r.percent() / 100. / r.age as f64
            }
            Phase::LocalChecks => self.local_playback(at)?.read_rate(at)?,
            Phase::Readback => {
                let s = &self.sample;
                let clock = s.readback_clock?;
                let done = s.bytes?;
                if !(0..=180).contains(&at.checked_sub(clock.observed_at)?)
                    || clock.elapsed_ms == 0
                    || done == 0
                    || done > self.archive_bytes
                    || s.total != Some(self.archive_bytes)
                {
                    return None;
                }
                done as f64 / self.archive_bytes as f64 * 1000. / clock.elapsed_ms as f64
            }
            _ => return None,
        })
    }

    // The slot span is known even if the transaction count is unavailable.
    pub(crate) fn delivery_rates(&self, at: i64) -> Option<(Option<f64>, f64)> {
        let fraction = self
            .delivery_fraction_per_second(at)
            .filter(|v| v.is_finite() && *v >= 0.)?;
        let tps = self
            .sample
            .delivery_pace
            .as_ref()
            .and_then(|p| p.transactions)
            .map(|tx| tx as f64 * fraction);
        Some((tps, planner::SLOTS as f64 * fraction))
    }
}

#[cfg(test)]
pub(crate) fn example(operation: Uuid, at: i64) -> DeliveryPace {
    DeliveryPace {
        operation,
        uploader: (91, 25),
        baseline: Some((321, 100)),
        transactions: Some(120_000_000),
        readback_at: None,
        public: Some(PublicReading {
            pid: 92,
            ticks: 26,
            at,
            age: 900,
            cpu: 300000,
            budget: 600000,
            moving: true,
        }),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn kernel_cpu_sample_keeps_reaped_children_separate() {
        let stat = format!("92 (x )) S 91 {}60 4 234 33 0 0 0 0 26", "0 ".repeat(9));
        assert_eq!(cpu(&stat, 26, false), Some(64));
        assert_eq!(cpu(&stat, 26, true), Some(267));
        assert_eq!(cpu(&stat, 27, true), None);
        assert_eq!(cpu(&stat.replace(" S ", " Z "), 26, true), None);
        assert_eq!(cpu(&stat.replace("234", "-1"), 26, true), None);
        assert_eq!(cpu("92 (x) R 91", 26, true), None);
    }

    #[test]
    fn reader_needs_advancement_and_never_announces_acceptance() {
        let pace = example(Uuid::new_v4(), 2000);
        let persisted: DeliveryPace =
            serde_json::from_slice(&serde_json::to_vec(&pace).unwrap()).unwrap();
        assert_eq!(persisted, pace);
        let a = pace.public.unwrap();
        let b = PublicReading {
            at: 2010,
            age: 910,
            cpu: 303000,
            ..a.clone()
        };
        assert!(b.advances(&a));
        for r in [
            PublicReading {
                pid: 89,
                ..b.clone()
            },
            PublicReading {
                ticks: 27,
                ..b.clone()
            },
            PublicReading {
                at: 2046,
                ..b.clone()
            },
            PublicReading {
                age: 8,
                ..b.clone()
            },
            PublicReading {
                budget: 1,
                ..b.clone()
            },
            PublicReading {
                cpu: 300000,
                ..b.clone()
            },
            PublicReading { cpu: 800, ..b },
        ] {
            assert!(!r.advances(&a));
        }
        assert_eq!(a.percent(), 50.);
        assert_eq!(a.remaining(2010), Some(890));
        let over = PublicReading { cpu: 700000, ..a };
        assert_eq!(over.remaining(2000), None);
        assert_eq!(over.percent(), 99.9);
    }
}
