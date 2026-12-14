use super::*;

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
        PressureAction::AdmitAfterFit
    } else {
        let best = cold
            .iter()
            .filter(|c| {
                c.measured_relief > 0
                    && c.upload_and_verify_secs.saturating_add(c.restore_secs) < c.next_use_in_secs
                    && (floor + c.staging as u128).saturating_add(
                        (d.write_bytes_per_sec as u128 * c.upload_and_verify_secs as u128)
                            .max(d.committed_growth as u128),
                    ) <= d.available as u128
            })
            .min_by_key(|c| {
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
        let mut candidates = vec![];
        let mut cleanup = false;
        for summary in explain(self.db, &self.node)? {
            let a = self.load(summary.id)?;
            cleanup |= matches!(a.phase, Removing | Evicting | Parked)
                || matches!(a.phase, Retained | Cleared) && a.blocker(false).is_none();
            if matches!(a.phase, Retained | Cleared)
                && matches!(a.kind, Kind::Cache | Kind::Snapshot | Kind::Ledger)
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
        Ok(plan_pressure(d, cleanup, &candidates))
    }
}
