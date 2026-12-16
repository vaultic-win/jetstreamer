//! One offline, idempotent compaction per confirmed import. A duplicate must
//! have a byte-identical survivor in the same pinned artifact. There is no
//! wildcard for interrupted archives, short files or unknown formats.
use super::*;
use rusqlite::OptionalExtension;

const INTENT: &str = "held compaction intent";
const DONE: &str = "held compaction confirmed";
const PROOF: &str = "held_import_compacted";
// The two 2 MiB tmpfs-projection test vectors were named source.jet.
const FIXTURE: &str = "91d3beb88a9b2f778a6c44a1c53b63d3c79931845a9aef84b3fb414610bd1938";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Review {
    schema: String,
    campaign: Uuid,
    cut: String,
    artifacts: BTreeMap<Uuid, Selection>,
}

type Selection = BTreeMap<String, Member>;
#[derive(Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Member {
    sha256: String,
    keep: Option<String>,
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Intent {
    plan: String,
    before: Manifest,
    remove: Selection,
}

impl Intent {
    fn validate(&self, a: &Artifact) -> Result<()> {
        check_hash(&self.plan)?;
        ensure!(
            !self.remove.is_empty() && self.before.0.len() > self.remove.len() + 1,
            "must retain recovery members"
        );
        let files = &self.before.0[1..];
        for (path, m) in &self.remove {
            let item = files
                .iter()
                .find(|e| e.path == *path)
                .context("unknown removal")?;
            check_hash(&m.sha256)?;
            if let Some(keep) = &m.keep {
                ensure!(
                    a.kind == Kind::Ledger
                        && !self.remove.contains_key(keep)
                        && files.iter().any(|e| e.path == *keep
                            && e.size == item.size
                            && e.identity() != item.identity()),
                    "missing distinct index survivor"
                );
            } else {
                ensure!(
                    a.kind == Kind::Archive
                        && item.path.ends_with("-source.jet")
                        && item.size == 2_097_152
                        && m.sha256 == FIXTURE,
                    "not a recognized test vector"
                );
            }
        }
        Ok(())
    }

    // Only a prefix of the planned unlinks can be missing after a crash.
    fn progress(&self, actual: &Manifest) -> Result<usize> {
        let n = self
            .before
            .0
            .len()
            .checked_sub(actual.0.len())
            .context("unexpected extra member")?;
        ensure!(
            n <= self.remove.len() && self.before.0[0].same_metadata(&actual.0[0], true),
            "changed recovery directory or missing survivor"
        );
        let gone: BTreeSet<_> = self.remove.keys().take(n).collect();
        ensure!(
            self.before.0[1..]
                .iter()
                .filter(|x| !gone.contains(&x.path))
                .eq(&actual.0[1..]),
            "changed recovery member or unplanned removal"
        );
        Ok(n)
    }

    fn check_bytes(&self, dir: &File, n: usize) -> Result<()> {
        let mut checked = BTreeSet::new();
        for (i, (path, m)) in self.remove.iter().enumerate() {
            for name in (i >= n).then_some(path).into_iter().chain(m.keep.iter()) {
                if checked.insert((name, &m.sha256)) {
                    let mut f = local::read_file(dir, name)?;
                    let mut h = Sha256::new();
                    std::io::copy(&mut f, &mut h)?;
                    ensure!(
                        hex::encode(h.finalize()) == m.sha256,
                        "member content differs from review"
                    );
                }
            }
        }
        Ok(())
    }

    fn receipt(&self, a: &Artifact) -> Result<Value> {
        ensure!(
            self.progress(&a.manifest)? == self.remove.len(),
            "incomplete compaction"
        );
        Ok(
            json!({"artifact":a.id,"plan":self.plan,"before":self.before.digest()?,
            "after":a.manifest.digest()?,"removed":self.remove}),
        )
    }
}

impl Store<'_> {
    fn compact_intent(&self, a: &Artifact) -> Result<Option<(Intent, bool)>> {
        let row = self.db.query_row(
            "SELECT i.version,i.proof,d.proof FROM storage_journal i LEFT JOIN storage_journal d
             ON d.id=i.id AND d.event=? AND d.version=i.version+1 WHERE i.id=? AND i.event=?",
            params![DONE,a.id.to_string(),INTENT], |r| Ok((r.get::<_,u64>(0)?,r.get::<_,String>(1)?,r.get::<_,Option<String>>(2)?)))
            .optional()?;
        let Some((version, raw, proof)) = row else {
            return Ok(None);
        };
        let intent: Intent = serde_json::from_str(&raw)?;
        intent.validate(a)?;
        if let Some(digest) = proof {
            let value = serde_json::to_string(&intent.receipt(a)?)?;
            ensure!(version < a.version && state::sha(&value)==digest && self.db.query_row(
                "SELECT EXISTS(SELECT 1 FROM evidence WHERE epoch=? AND kind=? AND sha=? AND data=?)",
                params![a.epoch,PROOF,digest,value], |r|r.get::<_,bool>(0))?, "unconfirmed compaction evidence");
            Ok(Some((intent, true)))
        } else {
            ensure!(
                version == a.version && a.phase == Retained && a.manifest == intent.before,
                "compaction in progress"
            );
            Ok(Some((intent, false)))
        }
    }

    pub(super) fn compaction_pending(&self, a: &Artifact) -> Result<bool> {
        Ok(self.compact_intent(a)?.is_some_and(|(_, done)| !done))
    }

    pub(super) fn original_manifest(&self, a: &Artifact) -> Result<Manifest> {
        Ok(self
            .compact_intent(a)?
            .map_or_else(|| a.manifest.clone(), |(i, _)| i.before))
    }

    fn compact_one(
        &self,
        mut a: Artifact,
        plan: &str,
        remove: Selection,
        apply: bool,
    ) -> Result<Value> {
        ensure!(
            a.phase == Retained && a.recovery_import(),
            "not a retained import"
        );
        self.confirmed_import(&a)?;
        let previous = self.compact_intent(&a)?;
        let resume = previous.is_some();
        let (intent, done) = match previous {
            Some((intent, done)) => {
                ensure!(
                    intent.plan == plan && remove == intent.remove,
                    "different compaction review"
                );
                (intent, done)
            }
            None => (
                Intent {
                    plan: plan.to_owned(),
                    before: a.manifest.clone(),
                    remove,
                },
                false,
            ),
        };
        intent.validate(&a)?;
        self.verify_dir(&a)?;
        let dir = local::private_root(&self.disk_path(&a))?;
        let disk = local::recovery_metadata(&dir)?;
        ensure!(
            (resume && !done) || disk == a.manifest,
            "held import changed"
        );
        let n = intent.progress(&disk)?;
        intent.check_bytes(&dir, n)?;
        drop(dir);
        if done {
            return intent.receipt(&a);
        }
        self.unused_import(&a, false)?;
        if !apply {
            return Ok(json!({"artifact":a.id,"review":intent.remove,"already_removed":n}));
        }
        if !resume {
            self.save(&mut a, Retained, INTENT, &serde_json::to_string(&intent)?)?;
        }
        self.verify_dir(&a)?;
        let dir = local::private_root(&self.disk_path(&a))?;
        ensure!(
            disk == local::recovery_metadata(&dir)?,
            "changed during compaction check"
        );
        for (i, path) in intent.remove.keys().enumerate().skip(n) {
            self.fence()?;
            self.verify_dir(&a)?;
            ensure!(
                intent.progress(&local::recovery_metadata(&dir)?)? == i,
                "unexpected compaction progress"
            );
            let item = intent
                .before
                .0
                .iter()
                .find(|e| e.path == *path)
                .context("unknown removal")?;
            local::unlink_recovery_member(&dir, item)?;
            dir.sync_all()?;
        }
        dir.sync_all()?;
        self.verify_dir(&a)?;
        a.manifest = local::recovery_metadata(&dir)?;
        let result = intent.receipt(&a)?;
        let digest = state::sha(serde_json::to_vec(&result)?);
        let epoch = a.epoch;
        self.save_with(&mut a, Retained, DONE, &digest, |tx| {
            let evidence = state::evidence(tx, epoch, PROOF, &result)?;
            state::event(tx, Some(epoch), PROOF, &evidence)
        })?;
        self.confirmed_import(&a)?;
        Ok(result)
    }
}

pub fn compact_held(db: &State, pin: &Bound, apply: bool, sudo_read: bool) -> Result<Value> {
    let plan: Review = serde_json::from_slice(&pin.read()?)?;
    ensure!(
        plan.schema == "generation-supervisor-compact-held-v1"
            && !plan.artifacts.is_empty()
            && db.config.id == plan.campaign
            && state::get::<String>(&db.conn, "import")? == Some(plan.cut),
        "wrong compaction campaign"
    );
    let s = manage::managed_store(db)?;
    let _mutation = crate::engine::landed::local_mutation_lock()?;
    let mut results = vec![];
    for (id, remove) in plan.artifacts {
        let a = s.load(id)?;
        idle(db, a.epoch, sudo_read)?;
        results.push(s.compact_one(a, &pin.sha256, remove, apply)?);
    }
    Ok(json!({"campaign":plan.campaign,"plan":pin.sha256,"apply":apply,"artifacts":results}))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{fs, os::unix::fs::PermissionsExt};

    struct Sample {
        _root: tempfile::TempDir,
        db: State,
        id: Uuid,
        dir: PathBuf,
        source: Bound,
    }
    fn selection() -> Selection {
        ["000000-229.index", "000001-slot-229.index"]
            .map(|k| {
                (
                    k.into(),
                    Member {
                        sha256: sha(&[9; 4096]),
                        keep: Some("000002-slot-228.index".into()),
                    },
                )
            })
            .into()
    }
    impl Sample {
        fn new() -> Result<Self> {
            let root = tempfile::tempdir()?;
            let p = root.path();
            let db = State::open(
                &p.join("db"),
                Some(state::Campaign::new(
                    "test".into(),
                    229,
                    229,
                    p.join("storage"),
                )?),
                true,
            )?;
            let cut = sha(b"cut");
            state::put(&db.conn, "import", &cut)?;
            let mut e = db.epoch(229)?;
            e.held = true;
            e.imported = true;
            e.phase = state::Phase::Attention;
            e.inventory = "missing".to_owned();
            db.save(&mut e, "held")?;
            let mut files = vec![];
            for leaf in ["229.index", "slot-229.index", "slot-228.index"] {
                let file = p.join(leaf);
                fs::write(&file, [9; 4096])?;
                fs::set_permissions(&file, fs::Permissions::from_mode(0o400))?;
                let m = file.metadata()?;
                files.push(json!({"epoch":229,"original":file,"stamp":{
                    "device":m.dev(),"inode":m.ino(),"bytes":m.len(),"allocated":m.blocks()*512,
                    "uid":m.uid(),"gid":m.gid(),"mode":0o400,
                    "modified":[m.mtime(),m.mtime_nsec()],"changed":[m.ctime(),m.ctime_nsec()]}}));
            }
            let data = serde_json::to_vec(
                &json!({"schema":INPUT_SCHEMA,"campaign":db.config.id,"cut":cut,"files":files}),
            )?;
            let source = Bound {
                path: p.join("source.json"),
                sha256: sha(&data),
            };
            state::publish(&source.path, &data)?;
            let plan = import_held_inputs(&db, &source, JetImportStep::Prepare, false)?;
            let m = &plan["artifacts"][0]["mapping"];
            let id = serde_json::from_value(m["artifact"].clone())?;
            let dir = PathBuf::from(m["directory"].as_str().unwrap());
            for (key, v) in m["files"].as_object().unwrap() {
                fs::rename(v["original"].as_str().unwrap(), dir.join(key))?;
            }
            import_held_inputs(&db, &source, JetImportStep::Confirm, false)?;
            Ok(Self {
                _root: root,
                db,
                id,
                dir,
                source,
            })
        }
        fn store(&self) -> Result<Store<'_>> {
            let mut s = manage::managed_store(&self.db)?;
            s.probe = Some(|_| Ok(()));
            Ok(s)
        }
        fn interrupted(&self) -> Result<()> {
            let s = self.store()?;
            let mut a = s.load(self.id)?;
            let intent = Intent {
                plan: sha(b"review"),
                before: a.manifest.clone(),
                remove: selection(),
            };
            s.save(&mut a, Retained, INTENT, &serde_json::to_string(&intent)?)?;
            assert!(s.compaction_pending(&a)?);
            fs::remove_file(self.dir.join("000000-229.index"))?;
            Ok(())
        }
    }
    #[test]
    fn compaction_recovers_exact_prefix_and_keeps_original_proof() -> Result<()> {
        let f = Sample::new()?;
        let plan = sha(b"review");
        let first = f.db.epoch(229)?;
        {
            let s = f.store()?;
            s.compact_one(s.load(f.id)?, &plan, selection(), false)?;
            assert_eq!(s.load(f.id)?.version, 3);
        }
        f.interrupted()?;
        {
            let s = f.store()?;
            assert!(
                s.compact_one(s.load(f.id)?, &sha(b"different"), selection(), true)
                    .is_err()
            );
            let result = s.compact_one(s.load(f.id)?, &plan, selection(), true)?;
            assert_eq!(
                s.compact_one(s.load(f.id)?, &plan, selection(), true)?,
                result
            );
            let a = s.load(f.id)?;
            assert!(!s.compaction_pending(&a)?);
            assert_eq!(a.version, 5);
            assert_eq!(a.phase, Retained);
            assert_eq!(s.original_manifest(&a)?.0.len(), 4);
            assert_eq!(a.manifest.0.len(), 2);
            assert!(a.consumers.contains(PIN));
            assert_eq!(
                fs::read(f.dir.join("000002-slot-228.index"))?,
                vec![9; 4096]
            );
            assert!(s.release(f.id, PIN).is_err());
        }
        let view = import_held_inputs(&f.db, &f.source, JetImportStep::Confirm, false)?;
        let row = &view["artifacts"][0]["mapping"];
        assert_eq!(row["compacted"], true);
        assert_eq!(row["files"].as_object().unwrap().len(), 1);
        assert_eq!(f.db.epoch(229)?, first);
        f.db.conn
            .execute("DELETE FROM evidence WHERE kind=?", [PROOF])?;
        assert!(import_held_inputs(&f.db, &f.source, JetImportStep::Confirm, false).is_err());
        Ok(())
    }

    #[test]
    fn compaction_refuses_false_duplicates_cycles_busy_files_and_lost_survivor() -> Result<()> {
        let f = Sample::new()?;
        let plan = sha(b"review");
        {
            let mut s = f.store()?;
            for i in 0..4 {
                let mut choice = selection();
                let m = choice.values_mut().next().unwrap();
                match i {
                    0 => m.keep = None,
                    1 => m.keep = Some("000001-slot-229.index".to_owned()),
                    2 => m.keep = Some("../unbound".to_owned()),
                    _ => m.sha256 = sha(b"not the same bytes"),
                }
                assert!(s.compact_one(s.load(f.id)?, &plan, choice, true).is_err());
            }
            s.probe = Some(|_| bail!("active reader"));
            assert!(
                s.compact_one(s.load(f.id)?, &plan, selection(), true)
                    .is_err()
            );
            assert_eq!(s.load(f.id)?.version, 3);
        }
        f.interrupted()?;
        fs::remove_file(f.dir.join("000002-slot-228.index"))?;
        let s = f.store()?;
        assert!(
            s.compact_one(s.load(f.id)?, &plan, selection(), true)
                .is_err()
        );
        assert!(f.dir.join("000001-slot-229.index").exists());
        Ok(())
    }
}
