//! Live and repair lists. A plan can describe capacity, never supply a worker,
//! a repair result, or a measured progress counter.
use super::*;

#[derive(serde::Deserialize)]
pub(super) struct Budget {
    shortfall: u64,
}

fn compact(s: &str) -> String {
    label(s).split_whitespace().collect::<Vec<_>>().join(" ")
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum LaneState {
    Seen,
    External,
    Operation,
    Publishing,
    Running,
    Diagnostic,
    Repairing,
    Held,
    Repair,
    Waiting,
}

impl LaneState {
    fn tag(self) -> &'static str {
        match self {
            Self::Seen => "Seen",
            Self::External => "Ext",
            Self::Operation => "Op",
            Self::Publishing => "Pub",
            Self::Running => "Run",
            Self::Diagnostic => "Diag",
            Self::Repairing => "Work",
            Self::Held => "Hold",
            Self::Repair => "Fix",
            Self::Waiting => "Wait",
        }
    }

    fn tint(self) -> Color {
        match self {
            Self::Seen | Self::Repair | Self::Diagnostic => GOLD,
            Self::Held => CORAL,
            Self::Waiting => TEXT,
            Self::Publishing => OK,
            Self::External | Self::Operation | Self::Running | Self::Repairing => AQUA,
        }
    }
}

#[derive(Default)]
struct Metrics<'a> {
    epoch: &'a str,
    state: &'a str,
    r2_warning: bool,
    stage: &'a str,
    disk: &'a str,
    ram: &'a str,
    jet: &'a str,
    car: &'a str,
    snapshot: &'a str,
    ratio: &'a str,
    anon: &'a str,
    file: &'a str,
    tps: &'a str,
    sps: &'a str,
    elapsed: &'a str,
    eta: &'a str,
    progress: &'a str,
}

// Keep estimate markers and digits in view. Drop separators first, then
// reduce precision for e.g. a fast checksum on a narrow terminal.
fn fit_rate(text: &str, width: usize) -> String {
    if text.len() <= width {
        return text.to_owned();
    }
    let digits = text.replace(',', "");
    if digits.len() <= width {
        return digits;
    }
    let (prefix, value) = digits
        .strip_prefix('~')
        .map_or(("", digits.as_str()), |n| ("~", n));
    let Ok(value) = value.parse::<f64>() else {
        return clip(text, width);
    };
    for places in [1, 0] {
        let shorter = format!("{prefix}{value:.places$}");
        if shorter.len() <= width {
            return shorter;
        }
    }
    clip(&format!("{prefix}{value:.2e}"), width)
}

impl Metrics<'_> {
    fn time_width(width: usize) -> usize {
        if width < 40 || (64..75).contains(&width) {
            4
        } else {
            7
        }
    }

    fn row(&self, width: usize) -> String {
        self.render(width, None)
    }

    fn prefix(&self, width: usize) -> String {
        if width < 34 {
            format!("{:<3} ", self.epoch)
        } else if width < 86 {
            format!("{:<4} {:<5} ", self.epoch, self.state)
        } else if self.r2_warning {
            format!("{:<5} {:<3} R2! ", self.epoch, self.state)
        } else {
            format!("{:<5} {:<7} ", self.epoch, self.state)
        }
    }

    fn render(&self, width: usize, title: Option<&str>) -> String {
        let mut row = self.prefix(width);
        let mut metrics = String::new();
        if width >= 55 {
            metrics.push_str(&format!(
                " {:<7} {:<7}",
                clip(self.disk, 7),
                clip(self.ram, 7)
            ));
        }
        if width >= 100 {
            metrics.push_str(&format!(" {:<8}", clip(self.snapshot, 8)));
        }
        if width >= 86 {
            metrics.push_str(&format!(
                " {:<7} {:<7}",
                clip(self.car, 7),
                clip(self.jet, 7)
            ));
        }
        if width >= 110 {
            metrics.push_str(&format!(" {:<7}", clip(self.ratio, 7)));
        }
        if width >= 135 {
            metrics.push_str(&format!(
                " {:<7} {:<7}",
                clip(self.anon, 7),
                clip(self.file, 7)
            ));
        }
        if width >= 64 {
            let w = if width >= 135 { 9 } else { 7 };
            metrics.push_str(&format!(
                " {:<w$} {:<w$}",
                fit_rate(self.tps, w),
                fit_rate(self.sps, w)
            ));
        }
        // Keep both clocks together. On small terminals show the leading
        // unit of each duration so the remaining time never loses its unit.
        let time_w = Self::time_width(width);
        let short = |s: &str| {
            if s.chars().count() > time_w {
                clip(s.split_whitespace().next().unwrap_or("—"), time_w)
            } else {
                s.to_owned()
            }
        };
        let reserved = row.len()
            + 2 * (time_w + 1)
            + metrics.chars().count()
            + if width >= 86 {
                10
            } else if width >= 70 {
                9
            } else {
                0
            };
        let stage_w = width.saturating_sub(reserved).min(16);
        if let Some(title) = title {
            let lead = row.len() + stage_w + 2 * (time_w + 1);
            return clip(&format!("{:<lead$}{metrics}", clip(title, lead)), width);
        }
        let stage = if width < 86 && self.r2_warning {
            // Keep both the mode and warning without moving the clocks.
            clip(&format!("R2! {}", self.stage), stage_w.max(4))
        } else {
            clip(self.stage, stage_w)
        };
        row.push_str(&format!(
            "{stage:<stage_w$} {:<time_w$} {:<time_w$}{metrics}",
            short(self.elapsed),
            short(self.eta)
        ));
        if width >= 70 {
            row.push_str(&format!(" {}", self.progress));
        }
        clip(&row, width)
    }
    fn header(width: usize) -> String {
        Metrics {
            epoch: if width < 86 { "Ep" } else { "Epoch" },
            state: if width < 86 { "Mode" } else { "State" },
            r2_warning: false,
            stage: "Stage",
            disk: "Disk",
            ram: "RAM",
            jet: ".jet",
            car: ".car",
            snapshot: "Snapshot",
            ratio: "JET:CAR",
            anon: "Anon",
            file: "File",
            tps: "TPS",
            sps: "Slots/s",
            elapsed: if Self::time_width(width) < 7 {
                "Age"
            } else {
                "Elapsed"
            },
            eta: "ETA",
            progress: if width < 87 { "Done" } else { "Progress" },
        }
        .row(width)
    }
}

pub(super) fn jet_car_ratio(sizes: Option<(f64, u64)>) -> String {
    let Some((car, jet)) = sizes.filter(|(car, jet)| car.is_finite() && *car > 0. && *jet > 0)
    else {
        return "—".into();
    };
    let ratio = jet as f64 / car;
    if ratio >= 999.995 {
        return ">999x".into();
    }
    if ratio < 0.005 {
        return "<0.01x".into();
    }
    let mut value = format!("{ratio:.2}");
    if value.ends_with('0') {
        value.pop();
    }
    value.push('x');
    value
}

// Accumulate before rounding or pagination. A missing sample leaves the
// measured subtotal intact, while an entirely unmeasured column stays blank.
#[derive(Default)]
struct LocalTotals {
    lanes: usize,
    bytes: [Option<u64>; 7],
    rates: [Option<f64>; 2],
    estimated_tps: bool,
    estimated_sps: bool,
    replayed: f64,
    written: u64,
    partial: bool,
}

impl LocalTotals {
    fn add(&mut self, bytes: [Option<u64>; 7], rates: Option<LaneRates>, width: usize) {
        self.lanes += 1;
        for (index, (sum, n)) in self
            .bytes
            .iter_mut()
            .zip(bytes)
            .take(if width >= 135 {
                7
            } else if width >= 100 {
                5
            } else if width >= 86 {
                4
            } else {
                2
            })
            .enumerate()
        {
            if let Some(n) = n {
                *sum = Some(sum.unwrap_or(0).saturating_add(n));
            } else if !(2..5).contains(&index) {
                // Jet and CAR may be unavailable for an otherwise complete
                // lane. Keep the historical partial marker for the measured
                // local-memory columns without treating optional size
                // telemetry as a missing sample.
                self.partial = true;
            }
        }
        if width >= 64
            && let Some(rates) = rates
        {
            self.estimated_tps |= rates.estimated_tps;
            self.estimated_sps |= rates.estimated_sps;
            for (sum, n) in self.rates.iter_mut().zip([rates.tps, rates.sps]) {
                if let Some(n) = n {
                    *sum = Some(sum.unwrap_or(0.) + n);
                } else {
                    self.partial = true;
                }
            }
        }
    }

    fn row(self, width: usize) -> Option<String> {
        if self.lanes == 0 {
            return None;
        }
        let [disk, ram, jet, car, snapshot, anon, file] =
            self.bytes.map(|n| n.map_or_else(|| "—".into(), size));
        let note = if self.partial { " · partial" } else { "" };
        let title = format!("Total · {} local{note}", self.lanes);
        if width < 55 {
            let short = format!("Total {}{note}  Disk {disk}  RAM {ram}", self.lanes);
            return Some(clip(&short, width));
        }
        Some(
            Metrics {
                disk: &disk,
                ram: &ram,
                jet: &jet,
                car: &car,
                snapshot: &snapshot,
                ratio: &jet_car_ratio(Some((self.replayed, self.written))),
                anon: &anon,
                file: &file,
                tps: &rate_label(self.rates[0], 0, self.estimated_tps),
                sps: &rate_label(self.rates[1], 2, self.estimated_sps),
                ..Default::default()
            }
            .render(width, Some(&title)),
        )
    }
}

fn columns(
    epoch: impl std::fmt::Display,
    state: &str,
    stage: &str,
    info: &str,
    width: usize,
) -> String {
    let stage_width = if width < 45 { 12 } else { 16 };
    clip(
        &format!(
            "{epoch:<5}  {state:<5}  {:<stage_width$}  {info}",
            clip(stage, stage_width)
        ),
        width,
    )
}

fn queue_columns(
    epoch: impl std::fmt::Display,
    state: &str,
    stage: &str,
    info: &str,
    width: usize,
) -> String {
    if width >= 64 {
        return columns(epoch, state, stage, info, width);
    }
    let stage_width = width.saturating_sub(20).clamp(8, 12);
    clip(
        &format!(
            "{epoch:<3} {:<stage_width$} {info}",
            clip(stage, stage_width)
        ),
        width,
    )
}

pub(super) fn queue_heading(width: usize) -> String {
    let info = if width < 80 {
        "Age / ETA / Next step"
    } else {
        "Elapsed / ETA / Next step"
    };
    queue_columns(
        if width < 64 { "Ep" } else { "Epoch" },
        "State",
        "Stage",
        info,
        width,
    )
}

fn awaiting_release(ticket: &Repair) -> bool {
    // The status can be followed by the original replay failure. An activity
    // message alone cannot establish a merge.
    ticket.pending == 1
        && !ticket.running
        && !ticket.reviewing
        && ticket
            .replay_exit
            .as_deref()
            .and_then(|s| s.split(" · ").next())
            == Some("Agent merged, awaiting release")
}

impl View {
    fn lane_state(&self, e: &Epoch) -> LaneState {
        if admitted(e) {
            if self.stale() || e.owner.is_some() && self.owners_checked.is_none() {
                LaneState::Seen
            } else if diagnostic_replay(e) {
                LaneState::Diagnostic
            } else if e.phase == Phase::External {
                LaneState::External
            } else if e.owner.as_ref().is_none_or(|owner| !owner.matched) {
                LaneState::Operation
            } else if matches!(
                e.phase,
                Phase::Upload | Phase::Readback | Phase::Playback | Phase::Commit
            ) {
                LaneState::Publishing
            } else {
                LaneState::Running
            }
        } else if self.repairs.get(&e.epoch).is_some_and(|t| t.running) {
            LaneState::Repairing
        } else if e.held
            || e.owner.is_some()
            || self.failures.contains_key(&e.epoch)
            || e.phase == Phase::Attention
        {
            LaneState::Held
        } else if matches!(e.phase, Phase::Repair | Phase::ValidateFix) {
            LaneState::Repair
        } else {
            LaneState::Waiting
        }
    }

    pub(super) fn repair_minimums(&self, e: &Epoch) -> Option<String> {
        let r = self.requests.get(&e.epoch)?;
        let mut fields = vec![];
        for (kind, n) in [("RAM", r.min_ram_bytes), ("disk", r.min_disk_bytes)] {
            if n > 0 {
                fields.push(format!("{kind} ≥{}", size(n)));
            }
        }
        if r.until > self.at {
            fields.push(format!("{} left", duration(r.until - self.at)));
        } else if r.until > 0 {
            fields.push("window expired".to_owned());
        }
        (!fields.is_empty()).then(|| format!("Need {}", fields.join("  ")))
    }

    // An imported, drained owner can remain attached as historical evidence.
    // Only the coordinator knows whether it still blocks this generation.
    fn local_claims(&self) -> Option<&[serde_json::Value]> {
        let generation = self.controller?;
        if self.routes["controller_generation"].as_i64() != Some(generation) {
            return None;
        }
        self.routes["legacy_local_claims"]
            .as_array()
            .map(Vec::as_slice)
    }

    fn fresh_plan(&self) -> Option<&Plan> {
        self.plan
            .as_ref()
            .filter(|p| (0..=70).contains(&self.at.saturating_sub(p.at)))
    }

    /// The routing report takes transfer overlap into account. Pair it with
    /// its own free-space reading, never with the five-minute allocation scan.
    pub(super) fn disk_budget(&self) -> Option<(&Plan, u64, u64)> {
        let plan = self.fresh_plan()?;
        let r = &self.routes;
        let at = r["at"].as_i64()?;
        if r["controller_generation"].as_i64()? != self.controller?
            || r["plan"].as_i64()? != plan.id
            || r["plan_at"].as_i64()? != plan.at
            || !(plan.at..=self.at).contains(&at)
            || plan.disk_capacity.is_some_and(|c| c == 0 || plan.free > c)
        {
            return None;
        }
        let overlap = r["storage_overlap_bytes"].as_u64()?;
        let available = r["after_reserves_bytes"].as_u64()?;
        let reserved = plan
            .floor
            .saturating_add(plan.growth)
            .saturating_add(overlap);
        (available == plan.free.saturating_sub(reserved)).then_some((plan, overlap, available))
    }

    fn planned_slots(&self) -> Option<(usize, usize)> {
        let p = self.fresh_plan()?;
        let occupied = self
            .epochs
            .iter()
            .filter(|e| self.in_scope(e) && e.operation.is_some())
            .count();
        Some((occupied, p.slots))
    }

    fn start_gate(&self, include_batch: bool) -> Option<&'static str> {
        if self.controller.is_none() {
            Some("controller offline")
        } else if self.shadow() {
            Some("shadow mode")
        } else if self.mode.starts_with("STORAGE") {
            Some("storage only")
        } else if self.mode.contains("DRAINING") {
            Some("draining")
        } else if self.mode.contains("PAUSED") {
            Some("admissions paused")
        } else if self.routes["binding_valid"] == false {
            Some("check execution binding")
        } else if self.routes["release_valid_until"]
            .as_i64()
            .is_some_and(|t| t <= self.at)
        {
            Some("renew release")
        } else if self.local_claims().is_some_and(|claims| !claims.is_empty()) {
            Some("confirm legacy drain")
        } else if self
            .gates
            .iter()
            .any(|g| g.starts_with("Gate storage   Disk pressure"))
        {
            Some("storage pressure")
        } else if self.gates.iter().any(|g| {
            g.starts_with("Gate storage   ") && !g.starts_with("Gate storage   Recheck capacity")
        }) {
            Some("storage check")
        } else if !self.stale()
            && self.owners_checked.is_some()
            && self
                .planned_slots()
                .is_some_and(|(used, slots)| slots > 0 && used == slots)
        {
            // The batch gate can clear between ticks without opening a lane.
            Some("All planned slots busy")
        } else if include_batch
            && self
                .gates
                .iter()
                .any(|g| g.starts_with("Gate storage   Recheck capacity"))
        {
            Some("R2 batch")
        } else {
            None
        }
    }

    // A forecast covers the entire campaign. Only the current controller's
    // release, intersected with current intake, can identify assigned work.
    fn assignment(&self) -> Option<std::collections::BTreeSet<u64>> {
        let r = &self.routes;
        if self.stale()
            || self.owners_checked.is_none()
            || r["controller_generation"].as_i64()? != self.controller?
            || r["range_revision"].as_u64()? != self.intake.revision
            || !(0..=70).contains(&self.at.saturating_sub(r["at"].as_i64()?))
            || r["execution_release_current"] != true
            || r["release_valid_until"].as_i64()? <= self.at
        {
            return None;
        }
        r["admissible_assignment"]
            .as_array()?
            .iter()
            .map(|n| n.as_u64())
            .collect()
    }

    pub(super) fn capacity(&self) -> String {
        let assigned = self.assignment();
        let (mut queued, mut repair, mut unassigned, mut held) = (0, 0, 0, 0);
        let mut blocked = None;
        for e in self.epochs.iter().filter(|e| self.waiting(e)) {
            if assigned.as_ref().is_some_and(|a| a.contains(&e.epoch))
                && matches!(
                    e.phase,
                    Phase::Repair | Phase::Attention | Phase::ValidateFix
                )
            {
                blocked.get_or_insert(e);
            }
            match self.lane_state(e) {
                LaneState::Held => held += 1,
                LaneState::Repair | LaneState::Repairing => repair += 1,
                _ if assigned.as_ref().is_some_and(|a| !a.contains(&e.epoch)) => unassigned += 1,
                _ => queued += 1,
            }
        }
        let queue_label = if assigned.is_some() {
            "queued"
        } else {
            "pending"
        };
        let mut counts = format!("{queued} {queue_label}");
        if repair > 0 {
            counts.push_str(&format!("  {repair} in repair"));
        }
        if unassigned > 0 {
            counts.push_str(&format!("  {unassigned} unassigned"));
        }
        // The planner's slot count is an estimate. Missing or expired measurements
        // must never read as idle hardware, even when no operation is recorded.
        let slots = self.planned_slots();
        let idle = slots.map_or_else(
            || "Idle unknown".to_string(),
            |(occupied, slots)| format!("Est. idle {}/{slots}", slots.saturating_sub(occupied)),
        );
        let no_backfill = queued == 0
            && held + repair + unassigned > 0
            && slots.is_some_and(|(used, slots)| used < slots)
            && assigned.as_ref().is_some_and(|a| {
                !self
                    .epochs
                    .iter()
                    .any(|e| a.contains(&e.epoch) && !e.delivery_complete() && self.storage_lane(e))
            });
        // Completing a scratch batch cannot add an assignment or resolve a repair.
        let gate = self.start_gate(!no_backfill);
        let disk = self
            .disk_budget()
            .map(|(_, _, available)| format!("  {} after reserves", size(available)));
        let (n, label) = self.lane_activity();
        let summary = format!("{n} {label}  {counts}  {held} held  {idle}");
        let disk = disk.unwrap_or_default();
        if no_backfill
            && gate.is_none()
            && n == 0
            && let Some(e) = blocked
        {
            // Lead with the blocker so it survives clipping on narrow terminals.
            let ticket = self.repairs.get(&e.epoch).filter(|t| t.pending == 1);
            let reason = if ticket.is_some_and(|t| t.running) {
                "repair in progress"
            } else if ticket.is_some_and(|t| t.reviewing)
                || self
                    .recovery
                    .get(&e.epoch)
                    .is_some_and(|r| r.state() == WorkState::Running)
            {
                "review in progress"
            } else if ticket.is_some_and(awaiting_release) {
                "awaiting release qualification"
            } else if e.phase == Phase::Attention {
                "needs attention"
            } else if e.phase == Phase::ValidateFix {
                "awaiting validation"
            } else {
                "awaiting repair"
            };
            return format!("E{} {reason} · {summary}{disk}", e.epoch);
        }
        let gate = gate.unwrap_or(if no_backfill {
            "no assigned backfill"
        } else {
            "fit required"
        });
        format!("{summary} · {gate}{disk}")
    }

    fn waiting(&self, e: &Epoch) -> bool {
        self.in_scope(e) && !admitted(e) && !self.storage_lane(e) && !e.delivery_complete()
    }

    fn stage_times(&self, e: &Epoch, state: LaneState) -> (String, Option<i64>) {
        // The reader is a child of the upload service. Its own start time
        // is unknown, and the service limit is not a playback estimate.
        if state == LaneState::Seen || self.live_reader(e).is_some() {
            return ("—".into(), None);
        }
        if checking_local(e) {
            let elapsed = self
                .local_scan(e)
                .map_or_else(|| "—".into(), |scan| duration(self.at - scan.since));
            return (elapsed, None);
        }
        let verifying = e
            .sample
            .verifying_since
            .filter(|_| e.phase == Phase::Acquire);
        let since = verifying.unwrap_or(e.since);
        if since <= 0 || since > self.at {
            return ("—".into(), None);
        }
        let elapsed = duration(self.at - since);
        if state == LaneState::Diagnostic {
            return (elapsed, self.diagnostic_remaining(e));
        }
        if !e.imported && (e.phase == Phase::Commit || e.final_check(self.at).is_some()) {
            return (
                elapsed,
                e.final_check(self.at)
                    .filter(|_| {
                        !self.stale()
                            && state == LaneState::Publishing
                            && e.restart_after <= self.at
                    })
                    .and_then(|p| p.remaining(self.at)),
            );
        }
        if e.needs_readback_timing() {
            let remaining = self
                .readback_estimate(e)
                .filter(|_| state == LaneState::Publishing && e.restart_after <= self.at)
                .and_then(|m| m.1);
            return (elapsed, remaining);
        }
        if e.phase == Phase::Playback && !e.imported {
            let remaining = e
                .public_playback(self.at)
                .filter(|_| {
                    !self.stale() && state == LaneState::Publishing && e.restart_after <= self.at
                })
                .and_then(|p| p.remaining(self.at));
            return (elapsed, remaining);
        }
        if e.phase == Phase::LocalChecks && e.sample.local_playback.is_some() {
            let remaining = e
                .local_playback(self.at)
                .filter(|_| {
                    !self.stale() && state == LaneState::Running && e.restart_after <= self.at
                })
                .and_then(|p| p.remaining(self.at));
            return (elapsed, remaining);
        }
        let stale_sample = admitted(e)
            && e.sample.at != 0
            && (e.sample.at < since || !(0..=180).contains(&self.at.saturating_sub(e.sample.at)));
        let eta = self
            .forecast(e)
            .filter(|f| {
                !self.stale()
                    && !stale_sample
                    && verifying.is_none()
                    && !matches!(
                        state,
                        LaneState::Held | LaneState::Repair | LaneState::Repairing
                    )
                    && e.restart_after <= self.at
                    && self.fresh_plan().is_some_and(|plan| plan.at >= since)
                    && !f.plan_only
                    && f.epoch == e.epoch
                    && f.phase_eta > self.at
                    && (f.stages.first().is_some_and(|s| s.phase == e.phase)
                        || (e.phase == Phase::External && f.observed_pct(e).is_some()))
            })
            .map(|f| f.phase_eta - self.at);
        (elapsed, eta)
    }

    // A diagnostic can report the private snapshot copy before the
    // replay child starts. Neither is a production completion fraction.
    pub(super) fn diagnostic_ratio(&self, e: &Epoch) -> Option<String> {
        if !self.fresh_replay_sample(e) {
            return None;
        }
        planner::diagnostic_sizes(e).map(|sizes| jet_car_ratio(Some(sizes)))
    }

    pub(super) fn diagnostic_summary(&self, e: &Epoch) -> String {
        let mut progress = self.diagnostic_progress(e);
        if let Some(ratio) = self.diagnostic_ratio(e) {
            progress.push_str(&format!(" · JET:CAR {ratio}"));
        }
        progress
    }

    pub(super) fn diagnostic_progress(&self, e: &Epoch) -> String {
        let s = &e.sample;
        if self.lane_state(e) == LaneState::Seen {
            "Owner stale".into()
        } else if s.at <= 0 || s.at < e.since {
            "Awaiting sample".into()
        } else if !(0..=180).contains(&self.at.saturating_sub(s.at)) {
            "Stale sample".into()
        } else if let Some(slot) = s.slot {
            if slot < e.epoch.saturating_mul(planner::SLOTS) {
                format!("Warmup slot {}", grouped(slot))
            } else {
                format!("Slot {}", grouped(slot))
            }
        } else if s.verifying_since.is_some() {
            "Checking snapshot".into()
        } else if let Some(bytes) = s.bytes {
            format!("Copied {}", size(bytes))
        } else if let Some(start) = self.startup(e) {
            start.progress()
        } else {
            "Awaiting first slot".into()
        }
    }

    fn live_item(&self, e: &Epoch, width: usize, totals: &mut LocalTotals) -> (Item, Option<i64>) {
        let state = self.lane_state(e);
        let stale = state == LaneState::Seen;
        let checking = checking_local(e);
        let scan = self.local_scan(e);
        let recent = e.sample.at > 0 && (0..=180).contains(&self.at.saturating_sub(e.sample.at));
        let name = self.row_phase(e);
        let verifying = e
            .sample
            .verifying_since
            .filter(|_| e.phase == Phase::Acquire);
        let (elapsed, remaining) = self.stage_times(e, state);
        let eta = remaining.map_or_else(|| "—".into(), duration);
        let current = recent && !stale && e.sample.at >= e.since;
        let startup = self.startup(e);
        let rates = if current && startup.is_none() && self.traffic_sample(e).is_none() {
            self.lane_rates(e)
        } else {
            LaneRates::default()
        };
        let (tps, sps, speed) = rates.display();
        // status_failures tracks R2 reporting independently of the worker's
        // exit. Only a fresh, matched production operation can distinguish the
        // two here. Keep blocked rows and unconfirmed owners in the error color.
        let status_failed = self.failures.contains_key(&e.epoch);
        let r2_warning = status_failed
            && current
            && self.fresh_replay_sample(e)
            && matches!(
                e.phase,
                Phase::Preflight
                    | Phase::Acquire
                    | Phase::Warmup
                    | Phase::Generate
                    | Phase::LocalChecks
                    | Phase::Upload
                    | Phase::Readback
                    | Phase::Playback
                    | Phase::Commit
            );
        let disk =
            (current && !(e.imported && e.sample.resident == 0)).then_some(e.sample.resident);
        let split = e.sample.memory.filter(|_| current && width >= 135);
        // A live .jet size is shown only from the controller's matched,
        // recent size sample. A completed epoch has a durable archive size
        // instead. CAR is the observed input length and is useful even
        // before the worker has produced its archive.
        let jet = if e.delivery_complete() {
            (e.archive_bytes > 0).then_some(e.archive_bytes)
        } else {
            e.sample.jet_bytes.filter(|_| current)
        };
        // Only production pairs contribute to the weighted total.
        let sizes = planner::replay_sizes(e, jet.filter(|_| !checking)).or_else(|| {
            // During delivery the archive is complete, even while the publisher
            // is verifying it. Never extrapolate from a changed or partial JET.
            (matches!(
                e.phase,
                Phase::LocalChecks
                    | Phase::Upload
                    | Phase::Readback
                    | Phase::Playback
                    | Phase::Commit
            ) && self.fresh_replay_sample(e)
                && e.car_bytes > 0
                && e.archive_bytes > 0
                && jet == Some(e.archive_bytes))
            .then_some((e.car_bytes as f64, e.archive_bytes))
        });
        let ratio = self
            .diagnostic_ratio(e)
            .unwrap_or_else(|| jet_car_ratio(sizes));
        let car = (e.car_bytes > 0).then_some(e.car_bytes);
        let bytes = [
            disk,
            e.sample.ram.filter(|_| current),
            jet,
            car,
            (e.snapshot_bytes > 0).then_some(e.snapshot_bytes),
            split.map(|m| m.anon),
            split.map(|m| m.file),
        ];
        let group = if e.owner.as_ref().is_some_and(|owner| owner.remote) {
            Group::External
        } else {
            if let Some((car_part, written)) = sizes {
                totals.replayed += car_part;
                totals.written = totals.written.saturating_add(written);
            }
            // The footer measures work on this host, including diagnostics.
            // Forecasts and production counts use their own evidence.
            // Upload and checks still consume resources. Inapplicable rates
            // should neither add throughput nor mark the total partial.
            totals.add(
                bytes,
                (!checking && startup.is_none() && e.phase != Phase::Upload).then_some(rates),
                width,
            );
            Group::Server
        };
        let [disk, ram, jet, car, snapshot, anon, file] =
            bytes.map(|n| n.map_or_else(|| "—".into(), size));
        let position = (!checking
            && startup.is_none()
            && matches!(e.phase, Phase::Warmup | Phase::Generate | Phase::Repair))
        .then(|| self.replay_position(e))
        .flatten();
        let measured = if checking
            || startup.is_some()
            || !current
            || verifying.is_some()
            || position.is_some()
        {
            None
        } else if diagnostic_replay(e) {
            self.diagnostic_pct(e)
        } else if let Some(h) = e.final_check(self.at) {
            Some(h.percent())
        } else if e.phase == Phase::Playback && !e.imported {
            e.public_playback(self.at).map(|p| p.percent())
        } else if let Some(reader) = e.local_playback(self.at) {
            Some(reader.percent())
        } else {
            self.measured_pct(e)
        };
        let mut progress = if diagnostic_replay(e) {
            self.diagnostic_progress(e)
        } else if stale {
            "Owner stale".to_owned()
        } else if let Some(scan) = scan {
            scan_progress(scan)
        } else if checking {
            if !recent && e.sample.at > 0 {
                "Stale".into()
            } else {
                "Awaiting sample".into()
            }
        } else if let Some(start) = startup {
            start.progress()
        } else if verifying.is_some() {
            "Checksum pending".into()
        } else if measured.is_some() || (current && position.is_some() && e.sample.slot.is_some()) {
            String::new()
        } else if !recent && e.sample.at > 0 {
            "Stale".into()
        } else if !current && e.operation.is_some() {
            // The controller can observe a stage change a few seconds after
            // the worker sampled it. Keep the previous counters hidden.
            "Awaiting sample".into()
        } else if current
            && e.operation.is_some()
            && e.phase == Phase::Warmup
            && e.sample.slot.is_none()
        {
            "Awaiting first slot".into()
        } else {
            "—".into()
        };
        if current && state == LaneState::Publishing && e.needs_readback_timing() && speed == "—"
        {
            progress.push_str("  Awaiting hash checkpoint");
        }
        if current && verifying.is_none() && speed != "—" {
            progress.push_str(&format!("  {speed}"));
        }
        if width >= 168
            && position.is_none()
            && let Some(o) = &e.owner
        {
            progress.push_str(&format!("  {}  PID {}", clip(&label(&o.host), 12), o.pid));
        }
        let mut metrics = Metrics {
            epoch: &e.epoch.to_string(),
            state: state.tag(),
            r2_warning,
            stage: &name,
            disk: &disk,
            ram: &ram,
            jet: &jet,
            car: &car,
            snapshot: &snapshot,
            ratio: &ratio,
            anon: &anon,
            file: &file,
            tps: &tps,
            sps: &sps,
            elapsed: &elapsed,
            eta: &eta,
            progress: "",
        };
        let mut bar = None;
        if width >= 70 {
            let room = width.saturating_sub(metrics.row(width).chars().count());
            if let Some(start) = startup {
                // Fit whole values. A clipped PID or a missing rate unit is misleading.
                let mut fields = vec![start.progress()];
                if let Some(psi) = start.psi {
                    fields.push(format!("Lane PSI 60s {psi:.1}%"));
                }
                if let Some(o) = &e.owner {
                    fields.push(format!("PID {}", o.pid));
                    fields.push(clip(&label(&o.host), 12));
                }
                progress.clear();
                for field in fields {
                    let space = if progress.is_empty() { "" } else { "  " };
                    if progress.chars().count() + space.len() + field.chars().count() <= room {
                        progress.push_str(space);
                        progress.push_str(&field);
                    } else if progress.is_empty() {
                        let write = field.split_once(" R ").map(|(w, _)| w).unwrap_or("—");
                        progress = if write.chars().count() <= room {
                            write.into()
                        } else {
                            "—".into()
                        };
                    }
                }
            } else if let Some(position) = position.filter(|_| room >= 3) {
                let meter = position.bar(if room < 12 { room } else { (room - 7).min(21) });
                progress =
                    position.progress(&meter, room, &progress, e.owner.as_ref().map(|o| o.pid));
                bar = Some(meter);
            } else if let Some(percent) = measured {
                let (meter, mut label) = marker::Bar::measured(
                    percent,
                    room,
                    if e.final_check(self.at).is_some() {
                        Phase::Commit
                    } else {
                        e.phase
                    },
                );
                for part in progress.split("  ").filter(|s| !s.is_empty()) {
                    if label.chars().count() + part.chars().count() + 2 <= room {
                        label.push_str("  ");
                        label.push_str(part);
                    }
                }
                progress = label;
                bar = meter;
            }
        }
        metrics.progress = &progress;
        let mut row = metrics.row(width);
        // Small tables have no progress column or only enough space for a
        // percentage. Keep both byte counts together ahead of resource data.
        if let Some(scan) = scan {
            let counts = scan_progress(scan);
            if !row.contains(&counts) || !row.contains(&name) {
                let warning = if width < 86 && r2_warning { "R2! " } else { "" };
                row = format!(
                    "{}{warning}{name}  {counts}  {elapsed} elapsed  Disk {disk}  RAM {ram}",
                    metrics.prefix(width)
                );
            }
        }
        if !stale && let Some((t, _)) = self.traffic_sample(e) {
            // A public reader reports a service deadline and CPU, never a
            // measured byte fraction from TCP traffic.
            let mut fields = vec![];
            if let Some(limit) = self.service_limit(e) {
                fields.push(if limit.timestamp() <= self.at {
                    "Check timer".into()
                } else {
                    format!("Limit {}", clock(limit.timestamp()))
                });
            }
            if self.live_reader(e).is_some()
                && let Some(p) = t["reader_cpu"]["percent"].as_u64()
            {
                fields.push(if p == 0 {
                    "CPU <1%".into()
                } else {
                    format!("CPU {p}%")
                });
            }
            for (dir, key, partial) in [
                ("in", "rx_bps", "rx_partial"),
                ("out", "tx_bps", "tx_partial"),
            ] {
                if let Some(n) = t[key].as_u64() {
                    fields.push(format!(
                        "TCP {dir} {}{}/s",
                        if t[partial] == true { "partial " } else { "" },
                        size(n)
                    ));
                }
            }
            if width < 50
                && let Some(limit) = self.service_limit(e)
                && limit.timestamp() > self.at
            {
                row = clip(
                    &format!(
                        "{}{name}  {}",
                        metrics.prefix(width),
                        clock(limit.timestamp())
                    ),
                    width,
                );
            } else if !fields.is_empty() {
                let summary = fields.join("  ");
                if width >= 168 {
                    row = Metrics {
                        epoch: &e.epoch.to_string(),
                        state: state.tag(),
                        r2_warning: false,
                        stage: &name,
                        disk: &disk,
                        ram: &ram,
                        jet: &jet,
                        car: &car,
                        snapshot: &snapshot,
                        ratio: &ratio,
                        anon: &anon,
                        file: &file,
                        tps: "—",
                        sps: "—",
                        elapsed: &elapsed,
                        eta: &eta,
                        progress: &summary,
                    }
                    .row(width);
                } else {
                    row = clip(
                        &format!(
                            "{}{name:<16}  {elapsed} elapsed  ETA {eta}  {summary}",
                            metrics.prefix(width)
                        ),
                        width,
                    );
                }
            }
        }
        let mut detail = self.details(e);
        detail.insert(1, format!("Stage elapsed {elapsed}    ETA {eta}"));
        if r2_warning {
            detail.insert(2, "R2 status update failed · worker still running".into());
        }
        let item = Item {
            bar,
            group,
            key: format!("epoch:{}", e.epoch),
            rows: vec![clip(&row, width)],
            tint: if r2_warning {
                GOLD
            } else if status_failed {
                CORAL
            } else if stale {
                state.tint()
            } else {
                self.replay_tint(e, stage_color(e))
            },
            detail,
        };
        (item, remaining)
    }

    // Model advice and reports are details only. The short action comes
    // exclusively from the worker's state and the measured capacity record.
    fn recovery_item(&self, e: &Epoch, r: &Recovery, width: usize, repairs: bool) -> Item {
        let row = |state: &str, stage: &str, info: &str| {
            if repairs {
                columns(e.epoch, state, stage, info, width)
            } else {
                queue_columns(e.epoch, state, stage, info, width)
            }
        };
        let action = match r.state() {
            WorkState::Reviewed => {
                return Item {
                    bar: None,
                    group: Group::Queue,
                    key: format!("recovery:{}", e.epoch),
                    rows: vec![row("Past", "Reviewed", "Analysis only")],
                    tint: MUTED,
                    detail: self.details(e),
                };
            }
            WorkState::Tested => "Review fix · no rollout".into(),
            WorkState::Proposal => "Run tests · syntax only".into(),
            WorkState::Failed => "Inspect failed check".into(),
            WorkState::Queued => "Await source review".into(),
            WorkState::Running if r.total > 0 && width < 105 => {
                format!(
                    "{} {}/{} receipts",
                    meter(100. * r.verified as f64 / r.total as f64, 7),
                    r.verified,
                    r.total
                )
            }
            WorkState::Running => "Await check result".into(),
            WorkState::Retry => "Retry pending".into(),
            WorkState::Recheck => "Recheck evidence".into(),
            WorkState::Capacity => r
                .budget
                .as_ref()
                .filter(|b| b.shortfall > 0)
                .map(|b| format!("Free ≥{} GiB", b.shortfall.div_ceil(planner::GIB)))
                .unwrap_or_else(|| "Recheck available storage".into()),
            WorkState::Waiting => "Inspect prerequisites".into(),
        };
        let timing = r.timing(self.at);
        let mut info = format!("{timing:<19}  {action}");
        if width >= 105 {
            if r.total > 0 {
                info.push_str(&format!(
                    "  {}",
                    meter(100. * r.verified as f64 / r.total as f64, 7)
                ));
            }
            info.push_str(&format!("  {}", r.counts()));
        } else if width >= 78 && r.total > 0 && r.state() != WorkState::Running {
            // Keep the count when activity leaves too little room for the meter.
            info = format!("{timing}  {}/{} receipts  {action}", r.verified, r.total);
        }
        // A recovery record gives an update and recheck time, not the
        // start or predicted finish of this particular repair stage.
        let clocks = "Elapsed —  ETA —  ";
        if !repairs && width >= 32 + clocks.chars().count() + info.chars().count() {
            info.insert_str(0, clocks);
        }
        Item {
            bar: None,
            group: Group::Queue,
            key: format!("recovery:{}", e.epoch),
            rows: vec![row("Check", &r.stage_name(), &info)],
            tint: r.tint(),
            detail: self.details(e),
        }
    }

    fn storage_step(&self, e: &Epoch) -> Option<String> {
        use storage::Phase::*;
        for row in self.storage.iter().filter(|r| r.epoch == e.epoch) {
            let action = match row.phase {
                Reserved | Uploading => "Finish scratch upload",
                Verifying | Parked => "Verify scratch custody",
                Evicting => "Finish local retirement",
                Installing | Restoring => "Finish restore",
                Restored | DeletePending | Deleting => "Confirm return and cleanup",
                _ => continue,
            };
            return Some(format!("{action} · {:?} {}", row.kind, size(row.bytes)));
        }
        None
    }

    fn ticket_step(&self, e: &Epoch) -> Option<String> {
        let t = self.repairs.get(&e.epoch).filter(|t| t.pending > 0)?;
        if t.replay_exit
            .as_deref()
            .is_some_and(|s| s.starts_with("Agent operator intervention"))
        {
            return Some(format!(
                "Operator intervention · diagnose --epoch {} --resume-command",
                e.epoch
            ));
        }
        if t.running {
            return Some("Repair in progress".into());
        }
        let recheck =
            (t.due > self.at).then(|| format!("Recheck in {}", duration(t.due - self.at)));
        if awaiting_release(t) {
            let mut step = format!("Review release · diagnose --epoch {}", e.epoch);
            if let Some(timer) = recheck {
                step.push_str(&format!(" · {timer}"));
            }
            return Some(step);
        }
        recheck
    }

    fn next_step(&self, e: &Epoch) -> String {
        if diagnostic_replay(e) {
            return self.diagnostic_summary(e);
        }
        if let Some(reason) = self.failures.get(&e.epoch) {
            return format!("Resolve status · {}", compact(reason));
        }
        if let Some(gate) = self.gates.iter().find(|g| {
            ["fit", "handoff"]
                .iter()
                .any(|k| g.starts_with(&format!("Gate {k}:{}   ", e.epoch)))
        }) {
            return compact(gate);
        }
        if let Some(owner) = &e.owner {
            if e.imported
                && !owner.remote
                && self
                    .local_claims()
                    .is_some_and(|claims| !claims.iter().any(|n| *n == e.epoch))
            {
                return "Review prior handoff".into();
            }
            return "Confirm prior exit and physical drain".into();
        }
        if let Some(step) = self.storage_step(e) {
            return step;
        }
        // The repair broker writes its recheck deadline into restart_after.
        // This timer never promises another replay attempt.
        if let Some(step) = self.ticket_step(e) {
            return step;
        }
        if e.restart_after > self.at && e.phase == Phase::Repair {
            return format!("Recheck in {}", duration(e.restart_after - self.at));
        }
        if e.restart_after > self.at {
            return format!("Retry in {}", duration(e.restart_after - self.at));
        }
        let route = &self.routes["lane_policy"][e.epoch.to_string()];
        if route["intent"]["state"] == "repair_local"
            && let Some(deadline) = route["intent"]["until"].as_i64().filter(|&d| d > self.at)
        {
            return format!(
                "Local repair window · {} left",
                duration(deadline - self.at)
            );
        }
        if self.repairs.get(&e.epoch).is_some_and(|t| t.pending > 0) {
            return "Review open repair ticket".into();
        }
        if e.held
            || matches!(
                e.phase,
                Phase::Attention | Phase::Repair | Phase::ValidateFix
            )
        {
            return compact(&e.reason);
        }
        if e.delivery_complete() {
            return "Archive + checksum verified".into();
        }
        if let Some(row) = self
            .storage
            .iter()
            .find(|s| s.epoch == e.epoch && s.phase == storage::Phase::RemoteOnly)
        {
            return format!("Restore {:?} from scratch before use", row.kind);
        }
        if e.imported && e.status.is_some() {
            return "Approve prior handoff".into();
        }
        if let Some(assigned) = self.routes["assigned"].as_array()
            && !assigned.iter().any(|n| *n == e.epoch)
        {
            return "Add epoch to approved assignment".into();
        }
        if e.inventory == "unknown" {
            return "Await authenticated inventory".into();
        }
        if e.reason.starts_with("Input qualification:") || e.reason.starts_with("Extend ownership")
        {
            return compact(&e.reason);
        }
        if let Some(reason) = self.start_gate(true) {
            return reason.into();
        }
        match e.phase {
            Phase::Planned | Phase::Preflight => "Check source and resource fit",
            Phase::Acquire => "Await download slot and resource fit",
            Phase::Warmup => "Check local snapshot and replay fit",
            Phase::LocalChecks => "Await delivery resources and staging",
            Phase::Reconcile if e.imported => "Qualify inputs and enroll replay",
            _ => return compact(&e.reason),
        }
        .into()
    }

    fn queued_item(&self, e: &Epoch, width: usize, repairs: bool) -> Item {
        let ticket = self.repairs.get(&e.epoch);
        let state = self.lane_state(e);
        let mut info = self.next_step(e);
        let mut detail = self.details(e);
        detail.insert(1, format!("Next   {info}"));
        if let Some(r) = ticket {
            let turns = format!("{} turn{}", r.turns, if r.turns == 1 { "" } else { "s" });
            if let Some(exit) = &r.replay_exit {
                info.push_str(&format!("  {exit}"));
            }
            if repairs {
                // Prioritize the live slot and JET:CAR, or the next step and
                // failure site. Ticket counts are always available in detail.
                info.push_str(&format!("  {} open  {turns}", r.pending));
            }
            detail.insert(
                1,
                format!(
                    "Ticket {}    {} request{}   {turns}   {} open",
                    clip(&label(&r.last), 36),
                    r.count,
                    if r.count == 1 { "" } else { "s" },
                    r.pending
                ),
            );
        }
        if let Some(minimums) = self.repair_minimums(e) {
            info = format!("{minimums}  {info}");
        }
        let mut bar = None;
        if width >= 72
            && let Some(position) = self.replay_position(e)
        {
            let meter = position.bar(width.saturating_sub(78).clamp(5, 21));
            info = format!("{}  {info}", meter.text);
            bar = Some(meter);
        }
        let row = if repairs {
            let name = if diagnostic_replay(e) {
                "Diagnostic replay"
            } else {
                e.phase.name()
            };
            columns(e.epoch, state.tag(), name, &info, width)
        } else {
            let (elapsed, remaining) = self.stage_times(e, state);
            let eta = remaining.map_or_else(|| "—".into(), duration);
            detail.insert(1, format!("Stage elapsed {elapsed}    ETA {eta}"));
            if width < 64 {
                let age = elapsed.split_whitespace().next().unwrap_or("—");
                let left = eta.split_whitespace().next().unwrap_or("—");
                info = format!("Age {age} ETA {left}  {info}");
            } else {
                let age = if width < 80 { "Age" } else { "Elapsed" };
                info = format!("{age} {elapsed}  ETA {eta}  {info}");
            }
            queue_columns(e.epoch, state.tag(), e.phase.name(), &info, width)
        };
        Item {
            bar,
            group: if repairs { Group::Other } else { Group::Queue },
            key: format!("epoch:{}", e.epoch),
            rows: vec![row],
            tint: self.replay_tint(e, state.tint()),
            detail,
        }
    }

    fn agent_activity(&self, e: &Epoch) -> Option<String> {
        let repair = self.repairs.get(&e.epoch).filter(|r| r.pending == 1)?;
        let activity = repair.activity.as_deref()?;
        if !repair.running && diagnostic_replay(e) && activity == "Waiting for diagnostic result" {
            let position = self
                .diagnostic_pct(e)
                .map_or_else(|| self.diagnostic_progress(e), pct);
            return Some(format!("E{} replay {} · review on exit", e.epoch, position));
        }
        Some(activity.to_owned())
    }

    fn ticket_item(
        &self,
        e: &Epoch,
        width: usize,
        column: Option<ActivityColumn>,
        repairs: bool,
    ) -> Item {
        let left = column.map_or(width, |c| c.left);
        // An admitted diagnostic already has a worker row with its live metrics.
        // Give its agent a distinct selection without adding a second worker.
        let agent_only = !repairs && diagnostic_replay(e);
        let mut item = if agent_only {
            let step = self
                .ticket_step(e)
                .or_else(|| self.replay_position(e).map(|p| p.summary()))
                .unwrap_or_default();
            Item {
                group: Group::Queue,
                key: format!("agent:{}", e.epoch),
                rows: vec![queue_columns(
                    e.epoch,
                    "Agent",
                    "Replay review",
                    &step,
                    left,
                )],
                tint: self.replay_tint(e, self.lane_state(e).tint()),
                bar: None,
                detail: self.details(e),
            }
        } else {
            self.queued_item(e, left, repairs)
        };
        if let Some(value) = self.agent_activity(e) {
            let value = compact(&value);
            if let Some(column) = column {
                column.append(&mut item.rows[0], &value);
            } else if !repairs {
                let tag = if agent_only {
                    "Agent"
                } else {
                    self.lane_state(e).tag()
                };
                let meter = item
                    .bar
                    .as_ref()
                    .map_or(String::new(), |b| format!("{}  ", b.text));
                item.rows[0] = if width < 64 {
                    queue_columns(e.epoch, "", tag, &value, width)
                } else {
                    clip(&format!("{:<5}  {tag:<5}  {meter}{value}", e.epoch), width)
                };
            }
            item.detail.insert(1, format!("{ACTIVITY}   {value}"));
        }
        item
    }

    pub(super) fn lanes(&self, width: usize) -> List {
        let mut totals = LocalTotals::default();
        // Use the same stage estimate as the ETA column, before rounding or clipping.
        let mut active: Vec<_> = self
            .active()
            .into_iter()
            .map(|e| {
                let (item, remaining) = self.live_item(e, width, &mut totals);
                let key = (item.group, remaining.is_none(), remaining, e.epoch);
                (key, item)
            })
            .collect();
        active.sort_unstable_by_key(|(key, _)| *key);
        let mut items: Vec<_> = active.into_iter().map(|(_, item)| item).collect();
        items.extend(self.transfers(width));
        // Running checks and dispatch candidates precede archived reviews.
        let mut pending: Vec<_> = self
            .epochs
            .iter()
            .filter(|e| {
                self.waiting(e)
                    || (self.in_scope(e)
                        && diagnostic_replay(e)
                        && self.open_ticket(e)
                        && self.agent_activity(e).is_some())
            })
            .collect();
        let queue_activity = pending
            .iter()
            .filter_map(|e| self.agent_activity(e))
            .map(|s| s.chars().count())
            .max()
            .and_then(|longest| ActivityColumn::fit(width, longest));
        pending.sort_by_key(|e| {
            let work = self.recovery.get(&e.epoch);
            let managed = !e.held
                && e.owner.is_none()
                && !ready(e)
                && !self.failures.contains_key(&e.epoch)
                && (self.routes["lane_policy"][e.epoch.to_string()]["intent"]["state"]
                    == "dispatch"
                    || (!e.imported
                        && matches!(
                            e.phase,
                            Phase::Planned
                                | Phase::Preflight
                                | Phase::Acquire
                                | Phase::Warmup
                                | Phase::LocalChecks
                        )));
            let rank = if work.is_some_and(|r| r.state() == WorkState::Running)
                || self.repairs.get(&e.epoch).is_some_and(|t| t.running)
            {
                0
            } else if managed || self.open_ticket(e) {
                1
            } else if work.is_some_and(|r| r.state() == WorkState::Reviewed) {
                4
            } else if work.is_some() {
                2
            } else {
                3
            };
            (
                rank,
                work.map(Recovery::state),
                work.map_or(0, |r| r.due.max(0)),
                e.epoch,
            )
        });
        items.extend(pending.into_iter().map(|e| {
            if let Some(r) = self.recovery.get(&e.epoch) {
                self.recovery_item(e, r, queue_activity.map_or(width, |c| c.left), false)
            } else {
                self.ticket_item(e, width, queue_activity, false)
            }
        }));
        items.extend(self.corrupt_epochs.iter().map(|&epoch| Item {
            bar: None,
            group: Group::Queue,
            key: format!("gate:merge-corruption:{epoch}"),
            rows: vec![clip(&corruption_alert(epoch), width)],
            tint: Color::Red,
            detail: vec![
                corruption_alert(epoch),
                "Press h for a chat handoff, then y to copy it in tmux.".into(),
                format!("CLI   r2-handoff --epoch {epoch}"),
            ],
        }));
        items.extend(self.gates.iter().map(|g| Item {
            bar: None,
            group: Group::Queue,
            key: format!("gate:{g}"),
            rows: vec![clip(&compact(g), width)],
            tint: CORAL,
            detail: vec![g.clone()],
        }));
        let header = Metrics::header(width);
        List {
            header: clip(&header, width),
            queue_activity,
            local_total: totals.row(width),
            items,
            empty: "No active work or pending epochs.",
        }
    }

    pub(super) fn repair_list(&self, width: usize) -> List {
        let (open, other): (Vec<_>, Vec<_>) = self
            .epochs
            .iter()
            .filter(|e| {
                self.in_scope(e)
                    && !self.recovery.contains_key(&e.epoch)
                    && ((e.held && !admitted(e))
                        || matches!(
                            e.phase,
                            Phase::Repair | Phase::Attention | Phase::ValidateFix
                        )
                        || self.repairs.contains_key(&e.epoch)
                        || self.requests.contains_key(&e.epoch))
            })
            .partition(|e| self.open_ticket(e));
        let longest = open
            .iter()
            .chain(&other)
            .filter_map(|e| self.agent_activity(e))
            .map(|s| s.chars().count())
            .max()
            .unwrap_or_default();
        let column = ActivityColumn::fit(width, longest);
        let left = column.map_or(width, |c| c.left);
        let mut header = columns("Epoch", "State", "Repair", "Timing / next step", left);
        if let Some(column) = column {
            column.append(&mut header, ACTIVITY);
        }
        let queued = |e: &Epoch| self.ticket_item(e, width, column, true);
        // Keep running checks first. Open incidents must not disappear below
        // pages of historical import reviews and scheduled rechecks.
        let recovery = self.recovery_rows();
        let running = recovery.partition_point(|(_, r)| r.state() == WorkState::Running);
        let mut items: Vec<_> = recovery
            .into_iter()
            .map(|(e, r)| Item {
                group: Group::Other,
                ..self.recovery_item(e, r, left, true)
            })
            .collect();
        items.splice(running..running, open.into_iter().map(queued));
        items.extend(other.into_iter().map(queued));
        List {
            header,
            queue_activity: None,
            local_total: None,
            items,
            empty: "No open incidents or repair history.",
        }
    }
}

#[cfg(test)]
mod metric_tests {
    use super::*;

    #[test]
    fn worker_values_start_at_their_headings_across_width_changes() {
        let metrics = Metrics {
            epoch: "7",
            state: "Run",
            stage: "Go",
            elapsed: "1s",
            eta: "2m",
            disk: "3B",
            ram: "4B",
            snapshot: "5B",
            car: "6B",
            jet: "8B",
            ratio: "0.9x",
            anon: "—",
            file: "0B",
            tps: "123",
            sps: "0.25",
            progress: "50%",
            ..Default::default()
        };
        for width in 27..=200 {
            let heading = Metrics::header(width);
            let row = metrics.row(width);
            assert!(heading.chars().count() <= width && row.chars().count() <= width);
            for (name, value) in [
                ("Ep", metrics.epoch),
                ("Mode", metrics.state),
                ("State", metrics.state),
                ("Stage", metrics.stage),
                ("Elapsed", metrics.elapsed),
                ("Age", metrics.elapsed),
                ("ETA", metrics.eta),
                ("Disk", metrics.disk),
                ("RAM", metrics.ram),
                ("Snapshot", metrics.snapshot),
                (".car", metrics.car),
                (".jet", metrics.jet),
                ("JET:CAR", metrics.ratio),
                ("Anon", metrics.anon),
                ("File", metrics.file),
                ("TPS", metrics.tps),
                ("Slots/s", metrics.sps),
                ("Progress", metrics.progress),
                ("Done", metrics.progress),
            ] {
                if let Some((prefix, _)) = heading.split_once(name) {
                    assert_eq!(
                        row.split_once(value).map(|(s, _)| s.chars().count()),
                        Some(prefix.chars().count()),
                        "{width} {name}: {heading} | {row}"
                    );
                }
            }
        }
    }

    fn reporting_failure() -> Result<(View, Epoch)> {
        let dir = tempfile::tempdir()?;
        let cfg = state::Campaign::new("test-node".into(), 289, 289, dir.path().join("data"))?;
        let db = State::open(&dir.path().join("state"), Some(cfg), true)?;
        state::put(
            &db.conn,
            "status_failures",
            &BTreeMap::from([(289, "status update rejected")]),
        )?;
        let mut v = View::read(&db)?;
        v.controller = Some(1);
        v.owners_checked = Some(v.at);
        v.mode = "EXECUTE";
        let mut e = Epoch::new(289, v.at - 100);
        e.phase = Phase::Generate;
        e.operation = Some(Uuid::new_v4());
        e.owner = Some(state::Owner {
            host: v.node.clone(),
            unit: "guard.scope".into(),
            boot: "boot".into(),
            iid: "iid".into(),
            pid: 123,
            ticks: 42,
            cgroup: "/guard".into(),
            exe: "guardian".into(),
            ram: 4 * planner::GB,
            cpus: "0".into(),
            phase: Phase::Warmup.name().into(),
            observed: v.at - 50,
            matched: true,
            remote: false,
        });
        e.sample.at = v.at;
        e.sample.slot = Some(289 * planner::SLOTS + 12_960);
        e.sample.target = Some(290 * planner::SLOTS - 1);
        e.sample.tps = Some(1234.);
        e.sample.sps = Some(3.5);
        e.sample.resident = 15 * planner::GB;
        e.sample.ram = Some(4 * planner::GB);
        Ok((v, e))
    }

    #[test]
    fn guardian_reads_are_visible_without_replay_or_transfer_credit() -> Result<()> {
        let (v, mut e) = reporting_failure()?;
        e.private_tail = Some(crate::replay::PrivateTail {
            through: 290,
            index_and_log_bytes: 123,
        });
        e.sample.target = Some(291 * planner::SLOTS - 1);
        e.sample.jet_bytes = Some(planner::GB);
        e.car_bytes = 8 * planner::GB;
        e.sample.tx = Some(570);
        e.sample.bps = Some(3_000_000.);
        for (phase, archive, name) in [
            (Phase::Acquire, None, "Check snapshot"),
            (Phase::Warmup, None, "Check snapshot"),
            (Phase::Warmup, Some(289), "Check 289 JET"),
            (Phase::Generate, Some(290), "Check 290 JET"),
        ] {
            e.phase = phase;
            let acquire = phase == Phase::Acquire;
            e.sample.verifying_since = acquire.then_some(v.at - 15);
            e.sample.bytes = acquire.then_some(2 * planner::GB);
            e.sample.total = acquire.then_some(8 * planner::GB);
            e.sample.local_scan = Some(state::LocalScan {
                archive,
                read: 2 * planner::GB,
                total: 8 * planner::GB,
                since: v.at - 15,
            });
            for width in [55, 77, 120, 160, 216] {
                let mut totals = LocalTotals::default();
                let (item, eta) = v.live_item(&e, width, &mut totals);
                let row = &item.rows[0];
                assert!(row.chars().count() <= width);
                assert!(row.contains("R2!") && row.contains(name), "{row}");
                assert!(row.contains("2.0GB / 8.0GB read"), "{row}");
                assert!(eta.is_none() && item.bar.is_none());
                let detail = item.detail.join(" ");
                assert!(detail.contains("Stage elapsed 15s    ETA —"));
                assert!(detail.contains("2,000,000,000 / 8,000,000,000 bytes"));
                assert_eq!(detail.matches("2.0GB / 8.0GB").count(), 1);
                for hidden in [
                    "Checksum pending",
                    "MB/s",
                    "3.50",
                    "1,234",
                    "570 tx",
                    "Slot ",
                ] {
                    assert!(
                        !row.contains(hidden) && !detail.contains(hidden),
                        "{detail}"
                    );
                }
                assert_eq!(totals.rates, [None, None]);
                assert_eq!(totals.written, 0);
                assert_eq!(totals.bytes[1], Some(4 * planner::GB));
                if width < 135 {
                    assert!(!totals.partial);
                }
            }
        }
        Ok(())
    }

    #[test]
    fn local_read_counters_require_a_fresh_matching_guardian_and_file() -> Result<()> {
        let (mut v, mut e) = reporting_failure()?;
        e.sample.local_scan = Some(state::LocalScan {
            archive: Some(e.epoch),
            read: 128,
            total: 512,
            since: v.at - 5,
        });
        let visible = |v: &View, e: &Epoch| {
            let (item, _) = v.live_item(e, 160, &mut LocalTotals::default());
            let counts = "128B / 512B read";
            assert_eq!(
                item.rows[0].contains(counts),
                item.detail.join(" ").contains(counts)
            );
            item.rows[0].contains(counts)
        };
        assert!(visible(&v, &e));
        for corrupt in [
            |e: &mut Epoch| e.owner.as_mut().unwrap().matched = false,
            |e: &mut Epoch| e.owner.as_mut().unwrap().remote = true,
            |e: &mut Epoch| e.owner.as_mut().unwrap().host = "other".into(),
            |e: &mut Epoch| e.operation = None,
            |e: &mut Epoch| e.held = true,
            |e: &mut Epoch| e.sample.at += 1,
            |e: &mut Epoch| e.sample.local_scan.as_mut().unwrap().archive = Some(290),
            |e: &mut Epoch| e.sample.local_scan.as_mut().unwrap().read = 513,
            |e: &mut Epoch| e.sample.local_scan.as_mut().unwrap().since += 6,
        ] {
            let mut other = e.clone();
            corrupt(&mut other);
            assert!(!visible(&v, &other));
        }
        v.at += 181;
        v.owners_checked = Some(v.at);
        assert!(!visible(&v, &e));
        e.sample.at = v.at;
        v.controller = None;
        assert!(!visible(&v, &e));
        Ok(())
    }

    #[test]
    fn diagnostic_meter_uses_applied_slot_without_an_incident_marker() -> Result<()> {
        let (v, mut e) = reporting_failure()?;
        let first = e.epoch * planner::SLOTS;
        e.phase = Phase::Repair;
        e.sample.slot = Some(first + 300_000);
        e.sample.execution = Some(state::ExecutionSample {
            at: v.at,
            current: e.sample.slot,
            applied: Some(first + planner::SLOTS / 2 - 1),
        });
        let row = |e: &Epoch| v.live_item(e, 216, &mut LocalTotals::default()).0;
        let i = row(&e);
        assert!(
            i.rows[0].contains(&format!("{} 50.0%  Slot ", meter(50., 21))),
            "{:?}",
            i.rows
        );
        assert!(!i.rows[0].contains('|'));
        e.sample.execution.as_mut().unwrap().applied = None;
        assert!(row(&e).bar.is_none());
        e.sample.execution = None;
        assert!(row(&e).bar.is_some());
        e.sample.target = Some(first);
        assert!(row(&e).bar.is_none());
        Ok(())
    }

    #[test]
    fn progress_bars_use_fresh_stage_counters_even_before_the_next_plan() -> Result<()> {
        let (v, mut e) = reporting_failure()?;
        let item = |e: &Epoch, w| v.live_item(e, w, &mut LocalTotals::default()).0;
        e.phase = Phase::LocalChecks;
        e.sample.local_playback = Some(engine::local_playback::example(v.at));
        for w in 70..=240 {
            let i = item(&e, w);
            let row = &i.rows[0];
            assert!(row.chars().count() <= w);
            if w >= 150 {
                assert!(row.contains("80.8%") && i.bar.is_some(), "{w} {row}");
            }
        }
        e.phase = Phase::Upload;
        e.archive_bytes = 1000;
        e.sample.total = Some(1000);
        e.sample.bytes = Some(700);
        assert!(item(&e, 216).rows[0].contains("70.0%"));
        e.phase = Phase::Readback;
        e.sample.bytes = Some(150);
        assert!(item(&e, 216).rows[0].contains("15.0%"));
        e.sample.total = Some(900);
        assert!(item(&e, 216).bar.is_none());
        e.sample.total = Some(1000);
        e.phase = Phase::Playback;
        assert!(item(&e, 216).bar.is_none());
        e.phase = Phase::LocalChecks;
        e.sample.at -= 46;
        assert!(item(&e, 216).bar.is_none());
        Ok(())
    }

    #[test]
    fn host_rates_include_replay_diagnostics_and_each_delivery_rate_once() -> Result<()> {
        let (mut v, production) = reporting_failure()?;
        v.failures.clear();
        let mut diagnostic = production.clone();
        diagnostic.phase = Phase::Repair;
        diagnostic.sample.tps = Some(4567.);
        diagnostic.sample.sps = Some(1.75);
        let mut reader = production.clone();
        reader.archive_bytes = 200 * planner::GB;
        reader.sample.tps = Some(99.); // A playback estimate must replace this value.
        reader.sample.sps = None;
        reader.sample.delivery_pace = Some(engine::public_playback::example(
            reader.operation.unwrap(),
            v.at,
        ));
        reader.sample.local_playback = Some(engine::local_playback::example(v.at));
        reader.sample.bytes = Some(reader.archive_bytes / 2);
        reader.sample.total = Some(reader.archive_bytes);
        reader.sample.readback_clock = Some(state::ReadbackClock {
            observed_at: v.at,
            elapsed_ms: 600_000,
        });
        for (phase, expected) in [
            (Phase::LocalChecks, 120_000_000. * 1050. / 1300. / 900.),
            (Phase::Playback, 120_000_000. / 1800.),
            (Phase::Readback, 100_000.),
            (Phase::Commit, 1_200_000.),
        ] {
            reader.phase = phase;
            if phase == Phase::Commit {
                reader.sample.final_check = Some(engine::final_check::example(&reader, v.at));
            }
            let mut totals = LocalTotals::default();
            for e in [&production, &diagnostic, &reader] {
                v.live_item(e, 216, &mut totals);
            }
            assert_eq!(totals.lanes, 3);
            assert!((totals.rates[0].unwrap() - (1234. + 4567. + expected)).abs() < 0.001);
            let expected_slots = 5.25 + planner::SLOTS as f64 * expected / 120_000_000.;
            assert!((totals.rates[1].unwrap() - expected_slots).abs() < 0.001);
            assert!(totals.estimated_tps && totals.estimated_sps);
            let total = totals.row(216).unwrap();
            let expected_tps = format!("~{:.0}", 5801. + expected);
            assert!(
                total.replace(',', "").contains(&expected_tps),
                "{phase:?} missing {expected_tps} in {total}"
            );
            assert!(
                total
                    .replace(',', "")
                    .contains(&format!("~{expected_slots:.2}")),
                "{total}"
            );
        }
        reader.phase = Phase::Readback;
        let mut totals = LocalTotals::default();
        for e in [&production, &diagnostic, &reader] {
            v.live_item(e, 110, &mut totals);
        }
        assert!(totals.row(110).unwrap().contains("~105801"));
        Ok(())
    }

    #[test]
    fn delivery_slots_are_independent_of_transaction_availability() -> Result<()> {
        let (mut v, mut e) = reporting_failure()?;
        v.failures.clear();
        e.phase = Phase::LocalChecks;
        e.archive_bytes = 200 * planner::GB;
        e.sample.jet_bytes = Some(e.archive_bytes);
        e.sample.tps = None;
        e.sample.sps = None;
        e.sample.local_playback = Some(engine::local_playback::example(v.at));
        let row = |e: &Epoch| v.live_item(e, 216, &mut LocalTotals::default()).0;
        let mut totals = LocalTotals::default();
        let (local, _) = v.live_item(&e, 216, &mut totals);
        assert!(local.rows[0].contains("~387.69"));
        assert!(local.detail.join(" ").contains("~387.69 slots/s"));
        assert!(!totals.estimated_tps && totals.estimated_sps);
        assert_eq!(totals.rates[0], None);
        assert!(totals.row(216).unwrap().contains("~387.69"));
        e.sample.local_playback = Some(state::LocalPlayback::Unavailable);
        assert!(e.delivery_rates(v.at).is_none());
        e.phase = Phase::Readback;
        e.sample.total = Some(e.archive_bytes);
        e.sample.bytes = Some(20 * planner::GB);
        e.sample.readback_clock = Some(state::ReadbackClock {
            observed_at: v.at,
            elapsed_ms: 200_000,
        });
        assert_eq!(e.delivery_rates(v.at), Some((None, 216.)));
        assert!(row(&e).rows[0].contains("~216.00"));
        e.sample.delivery_pace = Some(engine::public_playback::example(e.operation.unwrap(), v.at));
        let readback = &row(&e).rows[0];
        assert!(
            readback.contains("~60,000") && readback.contains("~216.00"),
            "{readback}"
        );
        for change in [
            |e: &mut Epoch| e.held = true,
            |e: &mut Epoch| e.imported = true,
            |e: &mut Epoch| e.sample.total = Some(100),
            |e: &mut Epoch| e.sample.at -= 46,
            |e: &mut Epoch| e.sample.bytes = Some(e.archive_bytes + 1),
            |e: &mut Epoch| e.sample.readback_clock = None,
            |e: &mut Epoch| e.sample.readback_clock.as_mut().unwrap().elapsed_ms = 0,
            |e: &mut Epoch| e.owner.as_mut().unwrap().remote = true,
            |e: &mut Epoch| e.owner.as_mut().unwrap().matched = false,
            |e: &mut Epoch| e.operation = Some(Uuid::new_v4()),
            |e: &mut Epoch| e.phase = Phase::Acquire,
        ] {
            let mut bad = e.clone();
            change(&mut bad);
            assert_eq!(bad.delivery_rates(v.at), None);
        }
        Ok(())
    }

    #[test]
    fn untimed_readback_waits_for_real_hash_progress_and_expires() -> Result<()> {
        let (mut old, mut e) = reporting_failure()?;
        let (mut v, _) = reporting_failure()?;
        old.failures.clear();
        v.failures.clear();
        // The two database fixtures can be opened on opposite sides of a
        // second boundary. Move the owner observation with the view clock.
        v.at = old.at;
        v.owners_checked = old.owners_checked;
        e.phase = Phase::Readback;
        e.archive_bytes = 200 * planner::GB;
        e.sample.total = Some(e.archive_bytes);
        e.sample.jet_bytes = Some(e.archive_bytes);
        e.sample.delivery_pace = Some(engine::public_playback::example(e.operation.unwrap(), v.at));
        e.sample.bytes = Some(10 * planner::GB);
        e.sample.bps = Some(0.);
        e.sample.at = v.at - 10;
        old.epochs = vec![e.clone()];
        e.sample.at = v.at;
        v.epochs = vec![e.clone()];
        v.track_readback(&old);
        let row = |v: &View, e: &Epoch| v.live_item(e, 216, &mut LocalTotals::default()).0;
        assert!(row(&v, &e).rows[0].contains("Awaiting hash checkpoint"));
        assert_eq!(v.stage_times(&e, LaneState::Publishing).1, None);
        assert!(v.lane_rates(&e).sps.is_none());

        e.sample.bytes = Some(20 * planner::GB);
        e.sample.bps = Some(1_000_000_000.);
        v.epochs[0] = e.clone();
        v.track_readback(&old);
        assert_eq!(v.epochs[0], e);
        assert_eq!(v.stage_times(&e, LaneState::Publishing).1, Some(900));
        // A new viewer can use the controller's persisted checkpoint before
        // it has seen an advance of its own.
        let mut tracked = e.clone();
        tracked.track_readback(&old.epochs[0], v.at);
        assert!(old.readback_at.is_empty());
        assert_eq!(old.readback_estimate(&tracked).unwrap().1, Some(900));
        let checked = old.owners_checked.take();
        assert!(old.readback_estimate(&tracked).is_none());
        old.owners_checked = checked;
        let mut totals = LocalTotals::default();
        let (item, _) = v.live_item(&e, 216, &mut totals);
        for expected in ["~120,000", "~432.00", "~200.0MB/s", "15m 00s"] {
            assert!(item.rows[0].contains(expected), "{:?}", item.rows);
        }
        assert_eq!(totals.rates, [Some(120_000.), Some(432.)]);
        assert!(item.detail.join(" ").contains("~432.00 slots/s"));

        let original = v.at;
        for _ in 0..19 {
            std::mem::swap(&mut old, &mut v);
            v.at = old.at + 10;
            v.owners_checked = Some(v.at);
            e.sample.at = v.at;
            e.sample.bps = Some(0.);
            v.epochs[0] = e.clone();
            v.track_readback(&old);
            assert_eq!(v.readback_at[&e.epoch], original);
        }
        assert!(v.readback_estimate(&e).is_none());
        assert!(row(&v, &e).rows[0].contains("Awaiting hash checkpoint"));
        assert_eq!(v.stage_times(&e, LaneState::Publishing).1, None);
        e.sample.bytes = Some(21 * planner::GB);
        v.epochs[0] = e.clone();
        v.track_readback(&old);
        assert!(v.readback_estimate(&e).is_some());
        e.sample.readback_clock = Some(state::ReadbackClock {
            observed_at: v.at,
            elapsed_ms: 210_000,
        });
        v.epochs[0] = e.clone();
        v.track_readback(&old);
        assert!(v.readback_at.is_empty());
        assert_eq!(v.lane_rates(&e).sps, Some(216.));
        Ok(())
    }

    #[test]
    fn untimed_readback_never_bridges_a_change_of_owner_or_stage() -> Result<()> {
        let (v, mut e) = reporting_failure()?;
        e.phase = Phase::Readback;
        e.archive_bytes = 200 * planner::GB;
        e.sample.jet_bytes = Some(e.archive_bytes);
        e.sample.total = Some(e.archive_bytes);
        e.sample.delivery_pace = Some(engine::public_playback::example(e.operation.unwrap(), v.at));
        e.sample.bytes = Some(20 * planner::GB);
        let mut old = e.clone();
        old.sample.at -= 10;
        old.sample.bytes = Some(19 * planner::GB);
        assert_eq!(e.readback_advance(&old, None, v.at), Some(v.at));
        let mut other = old.clone();
        let mut pace = serde_json::to_value(&other.sample.delivery_pace)?;
        pace["uploader"][1] = serde_json::json!(26);
        other.sample.delivery_pace = serde_json::from_value(pace)?;
        assert_eq!(e.readback_advance(&other, Some(v.at - 20), v.at), None);
        for change in [
            |x: &mut Epoch| x.held = true,
            |x: &mut Epoch| x.imported = true,
            |x: &mut Epoch| x.operation = Some(Uuid::new_v4()),
            |x: &mut Epoch| x.owner.as_mut().unwrap().iid.push('2'),
            |x: &mut Epoch| x.owner.as_mut().unwrap().ticks += 1,
            |x: &mut Epoch| x.owner.as_mut().unwrap().matched = false,
            |x: &mut Epoch| x.owner.as_mut().unwrap().remote = true,
            |x: &mut Epoch| x.since -= 1,
            |x: &mut Epoch| x.sample.at -= 46,
            |x: &mut Epoch| x.phase = Phase::Upload,
            |x: &mut Epoch| x.sample.delivery_pace = None,
            |x: &mut Epoch| x.sample.total = Some(1),
            |x: &mut Epoch| x.sample.jet_bytes = None,
            |x: &mut Epoch| x.sample.bytes = Some(0),
            |x: &mut Epoch| x.sample.bytes = Some(x.archive_bytes + 1),
        ] {
            let mut bad = old.clone();
            change(&mut bad);
            assert_eq!(e.readback_advance(&bad, Some(v.at - 20), v.at), None);
        }
        assert_eq!(old.readback_advance(&e, None, v.at), None);
        Ok(())
    }

    #[test]
    fn upload_shows_bytes_only_and_does_not_dilute_replay_totals() -> Result<()> {
        let (mut v, mut replay) = reporting_failure()?;
        v.failures.clear();
        replay.sample.memory = Some(crate::memory::Usage {
            current: 4 * planner::GB,
            anon: planner::GB,
            file: 2 * planner::GB,
            working: 2 * planner::GB,
            peak_working: 2 * planner::GB,
        });
        let mut e = replay.clone();
        e.epoch += 1;
        e.phase = Phase::Upload;
        e.archive_bytes = 200 * planner::GB;
        e.car_bytes = 480 * planner::GB;
        e.sample.jet_bytes = Some(e.archive_bytes);
        e.sample.total = Some(e.archive_bytes);
        e.sample.bytes = Some(20 * planner::GB);
        // Leave raw replay rates in the sample and try both generations of controller.
        for pace in [
            None,
            Some(engine::public_playback::example(e.operation.unwrap(), v.at)),
        ] {
            e.sample.delivery_pace = pace;
            for bps in [None, Some(0.), Some(100_000_000.)] {
                e.sample.bps = bps;
                assert!(e.delivery_rates(v.at).is_none());
                let mut totals = LocalTotals::default();
                let (item, _) = v.live_item(&e, 216, &mut totals);
                let text = &item.rows[0];
                assert!(text.contains("10.0%") && text.contains("0.42x"), "{text}");
                if bps.is_some() {
                    assert!(text.contains(&throughput(bps)), "{text}");
                }
                let heading = Metrics::header(216);
                let columns = |name: &str| heading.split_once(name).unwrap().0.chars().count();
                let cells: String = text
                    .chars()
                    .take(columns("Progress"))
                    .skip(columns("TPS"))
                    .collect();
                assert_eq!(cells.split_whitespace().collect::<Vec<_>>(), ["—", "—"]);
                let detail = item.detail.join(" ");
                assert!(
                    !detail.contains(" tx/s")
                        && !detail.contains(" slots/s")
                        && !detail.contains("~TPS"),
                    "{detail}"
                );
                assert_eq!(totals.rates, [None, None]);
                assert!(!totals.partial);
                v.live_item(&replay, 216, &mut totals);
                assert_eq!(totals.rates, [Some(1234.), Some(3.5)]);
                assert_eq!(totals.bytes[1], Some(8 * planner::GB));
                let footer = totals.row(216).unwrap();
                assert!(
                    footer.contains("2 local")
                        && !footer.contains("partial")
                        && !footer.contains('~'),
                    "{footer}"
                );
            }
        }
        Ok(())
    }

    #[test]
    fn equivalent_rates_keep_estimate_markers_and_column_boundaries() {
        assert_eq!(fit_rate("~4,320.00", 9), "~4,320.00");
        assert_eq!(fit_rate("~4,320.00", 7), "~4320.0");
        assert_eq!(fit_rate("~1,205,801", 9), "~1205801");
        assert_eq!(fit_rate("~1,205,801", 7), "~1.21e6");
        assert_eq!(fit_rate("~1,999.99", 7), "~2000.0");
    }

    #[test]
    fn stale_invalid_and_remote_rates_neither_add_work_nor_mark_a_total_estimated() -> Result<()> {
        let (v, production) = reporting_failure()?;
        let mut totals = LocalTotals::default();
        v.live_item(&production, 216, &mut totals);
        let mut other = production.clone();
        other.phase = Phase::Repair;
        other.sample.tps = Some(f64::NAN);
        other.sample.sps = Some(-1.);
        v.live_item(&other, 216, &mut totals);
        other = production.clone();
        other.owner.as_mut().unwrap().remote = true;
        v.live_item(&other, 216, &mut totals);
        other = production.clone();
        other.phase = Phase::Playback;
        other.sample.tps = None;
        other.sample.sps = None;
        other.sample.delivery_pace = Some(engine::public_playback::example(
            other.operation.unwrap(),
            v.at,
        ));
        other.sample.at -= 46;
        v.live_item(&other, 216, &mut totals);
        assert_eq!(totals.lanes, 3);
        assert_eq!(totals.rates, [Some(1234.), Some(3.5)]);
        assert!(!totals.estimated_tps && !totals.estimated_sps);
        assert!(totals.partial);
        let row = totals.row(216).unwrap();
        assert!(row.contains("1,234") && !row.contains('~'), "{row}");
        Ok(())
    }

    #[test]
    fn public_reader_estimates_are_labeled_fresh_and_never_count_as_replay() -> Result<()> {
        let (mut v, mut e) = reporting_failure()?;
        v.failures.clear();
        e.phase = Phase::Playback;
        e.archive_bytes = 200 * planner::GB;
        e.car_bytes = 480 * planner::GB;
        e.sample.jet_bytes = Some(e.archive_bytes);
        e.sample.tps = None;
        e.sample.sps = None;
        e.sample.delivery_pace = Some(engine::public_playback::example(e.operation.unwrap(), v.at));
        let row = |e: &Epoch, w| v.live_item(e, w, &mut LocalTotals::default());
        let mut totals = LocalTotals::default();
        let (item, eta) = v.live_item(&e, 216, &mut totals);
        assert_eq!(eta, Some(900));
        assert_eq!(totals.rates[0], e.delivery_rates(v.at).unwrap().0);
        assert_eq!(totals.rates[1], Some(240.));
        assert!(totals.estimated_tps && totals.estimated_sps);
        assert!(item.bar.is_some());
        let text = &item.rows[0];
        for s in [
            "~50.0% est · public playback",
            "~66,667",
            "~240.00",
            "0.42x",
        ] {
            assert!(text.contains(s), "{s} missing in {text}");
        }
        assert_eq!(v.progress(&e), "~50.0% est");
        for width in 70..=240 {
            let (item, _) = row(&e, width);
            assert!(item.rows[0].chars().count() <= width);
            if width >= 150 {
                assert!(item.rows[0].contains("~50.0%") && item.bar.is_some());
            }
        }
        e.sample.jet_bytes = Some(e.archive_bytes - 1);
        assert!(!row(&e, 216).0.rows[0].contains("0.42x"));
        e.sample.jet_bytes = Some(e.archive_bytes);
        let mut other = e.clone();
        other.operation = Some(Uuid::new_v4());
        assert!(row(&other, 216).0.bar.is_none());
        assert!(row(&other, 216).1.is_none());
        e.sample.at -= 46;
        assert!(row(&e, 216).0.bar.is_none());
        assert!(row(&e, 216).1.is_none());
        e.sample.at = v.at;
        e.owner.as_mut().unwrap().matched = false;
        assert!(row(&e, 216).1.is_none());
        e.owner.as_mut().unwrap().matched = true;
        e.phase = Phase::Readback;
        e.sample.bytes = Some(e.archive_bytes / 2);
        e.sample.total = Some(e.archive_bytes);
        e.sample.readback_clock = Some(state::ReadbackClock {
            observed_at: v.at,
            elapsed_ms: 600_000,
        });
        let read = &row(&e, 216).0.rows[0];
        assert!(
            read.contains("~100,000")
                && read.contains("~360.00")
                && read.contains("0.42x")
                && read.contains("50.0%")
                && !read.contains("~50.0%"),
            "{read}"
        );
        e.sample.readback_clock.as_mut().unwrap().observed_at -= 181;
        assert_eq!(e.delivery_rates(v.at), None);
        e.phase = Phase::LocalChecks;
        e.sample.local_playback = Some(engine::local_playback::example(v.at));
        assert!(e.delivery_rates(v.at).unwrap().0.unwrap() > 100000.);
        assert!(row(&e, 216).0.rows[0].contains("~387.69"));
        for phase in [Phase::Playback, Phase::Commit] {
            e.phase = phase;
            e.sample.final_check = Some(engine::final_check::example(&e, v.at));
            let (item, eta) = row(&e, 216);
            let txt = &item.rows[0];
            assert!(
                txt.contains("50.0%")
                    && !txt.contains("~50.0%")
                    && txt.contains("0.42x")
                    && txt.contains("~4,320.00"),
                "{txt}"
            );
            assert!(
                txt.contains(if phase == Phase::Commit {
                    "Final checksum"
                } else {
                    "Source recheck"
                }),
                "{txt}"
            );
            assert_eq!(eta, Some(50));
        }
        assert!(row(&e, 216).0.rows[0].contains("0.42x"));
        Ok(())
    }

    #[test]
    fn live_status_warning_preserves_counters_and_replay_marker() -> Result<()> {
        let (mut v, e) = reporting_failure()?;
        v.repairs.insert(
            289,
            Repair {
                mark: Some(crate::repair::ReplayMark {
                    slot: 289 * planner::SLOTS + 5,
                    estimated: false,
                    reproduced: false,
                    completed: false,
                    diagnostic_error: None,
                }),
                last: "prior".into(),
                activity: None,
                replay_exit: None,
                pending: 0,
                turns: 0,
                count: 1,
                running: false,
                reviewing: false,
                due: 0,
            },
        );
        for width in 16..=200 {
            let (item, _) = v.live_item(&e, width, &mut LocalTotals::default());
            assert_eq!(item.tint, GOLD);
            let row = &item.rows[0];
            assert!(row.chars().count() <= width && !row.contains('\n'));
            assert!(row.contains("289") && row.contains("R2!"), "{width} {row}");
        }
        let mut totals = LocalTotals::default();
        let (item, _) = v.live_item(&e, 160, &mut totals);
        let detail = item.detail.join(" ");
        assert!(detail.contains("R2 status update failed"));
        assert!(detail.contains("Status 289   status update rejected"));
        for field in ["Run R2!", "Generate", "1,234", "3.50", "15.0GB", "4.0GB"] {
            assert!(item.rows[0].contains(field), "{field} in {}", item.rows[0]);
        }
        let line = item.line("", 0, 160);
        assert!(
            line.spans
                .iter()
                .any(|s| s.content == "|" && s.style.fg == Some(Color::Green))
        );
        v.failures.clear();
        let mut baseline = LocalTotals::default();
        let (clear, _) = v.live_item(&e, 160, &mut baseline);
        assert_eq!(clear.tint, AQUA);
        assert!(!clear.rows[0].contains("R2!"));
        assert_eq!(
            item.rows[0].split_once("Generate").unwrap().1,
            clear.rows[0].split_once("Generate").unwrap().1
        );
        assert_eq!(totals.row(160), baseline.row(160));
        Ok(())
    }

    fn marked_diagnostic(update: &str) -> Result<View> {
        let (mut v, mut e) = reporting_failure()?;
        v.failures.clear();
        e.phase = Phase::Repair;
        e.car_bytes = 500 * planner::GB;
        e.sample.jet_bytes = Some(6 * planner::GB);
        v.epochs[0] = e;
        v.repairs.insert(
            289,
            Repair {
                activity: Some(update.into()),
                mark: Some(crate::repair::ReplayMark {
                    slot: 289 * planner::SLOTS + 5,
                    estimated: false,
                    reproduced: false,
                    completed: false,
                    diagnostic_error: None,
                }),
                last: "current".into(),
                replay_exit: Some("Agent continuing".into()),
                pending: 1,
                turns: 20,
                count: 1,
                running: false,
                reviewing: false,
                due: 0,
            },
        );
        Ok(v)
    }

    #[test]
    fn merged_repair_points_to_release_review_and_keeps_polling() -> Result<()> {
        let update = "Review release qualification";
        let mut v = marked_diagnostic(update)?;
        v.epochs[0].owner = None;
        v.epochs[0].operation = None;
        let t = v.repairs.get_mut(&289).unwrap();
        t.mark = None;
        t.due = v.at + 300;
        t.replay_exit = Some("Agent merged, awaiting release · Generate · exit 1".into());
        for width in [60, 100, 210] {
            for list in [v.lanes(width), v.repair_list(width)] {
                let item = &list.items[0];
                let detail = item.detail.join(" ");
                assert!(detail.contains("Next   Review release · diagnose --epoch 289"));
                assert!(detail.contains("Recheck in") && !detail.contains("--resume-command"));
                let row = &item.rows[0];
                assert!(row.chars().count() <= width);
                if width == 210 {
                    assert!(
                        row.contains("diagnose --epoch 289") && row.contains(update),
                        "{row}"
                    );
                }
            }
        }
        let t = v.repairs.get_mut(&289).unwrap();
        t.replay_exit = Some("Agent merged, awaiting release".into());
        t.due = v.at;
        assert_eq!(
            v.ticket_step(&v.epochs[0]).as_deref(),
            Some("Review release · diagnose --epoch 289")
        );
        v.failures.insert(289, "status update rejected".into());
        assert!(v.next_step(&v.epochs[0]).starts_with("Resolve status"));
        Ok(())
    }

    #[test]
    fn release_review_requires_one_idle_ticket_with_exact_status() -> Result<()> {
        let mut v = marked_diagnostic("Review release qualification")?;
        let t = v.repairs.get_mut(&289).unwrap();
        for label in [
            "Agent continuing",
            "Agent merged, awaiting release review",
            "Generate · Agent merged, awaiting release",
        ] {
            t.replay_exit = Some(label.into());
            assert!(!awaiting_release(t));
        }
        t.replay_exit = Some("Agent merged, awaiting release".into());
        for (pending, running, reviewing) in [
            (0, false, false),
            (2, false, false),
            (1, true, false),
            (1, false, true),
        ] {
            t.pending = pending;
            t.running = running;
            t.reviewing = reviewing;
            assert!(!awaiting_release(t));
        }
        Ok(())
    }

    #[test]
    fn diagnostic_rows_use_running_color_only_past_the_failure() -> Result<()> {
        let mut v = marked_diagnostic("Waiting for diagnostic result")?;
        let slot = v.repairs[&289].mark.unwrap().slot;
        // Both a historical completion and an input slot ahead of execution
        // must leave this attempt yellow until its applied position crosses.
        v.repairs
            .get_mut(&289)
            .unwrap()
            .mark
            .as_mut()
            .unwrap()
            .completed = true;
        for (applied, age, tint) in [
            (None, 0, GOLD),
            (Some(slot), 0, GOLD),
            (Some(slot + 1), 181, GOLD),
            (Some(slot + 1), 0, AQUA),
        ] {
            v.epochs[0].sample.execution = Some(state::ExecutionSample {
                at: v.at - age,
                current: Some(slot + 2),
                applied,
            });
            let lanes = v.lanes(200);
            assert!(lanes.items[0].rows[0].contains("Diag"));
            assert_eq!(lanes.items[0].tint, tint);
            assert_eq!(lanes.items[1].tint, tint);
            assert_eq!(v.lanes(60).items[0].tint, tint);
            assert_eq!(v.repair_list(200).items[0].tint, tint);
            assert_eq!(v.schedule_list(200).items[0].tint, tint);
        }
        // Passing a sampled estimate cannot confirm passage of the actual failure.
        v.repairs
            .get_mut(&289)
            .unwrap()
            .mark
            .as_mut()
            .unwrap()
            .estimated = true;
        assert_eq!(v.lanes(200).items[0].tint, GOLD);
        v.repairs
            .get_mut(&289)
            .unwrap()
            .mark
            .as_mut()
            .unwrap()
            .estimated = false;
        v.failures.insert(289, "status update rejected".into());
        assert_eq!(v.lanes(200).items[0].tint, CORAL);
        Ok(())
    }

    #[test]
    fn repairs_align_agent_activity_without_losing_live_diagnostics() -> Result<()> {
        let update = "Investigating account discrepancy while checking replay progress";
        assert_eq!(update.len(), 64);
        let mut v = marked_diagnostic(update)?;
        for width in [30, 80, 94, 115, 144, 200] {
            let list = v.repair_list(width);
            let item = &list.items[0];
            let row = &item.rows[0];
            assert!(
                list.header.chars().count() <= width && row.chars().count() <= width,
                "width {width}: {} | {row}",
                list.header
            );
            assert!(item.detail.join(" ").contains(update));
            if width < 94 {
                assert!(!list.header.contains("Agent activity"));
                continue;
            }
            let start = list
                .header
                .split_once("Agent activity")
                .unwrap()
                .0
                .chars()
                .count();
            assert!(
                row.contains("Slot ") && row.contains("JET:CAR 0.4x"),
                "{row}"
            );
            assert!(
                item.line("", 0, width)
                    .spans
                    .iter()
                    .any(|s| s.content == "|" && s.style.fg == Some(Color::Green))
            );
            let tail: String = row.chars().skip(start).collect();
            assert_eq!(tail, clip(update, width - start));
            assert_eq!(tail.ends_with('…'), width < 144);
        }
        let lanes = v.lanes(200);
        assert_eq!(lanes.items.len(), 2);
        assert_eq!(lanes.items[0].key, "epoch:289");
        assert!(!lanes.items[0].rows[0].contains(update));
        assert_eq!(lanes.items[1].key, "agent:289");
        assert!(lanes.items[1].rows[0].ends_with(update));
        assert!(lanes.items[1].bar.is_none());
        let totals = lanes.local_total;
        v.repairs.get_mut(&289).unwrap().activity = Some("Waiting for diagnostic result".into());
        let agent = &v.lanes(200).items[1].rows[0];
        assert!(
            agent.contains("E289 replay 3.0%")
                && agent.contains("review on exit")
                && agent.contains("Passed"),
            "{agent}"
        );
        v.repairs.get_mut(&289).unwrap().pending = 0;
        let lanes = v.lanes(200);
        assert_eq!(lanes.local_total, totals);
        assert_eq!(lanes.items.len(), 1);
        assert!(!lanes.heading(Group::Queue, 200).contains(ACTIVITY));
        let list = v.repair_list(200);
        assert!(list.header.contains("Agent activity"));
        assert!(!list.items[0].rows[0].contains(update));
        assert!(!list.items[0].detail.join(" ").contains(update));
        Ok(())
    }

    #[test]
    fn lanes_align_activity_in_queue_divider_and_scrolled_heading() -> Result<()> {
        let (mut v, mut e) = reporting_failure()?;
        v.failures.clear();
        e.phase = Phase::Repair;
        v.epochs[0] = e;
        let update = "Inspecting account discrepancy";
        v.repairs.insert(
            289,
            Repair {
                activity: Some(update.into()),
                mark: None,
                last: "current".into(),
                replay_exit: None,
                pending: 1,
                turns: 1,
                count: 1,
                running: false,
                reviewing: false,
                due: v.at + 60,
            },
        );
        for scroll in [0, 1] {
            let mut browser = Browser {
                index: 1,
                scroll,
                ..Default::default()
            };
            let screen: Vec<_> = browser
                .compose(&v, 180, 40)
                .iter()
                .map(|l| l.to_string())
                .collect();
            let header = screen.iter().find(|s| s.contains(ACTIVITY)).unwrap();
            assert_eq!(header.contains("Waiting & repair"), scroll == 0);
            let row = screen.iter().find(|s| s.contains(update)).unwrap();
            assert_eq!(
                header.split_once(ACTIVITY).unwrap().0.chars().count(),
                row.split_once(update).unwrap().0.chars().count()
            );
            assert!(row.contains("Agent") && row.contains("Recheck in"));
            browser.detail = true;
            let detail = browser
                .compose(&v, 100, 30)
                .iter()
                .map(|l| l.to_string())
                .collect::<Vec<_>>()
                .join("\n");
            assert!(detail.contains("Epoch 289") && detail.contains(update));
        }
        // On drain the queued epoch itself carries the update.
        v.epochs[0].operation = None;
        v.epochs[0].owner = None;
        let ticket = v.repairs.get_mut(&289).unwrap();
        ticket.replay_exit =
            Some("Agent continuing · Generate · exit 1 · last slot 124,848,005".into());
        ticket.mark = Some(crate::repair::ReplayMark {
            slot: 289 * planner::SLOTS + 5,
            estimated: false,
            reproduced: false,
            completed: false,
            diagnostic_error: None,
        });
        let wide = v.lanes(210);
        let row = &wide.items[0].rows[0];
        assert!(
            row.contains('|') && row.contains("last slot 124,848,005") && row.ends_with(update),
            "{row}"
        );
        for width in [30, 80, 94, 120, 200] {
            let list = v.lanes(width);
            assert_eq!(list.items.len(), 1);
            let item = &list.items[0];
            assert_eq!(item.key, "epoch:289");
            assert_eq!(item.group, Group::Queue);
            assert!(item.rows[0].contains("Inspecting"));
            assert!(item.rows[0].chars().count() <= width);
            assert!(item.detail.join(" ").contains(update));
        }
        v.repairs.get_mut(&289).unwrap().activity = None;
        let list = v.lanes(200);
        assert!(!list.heading(Group::Queue, 200).contains(ACTIVITY));
        assert!(!list.items[0].detail.join(" ").contains(update));
        Ok(())
    }

    #[test]
    fn status_failures_stay_red_without_confirmed_production() -> Result<()> {
        let (mut v, mut e) = reporting_failure()?;
        let red = |v: &View, e: &Epoch| {
            let (item, _) = v.live_item(e, 120, &mut LocalTotals::default());
            assert_eq!(item.tint, CORAL);
            assert!(!item.rows[0].contains("R2!"));
        };
        for phase in [Phase::Attention, Phase::Repair, Phase::External] {
            red(&v, &Epoch { phase, ..e.clone() });
        }
        let unconfirmed = |change: fn(&mut Epoch)| {
            let mut other = e.clone();
            change(&mut other);
            red(&v, &other);
        };
        unconfirmed(|e| e.held = true);
        unconfirmed(|e| e.imported = true);
        unconfirmed(|e| e.operation = None);
        unconfirmed(|e| e.owner = None);
        unconfirmed(|e| e.owner.as_mut().unwrap().remote = true);
        unconfirmed(|e| e.owner.as_mut().unwrap().matched = false);
        for at in [v.at - 181, v.at - 51, v.at + 1] {
            let mut stale = e.clone();
            stale.sample.at = at;
            red(&v, &stale);
        }
        for checked in [None, Some(v.at - 126)] {
            v.owners_checked = checked;
            red(&v, &e);
        }
        v.owners_checked = Some(v.at);
        v.controller = None;
        red(&v, &e);
        e.owner = None;
        e.operation = None;
        let queued = v.queued_item(&e, 120, false);
        assert_eq!(queued.tint, CORAL);
        assert!(queued.rows[0].contains("Resolve status"));
        Ok(())
    }

    #[test]
    fn jet_car_display_uses_the_replayed_car_as_denominator() {
        assert_eq!(jet_car_ratio(Some((100., 50))), "0.5x");
        assert_eq!(jet_car_ratio(Some((100., 100))), "1.0x");
        assert_eq!(jet_car_ratio(Some((100., 125))), "1.25x");
        assert_eq!(jet_car_ratio(Some((1_000., 1))), "<0.01x");
        assert_eq!(jet_car_ratio(Some((1., 1_000))), ">999x");
        assert_eq!(jet_car_ratio(Some((0., 5))), "—");
        assert_eq!(jet_car_ratio(Some((f64::NAN, 5))), "—");
        assert_eq!(jet_car_ratio(None), "—");
    }

    #[test]
    fn sizes_follow_replay_order_and_ratio_uses_unrounded_bytes() {
        let mut e = Epoch::new(275, 1);
        e.phase = Phase::Generate;
        e.car_bytes = 500_000_000_000;
        e.sample.slot = Some(275 * planner::SLOTS + 12_960 - 1);
        let jet = Some(6_000_000_000);
        assert_eq!(jet_car_ratio(planner::replay_sizes(&e, jet)), "0.4x");
        assert_eq!(jet_car_ratio(planner::replay_sizes(&e, Some(0))), "—");
        e.phase = Phase::Warmup;
        assert_eq!(jet_car_ratio(planner::replay_sizes(&e, jet)), "—");
        for w in [120, 135, 160, 212] {
            let line = Metrics::header(w);
            let cols: Vec<_> = line.split_whitespace().collect();
            assert!(
                cols.windows(4)
                    .any(|s| s == ["Snapshot", ".car", ".jet", "JET:CAR"]),
                "{line}"
            );
        }
        assert_eq!(grouped(105_000_001), "105,000,001");
        assert_eq!(rate(Some(10002.98), 0), "10,003");
        assert_eq!(rate(Some(3501.25), 2), "3,501.25");
    }
}
