//! A read-only projection of one SQLite snapshot. No worker discovery, cloud
//! operations or scheduling run on redraw. Commands are requests to the owner.
use crate::{
    engine,
    planner::{self, Forecast, Plan},
    state::{self, Epoch, Phase, State},
    storage::{self, StorageSummary},
};
use anyhow::Result;
use chrono::{DateTime, Datelike, Utc};
use crossterm::{
    event::{self, Event, KeyCode, KeyEventKind, KeyModifiers},
    execute,
    terminal::{self, EnterAlternateScreen, LeaveAlternateScreen},
};
use ratatui::{
    Frame, Terminal,
    backend::CrosstermBackend,
    layout::Rect,
    style::{Color, Style, Stylize},
    text::{Line, Span},
    widgets::Paragraph,
};
use std::{
    collections::BTreeMap,
    io::{self, IsTerminal},
    sync::atomic::{AtomicBool, Ordering},
    time::Duration,
};
#[cfg(test)]
use uuid::Uuid;

const AQUA: Color = Color::Rgb(87, 214, 205);
const OK: Color = Color::Rgb(151, 213, 127);
const GOLD: Color = Color::Rgb(246, 193, 103);
const CORAL: Color = Color::Rgb(249, 131, 123);
const MUTED: Color = Color::Rgb(148, 163, 184);
// Let the terminal choose its foreground and background, including transparency.
const TEXT: Color = Color::Reset;
type Row = Line<'static>;

/// Avoid printing unstructured secrets, terminal escapes or arbitrary evidence.
fn label(raw: &str) -> String {
    let low = raw.to_ascii_lowercase();
    if [
        "authorization",
        "bearer ",
        "://",
        "token=",
        "secret",
        "password",
        "access_key",
        "private key",
        "x-amz-",
        "credential=",
        "api_key",
        "accesskey",
        "cookie:",
        "ya29.",
    ]
    .iter()
    .any(|s| low.contains(s))
        || raw.split_whitespace().any(|word| word.len() > 72)
    {
        return "[sensitive detail withheld]".into();
    }
    raw.chars()
        .take(300)
        .map(|c| {
            if c.is_ascii_graphic() || matches!(c, ' ' | '·' | '–' | '—' | '→') {
                c
            } else {
                ' '
            }
        })
        .collect()
}
fn clip(s: &str, width: usize) -> String {
    if width == 0 {
        return String::new();
    }
    if s.chars().count() <= width {
        s.to_owned()
    } else {
        format!("{}…", s.chars().take(width - 1).collect::<String>())
    }
}
fn utc(ts: i64) -> String {
    DateTime::<Utc>::from_timestamp(ts, 0)
        .map_or_else(|| "—".into(), |d| d.format("%Y-%m-%d %H:%M").to_string())
}
fn date(ts: i64, reference: i64) -> String {
    match (
        DateTime::<Utc>::from_timestamp(ts, 0),
        DateTime::<Utc>::from_timestamp(reference, 0),
    ) {
        (Some(d), Some(r)) if d.year() == r.year() => d.format("%b %d %H:%M").to_string(),
        _ => utc(ts),
    }
}
fn duration(secs: i64) -> String {
    let s = secs.unsigned_abs();
    if s >= 86400 {
        format!("{}d {:02}h", s / 86400, s / 3600 % 24)
    } else if s >= 3600 {
        format!("{}h {:02}m", s / 3600, s / 60 % 60)
    } else if s >= 60 {
        format!("{}m {:02}s", s / 60, s % 60)
    } else {
        format!("{s}s")
    }
}
fn left(eta: i64, now: i64) -> String {
    let dt = eta.saturating_sub(now);
    if dt < 0 {
        format!("late {}", duration(dt))
    } else {
        duration(dt)
    }
}
fn movement(eta: i64, prev: Option<i64>) -> String {
    match prev.map(|p| eta.saturating_sub(p)) {
        None => "first plan".into(),
        Some(0) => "unchanged".into(),
        Some(n) => format!(
            "{} {}",
            duration(n),
            if n > 0 { "later" } else { "earlier" }
        ),
    }
}
fn size(n: u64) -> String {
    for (unit, factor) in [
        ("TB", 1_000_000_000_000),
        ("GB", 1_000_000_000),
        ("MB", 1_000_000),
        ("kB", 1000),
    ] {
        if n >= factor {
            return format!("{:.1}{unit}", n as f64 / factor as f64);
        }
    }
    format!("{n}B")
}
fn wrap(text: &str, width: usize) -> Vec<String> {
    let width = width.max(1);
    let mut lines = vec![];
    let mut rest = text;
    while let Some((limit, _)) = rest.char_indices().nth(width) {
        let split = if rest[limit..].starts_with(' ') {
            limit
        } else {
            rest[..limit].rfind(' ').filter(|i| *i > 0).unwrap_or(limit)
        };
        lines.push(rest[..split].trim_end().to_owned());
        rest = rest[split..].trim_start();
    }
    if !rest.is_empty() {
        lines.push(rest.into());
    }
    lines
}
fn pct(n: f64) -> String {
    if n >= 100. {
        "100.0%".into()
    } else {
        format!("{:.1}%", n.clamp(0., 99.9))
    }
}
fn rate(n: Option<f64>, places: usize) -> String {
    n.filter(|v| v.is_finite() && *v >= 0.)
        .map_or_else(|| "—".into(), |v| format!("{v:.places$}"))
}
fn throughput(n: Option<f64>) -> String {
    n.filter(|v| v.is_finite() && *v >= 0.)
        .map_or_else(|| "—".into(), |v| format!("{}/s", size(v as u64)))
}
fn current_rates(e: &Epoch, at: i64) -> (String, String, String) {
    let s = &e.sample;
    if s.at <= 0 || !(0..=180).contains(&at.saturating_sub(s.at)) {
        return ("—".into(), "—".into(), "—".into());
    }
    (rate(s.tps, 0), rate(s.sps, 2), throughput(s.bps))
}
fn meter(p: f64, w: usize) -> String {
    let filled = ((p.clamp(0., 100.) / 100.) * (w as f64)).floor() as usize;
    format!("{}{}", "━".repeat(filled), "─".repeat(w - filled))
}
fn phase(e: &Epoch) -> String {
    if let Some(o) = &e.owner
        && e.phase == Phase::External
        && o.matched
    {
        return match o.phase.as_str() {
            "upload-readback" => "Upload/readback".into(),
            "diagnostic-qualification" => "Private replay".into(),
            p => label(p),
        };
    }
    if e.held {
        return format!("Hold · {}", e.phase.name());
    }
    if e.phase == Phase::ReadyPair {
        return if e.prior_verified {
            "Prior verified"
        } else {
            "Proof pending"
        }
        .into();
    }
    e.phase.name().into()
}
fn ready(e: &Epoch) -> bool {
    e.inventory == "ready-pair"
}
fn admitted(e: &Epoch) -> bool {
    e.owner.as_ref().is_some_and(|o| o.matched)
        || e.operation.is_some()
        || matches!(e.phase, Phase::Repair | Phase::ValidateFix)
}
fn lane(e: &Epoch, f: Option<&Forecast>) -> String {
    if e.phase == Phase::External && admitted(e) {
        return "ext".into();
    }
    match f.map(|row| row.lane) {
        Some(0) => "pub".into(),
        Some(n) => format!("{n:02}"),
        None => "—".into(),
    }
}
fn healthy(e: &Epoch) -> Color {
    if e.phase == Phase::External && e.owner.as_ref().is_some_and(|o| o.matched) {
        return AQUA;
    }
    if e.held || e.phase == Phase::Attention || e.owner.as_ref().is_some_and(|o| !o.matched) {
        CORAL
    } else if e.phase == Phase::Landed {
        OK
    } else if matches!(
        e.phase,
        Phase::Repair | Phase::ValidateFix | Phase::Reconcile
    ) {
        GOLD
    } else if e.owner.is_some() {
        AQUA
    } else {
        TEXT
    }
}
struct Revision {
    id: i64,
    at: i64,
    eta: i64,
    lo: i64,
    hi: i64,
    previous: Option<i64>,
    constraint: String,
}
struct Repair {
    last: String,
    pending: usize,
    turns: usize,
    count: usize,
}
// The recovery worker records progress independently of replay operations
// and of the ordinary repair ticket thread. Project only its public fields.
#[derive(serde::Deserialize)]
struct Recovery {
    stage: String,
    detail: String,
    checked: i64,
    due: i64,
    #[serde(default, alias = "turns")]
    attempts: u32,
    #[serde(default)]
    verified: u64,
    #[serde(default)]
    total: u64,
    #[serde(default)]
    summary: Option<String>,
}
// This order is shared by the lanes, repairs, and headless work lists.
// Keep actionable results ahead of the scheduled checks and capacity queue.
#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
enum WorkState {
    Running,
    Tested,
    Proposal,
    Failed,
    Reviewed,
    Queued,
    Retry,
    Recheck,
    Capacity,
    Waiting,
}
impl Recovery {
    fn state(&self) -> WorkState {
        match self.stage.as_str() {
            "Auditing" | "Coding" | "Investigating" | "Checking patch" | "Checking" => {
                WorkState::Running
            }
            "Tested" => WorkState::Tested,
            "Proposal" | "Patch ready" => WorkState::Proposal,
            "Reviewed" => WorkState::Reviewed,
            "Check failed" => WorkState::Failed,
            "Queued" => WorkState::Queued,
            "Retry" => WorkState::Retry,
            "Recheck" => WorkState::Recheck,
            "Capacity" => WorkState::Capacity,
            _ => WorkState::Waiting,
        }
    }
    fn stage_name(&self) -> String {
        match self.state() {
            WorkState::Proposal => "Proposal".into(),
            _ => label(&self.stage),
        }
    }
    fn meaning(&self) -> Option<&'static str> {
        match self.state() {
            WorkState::Running if self.stage == "Checking" => {
                Some("Checking the proposed correction.")
            }
            WorkState::Running if self.stage == "Investigating" => {
                Some("Coding agent is investigating.")
            }
            WorkState::Tested => Some("Tests confirmed the correction. No rollout."),
            WorkState::Proposal => Some("Syntax checked only. No rollout."),
            WorkState::Reviewed => Some("Analysis only. No correction confirmed."),
            _ => None,
        }
    }
    fn action(&self) -> String {
        let detail = label(&self.detail);
        if matches!(
            self.state(),
            WorkState::Reviewed | WorkState::Proposal | WorkState::Tested
        ) && !detail.is_empty()
        {
            format!("Suggested   {detail}")
        } else {
            detail
        }
    }
    fn tint(&self) -> Color {
        match self.state() {
            WorkState::Running => AQUA,
            WorkState::Tested => OK,
            WorkState::Queued | WorkState::Reviewed => TEXT,
            WorkState::Failed => CORAL,
            WorkState::Proposal
            | WorkState::Retry
            | WorkState::Recheck
            | WorkState::Capacity
            | WorkState::Waiting => GOLD,
        }
    }
    fn summary(&self) -> Option<String> {
        self.summary
            .as_deref()
            .map(str::trim)
            .filter(|s| !s.is_empty() && *s != self.detail.trim())
            .map(label)
    }
    fn counts(&self) -> String {
        let turns = format!(
            "{} model turn{}",
            self.attempts,
            if self.attempts == 1 { "" } else { "s" }
        );
        if self.total == 0 {
            turns
        } else {
            format!(
                "{}/{} verified receipts   {turns}",
                self.verified, self.total
            )
        }
    }
    fn timing(&self, at: i64) -> String {
        if self.due > 0 && self.state() != WorkState::Running {
            let delay = self.due.saturating_sub(at);
            let when = if delay > 0 {
                format!("in {}", duration(delay))
            } else {
                "now".into()
            };
            return match self.state() {
                WorkState::Reviewed
                | WorkState::Proposal
                | WorkState::Tested
                | WorkState::Capacity => format!("recheck {when}"),
                _ => format!("due {when}"),
            };
        }
        if self.checked > 0 && self.checked <= at {
            format!("updated {} ago", duration(at - self.checked))
        } else {
            "awaiting update".into()
        }
    }
    fn lines(&self, at: i64) -> Vec<String> {
        let mut lines = vec![format!(
            "Repair   {}   {}",
            self.stage_name(),
            self.timing(at)
        )];
        if let Some(meaning) = self.meaning() {
            lines.push(meaning.into());
        }
        lines.extend([self.action(), self.counts()]);
        if let Some(summary) = self.summary() {
            lines.push(format!("Summary   {summary}"));
        }
        if self.checked > 0 {
            lines.push(format!("Last update   {} UTC", utc(self.checked)));
        }
        if self.due > 0 {
            lines.push(format!("Next check    {} UTC", utc(self.due)));
        }
        lines
    }
}
struct View {
    first: u64,
    last: u64,
    at: i64,
    node: String,
    mode: &'static str,
    route_summary: Option<String>,
    controller: Option<i64>,
    inventory_at: Option<i64>,
    owners_checked: Option<i64>,
    epochs: Vec<Epoch>,
    forecasts: BTreeMap<u64, Forecast>,
    plan: Option<Plan>,
    storage: Vec<StorageSummary>,
    history: Vec<Revision>,
    landed: BTreeMap<u64, i64>,
    repairs: BTreeMap<u64, Repair>,
    recovery: BTreeMap<u64, Recovery>,
    traffic: Option<serde_json::Value>,
    gates: Vec<String>,
    failures: BTreeMap<u64, String>,
    pairs: usize,
    missing: usize,
    audits: usize,
}
impl View {
    fn read(db: &State) -> Result<Self> {
        let tx = db.conn.unchecked_transaction()?;
        let epochs = db.epochs()?;
        let pairs = epochs.iter().filter(|e| ready(e)).count();
        let missing = epochs.iter().filter(|e| e.inventory == "missing").count();
        let audits = epochs.iter().filter(|e| e.audit).count();
        let failures = state::get::<BTreeMap<u64, String>>(&tx, "status_failures")?
            .unwrap_or_default()
            .into_iter()
            .map(|(id, why)| (id, label(&why)))
            .collect();
        let mut gates = vec![];
        {
            let mut stmt = tx.prepare(
                "SELECT k,v FROM settings WHERE k GLOB 'gate:*' OR k='gcloud_error' ORDER BY k",
            )?;
            for row in
                stmt.query_map([], |r| Ok((r.get::<_, String>(0)?, r.get::<_, String>(1)?)))?
            {
                let (name, value) = row?;
                let component = match name.strip_prefix("gate:") {
                    Some("recovery") => "import checks",
                    Some(component) => component,
                    None => "gcloud",
                };
                if let Some(reason) = serde_json::from_str::<Option<String>>(&value)? {
                    gates.push(format!("Gate {}   {}", label(component), label(&reason)));
                }
            }
            if state::get::<bool>(&tx, "pressure")?.unwrap_or(false) {
                gates.insert(
                    0,
                    "Gate storage   Disk pressure has paused new starts".into(),
                );
            }
        }
        let mut plan = planner::latest(&tx)?;
        let forecasts = plan
            .as_mut()
            .map(|p| {
                std::mem::take(&mut p.epochs)
                    .into_iter()
                    .map(|f| (f.epoch, f))
                    .collect()
            })
            .unwrap_or_default();
        let controller = engine::controller(&tx)?;
        let controller_mode = state::get::<String>(&tx, "mode")?;
        let storage_only = controller_mode.as_deref() == Some("storage");
        let execute = controller_mode.as_deref() == Some("execute");
        let paused = db.paused()?;
        let mode = match (controller.is_some(), execute, paused) {
            (false, _, true) => "OFFLINE · PAUSED",
            (false, _, false) => "OFFLINE",
            (true, _, _) if storage_only => {
                if state::get::<bool>(&tx, "offload_drain")?.unwrap_or(false) {
                    "STORAGE · DRAINING"
                } else if state::get::<bool>(&tx, "offload_paused")?.unwrap_or(true) {
                    "STORAGE · PAUSED"
                } else {
                    "STORAGE ONLY"
                }
            }
            (true, false, true) => "SHADOW · PAUSED",
            (true, false, false) => "SHADOW",
            (true, true, _) if state::get::<bool>(&tx, "drain")?.unwrap_or(false) => {
                "EXECUTE · DRAINING"
            }
            (true, true, true) => "EXECUTE · PAUSED",
            (true, true, false) => "EXECUTE",
        };
        let route_summary = state::get::<serde_json::Value>(&tx, "route_summary")?
            .as_ref()
            .and_then(|value| value.as_str())
            .map(|s| label(s).split_whitespace().collect::<Vec<_>>().join(" "))
            .filter(|s| !s.is_empty());
        let generation = state::get::<i64>(&tx, "generation")?;
        let traffic = state::get(&tx, "transport:256")?;
        let mut recovery = BTreeMap::new();
        // The worker's generation fences its progress only. An epoch that
        // left the import hold must immediately revert to its current lane.
        let progress_generation = state::get::<Option<i64>>(&tx, "recovery_generation")?.flatten();
        if controller.is_some() && progress_generation == controller {
            let mut stmt = tx.prepare(
                "SELECT e.epoch,s.v FROM epochs e
                 JOIN settings s ON s.k='recovery:' || e.epoch
                 WHERE json_extract(e.data,'$.imported')=1",
            )?;
            for row in stmt.query_map([], |r| Ok((r.get::<_, u64>(0)?, r.get::<_, String>(1)?)))? {
                let (epoch, raw) = row?;
                if !epochs
                    .iter()
                    .any(|e| e.epoch == epoch && crate::recovery::eligible(e))
                {
                    continue;
                }
                match serde_json::from_str::<Recovery>(&raw) {
                    Ok(action) if !action.stage.trim().is_empty() => {
                        recovery.insert(epoch, action);
                    }
                    _ => gates.push(format!("Repair {epoch}   Unreadable progress record")),
                }
            }
        }
        let owners_checked = state::get::<(i64, i64)>(&tx, "owners_checked")?
            .filter(|(g, _)| Some(*g) == generation)
            .map(|(_, t)| t);
        let inventory_at = match state::get::<i64>(&tx, "inventory_at")? {
            Some(at) => Some(at),
            None => tx.query_row(
                "SELECT MAX(json_extract(data,'$.sampled')) FROM imports",
                [],
                |r| r.get::<_, Option<i64>>(0),
            )?,
        };
        let node = db.config.node.clone();
        let mut storage = storage::explain(&tx, &node)?;
        let repair_node = format!("gs-repair-{}", db.config.id);
        if repair_node != node {
            storage.extend(storage::explain(&tx, &repair_node)?);
        }
        storage.sort_by_key(|s| {
            let rank = match s.phase {
                storage::Phase::Removing
                | storage::Phase::Deleting
                | storage::Phase::DeletePending => 0,
                _ if s.reason == "eligible" => 1,
                storage::Phase::Removed => 4,
                storage::Phase::Writing | storage::Phase::Retained | storage::Phase::Cleared => 3,
                _ => 2,
            };
            (rank, std::cmp::Reverse(s.bytes), s.epoch)
        });
        let mut history = vec![];
        {
            let mut stmt=tx.prepare("SELECT id,at,json_extract(data,'$.eta'),json_extract(data,'$.p10'),json_extract(data,'$.p90'),json_extract(data,'$.previous'),json_extract(data,'$.bottleneck') FROM plans ORDER BY id DESC LIMIT 256")?;
            let iter = stmt.query_map([], |r| {
                Ok(Revision {
                    id: r.get(0)?,
                    at: r.get(1)?,
                    eta: r.get(2)?,
                    lo: r.get(3)?,
                    hi: r.get(4)?,
                    previous: r.get(5)?,
                    constraint: r.get(6)?,
                })
            })?;
            for item in iter {
                history.push(item?)
            }
        }
        let mut landed = BTreeMap::new();
        {
            let mut stmt = tx.prepare("SELECT epoch,at FROM landings ORDER BY epoch")?;
            for row in stmt.query_map([], |r| Ok((r.get(0)?, r.get(1)?)))? {
                let (epoch, at) = row?;
                if (db.config.first..=db.config.last).contains(&epoch)
                    && !epochs[(epoch - db.config.first) as usize].held
                {
                    landed.insert(epoch, at);
                }
            }
        }
        let mut repairs = BTreeMap::new();
        {
            let mut stmt = tx.prepare(
                "SELECT epoch,COUNT(*),SUM(result IS NULL),
                (SELECT id FROM tickets t2 WHERE t2.epoch=t.epoch ORDER BY rowid DESC LIMIT 1),
                (SELECT COUNT(*) FROM turns r WHERE r.epoch=t.epoch) FROM tickets t GROUP BY epoch",
            )?;
            for row in stmt.query_map([], |r| {
                Ok((
                    r.get(0)?,
                    Repair {
                        count: r.get(1)?,
                        pending: r.get(2)?,
                        last: r.get(3)?,
                        turns: r.get(4)?,
                    },
                ))
            })? {
                let (epoch, repair) = row?;
                repairs.insert(epoch, repair);
            }
        }
        tx.commit()?;
        Ok(Self {
            first: db.config.first,
            last: db.config.last,
            at: state::now(),
            node,
            mode,
            route_summary,
            controller,
            inventory_at,
            owners_checked,
            epochs,
            plan,
            forecasts,
            storage,
            history,
            landed,
            repairs,
            recovery,
            traffic,
            gates,
            failures,
            pairs,
            missing,
            audits,
        })
    }

    fn traffic_sample(&self, e: &Epoch) -> Option<(&serde_json::Value, i64)> {
        let t = self.traffic.as_ref()?;
        let owner = e.owner.as_ref()?;
        let age = self.at.saturating_sub(t["at"].as_i64()?);
        if self.stale()
            || self.owners_checked.is_none_or(|checked| checked > self.at)
            || !e.imported
            || e.epoch != 256
            || e.operation.is_some()
            || e.phase != Phase::External
            || owner.phase != "upload-readback"
            || !owner.matched
            || owner.remote
            || t["boot"] != owner.boot
            || t["iid"] != owner.iid
            || t["pid"] != owner.pid
            || t["ticks"] != owner.ticks
            || !(0..=150).contains(&age)
        {
            return None;
        }
        Some((t, age))
    }

    fn live_reader(&self, e: &Epoch) -> Option<crate::legacy_exit::public_reader::Reader> {
        let (t, _) = self.traffic_sample(e)?;
        if t["generation"].as_i64()? != self.controller? {
            return None;
        }
        let reader: crate::legacy_exit::public_reader::Reader =
            serde_json::from_value(t.get("public_reader")?.clone()).ok()?;
        let owner = e.owner.as_ref()?;
        (reader.pid > 1
            && reader.pid != owner.pid
            && reader.ticks > 0
            && reader.ticks >= owner.ticks)
            .then_some(reader)
    }

    // The service timer is relative to the traffic sample. Replanning moves the
    // reservation, but cannot extend this invocation's runtime.
    fn service_limit(&self, e: &Epoch) -> Option<DateTime<Utc>> {
        let (t, _) = self.traffic_sample(e)?;
        let seconds = t["service_seconds_left"].as_i64()?;
        if t["generation"].as_i64()? != self.controller? || !(0..=86400).contains(&seconds) {
            return None;
        }
        DateTime::from_timestamp(t["at"].as_i64()?.checked_add(seconds)?, 0)
    }

    fn traffic_line(&self, e: &Epoch) -> Option<String> {
        let (t, age) = self.traffic_sample(e)?;
        let rate = |key: &str, partial: &str| {
            let Some(n) = t[key].as_u64() else {
                return "—".to_owned();
            };
            let coverage = if t[partial] == true { " (partial)" } else { "" };
            format!("{}/s{coverage}", size(n))
        };
        let current = format!(
            "TCP in {}  out {}",
            rate("rx_bps", "rx_partial"),
            rate("tx_bps", "tx_partial")
        );
        let playback = self.live_reader(e).is_some();
        let cpu = match t["reader_cpu"]["percent"].as_u64().filter(|_| playback) {
            Some(0) => "Reader CPU <1% · ".to_owned(),
            Some(pct) => format!("Reader CPU {pct}% · "),
            None => String::new(),
        };
        let rates = match crate::recovery::traffic::trend(t) {
            Some(window) if window.quiet_seconds >= 180 => {
                format!(
                    "Check TCP · no byte change for {} · {current}",
                    duration(window.quiet_seconds)
                )
            }
            Some(window) => format!(
                "{current} · {} avg in {}/s  out {}/s",
                duration(window.seconds),
                size(window.rx_bps),
                size(window.tx_bps)
            ),
            None => current,
        };
        let timer = self
            .service_limit(e)
            .map(|limit| match limit.timestamp().saturating_sub(self.at) {
                ..=0 => "Check service timer · ".to_owned(),
                n => format!(
                    "Service limit in {} ({}) · ",
                    duration(n),
                    limit.format("%H:%M UTC")
                ),
            })
            .unwrap_or_default();
        let pending = if playback {
            "playback result pending"
        } else {
            "verified bytes pending"
        };
        Some(format!(
            "{timer}{cpu}{rates} · {} ago · {pending}",
            duration(age)
        ))
    }
    fn forecast(&self, e: &Epoch) -> Option<&Forecast> {
        self.forecasts.get(&e.epoch)
    }
    fn remaining(&self) -> usize {
        self.epochs.len().saturating_sub(self.pairs)
    }
    fn active(&self) -> Vec<&Epoch> {
        let mut rows = self
            .epochs
            .iter()
            .filter(|e| self.show_lane(e))
            .collect::<Vec<_>>();
        rows.sort_by_key(|e| {
            (
                e.operation.is_none() && e.owner.is_none(),
                self.forecast(e).map(|f| f.lane).unwrap_or(usize::MAX),
                e.epoch,
            )
        });
        rows
    }
    fn show_lane(&self, e: &Epoch) -> bool {
        admitted(e)
            && (!self.recovery.contains_key(&e.epoch)
                || e.operation.is_some()
                || e.owner.as_ref().is_some_and(|o| o.matched))
    }
    fn holds(&self) -> impl Iterator<Item = &Epoch> {
        self.epochs.iter().filter(|e| {
            !admitted(e)
                && !self.recovery.contains_key(&e.epoch)
                && (e.held
                    || e.phase == Phase::Attention
                    || e.owner.is_some()
                    || self.failures.contains_key(&e.epoch))
        })
    }
    fn all(&self) -> Vec<&Epoch> {
        let mut rows = self.epochs.iter().collect::<Vec<_>>();
        rows.sort_by_key(|e| {
            (
                ready(e),
                self.forecast(e).map(|f| f.start).unwrap_or(i64::MAX),
                e.epoch,
            )
        });
        rows
    }
    fn shadow(&self) -> bool {
        self.mode.starts_with("SHADOW")
    }
    fn recovery_rows(&self) -> Vec<(&Epoch, &Recovery)> {
        let mut rows = self
            .epochs
            .iter()
            .filter_map(|e| self.recovery.get(&e.epoch).map(|r| (e, r)))
            .collect::<Vec<_>>();
        rows.sort_by_key(|(e, r)| (r.state(), if r.due > 0 { r.due } else { 0 }, e.epoch));
        rows
    }
    fn row_phase(&self, e: &Epoch) -> String {
        if self.live_reader(e).is_some() {
            return "Public playback".into();
        }
        self.recovery
            .get(&e.epoch)
            .filter(|_| !self.show_lane(e))
            .map_or_else(|| phase(e), Recovery::stage_name)
    }
    fn repair_counts(&self, width: usize) -> String {
        let count = |state| {
            self.recovery
                .values()
                .filter(|r| r.state() == state)
                .count()
        };
        if self.recovery.is_empty() {
            return "No repairs scheduled".into();
        }
        let parts = [
            (WorkState::Running, "running"),
            (WorkState::Capacity, "capacity"),
            (WorkState::Tested, "tested"),
            (WorkState::Proposal, "proposal"),
            (WorkState::Reviewed, "analysis only"),
            (WorkState::Failed, "failed checks"),
            (WorkState::Retry, "retry"),
            (WorkState::Queued, "queued"),
            (WorkState::Recheck, "recheck"),
            (WorkState::Waiting, "waiting"),
        ]
        .into_iter()
        .filter_map(|(state, name)| {
            let n = count(state);
            (n != 0).then(|| (n, format!("{n} {name}")))
        })
        .collect::<Vec<_>>();
        let mut omitted = self.recovery.len();
        let mut summary = String::new();
        for (n, part) in parts {
            let after = omitted - n;
            let suffix = if after > 0 {
                format!("  +{after}")
            } else {
                String::new()
            };
            let sep = if summary.is_empty() { "" } else { "  " };
            if summary.len() + sep.len() + part.len() + suffix.len() > width {
                break;
            }
            summary.push_str(sep);
            summary.push_str(&part);
            omitted = after;
        }
        if omitted > 0 {
            summary.push_str(&format!("  +{omitted}"));
        }
        if summary.len() + 10 <= width {
            format!("Repairs   {summary}")
        } else {
            summary
        }
    }
    fn stale(&self) -> bool {
        self.controller.is_none()
            || self
                .owners_checked
                .is_some_and(|ts| !(0..=125).contains(&self.at.saturating_sub(ts)))
    }
    fn freshness(&self) -> String {
        let inventory = self.inventory_at.map_or_else(
            || "not sampled".to_owned(),
            |ts| format!("{} UTC", date(ts, self.at)),
        );
        let owners = self.owners_checked.map_or_else(
            || "pending".to_owned(),
            |ts| format!("{} ago", duration(self.at.saturating_sub(ts).max(0))),
        );
        if self.controller.is_none() {
            return format!("R2 snapshot {inventory}    Cached view · offline");
        }
        format!(
            "R2 snapshot {inventory}    Owner check {owners}{}",
            if self.stale() { " · stale" } else { "" }
        )
    }
    fn headline(&self) -> String {
        format!(
            "Epochs {}–{}   {}/{} ready pairs   {} missing{}   {}",
            self.first,
            self.last,
            self.pairs,
            self.epochs.len(),
            self.missing,
            self.unresolved(),
            self.mode
        )
    }
    fn unresolved(&self) -> String {
        let n = self.remaining() - self.missing;
        if n == 0 {
            String::new()
        } else {
            format!("   {n} unresolved")
        }
    }
    fn proofs(&self) -> String {
        format!(
            "{} prior accepted playback audit{}    {} new landing{}",
            self.audits,
            if self.audits == 1 { "" } else { "s" },
            self.landed.len(),
            if self.landed.len() == 1 { "" } else { "s" }
        )
    }
    fn backlog(&self) -> (usize, usize, usize) {
        let prior = self
            .epochs
            .iter()
            .filter(|e| {
                ready(e) && e.prior_verified && !e.held && !self.landed.contains_key(&e.epoch)
            })
            .count();
        let pending = self
            .epochs
            .iter()
            .filter(|e| {
                ready(e) && !e.held && !e.prior_verified && !self.landed.contains_key(&e.epoch)
            })
            .count();
        let disputed = self
            .epochs
            .iter()
            .filter(|e| e.held && (ready(e) || e.phase == Phase::Landed))
            .count();
        (prior, pending, disputed)
    }
    fn activity(&self) -> String {
        let active = self.epochs.iter().filter(|e| self.show_lane(e)).count();
        let held = self.holds().count();
        let label = if self.stale() { "last seen" } else { "active" };
        let noun = if active == 1 { "lane" } else { "lanes" };
        let mut summary = format!("{active} {noun} {label}");
        if held > 0 {
            summary.push_str(&format!("   {held} held"));
        }
        summary
    }
    fn verification(&self) -> String {
        let (prior, pending, disputed) = self.backlog();
        format!("Pairs   {prior} prior verified   {pending} pending proof   {disputed} disputed")
    }
    fn range(&self) -> String {
        if self.remaining() == 0 && self.backlog().1 == 0 && self.backlog().2 == 0 {
            return "All archive and sidecar pairs verified".into();
        }
        match &self.plan {
            None => "Awaiting first committed forecast".into(),
            Some(p) => format!(
                "Finish {} UTC    Left {}    {}    Plan {}{}",
                utc(p.eta),
                left(p.eta, self.at),
                movement(p.eta, p.previous),
                p.id,
                if p.conditional {
                    "  ·  conditional"
                } else {
                    ""
                }
            ),
        }
    }
    fn confidence(&self, width: usize, include_release: bool) -> String {
        let Some(p) = &self.plan else {
            return "No scheduling assumptions recorded".into();
        };
        let band = format!("P10 {}  P90 {}", date(p.p10, self.at), date(p.p90, self.at));
        let room = width.saturating_sub(band.chars().count() + 4);
        // Prioritize the assumed start when the whole explanation cannot fit.
        let mut notes = Vec::new();
        if include_release && p.conditional {
            let release = format!("Assumes release {} UTC", date(p.assumed_release, self.at));
            if release.chars().count() <= room {
                notes.push(release);
            }
        }
        let reason = label(&p.bottleneck);
        for part in reason.split(" · ") {
            let used: usize = notes.iter().map(|s| s.chars().count() + 3).sum();
            if used + part.chars().count() <= room {
                notes.push(part.to_owned());
            }
        }
        if notes.is_empty() {
            band
        } else {
            format!("{band}    {}", notes.join(" · "))
        }
    }
    fn resources(&self) -> String {
        let parked = self
            .storage
            .iter()
            .filter(|s| {
                matches!(
                    s.phase,
                    storage::Phase::RemoteOnly
                        | storage::Phase::Restoring
                        | storage::Phase::Installing
                )
            })
            .fold(0u64, |n, s| n.saturating_add(s.bytes));
        match &self.plan {
            Some(p) => format!(
                "{}   Free {}   Growth {}   Reserve {}   Balance {}{}   Parked {}   {} lane{}",
                label(&self.node),
                size(p.free),
                size(p.growth),
                size(p.floor),
                if p.free < p.growth.saturating_add(p.floor) {
                    "−"
                } else {
                    ""
                },
                size(p.free.abs_diff(p.growth.saturating_add(p.floor))),
                size(parked),
                p.slots,
                if p.slots == 1 { "" } else { "s" }
            ),
            None => format!(
                "{}    Parked {}    Waiting for capacity measurements",
                label(&self.node),
                size(parked)
            ),
        }
    }
    fn progress(&self, e: &Epoch) -> String {
        if self.landed.contains_key(&e.epoch) || (e.prior_verified && !e.held) {
            return "100%".into();
        }
        if ready(e) && !admitted(e) {
            return "—".into();
        }
        self.forecast(e)
            .and_then(|f| f.observed_pct(e))
            .map_or_else(|| "—".into(), pct)
    }
    fn schedule(&self, e: &Epoch) -> String {
        if let Some(ts) = self.landed.get(&e.epoch) {
            return format!("Verified {}", date(*ts, self.at));
        }
        if ready(e) && !admitted(e) && !e.held {
            if e.prior_verified {
                return "Previous pair verified".into();
            }
            return self.forecast(e).map_or_else(
                || "Pair present · proof pending".into(),
                |f| format!("Validate by {} · conditional", date(f.eta, self.at)),
            );
        }
        self.forecast(e).map_or_else(
            || "Unscheduled".into(),
            |f| {
                if f.plan_only {
                    if self.live_reader(e).is_some() {
                        // The CLI prints the service clock on the traffic line.
                        return "Live ETA unknown".into();
                    }
                    return format!("Model {} · live ETA unknown", date(f.eta, self.at));
                }
                format!(
                    "{} → {}   {}",
                    date(f.start, self.at),
                    date(f.eta, self.at),
                    left(f.eta, self.at)
                )
            },
        )
    }
    fn host(&self, e: &Epoch) -> String {
        label(
            e.owner
                .as_ref()
                .map(|o| o.host.as_str())
                .or_else(|| self.forecast(e).map(|f| f.host.as_str()))
                .unwrap_or("—"),
        )
    }
}

pub fn text(db: &State, entire: bool) -> Result<String> {
    use std::fmt::Write;
    let v = View::read(db)?;
    let mut out = format!("{}\n", v.headline());
    if let Some(route) = &v.route_summary {
        writeln!(out, "Route   {route}")?;
    }
    for line in &v.gates {
        writeln!(out, "{line}")?;
    }
    writeln!(
        out,
        "{}\n{}\n{}\n{}\n{}",
        v.proofs(),
        v.verification(),
        v.range(),
        v.confidence(usize::MAX, true),
        v.resources()
    )?;
    writeln!(out, "{}    {}", v.freshness(), v.activity())?;
    if !v.recovery.is_empty() {
        writeln!(out, "{}", v.repair_counts(usize::MAX))?;
    }
    let rows = if entire { v.all() } else { v.active() };
    writeln!(
        out,
        "\n{:<6} {:<13} {:<17} {:>7}   Schedule UTC",
        "Epoch", "Host", "Phase", "Step"
    )?;
    if rows.is_empty() {
        writeln!(out, "No active lanes in the last snapshot.")?;
    }
    for e in rows {
        writeln!(
            out,
            "{:<6} {:<13} {:<17} {:>7}   {}",
            e.epoch,
            clip(&v.host(e), 13),
            clip(&v.row_phase(e), 17),
            v.progress(e),
            v.schedule(e)
        )?;
        if let Some(line) = v.traffic_line(e) {
            writeln!(out, "       {line}")?;
        }
        if entire && let Some(action) = v.recovery.get(&e.epoch) {
            for line in action.lines(v.at) {
                writeln!(out, "       {line}")?;
            }
        }
        if entire
            && (!ready(e) || e.held || (!e.prior_verified && !v.landed.contains_key(&e.epoch)))
            && let Some(f) = v.forecast(e)
        {
            writeln!(
                out,
                "       Lane {}    Modeled epoch progress {}    Reserve {}    {}",
                lane(e, Some(f)),
                pct(f.epoch_pct),
                size(f.reserve),
                label(&f.assumption)
            )?;
            writeln!(
                out,
                "       {}",
                f.stages
                    .iter()
                    .map(|s| format!(
                        "{} {}",
                        s.phase.name(),
                        duration(s.end.saturating_sub(s.start))
                    ))
                    .collect::<Vec<_>>()
                    .join("  ›  ")
            )?;
        }
        if e.held || e.phase == Phase::Attention || e.phase == Phase::Repair {
            if v.recovery.contains_key(&e.epoch) {
                if entire {
                    writeln!(out, "       Previous reason   {}", label(&e.reason))?;
                }
            } else {
                writeln!(out, "       {}", label(&e.reason))?;
            }
        }
    }
    if !entire {
        if !v.recovery.is_empty() {
            writeln!(out, "\nRepair work")?;
            for (e, r) in v.recovery_rows() {
                writeln!(
                    out,
                    "  {}   {}   {}   {}",
                    e.epoch,
                    r.stage_name(),
                    r.timing(v.at),
                    r.counts()
                )?;
                if let Some(meaning) = r.meaning() {
                    writeln!(out, "        {meaning}")?;
                }
                writeln!(out, "        {}", r.action())?;
                if let Some(summary) = r.summary() {
                    writeln!(out, "        Summary   {summary}")?;
                }
            }
        }
        let mut holds = v.holds().peekable();
        if holds.peek().is_some() {
            writeln!(out, "\nHeld epochs")?;
        }
        for e in holds {
            writeln!(
                out,
                "  {}   {}   {}",
                e.epoch,
                e.phase.name(),
                label(&e.reason)
            )?;
        }
    }
    for (id, reason) in &v.failures {
        writeln!(out, "Status {id}   {reason}")?;
    }
    Ok(out)
}

struct Item {
    key: String,
    rows: Vec<String>,
    tint: Color,
    detail: Vec<String>,
}
struct List {
    header: String,
    items: Vec<Item>,
    empty: &'static str,
}
impl View {
    fn details(&self, e: &Epoch) -> Vec<String> {
        let mut lines = vec![format!(
            "Epoch {}   {}   {}",
            e.epoch,
            self.row_phase(e),
            if e.imported {
                "Imported".into()
            } else {
                format!("Attempt {} · {}", e.attempt, label(&e.profile))
            }
        )];
        if let Some(action) = self.recovery.get(&e.epoch) {
            lines.extend(action.lines(self.at));
            lines.push(format!("Previous reason   {}", label(&e.reason)));
        } else {
            lines.push(format!("Reason   {}", label(&e.reason)));
        }
        if let Some(o) = &e.owner {
            let state = if self.stale() {
                "owner check stale"
            } else if o.matched {
                "matched"
            } else {
                "unconfirmed"
            };
            lines.push(format!(
                "{}   {}   PID {}   CPU {}   {}",
                label(&o.host),
                label(&o.unit),
                o.pid,
                label(&o.cpus),
                state
            ));
            lines.push(format!(
                "Invocation {}    Observed {}",
                label(&o.iid),
                utc(o.observed)
            ));
        }
        if e.phase == Phase::External {
            lines.push("External job. Observation only.".into());
            if let Some(reader) = self.live_reader(e) {
                lines.push(format!(
                    "Public reader PID {} · 4 threads · awaiting verification receipt",
                    reader.pid
                ));
            }
            if let Some(traffic) = self.traffic_line(e) {
                lines.push(traffic);
            }
        }
        let sample = &e.sample;
        if sample.at > 0 {
            let mut measurements = vec![];
            if let Some(slot) = sample.slot {
                let label = if e.private_tail.is_some() && e.phase == Phase::Generate {
                    "Cohort slot"
                } else {
                    "Slot"
                };
                measurements.push(format!(
                    "{label} {slot}{}",
                    sample
                        .target
                        .map_or_else(String::new, |t| format!(" / {t}"))
                ));
            }
            if let Some(tx) = sample.tx {
                measurements.push(format!("{tx} tx"));
            }
            if let Some(bytes) = sample.bytes {
                measurements.push(format!(
                    "{}{}",
                    size(bytes),
                    sample
                        .total
                        .map_or_else(String::new, |n| format!(" / {}", size(n)))
                ));
            }
            let (tps, sps, bps) = current_rates(e, self.at);
            if tps != "—" {
                measurements.push(format!("{tps} tx/s"));
            }
            if sps != "—" {
                measurements.push(format!("{sps} slots/s"));
            }
            if bps != "—" {
                measurements.push(bps);
            }
            if !measurements.is_empty() {
                lines.push(format!(
                    "Sample {} old    {}",
                    duration(self.at.saturating_sub(sample.at)),
                    measurements.join("    ")
                ));
            }
            if !e.imported {
                lines.push(format!(
                    "Cache {}    Peak {}    Resident {}",
                    size(sample.cache),
                    size(sample.peak),
                    size(sample.resident)
                ));
            }
        }
        if let Some(f) = self.forecast(e).filter(|f| !f.stages.is_empty()) {
            if !f.assumption.is_empty() && f.assumption.trim() != e.reason.trim() {
                lines.push(format!("Assumption    {}", label(&f.assumption)));
            }
            lines.push(format!(
                "Forecast   Lane {}   Reserve {}   {} {} UTC",
                lane(e, Some(f)),
                size(f.reserve),
                if f.plan_only { "Model end" } else { "Finish" },
                utc(f.eta)
            ));
            if f.plan_only {
                lines.push(
                    "Live ETA unknown. The schedule below reserves time for planning.".into(),
                );
            } else if admitted(e) {
                let observed = self.progress(e);
                lines.push(if observed == "—" {
                    "Stage progress unknown. Times below are estimates.".to_owned()
                } else {
                    format!(
                        "Measured stage {observed}   Estimated epoch {}",
                        pct(f.epoch_pct)
                    )
                });
            }
            lines.push(format!(
                "{:<16}  {:<16}  {:>10}",
                "Planned stage", "End UTC", "Duration"
            ));
            for stage in &f.stages {
                lines.push(format!(
                    "{:<16}  {:<16}  {:>10}",
                    stage.phase.name(),
                    date(stage.end, self.at),
                    duration(stage.end.saturating_sub(stage.start))
                ));
            }
        }
        let status = e
            .status
            .as_ref()
            .and_then(|s| {
                s.get("sampled_at_utc")
                    .or_else(|| s.pointer("/payload/sampled_at_utc"))
            })
            .and_then(|s| s.as_str())
            .map_or_else(|| "—".into(), label);
        lines.push(format!(
            "R2   {}    New landing {}    Status sample {}",
            label(&e.inventory),
            if self.landed.contains_key(&e.epoch) {
                "accepted"
            } else {
                "none"
            },
            status
        ));
        if e.audit {
            lines.push("Prior playback audit accepted".into())
        }
        if let Some(why) = self.failures.get(&e.epoch) {
            lines.push(format!("Status {}   {why}", e.epoch));
        }
        lines.extend(self.gates.iter().cloned());
        lines
    }
    fn recovery_items(&self, width: usize) -> Vec<Item> {
        self.recovery_rows()
            .into_iter()
            .map(|(e, r)| {
                let stage = r.stage_name();
                let action = r.action();
                let timing = r.timing(self.at);
                let summary = r.summary();
                let counts = r.counts();
                let title = format!("{:>5}  {:<16}  {:<19}", e.epoch, clip(&stage, 16), timing);
                let mut full = format!("{title}  {counts}");
                if full.chars().count() > width {
                    full = format!(
                        "{title}  {}",
                        counts.replace(" verified receipts", " receipts")
                    );
                }
                let mut rows = if full.chars().count() <= width {
                    vec![full]
                } else {
                    let mut lines = if title.chars().count() <= width {
                        vec![title]
                    } else {
                        vec![format!("{:>5}  {}", e.epoch, stage), format!("   {timing}")]
                    };
                    if counts.len() + 3 <= width {
                        lines.push(format!("   {counts}"));
                    } else {
                        lines.extend(counts.split("   ").map(|s| format!("   {s}")));
                    }
                    lines
                };
                if let Some(meaning) = r.meaning() {
                    rows.splice(
                        1..1,
                        wrap(meaning, width.saturating_sub(3))
                            .into_iter()
                            .map(|s| format!("   {s}")),
                    );
                }
                if !action.is_empty() {
                    rows.push(format!("   {action}"));
                }
                if let Some(summary) = summary {
                    rows.push(format!("   Summary   {summary}"));
                }
                Item {
                    key: format!("recovery:{}", e.epoch),
                    rows: rows.into_iter().map(|s| clip(&s, width)).collect(),
                    tint: r.tint(),
                    detail: self.details(e),
                }
            })
            .collect()
    }
    fn lanes(&self, width: usize) -> List {
        let mut items = vec![];
        let wide = width >= 112;
        let medium = width >= 64;
        for e in self.active() {
            let f = self.forecast(e);
            let placement = lane(e, f);
            let plan_only = f.is_some_and(|f| f.plan_only);
            let eta = if plan_only {
                "Plan only".into()
            } else {
                f.map_or_else(|| "—".into(), |f| date(f.eta, self.at))
            };
            let remaining = f
                .filter(|f| !f.plan_only)
                .map_or_else(|| "—".into(), |f| left(f.eta, self.at));
            let phase_left = f.map_or_else(
                || "—".into(),
                |f| {
                    if f.plan_only {
                        return "unknown".into();
                    }
                    let estimate = left(f.phase_eta, self.at);
                    if f.observed_pct(e).is_none() && f.phase_eta > self.at {
                        format!("~{estimate}")
                    } else {
                        estimate
                    }
                },
            );
            let (tps, sps, speed) = current_rates(e, self.at);
            let p = self.progress(e);
            let name = self.row_phase(e);
            let metrics = if tps == "—" && sps == "—" && speed == "—" {
                if e.phase == Phase::External {
                    "External job · progress unknown".to_owned()
                } else {
                    "Awaiting measured rates".to_owned()
                }
            } else {
                format!("{tps} tx/s   {sps} slots/s   {speed}")
            };
            let mut rows = if wide {
                let bar = f
                    .and_then(|f| f.observed_pct(e))
                    .map_or_else(|| "       ".into(), |n| meter(n, 7));
                vec![format!(
                    "{placement:>3} {:>5}  {:<16}  {bar} {p:>6} {tps:>8} {sps:>7} {speed:>10} {phase_left:>10}  {eta:<16} {remaining:>9}",
                    e.epoch,
                    clip(&name, 16)
                )]
            } else if medium {
                vec![
                    format!(
                        "{placement:>3} {:>5}  {:<16}  {p:>6}   {eta:<16} {remaining:>9}",
                        e.epoch,
                        clip(&name, 16)
                    ),
                    format!("     {metrics}    Step left {phase_left}"),
                ]
            } else {
                vec![
                    format!("{:>4}  {:<16} {p:>6}", e.epoch, clip(&name, 16)),
                    if plan_only {
                        "      ETA unknown".into()
                    } else {
                        format!("      ETA {eta}")
                    },
                ]
            };
            if let Some(traffic) = self.traffic_line(e) {
                // Keep timing, rate qualifiers and the pending result visible
                // when the terminal cannot fit a complete sampling line.
                let room = width.saturating_sub(5);
                let mut line = String::new();
                for field in traffic.split(" · ") {
                    if !line.is_empty() {
                        if line.chars().count() + 3 + field.chars().count() > room {
                            rows.extend(wrap(&line, room).into_iter().map(|s| format!("     {s}")));
                            line.clear();
                        } else {
                            line.push_str(" · ");
                        }
                    }
                    line.push_str(field);
                }
                rows.extend(wrap(&line, room).into_iter().map(|s| format!("     {s}")));
            }
            items.push(Item {
                key: format!("epoch:{}", e.epoch),
                rows,
                tint: if self.failures.contains_key(&e.epoch) {
                    CORAL
                } else {
                    healthy(e)
                },
                detail: self.details(e),
            });
        }
        let only_repair = items.is_empty() && !self.recovery.is_empty();
        items.extend(self.recovery_items(width));
        for e in self.holds() {
            let reason = self
                .failures
                .get(&e.epoch)
                .map_or_else(|| label(&e.reason), |s| format!("Status   {s}"));
            let title = format!(
                "  ! {:>5}  {:<16}",
                e.epoch,
                if e.phase == Phase::External {
                    "Check exit"
                } else {
                    "On hold"
                }
            );
            let rows = if wide {
                vec![format!("{title}  {reason}")]
            } else {
                vec![title, format!("    {reason}")]
            };
            items.push(Item {
                key: format!("epoch:{}", e.epoch),
                rows,
                tint: CORAL,
                detail: self.details(e),
            });
        }
        for gate in &self.gates {
            let rows = if wide {
                vec![gate.clone()]
            } else {
                let (name, reason) = gate.split_once("   ").unwrap_or((gate, ""));
                vec![name.to_owned(), format!("   {reason}")]
            };
            items.push(Item {
                key: format!("gate:{gate}"),
                rows,
                tint: CORAL,
                detail: vec![gate.clone()],
            });
        }
        let header = if only_repair {
            Self::repair_header(width)
        } else if wide {
            format!(
                "{:>3} {:>5}  {:<16}  {:>14} {:>8} {:>7} {:>10} {:>10}  {:<16} {:>9}",
                "Ln",
                "Epoch",
                "Stage",
                "Measured step",
                "TPS",
                "S/s",
                "Rate",
                "Step left",
                "Epoch ETA UTC",
                "Left"
            )
        } else if medium {
            format!(
                "{:>3} {:>5}  {:<16}  {:>6}   {:<16} {:>9}",
                "Ln", "Epoch", "Stage", "Step", "Epoch ETA UTC", "Left"
            )
        } else {
            format!("{:>4}  {:<16} {:>6}", "Ep", "Stage", "Step")
        };
        List {
            header,
            items,
            empty: "No active lanes. Press 2 to inspect the entire plan.",
        }
    }
    fn repair_header(width: usize) -> String {
        if width >= 68 {
            "Epoch  Repair action     Timing               Evidence / turns".into()
        } else {
            "Epoch  Repair action".into()
        }
    }
    fn schedule_list(&self, width: usize) -> List {
        let mut items = vec![];
        for e in self.all() {
            let f = self.forecast(e);
            let l = if ready(e) && !admitted(e) {
                "—".into()
            } else {
                lane(e, f)
            };
            let p = if self.landed.contains_key(&e.epoch) || (e.prior_verified && !e.held) {
                "100%".into()
            } else if ready(e) || e.held || !admitted(e) {
                "—".into()
            } else {
                f.map_or_else(|| "—".into(), |f| pct(f.epoch_pct))
            };
            let resource = f.map_or_else(|| "—".into(), |f| size(f.reserve));
            let name = self.row_phase(e);
            // The schedule table has no traffic line. Show the service clock
            // here instead of a rolling model time for observed playback.
            let playback = f.is_some_and(|f| f.plan_only) && self.live_reader(e).is_some();
            let info = if playback && let Some(limit) = self.service_limit(e) {
                let label = if limit.timestamp() <= self.at {
                    "Check service timer".into()
                } else {
                    format!("Service limit {}", limit.format("%H:%M UTC"))
                };
                if width < 54 {
                    label
                } else {
                    format!("{label} · live ETA unknown")
                }
            } else {
                self.schedule(e)
            };
            let line = format!("{l:>3} {:>5}  {:<16} {p:>6}", e.epoch, clip(&name, 16));
            let rows = if width >= 95 {
                vec![format!("{line}  {info:<48}  {resource:>9}")]
            } else if width >= 54 {
                vec![format!("{line}   {resource:>9}"), format!("    {info}")]
            } else {
                let eta = f.map_or_else(|| "—".into(), |f| date(f.eta, self.at));
                let when = if playback {
                    info
                } else if f.is_some_and(|f| f.plan_only) {
                    format!("Model {eta}")
                } else if self.landed.contains_key(&e.epoch)
                    || (ready(e) && e.prior_verified && !e.held)
                {
                    info
                } else if ready(e) {
                    format!("Review {eta}")
                } else {
                    format!("ETA {eta}")
                };
                vec![
                    format!("{:>4}  {:<16} {p:>6}", e.epoch, clip(&name, 16)),
                    format!("    {when}"),
                ]
            };
            items.push(Item {
                key: format!("epoch:{}", e.epoch),
                rows,
                tint: self
                    .recovery
                    .get(&e.epoch)
                    .map_or_else(|| healthy(e), Recovery::tint),
                detail: self.details(e),
            });
        }
        let header = if width >= 95 {
            format!(
                "{:>3} {:>5}  {:<16} {:>6}  {:<48}  {:>9}",
                "Ln", "Epoch", "State", "Est.", "Start UTC → Finish UTC  /  Remaining", "Reserve"
            )
        } else if width >= 54 {
            format!(
                "{:>3} {:>5}  {:<16} {:>6}   {:>9}",
                "Ln", "Epoch", "State", "Est.", "Reserve"
            )
        } else {
            format!("{:>4}  {:<16} {:>6}", "Ep", "State", "Est.")
        };
        List {
            header,
            items,
            empty: "Awaiting the first plan.",
        }
    }
    fn storage_list(&self, width: usize) -> List {
        let items = self
            .storage
            .iter()
            .map(|s| {
                let phase = format!("{:?}", s.phase);
                let owner = label(&s.creator);
                let detail = vec![
                    format!("{}   {}   Epoch {}", s.id, label(&s.node), s.epoch),
                    format!(
                        "Owner   {owner}    Free after removal   {}",
                        s.measured_free.map_or_else(|| "—".into(), size)
                    ),
                    format!(
                        "Pins    {}",
                        if s.consumers.is_empty() {
                            "none".into()
                        } else {
                            s.consumers
                                .iter()
                                .map(|c| label(c))
                                .collect::<Vec<_>>()
                                .join("  ")
                        }
                    ),
                    format!(
                        "Remote set   {}",
                        s.scratch_set
                            .map_or_else(|| "—".into(), |id| id.to_string())
                    ),
                    format!("Release    {}", label(&s.reason)),
                ];
                let kind = format!("{:?}", s.kind);
                let age = duration(s.age_secs.min(i64::MAX as u64) as i64);
                let first = format!(
                    "{:>5}  {kind:<10} {phase:<14} {:>9}  {age:>8}",
                    s.epoch,
                    size(s.bytes)
                );
                let overdue = s.age_secs >= 10
                    && (s.reason == "eligible"
                        || matches!(
                            s.phase,
                            storage::Phase::Removing
                                | storage::Phase::DeletePending
                                | storage::Phase::Deleting
                        ));
                let rows = if width >= 95 {
                    vec![format!(
                        "{first}   {:<15}  {}",
                        clip(&owner, 15),
                        label(&s.reason)
                    )]
                } else {
                    vec![first, format!("       {}", label(&s.reason))]
                };
                let tint = if overdue {
                    CORAL
                } else if s.reason == "eligible" {
                    GOLD
                } else if s.phase == storage::Phase::Removed {
                    MUTED
                } else {
                    TEXT
                };
                Item {
                    key: s.id.to_string(),
                    rows,
                    tint,
                    detail,
                }
            })
            .collect();
        let columns = "Epoch  Kind       Copy               Bytes       Age";
        let header = if width >= 95 {
            format!("{columns}   Owner            Release gate")
        } else if width >= columns.len() {
            columns.to_owned()
        } else {
            "Epoch  Kind       Copy".into()
        };
        List {
            header,
            items,
            empty: "No registered artifacts on this node.",
        }
    }
    fn repair_list(&self, width: usize) -> List {
        let mut items = self.recovery_items(width);
        for e in self.epochs.iter().filter(|e| {
            !self.recovery.contains_key(&e.epoch)
                && ((e.held && !(e.phase == Phase::External && admitted(e)))
                    || matches!(
                        e.phase,
                        Phase::Repair | Phase::Attention | Phase::ValidateFix
                    )
                    || self.repairs.contains_key(&e.epoch))
        }) {
            let status = self.repairs.get(&e.epoch);
            let retry = if e.restart_after > 0 {
                date(e.restart_after, self.at)
            } else {
                "—".into()
            };
            let mut detail = self.details(e);
            if let Some(r) = status {
                detail.insert(
                    1,
                    format!(
                        "Ticket {}    {} turns   {} requests still open",
                        clip(&label(&r.last), 36),
                        r.turns,
                        r.pending
                    ),
                );
            }
            let rows = if width >= 100 && self.recovery.is_empty() {
                vec![format!(
                    "{:>5}  {:<16} {:>5}  {:>5}  {:>5}  {:<16}  {}",
                    e.epoch,
                    clip(&phase(e), 16),
                    e.attempt,
                    status.map_or(0, |s| s.count),
                    status.map_or(0, |s| s.pending),
                    retry,
                    label(&e.reason)
                )]
            } else {
                let title = format!("{:>5}  {:<16}", e.epoch, clip(&phase(e), 16));
                let open = status.map_or(0, |s| s.pending);
                let summary = if width > 48 {
                    format!("{title}   {} attempts   {open} open", e.attempt)
                } else {
                    title
                };
                vec![summary, format!("   {}", label(&e.reason))]
            };
            items.push(Item {
                key: format!("epoch:{}", e.epoch),
                rows,
                tint: healthy(e),
                detail,
            });
        }
        List {
            header: if !self.recovery.is_empty() {
                Self::repair_header(width)
            } else if width >= 100 {
                "Epoch  State              Try  Calls   Open  Retry UTC         Reason".into()
            } else {
                "Epoch  State".into()
            },
            items,
            empty: "No open incidents or repair history.",
        }
    }
    fn revisions(&self, width: usize) -> List {
        let items=self.history.iter().map(|r|{
            let delta=movement(r.eta,r.previous);
            let recorded=date(r.at,self.at);
            let eta=date(r.eta,self.at);
            let low=date(r.lo,self.at);
            let high=date(r.hi,self.at);
            let reason=label(&r.constraint);
            let rows=if width>=105 {
                vec![format!("{:>5}  {recorded:<16}  {eta:<16}  {delta:<14}  {low:<16}  {high:<16}  {reason}",r.id)]
            } else {
                vec![format!("{:>4}  {eta:<16}  {delta}",r.id),format!("      {reason}")]
            };
            Item{key:r.id.to_string(),rows,tint:if r.previous.is_some_and(|p|p<r.eta){GOLD}else{TEXT},
                detail:vec![format!("Plan {}   Captured {} UTC",r.id,utc(r.at)),format!("Finish {}    P10 {low}    P90 {high}",utc(r.eta)),reason]}
        }).collect();
        List{header:if width>=105 {"  Rev  Measured UTC      Finish UTC        Change          P10 UTC           P90 UTC           Constraint"}else{" Rev  Finish UTC        Change"}.into(),items,empty:"No committed forecast revisions."}
    }

    /// Cumulative landings share an epoch scale. The divider marks the observation.
    fn chart(&self, width: usize) -> Vec<Row> {
        let Some(plan) = &self.plan else {
            return vec![];
        };
        let start = self.landed.values().min().copied().unwrap_or(self.at);
        let end = plan.eta.max(self.at).max(start.saturating_add(1));
        let mut actual = self.landed.values().copied().collect::<Vec<_>>();
        let mut expected = self
            .epochs
            .iter()
            .filter(|e| {
                !ready(e)
                    && !matches!(e.phase, Phase::Landed | Phase::ReadyPair)
                    && !self.landed.contains_key(&e.epoch)
            })
            .filter_map(|e| self.forecast(e))
            .map(|f| f.eta)
            .collect::<Vec<_>>();
        actual.sort_unstable();
        expected.sort_unstable();
        let total = actual.len() + expected.len();
        if total == 0 {
            return vec![];
        }
        let columns = width.saturating_sub(8).max(2);
        let mut history = String::new();
        let mut projected = String::new();
        for i in 0..columns {
            let t = start.saturating_add(
                (i as i128 * (end as i128 - start as i128) / (columns - 1) as i128) as i64,
            );
            let count = actual.partition_point(|x| *x <= t)
                + if t > self.at {
                    expected.partition_point(|x| *x <= t)
                } else {
                    0
                };
            let glyph =
                ['·', '▁', '▂', '▃', '▄', '▅', '▆', '▇', '█'][(count * 8).div_ceil(total).min(8)];
            if t <= self.at {
                history.push(glyph)
            } else {
                projected.push(glyph)
            }
        }
        vec![
            Line::from(vec![
                "  ".into(),
                history.fg(OK),
                "│".fg(TEXT),
                projected.fg(AQUA),
            ]),
            Line::from(vec![
                format!("  {} new landings", actual.len()).fg(OK),
                "  │  ".fg(MUTED),
                format!("{} projected", expected.len()).fg(AQUA),
                format!("    {} → {}", date(start, self.at), date(end, self.at)).fg(MUTED),
            ]),
        ]
    }
}

#[derive(Default)]
struct Browser {
    tab: usize,
    index: usize,
    detail: bool,
    scroll: usize,
    page: usize,
    notice: Option<(String, std::time::Instant)>,
    jump: Option<String>,
    selected: Option<String>,
    attached: bool,
}
const TABS: [&str; 5] = [
    "Lanes",
    "Entire plan",
    "Storage",
    "Repairs",
    "Forecast history",
];
impl Browser {
    fn switch(&mut self, index: usize) {
        self.tab = index % TABS.len();
        self.index = 0;
        self.scroll = 0;
        self.detail = false;
        self.selected = None;
        self.notice = None;
        self.jump = None;
    }
    fn inform(&mut self, message: impl Into<String>) {
        self.notice = Some((message.into(), std::time::Instant::now()));
    }
    fn compose(&mut self, v: &View, w: usize, h: usize) -> Vec<Row> {
        let mut rows = Vec::new();
        if h == 0 || w == 0 {
            return rows;
        }
        if w < 30 || h < 10 {
            rows.push(Line::from(" Resize to 30×10").fg(GOLD));
            rows.push(Line::from(" q exit").fg(TEXT));
            return rows;
        }
        let wide = w >= 94;
        let medium = w >= 68;
        let compact = h < 19 || self.detail;
        let title = v.headline();
        if title.chars().count() + 2 <= w {
            let mut heading = vec![];
            if wide && title.chars().count() + 16 <= w {
                heading.push(" JETSTREAMER ".fg(AQUA).bold());
            }
            heading.push(format!("  {title}").fg(TEXT).bold());
            rows.push(Line::from(heading));
            if !compact {
                rows.push(Line::from(format!("  {}", v.proofs())).fg(OK));
            }
        } else {
            let inventory = format!(
                "{}/{} ready pairs   {} missing",
                v.pairs,
                v.epochs.len(),
                v.missing
            );
            if inventory.len() <= w {
                rows.push(Line::from(inventory).fg(TEXT).bold());
            } else {
                rows.push(
                    Line::from(format!("{}/{} ready", v.pairs, v.epochs.len()))
                        .fg(TEXT)
                        .bold(),
                );
                rows.push(Line::from(format!("{} missing", v.missing)).fg(TEXT));
            }
            let mut mode = format!("{}–{}   {}", v.first, v.last, v.mode);
            if !compact || mode.chars().count() + v.unresolved().len() <= w {
                mode.push_str(&v.unresolved());
            }
            if mode.chars().count() > w {
                rows.push(Line::from(format!("{}–{}{}", v.first, v.last, v.unresolved())).fg(TEXT));
                rows.push(Line::from(v.mode).fg(AQUA).bold());
            } else {
                rows.push(Line::from(mode).fg(MUTED));
            }
            let proofs = format!(
                "{} prior audits   {} new landings",
                v.audits,
                v.landed.len()
            );
            if !compact && proofs.len() <= w {
                rows.push(Line::from(proofs).fg(OK));
            } else if !compact {
                rows.push(Line::from(format!("{} prior audits", v.audits)).fg(OK));
                rows.push(Line::from(format!("{} new landings", v.landed.len())).fg(OK));
            }
        }
        if let Some(route) = &v.route_summary {
            rows.push(Line::from(clip(&format!("  Route   {route}"), w)).fg(AQUA));
        }
        if !v.recovery.is_empty() && !self.detail && h >= 15 {
            let counts = v.repair_counts(w.saturating_sub(2));
            rows.push(Line::from(format!("  {counts}")).fg(AQUA).bold());
        }
        if !compact {
            let (prior, pending, disputed) = v.backlog();
            let proof = if medium {
                v.verification()
            } else {
                format!("{prior} verified  {pending} pending  {disputed} held")
            };
            rows.push(Line::from(format!("  {proof}")).fg(if disputed > 0 { CORAL } else { GOLD }));
        }
        if h >= 15 || v.stale() {
            let freshness = if w >= 68 {
                let status = v.freshness();
                let both = format!("{status}    {}", v.activity());
                if both.chars().count() + 2 <= w {
                    both
                } else {
                    status
                }
            } else {
                let time = v
                    .inventory_at
                    .map_or_else(|| "unsampled".into(), |ts| date(ts, v.at));
                if v.stale() {
                    format!("Stale check · R2 {time}")
                } else {
                    format!("R2 snapshot {time} UTC")
                }
            };
            rows.push(Line::from(format!("  {freshness}")).fg(if v.stale() {
                CORAL
            } else {
                MUTED
            }));
        }
        if wide
            || v.plan.is_none()
            || (v.remaining() == 0 && v.backlog().1 == 0 && v.backlog().2 == 0)
        {
            rows.push(Line::from(format!("  {}", v.range())).fg(TEXT).bold());
            if !compact {
                rows.push(
                    Line::from(format!("  {}", v.confidence(w.saturating_sub(2), true))).fg(MUTED),
                );
            }
        } else if let Some(p) = &v.plan {
            let tag = if p.conditional { " · conditional" } else { "" };
            let mut finish = format!("  Finish {} UTC", utc(p.eta));
            if w >= 43 {
                finish.push_str(&format!("  {}", left(p.eta, v.at)));
            }
            if w >= 64 {
                finish.push_str(tag);
            }
            rows.push(Line::from(finish).fg(TEXT).bold());
            if (w < 64 && h >= 12) || !compact {
                let detail = if w < 64 {
                    tag.to_owned()
                } else if p.conditional {
                    format!("  ·  Assumes release {} UTC", date(p.assumed_release, v.at))
                } else {
                    format!("  ·  {}", label(&p.bottleneck))
                };
                rows.push(Line::from(clip(&format!("  Plan {}{detail}", p.id), w)).fg(GOLD));
            }
            if !compact && w >= 46 {
                rows.push(
                    Line::from(format!("  {}", v.confidence(w.saturating_sub(2), w < 64)))
                        .fg(MUTED),
                );
            }
        }
        if h >= 23 && w >= 68 && matches!(self.tab, 0 | 4) && !self.detail {
            rows.extend(v.chart(w));
        }
        if !compact
            && self.tab != 4
            && let Some(p) = &v.plan
        {
            let caption = if w >= 112 {
                v.resources()
            } else if w >= 64 {
                format!(
                    "Free {}   Growth {}   Floor {}   Lanes {}",
                    size(p.free),
                    size(p.growth),
                    size(p.floor),
                    p.slots
                )
            } else {
                format!("Free {}   Lanes {}", size(p.free), p.slots)
            };
            rows.push(Line::from(format!("  {caption}")).fg(AQUA));
        }
        if !compact && (!v.gates.is_empty() || !v.failures.is_empty()) {
            let counts = format!(
                "{} gates   {} status errors · 1 to inspect",
                v.gates.len(),
                v.failures.len()
            );
            let summary = match v.gates.first() {
                Some(first) if v.gates.len() == 1 && v.failures.is_empty() => first.clone(),
                Some(first) if w >= 68 => format!("{counts}   {first}"),
                _ => counts,
            };
            rows.push(Line::from(clip(&format!("  {summary}"), w)).fg(CORAL));
        }
        let mut tabs = vec![Span::raw(" ")];
        for (i, name) in TABS.iter().enumerate() {
            let name = if medium {
                *name
            } else if self.tab == i {
                ["Lanes", "Plan", "Storage", "Repairs", "History"][i]
            } else {
                ""
            };
            let tag = format!(" {} {name} ", i + 1);
            tabs.push(if i == self.tab {
                tag.fg(AQUA).bold().underlined()
            } else {
                tag.fg(MUTED)
            });
        }
        rows.push(Line::from(tabs));
        let list = match self.tab {
            1 => v.schedule_list(w.saturating_sub(3)),
            2 => v.storage_list(w.saturating_sub(3)),
            3 => v.repair_list(w.saturating_sub(3)),
            4 => v.revisions(w.saturating_sub(3)),
            _ => v.lanes(w.saturating_sub(3)),
        };
        // Follow a selected job across replans, insertions and owner changes.
        if let Some(key) = &self.selected {
            if let Some(i) = list.items.iter().position(|item| &item.key == key) {
                self.index = i;
            } else if self.detail {
                self.detail = false;
                self.scroll = 0;
                self.inform("This record left the view.");
            }
        }
        self.index = self.index.min(list.items.len().saturating_sub(1));
        if list.items.is_empty() {
            self.detail = false;
        }
        let detail = self.detail;
        self.selected = if self.index > 0 || detail || (self.tab != 4 && self.selected.is_some()) {
            list.items.get(self.index).map(|i| i.key.clone())
        } else {
            None
        };
        let notice = self
            .notice
            .as_ref()
            .filter(|(_, start)| start.elapsed() < Duration::from_secs(5))
            .map(|(s, _)| s.as_str());
        let reserve = 1 + usize::from(notice.is_some() && h >= 15);
        let mut total_lines = 0;
        if detail {
            let item = &list.items[self.index];
            let epoch = item
                .key
                .strip_prefix("epoch:")
                .or_else(|| item.key.strip_prefix("recovery:"))
                .map_or(String::new(), |n| format!(" · Epoch {n}"));
            let counts = format!("{}/{}", self.index + 1, list.items.len());
            let caption = format!("  {}{epoch}   {counts}", TABS[self.tab]);
            let title = if caption.chars().count() <= w {
                caption
            } else {
                format!("  {}   {counts}", TABS[self.tab])
            };
            rows.push(Line::from(title).fg(AQUA));
            let mut body = vec![];
            let width = w.saturating_sub(5).max(1);
            for (i, paragraph) in item.detail.iter().enumerate() {
                for (j, t) in wrap(paragraph, width).into_iter().enumerate() {
                    let s = format!("{}{}", if j == 0 { "  " } else { "    " }, t);
                    body.push(if i == 0 {
                        Line::from(s).fg(item.tint).bold()
                    } else {
                        Line::from(s).fg(TEXT)
                    });
                }
            }
            self.page = h.saturating_sub(rows.len() + reserve).max(1);
            total_lines = body.len();
            self.scroll = self.scroll.min(body.len().saturating_sub(self.page));
            rows.extend(body.into_iter().skip(self.scroll).take(self.page));
        } else {
            rows.push(Line::from(format!("   {}", list.header)).fg(MUTED));
            if list.items.is_empty() {
                rows.push(Line::from(format!("   {}", list.empty)).fg(GOLD));
            }
            // Repair actions with summaries may span more lines than their
            // neighboring jobs. Keep the selected record in the viewport.
            let room = h.saturating_sub(rows.len() + reserve).max(1);
            self.scroll = self.scroll.min(self.index);
            let mut top = self.index;
            let mut used = list.items.get(top).map_or(0, |i| i.rows.len());
            while top > self.scroll && used + list.items[top - 1].rows.len() <= room {
                top -= 1;
                used += list.items[top].rows.len();
            }
            self.scroll = top;
            let mut used = 0;
            self.page = list
                .items
                .iter()
                .skip(self.scroll)
                .take_while(|i| {
                    used += i.rows.len();
                    used <= room
                })
                .count()
                .max(1);
            for (index, item) in list
                .items
                .iter()
                .enumerate()
                .skip(self.scroll)
                .take(self.page)
            {
                for (i, line) in item.rows.iter().enumerate() {
                    let selected = index == self.index;
                    let marker = match (selected, i) {
                        (true, 0) => " ▶ ",
                        (true, _) => " │ ",
                        _ => "   ",
                    };
                    rows.push(
                        Line::from(vec![
                            marker.fg(AQUA).bold(),
                            clip(line, w.saturating_sub(3)).fg(if i == 0 {
                                item.tint
                            } else {
                                MUTED
                            }),
                        ])
                        .style(if selected {
                            Style::new().bold()
                        } else {
                            Style::default()
                        }),
                    );
                }
            }
        }
        if h > reserve {
            rows.truncate(h - reserve);
            rows.resize(h - reserve, Line::default());
        }
        if reserve > 1
            && let Some(note) = notice
        {
            rows.push(Line::from(format!("  {}", clip(note, w.saturating_sub(2)))).fg(GOLD));
        }
        let mode = if detail { "Esc back" } else { "Enter inspect" };
        let idx = if list.items.is_empty() {
            0
        } else {
            self.index + 1
        };
        let quit = if self.attached { "q close" } else { "q quit" };
        let count = if detail {
            format!(
                "{}–{}/{total_lines}",
                self.scroll + 1,
                (self.scroll + self.page).min(total_lines)
            )
        } else {
            format!("{idx}/{}", list.items.len())
        };
        let footer = if let Some(input) = &self.jump {
            if w >= 53 {
                format!(" Go to epoch  /{input}▏    Enter open    Esc cancel")
            } else {
                format!(" Epoch /{input}▏  Esc cancel")
            }
        } else if v.controller.is_none() && w >= 58 {
            format!(" {count}   ↑↓ move   {mode}   / epoch   {quit}")
        } else if v.controller.is_none() && w >= 42 {
            format!(" {count}  {mode}  / find  q")
        } else if v.shadow() && w >= 68 {
            format!(" {count}   ↑↓ move   {mode}   / epoch   f replan   {quit}")
        } else if !v.shadow() && w >= 99 {
            format!(
                " {count}   ↑↓ move   {mode}   / epoch   p pause   d drain   r resume   f replan   {quit}"
            )
        } else if !v.shadow() && medium {
            format!(" {mode}  / epoch  p pause  d drain  r resume  f replan  {quit}")
        } else if w >= 48 {
            format!(" {count}  ↑↓  {mode}  / epoch  {quit}")
        } else if w >= 38 {
            format!(" {count}  {mode}  / find  q")
        } else {
            format!(" {count}  / find  {quit}")
        };
        let footer = match notice {
            Some(note) if reserve == 1 && self.jump.is_none() => clip(note, w),
            _ => footer,
        };
        rows.push(Line::from(footer).fg(TEXT));
        rows
    }
    fn draw(&mut self, frame: &mut Frame<'_>, view: &View) {
        let area = frame.area();
        let rows = self.compose(view, area.width as usize, area.height as usize);
        for (i, line) in rows.into_iter().take(area.height as usize).enumerate() {
            frame.render_widget(
                Paragraph::new(line),
                Rect::new(area.x, area.y + i as u16, area.width, 1),
            );
        }
    }
    fn key(&mut self, key: KeyCode, db: &State) -> Result<bool> {
        if let Some(input) = &mut self.jump {
            match key {
                KeyCode::Esc => self.jump = None,
                KeyCode::Backspace => {
                    input.pop();
                }
                KeyCode::Char(c @ '0'..='9') if input.len() < 7 => input.push(c),
                KeyCode::Enter => {
                    let s = self.jump.take().unwrap_or_default();
                    if let Ok(n) = s.parse::<u64>()
                        && (db.config.first..=db.config.last).contains(&n)
                    {
                        self.switch(1);
                        self.detail = true;
                        self.selected = Some(format!("epoch:{n}"));
                    } else {
                        self.inform(format!(
                            "Enter an epoch from {} to {}.",
                            db.config.first, db.config.last
                        ));
                    }
                }
                _ => {}
            }
            return Ok(true);
        }
        if !self.detail
            && matches!(
                key,
                KeyCode::Home
                    | KeyCode::End
                    | KeyCode::Up
                    | KeyCode::Down
                    | KeyCode::Char('j' | 'k')
                    | KeyCode::PageUp
                    | KeyCode::PageDown
            )
        {
            self.selected = None;
        }
        let cursor = if self.detail {
            &mut self.scroll
        } else {
            &mut self.index
        };
        match key {
            KeyCode::Char('q') => return Ok(false),
            KeyCode::Char('/') => {
                self.jump = Some(String::new());
                self.notice = None;
            }
            KeyCode::Char(c @ '1'..='5') => self.switch(c as usize - '1' as usize),
            KeyCode::Tab | KeyCode::Right => self.switch(self.tab + 1),
            KeyCode::BackTab | KeyCode::Left => self.switch(self.tab + 4),
            KeyCode::Home => *cursor = 0,
            KeyCode::End => *cursor = usize::MAX,
            KeyCode::Down | KeyCode::Char('j') => *cursor = cursor.saturating_add(1),
            KeyCode::Up | KeyCode::Char('k') => *cursor = cursor.saturating_sub(1),
            KeyCode::PageDown => *cursor = cursor.saturating_add(self.page),
            KeyCode::PageUp => *cursor = cursor.saturating_sub(self.page),
            KeyCode::Enter => {
                self.detail = !self.detail;
                self.scroll = 0;
            }
            KeyCode::Esc => {
                self.detail = false;
                self.scroll = 0;
            }
            KeyCode::Char(c @ ('p' | 'd' | 'r' | 'f')) => {
                if engine::controller(&db.conn)?.is_none() {
                    self.inform("Controller offline. Start run to enable controls.");
                    return Ok(true);
                }
                if c != 'f'
                    && !matches!(
                        state::get::<String>(&db.conn, "mode")?.as_deref(),
                        Some("execute" | "storage")
                    )
                {
                    self.inform("Replay controls are disabled. Press f to replan.");
                    return Ok(true);
                }
                let action = match c {
                    'p' => "pause",
                    'd' => "drain",
                    'r' => "resume",
                    _ => "replan",
                };
                engine::request(db, action)?;
                self.inform(format!("Requested {action}."));
            }
            _ => {}
        }
        Ok(true)
    }
}

struct RestoreTerminal;
impl Drop for RestoreTerminal {
    fn drop(&mut self) {
        let _ = terminal::disable_raw_mode();
        let _ = execute!(io::stdout(), LeaveAlternateScreen, crossterm::cursor::Show);
    }
}

pub fn run(db: &State, stop: &AtomicBool, attached: bool) -> Result<()> {
    if !io::stdout().is_terminal() || !io::stdin().is_terminal() {
        print!("{}", text(db, false)?);
        return Ok(());
    }
    terminal::enable_raw_mode()?;
    let _guard = RestoreTerminal;
    execute!(io::stdout(), EnterAlternateScreen)?;
    let mut terminal = Terminal::new(CrosstermBackend::new(io::stdout()))?;
    let mut browser = Browser {
        attached,
        ..Browser::default()
    };
    let mut version = -1;
    let mut view = View::read(db)?;
    while !stop.load(Ordering::Relaxed) {
        let current = db
            .conn
            .pragma_query_value(None, "data_version", |r| r.get::<_, i64>(0))?;
        // An abrupt controller exit may leave SQLite unchanged.
        if version != current
            || (view.controller.is_some() && engine::controller(&db.conn)? != view.controller)
        {
            view = View::read(db)?;
            version = current;
        }
        view.at = state::now();
        terminal.draw(|f| browser.draw(f, &view))?;
        if !event::poll(Duration::from_secs(1))? {
            continue;
        }
        if let Event::Key(k) = event::read()? {
            if k.kind == KeyEventKind::Release {
                continue;
            }
            if k.modifiers.contains(KeyModifiers::CONTROL) {
                if k.code == KeyCode::Char('c') {
                    break;
                }
                continue;
            }
            if k.kind == KeyEventKind::Repeat
                && !matches!(
                    k.code,
                    KeyCode::Up | KeyCode::Down | KeyCode::PageUp | KeyCode::PageDown
                )
            {
                continue;
            }
            match browser.key(k.code, db) {
                Ok(true) => {}
                Ok(false) => break,
                Err(_) => {
                    browser.inform("Control request failed. Check the private state directory.")
                }
            }
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::state::Campaign;
    use ratatui::backend::TestBackend;
    use std::fs;
    fn sample() -> Result<(tempfile::TempDir, State, State)> {
        let dir = tempfile::tempdir()?;
        let cfg = Campaign::new("test-node".into(), 201, 203, dir.path().join("data"))?;
        let owner = State::open(&dir.path().join("state"), Some(cfg), true)?;
        let mut e = owner.epoch(201)?;
        e.held = true;
        e.reason = "authorization: Bearer PRIVATE".into();
        owner.save(&mut e, "pending")?;
        let reader = State::open(&owner.dir, None, false)?;
        Ok((dir, owner, reader))
    }
    fn held_imports(db: &State) -> Result<()> {
        for mut e in db.epochs()? {
            e.imported = true;
            e.held = true;
            e.phase = Phase::Attention;
            db.save(&mut e, "import held")?;
        }
        Ok(())
    }
    fn plan(db: &State) -> Result<()> {
        let at = state::now();
        let p = Plan {
            id: 1,
            at,
            p10: at + 1000,
            eta: at + 3000,
            p90: at + 5000,
            previous: Some(at + 3100),
            assumed_release: at + 200,
            slots: 1,
            free: 2_000_000_000_000,
            floor: 200_000_000_000,
            growth: 100_000_000_000,
            conditional: true,
            bottleneck: "disk".into(),
            epochs: (201..=203)
                .map(|epoch| Forecast {
                    epoch,
                    lane: 1,
                    host: "test-node".into(),
                    start: at,
                    eta: at + 3000,
                    phase_eta: at + 60,
                    plan_only: false,
                    reserve: 100,
                    pct: 20.,
                    epoch_pct: 15.,
                    assumption: "model".into(),
                    stages: vec![planner::Stage {
                        phase: Phase::Warmup,
                        start: at,
                        end: at + 60,
                    }],
                })
                .collect(),
        };
        db.conn.execute(
            "INSERT INTO plans VALUES(1,?,?)",
            rusqlite::params![at, serde_json::to_string(&p)?],
        )?;
        db.conn.execute(
            "INSERT INTO tickets VALUES('test',201,'repair','never shown',NULL)",
            [],
        )?;
        Ok(())
    }
    #[test]
    fn repairs_track_generation_without_changing_shadow_controls() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        held_imports(&db)?;
        plan(&db)?;
        let stamp = state::now();
        let registered = engine::register(&db, false)?;
        let before = reader.conn.total_changes();
        for (n, stage) in [(201, "Retry"), (202, "Queued"), (203, "Coding")] {
            state::put(
                &db.conn,
                &format!("recovery:{n}"),
                &serde_json::json!({
                    "stage":stage, "detail":format!("Check evidence for {n}"),
                    "checked":stamp-20, "due":if n==201 {stamp+180}else{0},
                    "attempts":3, "verified":4, "total":5, "summary":"Bound the archive root",
                    "private_notes":"never render"
                }),
            )?;
        }
        state::put(&db.conn, "recovery_generation", &(db.generation - 1))?;
        assert!(!text(&reader, false)?.contains("Check evidence"));
        state::put(&db.conn, "recovery_generation", &db.generation)?;
        let mut view = View::read(&reader)?;
        view.at = stamp;
        assert_eq!(view.mode, "SHADOW · PAUSED");
        assert!(view.shadow() && view.holds().count() == 0 && view.active().is_empty());
        assert_eq!(
            view.recovery_rows()
                .iter()
                .map(|(e, _)| e.epoch)
                .collect::<Vec<_>>(),
            [203, 202, 201]
        );
        for all in [false, true] {
            let out = text(&reader, all)?;
            for expected in [
                "SHADOW · PAUSED",
                "1 running",
                "1 queued",
                "1 retry",
                "4/5 verified",
                "3 model turns",
                "Check evidence for 201",
                "Coding",
                "Bound the archive root",
                "due in",
            ] {
                assert!(out.contains(expected), "missing {expected} in {out}");
            }
            for rejected in ["Held epochs", "never render", "PRIVATE", "never shown"] {
                assert!(!out.contains(rejected));
            }
        }
        for list in [view.lanes(104), view.repair_list(104)] {
            assert_eq!(list.items.len(), 3);
            assert!(list.items[0].rows.join(" ").contains("updated 20s ago"));
            assert!(list.items[2].rows.join(" ").contains("due in 3m 00s"));
            let details = list.items[2].detail.join(" ");
            for part in [
                "Previous reason",
                "Next check",
                "Last update",
                "3 model turns",
            ] {
                assert!(details.contains(part), "{details}");
            }
        }
        for tab in [0, 3] {
            for width in [34, 68, 80, 145] {
                let mut b = Browser::default();
                b.switch(tab);
                let rows = b.compose(&view, width, 24);
                let display = rows
                    .iter()
                    .map(|s| clip(&s.to_string(), width))
                    .collect::<Vec<_>>()
                    .join("\n");
                assert!(
                    display.contains("SHADOW · PAUSED") && display.contains("Coding"),
                    "{display}"
                );
                assert!(!display.contains("r resume"));
                if width >= 68 {
                    assert!(display.contains("f replan"));
                }
                b.key(KeyCode::End, &reader)?;
                let rows = b.compose(&view, width, 24);
                assert!(rows.iter().any(|s| s.to_string().contains("Retry")));
            }
        }
        let mut browser = Browser::default();
        for c in ['p', 'r', 'd', 'f'] {
            browser.key(KeyCode::Char(c), &reader)?;
        }
        let reqs: Vec<_> = fs::read_dir(&db.dir)?
            .flatten()
            .filter(|entry| entry.file_name().to_string_lossy().starts_with("request-"))
            .collect();
        assert_eq!(reqs.len(), 1);
        assert_eq!(
            serde_json::from_slice::<serde_json::Value>(&fs::read(reqs[0].path())?)?["action"],
            "replan"
        );
        drop(registered);
        let offline = text(&reader, false)?;
        assert!(offline.contains("OFFLINE · PAUSED") && !offline.contains("Coding"));
        assert_eq!(reader.conn.total_changes(), before);
        Ok(())
    }
    #[test]
    fn route_and_storage_gate_are_visible_without_implying_an_operator_pause() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        let _active = engine::register(&db, true)?;
        state::put(&db.conn, "pause", &false)?;
        state::put(&db.conn, "pressure", &true)?;
        state::put(&db.conn, "recovery_generation", &db.generation)?;
        let route = "Storage needs 12 GiB · verify the previous checkpoint";
        state::put(
            &db.conn,
            "route_summary",
            &" Storage needs 12 GiB\n ·   verify the previous checkpoint ",
        )?;
        let view = View::read(&reader)?;
        assert_eq!(view.mode, "EXECUTE");
        assert_eq!(view.route_summary.as_deref(), Some(route));
        for entire in [true, false] {
            let status = text(&reader, entire)?;
            let mut lines = status.lines();
            assert!(lines.next().unwrap().ends_with("EXECUTE"));
            assert_eq!(lines.next().unwrap(), format!("Route   {route}"));
            assert!(lines.next().unwrap().contains("Disk pressure"));
            assert_eq!(status.matches(route).count(), 1);
        }
        for width in [34, 80, 130] {
            let lines = Browser::default().compose(&view, width, 24);
            let display = lines.iter().map(ToString::to_string).collect::<Vec<_>>();
            let pos = display.iter().position(|s| s.contains("Route   ")).unwrap();
            assert!(pos < 6 && display[pos].chars().count() <= width);
            assert!(display[pos].contains("Storage needs 12 GiB"));
            assert!(display.iter().any(|s| s.contains("Gate storage")));
        }
        state::put(&db.conn, "pause", &true)?;
        assert_eq!(View::read(&reader)?.mode, "EXECUTE · PAUSED");
        state::put(&db.conn, "drain", &true)?;
        assert_eq!(View::read(&reader)?.mode, "EXECUTE · DRAINING");
        state::put(&db.conn, "route_summary", &"Bearer PRIVATE")?;
        let status = text(&reader, false)?;
        assert!(!status.contains("PRIVATE"));
        assert!(status.contains("Route   [sensitive detail withheld]"));
        for blank in [serde_json::Value::Null, serde_json::json!(" \t ")] {
            state::put(&db.conn, "route_summary", &blank)?;
            assert!(!text(&reader, false)?.contains("Route   "));
        }
        Ok(())
    }
    #[test]
    fn repair_stages_keep_analysis_proposals_and_confirmations_distinct() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        held_imports(&db)?;
        let _active = engine::register(&db, false)?;
        state::put(&db.conn, "recovery_generation", &db.generation)?;
        let stamp = state::now();
        let set = |n: u64, stage: &str| {
            state::put(
                &db.conn,
                &format!("recovery:{n}"),
                &serde_json::json!({
                    "stage":stage,"detail":"Inspect evidence","checked":stamp,"due":stamp+120,
                    "verified":2,"total":3,"attempts":1
                }),
            )
        };
        set(201, "Reviewed")?;
        set(202, "Proposal")?;
        set(203, "Tested")?;
        let v = View::read(&reader)?;
        for listing in [
            v.lanes(110),
            v.repair_list(110),
            v.lanes(30),
            v.repair_list(30),
        ] {
            let records = &listing.items;
            assert_eq!(
                records.iter().map(|r| r.key.as_str()).collect::<Vec<_>>(),
                ["recovery:203", "recovery:202", "recovery:201"]
            );
            for (item, meaning) in records.iter().zip([
                "Tests confirmed the correction. No rollout.",
                "Syntax checked only. No rollout.",
                "Analysis only. No correction confirmed.",
            ]) {
                let visible = item
                    .rows
                    .join(" ")
                    .split_whitespace()
                    .collect::<Vec<_>>()
                    .join(" ");
                assert!(visible.contains(meaning), "{visible}");
                assert!(item.detail.join(" ").contains(meaning));
            }
            assert_ne!(records[1].tint, OK);
            assert_ne!(records[2].tint, OK);
        }
        for all in [false, true] {
            let status = text(&reader, all)?;
            for phrase in [
                "Analysis only",
                "Syntax checked only",
                "Tests confirmed the correction",
                "1 proposal",
                "1 tested",
                "1 analysis only",
                "No rollout",
                "Suggested",
            ] {
                assert!(status.contains(phrase), "{phrase} missing in {status}");
            }
            assert!(!status.contains("0 awaiting review"));
        }
        set(202, "Patch ready")?;
        let status = text(&reader, false)?;
        assert!(status.contains("Proposal") && status.contains("Syntax checked only"));
        assert!(!status.contains("Patch ready"));
        Ok(())
    }
    #[test]
    fn repair_work_precedes_capacity_and_scheduled_rechecks() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        held_imports(&db)?;
        let _active = engine::register(&db, false)?;
        state::put(&db.conn, "recovery_generation", &db.generation)?;
        let now = state::now();
        let set = |n: u64, stage: &str| {
            state::put(
                &db.conn,
                &format!("recovery:{n}"),
                &serde_json::json!({
                    "stage":stage,"detail":"Inspect evidence","checked":now,"due":now+60
                }),
            )
        };
        set(201, "Capacity")?;
        set(202, "Checking")?;
        set(203, "Investigating")?;
        let v = View::read(&reader)?;
        for width in [28, 34, 66, 118] {
            let counts = v.repair_counts(width);
            assert!(
                counts.contains("2 running") && counts.contains("1 capacity"),
                "{counts}"
            );
            assert!(!counts.contains("waiting") && counts.len() <= width);
        }
        for listing in [v.lanes(80), v.repair_list(80)] {
            assert!(listing.items[0].rows[0].contains("Checking"));
            assert!(listing.items[1].rows[0].contains("Investigating"));
            assert!(listing.items[2].rows[0].contains("Capacity"));
            assert!(listing.items[2].rows[0].contains("recheck"));
        }
        set(202, "Recheck")?;
        set(203, "Retry")?;
        let status = text(&reader, false)?;
        assert!(
            status.contains("1 retry")
                && status.contains("1 recheck")
                && status.contains("1 capacity")
        );
        let mut e = db.epoch(203)?;
        e.operation = Some(Uuid::new_v4());
        db.save(&mut e, "test")?;
        assert_eq!(View::read(&reader)?.activity(), "1 lane active");
        Ok(())
    }
    #[test]
    fn recovery_state_filters_fields_and_keeps_replay_separate() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        held_imports(&db)?;
        let online = engine::register(&db, false)?;
        state::put(&db.conn, "recovery_generation", &db.generation)?;
        state::put(
            &db.conn,
            "recovery:201",
            &serde_json::json!({
                "stage":"Checking patch","detail":"Check build","checked":state::now(),"due":0,
                "turns":1,"summary":"Bearer PRIVATE"
            }),
        )?;
        state::put(
            &db.conn,
            "recovery:202",
            &serde_json::json!({"stage": "invalid PRIVATE"}),
        )?;
        let mut e = db.epoch(203)?;
        e.operation = Some(Uuid::new_v4());
        e.phase = Phase::Generate;
        db.save(&mut e, "test")?;
        let v = View::read(&reader)?;
        assert_eq!(v.active().len(), 1);
        let listed = v.lanes(100);
        assert_eq!(listed.items[0].key, "epoch:203");
        assert_eq!(listed.items[1].key, "recovery:201");
        let out = text(&reader, false)?;
        assert!(
            out.contains("Checking patch")
                && out.contains("1 model turn")
                && out.contains("Unreadable progress")
        );
        assert!(!out.contains("PRIVATE"));
        drop(online);
        let _enabled = engine::register(&db, true)?;
        let executing = View::read(&reader)?;
        assert_eq!(executing.mode, "EXECUTE · PAUSED");
        assert!(!executing.shadow());
        assert!(executing.recovery.contains_key(&201));
        // Releasing an import or dropping the held flag hides even a malformed
        // old progress record before deserialization, across all projections.
        let mut released = db.epoch(201)?;
        released.held = false;
        db.save(&mut released, "hold released")?;
        let mut local = db.epoch(202)?;
        local.imported = false;
        db.save(&mut local, "import cleared")?;
        assert!(View::read(&reader)?.recovery.is_empty());
        for entire in [true, false] {
            let status = text(&reader, entire)?;
            assert!(!status.contains("Check build") && !status.contains("Unreadable progress"));
        }
        Ok(())
    }
    fn traffic_fixture() -> Result<(View, Epoch)> {
        let (_dir, db, r) = sample()?;
        plan(&db)?;
        let mut v = View::read(&r)?;
        v.controller = Some(3);
        v.mode = "EXECUTE";
        v.at = 2000;
        v.owners_checked = Some(1941);
        let mut e = Epoch::new(256, 1000);
        e.imported = true;
        e.phase = Phase::External;
        e.owner = Some(state::Owner {
            host: "test-node".into(),
            unit: "test.service".into(),
            iid: "a".repeat(32),
            boot: "b".into(),
            pid: 12,
            ticks: 14,
            cgroup: "test".into(),
            exe: "/test".into(),
            ram: 100,
            cpus: "0".into(),
            phase: "upload-readback".into(),
            observed: 1000,
            matched: true,
            remote: false,
        });
        v.traffic = Some(
            serde_json::json!({"at":1990,"boot":"b","iid":"a".repeat(32),"pid":12,"ticks":14,
            "rx_bps":0,"tx_bps":0,"intervals":[{"start":1810,"end":1900,"rx":0,"tx":0},{"start":1900,"end":1990,"rx":0,"tx":0}]}),
        );
        Ok((v, e))
    }
    #[test]
    fn traffic_requires_fresh_matching_owners_and_distinguishes_silence_from_a_missing_sample()
    -> Result<()> {
        let (mut v, mut e) = traffic_fixture()?;
        assert_eq!(v.row_phase(&e), "Upload/readback");
        let t = v.traffic.as_mut().unwrap();
        t["generation"] = serde_json::json!(3);
        t["public_reader"] = serde_json::json!({"pid":14,"ticks":25});
        assert_eq!(v.row_phase(&e), "Public playback");
        assert!(!v.traffic_line(&e).unwrap().contains("Reader CPU"));
        v.traffic.as_mut().unwrap()["reader_cpu"] = serde_json::json!({"percent":0});
        assert!(v.traffic_line(&e).unwrap().contains("Reader CPU <1%"));
        v.traffic.as_mut().unwrap()["reader_cpu"]["percent"] = serde_json::json!(253);
        assert!(v.traffic_line(&e).unwrap().contains("Reader CPU 253%"));
        assert!(
            v.traffic_line(&e)
                .unwrap()
                .contains("playback result pending")
        );
        assert_eq!(v.progress(&e), "—");
        assert_eq!(e.owner.as_ref().unwrap().phase, "upload-readback");
        v.epochs = vec![e.clone()];
        assert!(v.lanes(120).items[0].rows[0].contains("Public playback"));
        for width in [64, 77, 110, 137] {
            let listing = v.lanes(width);
            let rows = &listing.items[0].rows[if width < 112 { 2 } else { 1 }..];
            assert!(rows.iter().all(|line| line.chars().count() <= width));
            assert!(rows.last().unwrap().contains("playback result pending"));
            assert!(rows.iter().any(|line| line.contains("Reader CPU 253%")));
        }
        assert!(
            v.details(&e)
                .iter()
                .any(|line| line.contains("Public reader PID 14"))
        );
        for checked in [None, Some(1800), Some(2001)] {
            v.owners_checked = checked;
            assert_eq!(v.row_phase(&e), "Upload/readback");
        }
        v.owners_checked = Some(1941);
        for (key, bad) in [
            ("generation", serde_json::json!(2)),
            ("at", serde_json::json!(1849)),
            ("at", serde_json::json!(2001)),
            ("pid", serde_json::json!(10)),
            ("public_reader", serde_json::json!({"pid":12,"ticks":25})),
            ("public_reader", serde_json::json!({"pid":16,"ticks":13})),
        ] {
            let old = v.traffic.as_mut().unwrap()[key].take();
            v.traffic.as_mut().unwrap()[key] = bad;
            assert_eq!(v.row_phase(&e), "Upload/readback");
            assert!(
                !v.traffic_line(&e)
                    .unwrap_or_default()
                    .contains("Reader CPU")
            );
            v.traffic.as_mut().unwrap()[key] = old;
        }
        v.traffic.as_mut().unwrap()["public_reader"] = serde_json::Value::Null;
        let quiet = v.traffic_line(&e).unwrap();
        assert!(quiet.contains("no byte change for 3m 00s"));
        assert!(quiet.contains("verified bytes pending"));
        assert!(!quiet.contains("Reader CPU") && !quiet.contains("partial"));
        v.traffic.as_mut().unwrap()["service_seconds_left"] = serde_json::json!(3610);
        assert!(
            v.traffic_line(&e)
                .unwrap()
                .contains("Service limit in 1h 00m")
        );
        v.traffic.as_mut().unwrap()["service_seconds_left"] = serde_json::json!(8);
        assert!(v.traffic_line(&e).unwrap().contains("Check service timer"));
        v.traffic.as_mut().unwrap()["intervals"][0]["rx"] = serde_json::json!(180_000_000);
        let active = v.traffic_line(&e).unwrap();
        assert!(active.contains("3m 00s avg in 1.0MB/s"));
        assert!(!active.contains("no byte change"));
        v.traffic.as_mut().unwrap()["intervals"] = serde_json::Value::Null;
        let missing = v.traffic_line(&e).unwrap();
        assert!(!missing.contains("avg") && !missing.contains("no byte change"));
        v.traffic.as_mut().unwrap()["rx_partial"] = serde_json::json!(true);
        let partial = v.traffic_line(&e).unwrap();
        assert!(partial.contains("TCP in 0B/s (partial)  out 0B/s ·"));
        assert!(!partial.contains("no byte change"));
        v.owners_checked = Some(1800);
        assert!(v.traffic_line(&e).is_none());
        v.owners_checked = Some(1999);
        e.owner.as_mut().unwrap().ticks += 1;
        assert!(v.traffic_line(&e).is_none());
        Ok(())
    }
    #[test]
    fn public_playback_clock_is_independent_of_the_rolling_reservation() -> Result<()> {
        let (mut v, e) = traffic_fixture()?;
        let mut f = v.forecasts.remove(&201).unwrap();
        f.epoch = e.epoch;
        f.plan_only = true;
        let t = v.traffic.as_mut().unwrap();
        t["generation"] = serde_json::json!(3);
        t["public_reader"] = serde_json::json!({"pid":14,"ticks":25});
        t["service_seconds_left"] = serde_json::json!(3610);
        v.epochs = vec![e.clone()];
        // The owner is unchanged as a new plan moves past the service limit.
        for (age, eta) in [(10, 5400), (70, 5600), (100, 6300)] {
            v.at = 1990 + age;
            v.owners_checked = Some(v.at);
            f.eta = eta;
            v.forecasts.insert(e.epoch, f.clone());
            assert_eq!(v.schedule(&e), "Live ETA unknown");
            for width in [42, 77, 137] {
                let plan = v.schedule_list(width);
                let row = &plan.items[0];
                assert!(row.rows.join(" ").contains("Service limit 01:33 UTC"));
                assert!(!row.rows.join(" ").contains("Model"));
                let lanes = v.lanes(width);
                assert!(lanes.items[0].rows.join(" ").contains("01:33 UTC"));
                assert!(!row.detail.join(" ").contains("Finish "));
            }
        }
        assert!(v.traffic_line(&e).unwrap().contains("58m 30s"));
        v.traffic.as_mut().unwrap()["service_seconds_left"] = serde_json::json!(90);
        let expired = v.schedule_list(77).items[0].rows.join(" ");
        assert!(expired.contains("Check service timer"));
        assert!(!expired.contains("01:33"));
        assert_eq!(v.forecast(&e).unwrap().eta, 6300);
        Ok(())
    }
    #[test]
    fn playback_limit_needs_fresh_matched_evidence() -> Result<()> {
        let (mut v, e) = traffic_fixture()?;
        let mut f = v.forecasts.remove(&201).unwrap();
        f.epoch = e.epoch;
        f.plan_only = true;
        v.forecasts.insert(e.epoch, f);
        let t = v.traffic.as_mut().unwrap();
        t["generation"] = serde_json::json!(3);
        t["public_reader"] = serde_json::json!({"pid":14,"ticks":25});
        t["service_seconds_left"] = serde_json::json!(3610);
        v.epochs = vec![e.clone()];
        let schedule = |v: &View| v.schedule_list(77).items[0].rows.join(" ");
        assert!(schedule(&v).contains("01:33 UTC"));
        for (key, bad) in [
            ("generation", serde_json::json!(2)),
            ("at", serde_json::json!(1849)),
            ("iid", serde_json::json!("b".repeat(32))),
            ("public_reader", serde_json::Value::Null),
            ("service_seconds_left", serde_json::Value::Null),
            ("service_seconds_left", serde_json::json!(-1)),
            ("service_seconds_left", serde_json::json!(86401)),
        ] {
            let t = v.traffic.as_mut().unwrap();
            let old = std::mem::replace(&mut t[key], bad);
            assert!(!schedule(&v).contains("Service limit"), "{key}");
            v.traffic.as_mut().unwrap()[key] = old;
        }
        v.forecasts.get_mut(&e.epoch).unwrap().plan_only = false;
        assert!(!schedule(&v).contains("Service limit"));
        Ok(())
    }
    #[test]
    fn stale_measurements_never_appear_as_current_rates() {
        let mut e = Epoch::new(256, 1000);
        e.sample.at = 1000;
        e.sample.sps = Some(3.5);
        assert_eq!(current_rates(&e, 1180).1, "3.50");
        assert_eq!(current_rates(&e, 1181).1, "—");
        assert_eq!(current_rates(&e, 999).1, "—");
    }
    #[test]
    fn read_only_and_no_sensitive_payloads() -> Result<()> {
        let (_dir, db, r) = sample()?;
        let before = r.conn.total_changes();
        let initial = text(&r, true)?;
        assert!(initial.contains("Awaiting first"));
        assert!(!initial.contains("PRIVATE"));
        plan(&db)?;
        let all = text(&r, true)?;
        assert!(
            all.contains("0/3 ready pairs")
                && all.contains("0 new landings")
                && all.contains("P10")
                && all.contains("earlier")
                && all.contains("conditional")
        );
        assert!(all.contains("203") && all.contains("Warm up"));
        assert_eq!(r.conn.total_changes(), before);
        Ok(())
    }
    #[test]
    fn prior_pairs_separate_from_landings_and_holds() -> Result<()> {
        let (_dir, db, r) = sample()?;
        plan(&db)?;
        let mut old = db.epoch(201)?;
        old.inventory = "ready-pair".into();
        old.held = false;
        old.audit = true;
        old.phase = Phase::ReadyPair;
        db.save(&mut old, "prior")?;
        let mut idle = db.epoch(202)?;
        idle.inventory = "missing".into();
        idle.phase = Phase::LocalChecks;
        db.save(&mut idle, "queued")?;
        let mut fresh = db.epoch(203)?;
        fresh.inventory = "ready-pair".into();
        fresh.phase = Phase::Landed;
        fresh.landed = Some(state::now());
        db.save(&mut fresh, "completed")?;
        db.conn.execute(
            "INSERT INTO landings VALUES(203,'task',?,'{}')",
            [state::now()],
        )?;
        state::put(&db.conn, "gate:storage", &"missing lock")?;
        state::put(&db.conn, "gate:ok", &None::<String>)?;
        state::put(&db.conn, "gate:private", &"authorization: Bearer PRIVATE")?;
        state::put(
            &db.conn,
            "status_failures",
            &BTreeMap::from([(202, "stale status")]),
        )?;
        let v = View::read(&r)?;
        assert!(v.active().is_empty());
        assert_eq!(v.holds().count(), 1);
        assert!(
            v.details(&idle)
                .join(" ")
                .contains("Status 202   stale status")
        );
        assert!(
            v.details(&old)
                .join(" ")
                .contains("Gate storage   missing lock")
        );
        assert!(v.chart(100)[1].to_string().contains("1 projected"));
        let out = text(&r, false)?;
        for part in [
            "2/3 ready pairs",
            "1 missing",
            "1 prior accepted playback audit",
            "1 new landing",
            "stale status",
            "missing lock",
            "Held epochs",
        ] {
            assert!(out.contains(part), "{part}");
        }
        assert!(!out.contains("PRIVATE") && !out.contains("Gate ok"));
        for width in [34, 68, 72, 102, 150] {
            let display = Browser::default()
                .compose(&v, width, 24)
                .iter()
                .map(|line| clip(&line.to_string(), width))
                .collect::<Vec<_>>()
                .join("\n");
            for part in ["2/3 ready", "1 missing", "1 prior", "1 new landing"] {
                assert!(display.contains(part), "{part} at {width}");
            }
        }
        idle.operation = Some(Uuid::new_v4());
        db.save(&mut idle, "started")?;
        assert_eq!(View::read(&r)?.active().len(), 1);
        Ok(())
    }
    #[test]
    fn all_views_and_widths_render() -> Result<()> {
        let (_dir, db, r) = sample()?;
        plan(&db)?;
        let view = View::read(&r)?;
        let mut b = Browser::default();
        for tab in 0..5 {
            b.switch(tab);
            for (width, height) in [(34, 14), (82, 24), (140, 40)] {
                let mut ui = Terminal::new(TestBackend::new(width, height))?;
                for detail in [false, true] {
                    b.detail = detail;
                    ui.draw(|f| b.draw(f, &view))?;
                    assert!(
                        ui.backend()
                            .buffer()
                            .content
                            .iter()
                            .all(|cell| cell.bg == Color::Reset),
                        "terminal background overridden on tab {tab}, detail {detail}"
                    );
                    let bytes = ui
                        .backend()
                        .buffer()
                        .content
                        .iter()
                        .map(|c| c.symbol())
                        .collect::<String>();
                    assert!(bytes.contains("201–203") && bytes.contains("Finish"));
                    assert!(!bytes.contains("PRIVATE") && !bytes.contains("never shown"));
                }
            }
        }
        assert!(b.key(KeyCode::End, &r)?);
        assert!(!b.key(KeyCode::Char('q'), &r)?);
        Ok(())
    }
    #[test]
    fn controller_generation_refresh_and_key_contract() -> Result<()> {
        let (_dir, owner, r) = sample()?;
        let mut b = Browser::default();
        assert!(engine::request(&r, "replan").is_err());
        let dir = owner.dir.clone();
        drop(owner);
        let owner = State::open(&dir, None, true)?;
        let fresh = owner.generation;
        assert!(fresh > r.generation);
        let _active = engine::register(&owner, true)?;
        for c in ['p', 'd', 'r', 'f'] {
            b.key(KeyCode::Char(c), &r)?;
        }
        assert!(engine::request(&r, "delete").is_err());
        let mut got = vec![];
        for e in fs::read_dir(&r.dir)? {
            let item = e?;
            if !item.file_name().to_string_lossy().starts_with("request-") {
                continue;
            }
            let j: serde_json::Value = serde_json::from_slice(&fs::read(item.path())?)?;
            assert_eq!(j["generation"], fresh);
            got.push(j["action"].as_str().unwrap().to_owned());
        }
        got.sort_unstable();
        assert_eq!(got, ["drain", "pause", "replan", "resume"]);
        assert!(owner.paused()?);
        Ok(())
    }
    #[test]
    fn jump_tracks_epoch_through_reordering_and_escape() -> Result<()> {
        let (_dir, db, r) = sample()?;
        plan(&db)?;
        let mut v = View::read(&r)?;
        let mut b = Browser::default();
        for c in "/202".chars() {
            b.key(KeyCode::Char(c), &r)?;
        }
        b.key(KeyCode::Enter, &r)?;
        b.compose(&v, 80, 24);
        assert_eq!((b.tab, b.detail, b.index), (1, true, 1));
        v.forecasts.get_mut(&202).unwrap().start += 600;
        b.compose(&v, 80, 24);
        assert_eq!(b.index, 2);
        assert_eq!(b.selected.as_deref(), Some("epoch:202"));
        b.key(KeyCode::Esc, &r)?;
        b.compose(&v, 80, 24);
        assert!(!b.detail);
        assert_eq!(b.index, 2);
        b.key(KeyCode::Up, &r)?;
        b.compose(&v, 80, 24);
        assert_eq!(b.selected.as_deref(), Some("epoch:203"));
        for c in "/204".chars() {
            b.key(KeyCode::Char(c), &r)?;
        }
        b.key(KeyCode::Enter, &r)?;
        assert!(b.notice.as_ref().unwrap().0.contains("201 to 203"));
        assert_eq!(b.index, 1);
        b.switch(2);
        b.key(KeyCode::Enter, &r)?;
        b.compose(&v, 80, 24);
        assert!(!b.detail);
        Ok(())
    }
    #[test]
    fn owner_check_is_independent_of_plan_and_shadow_refuses_execution() -> Result<()> {
        let (_dir, db, r) = sample()?;
        let active = engine::register(&db, false)?;
        let at = state::now();
        state::put(&db.conn, "owners_checked", &(db.generation - 1, at))?;
        assert!(View::read(&r)?.freshness().contains("pending"));
        state::put(&db.conn, "owners_checked", &(db.generation, at))?;
        plan(&db)?;
        let mut v = View::read(&r)?;
        v.at = at + 126;
        assert!(v.stale() && v.freshness().contains("stale"));
        let mut b = Browser::default();
        for c in ['p', 'd', 'r'] {
            b.key(KeyCode::Char(c), &r)?;
        }
        let count = || {
            fs::read_dir(&r.dir)
                .unwrap()
                .flatten()
                .filter(|e| e.file_name().to_string_lossy().starts_with("request-"))
                .count()
        };
        assert_eq!(count(), 0);
        b.key(KeyCode::Char('f'), &r)?;
        assert_eq!(count(), 1);
        drop(active);
        assert!(View::read(&r)?.mode.contains("OFFLINE"));
        b.key(KeyCode::Char('f'), &r)?;
        assert_eq!(count(), 1);
        Ok(())
    }
    #[test]
    fn compact_tables_leave_room_for_remaining_time() -> Result<()> {
        let (_dir, db, r) = sample()?;
        plan(&db)?;
        let mut view = View::read(&r)?;
        view.epochs[0].operation = Some(Uuid::new_v4());
        for f in view.forecasts.values_mut() {
            f.start += 400 * 86400;
            f.eta += 401 * 86400;
        }
        for width in [30, 54, 64, 77, 95, 109, 112, 132] {
            for list in [
                view.storage_list(width),
                view.lanes(width),
                view.schedule_list(width),
            ] {
                assert!(
                    list.header.chars().count() <= width,
                    "width {width} header {}",
                    list.header
                );
                if let Some(row) = list.items.first() {
                    for line in &row.rows {
                        assert!(line.chars().count() <= width, "width {width} line {line}");
                    }
                }
            }
        }
        for columns in [68, 80, 90, 95, 112, 140] {
            let rows = Browser::default().compose(&view, columns, 24);
            let summary = rows
                .iter()
                .map(ToString::to_string)
                .collect::<Vec<_>>()
                .join("\n");
            assert_eq!(
                summary.matches("Assumes release").count(),
                1,
                "width {columns}"
            );
        }
        assert_eq!(wrap("hello → world", 7), ["hello →", "world"]);
        assert_eq!(wrap("δοκιμή", 3), ["δοκ", "ιμή"]);
        Ok(())
    }
    #[test]
    fn exhausted_estimate_preserves_schedule_without_a_false_countdown() -> Result<()> {
        let (_dir, db, r) = sample()?;
        plan(&db)?;
        let mut v = View::read(&r)?;
        v.epochs[0].operation = Some(Uuid::new_v4());
        let f = v.forecasts.get_mut(&201).unwrap();
        let mut legacy = serde_json::to_value(&*f)?;
        legacy.as_object_mut().unwrap().remove("plan_only");
        assert!(!serde_json::from_value::<Forecast>(legacy)?.plan_only);
        f.plan_only = true;
        for width in [42, 77, 137] {
            let lanes = v.lanes(width);
            let row = &lanes.items[0];
            let text = row.rows.join(" ");
            assert!(text.contains("unknown") && !text.contains("1m 00s"));
            assert!(row.detail.join(" ").contains("Live ETA unknown"));
        }
        assert!(v.schedule(&v.epochs[0]).contains("Model"));
        assert!(v.range().contains("Finish"));
        Ok(())
    }
    #[test]
    fn year_boundary_and_elapsed_etas() {
        assert!(date(1_767_225_600, 1_767_225_599).starts_with("2026-01-01"));
        assert_eq!(left(900, 910), "late 10s");
        assert_eq!(movement(10, Some(5)), "5s later");
        assert_eq!(meter(100., 8), "━━━━━━━━");
    }
}
