//! A landed worker may be offered to an independent repair thread. The
//! recipient's own comparison identifies its history, never a common cause.
use super::*;

fn receptive(s: &Session, at: i64) -> bool {
    // Ordinary review pacing can be interrupted by a new worker. Provider
    // backoff and reservations for a different decision must be respected.
    matches!(
        s.status.as_str(),
        "assigned" | "continuing" | WAITING_FOR_EVIDENCE | "handback declined"
    ) && s.generation.is_none()
        && s.failures == 0
        && s.provider_resume <= at
        && s.offload_until <= at
        && !s.capacity_only
        && s.investigation.as_ref().is_none_or(|i| !i.follow_up)
        && s.review.is_none()
        && s.merge_context.is_none()
        && s.vote.is_none()
        && s.compared.is_none()
        && !s.worker_dissent
        && s.worker_notice.is_none()
        && s.worker_prompt.is_none()
}

pub(crate) fn landed_recipient(db: &State, n: u64, id: &str) -> Result<Option<String>> {
    let c = &db.conn;
    let at = now();
    if n >= 1000
        || crate::replay::runtime(n).ok() != Some("solana-v1.8.11")
        || !(db.config.first..=db.config.last).contains(&n)
        || get::<i64>(c, GENERATION)? != Some(db.generation)
        || get::<i64>(c, "generation")? != Some(db.generation)
        || db.paused()?
        || get::<bool>(c, "drain")?.unwrap_or(false)
        || blocked(c)?
        || !available(db, n, id)?
        || get::<Session>(c, &key(id))?.is_some_and(|s| !receptive(&s, at))
    {
        return Ok(None);
    }
    let e = db.epoch(n)?;
    if e.phase != Phase::Repair
        || e.held
        || e.imported
        || e.landed.is_some()
        || e.inventory != "missing"
        || e.private_tail.is_some()
        || e.restart_after > at
        || !idle(&e, None)
        || !engine::ready_for_dispatch(db, &e)?
        || storage::repair_in_transit(c, n, id)?
    {
        return Ok(None);
    }
    let Some(view) = engine::diagnostic::evidence(db, n, id)? else {
        return Ok(None);
    };
    // A periodic progress sample can lag the final slot. Only the full
    // diagnostic result and its verified drain establish completion.
    if view["state"] != "completed" {
        return Ok(None);
    }
    let Some(incident) = repair::lane_incident(db, n, id)? else {
        return Ok(None);
    };
    // diagnostic_source verifies the replay class and local custody of
    // all three artifacts, including the absence of a supersession.
    if !goal::source_allowed(&incident)
        || !incident["guard_reported"].is_null()
        || repair::diagnostic_source(db, &e, id)?.is_none()
    {
        return Ok(None);
    }
    engine::diagnostic::ticket_digest(db, n, id)?;
    // Reuse the full retired-workspace and predecessor-chain checks. A
    // still-retiring comparison is ineligible without delaying other lanes.
    Ok(engine::diagnostic::retired_comparison(db, n, id, &incident, &view).ok())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::engine::diagnostic::cleanup::worker_tests::{add_completed_case, add_signed_case};

    #[test]
    fn offer_requires_the_retired_comparison_of_the_open_ticket() -> Result<()> {
        let root = tempfile::tempdir()?;
        let db = State::open(
            &root.path().join("campaign"),
            Some(Campaign::new(
                node()?,
                201,
                300,
                root.path().join("epochs"),
            )?),
            true,
        )?;
        let n = 294;
        let (_first, id) = add_completed_case(&db, n)?;
        let (_second, other) = add_signed_case(&db, 280)?;
        let c = &db.conn;
        let check = || landed_recipient(&db, n, &id);
        assert!(check()?.is_none());
        put(c, GENERATION, &db.generation)?;
        let view = engine::diagnostic::evidence(&db, n, &id)?.unwrap();
        let incident = repair::lane_incident(&db, n, &id)?.unwrap();
        let expected = engine::diagnostic::retired_comparison(&db, n, &id, &incident, &view)?;
        assert_eq!(check()?.as_ref(), Some(&expected));
        assert!(landed_recipient(&db, n, &other)?.is_none());
        assert!(landed_recipient(&db, 280, &other)?.is_none());
        for epoch in [201, 265, 301, 1000, u64::MAX] {
            assert!(landed_recipient(&db, epoch, &id)?.is_none());
        }
        let session = Session {
            status: WAITING_FOR_EVIDENCE.into(),
            due: now() + 3600,
            ..Default::default()
        };
        put(c, &key(&id), &session)?;
        assert_eq!(check()?.as_ref(), Some(&expected));
        for (name, value) in [
            ("pause".into(), json!(true)),
            ("drain".into(), json!(true)),
            (format!("recheck_intake:{n}"), json!(now())),
            (format!("pending_status_{n}"), json!({"upload":true})),
            (format!("lane-retry-pending:{n}"), json!(sha("retry"))),
            (format!("merge-corruption:{n}"), json!("blocked")),
            (
                format!("repair:{id}"),
                json!({"sent":1,"due":0,"running":db.generation,
                "blocker":"","config":"","evidence_seq":0,"ready":null}),
            ),
        ] {
            c.execute_batch("SAVEPOINT unavailable")?;
            put(c, &name, &value)?;
            assert!(check()?.is_none(), "{name}");
            c.execute_batch("ROLLBACK TO unavailable; RELEASE unavailable")?;
        }
        assert_eq!(check()?.as_ref(), Some(&expected));
        assert!(repair::pending_retry(c, n)?.is_none());
        assert_eq!(db.epoch(n)?.phase, Phase::Repair);
        c.execute(
            "DELETE FROM settings WHERE k=?",
            [format!(
                "diagnostic_retired:{}",
                view["operation"].as_str().unwrap()
            )],
        )?;
        assert!(check()?.is_none());
        Ok(())
    }

    #[test]
    fn worker_notice_cannot_take_over_a_review_or_agent_reservation() -> Result<()> {
        let s = Session {
            status: "continuing".into(),
            provider_resume: 100,
            due: 2000,
            ..Default::default()
        };
        assert!(receptive(&s, 100));
        assert!(!receptive(&s, 99));
        for change in [
            json!({"generation":1}),
            json!({"failures":1}),
            json!({"offload_until":101}),
            json!({"capacity_only":true}),
            json!({"status":INTERVENTION}),
            json!({"status":"checking merge"}),
            json!({"status":"working"}),
            json!({"status":"returned for retry"}),
            json!({"status":"retrying (MessagingLoop)"}),
            json!({"status":"awaiting an unknown decision"}),
            json!({"worker_dissent":true}),
            json!({"worker_notice":sha("earlier worker")}),
            json!({"merge_context":sha("write")}),
            json!({"compared":sha("panel")}),
            json!({"vote":{"thread":Uuid::new_v4(),"receipt":sha("ballot")}}),
            json!({"review":{"base":"a".repeat(40),"original":sha("before"),"expected":sha("after"),
                "focus":"replay","state":{"status":"rejected"},
                "advice":{"summary":"edit","next":"verify","original":"old","replacement":"new"}}}),
        ] {
            let mut row = serde_json::to_value(&s)?;
            row.as_object_mut()
                .unwrap()
                .extend(change.as_object().unwrap().clone());
            assert!(!receptive(&serde_json::from_value(row)?, 100), "{change}");
        }
        Ok(())
    }

    #[test]
    fn periodic_slot_sample_cannot_replace_the_retired_diagnostic_result() -> Result<()> {
        use crate::engine::diagnostic::cleanup::worker_tests::completed_with_lag;
        let root = tempfile::tempdir()?;
        let n = 282;
        let db = State::open(
            &root.path().join("campaign"),
            Some(Campaign::new(node()?, n, n, root.path().join("epochs"))?),
            true,
        )?;
        put(&db.conn, GENERATION, &db.generation)?;
        let (_dir, ticket) = completed_with_lag(&db, n, 7)?;
        let view = engine::diagnostic::evidence(&db, n, &ticket)?.unwrap();
        assert_eq!(view["execution"]["applied"], (n + 1) * planner::SLOTS - 8);
        assert!(landed_recipient(&db, n, &ticket)?.is_some());
        db.conn
            .execute("DELETE FROM evidence WHERE kind='diagnostic_drain'", [])?;
        assert!(landed_recipient(&db, n, &ticket).is_err());
        Ok(())
    }
}
