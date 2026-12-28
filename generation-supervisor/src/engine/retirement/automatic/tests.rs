//! Replay the persisted journal using synthetic guardian receipts. None of
//! these tests query the scope manager or perform a storage sweep.
use super::*;
use crate::storage::superseded::agave::automatic::completed_fixture;

struct Fixture {
    c: Connection,
    order: Order,
    epoch: Epoch,
    result: ResultFile,
    done: Disposal,
}

impl Fixture {
    fn new() -> Result<Self> {
        let c = Connection::open_in_memory()?;
        c.execute_batch(
            "CREATE TABLE settings(k TEXT PRIMARY KEY,v TEXT NOT NULL);
             CREATE TABLE events(seq INTEGER PRIMARY KEY,at INTEGER,epoch INTEGER,kind TEXT,data TEXT);
             CREATE TABLE effects(id TEXT PRIMARY KEY,epoch INTEGER,kind TEXT,spec TEXT,result TEXT);
             CREATE TABLE evidence(epoch INTEGER,kind TEXT,sha TEXT,data TEXT,PRIMARY KEY(epoch,kind,sha));",
        )?;
        let (original, survivor) = completed_fixture()?;
        let mut data = json!(original);
        let scope = &data["scope"];
        let ids = scope["claims"]
            .as_array()
            .unwrap()
            .iter()
            .map(|v| serde_json::from_value(v["id"].clone()))
            .collect::<serde_json::Result<Vec<Uuid>>>()?;
        let (_tmp, mut plan) = replay::tests::fixture();
        plan.epoch = 1001;
        plan.worker = plan.node.clone();
        let path = |i: usize| plan.root.join(ids[i].to_string());
        plan.storage = Some(replay::StorageDirs {
            snapshot: path(0),
            cache: path(1),
            output: path(2),
        });
        let order = Order {
            id: serde_json::from_value(scope["operation"].clone())?,
            generation: 3,
            attempt: 7,
            dir: plan.root.join("ops"),
            plan,
            action: Action::Replay,
            node: "fixture".into(),
            boot: "fixture".into(),
            issued: 1,
            cpus: vec![0, 1],
            memory: 196 << 30,
            runtime: 600,
            disk_floor: 1,
            budget: 1,
            image: sha("image"),
            system_scope: Some(Default::default()),
            host_ram_floor: None,
            trace_sender: None,
        };
        data["scope"]["order_sha256"] = json!(order.digest()?);
        let done: Disposal = serde_json::from_value(data)?;
        done.check_survivor(&survivor)?;
        let owner = Owner {
            host: order.node.clone(),
            boot: order.boot.clone(),
            unit: order.unit(),
            iid: "c".repeat(32),
            pid: 1024,
            ticks: 11,
            cgroup: format!("/system.slice/{}", order.unit()),
            exe: "/fixture/generation-supervisor".into(),
            ram: order.memory,
            cpus: "0,1".into(),
            phase: "Warm up".into(),
            observed: 9,
            matched: true,
            remote: false,
        };
        let result = ResultFile {
            id: order.id,
            owner,
            spec_sha256: order.digest()?,
            exit: Some(1),
            safe: false,
            result: Value::Null,
            replay_failure: None,
            bootstrap_parts: None,
            error: Some("Warm up failed: Warm up engine returned Some(1), outputs retained".into()),
            observed: 12,
        };
        let mut epoch = Epoch::new(order.plan.epoch, 1);
        epoch.attempt = order.attempt;
        epoch.inventory = "missing".into();
        epoch.artifacts = ids;
        epoch.phase = Phase::Warmup;
        enroll(&c, &order, &epoch)?;
        epoch.phase = Phase::Repair;
        Ok(Self {
            c,
            order,
            epoch,
            result,
            done,
        })
    }

    fn persist(&self, journal: &Journal) -> Result<()> {
        put(&self.c, &key(self.epoch.epoch, self.epoch.attempt), journal)
    }

    // Start at the persistence boundary after the live owner has drained.
    // Pin the raw effect and the drain independently, as in checked_drain.
    fn queued(&self) -> Result<Journal> {
        let r = &self.result;
        let n = self.epoch.epoch;
        let raw = serde_json::to_string(r)?;
        self.c.execute(
            "INSERT INTO effects VALUES(?,?,'warmup',?,?)",
            params![
                self.order.id.to_string(),
                n,
                serde_json::to_string(&self.order)?,
                raw
            ],
        )?;
        let drain = evidence(
            &self.c,
            n,
            "drain",
            &json!({
                "id":self.order.id, "epoch":n, "owner":r.owner, "exit":r.exit,
                "physically_drained":true, "result_sha256":sha(&raw)
            }),
        )?;
        let ticket = Ticket {
            operation: self.order.id,
            epoch: n,
            attempt: self.order.attempt,
            artifacts: self.epoch.artifacts.as_slice().try_into()?,
            order: self.order.digest()?,
            result: sha(&raw),
            owner: sha(serde_json::to_vec(&r.owner)?),
            progress: sha("progress"),
            spawn: sha("spawn"),
            end: 12,
            jet: self.done.original().clone(),
            closure: Closure::Guardian(drain),
        };
        event(
            &self.c,
            Some(n),
            "failed_replay_cleanup_queued",
            &json!(ticket),
        )?;
        let j = Journal {
            ticket,
            disposal: None,
        };
        self.persist(&j)?;
        Ok(j)
    }

    fn removing(&self, mut j: Journal) -> Result<Journal> {
        let mut data = json!(self.done);
        data["complete"] = Value::Null;
        data["cursor"] = Value::Null;
        data["jet_intent"] = json!(false);
        let d: Disposal = serde_json::from_value(data)?;
        event(
            &self.c,
            Some(j.ticket.epoch),
            "failed_replay_removing",
            &intent(&d),
        )?;
        j.disposal = Some(d);
        self.persist(&j)?;
        Ok(j)
    }

    fn finish(&self, mut j: Journal) -> Result<()> {
        event(
            &self.c,
            Some(j.ticket.epoch),
            "failed_replay_cleaned",
            &self.done.summary(),
        )?;
        j.disposal = Some(self.done.clone());
        self.persist(&j)
    }

    fn complete() -> Result<Self> {
        let f = Self::new()?;
        f.finish(f.removing(f.queued()?)?)?;
        assert_eq!(completed(&f.c, &f.order)?.as_ref(), Some(&f.done));
        Ok(f)
    }

    fn refused(&self, label: &str) {
        assert!(completed(&self.c, &self.order).is_err(), "{label}");
        let mut keys = vec![];
        assert!(
            compact(&self.c, self.epoch.epoch, &mut keys).is_err(),
            "{label}"
        );
        assert!(keys.is_empty(), "{label}");
    }
}

#[test]
fn guardian_journal_survives_restart_until_verified_landing_compaction() -> Result<()> {
    let f = Fixture::new()?;
    let (c, o, e) = (&f.c, &f.order, &f.epoch);
    assert_eq!(completed(c, o)?, None);
    assert!(!waiting(c, e)?);
    let queued = f.queued()?;
    let pending = |expected: &Journal| -> Result<()> {
        let j = read(c, e.epoch, e.attempt)?.unwrap();
        assert_eq!(&j, expected);
        validate(c, o, &j)?;
        assert!(waiting(c, e)?);
        assert!(super::super::awaiting_cache_review(c, e)?);
        f.refused("incomplete cleanup");
        Ok(())
    };
    pending(&queued)?;
    let mut removing = f.removing(queued)?;
    pending(&removing)?;
    // Cache drained and JET intent committed, but no completion yet.
    let mut data = json!(f.done);
    data["complete"] = Value::Null;
    let partial: Disposal = serde_json::from_value(data)?;
    assert_eq!(intent(&partial), intent(&f.done));
    assert_eq!(partial.summary()["removed_allocated_bytes"], 0);
    removing.disposal = Some(partial);
    f.persist(&removing)?;
    pending(&removing)?;
    f.finish(removing)?;
    assert!(!waiting(c, e)?);
    assert!(released_members(c, e)?);
    assert_eq!(completed(c, o)?.as_ref(), Some(&f.done));
    let summary = f.done.summary();
    assert_eq!(summary["artifact_released"], false);
    assert_eq!(summary["status_retired"], false);
    let mut keys = Vec::new();
    compact(c, e.epoch, &mut keys)?;
    assert_eq!(keys, ["discard-replay:1001:7", "gate:replay_cleanup:1001"]);
    // The landed transaction owns deletion. Collecting keys cannot delete
    // the proof needed by a second reader of the original replay order.
    assert_eq!(completed(c, o)?.as_ref(), Some(&f.done));
    Ok(())
}

#[test]
fn missing_or_changed_receipts_cannot_release_a_journal() -> Result<()> {
    let f = Fixture::complete()?;
    for sql in [
        "DELETE FROM settings",
        "DELETE FROM effects",
        "DELETE FROM evidence",
        "UPDATE effects SET kind='acquire'",
        "UPDATE effects SET spec=spec||' '",
        "UPDATE effects SET result=result||' '",
        "UPDATE evidence SET data=json_set(data,'$.physically_drained',0)",
        "UPDATE evidence SET sha='wrong'",
        "UPDATE settings SET v=json_set(v,'$.ticket.jet.inode',42)",
        "UPDATE settings SET v=json_set(v,'$.disposal.free_bytes_before',0)",
        "UPDATE settings SET v=json_set(v,'$.disposal.complete.free_bytes_after',0)",
        "DELETE FROM events WHERE kind='nonresumable_replay'",
        "DELETE FROM events WHERE kind='failed_replay_cleanup_queued'",
        "DELETE FROM events WHERE kind='failed_replay_removing'",
        "DELETE FROM events WHERE kind='failed_replay_cleaned'",
        "UPDATE events SET data=json_set(data,'$.spawn','wrong') WHERE kind='failed_replay_cleanup_queued'",
        "UPDATE events SET data=json_set(data,'$.plan_sha256','wrong') WHERE kind='failed_replay_removing'",
        "UPDATE events SET data=json_set(data,'$.removed_names',0) WHERE kind='failed_replay_cleaned'",
        "INSERT INTO events(at,epoch,kind,data) SELECT at,epoch,kind,data FROM events WHERE kind='failed_replay_cleaned'",
    ] {
        f.c.execute_batch("SAVEPOINT before_change")?;
        assert_eq!(f.c.execute(sql, [])?, 1, "{sql}");
        f.refused(sql);
        f.c.execute_batch("ROLLBACK TO before_change; RELEASE before_change")?;
    }
    let mut changed = f.order.clone();
    changed.memory += 1;
    assert!(completed(&f.c, &changed).is_err());
    Ok(())
}

#[test]
fn orphan_events_and_journals_block_compaction_in_either_direction() -> Result<()> {
    let f = Fixture::complete()?;
    for only in [
        "failed_replay_cleanup_queued",
        "failed_replay_removing",
        "failed_replay_cleaned",
    ] {
        f.c.execute_batch("SAVEPOINT orphan; DELETE FROM settings")?;
        f.c.execute("DELETE FROM events WHERE kind!=?", [only])?;
        f.refused(only);
        f.c.execute_batch("ROLLBACK TO orphan; RELEASE orphan")?;
    }
    f.c.execute("DELETE FROM events", [])?;
    f.refused("setting without events");
    Ok(())
}

#[test]
fn relinked_results_still_require_the_exact_guardian_failure() -> Result<()> {
    for case in [
        "safe",
        "result",
        "exit",
        "error",
        "parts",
        "operation",
        "order",
        "end",
    ] {
        let mut f = Fixture::new()?;
        let r = &mut f.result;
        match case {
            "safe" => r.safe = true,
            "result" => r.result = json!({}),
            "exit" => r.exit = Some(0),
            "error" => r.error = None,
            "parts" => r.bootstrap_parts = Some(vec![sha("storage")]),
            "operation" => r.id = Uuid::new_v4(),
            "order" => r.spec_sha256 = sha("other"),
            "end" => r.observed += 1,
            _ => unreachable!(),
        }
        // Recompute all raw effect and drain digests with the bad values.
        f.finish(f.removing(f.queued()?)?)?;
        f.refused(case);
    }
    Ok(())
}

#[test]
fn an_empty_scope_can_queue_cleanup_but_must_disappear_before_sweep() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let group = tmp.path().join("worker.scope");
    fs::create_dir(&group)?;
    let events = group.join("cgroup.events");
    assert!(!ScopeCheck::Queue.ready(&group));
    for raw in [
        "",
        "frozen 0\n",
        "populated 1\n",
        "populated 0\npopulated 1\n",
        "populated 0\npopulated 0\n",
    ] {
        fs::write(&events, raw)?;
        assert!(!ScopeCheck::Queue.ready(&group));
        assert!(!ScopeCheck::Sweep.ready(&group));
    }
    fs::write(&events, "populated 0\nfrozen 0\n")?;
    assert!(ScopeCheck::Queue.ready(&group));
    assert!(!ScopeCheck::Sweep.ready(&group));
    fs::remove_file(&events)?;
    assert!(!ScopeCheck::Sweep.ready(&group));
    fs::remove_dir(&group)?;
    assert!(ScopeCheck::Queue.ready(&group));
    assert!(ScopeCheck::Sweep.ready(&group));
    fs::create_dir(&group)?;
    assert!(!ScopeCheck::Sweep.ready(&group));
    Ok(())
}

#[test]
fn failed_scope_requires_the_same_loaded_idle_oom_invocation() -> Result<()> {
    let f = Fixture::new()?;
    let owner = &f.result.owner;
    let mut state = json!({"Id":owner.unit,"InvocationID":owner.iid,"ActiveState":"failed",
        "Result":"oom-kill","LoadState":"loaded","Job":"","ControlGroup":owner.cgroup});
    assert!(failed_scope(&state, owner));
    state["ControlGroup"] = json!("");
    assert!(failed_scope(&state, owner));
    for (field, wrong) in [
        ("Id", "foreign.scope"),
        ("InvocationID", &"a".repeat(32)),
        ("ActiveState", "inactive"),
        ("Result", "exit-code"),
        ("LoadState", "not-found"),
        ("Job", "12"),
        ("ControlGroup", "/system.slice/foreign.scope"),
    ] {
        let mut changed = state.clone();
        changed[field] = json!(wrong);
        assert!(!failed_scope(&changed, owner), "{field}");
        changed.as_object_mut().unwrap().remove(field);
        assert!(!failed_scope(&changed, owner), "missing {field}");
    }
    let mut short = owner.clone();
    short.iid.pop();
    state["InvocationID"] = json!(short.iid);
    assert!(!failed_scope(&state, &short));
    Ok(())
}

#[test]
fn memory_limit_message_alone_is_not_an_oom_receipt() -> Result<()> {
    let f = Fixture::new()?;
    let mut r = f.result;
    assert!(failed_exit(&f.order, &r));
    r.exit = None;
    r.error = Some("Warm up failed: memory limit exceeded".into());
    assert!(!failed_exit(&f.order, &r));
    for invalid in [json!(0), json!(-1), json!("1"), json!(true), Value::Null] {
        r.replay_failure = Some(json!({"resources":{"memory_oom_kill_events":invalid}}));
        assert!(!failed_exit(&f.order, &r), "{invalid}");
    }
    r.replay_failure = Some(json!({"resources":{"memory_oom_kill_events":1}}));
    assert!(failed_exit(&f.order, &r));
    r.exit = Some(1);
    assert!(!failed_exit(&f.order, &r));
    Ok(())
}

#[test]
fn eligible_output_requires_one_private_local_partial_at_failure() -> Result<()> {
    let f = Fixture::new()?;
    let mut jet = f.done.original().clone();
    jet.uid = unsafe { libc::geteuid() };
    jet.gid = unsafe { libc::getegid() };
    let end = f.result.observed;
    assert!(eligible_output(&jet, end));
    for case in [
        "mode", "type", "links", "length", "inode", "uid", "gid", "mtime", "ctime",
    ] {
        let mut id = jet.clone();
        match case {
            "mode" => id.mode = 0o100640,
            "type" => id.mode = 0o120600,
            "links" => id.link_count = 2,
            "length" => id.length = 0,
            "inode" => id.inode = 0,
            "uid" => id.uid ^= 1,
            "gid" => id.gid ^= 1,
            "mtime" => id.modified_seconds = end + 1,
            "ctime" => id.changed_seconds = end + 1,
            _ => unreachable!(),
        }
        assert!(!eligible_output(&id, end), "{case}");
    }
    Ok(())
}

#[test]
fn protected_keeps_live_reassigned_imported_and_verified_attempts() -> Result<()> {
    let f = Fixture::new()?;
    let mut t = f.queued()?.ticket;
    let mut e = f.epoch.clone();
    assert!(!protected(&e, &t));
    e.phase = Phase::Attention;
    assert!(!protected(&e, &t));
    for case in [
        "epoch",
        "attempt",
        "claims",
        "imported",
        "verified",
        "audit",
        "owner",
        "operation",
        "landed",
        "inventory",
        "archive",
        "tail",
        "held",
        "phase",
    ] {
        let mut changed = e.clone();
        match case {
            "epoch" => changed.epoch += 1,
            "attempt" => changed.attempt += 1,
            "claims" => changed.artifacts.swap(0, 1),
            "imported" => changed.imported = true,
            "verified" => changed.prior_verified = true,
            "audit" => changed.audit = true,
            "owner" => changed.owner = Some(f.result.owner.clone()),
            "operation" => changed.operation = Some(t.operation),
            "landed" => changed.landed = Some(14),
            "inventory" => changed.inventory = "ready-pair".into(),
            "archive" => changed.archive_bytes = 1,
            "tail" => {
                changed.private_tail = Some(replay::PrivateTail {
                    through: 1002,
                    index_and_log_bytes: 1,
                })
            }
            "held" => changed.held = true,
            "phase" => changed.phase = Phase::Generate,
            _ => unreachable!(),
        }
        assert!(protected(&changed, &t), "{case}");
    }
    // An interrupted scope must remain held under its original lost-job reason.
    t.closure = Closure::ScopeOom {
        invocation: f.result.owner.iid.clone(),
        unit: f.order.unit(),
    };
    e.held = true;
    assert!(protected(&e, &t));
    e.reason = LOST_JOB.into();
    assert!(!protected(&e, &t));
    e.held = false;
    assert!(protected(&e, &t));
    e.held = true;
    e.phase = Phase::Repair;
    assert!(protected(&e, &t));
    Ok(())
}

#[test]
fn enrollment_requires_a_managed_single_epoch_production_replay() -> Result<()> {
    let f = Fixture::new()?;
    assert!(eligible(&f.order));
    for case in ["legacy", "attempt", "unmanaged", "storage", "tail", "probe"] {
        let mut o = f.order.clone();
        match case {
            "legacy" => o.plan.epoch = 999,
            "attempt" => o.attempt = 0,
            "unmanaged" => o.system_scope = None,
            "storage" => o.plan.storage = None,
            "tail" => o.plan.private_tail = Some(1002),
            "probe" => o.action = Action::Probe(replay::tests::login()),
            _ => unreachable!(),
        }
        assert!(!eligible(&o), "{case}");
    }
    Ok(())
}

#[test]
fn measured_guard_stop_has_its_own_receipt_and_can_finish_cleanup() -> Result<()> {
    let mut f = Fixture::new()?;
    let o = &f.order;
    let r = &mut f.result;
    r.exit = None;
    r.error = Some(executor::memory_guard::REASON.into());
    assert!(!failed_exit(o, r));
    let failure = json!({
        "schema":"generation-supervisor-replay-failure-v2",
        "id":o.id, "spec_sha256":o.digest()?, "exit":null, "signal":libc::SIGKILL,
        "phase":Phase::Generate, "sampled_at":10, "slot":o.plan.epoch * planner::SLOTS + 2,
        "stderr_hint":"unknown", "resources":{"memory_max_bytes":o.memory,"memory_oom_kill_events":0},
        "memory_stop":{"measured_at":11,"child":1025,"ticks":15,"hard_limit":o.memory,
            "anon":o.memory-(8u64<<30),"shmem":0,"kernel":0}
    });
    for (path, v) in [
        ("/memory_stop/measured_at", json!(13)),
        ("/memory_stop/child", json!(r.owner.pid)),
        ("/memory_stop/anon", json!(o.memory - (8u64 << 30) - 1)),
        ("/resources/memory_oom_kill_events", json!(1)),
        ("/signal", json!(libc::SIGTERM)),
    ] {
        let mut changed = failure.clone();
        *changed.pointer_mut(path).unwrap() = v;
        r.replay_failure = Some(changed);
        assert!(!failed_exit(o, r), "{path}");
    }
    r.replay_failure = Some(failure);
    assert!(failed_exit(o, r));
    f.finish(f.removing(f.queued()?)?)?;
    assert_eq!(completed(&f.c, &f.order)?.as_ref(), Some(&f.done));
    Ok(())
}

#[test]
fn retained_status_must_match_the_original_producer_and_partial_jet() -> Result<()> {
    use std::os::unix::fs::PermissionsExt;
    let f = Fixture::new()?;
    let t = f.queued()?.ticket;
    let owner = &f.result.owner;
    let mut e = f.epoch.clone();
    matches_status(&e, &t, owner)?;
    e.status = Some(json!({"operation_id":t.operation,"payload":{"jet_size_bytes":1}}));
    assert!(matches_status(&e, &t, owner).is_err());
    let tmp = tempfile::tempdir()?;
    let path = tmp.path().join("status.json");
    let status = r2::EpochStatus {
        epoch: t.epoch,
        jet_size_bytes: t.jet.length,
        elapsed_execution_millis: 1000,
        estimated_remaining_millis: 1000,
        sampled_at_utc: "1970-01-01T00:00:10Z".into(),
        phase: r2::StatusPhase::Replay,
    };
    let object = r2::Object {
        bytes: status.encode()?,
        etag: sha("object"),
        version: None,
    };
    let raw = serde_json::to_vec(&json!({
        "schema":"generation-supervisor-status-publication-v1", "epoch":t.epoch,
        "key":r2::status_key(t.epoch)?, "bucket":r2::BUCKET, "owner":owner.iid,
        "object":object,"readback_sha256":sha(&object.bytes),"authenticated_readback":true
    }))?;
    fs::write(&path, &raw)?;
    fs::set_permissions(&path, fs::Permissions::from_mode(0o600))?;
    let receipt = r2::Bound {
        path: path.clone(),
        sha256: sha(&raw),
    };
    let row = json!({"operation_id":t.operation,"origin_attempt":t.attempt,"origin_iid":owner.iid,
        "owner_iid":owner.iid,"producer_clock":true,"payload":status,
        "etag":object.etag,"sha256":sha(&object.bytes),
        "file":{"dev":t.jet.device,"inode":t.jet.inode,"artifact":t.artifacts[2]},
        "owned":{"epoch":t.epoch,"object":object,"owner":owner.iid,"receipt":receipt}});
    e.status = Some(row.clone());
    matches_status(&e, &t, owner)?;
    let mut smaller = t.clone();
    smaller.jet.length -= 1;
    assert!(matches_status(&e, &smaller, owner).is_err());
    for field in [
        "operation_id",
        "origin_attempt",
        "origin_iid",
        "owner_iid",
        "producer_clock",
        "payload",
        "etag",
        "sha256",
        "file",
        "owned",
    ] {
        let mut bad = row.clone();
        bad.as_object_mut().unwrap().remove(field);
        e.status = Some(bad);
        assert!(matches_status(&e, &t, owner).is_err(), "{field}");
    }
    e.status = Some(row);
    fs::write(path, b"{}")?;
    assert!(matches_status(&e, &t, owner).is_err());
    Ok(())
}
