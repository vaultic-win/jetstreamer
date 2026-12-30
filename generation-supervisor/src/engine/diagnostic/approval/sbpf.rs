//! One offline, paused correction for the known E1000 sBPF v3 mismatch.
//! A3 already passed snapshot restore. The spent rooted review proves history
//! only. Its qualification and the failed replay cannot qualify the new image.
// The next, independent review must authenticate the spent A3 handback
// with these exact typed checks, without reissuing or extending it.
#[path = "vote.rs"]
pub(super) mod vote;
use super::*;
use crate::engine::sbpf_dump::{DRAIN, DUMP, FAILURE, ORDER, RESULT};

const N: u64 = 1000;
const SLOT: u64 = 431_981_560;
const BYTES: u64 = 108_260_267_354;
const GENERATION: &str = "1783867713260395";
const SNAPSHOT: &str = "23be3d211dfda484fd8b0649f589516edcefb010bdfc881e1de28b0a2b8c64fc";
const OLD_NODE: &str = "31c34f689866ab6d6c16201836a536908d477e56d6ae945291be076900b4e74c";
const NODE: &str = "3cb082d777e5f9601df51aa4c21559defd3ae70b61f766ffec0925a88b5bda85";
const SOURCE: &str = "95cf9e73f867d858f449cf39829cee60c767e999";
const CONFIG: &str = "e0c120bd53d1cacdda68bca1edbb957ad72a1cb0f2c9e9917687db822f4c1560";
const OWNERSHIP: &str = "da23c863904238b6194f49f6ff9c72f12a216c19d3784fa247a5f30e60321b0f";
const TICKET: &str = "E1000-A3-93746613-563d-4633-95aa-bb6be8eaf41d";
const INCIDENT: &str = "00478f9c13aa7c97134cd8887d4195308aae39fb1b828ceda16733c3ed0fef68";
const REPAIR: &str = "357a1c697e4dd2a349e139bc069c0b3fdc91b7d5dfbd0feb2b64645ac1f86664";
const STDERR: &str = "633675f22338173ce30cc6f917e0381e22bbefb2b2bd31782f16bb794fd68343";
const PROGRAM: &str = "2afa21c90a56259c37b7991feb796a6921ac5487d3e16ec24180c22cf083aea8";
const TRANSACTION: &str = "2b74315697f47ba286af42a139b86c0e60f41f66abecfd381bbe129a518fc689";
const APPROVAL: &str = "generation-supervisor-sbpf-restore-approval-v1";
const VIEW: &str = "generation-supervisor-sbpf-restore-observation-v1";

#[derive(Serialize, Deserialize, Clone, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct History {
    handoff_sha256: String,
    migration_sha256: String,
    original: Uuid,
    original_drain: String,
    diagnostic: Uuid,
    diagnostic_drain: String,
    first_artifacts: [Uuid; 3],
    rooted_review: String,
    rooted_retry: String,
    second: Uuid,
    second_order: String,
    second_drain: String,
    second_artifacts: [Uuid; 3],
}

#[derive(Serialize, Deserialize, Clone, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Replacement {
    attempt: u64,
    source_revision: String,
    node_sha256: String,
    reader_plan_sha256: String,
    provenance_sha256: String,
    handoff: String,
}

#[derive(Serialize, Deserialize, Clone, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Observation {
    schema: String,
    campaign: Uuid,
    boot: String,
    generation: i64,
    epoch: u64,
    attempt: u64,
    ticket: String,
    ticket_sha256: String,
    config_sha256: String,
    history: History,
    replay_failure_sha256: String,
    dump_sha256: String,
    artifacts: [Uuid; 3],
    operation: Uuid,
    order_sha256: String,
    result_sha256: String,
    drain_sha256: String,
    failure: String,
    observed_at: i64,
    node_sha256: String,
    snapshot_slot: u64,
    snapshot_bytes: u64,
    snapshot_generation: String,
    snapshot_sha256: String,
    snapshot_identity: replay::Identity,
    predecessor_sha256: String,
    replacement: Replacement,
    retry_authorized: bool,
}

#[derive(Serialize, Deserialize, Clone)]
#[serde(deny_unknown_fields)]
struct Review {
    schema: String,
    campaign: Uuid,
    boot: String,
    generation: i64,
    epoch: u64,
    ticket: String,
    original: r2::Bound,
    replacement: r2::Bound,
    qualification: r2::Bound,
    observation: Observation,
    one_time_handback: bool,
    issued_at: i64,
    valid_until: i64,
}

// These are independent, digest-pinned operator attestations about the
// isolated compatibility qualification. No transcript is executed or parsed
// as a command, and no simulated diagnostic or test exit is a landed bank.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Qualification {
    schema: String,
    source_revision: String,
    node_sha256: String,
    reader_plan_sha256: String,
    provenance_sha256: String,
    header: r2::Bound,
    transcript: r2::Bound,
    old_loader: r2::Bound,
    new_loader: r2::Bound,
    independent: r2::Bound,
    old_error: String,
    new_loader_verified: bool,
    independent_agreement: bool,
    sbpf_version: u64,
    activation_slot: u64,
    deployment_slot: u64,
    program_sha256: String,
    transaction_sha256: String,
    tests_passed: bool,
    tests_run: u64,
    exit: i32,
    physically_drained: bool,
    command_nofile_max: u64,
    epoch: u64,
    snapshot_sha256: String,
    snapshot_slot: u64,
    snapshot_bytes: u64,
    snapshot_generation: String,
    runtime: String,
    runtime_revision: String,
    rooted_runtime_verified: bool,
    bank_epoch: u64,
    rent_collector_epoch: u64,
    rent_collector_all_zero: bool,
    production: bool,
}

impl Review {
    fn check(&self, current: &Observation, at: i64) -> Result<()> {
        let o = &self.observation;
        let next = &o.replacement;
        ensure!(
            self.schema == APPROVAL
                && self.one_time_handback
                && self.campaign == o.campaign
                && self.epoch == N
                && o.epoch == N
                && self.boot == o.boot
                && !self.boot.is_empty()
                && self.generation > 0
                && self.generation == o.generation
                && self.ticket == o.ticket
                && self.ticket == TICKET
                && o.schema == VIEW
                && o.attempt == 3
                && o.config_sha256 == CONFIG
                && o.node_sha256 == NODE
                && o.order_sha256 == ORDER
                && o.failure == REPAIR
                && o.result_sha256 == RESULT
                && o.drain_sha256 == DRAIN
                && o.replay_failure_sha256 == FAILURE
                && o.dump_sha256 == DUMP
                && !o.retry_authorized
                && o == current
                && self.original.sha256 == o.config_sha256
                && self.original.sha256 != self.replacement.sha256
                && self.original.path != self.replacement.path
                && o.snapshot_slot == SLOT
                && o.snapshot_bytes == BYTES
                && o.snapshot_generation == GENERATION
                && o.snapshot_sha256 == SNAPSHOT
                && next.attempt == 4
                && next.handoff == "gcs"
                && next.node_sha256 != NODE
                && next.node_sha256 != OLD_NODE
                && next.source_revision != SOURCE
                && repair::digest(&next.node_sha256, 64)
                && next.node_sha256.bytes().any(|b| b != b'0')
                && next.source_revision.bytes().any(|b| b != b'0')
                && repair::digest(&next.source_revision, 40)
                && repair::digest(&next.reader_plan_sha256, 64)
                && next.reader_plan_sha256.bytes().any(|b| b != b'0')
                && repair::digest(&next.provenance_sha256, 64)
                && next.provenance_sha256.bytes().any(|b| b != b'0'),
            "wrong E1000 sBPF review subject"
        );
        ensure!(
            0 < o.observed_at
                && o.observed_at <= self.issued_at
                && self.issued_at <= at
                && at < self.valid_until
                && self.valid_until - self.issued_at <= 3600,
            "expired or future sBPF restore review"
        );
        let q: Qualification = serde_json::from_slice(&self.qualification.read()?)?;
        ensure!(
            q.schema == "generation-supervisor-sbpf-restore-qualification-v1"
                && q.source_revision == next.source_revision
                && q.node_sha256 == next.node_sha256
                && q.epoch == N
                && q.snapshot_slot == SLOT
                && q.snapshot_bytes == BYTES
                && q.snapshot_sha256 == SNAPSHOT
                && q.snapshot_generation == GENERATION
                && q.runtime == replay::AGAVE_V3
                && q.runtime_revision == next.source_revision
                && q.reader_plan_sha256 == next.reader_plan_sha256
                && q.provenance_sha256 == next.provenance_sha256
                && q.bank_epoch == 999
                && q.rent_collector_epoch == 0
                && q.rent_collector_all_zero
                && q.rooted_runtime_verified
                && !q.production
                && q.tests_passed
                && q.tests_run > 0
                && q.exit == 0
                && q.physically_drained
                && q.command_nofile_max == crate::open_files::maximum()?
                && q.old_error == "UnsupportedSBPFVersion"
                // Exact, deterministic output of the two reviewed loader probes.
                // Accept neither an unrelated build log nor a bare success flag.
                && q.old_loader.sha256 == "08a1d435c168eb7236679c4a29894856da5fef64c0916fda6df12fd132250874"
                && q.new_loader.sha256 == "00346d0d134ee2cd435edeb0d3d456850d4439376a30904edd90d425044c62fb"
                && q.new_loader_verified
                && q.independent_agreement
                && q.sbpf_version == 3
                && q.activation_slot == 428_976_000
                && q.deployment_slot == 431_362_169
                && q.program_sha256 == PROGRAM
                && q.transaction_sha256 == TRANSACTION,
            "missing independent rooted runtime and sBPF qualification"
        );
        let mut seen = BTreeSet::from([
            sha(""),
            self.qualification.sha256.clone(),
            o.failure.clone(),
            o.order_sha256.clone(),
            o.result_sha256.clone(),
            o.drain_sha256.clone(),
            o.dump_sha256.clone(),
            o.replay_failure_sha256.clone(),
            o.history.diagnostic_drain.clone(),
            o.history.original_drain.clone(),
            o.history.second_drain.clone(),
            o.history.rooted_review.clone(),
        ]);
        for pin in [
            &q.header,
            &q.old_loader,
            &q.new_loader,
            &q.independent,
            &q.transcript,
        ] {
            ensure!(
                seen.insert(pin.sha256.clone()),
                "reused or empty qualification evidence"
            );
            pin.verify()?;
        }
        // Independent test qualification, plus an observation of the real A3
        // archive by this image. This observation must never claim validation
        // of the Bank. Only the fresh replay can do that.
        let header: Value = serde_json::from_slice(&q.header.read()?)?;
        ensure!(
            header
                == json!({
                    "schema":"jetstreamer-rooted-snapshot-header-v1",
                    "source_revision":next.source_revision,
                    "generation_profile":format!("jetstreamer-node/0.9.0/old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3@{}",next.source_revision),
                    "slot":SLOT, "accounts_hash":"CBAyMJyZkq1uSJhJSbUSiJZdjTeykA6nyuChXaH2PDwY",
                    "storage_slots":421_344, "stored_epoch":0, "scheduled_epoch":999,
                    "retired":true, "zero_rent":true, "snapshot":o.snapshot_identity,
                    "bank_verified":false
                }),
            "different A3 snapshot or incompatible historical loader"
        );
        Ok(())
    }
}

// Authenticate the exact guardian result, rather than taking the sampled
// input slot (already ahead of execution) as a transaction coordinate.
fn failed_warmup(v: &Value) -> bool {
    let diagnostic = &v["diagnostic"];
    let frame = &diagnostic["trace"]["last"];
    v["epoch"] == N
        && v["attempt"] == 3
        && v["class"] == "unknown"
        && v["phase"] == "warmup"
        && v["exit"] == 1
        && v["failure_sha256"] == REPAIR
        && v["result_sha256"] == RESULT
        && v["drain_sha256"] == DRAIN
        && v["parent_sha256"] == NODE
        && v["worker_sha256"] == NODE
        && v.get("guard_reported") == Some(&Value::Null)
        && v.get("exhausted") == Some(&Value::Null)
        && v["capture"]["generic_engine_exit"] == true
        && v["capture"]["action"]["spec_sha"] == ORDER
        && v["capture"]["action"]["guard_safe"] == false
        && v["capture"]["replay_failure"] == "checked_v2"
        && diagnostic["spec_sha256"] == ORDER
        && diagnostic["exit"] == 1
        && diagnostic.get("signal") == Some(&Value::Null)
        && diagnostic["phase"] == "warmup"
        && diagnostic["stderr_hint"] == "transaction_mismatch"
        && frame["stage"] == "failure"
        && frame["activity"] == "execute"
        && frame["current"] == json!({"slot":431984064,"entry":45,"tx_start":91,"tx_count":4})
        && frame["applied"]["slot"] == 431984064
        && frame["applied"]["entry"] == 44
        && diagnostic["resources"]["memory_oom_events"] == 0
        && diagnostic["resources"]["memory_oom_kill_events"] == 0
        && diagnostic["resources"]["pids_max_events"] == 0
}

fn verify_incident(order: &Order, v: &Value) -> Result<()> {
    ensure!(
        failed_warmup(v)
            && order.id.to_string() == v["operation"]
            && order.digest()? == ORDER
            && order.boot == boot()?
            && order.generation == 14
            && order.attempt == 3
            && order.trace_sender.is_none()
            && order.plan.node.sha256 == NODE
            && order.plan.worker == order.plan.node
            && order.plan.bootstrap_handoff.is_none()
            && order.plan.snapshot.generation == GENERATION
            && order.plan.snapshot.size == BYTES
            && v["diagnostic"]["stderr_excerpt"]
                .as_str()
                .is_some_and(|s| s.len() == 119 && sha(s) == STDERR),
        "not the authenticated A3 warmup mismatch"
    );
    let bound = |name: &str, hash: &str| r2::Bound {
        path: order.dir.join(name),
        sha256: hash.into(),
    };
    bound("order.json", ORDER).verify()?;
    bound("drain.json", DRAIN).verify()?;
    let result: ResultFile = serde_json::from_slice(&bound("result.json", RESULT).read()?)?;
    let failure = bound("replay-failure.json", FAILURE).read()?;
    ensure!(
        executor::checked_failure(&result, order)? == v["diagnostic"]
            && result.replay_failure.as_ref() == Some(&serde_json::from_slice::<Value>(&failure)?),
        "different replay failure sidecar"
    );
    crate::engine::sbpf_dump::verify(&order.plan.root)
}

fn retained(c: &Connection, attempt: u64) -> Result<Value> {
    let raw: String = c.query_row(
        "SELECT v FROM settings WHERE k=?",
        [format!("superseded:{N}:{attempt}")],
        |r| r.get(0),
    )?;
    let digest = sha(raw);
    let row = receipt(c, N, "superseded", &digest)?;
    ensure!(
        row["epoch"] == N
            && row["attempt"] == attempt
            && !get::<bool>(c, &format!("released:{digest}"))?.unwrap_or(false),
        "unprotected supersession {attempt}"
    );
    Ok(row)
}

// Only the stopped A4 account sweep can resume the exact diagnostic it
// names. Every replay review requires completed retirement or no journal.
enum DiagnosticHandoff<'a> {
    Complete,
    A4Accounts { operation: Uuid, drain: &'a str },
}

impl DiagnosticHandoff<'_> {
    fn verify(self, db: &State, diag: &Order, digest: &str) -> Result<()> {
        match self {
            Self::Complete => cleanup::accounts::check_handoff(db, diag, digest),
            Self::A4Accounts { operation, drain } => {
                ensure!(
                    diag.id == operation && digest == drain,
                    "different diagnostic account retirement"
                );
                cleanup::accounts::check_cursor(db, diag, digest)
            }
        }
    }
}

// The A2 grant was consumed when A3 ran. Do not temporarily reinsert that
// pending grant or ask the current-ticket API to validate a spent ticket.
fn rooted_history(
    db: &State,
    pin: &r2::Bound,
    order: &Order,
    handoff: DiagnosticHandoff<'_>,
) -> Result<History> {
    let c = &db.conn;
    let first = retained(c, 1)?;
    let second = retained(c, 2)?;
    let retry = second["retry"].as_str().context("missing A2 retry")?;
    let record = receipt(c, N, "lane_retry", retry)?;
    let grant = &record["grant"];
    let review = grant["operator_review"]
        .as_str()
        .context("missing A2 review")?;
    let doc = receipt(c, N, "restore_review", review)?;
    let o = &doc["observation"];
    let ticket = record["ticket"].as_str().context("missing A2 ticket")?;
    let (request, result): (String, String) = c.query_row(
        "SELECT request,result FROM tickets WHERE epoch=? AND id=?",
        params![N, ticket],
        |r| Ok((r.get(0)?, r.get(1)?)),
    )?;
    let prior: repair::Outcome = serde_json::from_str(&result)?;
    let fingerprint = grant["fingerprint"]
        .as_str()
        .context("missing remedy fingerprint")?;
    let created = record["generation"]
        .as_i64()
        .context("missing A2 grant generation")?;
    let failure = record["failure"].as_str().context("missing A2 failure")?;
    let basis = receipt(c, N, "repair_failure", failure)?;
    ensure!(
        second["reason"] == repair::RETRY
            && second["approval"] == doc["original"]["sha256"]
            && record["epoch"] == N
            && record["attempt"] == 2
            && grant["stage"] == "replay"
            && grant["restart_stage"] == true
            && grant["generation"] == created
            && 0 < created
            && created <= order.generation
            && doc["generation"] == created - 1
            && o["generation"] == doc["generation"]
            && doc["schema"] == "generation-supervisor-rooted-restore-approval-v1"
            && doc["one_time_handback"] == true
            && doc["ticket"] == ticket
            && doc["campaign"] == json!(db.config.id)
            && doc["boot"] == order.boot
            && doc["epoch"] == N
            && doc["replacement"] == json!(pin)
            && o["schema"] == "generation-supervisor-rooted-restore-observation-v1"
            && o["ticket"] == ticket
            && o["epoch"] == N
            && o["attempt"] == 2
            && o["ticket_sha256"] == sha(request)
            && o["failure"] == failure
            && o["artifacts"] == second["artifacts"]
            && o["first_artifacts"] == first["artifacts"]
            && o["node_sha256"] == OLD_NODE
            && o["snapshot_sha256"] == SNAPSHOT
            && o["replacement"]["attempt"] == 3
            && o["replacement"]["handoff"] == "gcs"
            && o["replacement"]["source_revision"] == SOURCE
            && o["replacement"]["node_sha256"] == NODE
            && order
                .plan
                .reader
                .as_ref()
                .is_some_and(|reader| o["replacement"]["reader_plan_sha256"] == reader.sha256)
            && basis["campaign"] == json!(db.config.id)
            && basis["attempt"] == 2
            && basis["artifacts"] == second["artifacts"]
            && basis["phase"] == "warmup"
            && prior.epoch == N
            && prior.attempt == 2
            && prior.ticket == ticket
            && prior.retry
            && prior.diagnosis == repair::RETRY
            && prior.retry_from == Phase::Warmup
            && prior.patch.is_none()
            && prior.proof.is_none()
            && grant["reason"] == prior.reason,
        "wrong rooted replacement, retry or original A2 ticket"
    );
    ensure!(
        repair::digest(fingerprint,64)
            && get::<bool>(c,&format!("preserve-retry:{retry}"))?==Some(true)
            && get::<String>(c,&format!("lane-retry-used:{N}:{fingerprint}"))?.as_deref()==Some(retry)
            && c.query_row::<bool,_,_>(
                "SELECT (SELECT count(*) FROM events WHERE epoch=?1 AND kind='lane_retry_verified' AND data=?2)=1
                AND (SELECT count(*) FROM events WHERE epoch=?1 AND kind='restore_binding_complete' AND data=?3)=1
                AND (SELECT count(*) FROM events WHERE epoch=?1 AND kind='restore_reviewed'
                    AND json_extract(data,'$.review')=?4 AND json_extract(data,'$.retry')=?5)=1",
                params![N,serde_json::to_string(retry)?,serde_json::to_string(CONFIG)?,review,retry],
                |r|r.get(0))?,
        "missing consumed A2 disposition"
    );
    let handoff_sha256 = get::<String>(c, follow::KEY)?.context("missing original handoff")?;
    let old = receipt(c, N, "diagnostic_follow", &handoff_sha256)?;
    let migration_sha256 =
        get::<String>(c, "diagnostic-follow-migrated:1000")?.context("missing v1 migration")?;
    let migrated = receipt(c, N, "diagnostic_follow_migration", &migration_sha256)?;
    let run: Run = get(c, &key(N, 1))?.context("missing A1 diagnostic")?;
    let original_drain = old["original_drain"].as_str().context("missing A1 drain")?;
    follow::supersession(c, &first, N, 1, run.original, original_drain)?;
    let diag = effect(db, run.operation)?;
    let result = old["result_sha256"]
        .as_str()
        .context("missing diagnostic result")?;
    let drained = status_drain(db, &diag, result, run.original, &run.ticket)?;
    handoff.verify(db, &diag, &drained.sha256)?;
    ensure!(
        old["schema"] == "generation-supervisor-diagnostic-follow-v1"
            && old["controller"]["boot"] == order.boot
            && old["operation"] == json!(run.operation)
            && old["ticket"] == run.ticket
            && old["diagnostic_drain"] == drained.sha256
            && run.receipt.as_ref() == Some(&drained.sha256)
            && receipt(c, N, "diagnostic_drain", &drained.sha256)?["state"] == "failed"
            && diag.attempt == 1
            && diag.digest()? == run.spec
            && migrated["fresh_config"] == doc["original"]
            && o["migration_sha256"] == migration_sha256
            && o["handoff_sha256"] == handoff_sha256
            && o["diagnostic"] == json!(run.operation)
            && o["diagnostic_drain"] == drained.sha256
            && o["original"] == json!(run.original)
            && o["original_drain"] == original_drain,
        "changed diagnostic, handoff or A2 migration"
    );
    Ok(History {
        handoff_sha256,
        migration_sha256,
        original: run.original,
        original_drain: original_drain.into(),
        diagnostic: run.operation,
        diagnostic_drain: drained.sha256,
        first_artifacts: serde_json::from_value(first["artifacts"].clone())?,
        rooted_review: review.into(),
        rooted_retry: retry.into(),
        second: serde_json::from_value(o["operation"].clone())?,
        second_order: serde_json::from_value(o["order_sha256"].clone())?,
        second_drain: serde_json::from_value(o["drain_sha256"].clone())?,
        second_artifacts: serde_json::from_value(second["artifacts"].clone())?,
    })
}

fn release(db: &State, cfg: &Config) -> Result<Release> {
    let r = cfg.validate(db)?;
    ensure!(
        follow::restricted(db)?,
        "requires E1000 restricted follower"
    );
    follow::check_release(db, cfg, &r)?;
    ensure!(
        r.valid_until.saturating_sub(now())
            >= i64::try_from(cfg.limits.runtime(Phase::Warmup))?.saturating_add(125),
        "insufficient ownership window"
    );
    Ok(r)
}

fn offline(db: &State) -> Result<()> {
    quiet(db)?;
    ensure!(
        get::<Value>(&db.conn, "controller")?.is_none()
            && get::<bool>(&db.conn, "pause")? == Some(true),
        "cleanly stop the paused controller first"
    );
    Ok(())
}

fn subject(
    db: &State,
    pin: &r2::Bound,
    ticket: &str,
    next: &r2::Bound,
    generation: i64,
) -> Result<(Epoch, Observation)> {
    offline(db)?;
    follow::settled(db)?;
    let c = &db.conn;
    let (cfg, current) = routes::ticket_config(db, pin)?;
    let e = db.epoch(N)?;
    ensure!(
        generation >= 14 && ticket == TICKET && pin.sha256 == CONFIG
            && cfg.ownership.sha256 == OWNERSHIP && current.source_revision == SOURCE
            && get::<String>(c, "approved_runtime")? == Some(cfg.runtime_hash(&current)?)
            && get::<i64>(c, "follow")?.is_some_and(|g| g > 0 && g <= generation)
            && target::single_epoch(&cfg, &current)? == N && follow::restricted(db)?
            && get::<String>(c, "approved_config")?.as_ref() == Some(&pin.sha256)
            && get::<Gcloud>(c, "gcloud")?.is_some_and(|g| auth::personal(&g.account))
            && get::<u32>(c, "gcloud_failures")?.unwrap_or_default() == 0
            && get::<i64>(c, "gcloud_retry")?.unwrap_or_default() <= now()
            && eligible(&e) && e.attempt == 3 && e.private_tail.is_none()
            && e.restart_after <= now() && ready_for_dispatch(db, &e)?
            && !storage::repair_in_transit(c, N, ticket)?
            && load(c, &e)?.is_none()
            && c.query_row::<bool,_,_>(
                "SELECT (SELECT count(*) FROM effects WHERE epoch=?1 AND kind='diagnostic')=1
                    AND (SELECT count(*) FROM effects WHERE epoch=?1 AND kind='warmup')=3
                    AND NOT EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND
                        (json_type(spec,'$.attempt') IS NOT 'integer' OR json_extract(spec,'$.attempt') NOT IN (1,2,3)))
                    AND (SELECT count(*) FROM turns WHERE epoch=?1 AND ticket=?2)=1
                    AND (SELECT count(*) FROM tickets WHERE epoch=?1 AND result IS NULL)=1
                    AND EXISTS(SELECT 1 FROM tickets WHERE epoch=?1 AND id=?2 AND incident=?3
                        AND result IS NULL AND rowid=(SELECT max(rowid) FROM tickets WHERE epoch=?1))",
                params![N,ticket,INCIDENT],|r|r.get(0))?,
        "requires the untouched E1000 attempt 3 failure"
    );
    let ticket_sha256 = request::ticket_digest(db, N, ticket)?;
    let view = repair::lane_incident(db, N, ticket)?.context("missing third failure")?;
    let order = repair::diagnostic_source(db, &e, ticket)?.context("unconfirmed third replay")?;
    ensure!(
        order.generation <= generation
            && order.dir == db.dir.join("ops").join(order.id.to_string()),
        "foreign operation"
    );
    verify_incident(&order, &view)?;
    target::check_inputs(db, &cfg, &e, &order)?;
    let file = acquired_snapshot(db, &e, &order)?;
    ensure!(
        file.sha256 == SNAPSHOT && file.bytes == BYTES && file.identity.link_count == 1,
        "different bootstrap image"
    );

    let history = rooted_history(db, pin, &order, DiagnosticHandoff::Complete)?;
    let artifacts: [Uuid; 3] = e.artifacts.as_slice().try_into()?;
    check_assignments(db, &history, &artifacts, order.id)?;
    let predecessor = r2::export_predecessor(db, &e)?;
    ensure!(
        predecessor["attempt"] == 3
            && predecessor["drain_sha256"] == DRAIN
            && predecessor["drain"]["id"] == json!(order.id),
        "different A3 status predecessor"
    );
    let replacement: Replacement =
        serde_json::from_value(replacement::check_sbpf(db, &cfg, next, N, 3, &file)?)?;
    ensure!(
        replacement.attempt == 4 && replacement.handoff == "gcs",
        "requires fresh A4 GCS acquisition"
    );
    let observation = Observation {
        schema: VIEW.into(),
        campaign: db.config.id,
        boot: order.boot.clone(),
        generation,
        epoch: N,
        attempt: 3,
        ticket: ticket.into(),
        ticket_sha256,
        config_sha256: pin.sha256.clone(),
        history,
        replay_failure_sha256: FAILURE.into(),
        dump_sha256: DUMP.into(),
        artifacts,
        operation: order.id,
        order_sha256: ORDER.into(),
        result_sha256: RESULT.into(),
        drain_sha256: DRAIN.into(),
        failure: REPAIR.into(),
        observed_at: view["exited_at"].as_i64().context("missing exit time")?,
        node_sha256: order.plan.node.sha256,
        snapshot_slot: SLOT,
        snapshot_bytes: file.bytes,
        snapshot_generation: GENERATION.into(),
        snapshot_sha256: file.sha256,
        snapshot_identity: file.identity,
        predecessor_sha256: sha(serde_json::to_vec(&predecessor)?),
        replacement,
        retry_authorized: false,
    };
    Ok((e, observation))
}

fn disjoint(h: &History, current: &[Uuid; 3], id: Uuid) -> bool {
    BTreeSet::from([h.original, h.diagnostic, h.second, id]).len() == 4
        && h.first_artifacts
            .iter()
            .chain(&h.second_artifacts)
            .chain(current)
            .collect::<BTreeSet<_>>()
            .len()
            == 9
}

fn check_assignments(db: &State, h: &History, current: &[Uuid; 3], id: Uuid) -> Result<()> {
    let rows = storage::explain(&db.conn, &db.config.node)?;
    ensure!(
        disjoint(h, current, id) && !rows.iter().any(|r| r.epoch == N && r.creator == "e1000-a4"),
        "overlapping artifacts or preallocated A4"
    );
    for (attempt, ids) in [
        (1, h.first_artifacts),
        (2, h.second_artifacts),
        (3, *current),
    ] {
        let roles = retirement::assignment(&rows, N, attempt, ids)?;
        ensure!(
            roles[2].kind == Kind::Archive
                && roles.iter().all(|r| !r.consumers.is_empty()
                    && matches!(
                        r.phase,
                        storage::Phase::Writing
                            | storage::Phase::Retained
                            | storage::Phase::Cleared
                    )),
            "unprotected attempt {attempt} storage"
        );
    }
    Ok(())
}

pub fn inspect_sbpf_restore(
    db: &State,
    pin: &r2::Bound,
    ticket: &str,
    next: &r2::Bound,
) -> Result<Value> {
    let tx = db.conn.unchecked_transaction()?;
    let (_, observation) = subject(db, pin, ticket, next, db.generation)?;
    release(db, &serde_json::from_slice(&next.read()?)?)?;
    tx.commit()?;
    Ok(serde_json::to_value(observation)?)
}

// The read-only inspection never opens Store (its lease updates the storage
// generation). Reconfirm every retained inode and all three production drains on
// the writer side, keeping this lease through the disposition transaction.
fn locked<'a>(db: &'a State, o: &Observation) -> Result<Store<'a>> {
    let storage = store(db)?;
    for (attempt, ids, id, hash) in [
        (
            1,
            &o.history.first_artifacts,
            o.history.original,
            &o.history.original_drain,
        ),
        (
            2,
            &o.history.second_artifacts,
            o.history.second,
            &o.history.second_drain,
        ),
        (3, &o.artifacts, o.operation, &o.drain_sha256),
    ] {
        for artifact in ids {
            storage.path(*artifact)?;
        }
        let (order, r, drain) = retirement::terminal_with_store(db, N, attempt, ids, &storage)?;
        ensure!(
            order.id == id
                && &drain == hash
                && order.boot == o.boot
                && matches!(order.action, Action::Replay)
                && order.trace_sender.is_none()
                && order.system_scope.is_some()
                && order.plan.node.sha256 == if attempt == 3 { NODE } else { OLD_NODE }
                && !executor::is_live(&r.owner)
                && !Path::new("/sys/fs/cgroup")
                    .join(r.owner.cgroup.trim_start_matches('/'))
                    .try_exists()?,
            "production order or physical drain changed"
        );
        let mut epoch = db.epoch(N)?;
        epoch.attempt = attempt;
        epoch.artifacts = ids.to_vec();
        epoch.snapshot_bytes = BYTES;
        let held = acquired_snapshot(db, &epoch, &order)?;
        ensure!(
            held.sha256 == SNAPSHOT
                && held.identity.link_count == 1
                && held.identity == (&fs::symlink_metadata(&held.path)?).into()
                && order.plan.snapshot.generation == GENERATION
                && order.plan.snapshot.size == BYTES,
            "different acquired bootstrap"
        );
        if attempt == 1 {
            let pin = order
                .plan
                .bootstrap_handoff
                .as_ref()
                .context("missing original staging proof")?;
            pin.check_attempt(1)?;
            pin.check_install(&held)?;
        } else {
            ensure!(
                order.plan.bootstrap_handoff.is_none()
                    && order.digest()?
                        == if attempt == 3 {
                            o.order_sha256.as_str()
                        } else {
                            o.history.second_order.as_str()
                        },
                "different GCS order"
            );
        }
    }
    Ok(storage)
}

fn committed(db: &State, pin: &r2::Bound, doc: &Review, cfg: &Config) -> Result<()> {
    let c = &db.conn;
    offline(db)?;
    let e = db.epoch(N)?;
    let retry = repair::pending_retry(c, N)?.context("missing retry")?;
    let stored = receipt(c, N, "lane_retry", &retry)?;
    let review = sha(serde_json::to_vec(doc)?);
    let archived = retained(c, 3)?;
    ensure!(
        get::<r2::Bound>(c, routes::RESTORE_PENDING)?.as_ref() == Some(pin)
            && doc.schema == APPROVAL
            && doc.ticket == TICKET
            && doc.observation.failure == REPAIR
            && doc.campaign == db.config.id
            && doc.epoch == N
            && doc.boot == boot()?
            && e.phase == Phase::Reconcile
            && e.attempt == 3
            && e.artifacts.is_empty()
            && !e.held
            && !e.imported
            && stored["grant"]["operator_review"] == review
            && stored["ticket"] == doc.ticket
            && stored["failure"] == doc.observation.failure
            && stored["generation"]
                .as_i64()
                .is_some_and(|g| doc.generation.checked_add(1) == Some(g))
            && receipt(c, N, "restore_review", &review)? == serde_json::to_value(doc)?
            && archived["artifacts"] == json!(doc.observation.artifacts)
            && archived["retry"] == retry
            && archived["reason"] == repair::RETRY
            && get::<bool>(c, &format!("preserve-retry:{retry}"))? == Some(true),
        "different pending sBPF restore handback"
    );
    repair::replay_restart(db, &e, &retry)?;
    let r = cfg.validate(db)?;
    ensure!(follow::restricted(db)?, "lost E1000 restriction");
    follow::check_release(db, cfg, &r)?;
    repair::check_retry_dispatch(c, &e, cfg, &r.source_revision, None)
}

pub fn approve_sbpf_restore(path: &Path, pin: &r2::Bound, finish_only: bool) -> Result<()> {
    let doc: Review = serde_json::from_slice(&pin.read()?)?;
    let directory = File::open(path)?;
    FileExt::try_lock_exclusive(&directory).context("another bind is in progress")?;
    let cfg: Config = serde_json::from_slice(&doc.replacement.read()?)?;
    let check = |db: &State| -> Result<(Epoch, Release)> {
        let (e, observed) = subject(
            db,
            &doc.original,
            &doc.ticket,
            &doc.replacement,
            doc.generation,
        )?;
        doc.check(&observed, now())?;
        Ok((e, release(db, &cfg)?))
    };
    let mut destination_locks = Vec::new();
    let db = State::open_binding(path, finish_only.then_some(pin), |db| {
        if finish_only {
            committed(db, pin, &doc, &cfg)?;
        } else {
            ensure!(doc.generation == db.generation, "stale sBPF restore review");
            check(db)?;
        }
        destination_locks = leases(db, &cfg.destination)?;
        if !finish_only {
            locked(db, &doc.observation)?;
        }
        pin.verify()
    })?;
    if !finish_only {
        let _storage = locked(&db, &doc.observation)?;
        db.transaction(|_| {
            ensure!(
                doc.generation.checked_add(1) == Some(db.generation),
                "different writer"
            );
            let (mut e, r) = check(&db)?;
            disposition(
                &db,
                pin,
                (&cfg, &r),
                &mut e,
                &doc.ticket,
                &doc.replacement,
                &doc,
            )?;
            ensure!(
                now() < doc.valid_until,
                "approval expired during verification"
            );
            Ok(())
        })?;
    }
    // Recovery completes only the already committed binding. It mints no
    // new grant and cannot convert a stale pre-commit review into authority.
    committed(&db, pin, &doc, &cfg)?;
    pin.verify()?;
    routes::finish_restore_binding(&db, &directory, &doc.original, &doc.replacement)?;
    db.transaction(|c| {
        committed(&db, pin, &doc, &cfg)?;
        c.execute("DELETE FROM settings WHERE k=?", [routes::RESTORE_PENDING])?;
        event(
            c,
            Some(N),
            "restore_binding_complete",
            &doc.replacement.sha256,
        )
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::os::unix::fs::PermissionsExt;

    fn pin(root: &Path, name: &str, body: &str) -> Result<r2::Bound> {
        let path = root.join(name);
        fs::write(&path, body)?;
        fs::set_permissions(&path, fs::Permissions::from_mode(0o600))?;
        Ok(r2::Bound {
            path,
            sha256: sha(body),
        })
    }

    fn fixture(root: &Path) -> Result<(Review, Value)> {
        fs::set_permissions(root, fs::Permissions::from_mode(0o700))?;
        let mut qualification = json!({
            "schema":"generation-supervisor-sbpf-restore-qualification-v1",
            "source_revision":"b".repeat(40),"node_sha256":sha("new node"),
            "reader_plan_sha256":sha("new reader plan"),
            "provenance_sha256":sha("independent rooted provenance"),
            "transcript":pin(root,"transcript","independently checked")?,
            "old_loader":pin(root,"old-loader",include_str!("sbpf/before.json"))?,
            "new_loader":pin(root,"new-loader",include_str!("sbpf/after.json"))?,
            "independent":pin(root,"independent","independent result")?,
            "sbpf_version":3, "old_error":"UnsupportedSBPFVersion",
            "new_loader_verified":true,"independent_agreement":true,
            "activation_slot":428976000,"deployment_slot":431362169,
            "program_sha256":PROGRAM,"transaction_sha256":TRANSACTION,
            "tests_passed":true,"tests_run":3,"exit":0,"physically_drained":true,
            "command_nofile_max":crate::open_files::maximum()?,
            "epoch":N,"snapshot_sha256":SNAPSHOT,"snapshot_slot":SLOT,"snapshot_bytes":BYTES,
            "snapshot_generation":GENERATION,"runtime":"agave-v3","runtime_revision":"b".repeat(40),
            "rooted_runtime_verified":true,"bank_epoch":999,"rent_collector_epoch":0,
            "rent_collector_all_zero":true,"production":false
        });
        let observation = Observation {
            schema: VIEW.into(),
            campaign: Uuid::new_v4(),
            boot: "boot".into(),
            generation: 14,
            epoch: N,
            attempt: 3,
            ticket: TICKET.into(),
            ticket_sha256: sha("ticket"),
            config_sha256: CONFIG.into(),
            dump_sha256: DUMP.into(),
            replay_failure_sha256: FAILURE.into(),
            history: History {
                second: Uuid::new_v4(),
                second_order: sha("second order"),
                second_drain: sha("second drain"),
                second_artifacts: std::array::from_fn(|_| Uuid::new_v4()),
                rooted_review: sha("spent review"),
                rooted_retry: sha("spent retry"),
                handoff_sha256: sha("v1"),
                migration_sha256: sha("migration"),
                original: Uuid::new_v4(),
                original_drain: sha("first drain"),
                diagnostic: Uuid::new_v4(),
                diagnostic_drain: sha("diagnostic"),
                first_artifacts: std::array::from_fn(|_| Uuid::new_v4()),
            },
            artifacts: std::array::from_fn(|_| Uuid::new_v4()),
            operation: Uuid::new_v4(),
            order_sha256: ORDER.into(),
            result_sha256: RESULT.into(),
            drain_sha256: DRAIN.into(),
            failure: REPAIR.into(),
            observed_at: 50,
            node_sha256: NODE.into(),
            snapshot_slot: SLOT,
            snapshot_bytes: BYTES,
            snapshot_generation: GENERATION.into(),
            snapshot_sha256: SNAPSHOT.into(),
            snapshot_identity: (&fs::symlink_metadata(root.join("transcript"))?).into(),
            predecessor_sha256: sha("predecessor"),
            replacement: Replacement {
                attempt: 4,
                source_revision: "b".repeat(40),
                node_sha256: sha("new node"),
                reader_plan_sha256: sha("new reader plan"),
                provenance_sha256: sha("independent rooted provenance"),
                handoff: "gcs".into(),
            },
            retry_authorized: false,
        };
        let header = json!({
            "schema":"jetstreamer-rooted-snapshot-header-v1",
            "source_revision":"b".repeat(40),
            "generation_profile":format!("jetstreamer-node/0.9.0/old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3@{}", "b".repeat(40)),
            "slot":431981560, "accounts_hash":"CBAyMJyZkq1uSJhJSbUSiJZdjTeykA6nyuChXaH2PDwY",
            "storage_slots":421344, "stored_epoch":0, "scheduled_epoch":999,
            "retired":true, "zero_rent":true, "snapshot":observation.snapshot_identity,
            "bank_verified":false
        });
        qualification["header"] = json!(pin(root, "header", &header.to_string())?);
        let doc = Review {
            schema: APPROVAL.into(),
            campaign: observation.campaign,
            boot: observation.boot.clone(),
            generation: 14,
            epoch: N,
            ticket: observation.ticket.clone(),
            original: r2::Bound {
                path: root.join("old"),
                sha256: CONFIG.into(),
            },
            replacement: pin(root, "new", "new")?,
            qualification: pin(root, "qualification", &qualification.to_string())?,
            observation,
            one_time_handback: true,
            issued_at: 60,
            valid_until: 3660,
        };
        Ok((doc, qualification))
    }

    #[test]
    fn exact_handoff_and_fresh_approval_required() -> Result<()> {
        let root = tempfile::tempdir()?;
        let (doc, _) = fixture(root.path())?;
        let o = &doc.observation;
        doc.check(o, 60)?;
        doc.check(o, 3659)?;
        for at in [59, 3660, i64::MAX] {
            assert!(doc.check(o, at).is_err());
        }
        for alter in [
            |d: &mut Review| d.schema = "generation-supervisor-restore-approval-v1".into(),
            |d: &mut Review| d.epoch += 1,
            |d: &mut Review| d.boot.clear(),
            |d: &mut Review| d.generation += 1,
            |d: &mut Review| d.one_time_handback = false,
            |d: &mut Review| d.issued_at = i64::MIN,
            |d: &mut Review| d.valid_until += 1,
            |d: &mut Review| d.observation.attempt = 1,
            |d: &mut Review| d.observation.history.migration_sha256 = sha("foreign"),
            |d: &mut Review| d.observation.artifacts.swap(0, 1),
            |d: &mut Review| d.observation.history.first_artifacts.swap(0, 1),
            |d: &mut Review| d.observation.predecessor_sha256.clear(),
            |d: &mut Review| d.observation.replacement.handoff = "staged".into(),
            |d: &mut Review| d.observation.replacement.reader_plan_sha256 = sha("foreign"),
            |d: &mut Review| d.observation.replacement.provenance_sha256 = sha("foreign"),
            |d: &mut Review| d.observation.replacement.attempt = 3,
            |d: &mut Review| d.observation.history.second_artifacts.swap(0, 1),
            |d: &mut Review| d.observation.history.rooted_retry = sha("wrong"),
            |d: &mut Review| d.observation.history.rooted_review = sha("wrong"),
            |d: &mut Review| d.observation.dump_sha256 = sha("wrong"),
            |d: &mut Review| d.observation.replay_failure_sha256 = sha("wrong"),
            |d: &mut Review| d.observation.failure = sha("wrong"),
            |d: &mut Review| d.observation.drain_sha256 = sha("wrong"),
            |d: &mut Review| d.observation.order_sha256 = sha("wrong"),
            |d: &mut Review| d.observation.retry_authorized = true,
        ] {
            let mut changed = doc.clone();
            alter(&mut changed);
            assert!(changed.check(o, 60).is_err());
        }
        let mut wrong = serde_json::to_value(doc)?;
        wrong["observation"]["test_only"] = json!(true);
        assert!(serde_json::from_value::<Review>(wrong).is_err());
        Ok(())
    }

    #[test]
    fn raw_buffer_only_cannot_qualify_the_cold_load() -> Result<()> {
        let root = tempfile::tempdir()?;
        for (key, body) in [
            ("old_loader", include_str!("sbpf/before.json")),
            ("new_loader", include_str!("sbpf/after.json")),
        ] {
            let (mut doc, mut q) = fixture(root.path())?;
            doc.check(&doc.observation, 60)?;
            let mut raw: Value = serde_json::from_str(body)?;
            assert_eq!(raw["cold_image_bytes"], 937_648);
            let fields = raw.as_object_mut().unwrap();
            fields.remove("cold_image_bytes").unwrap();
            fields.remove("cold_image_sha256").unwrap();
            q[key] = json!(pin(root.path(), "raw", &raw.to_string())?);
            doc.qualification = pin(root.path(), "qualification", &q.to_string())?;
            assert!(doc.check(&doc.observation, 60).is_err(), "{key}");
        }
        Ok(())
    }

    #[test]
    fn qualification_requires_independent_loaders_exact_program_and_signed_transaction()
    -> Result<()> {
        let root = tempfile::tempdir()?;
        let (mut doc, q) = fixture(root.path())?;
        for (key, wrong) in [
            (
                "schema",
                json!("generation-supervisor-rooted-restore-qualification-v1"),
            ),
            ("old_loader", q["new_loader"].clone()),
            ("new_loader", q["transcript"].clone()),
            ("independent", q["new_loader"].clone()),
            (
                "old_loader",
                json!(pin(root.path(), "unrelated", "foreign")?),
            ),
            (
                "new_loader",
                json!(pin(root.path(), "other", "unverified")?),
            ),
            ("independent_agreement", json!(false)),
            ("old_error", json!("InvalidFileHeader")),
            ("deployment_slot", json!(431984064)),
            ("activation_slot", json!(0)),
            ("sbpf_version", json!(2)),
            ("new_loader_verified", json!(false)),
            ("program_sha256", json!(sha("different ELF"))),
            ("transaction_sha256", json!(sha("different tx"))),
            ("node_sha256", json!(NODE)),
            ("runtime_revision", json!(SOURCE)),
            ("reader_plan_sha256", json!(sha("old reader"))),
            ("provenance_sha256", json!(sha("old provenance"))),
            ("transcript", json!(pin(root.path(), "empty", "")?)),
            ("tests_passed", json!(false)),
            ("tests_run", json!(0)),
            ("exit", json!(1)),
            ("production", json!(true)),
            ("physically_drained", json!(false)),
            ("rooted_runtime_verified", json!(false)),
            ("command_nofile_max", json!(0)),
            ("snapshot_sha256", json!(sha("substitute"))),
            ("bank_epoch", json!(1000)),
            ("rent_collector_all_zero", json!(false)),
            ("extra", Value::Null),
        ] {
            let mut changed = q.clone();
            changed[key] = wrong;
            doc.qualification = pin(root.path(), "qualification", &changed.to_string())?;
            assert!(doc.check(&doc.observation, 60).is_err(), "{key}");
        }
        doc.qualification = pin(root.path(), "qualification", &q.to_string())?;
        doc.check(&doc.observation, 60)?;
        for item in [
            "new-loader",
            "old-loader",
            "independent",
            "transcript",
            "header",
        ] {
            let path = root.path().join(item);
            let bytes = fs::read(&path)?;
            fs::write(&path, "changed")?;
            assert!(doc.check(&doc.observation, 60).is_err(), "{item}");
            fs::write(&path, bytes)?;
        }
        Ok(())
    }

    #[test]
    fn rooted_header_must_include_new_profile_on_same_real_archive() -> Result<()> {
        let root = tempfile::tempdir()?;
        let (mut doc, mut q) = fixture(root.path())?;
        let original: Value = serde_json::from_slice(&fs::read(root.path().join("header"))?)?;
        for (path, bad) in [
            (
                "/generation_profile",
                json!(format!(
                    "jetstreamer-node/0.9.0/old-faithful-to-horizon-v2-rooted-snapshot-v1@{}",
                    "b".repeat(40)
                )),
            ),
            ("/snapshot/inode", json!(0)),
            ("/stored_epoch", json!(999)),
            ("/scheduled_epoch", json!(1000)),
            ("/retired", json!(false)),
            ("/zero_rent", json!(false)),
            ("/bank_verified", json!(true)),
        ] {
            let mut changed = original.clone();
            *changed.pointer_mut(path).unwrap() = bad;
            q["header"] = json!(pin(root.path(), "header", &changed.to_string())?);
            doc.qualification = pin(root.path(), "qualification", &q.to_string())?;
            assert!(doc.check(&doc.observation, 60).is_err(), "{path}");
        }
        Ok(())
    }

    #[test]
    fn only_authenticated_third_warmup_exit_can_be_reviewed() {
        let view = json!({"epoch":N,"attempt":3,"class":"unknown","phase":"warmup","exit":1,
            "failure_sha256":REPAIR,"result_sha256":RESULT,"drain_sha256":DRAIN,
            "parent_sha256":NODE,"worker_sha256":NODE,"guard_reported":null,"exhausted":null,
            "capture":{"generic_engine_exit":true,"action":{"spec_sha":ORDER,"guard_safe":false},"replay_failure":"checked_v2"},
            "diagnostic":{"spec_sha256":ORDER,"exit":1,"signal":null,"phase":"warmup","stderr_hint":"transaction_mismatch",
                "trace":{"last":{"stage":"failure","activity":"execute",
                    "current":{"slot":431984064,"entry":45,"tx_start":91,"tx_count":4},
                    "applied":{"slot":431984064,"entry":44}}},
                "resources":{"memory_oom_events":0,"memory_oom_kill_events":0,"pids_max_events":0}}});
        assert!(failed_warmup(&view));
        for (path, wrong) in [
            ("/epoch", json!(999)),
            ("/attempt", json!(2)),
            ("/class", json!("capacity")),
            ("/guard_reported", json!("measurement failed")),
            ("/exhausted", json!("disk")),
            ("/failure_sha256", json!(FAILURE)),
            ("/drain_sha256", json!(RESULT)),
            ("/result_sha256", json!(sha("result"))),
            ("/parent_sha256", json!(OLD_NODE)),
            ("/capture/generic_engine_exit", json!(false)),
            ("/capture/action/spec_sha", json!(sha("changed"))),
            ("/capture/action/guard_safe", json!(true)),
            ("/capture/replay_failure", json!("absent")),
            ("/diagnostic/stderr_hint", json!("unknown")),
            ("/diagnostic/exit", json!(101)),
            ("/diagnostic/phase", json!("generate")),
            ("/diagnostic/signal", json!(libc::SIGKILL)),
            ("/diagnostic/trace/last/current/tx_start", json!(94)),
            ("/diagnostic/trace/last/current/slot", json!(431984077)),
            ("/diagnostic/trace/last/applied/entry", json!(45)),
            ("/diagnostic/trace/last/stage", json!("sample")),
            ("/diagnostic/trace/last/activity", json!("verify")),
            ("/diagnostic/resources/memory_oom_events", json!(1)),
            ("/diagnostic/resources/memory_oom_kill_events", json!(1)),
            ("/diagnostic/resources/pids_max_events", Value::Null),
        ] {
            let mut changed = view.clone();
            *changed.pointer_mut(path).unwrap() = wrong;
            assert!(!failed_warmup(&changed), "{path}");
        }
    }

    #[test]
    fn retirement_is_specific_to_the_diagnostic_and_cannot_clear_a_replay_handoff() -> Result<()> {
        let (_root, db, _, _, original, diag, _) =
            crate::engine::diagnostic::closed_status_fixture()?;
        let digest = sha("diagnostic drain");
        DiagnosticHandoff::Complete.verify(&db, &diag, &digest)?;
        for (operation, drain) in [(original.id, digest.as_str()), (diag.id, DRAIN)] {
            let error = DiagnosticHandoff::A4Accounts { operation, drain }
                .verify(&db, &diag, &digest)
                .unwrap_err();
            assert_eq!(error.to_string(), "different diagnostic account retirement");
        }
        let key = format!("diagnostic_accounts:{}", diag.id);
        let cursor = json!({
            "binding":{},
            "progress":{"accounts":421344,"indexes":8193,"allocated":4096,
                "preserved":sha("proof"),"remaining":1,"suffixes":[sha("remaining")]}
        });
        put(&db.conn, &key, &cursor)?;
        assert!(
            DiagnosticHandoff::Complete
                .verify(&db, &diag, &digest)
                .is_err()
        );
        assert_eq!(get::<Value>(&db.conn, &key)?, Some(cursor));
        Ok(())
    }

    #[test]
    fn supersession_requires_unreleased_exact_original_rows() -> Result<()> {
        let (_tmp, db, _, _) = crate::engine::abort_fixture()?;
        let c = &db.conn;
        let row = json!({"epoch":1000,"attempt":2,"reason":repair::RETRY});
        let key = "superseded:1000:2";
        put(c, key, &row)?;
        assert!(retained(c, 2).is_err());
        let digest = crate::state::evidence(c, N, "superseded", &row)?;
        assert_eq!(retained(c, 2)?, row);
        put(c, "superseded:1000:1", &row)?;
        assert!(retained(c, 1).is_err());
        put(c, &format!("released:{digest}"), &true)?;
        assert!(retained(c, 2).is_err());
        Ok(())
    }

    #[test]
    fn operation_and_storage_cannot_overlap_previous_attempts() -> Result<()> {
        let root = tempfile::tempdir()?;
        let (doc, _) = fixture(root.path())?;
        let o = doc.observation;
        let h = &o.history;
        assert!(disjoint(h, &o.artifacts, o.operation));
        for id in [h.diagnostic, h.original, h.second] {
            assert!(!disjoint(h, &o.artifacts, id));
        }
        for prior in h.first_artifacts.iter().chain(&h.second_artifacts) {
            let mut duplicate = o.artifacts;
            duplicate[1] = *prior;
            assert!(!disjoint(h, &duplicate, o.operation));
        }
        Ok(())
    }

    #[test]
    fn unrelated_attempt_and_running_controller_cannot_open_handback() -> Result<()> {
        let (_root, db, e, id) = crate::engine::abort_fixture()?;
        let root = tempfile::tempdir()?;
        let (doc, _) = fixture(root.path())?;
        put(&db.conn, "pause", &true)?;
        let owner = crate::engine::register(&db, true)?;
        assert!(offline(&db).is_err());
        drop(owner);
        offline(&db)?;
        assert!(inspect_sbpf_restore(&db, &doc.original, &id, &doc.replacement).is_err());
        assert_eq!(db.epoch(e.epoch)?, e);
        assert!(repair::pending_retry(&db.conn, e.epoch)?.is_none());
        Ok(())
    }
}
