//! Independent Old Faithful replay of an already landed rooted epoch.
//! Its orders use the ordinary guardian and lane lock, but never enter
//! production effects, publication, artifact retirement or the epoch FSM.
use super::*;
use crate::tip::capture::Reservation;

const ACTIVE: &str = "tip_audit_job";
fn key(n: u64) -> String {
    format!("tip_audit_run:{n}")
}

/// One durable cursor per epoch. Retain the live binding and the separately
/// approved backfill reader even after a subsequent release supersedes either.
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Run {
    id: Uuid,
    live: replay::Archive,
    plan: ReplayPlan,
    revision: String,
    capture: String,
    directory: (u64, u64),
    closed: Vec<Closed>,
}
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Flight {
    order: Order,
    spec: String,
    prior: String,
    ownership: r2::Bound,
}
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Closed {
    flight: Flight,
    result: ResultFile,
    drain: String,
}

fn workspace(db: &State, n: u64, id: Uuid) -> PathBuf {
    db.config
        .root
        .join("tip-audits")
        .join(n.to_string())
        .join(format!("attempt-{id}"))
}
fn ops(db: &State) -> PathBuf {
    db.dir.join("tip-audit-ops")
}

fn directory_id(path: &Path) -> Result<(u64, u64)> {
    let m = storage::local::private_root(path)?.metadata()?;
    Ok((m.dev(), m.ino()))
}
fn create_workspace(db: &State, plan: &ReplayPlan) -> Result<(u64, u64)> {
    use std::os::unix::fs::DirBuilderExt;
    let parent = plan.root.parent().context("audit epoch directory")?;
    private(&db.config.root.join("tip-audits"))?;
    private(parent)?;
    fs::DirBuilder::new().mode(0o700).create(&plan.root)?;
    // The guardian checks available_space(output_dir) even on the probe.
    private(&plan.output_dir())?;
    private(&plan.cache_path())?;
    private(&ops(db))?;
    File::open(parent)?.sync_all()?;
    File::open(&plan.root)?.sync_all()?;
    directory_id(&plan.root)
}

fn success(r: &ResultFile) -> bool {
    r.exit == Some(0) && r.safe && r.error.is_none() && r.replay_failure.is_none()
}
impl Run {
    fn settled(&self) -> bool {
        self.closed.len() >= 3 || self.closed.iter().any(|c| !success(&c.result))
    }
    fn next(&self, c: &Connection) -> Result<Action> {
        let login = || get::<Gcloud>(c, "gcloud")?.context("audit needs an enrolled SDK user");
        ensure!(!self.settled(), "audit is closed");
        Ok(match self.closed.as_slice() {
            [] => Action::Probe(login()?),
            [probe] => {
                let data = &probe.result.result;
                self.plan.accept_preflight(&serde_json::to_vec(data)?)?;
                Action::Download(login()?, data.clone())
            }
            [_, download] => {
                self.snapshot(&download.result.result)?;
                Action::Replay
            }
            _ => bail!("invalid audit stage"),
        })
    }
    fn snapshot(&self, doc: &Value) -> Result<()> {
        let proof = self.snapshot_proof(doc)?;
        ensure!(
            replay::Identity::from(&fs::symlink_metadata(&proof.path)?) == proof.identity,
            "audit snapshot identity changed"
        );
        Ok(())
    }
    fn snapshot_proof(&self, doc: &Value) -> Result<replay::FileProof> {
        let proof: replay::FileProof = serde_json::from_value(doc.clone())?;
        ensure!(
            proof.path == self.plan.snapshot_path()
                && proof.bytes == self.plan.snapshot.size
                && proof.identity.length == proof.bytes
                && proof.identity.mode & 0o7777 == 0o400
                && proof.identity.link_count == 1
                && proof.identity.mode & libc::S_IFMT == libc::S_IFREG
                && proof.identity.uid == unsafe { libc::geteuid() }
                && proof.identity.device == self.directory.0,
            "audit snapshot differs from download"
        );
        replay::Bound {
            path: proof.path.clone(),
            sha256: proof.sha256.clone(),
        }
        .validate()?;
        Ok(proof)
    }
    fn validates(&self, flight: &Flight) -> Result<()> {
        let o = &flight.order;
        ensure!(
            !self.settled()
                && flight.spec == o.digest()?
                && flight.prior == sha(serde_json::to_vec(self)?)
                && o.plan == self.plan
                && self.live.epoch == o.plan.epoch
                && replay::modern_epoch(o.plan.epoch)
                && o.plan.reader.is_some()
                && o.plan.storage.is_none()
                && o.plan.private_tail.is_none()
                && o.trace_sender.is_none()
                && match (&o.action, self.closed.as_slice()) {
                    (Action::Probe(_), []) | (Action::Replay, [_, _]) => true,
                    (Action::Download(_, meta), [probe]) => probe.result.result == *meta,
                    _ => false,
                },
            "wrong audit order, phase or evidence chain"
        );
        Ok(())
    }
}

pub(super) fn pending(c: &Connection) -> Result<Option<Order>> {
    let Some(flight) = get::<Flight>(c, ACTIVE)? else {
        return Ok(None);
    };
    let run = get::<Run>(c, &key(flight.order.plan.epoch))?.context("orphaned audit order")?;
    run.validates(&flight)?;
    Ok(Some(flight.order))
}

pub(super) fn using_sdk(c: &Connection) -> Result<bool> {
    Ok(pending(c)?.is_some_and(|o| matches!(o.action, Action::Probe(_) | Action::Download(..))))
}

fn live(db: &State, n: u64) -> Result<Option<replay::Archive>> {
    let e = db.epoch(n)?;
    if !replay::modern_epoch(n)
        || e.phase != Phase::Landed
        || !e.delivery_complete()
        || get::<replay::Archive>(&db.conn, &format!("tip_audit:{n}"))?.is_some()
    {
        return Ok(None);
    }
    let Some(archive) = get::<replay::Archive>(&db.conn, &format!("live_archive:{n}"))? else {
        return Ok(None);
    };
    verify_landing(&db.conn, &e, &archive)?;
    r2::Bound {
        path: archive.receipt.path.clone(),
        sha256: archive.receipt.sha256.clone(),
    }
    .verify()?;
    Ok(Some(archive))
}

pub(super) fn verify_landing(c: &Connection, e: &Epoch, archive: &replay::Archive) -> Result<()> {
    let n = e.epoch;
    let (at, proof): (i64, String) =
        c.query_row("SELECT at,proof FROM landings WHERE epoch=?", [n], |row| {
            Ok((row.get(0)?, row.get(1)?))
        })?;
    let proof: Value = serde_json::from_str(&proof)?;
    let verified =
        get::<Value>(c, &format!("tip_verified:{n}"))?.context("missing live verification")?;
    let closed = get::<Value>(c, &format!("tip_closed:{n}"))?.context("missing live closure")?;
    ensure!(
        e.profile == stream::PROFILE
            && e.landed == Some(at)
            && !e.imported
            && proof["epoch"] == n
            && proof["archive_sha256"] == archive.sha256
            && verified["archive_sha256"] == archive.sha256
            && closed["archive_sha256"] == archive.sha256
            && closed["bytes"] == archive.bytes
            && closed["terminal_slot"] == archive.terminal_slot
            && archive.epoch == n
            && archive.bytes > 0
            && archive.bytes == archive.identity.length
            && archive.transaction_id == archive.receipt.sha256
            && archive.path.file_name() == Some(std::ffi::OsStr::new(&format!("epoch-{n}.jet")))
            && archive.receipt.path == archive.path.with_file_name(format!("live-{n}.json"))
            && e.archive_bytes == archive.bytes,
        "wrong live landing"
    );
    Ok(())
}

fn validate_result(order: &Order, r: &ResultFile) -> Result<()> {
    let actor = &r.owner;
    ensure!(
        r.id == order.id
            && r.spec_sha256 == order.digest()?
            && actor.matched
            && !actor.remote
            && actor.host == order.node
            && actor.boot == order.boot
            && actor.unit == order.unit()
            && actor.pid > 1
            && actor.ticks > 0
            && actor.iid.len() == 32
            && actor.iid.bytes().any(|b| b != b'0')
            && actor.iid.bytes().all(|c| c.is_ascii_hexdigit())
            && Path::new(&actor.exe).is_absolute()
            && order.matches_group(&actor.cgroup)
            && actor.phase == order.action.initial().name()
            && actor.ram == order.memory
            && planner::parse_cpu(&actor.cpus)? == order.cpus.iter().copied().collect()
            && order.issued <= actor.observed
            && actor.observed <= r.observed
            && r.observed <= now(),
        "audit result actor mismatch"
    );
    Ok(())
}

/// Poll the previous activation before considering a new step. A missing
/// handoff or drain deliberately retains both cursor and reservation.
fn poll(db: &State, run: Run, flight: Flight) -> Result<()> {
    run.validates(&flight)?;
    let o = &flight.order;
    ensure!(
        o.dir == ops(db).join(o.id.to_string())
            && o.node == db.config.node
            && o.generation <= db.generation,
        "foreign audit operation"
    );
    let Some((result, archive)) = closure(&run, &flight, o.check()?)? else {
        return Ok(());
    };
    let drain = drain_proof(&run, &flight, &result)?;
    publish(&o.dir.join("drain.json"), &serde_json::to_vec(&drain)?)?;
    db.transaction(|c| commit(c, run, flight, result, archive, &drain))
}

fn drain_proof(run: &Run, flight: &Flight, result: &ResultFile) -> Result<Value> {
    let o = &flight.order;
    Ok(json!({"schema":"generation-supervisor-tip-audit-drain-v1",
        "epoch":o.plan.epoch,"attempt":run.id,"id":o.id,"owner":result.owner,
        "exit":result.exit,"success":success(result),"physically_drained":true,
        "spec_sha256":flight.spec,"result_sha256":sha(serde_json::to_vec(result)?),
        "live_receipt":run.live.receipt,"reader":o.plan.reader,"ownership":flight.ownership,
        "previous":flight.prior}))
}

fn closure(
    run: &Run,
    flight: &Flight,
    check: Check,
) -> Result<Option<(ResultFile, Option<replay::Archive>)>> {
    let o = &flight.order;
    let result = match check {
        Check::Starting | Check::Running(..) | Check::DrainPending => return Ok(None),
        Check::Lost => bail!("audit order {} lost, retained for reconciliation", o.id),
        Check::Closed(result) => *result,
    };
    validate_result(o, &result)?;
    ensure!(
        success(&result) || result.error.is_some(),
        "audit result missing outcome"
    );
    let archive = if success(&result) {
        match &o.action {
            Action::Probe(_) => {
                o.plan
                    .accept_preflight(&serde_json::to_vec(&result.result)?)?;
                None
            }
            Action::Download(..) => {
                run.snapshot(&result.result)?;
                None
            }
            Action::Replay => {
                let a: replay::Archive = serde_json::from_value(result.result.clone())?;
                ensure!(
                    a.receipt.path == o.plan.cache_path().join("agave-receipt.json"),
                    "foreign audit replay receipt"
                );
                o.plan.revalidate_archive(&a)?;
                Some(a)
            }
            _ => bail!("not an audit action"),
        }
    } else {
        None
    };
    Ok(Some((result, archive)))
}

fn commit(
    c: &Connection,
    mut run: Run,
    flight: Flight,
    result: ResultFile,
    archive: Option<replay::Archive>,
    drain: &Value,
) -> Result<()> {
    let n = flight.order.plan.epoch;
    run.validates(&flight)?;
    ensure!(
        get::<Value>(c, ACTIVE)? == Some(serde_json::to_value(&flight)?)
            && get::<Value>(c, &key(n))? == Some(serde_json::to_value(&run)?),
        "superseded audit"
    );
    let pin = evidence(c, n, "tip_audit_drain", drain)?;
    run.closed.push(Closed {
        flight,
        result,
        drain: pin.clone(),
    });
    put(c, &key(n), &run)?;
    if let Some(archive) = archive {
        ensure!(
            get::<Value>(c, &format!("tip_audit:{n}"))?.is_none(),
            "duplicate audit result"
        );
        put(c, &format!("tip_audit:{n}"), &archive)?;
    }
    ensure!(
        c.execute("DELETE FROM settings WHERE k=?", [ACTIVE])? == 1,
        "audit fence lost"
    );
    event(c, Some(n), "tip_audit_drain", &pin)
}

/// Reconstruct the entire successful chain from its durable receipts.
/// Data files are deliberately excluded so a partially completed retirement
/// can resume after a crash. Their identity checks belong to the remover.
pub(super) fn frozen(
    db: &State,
    n: u64,
    live: &replay::Archive,
    audit: &replay::Archive,
) -> Result<(ReplayPlan, (u64, u64), replay::FileProof)> {
    let mut run = get::<Run>(&db.conn, &key(n))?.context("missing audit history")?;
    ensure!(
        n == audit.epoch
            && run.live == *live
            && run.plan.epoch == n
            && run.plan.root == workspace(db, n, run.id)
            && run.directory == directory_id(&run.plan.root)?
            && pending(&db.conn)?.is_none_or(|o| o.plan.epoch != n)
            && get::<replay::Archive>(&db.conn, &format!("tip_audit:{n}"))?.as_ref() == Some(audit)
            && get::<replay::Archive>(&db.conn, &format!("live_archive:{n}"))?.as_ref()
                == Some(live),
        "audit not ready for retirement"
    );
    let proof = completed_chain(&db.conn, &mut run, &ops(db), &db.config.node, audit)?;
    Ok((run.plan, run.directory, proof))
}

fn completed_chain(
    c: &Connection,
    run: &mut Run,
    operations: &Path,
    node: &str,
    audit: &replay::Archive,
) -> Result<replay::FileProof> {
    ensure!(
        run.closed.len() == 3
            && audit.path == run.plan.archive_path()
            && audit.receipt.path == run.plan.cache_path().join("agave-receipt.json")
            && audit.receipt.sha256 == audit.transaction_id,
        "audit replay not closed"
    );
    r2::Bound {
        path: audit.receipt.path.clone(),
        sha256: audit.receipt.sha256.clone(),
    }
    .verify()?;
    history(c, run, operations, node)?;
    ensure!(
        run.closed[2].result.result == serde_json::to_value(audit)?,
        "different audit result"
    );
    run.snapshot_proof(&run.closed[1].result.result)
}

fn history(c: &Connection, run: &mut Run, operations: &Path, node: &str) -> Result<()> {
    for entry in std::mem::take(&mut run.closed) {
        run.validates(&entry.flight)?;
        let o = &entry.flight.order;
        let result = &entry.result;
        validate_result(o, result)?;
        ensure!(
            o.node == node && o.dir == operations.join(o.id.to_string()) && success(result),
            "foreign or unsuccessful audit result"
        );
        let data = serde_json::to_string(&drain_proof(run, &entry.flight, result)?)?;
        let stored: String = c.query_row(
            "SELECT data FROM evidence WHERE epoch=? AND kind='tip_audit_drain' AND sha=?",
            params![run.plan.epoch, entry.drain],
            |row| row.get(0),
        )?;
        ensure!(
            data == stored && sha(&data) == entry.drain,
            "unbound audit drain"
        );
        for (name, digest) in [
            ("drain", entry.drain.clone()),
            ("owner", sha(serde_json::to_vec(&result.owner)?)),
            ("result", sha(serde_json::to_vec(result)?)),
            ("order", entry.flight.spec.clone()),
        ] {
            r2::Bound {
                path: o.dir.join(format!("{name}.json")),
                sha256: digest,
            }
            .verify()?;
        }
        run.closed.push(entry);
    }
    Ok(())
}

#[derive(Default)]
struct Charges {
    busy: BTreeSet<usize>,
    ram: u64,
    disk: u64,
    lanes: usize,
}
impl Charges {
    fn add(&mut self, ram: u64, disk: u64) -> Result<()> {
        self.ram = self.ram.checked_add(ram).context("audit memory overflow")?;
        self.disk = self.disk.checked_add(disk).context("audit disk overflow")?;
        Ok(())
    }
    fn baseline(l: &Limits, reserve: &Reservation) -> Result<Self> {
        let mut this = Self {
            busy: reserve.cpus.iter().copied().collect(),
            ram: l.ram_floor,
            disk: l.floor,
            ..Self::default()
        };
        this.add(reserve.memory, reserve.disk)?;
        this.add(0, l.guard_margin)?;
        Ok(this)
    }
    fn fits(&self, h: &planner::Host, l: &Limits, lanes: usize, memory: u64, disk: u64) -> bool {
        self.lanes < lanes
            && h.map_limit >= l.vm_maps
            && h.ram.checked_sub(self.ram).is_some_and(|v| v >= memory)
            && h.free.checked_sub(self.disk).is_some_and(|v| v >= disk)
    }
}

struct Placement {
    cpus: Vec<usize>,
    memory: u64,
    disk_floor: u64,
    budget: u64,
    runtime: u64,
}

fn request(plan: &ReplayPlan, a: &Action, l: &Limits) -> Result<(u64, u64, u64)> {
    // Existing files already reduce available space. Reserve future growth
    // using the same rolling window as a production replay, never a landed
    // epoch's zero remaining estimate.
    let (memory, budget, runtime) = match a {
        Action::Probe(_) | Action::Download(..) => (
            l.ram_per_lane.min(4 * planner::GIB),
            plan.snapshot
                .size
                .checked_add(l.staging)
                .context("snapshot charge overflow")?,
            l.runtime(a.initial()),
        ),
        Action::Replay => (
            l.ram_per_lane,
            l.guard_margin.max(l.staging),
            l.max_runtime_secs,
        ),
        _ => bail!("unsupported audit phase"),
    };
    Ok((memory, budget, runtime))
}

fn fit(
    db: &State,
    r: &routes::Runtime,
    plan: &ReplayPlan,
    a: &Action,
    reserve: &Reservation,
) -> Result<Option<Placement>> {
    let l = &r.cfg.limits;
    let mut used = Charges::baseline(l, reserve)?;
    used.add(
        0,
        get::<u64>(&db.conn, "storage_overlap_bytes")?.unwrap_or_default(),
    )?;
    if db.conn.query_row(
        "SELECT EXISTS(SELECT 1 FROM settings WHERE k GLOB 'lane-agent:*'
            AND json_extract(v,'$.status')='checking merge' AND json_extract(v,'$.generation')=?)",
        [db.generation],
        |row| row.get::<_, bool>(0),
    )? {
        used.add(MERGE_MEMORY, MERGE_SCRATCH)?;
    }
    let h = planner::host(&db.config.root)?;
    ensure!(h.boot == r.release.boot, "audit boot changed");
    if repair::active(db) > 0 {
        used.add(8 * planner::GIB, l.staging)?;
        if let Some(&cpu) = h.cores.last() {
            used.busy.insert(cpu);
        }
    }
    for e in db.epochs()? {
        if let Some(id) = e.operation {
            let job = effect(db, id)?;
            used.busy.extend(job.cpus);
            used.lanes += 1;
            used.add(job.memory, planner::stage_bytes(&e, l))?;
        } else if e.owner.as_ref().is_some_and(|o| !o.remote)
            && !crate::legacy_exit::idle_claim(db, &e)
        {
            return Ok(None);
        }
        if let Some(owner) = e.owner.filter(|o| !o.remote) {
            used.busy.extend(planner::parse_cpu(&owner.cpus)?);
        }
    }
    let (memory, budget, runtime) = request(plan, a, l)?;
    if !used.fits(&h, l, planner::lane_limit(db, l)?, memory, budget)
        || r.release.valid_until <= now() + runtime as i64 + 125
    {
        return Ok(None);
    }
    let mut cpus = cpu_candidates(&h.cores, &used.busy)?;
    if cpus.len() < l.cpu_per_lane {
        return Ok(None);
    }
    cpus.truncate(l.cpu_per_lane);
    Ok(Some(Placement {
        cpus,
        memory,
        disk_floor: used.disk,
        budget,
        runtime,
    }))
}

fn audit_plan(
    db: &State,
    r: &routes::Runtime,
    n: u64,
    id: Uuid,
    reader: &replay::Bound,
) -> Result<ReplayPlan> {
    let mut plan = r.cfg.plan(n)?;
    ensure!(
        plan.storage.is_none() && plan.private_tail.is_none() && replay::modern_epoch(n),
        "audit requires standalone modern replay"
    );
    plan.reader = Some(reader.clone());
    plan.root = workspace(db, n, id);
    Ok(plan)
}

fn validate_run(
    db: &State,
    r: &routes::Runtime,
    run: &Run,
    reader: &replay::Bound,
    live: &replay::Archive,
) -> Result<()> {
    let grant = r.release.tip.as_ref().context("audit grant missing")?;
    ensure!(
        run.capture == grant.capture_sha256
            && run.revision == r.release.source_revision
            && &run.live == live
            && run.plan == audit_plan(db, r, live.epoch, run.id, reader)?
            && run.directory == directory_id(&run.plan.root)?
            && run.directory.0 == fs::metadata(&db.config.root)?.dev(),
        "audit attempt changed"
    );
    Ok(())
}

pub(super) fn tick(
    db: &State,
    r: &routes::Runtime,
    hash: &str,
    reserve: &Reservation,
) -> Result<()> {
    let active = get::<Flight>(&db.conn, ACTIVE)?;
    let Some(grant) = r.release.tip.as_ref() else {
        ensure!(active.is_none(), "running audit has no current grant");
        return Ok(());
    };
    if active.is_none() && grant.audit_readers.is_empty() {
        return Ok(());
    }
    r.check_binding(db)?;
    r.cfg.ownership.verify()?;
    grant.validate(db, &r.release.exclusive)?;
    if let Some(flight) = active {
        let order = &flight.order;
        let n = order.plan.epoch;
        let reader = grant
            .audit_readers
            .get(&n)
            .context("running audit reader revoked")?;
        ensure!(
            order.image == hash && order.boot == r.release.boot,
            "audit runtime changed"
        );
        let run = get::<Run>(&db.conn, &key(n))?.context("audit cursor missing")?;
        validate_run(
            db,
            r,
            &run,
            reader,
            &live(db, n)?.context("audit landing missing")?,
        )?;
        return poll(db, run, flight);
    }
    if db.paused()?
        || get::<bool>(&db.conn, "drain")?.unwrap_or_default()
        || !snapshot_ok(db, &r.cfg)?
        || get::<bool>(&db.conn, "pressure")?.unwrap_or(false)
        || get::<Option<String>>(&db.conn, "gate:storage")?
            .flatten()
            .is_some()
    {
        return Ok(());
    }
    ensure!(
        crate::tip::capture::reserved(&db.conn)? == *reserve,
        "capture reservation changed"
    );
    let intake = Intake::load(&db.conn, &db.config)?;
    for (&n, reader) in &grant.audit_readers {
        if !intake.includes(n)
            || handoff::reserved(db, n)?
            || !crate::tip::capture::covers(db, n)?
            || !crate::tip::backfill_available(db, n)?
        {
            continue;
        }
        let Some(original) = live(db, n)? else {
            continue;
        };
        let mut run = if let Some(mut run) = get::<Run>(&db.conn, &key(n))? {
            if run.settled() {
                continue;
            }
            validate_run(db, r, &run, reader, &original)?;
            history(&db.conn, &mut run, &ops(db), &db.config.node)?;
            run
        } else {
            let id = Uuid::new_v4();
            Run {
                id,
                live: original,
                plan: audit_plan(db, r, n, id, reader)?,
                revision: r.release.source_revision.clone(),
                capture: grant.capture_sha256.clone(),
                directory: (0, 0),
                closed: vec![],
            }
        };
        if run.closed.len() < 2
            && (get::<Gcloud>(&db.conn, "gcloud")?.is_none()
                || get::<i64>(&db.conn, "gcloud_retry")?.unwrap_or_default() > now())
        {
            continue;
        }
        let action = run.next(&db.conn)?;
        // Don't repeatedly hash executables while no lane can be admitted.
        // Recheck placement after verification, immediately before dispatch.
        if fit(db, r, &run.plan, &action, reserve)?.is_none() {
            continue;
        }
        run.plan.verify_enrollment()?;
        let Some(place) = fit(db, r, &run.plan, &action, reserve)? else {
            continue;
        };
        if run.closed.is_empty() {
            run.directory = create_workspace(db, &run.plan)?;
            ensure!(
                run.directory.0 == fs::metadata(&db.config.root)?.dev(),
                "audit volume differs from fitted disk"
            );
        }
        let id = Uuid::new_v4();
        let order = Order {
            id,
            generation: db.generation,
            system_scope: r.cfg.limits.system_scope.clone(),
            host_ram_floor: r.cfg.limits.scope_ram_floor(),
            attempt: 1,
            plan: run.plan.clone(),
            action,
            node: db.config.node.clone(),
            boot: r.release.boot.clone(),
            dir: ops(db).join(id.to_string()),
            issued: now(),
            cpus: place.cpus,
            memory: place.memory,
            runtime: place.runtime,
            disk_floor: place.disk_floor,
            budget: place.budget,
            image: hash.into(),
            trace_sender: None,
        };
        let flight = Flight {
            spec: order.digest()?,
            prior: sha(serde_json::to_vec(&run)?),
            ownership: r.cfg.ownership.clone(),
            order,
        };
        run.validates(&flight)?;
        db.transaction(|c|{
            ensure!(pending(c)?.is_none() && controller(c)?==Some(db.generation)
                && !db.paused()? && !get::<bool>(c,"drain")?.unwrap_or_default()
                && r.release.valid_until>now()+flight.order.runtime as i64+125,
                "changed audit authority");
            put(c,&key(n),&run)?;
            put(c,ACTIVE,&flight)?;
            event(c,Some(n),"tip_audit_start",&json!({"attempt":run.id,"order":id,
                "phase":flight.order.action.initial(),"reader":reader,"live_receipt":run.live.receipt,
                "ownership":flight.ownership,"spec_sha256":flight.spec,"previous":flight.prior}))
        })?;
        // A failed dispatch is ambiguous. Keep the reservation until a
        // matching, physically drained executor receipt is available.
        return flight.order.dispatch();
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use replay::tests::{audit_fixture, login, metadata};

    fn database() -> Result<Connection> {
        let c = Connection::open_in_memory()?;
        // Intentionally no production effects, epochs, landings or storage.
        c.execute_batch(
            "CREATE TABLE settings(k TEXT PRIMARY KEY, v TEXT);
            CREATE TABLE events(at,epoch,kind,data);
            CREATE TABLE evidence(epoch,kind,sha,data);",
        )?;
        put(&c, "gcloud", &login())?;
        Ok(c)
    }

    fn cursor(p: &ReplayPlan, a: &replay::Archive) -> Result<Run> {
        let mut live = a.clone();
        live.path = p.root.join("live/epoch-1001.jet");
        live.receipt.path = live.path.with_file_name("live-1001.json");
        Ok(Run {
            id: Uuid::new_v4(),
            live,
            plan: p.clone(),
            revision: "1".repeat(40),
            capture: "2".repeat(64),
            directory: directory_id(&p.root)?,
            closed: vec![],
        })
    }
    fn stage(run: &Run, a: Action, ops: &Path) -> Result<Flight> {
        let id = Uuid::new_v4();
        let order = Order {
            id,
            system_scope: None,
            host_ram_floor: None,
            generation: 7,
            attempt: 1,
            plan: run.plan.clone(),
            action: a,
            node: "fixture".into(),
            boot: "boot".into(),
            dir: ops.join(id.to_string()),
            issued: now() - 10,
            cpus: vec![5, 6],
            memory: planner::GIB,
            runtime: 60,
            disk_floor: 100,
            budget: 50,
            image: "b".repeat(64),
            trace_sender: None,
        };
        Ok(Flight {
            spec: order.digest()?,
            prior: sha(serde_json::to_vec(run)?),
            ownership: r2::Bound {
                path: "/prior".into(),
                sha256: "c".repeat(64),
            },
            order,
        })
    }
    fn result(f: &Flight, data: Value) -> ResultFile {
        let o = &f.order;
        let owner = Owner {
            host: o.node.clone(),
            boot: o.boot.clone(),
            unit: o.unit(),
            iid: "a".repeat(32),
            pid: 700,
            ticks: 88,
            cgroup: format!("/user.slice/{}", o.unit()),
            exe: "/supervisor".into(),
            ram: o.memory,
            cpus: "5,6".into(),
            phase: o.action.initial().name().into(),
            observed: o.issued + 1,
            matched: true,
            remote: false,
        };
        ResultFile {
            id: o.id,
            owner,
            spec_sha256: f.spec.clone(),
            exit: Some(0),
            safe: true,
            result: data,
            replay_failure: None,
            bootstrap_parts: None,
            error: None,
            observed: o.issued + 2,
        }
    }

    #[test]
    fn three_phases_survive_restart_and_retirement_without_publication() -> Result<()> {
        let (tmp, p, a, snapshot) = audit_fixture()?;
        let ops = tmp.path().join("ops");
        let c = database()?;
        let key = key(p.epoch);
        put(&c, &key, &cursor(&p, &a)?)?;
        for (i, data) in [
            metadata(&p),
            serde_json::to_value(&snapshot)?,
            serde_json::to_value(&a)?,
        ]
        .into_iter()
        .enumerate()
        {
            let run = get::<Run>(&c, &key)?.unwrap();
            let flight = stage(&run, run.next(&c)?, &ops)?;
            run.validates(&flight)?;
            put(&c, ACTIVE, &flight)?;
            let f = get::<Flight>(&c, ACTIVE)?.unwrap();
            let order = pending(&c)?.unwrap();
            assert_eq!(order.id, f.order.id);
            assert_eq!(using_sdk(&c)?, i < 2);
            assert!(get::<Value>(&c, "tip_audit:1001")?.is_none());
            let bad = result(&f, Value::Null);
            assert!(closure(&run, &f, Check::Closed(Box::new(bad))).is_err());
            let checked = Check::Closed(Box::new(result(&f, data)));
            let (closed, archive) = closure(&run, &f, checked)?.unwrap();
            assert_eq!(archive.is_some(), i == 2);
            let drain = drain_proof(&run, &f, &closed)?;
            assert_eq!(drain["reader"], serde_json::to_value(&p.reader)?);
            assert_eq!(drain["owner"]["unit"], order.unit());
            private(&order.dir)?;
            for (name, bytes) in [
                ("owner", &serde_json::to_vec(&closed.owner)?),
                ("order", &serde_json::to_vec(&order)?),
                ("result", &serde_json::to_vec(&closed)?),
                ("drain", &serde_json::to_vec(&drain)?),
            ] {
                publish(&order.dir.join(format!("{name}.json")), bytes)?;
            }
            commit(&c, run, f, closed, archive, &drain)?;
            assert!(pending(&c)?.is_none());
        }
        let mut run = get::<Run>(&c, &key)?.unwrap();
        assert!(run.next(&c).is_err());
        assert_eq!(
            get::<replay::Archive>(&c, "tip_audit:1001")?,
            Some(a.clone())
        );
        assert_eq!(
            completed_chain(&c, &mut run, &ops, "fixture", &a)?,
            snapshot
        );
        fs::remove_file(&snapshot.path)?;
        fs::remove_dir_all(p.output_dir())?;
        assert_eq!(
            completed_chain(&c, &mut run, &ops, "fixture", &a)?,
            snapshot
        );
        fs::write(
            run.closed[1].flight.order.dir.join("drain.json"),
            b"substitution",
        )?;
        assert!(completed_chain(&c, &mut run, &ops, "fixture", &a).is_err());
        Ok(())
    }

    #[test]
    fn lost_or_unproven_orders_never_release_reservation() -> Result<()> {
        let (tmp, plan, a, _) = audit_fixture()?;
        let c = database()?;
        let run = cursor(&plan, &a)?;
        let f = stage(&run, Action::Probe(login()), tmp.path())?;
        put(&c, ACTIVE, &f)?;
        assert!(pending(&c).is_err());
        put(&c, &key(plan.epoch), &run)?;
        for check in [Check::Starting, Check::DrainPending] {
            assert!(closure(&run, &f, check)?.is_none());
        }
        assert!(closure(&run, &f, Check::Lost).is_err());
        let good = result(&f, metadata(&plan));
        for (field, value) in [
            ("boot", json!("other")),
            ("pid", json!(0)),
            ("iid", json!("abc")),
            ("ticks", json!(0)),
            ("cgroup", json!("/foreign")),
            ("host", json!("other")),
            ("cpus", json!("5,7")),
            ("ram", json!(1)),
            ("phase", json!("different")),
            ("matched", json!(false)),
            ("remote", json!(true)),
        ] {
            let mut data = serde_json::to_value(&good)?;
            data["owner"][field] = value;
            let r = serde_json::from_value(data)?;
            assert!(
                closure(&run, &f, Check::Closed(Box::new(r))).is_err(),
                "{field}"
            );
        }
        assert_eq!(pending(&c)?.unwrap().id, f.order.id);
        let mut failed = result(&f, Value::Null);
        failed.exit = Some(1);
        failed.safe = false;
        failed.error = Some("denied".into());
        let (closed, archive) = closure(&run, &f, Check::Closed(Box::new(failed)))?.unwrap();
        let drain = drain_proof(&run, &f, &closed)?;
        commit(&c, run, f, closed, archive, &drain)?;
        assert!(pending(&c)?.is_none());
        assert!(get::<Run>(&c, &key(plan.epoch))?.unwrap().settled());
        assert!(get::<Value>(&c, "tip_audit:1001")?.is_none());
        Ok(())
    }

    #[test]
    fn wrong_stage_changed_reader_and_snapshot_drift_refused() -> Result<()> {
        let (tmp, p, a, snapshot) = audit_fixture()?;
        let run = cursor(&p, &a)?;
        for action in [Action::Replay, Action::Download(login(), metadata(&p))] {
            assert!(run.validates(&stage(&run, action, tmp.path())?).is_err());
        }
        let mut flight = stage(&run, Action::Probe(login()), tmp.path())?;
        flight.order.cpus = vec![0];
        assert!(run.validates(&flight).is_err());
        flight.order.plan.reader.as_mut().unwrap().sha256 = "9".repeat(64);
        flight.spec = flight.order.digest()?;
        assert!(run.validates(&flight).is_err());
        let doc = serde_json::to_value(&snapshot)?;
        run.snapshot(&doc)?;
        fs::rename(&snapshot.path, tmp.path().join("held"))?;
        fs::write(&snapshot.path, b"snapshot bytes")?;
        assert!(run.snapshot(&doc).is_err());
        Ok(())
    }

    #[test]
    fn audit_requires_matching_closed_verified_and_landed_evidence() -> Result<()> {
        let (_tmp, p, a, _) = audit_fixture()?;
        let live = cursor(&p, &a)?.live;
        let mut e = Epoch::new(p.epoch, 1);
        e.archive_bytes = live.bytes;
        e.profile = stream::PROFILE.into();
        e.landed = Some(2);
        let c = database()?;
        c.execute_batch(
            "CREATE TABLE landings(epoch INTEGER PRIMARY KEY, at INTEGER, proof TEXT);",
        )?;
        let doc = json!({"epoch":live.epoch,"archive_sha256":live.sha256,"bytes":live.bytes,
            "terminal_slot":live.terminal_slot});
        c.execute(
            "INSERT INTO landings VALUES (?,2,?)",
            params![live.epoch, doc.to_string()],
        )?;
        put(&c, "tip_verified:1001", &doc)?;
        assert!(verify_landing(&c, &e, &live).is_err());
        put(&c, "tip_closed:1001", &doc)?;
        verify_landing(&c, &e, &live)?;
        for k in ["tip_closed:1001", "tip_verified:1001"] {
            let mut conflict = doc.clone();
            conflict["archive_sha256"] = json!("f".repeat(64));
            put(&c, k, &conflict)?;
            assert!(verify_landing(&c, &e, &live).is_err());
            put(&c, k, &doc)?;
        }
        c.execute("UPDATE landings SET at=3", [])?;
        assert!(verify_landing(&c, &e, &live).is_err());
        Ok(())
    }

    #[test]
    fn capture_and_other_claims_are_fully_reserved() -> Result<()> {
        let (_tmp, p) = replay::tests::fixture();
        let l = Limits::default();
        let reserve = Reservation {
            cpus: vec![2, 3],
            memory: 11,
            disk: 19,
        };
        let mut used = Charges::baseline(&l, &reserve)?;
        used.add(20, 30)?;
        assert_eq!(used.busy, BTreeSet::from([2, 3]));
        let (ram, budget, runtime) = request(&p, &Action::Replay, &l)?;
        assert_eq!(runtime, l.max_runtime_secs);
        assert_eq!(ram, l.ram_per_lane);
        assert_eq!(budget, l.guard_margin.max(l.staging));
        let (_, size, _) = request(&p, &Action::Download(login(), Value::Null), &l)?;
        assert_eq!(size, p.snapshot.size + l.staging);
        let mut h = planner::Host {
            free: l.floor + l.guard_margin + 49 + budget,
            disk_capacity: None,
            ram: l.ram_floor + 31 + ram,
            cores: vec![],
            map_limit: l.vm_maps,
            boot: "fixture".into(),
        };
        assert!(used.fits(&h, &l, 1, ram, budget));
        h.free -= 1;
        assert!(!used.fits(&h, &l, 1, ram, budget));
        h.free += 1;
        h.ram -= 1;
        assert!(!used.fits(&h, &l, 1, ram, budget));
        h.ram += 1;
        assert!(!used.fits(&h, &l, 0, ram, budget));
        h.map_limit -= 1;
        assert!(!used.fits(&h, &l, 1, ram, budget));
        assert!(used.add(0, u64::MAX).is_err());
        Ok(())
    }
}
