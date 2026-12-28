//! The A4 vote review is spent. Its immutable evidence identifies only the
//! historical production cache. Require both completed A6 retirements, the
//! current A7 handback and a fresh approval for this inventory.
use super::super::super as vote;
use super::*;
use crate::engine::interruption;

const IDS: [Uuid; 3] = [
    Uuid::from_u128(0x95d0b43d_73d8_4b19_abc2_a38d60e9e642),
    Uuid::from_u128(0xa04a27b2_60a9_4826_86a7_e321bd4f58c2),
    Uuid::from_u128(0x16c3eab5_881a_4aaa_9f38_006606416db1),
];

pub(super) const POLICY: Policy = Policy {
    key: "vote-cache:1000:4",
    start: "vote_accounts_removing",
    end: "vote_accounts_removed",
    planned: "vote_accounts_plan",
    approved: "vote_accounts_approval",
    plan_schema: "generation-supervisor-vote-cache-plan-v1",
    approval_schema: "generation-supervisor-vote-cache-approval-v1",
    cache: IDS[1],
    operation: vote::OPERATION,
    predecessor: "1290b9fbd2d9a85f9188b95b7f02588b25077b389e3b5c2cb6eda9c48d8cafb6",
    drain: |_| Ok(vote_dump::DRAIN.into()),
};

pub fn plan_vote_cache(path: &Path, handback: &r2::Bound) -> Result<Value> {
    Incident::Vote.inventory(path, handback)
}
pub fn retire_vote_cache(path: &Path, approval: &r2::Bound) -> Result<Value> {
    Incident::Vote.retire(path, approval)
}

// Each approved sweep (including a recovery) must follow its own plan.
// An unused plan is harmless. An orphaned or altered approval is not.
pub(super) fn approvals(c: &Connection, saved: Option<&Journal>) -> Result<()> {
    let policy = &POLICY;
    let mut q = c.prepare("SELECT seq,data FROM events WHERE epoch=? AND kind=? ORDER BY seq")?;
    let rows = q.query_map(params![N, policy.approved], |r| {
        Ok((r.get::<_, i64>(0)?, r.get::<_, String>(1)?))
    })?;
    let mut prior_generation = 0;
    let mut previous_seq = 0;
    let mut count = 0;
    for row in rows {
        let (seq, raw) = row?;
        let j = saved.context("orphaned A4 approval")?;
        ensure!(
            j.vote_approvals.get(count) == Some(&sha(&raw)),
            "changed A4 approval"
        );
        let v: Value = serde_json::from_str(&raw)?;
        let p: Plan = serde_json::from_value(v["plan"].clone())?;
        let pin: r2::Bound = serde_json::from_value(v["approval"].clone())?;
        let generation = p
            .generation
            .checked_add(1)
            .context("A4 generation overflow")?;
        ensure!(
            p.subject == j.subject
                && p.schema == policy.plan_schema
                && p.generation > prior_generation
                && v["generation"] == generation
                && pin.path.is_absolute()
                && repair::digest(&pin.sha256, 64)
                && (count == 0) == p.previous_cursor.is_none()
                && p.previous_cursor
                    .as_ref()
                    .is_none_or(|h| repair::digest(h, 64)),
            "foreign A4 inventory or approval generation"
        );
        planned(c, policy, &p)?;
        let plan_seq: i64 = c.query_row(
            "SELECT seq FROM events WHERE epoch=? AND kind=? AND data=?",
            params![N, policy.planned, serde_json::to_string(&p)?],
            |r| r.get(0),
        )?;
        ensure!(previous_seq<plan_seq && plan_seq<seq && c.query_row::<bool,_,_>(
            "SELECT EXISTS(SELECT 1 FROM events WHERE epoch=?1 AND kind=?2 AND seq<?3 AND seq>?4)
             AND NOT EXISTS(SELECT 1 FROM events WHERE epoch=?1 AND kind=?5 AND seq<=?3)",
            params![N,policy.start,seq,if count==0 {plan_seq} else {0},policy.end],|r|r.get(0))?,
            "out-of-order A4 retirement");
        count += 1;
        prior_generation = generation;
        previous_seq = seq;
    }
    ensure!(
        saved.is_none_or(|j| count > 0 && count == j.vote_approvals.len()),
        "incomplete A4 approvals"
    );
    Ok(())
}

pub(crate) fn checked_vote_journal(c: &Connection) -> Result<()> {
    Incident::Vote.check_journal(c)?;
    if let Some(j) = journal(c, &POLICY)? {
        prerequisites(c, &j.subject.handback, &j.subject.retry)?;
    }
    Ok(())
}

pub(super) fn prerequisites(c: &Connection, review: &r2::Bound, retry: &str) -> Result<()> {
    let prior = journal(c, &interrupted::POLICY)?.context("missing A6 account disposal")?;
    ensure!(
        prior.cursor.finished()
            && prior.subject.handback == *review
            && prior.subject.retry == retry
            && interruption::output::removed(c)?,
        "finish both A6 disposals under the same handback before inspecting A4"
    );
    Ok(())
}

fn original(c: &Connection) -> Result<vote::Observation> {
    let prior = retained(c, 4)?;
    let doc: vote::Review = serde_json::from_value(receipt(c, N, "restore_review", VOTE_REVIEW)?)?;
    let o = doc.observation;
    ensure!(
        prior["retry"] == VOTE_RETRY
            && prior["artifacts"] == json!(IDS)
            && receipt(c, N, "lane_retry", VOTE_RETRY)?["grant"]["operator_review"] == VOTE_REVIEW
            && o.attempt == 4
            && o.epoch == N
            && o.artifacts == IDS
            && o.operation.to_string() == POLICY.operation
            && o.order_sha256 == vote_dump::ORDER
            && o.drain_sha256 == vote_dump::DRAIN
            && o.result_sha256 == vote_dump::RESULT
            && o.predecessor_sha256 == POLICY.predecessor
            && o.observed_at == 1798209799
            && o.snapshot_sha256 == SNAPSHOT
            && o.snapshot_bytes == BYTES
            && o.snapshot_identity.inode == 177471516
            && !o.retry_authorized,
        "changed historical A4 Vote handback"
    );
    Ok(o)
}

pub(super) fn held(db: &State, storage: &Store<'_>) -> Result<(Order, i64)> {
    let o = original(&db.conn)?;
    let (order, result, drain) = retirement::terminal_with_store(db, N, 4, &IDS, storage)?;
    ensure!(
        db.config.id == o.campaign
            && order.id == o.operation
            && order.generation == 16
            && order.digest()? == vote_dump::ORDER
            && order.boot == o.boot
            && order.boot == boot()?
            && order.dir == db.dir.join("ops").join(POLICY.operation)
            && matches!(order.action, Action::Replay)
            && order.trace_sender.is_none()
            && order.system_scope.is_some()
            && order.plan.bootstrap_handoff.is_none()
            && order.plan.private_tail.is_none()
            && order.plan.node.sha256 == vote::NODE
            && drain == vote_dump::DRAIN
            && result.observed == o.observed_at
            && result.exit == Some(1)
            && result.owner.iid == vote::INVOCATION
            && !result.owner.remote
            && result.owner.pid == 3212898
            && result.owner.ticks == 101322204
            && result.owner.cgroup == format!("/system.slice/{}", order.unit())
            && !executor::is_live(&result.owner)
            && !Path::new("/sys/fs/cgroup")
                .join(result.owner.cgroup.trim_start_matches('/'))
                .try_exists()?,
        "changed A4 production Vote failure or drain"
    );
    for (pid, start) in [(3212898, 101322204), (3231134, 101507595)] {
        if Path::new("/proc").join(pid.to_string()).try_exists()? {
            ensure!(ticks(pid)? != start, "A4 owner still present");
        }
    }
    vote_dump::PINS.committed(db, &order)?;
    vote_dump::verify(&order.plan.root)?;
    vote::empty_output(&order)?;
    for (name, digest) in [
        ("order.json", vote_dump::ORDER),
        ("result.json", vote_dump::RESULT),
        ("drain.json", vote_dump::DRAIN),
        ("replay-failure.json", vote_dump::FAILURE),
    ] {
        r2::Bound {
            path: order.dir.join(name),
            sha256: digest.into(),
        }
        .verify()?;
    }
    let s = crate::engine::diagnostic::acquired_for_attempt(&db.conn, N, 4, BYTES, &order)?;
    ensure!(
        s.sha256 == SNAPSHOT
            && s.identity == o.snapshot_identity
            && s.identity == (&fs::symlink_metadata(&s.path)?).into(),
        "changed A4 acquisition"
    );
    Ok((order, result.observed))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn approval_never_crosses_attempts_or_replaces_missing_a6() -> Result<()> {
        let (c, mut p) = super::super::tests::fixture()?;
        p.schema = POLICY.plan_schema.into();
        p.generation = 29;
        let s = &mut p.subject;
        s.operation = Uuid::parse_str(POLICY.operation)?;
        s.cache = POLICY.cache;
        s.drain = vote_dump::DRAIN.into();
        s.predecessor = POLICY.predecessor.into();
        assert!(prerequisites(&c, &s.handback, &s.retry).is_err());
        event(&c, Some(N), POLICY.planned, &p)?;
        planned(&c, &POLICY, &p)?;
        let mut doc = Approval {
            schema: POLICY.approval_schema.into(),
            plan: p.clone(),
            issued_at: 400,
            valid_until: 500,
            remove_only_disposable_accounts_and_indexes: true,
            retain_snapshot_bank_output_and_evidence: true,
        };
        doc.check(&POLICY, &p, 410)?;
        assert!(doc.check(&POLICY, &p, 500).is_err());
        for other in [&PROOF, &interrupted::POLICY] {
            assert!(planned(&c, other, &p).is_err());
            assert!(doc.check(other, &p, 410).is_err());
            doc.plan.subject.cache = other.cache;
            assert!(doc.check(&POLICY, &p, 410).is_err());
            doc.plan = p.clone();
        }
        Ok(())
    }
    #[test]
    fn vote_restart_and_landing_require_complete_independent_journals() -> Result<()> {
        let (c, p) = super::super::tests::fixture()?;
        checked_vote_journal(&c)?;
        let mut s = p.subject;
        s.cache = POLICY.cache;
        s.operation = Uuid::parse_str(POLICY.operation)?;
        s.drain = vote_dump::DRAIN.into();
        s.predecessor = POLICY.predecessor.into();
        let p = Plan {
            schema: POLICY.plan_schema.into(),
            generation: 29,
            subject: s.clone(),
            previous_cursor: None,
        };
        let approval = json!({"plan":p,"approval":s.handback,"generation":30});
        event(&c, Some(N), POLICY.planned, &p)?;
        event(&c, Some(N), POLICY.start, &json!(s))?;
        event(&c, Some(N), POLICY.approved, &approval)?;
        assert!(checked_vote_journal(&c).is_err());
        let mut record = json!({"subject":s, "vote_approvals":[sha(serde_json::to_vec(&approval)?)], "cursor":{"plan":s.inventory,
          "remaining":1,"directories":[null,null,null,null],"first_changed":null,
          "prefixes":[{"hash":s.inventory.targets,"partial":false,"touched":0}]}});
        put(&c, POLICY.key, &record)?;
        assert!(checked_vote_journal(&c).is_err());
        record["cursor"]["remaining"] = json!(0);
        put(&c, POLICY.key, &record)?;
        event(&c, Some(N), POLICY.end, &summary(&s))?;
        Incident::Vote.check_journal(&c)?;
        assert!(checked_vote_journal(&c).is_err());
        for key in [POLICY.planned, POLICY.approved] {
            c.execute_batch("SAVEPOINT mutation")?;
            c.execute("DELETE FROM events WHERE kind=?", [key])?;
            assert!(Incident::Vote.check_journal(&c).is_err());
            c.execute_batch("ROLLBACK TO mutation; RELEASE mutation")?;
        }
        c.execute_batch("SAVEPOINT orphan")?;
        c.execute("DELETE FROM settings WHERE k=?", [POLICY.key])?;
        c.execute(
            "DELETE FROM events WHERE kind IN (?,?)",
            [POLICY.start, POLICY.end],
        )?;
        assert!(Incident::Vote.check_journal(&c).is_err());
        c.execute_batch("ROLLBACK TO orphan; RELEASE orphan")?;
        record["subject"]["drain"] = json!(vote_dump::RESULT);
        put(&c, POLICY.key, &record)?;
        assert!(Incident::Vote.check_journal(&c).is_err());
        Ok(())
    }
}
