//! Session history survives repair rounds. Only a finished landing ends
//! that lifetime. Persist file identities for recovery, never session data.
use super::*;
use crate::storage::local::{self, Manifest};

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Removal {
    path: PathBuf,
    parent: (u64, u64),
    manifest: Manifest,
}

pub(super) fn clean(db: &State, n: u64, fence: &dyn Fn() -> Result<()>) -> Result<()> {
    for parent in ["diagnostics", "lane-agents"] {
        remove(db, n, parent, fence, local::check_lane_processes)?;
    }
    Ok(())
}

fn remove(
    db: &State,
    n: u64,
    parent: &str,
    fence: &dyn Fn() -> Result<()>,
    census: impl FnOnce(&Path, &Manifest, bool) -> Result<()>,
) -> Result<()> {
    fence()?;
    let agent = parent == "lane-agents";
    let name = format!("epoch-{n}");
    let path = db.dir.join(parent).join(&name);
    let key = format!("retire_home:{parent}:{n}");
    let pending = get::<String>(&db.conn, &key)?;
    let root = local::private_root(&db.dir)?;
    if pending.is_none() && !local::present(&root, parent)? {
        return Ok(());
    }
    let dir = local::open_dir(&root, parent)?;
    let m = dir.metadata()?;
    ensure!(
        m.mode() & 0o7777 == 0o700 && m.uid() == unsafe { libc::geteuid() },
        "untrusted session root"
    );
    if pending.is_none() && !local::present(&dir, &name)? {
        return Ok(());
    }
    let associated:bool = db.conn.query_row(if agent {
        "SELECT EXISTS(SELECT 1 FROM tickets WHERE epoch=? AND result IS NOT NULL)"
    } else {
        "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=? AND kind='diagnostic' AND result IS NOT NULL)"
    },[n],|r|r.get(0))?;
    ensure!(associated, "no recorded use of this epoch home");
    let parent = (m.dev(), m.ino());
    let intent = if let Some(hash) = &pending {
        let body: String = db.conn.query_row(
            "SELECT data FROM evidence WHERE epoch=? AND kind='retire_home' AND sha=?",
            params![n, hash],
            |r| r.get(0),
        )?;
        ensure!(sha(&body) == *hash, "session retirement intent changed");
        serde_json::from_str::<Removal>(&body)?
    } else {
        let manifest = local::portable_snapshot(&dir, &name, |m| {
            ensure!(agent || m.0.len() == 1, "diagnostic workspace remains");
            Ok(())
        })?;
        Removal {
            path: path.clone(),
            parent,
            manifest,
        }
    };
    let tree = &intent.manifest;
    ensure!(
        intent.path == path
            && intent.parent == parent
            && tree
                .0
                .first()
                .is_some_and(|f| f.directory && f.path.is_empty() && f.mode == 0o700)
            && (agent || tree.0.len() == 1),
        "wrong epoch home"
    );
    if pending.is_none() {
        fence()?;
        db.transaction(|c| {
            let digest = evidence(c, n, "retire_home", &intent)?;
            ensure!(
                retirement::has_proof(
                    c,
                    n,
                    "retire_home",
                    &digest,
                    &serde_json::to_string(&intent)?
                )?,
                "epoch home evidence collision"
            );
            put(c, &key, &digest)
        })?;
    }
    // The process scan also checks our descriptors, so take the existing
    // session lock only after the scan, and never recreate a missing lock.
    let mut session = None;
    local::remove_manifest(
        &dir,
        &name,
        tree,
        pending.is_some(),
        |absent| {
            census(&path, tree, absent)?;
            if agent && !absent {
                let home = local::open_dir(&dir, &name)?;
                if local::present(&home, "session.lock")? {
                    let file = local::read_file(&home, "session.lock")?;
                    fs2::FileExt::try_lock_exclusive(&file).context("agent session still open")?;
                    session = Some(file);
                }
            }
            Ok(())
        },
        fence,
    )?;
    dir.sync_all()?;
    ensure!(!local::present(&dir, &name)?, "epoch home reappeared");
    fence()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_enrolled_idle_homes_are_retired_and_interrupted_runs_resume() -> Result<()> {
        let root = tempfile::tempdir()?;
        let db = State::open(
            &root.path().join("state"),
            Some(Campaign::new(node()?, 296, 297, root.path().join("data"))?),
            true,
        )?;
        let parent = "lane-agents";
        let path = db.dir.join(parent).join("epoch-296");
        let sibling = db.dir.join(parent).join("epoch-297");
        private(&sibling)?;
        private(&path.join("sessions"))?;
        let lock = path.join("session.lock");
        let file = OpenOptions::new()
            .create_new(true)
            .write(true)
            .mode(0o600)
            .open(&lock)?;
        file.try_lock_exclusive()?;
        fs::write(path.join("sessions/history.jsonl"), "keep while busy")?;
        let run = || remove(&db, 296, parent, &|| Ok(()), |_, _, _| Ok(()));
        assert!(run().is_err());
        assert!(get::<String>(&db.conn, "retire_home:lane-agents:296")?.is_none());
        db.conn
            .execute("INSERT INTO tickets VALUES ('r',296,'x','{}','{}')", [])?;
        assert!(run().is_err());
        assert!(path.join("sessions/history.jsonl").exists());
        drop(file);
        assert!(
            remove(&db, 296, parent, &|| Ok(()), |_, _, _| bail!(
                "active reader"
            ))
            .is_err()
        );
        let count = std::cell::Cell::new(0);
        assert!(
            remove(
                &db,
                296,
                parent,
                &|| {
                    count.set(count.get() + 1);
                    ensure!(count.get() < 3, "paused");
                    Ok(())
                },
                |_, _, _| Ok(())
            )
            .is_err()
        );
        assert!(path.exists() && !path.join("sessions/history.jsonl").exists());
        run()?;
        run()?;
        assert!(!path.exists() && sibling.is_dir());
        private(&path)?;
        fs::write(path.join("new"), "not ours")?;
        assert!(run().is_err());
        assert!(path.join("new").exists());
        Ok(())
    }

    #[test]
    fn diagnostic_root_must_be_empty_even_after_proven_drain() -> Result<()> {
        let root = tempfile::tempdir()?;
        let db = State::open(
            &root.path().join("state"),
            Some(Campaign::new(node()?, 296, 296, root.path().join("data"))?),
            true,
        )?;
        let path = db.dir.join("diagnostics/epoch-296");
        private(&path)?;
        db.conn.execute(
            "INSERT INTO effects VALUES ('diag',296,1,1,'diagnostic','{}','{}')",
            [],
        )?;
        let run = || remove(&db, 296, "diagnostics", &|| Ok(()), |_, _, _| Ok(()));
        fs::write(path.join("unknown"), "not ours")?;
        assert!(run().is_err());
        fs::remove_file(path.join("unknown"))?;
        run()?;
        assert!(!path.exists());
        Ok(())
    }
}
