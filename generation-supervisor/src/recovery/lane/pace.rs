//! The controller can recheck the ticket without launching a model turn.
//! This state is local scheduling data, never a retry or merge permit.
use super::*;

#[derive(Serialize, Deserialize)]
pub(super) struct WorkerPrompt {
    ownership: String,
    id: String,
    scope: String,
}

#[derive(Default, Serialize, Deserialize)]
pub(super) struct Pace {
    inputs: String,
    recheck: i64,
    blocked: u32,
    visited: Vec<Focus>,
    // Older monitors also decode the visited list as the original enum.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    visited_replay_targets: Vec<Focus>,
    until: i64,
}

impl Pace {
    fn seen(&self, f: Focus) -> bool {
        self.visited.contains(&f) || self.visited_replay_targets.contains(&f)
    }
}

impl Session {
    // Only advance the poll. The original deadline still governs ordinary
    // investigation if the new release cannot supply a retry basis yet.
    pub(super) fn worker_due(
        &self,
        db: &State,
        n: u64,
        ticket: &str,
        fix: &crate::replay::WorkerRepair,
        ownership: &str,
    ) -> Result<i64> {
        let notified = self.worker_notice.as_ref() == Some(&fix.worker.sha256);
        let first = !notified
            && matches!(
                self.status.as_str(),
                "continuing"
                    | WAITING_FOR_EVIDENCE
                    | "handback declined"
                    | "merged, awaiting release"
            );
        let refresh = notified
            && matches!(
                self.status.as_str(),
                "handback declined" | "returned for retry"
            )
            && self
                .worker_prompt
                .as_ref()
                .is_some_and(|p| p.ownership != ownership);
        if self.generation.is_some()
            || self.review.as_ref().is_some_and(|r| {
                r.state["status"] != "merged" || r.state["merge"] != fix.source_revision
            })
            || self.failures != 0
            || !(first || refresh)
            || engine::diagnostic::ticket_digest(db, n, ticket)? != fix.ticket_sha256
        {
            return Ok(self.due);
        }
        Ok(self.provider_resume)
    }

    // An early poll can see a pending status write or a stale broker job.
    // Leave this ticket eligible for the next poll without spending a turn.
    pub(super) fn review_due(
        &self,
        at: i64,
        basis: Option<&V>,
        worker: Option<&crate::replay::WorkerRepair>,
    ) -> bool {
        if self.generation.is_some() || self.due <= at {
            return true;
        }
        let Some((basis, fix)) = basis.zip(worker) else {
            return false;
        };
        let repair = &basis["worker_repair"];
        repair["worker_sha256"] == fix.worker.sha256
            && repair["ticket_sha256"] == fix.ticket_sha256
            && (self.worker_notice.as_ref() != Some(&fix.worker.sha256)
                || self.worker_prompt.as_ref().is_some_and(|old| {
                    basis["worker_scope_sha256"] == old.scope
                        && basis["id"]
                            .as_str()
                            .is_some_and(|id| id != old.id && repair::digest(id, 64))
                }))
    }

    pub(super) fn note_worker_request(&mut self, request: &V, ownership: Option<&str>) {
        self.worker_prompt = None;
        let basis = &request["retry_basis"];
        if let Some(worker) = basis["worker_repair"]["worker_sha256"].as_str() {
            self.worker_notice = Some(worker.to_owned());
            if let (Some(ownership), Some(id), Some(scope)) = (
                ownership,
                basis["id"].as_str(),
                basis["worker_scope_sha256"].as_str(),
            ) && [ownership, id, scope].iter().all(|s| repair::digest(s, 64))
            {
                self.worker_prompt = Some(WorkerPrompt {
                    ownership: ownership.into(),
                    id: id.into(),
                    scope: scope.into(),
                });
            }
        }
    }

    pub(super) fn next_excerpt(&self, n: u64, request: &V) -> Option<Focus> {
        let pace = self.pace.as_ref()?;
        let first = Focus::suggested(n, request)?;
        if pace.blocked == 0 {
            return Some(first);
        }
        if !pace.seen(self.focus) {
            return None;
        }
        std::iter::once(first)
            .chain(first.related().iter().copied())
            .find(|f| !pace.seen(*f) && f.available(n, request))
    }
    // Use the ordinary review interval to sample the full checked request.
    // Leave its context hash, transcript and authorization inputs untouched.
    pub(super) fn defer_review(
        &mut self,
        request: &V,
        revision: Option<(&str, &str)>,
        recheck: i64,
        at: i64,
    ) -> Result<bool> {
        if !self.evidence_request(request)
            || request.get("retry_basis") != Some(&V::Null)
            || request["capacity_pressure"] != false
            || request["diagnostic_replay"]["state"] == "running"
        {
            self.pace = None;
            return Ok(false);
        }
        let mut facts = request.clone();
        let fields = facts.as_object_mut().context("invalid repair request")?;
        for key in ["turn", "cycle", "previous_status", "source_focus"] {
            fields.remove(key);
        }
        let inputs = sha(serde_json::to_vec(&(revision, facts))?);
        if self
            .pace
            .as_ref()
            .is_none_or(|p| p.inputs != inputs || p.recheck != recheck)
        {
            self.pace = Some(Pace {
                inputs,
                recheck,
                ..Default::default()
            });
            return Ok(false);
        }
        let pace = self.pace.as_ref().unwrap();
        if self.generation.is_some() || at >= pace.until || !pace.seen(self.focus) {
            return Ok(false);
        }
        self.status = WAITING_FOR_EVIDENCE.into();
        self.due = (at + self.review_interval()).min(pace.until);
        Ok(true)
    }

    // A new operator recheck can arrive while an answer is in flight.
    pub(super) fn recheck_paced(&mut self, recheck: i64) {
        if self
            .pace
            .as_ref()
            .is_some_and(|p| p.blocked > 0 && p.recheck < recheck)
            && matches!(
                self.status.as_str(),
                "continuing" | WAITING_FOR_EVIDENCE | "retrying (MessagingLoop)"
            )
        {
            self.due = self.provider_resume;
            self.pace = None;
        }
    }

    pub(super) fn record_review(&mut self, current: bool, reply: &Reply, at: i64) {
        let Some(pace) = &mut self.pace else { return };
        if !current || !reply.blocked_analysis() {
            self.pace = None;
            return;
        }
        if !pace.seen(self.focus) {
            if self.focus.replay_target() {
                pace.visited_replay_targets.push(self.focus);
            } else {
                pace.visited.push(self.focus);
            }
        }
        pace.blocked = pace.blocked.saturating_add(1);
        // Allow the initial investigation and every new source focus. Bound
        // repeat calls even when the agent rephrases the same missing fact.
        pace.until = match pace.blocked {
            0..=11 => 0,
            12 => at + 3600,
            13 => at + 7200,
            _ => at + 14400,
        };
    }

    pub(super) fn blocked_review(&self) -> bool {
        self.pace.as_ref().is_some_and(|p| p.blocked > 0)
    }

    pub(super) fn prior_blocked_review(&self) -> bool {
        self.pace
            .as_ref()
            .is_some_and(|p| p.blocked > 0 && p.seen(self.focus))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn packet() -> V {
        json!({"incident":{"operation":"a"},"nearby":[],"runtime_selection":"a",
            "diagnostic_replay":{"operation":"b","state":"failed"},
            "replay_inputs":{"same_snapshot":true},"capacity_pressure":false,
            "retry_basis":null,"pull_request":null,"review_only":false,"turn":1,"cycle":1,
            "previous_status":"assigned","source_focus":"replay"})
    }

    fn blocked() -> Reply {
        Reply {
            decision: goal::Decision {
                outcome: Outcome::RequestMoreTime,
                handover: None,
                repair_seconds: None,
                activity: None,
                restart_stage: false,
                basis: String::new(),
                focus: Focus::Replay,
                advice: agent::Advice {
                    summary: "Missing observation".into(),
                    next: "Review replay".into(),
                    original: String::new(),
                    replacement: String::new(),
                },
            },
            thread: uuid::Uuid::new_v4(),
            revision: "1".repeat(40),
            file: "test".into(),
            source_sha256: "2".repeat(64),
            candidate_sha256: None,
            check: "analysis".into(),
            comments: vec![],
            goal_status: "blocked".into(),
        }
    }

    const REV: Option<(&str, &str)> = Some(("agent", "release"));

    #[test]
    fn worker_binding_only_wakes_the_matching_idle_ticket_once() -> Result<()> {
        let (_tmp, db, n, id) = engine::review_fixture(None)?;
        let mut fix = crate::replay::WorkerRepair {
            base_worker_sha256: sha("base"),
            worker: crate::replay::Bound {
                path: "/test/worker".into(),
                sha256: sha("worker"),
            },
            source_revision: "a".repeat(40),
            ticket_sha256: sha("other"),
            failure_sha256: sha("failure"),
            diagnostic_drain_sha256: sha("drain"),
        };
        let mut session = Session {
            status: "continuing".into(),
            provider_resume: now() + 30,
            due: now() + 1800,
            ..Default::default()
        };
        let queued = session.due;
        let original = serde_json::to_value(&session)?;
        assert!(original.get("worker_notice").is_none());
        assert_eq!(session.worker_due(&db, n, &id, &fix, "owner")?, queued);
        assert_eq!(serde_json::to_value(&session)?, original);
        fix.ticket_sha256 = engine::diagnostic::ticket_digest(&db, n, &id)?;
        for change in [
            json!({"status":INTERVENTION}),
            json!({"status":WAITING_ON_DIAGNOSTIC}),
            json!({"generation":db.generation}),
            json!({"failures":2}),
        ] {
            let mut row = original.clone();
            row.as_object_mut()
                .unwrap()
                .extend(change.as_object().unwrap().clone());
            let s: Session = serde_json::from_value(row.clone())?;
            assert_eq!(s.worker_due(&db, n, &id, &fix, "owner")?, queued);
            assert_eq!(serde_json::to_value(s)?, row);
        }
        assert_eq!(
            session.worker_due(&db, n, &id, &fix, "owner")?,
            session.provider_resume
        );
        assert_eq!(serde_json::to_value(&session)?, original);
        session.note_worker_request(
            &json!({"retry_basis":{"worker_repair":{
            "worker_sha256":fix.worker.sha256,"ticket_sha256":fix.ticket_sha256}}}),
            None,
        );
        let restored: Session = serde_json::from_value(serde_json::to_value(&session)?)?;
        assert_eq!(restored.worker_due(&db, n, &id, &fix, "owner")?, queued);
        assert_eq!(restored.worker_notice, Some(fix.worker.sha256));
        Ok(())
    }

    #[test]
    fn transient_gate_keeps_each_shared_worker_ticket_due_until_its_own_prompt() -> Result<()> {
        let (_tmp, db, n, id) = engine::review_fixture(None)?;
        let (_other, peer, m, key) = engine::review_fixture(None)?;
        let fix = crate::replay::WorkerRepair {
            base_worker_sha256: sha("base"),
            worker: crate::replay::Bound {
                path: "/test/worker".into(),
                sha256: sha("worker"),
            },
            source_revision: "a".repeat(40),
            ticket_sha256: engine::diagnostic::ticket_digest(&db, n, &id)?,
            failure_sha256: sha("failure"),
            diagnostic_drain_sha256: sha("drain"),
        };
        let other = crate::replay::WorkerRepair {
            ticket_sha256: engine::diagnostic::ticket_digest(&peer, m, &key)?,
            failure_sha256: sha("different failure"),
            diagnostic_drain_sha256: sha("different drain"),
            ..fix.clone()
        };
        assert_ne!(fix.ticket_sha256, other.ticket_sha256);
        let mut first = Session {
            status: WAITING_FOR_EVIDENCE.into(),
            provider_resume: 100,
            due: 1800,
            ..Default::default()
        };
        let second: Session = serde_json::from_value(serde_json::to_value(&first)?)?;
        let basis = json!({"worker_repair":{"worker_sha256":fix.worker.sha256,
                                           "ticket_sha256":fix.ticket_sha256}});
        for at in [100, 105] {
            assert_eq!(first.worker_due(&db, n, &id, &fix, "owner")?, 100);
            assert!(!first.review_due(at, None, Some(&fix)));
            assert!(!first.review_due(at, Some(&json!({"id":"another remedy"})), Some(&fix)));
            assert!(first.worker_notice.is_none());
        }
        assert!(first.review_due(110, Some(&basis), Some(&fix)));
        first.note_worker_request(&json!({"retry_basis":basis}), None);
        assert_eq!(first.worker_due(&db, n, &id, &fix, "owner")?, 1800);
        assert_eq!(second.worker_due(&peer, m, &key, &fix, "owner")?, 1800);
        assert_eq!(second.worker_due(&peer, m, &key, &other, "owner")?, 100);
        assert!(!second.review_due(110, Some(&basis), Some(&other)));
        assert!(second.review_due(1800, None, Some(&other)));
        Ok(())
    }

    #[test]
    fn late_peer_requires_one_new_worker_answer_in_the_same_scope() -> Result<()> {
        let (_temp, db, n, ticket) = engine::review_fixture(None)?;
        let fix = crate::replay::WorkerRepair {
            base_worker_sha256: sha("base"),
            worker: crate::replay::Bound {
                path: "/test/fixed".into(),
                sha256: sha("fixed"),
            },
            source_revision: "c".repeat(40),
            ticket_sha256: engine::diagnostic::ticket_digest(&db, n, &ticket)?,
            failure_sha256: sha("failed"),
            diagnostic_drain_sha256: sha("drained"),
        };
        let owner = sha("first owner");
        let extended = sha("owner after peer enrollment");
        let original = json!({"id":sha("old token"),"worker_scope_sha256":sha("scope"),
            "worker_repair":{"worker_sha256":fix.worker.sha256,"ticket_sha256":fix.ticket_sha256}});
        let mut fresh = original.clone();
        fresh["id"] = json!(sha("new token"));
        for status in ["handback declined", "returned for retry"] {
            let mut s = Session {
                decisions: 22,
                provider_resume: 150,
                ..Default::default()
            };
            s.note_worker_request(&json!({"retry_basis":original}), Some(&owner));
            s.next(status);
            let mut s: Session = serde_json::from_value(serde_json::to_value(&s)?)?;
            assert_eq!(s.worker_due(&db, n, &ticket, &fix, &owner)?, s.due);
            assert_eq!(s.worker_due(&db, n, &ticket, &fix, &extended)?, 150);
            assert!(!s.review_due(151, None, Some(&fix)));
            assert!(!s.review_due(151, Some(&original), Some(&fix)));
            for (field, value) in [
                ("id", json!("invalid")),
                ("worker_scope_sha256", json!(sha("different"))),
                ("worker_scope_sha256", V::Null),
            ] {
                let mut changed = fresh.clone();
                changed[field] = value;
                assert!(!s.review_due(151, Some(&changed), Some(&fix)));
            }
            for blocked in [INTERVENTION, "continuing", "retrying (MessagingLoop)"] {
                s.status = blocked.into();
                assert_eq!(s.worker_due(&db, n, &ticket, &fix, &extended)?, s.due);
            }
            s.status = status.into();
            assert!(s.review_due(151, Some(&fresh), Some(&fix)));
            s.note_worker_request(&json!({"retry_basis":fresh}), Some(&extended));
            assert_eq!(s.worker_due(&db, n, &ticket, &fix, &extended)?, s.due);
            assert!(!s.review_due(152, Some(&fresh), Some(&fix)));
            s.worker_prompt = None;
            assert_eq!(s.worker_due(&db, n, &ticket, &fix, &owner)?, s.due);
        }
        Ok(())
    }

    #[test]
    fn older_viewers_keep_reading_all_new_session_targets() -> Result<()> {
        let mut s = Session {
            pace: Some(Pace::default()),
            ..Default::default()
        };
        for &f in Focus::ALL {
            s.focus = f;
            s.record_review(true, &blocked(), 100);
            let value = serde_json::to_value(&s)?;
            let common = json!([
                "replay", "exchange", "response", "reader", "delivery", "guard"
            ]);
            let readable = |v: &V| common.as_array().unwrap().contains(v);
            assert!(readable(&value["focus"]));
            assert!(
                value["pace"]["visited"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .all(readable)
            );
            if f.replay_target() {
                assert_eq!(value["focus"], "replay");
                assert_eq!(value["replay_target"], json!(f));
                let mut wrong = value.clone();
                wrong["focus"] = json!("guard");
                assert!(serde_json::from_value::<Session>(wrong).is_err());
            } else {
                assert!(value.get("replay_target").is_none());
            }
            let raw = serde_json::to_string(&value)?;
            s = serde_json::from_str(&raw)?;
            assert_eq!(s.focus, f);
            assert!(s.pace.as_ref().unwrap().seen(f));
            assert_eq!(
                serde_json::from_str::<DisplayStatus>(&raw)?.turns,
                s.turns as usize
            );
        }
        assert!(Focus::ALL.iter().all(|f| s.pace.as_ref().unwrap().seen(*f)));
        Ok(())
    }

    #[test]
    fn a_repeated_registration_request_reaches_the_shared_invocation_checks() -> Result<()> {
        let mut r = packet();
        r["epoch"] = json!(300);
        r["incident"]["epoch"] = json!(300);
        r["runtime_selection"] = json!({"runtime":"solana-v1.8.11"});
        r["diagnostic_replay"]["diagnostic"] = json!({"execution_mismatch":{
            "expected":{"Error":{"InstructionError":{"error":"MissingAccount"}}},
            "actual":{"Error":{"InstructionError":{"error":"PrivilegeEscalation"}}}
        }});
        let mut s = Session::default();
        assert!(!s.defer_review(&r, REV, 0, 100)?);
        for f in [Focus::Message18, Focus::Syscalls18] {
            s.focus = f;
            s.record_review(true, &blocked(), 100);
        }
        let mut s: Session = serde_json::from_value(serde_json::to_value(s)?)?;
        for next in [Focus::Invoke18, Focus::InvokeRust18, Focus::InvokeC18] {
            s.focus = Focus::Syscalls18;
            assert!(!s.defer_review(&r, REV, 0, 101)?);
            assert_eq!(s.next_excerpt(300, &r), Some(next));
            s.focus = next;
            s.record_review(true, &blocked(), 101);
        }
        r["incident"]["reader_sha256"] = json!(sha("reader"));
        assert_eq!(s.next_excerpt(300, &r), None);
        Ok(())
    }

    #[test]
    fn repeated_blocked_turns_get_related_source_then_keep_their_backoff() -> Result<()> {
        let mut s = Session::default();
        let mut r = packet();
        r["epoch"] = json!(280);
        r["incident"]["epoch"] = json!(280);
        r["runtime_selection"] = json!({"runtime":"solana-v1.8.11"});
        r["diagnostic_replay"]["diagnostic"] = json!({"execution_mismatch":{"actual":
            {"Error":{"InstructionError":{"error":"InvalidAccountData"}}}}});
        assert!(!s.defer_review(&r, REV, 0, 100)?);
        for f in [
            Focus::Loader18,
            Focus::Finalize18,
            Focus::Syscalls18,
            Focus::FeatureAccounts18,
        ] {
            assert_eq!(s.next_excerpt(280, &r), Some(f));
            s.focus = f;
            s.record_review(true, &blocked(), 100);
            s.focus = Focus::Reader;
            assert_eq!(s.next_excerpt(280, &r), None);
            s.focus = f;
        }
        assert_eq!(s.next_excerpt(280, &r), None);
        for _ in 4..12 {
            s.record_review(true, &blocked(), 100);
        }
        assert!(s.defer_review(&r, REV, 0, 200)?);
        assert!(!s.defer_review(&r, REV, 1, 201)?);
        assert_eq!(s.next_excerpt(280, &r), Some(Focus::Loader18));
        r["retry_basis"] = json!({"id":"guarded"});
        assert!(!s.defer_review(&r, REV, 1, 202)?);
        assert_eq!(s.next_excerpt(280, &r), None);
        Ok(())
    }

    #[test]
    fn changing_words_and_counters_cannot_extend_or_escape_the_deadline() -> Result<()> {
        let mut s = Session::default();
        let mut request = packet();
        let mut reply = blocked();
        let mut at = 1000;
        for turn in 1..=16 {
            assert!(!s.defer_review(&request, REV, 0, at)?);
            reply.decision.advice.summary = format!("Missing fact round {turn}");
            s.record_review(true, &reply, at);
            request["turn"] = json!(turn + 1);
            request["cycle"] = json!(turn + 1);
            request["previous_status"] = json!("continuing");
            let delay = match turn {
                1..=11 => 0,
                12 => 3600,
                13 => 7200,
                _ => 14400,
            };
            if delay > 0 {
                assert!(s.defer_review(&request, REV, 0, at + 1800)?);
                s = serde_json::from_value(serde_json::to_value(&s)?)?;
                assert!(s.defer_review(&request, REV, 0, at + delay - 1)?);
                assert_eq!(s.due, at + delay);
            }
            at += delay;
        }
        assert!(!s.defer_review(&request, REV, 0, at)?);
        Ok(())
    }

    #[test]
    fn material_change_or_unseen_source_keeps_an_ordinary_review() -> Result<()> {
        let mut s = Session::default();
        let request = packet();
        let answer = blocked();
        assert!(!s.defer_review(&request, REV, 0, 1)?);
        for _ in 0..12 {
            s.record_review(true, &answer, 1);
        }
        assert!(s.defer_review(&request, REV, 0, 1801)?);
        let restored =
            || -> Result<Session> { Ok(serde_json::from_value(serde_json::to_value(&s)?)?) };
        for (field, value) in [
            ("incident", json!({"operation":"changed"})),
            ("nearby", json!([{"epoch":17}])),
            (
                "diagnostic_replay",
                json!({"operation":"b","state":"running"}),
            ),
            (
                "diagnostic_replay",
                json!({"operation":"b","state":"failed","finalized_position":{"slot":1}}),
            ),
            ("replay_inputs", json!({"same_snapshot":false})),
            ("runtime_selection", json!("b")),
            ("retry_basis", json!({"id":"grant"})),
            ("capacity_pressure", json!(true)),
        ] {
            let mut changed = request.clone();
            changed[field] = value;
            assert!(
                !restored()?.defer_review(&changed, REV, 0, 1801)?,
                "{field}"
            );
        }
        for rev in [Some(("new", "release")), Some(("agent", "new")), None] {
            assert!(!restored()?.defer_review(&request, rev, 0, 1801)?);
        }
        let mut fresh = restored()?;
        fresh.focus = Focus::Reader;
        assert!(!fresh.defer_review(&request, REV, 0, 1801)?);
        fresh.record_review(true, &answer, 1801);
        fresh.focus = Focus::Replay;
        assert!(fresh.defer_review(&request, REV, 0, 1802)?);
        fresh.provider_resume = 2000;
        fresh.wake(Some(&json!({"operation":"new","state":"running"})));
        assert_eq!(fresh.due, 2000);
        assert!(fresh.pace.is_none());
        Ok(())
    }

    #[test]
    fn stale_answers_edits_and_reset_never_accumulate_waits() -> Result<()> {
        for case in 0..6 {
            let mut s = Session::default();
            let mut answer = blocked();
            s.defer_review(&packet(), REV, 0, 1)?;
            match case {
                0 => answer.goal_status = "complete".into(),
                1 => answer.check = "syntax_error".into(),
                2 => answer.decision.advice.original = "original".into(),
                3 => answer.candidate_sha256 = Some(sha("candidate")),
                4 => answer.decision.outcome = Outcome::ResetGoal,
                _ => {}
            }
            s.record_review(case != 5, &answer, 1);
            assert!(s.pace.is_none());
        }
        Ok(())
    }

    #[test]
    fn messaging_failure_after_blocked_analysis_respects_normal_review_floor() -> Result<()> {
        for replay in [None, Some(json!({"state":"failed","operation":"b"}))] {
            let mut s = Session {
                decisions: 14,
                last_answer: sha("decision"),
                diagnostic: replay.as_ref().and_then(marker),
                ..Default::default()
            };
            let mut request = packet();
            if replay.is_none() {
                request.as_object_mut().unwrap().remove("diagnostic_replay");
            }
            s.defer_review(&request, REV, 0, 1)?;
            s.record_review(true, &blocked(), 1);
            let before = now();
            s.failed(Failure::MessagingLoop, Some(&request));
            assert!(s.due >= before + 1800);
            assert_eq!(s.failures, 1);
            assert_eq!(s.pace.as_ref().unwrap().blocked, 1);
            s.recheck_paced(1);
            assert_eq!(s.due, 0);
            assert_eq!(s.failures, 1);
            assert!(s.pace.is_none());
            s.failed(Failure::Transient, Some(&request));
            assert_eq!(s.due, s.provider_resume);
        }
        Ok(())
    }

    #[test]
    fn rejected_edit_keeps_blocked_pacing_and_wakes_read_only_work() -> Result<()> {
        let mut s = Session {
            status: "continuing".into(),
            ..Default::default()
        };
        let review: Review = serde_json::from_value(json!({
            "base":"a".repeat(40),"original":sha("before"),"expected":sha("after"),
            "focus":"replay","state":{"status":"rejected","reason":"needs a different edit"},
            "advice":{"summary":"edit","next":"verify","original":"old","replacement":"new"}
        }))?;
        let mut r = packet();
        r["pull_request"] = review.summary();
        s.review = Some(review);
        assert!(!s.defer_review(&r, REV, 0, 100)?);
        s.record_review(true, &blocked(), 100);
        assert!(s.evidence_due(100));
        let mut resumed: Session = serde_json::from_value(serde_json::to_value(&s)?)?;
        resumed.decisions = 20;
        resumed.last_answer = sha("blocked");
        resumed.diagnostic = marker(&r["diagnostic_replay"]);
        let now = now();
        resumed.failed(Failure::MessagingLoop, Some(&r));
        assert!(resumed.due >= now + 1800 && !resumed.evidence_due(resumed.due - 1));
        assert!(resumed.evidence_due(resumed.due));
        for _ in 1..12 {
            s.record_review(true, &blocked(), 100);
        }
        assert!(s.defer_review(&r, REV, 0, 101)?);
        r["review_only"] = json!(true);
        assert!(!s.defer_review(&r, REV, 0, 102)?);
        assert!(!s.blocked_review());
        r["review_only"] = json!(false);
        r["pull_request"] = V::Null;
        assert!(!s.defer_review(&r, REV, 0, 103)?);
        assert!(s.pace.is_none());
        Ok(())
    }
}
