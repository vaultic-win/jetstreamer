use super::super::tests::{cast_checked, position};
use super::*;
use crate::engine::diagnostic::cleanup::worker_tests::add_signed_case;

const REV: &str = "1111111111111111111111111111111111111111";

fn split(test: impl FnOnce(&State, &mut engine::Config, &[String]) -> Result<()>) -> Result<()> {
    let dir = tempfile::tempdir()?;
    let db = State::open(
        &dir.path().join("campaign"),
        Some(Campaign::new(node()?, 201, 300, dir.path().join("epochs"))?),
        true,
    )?;
    let c = &db.conn;
    let mut roots = vec![];
    let mut ids = vec![];
    for n in [274, 280, 290, 295] {
        let (tmp, id) = add_signed_case(&db, n)?;
        roots.push(tmp);
        position(c, &diagnostic(&db, n, &id)?.unwrap())?;
        assert!(cast_checked(&db, n, &id, n >= 290)?.vote.is_some());
        ids.push(id);
    }
    let policy = engine::WorkerPolicy {
        first: 274,
        only_epochs: None,
        allow_retired_comparisons: false,
        allow_landed_workers: false,
        last: 295,
        base_revision: REV.into(),
        valid_until: now() + 3600,
        base_worker_sha256: repair::lane_incident(&db, 274, &ids[0])?.unwrap()["worker_sha256"]
            .as_str()
            .unwrap()
            .into(),
    };
    let (_, rows) = agent::review::qualified_fixture(&policy)?;
    let mut template = crate::replay::tests::single_epoch(dir.path(), 290);
    template.workers.get_mut("solana-v1.8.11").unwrap().sha256 = policy.base_worker_sha256;
    let pin = json!({"path":dir.path().join("pin"),"sha256":sha("unused")});
    let mut cfg: engine::Config = serde_json::from_value(json!({
        "destination":rows[0].destination,"rules":pin,"uploader":pin,"ownership":pin,
        "assigned":(274..=295).collect::<Vec<_>>(),"replay":template
    }))?;
    let at = now();
    put(c, GENERATION, &db.generation)?;
    put(c, "inventory", &rows)?;
    put(c, "inventory_at", &at)?;
    put(c, "status_inventory_at", &at)?;
    put(c, "inventory_dest", &rows[0].destination.account)?;
    test(&db, &mut cfg, &ids)
}

fn start(db: &State, cfg: &engine::Config) -> Result<Round> {
    db.transaction(|_| {
        let round = prepare(db, cfg, REV, 4)?.context("missing comparison")?;
        let m = &round.members;
        assert_eq!(
            m.iter().map(|m| m.vote.epoch).collect::<Vec<_>>(),
            [274, 280, 290, 295]
        );
        assert_eq!(m[0].vote.candidate, m[1].vote.candidate);
        assert_eq!(m[2].vote.candidate, m[3].vote.candidate);
        assert_ne!(m[0].vote.candidate, m[2].vote.candidate);
        round.reserve(db)?;
        for peer in m {
            let s = get::<Session>(&db.conn, &key(&peer.id))?.unwrap();
            assert_eq!(s.status, STATUS);
            assert_eq!(s.generation, Some(db.generation));
            assert_eq!(s.compared.as_ref(), Some(&peer.vote.context));
        }
        Ok(round)
    })
}

fn unanimous(candidate: &str) -> Vec<Choice> {
    (0..4)
        .map(|_| Some((candidate.into(), Uuid::new_v4())))
        .collect()
}

// The panel can only replace a planned edit and its ballot. It cannot
// transfer a merge, clear a hold, or authorize a replay.
fn finished(db: &State, round: &Round, choices: Option<&[Choice]>) -> Result<()> {
    let count = |kind: &str| -> Result<u64> {
        Ok(db
            .conn
            .query_row("SELECT count(*) FROM events WHERE kind=?", [kind], |r| {
                r.get(0)
            })?)
    };
    assert_eq!(count("lane_comparison_started")?, 4);
    assert_eq!(
        count("lane_comparison_agreed")?,
        if choices.is_some() { 4 } else { 0 }
    );
    assert_eq!(count(BALLOT)?, if choices.is_some() { 8 } else { 4 });
    assert_eq!(count("lane_shared_merge")?, 0);
    for (i, m) in round.members.iter().enumerate() {
        let n = m.vote.epoch;
        let s = get::<Session>(&db.conn, &key(&m.id))?.unwrap();
        assert_eq!(s.status, "preparing merge");
        assert!(s.generation.is_none());
        assert_eq!(s.compared.as_ref(), Some(&m.vote.context));
        let review = s.review.as_ref().unwrap();
        assert_eq!(review.state, json!({"status":"planned"}));
        assert!(review.commit_pin().is_none());
        let mut expected = m.vote.clone();
        if let Some(answers) = choices {
            let (candidate, thread) = answers[i].as_ref().unwrap();
            expected.candidate.clone_from(candidate);
            expected.thread = *thread;
        } else {
            assert_eq!(
                serde_json::to_value(review)?,
                serde_json::to_value(&m.review)?
            );
        }
        assert_eq!(review.shared_key(n).as_ref(), Some(&expected.candidate));
        let ballot = s.vote.as_ref().unwrap();
        assert_eq!(ballot.thread, expected.thread);
        assert_eq!(
            ballot.receipt,
            sha(serde_json::to_string(&fields(&expected))?)
        );
        assert_eq!(db.epoch(n)?.phase, Phase::Repair);
        assert!(repair::pending_retry(&db.conn, n)?.is_none());
    }
    Ok(())
}

#[test]
fn a_busy_voter_cannot_be_dropped_from_a_comparison() -> Result<()> {
    split(|db, cfg, ids| {
        let c = &db.conn;
        let k = key(&ids[3]);
        let mut s: Session = get(c, &k)?.unwrap();
        s.generation = Some(db.generation);
        s.status = "checking merge".into();
        put(c, &k, &s)?;
        assert!(db.transaction(|_| prepare(db, cfg, REV, 4))?.is_none());
        s.generation = None;
        put(c, &k, &s)?;
        let round = start(db, cfg)?;
        let (_root, id) = add_signed_case(db, 294)?;
        position(c, &diagnostic(db, 294, &id)?.unwrap())?;
        let mut late = cast_checked(db, 294, &id, true)?;
        late.generation = Some(db.generation);
        late.status = "checking merge".into();
        put(c, &key(&id), &late)?;
        let answers = unanimous(&round.members[0].vote.candidate);
        assert!(!db.transaction(|_| round.finish(db, cfg, REV, &answers))?);
        assert_eq!(
            get::<Session>(c, &key(&id))?.unwrap().generation,
            Some(db.generation)
        );
        for member in &round.members {
            let current: Session = get(c, &key(&member.id))?.unwrap();
            assert!(current.generation.is_none());
            assert_eq!(current.vote.unwrap().thread, member.vote.thread);
        }
        Ok(())
    })
}

#[test]
fn either_unanimous_edit_gets_four_new_independent_votes_only() -> Result<()> {
    for selected in [0, 3] {
        split(|db, cfg, _| {
            let round = start(db, cfg)?;
            let answers = unanimous(&round.members[selected].vote.candidate);
            assert!(db.transaction(|_| round.finish(db, cfg, REV, &answers))?);
            finished(db, &round, Some(&answers))?;
            let votes: Vec<_> = local(db, cfg)?.into_iter().map(|m| m.vote).collect();
            assert_eq!(
                consensus::agree(&votes, 274).unwrap().members,
                [274, 280, 290, 295]
            );
            assert!(db.transaction(|_| prepare(db, cfg, REV, 4))?.is_none());
            Ok(())
        })?;
    }
    Ok(())
}

#[test]
fn refused_comparison_spends_the_context_and_keeps_the_original_votes() -> Result<()> {
    for reason in [
        "abstain",
        "dissent",
        "short",
        "extra",
        "duplicate",
        "original",
        "nil",
        "alien",
        "timeout",
        "revision",
        "ownership",
        "hold",
        "pending",
        "pause",
        "drain",
        "intake",
    ] {
        split(|db, cfg, _| {
            let c = &db.conn;
            let mut round = start(db, cfg)?;
            let mut answers = unanimous(&round.members[0].vote.candidate);
            let mut rev = REV;
            match reason {
                "abstain" => answers[3] = None,
                "dissent" => {
                    answers[3].as_mut().unwrap().0 = round.members[3].vote.candidate.clone()
                }
                "short" => {
                    answers.pop();
                }
                "extra" => answers.push(Some((
                    round.members[0].vote.candidate.clone(),
                    Uuid::new_v4(),
                ))),
                "duplicate" => answers[3] = answers[0].clone(),
                "original" => answers[3].as_mut().unwrap().1 = round.members[1].vote.thread,
                "nil" => answers[3].as_mut().unwrap().1 = Uuid::nil(),
                "alien" => answers = unanimous(&sha("not offered")),
                "timeout" => round.until = now() - 1,
                "revision" => rev = "2222222222222222222222222222222222222222",
                "ownership" => cfg.ownership.sha256 = sha("other release"),
                "hold" => {
                    let mut e = db.epoch(290)?;
                    e.held = true;
                    db.save(&mut e, "hold")?;
                }
                "pending" => put(c, "pending_status_295", &json!({"pending":true}))?,
                "pause" | "drain" => put(c, reason, &true)?,
                "intake" => put(c, "recheck_intake:295", &now())?,
                _ => unreachable!(),
            }
            assert!(
                !db.transaction(|_| round.finish(db, cfg, rev, &answers))?,
                "{reason}"
            );
            finished(db, &round, None)?;
            assert_eq!(db.epoch(290)?.held, reason == "hold");
            if reason == "dissent" {
                // All four still qualify and still disagree. Only the spent
                // context prevents another comparison, even with free slots.
                let votes: Vec<_> = local(db, cfg)?.into_iter().map(|m| m.vote).collect();
                assert_eq!(votes.len(), 4);
                assert!(comparable_family(&votes, 4));
                assert!(db.transaction(|_| prepare(db, cfg, REV, 8))?.is_none());
            }
            Ok(())
        })?;
    }
    Ok(())
}

#[test]
fn a_late_write_failure_cannot_commit_a_partial_decision() -> Result<()> {
    split(|db, cfg, _| {
        let round = start(db, cfg)?;
        let choices = unanimous(&round.members[2].vote.candidate);
        db.conn.execute_batch(
            "CREATE TEMP TRIGGER fail_last BEFORE INSERT ON events
             WHEN NEW.epoch=295 AND NEW.kind='lane_comparison_agreed'
             BEGIN SELECT RAISE(ABORT,'last comparison receipt'); END;",
        )?;
        let err = db
            .transaction(|_| round.finish(db, cfg, REV, &choices))
            .unwrap_err();
        assert!(format!("{err:#}").contains("last comparison receipt"));
        for m in &round.members {
            let s = get::<Session>(&db.conn, &key(&m.id))?.unwrap();
            assert_eq!(s.generation, Some(db.generation));
            assert_eq!(s.status, STATUS);
            assert_eq!(s.vote.unwrap().thread, m.vote.thread);
        }
        // A later abstention returns the reservations without another
        // approval or another round of ballot collection.
        assert!(!db.transaction(|_| round.finish(db, cfg, REV, &[]))?);
        finished(db, &round, None)
    })
}

#[test]
fn capacity_and_backoff_never_truncate_a_split_family() -> Result<()> {
    split(|db, cfg, ids| {
        let can_start = |slots| db.transaction(|_| prepare(db, cfg, REV, slots));
        for slots in 0..4 {
            assert!(can_start(slots)?.is_none());
        }
        assert!(can_start(4)?.is_some());
        let k = key(&ids[3]);
        let saved: Session = get(&db.conn, &k)?.unwrap();
        for reason in ["provider", "failure", "offload", "due", "spent"] {
            let mut s: Session = get(&db.conn, &k)?.unwrap();
            match reason {
                "provider" => s.provider_resume = now() + 300,
                "failure" => s.failures = 1,
                "offload" => s.offload_until = now() + 300,
                "due" => s.due = now() + 300,
                "spent" => s.compared.clone_from(&s.merge_context),
                _ => unreachable!(),
            }
            put(&db.conn, &k, &s)?;
            assert!(can_start(4)?.is_none(), "{reason}");
            put(&db.conn, &k, &saved)?;
        }
        assert!(can_start(4)?.is_some());
        Ok(())
    })
}

#[test]
fn controller_restart_discards_comparisons_without_recruiting_the_same_lane_again() -> Result<()> {
    split(|db, cfg, _| {
        let round = start(db, cfg)?;
        db.transaction(|_| recover(db))?;
        for m in &round.members {
            let k = key(&m.id);
            let mut s = get::<Session>(&db.conn, &k)?.unwrap();
            assert_eq!(s.generation, Some(db.generation));
            s.generation = Some(db.generation - 1);
            put(&db.conn, &k, &s)?;
        }
        db.transaction(|_| recover(db))?;
        db.transaction(|_| recover(db))?;
        finished(db, &round, None)?;
        assert_eq!(
            db.conn.query_row(
                "SELECT count(*) FROM events WHERE kind='lane_comparison_interrupted'",
                [],
                |r| r.get::<_, u64>(0)
            )?,
            4
        );
        assert!(db.transaction(|_| prepare(db, cfg, REV, 4))?.is_none());
        Ok(())
    })
}

#[test]
fn a_prior_advisor_or_a_pause_during_a_vote_invalidates_the_round() -> Result<()> {
    for reason in [
        "lane_investigation",
        "lane_conversation_v1",
        "control",
        "release_bound",
    ] {
        split(|db, cfg, _| {
            let round = start(db, cfg)?;
            let choices = unanimous(&round.members[0].vote.candidate);
            if reason == "control" || reason == "release_bound" {
                event(&db.conn, None, reason, &"pause")?;
                event(&db.conn, None, reason, &"resume")?;
            } else {
                evidence(
                    &db.conn,
                    280,
                    reason,
                    &json!({"thread":choices[3].as_ref().unwrap().1}),
                )?;
            }
            assert!(!db.transaction(|_| round.finish(db, cfg, REV, &choices))?);
            finished(db, &round, None)
        })?;
    }
    Ok(())
}

#[test]
fn staggered_proposals_join_the_first_window_without_extending_it() -> Result<()> {
    split(|db, cfg, ids| {
        let c = &db.conn;
        let first = now() - 20;
        for (i, (n, id)) in [274, 280, 290, 295].into_iter().zip(ids).enumerate() {
            let mut s = get::<Session>(c, &key(id))?.unwrap();
            s.status = "preparing merge".into();
            s.due = due(c, n, s.vote.as_ref().unwrap(), first + 5 * i as i64)?;
            assert_eq!(s.due, first + 30);
            put(c, &key(id), &s)?;
        }
        assert!(db.transaction(|_| prepare(db, cfg, REV, 4))?.is_none());
        c.execute(
            "UPDATE settings SET v=json_set(v,'$.due',?) WHERE k GLOB 'lane-agent:*'",
            [now()],
        )?;
        let round = start(db, cfg)?;
        assert_eq!(round.members.len(), 4);
        assert!(!db.transaction(|_| round.finish(db, cfg, REV, &[]))?);
        finished(db, &round, None)
    })
}

#[test]
fn last_vote_collected_on_the_first_overdue_poll_still_joins_its_peers() -> Result<()> {
    split(|db, cfg, ids| {
        let c = &db.conn;
        let at = now();
        for (n, id) in [274, 280, 290, 295].into_iter().zip(ids) {
            let mut s = get::<Session>(c, &key(id))?.unwrap();
            s.status = "preparing merge".into();
            s.due = if n == 295 {
                due(c, n, s.vote.as_ref().unwrap(), at)?
            } else {
                at - 1
            };
            put(c, &key(id), &s)?;
        }
        let last = get::<Session>(c, &key(&ids[3]))?.unwrap();
        assert_eq!(last.due, at);
        let round = start(db, cfg)?;
        assert_eq!(round.members.len(), 4);
        Ok(())
    })
}

#[test]
fn enrolled_peer_cannot_lead_but_can_still_object() -> Result<()> {
    split(|db, cfg, ids| {
        let policy = engine::WorkerPolicy {
            first: 280,
            last: 295,
            only_epochs: Some(vec![280, 295]),
            allow_retired_comparisons: false,
            allow_landed_workers: false,
            base_revision: REV.into(),
            valid_until: now() + 3600,
            base_worker_sha256: cfg.replay.workers["solana-v1.8.11"].sha256.clone(),
        };
        let mut open: Vec<_> = [274, 280, 290, 295]
            .into_iter()
            .zip(ids.iter().cloned())
            .collect();
        open.insert(1, (277, "unrelated".into()));
        // A readiness snapshot from just before E280 was enrolled.
        let ready = BTreeSet::from([274, 280, 290, 295]);
        super::super::tests::enroll(cfg, 280);
        cast_checked(db, 290, &ids[2], false)?;
        cast_checked(db, 295, &ids[3], false)?;
        cast_checked(db, 280, &ids[1], true)?;
        let original = open.clone();
        prefer_builder(db, cfg, &policy, &ready, &mut open)?;
        assert_eq!(open, original);
        assert!(ballots(db, cfg, &open)?.agreement(295).is_none());
        let mut enrolled = cast_checked(db, 280, &ids[1], false)?;
        // The saved review must match the enrolled merge even if this
        // agent subsequently proposed a different patch.
        enrolled.worker_dissent = true;
        put(&db.conn, &key(&ids[1]), &enrolled)?;
        assert!(ballots(db, cfg, &open)?.sharing(295).is_none());
        assert!(ballots(db, cfg, &open)?.agreement(280).is_none());
        enrolled.worker_dissent = false;
        put(&db.conn, &key(&ids[1]), &enrolled)?;
        prefer_builder(db, cfg, &policy, &ready, &mut open)?;
        assert_eq!(
            open.iter().map(|p| p.0).collect::<Vec<_>>(),
            [295, 277, 280, 290, 274]
        );
        Ok(())
    })
}

#[test]
fn a_sparse_grant_prioritizes_a_matching_builder_without_moving_unrelated_work() -> Result<()> {
    split(|db, cfg, ids| {
        let c = &db.conn;
        let policy = engine::WorkerPolicy {
            first: 280,
            last: 295,
            only_epochs: Some(vec![280, 295]),
            allow_retired_comparisons: false,
            allow_landed_workers: false,
            base_revision: REV.into(),
            valid_until: now() + 3600,
            base_worker_sha256: cfg.replay.workers["solana-v1.8.11"].sha256.clone(),
        };
        let mut open: Vec<_> = [274, 280, 290, 295]
            .into_iter()
            .zip(ids.iter().cloned())
            .collect();
        open.insert(1, (277, "unrelated".into()));
        let ready = BTreeSet::from([274, 280, 290, 295]);
        let original = open.clone();
        // Dissent prevents any adjustment, even between two matching peers.
        prefer_builder(db, cfg, &policy, &ready, &mut open)?;
        assert_eq!(open, original);
        let round = start(db, cfg)?;
        let answers = unanimous(&round.members[0].vote.candidate);
        assert!(db.transaction(|_| round.finish(db, cfg, REV, &answers))?);
        let mut deadlines = BTreeSet::new();
        for id in ids.iter() {
            deadlines.insert(get::<Session>(c, &key(id))?.unwrap().due);
        }
        assert_eq!(deadlines.len(), 1);
        let mut expired = policy.clone();
        expired.valid_until = now();
        prefer_builder(db, cfg, &expired, &ready, &mut open)?;
        assert_eq!(open, original);
        prefer_builder(db, cfg, &policy, &ready, &mut open)?;
        assert_eq!(
            open.iter().map(|p| p.0).collect::<Vec<_>>(),
            [280, 277, 274, 290, 295]
        );
        // A previously merged, unlisted source cannot consume a listed
        // peer's independent review, even on an otherwise identical edit.
        let mut previous = policy.clone();
        previous.first = 274;
        previous.only_epochs = None;
        for n in [201, 230, 298] {
            let mut e = db.epoch(n)?;
            e.inventory = "ready-pair".into();
            e.phase = Phase::ReadyPair;
            db.save(&mut e, "fixture")?;
        }
        let (donor, _) = agent::review::qualified_fixture(&previous)?;
        let mut writer: Session = get(c, &key(&ids[0]))?.unwrap();
        writer.review = Some(donor);
        put(c, &key(&ids[0]), &writer)?;
        let mut recipient: Session = get(c, &key(&ids[1]))?.unwrap();
        assert!(!reuse(
            db,
            cfg,
            Some(&policy),
            &open,
            280,
            &ids[1],
            &mut recipient
        )?);
        assert_eq!(
            recipient.review.as_ref().unwrap().state["status"],
            "planned"
        );
        assert!(reuse(
            db,
            cfg,
            Some(&previous),
            &open,
            280,
            &ids[1],
            &mut recipient
        )?);
        assert_eq!(recipient.review.unwrap().state["shared_from"], 274);
        Ok(())
    })
}

#[test]
fn a_split_vote_can_reconcile_one_uncertain_push_for_four_tickets() -> Result<()> {
    split(|db, cfg, ids| {
        let c = &db.conn;
        let round = start(db, cfg)?;
        let answers = unanimous(&round.members[0].vote.candidate);
        assert!(db.transaction(|_| round.finish(db, cfg, REV, &answers))?);
        finished(db, &round, Some(&answers))?;
        let policy = engine::WorkerPolicy {
            first: 274,
            only_epochs: None,
            allow_retired_comparisons: false,
            allow_landed_workers: false,
            last: 295,
            base_revision: REV.into(),
            base_worker_sha256: round.members[0].vote.worker.clone(),
            valid_until: now() + 3600,
        };
        let peers: Vec<_> = [274, 280, 290, 295]
            .into_iter()
            .zip(ids.iter().cloned())
            .collect();
        for n in [201, 230, 298] {
            let mut e = db.epoch(n)?;
            e.inventory = "ready-pair".into();
            e.phase = Phase::ReadyPair;
            db.save(&mut e, "fixture")?;
        }
        let (donor, _) = agent::review::qualified_fixture(&policy)?;
        let merge = donor.state["merge"].as_str().unwrap().to_owned();
        let source = key(&ids[0]);
        let mut sender: Session = get(c, &source)?.unwrap();
        let mut live = serde_json::to_value(&donor)?;
        for (age, has_intent) in [(1800, true), (-3600, true), (0, false)] {
            let mut stale = live.clone();
            stale["checks_started"] = json!(now() - age);
            stale["state"] = json!({"status":"unavailable"});
            if !has_intent {
                stale["intent"] = V::Null;
            }
            sender.review = Some(serde_json::from_value(stale)?);
            put(c, &source, &sender)?;
            let mut peer: Session = get(c, &key(&ids[1]))?.unwrap();
            assert!(!reuse(
                db,
                cfg,
                Some(&policy),
                &peers,
                280,
                &ids[1],
                &mut peer
            )?);
        }
        live["checks_started"] = json!(now());
        let mut uncertain: Review = serde_json::from_value(live)?;
        for status in ["tested", "unavailable", "awaiting_access", "timeout"] {
            uncertain.state = json!({"status":status});
            sender.review = Some(uncertain.clone());
            put(c, &source, &sender)?;
            assert_eq!(
                retained::awaiting(db, cfg, &policy)?,
                BTreeSet::from([merge.clone()])
            );
            assert!(retained::parents(db, cfg, &policy)?.is_empty());
            assert!(offer(db, cfg, &policy)?.is_none());
            // The peers can poll before the writer has reconciled its push.
            // Starting a check now would permanently disqualify the recipient.
            for (n, id) in &peers[1..] {
                let mut s: Session = get(c, &key(id))?.unwrap();
                let before = serde_json::to_value(&s.review)?;
                assert!(
                    reuse(db, cfg, Some(&policy), &peers, *n, id, &mut s)?,
                    "{status}"
                );
                assert_eq!(s.status, "checking shared fix");
                assert_eq!(serde_json::to_value(&s.review)?, before);
                assert!(!s.review.as_ref().unwrap().within_budget());
            }
        }
        sender.review = Some(donor);
        put(c, &source, &sender)?;
        event(
            c,
            Some(274),
            "lane_agent_finished",
            &json!({"status":"merged, awaiting release"}),
        )?;
        for (n, id) in &peers[1..] {
            let mut s: Session = get(c, &key(id))?.unwrap();
            assert!(reuse(db, cfg, Some(&policy), &peers, *n, id, &mut s)?);
            let review = s.review.unwrap();
            assert_eq!(review.state["shared_from"], 274);
            assert!(review.commit_pin().is_none());
        }
        let group = offer(db, cfg, &policy)?.context("no release after reconciliation")?;
        assert_eq!(group.source, 274);
        assert_eq!(group.revision, merge);
        assert_eq!(
            group.reviews.keys().copied().collect::<Vec<_>>(),
            [274, 280, 290, 295]
        );
        for (n, _) in peers {
            assert!(repair::pending_retry(c, n)?.is_none());
        }
        Ok(())
    })
}
