//! Physical custody of historical files is separate from replay admission.
//! The operator moves the exact reviewed inodes between prepare and confirm.
//! Neither step can invoke an external mover or grant it elevated privileges.
use super::*;
use crate::{
    legacy_exit,
    r2::Bound,
    state::{self, State},
};
use serde_json::{Value, json};
use std::os::unix::fs::MetadataExt;

pub(super) const PREFIX: &str = "held-jets-";
pub(super) const INPUT_PREFIX: &str = "held-inputs-";
mod retirement;
mod shrink;
pub use shrink::compact_held;
pub(super) const PIN: &str = "legacy-recovery";
const SCHEMA: &str = "generation-supervisor-held-jets-v1";
const INPUT_SCHEMA: &str = "generation-supervisor-held-inputs-v1";

#[derive(Clone, Copy, PartialEq, Eq)]
pub(super) enum Scope {
    Jets,
    Inputs,
}

impl Scope {
    pub(super) fn kind(self, name: &str, n: u64) -> Option<Kind> {
        if self == Self::Jets {
            return (name.ends_with(".jet")
                && (name == format!("epoch-{n}.jet")
                    || name.starts_with(&format!("epoch-{n}-"))
                    || name == "source.jet"))
                .then_some(Kind::Archive);
        }
        if name == format!("{n}.index")
            || name == format!("slot-{n}.index")
            || n.checked_sub(1)
                .is_some_and(|prev| name == format!("slot-{prev}.index"))
        {
            return Some(Kind::Ledger);
        }
        if let Some(index) = name.strip_prefix(&format!("epoch-{n}-")) {
            let (cid, field) = index.split_once("-mainnet-")?;
            return (cid.starts_with("bafy")
                && cid.len() > 4
                && cid
                    .bytes()
                    .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit())
                && matches!(field, "slot-to-cid.index" | "cid-to-offset-and-size.index"))
            .then_some(Kind::Ledger);
        }
        let (slot, id) = name
            .strip_prefix("snapshot-")?
            .strip_suffix(".tar.zst")?
            .split_once('-')?;
        let slot = slot.parse::<u64>().ok()?;
        let start = n.checked_mul(crate::planner::SLOTS)?;
        // Root bootstrap snapshots can immediately precede the first slot.
        (slot >= start.saturating_sub(1024)
            && slot / crate::planner::SLOTS <= n
            && (32..=44).contains(&id.len())
            && id
                .bytes()
                .all(|c| c.is_ascii_alphanumeric() && !b"0OIl".contains(&c)))
        .then_some(Kind::Snapshot)
    }
    fn prefix(self) -> &'static str {
        match self {
            Self::Jets => PREFIX,
            Self::Inputs => INPUT_PREFIX,
        }
    }
    fn labels(self) -> (&'static str, &'static str, &'static str) {
        match self {
            Self::Jets => (
                "held JET import intent",
                "held JET import confirmed",
                "held_jet_import",
            ),
            Self::Inputs => (
                "held input import intent",
                "held input import confirmed",
                "held_input_import",
            ),
        }
    }
}

#[derive(Clone, Copy, Debug, clap::ValueEnum, PartialEq, Eq)]
pub enum JetImportStep {
    Prepare,
    Confirm,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    campaign: Uuid,
    cut: String,
    files: Vec<Source>,
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Source {
    epoch: u64,
    original: PathBuf,
    stamp: Stamp,
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Stamp {
    pub device: u64,
    pub inode: u64,
    pub bytes: u64,
    pub allocated: u64,
    pub uid: u32,
    pub gid: u32,
    pub mode: u32,
    pub modified: (i64, i64),
    pub changed: (i64, i64),
}

type Group<'a> = BTreeMap<String, &'a Source>;

impl Plan {
    fn groups(&self, db: &State, scope: Scope) -> Result<BTreeMap<(u64, Kind), Group<'_>>> {
        check_hash(&self.cut)?;
        ensure!(
            self.schema
                == match scope {
                    Scope::Jets => SCHEMA,
                    Scope::Inputs => INPUT_SCHEMA,
                }
                && self.campaign == db.config.id
                && !self.files.is_empty()
                && state::get::<String>(&db.conn, "import")?.as_ref() == Some(&self.cut),
            "foreign or empty recovery plan"
        );
        let mut groups: BTreeMap<(u64, Kind), Group<'_>> = BTreeMap::new();
        let mut paths = BTreeSet::new();
        let mut inodes = BTreeSet::new();
        let dev = db.config.root.metadata()?.dev();
        for (i, s) in self.files.iter().enumerate() {
            let p = &s.original;
            let text = p.to_str().context("invalid source")?;
            let leaf = p
                .file_name()
                .and_then(|v| v.to_str())
                .context("missing filename")?;
            let n = s.epoch;
            let t = &s.stamp;
            let kind = scope
                .kind(leaf, n)
                .with_context(|| format!("invalid recovery filename at index {i}"))?;
            ensure!(
                p.is_absolute()
                    && !p.starts_with(&db.dir)
                    && !p.starts_with(&db.config.root)
                    && !text.chars().any(char::is_control)
                    && text[1..]
                        .split('/')
                        .all(|part| !matches!(part, "" | "." | ".."))
                    && leaf.len() <= 220
                    && t.device == dev
                    && t.inode != 0
                    && t.bytes > 0
                    && t.allocated > 0
                    && matches!(t.mode, 0o400 | 0o440 | 0o444 | 0o600 | 0o640 | 0o644)
                    && (t.uid == 0 || t.uid == unsafe { libc::geteuid() })
                    && paths.insert(p)
                    && inodes.insert((t.device, t.inode)),
                "invalid or duplicate recovery file at index {i}"
            );
            groups
                .entry((n, kind))
                .or_default()
                .insert(format!("{i:06}-{leaf}"), s);
        }
        Ok(groups)
    }
}

fn idle(db: &State, n: u64, sudo_read: bool) -> Result<()> {
    let e = db.epoch(n)?;
    ensure!(
        e.epoch == n
            && e.held
            && e.imported
            && e.operation.is_none()
            && e.artifacts.is_empty()
            && e.landed.is_none()
            && matches!(e.inventory.as_str(), "missing" | "archive-only")
            && !state::status_pending(&db.conn, n)?
            && !db.conn.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND result IS NULL)
             OR EXISTS(SELECT 1 FROM tickets WHERE epoch=?1 AND result IS NULL)
             OR EXISTS(SELECT 1 FROM landings WHERE epoch=?1)",
                [n],
                |r| r.get(0)
            )?,
        "epoch {n} is not an idle, held import"
    );
    match (e.phase, &e.owner) {
        (state::Phase::Attention, None) => (),
        (state::Phase::External, Some(o)) if !o.matched && !o.remote => {
            legacy_exit::sample_closed(db, &e, sudo_read)?;
            ensure!(
                legacy_exit::idle_claim(db, &e),
                "legacy owner not confirmed idle for {n}"
            );
        }
        _ => bail!("unresolved owner for {n}"),
    }
    Ok(())
}

fn inspect(s: &Store<'_>, a: &Artifact, files: &Group<'_>, complete: bool) -> Result<Manifest> {
    s.verify_dir(a)?;
    let dir = local::private_root(&s.disk_path(a))?;
    ensure!(
        Some(local::identity(&dir)?) == a.dir,
        "recovery directory replaced"
    );
    let manifest = local::recovery_metadata(&dir)?;
    for item in &manifest.0[1..] {
        let source = files.get(&item.path).context("unplanned recovery file")?;
        ensure!(
            item.matches_recovery_file(&source.stamp),
            "recovery file identity changed"
        );
    }
    if complete && manifest.0.len() != files.len() + 1 {
        ensure!(
            a.phase == Retained && s.original_manifest(a)?.0.len() == files.len() + 1,
            "incomplete recovery relocation"
        );
        s.confirmed_import(a)?;
    }
    if a.phase == Retained {
        ensure!(
            a.manifest == manifest,
            "recovery file changed after confirmation"
        );
    }
    dir.sync_all()?;
    s.verify_dir(a)?;
    Ok(manifest)
}

impl Store<'_> {
    /// Re-open an exact, single-member recovery import without transferring
    /// the recovery pin. Metadata alone never verifies the archive contents.
    pub(crate) fn held_archive(
        &self,
        epoch: u64,
        id: Uuid,
        digest: &str,
        member: &str,
    ) -> Result<PathBuf> {
        let a = self.load(id)?;
        ensure!(
            a.epoch == epoch
                && a.kind == Kind::Archive
                && a.phase == Retained
                && a.released.is_empty()
                && a.manifest.0.len() == 2
                && a.manifest.0[1].path == member
                && !self.compaction_pending(&a)?
                && self.confirmed_import(&a)? == digest,
            "expected an intact, confirmed single-archive import"
        );
        let (parent, name) = self.location(&a)?;
        local::recovery_remainder(&parent, &name, &a.manifest, false)?;
        Ok(self.disk_path(&a).join(member))
    }
}

/// An exclusive controller operation. Reusing a plan resumes the same
/// reservation. A different plan cannot adopt a partially moved directory.
pub fn import_held_jets(
    db: &State,
    plan: &Bound,
    step: JetImportStep,
    sudo_read: bool,
) -> Result<Value> {
    import(db, plan, step, sudo_read, Scope::Jets)
}

pub fn import_held_inputs(
    db: &State,
    plan: &Bound,
    step: JetImportStep,
    sudo_read: bool,
) -> Result<Value> {
    import(db, plan, step, sudo_read, Scope::Inputs)
}

fn import(
    db: &State,
    plan: &Bound,
    step: JetImportStep,
    sudo_read: bool,
    scope: Scope,
) -> Result<Value> {
    let body: Plan = serde_json::from_slice(&plan.read()?)?;
    let groups = body.groups(db, scope)?;
    let store = manage::managed_store(db)?;
    let creator = format!("{}{}", scope.prefix(), plan.sha256);
    let (intent, confirmation, event) = scope.labels();
    let rows = explain(&db.conn, &db.config.node)?;
    let mut reservations = BTreeMap::new();
    // Inputs and archives may coexist, but only a sealed, independently
    // pinned sibling may belong to another plan. Never attach a live lane.
    for n in groups.keys().map(|k| k.0).collect::<BTreeSet<_>>() {
        idle(db, n, sudo_read)?;
        for row in rows.iter().filter(|r| r.epoch == n) {
            let key = (n, row.kind);
            if row.creator == creator && groups.contains_key(&key) {
                ensure!(
                    reservations.insert(key, row.id).is_none(),
                    "duplicate recovery reservation"
                );
                continue;
            }
            let sibling = match scope {
                Scope::Inputs => row.kind == Kind::Archive && row.creator.starts_with(PREFIX),
                Scope::Jets => {
                    matches!(row.kind, Kind::Snapshot | Kind::Ledger)
                        && row.creator.starts_with(INPUT_PREFIX)
                }
            };
            let a = store.load(row.id)?;
            ensure!(
                sibling
                    && a.phase == Retained
                    && a.epoch_dir.is_some()
                    && a.consumers == [PIN.to_owned()].into()
                    && a.proofs.is_empty()
                    && a.set.is_none()
                    && a.lane.is_none(),
                "conflicting recovery reservation for epoch {n}"
            );
            store.verify_dir(&a)?;
            ensure!(
                local::recovery_metadata(&local::private_root(&store.disk_path(&a))?)?
                    == a.manifest,
                "changed recovery sibling"
            );
        }
    }
    ensure!(
        step == JetImportStep::Prepare || reservations.len() == groups.len(),
        "missing recovery reservation"
    );
    let mut work = Vec::new();
    for (&(n, kind), files) in &groups {
        let id = match reservations.get(&(n, kind)) {
            Some(id) => *id,
            None => store.allocate_epoch(n, kind, &creator)?,
        };
        let mut a = store.load(id)?;
        if a.phase == Allocated && step == JetImportStep::Prepare {
            let (parent, name) = store.location(&a)?;
            let dir = if local::present(&parent, &name)? {
                // Crash between mkdir and recording the new directory.
                local::private_root(&store.disk_path(&a))?
            } else {
                local::mkdir(&parent, &name)?
            };
            ensure!(
                local::recovery_metadata(&dir)?.0.len() == 1,
                "unbound directory not empty"
            );
            a.dir = Some(local::identity(&dir)?);
            store.verify_dir(&a)?;
            a.consumers.insert(PIN.into());
            store.save(&mut a, Writing, intent, &serde_json::to_string(files)?)?;
        }
        ensure!(
            matches!(a.phase, Writing | Retained)
                && a.consumers == [PIN.to_owned()].into()
                && a.epoch_dir.is_some()
                && a.lane.is_none()
                && a.set.is_none()
                && a.proofs.is_empty(),
            "changed recovery reservation"
        );
        let ready = a.phase == Retained || step == JetImportStep::Confirm;
        inspect(&store, &a, files, ready)?;
        work.push((a, files));
    }
    let mut results = Vec::new();
    for (mut a, files) in work {
        let n = a.epoch;
        let path = store.disk_path(&a);
        let mut mapping = json!({"epoch":n,"artifact":a.id,"directory":path,"identity":a.dir,"files":files,
            "plan_sha256":plan.sha256,"content_verified":false});
        if a.phase == Retained && a.manifest.0.len() != files.len() + 1 {
            let present: BTreeSet<_> = a.manifest.0.iter().map(|item| item.path.as_str()).collect();
            mapping["files"]
                .as_object_mut()
                .context("missing import members")?
                .retain(|name, _| present.contains(name.as_str()));
            mapping["compacted"] = json!(true);
        }
        if step == JetImportStep::Confirm && a.phase == Writing {
            a.manifest = inspect(&store, &a, files, true)?;
            let digest = a.manifest.digest()?;
            store.save_with(&mut a, Retained, confirmation, &digest, |tx| {
                let evidence = state::evidence(tx, n, event, &mapping)?;
                state::event(
                    tx,
                    Some(n),
                    event,
                    &json!({"evidence":evidence,"metadata_sha256":digest}),
                )
            })?;
        }
        results.push(json!({"mapping":mapping,"phase":a.phase}));
    }
    Ok(json!({"campaign":body.campaign,"cut":body.cut,"artifacts":results}))
}

#[cfg(test)]
mod tests {
    use super::*;
    use JetImportStep::*;
    use std::{
        fs,
        os::unix::fs::{PermissionsExt, symlink},
    };
    use tempfile::TempDir;

    struct Fixture {
        dir: TempDir,
        db: State,
        plan: Bound,
        sources: Vec<PathBuf>,
    }
    impl Fixture {
        fn new() -> Result<Self> {
            let dir = tempfile::tempdir()?;
            let p = dir.path();
            let db = State::open(
                &p.join("state"),
                Some(state::Campaign::new(
                    "test".into(),
                    229,
                    230,
                    p.join("artifacts"),
                )?),
                true,
            )?;
            let cut = sha(b"legacy");
            state::put(&db.conn, "import", &cut)?;
            let mut e = db.epoch(229)?;
            e.held = true;
            e.imported = true;
            e.phase = state::Phase::Attention;
            e.inventory = "missing".to_owned();
            db.save(&mut e, "test")?;
            let mut files = Vec::new();
            let mut sources = Vec::new();
            for i in 0..2 {
                let parent = p.join(format!("source{i}"));
                fs::create_dir(&parent)?;
                let original = parent.join("epoch-229.jet");
                fs::write(&original, [i as u8; 8000])?;
                fs::set_permissions(&original, fs::Permissions::from_mode(0o400))?;
                let m = original.metadata()?;
                files.push(json!({"epoch":229,"original":original,"stamp":{
                    "device":m.dev(),"inode":m.ino(),"bytes":m.len(),"allocated":m.blocks()*512,
                    "uid":m.uid(),"gid":m.gid(),"mode":m.mode()&0o777,
                    "modified":[m.mtime(),m.mtime_nsec()],"changed":[m.ctime(),m.ctime_nsec()]}}));
                sources.push(original);
            }
            let bytes = serde_json::to_vec(
                &json!({"schema":SCHEMA,"campaign":db.config.id,"cut":cut,"files":files}),
            )?;
            let plan = Bound {
                path: p.join("plan.json"),
                sha256: sha(&bytes),
            };
            state::publish(&plan.path, &bytes)?;
            Ok(Self {
                dir,
                db,
                plan,
                sources,
            })
        }
        fn run(&self, step: JetImportStep) -> Result<Value> {
            import_held_jets(&self.db, &self.plan, step, false)
        }
        fn destinations(&self) -> Result<Vec<PathBuf>> {
            let info = self.run(Prepare)?;
            let m = &info["artifacts"][0]["mapping"];
            let base = Path::new(m["directory"].as_str().unwrap());
            Ok(m["files"]
                .as_object()
                .unwrap()
                .keys()
                .map(|k| base.join(k))
                .collect())
        }
    }

    #[test]
    fn staged_input_needs_original_single_link_and_confirmed_recovery_pin() -> Result<()> {
        let mut f = Fixture::new()?;
        let mut plan: Value = serde_json::from_slice(&f.plan.read()?)?;
        plan["files"].as_array_mut().unwrap().truncate(1);
        let bytes = serde_json::to_vec(&plan)?;
        f.plan.path = f.dir.path().join("single.json");
        f.plan.sha256 = sha(&bytes);
        state::publish(&f.plan.path, &bytes)?;
        let dest = f.destinations()?.remove(0);
        fs::rename(&f.sources[0], &dest)?;
        let receipt = f.run(Confirm)?;
        let mapping = &receipt["artifacts"][0]["mapping"];
        let id = serde_json::from_value(mapping["artifact"].clone())?;
        let digest = sha(&serde_json::to_vec(mapping)?);
        let member = "000000-epoch-229.jet";
        let s = manage::managed_store(&f.db)?;
        assert_eq!(s.held_archive(229, id, &digest, member)?, dest);
        assert!(s.held_archive(229, id, &sha(b"changed"), member).is_err());
        assert!(s.held_archive(229, id, &digest, "other").is_err());
        assert!(s.held_archive(230, id, &digest, member).is_err());
        fs::hard_link(&dest, f.dir.path().join("alias"))?;
        assert!(s.held_archive(229, id, &digest, member).is_err());
        Ok(())
    }

    #[test]
    fn resumed_partial_move_is_physical_retained_and_idempotent() -> Result<()> {
        let f = Fixture::new()?;
        let before = serde_json::to_value(f.db.epoch(229)?)?;
        let dest = f.destinations()?;
        assert_eq!(dest.len(), 2);
        fs::rename(&f.sources[0], &dest[0])?;
        assert!(f.run(Confirm).is_err());
        assert_eq!(dest, f.destinations()?);
        fs::rename(&f.sources[1], &dest[1])?;
        let result = f.run(Confirm)?;
        assert_eq!(result, f.run(Confirm)?);
        assert_eq!(result, f.run(Prepare)?);
        assert_eq!(before, serde_json::to_value(f.db.epoch(229)?)?);
        assert_eq!(
            f.db.conn.query_row(
                "SELECT count(*) FROM evidence WHERE kind='held_jet_import'",
                [],
                |r| r.get::<_, u64>(0)
            )?,
            1
        );
        let store = manage::managed_store(&f.db)?;
        let rows = store.sweep()?;
        assert_eq!(rows.len(), 1);
        let a = store.load(rows[0].id)?;
        assert_eq!(a.phase, Retained);
        assert!(a.blocker(true).is_some() && a.blocker(false).is_some() && a.proofs.is_empty());
        let bytes: u64 = dest
            .iter()
            .map(|p| p.metadata().unwrap().blocks() * 512)
            .sum();
        let report = crate::accounting::scan(&f.db)?;
        assert_eq!(report.disk.unwrap().jet, bytes);
        assert!(rows[0].bytes >= bytes && !f.sources[0].exists());
        drop(store);
        fs::set_permissions(&dest[0], fs::Permissions::from_mode(0o600))?;
        assert!(f.run(Confirm).is_err());
        Ok(())
    }

    #[test]
    fn rejects_links_replacements_unplanned_files_and_swapped_directories() -> Result<()> {
        let f = Fixture::new()?;
        let dest = f.destinations()?;
        fs::rename(&f.sources[0], &dest[0])?;
        symlink(&f.sources[1], &dest[1])?;
        assert!(f.run(Confirm).is_err());
        fs::remove_file(&dest[1])?;
        fs::hard_link(&f.sources[1], &dest[1])?;
        assert!(f.run(Confirm).is_err());
        fs::remove_file(&dest[1])?;
        fs::copy(&f.sources[1], &dest[1])?;
        assert!(f.run(Confirm).is_err());
        fs::remove_file(&dest[1])?;
        fs::rename(&f.sources[1], &dest[1])?;
        let dir = dest[0].parent().unwrap();
        fs::write(dir.join("extra.jet"), "oops")?;
        assert!(f.run(Confirm).is_err());
        fs::remove_file(dir.join("extra.jet"))?;
        fs::rename(dir, f.dir.path().join("displaced"))?;
        state::private(dir)?;
        assert!(f.run(Prepare).is_err());
        assert!(f.run(Confirm).is_err());
        Ok(())
    }

    #[test]
    fn rejects_unheld_active_out_of_scope_and_duplicate_sources() -> Result<()> {
        let f = Fixture::new()?;
        let mut p: Plan = serde_json::from_slice(&f.plan.read()?)?;
        p.files[1].stamp.inode = p.files[0].stamp.inode;
        assert!(p.groups(&f.db, Scope::Jets).is_err());
        let mut p: Plan = serde_json::from_slice(&f.plan.read()?)?;
        p.files[1].epoch = 230;
        assert!(p.groups(&f.db, Scope::Jets).is_err());
        p.files[1].epoch = 229;
        p.campaign = Uuid::new_v4();
        assert!(p.groups(&f.db, Scope::Jets).is_err());
        assert!(f.run(Confirm).is_err());
        let mut e = f.db.epoch(229)?;
        e.held = false;
        f.db.save(&mut e, "test")?;
        assert!(f.run(Prepare).is_err());
        e.held = true;
        e.operation = Some(Uuid::new_v4());
        f.db.save(&mut e, "test")?;
        assert!(f.run(Prepare).is_err());
        assert!(explain(&f.db.conn, &f.db.config.node)?.is_empty());
        Ok(())
    }
    #[test]
    fn input_names_are_epoch_bound_and_separate_from_outputs() {
        let snapshot = "snapshot-98927417-528ZGQNBRBC7RWW9SXMSBrPsa8Gf2admhkyKWe3n8ZmT.tar.zst";
        assert_eq!(Scope::Inputs.kind(snapshot, 229), Some(Kind::Snapshot));
        assert_eq!(Scope::Inputs.kind(snapshot, 227), None);
        assert_eq!(Scope::Jets.kind(snapshot, 229), None);
        for name in [
            "229.index",
            "slot-228.index",
            "slot-229.index",
            "epoch-229-bafyrei-mainnet-slot-to-cid.index",
        ] {
            assert_eq!(Scope::Inputs.kind(name, 229), Some(Kind::Ledger));
            assert_eq!(Scope::Jets.kind(name, 229), None);
        }
        for name in [
            "228.index",
            "slot-230.index",
            "slot-227.index",
            "epoch-230-bafyrei-mainnet-slot-to-cid.index",
            "epoch-229.jet",
            "source.jet",
            "snapshot-1-invalid.tar.zst",
            "snapshot-98927417-a.tar.zst",
            "unknown.index",
        ] {
            assert_eq!(Scope::Inputs.kind(name, 229), None);
        }
    }

    #[test]
    fn held_inputs_resume_beside_a_jet_without_changing_the_epoch() -> Result<()> {
        let f = Fixture::new()?;
        let archive = f.destinations()?;
        for (p, d) in f.sources.iter().zip(&archive) {
            fs::rename(p, d)?;
        }
        let proof = f.run(Confirm)?;
        let before = serde_json::to_value(f.db.epoch(229)?)?;
        let mut files = vec![];

        for name in [
            "229.index",
            "snapshot-98927417-528ZGQNBRBC7RWW9SXMSBrPsa8Gf2admhkyKWe3n8ZmT.tar.zst",
        ] {
            let path = f.dir.path().join(name);
            fs::write(&path, [0; 4096])?;
            fs::set_permissions(&path, fs::Permissions::from_mode(0o400))?;
            let m = path.metadata()?;
            files.push(json!({"epoch":229,"original":path,"stamp":{
                "device":m.dev(),"inode":m.ino(),"bytes":m.len(),"allocated":m.blocks()*512,
                "uid":m.uid(),"gid":m.gid(),"mode":0o400,
                "modified":[m.mtime(),m.mtime_nsec()],"changed":[m.ctime(),m.ctime_nsec()]}}));
        }
        let body = serde_json::to_vec(
            &json!({"schema":INPUT_SCHEMA,"campaign":f.db.config.id,"cut":sha(b"legacy"),"files":files}),
        )?;
        let pin = Bound {
            path: f.dir.path().join("inputs.json"),
            sha256: sha(&body),
        };
        state::publish(&pin.path, &body)?;
        assert!(import_held_jets(&f.db, &pin, Prepare, false).is_err());
        let run = |step| import_held_inputs(&f.db, &pin, step, false);
        assert!(run(Confirm).is_err());
        let planned = run(Prepare)?;
        let rows = planned["artifacts"].as_array().unwrap();
        assert_eq!(rows.len(), 2);
        for row in rows {
            assert!(run(Confirm).is_err());
            assert_eq!(run(Prepare)?, planned);
            let a = &row["mapping"];
            let (name, file) = a["files"].as_object().unwrap().iter().next().unwrap();
            fs::rename(
                file["original"].as_str().unwrap(),
                Path::new(a["directory"].as_str().unwrap()).join(name),
            )?;
        }
        let completed = run(Confirm)?;
        assert_eq!(run(Confirm)?, completed);
        assert_eq!(f.run(Confirm)?, proof);
        assert_eq!(serde_json::to_value(f.db.epoch(229)?)?, before);
        let store = manage::managed_store(&f.db)?;
        let artifacts = store.sweep()?;
        assert_eq!(artifacts.len(), 3);
        for row in artifacts {
            let a = store.load(row.id)?;
            assert!(
                a.phase == Retained
                    && a.blocker(true).is_some()
                    && a.blocker(false).is_some()
                    && a.proofs.is_empty()
            );
        }
        let disk = crate::accounting::scan(&f.db)?.disk.unwrap();
        assert!(disk.jet > 0 && disk.ledger > 0 && disk.snapshots > 0);
        fs::set_permissions(&archive[0], fs::Permissions::from_mode(0o600))?;
        assert!(run(Confirm).is_err());
        Ok(())
    }
}
