#[cfg(test)]
#[test]
fn private_parking_resume_binds_identity_and_without_intent_rejects_absence() {
    ensure_test_root();
    let t = tempfile::tempdir().unwrap();
    let make = |name| {
        let p = t.path().join(name);
        fs::create_dir(&p).unwrap();
        File::open(p).unwrap()
    };
    let dir = make("source");
    let s = Store {
        dir: make("receipts"),
        i: 0,
    };
    let q = anchored_park(&dir, &s, 0, "test-ledger").unwrap();
    assert_eq!(
        anchored_park(&dir, &s, 0, "test-ledger")
            .unwrap()
            .metadata()
            .unwrap()
            .ino(),
        q.metadata().unwrap().ino()
    );
    let name = "500.7".to_string();
    fs::write(procfd(&dir).join(&name), b"fixture").unwrap();
    let id = Stamp::of(&exists(&dir, &name).unwrap().unwrap()).unwrap();
    let l = Ledger {
        schema: "fixture".into(),
        scope: TARGETS[0].0.into(),
        iid: IID.into(),
        run_inode: 0,
        work_inode: 0,
        target: Stamp::of(&dir).unwrap(),
        files: BTreeMap::from([(name.clone(), id.clone())]),
        allocated_leaf_bytes: id.blocks * 512,
    };
    let entries = l.files.iter().collect::<Vec<_>>();
    reconcile_batch(&s, &dir, &q, &l, "test-ledger", 0, &entries).unwrap();
    move_one(&dir, &q, &name, &id).unwrap();
    assert!(reconcile_batch(&s, &dir, &q, &l, "test-ledger", 0, &entries).is_err());
    let proof = json!({"scope":l.scope,"iid":IID,"ledger":"test-ledger","batch":0,"count":1});
    s.json("batch-00000-intent.json", &proof).unwrap();
    reconcile_batch(&s, &dir, &q, &l, "test-ledger", 0, &entries).unwrap();
    fs::remove_file(procfd(&q).join(&name)).unwrap();
    assert!(reconcile_batch(&s, &dir, &q, &l, "test-ledger", 0, &entries).is_err());
    fs::rename(procfd(&dir).join(PARK), procfd(&dir).join("preserved")).unwrap();
    fs::create_dir(procfd(&dir).join(PARK)).unwrap();
    fs::set_permissions(procfd(&dir).join(PARK), fs::Permissions::from_mode(0o700)).unwrap();
    assert!(anchored_park(&dir, &s, 0, "test-ledger").is_err());
}
