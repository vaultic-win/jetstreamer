//! Parent foreground adapter. No timer or background inventory: use the
//! already accepted cut, or target an affected epoch on a handoff event.
use super::journal::{existing, private_dir};
use super::*;
use crate::{
    planner::{self, Plan},
    state::{self, Epoch, Owner, Phase, State},
};
use anyhow::bail;
use chrono::{DateTime, Utc};
use rusqlite::params;
use serde_json::{Value, json};
use std::{collections::BTreeMap, fs};
use uuid::Uuid;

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
            p.staged_etag.is_none()
                && i == json!({
                    "key":archive_key(e.epoch)?, "length":p.archive_length, "sha256":p.archive_sha256,
                    "part_size":p.delivery.part_size_mib << 20
                }),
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
                && complete["if_none_match"] == "*",
            "different staged archive"
        );
    }
    Ok(Some(StatusPhase::Readback))
}

fn active_phase(e: &Epoch, directory: &Path) -> Result<Option<StatusPhase>> {
    Ok(Some(match e.phase {
        Phase::Warmup | Phase::Generate => StatusPhase::Replay,
        Phase::Preflight | Phase::Acquire => StatusPhase::Verification,
        Phase::LocalChecks | Phase::Upload | Phase::Readback | Phase::Playback | Phase::Commit => {
            // The first potentially multi-hour phase inside sync is local
            // verification. Do not infer transfer from its process name.
            return delivery_phase(e, directory);
        }
        _ => return Ok(None),
    }))
}

fn storage_output(db: &State, e: &Epoch) -> Result<(u64, Option<Value>)> {
    let id = e
        .artifacts
        .get(2)
        .context("missing private output registration")?;
    let raw: String = db.conn.query_row(
        "SELECT data FROM storage_artifacts WHERE id=?1 AND node=?2",
        params![id.to_string(), db.config.node],
        |r| r.get(0),
    )?;
    let record: Value = serde_json::from_str(&raw)?;
    let store = crate::storage::Store::open(
        &db.conn,
        &db.config.node,
        &db.config.root,
        db.generation.try_into()?,
    )?;
    let dir = store.path(*id)?;
    private_dir(&dir)?;
    let m = dir.symlink_metadata()?;
    ensure!(
        record["kind"] == "Archive"
            && record["id"] == json!(id)
            && record["epoch"] == e.epoch
            && record["creator"] == format!("e{}-a{}", e.epoch, e.attempt)
            && record["dir"]["dev"] == m.dev()
            && record["dir"]["inode"] == m.ino()
            && matches!(
                record["phase"].as_str(),
                Some("Writing" | "Retained" | "Restored" | "Cleared")
            ),
        "unavailable or replaced managed output"
    );
    let path = dir.join(archive_key(e.epoch)?);
    let prior = e
        .status
        .as_ref()
        .filter(|v| v["origin_attempt"] == e.attempt)
        .map(|v| &v["file"]);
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
            if let Some(old) = prior.filter(|v| !v.is_null()) {
                ensure!(old == &identity, "archive replaced since previous sample");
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
        Err(err)
            if err.kind() == std::io::ErrorKind::NotFound
                && !sealed
                && prior.is_none_or(Value::is_null) =>
        {
            (Output::Uncreated, None)
        }
        Err(err) => return Err(err).context("expected archive is inaccessible or missing"),
    };
    let size = measure_output(&dir, e.epoch, expected)?;
    ensure!(
        store.path(*id)? == dir,
        "managed root moved during measurement"
    );
    Ok((size, pin))
}

fn prior(e: &Epoch) -> Result<Option<OwnedStatus>> {
    e.status
        .as_ref()
        .map(|v| serde_json::from_value(v["owned"].clone()).context("unmanaged status owner"))
        .transpose()
}

fn assert_current(db: &State, e: &Epoch, live: Option<&Owner>) -> Result<()> {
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
            return Ok(());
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
            "unconfirmed current invocation"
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
            Phase::Warmup | Phase::Generate => Phase::Warmup,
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
                && json!(initial) == kind
                && o.phase == initial.name(),
            "missing or expired effect"
        );
        if let crate::executor::Action::Deliver { plan, verify, .. } = order.action {
            ensure!(
                !verify
                    && plan.generation == u64::try_from(generation)?
                    && plan.operation_id == id.to_string()
                    && plan.epoch == e.epoch,
                "wrong delivery claim"
            );
            Bound {
                path: dir(db, id).join("plan.json"),
                sha256: digest(&plan.body(verify)?.1),
            }
            .verify()?;
        }
        Ok(())
    })
}

fn timestamp(ts: i64) -> Result<DateTime<Utc>> {
    DateTime::from_timestamp(ts, 0).context("invalid clock")
}

// Match the guardian's actual result and the controller's independent
// cgroup-drain evidence. Mere absence from the active queue is insufficient.
fn drained(db: &State, n: u64, id: Uuid, attempt: u64, iid: Option<&str>) -> Result<Value> {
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
                && owner.iid == old.owner
                && lower_hex(&owner.iid, 32)
                && status["origin_attempt"] == self.attempt,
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
    let id = serde_json::from_value(last["operation_id"].clone())?;
    let attempt = last["origin_attempt"].as_u64().context("attempt")?;
    drained(db, e.epoch, id, attempt, Some(&old.owner))
}

pub(crate) fn export_predecessor(db: &State, e: &Epoch) -> Result<Value> {
    let current = db.epoch(e.epoch)?;
    ensure!(
        current.status == e.status
            && current.operation.is_none()
            && current.owner.is_none()
            && state::get::<Value>(&db.conn, &format!("pending_status_{}", e.epoch))?
                .is_none_or(|p| p.is_null()),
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
    let checked = predecessor(db, e, &old)?;
    let drain: Bound = serde_json::from_value(checked["drain"].clone())?;
    let proof = Predecessor {
        receipt: String::from_utf8(old.receipt.read()?)?,
        attempt: last["origin_attempt"].as_u64().context("attempt")?,
        drain: serde_json::from_slice(&drain.read()?)?,
        drain_sha256: drain.sha256,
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
        state::get::<Value>(&db.conn, &format!("pending_status_{}", e.epoch))?
            .is_none_or(|p| p.is_null()),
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

fn candidate(
    db: &State,
    e: &Epoch,
    plan: &Plan,
    cycle: bool,
) -> Result<Option<(Pending, Option<Value>)>> {
    let old = prior(e)?;
    let last = e.status.as_ref();
    let transferred = last.is_some_and(|s| s.get("predecessor_sha256").is_some());
    let old_sample = old.as_ref().map(|p| p.validated()).transpose()?;
    let epoch = e.epoch;
    let now = state::now();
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
            let forecast = timestamp(row.eta)?;
            if !cycle
                && !transferred
                && let Some(previous) = old_sample.as_ref()
            {
                let eta = previous.landing()?;
                if old.as_ref().is_some_and(|p| p.owner == o.iid)
                    && previous.phase == phase
                    && eta.timestamp() > now
                    && eta.timestamp().abs_diff(row.eta) < 1800
                {
                    return Ok(None);
                }
            }
            ensure!(
                row.eta > now && plan.at <= now && now - plan.at <= 1800,
                "stale forecast; replan"
            );
            assert_current(db, e, Some(o))?;
            let producer = matches!(e.phase, Phase::Warmup | Phase::Generate);
            let retain = last.filter(|v| {
                v["origin_attempt"] == e.attempt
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
            let (size, file) = match storage_output(db, e) {
                Ok(sample) => sample,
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
        let event = json!({
            "campaign":db.config.id, "epoch":e.epoch, "phase":e.phase,
            "version":e.version, "attempt":e.attempt, "operation":operation_id,
            "owner":e.owner, "origin":origin, "sample":sample, "file":file, "landing":landing
        });
        let evidence_sha256 = state::evidence(c, epoch, "status_event", &event)?;
        let transfer = old
            .as_ref()
            .filter(|p| transferred || p.owner != owner || landing.is_some());
        let handoff_sha256 = if let Some(previous) = transfer {
            let predecessor = predecessor(db, e, previous)?;
            let completed = if landing.is_some() {
                Some(drained(db, epoch, operation_id, e.attempt, None)?)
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

fn next(db: &State, live: &LiveR2, e: &mut Epoch, cycle: bool, plan: &Plan) -> Result<bool> {
    let epoch = e.epoch;
    let pending_key = format!("pending_status_{epoch}");
    let saved = state::get::<Option<(Pending, Option<Value>)>>(&db.conn, &pending_key)?.flatten();
    let (p, file) = if let Some(saved) = saved {
        saved
    } else if let Some(action) = candidate(db, e, plan, cycle)? {
        action
    } else {
        return Ok(false);
    };
    let current_id: Uuid = p.op.operation_id.parse()?;
    let log = db.dir.join("status").join(current_id.to_string());
    state::private(&log)?;
    let opdir = dir(db, p.operation_id);
    let _lock = if opdir.try_exists()? {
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
    let (receipt, record) = if let Some(status) = &p.sample {
        let current = e.operation == Some(p.operation_id)
            && e.owner.as_ref().is_some_and(|o| o.iid == p.op.owner)
            && p.attempt == e.attempt
            && p.op.generation == generation;
        if !sent
            && (!current
                || active_phase(e, &opdir)? != Some(status.phase)
                || status.landing()?.timestamp() <= state::now())
        {
            if _lock.is_some() {
                clear_barrier(&opdir, current_id)?;
            }
            db.transaction(|c| state::put(c, &pending_key, &Value::Null))?;
            return Ok(true);
        }
        let mut check = || {
            if current {
                assert_current(db, e, e.owner.as_ref())?;
            } else {
                // An older generation may only observe identical bytes and
                // recover the corresponding private receipt. Never resend.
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
        let outcome = p.op.publish(&log, live, status, prior.as_ref(), &mut check);
        if _lock.is_some() && (outcome.is_ok() || existing(&log.join("request.json"))?.is_none()) {
            clear_barrier(&opdir, current_id)?;
        }
        let owned = outcome?;
        let record = json!({"payload":status,"sampled_at_utc":status.sampled_at_utc,"owned":owned,
            "etag":owned.object.etag,"sha256":digest(&owned.object.bytes),"origin_iid":p.op.origin,
            "owner_iid":p.op.owner,"origin_started":p.origin_started,"origin_attempt":p.attempt,
            "operation_id":p.operation_id,"producer_clock":p.producer_clock,"file":file});
        (owned.receipt, Some(record))
    } else {
        if p.op.generation != generation && !sent {
            db.transaction(|c| state::put(c, &pending_key, &Value::Null))?;
            return Ok(true);
        }
        let old = prior.as_ref().context("missing publication")?;
        let path = p.landing.as_ref().context("missing landing")?;
        let receipt =
            p.op.retire_verified(&log, live, old, path, || assert_current(db, e, None))?;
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

fn local_sample_race(reason: &str) -> bool {
    matches!(
        reason,
        "unconfirmed current invocation" | "storage root already owned"
    )
}

// A probe or download can finish between owner's poll and status sampling.
// Only reconcile a missed *local* sample, never an outstanding publication.
// Recheck the exact durable transition even when the controller has restarted.
fn completed_intake(db: &State, e: &Epoch) -> Result<bool> {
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
    drained(db, e.epoch, id, e.attempt, None)?;
    if let Some(owned) = prior(e)? {
        owned.validated()?;
        let Some(status) = &e.status else {
            return Ok(false);
        };
        if owned.epoch != e.epoch
            || status["owner_iid"] != owned.owner
            || status["origin_attempt"] != e.attempt
        {
            return Ok(false);
        }
        predecessor(db, e, &owned)?;
    }
    Ok(true)
}

/// Foreground owner only. `cycle` consumes the parent's one coordinated
/// inventory cut. Events otherwise issue targeted reads, never a second poll.
/// Individual errors stay visible without preventing independent work.
pub fn report(db: &State, dest: &Destination, cycle: bool) -> Result<()> {
    dest.validate()?;
    db.transaction(|_| Ok(()))?;
    let now = state::now();
    let cut = if cycle {
        let at = state::get::<i64>(&db.conn, "inventory_at")?.context("no accepted cut")?;
        let previous = state::get::<i64>(&db.conn, "status_inventory_at")?;
        ensure!(
            at <= now && now - at < 1800 && previous.is_none_or(|prev| at - prev >= 1800),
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
        Some(rows)
    } else {
        None
    };
    let plan = planner::latest(&db.conn)?.context("missing current plan")?;
    let mut failures =
        state::get::<BTreeMap<u64, String>>(&db.conn, "status_failures")?.unwrap_or_default();
    let mut client = None;
    let intake = state::Intake::load(&db.conn, &db.config)?;
    for mut e in db.epochs()? {
        let n = e.epoch;
        if !intake.includes(n)
            && !(e.phase == Phase::Landed
                && e.status.is_some()
                && !intake.transferred.contains_key(&n))
            && e.operation.is_none()
            && !state::get::<Value>(&db.conn, &format!("pending_status_{n}"))?
                .is_some_and(|v| !v.is_null())
        {
            failures.remove(&n);
            continue;
        }
        let result = (|| -> Result<bool> {
            let pending = state::get::<Value>(&db.conn, &format!("pending_status_{n}"))?
                .is_some_and(|v| !v.is_null());
            if let Some(rows) = &cut {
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
                && failures
                    .get(&n)
                    .is_some_and(|reason| local_sample_race(reason))
            {
                return completed_intake(db, &e);
            }
            if e.imported
                || e.held
                || (!pending
                    && e.operation.is_none()
                    && (e.phase != Phase::Landed || e.status.is_none()))
            {
                return Ok(cycle);
            }
            if client.is_none() {
                client = Some(LiveR2::from_env(dest)?);
            }
            next(
                db,
                client.as_ref().context("credential binding")?,
                &mut e,
                cycle,
                &plan,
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
mod tests {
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
            ..plan
        };
        audit.prepare_verify(verify.path())?;
        assert_eq!(active_phase(&e, verify.path())?, None);
        Ok(())
    }

    fn idle_plan(t: i64) -> Plan {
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

    fn controller(root: &Path, node: &str) -> Result<State> {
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

    fn closed_effect(db: &State, e: &Epoch) -> Result<(Uuid, Owner)> {
        use crate::executor::{Action, Order, ResultFile};
        let (_root, plan) = crate::replay::tests::fixture();
        assert_eq!(plan.epoch, e.epoch);
        let id = Uuid::new_v4();
        let order = Order {
            id,
            generation: db.generation,
            attempt: e.attempt,
            plan,
            action: Action::Replay,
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
        };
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

    fn published(db: &State) -> Result<Epoch> {
        let mut e = db.epoch(253)?;
        e.attempt = 3;
        let (id, owner) = closed_effect(db, &e)?;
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
        let data = json!({"schema":"generation-supervisor-status-publication-v1",
            "epoch":e.epoch, "key":status_key(e.epoch)?, "owner":owner.iid,
            "operation":op, "object":obj, "bucket":BUCKET, "destination":dest(),
            "readback_sha256":digest(&obj.bytes), "authenticated_readback":true});
        let receipt = journal::commit(&log, "result.json", &serde_json::to_vec(&data)?)?;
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
            let (p, _) = candidate(&db, &e, &idle_plan(state::now()), false)?.unwrap();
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
