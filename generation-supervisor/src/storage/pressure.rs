use super::*;
use crate::state;

impl Phase {
    pub(super) fn transfer_pending(self) -> bool {
        matches!(
            self,
            Reserved
                | Uploading
                | Verifying
                | Parked
                | Evicting
                | Restoring
                | Installing
                | Restored
                | DeletePending
                | Deleting
        )
    }
}

/// Reporting detail for the existing admission flag. A soft spill target
/// can exceed free space even when every current writer fits.
#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub(crate) enum StorageHold {
    Disk,
    Batch,
    Check,
}

impl StorageHold {
    pub(super) fn for_fit(hard_freeze: bool, transfer: bool) -> Option<Self> {
        if hard_freeze {
            Some(Self::Disk)
        } else {
            transfer.then_some(Self::Batch)
        }
    }

    // Called in the transaction that commits the capacity check.
    pub(super) fn save(c: &Connection, generation: i64, reason: Option<Self>) -> Result<()> {
        state::put(c, "pressure_reason", &reason.map(|r| (generation, r)))?;
        state::put(c, "pressure", &reason.is_some())
    }

    pub(crate) fn read(
        c: &Connection,
        generation: Option<i64>,
        pressure: bool,
        local: &[StorageSummary],
    ) -> Result<Option<Self>> {
        if state::get::<Option<String>>(c, "gate:storage")?
            .flatten()
            .is_some()
        {
            return Ok(Some(Self::Check));
        }
        if !pressure {
            return Ok(None);
        }
        if let Some((owner, reason)) =
            state::get::<Option<(i64, Self)>>(c, "pressure_reason")?.flatten()
        {
            return Ok(Some(if Some(owner) == generation {
                reason
            } else {
                Self::Check
            }));
        }
        // Older controllers have only the boolean. A pending transfer
        // explains a capacity recheck, but cannot establish a disk shortage.
        let pending = local.iter().any(|r| r.phase.transfer_pending());
        Ok(Some(if pending { Self::Batch } else { Self::Check }))
    }

    pub(crate) fn label(self) -> &'static str {
        match self {
            Self::Disk => "storage pressure",
            Self::Batch => "R2 batch",
            Self::Check => "storage check",
        }
    }
}

/// Only a dispatchable snapshot can reserve queue priority. In-flight
/// transfers and existing writers are charged separately, including retries.
pub(crate) fn warmup_ready(e: &crate::state::Epoch, rows: &[StorageSummary]) -> Result<bool> {
    if e.phase != crate::state::Phase::Warmup {
        return Ok(true);
    }
    let id = e.artifacts.first().context("missing download assignment")?;
    let row = rows
        .iter()
        .find(|r| r.id == *id)
        .context("lost snapshot ledger")?;
    ensure!(
        row.epoch == e.epoch
            && row.creator == format!("e{}-a{}", e.epoch, e.attempt)
            && row.kind == Kind::Snapshot,
        "wrong snapshot ledger"
    );
    let owner = format!("replay-{}-{}", e.epoch, e.attempt);
    Ok(matches!(row.phase, Retained | Cleared) && row.consumers.iter().all(|c| c == &owner))
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub(crate) enum Refill {
    Delivery,
    Returned,
    Restore,
    Warmup,
    Acquire,
    Preflight,
    Fresh,
}

/// A queue preference, never an execution grant. Match a controller
/// snapshot by attempt as well as epoch: an older attempt's R2 set or an
/// upload still awaiting verification cannot justify a return.
pub(crate) fn refill_rank(e: &state::Epoch, rows: &[StorageSummary]) -> Refill {
    use state::Phase as P;
    if e.phase == P::LocalChecks {
        return Refill::Delivery;
    }
    let idle = !e.held && e.operation.is_none() && e.owner.is_none() && e.landed.is_none();
    if idle
        && e.phase == P::Warmup
        && !e.imported
        && let Some(row) = rows.iter().find(|r| {
            e.artifacts.first() == Some(&r.id)
                && r.epoch == e.epoch
                && r.kind == Kind::Snapshot
                && r.creator == format!("e{}-a{}", e.epoch, e.attempt)
                && r.scratch_set.is_some()
                && r.controller_restore
        })
    {
        match row.phase {
            Cleared if warmup_ready(e, rows).unwrap_or(false) => return Refill::Returned,
            RemoteOnly if row.consumers.is_empty() => return Refill::Restore,
            _ => {}
        }
    }
    // Portable inputs can return in several pieces. Keep the priority
    // through enrollment, even after the last scratch object was cleared.
    if idle
        && e.inventory == "missing"
        && matches!(
            e.phase,
            P::Reconcile | P::Planned | P::Preflight | P::Acquire | P::Warmup
        )
    {
        let mut returned = false;
        let mut remote = false;
        let mut pending = false;
        for r in rows
            .iter()
            .filter(|r| r.epoch == e.epoch && r.creator.starts_with("offload-"))
        {
            match r.phase {
                Retained if r.consumers.is_empty() => {}
                Cleared | RemoteOnly
                    if r.controller_restore
                        && r.scratch_set.is_some()
                        && r.consumers.is_empty() =>
                {
                    returned |= r.phase == Cleared;
                    remote |= r.phase == RemoteOnly;
                }
                _ => pending = true,
            }
        }
        if remote && !pending && lanes::idle(e) {
            return Refill::Restore;
        }
        // A historical portable set must not boost later retries, an
        // unrelated warmup or an input being parked again.
        let first_enrollment = match e.phase {
            P::Planned => e.attempt == 0 && e.artifacts.is_empty(),
            P::Preflight | P::Acquire => e.attempt == 1,
            P::Warmup => e.attempt == 1 && warmup_ready(e, rows).unwrap_or(false),
            _ => false,
        };
        if returned && !remote && !pending && !e.imported && first_enrollment {
            return Refill::Returned;
        }
    }
    match e.phase {
        P::Warmup | P::Generate => Refill::Warmup,
        P::Acquire => Refill::Acquire,
        P::Preflight => Refill::Preflight,
        P::Planned if !e.artifacts.is_empty() => Refill::Preflight,
        _ => Refill::Fresh,
    }
}

/// Values are physical bytes. Growth inputs exclude bytes already on disk.
/// A pressure plan is advice only. Always remeasure after *each* retirement.
#[derive(Clone, Debug, Default)]
pub struct DiskPressure {
    pub available: u64,
    pub floor: u64,
    pub committed_growth: u64,
    pub forecast_growth: u64,
    pub candidate_peak: u64,
    pub restore_overlap: u64,
    pub hysteresis: u64,
    pub write_bytes_per_sec: u64,
    pub safe_spill_secs: u64,
    pub overrun: bool,
}
#[derive(Clone, Debug)]
pub struct ColdSet {
    pub id: Uuid,
    pub measured_relief: u64,
    pub staging: u64,
    pub upload_and_verify_secs: u64,
    pub restore_secs: u64,
    pub next_use_in_secs: u64,
}

impl ColdSet {
    pub(super) fn fits(&self, d: &DiskPressure) -> bool {
        let floor = d.floor as u128 + d.restore_overlap as u128;
        let growth = d.committed_growth.max(d.forecast_growth);
        self.measured_relief > 0
            && self
                .upload_and_verify_secs
                .saturating_add(self.restore_secs)
                < self.next_use_in_secs
            && (floor + self.staging as u128).saturating_add(
                (d.write_bytes_per_sec as u128 * self.upload_and_verify_secs.min(60) as u128)
                    .max(growth as u128),
            ) <= d.available as u128
    }
}
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub enum PressureAction {
    AdmitAfterFit,
    Sweep,
    ReserveSpill(Uuid),
    CheckpointOrGuardStop,
}
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct PressurePlan {
    pub freeze: bool,
    pub target_relief: u64,
    pub next: PressureAction,
}

pub fn plan_pressure(d: &DiskPressure, eligible_cleanup: bool, cold: &[ColdSet]) -> PressurePlan {
    let floor = d.floor as u128 + d.restore_overlap as u128;
    let growth = d.committed_growth.max(d.forecast_growth) as u128;
    let admitted = floor + growth + d.candidate_peak as u128;
    let until_spill =
        floor.saturating_add(d.write_bytes_per_sec as u128 * d.safe_spill_secs as u128);
    let need = admitted
        .max(until_spill)
        .saturating_sub(d.available as u128);
    let freeze = need > 0 || d.overrun;
    let target_relief = if freeze {
        need.saturating_add(d.hysteresis as u128)
            .max(1)
            .min(u64::MAX as u128) as u64
    } else {
        0
    };
    let next = if eligible_cleanup {
        PressureAction::Sweep
    } else if !freeze {
        // Park idle work before a shortage. Protect the entire next wave
        // including its staging allowance while the extra transfer runs.
        cold.iter()
            .filter(|c| c.fits(d) && admitted + c.staging as u128 <= d.available as u128)
            .max_by_key(|c| {
                (
                    c.next_use_in_secs
                        .saturating_sub(c.upload_and_verify_secs.saturating_add(c.restore_secs)),
                    c.measured_relief,
                    c.id,
                )
            })
            .map_or(PressureAction::AdmitAfterFit, |c| {
                PressureAction::ReserveSpill(c.id)
            })
    } else {
        let best = cold.iter().filter(|c| c.fits(d)).min_by_key(|c| {
            // Prefer the least sufficient single spill. If none suffices,
            // make the most progress possible, then replan from measured relief.
            (
                c.measured_relief < target_relief,
                c.measured_relief.abs_diff(target_relief),
                c.upload_and_verify_secs.saturating_add(c.restore_secs),
                std::cmp::Reverse(c.next_use_in_secs),
                c.id,
            )
        });
        best.map_or(PressureAction::CheckpointOrGuardStop, |c| {
            PressureAction::ReserveSpill(c.id)
        })
    };
    PressurePlan {
        freeze,
        target_relief,
        next,
    }
}

impl Store<'_> {
    pub fn pressure(&self, d: &DiskPressure, offers: &[ColdSet]) -> Result<PressurePlan> {
        let (cleanup, candidates) = self.pressure_candidates(offers)?;
        Ok(plan_pressure(d, cleanup, &candidates))
    }

    pub(super) fn pressure_candidates(&self, offers: &[ColdSet]) -> Result<(bool, Vec<ColdSet>)> {
        let mut candidates = vec![];
        let mut cleanup = false;
        for summary in explain(self.db, &self.node)? {
            let a = self.load(summary.id)?;
            // rotate already swept this version. A failed census or landing
            // check must protect that tree without suppressing unrelated
            // spills. The next sweep retries it even with a blocker recorded.
            if matches!(a.phase, Removing | Evicting | Parked) {
                cleanup = true;
            } else if !cleanup
                && matches!(a.phase, Retained | Cleared)
                && a.blocker(false).is_none()
            {
                cleanup = self.db.query_row(
                    "SELECT blocker IS NULL FROM storage_artifacts WHERE id=? AND node=? AND version=?",
                    params![a.id.to_string(), self.node, a.version],
                    |r| r.get(0),
                )?;
            }
            if matches!(a.phase, Retained | Cleared)
                && (matches!(a.kind, Kind::Cache | Kind::Snapshot | Kind::Ledger)
                    || a.auto_archive())
                && a.blocker(true).is_none()
                && let Some(c) = offers.iter().find(|c| c.id == a.id)
            {
                ensure!(
                    c.measured_relief <= a.manifest.allocated(),
                    "optimistic parking credit"
                );
                candidates.push(c.clone());
            }
        }
        Ok((cleanup, candidates))
    }
}
