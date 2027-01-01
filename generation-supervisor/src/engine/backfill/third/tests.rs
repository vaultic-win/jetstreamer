use super::*;
use crate::engine::backfill::tests::{configs, pair, retire, review as fixture, stopped_state};

#[test]
fn successive_budgets_preserve_all_prior_producers_and_lane_limits() -> Result<()> {
    use crate::executor::{DeviceLimit, SystemLimits};
    let (_, _, mut earlier, mut owner) = configs()?;
    earlier.replay.nodes.insert(
        ONE,
        serde_json::from_value(json!({"path":"/one", "sha256":sha("one")}))?,
    );
    let lane = SystemLimits {
        cpu_quota_percent: 200,
        snapshot_io_pause_bp: Some(500),
        devices: vec![DeviceLimit {
            path: "/dev/test".into(),
            major: 259,
            minor: 0,
            read_bps: 112 << 20,
            write_bps: 80 << 20,
        }],
    };
    earlier.limits.system_scope = Some(lane.clone());
    owner.source_revision = "a".repeat(40);
    for (epoch, revision) in [(TWO, "b"), (NEW, "c"), (START_V5, "d")] {
        let mut grant = owner.clone();
        grant.source_revision = revision.repeat(40);
        grant.exclusive.insert(epoch);
        let mut next = earlier.clone();
        next.assigned.insert(epoch);
        let pin = |tag: &str| r2::Bound {
            path: PathBuf::from(format!("/{epoch}/{tag}")),
            sha256: sha(format!("{epoch}-{tag}")),
        };
        next.ownership = pin("ownership");
        next.replay
            .nodes
            .insert(epoch, serde_json::from_value(json!(pin("producer")))?);
        next.replay
            .readers
            .insert(epoch, serde_json::from_value(json!(pin("reader")))?);
        let m = pin("manifest");
        next.replay.manifest_for.insert(epoch, m.path.clone());
        next.replay
            .manifests
            .insert(m.path, format!("sha256:{}", m.sha256));
        let count = usize::try_from(epoch - FIRST)?;
        next.limits.max_lanes = count;
        next.limits.system_scope_budget = Some(lane.aggregate(count as u32)?);
        assert_eq!(policy(&earlier, &owner, &next, &grant, true)?, epoch);
        if epoch == START_V5 {
            let mut same = next.clone();
            same.limits = earlier.limits.clone();
            assert_eq!(policy(&earlier, &owner, &same, &grant, true)?, epoch);
            for wrong in [1, 2, 5, 24] {
                let mut bad = next.clone();
                bad.limits.max_lanes = wrong;
                bad.limits.system_scope_budget = Some(lane.aggregate(wrong as u32)?);
                assert!(policy(&earlier, &owner, &bad, &grant, true).is_err());
            }
        }
        if epoch >= NEW {
            assert!(policy(&earlier, &owner, &next, &grant, false).is_err());
            for n in FIRST..epoch {
                let prior = &earlier.replay.nodes[&n];
                let mut bad = next.clone();
                bad.replay
                    .nodes
                    .get_mut(&epoch)
                    .unwrap()
                    .path
                    .clone_from(&prior.path);
                assert!(policy(&earlier, &owner, &bad, &grant, true).is_err());
                let mut bad = next.clone();
                bad.replay
                    .nodes
                    .get_mut(&epoch)
                    .unwrap()
                    .sha256
                    .clone_from(&prior.sha256);
                assert!(policy(&earlier, &owner, &bad, &grant, true).is_err());
            }
            for change in [
                |l: &mut Limits| l.max_lanes += 1,
                |l: &mut Limits| l.ram_per_lane -= 1,
                |l: &mut Limits| l.system_scope_budget.as_mut().unwrap().devices[0].write_bps += 1,
                |l: &mut Limits| l.system_scope_budget.as_mut().unwrap().cpu_quota_percent -= 1,
                |l: &mut Limits| l.system_scope.as_mut().unwrap().snapshot_io_pause_bp = None,
            ] {
                let mut bad = next.clone();
                change(&mut bad.limits);
                assert!(policy(&earlier, &owner, &bad, &grant, true).is_err());
            }
            let mut bad = earlier.clone();
            bad.limits.system_scope_budget = next.limits.system_scope_budget.clone();
            assert!(policy(&bad, &owner, &next, &grant, true).is_err());
            let mut bad = next.clone();
            bad.replay.nodes.remove(&TWO);
            assert!(policy(&earlier, &owner, &bad, &grant, true).is_err());
        }
        earlier = next;
        owner = grant;
    }
    Ok(())
}

#[test]
fn cannot_move_a_replay_between_approvals() -> Result<()> {
    let (_temp, db) = stopped_state()?;
    let mut doc = fixture(&db, &configs()?.2)?;
    doc.schema = successor::SCHEMA.into();
    doc.extension.generation = 34;
    doc.extension.producer_qualification = Some(doc.extension.original.clone());
    assert!(doc.schema_matches());
    let v2 = parallel::Approval {
        id: sha("first"),
        doc,
        decision: 1,
        bound: 2,
    };
    let mut other: Review = serde_json::from_value(json!(v2.doc))?;
    other.schema = successor::SCHEMA_V3.into();
    other.extension.epoch = TWO;
    other.extension.previous_review = Some(v2.id.clone());
    other.extension.generation = 36;
    other.extension.retained_replay = Some(sha("original"));
    assert!(other.schema_matches());
    let mut v3 = parallel::Approval {
        id: sha("second"),
        doc: other,
        decision: 4,
        bound: 5,
    };
    chronology(ONE, 36, 3, &v2, &v3)?;
    chronology(TWO, 38, 6, &v2, &v3)?;
    for (n, g, seq) in [
        (ONE, 34, 3),
        (ONE, 38, 3),
        (ONE, 36, 2),
        (ONE, 36, 4),
        (TWO, 36, 6),
        (TWO, 38, 5),
        (NEW, 39, 8),
    ] {
        assert!(chronology(n, g, seq, &v2, &v3).is_err());
    }
    v3.doc.extension.retained_replay = None;
    assert!(chronology(ONE, 36, 3, &v2, &v3).is_err());
    v3.doc.schema = successor::SCHEMA_V4.into();
    assert!(!v3.doc.schema_matches());
    v3.doc.extension.epoch = NEW;
    assert!(v3.doc.schema_matches());
    v3.doc.extension.previous_review = None;
    assert!(!v3.doc.schema_matches());
    Ok(())
}

#[test]
fn both_replay_claims_must_be_disjoint_and_settled() -> Result<()> {
    let (_temp, db, _, a, b) = retained::recovery_test::two_issuers()?;
    settled::check(&db, None, true)?;
    let first = db.epoch(ONE)?;
    let second = db.epoch(TWO)?;
    let check = |e: &Epoch, o: &Order| -> Result<()> {
        let mut identities = Reservations::default();
        identities.add(&first, &a)?;
        identities.add(e, o)
    };
    check(&second, &b)?;
    assert!(check(&second, &a).is_err());
    let mut bad = b.clone();
    bad.cpus[0] = a.cpus[0];
    assert!(check(&second, &bad).is_err());
    for mutation in 0..3 {
        let mut bad = second.clone();
        let owner = bad.owner.as_mut().unwrap();
        let real = first.owner.as_ref().unwrap();
        match mutation {
            0 => owner.iid.clone_from(&real.iid),
            1 => owner.pid = real.pid,
            _ => bad.artifacts[0] = first.artifacts[1],
        }
        assert!(check(&bad, &b).is_err());
    }
    Ok(())
}

#[test]
fn prefix_does_not_credit_active_peers_or_ignore_a_changed_marker() -> Result<()> {
    for target in [NEW, START_V5, START_V5 + 1] {
        check_prefix(target)?;
    }
    Ok(())
}

fn check_prefix(target: u64) -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let mut c = Campaign::new(node()?, FIRST, target, tmp.path().join("epochs"))?;
    c.track_tip = true;
    let db = State::open(&tmp.path().join("state"), Some(c), true)?;
    let (done, _) = retire(&db)?;
    for n in ONE..=target {
        let mut e = db.epoch(n)?;
        e.inventory = "missing".into();
        if n != target {
            e.phase = Phase::Generate;
            e.operation = Some(Uuid::new_v4());
        }
        db.save(&mut e, "fixture")?;
    }
    let dest = done.destination.clone();
    let mut rows = vec![done];
    for n in ONE..=target {
        rows.push(pair(n)?);
    }
    let check = |cut: &[r2::Observation]| -> Result<_> {
        put(&db.conn, "inventory", &cut)?;
        parallel::prefix(&db, &dest, target, Some(&sha("both")))
    };
    let (_, anchor, done) = check(&rows)?;
    assert_eq!(anchor, completed(&db, &rows[0])?.0);
    assert!(done.is_none());
    assert!(parallel::prefix(&db, &dest, target, None).is_err());
    assert!(check(&rows[..3]).is_err());
    for i in 0..rows.len() {
        let mut after = rows[i].clone();
        after.pair.checksum = if i == 0 {
            None
        } else {
            rows[0].pair.checksum.clone()
        };
        assert!(current(target, &rows[i], None, &after).is_err());
        let old = std::mem::replace(&mut rows[i], after);
        assert!(check(&rows).is_err());
        rows[i] = old;
    }
    for row in &rows[1..rows.len() - 1] {
        let mut new = row.clone();
        let owned = r2::Object {
            etag: sha("new"),
            bytes: vec![1],
            version: Some("live".into()),
        };
        new.status = Some(owned.clone());
        current(target, row, Some(&owned), &new)?;
        assert!(current(row.pair.epoch, row, Some(&owned), &new).is_err());
        assert!(current(target, row, None, &new).is_err());
        new.status.as_mut().unwrap().version = None;
        assert!(current(target, row, Some(&owned), &new).is_err());
        assert!(current(target, row, Some(&owned), row).is_err());
    }
    Ok(())
}
