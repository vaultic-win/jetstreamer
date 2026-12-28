//! Finish the small local journals after every storage consumer has drained.
//! Never conflate an authenticated landing with a physical cleanup receipt.
use super::*;

pub(super) fn ready(db: &State, n: u64) -> Result<bool> {
    Ok(db.conn.query_row(
        "SELECT NOT EXISTS(SELECT 1 FROM storage_artifacts WHERE node=?1
           AND json_extract(data,'$.epoch')=?2 AND json_extract(data,'$.phase') IS NOT 'Removed')
         AND NOT EXISTS(SELECT 1 FROM tickets WHERE epoch=?2 AND result IS NULL)
         AND NOT EXISTS(SELECT 1 FROM effects WHERE epoch=?2 AND (result IS NULL OR
           (kind='diagnostic' AND NOT EXISTS(SELECT 1 FROM settings WHERE k='diagnostic_retired:'||effects.id))))
         AND NOT EXISTS(SELECT 1 FROM evidence WHERE epoch=?2 AND kind='local_cleanup_complete')",
         params![db.config.node,n],|r| r.get(0))?)
}

pub(super) fn pending(db: &State, assigned: &BTreeSet<u64>) -> Result<Option<u64>> {
    let mut stmt = db.conn.prepare(
        "SELECT l.epoch FROM landings l JOIN epochs e USING(epoch)
           JOIN storage_artifacts a ON a.id=json_extract(e.data,'$.artifacts[2]')
         WHERE a.node=? AND json_extract(a.data,'$.phase')='Removed'
           AND json_extract(e.data,'$.status') IS NULL
           AND json_extract(e.data,'$.held')=0 AND json_extract(e.data,'$.imported')=0
           AND NOT EXISTS(SELECT 1 FROM evidence WHERE epoch=l.epoch AND kind='local_cleanup_complete')
         ORDER BY l.at,l.epoch")?;
    for row in stmt.query_map([&db.config.node], |r| r.get::<_, u64>(0))? {
        let n = row?;
        if assigned.contains(&n)
            && get::<i64>(&db.conn, &format!("retire_after:{n}"))?.unwrap_or_default() <= now()
            && status_clear(&db.conn, n)?
            && (ready(db, n)? || diagnostic::cleanup::accounts::pending(db, n)?)
        {
            return Ok(Some(n));
        }
    }
    Ok(None)
}

pub(super) fn check_authority(db: &State, permit: &Permit<'_>) -> Result<()> {
    let n = permit.archive.epoch;
    // The locked store excludes changes to any artifact across the sweep.
    // Avoid parsing all artifact manifests before each of thousands of parts.
    permit.fence()?;
    ensure!(
        get::<i64>(&db.conn, "generation")? == Some(db.generation),
        "controller superseded"
    );
    ensure!(
        !get::<bool>(&db.conn, "drain")?.unwrap_or(false)
            && Intake::load(&db.conn, &db.config)?.includes(n)
            && !handoff::reserved(db, n)?
            && repair::pending_retry(&db.conn, n)?.is_none(),
        "post-landing cleanup still claimed"
    );
    Ok(())
}

pub(super) fn clean(db: &State, storage: &Store<'_>, permit: &Permit<'_>) -> Result<()> {
    let n = permit.archive.epoch;
    storage.check_finished(permit)?;
    let fence = || check_authority(db, permit);
    fence()?;
    permit.confirm(true)?;
    if r2::status_cleanup_pending(db, n)? {
        r2::cleanup_landed_status(db, n, permit.until)?;
    }
    fence()?;
    let owner = delivery::prepare(db, n, &permit.delivery)?;
    operations::clean(db, n, &fence)?;
    if let Some(id) = owner {
        ensure!(
            get::<String>(&db.conn, &format!("operation_retired:{id}"))?.is_some(),
            "delivery guardian still present"
        );
        delivery::retire_reader(
            db,
            n,
            id,
            &permit.delivery,
            &fence,
            storage::local::check_lane_processes,
        )?;
    }
    homes::clean(db, n, &fence)?;
    fence()?;
    storage.remove_finished_parent(permit)?;
    fence()?;
    db.transaction(|c| {
        eligible(c, n, permit.id, &permit.proof)?;
        ensure!(
            ready(db, n)? && !r2::status_cleanup_pending(db, n)?,
            "cleanup incomplete"
        );
        compact::retired(db, n)?;
        let digest = evidence(
            c,
            n,
            "local_cleanup_complete",
            &json!({
                "epoch":n,"landing":permit.proof,"artifact":permit.id,"boundaries":permit.links,
                "delivery_receipt":permit.delivery["receipt"], "at":now()
            }),
        )?;
        event(c, Some(n), "local_cleanup_complete", &digest)
    })
}

mod homes;
