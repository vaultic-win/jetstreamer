//! The result evidence originally stored only a Bound. Archive the exact
//! committed journal bytes before removing any files. A restart may see
//! a removed suffix, but never gains authority over a new entry.
use super::*;
use crate::storage::local::{
    Manifest, open_dir, portable_snapshot, private_root, read_file, remove_manifest,
};
use rusqlite::OptionalExtension;
use std::{collections::BTreeSet, os::fd::AsRawFd};

const ARCHIVE: &str = "status_journal_archive";

#[derive(Serialize, Deserialize)]
struct Journal {
    manifest: Manifest,
    documents: BTreeMap<String, String>,
}

#[derive(Default, Serialize, Deserialize)]
struct Archive {
    journals: BTreeMap<Uuid, Journal>,
    // Import already persisted the original bytes in status_predecessor.
    predecessors: BTreeSet<String>,
}

pub(crate) fn status_cleanup_pending(db: &State, n: u64) -> Result<bool> {
    Ok(db.conn.query_row(
        "SELECT EXISTS(SELECT 1 FROM evidence WHERE epoch=?1 AND kind IN
             ('status_result','status_predecessor','status_unsent','status_refused','status_event','status_journal_archive'))
         AND NOT EXISTS(SELECT 1 FROM evidence WHERE epoch=?1 AND kind='status_journals_removed')",
        [n],
        |r| r.get(0),
    )?)
}

// The caller holds the archive cleanup lock and has re-confirmed the remote
// landing. Recheck the local writer and status fences inside each transaction.
fn fence(db: &State, n: u64, until: i64) -> Result<()> {
    let e = db.epoch(n)?;
    ensure!(
        state::now() < until
            && e.epoch == n
            && e.phase == Phase::Landed
            && e.inventory == "ready-pair"
            && e.status.is_none()
            && !e.held
            && !e.imported
            && e.owner.is_none()
            && e.operation.is_none()
            && !db.paused()?
            && !state::get::<bool>(&db.conn, "drain")?.unwrap_or(false)
            && !state::status_pending(&db.conn, n)?
            && !state::get::<BTreeMap<u64, String>>(&db.conn, "status_failures")?
                .is_some_and(|v| v.contains_key(&n))
            && !state::Intake::load(&db.conn, &db.config)?
                .transferred
                .contains_key(&n)
            && db.conn.query_row(
                "SELECT EXISTS(SELECT 1 FROM landings WHERE epoch=?1 AND at=?2)
                AND NOT EXISTS(SELECT 1 FROM effects WHERE epoch=?1 AND result IS NULL)",
                params![n, e.landed],
                |r| r.get::<_, bool>(0)
            )?,
        "status journals still needed"
    );
    Ok(())
}

fn journal_name(s: &str) -> bool {
    matches!(
        s,
        "intent.json"
            | "request.json"
            | "reply.json"
            | "result.json"
            | "transport.json"
            | "retry-transport.json"
            | "retry.json"
    ) || ["retry-", "throttle-"].iter().any(|prefix| {
        s.strip_prefix(prefix)
            .and_then(|x| x.strip_suffix(".json"))
            .is_some_and(|x| {
                x.parse::<u32>()
                    .is_ok_and(|n| n.to_string() == x && (*prefix == "throttle-" || n >= 2))
            })
    })
}

fn journal_layout(manifest: &Manifest) -> Result<()> {
    ensure!(
        manifest
            .0
            .first()
            .is_some_and(|e| e.directory && e.path.is_empty() && e.mode == 0o700),
        "wrong status journal directory"
    );
    for entry in manifest.0.iter().skip(1) {
        // A crash during journal::commit can leave a private, incomplete
        // temporary. Preserve its hash in the manifest, never as evidence
        // of a request or authenticated result.
        let temporary = entry
            .path
            .strip_prefix(".pending-")
            .is_some_and(|name| name.parse::<Uuid>().is_ok_and(|id| id.to_string() == name));
        ensure!(
            !entry.directory
                && entry.size <= 16 * 1024 * 1024
                && (journal_name(&entry.path) && entry.mode == 0o400
                    || temporary && matches!(entry.mode, 0o400 | 0o600)),
            "unknown status journal entry"
        );
    }
    Ok(())
}

fn capture(db: &State, n: u64) -> Result<Archive> {
    let base = db.dir.join("status");
    let mut archive = Archive::default();
    let mut owned = BTreeMap::new();
    let mut refused = BTreeMap::new();
    let mut events = BTreeSet::new();
    let mut stmt = db.conn.prepare(
        "SELECT kind,sha,data FROM evidence WHERE epoch=? AND kind IN
         ('status_result','status_predecessor','status_unsent','status_refused','status_event')",
    )?;
    let mut rows = stmt.query([n])?;
    while let Some(row) = rows.next()? {
        let kind: String = row.get(0)?;
        let hash: String = row.get(1)?;
        let raw: String = row.get(2)?;
        ensure!(digest(raw.as_bytes()) == hash, "changed status evidence");
        match kind.as_str() {
            "status_predecessor" => {
                let p: Predecessor = serde_json::from_str(&raw)?;
                let receipt: Value = serde_json::from_str(&p.receipt)?;
                ensure!(
                    receipt["epoch"] == n
                        && receipt["key"] == status_key(n)?
                        && receipt["schema"] == "generation-supervisor-status-publication-v1",
                    "foreign carried status"
                );
                archive.predecessors.insert(digest(p.receipt.as_bytes()));
            }
            "status_result" => {
                let b: Bound = serde_json::from_str(&raw)?;
                b.validate()?;
                let parent = b.path.parent().context("missing status parent")?;
                let id: Uuid = parent
                    .file_name()
                    .and_then(|s| s.to_str())
                    .context("missing status UUID")?
                    .parse()?;
                ensure!(
                    b.path == base.join(id.to_string()).join("result.json")
                        && owned.insert(id, Some(b)).is_none(),
                    "foreign or duplicate status path"
                );
            }
            "status_refused" => {
                let proof: mutation::Refusal = serde_json::from_str(&raw)?;
                let id = proof.operation.operation_id.parse()?;
                ensure!(
                    proof.operation.epoch == n && owned.insert(id, None).is_none(),
                    "conflicting refused status"
                );
                refused.insert(id, proof);
            }
            "status_unsent" => {
                let op: StatusOperation = serde_json::from_str(&raw)?;
                ensure!(
                    op.epoch == n && owned.insert(op.operation_id.parse()?, None).is_none(),
                    "conflicting canceled status"
                );
            }
            _ => {
                events.insert(hash);
            }
        }
    }
    // Old versions cleared unsent requests without recording their UUID.
    // Attribute old intents only by a matching immutable event in this DB.
    if !events.is_empty() && base.try_exists()? {
        private_dir(&base)?;
        for entry in fs::read_dir(&base)? {
            let entry = entry?;
            let name = entry.file_name();
            let Some(id) = name.to_str().and_then(|s| s.parse::<Uuid>().ok()) else {
                continue;
            };
            if owned.contains_key(&id)
                || name != id.to_string().as_str()
                || !entry.file_type()?.is_dir()
                || !matches!(entry.path().join("result.json").symlink_metadata(),
                    Err(e) if e.kind() == std::io::ErrorKind::NotFound)
            {
                continue;
            }
            // Unrelated lanes can have live, interrupted or malformed
            // requests. Absence of attribution grants no cleanup authority.
            let Ok(Some(intent)) = existing(&entry.path().join("intent.json")) else {
                continue;
            };
            let Ok(body) = intent
                .read()
                .and_then(|r| Ok(serde_json::from_slice::<Value>(&r)?))
            else {
                continue;
            };
            if body["operation"]["epoch"] == n
                && body["operation"]["evidence_sha256"]
                    .as_str()
                    .is_some_and(|s| events.contains(s))
            {
                owned.insert(id, None);
            }
        }
    }
    if owned.is_empty() {
        return Ok(archive);
    }
    private_dir(&base)?;
    let parent = open_dir(&private_root(&db.dir)?, "status")?;
    for (id, result) in owned {
        let path = base.join(id.to_string());
        let manifest = portable_snapshot(&parent, &id.to_string(), journal_layout)?;
        let directory = open_dir(&parent, &id.to_string())?;
        let mut documents = BTreeMap::new();
        for item in manifest.0.iter().skip(1).filter(|e| journal_name(&e.path)) {
            let mut raw = String::new();
            read_file(&directory, &item.path)?
                .take(item.size + 1)
                .read_to_string(&mut raw)?;
            ensure!(item.hash == state::sha(&raw), "changed status journal");
            documents.insert(item.path.clone(), raw);
        }
        if let Some(receipt) = result {
            let raw = documents
                .get("result.json")
                .context("missing status receipt")?;
            let r: Value = serde_json::from_str(raw)?;
            ensure!(
                digest(raw.as_bytes()) == receipt.sha256
                    && r["operation"]["operation_id"] == id.to_string()
                    && r["operation"]["epoch"] == n
                    && r["epoch"] == n
                    && r["key"] == status_key(n)?
                    && r["authenticated_readback"] == true
                    && matches!(
                        r["schema"].as_str(),
                        Some(
                            "generation-supervisor-status-publication-v1"
                                | "generation-supervisor-status-retirement-v1"
                        )
                    ),
                "wrong status receipt"
            );
            let intent = Bound {
                path: path.join("intent.json"),
                sha256: state::sha(
                    documents
                        .get("intent.json")
                        .context("missing status intent")?,
                ),
            };
            ensure!(
                r["intent"] == json!(intent)
                    && intent
                        == serde_json::from_str::<Bound>(
                            documents
                                .get("request.json")
                                .context("missing status request")?
                        )?,
                "unbound status journal"
            );
        } else if let Some(proof) = refused.get(&id) {
            ensure!(
                documents.len() == proof.documents.len()
                    && documents
                        .iter()
                        .all(|(name, raw)| proof.documents.get(name) == Some(&state::sha(raw)))
                    && documents.contains_key("throttle-0.json")
                    && !documents.contains_key("result.json")
                    && !documents.contains_key("reply.json")
                    && !documents.contains_key("transport.json")
                    && !documents.contains_key("retry-transport.json"),
                "changed refused status journal"
            );
        } else {
            ensure!(
                documents.keys().all(|k| k == "intent.json"),
                "unresolved status request"
            );
        }
        if let Some(raw) = documents.get("intent.json") {
            let body: Value = serde_json::from_str(raw)?;
            ensure!(
                body["schema"] == "generation-supervisor-status-intent-v1"
                    && body["operation"]["operation_id"] == id.to_string()
                    && body["operation"]["epoch"] == n
                    && body["key"] == status_key(n)?,
                "wrong status intent"
            );
        }
        archive.journals.insert(
            id,
            Journal {
                manifest,
                documents,
            },
        );
    }
    Ok(archive)
}

fn clear(db: &State, n: u64, archive: &Archive, resuming: bool, until: i64) -> Result<()> {
    let root = private_root(&db.dir)?;
    if !archive.journals.is_empty() {
        let base = db.dir.join("status");
        private_dir(&base)?;
        let parent = open_dir(&root, "status")?;
        for (id, journal) in &archive.journals {
            journal_layout(&journal.manifest)?;
            // Only the controller uses its status journals. Its transaction
            // excludes new claims while each immutable directory is removed.
            db.transaction(|_| {
                fence(db, n, until)?;
                remove_manifest(
                    &parent,
                    &id.to_string(),
                    &journal.manifest,
                    resuming,
                    |_| Ok(()),
                    || Ok(()),
                )
            })?;
        }
        parent.sync_all()?;
    }
    if !archive.predecessors.is_empty() {
        let path = db.dir.join("status-predecessors");
        private_dir(&path)?;
        let directory = open_dir(&root, "status-predecessors")?;
        db.transaction(|_| {
            fence(db, n, until)?;
            for hash in &archive.predecessors {
                ensure!(lower_hex(hash, 64), "invalid predecessor digest");
                let name = format!("{hash}.json");
                if let Some(b) = existing(&path.join(&name))? {
                    ensure!(
                        b.sha256 == *hash
                            && stamp(&read_file(&directory, &name)?.metadata()?)
                                == stamp(&b.path.symlink_metadata()?),
                        "changed status predecessor"
                    );
                    fs::remove_file(format!("/proc/self/fd/{}/{}", directory.as_raw_fd(), name))?;
                }
            }
            directory.sync_all()?;
            Ok(())
        })?;
    }
    Ok(())
}

pub(crate) fn cleanup_landed_status(db: &State, n: u64, until: i64) -> Result<()> {
    if !status_cleanup_pending(db, n)? {
        return Ok(());
    }
    db.transaction(|_| fence(db, n, until))?;
    let prior: Option<(String, String)> = db
        .conn
        .query_row(
            "SELECT sha,data FROM evidence WHERE epoch=? AND kind=?",
            params![n, ARCHIVE],
            |row| Ok((row.get(0)?, row.get(1)?)),
        )
        .optional()?;
    let resuming = prior.is_some();
    let (hash, archive) = if let Some((hash, raw)) = prior {
        ensure!(
            digest(raw.as_bytes()) == hash,
            "changed archived status evidence"
        );
        (hash, serde_json::from_str(&raw)?)
    } else {
        let archive = capture(db, n)?;
        let hash = db.transaction(|c| {
            fence(db, n,until)?;
            let hash=state::evidence(c, n, ARCHIVE, &archive)?;
            ensure!(c.query_row::<bool,_,_>("SELECT EXISTS(SELECT 1 FROM evidence WHERE epoch=? AND kind=? AND sha=? AND data=?)",params![n,ARCHIVE,hash,serde_json::to_string(&archive)?],|r|r.get(0))?,"status evidence collision");
            Ok(hash)
        })?;
        (hash, archive)
    };
    clear(db, n, &archive, resuming, until)?;
    db.transaction(|c| {
        fence(db, n, until)?;
        state::evidence(c, n, "status_journals_removed", &hash)?;
        Ok(())
    })
}

#[cfg(test)]
mod tests {
    use super::super::tests::{controller, idle_plan, published};
    use super::*;
    use crate::r2::tests::{dest, tmp};

    fn land(db: &State, mut e: Epoch) -> Result<()> {
        e.status = None;
        e.phase = Phase::Landed;
        e.landed = Some(state::now());
        e.inventory = "ready-pair".into();
        state::put(&db.conn, "pause", &false)?;
        db.conn.execute(
            "INSERT INTO landings VALUES(?,?,?,'{}')",
            params![e.epoch, Uuid::new_v4().to_string(), e.landed],
        )?;
        db.save(&mut e, "landed")
    }

    #[test]
    fn missed_local_sample_does_not_stall_a_landing_until_full_inventory() -> Result<()> {
        let root = tmp();
        let db = controller(root.path(), "test")?;
        let t = state::now();
        db.conn.execute(
            "INSERT INTO plans VALUES(1,?,?)",
            params![t, serde_json::to_string(&idle_plan(t))?],
        )?;
        land(&db, db.epoch(253)?)?;
        for reason in [
            "unconfirmed current invocation",
            "storage root already owned",
        ] {
            state::put(&db.conn, "status_failures", &json!({"253":reason}))?;
            report(&db, &dest(), false)?;
        }
        state::put(
            &db.conn,
            "status_failures",
            &json!({"253":"unconfirmed remote status"}),
        )?;
        assert!(report(&db, &dest(), false).is_err());
        assert_eq!(
            state::get::<Value>(&db.conn, "status_failures")?.unwrap()["253"],
            "unconfirmed remote status"
        );
        Ok(())
    }

    #[test]
    fn refuses_pending_foreign_changed_and_unknown_documents() -> Result<()> {
        let root = tmp();
        let db = controller(root.path(), "test")?;
        let e = published(&db)?;
        let receipt = prior(&e)?.unwrap().receipt;
        let path = receipt.path.parent().unwrap();
        assert!(status_cleanup_pending(&db, 253)?);
        assert!(cleanup_landed_status(&db, 253, i64::MAX).is_err());
        land(&db, e)?;
        for (key, value) in [
            ("pending_status_253", json!(true)),
            ("orphan_status:253", json!(state::sha("request"))),
            ("status_failures", json!({"253":"open discrepancy"})),
        ] {
            state::put(&db.conn, key, &value)?;
            assert!(cleanup_landed_status(&db, 253, i64::MAX).is_err());
            state::put(
                &db.conn,
                key,
                &if key == "status_failures" {
                    json!({})
                } else {
                    Value::Null
                },
            )?;
        }
        assert!(!status_cleanup_pending(&db, 254)?);
        state::evidence(&db.conn, 254, "status_result", &receipt)?;
        land(&db, db.epoch(254)?)?;
        assert!(cleanup_landed_status(&db, 254, i64::MAX).is_err());
        for name in ["unknown.json", "throttle-0.json", "retry-2.json"] {
            let entry = path.join(name);
            if name.starts_with("retry") {
                fs::hard_link(&receipt.path, &entry)?;
            } else {
                std::os::unix::fs::symlink(&receipt.path, &entry)?;
            }
            assert!(cleanup_landed_status(&db, 253, i64::MAX).is_err());
            fs::remove_file(entry)?;
        }
        receipt.verify()?;
        fs::remove_file(path.join("request.json"))?;
        journal::commit(path, "request.json", b"{}")?;
        assert!(cleanup_landed_status(&db, 253, i64::MAX).is_err());
        receipt.verify()?;
        Ok(())
    }

    #[test]
    fn refused_repair_handoff_preserves_the_whole_request_chain() -> Result<()> {
        let root = tmp();
        let db = controller(root.path(), "test")?;
        let e = published(&db)?;
        let old = prior(&e)?.unwrap();
        let id = Uuid::new_v4();
        let dir = db.dir.join("status").join(id.to_string());
        state::private(&dir)?;
        let proof = mutation::tests::refused_handoff(&dir, &old)?;
        state::evidence(&db.conn, e.epoch, "status_refused", &proof)?;
        land(&db, e)?;
        let archived = capture(&db, 253)?;
        assert_eq!(archived.journals[&id].documents.len(), 5);
        journal::commit(&dir, "retry-transport.json", b"{}")?;
        assert!(capture(&db, 253).is_err());
        fs::remove_file(dir.join("retry-transport.json"))?;
        fs::remove_file(dir.join("throttle-1.json"))?;
        assert!(capture(&db, 253).is_err());
        Ok(())
    }

    #[test]
    fn archived_bytes_survive_partial_cleanup_restart_and_replacement() -> Result<()> {
        let root = tmp();
        let db = controller(root.path(), "test")?;
        let e = published(&db)?;
        let receipt = prior(&e)?.unwrap().receipt;
        let path = receipt.path.parent().unwrap();
        let op_id = path.file_name().unwrap().to_str().unwrap();
        let canceled = Uuid::new_v4();
        let mut op: StatusOperation = serde_json::from_value(
            serde_json::from_slice::<Value>(&receipt.read()?)?["operation"].clone(),
        )?;
        op.operation_id = canceled.to_string();
        state::evidence(&db.conn, 253, "status_unsent", &op)?;
        let empty = db.dir.join("status").join(canceled.to_string());
        state::private(&empty)?;
        let keep = db.dir.join("status").join(Uuid::new_v4().to_string());
        state::private(&keep)?;
        let live = journal::commit(&keep, "intent.json", br#"{"operation":{"epoch":254}}"#)?;
        let retry = journal::commit(path, "retry-2.json", br#"{"attempt":2}"#)?;
        let proof = export_predecessor(&db, &e)?;
        let mut incoming = e.clone();
        db.transaction(|_| import_predecessor(&db, &mut incoming, &proof))?;
        let carried = prior(&incoming)?.unwrap().receipt;
        land(&db, e)?;
        let plan = capture(&db, 253)?;
        db.transaction(|c| state::evidence(c, 253, ARCHIVE, &plan))?;
        fs::remove_file(&retry.path)?;
        let moved = db.dir.join("moved");
        fs::rename(path, &moved)?;
        state::private(path)?;
        assert!(cleanup_landed_status(&db, 253, i64::MAX).is_err());
        fs::remove_dir(path)?;
        fs::rename(&moved, path)?;
        drop(db);
        let db = controller(root.path(), "test")?;
        cleanup_landed_status(&db, 253, i64::MAX)?;
        cleanup_landed_status(&db, 253, i64::MAX)?;
        assert!(!status_cleanup_pending(&db, 253)?);
        assert!(!path.exists() && !empty.exists() && !carried.path.exists());
        live.verify()?;
        let raw: String = db.conn.query_row(
            "SELECT data FROM evidence WHERE epoch=253 AND kind=?",
            [ARCHIVE],
            |row| row.get(0),
        )?;
        let docs = &serde_json::from_str::<Value>(&raw)?["journals"][op_id]["documents"];
        assert_eq!(
            state::sha(docs["result.json"].as_str().unwrap()),
            receipt.sha256
        );
        assert_eq!(
            state::sha(docs["retry-2.json"].as_str().unwrap()),
            retry.sha256
        );
        Ok(())
    }

    #[test]
    fn first_pass_includes_old_unsent_intents_and_interrupted_writes() -> Result<()> {
        let root = tmp();
        let db = controller(root.path(), "test")?;
        let e = published(&db)?;
        let receipt = prior(&e)?.unwrap().receipt;
        let old_id = Uuid::new_v4();
        let path = db.dir.join("status").join(old_id.to_string());
        state::private(&path)?;
        let event = state::evidence(
            &db.conn,
            253,
            "status_event",
            &json!({
                "epoch":253,"campaign":db.config.id,"operation":Uuid::new_v4()
            }),
        )?;
        let intent = journal::commit(
            &path,
            "intent.json",
            &serde_json::to_vec(&json!({
                "schema":"generation-supervisor-status-intent-v1","key":status_key(253)?,
                "operation":{"epoch":253,"operation_id":old_id,"evidence_sha256":event}
            }))?,
        )?;
        let request = journal::commit(&path, "request.json", &serde_json::to_vec(&intent)?)?;
        land(&db, e)?;
        assert!(cleanup_landed_status(&db, 253, i64::MAX).is_err());
        receipt.verify()?;
        fs::remove_file(request.path)?;
        File::options()
            .write(true)
            .mode(0o600)
            .create_new(true)
            .open(path.join(format!(".pending-{}", Uuid::new_v4())))?;
        let unrelated = db.dir.join("status").join(Uuid::new_v4().to_string());
        state::private(&unrelated)?;
        let foreign = journal::commit(&unrelated, "intent.json", b"{invalid")?;
        cleanup_landed_status(&db, 253, i64::MAX)?;
        assert!(!status_cleanup_pending(&db, 253)?);
        assert!(!path.exists() && !receipt.path.parent().unwrap().exists());
        foreign.verify()?;
        Ok(())
    }
}
