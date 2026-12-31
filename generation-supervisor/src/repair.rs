//! One durable conversation per campaign/epoch. The provider gets typed evidence
//! and explicitly enrolled Git blobs. Its only possible output is advice and one
//! proposed source diff. No CLI, tool or campaign access is delegated.
//!
//! Start with `Config::default()`. To enroll a provider, set enabled, repository
//! and the full reviewed Git revision. Supply OPENAI_API_KEY to the controller
//! only. The fixed provider must report the exact model before every turn.
//! Empty allowed_files disables model calls. To test changes, also enroll
//! specific files from [EDITABLE] and a dedicated read-only sandbox image.
//! See [Config::sandbox_root]. A patch always stops for [review]. The operator
//! integrates and qualifies a new release separately. Review, replacement of
//! the qualified config and Attention -> Reconcile are one parent transaction.
//! Export the patch via the repair_patch evidence row named in [Outcome::patch].
//! Preserve the private SQLite backups off-host, including tickets and turns.
use crate::state::{self, Campaign, Epoch, Phase, State, now, sha};
use anyhow::{Context, Result, ensure};
use rusqlite::{Connection, OptionalExtension, params};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::PathBuf,
    sync::{Mutex, OnceLock},
    thread::{self, JoinHandle},
};
use uuid::Uuid;

mod handback;
pub(crate) use handback::proof::{proof_disposition, proof_incident, proof_restart};
pub(crate) use handback::{
    diagnostic_source, dispatch_scope, operator_delivery, operator_restart, spent_delivery,
    spent_worker,
};
mod incident;
mod marker;
mod replay_site;
pub(crate) use marker::{ReplayMark, replay_mark};
pub(crate) use replay_site::execution_site;
pub(crate) mod provider;
#[cfg(test)]
pub(crate) use handback::tests::{approve_delivery_for_test, approve_replay_for_test};
pub(crate) use handback::{
    RETRY, accept_retry, check_retry_dispatch, clear_retry_dispatch, pending_retry, replay_restart,
    request_retry, retry_basis,
};
pub(crate) use incident::{lane_incident, lane_selection, replay_incident};
pub(crate) mod resources;
mod sandbox;
pub use resources::{ResourceRequest, resource_request};
#[cfg(test)]
mod tests;

/// The spelling must also match the authenticated model and response IDs.
/// Never translate an unavailable production deployment to a different model.
pub const MODEL: &str = "gpt-astra-ultra";
pub const EDITABLE: &[&str] = &[
    "jetstreamer-node/src/segment_progress.rs",
    "jetstreamer-node/src/slot_presence.rs",
    "jetstreamer-firehose/src/entry.rs",
    "jetstreamer-firehose/src/epoch.rs",
    "jetstreamer-firehose/src/transaction.rs",
    "jetstreamer-firehose/src/transaction_status_meta.rs",
    "jetstreamer-plugin/src/metrics.rs",
];

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct Config {
    pub enabled: bool,
    pub model: String,
    pub repository: PathBuf,
    pub revision: String,
    pub allowed_files: Vec<String>,
    /// Dedicated, root-owned, immutable offline tools image. Include /usr/bin
    /// (cargo, rustc, linker), libraries, vendored dependencies and /cargo
    /// (no credentials). Include empty /src, /proc, /dev, /tmp mountpoints.
    /// Never use the host root, a login home or ambient Cargo home.
    pub sandbox_root: PathBuf,
    pub concurrency: usize,
    pub max_failures: u32,
    pub timeout_secs: u64,
}
impl Default for Config {
    fn default() -> Self {
        Self {
            enabled: false,
            model: MODEL.into(),
            repository: PathBuf::new(),
            revision: String::new(),
            allowed_files: vec![],
            sandbox_root: PathBuf::new(),
            concurrency: 1,
            max_failures: 3,
            timeout_secs: 300,
        }
    }
}
pub(crate) fn digest(s: &str, n: usize) -> bool {
    s.len() == n
        && s.bytes()
            .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
}
impl Config {
    /// Called while loading the execution release. The exact Git revision is
    /// also used for every turn, independently of changes to the working tree.
    pub fn verify_rules(&self, expected: &str) -> Result<()> {
        if self.enabled {
            self.validate()?;
            ensure!(
                digest(expected, 64)
                    && sha(sandbox::blob(self, ".codex/skills/horizon-r2/SKILL.md")?) == expected,
                "enrolled repair revision and released archive rules differ"
            );
        }
        Ok(())
    }

    pub fn validate(&self) -> Result<()> {
        ensure!(self.model == MODEL, "repair model must be {MODEL}");
        ensure!(
            (1..=8).contains(&self.concurrency)
                && (1..=12).contains(&self.max_failures)
                && (5..=1800).contains(&self.timeout_secs),
            "invalid repair limits"
        );
        ensure!(
            self.allowed_files
                .iter()
                .all(|x| EDITABLE.contains(&x.as_str()))
                && self.allowed_files.iter().collect::<BTreeSet<_>>().len()
                    == self.allowed_files.len(),
            "select distinct approved Rust source files"
        );
        if self.enabled {
            ensure!(
                self.repository.is_absolute()
                    && self.repository.parent().is_some()
                    && digest(&self.revision, 40),
                "enroll an absolute repository and exact revision for repair"
            );
            if !self.allowed_files.is_empty() {
                ensure!(
                    self.sandbox_root.is_absolute()
                        && self.sandbox_root.parent().is_some()
                        && !self.repository.starts_with(&self.sandbox_root)
                        && !self.sandbox_root.starts_with(&self.repository),
                    "enroll a distinct offline repair sandbox image"
                );
            }
        }
        Ok(())
    }
}
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct Outcome {
    pub epoch: u64,
    pub ticket: String,
    pub attempt: u64,
    pub diagnosis: String,
    pub retry_from: Phase,
    pub reason: String,
    /// Digest of a repair_patch evidence row, which includes the full diff and its raw SHA.
    pub patch: Option<String>,
    /// Digest of a repair_tests evidence row.
    pub proof: Option<String>,
    pub retry: bool,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
struct Ticket {
    session: String,
    id: String,
    epoch: u64,
    attempt: u64,
    failed_phase: Phase,
    incident: String,
    class: String,
    reason_sha: String,
    evidence: String,
    created: i64,
}

/// Parse only the node's final stderr diagnostic, never an internal Firehose
/// retry. The caller must provide the whole stream, including the final newline,
/// only after a normal exit(1) from the enrolled replay executable. This check
/// alone never authorizes a retry. Preserve the old attempt and wait for drain.
pub fn transient_replay(stderr: &[u8]) -> bool {
    replay_source_epoch(stderr).is_some()
}

/// A singleton may warm up from the preceding epoch. No other CAR is in scope.
pub fn transient_replay_for(epoch: u64, stderr: &[u8]) -> bool {
    crate::replay::runtime(epoch).is_ok()
        && replay_source_epoch(stderr).is_some_and(|n| n == epoch || n + 1 == epoch)
}

fn replay_source_epoch(stderr: &[u8]) -> Option<u64> {
    if !(1..=65536).contains(&stderr.len()) {
        return None;
    }
    let all = std::str::from_utf8(stderr).ok()?.strip_suffix('\n')?;
    if all
        .chars()
        .any(|c| c.is_control() && c != '\n' && c != '\t')
    {
        return None;
    }
    let (before, last) = all.rsplit_once('\n').unwrap_or(("", all));
    let line = last.strip_prefix("error: ")?;
    let prior = before.to_ascii_lowercase();
    if [
        "error:",
        " error ",
        "mismatch",
        "panic",
        "permission denied",
        "unauthorized",
        "forbidden",
        "corrupt",
        "out of memory",
        "no space",
        "killed",
        "aborted",
        "guard stopped",
        "verification failed",
        "invalid ",
        "shutdown requested",
    ]
    .iter()
    .any(|s| prior.contains(s))
    {
        return None;
    }
    // jetstreamer-node::fetch_url_range emits this message only after a
    // non-success HTTP response. Require the standard reason and exact URL.
    let epoch = if let Some(rest) = line.strip_prefix("unexpected HTTP status ") {
        let (status, car) = rest.split_once(" fetching https://files.old-faithful.net/")?;
        if !matches!(
            status,
            "429 Too Many Requests"
                | "500 Internal Server Error"
                | "502 Bad Gateway"
                | "503 Service Unavailable"
                | "504 Gateway Timeout"
        ) {
            return None;
        }
        let n = car.split_once('/')?.0.parse::<u64>().ok()?;
        if car != format!("{n}/epoch-{n}.car") {
            return None;
        }
        n
    } else {
        let (slot, op) = line
            .strip_prefix("firehose error at slot ")?
            .split_once(": Timeout while waiting for operation: ")?;
        let n = slot.parse::<u64>().ok()?;
        if slot != n.to_string()
            || !matches!(
                op,
                "fetch_epoch_stream" | "read_raw_header" | "seek_to_slot" | "read_until_block"
            )
        {
            return None;
        }
        n / 432_000
    };
    (200..=300).contains(&epoch).then_some(epoch)
}

// Only these diagnostics leave the controller. Raw commands, arbitrary logs,
// URLs, environment values, paths and exception text never enter a turn.
fn category(message: &str) -> &'static str {
    let s = message.to_ascii_lowercase();
    let has = |terms: &[&str]| terms.iter().any(|term| s.contains(term));
    if has(&["conflict", "replace", "diverg", "canonical archive"]) {
        "conflict"
    } else if has(&[
        "denied",
        "permission",
        "credential",
        "sign-in",
        "unauthorized",
        "forbidden",
        "login required",
        "not signed in",
        "unauthenticated",
    ]) {
        "access"
    } else if has(&[
        "checksum",
        "digest",
        "mismatch",
        "crc32",
        "corrupt",
        "invalid hash",
    ]) {
        "integrity"
    } else if has(&[
        "out of memory",
        "oom",
        "insufficient",
        "no space",
        "capacity",
        "disk overrun",
        "budget exceeded",
        "disk quota exceeded",
        "memory limit exceeded",
        "cannot allocate memory",
    ]) {
        "capacity"
    } else if s == "gcs temporary transport failure: retry the same generation with bounded backoff"
        || matches!(
            s.as_str(),
            "transport_timeout" | "connection_reset" | "rate_limited" | "temporary_transport"
        )
    {
        "transport"
    } else if has(&["snapshot", "bank", "generation changed"]) {
        "input"
    } else if has(&[
        "timeout",
        "timed out",
        "connection reset",
        "unavailable",
        "review",
        "qualification",
        "hold",
        "guard",
    ]) {
        "review"
    } else if s == "warm up failed: warm up engine returned some(101), outputs retained"
        || has(&[
            "panicked at",
            "assertion failed",
            "index out of bounds",
            "invariant violated",
            "replay bug",
            "reader bug",
            "code defect",
            "replay panic",
            "reader panic",
            "worker panic",
            "plugin panic",
        ])
    {
        "code"
    } else if has(&["index"]) {
        "input"
    } else if has(&["plugin", "reader", "playback", "poh"]) {
        "reader"
    } else if has(&["replay", "worker", "runtime"]) {
        "replay"
    } else {
        "unknown"
    }
}

fn journal(c: &Connection, t: &Ticket, role: &str, body: &Value) -> Result<()> {
    c.execute(
        "INSERT INTO turns(epoch,ticket,role,message) VALUES(?,?,?,?)",
        params![t.epoch, t.id, role, serde_json::to_string(body)?],
    )?;
    Ok(())
}
fn lookup(c: &Connection, id: &str) -> Result<Ticket> {
    let raw: String = c.query_row("SELECT request FROM tickets WHERE id=?", [id], |r| r.get(0))?;
    let t: Ticket = serde_json::from_str(&raw)?;
    ensure!(t.id == id, "mismatched repair ticket");
    Ok(t)
}
fn loaded(c: &Connection, e: u64) -> Result<Epoch> {
    let data: String = c.query_row("SELECT data FROM epochs WHERE epoch=?", [e], |r| r.get(0))?;
    Ok(serde_json::from_str(&data)?)
}

/// Keep the exact prior action IDs, status and fingerprints without exporting
/// command lines, environment, output payloads or untrusted stderr.
fn diagnostics(c: &Connection, e: &Epoch, reason: &str) -> Result<Value> {
    let mut stmt = c.prepare(
        "SELECT id, json_extract(result,'$.exit'), json_extract(result,'$.safe'),
                json_extract(result,'$.spec_sha256'), started
         FROM effects WHERE epoch=? AND kind!='diagnostic' AND json_extract(spec,'$.attempt')=?
         AND result IS NOT NULL ORDER BY rowid DESC LIMIT 8",
    )?;
    let mut actions = Vec::new();
    for row in stmt.query_map(params![e.epoch, e.attempt], |r| {
        Ok((
            r.get::<_, String>(0)?,
            r.get::<_, Option<i32>>(1)?,
            r.get::<_, Option<bool>>(2)?,
            r.get::<_, Option<String>>(3)?,
            r.get::<_, i64>(4)?,
        ))
    })? {
        let (id, exit, safe, spec, started) = row?;
        actions.push(
            json!({"id":Uuid::parse_str(&id)?,"exit":exit,"guard_safe":safe,
            "spec_sha":spec.filter(|h|digest(h,64)),"started":started}),
        );
    }
    let text = reason.to_ascii_lowercase();
    let signals: Vec<_> = [
        "sign-in required",
        "billing denied",
        "listing denied",
        "read denied",
        "temporary transport",
        "generation changed",
        "snapshot",
        "bootstrap",
        "genesis",
        "slot",
        "checkpoint",
        "terminal",
        "timeout",
        "timed out",
        "connection reset",
        "publication receipt",
        "mapping",
        "guard",
        "budget",
        "mismatch",
        "out of memory",
        "archive",
        "checksum",
        "readback",
        "playback",
        "permission denied",
        "invalid",
        "missing",
        "unsupported",
        "not found",
        "insufficient",
        "refused",
        "ambiguous",
        "conflict",
    ]
    .into_iter()
    .filter(|term| text.contains(term))
    .collect();
    Ok(json!({"actions":actions,"signals":signals}))
}

/// Called after the parent has drained the failed operation. Correlation is
/// deliberately independent of epoch for common login/transport incidents.
pub fn issue(c: &Connection, e: &Epoch, failed_phase: Phase, reason: &str) -> Result<String> {
    ensure!(
        !c.is_autocommit() && e.phase == Phase::Repair && e.operation.is_none(),
        "issue repair with failure transition"
    );
    let campaign = state::get::<Campaign>(c, "campaign")?.context("missing campaign")?;
    ensure!(
        (campaign.first..=campaign.last).contains(&e.epoch),
        "outside enrolled range"
    );
    let class = category(reason);
    let reason_sha = sha(reason);
    let incident = if matches!(class, "access" | "transport") {
        sha(format!("{}:{class}", campaign.id))
    } else {
        sha(format!(
            "{}:{}:{failed_phase:?}:{class}:{reason_sha}",
            campaign.id, e.epoch
        ))
    };
    let pending: Option<String> = c
        .query_row(
            "SELECT id FROM tickets WHERE epoch=? AND result IS NULL ORDER BY rowid LIMIT 1",
            [e.epoch],
            |r| r.get(0),
        )
        .optional()?;
    let evidence = state::evidence(
        c,
        e.epoch,
        "repair_failure",
        &json!({
            "campaign":campaign.id, "epoch":e.epoch,"attempt":e.attempt,"phase":failed_phase,"class":class,
            "reason_sha":reason_sha,"diagnostics":diagnostics(c,e,reason)?,
            "sample":e.sample,"artifacts":e.artifacts,
            "archive_bytes":e.archive_bytes,"snapshot_bytes":e.snapshot_bytes
        }),
    )?;
    if let Some(id) = pending {
        let t = lookup(c, &id)?;
        ensure!(t.attempt == e.attempt, "previous repair still pending");
        if t.evidence != evidence {
            journal(
                c,
                &t,
                "evidence",
                &json!({"class":class,"phase":failed_phase,"evidence":evidence}),
            )?;
        }
        return Ok(id);
    }
    let id = format!("E{}-A{}-{}", e.epoch, e.attempt, Uuid::new_v4());
    let t = Ticket {
        session: format!("{}:{}", campaign.id, e.epoch),
        id: id.clone(),
        epoch: e.epoch,
        attempt: e.attempt,
        failed_phase,
        incident,
        class: class.into(),
        reason_sha,
        evidence,
        created: now(),
    };
    c.execute(
        "INSERT INTO tickets(id,epoch,incident,request) VALUES(?,?,?,?)",
        params![t.id, t.epoch, t.incident, serde_json::to_string(&t)?],
    )?;
    journal(c, &t, "failure", &serde_json::to_value(&t)?)?;
    resources::failed_action(c, &t, e)?;
    state::event(
        c,
        Some(t.epoch),
        "repair_queued",
        &json!({"ticket":id,"incident":t.incident,"class":class}),
    )?;
    Ok(id)
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
struct Queue {
    sent: u32,
    due: i64,
    running: Option<i64>,
    blocker: String,
    config: String,
    evidence_seq: i64,
    ready: Option<Outcome>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    handback: Option<handback::Grant>,
}
fn key(id: &str) -> String {
    format!("repair:{id}")
}
fn queue(c: &Connection, id: &str) -> Result<Queue> {
    Ok(state::get(c, &key(id))?.unwrap_or_default())
}
fn evidence_seq(c: &Connection, id: &str) -> Result<i64> {
    Ok(c.query_row(
        "SELECT COALESCE(MAX(seq),0) FROM turns WHERE ticket=? AND role='evidence'",
        [id],
        |r| r.get(0),
    )?)
}
fn incident_count(c: &Connection, t: &Ticket) -> Result<u32> {
    Ok(c.query_row(
        "SELECT COUNT(*) FROM tickets WHERE epoch=? AND incident=?",
        params![t.epoch, t.incident],
        |r| r.get(0),
    )?)
}
pub(crate) fn within_budget(c: &Connection, ticket: &str, limit: u32) -> Result<bool> {
    Ok(incident_count(c, &lookup(c, ticket)?)? <= limit)
}
fn pending(c: &Connection, t: &Ticket) -> Result<bool> {
    let e = loaded(c, t.epoch)?;
    Ok(e.attempt == t.attempt
        && e.phase == Phase::Repair
        && e.operation.is_none()
        && e.owner.is_none()
        && !e.held
        && !e.imported
        && c.query_row(
            "SELECT EXISTS(SELECT 1 FROM tickets WHERE id=? AND epoch=? AND result IS NULL)",
            params![t.id, t.epoch],
            |r| r.get::<_, bool>(0),
        )?)
}
fn escalation(t: &Ticket, reason: &str) -> Outcome {
    Outcome {
        epoch: t.epoch,
        ticket: t.id.clone(),
        attempt: t.attempt,
        diagnosis: "review".into(),
        retry_from: Phase::Reconcile,
        reason: reason.into(),
        patch: None,
        proof: None,
        retry: false,
    }
}

// The legacy broker can only retire stale work while the epoch is in
// Repair. Never strand its durable result behind a delivery reservation.
pub(crate) fn diagnostic_queue_idle(c: &Connection, ticket: &str) -> Result<bool> {
    let q = queue(c, ticket)?;
    Ok(q.running.is_none() && q.ready.is_none() && q.handback.is_none())
}

/// Close just the replay ticket whose verified replacement is moving to
/// delivery. It confers no permission to run another replay or mark it landed.
pub(crate) fn accept_diagnostic_output(
    c: &Connection,
    e: &Epoch,
    ticket: &str,
    pin: &str,
) -> Result<()> {
    let t = lookup(c, ticket)?;
    let q = queue(c, ticket)?;
    ensure!(
        !c.is_autocommit()
            && e.phase == Phase::ValidateFix
            && e.epoch == t.epoch
            && e.attempt == t.attempt
            && matches!(t.failed_phase, Phase::Warmup | Phase::Generate)
            && !e.held
            && !e.imported
            && e.operation.is_none()
            && e.owner.is_none()
            && !crate::recovery::lane::turn_active(c, ticket)?
            && e.landed.is_none()
            && q.running.is_none()
            && q.ready.is_none()
            && q.handback.is_none()
            && digest(pin, 64)
            && state::get::<String>(c, &format!("diagnostic_adopted:{}", e.epoch))?.as_deref()
                == Some(pin)
            && e == &loaded(c, e.epoch)?,
        "diagnostic transfer requires an idle replay ticket"
    );
    let mut out = escalation(
        &t,
        &format!("Diagnostic archive {pin} accepted for delivery checks"),
    );
    out.diagnosis = "diagnostic_archive".into();
    ensure!(
        c.execute(
            "UPDATE tickets SET result=? WHERE id=? AND epoch=? AND result IS NULL",
            params![serde_json::to_string(&out)?, ticket, e.epoch]
        )? == 1,
        "repair ticket changed"
    );
    journal(c, &t, "parent", &serde_json::to_value(&out)?)?;
    state::event(c, Some(e.epoch), "repair_result", &out)
}

// This is an operator supersession, never a provider verdict, patch approval
// or reusable lane_retry grant. Preserve the original request and its turns.
pub(crate) fn supersede_diagnostic(
    c: &Connection,
    e: &Epoch,
    ticket: &str,
    approval: &str,
) -> Result<()> {
    let t = lookup(c, ticket)?;
    ensure!(pending(c, &t)?, "expected an open diagnostic repair");
    close_diagnostic(c, e, t, approval)
}

// The v1 handoff already moved the lane out of Repair. Do not weaken
// pending() for other callers or resurrect a ticket by changing the phase.
pub(crate) fn migrated_replay(
    db: &State,
    e: &Epoch,
    ticket: &str,
    artifacts: &[Uuid; 3],
) -> Result<(crate::executor::Order, String)> {
    let t = lookup(&db.conn, ticket)?;
    ensure!(
        t.epoch == 1000
            && t.attempt == 1
            && t.failed_phase == Phase::Warmup
            && t.session == format!("{}:1000", db.config.id),
        "different original repair ticket"
    );
    idle_diagnostic_ticket(&db.conn, e, &t)?;
    let case = checked_stop(db, t, false).context("changed original replay failure")?;
    ensure!(
        case.failure["artifacts"] == json!(artifacts)
            && case.failure["archive_bytes"] == 0
            && case.failure["snapshot_bytes"] == e.snapshot_bytes,
        "different failed replay artifacts"
    );
    let (order, _, _, drain) = incident::checked_replay(db, &case)?;
    Ok((order, drain))
}

pub(crate) fn supersede_migrated_diagnostic(
    c: &Connection,
    e: &Epoch,
    ticket: &str,
    approval: &str,
) -> Result<()> {
    ensure!(
        e == &loaded(c, 1000)?
            && e.attempt == 1
            && e.phase == Phase::Reconcile
            && !e.held
            && !e.imported
            && e.inventory == "missing"
            && e.artifacts.is_empty()
            && e.owner.is_none()
            && e.operation.is_none()
            && e.landed.is_none()
            && state::get::<String>(c, "diagnostic-follow:1000")?.as_deref() == Some(approval),
        "expected an unallocated, reconciled E1000 handoff"
    );
    close_diagnostic(c, e, lookup(c, ticket)?, approval)
}

fn idle_diagnostic_ticket(c: &Connection, e: &Epoch, t: &Ticket) -> Result<()> {
    let q = queue(c, &t.id)?;
    ensure!(
        e.epoch == 1000
            && t.epoch == e.epoch
            && t.attempt == e.attempt
            && t.failed_phase == Phase::Warmup
            && q.running.is_none()
            && q.ready.is_none()
            && q.handback.is_none()
            && c.query_row::<bool, _, _>(
                "SELECT COUNT(*)=1 AND COUNT(CASE WHEN id=?2 THEN 1 END)=1
                 FROM tickets WHERE epoch=?1 AND result IS NULL",
                params![e.epoch, t.id],
                |r| r.get(0)
            )?,
        "expected one idle open diagnostic ticket"
    );
    Ok(())
}

fn close_diagnostic(c: &Connection, e: &Epoch, t: Ticket, approval: &str) -> Result<()> {
    ensure!(
        !c.is_autocommit() && digest(approval, 64),
        "missing diagnostic approval or transaction"
    );
    idle_diagnostic_ticket(c, e, &t)?;
    let ticket = t.id.as_str();
    let mut out = escalation(
        &t,
        &format!("Fresh replay approved by diagnostic handoff {approval}"),
    );
    out.diagnosis = "diagnostic_superseded".into();
    ensure!(
        c.execute(
            "UPDATE tickets SET result=? WHERE id=? AND epoch=? AND result IS NULL",
            params![serde_json::to_string(&out)?, ticket, e.epoch],
        )? == 1,
        "diagnostic ticket changed"
    );
    journal(c, &t, "parent", &serde_json::to_value(&out)?)?;
    state::event(c, Some(e.epoch), "repair_result", &out)
}

/// Consume exactly one staged completion inside the epoch transition. Reject a
/// stale delivery, a substituted outcome or new evidence awaiting another turn.
pub fn record(c: &Connection, out: &Outcome) -> Result<()> {
    ensure!(!c.is_autocommit(), "record outcome in epoch transaction");
    let t = lookup(c, &out.ticket)?;
    let q = queue(c, &t.id)?;
    ensure!(
        pending(c, &t)?
            && q.ready.as_ref() == Some(out)
            && handback::verified(c, &t, &q, out)?
            && evidence_seq(c, &t.id)? == q.evidence_seq,
        "stale or unvalidated repair outcome"
    );
    ensure!(
        c.execute(
            "UPDATE tickets SET result=? WHERE id=? AND result IS NULL",
            params![serde_json::to_string(out)?, t.id]
        )? == 1,
        "repair already completed"
    );
    journal(c, &t, "parent", &serde_json::to_value(out)?)?;
    state::event(c, Some(t.epoch), "repair_result", out)
}

/// External reviewer entry point. The caller owns qualification of the new
/// release, matching the rebuilt executable and config, and activation. Do not
/// expose this method to a model or run it in response to a model message.
pub fn review(
    c: &Connection,
    epoch: u64,
    ticket: &str,
    patch_sha: &str,
    proof_sha: &str,
    new_revision: &str,
    qualified_config_sha: &str,
) -> Result<()> {
    ensure!(
        !c.is_autocommit() && digest(new_revision, 40) && digest(qualified_config_sha, 64),
        "review requires qualified replacement"
    );
    let e = loaded(c, epoch)?;
    let t = lookup(c, ticket)?;
    ensure!(
        t.epoch == epoch
            && t.attempt == e.attempt
            && e.phase == Phase::Attention
            && e.operation.is_none()
            && e.owner.is_none(),
        "review requires the stopped affected attempt"
    );
    let raw:String=c.query_row("SELECT result FROM tickets WHERE id=? AND rowid=(SELECT MAX(rowid) FROM tickets WHERE epoch=?)",params![ticket,epoch],|r|r.get(0))?;
    let out: Outcome = serde_json::from_str(&raw)?;
    ensure!(
        !out.retry
            && out.patch.as_deref() == Some(patch_sha)
            && out.proof.as_deref() == Some(proof_sha),
        "different repair"
    );
    let tests = evidence(c, epoch, "repair_tests", proof_sha)?;
    let patch = evidence(c, epoch, "repair_patch", patch_sha)?;
    ensure!(
        tests["ticket"] == ticket
            && tests["passed"] == true
            && tests["patch"] == patch_sha
            && tests["revision"] == patch["revision"]
            && patch["ticket"] == ticket
            && patch["revision"] != new_revision,
        "requires passing test receipt and new revision"
    );
    let base = patch["revision"].as_str().context("missing base")?;
    let diff = patch["diff"].as_str().context("missing proposed diff")?;
    let cfg: Config =
        state::get(c, &format!("repair-policy:{ticket}"))?.context("missing review policy")?;
    cfg.validate()?;
    ensure!(
        cfg.enabled
            && base == cfg.revision
            && patch["sha256"] == sha(diff)
            && tests["tests"]["passed"] == true
            && tests["tests"]["exit"] == 0
            && tests["tests"]["drained"] == true,
        "unqualified repair proof"
    );
    let path = sandbox::target(&cfg, diff)?;
    sandbox::release(
        &cfg,
        new_revision,
        path,
        tests["tests"]["postimage"]
            .as_str()
            .context("missing postimage")?,
    )?;
    let marker = format!("repair-reviewed:{base}");
    ensure!(
        state::get::<Value>(c, &marker)?.is_none(),
        "repair base already superseded, revalidate"
    );
    let approval = json!({"ticket":ticket,"revision":new_revision,"qualified_config_sha":qualified_config_sha,
        "base":base,"patch":patch_sha,"proof":proof_sha});
    state::put(c, &marker, &approval)?;
    journal(c, &t, "human", &approval)?;
    state::event(c, Some(epoch), "repair_release_reviewed", &approval)
}

fn evidence(c: &Connection, e: u64, kind: &str, hash: &str) -> Result<Value> {
    let raw: String = c.query_row(
        "SELECT data FROM evidence WHERE epoch=? AND kind=? AND sha=?",
        params![e, kind, hash],
        |r| r.get(0),
    )?;
    ensure!(sha(&raw) == hash, "repair evidence changed");
    Ok(serde_json::from_str(&raw)?)
}

/// Read-only display for an open replay incident. Older guardians wrote
/// "Warm up" for the entire operation, even after generation had started.
/// Use the ticket phase and last sample, never a parsed error string.
pub(crate) fn replay_exit(db: &State, epoch: u64, id: &str) -> Option<(Phase, u8, Option<u64>)> {
    let case = stopped_replay(db, epoch, id)?;
    Some((
        case.ticket.failed_phase,
        case.exit?,
        case.failure["sample"]["slot"].as_u64(),
    ))
}

struct Stopped {
    ticket: Ticket,
    exit: Option<u8>,
    failure: Value,
    spec: String,
    result: String,
    // ResultFile's Option alone cannot distinguish an omitted field from null.
    has_replay_failure_field: bool,
}

fn stopped_replay(db: &State, epoch: u64, id: &str) -> Option<Stopped> {
    stopped(db, epoch, id, false)
}

fn stopped(db: &State, epoch: u64, id: &str, delivery: bool) -> Option<Stopped> {
    let c = &db.conn;
    let t = lookup(c, id).ok()?;
    if t.epoch != epoch
        || t.session != format!("{}:{epoch}", db.config.id)
        || !(if delivery {
            matches!(
                t.failed_phase,
                Phase::LocalChecks
                    | Phase::Upload
                    | Phase::Readback
                    | Phase::Playback
                    | Phase::Commit
            )
        } else {
            matches!(t.failed_phase, Phase::Warmup | Phase::Generate)
        })
        || !(pending(c, &t).ok()?
            || (!delivery
                && crate::engine::diagnostic::investigating(db, epoch, id, t.attempt).ok()?))
    {
        return None;
    }
    checked_stop(db, t, delivery)
}

// Validate the original operation independently of whether its ticket is
// still open. The read-only retry display and the pinned closed A5 review
// use this for old tickets without reopening the ordinary retry path.
fn checked_stop(db: &State, t: Ticket, delivery: bool) -> Option<Stopped> {
    let c = &db.conn;
    let epoch = t.epoch;
    let f = evidence(c, epoch, "repair_failure", &t.evidence).ok()?;
    let action = &f["diagnostics"]["actions"][0];
    let exit: Option<u8> = serde_json::from_value(action.get("exit")?.clone()).ok()?;
    // A delivery child can exit successfully and still fail the guardian's
    // independent acceptance. The matching failed result, error, drain and
    // absence of a landing remain mandatory for its handback.
    if (exit == Some(0) && !delivery)
        || action["guard_safe"] != false
        || f["campaign"] != json!(db.config.id)
        || f["epoch"] != epoch
        || f["attempt"] != t.attempt
        || f["phase"] != json!(t.failed_phase)
        || f["reason_sha"] != t.reason_sha
    {
        return None;
    }
    let op = action["id"].as_str()?;
    let (spec, result): (String, String) = c
        .query_row(
            "SELECT spec,result FROM effects WHERE id=? AND epoch=? AND kind=?",
            params![op, epoch, if delivery { "local_checks" } else { "warmup" }],
            |r| Ok((r.get(0)?, r.get(1)?)),
        )
        .ok()?;
    let order: Value = serde_json::from_str(&spec).ok()?;
    let r: Value = serde_json::from_str(&result).ok()?;
    ((if delivery {
        order["action"]["Deliver"].is_object()
    } else {
        order["action"] == "Replay"
    }) && order["id"] == op
        && order["attempt"] == t.attempt
        && action["spec_sha"] == sha(&spec)
        && r["spec_sha256"] == action["spec_sha"]
        && r["id"] == op
        && r.get("exit")? == &json!(exit)
        && r["safe"] == false
        && sha(r["error"].as_str()?) == t.reason_sha)
        .then_some(Stopped {
            ticket: t,
            exit,
            failure: f,
            spec,
            result,
            has_replay_failure_field: r.get("replay_failure").is_some(),
        })
}

#[derive(Clone)]
struct Task {
    cfg: Config,
    generation: i64,
    db: PathBuf,
    campaign: Campaign,
    ticket: Ticket,
    context: Value,
    turn: u32,
}

#[derive(Debug)]
enum Reply {
    // Unavailability is never a failed epoch or permission to substitute.
    Unavailable(&'static str),
    Invalid(&'static str),
    Advice {
        advice: Box<provider::Advice>,
        tests: Option<Box<sandbox::Proof>>,
    },
}
fn run(task: Task) -> Reply {
    let advice = match provider::ask(&task) {
        Ok(a) => a,
        Err(reply) => return reply,
    };
    let tests = if advice.patch.is_empty() {
        None
    } else {
        // Never test two changes against the same source at once.
        static VALIDATOR: Mutex<()> = Mutex::new(());
        let Ok(_guard) = VALIDATOR.lock() else {
            return Reply::Invalid("Repair validator lock unavailable");
        };
        Some(sandbox::exercise(&task, &advice.patch))
    };
    Reply::Advice {
        advice: Box::new(advice),
        tests: tests.map(Box::new),
    }
}

/// Reconstruct the logical session even if a provider conversation expired.
/// Older messages remain addressable by immutable transcript and receipt keys.
fn history(c: &Connection, t: &Ticket) -> Result<Value> {
    let mut q = c.prepare(
        "SELECT seq,ticket,role,message FROM turns WHERE epoch=? ORDER BY seq DESC LIMIT 25",
    )?;
    let rows = q.query_map([t.epoch], |r| {
        Ok((
            r.get::<_, i64>(0)?,
            r.get::<_, String>(1)?,
            r.get::<_, String>(2)?,
            r.get::<_, String>(3)?,
        ))
    })?;
    let mut recent = vec![];
    let mut before = None;
    for row in rows {
        let (seq, id, role, msg) = row?;
        if recent.len() == 24 {
            before = Some(seq);
            break;
        }
        recent.push(
            json!({"seq":seq,"ticket":id,"role":role,"body":serde_json::from_str::<Value>(&msg)?}),
        );
    }
    recent.reverse();
    let mut summary = vec![];
    if let Some(seq) = before {
        let mut q=c.prepare("SELECT role,COUNT(*),MIN(seq),MAX(seq) FROM turns WHERE epoch=? AND seq<=? GROUP BY role")?;
        let rows = q.query_map(params![t.epoch, seq], |r| {
            Ok(json!({
            "role":r.get::<_,String>(0)?,"count":r.get::<_,u64>(1)?,
            "first_seq":r.get::<_,i64>(2)?,"last_seq":r.get::<_,i64>(3)?}))
        })?;
        for row in rows {
            summary.push(row?)
        }
    }
    let mut refs = vec![];
    let mut r =
        c.prepare("SELECT kind,sha FROM evidence WHERE epoch=? ORDER BY rowid DESC LIMIT 24")?;
    for item in r.query_map([t.epoch], |r| {
        Ok((r.get::<_, String>(0)?, r.get::<_, String>(1)?))
    })? {
        let (kind, hash) = item?;
        if digest(&hash, 64) {
            refs.push(json!({"kind_sha":sha(kind),"sha":hash}));
        }
    }
    let mut prior_patch = Value::Null;
    if let Some(row) = recent.iter().rev().find(|x| x["role"] == "assistant")
        && let Some(hash) = row["body"]["patch"].as_str()
    {
        prior_patch = evidence(c, t.epoch, "repair_patch", hash)?;
    }
    Ok(
        json!({"session":t.session,"summary_v1":summary,"recent":recent,"previous_proposal":prior_patch,
        "incident":t,"failure":evidence(c,t.epoch,"repair_failure",&t.evidence)?,"receipt_refs":refs}),
    )
}

const REVIEW_RECEIPT: &str =
    "Review the failure receipt. No confirmed code defect or safe retry point";

fn wait(c: &Connection, t: &Ticket, q: &mut Queue, message: &str, delay: i64) -> Result<()> {
    q.running = None;
    q.due = now() + delay;
    if q.blocker != message {
        state::event(
            c,
            Some(t.epoch),
            "repair_waiting",
            &json!({"ticket":t.id,"reason":message}),
        )?;
    }
    q.blocker = message.into();
    let mut e = loaded(c, t.epoch)?;
    // The due time of an unchanged local evidence review is not a retry
    // deadline. Replacing restart_after on every tick starves a separately
    // authorized diagnostic. Preserve any real, already recorded backoff.
    let review_only = t.failed_phase == Phase::Warmup
        && t.class == "unknown"
        && message == REVIEW_RECEIPT
        && q.sent == 0
        && q.evidence_seq == 0;
    if e.reason != message || (!review_only && e.restart_after != q.due) {
        e.reason = message.into();
        if !review_only {
            e.restart_after = q.due;
        }
        state::record(c, &mut e, "repair_waiting")?;
    }
    Ok(())
}
fn backoff(n: u32) -> i64 {
    (15_i64 << n.saturating_sub(1).min(6)).min(900)
}
fn complete(c: &Connection, t: &Ticket, q: &mut Queue, cfg: &Config, reply: Reply) -> Result<()> {
    q.running = None;
    let mut out = escalation(t, "Repair needs independent diagnosis and review");
    let mut retry_turn = None;
    match reply {
        Reply::Unavailable(reason) => {
            journal(
                c,
                t,
                "provider",
                &json!({"status":"unavailable","reason":reason,"model":MODEL}),
            )?;
            let delay = backoff(q.sent);
            state::put(c, "repair-provider-block", &(&q.config, now() + delay))?;
            return wait(c, t, q, reason, delay);
        }
        Reply::Invalid(reason) => {
            journal(c, t, "rejected", &json!({"reason":reason}))?;
            out.reason = reason.into();
            retry_turn = Some(reason)
        }
        Reply::Advice { advice, tests } => {
            out.diagnosis = advice.diagnosis.clone();
            resources::request(c, t, advice.min_disk_bytes, advice.min_ram_bytes)?;
            if let Some(proof) = tests {
                state::put(c, &format!("repair-policy:{}", t.id), cfg)?;
                let patch = state::evidence(
                    c,
                    t.epoch,
                    "repair_patch",
                    &json!({"ticket":t.id,"revision":cfg.revision,
                    "diff":advice.patch,"sha256":sha(&advice.patch)}),
                )?;
                let receipt = state::evidence(
                    c,
                    t.epoch,
                    "repair_tests",
                    &json!({"ticket":t.id,"patch":patch,
                    "revision":cfg.revision,"passed":proof.passed,"tests":proof}),
                )?;
                resources::trial(c, t, &receipt)?;
                out.patch = Some(patch);
                out.proof = Some(receipt);
                out.reason = proof.reason.into();
                if proof.retry_turn || proof.exhausted_disk || proof.exhausted_ram {
                    retry_turn = Some(proof.reason)
                }
            }
            journal(
                c,
                t,
                "assistant",
                &json!({"diagnosis":advice.diagnosis,"analysis":advice.summary,
                "patch":out.patch,"proof":out.proof,"status":out.reason,"turn":q.sent}),
            )?;
        }
    }
    if let Some(reason) = retry_turn
        && q.sent < cfg.max_failures
    {
        let delay = backoff(q.sent);
        wait(c, t, q, reason, delay)?;
    } else {
        q.ready = Some(out);
    }
    Ok(())
}

// Replay retries use the executor's typed classification, the physically
// drained operation, and the failure ticket for this same attempt.
fn replay_drained(c: &Connection, t: &Ticket) -> Result<bool> {
    let Some(id) = state::get::<String>(c, &format!("transient:{}:{}", t.epoch, t.attempt))? else {
        return Ok(false);
    };
    let failure = evidence(c, t.epoch, "repair_failure", &t.evidence)?;
    let action = &failure["diagnostics"]["actions"][0];
    if !digest(&id, 64) || action["exit"] != 1 || action["id"].is_null() {
        return Ok(false);
    }
    let drain = evidence(c, t.epoch, "drain", &id)?;
    Ok(drain["epoch"] == t.epoch
        && drain["physically_drained"] == true
        && drain["exit"] == 1
        && drain["id"] == action["id"])
}

// None is reserved for an actionable source defect. Previously persisted
// generic reader/replay tickets are deliberately not treated as proof of one.
fn local_decision(c: &Connection, t: &Ticket, seq: i64) -> Result<Option<Outcome>> {
    let reason = if seq != 0 {
        "Failure evidence changed. Review all receipts before retrying"
    } else {
        match t.class.as_str() {
            "code"
                if matches!(
                    t.failed_phase,
                    Phase::Warmup | Phase::Generate | Phase::LocalChecks | Phase::Playback
                ) =>
            {
                return Ok(None);
            }
            "transport" => {
                let retry = match t.failed_phase {
                    Phase::Preflight | Phase::Acquire | Phase::Upload | Phase::Readback => true,
                    Phase::Warmup | Phase::Generate
                        if t.reason_sha == sha("temporary_transport") =>
                    {
                        replay_drained(c, t)?
                    }
                    _ => false,
                };
                if retry {
                    let mut out = escalation(
                        t,
                        "Temporary transport failure. Reconcile pinned source and destination before retry",
                    );
                    out.diagnosis = "transfer".into();
                    out.retry_from = t.failed_phase;
                    out.retry = true;
                    return Ok(Some(out));
                }
                "Transport interruption lacks a verified retry point. Review the attempt"
            }
            "access" | "capacity" | "input"
                if matches!(
                    t.failed_phase,
                    Phase::Planned | Phase::Preflight | Phase::Acquire
                ) =>
            {
                // These stages can only read the remote source. Going back
                // through planning rechecks the same permissions and budgets.
                let mut out = escalation(
                    t,
                    match t.class.as_str() {
                        "access" => "Recheck the configured login and permissions before intake",
                        "capacity" => "Reprice the failed intake before requesting fresh capacity",
                        _ => "Revalidate the pinned input generation before intake",
                    },
                );
                out.retry = true;
                out.retry_from = t.failed_phase;
                out.diagnosis = t.class.clone();
                return Ok(Some(out));
            }
            "access" => "Access required. Check account permissions and authentication",
            "capacity" => "Insufficient capacity. Check resource limits and available space",
            "input" => "Check the pinned input and its generation before retrying",
            "integrity" => "Verify input and output integrity before retrying",
            "conflict" => "Resolve conflicting evidence before retrying",
            _ => REVIEW_RECEIPT,
        }
    };
    Ok(Some(escalation(t, reason)))
}

struct Active {
    handle: JoinHandle<Reply>,
    incident: String,
    campaign: Uuid,
}
type Workers = BTreeMap<String, Active>;
static WORKERS: OnceLock<Mutex<Workers>> = OnceLock::new();

/// Poll from the controller. No network, checkout, compiler or child wait runs
/// on the UI thread. A pending result is returned again until [record] commits.
pub fn tick(db: &State, cfg: &Config) -> Result<Vec<Outcome>> {
    cfg.validate()?;
    let cfg_sha = sha(serde_json::to_vec(cfg)?);
    let mut workers = WORKERS
        .get_or_init(Default::default)
        .lock()
        .map_err(|_| anyhow::anyhow!("repair broker failed"))?;
    let mut results = vec![];
    let mut q = db
        .conn
        .prepare("SELECT request FROM tickets WHERE result IS NULL ORDER BY rowid")?;
    let pending_rows = q
        .query_map([], |r| r.get::<_, String>(0))?
        .collect::<rusqlite::Result<Vec<_>>>()?;
    drop(q);
    let paused = db.paused()?;
    // Try current code repairs with local inputs before cold investigations.
    // The original deadline moves only when checked code or tests advance.
    let mut jobs = Vec::new();
    for raw in pending_rows {
        let t: Ticket = serde_json::from_str(&raw)?;
        let epoch = db.epoch(t.epoch)?;
        let due = match crate::storage::policy::intent(db, &epoch, now())? {
            crate::storage::policy::Intent::RepairLocal { until }
                if !epoch.artifacts.is_empty() =>
            {
                until
            }
            _ => i64::MAX,
        };
        jobs.push((due, t));
    }
    jobs.sort_by_key(|(deadline, _)| *deadline);
    for (_, t) in jobs {
        ensure!(
            t.session == format!("{}:{}", db.config.id, t.epoch),
            "repair session mismatch"
        );
        let mut state = queue(&db.conn, &t.id)?;
        if let Some(entry) = workers.get(&t.id) {
            if !entry.handle.is_finished() {
                continue;
            }
            let reply = workers
                .remove(&t.id)
                .unwrap()
                .handle
                .join()
                .unwrap_or(Reply::Invalid("Repair worker stopped unexpectedly"));
            if state.running == Some(db.generation)
                && pending(&db.conn, &t)?
                && state.config == cfg_sha
                && state.evidence_seq == evidence_seq(&db.conn, &t.id)?
            {
                db.transaction(|c| {
                    complete(c, &t, &mut state, cfg, reply)?;
                    state::put(c, &key(&t.id), &state)
                })?;
            }
        }
        if !pending(&db.conn, &t)? || crate::storage::repair_in_transit(&db.conn, t.epoch, &t.id)? {
            continue;
        }
        let seq = evidence_seq(&db.conn, &t.id)?;
        if state.running.is_some()
            || state
                .handback
                .as_ref()
                .is_some_and(|g| g.generation != db.generation)
            || state.evidence_seq != seq
            || (!state.config.is_empty() && state.config != cfg_sha)
        {
            // An interrupted response never authorizes a retry. Rehydrate
            // from the last committed turn and record the discontinuity.
            state.ready = None;
            state.handback = None;
            state.running = None;
            state.due = 0;
            state.config = cfg_sha.clone();
            state.evidence_seq = seq;
            db.transaction(|c| {
                journal(
                    c,
                    &t,
                    "controller",
                    &json!({"status":"rehydrated","generation":db.generation,
                    "revision":cfg.revision,"evidence_seq":seq}),
                )?;
                state::put(c, &key(&t.id), &state)
            })?;
        }
        if let Some(out) = state.ready {
            if state.handback.is_none() || !paused {
                results.push(out);
            }
            continue;
        }
        // Agent ownership is generation-scoped. A handback already staged
        // above has priority, but never start a second investigator.
        if paused || state.due > now() || handback::claimed(db, &t.id)? {
            continue;
        }
        state.config = cfg_sha.clone();
        let failures = incident_count(&db.conn, &t)?;
        if failures > cfg.max_failures {
            let out = escalation(
                &t,
                "Identical failures reached the repair limit. Review preserved evidence",
            );
            state.ready = Some(out.clone());
            db.transaction(|c| state::put(c, &key(&t.id), &state))?;
            results.push(out);
            continue;
        }
        if state.sent == 0
            && failures > 1
            && now() < t.created.saturating_add(backoff(failures - 1))
        {
            continue;
        }
        if let Some(out) = local_decision(&db.conn, &t, seq)? {
            // Keep unresolved work on the controller's recheck schedule.
            // Do not replay a writer, relax an ownership check or turn a
            // diagnostic string into a permanent bad-source disposition.
            if !out.retry {
                db.transaction(|c| {
                    wait(c, &t, &mut state, &out.reason, 300)?;
                    state::put(c, &key(&t.id), &state)
                })?;
                continue;
            }
            state.ready = Some(out.clone());
            db.transaction(|c| {
                journal(c, &t, "controller", &json!({"status":"deterministic","class":t.class,"retry":out.retry,"reason":out.reason}))?;
                state::put(c, &key(&t.id), &state)
            })?;
            results.push(out);
            continue;
        }
        if !cfg.enabled || cfg.allowed_files.is_empty() {
            db.transaction(|c| {
                wait(
                    c,
                    &t,
                    &mut state,
                    "Code repair waiting for the pinned GPT Astra Ultra provider and enrolled source files",
                    300,
                )?;
                state::put(c, &key(&t.id), &state)
            })?;
            continue;
        }
        if workers.len() >= cfg.concurrency || workers.values().any(|a| a.incident == t.incident) {
            continue;
        }
        // Respect a provider-wide outage across all epochs of this campaign.
        let provider_key = "repair-provider-block";
        if let Some((key, until)) = state::get::<(String, i64)>(&db.conn, provider_key)?
            && key == cfg_sha
            && until > now()
        {
            continue;
        }
        let mut context = history(&db.conn, &t)?;
        context["resources"] = json!(resource_request(db, &db.epoch(t.epoch)?)?);
        state.sent = state.sent.saturating_add(1);
        state.running = Some(db.generation);
        let task = Task {
            cfg: cfg.clone(),
            generation: db.generation,
            db: db.dir.join("state.db"),
            campaign: db.config.clone(),
            ticket: t.clone(),
            context,
            turn: state.sent,
        };
        db.transaction(|c| {
            state::put(c, &key(&t.id), &state)?;
            journal(
                c,
                &t,
                "controller",
                &json!({"revision":cfg.revision,"turn":state.sent,"model":MODEL,
                "generation":db.generation,"context_sha":sha(serde_json::to_vec(&task.context)?)}),
            )
        })?;
        match thread::Builder::new()
            .name(format!("repair-{}", t.epoch))
            .spawn(move || run(task))
        {
            Ok(handle) => {
                workers.insert(
                    t.id.clone(),
                    Active {
                        handle,
                        incident: t.incident,
                        campaign: db.config.id,
                    },
                );
            }
            Err(_) => db.transaction(|c| {
                wait(c, &t, &mut state, "Repair thread unavailable", 60)?;
                state::put(c, &key(&t.id), &state)
            })?,
        }
    }
    Ok(results)
}

/// For parent admission and graceful drain accounting.
pub fn active(db: &State) -> usize {
    WORKERS
        .get_or_init(Default::default)
        .lock()
        .map(|w| {
            w.values()
                .filter(|x| x.campaign == db.config.id && !x.handle.is_finished())
                .count()
        })
        .unwrap_or(usize::MAX)
}
