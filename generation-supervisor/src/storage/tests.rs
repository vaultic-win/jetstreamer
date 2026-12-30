//! Isolated SQLite, throwaway managed trees and an in-memory object endpoint.
//! No host scans, process launches, credential discovery or network calls.
use super::*;
use std::{
    cell::{Cell, RefCell},
    fs,
    os::unix::fs::{PermissionsExt, symlink},
};
use tempfile::TempDir;

struct Host {
    tmp: TempDir,
    db: Connection,
}
impl Host {
    fn new() -> Result<Self> {
        let tmp = tempfile::tempdir()?;
        fs::set_permissions(tmp.path(), fs::Permissions::from_mode(0o700))?;
        let db = Connection::open_in_memory()?;
        init(&db)?;
        init(&db)?;
        Ok(Self { tmp, db })
    }
    fn open(&self, generation: u64) -> Result<Store<'_>> {
        let mut s = Store::open(&self.db, "test-node", self.tmp.path(), generation)?;
        s.probe = Some(|_| Ok(()));
        Ok(s)
    }
}
pub(super) fn closed(s: &Store<'_>, kind: Kind) -> Result<Uuid> {
    let id = s.allocate(229, kind, "integration-1")?;
    let root = s.begin(id)?;
    let sub = root.join("cache");
    fs::create_dir(&sub)?;
    fs::write(sub.join("part"), "some data")?;
    fs::write(root.join("another"), "some data")?;
    fs::write(root.join("empty"), "")?;
    fs::set_permissions(root.join("another"), fs::Permissions::from_mode(0o400))?;
    let frozen = s.close(id)?;
    assert_eq!(s.close(id)?, frozen);
    s.prove(id, Gate::Drained, &sha(b"drain"))?;
    s.prove(id, Gate::NoStagedUsers, &sha(b"review"))?;
    s.prove(id, Gate::SafeForScratch, &sha(b"safe"))?;
    s.prove(id, Gate::RestartQualified, &sha(b"qualified"))?;
    Ok(id)
}

pub(super) fn reserve() -> Reservation {
    Reservation {
        receipt: sha(b"admission"),
        expires_at: now() + 600,
        staging: 4096,
        other_growth: 0,
        floor: 0,
    }
}
fn plan() -> Parking {
    Parking {
        consumers: BTreeSet::from(["future-1".into(), "future-2".into()]),
        restart_cursor: sha(b"restart"),
        reservation: reserve(),
    }
}
#[derive(PartialEq, Eq, Clone, Copy)]
enum ErrorAt {
    PutReply,
    DeleteReply,
    ConcurrentDelete,
    Readback,
    RestoreFetch,
}
pub(super) struct Backend {
    scope: ScratchScope,
    objects: RefCell<BTreeMap<String, Download>>,
    fail: Cell<Option<ErrorAt>>,
    pub(super) fetches: Cell<usize>,
    authority: Cell<bool>,
    puts: RefCell<Vec<String>>,
    deletes: RefCell<Vec<String>>,
}
impl Backend {
    pub(super) fn for_scope(scope: ScratchScope) -> Self {
        Self {
            scope,
            ..Self::new()
        }
    }
    pub(super) fn corrupt_next_readback(&self) {
        self.fail.set(Some(ErrorAt::Readback));
    }
    pub(super) fn object_count(&self) -> usize {
        self.objects.borrow().len()
    }
    pub(super) fn new() -> Self {
        Self {
            scope: ScratchScope {
                campaign: None,
                node: "test-node".into(),
                bucket: "scratch-test".into(),
                account: "a".repeat(32),
                owner_sha256: sha(b"marker"),
                private_scope_receipt: sha(b"broker"),
            },
            objects: Default::default(),
            fail: Default::default(),
            fetches: Default::default(),
            authority: Cell::new(true),
            puts: Default::default(),
            deletes: Default::default(),
        }
    }
    fn fail_once(&self, at: ErrorAt) -> bool {
        if self.fail.get() == Some(at) {
            self.fail.set(None);
            return true;
        }
        false
    }
}
impl ScratchBackend for Backend {
    fn scope(&self) -> &ScratchScope {
        &self.scope
    }
    fn authenticate_owner(&self) -> Result<()> {
        self.scope.validate()
    }
    fn fetch(&self, o: &Object) -> Result<Option<Download>> {
        assert_eq!(self.scope, o.scope);
        self.fetches.set(self.fetches.get() + 1);
        let data = self.objects.borrow();
        let Some(d) = data.get(&o.key()) else {
            return Ok(None);
        };
        if !o.manifest && self.fail_once(ErrorAt::RestoreFetch) {
            bail!("restore timeout")
        }
        let mut body = d.body.clone();
        if self.fail_once(ErrorAt::Readback) {
            body.push(0)
        }
        Ok(Some(Download {
            etag: d.etag.clone(),
            body,
        }))
    }
    fn put_if_absent(&self, o: &Object, body: &[u8]) -> Result<String> {
        let key = o.key();
        assert!(key.starts_with(&format!(
            "generation-supervisor-{}-scratch/",
            self.scope.node
        )));
        assert!(!key.contains(".jet"));
        assert!(!self.objects.borrow().contains_key(&key));
        let etag = format!("\"{}\"", sha(body));
        self.objects.borrow_mut().insert(
            key.clone(),
            Download {
                etag: etag.clone(),
                body: body.to_vec(),
            },
        );
        self.puts.borrow_mut().push(key);
        if self.fail_once(ErrorAt::PutReply) {
            bail!("lost PUT reply")
        }
        Ok(etag)
    }
    fn cleanup_authority(&self) -> Result<String> {
        ensure!(self.authority.get(), "append-only grant");
        Ok(sha(b"conditional test and separate authority"))
    }
    fn remove_restored(&self, cap: Removal<'_>) -> Result<()> {
        let key = cap.object().key();
        check_hash(cap.receipt())?;
        assert!(!cap.intent().is_nil());
        let mut data = self.objects.borrow_mut();
        if self.fail_once(ErrorAt::ConcurrentDelete) {
            data.get_mut(&key).unwrap().etag = "\"new\"".into();
        }
        ensure!(
            data.get(&key).unwrap().etag == cap.etag(),
            "412 changed identity"
        );
        data.remove(&key);
        self.deletes.borrow_mut().push(key);
        if self.fail_once(ErrorAt::DeleteReply) {
            bail!("lost delete reply")
        }
        Ok(())
    }
}

#[test]
fn superseded_output_only_after_exact_registered_failure() -> Result<()> {
    use crate::state::{self, Campaign, State};
    let tmp = tempfile::tempdir()?;
    let cfg = Campaign::new("test-node".into(), 229, 229, tmp.path().join("data"))?;
    let db = State::open(&tmp.path().join("state"), Some(cfg), true)?;
    let mut s = Store::open(&db.conn, "test-node", &db.config.root, db.generation as u64)?;
    s.probe = Some(|_| Ok(()));
    let mut e = db.epoch(229)?;
    let creator = "e229-a1";
    e.attempt = 1;
    for kind in [Kind::Snapshot, Kind::Cache, Kind::Archive] {
        let id = s.allocate(e.epoch, kind, creator)?;
        s.begin(id)?;
        s.pin(id, creator)?;
        e.artifacts.push(id);
    }
    db.save(&mut e, "allocated")?;
    let id = e.artifacts[2];
    let path = s.path(id)?;
    let preserved = serde_json::json!({"attempt":1,"artifacts":e.artifacts,"epoch":229,
        "reason":"approved repair","sample":e.sample});
    let key = "superseded:229:1";
    state::put(&db.conn, key, &preserved)?;
    assert!(s.abandon_empty_output(id).is_err());
    let digest = state::evidence(&db.conn, 229, "superseded", &preserved)?;
    assert!(s.abandon_empty_output(id).is_err());
    e.artifacts.clear();
    db.save(&mut e, "superseded")?;
    let mut wrong = preserved.clone();
    wrong["artifacts"][2] = serde_json::json!(Uuid::new_v4());
    state::put(&db.conn, key, &wrong)?;
    state::evidence(&db.conn, 229, "superseded", &wrong)?;
    assert!(s.abandon_empty_output(id).is_err());
    state::put(&db.conn, key, &preserved)?;
    db.conn.execute(
        "INSERT INTO effects VALUES ('x',229,1,1,'replay',?,NULL)",
        [r#"{"attempt":1}"#],
    )?;
    assert!(s.abandon_empty_output(id).is_err());
    db.conn
        .execute("UPDATE effects SET result='{}' WHERE id='x'", [])?;
    for f in ["epoch-229.jet", ".hidden", "genesis.bin"] {
        let p = path.join(f);
        fs::write(&p, vec![0u8; if f == "genesis.bin" { 132_347 } else { 0 }])?;
        fs::set_permissions(&p, fs::Permissions::from_mode(0o400))?;
        assert!(s.abandon_empty_output(id).is_err());
        assert_eq!(s.load(id)?.kind, Kind::Archive);
        assert_eq!(s.load(id)?.phase, Writing);
        fs::remove_file(p)?;
    }
    symlink(&path, path.join("genesis.bin"))?;
    assert!(s.abandon_empty_output(id).is_err());
    fs::remove_file(path.join("genesis.bin"))?;
    let frozen = s.abandon_empty_output(id)?;
    assert_eq!(s.abandon_empty_output(id)?, frozen);
    assert_eq!(s.load(id)?.kind, Kind::Failure);
    for gate in [
        Gate::DiagnosticsPreserved,
        Gate::RetryEnded,
        Gate::NoStagedUsers,
        Gate::Drained,
        Gate::Obsolete,
    ] {
        s.prove(id, gate, &digest)?;
    }
    s.sweep()?;
    assert_eq!(s.load(id)?.phase, Retained);
    s.release(id, creator)?;
    s.sweep()?;
    assert_eq!(s.load(id)?.phase, Removed);
    Ok(())
}

#[test]
fn cached_archive_proofs_still_need_a_fresh_inventory() -> Result<()> {
    use crate::state::{Campaign, State};
    let tmp = tempfile::tempdir()?;
    let cfg = Campaign::new("test-node".into(), 229, 229, tmp.path().join("data"))?;
    let db = State::open(&tmp.path().join("state"), Some(cfg), true)?;
    let mut s = Store::open(&db.conn, "test-node", &db.config.root, db.generation as u64)?;
    s.probe = Some(|_| Ok(()));
    let id = closed(&s, Kind::Archive)?;
    for g in required(Kind::Archive)
        .iter()
        .chain([Gate::Obsolete].iter())
    {
        s.prove(id, *g, &sha(b"cached"))?;
    }
    let rows = s.sweep()?;
    assert_eq!(rows[0].phase, Retained);
    assert!(rows[0].reason.contains("inventory"));
    assert!(s.path(id)?.exists());
    assert_eq!(
        db.conn.query_row(
            "SELECT count(*) FROM storage_journal WHERE event='local removal intent'",
            [],
            |r| r.get::<_, usize>(0)
        )?,
        0
    );
    Ok(())
}

#[test]
fn snapshot_intent_checks_assignment_and_exact_replay_schema() -> Result<()> {
    use std::os::unix::fs::MetadataExt;
    for variant in [
        "extra",
        "other_cache",
        "generation",
        "inode",
        "fingerprint",
        "valid",
    ] {
        let host = Host::new()?;
        let s = host.open(1)?;
        let id = s.allocate(229, Kind::Snapshot, "e229-a1")?;
        let path = s.begin(id)?;
        let meta = fs::metadata(&path)?;
        let cache = s.allocate(229, Kind::Cache, "e229-a1")?;
        let output = s.allocate(229, Kind::Archive, "e229-a1")?;
        let dirs = crate::replay::StorageDirs {
            snapshot: path.clone(),
            cache: s.begin(cache)?,
            output: s.begin(output)?,
        };
        let name = "snapshot-98978468-test.tar.zst";
        let snapshot = crate::replay::Snapshot {
            bucket: "mainnet-beta-ledger-us-ny5".into(),
            name: format!("98928278/hourly/{name}"),
            generation: "1633247540234587".into(),
            size: 4,
            crc32c: "qBoX8Q==".into(),
            md5_hash: None,
        };
        let mut claim = serde_json::json!({"schema":"generation-supervisor-gcs-intent-v1",
            "epoch":229,"manifest":format!("sha256:{}",sha(b"manifest")),"snapshot":snapshot,
            "attempt":"/test/attempts/229-1","directory":path,"device":meta.dev(),"inode":meta.ino(),
            "managed":dirs,"staging":path.join("snapshot.partial"),"gcloud_staging":path.join("snapshot.partial_.gstmp")});
        match variant {
            "extra" => claim["unexpected"] = true.into(),
            "other_cache" => claim["managed"]["cache"] = serde_json::json!(dirs.output),
            "generation" => claim["snapshot"]["generation"] = 123.into(),
            "inode" => claim["inode"] = 0.into(),
            "fingerprint" => claim["manifest"] = "unknown".into(),
            _ => {}
        }
        let intent = path.join(".snapshot-intent-v1.json");
        fs::write(&intent, serde_json::to_vec(&claim)?)?;
        fs::set_permissions(&intent, fs::Permissions::from_mode(0o400))?;
        fs::write(path.join(name), b"data")?;
        let frozen = s.close(id)?;
        for gate in [
            Gate::Drained,
            Gate::NoStagedUsers,
            Gate::RestartQualified,
            Gate::SafeForScratch,
        ] {
            s.prove(id, gate, &frozen)?;
        }
        let b = Backend::new();
        let result = s.park(id, plan(), &b);
        if variant == "valid" {
            let set = result?;
            let installed = s.restore(id, set, reserve(), &b)?;
            assert_eq!(
                serde_json::from_slice::<serde_json::Value>(&fs::read(
                    installed.join(".snapshot-intent-v1.json")
                )?)?,
                claim
            );
        } else {
            assert!(result.is_err(), "{variant}");
            assert!(b.puts.borrow().is_empty());
            assert_eq!(s.load(id)?.phase, Retained);
        }
    }
    Ok(())
}

#[test]
fn cleanup_after_last_pin_and_proofs_only() -> Result<()> {
    let host = Host::new()?;
    let s = host.open(1)?;
    let id = closed(&s, Kind::Archive)?;
    s.pin(id, "plugin")?;
    s.pin(id, "boundary")?;
    s.prove(id, Gate::Obsolete, &sha(b"obsolete"))?;
    for gate in required(Kind::Archive) {
        s.prove(id, *gate, &sha(format!("{gate:?}").as_bytes()))?;
        assert_eq!(s.sweep()?[0].phase, Retained);
    }
    s.release(id, "plugin")?;
    s.release(id, "plugin")?;
    assert_eq!(s.sweep()?[0].phase, Retained);
    s.release(id, "boundary")?;
    assert_eq!(s.sweep()?[0].phase, Retained);
    s.prove(id, Gate::NoStagedUsers, &sha(b"reviewed again"))?;
    let item = &s.sweep()?[0];
    assert_eq!(item.phase, Removed);
    assert!(item.measured_free.is_some());
    assert!(s.pin(id, "new").is_err());
    assert_eq!(s.sweep()?[0].phase, Removed);
    assert!(!host.tmp.path().join(id.to_string()).exists());
    Ok(())
}

#[test]
fn strict_artifact_release_matrix() -> Result<()> {
    let host = Host::new()?;
    let s = host.open(1)?;
    for kind in [
        Kind::Failure,
        Kind::Build,
        Kind::Evidence,
        Kind::Temporary,
        Kind::Archive,
    ] {
        let id = closed(&s, kind)?;
        s.prove(id, Gate::Obsolete, &sha(b"obsolete"))?;
        for gate in required(kind) {
            s.sweep()?;
            assert_eq!(s.load(id)?.phase, Retained);
            s.prove(id, *gate, &sha(format!("{gate:?}").as_bytes()))?;
        }
        s.sweep()?;
        assert_eq!(s.load(id)?.phase, Removed);
    }
    Ok(())
}

#[test]
fn repair_worktrees_keep_their_journaled_parent_across_restarts() -> Result<()> {
    let host = Host::new()?;
    let store = host.open(1)?;
    let flat = store.allocate(274, Kind::Worktree, "old")?;
    let scoped = store.allocate_epoch(274, Kind::Worktree, "new")?;
    let other = store.allocate_epoch(295, Kind::Worktree, "other")?;
    let root = host.tmp.path();
    let parent = root.join("epoch-274");
    assert!(store.begin(scoped).is_err());
    assert_eq!(
        store.recorded_path(scoped)?,
        parent.join(scoped.to_string())
    );
    assert_eq!(store.recorded_path(flat)?, root.join(flat.to_string()));
    drop(store);
    let reopened = host.open(2)?;
    assert_eq!(
        reopened.recorded_path(scoped)?,
        parent.join(scoped.to_string())
    );
    fs::rename(&parent, root.join("old-parent"))?;
    fs::create_dir(&parent)?;
    fs::set_permissions(&parent, fs::Permissions::from_mode(0o700))?;
    assert!(reopened.recorded_path(scoped).is_err());
    assert_eq!(reopened.recorded_path(flat)?, root.join(flat.to_string()));
    assert_eq!(
        reopened.recorded_path(other)?,
        root.join("epoch-295").join(other.to_string())
    );
    Ok(())
}

#[test]
fn registry_does_not_grant_arbitrary_paths() -> Result<()> {
    let host = Host::new()?;
    let s = host.open(5)?;
    assert!(host.open(6).is_err());
    assert!(s.allocate(0, Kind::Temporary, "owner").is_err());
    assert!(s.allocate(300, Kind::Temporary, "../main").is_err());
    assert!(s.path(Uuid::new_v4()).is_err());
    let id = s.allocate(201, Kind::Worktree, "repair")?;
    assert!(s.begin(id).is_err());
    assert!(s.checkout(id, host.tmp.path(), "--force").is_err());
    let ordinary = s.allocate(201, Kind::Build, "build")?;
    assert!(
        s.checkout(ordinary, host.tmp.path(), &"a".repeat(40))
            .is_err()
    );
    drop(s);
    assert!(host.open(4).is_err());
    assert_eq!(host.open(6)?.load(id)?.phase, Allocated);
    Ok(())
}

#[test]
fn hard_links_symlinks_and_unknown_children_protect_tree() -> Result<()> {
    for mode in 0..4 {
        let h = Host::new()?;
        let s = h.open(1)?;
        let id = closed(&s, Kind::Snapshot)?;
        let path = s.path(id)?;
        let extra = path.join("extra");
        match mode {
            0 => symlink(&path, &extra)?,
            1 => fs::hard_link(path.join("empty"), &extra)?,
            2 => fs::write(extra, b"do not touch")?,
            _ => {
                fs::rename(path.join("empty"), h.tmp.path().join("saved"))?;
                fs::write(path.join("empty"), b"")?;
            }
        }
        s.prove(id, Gate::Obsolete, &sha(b"obsolete"))?;
        assert_eq!(s.sweep()?[0].phase, Retained);
        assert!(path.join("another").exists());
    }
    Ok(())
}

#[test]
fn defer_only_fresh_removal_of_the_current_replay_inputs() -> Result<()> {
    let host = Host::new()?;
    let s = host.open(1)?;
    let snapshot = closed(&s, Kind::Snapshot)?;
    let cache = closed(&s, Kind::Cache)?;
    let prior = closed(&s, Kind::Cache)?;
    let drain = sha(b"closed replay");
    for id in [snapshot, cache, prior] {
        s.prove(id, Gate::Obsolete, &drain)?;
    }
    let pair = DeferredInputs {
        epoch: 229,
        creator: "integration-1".into(),
        snapshot,
        cache,
        drain,
    };
    let mut a = s.load(cache)?;
    assert!(pair.matches(&a));
    a.creator = "other".into();
    assert!(!pair.matches(&a));
    a = s.load(cache)?;
    a.proofs.remove(&Gate::Obsolete);
    assert!(!pair.matches(&a));
    s.recover_except(None, Some(&pair))?;
    assert_eq!(s.load(prior)?.phase, Removed);
    assert_eq!(s.load(snapshot)?.phase, Retained);
    let mut a = s.load(cache)?;
    assert_eq!(a.phase, Retained);
    s.save(&mut a, Removing, "test interrupted removal intent", "")?;
    s.recover_except(None, Some(&pair))?;
    assert_eq!(s.load(cache)?.phase, Removed);
    assert_eq!(s.load(snapshot)?.phase, Retained);
    s.sweep()?;
    assert_eq!(s.load(snapshot)?.phase, Removed);
    Ok(())
}

#[test]
fn partial_removal_requires_prior_intent_and_same_tree() -> Result<()> {
    let host = Host::new()?;
    let mut s = host.open(1)?;
    let id = closed(&s, Kind::Cache)?;
    let path = s.path(id)?;
    s.prove(id, Gate::Obsolete, &sha(b"obsolete"))?;
    s.probe = Some(|_| bail!("open process"));
    assert_eq!(s.sweep()?[0].phase, Retained);
    let mut a = s.load(id)?;
    s.save(&mut a, Removing, "test interrupted removal intent", "")?;
    fs::remove_file(path.join("empty"))?;
    assert!(s.pin(id, "late").is_err());
    // The owner may replay the last evidence transaction before it gets
    // to sweep an interrupted intent. New or conflicting proofs stay blocked.
    s.prove(id, Gate::Obsolete, &sha(b"obsolete"))?;
    assert!(s.prove(id, Gate::Obsolete, &sha(b"replaced")).is_err());
    assert!(s.prove(id, Gate::RecoveryProved, &sha(b"new")).is_err());
    drop(s);
    let resumed = host.open(2)?;
    assert_eq!(resumed.sweep()?[0].phase, Removed);
    resumed.prove(id, Gate::Obsolete, &sha(b"obsolete"))?;
    assert!(!path.exists());
    Ok(())
}

#[test]
fn changed_inode_after_intent_never_removed() -> Result<()> {
    let host = Host::new()?;
    let s = host.open(1)?;
    let id = closed(&s, Kind::Cache)?;
    let path = s.path(id)?;
    s.prove(id, Gate::Obsolete, &sha(b"obsolete"))?;
    let mut a = s.load(id)?;
    s.save(&mut a, Removing, "test interrupted removal intent", "")?;
    fs::rename(&path, host.tmp.path().join("saved"))?;
    fs::create_dir(&path)?;
    fs::write(path.join("new"), "foreign")?;
    assert_eq!(s.sweep()?[0].phase, Removing);
    assert_eq!(fs::read(path.join("new"))?, b"foreign");
    Ok(())
}
#[test]
fn full_round_trip_releases_remote_only_after_all_consumers() -> Result<()> {
    let host = Host::new()?;
    let s = host.open(1)?;
    let id = closed(&s, Kind::Cache)?;
    let backend = Backend::new();
    let set = s.park(id, plan(), &backend)?;
    assert_eq!(s.park(id, plan(), &backend)?, set);
    assert_eq!(s.load(id)?.phase, RemoteOnly);
    assert!(s.path(id).is_err());
    let path = s.restore(id, set, reserve(), &backend)?;
    assert_eq!(fs::read(path.join("cache/part"))?, b"some data");
    assert_eq!(
        fs::metadata(path.join("another"))?.permissions().mode() & 0o777,
        0o400
    );
    assert_eq!(s.restore(id, set, reserve(), &backend)?, path);
    assert!(
        s.accept_restore(id, Uuid::new_v4(), "future-1", &sha(b"ok"), &backend)
            .is_err()
    );
    assert!(
        s.accept_restore(id, set, "stranger", &sha(b"ok"), &backend)
            .is_err()
    );
    for _ in 0..2 {
        s.accept_restore(id, set, "future-1", &sha(b"ok"), &backend)?;
    }
    assert!(backend.deletes.borrow().is_empty());
    s.accept_restore(id, set, "future-2", &sha(b"ok2"), &backend)?;
    assert_eq!(s.load(id)?.phase, Cleared);
    assert!(backend.objects.borrow().is_empty());
    assert_eq!(backend.puts.borrow().len(), 2);
    assert_eq!(*backend.puts.borrow(), *backend.deletes.borrow());
    assert!(
        backend
            .deletes
            .borrow()
            .last()
            .unwrap()
            .contains("/manifest-")
    );
    assert_eq!(s.sweep()?[0].consumers.len(), 2);
    s.accept_restore(id, set, "future-2", &sha(b"ok2"), &backend)?;
    Ok(())
}

#[test]
fn crash_reconciliation_preserves_exact_keys() -> Result<()> {
    let host = Host::new()?;
    let s = host.open(1)?;
    let id = closed(&s, Kind::Snapshot)?;
    let backend = Backend::new();
    backend.fail.set(Some(ErrorAt::PutReply));
    assert!(s.park(id, plan(), &backend).is_err());
    assert_eq!(s.load(id)?.phase, Uploading);
    assert_eq!(backend.puts.borrow().len(), 1);
    drop(s);
    let s = host.open(2)?;
    assert_eq!(s.recover(Some(&backend))?[0].phase, RemoteOnly);
    assert_eq!(backend.puts.borrow().len(), 2);
    let set = s.park(id, plan(), &backend)?;
    backend.fail.set(Some(ErrorAt::RestoreFetch));
    assert!(s.restore(id, set, reserve(), &backend).is_err());
    assert_eq!(s.load(id)?.phase, Restoring);
    drop(s);
    let s = host.open(3)?;
    assert_eq!(s.recover(Some(&backend))?[0].phase, Restored);
    s.accept_restore(id, set, "future-1", &sha(b"ok"), &backend)?;
    backend.fail.set(Some(ErrorAt::DeleteReply));
    assert!(
        s.accept_restore(id, set, "future-2", &sha(b"ok2"), &backend)
            .is_err()
    );
    assert_eq!(s.load(id)?.phase, Deleting);
    assert_eq!(backend.deletes.borrow().len(), 1);
    drop(s);
    let s = host.open(4)?;
    for _ in 0..2 {
        assert_eq!(s.recover(Some(&backend))?[0].phase, Cleared);
    }
    assert_eq!(backend.deletes.borrow().len(), 2);
    Ok(())
}

#[test]
fn changed_remote_object_is_protected_under_race() -> Result<()> {
    let host = Host::new()?;
    let s = host.open(1)?;
    let id = closed(&s, Kind::Cache)?;
    let backend = Backend::new();
    let set = s.park(id, plan(), &backend)?;
    s.restore(id, set, reserve(), &backend)?;
    s.accept_restore(id, set, "future-1", &sha(b"ok"), &backend)?;
    backend.fail.set(Some(ErrorAt::ConcurrentDelete));
    assert!(
        s.accept_restore(id, set, "future-2", &sha(b"ok2"), &backend)
            .is_err()
    );
    let item = &s.recover(Some(&backend))?[0];
    assert_eq!(item.phase, Deleting);
    assert_eq!(item.consumers.len(), 2);
    assert!(backend.deletes.borrow().is_empty());
    Ok(())
}
#[test]
fn append_only_or_changed_restores_never_clear_scratch() -> Result<()> {
    let host = Host::new()?;
    let s = host.open(1)?;
    let id = closed(&s, Kind::Cache)?;
    let backend = Backend::new();
    let set = s.park(id, plan(), &backend)?;
    let path = s.restore(id, set, reserve(), &backend)?;
    s.accept_restore(id, set, "future-1", &sha(b"ok"), &backend)?;
    backend.authority.set(false);
    assert!(
        s.accept_restore(id, set, "future-2", &sha(b"ok2"), &backend)
            .is_err()
    );
    assert_eq!(s.load(id)?.phase, DeletePending);
    fs::write(path.join("cache/part"), "changed")?;
    backend.authority.set(true);
    assert_eq!(s.recover(Some(&backend))?[0].phase, DeletePending);
    assert_eq!(backend.deletes.borrow().len(), 0);
    Ok(())
}
#[test]
fn no_local_loss_on_corrupt_readback_or_unsafe_scope() -> Result<()> {
    let host = Host::new()?;
    let s = host.open(1)?;
    let id = closed(&s, Kind::Ledger)?;
    let path = s.path(id)?;
    let mut backend = Backend::new();
    backend.scope.node = "../bad".into();
    assert!(s.park(id, plan(), &backend).is_err());
    backend.scope.node = "another-node".into();
    assert!(s.park(id, plan(), &backend).is_err());
    let mut backend = Backend::new();
    backend.scope.bucket = "solana-archive-with-accounts-data".into();
    assert!(s.park(id, plan(), &backend).is_err());
    let backend = Backend::new();
    backend.fail.set(Some(ErrorAt::Readback));
    assert!(s.park(id, plan(), &backend).is_err());
    assert_eq!(s.load(id)?.phase, Verifying);
    assert_eq!(fs::read(path.join("cache/part"))?, b"some data");
    assert!(backend.deletes.borrow().is_empty());
    Ok(())
}
#[test]
fn reject_unreserved_and_clobbering_restore() -> Result<()> {
    let h = Host::new()?;
    let s = h.open(1)?;
    let id = closed(&s, Kind::Cache)?;
    let path = s.path(id)?;
    let b = Backend::new();
    let mut p = plan();
    p.reservation.floor = u64::MAX;
    assert!(s.park(id, p, &b).is_err());
    let set = s.park(id, plan(), &b)?;
    assert!(
        s.restore(
            id,
            set,
            Reservation {
                staging: 0,
                ..reserve()
            },
            &b
        )
        .is_err()
    );
    fs::write(&path, "unrelated")?;
    assert!(s.restore(id, set, reserve(), &b).is_err());
    assert_eq!(fs::read(path)?, b"unrelated");
    assert_eq!(b.deletes.borrow().len(), 0);
    Ok(())
}
#[test]
fn blocked_sweep_protects_its_tree_without_starving_an_independent_spill() -> Result<()> {
    let host = Host::new()?;
    let mut s = host.open(1)?;
    let blocked = closed(&s, Kind::Cache)?;
    s.prove(blocked, Gate::Obsolete, &sha(b"obsolete"))?;
    let id = closed(&s, Kind::Snapshot)?;
    let disk = DiskPressure {
        available: 8192,
        candidate_peak: 8193,
        ..Default::default()
    };
    let offers = [ColdSet {
        id,
        measured_relief: 1,
        staging: reserve().staging,
        upload_and_verify_secs: 1,
        restore_secs: 1,
        next_use_in_secs: 3,
    }];
    assert_eq!(s.pressure(&disk, &offers)?.next, PressureAction::Sweep);
    s.probe = Some(|_| bail!("tree still referenced"));
    let rows = s.sweep()?;
    let row = rows.iter().find(|r| r.id == blocked).unwrap();
    assert_eq!(row.phase, Retained);
    assert_eq!(row.reason, "tree still referenced");
    let plan = s.pressure(&disk, &offers)?;
    assert_eq!(plan.next, PressureAction::ReserveSpill(id));
    assert!(plan.freeze);
    assert_eq!(plan.target_relief, 1);
    assert!(s.path(blocked)?.exists());
    let mut a = s.load(blocked)?;
    s.save(&mut a, Removing, "test interrupted removal intent", "")?;
    s.sweep()?;
    assert_eq!(s.load(blocked)?.phase, Removing);
    assert_eq!(s.pressure(&disk, &offers)?.next, PressureAction::Sweep);
    s.probe = Some(|_| Ok(()));
    s.sweep()?;
    assert_eq!(s.load(blocked)?.phase, Removed);
    assert_eq!(s.load(id)?.phase, Retained);
    Ok(())
}

#[test]
fn pressure_replans_after_actual_relief_and_never_credits_future_eviction() {
    let d = DiskPressure {
        available: 200,
        floor: 100,
        candidate_peak: 180,
        hysteresis: 10,
        ..Default::default()
    };
    let c = ColdSet {
        id: Uuid::new_v4(),
        measured_relief: 140,
        staging: 10,
        upload_and_verify_secs: 10,
        restore_secs: 5,
        next_use_in_secs: 360,
    };
    let small = ColdSet {
        id: Uuid::new_v4(),
        measured_relief: 100,
        ..c.clone()
    };
    let impossible = ColdSet {
        staging: 101,
        measured_relief: 90,
        id: Uuid::new_v4(),
        ..c.clone()
    };
    assert_eq!(plan_pressure(&d, true, &[]).next, PressureAction::Sweep);
    // The proposed allocation may wait for relief. Existing writers cannot.
    for (committed_growth, forecast_growth) in [(180, 0), (0, 180)] {
        let live = DiskPressure {
            candidate_peak: 0,
            committed_growth,
            forecast_growth,
            ..d.clone()
        };
        let plan = plan_pressure(&live, false, std::slice::from_ref(&small));
        assert!(plan.freeze);
        assert_eq!(plan.next, PressureAction::CheckpointOrGuardStop);
    }
    assert_eq!(
        plan_pressure(&d, false, &[c.clone(), small.clone(), impossible.clone()]).next,
        PressureAction::ReserveSpill(small.id)
    );
    assert_eq!(
        plan_pressure(&d, false, &[impossible]).next,
        PressureAction::CheckpointOrGuardStop
    );
    assert!(
        !plan_pressure(
            &DiskPressure {
                available: 337,
                ..d.clone()
            },
            false,
            &[]
        )
        .freeze
    );
    let fast = DiskPressure {
        write_bytes_per_sec: 100,
        safe_spill_secs: 2,
        candidate_peak: 0,
        ..d
    };
    assert!(plan_pressure(&fast, false, &[c]).freeze);
}

#[test]
fn bounded_ticks_eventually_verify_restore_and_cleanup() -> Result<()> {
    let h = Host::new()?;
    let s = h.open(1)?;
    let id = closed(&s, Kind::Ledger)?;
    let b = Backend::new();
    s.parts_left.set(Some(1));
    let result = s.park(id, plan(), &b).unwrap_err();
    assert!(result.is::<scratch::BatchComplete>());
    let overlap = || manage::transfer_overlap(&s, &explain(&h.db, "test-node")?);
    assert_eq!(overlap()?, reserve().staging);
    let set = explain(&h.db, "test-node")?[0].scratch_set.unwrap();
    let advance = |to: Phase| -> Result<()> {
        for _ in 0..10 {
            s.parts_left.set(Some(1));
            if s.recover(Some(&b))?[0].phase == to {
                return Ok(());
            }
        }
        bail!("batch stalled")
    };
    advance(RemoteOnly)?;
    assert_eq!(overlap()?, 0);
    assert_eq!(b.puts.borrow().len(), 2);
    s.parts_left.set(Some(0));
    assert!(
        s.restore(id, set, reserve(), &b)
            .unwrap_err()
            .is::<scratch::BatchComplete>()
    );
    // Simulate a crash after writing part of the first archive member.
    fs::write(
        s.root.join(format!(".restore-{set}")).join("another"),
        b"some",
    )?;
    let staged = s.load(id)?;
    let copy = staged.set.as_ref().unwrap();
    let used = copy.staged_bytes(&s.lock)?;
    assert!(used > 0 && used < staged.manifest.logical());
    assert_eq!(overlap()?, reserve().staging - used);
    advance(Restored)?;
    assert_eq!(fs::read(s.path(id)?.join("another"))?, b"some data");
    assert_eq!(fs::read(s.path(id)?.join("cache/part"))?, b"some data");
    assert_eq!(overlap()?, 0);
    s.accept_restore(id, set, "future-1", &sha(b"ok"), &b)?;
    assert!(s.release(id, "future-1").is_err());
    s.parts_left.set(Some(1));
    assert!(
        s.accept_restore(id, set, "future-2", &sha(b"ok2"), &b)
            .unwrap_err()
            .is::<scratch::BatchComplete>()
    );
    assert_eq!(overlap()?, 0);
    assert!(!manage::pending_cleanup(&s, &explain(&h.db, "test-node")?)?);
    advance(Cleared)?;
    assert_eq!(b.deletes.borrow().len(), 2);
    Ok(())
}

#[test]
fn parked_warmup_is_bound_to_the_controller_attempt_until_cleanup() -> Result<()> {
    use crate::state::{Epoch, Phase as Stage};
    let host = Host::new()?;
    let s = host.open(1)?;
    let b = Backend::new();
    let id = s.allocate(229, Kind::Snapshot, "e229-a1")?;
    fs::write(s.begin(id)?.join("snapshot"), b"retained bytes")?;
    s.close(id)?;
    let qualify = || -> Result<()> {
        for gate in [
            Gate::Drained,
            Gate::NoStagedUsers,
            Gate::SafeForScratch,
            Gate::RestartQualified,
        ] {
            s.prove(id, gate, &sha(b"qualified"))?;
        }
        Ok(())
    };
    qualify()?;
    let mut e = Epoch::new(229, 1);
    e.phase = Stage::Warmup;
    e.artifacts.push(id);
    e.attempt = 1;
    assert!(s.load(id)?.cold(&e));
    let set = s.park_for_controller(id, sha(b"qualified"), reserve(), &b)?;
    let inventory = || explain(&host.db, "test-node");
    assert!(!warmup_ready(&e, &inventory()?)?);
    assert_eq!(s.resume_bytes(&e, b.scope())?, Some((id, 14)));
    let wrong = ScratchScope {
        bucket: "another-bucket".into(),
        ..b.scope().clone()
    };
    assert!(s.resume_bytes(&e, &wrong).is_err());
    for case in 0..6 {
        let mut other = e.clone();
        match case {
            0 => other.attempt += 1,
            1 => other.held = true,
            2 => other.imported = true,
            3 => other.phase = Stage::Acquire,
            4 => other.epoch += 1,
            _ => other.operation = Some(Uuid::new_v4()),
        }
        assert!(s.resume_bytes(&other, b.scope())?.is_none());
    }
    let installed = s.restore(id, set, reserve(), &b)?;
    assert_eq!(fs::read(installed.join("snapshot"))?, b"retained bytes");
    assert!(resuming(&s, &inventory()?[0])?);
    assert!(!warmup_ready(&e, &inventory()?)?);
    let owner = format!("controller-{set}");
    s.accept_restore(id, set, &owner, &sha(b"installed"), &b)?;
    assert!(!warmup_ready(&e, &inventory()?)?);
    s.release(id, &owner)?;
    assert!(warmup_ready(&e, &inventory()?)?);
    assert!(!s.load(id)?.cold(&e)); // No bounce back to scratch.
    assert!(b.objects.borrow().is_empty());
    qualify()?;
    let manual = s.park(id, plan(), &b)?;
    assert!(s.resume_bytes(&e, b.scope())?.is_none());
    s.restore(id, manual, reserve(), &b)?;
    assert!(!resuming(&s, &inventory()?[0])?);
    Ok(())
}

#[test]
fn automatic_park_repeats_with_a_new_set_and_a_new_consumer() -> Result<()> {
    let host = Host::new()?;
    let s = host.open(1)?;
    let id = closed(&s, Kind::Snapshot)?;
    let b = Backend::new();
    let mut consumers = BTreeSet::new();
    for _ in 0..2 {
        let set = s.park_for_controller(id, sha(b"qualified"), reserve(), &b)?;
        s.restore(id, set, reserve(), &b)?;
        let a = s.load(id)?;
        let user = a.set.as_ref().unwrap().controller()?.unwrap();
        assert_eq!(user, format!("controller-{set}"));
        assert!(consumers.insert(user.clone()));
        s.accept_restore(id, set, &user, &sha(b"received"), &b)?;
        s.release(id, &user)?;
        for gate in [
            Gate::Drained,
            Gate::NoStagedUsers,
            Gate::SafeForScratch,
            Gate::RestartQualified,
        ] {
            s.prove(id, gate, &sha(b"qualified"))?;
        }
    }
    let mut manual = plan();
    manual.consumers = BTreeSet::from([format!("controller-{}", Uuid::new_v4())]);
    s.park(id, manual, &b)?;
    assert!(s.load(id)?.set.as_ref().unwrap().controller()?.is_none());
    Ok(())
}

pub(super) fn maintenance_plan() -> crate::planner::Plan {
    use crate::planner::{Forecast, Plan};
    let now = now();
    let forecast = Forecast {
        epoch: 301,
        lane: 1,
        host: "test-node".into(),
        start: now,
        eta: now + 3600,
        phase_eta: now + 60,
        plan_only: false,
        reserve: 0,
        pct: 0.,
        epoch_pct: 0.,
        assumption: "".into(),
        stages: vec![],
    };
    Plan {
        observed_ratio: None,
        measurements: Default::default(),
        id: 1,
        at: now,
        p10: now + 3400,
        eta: now + 3600,
        p90: now + 4000,
        previous: None,
        target: 0,
        proven: 0,
        trial: 0,
        assumed_release: 0,
        slots: 1,
        free: 0,
        disk_capacity: None,
        floor: 0,
        growth: 0,
        epochs: vec![forecast],
        bottleneck: "test".into(),
        conditional: false,
    }
}

#[test]
fn failed_spill_and_cleanup_isolate_only_with_a_fresh_hard_fit() -> Result<()> {
    use crate::{
        planner::Limits,
        state::{self, Campaign, State},
    };
    let tmp = tempfile::tempdir()?;
    let cfg = Campaign::new("test-node".into(), 301, 301, tmp.path().join("data"))?;
    let db = State::open(&tmp.path().join("state"), Some(cfg), true)?;
    let limits = Limits {
        floor: 1_000_000_000,
        guard_margin: 1_000_000_000,
        ..Default::default()
    };
    let mut p = maintenance_plan();
    p.epochs[0].reserve = u64::MAX; // A waiting lane still needs its own fit.
    let mut e = db.epoch(301)?;
    e.phase = state::Phase::Warmup;
    db.save(&mut e, "queued")?;
    state::put(&db.conn, "pause", &false)?;
    let open = || -> Result<Store<'_>> {
        let mut s = Store::open(&db.conn, "test-node", &db.config.root, db.generation as u64)?;
        s.probe = Some(|_| Ok(()));
        Ok(s)
    };
    let backend = Backend::new();
    let s = open()?;
    let id = closed(&s, Kind::Snapshot)?;
    backend.fail.set(Some(ErrorAt::PutReply));
    assert!(
        s.park_for_controller(id, sha(b"qualified"), reserve(), &backend)
            .is_err()
    );
    drop(s);
    let check = |p: &crate::planner::Plan, overlap: u64, must_freeze: bool| -> Result<()> {
        db.conn.execute(
            "INSERT OR REPLACE INTO plans VALUES(1,?,?)",
            params![p.at, serde_json::to_string(p)?],
        )?;
        // Deliberately omit the backend. Recovery must still report the error.
        assert!(maintain(&db, &limits, None).is_err());
        assert_eq!(
            state::get::<u64>(&db.conn, "storage_overlap_bytes")?,
            Some(overlap)
        );
        let sample = state::get::<serde_json::Value>(&db.conn, "storage_sample")?.unwrap();
        let available = sample["available"].as_u64().unwrap();
        let rate = sample["write_rate"].as_u64().unwrap();
        let short = (available as u128) < 2_000_000_000 + overlap as u128 + rate as u128 * 60;
        assert_eq!(
            state::get::<bool>(&db.conn, "pressure")?,
            Some(must_freeze || short)
        );
        Ok(())
    };
    check(&p, reserve().staging, false)?;
    let s = open()?;
    let row = s.recover(Some(&backend))?.remove(0);
    assert_eq!(row.phase, RemoteOnly);
    let set = row.scratch_set.unwrap();
    s.restore(id, set, reserve(), &backend)?;
    assert!(!manage::pending_cleanup(
        &s,
        &explain(&db.conn, "test-node")?
    )?);
    backend.authority.set(false);
    assert!(
        s.accept_restore(
            id,
            set,
            &format!("controller-{set}"),
            &sha(b"installed"),
            &backend
        )
        .is_err()
    );
    assert!(manage::pending_cleanup(
        &s,
        &explain(&db.conn, "test-node")?
    )?);
    assert!(backend.deletes.borrow().is_empty());
    drop(s);
    check(&p, 0, false)?;
    p.growth = u64::MAX;
    check(&p, 0, false)?; // Lifetime forecasts are a spill target, not committed bytes.
    p.floor = u64::MAX;
    check(&p, 0, true)?; // The actual protected floor is still binding.
    p.floor = 0;
    p.growth = 0;
    p.at -= 71;
    check(&p, 0, true)?;
    p.at = now();
    p.epochs[0].reserve = 1;
    let order = Uuid::new_v4();
    e.operation = Some(order);
    db.save(&mut e, "missing order")?;
    check(&p, 0, true)?;
    let image = serde_json::json!({"path":"/path","sha256":sha(b"image")});
    let mut spec = serde_json::json!({
        "id": order, "generation":db.generation, "attempt":e.attempt,
        "plan":{"epoch":301, "root":db.config.root, "manifest":"/manifest",
            "manifest_fingerprint":sha(b"manifest"), "node":image, "worker":image,
            "genesis":"/genesis", "threads":1,
            "snapshot":{"bucket":"test","name":"sample","generation":"1",
                        "size":1,"crc32c":"AA=="}
        },
        "action":"Replay", "node":db.config.node, "boot":"test",
        "dir":db.dir.join("ops").join(order.to_string()), "issued":p.at,
        "cpus":[1], "memory":1, "runtime":120, "disk_floor":limits.floor,
        "budget":u64::MAX, "image":"test"
    });
    db.conn.execute(
        "INSERT INTO effects VALUES(?,301,?,?,'replay',?,NULL)",
        params![order.to_string(), db.generation, p.at, spec.to_string()],
    )?;
    check(&p, 0, false)?; // Rolling stage reserve fits despite lifetime peak.
    spec["budget"] = serde_json::json!(1);
    db.conn
        .execute("UPDATE effects SET spec=?", [spec.to_string()])?;
    check(&p, 0, false)?;
    Ok(())
}

#[test]
fn idle_maintenance_and_owner_fence_require_no_backend() -> Result<()> {
    use crate::{
        planner::Limits,
        state::{self, Campaign, State},
    };
    let tmp = tempfile::tempdir()?;
    let cfg = Campaign::new("test-node".into(), 301, 301, tmp.path().join("data"))?;
    let db = State::open(&tmp.path().join("state"), Some(cfg), true)?;
    let plan = maintenance_plan();
    let now = plan.at;
    db.conn.execute(
        "INSERT INTO plans VALUES(1,?,?)",
        params![now, serde_json::to_string(&plan)?],
    )?;
    let limits = Limits {
        floor: 1_000_000_000,
        guard_margin: 1_000_000_000,
        ..Default::default()
    };
    maintain(&db, &limits, None)?;
    assert_eq!(
        state::get::<bool>(&db.conn, "pressure")?,
        Some(fs2::available_space(&db.config.root)? < 2_000_000_000)
    );
    let mut e = db.epoch(301)?;
    e.phase = state::Phase::LocalChecks;
    e.sample.resident = limits.staging.saturating_mul(3);
    db.save(&mut e, "queued")?;
    state::put(&db.conn, "pause", &false)?;
    let (d, _) = manage::fit(&db, &limits, &plan)?;
    assert_eq!(d.candidate_peak, limits.staging);
    e.operation = Some(Uuid::new_v4());
    e.phase = state::Phase::Upload;
    db.save(&mut e, "upload")?;
    let (d, _) = manage::fit(&db, &limits, &plan)?;
    assert_eq!(d.committed_growth, limits.staging);
    let repairs = format!("gs-repair-{}", db.config.id);
    let root = db.config.root.join(".repair");
    state::private(&root)?;
    let lock = Store::open(&db.conn, &repairs, &root, db.generation as u64)?;
    lock.allocate(301, Kind::Worktree, "ticket")?;
    maintain(&db, &limits, None)?;
    drop(lock);
    maintain(&db, &limits, None)?;
    fs::rename(&root, db.config.root.join(".other"))?;
    state::private(&root)?;
    assert!(maintain(&db, &limits, None).is_err());
    let s = Store::open(&db.conn, "test-node", &db.config.root, db.generation as u64)?;
    let id = s.allocate(301, Kind::Cache, "test")?;
    state::put(&db.conn, "generation", &(db.generation + 1))?;
    assert!(s.begin(id).is_err());
    drop(s);
    assert!(maintain(&db, &limits, None).is_err());
    Ok(())
}

#[test]
fn pre_readback_journal_upgrade_preserves_objects_and_requires_fresh_proof() -> Result<()> {
    let c = Connection::open_in_memory()?;
    c.execute_batch(
        "CREATE TABLE storage_objects(
        set_id TEXT NOT NULL, ordinal INTEGER NOT NULL, binding TEXT UNIQUE NOT NULL,
        etag TEXT,delete_intent TEXT,absent_at INTEGER,PRIMARY KEY(set_id,ordinal));
        INSERT INTO storage_objects VALUES('a',0,'b','tag','intent',42);",
    )?;
    assert!(!has_readback_column(&c)?);
    init(&c)?;
    assert!(has_readback_column(&c)?);
    assert!(c.query_row("SELECT etag='tag' AND delete_intent='intent' AND absent_at=42 AND verified IS NULL FROM storage_objects WHERE binding='b'",[],|r|r.get::<_,bool>(0))?);
    c.execute("UPDATE storage_objects SET verified=7", [])?;
    init(&c)?;
    assert_eq!(
        c.query_row("SELECT verified FROM storage_objects", [], |r| r
            .get::<_, i64>(0))?,
        7
    );
    Ok(())
}

impl Store<'_> {
    pub(crate) fn restore_before_replay(
        &mut self,
        e: &crate::state::Epoch,
        cursor: &str,
    ) -> Result<()> {
        self.probe = Some(|_| Ok(()));
        let mut b = Backend::new();
        b.scope.node.clone_from(&self.node);
        let id = e.artifacts[0];
        let set = self.park_for_controller(id, cursor.into(), reserve(), &b)?;
        self.restore(id, set, reserve(), &b)?;
        let consumer = format!("controller-{set}");
        let receipt = crate::state::evidence(
            self.db,
            e.epoch,
            "storage-restore-installed",
            &serde_json::json!({"consumer":consumer,"epoch_version":e.version,"set":set,
                "artifact":id,"installed": self.load(id)?.manifest.digest()?, "node":self.node}),
        )?;
        self.accept_restore(id, set, &consumer, &receipt, &b)?;
        manage::release_cleared(self, &self.sweep()?)
    }
}

fn large_cache(s: &Store<'_>) -> Result<Artifact> {
    let id = closed(s, Kind::Cache)?;
    let mut a = s.load(id)?;
    let file = a
        .manifest
        .0
        .iter()
        .find(|v| v.size > 0 && !v.directory)
        .unwrap()
        .clone();
    a.manifest.0.resize(4096, file);
    Ok(a)
}

fn replace_data(db: &Connection, a: &Artifact) -> Result<String> {
    let data = serde_json::to_string(a)?;
    assert!(data.len() > 1024 * 1024);
    assert_eq!(
        db.execute(
            "UPDATE storage_artifacts SET data=? WHERE id=?",
            params![data, a.id.to_string()]
        )?,
        1
    );
    Ok(data)
}

#[test]
fn large_summary_rechecks_data_blocker_clock_and_node() -> Result<()> {
    let h = Host::new()?;
    let s = h.open(1)?;
    let mut a = large_cache(&s)?;
    let first = replace_data(&h.db, &a)?;
    let base = explain(&h.db, &s.node)?.remove(0);
    assert_eq!(base.bytes, a.manifest.allocated());
    assert!(summaries::known_local_cache(&s.node, &first));
    assert!(!summaries::known_local_cache("other-node", &first));
    h.db.execute(
        "UPDATE storage_artifacts SET changed=?, blocker='busy'",
        [now() - 900],
    )?;
    let changed = explain(&h.db, &s.node)?.remove(0);
    assert!(changed.age_secs >= 900);
    assert_eq!(changed.reason, "busy");
    h.db.execute("UPDATE storage_artifacts SET blocker=NULL", [])?;
    assert_eq!(explain(&h.db, &s.node)?[0].reason, base.reason);
    // Keep the same row, version and timestamp. Only the bytes changed.
    a.manifest.0.pop();
    a.consumers.insert("live".into());
    let second = replace_data(&h.db, &a)?;
    assert!(!summaries::known_local_cache(&s.node, &second));
    let current = explain(&h.db, &s.node)?.remove(0);
    assert!(current.bytes < base.bytes);
    assert_eq!(current.consumers, ["live"]);
    h.db.execute("UPDATE storage_artifacts SET data=data || 'x'", [])?;
    assert!(explain(&h.db, &s.node).is_err());
    assert!(cold_candidates(&h.db, &s.node, &[]).is_err());
    assert!(s.load(a.id).is_err());
    Ok(())
}

#[test]
fn local_cache_never_hides_a_new_cold_candidate() -> Result<()> {
    let h = Host::new()?;
    let s = h.open(1)?;
    let mut a = large_cache(&s)?;
    a.epoch_dir = a.dir.clone();
    let mut e = crate::state::Epoch::new(a.epoch, now());
    let check = |a: &Artifact, e: &crate::state::Epoch, eligible: bool| -> Result<()> {
        let raw = replace_data(&h.db, a)?;
        let before = cold_candidates(&h.db, &s.node, std::slice::from_ref(e))?;
        assert_eq!(before.contains_key(&a.id), eligible);
        explain(&h.db, &s.node)?;
        assert_eq!(summaries::known_local_cache(&s.node, &raw), !eligible);
        assert_eq!(
            cold_candidates(&h.db, &s.node, std::slice::from_ref(e))?,
            before
        );
        Ok(())
    };
    check(&a, &e, false)?;
    a.proofs.insert(Gate::Yielded, sha(b"yield"));
    check(&a, &e, true)?;
    a.proofs.remove(&Gate::Yielded);
    e.imported = true;
    e.phase = crate::state::Phase::ReadyPair;
    a.lane = Some(serde_json::from_value(serde_json::json!({
        "input":{"epoch":a.epoch,"kind":a.kind,"directory":h.tmp.path(),
            "manifest_sha256":sha(b"manifest"),"handoff":{"path":h.tmp.path(),"sha256":sha(b"handoff")}},
        "parent":a.epoch_dir, "restart":sha(b"restart")
    }))?);
    check(&a, &e, true)?;
    a.lane = None;
    a.kind = Kind::Snapshot;
    a.creator = format!("e{}-a{}", e.epoch, e.attempt);
    e.imported = false;
    e.phase = crate::state::Phase::Warmup;
    e.artifacts.push(a.id);
    check(&a, &e, true)
}

#[test]
fn storage_inventory_preserves_changed_then_id_order() -> Result<()> {
    let h = Host::new()?;
    let s = h.open(1)?;
    let mut ids = [
        closed(&s, Kind::Cache)?,
        closed(&s, Kind::Snapshot)?,
        closed(&s, Kind::Archive)?,
    ];
    ids.sort();
    h.db.execute(
        "UPDATE storage_artifacts SET changed=CASE WHEN id=? THEN 100 ELSE 101 END",
        [ids[2].to_string()],
    )?;
    let got = explain(&h.db, &s.node)?
        .into_iter()
        .map(|r| r.id)
        .collect::<Vec<_>>();
    assert_eq!(got, [ids[2], ids[0], ids[1]]);
    Ok(())
}
