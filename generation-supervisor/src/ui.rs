//! A read-only projection of one SQLite snapshot. No worker discovery, cloud
//! operations or scheduling run on redraw. Commands are requests to the owner.
use crate::{
    engine,
    planner::{self, Forecast, Plan, diagnostic_replay},
    state::{self, Epoch, Phase, State},
    storage::{self, StorageSummary},
};
use anyhow::Result;
use chrono::{DateTime, Datelike, Utc};
use chrono_tz::Tz;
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

mod activity;
mod compact;
pub mod connect;
mod dashboard;
mod handoff;
pub use handoff::r2_handoff;
mod inventory;
mod marker;
mod offload;
mod usage;
use offload::Group;

const AQUA: Color = Color::Rgb(87, 214, 205);
const BLUE: Color = Color::Rgb(118, 180, 255);
const VIOLET: Color = Color::Rgb(193, 161, 255);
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
fn intake_label(intake: &state::Intake) -> String {
    // Intake stores a compact ASCII representation. The UI uses the same
    // en-dash range glyph as the long-standing campaign headline.
    intake.label().replace('-', "–")
}
fn display_zone(explicit: Option<&str>, system: Option<&str>) -> Tz {
    explicit
        .and_then(|s| {
            let name = s.trim_start_matches(':');
            name.strip_prefix("/usr/share/zoneinfo/")
                .unwrap_or(name)
                .parse()
                .ok()
        })
        .or_else(|| {
            system
                .filter(|s| !matches!(*s, "Etc/UTC" | "UTC" | "Etc/GMT" | "GMT"))
                .and_then(|s| s.parse().ok())
        })
        .unwrap_or(chrono_tz::America::New_York)
}

fn local_time(ts: i64) -> Option<DateTime<Tz>> {
    static ZONE: std::sync::OnceLock<Tz> = std::sync::OnceLock::new();
    let zone = ZONE.get_or_init(|| {
        display_zone(
            std::env::var("TZ").ok().as_deref(),
            iana_time_zone::get_timezone().ok().as_deref(),
        )
    });
    DateTime::<Utc>::from_timestamp(ts, 0).map(|d| d.with_timezone(zone))
}

fn timestamp(ts: i64) -> String {
    local_time(ts).map_or_else(
        || "—".into(),
        |d| d.format("%Y-%m-%d %-I:%M %p %Z").to_string(),
    )
}
fn clock(ts: i64) -> String {
    local_time(ts).map_or_else(|| "—".into(), |d| d.format("%-I:%M %p %Z").to_string())
}
fn date(ts: i64, reference: i64) -> String {
    match (local_time(ts), local_time(reference)) {
        (Some(d), Some(r)) if d.year() == r.year() => d.format("%b %d %-I:%M %p %Z").to_string(),
        _ => timestamp(ts),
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
/// Group measurements after rounding. Identifiers, clocks and dates stay literal.
fn grouped(n: impl ToString) -> String {
    let text = n.to_string();
    let end = text.find('.').unwrap_or(text.len());
    let mut out = String::with_capacity(text.len() + end / 3);
    for (i, ch) in text.chars().enumerate() {
        if i > 0 && i < end && (end - i).is_multiple_of(3) {
            out.push(',');
        }
        out.push(ch);
    }
    out
}
fn size(n: u64) -> String {
    for (unit, factor) in [
        ("TB", 1_000_000_000_000),
        ("GB", 1_000_000_000),
        ("MB", 1_000_000),
        ("kB", 1000),
    ] {
        if n >= factor {
            return format!(
                "{}{unit}",
                grouped(format!("{:.1}", n as f64 / factor as f64))
            );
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
        .map_or_else(|| "—".into(), |v| grouped(format!("{v:.places$}")))
}
fn throughput(n: Option<f64>) -> String {
    n.filter(|v| v.is_finite() && *v >= 0.)
        .map_or_else(|| "—".into(), |v| format!("{}/s", size(v as u64)))
}
// Keep the row and the local total on the same unrounded measurements.
// A playback estimate replaces (never supplements) the raw lane rate.
#[derive(Clone, Copy, Default)]
struct LaneRates {
    tps: Option<f64>,
    estimated_tps: bool,
    sps: Option<f64>,
    estimated_sps: bool,
    bps: Option<f64>,
    estimated_bps: bool,
}

fn rate_label(value: Option<f64>, places: usize, estimated: bool) -> String {
    let text = rate(value, places);
    if estimated && text != "—" {
        format!("~{text}")
    } else {
        text
    }
}

impl LaneRates {
    fn display(self) -> (String, String, String) {
        (
            rate_label(self.tps, 0, self.estimated_tps),
            rate_label(self.sps, 2, self.estimated_sps),
            if self.estimated_bps {
                format!("~{}", throughput(self.bps))
            } else {
                throughput(self.bps)
            },
        )
    }
}

fn current_rates(e: &Epoch, at: i64) -> LaneRates {
    let s = &e.sample;
    if checking_local(e) || s.at <= 0 || !(0..=180).contains(&at.saturating_sub(s.at)) {
        return LaneRates::default();
    }
    // Upload measures acknowledged bytes. Ignore any leftover replay
    // counters, including samples written by older controllers.
    if e.phase == Phase::Upload {
        return LaneRates {
            bps: s.bps,
            ..Default::default()
        };
    }
    let valid = |v: &f64| v.is_finite() && *v >= 0.;
    let delivery = e.delivery_rates(at);
    let tps = delivery.and_then(|(tps, _)| tps).filter(valid);
    let sps = delivery.map(|(_, sps)| sps).filter(valid);
    LaneRates {
        tps: tps.or(s.tps.filter(valid)),
        estimated_tps: tps.is_some(),
        sps: sps.or(s.sps.filter(valid)),
        estimated_sps: sps.is_some(),
        bps: e.final_check(at).map_or(s.bps, |h| h.bps()),
        estimated_bps: false,
    }
}
fn meter(p: f64, w: usize) -> String {
    let filled = ((p.clamp(0., 100.) / 100.) * (w as f64)).floor() as usize;
    format!("{}{}", "━".repeat(filled), "─".repeat(w - filled))
}
// A guardian can retain the preceding transfer or slot counters while it
// checks a local file. Even an expired scan must mask those counters.
fn checking_local(e: &Epoch) -> bool {
    e.operation.is_some()
        && !e.imported
        && matches!(e.phase, Phase::Acquire | Phase::Warmup | Phase::Generate)
        && e.sample.local_scan.is_some()
}
fn scan_progress(scan: state::LocalScan) -> String {
    let (read, total) = (size(scan.read), size(scan.total));
    let rounding = if scan.read < scan.total && read == total {
        "…"
    } else {
        ""
    };
    format!("{read} / {total} read{rounding}")
}
fn phase(e: &Epoch) -> String {
    if diagnostic_replay(e) {
        return "Diagnostic replay".into();
    }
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
    if e.phase == Phase::Acquire
        && e.operation.is_some()
        && e.sample.verifying_since.is_some()
        && e.sample.local_scan.is_none()
    {
        return "Check snapshot".into();
    }
    if e.delivery_complete() {
        return "Verified".into();
    }
    e.phase.name().into()
}
fn ready(e: &Epoch) -> bool {
    e.inventory == "ready-pair"
}
fn admitted(e: &Epoch) -> bool {
    e.owner.as_ref().is_some_and(|o| o.matched) || e.operation.is_some()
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
fn stage_color(e: &Epoch) -> Color {
    match e.phase {
        Phase::Preflight | Phase::Acquire => BLUE,
        Phase::Warmup | Phase::LocalChecks | Phase::ValidateFix => VIOLET,
        Phase::Upload | Phase::Readback | Phase::Playback | Phase::Commit => OK,
        Phase::Repair | Phase::Reconcile => GOLD,
        Phase::Attention => CORAL,
        _ => AQUA,
    }
}
fn healthy(e: &Epoch) -> Color {
    if e.held || e.phase == Phase::Attention || e.owner.as_ref().is_some_and(|o| !o.matched) {
        CORAL
    } else if e.delivery_complete() {
        OK
    } else if admitted(e)
        || matches!(
            e.phase,
            Phase::Repair | Phase::ValidateFix | Phase::Reconcile
        )
    {
        stage_color(e)
    } else {
        TEXT
    }
}
struct Revision {
    free: Option<u64>,
    disk_capacity: Option<u64>,
    id: i64,
    at: i64,
    eta: i64,
    lo: i64,
    hi: i64,
    previous: Option<i64>,
    constraint: String,
}
struct Repair {
    activity: Option<String>,
    mark: Option<crate::repair::ReplayMark>,
    last: String,
    replay_exit: Option<String>,
    pending: usize,
    turns: usize,
    count: usize,
    running: bool,
    reviewing: bool,
    due: i64,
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
    budget: Option<compact::Budget>,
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
        let mut fields = Vec::new();
        if self.total > 0 {
            fields.push(format!("{}/{} receipts", self.verified, self.total));
        }
        if self.attempts > 0 && self.state() != WorkState::Reviewed {
            fields.push(format!(
                "{} attempt{}",
                self.attempts,
                if self.attempts == 1 { "" } else { "s" }
            ));
        }
        fields.join("   ")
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
        lines.push(self.action());
        let counts = self.counts();
        if !counts.is_empty() {
            lines.push(counts);
        }
        if let Some(summary) = self.summary() {
            lines.push(format!("Summary   {summary}"));
        }
        if self.checked > 0 {
            lines.push(format!("Last update   {}", timestamp(self.checked)));
        }
        if self.due > 0 {
            lines.push(format!("Next check    {}", timestamp(self.due)));
        }
        lines
    }
}
struct View {
    tip: Option<String>,
    host_average: Option<String>,
    host_psi: Option<f64>,
    activity: BTreeMap<uuid::Uuid, activity::Activity>,
    // Display only. Never write estimated timing into a worker receipt or SQLite.
    readback_at: BTreeMap<u64, i64>,
    intake: state::Intake,
    at: i64,
    node: String,
    mode: &'static str,
    route_summary: Option<String>,
    routes: serde_json::Value,
    controller: Option<i64>,
    inventory_at: Option<i64>,
    owners_checked: Option<i64>,
    epochs: Vec<Epoch>,
    forecasts: BTreeMap<u64, Forecast>,
    plan: Option<Plan>,
    storage: Vec<StorageSummary>,
    allocation: Option<crate::accounting::Report>,
    transfer_counts: BTreeMap<uuid::Uuid, offload::Counts>,
    history: Vec<Revision>,
    landed: BTreeMap<u64, i64>,
    repairs: BTreeMap<u64, Repair>,
    requests: BTreeMap<u64, crate::repair::ResourceRequest>,
    recovery: BTreeMap<u64, Recovery>,
    traffic: Option<serde_json::Value>,
    corrupt_epochs: Vec<u64>,
    gates: Vec<String>,
    failures: BTreeMap<u64, String>,
    missing: usize,
}

// Intake stops probing when no assigned epoch needs source work. Its last
// refusal can then outlive a successful sign-in. Recovery checks a different
// set of objects, so it must never clear an active intake gate or a retry.
fn idle_after_gcs_refresh(
    c: &rusqlite::Connection,
    routes: &serde_json::Value,
    epochs: &[Epoch],
    now: i64,
) -> Result<bool> {
    let Some(assigned) = routes["assigned"].as_array() else {
        return Ok(false);
    };
    if routes["binding_valid"] != true
        || routes["execution_release_current"] != true
        || assigned.is_empty()
        || !assigned.iter().all(|n| {
            epochs.iter().any(|e| {
                n.as_u64() == Some(e.epoch) && matches!(e.phase, Phase::Repair | Phase::Landed)
            })
        })
    {
        return Ok(false);
    }
    let Some(retry) = state::get::<i64>(c, "gcloud_retry")? else {
        return Ok(false);
    };
    let Some(checked) = state::get::<i64>(c, "recovery_gcs_at")? else {
        return Ok(false);
    };
    if retry <= 0
        || checked <= retry
        || !(0..crate::auth::RENEWAL_INTERVAL.as_secs() as i64)
            .contains(&now.saturating_sub(checked))
    {
        return Ok(false);
    }
    // Recovery uses the default SDK. It says nothing about a custom SDK,
    // a missing account, or whether the next intake object is accessible.
    let Some(home) = std::env::home_dir() else {
        return Ok(false);
    };
    let Some(sdk) = state::get::<crate::replay::Gcloud>(c, "gcloud")? else {
        return Ok(false);
    };
    if sdk.executable != std::path::Path::new("/home/linuxbrew/.linuxbrew/bin/gcloud")
        || sdk.config != home.join(".config/gcloud")
    {
        return Ok(false);
    }
    let Some(result) = state::get::<serde_json::Value>(c, "recovery_gcs")? else {
        return Ok(false);
    };
    if result["epoch"] != 264
        || result["authenticated"] != true
        || result["metadata_only"] != true
        || result["pins_sha256"] != crate::auth::PINS_SHA
        || !result["objects"]
            .as_object()
            .is_some_and(|objects| objects.len() == 3)
    {
        return Ok(false);
    }
    // Startup retains the last successful probe. Its event must follow
    // recovery_started, even when the controller restarted in the same second.
    // Bound the backwards scan on every redraw and retain the warning on a miss.
    let digest = state::sha(serde_json::to_vec(&result)?);
    let expected = serde_json::json!({"accepted":true,"sha":digest}).to_string();
    Ok(c.query_row(
        "SELECT coalesce((SELECT epoch=264 AND kind='recovery_gcs_checked' AND data=?1
          FROM events WHERE seq > (SELECT max(seq) FROM events) - 10000
          AND kind IN ('recovery_started','recovery_gcs_checked') ORDER BY seq DESC LIMIT 1),0)",
        [expected],
        |r| r.get(0),
    )?)
}

impl View {
    fn track_readback(&mut self, old: &Self) {
        self.readback_at.clear();
        if self.controller != old.controller
            || self.stale()
            || old.stale()
            || self.owners_checked.is_none()
            || old.owners_checked.is_none()
        {
            return;
        }
        for e in self.epochs.iter().filter(|e| e.phase == Phase::Readback) {
            if let Some(prev) = old.epochs.iter().find(|x| x.epoch == e.epoch)
                && let Some(advanced) =
                    e.readback_advance(prev, old.readback_at.get(&e.epoch).copied(), self.at)
            {
                self.readback_at.insert(e.epoch, advanced);
            }
        }
    }

    fn readback_estimate(&self, e: &Epoch) -> Option<(LaneRates, Option<i64>)> {
        if self.stale() || self.owners_checked.is_none() {
            return None;
        }
        let estimate = e
            .estimated_readback(self.at, self.readback_at.get(&e.epoch).copied())
            .filter(|m| m.fresh)?;
        let fraction = estimate.bps / e.archive_bytes as f64;
        Some((
            LaneRates {
                tps: estimate.transactions.map(|n| n as f64 * fraction),
                estimated_tps: estimate.transactions.is_some(),
                sps: Some(planner::SLOTS as f64 * fraction),
                estimated_sps: true,
                bps: Some(estimate.bps),
                estimated_bps: true,
            },
            estimate.remaining,
        ))
    }

    fn lane_rates(&self, e: &Epoch) -> LaneRates {
        if e.needs_readback_timing() {
            // A ten-second burst between two GiB checkpoints is not a sustained rate.
            return self.readback_estimate(e).map(|m| m.0).unwrap_or_default();
        }
        current_rates(e, self.at)
    }

    fn read(db: &State) -> Result<Self> {
        let tx = db.conn.unchecked_transaction()?;
        let current =
            state::get::<state::Campaign>(&tx, "campaign")?.unwrap_or_else(|| db.config.clone());
        let tip = crate::tip::summary(&tx, &current)?;
        let intake = state::Intake::load(&tx, &current)?;
        let epochs = db.epochs()?;
        let missing = epochs
            .iter()
            .filter(|e| {
                (intake.revision == 0 || intake.includes(e.epoch)) && e.inventory == "missing"
            })
            .count();
        let failures = state::get::<BTreeMap<u64, String>>(&tx, "status_failures")?
            .unwrap_or_default()
            .into_iter()
            .map(|(id, why)| (id, label(&why)))
            .collect();
        // Corruption persists independently of controller generations, repair
        // tickets and intake. Only the numeric key belongs on a public screen.
        let corrupt_epochs = handoff::epochs(&tx)?;
        let plan = planner::latest(&tx)?;
        // Calendar queries use Plan::unfinished(). Keep the plan intact
        // when building the per-epoch index used by the lane tables.
        let forecasts = plan
            .as_ref()
            .map(|p| p.epochs.iter().map(|f| (f.epoch, f.clone())).collect())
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
            (true, false, _) if controller_mode.as_deref() == Some("capture") => {
                if paused {
                    "LIVE · PAUSED"
                } else {
                    "LIVE · LOCAL"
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
        let mut route_summary = state::get::<serde_json::Value>(&tx, "route_summary")?
            .as_ref()
            .and_then(|value| value.as_str())
            .map(|s| label(s).split_whitespace().collect::<Vec<_>>().join(" "))
            .filter(|s| !s.is_empty());
        let routes = state::get::<serde_json::Value>(&tx, "routes")?
            .filter(|r| controller.is_some() && r["controller_generation"].as_i64() == controller)
            .unwrap_or_default();
        let generation = state::get::<i64>(&tx, "generation")?;
        let traffic = state::get(&tx, "transport:256")?;
        let mut recovery = BTreeMap::new();
        // The worker's generation fences its progress only. An epoch that
        // left the import hold must immediately revert to its current lane.
        let progress_generation = state::get::<Option<i64>>(&tx, "recovery_generation")?.flatten();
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
                    if name == "gcloud_error"
                        && reason == crate::auth::classify(b"login required")
                        && controller.is_some()
                        && controller == progress_generation
                        && idle_after_gcs_refresh(&tx, &routes, &epochs, state::now())?
                    {
                        continue;
                    }
                    gates.push(format!("Gate {}   {}", label(component), label(&reason)));
                }
            }
        }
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
        let hold = storage::StorageHold::read(
            &tx,
            controller,
            state::get::<bool>(&tx, "pressure")?.unwrap_or(false),
            &storage,
        )?;
        // The route cache refreshes independently of the batch journal.
        // Keep its details and any higher-priority operator or binding gate.
        if let Some(route) = &mut route_summary
            && let Some((prefix, details)) = route.split_once(" · ")
            && (matches!(prefix, "storage pressure" | "R2 batch" | "storage check")
                || (prefix == "execution enabled" && hold.is_some()))
        {
            *route = match hold {
                Some(reason) => format!("{} · {details}", reason.label()),
                None => details.to_owned(),
            };
        }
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
        if let Some(hold) = hold {
            if let Some(index) = gates.iter().position(|s| s.starts_with("Gate storage   ")) {
                let mut reason = gates.remove(index);
                if reason == "Gate storage   stale storage forecast" {
                    reason = "Gate storage   Waiting for a fresh capacity check".into();
                }
                gates.insert(0, reason);
            } else {
                let message = match hold {
                    storage::StorageHold::Disk => {
                        "Gate storage   Disk pressure has paused new starts"
                    }
                    storage::StorageHold::Batch => {
                        "Gate storage   Recheck capacity between R2 batches"
                    }
                    storage::StorageHold::Check => {
                        "Gate storage   Waiting for a fresh capacity check"
                    }
                };
                gates.insert(0, message.into());
            }
        }
        let transfer_counts = offload::counts(&tx, &storage, generation)?;
        let allocation = crate::accounting::latest(&tx)?;
        let mut history = vec![];
        {
            let mut stmt = tx.prepare(
                "SELECT id,at,json_extract(data,'$.eta'),json_extract(data,'$.p10'),
                 json_extract(data,'$.p90'),json_extract(data,'$.previous'),
                 json_extract(data,'$.bottleneck'),json_extract(data,'$.free'),
                 json_extract(data,'$.disk_capacity') FROM plans ORDER BY id DESC LIMIT 256",
            )?;
            let iter = stmt.query_map([], |r| {
                Ok(Revision {
                    id: r.get(0)?,
                    at: r.get(1)?,
                    eta: r.get(2)?,
                    lo: r.get(3)?,
                    hi: r.get(4)?,
                    previous: r.get(5)?,
                    constraint: r.get(6)?,
                    free: r.get(7)?,
                    disk_capacity: r.get(8)?,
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
                if (intake.revision == 0 || intake.includes(epoch))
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
                        activity: None,
                        replay_exit: None,
                        mark: None,
                        pending: r.get(2)?,
                        last: r.get(3)?,
                        turns: r.get(4)?,
                        running: false,
                        reviewing: false,
                        due: 0,
                    },
                ))
            })? {
                let (epoch, mut repair) = row?;
                let lane = if repair.pending == 1 {
                    crate::recovery::lane::label(&tx, &repair.last)?
                } else {
                    None
                };
                if repair.pending == 1
                    && let Some((phase, exit, slot)) =
                        crate::repair::replay_exit(db, epoch, &repair.last)
                {
                    let mut summary = format!("{} · exit {exit}", phase.name());
                    if let Some(n) = slot {
                        summary.push_str(&format!(" · last slot {}", grouped(n)));
                    }
                    if lane.is_none()
                        && let Some(label) =
                            crate::recovery::investigation::label(db, &repair.last)?
                    {
                        // The advisory review label checks its deadline, but can
                        // outlive the controller generation that started it.
                        if label == "investigating" {
                            let key = format!("investigation:{}", repair.last);
                            repair.reviewing = controller.is_some()
                                && state::get::<serde_json::Value>(&tx, &key)?
                                    .is_some_and(|r| r["generation"].as_i64() == controller);
                        }
                        if label != "investigating" || repair.reviewing {
                            summary.push_str(&format!(" · Agent {label}"));
                        }
                    }
                    repair.replay_exit = Some(summary);
                }
                if repair.pending > 0
                    && let Some(queue) =
                        state::get::<serde_json::Value>(&tx, &format!("repair:{}", repair.last))?
                {
                    repair.running =
                        controller.is_some() && queue["running"].as_i64() == controller;
                    repair.due = queue["due"].as_i64().unwrap_or_default();
                }
                if let Some(lane) = lane {
                    repair.running = controller.is_some() && lane.generation == controller;
                    repair.turns = lane.turns;
                    repair.due = lane.due;
                    repair.activity = lane.activity;
                    let detail = repair.replay_exit.take().unwrap_or_default();
                    let label = if lane.status == "working" && !repair.running {
                        "resuming"
                    } else {
                        &lane.status
                    };
                    repair.replay_exit = Some(if detail.is_empty() {
                        format!("Agent {label}")
                    } else {
                        format!("Agent {label} · {detail}")
                    });
                }
                if let Some(e) = epochs.iter().find(|e| e.epoch == epoch) {
                    repair.mark = crate::repair::replay_mark(db, e, &repair.last, repair.pending);
                }
                repairs.insert(epoch, repair);
            }
        }
        // Requests are attempt-bound evidence, independent of a running worker's usage.
        let mut requests = BTreeMap::new();
        for e in &epochs {
            match crate::repair::resource_request(db, e) {
                Ok(Some(request)) => {
                    requests.insert(e.epoch, request);
                }
                Ok(None) => {}
                Err(_) => gates.push(format!("Repair {}   Unreadable resource evidence", e.epoch)),
            }
        }
        // Older controllers only recorded available bytes. Use the campaign
        // filesystem as a baseline for those rows on the enrolled host only.
        let legacy_disk = history.iter().any(|r| r.disk_capacity.is_none())
            && state::get::<String>(&tx, "enrolled_host")?
                .is_some_and(|host| state::node().is_ok_and(|local| local == host));
        tx.commit()?;
        if legacy_disk && let Ok((_, Some(capacity))) = planner::disk_space(&db.config.root) {
            for revision in &mut history {
                revision.disk_capacity.get_or_insert(capacity);
            }
        }
        Ok(Self {
            tip,
            host_average: None,
            host_psi: None,
            activity: BTreeMap::new(),
            readback_at: BTreeMap::new(),
            intake,
            at: state::now(),
            node,
            mode,
            route_summary,
            routes,
            controller,
            inventory_at,
            owners_checked,
            epochs,
            plan,
            forecasts,
            storage,
            allocation,
            transfer_counts,
            history,
            landed,
            repairs,
            requests,
            recovery,
            traffic,
            corrupt_epochs,
            gates,
            failures,
            missing,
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
                    clock(limit.timestamp())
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
        // Repairs and local checks can begin between plans. The preceding
        // production percentage and ETA don't describe this work.
        if checking_local(e) || self.startup(e).is_some() {
            return None;
        }
        self.forecasts.get(&e.epoch).filter(|f| {
            f.stages.first().is_some_and(|s| s.phase == Phase::Repair) == diagnostic_replay(e)
        })
    }
    fn in_scope(&self, e: &Epoch) -> bool {
        self.intake.revision == 0 || self.intake.includes(e.epoch)
    }
    fn includes_epoch(&self, epoch: u64) -> bool {
        self.intake.revision == 0 || self.intake.includes(epoch)
    }
    fn active_scope(&self, e: &Epoch) -> bool {
        self.intake.revision == 0 || self.intake.in_range(e.epoch)
    }
    fn carryover(&self, e: &Epoch) -> bool {
        self.intake.carry.contains(&e.epoch)
    }
    fn scope_total(&self) -> usize {
        self.epochs.iter().filter(|e| self.in_scope(e)).count()
    }
    fn carryover_count(&self) -> usize {
        self.epochs
            .iter()
            .filter(|e| self.carryover(e) && !e.delivery_complete())
            .count()
    }
    fn verified(&self) -> usize {
        self.epochs
            .iter()
            .filter(|e| self.in_scope(e) && e.delivery_complete())
            .count()
    }
    fn remaining(&self) -> usize {
        self.scope_total().saturating_sub(self.verified())
    }
    fn active(&self) -> Vec<&Epoch> {
        self.epochs
            .iter()
            .filter(|e| self.in_scope(e) && admitted(e))
            .collect()
    }
    fn holds(&self) -> impl Iterator<Item = &Epoch> {
        self.epochs.iter().filter(|e| {
            self.in_scope(e)
                && !admitted(e)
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
                e.delivery_complete(),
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
            .filter(|e| self.in_scope(e))
            .filter_map(|e| self.recovery.get(&e.epoch).map(|r| (e, r)))
            .collect::<Vec<_>>();
        rows.sort_by_key(|(e, r)| (r.state(), if r.due > 0 { r.due } else { 0 }, e.epoch));
        rows
    }
    fn local_scan(&self, e: &Epoch) -> Option<state::LocalScan> {
        let scan = e.sample.local_scan?;
        if !checking_local(e)
            || !self.fresh_replay_sample(e)
            || scan.since <= 0
            || scan.since < e.owner.as_ref()?.observed
            || scan.since > e.sample.at
            || scan.total == 0
            || scan.read > scan.total
        {
            return None;
        }
        match (e.phase, scan.archive) {
            (Phase::Acquire | Phase::Warmup, None) => Some(scan),
            (Phase::Warmup | Phase::Generate, Some(n))
                if n == e.epoch
                    || (Some(n) == e.epoch.checked_add(1)
                        && e.private_tail.is_some_and(|tail| tail.through == n)) =>
            {
                Some(scan)
            }
            _ => None,
        }
    }
    fn row_phase(&self, e: &Epoch) -> String {
        let stage = || match self.local_scan(e) {
            Some(scan) => scan
                .archive
                .map_or_else(|| "Check snapshot".into(), |n| format!("Check {n} JET")),
            None => match self.startup(e) {
                Some(a) if diagnostic_replay(e) && a.restoring => "Diag restore".into(),
                Some(_) if diagnostic_replay(e) => phase(e),
                Some(a) if a.restoring => "Restore snapshot".into(),
                Some(_) => "Starting replay".into(),
                None => phase(e),
            },
        };
        if !self.active_scope(e) {
            if self.carryover(e) {
                return format!("Carryover · {}", stage());
            }
            return "Outside active range".into();
        }
        if !self.stale() && e.final_check(self.at).is_some() {
            return if e.phase == Phase::Commit {
                "Final checksum"
            } else {
                "Source recheck"
            }
            .into();
        }
        if e.phase == Phase::Commit && !e.imported {
            return "Confirm R2 pair".into();
        }
        if self.live_reader(e).is_some() {
            return "Public playback".into();
        }
        self.recovery
            .get(&e.epoch)
            .filter(|_| !admitted(e))
            .map_or_else(stage, Recovery::stage_name)
    }
    fn open_ticket(&self, e: &Epoch) -> bool {
        e.phase == Phase::Repair
            && !self.recovery.contains_key(&e.epoch)
            && self.repairs.get(&e.epoch).is_some_and(|r| r.pending > 0)
    }
    fn repair_counts(&self, width: usize) -> String {
        let count = |state| {
            self.recovery
                .values()
                .filter(|r| r.state() == state)
                .count()
        };
        let open: usize = self
            .epochs
            .iter()
            .filter(|e| self.in_scope(e) && self.open_ticket(e))
            .filter_map(|e| self.repairs.get(&e.epoch))
            .map(|r| r.pending)
            .sum();
        if self.recovery.is_empty() && open == 0 {
            return "No repairs scheduled".into();
        }
        let tickets = (open > 0).then(|| {
            (
                open,
                format!("{open} open ticket{}", if open == 1 { "" } else { "s" }),
            )
        });
        let parts = tickets.into_iter().chain(
            [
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
            }),
        );
        let mut omitted = self.recovery.len() + open;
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
        let inventory = self
            .inventory_at
            .map_or_else(|| "not sampled".to_owned(), |ts| date(ts, self.at));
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
        let carry = self.carryover_count();
        let carry = if carry == 0 {
            String::new()
        } else {
            format!(
                "   · {carry} unfinished carryover{}",
                if carry == 1 { "" } else { "s" }
            )
        };
        format!(
            "Epochs {}   {}/{} verified   {} missing{}{}   {}",
            intake_label(&self.intake),
            self.verified(),
            self.scope_total(),
            self.missing,
            self.unresolved(),
            carry,
            self.mode
        )
    }
    fn unresolved(&self) -> String {
        let n = self.remaining().saturating_sub(self.missing);
        if n == 0 {
            String::new()
        } else {
            format!("   {n} unresolved")
        }
    }
    fn delivery_summary(&self) -> String {
        let mut summary = format!("{} remaining", self.remaining());
        let recorded = self.landed.len();
        if recorded > 0 {
            let plural = if recorded == 1 { "" } else { "s" };
            summary.push_str(&format!(" · {recorded} new landing{plural}"));
        }
        let disputed = self
            .epochs
            .iter()
            .filter(|e| e.held && (ready(e) || e.phase == Phase::Landed))
            .count();
        if disputed > 0 {
            summary.push_str(&format!(" · {disputed} disputed"));
        }
        summary
    }
    fn lane_counts(&self) -> Option<String> {
        let p = self.plan.as_ref()?;
        let mut counts = format!(
            "Forecast {} slot{}",
            p.slots,
            if p.slots == 1 { "" } else { "s" }
        );
        if p.target != 0 || p.proven != 0 || p.trial != 0 {
            counts.push_str(&format!(
                " · Target {} · Proven high-water {}",
                p.target, p.proven
            ));
            if p.trial > 0 {
                counts.push_str(&format!(" · Trial {}", p.trial));
            }
        }
        let cold = self
            .storage
            .iter()
            .filter(|s| s.phase == storage::Phase::RemoteOnly && self.includes_epoch(s.epoch))
            .map(|s| s.epoch)
            .collect::<std::collections::BTreeSet<_>>()
            .len();
        counts.push_str(&format!(" · {cold} offloaded"));
        if let Some(r) = p.observed_ratio {
            counts.push_str(&format!(
                " · Plan JET:CAR {} ({} epochs)",
                compact::jet_car_ratio(Some((r.car_bytes, r.jet_bytes))),
                r.epochs
            ));
        }
        Some(counts)
    }
    fn lane_activity(&self) -> (usize, String) {
        let active = self.active();
        let diagnostics = active.iter().filter(|e| diagnostic_replay(e)).count();
        let mut label = String::from(if self.stale() { "last seen" } else { "active" });
        if diagnostics > 0 {
            label.push_str(&format!(" · {diagnostics} diagnostic"));
        }
        (active.len(), label)
    }
    fn activity(&self) -> String {
        let (active, label) = self.lane_activity();
        let held = self.holds().count();
        let noun = if active == 1 { "lane" } else { "lanes" };
        let mut summary = format!("{active} {noun} {label}");
        if held > 0 {
            summary.push_str(&format!("   {held} held"));
        }
        summary
    }
    fn range(&self) -> String {
        if self.remaining() == 0 {
            return "All archive and sidecar pairs verified".into();
        }
        match &self.plan {
            None => "Awaiting first committed forecast".into(),
            Some(p) => format!(
                "Finish {}    Left {}    {}    Plan {}{}",
                timestamp(p.eta),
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
            let release = format!("Assumes release {}", date(p.assumed_release, self.at));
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
        if let Some((plan, overlap, available)) = self.disk_budget() {
            let need = plan
                .floor
                .saturating_add(plan.growth)
                .saturating_add(overlap);
            let balance = if need > plan.free {
                format!("Short {}", size(need - plan.free))
            } else {
                format!("Available {}", size(available))
            };
            return format!(
                "{}   Free {}   Reserved {}   {balance}   Growth {}   Safety {}   Transfers {}   Parked {}",
                label(&self.node),
                size(plan.free),
                size(plan.free - available),
                size(plan.growth),
                size(plan.floor),
                size(overlap),
                size(parked),
            );
        }
        match &self.plan {
            Some(p) => format!(
                "{}   Free {}   Growth {}   Reserve {}   Balance {}{}   Parked {}",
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
            ),
            None => format!(
                "{}    Parked {}    Waiting for capacity measurements",
                label(&self.node),
                size(parked)
            ),
        }
    }
    fn measured_pct(&self, e: &Epoch) -> Option<f64> {
        // An upload can switch to readback between plans. The delivery
        // guardian resets these counters and only emits them for that phase.
        if matches!(e.phase, Phase::Upload | Phase::Readback) && self.fresh_replay_sample(e) {
            let (n, total) = (e.sample.bytes?, e.sample.total?);
            return (total > 0 && n <= total && total == e.archive_bytes)
                .then(|| (100. * n as f64 / total as f64).min(99.9));
        }
        self.forecast(e)?.observed_pct(e)
    }
    fn progress(&self, e: &Epoch) -> String {
        if checking_local(e) {
            return self.local_scan(e).map_or_else(|| "—".into(), scan_progress);
        }
        if let Some(start) = self.startup(e) {
            return start.progress();
        }
        if e.delivery_complete() {
            return "100%".into();
        }
        if ready(e) && !admitted(e) {
            return "—".into();
        }
        if !self.stale()
            && let Some(reader) = e.local_playback(self.at)
        {
            return format!("{} read", pct(reader.percent()));
        }
        if !self.stale()
            && let Some(h) = e.final_check(self.at)
        {
            return format!("{} read", pct(h.percent()));
        }
        if !e.imported && e.phase == Phase::Playback {
            return e
                .public_playback(self.at)
                .filter(|_| !self.stale())
                .map_or_else(|| "—".into(), |r| format!("~{} est", pct(r.percent())));
        }
        self.measured_pct(e).map_or_else(|| "—".into(), pct)
    }
    fn schedule(&self, e: &Epoch) -> String {
        if checking_local(e) || self.startup(e).is_some() {
            return "Live ETA unknown".into();
        }
        if e.delivery_complete() {
            return self.landed.get(&e.epoch).map_or_else(
                || "Archive + checksum verified".into(),
                |ts| format!("Verified {}", date(*ts, self.at)),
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

const BLOCKED_MERGE: &str = "MERGE BLOCKED · OPERATOR REQUIRED";

fn corruption_alert(epoch: u64) -> String {
    format!("R2 CORRUPTION · Epoch {epoch} · {BLOCKED_MERGE}")
}

pub fn text(db: &State, entire: bool) -> Result<String> {
    use std::fmt::Write;
    let v = View::read(db)?;
    let mut out = format!("{}\n", v.headline());
    for &epoch in &v.corrupt_epochs {
        writeln!(
            out,
            "{} · r2-handoff --epoch {epoch}",
            corruption_alert(epoch)
        )?;
    }
    if let Some(tip) = &v.tip {
        writeln!(out, "{tip}")?;
    }
    if let Some(route) = &v.route_summary {
        writeln!(out, "Route   {route}")?;
    }
    for line in &v.gates {
        writeln!(out, "{line}")?;
    }
    writeln!(out, "{}", v.delivery_summary())?;
    if let Some(counts) = v.lane_counts() {
        writeln!(out, "{counts}")?;
    }
    if !entire {
        writeln!(out, "{}", v.freshness())?;
        writeln!(out, "{}", v.capacity())?;
        if !v.recovery.is_empty() {
            writeln!(out, "{}", v.repair_counts(usize::MAX))?;
        }
        let list = v.lanes(120);
        writeln!(out)?;
        let mut group = None;
        if list.items.is_empty() {
            writeln!(out, "{}", list.empty)?;
        }
        for (index, item) in list.items.iter().enumerate() {
            if !item.key.starts_with("gate:") {
                if group != Some(item.group) {
                    group = Some(item.group);
                    writeln!(out, "{}", item.group.title())?;
                    writeln!(out, "{}", list.heading(item.group, 120))?;
                }
                writeln!(out, "{}", item.rows[0])?;
                if let Some(total) = list.total_after(index, list.items.len()) {
                    writeln!(out, "{total}")?;
                }
            }
        }
        return Ok(out);
    }
    writeln!(
        out,
        "{}\n{}\n{}",
        v.range(),
        v.confidence(usize::MAX, true),
        v.resources()
    )?;
    writeln!(out, "{}    {}", v.freshness(), v.activity())?;
    if !v.recovery.is_empty() {
        writeln!(out, "{}", v.repair_counts(usize::MAX))?;
    }
    let rows = v.all();
    writeln!(
        out,
        "\n{:<6} {:<13} {:<17} {:<7}   Schedule",
        "Epoch", "Host", "Phase", "Step"
    )?;
    if rows.is_empty() {
        writeln!(out, "No active lanes in the last snapshot.")?;
    }
    for e in rows {
        writeln!(
            out,
            "{:<6} {:<13} {:<17} {:<7}   {}",
            e.epoch,
            clip(&v.host(e), 13),
            clip(&v.row_phase(e), 17),
            v.progress(e),
            v.schedule(e)
        )?;
        if diagnostic_replay(e) {
            writeln!(
                out,
                "       Private run · {} · no production credit",
                v.diagnostic_summary(e)
            )?;
        }
        if !checking_local(e)
            && let Some(position) = v.replay_position(e)
        {
            writeln!(out, "       | {}", position.summary())?;
        }
        if let Some(line) = v.traffic_line(e) {
            writeln!(out, "       {line}")?;
        }
        if let Some(action) = v.recovery.get(&e.epoch) {
            for line in action.lines(v.at) {
                writeln!(out, "       {line}")?;
            }
        }
        if !e.delivery_complete()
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
            if let Some(exit) = v.repairs.get(&e.epoch).and_then(|r| r.replay_exit.as_ref()) {
                if diagnostic_replay(e) {
                    writeln!(out, "       Repair ticket   {exit}")?;
                } else {
                    writeln!(out, "       Failed replay   {exit}")?;
                }
            }
            if v.recovery.contains_key(&e.epoch) {
                writeln!(out, "       Previous reason   {}", label(&e.reason))?;
            } else {
                writeln!(out, "       {}", label(&e.reason))?;
            }
        }
    }
    for (id, reason) in &v.failures {
        writeln!(out, "Status {id}   {reason}")?;
    }
    Ok(out)
}

struct Item {
    bar: Option<marker::Bar>,
    group: Group,
    key: String,
    rows: Vec<String>,
    tint: Color,
    detail: Vec<String>,
}
const ACTIVITY: &str = "Agent activity";

#[derive(Clone, Copy)]
struct ActivityColumn {
    left: usize,
    right: usize,
}
impl ActivityColumn {
    fn fit(width: usize, longest: usize) -> Option<Self> {
        // Leave room for the last failure slot alongside the clocks and
        // marker. Only borrow that space for messages that actually need it.
        let right = width
            .saturating_sub(168)
            .max(longest)
            .max(ACTIVITY.len())
            .min(width.saturating_sub(80))
            .min(crate::recovery::lane::ACTIVITY_WIDTH);
        (right >= ACTIVITY.len()).then(|| Self {
            left: width - right - 2,
            right,
        })
    }

    fn append(self, row: &mut String, value: &str) {
        *row = format!(
            "{row:<left$}  {}",
            clip(value, self.right),
            left = self.left
        );
    }
}

struct List {
    header: String,
    queue_activity: Option<ActivityColumn>,
    local_total: Option<String>,
    items: Vec<Item>,
    empty: &'static str,
}
impl List {
    // The local lanes are one leading group. Close it at the last visible
    // worker, even when the following workers are outside the viewport.
    fn total_after(&self, index: usize, end: usize) -> Option<&str> {
        if self.items[index].group == Group::Server
            && (index + 1 == end || self.items[index + 1].group != Group::Server)
        {
            self.local_total.as_deref()
        } else {
            None
        }
    }

    fn heading(&self, group: Group, width: usize) -> String {
        match group {
            Group::Server | Group::External | Group::Other => self.header.clone(),
            Group::Queue => {
                let mut heading = compact::queue_heading(width);
                if let Some(column) = self.queue_activity {
                    column.append(&mut heading, ACTIVITY);
                }
                heading
            }
            Group::Transfer | Group::Remote => offload::heading(width),
        }
    }
}
impl View {
    fn details(&self, e: &Epoch) -> Vec<String> {
        let checking = checking_local(e);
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
        if self.carryover(e) {
            lines.push("Carryover · outside active range · finishing existing work".into());
        } else if !self.active_scope(e) {
            lines.push("Outside active range · no new work will be started".into());
        }
        if diagnostic_replay(e) {
            lines.push(format!(
                "Private replay · {} · no production credit",
                self.diagnostic_summary(e)
            ));
        }
        if let Some(scan) = self.local_scan(e) {
            lines.push(format!(
                "Local verification   {}    ({} / {} bytes)",
                scan_progress(scan),
                grouped(scan.read),
                grouped(scan.total)
            ));
        }
        if !self.stale()
            && let Some(reader) = e.local_playback(self.at)
        {
            lines.push(format!(
                "Local playback   {} read · data may be buffered ahead of verification",
                pct(reader.percent())
            ));
        }
        if !self.stale()
            && let Some(reader) = e.public_playback(self.at)
        {
            let basis = if e.combined_baseline() {
                "combined local verification and playback"
            } else {
                "local playback"
            };
            lines.push(format!(
                "Public playback   ~{} estimated from CPU time against {basis} for this archive.",
                pct(reader.percent())
            ));
            lines.push("The reader ETA excludes the final archive recheck and marker. Only the receipt proves verification.".into());
        }
        if !self.stale()
            && let Some(h) = e.final_check(self.at)
        {
            let step = if e.phase == Phase::Commit {
                "After marker publication the supervisor independently checks SHA-256 and multipart hashes."
            } else {
                "The uploader rechecks the source after public playback and before publishing the marker."
            };
            lines.push(format!(
                "Archive recheck   {} read · {}",
                pct(h.percent()),
                step
            ));
        }
        if !self.stale()
            && let rates = self.lane_rates(e)
            && rates.estimated_sps
        {
            let basis = match e.phase {
                _ if e.final_check(self.at).is_some() => "archive reads",
                Phase::Readback => "R2 bytes hashed",
                Phase::LocalChecks => "local playback reads",
                _ => "public playback CPU progress",
            };
            let rates = if rates.estimated_tps {
                "~TPS and ~Slots/s"
            } else {
                "~Slots/s"
            };
            lines.push(format!(
                "{rates} estimate equivalent work from {basis} over {} slots.",
                grouped(planner::SLOTS)
            ));
        }
        if !checking && let Some(cursor) = e.sample.execution {
            let slot = |n: Option<u64>| n.map(grouped).unwrap_or_else(|| "—".into());
            lines.push(format!(
                "Execution at {}  ·  Current slot {}  ·  Last applied entry in slot {}",
                timestamp(cursor.at),
                slot(cursor.current),
                slot(cursor.applied)
            ));
        }
        if !checking && let Some(position) = self.replay_position(e) {
            lines.push(format!("| {}", position.summary()));
        }
        if let Some(minimums) = self.repair_minimums(e) {
            lines.push(minimums);
        }
        if let Some(exit) = self
            .repairs
            .get(&e.epoch)
            .and_then(|r| r.replay_exit.as_ref())
        {
            if diagnostic_replay(e) {
                lines.push(format!("Repair ticket   {exit}"));
            } else {
                lines.push(format!("Failed replay   {exit}"));
            }
        }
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
                timestamp(o.observed)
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
        if let Some(a) = self.startup(e) {
            let psi = a.psi.map_or_else(|| "—".into(), |n| format!("{n:.1}%"));
            lines.push(format!("Lane disk   {}    I/O PSI 60s {psi}", a.progress()));
            lines.push("TPS and slots/s begin with measured replay. Disk traffic counts reads and writes across the scope.".into());
        }
        let sample = &e.sample;
        if sample.at > 0 && (!diagnostic_replay(e) || sample.at >= e.since) {
            let mut measurements = vec![];
            if let Some(bytes) = sample.ram {
                measurements.push(format!("RAM {}", size(bytes)));
            }
            if let Some(m) = sample.memory {
                measurements.push(format!(
                    "Anon {}    File {}    Working set {}    Peak working set {}",
                    size(m.anon),
                    size(m.file),
                    size(m.working),
                    size(m.peak_working)
                ));
            }
            if let Some(slot) = sample.slot.filter(|_| !checking) {
                let label = if e.private_tail.is_some() && e.phase == Phase::Generate {
                    "Cohort slot"
                } else {
                    "Slot"
                };
                measurements.push(format!(
                    "{label} {}{}",
                    grouped(slot),
                    sample
                        .target
                        .map_or_else(String::new, |t| format!(" / {}", grouped(t)))
                ));
            }
            if let Some(tx) = sample.tx.filter(|_| !checking) {
                measurements.push(format!("{} tx", grouped(tx)));
            }
            if let Some(bytes) = sample.bytes.filter(|_| !checking) {
                measurements.push(format!(
                    "{}{}",
                    size(bytes),
                    sample
                        .total
                        .map_or_else(String::new, |n| format!(" / {}", size(n)))
                ));
            }
            let (tps, sps, bps) = self.lane_rates(e).display();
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
        if let Some(f) = self
            .forecast(e)
            .filter(|f| !e.delivery_complete() && !f.stages.is_empty())
        {
            if !f.assumption.is_empty()
                && f.assumption.trim() != e.reason.trim()
                && !(e.phase == Phase::LocalChecks && e.sample.local_playback.is_some())
            {
                lines.push(format!("Assumption    {}", label(&f.assumption)));
            }
            lines.push(format!(
                "Forecast   Lane {}   Reserve {}   {} {}",
                lane(e, Some(f)),
                size(f.reserve),
                if f.plan_only { "Model end" } else { "Finish" },
                timestamp(f.eta)
            ));
            if let Some(plan) = &self.plan {
                let p = plan.size_priors(e);
                let assumptions = [
                    ("Snapshot", p.snapshot),
                    ("CAR", (p.car > 0).then_some(p.car)),
                    ("JET", p.jet),
                    ("Cache", p.cache),
                ]
                .into_iter()
                .filter_map(|(name, n)| n.map(|v| format!("{name} {}", size(v))))
                .collect::<Vec<_>>();
                if !assumptions.is_empty() {
                    lines.push(format!("Size model    {}", assumptions.join("    ")));
                }
            }
            if e.phase == Phase::LocalChecks && e.sample.local_playback.is_some() {
                if !self.stale()
                    && e.local_playback(self.at)
                        .and_then(|p| p.remaining(self.at))
                        .is_some()
                {
                    lines.push("ETA uses the slowest remaining reader. Acceptance requires the final verification receipt.".into());
                } else {
                    lines.push("Waiting for fresh movement from each remaining reader.".into());
                }
            } else if !self.stale() && e.final_check(self.at).is_some() {
                lines.push("ETA follows bytes read. All checksum and R2 identity checks must pass before retirement.".into());
            } else if e.phase == Phase::Playback && !e.imported {
                if self.stale()
                    || e.public_playback(self.at)
                        .and_then(|r| r.remaining(self.at))
                        .is_none()
                {
                    lines.push("Public reader ETA unavailable. Waiting for live reader progress or the verification receipt.".into());
                }
            } else if f.plan_only {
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
                "Planned stage", "End", "Duration"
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
            .and_then(|s| DateTime::parse_from_rfc3339(s).ok())
            .map_or_else(|| "—".into(), |t| timestamp(t.timestamp()));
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
    fn schedule_list(&self, width: usize) -> List {
        let mut items = vec![];
        for e in self.all() {
            let f = self.forecast(e).filter(|_| !e.delivery_complete());
            let l = if e.delivery_complete() {
                "—".into()
            } else {
                lane(e, f)
            };
            let p = if e.delivery_complete() {
                "100%".into()
            } else if ready(e) || e.held || !admitted(e) || diagnostic_replay(e) {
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
                    format!("Service limit {}", clock(limit.timestamp()))
                };
                if width < 54 {
                    label
                } else {
                    format!("{label} · live ETA unknown")
                }
            } else {
                self.schedule(e)
            };
            let line = format!("{l:<3} {:<5}  {:<16} {p:<6}", e.epoch, clip(&name, 16));
            let rows = if width >= 112 {
                vec![format!("{line}  {:<64}  {resource}", clip(&info, 64))]
            } else if width >= 54 {
                vec![format!("{line}   {resource}"), format!("    {info}")]
            } else {
                let eta = f.map_or_else(|| "—".into(), |f| date(f.eta, self.at));
                let when = if playback {
                    info
                } else if f.is_some_and(|f| f.plan_only) {
                    format!("Model {eta}")
                } else if e.delivery_complete() {
                    info
                } else if ready(e) {
                    format!("Review {eta}")
                } else {
                    format!("ETA {eta}")
                };
                vec![
                    format!("{:<4}  {:<16} {p}", e.epoch, clip(&name, 16)),
                    format!("    {when}"),
                ]
            };
            items.push(Item {
                bar: None,
                group: Group::Other,
                key: format!("epoch:{}", e.epoch),
                rows: rows.into_iter().map(|row| clip(&row, width)).collect(),
                tint: self
                    .recovery
                    .get(&e.epoch)
                    .map_or_else(|| self.replay_tint(e, healthy(e)), Recovery::tint),
                detail: self.details(e),
            });
        }
        let header = if width >= 112 {
            format!(
                "{:<3} {:<5}  {:<16} {:<6}  {:<64}  {}",
                "Ln", "Epoch", "State", "Est.", "Start → Finish  /  Remaining", "Reserve"
            )
        } else if width >= 54 {
            format!(
                "{:<3} {:<5}  {:<16} {:<6}   {}",
                "Ln", "Epoch", "State", "Est.", "Reserve"
            )
        } else {
            format!("{:<4}  {:<16} {}", "Ep", "State", "Est.")
        };
        List {
            header,
            queue_activity: None,
            local_total: None,
            items,
            empty: "Awaiting the first plan.",
        }
    }
    fn storage_list(&self, width: usize) -> List {
        let mut items: Vec<_> = self
            .storage
            .iter()
            .map(|s| {
                let phase = format!("{:?}", s.phase);
                let owner = label(&s.creator);
                let mut detail = vec![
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
                let first = inventory::columns(
                    width,
                    &s.epoch.to_string(),
                    &kind,
                    &phase,
                    &size(s.bytes),
                    &format!("{age:<8}"),
                );
                let overdue = s.age_secs >= 10
                    && (s.reason == "eligible"
                        || matches!(
                            s.phase,
                            storage::Phase::Removing
                                | storage::Phase::DeletePending
                                | storage::Phase::Deleting
                        ));
                let rows = if let Some(progress) = self.object_progress(
                    s,
                    if width >= 78 {
                        width.saturating_sub(first.chars().count() + 3)
                    } else {
                        width.saturating_sub(7)
                    },
                ) {
                    detail.push(progress.clone());
                    if width >= 78 {
                        vec![clip(&format!("{first}   {progress}"), width)]
                    } else {
                        vec![
                            clip(&first, width),
                            clip(&format!("       {progress}"), width),
                        ]
                    }
                } else if width >= 95 {
                    vec![format!(
                        "{first}   {:<15}  {}",
                        clip(&owner, 15),
                        label(&s.reason)
                    )]
                } else {
                    vec![clip(&first, width), format!("       {}", label(&s.reason))]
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
                    bar: None,
                    group: Group::Other,
                    key: s.id.to_string(),
                    rows,
                    tint,
                    detail,
                }
            })
            .collect();
        items.splice(..0, self.inventory_items(width));
        let (state, age) = if self.allocation.is_some() {
            ("State", "Age / Run")
        } else {
            ("Copy", "Age")
        };
        let mut header = inventory::columns(
            width,
            if width < 54 { "Ep" } else { "Epoch" },
            "Kind",
            state,
            "Bytes",
            age,
        );
        if width >= 112 {
            header = format!("{header:<55}Transfer / release gate");
        }
        List {
            header: clip(&header, width),
            queue_activity: None,
            local_total: None,
            items,
            empty: "No registered artifacts on this node.",
        }
    }
    fn revisions(&self, width: usize) -> List {
        // Local dates vary with the hour, year and time zone. Use one set
        // of widths for this history and its heading.
        let mut revision_w: usize = if width >= 105 { 5 } else { 4 };
        let mut date_w: usize = 16;
        let mut change_w: usize = 14;
        let history: Vec<_> = self
            .history
            .iter()
            .map(|r| {
                let dates = [r.at, r.eta, r.lo, r.hi].map(|t| date(t, self.at));
                let delta = movement(r.eta, r.previous);
                revision_w = revision_w.max(r.id.to_string().len());
                date_w = dates.iter().fold(date_w, |w, s| w.max(s.chars().count()));
                change_w = change_w.max(delta.chars().count());
                (r, dates, delta)
            })
            .collect();
        let columns = |id: &str,
                       recorded: &str,
                       eta: &str,
                       delta: &str,
                       low: &str,
                       high: &str,
                       reason: &str| {
            let line = if width >= 105 {
                format!(
                    "{id:<revision_w$}  {recorded:<date_w$}  {eta:<date_w$}  {delta:<change_w$}  {low:<date_w$}  {high:<date_w$}  {reason}"
                )
            } else {
                format!("{id:<revision_w$}  {eta:<date_w$}  {delta}")
            };
            clip(&line, width)
        };
        let items = history
            .into_iter()
            .map(|(r, [recorded, eta, low, high], delta)| {
                let reason = label(&r.constraint);
                let mut rows = vec![columns(
                    &r.id.to_string(),
                    &recorded,
                    &eta,
                    &delta,
                    &low,
                    &high,
                    &reason,
                )];
                if width < 105 {
                    rows.push(clip(&format!("{:<revision_w$}  {reason}", ""), width));
                }
                Item {
                    bar: None,
                    group: Group::Other,
                    key: r.id.to_string(),
                    rows,
                    tint: if r.previous.is_some_and(|p| p < r.eta) {
                        GOLD
                    } else {
                        TEXT
                    },
                    detail: vec![
                        format!("Plan {}   Captured {}", r.id, timestamp(r.at)),
                        format!("Finish {}    P10 {low}    P90 {high}", timestamp(r.eta)),
                        reason,
                    ],
                }
            })
            .collect();
        List {
            header: columns(
                "Rev",
                "Measured",
                "Finish",
                "Change",
                "P10",
                "P90",
                "Constraint",
            ),
            queue_activity: None,
            local_total: None,
            items,
            empty: "No committed forecast revisions.",
        }
    }
}

#[derive(Default)]
struct Browser {
    handoff: Option<handoff::Panel>,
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
        if h == 0 || w == 0 {
            return Vec::new();
        }
        if let Some(panel) = &mut self.handoff {
            return panel.draw(w, h);
        }
        let mut rows = v.corruption_banner(w);
        if w < 30 || h < 10 {
            rows.push(Line::from(" Resize to 30×10").fg(GOLD));
            rows.push(Line::from(" q exit").fg(TEXT));
            return rows;
        }
        let medium = w >= 68;
        // Tab switches only change the panel below the navigation bar.
        // Keep the graphs, metrics and even narrow tab labels in place.
        rows.extend(v.compact_header(w, h - rows.len()));
        let mut tabs = vec![Span::raw(if w >= 51 { " " } else { "" })];
        let labels = match w {
            68.. => TABS,
            51.. => ["Lanes", "Plan", "Storage", "Repairs", "History"],
            _ => ["Run", "Plan", "R2", "Fix", "ETA"],
        };
        for (i, name) in labels.iter().enumerate() {
            let tag = if w >= 51 {
                format!(" {} {name} ", i + 1)
            } else {
                format!("{} {name} ", i + 1)
            };
            tabs.push(if i == self.tab {
                tag.fg(AQUA).bold().underlined()
            } else {
                tag.fg(MUTED)
            });
        }
        rows.push(Line::from(tabs));
        let boxed = h >= 16 && w >= 32;
        let width = w.saturating_sub(if boxed { 5 } else { 3 });
        let list = match self.tab {
            1 => v.schedule_list(width),
            2 => v.storage_list(width),
            3 => v.repair_list(width),
            4 => v.revisions(width),
            _ => v.lanes(width),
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
        let framed = boxed && !detail;
        let mut total_lines = 0;
        if detail {
            let item = &list.items[self.index];
            let epoch = item
                .key
                .strip_prefix("epoch:")
                .or_else(|| item.key.strip_prefix("agent:"))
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
            // The panel title carries page-specific context without moving
            // the first row or the dashboard when a tab is selected.
            if framed && self.tab == 0 {
                // The leading lane group depends on the final scroll position.
                rows.push(Line::default());
            } else if framed {
                let mut title = format!("{} · {}", TABS[self.tab], list.items.len());
                match self.tab {
                    1 => {
                        if let Some(p) = &v.plan {
                            if p.conditional {
                                title.push_str(&format!(
                                    " · Assumes release {}",
                                    date(p.assumed_release, v.at)
                                ));
                            }
                            title.push_str(&format!(" · Plan {} · {}", p.id, label(&p.bottleneck)));
                        }
                    }
                    2 => title.push_str(&format!(" · {}", v.resources())),
                    3 => title.push_str(&format!(" · {}", v.repair_counts(width))),
                    _ => {}
                }
                rows.push(dashboard::top(w, &title, AQUA));
            }
            let first = rows.len();
            rows.push(Line::default());
            if list.items.is_empty() {
                rows.push(Line::from(format!("   {}", clip(list.empty, width))).fg(GOLD));
            }
            // Multi-line storage and plan records need to fit in the viewport.
            let room = h
                .saturating_sub(rows.len() + reserve + usize::from(framed))
                .max(1);
            let boundary =
                |idx: usize| idx > 0 && list.items[idx - 1].group != list.items[idx].group;
            // Reserve a line for totals only when the local group is visible.
            // Keep the selected worker visible even in a one-line viewport.
            let footer_height = |top: usize| {
                usize::from(
                    room > 1
                        && list.local_total.is_some()
                        && list
                            .items
                            .get(top)
                            .is_some_and(|item| item.group == Group::Server),
                )
            };
            self.scroll = self.scroll.min(self.index);
            let mut top = self.index;
            let mut used = list.items.get(top).map_or(0, |i| i.rows.len());
            while top > self.scroll {
                let extra = list.items[top - 1].rows.len() + usize::from(boundary(top));
                if used + extra + footer_height(top - 1) > room {
                    break;
                }
                used += extra;
                top -= 1;
            }
            self.scroll = top;
            let footer = footer_height(top);
            let room = room - footer;
            let group = list.items.get(top).map_or(Group::Other, |i| i.group);
            if framed && self.tab == 0 {
                let (count, label) = v.lane_activity();
                let mut title = format!("Lanes · {count} {label}");
                if group != Group::Other {
                    title.push_str(" · ");
                    title.push_str(group.title());
                }
                rows[first - 1] = dashboard::top(w, &title, AQUA);
            }
            rows[first] = Line::from(format!("   {}", list.heading(group, width))).fg(MUTED);
            let mut used = 0;
            self.page = list
                .items
                .iter()
                .enumerate()
                .skip(self.scroll)
                .take_while(|(idx, i)| {
                    used += i.rows.len() + usize::from(*idx > top && boundary(*idx));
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
                if index > top && boundary(index) {
                    let title = item.group.title();
                    let len = title.chars().count();
                    let separator = if item.group == Group::Queue
                        && let Some(column) = list.queue_activity
                    {
                        format!(" {} {ACTIVITY}", "─".repeat(column.left - len))
                    } else {
                        format!(" {} ", "─".repeat(width.saturating_sub(len + 4)))
                    };
                    rows.push(Line::from(vec![
                        " ─ ".fg(MUTED),
                        title.fg(AQUA).bold(),
                        separator.fg(MUTED),
                    ]));
                }
                for i in 0..item.rows.len() {
                    let selected = index == self.index;
                    let marker = match (selected, i) {
                        (true, 0) => " ▶ ",
                        (true, _) => " │ ",
                        _ => "   ",
                    };
                    rows.push(item.line(marker, i, width).style(if selected {
                        Style::new().bold()
                    } else {
                        Style::default()
                    }));
                }
                if footer > 0
                    && let Some(total) = list.total_after(index, top + self.page)
                {
                    rows.push(Line::from(format!("   {total}")).fg(AQUA).bold());
                }
            }
            if framed {
                for line in &mut rows[first..] {
                    *line = dashboard::sides(w, std::mem::take(line));
                }
                rows.push(dashboard::bottom(w));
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
        if let Some(panel) = &mut self.handoff {
            if !panel.key(key, db) {
                self.handoff = None;
            }
            return Ok(true);
        }
        if let Some(input) = &mut self.jump {
            match key {
                KeyCode::Esc => self.jump = None,
                KeyCode::Backspace => {
                    input.pop();
                }
                KeyCode::Char(c @ '0'..='9') if input.len() < 7 => input.push(c),
                KeyCode::Enter => {
                    let s = self.jump.take().unwrap_or_default();
                    let last = state::get::<state::Campaign>(&db.conn, "campaign")?
                        .map_or(db.config.last, |c| c.last);
                    if let Ok(n) = s.parse::<u64>()
                        && (db.config.first..=last).contains(&n)
                    {
                        self.switch(1);
                        self.detail = true;
                        self.selected = Some(format!("epoch:{n}"));
                    } else {
                        self.inform(format!(
                            "Enter an epoch from {} to {}.",
                            db.config.first, last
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
            KeyCode::Char('h') => {
                self.handoff = handoff::Panel::open(db, self.selected.as_deref())?;
                if self.handoff.is_none() {
                    self.inform("No active R2 corruption alerts.");
                }
            }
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
                        Some("execute" | "storage" | "capture")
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
    let mut usage = usage::Window::default();
    let mut startup = activity::Tracker::default();
    while !stop.load(Ordering::Relaxed) {
        let current = db
            .conn
            .pragma_query_value(None, "data_version", |r| r.get::<_, i64>(0))?;
        // An abrupt controller exit may leave SQLite unchanged.
        if version != current
            || (view.controller.is_some() && engine::controller(&db.conn)? != view.controller)
        {
            let mut next = View::read(db)?;
            next.track_readback(&view);
            view = next;
            version = current;
        }
        view.at = state::now();
        view.host_average = usage.read();
        view.host_psi = std::fs::read_to_string("/proc/pressure/io")
            .ok()
            .and_then(|s| activity::pressure(&s));
        startup.sample(&mut view, db);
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

    fn assert_column(header: &str, row: &str, title: &str, value: &str) {
        let start = |s: &str, key: &str| {
            s.split_once(key)
                .unwrap_or_else(|| panic!("missing {key} in {s}"))
                .0
                .chars()
                .count()
        };
        assert_eq!(start(header, title), start(row, value), "{header} | {row}");
    }

    pub(super) fn sample() -> Result<(tempfile::TempDir, State, State)> {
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
            observed_ratio: None,
            measurements: Default::default(),
            id: 1,
            at,
            p10: at + 1000,
            eta: at + 3000,
            p90: at + 5000,
            previous: Some(at + 3100),
            assumed_release: at + 200,
            slots: 1,
            target: 0,
            proven: 0,
            trial: 0,
            free: 2_000_000_000_000,
            disk_capacity: Some(4_000_000_000_000),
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
    fn repair_activity_comes_only_from_the_open_ticket() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        let mut session = serde_json::json!({
            "turns":3, "failures":0, "repeated":0, "last_answer":"", "status":"continuing",
            "focus":"response", "due":0, "context":"test", "recheck":0, "offload_until":0
        });
        let read = || -> Result<Option<String>> {
            Ok(View::read(&reader)?.repairs.remove(&201).unwrap().activity)
        };
        state::put(&db.conn, "lane-agent:test", &session)?;
        assert_eq!(read()?, None);
        session["activity"] = serde_json::json!("Investigating account discrepancy");
        state::put(&db.conn, "lane-agent:test", &session)?;
        assert_eq!(
            read()?.as_deref(),
            Some("Investigating account discrepancy")
        );
        session["activity"] = serde_json::json!("private\ntext");
        state::put(&db.conn, "lane-agent:test", &session)?;
        assert_eq!(read()?, None);
        session["activity"] = serde_json::json!("Old activity");
        state::put(&db.conn, "lane-agent:test", &session)?;
        db.conn
            .execute("UPDATE tickets SET result='{}' WHERE id='test'", [])?;
        assert_eq!(read()?, None);
        db.conn.execute(
            "INSERT INTO tickets VALUES('new',201,'repair','request',NULL)",
            [],
        )?;
        assert_eq!(read()?, None);
        Ok(())
    }
    #[test]
    fn diagnostic_rates_count_as_local_work_without_crediting_production() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        let _online = engine::register(&db, true)?;
        plan(&db)?;
        let now = state::now();
        state::put(&db.conn, "owners_checked", &(db.generation, now))?;
        let mut e = db.epoch(201)?;
        e.held = false;
        e.phase = Phase::Repair;
        e.operation = Some(Uuid::new_v4());
        e.reason = "Diagnostic replay for this ticket".into();
        e.since = now - 90;
        e.sample = state::Sample {
            at: now,
            slot: Some(87_000_001),
            resident: 10_000_000_000,
            ram: Some(4_000_000_000),
            tps: Some(1200.),
            sps: Some(3.25),
            ..Default::default()
        };
        db.save(&mut e, "diagnostic")?;
        let mut v = View::read(&reader)?;
        v.at = now;
        assert!(v.forecast(&e).is_none()); // Old production plan.
        assert_eq!(v.remaining(), 3);
        assert!(v.capacity().contains("1 active · 1 diagnostic"));
        assert!(v.capacity().contains("Est. idle 0/1"));
        let lanes = v.lanes(170);
        let diagnostic = &lanes.items[0];
        assert_eq!(diagnostic.key, "epoch:201");
        for part in ["Diag", "Diagnostic", "1m 30s", "3.25", "Slot 87,000,001"] {
            assert!(
                diagnostic.rows[0].contains(part),
                "{part} in {}",
                diagnostic.rows[0]
            );
        }
        let total = lanes.local_total.unwrap();
        assert!(total.contains("4.0GB") && total.contains("10.0GB"));
        assert!(total.contains("1,200") && total.contains("3.25"), "{total}");
        let detail = diagnostic.detail.join(" ");
        assert!(detail.contains("Diagnostic replay") && detail.contains("ETA —"));
        assert!(!detail.contains("15.0%"));
        assert!(text(&reader, true)?.contains("Private run · Slot 87,000,001"));

        // A running chat does not replace the private operation. When the
        // operation drains, the same ticket returns to the repair queue.
        v.repairs.get_mut(&201).unwrap().running = true;
        let row = |v: &View| v.repair_list(135).items[0].rows[0].clone();
        assert!(row(&v).contains("Slot 87,000,001"));
        assert!(!row(&v).contains("Repair in progress"));
        v.epochs[0].sample.slot = None;
        v.epochs[0].sample.bytes = Some(2_000_000_000);
        assert!(row(&v).contains("Copied 2.0GB"));
        v.epochs[0].sample.verifying_since = Some(now);
        assert!(row(&v).contains("Checking snapshot"));
        v.epochs[0].sample.at = now - 100;
        assert!(row(&v).contains("Awaiting sample"));
        v.controller = None;
        assert!(row(&v).contains("Owner stale"));
        v.controller = Some(db.generation);
        v.epochs[0].operation = None;
        assert!(row(&v).contains("Repair in progress"));
        assert!(v.active().is_empty());
        Ok(())
    }

    #[test]
    fn plan_displays_jet_bytes_per_car_byte() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        let mut view = View::read(&reader)?;
        view.plan.as_mut().unwrap().observed_ratio = Some(planner::ObservedRatio {
            car_per_jet: 2.0,
            car_bytes: 100.0,
            jet_bytes: 50,
            epochs: 2,
        });
        assert!(
            view.lane_counts()
                .unwrap()
                .contains("Plan JET:CAR 0.5x (2 epochs)")
        );
        Ok(())
    }

    #[test]
    fn live_repair_shows_its_own_ratio_without_changing_the_production_ratio() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        let _online = engine::register(&db, true)?;
        plan(&db)?;
        let now = state::now();
        state::put(&db.conn, "owners_checked", &(db.generation, now))?;
        for (n, phase, jet) in [(201, Phase::Repair, 6), (202, Phase::Generate, 5)] {
            let mut e = db.epoch(n)?;
            e.phase = phase;
            e.held = false;
            e.operation = Some(Uuid::new_v4());
            e.since = now - 200;
            e.owner = Some(state::Owner {
                host: db.config.node.clone(),
                unit: format!("{n}.scope"),
                iid: "a".repeat(32),
                boot: "b".into(),
                pid: n as u32,
                ticks: 42,
                cgroup: "test".into(),
                exe: "test".into(),
                ram: 100,
                cpus: "0".into(),
                phase: Phase::Warmup.name().into(),
                observed: now - 190,
                matched: true,
                remote: false,
            });
            e.car_bytes = 500 * planner::GB;
            e.sample.at = now;
            e.sample.slot = Some(n * planner::SLOTS + 12_960 - 1);
            e.sample.target = Some((n + 1) * planner::SLOTS - 1);
            e.sample.jet_bytes = Some(jet * planner::GB);
            db.save(&mut e, "live")?;
        }
        let mut v = View::read(&reader)?;
        v.at = now;
        let list = v.lanes(200);
        let item = list.items.iter().find(|i| i.key == "epoch:201").unwrap();
        assert!(item.rows[0].contains("0.4x"));
        assert!(item.detail.join(" ").contains("JET:CAR 0.4x"));
        assert!(v.repair_list(150).items[0].rows[0].contains("JET:CAR 0.4x"));
        assert!(text(&reader, true)?.contains("JET:CAR 0.4x"));
        let total = list.local_total.unwrap();
        assert!(
            total.contains("0.33x") && !total.contains("0.4x"),
            "{total}"
        );
        let mut e = v.epochs[0].clone();
        for at in [now - 181, now + 1] {
            e.sample.at = at;
            assert_eq!(v.diagnostic_ratio(&e), None);
        }
        e.sample.at = now;
        e.owner.as_mut().unwrap().matched = false;
        assert_eq!(v.diagnostic_ratio(&e), None);
        e.owner.as_mut().unwrap().matched = true;
        e.owner.as_mut().unwrap().remote = true;
        assert_eq!(v.diagnostic_ratio(&e), None);
        e.owner.as_mut().unwrap().remote = false;
        e.sample.slot = Some(201 * planner::SLOTS - 1);
        assert!(v.diagnostic_summary(&e).starts_with("Warmup slot"));
        assert_eq!(v.diagnostic_ratio(&e), None);
        Ok(())
    }

    #[test]
    fn open_replay_incident_shows_the_failed_stage_not_the_operation_start() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        let mut e = db.epoch(202)?;
        e.attempt = 1;
        e.phase = Phase::Repair;
        e.sample.slot = Some(87_302_111);
        e.restart_after = state::now() + 300;
        e.reason = "Review the failure receipt".into();
        let op = Uuid::new_v4();
        let message = "Warm up failed: Warm up engine returned Some(1), outputs retained";
        let spec = serde_json::json!({"attempt":1,"action":"Replay","id":op}).to_string();
        let result = serde_json::json!({
            "id":op,"safe":false,"exit":1,"error":message,"spec_sha256":state::sha(&spec),
            "private":"Bearer NEVER_PRINT"
        });
        db.conn.execute(
            "INSERT INTO effects VALUES(?,202,1,100,'warmup',?,?)",
            rusqlite::params![op.to_string(), spec, result.to_string()],
        )?;
        let id = db.transaction(|c| {
            state::record(c, &mut e, "incident")?;
            crate::repair::issue(c, &e, Phase::Generate, message)
        })?;
        let before = reader.conn.total_changes();
        let mut view = View::read(&reader)?;
        assert!(view.repair_counts(100).contains("1 open ticket"));
        view.recovery.insert(
            201,
            serde_json::from_value(serde_json::json!({
                "stage":"Reviewed","detail":"Previous check","checked":state::now(),"due":0
            }))?,
        );
        let expected = "Generate · exit 1 · last slot 87,302,111";
        for list in [view.lanes(180), view.repair_list(140)] {
            let row = &list.items[0];
            assert_eq!(row.key, "epoch:202");
            assert!(row.rows[0].contains(expected), "{}", row.rows[0]);
            assert!(row.rows[0].contains("Recheck in"));
            assert!(row.detail.join(" ").contains(expected));
            assert!(row.detail.join(" ").contains("1 request   1 turn   1 open"));
            assert!(!row.detail.join(" ").contains("NEVER_PRINT"));
        }
        assert!(text(&reader, true)?.contains(expected));
        assert!(!text(&reader, false)?.contains("NEVER_PRINT"));
        assert_eq!(reader.conn.total_changes(), before);
        // Later attempts and corrupt evidence must not inherit this exit.
        db.conn
            .execute("UPDATE effects SET result=json_set(result,'$.exit',0)", [])?;
        assert!(!text(&reader, true)?.contains(expected));
        db.conn
            .execute("UPDATE effects SET result=?", [result.to_string()])?;
        e.attempt += 1;
        db.save(&mut e, "new attempt")?;
        assert!(!text(&reader, true)?.contains(expected));
        e.attempt -= 1;
        db.save(&mut e, "original")?;
        db.conn.execute(
            "UPDATE evidence SET data=data||' ' WHERE kind='repair_failure'",
            [],
        )?;
        assert!(!text(&reader, true)?.contains(expected));
        db.conn.execute(
            "UPDATE evidence SET data=rtrim(data) WHERE kind='repair_failure'",
            [],
        )?;
        assert!(text(&reader, true)?.contains(expected));
        db.conn
            .execute("UPDATE tickets SET result='{}' WHERE id=?", [id])?;
        assert!(!text(&reader, true)?.contains(expected));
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
                "4/5 receipts",
                "3 attempts",
                "Coding",
                "due in",
            ] {
                assert!(out.contains(expected), "missing {expected} in {out}");
            }
            for prose in ["Check evidence for 201", "Bound the archive root"] {
                assert_eq!(out.contains(prose), all);
            }
            for rejected in ["Held epochs", "never render", "PRIVATE", "never shown"] {
                assert!(!out.contains(rejected));
            }
        }
        for list in [view.lanes(104), view.repair_list(104)] {
            assert_eq!(list.items.len(), 3);
            assert!(list.items[0].rows.join(" ").contains("updated 20s ago"));
            assert!(list.items[2].rows.join(" ").contains("due in 3m 00s"));
            assert!(
                list.items
                    .iter()
                    .all(|item| item.rows[0].contains("4/5 receipts"))
            );
            let details = list.items[2].detail.join(" ");
            for part in ["Previous reason", "Next check", "Last update", "3 attempts"] {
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
    fn idle_intake_does_not_keep_requesting_login_after_recovery_authenticates() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        let _active = engine::register(&db, true)?;
        let c = &db.conn;
        let now = state::now();
        let message = crate::auth::classify(b"login required");
        let gate = format!("Gate gcloud   {message}");
        state::put(c, "gcloud_error", &message)?;
        state::put(c, "gcloud_retry", &(now - 120))?;
        state::put(c, "gcloud_failures", &19)?;
        state::put(c, "recovery_generation", &db.generation)?;
        state::put(c, "recovery_gcs_at", &(now - 10))?;
        let routes = serde_json::json!({"controller_generation":db.generation,
            "binding_valid":true,"execution_release_current":true,"assigned":[201,202]});
        state::put(c, "routes", &routes)?;
        let mut e = db.epoch(201)?;
        e.phase = Phase::Landed;
        db.save(&mut e, "landed")?;
        let mut e = db.epoch(202)?;
        e.phase = Phase::Repair;
        db.save(&mut e, "repair")?;
        let shown = || -> Result<bool> { Ok(View::read(&reader)?.gates.contains(&gate)) };
        assert!(shown()?);
        let mut login = crate::replay::Gcloud {
            executable: "/home/linuxbrew/.linuxbrew/bin/gcloud".into(),
            config: std::env::home_dir().unwrap().join(".config/gcloud"),
            account: "test@example.org".into(),
            billing_project: None,
        };
        state::put(c, "gcloud", &login)?;
        let good = serde_json::json!({"epoch":264,"authenticated":true,"metadata_only":true,
            "pins_sha256":crate::auth::PINS_SHA,"objects":{"1":{},"2":{},"3":{}}});
        state::put(c, "recovery_gcs", &good)?;
        let checked =
            serde_json::json!({"accepted":true,"sha":state::sha(serde_json::to_vec(&good)?)});
        assert!(shown()?);
        state::event(c, Some(264), "recovery_gcs_checked", &checked)?;
        assert!(!shown()?);
        state::event(
            c,
            None,
            "recovery_started",
            &serde_json::json!({"generation":db.generation}),
        )?;
        assert!(shown()?);
        state::event(
            c,
            Some(264),
            "recovery_gcs_checked",
            &serde_json::json!({"accepted":true,"sha":"other"}),
        )?;
        assert!(shown()?);
        state::event(c, Some(264), "recovery_gcs_checked", &checked)?;
        login.config.push("other");
        state::put(c, "gcloud", &login)?;
        assert!(shown()?);
        login.config.pop();
        state::put(c, "gcloud", &login)?;
        let writes = reader.conn.total_changes();
        assert!(!shown()?);
        assert!(!text(&reader, false)?.contains("sign-in required"));
        assert_eq!(reader.conn.total_changes(), writes);
        assert_eq!(state::get::<String>(c, "gcloud_error")?, Some(message));
        assert_eq!(state::get::<u32>(c, "gcloud_failures")?, Some(19));
        for (key, value) in [
            ("assigned", serde_json::json!([])),
            ("assigned", serde_json::json!([202, 900])),
            (
                "controller_generation",
                serde_json::json!(db.generation - 1),
            ),
            ("binding_valid", serde_json::json!(false)),
            ("execution_release_current", serde_json::json!(false)),
        ] {
            let mut stale = routes.clone();
            stale[key] = value;
            state::put(c, "routes", &stale)?;
            assert!(shown()?);
        }
        state::put(c, "routes", &routes)?;
        for phase in [
            Phase::Planned,
            Phase::Preflight,
            Phase::Acquire,
            Phase::Warmup,
            Phase::Generate,
        ] {
            e.phase = phase;
            db.save(&mut e, "source")?;
            assert!(shown()?);
        }
        e.phase = Phase::Repair;
        db.save(&mut e, "repair")?;
        for (field, value) in [
            ("recovery_generation", db.generation - 1),
            ("gcloud_retry", now),
            ("gcloud_retry", 0),
            ("recovery_gcs_at", now + 300),
            ("recovery_gcs_at", now - 4000),
        ] {
            let old = state::get::<i64>(c, field)?.unwrap();
            state::put(c, field, &value)?;
            assert!(shown()?);
            state::put(c, field, &old)?;
        }
        state::put(c, "gcloud_retry", &(now - 5000))?;
        state::put(c, "recovery_gcs_at", &(now - 4000))?;
        assert!(shown()?);
        state::put(c, "recovery_gcs_at", &(now - 10))?;
        assert!(!shown()?);
        for (key, bad) in [
            ("authenticated", serde_json::json!(false)),
            ("metadata_only", serde_json::json!(false)),
            ("pins_sha256", serde_json::json!("wrong")),
            ("objects", serde_json::json!({})),
        ] {
            let mut result = good.clone();
            result[key] = bad;
            state::put(c, "recovery_gcs", &result)?;
            assert!(shown()?);
        }
        state::put(c, "recovery_gcs", &good)?;
        state::put(c, "gate:storage", &"missing lock")?;
        assert_eq!(View::read(&reader)?.gates, ["Gate storage   missing lock"]);
        state::put(c, "gcloud_error", &"GCS billing denied")?;
        assert!(
            View::read(&reader)?
                .gates
                .iter()
                .any(|g| g.contains("billing denied"))
        );
        Ok(())
    }

    #[test]
    fn current_storage_hold_supersedes_cached_route_without_changing_admission() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        let _active = engine::register(&db, true)?;
        state::put(&db.conn, "pause", &false)?;
        state::put(
            &db.conn,
            "route_summary",
            &"storage pressure · R2 scratch configured",
        )?;
        state::put(&db.conn, "pressure", &false)?;
        let cleared = View::read(&reader)?;
        assert_eq!(
            cleared.route_summary.as_deref(),
            Some("R2 scratch configured")
        );
        assert!(cleared.gates.is_empty());

        state::put(&db.conn, "pressure", &true)?;
        state::put(&db.conn, "pressure_reason", &(db.generation, "batch"))?;
        let batch = View::read(&reader)?;
        assert_eq!(
            batch.route_summary.as_deref(),
            Some("R2 batch · R2 scratch configured")
        );
        assert_eq!(
            batch.gates[0],
            "Gate storage   Recheck capacity between R2 batches"
        );
        state::put(&db.conn, "gate:storage", &"missing lock")?;
        let failed = View::read(&reader)?;
        assert_eq!(
            failed.route_summary.as_deref(),
            Some("storage check · R2 scratch configured")
        );
        assert_eq!(failed.gates[0], "Gate storage   missing lock");
        state::put(&db.conn, "gate:storage", &None::<String>)?;
        state::put(
            &db.conn,
            "route_summary",
            &"R2 batch · R2 scratch configured",
        )?;
        state::put(&db.conn, "pressure_reason", &(db.generation, "disk"))?;
        let disk = View::read(&reader)?;
        assert_eq!(
            disk.route_summary.as_deref(),
            Some("storage pressure · R2 scratch configured")
        );
        assert!(disk.gates[0].contains("Disk pressure"));
        state::put(
            &db.conn,
            "route_summary",
            &"admissions paused · R2 scratch configured",
        )?;
        assert_eq!(
            View::read(&reader)?.route_summary.as_deref(),
            Some("admissions paused · R2 scratch configured")
        );
        assert_eq!(state::get::<bool>(&reader.conn, "pressure")?, Some(true));
        Ok(())
    }
    #[test]
    fn stale_storage_cut_is_not_a_disk_shortage() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        let _active = engine::register(&db, true)?;
        state::put(&db.conn, "pause", &false)?;
        state::put(
            &db.conn,
            "route_summary",
            &"storage pressure · R2 scratch configured",
        )?;
        state::put(&db.conn, "pressure", &true)?;
        state::put(&db.conn, "gate:storage", &"stale storage forecast")?;
        let report = text(&reader, false)?;
        assert!(report.contains("Waiting for a fresh capacity check"));
        assert!(!report.contains("pressure"));
        Ok(())
    }
    #[test]
    fn route_and_storage_gate_are_visible_without_implying_an_operator_pause() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        let _active = engine::register(&db, true)?;
        state::put(&db.conn, "pause", &false)?;
        state::put(&db.conn, "pressure", &true)?;
        state::put(&db.conn, "pressure_reason", &(db.generation, "disk"))?;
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
            for (item, stage) in records.iter().zip(["Tested", "Proposal", "Reviewed"]) {
                assert_eq!(item.rows.len(), 1);
                assert!(item.rows[0].contains(stage));
                assert!(!item.rows[0].contains("Inspect evidence"));
                assert!(item.detail.join(" ").contains("Inspect evidence"));
            }
            assert_ne!(records[1].tint, OK);
            assert_ne!(records[2].tint, OK);
        }
        for all in [false, true] {
            let status = text(&reader, all)?;
            for phrase in ["1 proposal", "1 tested", "1 analysis only"] {
                assert!(status.contains(phrase), "{phrase} missing in {status}");
            }
            for phrase in [
                "Analysis only. No correction confirmed.",
                "Syntax checked only. No rollout.",
                "Tests confirmed the correction. No rollout.",
                "Suggested",
            ] {
                assert_eq!(status.contains(phrase), all, "{phrase} in {status}");
            }
            assert!(!status.contains("0 awaiting review"));
        }
        set(202, "Patch ready")?;
        let status = text(&reader, false)?;
        assert!(status.contains("Proposal") && status.contains("syntax only"));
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
                && out.contains("1 attempt")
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
            let item = &listing.items[0];
            assert_eq!(item.rows.len(), 1);
            assert!(item.rows[0].chars().count() <= width);
            assert!(item.rows[0].contains("CPU 253%"));
            assert!(item.detail.join(" ").contains("playback result pending"));
            assert!(item.detail.join(" ").contains("Reader CPU 253%"));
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
                assert!(
                    row.rows
                        .join(" ")
                        .contains(&format!("Service limit {}", clock(5600)))
                );
                assert!(!row.rows.join(" ").contains("Model"));
                let lanes = v.lanes(width);
                assert!(lanes.items[0].rows.join(" ").contains(&clock(5600)));
                assert!(!row.detail.join(" ").contains("Finish "));
            }
        }
        assert!(v.traffic_line(&e).unwrap().contains("58m 30s"));
        v.traffic.as_mut().unwrap()["service_seconds_left"] = serde_json::json!(90);
        let expired = v.schedule_list(77).items[0].rows.join(" ");
        assert!(expired.contains("Check service timer"));
        assert!(!expired.contains(&clock(5600)));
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
        assert!(schedule(&v).contains(&clock(5600)));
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
        assert_eq!(current_rates(&e, 1180).display().1, "3.50");
        assert_eq!(current_rates(&e, 1181).display().1, "—");
        assert_eq!(current_rates(&e, 999).display().1, "—");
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
            all.contains("0/3 verified")
                && all.contains("3 remaining")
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
        let mut v = View::read(&r)?;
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
        // Both the authenticated pair and the new landing are complete.
        let p = v.plan.as_mut().unwrap();
        p.epochs[0].stages.clear();
        p.epochs[2].stages.clear();
        assert!(v.chart(100)[1].to_string().contains("1 projected"));
        assert_eq!(v.verified(), 2);
        assert_eq!(v.progress(&old), "100%");
        assert_eq!(
            v.lanes(100)
                .items
                .iter()
                .filter(|i| i.key.starts_with("epoch:"))
                .count(),
            1
        );
        let out = text(&r, false)?;
        for part in [
            "2/3 verified",
            "1 missing",
            "1 remaining",
            "1 new landing",
            "stale status",
            "missing lock",
            "202    Hold",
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
            for part in ["2/3 verified", "1 missing", "1 left", "1 new landing"] {
                assert!(display.contains(part), "{part} at {width}");
            }
        }
        idle.operation = Some(Uuid::new_v4());
        db.save(&mut idle, "started")?;
        assert_eq!(View::read(&r)?.active().len(), 1);
        Ok(())
    }
    #[test]
    fn merge_corruption_survives_restart_and_status_never_shows_evidence() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        assert!(View::read(&reader)?.corruption_banner(30).is_empty());
        for epoch in [203, 99, 202, 201] {
            state::put(
                &db.conn,
                &format!("merge-corruption:{epoch}"),
                &serde_json::json!({
                    "epoch":epoch, "repair_epoch":201, "at":1,
                    "evidence":{"private":"DO_NOT_SHOW\u{1b}[2J"}
                }),
            )?;
        }
        let dir = db.dir.clone();
        drop(db);
        let db = State::open(&dir, None, true)?;
        let view = View::read(&reader)?;
        assert_eq!(view.corrupt_epochs, [99, 201, 202, 203]);
        for all in [false, true] {
            let status = text(&reader, all)?;
            assert_eq!(status.matches("R2 CORRUPTION").count(), 4);
            for &epoch in &view.corrupt_epochs {
                assert!(status.contains(&corruption_alert(epoch)));
            }
            assert!(!status.contains("DO_NOT_SHOW"));
        }
        let narrow = view.corruption_banner(30);
        assert!(narrow[0].to_string().contains("99 +3"));
        let lanes = view.lanes(27);
        for &epoch in &view.corrupt_epochs {
            assert!(lanes.items.iter().any(|i| {
                i.key == format!("gate:merge-corruption:{epoch}")
                    && i.detail[0] == corruption_alert(epoch)
                    && i.detail[1].contains("handoff")
            }));
        }
        db.conn
            .execute("DELETE FROM settings WHERE k GLOB 'merge-corruption:*'", [])?;
        assert!(View::read(&reader)?.corruption_banner(30).is_empty());
        assert!(!text(&reader, false)?.contains("R2 CORRUPTION"));
        Ok(())
    }

    #[test]
    fn merge_corruption_stays_red_above_every_tab_even_at_minimum_size() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        state::put(&db.conn, "gate:storage", &"Disk pressure")?;
        for epoch in [201, 203] {
            state::put(
                &db.conn,
                &format!("merge-corruption:{epoch}"),
                &serde_json::json!({"epoch":epoch, "evidence":"DO_NOT_SHOW"}),
            )?;
        }
        let view = View::read(&reader)?;
        let mut browser = Browser::default();
        for (w, h) in [(30, 10), (34, 16), (80, 24), (140, 40)] {
            let mut ui = Terminal::new(TestBackend::new(w, h))?;
            for tab in 0..5 {
                browser.switch(tab);
                browser.inform("Replan requested");
                for detail in [false, true] {
                    browser.detail = detail;
                    ui.draw(|frame| browser.draw(frame, &view))?;
                    let cells = &ui.backend().buffer().content;
                    let banner = cells
                        .iter()
                        .take(usize::from(w) * 2)
                        .filter(|c| c.fg == Color::Red)
                        .map(|c| c.symbol())
                        .collect::<String>();
                    for word in ["R2 CORRUPTION", "201", "203", "MERGE BLOCKED", "OPERATOR"] {
                        assert!(banner.contains(word), "{w}×{h} tab {tab} · {banner}");
                    }
                    let screen = cells.iter().map(|c| c.symbol()).collect::<String>();
                    assert!(!screen.contains("DO_NOT_SHOW"));
                    assert!(screen.contains("2 Plan") || screen.contains("2 Entire plan"));
                }
            }
        }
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
                    assert!(bytes.contains("201–203"));
                    assert_eq!(
                        bytes.contains("Projected finish"),
                        width >= 90 && height >= 30
                    );
                    assert!(!bytes.contains("PRIVATE") && !bytes.contains("never shown"));
                }
            }
        }
        assert!(b.key(KeyCode::End, &r)?);
        assert!(!b.key(KeyCode::Char('q'), &r)?);
        Ok(())
    }
    #[test]
    fn tab_switches_keep_the_same_dashboard_and_navigation_geometry() -> Result<()> {
        let (_dir, db, r) = sample()?;
        plan(&db)?;
        let mut v = View::read(&r)?;
        v.route_summary = Some("R2 available".into());
        v.gates.push("Storage pending".into());
        v.host_average = Some("Host 1m   CPU 7%   RAM 37%".into());
        for (w, h) in [
            (30, 10),
            (35, 16),
            (52, 18),
            (68, 24),
            (80, 24),
            (90, 30),
            (140, 39),
            (215, 52),
        ] {
            let mut browser = Browser::default();
            let initial = browser.compose(&v, w, h);
            let bar = initial
                .iter()
                .position(|line| {
                    line.to_string().contains("2 Plan")
                        || line.to_string().contains("2 Entire plan")
                })
                .unwrap();
            let labels = initial[bar].to_string();
            assert!(initial[bar].width() <= w, "navigation too wide at {w}");
            let gate = v.gates.pop().unwrap();
            let clear = browser.compose(&v, w, h);
            assert_eq!(clear[bar], initial[bar]);
            v.gates.push(gate);
            for tab in [1, 2, 3, 4, 0] {
                browser.key(KeyCode::Char(char::from(b'1' + tab as u8)), &r)?;
                assert_eq!(browser.tab, tab);
                let rows = browser.compose(&v, w, h);
                assert_eq!(
                    &rows[..bar],
                    &initial[..bar],
                    "dashboard on {tab} at {w}×{h}"
                );
                assert_eq!(rows[bar].to_string(), labels);
                assert_eq!(rows.len(), h);
            }
        }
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
            assert!(!summary.contains("Assumes release"));
            let mut browser = Browser::default();
            browser.switch(1);
            let plan = browser
                .compose(&view, columns, 24)
                .iter()
                .map(ToString::to_string)
                .collect::<Vec<_>>()
                .join("\n");
            assert_eq!(
                plan.matches("Assumes release").count(),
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
            assert!(text.contains("Seen") && !text.contains("1m 00s"));
            assert!(row.detail.join(" ").contains("Live ETA unknown"));
        }
        assert!(v.schedule(&v.epochs[0]).contains("Model"));
        assert!(v.range().contains("Finish"));
        Ok(())
    }
    #[test]
    fn lane_clocks_use_only_the_current_stage_forecast() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        let mut view = View::read(&reader)?;
        let now = view.plan.as_ref().unwrap().at;
        view.at = now;
        view.controller = Some(1);
        view.owners_checked = Some(now);
        let e = &mut view.epochs[1];
        e.operation = Some(Uuid::new_v4());
        e.phase = Phase::Warmup;
        e.since = now - 615;
        e.sample.at = now;
        let f = view.forecasts.get_mut(&202).unwrap();
        f.phase_eta = now + 125;
        f.stages[0].end = f.phase_eta;
        f.eta = now + 3600;
        for width in [30, 42, 64, 75, 95, 140] {
            let lanes = view.lanes(width);
            let row = &lanes.items[0].rows[0];
            assert!(lanes.header.contains("ETA"));
            assert!(row.chars().count() <= width);
            assert!(row.contains("10m") && row.contains("2m"), "{width} {row}");
            assert!(!row.contains("1h"));
            assert!(lanes.items[0].detail[1].contains("Stage elapsed 10m 15s    ETA 2m 05s"));
        }
        let clocks = |v: &View| v.lanes(100).items[0].detail[1].clone();
        view.forecasts.get_mut(&202).unwrap().plan_only = true;
        assert!(clocks(&view).ends_with("ETA —"));
        view.forecasts.get_mut(&202).unwrap().plan_only = false;
        view.epochs[1].phase = Phase::Generate;
        assert!(clocks(&view).ends_with("ETA —"));
        view.epochs[1].phase = Phase::Warmup;
        view.epochs[1].sample.at = now - 181;
        assert!(clocks(&view).ends_with("ETA —"));
        view.epochs[1].sample.at = now;
        view.at += 71;
        assert!(clocks(&view).ends_with("ETA —"));
        view.at = now;
        view.forecasts.get_mut(&202).unwrap().phase_eta = now;
        assert!(clocks(&view).ends_with("ETA —"));
        view.controller = None;
        assert_eq!(clocks(&view), "Stage elapsed —    ETA —");
        Ok(())
    }

    #[test]
    fn guardian_scan_hides_the_previous_stage_forecast_until_replay_resumes() -> Result<()> {
        let (mut view, worker) = traffic_fixture()?;
        let mut e = view.epochs[1].clone();
        e.since = view.at - 90;
        e.phase = Phase::Warmup;
        e.operation = Some(Uuid::new_v4());
        e.owner = worker.owner;
        e.sample.at = view.at;
        e.sample.local_scan = Some(state::LocalScan {
            archive: None,
            read: 2 * planner::GB - 1,
            total: 2 * planner::GB,
            since: view.at - 10,
        });
        assert_eq!(view.row_phase(&e), "Check snapshot");
        assert_eq!(view.progress(&e), "2.0GB / 2.0GB read…");
        assert_eq!(view.schedule(&e), "Live ETA unknown");
        assert!(view.forecast(&e).is_none());
        assert!(!view.details(&e).join(" ").contains("Measured stage"));
        view.at += 181;
        view.owners_checked = Some(view.at);
        assert_eq!(view.progress(&e), "—");
        assert!(view.forecast(&e).is_none());
        e.sample.at = view.at;
        e.sample.local_scan = None;
        assert!(view.forecast(&e).is_some());
        assert_eq!(view.row_phase(&e), "Warm up");
        Ok(())
    }

    #[test]
    fn local_playback_replaces_exhausted_model_eta_and_expires_without_delivery_credit()
    -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        let mut view = View::read(&reader)?;
        let now = view.plan.as_ref().unwrap().at;
        view.at = now;
        view.controller = Some(1);
        view.owners_checked = Some(now);
        let (_, worker) = traffic_fixture()?;
        let e = &mut view.epochs[1];
        e.phase = Phase::LocalChecks;
        e.owner = worker.owner;
        e.since = now - 24_000;
        e.operation = Some(Uuid::new_v4());
        e.sample.at = now;
        e.sample.local_playback = Some(engine::local_playback::example(now));
        let f = view.forecasts.get_mut(&202).unwrap();
        f.stages[0].phase = Phase::LocalChecks;
        f.plan_only = true;
        let row = |v: &View| {
            v.lanes(216)
                .items
                .into_iter()
                .find(|i| i.key == "epoch:202")
                .unwrap()
        };
        let item = row(&view);
        assert!(
            item.rows[0].contains("80.8% read · local playback"),
            "{:?}",
            item.rows
        );
        assert_eq!(item.bar.as_ref().unwrap().text, meter(80.769, 21));
        assert!(item.detail[1].ends_with("ETA 15m 00s"));
        assert!(!item.detail.join(" ").contains("Live ETA unknown"));
        assert!(!view.epochs[1].delivery_complete());
        view.at += 12;
        assert!(row(&view).detail[1].ends_with("ETA 14m 48s"));
        view.at += 34;
        assert!(row(&view).detail[1].ends_with("ETA —"));
        assert!(!row(&view).rows[0].contains("80.8%"));
        view.at = now;
        view.forecasts.get_mut(&202).unwrap().plan_only = false;
        view.epochs[1].sample.local_playback = Some(state::LocalPlayback::Unavailable);
        assert!(row(&view).detail[1].ends_with("ETA —"));
        assert!(!row(&view).rows[0].contains("80.8%"));
        Ok(())
    }

    #[test]
    fn active_lanes_sort_by_live_stage_eta_and_follow_the_selected_epoch() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        let mut view = View::read(&reader)?;
        let now = view.plan.as_ref().unwrap().at;
        view.at = now;
        view.controller = Some(1);
        view.owners_checked = Some(now);
        for (e, seconds) in view.epochs.iter_mut().zip([30, 3601, 3600]) {
            e.held = false;
            e.operation = Some(Uuid::new_v4());
            e.phase = Phase::Warmup;
            e.since = now - 10;
            e.sample.at = now;
            let f = view.forecasts.get_mut(&e.epoch).unwrap();
            f.phase_eta = now + seconds;
            f.stages[0].end = f.phase_eta;
            f.eta = now + 7200 + e.epoch as i64;
        }
        view.forecasts.get_mut(&201).unwrap().plan_only = true;
        let order = |v: &View, width| {
            v.lanes(width)
                .items
                .into_iter()
                .map(|item| item.key)
                .collect::<Vec<_>>()
        };
        // Both hours render identically. The earlier stage comes first even
        // though its projected final delivery comes later.
        for width in [30, 75, 120, 210] {
            assert_eq!(order(&view, width), ["epoch:203", "epoch:202", "epoch:201"]);
        }
        let mut browser = Browser {
            index: 1,
            ..Default::default()
        };
        browser.compose(&view, 120, 40);
        assert_eq!(browser.selected.as_deref(), Some("epoch:202"));
        view.epochs[2].sample.at = now - 181;
        browser.compose(&view, 120, 40);
        assert_eq!(browser.index, 0);
        assert_eq!(browser.selected.as_deref(), Some("epoch:202"));
        assert_eq!(order(&view, 120), ["epoch:202", "epoch:201", "epoch:203"]);

        view.epochs[2].sample.at = now;
        view.forecasts.get_mut(&201).unwrap().plan_only = false;
        view.forecasts.get_mut(&202).unwrap().phase_eta = now + 3600;
        view.epochs.reverse();
        assert_eq!(order(&view, 120), ["epoch:201", "epoch:202", "epoch:203"]);
        let (_, remote) = traffic_fixture()?;
        view.epochs[2].owner = remote.owner;
        view.epochs[2].owner.as_mut().unwrap().remote = true;
        assert_eq!(order(&view, 120), ["epoch:202", "epoch:203", "epoch:201"]);
        Ok(())
    }

    #[test]
    fn waiting_lane_shows_stage_age_without_using_retry_as_eta() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        let mut view = View::read(&reader)?;
        let now = view.plan.as_ref().unwrap().at;
        view.at = now;
        view.controller = Some(1);
        view.owners_checked = Some(now);
        view.epochs[1].phase = Phase::Warmup;
        view.epochs[1].since = now - 42;
        let line = |v: &View, width| {
            v.lanes(width)
                .items
                .into_iter()
                .find(|i| i.key == "epoch:202")
                .unwrap()
                .rows
                .join(" ")
        };
        assert!(line(&view, 100).contains("Elapsed 42s  ETA 1m 00s"));
        assert!(line(&view, 42).contains("Age 42s ETA 1m"));
        for width in [42, 63, 64, 79, 80, 100] {
            let header = view.lanes(width).heading(Group::Queue, width);
            let row = line(&view, width);
            assert_column(&header, &row, "Ep", "202");
            assert_column(&header, &row, "Stage", "Warm up");
            let label = if width < 80 { "Age" } else { "Elapsed" };
            assert_column(&header, &row, label, label);
        }
        view.epochs[1].restart_after = now + 180;
        assert!(line(&view, 100).contains("Elapsed 42s  ETA —  Retry in 3m 00s"));
        Ok(())
    }

    #[test]
    fn local_lane_total_uses_unrounded_current_samples_and_visible_columns() -> Result<()> {
        let (mut view, mut remote) = traffic_fixture()?;
        remote.owner.as_mut().unwrap().remote = true;
        let mut local = Epoch::new(301, view.at - 10);
        local.phase = Phase::Generate;
        local.operation = Some(Uuid::new_v4());
        local.sample = state::Sample {
            at: view.at,
            resident: 1_040_000_000,
            ram: Some(3_040_000_000),
            memory: Some(crate::memory::Usage {
                current: 3_040_000_000,
                anon: 1_140_000_000,
                file: 1_240_000_000,
                working: 2_000_000_000,
                peak_working: 3_000_000_000,
            }),
            tps: Some(9.4),
            sps: Some(0.004),
            ..Default::default()
        };
        remote.sample = local.sample.clone();
        let mut queued = Epoch::new(302, view.at - 10);
        queued.sample = local.sample.clone();
        view.epochs = vec![remote, queued];
        assert!(view.lanes(120).local_total.is_none());
        view.epochs.push(local.clone());
        local.epoch = 303;
        view.epochs.push(local);
        for width in [27, 40, 54, 55, 64, 70, 75, 86, 100, 110, 119, 120, 135, 140] {
            let list = view.lanes(width);
            let total = list.local_total.as_deref().unwrap();
            assert!(total.chars().count() <= width);
            assert!(!total.contains("partial"));
            if width >= 55 {
                assert!(total.starts_with("Total · 2 local"));
                for (header, value, min_width) in [
                    ("Disk", "2.1GB", 55),
                    ("RAM", "6.1GB", 55),
                    ("Anon", "2.3GB", 135),
                    ("File", "2.5GB", 135),
                    ("TPS", "19", 64),
                    ("Slots/s", "0.01", 64),
                ] {
                    if width >= min_width {
                        assert_column(&list.header, total, header, value);
                    }
                }
            }
        }
        view.epochs[3].sample.memory = None;
        assert!(!view.lanes(134).local_total.unwrap().contains("partial"));
        assert!(view.lanes(135).local_total.unwrap().contains("partial"));
        for at in [view.at - 181, view.at - 11, view.at + 1] {
            view.epochs[3].sample.at = at;
            let total = view.lanes(135).local_total.unwrap();
            assert!(
                total.contains("partial") && total.contains("1.0GB"),
                "{total}"
            );
            assert!(!total.contains("2.1GB"));
        }
        view.controller = None;
        let total = view.lanes(135).local_total.unwrap();
        assert!(total.contains("partial") && total.matches('—').count() == 10);
        Ok(())
    }

    #[test]
    fn lanes_header_counts_all_workers_across_groups_and_scroll_positions() -> Result<()> {
        let (mut view, mut remote) = traffic_fixture()?;
        remote.epoch = 202;
        remote.owner.as_mut().unwrap().remote = true;
        let mut local = Epoch::new(201, view.at);
        local.operation = Some(Uuid::new_v4());
        view.epochs = vec![local, remote, Epoch::new(203, view.at)];
        let header = |view: &View, scroll, width| {
            let mut browser = Browser {
                index: scroll,
                scroll,
                ..Default::default()
            };
            browser
                .compose(view, width, 24)
                .into_iter()
                .find(|row| row.to_string().starts_with("╭─ Lanes"))
                .unwrap()
        };
        for (scroll, group) in ["On server", "Remote workers", "Waiting & repair"]
            .into_iter()
            .enumerate()
        {
            let row = header(&view, scroll, 80);
            assert!(
                row.to_string()
                    .starts_with(&format!("╭─ Lanes · 2 active · {group}"))
            );
        }
        let narrow = header(&view, 2, 32);
        assert_eq!(narrow.width(), 32);
        assert!(narrow.to_string().contains("Lanes · 2 active"));
        view.controller = None;
        assert!(
            header(&view, 0, 80)
                .to_string()
                .contains("Lanes · 2 last seen")
        );
        view.controller = Some(3);
        view.epochs.clear();
        assert!(
            header(&view, 0, 80)
                .to_string()
                .contains("Lanes · 0 active")
        );
        Ok(())
    }

    #[test]
    fn local_total_stays_with_scrolled_workers_and_cannot_be_selected() -> Result<()> {
        let (_dir, _db, reader) = sample()?;
        let mut view = View::read(&reader)?;
        view.controller = Some(1);
        view.owners_checked = Some(view.at);
        view.epochs = (301..=340)
            .map(|n| {
                let mut e = Epoch::new(n, view.at - 10);
                e.phase = Phase::Generate;
                e.operation = Some(Uuid::new_v4());
                e.sample.at = view.at;
                e.sample.resident = 1_000_000_000;
                e
            })
            .collect();
        view.epochs.push(Epoch::new(341, view.at));
        assert_eq!(view.lanes(95).items.len(), 41);
        let mut browser = Browser::default();
        for index in [0, 19, 39, 40] {
            browser.index = index;
            browser.selected = None;
            let page = browser.compose(&view, 100, 24);
            let rows = page.iter().map(ToString::to_string).collect::<Vec<_>>();
            let marked = rows
                .iter()
                .filter(|line| line.contains('▶'))
                .collect::<Vec<_>>();
            assert_eq!(marked.len(), 1);
            assert!(marked[0].contains(&(301 + index).to_string()));
            let total = rows
                .iter()
                .find(|row| row.contains("Total · 40 local"))
                .unwrap();
            assert!(total.contains("40.0GB") && !total.contains('▶'));
            assert!(browser.page < 40);
            if index == 40 {
                assert_eq!(browser.selected.as_deref(), Some("epoch:341"));
            }
        }
        browser.scroll = 40;
        assert!(
            browser
                .compose(&view, 100, 24)
                .iter()
                .all(|line| !line.to_string().contains("Total ·"))
        );
        Ok(())
    }

    #[test]
    fn lanes_render_one_line_per_observed_job_and_unfinished_epoch() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        let _online = engine::register(&db, true)?;
        plan(&db)?;
        let now = state::now();
        state::put(&db.conn, "pause", &false)?;
        state::put(&db.conn, "owners_checked", &(db.generation, now))?;
        let mut running = db.epoch(202)?;
        running.operation = Some(Uuid::new_v4());
        running.phase = Phase::Warmup;
        running.warmup_slots = 100;
        running.since = now - 600;
        running.sample = state::Sample {
            at: now,
            slot: Some(running.epoch * planner::SLOTS - 50),
            sps: Some(3.5),
            tps: Some(0.),
            ram: Some(4_000_000_000),
            memory: Some(crate::memory::Usage {
                current: 4_000_000_000,
                anon: 2_500_000_000,
                file: 1_200_000_000,
                working: 3_000_000_000,
                peak_working: 3_600_000_000,
            }),
            resident: 15_000_000_000,
            ..Default::default()
        };
        db.save(&mut running, "running")?;
        let mut retry = db.epoch(203)?;
        retry.phase = Phase::Repair;
        retry.restart_after = now + 90;
        db.save(&mut retry, "retry scheduled")?;
        let mut view = View::read(&reader)?;
        view.at = now;
        let p = view.plan.as_mut().unwrap();
        p.slots = 4;
        p.target = 6;
        p.proven = 5;
        p.trial = 7;
        p.at = now;
        assert_eq!(view.active().len(), 1);
        assert!(text(&reader, false)?.contains("Total · 1 local"));
        for width in [80, 140] {
            let mut b = Browser::default();
            let list = view.lanes(width - 3);
            assert_eq!(list.items.len(), 3);
            assert!(
                list.items
                    .iter()
                    .all(|item| item.rows.len() == 1 && item.rows[0].chars().count() <= width - 3)
            );
            let display = b
                .compose(&view, width, 24)
                .iter()
                .map(ToString::to_string)
                .collect::<Vec<_>>()
                .join("\n");
            for expected in [
                "1 active",
                "1 in repair",
                "1 held",
                "Forecast 4 slots",
                "Target 6",
                "Proven high-water 5",
                "Trial 7",
                "Est. idle 3/4",
                if width == 80 { "202  Op" } else { "202   Op" },
                "Warm up",
                "51.0%",
                "3.50",
                "RAM",
                "Disk",
                "TPS",
                "Slots/s",
                "Elapsed",
                "ETA",
                "10m 00s",
                "4.0GB",
                "15.0GB",
                "╭─ Lanes · 1 active",
                "╭─ Disk used",
                "━",
                "203    Fix",
                "Recheck in 1m 30s",
            ] {
                assert!(display.contains(expected), "{expected} in {display}");
            }
            assert!(
                list.items[0]
                    .detail
                    .join(" ")
                    .contains("Anon 2.5GB    File 1.2GB")
            );
            if width == 140 {
                for part in ["Anon", "File", "2.5GB", "1.2GB"] {
                    assert!(display.contains(part), "{part} in {display}");
                }
            }
            for hidden in [
                "P10",
                "Finish",
                "Assumes release",
                "PRIVATE",
                "15.0%",
                "20.0%",
            ] {
                assert!(!display.contains(hidden), "{hidden} in {display}");
            }
            b.switch(3);
            assert!(
                view.repair_list(width - 3)
                    .items
                    .iter()
                    .all(|r| r.rows.len() == 1)
            );
            b.compose(&view, width, 24);
            b.key(KeyCode::Enter, &reader)?;
            assert!(
                b.compose(&view, width, 24)
                    .iter()
                    .any(|r| r.to_string().contains("Ticket test"))
            );
        }
        let download = view.epochs.iter_mut().find(|e| e.epoch == 202).unwrap();
        download.phase = Phase::Acquire;
        download.sample.verifying_since = Some(now - 35);
        download.sample.bps = Some(1_000_000.);
        let line = &view.lanes(132).items[0].rows[0];
        assert!(line.contains("Check snapshot") && line.contains("Checksum pending"));
        assert!(line.contains("35s") && !line.contains("MB/s"));
        view.at += 181;
        assert!(view.capacity().contains("Idle unknown"));
        for field in ["3.50", "4.0GB", "15.0GB", "51.0%"] {
            assert!(!view.lanes(77).items[0].rows[0].contains(field));
        }
        Ok(())
    }

    #[test]
    fn advisory_review_requires_a_live_current_generation_and_unexpired_ticket() -> Result<()> {
        let (_dir, db, epoch, ticket) = engine::review_fixture(None)?;
        let online = engine::register(&db, true)?;
        let at = state::now();
        let current = db.generation;
        for (generation, due, expected) in [
            (current - 1, at + 300, false),
            (current, at - 1, false),
            (current, at + 300, true),
        ] {
            state::put(
                &db.conn,
                &format!("investigation:{ticket}"),
                &serde_json::json!({
                    "generation":generation, "due":due, "attempts":1, "answer":null, "context":"private"
                }),
            )?;
            let view = View::read(&db)?;
            let repair = &view.repairs[&epoch];
            assert_eq!(repair.reviewing, expected);
            assert!(!repair.running);
            assert_eq!(
                repair
                    .replay_exit
                    .as_ref()
                    .unwrap()
                    .contains("investigating"),
                expected
            );
        }
        drop(online);
        assert!(!View::read(&db)?.repairs[&epoch].reviewing);
        Ok(())
    }

    #[test]
    fn idle_assigned_repair_precedes_unassigned_backfill_even_on_narrow_screens() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        let mut v = View::read(&reader)?;
        v.controller = Some(53);
        v.owners_checked = Some(v.at);
        v.mode = "EXECUTE";
        v.epochs = (1000..=1122).map(|n| Epoch::new(n, v.at)).collect();
        v.epochs[0].phase = Phase::Repair;
        v.epochs[0].reason = "private token=SECRET".into();
        let ticket = v.repairs.remove(&201).unwrap();
        v.repairs.insert(1000, ticket);
        v.routes = serde_json::json!({
            "at":v.at, "controller_generation":53, "execution_release_current":true,
            "release_valid_until":v.at+600, "range_revision":0,
            "admissible_assignment":[1000]
        });
        v.gates
            .push("Gate storage   Recheck capacity between R2 batches".into());
        for (phase, running, reason) in [
            (Phase::Repair, false, "E1000 awaiting repair"),
            (Phase::Repair, true, "E1000 repair in progress"),
            (Phase::Attention, false, "E1000 needs attention"),
        ] {
            v.epochs[0].phase = phase;
            v.repairs.get_mut(&1000).unwrap().running = running;
            let line = v.capacity();
            for part in [
                reason,
                "0 active",
                "0 queued",
                "122 unassigned",
                "Est. idle 1/1",
            ] {
                assert!(line.contains(part), "{part} missing from {line}");
            }
            assert!(!line.contains("no assigned backfill") && !line.contains("SECRET"));
            for width in [34, 80, 140] {
                let rows = v.compact_header(width, 15);
                assert!(rows.iter().any(|r| r.to_string().contains(reason)));
                assert!(rows.iter().all(|r| r.width() <= width));
            }
        }
        v.repairs.get_mut(&1000).unwrap().reviewing = true;
        assert!(v.capacity().starts_with("E1000 review in progress"));
        v.mode = "EXECUTE · PAUSED";
        assert!(v.capacity().contains("admissions paused"));
        v.mode = "EXECUTE";
        v.owners_checked = None;
        assert!(!v.capacity().contains("E1000"));
        v.owners_checked = Some(v.at);
        v.routes["execution_release_current"] = false.into();
        assert!(!v.capacity().contains("E1000"));
        v.routes["execution_release_current"] = true.into();
        v.routes["admissible_assignment"] = serde_json::json!([]);
        assert!(v.capacity().contains("no assigned backfill"));
        v.routes["admissible_assignment"] = serde_json::json!([1000, 1001]);
        assert!(v.capacity().contains("1 queued") && !v.capacity().contains("E1000"));
        Ok(())
    }

    #[test]
    fn idle_slot_distinguishes_assignment_gaps_from_repair_rechecks() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        let mut v = View::read(&reader)?;
        v.controller = Some(53);
        v.owners_checked = Some(v.at);
        v.mode = "EXECUTE";
        v.plan.as_mut().unwrap().slots = 2;
        v.epochs[1].operation = Some(Uuid::new_v4());
        v.epochs[1].phase = Phase::Generate;
        v.epochs[2].phase = Phase::Repair;
        v.epochs[2].restart_after = v.at + 300;
        let mut unassigned = Epoch::new(204, v.at);
        unassigned.imported = true;
        unassigned.phase = Phase::Reconcile;
        v.epochs.push(unassigned);
        v.routes = serde_json::json!({
            "at":v.at, "controller_generation":53, "execution_release_current":true,
            "release_valid_until":v.at+600, "range_revision":0,
            "admissible_assignment":[202,203]
        });
        let line = v.capacity();
        for part in [
            "1 active",
            "0 queued",
            "1 in repair",
            "1 unassigned",
            "1 held",
            "Est. idle 1/2",
            "no assigned backfill",
        ] {
            assert!(line.contains(part), "{part} missing from {line}");
        }
        let lanes = v.lanes(140);
        let repair = lanes.items.iter().find(|r| r.key == "epoch:203").unwrap();
        assert!(repair.rows[0].contains("Recheck in 5m 00s"));
        assert!(!repair.rows[0].contains("Retry"));
        v.repairs.insert(
            203,
            Repair {
                count: 1,
                activity: None,
                replay_exit: None,
                mark: None,
                pending: 1,
                turns: 0,
                last: "incident".into(),
                running: false,
                reviewing: false,
                due: v.at + 30,
            },
        );
        let next = |v: &View| {
            v.repair_list(140)
                .items
                .into_iter()
                .find(|r| r.key == "epoch:203")
                .unwrap()
                .rows
                .join(" ")
        };
        assert!(next(&v).contains("Recheck in 30s"));
        v.repairs.get_mut(&203).unwrap().running = true;
        assert!(next(&v).contains("Repair in progress"));
        v.repairs.remove(&203);
        v.gates
            .push("Gate storage   Recheck capacity between R2 batches".into());
        assert!(v.capacity().contains("no assigned backfill"));
        v.mode = "EXECUTE PAUSED";
        assert!(v.capacity().contains("admissions paused"));
        v.mode = "EXECUTE";
        v.epochs[2].phase = Phase::Warmup;
        assert!(v.capacity().contains("1 queued"));
        assert!(v.capacity().contains("R2 batch"));
        assert!(!v.capacity().contains("no assigned backfill"));
        v.epochs[2].phase = Phase::Repair;
        for (field, value) in [
            ("controller_generation", 52),
            ("range_revision", 1),
            ("at", v.at - 71),
            ("release_valid_until", v.at),
        ] {
            let old = v.routes[field].take();
            v.routes[field] = value.into();
            let line = v.capacity();
            assert!(line.contains("1 pending"), "{line}");
            assert!(!line.contains("unassigned") && !line.contains("no assigned backfill"));
            v.routes[field] = old;
        }
        Ok(())
    }

    #[test]
    fn planned_slots_explain_waiting_downloads_even_during_a_transfer() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        let mut view = View::read(&reader)?;
        view.controller = Some(44);
        view.owners_checked = Some(view.at);
        view.mode = "EXECUTE";
        view.gates
            .push("Gate storage   Recheck capacity between R2 batches".into());
        view.epochs[1].operation = Some(Uuid::new_v4());
        view.epochs[1].phase = Phase::Generate;
        view.epochs[2].phase = Phase::Acquire;
        view.epochs[2].inventory = "missing".into();
        let next = |v: &View| {
            v.lanes(132)
                .items
                .into_iter()
                .find(|r| r.key == "epoch:203")
                .unwrap()
                .rows
                .join(" ")
        };
        assert!(next(&view).contains("All planned slots busy"));
        assert!(view.capacity().contains("All planned slots busy"));
        view.mode = "EXECUTE PAUSED";
        assert!(next(&view).contains("admissions paused"));
        view.mode = "EXECUTE";
        view.plan.as_mut().unwrap().slots = 2;
        assert!(next(&view).contains("R2 batch"));
        view.plan.as_mut().unwrap().slots = 1;
        view.at += 71;
        assert!(next(&view).contains("R2 batch"));
        Ok(())
    }

    #[test]
    fn startup_shows_pressure_and_disk_without_credit_or_estimates() -> Result<()> {
        let (mut v, worker) = traffic_fixture()?;
        let mut e = v.epochs[1].clone();
        let id = Uuid::new_v4();
        e.operation = Some(id);
        e.owner = worker.owner;
        e.since = v.at - 90;
        e.phase = Phase::Warmup;
        e.sample = state::Sample {
            at: v.at,
            tps: Some(9999.),
            sps: Some(999.),
            ..Default::default()
        };
        v.activity.insert(
            id,
            activity::Activity {
                restoring: true,
                rates: Some([169000000, 0]),
                psi: Some(90.48),
            },
        );
        assert_eq!(v.row_phase(&e), "Restore snapshot");
        assert_eq!(v.progress(&e), "W 169.0MB/s R 0B/s");
        assert_eq!(v.schedule(&e), "Live ETA unknown");
        assert!(v.details(&e).join(" ").contains("I/O PSI 60s 90.5%"));
        v.epochs = vec![e.clone()];
        v.host_psi = Some(3.125);
        for width in [176, 215] {
            let line = v.lanes(width).items[0].rows.join(" ");
            assert!(
                line.contains("Restore snapshot")
                    && line.contains("W 169.0MB/s R 0B/s")
                    && !line.contains("9,999"),
                "{line}"
            );
            assert!(
                Browser::default()
                    .compose(&v, width, 49)
                    .iter()
                    .any(|s| s.to_string().contains("I/O PSI 60s 3.1%"))
            );
        }
        v.activity.get_mut(&id).unwrap().restoring = false;
        assert_eq!(v.row_phase(&e), "Starting replay");
        let fresh = e.clone();
        e.owner.as_mut().unwrap().remote = true;
        assert!(v.startup(&e).is_none());
        e = fresh.clone();
        e.sample.at -= 21;
        assert!(v.startup(&e).is_none());
        e = fresh.clone();
        e.sample.slot = Some(1);
        assert_eq!(v.row_phase(&e), "Warm up");
        e = fresh.clone();
        e.operation = Some(Uuid::new_v4());
        assert!(v.startup(&e).is_none());
        e = fresh.clone();
        e.sample.local_scan = Some(state::LocalScan {
            read: 1,
            total: 2,
            since: v.at - 10,
            archive: None,
        });
        assert_eq!(v.row_phase(&e), "Check snapshot");
        e = fresh;
        e.phase = Phase::Repair;
        assert!(v.startup(&e).is_none());
        Ok(())
    }

    #[test]
    fn private_restore_shows_scope_io_only_between_verification_and_first_slot() -> Result<()> {
        let (mut v, worker) = traffic_fixture()?;
        let mut e = Epoch::new(1000, v.at - 90);
        e.phase = Phase::Repair;
        e.owner = worker.owner;
        let id = Uuid::new_v4();
        e.operation = Some(id);
        e.sample.at = v.at;
        e.sample.diagnostic_progress_at = Some(v.at - 10);
        v.activity.insert(
            id,
            activity::Activity {
                restoring: true,
                rates: Some([169_000_000, 7_000_000]),
                psi: Some(2.1),
            },
        );
        e.sample.bytes = Some(1_000_000_000);
        assert_eq!(v.diagnostic_progress(&e), "Copied 1.0GB");
        assert!(v.startup(&e).is_none());
        e.sample.verifying_since = Some(v.at);
        assert_eq!(v.diagnostic_progress(&e), "Checking snapshot");
        e.sample.bytes = None;
        assert!(v.startup(&e).is_none());
        e.sample.verifying_since = None;
        assert_eq!(v.diagnostic_progress(&e), "W 169.0MB/s R 7.0MB/s");
        assert_eq!(v.row_phase(&e), "Diag restore");
        assert!(v.diagnostic_pct(&e).is_none());
        assert!(v.forecast(&e).is_none());
        assert!(v.details(&e).join(" ").contains("no production credit"));
        v.epochs = vec![e.clone()];
        let lane = v.lanes(176).items[0].rows.join(" ");
        assert!(
            lane.contains("Diag restore") && lane.contains("W 169.0MB/s R 7.0MB/s"),
            "{lane}"
        );
        let fresh = e.clone();
        e.sample.slot = Some(431_981_561);
        assert!(v.startup(&e).is_none());
        assert_eq!(v.diagnostic_progress(&e), "Warmup slot 431,981,561");
        e = fresh.clone();
        e.sample.diagnostic_progress_at = Some(e.since - 1);
        assert!(v.startup(&e).is_none());
        e = fresh.clone();
        e.owner.as_mut().unwrap().matched = false;
        assert!(v.startup(&e).is_none());
        v.at += 21;
        assert!(v.startup(&fresh).is_none());
        Ok(())
    }

    #[test]
    fn stage_change_distinguishes_pending_counters_from_expired_samples() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        let mut view = View::read(&reader)?;
        view.controller = Some(44);
        view.owners_checked = Some(view.at);
        let e = &mut view.epochs[1];
        e.operation = Some(Uuid::new_v4());
        e.phase = Phase::Generate;
        e.since = view.at - 5;
        e.sample.at = e.since - 3;
        e.sample.tps = Some(9876.);
        let line = |v: &View| v.lanes(132).items[0].rows.join(" ");
        let changed = line(&view);
        assert!(changed.contains("Awaiting sample") && !changed.contains("9876"));
        view.epochs[1].phase = Phase::Warmup;
        view.epochs[1].sample.at = view.at;
        view.epochs[1].sample.tps = None;
        assert!(line(&view).contains("Awaiting first slot"));
        view.epochs[1].sample.at = view.at - 181;
        assert!(line(&view).contains("Stale"));
        Ok(())
    }

    #[test]
    fn retained_owner_records_do_not_override_this_generations_claims() -> Result<()> {
        let (mut view, mut prior) = traffic_fixture()?;
        prior.owner.as_mut().unwrap().matched = false;
        let mut managed = Epoch::new(201, view.at);
        managed.phase = Phase::Warmup;
        managed.inventory = "missing".to_owned();
        view.epochs = vec![prior, managed];
        view.recovery.insert(
            256,
            serde_json::from_value(serde_json::json!({
                "stage":"Reviewed","detail":"archived","checked":1000,"due":1100,"attempts":5
            }))?,
        );
        view.routes = serde_json::json!({"controller_generation":3,"legacy_local_claims":[]});
        assert!(!view.capacity().contains("legacy drain"));
        let list = view.lanes(130);
        assert_eq!(list.items[0].key, "epoch:201");
        let history = &list.items[1].rows[0];
        assert!(history.contains("Reviewed") && history.contains("Analysis only"));
        assert!(
            !history.contains("turn")
                && !history.contains("attempt")
                && !history.contains("recheck")
        );
        view.routes["legacy_local_claims"] = serde_json::json!([256]);
        assert!(view.capacity().contains("confirm legacy drain"));
        view.routes["controller_generation"] = serde_json::json!(2);
        assert!(!view.capacity().contains("legacy drain"));
        Ok(())
    }

    #[test]
    fn verified_pairs_leave_only_missing_and_held_deliveries_in_the_forecast() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        let mut view = View::read(&reader)?;
        view.epochs = (201..=300)
            .map(|n| {
                let mut e = Epoch::new(n, view.at);
                if n < 253 {
                    e.inventory = "ready-pair".into();
                    e.phase = Phase::ReadyPair;
                } else {
                    e.inventory = "missing".into();
                    e.phase = Phase::Planned;
                }
                e
            })
            .collect();
        view.epochs[99].held = true;
        let plan = view.plan.as_mut().unwrap();
        let prototype = plan.epochs[0].clone();
        plan.epochs = view
            .epochs
            .iter()
            .map(|e| {
                let mut f = prototype.clone();
                f.epoch = e.epoch;
                if ready(e) {
                    f.stages.clear();
                }
                f
            })
            .collect();
        assert_eq!(view.verified(), 52);
        assert_eq!(view.remaining(), 48);
        assert_eq!(view.lanes(100).items.len(), 48);
        assert!(view.capacity().contains("47 pending  1 held"));
        let chart = view.chart(120);
        let caption = chart[1].to_string();
        assert!(
            caption.contains("52 verified") && caption.contains("48 projected"),
            "{caption}"
        );
        assert!(!caption.contains("proof") && !caption.contains("0 new landings"));
        assert!(chart[6].to_string().contains("+48 (partial)"));
        Ok(())
    }

    #[test]
    fn finish_calendar_spans_years_without_turning_projections_into_landings() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        let mut view = View::read(&reader)?;
        let stamp = |s: &str| DateTime::parse_from_rfc3339(s).unwrap().timestamp();
        let start = stamp("2026-12-15T06:00:00Z");
        let end = stamp("2028-03-24T18:20:00Z");
        view.at = start;
        view.host_average = Some("Host 1m   CPU 27%   RAM 10GB".into());
        let p = view.plan.as_mut().unwrap();
        assert_eq!(p.unfinished().count(), 3);
        p.at = start;
        p.p10 = stamp("2027-10-25T23:45:00Z");
        p.eta = end;
        p.p90 = stamp("2029-02-06T04:55:00Z");
        p.epochs[0].eta = end;
        p.epochs[1].eta = start + (end - start) / 4;
        p.epochs[2].stages.clear();
        view.epochs[2].phase = Phase::Landed;
        view.missing = 1;
        view.landed.insert(203, start - 10);
        for (width, height) in [(120, 40), (215, 53)] {
            let lines = Browser::default().compose(&view, width, height);
            let display = lines
                .iter()
                .map(ToString::to_string)
                .collect::<Vec<_>>()
                .join("\n");
            for expected in [
                format!("Projected finish · P50 {}", timestamp(end)).as_str(),
                "conditional",
                format!("P10 {}", timestamp(stamp("2027-10-25T23:45:00Z"))).as_str(),
                format!("P90 {}", timestamp(stamp("2029-02-06T04:55:00Z"))).as_str(),
                "1 new landing recorded",
                "2 projected",
                "1/3 verified",
                "RAM excludes reclaimable cache",
                "Host 1m   CPU 27%   RAM 10GB",
                "╭─ Lanes",
            ] {
                assert!(display.contains(expected), "{expected} in {display}");
            }
            let chart = view.chart(width);
            assert!(chart.iter().all(|row| row.width() == width));
            assert!(chart[5].to_string().contains(&timestamp(start)[..10]));
            assert!(chart[5].to_string().contains(&timestamp(end)[..10]));
            assert!(chart[5].to_string().contains("2027-"));
            // The first commit occurs a quarter of the way across. The
            // second commit must only fill the top row at the right edge.
            assert_eq!(chart[2].to_string().matches('█').count(), 1);
            assert_eq!(
                chart[4].to_string().matches('█').count(),
                (width - 11) - (width - 12).div_ceil(4)
            );
        }
        view.at = end + 1;
        let chart = view.chart(120);
        assert!(chart[1].to_string().contains("elapsed"));
        assert_eq!(view.landed.len(), 1);
        for f in &mut view.plan.as_mut().unwrap().epochs {
            f.stages.clear();
        }
        assert!(view.chart(120).is_empty());
        view.plan = None;
        assert!(view.chart(215).is_empty());
        Ok(())
    }

    #[test]
    fn disk_bar_shows_the_latest_valid_reading_and_never_mixes_samples() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        let at = View::read(&reader)?.history[0].at;
        for (id, offset, capacity, free) in [
            (2, 60, 1_000_000_000_000i64, 500_000_000_000i64),
            (3, 60, 4_000_000_000_000, 1_400_000_000_000),
            (4, 30, 200, 80),
            (5, 90, 0, 0),
            (6, 90, 100, 101),
            (7, 120, 100, 10),
        ] {
            db.conn.execute(
                "INSERT INTO plans SELECT ?,?,json_set(data,'$.disk_capacity',?,'$.free',?,'$.at',?) FROM plans WHERE id=1",
                rusqlite::params![id,at+offset,capacity,free,at+offset],
            )?;
        }
        let mut v = View::read(&reader)?;
        v.at = at + 90;
        let header = |v: &View, w, h| {
            v.compact_header(w, h)
                .iter()
                .map(ToString::to_string)
                .collect::<Vec<_>>()
                .join("\n")
        };
        for (w, h) in [(68, 24), (80, 24), (90, 30), (140, 39), (215, 52)] {
            let text = header(&v, w, h);
            for expected in [
                "Disk used · 65.0%",
                "■ Used",
                "■ Free",
                "2.60TB",
                "1.40TB",
                "4.00TB",
                "35.0%",
                &clock(at + 60),
                "█",
                "▒",
            ] {
                assert!(
                    text.contains(expected),
                    "missing {expected} at {w}×{h} in {text}"
                );
            }
            if w >= 90 && h >= 30 {
                assert!(text.contains("100%"));
            }
        }
        v.at = at;
        let single = header(&v, 80, 24);
        assert!(single.contains("Disk used · 50.0%") && single.contains("▒"));
        v.history.clear();
        assert!(header(&v, 215, 52).contains("Waiting for disk samples"));
        Ok(())
    }

    #[test]
    fn disk_shares_use_only_a_complete_consistent_scan_and_scale_to_the_terminal() -> Result<()> {
        use crate::accounting::{Disk, Report};
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        let mut v = View::read(&reader)?;
        let scan = Report {
            started: v.at - 6,
            finished: v.at - 4,
            complete: true,
            bytes: 400,
            entries: vec![],
            disk: Some(Disk {
                capacity: 1000,
                free: 250,
                cache: 210,
                jet: 110,
                diagnostics: 40,
                snapshots: 15,
                ledger: 20,
                support: 5,
            }),
        };
        v.allocation = Some(scan.clone());
        for width in 68..=240 {
            for height in [24, 30] {
                let rows = v.compact_header(width, height);
                let text = rows
                    .iter()
                    .map(ToString::to_string)
                    .collect::<Vec<_>>()
                    .join("\n");
                for part in [
                    "Disk used · 75.0%",
                    "Coordinator",
                    "400B",
                    "40.0%",
                    "Other",
                    "350B",
                    "35.0%",
                    "Free",
                    "250B",
                    "25.0%",
                ] {
                    assert!(
                        text.contains(part),
                        "{width}x{height} missing {part} in {text}"
                    );
                }
                assert!(rows.iter().all(|r| r.width() <= width));
                if width >= 90 && height == 30 {
                    for part in [
                        "Replay cache",
                        "52.5%",
                        "JET files",
                        "27.5%",
                        "Diagnostics",
                        "Snapshots",
                        "Ledger files",
                        "State & jobs",
                        "Usable",
                    ] {
                        assert!(
                            text.contains(part),
                            "{width}x{height} missing {part} in {text}"
                        );
                    }
                }
            }
        }
        for case in 0..6 {
            let mut bad = scan.clone();
            match case {
                0 => bad.complete = false,
                1 => bad.finished = v.at + 1,
                2 => {
                    bad.started = v.at - 1000;
                    bad.finished = v.at - 901
                }
                3 => bad.disk.as_mut().unwrap().free = 700,
                4 => bad.bytes = 399,
                _ => bad.disk = None,
            }
            v.allocation = Some(bad);
            let rows = v.compact_header(215, 52);
            assert!(rows[0].to_string().contains("Disk used · 50.0%"));
            assert!(
                !rows
                    .iter()
                    .any(|line| line.to_string().contains("Coordinator"))
            );
        }
        Ok(())
    }

    fn budget_fixture(v: &mut View, overlap: u64) {
        let p = v.plan.as_ref().unwrap();
        v.controller = Some(7);
        v.routes = serde_json::json!({
            "at": v.at,
            "plan": p.id,
            "plan_at": p.at,
            "controller_generation": 7,
            "storage_overlap_bytes": overlap,
            "after_reserves_bytes": p.free.saturating_sub(p.floor).saturating_sub(p.growth).saturating_sub(overlap)
        });
    }

    #[test]
    fn reserved_space_is_a_share_of_plan_free_and_keeps_the_scan_separate() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        let mut v = View::read(&reader)?;
        budget_fixture(&mut v, 100_000_000_000);
        v.allocation = Some(crate::accounting::Report {
            started: v.at - 40,
            finished: v.at - 32,
            complete: true,
            bytes: 900_000_000_000,
            entries: vec![],
            disk: Some(crate::accounting::Disk {
                capacity: 4_000_000_000_000,
                free: 1_000_000_000_000,
                cache: 900_000_000_000,
                ..Default::default()
            }),
        });
        let rows = v.compact_header(215, 52);
        let text = rows
            .iter()
            .map(ToString::to_string)
            .collect::<Vec<_>>()
            .join("\n");
        for part in [
            "Disk used · 75.0%",
            "■ Free 1.00TB",
            "Free space 2.00TB",
            "Reserved 400.0GB (20.0%)",
            "Growth 100.0GB",
            "Safety 200.0GB",
            "Transfers 100.0GB",
            "Available 1.60TB",
            "Coordinator breakdown",
            "Replay cache",
        ] {
            assert!(text.contains(part), "missing {part} in {text}");
        }
        assert!(v.capacity().contains("1.6TB after reserves"));
        assert!(v.resources().contains("Reserved 400.0GB   Available 1.6TB"));
        // A 215-column dashboard gives each bar exactly 82 cells.
        assert!(text.contains(&format!(
            "{}{}{}{}",
            "█".repeat(4),
            "▓".repeat(8),
            "░".repeat(4),
            "▒".repeat(66)
        )));
        assert!(text.contains(&format!(
            "{}{}{}",
            "█".repeat(18),
            "▓".repeat(44),
            "▒".repeat(20)
        )));
        for width in 68..=240 {
            for height in [24, 30] {
                let header = v.compact_header(width, height);
                let n = if height == 30 && width >= 90 { 14 } else { 6 };
                assert!(header[n].to_string().contains("Host 1m"));
                assert!(
                    header[..n].iter().all(|row| row.width() == width),
                    "{width}×{height}"
                );
                assert!(
                    header[..n]
                        .iter()
                        .any(|row| row.to_string().contains("Reserved 400.0GB")),
                    "{width}×{height}"
                );
                assert_eq!(
                    header[..n]
                        .iter()
                        .filter(|row| row.to_string().contains("▒▒"))
                        .count(),
                    2,
                    "{width}×{height}"
                );
            }
        }
        Ok(())
    }

    #[test]
    fn free_space_never_borrows_a_stale_or_unrelated_reservation() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        let mut v = View::read(&reader)?;
        budget_fixture(&mut v, 0);
        let text = |v: &View| {
            v.compact_header(215, 52)
                .iter()
                .map(ToString::to_string)
                .collect::<Vec<_>>()
                .join("\n")
        };
        assert!(text(&v).contains("Reserved 300.0GB (15.0%)"));
        assert!(!text(&v).contains("Transfers"));
        for (name, bad) in [
            ("at", v.at + 1),
            ("controller_generation", 8),
            ("plan", 2),
            ("plan_at", v.at - 10),
            ("storage_overlap_bytes", 1),
            ("after_reserves_bytes", 0),
        ] {
            let old = v.routes[name].take();
            assert!(v.disk_budget().is_none());
            v.routes[name] = bad.into();
            assert!(!text(&v).contains("Reserved"), "{name}");
            v.routes[name] = old;
        }
        v.at += 71;
        assert!(v.disk_budget().is_none());
        assert!(!v.capacity().contains("after reserves"));
        assert!(text(&v).contains("Disk used · 50.0%"));
        Ok(())
    }

    #[test]
    fn a_free_space_deficit_stops_at_the_free_byte_count() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        let mut v = View::read(&reader)?;
        for (free, required, expected) in [
            (0, 10, "No free space"),
            (100, 100, "Reserved 100B (100.0%)"),
            (100, u64::MAX, "Over budget"),
            (100, 0, "Reserved 0B (0.0%)"),
        ] {
            let p = v.plan.as_mut().unwrap();
            p.free = free;
            p.floor = required;
            p.growth = 0;
            v.history[0].free = Some(free);
            budget_fixture(&mut v, if required == u64::MAX { 1 } else { 0 });
            let rows = v.compact_header(215, 52);
            assert!(
                rows.iter().any(|row| row.to_string().contains(expected)),
                "{expected}"
            );
            assert!(rows.iter().all(|row| row.width() <= 215));
            if free == 100 && required >= free {
                assert!(
                    rows.iter()
                        .any(|row| row.to_string().contains("Reserved 100B (100.0%)"))
                );
            }
        }
        Ok(())
    }

    #[test]
    fn disk_spans_the_left_stack_without_changing_tab_or_table_height() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        let mut v = View::read(&reader)?;
        for w in 68..=240 {
            for h in [24, 30] {
                let rows = v.compact_header(w, h);
                let stacked = w >= 90 && h >= 30;
                let height = if stacked { 14 } else { 6 };
                let title = rows[0].to_string();
                let (left, disk) = title.split_once("╮ ╭").unwrap();
                let campaign = left.chars().count() + 1;
                assert!(disk.starts_with("─ Disk used"));
                assert_eq!(rows[height - 1].to_string().matches('╯').count(), 2);
                assert!(rows[height].to_string().contains("Host 1m"));
                for (i, row) in rows[..height].iter().enumerate() {
                    let text = row.to_string();
                    assert_eq!(row.width(), w, "{w}×{h} {text}");
                    if i > 0 && i < height - 1 {
                        assert_eq!(text.chars().nth(campaign + 1), Some('│'), "{w}×{h} {text}");
                    }
                }
                if stacked {
                    assert!(rows[6].to_string().starts_with("╭─ Projected finish · P50"));
                    assert_eq!(rows[6].to_string().chars().nth(campaign - 1), Some('╮'));
                    assert!(rows[12].to_string().contains("Deliveries"));
                    if w == 215 {
                        assert!((110..=135).contains(&campaign));
                    }
                }
            }
        }
        v.plan = None;
        assert!(v.compact_header(215, 52)[6].to_string().contains("Host 1m"));
        Ok(())
    }

    #[test]
    fn disk_bar_handles_full_and_empty_without_phantom_segments() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        let mut v = View::read(&reader)?;
        for (free, percentage, absent) in [(0, "100.0%", '▒'), (4_000_000_000_000, "0.0%", '█')]
        {
            v.history[0].free = Some(free);
            for (w, h) in [(68, 24), (120, 40), (215, 52)] {
                let rows = v.compact_header(w, h);
                assert!(
                    rows[0]
                        .to_string()
                        .contains(&format!("Disk used · {percentage}"))
                );
                let disk_col = rows[0].to_string().chars().position(|c| c == '╮').unwrap() + 2;
                for row in &rows[1..if h == 24 { 5 } else { 13 }] {
                    assert_eq!(row.width(), w);
                    let line = row.to_string();
                    assert!(!line.chars().skip(disk_col).any(|c| c == absent), "{line}");
                }
            }
        }
        Ok(())
    }

    #[test]
    fn legacy_disk_history_uses_only_the_enrolled_hosts_filesystem() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        plan(&db)?;
        db.conn.execute(
            "UPDATE plans SET data=json_set(json_remove(data,'$.disk_capacity'),'$.free',0)",
            [],
        )?;
        let v = View::read(&reader)?;
        assert!(
            v.compact_header(80, 24)[0]
                .to_string()
                .contains("Disk used · 100.0%")
        );
        assert_eq!(
            v.history[0].disk_capacity,
            planner::disk_space(&db.config.root)?.1
        );
        assert!(v.plan.unwrap().disk_capacity.is_none());
        state::put(&db.conn, "enrolled_host", &"another-machine")?;
        let v = View::read(&reader)?;
        assert!(
            v.compact_header(80, 24)
                .iter()
                .any(|row| row.to_string().contains("Waiting for disk samples"))
        );
        Ok(())
    }

    #[test]
    fn a_repair_minimum_is_attempt_bound_and_distinct_from_measured_resources() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        let mut e = db.epoch(201)?;
        e.phase = Phase::Repair;
        db.save(&mut e, "repair")?;
        let at = state::now();
        let record = serde_json::json!({
            "epoch":e.epoch, "attempt":e.attempt, "ticket":"local", "step":"TestsRan",
            "request":{"min_ram_bytes":2_000_000_000u64,"min_disk_bytes":5_000_000_000u64,"until":at+600},
            "evidence":"PRIVATE"
        });
        let hash = state::evidence(&db.conn, e.epoch, "repair_resources", &record)?;
        state::put(
            &db.conn,
            &format!("repair-resources:201:{}", e.attempt),
            &hash,
        )?;
        let mut view = View::read(&reader)?;
        view.at = at;
        let row = &view.repair_list(100).items[0].rows[0];
        assert!(
            row.contains("RAM ≥2.0GB")
                && row.contains("disk ≥5.0GB")
                && row.contains("10m 00s left"),
            "{row}"
        );
        assert!(!row.contains("PRIVATE"));
        view.at += 601;
        assert!(view.repair_list(100).items[0].rows[0].contains("expired"));
        e.attempt += 1;
        db.save(&mut e, "new attempt")?;
        assert!(View::read(&reader)?.requests.is_empty());
        Ok(())
    }

    #[test]
    fn scratch_progress_uses_complete_byte_ledgers_and_current_readbacks() -> Result<()> {
        let (_dir, _db, reader) = sample()?;
        let mut v = View::read(&reader)?;
        let set = Uuid::new_v4();
        let mut row = StorageSummary {
            id: Uuid::new_v4(),
            node: v.node.clone(),
            epoch: 201,
            kind: storage::Kind::Cache,
            phase: storage::Phase::Uploading,
            creator: "auto".into(),
            bytes: 999_000_000_000,
            reason: "automatic".into(),
            age_secs: 18,
            consumers: vec![],
            measured_free: None,
            scratch_objects: None,
            controller_restore: false,
            scratch_set: Some(set),
        };
        let journal = rusqlite::Connection::open_in_memory()?;
        journal.execute_batch(
            "CREATE TABLE storage_objects(set_id TEXT, ordinal INTEGER, etag TEXT, absent_at INTEGER)",
        )?;
        for i in 0..4 {
            journal.execute(
                "INSERT INTO storage_objects(set_id,ordinal,etag) VALUES(?,?,?)",
                rusqlite::params![set.to_string(), i, (i < 2).then_some("PRIVATE")],
            )?;
        }
        let read = |s: &StorageSummary, generation| {
            offload::counts(&journal, std::slice::from_ref(s), generation)
        };
        v.transfer_counts = read(&row, Some(2))?;
        assert!(
            v.object_progress(&row, 36)
                .unwrap()
                .contains("50.0% 2/4 objects")
        );
        journal.execute_batch(
            "ALTER TABLE storage_objects ADD COLUMN verified INTEGER;
             ALTER TABLE storage_objects ADD COLUMN bytes INTEGER;
             UPDATE storage_objects SET verified = CASE ordinal WHEN 0 THEN 1 ELSE 2 END,
                bytes = CASE ordinal WHEN 0 THEN 500000000000 WHEN 1 THEN 300000000000
                                     WHEN 2 THEN 199000000000 END;",
        )?;
        // The missing manifest length must not yield a partial byte denominator.
        row.phase = storage::Phase::Verifying;
        v.transfer_counts = read(&row, Some(2))?;
        assert!(
            v.object_progress(&row, 36)
                .unwrap()
                .contains("25.0% 1/4 objects")
        );
        journal.execute(
            "UPDATE storage_objects SET bytes=1000000000 WHERE ordinal=3",
            [],
        )?;
        v.transfer_counts = read(&row, Some(2))?;
        let verified = v.object_progress(&row, 64).unwrap();
        assert!(
            verified.contains("30.0% 300.0GB/1.0TB  1/4 objects"),
            "{verified}"
        );
        row.phase = storage::Phase::Uploading;
        let uploaded = v.object_progress(&row, 64).unwrap();
        assert!(
            uploaded.contains("80.0% 800.0GB/1.0TB  2/4 objects"),
            "{uploaded}"
        );
        assert_eq!(v.object_progress(&row, 6).unwrap(), "80.0%");
        row.phase = storage::Phase::Verifying;
        v.transfer_counts = read(&row, None)?;
        assert!(
            v.object_progress(&row, 36)
                .unwrap()
                .contains("0.0% 0B/1.0TB")
        );
        row.phase = storage::Phase::Deleting;
        assert!(v.object_progress(&row, 36).unwrap().contains("0/4 objects"));
        Ok(())
    }

    #[test]
    fn storage_inventory_counts_once_and_keeps_earlier_diagnostic_runs() -> Result<()> {
        use crate::accounting::{Entry, Report};
        let (_dir, _db, reader) = sample()?;
        let mut v = View::read(&reader)?;
        assert!(v.allocation.is_none());
        assert!(v.storage_list(75).items.is_empty());
        let artifact = Uuid::new_v4();
        let earlier = Uuid::new_v4().to_string();
        let current = Uuid::new_v4().to_string();
        let entry = |kind: &str, id: &str, status: &str, bytes| Entry {
            epoch: Some(201),
            kind: kind.into(),
            id: id.into(),
            status: status.into(),
            bytes,
            files: 2,
            ..Default::default()
        };
        v.storage.push(StorageSummary {
            id: artifact,
            node: v.node.clone(),
            epoch: 201,
            kind: storage::Kind::Cache,
            phase: storage::Phase::Retained,
            creator: "cache".into(),
            bytes: 500,
            reason: "pinned".into(),
            age_secs: 75,
            consumers: vec![],
            measured_free: None,
            scratch_objects: None,
            controller_restore: false,
            scratch_set: None,
        });
        v.allocation = Some(Report {
            disk: None,
            started: v.at - 35,
            finished: v.at - 30,
            complete: true,
            bytes: 999,
            entries: vec![
                entry("artifact", &artifact.to_string(), "retained", 500),
                entry("diagnostic", &current, "active", 120),
                entry("diagnostic", &earlier, "drained", 350),
                entry("agent", "lane-201", "retained", 29),
            ],
        });
        let list = v.storage_list(100);
        assert_eq!(list.items.len(), 5);
        let summary = list.items[0].detail.join(" ");
        for part in [
            "999B allocated",
            "30s ago",
            "Idle agent scratch",
            "Diagnostic   470B",
            "Agent   29B",
        ] {
            assert!(summary.contains(part), "{part} in {summary}");
        }
        assert!(!summary.contains("stale"));
        for (i, id, status) in [
            (1, earlier.as_str(), "drained"),
            (2, current.as_str(), "active"),
            (3, "lane-201", "retained"),
        ] {
            let run = &list.items[i];
            assert!(run.rows[0].contains(status) && run.rows[0].contains(id));
            assert!(run.detail.join(" ").contains("2 files"));
        }
        assert_eq!(list.items[4].key, artifact.to_string());
        Ok(())
    }

    #[test]
    fn storage_inventory_marks_old_or_partial_reports_without_rendering_raw_labels() -> Result<()> {
        let (_dir, _db, reader) = sample()?;
        let mut v = View::read(&reader)?;
        v.allocation = Some(crate::accounting::Report {
            disk: None,
            started: v.at - 902,
            finished: v.at - 900,
            complete: false,
            bytes: 32,
            entries: ["agent", "diagnostic", "/PRIVATE"]
                .into_iter()
                .map(|kind| crate::accounting::Entry {
                    kind: kind.into(),
                    epoch: None,
                    id: "/PRIVATE/run".into(),
                    status: "PRIVATE\x1b[31m".into(),
                    bytes: 10,
                    files: 1,
                    ..Default::default()
                })
                .collect(),
        });
        assert!(!v.storage_list(100).items[0].rows[0].contains("stale"));
        v.at += 1;
        for width in [27, 48, 54, 75, 112] {
            let list = v.storage_list(width);
            assert_eq!(list.items.len(), 3);
            let summary = list.items[0].rows.join(" ");
            for part in ["partial", "stale", "15m 01s ago"] {
                assert!(summary.contains(part), "{summary}");
            }
            for item in list.items {
                assert!(item.rows.iter().all(|line| line.chars().count() <= width));
                for line in item.rows.iter().chain(&item.detail) {
                    assert!(!line.contains("PRIVATE") && !line.contains('\x1b'));
                }
            }
        }
        Ok(())
    }

    #[test]
    fn transfer_counts_follow_exact_set_and_distinguish_upload_from_readback() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        let mut v = View::read(&reader)?;
        let set = Uuid::new_v4();
        let id = Uuid::new_v4();
        let mut row = StorageSummary {
            id,
            node: v.node.clone(),
            epoch: 201,
            kind: storage::Kind::Cache,
            phase: storage::Phase::Uploading,
            creator: format!("offload-{id}"),
            bytes: 68_000_000_000,
            reason: "automatic".into(),
            age_secs: 18,
            consumers: vec![],
            measured_free: None,
            scratch_objects: None,
            controller_restore: false,
            scratch_set: Some(set),
        };
        for (i, verified) in [Some(1), Some(2), None, None].into_iter().enumerate() {
            db.conn.execute(
                "INSERT INTO storage_objects(set_id,ordinal,binding,etag,verified) VALUES(?,?,?,?,?)",
                rusqlite::params![set.to_string(),i,format!("PRIVATE-{i}"),(i<2).then_some("PRIVATE"),verified],
            )?;
        }
        let unknown = Uuid::new_v4();
        db.conn.execute("INSERT INTO storage_objects(set_id,ordinal,binding,etag,verified) VALUES(?,1,'other','PRIVATE',2)",[unknown.to_string()])?;
        v.transfer_counts = offload::counts(&reader.conn, std::slice::from_ref(&row), Some(2))?;
        let p = v.object_progress(&row, 36).unwrap();
        assert!(
            p.contains("2/4 objects") && p.contains("50.0%") && p.contains("━"),
            "{p}"
        );
        row.phase = storage::Phase::Verifying;
        let p = v.object_progress(&row, 36).unwrap();
        assert!(p.contains("1/4 objects") && p.contains("25.0%"), "{p}");
        row.phase = storage::Phase::Restoring;
        assert!(v.object_progress(&row, 36).is_none());
        row.phase = storage::Phase::Uploading;
        let mut second = StorageSummary {
            id: Uuid::new_v4(),
            node: v.node.clone(),
            epoch: 202,
            kind: storage::Kind::Archive,
            phase: storage::Phase::RemoteOnly,
            creator: "auto".into(),
            bytes: 16_000_000_000,
            reason: "waiting".into(),
            age_secs: 20,
            consumers: vec![],
            measured_free: None,
            scratch_objects: None,
            controller_restore: false,
            scratch_set: Some(unknown),
        };
        v.epochs[2].operation = Some(Uuid::new_v4());
        v.controller = Some(2);
        v.owners_checked = Some(v.at);
        // An automatic import can be fully proved already and absent from the waiting queue.
        v.epochs[1].inventory = "ready-pair".into();
        assert!(v.epochs[1].delivery_complete());
        v.storage.push(row);
        v.storage.push(second);
        for width in [42, 56, 57, 75, 89, 90, 120] {
            let list = v.lanes(width);
            for (group, state, kind, size) in [
                (Group::Transfer, "Uploading", "Cache", "68.0GB"),
                (Group::Remote, "Offloaded", "Archive", "16.0GB"),
            ] {
                let header = list.heading(group, width);
                let row = &list
                    .items
                    .iter()
                    .find(|item| item.group == group)
                    .unwrap()
                    .rows[0];
                assert_column(&header, row, "State", state);
                let timing = if width < 90 { "Age" } else { "Elapsed" };
                assert_column(&header, row, timing, timing);
                if width >= 57 {
                    assert_column(&header, row, "Artifact", kind);
                    assert_column(&header, row, "Size", size);
                }
            }
        }
        let list = v.lanes(75);
        assert!(
            list.heading(Group::Transfer, 75)
                .contains("Age / ETA / Progress")
        );
        assert!(
            list.heading(Group::Remote, 120)
                .contains("Elapsed / ETA / Progress")
        );
        assert_eq!(
            list.items.iter().map(|i| i.group).collect::<Vec<_>>(),
            [Group::Server, Group::Transfer, Group::Remote]
        );
        let mut browser = Browser::default();
        let rows = browser.compose(&v, 80, 24);
        let page = rows
            .iter()
            .map(ToString::to_string)
            .collect::<Vec<_>>()
            .join("\n");
        assert!(rows.iter().all(|line| line.width() <= 80), "{page}");
        for expected in [
            "Lanes · 1 active · On server",
            "R2 transfers",
            "Uploading",
            "2/4 objects",
            "Offloaded · R2",
            "Archive",
        ] {
            assert!(page.contains(expected), "{expected} in {page}");
        }
        assert!(!page.contains("PRIVATE"));
        browser.key(KeyCode::End, &reader)?;
        let end = browser.compose(&v, 68, 16);
        assert!(end.iter().any(|r| r.to_string().contains("▶ 202")));
        second = v.storage.pop().unwrap();
        second.phase = storage::Phase::Retained;
        second.scratch_set = None;
        v.routes = serde_json::json!({"at":v.at,"storage_mode":{"paused":false,"valid_until":v.at+600},"lane_policy":{"202":{"artifacts":{(second.id.to_string()):{"phase":"Retained","state":"offload_queued"}}}}});
        v.storage.push(second);
        assert!(
            v.lanes(75)
                .items
                .iter()
                .any(|i| i.rows[0].contains("Queued"))
        );
        v.at += 71;
        assert!(
            !v.lanes(75)
                .items
                .iter()
                .any(|i| i.rows[0].contains("Queued"))
        );
        assert!(
            v.lanes(75)
                .items
                .iter()
                .any(|i| i.rows[0].contains("Uploading"))
        );
        Ok(())
    }

    #[test]
    fn compact_repair_reason_is_independent_of_advice_and_generation_fenced() -> Result<()> {
        let (_dir, db, reader) = sample()?;
        held_imports(&db)?;
        let _online = engine::register(&db, false)?;
        let now = state::now();
        state::put(&db.conn, "recovery_generation", &db.generation)?;
        state::put(
            &db.conn,
            "recovery:201",
            &serde_json::json!({
                "stage":"Capacity","detail":"extra details on Enter","checked":now,"due":now+60,
                "budget":{"shortfall":planner::GIB+1},"summary":"an unconfirmed suggestion"
            }),
        )?;
        let v = View::read(&reader)?;
        for tab in [0, 3] {
            let mut browser = Browser::default();
            browser.switch(tab);
            let list = browser
                .compose(&v, 80, 24)
                .iter()
                .map(ToString::to_string)
                .collect::<Vec<_>>()
                .join("\n");
            assert!(list.contains("Free ≥2 GiB"), "{list}");
            assert!(!list.contains("extra details") && !list.contains("suggestion"));
            browser.key(KeyCode::Enter, &reader)?;
            let detail = browser
                .compose(&v, 80, 24)
                .iter()
                .map(ToString::to_string)
                .collect::<Vec<_>>()
                .join("\n");
            assert!(detail.contains("extra details") && detail.contains("suggestion"));
        }
        state::put(&db.conn, "recovery_generation", &(db.generation - 1))?;
        assert!(!text(&reader, false)?.contains("Free ≥2 GiB"));
        Ok(())
    }

    #[test]
    fn display_zone_respects_overrides_and_instant_specific_daylight_saving() {
        let eastern = display_zone(None, Some("Etc/UTC"));
        assert_eq!(eastern, chrono_tz::America::New_York);
        assert_eq!(display_zone(None, None), eastern);
        assert_eq!(
            display_zone(None, Some("Asia/Tokyo")),
            chrono_tz::Asia::Tokyo
        );
        assert_eq!(
            display_zone(Some("UTC"), Some("Asia/Tokyo")),
            chrono_tz::UTC
        );
        assert_eq!(
            display_zone(Some("America/Chicago"), Some("UTC")),
            chrono_tz::America::Chicago
        );
        assert_eq!(
            display_zone(Some(":/usr/share/zoneinfo/Europe/London"), None),
            chrono_tz::Europe::London
        );
        let wall = |rfc: &str| {
            DateTime::parse_from_rfc3339(rfc)
                .unwrap()
                .with_timezone(&eastern)
                .format("%-I:%M %p %Z")
                .to_string()
        };
        assert_eq!(wall("2026-03-08T06:59:00Z"), "1:59 AM EST");
        assert_eq!(wall("2026-03-08T07:00:00Z"), "3:00 AM EDT");
        assert_eq!(wall("2026-07-02T17:00:00Z"), "1:00 PM EDT");
    }

    #[test]
    fn year_boundary_and_elapsed_etas() {
        let ts = 1_767_225_600;
        assert_eq!(date(ts, ts - 370 * 86_400), timestamp(ts));
        assert_eq!(left(900, 910), "late 10s");
        assert_eq!(movement(10, Some(5)), "5s later");
        assert_eq!(meter(100., 8), "━━━━━━━━");
    }
}
