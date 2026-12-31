//! The controller owns the ticket. One isolated Codex thread per epoch
//! continues across attempts. It can request a handback, never run it.
mod comparison;
mod consensus;
mod escalation;
mod investigation;
mod pace;
mod shared;
use super::*;
use crate::{engine, repair, storage};
use agent::goal::{self, Failure, Focus, Outcome, Reply};
use agent::review::Review;
pub(crate) use comparison::{confirmed_deploy, confirmed_ed25519, confirmed_vm_call};
use rusqlite::Connection;
pub(super) use shared::panel::recover as recover_comparisons;
pub(crate) use shared::{Offer, landed_recipient, offer, retain_build};
use std::collections::BTreeSet;

const GENERATION: &str = "lane-agent-generation";
const INTERVENTION: &str = "operator intervention";
const RESETTING: &str = "resetting goal";
const WAITING_ON_DIAGNOSTIC: &str = "waiting on diagnostic";
const WAITING_FOR_EVIDENCE: &str = "waiting for new evidence";
const RECONCILE_ONLY: &str = "reconciling enrolled worker";
pub(crate) const ACTIVITY_WIDTH: usize = 64;
pub(crate) fn turn_active(c: &Connection, id: &str) -> Result<bool> {
    let generation = get::<i64>(c, "generation")?.context("missing controller generation")?;
    Ok(get::<Session>(c, &key(id))?.is_some_and(|s| s.generation == Some(generation)))
}

#[cfg(test)]
pub(crate) fn live_turn_fixture(c: &Connection, id: &str, generation: i64) -> Result<()> {
    put(
        c,
        &key(id),
        &Session {
            generation: Some(generation),
            ..Session::default()
        },
    )?;
    ensure!(turn_active(c, id)?);
    Ok(())
}

fn key(id: &str) -> String {
    format!("lane-agent:{id}")
}

#[derive(Default, Serialize, Deserialize)]
struct Session {
    // Advance only after the coordinator has durably handled a decision.
    #[serde(default)]
    decisions: u64,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pace: Option<pace::Pace>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    escalation: Option<escalation::Escalation>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    investigation: Option<investigation::Investigation>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    vote: Option<shared::Ballot>,
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    worker_dissent: bool,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    compared: Option<String>,
    // Scheduling only. A release for a different ticket must not wake this one.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    worker_notice: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    worker_prompt: Option<pace::WorkerPrompt>,
    #[serde(default)]
    review: Option<Review>,
    // A persisted write permit is local to this ticket and its incident.
    // The candidate is independently bound to the tested commit receipt.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    merge_context: Option<String>,
    #[serde(default)]
    capacity_only: bool,
    turns: u64,
    failures: u32,
    #[serde(default)]
    provider_delay: i64,
    #[serde(default)]
    provider_resume: i64,
    repeated: u32,
    last_answer: String,
    status: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    activity: Option<String>,
    #[serde(
        default,
        skip_serializing_if = "Option::is_none",
        deserialize_with = "optional_estimate"
    )]
    repair_eta: Option<RepairEstimate>,
    #[serde(flatten, with = "goal::stored")]
    focus: Focus,
    due: i64,
    generation: Option<i64>,
    context: String,
    recheck: i64,
    offload_until: i64,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    offload_generation: Option<i64>,
    // Last diagnostic included in a controller request, not a retry grant.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    diagnostic: Option<(String, String)>,
}

// Up to four pre-exit samples and a 4 KiB instruction observation in
// addition to the bounded parent failure, resource totals and RPC lead.
const DIAGNOSTIC_LIMIT: usize = 28 * 1024;

// Only the engine can validate the diagnostic order and drain and project
// checked_failure. Never forward an effect, arbitrary setting or raw log.
fn diagnostic(db: &State, n: u64, id: &str) -> Result<Option<V>> {
    let mut view = engine::diagnostic::evidence(db, n, id)?;
    if let Some(v) = &mut view {
        comparison::attach(&db.conn, v)?;
        let raw = serde_json::to_string(v)?;
        ensure!(
            v["ticket"] == id
                && v["epoch"] == n
                && v["operation"].is_string()
                && v["state"].is_string()
                && raw.len() <= DIAGNOSTIC_LIMIT
                && repair::provider::safe(&raw),
            "invalid diagnostic projection"
        );
    }
    Ok(view)
}

// The caller supplies a checked, closed diagnostic. Reconstruct the pinned
// observation chain even if the ticket has since moved on to a successor.
pub(crate) fn reattach_comparison(c: &Connection, view: &V) -> Result<V> {
    let mut v = view.clone();
    if let Some(fields) = v.as_object_mut() {
        fields.remove("finalized_position");
    }
    comparison::attach(c, &mut v)?;
    Ok(v)
}

pub(crate) fn turbine_activation(c: &Connection, view: &V) -> Result<bool> {
    let v = reattach_comparison(c, view)?;
    Ok(v["finalized_position"]["feature_activations"]["turbine_peers_shuffle"] == true)
}

// The first eight slots of E273 were skipped. The signed predecessor and
// matching reward totals and records are prerequisites of the feature query.
// Only the surviving accounts are observable from the finalized response.
pub(crate) fn opening273_activations(c: &Connection, view: &V) -> Result<bool> {
    const OPENING: u64 = 117_936_008;
    const PREDECESSOR: u64 = 117_935_999;
    let v = reattach_comparison(c, view)?;
    let position = &v["finalized_position"];
    let features = &position["feature_activations"];
    let transition =
        &v["diagnostic"]["worker_execution"]["matched"]["vote"]["boundary"]["transition"];
    Ok(v["epoch"] == 273
        && transition["epoch"] == 273
        && transition["parent_epoch"] == 272
        && position["slot"] == OPENING + 1
        && position["parent_slot"] == OPENING
        && position["predecessor_vote"]["slot"] == PREDECESSOR
        && features["slot"] == OPENING
        && features["surviving_accounts"]
            == json!([
                "6ppMXNYLhVd7GcsZ5uV11wQEW7spppiMVfqQv5SXhDpX",
                "6uaHcKPGUy4J7emLBgUTeufhJdiwhngW6a1R9B7c2ob9",
                "DwScAzPUjuv65TMbDnFY7AgwmotzWy3xpEJMXM3hZFaB"
            ]))
}

fn marker(v: &V) -> Option<(String, String)> {
    let state = if v["finalized_position"].get("feature_activations").is_some() {
        "failed+feature-activations"
    } else if v["finalized_position"].get("opening_rewards").is_some() {
        "failed+opening-rewards"
    } else if v["finalized_position"]["loader"].is_object() {
        "failed+deployment"
    } else if v["finalized_position"]["signed_vote"].is_object() {
        "failed+signed-vote"
    } else if v["finalized_position"]["account_privileges"].is_object() {
        "failed+account-privileges"
    } else if v.get("finalized_position").is_some() {
        "failed+position"
    } else {
        v["state"].as_str()?
    };
    Some((v["operation"].as_str()?.into(), state.into()))
}

fn diagnostic_deadline(view: &V) -> Option<i64> {
    (view["state"] == "running").then(|| {
        view["stall_deadline"]
            .as_i64()
            .or_else(|| view["deadline"].as_i64())
    })?
}

fn same_diagnostic(current: Option<&V>, request: &V) -> bool {
    let prior = request.get("diagnostic_replay");
    current == prior
        || current.is_some_and(|v| v["state"] == "running")
            && current.and_then(marker) == prior.and_then(marker)
}

fn idle(e: &Epoch, diagnostic: Option<&V>) -> bool {
    e.operation.is_none() && e.owner.is_none() && diagnostic.is_none_or(|v| v["state"] != "running")
}

fn recheck(c: &Connection) -> Result<i64> {
    Ok(get(c, "lane-agent-recheck")?.unwrap_or_default())
}

impl Session {
    fn failed(&mut self, failure: Failure, current_request: Option<&V>) {
        let messaging_loop = matches!(failure, Failure::MessagingLoop)
            && (self.review.is_none() || current_request.is_some_and(|r| self.evidence_request(r)));
        let diagnostic = current_request
            .and_then(|r| r.get("diagnostic_replay"))
            .and_then(marker);
        if messaging_loop && diagnostic.as_ref().is_some_and(|m| m.1 == "running") {
            // A blocked messaging loop has no disposition. Release the agent
            // slot and wait for new diagnostic evidence, even across restarts.
            self.generation = None;
            self.status = WAITING_ON_DIAGNOSTIC.into();
            self.activity = Some("Waiting for diagnostic result".into());
            self.diagnostic = diagnostic;
            self.due = self.provider_resume;
        } else {
            self.unavailable(failure);
            // A successful decision clears the failure counter. Alternating
            // decisions and messaging loops could then poll a completed replay
            // or repeat a blocked investigation every minute. A new scope
            // or diagnostic transition clears the blocked review history.
            if messaging_loop
                && !self.last_answer.is_empty()
                && self.diagnostic == diagnostic
                && (diagnostic.as_ref().is_some_and(|m| m.1 == "completed")
                    || self.prior_blocked_review())
                && current_request.and_then(|r| r.get("retry_basis")) == Some(&V::Null)
            {
                self.due = self.due.max(now() + self.review_interval());
            }
        }
    }

    fn waiting_on(&self, diagnostic: Option<&V>) -> bool {
        self.status == WAITING_ON_DIAGNOSTIC
            && self
                .diagnostic
                .as_ref()
                .is_some_and(|(_, state)| state == "running")
            && self.diagnostic == diagnostic.and_then(marker)
    }

    // Progress counters can change on every poll. Wake the existing thread
    // once on launch and once on drain. A provider cooldown still applies.
    fn wake(&mut self, diagnostic: Option<&V>) {
        let Some(marker) = diagnostic.and_then(marker) else {
            return;
        };
        if self.diagnostic.as_ref() != Some(&marker) {
            self.diagnostic = Some(marker);
            self.pace = None;
            self.due = self.provider_resume;
            self.offload_until = 0;
            self.offload_generation = None;
            self.repeated = 0;
            self.last_answer.clear();
            self.repair_eta = None;
        }
    }

    // Launches include provider retries and merge polls. Only completed
    // decisions advance the investigation's own backoff.
    fn review_interval(&self) -> i64 {
        match self.decisions {
            0 | 1 => 15,
            2 => 30,
            3 => 90,
            4..=6 => 300,
            7..=12 => 900,
            _ => 1800,
        }
    }
    fn next(&mut self, outcome: &str) {
        self.generation = None;
        self.status = outcome.into();
        self.due = now() + self.review_interval();
    }
    fn unavailable(&mut self, f: Failure) {
        if matches!(f, Failure::Transient) {
            // Gent's goal backoff, measured from the last resumption.
            // A provider outage is never charged as a failed repair.
            let at = now();
            self.provider_delay = if (0..=300).contains(&(at - self.provider_resume)) {
                self.provider_delay.saturating_mul(2).clamp(15, 3600)
            } else {
                0
            };
            self.generation = None;
            self.status = "resuming provider".into();
            self.due = at + self.provider_delay;
            self.provider_resume = self.due;
            return;
        }
        self.next(&format!("retrying ({f:?})"));
        self.failures = if matches!(f, Failure::Stuck) {
            16
        } else {
            self.failures.saturating_add(1)
        };
        self.due = now() + (30i64 << self.failures.min(6)).min(1800);
    }
    fn intervention(&mut self, db: &State, n: u64) -> Result<()> {
        if (self.failures >= 16 || self.repeated >= 16)
            && goal::resume_command(&db.dir, n).is_some()
        {
            self.status = INTERVENTION.into();
            self.repair_eta = None;
            self.recheck = recheck(&db.conn)?;
            self.due = 0;
        }
        Ok(())
    }
}

// Mature investigations can wait four hours between turns. Give a fresh
// assessment one such interval plus two hours for an investigation in flight.
const ESTIMATE_MAX_AGE: i64 = 6 * 3600;

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct RepairEstimate {
    ticket_sha256: String,
    decision: u64,
    estimated_at: i64,
    ready_at: i64,
}

// Optional monitor data must never block the coordinator from reading Session.
fn optional_estimate<'de, D: serde::Deserializer<'de>>(
    d: D,
) -> std::result::Result<Option<RepairEstimate>, D::Error> {
    Ok(serde_json::from_value(V::deserialize(d)?).ok())
}

impl RepairEstimate {
    fn current(&self, decision: u64, at: i64) -> bool {
        self.decision == decision
            && decision > 0
            && self.estimated_at > 0
            && (0..=ESTIMATE_MAX_AGE).contains(&at.saturating_sub(self.estimated_at))
            && self.ready_at > at
            && self.ready_at - self.estimated_at <= goal::MAX_REPAIR_SECONDS
    }
}

/// Advisory only. Polls, merge checks and restarts keep the original clock.
pub(crate) fn repair_ready_at(c: &Connection, ticket: &str, at: i64) -> Result<Option<i64>> {
    #[derive(Deserialize)]
    struct Forecast {
        decisions: u64,
        repair_eta: RepairEstimate,
    }

    let row: Option<(String, String)> = c
        .query_row(
            "SELECT s.v,t.request FROM tickets t JOIN settings s ON s.k=?2
             WHERE t.id=?1 AND t.result IS NULL",
            params![ticket, key(ticket)],
            |r| Ok((r.get(0)?, r.get(1)?)),
        )
        .optional()?;
    let Some((session, request)) = row else {
        return Ok(None);
    };
    let Ok(forecast) = serde_json::from_str::<Forecast>(&session) else {
        return Ok(None);
    };
    let eta = forecast.repair_eta;
    Ok(
        (eta.current(forecast.decisions, at) && eta.ticket_sha256 == sha(request))
            .then_some(eta.ready_at),
    )
}

#[derive(Deserialize)]
pub(crate) struct DisplayStatus {
    pub status: String,
    pub turns: usize,
    pub generation: Option<i64>,
    pub due: i64,
    pub activity: Option<String>,
}
pub(crate) fn label(c: &Connection, id: &str) -> Result<Option<DisplayStatus>> {
    // New repair targets and review details should not require viewer changes.
    Ok(get::<DisplayStatus>(c, &key(id))?.map(|r| DisplayStatus {
        activity: if r.status == WAITING_FOR_EVIDENCE {
            Some("Waiting for new evidence".into())
        } else if r.status == "merged, awaiting release" {
            Some("Review release qualification".into())
        } else {
            r.activity.as_deref().and_then(goal::activity_text)
        },
        ..r
    }))
}

pub(super) fn explain(db: &State, n: u64) -> Result<Option<V>> {
    let history = chat::export(&db.conn, n)?;
    let id: Option<String> = db
        .conn
        .query_row(
            "SELECT id FROM tickets WHERE epoch=? AND result IS NULL ORDER BY rowid DESC LIMIT 1",
            [n],
            |r| r.get(0),
        )
        .optional()?;
    let session = id
        .as_deref()
        .map(|id| get::<Session>(&db.conn, &key(id)))
        .transpose()?
        .flatten();
    if history.is_empty() && session.is_none() {
        return Ok(None);
    }
    let resume = session
        .as_ref()
        .filter(|r| r.status == INTERVENTION)
        .and_then(|_| goal::resume_command(&db.dir, n));
    Ok(Some(
        json!({"ticket":id,"session":session,"conversation":history,"operator_resume":resume,
               "escalation":session.as_ref().and_then(Session::escalation_reason)}),
    ))
}

pub(crate) fn local_until(db: &State, e: &Epoch, at: i64) -> Result<Option<i64>> {
    if e.phase != Phase::Repair || e.imported {
        return Ok(None);
    }
    // Match the persistent queue even before its first poll. Do not create
    // a session here: only the agent queue can claim a ticket.
    let id: Option<String> = db
        .conn
        .query_row(
            "SELECT id FROM tickets WHERE epoch=? AND result IS NULL
         AND json_extract(request,'$.attempt')=? AND json_extract(request,'$.class')!='transport'
         ORDER BY rowid DESC LIMIT 1",
            params![e.epoch, e.attempt],
            |r| r.get(0),
        )
        .optional()?;
    let Some(id) = id else { return Ok(None) };
    let enabled = get::<i64>(&db.conn, GENERATION)? == Some(db.generation);
    let session = get::<Session>(&db.conn, &key(&id))?;
    let replay = diagnostic(db, e.epoch, &id)?;
    // Restarting without the agent flag cannot turn an existing managed
    // investigation into permission to park its inputs.
    if !enabled && session.is_none() && replay.is_none() {
        return Ok(None);
    }
    let r = session.unwrap_or_default();
    let at = at.max(now());
    // A change since the handback cancels the parking window, including
    // between drain and the next agent poll. Storage must still prove custody.
    if enabled
        && r.offload_generation == Some(db.generation)
        && r.offload_until > at
        && !r.capacity_only
        && idle(e, replay.as_ref())
        && r.diagnostic == replay.as_ref().and_then(marker)
        && pressure(db)?
    {
        return Ok(Some(0));
    }
    // The supervisor owns this deadline. Neither agent turns nor restarts
    // extend the diagnostic. Expiry alone never authorizes parking.
    let deadline = replay
        .as_ref()
        .and_then(diagnostic_deadline)
        .unwrap_or_default();
    Ok(Some(
        r.due
            .max(deadline)
            .max((at / 300 * 300).saturating_add(600)),
    ))
}

fn pressure(db: &State) -> Result<bool> {
    let Some(p) = planner::latest(&db.conn)? else {
        return Ok(false);
    };
    let reserve = p
        .floor
        .saturating_add(p.growth)
        .saturating_add(get::<u64>(&db.conn, "storage_overlap_bytes")?.unwrap_or_default());
    // Only the floor and committed writers count here, never a prospective
    // job, a soft spill target or transfer pressure by itself.
    Ok((0..=120).contains(&now().saturating_sub(p.at))
        && p.free <= reserve
        && fs2::available_space(&db.config.root)? <= reserve)
}

fn storage_status(phase: storage::Phase) -> Option<&'static str> {
    use storage::Phase::*;
    match phase {
        Reserved | Uploading => Some("offloading"),
        Verifying => Some("verifying offload"),
        Parked | Evicting => Some("reclaiming space"),
        RemoteOnly => Some("offloaded"),
        Restoring | Installing => Some("restoring"),
        Restored | DeletePending | Deleting => Some("confirming restore"),
        _ => None,
    }
}

fn away(db: &State, e: &Epoch) -> Result<Option<&'static str>> {
    Ok(storage::explain(&db.conn, &db.config.node)?
        .iter()
        .filter(|a| a.epoch == e.epoch && e.artifacts.contains(&a.id))
        .filter_map(|a| storage_status(a.phase))
        .min_by_key(|status| *status == "offloaded"))
}

fn inventory(
    db: &State,
    destination: &crate::r2::Destination,
) -> Result<Vec<crate::r2::Observation>> {
    let at = get::<i64>(&db.conn, "inventory_at")?.unwrap_or(0);
    if !(0..1800).contains(&(now() - at))
        || get::<i64>(&db.conn, "status_inventory_at")? != Some(at)
        || get::<String>(&db.conn, "inventory_dest")?.as_ref() != Some(&destination.account)
    {
        return Ok(vec![]);
    }
    let mut rows = get::<Vec<crate::r2::Observation>>(&db.conn, "inventory")?.unwrap_or_default();
    ensure!(
        rows.iter()
            .map(|r| r.pair.epoch)
            .eq(db.config.first..=db.config.last)
            && rows.iter().all(|r| &r.destination == destination),
        "invalid merge inventory"
    );
    let ready: BTreeSet<_> = db
        .epochs()?
        .into_iter()
        .filter(Epoch::delivery_complete)
        .map(|e| e.epoch)
        .collect();
    rows.retain(|r| ready.contains(&r.pair.epoch));
    Ok(rows)
}

fn merge_context(id: &str, incident: &V, replay: Option<&V>) -> Result<String> {
    // Allow progress on the same running diagnostic. A drain, a new
    // operation, or newly confirmed failure evidence requires a new review.
    let running = replay.filter(|v| v["state"] == "running").and_then(marker);
    let closed = replay.filter(|v| v["state"] != "running");
    Ok(sha(serde_json::to_vec(&(id, incident, running, closed))?))
}

// Executed on the isolated merge thread, immediately before the sole push.
// The engine started this poll only for an assigned lane. Its immutable
// assignment is valid only for this generation of the controller.
pub(super) fn allow_push(
    root: &std::path::Path,
    n: u64,
    review: &Review,
    destination: &crate::r2::Destination,
    samples_current: impl FnOnce(&[crate::r2::Observation]) -> Result<bool>,
) -> Result<bool> {
    permit(root, n, review, |db| {
        // Fetching and reconciling Git history can span a reporting boundary.
        // Read eligibility and sample identities from the same permit snapshot.
        let latest = inventory(db, destination)?;
        ensure!(!latest.is_empty(), "waiting for fresh inventory");
        samples_current(&latest)
    })
}

fn permit(
    root: &std::path::Path,
    n: u64,
    review: &Review,
    check_inventory: impl FnOnce(&State) -> Result<bool>,
) -> Result<bool> {
    let db = State::open(root, None, false)?;
    let c = &db.conn;
    let _snapshot = c.unchecked_transaction()?;
    if db.paused()?
        || get::<bool>(c, "drain")?.unwrap_or(false)
        || blocked(c)?
        || get::<i64>(c, GENERATION)? != Some(db.generation)
        || get::<i64>(c, "generation")? != Some(db.generation)
    {
        return Ok(false);
    }
    let Some(id) = c
        .query_row(
            "SELECT id FROM tickets WHERE epoch=? AND result IS NULL",
            [n],
            |r| r.get::<_, String>(0),
        )
        .optional()?
    else {
        return Ok(false);
    };
    let Some(session) = get::<Session>(c, &key(&id))? else {
        return Ok(false);
    };
    let queued = get::<V>(c, &format!("repair:{id}"))?.unwrap_or_default();
    if session.generation != Some(db.generation)
        || session.status != "checking merge"
        || !queued["ready"].is_null()
        || queued["running"] == db.generation
        || serde_json::to_value(&session.review)? != serde_json::to_value(review)?
        || away(&db, &db.epoch(n)?)?.is_some()
    {
        return Ok(false);
    }
    let Some(incident) = repair::lane_incident(&db, n, &id)? else {
        return Ok(false);
    };
    Ok(check_inventory(&db)?
        && goal::source_allowed(&incident)
        && session.merge_context
            == Some(merge_context(
                &id,
                &incident,
                diagnostic(&db, n, &id)?.as_ref(),
            )?))
}

fn alert(c: &Connection, n: u64, status: &V) -> Result<()> {
    if status["status"] == "corruption" {
        let epoch = status["epoch"]
            .as_u64()
            .context("missing affected R2 epoch")?;
        let detail = &status["evidence"];
        ensure!(
            detail["epoch"] == epoch
                && detail["public_matches_authenticated"] == true
                && detail["pair_rechecked"] == true
                && ["expected_xxh64", "observed_xxh64"].iter().all(|k| {
                    detail[*k]
                        .as_str()
                        .is_some_and(|d| d.len() == 16 && d.bytes().all(|b| b.is_ascii_hexdigit()))
                })
                && detail["ranges"].as_array().is_some_and(|a| !a.is_empty())
                && detail["expected_xxh64"] != detail["observed_xxh64"],
            "missing independent archive confirmation"
        );
        let proof = json!({"epoch":epoch,"repair_epoch":n,"at":now(),"evidence":detail,"reason":status["reason"]});
        let id = evidence(c, epoch, "confirmed_r2_corruption", &proof)?;
        put(c, &format!("merge-corruption:{epoch}"), &proof)?;
        event(
            c,
            Some(epoch),
            "confirmed_r2_corruption",
            &json!({"repair_epoch":n,"evidence":id}),
        )?;
    }
    Ok(())
}

fn blocked(c: &Connection) -> Result<bool> {
    Ok(c.query_row(
        "SELECT EXISTS(SELECT 1 FROM settings WHERE k GLOB 'merge-corruption:*' AND v <> 'null')",
        [],
        |r| r.get(0),
    )?)
}

struct Job {
    merging: bool,
    epoch: u64,
    context: String,
    activity: goal::Activity,
    handle: JoinHandle<AgentResult>,
}
enum Response {
    // Keep the response timestamp even if the controller pauses before collection.
    Chat(Box<Reply>, Option<V>, i64),
    Merge(Box<Review>),
    Evidence(V),
}
type AgentResult = std::result::Result<Response, Failure>;
#[derive(Default)]
pub(super) struct Queue {
    jobs: BTreeMap<String, Job>,
    probes: comparison::Probes,
    comparison: Option<shared::panel::Active>,
    poll: i64,
}
impl Queue {
    pub(super) fn len(&self) -> usize {
        self.jobs.len()
            + self
                .comparison
                .as_ref()
                .map_or(0, shared::panel::Active::len)
    }
    pub(super) fn join(&mut self) {
        self.probes.join();
        if let Some(active) = self.comparison.take() {
            active.join();
        }
        for j in std::mem::take(&mut self.jobs).into_values() {
            let _ = j.handle.join();
        }
    }

    pub(super) fn tick(
        &mut self,
        db: &State,
        runtime: &engine::Config,
        cfg: &agent::Config,
        cancel: &Arc<AtomicBool>,
        capacity: usize,
    ) -> Result<()> {
        self.poll_queue(
            db,
            Some((runtime, cfg)),
            capacity,
            Some(cancel),
            |n, focus, prompt, review, activity| {
                let rows = if review.is_some() {
                    inventory(db, &runtime.destination).map_err(std::io::Error::other)?
                } else {
                    vec![]
                };
                let policy = if review.is_some() && prompt["request"]["range_eligible"] == true {
                    runtime
                        .validate(db)
                        .map_err(std::io::Error::other)?
                        .worker_policy
                        .filter(|p| {
                            let view = &prompt["request"]["diagnostic_replay"];
                            p.allows(n, now())
                                && p.base_revision == cfg.revision
                                && (view["state"] == "failed"
                                    || (view["state"] == "completed"
                                        && p.allow_retired_comparisons))
                        })
                        .map(|policy| {
                            let parents = shared::retained::parents(db, runtime, &policy)?;
                            let awaiting = shared::retained::awaiting(db, runtime, &policy)?;
                            Ok::<_, anyhow::Error>(agent::review::BuildPolicy {
                                policy,
                                parents,
                                awaiting,
                            })
                        })
                        .transpose()
                        .map_err(std::io::Error::other)?
                } else {
                    None
                };
                let cfg = cfg.clone();
                let cancel = cancel.clone();
                thread::Builder::new()
                    .name(if review.is_some() {
                        format!("merge-E{n}")
                    } else {
                        format!("repair-E{n}")
                    })
                    .spawn(move || {
                        if let Some(review) = review {
                            return Ok(Response::Merge(Box::new(
                                review.advance(cfg, n, rows, policy, &cancel, &activity),
                            )));
                        }
                        if prompt["request"].get("evidence_task").is_some() {
                            activity.report("Collecting repair evidence");
                            return goal::investigate::run(
                                cfg,
                                n,
                                focus,
                                &prompt["request"],
                                &cancel,
                            )
                            .map(Response::Evidence)
                            .map_err(|_| Failure::Transient);
                        }
                        let mut prompt = prompt;
                        let opinion = escalation::consult(&mut prompt, focus, |other, request| {
                            activity.report("Checking an independent diagnosis");
                            let result =
                                goal::opinion::run(cfg.clone(), n, other, request, &cancel);
                            activity.report("Reviewing repair evidence");
                            result
                        });
                        if cancel.load(Ordering::Acquire) {
                            return Err(Failure::Cancelled);
                        }
                        goal::run(cfg, n, focus, prompt, cancel, activity)
                            .map(|r| Response::Chat(Box::new(r), opinion, now()))
                    })
            },
        )
    }

    #[cfg(test)]
    fn poll_with(
        &mut self,
        db: &State,
        runtime: Option<(&engine::Config, &agent::Config)>,
        capacity: usize,
        launch: impl Fn(
            u64,
            Focus,
            V,
            Option<Review>,
            goal::Activity,
        ) -> std::io::Result<JoinHandle<AgentResult>>,
    ) -> Result<()> {
        self.poll_queue(db, runtime, capacity, None, launch)
    }

    fn poll_queue(
        &mut self,
        db: &State,
        runtime: Option<(&engine::Config, &agent::Config)>,
        capacity: usize,
        cancel: Option<&Arc<AtomicBool>>,
        launch: impl Fn(
            u64,
            Focus,
            V,
            Option<Review>,
            goal::Activity,
        ) -> std::io::Result<JoinHandle<AgentResult>>,
    ) -> Result<()> {
        if now() < self.poll || db.paused()? || get::<bool>(&db.conn, "drain")?.unwrap_or(false) {
            return Ok(());
        }
        self.poll = now() + 5;
        let finished: Vec<_> = self
            .jobs
            .iter()
            .filter(|(_, j)| j.handle.is_finished())
            .map(|(k, _)| k.clone())
            .collect();
        for id in finished {
            let j = self.jobs.remove(&id).unwrap();
            let reply = j.handle.join().unwrap_or(Err(Failure::Protocol));
            if let Err(error) = finish(
                db,
                runtime,
                j.epoch,
                &id,
                &j.context,
                reply,
                j.activity.take(),
            ) {
                // A stale evidence chain must never release a lane. Reconcile
                // a failed save under this same controller on the next pass.
                finish(
                    db,
                    runtime,
                    j.epoch,
                    &id,
                    &j.context,
                    Err(Failure::Session),
                    None,
                )?;
                return Err(error);
            }
        }
        // Collect every completed decision before assigning comparisons or
        // a first merge. A short window absorbs staggered proposal arrivals.
        // A proposal that falls due during this scan must get a comparison
        // opportunity on the next poll before its first checks can start.
        let at = now();
        if let (Some((cfg, agent)), Some(cancel)) = (runtime, cancel) {
            shared::panel::tick(self, db, cfg, agent, cancel, capacity)?;
        }
        let mut q=db.conn.prepare("SELECT epoch,id FROM tickets WHERE result IS NULL AND json_extract(request,'$.class')!='transport'
            AND NOT EXISTS(SELECT 1 FROM epochs e JOIN settings s ON s.k='diagnostic_candidate:'||e.epoch
                WHERE e.epoch=tickets.epoch AND json_extract(e.data,'$.phase')='validate_fix')
            ORDER BY rowid")?;
        let mut open = q
            .query_map([], |r| Ok((r.get::<_, u64>(0)?, r.get::<_, String>(1)?)))?
            .collect::<rusqlite::Result<Vec<_>>>()?;
        drop(q);
        if let Some(n) = self.probes.finished()
            && !self.jobs.values().any(|j| j.epoch == n)
        {
            let current = if let Some((_, id)) = open.iter().find(|(epoch, _)| *epoch == n)
                && runtime.is_some_and(|(cfg, _)| cfg.assigned.contains(&n))
            {
                engine::diagnostic::evidence(db, n, id)?
            } else {
                None
            };
            self.probes.collect(db, current.as_ref())?;
        }
        let rechecked = recheck(&db.conn)?;
        let mut sessions = BTreeMap::new();
        for (n, id) in &open {
            let mut s = get::<Session>(&db.conn, &key(id))?.unwrap_or_default();
            let replay = diagnostic(db, *n, id)?;
            if let Some(v) = replay.as_ref()
                && runtime.is_some_and(|(cfg, _)| cfg.assigned.contains(n))
                && !self.jobs.contains_key(id)
                && s.review.is_none()
                && s.status != INTERVENTION
            {
                self.probes.start(&db.conn, v)?;
            }
            // Publish during a long investigation without taking a decision,
            // waking the lane or counting an agent message as replay progress.
            if let Some(job) = self.jobs.get(id)
                && let Some(update) = job.activity.take()
                && s.activity.as_ref() != Some(&update)
                && s.generation == Some(db.generation)
                && job.epoch == *n
                && job.context == s.context
                && s.diagnostic == replay.as_ref().and_then(marker)
                && repair::lane_incident(db, *n, id)?.is_some()
            {
                s.activity = Some(update);
                db.transaction(|c| put(c, &key(id), &s))?;
            }
            let waiting = s.waiting_on(replay.as_ref());
            s.wake(replay.as_ref());
            s.recheck_paced(rechecked);
            let due = if !waiting
                && !self.jobs.contains_key(id)
                && let Some((cfg, _)) = runtime
                && let Some(fix) = cfg.replay.worker_repairs.get(n)
            {
                s.worker_due(db, *n, id, fix, &cfg.ownership.sha256)?
            } else {
                s.due
            };
            let due = if runtime.is_some()
                && !waiting
                && s.evidence_due(at)
                && shared::available(db, *n, id)?
            {
                due.min(at)
            } else {
                due
            };
            sessions.insert(id.clone(), (s, replay, waiting, due));
        }
        // Keep coordination independent of dispatch priority.
        let peers = open.clone();
        open.sort_by_key(|(_, id)| sessions[id].3);
        let mut policy = None;
        if let Some((cfg, agent)) = runtime {
            let ready: BTreeSet<_> = open
                .iter()
                .filter_map(|(n, id)| {
                    let (s, _, waiting, due) = &sessions[id];
                    (!waiting
                        && *due <= at
                        && s.generation.is_none()
                        && s.vote.is_some()
                        && cfg.assigned.contains(n)
                        && !cfg.replay.worker_repairs.contains_key(n)
                        && s.review
                            .as_ref()
                            .is_some_and(|r| r.state["status"] == "planned"))
                    .then_some(*n)
                })
                .collect();
            if !ready.is_empty() && (peers.len() > 1 || !cfg.replay.worker_repairs.is_empty()) {
                policy = serde_json::from_slice::<engine::Release>(&cfg.ownership.read()?)?
                    .worker_policy;
                if let Some(grant) = &policy
                    && grant.base_revision == agent.revision
                    && ready.len() > 1
                {
                    db.transaction(|_| shared::prefer_builder(db, cfg, grant, &ready, &mut open))?;
                }
            }
        }
        let mut busy: BTreeSet<_> = self.jobs.values().map(|j| j.epoch).collect();
        for (n, id) in &open {
            let n = *n;
            let (s, replay, waiting, due) = sessions.get_mut(id).unwrap();
            if *waiting
                || busy.contains(&n)
                || s.generation == Some(db.generation)
                || (s.generation.is_none() && *due > at)
                || runtime.is_some_and(|(r, _)| !r.assigned.contains(&n))
            {
                continue;
            }
            if s.status == INTERVENTION {
                if recheck(&db.conn)? <= s.recheck {
                    continue;
                }
                s.failures = 0;
                s.repeated = 0;
            }
            let Some(incident) = repair::lane_incident(db, n, id)? else {
                continue;
            };
            let queued = get::<V>(&db.conn, &format!("repair:{id}"))?.unwrap_or_default();
            if !queued["ready"].is_null() || queued["running"] == db.generation {
                continue;
            }
            let epoch = db.epoch(n)?;
            if epoch.held || epoch.imported {
                continue;
            }
            let can_hand_back = idle(&epoch, replay.as_ref());
            if let Some(status) = away(db, &epoch)? {
                s.next(status);
                s.due = now() + 60;
                db.transaction(|c| put(c, &key(id), &s))?;
                continue;
            }
            if !incident["exhausted"].is_null() && s.review.is_none() {
                // A resource incident needs a verified new fit, not a code
                // patch. Reuse the exact same one-shot grant and drain gates.
                s.next("waiting for capacity");
                s.capacity_only = true;
                s.repair_eta = None;
                s.due = now() + 60;
                db.transaction(|c| {
                    put(c, &key(id), &s)?;
                    if can_hand_back
                        && let Some((cfg, _)) = runtime
                        && let Some(basis) = repair::retry_basis(db, cfg, n, id)?
                        && repair::request_retry(
                            db,
                            cfg,
                            n,
                            id,
                            basis["id"].as_str().context("capacity token")?,
                            basis["restart_stage"]
                                .as_bool()
                                .context("missing stage policy")?,
                        )?
                    {
                        s.status = "capacity restored".into();
                        put(c, &key(id), &s)?;
                        event(c, Some(n), "capacity_retry_checked", &basis)?;
                    }
                    Ok(())
                })?;
                continue;
            }
            // A proposal can predate a binding or a restart. Leave any
            // issued write with its original owner for reconciliation.
            let enrollment_block = match (runtime, &s.review) {
                (Some((cfg, _)), Some(review)) => shared::enrollment_block(cfg, n, review)?,
                _ => None,
            };
            if let Some(reason) = enrollment_block
                && let Some(review) = s.review.as_mut()
                && review.commit_pin().is_none()
            {
                review.state = json!({"status":"rejected","reason":reason});
                s.vote = None;
                s.next("worker already enrolled");
                s.activity = Some(reason.into());
                db.transaction(|c| put(c, &key(id), &s))?;
                continue;
            }
            // Verifying a committed merge does not consume a model slot.
            if let Some((cfg, _)) = runtime
                && s.review.is_some()
                && s.vote.is_some()
                && !blocked(&db.conn)?
                && shared::reuse(db, cfg, policy.as_ref(), &peers, n, id, s)?
            {
                continue;
            }
            if self.len() >= capacity {
                if s.status.is_empty() {
                    s.status = "assigned".into();
                    db.transaction(|c| put(c, &key(id), &s))?;
                }
                continue;
            }
            // Time proximity does not establish a common failure. Keep all
            // model turns private to one epoch, including proposal wording.
            if s.turns == 0 && !incident["reader_sha256"].is_null() {
                s.focus = Focus::Delivery
            }
            let covered = release_covers(db, runtime, n, id, &s.review)?;
            if covered == Some(false)
                && let Some(review) = s.review.as_mut()
            {
                review.state["status"] = json!("rejected");
                review.state["reason"] = json!("a later release changed the repair");
            }
            let cleared = covered == Some(true);
            if !cleared
                && s.review
                    .as_ref()
                    .is_some_and(|r| r.state["status"] == "merged")
            {
                // Merge provenance is already verified. A later API outage
                // must not erase it or prevent checking the local release.
                s.next("merged, awaiting release");
                s.due = now() + 300;
                db.transaction(|c| put(c, &key(id), &s))?;
                continue;
            }
            if let Some(review) = s.review.as_mut()
                && !cleared
                && review.state["status"] != "rejected"
                && review.needs_checks()
            {
                if blocked(&db.conn)? || self.jobs.values().any(|j| j.merging) {
                    continue;
                }
                if s.merge_context != Some(merge_context(id, &incident, replay.as_ref())?)
                    || !goal::source_allowed(&incident)
                {
                    review.state = json!({"status":"rejected","reason":"repair evidence changed"});
                } else if let Some((cfg, _)) = runtime {
                    let wait = if inventory(db, &cfg.destination)?.len() < 3 {
                        Some("waiting for verified R2 samples")
                    } else if !engine::merge_capacity(db, cfg)? {
                        Some("waiting for merge capacity")
                    } else {
                        None
                    };
                    if let Some(label) = wait {
                        s.next(label);
                        s.activity = Some(label.to_string());
                        s.due = now() + 60;
                        db.transaction(|c| put(c, &key(id), &s))?;
                        continue;
                    }
                    // Stored with the poll request before any background work.
                    review.start_checks();
                }
            }
            let inspect = s
                .review
                .clone()
                .filter(|r| !cleared && r.state["status"] != "rejected");
            let merging = inspect.is_some();
            if merging && (self.jobs.values().any(|j| j.merging) || blocked(&db.conn)?) {
                continue;
            }
            let basis = if cleared && can_hand_back {
                runtime
                    .map(|(cfg, _)| repair::retry_basis(db, cfg, n, id))
                    .transpose()?
                    .flatten()
            } else {
                None
            };
            let scheduled = s.review_due(
                now(),
                basis.as_ref(),
                runtime.and_then(|(cfg, _)| cfg.replay.worker_repairs.get(&n)),
            );
            let mut request = json!({"epoch":n,"role":"controller","incident":incident,"nearby":[],
                "runtime_selection":if inspect.is_none() { repair::lane_selection(db, n, id) } else { None },
                "retry_basis":basis,"pull_request":s.review.as_ref().map(Review::summary),
                "review_only":inspect.is_some(),"capacity_pressure":can_hand_back && pressure(db)?,"source_focus":s.focus,
                "turn":s.turns+1,"cycle":s.decisions+1,"previous_status":s.status});
            if merging
                && s.vote.is_some()
                && let Some((cfg, _)) = runtime
                && shared::check_assignment(db, cfg, n, id, s)?
            {
                request["range_eligible"] = json!(true);
            }
            if let Some(view) = replay.take() {
                if inspect.is_none()
                    && let Some(inputs) =
                        engine::diagnostic::comparison(db, &epoch, id, &incident, &view)
                {
                    request["replay_inputs"] = inputs;
                }
                request["diagnostic_replay"] = view;
            }
            let revision = runtime.map(|(runtime, agent)| {
                (agent.revision.as_str(), runtime.ownership.sha256.as_str())
            });
            if !merging {
                if !s.focus.available(n, &request) {
                    s.focus = Focus::Replay;
                }
                request["source_focus"] = json!(s.focus);
            }
            let immediate = if !merging
                && can_hand_back
                && let Some(runtime) = runtime
            {
                match s.prepare_evidence(db, &epoch, id, runtime, &mut request) {
                    Ok(ready) => ready,
                    Err(_) => {
                        db.transaction(|c| {
                            s.block_evidence(c, n, id)?;
                            put(c, &key(id), &s)
                        })?;
                        continue;
                    }
                }
            } else {
                false
            };
            // Early polls may only dispatch the original evidence task or
            // its direct follow-up. Keep all normal deadlines intact.
            if !scheduled && !immediate {
                continue;
            }
            let collecting = request.get("evidence_task").is_some();
            if !immediate && s.defer_review(&request, revision, rechecked, now())? {
                db.transaction(|c| put(c, &key(id), &s))?;
                continue;
            }
            if !merging
                && !immediate
                && let Some(suggested) = s.next_excerpt(n, &request)
            {
                s.focus = suggested;
                request["source_focus"] = json!(s.focus);
            }
            let prompt = db.transaction(|c| {
                if merging && s.vote.is_some()
                    && let Some((cfg,_)) = runtime
                    && s.review.as_ref().is_some_and(|r| r.state["status"]=="planned") {
                    shared::started(db,cfg,&peers,n)?;
                }
                if collecting {
                    event(c,Some(n),"lane_evidence_assigned",&json!({
                        "ticket":id,"scope":request["evidence_task"]["scope"],"kind":request["evidence_task"]["kind"],
                        "focus":s.focus, "turn":s.turns+1}))?;
                } else if !merging && !immediate && can_hand_back {
                    s.reserve_opinion(id, n, revision, &mut request)?;
                }
                if let Some(review) = request.get("second_opinion") {
                    event(c, Some(n), "lane_opinion_reserved", review)?;
                }
                chat::seed(c, n)?;
                let earlier = chat::recent(c, n)?;
                let entry = chat::append(c, n, request.clone())?;
                s.note_worker_request(&request, revision.map(|(_, pin)| pin));
                s.context = sha(serde_json::to_vec(&request)?);
                s.turns += 1;
                s.generation = Some(db.generation);
                s.status = if collecting {
                    s.activity=Some("Collecting repair evidence".into());
                    investigation::COLLECTING
                } else if inspect.is_some() && enrollment_block.is_some() {
                    // permit() only allows "checking merge". An uncertain
                    // writer may fetch and confirm its commit, never push.
                    RECONCILE_ONLY
                } else if inspect.is_some() {
                    "checking merge"
                } else {
                    "working"
                }
                .into();
                // An advancing goal has no expiry. The in-process job and
                // per-epoch file lock fence resumption after a restart.
                s.due = 0;
                s.offload_until = 0;
                s.offload_generation = None;
                put(c, &key(id), &s)?;
                event(
                    c,
                    Some(n),
                    "lane_agent_started",
                    &json!({"ticket":id,"turn":s.turns,"context":s.context}),
                )?;
                Ok(json!({"request":request,"history":earlier,"entry":entry,
                    "prior_activity":s.activity.as_deref().and_then(goal::activity_text)}))
            })?;
            busy.insert(n);
            let activity = goal::Activity::default();
            match launch(n, s.focus, prompt, inspect, activity.clone()) {
                Ok(handle) => {
                    self.jobs.insert(
                        id.clone(),
                        Job {
                            merging,
                            epoch: n,
                            context: s.context.clone(),
                            activity,
                            handle,
                        },
                    );
                }
                Err(_) => finish(db, runtime, n, id, &s.context, Err(Failure::Start), None)?,
            }
        }
        Ok(())
    }
}

fn release_covers(
    db: &State,
    runtime: Option<(&engine::Config, &agent::Config)>,
    n: u64,
    ticket: &str,
    review: &Option<Review>,
) -> Result<Option<bool>> {
    let Some(review) = review else {
        return Ok(Some(true));
    };
    let Some((runtime, cfg)) = runtime else {
        return Ok(None);
    };
    if review.state["status"] != "merged" {
        return Ok(None);
    }
    let release = runtime.validate(db)?;
    // Only a worker review may cite its own separately enrolled Git revision.
    let revision = match runtime.replay.worker_repairs.get(&n) {
        Some(fix)
            if review.repairs_worker()
                && fix.ticket_sha256 == engine::diagnostic::ticket_digest(db, n, ticket)? =>
        {
            if review.state["merge"] == fix.source_revision
                && engine::auto_worker_included(db, n, fix, &sha(serde_json::to_vec(review)?))?
            {
                return Ok(Some(true));
            }
            &fix.source_revision
        }
        _ => &release.source_revision,
    };
    Ok(review.in_release(cfg, revision, n))
}

fn finish(
    db: &State,
    runtime: Option<(&engine::Config, &agent::Config)>,
    n: u64,
    id: &str,
    context: &str,
    reply: AgentResult,
    activity: Option<String>,
) -> Result<()> {
    db.transaction(|c| {
        let mut s = get::<Session>(c, &key(id))?.context("missing agent session")?;
        if s.generation != Some(db.generation) || s.context != context {
            return Ok(());
        }
        let history = chat::export(c, n)?;
        let request = &history.last().context("missing conversation")?["body"]["message"];
        ensure!(
            sha(serde_json::to_vec(request)?) == context,
            "repair request changed"
        );
        let epoch = db.epoch(n)?;
        let replay = diagnostic(db, n, id)?;
        let can_hand_back = idle(&epoch, replay.as_ref());
        // Progress can advance during an investigation. A launch or drain
        // supersedes the decision and wakes the same ticket on this poll.
        let unchanged = same_diagnostic(replay.as_ref(), request);
        let current = unchanged
            && repair::lane_incident(db, n, id)?.as_ref() == request.get("incident")
            && !db.paused()?
            && !get::<bool>(c, "drain")?.unwrap_or(false)
            && away(db, &epoch)?.is_none()
            && runtime.is_none_or(|(r, _)| r.assigned.contains(&n));
        // Revalidate the primary follow-up under the same assignment as the
        // specialist. The request preserves the optional manifest projection.
        let collecting = request.get("evidence_task").is_some();
        let scoped = collecting || request.get("investigation_scope").is_some();
        let scope = if scoped
            && current
            && can_hand_back
            && !epoch.held
            && !epoch.imported
            && epoch.phase == Phase::Repair
            && shared::available(db, n, id)?
            && get::<i64>(c, GENERATION)? == Some(db.generation)
            && get::<i64>(c, "generation")? == Some(db.generation)
            && let Some((cfg, agent)) = runtime
        {
            let rev = agent.revision.as_str();
            let pin = investigation::scope(id, (rev, cfg.ownership.sha256.as_str()), request)?;
            (request["investigation_scope"] == pin
                && !matches!(&reply, Ok(Response::Chat(answer, ..)) if answer.revision != rev))
            .then_some((rev, pin))
        } else {
            None
        };
        let drift = scope.is_some() && s.check_evidence(db, &epoch, id, request).is_err();
        let current = current && (!scoped || (scope.is_some() && !drift));
        let mut message = json!({"epoch":n,"role":"agent","context":context,"turn":s.turns});
        if current {
            // A disposition can supersede a final, not-yet-polled update.
            let update = match &reply {
                Ok(Response::Chat(answer, ..)) => answer.decision.activity.clone().or(activity),
                _ => activity,
            };
            if let Some(update) = update {
                s.activity = Some(update);
            }
        }
        let worker_prompt = s.worker_prompt.take();
        if drift {
            s.block_evidence(c, n, id)?;
            message["role"] = json!("controller");
        } else if collecting {
            s.finish_evidence(
                c,
                request,
                &mut message,
                scope.as_ref().map(|(r, p)| (*r, p.as_str())),
                &reply,
            )?;
        } else if scoped && !current {
            // A stale primary cannot consume the review, cast a ballot or
            // influence the next turn's focus and failure counters.
            s.next("stale evidence review");
            s.repair_eta = None;
            message["role"] = json!("controller");
        } else if let Ok(Response::Merge(review)) = &reply {
            ensure!(
                request["review_only"] == true && s.review.is_some(),
                "unexpected merge result"
            );
            alert(c, n, &review.state)?;
            let status = review.summary();
            let (label, delay) = match status["status"].as_str() {
                Some("awaiting_access") => ("needs SSH agent", 300),
                Some("tested") => ("tested, ready to push", 1),
                Some("waiting_release") => ("waiting for preceding worker release", 30),
                Some("waiting_inventory") => ("waiting for verified R2 samples", 60),
                Some("contended") => ("branch advanced, retesting", 5),
                Some("corruption") => ("R2 corruption, merge blocked", 300),
                Some("legacy_review") => ("legacy PR needs review", 1800),
                Some("timeout") => ("merge check timed out", 60),
                Some("rejected") => ("merge needs revision", 5),
                Some("merged") => ("merged, awaiting release", 300),
                _ => ("retrying merge check", 120),
            };
            s.next(label);
            s.activity = Some(status["stage"].as_str().unwrap_or(label).to_owned());
            s.due = now() + delay;
            s.review = Some((**review).clone());
            message["role"] = json!("controller");
            message["pull_request"] = status;
        } else if let Ok(Response::Chat(answer, opinion, received)) = &reply {
            let revision = runtime.map(|(r, a)| (a.revision.as_str(), r.ownership.sha256.as_str()));
            s.count_block(id, revision, request, current && can_hand_back, answer)?;
            if let Some(review) = request.get("second_opinion") {
                message["independent_advice"] = json!(opinion);
                event(
                    c,
                    Some(n),
                    "lane_opinion_returned",
                    &json!({
                        "scope":review["scope"],"available":opinion.is_some(),"current":current
                    }),
                )?;
            }
            message["reply"] = json!(answer);
            if current && let Some(track) = &mut s.investigation {
                track.primary_reviewed(request);
            }
            s.record_review(current, answer, now());
            let source = s.focus;
            s.decisions += 1;
            s.repair_eta = if current
                && request["review_only"] == false
                && request["cycle"] == s.decisions
                && revision.is_none_or(|(r, _)| answer.revision == r)
                && answer.goal_status == "blocked"
                && answer.decision.outcome != Outcome::ResolvedRetry
                && let Some(seconds) = answer.decision.repair_seconds
                && let Some(ready_at) = received.checked_add(seconds)
                && let Ok(ticket_sha256) = engine::diagnostic::ticket_digest(db, n, id)
            {
                Some(RepairEstimate {
                    ticket_sha256,
                    decision: s.decisions,
                    estimated_at: *received,
                    ready_at,
                })
                .filter(|eta| eta.current(s.decisions, now()))
            } else {
                None
            };
            s.provider_delay = 0;
            s.provider_resume = 0;
            let signature = sha(serde_json::to_vec(&answer.decision)?);
            s.repeated = if s.last_answer == signature {
                s.repeated.saturating_add(1)
            } else {
                0
            };
            s.last_answer = signature;
            s.focus = answer.decision.focus;
            s.failures = 0;
            let proposal = (current
                && source.available(n, request)
                && goal::source_allowed(&request["incident"]))
            .then(|| Review::new(source, answer))
            .flatten();
            if !current {
                s.next("stale response")
            } else if let Some((cfg, _)) = runtime
                && let Some(review) = &proposal
                && let Some(reason) = shared::enrollment_block(cfg, n, review)?
            {
                // Keep the enrolled receipt for release checks. A competing
                // edit withdraws consent to share it within this family.
                s.worker_dissent = s.vote.is_some()
                    && s.review.as_ref().and_then(|r| r.shared_key(n)) != review.shared_key(n);
                s.next("worker already enrolled");
                s.activity = Some(reason.into());
                message["merge_declined"] = json!(reason);
            } else if let Some(review) = proposal {
                s.worker_dissent = false;
                s.merge_context = Some(merge_context(id, &request["incident"], replay.as_ref())?);
                let individual = request["diagnostic_replay"]["state"] == "completed";
                let enabled = if individual
                    && review.shared_key(n).is_some()
                    && let Some((cfg, agent)) = runtime
                {
                    // Do not run host preflight inside this transaction. Verify
                    // the active file here, then revalidate before building.
                    let grant: engine::Release = serde_json::from_slice(&cfg.ownership.read()?)?;
                    grant.worker_policy.is_some_and(|policy| {
                        policy.allow_retired_comparisons
                            && policy.allows(n, now())
                            && policy.base_revision == agent.revision
                            && policy.base_worker_sha256 == request["incident"]["worker_sha256"]
                    })
                } else {
                    !individual
                };
                s.vote = if enabled {
                    shared::cast(
                        db,
                        n,
                        id,
                        &review,
                        answer,
                        s.merge_context.as_deref().unwrap(),
                        request,
                    )?
                } else {
                    None
                };
                s.review = Some(review);
                s.next("preparing merge");
                s.due = if let Some(ballot) = &s.vote
                    && request["diagnostic_replay"]["state"] == "failed"
                {
                    shared::panel::due(c, n, ballot, now())?
                } else {
                    now() + 5
                };
            } else {
                match answer.decision.outcome {
                    Outcome::RequestMoreTime => s.next("continuing"),
                    Outcome::ResetGoal => {
                        // A stalled goal gets a prompt reset. Repeated requests
                        // can otherwise loop on the same unavailable evidence.
                        s.next(RESETTING);
                        s.due = if request["previous_status"] == RESETTING {
                            s.due.min(now() + 300)
                        } else {
                            now() + 5
                        };
                    }
                    Outcome::OffloadForCapacity
                        if can_hand_back
                            && !runtime.is_some_and(|(cfg, _)| {
                                cfg.replay.worker_repairs.contains_key(&n)
                            })
                            && request["capacity_pressure"] == true
                            && pressure(db)? =>
                    {
                        s.next("capacity offload requested");
                        s.offload_generation = Some(db.generation);
                        s.offload_until = now() + 300;
                        s.due = s.offload_until;
                    }
                    Outcome::ResolvedRetry
                        if can_hand_back
                            && answer.goal_status == "complete"
                            && request["retry_basis"]["id"] == answer.decision.basis
                            && request["retry_basis"]["restart_stage"]
                                == answer.decision.restart_stage
                            && answer.decision.advice.original.is_empty()
                            && answer.decision.advice.replacement.is_empty()
                            && release_covers(db, runtime, n, id, &s.review)? == Some(true)
                            && let Some((cfg, _)) = runtime =>
                    {
                        // Keep the original prompt only for an exact answer.
                        // A late enrollment can change the release before
                        // staging or before the final disposition transaction.
                        s.worker_prompt = worker_prompt;
                        if repair::request_retry(
                            db,
                            cfg,
                            n,
                            id,
                            &answer.decision.basis,
                            answer.decision.restart_stage,
                        )? {
                            s.worker_dissent = false;
                            s.next("returned for retry");
                            s.due = now() + 30;
                        } else {
                            s.next("handback declined");
                        }
                    }
                    _ => s.next("handback declined"),
                }
            }
            // Check for new evidence during a diagnostic even on mature
            // tickets. Leave provider and merge backoff untouched.
            if current
                && s.review.is_none()
                && let Some(deadline) = replay.as_ref().and_then(diagnostic_deadline)
                && matches!(s.status.as_str(), "continuing" | "handback declined")
            {
                let at = now();
                s.due = s.due.min(at + 300).min(deadline.max(at + 30));
            }
        } else if let Err(f) = &reply {
            s.failed(*f, current.then_some(request));
        } else {
            anyhow::bail!("unsolicited evidence response");
        }
        if unchanged && s.status != "returned for retry" {
            s.intervention(db, n)?;
        }
        if let Some(reason) = s.escalation_event() {
            event(
                c,
                Some(n),
                "lane_escalated",
                &json!({"reason":reason,"turn":s.turns}),
            )?;
        }
        message["coordinator"] = json!(s.status);
        chat::append_response(c, n, message)?;
        put(c, &key(id), &s)?;
        event(
            c,
            Some(n),
            "lane_agent_finished",
            &json!({"ticket":id,"turn":s.turns,"status":s.status,"next":s.due}),
        )
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::engine::review_fixture;

    #[test]
    fn only_corroborated_corruption_survives_restart_and_blocks_merges() -> Result<()> {
        let (_root, db, n, _) = review_fixture(None)?;
        let mut status = json!({"status":"corruption","epoch":n,"reason":"confirmed bucket checksum mismatch",
            "evidence":{"epoch":n,"expected_xxh64":"1".repeat(16),"observed_xxh64":"2".repeat(16),
             "ranges":[{"offset":500,"bytes":300,"sha256":"a".repeat(64)}],
             "public_matches_authenticated":true,"pair_rechecked":true}});
        assert!(!blocked(&db.conn)?);
        for (key, value) in [
            ("epoch", json!(n + 1)),
            ("ranges", json!([])),
            ("expected_xxh64", json!("2".repeat(16))),
            ("observed_xxh64", V::Null),
            ("public_matches_authenticated", json!(false)),
            ("pair_rechecked", json!(false)),
        ] {
            let mut changed = status.clone();
            changed["evidence"][key] = value;
            assert!(db.transaction(|c| alert(c, n, &changed)).is_err());
        }
        status["status"] = json!("unavailable");
        db.transaction(|c| alert(c, n, &status))?;
        assert!(!blocked(&db.conn)?);
        status["status"] = json!("corruption");
        db.transaction(|c| alert(c, n, &status))?;
        let opened = State::open(&db.dir, None, false)?;
        assert!(blocked(&opened.conn)?);
        let proof = get::<V>(&opened.conn, &format!("merge-corruption:{n}"))?.unwrap();
        assert_eq!(proof["evidence"], status["evidence"]);
        assert_eq!(
            opened.conn.query_row(
                "SELECT count(*) FROM events WHERE kind='confirmed_r2_corruption' AND epoch=?",
                [n],
                |r| r.get::<_, u64>(0)
            )?,
            1
        );
        Ok(())
    }

    #[test]
    fn write_permit_is_bound_to_live_agent_ticket_incident_and_generation() -> Result<()> {
        let (_root, db, n, id) = review_fixture(None)?;
        let incident = repair::lane_incident(&db, n, &id)?.unwrap();
        let r: Review =
            serde_json::from_value(json!({"base":"0".repeat(40),"original":"a".repeat(64),
            "expected":"b".repeat(64),"focus":"replay","state":{"status":"tested"},
            "advice":{"summary":"edit","next":"verify","original":"old","replacement":"new"}}))?;
        let mut s = Session {
            generation: Some(db.generation),
            status: "checking merge".into(),
            review: Some(r.clone()),
            merge_context: Some(merge_context(&id, &incident, None)?),
            ..Default::default()
        };
        let allow = || permit(&db.dir, n, &r, |_| Ok(true));
        put(&db.conn, GENERATION, &db.generation)?;
        put(&db.conn, "pause", &false)?;
        put(&db.conn, &key(&id), &s)?;
        assert!(allow()?);
        s.status = RECONCILE_ONLY.into();
        put(&db.conn, &key(&id), &s)?;
        assert!(!allow()?);
        s.status = "checking merge".into();
        put(&db.conn, &key(&id), &s)?;
        assert!(allow()?);
        assert!(!permit(&db.dir, n, &r, |_| Ok(false))?);
        let destination = crate::r2::Destination {
            account: "a".repeat(32),
            bucket: crate::r2::BUCKET.into(),
            public_origin: crate::r2::PUBLIC_ORIGIN.into(),
        };
        put(&db.conn, "inventory_at", &(now() - 1801))?;
        assert!(allow_push(&db.dir, n, &r, &destination, |_| Ok(true)).is_err());
        for setting in ["pause", "drain"] {
            put(&db.conn, setting, &true)?;
            assert!(!allow()?);
            put(&db.conn, setting, &false)?;
        }
        let running = json!({"state":"running","operation":"x","slot":3});
        let mut later = running.clone();
        later["slot"] = json!(4);
        assert_eq!(
            merge_context(&id, &incident, Some(&running))?,
            merge_context(&id, &incident, Some(&later))?
        );
        for stale in [
            merge_context(&id, &incident, Some(&running))?,
            merge_context("other", &incident, None)?,
            merge_context(&id, &json!({"changed":true}), None)?,
        ] {
            s.merge_context = Some(stale);
            put(&db.conn, &key(&id), &s)?;
            assert!(!allow()?);
        }
        s.merge_context = Some(merge_context(&id, &incident, None)?);
        s.generation = Some(db.generation - 1);
        put(&db.conn, &key(&id), &s)?;
        assert!(!allow()?);
        Ok(())
    }

    fn enqueue(db: &State, queue: &mut Queue, outcome: Outcome) -> Result<()> {
        enqueue_with_status(db, queue, outcome, "complete")
    }

    fn enqueue_with_status(
        db: &State,
        queue: &mut Queue,
        outcome: Outcome,
        status: &str,
    ) -> Result<()> {
        enqueue_reply(db, queue, outcome, status, None, now())
    }

    fn enqueue_reply(
        db: &State,
        queue: &mut Queue,
        outcome: Outcome,
        status: &str,
        repair_seconds: Option<i64>,
        received: i64,
    ) -> Result<()> {
        put(&db.conn, GENERATION, &db.generation)?;
        put(&db.conn, "pause", &false)?;
        queue.poll = 0;
        queue.poll_with(db, None, 6, |n, _, prompt, _, _| {
            assert_eq!(prompt["request"]["incident"]["epoch"], n);
            assert!(prompt["request"]["retry_basis"].is_null());
            let reply = Reply {
                decision: goal::Decision {
                    outcome,
                    handover: None,
                    repair_seconds,
                    activity: Some("Checking frame order".into()),
                    restart_stage: false,
                    basis: if outcome == Outcome::ResolvedRetry {
                        "b".repeat(64)
                    } else {
                        String::new()
                    },
                    focus: Focus::Response,
                    advice: agent::Advice {
                        summary: "Frame mismatch".into(),
                        next: "Trace response".into(),
                        original: "".into(),
                        replacement: "".into(),
                    },
                },
                thread: uuid::Uuid::new_v4(),
                revision: "1".repeat(40),
                file: "test".into(),
                source_sha256: "2".repeat(64),
                candidate_sha256: None,
                check: "analysis".into(),
                comments: vec![],
                goal_status: status.into(),
            };
            Ok(thread::spawn(move || {
                Ok(Response::Chat(Box::new(reply), None, received))
            }))
        })?;
        assert_eq!(queue.len(), 1);
        while !queue.jobs.values().next().unwrap().handle.is_finished() {
            thread::yield_now()
        }
        Ok(())
    }

    fn collect(db: &State, queue: &mut Queue) -> Result<()> {
        queue.poll = 0;
        queue.poll_with(db, None, 6, |_, _, _, _, _| {
            panic!("duplicate repair session")
        })
    }

    #[test]
    fn repair_eta_keeps_its_original_clock_and_never_changes_the_handback() -> Result<()> {
        let (_root, db, n, ticket) = review_fixture(None)?;
        let mut q = Queue::default();
        let epoch = db.epoch(n)?;
        let at = now() - 90;
        enqueue_reply(
            &db,
            &mut q,
            Outcome::RequestMoreTime,
            "blocked",
            Some(7200),
            at,
        )?;
        assert_eq!(repair_ready_at(&db.conn, &ticket, now())?, None);
        collect(&db, &mut q)?;
        let eta = |time| repair_ready_at(&db.conn, &ticket, time);
        assert_eq!(eta(at - 1)?, None);
        assert_eq!(eta(at)?, Some(at + 7200));
        assert_eq!(eta(at + 7199)?, Some(at + 7200));
        assert_eq!(eta(at + 7200)?, None);
        assert_eq!(db.epoch(n)?, epoch);
        let history = chat::export(&db.conn, n)?;
        assert!(!serde_json::to_string(&history)?.contains("repair_seconds"));
        let mut session = get::<Session>(&db.conn, &key(&ticket))?.unwrap();
        assert_eq!(session.status, "continuing");
        assert!(session.due < at + 7200);
        let signature = session.last_answer.clone();
        let dir = db.dir.clone();
        drop(db);
        let db = State::open(&dir, None, true)?;
        assert_eq!(
            repair_ready_at(&db.conn, &ticket, at + 3600)?,
            Some(at + 7200)
        );
        session.due = 0;
        put(&db.conn, &key(&ticket), &session)?;
        enqueue_with_status(&db, &mut q, Outcome::RequestMoreTime, "blocked")?;
        collect(&db, &mut q)?;
        assert_eq!(repair_ready_at(&db.conn, &ticket, now())?, None);
        let stored = get::<Session>(&db.conn, &key(&ticket))?.unwrap();
        assert_eq!(stored.last_answer, signature);
        assert_eq!(stored.repeated, 1);
        assert!(stored.repair_eta.is_none());
        Ok(())
    }

    #[test]
    fn repair_eta_requires_a_fresh_assessment_of_the_same_open_ticket() -> Result<()> {
        let (_root, db, _, ticket) = review_fixture(None)?;
        let mut q = Queue::default();
        let at = now();
        enqueue_reply(
            &db,
            &mut q,
            Outcome::RequestMoreTime,
            "blocked",
            Some(goal::MAX_REPAIR_SECONDS),
            at,
        )?;
        collect(&db, &mut q)?;
        let eta = |time| repair_ready_at(&db.conn, &ticket, time);
        assert_eq!(
            eta(at + ESTIMATE_MAX_AGE)?,
            Some(at + goal::MAX_REPAIR_SECONDS)
        );
        assert_eq!(eta(at + ESTIMATE_MAX_AGE + 1)?, None);
        let k = key(&ticket);
        let original = get::<V>(&db.conn, &k)?.unwrap();
        for (path, bad) in [
            ("/repair_eta/decision", json!(2)),
            ("/repair_eta/ticket_sha256", json!(sha("foreign"))),
            ("/repair_eta/estimated_at", json!(at + 1)),
            ("/repair_eta/estimated_at", json!(i64::MIN)),
            ("/repair_eta/ready_at", json!(i64::MAX)),
            ("/repair_eta/ready_at", json!(at)),
            ("/repair_eta/ready_at", json!("tomorrow")),
            ("/repair_eta", V::Null),
            ("/repair_eta", json!([30])),
        ] {
            let mut row = original.clone();
            *row.pointer_mut(path).unwrap() = bad;
            put(&db.conn, &k, &row)?;
            assert_eq!(eta(at)?, None, "{path}");
            let loaded = get::<Session>(&db.conn, &k)?.unwrap();
            assert_eq!(loaded.status, "continuing");
        }
        put(&db.conn, &k, &original)?;
        db.conn.execute(
            "UPDATE tickets SET request=request||' ' WHERE id=?",
            [&ticket],
        )?;
        assert_eq!(eta(at)?, None);
        db.conn.execute(
            "UPDATE tickets SET request=rtrim(request), result='{}' WHERE id=?",
            [&ticket],
        )?;
        assert_eq!(eta(at)?, None);
        Ok(())
    }

    #[test]
    fn stale_agent_answer_cannot_supply_an_estimate() -> Result<()> {
        let (_root, db, n, ticket) = review_fixture(None)?;
        let mut q = Queue::default();
        enqueue_reply(
            &db,
            &mut q,
            Outcome::RequestMoreTime,
            "blocked",
            Some(1800),
            now(),
        )?;
        let mut e = db.epoch(n)?;
        e.held = true;
        db.save(&mut e, "operator hold")?;
        collect(&db, &mut q)?;
        let s = get::<Session>(&db.conn, &key(&ticket))?.unwrap();
        assert_eq!(s.status, "stale response");
        assert!(s.repair_eta.is_none());
        assert_eq!(repair_ready_at(&db.conn, &ticket, now())?, None);
        Ok(())
    }

    #[test]
    fn activity_is_live_ticket_scoped_and_durable_without_advancing_the_agent() -> Result<()> {
        let (_root, db, n, id) = review_fixture(None)?;
        put(&db.conn, "pause", &false)?;
        let mut queue = Queue::default();
        let (tx, rx) = std::sync::mpsc::channel();
        let wait = std::cell::Cell::new(Some(rx));
        queue.poll_with(&db, None, 1, |_, _, prompt, _, _| {
            assert!(prompt["prior_activity"].is_null());
            let rx = wait.take().unwrap();
            Ok(thread::spawn(move || {
                let _ = rx.recv();
                Err(Failure::Transient)
            }))
        })?;
        let update = queue.jobs[&id].activity.clone();
        let before = get::<V>(&db.conn, &key(&id))?.unwrap();
        assert!(before.get("activity").is_none());
        let history = chat::export(&db.conn, n)?;
        update.report("Checking replay counters");
        collect(&db, &mut queue)?;
        let mut saved = get::<V>(&db.conn, &key(&id))?.unwrap();
        assert_eq!(
            saved.as_object_mut().unwrap().remove("activity"),
            Some(json!("Checking replay counters"))
        );
        assert_eq!(saved, before);
        assert_eq!(chat::export(&db.conn, n)?, history);
        assert!(label(&db.conn, "other")?.is_none());
        let old = std::mem::take(&mut queue.jobs.get_mut(&id).unwrap().context);
        update.report("Foreign update");
        collect(&db, &mut queue)?;
        queue.jobs.get_mut(&id).unwrap().context = old;
        assert_eq!(
            label(&db.conn, &id)?.unwrap().activity.as_deref(),
            Some("Checking replay counters")
        );
        update.report("Waiting for replay");
        tx.send(())?;
        while !queue.jobs[&id].handle.is_finished() {
            thread::yield_now()
        }
        // A transient provider failure may schedule an immediate retry.
        queue.poll = 0;
        queue.poll_with(&db, None, 0, |_, _, _, _, _| panic!("unexpected retry"))?;
        let dir = db.dir.clone();
        drop(db);
        let db = State::open(&dir, None, true)?;
        assert_eq!(
            label(&db.conn, &id)?.unwrap().activity.as_deref(),
            Some("Waiting for replay")
        );
        assert_eq!(explain(&db, n)?.unwrap()["session"]["decisions"], 0);
        Ok(())
    }

    #[test]
    fn messaging_loop_waits_for_diagnostic_transition_across_restarts() -> Result<()> {
        let mut s = Session {
            generation: Some(3),
            decisions: 4,
            failures: 2,
            provider_resume: now() + 60,
            ..Default::default()
        };
        let mut replay = json!({"operation":"a","state":"running","slot":10});
        s.failed(
            Failure::MessagingLoop,
            Some(&json!({"diagnostic_replay":replay})),
        );
        let mut s: Session = serde_json::from_value(serde_json::to_value(s)?)?;
        assert_eq!(s.status, WAITING_ON_DIAGNOSTIC);
        assert_eq!((s.generation, s.decisions, s.failures), (None, 4, 2));
        replay["slot"] = json!(200);
        s.due = 0;
        assert!(s.waiting_on(Some(&replay)));
        let mut next = replay.clone();
        next["operation"] = json!("b");
        assert!(!s.waiting_on(Some(&next)));
        replay["state"] = json!("completed");
        assert!(!s.waiting_on(Some(&replay)));
        s.wake(Some(&replay));
        assert_eq!(s.due, s.provider_resume);
        assert_eq!(s.diagnostic, marker(&replay));
        let request = json!({"diagnostic_replay":replay,"retry_basis":null});
        for diagnostic in [None, Some(&replay)] {
            let mut retry = Session::default();
            retry.failed(Failure::MessagingLoop, diagnostic.map(|_| &request));
            assert_eq!((retry.failures, retry.decisions), (1, 0));
            assert!(retry.due > now() && !retry.waiting_on(diagnostic));
        }
        Ok(())
    }

    #[test]
    fn blocked_messaging_does_not_accelerate_review_of_an_unchanged_success() -> Result<()> {
        let replay = json!({"operation":"finished","state":"completed"});
        let request = json!({"diagnostic_replay":replay,"retry_basis":null});
        let mut s = Session {
            decisions: 141,
            generation: Some(120),
            diagnostic: marker(&replay),
            last_answer: sha("prior decision"),
            ..Default::default()
        };
        let at = now();
        s.failed(Failure::MessagingLoop, Some(&request));
        assert_eq!((s.failures, s.decisions, s.generation), (1, 141, None));
        assert!((at + 1800..=now() + 1800).contains(&s.due));
        let mut resumed: Session = serde_json::from_value(serde_json::to_value(&s)?)?;
        resumed.wake(Some(&replay));
        assert_eq!(resumed.due, s.due);
        assert!(!resumed.waiting_on(Some(&replay)));
        // Repeated failures still count toward operator intervention.
        resumed.failures = 15;
        resumed.failed(Failure::MessagingLoop, Some(&request));
        assert_eq!(resumed.failures, 16);
        resumed.wake(Some(&json!({"operation":"new","state":"running"})));
        assert_eq!(resumed.due, 0);
        assert!(resumed.last_answer.is_empty());
        Ok(())
    }

    #[test]
    fn first_review_retry_grant_and_other_failures_keep_their_short_retry() {
        let replay = json!({"operation":"finished","state":"completed"});
        let request = json!({"diagnostic_replay":replay,"retry_basis":null});
        let granted = json!({"diagnostic_replay":replay,"retry_basis":{"id":sha("grant")}});
        for (prior, failure, current) in [
            ("", Failure::MessagingLoop, Some(&request)),
            ("answer", Failure::MessagingLoop, Some(&granted)),
            ("answer", Failure::MessagingLoop, None),
            ("answer", Failure::Protocol, Some(&request)),
        ] {
            let mut s = Session {
                decisions: 141,
                diagnostic: marker(&replay),
                last_answer: prior.into(),
                ..Default::default()
            };
            let at = now();
            s.failed(failure, current);
            assert!((at + 60..=now() + 60).contains(&s.due));
            assert_eq!(s.failures, 1);
        }
    }

    #[test]
    fn verified_deployment_wakes_a_waiting_agent_once_and_respects_provider_delay() -> Result<()> {
        let mut replay =
            json!({"operation":"op","state":"failed","finalized_position":{"slot":123}});
        let mut session = Session {
            diagnostic: marker(&replay),
            provider_resume: now() + 30,
            due: now() + 1800,
            ..Default::default()
        };
        let queued = session.due;
        session.wake(Some(&replay));
        assert_eq!(session.due, queued);
        replay["finalized_position"]["loader"] = json!({"instruction":"DeployWithMaxDataLen"});
        session.wake(Some(&replay));
        assert_eq!(session.due, session.provider_resume);
        session.due = queued;
        let mut resumed: Session = serde_json::from_value(serde_json::to_value(&session)?)?;
        resumed.wake(Some(&replay));
        assert_eq!(resumed.due, queued);
        Ok(())
    }

    #[test]
    fn repair_thread_receives_replay_inputs_without_changing_retry_or_merge_evidence() -> Result<()>
    {
        let (_root, db, e, ticket, old, order, _) = engine::diagnostic::closed_status_fixture()?;
        let mut q = Queue::default();
        let incident = repair::lane_incident(&db, e.epoch, &ticket)?.unwrap();
        let view = diagnostic(&db, e.epoch, &ticket)?.unwrap();
        let before = merge_context(&ticket, &incident, Some(&view))?;
        enqueue(&db, &mut q, Outcome::RequestMoreTime)?;
        collect(&db, &mut q)?;
        let history = chat::export(&db.conn, e.epoch)?;
        let request = &history[0]["body"]["message"];
        let inputs = &request["replay_inputs"];
        assert_eq!(
            inputs["diagnostic"]["worker_sha256"],
            order.plan.worker.sha256
        );
        assert_eq!(inputs["original"]["parent_sha256"], old.plan.node.sha256);
        assert_eq!(inputs["same_worker"], true);
        assert_eq!(
            inputs["diagnostic"]["snapshot"]["sha256"],
            sha("snapshot bytes")
        );
        // This legacy fixture has no acquisition receipt. Never backfill it
        // from a successful diagnostic, even when the input still exists.
        assert!(inputs["original"]["snapshot"].is_null());
        assert!(inputs["same_snapshot"].is_null());
        assert!(!inputs.to_string().contains('/'));
        assert!(request["retry_basis"].is_null());
        assert_eq!(request["incident"], incident);
        assert_eq!(request["diagnostic_replay"], view);
        assert_eq!(merge_context(&ticket, &incident, Some(&view))?, before);
        Ok(())
    }

    #[test]
    fn diagnostic_wakes_the_same_ticket_once_per_transition_across_restarts() -> Result<()> {
        let (_root, db, n, id) = review_fixture(None)?;
        let mut q = Queue::default();
        enqueue(&db, &mut q, Outcome::RequestMoreTime)?;
        collect(&db, &mut q)?;
        let legacy = get::<V>(&db.conn, &key(&id))?.unwrap();
        assert!(legacy.get("diagnostic").is_none());
        let mut s: Session = serde_json::from_value(legacy)?;
        let history = chat::export(&db.conn, n)?;
        let request = &history[0]["body"]["message"];
        assert!(request.get("diagnostic_replay").is_none());
        assert!(same_diagnostic(None, request));
        let mut replay = json!({"operation":uuid::Uuid::new_v4(),"state":"running",
            "slot":10,"transactions":70,"started":100,"deadline":10900});
        assert!(!same_diagnostic(Some(&replay), request));
        s.due = now() + 1800;
        s.offload_until = s.due;
        s.wake(Some(&replay));
        assert_eq!((s.due, s.offload_until), (0, 0));
        assert_eq!((s.turns, s.decisions, s.focus), (1, 1, Focus::Response));
        s.due = now() + 900;
        let due = s.due;
        put(&db.conn, &key(&id), &s)?;
        let mut s = get::<Session>(&db.conn, &key(&id))?.unwrap();
        let live = json!({"diagnostic_replay":replay});
        replay["slot"] = json!(11);
        replay["transactions"] = json!(120);
        assert!(same_diagnostic(Some(&replay), &live));
        s.wake(Some(&replay));
        assert_eq!(s.due, due);
        assert!(!idle(&db.epoch(n)?, Some(&replay)));
        for state in ["failed", "completed", "time_limit", "interrupted"] {
            let mut s = get::<Session>(&db.conn, &key(&id))?.unwrap();
            let mut drained = replay.clone();
            drained["state"] = json!(state);
            drained["receipt_sha256"] = json!(sha("drain"));
            assert!(!same_diagnostic(Some(&drained), &live));
            s.wake(Some(&drained));
            assert_eq!(s.due, 0);
            s.due = due;
            s.wake(Some(&drained));
            assert_eq!(s.due, due);
            let request = json!({"diagnostic_replay":drained});
            assert!(same_diagnostic(Some(&drained), &request));
            assert!(!same_diagnostic(None, &request));
            drained["receipt_sha256"] = json!(sha("other"));
            assert!(!same_diagnostic(Some(&drained), &request));
        }
        assert_eq!(chat::export(&db.conn, n)?, history);
        Ok(())
    }

    #[test]
    fn only_remote_custody_is_reported_as_offloaded() {
        use storage::Phase::*;
        assert_eq!(storage_status(Retained), None);
        assert_eq!(storage_status(Uploading), Some("offloading"));
        assert_eq!(storage_status(Verifying), Some("verifying offload"));
        assert_eq!(storage_status(Parked), Some("reclaiming space"));
        assert_eq!(storage_status(RemoteOnly), Some("offloaded"));
        assert_eq!(storage_status(Restoring), Some("restoring"));
        assert_eq!(storage_status(Cleared), None);
    }

    #[test]
    fn offload_requires_an_idle_lane_a_current_request_and_two_pressure_checks() -> Result<()> {
        let (_root, db, n, id) = review_fixture(None)?;
        let mut q = Queue::default();
        enqueue(&db, &mut q, Outcome::RequestMoreTime)?;
        collect(&db, &mut q)?;
        let mut e = db.epoch(n)?;
        let sample = |at: i64, floor: u64, free: u64| -> Result<()> {
            let plan = json!({"id":0,"at":at,"p10":0,"eta":0,"p90":0,"previous":null,
                "assumed_release":0,"slots":0,"free":free,"floor":floor,"growth":0,
                "epochs":[],"bottleneck":"","conditional":false});
            db.conn.execute(
                "INSERT INTO plans(at,data) VALUES(?,?)",
                params![at, plan.to_string()],
            )?;
            Ok(())
        };
        sample(now(), u64::MAX, 0)?;
        assert!(local_until(&db, &e, now())?.unwrap() > now());
        let mut s = get::<Session>(&db.conn, &key(&id))?.unwrap();
        s.offload_until = now() + 300;
        put(&db.conn, &key(&id), &s)?;
        // A legacy or previous-controller request cannot authorize a spill.
        assert!(local_until(&db, &e, now())?.unwrap() > now());
        s.offload_generation = Some(db.generation);
        put(&db.conn, &key(&id), &s)?;
        assert_eq!(local_until(&db, &e, now())?, Some(0));
        assert!(local_until(&db, &e, s.offload_until)?.unwrap() > s.offload_until);
        e.operation = Some(uuid::Uuid::new_v4());
        assert!(local_until(&db, &e, now())?.unwrap() > now());
        e.operation = None;
        for (at, floor, free) in [
            (now() - 121, u64::MAX, 0),
            (now() + 120, u64::MAX, 0),
            (now(), 0, 0),
            (now(), u64::MAX - 1, u64::MAX),
        ] {
            sample(at, floor, free)?;
            assert!(local_until(&db, &e, now())?.unwrap() > now());
        }
        sample(now(), u64::MAX, 0)?;
        let dir = db.dir.clone();
        drop(db);
        let db = State::open(&dir, None, true)?;
        assert!(local_until(&db, &e, now())?.unwrap() > now());
        put(&db.conn, GENERATION, &db.generation)?;
        assert!(local_until(&db, &e, now())?.unwrap() > now());
        Ok(())
    }

    #[test]
    fn open_ticket_protects_inputs_before_assignment_and_while_waiting_for_capacity() -> Result<()>
    {
        use storage::policy::{Intent, REPAIR_SECONDS, intent};
        let (_root, db, n, id) = review_fixture(None)?;
        let e = db.epoch(n)?;
        let later = now() + 2 * REPAIR_SECONDS;
        put(&db.conn, GENERATION, &db.generation)?;
        assert!(matches!(intent(&db, &e, later)?, Intent::RepairLocal { until } if until > later));
        assert!(get::<Session>(&db.conn, &key(&id))?.is_none());
        let waiting = Session {
            capacity_only: true,
            status: "waiting for capacity".into(),
            ..Default::default()
        };
        put(&db.conn, &key(&id), &waiting)?;
        assert!(matches!(intent(&db, &e, later)?, Intent::RepairLocal { until } if until > later));
        Ok(())
    }

    #[test]
    fn fresh_diagnostics_preserve_provider_cooldown_and_pending_review() -> Result<()> {
        let mut s = Session {
            provider_delay: 120,
            provider_resume: now(),
            ..Default::default()
        };
        s.unavailable(Failure::Transient);
        let until = s.due;
        let mut replay = json!({"operation":uuid::Uuid::new_v4(),"state":"running"});
        s.wake(Some(&replay));
        assert_eq!(
            (s.due, s.provider_resume, s.provider_delay),
            (until, until, 240)
        );
        let review = json!({"base":"0".repeat(40),"original":"a".repeat(64),
            "expected":"b".repeat(64),"focus":"replay","state":{"status":"pending"},
            "advice":{"summary":"edit","next":"verify","original":"old","replacement":"new"}});
        s.review = Some(serde_json::from_value(review.clone())?);
        replay["state"] = json!("failed");
        s.wake(Some(&replay));
        assert_eq!(serde_json::to_value(&s.review)?, review);
        assert_eq!(s.due, until);
        Ok(())
    }

    #[test]
    fn losing_the_optional_manifest_during_a_turn_preserves_the_answer() -> Result<()> {
        let (_root, db, n, id) = review_fixture(None)?;
        let mut queue = Queue::default();
        enqueue(&db, &mut queue, Outcome::RequestMoreTime)?;
        let history = chat::export(&db.conn, n)?;
        let request = &history.last().unwrap()["body"]["message"];
        assert_eq!(request["runtime_selection"]["runtime"], "solana-v1.7.15");
        let spec: String =
            db.conn
                .query_row("SELECT spec FROM effects WHERE epoch=?", [n], |row| {
                    row.get(0)
                })?;
        let order: crate::executor::Order = serde_json::from_str(&spec)?;
        std::fs::remove_file(order.plan.manifest)?;
        collect(&db, &mut queue)?;
        let saved = get::<Session>(&db.conn, &key(&id))?.unwrap();
        assert_eq!(saved.status, "continuing");
        assert_eq!(saved.focus, Focus::Response);
        assert_eq!(saved.decisions, 1);
        assert_eq!(saved.failures, 0);
        Ok(())
    }

    #[test]
    fn lease_restart_and_portable_history() -> Result<()> {
        let (_root, db, n, id) = review_fixture(None)?;
        let mut q = Queue::default();
        collect(&db, &mut q)?;
        let initial = db.epoch(n)?;
        enqueue(&db, &mut q, Outcome::RequestMoreTime)?;
        collect(&db, &mut Queue::default())?;
        assert!(local_until(&db, &initial, now())?.unwrap() > now());
        collect(&db, &mut q)?;
        let mut s = get::<Session>(&db.conn, &key(&id))?.unwrap();
        assert_eq!(s.status, "continuing");
        assert_eq!(s.focus, Focus::Response);
        assert_eq!(db.epoch(n)?, initial);
        assert_eq!(chat::export(&db.conn, n)?.len(), 2);
        let dir = db.dir.clone();
        drop(db);
        let db = State::open(&dir, None, true)?;
        collect(&db, &mut Queue::default())?;
        s.due = 0;
        put(&db.conn, &key(&id), &s)?;
        let mut queue = Queue::default();
        queue.poll_with(&db, None, 6, |_, focus, prompt, _, _| {
            assert_eq!(focus, Focus::Response);
            assert_eq!(prompt["prior_activity"], "Checking frame order");
            assert_eq!(
                prompt["history"]["messages"][1]["body"]["message"]["reply"]["decision"]["advice"]
                    ["summary"],
                "Frame mismatch"
            );
            Err(std::io::Error::other("provider unavailable"))
        })?;
        let s = get::<Session>(&db.conn, &key(&id))?.unwrap();
        assert_eq!(s.failures, 1);
        assert!(s.due > now());
        assert_eq!(chat::export(&db.conn, n)?.len(), 4);
        assert!(chat::export(&db.conn, n + 1)?.is_empty());
        db.conn.execute("DELETE FROM evidence WHERE rowid=(SELECT max(rowid) FROM evidence WHERE kind='lane_conversation_v1')",[])?;
        assert!(chat::export(&db.conn, n).is_err());
        Ok(())
    }

    #[test]
    fn merged_proof_survives_offline_release_wait() -> Result<()> {
        let (_root, db, n, id) = review_fixture(None)?;
        let mut q = Queue::default();
        enqueue(&db, &mut q, Outcome::RequestMoreTime)?;
        collect(&db, &mut q)?;
        let mut s = get::<Session>(&db.conn, &key(&id))?.unwrap();
        let proof = json!({"status":"merged","merge":"a".repeat(40)});
        s.review = Some(serde_json::from_value(json!({
            "base":"0".repeat(40),"original":"a".repeat(64),"expected":"b".repeat(64),
            "focus":"replay","state":proof,
            "advice":{"summary":"edit","next":"verify","original":"old","replacement":"new"}
        }))?);
        s.due = 0;
        put(&db.conn, &key(&id), &s)?;
        collect(&db, &mut q)?;
        let saved = get::<Session>(&db.conn, &key(&id))?.unwrap();
        assert_eq!(saved.review.unwrap().state, proof);
        assert_eq!(saved.turns, s.turns);
        assert!(saved.due > now());
        assert_eq!(saved.status, "merged, awaiting release");
        let report = explain(&db, n)?.unwrap();
        assert_eq!(report["escalation"], "qualify_release");
        assert!(report["operator_resume"].is_null());
        assert_eq!(
            label(&db.conn, &id)?.unwrap().activity.as_deref(),
            Some("Review release qualification")
        );
        Ok(())
    }

    #[test]
    fn long_goal_keeps_every_comment_in_order_in_the_portable_log() -> Result<()> {
        let (_root, db, n, _) = review_fixture(None)?;
        let text = "progress 🔍 ".repeat(4700);
        let message = json!({"epoch":n,"role":"agent","turn":1,"context":"goal-1",
            "reply":{"comments":[text,text,text],"decision":{"outcome":"request_more_time"}}});
        db.transaction(|c| chat::append_response(c, n, message))?;
        let history = chat::export(&db.conn, n)?;
        let last = &history.last().unwrap()["body"]["message"];
        assert_eq!(last["reply"]["decision"]["outcome"], "request_more_time");
        for i in 0..3 {
            let recovered = history
                .iter()
                .map(|e| &e["body"]["message"])
                .filter(|m| m["index"] == i)
                .map(|m| m["text"].as_str().unwrap())
                .collect::<String>();
            assert_eq!(recovered, text);
        }
        Ok(())
    }

    #[test]
    fn interrupted_goal_rejoins_its_round_in_the_next_generation() -> Result<()> {
        let (_root, db, n, id) = review_fixture(None)?;
        let mut q = Queue::default();
        enqueue(&db, &mut q, Outcome::RequestMoreTime)?;
        q.join();
        let dir = db.dir.clone();
        drop(db);
        let db = State::open(&dir, None, true)?;
        let old = get::<Session>(&db.conn, &key(&id))?.unwrap();
        assert_ne!(old.generation, Some(db.generation));
        let mut new = Queue::default();
        new.poll_with(&db, None, 6, |e, _, prompt, _, _| {
            assert_eq!(e, n);
            assert_eq!(prompt["request"]["cycle"], 1);
            assert_eq!(prompt["request"]["turn"], 2);
            Ok(thread::spawn(|| Err(Failure::Start)))
        })?;
        assert_eq!(new.len(), 1);
        new.join();
        Ok(())
    }

    #[test]
    fn forged_or_stale_handoffs_cannot_release_a_lane() -> Result<()> {
        for outcome in [
            Outcome::ResolvedRetry,
            Outcome::OffloadForCapacity,
            Outcome::RequestMoreTime,
        ] {
            let (_root, db, n, id) = review_fixture(None)?;
            let mut q = Queue::default();
            enqueue(&db, &mut q, outcome)?;
            let mut e = db.epoch(n)?;
            if outcome == Outcome::RequestMoreTime {
                e.held = true;
                db.save(&mut e, "operator hold")?;
            }
            collect(&db, &mut q)?;
            let row = get::<Session>(&db.conn, &key(&id))?.unwrap();
            assert_eq!(row.activity.is_none(), e.held);
            assert_eq!(
                row.status,
                if e.held {
                    "stale response"
                } else {
                    "handback declined"
                }
            );
            assert_eq!(row.offload_until, 0);
            assert_eq!(db.epoch(n)?, e);
            assert!(repair::tick(&db, &repair::Config::default())?.is_empty());
        }
        Ok(())
    }

    #[test]
    fn capacity_does_not_consume_repairs_or_trigger_intervention() -> Result<()> {
        let (_root, db, n, _) = review_fixture(None)?;
        let mut s = Session::default();
        for delay in [0, 15, 30, 60, 120, 240, 480, 960, 1920, 3600]
            .into_iter()
            .chain([3600; 20])
        {
            s.unavailable(Failure::Transient);
            s.intervention(&db, n)?;
            assert_eq!(s.provider_delay, delay);
            assert_eq!((s.failures, s.decisions, s.generation), (0, 0, None));
            assert_eq!(s.status, "resuming provider");
            s.provider_resume = now();
        }
        s.provider_resume = now() - 301;
        s.unavailable(Failure::Transient);
        assert_eq!(s.provider_delay, 0);
        Ok(())
    }

    #[test]
    fn provider_retries_do_not_delay_the_next_investigation_focus() -> Result<()> {
        let (_root, db, n, id) = review_fixture(None)?;
        let mut q = Queue::default();
        // Resume an epoch whose first seven launches hit model capacity.
        let mut s = Session {
            turns: 7,
            provider_delay: 480,
            provider_resume: now(),
            status: "resuming provider".into(),
            ..Default::default()
        };
        for (round, delay) in [(1, 15), (2, 30), (3, 90)] {
            s.due = 0;
            put(&db.conn, &key(&id), &s)?;
            enqueue(&db, &mut q, Outcome::RequestMoreTime)?;
            let before = now();
            collect(&db, &mut q)?;
            s = get::<Session>(&db.conn, &key(&id))?.unwrap();
            assert_eq!((s.turns, s.decisions), (7 + round, round));
            assert_eq!((s.provider_delay, s.provider_resume), (0, 0));
            assert!((before + delay..=now() + delay).contains(&s.due));
            assert_eq!(s.status, "continuing");
            assert_eq!(db.epoch(n)?.phase, Phase::Repair);
        }
        Ok(())
    }

    #[test]
    fn unchanged_blocked_reviews_recheck_without_new_turns() -> Result<()> {
        let (_root, db, n, id) = review_fixture(None)?;
        let mut queue = Queue::default();
        for _ in 0..12 {
            enqueue_with_status(&db, &mut queue, Outcome::RequestMoreTime, "blocked")?;
            collect(&db, &mut queue)?;
            let mut s = get::<Session>(&db.conn, &key(&id))?.unwrap();
            s.due = 0;
            put(&db.conn, &key(&id), &s)?;
        }
        let before = chat::export(&db.conn, n)?;
        let mut restarted = Queue::default();
        collect(&db, &mut restarted)?;
        let s = get::<Session>(&db.conn, &key(&id))?.unwrap();
        assert_eq!(s.status, WAITING_FOR_EVIDENCE);
        assert_eq!(s.activity.as_deref(), Some("Checking frame order"));
        assert_eq!(
            label(&db.conn, &id)?.unwrap().activity.as_deref(),
            Some("Waiting for new evidence")
        );
        assert_eq!(s.turns, 12);
        assert!(s.due > now() && s.due <= now() + 1800);
        assert_eq!(before, chat::export(&db.conn, n)?);
        assert_eq!(db.epoch(n)?.phase, Phase::Repair);
        put(&db.conn, "lane-agent-recheck", &1)?;
        enqueue(&db, &mut restarted, Outcome::RequestMoreTime)?;
        collect(&db, &mut restarted)?;
        assert_eq!(get::<Session>(&db.conn, &key(&id))?.unwrap().turns, 13);
        Ok(())
    }

    #[test]
    fn reset_goal_preserves_the_ticket_and_advances_the_round() -> Result<()> {
        let (_root, db, n, id) = review_fixture(None)?;
        let mut q = Queue::default();
        for (i, delay) in [5, 30, 90, 300, 300, 300, 300, 300].into_iter().enumerate() {
            enqueue(&db, &mut q, Outcome::ResetGoal)?;
            let before = now();
            collect(&db, &mut q)?;
            let mut row = get::<Session>(&db.conn, &key(&id))?.unwrap();
            assert_eq!(row.status, "resetting goal");
            assert_eq!(row.decisions, i as u64 + 1);
            assert!((before + delay..=now() + delay).contains(&row.due));
            assert_eq!(row.offload_until, 0);
            assert_eq!(db.epoch(n)?.phase, Phase::Repair);
            row.due = 0;
            put(&db.conn, &key(&id), &row)?;
        }
        // An intervening investigation ends the reset streak.
        enqueue(&db, &mut q, Outcome::RequestMoreTime)?;
        collect(&db, &mut q)?;
        let mut row = get::<Session>(&db.conn, &key(&id))?.unwrap();
        row.due = 0;
        put(&db.conn, &key(&id), &row)?;
        enqueue(&db, &mut q, Outcome::ResetGoal)?;
        let before = now();
        collect(&db, &mut q)?;
        let row = get::<Session>(&db.conn, &key(&id))?.unwrap();
        assert!((before + 5..=now() + 5).contains(&row.due));
        Ok(())
    }

    #[test]
    fn operator_is_exceptional_and_recheck_returns_control() -> Result<()> {
        let (_root, db, n, id) = review_fixture(None)?;
        let dir = goal::home(&db.dir, n);
        private(&dir)?;
        let uuid = uuid::Uuid::new_v4();
        publish(&dir.join("epoch-thread"), uuid.to_string().as_bytes())?;
        let mut s = Session::default();
        for _ in 0..15 {
            s.unavailable(Failure::Output);
            s.intervention(&db, n)?;
            assert_ne!(s.status, INTERVENTION);
        }
        s.unavailable(Failure::Output);
        s.intervention(&db, n)?;
        put(&db.conn, &key(&id), &s)?;
        put(&db.conn, "pause", &false)?;
        let status = explain(&db, n)?.unwrap();
        assert_eq!(s.status, INTERVENTION);
        assert!(
            status["operator_resume"]
                .as_str()
                .unwrap()
                .contains(&format!("codex resume {uuid}"))
        );
        collect(&db, &mut Queue::default())?;
        put(&db.conn, "lane-agent-recheck", &1)?;
        let mut q = Queue::default();
        enqueue(&db, &mut q, Outcome::RequestMoreTime)?;
        collect(&db, &mut q)?;
        assert_eq!(label(&db.conn, &id)?.unwrap().status, "continuing");
        Ok(())
    }
}
