//! Real lane releases, filesystem and storage journal. The census and the
//! object service are fakes. All receipts and input data live in the fixture.
use super::*;
use crate::{
    r2::{self, Bound, Destination},
    storage::{
        lanes::{Input, Lane},
        tests::{Backend, maintenance_plan},
    },
};
use serde_json::Value;
use std::{fs, os::unix::fs::PermissionsExt};
use tempfile::TempDir;

const EPOCH: u64 = 296;
const CID: &str = "bafyreig5pqhwelpi6f4fikdp4bzd6ezntyuviuxdpvlausdmv5mpzewade";
const SLOT: &str = "slot-to-cid";
const OFFSET: &str = "cid-to-offset-and-size";

fn index(kind: &str) -> String {
    format!("epoch-{EPOCH}-{CID}-mainnet-{kind}.index")
}

fn private_dir(path: &Path) -> Result<()> {
    fs::create_dir(path)?;
    fs::set_permissions(path, fs::Permissions::from_mode(0o700))?;
    Ok(())
}

fn member(path: &Path, bytes: &[u8], mode: u32) -> Result<()> {
    fs::write(path, bytes)?;
    fs::set_permissions(path, fs::Permissions::from_mode(mode))?;
    Ok(())
}

fn pin(db: &State, value: &Value) -> Result<Bound> {
    let path = db.dir.join(format!("{}.json", Uuid::new_v4()));
    let data = serde_json::to_vec(value)?;
    member(&path, &data, 0o400)?;
    Ok(Bound {
        path,
        sha256: sha(&data),
    })
}

struct Fixture {
    db: State,
    id: Uuid,
    path: PathBuf,
    release: Offload,
    backend: Backend,
    _tmp: TempDir,
}

impl Fixture {
    fn new() -> Result<Self> {
        let tmp = tempfile::tempdir()?;
        let campaign = state::Campaign::new(
            "test-node".into(),
            EPOCH,
            EPOCH + 1,
            tmp.path().join("managed"),
        )?;
        let db = State::open(&tmp.path().join("state"), Some(campaign), true)?;
        let cut = sha(b"import cut");
        state::put(&db.conn, "import", &cut)?;
        state::put(&db.conn, "mode", &"storage")?;
        state::put(&db.conn, "offload_paused", &false)?;
        let mut e = db.epoch(EPOCH)?;
        e.imported = true;
        e.phase = state::Phase::ReadyPair;
        e.inventory = "ready-pair".into();
        db.save(&mut e, "imported lane")?;

        let parent = tmp.path().join("compact-indexes");
        private_dir(&parent)?;
        let path = parent.join(EPOCH.to_string());
        private_dir(&path)?;
        member(&path.join(index(SLOT)), b"slot map", 0o400)?;
        member(&path.join(index(OFFSET)), b"offset map", 0o600)?;
        let kind = Kind::Cache;
        let inspected = inspect_lane(&db, EPOCH, kind, &path)?;
        assert_eq!(inspected["authorized"], false);
        assert_eq!(inspected["idle"], true);
        let manifest_sha256 = inspected["manifest_sha256"].as_str().unwrap().to_owned();
        let id = Uuid::new_v4();
        let binding = json!({
            "id":id, "epoch":EPOCH, "directory":path, "kind":kind,
            "campaign":db.config.id, "manifest_sha256":manifest_sha256, "cut":cut
        });
        let terminal = pin(&db, &json!({"epoch":EPOCH, "result":"closed"}))?;
        let drain = pin(
            &db,
            &json!({
                "epoch":EPOCH, "physically_drained":true, "no_staged_users":true,
                "no_future_writer":true, "terminal":terminal
            }),
        )?;
        let qualification = pin(&db, &json!({"test":"restore by content"}))?;
        let restart = pin(
            &db,
            &json!({
                "schema":"generation-supervisor-portable-restart-v1", "input":binding,
                "qualification":qualification, "verified_by_content":true,
                "new_inodes_accepted":true, "restore_to_original_directory":true,
                "exclusive_until_return":true
            }),
        )?;
        let handoff = pin(
            &db,
            &json!({
                "schema":"generation-supervisor-legacy-handoff-v1", "epoch":EPOCH,
                "campaign":db.config.id, "cut":cut, "physically_drained":true, "drain":drain,
                "approved_action":"park-portable-inputs", "input":binding, "restart":restart,
                "safe_for_scratch":true, "retire_after_authenticated_readback":true
            }),
        )?;
        let input = Input {
            epoch: EPOCH,
            kind,
            directory: path.clone(),
            manifest_sha256,
            handoff,
        };
        let destination = Destination {
            account: "a".repeat(32),
            bucket: r2::BUCKET.into(),
            public_origin: r2::PUBLIC_ORIGIN.into(),
        };
        let release = Offload {
            schema: "generation-supervisor-offload-v1".into(),
            node: db.config.node.clone(),
            campaign: db.config.id,
            boot: state::boot()?,
            cut,
            destination,
            scratch_cleanup_prefix: ScratchScope::node_prefix(&db.config.node),
            valid_until: now() + 3600,
            lanes: BTreeMap::from([(
                id,
                Lane {
                    input,
                    next_use: None,
                },
            )]),
        };
        let release = Offload::load(&db, &pin(&db, &serde_json::to_value(release)?)?)?;
        let backend = Backend::for_scope(release.scope()?);
        Ok(Self {
            db,
            id,
            path,
            release,
            backend,
            _tmp: tmp,
        })
    }

    fn store(&self) -> Result<Store<'_>> {
        let mut s = managed_store(&self.db)?;
        s.probe = Some(|_| Ok(()));
        Ok(s)
    }

    fn run(&self, s: &Store<'_>, pending: bool, due: Option<Uuid>) -> Result<()> {
        let limits = Limits {
            staging: 4096,
            ..Default::default()
        };
        let pressure = DiskPressure {
            available: 1 << 24,
            ..Default::default()
        };
        let mut plan = maintenance_plan();
        plan.epochs.clear(); // Portable lanes have a separate next-use schedule.
        let action = if !pending && due.is_none() {
            let cold = offer(s, &self.db, &s.load(self.id)?, &plan, &limits)?
                .context("no authorized offer")?;
            let decision = plan_pressure(&pressure, false, &[cold]);
            ensure!(
                decision.next == PressureAction::ReserveSpill(self.id),
                "lane needed soon"
            );
            decision.next
        } else {
            PressureAction::AdmitAfterFit
        };
        dispatch(
            s,
            &self.db,
            &limits,
            &pressure,
            &plan,
            pending,
            due,
            action,
            &self.backend,
        )
    }
}

#[test]
fn only_fresh_snapshot_fit_or_storage_recheck_delays_discovery() -> Result<()> {
    let f = Fixture::new()?;
    let conn = &f.db.conn;
    let request = |ready_snapshot| {
        Some(ResumeRequest {
            id: f.id,
            ready_snapshot,
        })
    };
    assert!(!defer_discovery(conn, None, false)?);
    assert!(!defer_discovery(conn, request(false), false)?);
    assert!(defer_discovery(conn, request(true), false)?);
    state::put(conn, "gate:storage", &"stale storage forecast")?;
    assert!(defer_discovery(conn, None, false)?);
    assert!(!defer_discovery(conn, None, true)?);
    state::put(conn, "gate:storage", &Value::Null)?;
    assert!(!defer_discovery(conn, None, false)?);
    Ok(())
}

#[test]
fn portable_indexes_round_trip_at_original_path_without_claiming_a_replay() -> Result<()> {
    let f = Fixture::new()?;
    let mut s = f.store()?;
    s.enroll_lanes(&f.db, &f.release, false)?;
    s.enroll_lanes(&f.db, &f.release, false)?;
    assert_eq!(s.sweep()?.len(), 1);
    assert_eq!(s.path(f.id)?, f.path);
    let original = s.load(f.id)?;
    assert!(original.portable_idle(&f.db.epoch(EPOCH)?));
    assert!(original.blocker(false).is_some());
    assert!(f.db.paused()?); // The separate storage release never resumes execution.
    f.run(&s, false, None)?;
    assert_eq!(s.load(f.id)?.phase, RemoteOnly);
    let remote = s.sweep()?;
    assert_eq!(
        s.portable_remaining(EPOCH, &remote)?,
        original.manifest.logical()
    );
    assert_eq!(s.portable_remaining(EPOCH + 1, &remote)?, 0);
    assert_eq!(f.backend.object_count(), 2);
    assert!(!f.path.exists());
    assert_eq!(
        awaiting_return(&f.db.conn, &f.db.config.node)?,
        BTreeSet::from([EPOCH])
    );
    drop(s);

    // The next pass must recognize the absent child from its recorded parent.
    let mut s = f.store()?;
    let mut due = f.release.clone();
    due.lanes.get_mut(&f.id).unwrap().next_use = Some(0);
    s.enroll_lanes(&f.db, &due, false)?;
    f.run(&s, false, Some(f.id))?;
    assert_eq!(s.load(f.id)?.phase, Restored);
    assert_eq!(f.backend.object_count(), 2);
    assert_eq!(s.path(f.id)?, f.path);
    assert!(
        s.snapshot_tree(&s.load(f.id)?)?
            .same_data(&original.manifest)
    );
    assert_eq!(fs::read(f.path.join(index(OFFSET)))?, b"offset map");
    assert_eq!(fs::read(f.path.join(index(SLOT)))?, b"slot map");
    assert!(!f.db.config.root.join(f.id.to_string()).exists());
    f.run(&s, true, None)?;
    assert_eq!(f.backend.object_count(), 0);
    release_cleared(&s, &s.sweep()?)?;
    let restored = s.load(f.id)?;
    assert_eq!(restored.phase, Cleared);
    assert!(restored.consumers.is_empty());
    assert!(restored.proofs.is_empty());
    assert!(!restored.portable_idle(&f.db.epoch(EPOCH)?));
    assert!(awaiting_return(&f.db.conn, &f.db.config.node)?.is_empty());
    assert!(f.db.epoch(EPOCH)?.artifacts.is_empty());
    assert!(f.db.paused()?);
    Ok(())
}

#[test]
fn readback_failure_keeps_local_data_and_rechecks_release_on_recovery() -> Result<()> {
    let f = Fixture::new()?;
    let mut s = f.store()?;
    s.enroll_lanes(&f.db, &f.release, false)?;
    f.backend.corrupt_next_readback();
    assert!(f.run(&s, false, None).is_err());
    assert_eq!(s.load(f.id)?.phase, Verifying);
    assert_eq!(f.backend.object_count(), 2);
    assert!(f.path.exists());
    drop(s);

    let mut s = f.store()?;
    assert!(f.run(&s, true, None).is_err()); // No release attached to this pass.
    s.enroll_lanes(&f.db, &f.release, false)?;
    state::put(&f.db.conn, "offload_paused", &true)?;
    assert!(f.run(&s, true, None).is_err());
    state::put(&f.db.conn, "offload_paused", &false)?;
    s.lane_expiry = now();
    assert!(f.run(&s, true, None).is_err());
    s.enroll_lanes(&f.db, &f.release, false)?;
    let mut e = f.db.epoch(EPOCH)?;
    e.held = true;
    f.db.save(&mut e, "held during transfer")?;
    assert!(f.run(&s, true, None).is_err());
    assert_eq!(s.load(f.id)?.phase, Verifying);
    assert_eq!(fs::read(f.path.join(index(SLOT)))?, b"slot map");
    e.held = false;
    f.db.save(&mut e, "hold cleared")?;
    s.enroll_lanes(&f.db, &f.release, false)?;
    f.run(&s, true, None)?;
    assert_eq!(s.load(f.id)?.phase, RemoteOnly);
    assert!(!f.path.exists());
    Ok(())
}

#[test]
fn foreign_return_directory_and_changed_install_never_consume_remote_custody() -> Result<()> {
    let f = Fixture::new()?;
    let mut s = f.store()?;
    s.enroll_lanes(&f.db, &f.release, false)?;
    f.run(&s, false, None)?;
    private_dir(&f.path)?;
    member(&f.path.join("unrelated"), b"new owner", 0o600)?;
    assert!(f.run(&s, false, Some(f.id)).is_err());
    assert_eq!(fs::read(f.path.join("unrelated"))?, b"new owner");
    assert_eq!(s.load(f.id)?.phase, RemoteOnly);
    fs::rename(&f.path, f.path.with_file_name("other"))?;
    f.run(&s, false, Some(f.id))?;
    member(&f.path.join(index(OFFSET)), b"changed", 0o600)?;
    assert!(f.run(&s, true, None).is_err());
    assert_eq!(s.load(f.id)?.phase, Restored);
    assert_eq!(f.backend.object_count(), 2);
    Ok(())
}

#[test]
fn partial_restore_survives_a_new_controller_but_not_a_redirected_parent() -> Result<()> {
    let mut f = Fixture::new()?;
    let mut s = f.store()?;
    s.enroll_lanes(&f.db, &f.release, false)?;
    let source = s.load(f.id)?.manifest;
    f.run(&s, false, None)?;
    let mut due = f.release.clone();
    due.lanes.get_mut(&f.id).unwrap().next_use = Some(0);
    let renewal = pin(&f.db, &serde_json::to_value(due)?)?;
    s.enroll_lanes(&f.db, &Offload::load(&f.db, &renewal)?, false)?;
    s.parts_left.set(Some(0));
    let err = f.run(&s, false, Some(f.id)).unwrap_err();
    assert!(err.is::<scratch::BatchComplete>());
    // The active download is already priced by transfer_overlap.
    assert_eq!(s.portable_remaining(EPOCH, &s.sweep()?)?, 0);
    assert_eq!(s.load(f.id)?.phase, Restoring);
    assert!(!f.path.exists());
    // Simulate interruption partway through the packed volume.
    let set = s.load(f.id)?.set.unwrap().id()?;
    fs::write(
        s.root.join(format!(".restore-{set}")).join(index(OFFSET)),
        b"off",
    )?;
    drop(s);
    // Reopen SQLite under a new controller generation with the same object store.
    let generation = f.db.generation;
    let state_dir = f.db.dir.clone();
    drop(f.db);
    f.db = State::open(&state_dir, None, true)?;
    assert!(f.db.generation > generation);
    let mut s = f.store()?;
    let parent = f.path.parent().unwrap();
    let saved = parent.with_file_name("original-parent");
    fs::rename(parent, &saved)?;
    private_dir(parent)?;
    let due = Offload::load(&f.db, &renewal)?;
    s.enroll_lanes(&f.db, &due, false)?;
    assert!(!s.lanes.contains_key(&f.id));
    assert!(f.run(&s, true, None).is_err());
    assert!(!f.path.exists());
    assert_eq!(s.load(f.id)?.phase, Restoring);
    assert_eq!(f.backend.object_count(), 2);

    fs::remove_dir(parent)?;
    fs::rename(saved, parent)?;
    s.enroll_lanes(&f.db, &due, false)?;
    f.run(&s, true, None)?;
    let installed = s.load(f.id)?;
    assert_eq!(installed.phase, Restored);
    assert!(s.snapshot_tree(&installed)?.same_data(&source));
    assert_eq!(s.path(f.id)?, f.path);
    f.run(&s, true, None)?;
    release_cleared(&s, &s.sweep()?)?;
    assert_eq!(s.load(f.id)?.phase, Cleared);
    assert_eq!(f.backend.object_count(), 0);
    Ok(())
}

#[test]
fn three_hour_window_is_bound_to_first_code_turn_not_retries_or_restart() -> Result<()> {
    let mut f = Fixture::new()?;
    let mut e = f.db.epoch(EPOCH)?;
    e.phase = state::Phase::Reconcile;
    e.inventory = "missing".into();
    f.db.save(&mut e, "waiting")?;
    let basis = sha(b"source incident");
    let work = json!({"stage":"Coding","basis":basis});
    state::put(&f.db.conn, &format!("recovery:{EPOCH}"), &work)?;
    let begin = now() - 2700;
    for t in [begin, now()] {
        f.db.conn.execute(
            "INSERT INTO events(at,epoch,kind,data) VALUES(?,?,'recovery_turn',?)",
            params![t, EPOCH, work.to_string()],
        )?;
    }
    let expected = policy::Intent::RepairLocal {
        until: begin + 10800,
    };
    let plan = maintenance_plan();
    let l = Limits::default();
    let mut s = f.store()?;
    s.enroll_lanes(&f.db, &f.release, false)?;
    let original = s.load(f.id)?;
    assert_eq!(policy::intent(&f.db, &e, now())?, expected);
    assert!(offer(&s, &f.db, &original, &plan, &l)?.is_none());
    assert_eq!(f.backend.object_count(), 0);
    assert!(f.path.exists());
    drop(s);
    let state_dir = f.db.dir.clone();
    drop(f.db);
    f.db = State::open(&state_dir, None, true)?;
    assert_eq!(policy::intent(&f.db, &e, begin + 10799)?, expected);
    assert_eq!(
        policy::intent(&f.db, &e, begin + 10800)?,
        policy::Intent::Offload
    );
    // Put the original turn beyond the deadline. Later turns and ordinary
    // checks must not reacquire a local hold.
    f.db.conn.execute(
        "UPDATE events SET at=? WHERE at=? AND kind='recovery_turn'",
        params![now() - 10801, begin],
    )?;
    let mut s = f.store()?;
    s.enroll_lanes(&f.db, &f.release, false)?;
    f.run(&s, false, None)?;
    let rows = explain(&f.db.conn, &f.db.config.node)?;
    assert_eq!(s.load(f.id)?.phase, RemoteOnly);
    assert_eq!(
        s.portable_resume(&f.db, &e, &f.release, &rows)?,
        Some((f.id, 18))
    );
    let mut missing = f.release.clone();
    missing.lanes.clear();
    assert!(s.portable_resume(&f.db, &e, &missing, &rows)?.is_none());
    Ok(())
}

#[test]
fn each_observed_status_source_fences_enrollment_and_an_existing_lease() -> Result<()> {
    let f = Fixture::new()?;
    let mut s = f.store()?;
    for (key, value) in [
        (format!("pending_status_{EPOCH}"), json!({"pending":true})),
        ("status_failures".into(), json!({"296":"unresolved"})),
        (
            "inventory".into(),
            json!([{"pair":{"epoch":EPOCH},"status":{"file":"owned"}}]),
        ),
    ] {
        s.enroll_lanes(&f.db, &f.release, false)?;
        assert!(s.lanes.contains_key(&f.id));
        state::put(&f.db.conn, &key, &value)?;
        assert!(s.lane_fence(&s.load(f.id)?).is_err());
        s.enroll_lanes(&f.db, &f.release, false)?;
        assert!(!s.lanes.contains_key(&f.id));
        assert!(state::get::<Value>(&f.db.conn,"offload_blockers")?.unwrap()[f.id.to_string()]["reason"].is_string());
        f.db.conn.execute("DELETE FROM settings WHERE k=?", [key])?;
    }
    assert_eq!(f.backend.object_count(), 0);
    assert!(f.path.exists());
    Ok(())
}

#[test]
fn unsupported_directory_mixed_epoch_or_manual_cursor_cannot_be_parked() -> Result<()> {
    let f = Fixture::new()?;
    let check = || inspect_lane(&f.db, EPOCH, Kind::Cache, &f.path);
    assert!(inspect_lane(&f.db, EPOCH + 1, Kind::Cache, &f.path).is_err());
    let file = f.path.join("unapproved.txt");
    member(&file, b"extra", 0o600)?;
    assert!(check().is_err());
    let mut s = f.store()?;
    s.enroll_lanes(&f.db, &f.release, false)?;
    assert!(s.lanes.is_empty());
    assert_eq!(f.backend.object_count(), 0);
    let g = Fixture::new()?;
    let mut s = g.store()?;
    s.enroll_lanes(&g.db, &g.release, false)?;
    assert!(
        s.park_for_controller(
            g.id,
            sha(b"wrong"),
            crate::storage::tests::reserve(),
            &g.backend
        )
        .is_err()
    );
    assert_eq!(s.load(g.id)?.phase, Retained);
    Ok(())
}

#[test]
fn storage_only_rejects_mixed_registry_before_enrollment() -> Result<()> {
    let f = Fixture::new()?;
    let managed = f
        .store()?
        .allocate(EPOCH + 1, Kind::Snapshot, "unrelated")?;
    let error = rotate(
        &f.db,
        &Limits::default(),
        Some(&f.release.scope()?),
        None,
        None,
        Some((f.release.valid_until, false)),
        Some(&f.release),
    )
    .unwrap_err();
    assert!(
        error
            .to_string()
            .contains("managed storage requires execution")
    );
    let rows = explain(&f.db.conn, &f.db.config.node)?;
    assert_eq!(rows.len(), 1);
    assert_eq!(rows[0].id, managed);
    assert_eq!(rows[0].phase, Allocated);
    assert!(state::get::<Value>(&f.db.conn, "offload_eligible")?.is_none());
    Ok(())
}

#[test]
fn only_coverable_resume_shortfalls_can_defer_intake() -> Result<()> {
    let f = Fixture::new()?;
    let mut s = f.store()?;
    s.enroll_lanes(&f.db, &f.release, false)?;
    drop(s);
    let plan = planner::replan(&f.db, &Limits::default())?;
    assert_eq!(plan.epochs.len(), 2);
    let rows = explain(&f.db.conn, &f.db.config.node)?;
    let size = rows[0].bytes;
    assert!(size > 0);
    // Use small budgets independent of the filesystem hosting the test.
    let mut plan = plan;
    plan.floor = 1;
    f.db.conn.execute(
        "UPDATE plans SET data=? WHERE id=?",
        params![serde_json::to_string(&plan)?, plan.id],
    )?;
    let l = Limits {
        floor: 1,
        guard_margin: 1,
        staging: 4096,
        ..Default::default()
    };
    let scope = f.release.scope()?;
    let queue = BTreeSet::from([EPOCH + 1]);
    let check = |gap| can_prepare_resume(&f.db, &l, &scope, &queue, gap, &rows);
    assert!(check(size)?);
    assert!(!check(size + 1)?);
    assert_eq!(f.backend.object_count(), 0);
    assert!(f.path.exists());
    state::put(&f.db.conn, "offload_paused", &true)?;
    assert!(!check(size).unwrap_or(false));
    Ok(())
}

#[test]
fn runnable_snapshot_takes_a_batch_then_the_same_spill_continues() -> Result<()> {
    for (parts, phase) in [(1, Uploading), (2, Verifying)] {
        let mut f = Fixture::new()?;
        let mut s = f.store()?;
        s.enroll_lanes(&f.db, &f.release, false)?;
        let scope = f.release.scope()?;
        let id = s.allocate(EPOCH + 1, Kind::Snapshot, "e297-a1")?;
        fs::write(s.begin(id)?.join("snapshot"), b"verified input")?;
        s.close(id)?;
        for gate in [
            Gate::Drained,
            Gate::NoStagedUsers,
            Gate::SafeForScratch,
            Gate::RestartQualified,
        ] {
            s.prove(id, gate, &sha(b"cursor"))?;
        }
        let mut e = f.db.epoch(EPOCH + 1)?;
        e.phase = state::Phase::Warmup;
        e.attempt = 1;
        e.artifacts.push(id);
        f.db.save(&mut e, "queued")?;
        s.park_for_controller(
            id,
            sha(b"cursor"),
            crate::storage::tests::reserve(),
            &f.backend,
        )?;
        assert_eq!(s.resume_bytes(&e, &scope)?, Some((id, 14)));
        s.parts_left.set(Some(parts));
        assert!(
            f.run(&s, false, None)
                .unwrap_err()
                .is::<scratch::BatchComplete>()
        );
        let spill = s.load(f.id)?;
        assert_eq!(spill.phase, phase);
        let original = spill.set.unwrap().id()?;
        let rows = s.sweep()?;
        let staging = transfer_overlap(&s, &rows)?;
        assert_eq!(staging, 4096);
        let request = ResumeRequest {
            id,
            ready_snapshot: true,
        };
        let t = now();
        let due = Restore {
            id,
            start: t,
            seconds: 1,
            peak: 4096 + 14,
        };
        let d = DiskPressure {
            floor: 4096,
            committed_growth: 123,
            restore_overlap: staging,
            safe_spill_secs: 60,
            available: 4096 + 123 + staging + due.peak,
            ..Default::default()
        };
        let run = |req, input, pressure: &DiskPressure, items: &[StorageSummary]| {
            interruptible_spill(&s, items, &scope, req, &[input], pressure, t)
        };
        let mut deferred = request;
        deferred.ready_snapshot = false;
        assert_eq!(run(deferred, due, &d, &rows)?, None);
        let later = Restore {
            start: t + 122,
            ..due
        };
        assert_eq!(run(request, later, &d, &rows)?, None);
        let mut short = d.clone();
        short.available -= 1;
        assert_eq!(run(request, due, &short, &rows)?, None);
        let mut busy_disk = d.clone();
        busy_disk.write_bytes_per_sec = d.available;
        assert_eq!(run(request, due, &busy_disk, &rows)?, None);
        for busy in [
            Restoring,
            Installing,
            Restored,
            Deleting,
            DeletePending,
            Parked,
            Evicting,
            Removing,
        ] {
            let mut blocked = s.sweep()?;
            blocked.iter_mut().find(|r| r.id == f.id).unwrap().phase = busy;
            assert_eq!(run(request, due, &d, &blocked)?, None);
        }
        let mut conflict = s.sweep()?;
        conflict.iter_mut().find(|r| r.id == f.id).unwrap().epoch = e.epoch;
        assert_eq!(run(request, due, &d, &conflict)?, None);
        state::put(&f.db.conn, "offload_paused", &true)?;
        assert!(run(request, due, &d, &rows).is_err());
        state::put(&f.db.conn, "offload_paused", &false)?;
        let selected = run(request, due, &d, &rows)?;
        assert_eq!(selected, Some(id));

        // Interrupt after the new restore intent. Both reservations must
        // survive, with no local retirement and no provisional space credit.
        let l = Limits {
            staging: 4096,
            floor: 1,
            guard_margin: 1,
            ..Default::default()
        };
        let plan = planner::replan(&f.db, &Limits::default())?;
        s.parts_left.set(Some(0));
        let result = dispatch(
            &s,
            &f.db,
            &l,
            &d,
            &plan,
            true,
            selected,
            PressureAction::AdmitAfterFit,
            &f.backend,
        );
        assert!(result.unwrap_err().is::<scratch::BatchComplete>());
        assert_eq!(s.load(id)?.phase, Restoring);
        assert_eq!(
            s.load(id)?.set.unwrap().reservation().other_growth,
            123 + staging
        );
        retry_pressure(&f.db, &s, &l, Retry::Restore)?;
        assert_eq!(
            state::get::<u64>(&f.db.conn, OVERLAP)?,
            Some(staging + due.peak)
        );
        assert!(!warmup_ready(&e, &s.sweep()?)?);
        assert_eq!(s.load(f.id)?.phase, phase);
        assert!(f.path.exists());
        drop(s);
        let state_dir = f.db.dir.clone();
        drop(f.db);
        f.db = State::open(&state_dir, None, true)?;
        let mut s = f.store()?;
        s.enroll_lanes(&f.db, &f.release, false)?;
        let plan = planner::replan(&f.db, &Limits::default())?;
        let increased = DiskPressure {
            available: 1 << 24,
            committed_growth: 500,
            restore_overlap: staging + due.peak,
            ..d
        };
        dispatch(
            &s,
            &f.db,
            &l,
            &increased,
            &plan,
            true,
            None,
            PressureAction::AdmitAfterFit,
            &f.backend,
        )?;
        assert_eq!(s.load(id)?.phase, Restored);
        assert_eq!(
            s.load(id)?.set.unwrap().reservation().other_growth,
            500 + staging
        );
        assert!(!warmup_ready(&e, &s.sweep()?)?);
        s.parts_left.set(Some(1));
        assert!(
            f.run(&s, true, None)
                .unwrap_err()
                .is::<scratch::BatchComplete>()
        );
        retry_pressure(&f.db, &s, &l, Retry::Cleanup)?;
        assert_eq!(state::get::<u64>(&f.db.conn, OVERLAP)?, Some(staging));
        assert!(!warmup_ready(&e, &s.sweep()?)?);
        s.parts_left.set(None);
        f.run(&s, true, None)?;
        release_cleared(&s, &s.sweep()?)?;
        assert!(warmup_ready(&e, &s.sweep()?)?);
        assert_eq!(fs::read(s.path(id)?.join("snapshot"))?, b"verified input");
        assert_eq!(s.load(f.id)?.phase, phase);
        assert!(f.path.exists());
        f.run(&s, true, None)?;
        let finished = s.load(f.id)?;
        assert_eq!(finished.phase, RemoteOnly);
        assert_eq!(finished.set.unwrap().id()?, original);
        assert_eq!(f.backend.object_count(), 2);
    }
    Ok(())
}

#[test]
fn managed_snapshot_parks_after_deadline_and_returns_to_same_attempt() -> Result<()> {
    let f = Fixture::new()?;
    let s = f.store()?;
    let id = s.allocate(EPOCH, Kind::Snapshot, "e296-a1")?;
    fs::write(s.begin(id)?.join("snapshot"), b"verified input")?;
    s.close(id)?;
    for gate in [
        Gate::Drained,
        Gate::NoStagedUsers,
        Gate::SafeForScratch,
        Gate::RestartQualified,
    ] {
        s.prove(id, gate, &sha(b"cursor"))?;
    }
    let mut e = f.db.epoch(EPOCH)?;
    e.phase = state::Phase::Repair;
    e.imported = false;
    e.inventory = "missing".into();
    e.attempt = 1;
    e.artifacts.push(id);
    f.db.save(&mut e, "pre-dispatch repair")?;
    let plan = planner::replan(&f.db, &Limits::default())?;
    let l = Limits::default();
    let ticket = json!({"class":"replay","created":now(),"attempt":1});
    f.db.conn.execute(
        "INSERT INTO tickets VALUES('t',?,'incident',?,NULL)",
        params![EPOCH, ticket.to_string()],
    )?;
    assert!(offer(&s, &f.db, &s.load(id)?, &plan, &l)?.is_none());
    f.db.conn.execute(
        "UPDATE tickets SET request=json_set(request,'$.created',?)",
        [now() - 10801],
    )?;
    // The same expired ticket is protected from both ordinary parking and
    // pressure offers as soon as persistent repair is enabled, even if the
    // first investigation has yet to run.
    state::put(&f.db.conn, "lane-agent-generation", &f.db.generation)?;
    assert!(offer(&s, &f.db, &s.load(id)?, &plan, &l)?.is_none());
    state::put(&f.db.conn, "lane-agent-generation", &0)?;
    let candidate = offer(&s, &f.db, &s.load(id)?, &plan, &l)?.unwrap();
    assert!(candidate.next_use_in_secs > 10800);
    let set = s.park_for_controller(
        id,
        sha(b"cursor"),
        crate::storage::tests::reserve(),
        &f.backend,
    )?;
    let scope = f.release.scope()?;
    assert!(s.resume_bytes(&e, &scope)?.is_none());
    s.check_return(id, &scope)?;
    let mut foreign = scope.clone();
    foreign.node = "foreign".into();
    assert!(s.check_return(id, &foreign).is_err());
    e.phase = state::Phase::Warmup;
    f.db.save(&mut e, "approved repair")?;
    assert_eq!(s.resume_bytes(&e, &scope)?, Some((id, 14)));
    assert_eq!(refill_rank(&e, &s.sweep()?), Refill::Restore);
    let root = s.restore(id, set, crate::storage::tests::reserve(), &f.backend)?;
    assert!(!warmup_ready(&e, &s.sweep()?)?);
    assert!(resuming(
        &s,
        s.sweep()?.iter().find(|r| r.id == id).unwrap()
    )?);
    s.accept_restore(
        id,
        set,
        &format!("controller-{set}"),
        &sha(b"installed"),
        &f.backend,
    )?;
    release_cleared(&s, &s.sweep()?)?;
    assert!(warmup_ready(&e, &s.sweep()?)?);
    assert_eq!(refill_rank(&e, &s.sweep()?), Refill::Returned);
    assert_eq!(fs::read(root.join("snapshot"))?, b"verified input");
    state::put(
        &f.db.conn,
        "status_failures",
        &BTreeMap::from([(EPOCH, "unresolved")]),
    )?;
    assert_eq!(policy::intent(&f.db, &e, now())?, policy::Intent::Offload);
    assert!(offer(&s, &f.db, &s.load(id)?, &plan, &l)?.is_some());
    state::put(
        &f.db.conn,
        "status_failures",
        &BTreeMap::<u64, String>::new(),
    )?;
    assert_eq!(policy::intent(&f.db, &e, now())?, policy::Intent::Dispatch);
    s.pin(id, "replay-296-1")?;
    assert!(offer(&s, &f.db, &s.load(id)?, &plan, &l)?.is_none());
    Ok(())
}
