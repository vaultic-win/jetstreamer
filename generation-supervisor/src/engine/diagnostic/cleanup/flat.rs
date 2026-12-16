//! Older diagnostics lack a creation receipt. Only a durable replacement
//! can release one. Keep this separate from ordinary scoped scratch.
use super::*;

pub(super) fn path(db: &State, id: Uuid) -> PathBuf {
    db.dir.join("diagnostics").join(id.to_string())
}

pub(super) fn successor(db: &State, order: &Order) -> Result<Option<Value>> {
    let c = &db.conn;
    let n = order.plan.epoch;
    let e = db.epoch(n)?;
    if e.held || e.imported || e.operation == Some(order.id) || e.attempt < order.attempt {
        return Ok(None);
    }
    let id = order.id.to_string();
    let replaced: Option<String> = c
        .query_row(
            "SELECT sha FROM evidence WHERE epoch=? AND kind='diagnostic_replaced'
         AND json_extract(data,'$.prior.operation')=?",
            params![n, id],
            |r| r.get(0),
        )
        .optional()?;
    if let Some(hash) = replaced {
        let proof = receipt(c, n, "diagnostic_replaced", &hash)?;
        let prior: Run = serde_json::from_value(proof["prior"].clone())?;
        let replacement: Uuid = serde_json::from_value(proof["replacement"].clone())?;
        let next = effect(db, replacement)?;
        let run: Run = get(c, &key(n, order.attempt))?.context("no successor reservation")?;
        let mut expected = order.plan.clone();
        expected.root = next.plan.root.clone();
        // Legacy receipts may predate the successor digest. For those,
        // a changed identity needs the original controller restore proof.
        let successor_bound = match proof.get("replacement_spec") {
            Some(pin) => pin == &run.spec,
            None => {
                if proof["reason"] != "legacy_runtime_limit" {
                    bail!("missing replacement digest");
                }
                if capture::input(order) != capture::input(&next) {
                    capture::check_snapshot(&store(db)?, &e, prior.original, order, &next)?;
                }
                true
            }
        };
        ensure!(
            successor_bound
                && ((proof["reason"] == "legacy_runtime_limit"
                    && order.runtime == 10_800
                    && order.stall_timeout().is_none()
                    && capture::same_snapshot(order, &next))
                    || (proof["reason"] == capture::REASON
                        && capture::same_inputs(order, &next)
                        && capture::checked(db, &prior, order)?))
                && prior.operation == order.id
                && prior.spec == order.digest()?
                && prior.receipt.is_some()
                && prior.ticket == run.ticket
                && prior.original == run.original
                && replacement != order.id
                && run.operation == replacement
                && next.digest()? == run.spec
                && next.node == order.node
                && next.attempt == order.attempt
                && next.stall_timeout() == Some(executor::stall::SECONDS)
                && expected == next.plan
                && (next.plan.root == path(db, replacement)
                    || next.plan.root == workspace(db, n, replacement))
                && c.query_row::<bool, _, _>(
                    "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=? AND kind='diagnostic'
               AND id=? AND started=? AND generation=?)",
                    params![n, replacement.to_string(), next.issued, next.generation],
                    |r| r.get(0)
                )?,
            "replacement binding changed"
        );
        next.check_diagnostic_limits()?;
        // A reservation alone is not evidence that the replacement ran.
        if !next.dir.join("owner.json").try_exists()? {
            return Ok(None);
        }
        ensure!(
            sha(read_private(&next, "order.json")?) == run.spec,
            "replacement order changed"
        );
        if let Some(digest) = run.receipt {
            let drain = receipt(c, n, "diagnostic_drain", &digest)?;
            ensure!(
                drain["operation"] == json!(replacement)
                    && drain["spec_sha256"] == run.spec
                    && drain["physically_drained"] == true
                    && drain["lost"] == false,
                "replacement drain missing"
            );
        } else if e.operation != Some(replacement)
            || !e
                .owner
                .as_ref()
                .is_some_and(|o| o.matched && !o.remote && o.unit == next.unit())
        {
            return Ok(None);
        }
        let mut link = json!({"replacement":replacement,"evidence":hash,
            "drain":prior.receipt,"ticket":prior.ticket,"original":prior.original});
        if proof["reason"] == capture::REASON {
            link["reason"] = json!(capture::REASON);
        }
        return Ok(Some(link));
    }

    // A production handback can also supersede the last diagnostic of
    // an attempt. Do not infer this from the epoch number or age alone.
    let Some(archived) = get::<Value>(c, &format!("superseded:{n}:{}", order.attempt))? else {
        return Ok(None);
    };
    let hash = sha(serde_json::to_vec(&archived)?);
    let ids: [Uuid; 3] = serde_json::from_value(archived["artifacts"].clone())?;
    let run: Run = get(c, &key(n, order.attempt))?.context("no diagnostic reservation")?;
    ensure!(
        archived["epoch"] == n
            && archived["attempt"] == order.attempt
            && receipt(c, n, "superseded", &hash)? == archived
            && e.artifacts.iter().all(|i| !ids.contains(i))
            && run.operation == order.id
            && run.spec == order.digest()?
            && run.receipt.is_some()
            && c.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM tickets WHERE epoch=? AND id=?
           AND json_extract(request,'$.attempt')=? AND result IS NOT NULL)",
                params![n, run.ticket, order.attempt],
                |r| r.get(0)
            )?,
        "attempt supersession mismatch"
    );
    Ok(Some(
        json!({"attempt_evidence":hash,"drain":run.receipt,"ticket":run.ticket,"original":run.original}),
    ))
}

// The immutable order pins the UUID path. Bind its current inode only
// when its birth, last directory change and copied input fit this run.
// Recovery uses the existing intent, never a newly captured replacement.
pub(super) fn capture(order: &Order, end: i64) -> Result<Scratch> {
    let root = &order.plan.root;
    let directory = Scratch::capture(root)?;
    let m = fs::symlink_metadata(root)?;
    let birth = i64::try_from(
        m.created()?
            .duration_since(std::time::UNIX_EPOCH)?
            .as_secs(),
    )?;
    ensure!(
        (order.issued..=end).contains(&birth) && m.ctime() <= end,
        "wrong legacy workspace lifetime"
    );
    let Action::DiagnosticReplay { snapshot, .. } = &order.action else {
        bail!("missing diagnostic input")
    };
    let file = order.plan.snapshot_path();
    let expected = BTreeSet::from([
        file.clone(),
        order.plan.cache_path(),
        order.plan.output_dir(),
    ]);
    let entries = fs::read_dir(root)?
        .map(|x| x.map(|x| x.path()))
        .collect::<std::io::Result<BTreeSet<_>>>()?;
    ensure!(
        entries == expected && !snapshot.path.starts_with(root),
        "unexpected legacy workspace layout"
    );
    for dir in [order.plan.cache_path(), order.plan.output_dir()] {
        storage::local::private_root(&dir)?;
    }
    let copy = order.plan.verify_snapshot()?;
    ensure!(
        copy.sha256 == snapshot.sha256
            && copy.bytes == snapshot.bytes
            && copy.path == file
            && directory == Scratch::capture(root)?,
        "legacy snapshot mismatch"
    );
    Ok(directory)
}
