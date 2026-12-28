//! Physical campaign footprint. Effects are the durable ownership records,
//! including earlier diagnostics replaced on the same ticket. Never derive
//! disposal authority or available space from an observational scan.
use crate::{
    state::{State, get, now, put},
    storage::{Kind, local},
};
use anyhow::{Result, ensure};
use rusqlite::Connection;
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, HashSet},
    fs::{self, File, Metadata},
    os::{fd::AsRawFd, unix::fs::MetadataExt},
    path::{Path, PathBuf},
    thread,
};

const KEY: &str = "disk_inventory_v1";
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Entry {
    pub kind: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub artifact_kind: Option<Kind>,
    pub epoch: Option<u64>,
    pub id: String,
    pub status: String,
    pub bytes: u64,
    pub files: u64,
    #[serde(default)]
    pub attempt: Option<u64>,
    #[serde(default)]
    pub path: PathBuf,
    #[serde(default)]
    pub parts: BTreeMap<String, u64>,
    #[serde(default)]
    pub directories: u64,
    #[serde(default)]
    pub errors: u64,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Report {
    pub started: i64,
    pub finished: i64,
    pub complete: bool,
    pub bytes: u64,
    pub entries: Vec<Entry>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub disk: Option<Disk>,
}

/// Allocated blocks on the artifact filesystem, paired with statvfs at
/// scan completion. The report itself can also cover a separate state disk.
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Disk {
    pub capacity: u64,
    pub free: u64,
    pub cache: u64,
    pub jet: u64,
    pub ledger: u64,
    pub snapshots: u64,
    pub diagnostics: u64,
    pub support: u64,
}

impl Disk {
    pub fn managed(&self) -> Option<u64> {
        let total = [
            self.cache,
            self.jet,
            self.ledger,
            self.snapshots,
            self.diagnostics,
            self.support,
        ]
        .into_iter()
        .try_fold(0u64, u64::checked_add)?;
        (self.capacity > 0 && total <= self.capacity.checked_sub(self.free)?).then_some(total)
    }

    fn summarize(entries: &[Entry], free: u64, capacity: u64) -> Option<Self> {
        let mut disk = Self {
            free,
            capacity,
            ..Default::default()
        };
        for entry in entries {
            if entry.errors != 0 {
                return None;
            }
            if matches!(entry.status.as_str(), "orphan" | "reappeared" | "unbound") {
                continue;
            }
            let jet = entry.parts.get("jet").copied().unwrap_or(0);
            disk.jet = disk.jet.checked_add(jet)?;
            let bucket = match (entry.kind.as_str(), entry.artifact_kind) {
                ("artifact", Some(Kind::Cache)) => &mut disk.cache,
                ("artifact", Some(Kind::Ledger | Kind::Archive)) => &mut disk.ledger,
                ("artifact", Some(Kind::Snapshot)) => &mut disk.snapshots,
                ("diagnostic", _) => &mut disk.diagnostics,
                _ => &mut disk.support,
            };
            *bucket = bucket.checked_add(entry.bytes.checked_sub(jet)?)?;
        }
        disk.managed()?;
        Some(disk)
    }
}
pub fn latest(c: &Connection) -> Result<Option<Report>> {
    get(c, KEY)
}

#[derive(Default)]
struct Catalog {
    // Index by the *expected* path, not just the UUID at its end. An extra
    // copy or wrong epoch path is visible as an orphan, never an alias.
    rows: BTreeMap<PathBuf, Entry>,
}
fn epoch(s: &str) -> Option<u64> {
    let n = s.strip_prefix("epoch-")?.parse().ok()?;
    (s == format!("epoch-{n}")).then_some(n)
}
impl Entry {
    fn new(path: &Path, kind: &str, epoch: Option<u64>, id: &str, status: &str) -> Self {
        Self {
            // Display only. A non-UTF8 name cannot be faithfully encoded in JSON.
            path: path.to_string_lossy().into_owned().into(),
            kind: kind.into(),
            artifact_kind: None,
            epoch,
            id: id.into(),
            status: status.into(),
            attempt: None,
            bytes: 0,
            files: 0,
            directories: 0,
            parts: BTreeMap::new(),
            errors: u64::from(path.to_str().is_none()),
        }
    }
    fn charge(&mut self, meta: &Metadata, part: &str) {
        let bytes = meta.blocks().saturating_mul(512);
        self.bytes = self.bytes.saturating_add(bytes);
        if meta.is_dir() {
            self.directories += 1;
        } else {
            self.files += 1;
        }
        if !part.is_empty() {
            if let Some(total) = self.parts.get_mut(part) {
                *total += bytes;
            } else {
                self.parts.insert(part.into(), bytes);
            }
        }
    }
}
impl Catalog {
    fn read(db: &State) -> Result<Self> {
        let mut this = Self::default();
        let c = db.conn.unchecked_transaction()?;
        {
            let mut stmt=c.prepare("SELECT id,epoch,kind,json_extract(spec,'$.attempt'),json_extract(spec,'$.plan.root'),result is null,coalesce(json_extract(result,'$.lost'),0) OR coalesce(json_extract(result,'$.error')=?1 AND json_type(result,'$.observed')='integer',0) FROM effects")?;
            let mut rows = stmt.query([crate::engine::LOST_JOB])?;
            while let Some(r) = rows.next()? {
                let id: String = r.get(0)?;
                let n: u64 = r.get(1)?;
                let attempt = r.get(3)?;
                let status = if r.get::<_, bool>(5)? {
                    "active"
                } else if r.get::<_, bool>(6)? {
                    "interrupted"
                } else {
                    "drained"
                };
                let ops = db.dir.join("ops").join(&id);
                let state = if get::<String>(&c, &format!("operation_retired:{id}"))?.is_some() {
                    "reappeared"
                } else {
                    status
                };
                let mut entry = Entry::new(&ops, "operation", Some(n), &id, state);
                entry.attempt = attempt;
                this.rows.insert(ops, entry);
                if r.get::<_, String>(2)? == "diagnostic" {
                    let root = db.dir.join("diagnostics");
                    let path = PathBuf::from(r.get::<_, String>(4)?);
                    ensure!(
                        uuid::Uuid::parse_str(&id)?.to_string() == id
                            && (path == root.join(&id)
                                || path == root.join(format!("epoch-{n}")).join(&id)),
                        "invalid diagnostic inventory binding"
                    );
                    let status =
                        if get::<serde_json::Value>(&c, &format!("diagnostic_retired:{id}"))?
                            .is_some()
                        {
                            "reappeared"
                        } else if status == "active" {
                            status
                        } else if status == "interrupted" {
                            "unconfirmed"
                        } else if get::<serde_json::Value>(
                            &c,
                            &format!("diagnostic_removing:{id}"),
                        )?
                        .is_some()
                        {
                            "removing"
                        } else if path == root.join(&id) {
                            "legacy hold"
                        } else {
                            "pending"
                        };
                    let mut e = Entry::new(&path, "diagnostic", Some(n), &id, status);
                    e.attempt = attempt;
                    this.rows.insert(path, e);
                }
            }
        }
        {
            let mut stmt=c.prepare("SELECT a.id,n.root,json_extract(a.data,'$.epoch'),json_extract(a.data,'$.phase'),json_extract(a.data,'$.epoch_dir') is not null,json_extract(a.data,'$.set.manifest'),json_extract(a.data,'$.kind') FROM storage_artifacts a JOIN storage_nodes n ON n.node=a.node WHERE json_extract(a.data,'$.lane') is null")?;
            let mut rows = stmt.query([])?;
            while let Some(r) = rows.next()? {
                let id: String = r.get(0)?;
                let mut path = PathBuf::from(r.get::<_, String>(1)?);
                let n = r.get(2)?;
                let kind = if path == db.config.root {
                    "artifact"
                } else if path == db.config.root.join(".repair") {
                    "repair"
                } else {
                    continue;
                };
                let phase: String = r.get(3)?;
                if let Some(manifest) = r.get::<_, Option<String>>(5)? {
                    #[derive(Deserialize)]
                    struct Set {
                        set: uuid::Uuid,
                        artifact: uuid::Uuid,
                        epoch: u64,
                    }
                    let set: Set = serde_json::from_str(&manifest)?;
                    ensure!(
                        set.artifact.to_string() == id && set.epoch == n,
                        "invalid restore binding"
                    );
                    let p = path.join(format!(".restore-{}", set.set));
                    this.rows.insert(
                        p.clone(),
                        Entry::new(&p, "staging", Some(n), &set.set.to_string(), &phase),
                    );
                }
                if r.get::<_, bool>(4)? {
                    path.push(format!("epoch-{n}"));
                }
                path.push(&id);
                let mut e = Entry::new(&path, kind, Some(n), &id, &phase);
                e.artifact_kind = Some(serde_json::from_value(serde_json::Value::String(
                    r.get(6)?,
                ))?);
                this.rows.insert(path, e);
            }
        }
        c.commit()?;
        Ok(this)
    }
}

#[derive(Default)]
struct Walk {
    catalog: Catalog,
    entries: Vec<Entry>,
    links: HashSet<(u64, u64)>,
}
// Intermediate directories have their own allocation too. A name that does
// not match a known layout remains charged under its own unassigned root.
#[derive(Copy, Clone)]
enum Level {
    State,
    Artifacts,
    Diagnostic,
    Agents,
    Ops,
    Attempts,
    Bucket(&'static str, u64),
    Tree,
}
impl Walk {
    fn child(&mut self, path: &Path, name: &str, level: Level) -> (Entry, Level) {
        use Level::*;
        if let Some(e) = self.catalog.rows.remove(path) {
            return (e, Tree);
        }
        let mut n = None;
        let (kind, status, next) = match level {
            State => match name {
                "diagnostics" => ("state", "retained", Diagnostic),
                "lane-agents" => ("state", "retained", Agents),
                "ops" => ("state", "retained", Ops),
                "attempts" => ("state", "retained", Attempts),
                "status" => ("status", "retained", Tree),
                "state.db"
                | "state.db-wal"
                | "state.db-shm"
                | "controller.lock"
                | "execution-binding.json" => ("state", "retained", Tree),
                s if s.starts_with("offload-auto-") => ("state", "retained", Tree),
                _ => ("unassigned", "unbound", Tree),
            },
            Artifacts if name == ".repair" => ("repair", "retained", Artifacts),
            Artifacts | Diagnostic if epoch(name).is_some() => {
                let e = epoch(name).unwrap();
                n = Some(e);
                (
                    "state",
                    "retained",
                    Bucket(
                        if matches!(level, Diagnostic) {
                            "diagnostic"
                        } else {
                            "unassigned"
                        },
                        e,
                    ),
                )
            }
            Bucket(k, e) => {
                n = Some(e);
                (k, "orphan", Tree)
            }
            Diagnostic => ("diagnostic", "orphan", Tree),
            Agents => {
                n = epoch(name);
                (
                    "agent",
                    if n.is_some() { "retained" } else { "orphan" },
                    Tree,
                )
            }
            Attempts => {
                n = name.split_once('-').and_then(|(x, _)| x.parse().ok());
                (
                    "attempt",
                    if n.is_some() { "retained" } else { "orphan" },
                    Tree,
                )
            }
            Ops if name.ends_with(".lock") => ("state", "retained", Tree),
            _ => ("unassigned", "unbound", Tree),
        };
        (Entry::new(path, kind, n, name, status), next)
    }
    fn root(&mut self, path: &Path, level: Level) -> Result<File> {
        let f = local::private_root(path)?;
        let mut e = Entry::new(path, "state", None, "root", "retained");
        e.charge(&f.metadata()?, "");
        self.walk(&f, &mut e, level, "", 0);
        self.entries.push(e);
        Ok(f)
    }
    fn walk(&mut self, dir: &File, e: &mut Entry, level: Level, part: &str, depth: usize) {
        if depth >= 128 {
            e.errors += 1;
            return;
        }
        let Ok(parent) = dir.metadata() else {
            e.errors += 1;
            return;
        };
        let Ok(iter) = fs::read_dir(format!("/proc/self/fd/{}", dir.as_raw_fd())) else {
            e.errors += 1;
            return;
        };
        for item in iter {
            let Ok(item) = item else {
                e.errors += 1;
                continue;
            };
            let raw = item.file_name();
            let name = raw.to_string_lossy();
            let Ok(meta) = item.metadata() else {
                e.errors += 1;
                continue;
            };
            if meta.dev() != parent.dev() {
                e.errors += 1;
                continue;
            }
            let mut child;
            let (entry, next) = if matches!(level, Level::Tree) {
                (&mut *e, level)
            } else {
                let p = e.path.join(&raw);
                let (x, l) = self.child(&p, &name, level);
                child = x;
                (&mut child, l)
            };
            let sub =
                if part.is_empty() && matches!(level, Level::Tree) && entry.kind == "diagnostic" {
                    match name.as_ref() {
                        "ledger" => "ledger",
                        "state" => "state",
                        s if s.starts_with("snapshot-") => "snapshot",
                        _ => "other",
                    }
                } else {
                    part
                };
            if meta.is_dir() || meta.nlink() <= 1 || self.links.insert((meta.dev(), meta.ino())) {
                // The replay writes JETs in the cache before moving them to
                // the output directory. Charge the physical file only once.
                let part = if matches!(
                    entry.artifact_kind,
                    Some(Kind::Cache | Kind::Archive | Kind::Ledger)
                ) && meta.is_file()
                    && name.ends_with(".jet")
                {
                    "jet"
                } else {
                    sub
                };
                entry.charge(&meta, part);
            }
            if meta.is_dir() {
                match raw
                    .to_str()
                    .and_then(|s| local::open_dir(dir, s).ok())
                    .filter(|d| {
                        d.metadata()
                            .is_ok_and(|m| (m.dev(), m.ino()) == (meta.dev(), meta.ino()))
                    }) {
                    Some(fd) => self.walk(&fd, entry, next, sub, depth + 1),
                    None => entry.errors += 1,
                }
            }
            if !matches!(level, Level::Tree) {
                self.entries.push(std::mem::take(entry));
            }
        }
    }
}
pub fn scan(db: &State) -> Result<Report> {
    let started = now();
    let mut walk = Walk {
        catalog: Catalog::read(db)?,
        ..Default::default()
    };
    let state = walk.root(&db.dir, Level::State)?;
    let first_artifact = walk.entries.len();
    let artifacts = walk.root(&db.config.root, Level::Artifacts)?;
    let start = if state.metadata()?.dev() == artifacts.metadata()?.dev() {
        0
    } else {
        first_artifact
    };
    let mount = PathBuf::from(format!("/proc/self/fd/{}", artifacts.as_raw_fd()));
    let disk = crate::planner::disk_space(&mount)
        .ok()
        .and_then(|(free, capacity)| Disk::summarize(&walk.entries[start..], free, capacity?));
    for mut x in
        walk.catalog.rows.into_values().filter(|e| {
            e.kind == "diagnostic" || (e.kind == "operation" && e.status == "reappeared")
        })
    {
        x.status = if get::<serde_json::Value>(&db.conn, &format!("{}_retired:{}", x.kind, x.id))?
            .is_some()
        {
            "retired"
        } else {
            "missing"
        }
        .into();
        walk.entries.push(x);
    }
    walk.entries.sort_by(|a, b| a.path.cmp(&b.path));
    Ok(Report {
        started,
        finished: now(),
        complete: walk.entries.iter().all(|e| e.errors == 0),
        bytes: walk.entries.iter().map(|e| e.bytes).sum(),
        entries: walk.entries,
        disk,
    })
}
#[derive(Default)]
pub(crate) struct Monitor {
    task: Option<thread::JoinHandle<Result<Report>>>,
    next: i64,
}
impl Monitor {
    pub(crate) fn tick(&mut self, db: &State) -> Result<bool> {
        let completed = self.task.as_ref().is_some_and(|t| t.is_finished());
        if completed {
            let r = self
                .task
                .take()
                .unwrap()
                .join()
                .map_err(|_| anyhow::anyhow!("inventory worker failed"))??;
            db.transaction(|c| put(c, KEY, &r))?;
        }
        if self.task.is_none() && now() >= self.next {
            self.next = now() + 300;
            let dir = db.dir.clone();
            self.task = Some(thread::Builder::new().name("allocation".into()).spawn(
                move || {
                    // Linux nice values are per thread.
                    unsafe {
                        libc::nice(19);
                    }
                    scan(&State::open(&dir, None, false)?)
                },
            )?);
        }
        Ok(completed)
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    use crate::state::{Campaign, private};
    use uuid::Uuid;
    #[test]
    fn disk_charges_live_jet_blocks_once_across_cache_and_ledger() -> Result<()> {
        use crate::storage::Store;
        let t = tempfile::tempdir()?;
        let root = t.path().join("artifacts");
        let db = State::open(
            &t.path().join("state"),
            Some(Campaign::new("test".into(), 274, 275, root.clone())?),
            true,
        )?;
        let store = Store::open(&db.conn, "test", &root, db.generation as u64)?;
        let begin = |kind| store.begin(store.allocate_epoch(274, kind, "test")?);
        let cache = begin(Kind::Cache)?;
        let output = begin(Kind::Archive)?;
        let snap = begin(Kind::Snapshot)?;
        let sub = cache.join("work/run/archives");
        private(&sub)?;
        let jet = sub.join("epoch-274.jet");
        fs::write(&jet, [2; 8192])?;
        File::options().write(true).open(&jet)?.set_len(1 << 30)?;
        let allocated = fs::metadata(&jet)?.blocks() * 512;
        assert!(allocated > 0 && allocated < 1 << 30);
        fs::write(cache.join("bank"), [4; 4096])?;
        fs::write(output.join("index"), [6; 4096])?;
        fs::write(snap.join("snapshot"), [8; 8192])?;
        fs::write(root.join("unknown.jet"), [9; 4096])?;
        let dest = output.join("epoch-274.jet");
        for stage in 0..3 {
            if stage == 1 {
                fs::hard_link(&jet, &dest)?;
            }
            if stage == 2 {
                fs::remove_file(&jet)?;
            }
            let report = scan(&db)?;
            let disk = report.disk.as_ref().unwrap();
            assert_eq!(disk.jet, allocated);
            assert!(disk.cache >= 4096 && disk.ledger >= 4096 && disk.snapshots >= 8192);
            assert_eq!(
                disk.managed().unwrap() + fs::metadata(root.join("unknown.jet"))?.blocks() * 512,
                report.bytes
            );
            let mut legacy = serde_json::to_value(&report)?;
            legacy.as_object_mut().unwrap().remove("disk");
            assert!(serde_json::from_value::<Report>(legacy)?.disk.is_none());
        }
        Ok(())
    }

    #[test]
    fn unusable_disk_counts_never_wrap_or_invent_ownership() {
        let mut entry = Entry {
            kind: "diagnostic".into(),
            bytes: 80,
            ..Default::default()
        };
        let check = |e: &Entry| Disk::summarize(std::slice::from_ref(e), 20, 100);
        assert_eq!(check(&entry).unwrap().diagnostics, 80);
        entry.bytes = 81;
        assert!(check(&entry).is_none());
        entry.status = "orphan".into();
        assert_eq!(check(&entry).unwrap().managed(), Some(0));
        entry.errors = 1;
        assert!(check(&entry).is_none());
        assert!(
            Disk {
                capacity: u64::MAX,
                jet: u64::MAX,
                cache: 1,
                ..Default::default()
            }
            .managed()
            .is_none()
        );
    }

    #[test]
    fn invalid_names_never_prevent_saving_a_partial_report() -> Result<()> {
        use std::os::unix::ffi::OsStrExt;
        let t = tempfile::tempdir()?;
        let state = t.path().join("state");
        let root = t.path().join("artifacts");
        let db = State::open(
            &state,
            Some(Campaign::new("test".into(), 274, 275, root.clone())?),
            true,
        )?;
        private(&root)?;
        fs::write(
            root.join(std::ffi::OsStr::from_bytes(b"invalid-\xff")),
            [1; 8192],
        )?;
        let r = scan(&db)?;
        assert!(!r.complete);
        assert!(r.entries.iter().any(|x| x.errors > 0 && x.bytes >= 8192));
        db.transaction(|c| put(c, KEY, &r))?;
        assert!(!latest(&db.conn)?.unwrap().complete);
        Ok(())
    }
    #[test]
    fn a_lost_guardian_is_interrupted_even_without_a_lost_flag() -> Result<()> {
        let t = tempfile::tempdir()?;
        let db = State::open(
            &t.path().join("state"),
            Some(Campaign::new(
                "test".into(),
                274,
                275,
                t.path().join("root"),
            )?),
            true,
        )?;
        for (id, result) in [
            (
                "lost",
                Some(serde_json::json!({"error":crate::engine::LOST_JOB,"observed":123})),
            ),
            (
                "other",
                Some(serde_json::json!({"error":"bad input","observed":123})),
            ),
            ("busy", None),
        ] {
            db.conn.execute(
                "INSERT INTO effects VALUES (?,274,1,1,'warmup','{}',?)",
                rusqlite::params![id, result.map(|r| r.to_string())],
            )?;
        }
        let current = Catalog::read(&db)?;
        for (id, expected) in [
            ("lost", "interrupted"),
            ("other", "drained"),
            ("busy", "active"),
        ] {
            assert_eq!(current.rows[&db.dir.join("ops").join(id)].status, expected);
        }
        Ok(())
    }

    #[test]
    fn counts_all_runs_orphans_and_private_hidden_allocations_across_restarts() -> Result<()> {
        let t = tempfile::tempdir()?;
        let state = t.path().join("foundation");
        let root = t.path().join("artifacts");
        let db = State::open(
            &state,
            Some(Campaign::new("test".into(), 274, 275, root.clone())?),
            true,
        )?;
        let past = Uuid::new_v4().to_string();
        let live = Uuid::new_v4().to_string();
        let missing = Uuid::new_v4().to_string();
        let orphan = Uuid::new_v4().to_string();
        let old = state.join("diagnostics").join(&past);
        let active = state.join("diagnostics/epoch-274").join(&live);
        for (id, path, result) in [
            (&past, old.clone(), Some("{}")),
            (&live, active.clone(), None),
            (
                &missing,
                state.join("diagnostics").join(&missing),
                Some("{\"lost\":true}"),
            ),
        ] {
            db.conn.execute(
                "INSERT INTO effects VALUES (?,274,1,1,'diagnostic',?,?)",
                rusqlite::params![
                    id,
                    serde_json::json!({"attempt":1,"plan":{"root":path}}).to_string(),
                    result
                ],
            )?;
        }
        private(&active.join("state"))?;
        private(&old)?;
        let other = state.join("diagnostics/epoch-275").join(orphan);
        private(&other)?;
        let home = state.join("lane-agents/epoch-274");
        private(&home)?;
        fs::write(old.join("snapshot-a"), [7; 8192])?;
        fs::write(active.join("state/.hidden"), [2; 8192])?;
        fs::hard_link(active.join("state/.hidden"), active.join("state/duplicate"))?;
        let outside = t.path().join("foreign");
        private(&outside)?;
        fs::write(outside.join("payload"), [8; 65536])?;
        std::os::unix::fs::symlink(&outside, home.join("untrusted"))?;
        fs::write(root.join(".unknown"), [9; 4096])?;
        let report = scan(&db)?;
        assert!(report.complete);
        assert_eq!(
            report
                .entries
                .iter()
                .filter(|e| e.kind == "diagnostic")
                .count(),
            4
        );
        let find = |p: &Path| report.entries.iter().find(|e| e.path == p).unwrap();
        assert_eq!(find(&old).status, "legacy hold");
        assert_eq!(find(&other).status, "orphan");
        assert_eq!(find(&active).status, "active");
        assert_eq!(find(&active).attempt, Some(1));
        assert_eq!(
            find(&active).parts["state"],
            (fs::metadata(active.join("state/.hidden"))?.blocks()
                + fs::metadata(active.join("state"))?.blocks())
                * 512
        );
        assert_eq!(find(&home).files, 1);
        assert_eq!(find(&root.join(".unknown")).kind, "unassigned");
        assert!(
            report
                .entries
                .iter()
                .any(|e| e.id == missing && e.status == "missing")
        );
        assert_eq!(
            report.bytes,
            report.entries.iter().map(|e| e.bytes).sum::<u64>()
        );
        db.transaction(|c| put(c, KEY, &report))?;
        drop(db);
        let view = State::open(&state, None, false)?;
        assert_eq!(
            latest(&view.conn)?.unwrap().entries.len(),
            report.entries.len()
        );
        Ok(())
    }
}
