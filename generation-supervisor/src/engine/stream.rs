//! Live capture and early access are private until separately authorized.
//! Only a verified, identity-stable copy is admitted to ordinary delivery.
//! A later CAR is always checked independently, never uploaded over live data.
use super::*;
use crate::tip::{
    capture::{self, Capture, Reservation},
    comparison, progressive,
};
use std::{
    io::{Read, Write},
    os::{fd::AsRawFd, unix::fs::PermissionsExt},
};

pub(super) const PROFILE: &str = "rooted-mainnet";
pub(super) fn eligible(db: &State, e: &Epoch, r: &Release) -> Result<bool> {
    if !db.config.track_tip {
        return Ok(true);
    }
    if disputed(&db.conn, e.epoch)? {
        return Ok(false);
    }
    if e.profile != PROFILE {
        return Ok(true);
    }
    let Some(g) = &r.tip else { return Ok(false) };
    g.validate(db, &r.exclusive)?;
    Ok(g.live_delivery && r.exclusive.contains(&e.epoch) && e.phase == Phase::LocalChecks)
}
fn disputed(c: &Connection, n: u64) -> Result<bool> {
    Ok(get::<Value>(c, &format!("comparison:{n}"))?.is_some_and(|r| r["matches"] != true))
}
pub(super) fn reserve(db: &State) -> Result<Reservation> {
    if !db.config.track_tip {
        return Ok(Reservation::default());
    }
    let mut r = capture::reserved(&db.conn)?;
    if let Some(order) = corroborate::pending(&db.conn)? {
        r.cpus.extend(order.cpus);
        r.memory = r.memory.saturating_add(order.memory);
        r.disk = r.disk.saturating_add(order.budget);
    }
    Ok(r)
}

/// Prefer a usable CAR until the rooted writer owns the epoch. A newly
/// appearing CAR after that point is an independent comparison, not a second
/// publisher. The ordinary enrollment path owns all non-capture attempts.
pub(super) fn claimed(db: &State, e: &Epoch) -> Result<bool> {
    let n = e.epoch;
    if !capture::covers(db, n)? {
        return Ok(false);
    }
    if e.profile == PROFILE {
        return Ok(true);
    }
    if e.attempt != 0 {
        return Ok(false);
    }
    let Some(pin) = get::<r2::Bound>(&db.conn, "capture_binding")? else {
        bail!("unbound live source")
    };
    let cfg: capture::Config = serde_json::from_slice(&pin.read()?)?;
    let plan: capture::Plan = serde_json::from_slice(&cfg.plan.read()?)?;
    Ok(plan.receipt(n).try_exists()?
        || plan
            .output
            .join(format!("epoch-{n}.jet.partial"))
            .try_exists()?
        || plan.output.join(format!("epoch-{n}.jet")).try_exists()?
        || get::<capture::Status>(&db.conn, "capture_progress")?.is_some_and(|s| s.epoch == n))
}

fn early_allowed(db: &State, n: u64) -> Result<bool> {
    let e = db.epoch(n)?;
    let inventory = get::<i64>(&db.conn, "inventory_at")?.unwrap_or_default();
    // A canonical transfer can win the race with a delayed manifest.
    // Only finish that stream when this controller has the matching
    // durable delivery and a fresh authenticated pair observation.
    let own_landing =
        if e.phase == Phase::Landed && e.profile == PROFILE && e.inventory == "ready-pair" {
            let archive = get::<replay::Archive>(&db.conn, &format!("live_archive:{n}"))?
                .context("missing rooted landing")?;
            corroborate::verify_landing(&db.conn, &e, &archive)?;
            true
        } else {
            false
        };
    Ok(!e.imported
        && !e.held
        && e.owner.is_none()
        && e.operation.is_none()
        && (0..1800).contains(&(now() - inventory))
        && get::<i64>(&db.conn, "status_inventory_at")? == Some(inventory)
        && (e.profile == PROFILE || e.attempt == 0)
        && (own_landing
            || e.inventory == "missing"
                && matches!(e.phase, Phase::Reconcile | Phase::LocalChecks))
        && e.status.is_none()
        && ready_for_dispatch(db, &e)?
        && !handoff::reserved(db, n)?
        && orphan_request(&db.conn, n)?.is_none())
}

// A malformed sidecar must never block the controller tick on a FIFO or
// allocate memory in proportion to an untrusted file length.
fn check_marker(path: &Path, expected: &[u8], uid: u32) -> Result<()> {
    let marker = File::options()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    let m = marker.metadata()?;
    ensure!(
        m.is_file()
            && m.uid() == uid
            && m.nlink() == 1
            && m.mode() & 0o7777 == 0o400
            && m.len() == expected.len() as u64,
        "unsafe live checksum"
    );
    let mut bytes = Vec::new();
    marker
        .take(expected.len() as u64 + 1)
        .read_to_end(&mut bytes)?;
    ensure!(bytes == expected, "unexpected live checksum");
    Ok(())
}

fn observe_closed(db: &State, cap: &Capture) -> Result<()> {
    let mut n = get::<u64>(&db.conn, "capture_open_epoch")?.unwrap_or(cap.plan.first_epoch);
    while cap.plan.contains(n) && n <= db.config.last {
        let path = cap.plan.receipt(n);
        if !path.try_exists()? {
            break;
        }
        let data = capture::small(&path)?;
        let digest = data["archive_sha256"]
            .as_str()
            .context("missing archive hash")?;
        let archive = cap.plan.output.join(format!("epoch-{n}.jet"));
        let file = fs::symlink_metadata(&archive)?;
        ensure!(
            data["schema"] == "jetstreamer-live-epoch-v1"
                && data["epoch"] == n
                && data["plan_sha256"] == cap.cfg.plan.sha256
                && data["archive_path"] == json!(archive)
                && data["first_slot"] == n * crate::tip::SLOTS
                && data["last_slot"] == (n + 1) * crate::tip::SLOTS - 1
                && file.is_file()
                && file.nlink() == 1
                && file.mode() & 0o222 == 0
                && file.len() > 0
                && data["archive_dev"] == file.dev()
                && data["archive_ino"] == file.ino()
                && data["archive_length"] == file.len()
                && data["archive_mtime"] == json!([file.mtime(), file.mtime_nsec()])
                && file.uid() == unsafe { libc::geteuid() },
            "unbound rooted closure"
        );
        check_marker(
            &archive.with_extension("jet.sha256"),
            &r2::checksum_bytes(n, digest)?,
            file.uid(),
        )?;
        db.transaction(|c|{
            let seal=json!({"archive_sha256":digest,"bytes":file.len(),"transactions":data["transactions"],"terminal_slot":data["terminal_slot"]});
            put(c,&format!("tip_closed:{n}"),&seal)?;
            put(c,"capture_open_epoch",&(n+1))?;
            event(c,Some(n),"live_closed",&seal)
        })?;
        n += 1;
    }
    Ok(())
}

struct Prepared {
    original: replay::Archive,
    staged: replay::Archive,
    attempt: u64,
    reader: replay::Bound,
}
// An unnamed file remains private through sync and is dropped on a crash.
// Never replace another process's archive or checksum.
fn link_sealed(file: &File, target: &Path, mode: u32) -> Result<()> {
    use std::{ffi::CString, os::unix::ffi::OsStrExt};
    file.set_permissions(fs::Permissions::from_mode(mode))?;
    file.sync_all()?;
    let from = CString::new(format!("/proc/self/fd/{}", file.as_raw_fd()))?;
    let to = CString::new(target.as_os_str().as_bytes())?;
    // SAFETY: NUL-terminated paths, file open, linkat never replaces.
    let result = unsafe {
        libc::linkat(
            libc::AT_FDCWD,
            from.as_ptr(),
            libc::AT_FDCWD,
            to.as_ptr(),
            libc::AT_SYMLINK_FOLLOW,
        )
    };
    if result < 0 {
        return Err(std::io::Error::last_os_error().into());
    }
    File::open(target.parent().context("missing output parent")?)?.sync_all()?;
    Ok(())
}

fn copy_to_store(source: &replay::Archive, target: &Path, floor: u64) -> Result<replay::Archive> {
    use sha2::{Digest, Sha256};
    let n = source.epoch;
    ensure!(
        target.file_name() == source.path.file_name() && target != source.path,
        "incorrect archive destination"
    );
    let dir = target.parent().context("missing output root")?;
    let same = |path: &Path| -> Result<replay::Identity> {
        let m = fs::symlink_metadata(path)?;
        ensure!(
            m.is_file()
                && m.nlink() == 1
                && m.len() == source.bytes
                && m.mode() & 0o222 == 0
                && path.canonicalize()? == path,
            "unsafe live archive"
        );
        Ok((&m).into())
    };
    ensure!(
        same(&source.path)? == source.identity,
        "live source changed before staging"
    );
    if target.try_exists()? {
        let before = same(target)?;
        r2::Bound {
            path: target.into(),
            sha256: source.sha256.clone(),
        }
        .verify()?;
        ensure!(same(target)? == before, "prior managed copy changed");
    } else {
        // An unnamed inode is reclaimed by the kernel on a power loss.
        let mut output = tempfile::tempfile_in(dir)?;
        let mut input = File::open(&source.path)?;
        ensure!(
            replay::Identity::from(&input.metadata()?) == source.identity,
            "live archive replaced"
        );
        ensure!(
            fs2::available_space(dir)? >= source.bytes.saturating_add(floor),
            "insufficient space for sealed live output"
        );
        // live_archive already measured this immutable inode. Prefer a
        // copy-on-write clone, otherwise hash during the buffered transfer.
        // SAFETY: Linux FICLONE, both file descriptors remain open.
        if unsafe { libc::ioctl(output.as_raw_fd(), libc::FICLONE, input.as_raw_fd()) } != 0 {
            let err = std::io::Error::last_os_error();
            ensure!(
                matches!(
                    err.raw_os_error(),
                    Some(
                        libc::EOPNOTSUPP | libc::EXDEV | libc::EINVAL | libc::ENOTTY | libc::ENOSYS
                    )
                ),
                "live clone failed: {err}"
            );
            ensure!(output.metadata()?.len() == 0, "incomplete live clone");
            let mut h = Sha256::new();
            let mut buffer = vec![0u8; 8 << 20];
            loop {
                let len = input.read(&mut buffer)?;
                if len == 0 {
                    break;
                }
                ensure!(
                    fs2::available_space(dir)? > floor.saturating_add(len as u64),
                    "live staging disk floor"
                );
                output.write_all(&buffer[..len])?;
                h.update(&buffer[..len]);
            }
            ensure!(
                hex::encode(h.finalize()) == source.sha256,
                "live archive changed during transfer"
            );
        }
        ensure!(
            output.metadata()?.len() == source.bytes && same(&source.path)? == source.identity,
            "live source drift during staging"
        );
        link_sealed(&output, target, 0o440)?;
    }
    let mut staged = source.clone();
    staged.path = target.into();
    staged.identity = same(target)?;
    let marker = target.with_extension("jet.sha256");
    let line = r2::checksum_bytes(n, &source.sha256)?;
    if !marker.try_exists()? {
        let mut file = tempfile::tempfile_in(dir)?;
        file.write_all(&line)?;
        link_sealed(&file, &marker, 0o400)?;
    }
    check_marker(&marker, &line, staged.identity.uid)?;
    Ok(staged)
}

struct Work<T> {
    handle: Option<thread::JoinHandle<Result<T>>>,
    after: i64,
}
impl<T> Default for Work<T> {
    fn default() -> Self {
        Self {
            handle: None,
            after: 0,
        }
    }
}
impl<T: Send + 'static> Work<T> {
    fn ready(&self) -> bool {
        self.handle.is_none() && now() >= self.after
    }
    fn take(&mut self) -> Result<Option<T>> {
        if !self.handle.as_ref().is_some_and(|h| h.is_finished()) {
            return Ok(None);
        }
        self.after = now() + 60;
        let result = self
            .handle
            .take()
            .unwrap()
            .join()
            .map_err(|_| anyhow::anyhow!("tip worker panic"))??;
        self.after = 0;
        Ok(Some(result))
    }
    fn start(&mut self, f: impl FnOnce() -> Result<T> + Send + 'static) {
        self.handle = Some(thread::spawn(f));
    }
}
impl<T> Drop for Work<T> {
    fn drop(&mut self) {
        if let Some(h) = self.handle.take() {
            let _ = h.join();
        }
    }
}
struct Early {
    progress: Option<progressive::Progress>,
    remote: bool,
}
pub(super) struct Pipeline {
    capture: Option<Capture>,
    early: Work<Early>,
    prepare: Work<Prepared>,
    comparison: Work<comparison::Comparison>,
    next: i64,
    cursor: u64,
}
impl Pipeline {
    pub(super) fn new(capture: Option<Capture>) -> Self {
        Self {
            capture,
            early: Work::default(),
            prepare: Work::default(),
            comparison: Work::default(),
            next: 0,
            cursor: 0,
        }
    }
    pub(super) fn active(&self) -> bool {
        self.capture.is_some()
    }
    pub(super) fn drained(&self, db: &State) -> Result<bool> {
        Ok(!self.active()
            || (self.early.handle.is_none()
                && self.prepare.handle.is_none()
                && self.comparison.handle.is_none()
                && get::<Value>(&db.conn, "capture_intent")?.is_none()
                && get::<Value>(&db.conn, "capture_owner")?.is_none()
                && get::<Option<String>>(&db.conn, "gate:rooted_writer")?
                    .flatten()
                    .is_none()
                && corroborate::pending(&db.conn)?.is_none()))
    }
    pub(super) fn tick(
        &mut self,
        db: &State,
        runtime: Option<&routes::Runtime>,
        limits: &Limits,
        hash: &str,
        settled: bool,
    ) -> Result<bool> {
        if self.next > now() {
            return Ok(false);
        }
        self.next = now() + 3;
        let cap = self.capture.as_mut().context("capture inactive")?;
        let mut ram = 0u64;
        let mut disk = 0u64;
        let mut cpus = BTreeSet::new();
        for e in db.epochs()? {
            if let Some(id) = e.operation {
                let job = effect(db, id)?;
                ram = ram.saturating_add(job.memory);
                disk = disk.saturating_add(planner::stage_bytes(&e, limits));
                cpus.extend(job.cpus);
            } else if e.owner.as_ref().is_some_and(|o| !o.remote) {
                ram = u64::MAX;
            }
        }
        let pending = corroborate::pending(&db.conn)?;
        if let Some(order) = pending.as_ref() {
            ram = ram.saturating_add(order.memory);
            disk = disk.saturating_add(order.budget);
            cpus.extend(order.cpus.iter().copied());
        }
        if let Some(r) = runtime
            && (pending.is_some() || settled && !db.paused()?)
        {
            let result = corroborate::tick(db, r, hash, &cap.cfg.reserve);
            gate(&db.conn, "tip_audit", result)?;
        }
        // Do not launch the writer on a partial owner census. Adoption and
        // stopping an existing owner at its floor must still work.
        if !settled || (pending.is_none() && corroborate::pending(&db.conn)?.is_some()) {
            ram = u64::MAX;
        }
        let source = cap.tick(db, ram, disk, &cpus);
        gate(&db.conn, "rooted_writer", source)?;
        gate(&db.conn, "live_closure", observe_closed(db, cap))?;
        let mut changed = false;
        if let Some(result) = self.early.take()? {
            if let Some(p) = result.progress {
                db.transaction(|c| {
                    put(c, &format!("early:{}", p.epoch), &p)?;
                    if result.remote {
                        put(c, &format!("early_remote:{}", p.epoch), &p)?;
                    }
                    Ok(())
                })?;
            }
            self.early.after = now() + 60;
        }
        if let Some(result) = self.comparison.take()? {
            let n = result.epoch;
            let a = get::<replay::Archive>(&db.conn, &format!("live_archive:{n}"))?
                .context("live proof disappeared")?;
            let b = get::<replay::Archive>(&db.conn, &format!("tip_audit:{n}"))?
                .context("audit proof disappeared")?;
            ensure!(
                a.sha256 == result.live_sha256 && b.sha256 == result.car_sha256,
                "comparison input changed"
            );
            db.transaction(|c|{
                let key=format!("comparison:{n}");
                ensure!(get::<Value>(c,&key)?.is_none(),"comparison cannot be replaced");
                put(c,&key,&result)?;
                if !result.matches {
                    put(c,&format!("gate:dispute:{n}"),&format!("E{n} live and Old Faithful replay disagree. Promotion and retirement frozen."))?;
                }
                event(c,Some(n),if result.matches{"corroborated"}else{"disputed"},&result)
            })?;
            changed = true;
        }
        if let Some(p) = self.prepare.take()? {
            let n = p.staged.epoch;
            if let Some(r) = runtime
                && r.release
                    .tip
                    .as_ref()
                    .is_some_and(|g| g.live_delivery && g.capture_sha256 == cap.pin.sha256)
                && !db.paused()?
                && r.cfg.assigned.contains(&n)
                && snapshot_ok(db, &r.cfg)?
                && !disputed(&db.conn, n)?
            {
                r.check_binding(db)?;
                r.cfg.ownership.verify()?;
                let seal = get::<Value>(&db.conn, &format!("tip_closed:{n}"))?
                    .context("lost live closure")?;
                ensure!(
                    seal["archive_sha256"] == p.original.sha256
                        && seal["bytes"] == p.original.bytes
                        && seal["terminal_slot"] == p.original.terminal_slot
                        && replay::Identity::from(&fs::symlink_metadata(&p.original.path)?)
                            == p.original.identity
                        && replay::Identity::from(&fs::symlink_metadata(&p.staged.path)?)
                            == p.staged.identity,
                    "live closure changed during handoff"
                );
                let mut e = db.epoch(n)?;
                let plan = plan_for(db, &r.cfg, &e)?;
                ensure!(
                    e.phase == Phase::Reconcile
                        && e.attempt == p.attempt
                        && e.profile == PROFILE
                        && e.operation.is_none()
                        && e.owner.is_none()
                        && !e.held
                        && !e.imported
                        && e.inventory == "missing"
                        && e.status.is_none()
                        && plan.archive_path() == p.staged.path
                        && plan.reader.as_ref() == Some(&p.reader)
                        && ready_for_dispatch(db, &e)?
                        && orphan_request(&db.conn, n)?.is_none()
                        && !handoff::reserved(db, n)?,
                    "changed live candidate"
                );
                e.archive_bytes = p.original.bytes;
                e.transition(
                    Phase::LocalChecks,
                    "Rooted archive closed, independent PoH and plugin checks pending",
                )?;
                db.transaction(|c|{
                    let proof=evidence(c,n,"live_handoff",&json!({"original":p.original,"copy":p.staged,"plan":cap.cfg.plan,"reader":p.reader}))?;
                    put(c,&format!("archive:{n}"),&p.staged)?;
                    put(c,&format!("live_archive:{n}"),&p.original)?;
                    put(c,&format!("cleanup:{n}:{}",e.attempt),&proof)?;
                    record(c,&mut e,"live_candidate")
                })?;
                changed = true;
            }
        }
        if db.paused()? || !settled {
            return Ok(changed);
        }
        let authorized = runtime.filter(|r| {
            r.release
                .tip
                .as_ref()
                .is_some_and(|g| g.capture_sha256 == cap.pin.sha256)
        });
        if self.early.ready() && cap.cfg.spool.is_some() {
            Self::next_early(db, cap, authorized, &mut self.early)?;
        }
        let Some(r) = authorized else {
            return Ok(changed);
        };
        r.check_binding(db)?;
        let grant = r.release.tip.as_ref().unwrap();
        r.cfg.ownership.verify()?;
        let intake = Intake::load(&db.conn, &db.config)?;
        if !snapshot_ok(db, &r.cfg)? {
            return Ok(changed);
        }
        // Advance even if an earlier epoch is missing its reviewed inputs.
        let start = self.cursor + 1;
        for &n in r
            .cfg
            .assigned
            .range(start..)
            .chain(r.cfg.assigned.range(..start))
        {
            if !cap.plan.contains(n) || !intake.includes(n) || disputed(&db.conn, n)? {
                continue;
            }
            let mut e = db.epoch(n)?;
            if self.comparison.ready()
                && let Some(tool) = &cap.cfg.comparator
                && get::<Value>(&db.conn, &format!("comparison:{n}"))?.is_none()
                && let Some(a) = get::<replay::Archive>(&db.conn, &format!("live_archive:{n}"))?
                && let Some(b) = get::<replay::Archive>(&db.conn, &format!("tip_audit:{n}"))?
            {
                let tool = tool.clone();
                self.comparison.start(move || {
                    a.receipt.validate()?;
                    b.receipt.validate()?;
                    ensure!(
                        sha(fs::read(&a.receipt.path)?) == a.receipt.sha256
                            && sha(fs::read(&b.receipt.path)?) == b.receipt.sha256,
                        "changed comparison receipt"
                    );
                    comparison::compare_pinned(&tool, &a.receipt.path, &b.receipt.path, n)
                });
            }
            if self.prepare.ready()
                && grant.live_delivery
                && e.phase == Phase::Reconcile
                && !e.held
                && !e.imported
                && e.owner.is_none()
                && e.operation.is_none()
                && e.status.is_none()
                && e.inventory == "missing"
                && (e.attempt == 0 || e.profile == PROFILE)
                && (r.cfg.replay.reader.is_some() || r.cfg.replay.readers.contains_key(&n))
                && get::<Value>(&db.conn, &format!("tip_closed:{n}"))?.is_some()
                && orphan_request(&db.conn, n)?.is_none()
                && !handoff::reserved(db, n)?
            {
                self.cursor = n;
                if !ready_for_dispatch(db, &e)? {
                    continue;
                }
                let p = r.cfg.plan(n)?;
                ensure!(p.node == cap.cfg.node, "different capture executable");
                let reader = p.reader.clone().context("missing live reader")?;
                reader.validate()?;
                r2::Bound {
                    path: reader.path.clone(),
                    sha256: reader.sha256.clone(),
                }
                .read()?;
                e.snapshot_bytes = p.snapshot.size;
                e.profile = PROFILE.into();
                allocate(db, &mut e)?;
                let dest = plan_for(db, &r.cfg, &e)?.archive_path();
                let receipt = cap.plan.receipt(n);
                let digest = cap.cfg.plan.sha256.clone();
                let floor = cap.cfg.disk_floor.max(limits.floor).saturating_add(disk);
                self.prepare.start(move || {
                    let original = p.live_archive(&receipt, &digest)?;
                    let staged = copy_to_store(&original, &dest, floor)?;
                    Ok(Prepared {
                        original,
                        staged,
                        attempt: e.attempt,
                        reader,
                    })
                });
            }
        }
        Ok(changed)
    }
    fn next_early(
        db: &State,
        cap: &Capture,
        authority: Option<&routes::Runtime>,
        work: &mut Work<Early>,
    ) -> Result<()> {
        let spool = cap.cfg.spool.as_ref().unwrap().clone();
        let live = get::<capture::Status>(&db.conn, "capture_progress")?;
        let intake = Intake::load(&db.conn, &db.config)?;
        for n in cap.plan.first_epoch
            ..=db
                .config
                .last
                .min(cap.plan.last_epoch.unwrap_or(crate::tip::MAX_EPOCH))
        {
            if !intake.includes(n)
                || disputed(&db.conn, n)?
                || get::<Value>(&db.conn, &format!("live_retirement:{n}"))?.is_some()
            {
                continue;
            }
            let e = db.epoch(n)?;
            if e.imported
                || e.held
                || (e.attempt > 0 && e.profile != PROFILE)
                || !matches!(
                    e.phase,
                    Phase::Reconcile | Phase::LocalChecks | Phase::Landed
                )
            {
                continue;
            }
            let remote = match authority {
                Some(r)
                    if r.release.tip.as_ref().is_some_and(|g| g.early_access)
                        && r.cfg.assigned.contains(&n)
                        && snapshot_ok(db, &r.cfg)?
                        && early_allowed(db, n)? =>
                {
                    Some(r)
                }
                _ => None,
            };
            let key = if remote.is_some() {
                "early_remote"
            } else {
                "early"
            };
            let prior = get::<Value>(&db.conn, &format!("{key}:{n}"))?.unwrap_or_default();
            if prior["complete"] == true {
                continue;
            }
            let (path, end, checksum) = if cap.plan.receipt(n).try_exists()? {
                let data = capture::small(&cap.plan.receipt(n))?;
                let path = cap.plan.output.join(format!("epoch-{n}.jet"));
                ensure!(
                    data["schema"] == "jetstreamer-live-epoch-v1"
                        && data["epoch"] == n
                        && data["plan_sha256"] == cap.cfg.plan.sha256
                        && data["archive_path"] == json!(path),
                    "different early closure"
                );
                (
                    path,
                    (n + 1) * crate::tip::SLOTS - 1,
                    Some(
                        data["archive_sha256"]
                            .as_str()
                            .context("unsealed live receipt")?
                            .to_owned(),
                    ),
                )
            } else if let Some(s) = &live
                && s.epoch == n
                && s.flushed_bytes > 0
                && s.flushed_bytes > prior["bytes"].as_u64().unwrap_or_default()
            {
                (
                    cap.plan.output.join(format!("epoch-{n}.jet.partial")),
                    s.flushed_slot,
                    None,
                )
            } else {
                continue;
            };
            if fs2::available_space(&spool)? <= cap.cfg.disk_floor {
                bail!("early access disk floor")
            }
            let floor = cap.cfg.disk_floor;
            let permission = remote
                .map(|r| -> Result<_> {
                    r.check_binding(db)?;
                    Ok((
                        db.maintenance()?,
                        r.fence(),
                        r.cfg.destination.clone(),
                        r.release.valid_until,
                    ))
                })
                .transpose()?;
            work.start(move || {
                let progress = progressive::publish_with_floor(&spool, &path, n, end, floor)?;
                if let Some(digest) = checksum {
                    ensure!(
                        progress.as_ref().and_then(|p| p.archive_sha256.as_ref()) == Some(&digest),
                        "closed manifest differs from live producer"
                    );
                }
                if let Some((db, pin, dest, until)) = permission
                    && progress.is_some()
                {
                    let client = r2::LiveR2::from_env(&dest)?;
                    let _lease = executor::publication_lease(&executor::lock_root()?, &dest)?
                        .context("publisher busy")?;
                    let cut = client.inspect(n)?;
                    let row = db.epoch(n)?;
                    if row.phase == Phase::Landed {
                        let proof: String = db.conn.query_row(
                            "SELECT proof FROM landings WHERE epoch=?",
                            [n],
                            |row| row.get(0),
                        )?;
                        ensure!(
                            cut.status.is_none()
                                && landed::compact::matches(
                                    &db.conn,
                                    n,
                                    &serde_json::from_str(&proof)?,
                                    &cut
                                )?,
                            "different published live archive"
                        );
                    } else {
                        ensure!(
                            cut.status.is_none()
                                && cut.pair.archive.is_none()
                                && cut.pair.checksum.is_none(),
                            "destination already occupied"
                        );
                    }
                    let progress = progressive::replicate(&spool, n, &client, || {
                        ensure!(
                            now() < until
                                && !db.paused()?
                                && controller(&db.conn)? == Some(db.generation)
                                && early_allowed(&db, n)?
                                && !disputed(&db.conn, n)?,
                            "early grant expired or withdrawn"
                        );
                        let grant = pin.release(&db)?;
                        ensure!(
                            grant.exclusive.contains(&n)
                                && grant.tip.is_some_and(|t| t.early_access),
                            "early publication is no longer approved"
                        );
                        Ok(())
                    })?;
                    return Ok(Early {
                        progress: Some(progress),
                        remote: true,
                    });
                }
                Ok(Early {
                    progress,
                    remote: false,
                })
            });
            break;
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn live_marker_checks_open_inode_owner_length_and_contents() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let marker = tmp.path().join("epoch-1011.jet.sha256");
        let link = tmp.path().join("other");
        let line = r2::checksum_bytes(1011, &sha(b"JET"))?;
        fs::write(&marker, &line)?;
        fs::set_permissions(&marker, fs::Permissions::from_mode(0o400))?;
        let uid = marker.metadata()?.uid();
        check_marker(&marker, &line, uid)?;
        assert!(check_marker(&marker, &line[1..], uid).is_err());
        assert!(check_marker(&marker, &line, uid ^ 1).is_err());
        assert!(check_marker(&marker, &r2::checksum_bytes(1011, &sha(b"other"))?, uid).is_err());
        std::os::unix::fs::symlink(&marker, &link)?;
        assert!(check_marker(&link, &line, uid).is_err());
        fs::hard_link(&marker, tmp.path().join("dup"))?;
        assert!(check_marker(&marker, &line, uid).is_err());
        Ok(())
    }
    #[test]
    fn sealed_stage_survives_retry_without_replacing_or_linking_the_capture() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let dir = tmp.path();
        let source = dir.join("epoch-1011.jet");
        let bytes = b"sealed JET";
        fs::write(&source, bytes)?;
        fs::set_permissions(&source, fs::Permissions::from_mode(0o440))?;
        let managed = dir.join("managed");
        private(&managed)?;
        let target = managed.join("epoch-1011.jet");
        let original = replay::Archive {
            epoch: 1011,
            path: source.clone(),
            bytes: bytes.len() as u64,
            sha256: sha(bytes),
            identity: (&source.metadata()?).into(),
            receipt: replay::Bound {
                path: dir.join("live-1011.json"),
                sha256: sha("receipt"),
            },
            transaction_id: sha("tx"),
            terminal_slot: 1012 * 432000 - 1,
            terminal_blockhash: "a".into(),
            manifest_fingerprint: sha("plan"),
        };
        assert!(copy_to_store(&original, &target, u64::MAX).is_err());
        assert!(!target.exists());
        let first = copy_to_store(&original, &target, 0)?;
        assert_ne!(first.identity.inode, original.identity.inode);
        assert_eq!(first, copy_to_store(&original, &target, 0)?);
        let marker = target.with_extension("jet.sha256");
        assert_eq!(marker.metadata()?.mode() & 0o7777, 0o400);
        fs::set_permissions(&marker, fs::Permissions::from_mode(0o600))?;
        assert!(copy_to_store(&original, &target, 0).is_err());
        fs::set_permissions(&marker, fs::Permissions::from_mode(0o400))?;
        assert_eq!(
            fs::read(target.with_extension("jet.sha256"))?,
            r2::checksum_bytes(1011, &sha(bytes))?
        );
        fs::set_permissions(&target, fs::Permissions::from_mode(0o600))?;
        fs::write(&target, b"broken JET")?;
        fs::set_permissions(&target, fs::Permissions::from_mode(0o440))?;
        assert!(copy_to_store(&original, &target, 0).is_err());
        assert_eq!(fs::read(&target)?, b"broken JET");
        assert_eq!(fs::read(&source)?, bytes);
        Ok(())
    }
}
