//! Move the immutable delivery documents into the journal before removing
//! the receipt and the private reader run. Reader programs, qualified plans
//! and their external block evidence can still be needed by other epochs.
use super::*;
use crate::storage::local::{self, Manifest};

pub(super) fn enrolled(c: &Connection, n: u64, base: &Path, proof: &Value) -> Result<Option<Uuid>> {
    let receipt: r2::Bound = serde_json::from_value(proof["receipt"].clone())?;
    let ops = base.join("ops");
    if !receipt.path.starts_with(&ops) {
        return Ok(None);
    }
    let rel = receipt.path.strip_prefix(&ops)?;
    let id = Uuid::parse_str(
        rel.iter()
            .next()
            .and_then(|s| s.to_str())
            .context("missing delivery id")?,
    )?;
    ensure!(
        !id.is_nil()
            && receipt.path
                == ops
                    .join(id.to_string())
                    .join("receipts")
                    .join(format!("epoch-{n}.r2.json")),
        "invalid enrolled receipt"
    );
    let raw: String = c.query_row(
        "SELECT result FROM effects WHERE epoch=? AND id=? AND kind='local_checks'",
        params![n, id.to_string()],
        |r| r.get(0),
    )?;
    let result: ResultFile = serde_json::from_str(&raw)?;
    ensure!(
        result.id == id
            && result.safe
            && result.exit == Some(0)
            && result.error.is_none()
            && result.result == *proof,
        "unconfirmed delivery result"
    );
    Ok(Some(id))
}

pub(super) fn prepare(db: &State, n: u64, proof: &Value) -> Result<Option<Uuid>> {
    let id = enrolled(&db.conn, n, &db.dir, proof)?;
    if id.is_some() {
        db.transaction(|c| r2::save_delivery_evidence(c, proof, n))?;
    } else {
        ensure!(
            !db.conn.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=? AND kind='local_checks')",
                [n],
                |r| r.get(0)
            )?,
            "foreign delivery receipt"
        );
    }
    Ok(id)
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Run {
    path: PathBuf,
    parent: (u64, u64),
    operation: Uuid,
    manifest: Manifest,
}

pub(super) fn retire_reader(
    db: &State,
    n: u64,
    id: Uuid,
    proof: &Value,
    fence: &dyn Fn() -> Result<()>,
    census: impl FnOnce(&Path, &Manifest, bool) -> Result<()>,
) -> Result<()> {
    fence()?;
    let docs = r2::saved_documents(&db.conn, proof, n)?;
    let remote: r2::Bound = serde_json::from_value(proof["remote"].clone())?;
    let target = remote.path.parent().context("no reader directory")?;
    let root = target.parent().context("no reader root")?;
    let name = target
        .file_name()
        .and_then(|s| s.to_str())
        .context("missing reader run")?;
    let dir = local::private_root(root)?;
    let m = dir.metadata()?;
    let parent = (m.dev(), m.ino());
    let key = format!("reader_removal:{n}");
    let pending = get::<String>(&db.conn, &key)?;
    let run = if let Some(hash) = &pending {
        let raw: String = db.conn.query_row(
            "SELECT data FROM evidence WHERE epoch=? AND kind='reader_removal' AND sha=?",
            params![n, hash],
            |r| r.get(0),
        )?;
        ensure!(sha(&raw) == *hash, "reader intent changed");
        serde_json::from_str::<Run>(&raw)?
    } else {
        Run {
            path: target.into(),
            operation: id,
            parent,
            manifest: local::portable_snapshot(&dir, name, |m| {
                ensure!(m.0.len() == 6, "unexpected reader output");
                Ok(())
            })?,
        }
    };
    ensure!(
        name.starts_with(&format!("epoch-{n}-"))
            && target == root.join(name)
            && run.parent == parent
            && run.operation == id
            && run.path == target
            && run.manifest.0.len() == 6
            && run.manifest.0[0].directory
            && run.manifest.0[0].mode == 0o700
            && run.manifest.0[0].path.is_empty()
            && run.manifest.0[1..].iter().all(|f| !f.directory
                && !f.path.contains('/')
                && docs.get(&target.join(&f.path)) == Some(&f.hash)),
        "reader run contains unverified data"
    );
    if pending.is_none() {
        fence()?;
        db.transaction(|c| {
            let digest = evidence(c, n, "reader_removal", &run)?;
            ensure!(
                retirement::has_proof(
                    c,
                    n,
                    "reader_removal",
                    &digest,
                    &serde_json::to_string(&run)?
                )?,
                "reader retirement evidence collision"
            );
            put(c, &key, &digest)
        })?;
    }
    local::remove_manifest(
        &dir,
        name,
        &run.manifest,
        pending.is_some(),
        |absent| census(target, &run.manifest, absent),
        fence,
    )?;
    dir.sync_all()?;
    ensure!(!local::present(&dir, name)?, "reader output reappeared");
    r2::checked_saved(&db.conn, proof, n, None)?;
    fence()
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn receipt_and_reader_tree_can_go_without_losing_neighbor_proof() -> Result<()> {
        let root = tempfile::tempdir()?;
        let n = 296;
        let db = State::open(
            &root.path().join("state"),
            Some(Campaign::new(node()?, n, n, root.path().join("artifacts"))?),
            true,
        )?;
        let output = root.path().join("output");
        private(&output)?;
        let proof = r2::test_landing(root.path(), &output)?;
        let c = &db.conn;
        assert!(r2::save_delivery_evidence(c, &proof, n).is_err());
        c.execute(
            "INSERT INTO landings VALUES(296,'receipt',1,?)",
            [proof.to_string()],
        )?;
        r2::save_delivery_evidence(c, &proof, n)?;
        let files = r2::saved_documents(c, &proof, n)?;
        assert_eq!(files.len(), 6);
        let receipt: r2::Bound = serde_json::from_value(proof["receipt"].clone())?;
        fs::remove_file(&receipt.path)?;
        let pin: r2::Bound = serde_json::from_value(proof["remote"].clone())?;
        let run = pin.path.parent().unwrap();
        let id = Uuid::new_v4();
        let clean = || retire_reader(&db, n, id, &proof, &|| Ok(()), |_, _, _| Ok(()));
        fs::write(run.join("extra"), b"foreign")?;
        assert!(clean().is_err());
        fs::remove_file(run.join("extra"))?;
        assert!(retire_reader(&db, n, id, &proof, &|| Ok(()), |_, _, _| bail!("busy")).is_err());
        // Simulate a crash just after an unlink.
        fs::remove_file(run.join("remote-plugin.json"))?;
        r2::save_delivery_evidence(c, &proof, n)?;
        clean()?;
        clean()?;
        assert!(files.keys().all(|p| !p.exists()));
        assert!(!run.exists());
        assert!(r2::checked_boundary(&proof, n).is_err());
        r2::checked_saved(c, &proof, n, Some(&output.join("epoch-296.jet")))?;
        assert!(r2::checked_saved(c, &proof, n, Some(&output.join("epoch-297.jet"))).is_err());
        fs::write(&receipt.path, "replacement")?;
        assert!(r2::checked_saved(c, &proof, n, None).is_err());
        fs::remove_file(&receipt.path)?;
        c.execute(
            "UPDATE evidence SET data='{}' WHERE kind='delivery_bundle'",
            [],
        )?;
        assert!(r2::checked_saved(c, &proof, n, None).is_err());
        Ok(())
    }
}
