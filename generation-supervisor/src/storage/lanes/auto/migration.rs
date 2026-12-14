//! One-time, local, reversible relocation. No R2 operations, copies or
//! deletion. Only an exact, committed relocation can enter normal rotation.
use super::*;

const KEY: &str = "legacy_lane_import:";

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Record {
    campaign: Uuid,
    cut: String,
    source: BTreeMap<String, String>,
    pub(super) epoch: u64,
    pub(super) kind: Kind,
    original: PathBuf,
    original_parent: Identity,
    pub(super) target_parent: Identity,
    manifest: Manifest,
    relocated_metadata: Option<String>,
    pub(super) complete: bool,
}

impl Record {
    pub(super) fn bound_to(&self, release: &Offload, source: &BTreeMap<String, String>) -> bool {
        self.complete
            && self.cut == release.cut
            && self.campaign == release.campaign
            && source == &self.source
    }
    pub(super) fn name(&self) -> Result<String> {
        let key =
            serde_json::to_vec(&(SCHEMA, self.campaign, &self.cut, self.epoch, &self.original))?;
        Ok(format!("legacy-{}", stable_id(&key)))
    }
    pub(super) fn destination(&self, root: &Path) -> Result<PathBuf> {
        Ok(root
            .join(format!("epoch-{}", self.epoch))
            .join(self.name()?))
    }
    pub(super) fn verify_after(&self, actual: &Manifest) -> Result<()> {
        ensure!(
            actual.same_relocated_metadata(&self.manifest)
                && if self.complete {
                    self.relocated_metadata.as_ref() == Some(&actual.digest()?)
                } else {
                    self.relocated_metadata.is_none()
                },
            "relocated metadata or identity changed"
        );
        Ok(())
    }
    fn key(&self) -> Result<String> {
        Ok(format!("{KEY}{}", self.name()?))
    }
    fn persist(&self, db: &State) -> Result<()> {
        db.transaction(|c| {
            let key = self.key()?;
            let prior = state::get::<Record>(c, &key)?;
            let mut pending = self.clone();
            pending.complete = false;
            pending.relocated_metadata = None;
            ensure!(
                if self.complete {
                    serde_json::to_value(prior)? == serde_json::to_value(pending)?
                } else {
                    prior.is_none()
                },
                "conflicting migration record"
            );
            state::put(c, &key, self)?;
            state::event(
                c,
                Some(self.epoch),
                if self.complete {
                    "legacy_input_relocated"
                } else {
                    "legacy_input_move_intent"
                },
                &json!({"source":self.original,"destination":self.destination(&db.config.root)?,
                    "metadata_sha256":self.manifest.digest()?,"relocated_metadata_sha256":self.relocated_metadata,
                    "content_verified":false,"record":key}),
            )
        })
    }
}

pub(super) fn check_record(
    c: &Connection,
    root: &Path,
    registration: &Registration,
    auth: &Custody,
) -> Result<()> {
    let path = &registration.input.directory;
    let name = path
        .file_name()
        .and_then(|n| n.to_str())
        .context("missing import name")?;
    let hash: String = c.query_row(
        "SELECT v FROM settings WHERE k=?",
        [format!("{KEY}{name}")],
        |r| r.get(0),
    )?;
    ensure!(
        state::sha(&hash) == auth.migration
            && path.parent()
                == Some(
                    root.join(format!("epoch-{}", registration.input.epoch))
                        .as_path()
                ),
        "replaced import record"
    );
    Ok(())
}

pub(super) fn records(c: &Connection) -> Result<Vec<Record>> {
    let mut query =
        c.prepare("SELECT k,v FROM settings WHERE k GLOB 'legacy_lane_import:*' ORDER BY k")?;
    let mut rows = query.query([])?;
    let mut result = Vec::new();
    while let Some(row) = rows.next()? {
        let record: Record = serde_json::from_str(&row.get::<_, String>(1)?)?;
        ensure!(
            record.key()? == row.get::<_, String>(0)?,
            "wrong import key"
        );
        result.push(record);
    }
    Ok(result)
}

fn guard(db: &State, release: &Offload, sudo_read: bool) -> Result<()> {
    release.validate(db)?;
    ensure!(
        release.automatic() && db.paused()?,
        "pause before automatic migration"
    );
    // Opening the writer increments the controller generation. A previous
    // missing-owner observation cannot authorize a move in this generation.
    if db.epochs()?.iter().any(|e| {
        e.operation.is_none()
            && e.owner
                .as_ref()
                .is_some_and(|o| !o.remote && !crate::legacy_exit::idle_claim(db, e))
    }) {
        crate::engine::reconcile_legacy(db, sudo_read)?;
    }
    ensure!(
        db.paused()?
            && crate::repair::active(db) == 0
            && db.epochs()?.iter().all(|e| e.operation.is_none()
                && !e
                    .owner
                    .as_ref()
                    .is_some_and(|o| !o.remote && !crate::legacy_exit::idle_claim(db, e)))
            && !db.conn.query_row(
                "SELECT EXISTS(SELECT 1 FROM effects WHERE result IS NULL)",
                [],
                |r| r.get::<_, bool>(0)
            )?,
        "pause and drain current work before migration"
    );
    Ok(())
}

impl Store<'_> {
    fn migration_census(&self, path: &Path, m: &Manifest) -> Result<()> {
        #[cfg(test)]
        if let Some(probe) = self.probe {
            return probe(path);
        }
        local::check_lane_processes(path, m, false)
    }
    fn prepare_record(
        &self,
        db: &State,
        release: &Offload,
        item: &Candidate,
        apply: bool,
        sudo_read: bool,
    ) -> Result<Value> {
        let e = db.epoch(item.epoch)?;
        let (source, inv) = evidence(self.db, &e, &release.cut)?;
        ensure!(
            policy::intent(db, &e, now())? == policy::Intent::Offload,
            "work reserved locally"
        );
        let (parent, name) = anchors(db, &item.path)?;
        let manifest = local::portable_metadata(&parent, &name)?;
        allowed(&manifest, &inv, item.kind, false)?;
        self.migration_census(&item.path, &manifest)?;
        ensure!(
            local::portable_metadata(&parent, &name)? == manifest,
            "candidate changed during census"
        );
        let epoch_dir = format!("epoch-{}", item.epoch);
        let exists = local::present(&self.lock, &epoch_dir)?;
        let mut record = Record {
            campaign: release.campaign,
            cut: release.cut.clone(),
            source,
            epoch: item.epoch,
            kind: item.kind,
            original: item.path.clone(),
            original_parent: local::identity(&parent)?,
            target_parent: local::identity(&self.lock)?,
            manifest,
            relocated_metadata: None,
            complete: false,
        };
        let dest = record.destination(&self.root)?;
        if apply && !exists {
            self.fence()?;
            guard(db, release, sudo_read)?;
            local::mkdir(&self.lock, &epoch_dir)?;
        }
        if apply || exists {
            let target = local::private_root(&self.root.join(&epoch_dir))?;
            record.target_parent = local::identity(&target)?;
            ensure!(
                record.target_parent == local::identity(&local::open_dir(&self.lock, &epoch_dir)?)?
                    && !local::present(&target, &record.name()?)?,
                "destination occupied or replaced"
            );
        }
        if apply {
            guard(db, release, sudo_read)?;
            record.persist(db)?;
            self.finish_record(db, release, &mut record, sudo_read)?;
        }
        Ok(
            json!({"source":item.path,"destination":dest,"epoch":item.epoch,"moved":record.complete,
            "bytes":record.manifest.logical(),"allocated":record.manifest.allocated()}),
        )
    }

    fn finish_record(
        &self,
        db: &State,
        release: &Offload,
        record: &mut Record,
        sudo_read: bool,
    ) -> Result<()> {
        self.fence()?;
        guard(db, release, sudo_read)?;
        ensure!(
            !record.complete
                && !record.manifest.0.is_empty()
                && record.campaign == release.campaign
                && record.cut == release.cut,
            "invalid pending move"
        );
        let e = db.epoch(record.epoch)?;
        ensure!(
            policy::intent(db, &e, now())? == policy::Intent::Offload
                && evidence(self.db, &e, &release.cut)?.0 == record.source,
            "epoch no longer idle"
        );
        let (from, old_name) = anchors(db, &record.original)?;
        let dest = record.destination(&self.root)?;
        let name = record.name()?;
        let target = dest.parent().context("missing destination parent")?;
        let to = local::private_root(target)?;
        let check_parents = || -> Result<()> {
            ensure!(
                local::identity(&anchors(db, &record.original)?.0)? == record.original_parent
                    && local::identity(&local::private_root(target)?)? == record.target_parent
                    && local::identity(&local::open_dir(
                        &self.lock,
                        &format!("epoch-{}", record.epoch)
                    )?)? == record.target_parent,
                "migration parent replaced during census"
            );
            Ok(())
        };
        ensure!(
            local::identity(&from)? == record.original_parent
                && local::identity(&to)? == record.target_parent
                && record.original_parent.same_mount(&record.target_parent),
            "migration parent changed"
        );
        let pending = local::present(&from, &old_name)?;
        ensure!(
            pending != local::present(&to, &name)?,
            "ambiguous rename state"
        );
        if pending {
            ensure!(
                local::portable_metadata(&from, &old_name)? == record.manifest,
                "pending source metadata changed"
            );
            self.migration_census(&record.original, &record.manifest)?;
            self.fence()?;
            guard(db, release, sudo_read)?;
            check_parents()?;
            ensure!(
                local::portable_metadata(&from, &old_name)? == record.manifest,
                "source changed at rename"
            );
            local::install_between(&from, &old_name, &to, &name)?;
        }
        // Recheck the moved directory via both pinned and freshly opened paths.
        from.sync_all()?;
        to.sync_all()?;
        ensure!(
            !local::present(&from, &old_name)?
                && local::identity(&local::private_root(&dest)?)?
                    == *record.manifest.0[0].identity()
                && local::identity(&local::open_dir(&to, &name)?)?
                    == *record.manifest.0[0].identity(),
            "rename outcome not established"
        );
        let after = local::portable_metadata(&to, &name)?;
        record.verify_after(&after)?;
        self.migration_census(&dest, &after)?;
        check_parents()?;
        ensure!(
            !local::present(&from, &old_name)? && local::portable_metadata(&to, &name)? == after,
            "destination changed during census"
        );
        record.relocated_metadata = Some(after.digest()?);
        record.complete = true;
        record.persist(db)
    }

    pub(super) fn migrate_at(
        &self,
        db: &State,
        release: &Offload,
        base: &Path,
        apply: bool,
        sudo_read: bool,
    ) -> Result<Value> {
        guard(db, release, sudo_read)?;
        self.fence()?;
        let mut protected = release
            .lanes
            .values()
            .map(|l| l.input.directory.clone())
            .collect::<Vec<_>>();
        let mut q = self
            .db
            .prepare("SELECT data FROM storage_artifacts WHERE node=?")?;
        for row in q.query_map([&self.node], |r| r.get::<_, String>(0))? {
            if let Some(r) = serde_json::from_str::<Artifact>(&row?)?.lane {
                protected.push(r.input.directory);
            }
        }
        drop(q);
        let mut active = Vec::new();
        let mut blocked = Vec::new();
        for mut record in records(self.db)? {
            ensure!(
                record.original.starts_with(base),
                "wrong legacy source root"
            );
            if !record.complete && apply {
                ensure!(
                    !protected.iter().any(|p| overlaps(&record.original, p)),
                    "pending migration overlaps another lane"
                );
                self.finish_record(db, release, &mut record, sudo_read)?;
            }
            protected.push(record.original.clone());
            active.push(
                json!({"source":record.original,"destination":record.destination(&self.root)?,
                "epoch":record.epoch,"moved":record.complete,"recorded":true}),
            );
        }
        for item in discover(base, db.config.first, db.config.last, &protected)? {
            if protected.iter().any(|p| overlaps(&item.path, p)) {
                continue;
            }
            match self.prepare_record(db, release, &item, apply, sudo_read) {
                Ok(report) => active.push(report),
                Err(err) => blocked
                    .push(json!({"epoch":item.epoch,"source":item.path,"reason":err.to_string()})),
            }
            protected.push(item.path);
        }
        Ok(
            json!({"schema":"generation-supervisor-migrate-lanes-v1","apply":apply,"content_verified":false,
            "campaign":release.campaign,"cut":release.cut,"entries":active,"blocked":blocked}),
        )
    }
}

/// Runs with an exclusive State writer. No external writes in inspection mode.
pub fn migrate_lanes(db: &State, pin: &Bound, apply: bool) -> Result<Value> {
    Offload::migrate(db, pin, apply, false)
}

impl Offload {
    pub fn migrate(db: &State, pin: &Bound, apply: bool, sudo_read: bool) -> Result<Value> {
        let release = Offload::load(db, pin)?;
        guard(db, &release, sudo_read)?;
        let store = Store::open(
            &db.conn,
            &db.config.node,
            &db.config.root,
            db.generation.try_into()?,
        )?;
        store.migrate_at(db, &release, Path::new(BASE), apply, sudo_read)
    }
}
