//! A read-only projection of one SQLite snapshot. No worker discovery, cloud
//! operations or scheduling run on redraw. Commands are requests to the owner.
use crate::{
    planner::{self, Forecast, Plan},
    state::{self, Epoch, Phase, State},
    storage::{self, StorageSummary},
};
use anyhow::{Context, Result, ensure};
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
use uuid::Uuid;

const AQUA: Color = Color::Rgb(87, 214, 205);
const OK: Color = Color::Rgb(151, 213, 127);
const GOLD: Color = Color::Rgb(246, 193, 103);
const CORAL: Color = Color::Rgb(249, 131, 123);
const MUTED: Color = Color::Rgb(148, 163, 184);
const ICE: Color = Color::Rgb(230, 238, 247);
const INK: Color = Color::Rgb(15, 23, 37);
const BAR: Color = Color::Rgb(28, 44, 65);
const FOCUS: Color = Color::Rgb(31, 64, 81);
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
            if c.is_ascii_graphic() || c == ' ' {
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
fn number(n: Option<u64>) -> String {
    n.map_or_else(|| "—".into(), |v| v.to_string())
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
        return format!("{}*", label(&o.phase));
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
fn healthy(e: &Epoch) -> Color {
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
        ICE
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
struct View {
    first: u64,
    last: u64,
    at: i64,
    node: String,
    mode: &'static str,
    epochs: Vec<Epoch>,
    forecasts: BTreeMap<u64, Forecast>,
    plan: Option<Plan>,
    storage: Vec<StorageSummary>,
    history: Vec<Revision>,
    landed: BTreeMap<u64, i64>,
    repairs: BTreeMap<u64, Repair>,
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
                let component = name.strip_prefix("gate:").unwrap_or("gcloud");
                if let Some(reason) = serde_json::from_str::<Option<String>>(&value)? {
                    gates.push(format!("Gate {}   {}", label(component), label(&reason)));
                }
            }
            if state::get::<bool>(&tx, "pressure")?.unwrap_or(false) {
                gates.push("Gate storage   Disk pressure has paused new starts".into());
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
        let mode = if state::get::<String>(&tx, "mode")?.as_deref() == Some("shadow") {
            if db.paused()? {
                "SHADOW · PAUSED"
            } else {
                "SHADOW"
            }
        } else if state::get::<bool>(&tx, "drain")?.unwrap_or(false) {
            "DRAINING"
        } else if db.paused()? {
            "PAUSED"
        } else {
            "RUNNING"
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
            epochs,
            plan,
            forecasts,
            storage,
            history,
            landed,
            repairs,
            gates,
            failures,
            pairs,
            missing,
            audits,
        })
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
            .filter(|e| admitted(e))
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
    fn holds(&self) -> impl Iterator<Item = &Epoch> {
        self.epochs.iter().filter(|e| {
            !admitted(e)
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
    fn verification(&self) -> String {
        let (prior, pending, disputed) = self.backlog();
        format!("{prior} prior verified   {pending} pending proof   {disputed} disputed")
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
    fn confidence(&self) -> String {
        self.plan.as_ref().map_or_else(
            || "No scheduling assumptions recorded".into(),
            |p| {
                format!(
                    "P10 {}    P90 {}    {}{}",
                    date(p.p10, self.at),
                    date(p.p90, self.at),
                    label(&p.bottleneck),
                    if p.conditional {
                        format!("  ·  Assumed release {}", date(p.assumed_release, self.at))
                    } else {
                        String::new()
                    }
                )
            },
        )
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
        self.forecast(e).map_or_else(|| "—".into(), |f| pct(f.pct))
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
    let mut out = format!(
        "{}\n{}\n{}\n{}\n{}\n{}\n",
        v.headline(),
        v.proofs(),
        v.verification(),
        v.range(),
        v.confidence(),
        v.resources()
    );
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
            clip(&phase(e), 17),
            v.progress(e),
            v.schedule(e)
        )?;
        if entire
            && (!ready(e) || e.held || (!e.prior_verified && !v.landed.contains_key(&e.epoch)))
            && let Some(f) = v.forecast(e)
        {
            writeln!(
                out,
                "       Lane {}    Epoch {}    Reserve {}    {}",
                f.lane,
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
            writeln!(out, "       {}", label(&e.reason))?;
        }
    }
    if !entire {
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
    for line in &v.gates {
        writeln!(out, "{line}")?;
    }
    for (id, reason) in &v.failures {
        writeln!(out, "Status {id}   {reason}")?;
    }
    Ok(out)
}

struct Item {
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
            "Epoch {}   {}   Attempt {}   {}   Phase age {}",
            e.epoch,
            phase(e),
            e.attempt,
            label(&e.profile),
            duration(self.at.saturating_sub(e.since))
        )];
        if let Some(o) = &e.owner {
            lines.push(format!(
                "{}   {}   PID {}   {}   CPU {}   {}",
                label(&o.host),
                label(&o.unit),
                o.pid,
                clip(&label(&o.iid), 12),
                label(&o.cpus),
                if o.matched { "matched" } else { "unconfirmed" }
            ));
        }
        let s = &e.sample;
        if s.at > 0 {
            lines.push(format!(
                "Slot {}/{}   {} tx   {} / {}   Sample {} old",
                number(s.slot),
                number(s.target),
                number(s.tx),
                s.bytes.map_or_else(|| "—".into(), size),
                s.total.map_or_else(|| "—".into(), size),
                duration(self.at.saturating_sub(s.at))
            ));
            lines.push(format!(
                "{} tx/s    {} slots/s    {}   Cache {}    Peak {}    Resident {}",
                rate(s.tps, 0),
                rate(s.sps, 2),
                throughput(s.bps),
                size(s.cache),
                size(s.peak),
                size(s.resident)
            ));
        }
        if let Some(f) = self.forecast(e).filter(|f| !f.stages.is_empty()) {
            lines.push(format!(
                "Lane {}   Phase {} ends {}    Epoch {} lands {}    Reserve {}",
                f.lane,
                pct(f.pct),
                date(f.phase_eta, self.at),
                pct(f.epoch_pct),
                date(f.eta, self.at),
                size(f.reserve)
            ));
            lines.push(format!("Assumption    {}", label(&f.assumption)));
            lines.push(format!(
                "Next   {}",
                f.stages
                    .iter()
                    .filter(|s| s.end > self.at)
                    .map(|s| format!(
                        "{} {}",
                        s.phase.name(),
                        duration(s.end.saturating_sub(s.start))
                    ))
                    .collect::<Vec<_>>()
                    .join("  ›  ")
            ));
        }
        let status = e
            .status
            .as_ref()
            .and_then(|s| s.get("sampled_at_utc"))
            .and_then(|s| s.as_str())
            .map_or_else(|| "—".into(), label);
        lines.push(format!(
            "R2   {}    New landing {}    Live sample {}",
            label(&e.inventory),
            if self.landed.contains_key(&e.epoch) {
                "accepted"
            } else {
                "none"
            },
            status
        ));
        lines.push(format!("Reason   {}", label(&e.reason)));
        if e.audit {
            lines.push("Prior playback audit accepted".into())
        }
        if let Some(why) = self.failures.get(&e.epoch) {
            lines.push(format!("Status {}   {why}", e.epoch));
        }
        lines.extend(self.gates.iter().cloned());
        lines
    }
    fn lanes(&self, width: usize) -> List {
        let mut items = vec![];
        for e in self.active() {
            let f = self.forecast(e);
            let lane = f.map_or_else(|| "—".to_owned(), |f| format!("{:02}", f.lane));
            let eta = f.map_or_else(|| "—".into(), |f| date(f.eta, self.at));
            let remaining = f.map_or_else(|| "—".into(), |f| left(f.eta, self.at));
            let phase_left = f.map_or_else(|| "—".into(), |f| left(f.phase_eta, self.at));
            let (tps, sps, speed) = current_rates(e, self.at);
            let p = self.progress(e);
            let host = self.host(e);
            let name = phase(e);
            let rows = if width >= 114 {
                vec![format!(
                    "{lane:>3}  {:<12} {:>5}  {:<15} {} {:>6} {:>7} {:>6} {:>9} {:>9}  {:<16} {:>8}",
                    clip(&host, 12),
                    e.epoch,
                    clip(&name, 15),
                    meter(f.map_or(0., |f| f.pct), 7),
                    p,
                    tps,
                    sps,
                    speed,
                    phase_left,
                    eta,
                    remaining
                )]
            } else if width >= 65 {
                vec![
                    format!(
                        "{lane:>3}  {:<12} {:>5}  {:<15} {:>6}  {:<16}  {remaining}",
                        clip(&host, 12),
                        e.epoch,
                        clip(&name, 15),
                        p,
                        eta
                    ),
                    format!(
                        "     {tps} tx/s    {sps} slots/s    {speed}    Step left {phase_left}"
                    ),
                ]
            } else {
                vec![
                    format!("{}  {:<13} {p:>6}  {remaining}", e.epoch, clip(&name, 13)),
                    format!("     {}   {eta}", clip(&host, 10)),
                ]
            };
            items.push(Item {
                rows,
                tint: if self.failures.contains_key(&e.epoch) {
                    CORAL
                } else {
                    healthy(e)
                },
                detail: self.details(e),
            });
        }
        for e in self.holds() {
            let reason = self
                .failures
                .get(&e.epoch)
                .map_or_else(|| label(&e.reason), |s| format!("Status   {s}"));
            let title = format!("Hold   {}   {}", e.epoch, e.phase.name());
            let rows = if width >= 114 {
                vec![format!("{title:<32} {reason}")]
            } else {
                vec![title, format!("   {reason}")]
            };
            items.push(Item {
                rows,
                tint: CORAL,
                detail: self.details(e),
            });
        }
        for gate in &self.gates {
            let rows = if width >= 114 {
                vec![gate.clone()]
            } else {
                let (name, reason) = gate.split_once("   ").unwrap_or((gate, ""));
                vec![name.to_owned(), format!("   {reason}")]
            };
            items.push(Item {
                rows,
                tint: CORAL,
                detail: vec![gate.clone()],
            });
        }
        let header = if width >= 114 {
            " Ln  Host         Epoch  Phase           Progress           TPS    S/s      Rate      Step  Epoch ETA UTC        Left"
        } else if width >= 65 {
            " Ln  Host         Epoch  Phase              Step  Epoch ETA UTC     Left"
        } else {
            "Epoch   Phase        Step    Left"
        };
        List {
            header: header.into(),
            items,
            empty: "No active lanes. Press 2 to inspect the entire plan.",
        }
    }
    fn schedule_list(&self, width: usize) -> List {
        let mut items = vec![];
        for e in self.all() {
            let f = self.forecast(e).filter(|_| !ready(e) || admitted(e));
            let lane = f.map_or_else(|| "—".into(), |f| format!("{:02}", f.lane));
            let p = f.map_or_else(
                || {
                    if self.landed.contains_key(&e.epoch) {
                        "100%".into()
                    } else {
                        "—".into()
                    }
                },
                |f| pct(f.epoch_pct),
            );
            let resource = f.map_or_else(|| "—".into(), |f| size(f.reserve));
            let host = clip(&self.host(e), 12);
            let line = format!(
                "{:>5}  {:<16} {:>6}   {}",
                e.epoch,
                clip(&phase(e), 16),
                p,
                self.schedule(e)
            );
            let rows = if width >= 102 {
                vec![format!("{lane:>3}  {host:<12} {line:<78}  {resource:>9}")]
            } else {
                vec![
                    format!(
                        "{:>4}  {:<13} {p:>6}   {host} #{lane}",
                        e.epoch,
                        clip(&phase(e), 13)
                    ),
                    format!("      {}", self.schedule(e)),
                ]
            };
            items.push(Item {
                rows,
                tint: healthy(e),
                detail: self.details(e),
            });
        }
        List{header:if width>=102 {" Ln  Host         Epoch  State             Epoch   Start UTC      → Finish UTC     Left                 Reserve"} else {"Epoch  State           Epoch    Placement"}.into(),items,empty:"Awaiting the first plan."}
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
                    ICE
                };
                Item { rows, tint, detail }
            })
            .collect();
        List{header:"Epoch  Kind       Copy              Bytes       Age   Owner            Release gate".into(),items,empty:"No registered artifacts on this node."}
    }
    fn repair_list(&self) -> List {
        let mut items = vec![];
        for e in self.epochs.iter().filter(|e| {
            e.held
                || matches!(
                    e.phase,
                    Phase::Repair | Phase::Attention | Phase::ValidateFix
                )
                || self.repairs.contains_key(&e.epoch)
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
            let rows = vec![format!(
                "{:>5}  {:<16} {:>5}  {:>5}  {:>5}  {:<16}  {}",
                e.epoch,
                clip(&phase(e), 16),
                e.attempt,
                status.map_or(0, |s| s.count),
                status.map_or(0, |s| s.pending),
                retry,
                label(&e.reason)
            )];
            items.push(Item {
                rows,
                tint: healthy(e),
                detail,
            });
        }
        List {
            header: "Epoch  State              Try  Calls   Open  Retry UTC         Reason".into(),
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
            Item{rows,tint:if r.previous.is_some_and(|p|p<r.eta){GOLD}else{ICE},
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
                "│".fg(ICE),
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
    notice: Option<String>,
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
    }
    fn compose(&mut self, v: &View, w: usize, h: usize) -> Vec<Row> {
        let mut rows = Vec::new();
        if h == 0 || w == 0 {
            return rows;
        }
        let wide = w >= 94;
        let medium = w >= 68;
        let title = v.headline();
        if title.chars().count() + 2 <= w {
            let mut heading = vec![];
            if wide && title.chars().count() + 16 <= w {
                heading.push(" JETSTREAMER ".fg(INK).bg(AQUA).bold());
            }
            heading.push(format!("  {title}").fg(ICE).bold());
            rows.push(Line::from(heading).bg(BAR));
            rows.push(Line::from(format!("  {}", v.proofs())).fg(OK));
        } else {
            let inventory = format!(
                "{}/{} ready pairs   {} missing",
                v.pairs,
                v.epochs.len(),
                v.missing
            );
            if inventory.len() <= w {
                rows.push(Line::from(inventory).fg(ICE).bold().bg(BAR));
            } else {
                rows.push(
                    Line::from(format!("{}/{} ready", v.pairs, v.epochs.len()))
                        .fg(ICE)
                        .bold()
                        .bg(BAR),
                );
                rows.push(Line::from(format!("{} missing", v.missing)).fg(ICE));
            }
            rows.push(
                Line::from(format!(
                    "{}–{}   {}{}",
                    v.first,
                    v.last,
                    v.mode,
                    v.unresolved()
                ))
                .fg(MUTED),
            );
            let proofs = format!(
                "{} prior audits   {} new landings",
                v.audits,
                v.landed.len()
            );
            if proofs.len() <= w {
                rows.push(Line::from(proofs).fg(OK));
            } else {
                rows.push(Line::from(format!("{} prior audits", v.audits)).fg(OK));
                rows.push(Line::from(format!("{} new landings", v.landed.len())).fg(OK));
            }
        }
        if h >= 16 {
            let (prior, pending, disputed) = v.backlog();
            let proof = if medium {
                v.verification()
            } else {
                format!("{prior} verified  {pending} pending  {disputed} held")
            };
            rows.push(Line::from(format!("  {proof}")).fg(if disputed > 0 { CORAL } else { GOLD }));
        }
        if wide || v.plan.is_none() || v.remaining() == 0 {
            rows.push(Line::from(format!("  {}", v.range())).fg(ICE).bold());
            if h >= 10 {
                rows.push(Line::from(format!("  {}", v.confidence())).fg(MUTED));
            }
        } else if let Some(p) = &v.plan {
            rows.push(
                Line::from(format!(
                    "  Finish {} UTC  {}",
                    utc(p.eta),
                    left(p.eta, v.at)
                ))
                .fg(ICE)
                .bold(),
            );
            rows.push(
                Line::from(format!(
                    "  Plan {}  {}{}",
                    p.id,
                    movement(p.eta, p.previous),
                    if p.conditional { "  Conditional" } else { "" }
                ))
                .fg(GOLD),
            );
            if h >= 15 {
                rows.push(
                    Line::from(format!(
                        "  P10 {}  P90 {}",
                        date(p.p10, v.at),
                        date(p.p90, v.at)
                    ))
                    .fg(MUTED),
                );
                rows.push(Line::from(format!("  {}", label(&p.bottleneck))).fg(MUTED));
            }
        }
        if h >= 23 && matches!(self.tab, 0 | 4) && !self.detail {
            rows.extend(v.chart(w));
        }
        if h >= 16 && self.tab != 4 {
            rows.push(Line::from(format!("  {}", v.resources())).fg(AQUA));
        }
        if h >= 16 && (!v.gates.is_empty() || !v.failures.is_empty()) {
            rows.push(
                Line::from(format!(
                    "  {} gates   {} status errors · 1 to inspect",
                    v.gates.len(),
                    v.failures.len()
                ))
                .fg(CORAL),
            );
        }
        let mut tabs = vec![Span::raw(" ")];
        for (i, name) in TABS.iter().enumerate() {
            let name = if medium || self.tab == i { *name } else { "" };
            let tag = format!(" {} {name} ", i + 1);
            tabs.push(if i == self.tab {
                tag.bg(AQUA).fg(INK).bold()
            } else {
                tag.fg(MUTED)
            });
        }
        rows.push(Line::from(tabs).bg(BAR));
        let list = match self.tab {
            1 => v.schedule_list(w.saturating_sub(3)),
            2 => v.storage_list(w),
            3 => v.repair_list(),
            4 => v.revisions(w),
            _ => v.lanes(w.saturating_sub(3)),
        };
        self.index = self.index.min(list.items.len().saturating_sub(1));
        let detail = self.detail && !list.items.is_empty();
        let notice = self.notice.take();
        let reserve = 1 + usize::from(notice.is_some());
        if detail {
            let item = &list.items[self.index];
            rows.push(
                Line::from(format!(
                    "  {}   Item {}/{}",
                    TABS[self.tab],
                    self.index + 1,
                    list.items.len()
                ))
                .fg(AQUA),
            );
            let mut body = vec![];
            let width = w.saturating_sub(5).max(1);
            for (i, paragraph) in item.detail.iter().enumerate() {
                let letters = paragraph.chars().collect::<Vec<_>>();
                for (j, chunk) in letters.chunks(width).enumerate() {
                    let t = chunk.iter().collect::<String>();
                    let s = format!("{}{}", if j == 0 { "  " } else { "    " }, t);
                    body.push(if i == 0 {
                        Line::from(s).fg(item.tint).bold()
                    } else {
                        Line::from(s).fg(ICE)
                    });
                }
            }
            self.page = h.saturating_sub(rows.len() + reserve).max(1);
            self.scroll = self.scroll.min(body.len().saturating_sub(self.page));
            rows.extend(body.into_iter().skip(self.scroll).take(self.page));
        } else {
            rows.push(Line::from(format!("   {}", list.header)).fg(MUTED));
            if list.items.is_empty() {
                rows.push(Line::from(format!("   {}", list.empty)).fg(GOLD));
            }
            let lines_per = list.items.first().map_or(1, |i| i.rows.len());
            self.page = (h.saturating_sub(rows.len() + reserve) / lines_per).max(1);
            self.scroll = self
                .scroll
                .min(self.index)
                .max((self.index + 1).saturating_sub(self.page));
            for (index, item) in list
                .items
                .iter()
                .enumerate()
                .skip(self.scroll)
                .take(self.page)
            {
                for (i, line) in item.rows.iter().enumerate() {
                    let selected = index == self.index;
                    let marker = if selected && i == 0 { " › " } else { "   " };
                    rows.push(
                        Line::from(vec![
                            marker.fg(AQUA).bold(),
                            line.clone().fg(if i == 0 { item.tint } else { MUTED }),
                        ])
                        .bg(if selected { FOCUS } else { INK }),
                    );
                }
            }
        }
        if h > reserve {
            rows.truncate(h - reserve);
            rows.resize(h - reserve, Line::default());
        }
        if let Some(note) = notice {
            rows.push(Line::from(format!("  {note}")).fg(GOLD))
        }
        let mode = if detail { "Esc back" } else { "Enter inspect" };
        let idx = if list.items.is_empty() {
            0
        } else {
            self.index + 1
        };
        let footer = if w >= 89 {
            format!(
                " {idx}/{}   ↑↓ move   {mode}   p pause   d drain   r resume   f replan   q detach",
                list.items.len()
            )
        } else if medium {
            format!(" {mode}   p pause  d drain  r resume  f replan  q quit")
        } else {
            format!(" {idx}/{}  ↑↓  {mode}  q quit", list.items.len())
        };
        rows.push(Line::from(footer).fg(ICE).bg(BAR));
        rows
    }
    fn draw(&mut self, frame: &mut Frame<'_>, view: &View) {
        let area = frame.area();
        frame.render_widget(Paragraph::new("").style(Style::new().bg(INK)), area);
        let rows = self.compose(view, area.width as usize, area.height as usize);
        for (i, line) in rows.into_iter().take(area.height as usize).enumerate() {
            frame.render_widget(
                Paragraph::new(line),
                Rect::new(area.x, area.y + i as u16, area.width, 1),
            );
        }
    }
    fn key(&mut self, key: KeyCode, db: &State) -> Result<bool> {
        let cursor = if self.detail {
            &mut self.scroll
        } else {
            &mut self.index
        };
        match key {
            KeyCode::Char('q') => return Ok(false),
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
                let action = match c {
                    'p' => "pause",
                    'd' => "drain",
                    'r' => "resume",
                    _ => "replan",
                };
                request(db, action)?;
                self.notice = Some(format!("Requested {action}. Waiting for the owner."));
            }
            _ => {}
        }
        Ok(true)
    }
}

fn request(db: &State, action: &str) -> Result<()> {
    ensure!(
        matches!(action, "pause" | "drain" | "resume" | "replan"),
        "unsupported request"
    );
    let generation =
        state::get::<i64>(&db.conn, "generation")?.context("owner generation not recorded")?;
    ensure!(generation > 0, "invalid owner generation");
    let request = serde_json::json!({"action":action,"generation":generation});
    state::publish(
        &db.dir.join(format!("request-{}.json", Uuid::new_v4())),
        &serde_json::to_vec(&request)?,
    )
}
struct RestoreTerminal;
impl Drop for RestoreTerminal {
    fn drop(&mut self) {
        let _ = terminal::disable_raw_mode();
        let _ = execute!(io::stdout(), LeaveAlternateScreen, crossterm::cursor::Show);
    }
}

pub fn run(db: &State, stop: &AtomicBool) -> Result<()> {
    if !io::stdout().is_terminal() || !io::stdin().is_terminal() {
        print!("{}", text(db, false)?);
        return Ok(());
    }
    terminal::enable_raw_mode()?;
    let _guard = RestoreTerminal;
    execute!(io::stdout(), EnterAlternateScreen)?;
    let mut terminal = Terminal::new(CrosstermBackend::new(io::stdout()))?;
    let mut browser = Browser::default();
    let mut version = -1;
    let mut view = View::read(db)?;
    while !stop.load(Ordering::Relaxed) {
        let current = db
            .conn
            .pragma_query_value(None, "data_version", |r| r.get::<_, i64>(0))?;
        if version != current {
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
                    browser.notice =
                        Some("Control request failed. Check the private state directory.".into())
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
        let fresh = r.generation + 1;
        state::put(&owner.conn, "generation", &fresh)?;
        for c in ['p', 'd', 'r', 'f'] {
            b.key(KeyCode::Char(c), &r)?;
        }
        assert!(request(&r, "delete").is_err());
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
    fn year_boundary_and_elapsed_etas() {
        assert!(date(1_767_225_600, 1_767_225_599).starts_with("2026-01-01"));
        assert_eq!(left(900, 910), "late 10s");
        assert_eq!(movement(10, Some(5)), "5s later");
        assert_eq!(meter(100., 8), "━━━━━━━━");
    }
}
