//! Keep a completed replay's Writing cache out of the maintenance slot
//! during delivery. This is a scheduling decision only. It never releases
//! either input, overrides an intent or grants another admission.
use super::*;

#[cfg(test)]
mod tests;

// Use the same reviewed prefix for pricing and concurrent reporting. The
// number of live operations can fall without changing the approved budget.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) enum Cohort {
    V3,
    V4,
    // From V5 on, the approved prefix can grow without adding a lane.
    V5 { last: u64, lanes: usize },
}

impl Cohort {
    pub(super) fn configured(l: &Limits, assigned: &BTreeSet<u64>) -> Option<Self> {
        let last = *assigned.last()?;
        let group = match (last, l.max_lanes) {
            (1002, 2) => Self::V3,
            (1003, 3) => Self::V4,
            (1004..=1034, lanes @ 3..=24) if lanes as u64 <= last - 1000 => {
                Self::V5 { last, lanes }
            }
            _ => return None,
        };
        let one = l.system_scope.as_ref()?;
        let total = l.system_scope_budget.as_ref()?;
        if !assigned.iter().copied().eq(1000..=group.last()) {
            return None;
        }
        if group == Self::V3 {
            one.check_budget(l.max_lanes, total).ok()?;
        } else if one.aggregate(group.lanes() as u32).ok()?.ne(total) {
            return None;
        }
        Some(group)
    }

    pub(super) fn last(self) -> u64 {
        match self {
            Self::V3 => 1002,
            Self::V4 => 1003,
            Self::V5 { last, .. } => last,
        }
    }

    pub(super) fn lanes(self) -> usize {
        match self {
            Self::V3 => 2,
            Self::V4 => 3,
            Self::V5 { lanes, .. } => lanes,
        }
    }

    pub(super) fn contains(self, n: u64) -> bool {
        (1001..=self.last()).contains(&n)
    }

    // Every V4 or later order must still be the original reservation.
    // An older guardian can survive several changes of writer.
    pub(super) fn valid_order(
        self,
        db: &State,
        limits: &Limits,
        e: &Epoch,
        job: &Order,
        cpus: &mut BTreeSet<usize>,
    ) -> Result<bool> {
        if job.system_scope != limits.system_scope {
            return Ok(false);
        }
        if self == Self::V3 {
            return Ok(true);
        }
        let initial = job.action.initial();
        Ok(e.attempt == 1
            && !e.audit
            && !e.prior_verified
            && e.landed.is_none()
            && (1..=db.generation).contains(&job.generation)
            && job.boot == boot()?
            && job.trace_sender.is_none()
            && matches!(
                (&job.action, e.phase),
                (Action::Replay, Phase::Warmup | Phase::Generate)
                    | (Action::Probe(_), Phase::Preflight)
                    | (Action::Download(..), Phase::Acquire)
                    | (
                        Action::Deliver { verify: false, .. },
                        Phase::LocalChecks
                            | Phase::Upload
                            | Phase::Readback
                            | Phase::Playback
                            | Phase::Commit
                    )
            )
            && e.owner.as_ref().is_none_or(|o| {
                o.host == job.node
                    && o.boot == job.boot
                    && o.phase == initial.name()
                    && o.unit == job.unit()
                    && job.matches_group(&o.cgroup)
            })
            && (self == Self::V4 || lane(limits, e, job, cpus))
            && db.conn.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE id=? AND epoch=? AND generation=?
                    AND started=? AND kind=? AND result IS NULL)",
                params![
                    job.id.to_string(),
                    e.epoch,
                    job.generation,
                    job.issued,
                    serde_json::to_value(initial)?.as_str()
                ],
                |r| r.get(0),
            )?)
    }

    fn eligible(self, e: &Epoch) -> bool {
        self.contains(e.epoch)
            && e.attempt == 1
            && e.artifacts.len() == 3
            && !e.held
            && !e.imported
            && !e.audit
            && !e.prior_verified
            && e.profile == replay::AGAVE_V3
            && e.private_tail.is_none()
            && e.archive_bytes > 0
            && e.landed.is_none()
            && (e.phase == Phase::LocalChecks
                || (e.operation.is_some()
                    && matches!(
                        e.phase,
                        Phase::Upload | Phase::Readback | Phase::Playback | Phase::Commit
                    )))
    }

    pub(super) fn approved(self, db: &State) -> Result<bool> {
        let c = &db.conn;
        let n = self.last();
        let schema = match self {
            Self::V3 => "generation-supervisor-backfill-extension-v3",
            Self::V4 => "generation-supervisor-backfill-extension-v4",
            Self::V5 { .. } => return backfill::approved_prefix(db, n),
        };
        let (Some(id), Some(previous), Some(runtime), Some(config)) = (
            get::<String>(c, &format!("approved-backfill:{n}"))?,
            get::<String>(c, &format!("approved-backfill:{}", n - 1))?,
            get::<String>(c, "approved_runtime")?,
            get::<String>(c, "approved_config")?,
        ) else {
            return Ok(false);
        };
        let proof = diagnostic::receipt(c, 0, "backfill_extension", &id)?;
        let x = &proof["extension"];
        Ok(proof["schema"] == schema
            && proof["approve_one_epoch"] == true
            && x["epoch"] == n
            && x["campaign"] == json!(db.config.id)
            && x["boot"] == boot()?
            && x["previous_review"] == previous
            && x["next_runtime"] == runtime
            && x["replacement"]["sha256"] == config
            && get::<Value>(c, routes::RESTORE_PENDING)?.is_none()
            && c.query_row::<bool, _, _>(
                "SELECT count(*)=1 FROM events
             WHERE epoch IS NULL AND kind='backfill_extension_bound' AND data=?",
                [serde_json::to_string(&config)?],
                |r| r.get(0),
            )?)
    }
}

// V5 can carry older reservations across several budget changes. Their
// individual caps stay fixed. SMT placement still uses disjoint logical CPUs.
fn lane(l: &Limits, e: &Epoch, job: &Order, cpus: &mut BTreeSet<usize>) -> bool {
    let initial = job.action.initial();
    let ram = match initial {
        Phase::Preflight | Phase::Acquire => l.ram_per_lane.min(4 * planner::GIB),
        Phase::Warmup => l.ram_per_lane,
        Phase::LocalChecks => l.ram_per_lane.min(32 * planner::GIB),
        _ => return false,
    };
    job.host_ram_floor == l.scope_ram_floor()
        && job.disk_floor == l.floor
        && job.budget > 0
        && job.memory == ram
        && job.runtime == l.runtime(initial)
        && job.plan.private_tail.is_none()
        && job.plan.bootstrap_handoff.is_none()
        && !job.cpus.is_empty()
        && job.cpus.len() == l.cpu_per_lane
        && job.cpus.windows(2).all(|p| p[0] < p[1])
        && e.owner.as_ref().is_none_or(|o| {
            o.ram == job.memory
                && o.cpus
                    == job
                        .cpus
                        .iter()
                        .map(usize::to_string)
                        .collect::<Vec<_>>()
                        .join(",")
                && o.pid > 1
                && o.ticks > 0
                && repair::digest(&o.iid, 32)
                && o.iid.bytes().any(|c| c != b'0')
        })
        && job.cpus.iter().all(|cpu| cpus.insert(*cpu))
}

// No alias normalization, relinquished pin or partial removal can be
// postponed. The ordinary close path owns validation and recovery.
fn untouched(db: &State, e: &Epoch, rows: &[storage::StorageSummary]) -> Result<bool> {
    use storage::Phase::{Removed, Retained, Writing};
    if rows
        .iter()
        .any(|r| r.scratch_set.is_some() || !matches!(r.phase, Retained | Writing | Removed))
    {
        return Ok(false);
    }
    for (&id, (kind, phase, consumer)) in e.artifacts.iter().zip([
        (Kind::Snapshot, Retained, format!("replay-{}-1", e.epoch)),
        (Kind::Cache, Writing, format!("e{}-a1", e.epoch)),
        (Kind::Archive, Writing, format!("e{}-a1", e.epoch)),
    ]) {
        if !rows.iter().any(|r| {
            r.id == id
                && r.node == db.config.node
                && r.epoch == e.epoch
                && r.creator == format!("e{}-a1", e.epoch)
                && r.kind == kind
                && r.phase == phase
                && matches!(r.consumers.as_slice(),[c] if c==&consumer)
        }) {
            return Ok(false);
        }
    }
    let c = &db.conn;
    let n = e.epoch;
    let Some(drain) = get::<String>(c, &format!("cleanup:{n}:1"))? else {
        return Ok(false);
    };
    let d = diagnostic::receipt(c, n, "drain", &drain)?;
    Ok(d["epoch"] == n
        && d["physically_drained"] == true
        && d["exit"] == 0
        && get::<String>(c, &format!("diagnostic_adopted:{n}"))?.is_none()
        && c.query_row::<bool, _, _>(
            "SELECT NOT EXISTS(SELECT 1 FROM storage_journal
                               WHERE id=? AND event='Agave cache alias review')
             AND EXISTS(SELECT 1 FROM effects
                        WHERE id=? AND epoch=? AND kind='warmup'
                        AND json_extract(spec,'$.attempt')=1
                        AND json_extract(result,'$.safe')=1
                        AND json_extract(result,'$.exit')=0
                        AND json_extract(result,'$.result.bytes')=?)",
            params![
                e.artifacts[1].to_string(),
                d["id"].as_str(),
                n,
                e.archive_bytes
            ],
            |r| r.get(0),
        )?)
}

#[derive(Default)]
struct Cost {
    stage: u128,
    future: u128,
}

impl Cost {
    fn add(&mut self, stage: u64, reserve: u64, active: bool) {
        if active {
            self.stage += u128::from(stage);
            self.future += u128::from(reserve.saturating_sub(stage));
        } else {
            self.future += u128::from(stage.max(reserve));
        }
    }

    fn fits(&self, p: &planner::Plan, l: &Limits, free: u64, other: u128, at: i64) -> bool {
        (0..=70).contains(&at.saturating_sub(p.at))
            && p.id > 0
            && p.floor == l.floor.saturating_add(l.guard_margin)
            && u128::from(free.min(p.free))
                > u128::from(p.floor) + other + self.stage.max(u128::from(p.growth)) + self.future
    }
}

pub(super) fn delivery(
    db: &State,
    l: &Limits,
    assigned: &BTreeSet<u64>,
    rows: &[storage::StorageSummary],
    e: &Epoch,
) -> Result<bool> {
    let c = &db.conn;
    let Some(group) = Cohort::configured(l, assigned) else {
        return Ok(false);
    };
    if !group.eligible(e)
        || !db.config.track_tip
        || db.config.first != 1000
        || db.config.last < group.last()
        || db.paused()?
        || get::<bool>(c, "drain")?.unwrap_or(false)
        || get::<bool>(c, "pressure")?.unwrap_or(false)
        || get::<Option<String>>(c, "gate:storage")?
            .flatten()
            .is_some()
        || repair::active(db) != 0
        || !group.approved(db)?
        || !untouched(db, e, rows)?
    {
        return Ok(false);
    }
    let Some(plan) = planner::latest(c)? else {
        return Ok(false);
    };
    affordable(db, l, group, e, &plan)
}

fn affordable(
    db: &State,
    l: &Limits,
    group: Cohort,
    e: &Epoch,
    plan: &planner::Plan,
) -> Result<bool> {
    let c = &db.conn;
    let epochs = db.epochs()?;
    if !plan
        .epochs
        .iter()
        .map(|f| f.epoch)
        .eq(epochs.iter().map(|r| r.epoch))
    {
        return Ok(false);
    }
    let mut price = Cost::default();
    let mut count = 0;
    let mut artifacts = BTreeSet::new();
    let mut cpus = BTreeSet::new();
    for (row, f) in epochs.iter().zip(&plan.epochs) {
        if row.epoch == e.epoch
            && (row.artifacts != e.artifacts
                || row.landed.is_some()
                || row.archive_bytes != e.archive_bytes
                || row.phase != e.phase
                || row.operation != e.operation)
        {
            return Ok(false);
        }
        if row.owner.is_some() && row.operation.is_none() {
            return Ok(false);
        }
        if row.epoch != e.epoch
            && row.operation.is_none()
            && !(group.contains(row.epoch)
                && matches!(
                    row.phase,
                    Phase::Planned
                        | Phase::Preflight
                        | Phase::Acquire
                        | Phase::Warmup
                        | Phase::LocalChecks
                ))
        {
            continue;
        }
        if !group.contains(row.epoch)
            || row.held
            || row.imported
            || row.private_tail.is_some()
            || row.profile != replay::AGAVE_V3
            || f.host != db.config.node
            || f.stages.is_empty()
            || row
                .owner
                .as_ref()
                .is_some_and(|o| o.remote || !o.matched || o.host != db.config.node)
        {
            return Ok(false);
        }
        if group != Cohort::V3
            && (row.operation.is_some() || row.epoch == e.epoch)
            && (row.artifacts.len() != 3
                || row
                    .artifacts
                    .iter()
                    .any(|id| id.is_nil() || !artifacts.insert(*id)))
        {
            return Ok(false);
        }
        let mut reserve = f.reserve;
        if let Some(id) = row.operation {
            let job = effect(db, id)?;
            if job.node != db.config.node
                || job.plan.epoch != row.epoch
                || job.attempt != row.attempt
                || job.budget == 0
                || !group.valid_order(db, l, row, &job, &mut cpus)?
                || matches!(job.action, Action::DiagnosticReplay { .. })
                || (row.epoch == e.epoch && !matches!(job.action, Action::Deliver { .. }))
                || !c.query_row::<bool, _, _>(
                    "SELECT EXISTS(SELECT 1 FROM effects WHERE id=? AND epoch=? AND result IS NULL)",
                    params![id.to_string(), row.epoch],
                    |r| r.get(0),
                )?
            {
                return Ok(false);
            }
            count += 1;
            if count > group.lanes() {
                return Ok(false);
            }
            reserve = reserve.max(job.budget);
        }
        let request = repair::resource_request(db, row)?.unwrap_or_default();
        price.add(
            planner::stage_bytes(row, l),
            reserve.max(request.min_disk_bytes),
            row.operation.is_some(),
        );
    }
    let other = u128::from(stream::reserve(db)?.disk)
        + u128::from(get::<u64>(c, "storage_overlap_bytes")?.unwrap_or_default());
    let free = fs2::available_space(&db.config.root)?;
    Ok(price.fits(plan, l, free, other, now())
        && c.query_row::<bool, _, _>(
            "SELECT (SELECT count(*) FROM effects WHERE result IS NULL)=?
            AND EXISTS(SELECT 1 FROM plans WHERE id=? AND at=? AND id=(SELECT max(id) FROM plans))",
            params![count, plan.id, plan.at],
            |r| r.get(0),
        )?)
}
