//! Preserve the verified identity, adjacent boundaries and measured planner inputs.
//! No file paths, replay history, object bodies or agent conversations survive.
//! Full receipts are necessary until *after* interrupted physical cleanup can
//! no longer need them. The cleanup receipt is itself the restartable queue.
use super::*;
use rusqlite::OptionalExtension;
mod metrics;
mod settings;
pub(in crate::engine) mod worker;
pub use metrics::restore_stats;

const FORMAT: &str = "generation-supervisor-done-v1";

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Done {
    schema: String,
    epoch: u64,
    // Covers the destination, archive AND marker, including versions/ETags.
    pair_digest: String,
    parent: String,
    terminal: String,
}

fn identity(destination: &r2::Destination, pair: &r2::Pair) -> String {
    sha(json!([destination, pair]).to_string())
}

pub(in crate::engine) fn edge(endpoint: &Value, side: &str) -> Result<String> {
    let slot = endpoint[format!("{side}_slot")]
        .as_u64()
        .context("boundary slot")?;
    let hash = endpoint[format!("{side}_blockhash")]
        .as_str()
        .context("boundary hash")?;
    Ok(sha(serde_json::to_vec(&(slot, hash))?))
}

fn decode(c: &Connection, n: u64, proof: &Value) -> Result<Done> {
    let (id, at): (String, i64) = c.query_row(
        "SELECT id,at FROM landings WHERE epoch=? AND proof=?",
        params![n, proof.to_string()],
        |r| Ok((r.get(0)?, r.get(1)?)),
    )?;
    let body = &proof["done"];
    let done: Done = serde_json::from_value(body.clone())?;
    ensure!(
        done.epoch == n
            && done.schema == FORMAT
            && proof["digest"] == sha(serde_json::to_vec(&(id, at, body))?),
        "invalid completion identity for epoch {n}"
    );
    Ok(done)
}

pub(in crate::engine) fn confirmed(c: &Connection, n: u64) -> Result<bool> {
    let Some(raw) = c
        .query_row(
            "SELECT proof FROM landings WHERE epoch=?1 AND json_type(proof,'$.done')='object'",
            [n],
            |r| r.get::<_, String>(0),
        )
        .optional()?
    else {
        return Ok(false);
    };
    decode(c, n, &serde_json::from_str(&raw)?)?;
    Ok(true)
}

pub(in crate::engine) fn matches(
    c: &Connection,
    n: u64,
    proof: &Value,
    observed: &r2::Observation,
) -> Result<bool> {
    if proof.get("done").is_none() {
        return Ok(proof["pair"] == json!(observed.pair)
            && proof["destination"] == json!(observed.destination));
    }
    Ok(decode(c, n, proof)?.pair_digest == identity(&observed.destination, &observed.pair))
}

// This is a peer for a boundary comparison only. A compact row can never
// authorize publishing, re-reading a receipt or removing additional files.
pub(in crate::engine) fn peer(
    c: &Connection,
    n: u64,
    proof: &Value,
    observed: &r2::Observation,
) -> Result<(Value, Value)> {
    let done = decode(c, n, proof)?;
    ensure!(
        done.pair_digest == identity(&observed.destination, &observed.pair),
        "completed peer changed"
    );
    let peer = json!({"epoch":n, "destination":observed.destination, "pair_digest":done.pair_digest, "done":true});
    Ok((peer, serde_json::to_value(done)?))
}

// Interrupted pre-upgrade removals can have a v1 boundary digest in an
// immutable storage intent. Bridge that digest only after replaying the exact
// old comparison. Store the association with the unfinished side so it is
// retired too. A current pair and seam match is still mandatory on every use.
pub(in crate::engine) fn earlier_link(
    c: &Connection,
    left: u64,
    a: &Value,
    b: &Value,
    end: &Value,
    verified: &Value,
) -> Result<Option<String>> {
    let right = left + 1;
    let current = sha(verified.to_string());
    if a["done"] == true || b["done"] == true {
        let Some((hash, raw)) = c
            .query_row(
                "SELECT sha,data FROM evidence WHERE epoch IN (?1,?2) AND kind='boundary_upgrade'
             AND json_extract(data,'$.current')=?3",
                params![left, right, current],
                |r| Ok((r.get::<_, String>(0)?, r.get::<_, String>(1)?)),
            )
            .optional()?
        else {
            return Ok(None);
        };
        let link: Value = serde_json::from_str(&raw)?;
        ensure!(hash == sha(raw), "changed boundary upgrade");
        return Ok(Some(
            link["previous"]
                .as_str()
                .context("prior boundary")?
                .to_owned(),
        ));
    }
    let prior = json!({"schema":"generation-supervisor-boundary-v1","left":left,"right":right,
        "left_delivery":a["receipt"],"right_delivery":b["receipt"],
        "slot":end["terminal_slot"],"hash":end["terminal_blockhash"]})
    .to_string();
    let old = sha(&prior);
    if !c.query_row::<bool,_,_>(
        "SELECT EXISTS(SELECT 1 FROM evidence WHERE epoch=? AND kind='boundary' AND sha=? AND data=?)",
        params![left,old,prior], |r| r.get(0))? {return Ok(None)}
    for n in [left, right] {
        if c.query_row::<bool,_,_>("SELECT EXISTS(SELECT 1 FROM landings WHERE epoch=? AND json_extract(proof,'$.done') IS NULL)",[n],|r|r.get(0))? {
            evidence(c,n,"boundary_upgrade",&json!({"current":current,"previous":old}))?;
        }
    }
    Ok(Some(old))
}

pub(super) fn pending(db: &State, assigned: &BTreeSet<u64>) -> Result<Option<u64>> {
    let mut stmt = db.conn.prepare(
        "SELECT l.epoch FROM landings l JOIN epochs e USING(epoch)
         WHERE json_extract(e.data,'$.phase')='landed' AND json_extract(e.data,'$.held')=0
         AND json_extract(e.data,'$.imported')=0 AND json_extract(e.data,'$.status') IS NULL
         AND json_extract(l.proof,'$.done') IS NULL
         AND EXISTS(SELECT 1 FROM evidence WHERE epoch=l.epoch AND kind='local_cleanup_complete')
         ORDER BY l.at,l.epoch",
    )?;
    for row in stmt.query_map([], |r| r.get::<_, u64>(0))? {
        let n = row?;
        if assigned.contains(&n)
            && status_clear(&db.conn, n)?
            && get::<i64>(&db.conn, &format!("retire_after:{n}"))?.unwrap_or_default() <= now()
        {
            return Ok(Some(n));
        }
    }
    Ok(None)
}

fn cleanup(c: &Connection, n: u64) -> Result<Value> {
    let (key,raw,count):(String,String,u64)=c.query_row(
        "SELECT sha,data,count(*) OVER() FROM evidence WHERE epoch=? AND kind='local_cleanup_complete'",
        [n],|r|Ok((r.get(0)?,r.get(1)?,r.get(2)?)))?;
    ensure!(
        count == 1 && sha(&raw) == key,
        "invalid physical cleanup receipt"
    );
    Ok(serde_json::from_str(&raw)?)
}

fn absent(path: &Path) -> Result<()> {
    match path.symlink_metadata() {
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(()),
        Err(e) => Err(e.into()),
        Ok(_) => bail!("retired path reappeared: {}", path.display()),
    }
}

pub(in crate::engine) fn retired(db: &State, n: u64) -> Result<()> {
    check_retirement(db, n, None)
}

// Older versions could issue local_cleanup_complete with a pre-entry
// delivery directory outstanding. All unrelated work must already be gone.
pub(super) fn check_retirement(db: &State, n: u64, successor: Option<Uuid>) -> Result<()> {
    let c = &db.conn;
    for dir in ["lane-agents", "diagnostics"] {
        absent(&db.dir.join(dir).join(format!("epoch-{n}")))?;
    }
    absent(&db.config.root.join(format!("epoch-{n}")))?;
    let mut q =
        c.prepare("SELECT id,json_extract(spec,'$.attempt'),kind FROM effects WHERE epoch=?")?;
    for job in q.query_map([n], |r| {
        Ok((
            r.get::<_, String>(0)?,
            r.get::<_, u64>(1)?,
            r.get::<_, String>(2)?,
        ))
    })? {
        let (id, attempt, kind) = job?;
        let operation = id.parse::<Uuid>()?;
        ensure!(operation.to_string() == id, "invalid retired operation");
        absent(&db.dir.join("diagnostics").join(&id))?;
        absent(&db.dir.join("attempts").join(format!("{n}-{attempt}")))?;
        let done = get::<String>(c, &format!("operation_retired:{id}"))?.is_some();
        if let Some(current) = successor {
            if kind != "diagnostic" {
                ensure!(
                    get::<String>(c, &format!("attempt_retired:{n}:{attempt}"))?.is_some(),
                    "unretired attempt for epoch {n}"
                );
            }
            if kind == "local_checks" && operation != current && !done {
                continue;
            }
        }
        ensure!(done, "unretired operation for epoch {n}");
        absent(&db.dir.join("ops").join(&id))?;
    }
    if let Some(key) = get::<String>(c, &format!("reader_removal:{n}"))? {
        let raw: String = c.query_row(
            "SELECT data FROM evidence WHERE epoch=? AND kind='reader_removal' AND sha=?",
            params![n, key],
            |r| r.get(0),
        )?;
        ensure!(sha(&raw) == key, "reader removal changed");
        let run: Value = serde_json::from_str(&raw)?;
        if let Some(current) = successor {
            ensure!(
                run["operation"] == json!(current),
                "foreign reader retirement"
            );
        }
        absent(Path::new(run["path"].as_str().context("reader path")?))?;
    } else {
        ensure!(successor.is_none(), "missing reader retirement");
    }
    ensure!(
        !c.query_row::<bool, _, _>(
            "SELECT EXISTS(SELECT 1 FROM tickets WHERE epoch=?1 AND result IS NULL)
             OR EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND result IS NULL)
             OR EXISTS(SELECT 1 FROM evidence WHERE epoch=?1 AND kind='confirmed_r2_corruption')",
            [n],
            |r| r.get(0)
        )?,
        "epoch still needed by a writer or investigation"
    );
    Ok(())
}

// The working inventory is complete across the assigned range. Older
// snapshots can contain entire retired status objects. Keep the current
// immutable cut and command receipts, but never an unbounded series of cuts.
pub(in crate::engine) fn expire_cuts(c: &Connection) -> Result<()> {
    let Some(at) = get::<i64>(c, "inventory_at")? else {
        return Ok(());
    };
    if at > 0
        && get::<i64>(c, "status_inventory_at")? == Some(at)
        && !get::<bool>(c, "report_pending")?.unwrap_or(false)
        && get::<BTreeMap<u64, String>>(c, "status_failures")?.is_some_and(|m| m.is_empty())
    {
        c.execute(
            "DELETE FROM evidence WHERE epoch=0 AND kind IN ('inventory_cycle','status_inventory')
             AND json_extract(data,'$.at') < ?1 AND
             (SELECT count(DISTINCT kind) FROM evidence WHERE epoch=0
                 AND kind IN ('inventory_cycle','status_inventory') AND json_extract(data,'$.at')=?1)=2",
            [at],
        )?;
    }
    Ok(())
}

pub(super) fn run(db: &State, storage: &Store<'_>, permit: &Permit<'_>) -> Result<()> {
    let n = permit.archive.epoch;
    permit.fence()?;
    let receipt = cleanup(&db.conn, n)?;
    ensure!(
        receipt["epoch"] == n
            && receipt["artifact"] == json!(permit.id)
            && receipt["landing"] == permit.proof
            && receipt["delivery_receipt"] == permit.delivery["receipt"]
            && receipt["boundaries"] == json!(permit.links)
            && receipt["at"].as_i64().is_some_and(|t| t > 0 && t <= now()),
        "cleanup receipt does not match the verified landing"
    );
    storage.check_finished(permit)?;
    // Older cleanup receipts covered only the successful delivery. They
    // cannot authorize removal. Recheck the full landing and the live fence.
    let c = &db.conn;
    if c.query_row::<bool, _, _>(
        "SELECT EXISTS(SELECT 1 FROM effects e WHERE e.epoch=? AND e.kind='local_checks'
          AND NOT EXISTS (SELECT 1 FROM settings WHERE k='operation_retired:'||e.id))",
        [n],
        |row| row.get(0),
    )? {
        let id = delivery::enrolled(c, n, &db.dir, &permit.delivery)?
            .context("missing enrolled delivery")?;
        finish::check_authority(db, permit)?;
        permit.confirm(true)?;
        operations::recover_deliveries(
            db,
            n,
            id,
            &permit.delivery,
            &|| finish::check_authority(db, permit),
            &storage::local::check_lane_processes,
        )?;
    }
    retired(db, n)?;
    let endpoint = r2::checked_saved(&db.conn, &permit.delivery, n, Some(&permit.archive.path))?;
    // Measure the enrolled worker outside the write transaction. A landing
    // remains valid even if we can no longer establish its worker provenance.
    let candidate = worker::prepare(permit);
    permit.confirm(true)?;
    let pair: r2::Pair = serde_json::from_value(permit.delivery["pair"].clone())?;
    let body = serde_json::to_value(Done {
        schema: FORMAT.into(),
        epoch: n,
        pair_digest: identity(permit.destination, &pair),
        parent: edge(&endpoint, "parent")?,
        terminal: edge(&endpoint, "terminal")?,
    })?;
    db.transaction(|c| {
        permit.fence()?;
        let e = eligible(c, n, permit.id, &permit.proof)?;
        ensure!(
            cleanup(c, n)? == receipt
                && !get::<bool>(c, "drain")?.unwrap_or(false)
                && Intake::load(c, &db.config)?.includes(n)
                && !handoff::reserved(db, n)?
                && repair::pending_retry(c, n)?.is_none()
                && !r2::status_cleanup_pending(db, n)?,
            "cleanup still claimed"
        );
        retired(db, n)?;
        let (id, at): (String, i64) =
            c.query_row("SELECT id,at FROM landings WHERE epoch=?", [n], |r| {
                Ok((r.get(0)?, r.get(1)?))
            })?;
        let digest = sha(serde_json::to_vec(&(id, at, &body))?);
        match &candidate {
            Ok(Some(candidate)) => worker::retain(permit, &e, candidate, &digest)?,
            Ok(None) => (),
            Err(_) => worker::unavailable(c, n, &digest, "enrollment")?,
        }
        let proof = json!({"digest":digest, "done":body});
        c.execute(
            "UPDATE settings SET v=json_remove(v,?1)
             WHERE k IN ('lane_policy','car_jet_observations') AND json_type(v,?1) IS NOT NULL",
            [format!("$.\"{n}\"")],
        )?;
        c.execute(
            "DELETE FROM settings WHERE k='storage_choice' AND json_extract(v,'$.epoch')=?",
            [n],
        )?;
        if let Some(hash) = get::<String>(c, &format!("delivery-review:{n}"))? {
            crate::engine::delivery_retry::proof(c, n, &hash)?;
        }
        storage::forget_landed(c, &db.config.node, n)?;
        settings::prune(c, n)?;
        expire_cuts(c)?;
        let samples = metrics::read(c, n)?;
        metrics::replace(c, n, &samples)?;
        for table in ["turns", "tickets", "effects", "events", "evidence"] {
            c.execute(&format!("DELETE FROM {table} WHERE epoch=?"), [n])?;
        }
        if let Some(tail) = &permit.tail {
            evidence(c, n, "private_tail_retired", &tail.compact_record())?;
        }
        let mut done = Epoch::new(n, at);
        done.version = e.version.checked_add(1).context("epoch version overflow")?;
        done.phase = Phase::Landed;
        done.inventory = "ready-pair".into();
        done.reason = "Verified on R2 and retired locally".into();
        done.landed = Some(at);
        done.private_tail = e.private_tail;
        metrics::copy_totals(&e, &mut done);
        let count = c.execute(
            "UPDATE landings SET proof=? WHERE epoch=? AND proof=?",
            params![proof.to_string(), n, permit.delivery.to_string()],
        )?;
        let saved = c.execute(
            "UPDATE epochs SET version=?,data=? WHERE epoch=? AND version=?",
            params![done.version, serde_json::to_string(&done)?, n, e.version],
        )?;
        ensure!(
            count == 1 && saved == 1,
            "landing changed during compaction"
        );
        Ok(())
    })
}
