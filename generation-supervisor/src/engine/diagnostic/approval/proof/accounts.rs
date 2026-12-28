//! A new replay will acquire and restore its own snapshot. A separate
//! approval names the disposable accounts under exclusive custody. Keep
//! each incident's authorization, receipts and restart cursor independent.
use super::*;
use crate::engine::interruption::accounts as interrupted;
use storage::{CacheCursor, SweepPlan};
#[path = "vote_cache.rs"]
mod vote_cache;
pub(crate) use vote_cache::checked_vote_journal;
pub use vote_cache::{plan_vote_cache, retire_vote_cache};

#[derive(Clone, Copy)]
pub(in crate::engine) enum Incident {
    Vote,
    Proof,
    Interrupted,
}

pub(in crate::engine) struct Policy {
    pub key: &'static str,
    pub start: &'static str,
    pub end: &'static str,
    pub planned: &'static str,
    pub approved: &'static str,
    pub plan_schema: &'static str,
    pub approval_schema: &'static str,
    pub cache: Uuid,
    pub operation: &'static str,
    pub predecessor: &'static str,
    pub drain: fn(&Connection) -> Result<String>,
}

const PROOF: Policy = Policy {
    key: "proof-cache:1000:5",
    start: "proof_accounts_removing",
    end: "proof_accounts_removed",
    planned: "proof_accounts_plan",
    approved: "proof_accounts_approval",
    plan_schema: "generation-supervisor-proof-cache-plan-v1",
    approval_schema: "generation-supervisor-proof-cache-approval-v1",
    cache: ARTIFACTS[1],
    operation: OPERATION,
    predecessor: PREDECESSOR,
    drain: |_| Ok(DRAIN.into()),
};

impl Incident {
    fn policy(self) -> &'static Policy {
        match self {
            Self::Vote => &vote_cache::POLICY,
            Self::Proof => &PROOF,
            Self::Interrupted => &interrupted::POLICY,
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Subject {
    campaign: Uuid,
    boot: String,
    epoch_version: u64,
    handback: r2::Bound,
    retry: String,
    cache: Uuid,
    operation: Uuid,
    drain: String,
    predecessor: String,
    inventory: SweepPlan,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    generation: i64,
    subject: Subject,
    previous_cursor: Option<String>,
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Approval {
    schema: String,
    plan: Plan,
    issued_at: i64,
    valid_until: i64,
    remove_only_disposable_accounts_and_indexes: bool,
    retain_snapshot_bank_output_and_evidence: bool,
}

impl Approval {
    fn check(&self, policy: &Policy, expected: &Plan, now: i64) -> Result<()> {
        ensure!(
            self.schema == policy.approval_schema
                && self.plan.schema == policy.plan_schema
                && self.plan.generation > 0
                && self.plan.subject.inventory.accounts > 0
                && self.plan.subject.inventory.indexes > 0
                && self.plan.subject.inventory.allocated > 0
                && self.issued_at > 0
                && self.issued_at <= now
                && now < self.valid_until
                && self.valid_until - self.issued_at <= 3600
                && self.remove_only_disposable_accounts_and_indexes
                && self.retain_snapshot_bank_output_and_evidence
                && expected == &self.plan,
            "changed, expired or missing account-only approval"
        );
        Ok(())
    }
}

#[derive(Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Journal {
    subject: Subject,
    cursor: CacheCursor,
    // A5 and A6 have their own frozen journal encodings.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    vote_approvals: Vec<String>,
}

fn summary(s: &Subject) -> Value {
    json!({"cache":s.cache,"operation":s.operation,"retry":s.retry,"drain":s.drain,
        "inventory":s.inventory,"remaining_target_names":0,
        "artifact_released":false,"status_retired":false,"replay_started":false})
}

fn journal(c: &Connection, policy: &Policy) -> Result<Option<Journal>> {
    let j = get::<Journal>(c, policy.key)?;
    let mut expected = vec![];
    if let Some(j) = &j {
        ensure!(
            j.cursor.plan == j.subject.inventory
                && j.subject.cache == policy.cache
                && j.subject.operation.to_string() == policy.operation
                && j.subject.drain == (policy.drain)(c)?
                && j.subject.predecessor == policy.predecessor,
            "wrong account retirement journal"
        );
        expected.push((
            policy.start.to_string(),
            serde_json::to_string(&json!(j.subject))?,
        ));
        if j.cursor.finished() {
            expected.push((
                policy.end.to_string(),
                serde_json::to_string(&summary(&j.subject))?,
            ));
        }
    }
    let mut q = c.prepare(
        "SELECT kind,data FROM events WHERE epoch=? AND kind IN (?,?) ORDER BY seq LIMIT 3",
    )?;
    let actual = q
        .query_map(params![N, policy.start, policy.end], |r| {
            Ok((r.get::<_, String>(0)?, r.get::<_, String>(1)?))
        })?
        .collect::<rusqlite::Result<Vec<_>>>()?;
    ensure!(actual == expected, "unmatched account retirement events");
    if policy.key == vote_cache::POLICY.key {
        vote_cache::approvals(c, j.as_ref())?;
    } else {
        ensure!(
            j.as_ref().is_none_or(|x| x.vote_approvals.is_empty()),
            "foreign Vote approvals"
        );
    }
    Ok(j)
}

pub(crate) fn checked_cache_journal(c: &Connection) -> Result<()> {
    Incident::Proof.check_journal(c)
}

impl Incident {
    pub(in crate::engine) fn check_journal(self, c: &Connection) -> Result<()> {
        ensure!(
            journal(c, self.policy())?.is_none_or(|j| j.cursor.finished()),
            "finish {} before starting the coordinator",
            self.policy().key
        );
        Ok(())
    }
}

fn checked(db: &State, pin: &r2::Bound, doc: &Review) -> Result<(Config, Release, String)> {
    let c = &db.conn;
    offline(db)?;
    pin.verify()?;
    let (cfg, r) = routes::ticket_config(db, &doc.replacement)?;
    // The old approval is spent. Check its historical scope and the live
    // replacement separately. Only a new inventory approval authorizes I/O.
    doc.check(&doc.observation, doc.issued_at)?;
    confirmed(db, None, doc, &cfg)?;
    let e = db.epoch(N)?;
    let retry = repair::pending_retry(c, N)?.context("missing A6 dispatch")?;
    let review = sha(serde_json::to_vec(doc)?);
    // A new sweep needs its entire approval window in addition to replay headroom.
    // An interrupted one must be settled before the controller can be restarted
    // to renew. It still requires a fresh approval and current ownership.
    if journal(c, &PROOF)?.is_none() {
        ensure!(
            r.valid_until.saturating_sub(now())
                >= i64::try_from(cfg.limits.runtime(Phase::Warmup))?.saturating_add(125 + 3600),
            "insufficient ownership window for sweep and replay"
        );
    }
    let event_data = json!({"review":review,"pin":pin,"retry":retry});
    ensure!(
        e.inventory=="missing" && e.snapshot_bytes==BYTES && e.archive_bytes==0
        && e.landed.is_none() && !e.delivery_complete() && ready_for_dispatch(db,&e)?
        && !handoff::reserved(db,N)? && !handoff::queued(db,N)?
        && repair::active(db)==0 && corroborate::pending(c)?.is_none()
        && !get::<bool>(c,"drain")?.unwrap_or(false)
        && get::<i64>(c,"follow")?.is_some_and(|g|g>0 && g<=db.generation)
        && get::<String>(c,"mode")?.as_deref()==Some("execute")
        && get::<String>(c,"approved_config")?.as_ref()==Some(&doc.replacement.sha256)
        && get::<String>(c,"approved_runtime")?==Some(cfg.runtime_hash(&r)?)
        && get::<Gcloud>(c,"gcloud")?.is_some_and(|g|auth::personal(&g.account))
        && get::<u32>(c,"gcloud_failures")?.unwrap_or_default()==0
        && get::<i64>(c,"gcloud_retry")?.unwrap_or_default()<=now()
        && r.valid_until > now()
        && c.query_row::<bool,_,_>("SELECT count(*)=1 FROM events a JOIN events b ON a.epoch=b.epoch
            WHERE a.epoch=? AND a.kind='restore_reviewed' AND a.data=?
            AND b.kind='restore_binding_complete' AND b.data=? AND a.seq<b.seq
            AND NOT EXISTS(SELECT 1 FROM effects WHERE epoch=a.epoch AND json_extract(spec,'$.attempt')>5)",
            params![N,serde_json::to_string(&event_data)?,serde_json::to_string(&doc.replacement.sha256)?],|r|r.get(0))?,
        "requires the stopped, settled A5 handback before A6 allocation"
    );
    for key in [
        "capture_binding",
        "capture_range",
        "capture_reservation",
        "capture_intent",
        "capture_owner",
    ] {
        ensure!(
            get::<Value>(c, key)?.is_none(),
            "concurrent live assignment"
        );
    }
    check_assignments(
        &storage::explain(c, &db.config.node)?,
        &doc.observation.history,
        &ARTIFACTS,
        doc.observation.operation,
    )?;
    cfg.verify_inputs(db)?;
    Ok((cfg, r, retry))
}

fn plan(
    policy: &Policy,
    db: &State,
    pin: &r2::Bound,
    retry: &str,
    inventory: SweepPlan,
    prior: Option<&Journal>,
    generation: i64,
) -> Result<Plan> {
    let s = Subject {
        campaign: db.config.id,
        boot: boot()?,
        epoch_version: db.epoch(N)?.version,
        handback: pin.clone(),
        retry: retry.into(),
        cache: policy.cache,
        operation: Uuid::parse_str(policy.operation)?,
        drain: (policy.drain)(&db.conn)?,
        predecessor: policy.predecessor.into(),
        inventory,
    };
    let previous_cursor = if let Some(old) = prior {
        ensure!(
            old.subject == s && !old.cursor.finished(),
            "changed or finished account retirement"
        );
        Some(sha(serde_json::to_vec(old)?))
    } else {
        None
    };
    Ok(Plan {
        schema: policy.plan_schema.into(),
        generation,
        subject: s,
        previous_cursor,
    })
}

pub fn plan_proof_cache(path: &Path, handback: &r2::Bound) -> Result<Value> {
    Incident::Proof.inventory(path, handback)
}

pub fn retire_proof_cache(path: &Path, approval: &r2::Bound) -> Result<Value> {
    Incident::Proof.retire(path, approval)
}

impl Incident {
    pub(in crate::engine) fn inventory(self, path: &Path, handback: &r2::Bound) -> Result<Value> {
        maintenance(self, path, handback, None)
    }

    pub(in crate::engine) fn retire(self, path: &Path, approval: &r2::Bound) -> Result<Value> {
        let doc: Approval = serde_json::from_slice(&approval.read()?)?;
        maintenance(
            self,
            path,
            &doc.plan.subject.handback,
            Some((approval, &doc)),
        )
    }
}

fn planned(c: &Connection, policy: &Policy, plan: &Plan) -> Result<()> {
    ensure!(c.query_row::<bool,_,_>(
        "SELECT count(*)=1 AND max(data)=? FROM events WHERE epoch=? AND kind=? AND json_extract(data,'$.generation')=?",
        params![serde_json::to_string(plan)?,N,policy.planned,plan.generation], |r|r.get(0))?,
        "missing or ambiguous account inventory receipt");
    Ok(())
}

// Match the replay guardian's local execution locks, including controllers
// using another state directory. None of these orders may have a private tail.
pub(in crate::engine) fn execution_locks(root: &Path, operation: &Path) -> Result<[File; 3]> {
    let ops = operation.parent().context("missing operations directory")?;
    let path = operation.join("run.lock");
    // The original guardian's own lock is retained evidence. A missing
    // lock must not become a newly created, apparently intact file.
    let run = if operation
        .file_name()
        .and_then(|s| s.to_str())
        .is_some_and(|s| s == interrupted::POLICY.operation || s == vote_cache::POLICY.operation)
    {
        let file = OpenOptions::new()
            .read(true)
            .write(true)
            .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
            .open(&path)?;
        let m = file.metadata()?;
        ensure!(
            m.is_file()
                && m.nlink() == 1
                && m.len() == 0
                && m.uid() == unsafe { libc::geteuid() }
                && m.mode() & 0o7777 == 0o600,
            "different interrupted guardian lock"
        );
        FileExt::try_lock_exclusive(&file).context("interrupted guardian still owns its lock")?;
        file
    } else {
        lock(&path)?
    };
    Ok([
        run,
        lock(&root.join(format!("executing-{N}.lock")))?,
        lock(&ops.join(format!("epoch-{N}.lock")))?,
    ])
}

fn maintenance(
    incident: Incident,
    path: &Path,
    handback: &r2::Bound,
    approval: Option<(&r2::Bound, &Approval)>,
) -> Result<Value> {
    let directory = File::open(path)?;
    FileExt::try_lock_exclusive(&directory).context("another binding change")?;
    let policy = incident.policy();
    // A5 was retired before A6. Both the A6 sweep and the later A4
    // contingency require the committed A6 review and pending A7 grant.
    let proof: Option<Review> = match incident {
        Incident::Proof => Some(serde_json::from_slice(&handback.read()?)?),
        Incident::Interrupted | Incident::Vote => None,
    };
    let check = |db: &State| match &proof {
        Some(review) => checked(db, handback, review),
        None => {
            let current = interrupted::checked(db, handback, journal(&db.conn, policy)?.is_none())?;
            if matches!(incident, Incident::Vote) {
                vote_cache::prerequisites(&db.conn, handback, &current.2)?;
            }
            Ok(current)
        }
    };
    let mut locks = vec![];
    let db = State::open_checked(path, None, true, |db| {
        let (_, r, retry) = check(db)?;
        locks = leases(db, &r.destination)?;
        let prior = journal(&db.conn, policy)?;
        ensure!(
            prior.as_ref().is_none_or(|j| !j.cursor.finished()),
            "account scratch already retired"
        );
        if let Some((pin, a)) = approval {
            pin.verify()?;
            planned(&db.conn, policy, &a.plan)?;
            a.check(
                policy,
                &plan(
                    policy,
                    db,
                    handback,
                    &retry,
                    a.plan.subject.inventory.clone(),
                    prior.as_ref(),
                    db.generation,
                )?,
                now(),
            )?;
        }
        Ok(())
    })?;
    let (cfg, r, retry) = check(&db)?;
    let storage = match &proof {
        Some(review) => locked(&db, &review.observation)?,
        None => interrupted::locked(&db)?,
    };
    let _mutation = landed::local_mutation_lock()?;
    let (order, observed) = match &proof {
        Some(_) => {
            let (order, result, _) =
                retirement::terminal_with_store(&db, N, 5, &ARTIFACTS, &storage)?;
            (order, result.observed)
        }
        None if matches!(incident, Incident::Vote) => vote_cache::held(&db, &storage)?,
        None => interrupted::held(&db, handback, &storage)?,
    };
    ensure!(order.plan.private_tail.is_none(), "unexpected private tail");
    let _execution = execution_locks(&executor::lock_root()?, &order.dir)?;
    let recheck = || match &proof {
        Some(review) => recheck_held(&db, &review.observation, &storage),
        None if matches!(incident, Incident::Vote) => {
            let (current, end) = vote_cache::held(&db, &storage)?;
            ensure!(
                current.digest()? == order.digest()? && end == observed,
                "changed A4 Vote closure"
            );
            Ok(())
        }
        None => interrupted::recheck(&db, handback, &storage, &order, observed),
    };
    recheck()?;
    let mut prior = journal(&db.conn, policy)?;
    let Some((pin, a)) = approval else {
        // On interruption carry forward only the original reviewed inventory.
        // The next sweep must prove the surviving suffix against this cursor.
        let inventory = if let Some(old) = &prior {
            old.subject.inventory.clone()
        } else {
            storage.inspect_reviewed_cache(&order, observed)?
        };
        ensure!(
            inventory.accounts > 0 && inventory.indexes > 0 && inventory.allocated > 0,
            "no disposable account set"
        );
        check(&db)?;
        recheck()?;
        let p = plan(
            policy,
            &db,
            handback,
            &retry,
            inventory,
            prior.as_ref(),
            db.generation,
        )?;
        db.transaction(|c| {
            ensure!(
                get::<Journal>(c, policy.key)? == prior,
                "changed account cursor"
            );
            event(c, Some(N), policy.planned, &p)?;
            planned(c, policy, &p)
        })?;
        return Ok(serde_json::to_value(p)?);
    };
    let expected = plan(
        policy,
        &db,
        handback,
        &retry,
        a.plan.subject.inventory.clone(),
        prior.as_ref(),
        db.generation - 1,
    )?;
    let s = &expected.subject;
    let binding = sha(fs::read(db.dir.join("execution-binding.json"))?);
    let fence = || -> Result<()> {
        a.check(policy, &expected, now())?;
        ensure!(
            now() < r.valid_until
                && db.paused()?
                && get::<i64>(&db.conn, "generation")? == Some(db.generation)
                && get::<Value>(&db.conn, "controller")?.is_none()
                && sha(fs::read(db.dir.join("execution-binding.json"))?) == binding
                && repair::pending_retry(&db.conn, N)?.as_ref() == Some(&retry),
            "account sweep no longer authorized"
        );
        pin.verify()?;
        handback.verify()?;
        cfg.ownership.verify()
    };
    let old = prior.as_ref().map(|v| v.cursor.clone());
    let approval_event = json!({"approval":pin,"generation":db.generation,"plan":expected});
    let mut vote_approvals = prior
        .as_ref()
        .map(|j| j.vote_approvals.clone())
        .unwrap_or_default();
    if matches!(incident, Incident::Vote) {
        vote_approvals.push(sha(serde_json::to_vec(&approval_event)?));
    }
    let mut first = true;
    let done = storage.sweep_reviewed_cache(
        &order,
        observed,
        &s.inventory,
        old.as_ref(),
        a.issued_at..a.valid_until.min(r.valid_until),
        fence,
        |cursor| {
            fence()?;
            ensure!(cursor.plan == s.inventory, "wrong account cursor");
            if cursor.finished() {
                check(&db)?;
                recheck()?;
                fence()?;
            }
            let next = Journal {
                subject: s.clone(),
                cursor: cursor.clone(),
                vote_approvals: vote_approvals.clone(),
            };
            db.transaction(|c| {
                ensure!(
                    get::<Journal>(c, policy.key)? == prior,
                    "changed account sweep journal"
                );
                if prior.is_none() {
                    event(c, Some(N), policy.start, &json!(s))?;
                }
                if first {
                    event(c, Some(N), policy.approved, &approval_event)?;
                }
                put(c, policy.key, &next)?;
                if cursor.finished() {
                    event(c, Some(N), policy.end, &summary(s))?;
                }
                Ok(())
            })?;
            first = false;
            prior = Some(next);
            Ok(())
        },
    )?;
    incident.check_journal(&db.conn)?;
    ensure!(
        done.finished() && prior.is_some_and(|v| v.cursor == done),
        "incomplete account sweep"
    );
    Ok(summary(s))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn maintenance_refuses_each_live_execution_lock_and_releases_partial_locks() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let root = tmp.path();
        let op = root.join("attempt");
        fs::create_dir(&op)?;
        for path in [
            op.join("run.lock"),
            root.join("executing-1000.lock"),
            root.join("epoch-1000.lock"),
        ] {
            let busy = lock(&path)?;
            assert!(execution_locks(root, &op).is_err());
            drop(busy);
            let held = execution_locks(root, &op)?;
            assert!(lock(&path).is_err());
            drop(held);
            lock(&path)?;
        }
        Ok(())
    }

    #[test]
    fn interrupted_guardian_lock_must_already_exist_and_be_exclusive() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let root = tmp.path();
        let op = root.join(interrupted::POLICY.operation);
        fs::create_dir(&op)?;
        let path = op.join("run.lock");
        assert!(execution_locks(root, &op).is_err());
        assert!(!path.exists());
        let busy = lock(&path)?;
        assert!(execution_locks(root, &op).is_err());
        drop(busy);
        let held = execution_locks(root, &op)?;
        assert!(lock(&path).is_err());
        drop(held);
        fs::hard_link(&path, root.join("alias"))?;
        assert!(execution_locks(root, &op).is_err());
        Ok(())
    }

    pub(super) fn fixture() -> Result<(Connection, Plan)> {
        let c = Connection::open_in_memory()?;
        c.execute_batch("CREATE TABLE settings(k TEXT PRIMARY KEY,v TEXT); CREATE TABLE events(seq INTEGER PRIMARY KEY,at,epoch,kind,data);")?;
        let p = Plan {
            schema: "generation-supervisor-proof-cache-plan-v1".into(),
            generation: 22,
            previous_cursor: None,
            subject: Subject {
                campaign: Uuid::new_v4(),
                boot: "original".into(),
                epoch_version: 7622,
                handback: r2::Bound {
                    path: "/private/review".into(),
                    sha256: sha("handback"),
                },
                retry: sha("grant"),
                cache: ARTIFACTS[1],
                operation: Uuid::parse_str(OPERATION)?,
                drain: DRAIN.into(),
                predecessor: PREDECESSOR.into(),
                inventory: SweepPlan {
                    accounts: 2,
                    indexes: 1,
                    names: 5,
                    allocated: 40960,
                    targets: sha("targets"),
                    preserved: sha("preserved"),
                    directories: sha("dirs"),
                },
            },
        };
        Ok((c, p))
    }
    #[test]
    fn exact_single_generation_census_required() -> Result<()> {
        let (c, p) = fixture()?;
        assert!(planned(&c, &PROOF, &p).is_err());
        event(&c, Some(N), "proof_accounts_plan", &p)?;
        planned(&c, &PROOF, &p)?;
        for change in [
            |v: &mut Plan| v.generation += 1,
            |v: &mut Plan| v.subject.inventory.allocated += 1,
            |v: &mut Plan| v.subject.cache = ARTIFACTS[0],
            |v: &mut Plan| v.subject.epoch_version += 1,
            |v: &mut Plan| v.subject.inventory.preserved = sha("changed"),
            |v: &mut Plan| v.previous_cursor = Some(sha("another")),
        ] {
            let mut v = p.clone();
            change(&mut v);
            assert!(planned(&c, &PROOF, &v).is_err());
        }
        event(&c, Some(N), "proof_accounts_plan", &p)?;
        assert!(planned(&c, &PROOF, &p).is_err());
        Ok(())
    }

    #[test]
    fn separate_account_only_authority_expires_and_pins_previous_cursor() -> Result<()> {
        let (_, p) = fixture()?;
        let mut a = Approval {
            schema: PROOF.approval_schema.into(),
            plan: p.clone(),
            issued_at: 100,
            valid_until: 3700,
            remove_only_disposable_accounts_and_indexes: true,
            retain_snapshot_bank_output_and_evidence: true,
        };
        a.check(&PROOF, &p, 100)?;
        for t in [99, 3700, 3701] {
            assert!(a.check(&PROOF, &p, t).is_err());
        }
        let mut v = serde_json::to_value(&a)?;
        v["production_release"] = json!(true);
        assert!(serde_json::from_value::<Approval>(v).is_err());
        a.valid_until += 1;
        assert!(a.check(&PROOF, &p, 100).is_err());
        a.valid_until -= 1;
        a.retain_snapshot_bank_output_and_evidence = false;
        assert!(a.check(&PROOF, &p, 100).is_err());
        a.retain_snapshot_bank_output_and_evidence = true;
        a.remove_only_disposable_accounts_and_indexes = false;
        assert!(a.check(&PROOF, &p, 100).is_err());
        a.remove_only_disposable_accounts_and_indexes = true;
        a.plan.previous_cursor = Some(sha("cursor"));
        assert!(a.check(&PROOF, &p, 100).is_err());
        Ok(())
    }

    #[test]
    fn interrupted_approval_does_not_transfer_a_proof_plan_or_event() -> Result<()> {
        let (c, original) = fixture()?;
        let policy = Incident::Interrupted.policy();
        let mut current = original.clone();
        current.schema = policy.plan_schema.into();
        current.subject.cache = policy.cache;
        current.subject.operation = Uuid::parse_str(policy.operation)?;
        current.subject.drain = sha("interrupted");
        current.subject.predecessor = policy.predecessor.into();
        current.subject.retry = sha("next retry");
        current.generation = 29;
        event(&c, Some(N), PROOF.planned, &current)?;
        assert!(planned(&c, policy, &current).is_err());
        event(&c, Some(N), policy.planned, &current)?;
        planned(&c, policy, &current)?;
        let mut approval = Approval {
            schema: policy.approval_schema.into(),
            plan: current.clone(),
            issued_at: 500,
            valid_until: 600,
            remove_only_disposable_accounts_and_indexes: true,
            retain_snapshot_bank_output_and_evidence: true,
        };
        approval.check(policy, &current, 500)?;
        assert!(approval.check(policy, &current, 600).is_err());
        assert!(approval.check(&PROOF, &current, 500).is_err());
        for change in [
            |p: &mut Plan| p.subject.cache = ARTIFACTS[1],
            |p: &mut Plan| p.subject.operation = Uuid::parse_str(OPERATION).unwrap(),
            |p: &mut Plan| p.subject.drain = DRAIN.into(),
            |p: &mut Plan| p.subject.predecessor = PREDECESSOR.into(),
            |p: &mut Plan| p.subject.retry = sha("other"),
            |p: &mut Plan| p.subject.inventory.preserved = sha("changed Bank"),
            |p: &mut Plan| p.previous_cursor = Some(sha("old cursor")),
            |p: &mut Plan| p.generation -= 1,
        ] {
            approval.plan = current.clone();
            change(&mut approval.plan);
            assert!(approval.check(policy, &current, 500).is_err());
            assert!(planned(&c, policy, &approval.plan).is_err());
        }
        approval.plan = current;
        approval.schema = PROOF.approval_schema.into();
        assert!(approval.check(policy, &approval.plan, 500).is_err());
        approval.schema = policy.approval_schema.into();
        approval.plan = original;
        assert!(approval.check(policy, &approval.plan, 500).is_err());
        Ok(())
    }

    #[test]
    fn interrupted_journal_requires_its_own_drain_and_paired_events() -> Result<()> {
        let (c, original) = fixture()?;
        let mut subject = original.subject;
        // An isolated journal test can supply a drain digest. The public
        // A6 checks below also require the actual decision and its receipts.
        let policy = Policy {
            drain: |_| Ok(sha("A6 interruption")),
            ..interrupted::POLICY
        };
        interrupted::checked_cache_journal(&c)?;
        subject.cache = policy.cache;
        subject.operation = Uuid::parse_str(policy.operation)?;
        subject.drain = (policy.drain)(&c)?;
        subject.predecessor = policy.predecessor.into();
        event(&c, Some(N), policy.start, &json!(subject))?;
        assert!(interrupted::checked_cache_journal(&c).is_err());
        let mut record = json!({"subject":subject, "cursor":{"plan":subject.inventory,
          "remaining":1,"directories":[null,null,null,null],"first_changed":null,
          "prefixes":[{"hash":subject.inventory.targets,"partial":false,"touched":0}]}});
        put(&c, policy.key, &record)?;
        assert!(!journal(&c, &policy)?.unwrap().cursor.finished());
        checked_cache_journal(&c)?;
        record["cursor"]["remaining"] = json!(0);
        put(&c, policy.key, &record)?;
        assert!(journal(&c, &policy).is_err());
        event(&c, Some(N), policy.end, &summary(&subject))?;
        assert!(journal(&c, &policy)?.unwrap().cursor.finished());
        assert!(interrupted::checked_cache_journal(&c).is_err());
        record["subject"]["drain"] = json!(DRAIN);
        put(&c, policy.key, &record)?;
        assert!(journal(&c, &policy).is_err());
        put(&c, PROOF.key, &record)?;
        assert!(checked_cache_journal(&c).is_err());
        Ok(())
    }

    #[test]
    fn partial_journal_blocks_controller_until_matching_completion() -> Result<()> {
        let (c, p) = fixture()?;
        checked_cache_journal(&c)?;
        let s = &p.subject;
        event(&c, Some(N), PROOF.start, &json!(s))?;
        assert!(checked_cache_journal(&c).is_err());
        let mut j = json!({"subject":s,"cursor":{"plan":s.inventory,"remaining":1,"directories":[null,null,null,null],
          "first_changed":null,"prefixes":[{"hash":s.inventory.targets,"partial":false,"touched":0}]}});
        put(&c, PROOF.key, &j)?;
        assert!(checked_cache_journal(&c).is_err());
        j["cursor"]["remaining"] = json!(0);
        put(&c, PROOF.key, &j)?;
        assert!(checked_cache_journal(&c).is_err());
        event(&c, Some(N), PROOF.end, &summary(s))?;
        checked_cache_journal(&c)?;
        j["subject"]["predecessor"] = json!(sha("changed"));
        put(&c, PROOF.key, &j)?;
        assert!(checked_cache_journal(&c).is_err());
        Ok(())
    }
}
