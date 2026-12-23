use super::*;
use tempfile::{TempDir, tempdir};

fn init() -> (TempDir, State) {
    let tmp = tempdir().unwrap();
    let campaign = Campaign::new("offline".into(), 201, 202, tmp.path().join("artifacts")).unwrap();
    let db = State::open(&tmp.path().join("state"), Some(campaign), true).unwrap();
    db.transaction(|c| state::put(c, "pause", &false)).unwrap();
    (tmp, db)
}
fn fail(db: &State, epoch: u64, phase: Phase, why: &str) -> Ticket {
    let mut e = db.epoch(epoch).unwrap();
    e.transition(Phase::Repair, "test failure").unwrap();
    let id = db
        .transaction(|c| {
            let id = issue(c, &e, phase, why)?;
            state::record(c, &mut e, "failed")?;
            Ok(id)
        })
        .unwrap();
    lookup(&db.conn, &id).unwrap()
}
fn task(db: &State, t: &Ticket) -> Task {
    Task {
        cfg: Config {
            enabled: true,
            repository: "/enrolled".into(),
            revision: "a".repeat(40),
            allowed_files: vec![EDITABLE[0].into()],
            sandbox_root: "/offline".into(),
            ..Default::default()
        },
        generation: db.generation,
        campaign: db.config.clone(),
        ticket: t.clone(),
        db: db.dir.join("state.db"),
        context: history(&db.conn, t).unwrap(),
        turn: 3,
    }
}
fn patch() -> String {
    format!(
        "--- a/{0}\n+++ b/{0}\n@@ -1,3 +1,3 @@\n line\n-before\n+after\n end\n",
        EDITABLE[0]
    )
}
fn envelope(task: &Task, diagnosis: &str, diff: &str) -> Value {
    let data = json!({"ticket":task.ticket.id,"attempt":task.ticket.attempt,"turn":task.turn,
        "diagnosis":diagnosis,"summary":"Proposed narrow fix","patch":diff,"min_disk_bytes":0,"min_ram_bytes":0});
    json!({"model":MODEL,"status":"completed","output":[{"type":"message","role":"assistant",
        "status":"completed","content":[{"type":"output_text","text":data.to_string()}]}]})
}
fn advice(task: &Task, diagnosis: &str) -> Reply {
    Reply::Advice {
        advice: Box::new(provider::parse(task, &envelope(task, diagnosis, "")).unwrap()),
        tests: None,
    }
}
fn finish(db: &State, t: &Task, reply: Reply) -> Queue {
    let mut q = Queue {
        config: sha(serde_json::to_vec(&t.cfg).unwrap()),
        sent: t.turn,
        evidence_seq: evidence_seq(&db.conn, &t.ticket.id).unwrap(),
        ..Default::default()
    };
    db.transaction(|c| {
        complete(c, &t.ticket, &mut q, &t.cfg, reply)?;
        state::put(c, &key(&t.ticket.id), &q)
    })
    .unwrap();
    q
}
fn consume(db: &State, out: &Outcome) {
    let mut e = db.epoch(out.epoch).unwrap();
    db.transaction(|c| {
        record(c, out)?;
        e.transition(Phase::ValidateFix, "parent validation")?;
        e.transition(
            if out.retry {
                Phase::Reconcile
            } else {
                Phase::Attention
            },
            "decision",
        )?;
        state::record(c, &mut e, "repaired")
    })
    .unwrap();
}

#[test]
fn disabled_keeps_ticket_and_operator_blocker_without_inference() {
    let (_tmp, db) = init();
    let t = fail(&db, 201, Phase::Generate, "replay panicked at entry.rs");
    assert!(tick(&db, &Config::default()).unwrap().is_empty());
    assert!(db.epoch(201).unwrap().reason.contains("GPT Astra Ultra"));
    assert!(pending(&db.conn, &t).unwrap());
    assert_eq!(active(&db), 0);
    let mut cfg = task(&db, &t).cfg;
    cfg.validate().unwrap();
    cfg.model = "substitute".into();
    assert!(cfg.validate().is_err());
    cfg.model = MODEL.into();
    cfg.allowed_files
        .push("generation-supervisor/src/repair.rs".into());
    assert!(cfg.validate().is_err());
    assert!(serde_json::from_value::<Config>(json!({"api_key":"forbidden"})).is_err());
}
#[test]
fn unavailable_preserves_ticket_and_coalesces_blocker() {
    let (_tmp, db) = init();
    let t = fail(&db, 201, Phase::Acquire, "permission denied");
    let t2 = fail(&db, 202, Phase::Upload, "credentials unavailable");
    assert_eq!(t.incident, t2.incident);
    let task = task(&db, &t);
    let q = finish(&db, &task, Reply::Unavailable("unsupported model"));
    assert!(q.ready.is_none() && q.due > now());
    assert!(
        state::get::<Value>(&db.conn, "repair-provider-block")
            .unwrap()
            .is_some()
    );
    assert!(pending(&db.conn, &t).unwrap());
    assert!(pending(&db.conn, &t2).unwrap());
}
#[test]
fn replay_requires_whole_specific_terminal_diagnostic() {
    let line = "error: unexpected HTTP status 503 Service Unavailable fetching https://files.old-faithful.net/253/epoch-253.car\n";
    for status in [
        "429 Too Many Requests",
        "500 Internal Server Error",
        "502 Bad Gateway",
        "503 Service Unavailable",
        "504 Gateway Timeout",
    ] {
        let example = line.replace("503 Service Unavailable", status);
        assert!(transient_replay(example.as_bytes()));
        assert!(transient_replay_for(253, example.as_bytes()));
        assert!(transient_replay_for(254, example.as_bytes()));
        assert!(!transient_replay_for(255, example.as_bytes()));
    }
    let timeout = "error: firehose error at slot 109296001: Timeout while waiting for operation: fetch_epoch_stream\n";
    for op in [
        "fetch_epoch_stream",
        "read_raw_header",
        "seek_to_slot",
        "read_until_block",
    ] {
        let example = timeout.replace("fetch_epoch_stream", op);
        assert!(transient_replay_for(253, example.as_bytes()));
        assert!(!transient_replay_for(201, example.as_bytes()));
    }
    for bad in [
        "timeout".to_string(),
        "temporary_transport".to_string(),
        "timeout reading next block, retrying (will restart)...\n".into(),
        line.replace("503 Service Unavailable", "403 Forbidden"),
        line.replace("old-faithful.net", "old-faithful.net.example.org"),
        line.replace("epoch-253", "epoch-252"),
        line.replace("253", "0253"),
        line.replace(".car", ".car?token=untrusted"),
        timeout.replace("fetch_epoch_stream", "initialize_worker"),
        timeout.replace("109296001", "109296001.1"),
        timeout.replace("109296001", "1"),
        timeout.trim_end().into(),
        format!("node warning: {timeout}"),
        format!("error: checksum mismatch\n{timeout}"),
        format!("panic\n{line}"),
        format!("{timeout}terminal error\n"),
        format!("{line}\n"),
        format!("{line}{line}"),
        format!("{}\n{line}", " ".repeat(65536)),
    ] {
        assert!(!transient_replay(bad.as_bytes()));
    }
    assert!(!transient_replay(
        &[&[0xffu8][..], line.as_bytes()].concat()
    ));
}
#[test]
fn fresh_replay_requires_exact_guard_classification_and_drain() {
    for phase in [Phase::Warmup, Phase::Generate] {
        for (reason, drained, retry) in [
            ("temporary_transport", true, true),
            ("temporary_transport", false, false),
            ("transport_timeout", true, false),
            ("TEMPORARY_TRANSPORT", true, false),
            ("temporary_transport error", true, false),
        ] {
            let (_tmp, db) = init();
            let actual = Uuid::new_v4();
            db.conn
                .execute(
                    "INSERT INTO effects VALUES(?,201,1,100,'warmup',?,?)",
                    params![
                        actual.to_string(),
                        json!({"attempt":0}).to_string(),
                        json!({"exit":1}).to_string()
                    ],
                )
                .unwrap();
            let t = fail(&db, 201, phase, reason);
            if drained {
                let hash = state::evidence(
                    &db.conn,
                    201,
                    "drain",
                    &json!({"id":actual,"epoch":201,"physically_drained":true,"exit":1}),
                )
                .unwrap();
                state::put(&db.conn, &format!("transient:201:{}", t.attempt), &hash).unwrap();
            }
            let out = tick(&db, &Config::default()).unwrap().pop();
            let q = queue(&db.conn, &t.id).unwrap();
            assert_eq!(q.sent, 0);
            if retry {
                let out = out.unwrap();
                assert!(out.retry && out.patch.is_none() && out.proof.is_none());
                assert_eq!(out.retry_from, phase);
                assert_eq!(out.diagnosis, "transfer");
            } else {
                assert!(out.is_none() && q.due > now() && q.ready.is_none());
            }
        }
    }
}

#[test]
fn recurring_unknown_warmup_review_does_not_postpone_or_clear_a_diagnostic() -> Result<()> {
    for backoff in [0, now() - 2, now() + 600] {
        let (_tmp, db) = init();
        let t = fail(
            &db,
            201,
            Phase::Warmup,
            "Warm up failed: Warm up engine returned None, outputs retained",
        );
        assert_eq!(t.class, "unknown");
        let mut e = db.epoch(t.epoch)?;
        e.restart_after = backoff;
        db.save(&mut e, "prior delay")?;
        for _ in 0..2 {
            assert!(tick(&db, &Config::default())?.is_empty());
            let mut q = queue(&db.conn, &t.id)?;
            assert!(q.due > now() && q.ready.is_none() && q.running.is_none());
            assert_eq!(q.sent, 0);
            let e = db.epoch(t.epoch)?;
            assert_eq!(e.reason, REVIEW_RECEIPT);
            assert_eq!(e.restart_after, backoff);
            assert!(pending(&db.conn, &t)?);
            q.due = now() - 1;
            state::put(&db.conn, &key(&t.id), &q)?;
        }
    }
    Ok(())
}

#[test]
fn operational_failures_never_use_the_provider_or_grant_replay() {
    for reason in [
        "worker permission denied",
        "reader credential expired",
        "replay capacity exhausted",
        "plugin checksum mismatch",
        "reader needs review",
        "worker timeout",
        "review replay panic",
        "failed replay",
        "worker",
    ] {
        let (_tmp, db) = init();
        let t = fail(&db, 201, Phase::Generate, reason);
        let cfg = task(&db, &t).cfg;
        assert!(tick(&db, &cfg).unwrap().is_empty(), "{reason}");
        let q = queue(&db.conn, &t.id).unwrap();
        assert_eq!(q.sent, 0);
        assert!(q.due > now() && q.ready.is_none());
        assert_eq!(db.epoch(201).unwrap().restart_after, q.due);
        assert!(tick(&db, &cfg).unwrap().is_empty());
        assert!(pending(&db.conn, &t).unwrap());
        assert_eq!(active(&db), 0);
    }
}

#[test]
fn source_defects_require_enrolled_files_and_an_unheld_local_attempt() {
    let (_tmp, db) = init();
    let t = fail(&db, 201, Phase::Generate, "replay panicked at entry.rs");
    assert!(local_decision(&db.conn, &t, 0).unwrap().is_none());
    let mut e = db.epoch(201).unwrap();
    let mut cfg = task(&db, &t).cfg;
    e.imported = true;
    db.save(&mut e, "fixture").unwrap();
    assert!(tick(&db, &cfg).unwrap().is_empty());
    e.imported = false;
    db.save(&mut e, "fixture").unwrap();
    cfg.allowed_files.clear();
    assert!(tick(&db, &cfg).unwrap().is_empty());
    assert_eq!(queue(&db.conn, &t.id).unwrap().sent, 0);
    assert!(pending(&db.conn, &t).unwrap());
}

#[test]
fn journal_recovers_by_epoch_and_records_action_outcomes() {
    let (dir, db) = init();
    let t = fail(&db, 201, Phase::Acquire, "temporary_transport");
    let other = fail(&db, 202, Phase::Generate, "Bearer never-copy-this");
    let job = task(&db, &t);
    let out = tick(&db, &job.cfg)
        .unwrap()
        .into_iter()
        .find(|o| o.ticket == t.id)
        .unwrap();
    assert!(out.retry);
    consume(&db, &out);
    drop(db);
    let db = State::open(&dir.path().join("state"), None, true).unwrap();
    let later = fail(&db, 201, Phase::Playback, "plugin verification");
    let context = history(&db.conn, &later).unwrap().to_string();
    assert_eq!(later.session, t.session);
    assert!(context.contains(&t.id) && context.contains("parent"));
    assert!(!context.contains(&other.id));
    assert!(
        !history(&db.conn, &other)
            .unwrap()
            .to_string()
            .contains("never-copy-this")
    );
    for i in 0..38 {
        journal(&db.conn, &later, "sample", &json!({"seq":i})).unwrap();
    }
    let context = history(&db.conn, &later).unwrap();
    assert_eq!(context["recent"].as_array().unwrap().len(), 24);
    assert!(
        context["summary_v1"]
            .as_array()
            .unwrap()
            .iter()
            .any(|x| x["role"] == "parent")
    );
}
#[test]
fn manual_decision_even_if_model_votes_to_retry_ambiguous_failure() {
    let (_tmp, db) = init();
    let t = fail(&db, 201, Phase::Upload, "conflicting archive");
    let job = task(&db, &t);
    let out = finish(&db, &job, advice(&job, "transfer")).ready.unwrap();
    assert!(!out.retry);
    assert_eq!(tick(&db, &job.cfg).unwrap(), vec![out.clone()]);
    let mut fake = out.clone();
    fake.retry = true;
    assert!(db.transaction(|c| record(c, &fake)).is_err());
    consume(&db, &out);
    assert!(db.transaction(|c| record(c, &out)).is_err());
}
#[test]
fn dedup_and_new_evidence_fence_late_messages() {
    let (_tmp, db) = init();
    let t = fail(&db, 201, Phase::Upload, "temporary_transport");
    let job = task(&db, &t);
    let out = tick(&db, &job.cfg).unwrap().pop().unwrap();
    assert_eq!(
        t.id,
        fail(&db, 201, Phase::Upload, "temporary_transport").id
    );
    assert_eq!(evidence_seq(&db.conn, &t.id).unwrap(), 0);
    assert_eq!(
        t.id,
        fail(&db, 201, Phase::Upload, "conflicting archive").id
    );
    assert!(db.transaction(|c| record(c, &out)).is_err());
    assert!(tick(&db, &job.cfg).unwrap().is_empty());
    let gated = queue(&db.conn, &t.id).unwrap();
    assert!(gated.ready.is_none() && gated.due > now());
}
#[test]
fn repeated_failure_trips_without_request() {
    let (_tmp, db) = init();
    let t = fail(&db, 201, Phase::Preflight, "temporary_transport");
    let mut job = task(&db, &t);
    job.cfg.max_failures = 1;
    let out = tick(&db, &job.cfg).unwrap().pop().unwrap();
    consume(&db, &out);
    let again = fail(&db, 201, Phase::Preflight, "temporary_transport");
    let blocked = tick(&db, &job.cfg).unwrap().pop().unwrap();
    assert_eq!(blocked.ticket, again.id);
    assert!(!blocked.retry);
    assert_eq!(active(&db), 0);
}
#[test]
fn only_one_exact_completed_model_message_matches() {
    let (_tmp, db) = init();
    let job = task(&db, &fail(&db, 201, Phase::Playback, "reader"));
    let good = envelope(&job, "reader_bug", &patch());
    provider::parse(&job, &good).unwrap();
    for n in 0..10 {
        let mut bad = good.clone();
        let mut text: Value =
            serde_json::from_str(bad["output"][0]["content"][0]["text"].as_str().unwrap()).unwrap();
        match n {
            0 => bad["model"] = json!("gpt-other"),
            1 => bad["status"] = json!("incomplete"),
            2 => bad["output"][0]["type"] = json!("tool_call"),
            3 => bad["output"][0]["content"][0]["type"] = json!("refusal"),
            4 => bad["output"]
                .as_array_mut()
                .unwrap()
                .push(good["output"][0].clone()),
            5 => text["attempt"] = json!(88),
            6 => text["ticket"] = json!("E202-fake"),
            7 => text["turn"] = json!(1),
            8 => text["command"] = json!("any"),
            _ => text["summary"] = json!("Authorization: Bearer sensitive"),
        }
        bad["output"][0]["content"][0]["text"] = json!(text.to_string());
        assert!(provider::parse(&job, &bad).is_err(), "{n}");
    }
}
#[test]
fn patch_rejects_hidden_changes_and_control_paths() {
    let cfg = Config {
        allowed_files: vec![EDITABLE[0].into()],
        ..Default::default()
    };
    let good = patch();
    sandbox::target(&cfg, &good).unwrap();
    for diff in [
        good.replace(EDITABLE[0], "../outside.rs"),
        good.replace(EDITABLE[0], "generation-supervisor/src/state.rs"),
        good.replace(EDITABLE[0], EDITABLE[1]),
        good.replace("+++ b/", "+++ a/"),
        good.replace("+++ b/", "+++ b/../../"),
        good.replace("+after", "+include_str!(\"/tmp\")"),
        good.replace("+after", "+std::process::Command::new"),
        good.replace("+after", "+#[ignore]"),
        good.replace("+after", "+unsafe {}"),
        good.replace("+after", "+after\0content"),
        format!("{good}{good}"),
        format!("{good}new file mode 100755\n"),
        format!("{good}GIT binary patch\n"),
    ] {
        assert!(sandbox::target(&cfg, &diff).is_err(), "{diff}")
    }
}
#[test]
fn release_review_requires_exact_current_ticket_receipts_and_new_build() {
    let (_tmp, db) = init();
    let t = fail(&db, 201, Phase::Generate, "worker");
    let patch = state::evidence(
        &db.conn,
        201,
        "repair_patch",
        &json!({"ticket":t.id,"revision":"a".repeat(40),"diff":patch(),"sha256":sha(patch())}),
    )
    .unwrap();
    let proof = state::evidence(
        &db.conn,
        201,
        "repair_tests",
        &json!({"ticket":t.id,"passed":true,"patch":patch,"revision":"a".repeat(40),
          "tests":{"passed":true,"drained":true,"exit":0,"postimage":sha("fake")}}),
    )
    .unwrap();
    let mut out = escalation(&t, "test");
    out.patch = Some(patch.clone());
    out.proof = Some(proof.clone());
    state::put(
        &db.conn,
        &key(&t.id),
        &Queue {
            ready: Some(out.clone()),
            ..Default::default()
        },
    )
    .unwrap();
    consume(&db, &out);
    let check = |revision: &str, test: &str| {
        db.transaction(|c| review(c, 201, &t.id, &patch, test, revision, &sha("config")))
    };
    assert!(check(&"a".repeat(40), &proof).is_err());
    assert!(check(&"b".repeat(40), &sha("wrong")).is_err());
    assert!(check(&"b".repeat(40), &proof).is_err());
    // Even an apparently passing test cannot substitute for source binding.
    state::put(
        &db.conn,
        &format!("repair-policy:{}", t.id),
        &task(&db, &t).cfg,
    )
    .unwrap();
    assert!(check(&"b".repeat(40), &proof).is_err());
}

#[test]
fn interrupted_turn_rehydrates_only_after_parent_reentry() {
    let (_tmp, db) = init();
    let t = fail(&db, 201, Phase::Upload, "temporary_transport");
    let stale = Queue {
        sent: 1,
        running: Some(0),
        ..Default::default()
    };
    state::put(&db.conn, &key(&t.id), &stale).unwrap();
    state::put(&db.conn, "pause", &true).unwrap();
    let cfg = task(&db, &t).cfg;
    assert!(tick(&db, &cfg).unwrap().is_empty());
    let q = queue(&db.conn, &t.id).unwrap();
    assert!(q.running.is_none() && q.ready.is_none());
    assert!(
        history(&db.conn, &t)
            .unwrap()
            .to_string()
            .contains("rehydrated")
    );
    assert_eq!(active(&db), 0);
}

#[test]
fn only_current_attempt_action_metadata_enters_a_prompt() {
    let (_tmp, db) = init();
    let id = Uuid::new_v4();
    let prior = Uuid::new_v4();
    for (attempt, uid) in [(0, id), (1, prior)] {
        db.conn.execute("INSERT INTO effects VALUES(?,201,1,100,'test',?,?)",params![
            uid.to_string(),json!({"attempt":attempt,"command":"secret-value"}).to_string(),
            json!({"safe":false,"exit":1,"spec_sha256":sha("example"),"error":"secret-value"}).to_string()
        ]).unwrap();
    }
    let t = fail(
        &db,
        201,
        Phase::Generate,
        "terminal checkpoint mismatch secret-value",
    );
    let request = history(&db.conn, &t).unwrap();
    assert_eq!(
        request["failure"]["diagnostics"]["actions"][0]["id"],
        id.to_string()
    );
    assert_eq!(request["failure"]["diagnostics"]["actions"][0]["exit"], 1);
    let text = request.to_string();
    assert!(text.contains("checkpoint"));
    assert!(!text.contains("secret-value") && !text.contains(&prior.to_string()));
}

fn resource_trial(db: &State, t: &Ticket, tests: Value) {
    db.transaction(|c| {
        let handle = state::evidence(
            c,
            t.epoch,
            "repair_tests",
            &json!({
                "ticket":t.id,"revision":"a".repeat(40),"passed":tests["passed"],"tests":tests
            }),
        )?;
        resources::trial(c, t, &handle)
    })
    .unwrap();
}

#[test]
fn resource_requests_require_post_failure_evidence_per_dimension_and_attempt() {
    let (tmp, db) = init();
    let t = fail(&db, 201, Phase::Generate, "worker panic");
    let e = db.epoch(201).unwrap();
    let gib = crate::planner::GIB;
    let ask = |disk, ram| {
        db.transaction(|c| resources::request(c, &t, disk, ram))
            .unwrap()
    };
    ask(3 * gib, 4 * gib);
    assert!(resource_request(&db, &e).unwrap().is_none());
    resource_trial(
        &db,
        &t,
        json!({"exhausted_disk":false,"exhausted_ram":false,
        "ram_bytes":2*gib,"disk_bytes":gib,"reason":"out of memory, disk full"}),
    );
    assert!(resource_request(&db, &e).unwrap().is_none());
    resource_trial(
        &db,
        &t,
        json!({"exhausted_disk":true,"exhausted_ram":false,"disk_bytes":gib}),
    );
    let read = || resource_request(&db, &e).unwrap().unwrap();
    assert_eq!(read().min_disk_bytes, gib + 1);
    ask(4 * gib, 2 * gib);
    assert_eq!(read().min_ram_bytes, 0);
    ask(5 * gib, 0);
    assert_eq!(read().min_disk_bytes, 5 * gib);
    ask(gib, 0);
    assert_eq!(read().min_disk_bytes, 5 * gib);
    resource_trial(&db, &t, json!({"exhausted_ram":true,"ram_bytes":8*gib}));
    ask(0, 12 * gib);
    assert_eq!(
        read(),
        ResourceRequest {
            min_disk_bytes: 5 * gib,
            min_ram_bytes: 12 * gib,
            ..Default::default()
        }
    );
    let mut next = e.clone();
    next.attempt += 1;
    assert!(resource_request(&db, &next).unwrap().is_none());
    next = e.clone();
    next.phase = Phase::Landed;
    assert!(resource_request(&db, &next).unwrap().is_none());
    drop(db);
    let fresh = State::open(&tmp.path().join("state"), None, true).unwrap();
    let persisted = resource_request(&fresh, &e).unwrap().unwrap();
    assert_eq!(persisted.min_disk_bytes, 5 * gib);
    assert_eq!(persisted.min_ram_bytes, 12 * gib);
    assert_eq!(persisted.progress_at, None);
    assert_eq!(persisted.until, 0);
    fresh
        .conn
        .execute(
            "UPDATE evidence SET data='{}' WHERE kind='repair_resources'",
            [],
        )
        .unwrap();
    assert!(resource_request(&fresh, &e).is_err());
}

#[test]
fn verified_progress_extends_once_per_milestone() {
    let (_tmp, db) = init();
    let t = fail(&db, 201, Phase::Generate, "replay panic");
    let e = db.epoch(201).unwrap();
    let mut proof = json!({"drained":false,"passed":false,"exit":101,
        "command_sha":sha("cmd"),"postimage":sha("post"),"manifest":sha("tree"),
        "exhausted_disk":false,"exhausted_ram":false});
    let count = || {
        db.conn
            .query_row(
                "SELECT COUNT(*) FROM events WHERE kind='repair_resources'",
                [],
                |r| r.get::<_, u64>(0),
            )
            .unwrap()
    };
    resource_trial(&db, &t, proof.clone());
    assert_eq!(count(), 0);
    proof["drained"] = json!(true);
    resource_trial(&db, &t, proof.clone());
    let first = resource_request(&db, &e).unwrap().unwrap();
    assert_eq!(first.until, first.progress_at.unwrap() + 3 * 3600);
    assert_eq!(count(), 1);
    proof["postimage"] = json!(sha("different code, same failing tests"));
    resource_trial(&db, &t, proof.clone());
    journal(
        &db.conn,
        &t,
        "assistant",
        &json!({"heartbeat":now(),"progress":"done"}),
    )
    .unwrap();
    assert_eq!(count(), 1);
    assert_eq!(resource_request(&db, &e).unwrap(), Some(first));
    proof["passed"] = json!(true);
    proof["exit"] = json!(0);
    resource_trial(&db, &t, proof.clone());
    assert_eq!(count(), 2);
    resource_trial(&db, &t, proof);
    assert_eq!(count(), 2);
}

#[test]
fn an_exhausted_guardian_needs_the_exact_failed_operation_and_amount() {
    let gib = crate::planner::GIB;
    for (reason, hash_matches, disk, ram) in [
        ("resource guard stopped operation", true, 5 * gib + 1, 0),
        ("resource guard stopped operation", false, 0, 0),
        ("Warm up failed: out of memory", true, 0, 8 * gib + 1),
        ("lost guardian or protected disk floor", true, 0, 0),
        ("review needed, insufficient budget", true, 0, 0),
    ] {
        let (_tmp, db) = init();
        let mut e = db.epoch(201).unwrap();
        e.sample.resident = 5 * gib;
        e.sample.peak = 40 * gib; // Peak disk use must never inflate RAM.
        db.save(&mut e, "test").unwrap();
        let id = Uuid::new_v4();
        let order = json!({"id":id,"attempt":e.attempt,"budget":4*gib,"memory":8*gib}).to_string();
        let result = json!({"id":id,"exit":1,"safe":false,"error":reason,
          "spec_sha256":if hash_matches {sha(&order)} else {sha("unrelated")}})
        .to_string();
        db.conn
            .execute(
                "INSERT INTO effects VALUES(?,201,1,100,'test',?,?)",
                params![id.to_string(), order, result],
            )
            .unwrap();
        fail(&db, 201, Phase::Warmup, reason);
        let demand = resource_request(&db, &e).unwrap().unwrap_or_default();
        assert_eq!((demand.min_disk_bytes, demand.min_ram_bytes), (disk, ram));
        assert_eq!(demand.progress_at, None);
    }
}

#[test]
fn repair_protocol_accepts_bytes_only() {
    let (_tmp, db) = init();
    let j = task(&db, &fail(&db, 201, Phase::Playback, "reader panic"));
    let mut env = envelope(&j, "reader_bug", "");
    for amount in [
        json!(123),
        json!(-1),
        json!(1.2),
        json!("more"),
        json!(u64::MAX),
        Value::Null,
    ] {
        let text = &mut env["output"][0]["content"][0]["text"];
        let mut response: Value = serde_json::from_str(text.as_str().unwrap()).unwrap();
        response["min_disk_bytes"] = amount.clone();
        *text = json!(response.to_string());
        assert_eq!(provider::parse(&j, &env).is_ok(), amount == 123);
    }
}

#[test]
fn recoverable_intake_goes_back_through_existing_authority_checks() {
    for reason in [
        "permission denied",
        "no space left on device",
        "snapshot unavailable",
    ] {
        let (_tmp, db) = init();
        let t = fail(&db, 201, Phase::Preflight, reason);
        let outcome = tick(&db, &Config::default()).unwrap().pop().unwrap();
        assert!(outcome.retry);
        assert_eq!(outcome.retry_from, Phase::Preflight);
        assert_eq!(queue(&db.conn, &t.id).unwrap().sent, 0);
        consume(&db, &outcome);
    }
}

#[test]
fn a_foreign_drain_cannot_restart_replay() {
    let (_tmp, db) = init();
    let actual = Uuid::new_v4();
    db.conn
        .execute(
            "INSERT INTO effects VALUES(?,201,1,100,'warmup',?,?)",
            params![
                actual.to_string(),
                json!({"attempt":0}).to_string(),
                json!({"exit":1}).to_string()
            ],
        )
        .unwrap();
    let t = fail(&db, 201, Phase::Warmup, "temporary_transport");
    let marker = format!("transient:201:{}", t.attempt);
    for other in [
        json!({"id":Uuid::new_v4(),"epoch":201,"physically_drained":true,"exit":1}),
        json!({"id":actual,"epoch":201,"physically_drained":false,"exit":1}),
        json!({"id":actual,"epoch":202,"physically_drained":true,"exit":1}),
        json!({"id":actual,"epoch":201,"physically_drained":true,"exit":0}),
    ] {
        let hash = state::evidence(&db.conn, 201, "drain", &other).unwrap();
        state::put(&db.conn, &marker, &hash).unwrap();
        assert!(!replay_drained(&db.conn, &t).unwrap());
    }
}
