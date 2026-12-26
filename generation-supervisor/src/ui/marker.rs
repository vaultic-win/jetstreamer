//! Replay position belongs to this attempt. The marker belongs to its
//! incident. These are display coordinates, never a production checkpoint.
use super::*;
use crate::{planner::SLOTS, repair::ReplayMark};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Status {
    Prior,
    Reproduced,
    Passed,
}

impl Status {
    fn label(self) -> &'static str {
        match self {
            Self::Prior => "Prior",
            Self::Passed => "Passed",
            Self::Reproduced => "Reproduced",
        }
    }

    fn color(self) -> Color {
        match self {
            Self::Prior => Color::Yellow,
            Self::Reproduced => Color::Red,
            Self::Passed => Color::Green,
        }
    }
}

pub(super) struct Position {
    mark: ReplayMark,
    status: Status,
    first: u64,
    length: u64,
    done: Option<u64>,
    warmup: bool,
}

// Both plain diagnostic meters and incident markers must use the same
// execution position, including when the input stream is ahead of playback.
struct ReplayRange {
    warm: u64,
    start: u64,
    end: u64,
    slot: Option<u64>,
}
impl ReplayRange {
    fn new(e: &Epoch, live: bool) -> Option<Self> {
        let start = e.epoch.checked_mul(SLOTS)?;
        let warm = start.checked_sub(e.warmup_slots)?;
        let through = e.private_tail.map_or(e.epoch, |p| p.through);
        if e.private_tail.is_some() && through != e.epoch.checked_add(1)? {
            return None;
        }
        let end = through.checked_add(1)?.checked_mul(SLOTS)?;
        // Firehose notifications can run ahead of verification. When an
        // execution channel exists, do not fall back to the input high-water
        // mark even if no entry has been applied or the trace is stale.
        let slot = match e.sample.execution {
            Some(cursor) => cursor.applied.filter(|_| {
                cursor.at > 0 && (0..=180).contains(&e.sample.at.saturating_sub(cursor.at))
            }),
            None => e
                .sample
                .slot
                .filter(|&n| e.sample.target == Some(if n < start { start - 1 } else { end - 1 })),
        }
        .filter(|n| live && (warm..end).contains(n));
        Some(Self {
            warm,
            start,
            end,
            slot,
        })
    }
}

impl Position {
    fn new(e: &Epoch, mark: ReplayMark, live: bool) -> Option<Self> {
        let ReplayRange {
            warm,
            start,
            end,
            slot,
        } = ReplayRange::new(e, live)?;
        if !(warm..end).contains(&mark.slot) {
            return None;
        }
        // Use the failed stage's scale during setup. Once a warmup failure
        // has been passed, keep it at the left edge of the recording bar.
        let warmup = mark.slot < start && slot.is_none_or(|n| n < start);
        let (first, last) = if warmup { (warm, start) } else { (start, end) };
        let length = last.checked_sub(first)?;
        let done = slot.filter(|&n| n >= first).map(|n| n - first + 1);
        // A historical completion cannot move a new diagnostic past its own marker.
        let status =
            if slot.is_some_and(|n| n > mark.slot) || (mark.completed && !diagnostic_replay(e)) {
                Status::Passed
            } else if mark.reproduced {
                Status::Reproduced
            } else {
                Status::Prior
            };
        Some(Self {
            mark,
            status,
            first,
            length,
            done,
            warmup,
        })
    }

    pub(super) fn summary(&self) -> String {
        let n = grouped(self.mark.slot);
        let mut label = match (self.status, self.mark.estimated) {
            (Status::Prior, true) => format!("Previous stop near slot {n} (last sample)"),
            (Status::Prior, false) => format!("Previous error at slot {n}"),
            (Status::Passed, true) => format!("Passed the last sampled slot {n} (approximate)"),
            (Status::Passed, false) => format!("Passed the previous error at slot {n}"),
            (Status::Reproduced, _) => format!("Reproduced the previous error at slot {n}"),
        };
        if self.status != Status::Reproduced
            && let Some(n) = self.mark.diagnostic_error
        {
            label.push_str(&format!(" · Diagnostic error at slot {}", grouped(n)));
        }
        label
    }

    /// Replace exactly one cell, even at the first and last slots.
    pub(super) fn bar(&self, width: usize) -> Bar {
        let index =
            self.mark.slot.saturating_sub(self.first) as u128 * width as u128 / self.length as u128;
        let filled = self.done.unwrap_or_default() as u128 * width as u128 / self.length as u128;
        let mut text = String::with_capacity(3 * width);
        for i in 0..width as u128 {
            text.push(if i == index {
                '|'
            } else if i < filled {
                '━'
            } else {
                '─'
            });
        }
        Bar {
            text,
            color: self.status.color(),
        }
    }

    pub(super) fn progress(
        &self,
        bar: &Bar,
        room: usize,
        fallback: &str,
        pid: Option<u32>,
    ) -> String {
        let mut text = bar.text.clone();
        if let Some(done) = self.done {
            let fraction = pct((100.0 * done as f64 / self.length as f64).min(99.9));
            if text.chars().count() + fraction.len() < room {
                text.push(' ');
                text.push_str(&fraction);
            }
        }
        let mut append = |message: &str| {
            if !message.is_empty() && text.chars().count() + message.chars().count() + 2 <= room {
                text.push_str("  ");
                text.push_str(message);
            }
        };
        if !fallback.is_empty() {
            append(fallback);
        } else if self.warmup {
            append("Warmup");
        }
        let approximate = if self.mark.estimated { "~" } else { "" };
        append(&format!(
            "{} {approximate}{}",
            self.status.label(),
            grouped(self.mark.slot)
        ));
        if let Some(pid) = pid {
            append(&format!("PID {pid}"));
        }
        text
    }
}

impl View {
    /// Project only this diagnostic's generation work. The planner reserves
    /// extra time for stalls and the fresh production attempt after repair.
    pub(super) fn diagnostic_remaining(&self, e: &Epoch) -> Option<i64> {
        let sample = &e.sample;
        let owner = e.owner.as_ref()?;
        if !planner::diagnostic_generating(e, self.at)
            || e.since <= 0
            || e.restart_after > self.at
            || owner.observed < e.since
            || sample.diagnostic_progress_at? < owner.observed
            || owner.unit
                != format!(
                    "generation-supervisor-{}-{}.scope",
                    e.epoch,
                    e.operation?.simple()
                )
        {
            return None;
        }
        let range = ReplayRange::new(e, self.fresh_replay_sample(e))?;
        let slot = range.slot?;
        // Applied work can trail the input. Refuse a trace from another
        // attempt, a warmup cursor, or a lead over the sampled input.
        if !(range.start..=sample.slot?).contains(&slot) {
            return None;
        }
        let observed = match sample.execution {
            Some(cursor) => {
                if cursor.at < owner.observed
                    || self.at.checked_sub(cursor.at)? > state::Sample::FRESH_SECS
                    || cursor.current.is_some_and(|n| n < slot || n >= range.end)
                {
                    return None;
                }
                cursor.at
            }
            None => sample.at,
        };
        let pace = sample.replay_pace?.smoothed_sps()?;
        let seconds = ((range.end - 1 - slot) as f64 / pace).ceil() as i64;
        let remaining = observed.checked_add(seconds)?.checked_sub(self.at)?;
        (remaining > 0).then_some(remaining)
    }

    pub(super) fn diagnostic_pct(&self, e: &Epoch) -> Option<f64> {
        let range = ReplayRange::new(e, self.fresh_replay_sample(e))?;
        let slot = range.slot?;
        let (first, end) = if slot < range.start {
            (range.warm, range.start)
        } else {
            (range.start, range.end)
        };
        Some((100. * (slot - first + 1) as f64 / (end - first) as f64).min(99.9))
    }

    pub(super) fn replay_position(&self, e: &Epoch) -> Option<Position> {
        let mark = self.repairs.get(&e.epoch)?.mark?;
        Position::new(e, mark, self.fresh_replay_sample(e))
    }

    /// Use the same marker even on rows too narrow to show it.
    pub(super) fn replay_tint(&self, e: &Epoch, default: Color) -> Color {
        if diagnostic_replay(e)
            && !self.failures.contains_key(&e.epoch)
            && self
                .replay_position(e)
                .is_some_and(|p| p.status == Status::Passed && !p.mark.estimated)
        {
            AQUA
        } else {
            default
        }
    }

    pub(super) fn fresh_replay_sample(&self, e: &Epoch) -> bool {
        !self.stale()
            && self.owners_checked.is_some()
            && !e.imported
            && !e.held
            && e.operation.is_some()
            && e.owner.as_ref().is_some_and(|o| {
                o.matched
                    && !o.remote
                    && o.host == self.node
                    && e.sample.at >= o.observed.max(e.since)
            })
            && (0..=180).contains(&self.at.saturating_sub(e.sample.at))
    }
}

pub(super) struct Bar {
    pub(super) text: String,
    color: Color,
}

impl Bar {
    /// Fit the percentage before allocating space for the gauge. The
    /// current stage and ETA live in separate columns even on small screens.
    pub(super) fn measured(percent: f64, room: usize, phase: Phase) -> (Option<Self>, String) {
        let mut value = pct(percent);
        if phase == Phase::Playback {
            value.insert(0, '~');
            if room >= value.len() + 7 {
                value.push_str(" est");
            }
        }
        if matches!(phase, Phase::LocalChecks | Phase::Commit) && room >= value.len() + 8 {
            value.push_str(" read");
        }
        let width = room.saturating_sub(value.len() + 1).min(21);
        if width < 2 {
            return (None, value);
        }
        let fill = meter(percent, width);
        let mut text = format!("{fill} {value}");
        let suffix = match phase {
            Phase::LocalChecks => " · local playback",
            Phase::Playback => " · public playback",
            _ => "",
        };
        if text.chars().count() + suffix.chars().count() <= room {
            text.push_str(suffix);
        }
        (
            Some(Self {
                text: fill,
                color: AQUA,
            }),
            text,
        )
    }
}

impl Item {
    // Apply color to the meter we generated only. All other characters,
    // including a literal pipe in a different field, retain their row tint.
    pub(super) fn line(&self, prefix: &'static str, i: usize, width: usize) -> Row {
        let mut spans = vec![prefix.fg(AQUA).bold()];
        let row = clip(&self.rows[i], width);
        let tint = if i == 0 { self.tint } else { MUTED };
        if i == 0
            && let Some(bar) = &self.bar
            && let Some((lead, tail)) = row.split_once(&bar.text)
        {
            spans.push(lead.to_owned().fg(tint));
            for ch in bar.text.chars() {
                spans.push(match ch {
                    '|' => "|".fg(bar.color).bold(),
                    '━' => "━".fg(AQUA),
                    _ => "─".fg(MUTED),
                });
            }
            spans.push(tail.to_owned().fg(tint));
        } else {
            spans.push(row.fg(tint));
        }
        Line::from(spans)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn diagnostic() -> Result<(View, Epoch)> {
        let (_tmp, _db, reader) = crate::ui::tests::sample()?;
        let mut view = View::read(&reader)?;
        let at = view.at;
        view.controller = Some(1);
        view.owners_checked = Some(at);
        let mut e = Epoch::new(202, at - 600);
        let id = Uuid::new_v4();
        let unit = format!("generation-supervisor-202-{}.scope", id.simple());
        e.phase = Phase::Repair;
        e.operation = Some(id);
        e.owner = Some(state::Owner {
            host: view.node.clone(),
            cgroup: format!("/user.slice/{unit}"),
            unit,
            boot: "boot".into(),
            iid: "iid".into(),
            pid: 42,
            ticks: 1,
            exe: "guardian".into(),
            ram: planner::GB,
            cpus: "0".into(),
            phase: Phase::Warmup.name().into(),
            observed: at - 590,
            matched: true,
            remote: false,
        });
        let target = (e.epoch + 1) * SLOTS - 1;
        e.sample = state::Sample {
            at,
            diagnostic_progress_at: Some(at),
            slot: Some(target - 100),
            target: Some(target),
            sps: Some(9.),
            execution: Some(state::ExecutionSample {
                at,
                current: Some(target - 200),
                applied: Some(target - 201),
            }),
            ..Default::default()
        };
        let mut old = e.sample.clone();
        old.at -= 60;
        old.slot = Some(target - 220);
        e.sample.replay_pace = planner::ReplayPace::update(&old, &e.sample);
        Ok((view, e))
    }

    #[test]
    fn diagnostic_eta_uses_smoothed_pace_and_applied_work_through_the_private_tail() -> Result<()> {
        let (mut view, mut e) = diagnostic()?;
        // 201 slots at two slots per second, rounded up. No production plan.
        assert_eq!(view.diagnostic_remaining(&e), Some(101));
        view.at += 5;
        assert_eq!(view.diagnostic_remaining(&e), Some(96));
        e.private_tail = Some(crate::replay::PrivateTail {
            through: e.epoch + 1,
            index_and_log_bytes: 1,
        });
        assert_eq!(view.diagnostic_remaining(&e), None);
        e.sample.target = Some((e.epoch + 2) * SLOTS - 1);
        assert_eq!(view.diagnostic_remaining(&e), Some(216_096));
        e.sample.execution = None; // Older guardians have only the slot counter.
        assert_eq!(view.diagnostic_remaining(&e), Some(216_045));
        e.sample.slot = e.sample.target;
        assert_eq!(view.diagnostic_remaining(&e), None);
        Ok(())
    }

    #[test]
    fn diagnostic_eta_requires_recent_progress_for_this_operation_and_comparable_slots()
    -> Result<()> {
        let (view, e) = diagnostic()?;
        let target = e.sample.target.unwrap();
        let rejects = |change: fn(&mut Epoch)| {
            let mut other = e.clone();
            change(&mut other);
            assert_eq!(view.diagnostic_remaining(&other), None);
        };
        rejects(|e| e.sample.replay_pace = None);
        rejects(|e| e.sample.diagnostic_progress_at = None);
        rejects(|e| e.sample.diagnostic_progress_at = Some(e.sample.at - 21));
        rejects(|e| e.sample.execution.as_mut().unwrap().at -= 21);
        rejects(|e| e.sample.execution.as_mut().unwrap().applied = None);
        rejects(|e| e.operation = Some(Uuid::new_v4()));
        rejects(|e| e.owner.as_mut().unwrap().matched = false);
        rejects(|e| e.since = e.sample.at);
        rejects(|e| e.phase = Phase::Generate);
        rejects(|e| e.sample.target = Some(e.epoch * SLOTS - 1));
        let mut other = e.clone();
        for slot in [e.epoch * SLOTS - 1, target - 99, target + 1] {
            other.sample.execution.as_mut().unwrap().applied = Some(slot);
            assert_eq!(view.diagnostic_remaining(&other), None);
        }
        let mut idle = e.clone();
        let mut old = e.sample.clone();
        old.replay_pace = None;
        old.at -= 60;
        idle.sample.replay_pace = planner::ReplayPace::update(&old, &e.sample);
        assert_eq!(view.diagnostic_remaining(&idle), None);
        Ok(())
    }

    fn mark(slot: u64) -> ReplayMark {
        ReplayMark {
            slot,
            estimated: false,
            reproduced: false,
            completed: false,
            diagnostic_error: None,
        }
    }

    #[test]
    fn an_archived_sample_draws_one_estimate_on_both_repair_views() -> Result<()> {
        let (_tmp, db, epoch, _) = crate::engine::review_fixture(None)?;
        let view = View::read(&db)?;
        for list in [view.lanes(140), view.repair_list(140)] {
            let row = list
                .items
                .iter()
                .find(|i| i.key == format!("epoch:{epoch}"))
                .unwrap();
            let line = row.line("   ", 0, 140);
            assert_eq!(
                line.spans
                    .iter()
                    .filter(|s| s.content == "|" && s.style.fg == Some(Color::Yellow))
                    .count(),
                1
            );
            assert!(!line.to_string().contains('━'));
            assert!(
                row.detail
                    .iter()
                    .any(|s| s.contains("near slot 109,300,000 (last sample)"))
            );
        }
        Ok(())
    }

    #[test]
    fn only_fresh_progress_strictly_past_the_slot_turns_green() {
        let mut e = Epoch::new(253, 1);
        let start = e.epoch * SLOTS;
        let n = start + SLOTS / 4;
        let prior = mark(n);
        e.sample.target = Some(start + SLOTS - 1);
        for (slot, live, color) in [
            (n - 1, true, Color::Yellow),
            (n, true, Color::Yellow),
            (n + 1, false, Color::Yellow),
            (n + 1, true, Color::Green),
        ] {
            e.sample.slot = Some(slot);
            let bar = Position::new(&e, prior, live).unwrap().bar(12);
            assert_eq!(bar.text.chars().position(|ch| ch == '|'), Some(3));
            assert_eq!(bar.color, color);
        }
        e.sample.target = None;
        assert_eq!(
            Position::new(&e, prior, true).unwrap().status,
            Status::Prior
        );
        let mut repeat = prior;
        repeat.reproduced = true;
        let bar = Position::new(&e, repeat, false).unwrap().bar(12);
        assert_eq!(bar.color, Color::Red);
        // Drained diagnostics restore the original sample. It cannot fill the bar.
        assert_eq!(bar.text, "───|────────");
    }

    #[test]
    fn input_read_ahead_and_unconfirmed_work_cannot_turn_a_traced_replay_green() {
        let mut e = Epoch::new(294, 1);
        let n = e.epoch * SLOTS + 1;
        e.sample.at = 10_000;
        e.sample.slot = Some(n + 27);
        e.sample.target = Some(n + SLOTS - 2);
        for (applied, at, status) in [
            (None, 10_000, Status::Prior),
            (Some(n), 10_000, Status::Prior),
            (Some(n + 1), 9_819, Status::Prior),
            (Some(n + 1), 9_999, Status::Passed),
        ] {
            e.sample.execution = Some(crate::state::ExecutionSample {
                at,
                current: Some(n + 2),
                applied,
            });
            assert_eq!(Position::new(&e, mark(n), true).unwrap().status, status);
        }
    }

    #[test]
    fn warmup_tail_and_epoch_edges_use_the_corresponding_slot_range() {
        let mut e = Epoch::new(253, 1);
        let start = e.epoch * SLOTS;
        e.warmup_slots = 100;
        let bar = |e: &Epoch, n| Position::new(e, mark(n), true).map(|p| p.bar(10).text);
        assert_eq!(bar(&e, start - 101), None);
        assert_eq!(bar(&e, start - 50).unwrap(), "─────|────");
        assert_eq!(bar(&e, start).unwrap(), "|─────────");
        assert_eq!(bar(&e, start + SLOTS - 1).unwrap(), "─────────|");
        assert_eq!(bar(&e, start + SLOTS), None);
        e.sample.slot = Some(start + 10);
        e.sample.target = Some(start + SLOTS - 1);
        let passed = Position::new(&e, mark(start - 50), true).unwrap().bar(10);
        assert_eq!(passed.color, Color::Green);
        assert!(passed.text.starts_with('|'));
        e.private_tail = Some(crate::replay::PrivateTail {
            through: 254,
            index_and_log_bytes: 1,
        });
        e.sample.target = Some(start + SLOTS * 2 - 1);
        e.sample.slot = Some(start + SLOTS + 2);
        assert_eq!(bar(&e, start + SLOTS).unwrap(), "━━━━━|────");
        assert_eq!(bar(&e, start + SLOTS * 2), None);
    }

    #[test]
    fn only_the_marker_cell_changes_color_even_when_selected() {
        let e = Epoch::new(253, 1);
        for color in [Color::Yellow, Color::Red, Color::Green] {
            let mut bar = Position::new(&e, mark(253 * SLOTS + SLOTS / 2), false)
                .unwrap()
                .bar(21);
            bar.color = color;
            let item = Item {
                rows: vec![format!("Repair | {}  test", bar.text)],
                bar: Some(bar),
                key: String::new(),
                detail: vec![],
                group: Group::Queue,
                tint: GOLD,
            };
            let line = item.line(" ▶ ", 0, 80).bold();
            assert_eq!(line.to_string(), format!(" ▶ {}", item.rows[0]));
            let cells: Vec<_> = line
                .spans
                .iter()
                .filter(|s| s.style.fg == Some(color))
                .collect();
            assert_eq!(cells.len(), 1);
            assert_eq!(cells[0].content, "|");
            assert!(
                !item
                    .line("   ", 0, 12)
                    .spans
                    .iter()
                    .any(|s| s.style.fg == Some(color))
            );
        }
    }
}
