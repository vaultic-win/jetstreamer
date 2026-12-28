//! Review only after a clean controller stop. The writer keeps the operation,
//! campaign and destination locks until the new binding is durable.
use super::*;

pub(super) const APPROVAL: &str = "generation-supervisor-e1000-interruption-review-v1";
const NEW_REVISION: &str = "4684f7dd2b3e1486f1e124da8c9b31e72011ebcc";
const VIEW: &str = "generation-supervisor-e1000-interruption-v1";

#[derive(Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Observation {
    schema: String,
    stopped: Stopped,
    generation: i64,
    epoch_version: u64,
    prior_retry: String,
    dispatch: String,
    replacement: Replacement,
    previous_artifacts: Vec<Uuid>,
    memory_bytes: u64,
    retry_authorized: bool,
}

#[derive(Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Replacement {
    attempt: u64,
    source_revision: String,
    node_sha256: String,
    reader_plan_sha256: String,
    provenance_sha256: String,
    handoff: String,
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Review {
    schema: String,
    original: r2::Bound,
    replacement: r2::Bound,
    observation: Observation,
    issued_at: i64,
    valid_until: i64,
    one_time_handback: bool,
    retain_all_artifacts: bool,
    kernel_and_pid1: r2::Bound,
    qualification: r2::Bound,
}

pub(super) fn check_cause(v: &Value) -> Result<()> {
    ensure!(
        *v == json!({"schema":"generation-supervisor-a6-kernel-review-v1",
        "boot":BOOT,"operation":OPERATION,"invocation":IID,"victim":1653665,
        "kernel_oom_unix_ms":1798442974592_i64,"memory_max_bytes":MEMORY,
        "pid1_result":"oom-kill","pid1_failed_unix_ms":1798442981907_i64,
        "guardian_exit_known":false,"journal":v["journal"]}),
        "wrong kernel or manager evidence"
    );
    let journal: r2::Bound = serde_json::from_value(v["journal"].clone())?;
    ensure!(!journal.read()?.is_empty(), "empty OOM evidence");
    Ok(())
}

// tip-provenance hashes the encoded ArchiveProvenance. Its approved input
// and its one-line output are separate files, each with its own digest.
const RECIPE: &str = "3fbc8ffdd15c1604b4d3e8a0f4c47d04f4b19bd8279f1844f25913d500863515";
const EXPECTATION: &str = "25d481549ad4bad90d2825067a95a0d98a8a4b94c90cefc1d50a526476f04328";
const TRANSCRIPT: &str = "acc3609066b0a72982f34fe2afd51532575912ccc1970fb94cb931360a49e474";
const PRODUCER: &str = "3681410fdec3db2dadfb913d5d83fd954882abf647e0bb0159b92eceb036d231";

fn check_build(t: &Value, recipe: &Value, node: &str, expected: &str) -> Result<()> {
    ensure!(
        node == PRODUCER
            && expected == EXPECTATION
            && t["schema"] == "e1000-a7-vaultic-producer-v1"
            && t["revision"] == NEW_REVISION
            && t["binary_sha256"] == node
            && t["origin"] == *recipe
            && recipe["build_revision"] == NEW_REVISION
            && t["logs"]["a7-reader-in.json"] == RECIPE
            && t["logs"]["a7-reader-out"] == sha(format!("{expected}\n"))
            && t["provenance_sha256"] == expected
            && t["build_exit"] == 0
            && t["test_exit"] == 0
            && t["unit_passed"] == 448
            && t["archive_passed"] == 1
            && t["heap_stats_required"] == true,
        "build, recipe or reader expectation changed"
    );
    Ok(())
}

fn qualification(v: &Value, r: &Replacement) -> Result<()> {
    ensure!(
        v["schema"] == "generation-supervisor-a7-qualification-v1"
            && v["replacement"] == json!(r)
            && r.attempt == 7
            && r.handoff == "gcs"
            && r.source_revision == NEW_REVISION
            && r.node_sha256 != NODE
            && [&r.node_sha256, &r.reader_plan_sha256, &r.provenance_sha256]
                .iter()
                .all(|s| repair::digest(s, 64) && s.bytes().any(|b| b != b'0'))
            && v["epoch"] == N
            && v["snapshot_sha256"] == SNAPSHOT
            && v["snapshot_bytes"] == BYTES
            && v["snapshot_slot"] == 431981560
            && v["snapshot_generation"] == "1783867713260395"
            && v["flush_slots"] == 1024
            && v["clean_slots"] == 4096
            && v["test_count"].as_u64().is_some_and(|x| x >= 449)
            && v["tests_passed"] == true
            && v["maintenance_tests"] == 5
            && v["memory_tests"] == 3
            && v["heap_stats"] == true
            && v["exit"] == 0
            && v["rooted_runtime_verified"] == true
            && v["production"] == false
            && v["runtime_revision"] == NEW_REVISION
            && v["physically_drained"] == true,
        "wrong replacement qualification"
    );
    let transcript: r2::Bound = serde_json::from_value(v["transcript"].clone())?;
    let provenance: r2::Bound = serde_json::from_value(v["provenance"].clone())?;
    ensure!(
        transcript.sha256 == TRANSCRIPT
            && provenance.sha256 == RECIPE
            && transcript.path != provenance.path,
        "missing qualification transcript or provenance recipe"
    );
    check_build(
        &serde_json::from_slice(&transcript.read()?)?,
        &serde_json::from_slice(&provenance.read()?)?,
        &r.node_sha256,
        &r.provenance_sha256,
    )
}

impl Review {
    fn check(&self, observed: &Observation, at: i64) -> Result<()> {
        ensure!(
            self.schema == APPROVAL
                && self.original.sha256 == CONFIG
                && self.original.path != self.replacement.path
                && self.original.sha256 != self.replacement.sha256
                && self.issued_at > OBSERVED
                && self.issued_at <= at
                && at < self.valid_until
                && self.valid_until.saturating_sub(self.issued_at) <= 3600
                && self.one_time_handback
                && self.retain_all_artifacts
                && observed == &self.observation
                && observed.schema == VIEW
                && !observed.retry_authorized
                && observed.stopped.matches()
                && observed.memory_bytes == NEXT_RAM
                && observed.prior_retry == PRIOR
                && observed.generation >= 24
                && observed.epoch_version > 0
                && observed.previous_artifacts.len() == 18
                && observed.previous_artifacts[15..] == ARTIFACTS
                && observed
                    .previous_artifacts
                    .iter()
                    .collect::<BTreeSet<_>>()
                    .len()
                    == 18,
            "different, incomplete or expired interruption approval"
        );
        self.original.verify()?;
        self.replacement.verify()?;
        check_cause(&serde_json::from_slice(&self.kernel_and_pid1.read()?)?)?;
        qualification(
            &serde_json::from_slice(&self.qualification.read()?)?,
            &observed.replacement,
        )
    }
}

fn settled(db: &State, pending: Option<&r2::Bound>, retry: &str) -> Result<Epoch> {
    diagnostic::quiet(db)?;
    follow::settled_for(db, pending, Some(retry))?;
    let c = &db.conn;
    let e = db.epoch(N)?;
    ensure!(get::<Value>(c,"controller")?.is_none() && get::<bool>(c,"pause")?==Some(true)
        && get::<i64>(c,"follow")?.is_some_and(|g|g>0 && g<=db.generation)
        && db.config.id.to_string()==CAMPAIGN && boot()?==BOOT && follow::restricted(db)?
        && e.attempt==6 && !e.imported && e.landed.is_none() && !e.delivery_complete()
        && e.snapshot_bytes==BYTES && e.inventory=="missing" && ready_for_dispatch(db,&e)?
        && get::<Gcloud>(c,"gcloud")?.is_some_and(|g|auth::personal(&g.account))
        && get::<u32>(c,"gcloud_failures")?.unwrap_or_default()==0 && get::<i64>(c,"gcloud_retry")?.unwrap_or_default()<=now()
        && c.query_row::<bool,_,_>("SELECT NOT EXISTS(SELECT 1 FROM tickets WHERE result IS NULL)
           AND NOT EXISTS(SELECT 1 FROM landings WHERE epoch=?1)
           AND (SELECT count(*) FROM effects WHERE epoch=?1 AND kind='warmup')=6
           AND NOT EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND
                (json_type(spec,'$.attempt') IS NOT 'integer' OR json_extract(spec,'$.attempt') NOT BETWEEN 1 AND 6))",
           [N],|r|r.get(0))?,"expected paused, cleanly stopped E1000 with six retained attempts");
    prior_status(&e)?;
    Ok(e)
}

fn replacement_release(db: &State, cfg: &Config) -> Result<Release> {
    let r = cfg.validate(db)?;
    follow::check_release(db, cfg, &r)?;
    let needed = cfg
        .limits
        .runtime(Phase::Warmup)
        .saturating_add(cfg.limits.runtime(Phase::LocalChecks))
        .saturating_add(14900);
    ensure!(
        r.source_revision == NEW_REVISION
            && cfg.limits.ram_per_lane == NEXT_RAM
            && r.valid_until.saturating_sub(now()) >= i64::try_from(needed)?,
        "replacement release or remaining ownership window"
    );
    Ok(r)
}

fn subject(
    db: &State,
    pin: &r2::Bound,
    next: &r2::Bound,
    generation: i64,
) -> Result<(Epoch, Observation)> {
    let c = &db.conn;
    let e = settled(db, None, PRIOR)?;
    diagnostic::checked_cache_journal(c)?;
    accounts::checked_cache_journal(c)?;
    ensure!(
        pin.sha256 == CONFIG
            && get::<String>(c, "approved_config")?.as_deref() == Some(CONFIG)
            && e.phase == Phase::Attention
            && e.held
            && e.artifacts == ARTIFACTS
            && e.reason == LOST_JOB
            && get::<Value>(c, KEY)?.is_none()
            && get::<Value>(c, "superseded:1000:6")?.is_none()
            && get::<Value>(c, accounts::POLICY.key)?.is_none(),
        "not the unchanged A6 interruption"
    );
    let (cfg, old) = routes::ticket_config(db, pin)?;
    ensure!(
        old.source_revision == REVISION
            && cfg.ownership.sha256 == OWNERSHIP
            && get::<String>(c, "approved_runtime")? == Some(cfg.runtime_hash(&old)?),
        "different A6 release"
    );
    repair::proof_disposition(c, PRIOR)?;
    let order = effect(db, OPERATION.parse()?)?;
    diagnostic::target::check_inputs(db, &cfg, &e, &order)?;
    let stopped = incident::read_stopped(db, &order)?;
    let previous_artifacts = prior_ids(c)?;
    let rows = storage::explain(c, &db.config.node)?;
    accounts::check_assignments(&rows, &previous_artifacts)?;
    let file = diagnostic::acquired_snapshot(db, &e, &order)?;
    let replacement = serde_json::from_value(diagnostic::replacement::check_interruption(
        db, &cfg, next, &file,
    )?)?;
    let new_cfg: Config = serde_json::from_slice(&next.read()?)?;
    let r = replacement_release(db, &new_cfg)?;
    let dispatch = repair::dispatch_scope(&new_cfg, &new_cfg.plan(N)?, &r.source_revision, None)?;
    let observation = Observation {
        schema: VIEW.into(),
        epoch_version: e.version,
        previous_artifacts,
        stopped,
        generation,
        prior_retry: PRIOR.into(),
        dispatch,
        replacement,
        memory_bytes: NEXT_RAM,
        retry_authorized: false,
    };
    Ok((e, observation))
}

pub fn inspect_interruption(db: &State, pin: &r2::Bound, next: &r2::Bound) -> Result<Value> {
    let tx = db.conn.unchecked_transaction()?;
    let (_, v) = subject(db, pin, next, db.generation)?;
    tx.commit()?;
    Ok(serde_json::to_value(v)?)
}

fn bind(
    db: &State,
    pin: &r2::Bound,
    doc: &Review,
    e: &mut Epoch,
    cfg: &Config,
    r: &Release,
) -> Result<()> {
    let c = &db.conn;
    ensure!(
        !c.is_autocommit() && repair::pending_retry(c, N)?.as_deref() == Some(PRIOR),
        "lost original pending grant"
    );
    let review = evidence(c, N, "interruption_review", doc)?;
    let drain = evidence(c, N, "interruption_drain", &doc.observation.stopped)?;
    let mut d = Decision {
        review,
        drain,
        retry: String::new(),
        generation: db.generation,
        dispatch: doc.observation.dispatch.clone(),
    };
    d.retry = evidence(c, N, "lane_retry", &grant(&d))?;
    repair::clear_retry_dispatch(c, N)?;
    put(c, "lane-retry-pending:1000", &d.retry)?;
    put(c, &format!("preserve-retry:{}", d.retry), &true)?;
    put(c, KEY, &d)?;
    let archived = json!({"approval":CONFIG,"attempt":6,"artifacts":e.artifacts,"epoch":N,"reason":REASON,"sample":e.sample,"retry":d.retry,"interruption":d.drain});
    evidence(c, N, "superseded", &archived)?;
    put(c, "superseded:1000:6", &archived)?;
    e.artifacts.clear();
    e.sample = Sample::default();
    e.archive_bytes = 0;
    e.held = false;
    e.restart_after = 0;
    e.transition(
        Phase::Reconcile,
        "Recheck replacement after independent review of the interrupted replay",
    )?;
    record(c, e, "interruption_disposition")?;
    put(c, "approved_config", &doc.replacement.sha256)?;
    put(c, "approved_runtime", &cfg.runtime_hash(r)?)?;
    put(c, "drain", &false)?;
    put(c, routes::RESTORE_PENDING, pin)?;
    event(c, Some(N), "interruption_reviewed", &d)?;
    repair::check_retry_dispatch(c, e, cfg, &r.source_revision, None)
}

fn confirmed(
    db: &State,
    pending: Option<&r2::Bound>,
    doc: &Review,
    cfg: &Config,
) -> Result<(Release, Decision, Order)> {
    let c = &db.conn;
    let (d, s) = committed(c)?;
    let e = settled(db, pending, &d.retry)?;
    let r = cfg.validate(db)?;
    follow::check_release(db, cfg, &r)?;
    let order = effect(db, OPERATION.parse()?)?;
    ensure!(
        doc.observation.generation.checked_add(1) == Some(d.generation)
            && d.generation <= db.generation
            && sha(serde_json::to_vec(doc)?) == d.review
            && doc.observation.stopped == s
            && e.phase == Phase::Reconcile
            && e.artifacts.is_empty()
            && !e.held
            && e.archive_bytes == 0
            && !get::<bool>(c, "drain")?.unwrap_or(false)
            && get::<String>(c, "approved_runtime")? == Some(cfg.runtime_hash(&r)?)
            && get::<String>(c, "approved_config")?.as_ref() == Some(&doc.replacement.sha256)
            && doc.observation.previous_artifacts == prior_ids(c)?
            && incident::read_stopped(db, &order)? == s,
        "different committed interruption review"
    );
    repair::check_retry_dispatch(c, &e, cfg, &r.source_revision, None)?;
    Ok((r, d, order))
}

pub(super) fn maintenance_context(
    db: &State,
    pin: &r2::Bound,
) -> Result<(Config, Release, String, Order, i64, String)> {
    let doc: Review = serde_json::from_slice(&pin.read()?)?;
    doc.check(&doc.observation, doc.issued_at)?;
    let (cfg, _) = routes::ticket_config(db, &doc.replacement)?;
    let (r, d, order) = confirmed(db, None, &doc, &cfg)?;
    ensure!(db.conn.query_row::<bool,_,_>("SELECT count(*)=1 FROM events a JOIN events b ON a.epoch=b.epoch
            WHERE a.epoch=? AND a.kind='interruption_reviewed' AND a.data=? AND b.kind='restore_binding_complete' AND b.data=? AND a.seq<b.seq",
            params![N,serde_json::to_string(&d)?,serde_json::to_string(&doc.replacement.sha256)?],|r|r.get(0))?,"no verified A7 binding");
    Ok((cfg, r, d.retry, order, OBSERVED, d.drain))
}

pub fn approve_interruption(path: &Path, pin: &r2::Bound, finish_only: bool) -> Result<()> {
    let doc: Review = serde_json::from_slice(&pin.read()?)?;
    let dir = File::open(path)?;
    FileExt::try_lock_exclusive(&dir).context("another binding change")?;
    let cfg: Config = serde_json::from_slice(&doc.replacement.read()?)?;
    let mut destination = vec![];
    let check = |db: &State| -> Result<Epoch> {
        let (e, o) = subject(
            db,
            &doc.original,
            &doc.replacement,
            doc.observation.generation,
        )?;
        doc.check(&o, now())?;
        Ok(e)
    };
    let db = State::open_checked(path, None, true, |db| {
        if finish_only {
            confirmed(db, Some(pin), &doc, &cfg)?;
        } else {
            ensure!(
                doc.observation.generation == db.generation,
                "stale interruption review"
            );
            check(db)?;
            locked(db)?;
        }
        destination = leases(db, &cfg.destination)?;
        pin.verify()
    })?;
    let storage = locked(&db)?;
    let _mutation = landed::local_mutation_lock()?;
    let _execution = diagnostic::cache_maintenance::execution_locks(
        &executor::lock_root()?,
        &path.join("ops").join(OPERATION),
    )?;
    let held = effect(&db, OPERATION.parse()?)?;
    ensure!(
        storage.path(ARTIFACTS[0])? == held.plan.snapshot_dir()
            && storage.path(ARTIFACTS[1])? == held.plan.cache_path()
            && storage.path(ARTIFACTS[2])? == held.plan.output_dir(),
        "A6 storage assignment changed"
    );
    if !finish_only {
        db.transaction(|_| {
            ensure!(
                doc.observation.generation.checked_add(1) == Some(db.generation),
                "different writer"
            );
            let mut e = check(&db)?;
            let r = replacement_release(&db, &cfg)?;
            pin.verify()?;
            bind(&db, pin, &doc, &mut e, &cfg, &r)?;
            ensure!(now() < doc.valid_until, "review expired before commit");
            Ok(())
        })?;
    }
    confirmed(&db, Some(pin), &doc, &cfg)?;
    pin.verify()?;
    routes::finish_restore_binding(&db, &dir, &doc.original, &doc.replacement)?;
    db.transaction(|c| {
        confirmed(&db, Some(pin), &doc, &cfg)?;
        c.execute("DELETE FROM settings WHERE k=?", [routes::RESTORE_PENDING])?;
        event(
            c,
            Some(N),
            "restore_binding_complete",
            &doc.replacement.sha256,
        )
    })
}

#[test]
fn approval_recipe_and_wire_provenance_are_separately_pinned() -> Result<()> {
    let recipe = json!({"build_revision": NEW_REVISION});
    let t = json!({"schema":"e1000-a7-vaultic-producer-v1", "revision":NEW_REVISION,
        "binary_sha256":PRODUCER, "origin":recipe, "logs":{"a7-reader-in.json":RECIPE,
        "a7-reader-out":"714ad9cd0c49c03a3d71fa4045823a94882bc39aca7737a9408e5eefab163180"},
        "provenance_sha256":EXPECTATION, "build_exit":0, "test_exit":0,
        "unit_passed":448, "archive_passed":1, "heap_stats_required":true});
    check_build(&t, &recipe, PRODUCER, EXPECTATION)?;
    for foreign in [
        RECIPE,
        TRANSCRIPT,
        t["logs"]["a7-reader-out"].as_str().unwrap(),
    ] {
        assert!(check_build(&t, &recipe, PRODUCER, foreign).is_err());
    }
    assert!(check_build(&t, &recipe, NODE, EXPECTATION).is_err());
    assert!(check_build(&t, &json!({}), PRODUCER, EXPECTATION).is_err());
    for path in [
        "/binary_sha256",
        "/revision",
        "/logs/a7-reader-in.json",
        "/logs/a7-reader-out",
        "/provenance_sha256",
        "/unit_passed",
        "/test_exit",
        "/heap_stats_required",
    ] {
        let mut wrong = t.clone();
        *wrong.pointer_mut(path).unwrap() = Value::Null;
        assert!(check_build(&wrong, &recipe, PRODUCER, EXPECTATION).is_err());
    }
    Ok(())
}
