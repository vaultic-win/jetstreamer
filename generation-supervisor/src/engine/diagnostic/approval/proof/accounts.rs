//! A fresh A6 will acquire and restore its own snapshot. No A5 accounts
//! database or index is an input. Even a committed handback does not remove
//! them. A second approval must name the exact inventory under exclusive
//! custody, and a crash blocks normal startup until the cursor is settled.
use super::*;
use storage::{CacheCursor, SweepPlan};

const KEY: &str = "proof-cache:1000:5";
const START: &str = "proof_accounts_removing";
const END: &str = "proof_accounts_removed";
const SCHEMA: &str = "generation-supervisor-proof-cache-approval-v1";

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
    fn check(&self, expected: &Plan, now: i64) -> Result<()> {
        ensure!(
            self.schema == SCHEMA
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
}

fn summary(s: &Subject) -> Value {
    json!({"cache":s.cache,"operation":s.operation,"retry":s.retry,"drain":s.drain,
        "inventory":s.inventory,"remaining_target_names":0,
        "artifact_released":false,"status_retired":false,"replay_started":false})
}

fn journal(c: &Connection) -> Result<Option<Journal>> {
    let j = get::<Journal>(c, KEY)?;
    let mut expected = vec![];
    if let Some(j) = &j {
        ensure!(
            j.cursor.plan == j.subject.inventory
                && j.subject.cache == ARTIFACTS[1]
                && j.subject.operation.to_string() == OPERATION
                && j.subject.drain == DRAIN
                && j.subject.predecessor == PREDECESSOR,
            "wrong account retirement journal"
        );
        expected.push((START.to_string(), serde_json::to_string(&json!(j.subject))?));
        if j.cursor.finished() {
            expected.push((
                END.to_string(),
                serde_json::to_string(&summary(&j.subject))?,
            ));
        }
    }
    let mut q = c.prepare(
        "SELECT kind,data FROM events WHERE epoch=? AND kind IN (?,?) ORDER BY seq LIMIT 3",
    )?;
    let actual = q
        .query_map(params![N, START, END], |r| {
            Ok((r.get::<_, String>(0)?, r.get::<_, String>(1)?))
        })?
        .collect::<rusqlite::Result<Vec<_>>>()?;
    ensure!(actual == expected, "unmatched A5 account retirement events");
    Ok(j)
}

pub(crate) fn checked_cache_journal(c: &Connection) -> Result<()> {
    ensure!(
        journal(c)?.is_none_or(|j| j.cursor.finished()),
        "finish the reviewed A5 account sweep before starting the coordinator"
    );
    Ok(())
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
    if journal(c)?.is_none() {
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
        cache: ARTIFACTS[1],
        operation: Uuid::parse_str(OPERATION)?,
        drain: DRAIN.into(),
        predecessor: PREDECESSOR.into(),
        inventory,
    };
    let previous_cursor = if let Some(old) = prior {
        ensure!(
            old.subject == s && !old.cursor.finished(),
            "changed or finished A5 account retirement"
        );
        Some(sha(serde_json::to_vec(old)?))
    } else {
        None
    };
    Ok(Plan {
        schema: "generation-supervisor-proof-cache-plan-v1".into(),
        generation,
        subject: s,
        previous_cursor,
    })
}

pub fn plan_proof_cache(path: &Path, handback: &r2::Bound) -> Result<Value> {
    maintenance(path, handback, None)
}

pub fn retire_proof_cache(path: &Path, approval: &r2::Bound) -> Result<Value> {
    let doc: Approval = serde_json::from_slice(&approval.read()?)?;
    maintenance(path, &doc.plan.subject.handback, Some((approval, &doc)))
}

fn planned(c: &Connection, plan: &Plan) -> Result<()> {
    ensure!(c.query_row::<bool,_,_>(
        "SELECT count(*)=1 AND max(data)=? FROM events WHERE epoch=? AND kind='proof_accounts_plan' AND json_extract(data,'$.generation')=?",
        params![serde_json::to_string(plan)?,N,plan.generation], |r|r.get(0))?,
        "missing or ambiguous account inventory receipt");
    Ok(())
}

// Match the replay guardian's local execution locks, including controllers
// using another state directory. The exact A5 order has no private tail.
fn execution_locks(root: &Path, operation: &Path) -> Result<[File; 3]> {
    let ops = operation.parent().context("missing operations directory")?;
    Ok([
        lock(&operation.join("run.lock"))?,
        lock(&root.join(format!("executing-{N}.lock")))?,
        lock(&ops.join(format!("epoch-{N}.lock")))?,
    ])
}

fn maintenance(
    path: &Path,
    handback: &r2::Bound,
    approval: Option<(&r2::Bound, &Approval)>,
) -> Result<Value> {
    let directory = File::open(path)?;
    FileExt::try_lock_exclusive(&directory).context("another binding change")?;
    let review: Review = serde_json::from_slice(&handback.read()?)?;
    let mut locks = vec![];
    let db = State::open_checked(path, None, true, |db| {
        let (_, r, retry) = checked(db, handback, &review)?;
        locks = leases(db, &r.destination)?;
        let prior = journal(&db.conn)?;
        ensure!(
            prior.as_ref().is_none_or(|j| !j.cursor.finished()),
            "A5 scratch already retired"
        );
        if let Some((pin, a)) = approval {
            pin.verify()?;
            planned(&db.conn, &a.plan)?;
            a.check(
                &plan(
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
    let (cfg, r, retry) = checked(&db, handback, &review)?;
    let storage = locked(&db, &review.observation)?;
    let _mutation = landed::local_mutation_lock()?;
    let (order, result, _) = retirement::terminal_with_store(&db, N, 5, &ARTIFACTS, &storage)?;
    ensure!(order.plan.private_tail.is_none(), "unexpected A5 tail");
    let _execution = execution_locks(&executor::lock_root()?, &order.dir)?;
    recheck_held(&db, &review.observation, &storage)?;
    let mut prior = journal(&db.conn)?;
    let Some((pin, a)) = approval else {
        // On interruption carry forward only the original reviewed inventory.
        // The next sweep must prove the surviving suffix against this cursor.
        let inventory = if let Some(old) = &prior {
            old.subject.inventory.clone()
        } else {
            storage.inspect_proof_cache(&order, result.observed)?
        };
        ensure!(
            inventory.accounts > 0 && inventory.indexes > 0 && inventory.allocated > 0,
            "no disposable A5 account set"
        );
        checked(&db, handback, &review)?;
        recheck_held(&db, &review.observation, &storage)?;
        let p = plan(
            &db,
            handback,
            &retry,
            inventory,
            prior.as_ref(),
            db.generation,
        )?;
        db.transaction(|c| {
            ensure!(get::<Journal>(c, KEY)? == prior, "changed A5 cursor");
            event(c, Some(N), "proof_accounts_plan", &p)?;
            planned(c, &p)
        })?;
        return Ok(serde_json::to_value(p)?);
    };
    let expected = plan(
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
        a.check(&expected, now())?;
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
    let mut first = true;
    let done = storage.sweep_proof_cache(
        &order,
        result.observed,
        &s.inventory,
        old.as_ref(),
        a.issued_at..a.valid_until.min(r.valid_until),
        fence,
        |cursor| {
            fence()?;
            ensure!(cursor.plan == s.inventory, "wrong account cursor");
            if cursor.finished() {
                checked(&db, handback, &review)?;
                recheck_held(&db, &review.observation, &storage)?;
                fence()?;
            }
            let next = Journal {
                subject: s.clone(),
                cursor: cursor.clone(),
            };
            db.transaction(|c| {
                ensure!(
                    get::<Journal>(c, KEY)? == prior,
                    "changed account sweep journal"
                );
                if prior.is_none() {
                    event(c, Some(N), START, &json!(s))?;
                }
                if first {
                    event(
                        c,
                        Some(N),
                        "proof_accounts_approval",
                        &json!({"approval":pin,"generation":db.generation,"plan":expected}),
                    )?;
                }
                put(c, KEY, &next)?;
                if cursor.finished() {
                    event(c, Some(N), END, &summary(s))?;
                }
                Ok(())
            })?;
            first = false;
            prior = Some(next);
            Ok(())
        },
    )?;
    checked_cache_journal(&db.conn)?;
    ensure!(
        done.finished() && prior.is_some_and(|v| v.cursor == done),
        "incomplete A5 account sweep"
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

    fn fixture() -> Result<(Connection, Plan)> {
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
        assert!(planned(&c, &p).is_err());
        event(&c, Some(N), "proof_accounts_plan", &p)?;
        planned(&c, &p)?;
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
            assert!(planned(&c, &v).is_err());
        }
        event(&c, Some(N), "proof_accounts_plan", &p)?;
        assert!(planned(&c, &p).is_err());
        Ok(())
    }

    #[test]
    fn separate_account_only_authority_expires_and_pins_previous_cursor() -> Result<()> {
        let (_, p) = fixture()?;
        let mut a = Approval {
            schema: SCHEMA.into(),
            plan: p.clone(),
            issued_at: 100,
            valid_until: 3700,
            remove_only_disposable_accounts_and_indexes: true,
            retain_snapshot_bank_output_and_evidence: true,
        };
        a.check(&p, 100)?;
        for t in [99, 3700, 3701] {
            assert!(a.check(&p, t).is_err());
        }
        let mut v = serde_json::to_value(&a)?;
        v["production_release"] = json!(true);
        assert!(serde_json::from_value::<Approval>(v).is_err());
        a.valid_until += 1;
        assert!(a.check(&p, 100).is_err());
        a.valid_until -= 1;
        a.retain_snapshot_bank_output_and_evidence = false;
        assert!(a.check(&p, 100).is_err());
        a.retain_snapshot_bank_output_and_evidence = true;
        a.remove_only_disposable_accounts_and_indexes = false;
        assert!(a.check(&p, 100).is_err());
        a.remove_only_disposable_accounts_and_indexes = true;
        a.plan.previous_cursor = Some(sha("cursor"));
        assert!(a.check(&p, 100).is_err());
        Ok(())
    }

    #[test]
    fn partial_journal_blocks_controller_until_matching_completion() -> Result<()> {
        let (c, p) = fixture()?;
        checked_cache_journal(&c)?;
        let s = &p.subject;
        event(&c, Some(N), START, &json!(s))?;
        assert!(checked_cache_journal(&c).is_err());
        let mut j = json!({"subject":s,"cursor":{"plan":s.inventory,"remaining":1,"directories":[null,null,null,null],
          "first_changed":null,"prefixes":[{"hash":s.inventory.targets,"partial":false,"touched":0}]}});
        put(&c, KEY, &j)?;
        assert!(checked_cache_journal(&c).is_err());
        j["cursor"]["remaining"] = json!(0);
        put(&c, KEY, &j)?;
        assert!(checked_cache_journal(&c).is_err());
        event(&c, Some(N), END, &summary(s))?;
        checked_cache_journal(&c)?;
        j["subject"]["predecessor"] = json!(sha("changed"));
        put(&c, KEY, &j)?;
        assert!(checked_cache_journal(&c).is_err());
        Ok(())
    }
}
