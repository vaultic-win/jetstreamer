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
        "diagnosis":diagnosis,"summary":"Proposed narrow fix","patch":diff});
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
    let t = fail(&db, 201, Phase::Generate, "test");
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
fn fresh_replay_requires_exact_guard_classification_and_model_agreement() {
    for phase in [Phase::Warmup, Phase::Generate] {
        for (reason, diagnosis, retry) in [
            ("temporary_transport", "transfer", true),
            ("temporary_transport", "replay_bug", false),
            ("temporary_transport", "unclear", false),
            ("transport_timeout", "transfer", false),
            ("TEMPORARY_TRANSPORT", "transfer", false),
            ("temporary_transport error", "transfer", false),
        ] {
            let (_tmp, db) = init();
            let t = fail(&db, 201, phase, reason);
            let job = task(&db, &t);
            let out = finish(&db, &job, advice(&job, diagnosis)).ready.unwrap();
            assert_eq!(out.retry, retry);
            assert!(out.patch.is_none() && out.proof.is_none());
            if retry {
                assert_eq!(out.retry_from, phase);
            }
        }
    }
}
#[test]
fn journal_recovers_by_epoch_and_records_action_outcomes() {
    let (dir, db) = init();
    let t = fail(&db, 201, Phase::Acquire, "temporary_transport");
    let other = fail(&db, 202, Phase::Generate, "Bearer never-copy-this");
    let job = task(&db, &t);
    let out = finish(&db, &job, advice(&job, "transfer")).ready.unwrap();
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
    let out = finish(&db, &job, advice(&job, "transfer")).ready.unwrap();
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
    let gated = finish(&db, &job, advice(&job, "transfer")).ready.unwrap();
    assert!(!gated.retry);
}
#[test]
fn repeated_failure_trips_without_request() {
    let (_tmp, db) = init();
    let t = fail(&db, 201, Phase::Preflight, "temporary_transport");
    let mut job = task(&db, &t);
    job.cfg.max_failures = 1;
    let out = finish(&db, &job, advice(&job, "transfer")).ready.unwrap();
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
