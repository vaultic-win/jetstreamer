use super::*;

fn ticket() -> Ticket {
    Ticket {
        session: format!("{}:{N}", Uuid::new_v4()),
        id: TICKET.into(),
        epoch: N,
        attempt: 5,
        failed_phase: Phase::Warmup,
        incident: INCIDENT.into(),
        class: "unknown".into(),
        reason_sha: sha("Warm up failed: Warm up engine returned Some(1), outputs retained"),
        evidence: REPAIR.into(),
        created: 1,
    }
}

fn db() -> Result<Connection> {
    let c = Connection::open_in_memory()?;
    c.execute_batch(
        "CREATE TABLE tickets(id TEXT PRIMARY KEY,epoch,incident,request,result);
        CREATE TABLE events(seq INTEGER PRIMARY KEY,at,epoch,kind,data);
        CREATE TABLE epochs(epoch INTEGER PRIMARY KEY,data);
        CREATE TABLE settings(k TEXT PRIMARY KEY,v);
        CREATE TABLE evidence(epoch,kind,sha,data,PRIMARY KEY(epoch,kind,sha));",
    )?;
    Ok(c)
}

#[test]
fn closure_is_a_review_after_four_incidents_and_stays_closed() -> Result<()> {
    let c = db()?;
    let t = ticket();
    let out = escalation(&t, DECISION);
    assert!(!out.retry);
    assert_eq!(out.diagnosis, "review");
    assert_eq!(sha(serde_json::to_vec(&out)?), OUTCOME);
    assert_eq!(sha(serde_json::to_vec(&json!(out))?), TURN_PARENT);
    let mut e = Epoch::new(N, 1);
    e.attempt = 5;
    e.phase = Phase::Attention;
    c.execute(
        "INSERT INTO epochs VALUES(?,?)",
        params![N, serde_json::to_string(&e)?],
    )?;
    for attempt in 2..=5 {
        let mut row = t.clone();
        row.attempt = attempt;
        if attempt < 5 {
            row.id = format!("previous-{attempt}");
        }
        c.execute(
            "INSERT INTO tickets VALUES(?,?,?,?,?)",
            params![
                row.id,
                N,
                INCIDENT,
                serde_json::to_string(&row)?,
                serde_json::to_string(&escalation(&row, DECISION))?
            ],
        )?;
    }
    let q = Queue {
        config: QUEUE_CONFIG.into(),
        ready: Some(out.clone()),
        ..Default::default()
    };
    put(&c, &key(TICKET), &q)?;
    assert!(!pending(&c, &t)?);
    assert!(incident_count(&c, &t)? > Config::default().max_failures);
    closed_queue(&c, &t)?;
    // The synthetic request is deliberately not the actual A5 request.
    assert!(transcript(&c).is_err());
    for edit in [
        |q: &mut Queue| q.sent = 1,
        |q: &mut Queue| q.running = Some(1),
        |q: &mut Queue| q.due = 1,
        |q: &mut Queue| q.ready = None,
        |q: &mut Queue| q.ready.as_mut().unwrap().retry = true,
        |q: &mut Queue| q.ready.as_mut().unwrap().diagnosis = RETRY.into(),
        |q: &mut Queue| q.evidence_seq = 15,
        |q: &mut Queue| q.blocker = "pending".into(),
        |q: &mut Queue| q.config.clear(),
        |q: &mut Queue| q.config = CONFIG.into(),
    ] {
        let mut changed = q.clone();
        edit(&mut changed);
        put(&c, &key(TICKET), &changed)?;
        assert!(closed_queue(&c, &t).is_err());
    }
    put(&c, &key(TICKET), &q)?;
    for sql in [
        "DELETE FROM tickets WHERE id='previous-2'",
        "UPDATE tickets SET result=NULL",
        "INSERT INTO tickets VALUES('later',1000,'other','{}','{}')",
        "UPDATE tickets SET request=json_set(request,'$.attempt',3) WHERE id='previous-4'",
    ] {
        c.execute_batch("SAVEPOINT fault")?;
        c.execute(sql, [])?;
        assert!(closed_queue(&c, &t).is_err(), "{sql}");
        c.execute_batch("ROLLBACK TO fault; RELEASE fault")?;
    }
    closed_queue(&c, &t)?;
    assert_eq!(queue(&c, TICKET)?.ready, Some(out));
    Ok(())
}

fn ids(first: u128) -> [Uuid; 3] {
    [first, first + 1, first + 2].map(Uuid::from_u128)
}

fn documents(t: &Ticket) -> (Value, Value) {
    let campaign = t.session.split(':').next().unwrap();
    let vote = json!({"replacement":{"sha256":CONFIG},"observation":{
        "operation":Uuid::new_v4(), "artifacts":ids(10), "history":{
            "first_artifacts":ids(1),"second_artifacts":ids(4),"third_artifacts":ids(7)}}});
    let mut h = vote["observation"]["history"].clone();
    h["vote_review"] = json!(VOTE_REVIEW);
    h["vote_retry"] = json!(VOTE_RETRY);
    h["fourth"] = vote["observation"]["operation"].clone();
    h["fourth_artifacts"] = json!(ids(10));
    let doc = json!({"schema":"generation-supervisor-proof-restore-approval-v1","ticket":TICKET,
        "generation":20,"epoch":N,"one_time_handback":true,"campaign":campaign,"boot":"boot",
        "original":vote["replacement"], "replacement":{"sha256":sha("new")},
        "observation":{"schema":"generation-supervisor-proof-restore-observation-v1",
        "campaign":campaign, "boot":"boot","ticket":TICKET,"ticket_sha256":REQUEST,
        "generation":20,"epoch":N,"attempt":5,"operation":OPERATION,"config_sha256":CONFIG,
        "order_sha256":ORDER,"result_sha256":RESULT,"drain_sha256":DRAIN,"failure":REPAIR,
        "replay_failure_sha256":FAILURE,"dump_sha256":DUMP,"retry_authorized":false,
        "replacement":{"attempt":6,"handoff":"gcs"},"history":h,"artifacts":ids(13)}});
    (doc, vote)
}

#[test]
fn a5_retains_vote_history_and_requires_a_new_operator_review() -> Result<()> {
    let t = ticket();
    let (doc, vote) = documents(&t);
    check_review(&t, 21, &doc, &vote)?;
    assert!(check_review(&t, 20, &doc, &vote).is_err());
    assert!(!operator_subject(&t, &doc));
    for (key, value) in [
        (
            "/schema",
            json!("generation-supervisor-vote-restore-approval-v1"),
        ),
        ("/one_time_handback", json!(false)),
        ("/original/sha256", json!(sha("other"))),
        ("/replacement/sha256", json!(CONFIG)),
        ("/observation/ticket_sha256", json!(OUTCOME)),
        ("/observation/retry_authorized", json!(true)),
        ("/observation/attempt", json!(4)),
        ("/observation/dump_sha256", json!(sha("wrong"))),
        ("/observation/history/vote_retry", json!(sha("wrong"))),
        ("/observation/history/vote_review", json!(sha("wrong"))),
        ("/observation/history/fourth", json!(Uuid::new_v4())),
        ("/observation/history/fourth_artifacts", json!(ids(20))),
        ("/observation/history/first_artifacts", json!(ids(20))),
        ("/observation/replacement/attempt", json!(7)),
        ("/observation/replacement/handoff", json!("other")),
    ] {
        let mut changed = doc.clone();
        *changed.pointer_mut(key).unwrap() = value;
        assert!(check_review(&t, 21, &changed, &vote).is_err(), "{key}");
    }
    Ok(())
}

#[test]
fn fresh_attempt_excludes_all_fifteen_assignments_and_partial_sets() -> Result<()> {
    let (doc, _) = documents(&ticket());
    let o = &doc["observation"];
    assignments(o, &[])?;
    assignments(o, &ids(16))?;
    for n in 1..=15 {
        let mut next = ids(16);
        next[1] = Uuid::from_u128(n);
        assert!(assignments(o, &next).is_err());
    }
    assert!(assignments(o, &ids(16)[..2]).is_err());
    assert!(assignments(o, &[Uuid::new_v4(); 3]).is_err());
    let mut changed = o.clone();
    changed["artifacts"] = json!(ids(12));
    assert!(assignments(&changed, &[]).is_err());
    Ok(())
}

#[test]
fn independent_handback_must_follow_exactly_one_verified_retry() -> Result<()> {
    let c = db()?;
    let review = sha("operator review");
    let retry = sha("new retry");
    c.execute(
        "INSERT INTO events VALUES(8760,1,1000,'repair_disposition','{}')",
        [],
    )?;
    let check = || verify_event(&c, &retry, &review);
    state::event(&c, Some(N), "lane_retry_verified", &retry)?;
    assert!(check().is_err());
    state::event(&c, Some(N), "proof_handback", &handback(&retry, &review))?;
    check()?;
    assert!(verify_event(&c, VOTE_RETRY, &review).is_err());
    assert!(verify_event(&c, &retry, VOTE_REVIEW).is_err());
    for sql in [
        "DELETE FROM events WHERE kind='lane_retry_verified'",
        "UPDATE events SET seq=8777 WHERE kind='lane_retry_verified'",
        "UPDATE events SET data=json_set(data,'$.result','other') WHERE kind='proof_handback'",
        "INSERT INTO events(epoch,kind,data) SELECT epoch,kind,data FROM events WHERE kind='proof_handback'",
        "INSERT INTO events(epoch,kind,data) SELECT epoch,kind,data FROM events WHERE kind='lane_retry_verified'",
    ] {
        c.execute_batch("SAVEPOINT fault")?;
        c.execute(sql, [])?;
        assert!(check().is_err(), "{sql}");
        c.execute_batch("ROLLBACK TO fault; RELEASE fault")?;
    }
    check()
}

#[test]
fn supersession_must_retain_the_fifth_assignment_before_dispatch() -> Result<()> {
    let c = db()?;
    let (doc, _) = documents(&ticket());
    let retry = sha("new retry");
    let prior = json!({"epoch":N,"attempt":5,"approval":CONFIG,"reason":RETRY,
        "artifacts":ids(13),"retry":retry});
    let check = || preserved(&c, &retry, &doc);
    put(&c, "superseded:1000:5", &prior)?;
    assert!(check().is_err());
    put(&c, &format!("preserve-retry:{retry}"), &true)?;
    assert!(check().is_err());
    state::evidence(&c, N, "superseded", &prior)?;
    check()?;
    let mut other = prior;
    other["artifacts"] = json!(ids(10));
    put(&c, "superseded:1000:5", &other)?;
    state::evidence(&c, N, "superseded", &other)?;
    assert!(check().is_err());
    Ok(())
}
