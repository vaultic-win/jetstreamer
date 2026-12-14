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
    Repairing,
    Held,
    Repair,
    Waiting,
    Proof,
}

impl LaneState {
    fn tag(self) -> &'static str {
        match self {
            Self::Seen => "Seen",
            Self::External => "Ext",
            Self::Operation => "Op",
            Self::Publishing => "Pub",
            Self::Running => "Run",
            Self::Repairing => "Work",
            Self::Held => "Hold",
            Self::Repair => "Fix",
            Self::Waiting => "Wait",
            Self::Proof => "Proof",
        }
    }

    fn tint(self) -> Color {
        match self {
            Self::Seen | Self::Repair => GOLD,
            Self::Held => CORAL,
            Self::Waiting => TEXT,
            Self::Proof => MUTED,
            Self::Publishing => OK,
            Self::External | Self::Operation | Self::Running | Self::Repairing => AQUA,
        }
    }
}

struct Metrics<'a> {
    epoch: &'a str,
    state: &'a str,
    stage: &'a str,
    disk: &'a str,
    ram: &'a str,
    tps: &'a str,
    sps: &'a str,
    elapsed: &'a str,
    progress: &'a str,
}

impl Metrics<'_> {
    fn row(&self, width: usize) -> String {
        let stage_w = if width >= 86 { 16 } else { 12 };
        let mut row = format!(
            "{:>5}  {:<5} {:<stage_w$}",
            self.epoch,
            self.state,
            clip(self.stage, stage_w)
        );
        if width >= 50 {
            row.push_str(&format!(
                " {:>7} {:>7}",
                clip(self.disk, 7),
                clip(self.ram, 7)
            ));
        }
        if width >= 64 {
            row.push_str(&format!(
                " {:>6} {:>7}",
                clip(self.tps, 6),
                clip(self.sps, 7)
            ));
        }
        row.push_str(&format!(" {:>7}", clip(self.elapsed, 7)));
        if width >= 70 {
            row.push_str(&format!("  {}", self.progress));
        }
        clip(&row, width)
    }
    fn header(width: usize) -> String {
        Metrics {
            epoch: "Epoch",
            state: "State",
            stage: "Stage",
            disk: "Disk",
            ram: "RAM",
            tps: "TPS",
            sps: "Slots/s",
            elapsed: "Elapsed",
            progress: "Progress",
        }
        .row(width)
    }
}

fn columns(epoch: u64, state: &str, stage: &str, info: &str, width: usize) -> String {
    let stage_width = if width < 45 { 12 } else { 16 };
    clip(
        &format!(
            "{epoch:>5}  {state:<5}  {:<stage_width$}  {info}",
            clip(stage, stage_width)
        ),
        width,
    )
}

impl View {
    fn lane_state(&self, e: &Epoch) -> LaneState {
        if admitted(e) {
            if self.stale() || e.owner.is_some() && self.owners_checked.is_none() {
                LaneState::Seen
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
        } else if ready(e) && !e.prior_verified && !self.landed.contains_key(&e.epoch) {
            LaneState::Proof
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

    fn planned_slots(&self) -> Option<(usize, usize)> {
        let p = self
            .plan
            .as_ref()
            .filter(|p| (0..=70).contains(&self.at.saturating_sub(p.at)))?;
        let occupied = self.epochs.iter().filter(|e| e.operation.is_some()).count();
        Some((occupied, p.slots))
    }

    fn start_gate(&self) -> Option<&'static str> {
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
        } else if !self.stale()
            && self.owners_checked.is_some()
            && self
                .planned_slots()
                .is_some_and(|(used, slots)| slots > 0 && used == slots)
        {
            // The batch gate can clear between ticks without opening a lane.
            Some("All planned slots busy")
        } else if self
            .gates
            .iter()
            .any(|g| g.starts_with("Gate storage   Recheck capacity"))
        {
            Some("R2 batch")
        } else {
            None
        }
    }

    pub(super) fn capacity(&self) -> String {
        let (mut queued, mut held, mut proof) = (0, 0, 0);
        for e in self.epochs.iter().filter(|e| self.waiting(e)) {
            match self.lane_state(e) {
                LaneState::Proof => proof += 1,
                LaneState::Held => held += 1,
                _ => queued += 1,
            }
        }
        // The planner's slot count is an estimate. Missing or expired measurements
        // must never read as idle hardware, even when no operation is recorded.
        let idle = self.planned_slots().map_or_else(
            || "Idle unknown".to_string(),
            |(occupied, slots)| format!("Est. idle {}/{slots}", slots.saturating_sub(occupied)),
        );
        let gate = self.start_gate().unwrap_or("fit required");
        let disk = if self.routes["at"]
            .as_i64()
            .is_some_and(|t| (0..=70).contains(&self.at.saturating_sub(t)))
        {
            self.routes["after_reserves_bytes"]
                .as_u64()
                .map(|n| format!("  {} after reserves", size(n)))
        } else {
            None
        };
        let n = self.epochs.iter().filter(|e| admitted(e)).count();
        let label = if self.stale() { "last seen" } else { "active" };
        format!(
            "{n} {label}  {queued} queued  {held} held  {proof} pending proof  {idle} · {gate}{}",
            disk.unwrap_or_default()
        )
    }

    fn waiting(&self, e: &Epoch) -> bool {
        !admitted(e)
            && !self.storage_lane(e)
            && (e.held
                || e.owner.is_some()
                || self.failures.contains_key(&e.epoch)
                || self.recovery.contains_key(&e.epoch)
                || self.storage_step(e).is_some()
                || !(ready(e) && (e.prior_verified || self.landed.contains_key(&e.epoch))))
    }

    fn live_item(&self, e: &Epoch, width: usize) -> Item {
        let state = self.lane_state(e);
        let stale = state == LaneState::Seen;
        let (tps, sps, speed) = current_rates(e, self.at);
        let recent = e.sample.at > 0 && (0..=180).contains(&self.at.saturating_sub(e.sample.at));
        let measured = self
            .forecast(e)
            .and_then(|f| f.observed_pct(e))
            .filter(|_| recent);
        let name = self.row_phase(e);
        let verifying = e
            .sample
            .verifying_since
            .filter(|_| e.phase == Phase::Acquire);
        let since = verifying.unwrap_or(e.since);
        let elapsed = if !stale && since > 0 && since <= self.at {
            duration(self.at - since)
        } else {
            "—".into()
        };
        let current = recent && !stale && e.sample.at >= e.since;
        let disk = if current && !(e.imported && e.sample.resident == 0) {
            size(e.sample.resident)
        } else {
            "—".into()
        };
        let ram = e
            .sample
            .ram
            .filter(|_| current)
            .map(size)
            .unwrap_or_else(|| "—".into());
        let mut progress = if stale {
            "Owner stale".to_owned()
        } else if verifying.is_some() {
            "Checksum pending".into()
        } else if let Some(n) = measured.filter(|_| current) {
            let bar = width
                .saturating_sub(if width >= 86 { 77 } else { 73 })
                .min(21);
            if bar >= 2 {
                format!("{} {:>6}", meter(n, bar), pct(n))
            } else {
                pct(n)
            }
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
        if current && verifying.is_none() && speed != "—" {
            progress.push_str(&format!("  {speed}"));
        }
        if width >= 125
            && let Some(o) = &e.owner
        {
            progress.push_str(&format!("  {}  PID {}", clip(&label(&o.host), 12), o.pid));
        }
        let mut row = Metrics {
            epoch: &e.epoch.to_string(),
            state: state.tag(),
            stage: &name,
            disk: &disk,
            ram: &ram,
            tps: if current { &tps } else { "—" },
            sps: if current { &sps } else { "—" },
            elapsed: &elapsed,
            progress: &progress,
        }
        .row(width);
        if !stale && let Some((t, _)) = self.traffic_sample(e) {
            // A public reader reports a service deadline and CPU, never a
            // measured byte fraction from TCP traffic.
            let mut fields = vec![];
            if let Some(limit) = self.service_limit(e) {
                fields.push(if limit.timestamp() <= self.at {
                    "Check timer".into()
                } else {
                    format!("Limit {}", limit.format("%H:%M UTC"))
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
            if width < 100 && elapsed != "—" {
                fields.push(elapsed.clone());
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
                row = format!("{:>5}  {}  {}", e.epoch, name, limit.format("%H:%M UTC"));
            } else if !fields.is_empty() {
                let summary = fields.join("  ");
                if width >= 100 {
                    row = Metrics {
                        epoch: &e.epoch.to_string(),
                        state: state.tag(),
                        stage: &name,
                        disk: &disk,
                        ram: &ram,
                        tps: "—",
                        sps: "—",
                        elapsed: &elapsed,
                        progress: &summary,
                    }
                    .row(width);
                } else {
                    row = columns(e.epoch, state.tag(), &name, &summary, width);
                }
            }
        }
        Item {
            group: if e.owner.as_ref().is_some_and(|owner| owner.remote) {
                Group::External
            } else {
                Group::Server
            },
            key: format!("epoch:{}", e.epoch),
            rows: vec![clip(&row, width)],
            tint: if self.failures.contains_key(&e.epoch) {
                CORAL
            } else {
                state.tint()
            },
            detail: self.details(e),
        }
    }

    // Model advice and reports are details only. The short action comes
    // exclusively from the worker's state and the measured capacity record.
    fn recovery_item(&self, e: &Epoch, r: &Recovery, width: usize) -> Item {
        let action = match r.state() {
            WorkState::Reviewed => {
                return Item {
                    group: Group::Queue,
                    key: format!("recovery:{}", e.epoch),
                    rows: vec![columns(e.epoch, "Past", "Reviewed", "Analysis only", width)],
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
        let mut info = format!("{:<19}  {action}", r.timing(self.at));
        if width >= 105 {
            if r.total > 0 {
                info.push_str(&format!(
                    "  {}",
                    meter(100. * r.verified as f64 / r.total as f64, 7)
                ));
            }
            info.push_str(&format!("  {}", r.counts()));
        }
        Item {
            group: Group::Queue,
            key: format!("recovery:{}", e.epoch),
            rows: vec![columns(e.epoch, "Check", &r.stage_name(), &info, width)],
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

    fn next_step(&self, e: &Epoch) -> String {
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
        if let Some(t) = self.repairs.get(&e.epoch).filter(|t| t.pending > 0) {
            if t.running {
                return "Repair in progress".into();
            }
            if t.due > self.at {
                return format!("Retry repair in {}", duration(t.due - self.at));
            }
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
        if ready(e) {
            return "Verify existing pair and playback proof".into();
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
        if let Some(reason) = self.start_gate() {
            return reason.into();
        }
        match e.phase {
            Phase::Planned | Phase::Preflight => "Check source and resource fit",
            Phase::Acquire => "Await download slot and resource fit",
            Phase::Warmup => "Check local snapshot and replay fit",
            Phase::LocalChecks => "Await exclusive publisher and staging",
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
            if repairs {
                info = format!("{} open  {} turns  {info}", r.pending, r.turns);
            }
            detail.insert(
                1,
                format!(
                    "Ticket {}    {} requests   {} turns   {} open",
                    clip(&label(&r.last), 36),
                    r.count,
                    r.turns,
                    r.pending
                ),
            );
        }
        if let Some(minimums) = self.repair_minimums(e) {
            info = format!("{minimums}  {info}");
        }
        Item {
            group: if repairs { Group::Other } else { Group::Queue },
            key: format!("epoch:{}", e.epoch),
            rows: vec![if state == LaneState::Proof && !repairs {
                columns(e.epoch, "Proof", "Ready pair", "Await verification", width)
            } else {
                columns(e.epoch, state.tag(), e.phase.name(), &info, width)
            }],
            tint: state.tint(),
            detail,
        }
    }

    pub(super) fn lanes(&self, width: usize) -> List {
        let mut items: Vec<_> = self
            .active()
            .into_iter()
            .map(|e| self.live_item(e, width))
            .collect();
        items.sort_by_key(|i| i.group);
        items.extend(self.transfers(width));
        // Match the coordinator's dispatch candidates before archived reviews
        // and proof-only work. Running checks retain their own priority.
        let mut pending: Vec<_> = self.epochs.iter().filter(|e| self.waiting(e)).collect();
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
            let rank = if self.lane_state(e) == LaneState::Proof {
                5
            } else if work.is_some_and(|r| r.state() == WorkState::Running)
                || self.repairs.get(&e.epoch).is_some_and(|t| t.running)
            {
                0
            } else if managed {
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
                self.recovery_item(e, r, width)
            } else {
                self.queued_item(e, width, false)
            }
        }));
        items.extend(self.gates.iter().map(|g| Item {
            group: Group::Queue,
            key: format!("gate:{g}"),
            rows: vec![clip(&compact(g), width)],
            tint: CORAL,
            detail: vec![g.clone()],
        }));
        let header = Metrics::header(width);
        List {
            header: clip(&header, width),
            items,
            empty: "No active work or pending epochs.",
        }
    }

    pub(super) fn repair_list(&self, width: usize) -> List {
        let mut items: Vec<_> = self
            .recovery_rows()
            .into_iter()
            .map(|(e, r)| Item {
                group: Group::Other,
                ..self.recovery_item(e, r, width)
            })
            .collect();
        items.extend(
            self.epochs
                .iter()
                .filter(|e| {
                    !self.recovery.contains_key(&e.epoch)
                        && ((e.held && !admitted(e))
                            || matches!(
                                e.phase,
                                Phase::Repair | Phase::Attention | Phase::ValidateFix
                            )
                            || self.repairs.contains_key(&e.epoch)
                            || self.requests.contains_key(&e.epoch))
                })
                .map(|e| self.queued_item(e, width, true)),
        );
        List {
            header: clip("Epoch  State  Repair            Timing / next step", width),
            items,
            empty: "No open incidents or repair history.",
        }
    }
}
