//! Moving a cold epoch is a one-way cut. Persist the source dispatch fence
//! before exposing a target-bound, single-set key in a private ticket. No
//! storage key appears in events, observability output, or remote metadata.
use super::*;
use std::io::Read;
use storage::transfer::{self, Ticket};

const MAX: u64 = 8 * 1024 * 1024;

fn read_private(path: &Path, digest: &str) -> Result<Vec<u8>> {
    let file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    let m = file.metadata()?;
    ensure!(
        m.is_file()
            && m.uid() == unsafe { libc::geteuid() }
            && m.mode() & 0o077 == 0
            && m.nlink() == 1
            && (1..=MAX).contains(&m.len()),
        "expected owned private transfer file"
    );
    let mut data = Vec::new();
    file.take(MAX + 1).read_to_end(&mut data)?;
    ensure!(
        data.len() as u64 == m.len() && sha(&data) == digest,
        "wrong scratch ticket digest"
    );
    Ok(data)
}

fn inbox(db: &State, n: u64) -> PathBuf {
    db.dir.join("incoming").join(format!("epoch-{n}.json"))
}
pub(super) fn queued(db: &State, n: u64) -> Result<bool> {
    Ok(inbox(db, n).try_exists()? && get::<String>(&db.conn, &format!("received:{n}"))?.is_none())
}

fn decode(db: &State, data: &[u8]) -> Result<Ticket> {
    let ticket: Ticket = serde_json::from_slice(data)
        .map_err(|_| anyhow::anyhow!("invalid private scratch ticket"))?;
    ensure!(
        ticket.target == db.config.id
            && Intake::load(&db.conn, &db.config)?.active(ticket.epoch.epoch),
        "scratch ticket outside active destination"
    );
    Ok(ticket)
}

fn target(e: &Epoch) -> bool {
    e.attempt == 0
        && e.operation.is_none()
        && e.owner.is_none()
        && e.status.is_none()
        && e.landed.is_none()
        && !e.held
        && !e.imported
        && e.artifacts.is_empty()
        && matches!(e.phase, Phase::Planned | Phase::Reconcile)
}

/// Queue an exact private copy. Only the controller can consume it, after
/// re-checking its live release, ownership and the remote before-image.
pub fn accept_handoff(db: &State, file: &Path, digest: &str) -> Result<Value> {
    let bytes = read_private(file, digest)?;
    let ticket = decode(db, &bytes)?;
    let n = ticket.epoch.epoch;
    if let Some(prior) = get::<String>(&db.conn, &format!("received:{n}"))? {
        ensure!(prior == digest, "conflicting scratch ticket");
        return Ok(json!({"received":n,"sha256":digest}));
    }
    ensure!(
        target(&db.epoch(n)?),
        "destination already owns work or needs reconciliation"
    );
    let dir = db.dir.join("incoming");
    private(&dir)?;
    File::open(&db.dir)?.sync_all()?;
    let message = serde_json::to_vec(&(digest, bytes.len()))?;
    // The ticket is written before publishing the queue marker. A crash at
    // either boundary is resumable by repeating this exact command.
    publish(&dir.join(format!("{digest}.ticket")), &bytes)?;
    publish(&inbox(db, n), &message)?;
    Ok(json!({"queued":n,"sha256":digest}))
}

fn receive(db: &State, r: &routes::Runtime, n: u64, scope: &storage::ScratchScope) -> Result<()> {
    let dir = db.dir.join("incoming");
    private(&dir)?;
    let (digest, len): (String, usize) = serde_json::from_slice(&fs::read(inbox(db, n))?)?;
    ensure!(
        digest.len() == 64 && digest.bytes().all(|c| c.is_ascii_hexdigit()),
        "invalid ticket reference"
    );
    let bytes = read_private(&dir.join(format!("{digest}.ticket")), &digest)?;
    let ticket = decode(db, &bytes)?;
    let e = db.epoch(n)?;
    ensure!(
        len == bytes.len()
            && ticket.epoch.epoch == n
            && target(&e)
            && e.inventory == "missing"
            && ticket.epoch.private_tail == r.cfg.replay.private_tails.get(&n).copied(),
        "target, status or cohort changed before scratch adoption"
    );
    let plan = r.cfg.plan(n)?;
    plan.verify_enrollment()?;
    let actual = r.client.inspect(n)?;
    let expected = ticket
        .epoch
        .status
        .as_ref()
        .map(|s| &s["owned"]["object"])
        .unwrap_or(&Value::Null);
    ensure!(
        actual.destination == r.cfg.destination
            && actual.pair.epoch == n
            && actual.pair.classify()?.state == r2::InventoryState::Missing
            && serde_json::to_value(&actual.status)? == *expected,
        "remote pair or status changed before scratch adoption"
    );
    transfer::import(db, scope, r.release.valid_until, &plan, e, ticket, &digest)
}

fn file(db: &State, n: u64, digest: &str) -> PathBuf {
    db.dir
        .join("handoffs")
        .join(format!("epoch-{n}-{digest}.json"))
}
fn flush(db: &State, n: u64, digest: &str) -> Result<()> {
    let path = file(db, n, digest);
    if path.try_exists()? {
        return Ok(());
    }
    let bytes: Vec<u8> = db.conn.query_row(
        "SELECT body FROM storage_outgoing WHERE epoch=?",
        [n],
        |r| r.get(0),
    )?;
    ensure!(sha(&bytes) == digest, "scratch transfer journal changed");
    private(&db.dir.join("handoffs"))?;
    File::open(&db.dir)?.sync_all()?;
    publish(&path, &bytes)
}

pub(super) fn tick(db: &State, r: &routes::Runtime) -> Result<bool> {
    let mut policy = Intake::load(&db.conn, &db.config)?;
    for (&n, (_, digest)) in &policy.transferred {
        flush(db, n, digest)?;
    }
    let pending = db.dir.join("incoming").try_exists()?;
    if (!pending && policy.recipient.is_none()) || db.paused()? || !snapshot_ok(db, &r.cfg)? {
        return Ok(false);
    }
    ensure!(
        r.release.scratch_cleanup_prefix.as_deref() == Some(storage::ScratchScope::SHARED_PREFIX),
        "scratch transfer needs a shared storage release"
    );
    let scope = r
        .cfg
        .scratch_scope(db)?
        .context("missing shared scratch scope")?;
    if pending {
        for &n in &r.cfg.assigned {
            if policy.active(n) && queued(db, n)? {
                receive(db, r, n, &scope)?;
                return Ok(true);
            }
        }
    }
    let Some(to) = policy.recipient else {
        return Ok(false);
    };
    for &n in policy.carry.iter() {
        if !r.cfg.assigned.contains(&n) {
            continue;
        }
        let e = db.epoch(n)?;
        if e.phase != Phase::Warmup
            || e.operation.is_some()
            || e.owner.is_some()
            || e.imported
            || e.held
        {
            continue;
        }
        let prior = r2::export_predecessor(db, &e)?;
        let Some(ticket) = transfer::export(
            db,
            &e,
            &scope,
            r.release.valid_until,
            to,
            &r.cfg.plan(n)?,
            prior,
        )?
        else {
            continue;
        };
        let bytes = serde_json::to_vec(&ticket)?;
        ensure!(bytes.len() as u64 <= MAX, "scratch ticket too large");
        let digest = sha(&bytes);
        db.transaction(|c| {
            ensure!(
                db.epoch(n)? == e && Intake::load(c, &db.config)? == policy,
                "scratch source changed"
            );
            c.execute(
                "INSERT INTO storage_outgoing(epoch,body) VALUES(?,?)",
                params![n, bytes],
            )?;
            policy.yield_epoch(c, n, to, digest.clone())
        })?;
        flush(db, n, &digest)?;
        return Ok(true);
    }
    Ok(false)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::os::unix::fs::{PermissionsExt, symlink};
    #[test]
    fn ticket_requires_private_exact_bytes_and_single_owner() -> Result<()> {
        let temp = tempfile::tempdir()?;
        let p = temp.path().join("ticket");
        let b = b"test transfer";
        publish(&p, b)?;
        assert_eq!(read_private(&p, &sha(b))?, b);
        assert!(read_private(&p, &sha("different")).is_err());
        let other = temp.path().join("link");
        symlink(&p, &other)?;
        assert!(read_private(&other, &sha(b)).is_err());
        fs::set_permissions(&p, fs::Permissions::from_mode(0o644))?;
        assert!(read_private(&p, &sha(b)).is_err());
        Ok(())
    }
    #[test]
    fn source_cut_survives_crash_before_ticket_publication() -> Result<()> {
        let temp = tempfile::tempdir()?;
        let dir = temp.path().join("state");
        let db = State::open(
            &dir,
            Some(Campaign::new(node()?, 201, 203, temp.path().join("data"))?),
            true,
        )?;
        let n = 202;
        let mut e = db.epoch(n)?;
        e.attempt = 1;
        db.save(&mut e, "fixture")?;
        let to = Uuid::new_v4();
        let bytes = b"test transfer";
        let h = sha(bytes);
        assert!(Intake::apply(&db, "201", 0, Some(to))?);
        db.transaction(|c| {
            c.execute(
                "INSERT INTO storage_outgoing VALUES(?,?)",
                params![n, bytes.as_slice()],
            )?;
            Intake::load(c, &db.config)?.yield_epoch(c, n, to, h.clone())
        })?;
        drop(db);
        let db = State::open(&dir, None, true)?;
        assert!(!Intake::load(&db.conn, &db.config)?.includes(n));
        assert!(Intake::propose(&db, "all", None).is_err());
        flush(&db, n, &h)?;
        flush(&db, n, &h)?;
        assert_eq!(read_private(&file(&db, n, &h), &h)?, bytes);
        Ok(())
    }
}
