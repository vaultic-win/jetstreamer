//! Verify the controller's last authenticated STATUS while it is stopped.
//! Ownership does not transfer here. The follower must reconcile the next cut.
use super::*;

pub(super) fn check(
    db: &State,
    destination: &r2::Destination,
    e: &Epoch,
    o: &Order,
    owner: &Owner,
    follower: i64,
) -> Result<()> {
    let n = e.epoch;
    let last = e
        .status
        .as_ref()
        .with_context(|| format!("missing E{n} publication"))?;
    let owned: r2::OwnedStatus = serde_json::from_value(last["owned"].clone())?;
    let sample = owned.validated()?;
    let result: Value = serde_json::from_slice(&owned.receipt.read()?)?;
    let op: r2::StatusOperation = serde_json::from_value(result["operation"].clone())?;
    let id = Uuid::parse_str(&op.operation_id)?;
    let dir = db.dir.join("status").join(id.to_string());
    let intent: r2::Bound = serde_json::from_value(result["intent"].clone())?;
    ensure!(
        id.to_string() == op.operation_id
            && !id.is_nil()
            && id != o.id
            && owned.receipt.path == dir.join("result.json")
            && intent.path == dir.join("intent.json")
            && get::<u64>(&db.conn, &format!("status_generation_base_{n}"))?.is_none(),
        "foreign E{n} status journal"
    );
    let initial: Value = serde_json::from_slice(&intent.read()?)?;
    let request: Value = executor::read(&dir.join("request.json"))?;
    ensure!(
        request == json!(intent)
            && initial["schema"] == "generation-supervisor-status-intent-v1"
            && initial["operation"] == json!(op)
            && initial["reason"] == json!({"kind":"publish"})
            && initial["destination"] == json!(destination)
            && initial["key"] == r2::status_key(n)?
            && initial["after"] == json!(owned.object.bytes)
            && initial["after_sha256"] == last["sha256"],
        "different E{n} status request"
    );
    let evidence = |kind: &str, digest: &str| diagnostic::receipt(&db.conn, n, kind, digest);
    let event = evidence("status_event", &op.evidence_sha256)?;
    let model = evidence("status_model", &op.model_sha256)?;
    let digest = sha(serde_json::to_vec(&owned.receipt)?);
    ensure!(
        evidence("status_result", &digest)? == json!(owned.receipt),
        "changed E{n} status receipt"
    );
    if let Some(key) = &op.handoff_sha256 {
        let transition = evidence("status_handoff", key)?;
        ensure!(
            transition["next"] == op.evidence_sha256 && transition["completed"].is_null(),
            "different E{n} publication handoff"
        );
    }
    publication(
        last,
        &op,
        &owned,
        &sample,
        &result,
        destination,
        o,
        owner,
        follower,
    )?;
    sample_evidence(db.config.id, e, last, &event, &model, &sample)?;
    // An initial warmup observation can precede creation of the output.
    // Otherwise the public size is a lower bound on the same growing inode.
    if !last["file"].is_null() {
        let m = o.plan.archive_path().symlink_metadata()?;
        ensure!(
            m.is_file()
                && m.nlink() == 1
                && m.uid() == unsafe { libc::geteuid() }
                && m.len() >= sample.jet_size_bytes
                && last["file"] == json!({"dev":m.dev(),"inode":m.ino(),"artifact":e.artifacts[2]}),
            "published E{n} output changed"
        );
    } else {
        ensure!(sample.jet_size_bytes == 0, "no E{n} output identity");
    }
    Ok(())
}

#[allow(clippy::too_many_arguments)]
pub(super) fn publication(
    last: &Value,
    op: &r2::StatusOperation,
    owned: &r2::OwnedStatus,
    sample: &r2::EpochStatus,
    result: &Value,
    destination: &r2::Destination,
    o: &Order,
    owner: &Owner,
    follower: i64,
) -> Result<()> {
    let n = o.plan.epoch;
    sample.validate(n, false)?;
    let measured = chrono::DateTime::parse_from_rfc3339(&sample.sampled_at_utc)?.timestamp();
    ensure!(
        result["schema"] == "generation-supervisor-status-publication-v1"
            && result["authenticated_readback"] == true
            && result["request_journaled"] == true
            && result["marker_observed"] == false
            && result["destination"] == json!(destination)
            && owned.owner == owner.iid
            && owned.epoch == n
            && owned.object.bytes == sample.encode()?
            && op.epoch == n
            && op.generation == u64::try_from(follower)?
            && op.origin == owner.iid
            && op.owner == owner.iid
            && repair::digest(&op.plan_sha256, 64)
            && last["owner_iid"] == owner.iid
            && last["origin_iid"] == owner.iid
            && last["operation_id"] == json!(o.id)
            && last["origin_attempt"] == 1
            && last["origin_started"] == owner.observed
            && last["producer_clock"] == true
            && (owner.observed..=now()).contains(&measured)
            && (measured - owner.observed)
                .checked_mul(1000)
                .and_then(|v| u64::try_from(v).ok())
                == Some(sample.elapsed_execution_millis)
            && last["etag"] == owned.object.etag
            && last["sha256"] == sha(&owned.object.bytes)
            && last["sampled_at_utc"] == sample.sampled_at_utc
            && last["payload"] == json!(sample)
            && last["repair"].is_null()
            && last["diagnostic"].is_null()
            && last["predecessor_sha256"].is_null(),
        "wrong E{n} authenticated publication, origin or producer clock"
    );
    Ok(())
}

pub(super) fn sample_evidence(
    campaign: Uuid,
    e: &Epoch,
    last: &Value,
    event: &Value,
    model: &Value,
    sample: &r2::EpochStatus,
) -> Result<()> {
    let n = e.epoch;
    let valid_phase = match serde_json::from_value::<Phase>(event["phase"].clone())? {
        Phase::Warmup => matches!(
            sample.phase,
            r2::StatusPhase::Verification | r2::StatusPhase::Replay
        ),
        Phase::Generate => e.phase == Phase::Generate && sample.phase == r2::StatusPhase::Replay,
        _ => false,
    };
    ensure!(
        valid_phase
            && event["version"]
                .as_u64()
                .is_some_and(|v| v > 0 && v < e.version)
            && event["epoch"] == n
            && event["campaign"] == json!(campaign)
            && event["owner"] == json!(e.owner)
            && event["origin"] == last["origin_iid"]
            && event["operation"] == json!(e.operation)
            && event["attempt"] == 1
            && event["sample"] == json!(sample)
            && event["file"] == last["file"]
            && event["landing"].is_null()
            && event["repair"].is_null()
            && model["epoch"] == n
            && model["eta"] == sample.landing()?.timestamp(),
        "E{n} status forecast or sample has a different owner or attempt"
    );
    Ok(())
}
