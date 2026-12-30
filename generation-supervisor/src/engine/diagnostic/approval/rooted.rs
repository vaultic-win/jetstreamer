//! One paused handback for the independently qualified E1000 runtime. The
//! spent handoff, the failed diagnostic and both failed production orders are
//! evidence only. None of them supplies the qualification.
use super::*;

const N: u64 = 1000;
const SLOT: u64 = 431_981_560;
const BYTES: u64 = 108_260_267_354;
const GENERATION: &str = "1783867713260395";
const SNAPSHOT: &str = "23be3d211dfda484fd8b0649f589516edcefb010bdfc881e1de28b0a2b8c64fc";
// SHA-256 of the 138 UTF-8 bytes in the checked stderr_excerpt itself,
// without JSON quoting or an appended newline. Identical for both failures.
const ASSERTION: &str = "b8c5ba6e2e63d5f736f3a37667427ebb41af6b7f7832bf6749e3b32033344731";
const APPROVAL: &str = "generation-supervisor-rooted-restore-approval-v1";
const VIEW: &str = "generation-supervisor-rooted-restore-observation-v1";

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
    handoff_sha256: String,
    migration_sha256: String,
    original: Uuid,
    original_drain: String,
    diagnostic: Uuid,
    diagnostic_drain: String,
    first_artifacts: [Uuid; 3],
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
                && !self.ticket.is_empty()
                && o.schema == VIEW
                && o.attempt == 2
                && !o.retry_authorized
                && o == current
                && self.original.sha256 == o.config_sha256
                && self.original.sha256 != self.replacement.sha256
                && self.original.path != self.replacement.path
                && o.snapshot_slot == SLOT
                && o.snapshot_bytes == BYTES
                && o.snapshot_generation == GENERATION
                && o.snapshot_sha256 == SNAPSHOT
                && next.attempt == 3
                && next.handoff == "gcs"
                && next.node_sha256 != o.node_sha256
                && repair::digest(&next.node_sha256, 64)
                && repair::digest(&next.source_revision, 40)
                && repair::digest(&next.reader_plan_sha256, 64)
                && next.reader_plan_sha256.bytes().any(|b| b != b'0')
                && repair::digest(&next.provenance_sha256, 64)
                && next.provenance_sha256.bytes().any(|b| b != b'0'),
            "wrong E1000 restore review subject"
        );
        ensure!(
            0 < o.observed_at
                && o.observed_at <= self.issued_at
                && self.issued_at <= at
                && at < self.valid_until
                && self.valid_until - self.issued_at <= 3600,
            "expired or future rooted restore review"
        );
        let q: Qualification = serde_json::from_slice(&self.qualification.read()?)?;
        ensure!(
            q.schema == "generation-supervisor-rooted-restore-qualification-v1"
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
                && q.transcript.sha256 != sha("")
                && ![
                    &o.failure,
                    &o.result_sha256,
                    &o.order_sha256,
                    &o.diagnostic_drain,
                    &o.original_drain,
                    &o.drain_sha256
                ]
                .contains(&&q.transcript.sha256),
            "missing independent rooted runtime qualification"
        );
        // Independent test qualification, plus an observation of the real A2
        // archive by this image. This observation must never claim validation
        // of the Bank. Only the fresh replay can do that.
        let header: Value = serde_json::from_slice(&q.header.read()?)?;
        ensure!(
            q.header.sha256 != q.transcript.sha256
                && header
                    == json!({
                        "schema":"jetstreamer-rooted-snapshot-header-v1",
                        "source_revision":next.source_revision,
                        "generation_profile":format!("jetstreamer-node/0.9.0/old-faithful-to-horizon-v2-rooted-snapshot-v1@{}",next.source_revision),
                        "slot":SLOT, "accounts_hash":"CBAyMJyZkq1uSJhJSbUSiJZdjTeykA6nyuChXaH2PDwY",
                        "storage_slots":421_344, "stored_epoch":0, "scheduled_epoch":999,
                        "retired":true, "zero_rent":true, "snapshot":o.snapshot_identity,
                        "bank_verified":false
                    }),
            "different A2 snapshot or incompatible historical loader"
        );
        q.transcript.verify()
    }
}

// The checked guardian projections contain a redacted assertion. They
// cannot tell us its operands. The separate qualification attests to those.
fn matching_assertion(second: &Value, diagnostic: &Value) -> bool {
    let Some(text) = second["stderr_excerpt"].as_str() else {
        return false;
    };
    text.len() == 138
        && sha(text) == ASSERTION
        && diagnostic["stderr_excerpt"].as_str() == Some(text)
}

// ReplayTrace::setup(effective_start) publishes one empty sample before
// opening the snapshot. Both failures retained that frame in all four
// recent samples, with no cursor, activity, applied entries or counts.
fn stopped_at_setup(d: &Value, memory_max_events: u64) -> bool {
    let frame = &d["trace"]["last"];
    d["exit"] == 1
        && d.get("signal") == Some(&Value::Null)
        && d["phase"] == "warmup"
        && d["slot"].is_null()
        && d["stderr_hint"] == "unknown"
        && *frame == json!({
            "version":1, "seq":1, "epoch":N, "stage":"sample",
            "activity":null, "current":null, "applied":null,
            "counts":{"latest_slot":0, "last_tx_slot":0, "last_entry_slot":0,
                "last_block_meta_slot":0, "last_account_update_slot":0,
                "tx_count":0, "account_update_count":0}
        })
        && d["trace"]["missing_frames"] == 0
        && d["trace"]["rejected_frames"] == 0
        && d["trace"]["stderr_fallback"] == false
        && d["recent"].as_array().is_some_and(|points| {
            points.len() == 4 && points.iter().all(|p| &p["trace"] == frame)
        })
        && d["execution_mismatch"].is_null()
        && d["worker_execution"].is_null()
        && (d["progress_counts"]["transactions"].is_null()
            || d["progress_counts"]["transactions"] == 0)
        // memory.max pressure and an OOM event are distinct counters.
        && d["resources"]["memory_max_events"] == memory_max_events
        && d["resources"]["memory_oom_events"] == 0
        && d["resources"]["memory_oom_kill_events"] == 0
        && d["resources"]["pids_max_events"] == 0
}

fn before_slot(view: &Value) -> bool {
    view["exit"] == 1
        && view["class"] == "unknown"
        && view["epoch"] == N
        && view["attempt"] == 2
        && view["phase"] == "warmup"
        && view["last_slot"].is_null()
        && view["transactions"].is_null()
        && view["guard_reported"].is_null()
        && view["exhausted"].is_null()
        && view["capture"]["generic_engine_exit"] == true
        && view["capture"]["replay_failure"] == "checked_v2"
        && view["capture"]["stderr_excerpt_retained"] == true
        && stopped_at_setup(&view["diagnostic"], 18_061)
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
        generation > 0 && get::<i64>(c, "follow")?.is_some_and(|g| g > 0 && g <= generation)
            && target::single_epoch(&cfg, &current)? == N && follow::restricted(db)?
            && get::<String>(c, "approved_config")?.as_ref() == Some(&pin.sha256)
            && get::<Gcloud>(c, "gcloud")?.is_some()
            && eligible(&e) && e.attempt == 2 && e.private_tail.is_none()
            && e.restart_after <= now() && ready_for_dispatch(db, &e)?
            && !storage::repair_in_transit(c, N, ticket)?
            && load(c, &e)?.is_none() && !ticket.is_empty()
            && c.query_row::<bool,_,_>(
                "SELECT (SELECT count(*) FROM effects WHERE epoch=?1 AND kind='diagnostic')=1
                    AND (SELECT count(*) FROM effects WHERE epoch=?1 AND kind='warmup')=2
                    AND NOT EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND
                        (json_type(spec,'$.attempt') IS NOT 'integer' OR json_extract(spec,'$.attempt') NOT IN (1,2)))
                    AND (SELECT count(*) FROM turns WHERE epoch=?1 AND ticket=?2)=1",
                params![N,ticket],|r|r.get(0))?,
        "requires the untouched E1000 attempt 2 failure"
    );
    let ticket_sha256 = request::ticket_digest(db, N, ticket)?;
    let view = repair::lane_incident(db, N, ticket)?.context("missing second failure")?;
    let order = repair::diagnostic_source(db, &e, ticket)?.context("unconfirmed second replay")?;
    ensure!(
        before_slot(&view)
            && order.boot == boot()?
            && order.trace_sender.is_none()
            && order.generation <= generation
            && order.id.to_string() == view["operation"]
            && order.plan.worker == order.plan.node
            && order.plan.bootstrap_handoff.is_none()
            && order.plan.snapshot.generation == GENERATION
            && order.plan.snapshot.size == BYTES
            && order
                .plan
                .snapshot_path()
                .file_name()
                .and_then(|s| s.to_str())
                .is_some_and(|name| name.starts_with("snapshot-431981560-")),
        "requires the pre-slot failure of the exact GCS replay"
    );
    target::check_inputs(db, &cfg, &e, &order)?;
    let file = acquired_snapshot(db, &e, &order)?;
    ensure!(
        file.sha256 == SNAPSHOT && file.bytes == BYTES && file.identity.link_count == 1,
        "different bootstrap image"
    );

    let handoff_sha256 = get::<String>(c, follow::KEY)?.context("missing original handoff")?;
    let old = receipt(c, N, "diagnostic_follow", &handoff_sha256)?;
    let migration_sha256 =
        get::<String>(c, "diagnostic-follow-migrated:1000")?.context("missing v1 migration")?;
    let migrated = receipt(c, N, "diagnostic_follow_migration", &migration_sha256)?;
    let archived = get::<Value>(c, "superseded:1000:1")?.context("missing A1 proof")?;
    let run: Run = get(c, &key(N, 1))?.context("missing A1 diagnostic")?;
    let original_drain = old["original_drain"]
        .as_str()
        .context("missing A1 drain")?
        .to_owned();
    follow::supersession(c, &archived, N, 1, run.original, &original_drain)?;
    let diag = effect(db, run.operation)?;
    let result = old["result_sha256"]
        .as_str()
        .context("missing diagnostic result")?;
    let drained = status_drain(db, &diag, result, run.original, &run.ticket)?;
    cleanup::accounts::check_handoff(db, &diag, &drained.sha256)?;
    let status = receipt(c, N, "diagnostic_drain", &drained.sha256)?;
    let prior: ResultFile = serde_json::from_slice(
        &r2::Bound {
            path: diag.dir.join("result.json"),
            sha256: result.to_owned(),
        }
        .read()?,
    )?;
    let (state, detail) = outcome(&diag, &prior)?;
    ensure!(
        state == "failed"
            && prior.error.as_deref()
                == Some("Warm up failed: Warm up engine returned Some(1), outputs retained")
            && status["sample"]["slot"].is_null()
            && status["sample"]["tx"].is_null()
            && stopped_at_setup(&detail, 21_783)
            && matching_assertion(&view["diagnostic"], &detail),
        "different redacted restore assertion in the failed diagnostic"
    );
    ensure!(
        old["schema"] == "generation-supervisor-diagnostic-follow-v1"
            && old["controller"]["boot"] == order.boot
            && old["operation"] == json!(run.operation)
            && old["ticket"] == run.ticket
            && old["diagnostic_drain"] == drained.sha256
            && run.receipt.as_ref() == Some(&drained.sha256)
            && status["state"] == "failed"
            && diag.attempt == 1
            && diag.digest()? == run.spec
            && order.id != run.original
            && order.id != run.operation
            && migrated["handoff"] == handoff_sha256
            && migrated["fresh_config"] == json!(pin)
            && migrated["runtime_sha256"] == cfg.runtime_hash(&current)?
            && !get::<bool>(
                c,
                &format!(
                    "released:{}",
                    migrated["superseded_sha256"]
                        .as_str()
                        .context("missing supersession")?
                )
            )?
            .unwrap_or(false),
        "different migration, bootstrap or diagnostic"
    );
    let first_artifacts: [Uuid; 3] = serde_json::from_value(archived["artifacts"].clone())?;
    let artifacts: [Uuid; 3] = e.artifacts.as_slice().try_into()?;
    let rows = storage::explain(c, &db.config.node)?;
    ensure!(
        first_artifacts
            .iter()
            .chain(&artifacts)
            .collect::<BTreeSet<_>>()
            .len()
            == 6
            && !rows.iter().any(|r| r.epoch == N && r.creator == "e1000-a3"),
        "overlapping artifacts or preallocated attempt 3"
    );
    for (attempt, ids) in [(1, first_artifacts), (2, artifacts)] {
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
    let predecessor = r2::export_predecessor(db, &e)?;
    let replacement: Replacement =
        serde_json::from_value(replacement::check_rooted(db, &cfg, next, N, 2, &file)?)?;
    ensure!(replacement.handoff == "gcs", "staged handoff forbidden");
    let observation = Observation {
        schema: VIEW.into(),
        campaign: db.config.id,
        boot: order.boot.clone(),
        generation,
        epoch: N,
        attempt: 2,
        ticket: ticket.into(),
        ticket_sha256,
        config_sha256: pin.sha256.clone(),
        handoff_sha256,
        migration_sha256,
        original: run.original,
        original_drain,
        diagnostic: run.operation,
        diagnostic_drain: drained.sha256,
        first_artifacts,
        artifacts,
        operation: order.id,
        order_sha256: order.digest()?,
        result_sha256: serde_json::from_value(view["result_sha256"].clone())?,
        drain_sha256: serde_json::from_value(view["drain_sha256"].clone())?,
        failure: serde_json::from_value(view["failure_sha256"].clone())?,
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

pub fn inspect_rooted_restore(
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
// generation). Reconfirm every retained inode and both production drains on
// the writer side, keeping this lease through the disposition transaction.
fn locked<'a>(db: &'a State, o: &Observation) -> Result<Store<'a>> {
    let storage = store(db)?;
    for (attempt, ids, id, hash) in [
        (1, &o.first_artifacts, o.original, &o.original_drain),
        (2, &o.artifacts, o.operation, &o.drain_sha256),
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
                && order.plan.node.sha256 == o.node_sha256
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
                order.plan.bootstrap_handoff.is_none() && order.digest()? == o.order_sha256,
                "different second order"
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
    let archived = get::<Value>(c, "superseded:1000:2")?.context("missing protected A2")?;
    ensure!(
        get::<r2::Bound>(c, routes::RESTORE_PENDING)?.as_ref() == Some(pin)
            && doc.schema == APPROVAL
            && doc.campaign == db.config.id
            && doc.epoch == N
            && doc.boot == boot()?
            && e.phase == Phase::Reconcile
            && e.attempt == 2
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
        "different pending rooted restore handback"
    );
    repair::replay_restart(db, &e, &retry)?;
    let r = cfg.validate(db)?;
    ensure!(follow::restricted(db)?, "lost E1000 restriction");
    follow::check_release(db, cfg, &r)?;
    repair::check_retry_dispatch(c, &e, cfg, &r.source_revision, None)
}

pub fn approve_rooted_restore(path: &Path, pin: &r2::Bound, finish_only: bool) -> Result<()> {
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
            ensure!(
                doc.generation == db.generation,
                "stale rooted restore review"
            );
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
            "schema":"generation-supervisor-rooted-restore-qualification-v1",
            "source_revision":"b".repeat(40),"node_sha256":sha("new node"),
            "reader_plan_sha256":sha("new reader plan"),
            "provenance_sha256":sha("independent rooted provenance"),
            "transcript":pin(root,"transcript","independently checked")?,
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
            generation: 12,
            epoch: N,
            attempt: 2,
            ticket: "ticket".into(),
            ticket_sha256: sha("ticket"),
            config_sha256: sha("old"),
            handoff_sha256: sha("v1"),
            migration_sha256: sha("migration"),
            original: Uuid::new_v4(),
            original_drain: sha("first drain"),
            diagnostic: Uuid::new_v4(),
            diagnostic_drain: sha("diagnostic"),
            first_artifacts: std::array::from_fn(|_| Uuid::new_v4()),
            artifacts: std::array::from_fn(|_| Uuid::new_v4()),
            operation: Uuid::new_v4(),
            order_sha256: sha("order"),
            result_sha256: sha("result"),
            drain_sha256: sha("drain"),
            failure: sha("failure"),
            observed_at: 50,
            node_sha256: sha("old node"),
            snapshot_slot: SLOT,
            snapshot_bytes: BYTES,
            snapshot_generation: GENERATION.into(),
            snapshot_sha256: SNAPSHOT.into(),
            snapshot_identity: (&fs::symlink_metadata(root.join("transcript"))?).into(),
            predecessor_sha256: sha("predecessor"),
            replacement: Replacement {
                attempt: 3,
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
            "generation_profile":format!("jetstreamer-node/0.9.0/old-faithful-to-horizon-v2-rooted-snapshot-v1@{}", "b".repeat(40)),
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
            generation: 12,
            epoch: N,
            ticket: observation.ticket.clone(),
            original: pin(root, "old", "old")?,
            replacement: pin(root, "new", "new")?,
            qualification: pin(root, "qualification", &qualification.to_string())?,
            observation,
            one_time_handback: true,
            issued_at: 60,
            valid_until: 3660,
        };
        Ok((doc, qualification))
    }

    const EXCERPT: &str = "thread '[redacted]' panicked at [redacted]\nassertion [redacted] failed\nerror: failed to load snapshot [redacted]";

    #[test]
    fn authenticated_redacted_assertion_survives_incident_projection() -> Result<()> {
        let (_root, db, n, ticket) = crate::engine::review_fixture(Some(EXCERPT))?;
        let view = repair::lane_incident(&db, n, &ticket)?.context("missing incident")?;
        assert_eq!(view["exit"], 1);
        assert_eq!(view["class"], "unknown");
        assert_eq!(view["capture"]["generic_engine_exit"], true);
        assert_eq!(view["capture"]["stderr_excerpt_retained"], true);
        let d = &view["diagnostic"];
        assert_eq!(d.get("signal"), Some(&Value::Null));
        assert_eq!(d["stderr_excerpt"], EXCERPT);
        // A plausible synthetic excerpt cannot stand in for the two
        // matching digest-pinned guardian records.
        assert!(!matching_assertion(d, d));
        // This fixture actually reached Generate. Matching text grants no
        // permission if the attempt, phase or slot contradict the incident.
        assert!(!before_slot(&view));
        Ok(())
    }

    #[test]
    fn second_snapshot_assertion_must_precede_slot_execution() {
        let frame = json!({"version":1,"seq":1,"epoch":1000,"stage":"sample",
            "activity":null,"current":null,"applied":null,
            "counts":{"latest_slot":0,"last_tx_slot":0,"last_entry_slot":0,
                "last_block_meta_slot":0,"last_account_update_slot":0,
                "tx_count":0,"account_update_count":0}});
        let v = json!({"epoch":N,"attempt":2,"class":"unknown","phase":"warmup","exit":1,
            "last_slot":null,"transactions":null,"guard_reported":null,"exhausted":null,
            "capture":{"generic_engine_exit":true,"replay_failure":"checked_v2","stderr_excerpt_retained":true},
            "diagnostic":{"phase":"warmup","exit":1,"signal":null,"slot":null,
                "stderr_hint":"unknown","progress_counts":{"transactions":0},
                "recent":vec![json!({"trace":frame});4],
                "trace":{"last":frame,"received_at":1,"missing_frames":0,
                    "rejected_frames":0,"stderr_fallback":false},
                "resources":{"memory_max_events":18061,"memory_oom_events":0,
                    "memory_oom_kill_events":0,"pids_max_events":0}}});
        assert!(before_slot(&v));
        assert!(!stopped_at_setup(&v["diagnostic"], 21_783));
        let mut prior = v["diagnostic"].clone();
        prior["resources"]["memory_max_events"] = json!(21783);
        assert!(stopped_at_setup(&prior, 21_783));
        for (field, bad) in [
            ("/epoch", json!(1001)),
            ("/attempt", json!(1)),
            ("/phase", json!("generate")),
            ("/exit", json!(101)),
            ("/exit", Value::Null),
            ("/diagnostic/exit", Value::Null),
            ("/diagnostic/signal", json!(libc::SIGABRT)),
            ("/diagnostic/stderr_hint", json!("panic")),
            ("/capture/stderr_excerpt_retained", json!(false)),
            ("/class", json!("conflict")),
            ("/transactions", json!(1)),
            ("/last_slot", json!(SLOT)),
            ("/diagnostic/signal", json!(libc::SIGKILL)),
            ("/diagnostic/slot", json!(SLOT + 1)),
            ("/diagnostic/progress_counts/transactions", json!(1)),
            ("/capture/generic_engine_exit", json!(false)),
            ("/capture/replay_failure", json!("absent")),
            ("/exhausted", json!("disk")),
            ("/guard_reported", json!("runtime")),
            ("/diagnostic/resources/memory_oom_events", json!(1)),
            ("/diagnostic/resources/memory_oom_kill_events", Value::Null),
            ("/diagnostic/resources/pids_max_events", json!(1)),
            ("/diagnostic/resources/memory_max_events", json!(0)),
            ("/diagnostic/trace", Value::Null),
            ("/diagnostic/trace/last/seq", json!(2)),
            ("/diagnostic/trace/last/stage", json!("failure")),
            ("/diagnostic/trace/last/counts/latest_slot", json!(SLOT)),
            ("/diagnostic/trace/last/activity", json!("start")),
            ("/diagnostic/trace/last/applied", json!({"slot":SLOT+1})),
            ("/diagnostic/trace/rejected_frames", json!(1)),
            ("/diagnostic/trace/missing_frames", json!(1)),
            ("/diagnostic/trace/stderr_fallback", json!(true)),
            ("/diagnostic/recent", json!([])),
            ("/diagnostic/recent/0/trace/current", json!({"slot":SLOT+1})),
            ("/diagnostic/recent/3/trace/counts/tx_count", json!(1)),
        ] {
            let mut changed = v.clone();
            *changed.pointer_mut(field).unwrap() = bad;
            assert!(!before_slot(&changed), "{field}");
        }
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
            |d: &mut Review| d.observation.migration_sha256 = sha("foreign"),
            |d: &mut Review| d.observation.artifacts.swap(0, 1),
            |d: &mut Review| d.observation.first_artifacts.swap(0, 1),
            |d: &mut Review| d.observation.predecessor_sha256.clear(),
            |d: &mut Review| d.observation.replacement.handoff = "staged".into(),
            |d: &mut Review| d.observation.replacement.reader_plan_sha256 = sha("foreign"),
            |d: &mut Review| d.observation.replacement.provenance_sha256 = sha("foreign"),
            |d: &mut Review| d.observation.replacement.attempt = 4,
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
    fn tests_or_diagnostic_alone_cannot_qualify_an_image() -> Result<()> {
        let root = tempfile::tempdir()?;
        let (mut doc, q) = fixture(root.path())?;
        for (field, bad) in [
            ("epoch", json!(999)),
            ("snapshot_generation", json!(1783867713260395u64)),
            ("snapshot_bytes", json!(BYTES + 1)),
            ("snapshot_slot", json!(SLOT + 1)),
            ("snapshot_sha256", json!(sha("foreign"))),
            ("runtime", json!("test")),
            ("runtime_revision", json!(" ")),
            ("runtime_revision", json!("a".repeat(40))),
            ("reader_plan_sha256", json!(sha("foreign reader plan"))),
            (
                "provenance_sha256",
                json!(sha("changed reader expectation")),
            ),
            ("node_sha256", json!(sha("old node"))),
            ("source_revision", json!("a".repeat(40))),
            ("bank_epoch", json!(0)),
            ("rent_collector_epoch", json!(999)),
            ("rent_collector_all_zero", json!(false)),
            ("rooted_runtime_verified", json!(false)),
            ("production", json!(true)),
            ("test_only", json!(true)),
            ("exit", json!(101)),
            ("tests_passed", json!(false)),
            ("tests_run", json!(0)),
            ("physically_drained", json!(false)),
            ("command_nofile_max", json!(0)),
            ("transcript", json!(pin(root.path(), "result", "result")?)),
        ] {
            let mut changed = q.clone();
            changed[field] = bad;
            doc.qualification = pin(root.path(), "qualification", &changed.to_string())?;
            assert!(doc.check(&doc.observation, 60).is_err(), "{field}");
        }
        doc.qualification = pin(root.path(), "qualification", &q.to_string())?;
        doc.check(&doc.observation, 60)?;
        fs::write(root.path().join("transcript"), "changed")?;
        assert!(doc.check(&doc.observation, 60).is_err());
        Ok(())
    }

    #[test]
    fn real_header_must_belong_to_the_same_input_and_cannot_claim_bank_validation() -> Result<()> {
        let root = tempfile::tempdir()?;
        let (mut doc, mut q) = fixture(root.path())?;
        let header: Value = serde_json::from_slice(&fs::read(root.path().join("header"))?)?;
        for (key, replacement) in [
            ("/stored_epoch", json!(999)),
            ("/scheduled_epoch", json!(1000)),
            ("/zero_rent", json!(false)),
            ("/retired", json!(false)),
            ("/storage_slots", json!(1)),
            ("/bank_verified", json!(true)),
            ("/generation_profile", json!("stock")),
            ("/snapshot/inode", json!(0)),
            ("/source_revision", json!("a".repeat(40))),
            ("/accounts_hash", json!("another")),
        ] {
            let mut changed = header.clone();
            *changed.pointer_mut(key).unwrap() = replacement;
            q["header"] = json!(pin(root.path(), "header", &changed.to_string())?);
            doc.qualification = pin(root.path(), "qualification", &q.to_string())?;
            assert!(doc.check(&doc.observation, 60).is_err(), "{key}");
        }
        Ok(())
    }

    #[test]
    fn image_and_reader_need_the_same_nonzero_provenance_digest() -> Result<()> {
        let root = tempfile::tempdir()?;
        let (mut doc, mut q) = fixture(root.path())?;
        let mut wrong = serde_json::to_value(&doc)?;
        wrong["observation"]["replacement"]
            .as_object_mut()
            .unwrap()
            .remove("provenance_sha256");
        assert!(serde_json::from_value::<Review>(wrong).is_err());
        q.as_object_mut().unwrap().remove("provenance_sha256");
        doc.qualification = pin(root.path(), "qualification", &q.to_string())?;
        assert!(doc.check(&doc.observation, 60).is_err());
        for common in [
            "0".repeat(64),
            "A".repeat(64),
            "a".repeat(63),
            "g".repeat(64),
        ] {
            q["provenance_sha256"] = json!(common);
            doc.qualification = pin(root.path(), "qualification", &q.to_string())?;
            doc.observation.replacement.provenance_sha256 = common;
            assert!(doc.check(&doc.observation, 60).is_err());
        }
        Ok(())
    }

    #[test]
    fn only_a_clean_controller_exit_permits_stopped_inspection() -> Result<()> {
        let (_root, db, _, _) = crate::engine::abort_fixture()?;
        put(&db.conn, "pause", &true)?;
        let owner = crate::engine::register(&db, true)?;
        assert!(offline(&db).is_err());
        let mut stale: Controller = get(&db.conn, "controller")?.unwrap();
        drop(owner);
        assert!(get::<Value>(&db.conn, "controller")?.is_none());
        offline(&db)?;
        stale.generation = 0;
        put(&db.conn, "controller", &stale)?;
        assert!(controller(&db.conn)?.is_none());
        assert!(offline(&db).is_err());
        Ok(())
    }

    #[test]
    fn ordinary_first_attempt_cannot_open_rooted_path() -> Result<()> {
        let (_root, db, e, ticket) = crate::engine::abort_fixture()?;
        let root = tempfile::tempdir()?;
        let (doc, _) = fixture(root.path())?;
        put(&db.conn, "pause", &true)?;
        assert!(inspect_rooted_restore(&db, &doc.original, &ticket, &doc.replacement).is_err());
        assert!(repair::pending_retry(&db.conn, e.epoch)?.is_none());
        assert_eq!(db.epoch(e.epoch)?, e);
        Ok(())
    }
}
