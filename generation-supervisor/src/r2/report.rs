//! Parent foreground adapter. No timer or background inventory: use the
//! already accepted cut, or target an affected epoch on a handoff event.
use super::journal::{existing, private_dir};
use super::*;
use crate::{
    engine::diagnostic,
    executor::{Action, Check, Order},
    planner::{self, Plan},
    state::{self, Epoch, Owner, Phase, State},
    storage::{Kind, Store, scans::peer::Peer},
};
use anyhow::bail;
use chrono::{DateTime, Utc};
use rusqlite::params;
use serde_json::{Value, json};
use std::{collections::BTreeMap, fs};
use uuid::Uuid;

mod repair_output;
mod repair_status;
mod retire;
pub(crate) use retire::{cleanup_landed_status, status_cleanup_pending};

#[derive(Serialize, Deserialize)]
struct Pending {
    op: StatusOperation,
    attempt: u64,
    operation_id: Uuid,
    origin_started: i64,
    producer_clock: bool,
    sample: Option<EpochStatus>,
    previous: Option<OwnedStatus>,
    landing: Option<PathBuf>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    repair: Option<repair_status::Claim>,
}

impl Pending {
    // A transient refusal during a long input hash must not stall every
    // other producer. Limit reconciliation here to the same delivery and
    // its sealed file. The ordinary mutation journal still governs retries.
    fn check_delivery(
        &self,
        db: &State,
        e: &Epoch,
        file: &Option<Value>,
        measured: &Measurement,
    ) -> Result<()> {
        let status = self.sample.as_ref().context("missing delivery sample")?;
        let owner = e.owner.as_ref().context("missing delivery owner")?;
        ensure!(
            self.repair.is_none()
                && self.landing.is_none()
                && self.attempt == e.attempt
                && e.operation == Some(self.operation_id)
                && self.op.owner == owner.iid
                && self.op.epoch == e.epoch
                && self.op.generation == status_generation(db, e.epoch)?
                && status.epoch == e.epoch
                && status.phase != StatusPhase::Replay
                && status.jet_size_bytes == e.archive_bytes
                && measured.0 == e.archive_bytes
                && file.is_some()
                && *file == measured.1,
            "pending status does not match active delivery"
        );
        Ok(())
    }

    fn check_owner(&self) -> Result<()> {
        // Retirement retains the last reporter, even if the retry committed
        // before a live uploader could replace the repair estimate.
        let valid = match (&self.sample, &self.landing) {
            (Some(_), None) => self.repair.is_some() == self.op.owner.starts_with("repair:"),
            (None, Some(_)) => {
                self.repair.is_none()
                    && self.op.handoff_sha256.is_some()
                    && self
                        .previous
                        .as_ref()
                        .is_some_and(|prior| prior.owner == self.op.owner)
            }
            _ => false,
        };
        ensure!(valid, "wrong pending status owner");
        Ok(())
    }
}

fn dir(db: &State, effect: Uuid) -> PathBuf {
    db.dir.join("ops").join(effect.to_string()).join("delivery")
}

fn delivery_phase(e: &Epoch, directory: &Path) -> Result<Option<StatusPhase>> {
    let Some(binding) = existing(&directory.join("plan.json"))? else {
        return Ok(None);
    };
    private_dir(directory)?;
    let v: Value = serde_json::from_slice(&binding.read()?)?;
    let p: SupervisorPlan = serde_json::from_value(v["plan"].clone())?;
    let verify = v["args"][0] == "verify";
    ensure!(
        p.epoch == e.epoch
            && p.archive_length == e.archive_bytes
            && p.operation_id == e.operation.context("no delivery")?.to_string()
            && binding.sha256 == digest(&p.body(verify)?.1),
        "wrong delivery plan"
    );
    if verify
        || directory.join("commit-intent.json").try_exists()?
        || directory.join("receipt.json").try_exists()?
    {
        return Ok(None);
    }
    let event = |kind: &str| -> Result<Option<Value>> {
        let Some(file) = existing(&directory.join(format!("{kind}.json")))? else {
            return Ok(None);
        };
        let data: Value = serde_json::from_slice(&file.read()?)?;
        ensure!(
            data["plan_sha256"] == binding.sha256
                && data["event"] == kind
                && data["at_unix_millis"].as_u64().is_some_and(|v| v > 0),
            "unbound delivery event"
        );
        Ok(Some(data["detail"].clone()))
    };
    let Some(start) = event("started")? else {
        return Ok(None);
    };
    ensure!(
        start["pid"].as_u64().is_some_and(|id| id > 1),
        "invalid delivery PID"
    );
    let staged = event("staged")?;
    let intent = event("create-intent")?;
    if staged.is_none() && intent.is_none() {
        return Ok(Some(StatusPhase::Verification));
    }
    let local = event("local-accepted")?.context("no local acceptance")?;
    ensure!(
        local["sha256"] == p.archive_sha256 && local["archive"]["length"] == p.archive_length,
        "delivery local identity mismatch"
    );
    if let Some(i) = intent {
        ensure!(
            p.staged_etag.is_none() && i == p.create_intent()?,
            "unbound multipart upload"
        );
    } else {
        ensure!(p.staged_etag.is_some(), "missing multipart intent");
    }
    let Some(staged) = staged else {
        return Ok(Some(StatusPhase::Upload));
    };
    let tag = staged["etag"].as_str().context("missing staged ETag")?;
    etag(tag)?;
    ensure!(staged["length"] == p.archive_length, "wrong staged length");
    if let Some(original) = p.staged_etag {
        ensure!(tag == original, "changed staged ETag");
    } else {
        let complete = event("complete-intent")?.context("missing multipart completion")?;
        ensure!(
            complete["key"] == archive_key(e.epoch)?
                && complete["etag"] == tag
                && p.completion_matches(&complete),
            "different staged archive"
        );
    }
    Ok(Some(StatusPhase::Readback))
}

fn active_phase(e: &Epoch, directory: &Path) -> Result<Option<StatusPhase>> {
    Ok(Some(match e.phase {
        Phase::Warmup | Phase::Generate if e.sample.local_scan.is_some() => {
            StatusPhase::Verification
        }
        Phase::Warmup if e.sample.slot.is_none() => StatusPhase::Verification,
        Phase::Warmup | Phase::Generate => StatusPhase::Replay,
        Phase::Repair if live_diagnostic(e, state::now()) => StatusPhase::Replay,
        Phase::Preflight | Phase::Acquire => StatusPhase::Verification,
        Phase::LocalChecks | Phase::Upload | Phase::Readback | Phase::Playback | Phase::Commit => {
            // The first potentially multi-hour phase inside sync is local
            // verification. Do not infer transfer from its process name.
            return delivery_phase(e, directory);
        }
        _ => return Ok(None),
    }))
}

fn live_diagnostic(e: &Epoch, now: i64) -> bool {
    !e.held
        && e.owner.as_ref().is_some_and(|o| o.matched && !o.remote)
        && e.sample.fresh_through(now).is_some()
        && planner::diagnostic_generating(e, now)
}

// R2 observations can outlast the original progress sample. Require fresh
// slot movement in the guardian's own reread, not just a recent heartbeat.
fn diagnostic_advance(e: &Epoch, sample: &state::Sample, now: i64) -> bool {
    if sample.target != e.sample.target
        || sample
            .slot
            .zip(e.sample.slot)
            .is_none_or(|(current, last)| current < last)
        || sample.diagnostic_progress_at < e.sample.diagnostic_progress_at
    {
        return false;
    }
    let mut updated = e.clone();
    updated.sample = sample.clone();
    live_diagnostic(&updated, now)
}

// A reproduction can supply live dashboard measurements, never a completed
// production stage. Require the planner to budget both runs through commit.
fn diagnostic_forecast(e: &Epoch, at: i64, row: &planner::Forecast) -> bool {
    let stages = &row.stages;
    at >= e.since
        && e.owner.as_ref().is_some_and(|owner| row.host == owner.host)
        && row.epoch == e.epoch
        && stages
            .first()
            .is_some_and(|stage| stage.phase == Phase::Repair)
        && stages.iter().any(|stage| stage.phase == Phase::Generate)
        && stages
            .last()
            .is_some_and(|stage| stage.phase == Phase::Commit && stage.end == row.eta)
}

type Measurement = (u64, Option<Value>);

// An archive first appearing between the zero-byte measurement and the
// conditional write is allowed. A replaced child or pinned inode is not.
fn diagnostic_continues(previous: &Value, current: &Value, bytes: u64) -> bool {
    if !previous.is_object() || !current.is_object() {
        return false;
    }
    let mut expected = previous.clone();
    if bytes == 0 && previous.get("file").is_some_and(Value::is_null) {
        expected["file"] = current["file"].clone();
    }
    expected == *current
}

fn matches_measurement(previous: &Option<Value>, current: &Option<Value>, bytes: u64) -> bool {
    match (previous, current) {
        (Some(a), Some(b)) if a.get("diagnostic").is_some() => {
            diagnostic_continues(&a["diagnostic"], &b["diagnostic"], bytes)
        }
        _ => previous == current,
    }
}

// This pin is private evidence for the status request only. The operation
// UUID is local to the scratch copy, never a production artifact ID.
fn diagnostic_output(db: &State, e: &Epoch, order: &Order) -> Result<Option<Measurement>> {
    let (original, ticket) = diagnostic::status_claim(db, e, order)?;
    let Check::Running(owner, Some(progress)) = order.check()? else {
        return Ok(None);
    };
    ensure!(
        Some(owner.as_ref()) == e.owner.as_ref(),
        "wrong diagnostic owner"
    );
    if progress.phase != Phase::Generate
        || !diagnostic_advance(e, &progress.sample, state::now())
        || !progress.live_child(&owner)?
    {
        return Ok(None);
    }
    private_dir(&order.plan.cache_path())?;
    private_dir(&order.plan.output_dir())?;
    let sample = sample_cohort(db, e, order.id, order, progress.child);
    if !progress.live_child(&owner)? {
        return Ok(None);
    }
    let Some((size, file)) = sample? else {
        return Ok(None);
    };
    ensure!(
        diagnostic::status_claim(db, e, order)? == (original, ticket.clone()),
        "diagnostic workspace changed"
    );
    let pin = json!({"original":original, "ticket":ticket, "operation":order.id,
        "child":progress.child, "ticks":progress.child_ticks, "file":file});
    if let Some(last) = &e.status
        && last["operation_id"] == json!(order.id)
    {
        ensure!(
            diagnostic_continues(
                &last["diagnostic"],
                &pin,
                last["payload"]["jet_size_bytes"]
                    .as_u64()
                    .context("missing prior diagnostic size")?
            ),
            "diagnostic status identity changed"
        );
    }
    Ok(Some((size, Some(json!({"diagnostic":pin})))))
}

/// None defers a sample without creating a status intent. A measured zero
/// means the authenticated attempt has no archive yet or it is still empty.
fn storage_output(db: &State, e: &Epoch, order: &Order) -> Result<Option<Measurement>> {
    if e.phase == Phase::Repair {
        return diagnostic_output(db, e, order);
    }
    let store = Store::open(
        &db.conn,
        &db.config.node,
        &db.config.root,
        db.generation.try_into()?,
    )?;
    let id = *e
        .artifacts
        .get(2)
        .context("missing private output registration")?;
    let output = store.attempt_path(id, Kind::Archive, e)?;
    private_dir(&output)?;
    ensure!(output == order.plan.output_dir(), "wrong order output");
    let sample = measured_output(db, e, order, id, &output, |child| {
        sample_replay(db, &store, e, id, order, child)
    })?;
    ensure!(
        store.path(id)? == output,
        "managed root moved during measurement"
    );
    Ok(sample)
}

fn measured_output(
    db: &State,
    e: &Epoch,
    order: &Order,
    id: Uuid,
    output: &Path,
    sample: impl FnOnce(u32) -> Result<Option<Measurement>>,
) -> Result<Option<Measurement>> {
    // The node writes in the private cohort first, then moves the same
    // inode into the managed output. The durable pin uses the archive ID
    // across both locations. Never substitute the monitor's cached sample.
    if matches!(e.phase, Phase::Warmup | Phase::Generate) {
        let Check::Running(owner, Some(progress)) = order.check()? else {
            // The guardian can be visible before its first child receipt.
            return Ok(None);
        };
        ensure!(
            Some(owner.as_ref()) == e.owner.as_ref(),
            "wrong replay owner"
        );
        if !progress.live_child(&owner)? {
            return Ok(None);
        }
        let sample = sample(progress.child);
        if !progress.live_child(&owner)? {
            return Ok(None);
        }
        sample
    } else {
        Ok(Some(sample_output(db, e, id, output)?))
    }
}

#[derive(Clone, Copy)]
struct DuringHash<'a> {
    window: &'a Peer<'a>,
    release: &'a dyn Fn() -> Result<()>,
}

// Both first submission and a retry must measure the live file under
// the same custody rules. A cached plan or worker sample is insufficient.
#[derive(Clone, Copy)]
struct Source<'a> {
    db: &'a State,
    peer: Option<DuringHash<'a>>,
}

impl Source<'_> {
    fn check_release(self) -> Result<()> {
        if let Some(guard) = self.peer {
            (guard.release)()?;
        }
        Ok(())
    }

    fn measure(self, e: &Epoch, order: &Order) -> Result<Option<Measurement>> {
        let db = self.db;
        let Some(DuringHash { window: peer, .. }) = self.peer else {
            return storage_output(db, e, order);
        };
        let claims = peer.check(db, e, order)?;
        let id = e.artifacts[2];
        let output = order.plan.output_dir();
        private_dir(&output)?;
        let sample = measured_output(db, e, order, id, &output, |child| {
            sample_cohort(db, e, id, order, child)
        })?;
        ensure!(
            peer.check(db, e, order)? == claims,
            "changed peer claims during measurement"
        );
        Ok(sample)
    }
}

fn sample_replay(
    db: &State,
    store: &Store<'_>,
    e: &Epoch,
    id: Uuid,
    order: &Order,
    child: u32,
) -> Result<Option<Measurement>> {
    let cache = *e
        .artifacts
        .get(1)
        .context("missing private cache registration")?;
    let plan = &order.plan;
    ensure!(
        store.attempt_path(cache, Kind::Cache, e)? == plan.cache_path(),
        "wrong order cache"
    );
    let sample = sample_cohort(db, e, id, order, child)?;
    ensure!(
        store.path(cache)? == plan.cache_path(),
        "managed cache moved during measurement"
    );
    Ok(sample)
}

fn sample_cohort(
    db: &State,
    e: &Epoch,
    id: Uuid,
    order: &Order,
    child: u32,
) -> Result<Option<Measurement>> {
    let plan = &order.plan;
    let path = plan.archive_path();
    let published = !missing(&path)?;
    let sample = (|| -> Result<Measurement> {
        let staged = plan.staged_archives(child, order.issued)?;
        let output = plan.output_dir();
        let dir = match &staged {
            Some(dir) if !published => dir,
            Some(dir) => {
                ensure!(
                    missing(&dir.join(archive_key(e.epoch)?))?,
                    "conflicting staged and final archives"
                );
                &output
            }
            None => &output,
        };
        let measurement = sample_output(db, e, id, dir)?;
        ensure!(
            plan.staged_archives(child, order.issued)? == staged,
            "cohort changed during measurement"
        );
        Ok(measurement)
    })();
    // The node can rename the archive and clean up the run while we
    // measure. Let the next poll sample the new location from scratch.
    if !published && !missing(&path)? {
        return Ok(None);
    }
    sample.map(Some)
}

fn missing(path: &Path) -> Result<bool> {
    match path.symlink_metadata() {
        Ok(_) => Ok(false),
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => Ok(true),
        Err(err) => Err(err.into()),
    }
}

fn sample_output(db: &State, e: &Epoch, id: Uuid, dir: &Path) -> Result<Measurement> {
    let path = dir.join(archive_key(e.epoch)?);
    let prior = e
        .status
        .as_ref()
        .filter(|v| v["origin_attempt"] == e.attempt)
        .and_then(|v| {
            let pin = if e.phase == Phase::Repair {
                if v["operation_id"] != json!(id) {
                    return None;
                }
                &v["diagnostic"]["file"]
            } else {
                &v["file"]
            };
            (!pin.is_null()).then_some((pin, &v["payload"]["jet_size_bytes"]))
        });
    let sealed = matches!(
        e.phase,
        Phase::LocalChecks | Phase::Upload | Phase::Readback | Phase::Playback | Phase::Commit
    );
    let (expected, pin) = match path.symlink_metadata() {
        Ok(m) => {
            ensure!(
                !matches!(e.phase, Phase::Preflight | Phase::Acquire),
                "archive present before the producer started"
            );
            let identity = json!({"dev":m.dev(),"inode":m.ino(),"artifact":id});
            if let Some((old, _)) = prior {
                ensure!(*old == identity, "archive replaced since previous sample");
            }
            let output = if sealed {
                let a = state::get::<crate::replay::Archive>(
                    &db.conn,
                    &format!("archive:{}", e.epoch),
                )?
                .context("missing archive seal")?;
                ensure!(
                    a.path == path
                        && a.epoch == e.epoch
                        && a.bytes == e.archive_bytes
                        && a.identity == (&m).into(),
                    "archive no longer matches producer closure"
                );
                Output::Sealed {
                    device: m.dev(),
                    inode: m.ino(),
                    length: e.archive_bytes,
                }
            } else {
                Output::Growing {
                    device: m.dev(),
                    inode: m.ino(),
                }
            };
            (output, Some(identity))
        }
        Err(err) if err.kind() == std::io::ErrorKind::NotFound && !sealed && prior.is_none() => {
            (Output::Uncreated, None)
        }
        Err(err) => return Err(err).context("expected archive is inaccessible or missing"),
    };
    let size = measure_output(dir, e.epoch, expected)?;
    if let Some((_, previous)) = prior {
        ensure!(
            previous.as_u64().is_some_and(|old| size >= old),
            "archive shrank since previous sample"
        );
    }
    Ok((size, pin))
}

fn prior(e: &Epoch) -> Result<Option<OwnedStatus>> {
    e.status
        .as_ref()
        .map(|v| serde_json::from_value(v["owned"].clone()).context("unmanaged status owner"))
        .transpose()
}

fn assert_current(db: &State, e: &Epoch, live: Option<&Owner>) -> Result<Option<Order>> {
    db.transaction(|c| {
        let current = db.epoch(e.epoch)?;
        ensure!(
            current == *e && !current.held && !current.imported,
            "claim changed"
        );
        let Some(o) = live else {
            ensure!(
                e.phase == Phase::Landed
                    && e.landed.is_some()
                    && e.operation.is_none()
                    && e.owner.is_none(),
                "not a settled landing"
            );
            return Ok(None);
        };
        ensure!(
            o.matched
                && !o.remote
                && o.host == db.config.node
                && lower_hex(&o.iid, 32)
                && o.pid > 1
                && o.ticks > 0
                && !o.unit.is_empty()
                && crate::executor::is_live(o),
            UNCONFIRMED
        );
        let id = e.operation.context("effect")?;
        let (kind, started, generation, spec): (String, i64, i64, String) = c.query_row(
            "SELECT kind,started,generation,spec FROM effects
             WHERE epoch=? AND id=? AND result IS NULL AND generation<=?",
            params![e.epoch, id.to_string(), db.generation],
            |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?, r.get(3)?)),
        )?;
        let order: crate::executor::Order = serde_json::from_str(&spec)?;
        let initial = match e.phase {
            Phase::Preflight | Phase::Acquire => e.phase,
            Phase::Warmup | Phase::Generate | Phase::Repair => Phase::Warmup,
            Phase::LocalChecks
            | Phase::Upload
            | Phase::Readback
            | Phase::Playback
            | Phase::Commit => Phase::LocalChecks,
            _ => bail!("no active phase"),
        };
        ensure!(
            order.plan.epoch == e.epoch
                && order.attempt == e.attempt
                && order.id == id
                && order.node == o.host
                && order.boot == o.boot
                && order.issued == started
                && order.generation == generation
                && order.dir == db.dir.join("ops").join(id.to_string())
                && started <= o.observed
                && o.observed <= state::now()
                && order.action.initial() == initial
                && matches!(order.action, Action::DiagnosticReplay { .. })
                    == (e.phase == Phase::Repair)
                && (if e.phase == Phase::Repair {
                    kind == "diagnostic"
                } else {
                    json!(initial) == kind
                })
                && o.phase == initial.name(),
            "missing or expired effect"
        );
        if e.phase == Phase::Repair {
            diagnostic::status_claim(db, e, &order)?;
        }
        if let Action::Deliver { plan, verify, .. } = &order.action {
            ensure!(
                !*verify
                    && plan.generation == u64::try_from(generation)?
                    && plan.operation_id == id.to_string()
                    && plan.epoch == e.epoch,
                "wrong delivery claim"
            );
            Bound {
                path: dir(db, id).join("plan.json"),
                sha256: digest(&plan.body(*verify)?.1),
            }
            .verify()?;
        }
        Ok(Some(order))
    })
}

fn timestamp(ts: i64) -> Result<DateTime<Utc>> {
    DateTime::from_timestamp(ts, 0).context("invalid clock")
}

// Match the guardian's actual result and the controller's independent
// cgroup-drain evidence. Mere absence from the active queue is insufficient.
fn drained(
    db: &State,
    n: u64,
    id: Uuid,
    attempt: u64,
    iid: Option<&str>,
    diagnostic_pin: Option<&Value>,
) -> Result<Value> {
    let (spec, raw): (String, String) = db.conn.query_row(
        "SELECT spec,result FROM effects WHERE epoch=? AND id=? AND result IS NOT NULL",
        params![n, id.to_string()],
        |r| Ok((r.get(0)?, r.get(1)?)),
    )?;
    let order: crate::executor::Order = serde_json::from_str(&spec)?;
    let result: crate::executor::ResultFile = serde_json::from_str(&raw)?;
    let root = db.dir.join("ops").join(id.to_string());
    private_dir(&root)?;
    ensure!(
        order.id == id
            && order.plan.epoch == n
            && order.node == db.config.node
            && order.dir == root
            && order.attempt == attempt
            && result.id == id
            && result.spec_sha256 == order.digest()?
            && result.owner.host == order.node
            && result.owner.boot == order.boot
            && result.owner.matched
            && !result.owner.remote
            && iid.is_none_or(|owner| owner == result.owner.iid),
        "different predecessor attempt"
    );
    let terminal = Bound {
        path: root.join("result.json"),
        sha256: digest(raw.as_bytes()),
    };
    terminal.verify()?;
    let expected = json!({"id":id,"epoch":n,"owner":result.owner,"exit":result.exit,"physically_drained":true,"result_sha256":terminal.sha256});
    if matches!(order.action, Action::DiagnosticReplay { .. }) {
        let pin = diagnostic_pin.context("missing diagnostic predecessor")?;
        ensure!(
            iid.is_some() && pin["operation"] == json!(id),
            "wrong diagnostic predecessor"
        );
        let drain = diagnostic::status_drain(
            db,
            &order,
            &terminal.sha256,
            serde_json::from_value(pin["original"].clone())?,
            pin["ticket"]
                .as_str()
                .context("missing diagnostic ticket")?,
        )?;
        // The transfer carries the same small owner summary, plus the real
        // diagnostic drain digest. Never mint a production drain on disk.
        let mut summary = expected;
        summary["diagnostic_drain_sha256"] = json!(drain.sha256);
        return Ok(
            json!({"owner":result.owner,"terminal":terminal,"drain":drain,"summary":summary}),
        );
    }
    ensure!(
        diagnostic_pin.is_none(),
        "diagnostic status names a production order"
    );
    let drain = Bound {
        path: root.join("drain.json"),
        sha256: digest(&serde_json::to_vec(&expected)?),
    };
    drain.verify()?;
    let recorded: String = db.conn.query_row(
        "SELECT data FROM evidence WHERE epoch=? AND kind='drain' AND sha=?",
        params![n, drain.sha256],
        |row| row.get(0),
    )?;
    ensure!(
        digest(recorded.as_bytes()) == drain.sha256,
        "missing controller drain"
    );
    Ok(json!({"owner":result.owner,"terminal":terminal,"drain":drain}))
}

// The ticket authenticates this snapshot of the source controller's checks.
// Carry the publication verbatim and the small drain record (which pins the
// guardian result). The receiver must never resolve a source-host pathname.
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Predecessor {
    receipt: String,
    attempt: u64,
    drain: Value,
    drain_sha256: String,
}

impl Predecessor {
    fn check(&self, e: &Epoch, old: &OwnedStatus) -> Result<u64> {
        let status = e.status.as_ref().context("missing predecessor status")?;
        let id: Uuid = serde_json::from_value(status["operation_id"].clone())?;
        let owner: Owner = serde_json::from_value(self.drain["owner"].clone())?;
        ensure!(
            self.drain["id"] == json!(id)
                && self.drain["epoch"] == e.epoch
                && self.drain["physically_drained"] == true
                && self.drain["result_sha256"]
                    .as_str()
                    .is_some_and(|s| lower_hex(s, 64))
                && digest(&serde_json::to_vec(&self.drain)?) == self.drain_sha256
                && owner.matched
                && !owner.remote
                && owner.iid == repair_status::guardian(status, old)?
                && lower_hex(&owner.iid, 32)
                && status["origin_attempt"] == self.attempt
                && match (
                    status.get("diagnostic"),
                    self.drain.get("diagnostic_drain_sha256")
                ) {
                    (None, None) => true,
                    (Some(pin), Some(sha)) =>
                        pin["operation"] == json!(id)
                            && sha.as_str().is_some_and(|s| lower_hex(s, 64)),
                    _ => false,
                },
            "different status predecessor drain"
        );
        let receipt: Value = serde_json::from_str(&self.receipt)?;
        let op: StatusOperation = serde_json::from_value(receipt["operation"].clone())?;
        let destination: Destination = serde_json::from_value(receipt["destination"].clone())?;
        destination.validate()?;
        ensure!(
            receipt["schema"] == "generation-supervisor-status-publication-v1"
                && digest(self.receipt.as_bytes()) == old.receipt.sha256
                && old.epoch == e.epoch
                && op.epoch == e.epoch
                && op.generation > 0
                && op.owner == old.owner
                && status["owner_iid"] == op.owner
                && status["origin_iid"] == op.origin
                && status["etag"] == old.object.etag
                && status["sha256"] == digest(&old.object.bytes),
            "different predecessor publication"
        );
        Ok(op.generation)
    }
}

fn carried(db: &State, e: &Epoch, old: &OwnedStatus, hash: &Value) -> Result<Predecessor> {
    let hash = hash.as_str().context("invalid predecessor digest")?;
    let raw: String = db.conn.query_row(
        "SELECT data FROM evidence WHERE epoch=? AND kind='status_predecessor' AND sha=?",
        params![e.epoch, hash],
        |r| r.get(0),
    )?;
    ensure!(digest(raw.as_bytes()) == hash, "changed predecessor proof");
    let proof: Predecessor = serde_json::from_str(&raw)?;
    ensure!(
        state::get::<u64>(&db.conn, &format!("status_generation_base_{}", e.epoch))?
            == Some(proof.check(e, old)?),
        "different predecessor generation"
    );
    Ok(proof)
}

fn predecessor(db: &State, e: &Epoch, old: &OwnedStatus) -> Result<Value> {
    let last = e.status.as_ref().context("handoff")?;
    if let Some(hash) = last.get("predecessor_sha256") {
        let proof = carried(db, e, old, hash)?;
        return Ok(json!({"drain":proof.drain, "predecessor_sha256":hash}));
    }
    let id: Uuid = serde_json::from_value(last["operation_id"].clone())?;
    let attempt = last["origin_attempt"].as_u64().context("attempt")?;
    if id.to_string() == crate::engine::interruption::OPERATION {
        return crate::engine::interruption::predecessor(db, e, &old.owner);
    }
    drained(
        db,
        e.epoch,
        id,
        attempt,
        Some(&repair_status::guardian(last, old)?),
        last.get("diagnostic"),
    )
}

pub(crate) fn export_predecessor(db: &State, e: &Epoch) -> Result<Value> {
    let current = db.epoch(e.epoch)?;
    ensure!(
        current.status == e.status
            && current.operation.is_none()
            && current.owner.is_none()
            && !state::status_pending(&db.conn, e.epoch)?,
        "active, changed or pending predecessor status"
    );
    let Some(old) = prior(e)? else {
        return Ok(Value::Null);
    };
    old.validated()?;
    let last = current.status.context("missing status")?;
    if let Some(hash) = last.get("predecessor_sha256") {
        return Ok(serde_json::to_value(carried(db, e, &old, hash)?)?);
    }
    ensure!(
        last["operation_id"] != crate::engine::interruption::OPERATION,
        "interruption is local to this campaign"
    );
    let checked = predecessor(db, e, &old)?;
    let drain: Bound = serde_json::from_value(checked["drain"].clone())?;
    let (drain, drain_sha256) = if let Some(summary) = checked.get("summary") {
        drain.verify()?;
        (summary.clone(), digest(&serde_json::to_vec(summary)?))
    } else {
        (serde_json::from_slice(&drain.read()?)?, drain.sha256)
    };
    let proof = Predecessor {
        receipt: String::from_utf8(old.receipt.read()?)?,
        attempt: last["origin_attempt"].as_u64().context("attempt")?,
        drain,
        drain_sha256,
    };
    ensure!(
        proof.check(e, &old)? <= status_generation(db, e.epoch)?,
        "future predecessor generation"
    );
    Ok(serde_json::to_value(proof)?)
}

// Writer generations are local to each controller. Offset the epoch's status
// sequence by the last imported publication so a younger target can take over.
// Apply the same offset to the pending-operation fence on restart.
fn status_generation(db: &State, epoch: u64) -> Result<u64> {
    let base = state::get::<u64>(&db.conn, &format!("status_generation_base_{epoch}"))?
        .unwrap_or_default();
    base.checked_add(db.generation.try_into()?)
        .context("status generation exhausted")
}

/// The caller has verified the target-bound ticket and owns the transaction.
/// This installs evidence only. The first mutation still requires a live
/// claim, matching destination, exact before-image and conditional write.
pub(crate) fn import_predecessor(db: &State, e: &mut Epoch, proof: &Value) -> Result<()> {
    ensure!(
        !state::status_pending(&db.conn, e.epoch)?,
        "pending target publication"
    );
    let Some(mut old) = prior(e)? else {
        ensure!(proof.is_null(), "unexpected status predecessor");
        return Ok(());
    };
    let proof: Predecessor = serde_json::from_value(proof.clone())?;
    let base = proof.check(e, &old)?;
    let record = e.status.as_mut().context("missing predecessor")?;
    if let Some(previous) = record.get("predecessor_sha256") {
        ensure!(
            previous == &json!(digest(&serde_json::to_vec(&proof)?)),
            "changed predecessor on repeated handoff"
        );
    }
    let dir = db.dir.join("status-predecessors");
    state::private(&dir)?;
    File::open(&db.dir)?.sync_all()?;
    old.receipt = super::journal::commit(
        &dir,
        &format!("{}.json", old.receipt.sha256),
        proof.receipt.as_bytes(),
    )?;
    old.validated()?;
    let hash = state::evidence(&db.conn, e.epoch, "status_predecessor", &proof)?;
    state::put(
        &db.conn,
        &format!("status_generation_base_{}", e.epoch),
        &base,
    )?;
    status_generation(db, e.epoch)?;
    record["owned"] = json!(old);
    record["predecessor_sha256"] = json!(hash);
    // An inode on the previous host cannot identify a restored local output.
    record["file"] = Value::Null;
    Ok(())
}

fn missed_diagnostic_cut(c: &rusqlite::Connection, previous: &EpochStatus) -> Result<bool> {
    let sampled = DateTime::parse_from_rfc3339(&previous.sampled_at_utc)?.timestamp();
    Ok(state::get::<i64>(c, "status_inventory_at")?.is_some_and(|at| sampled < at))
}

// The public countdown is anchored to its sample. Elapsed time alone
// doesn't change the prediction, but even a small replan supersedes it.
fn due(previous: &EpochStatus, eta: i64, now: i64) -> Result<bool> {
    let prior = previous.landing()?;
    Ok(prior <= timestamp(now)? || prior != timestamp(eta)?)
}

// A local intent may have waited behind the commit lock across a replan.
// Once a request is on disk, only its original journal can reconcile it.
fn unsent_forecast_current(e: &Epoch, sample: &EpochStatus, plan: &Plan, now: i64) -> Result<bool> {
    let Some(row) = plan.epochs.iter().find(|row| row.epoch == e.epoch) else {
        return Ok(false);
    };
    Ok((0..=1800).contains(&now.saturating_sub(plan.at))
        && (e.phase != Phase::Repair
            || repair_status::idle(e)
            || diagnostic_forecast(e, plan.at, row))
        && !due(sample, row.eta, now)?)
}

#[cfg(test)]
fn candidate(
    db: &State,
    e: &Epoch,
    plan: &Plan,
    cycle: bool,
    gate: Option<&repair_status::Gate<'_>>,
) -> Result<Option<(Pending, Option<Value>)>> {
    propose(Source { db, peer: None }, e, plan, cycle, gate)
}

fn propose(
    source: Source<'_>,
    e: &Epoch,
    plan: &Plan,
    cycle: bool,
    gate: Option<&repair_status::Gate<'_>>,
) -> Result<Option<(Pending, Option<Value>)>> {
    let db = source.db;
    let old = prior(e)?;
    let last = e.status.as_ref();
    let transferred = last.is_some_and(|s| s.get("predecessor_sha256").is_some());
    let old_sample = old.as_ref().map(|p| p.validated()).transpose()?;
    let epoch = e.epoch;
    let now = state::now();
    let mut repair = None;
    let (operation_id, owner, origin, origin_started, producer_clock, sample, landing, file) =
        if e.phase == Phase::Landed {
            let Some(o) = &old else { return Ok(None) };
            assert_current(db, e, None)?;
            let data: String =
                db.conn
                    .query_row("SELECT proof FROM landings WHERE epoch=?", [epoch], |r| {
                        r.get(0)
                    })?;
            let proof: Value = serde_json::from_str(&data)?;
            let mut matched = None;
            let mut stmt = db.conn.prepare(
                "SELECT id FROM effects WHERE epoch=? AND result IS NOT NULL ORDER BY started DESC",
            )?;
            for id in stmt.query_map([epoch], |r| r.get::<_, String>(0))? {
                let id: Uuid = id?.parse()?;
                let path = dir(db, id).join("landing.json");
                if let Some(b) = existing(&path)? {
                    let v: Value = serde_json::from_slice(&b.read()?)?;
                    if v["delivery"] == proof {
                        ensure!(
                            matched.replace((id, path)).is_none(),
                            "ambiguous landing operation"
                        );
                    }
                }
            }
            let (id, path) = matched.context("missing owned landing")?;
            (
                id,
                o.owner.clone(),
                o.owner.clone(),
                0,
                false,
                None,
                Some(path),
                None,
            )
        } else if repair_status::idle(e) {
            let (Some(gate), Some(previous)) = (gate, old_sample.as_ref()) else {
                return Ok(None);
            };
            let Some((claim, sample, file)) =
                repair_status::proposal(db, e, plan, cycle, gate, previous)?
            else {
                return Ok(None);
            };
            let owner = claim.owner()?;
            let fields = (
                claim.original,
                owner.clone(),
                owner,
                claim.created,
                false,
                Some(sample),
                None,
                file,
            );
            repair = Some(claim);
            fields
        } else {
            let (Some(id), Some(o)) = (e.operation, e.owner.as_ref()) else {
                return Ok(None);
            };
            let Some(phase) = active_phase(e, &dir(db, id))? else {
                return Ok(None);
            };
            let row = plan
                .epochs
                .iter()
                .find(|f| f.epoch == epoch)
                .context("incomplete status forecast")?;
            if e.phase == Phase::Repair && !diagnostic_forecast(e, plan.at, row) {
                return Ok(None);
            }
            let forecast = timestamp(row.eta)?;
            if !cycle
                && !transferred
                && !last.is_some_and(|v| v["refresh_after_recovery"] == true)
                && let Some(previous) = old_sample.as_ref()
                && old.as_ref().is_some_and(|p| p.owner == o.iid)
                && previous.phase == phase
                && !due(previous, row.eta, now)?
                // Catch up on a missed diagnostic cut at the next fresh tick.
                && (e.phase != Phase::Repair || !missed_diagnostic_cut(&db.conn, previous)?)
            {
                return Ok(None);
            }
            ensure!(
                row.eta > now && plan.at <= now && now - plan.at <= 1800,
                "stale forecast; replan"
            );
            let order = assert_current(db, e, Some(o))?.context("missing active order")?;
            let producer = matches!(e.phase, Phase::Warmup | Phase::Generate);
            let retain = last.filter(|v| {
                e.phase != Phase::Repair
                    && v["origin_attempt"] == e.attempt
                    && ((!transferred && v["owner_iid"] == o.iid)
                        || (!producer && v["producer_clock"] == true))
            });
            let origin = retain
                .and_then(|s| s["origin_iid"].as_str())
                .unwrap_or(&o.iid)
                .to_owned();
            let origin_started = retain
                .and_then(|s| s["origin_started"].as_i64())
                .unwrap_or(o.observed);
            ensure!(
                origin_started > 0 && origin_started <= now,
                "invalid origin"
            );
            let (size, file) = match source.measure(e, &order) {
                Ok(Some(sample)) => sample,
                Ok(None) => return Ok(None),
                // A storage rotation holds the same flock while reading a batch.
                // No status intent has been created. Retry sampling on the next tick.
                Err(err)
                    if err.to_string() == "storage root already owned"
                        && err
                            .downcast_ref::<std::io::Error>()
                            .is_some_and(|io| io.kind() == std::io::ErrorKind::WouldBlock) =>
                {
                    return Ok(None);
                }
                Err(err) => return Err(err),
            };
            let status = EpochStatus::measured(
                epoch,
                size,
                timestamp(origin_started)?,
                timestamp(now)?,
                forecast,
                phase,
            )?;
            if let Some(previous) = &old_sample {
                ensure!(
                    previous.sampled_at_utc < status.sampled_at_utc,
                    "coalesce at the next measured second"
                );
            }
            (
                id,
                o.iid.clone(),
                origin,
                origin_started,
                producer || retain.is_some_and(|v| v["producer_clock"] == true),
                Some(status),
                None,
                file,
            )
        };
    let pending = db.transaction(|c| {
        let model = plan.epochs.iter().find(|f| f.epoch == epoch);
        let model_sha256 = state::evidence(c, epoch, "status_model", &model)?;
        let plan_sha256 = state::sha(serde_json::to_vec(plan)?);
        let mut event = json!({
            "campaign":db.config.id, "epoch":e.epoch, "phase":e.phase,
            "version":e.version, "attempt":e.attempt, "operation":operation_id,
            "owner":e.owner, "origin":origin, "sample":sample, "file":file, "landing":landing
        });
        if let Some(claim) = &repair {
            event["repair"] = json!(claim);
        }
        let evidence_sha256 = state::evidence(c, epoch, "status_event", &event)?;
        let transfer = old
            .as_ref()
            .filter(|p| transferred || p.owner != owner || landing.is_some());
        let handoff_sha256 = if let Some(previous) = transfer {
            let predecessor = predecessor(db, e, previous)?;
            let completed = if landing.is_some() {
                Some(drained(db, epoch, operation_id, e.attempt, None, None)?)
            } else {
                None
            };
            let handoff = json!({
                "predecessor":predecessor, "completed":completed, "next":evidence_sha256
            });
            Some(state::evidence(c, epoch, "status_handoff", &handoff)?)
        } else {
            None
        };
        let op = StatusOperation {
            epoch,
            generation: status_generation(db, epoch)?,
            operation_id: Uuid::new_v4().to_string(),
            owner,
            origin,
            evidence_sha256,
            model_sha256,
            plan_sha256,
            handoff_sha256,
        };
        let pending = Pending {
            op,
            operation_id,
            origin_started,
            producer_clock,
            sample,
            previous: old,
            repair,
            landing,
            attempt: e.attempt,
        };
        state::put(c, &format!("pending_status_{epoch}"), &(&pending, &file))?;
        Ok(pending)
    })?;
    Ok(Some((pending, file)))
}

// The uploader checks this file under the very same flock. Remove it only
// after a durable receipt or proof that no request was possible. If the
// controller dies, its successor reconciles this exact UUID first.
fn clear_barrier(dir: &Path, id: Uuid) -> Result<()> {
    if let Some(b) = existing(&dir.join("status-pending"))? {
        ensure!(b.read()? == id.as_bytes(), "foreign pending publication");
        fs::remove_file(b.path)?;
        File::open(dir)?.sync_all()?;
    }
    Ok(())
}

// A failure during GET/HEAD must not authorize a PUT. For
// pre-journal versions require the operator's exact request fingerprint
// for this writer, and the original send-time failure followed by an
// unchanged-preimage observation. Later read failures alone cannot qualify.
fn retry_source(
    db: &State,
    op: &StatusOperation,
    request: &Bound,
    journaled: bool,
    sampled: i64,
) -> Result<()> {
    let generation = status_generation(db, op.epoch)?;
    if journaled && op.generation == generation {
        return Ok(());
    }
    let review = state::get::<(i64, String)>(&db.conn, "review_status_request")?;
    ensure!(
        op.generation.checked_add(1) == Some(generation)
            && review == Some((db.generation, request.sha256.clone())),
        "unresolved status request, recheck operation before retry"
    );
    if !journaled {
        let sent = request.path.symlink_metadata()?.mtime();
        let mut stmt = db.conn.prepare(
            "SELECT at, data, kind FROM events WHERE epoch=? AND at>=?
             AND kind IN ('status_blocked','status_reconciled') ORDER BY rowid LIMIT 2",
        )?;
        let events = stmt
            .query_map(params![op.epoch, sampled], |row| {
                Ok((
                    row.get::<_, i64>(0)?,
                    row.get::<_, String>(1)?,
                    row.get::<_, String>(2)?,
                ))
            })?
            .collect::<rusqlite::Result<Vec<_>>>()?;
        // Older repair reporters refused the unresolved request before
        // checking its ticket. Require the send error and the subsequent
        // unchanged-preimage refusal, both for this reviewed replacement.
        if op.owner.starts_with("repair:") {
            let now = state::now();
            let [(first, error, blocked), (second, reason, unresolved)] = events.as_slice() else {
                bail!("missing repair replacement events");
            };
            ensure!(
                op.owner == op.origin
                    && op.handoff_sha256.is_none()
                    && blocked == "status_blocked"
                    && unresolved == "status_blocked"
                    && sent >= sampled
                    && (sent..=sent.saturating_add(31)).contains(first)
                    && (*first..=first.saturating_add(31)).contains(second)
                    && *second <= now
                    && now.saturating_sub(*first) >= mutation::throttle_delay(0)
                    && matches!(
                        error.as_str(),
                        r#""conditional R2 status operation refused (500)""#
                            | r#""conditional R2 status operation refused (502)""#
                            | r#""conditional R2 status operation refused (503)""#
                            | r#""conditional R2 status operation refused (504)""#
                    )
                    && reason == r#""repair retry no longer current""#,
                "missing reviewed repair replacement evidence"
            );
            return Ok(());
        }
        ensure!(
            events.len() == 2
                && events.iter().all(|event| event.2 == "status_blocked")
                && sent >= sampled
                && (sent..=sent.saturating_add(31)).contains(&events[0].0)
                && (events[0].1 == serde_json::to_string(&live::TransportUncertain.to_string())?
                    || (events[0].1 == r#""conditional R2 status operation refused (429)""#
                        && state::now().saturating_sub(events[0].0)
                            >= mutation::throttle_delay(0)))
                && events[1].0 >= events[0].0
                && events[1].1 == r#""unresolved status request, recheck operation before retry""#,
            "missing reviewed send-time status evidence"
        );
    }
    Ok(())
}

fn status_evidence(db: &State, n: u64, kind: &str, sha: &str) -> Result<Value> {
    let raw: String = db.conn.query_row(
        "SELECT data FROM evidence WHERE epoch=? AND kind=? AND sha=?",
        params![n, kind, sha],
        |row| row.get(0),
    )?;
    ensure!(state::sha(&raw) == sha, "changed status evidence");
    Ok(serde_json::from_str(&raw)?)
}

// An IID change is not a retry grant. The only non-ticket transfer we
// reconsider is a diagnostic's first handoff to its promoted archive.
fn diagnostic_transfer(e: &Epoch, p: &Pending) -> bool {
    e.status
        .as_ref()
        .is_some_and(|s| s.get("diagnostic").is_some())
        && p.sample
            .as_ref()
            .is_some_and(|sample| sample.phase != StatusPhase::Replay)
        && p.previous.as_ref().is_some_and(|old| {
            old.owner != p.op.owner && lower_hex(&old.owner, 32) && lower_hex(&p.op.owner, 32)
        })
}

fn check_promoted_handoff(db: &State, e: &Epoch, p: &Pending, file: &Option<Value>) -> Result<()> {
    let n = e.epoch;
    let old = e
        .status
        .as_ref()
        .context("missing diagnostic publication")?;
    let previous = p.previous.as_ref().context("missing diagnostic owner")?;
    let diagnostic: Uuid = serde_json::from_value(old["diagnostic"]["operation"].clone())?;
    let status = p.sample.as_ref().context("missing delivery publication")?;
    ensure!(
        diagnostic_transfer(e, p)
            && p.repair.is_none()
            && p.landing.is_none()
            && p.op.generation == status_generation(db, n)?
            && prior(e)?.as_ref() == Some(previous)
            && previous.validated()?.phase == StatusPhase::Replay
            && old.get("predecessor_sha256").is_none()
            && old.get("repair").is_none()
            && old["operation_id"] == json!(diagnostic)
            && old["owner_iid"] == previous.owner
            && old["origin_iid"] == previous.owner
            && old["producer_clock"] == false
            && old["origin_attempt"]
                .as_u64()
                .and_then(|a| a.checked_add(1))
                == Some(p.attempt)
            && e.attempt == p.attempt
            && !p.producer_clock
            && p.op.origin == p.op.owner
            && status.epoch == n
            && status.phase != StatusPhase::Replay,
        "wrong diagnostic delivery handoff"
    );
    repair_status::check_handoff(db, e, p, previous)?;
    let source = db.dir.join("ops").join(diagnostic.to_string());
    let drain = state::get::<String>(&db.conn, &format!("cleanup:{n}:{}", p.attempt))?
        .context("missing diagnostic cleanup pin")?;
    Bound {
        path: source.join("diagnostic-drain.json"),
        sha256: drain.clone(),
    }
    .verify()?;
    ensure!(
        status_evidence(db, n, "diagnostic_drain", &drain)?["state"] == "completed",
        "diagnostic did not complete"
    );

    // Recheck the original event and managed delivery even if the uploader
    // advanced or exited while the throttled request was in backoff.
    let event = status_evidence(db, n, "status_event", &p.op.evidence_sha256)?;
    let owner: Owner = serde_json::from_value(event["owner"].clone())?;
    let raw: String = db.conn.query_row(
        "SELECT spec FROM effects WHERE epoch=? AND id=? AND kind='local_checks'
          AND started=json_extract(spec,'$.issued') AND generation=json_extract(spec,'$.generation')
          AND generation<=?",
        params![n, p.operation_id.to_string(), db.generation],
        |row| row.get(0),
    )?;
    let order: Order = serde_json::from_str(&raw)?;
    let Action::Deliver {
        plan,
        verify: false,
        ..
    } = &order.action
    else {
        bail!("not a managed delivery")
    };
    let output = e
        .artifacts
        .get(2)
        .context("missing diagnostic delivery output")?;
    let archive = state::get::<crate::replay::Archive>(&db.conn, &format!("archive:{n}"))?
        .context("missing promoted archive")?;
    ensure!(
        event["campaign"] == json!(db.config.id)
            && event["epoch"] == n
            && event["attempt"] == p.attempt
            && event["operation"] == json!(p.operation_id)
            && event["origin"] == p.op.origin
            && event["sample"] == json!(status)
            && event["file"] == json!(file)
            && owner.iid == p.op.owner
            && owner.observed == p.origin_started
            && owner.matched
            && !owner.remote
            && owner.host == db.config.node
            && owner.host == order.node
            && owner.boot == order.boot
            && owner.phase == Phase::LocalChecks.name()
            && order.id == p.operation_id
            && order.attempt == p.attempt
            && order.plan.epoch == n
            && order.dir == db.dir.join("ops").join(p.operation_id.to_string())
            && plan.epoch == n
            && plan.operation_id == p.operation_id.to_string()
            && plan.generation == u64::try_from(order.generation)?
            && plan.attempt_id == format!("{n}-{}", p.attempt)
            && plan.archive_sha256 == archive.sha256
            && plan.archive_length == archive.bytes
            && archive.bytes == status.jet_size_bytes
            && plan.delivery.directory == order.plan.output_dir()
            && order
                .plan
                .reader
                .as_ref()
                .is_some_and(|r| r.path == plan.delivery.reader_plan.path
                    && r.sha256 == plan.delivery.reader_plan.sha256)
            && archive.receipt.path == source.join("archive-batch.json")
            && file.as_ref()
                == Some(
                    &json!({"artifact":output,"dev":archive.identity.device,"inode":archive.identity.inode})
                )
            && diagnostic::promote::revalidate(&db.conn, &order.plan, &archive)?,
        "unbound promoted delivery"
    );
    Bound {
        path: dir(db, p.operation_id).join("plan.json"),
        sha256: digest(&plan.body(false)?.1),
    }
    .verify()
}

fn retry_claim(
    source: Source<'_>,
    e: &Epoch,
    p: &Pending,
    file: &Option<Value>,
    plan: &Plan,
    request: &Bound,
    journaled: bool,
) -> Result<mutation::RetryWriter> {
    let db = source.db;
    let status = p.sample.as_ref().context("not a status publication")?;
    let sampled = DateTime::parse_from_rfc3339(&status.sampled_at_utc)?.timestamp();
    retry_source(db, &p.op, request, journaled, sampled)?;
    retry_evidence(db, e, p, file, plan, journaled, sampled)?;
    let owner = e.owner.as_ref().context("missing retry owner")?;
    let order = assert_current(db, e, Some(owner))?.context("missing live order")?;
    let (size, identity) = source
        .measure(e, &order)?
        .context("status output unavailable")?;
    ensure!(
        matches_measurement(file, &identity, status.jet_size_bytes)
            && size >= status.jet_size_bytes,
        "status retry output changed"
    );
    let writer = status_generation(db, e.epoch)?;
    Ok(if diagnostic_transfer(e, p) {
        mutation::RetryWriter::PromotedDiagnostic(writer)
    } else {
        mutation::RetryWriter::Existing(writer)
    })
}

fn retry_evidence(
    db: &State,
    e: &Epoch,
    p: &Pending,
    file: &Option<Value>,
    plan: &Plan,
    journaled: bool,
    sampled: i64,
) -> Result<()> {
    let status = p.sample.as_ref().context("not a status publication")?;
    let now = state::now();
    let latest = plan
        .epochs
        .iter()
        .find(|row| row.epoch == e.epoch)
        .context("missing latest forecast")?;
    let old = e.status.as_ref().context("missing prior status")?;
    let owner = e.owner.as_ref().context("missing status owner")?;
    let continuity = if diagnostic_transfer(e, p) {
        ensure!(journaled, "missing definitive diagnostic handoff refusal");
        check_promoted_handoff(db, e, p, file)?;
        p.origin_started == owner.observed
    } else if let Some(previous) = p
        .previous
        .as_ref()
        .filter(|s| s.owner.starts_with("repair:"))
    {
        // The new invocation starts its own clock. The mutation journal
        // separately requires a definitive 429 and no lost transport.
        ensure!(
            journaled
                && prior(e)?.as_ref() == Some(previous)
                && old.get("repair").is_some()
                && old["owner_iid"] == previous.owner,
            "changed repair owner"
        );
        repair_status::check_handoff(db, e, p, previous)?;
        p.op.origin == owner.iid
            && p.origin_started == owner.observed
            && p.producer_clock == matches!(e.phase, Phase::Warmup | Phase::Generate)
    } else {
        old["owner_iid"] == owner.iid
            && old["origin_attempt"] == e.attempt
            && old["operation_id"] == json!(p.operation_id)
            && old["origin_iid"] == p.op.origin
            && old["origin_started"] == p.origin_started
            && old["producer_clock"] == p.producer_clock
    };
    ensure!(
        !e.held
            && !e.imported
            && e.operation == Some(p.operation_id)
            && e.attempt == p.attempt
            && owner.iid == p.op.owner
            && continuity
            && active_phase(e, &dir(db, p.operation_id))? == Some(status.phase)
            && (journaled || status.phase == StatusPhase::Replay)
            && !db.paused()?
            && !state::get::<bool>(&db.conn, "drain")?.unwrap_or(false)
            && sampled <= now
            && status.landing()?.timestamp() > now
            && (0..=1800).contains(&(now - plan.at))
            && latest.eta > now
            && (e.phase != Phase::Repair || diagnostic_forecast(e, plan.at, latest)),
        "status retry no longer current"
    );
    let event = status_evidence(db, e.epoch, "status_event", &p.op.evidence_sha256)?;
    let forecast = status_evidence(db, e.epoch, "status_model", &p.op.model_sha256)?;
    ensure!(
        event["epoch"] == e.epoch
            && event["campaign"] == json!(db.config.id)
            && event["owner"] == json!(owner)
            && event["attempt"] == p.attempt
            && event["operation"] == json!(p.operation_id)
            && event["origin"] == p.op.origin
            && event["file"] == json!(file)
            && event["sample"] == json!(status)
            && forecast["epoch"] == e.epoch
            && forecast["eta"] == status.landing()?.timestamp(),
        "unbound retry evidence"
    );
    Ok(())
}

// Recover a sent request from the journal even if the worker has since
// exited. Keep its scratch inode separate from production custody.
fn separate_diagnostic_pin(e: &Epoch, record: &mut Value) {
    if let Some(pin) = record["file"].get("diagnostic").cloned() {
        record["diagnostic"] = pin;
        record["file"] = e
            .status
            .as_ref()
            .filter(|last| last["origin_attempt"] == record["origin_attempt"])
            .map_or(Value::Null, |last| last["file"].clone());
    }
}

fn publication_record(
    e: &Epoch,
    p: &Pending,
    file: &Option<Value>,
    status: &EpochStatus,
    owned: &OwnedStatus,
    sent: bool,
) -> Value {
    // Preserve the exact original sample on recovery, then force a fresh
    // measured update on the next normal pass even if ETA barely moved.
    let mut record = json!({"refresh_after_recovery":sent,"payload":status,"sampled_at_utc":status.sampled_at_utc,"owned":owned,
            "etag":owned.object.etag,"sha256":digest(&owned.object.bytes),"origin_iid":p.op.origin,
            "owner_iid":p.op.owner,"origin_started":p.origin_started,"origin_attempt":p.attempt,
            "operation_id":p.operation_id,"producer_clock":p.producer_clock,"file":file});
    if let Some(claim) = &p.repair {
        record["repair"] = json!(claim);
    }
    separate_diagnostic_pin(e, &mut record);
    record
}

fn next(
    source: Source<'_>,
    live: &LiveR2,
    e: &mut Epoch,
    cycle: bool,
    plan: &Plan,
    gate: Option<&repair_status::Gate<'_>>,
) -> Result<bool> {
    let db = source.db;
    let epoch = e.epoch;
    let pending_key = format!("pending_status_{epoch}");
    let saved = state::get::<Option<(Pending, Option<Value>)>>(&db.conn, &pending_key)?.flatten();
    let (p, file) = if let Some(saved) = saved {
        if source.peer.is_some_and(|g| g.window.source().0 == epoch) {
            let order = assert_current(db, e, e.owner.as_ref())?.context("missing delivery")?;
            let measured = source
                .measure(e, &order)?
                .context("missing sealed output")?;
            saved.0.check_delivery(db, e, &saved.1, &measured)?;
        }
        saved
    } else if let Some(action) = propose(source, e, plan, cycle, gate)? {
        action
    } else {
        return Ok(false);
    };
    let current_id: Uuid = p.op.operation_id.parse()?;
    let log = db.dir.join("status").join(current_id.to_string());
    state::private(&log)?;
    let opdir = dir(db, p.operation_id);
    // Serialize ticket updates against a new binding or incoming handoff.
    // Never create a status barrier inside a closed delivery operation.
    let _controller_lock = if p.repair.is_some() {
        let directory = File::open(&db.dir)?;
        fs2::FileExt::try_lock_exclusive(&directory)
            .context("range transfer or release change in progress")?;
        Some(directory)
    } else {
        None
    };
    let _lock = if p.repair.is_none() && opdir.try_exists()? {
        private_dir(&opdir)?;
        let lock = File::options()
            .read(true)
            .write(true)
            .create(true)
            .truncate(false)
            .mode(0o600)
            .custom_flags(libc::O_NOFOLLOW)
            .open(opdir.join("status-commit.lock"))?;
        fs2::FileExt::try_lock_exclusive(&lock).context("commit in progress")?;
        Some(lock)
    } else {
        None
    };
    let prior = prior(e)?;
    let generation = status_generation(db, epoch)?;
    ensure!(
        prior == p.previous && p.op.epoch == epoch && p.op.generation <= generation,
        "pending operation conflicts with current ownership"
    );
    if let Some(old) = &prior
        && let Some(hash) = e.status.as_ref().and_then(|s| s.get("predecessor_sha256"))
    {
        ensure!(p.op.handoff_sha256.is_some(), "missing status handoff");
        carried(db, e, old, hash)?;
    }
    let sent = existing(&log.join("request.json"))?.is_some();
    // An unsent operation can still own an intent or an empty directory.
    // Preserve its UUID so landing cleanup never has to infer ownership.
    let cancel = || {
        db.transaction(|c| {
            state::evidence(c, epoch, "status_unsent", &p.op)?;
            state::put(c, &pending_key, &Value::Null)
        })
    };
    p.check_owner()?;
    let (receipt, record) = if let Some(status) = &p.sample {
        let check_repair = || match gate {
            Some(gate) => repair_status::check(db, e, &p, &file, plan, gate),
            None => Ok(false),
        };
        let current = e.operation == Some(p.operation_id)
            && e.owner.as_ref().is_some_and(|o| o.iid == p.op.owner)
            && p.attempt == e.attempt
            && p.op.generation == generation;
        // A worker can advance or exit during backoff. Reprice an obsolete
        // replacement only after every send was definitively refused and
        // authenticated readback still matches the original predecessor.
        if sent
            && p.op.generation == generation
            && let Some(old) = &prior
            && (old.owner.starts_with("repair:")
                || p.repair.is_some()
                || diagnostic_transfer(e, &p)
                || (old.owner == p.op.owner && p.op.handoff_sha256.is_none()))
            && (status.landing()?.timestamp() <= state::now()
                || p.repair.is_none()
                    && (!current || active_phase(e, &opdir)? != Some(status.phase)))
            && let Some(proof) = p.op.rejected_replacement(&log, live, status, old)?
        {
            if diagnostic_transfer(e, &p) {
                check_promoted_handoff(db, e, &p, &file)?;
            }
            if _lock.is_some() {
                clear_barrier(&opdir, current_id)?;
            }
            db.transaction(|c| {
                ensure!(
                    db.epoch(epoch)? == *e
                        && state::get::<Value>(c, &pending_key)? == Some(json!([p, file])),
                    "changed pending replacement"
                );
                state::evidence(c, epoch, "status_refused", &proof)?;
                state::put(c, &pending_key, &Value::Null)
            })?;
            return Ok(true);
        }
        if !sent
            && (!unsent_forecast_current(e, status, plan, state::now())?
                || if p.repair.is_some() {
                    p.op.generation != generation || !check_repair()?
                } else {
                    !current || active_phase(e, &opdir)? != Some(status.phase)
                })
        {
            if _lock.is_some() {
                clear_barrier(&opdir, current_id)?;
            }
            cancel()?;
            return Ok(true);
        }
        let retrying = std::cell::Cell::new(false);
        let retry = |request: &Bound, journaled: bool| {
            let writer = if p.repair.is_some() {
                ensure!(check_repair()?, "repair retry no longer current");
                retry_source(
                    db,
                    &p.op,
                    request,
                    journaled,
                    DateTime::parse_from_rfc3339(&status.sampled_at_utc)?.timestamp(),
                )?;
                mutation::RetryWriter::Existing(generation)
            } else {
                retry_claim(source, e, &p, &file, plan, request, journaled)?
            };
            source.check_release()?;
            retrying.set(true);
            Ok(writer)
        };
        let mut check = || {
            // The authenticated observations can outlive the binding that
            // admitted a concurrent measurement. Recheck before the CAS.
            source.check_release()?;
            if p.repair.is_some() && (!sent || retrying.get()) {
                ensure!(check_repair()?, "repair estimate no longer current");
            } else if current || retrying.get() {
                let checked = assert_current(db, e, e.owner.as_ref())?;
                // retry_claim already remeasures progress immediately before
                // consuming a retry. Afterwards only the writer fence applies.
                if e.phase == Phase::Repair && !sent {
                    let order = checked.context("missing diagnostic owner")?;
                    let (size, pin) = diagnostic_output(db, e, &order)?
                        .context("diagnostic child unavailable")?;
                    ensure!(
                        matches_measurement(&file, &pin, status.jet_size_bytes)
                            && size >= status.jet_size_bytes,
                        "diagnostic output changed before status update"
                    );
                }
            } else {
                // Observation alone never grants send authority. An explicit
                // review is scoped to one request and one successor writer.
                ensure!(sent, "stale write");
                db.transaction(|_| Ok(()))?;
            }
            Ok(())
        };
        check()?;
        if _lock.is_some() && !sent {
            ensure!(
                !opdir.join("commit-intent.json").try_exists()?,
                "marker commit in progress"
            );
        }
        if _lock.is_some() {
            super::journal::commit(&opdir, "status-pending", current_id.as_bytes())?;
        }
        let outcome =
            p.op.report_status(&log, live, status, prior.as_ref(), &mut check, &retry);
        if _lock.is_some() && (outcome.is_ok() || existing(&log.join("request.json"))?.is_none()) {
            clear_barrier(&opdir, current_id)?;
        }
        let owned = outcome?;
        let record = publication_record(e, &p, &file, status, &owned, sent);
        (owned.receipt, Some(record))
    } else {
        if p.op.generation != generation && !sent {
            cancel()?;
            return Ok(true);
        }
        let old = prior.as_ref().context("missing publication")?;
        let path = p.landing.as_ref().context("missing landing")?;
        let receipt = p.op.retire_verified(&log, live, old, path, || {
            assert_current(db, e, None).map(|_| ())
        })?;
        (receipt, None)
    };
    e.status = record;
    db.transaction(|c| {
        state::evidence(c, epoch, "status_result", &receipt)?;
        state::put(c, &pending_key, &Value::Null)?;
        state::record(c, e, "status_reconciled")
    })?;
    Ok(true)
}

const UNCONFIRMED: &str = "unconfirmed current invocation";

fn local_sample_race(reason: &str) -> bool {
    matches!(reason, UNCONFIRMED | "storage root already owned")
}

// A retry can finish its first probe before it publishes anything. The old
// status still belongs to the failed attempt. Authenticate that publication
// and the disposition without transferring ownership or consuming the grant.
fn retry_probe(
    db: &State,
    e: &Epoch,
    order: &Order,
    metadata: &Value,
    reason: &str,
    destination: &Destination,
) -> Result<bool> {
    let n = e.epoch;
    let status = e.status.as_ref().context("missing retry predecessor")?;
    if reason != UNCONFIRMED
        || !(FIRST..=LAST).contains(&n)
        || e.phase != Phase::Acquire
        || e.attempt != 2
        || e.inventory != "missing"
        || e.landed.is_some()
        || e.archive_bytes != 0
        || !matches!(order.action, Action::Probe(_))
        || status["origin_attempt"] != 1
        || status.get("predecessor_sha256").is_some()
        || state::status_pending(&db.conn, n)?
        || db.epoch(n)? != *e
    {
        return Ok(false);
    }
    // A matching string from an earlier operation is not this sample.
    let event = |kind: &str| -> Result<(i64, Value)> {
        let (seq, raw): (i64, String) = db.conn.query_row(
            "SELECT seq,data FROM events WHERE epoch=? AND kind=? ORDER BY seq DESC LIMIT 1",
            params![n, kind],
            |r| Ok((r.get(0)?, r.get(1)?)),
        )?;
        Ok((seq, serde_json::from_str(&raw)?))
    };
    let (start, dispatch) = event("dispatched")?;
    let (blocked, failure) = event("status_blocked")?;
    let (end, completion) = event("completed")?;
    ensure!(
        start < blocked && blocked < end
            && dispatch["op"] == json!(order.id)
            && dispatch["phase"] == json!(Phase::Preflight)
            && dispatch["attempt"] == e.attempt
            && failure == reason
            && completion["attempt"] == e.attempt
            && completion["phase"] == json!(e.phase)
            && completion.get("op") == Some(&Value::Null)
            && db.conn.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND id=?2
                    AND generation=?3 AND started=?4 AND rowid=(SELECT max(rowid) FROM effects WHERE epoch=?1))
                 AND NOT EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND result IS NULL)",
                params![n,order.id.to_string(),order.generation,order.issued],|r| r.get(0))?
            && (1..=db.generation).contains(&order.generation)
            && order.plan.snapshot.size == e.snapshot_bytes
            && state::get::<Value>(&db.conn,&format!("metadata:{n}"))?.as_ref() == Some(metadata),
        "different completed retry preflight"
    );
    order
        .plan
        .accept_preflight(&serde_json::to_vec(metadata)?)?;

    let retry = crate::repair::pending_retry(&db.conn, n)?.context("missing replay retry")?;
    let raw: String = db.conn.query_row(
        "SELECT v FROM settings WHERE k=?",
        [format!("superseded:{n}:1")],
        |r| r.get(0),
    )?;
    let archived = status_evidence(db, n, "superseded", &state::sha(&raw))?;
    let mut old = e.clone();
    old.attempt = 1;
    old.artifacts = serde_json::from_value(archived["artifacts"].clone())?;
    let incident = crate::repair::replay_restart(db, &old, &retry)?;
    let grant = status_evidence(db, n, "lane_retry", &retry)?;
    let ticket = grant["ticket"].as_str().context("missing retry ticket")?;
    let original = &incident["diagnostics"]["actions"][0]["id"];
    let root = db.config.root.join(format!("epoch-{n}"));
    ensure!(
        archived["epoch"] == n
            && archived["attempt"] == old.attempt
            && archived["reason"] == crate::repair::RETRY
            && archived["retry"] == retry
            && incident["artifacts"] == archived["artifacts"]
            && old.artifacts.len() == 3
            && e.artifacts.len() == 3
            && old
                .artifacts
                .iter()
                .chain(&e.artifacts)
                .collect::<std::collections::BTreeSet<_>>()
                .len()
                == 6
            && [
                order.plan.snapshot_dir(),
                order.plan.cache_path(),
                order.plan.output_dir()
            ]
            .into_iter()
            .eq(e.artifacts.iter().map(|id| root.join(id.to_string())))
            && match status.get("diagnostic") {
                Some(pin) => pin["original"] == *original && pin["ticket"] == ticket,
                None =>
                    status["operation_id"] == *original
                        && status
                            .get("repair")
                            .is_none_or(|claim| claim["ticket"] == ticket
                                && claim["failure_sha256"] == grant["failure"]),
            },
        "different replay retry predecessor"
    );
    let proof = export_predecessor(db, e)?;
    let receipt: Value = serde_json::from_str(
        proof["receipt"]
            .as_str()
            .context("missing predecessor receipt")?,
    )?;
    ensure!(
        receipt["destination"] == json!(destination),
        "different predecessor destination"
    );
    Ok(true)
}

// A probe or download can finish between owner's poll and status sampling.
// Only reconcile a missed *local* sample, never an outstanding publication.
// Recheck the exact durable transition even when the controller has restarted.
fn completed_intake(db: &State, e: &Epoch, reason: &str, dest: &Destination) -> Result<bool> {
    let expected = match e.phase {
        Phase::Acquire => Phase::Preflight,
        Phase::Warmup => Phase::Acquire,
        _ => return Ok(false),
    };
    if e.owner.is_some() || e.operation.is_some() || e.imported || e.held {
        return Ok(false);
    }
    let (id, kind, spec, result): (String, String, String, Option<String>) = db.conn.query_row(
        "SELECT id,kind,spec,result FROM effects WHERE epoch=? ORDER BY started DESC,rowid DESC LIMIT 1",
        [e.epoch],
        |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?, row.get(3)?)),
    )?;
    let Some(raw) = result else { return Ok(false) };
    let order: crate::executor::Order = serde_json::from_str(&spec)?;
    let result: crate::executor::ResultFile = serde_json::from_str(&raw)?;
    if json!(expected) != kind
        || order.action.initial() != expected
        || result.exit != Some(0)
        || !result.safe
        || result.error.is_some()
        || result.owner.phase != expected.name()
    {
        return Ok(false);
    }
    let id = id.parse()?;
    drained(db, e.epoch, id, e.attempt, None, None)?;
    if let Some(owned) = prior(e)? {
        owned.validated()?;
        let Some(status) = &e.status else {
            return Ok(false);
        };
        if owned.epoch != e.epoch || status["owner_iid"] != owned.owner {
            return Ok(false);
        }
        if status["origin_attempt"] != e.attempt {
            return retry_probe(db, e, &order, &result.result, reason, dest);
        }
        predecessor(db, e, &owned)?;
    }
    Ok(true)
}

/// Foreground owner only. `cycle` consumes the parent's one coordinated
/// inventory cut. Events otherwise issue targeted reads, never a second poll.
/// Individual errors stay visible without preventing independent work.
pub fn report(db: &State, dest: &Destination, cycle: bool) -> Result<()> {
    report_inner(db, dest, cycle, None, None)
}

type Reconcile<'a> = dyn Fn(&Epoch, &Observation) -> Result<bool> + 'a;

#[cfg(test)]
pub(crate) fn report_with_takeover(
    db: &State,
    dest: &Destination,
    cycle: bool,
    cleanup: impl Fn(&Epoch, &Observation) -> Result<bool>,
) -> Result<()> {
    report_inner(db, dest, cycle, Some(&cleanup), None)
}

pub(crate) fn report_inner(
    db: &State,
    dest: &Destination,
    cycle: bool,
    cleanup: Option<&Reconcile<'_>>,
    gate: Option<&repair_status::Gate<'_>>,
) -> Result<()> {
    run_report(Source { db, peer: None }, dest, cycle, cleanup, gate)
}

pub(crate) fn report_peer(
    db: &State,
    dest: &Destination,
    cycle: bool,
    window: &Peer<'_>,
    release: &dyn Fn() -> Result<()>,
) -> Result<()> {
    release()?;
    run_report(
        Source {
            db,
            peer: Some(DuringHash { window, release }),
        },
        dest,
        cycle,
        None,
        None,
    )
}

fn run_report(
    source: Source<'_>,
    dest: &Destination,
    cycle: bool,
    cleanup: Option<&Reconcile<'_>>,
    gate: Option<&repair_status::Gate<'_>>,
) -> Result<()> {
    let db = source.db;
    dest.validate()?;
    db.transaction(|_| Ok(()))?;
    let now = state::now();
    let cut = if cycle || cleanup.is_some() {
        let at = state::get::<i64>(&db.conn, "inventory_at")?.context("no accepted cut")?;
        let previous = state::get::<i64>(&db.conn, "status_inventory_at")?;
        ensure!(
            at <= now
                && now - at < 1800
                && if cycle {
                    previous.is_none_or(|prev| at - prev >= 1800)
                } else {
                    previous == Some(at)
                },
            "early or stale status cycle"
        );
        let rows = state::get::<Vec<Observation>>(&db.conn, "inventory")?
            .context("missing scope inventory")?;
        ensure!(
            rows.iter()
                .map(|r| r.pair.epoch)
                .eq(db.config.first..=db.config.last)
                && rows.iter().all(|r| &r.destination == dest),
            "incomplete scope inventory"
        );
        if cycle {
            let mut audit = Vec::new();
            for row in &rows {
                let entry = row.pair.classify()?;
                audit.push(json!({"epoch":entry.epoch,"pair":entry.state,"etag":row.status.as_ref().map(|s|&s.etag),
                "status_sha256":row.status.as_ref().map(|s|digest(&s.bytes))}));
            }
            db.transaction(|c| {
                state::evidence(c, 0, "status_inventory", &json!({"at":at,"audit":audit}))?;
                state::put(c, "status_inventory_at", &at)
            })?;
        }
        Some(rows)
    } else {
        None
    };
    let plan = planner::latest(&db.conn)?.context("missing current plan")?;
    let mut failures =
        state::get::<BTreeMap<u64, String>>(&db.conn, "status_failures")?.unwrap_or_default();
    let mut client = None;
    let intake = state::Intake::load(&db.conn, &db.config)?;
    // Poll and publish live samples before spending their freshness window
    // on serial readbacks for parked tickets. Preserve order within groups.
    let mut epochs = db.epochs()?;
    epochs.sort_by_key(repair_status::idle);
    for mut e in epochs {
        let n = e.epoch;
        if !intake.includes(n)
            && !(e.phase == Phase::Landed
                && e.status.is_some()
                && !intake.transferred.contains_key(&n))
            && e.operation.is_none()
            && !state::status_pending(&db.conn, n)?
        {
            failures.remove(&n);
            continue;
        }
        let result = (|| -> Result<bool> {
            let pending = state::get::<Value>(&db.conn, &format!("pending_status_{n}"))?
                .is_some_and(|v| !v.is_null());
            if let Some(rows) = &cut {
                let o = &rows[(n - db.config.first) as usize];
                if !pending
                    && let Some(cleanup) = cleanup
                    && cleanup(&e, o)?
                {
                    return Ok(true);
                }
            }
            ensure!(
                state::orphan_request(&db.conn, n)?.is_none(),
                "unresolved orphan status removal"
            );
            if cycle && let Some(rows) = &cut {
                let o = &rows[(n - db.config.first) as usize];
                if let Some(s) = &o.status {
                    s.validate(STATUS_LIMIT)?;
                    EpochStatus::decode(
                        n,
                        &s.bytes,
                        o.pair.classify()?.state == InventoryState::ReadyPair,
                    )?;
                }
                if !pending && !e.imported && !e.held {
                    let owned = prior(&e)?;
                    if let Some(old) = &owned {
                        old.validated()?;
                    }
                    ensure!(
                        owned.as_ref().map(|old| &old.object) == o.status.as_ref(),
                        "foreign, changed or unexpectedly absent status"
                    );
                }
            }
            if !cycle
                && !pending
                && e.operation.is_none()
                && let Some(reason) = failures.get(&n)
                && local_sample_race(reason)
            {
                if e.phase != Phase::Landed && !repair_status::idle(&e) {
                    return completed_intake(db, &e, reason, dest);
                }
                // A missed local sample cannot postpone status retirement
                // until the next cut. Fall through to the authenticated CAS
                // if there's an actual publication to retire.
                if e.status.is_none() {
                    assert_current(db, &e, None)?;
                    return Ok(true);
                }
            }
            if e.imported
                || e.held
                || (!pending
                    && e.operation.is_none()
                    && (e.phase != Phase::Landed || e.status.is_none())
                    && !(gate.is_some() && repair_status::idle(&e)))
            {
                return Ok(cycle);
            }
            if client.is_none() {
                client = Some(LiveR2::from_env(dest)?);
            }
            next(
                source,
                client.as_ref().context("credential binding")?,
                &mut e,
                cycle,
                &plan,
                gate,
            )
        })();
        if let Err(err) = result {
            let why = err.to_string();
            // A short-lived local race cannot supersede a known remote discrepancy.
            if local_sample_race(&why)
                && failures.get(&n).is_some_and(|old| !local_sample_race(old))
            {
                continue;
            }
            if failures.get(&n) != Some(&why) {
                db.transaction(|c| state::event(c, Some(n), "status_blocked", &why))?;
            }
            failures.insert(n, why);
        } else if result? || cycle {
            failures.remove(&n);
        }
    }
    db.transaction(|c| state::put(c, "status_failures", &failures))?;
    ensure!(
        failures.is_empty(),
        "{} status discrepancies pending reconciliation",
        failures.len()
    );
    Ok(())
}

#[cfg(test)]
pub(super) mod tests {
    use super::super::tests::{dest, object, status, tmp};
    use super::*;

    #[test]
    fn uploader_phase_uses_matching_events_and_stops_before_commit() -> Result<()> {
        let root = tmp();
        let d = root.path();
        let mut e = Epoch::new(227, state::now());
        let id = Uuid::new_v4();
        e.operation = Some(id);
        e.phase = Phase::LocalChecks;
        e.archive_bytes = 1234;
        let plan = SupervisorPlan {
            epoch: e.epoch,
            generation: 3,
            attempt_id: "227-1".into(),
            operation_id: id.to_string(),
            destination: dest(),
            delivery: Delivery {
                epoch: e.epoch,
                directory: d.join("output"),
                receipt_directory: d.join("receipts"),
                reader_plan: journal::commit(d, "reader.json", b"{}")?,
                part_size_mib: 64,
                concurrency: 8,
            },
            archive_length: e.archive_bytes,
            archive_sha256: "a".repeat(64),
            staged_etag: None,
            replace_archive: None,
            uploader_sha256: "b".repeat(64),
        };
        let args = plan.prepare(d)?;
        let emit = |kind: &str, detail: Value| {
            let event = json!({
                "event":kind, "plan_sha256":args.last().unwrap(),
                "at_unix_millis":42, "detail":detail
            });
            journal::commit(
                d,
                &format!("{kind}.json"),
                &serde_json::to_vec(&event).unwrap(),
            )
        };
        assert_eq!(active_phase(&e, d)?, None);
        emit("started", json!({"pid":42}))?;
        assert_eq!(active_phase(&e, d)?, Some(StatusPhase::Verification));
        emit(
            "local-accepted",
            json!({
                "sha256":plan.archive_sha256, "archive":{"length":e.archive_bytes}
            }),
        )?;
        let staged = json!({"length":e.archive_bytes, "etag":"abcdef-1"});
        let premature = emit("staged", staged.clone())?;
        assert!(active_phase(&e, d).is_err());
        fs::remove_file(premature.path)?;
        let intent = json!({
            "key":"epoch-227.jet", "length":e.archive_bytes, "part_size":64 << 20,
            "sha256":plan.archive_sha256
        });
        let corrupt = journal::commit(d, "create-intent.json", b"{}")?;
        assert!(active_phase(&e, d).is_err());
        fs::remove_file(corrupt.path)?;
        emit("create-intent", intent)?;
        assert_eq!(active_phase(&e, d)?, Some(StatusPhase::Upload));
        emit("staged", staged)?;
        assert!(active_phase(&e, d).is_err());
        emit(
            "complete-intent",
            json!({
                "key":"epoch-227.jet", "etag":"abcdef-1", "if_none_match":"*"
            }),
        )?;
        assert_eq!(active_phase(&e, d)?, Some(StatusPhase::Readback));
        e.operation = Some(Uuid::new_v4());
        assert!(active_phase(&e, d).is_err());
        e.operation = Some(id);
        emit("commit-intent", json!({}))?;
        assert_eq!(active_phase(&e, d)?, None);
        let verify = tmp();
        let audit = SupervisorPlan {
            staged_etag: Some("abcdef-1".into()),
            replace_archive: None,
            ..plan
        };
        audit.prepare_verify(verify.path())?;
        assert_eq!(active_phase(&e, verify.path())?, None);
        Ok(())
    }

    pub(super) fn idle_plan(t: i64) -> Plan {
        Plan {
            observed_ratio: None,
            measurements: Default::default(),
            id: 1,
            at: t,
            p10: t,
            eta: t,
            p90: t,
            previous: None,
            target: 0,
            proven: 0,
            trial: 0,
            assumed_release: t,
            slots: 0,
            free: 0,
            disk_capacity: None,
            floor: 0,
            growth: 0,
            epochs: vec![],
            bottleneck: "idle".into(),
            conditional: false,
        }
    }

    pub(super) fn controller(root: &Path, node: &str) -> Result<State> {
        State::open(
            &root.join("state"),
            Some(state::Campaign::new(
                node.into(),
                201,
                300,
                root.join("artifacts"),
            )?),
            true,
        )
    }

    #[test]
    fn accepted_idle_cut_is_covered_once_even_after_a_restart() -> Result<()> {
        let root = tmp();
        let dir = root.path().join("state");
        let db = controller(root.path(), "test")?;
        let t = state::now();
        let plan = idle_plan(t);
        db.conn.execute(
            "INSERT INTO plans(at,data) VALUES(?,?)",
            params![t, serde_json::to_string(&plan)?],
        )?;
        let mut rows = (201..=300)
            .map(|epoch| Observation {
                destination: dest(),
                status: None,
                pair: Pair {
                    epoch,
                    archive: None,
                    checksum: None,
                },
            })
            .collect::<Vec<_>>();
        state::put(&db.conn, "inventory_at", &t)?;
        state::put(&db.conn, "inventory", &&rows[..99])?;
        assert!(report(&db, &dest(), true).is_err());
        assert_eq!(state::get::<i64>(&db.conn, "status_inventory_at")?, None);
        state::put(&db.conn, "inventory", &rows)?;
        report(&db, &dest(), true)?;
        let count: i64 = db.conn.query_row(
            "SELECT json_array_length(data,'$.audit') FROM evidence WHERE kind='status_inventory'",
            [],
            |r| r.get(0),
        )?;
        assert_eq!(count, 100);
        drop(db);
        let db = State::open(&dir, None, true)?;
        assert!(report(&db, &dest(), true).is_err());
        report(&db, &dest(), false)?;
        state::put(&db.conn, "status_inventory_at", &(t - 1800))?;
        rows[26].status = Some(object(status().encode()?));
        state::put(&db.conn, "inventory", &rows)?;
        assert!(report(&db, &dest(), true).is_err());
        let errors = state::get::<BTreeMap<u64, String>>(&db.conn, "status_failures")?.unwrap();
        assert_eq!(errors.keys().copied().collect::<Vec<_>>(), vec![227]);
        assert!(report(&db, &dest(), false).is_err());
        assert!(!db.dir.join("status").exists());
        Ok(())
    }

    // No credential or controller lock needed. Exercise workspace and drain
    // checks on a single read-only cut, without ever creating a status intent.
    #[test]
    #[ignore = "requires an active local diagnostic and its private state directory"]
    fn live_diagnostic_status_inputs() -> Result<()> {
        let path = std::env::var_os("GS_DIAGNOSTIC_STATE").context("missing state path")?;
        let db = State::open(Path::new(&path), None, false)?;
        db.conn.execute_batch("PRAGMA query_only=ON; BEGIN")?;
        let plan = planner::latest(&db.conn)?.context("missing plan")?;
        let mut count = 0;
        for e in db.epochs()?.into_iter().filter(planner::diagnostic_replay) {
            let id = e.operation.unwrap();
            let order: Order = serde_json::from_str(&db.conn.query_row::<String, _, _>(
                "SELECT spec FROM effects WHERE epoch=? AND id=? AND result IS NULL",
                params![e.epoch, id.to_string()],
                |r| r.get(0),
            )?)?;
            let owner = e.owner.as_ref().context("missing owner")?;
            ensure!(crate::executor::is_live(owner), "guardian exited");
            let now = state::now();
            let row = plan
                .epochs
                .iter()
                .find(|r| r.epoch == e.epoch)
                .context("missing row")?;
            ensure!(
                diagnostic_forecast(&e, plan.at, row),
                "missing diagnostic budget for {}",
                e.epoch
            );
            ensure!(
                active_phase(&e, &order.dir)? == Some(StatusPhase::Replay),
                "stale diagnostic {}",
                e.epoch
            );
            let (size, pin) = storage_output(&db, &e, &order)?.context("missing measurement")?;
            let status = EpochStatus::measured(
                e.epoch,
                size,
                timestamp(owner.observed)?,
                timestamp(now)?,
                timestamp(row.eta)?,
                StatusPhase::Replay,
            )?;
            status.validate(e.epoch, false)?;
            if let Some(old) = prior(&e)? {
                old.validated()?;
                if old.owner != owner.iid {
                    predecessor(&db, &e, &old)?;
                }
            }
            ensure!(
                pin.context("missing diagnostic identity")?["diagnostic"]["operation"] == json!(id),
                "wrong status pin"
            );
            eprintln!(
                "epoch {} measured {} bytes, planned through {}",
                e.epoch, size, row.eta
            );
            count += 1;
        }
        ensure!(count > 0, "no current diagnostics");
        Ok(())
    }

    #[test]
    fn only_current_diagnostic_generation_can_use_a_full_repair_forecast() -> Result<()> {
        let root = tmp();
        let db = controller(root.path(), "test")?;
        let now = state::now();
        let mut e = db.epoch(253)?;
        let (id, owner) = closed_effect(&db, &e)?;
        e.phase = Phase::Repair;
        e.operation = Some(id);
        e.owner = Some(owner);
        e.since = now - 100;
        e.sample.at = now;
        e.sample.slot = Some(e.epoch * planner::SLOTS + 99);
        e.sample.target = Some((e.epoch + 1) * planner::SLOTS - 1);
        assert!(!live_diagnostic(&e, now));
        e.sample.diagnostic_progress_at = Some(now);
        assert!(live_diagnostic(&e, now));
        assert!(!live_diagnostic(&e, now + state::Sample::FRESH_SECS + 1));
        let mut later = e.sample.clone();
        later.at = now + state::Sample::FRESH_SECS + 1;
        assert!(!diagnostic_advance(&e, &later, later.at));
        later.slot = Some(e.sample.slot.unwrap() + 1);
        later.diagnostic_progress_at = Some(later.at);
        assert!(diagnostic_advance(&e, &later, later.at));
        later.slot = Some(e.sample.slot.unwrap() - 1);
        assert!(!diagnostic_advance(&e, &later, later.at));
        later.slot = e.sample.slot;
        later.target = Some(0);
        assert!(!diagnostic_advance(&e, &later, later.at));
        for i in 0..7 {
            let mut wrong = e.clone();
            match i {
                0 => wrong.operation = None,
                1 => wrong.held = true,
                2 => wrong.imported = true,
                3 => wrong.owner.as_mut().unwrap().remote = true,
                4 => wrong.sample.diagnostic_progress_at = Some(e.since - 1),
                5 => wrong.sample.target = Some(0),
                _ => wrong.owner = None,
            }
            assert!(!live_diagnostic(&wrong, now));
        }
        let limits = planner::Limits::default();
        let host = planner::Host {
            free: 3_000_000_000_000,
            disk_capacity: None,
            ram: 1 << 40,
            cores: (0..64).collect(),
            map_limit: limits.vm_maps,
            boot: e.owner.as_ref().unwrap().boot.clone(),
        };
        let campaign = state::Campaign::new(
            db.config.node.clone(),
            e.epoch,
            e.epoch,
            db.config.root.clone(),
        )?;
        let plan = planner::forecast(
            &campaign,
            std::slice::from_ref(&e),
            &limits,
            &host,
            &[],
            false,
            now,
        )?;
        let row = &plan.epochs[0];
        assert!(diagnostic_forecast(&e, now, row));
        assert!(!diagnostic_forecast(&e, e.since - 1, row));
        for phase in [Phase::Repair, Phase::Generate, Phase::Commit] {
            let mut incomplete = row.clone();
            incomplete.stages.retain(|s| s.phase != phase);
            assert!(!diagnostic_forecast(&e, now, &incomplete));
        }
        Ok(())
    }

    #[test]
    fn first_file_can_appear_during_diagnostic_status_revalidation() {
        let empty = Some(json!({"diagnostic":{"operation":"a","child":11,"ticks":4,"file":null}}));
        let first =
            Some(json!({"diagnostic":{"operation":"a","child":11,"ticks":4,"file":{"inode":5}}}));
        assert!(matches_measurement(&empty, &first, 0));
        assert!(!matches_measurement(&empty, &first, 1));
        assert!(!matches_measurement(&first, &empty, 0));
        for field in ["operation", "child", "ticks"] {
            let mut changed = first.clone();
            changed.as_mut().unwrap()["diagnostic"][field] = json!(999);
            assert!(!matches_measurement(&empty, &changed, 0));
        }
        let mut changed = first.clone();
        changed.as_mut().unwrap()["diagnostic"]["file"]["inode"] = json!(7);
        assert!(!matches_measurement(&first, &changed, 0));
        assert!(!matches_measurement(&None, &Some(json!({"inode":7})), 0));
    }

    #[test]
    fn diagnostic_size_is_measured_and_pinned_apart_from_production() -> Result<()> {
        let root = tmp();
        let db = controller(root.path(), "test")?;
        let mut e = published(&db)?;
        let original = e.status.clone().unwrap()["file"].clone();
        let sample = prior(&e)?.unwrap().validated()?;
        let sampled = DateTime::parse_from_rfc3339(&sample.sampled_at_utc)?.timestamp();
        state::put(&db.conn, "status_inventory_at", &sampled)?;
        assert!(!missed_diagnostic_cut(&db.conn, &sample)?);
        state::put(&db.conn, "status_inventory_at", &(sampled + 1))?;
        assert!(missed_diagnostic_cut(&db.conn, &sample)?);
        let mut order = replay_order(&db, &e);
        order.plan.root = root.path().join("copy");
        state::private(&order.plan.cache_path())?;
        state::private(&order.plan.output_dir())?;
        e.operation = Some(order.id);
        e.phase = Phase::Repair;
        let measure = |e: &Epoch| sample_cohort(&db, e, order.id, &order, 123)?.context("sample");
        assert_eq!(measure(&e)?, (0, None));
        let jet = order.plan.archive_path();
        fs::write(&jet, b"abc")?;
        let (bytes, pin) = measure(&e)?;
        assert_eq!(bytes, 3);
        let mut record = json!({"operation_id":order.id,"origin_attempt":e.attempt,
            "payload":{"jet_size_bytes":bytes},"file":{"diagnostic":{"operation":order.id,"file":pin}}});
        separate_diagnostic_pin(&e, &mut record);
        assert_eq!(record["file"], original);
        assert_eq!(record["diagnostic"]["file"]["artifact"], json!(order.id));
        e.status = Some(record);
        fs::write(&jet, b"x")?;
        assert!(measure(&e).is_err());
        fs::write(&jet, b"abcd")?;
        assert_eq!(measure(&e)?.0, 4);
        fs::rename(&jet, jet.with_extension("old"))?;
        assert!(measure(&e).is_err());
        fs::write(&jet, b"abcd")?;
        assert!(measure(&e).is_err());
        Ok(())
    }

    #[test]
    fn diagnostic_predecessor_handoff_requires_its_own_terminal_evidence() -> Result<()> {
        let (_root, db, mut e, ticket, old, order, result) = diagnostic::closed_status_fixture()?;
        e = published_for(&db, e, order.id, result.owner)?;
        let pin = json!({"operation":order.id,"original":old.id,"ticket":ticket});
        assert!(export_predecessor(&db, &e).is_err());
        let record = e.status.as_mut().unwrap();
        record["diagnostic"] = pin;
        record["producer_clock"] = json!(false);
        record["file"] = Value::Null;
        db.save(&mut e, "diagnostic_status")?;
        let proof = export_predecessor(&db, &e)?;
        assert!(!order.dir.join("drain.json").exists());
        assert_eq!(
            proof["drain"]["diagnostic_drain_sha256"],
            state::sha(fs::read(order.dir.join("diagnostic-drain.json"))?)
        );
        let other = tmp();
        let target = controller(other.path(), "target")?;
        let mut received = target.epoch(e.epoch)?;
        received.status = e.status.clone();
        import_predecessor(&target, &mut received, &proof)?;
        target.save(&mut received, "transfer")?;
        assert_eq!(export_predecessor(&target, &received)?, proof);
        e.status.as_mut().unwrap()["diagnostic"]["ticket"] = json!("other");
        db.save(&mut e, "changed_ticket")?;
        assert!(export_predecessor(&db, &e).is_err());
        Ok(())
    }

    #[test]
    fn promoted_diagnostic_handoff_binds_the_drain_archive_order_and_fresh_clock() -> Result<()> {
        let (_root, db, mut e, ticket, old, diagnostic, result) =
            diagnostic::closed_status_fixture()?;
        let n = e.epoch;
        let mut owner = result.owner;
        e = published_for(&db, e, diagnostic.id, owner.clone())?;
        let last = e.status.as_mut().unwrap();
        last["diagnostic"] = json!({"operation":diagnostic.id,"original":old.id,"ticket":ticket});
        last["producer_clock"] = json!(false);
        last["file"] = Value::Null;
        let previous = prior(&e)?.unwrap();
        let drain = state::sha(fs::read(diagnostic.dir.join("diagnostic-drain.json"))?);

        // Build the four linked promotion receipts over a real tiny ledger.
        let save = |kind: &str, value: Value| -> Result<String> {
            let sha = state::evidence(&db.conn, n, kind, &value)?;
            state::put(&db.conn, &format!("{kind}:{n}"), &sha)?;
            state::event(&db.conn, Some(n), kind, &sha)?;
            Ok(sha)
        };
        let candidate = save(
            "diagnostic_candidate",
            json!({
                "epoch":n, "attempt":e.attempt, "failed":old.id, "artifacts":e.artifacts,
                "ticket":ticket, "operation":diagnostic.id, "spec":diagnostic.digest()?, "drain":drain
            }),
        )?;
        crate::replay::tests::committed(&diagnostic.plan);
        let mut archive = diagnostic.plan.finish()?;
        let receipt = fs::read(&archive.receipt.path)?;
        archive.receipt.path = diagnostic.dir.join("archive-batch.json");
        state::publish(&archive.receipt.path, &receipt)?;
        let ledger =
            crate::storage::local::disposable::Scratch::capture(&diagnostic.plan.output_dir())?;
        let checked = save(
            "diagnostic_verified",
            json!({
                "candidate":candidate,"failed_drain":state::sha("failed"),"request":state::sha("ticket"),
                "node":diagnostic.plan.node.sha256,"worker":diagnostic.plan.worker.sha256,
                "ledger":ledger,"source":archive
            }),
        )?;
        e.attempt += 1;
        e.artifacts = (0..3).map(|_| Uuid::new_v4()).collect();
        save(
            "diagnostic_transfer",
            json!({"checked":checked,"attempt":e.attempt,"artifacts":e.artifacts}),
        )?;
        let folder = |i: usize| {
            db.config
                .root
                .join(format!("epoch-{n}"))
                .join(e.artifacts[i].to_string())
        };
        let mut delivery = old;
        delivery.plan = delivery
            .plan
            .with_storage(folder(0), folder(1), folder(2))?;
        fs::rename(diagnostic.plan.output_dir(), delivery.plan.output_dir())?;
        archive.path = delivery.plan.archive_path();
        save("diagnostic_adopted", json!(archive))?;
        state::put(&db.conn, &format!("archive:{n}"), &archive)?;
        let cleanup = format!("cleanup:{n}:{}", e.attempt);
        state::put(&db.conn, &cleanup, &drain)?;

        let now = state::now();
        let id = Uuid::new_v4();
        let d = dir(&db, id);
        state::private(&d)?;
        let reader = journal::commit(&d, "reader.json", b"{}")?;
        delivery.plan.reader = Some(crate::replay::Bound {
            path: reader.path.clone(),
            sha256: reader.sha256.clone(),
        });
        let plan = SupervisorPlan {
            epoch: n,
            operation_id: id.to_string(),
            generation: db.generation.try_into()?,
            attempt_id: format!("{n}-{}", e.attempt),
            destination: dest(),
            archive_sha256: archive.sha256.clone(),
            archive_length: archive.bytes,
            staged_etag: None,
            replace_archive: None,
            uploader_sha256: reader.sha256.clone(),
            delivery: Delivery {
                epoch: n,
                directory: delivery.plan.output_dir(),
                receipt_directory: d.join("receipts"),
                reader_plan: reader.clone(),
                part_size_mib: 64,
                concurrency: 8,
            },
        };
        let args = plan.prepare(&d)?;
        journal::commit(
            &d,
            "started.json",
            &serde_json::to_vec(&json!({
                "event":"started","plan_sha256":args.last().unwrap(),"at_unix_millis":42,"detail":{"pid":42}
            }))?,
        )?;
        delivery.id = id;
        delivery.attempt = e.attempt;
        delivery.dir = db.dir.join("ops").join(id.to_string());
        delivery.action = Action::Deliver {
            plan: Box::new(plan),
            publisher: reader,
            verify: false,
        };
        db.conn.execute(
            "INSERT INTO effects VALUES(?,?,?,?,'local_checks',?,NULL)",
            params![
                id.to_string(),
                n,
                db.generation,
                delivery.issued,
                serde_json::to_string(&delivery)?
            ],
        )?;
        owner.phase = Phase::LocalChecks.name().into();
        owner.iid = id.simple().to_string();
        owner.observed = now;
        e.owner = Some(owner.clone());
        e.operation = Some(id);
        e.archive_bytes = archive.bytes;
        e.phase = Phase::LocalChecks;
        let mut model = idle_plan(now);
        model.epochs.push(planner::Forecast {
            epoch: n,
            lane: 1,
            host: owner.host,
            start: now,
            eta: now + 300,
            phase_eta: now + 200,
            plan_only: false,
            reserve: 0,
            pct: 5.,
            epoch_pct: 5.,
            assumption: String::new(),
            stages: vec![],
        });
        let sample = EpochStatus::measured(
            n,
            archive.bytes,
            timestamp(now)?,
            timestamp(now)?,
            timestamp(now + 300)?,
            StatusPhase::Verification,
        )?;
        let (_, file) = sample_output(&db, &e, e.artifacts[2], &delivery.plan.output_dir())?;
        let event = state::evidence(
            &db.conn,
            n,
            "status_event",
            &json!({
                "epoch":n,"campaign":db.config.id,"owner":e.owner,"operation":id,"attempt":e.attempt,
                "origin":owner.iid,"phase":e.phase,"file":file,"sample":sample,"landing":null
            }),
        )?;
        let handoff = state::evidence(
            &db.conn,
            n,
            "status_handoff",
            &json!({
                "predecessor":predecessor(&db,&e,&previous)?,"completed":null,"next":event
            }),
        )?;
        let mut p = Pending {
            op: StatusOperation {
                epoch: n,
                owner: owner.iid.clone(),
                origin: owner.iid,
                generation: status_generation(&db, n)?,
                operation_id: Uuid::new_v4().to_string(),
                evidence_sha256: event,
                model_sha256: state::evidence(&db.conn, n, "status_model", &model.epochs[0])?,
                plan_sha256: state::sha(serde_json::to_vec(&model)?),
                handoff_sha256: Some(handoff),
            },
            attempt: e.attempt,
            operation_id: id,
            origin_started: now,
            producer_clock: false,
            sample: Some(sample),
            previous: Some(previous),
            repair: None,
            landing: None,
        };
        let retry = |p: &Pending, b| retry_evidence(&db, &e, p, &file, &model, b, now);
        retry(&p, true)?;
        assert!(retry(&p, false).is_err());
        p.producer_clock = true;
        assert!(retry(&p, true).is_err());
        p.producer_clock = false;
        p.origin_started -= 1;
        assert!(retry(&p, true).is_err());
        p.origin_started += 1;
        let handoff = p.op.handoff_sha256.take();
        assert!(retry(&p, true).is_err());
        p.op.handoff_sha256 = handoff;
        p.op.generation += 1;
        assert!(retry(&p, true).is_err());
        p.op.generation -= 1;
        journal::commit(&d, "commit-intent.json", b"{}")?;
        assert!(retry(&p, true).is_err());
        // Repricing a refused sample still requires the same custody chain.
        check_promoted_handoff(&db, &e, &p, &file)?;
        state::put(&db.conn, &cleanup, &state::sha("other"))?;
        assert!(check_promoted_handoff(&db, &e, &p, &file).is_err());
        state::put(&db.conn, &cleanup, &drain)?;
        let last = e.status.as_mut().unwrap();
        last["diagnostic"]["ticket"] = json!("other");
        assert!(check_promoted_handoff(&db, &e, &p, &file).is_err());
        Ok(())
    }

    fn replay_order(db: &State, e: &Epoch) -> Order {
        let root = tmp();
        let plan = crate::replay::tests::single_epoch(root.path(), e.epoch)
            .expand(e.epoch, e.epoch)
            .unwrap()
            .pop()
            .unwrap();
        let id = Uuid::new_v4();
        Order {
            id,
            system_scope: None,
            host_ram_floor: None,
            generation: db.generation,
            attempt: e.attempt,
            plan,
            action: crate::executor::Action::Replay,
            node: db.config.node.clone(),
            boot: Uuid::new_v4().to_string(),
            dir: db.dir.join("ops").join(id.to_string()),
            issued: state::now(),
            cpus: vec![0],
            memory: 10,
            runtime: 1,
            disk_floor: 1,
            budget: 10,
            image: state::sha("fixture"),
            trace_sender: None,
        }
    }

    #[test]
    fn staged_jet_is_measured_and_stays_pinned_across_publication() -> Result<()> {
        let root = tmp();
        let db = controller(root.path(), "test")?;
        let mut e = db.epoch(253)?;
        e.attempt = 1;
        e.phase = Phase::Generate;
        e.sample.jet_bytes = Some(9999);
        let mut order = replay_order(&db, &e);
        order.plan.private_tail = Some(254);
        let store = Store::open(&db.conn, "test", &db.config.root, db.generation.try_into()?)?;
        for kind in [Kind::Snapshot, Kind::Cache, Kind::Archive] {
            let id = store.allocate_epoch(e.epoch, kind, "e253-a1")?;
            store.begin(id)?;
            e.artifacts.push(id);
        }
        let id = e.artifacts[2];
        order.plan.storage = Some(crate::replay::StorageDirs {
            snapshot: store.path(e.artifacts[0])?,
            cache: store.path(e.artifacts[1])?,
            output: store.path(id)?,
        });
        let measure =
            |e: &Epoch| sample_replay(&db, &store, e, id, &order, 123)?.context("unstable sample");
        assert_eq!(measure(&e)?, (0, None));
        let run = order
            .plan
            .cohort_root()?
            .join(format!("run-123-{}000000000", order.issued));
        let archives = run.join("archives");
        state::private(&archives)?;
        journal::commit(
            &run,
            "cohort-state.json",
            &serde_json::to_vec(&json!({
                "schema":"jetstreamer-root-cohort-run-v1", "status":"running-private",
                "start_epoch":253, "end_epoch":254, "manifest_fingerprint":order.plan.manifest_fingerprint
            }))?,
        )?;
        fs::write(archives.join("epoch-254.jet"), b"private tail")?;
        assert_eq!(measure(&e)?, (0, None));
        let jet = archives.join("epoch-253.jet");
        fs::write(&jet, b"one")?;
        let (bytes, pin) = measure(&e)?;
        assert_eq!(bytes, 3);
        assert_eq!(pin.as_ref().unwrap()["artifact"], json!(id));
        e.status = Some(json!({"origin_attempt":1,"file":pin,"payload":{"jet_size_bytes":bytes}}));
        fs::write(&jet, b"x")?;
        assert!(measure(&e).is_err());
        fs::write(&jet, b"one two")?;
        assert_eq!(measure(&e)?, (7, pin.clone()));
        let mut other = e.clone();
        other.attempt += 1;
        assert!(measure(&other).is_err());
        other = e.clone();
        other.artifacts[1] = store.allocate_epoch(e.epoch, Kind::Cache, "e253-a1")?;
        store.begin(other.artifacts[1])?;
        assert!(measure(&other).is_err());
        let alias = archives.join("alias");
        fs::hard_link(&jet, &alias)?;
        assert!(measure(&e).is_err());
        fs::remove_file(alias)?;
        let final_path = order.plan.archive_path();
        fs::write(&final_path, b"conflict")?;
        let mut unpinned = e.clone();
        unpinned.status = None;
        assert!(measure(&unpinned).is_err());
        fs::remove_file(&final_path)?;
        fs::rename(&jet, &final_path)?;
        assert_eq!(measure(&e)?, (7, pin));
        fs::remove_dir_all(&run)?;
        assert_eq!(measure(&e)?.0, 7);
        let mut delivery = e.clone();
        delivery.phase = Phase::LocalChecks;
        assert!(sample_output(&db, &delivery, id, &order.plan.output_dir()).is_err());
        state::private(&archives)?;
        fs::rename(&final_path, &jet)?;
        fs::write(&final_path, b"one two")?;
        assert!(measure(&e).is_err());
        Ok(())
    }

    pub(super) fn closed_effect(db: &State, e: &Epoch) -> Result<(Uuid, Owner)> {
        use crate::executor::ResultFile;
        let order = replay_order(db, e);
        let id = order.id;
        let owner = Owner {
            host: order.node.clone(),
            boot: order.boot.clone(),
            iid: id.simple().to_string(),
            unit: "test.scope".into(),
            pid: 100,
            ticks: 2,
            cgroup: "test".into(),
            exe: "fixture".into(),
            ram: 10,
            cpus: "0".into(),
            phase: Phase::Warmup.name().into(),
            observed: order.issued,
            matched: true,
            remote: false,
        };
        let result = serde_json::to_string(&ResultFile {
            id,
            owner: owner.clone(),
            spec_sha256: order.digest()?,
            exit: Some(0),
            safe: true,
            result: Value::Null,
            replay_failure: None,
            bootstrap_parts: None,
            error: None,
            observed: order.issued,
        })?;
        let drain = json!({"id":id, "epoch":e.epoch, "owner":owner, "exit":0,
            "physically_drained":true, "result_sha256":state::sha(&result)});
        state::private(&order.dir)?;
        state::publish(&order.dir.join("result.json"), result.as_bytes())?;
        state::publish(&order.dir.join("drain.json"), &serde_json::to_vec(&drain)?)?;
        state::evidence(&db.conn, e.epoch, "drain", &drain)?;
        db.conn.execute(
            "INSERT INTO effects VALUES(?,?,?,?,'warmup',?,?)",
            params![
                id.to_string(),
                e.epoch,
                db.generation,
                order.issued,
                serde_json::to_string(&order)?,
                result
            ],
        )?;
        Ok((id, owner))
    }

    pub(super) fn published(db: &State) -> Result<Epoch> {
        let mut e = db.epoch(253)?;
        e.attempt = 3;
        managed_replay_status(db, e)
    }

    pub(crate) fn managed_replay_status(db: &State, e: Epoch) -> Result<Epoch> {
        let (id, owner) = closed_effect(db, &e)?;
        published_for(db, e, id, owner)
    }

    impl OwnedStatus {
        pub(crate) fn publish_for_test(
            db: &State,
            e: Epoch,
            id: Uuid,
            owner: Owner,
        ) -> Result<Epoch> {
            published_for(db, e, id, owner)
        }
    }

    pub(super) fn published_for(db: &State, mut e: Epoch, id: Uuid, owner: Owner) -> Result<Epoch> {
        let sample = EpochStatus::measured(
            e.epoch,
            15,
            timestamp(owner.observed)?,
            timestamp(owner.observed)?,
            timestamp(owner.observed + 3600)?,
            StatusPhase::Replay,
        )?;
        let obj = object(sample.encode()?);
        let op = StatusOperation {
            epoch: e.epoch,
            generation: db.generation.try_into()?,
            operation_id: Uuid::new_v4().to_string(),
            owner: owner.iid.clone(),
            origin: owner.iid.clone(),
            evidence_sha256: state::sha("evidence"),
            model_sha256: state::sha("model"),
            plan_sha256: state::sha("plan"),
            handoff_sha256: None,
        };
        let log = db.dir.join("status").join(&op.operation_id);
        state::private(&log)?;
        let intent = journal::commit(
            &log,
            "intent.json",
            &serde_json::to_vec(&json!({
                "schema":"generation-supervisor-status-intent-v1",
                "operation":op, "key":status_key(e.epoch)?
            }))?,
        )?;
        journal::commit(&log, "request.json", &serde_json::to_vec(&intent)?)?;
        let data = json!({"schema":"generation-supervisor-status-publication-v1",
            "epoch":e.epoch, "key":status_key(e.epoch)?, "owner":owner.iid, "intent":intent,
            "operation":op, "object":obj, "bucket":BUCKET, "destination":dest(),
            "readback_sha256":digest(&obj.bytes), "authenticated_readback":true});
        let receipt = journal::commit(&log, "result.json", &serde_json::to_vec(&data)?)?;
        state::evidence(&db.conn, e.epoch, "status_result", &receipt)?;
        e.status = Some(json!({
            "owned":OwnedStatus {epoch:e.epoch, owner:owner.iid.clone(), object:obj.clone(), receipt},
            "operation_id":id, "owner_iid":owner.iid, "origin_iid":owner.iid,
            "origin_attempt":e.attempt, "origin_started":owner.observed, "producer_clock":true,
            "payload":sample, "sampled_at_utc":sample.sampled_at_utc,
            "sha256":digest(&obj.bytes), "etag":obj.etag, "file":{"dev":1, "inode":2}
        }));
        db.save(&mut e, "fixture")?;
        Ok(e)
    }

    #[test]
    fn during_input_hash_only_the_live_delivery_can_reconcile_its_request() -> Result<()> {
        let root = tmp();
        let db = controller(root.path(), "source")?;
        let mut e = db.epoch(253)?;
        e.attempt = 1;
        let (_, mut owner) = closed_effect(&db, &e)?;
        owner.phase = Phase::LocalChecks.name().into();
        let id = Uuid::new_v4();
        owner.iid = id.simple().to_string();
        let now = state::now();
        e.owner = Some(owner.clone());
        e.operation = Some(id);
        e.phase = Phase::Upload;
        e.archive_bytes = 123;
        let file = Some(json!({"artifact":Uuid::new_v4(),"dev":1,"inode":42}));
        let sample = EpochStatus::measured(
            e.epoch,
            e.archive_bytes,
            timestamp(now)?,
            timestamp(now)?,
            timestamp(now + 300)?,
            StatusPhase::Upload,
        )?;
        let pending = Pending {
            op: StatusOperation {
                epoch: e.epoch,
                owner: owner.iid.clone(),
                origin: owner.iid,
                generation: status_generation(&db, e.epoch)?,
                operation_id: Uuid::new_v4().to_string(),
                evidence_sha256: state::sha("event"),
                model_sha256: state::sha("model"),
                plan_sha256: state::sha("plan"),
                handoff_sha256: None,
            },
            attempt: 1,
            operation_id: id,
            origin_started: now,
            producer_clock: false,
            sample: Some(sample),
            previous: None,
            repair: None,
            landing: None,
        };
        let measured = (e.archive_bytes, file.clone());
        pending.check_delivery(&db, &e, &file, &measured)?;
        for mutate in [
            (|p: &mut Pending| p.op.generation += 1) as fn(&mut Pending),
            |p| p.op.owner = Uuid::new_v4().simple().to_string(),
            |p| p.operation_id = Uuid::new_v4(),
            |p| p.attempt += 1,
            |p| p.op.epoch += 1,
            |p| p.landing = Some("landing.json".into()),
            |p| p.sample.as_mut().unwrap().phase = StatusPhase::Replay,
            |p| p.sample.as_mut().unwrap().jet_size_bytes += 1,
            |p| p.sample = None,
        ] {
            let mut bad: Pending = serde_json::from_value(json!(pending))?;
            mutate(&mut bad);
            assert!(bad.check_delivery(&db, &e, &file, &measured).is_err());
        }
        for changed in [
            (124, file.clone()),
            (123, None),
            (123, Some(json!({"inode":43}))),
        ] {
            assert!(pending.check_delivery(&db, &e, &file, &changed).is_err());
        }
        Ok(())
    }

    #[test]
    fn retry_rejects_a_stale_plan_changed_origin_or_replaced_worker() -> Result<()> {
        let root = tmp();
        let db = controller(root.path(), "source")?;
        let mut e = published(&db)?;
        state::put(&db.conn, "pause", &false)?;
        let old = prior(&e)?.unwrap();
        let receipt: Value = serde_json::from_slice(&old.receipt.read()?)?;
        let mut op: StatusOperation = serde_json::from_value(receipt["operation"].clone())?;
        let last = e.status.as_ref().unwrap();
        let id: Uuid = serde_json::from_value(last["operation_id"].clone())?;
        let owner: Owner = serde_json::from_value(
            serde_json::from_str::<Value>(&db.conn.query_row::<String, _, _>(
                "SELECT result FROM effects WHERE id=?",
                [id.to_string()],
                |row| row.get(0),
            )?)?["owner"]
                .clone(),
        )?;
        e.owner = Some(owner.clone());
        e.operation = Some(id);
        e.phase = Phase::Generate;
        let sampled = state::now();
        let mut plan = idle_plan(sampled);
        plan.epochs.push(planner::Forecast {
            epoch: e.epoch,
            lane: 1,
            host: owner.host,
            start: sampled,
            eta: sampled + 300,
            phase_eta: sampled + 200,
            plan_only: false,
            reserve: 0,
            pct: 5.,
            epoch_pct: 5.,
            assumption: String::new(),
            stages: vec![],
        });
        let sample = EpochStatus::measured(
            e.epoch,
            20,
            timestamp(owner.observed)?,
            timestamp(sampled)?,
            timestamp(sampled + 300)?,
            StatusPhase::Replay,
        )?;
        let file = Some(last["file"].clone());
        op.model_sha256 = state::evidence(&db.conn, e.epoch, "status_model", &plan.epochs[0])?;
        op.evidence_sha256 = state::evidence(
            &db.conn,
            e.epoch,
            "status_event",
            &json!({
                "epoch":e.epoch,"campaign":db.config.id,"owner":e.owner,"operation":id,"attempt":e.attempt,
                "origin":op.origin,"file":file,"sample":sample
            }),
        )?;
        let mut pending = Pending {
            op,
            attempt: e.attempt,
            operation_id: id,
            origin_started: owner.observed,
            producer_clock: true,
            sample: Some(sample),
            previous: Some(old),
            repair: None,
            landing: None,
        };
        let check = |epoch: &Epoch, plan: &Plan, p: &Pending, file: &Option<Value>| {
            retry_evidence(&db, epoch, p, file, plan, false, sampled)
        };
        check(&e, &plan, &pending, &file)?;
        for i in 0..9 {
            let mut changed = e.clone();
            match i {
                0 => changed.operation = Some(Uuid::new_v4()),
                1 => changed.owner.as_mut().unwrap().iid = "c".repeat(32),
                2 => changed.owner.as_mut().unwrap().ticks += 1,
                3 => changed.attempt += 1,
                4 => changed.phase = Phase::Acquire,
                5 => changed.held = true,
                6 => changed.imported = true,
                7 => changed.status.as_mut().unwrap()["origin_started"] = json!(0),
                _ => changed.status.as_mut().unwrap()["operation_id"] = Value::Null,
            }
            assert!(check(&changed, &plan, &pending, &file).is_err());
        }
        assert!(check(&e, &plan, &pending, &None).is_err());
        let mut stale = plan.clone();
        stale.at -= 1801;
        assert!(check(&e, &stale, &pending, &file).is_err());
        stale.at = sampled;
        stale.epochs[0].eta = sampled;
        assert!(check(&e, &stale, &pending, &file).is_err());
        pending.sample.as_mut().unwrap().jet_size_bytes += 1;
        assert!(check(&e, &plan, &pending, &file).is_err());
        Ok(())
    }

    #[test]
    fn repair_server_error_requires_review_of_the_original_same_owner_replacement() -> Result<()> {
        let root = tmp();
        let db = controller(root.path(), "source")?;
        let e = published(&db)?;
        let old = prior(&e)?.unwrap();
        let receipt: Value = serde_json::from_slice(&old.receipt.read()?)?;
        let mut op: StatusOperation = serde_json::from_value(receipt["operation"].clone())?;
        let request = journal::commit(&db.dir, "request.json", b"pending")?;
        let sent = state::now() - 120;
        File::open(&request.path)?
            .set_modified(std::time::UNIX_EPOCH + std::time::Duration::from_secs(sent as u64))?;
        let sampled = sent - 1;
        let refused = "conditional R2 status operation refused (500)";
        let unresolved = "repair retry no longer current";
        let record = |at: i64, reason: &str| -> Result<i64> {
            db.conn.execute(
                "INSERT INTO events(at,epoch,kind,data) VALUES(?,?,'status_blocked',?)",
                params![at, e.epoch, serde_json::to_string(reason)?],
            )?;
            Ok(db.conn.last_insert_rowid())
        };
        let first = record(sent + 1, refused)?;
        let second = record(sent + 12, unresolved)?;
        let replay = op.clone();
        op.owner = format!("repair:{}", "1".repeat(64));
        op.origin = op.owner.clone();
        let review = |db: &State, hash: &str| {
            state::put(&db.conn, "review_status_request", &(db.generation, hash))
        };
        review(&db, &request.sha256)?;
        assert!(retry_source(&db, &op, &request, false, sampled).is_err());
        drop(db);
        let db = controller(root.path(), "source")?;
        let check = || retry_source(&db, &op, &request, false, sampled);
        assert!(check().is_err());
        review(&db, &state::sha("other"))?;
        assert!(check().is_err());
        review(&db, &request.sha256)?;
        check()?;
        assert!(retry_source(&db, &replay, &request, false, sampled).is_err());
        assert!(retry_source(&db, &op, &request, false, sent + 1).is_err());
        let mut foreign = op.clone();
        foreign.handoff_sha256 = Some(state::sha("handoff"));
        assert!(retry_source(&db, &foreign, &request, false, sampled).is_err());
        foreign.handoff_sha256 = None;
        foreign.origin = replay.origin;
        assert!(retry_source(&db, &foreign, &request, false, sampled).is_err());
        for (seq, at, kind, message) in [
            (first, sent - 1, "status_blocked", refused),
            (first, sent + 32, "status_blocked", refused),
            (first, sent + 1, "status_reconciled", refused),
            (
                first,
                sent + 1,
                "status_blocked",
                "status GET refused (500)",
            ),
            (
                first,
                sent + 1,
                "status_blocked",
                "conditional R2 status operation refused (412)",
            ),
            (second, sent, "status_blocked", unresolved),
            (second, sent + 33, "status_blocked", unresolved),
            (second, sent + 12, "status_blocked", "other error"),
            (second, sent + 12, "status_reconciled", unresolved),
        ] {
            db.conn.execute_batch("SAVEPOINT refusal")?;
            db.conn.execute(
                "UPDATE events SET at=?,kind=?,data=? WHERE seq=?",
                params![at, kind, serde_json::to_string(message)?, seq],
            )?;
            assert!(check().is_err());
            db.conn
                .execute_batch("ROLLBACK TO refusal; RELEASE refusal")?;
        }
        check()?;
        drop(db);
        let db = controller(root.path(), "source")?;
        review(&db, &request.sha256)?;
        assert!(retry_source(&db, &op, &request, false, sampled).is_err());
        Ok(())
    }

    #[test]
    fn legacy_429_needs_send_time_evidence_and_exact_successor_review() -> Result<()> {
        let root = tmp();
        let db = controller(root.path(), "source")?;
        let e = published(&db)?;
        let prior = prior(&e)?.unwrap();
        let receipt: Value = serde_json::from_slice(&prior.receipt.read()?)?;
        let op: StatusOperation = serde_json::from_value(receipt["operation"].clone())?;
        let request = journal::commit(&db.dir, "request.json", b"pending")?;
        let sent = state::now() - 120;
        File::open(&request.path)?
            .set_modified(std::time::UNIX_EPOCH + std::time::Duration::from_secs(sent as u64))?;
        let sampled = sent - 2;
        let refused = "conditional R2 status operation refused (429)";
        let unresolved = "unresolved status request, recheck operation before retry";
        let block = |at: i64, message: &str| -> Result<()> {
            db.conn.execute(
                "INSERT INTO events(at,epoch,kind,data) VALUES(?,?,'status_blocked',?)",
                params![at, e.epoch, serde_json::to_string(message)?],
            )?;
            Ok(())
        };
        block(sent + 1, refused)?;
        block(sent + 23, unresolved)?;
        assert!(retry_source(&db, &op, &request, false, sampled).is_err());
        drop(db);
        let db = controller(root.path(), "source")?;
        let check = || retry_source(&db, &op, &request, false, sampled);
        assert!(check().is_err());
        for fingerprint in [state::sha("other"), request.sha256.clone()] {
            state::put(
                &db.conn,
                "review_status_request",
                &(db.generation, &fingerprint),
            )?;
            assert_eq!(check().is_ok(), fingerprint == request.sha256);
        }
        for (at, kind, message) in [
            (sent + 32, "status_blocked", refused),
            (sent + 1, "status_reconciled", refused),
            (sent + 1, "status_blocked", "archive HEAD refused (429)"),
            (
                sent + 1,
                "status_blocked",
                "conditional R2 status operation refused (503)",
            ),
        ] {
            db.conn.execute(
                "UPDATE events SET at=?, kind=?, data=? WHERE seq=(SELECT min(seq) FROM events
                 WHERE epoch=? AND kind IN ('status_blocked','status_reconciled'))",
                params![at, kind, serde_json::to_string(message)?, e.epoch],
            )?;
            assert!(check().is_err());
        }
        Ok(())
    }

    #[test]
    fn review_binds_one_uncertain_request_to_its_immediate_successor() -> Result<()> {
        let root = tmp();
        let db = controller(root.path(), "source")?;
        let e = published(&db)?;
        let prior = prior(&e)?.unwrap();
        let r: Value = serde_json::from_slice(&prior.receipt.read()?)?;
        let op: StatusOperation = serde_json::from_value(r["operation"].clone())?;
        let request = journal::commit(&db.dir, "request.json", b"one")?;
        let other = journal::commit(&db.dir, "other.json", b"two")?;
        let at = request.path.metadata()?.mtime();
        retry_source(&db, &op, &request, true, at)?;
        assert!(retry_source(&db, &op, &request, false, at).is_err());
        drop(db);
        let db = controller(root.path(), "source")?;
        assert!(retry_source(&db, &op, &request, true, at).is_err());
        state::put(
            &db.conn,
            "review_status_request",
            &(db.generation, &request.sha256),
        )?;
        assert!(retry_source(&db, &op, &request, false, at).is_err());
        let blocked =
            |message: &str| state::event(&db.conn, Some(e.epoch), "status_blocked", &message);
        blocked(&live::TransportUncertain.to_string())?;
        assert!(retry_source(&db, &op, &request, false, at).is_err());
        blocked("unresolved status request, recheck operation before retry")?;
        retry_source(&db, &op, &request, false, at)?;
        assert!(retry_source(&db, &op, &other, false, at).is_err());
        assert!(retry_source(&db, &op, &request, false, at + 1).is_err());
        db.conn.execute(
            "UPDATE events SET data='null' WHERE kind='status_blocked'",
            [],
        )?;
        assert!(retry_source(&db, &op, &request, false, at).is_err());
        drop(db);
        let db = controller(root.path(), "source")?;
        state::put(
            &db.conn,
            "review_status_request",
            &(db.generation, &request.sha256),
        )?;
        assert!(retry_source(&db, &op, &request, true, at).is_err());
        Ok(())
    }

    #[test]
    fn status_handoff_survives_two_moves_without_the_original_files() -> Result<()> {
        let source = tmp();
        drop(controller(source.path(), "source")?);
        let db = controller(source.path(), "source")?;
        let e = published(&db)?;
        let proof = export_predecessor(&db, &e)?;
        let original = prior(&e)?.unwrap();
        let mut status = e.status;
        drop(db);
        drop(source);
        assert!(original.validated().is_err());

        for node in ["relay", "target"] {
            let root = tmp();
            let db = controller(root.path(), node)?;
            let mut e = db.epoch(253)?;
            e.status = status;
            e.attempt = 3;
            let interrupted: Result<()> = db.transaction(|_| {
                import_predecessor(&db, &mut e.clone(), &proof)?;
                bail!("interrupt before ticket commit")
            });
            assert_eq!(
                interrupted.unwrap_err().to_string(),
                "interrupt before ticket commit"
            );
            assert_eq!(status_generation(&db, e.epoch)?, 1);
            db.transaction(|c| {
                import_predecessor(&db, &mut e, &proof)?;
                let once = e.clone();
                import_predecessor(&db, &mut e, &proof)?;
                assert_eq!(once, e);
                state::record(c, &mut e, "received")
            })?;
            let owned = prior(&e)?.unwrap();
            assert_eq!(owned.object, original.object);
            assert_eq!(owned.receipt.sha256, original.receipt.sha256);
            assert!(owned.receipt.path.starts_with(&db.dir));
            assert!(e.status.as_ref().unwrap()["file"].is_null());
            assert_eq!(export_predecessor(&db, &e)?, proof);
            status = e.status.clone();
            if node == "relay" {
                continue;
            }

            // Landing before the target's first live sample exercises both
            // the carried predecessor and the ordinary, local drain check.
            let (id, _) = closed_effect(&db, &e)?;
            let delivery = dir(&db, id);
            state::private(&delivery)?;
            journal::commit(&delivery, "landing.json", br#"{"delivery":{}}"#)?;
            db.conn.execute(
                "INSERT INTO landings VALUES(?,?,?,'{}')",
                params![e.epoch, id.to_string(), state::now()],
            )?;
            e.phase = Phase::Landed;
            e.landed = Some(state::now());
            db.save(&mut e, "landed")?;
            let (p, _) = candidate(&db, &e, &idle_plan(state::now()), false, None)?.unwrap();
            assert_eq!(p.previous.as_ref(), Some(&owned));
            assert!(p.op.handoff_sha256.is_some());
            assert!(p.op.generation > 2);
            drop(db);
            let db = controller(root.path(), node)?;
            assert!(p.op.generation < status_generation(&db, e.epoch)?);
            db.conn
                .execute("DELETE FROM evidence WHERE kind='status_predecessor'", [])?;
            assert!(predecessor(&db, &e, &owned).is_err());
        }
        Ok(())
    }

    #[test]
    fn status_handoff_rejects_unsettled_or_mismatched_evidence() -> Result<()> {
        let source = tmp();
        let db = controller(source.path(), "source")?;
        let mut empty = db.epoch(253)?;
        let none = export_predecessor(&db, &empty)?;
        db.transaction(|_| import_predecessor(&db, &mut empty, &none))?;
        let e = published(&db)?;
        let proof = export_predecessor(&db, &e)?;
        assert!(export_predecessor(&db, &empty).is_err());
        state::put(&db.conn, "pending_status_253", &true)?;
        assert!(export_predecessor(&db, &e).is_err());
        state::put(&db.conn, "pending_status_253", &Value::Null)?;
        state::put(&db.conn, "orphan_status:253", &digest(b"unsettled"))?;
        assert!(export_predecessor(&db, &e).is_err());
        assert!(import_predecessor(&db, &mut empty, &none).is_err());
        state::put(&db.conn, "orphan_status:253", &Value::Null)?;
        db.conn
            .execute("DELETE FROM evidence WHERE kind='drain'", [])?;
        assert!(export_predecessor(&db, &e).is_err());
        let target = tmp();
        let to = controller(target.path(), "target")?;
        assert!(
            to.transaction(|_| import_predecessor(&to, &mut empty, &proof))
                .is_err()
        );
        for key in ["attempt", "receipt", "drain_sha256", "drain"] {
            let mut bad = proof.clone();
            bad[key] = Value::Null;
            assert!(
                to.transaction(|_| import_predecessor(&to, &mut e.clone(), &bad))
                    .is_err()
            );
        }
        let mut false_drain = proof.clone();
        false_drain["drain"]["physically_drained"] = json!(false);
        false_drain["drain_sha256"] = json!(digest(&serde_json::to_vec(&false_drain["drain"])?));
        assert!(
            to.transaction(|_| import_predecessor(&to, &mut e.clone(), &false_drain))
                .is_err()
        );
        for key in [
            "operation_id",
            "owner_iid",
            "origin_attempt",
            "etag",
            "sha256",
        ] {
            let mut wrong = e.clone();
            wrong.status.as_mut().unwrap()[key] = json!(Uuid::new_v4());
            assert!(
                to.transaction(|_| import_predecessor(&to, &mut wrong, &proof))
                    .is_err()
            );
        }
        assert!(!to.dir.join("status-predecessors").exists());
        Ok(())
    }

    #[test]
    fn checkpoint_barrier_recovery_is_operation_exact() -> Result<()> {
        let d = tmp();
        let id = Uuid::new_v4();
        super::super::journal::commit(d.path(), "status-pending", id.as_bytes())?;
        assert!(clear_barrier(d.path(), Uuid::new_v4()).is_err());
        assert!(d.path().join("status-pending").exists());
        clear_barrier(d.path(), id)?;
        clear_barrier(d.path(), id)?;
        assert!(!d.path().join("status-pending").exists());
        Ok(())
    }
}
