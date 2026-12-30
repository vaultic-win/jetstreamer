//! An operator may repair access to a qualified reader's repository without
//! changing the reader. Keep the failed sync, the sealed output and all
//! publication checks. A new dispatch still needs fresh authenticated inventory.
use super::*;
mod documents;
#[cfg(test)]
mod tests;
const SCHEMA: &str = "generation-supervisor-delivery-retry-v1";

#[derive(Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Subject {
    campaign: Uuid,
    boot: String,
    generation: i64,
    config: r2::Bound,
    epoch: u64,
    attempt: u64,
    artifacts: [Uuid; 3],
    operation: Uuid,
    ticket_sha256: String,
    failure: String,
    archive_sha256: String,
    bytes: u64,
    predecessor_sha256: String,
    documents: BTreeMap<String, String>,
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Approval {
    schema: String,
    ticket: String,
    subject: Subject,
    issued: i64,
    valid_until: i64,
    reader_access_restored: bool,
    // The operator preserves the independent diagnosis and rehearsal.
    remedy: r2::Bound,
}
impl Approval {
    fn check(&self, at: i64) -> Result<()> {
        ensure!(
            self.schema == SCHEMA
                && !self.ticket.is_empty()
                && self.reader_access_restored
                && self.issued > 0
                && self.issued <= at
                && at < self.valid_until
                && self.valid_until - self.issued <= 1800,
            "invalid or expired delivery review"
        );
        self.remedy.validate()?;
        ensure!(self.remedy.sha256 != sha([]), "empty remedy");
        Ok(())
    }
}

fn original(db: &State, epoch: u64) -> Result<(Order, String)> {
    let (id, spec, raw, generation): (String, String, String, i64) = db.conn.query_row(
        "SELECT id,spec,result,generation FROM effects WHERE epoch=?1 AND kind='local_checks'
     AND (SELECT count(*) FROM effects WHERE epoch=?1 AND kind='local_checks')=1",
        [epoch],
        |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?, r.get(3)?)),
    )?;
    let o = effect(db, Uuid::parse_str(&id)?)?;
    ensure!(
        o.plan.epoch == epoch
            && o.boot == boot()?
            && o.generation == generation
            && generation <= db.generation
            && sha(spec) == o.digest()?
            && get::<Uuid>(&db.conn, &format!("delivery:{epoch}"))? == Some(o.id),
        "expected the original delivery on this boot"
    );
    Ok((o, raw))
}

fn closed(db: &State, order: &Order, raw: &str) -> Result<BTreeMap<String, String>> {
    let docs = documents::collect(db, order, raw)?;
    ensure!(
        matches!(order.check()?,Check::Closed(r) if serde_json::to_string(&*r)?==raw),
        "delivery owner or receipt changed"
    );
    // Both the launcher and the child can outlive their parent on an
    // interrupted launch. Their original identities must be gone.
    for name in ["spawn.json", "progress.json"] {
        let b = fs::read(order.dir.join(name))?;
        ensure!(
            docs.get(name) == Some(&sha(&b)),
            "changed delivery process evidence"
        );
        let v: Value = serde_json::from_slice(&b)?;
        let (p, t) = if name == "spawn.json" {
            ("pid", "ticks")
        } else {
            ("child", "child_ticks")
        };
        let pid = u32::try_from(v[p].as_u64().context("missing pid")?)?;
        if Path::new(&format!("/proc/{pid}")).try_exists()? {
            ensure!(
                ticks(pid)? != v[t].as_u64().context("missing start")?,
                "delivery process still live"
            );
        }
    }
    Ok(docs)
}

fn observe(
    db: &State,
    pin: &r2::Bound,
    ticket: &str,
    prior: &Order,
    raw: &str,
) -> Result<(Subject, Config, Release)> {
    let n = prior.plan.epoch;
    let c = &db.conn;
    let e = db.epoch(n)?;
    let (cfg, release) = routes::ticket_config(db, pin)?;
    let Action::Deliver {
        publisher,
        plan,
        verify: false,
    } = &prior.action
    else {
        bail!("not original delivery")
    };
    ensure!(
        !cfg.repairs.enabled
            && cfg.assigned.contains(&n)
            && release.exclusive.contains(&n)
            && !e.imported
            && !e.held
            && e.operation.is_none()
            && e.owner.is_none()
            && e.landed.is_none()
            && e.private_tail.is_none()
            && e.phase == Phase::Repair
            && e.inventory == "missing"
            && e.attempt == prior.attempt
            && e.artifacts.len() == 3
            && e.archive_bytes == plan.archive_length
            && publisher == &cfg.uploader
            && plan.destination == cfg.destination
            && prior.runtime == cfg.limits.runtime(Phase::LocalChecks)
            && dispatch::covered(now(), release.valid_until, prior.runtime)
            && !get::<bool>(c, "drain")?.unwrap_or(false)
            && !handoff::reserved(db, n)?
            && !storage::repair_in_transit(c, n, ticket)?
            && ready_for_dispatch(db, &e)?
            && repair::pending_retry(c, n)?.is_none()
            && get::<Value>(c, &format!("delivery-review:{n}"))?.is_none(),
        "unavailable, held or superseded delivery"
    );
    let ticket_sha256 = diagnostic::ticket_digest(db, n, ticket)?;
    let failure:String=c.query_row("SELECT json_extract(request,'$.evidence') FROM tickets WHERE id=?1 AND epoch=?2 AND result IS NULL
        AND json_extract(request,'$.failed_phase')='local_checks' AND json_extract(request,'$.class')='unknown'
        AND json_extract(request,'$.attempt')=?3",params![ticket,n,e.attempt],|r|r.get(0))?;
    let a =
        get::<replay::Archive>(c, &format!("archive:{n}"))?.context("missing sealed archive")?;
    ensure!(
        a.epoch == n
            && a.path == prior.plan.archive_path()
            && a.bytes == e.archive_bytes
            && a.sha256 == plan.archive_sha256,
        "wrong retained archive"
    );
    if !diagnostic::promote::revalidate(c, &prior.plan, &a)? {
        prior.plan.revalidate_archive(&a)?;
    }
    let pre = r2::export_predecessor(db, &e)?;
    ensure!(
        e.status.as_ref().is_some_and(
            |s| s["operation_id"] == json!(prior.id) && s["origin_attempt"] == e.attempt
        ) && !pre.is_null(),
        "missing delivery status proof"
    );
    let subject = Subject {
        campaign: db.config.id,
        boot: boot()?,
        generation: db.generation,
        config: pin.clone(),
        epoch: n,
        attempt: e.attempt,
        artifacts: e.artifacts.as_slice().try_into()?,
        operation: prior.id,
        ticket_sha256,
        failure,
        archive_sha256: a.sha256,
        bytes: a.bytes,
        predecessor_sha256: sha(serde_json::to_vec(&pre)?),
        documents: closed(db, prior, raw)?,
    };
    Ok((subject, cfg, release))
}

fn run_lock(o: &Order) -> Result<File> {
    let file = File::options()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(o.dir.join("run.lock"))?;
    FileExt::try_lock_exclusive(&file)?;
    Ok(file)
}
pub fn inspect_delivery_retry(db: &State, pin: &r2::Bound, n: u64, ticket: &str) -> Result<Value> {
    let (order, raw) = original(db, n)?;
    let _lock = run_lock(&order)?;
    let (subject, _, _) = observe(db, pin, ticket, &order, &raw)?;
    Ok(json!({"schema":SCHEMA,"subject":subject,"ticket":ticket,"reader_access_restored":false}))
}

fn idle(db: &State, doc: &Approval) -> Result<()> {
    diagnostic::quiet(db)?;
    let n = doc.subject.epoch;
    let at = get::<i64>(&db.conn, "inventory_at")?.context("no inventory")?;
    ensure!(
        get::<Value>(&db.conn, "controller")?.is_none()
            && db.config.id == doc.subject.campaign
            && doc.subject.boot == boot()?
            && (0..1800).contains(&(now() - at))
            && get::<i64>(&db.conn, "status_inventory_at")? == Some(at)
            && get::<Value>(&db.conn, "gate:statuses")?.is_none_or(|v| v.is_null())
            && get::<Value>(&db.conn, "gate:publication")?.is_none_or(|v| v.is_null())
            && census(db, false)?.is_empty()
            && !status_pending(&db.conn, n)?,
        "requires stopped controller and fresh completed inventory"
    );
    doc.check(now())?;
    doc.remedy.verify()
}

pub fn approve_delivery_retry(dir: &Path, review: &r2::Bound) -> Result<()> {
    let doc: Approval = serde_json::from_slice(&review.read()?)?;
    let s = &doc.subject;
    let n = s.epoch;
    let db = State::open_checked(dir, None, true, |db| {
        idle(db, &doc)?;
        ensure!(
            s.generation == db.generation
                && inspect_delivery_retry(db, &s.config, n, &doc.ticket)?["subject"] == json!(s),
            "delivery observation changed"
        );
        Ok(())
    })?;
    let (prior, raw) = original(&db, n)?;
    let _claim = run_lock(&prior)?;
    let (mut next, cfg, release) = observe(&db, &s.config, &doc.ticket, &prior, &raw)?;
    ensure!(
        s.generation.checked_add(1) == Some(next.generation),
        "wrong review generation"
    );
    next.generation = s.generation;
    ensure!(&next == s, "changed review subject");
    let _leases = leases(&db, &cfg.destination)?;
    let _publisher = executor::publication_lease(&executor::lock_root()?, &cfg.destination)?
        .context("publisher busy")?;
    let storage = store(&db)?;
    let mut p = cfg.plan(n)?;
    p.root = db.dir.join("attempts").join(format!("{n}-{}", s.attempt));
    ensure!(
        p.with_storage(
            storage.recorded_path(s.artifacts[0])?,
            storage.recorded_path(s.artifacts[1])?,
            storage.path(s.artifacts[2])?
        )? == prior.plan,
        "delivery inputs changed"
    );
    let mut e = db.epoch(n)?;
    let old: r2::OwnedStatus =
        serde_json::from_value(e.status.as_ref().context("status")?["owned"].clone())?;
    old.validated()?;
    let remote = r2::LiveR2::from_env(&cfg.destination)?.inspect(n)?;
    let row = remote.pair.classify()?;
    let Action::Deliver { plan, .. } = &prior.action else {
        bail!("wrong action")
    };
    ensure!(
        remote.destination == cfg.destination
            && row.state == r2::InventoryState::Missing
            && remote.status.as_ref() == Some(&old.object)
            && plan.predecessor(&prior.dir.join("delivery"), false, &row)? == (false, false),
        "changed destination or unresolved upload"
    );
    db.transaction(|c| {
        idle(&db, &doc)?;
        review.verify()?;
        routes::check_bound_config(&db, &s.config)?;
        ensure!(
            db.epoch(n)? == e && closed(&db, &prior, &raw)? == s.documents,
            "changed delivery closure"
        );
        let hash = evidence(c, n, "restore_review", &doc)?;
        let out = repair::operator_delivery(&db, &cfg, n, &doc.ticket, prior.id, &hash)?;
        repair::record(c, &out)?;
        e.transition(Phase::ValidateFix, &out.reason)?;
        record(c, &mut e, "validated_diagnosis")?;
        e.transition(Phase::Reconcile, "Recheck reviewed delivery")?;
        record(c, &mut e, "repair_complete")?;
        e.transition(
            Phase::LocalChecks,
            "Repeat delivery checks with original archive",
        )?;
        e.restart_after = 0;
        record(c, &mut e, "repair_disposition")?;
        c.execute(
            "INSERT INTO settings(k,v) VALUES(?,?)",
            params![
                format!("delivery-review:{n}"),
                serde_json::to_string(&hash)?
            ],
        )?;
        event(c, Some(n), "delivery_retry_reviewed", &hash)?;
        repair::check_retry_dispatch(c, &e, &cfg, &release.source_revision, None)?;
        ensure!(
            reviewed(c, &prior, &raw)?.as_ref() == Some(&hash),
            "unbound disposition"
        );
        doc.check(now())
    })
}

fn load(c: &Connection, n: u64, hash: &str) -> Result<Approval> {
    let raw: String = c.query_row(
        "SELECT data FROM evidence WHERE epoch=? AND kind='restore_review' AND sha=?",
        params![n, hash],
        |r| r.get(0),
    )?;
    ensure!(sha(&raw) == hash, "changed delivery review");
    Ok(serde_json::from_str(&raw)?)
}

pub(super) fn documents(c: &Connection, prior: &Order) -> Result<BTreeMap<String, String>> {
    let n = prior.plan.epoch;
    let hash = get::<String>(c, &format!("delivery-review:{n}"))?.context("missing review")?;
    let doc = load(c, n, &hash)?;
    ensure!(
        doc.subject.operation == prior.id
            && doc.subject.documents.get("order.json") == Some(&prior.digest()?),
        "foreign operation"
    );
    Ok(doc.subject.documents)
}

pub(super) fn reviewed(c: &Connection, prior: &Order, raw: &str) -> Result<Option<String>> {
    let n = prior.plan.epoch;
    let Some(hash) = get::<String>(c, &format!("delivery-review:{n}"))? else {
        return Ok(None);
    };
    let doc = load(c, n, &hash)?;
    let s = &doc.subject;
    let ticket: String = c.query_row(
        "SELECT request FROM tickets WHERE epoch=? AND id=? AND result IS NOT NULL",
        params![n, doc.ticket],
        |r| r.get(0),
    )?;
    let issued: i64 = c.query_row(
        "SELECT at FROM events WHERE epoch=? AND kind='delivery_retry_reviewed' AND data=?",
        params![n, serde_json::to_string(&hash)?],
        |r| r.get(0),
    )?;
    doc.check(issued)?;
    let result: ResultFile = serde_json::from_str(raw)?;
    ensure!(
        s.operation == prior.id
            && s.epoch == n
            && s.attempt == prior.attempt
            && s.boot == prior.boot
            && s.documents.get("result.json") == Some(&sha(raw))
            && s.documents.get("order.json") == Some(&prior.digest()?)
            && s.ticket_sha256 == sha(&ticket)
            && serde_json::from_str::<Value>(&ticket)?["evidence"] == s.failure
            && issued >= result.observed
            && s.generation >= prior.generation
            && prior.id == result.id
            && matches!(&prior.action,Action::Deliver{plan,..} if plan.archive_sha256==s.archive_sha256 && plan.archive_length==s.bytes)
            && repair::spent_delivery(
                c,
                n,
                &doc.ticket,
                &hash,
                &s.failure,
                s.generation
                    .checked_add(1)
                    .context("delivery review generation overflow")?,
                prior.id
            )?,
        "unverified delivery disposition"
    );
    Ok(Some(hash))
}

// A reloaded grant must still belong to the exact failed sync. This check
// uses the durable effects so compaction can repeat it after journal cleanup.
pub(crate) fn proof(c: &Connection, n: u64, pin: &str) -> Result<Order> {
    let doc = load(c, n, pin)?;
    let (spec, raw): (String, String) = c.query_row(
        "SELECT spec,result FROM effects WHERE epoch=? AND id=? AND kind='local_checks'",
        params![n, doc.subject.operation.to_string()],
        |r| Ok((r.get(0)?, r.get(1)?)),
    )?;
    let prior: Order = serde_json::from_str(&spec)?;
    ensure!(
        prior.plan.epoch == n
            && prior.digest()? == sha(spec)
            && reviewed(c, &prior, &raw)?.as_deref() == Some(pin),
        "missing original delivery approval"
    );
    Ok(prior)
}

pub(super) fn before_dispatch(
    db: &State,
    e: &Epoch,
    plan: &ReplayPlan,
    remote: &r2::Observation,
) -> Result<()> {
    let n = e.epoch;
    let Some(pin) = get::<String>(&db.conn, &format!("delivery-review:{n}"))? else {
        return Ok(());
    };
    let prior = proof(&db.conn, n, &pin)?;
    let doc = load(&db.conn, n, &pin)?;
    let s = &doc.subject;
    let (order, raw) = original(db, n)?;
    let _lock = run_lock(&order)?;
    let status: r2::OwnedStatus = serde_json::from_value(
        e.status.as_ref().context("missing delivery status")?["owned"].clone(),
    )?;
    status.validated()?;
    ensure!(
        repair::pending_retry(&db.conn, n)?.is_some()
            && prior.plan == *plan
            && order.id == prior.id
            && e.artifacts == s.artifacts
            && e.attempt == s.attempt
            && db.config.id == s.campaign
            && closed(db, &order, &raw)? == s.documents
            && remote.pair.classify()?.state == r2::InventoryState::Missing
            && remote.status.as_ref() == Some(&status.object)
            && sha(serde_json::to_vec(&r2::export_predecessor(db, e)?)?) == s.predecessor_sha256,
        "delivery custody or remote status changed after review"
    );
    routes::check_bound_config(db, &s.config)?;
    doc.remedy.verify()
}
