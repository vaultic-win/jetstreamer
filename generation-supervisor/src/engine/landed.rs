//! Local retirement follows a committed, verified landing. The landing and
//! storage rows are the queue, including after a crash between any two writes.
use super::*;
pub(super) mod compact;
mod finish;
pub(crate) mod held;
mod operations;
mod superseded;
pub(super) use superseded::interrupted_attempt;
mod tail;
pub(super) use operations::{delivery_drain, prepare_agave_cache, saved_batch};
pub use tail::explain_private_tail;
mod delivery;

pub(super) enum Job {
    Output(u64),
    Imports(u64, Option<r2::Bound>),
}

pub(super) fn next(db: &State, cfg: &Config) -> Result<Option<Job>> {
    if let Some(n) = pending(db, &cfg.assigned)? {
        return Ok(Some(Job::Output(n)));
    }
    if let Some(n) = superseded::pending(db, &cfg.assigned)? {
        return Ok(Some(Job::Output(n)));
    }
    if let Some(job) = held::pending_imports(db, &cfg.assigned, &cfg.existing_proofs)? {
        return Ok(Some(job));
    }
    if let Some(n) = finish::pending(db, &cfg.assigned)? {
        return Ok(Some(Job::Output(n)));
    }
    Ok(compact::pending(db, &cfg.assigned)?.map(Job::Output))
}

pub(super) fn pending(db: &State, assigned: &BTreeSet<u64>) -> Result<Option<u64>> {
    let mut q = db.conn.prepare(
        "SELECT l.epoch FROM landings l JOIN epochs e USING(epoch)
         JOIN storage_artifacts a ON a.id=json_extract(e.data,'$.artifacts[2]')
         WHERE a.node=? AND json_extract(a.data,'$.phase') != 'Removed'
           AND json_extract(e.data,'$.status') IS NULL
           AND json_extract(e.data,'$.held')=0 AND json_extract(e.data,'$.imported')=0
         ORDER BY l.at, l.epoch",
    )?;
    for row in q.query_map([&db.config.node], |r| r.get::<_, u64>(0))? {
        let n = row?;
        if assigned.contains(&n)
            && get::<i64>(&db.conn, &format!("retire_after:{n}"))?.unwrap_or_default() <= now()
            && status_clear(&db.conn, n)?
            && (!db.config.track_tip
                || get::<Value>(&db.conn, &format!("live_archive:{n}"))?.is_none()
                || get::<Value>(&db.conn, &format!("comparison:{n}"))?
                    .is_some_and(|v| v["matches"] == true))
        {
            return Ok(Some(n));
        }
    }
    Ok(None)
}

fn status_clear(c: &Connection, n: u64) -> Result<bool> {
    Ok(!status_pending(c, n)?
        && !get::<BTreeMap<u64, String>>(c, "status_failures")?.is_some_and(|v| v.contains_key(&n)))
}

pub(super) fn eligible(c: &Connection, n: u64, id: Uuid, hash: &str) -> Result<Epoch> {
    let (state, stored, at): (String, String, i64) = c.query_row(
        "SELECT e.data,l.proof,l.at FROM epochs e JOIN landings l USING(epoch) WHERE e.epoch=?",
        [n],
        |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)),
    )?;
    let e: Epoch = serde_json::from_str(&state)?;
    ensure!(
        e.epoch == n
            && e.phase == Phase::Landed
            && e.landed == Some(at)
            && !e.imported
            && !e.held
            && e.inventory == "ready-pair"
            && e.status.is_none()
            && e.operation.is_none()
            && e.owner.is_none()
            && e.artifacts.len() == 3
            && e.artifacts[2] == id
            && sha(stored) == hash
            && status_clear(c, n)?
            && !c.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE epoch=? AND result IS NULL)",
                [n],
                |r| r.get(0)
            )?
            && get::<String>(c, &format!("cleanup:{n}:{}", e.attempt))?.is_some(),
        "unconfirmed archive release"
    );
    Ok(e)
}

type Inspect<'a> = dyn Fn(u64) -> Result<r2::Observation> + 'a;

pub(crate) struct Permit<'a> {
    pub(super) db: &'a State,
    authority: Option<&'a routes::Fence>,
    destination: &'a r2::Destination,
    pub(super) until: i64,
    inspect: &'a Inspect<'a>,
    pub(crate) id: Uuid,
    pub(crate) creator: String,
    pub(crate) archive: replay::Archive,
    pub(crate) proof: String,
    pub(crate) links: [String; 2],
    pub(crate) tail: Option<tail::Checked>,
    delivery: Value,
}

impl Permit<'_> {
    pub(super) fn release(&self) -> Result<Release> {
        let release = self
            .authority
            .context("missing live cleanup authority")?
            .release(self.db)?;
        ensure!(
            release.destination == *self.destination
                && release.valid_until == self.until
                && release.exclusive.contains(&self.archive.epoch),
            "wrong live retirement release"
        );
        Ok(release)
    }

    pub(crate) fn fence(&self) -> Result<()> {
        let c = &self.db.conn;
        let n = self.archive.epoch;
        ensure!(
            now() < self.until
                && !self.db.paused()?
                && get::<String>(c, "mode")?.as_deref() == Some("execute")
                && !Intake::load(c, &self.db.config)?
                    .transferred
                    .contains_key(&n)
                && get::<String>(c, "destination")?
                    == Some(sha(serde_json::to_vec(self.destination)?)),
            "archive cleanup inactive or lease changed"
        );
        let e = eligible(c, n, self.id, &self.proof)?;
        ensure!(
            self.creator == format!("e{n}-a{}", e.attempt)
                && e.archive_bytes == self.archive.bytes
                && e.private_tail.map(|t| t.through) == self.tail.as_ref().map(|p| p.local.epoch)
                && get::<replay::Archive>(c, &format!("archive:{n}"))?.as_ref()
                    == Some(&self.archive),
            "producer binding changed"
        );
        if let Some(tail) = &self.tail {
            let authority = self
                .authority
                .context("private cleanup needs a live release")?;
            tail.fence(self.db, authority, self.destination)?;
            held::idle(self.db, &e)?;
            let pin = tail.obsolete.as_ref();
            let release = self.release()?;
            ensure!(
                release
                    .private_tail_obsolete_sha256
                    .as_ref()
                    .is_none_or(|p| Some(p) == pin)
                    && !release.exclusive.contains(&(n + 1)),
                "obsolete private member authorization changed"
            );
        }
        Ok(())
    }

    // Use this epoch's signed observation after the potentially long disk
    // scan. It must never advance the age of the whole campaign inventory.
    pub(crate) fn confirm(&self, resuming: bool) -> Result<()> {
        self.fence()?;
        let c = &self.db.conn;
        let n = self.archive.epoch;
        ensure!(
            self.links
                == links(
                    c,
                    &self.delivery,
                    &self.archive,
                    &self.proof,
                    self.tail.as_ref()
                )?,
            "changed archive boundary"
        );
        if let Some(tail) = &self.tail {
            tail.inspect(self.inspect, self.destination)?;
        }
        let observed = (self.inspect)(n)?;
        ensure!(
            observed.destination == *self.destination
                && observed.status.is_none()
                && self.delivery["pair"] == json!(observed.pair),
            "R2 archive, marker or status changed before local removal"
        );
        // All three remote reads can outlast a grant or a paired inventory.
        if let Some(tail) = &self.tail {
            let checked = tail::resolve(
                self.db,
                &self.db.epoch(n)?,
                &self.archive,
                resuming,
                tail.obsolete.as_deref(),
            )?;
            ensure!(*tail == checked, "private batch or peer evidence changed");
        }
        self.fence()?;
        evidence(
            c,
            n,
            "landing_rechecked",
            &json!({"artifact":self.id,"delivery":self.proof,
            "links":self.links,"observed":observed,"tail":self.tail}),
        )?;
        Ok(())
    }
}

fn links(
    c: &Connection,
    delivery: &Value,
    archive: &replay::Archive,
    hash: &str,
    tail: Option<&tail::Checked>,
) -> Result<[String; 2]> {
    let n = archive.epoch;
    let endpoint = r2::checked_saved(c, delivery, n, Some(&archive.path))?;
    ensure!(
        endpoint["terminal_slot"] == archive.terminal_slot
            && endpoint["terminal_blockhash"] == archive.terminal_blockhash
            && delivery["archive_sha256"] == archive.sha256
            && delivery["pair"]["archive"]["length"] == archive.bytes,
        "reader disagrees with local archive"
    );
    verified_links_with(c, delivery, &endpoint, n, hash, tail)
}

fn verified_links(
    c: &Connection,
    delivery: &Value,
    endpoint: &Value,
    n: u64,
    hash: &str,
) -> Result<[String; 2]> {
    verified_links_with(c, delivery, endpoint, n, hash, None)
}

fn verified_links_with(
    c: &Connection,
    delivery: &Value,
    endpoint: &Value,
    n: u64,
    hash: &str,
    tail: Option<&tail::Checked>,
) -> Result<[String; 2]> {
    let (left, right) = landing_links::finalized(endpoint, n)?;
    let side = |first: u64, link: Option<Value>| -> Result<String> {
        // A contradictory qualified neighbor is a veto even with a complete
        // set of independently captured finalized block headers.
        let peer = peer_link(c, first, first + 1, Some((delivery, endpoint)))?;
        if let Some(link) = link {
            evidence(
                c,
                n,
                "finalized_boundary",
                &json!({"delivery":hash,"link":link}),
            )
        } else {
            let cut = get::<i64>(c, "inventory_at")?.context("no adjacent delivery inventory")?;
            ensure!(
                (0..1800).contains(&(now() - cut)),
                "stale adjacent delivery inventory"
            );
            if peer.is_none()
                && first == n
                && let Some(tail) = tail
            {
                // Only the local private-output permit has checked this
                // independent successor and both sides of the cohort.
                let link = &tail.boundaries[0];
                ensure!(
                    link["left"] == n
                        && link["right"] == n + 1
                        && link["edge"] == compact::edge(endpoint, "terminal")?,
                    "unrelated private boundary"
                );
                return evidence(c, n, "boundary", link);
            }
            peer.with_context(|| format!("missing finalized link {first}/{}", first + 1))
        }
    };
    Ok([side(n - 1, left)?, side(n, right)?])
}

#[cfg(test)]
fn retire(
    db: &State,
    storage: &Store<'_>,
    n: u64,
    destination: &r2::Destination,
    until: i64,
    inspect: &Inspect<'_>,
) -> Result<()> {
    retire_bound(db, storage, n, destination, until, None, inspect)
}
fn retire_bound(
    db: &State,
    storage: &Store<'_>,
    n: u64,
    destination: &r2::Destination,
    until: i64,
    authority: Option<&routes::Fence>,
    inspect: &Inspect<'_>,
) -> Result<()> {
    let c = &db.conn;
    let e = db.epoch(n)?;
    let id = *e.artifacts.get(2).context("missing output registration")?;
    let raw: String = c.query_row("SELECT proof FROM landings WHERE epoch=?", [n], |row| {
        row.get(0)
    })?;
    let proof = sha(&raw);
    eligible(c, n, id, &proof)?;
    let removed = superseded::output_removed(c, id)?;
    let delivery: Value = serde_json::from_str(&raw)?;
    let archive =
        get::<replay::Archive>(c, &format!("archive:{n}"))?.context("missing producer proof")?;
    ensure!(
        archive.epoch == n
            && delivery["destination"] == json!(destination)
            && archive.path == storage.landing_path(id)?.join(r2::archive_key(n)?),
        "wrong landing destination or producer path"
    );
    let tail = if e.private_tail.is_some() {
        let approval = authority
            .map(|f| f.release(db))
            .transpose()?
            .and_then(|r| r.private_tail_obsolete_sha256);
        Some(tail::resolve(
            db,
            &e,
            &archive,
            removed || storage.removing(id)?,
            approval.as_deref(),
        )?)
    } else {
        None
    };
    let links = links(c, &delivery, &archive, &proof, tail.as_ref())?;
    let permit = Permit {
        db,
        authority,
        destination,
        until,
        inspect,
        id,
        creator: format!("e{n}-a{}", e.attempt),
        archive,
        proof,
        links,
        tail,
        delivery,
    };
    permit.fence()?;
    if !removed {
        operations::preflight_delivery(db, &permit)?;
        if e.profile == stream::PROFILE || get::<Value>(c, &format!("live_archive:{n}"))?.is_some()
        {
            super::live_retire::retire(&permit)?;
        }
        return storage.retire_landed(&permit);
    }
    if c.query_row::<bool, _, _>(
        "SELECT EXISTS(SELECT 1 FROM evidence WHERE epoch=? AND kind='local_cleanup_complete')",
        [n],
        |r| r.get(0),
    )? {
        return compact::run(db, storage, &permit);
    }
    if superseded::retire_batch(db, storage, &permit)? {
        return Ok(());
    }
    diagnostic::cleanup::accounts::landed(db, &permit)?;
    if finish::ready(db, n)? {
        finish::clean(db, storage, &permit)?;
    }
    Ok(())
}

pub(crate) fn local_mutation_lock() -> Result<File> {
    let root = PathBuf::from(std::env::var_os("HOME").context("missing home")?)
        .join(".jetstreamer-private/r2-receipts");
    private(&root)?;
    let mutation =
        lock(&root.join("local-mutation.lock")).context("local mutation lock unavailable")?;
    let m = mutation.metadata()?;
    ensure!(
        m.is_file()
            && m.nlink() == 1
            && m.uid() == unsafe { libc::geteuid() }
            && m.mode() & 0o077 == 0,
        "unsafe local mutation lock"
    );
    Ok(mutation)
}

pub(super) fn collect(
    db: &State,
    job: Job,
    authority: &routes::Fence,
    destination: &r2::Destination,
    until: i64,
) -> Result<()> {
    let n = match &job {
        Job::Output(n) | Job::Imports(n, _) => *n,
    };
    let result = (|| {
        let client = r2::LiveR2::from_env(destination)?;
        let storage = store(db)?;
        let _mutation = local_mutation_lock()?;
        match &job {
            Job::Output(_) => retire_bound(
                db,
                &storage,
                n,
                destination,
                until,
                Some(authority),
                &|epoch| client.inspect(epoch),
            ),
            Job::Imports(_, prior) => held::retire(
                db,
                &storage,
                n,
                destination,
                until,
                prior.as_ref(),
                &|epoch| client.inspect(epoch),
            ),
        }
    })();
    // A held private tail, unavailable login or busy consumer must not
    // monopolize maintenance or prevent retirement of another epoch.
    db.transaction(|c| {
        let reason = result.as_ref().err().map(|e| e.to_string());
        match job {
            Job::Output(_) => {
                let epoch = db.epoch(n)?;
                // A completed metadata sweep has already removed the artifact
                // and its retry keys in the same transaction as the done row.
                if result.is_ok() && epoch.phase == Phase::Landed && epoch.artifacts.is_empty() {
                    return Ok(());
                }
                let id = epoch.artifacts.get(2).context("missing output binding")?;
                c.execute(
                    "UPDATE storage_artifacts SET blocker=? WHERE id=?
                     AND json_extract(data,'$.phase')!='Removed'",
                    params![reason, id.to_string()],
                )?;
            }
            Job::Imports(_, _) => {
                c.execute(
                    "UPDATE storage_artifacts SET blocker=? WHERE node=? AND json_extract(data,'$.epoch')=?
                     AND json_extract(data,'$.phase') IN ('Retained','Removing')
                     AND (json_extract(data,'$.creator') GLOB 'held-jets-*'
                       OR json_extract(data,'$.creator') GLOB 'held-inputs-*')",
                    params![reason, db.config.node, n],
                )?;
            }
        }
        let retry = if reason.is_some() { now() + 60 } else { 0 };
        put(c, &format!("retire_after:{n}"), &retry)?;
        gate(c, &format!("retirement:{n}"), result)?;
        Ok(())
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use tempfile::TempDir;
    const N: u64 = 296;
    mod compaction;

    struct Fixture {
        _root: TempDir,
        state: State,
        output: PathBuf,
        observed: r2::Observation,
        proof: Value,
    }
    impl Fixture {
        fn new() -> Result<Self> {
            Self::before_replay(|_, _| Ok(()))
        }
        fn before_replay(setup: impl FnOnce(&State, &Path) -> Result<()>) -> Result<Self> {
            let root = tempfile::tempdir()?;
            let db = State::open(
                &root.path().join("state"),
                Some(Campaign::new(node()?, N, N, root.path().join("data"))?),
                true,
            )?;
            setup(&db, root.path())?;
            let mut e = db.epoch(N)?;
            e.transition(Phase::Planned, "test")?;
            allocate(&db, &mut e)?;
            let output = store(&db)?.path(e.artifacts[2])?;
            let proof = r2::test_landing(root.path(), &output)?;
            let observed = r2::Observation {
                destination: serde_json::from_value(proof["destination"].clone())?,
                pair: serde_json::from_value(proof["pair"].clone())?,
                status: None,
            };
            let path = output.join(r2::archive_key(N)?);
            let m = fs::metadata(&path)?;
            let archive = replay::Archive {
                epoch: N,
                path,
                bytes: m.len(),
                sha256: proof["archive_sha256"].as_str().unwrap().into(),
                identity: (&m).into(),
                transaction_id: "test".into(),
                receipt: serde_json::from_value(proof["receipt"].clone())?,
                terminal_slot: (N + 1) * 432000 - 1,
                terminal_blockhash: bs58::encode([4; 32]).into_string(),
                manifest_fingerprint: sha("fixture"),
            };
            let c = &db.conn;
            put(c, "archive:296", &archive)?;
            put(c, "cleanup:296:1", &sha("terminal"))?;
            put(c, "mode", &"execute")?;
            put(c, "pause", &false)?;
            put(
                c,
                "destination",
                &sha(serde_json::to_vec(&observed.destination)?),
            )?;
            let mut old = observed.clone();
            old.pair.archive = None;
            old.pair.checksum = None;
            put(c, "inventory", &[old])?;
            put(c, "inventory_at", &1)?;
            let at = now();
            c.execute(
                "INSERT INTO landings VALUES(296,'receipt',?,?)",
                params![at, proof.to_string()],
            )?;
            e.phase = Phase::Landed;
            e.inventory = "ready-pair".into();
            e.archive_bytes = m.len();
            e.landed = Some(at);
            db.save(&mut e, "completed")?;
            Ok(Self {
                _root: root,
                state: db,
                output,
                observed,
                proof,
            })
        }
        fn due(&self) -> Result<bool> {
            Ok(pending(&self.state, &[N].into())? == Some(N))
        }
        fn run(&self, inspect: &Inspect<'_>) -> Result<()> {
            let mut storage = store(&self.state)?;
            storage.probe = Some(|_| Ok(()));
            retire(
                &self.state,
                &storage,
                N,
                &self.observed.destination,
                now() + 120,
                inspect,
            )
        }
    }

    #[test]
    fn retained_import_follows_managed_output_only_after_its_verified_retirement() -> Result<()> {
        let mut originals = Vec::new();
        let f = Fixture::before_replay(|db, root| {
            originals = held::tests::import(db, root, true)?;
            let mut e = db.epoch(N)?;
            e.held = false;
            e.imported = false;
            e.phase = Phase::Reconcile;
            db.save(&mut e, "new replay")
        })?;
        let db = &f.state;
        held::tests::inventory(db, &f.observed)?;
        let run = || {
            let mut s = store(db)?;
            s.probe = Some(|_| Ok(()));
            held::retire(
                db,
                &s,
                N,
                &f.observed.destination,
                now() + 120,
                None,
                &|_| Ok(f.observed.clone()),
            )
        };
        assert!(run().is_err());
        f.run(&|_| Ok(f.observed.clone()))?;
        assert!(originals.iter().all(|p| p.exists()));
        assert!(run().is_err()); // snapshot and cache still have a replay pin
        {
            let s = store(db)?;
            for &id in &db.epoch(N)?.artifacts[..2] {
                s.close(id)?;
                s.release(id, "e296-a1")?;
            }
        }
        run()?;
        assert!(originals.iter().all(|p| !p.exists()));
        Ok(())
    }

    fn finish_artifacts(f: &Fixture) -> Result<()> {
        f.run(&|_| Ok(f.observed.clone()))?;
        assert!(!f.output.exists());
        let db = &f.state;
        assert!(finish::pending(db, &[N].into())?.is_none());
        let mut s = store(db)?;
        s.probe = Some(|_| Ok(()));
        for &id in &db.epoch(N)?.artifacts[..2] {
            s.close(id)?;
            for gate in [Gate::Drained, Gate::NoStagedUsers, Gate::Obsolete] {
                s.prove(id, gate, &sha("terminal"))?;
            }
            s.release(id, "e296-a1")?;
        }
        s.sweep()?;
        assert_eq!(finish::pending(db, &[N].into())?, Some(N));
        Ok(())
    }

    #[test]
    fn completed_landing_retires_epoch_root_and_survives_lost_completion() -> Result<()> {
        let f = Fixture::new()?;
        let db = &f.state;
        let parent = f.output.parent().unwrap();
        finish_artifacts(&f)?;
        assert!(parent.exists());
        assert!(finish::pending(db, &[N].into())? == Some(N));
        let marker = parent.join("not-ours");
        fs::write(&marker, b"foreign")?;
        assert!(f.run(&|_| Ok(f.observed.clone())).is_err());
        assert!(marker.exists());
        fs::remove_file(marker)?;
        let mut missing = f.observed.clone();
        missing.pair.archive = None;
        assert!(f.run(&|_| Ok(missing.clone())).is_err());
        assert!(parent.exists());
        f.run(&|_| Ok(f.observed.clone()))?;
        assert!(!parent.exists());
        assert!(finish::pending(db, &[N].into())?.is_none());
        assert_eq!(
            db.conn.execute(
                "DELETE FROM evidence WHERE epoch=? AND kind='local_cleanup_complete'",
                [N]
            )?,
            1
        );
        assert!(finish::pending(db, &[N].into())?.is_some());
        f.run(&|_| Ok(f.observed.clone()))?;
        assert!(finish::pending(db, &[N].into())?.is_none());
        r2::checked_boundary(&f.proof, N)?;
        store(db)?.sweep()?;
        Ok(())
    }

    #[test]
    fn unconfirmed_parent_disappearance_and_pending_agent_hold_completion() -> Result<()> {
        let f = Fixture::new()?;
        let db = &f.state;
        finish_artifacts(&f)?;
        db.conn
            .execute("INSERT INTO tickets VALUES ('repair',?,'x','{}',NULL)", [N])?;
        assert!(finish::pending(db, &[N].into())?.is_none());
        db.conn.execute("UPDATE tickets SET result='{}'", [])?;
        fs::remove_dir(f.output.parent().unwrap())?;
        assert!(f.run(&|_| Ok(f.observed.clone())).is_err());
        assert!(finish::pending(db, &[N].into())?.is_some());
        Ok(())
    }
    #[test]
    fn cleanup_preempts_inventory_and_preserves_readback_receipts() -> Result<()> {
        let f = Fixture::new()?;
        let db = &f.state;
        for n in [N - 1, N] {
            let dir = f.output.join(format!("compact-indexes/{n}"));
            private(&dir)?;
            let name = format!(
                "epoch-{n}-bafyrei{}-mainnet-slot-to-cid.index",
                "a".repeat(52)
            );
            fs::write(dir.join(name), b"compact")?;
        }
        assert!(f.due()?);
        assert_eq!(pending(db, &BTreeSet::new())?, None);
        f.run(&|n| {
            assert_eq!(n, N);
            Ok(f.observed.clone())
        })?;
        assert!(!f.output.exists());
        assert!(!f.due()?);
        assert_eq!(get::<i64>(&db.conn, "inventory_at")?, Some(1));
        assert!(
            get::<Vec<r2::Observation>>(&db.conn, "inventory")?.unwrap()[0]
                .pair
                .archive
                .is_none()
        );
        assert_eq!(
            db.conn.query_row(
                "SELECT count(*) FROM evidence WHERE kind='finalized_boundary'",
                [],
                |r| r.get::<_, u64>(0)
            )?,
            2
        );
        assert_eq!(db.epoch(N)?.phase, Phase::Landed);
        r2::checked_boundary(&f.proof, N)?;
        Ok(())
    }

    #[test]
    fn foreign_pair_missing_marker_or_pending_status_holds_both_files() -> Result<()> {
        let f = Fixture::new()?;
        let c = &f.state.conn;
        for (key, value) in [
            ("pending_status_296", json!({"intent":true})),
            ("orphan_status:296", json!(sha("unconfirmed delete"))),
            ("status_failures", json!({"296":"uncertain"})),
        ] {
            put(c, key, &value)?;
            assert!(!f.due()?);
            assert!(f.run(&|_| panic!()).is_err());
            c.execute("DELETE FROM settings WHERE k=?", [key])?;
        }
        assert!(f.due()?);
        for case in 0..5 {
            let mut next = f.observed.clone();
            match case {
                0 => next.pair.checksum = None,
                1 => next.pair.archive = None,
                2 => next.pair.archive.as_mut().unwrap().etag = "changed".into(),
                3 => next.destination.account = "2".repeat(32),
                _ => next.status = next.pair.checksum.clone(),
            }
            let err = f.run(&|_| Ok(next.clone())).unwrap_err();
            assert!(err.to_string().contains("marker or status"), "{err}");
            store(&f.state)?.sweep()?;
            assert!(f.output.join("epoch-296.jet").is_file());
            assert!(f.output.join("epoch-296.jet.sha256").is_file());
        }
        f.run(&|_| Ok(f.observed.clone()))?;
        assert!(!f.output.exists());
        Ok(())
    }

    #[test]
    fn interrupted_cleanup_requires_fresh_pair_and_intact_remainder() -> Result<()> {
        use std::cell::Cell;
        thread_local! { static CALLS:Cell<i32>=const {Cell::new(0)}; }
        let mut f = Fixture::new()?;
        {
            let mut s = store(&f.state)?;
            s.probe = Some(|_| {
                ensure!(CALLS.replace(1) == 0, "interrupted after intent");
                Ok(())
            });
            let result = retire(
                &f.state,
                &s,
                N,
                &f.observed.destination,
                now() + 120,
                &|_| Ok(f.observed.clone()),
            );
            assert_eq!(result.unwrap_err().to_string(), "interrupted after intent");
            assert!(s.removing(f.state.epoch(N)?.artifacts[2])?);
        }
        fs::remove_file(f.output.join("epoch-296.jet.sha256"))?;
        drop(f.state);
        f.state = State::open(&f._root.path().join("state"), None, true)?;
        assert!(f.due()?);
        store(&f.state)?.sweep()?;
        let path = f.output.join("epoch-296.jet");
        assert!(path.exists());
        put(&f.state.conn, "pause", &false)?;
        put(&f.state.conn, "mode", &"execute")?;
        assert!(f.run(&|_| bail!("offline")).is_err());
        assert!(path.exists());
        f.run(&|_| Ok(f.observed.clone()))?;
        assert!(!f.output.exists());
        Ok(())
    }

    #[test]
    fn provenance_and_consumer_gates_apply_before_retirement() -> Result<()> {
        let f = Fixture::new()?;
        let db = &f.state;
        let mut e = db.epoch(N)?;
        e.imported = true;
        db.save(&mut e, "import")?;
        assert!(!f.due()?);
        assert!(f.run(&|_| panic!()).is_err());
        e.imported = false;
        e.held = true;
        db.save(&mut e, "hold")?;
        assert!(!f.due()?);
        e.held = false;
        db.save(&mut e, "clear")?;
        put(&db.conn, "pause", &true)?;
        assert!(f.run(&|_| panic!()).is_err());
        put(&db.conn, "pause", &false)?;
        store(db)?.pin(e.artifacts[2], "pending-reader")?;
        assert!(f.run(&|_| panic!()).is_err());
        store(db)?.release(e.artifacts[2], "pending-reader")?;
        let archive = f.output.join("epoch-296.jet");
        fs::rename(&archive, f._root.path().join("original"))?;
        fs::write(&archive, b"example bytes")?;
        assert!(f.run(&|_| panic!()).is_err());
        assert!(archive.exists());
        Ok(())
    }

    #[test]
    fn no_retirement_from_unreadable_evidence_or_a_different_producer() -> Result<()> {
        let f = Fixture::new()?;
        assert!(
            r2::checked_output(
                &f.proof,
                N,
                Some(&f._root.path().join("other/epoch-296.jet"))
            )
            .is_err()
        );
        let receipt = Path::new(f.proof["receipt"]["path"].as_str().unwrap());
        fs::rename(receipt, f._root.path().join("missing"))?;
        assert!(f.run(&|_| panic!()).is_err());
        assert!(f.output.join("epoch-296.jet").exists());
        Ok(())
    }

    #[test]
    fn unexpected_output_survives_and_lease_rechecked_after_readback() -> Result<()> {
        let f = Fixture::new()?;
        fs::write(f.output.join("epoch-297.jet"), b"private tail")?;
        assert!(f.run(&|_| panic!()).is_err());
        assert!(f.output.join("epoch-297.jet").exists());
        let g = Fixture::new()?;
        let err = g
            .run(&|_| {
                put(&g.state.conn, "pause", &true)?;
                Ok(g.observed.clone())
            })
            .unwrap_err();
        assert!(err.to_string().contains("inactive"));
        assert!(g.output.join("epoch-296.jet").exists());
        Ok(())
    }
}
