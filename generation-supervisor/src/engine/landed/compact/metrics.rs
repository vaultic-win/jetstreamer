//! Keep model inputs independent of the lifecycle of the files they describe.
//! Failed attempts contribute lower bounds and failure rates. Successful ones
//! also supply the per-stage training samples and the final CAR/JET pair.
use super::*;
use rusqlite::OpenFlags;

// Never turn a historical size into a resident byte count or a storage claim.
pub(super) fn copy_totals(from: &Epoch, to: &mut Epoch) {
    to.car_bytes = from.car_bytes;
    to.archive_bytes = from.archive_bytes;
    to.snapshot_bytes = from.snapshot_bytes;
    to.warmup_slots = from.warmup_slots;
    to.profile.clone_from(&from.profile);
    to.audit = from.audit;
}

// Preserve the planner's chronological order, including same-second retries.
// Operation UUIDs, snapshot identities and free-form errors are disposable.
pub(super) fn read(c: &Connection, n: u64) -> Result<Vec<(i64, String)>> {
    let mut q = c.prepare("SELECT at,data FROM observations WHERE epoch=? ORDER BY at,id")?;
    let mut rows = q.query([n])?;
    let mut samples = Vec::new();
    while let Some(row) = rows.next()? {
        let mut o: Observation = serde_json::from_str(&row.get::<_, String>(1)?)?;
        ensure!(o.epoch == n, "measurement epoch mismatch");
        o.generation.clear();
        o.outcome.clear();
        samples.push((row.get(0)?, serde_json::to_string(&o)?));
    }
    Ok(samples)
}

pub(super) fn replace(c: &Connection, n: u64, samples: &[(i64, String)]) -> Result<()> {
    ensure!(!c.is_autocommit(), "statistics require a transaction");
    c.execute("DELETE FROM observations WHERE epoch=?", [n])?;
    for (i, (at, raw)) in samples.iter().enumerate() {
        c.execute(
            "INSERT INTO observations(id,at,epoch,data) VALUES(?,?,?,?)",
            params![format!("stats:{n}:{i:020}"), at, n, raw],
        )?;
    }
    Ok(())
}

fn landing(c: &Connection, n: u64) -> Result<(String, i64, Value)> {
    let (id, at, body): (String, i64, String) = c.query_row(
        "SELECT id,at,proof FROM landings WHERE epoch=?",
        [n],
        |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)),
    )?;
    Ok((id, at, serde_json::from_str(&body)?))
}

/// One-time recovery for campaigns that compacted before statistics were
/// retained. The source must be a standalone snapshot of the same landing.
/// Never restore an epoch record, file, status, operation or proof from it.
pub fn restore_stats(db: &State, n: u64, backup: &Path) -> Result<bool> {
    let m = backup.symlink_metadata()?;
    ensure!(
        backup.is_absolute()
            && backup.canonicalize()? == backup
            && m.is_file()
            && m.uid() == unsafe { libc::geteuid() }
            && m.mode() & 0o077 == 0
            && backup != db.dir.join("state.db"),
        "expected a private standalone backup"
    );
    for suffix in ["-wal", "-journal"] {
        let mut path = backup.as_os_str().to_owned();
        path.push(suffix);
        // Opening a backup for integrity_check can leave an empty WAL.
        match fs::symlink_metadata(path) {
            Ok(m) => ensure!(
                m.is_file() && m.len() == 0,
                "backup has a pending SQLite journal"
            ),
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => {}
            Err(e) => return Err(e.into()),
        }
    }
    let mut uri =
        reqwest::Url::from_file_path(backup).map_err(|_| anyhow::anyhow!("invalid backup path"))?;
    uri.set_query(Some("immutable=1"));
    let source = Connection::open_with_flags(
        uri.as_str(),
        OpenFlags::SQLITE_OPEN_READ_ONLY | OpenFlags::SQLITE_OPEN_URI,
    )?;
    source.execute_batch("PRAGMA trusted_schema=OFF; PRAGMA query_only=ON; BEGIN;")?;
    ensure!(
        get::<Campaign>(&source, "campaign")?.as_ref() == Some(&db.config),
        "different campaign"
    );
    let (old_id, old_at, proof) = landing(&source, n)?;
    let original: Epoch = serde_json::from_str(&source.query_row::<String, _, _>(
        "SELECT data FROM epochs WHERE epoch=?",
        [n],
        |r| r.get(0),
    )?)?;
    let pair: r2::Pair = serde_json::from_value(proof["pair"].clone())?;
    let destination: r2::Destination = serde_json::from_value(proof["destination"].clone())?;
    ensure!(
        original.epoch == n
            && original.phase == Phase::Landed
            && original.delivery_complete()
            && original.landed == Some(old_at)
            && pair.epoch == n
            && pair.checksum.is_some()
            && pair
                .archive
                .as_ref()
                .is_some_and(|a| a.length > 0 && a.length == original.archive_bytes),
        "expected a verified pre-cleanup landing"
    );
    let samples = read(&source, n)?;
    ensure!(!samples.is_empty(), "backup contains no measurements");
    db.transaction(|c| {
        let (id, at, compact) = landing(c, n)?;
        let done = decode(c, n, &compact)?;
        let e = db.epoch(n)?;
        ensure!(
            id == old_id
                && at == old_at
                && done.pair_digest == identity(&destination, &pair)
                && e.epoch == n
                && e.landed == Some(at)
                && e.phase == Phase::Landed
                && e.delivery_complete()
                && e.status.is_none()
                && e.artifacts.is_empty()
                && !e.imported
                && e.attempt == 0,
            "expected the same retired landing"
        );
        let mut updated = e.clone();
        copy_totals(&original, &mut updated);
        let existing = read(c, n)?;
        if e == updated && existing == samples {
            return Ok(false);
        }
        ensure!(
            existing.is_empty()
                && e.archive_bytes == 0
                && e.snapshot_bytes == 0
                && e.car_bytes == 0
                && e.warmup_slots == 0
                && !e.audit
                && e.profile == "default",
            "existing measurements differ"
        );
        replace(c, n, &samples)?;
        updated.version = e.version.checked_add(1).context("epoch version overflow")?;
        ensure!(
            c.execute(
                "UPDATE epochs SET version=?,data=? WHERE epoch=? AND version=?",
                params![
                    updated.version,
                    serde_json::to_string(&updated)?,
                    n,
                    e.version
                ]
            )? == 1,
            "epoch changed during statistics recovery"
        );
        Ok(true)
    })
}
