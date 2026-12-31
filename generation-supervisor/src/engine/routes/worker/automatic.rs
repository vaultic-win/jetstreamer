//! Enroll a preapproved worker through the same release path as bind.
//! No retry grant, epoch transition or publication is issued here.
mod reuse;
use super::*;
use crate::recovery::lane::{Offer, offer};
use std::os::unix::fs::PermissionsExt;

const KIND: &str = "qualified_worker_release";

fn seal(dir: &Path, value: &impl Serialize) -> Result<r2::Bound> {
    let bytes = serde_json::to_vec(value)?;
    let pin = r2::Bound {
        path: dir.join(format!("{}.json", sha(&bytes))),
        sha256: sha(&bytes),
    };
    private(dir)?;
    if !pin.path.try_exists()? {
        publish(&pin.path, &bytes)?;
    }
    let f = File::options()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(&pin.path)?;
    let m = f.metadata()?;
    ensure!(
        m.uid() == unsafe { libc::geteuid() }
            && matches!(m.mode() & 0o7777, 0o400 | 0o600)
            && m.is_file()
            && m.nlink() == 1
            && m.len() == bytes.len() as u64
            && pin.read()? == bytes,
        "unsafe release material"
    );
    if m.mode() & 0o7777 == 0o600 {
        f.set_permissions(fs::Permissions::from_mode(0o400))?;
        f.sync_all()?;
    }
    let final_stamp = pin.path.symlink_metadata()?;
    ensure!(
        final_stamp.ino() == m.ino()
            && final_stamp.dev() == m.dev()
            && final_stamp.mode() & 0o7777 == 0o400
            && pin.read()? == bytes,
        "worker release changed"
    );
    Ok(pin)
}

// A recovered controller may lack the disposable Git checkout from the
// merge. Accept an exact build only with this ticket's own controller record.
// A proposal, a sibling's adoption, or a later branch head cannot substitute.
pub(crate) fn includes(db: &State, n: u64, fix: &WorkerRepair, review: &str) -> Result<bool> {
    let mut q = db.conn.prepare(
        "SELECT e.sha,e.data,a.seq FROM evidence e JOIN events a ON a.epoch=e.epoch
         AND a.kind=e.kind AND a.data=json_quote(e.sha)
         WHERE e.epoch=? AND e.kind=? ORDER BY a.seq DESC",
    )?;
    let mut rows = q.query(params![n, KIND])?;
    while let Some(row) = rows.next()? {
        let raw: String = row.get(1)?;
        ensure!(
            sha(&raw) == row.get::<_, String>(0)?,
            "changed worker enrollment"
        );
        let receipt: Value = serde_json::from_str(&raw)?;
        if receipt["review"] == review
            && receipt["worker"] == sha(serde_json::to_vec(fix)?)
            && receipt["campaign"] == db.config.id.to_string()
            && receipt["epoch"] == n
            && receipt["merge"] == fix.source_revision
            && ["policy", "tests", "binding", "previous"]
                .iter()
                .all(|k| receipt[k].as_str().is_some_and(|s| repair::digest(s, 64)))
            && db.conn.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM events WHERE epoch IS NULL AND kind='release_bound'
             AND data=? AND seq>?)",
                params![
                    serde_json::to_string(&receipt["binding"])?,
                    row.get::<_, i64>(2)?
                ],
                |r| r.get(0),
            )?
        {
            return Ok(true);
        }
    }
    Ok(false)
}

fn clear(db: &State, r: &Runtime, p: &WorkerPolicy, stop: &AtomicBool) -> Result<bool> {
    let c = &db.conn;
    if stop.load(Ordering::SeqCst)
        || db.paused()?
        || get::<bool>(c, "drain")?.unwrap_or(false)
        || get::<bool>(c, "report_pending")?.unwrap_or(false)
        || get::<String>(c, "approved_runtime")?.is_some()
        || ["publication", "binding", "recovery"].iter().any(|k| {
            !matches!(
                get::<Option<String>>(c, &format!("gate:{k}")),
                Ok(None | Some(None))
            )
        })
        || now() >= p.valid_until
        || !snapshot_ok(db, &r.cfg)?
        || controller(c)? != Some(db.generation)
        || get::<i64>(c, "follow")? != Some(db.generation)
        || get::<i64>(c, "lane-agent-generation")? != Some(db.generation)
    {
        return Ok(false);
    }
    for file in fs::read_dir(&db.dir)? {
        if file?
            .file_name()
            .as_encoded_bytes()
            .starts_with(b"request-")
        {
            return Ok(false);
        }
    }
    Ok(true)
}

fn target(db: &State, cfg: &Config, p: &WorkerPolicy, n: u64) -> Result<String> {
    let id = open_ticket(db, n)?;
    let e = db.epoch(n)?;
    let job = get::<Value>(&db.conn, &format!("repair:{id}"))?.unwrap_or_default();
    ensure!(
        p.allows(n, now())
            && !cfg.replay.worker_repairs.contains_key(&n)
            && e.phase == Phase::Repair
            && !e.held
            && !e.imported
            && e.owner.is_none()
            && e.operation.is_none()
            && e.landed.is_none()
            && e.inventory == "missing"
            && job["ready"].is_null()
            && job["running"] != db.generation
            && ready_for_dispatch(db, &e)?,
        "repair target {n} is no longer available"
    );
    // Active campaigns keep status journals until landing. Verify the
    // original publication and physical drain without retiring either.
    r2::export_predecessor(db, &e)?;
    ensure!(
        dispatch::observed_source_clear(db, &cfg.destination, &e)?,
        "occupied repair destination"
    );
    Ok(id)
}

pub(crate) fn additions(
    db: &State,
    original: &Config,
    active: &Release,
    p: &WorkerPolicy,
    proposal: &Offer,
) -> Result<(Config, Release)> {
    ensure!(
        active.worker_policy.as_ref() == Some(p),
        "different repair policy"
    );
    p.validate(original, active)?;
    // Reconstruct the approved members under the same evidence as the
    // originating build, including the single-ticket comparison rule.
    ensure!(
        offer(db, original, p)?.as_ref() == Some(proposal),
        "repair reviews or eligibility changed"
    );
    let mut cfg = original.clone();
    let mut grant = active.clone();
    let sender = grant.trace_sender.as_mut().context("missing sender")?;
    ensure!(
        !proposal.reviews.is_empty()
            && (proposal.reviews.contains_key(&proposal.source)
                || proposal.agreement.is_some()
                    && cfg
                        .replay
                        .worker_repairs
                        .get(&proposal.source)
                        .is_some_and(|prior| prior.worker == proposal.image
                            && prior.source_revision == proposal.revision
                            && prior.base_worker_sha256 == p.base_worker_sha256))
            && (proposal.reviews.len() == 1 || proposal.agreement.is_some()),
        "missing independent reviews"
    );
    for &n in proposal.reviews.keys() {
        let id = target(db, &cfg, p, n)?;
        let fix = diagnostic::qualify_worker(
            db,
            n,
            &id,
            &proposal.image,
            &proposal.revision,
            &p.base_worker_sha256,
        )?;
        cfg.replay.worker_repairs.insert(n, fix.clone());
        sender.worker_repairs.insert(n, fix);
    }
    Ok((cfg, grant))
}

fn validate(db: &State, r: &Runtime, pin: &Binding, prior: &Binding) -> Result<(Config, Release)> {
    r.check_binding(db)?;
    require_adopted(&db.conn, &prior.config.sha256)?;
    r.cfg.ownership.verify()?;
    let next = pin.config()?;
    let grant = reviewed(db, &next)?;
    running_renewal(db, &r.cfg, &r.release, &next, &grant)?;
    Ok((next, grant))
}

// A tested merge and a worker that produced a verified landing have
// different evidence. They share the release lock, probes and adoption.
enum Proposal {
    Build(Offer),
    Reuse(reuse::Offer),
}

impl Proposal {
    fn select(db: &State, r: &Runtime, policy: &WorkerPolicy) -> Result<Option<Self>> {
        if let Some(proposal) = offer(db, &r.cfg, policy)? {
            return Ok(Some(Self::Build(proposal)));
        }
        Ok(reuse::select(db, &r.cfg, &r.release, policy)?.map(Self::Reuse))
    }

    fn image(&self) -> &replay::Bound {
        match self {
            Self::Build(build) => &build.image,
            Self::Reuse(offer) => &offer.source.fix.worker,
        }
    }

    fn prepare(&self, db: &State, r: &Runtime, policy: &WorkerPolicy) -> Result<(Config, Release)> {
        match self {
            Self::Build(build) => additions(db, &r.cfg, &r.release, policy, build),
            Self::Reuse(offer) => offer.prepare(db, &r.cfg, &r.release, policy),
        }
    }

    fn record(
        &self,
        db: &State,
        next: &Config,
        policy: &WorkerPolicy,
        prior: &Binding,
        pin: &Binding,
    ) -> Result<()> {
        let c = &db.conn;
        let proposal = match self {
            Self::Build(build) => build,
            Self::Reuse(offer) => return offer.record(db, next, policy, prior, pin),
        };
        crate::recovery::lane::retain_build(db, next, policy, proposal, &pin.config.sha256)?;
        for (&n, review) in &proposal.reviews {
            let data = json!({"campaign":db.config.id,"epoch":n,"source":proposal.source,
             "previous":prior.config.sha256,"binding":pin.config.sha256,"policy":policy.digest()?,
             "merge":proposal.revision,"tests":proposal.tests,"agreement":proposal.agreement,
             "review":review,"worker":sha(serde_json::to_vec(&next.replay.worker_repairs[&n])?)});
            let receipt = evidence(c, n, KIND, &data)?;
            event(c, Some(n), KIND, &receipt)?;
        }
        Ok(())
    }
}

pub(in crate::engine) fn advance(db: &State, r: &Runtime, stop: &AtomicBool) -> Result<bool> {
    let Some(policy) = r.release.worker_policy.as_ref() else {
        return Ok(false);
    };
    if !clear(db, r, policy, stop)? {
        return Ok(false);
    }
    let Some(proposal) = Proposal::select(db, r, policy)? else {
        return Ok(false);
    };
    let directory = File::open(&db.dir)?;
    FileExt::try_lock_exclusive(&directory).context("another release bind is in progress")?;
    let prior = r.binding.as_ref().context("missing active binding")?;
    r.check_binding(db)?;
    executable_volume(&db.config.root)?;
    executable_volume(&proposal.image().path)?;
    let (mut next, grant) = proposal.prepare(db, r, policy)?;
    let dir = db.dir.join("qualified-workers");
    next.ownership = seal(&dir, &grant)?;
    let pin = Binding {
        campaign: db.config.id,
        config: seal(&dir, &next)?,
    };
    let (_, checked) = validate(db, r, &pin, prior)?;
    probe_sender(&checked)?;
    let (next, _) = validate(db, r, &pin, prior)?;
    if let Proposal::Reuse(offer) = &proposal {
        offer.check_basis(db, &next)?;
    }
    db.transaction(|_| {
        ensure!(
            clear(db, r, policy, stop)?,
            "repair reviews changed during worker probes"
        );
        let (expected, grant) = proposal.prepare(db, r, policy)?;
        ensure!(
            expected.replay.worker_repairs == next.replay.worker_repairs
                && next.ownership.sha256 == sha(serde_json::to_vec(&grant)?),
            "worker evidence changed"
        );
        proposal.record(db, &next, policy, prior, &pin)
    })?;
    // Before the rename a crash leaves only inactive, content-addressed
    // files. After it, ordinary follow validates and records adoption.
    r.check_binding(db)?;
    ensure!(
        clear(db, r, policy, stop)?,
        "worker release no longer allowed"
    );
    publish_binding(db, &directory, &pin)?;
    Ok(true)
}

#[cfg(test)]
mod tests {
    use super::super::tests::fixture;
    use super::*;

    #[test]
    fn owner_opt_in_is_bounded_by_the_active_range_base_and_lease() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let (cfg, owner, fix) = fixture(dir.path())?;
        assert!(serde_json::to_value(&owner)?.get("worker_policy").is_none());
        let p = WorkerPolicy {
            first: 290,
            only_epochs: None,
            allow_retired_comparisons: false,
            allow_landed_workers: false,
            last: 291,
            base_revision: "1".repeat(40),
            base_worker_sha256: fix.base_worker_sha256.clone(),
            valid_until: owner.valid_until,
        };
        p.validate(&cfg, &owner)?;
        assert!(p.allows(290, p.valid_until - 1));
        assert!(!p.allows(291, p.valid_until));
        assert!(!p.allows(292, now()));
        for i in 0..11 {
            let mut changed = p.clone();
            let mut active = owner.clone();
            let mut current = cfg.clone();
            match i {
                0 => changed.first = 292,
                1 => changed.last = u64::MAX,
                2 => changed.base_revision = "0".repeat(40),
                3 => changed.base_worker_sha256 = sha("foreign"),
                4 => changed.valid_until += 1,
                5 => changed.valid_until = 0,
                6 => active.trace_sender = None,
                7 => {
                    active.exclusive.remove(&290);
                }
                8 => {
                    current.assigned.remove(&291);
                }
                9 => {
                    active.transfers.insert(290, cfg.rules.clone());
                }
                _ => changed.base_revision = "A".repeat(40),
            }
            assert!(changed.validate(&current, &active).is_err(), "case {i}");
        }
        Ok(())
    }

    #[test]
    fn explicit_epochs_preserve_holes_and_require_each_owners_permission() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let (mut cfg, mut owner, fix) = fixture(dir.path())?;
        let selected = [274, 282, 294, 300];
        cfg.assigned = selected.into_iter().chain([290]).collect();
        owner.exclusive = cfg.assigned.clone();
        let mut wire = json!({
            "first":274,"last":300,"base_revision":"1".repeat(40),
            "base_worker_sha256":fix.base_worker_sha256,"valid_until":owner.valid_until
        });
        let dense: WorkerPolicy = serde_json::from_value(wire.clone())?;
        assert_eq!(serde_json::to_value(&dense)?, wire);
        for flag in ["allow_retired_comparisons", "allow_landed_workers"] {
            let mut explicit = wire.clone();
            explicit[flag] = json!(false);
            let off: WorkerPolicy = serde_json::from_value(explicit.clone())?;
            assert_eq!(off.digest()?, dense.digest()?);
            assert_eq!(serde_json::to_value(&off)?, wire);
            explicit[flag] = json!(true);
            let on: WorkerPolicy = serde_json::from_value(explicit.clone())?;
            assert_ne!(on.digest()?, dense.digest()?);
            assert_eq!(serde_json::to_value(&on)?, explicit);
            for bad in [Value::Null, json!(1), json!("true"), json!([])] {
                explicit[flag] = bad;
                assert!(serde_json::from_value::<WorkerPolicy>(explicit.clone()).is_err());
            }
        }
        assert!(dense.validate(&cfg, &owner).is_err());
        wire["only_epochs"] = json!(selected);
        let p: WorkerPolicy = serde_json::from_value(wire.clone())?;
        p.validate(&cfg, &owner)?;
        assert_ne!(dense.digest()?, p.digest()?);
        assert_eq!(serde_json::to_value(&p)?, wire);
        for n in 201..=301 {
            assert_eq!(p.allows(n, now()), selected.contains(&n));
            assert!(!p.allows(n, p.valid_until));
        }
        for n in selected {
            let mut one = owner.clone();
            one.exclusive.remove(&n);
            assert!(p.validate(&cfg, &one).is_err());
            let mut changed = cfg.clone();
            changed.assigned.remove(&n);
            assert!(p.validate(&changed, &owner).is_err());
            one = owner.clone();
            one.transfers.insert(n, cfg.rules.clone());
            assert!(p.validate(&cfg, &one).is_err());
        }
        for bad in [
            Value::Null,
            json!([]),
            json!([274, 274, 300]),
            json!([274, 297, 300]),
            json!([274, 294, 282, 300]),
            json!([282, 300]),
            json!([274, 294]),
            json!([274, 282, 301]),
            json!([274, "282", 300]),
        ] {
            wire["only_epochs"] = bad;
            if let Ok(changed) = serde_json::from_value::<WorkerPolicy>(wire.clone()) {
                assert!(changed.validate(&cfg, &owner).is_err(), "{wire}");
            }
        }
        Ok(())
    }

    #[test]
    fn staged_config_is_immutable_single_link_and_restartable() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let dir = tmp.path().join("private");
        let body = json!({"pin":sha("fixture")});
        let config = seal(&dir, &body)?;
        let m = config.path.symlink_metadata()?;
        assert_eq!(m.mode() & 0o777, 0o400);
        assert_eq!(seal(&dir, &body)?, config);
        assert_eq!(m.ino(), config.path.symlink_metadata()?.ino());
        let alias = dir.join("other");
        fs::hard_link(&config.path, &alias)?;
        assert!(seal(&dir, &body).is_err());
        fs::remove_file(&alias)?;
        fs::set_permissions(&config.path, fs::Permissions::from_mode(0o600))?;
        fs::write(&config.path, b"mismatch")?;
        assert!(seal(&dir, &body).is_err());
        assert_eq!(fs::read(&config.path)?, b"mismatch");
        fs::rename(&config.path, &alias)?;
        std::os::unix::fs::symlink(&alias, &config.path)?;
        assert!(seal(&dir, &body).is_err());
        Ok(())
    }

    #[test]
    fn exact_enrollment_requires_later_controller_adoption_and_own_ticket() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let (_, _, fix) = fixture(tmp.path())?;
        let db = State::open(
            &tmp.path().join("state"),
            Some(Campaign::new(node()?, 290, 291, tmp.path().join("work"))?),
            true,
        )?;
        let c = &db.conn;
        let review = sha("review");
        let pin = sha("release");
        let data = json!({"review":review,"worker":sha(serde_json::to_vec(&fix)?),
           "epoch":290,"campaign":db.config.id,"merge":fix.source_revision,
           "policy":sha("policy"),"binding":pin,"tests":sha("tests"),"previous":sha("prior")});
        let digest = evidence(c, 290, KIND, &data)?;
        event(c, None, "release_bound", &pin)?;
        event(c, Some(290), KIND, &digest)?;
        assert!(!includes(&db, 290, &fix, &review)?);
        event(c, None, "release_bound", &pin)?;
        assert!(includes(&db, 290, &fix, &review)?);
        assert!(!includes(&db, 291, &fix, &review)?);
        assert!(!includes(&db, 290, &fix, &sha("other"))?);
        let mut changed = fix.clone();
        changed.ticket_sha256 = sha("other");
        assert!(!includes(&db, 290, &changed, &review)?);
        c.execute("UPDATE evidence SET data='{}' WHERE kind=?", [KIND])?;
        assert!(includes(&db, 290, &fix, &review).is_err());
        Ok(())
    }
}
