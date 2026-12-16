//! Physical custody of historical outputs is separate from replay admission.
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
const PIN: &str = "legacy-recovery";
const SCHEMA: &str = "generation-supervisor-held-jets-v1";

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
    fn groups(&self, db: &State) -> Result<BTreeMap<u64, Group<'_>>> {
        check_hash(&self.cut)?;
        ensure!(
            self.schema == SCHEMA
                && self.campaign == db.config.id
                && !self.files.is_empty()
                && state::get::<String>(&db.conn, "import")?.as_ref() == Some(&self.cut),
            "foreign or empty held JET plan"
        );
        let mut groups: BTreeMap<u64, Group<'_>> = BTreeMap::new();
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
            ensure!(
                p.is_absolute()
                    && !p.starts_with(&db.dir)
                    && !p.starts_with(&db.config.root)
                    && !text.chars().any(char::is_control)
                    && text[1..]
                        .split('/')
                        .all(|part| !matches!(part, "" | "." | ".."))
                    && leaf.ends_with(".jet")
                    && leaf.len() <= 220
                    && (leaf == format!("epoch-{n}.jet")
                        || leaf.starts_with(&format!("epoch-{n}-"))
                        || leaf == "source.jet")
                    && t.device == dev
                    && t.inode != 0
                    && t.bytes > 0
                    && t.allocated > 0
                    && matches!(t.mode, 0o400 | 0o440 | 0o444 | 0o600 | 0o640 | 0o644)
                    && (t.uid == 0 || t.uid == unsafe { libc::geteuid() })
                    && paths.insert(p)
                    && inodes.insert((t.device, t.inode)),
                "invalid or duplicate held JET at index {i}"
            );
            groups
                .entry(n)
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
        "held JET directory replaced"
    );
    let manifest = local::held_jet_metadata(&dir)?;
    for item in &manifest.0[1..] {
        let source = files.get(&item.path).context("unplanned JET")?;
        ensure!(
            item.matches_held_jet(&source.stamp),
            "held JET identity changed"
        );
    }
    ensure!(
        !complete || manifest.0.len() == files.len() + 1,
        "incomplete JET relocation"
    );
    if a.phase == Retained {
        ensure!(
            a.manifest == manifest,
            "held JET changed after confirmation"
        );
    }
    dir.sync_all()?;
    s.verify_dir(a)?;
    Ok(manifest)
}

/// An exclusive controller operation. Reusing a plan resumes the same
/// reservation. A different plan cannot adopt a partially moved directory.
pub fn import_held_jets(
    db: &State,
    plan: &Bound,
    step: JetImportStep,
    sudo_read: bool,
) -> Result<Value> {
    let body: Plan = serde_json::from_slice(&plan.read()?)?;
    let groups = body.groups(db)?;
    let store = manage::managed_store(db)?;
    let creator = format!("{PREFIX}{}", plan.sha256);
    let rows = explain(&db.conn, &db.config.node)?;
    // No reservation until every epoch has passed the owner and conflict checks.
    let mut reservations = BTreeMap::new();
    for &n in groups.keys() {
        idle(db, n, sudo_read)?;
        let mut existing = rows.iter().filter(|r| r.epoch == n);
        match (existing.next(), existing.next()) {
            (None, None) if step == JetImportStep::Prepare => (),
            (Some(r), None) if r.kind == Kind::Archive && r.creator == creator => {
                reservations.insert(n, r.id);
            }
            _ => bail!("missing or conflicting JET reservation for epoch {n}"),
        }
    }
    let mut work = Vec::new();
    for (&n, files) in &groups {
        let id = match reservations.get(&n) {
            Some(id) => *id,
            None => store.allocate_epoch(n, Kind::Archive, &creator)?,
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
                local::held_jet_metadata(&dir)?.0.len() == 1,
                "unbound directory not empty"
            );
            a.dir = Some(local::identity(&dir)?);
            store.verify_dir(&a)?;
            a.consumers.insert(PIN.into());
            store.save(
                &mut a,
                Writing,
                "held JET import intent",
                &serde_json::to_string(files)?,
            )?;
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
        let mapping = json!({"epoch":n,"artifact":a.id,"directory":path,"identity":a.dir,"files":files,
            "plan_sha256":plan.sha256,"content_verified":false});
        if step == JetImportStep::Confirm && a.phase == Writing {
            a.manifest = inspect(&store, &a, files, true)?;
            let digest = a.manifest.digest()?;
            store.save_with(
                &mut a,
                Retained,
                "held JET import confirmed",
                &digest,
                |tx| {
                    let evidence = state::evidence(tx, n, "held_jet_import", &mapping)?;
                    state::event(
                        tx,
                        Some(n),
                        "held_jet_import",
                        &json!({"evidence":evidence,"metadata_sha256":digest}),
                    )
                },
            )?;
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
        assert!(p.groups(&f.db).is_err());
        let mut p: Plan = serde_json::from_slice(&f.plan.read()?)?;
        p.files[1].epoch = 230;
        assert!(p.groups(&f.db).is_err());
        p.files[1].epoch = 229;
        p.campaign = Uuid::new_v4();
        assert!(p.groups(&f.db).is_err());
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
}
