//! Each broker trial owns a private shallow repository. No cleanup operation
//! follows a Git path, runs repository commands or relies on a branch name.
//! The repair Store lock spans creation, sealing, the test and handback.
use super::*;
use crate::state;
use serde_json::{Value, json};

const PLAN: &str = "repair repository plan";

fn scope_idle(unit: &str, status: &Value) -> Result<()> {
    ensure!(
        status["Id"] == unit
            && matches!(status["LoadState"].as_str(), Some("not-found" | "loaded"))
            && matches!(status["ActiveState"].as_str(), Some("inactive" | "failed"))
            && status["Job"] == ""
            && status["ControlGroup"] == "",
        "awaiting sandbox scope drain"
    );
    Ok(())
}

impl Store<'_> {
    pub(super) fn repository_fence(&self) -> Result<()> {
        self.fence()?;
        if self.db.table_exists(None, "settings")? {
            ensure!(
                !lanes::paused(self.db)? && !state::get::<bool>(self.db, "drain")?.unwrap_or(false),
                "repair cleanup paused"
            );
        }
        Ok(())
    }

    /// Record the candidate and the only possible consumer before Git runs.
    pub(crate) fn plan_repository(
        &self,
        id: Uuid,
        revision: &str,
        turn: u32,
        diff: &str,
    ) -> Result<()> {
        let mut a = self.load(id)?;
        ensure!(
            a.kind == Kind::Worktree
                && a.phase == Allocated
                && a.epoch_dir.is_some()
                && a.checkout.is_none()
                && a.consumers.is_empty(),
            "not a fresh epoch repository"
        );
        let plan = json!({"epoch":a.epoch, "generation":a.generation, "ticket":a.creator,
            "revision":revision, "turn":turn, "worktree":a.id, "diff":diff,"diff_sha":state::sha(diff)});
        let hash = state::sha(serde_json::to_vec(&plan)?);
        let epoch = a.epoch;
        a.consumers.insert(a.creator.clone());
        self.save_with(&mut a, Allocated, PLAN, &hash, |c| {
            ensure!(
                state::evidence(c, epoch, "repair_repository", &plan)? == hash,
                "plan digest changed"
            );
            Ok(())
        })
    }

    fn release_repository(&self, id: Uuid, status: &impl Fn(&str) -> Result<Value>) -> Result<()> {
        let mut a = self.load(id)?;
        self.repository_fence()?;
        if a.phase == Allocated {
            // No Git command can have run before Writing was committed. Do
            // not adopt even an empty directory if its identity is unknown.
            let (parent, name) = self.location(&a)?;
            ensure!(
                a.epoch_dir.is_some()
                    && a.dir.is_none()
                    && a.checkout.is_none()
                    && a.generation <= self.generation
                    && a.lane.is_none()
                    && a.set.is_none()
                    && a.proofs.is_empty()
                    && a.released.is_empty()
                    && a.consumers.iter().all(|c| c == &a.creator)
                    && !local::present(&parent, &name)?,
                "unconfirmed repository allocation"
            );
            a.consumers.clear();
            return self.save(&mut a, Removed, "repository never created", "");
        }
        let hash: String = self
            .db
            .query_row(
                "SELECT proof FROM storage_journal WHERE id=? AND generation=? AND event=?",
                params![id.to_string(), a.generation, PLAN],
                |r| r.get(0),
            )
            .context("unrecognized repair repository")?;
        let raw: String = self.db.query_row(
            "SELECT data FROM evidence WHERE epoch=? AND kind='repair_repository' AND sha=?",
            params![a.epoch, hash],
            |r| r.get(0),
        )?;
        let plan: Value = serde_json::from_str(&raw)?;
        ensure!(
            a.kind == Kind::Worktree
                && a.epoch_dir.is_some()
                && a.checkout.is_none()
                && a.generation <= self.generation
                && a.lane.is_none()
                && a.set.is_none()
                && a.consumers == BTreeSet::from([a.creator.clone()])
                && a.released.is_empty()
                && a.proofs.is_empty()
                && state::sha(raw) == hash
                && plan["epoch"] == a.epoch
                && plan["ticket"] == a.creator
                && plan["generation"] == a.generation
                && plan["worktree"] == id.to_string(),
            "changed repository plan or consumer"
        );
        let unit = format!("gs-repair-{}.scope", id.simple());
        // A repository cannot reach a sandbox before it is sealed. Failed
        // fetches and partial checkouts have never been exposed to a test.
        if a.phase == Retained {
            scope_idle(&unit, &status(&unit)?)?;
        }
        if a.phase == Writing {
            self.verify_dir(&a)?;
            self.check_unused(&a)?;
            self.close(id)?;
            a = self.load(id)?;
        }
        ensure!(a.phase == Retained, "repository not sealed");
        self.verify_dir(&a)?;
        self.check_tree(&a)?;
        self.check_unused(&a)?;
        self.verify_dir(&a)?;
        self.check_tree(&a)?;
        self.repository_fence()?;
        let receipt = json!({"worktree":id,"ticket":a.creator,"plan":hash,
            "manifest":a.manifest.digest()?, "scope":unit,"generation":self.generation});
        let digest = state::sha(serde_json::to_vec(&receipt)?);
        let epoch = a.epoch;
        // This is a disposal receipt only. It cannot qualify a patch. The
        // test sees a read-only bind and puts all build products on tmpfs.
        for gate in [
            Gate::Provenance,
            Gate::TestsDrained,
            Gate::BinariesIndependent,
            Gate::Drained,
            Gate::NoStagedUsers,
            Gate::Obsolete,
        ] {
            a.proofs.insert(gate, digest.clone());
        }
        a.consumers.clear();
        a.released.insert(a.creator.clone());
        self.save_with(
            &mut a,
            Retained,
            "repair repository released",
            &digest,
            |c| {
                ensure!(
                    state::evidence(c, epoch, "repair_repository_disposal", &receipt)? == digest,
                    "disposal digest changed"
                );
                Ok(())
            },
        )
    }

    pub(crate) fn sweep_repositories(&self) -> Result<Vec<StorageSummary>> {
        self.sweep_with(crate::executor::systemctl)
    }

    fn sweep_with(&self, status: impl Fn(&str) -> Result<Value>) -> Result<Vec<StorageSummary>> {
        self.fence()?;
        for row in explain(self.db, &self.node)? {
            if row.kind != Kind::Worktree || !matches!(row.phase, Allocated | Writing | Retained) {
                continue;
            }
            let a = self.load(row.id)?;
            if a.checkout.is_some() || a.blocker(false).is_none() {
                continue;
            }
            if let Err(e) = self.release_repository(row.id, &status) {
                let current = self.load(row.id)?;
                self.db.execute(
                    "UPDATE storage_artifacts SET blocker=? WHERE node=? AND id=? AND version=? AND blocker IS NOT ?1",
                    params![e.to_string(),self.node,row.id.to_string(),current.version])?;
            }
        }
        // Physical removal (including a partially unlinked tree) uses the
        // existing fenced manifest walker and final process census.
        self.sweep()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{fs, process::Command};

    fn open<'a>(db: &'a Connection, root: &Path, generation: u64) -> Result<Store<'a>> {
        init(db)?;
        db.execute_batch("CREATE TABLE IF NOT EXISTS evidence(epoch INTEGER, kind TEXT, sha TEXT, data TEXT, PRIMARY KEY(epoch,kind,sha))")?;
        state::private(root)?;
        let mut store = Store::open(db, "gs-repair-test", root, generation)?;
        store.probe = Some(|_| Ok(()));
        Ok(store)
    }

    fn idle(unit: &str) -> Result<Value> {
        Ok(
            json!({"Id":unit,"LoadState":"not-found","ActiveState":"inactive","Job":"","ControlGroup":""}),
        )
    }

    fn git(path: &Path, args: &[&str]) -> Result<String> {
        let out = Command::new("/usr/bin/git")
            .current_dir(path)
            .env("GIT_ALLOW_PROTOCOL", "")
            .args([
                "-c",
                "user.useConfigOnly=true",
                "-c",
                "core.hooksPath=/dev/null",
                "-c",
                "commit.gpgSign=false",
            ])
            .args(args)
            .output()?;
        ensure!(out.status.success(), "test Git command failed: {args:?}");
        Ok(String::from_utf8(out.stdout)?.trim_end().to_owned())
    }

    #[test]
    fn shallow_checkout_survives_source_move_and_retires_after_drain() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let src = tmp.path().join("local source");
        let root = tmp.path().join(".repair");
        let db = Connection::open_in_memory()?;
        fs::create_dir(&src)?;
        git(&src, &["init", "--template=", "--initial-branch=main", "."])?;
        if git(&src, &["var", "GIT_AUTHOR_IDENT"]).is_err() {
            eprintln!("Test source requires configured Git identity");
            return Ok(());
        }
        fs::write(src.join("fixture"), "first")?;
        git(&src, &["add", "fixture"])?;
        git(&src, &["commit", "-m", "First"])?;
        git(&src, &["branch", "other"])?;
        fs::write(src.join("fixture"), "second")?;
        std::os::unix::fs::symlink("fixture", src.join("link"))?;
        git(&src, &["add", "fixture", "link"])?;
        git(&src, &["commit", "-m", "Second"])?;
        git(&src, &["tag", "private-tag"])?;
        let rev = git(&src, &["rev-parse", "HEAD"])?;
        let registered = git(&src, &["worktree", "list", "--porcelain"])?;
        let store = open(&db, &root, 1)?;
        let id = store.allocate_epoch(289, Kind::Worktree, "repair-1")?;
        store.plan_repository(id, &rev, 1, "diff")?;
        let dir = store.checkout(id, &src, &rev)?;
        assert_eq!(store.checkout(id, &src, &rev)?, dir);
        assert!(store.checkout(id, &src, &"a".repeat(40)).is_err());
        assert_eq!(git(&src, &["worktree", "list", "--porcelain"])?, registered);
        fs::rename(&src, tmp.path().join("moved"))?;
        assert_eq!(
            git(&dir, &["for-each-ref", "--format=%(refname)"])?,
            "refs/heads/repair/epoch-289"
        );
        assert_eq!(git(&dir, &["rev-list", "--all"])?, rev);
        assert_eq!(git(&dir, &["remote"])?, "");
        assert!(!dir.join(".git/objects/info/alternates").try_exists()?);
        assert_eq!(git(&dir, &["show", "HEAD:fixture"])?, "second");
        assert!(!dir.join("link").is_symlink());
        assert_eq!(fs::read(dir.join("link"))?, b"fixture");
        fs::write(dir.join("fixture"), "proposed")?;
        git(&dir, &["add", "fixture"])?;
        store.close(id)?;
        let inherited = store.lock.try_clone()?;
        assert!(open(&db, &root, 2).is_err());
        drop(store);
        let store = open(&db, &root, 2)?;
        drop(inherited);
        for (key, busy) in [
            ("Id", "other"),
            ("Job", "123"),
            ("ControlGroup", "/test"),
            ("ActiveState", "active"),
            ("LoadState", "error"),
        ] {
            store.sweep_with(|unit| {
                let mut result = idle(unit)?;
                result[key] = json!(busy);
                Ok(result)
            })?;
            assert_eq!(store.load(id)?.phase, Retained);
            assert!(dir.is_dir());
        }
        let rows = store.sweep_with(idle)?;
        assert_eq!(rows[0].phase, Removed);
        assert_eq!(rows[0].bytes, 0);
        assert!(!dir.try_exists()?);
        assert_eq!(store.sweep_with(idle)?[0].phase, Removed);
        assert_eq!(
            db.query_row(
                "SELECT count(*) FROM evidence WHERE kind='repair_repository_disposal'",
                [],
                |r| r.get::<_, i64>(0)
            )?,
            1
        );
        assert_eq!(
            db.query_row(
                "SELECT count(*) FROM evidence WHERE kind='repair_tests'",
                [],
                |r| r.get::<_, i64>(0)
            )?,
            0
        );
        Ok(())
    }

    #[test]
    fn interrupted_checkout_is_recovered_but_unidentified_root_is_preserved() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let root = tmp.path().join(".repair");
        let db = Connection::open_in_memory()?;
        let s = open(&db, &root, 1)?;
        let ids = (0..4)
            .map(|i| s.allocate_epoch(290 + i, Kind::Worktree, "trial"))
            .collect::<Result<Vec<_>>>()?;
        let rev = "a".repeat(40);
        for &id in &ids[1..] {
            s.plan_repository(id, &rev, 1, "candidate")?;
        }
        let alien = s.recorded_path(ids[2])?;
        fs::create_dir(&alien)?;
        assert!(s.checkout(ids[3], tmp.path(), &rev).is_err());
        let dir = s.path(ids[3])?;
        assert!(dir.join(".git").is_dir());
        drop(s);
        let mut s = open(&db, &root, 2)?;
        s.probe = Some(|_| bail!("live process"));
        s.sweep_with(idle)?;
        assert_eq!(s.load(ids[3])?.phase, Writing);
        s.probe = Some(|_| Ok(()));
        s.sweep_with(idle)?;
        for &id in &[ids[0], ids[1], ids[3]] {
            assert_eq!(s.load(id)?.phase, Removed);
        }
        assert!(!dir.try_exists()?);
        assert_eq!(s.load(ids[2])?.phase, Allocated);
        assert!(alien.is_dir());
        Ok(())
    }

    #[test]
    fn extra_consumer_changed_manifest_and_missing_evidence_block_cleanup() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let root = tmp.path().join(".repair");
        let db = Connection::open_in_memory()?;
        let s = open(&db, &root, 1)?;
        let rev = "a".repeat(40);
        for epoch in 290..293 {
            let id = s.allocate_epoch(epoch, Kind::Worktree, "trial")?;
            s.plan_repository(id, &rev, 1, "candidate")?;
            assert!(s.checkout(id, tmp.path(), &rev).is_err());
            s.close(id)?;
            match epoch {
                290 => s.pin(id, "other")?,
                291 => fs::write(s.path(id)?.join(".git/extra"), "changed")?,
                _ => {
                    db.execute("DELETE FROM evidence WHERE epoch=?", [epoch])?;
                }
            }
        }
        for row in s.sweep_with(idle)? {
            assert_eq!(row.phase, Retained);
            assert!(s.path(row.id)?.is_dir());
        }
        Ok(())
    }

    #[test]
    #[ignore = "requires a real Git checkout, user systemd and installed storage census helper"]
    fn full_checkout_and_privileged_retirement() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let root = tmp.path().join(".repair");
        let db = Connection::open_in_memory()?;
        let src = Path::new(env!("CARGO_MANIFEST_DIR")).parent().unwrap();
        let rev = git(src, &["rev-parse", "HEAD"])?;
        let mut s = open(&db, &root, 1)?;
        s.probe = None;
        let id = s.allocate_epoch(211, Kind::Worktree, "trial")?;
        s.plan_repository(id, &rev, 1, "fixture")?;
        let dir = s.checkout(id, src, &rev)?;
        let stub = dir.join("historical-runtime/v1_8_14/worker/src/poh_backend.rs");
        assert!(!stub.is_symlink());
        assert_eq!(
            fs::read(&stub)?,
            b"../../../v1_8_11/worker/src/poh_backend.rs"
        );
        fs::remove_file(stub)?;
        s.close(id)?;
        let held = File::open(dir.join(".git/HEAD"))?;
        assert_eq!(s.sweep_repositories()?[0].phase, Retained);
        drop(held);
        let row = s.sweep_repositories()?.pop().unwrap();
        assert_eq!(row.phase, Removed, "{}", row.reason);
        assert!(!dir.try_exists()?);
        Ok(())
    }
}
