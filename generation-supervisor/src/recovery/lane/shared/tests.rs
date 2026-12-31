use super::*;
use crate::engine::diagnostic::cleanup::worker_tests::signed_fixture;

fn proposed() -> Reply {
    let focus = Focus::Worker18;
    Reply {
        decision: goal::Decision {
            outcome: Outcome::RequestMoreTime,
            handover: None,
            repair_seconds: None,
            activity: None,
            restart_stage: false,
            basis: String::new(),
            focus,
            advice: agent::Advice {
                summary: "Check replay transition.".into(),
                next: "Test the boundary.".into(),
                original: "old()".into(),
                replacement: "new()".into(),
            },
        },
        thread: Uuid::new_v4(),
        revision: "1".repeat(40),
        file: focus.source().0.into(),
        source_sha256: sha("old()"),
        candidate_sha256: Some(sha("new()")),
        check: "syntax_checked".into(),
        comments: vec![],
        goal_status: "blocked".into(),
    }
}

// Build the same position receipt as the checked RPC path. The controller
// has to join it to the exact diagnostic before the lane can vote.
pub(super) fn position(c: &Connection, view: &V) -> Result<()> {
    let m = &view["diagnostic"]["execution_mismatch"];
    let n = view["epoch"].as_u64().unwrap();
    let slot = m["slot"].as_u64().unwrap();
    let binding = sha(serde_json::to_vec(&(
        &view["ticket"],
        &view["attempt"],
        &view["spec_sha256"],
        &view["receipt_sha256"],
        m,
    ))?);
    let mut proof = json!({
        "site":{"operation":view["operation"], "epoch":n, "binding":binding, "slot":slot,
            "transaction":m["transaction"], "signature_sha256":m["signature_sha256"],
            "instruction":m["actual"]["Error"]["InstructionError"]["instruction_index"]},
        "top_level_program":"Vote111111111111111111111111111111111111111",
        "blockhash":bs58::encode([11u8;32]).into_string(),
        "parent_slot":slot-1,"response_sha256":sha("response")
    });
    if m["expected"] != "Success" {
        proof["site"]["chain_error"] = m["expected"]["Error"]["InstructionError"]["error"].clone();
        proof["instruction_data_sha256"] = json!(sha("instruction"));
        proof["ordered_accounts_sha256"] = json!(sha("accounts"));
    }
    let kind = "diagnostic_finalized_position";
    let pin = evidence(c, n, kind, &proof)?;
    put(
        c,
        &format!("{kind}:{}", view["operation"].as_str().unwrap()),
        &pin,
    )
}

fn sample(n: u64, expected: V) -> Result<(V, V)> {
    let c = Connection::open_in_memory()?;
    c.execute_batch(
        "CREATE TABLE settings(k TEXT PRIMARY KEY,v TEXT);
                     CREATE TABLE evidence(epoch INTEGER,kind TEXT,sha TEXT,data TEXT);",
    )?;
    let parent = Uuid::new_v4();
    let incident = json!({"epoch":n,"attempt":1,"operation":parent,"class":"unknown",
        "parent_sha256":sha("parent"),"worker_sha256":sha("worker"),
        "failure_sha256":sha(parent.to_string()),"exhausted":null});
    let mut replay = json!({"epoch":n,"attempt":1,"original":parent,"operation":Uuid::new_v4(),
        "ticket":format!("ticket-{n}"),"state":"failed","production":false,
        "spec_sha256":sha("order"),"receipt_sha256":sha("drain"),
        "diagnostic":{"stderr_hint":"transaction_mismatch","execution_mismatch":{
            "slot":n*planner::SLOTS+3,"entry":0,"transaction":4,"signature_sha256":sha(n.to_string()),
            "expected":expected,"actual":{"Error":{"InstructionError":{
                "instruction_index":2,"error":{"Custom":2}}}}}}});
    assert!(family(n, &incident, &replay).is_none());
    position(&c, &replay)?;
    comparison::attach(&c, &mut replay)?;
    assert_eq!(replay["finalized_position"]["signature_matched"], true);
    Ok((incident, replay))
}

pub(super) fn cast_checked(db: &State, n: u64, id: &str, other: bool) -> Result<Session> {
    let incident = repair::lane_incident(db, n, id)?.unwrap();
    let replay = diagnostic(db, n, id)?.unwrap();
    let context = merge_context(id, &incident, Some(&replay))?;
    let mut reply = proposed();
    if other {
        reply.decision.advice.replacement = "different()".into();
        reply.candidate_sha256 = Some(sha("different()"));
    }
    let review = Review::new(Focus::Worker18, &reply).unwrap();
    let request = json!({"incident":incident,"diagnostic_replay":replay});
    db.transaction(|c| {
        let s = Session {
            vote: cast(db, n, id, &review, &reply, &context, &request)?,
            review: Some(review),
            merge_context: Some(context),
            ..Default::default()
        };
        put(c, &key(id), &s)
    })?;
    Ok(get(&db.conn, &key(id))?.unwrap())
}

fn candidate_config(db: &State, n: u64) -> Result<engine::Config> {
    let template = crate::replay::tests::single_epoch(&db.dir, n);
    let pin = json!({"path":db.dir.join("pin"),"sha256":sha("unused")});
    Ok(serde_json::from_value(json!({
        "destination":{"account":"1".repeat(32),"bucket":crate::r2::BUCKET,
            "public_origin":crate::r2::PUBLIC_ORIGIN},
        "rules":pin,"uploader":pin,"ownership":pin,"assigned":[n],"replay":template
    }))?)
}

pub(super) fn enroll(cfg: &mut engine::Config, n: u64) {
    let base = cfg.replay.workers["solana-v1.8.11"].clone();
    cfg.replay.worker_repairs.insert(
        n,
        crate::replay::WorkerRepair {
            worker: crate::replay::Bound {
                path: base.path.with_file_name("tested-worker"),
                sha256: sha("new worker"),
            },
            base_worker_sha256: base.sha256,
            source_revision: "5".repeat(40),
            ticket_sha256: sha(format!("ticket-{n}")),
            failure_sha256: sha(format!("failure-{n}")),
            diagnostic_drain_sha256: sha(format!("drain-{n}")),
        },
    );
}

#[test]
fn enrolled_worker_cannot_lead_another_range_check_after_restart() -> Result<()> {
    let n = 294;
    let (_root, db, _, id) = signed_fixture(n)?;
    let mut cfg = candidate_config(&db, n)?;
    position(&db.conn, &diagnostic(&db, n, &id)?.unwrap())?;
    let mut s = cast_checked(&db, n, &id, false)?;
    let vote = checked(&db, n, &id, &s)?.unwrap();
    assert!(check_assignment(&db, &cfg, n, &id, &s)?);
    enroll(&mut cfg, n);
    assert!(!check_assignment(&db, &cfg, n, &id, &s)?);
    assert_eq!(checked(&db, n, &id, &s)?, Some(vote));
    s.generation = Some(db.generation - 1);
    s.review.as_mut().unwrap().state["status"] = json!("waiting_release");
    assert!(!check_assignment(&db, &cfg, n, &id, &s)?);
    Ok(())
}

#[test]
fn enrolled_merge_guard_is_scoped_and_keeps_existing_receipts() -> Result<()> {
    use std::os::unix::fs::PermissionsExt;
    let n = 294;
    let (_root, db, _, _) = signed_fixture(n)?;
    let mut cfg = candidate_config(&db, n)?;
    let mut policy = engine::WorkerPolicy {
        first: 274,
        last: 295,
        only_epochs: Some(vec![274, n, 295]),
        base_worker_sha256: cfg.replay.workers["solana-v1.8.11"].sha256.clone(),
        allow_retired_comparisons: false,
        allow_landed_workers: false,
        base_revision: "1".repeat(40),
        valid_until: now() + 600,
    };
    let owner = |cfg: &mut engine::Config, policy: Option<&engine::WorkerPolicy>| -> Result<()> {
        let bytes = serde_json::to_vec(&json!({
            "schema":"generation-supervisor-owner-v1","campaign":db.config.id,"node":db.config.node,
            "boot":boot()?,"destination":cfg.destination,"exclusive":cfg.assigned,
            "rules_sha256":cfg.rules.sha256,"uploader_sha256":cfg.uploader.sha256,
            "source_revision":"a".repeat(40),"prior_writer_drained":true,"conditional_writes_verified":true,
            "valid_until":now()+7200,"transfers":{},"worker_policy":policy
        }))?;
        let path = db.dir.join(format!("owner-{}", sha(&bytes)));
        std::fs::write(&path, &bytes)?;
        std::fs::set_permissions(&path, std::fs::Permissions::from_mode(0o400))?;
        cfg.ownership = crate::r2::Bound {
            path,
            sha256: sha(bytes),
        };
        Ok(())
    };
    let mut planned = Review::new(Focus::Worker18, &proposed()).unwrap();
    owner(&mut cfg, Some(&policy))?;
    assert_eq!(enrollment_block(&cfg, n, &planned)?, None);
    enroll(&mut cfg, n);
    let reason = enrollment_block(&cfg, n, &planned)?.unwrap();
    assert!(reason.contains("already enrolled"));
    assert_eq!(goal::activity_text(reason).as_deref(), Some(reason));
    assert_eq!(enrollment_block(&cfg, 295, &planned)?, None);
    let mut unrelated = proposed();
    unrelated.file = Focus::Delivery.source().0.into();
    let delivery = Review::new(Focus::Delivery, &unrelated).unwrap();
    assert_eq!(enrollment_block(&cfg, n, &delivery)?, None);
    let (mut donor, _) = agent::review::qualified_fixture(&policy)?;
    assert_eq!(enrollment_block(&cfg, n, &donor)?, None);
    // A tested intent has no published head. Preserve the original
    // commit so the owner can reconcile an uncertain response.
    let commit = donor.commit_pin();
    donor.state = json!({"status":"tested","receipt":donor.state["receipt"],
        "tree":donor.state["tree"],"base":policy.base_revision,
        "candidate_sha256":donor.state["candidate_sha256"]});
    assert!(donor.commit_pin().is_some());
    assert_eq!(enrollment_block(&cfg, n, &donor)?, Some(reason));
    assert_eq!(donor.commit_pin(), commit);
    for status in ["merged", "rejected"] {
        planned.state["status"] = json!(status);
        assert_eq!(enrollment_block(&cfg, n, &planned)?, None);
    }
    planned.state["status"] = json!("waiting_release");
    policy.valid_until = now() - 1;
    owner(&mut cfg, Some(&policy))?;
    assert_eq!(enrollment_block(&cfg, n, &planned)?, Some(reason));
    policy.only_epochs = Some(vec![274, 295]);
    owner(&mut cfg, Some(&policy))?;
    assert_eq!(enrollment_block(&cfg, n, &planned)?, None);
    owner(&mut cfg, None)?;
    assert_eq!(enrollment_block(&cfg, n, &planned)?, None);
    cfg.ownership.sha256 = sha("different owner");
    assert!(enrollment_block(&cfg, n, &planned).is_err());
    Ok(())
}

#[test]
fn four_independent_closed_replays_require_the_same_checked_fix() -> Result<()> {
    let mut votes = vec![];
    let mut dissent = None;
    for n in [274, 280, 290, 295] {
        let (_temp, db, epoch, id) = signed_fixture(n)?;
        let raw = diagnostic(&db, n, &id)?.unwrap();
        assert_eq!(raw["state"], "failed");
        assert!(cast_checked(&db, n, &id, false)?.vote.is_none());
        position(&db.conn, &raw)?;
        let s = cast_checked(&db, n, &id, false)?;
        votes.push(checked(&db, n, &id, &s)?.unwrap());
        if n == 290 {
            let newer = cast_checked(&db, n, &id, true)?;
            dissent = checked(&db, n, &id, &newer)?;
        }
        assert_eq!(db.epoch(n)?, epoch);
        assert!(repair::pending_retry(&db.conn, n)?.is_none());
    }
    let agreement = consensus::agree(&votes, 274).unwrap();
    assert_eq!(agreement.members, [274, 280, 290, 295]);
    votes[2] = dissent.unwrap();
    assert!(consensus::agree(&votes, 274).is_none());
    Ok(())
}

#[test]
fn changed_or_unavailable_votes_are_never_counted() -> Result<()> {
    let n = 294;
    let (_temp, db, _, id) = signed_fixture(n)?;
    let cfg = candidate_config(&db, n)?;
    position(&db.conn, &diagnostic(&db, n, &id)?.unwrap())?;
    let mut s = cast_checked(&db, n, &id, false)?;
    let check = |s: &Session| checked(&db, n, &id, s);
    let yes = check(&s)?.unwrap();
    for status in ["rejected", "timeout", "contended", "awaiting_access"] {
        s.review.as_mut().unwrap().state["status"] = json!(status);
        assert!(check(&s)?.is_none(), "{status}");
    }
    for status in [
        "waiting_release",
        "awaiting_access",
        "unavailable",
        "contended",
        "waiting_inventory",
    ] {
        s.review.as_mut().unwrap().state["status"] = json!(status);
        assert!(check_assignment(&db, &cfg, n, &id, &s)?);
        s.generation = Some(db.generation - 1);
        assert!(check_assignment(&db, &cfg, n, &id, &s)?);
        s.generation = Some(db.generation);
        assert!(!check_assignment(&db, &cfg, n, &id, &s)?);
        s.generation = None;
        assert!(check(&s)?.is_none());
    }
    s.review.as_mut().unwrap().state["status"] = json!("planned");
    s.generation = Some(db.generation);
    assert!(check(&s)?.is_none());
    assert_eq!(family_vote(&db, n, &id, &s)?.as_ref(), Some(&yes));
    for old in [db.generation - 1, db.generation + 1] {
        s.generation = Some(old);
        assert!(family_vote(&db, n, &id, &s)?.is_none());
    }
    s.generation = Some(db.generation);
    s.merge_context = Some(sha("superseded incident"));
    assert!(family_vote(&db, n, &id, &s)?.is_none());
    s.merge_context = Some(yes.context.clone());
    s.generation = None;
    s.status = INTERVENTION.into();
    assert!(check(&s)?.is_none());
    s.status.clear();
    s.merge_context = Some(sha("other"));
    assert!(check(&s)?.is_none());
    s.merge_context = Some(yes.context.clone());
    s.vote.as_mut().unwrap().thread = Uuid::new_v4();
    assert!(check(&s).is_err());
    s.vote.as_mut().unwrap().thread = yes.thread;
    put(&db.conn, &format!("recheck_intake:{n}"), &10)?;
    put(&db.conn, "status_inventory_at", &10)?;
    assert!(check(&s)?.is_none());
    put(&db.conn, "status_inventory_at", &11)?;
    assert_eq!(check(&s)?, Some(yes));
    assert_eq!(
        db.conn
            .execute("UPDATE evidence SET data=data||' ' WHERE kind=?", [BALLOT])?,
        1
    );
    assert!(check(&s).is_err());
    Ok(())
}

#[test]
fn only_a_matching_in_flight_objection_can_prevent_sharing() -> Result<()> {
    let mut group = Ballots::default();
    for n in [274, 280, 290, 295] {
        let (_root, db, _, id) = signed_fixture(n)?;
        position(&db.conn, &diagnostic(&db, n, &id)?.unwrap())?;
        let mut s = cast_checked(&db, n, &id, n == 295)?;
        if n >= 290 {
            s.generation = Some(db.generation);
        }
        let v = family_vote(&db, n, &id, &s)?.unwrap();
        if n >= 290 {
            group.in_flight.push(v);
        } else {
            group.votes.push(v);
        }
    }
    assert!(group.agreement(274).is_none());
    assert!(group.agreement(280).is_none());
    let mut other = group.in_flight.pop().unwrap();
    let pair = group.agreement(274).unwrap();
    assert_eq!(pair.members, [274, 280]);
    assert!(group.agreement(290).is_none());
    other.worker = sha("other worker");
    group.in_flight.push(other);
    assert_eq!(group.agreement(280).as_ref(), Some(&pair));
    group.in_flight[1].worker = group.votes[0].worker.clone();
    group.in_flight[1].family = Family::Signed(sha("other program"));
    assert_eq!(group.agreement(280), Some(pair));
    group.votes.pop();
    assert!(group.agreement(274).is_none());
    Ok(())
}

#[test]
fn only_a_current_tested_peer_in_the_agreement_can_delay_a_planned_review() -> Result<()> {
    let mut votes = Vec::new();
    let mut reviews = BTreeMap::new();
    for n in [274, 280, 290, 295, 298, 300] {
        let (mut incident, replay) = sample(n, json!("Success"))?;
        if n == 298 {
            incident["parent_sha256"] = json!(sha("other parent"));
        } else if n == 300 {
            incident["worker_sha256"] = json!(sha("other worker"));
        }
        let reply = proposed();
        let review = Review::new(Focus::Worker18, &reply).unwrap();
        let id = replay["ticket"].as_str().unwrap();
        let context = merge_context(id, &incident, Some(&replay))?;
        votes.push(
            vote(
                n,
                id,
                &review,
                reply.thread,
                &context,
                &incident,
                family(n, &incident, &replay).map(Family::Signed),
            )
            .unwrap(),
        );
        reviews.insert(n, review);
    }
    let group = consensus::agree(&votes, 280).unwrap();
    assert_eq!(group.members, [274, 280, 290, 295]);
    let tested = |at: i64| -> Result<Review> {
        let mut raw = serde_json::to_value(Review::new(Focus::Worker18, &proposed()).unwrap())?;
        raw["state"]["status"] = json!("tested");
        raw["checks_started"] = json!(at);
        Ok(serde_json::from_value(raw)?)
    };
    // Unrelated writes and our own outstanding write cannot delay peers.
    for n in [298, 300, 280] {
        reviews.insert(n, tested(now())?);
        assert!(wait_for_write(280, &group, &reviews).is_none());
    }
    reviews.insert(280, Review::new(Focus::Worker18, &proposed()).unwrap());
    reviews.insert(290, tested(now())?);
    assert_eq!(wait_for_write(280, &group, &reviews), Some(&290));
    for status in ["planned", "merged", "rejected", "timeout"] {
        reviews.get_mut(&290).unwrap().state["status"] = json!(status);
        assert!(wait_for_write(280, &group, &reviews).is_none(), "{status}");
    }
    for start in [now() - 1800, now() + 3600] {
        reviews.insert(290, tested(start)?);
        assert!(wait_for_write(280, &group, &reviews).is_none());
    }
    Ok(())
}

#[test]
fn family_keeps_chain_failure_separate_from_success_and_requires_the_same_site() -> Result<()> {
    let (incident, replay) = sample(280, json!("Success"))?;
    let key = family(280, &incident, &replay).unwrap();
    let (other, failed) = sample(
        280,
        json!({"Error":{"InstructionError":{
        "instruction_index":2,"error":{"Custom":3}}}}),
    )?;
    assert_eq!(failed["finalized_position"]["chain_success"], false);
    assert_ne!(family(280, &other, &failed).unwrap(), key);
    let (old, old_replay) = sample(232, json!("Success"))?;
    assert_ne!(family(232, &old, &old_replay).unwrap(), key);
    for (path, bad) in [
        ("/state", json!("completed")),
        ("/production", json!(true)),
        ("/original", json!(Uuid::new_v4())),
        ("/attempt", json!(2)),
        ("/finalized_position/signature_matched", json!(false)),
        ("/finalized_position/instruction", json!(1)),
        ("/finalized_position/top_level_program", json!("unknown")),
        ("/diagnostic/execution_mismatch", V::Null),
    ] {
        let mut changed = replay.clone();
        *changed.pointer_mut(path).unwrap() = bad;
        assert!(family(280, &incident, &changed).is_none(), "{path}");
    }
    let mut denied = incident.clone();
    denied["class"] = json!("access");
    assert!(family(280, &denied, &replay).is_none());
    Ok(())
}

#[test]
fn four_peers_adopt_one_tested_build_and_keep_separate_tickets() -> Result<()> {
    four_peers(None)
}

#[test]
fn four_nonconsecutive_peers_share_only_within_the_approved_list() -> Result<()> {
    four_peers(Some(vec![274, 280, 290, 295]))
}

fn four_peers(only_epochs: Option<Vec<u64>>) -> Result<()> {
    release_scenario(only_epochs, false)
}

#[test]
fn retired_comparisons_cannot_share_a_build_even_with_identical_edits() -> Result<()> {
    release_scenario(Some(vec![274, 280, 290, 295]), true)
}

fn release_scenario(only_epochs: Option<Vec<u64>>, individual: bool) -> Result<()> {
    use crate::engine::diagnostic::cleanup::worker_tests::{add_completed_case, add_signed_case};
    let dir = tempfile::tempdir()?;
    let db = State::open(
        &dir.path().join("campaign"),
        Some(Campaign::new(node()?, 201, 300, dir.path().join("epochs"))?),
        true,
    )?;
    let c = &db.conn;
    let mut roots = vec![];
    let mut peers = vec![];
    for n in [274, 280, 290, 295] {
        let (tmp, id) = if individual {
            add_completed_case(&db, n)?
        } else {
            add_signed_case(&db, n)?
        };
        roots.push(tmp);
        if !individual {
            position(c, &diagnostic(&db, n, &id)?.unwrap())?;
        }
        cast_checked(&db, n, &id, false)?;
        peers.push((n, id));
    }
    let policy = engine::WorkerPolicy {
        first: 274,
        only_epochs,
        allow_retired_comparisons: individual,
        allow_landed_workers: false,
        last: 295,
        base_revision: "1".repeat(40),
        valid_until: now() + 3600,
        base_worker_sha256: repair::lane_incident(&db, 274, &peers[0].1)?.unwrap()["worker_sha256"]
            .as_str()
            .unwrap()
            .into(),
    };
    let (donor, rows) = agent::review::qualified_fixture(&policy)?;
    let mut template = crate::replay::tests::single_epoch(dir.path(), 290);
    template.workers.get_mut("solana-v1.8.11").unwrap().sha256 = policy.base_worker_sha256.clone();
    let pin = json!({"path":dir.path().join("pin"),"sha256":sha("unused")});
    // E294 is assigned but excluded from the sparse grant. Its independent
    // dissent must still be respected when evaluating a later agreement.
    let assigned = if policy.only_epochs.is_some() {
        vec![274, 280, 290, 294, 295]
    } else {
        (274..=295).collect()
    };
    let cfg: engine::Config = serde_json::from_value(json!({
        "destination":rows[0].destination,"rules":pin,"uploader":pin,"ownership":pin,
        "assigned":assigned,"replay":template
    }))?;
    for n in [201, 230, 298] {
        let mut e = db.epoch(n)?;
        e.inventory = "ready-pair".into();
        e.phase = Phase::ReadyPair;
        db.save(&mut e, "fixture")?;
    }
    let at = now();
    put(c, GENERATION, &db.generation)?;
    put(c, "inventory", &rows)?;
    put(c, "inventory_at", &at)?;
    put(c, "status_inventory_at", &at)?;
    put(c, "inventory_dest", &rows[0].destination.account)?;
    let source = key(&peers[0].1);
    let mut s: Session = get(c, &source)?.unwrap();
    s.review = Some(donor);
    put(c, &source, &s)?;
    event(
        c,
        Some(274),
        "lane_agent_finished",
        &json!({"status":"merged, awaiting release"}),
    )?;
    if individual {
        let votes = ballots(&db, &cfg, &peers)?.votes;
        assert_eq!(votes.len(), 4);
        assert_eq!(
            votes
                .iter()
                .map(|v| &v.family)
                .collect::<BTreeSet<_>>()
                .len(),
            4
        );
        for v in &votes {
            assert!(matches!(v.family, Family::Individual { .. }));
            assert_eq!(v.candidate, votes[0].candidate);
            assert!(consensus::agree(&votes, v.epoch).is_none());
            assert!(repair::pending_retry(c, v.epoch)?.is_none());
        }
        for (n, id) in &peers[1..] {
            let mut receiver: Session = get(c, &key(id))?.unwrap();
            assert!(!reuse(
                &db,
                &cfg,
                Some(&policy),
                &peers,
                *n,
                id,
                &mut receiver
            )?);
        }
        let mut disabled = policy.clone();
        disabled.allow_retired_comparisons = false;
        assert!(offer(&db, &cfg, &disabled)?.is_none());
    } else {
        assert!(offer(&db, &cfg, &policy)?.is_none());
        // An earlier ticket started its own merge in this same poll. Its
        // original vote still disagrees with the already merged candidate.
        let busy = &peers[3].1;
        let mut checking = cast_checked(&db, 295, busy, true)?;
        checking.generation = Some(db.generation);
        checking.status = "checking merge".into();
        checking.review.as_mut().unwrap().start_checks();
        put(c, &key(busy), &checking)?;
        let receiver = &peers[2].1;
        let mut planned: Session = get(c, &key(receiver))?.unwrap();
        assert!(!reuse(
            &db,
            &cfg,
            Some(&policy),
            &peers,
            290,
            receiver,
            &mut planned
        )?);
        let solo = offer(&db, &cfg, &policy)?.context("independent donor")?;
        assert_eq!(solo.source, 274);
        assert!(solo.agreement.is_none());
        assert_eq!(solo.reviews.len(), 1);
        cast_checked(&db, 295, busy, false)?;
        for (n, id) in &peers[1..] {
            let mut receiver: Session = get(c, &key(id))?.unwrap();
            assert!(reuse(
                &db,
                &cfg,
                Some(&policy),
                &peers,
                *n,
                id,
                &mut receiver
            )?);
            assert_eq!(receiver.review.unwrap().state["shared_from"], 274);
        }
    }
    let proposal = offer(&db, &cfg, &policy)?.context("missing release proposal")?;
    assert_eq!(proposal.source, 274);
    assert_eq!(
        retained::awaiting(&db, &cfg, &policy)?,
        BTreeSet::from([proposal.revision.clone()])
    );
    assert!(retained::parents(&db, &cfg, &policy)?.is_empty());
    assert_eq!(proposal.image.sha256, sha("worker repaired"));
    assert_eq!(proposal.agreement.is_some(), !individual);
    assert_eq!(
        proposal.reviews.keys().copied().collect::<Vec<_>>(),
        if individual {
            vec![274]
        } else {
            vec![274, 280, 290, 295]
        }
    );
    for (n, id) in &peers {
        assert_eq!(db.epoch(*n)?.phase, Phase::Repair);
        assert!(repair::pending_retry(c, *n)?.is_none());
        let s: Session = get(c, &key(id))?.unwrap();
        if individual && *n != 274 {
            assert!(s.review.unwrap().state["shared_from"].is_null());
            continue;
        }
        assert_eq!(
            sha(serde_json::to_vec(&s.review.unwrap())?),
            proposal.reviews[n]
        );
    }
    let active: engine::Release = serde_json::from_value(json!({
        "schema":"generation-supervisor-owner-v1","campaign":db.config.id,"node":db.config.node,"boot":boot()?,
        "destination":cfg.destination,"exclusive":cfg.assigned,"rules_sha256":cfg.rules.sha256,
        "uploader_sha256":cfg.uploader.sha256,"source_revision":"a".repeat(40),"prior_writer_drained":true,
        "conditional_writes_verified":true,"valid_until":policy.valid_until,"transfers":{},"worker_policy":policy,
        "trace_sender":{"node":pin,"source_revision":"b".repeat(40),"base_node_sha256":template.node.sha256,
        "workers":{"solana-v1.8.11":policy.base_worker_sha256}}
    }))?;
    let draft = || engine::automatic_candidates(&db, &cfg, &active, &policy, &proposal);
    let (next, release) = draft()?;
    if individual {
        assert_eq!(
            next.replay
                .worker_repairs
                .keys()
                .copied()
                .collect::<Vec<_>>(),
            [274]
        );
        assert_eq!(
            next.replay.worker_repairs,
            release.trace_sender.as_ref().unwrap().worker_repairs
        );
        let mut fake = offer(&db, &cfg, &policy)?.unwrap();
        fake.agreement = Some(sha("fabricated"));
        assert!(engine::automatic_candidates(&db, &cfg, &active, &policy, &fake).is_err());
        fake.reviews.insert(280, sha("different ticket"));
        assert!(engine::automatic_candidates(&db, &cfg, &active, &policy, &fake).is_err());
        let mut disabled = policy.clone();
        disabled.allow_retired_comparisons = false;
        let mut other = active.clone();
        other.worker_policy = Some(disabled.clone());
        assert!(engine::automatic_candidates(&db, &cfg, &other, &disabled, &proposal).is_err());
        put(c, "pending_status_274", &json!({"unresolved":true}))?;
        assert!(draft().is_err());
        assert!(offer(&db, &cfg, &policy)?.is_none());
        return Ok(());
    }
    let mut narrower = policy.clone();
    narrower.only_epochs = Some(vec![274, 290, 295]);
    let mut narrowed = active.clone();
    narrowed.worker_policy = Some(narrower.clone());
    narrower.validate(&cfg, &narrowed)?;
    assert!(engine::automatic_candidates(&db, &cfg, &narrowed, &narrower, &proposal).is_err());
    assert!(offer(&db, &cfg, &narrower)?.is_none());
    let fixes = &next.replay.worker_repairs;
    assert_eq!(fixes.len(), 4);
    assert_eq!(
        fixes,
        &release.trace_sender.as_ref().unwrap().worker_repairs
    );
    assert_eq!(
        fixes
            .values()
            .map(|f| &f.ticket_sha256)
            .collect::<BTreeSet<_>>()
            .len(),
        4
    );
    assert_eq!(
        fixes
            .values()
            .map(|f| &f.diagnostic_drain_sha256)
            .collect::<BTreeSet<_>>()
            .len(),
        4
    );
    assert!(fixes.values().all(|f| f.worker == proposal.image));
    assert!(cfg.replay.worker_repairs.is_empty());
    assert!(
        active
            .trace_sender
            .as_ref()
            .unwrap()
            .worker_repairs
            .is_empty()
    );
    put(c, "pending_status_280", &json!({"unresolved":true}))?;
    assert!(draft().is_err());
    let subset = offer(&db, &cfg, &policy)?.unwrap();
    assert_eq!(
        subset.reviews.keys().copied().collect::<Vec<_>>(),
        [274, 290, 295]
    );
    assert_eq!(subset.agreement, proposal.agreement);
    put(c, "pending_status_280", &V::Null)?;
    let mut occupied = rows.clone();
    occupied[280 - 201].pair.archive = rows[0].pair.archive.clone();
    put(c, "inventory", &occupied)?;
    assert!(draft().is_err());
    assert_eq!(offer(&db, &cfg, &policy)?, Some(subset));
    put(c, "inventory", &rows)?;
    let mut stale = policy.clone();
    stale.valid_until = now();
    assert!(offer(&db, &cfg, &stale)?.is_none());
    put(c, "status_inventory_at", &(at - 1))?;
    assert!(offer(&db, &cfg, &policy)?.is_none());
    put(c, "status_inventory_at", &at)?;
    let mut held = db.epoch(290)?;
    held.held = true;
    db.save(&mut held, "hold")?;
    let remaining = offer(&db, &cfg, &policy)?.unwrap();
    assert!(!remaining.reviews.contains_key(&290));
    assert_ne!(remaining, proposal);
    let (partial, owner) = engine::automatic_candidates(&db, &cfg, &active, &policy, &remaining)?;
    assert!(offer(&db, &partial, &policy)?.is_none());
    assert!(retained::awaiting(&db, &partial, &policy)?.is_empty());
    let binding = sha("active release");
    db.transaction(|_| retain_build(&db, &partial, &policy, &remaining, &binding))?;
    // The original source may be entirely compacted before a peer returns.
    c.execute("UPDATE tickets SET result='{}' WHERE epoch=274", [])?;
    held.held = false;
    db.save(&mut held, "resume")?;
    c.execute("DELETE FROM settings WHERE k=?", [&source])?;
    assert!(offer(&db, &partial, &policy)?.is_none());
    event(c, None, "release_bound", &sha("another release"))?;
    assert!(offer(&db, &partial, &policy)?.is_none());
    event(c, None, "release_bound", &binding)?;
    let late = offer(&db, &partial, &policy)?.context("omitted late review")?;
    assert_eq!(late.source, 274);
    assert_eq!(late.reviews.keys().copied().collect::<Vec<_>>(), [290]);
    let (all, _) = engine::automatic_candidates(&db, &partial, &owner, &policy, &late)?;
    assert_eq!(all.replay.worker_repairs, *fixes);
    let mut drift = partial.clone();
    drift
        .replay
        .worker_repairs
        .get_mut(&274)
        .unwrap()
        .worker
        .sha256 = sha("new");
    assert!(offer(&db, &drift, &policy)?.is_none());
    c.execute(
        "DELETE FROM events WHERE kind='lane_shared_merge' AND epoch=290",
        [],
    )?;
    assert!(offer(&db, &partial, &policy)?.is_none());
    // A new independent proposal after compaction can earn a separate
    // receipt. An explicitly conflicting vote in this family prevents it.
    let mut installed = partial.clone();
    let owner_path = dir.path().join("owner");
    let bytes = serde_json::to_vec(&owner)?;
    std::fs::write(&owner_path, &bytes)?;
    installed.ownership = crate::r2::Bound {
        path: owner_path,
        sha256: sha(bytes),
    };
    let peer = &peers[2].1;
    let mut ballot = cast_checked(&db, 290, peer, false)?;
    let peer_only = vec![(290, peer.clone())];
    let dissent = add_signed_case(&db, 294)?;
    position(c, &diagnostic(&db, 294, &dissent.1)?.unwrap())?;
    let mut objection = cast_checked(&db, 294, &dissent.1, true)?;
    let mut with_dissent = peer_only.clone();
    with_dissent.push((294, dissent.1.clone()));
    assert!(!reuse(
        &db,
        &installed,
        Some(&policy),
        &with_dissent,
        290,
        peer,
        &mut ballot
    )?);
    objection.generation = Some(db.generation);
    objection.status = "checking merge".into();
    put(c, &key(&dissent.1), &objection)?;
    assert!(!reuse(
        &db,
        &installed,
        Some(&policy),
        &with_dissent,
        290,
        peer,
        &mut ballot
    )?);
    c.execute("UPDATE tickets SET result='{}' WHERE epoch=294", [])?;
    assert!(reuse(
        &db,
        &installed,
        Some(&policy),
        &peer_only,
        290,
        peer,
        &mut ballot
    )?);
    let current = offer(&db, &installed, &policy)?.context("fresh late agreement")?;
    assert_eq!(current.source, 274);
    assert_eq!(current.reviews.len(), 1);
    assert!(current.reviews.contains_key(&290));
    c.execute("UPDATE tickets SET result=NULL WHERE epoch=294", [])?;
    assert!(offer(&db, &installed, &policy)?.is_none());
    c.execute("UPDATE tickets SET result='{}' WHERE epoch=294", [])?;
    c.execute(
        "UPDATE settings SET v=json_set(v,'$.campaign',?) WHERE k LIKE 'checked-build:%'",
        [Uuid::new_v4().to_string()],
    )?;
    assert!(offer(&db, &installed, &policy).is_err());
    Ok(())
}
