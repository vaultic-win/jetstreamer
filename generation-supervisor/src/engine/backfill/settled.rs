//! Check the stopped follower before reviewing any retained producers.
use super::*;

pub(super) fn check(db: &State, pending: Option<&r2::Bound>, keep: bool) -> Result<()> {
    if !keep {
        stopped(db)?;
        return diagnostic::follow::settled_with_binding(db, pending);
    }
    diagnostic::follow::with_predecessors(db, pending, &peers(db, third::NEW)?)
}

// V5 admits only earlier producers in this specific extension. With no
// retained claim, require the same complete stop as the earlier reviews.
pub(super) fn prefix(db: &State, pending: Option<&r2::Bound>, keep: bool, n: u64) -> Result<()> {
    ensure!(
        (START_V5..=LAST_V5).contains(&n) && n <= db.config.last,
        "unsupported V5 target E{n}"
    );
    if !keep {
        return check(db, pending, false);
    }
    diagnostic::follow::with_prefix(db, pending, &peers(db, n)?, n)
}

fn peers(db: &State, target: u64) -> Result<BTreeMap<u64, Uuid>> {
    let c = &db.conn;
    ensure!(
        get::<Value>(c, "controller")?.is_none()
            && get::<i64>(c, "follow")?.is_some_and(|g| g > 0 && g <= db.generation)
            && get::<bool>(c, "pause")? == Some(true)
            && !get::<bool>(c, "drain")?.unwrap_or(false),
        "cleanly stop a paused historical follower first"
    );
    let mut peers = BTreeMap::new();
    for n in FIRST + 1..target {
        if let Some(op) = db.epoch(n)?.operation {
            peers.insert(n, op);
        }
    }
    Ok(peers)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn paused(active: &[u64]) -> Result<(tempfile::TempDir, State)> {
        paused_through(active, third::NEW)
    }

    fn paused_through(active: &[u64], last: u64) -> Result<(tempfile::TempDir, State)> {
        let tmp = tempfile::tempdir()?;
        let mut cfg = Campaign::new("test".into(), FIRST, last, tmp.path().join("data"))?;
        cfg.track_tip = true;
        let db = State::open(&tmp.path().join("state"), Some(cfg), true)?;
        put(&db.conn, "mode", &"execute")?;
        put(&db.conn, "follow", &db.generation)?;
        for &n in active {
            let id = Uuid::new_v4();
            let iid = Uuid::new_v4().simple().to_string();
            let unit = format!("generation-supervisor-{n}-{}.scope", id.simple());
            let mut e = db.epoch(n)?;
            e.phase = Phase::Generate;
            e.operation = Some(id);
            e.status = Some(json!({"operation_id":id,"owner_iid":iid}));
            e.owner = Some(Owner {
                host: db.config.node.clone(),
                boot: "boot".into(),
                cgroup: format!("/system.slice/{unit}"),
                unit,
                iid,
                pid: n as u32,
                ticks: n,
                exe: "/issuer".into(),
                ram: 100,
                cpus: "2,7".into(),
                phase: Phase::Warmup.name().into(),
                observed: 100,
                matched: true,
                remote: false,
            });
            db.save(&mut e, "test")?;
            db.conn.execute(
                "INSERT INTO effects VALUES(?,?,?,100,'warmup','{}',NULL)",
                params![id.to_string(), n, db.generation],
            )?;
        }
        Ok((tmp, db))
    }

    #[test]
    fn v5_retains_only_producers_before_the_assigned_target() -> Result<()> {
        // The observed tip can be far beyond the qualified assignment.
        let (_tmp, db) = paused_through(&[], 1100)?;
        for n in [1004, 1034] {
            prefix(&db, None, false, n)?;
            assert!(prefix(&db, None, true, n).is_err());
        }
        for n in [0, 1003, 1035, u64::MAX] {
            assert!(prefix(&db, None, false, n).is_err());
            assert!(prefix(&db, None, true, n).is_err());
        }
        let (_tmp, db) = paused_through(&[1001, 1003], 1100)?;
        prefix(&db, None, true, 1004)?;
        assert!(prefix(&db, None, false, 1004).is_err());
        assert!(check(&db, None, true).is_err());
        assert!(diagnostic::follow::with_predecessors(&db, None, &peers(&db, 1004)?).is_err());
        for extra in [1000, 1004, 1010, 1035] {
            let (_tmp, db) = paused_through(&[1003, extra], 1100)?;
            assert!(prefix(&db, None, true, 1004).is_err(), "E{extra}");
        }
        let (_tmp, db) = paused(&[1001])?;
        assert!(prefix(&db, None, true, 1004).is_err());
        Ok(())
    }

    #[test]
    fn v5_caps_the_active_set_even_at_the_last_supported_target() -> Result<()> {
        let active: Vec<_> = (1010..=1033).collect();
        let (_tmp, db) = paused_through(&active, 1034)?;
        prefix(&db, None, true, 1034)?;
        assert!(prefix(&db, None, true, 1033).is_err());
        let mut active = active;
        active.push(1001);
        let (_tmp, db) = paused_through(&active, 1034)?;
        assert!(prefix(&db, None, true, 1034).is_err());
        Ok(())
    }

    #[test]
    fn v5_checks_the_whole_pending_set_and_each_publication() -> Result<()> {
        let (_tmp, db) = paused_through(&[1001, 1003, 1033], 1050)?;
        let pin = r2::Bound {
            path: db.dir.join("binding"),
            sha256: sha("v5"),
        };
        put(&db.conn, routes::RESTORE_PENDING, &pin)?;
        let check = || prefix(&db, Some(&pin), true, 1034);
        check()?;
        assert!(prefix(&db, None, true, 1034).is_err());
        let expected = peers(&db, 1034)?;
        for op in [Uuid::nil(), expected[&1001], Uuid::new_v4()] {
            let mut wrong = expected.clone();
            wrong.insert(1033, op);
            assert!(diagnostic::follow::with_prefix(&db, Some(&pin), &wrong, 1034).is_err());
        }
        for sql in [
            "UPDATE epochs SET data=json_remove(data,'$.owner') WHERE epoch=1033",
            "UPDATE epochs SET data=json_set(data,'$.status.owner_iid','other') WHERE epoch=1003",
            "UPDATE epochs SET data=json_set(data,'$.status',json('{}')) WHERE epoch=1034",
            "UPDATE effects SET kind='diagnostic' WHERE epoch=1003",
            "UPDATE effects SET result='{}' WHERE epoch=1033",
            "INSERT INTO tickets VALUES('id',1020,'incident','{}',NULL)",
            "INSERT INTO effects VALUES('extra',1040,1,100,'warmup','{}',NULL)",
        ] {
            let tx = db.conn.unchecked_transaction()?;
            assert_eq!(tx.execute(sql, [])?, 1);
            assert!(check().is_err(), "{sql}");
            tx.rollback()?;
        }
        for (key, value) in [
            ("controller", json!({})),
            ("drain", json!(true)),
            ("pause", json!(false)),
            ("capture_owner", json!({})),
            ("report_pending", json!(true)),
            ("pending_status_1033", json!({})),
            ("orphan_status:1042", json!("orphan")),
            ("lane-retry-pending:1003", json!("retry")),
        ] {
            let tx = db.conn.unchecked_transaction()?;
            put(&tx, key, &value)?;
            assert!(check().is_err(), "{key}");
            tx.rollback()?;
        }
        check()
    }

    #[test]
    fn accepts_only_the_requested_replay_set_and_pending_binding() -> Result<()> {
        let (_tmp, db) = paused(&[])?;
        check(&db, None, false)?;
        assert!(check(&db, None, true).is_err());
        for active in [&[1001][..], &[1002], &[1001, 1002]] {
            let (_tmp, db) = paused(active)?;
            check(&db, None, true)?;
            assert!(check(&db, None, false).is_err());
            let pin = r2::Bound {
                path: db.dir.join("review"),
                sha256: sha("approved"),
            };
            put(&db.conn, routes::RESTORE_PENDING, &pin)?;
            assert!(check(&db, None, true).is_err());
            check(&db, Some(&pin), true)?;
            let mut other = pin;
            other.sha256 = sha("changed");
            assert!(check(&db, Some(&other), true).is_err());
        }
        let (_tmp, db) = paused(&[1001, 1003])?;
        assert!(check(&db, None, true).is_err());
        Ok(())
    }

    #[test]
    fn rejects_missing_swapped_duplicate_or_unrelated_work() -> Result<()> {
        let (_tmp, db) = paused(&[1001, 1002])?;
        let first = db.epoch(1001)?.operation.unwrap();
        let second = db.epoch(1002)?.operation.unwrap();
        for peers in [
            BTreeMap::new(),
            BTreeMap::from([(1001, first)]),
            BTreeMap::from([(1001, second), (1002, first)]),
            BTreeMap::from([(1001, first), (1002, first)]),
            BTreeMap::from([(1001, first), (1003, second)]),
        ] {
            assert!(diagnostic::follow::with_predecessors(&db, None, &peers).is_err());
        }
        // SQLite normally prevents a second pending effect. Also exercise
        // the explicit count check on a damaged copy of the database.
        let duplicate = "INSERT INTO effects VALUES('extra',1001,1,100,'warmup','{}',NULL)";
        let tx = db.conn.unchecked_transaction()?;
        assert!(tx.execute(duplicate, []).is_err());
        tx.execute("DROP INDEX pending", [])?;
        tx.execute(duplicate, [])?;
        assert!(check(&db, None, true).is_err());
        tx.rollback()?;
        for sql in [
            "UPDATE effects SET kind='diagnostic' WHERE epoch=1001",
            "UPDATE effects SET id='other' WHERE epoch=1002",
            "UPDATE effects SET result='{}' WHERE epoch=1002",
            "INSERT INTO effects VALUES('extra',1003,1,100,'warmup','{}',NULL)",
            "INSERT INTO tickets VALUES('id',1000,'incident','{}',NULL)",
            "UPDATE epochs SET data=json_remove(data,'$.owner') WHERE epoch=1002",
            "UPDATE epochs SET data=json_set(data,'$.status.owner_iid','foreign') WHERE epoch=1001",
            "UPDATE epochs SET data=json_set(data,'$.status',json('{}')) WHERE epoch=1000",
        ] {
            let tx = db.conn.unchecked_transaction()?;
            assert_eq!(tx.execute(sql, [])?, 1);
            assert!(check(&db, None, true).is_err(), "{sql}");
            tx.rollback()?;
        }
        check(&db, None, true)
    }

    #[test]
    fn retained_producers_never_exempt_pending_work_or_a_live_controller() -> Result<()> {
        let (_tmp, db) = paused(&[1001, 1002])?;
        for (key, value) in [
            ("controller", json!({})),
            ("follow", json!(db.generation + 1)),
            ("pause", json!(false)),
            ("drain", json!(true)),
            ("capture_owner", json!({})),
            ("report_pending", json!(true)),
            ("pending_status_1002", json!({})),
            ("orphan_status:1003", json!("orphan")),
            ("status_failures", json!({"1001":"failed"})),
            ("lane-retry-pending:1001", json!("retry")),
        ] {
            let tx = db.conn.unchecked_transaction()?;
            put(&tx, key, &value)?;
            assert!(check(&db, None, true).is_err(), "{key}");
            tx.rollback()?;
        }
        check(&db, None, true)?;
        let incoming = db.dir.join("incoming");
        private(&incoming)?;
        publish(&incoming.join("epoch-1002.json"), b"{}")?;
        assert!(check(&db, None, true).is_err());
        Ok(())
    }
}
