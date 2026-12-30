//! Controller-local scheduling for an independent read of a stalled repair.
//! A reservation spends a consultation, never a retry or merge permit.
use super::*;

const BLOCKS: u32 = 3;
const MAX_REVIEWS: usize = 3;

#[derive(Default, Serialize, Deserialize)]
pub(super) struct Escalation {
    scope: String,
    blocked: u32,
    reserved: Vec<String>,
}

fn scope(id: &str, revision: (&str, &str), r: &V) -> Result<String> {
    // Do not key on wording, progress on neighboring epochs, the chosen
    // excerpt, operator rechecks, provider retries or controller restarts.
    // The one-use grant ID changes with the controller generation. Keep
    // the actual release and correction facts, never the grant as a key.
    let mut basis = r["retry_basis"].clone();
    if let Some(fields) = basis.as_object_mut() {
        fields.remove("id");
        fields.remove("worker_scope_sha256");
    }
    Ok(sha(serde_json::to_vec(&(
        id,
        revision,
        &r["epoch"],
        &r["incident"],
        &r["runtime_selection"],
        &r["diagnostic_replay"],
        &r["replay_inputs"],
        &r["pull_request"],
        basis,
    ))?))
}

fn alternate(n: u64, r: &V, primary: Focus) -> Option<Focus> {
    let suggested = Focus::suggested(n, r).unwrap_or(primary);
    std::iter::once(suggested)
        .chain(suggested.related().iter().copied())
        .chain(primary.related().iter().copied())
        .chain([Focus::Replay, Focus::Response])
        .find(|&f| f != primary && f.available(n, r))
}

impl Session {
    // The monitoring operator can distinguish a missing release from an
    // evidence gap without relaunching the investigator or changing approvals.
    pub(super) fn escalation_reason(&self) -> Option<&'static str> {
        if self.generation.is_some() {
            return None;
        }
        match self.status.as_str() {
            "merged, awaiting release" => Some("qualify_release"),
            INTERVENTION => Some("inspect_agent"),
            "continuing" | WAITING_FOR_EVIDENCE
                if self.escalation.as_ref().is_some_and(|e| {
                    e.blocked > BLOCKS
                        && (e.reserved.contains(&e.scope) || e.reserved.len() >= MAX_REVIEWS)
                }) =>
            {
                Some("inspect_evidence")
            }
            _ => None,
        }
    }

    pub(super) fn escalation_event(&self) -> Option<&'static str> {
        let reason = self.escalation_reason()?;
        if reason == "inspect_evidence" && self.escalation.as_ref()?.blocked != BLOCKS + 1 {
            return None;
        }
        Some(reason)
    }

    // Only an ordinary investigation can consult. The queue sets review_only
    // for every merge job and withholds uncovered merges before this point.
    pub(super) fn investigating(&self, r: &V) -> bool {
        r["review_only"] == false
            && match self.review.as_ref() {
                None => r["pull_request"].is_null(),
                Some(review) => {
                    matches!(review.state["status"].as_str(), Some("merged" | "rejected"))
                        && r["pull_request"] == review.summary()
                }
            }
    }

    // The caller persists this reservation together with the exact controller
    // request before launching any advisor. No untrusted transcript can set it.
    pub(super) fn reserve_opinion(
        &mut self,
        id: &str,
        n: u64,
        revision: Option<(&str, &str)>,
        r: &mut V,
    ) -> Result<()> {
        let Some(rev) = revision else { return Ok(()) };
        if !self.investigating(r)
            || r["capacity_pressure"] != false
            || r["diagnostic_replay"]["state"] == "running"
            || !goal::source_allowed(&r["incident"])
            || r["incident"]["epoch"] != n
        {
            if let Some(track) = &mut self.escalation {
                track.blocked = 0;
            }
            return Ok(());
        }
        let pin = scope(id, rev, r)?;
        let track = self.escalation.get_or_insert_with(Default::default);
        if track.scope != pin {
            track.scope = pin.clone();
            track.blocked = 0;
        }
        if track.blocked < BLOCKS
            || track.reserved.len() >= MAX_REVIEWS
            || track.reserved.contains(&pin)
            || self.generation.is_some()
            || self.failures != 0
            || self.provider_resume > now()
            || !matches!(self.status.as_str(), "continuing" | WAITING_FOR_EVIDENCE)
        {
            return Ok(());
        }
        if let Some(focus) = alternate(n, r, self.focus) {
            r["second_opinion"] = json!({"scope":pin,"focus":focus});
            // Leave headroom for the bounded transcript envelope.
            if serde_json::to_vec(r)?.len() > 127 * 1024 {
                r.as_object_mut().unwrap().remove("second_opinion");
            } else {
                // Specialist follow-ups count as blocked reviews but cannot
                // reserve an opinion. Start the post-opinion count here so
                // the next blocked answer emits the escalation exactly once.
                track.blocked = BLOCKS;
                track.reserved.push(pin);
            }
        }
        Ok(())
    }

    pub(super) fn count_block(
        &mut self,
        id: &str,
        revision: Option<(&str, &str)>,
        r: &V,
        current: bool,
        answer: &Reply,
    ) -> Result<()> {
        let investigating = self.investigating(r);
        let (Some(rev), Some(track)) = (revision, &mut self.escalation) else {
            return Ok(());
        };
        if current
            && investigating
            && r["capacity_pressure"] == false
            && r["diagnostic_replay"]["state"] != "running"
            && answer.revision == rev.0
            && answer.blocked_analysis()
            && track.scope == scope(id, rev, r)?
        {
            track.blocked = track.blocked.saturating_add(1);
        } else {
            track.blocked = 0;
        }
        Ok(())
    }
}

impl Reply {
    pub(super) fn blocked_analysis(&self) -> bool {
        self.goal_status == "blocked"
            && self.decision.outcome == Outcome::RequestMoreTime
            && self.check == "analysis"
            && self.candidate_sha256.is_none()
            && self.decision.advice.original.is_empty()
            && self.decision.advice.replacement.is_empty()
    }
}

// The advisor has no existing thread or history. Only the last diagnosis
// and proposed next check can inform its independent inspection.
pub(super) fn consult(
    prompt: &mut V,
    primary: Focus,
    ask: impl FnOnce(Focus, &V) -> Result<V>,
) -> Option<V> {
    let focus = serde_json::from_value(
        prompt["request"]
            .get("second_opinion")?
            .get("focus")?
            .clone(),
    )
    .ok()?;
    let mut r = prompt["request"].clone();
    if focus == primary {
        return None;
    }
    if let Some(last) = prompt["history"]["messages"]
        .as_array()
        .and_then(|rows| rows.last())
    {
        let advice = &last["body"]["message"]["reply"]["decision"]["advice"];
        r["second_opinion"]["prior"] = json!({"summary":advice["summary"],"next":advice["next"]});
    }
    let answer = ask(focus, &r).ok()?;
    let view = json!({"focus":focus,"summary":answer["summary"],"next":answer["next"]});
    prompt["independent_advice"] = view;
    Some(answer)
}

#[cfg(test)]
mod tests {
    use super::*;
    const REV: (&str, &str) = ("agent-revision", "release");
    fn request() -> V {
        json!({"epoch":298, "role":"controller","incident":{"epoch":298,"operation":"prior","failure_sha256":sha("failure")},
            "runtime_selection":{"runtime":"solana-v1.8.11"},
            "diagnostic_replay":{"state":"completed","return_data_observer":true,"receipt_sha256":sha("prior")},
            "review_only":false,"pull_request":null,"capacity_pressure":false,"retry_basis":null})
    }

    fn blocked() -> Reply {
        serde_json::from_value(json!({
            "thread":uuid::Uuid::new_v4(),"revision":REV.0,"file":"source","check":"analysis",
            "source_sha256":sha("src"),"goal_status":"blocked","comments":[],
            "decision":{"outcome":"request_more_time","basis":"","restart_stage":false,
                "focus":"replay","advice":{"original":"","replacement":"","summary":"First clue","next":"Check activation"}}
        })).unwrap()
    }

    fn reserve(s: &mut Session, packet: &V) -> Result<V> {
        let mut r = packet.clone();
        s.reserve_opinion("ticket", 298, Some(REV), &mut r)?;
        Ok(r)
    }

    fn stalled(s: &mut Session, r: &V) -> Result<()> {
        for i in 1..=BLOCKS {
            let launch = reserve(s, r)?;
            assert_eq!(launch, *r);
            let mut reply = blocked();
            reply.decision.advice.summary = format!("New wording {i}");
            s.count_block("ticket", Some(REV), &launch, true, &reply)?;
            s.next("continuing");
        }
        Ok(())
    }

    #[test]
    fn delayed_opinion_escalates_once_after_three_specialist_follow_ups() -> Result<()> {
        let mut s = Session::default();
        let mut r = request();
        assert_eq!(reserve(&mut s, &r)?, r);
        s.count_block("ticket", Some(REV), &r, true, &blocked())?;
        // Immediate primary reviews do not reserve a second opinion.
        for kind in ["trace_history", "source_comparison", "release_check"] {
            r["evidence_findings"] = json!([{"kind":kind}]);
            s.count_block("ticket", Some(REV), &r, true, &blocked())?;
            s.next("continuing");
            assert!(s.escalation_event().is_none());
        }
        let poll = reserve(&mut s, &r)?;
        assert!(poll["second_opinion"].is_object());
        let mut next: Session = serde_json::from_value(json!(s))?;
        assert_eq!(reserve(&mut next, &r)?, r);
        next.count_block("ticket", Some(REV), &r, true, &blocked())?;
        assert_eq!(next.escalation_event(), Some("inspect_evidence"));
        next.count_block("ticket", Some(REV), &r, true, &blocked())?;
        assert!(next.escalation_event().is_none());
        Ok(())
    }

    #[test]
    fn queue_escalates_once_on_a_durable_ticket_without_dispatching() -> Result<()> {
        let (root, db, n, id) = crate::engine::review_fixture(None)?;
        let pin = json!({"path":"/test/bound","sha256":sha("bound")});
        let config: engine::Config = serde_json::from_value(json!({
            "destination":{"account":"a".repeat(32),"bucket":crate::r2::BUCKET,"public_origin":crate::r2::PUBLIC_ORIGIN},
            "rules":pin,"uploader":pin,"ownership":pin,"assigned":[n],
            "replay":crate::replay::example_template()
        }))?;
        let agent = agent::Config {
            revision: "a".repeat(40),
            root: root.path().into(),
            repo: root.path().into(),
            cli: root.path().join("unused"),
            cli_hash: sha("unused"),
            rule_hash: sha("unused"),
            rustfmt: root.path().join("unused"),
        };
        let runtime = Some((&config, &agent));
        put(&db.conn, "pause", &false)?;
        // An outstanding intake recheck withholds any basis for a retry.
        put(&db.conn, &format!("recheck_intake:{n}"), &now())?;
        let mut db = db;
        for turn in 1..=5 {
            if turn == 5 {
                let dir = db.dir.clone();
                drop(db);
                db = State::open(&dir, None, true)?;
            }
            let mut q = Queue::default();
            q.poll_with(&db, runtime, 1, |epoch, primary, mut prompt, merging, _| {
                assert_eq!(epoch,n);
                assert!(merging.is_none());
                assert!(prompt["request"]["retry_basis"].is_null());
                let opinion = consult(&mut prompt, primary, |_, _| {
                    Ok(json!({"summary":"Check the boundary","next":"Compare the two worker versions"}))
                });
                assert_eq!(opinion.is_some(), turn == 4);
                let mut reply = blocked();
                reply.revision = agent.revision.clone();
                Ok(thread::spawn(move || Ok(Response::Chat(Box::new(reply), opinion, now()))))
            })?;
            assert_eq!(q.len(), 1);
            while !q.jobs[&id].handle.is_finished() {
                thread::yield_now();
            }
            q.poll = 0;
            q.poll_with(&db, runtime, 1, |_, _, _, _, _| {
                panic!("unexpected additional turn")
            })?;
            let mut s = get::<Session>(&db.conn, &key(&id))?.unwrap();
            assert_eq!(s.turns, turn);
            assert_eq!(s.status, "continuing");
            s.due = 0;
            put(&db.conn, &key(&id), &s)?;
        }
        for kind in [
            "lane_opinion_reserved",
            "lane_opinion_returned",
            "lane_escalated",
        ] {
            let count: i64 = db.conn.query_row(
                "SELECT count(*) FROM events WHERE epoch=? AND kind=?",
                params![n, kind],
                |row| row.get(0),
            )?;
            assert_eq!(count, 1, "{kind}");
        }
        assert_eq!(explain(&db, n)?.unwrap()["escalation"], "inspect_evidence");
        let e = db.epoch(n)?;
        assert_eq!(e.phase, Phase::Repair);
        assert!(e.operation.is_none() && e.owner.is_none());
        Ok(())
    }

    #[test]
    fn one_reservation_survives_restart_and_keeps_the_original_disposition() -> Result<()> {
        for basis in [
            V::Null,
            json!({"id":sha("basis"),"worker_repair":{"worker_sha256":sha("new")}}),
        ] {
            let mut s = Session::default();
            let mut r = request();
            r["retry_basis"] = basis;
            stalled(&mut s, &r)?;
            r["nearby"] = json!([{"epoch":300}]);
            r["cycle"] = json!(10);
            let mut launch = reserve(&mut s, &r)?;
            let choice = launch
                .as_object_mut()
                .unwrap()
                .remove("second_opinion")
                .unwrap();
            assert_eq!(choice["focus"], json!(Focus::FeatureAccounts18));
            assert_eq!(r, launch);
            assert_eq!(s.focus, Focus::Replay);
            let restored = serde_json::to_string(&s)?;
            let mut next: Session = serde_json::from_str(&restored)?;
            if r["retry_basis"].is_object() {
                r["retry_basis"]["id"] = json!(sha("grant from new generation"));
                r["retry_basis"]["worker_scope_sha256"] = json!(sha("new scheduling digest"));
            }
            assert_eq!(reserve(&mut next, &r)?, r);
            assert!(next.escalation_reason().is_none());
            next.count_block("ticket", Some(REV), &r, true, &blocked())?;
            assert_eq!(next.escalation_event(), Some("inspect_evidence"));
            next.count_block("ticket", Some(REV), &r, true, &blocked())?;
            assert!(next.escalation_event().is_none());
            assert_eq!(next.escalation_reason(), Some("inspect_evidence"));
            assert_eq!(next.status, "continuing");
            assert!(next.review.is_none());
            assert_eq!(next.repeated, 0);
        }
        Ok(())
    }

    #[test]
    fn changed_facts_restart_count_and_old_scopes_stay_spent() -> Result<()> {
        let mut s = Session::default();
        for version in 0..=MAX_REVIEWS {
            let mut r = request();
            r["replay_inputs"] = json!({"version":version});
            stalled(&mut s, &r)?;
            let q = reserve(&mut s, &r)?;
            assert_eq!(q.get("second_opinion").is_some(), version < MAX_REVIEWS);
        }
        assert_eq!(s.escalation.unwrap().reserved.len(), MAX_REVIEWS);
        let r = request();
        let pin = scope("ticket", REV, &r)?;
        assert_ne!(pin, scope("other", REV, &r)?);
        assert_ne!(pin, scope("ticket", ("new", REV.1), &r)?);
        assert_ne!(pin, scope("ticket", (REV.0, "new"), &r)?);
        for field in [
            "incident",
            "diagnostic_replay",
            "retry_basis",
            "runtime_selection",
            "replay_inputs",
        ] {
            let mut changed = r.clone();
            changed[field] = json!({"changed":true});
            assert_ne!(pin, scope("ticket", REV, &changed)?);
            let mut session = Session::default();
            stalled(&mut session, &r)?;
            assert_eq!(reserve(&mut session, &changed)?, changed);
        }
        Ok(())
    }

    #[test]
    fn stale_edits_running_diagnostics_and_cooldowns_do_not_consult() -> Result<()> {
        let r = request();
        for i in 0..13 {
            let mut s = Session::default();
            stalled(&mut s, &r)?;
            let mut change = r.clone();
            match i {
                0 => s.failures = 1,
                1 => s.provider_resume = now() + 30,
                2 => s.generation = Some(12),
                3 => s.status = INTERVENTION.into(),
                4 => change["capacity_pressure"] = json!(true),
                5 => change["review_only"] = json!(true),
                6 => change["diagnostic_replay"]["state"] = json!("running"),
                7 => change["incident"]["class"] = json!("access"),
                8 => change["pull_request"] = json!({"status":"merged"}),
                _ => {
                    let mut answer = blocked();
                    match i {
                        9 => answer.decision.advice.original = "change".into(),
                        10 => answer.decision.outcome = Outcome::ResetGoal,
                        11 => answer.candidate_sha256 = Some(sha("proposal")),
                        _ => {}
                    }
                    s.count_block("ticket", Some(REV), &change, i != 12, &answer)?;
                    assert_eq!(s.escalation.as_ref().unwrap().blocked, 0);
                }
            }
            assert_eq!(reserve(&mut s, &change)?, change);
        }
        Ok(())
    }

    #[test]
    fn a_finished_review_can_return_to_investigation_without_reopening_a_merge() -> Result<()> {
        for status in ["rejected", "merged", "tested"] {
            let mut s = Session::default();
            let review: Review = serde_json::from_value(json!({
                "base":"0".repeat(40),"original":"a".repeat(64),"expected":"b".repeat(64),
                "focus":"replay","state":{"status":status,"merge":"a".repeat(40)},
                "advice":{"summary":"edit","next":"verify","original":"old","replacement":"new"}
            }))?;
            let mut r = request();
            r["pull_request"] = review.summary();
            s.review = Some(review);
            stalled(&mut s, &r)?;
            assert_eq!(
                reserve(&mut s, &r)?.get("second_opinion").is_some(),
                status != "tested"
            );
            assert_eq!(s.review.as_ref().unwrap().state["status"], status);
            r["review_only"] = json!(true);
            assert!(!s.investigating(&r));
        }
        Ok(())
    }

    #[test]
    fn optional_advisor_never_edits_the_checked_request() -> Result<()> {
        let mut s = Session {
            focus: Focus::FeatureAccounts18,
            ..Default::default()
        };
        let r = request();
        stalled(&mut s, &r)?;
        let launch = reserve(&mut s, &r)?;
        let mut prompt = json!({"request":launch,"history":{"messages":[{"body":{"message":{"reply":blocked()}}}]}});
        let original = prompt.clone();
        assert!(consult(&mut prompt, s.focus, |_, _| anyhow::bail!("offline")).is_none());
        assert_eq!(prompt, original);
        let answer=consult(&mut prompt,s.focus,|other,facts|{
            assert_eq!(other,Focus::Activation18);
            assert_eq!(facts["second_opinion"]["prior"],json!({"summary":"First clue","next":"Check activation"}));
            Ok(json!({"thread":"other","revision":"rev","summary":"New theory","next":"Test at boundary"}))
        }).unwrap();
        assert_eq!(answer["thread"], "other");
        assert_eq!(prompt["request"], launch);
        assert_eq!(
            prompt["independent_advice"],
            json!({"summary":"New theory","next":"Test at boundary","focus":Focus::Activation18})
        );
        Ok(())
    }
}
