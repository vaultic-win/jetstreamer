//! One reviewed, already uploaded Foundation archive. This is neither a
//! replay grant nor a producer receipt. Preserve the recovery consumer and
//! the legacy status until the new delivery has its own durable proof.
use super::*;
use std::os::fd::AsRawFd;
pub(super) mod regenerate;

pub(super) const N: u64 = 256;
const ACTION: &str = "finish-staged-delivery";
const KEY: &str = "staged_delivery:256";
const MEMBER: &str = "000000-epoch-256.jet";
const IMPORT: &str = "aaa29d569ecabaf487ebd1d704f4cfb852b34be8d6e4aaf3e568d71c1eaa2fb3";
const EXIT: &str = "e15f6a38e6fe15f03be8d89c1a1517939ec12639fbf73637b642d6e6cb98ce95";
const BYTES: u64 = 178_812_904_553;
const SHA: &str = "95509fa5498da974037da7bb6122f17b2bcb10d6664b2880d303ca31c8488745";
const TAG: &str = "08714488e67aea9722473faf4e5f5127-2665";

// Extra "staged" member of the existing legacy handoff. The terminal
// referenced by drain is the original, byte-exact legacy_observation.
#[derive(Clone, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Grant {
    artifact: Uuid,
    held_jet_import: String,
    archive: PathBuf,
    archive_length: u64,
    archive_sha256: String,
    archive_etag: String,
    view_root: PathBuf,
    checksum: r2::Bound,
    checksum_device: u64,
    checksum_inode: u64,
    reader_plan: r2::Bound,
    uploader_sha256: String,
    destination: r2::Destination,
    status_sha256: String,
    status_etag: String,
    retire_status_after_landing: bool,
    valid_until: i64,
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Claim {
    operation: Uuid,
    original: Epoch,
    transfer: r2::Bound,
    release: r2::Bound,
    grant: Grant,
}

pub(super) fn selected(r: &Release, n: u64) -> Result<bool> {
    if n != N {
        return Ok(false);
    }
    let Some(pin) = r.transfers.get(&n) else {
        return Ok(false);
    };
    let v: Value = serde_json::from_slice(&pin.read()?)?;
    Ok(v["approved_action"] == ACTION)
}

fn grant(db: &State, e: &Epoch, r: &Release, runtime: u64) -> Result<Grant> {
    let pin = r.transfers.get(&N).context("missing staged handoff")?;
    let v = failed_handoff(db, e, pin, ACTION)?;
    let g: Grant = serde_json::from_value(v["staged"].clone())?;
    g.authorized(r, runtime, now())?;
    Ok(g)
}

fn failed_handoff(db: &State, e: &Epoch, pin: &r2::Bound, action: &str) -> Result<Value> {
    validate_handoff(db, e, pin, action)?;
    let v: Value = serde_json::from_slice(&pin.read()?)?;
    let drain: r2::Bound = serde_json::from_value(v["drain"].clone())?;
    let closed: Value = serde_json::from_slice(&drain.read()?)?;
    let terminal: r2::Bound = serde_json::from_value(closed["terminal"].clone())?;
    let raw: String = db.conn.query_row(
        "SELECT data FROM evidence WHERE epoch=? AND kind='legacy_observation' AND sha=?",
        params![N, EXIT],
        |row| row.get(0),
    )?;
    ensure!(
        terminal.sha256 == EXIT
            && sha(&raw) == EXIT
            && raw.as_bytes() == terminal.read()?
            && get::<Value>(&db.conn, "exit:256")?.is_some_and(|x| x["sha"] == EXIT),
        "unmatched original E256 failed terminal"
    );
    Ok(v)
}

impl Grant {
    fn authorized(&self, r: &Release, runtime: u64, at: i64) -> Result<()> {
        let through = at
            .checked_add(i64::try_from(runtime)?)
            .and_then(|t| t.checked_add(125))
            .context("staged delivery time overflow")?;
        ensure!(
            r.exclusive.contains(&N)
                && r.transfers.contains_key(&N)
                && r.prior_writer_drained
                && r.conditional_writes_verified
                && self.valid_until >= through
                && self.valid_until <= r.valid_until
                && self.held_jet_import == IMPORT
                && self.archive_length == BYTES
                && self.archive_sha256 == SHA
                && self.archive_etag == TAG
                && self.uploader_sha256 == r.uploader_sha256
                && self.destination == r.destination
                && self.retire_status_after_landing,
            "incomplete or expired E256 staged release"
        );
        Ok(())
    }

    fn observed(&self, e: &Epoch, row: &r2::Observation) -> Result<()> {
        observed(
            e,
            row,
            &self.destination,
            &self.status_etag,
            &self.status_sha256,
        )
    }

    fn custody<'a>(&self, db: &'a State) -> Result<Store<'a>> {
        let storage = store(db)?;
        let held = storage.held_archive(N, self.artifact, IMPORT, MEMBER)?;
        let raw: String = db.conn.query_row(
            "SELECT data FROM evidence WHERE epoch=? AND kind='held_jet_import' AND sha=?",
            params![N, IMPORT],
            |r| r.get(0),
        )?;
        let import: Value = serde_json::from_str(&raw)?;
        let original: PathBuf =
            serde_json::from_value(import["files"][MEMBER]["original"].clone())?;
        let view = self.view_root.join("ledger");
        ensure!(
            sha(raw) == IMPORT
                && self.archive == held
                && self.checksum.path == original.with_extension("jet.sha256")
                && matches!(original.symlink_metadata(), Err(e) if e.kind() == std::io::ErrorKind::NotFound)
                && !self.view_root.starts_with(&db.config.root)
                && !self.view_root.starts_with(&db.dir)
                && !self
                    .view_root
                    .starts_with(original.parent().context("legacy directory")?),
            "staged archive is not the held E256 source"
        );
        storage::local::private_root(&self.view_root)?;
        storage::local::private_root(&view)?;
        let archive = r2::archive_key(N)?;
        let checksum = r2::checksum_key(N)?;
        let names = fs::read_dir(&view)?
            .map(|p| p.map(|d| d.file_name()))
            .collect::<std::io::Result<BTreeSet<_>>>()?;
        ensure!(
            names == [archive.clone().into(), checksum.clone().into()].into(),
            "unexpected view member"
        );
        let marker = view_member(&self.checksum.path, &view.join(checksum), 80)?;
        ensure!(
            marker.dev() == self.checksum_device
                && marker.ino() == self.checksum_inode
                && self.checksum.read()? == r2::checksum_bytes(N, SHA)?,
            "wrong original local E256 checksum"
        );
        let jet = view_member(&self.archive, &view.join(archive), BYTES)?;
        ensure!(
            jet.mode() & 0o7777 == 0o440 && jet.uid() == unsafe { libc::geteuid() },
            "unprotected held E256 archive"
        );
        Ok(storage)
    }
}

fn observed(
    e: &Epoch,
    row: &r2::Observation,
    destination: &r2::Destination,
    status_etag: &str,
    status_sha256: &str,
) -> Result<()> {
    let s = e.status.as_ref().context("missing imported E256 status")?;
    let o = row
        .status
        .as_ref()
        .context("missing authenticated E256 status")?;
    o.validate(r2::STATUS_LIMIT)?;
    let h = row
        .pair
        .archive
        .as_ref()
        .context("missing staged E256 object")?;
    ensure!(
        e.epoch == N
            && row.pair.epoch == N
            && row.destination == *destination
            && row.pair.classify()?.state == r2::InventoryState::ArchiveOnly
            && h.etag == TAG
            && h.length == BYTES
            && h.content_type == "application/octet-stream"
            && h.metadata
                == [
                    ("sha256".into(), SHA.into()),
                    ("horizon-format".into(), "jet".into()),
                    ("multipart-part-size".into(), "67108864".into())
                ]
                .into()
            && h.checksum_sha256.is_none()
            && h.checksum_type.is_none()
            && s["ownership"] == "legacy"
            && s["key"] == r2::status_key(N)?
            && s["sha256"] == status_sha256
            && sha(&o.bytes) == status_sha256
            && o.etag == status_etag
            && (s["etag"] == o.etag || s["etag"] == format!("\"{}\"", o.etag))
            && serde_json::from_slice::<Value>(&o.bytes)?["epoch"] == N,
        "staged E256 archive or status changed"
    );
    Ok(())
}

fn view_member(source: &Path, view: &Path, bytes: u64) -> Result<fs::Metadata> {
    let open = |path: &Path| -> Result<File> {
        ensure!(
            path.is_absolute() && path.canonicalize()? == path,
            "noncanonical delivery input"
        );
        let file = OpenOptions::new()
            .read(true)
            .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
            .open(path)?;
        let m = file.metadata()?;
        ensure!(
            m.is_file() && m.nlink() == 1 && m.len() == bytes && m.mode() & 0o022 == 0,
            "unsafe staged delivery input"
        );
        Ok(file)
    };
    let old = open(source)?;
    let target = open(view)?;
    let a = old.metadata()?;
    let b = target.metadata()?;
    let mut stat = std::mem::MaybeUninit::uninit();
    // SAFETY: fstatvfs initializes the supplied storage only on success.
    let info = unsafe {
        if libc::fstatvfs(target.as_raw_fd(), stat.as_mut_ptr()) != 0 {
            return Err(std::io::Error::last_os_error().into());
        }
        stat.assume_init()
    };
    ensure!(
        info.f_flag & libc::ST_RDONLY != 0 && (a.dev(), a.ino()) == (b.dev(), b.ino()),
        "need a read-only view of the original single-link inode"
    );
    Ok(a)
}

fn unclaimed(db: &State, e: &Epoch) -> Result<()> {
    let c = &db.conn;
    let owner = e.owner.as_ref().context("missing original uploader")?;
    ensure!(
        e.epoch == N && e.phase == Phase::External && e.held && e.imported && e.operation.is_none()
            && e.attempt == 0 && e.artifacts.is_empty() && e.landed.is_none()
            && e.inventory == "archive-only" && !e.prior_verified && e.private_tail.is_none()
            && e.archive_bytes == BYTES && e.status.is_some() && e.restart_after <= now()
            && crate::legacy_exit::original_uploader(owner) && !owner.matched
            && owner.host == db.config.node && owner.cgroup == format!("/system.slice/{}",owner.unit)
            && Intake::load(c,&db.config)?.active(N) && !handoff::reserved(db,N)?
            && !get::<Value>(c,"pending_status_256")?.is_some_and(|v| !v.is_null())
            && repair::pending_retry(c,N)?.is_none()
            && !get::<Value>(c,"recovery:256")?.is_some_and(|v| matches!(v["stage"].as_str(),Some("Queued"|"Coding"|"Auditing")))
            && !c.query_row::<bool,_,_>(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=?1)
                  OR EXISTS(SELECT 1 FROM tickets WHERE epoch=?1)
                  OR EXISTS(SELECT 1 FROM landings WHERE epoch=?1)
                  OR EXISTS(SELECT 1 FROM settings WHERE k IN (?2,'markerless_replay:256','legacy_drain:256','retired_legacy_owner:256','delivery:256','archive:256'))",
                params![N,KEY],|r|r.get(0))?,
        "unavailable, conflicting or previously consumed E256 archive handoff"
    );
    Ok(())
}

pub(super) fn candidate(db: &State, e: &Epoch) -> Result<Epoch> {
    unclaimed(db, e)?;
    ensure!(
        orphan_request(&db.conn, N)?.is_none(),
        "pending legacy status removal"
    );
    // Project only for admission. Until the effect commits, the original
    // epoch and every one of its ownership fields remain unchanged.
    let mut projected = e.clone();
    projected.owner = None;
    projected.imported = false;
    projected.transition(Phase::Reconcile, "Explicit staged delivery")?;
    projected.transition(Phase::LocalChecks, "Check held archive")?;
    Ok(projected)
}

fn reader_matches(plan: &ReplayPlan, g: &Grant) -> bool {
    plan.epoch == N
        && plan.storage.is_none()
        && plan.private_tail.is_none()
        && plan.bootstrap_handoff.is_none()
        && plan
            .reader
            .as_ref()
            .is_some_and(|p| p.path == g.reader_plan.path && p.sha256 == g.reader_plan.sha256)
}

fn reader(cfg: &Config, g: &Grant) -> Result<ReplayPlan> {
    let mut plan = cfg.plan(N)?;
    ensure!(
        reader_matches(&plan, g)
            && !cfg.existing_proofs.contains_key(&N)
            && cfg.uploader.sha256 == g.uploader_sha256
            && cfg.destination == g.destination,
        "wrong E256 delivery inputs"
    );
    plan.root = g.view_root.clone();
    plan.verify_enrollment()?;
    Ok(plan)
}

pub(super) fn extension(db: &State, cfg: &Config, r: &Release) -> Result<()> {
    let e = db.epoch(N)?;
    candidate(db, &e)?;
    let g = grant(db, &e, r, cfg.limits.runtime(Phase::LocalChecks))?;
    reader(cfg, &g)?;
    Ok(())
}

pub(super) fn prepare<'a>(
    db: &'a State,
    cfg: &Config,
    r: &Release,
    e: &Epoch,
    id: Uuid,
) -> Result<(ReplayPlan, Action, Store<'a>)> {
    let g = grant(db, e, r, cfg.limits.runtime(Phase::LocalChecks))?;
    let plan = reader(cfg, &g)?;
    let observed = r2::LiveR2::from_env(&cfg.destination)?.inspect(N)?;
    g.observed(e, &observed)?;
    let rows = get::<Vec<r2::Observation>>(&db.conn, "inventory")?
        .context("missing authenticated inventory")?;
    ensure!(
        rows.iter().find(|row| row.pair.epoch == N) == Some(&observed),
        "E256 changed since the authenticated cut"
    );
    let action = delivery(
        &g,
        &cfg.uploader,
        db.generation,
        id,
        fresh_delivery_directory(db, id)?,
    )?;
    Ok((plan, action, g.custody(db)?))
}

fn delivery(
    g: &Grant,
    publisher: &r2::Bound,
    generation: i64,
    id: Uuid,
    dir: PathBuf,
) -> Result<Action> {
    let (part_size_mib, concurrency) = r2::multipart_layout(BYTES)?;
    ensure!(
        part_size_mib == 64 && publisher.sha256 == g.uploader_sha256,
        "staged uploader or layout changed"
    );
    Ok(Action::Deliver {
        publisher: publisher.clone(),
        verify: false,
        plan: Box::new(r2::SupervisorPlan {
            epoch: N,
            attempt_id: format!("{N}-0"),
            operation_id: id.to_string(),
            generation: generation.try_into()?,
            destination: g.destination.clone(),
            delivery: r2::Delivery {
                epoch: N,
                directory: g.view_root.join("ledger"),
                receipt_directory: dir.join("receipts"),
                reader_plan: g.reader_plan.clone(),
                part_size_mib,
                concurrency,
            },
            archive_sha256: SHA.into(),
            archive_length: BYTES,
            staged_etag: Some(TAG.into()),
            replace_archive: None,
            uploader_sha256: g.uploader_sha256.clone(),
        }),
    })
}

pub(super) fn consume(
    db: &State,
    runtime: &routes::Runtime,
    original: &Epoch,
    order: &Order,
) -> Result<()> {
    let c = &db.conn;
    runtime.check_binding(db)?;
    runtime.cfg.ownership.verify()?;
    let r = &runtime.release;
    ensure!(
        !db.paused()?
            && !get::<bool>(c, "drain")?.unwrap_or(false)
            && snapshot_ok(db, &runtime.cfg)?
            && controller(c)? == Some(db.generation)
            && db.epoch(N)? == *original
            && ready_for_dispatch(db, original)?
            && crate::legacy_exit::idle_claim(db, original),
        "E256 legacy claim or release changed"
    );
    candidate(db, original)?;
    let g = grant(db, original, r, order.runtime)?;
    let claim = Claim {
        operation: order.id,
        original: original.clone(),
        transfer: r.transfers[&N].clone(),
        release: runtime.cfg.ownership.clone(),
        grant: g,
    };
    evidence(c, N, "staged_delivery_handoff", &claim)?;
    put(c, KEY, &claim)
}

fn issued(c: &Connection) -> Result<Claim> {
    let (raw, digest): (String, String) = c.query_row(
        "SELECT s.v,e.sha FROM settings s JOIN evidence e ON s.v=e.data
          WHERE s.k=? AND e.epoch=? AND e.kind='staged_delivery_handoff'",
        params![KEY, N],
        |r| Ok((r.get(0)?, r.get(1)?)),
    )?;
    ensure!(sha(&raw) == digest, "staged handoff journal changed");
    Ok(serde_json::from_str(&raw)?)
}

pub(super) fn claimed(c: &Connection, order: &Order) -> Result<bool> {
    if order.plan.epoch != N || !prior(c, N)? {
        return Ok(false);
    }
    let claim = issued(c)?;
    ensure!(
        order.id == claim.operation
            && order.attempt == 0
            && matches!(&order.action,
        Action::Deliver{plan,verify:false,..} if plan.staged_etag.as_deref()==Some(TAG)
            && plan.archive_length == BYTES && plan.archive_sha256 == SHA
            && plan.delivery.reader_plan == claim.grant.reader_plan
            && plan.delivery.directory == claim.grant.view_root.join("ledger")),
        "foreign staged E256 operation"
    );
    Ok(true)
}

pub(super) fn check_result<'a>(db: &'a State, order: &Order, proof: &Value) -> Result<Store<'a>> {
    let claim = issued(&db.conn)?;
    let pair: r2::Pair = serde_json::from_value(proof["pair"].clone())?;
    ensure!(
        claim.operation == order.id
            && pair.epoch == N
            && pair.classify()?.state == r2::InventoryState::ReadyPair
            && pair
                .archive
                .as_ref()
                .is_some_and(|h| h.length == BYTES && h.etag == TAG)
            && pair
                .checksum
                .as_ref()
                .is_some_and(|o| r2::checksum_bytes(N, SHA).is_ok_and(|b| o.bytes == b)),
        "changed E256 delivery result"
    );
    claim.grant.custody(db)
}

pub(super) fn post_landing(
    db: &State,
    e: &Epoch,
    r: &Release,
    row: &r2::Observation,
) -> Result<()> {
    let claim = issued(&db.conn)?;
    ensure!(
        e.epoch == N
            && e.phase == Phase::Landed
            && e.held
            && e.imported
            && e.operation.is_none()
            && e.owner.is_none()
            && e.status == claim.original.status
            && e.landed.is_some()
            && r.transfers.get(&N) == Some(&claim.transfer)
            && r.exclusive.contains(&N)
            && r.destination == claim.grant.destination
            && claim.grant.retire_status_after_landing
            && claim.grant.valid_until > now()
            && get::<Uuid>(&db.conn, "delivery:256")? == Some(claim.operation)
            && row.pair.classify()?.state == r2::InventoryState::ReadyPair
            && row
                .pair
                .checksum
                .as_ref()
                .is_some_and(|o| r2::checksum_bytes(N, SHA).is_ok_and(|b| o.bytes == b))
            && row
                .pair
                .archive
                .as_ref()
                .is_some_and(|h| h.length == BYTES && h.etag == TAG),
        "unverified staged E256 status retirement"
    );
    claim.transfer.verify()?;
    let raw: String = db.conn.query_row(
        "SELECT proof FROM landings WHERE epoch=? AND at=?",
        params![N, e.landed],
        |r| r.get(0),
    )?;
    let proof: Value = serde_json::from_str(&raw)?;
    ensure!(
        proof["epoch"] == N
            && proof["archive_sha256"] == SHA
            && proof["reader_plan"] == json!(claim.grant.reader_plan)
            && landed::compact::matches(&db.conn, N, &proof, row)?,
        "staged E256 landing no longer matches"
    );
    Ok(())
}

pub(super) fn prior(c: &Connection, n: u64) -> Result<bool> {
    Ok(n == N && get::<Claim>(c, KEY)?.is_some())
}

#[cfg(test)]
pub(super) mod tests;
