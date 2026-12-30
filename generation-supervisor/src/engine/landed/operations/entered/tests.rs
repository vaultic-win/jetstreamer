use super::super::tests::{N, delivered_after, make_operation, sweep};
use super::*;
use std::os::unix::fs::PermissionsExt;
use tempfile::TempDir;

// Reuse the ordinary landing fixture without granting it an operator
// review. Supply the ten synthetic pins only to the archive layer.
struct Case {
    _tmp: TempDir,
    db: State,
    first: Order,
    winner: Order,
    raw: String,
    review: Review,
}

fn case() -> Result<Case> {
    let mut prior = None;
    let (tmp, db, winner, proof) = delivered_after(false, |db, winner| {
        let id = Uuid::new_v4();
        let mut action = winner.action.clone();
        let Action::Deliver {
            publisher, plan, ..
        } = &mut action
        else {
            unreachable!()
        };
        let dir = db.dir.join("ops").join(id.to_string());
        let journal = dir.join("delivery");
        plan.operation_id = id.to_string();
        plan.delivery.receipt_directory = dir.join("receipts");
        private(&journal)?;
        private(&plan.delivery.receipt_directory)?;
        let args = plan.prepare(&journal)?;
        let digest = args.last().unwrap();
        let exe = publisher.path.clone();
        let (order, mut result) = make_operation(db, id, winner.plan.clone(), action)?;
        result.safe = false;
        result.exit = Some(1);
        result.error = Some(
            "Local checks failed: Local checks engine returned Some(1), outputs retained".into(),
        );
        let raw = serde_json::to_string(&result)?;
        let spec = serde_json::to_string(&order)?;
        db.conn.execute(
            "INSERT INTO effects VALUES(?,?,?,?,'local_checks',?,?)",
            params![id.to_string(), N, order.generation, order.issued, spec, raw],
        )?;
        let progress = executor::Progress {
            phase: Phase::LocalChecks,
            child: 44,
            child_ticks: 5,
            exe,
            sample: crate::state::Sample {
                at: result.observed,
                ram: Some(1),
                ..Default::default()
            },
        };
        let started = json!({"event":"started","at_unix_millis":result.observed*1000,
            "plan_sha256":digest,"detail":{"pid":progress.child}});
        let drain = json!({"epoch":N,"id":id,"owner":result.owner,"exit":1,
            "physically_drained":true,"result_sha256":sha(&raw)});
        evidence(&db.conn, N, "drain", &drain)?;
        let spawn = json!({"boot":order.boot,"pid":33,"ticks":1});
        let mut documents = BTreeMap::from([("delivery/plan.json".to_string(), digest.clone())]);
        for (name, body) in [
            ("owner.json", serde_json::to_string(&result.owner)?),
            ("order.json", spec),
            ("spawn.json", spawn.to_string()),
            ("drain.json", drain.to_string()),
            ("progress.json", serde_json::to_string(&progress)?),
            ("result.json", raw.clone()),
            ("run.lock", String::new()),
            ("delivery/status-commit.lock", String::new()),
            ("delivery/started.json", started.to_string()),
        ] {
            publish(&dir.join(name), body.as_bytes())?;
            documents.insert(name.to_string(), sha(body));
        }
        fs::set_permissions(
            journal.join("started.json"),
            fs::Permissions::from_mode(0o400),
        )?;
        prior = Some((
            order,
            raw,
            Review {
                digest: sha("review"),
                documents,
            },
        ));
        Ok(())
    })?;
    r2::save_delivery_evidence(&db.conn, &proof, N)?;
    let (first, raw, review) = prior.unwrap();
    Ok(Case {
        _tmp: tmp,
        db,
        first,
        winner,
        raw,
        review,
    })
}

fn cleanup(db: &State) -> Cleanup<'_> {
    Cleanup {
        db,
        n: N,
        fence: &|| Ok(()),
        census: &|_, _, _| Ok(()),
    }
}

#[test]
fn entered_predecessor_without_review_or_with_multiple_priors_preserves_winner() -> Result<()> {
    let c = case()?;
    let key = format!("operation_retired:{}", c.winner.id);
    for second in [false, true] {
        if second {
            c.db.conn.execute(
                "INSERT INTO effects SELECT ?,epoch,generation,started,kind,spec,result FROM effects WHERE id=?",
                params![Uuid::new_v4().to_string(),c.first.id.to_string()])?;
        }
        assert!(sweep(&c.db).is_err());
        assert!(c.winner.dir.join("delivery/landing.json").exists());
        assert!(c.first.dir.join("delivery/started.json").exists());
        assert!(get::<String>(&c.db.conn, &key)?.is_none());
        assert!(get::<String>(&c.db.conn, &format!("removing:{key}"))?.is_none());
    }
    Ok(())
}

#[test]
fn preflight_requires_both_locks_every_document_and_no_upload_state() -> Result<()> {
    let c = case()?;
    let check =
        |review: &Review| cleanup(&c.db).preflight_reviewed_delivery(&c.first, &c.raw, review);
    check(&c.review)?;
    for name in ["run.lock", "delivery/status-commit.lock"] {
        let held = lock(&c.first.dir.join(name))?;
        assert!(check(&c.review).is_err());
        drop(held);
    }
    for name in c.review.documents.keys() {
        let mut changed = Review {
            digest: c.review.digest.clone(),
            documents: c.review.documents.clone(),
        };
        changed.documents.insert(name.clone(), sha("altered"));
        assert!(check(&changed).is_err(), "{name}");
    }
    for name in [
        "delivery/create-intent.json",
        "delivery/part-1.json",
        "delivery/status-pending",
        "delivery/local-accepted.json",
        "receipts/foreign.json",
        "scope-fault",
        "unexpected",
    ] {
        let path = c.first.dir.join(name);
        publish(&path, b"")?;
        assert!(check(&c.review).is_err(), "{name}");
        fs::remove_file(path)?;
    }
    let sealed = c.first.dir.join("delivery/plan.json");
    fs::set_permissions(&sealed, fs::Permissions::from_mode(0o600))?;
    assert!(check(&c.review).is_err());
    fs::set_permissions(&sealed, fs::Permissions::from_mode(0o400))?;
    check(&c.review)?;
    c.db.conn
        .execute("DELETE FROM evidence WHERE kind='drain'", [])?;
    assert!(check(&c.review).is_err());
    Ok(())
}

#[test]
fn reviewed_failure_uses_original_archive_through_partial_removal_and_restart() -> Result<()> {
    let Case {
        _tmp,
        db,
        first,
        raw,
        review,
        ..
    } = case()?;
    let id = first.id.to_string();
    let key = format!("operation_retired:{id}");
    let spawn = first.dir.join("spawn.json");
    let stop = || {
        ensure!(spawn.exists(), "paused");
        Ok(())
    };
    let paused = Cleanup {
        fence: &stop,
        ..cleanup(&db)
    };
    let target = Target::ReviewedDelivery(&first, &raw, &review);
    let err = paused.remove("ops", &id, key.clone(), target).unwrap_err();
    assert_eq!(err.to_string(), "paused");
    assert!(first.dir.join("run.lock").exists() && missing(&spawn));
    let root = db.dir.clone();
    drop(db);
    let db = State::open(&root, None, true)?;
    let retry = |pins: &Review| {
        cleanup(&db).remove(
            "ops",
            &id,
            key.clone(),
            Target::ReviewedDelivery(&first, &raw, pins),
        )
    };
    let changed = Review {
        digest: sha("different review"),
        documents: review.documents.clone(),
    };
    assert!(retry(&changed).is_err());
    retry(&review)?;
    assert!(missing(&first.dir));
    retry(&review)?;
    assert!(retry(&changed).is_err());
    assert!(get::<String>(&db.conn, &key)?.is_some());
    Ok(())
}

#[test]
fn linked_changed_start_or_plan_cannot_replace_the_original_sync() -> Result<()> {
    let c = case()?;
    let ops = local::open_dir(&local::private_root(&c.db.dir)?, "ops")?;
    let id = c.first.id.to_string();
    let archive = Archive::capture(
        &ops,
        &c.first.dir,
        &id,
        Target::ReviewedDelivery(&c.first, &c.raw, &c.review),
    )?;
    let result: ResultFile = serde_json::from_str(&c.raw)?;
    c.review.verify(&archive, &c.first, &result)?;
    for changed in [
        "delivery/started.json",
        "delivery/plan.json",
        "progress.json",
    ] {
        let mut altered: Archive = serde_json::from_slice(&serde_json::to_vec(&archive)?)?;
        let mut pins = Review {
            digest: c.review.digest.clone(),
            documents: c.review.documents.clone(),
        };
        let mut body: Value = serde_json::from_str(altered.document(changed)?)?;
        match changed {
            "delivery/started.json" => body["detail"]["pid"] = json!(73),
            "delivery/plan.json" => body["plan"]["archive_length"] = json!(0),
            _ => body["child"] = json!(73),
        }
        let raw = body.to_string();
        pins.documents.insert(changed.into(), sha(&raw));
        altered.files.insert(changed.into(), raw);
        assert!(
            pins.verify(&altered, &c.first, &result).is_err(),
            "{changed}"
        );
    }
    Ok(())
}
