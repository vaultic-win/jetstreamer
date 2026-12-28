use super::*;
use std::{cell::Cell, os::unix::fs::PermissionsExt};

fn output() -> Result<tempfile::TempDir> {
    let root = tempfile::tempdir()?;
    fs::set_permissions(root.path(), fs::Permissions::from_mode(0o700))?;
    let compact = root.path().join("compact-indexes");
    fs::create_dir(&compact)?;
    fs::set_permissions(&compact, fs::Permissions::from_mode(0o700))?;
    for (name, mode) in [(JET, 0o600), ("genesis.bin", 0o400)] {
        let p = root.path().join(name);
        fs::write(&p, name)?;
        fs::set_permissions(p, fs::Permissions::from_mode(mode))?;
    }
    Ok(root)
}

#[test]
fn one_unlink_preserves_genesis_and_directory_and_recovers_after_sync_failure() -> Result<()> {
    let dir = output()?;
    let path = dir.path();
    let before = inventory(path)?;
    let checked = Cell::new(0);
    let run = |p: &Path, expected: &Manifest| -> Result<()> {
        ensure!(inventory(p)? == *expected);
        checked.set(checked.get() + 1);
        ensure!(checked.get() != 2, "interrupted after directory sync");
        Ok(())
    };
    assert!(remove(path, &before, &before, true, || Ok(()), run).is_err());
    assert_eq!(checked.get(), 2);
    let after = inventory(path)?;
    let result = remove(path, &after, &before, false, || Ok(()), run)?;
    assert_eq!(after, result);
    assert!(!path.join(JET).exists());
    assert_eq!(fs::read(path.join("genesis.bin"))?, b"genesis.bin");
    let mut full = after.clone();
    let preset = full.0.last_mut().unwrap();
    preset.hash = "45296998a6f8e2a784db5d9f95e18fc23f70441a1039446801089879b08c7ef0".into();
    preset.parts.push(preset.hash.clone());
    compare_retired(&after, &full)?;
    for field in [
        "/0/id/inode",
        "/0/changed/0",
        "/1/id/inode",
        "/1/modified/1",
        "/1/mode",
        "/1/size",
        "/1/uid",
        "/1/allocated",
        "/2/uid",
        "/2/changed/1",
        "/2/size",
    ] {
        let mut raw = json!(full);
        let field = raw.pointer_mut(field).unwrap();
        *field = json!(field.as_u64().unwrap() + 1);
        assert!(compare_retired(&after, &serde_json::from_value(raw)?).is_err());
    }
    Ok(())
}

#[test]
fn live_reader_replacement_hardlink_or_revocation_blocks_removal() -> Result<()> {
    for fault in [
        "reader",
        "link",
        "renamed",
        "extra",
        "revoked",
        "genesis",
        "wrong target",
    ] {
        let dir = output()?;
        let path = dir.path();
        let mut before = inventory(path)?;
        if fault == "wrong target" {
            before.0.swap(1, 2);
        }
        let check = Cell::new(0);
        let result = remove(
            path,
            &before,
            &before,
            true,
            || {
                check.set(check.get() + 1);
                ensure!(fault != "revoked" || check.get() < 2);
                Ok(())
            },
            |root, _| {
                let jet = root.join(JET);
                match fault {
                    "reader" => bail!("busy"),
                    "link" => fs::hard_link(jet, root.join("alias"))?,
                    "renamed" => {
                        fs::rename(&jet, root.join("old"))?;
                        fs::write(jet, "other")?;
                    }
                    "extra" => fs::write(root.join("status"), "unexpected")?,
                    "genesis" => fs::remove_file(root.join("genesis.bin"))?,
                    _ => (),
                }
                Ok(())
            },
        );
        assert!(result.is_err(), "{fault}");
        assert!(path.join(JET).exists(), "{fault}");
    }
    Ok(())
}

fn fixture() -> Result<Intent> {
    let original: replay::Identity = serde_json::from_value(
        json!({"device":64512,"inode":191046183,"uid":1000,"gid":1001,
        "mode":0o100600,"link_count":1,"length":2_391_808_853_u64,
        "changed_seconds":1798442948,"changed_nanoseconds":542573430,
        "modified_seconds":1798442948,"modified_nanoseconds":542573430}),
    )?;
    let member = |name: &str, inode: u64, mode: u32, size: u64| {
        json!({"path":name,"directory":name.is_empty(),
        "id":{"dev":64512,"mount":77,"inode":inode},"mode":mode,"uid":1000,"gid":1001,"size":size,
        "allocated":if name == JET {2_391_814_144u64} else {4096},"hash":"","parts":[],
        "changed":[1798442948,542573430],"modified":[1798442948,542573430]})
    };
    let mut compact = member("compact-indexes", 191102977, 0o700, 0);
    compact["directory"] = json!(true);
    let before: Manifest = serde_json::from_value(json!([
        member("", 1, 0o700, 0),
        compact,
        member(JET, 191046183, 0o600, original.length),
        member("genesis.bin", 2, 0o400, 132347)
    ]))?;
    let subject = Subject {
        campaign: CAMPAIGN.parse()?,
        boot: BOOT.into(),
        epoch_version: 22,
        handback: r2::Bound {
            path: "/review".into(),
            sha256: sha("review"),
        },
        retry: sha("retry"),
        operation: OPERATION.parse()?,
        order: sha("order"),
        drain: sha("drain"),
        predecessor: sha("predecessor"),
        output: Uuid::new_v4(),
        assignment: sha("row"),
        path: "/artifact/epoch-1000.jet".into(),
        allocated_bytes: original_shape(&before, &original)?,
        original,
        before,
    };
    let plan = Plan {
        schema: PLAN.into(),
        generation: 28,
        subject,
        previous_intent: None,
        jet_present: true,
    };
    let document = Approval {
        schema: APPROVAL.into(),
        plan,
        issued_at: OBSERVED + 60,
        valid_until: OBSERVED + 240,
        no_safe_resume: true,
        remove_only_interrupted_partial_jet: true,
        retain_genesis_directories_snapshot_cache_and_evidence: true,
    };
    Ok(Intent {
        approval: r2::Bound {
            path: "/approval".into(),
            sha256: pointer(&document)?,
        },
        document,
        generation: 29,
        started_at: OBSERVED + 65,
        free_bytes_before: 4096,
    })
}

#[test]
fn only_the_interrupted_jet_can_be_planned() -> Result<()> {
    let subject = fixture()?.document.plan.subject;
    for (key, replacement) in [
        ("/0/mode", json!(0o755)),
        ("/0/id/dev", json!(0)),
        ("/1/path", json!("compact")),
        ("/1/id/inode", json!(191102978)),
        ("/1/id/mount", json!(78)),
        ("/1/mode", json!(0o755)),
        ("/1/directory", json!(false)),
        ("/1/uid", json!(0)),
        ("/2/path", json!("epoch-1001.jet")),
        ("/2/id/inode", json!(191046160)),
        ("/2/id/mount", json!(78)),
        ("/2/allocated", json!(0)),
        ("/2/size", json!(0)),
        ("/2/mode", json!(0o644)),
        ("/2/changed/1", json!(6)),
        ("/2/uid", json!(0)),
        ("/2/gid", json!(0)),
        ("/3/path", json!("other")),
        ("/3/size", json!(0)),
        ("/3/id/inode", json!(191046183)),
    ] {
        let mut v = json!(subject.before);
        *v.pointer_mut(key).unwrap() = replacement;
        assert!(
            original_shape(&serde_json::from_value(v)?, &subject.original).is_err(),
            "{key}"
        );
    }
    let mut missing = subject.before.clone();
    missing.0.remove(1);
    assert!(original_shape(&missing, &subject.original).is_err());
    let mut bad = subject.original;
    bad.link_count = 2;
    assert!(original_shape(&subject.before, &bad).is_err());
    Ok(())
}

#[test]
fn no_implicit_permission_or_replay_authority() -> Result<()> {
    let intent = fixture()?;
    let approval = intent.document;
    let plan = &approval.plan;
    approval.check(plan, approval.issued_at)?;
    assert!(approval.check(plan, approval.issued_at - 1).is_err());
    assert!(approval.check(plan, approval.valid_until).is_err());
    for change in [
        |a: &mut Approval| a.no_safe_resume = false,
        |a: &mut Approval| a.remove_only_interrupted_partial_jet = false,
        |a: &mut Approval| a.retain_genesis_directories_snapshot_cache_and_evidence = false,
        |a: &mut Approval| a.valid_until = a.issued_at + 3601,
        |a: &mut Approval| a.schema = accounts::POLICY.approval_schema.into(),
        |a: &mut Approval| a.plan.subject.retry = sha("wrong"),
        |a: &mut Approval| a.plan.generation += 1,
        |a: &mut Approval| a.plan.previous_intent = Some(sha("intent")),
        |a: &mut Approval| a.plan.jet_present = false,
    ] {
        let mut foreign = approval.clone();
        change(&mut foreign);
        assert!(foreign.check(plan, intent.started_at).is_err());
    }
    let mut extras = json!(approval);
    extras["retry_authorized"] = json!(true);
    assert!(serde_json::from_value::<Approval>(extras).is_err());
    Ok(())
}

#[test]
fn the_plan_and_resume_pin_every_nested_index_stamp() -> Result<()> {
    let s = fixture()?.document.plan.subject;
    let mut before = s.before;
    let mut folder = json!(&before.0[1]);
    folder["id"]["inode"] = json!(7);
    folder["path"] = json!("compact-indexes/1000");
    before.0.insert(2, serde_json::from_value(folder)?);
    let mut file = json!(&before.0[3]);
    file["id"]["inode"] = json!(8);
    // Exercise the actual large index geometry with synthetic metadata.
    file["size"] = json!(11_214_327_370u64);
    file["path"] = json!(format!(
        "compact-indexes/1000/epoch-1000-bafyrei{}-mainnet-cid-to-offset-and-size.index",
        "a".repeat(52)
    ));
    before.0.insert(3, serde_json::from_value(file)?);
    original_shape(&before, &s.original)?;
    let mut after = before.clone();
    after.0.remove(4);
    absent(&before, &after)?;
    let mut full = after.clone();
    full.0[3].hash = sha("index");
    full.0[3].parts = vec![sha("part"); 335];
    let preset = full.0.last_mut().unwrap();
    preset.hash = "45296998a6f8e2a784db5d9f95e18fc23f70441a1039446801089879b08c7ef0".into();
    preset.parts.push(preset.hash.clone());
    compare_retired(&after, &full)?;
    let mut truncated = full.clone();
    truncated.0[3].parts.pop();
    assert!(compare_retired(&after, &truncated).is_err());
    for field in [
        "/2/changed/0",
        "/3/modified/1",
        "/3/id/inode",
        "/3/allocated",
    ] {
        let mut data = json!(after);
        *data.pointer_mut(field).unwrap() = json!(101);
        let drift = serde_json::from_value(data)?;
        assert!(absent(&before, &drift).is_err(), "{field}");
        assert!(compare_retired(&drift, &full).is_err(), "{field}");
    }
    after.0.remove(3);
    assert!(absent(&before, &after).is_err());
    before.0[3].path = "compact-indexes/1000/unknown".into();
    assert!(original_shape(&before, &s.original).is_err());
    Ok(())
}

#[test]
fn pending_and_resumed_intents_require_independent_plans_and_exact_events() -> Result<()> {
    let c = Connection::open_in_memory()?;
    c.execute_batch("CREATE TABLE settings(k TEXT PRIMARY KEY,v TEXT); CREATE TABLE events(seq INTEGER PRIMARY KEY,at,epoch,kind,data);")?;
    assert!(!removed(&c)? && !completed(&c)?);
    let intent = fixture()?;
    let mut j = Journal {
        attempts: vec![intent.clone()],
        done: None,
    };
    let mut events = vec![(2, START.into(), serde_json::to_string(&intent)?)];
    assert!(j.check(&c, &events).is_err());
    event(&c, Some(N), PLANNED, &intent.document.plan)?;
    event(&c, Some(N), START, &intent)?;
    j.check(&c, &events)?;
    assert!(removed(&c).is_err());
    put(&c, KEY, &j)?;
    // No committed interruption or protected campaign in this test.
    assert!(permits_absence(&c, &intent.document.plan.subject.original).is_err());
    let mut resume = intent.clone();
    resume.document.plan.generation += 2;
    resume.generation += 2;
    resume.document.plan.jet_present = false;
    resume.document.plan.previous_intent = Some(pointer(&intent)?);
    resume.approval.sha256 = pointer(&resume.document)?;
    event(&c, Some(N), PLANNED, &resume.document.plan)?;
    j.attempts.push(resume.clone());
    assert!(j.check(&c, &events).is_err());
    events.push((4, START.into(), serde_json::to_string(&resume)?));
    j.check(&c, &events)?;
    let mut after = intent.document.plan.subject.before;
    after.0.remove(2);
    let done = Completion {
        intent_sha256: pointer(&resume)?,
        after,
        finished_at: resume.started_at + 1,
        free_bytes_after: 8192,
        directory_synced: true,
        verified_absent: true,
    };
    j.done = Some(done.clone());
    assert!(j.check(&c, &events).is_err());
    events.push((5, END.into(), serde_json::to_string(&done)?));
    j.check(&c, &events)?;
    for change in [
        |v: &mut Completion| v.directory_synced = false,
        |v: &mut Completion| v.verified_absent = false,
        |v: &mut Completion| v.intent_sha256 = sha("old intent"),
        |v: &mut Completion| v.after.0[1].mode = 0o755,
        |v: &mut Completion| v.after.0[2].size = 0,
        |v: &mut Completion| v.finished_at = i64::MAX,
    ] {
        let mut wrong = done.clone();
        change(&mut wrong);
        events[2].2 = serde_json::to_string(&wrong)?;
        j.done = Some(wrong);
        assert!(j.check(&c, &events).is_err());
    }
    Ok(())
}
