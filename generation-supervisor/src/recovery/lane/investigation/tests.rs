//! Exercise the real queue and durable evidence handoff. Only the model
//! transport is substituted. The closed diagnostic has no RPC target.
use super::super::*;
use crate::{r2, replay};
use std::cell::OnceCell;

struct Case {
    _root: tempfile::TempDir,
    db: State,
    epoch: Epoch,
    ticket: String,
    cfg: engine::Config,
    advisor: agent::Config,
}

impl Case {
    fn new() -> Result<Self> {
        let (root, db, epoch, ticket, _, _, _) = engine::diagnostic::closed_status_fixture()?;
        let n = epoch.epoch;
        let dir = root.path().join("test-release");
        std::fs::create_dir(&dir)?;
        let mut replay = replay::tests::single_epoch(&dir, n);
        replay.reader = Some(replay::Bound {
            path: dir.join("reader"),
            sha256: sha("reader"),
        });
        let pin = |name: &str| json!({"path":dir.join(name),"sha256":sha(name)});
        let cfg: engine::Config = serde_json::from_value(json!({
            "destination":{"account":"1".repeat(32),"bucket":r2::BUCKET,"public_origin":r2::PUBLIC_ORIGIN},
            "assigned":[n],"replay":replay,"ownership":pin("release"),
            "rules":pin("rules"),"uploader":pin("uploader")
        }))?;
        cfg.plan(n)?;
        let advisor = agent::Config {
            revision: "a".repeat(40),
            repo: dir.join("unused-repo"),
            cli: dir.join("unused-cli"),
            cli_hash: sha("test"),
            rule_hash: cfg.rules.sha256.clone(),
            root: dir.join("unused-home"),
            rustfmt: dir.join("unused-formatter"),
        };
        let until = now() + 14_400;
        let replay = diagnostic(&db, n, &ticket)?.unwrap();
        let session = Session {
            decisions: 20,
            turns: 20,
            status: WAITING_FOR_EVIDENCE.into(),
            due: until,
            diagnostic: marker(&replay),
            pace: Some(serde_json::from_value(
                json!({"inputs":sha("i"),"recheck":0,
                "blocked":14,"visited":["replay"],"until":until}),
            )?),
            ..Default::default()
        };
        put(&db.conn, GENERATION, &db.generation)?;
        put(&db.conn, &key(&ticket), &session)?;
        assert!(repair::retry_basis(&db, &cfg, n, &ticket)?.is_none());
        Ok(Self {
            _root: root,
            db,
            epoch,
            ticket,
            cfg,
            advisor,
        })
    }

    fn runtime(&self) -> Option<(&engine::Config, &agent::Config)> {
        Some((&self.cfg, &self.advisor))
    }

    fn reports(&self) -> Result<usize> {
        Ok(self.db.conn.query_row(
            "SELECT count(*) FROM evidence WHERE epoch=? AND kind=?",
            params![self.epoch.epoch, super::KIND],
            |r| r.get(0),
        )?)
    }

    fn unchanged(&self) -> Result<()> {
        let c = &self.db.conn;
        let n = self.epoch.epoch;
        assert_eq!(self.db.epoch(n)?, self.epoch);
        assert!(repair::lane_incident(&self.db, n, &self.ticket)?.is_some());
        assert!(repair::retry_basis(&self.db, &self.cfg, n, &self.ticket)?.is_none());
        let queue = get::<V>(c, &format!("repair:{}", self.ticket))?.unwrap_or_default();
        assert!(queue["ready"].is_null() && queue["handback"].is_null());
        assert_eq!(
            c.query_row::<usize, _, _>(
                "SELECT count(*) FROM effects WHERE epoch=? AND result IS NULL",
                [n],
                |r| r.get(0)
            )?,
            0
        );
        Ok(())
    }

    fn no_start(&self, q: &mut Queue, capacity: usize) -> Result<()> {
        q.poll = 0;
        q.poll_with(&self.db, self.runtime(), capacity, |_, _, _, _, _| {
            panic!("unexpected launch")
        })?;
        assert_eq!(q.len(), 0);
        Ok(())
    }

    // Return a valid answer from a distinct thread. The controller still
    // needs to collect, revalidate and persist it before a primary can see it.
    fn launch(&self) -> Result<(Queue, V)> {
        let mut q = Queue::default();
        let seen = OnceCell::new();
        q.poll_with(&self.db,self.runtime(),1,|n,focus,prompt,review,_| {
            assert_eq!(n,self.epoch.epoch);
            assert!(review.is_none());
            let request=&prompt["request"];
            let task=&request["evidence_task"];
            assert_eq!(request["source_focus"],json!(focus));
            assert!(request.get("second_opinion").is_none());
            assert!(request["retry_basis"].is_null());
            assert_eq!(task["kind"],"trace_history");
            assert_eq!(task["facts"]["prior_findings"],json!([]));
            assert_eq!(task["facts"]["history"]["current"]["state"],"completed");
            assert_eq!(task["facts"]["history"]["production"]["state"],"failed");
            assert_eq!(task["facts"]["release"],json!({
                "worker_enrolled":false,"runtime_assigned":true,
                "diagnostic_closed":true,"correction_offered":false
            }));
            let revision=&self.advisor.revision;
            let reading=json!({"revision":revision,"line":1,"source_sha256":sha("test source"),
                               "excerpt_sha256":sha("test lines")});
            let related=focus.related().first().copied().unwrap_or(match focus {
                Focus::Replay => Focus::Response,
                _ => Focus::Replay,
            });
            let report=json!({
                "epoch":n,"focus":focus,"scope":task["scope"],"kind":task["kind"],
                "revision":revision,"thread":uuid::Uuid::new_v4(),
                "summary":"The comparison completed without a production receipt.",
                "next":"Check the matched worker observation.",
                "pins":{"history_sha256":task["facts"]["history"]["history_sha256"],
                    "release":task["facts"]["release"],"reference":reading,
                    "related_focus":related,"related":reading,"ordered":null,"observer":null}
            });
            assert!(goal::investigate::valid(&report));
            seen.set(report.clone()).unwrap();
            Ok(thread::spawn(move||Ok(Response::Evidence(report))))
        })?;
        assert_eq!(q.len(), 1);
        while !q.jobs[&self.ticket].handle.is_finished() {
            thread::yield_now();
        }
        assert_eq!(self.reports()?, 0);
        Ok((q, seen.into_inner().unwrap()))
    }
}

#[test]
fn blocked_queue_assigns_a_check_then_reopens_primary_on_exact_durable_finding() -> Result<()> {
    let case = Case::new()?;
    let (mut queue, report) = case.launch()?;
    // Leave no capacity for primary work during collection.
    case.no_start(&mut queue, 0)?;
    assert_eq!(case.reports()?, 1);
    case.unchanged()?;
    drop(queue);
    let mut restarted = Queue::default();
    restarted.poll_with(&case.db, case.runtime(), 1, |n, _, prompt, review, _| {
        let request = &prompt["request"];
        assert_eq!(n, case.epoch.epoch);
        assert!(review.is_none());
        assert_eq!(request["evidence_findings"], json!([report]));
        assert!(request.get("evidence_task").is_none());
        assert!(request.get("second_opinion").is_none());
        assert!(request["retry_basis"].is_null());
        Ok(thread::spawn(|| Err(Failure::Cancelled)))
    })?;
    assert_eq!(restarted.len(), 1);
    restarted.join();
    case.unchanged()
}

#[test]
fn queue_rejects_changed_receipt_before_primary_launch() -> Result<()> {
    let case = Case::new()?;
    let (mut queue, _) = case.launch()?;
    case.no_start(&mut queue, 0)?;
    assert_eq!(
        case.db.conn.execute(
            "UPDATE evidence SET data=data||' ' WHERE kind=?",
            [super::KIND]
        )?,
        1
    );
    case.no_start(&mut Queue::default(), 1)?;
    let state = get::<Session>(&case.db.conn, &key(&case.ticket))?.unwrap();
    assert_eq!(state.status, super::BLOCKED);
    assert!(state.due > now() && !state.evidence_due(now()));
    assert!(state.investigation.unwrap().follow_up);
    case.no_start(&mut Queue::default(), 1)?;
    let count: usize = case.db.conn.query_row(
        "SELECT count(*) FROM events WHERE kind='lane_evidence_blocked' AND epoch=?",
        [case.epoch.epoch],
        |r| r.get(0),
    )?;
    assert_eq!(count, 1);
    case.unchanged()
}

#[test]
fn queue_discards_a_finding_when_the_review_revision_changes_in_flight() -> Result<()> {
    let mut case = Case::new()?;
    let (mut queue, _) = case.launch()?;
    case.advisor.revision = "b".repeat(40);
    case.no_start(&mut queue, 0)?;
    assert_eq!(case.reports()?, 0);
    case.unchanged()
}

#[test]
fn evidence_assignment_obeys_pause_drain_budget_and_hold() -> Result<()> {
    let case = Case::new()?;
    for fence in ["pause", "drain"] {
        put(&case.db.conn, fence, &true)?;
        case.no_start(&mut Queue::default(), 1)?;
        put(&case.db.conn, fence, &false)?;
    }
    case.no_start(&mut Queue::default(), 0)?;
    case.unchanged()?;
    let mut held = case.epoch.clone();
    held.held = true;
    case.db.save(&mut held, "test_hold")?;
    case.no_start(&mut Queue::default(), 1)?;
    assert_eq!(case.reports()?, 0);
    assert_eq!(case.db.epoch(held.epoch)?, held);
    Ok(())
}

#[test]
fn retry_budget_spans_restart_and_ends_in_one_primary_review() -> Result<()> {
    let case = Case::new()?;
    let c = &case.db.conn;
    let id = &case.ticket;
    for attempt in 1..=3 {
        let mut q = Queue::default();
        q.poll_with(&case.db, case.runtime(), 1, |_, _, p, _, _| {
            assert_eq!(p["request"]["evidence_task"]["kind"], "trace_history");
            Ok(thread::spawn(|| Err(Failure::Transient)))
        })?;
        while !q.jobs[id].handle.is_finished() {
            thread::yield_now();
        }
        case.no_start(&mut q, 0)?;
        let mut s = get::<Session>(c, &key(id))?.unwrap();
        assert_eq!(s.failures, 0);
        let t = s.investigation.as_ref().unwrap();
        if attempt < 3 {
            assert_eq!(t.starts, attempt);
            assert!(s.due > now());
            case.no_start(&mut q, 1)?;
            s.due = 0;
            put(c, &key(id), &s)?;
        } else {
            assert!(t.follow_up);
            assert_eq!(t.unavailable, ["trace_history"]);
            let mut request =
                chat::export(c, case.epoch.epoch)?.last().unwrap()["body"]["message"].clone();
            let mut t = s.investigation.unwrap();
            t.primary_reviewed(&request);
            assert!(t.follow_up);
            request["evidence_task"] = V::Null;
            request["review_only"] = json!(false);
            request["investigation_scope"] = json!(sha("foreign"));
            t.primary_reviewed(&request);
            assert!(t.follow_up);
            request["investigation_scope"] = json!(t.scope);
            t.primary_reviewed(&request);
            assert!(!t.follow_up);
        }
    }
    assert_eq!(case.reports()?, 0);
    case.unchanged()
}

#[test]
fn new_inventory_fence_discards_inflight_advice() -> Result<()> {
    let case = Case::new()?;
    let (mut queue, _) = case.launch()?;
    put(
        &case.db.conn,
        &format!("recheck_intake:{}", case.epoch.epoch),
        &now(),
    )?;
    case.no_start(&mut queue, 0)?;
    assert_eq!(case.reports()?, 0);
    case.unchanged()
}

fn lose_history(case: &Case) -> Result<()> {
    // A yield invalidates capture::closed without changing the operation,
    // public diagnostic view, or linked production failure.
    let op = diagnostic(&case.db, case.epoch.epoch, &case.ticket)?.unwrap();
    put(
        &case.db.conn,
        &format!("yield:{}", op["operation"].as_str().unwrap()),
        &true,
    )
}

#[test]
fn unavailable_trace_does_not_charge_the_other_checks_or_claim_history() -> Result<()> {
    let case = Case::new()?;
    lose_history(&case)?;
    let mut q = Queue::default();
    q.poll_with(&case.db, case.runtime(), 1, |_, _, prompt, _, _| {
        let r = &prompt["request"];
        assert_eq!(r["unavailable_checks"], json!(["trace_history"]));
        assert_eq!(r["evidence_task"]["kind"], "source_comparison");
        assert_eq!(r["evidence_task"]["facts"].get("history"), Some(&V::Null));
        assert_eq!(
            r["evidence_task"]["facts"]["release"].get("diagnostic_closed"),
            Some(&V::Null)
        );
        assert!(r["evidence_findings"].is_null());
        Ok(thread::spawn(|| Err(Failure::Transient)))
    })?;
    assert_eq!(q.len(), 1);
    while !q.jobs[&case.ticket].handle.is_finished() {
        thread::yield_now();
    }
    case.no_start(&mut q, 0)?;
    let s = get::<Session>(&case.db.conn, &key(&case.ticket))?.unwrap();
    assert_eq!(s.status, super::RETRYING);
    let t = s.investigation.unwrap();
    assert_eq!(t.unavailable, ["trace_history"]);
    assert_eq!(t.starts, 1);
    assert_eq!(case.reports()?, 0);
    case.unchanged()
}

#[test]
fn history_lost_after_assignment_never_becomes_a_weaker_finding() -> Result<()> {
    let case = Case::new()?;
    let (mut q, _) = case.launch()?;
    lose_history(&case)?;
    case.no_start(&mut q, 1)?;
    let s = get::<Session>(&case.db.conn, &key(&case.ticket))?.unwrap();
    assert_eq!(s.status, super::BLOCKED);
    assert!(s.generation.is_none());
    assert_eq!(case.reports()?, 0);
    case.unchanged()
}

fn primary(case: &Case) -> Result<Queue> {
    let (mut q, _) = case.launch()?;
    case.no_start(&mut q, 0)?;
    q.poll = 0;
    q.poll_with(&case.db, case.runtime(), 1, |_, focus, prompt, _, _| {
        let r = &prompt["request"];
        assert!(r["evidence_findings"].is_array() && r["evidence_task"].is_null());
        let answer = Reply {
            decision: goal::Decision {
                outcome: Outcome::RequestMoreTime,
                handover: None,
                repair_seconds: Some(300),
                activity: None,
                restart_stage: false,
                basis: String::new(),
                focus,
                advice: agent::Advice {
                    summary: "Review execution.".into(),
                    next: "Check regression.".into(),
                    original: "old()".into(),
                    replacement: "new()".into(),
                },
            },
            thread: uuid::Uuid::new_v4(),
            revision: case.advisor.revision.clone(),
            file: focus.source().0.into(),
            source_sha256: sha("old()"),
            candidate_sha256: Some(sha("new()")),
            check: "syntax_checked".into(),
            comments: vec![],
            goal_status: "blocked".into(),
        };
        Ok(thread::spawn(move || {
            Ok(Response::Chat(Box::new(answer), None, now()))
        }))
    })?;
    assert_eq!(q.len(), 1);
    while !q.jobs[&case.ticket].handle.is_finished() {
        thread::yield_now();
    }
    Ok(q)
}

#[test]
fn primary_must_still_have_the_exact_review_and_receipt_when_it_answers() -> Result<()> {
    for change in 0..6 {
        let mut case = Case::new()?;
        let mut q = primary(&case)?;
        match change {
            0 => (),
            1 => case.advisor.revision = "b".repeat(40),
            2 => case.cfg.ownership.sha256 = sha("different issuer"),
            3 => lose_history(&case)?,
            4 => {
                case.db.conn.execute(
                    "UPDATE evidence SET data=data||' ' WHERE kind=?",
                    [super::KIND],
                )?;
            }
            _ => put(
                &case.db.conn,
                &format!("recheck_intake:{}", case.epoch.epoch),
                &now(),
            )?,
        }
        case.no_start(&mut q, 0)?;
        let s = get::<Session>(&case.db.conn, &key(&case.ticket))?.unwrap();
        assert_eq!(s.review.is_some(), change == 0, "{change}");
        assert_eq!(s.investigation.unwrap().follow_up, change != 0, "{change}");
        if change != 0 {
            assert!(s.vote.is_none() && s.repair_eta.is_none());
            assert_eq!(s.decisions, 20);
            assert_eq!(s.status == super::BLOCKED, matches!(change, 3 | 4));
        }
        case.unchanged()?;
    }
    Ok(())
}

#[test]
fn due_messaging_loop_can_assign_evidence_without_resetting_failures() -> Result<()> {
    let case = Case::new()?;
    let c = &case.db.conn;
    let k = key(&case.ticket);
    let mut s = get::<Session>(c, &k)?.unwrap();
    let replay = diagnostic(&case.db, case.epoch.epoch, &case.ticket)?.unwrap();
    s.last_answer = sha("prior blocked decision");
    s.failed(
        Failure::MessagingLoop,
        Some(&json!({"diagnostic_replay":replay,"retry_basis":null})),
    );
    assert!(s.due > now());
    assert_eq!(s.failures, 1);
    assert!(!s.evidence_due(s.due - 1));
    put(c, &k, &s)?;
    case.no_start(&mut Queue::default(), 1)?;
    s.due = 0;
    put(c, &k, &s)?;
    let (mut q, _) = case.launch()?;
    case.no_start(&mut q, 0)?;
    let s = get::<Session>(c, &k)?.unwrap();
    assert_eq!(s.failures, 1);
    assert!(s.investigation.as_ref().unwrap().follow_up);
    assert_eq!(case.reports()?, 1);
    let mut q = Queue::default();
    q.poll_with(&case.db, case.runtime(), 1, |_, _, p, _, _| {
        assert_eq!(
            p["request"]["evidence_findings"].as_array().unwrap().len(),
            1
        );
        assert!(p["request"]["evidence_task"].is_null());
        Ok(thread::spawn(|| Err(Failure::Cancelled)))
    })?;
    assert_eq!(q.len(), 1);
    q.join();
    case.unchanged()
}

#[test]
fn retrying_evidence_retains_the_messaging_error_and_its_own_delay() -> Result<()> {
    let case = Case::new()?;
    let c = &case.db.conn;
    let k = key(&case.ticket);
    let mut s = get::<Session>(c, &k)?.unwrap();
    s.unavailable(Failure::MessagingLoop);
    s.due = 0;
    put(c, &k, &s)?;
    let mut q = Queue::default();
    q.poll_with(&case.db, case.runtime(), 1, |_, _, p, _, _| {
        assert_eq!(p["request"]["evidence_task"]["kind"], "trace_history");
        Ok(thread::spawn(|| Err(Failure::Transient)))
    })?;
    while !q.jobs[&case.ticket].handle.is_finished() {
        thread::yield_now();
    }
    case.no_start(&mut q, 0)?;
    let mut retry = get::<Session>(c, &k)?.unwrap();
    assert_eq!(retry.failures, 1);
    assert_eq!(retry.investigation.as_ref().unwrap().starts, 1);
    assert!(retry.due > now() && !retry.evidence_due(now()));
    case.no_start(&mut q, 1)?;
    retry.due = 0;
    put(c, &k, &retry)?;
    let (mut q, _) = case.launch()?;
    case.no_start(&mut q, 0)?;
    assert_eq!(case.reports()?, 1);
    case.unchanged()
}

#[test]
fn an_unrelated_failure_or_cooldown_cannot_start_a_specialist() -> Result<()> {
    let case = Case::new()?;
    let mut s = get::<Session>(&case.db.conn, &key(&case.ticket))?.unwrap();
    s.unavailable(Failure::MessagingLoop);
    let at = s.due;
    s.provider_resume = at + 1;
    assert!(!s.evidence_due(at));
    s.provider_resume = 0;
    s.offload_until = at + 1;
    assert!(!s.evidence_due(at));
    s.offload_until = 0;
    assert!(s.evidence_due(at));
    s.failures = 16;
    assert!(!s.evidence_due(at));
    s.failures = 1;
    for status in [
        "retrying (Output)",
        "resuming provider",
        INTERVENTION,
        "working",
        WAITING_ON_DIAGNOSTIC,
    ] {
        s.status = status.into();
        assert!(!s.evidence_due(at));
    }
    s.status = "retrying (MessagingLoop)".into();
    s.pace = None;
    assert!(!s.evidence_due(at));
    Ok(())
}

fn rejected_review() -> Result<Review> {
    Ok(serde_json::from_value(json!({
        "base":"a".repeat(40),"original":sha("before"),"expected":sha("after"),
        "focus":"replay","state":{"status":"rejected","reason":"needs a different edit"},
        "advice":{"summary":"edit","next":"verify","original":"old","replacement":"new"}
    }))?)
}

#[test]
fn rejected_edit_gets_a_checked_finding_without_a_merge_or_retry() -> Result<()> {
    let case = Case::new()?;
    let c = &case.db.conn;
    let k = key(&case.ticket);
    let mut s = get::<Session>(c, &k)?.unwrap();
    s.review = Some(rejected_review()?);
    let original = serde_json::to_value(&s.review)?;
    put(c, &k, &s)?;
    let (mut q, report) = case.launch()?;
    case.no_start(&mut q, 0)?;
    assert_eq!(case.reports()?, 1);
    let mut restarted = Queue::default();
    restarted.poll_with(&case.db, case.runtime(), 1, |_, _, prompt, merge, _| {
        let r = &prompt["request"];
        assert!(merge.is_none() && r["review_only"] == false);
        assert_eq!(r["pull_request"], original["state"]);
        assert_eq!(r["evidence_findings"], json!([report]));
        assert!(r["evidence_task"].is_null() && r["retry_basis"].is_null());
        Ok(thread::spawn(|| Err(Failure::Cancelled)))
    })?;
    assert_eq!(restarted.len(), 1);
    restarted.join();
    let after = get::<Session>(c, &k)?.unwrap();
    assert_eq!(serde_json::to_value(after.review)?, original);
    assert_eq!(after.decisions, 20);
    assert_eq!(case.reports()?, 1);
    case.unchanged()
}

#[test]
fn rejected_edit_cannot_accept_evidence_across_a_changed_review() -> Result<()> {
    for specialist in [true, false] {
        let case = Case::new()?;
        let c = &case.db.conn;
        let k = key(&case.ticket);
        let mut s = get::<Session>(c, &k)?.unwrap();
        s.review = Some(rejected_review()?);
        put(c, &k, &s)?;
        let mut q = if specialist {
            case.launch()?.0
        } else {
            primary(&case)?
        };
        let mut s = get::<Session>(c, &k)?.unwrap();
        if specialist {
            s.review.as_mut().unwrap().state["reason"] = json!("validation window expired");
        } else {
            // Distinct edits can have exactly the same public rejection.
            let mut other = serde_json::to_value(&s.review)?;
            other["expected"] = json!(sha("different edit"));
            s.review = Some(serde_json::from_value(other)?);
        }
        let changed = serde_json::to_value(&s.review)?;
        put(c, &k, &s)?;
        case.no_start(&mut q, 0)?;
        let after = get::<Session>(c, &k)?.unwrap();
        assert_eq!(serde_json::to_value(after.review)?, changed);
        assert_eq!(after.decisions, 20);
        assert!(after.vote.is_none());
        assert_eq!(case.reports()?, usize::from(!specialist));
        assert_eq!(after.status, super::BLOCKED);
        case.unchanged()?;
    }
    Ok(())
}

#[test]
fn rejected_label_never_bypasses_a_pending_or_shared_merge() -> Result<()> {
    let case = Case::new()?;
    let mut s = get::<Session>(&case.db.conn, &key(&case.ticket))?.unwrap();
    let state = rejected_review()?.state;
    let policy = engine::WorkerPolicy {
        first: 274,
        last: 295,
        only_epochs: None,
        allow_retired_comparisons: false,
        allow_landed_workers: false,
        base_revision: "1".repeat(40),
        base_worker_sha256: sha("original"),
        valid_until: now() + 100,
    };
    let (mut sealed, _) = agent::review::qualified_fixture(&policy)?;
    sealed.state = state;
    s.review = Some(sealed);
    assert!(!s.evidence_due(now()));
    for field in ["number", "head", "merge", "shared_from", "already_present"] {
        let mut review = rejected_review()?;
        review.state[field] = json!("prior");
        s.review = Some(review);
        assert!(!s.evidence_due(now()), "{field}");
    }
    for status in [
        "planned",
        "tested",
        "legacy_review",
        "timeout",
        "unavailable",
        "merged",
    ] {
        let mut review = rejected_review()?;
        review.state["status"] = json!(status);
        s.review = Some(review);
        assert!(!s.evidence_due(now()), "{status}");
    }
    s.review = Some(rejected_review()?);
    assert!(s.evidence_due(now()));
    s.provider_resume = now() + 3600;
    assert!(!s.evidence_due(now()));
    case.unchanged()
}

#[test]
fn rejected_edit_preserves_the_existing_ticket_budget_across_restart() -> Result<()> {
    let case = Case::new()?;
    let c = &case.db.conn;
    let k = key(&case.ticket);
    let (mut q, report) = case.launch()?;
    case.no_start(&mut q, 0)?;
    let mut s = get::<Session>(c, &k)?.unwrap();
    let track = s.investigation.as_mut().unwrap();
    assert!(track.follow_up);
    track.follow_up = false;
    s.status = WAITING_FOR_EVIDENCE.into();
    s.due = now() + 3600;
    s.review = Some(rejected_review()?);
    put(c, &k, &s)?;
    let mut restarted = Queue::default();
    restarted.poll_with(&case.db, case.runtime(), 1, |_, _, prompt, merge, _| {
        let r = &prompt["request"];
        assert!(merge.is_none() && r["retry_basis"].is_null());
        assert_eq!(r["investigation_scope"], report["scope"]);
        assert_eq!(r["evidence_findings"], json!([report]));
        assert_eq!(r["evidence_task"]["kind"], "source_comparison");
        Ok(thread::spawn(|| Err(Failure::Cancelled)))
    })?;
    assert_eq!(restarted.len(), 1);
    restarted.join();
    assert_eq!(case.reports()?, 1);
    case.unchanged()
}
