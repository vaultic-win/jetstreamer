//! Inert synthetic qualification trees and a fake data endpoint only.
use super::*;
use crate::storage::tests::{Backend, reserve};
use std::os::unix::fs::{PermissionsExt, symlink};

const EPOCH: u64 = 296;
const JET: &[u8] = b"frozen epoch bytes";
const CID: &str = "bafyreig5pqhwelpi6f4fikdp4bzd6ezntyuviuxdpvlausdmv5mpzewade";

struct Fixture {
    _tmp: tempfile::TempDir,
    db: State,
    base: PathBuf,
    output: PathBuf,
    release: Offload,
}
fn member(path: &Path, bytes: &[u8], mode: u32) -> Result<()> {
    fs::write(path, bytes)?;
    fs::set_permissions(path, fs::Permissions::from_mode(mode))?;
    Ok(())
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
        let db = State::open(&tmp.path().join("db"), Some(campaign), true)?;
        let cut = state::evidence(&db.conn, 0, "legacy_cut", &json!({"test":"cut"}))?;
        state::put(&db.conn, "import", &cut)?;
        state::put(&db.conn, "mode", &"storage")?;
        state::put(&db.conn, "offload_paused", &false)?;
        let mut e = db.epoch(EPOCH)?;
        e.imported = true;
        e.inventory = "ready-pair".into();
        e.archive_bytes = JET.len() as u64;
        e.phase = state::Phase::ReadyPair;
        db.save(&mut e, "imported")?;
        state::evidence(
            &db.conn,
            EPOCH,
            "predecessor",
            &json!({"epoch":EPOCH,
            "state":"remote-ready","gate_evidence":[]}),
        )?;
        state::evidence(
            &db.conn,
            EPOCH,
            "inventory",
            &InventoryEntry {
                epoch: EPOCH,
                state: InventoryState::ReadyPair,
                archive_length: Some(JET.len() as u64),
                archive_etag: Some("test-tag".into()),
                archive_metadata_sha256: None,
                sidecar_sha256: Some(sha(JET)),
                native_composite_sha256: false,
            },
        )?;
        let base = tmp.path().join("private");
        let output = base.join("qualification-296-singleton-v1/output");
        state::private(&output)?;
        member(&output.join("epoch-296.jet"), JET, 0o440)?;
        member(
            &output.join("epoch-296.jet.sha256"),
            &r2::checksum_bytes(EPOCH, &sha(JET))?,
            0o440,
        )?;
        member(&output.join("genesis.tar.bz2"), b"", 0o400)?;
        let cache = output.join("compact-indexes/296");
        state::private(&cache)?;
        member(
            &cache.join(format!("epoch-296-{CID}-mainnet-slot-to-cid.index")),
            b"",
            0o600,
        )?;
        let release = Offload {
            schema: "generation-supervisor-auto-offload-v1".into(),
            node: db.config.node.clone(),
            campaign: db.config.id,
            cut,
            boot: state::boot()?,
            destination: Destination {
                bucket: r2::BUCKET.into(),
                public_origin: r2::PUBLIC_ORIGIN.into(),
                account: "a".repeat(32),
            },
            scratch_cleanup_prefix: ScratchScope::node_prefix(&db.config.node),
            valid_until: now() + 600,
            lanes: BTreeMap::new(),
        };
        release.validate(&db)?;
        Ok(Self {
            _tmp: tmp,
            db,
            base,
            output,
            release,
        })
    }
    fn store(&self) -> Result<Store<'_>> {
        let mut s = Store::open(
            &self.db.conn,
            &self.db.config.node,
            &self.db.config.root,
            self.db.generation.try_into()?,
        )?;
        s.probe = Some(|_| Ok(()));
        Ok(s)
    }
    fn scan(&self, s: &mut Store<'_>) -> Result<Vec<Uuid>> {
        let mut eligible = BTreeMap::new();
        let mut blocked = BTreeMap::new();
        if self.output.exists() {
            s.migrate_at(&self.db, &self.release, &self.base, true, false)?;
        }
        s.automatic_lanes(&self.db, &self.release, &mut eligible, &mut blocked, false)?;
        s.lane_expiry = self.release.valid_until;
        s.lanes = eligible;
        Ok(s.lanes.keys().copied().collect())
    }
}

#[test]
fn fitting_return_defers_new_fingerprints_but_still_rechecks_known_archives() -> Result<()> {
    let f = Fixture::new()?;
    let mut s = f.store()?;
    let moved = s.migrate_at(&f.db, &f.release, &f.base, true, false)?;
    assert_eq!(moved["entries"][0]["moved"], true);

    s.enroll_lanes(&f.db, &f.release, true)?;
    assert!(s.lanes.is_empty());
    assert!(explain(&f.db.conn, &f.db.config.node)?.is_empty());

    // With no return waiting, the next pass may enroll the untouched tree.
    s.enroll_lanes(&f.db, &f.release, false)?;
    assert_eq!(s.lanes.len(), 1);
    let id = *s.lanes.keys().next().unwrap();
    let archive = s.load(id)?;
    let receipt = &archive.lane.as_ref().unwrap().input.handoff.path;
    s.enroll_lanes(&f.db, &f.release, true)?;
    assert!(s.lanes.contains_key(&id));
    fs::remove_file(receipt)?;
    s.enroll_lanes(&f.db, &f.release, true)?;
    assert!(s.lanes.is_empty());
    assert_eq!(s.load(id)?.phase, Retained);
    Ok(())
}

#[test]
fn verified_archive_reopens_without_a_local_child_and_returns_by_content() -> Result<()> {
    let f = Fixture::new()?;
    let mut s = f.store()?;
    let ids = f.scan(&mut s)?;
    assert_eq!(ids.len(), 1);
    let id = ids[0];
    assert_eq!(ids, f.scan(&mut s)?);
    let original = s.load(id)?;
    assert!(original.auto_archive());
    assert!(original.blocker(false).is_some());
    assert!(original.blocker(true).is_none());
    let reg = original.lane.as_ref().unwrap();
    let output = &reg.input.directory;
    assert!(output.starts_with(f.db.config.root.join("epoch-296")));
    assert!(!f.output.exists());
    assert_eq!(reg.input.handoff.read()?, reg.receipt()?);
    assert_eq!(stable_id(&reg.receipt()?), id);
    assert!(f.db.epoch(EPOCH)?.artifacts.is_empty());
    assert!(s.sweep()?.iter().any(|row| row.id == id));
    let b = Backend::for_scope(f.release.scope()?);
    let set = s.park_for_controller(id, reg.restart.clone(), reserve(), &b)?;
    assert_eq!(s.load(id)?.phase, RemoteOnly);
    assert!(!output.exists());
    drop(s);
    let mut s = f.store()?;
    assert_eq!(ids, f.scan(&mut s)?);
    assert_eq!(&s.restore(id, set, reserve(), &b)?, output);
    let returned = s.load(id)?;
    assert!(returned.manifest.same_data(&original.manifest));
    assert_eq!(fs::read(output.join("epoch-296.jet"))?, JET);
    assert_eq!(fs::metadata(output.join("genesis.tar.bz2"))?.len(), 0);
    Ok(())
}

#[test]
fn missing_or_corrupted_custody_and_replaced_parent_do_not_reenroll() -> Result<()> {
    let f = Fixture::new()?;
    let mut s = f.store()?;
    let id = f.scan(&mut s)?[0];
    let a = s.load(id)?;
    let reg = a.lane.as_ref().unwrap();
    let receipt = &reg.input.handoff.path;
    fs::remove_file(receipt)?;
    assert!(f.scan(&mut s)?.is_empty());
    state::publish(receipt, b"unbound")?;
    assert!(f.scan(&mut s)?.is_empty());
    fs::remove_file(receipt)?;
    state::publish(receipt, &reg.receipt()?)?;
    assert_eq!(f.scan(&mut s)?, [id]);
    let parent = reg.input.directory.parent().unwrap();
    fs::rename(parent, f.base.join("old"))?;
    state::private(parent)?;
    assert!(f.scan(&mut s)?.is_empty());
    assert_eq!(explain(&f.db.conn, &f.db.config.node)?.len(), 1);
    Ok(())
}

#[test]
fn uncertain_claims_and_failed_census_do_not_start_automatic_custody() -> Result<()> {
    let f = Fixture::new()?;
    let mut s = f.store()?;
    s.probe = Some(|_| bail!("reader still open"));
    assert!(f.scan(&mut s)?.is_empty());
    s.probe = Some(|_| Ok(()));
    state::put(&f.db.conn, "pending_status_296", &true)?;
    assert!(f.scan(&mut s)?.is_empty());
    state::put(&f.db.conn, "pending_status_296", &Value::Null)?;
    let mut e = f.db.epoch(EPOCH)?;
    e.held = true;
    f.db.save(&mut e, "hold")?;
    assert!(f.scan(&mut s)?.is_empty());
    e.held = false;
    e.operation = Some(Uuid::new_v4());
    f.db.save(&mut e, "operation")?;
    assert!(f.scan(&mut s).is_err());
    e.operation = None;
    f.db.save(&mut e, "released")?;
    let id = f.scan(&mut s)?[0];
    let a = s.load(id)?;
    state::evidence(&f.db.conn, EPOCH, "pipelines", &json!({"epoch":EPOCH}))?;
    assert!(s.lane_fence(&a).is_err());
    assert!(f.scan(&mut s)?.is_empty());
    assert!(s.path(id)?.is_dir());
    Ok(())
}

#[test]
fn automatic_is_opt_in_and_rejects_unknown_or_changed_members() -> Result<()> {
    let f = Fixture::new()?;
    let mut s = f.store()?;
    let mut old = f.release.clone();
    old.schema = "generation-supervisor-offload-v1".into();
    assert!(old.validate(&f.db).is_err());
    assert!(inspect_lane(&f.db, EPOCH, Kind::Archive, &f.output).is_err());
    let cred = f.output.join("credentials.env");
    member(&cred, b"fixture", 0o600)?;
    assert!(f.scan(&mut s)?.is_empty());
    fs::remove_file(&cred)?;
    let nested = f.output.join("compact-indexes/296/receipt.json");
    member(&nested, b"{}", 0o600)?;
    assert!(f.scan(&mut s)?.is_empty());
    fs::remove_file(&nested)?;
    let linked = f.output.join("compact-indexes/296/other");
    symlink(&f.db.dir, &linked)?;
    assert!(f.scan(&mut s)?.is_empty());
    fs::remove_file(linked)?;
    let jet = f.output.join("epoch-296.jet");
    let other = f.base.join("linked.jet");
    fs::hard_link(&jet, &other)?;
    assert!(f.scan(&mut s)?.is_empty());
    fs::remove_file(other)?;
    fs::remove_file(&jet)?;
    member(&jet, &vec![0u8; JET.len()], 0o440)?;
    let report = s.migrate_at(&f.db, &f.release, &f.base, true, false)?;
    assert_eq!(report["content_verified"], false);
    assert_eq!(report["entries"][0]["moved"], true);
    let row = migration::records(&f.db.conn)?.pop().unwrap();
    let dest = row.destination(&f.db.config.root)?;
    let record = serde_json::to_value(row)?;
    assert!(record["relocated_metadata"].is_string());
    assert!(
        record["manifest"]
            .as_array()
            .unwrap()
            .iter()
            .all(|e| { e["hash"] == "" && e["parts"].as_array().unwrap().is_empty() })
    );
    s.enroll_lanes(&f.db, &f.release, false)?;
    assert!(s.lanes.is_empty());
    assert_eq!(fs::read(dest.join("epoch-296.jet"))?, vec![0u8; JET.len()]);
    assert!(explain(&f.db.conn, &f.db.config.node)?.is_empty());
    Ok(())
}

#[test]
fn discovers_only_the_complete_owned_epoch_path() -> Result<()> {
    let f = Fixture::new()?;
    let alt = f
        .base
        .join("qualification-296-rooted-v1/work/output/compact-indexes/296");
    state::private(&alt)?;
    for kind in ["slot-to-cid", "cid-to-offset-and-size"] {
        member(
            &alt.join(format!("epoch-296-{CID}-mainnet-{kind}.index")),
            b"invalid compact",
            0o600,
        )?;
    }
    let outside = f.base.join("qualification-297-singleton-v1");
    symlink(f.output.parent().unwrap(), outside)?;
    assert_eq!(discover(&f.base, EPOCH, EPOCH + 1, &[])?.len(), 2);
    let paths = discover(&f.base, EPOCH, EPOCH + 1, std::slice::from_ref(&f.output))?;
    assert_eq!(paths.len(), 1);
    assert_eq!(paths[0].path, alt);
    let mut s = f.store()?;
    assert_eq!(f.scan(&mut s)?.len(), 1);
    assert_eq!(f.scan(&mut s)?.len(), 1);
    for bad in [
        "qualification-0296",
        "qualification-301",
        "qualification-296-.hidden",
        "qualification-296-/x",
    ] {
        assert!(qualification(bad).is_none())
    }
    Ok(())
}

#[test]
fn preview_is_local_and_a_conflicting_destination_is_never_overwritten() -> Result<()> {
    let f = Fixture::new()?;
    let mut s = f.store()?;
    let check = s.migrate_at(&f.db, &f.release, &f.base, false, false)?;
    assert_eq!(check["content_verified"], false);
    let dest = PathBuf::from(check["entries"][0]["destination"].as_str().unwrap());
    assert!(!dest.exists());
    assert!(migration::records(&f.db.conn)?.is_empty());
    assert!(f.output.is_dir());
    // Merely running the controller does not rediscover the legacy tree.
    s.enroll_lanes(&f.db, &f.release, false)?;
    assert!(s.lanes.is_empty());
    state::private(&dest)?;
    member(&dest.join("unrelated"), b"retained", 0o600)?;
    let refused = s.migrate_at(&f.db, &f.release, &f.base, true, false)?;
    assert_eq!(refused["blocked"].as_array().unwrap().len(), 1);
    assert_eq!(fs::read(dest.join("unrelated"))?, b"retained");
    assert!(f.output.is_dir());
    assert!(migration::records(&f.db.conn)?.is_empty());
    Ok(())
}

#[test]
fn preview_and_apply_never_read_candidate_files() -> Result<()> {
    use std::{ffi::CString, io, os::fd::FromRawFd};
    let f = Fixture::new()?;
    let mut s = f.store()?;
    // Watch the inodes themselves so the check survives the directory rename.
    let fd = unsafe { libc::inotify_init1(libc::IN_NONBLOCK | libc::IN_CLOEXEC) };
    if fd < 0 {
        return Err(io::Error::last_os_error().into());
    }
    // SAFETY: inotify_init1 returned this fresh descriptor above.
    let mut events = unsafe { File::from_raw_fd(fd) };
    for leaf in ["epoch-296.jet", "epoch-296.jet.sha256"] {
        let name = CString::new(f.output.join(leaf).as_os_str().as_encoded_bytes())?;
        if unsafe { libc::inotify_add_watch(fd, name.as_ptr(), libc::IN_ACCESS) } < 0 {
            return Err(io::Error::last_os_error().into());
        }
    }
    let mut buf = [0u8; 1024];
    for apply in [false, true] {
        let report = s.migrate_at(&f.db, &f.release, &f.base, apply, false)?;
        assert_eq!(report["entries"][0]["moved"], apply);
        assert_eq!(
            events.read(&mut buf).unwrap_err().kind(),
            io::ErrorKind::WouldBlock
        );
    }
    s.enroll_lanes(&f.db, &f.release, false)?;
    assert_eq!(s.lanes.len(), 1);
    assert!(events.read(&mut buf)? > 0);
    Ok(())
}

#[test]
fn extra_member_during_destination_census_prevents_migration_commit() -> Result<()> {
    let f = Fixture::new()?;
    let mut s = f.store()?;
    s.probe = Some(|path| {
        if path
            .file_name()
            .is_some_and(|n| n.to_string_lossy().starts_with("legacy-"))
        {
            member(&path.join("late.file"), b"do not discard", 0o600)?;
        }
        Ok(())
    });
    let report = s.migrate_at(&f.db, &f.release, &f.base, true, false)?;
    assert_eq!(report["blocked"].as_array().unwrap().len(), 1);
    let row = migration::records(&f.db.conn)?.pop().unwrap();
    assert!(!row.complete);
    let dest = row.destination(&f.db.config.root)?;
    s.probe = Some(|_| Ok(()));
    s.enroll_lanes(&f.db, &f.release, false)?;
    assert!(s.lanes.is_empty());
    assert!(
        s.migrate_at(&f.db, &f.release, &f.base, true, false)
            .is_err()
    );
    assert_eq!(fs::read(dest.join("late.file"))?, b"do not discard");
    assert_eq!(fs::read(dest.join("epoch-296.jet"))?, JET);
    Ok(())
}

#[test]
fn pending_rename_recovery_rejects_a_second_copy_then_confirms_the_first() -> Result<()> {
    let f = Fixture::new()?;
    let mut s = f.store()?;
    s.probe = Some(|path| {
        ensure!(
            path.ends_with("output"),
            "simulate interruption after rename"
        );
        Ok(())
    });
    let interrupted = s.migrate_at(&f.db, &f.release, &f.base, true, false)?;
    assert_eq!(interrupted["blocked"].as_array().unwrap().len(), 1);
    assert!(!f.output.exists());
    let row = migration::records(&f.db.conn)?.pop().unwrap();
    assert!(!row.complete);
    let dest = row.destination(&f.db.config.root)?;
    assert_eq!(fs::read(dest.join("epoch-296.jet"))?, JET);
    s.probe = Some(|_| Ok(()));
    state::private(&f.output)?;
    assert!(
        s.migrate_at(&f.db, &f.release, &f.base, true, false)
            .is_err()
    );
    assert!(f.output.is_dir());
    fs::remove_dir(&f.output)?;
    s.migrate_at(&f.db, &f.release, &f.base, true, false)?;
    assert!(migration::records(&f.db.conn)?[0].complete);
    assert_eq!(f.scan(&mut s)?.len(), 1);
    Ok(())
}

fn synthetic_index(kind: &str, epoch: u64) -> Result<Vec<u8>> {
    let mut buf = b"compiszd".to_vec();
    let width: u64 = if kind == "slot-to-cid" { 36 } else { 9 };
    buf.extend(0u32.to_le_bytes());
    buf.extend(width.to_le_bytes());
    buf.extend(1u32.to_le_bytes());
    buf.extend([1, 4]);
    let cid =
        hex::decode("01711220dd7c0f622de8f17854286fe0723f132d9e295452e37d560a486caf58fc92c019")?;
    for field in [
        b"kind".as_slice(),
        kind.as_bytes(),
        b"network",
        b"mainnet",
        b"rootCid",
        &cid,
        b"epoch",
        &epoch.to_le_bytes(),
    ] {
        buf.push(field.len() as u8);
        buf.extend(field);
    }
    let n = (buf.len() as u32 - 12).to_le_bytes();
    buf[8..12].copy_from_slice(&n);
    buf.extend([0u8; 128]);
    Ok(buf)
}

fn nested_pair(f: &Fixture, epoch: u64) -> Result<PathBuf> {
    member(&f.output.join("receipt.json"), b"unrelated", 0o600)?;
    let path = f
        .base
        .join("qualification-296-rooted-v1/work/output/compact-indexes/296");
    state::private(&path)?;
    for kind in ["slot-to-cid", "cid-to-offset-and-size"] {
        member(
            &path.join(format!("epoch-296-{CID}-mainnet-{kind}.index")),
            &synthetic_index(kind, epoch)?,
            0o600,
        )?;
    }
    Ok(path)
}

#[test]
fn nested_compact_pair_binds_epoch_and_cid_and_preserves_other_files() -> Result<()> {
    let f = Fixture::new()?;
    let mut s = f.store()?;
    let path = nested_pair(&f, EPOCH)?;
    let success = s.migrate_at(&f.db, &f.release, &f.base, true, false)?;
    assert_eq!(success["entries"].as_array().unwrap().len(), 1);
    assert_eq!(success["entries"][0]["moved"], true);
    assert!(f.output.join("receipt.json").exists());
    assert!(!path.exists());
    s.enroll_lanes(&f.db, &f.release, false)?;
    assert_eq!(s.lanes.len(), 1);
    assert_eq!(s.load(*s.lanes.keys().next().unwrap())?.kind, Kind::Cache);
    Ok(())
}

#[test]
fn compact_header_validation_is_deferred_until_offload_enrollment() -> Result<()> {
    let f = Fixture::new()?;
    let mut s = f.store()?;
    let path = nested_pair(&f, EPOCH + 1)?;
    for apply in [false, true] {
        let report = s.migrate_at(&f.db, &f.release, &f.base, apply, false)?;
        assert_eq!(report["content_verified"], false);
        assert_eq!(report["entries"][0]["moved"], apply);
        assert_eq!(path.exists(), !apply);
    }
    s.enroll_lanes(&f.db, &f.release, false)?;
    assert!(s.lanes.is_empty());
    let blocked = state::get::<BTreeMap<Uuid, Value>>(&f.db.conn, "offload_blockers")?.unwrap();
    assert_eq!(
        blocked.values().next().unwrap()["reason"],
        "compact metadata mismatch"
    );
    let row = migration::records(&f.db.conn)?.pop().unwrap();
    let dest = row.destination(&f.db.config.root)?;
    assert_eq!(
        fs::read(dest.join(format!("epoch-296-{CID}-mainnet-slot-to-cid.index")))?,
        synthetic_index("slot-to-cid", EPOCH + 1)?
    );
    Ok(())
}

#[test]
fn discovery_can_fill_another_epoch_but_still_defers_for_a_return() -> Result<()> {
    let f = Fixture::new()?;
    let mut s = f.store()?;
    s.migrate_at(&f.db, &f.release, &f.base, true, false)?;
    let b = Backend::for_scope(f.release.scope()?);
    let id = crate::storage::tests::closed(&s, Kind::Ledger)?;
    s.parts_left.set(Some(1));
    assert!(
        s.park_for_controller(id, sha(b"qualified"), reserve(), &b)
            .unwrap_err()
            .is::<scratch::BatchComplete>()
    );
    assert_eq!(s.load(id)?.phase, Uploading);
    s.enroll_lanes(&f.db, &f.release, true)?;
    assert!(s.lanes.is_empty());
    s.enroll_lanes(&f.db, &f.release, false)?;
    assert_eq!(s.lanes.len(), 1);
    assert_eq!(s.load(*s.lanes.keys().next().unwrap())?.epoch, EPOCH);
    assert_eq!(s.load(id)?.phase, Uploading);
    assert_eq!(b.object_count(), 1);
    Ok(())
}
