//! Read-only comparison for the repair thread. These are order pins and
//! historical receipts. The live filesystem may already have changed.
use super::*;

fn snapshot(file: &replay::FileProof, order: &Order) -> Option<Value> {
    (file.bytes > 0
        && file.bytes == order.plan.snapshot.size
        && file.bytes == file.identity.length
        && file.identity.mode & 0o222 == 0
        && repair::digest(&file.sha256, 64))
    .then(|| json!({"sha256":file.sha256,"bytes":file.bytes}))
}

fn pins(order: &Order, file: Option<&replay::FileProof>) -> Option<Value> {
    // Resolve the selected observer only after checking the complete sender
    // lineage. A trace parent alone does not replace the production worker.
    let parent = order.replay_node().ok()?;
    let worker = order
        .worker_trace()
        .map_or(&order.plan.worker, |w| &w.worker);
    parent.validate().ok()?;
    worker.validate().ok()?;
    Some(json!({
        "parent_sha256": parent.sha256,
        "worker_sha256": worker.sha256,
        "guardian_sha256": repair::digest(&order.image, 64).then_some(&order.image),
        "memory_limit_bytes": order.memory,
        "snapshot": file.and_then(|f| snapshot(f, order)),
    }))
}

// The caller has checked the incident and diagnostic evidence. Join their
// exact orders before projecting anything. Keep this additional context out
// of the incident, diagnostic and merge/retry authorization fingerprints.
pub(crate) fn comparison(
    db: &State,
    epoch: &Epoch,
    ticket: &str,
    incident: &Value,
    diagnostic: &Value,
) -> Option<Value> {
    let run = load(&db.conn, epoch).ok()??;
    let old = effect(db, run.original).ok()?;
    let new = effect(db, run.operation).ok()?;
    validate(db, epoch, &run, &new).ok()?;
    if run.ticket != ticket
        || diagnostic["epoch"] != epoch.epoch
        || diagnostic["attempt"] != epoch.attempt
        || incident["epoch"] != epoch.epoch
        || incident["attempt"] != epoch.attempt
        || diagnostic["ticket"] != ticket
        || diagnostic["operation"] != json!(run.operation)
        || diagnostic["spec_sha256"] != run.spec
        || diagnostic["original"] != json!(run.original)
        || incident["operation"] != json!(run.original)
        || incident["capture"]["action"]["spec_sha"] != old.digest().ok()?
        || !matches!(old.action, Action::Replay)
        || old.plan.epoch != epoch.epoch
        || old.attempt != epoch.attempt
    {
        return None;
    }

    // A legacy attempt may have no acquisition proof. Never substitute the
    // diagnostic copy, manifest size or a planned accounts hash for it.
    let acquired = acquired_snapshot(db, epoch, &old).ok();
    compare_orders(&old, acquired.as_ref(), &new)
}

fn compare_orders(old: &Order, acquired: Option<&replay::FileProof>, new: &Order) -> Option<Value> {
    let original = pins(old, acquired)?;
    let replay = pins(new, capture::input(new))?;
    let same_snapshot = (!original["snapshot"].is_null() && !replay["snapshot"].is_null())
        .then(|| original["snapshot"] == replay["snapshot"]);
    Some(json!({
        "same_worker": original["worker_sha256"] == replay["worker_sha256"],
        "same_snapshot": same_snapshot,
        "original": original, "diagnostic": replay,
    }))
}

#[test]
fn replay_inputs_compare_content_and_leave_bad_proofs_unknown() -> Result<()> {
    let (_root, _db, _e, _ticket, old, new, _) = super::tests::fixture()?;
    let mut file = capture::input(&new).unwrap().clone();
    let compare = |proof: &replay::FileProof| compare_orders(&old, Some(proof), &new).unwrap();
    file.identity.inode += 1;
    assert_eq!(compare(&file)["same_snapshot"], true);
    file.sha256 = sha("changed archive");
    assert_eq!(compare(&file)["same_snapshot"], false);

    let mut invalid = file.clone();
    invalid.sha256 = "/".repeat(64);
    assert!(compare(&invalid)["same_snapshot"].is_null());
    assert!(!compare(&invalid).to_string().contains('/'));
    file.identity.length += 1;
    assert!(compare(&file)["same_snapshot"].is_null());
    file.bytes += 1;
    assert!(compare(&file)["same_snapshot"].is_null());
    Ok(())
}
