use super::remote::{Removal, valid_tag};
use super::*;
use std::{
    io::{Read, Seek, Write},
    os::unix::fs::PermissionsExt,
};

/// One host-side reservation. The parent atomically books the bandwidth and
/// staging in its resource calendar before passing this validated receipt.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct Reservation {
    pub receipt: String,
    pub expires_at: i64,
    pub other_growth: u64,
    pub floor: u64,
    pub staging: u64,
}
impl Reservation {
    pub(super) fn verify(&self, root: &Path, minimum: u64) -> Result<()> {
        self.verify_progress(root, minimum, 0)
    }
    fn verify_progress(&self, root: &Path, minimum: u64, staged: u64) -> Result<()> {
        check_hash(&self.receipt)?;
        ensure!(
            self.expires_at > now(),
            "renew expired transfer reservation"
        );
        ensure!(self.staging >= minimum, "reserve full staging overlap");
        ensure!(
            fs2::available_space(root)? as u128
                >= self.floor as u128
                    + self.other_growth as u128
                    + self.staging.saturating_sub(staged) as u128,
            "insufficient transfer headroom"
        );
        Ok(())
    }
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct Parking {
    pub consumers: BTreeSet<String>,
    /// Hash of the qualified restart recipe including lineage and cursor.
    pub restart_cursor: String,
    pub reservation: Reservation,
}

#[derive(Serialize, Deserialize)]
struct Contents<M = Manifest> {
    set: Uuid,
    artifact: Uuid,
    scope: ScratchScope,
    creator: String,
    epoch: u64,
    generation: u64,
    consumers: BTreeSet<String>,
    #[serde(default)]
    controller: Option<String>,
    restart_cursor: String,
    source: M,
}

impl Store<'_> {
    pub(crate) fn check_return(&self, id: Uuid, scope: &ScratchScope) -> Result<()> {
        let a = self.load(id)?;
        let set = a.set.as_ref().context("missing repair input")?;
        set.contents(&a, scope)?;
        let consumer = set
            .controller()?
            .context("manual set cannot resume a repair")?;
        ensure!(
            a.lane.is_none()
                && a.kind == Kind::Snapshot
                && a.consumers.iter().all(|c| c == &consumer),
            "unrelated repair consumer"
        );
        Ok(())
    }
}

impl Artifact {
    /// Count exactly what park_for_controller serializes, without cloning the
    /// tree or allocating a large JSON buffer for an ineligible offer. UUIDs
    /// and the checked restart digest have fixed-width JSON representations.
    fn controller_manifest_bytes(&self, scope: &ScratchScope) -> Result<usize> {
        #[derive(Default)]
        struct Size(usize);
        impl Write for Size {
            fn write(&mut self, buf: &[u8]) -> std::io::Result<usize> {
                self.0 = self.0.saturating_add(buf.len());
                Ok(buf.len())
            }
            fn flush(&mut self) -> std::io::Result<()> {
                Ok(())
            }
        }
        let set = Uuid::nil();
        let consumer = format!("controller-{set}");
        let contents = Contents {
            set,
            artifact: self.id,
            scope: scope.clone(),
            creator: self.creator.clone(),
            epoch: self.epoch,
            generation: self.generation,
            consumers: BTreeSet::from([consumer.clone()]),
            controller: Some(consumer),
            restart_cursor: "0".repeat(64),
            source: &self.manifest,
        };
        let mut size = Size::default();
        serde_json::to_writer(&mut size, &contents)?;
        Ok(size.0)
    }

    pub(super) fn controller_manifest_fits(&self, scope: &ScratchScope) -> Result<bool> {
        Ok(self.controller_manifest_bytes(scope)? <= local::PART)
    }
}

#[derive(Serialize, Deserialize)]
pub(super) struct Set {
    manifest: String,
    reservation: Reservation,
    staging: Option<Identity>,
    accepted: BTreeMap<String, String>,
    receipt: Option<String>,
}
impl Set {
    pub(super) fn reservation(&self) -> &Reservation {
        &self.reservation
    }

    // The free-space reading already excludes physically staged bytes. Use
    // measured blocks of known files only. Sparse extents earn no credit.
    pub(super) fn staged_bytes(&self, root: &File) -> Result<u64> {
        use std::os::unix::fs::MetadataExt;
        let Some(identity) = &self.staging else {
            return Ok(0);
        };
        let c: Contents = serde_json::from_str(&self.manifest)?;
        let dir = local::open_dir(root, &c.staging_name())?;
        ensure!(
            &local::identity(&dir)? == identity,
            "different restore staging directory"
        );
        let mut staged = 0u64;
        for entry in c.source.0.iter().filter(|e| !e.directory) {
            match local::read_file(&dir, &entry.path) {
                Ok(file) => {
                    let meta = file.metadata()?;
                    ensure!(
                        meta.len() <= entry.size && meta.uid() == entry.uid,
                        "invalid staged member"
                    );
                    staged =
                        staged.saturating_add(meta.len().min(meta.blocks().saturating_mul(512)));
                }
                Err(e)
                    if e.downcast_ref::<std::io::Error>()
                        .is_some_and(|e| e.kind() == std::io::ErrorKind::NotFound) => {}
                Err(e) => return Err(e),
            }
        }
        Ok(staged)
    }
    pub(super) fn id(&self) -> Result<Uuid> {
        Ok(serde_json::from_str::<Contents>(&self.manifest)?.set)
    }
    pub(super) fn controller(&self) -> Result<Option<String>> {
        let c: Contents = serde_json::from_str(&self.manifest)?;
        if let Some(id) = &c.controller {
            ensure!(
                *id == format!("controller-{}", c.set)
                    && c.consumers == BTreeSet::from([id.clone()]),
                "unrecognized automatic restore"
            );
        }
        Ok(c.controller)
    }
    pub(super) fn accepted(&self, id: &str) -> bool {
        self.accepted.contains_key(id)
    }
    pub(super) fn automatic(&self, a: &Artifact, scope: &ScratchScope) -> Result<bool> {
        if self.controller()?.is_none() {
            return Ok(false);
        }
        let c = self.contents(a, scope)?;
        ensure!(
            Some(&c.restart_cursor) == a.proofs.get(&Gate::RestartQualified)
                && a.blocker(true).is_none(),
            "unqualified restore cursor"
        );
        Ok(true)
    }
    fn contents(&self, a: &Artifact, scope: &ScratchScope) -> Result<Contents> {
        let c: Contents = serde_json::from_str(&self.manifest)?;
        ensure!(
            c.artifact == a.id
                && &c.scope == scope
                && c.creator == a.creator
                && c.epoch == a.epoch
                && c.generation == a.generation
                && a.manifest.same_data(&c.source),
            "wrong scratch manifest"
        );
        Ok(c)
    }
}
impl Contents {
    fn staging_name(&self) -> String {
        format!(".restore-{}", self.set)
    }
    fn objects(&self, manifest: &str) -> Result<Vec<Object>> {
        ensure!(
            manifest.len() <= local::PART,
            "scratch manifest exceeds bounded size"
        );
        let mut out = vec![];
        for file in &self.source.0 {
            for (i, digest) in file.parts.iter().enumerate() {
                let length = (file.size as usize - i * local::PART).min(local::PART);
                out.push(Object {
                    scope: self.scope.clone(),
                    set: self.set,
                    ordinal: out.len(),
                    digest: digest.clone(),
                    length,
                    manifest: false,
                });
            }
        }
        out.push(Object {
            scope: self.scope.clone(),
            set: self.set,
            ordinal: out.len(),
            digest: sha(manifest.as_bytes()),
            length: manifest.len(),
            manifest: true,
        });
        Ok(out)
    }
}

#[derive(Debug)]
pub(super) struct BatchComplete;
impl std::fmt::Display for BatchComplete {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "transfer batch complete")
    }
}
impl std::error::Error for BatchComplete {}

struct JournalObject {
    etag: Option<String>,
    intent: Option<Uuid>,
    cleared: bool,
    verified: Option<u64>,
}
impl Store<'_> {
    // This is the only hidden file in an approved replay snapshot. Bind
    // its exact typed schema and companion file, including the original
    // download root. A restore preserves the original provenance bytes.
    fn snapshot_intent(&self, a: &Artifact, entry: &local::Entry) -> Result<()> {
        use std::os::unix::fs::MetadataExt;
        ensure!(
            a.kind == Kind::Snapshot
                && !entry.directory
                && entry.mode == 0o400
                && entry.size <= 64 * 1024
                && a.manifest.0.len() == 3,
            "invalid snapshot intent"
        );
        let (parent, name) = self.location(a)?;
        let dir = local::open_dir(&parent, &name)?;
        let mut data = vec![];
        local::read_file(&dir, &entry.path)?
            .take(entry.size + 1)
            .read_to_end(&mut data)?;
        ensure!(sha(&data) == entry.hash, "snapshot intent changed");
        let raw: serde_json::Value = serde_json::from_slice(&data)?;
        let snapshot: crate::replay::Snapshot = serde_json::from_value(raw["snapshot"].clone())?;
        let managed: crate::replay::StorageDirs = serde_json::from_value(raw["managed"].clone())?;
        let path = self.disk_path(a);
        ensure!(
            managed.snapshot == path
                && [&managed.output, &managed.cache]
                    .iter()
                    .all(|p| p.parent() == path.parent()),
            "invalid managed paths"
        );
        let name = snapshot.name.rsplit('/').next().context("snapshot name")?;
        ensure!(
            name != entry.path
                && a.manifest
                    .0
                    .iter()
                    .any(|e| e.path == name && !e.directory && e.size == snapshot.size),
            "missing companion snapshot"
        );
        let m = dir.metadata()?;
        let inode = if a.phase == Cleared {
            raw["inode"].as_u64().context("original inode")?
        } else {
            m.ino()
        };
        let attempt: PathBuf = serde_json::from_value(raw["attempt"].clone())?;
        let fingerprint = raw["manifest"].as_str().context("snapshot fingerprint")?;
        check_hash(
            fingerprint
                .strip_prefix("sha256:")
                .context("invalid fingerprint")?,
        )?;
        ensure!(
            attempt.is_absolute()
                && attempt.file_name().is_some()
                && !attempt
                    .components()
                    .any(|c| matches!(c, std::path::Component::ParentDir)),
            "untrusted attempt path"
        );
        for (dir, kind) in [
            (&managed.cache, Kind::Cache),
            (&managed.output, Kind::Archive),
        ] {
            let id = Uuid::parse_str(
                dir.file_name()
                    .and_then(|s| s.to_str())
                    .context("missing sibling id")?,
            )?;
            let other = self.load(id)?;
            ensure!(
                other.kind == kind
                    && other.creator == a.creator
                    && other.epoch == a.epoch
                    && self.disk_path(&other) == *dir,
                "snapshot assignment changed"
            );
        }
        let expected = serde_json::json!({"schema":"generation-supervisor-gcs-intent-v1",
            "epoch":a.epoch,"manifest":fingerprint,"snapshot":snapshot,"attempt":attempt,
            "directory":path,"device":m.dev(),"inode":inode,"managed":managed,
            "staging":path.join("snapshot.partial"),"gcloud_staging":path.join("snapshot.partial_.gstmp")});
        ensure!(
            serde_json::to_vec(&expected)? == data,
            "unexpected snapshot intent fields"
        );
        Ok(())
    }
    fn take_part(&self) -> Result<()> {
        if let Some(left) = self.parts_left.get() {
            if left == 0 {
                return Err(BatchComplete.into());
            }
            self.parts_left.set(Some(left - 1));
        }
        Ok(())
    }
    pub(super) fn bind_scope(&self, scope: &ScratchScope) -> Result<()> {
        scope.validate()?;
        ensure!(
            scope.node == self.node,
            "scratch enrollment belongs to another node"
        );
        let exact = serde_json::to_string(scope)?;
        ensure!(self.db.execute("UPDATE storage_nodes SET scope=?1 WHERE node=?2 AND (scope IS NULL OR scope=?1) AND generation=?3",
            params![exact,self.node,self.generation])?==1,"scratch mapping changed");
        Ok(())
    }
    fn lookup(&self, o: &Object) -> Result<JournalObject> {
        let row:(String,Option<String>,Option<String>,Option<i64>,Option<u64>)=self.db.query_row(
            "SELECT binding,etag,delete_intent,absent_at,verified FROM storage_objects WHERE set_id=? AND ordinal=?",
            params![o.set.to_string(),o.ordinal],|row|Ok((row.get(0)?,row.get(1)?,row.get(2)?,row.get(3)?,row.get(4)?)))?;
        ensure!(row.0 == o.key(), "scratch binding conflict");
        Ok(JournalObject {
            etag: row.1,
            intent: row.2.map(|s| Uuid::parse_str(&s)).transpose()?,
            cleared: row.3.is_some(),
            verified: row.4,
        })
    }
    fn verify_object(&self, b: &dyn ScratchBackend, o: &Object) -> Result<Download> {
        let row = self.lookup(o)?;
        let d = b.fetch(o)?.context("expected remote member is absent")?;
        valid_tag(&d.etag)?;
        ensure!(
            row.etag.as_ref() == Some(&d.etag) && !row.cleared,
            "scratch object replaced"
        );
        o.verify(&d.body)?;
        Ok(d)
    }

    /// Reserve one closed tree. Reissuing park while interrupted continues the
    /// same keys. A fresh spill after a completed restore always gets a new set.
    pub fn park(&self, id: Uuid, plan: Parking, b: &dyn ScratchBackend) -> Result<Uuid> {
        self.park_as(id, plan, b, None)
    }

    pub(super) fn park_for_controller(
        &self,
        id: Uuid,
        restart_cursor: String,
        reservation: Reservation,
        b: &dyn ScratchBackend,
    ) -> Result<Uuid> {
        let set = Uuid::new_v4();
        let controller = format!("controller-{set}");
        self.park_as(
            id,
            Parking {
                consumers: BTreeSet::from([controller.clone()]),
                restart_cursor,
                reservation,
            },
            b,
            Some((set, controller)),
        )
    }

    fn park_as(
        &self,
        id: Uuid,
        plan: Parking,
        b: &dyn ScratchBackend,
        controller: Option<(Uuid, String)>,
    ) -> Result<Uuid> {
        let mut a = self.load(id)?;
        self.lane_fence(&a)?;
        self.bind_scope(b.scope())?;
        check_hash(&plan.restart_cursor)?;
        if let Some(r) = &a.lane {
            ensure!(
                controller.is_some() && plan.restart_cursor == r.restart,
                "wrong portable restart cursor"
            );
        }
        ensure!(!plan.consumers.is_empty(), "missing restore consumers");
        for c in &plan.consumers {
            check_name(c)?;
            ensure!(!a.released.contains(c), "use fresh restore consumers");
        }
        ensure!(
            matches!(a.kind, Kind::Snapshot | Kind::Cache | Kind::Ledger)
                || (controller.is_some() && a.auto_archive()),
            "only approved cold data is parkable"
        );
        if matches!(a.phase, Retained | Cleared) {
            if let Some(reason) = a.blocker(true) {
                bail!("{reason}")
            }
            if controller.is_some() {
                ensure!(
                    a.controller_manifest_fits(b.scope())?,
                    "scratch manifest exceeds bounded size"
                );
            }
            self.verify_dir(&a)?;
            self.check_unused(&a)?;
            plan.reservation.verify(&self.root, 0)?;
            ensure!(a.manifest.logical() > 0, "empty spill");
            for e in &a.manifest.0 {
                if e.path == ".snapshot-intent-v1.json" {
                    self.snapshot_intent(&a, e)?;
                    continue;
                }
                let name = e.path.to_lowercase();
                ensure!(
                    !name.split('/').any(|s| s.starts_with('.')
                        || s.contains("credential")
                        || s.contains("secret")
                        || s.ends_with(".log")
                        || s.ends_with(".pem")
                        || s.ends_with(".key")
                        || s == "id_rsa"
                        || s.ends_with(".env")),
                    "sensitive or hidden scratch member"
                );
            }
            let c = Contents {
                set: controller
                    .as_ref()
                    .map(|(set, _)| *set)
                    .unwrap_or_else(Uuid::new_v4),
                controller: controller.map(|(_, id)| id),
                artifact: id,
                scope: b.scope().clone(),
                creator: a.creator.clone(),
                epoch: a.epoch,
                generation: a.generation,
                consumers: plan.consumers,
                restart_cursor: plan.restart_cursor,
                source: a.manifest.clone(),
            };
            let manifest = serde_json::to_string(&c)?;
            c.objects(&manifest)?;
            a.set = Some(Set {
                manifest: manifest.clone(),
                reservation: plan.reservation,
                staging: None,
                accepted: BTreeMap::new(),
                receipt: None,
            });
            self.lane_fence(&a)?;
            self.save(&mut a, Reserved, "upload intent", &manifest)?;
        } else {
            ensure!(
                matches!(
                    a.phase,
                    Reserved | Uploading | Verifying | Parked | Evicting | RemoteOnly
                ),
                "conflicting spill request"
            );
            let c = a
                .set
                .as_ref()
                .context("missing set")?
                .contents(&a, b.scope())?;
            ensure!(
                plan.consumers == c.consumers && plan.restart_cursor == c.restart_cursor,
                "outstanding spill identity mismatch"
            );
            self.renew(&mut a, plan.reservation)?;
        }
        let set = a.set.as_ref().unwrap().contents(&a, b.scope())?.set;
        if a.phase != RemoteOnly {
            self.resume(&mut a, b)?;
        }
        Ok(set)
    }

    pub(super) fn renew(&self, a: &mut Artifact, r: Reservation) -> Result<()> {
        if matches!(a.phase, Reserved | Uploading | Verifying | Restoring) {
            let required = if a.phase == Restoring {
                a.manifest.logical()
            } else {
                0
            };
            let set = a.set.as_mut().context("missing reservation")?;
            r.verify_progress(&self.root, required, set.staged_bytes(&self.lock)?)?;
            if set.reservation != r {
                let evidence = serde_json::to_string(&r)?;
                set.reservation = r;
                self.save(a, a.phase, "renew transfer", &evidence)?;
            }
        }
        Ok(())
    }

    // Remote reads may block for minutes. The directory can remain unchanged
    // while a child is overwritten, or the lane lease can expire mid-request.
    // Recheck both before acting on the result of the read.
    fn scratch_mutation_fence(&self, a: &Artifact) -> Result<()> {
        self.verify_dir(a)?;
        self.check_tree(a)?;
        self.fence()?;
        self.lane_fence(a)
    }

    fn upload_one(
        &self,
        a: &Artifact,
        b: &dyn ScratchBackend,
        o: &Object,
        body: &[u8],
    ) -> Result<()> {
        o.verify(body)?;
        let row = self.lookup(o)?;
        ensure!(
            row.intent.is_none() && !row.cleared,
            "attempt to reuse retired key"
        );
        let tag = match b.fetch(o)? {
            Some(d) => {
                o.verify(&d.body)?;
                if let Some(tag) = row.etag {
                    ensure!(tag == d.etag, "staged object changed");
                    return Ok(());
                }
                d.etag
            }
            None => {
                ensure!(
                    row.etag.is_none(),
                    "previously uploaded scratch object disappeared"
                );
                self.scratch_mutation_fence(a)?;
                a.set
                    .as_ref()
                    .context("missing upload reservation")?
                    .reservation
                    .verify(&self.root, 0)?;
                b.put_if_absent(o, body)?
            }
        };
        valid_tag(&tag)?;
        ensure!(
            self.db.execute(
                "UPDATE storage_objects SET etag=? WHERE set_id=? AND ordinal=? AND etag IS NULL",
                params![tag, o.set.to_string(), o.ordinal]
            )? == 1,
            "duplicate upload acknowledgement"
        );
        Ok(())
    }
    fn upload(
        &self,
        a: &mut Artifact,
        c: &Contents,
        b: &dyn ScratchBackend,
        objects: &[Object],
    ) -> Result<()> {
        if a.phase == Reserved {
            let tx = self.db.unchecked_transaction()?;
            for o in objects {
                tx.execute(
                    "INSERT OR IGNORE INTO storage_objects(set_id,ordinal,binding) VALUES(?,?,?)",
                    params![c.set.to_string(), o.ordinal, o.key()],
                )?;
            }
            tx.commit()?;
            self.save(
                a,
                Uploading,
                "reserved immutable objects",
                &c.set.to_string(),
            )?;
        }
        if a.phase == Uploading {
            self.verify_dir(a)?;
            self.check_unused(a)?;
            let (parent, name) = self.location(a)?;
            let dir = local::open_dir(&parent, &name)?;
            let set = a.set.as_ref().unwrap();
            let mut parts = objects.iter();
            for entry in c.source.0.iter().filter(|e| !e.directory) {
                let mut file = local::read_file(&dir, &entry.path)?;
                for _ in &entry.parts {
                    set.reservation.verify(&self.root, 0)?;
                    let o = parts.next().context("missing part")?;
                    if self.lookup(o)?.etag.is_some() {
                        file.seek_relative(o.length as i64)?;
                        continue;
                    }
                    self.take_part()?;
                    let mut body = vec![0; o.length];
                    file.read_exact(&mut body)?;
                    self.upload_one(a, b, o, &body)?;
                }
            }
            self.take_part()?;
            self.upload_one(
                a,
                b,
                parts.next().context("missing manifest")?,
                set.manifest.as_bytes(),
            )?;
            drop(dir);
            self.save(a, Verifying, "verify all remote bytes", &c.set.to_string())?;
        }
        if matches!(a.phase, Verifying | Parked | Evicting) {
            for o in objects {
                if self.parts_left.get().is_some()
                    && self.lookup(o)?.verified == Some(self.generation)
                {
                    continue;
                }
                self.take_part()?;
                self.verify_object(b, o)?;
                self.db.execute(
                    "UPDATE storage_objects SET verified=? WHERE set_id=? AND ordinal=?",
                    params![self.generation, c.set.to_string(), o.ordinal],
                )?;
            }
            if a.phase == Verifying {
                a.set
                    .as_ref()
                    .context("missing reservation")?
                    .reservation
                    .verify(&self.root, 0)?;
                self.check_tree(a)?;
                self.save(
                    a,
                    Parked,
                    "verified custody",
                    &objects.last().unwrap().digest,
                )?;
            }
            self.retire(a, true)?;
        }
        Ok(())
    }

    /// Install the exact set atomically without overwriting a preexisting path.
    pub fn restore(
        &self,
        id: Uuid,
        set_id: Uuid,
        r: Reservation,
        b: &dyn ScratchBackend,
    ) -> Result<PathBuf> {
        let mut a = self.load(id)?;
        self.lane_fence(&a)?;
        self.bind_scope(b.scope())?;
        let c = a
            .set
            .as_ref()
            .context("missing set")?
            .contents(&a, b.scope())?;
        ensure!(c.set == set_id, "stale restore request");
        ensure!(
            matches!(
                a.phase,
                RemoteOnly | Restoring | Installing | Restored | DeletePending | Deleting | Cleared
            ),
            "not recoverable from remote"
        );
        if a.phase == RemoteOnly {
            r.verify(&self.root, a.manifest.logical())?;
            let (parent, dest) = self.location(&a)?;
            ensure!(
                !local::present(&parent, &dest)? && !local::present(&self.lock, &c.staging_name())?,
                "restore would clobber local data"
            );
            let detail = serde_json::to_string(&r)?;
            a.set.as_mut().unwrap().reservation = r;
            self.save(&mut a, Restoring, "restore intent", &detail)?;
        } else {
            self.renew(&mut a, r)?;
        }
        if matches!(a.phase, Restoring | Installing) {
            self.resume(&mut a, b)?;
        }
        self.verify_install(&a, &c)?;
        Ok(self.disk_path(&a))
    }

    fn download(
        &self,
        a: &mut Artifact,
        c: &Contents,
        b: &dyn ScratchBackend,
        objects: &[Object],
    ) -> Result<()> {
        let staging = c.staging_name();
        let (parent, name) = self.location(a)?;
        if a.phase == Restoring {
            self.verify_object(b, objects.last().unwrap())?;
            self.lane_fence(a)?;
            let dir = match &a.set.as_ref().unwrap().staging {
                Some(saved) => {
                    let dir = local::open_dir(&self.lock, &staging)?;
                    ensure!(
                        local::identity(&dir)? == *saved,
                        "staging directory replaced"
                    );
                    dir
                }
                None => {
                    let dir = local::mkdir(&self.lock, &staging)?;
                    a.set.as_mut().unwrap().staging = Some(local::identity(&dir)?);
                    self.save(a, Restoring, "private staging created", &staging)?;
                    dir
                }
            };
            let reservation = &a.set.as_ref().unwrap().reservation;
            let mut parts = objects.iter();
            for e in c.source.0.iter().skip(1) {
                let (parent, name) = match e.path.rsplit_once('/') {
                    Some((base, name)) => (local::open_dir(&dir, base)?, name),
                    None => (dir.try_clone()?, e.path.as_str()),
                };
                if e.directory {
                    if !local::present(&parent, name)? {
                        local::mkdir(&parent, name)?;
                    }
                    continue;
                }
                let mut file = local::resume_file(&parent, name)?;
                ensure!(file.metadata()?.len() <= e.size, "conflicting staged file");
                for _ in &e.parts {
                    ensure!(
                        reservation.expires_at > now(),
                        "expired restoration reservation"
                    );
                    let o = parts.next().context("missing restore part")?;
                    let available = file
                        .metadata()?
                        .len()
                        .saturating_sub(file.stream_position()?)
                        as usize;
                    // Completed prefixes are fully hashed in the final staging
                    // scan. Avoid repeatedly scanning the same multi-GB prefix.
                    if self.parts_left.get().is_some() && available >= o.length {
                        file.seek_relative(o.length as i64)?;
                        continue;
                    }
                    self.take_part()?;
                    let mut prefix = vec![0; available.min(o.length)];
                    file.read_exact(&mut prefix)?;
                    if prefix.len() == o.length {
                        o.verify(&prefix)?;
                    } else {
                        let d = self.verify_object(b, o)?;
                        ensure!(d.body.starts_with(&prefix), "conflicting partial download");
                        self.lane_fence(a)?;
                        ensure!(
                            reservation.expires_at > now()
                                && fs2::available_space(&self.root)? as u128
                                    >= reservation.floor as u128
                                        + reservation.other_growth as u128
                                        + o.length as u128,
                            "restore headroom lost"
                        );
                        file.write_all(&d.body[prefix.len()..])?;
                    }
                }
                file.set_permissions(std::fs::Permissions::from_mode(e.mode))?;
                file.sync_all()?;
                parent.sync_all()?;
            }
            for e in c
                .source
                .0
                .iter()
                .rev()
                .filter(|e| e.directory && !e.path.is_empty())
            {
                let child = local::open_dir(&dir, &e.path)?;
                child.set_permissions(std::fs::Permissions::from_mode(e.mode))?;
                child.sync_all()?;
            }
            dir.sync_all()?;
            let staged = local::snapshot(&self.lock, &staging)?;
            ensure!(
                c.source.same_data(&staged),
                "restore metadata or content mismatch"
            );
            self.save(a, Installing, "install intent", &staged.digest()?)?;
        }
        if a.phase == Installing {
            if local::present(&self.lock, &staging)? {
                let dir = local::open_dir(&self.lock, &staging)?;
                ensure!(
                    Some(local::identity(&dir)?) == a.set.as_ref().unwrap().staging
                        && c.source.same_data(&local::snapshot(&self.lock, &staging)?),
                    "staging changed before install"
                );
                if a.lane.is_some() || a.epoch_dir.is_some() {
                    // A long staging scan must not install into a detached
                    // parent directory whose path has since been replaced.
                    let (parent, name) = self.location(a)?;
                    self.lane_fence(a)?;
                    local::install_between(&self.lock, &staging, &parent, &name)?;
                } else {
                    local::install(&self.lock, &staging, &name)?;
                }
            }
            parent.sync_all()?;
            self.lock.sync_all()?;
            a.dir = a.set.as_ref().unwrap().staging.clone();
            self.verify_dir(a)?;
            let manifest = self.snapshot_tree(a)?;
            ensure!(manifest.same_data(&c.source), "restored data changed");
            let installed = serde_json::to_string(&manifest)?;
            a.manifest = manifest;
            a.proofs.clear();
            a.before = None;
            a.after = None;
            a.consumers = c.consumers.clone();
            self.save(a, Restored, "installed and pinned", &installed)?;
        }
        Ok(())
    }
    fn verify_install(&self, a: &Artifact, c: &Contents) -> Result<()> {
        self.verify_dir(a)?;
        ensure!(
            a.manifest.same_data(&c.source) && self.snapshot_tree(a)? == a.manifest,
            "installed identities changed"
        );
        Ok(())
    }
    /// Each acknowledgement is independently checked by the parent, and pins
    /// the local data through both scratch cleanup and that consumer's use.
    pub fn accept_restore(
        &self,
        id: Uuid,
        set_id: Uuid,
        consumer: &str,
        receipt: &str,
        b: &dyn ScratchBackend,
    ) -> Result<()> {
        check_hash(receipt)?;
        let mut a = self.load(id)?;
        self.lane_fence(&a)?;
        let c = a
            .set
            .as_ref()
            .context("missing set")?
            .contents(&a, b.scope())?;
        ensure!(
            c.set == set_id && c.consumers.contains(consumer),
            "unregistered restore acceptance"
        );
        ensure!(
            matches!(a.phase, Restored | DeletePending | Deleting | Cleared),
            "not installed"
        );
        let set = a.set.as_mut().unwrap();
        if let Some(prev) = set.accepted.get(consumer) {
            ensure!(prev == receipt, "conflicting acceptance");
        } else {
            ensure!(a.phase == Restored, "uncommitted acknowledgement");
            set.accepted.insert(consumer.into(), receipt.into());
            self.save(
                &mut a,
                Restored,
                "restore accepted",
                &serde_json::to_string(&(consumer, receipt))?,
            )?;
        }
        if a.phase != Cleared {
            self.resume(&mut a, b)?;
        }
        Ok(())
    }

    fn cleanup(
        &self,
        a: &mut Artifact,
        c: &Contents,
        b: &dyn ScratchBackend,
        objects: &[Object],
    ) -> Result<()> {
        let set = a.set.as_ref().unwrap();
        if set.accepted.len() < c.consumers.len() {
            return Ok(());
        }
        ensure!(
            set.accepted.keys().eq(c.consumers.iter()) && c.consumers.is_subset(&a.consumers),
            "restored set has missing obligations or pins"
        );
        if self.parts_left.get().is_some() && a.phase == Deleting {
            self.verify_dir(a)?;
            self.check_tree(a)?;
        } else {
            self.verify_install(a, c)?;
        }
        let evidence = serde_json::to_string(&(
            c.set,
            objects.last().unwrap().digest.as_str(),
            a.manifest.digest()?,
            &set.accepted,
        ))?;
        let receipt = sha(evidence.as_bytes());
        if a.phase == Restored {
            a.set.as_mut().unwrap().receipt = Some(receipt.clone());
            self.save(a, DeletePending, "durable restore receipt", &evidence)?;
        }
        ensure!(
            a.set.as_ref().unwrap().receipt.as_ref() == Some(&receipt),
            "restore receipt changed"
        );
        let authority = b.cleanup_authority()?;
        check_hash(&authority)?;
        if a.phase == DeletePending {
            self.verify_object(b, objects.last().unwrap())?;
            self.save(a, Deleting, "conditional cleanup authority", &authority)?;
        }
        for o in objects {
            let row = self.lookup(o)?;
            let tag = row.etag.context("no upload receipt")?;
            if self.parts_left.get().is_some() && row.cleared {
                ensure!(row.intent.is_some(), "missing prior delete intent");
                continue;
            }
            self.take_part()?;
            let observed = b.fetch(o)?;
            if row.cleared {
                ensure!(
                    row.intent.is_some() && observed.is_none(),
                    "cleared key reappeared"
                );
                continue;
            }
            if let Some(d) = observed {
                o.verify(&d.body)?;
                ensure!(d.etag == tag, "scratch identity changed");
                self.scratch_mutation_fence(a)?;
                let intent = match row.intent {
                    Some(id) => id,
                    None => {
                        let id = Uuid::new_v4();
                        ensure!(self.db.execute("UPDATE storage_objects SET delete_intent=? WHERE set_id=? AND ordinal=? AND etag=? AND delete_intent IS NULL",
                            params![id.to_string(),o.set.to_string(),o.ordinal,tag])?==1,"deletion intent conflict");
                        id
                    }
                };
                // A durable intent may have blocked on SQLite. Reopen the
                // installed tree again before issuing the conditional DELETE.
                self.scratch_mutation_fence(a)?;
                b.remove_restored(Removal {
                    object: o,
                    etag: &tag,
                    restore: &receipt,
                    intent,
                })?;
                ensure!(b.fetch(o)?.is_none(), "deletion not confirmed");
            } else {
                ensure!(
                    row.intent.is_some(),
                    "absent scratch key without prior intent"
                );
            }
            ensure!(self.db.execute("UPDATE storage_objects SET absent_at=? WHERE set_id=? AND ordinal=? AND delete_intent IS NOT NULL AND absent_at IS NULL",
                params![now(),o.set.to_string(),o.ordinal])?==1,"missing delete intent");
        }
        self.scratch_mutation_fence(a)?;
        self.save(a, Cleared, "all scratch keys confirmed absent", &receipt)
    }

    pub(super) fn resume(&self, a: &mut Artifact, b: &dyn ScratchBackend) -> Result<()> {
        self.fence()?;
        self.lane_fence(a)?;
        self.bind_scope(b.scope())?;
        let set = a.set.as_ref().context("missing parked set")?;
        let c = set.contents(a, b.scope())?;
        let objects = c.objects(&set.manifest)?;
        b.authenticate_owner()?;
        match a.phase {
            Reserved | Uploading | Verifying | Parked | Evicting => self.upload(a, &c, b, &objects),
            Restoring | Installing => self.download(a, &c, b, &objects),
            Restored | DeletePending | Deleting => self.cleanup(a, &c, b, &objects),
            _ => bail!("invalid scratch operation"),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::storage::tests::{Backend, closed, reserve};
    use std::{fs, os::unix::fs::PermissionsExt};

    // Model a change while waiting for GET, after all initial admission checks.
    struct ChangeDuringRead<'a>(&'a Backend, PathBuf);
    impl ScratchBackend for ChangeDuringRead<'_> {
        fn scope(&self) -> &ScratchScope {
            self.0.scope()
        }
        fn authenticate_owner(&self) -> Result<()> {
            self.0.authenticate_owner()
        }
        fn fetch(&self, o: &Object) -> Result<Option<Download>> {
            let data = self.0.fetch(o)?;
            if !o.manifest {
                fs::write(&self.1, b"new contents")?;
            }
            Ok(data)
        }
        fn cleanup_authority(&self) -> Result<String> {
            self.0.cleanup_authority()
        }
        fn put_if_absent(&self, _: &Object, _: &[u8]) -> Result<String> {
            panic!("PUT after local replacement")
        }
        fn remove_restored(&self, _: Removal<'_>) -> Result<()> {
            panic!("DELETE after local replacement")
        }
    }

    fn fixture() -> Result<(tempfile::TempDir, Connection)> {
        let tmp = tempfile::tempdir()?;
        fs::set_permissions(tmp.path(), fs::Permissions::from_mode(0o700))?;
        let db = Connection::open_in_memory()?;
        init(&db)?;
        Ok((tmp, db))
    }

    #[test]
    fn check_all_members_again_between_get_and_put_or_delete() -> Result<()> {
        let (tmp, db) = fixture()?;
        let mut s = Store::open(&db, "test-node", tmp.path(), 1)?;
        s.probe = Some(|_| Ok(()));
        let backend = Backend::new();
        let id = closed(&s, Kind::Cache)?;
        let changed = ChangeDuringRead(&backend, s.path(id)?.join("cache/part"));
        let err = s
            .park_for_controller(id, sha(b"qualified"), reserve(), &changed)
            .unwrap_err();
        assert!(err.to_string().contains("identity changed"));
        assert_eq!(s.load(id)?.phase, Uploading);

        let id = closed(&s, Kind::Cache)?;
        let set = s.park_for_controller(id, sha(b"qualified"), reserve(), &backend)?;
        let path = s.restore(id, set, reserve(), &backend)?;
        let changed = ChangeDuringRead(&backend, path.join("cache/part"));
        let err = s
            .accept_restore(
                id,
                set,
                &format!("controller-{set}"),
                &sha(b"accepted"),
                &changed,
            )
            .unwrap_err();
        assert!(err.to_string().contains("identity changed"));
        assert_eq!(s.load(id)?.phase, Deleting);
        Ok(())
    }

    #[test]
    fn automatic_manifest_limit_includes_controller_and_scope() -> Result<()> {
        let (tmp, db) = fixture()?;
        let mut s = Store::open(&db, "test-node", tmp.path(), 1)?;
        s.probe = Some(|_| Ok(()));
        let backend = Backend::new();
        let id = closed(&s, Kind::Cache)?;
        let mut a = s.load(id)?;
        let bytes = a.controller_manifest_bytes(backend.scope())?;
        s.park_for_controller(id, sha(b"qualified"), reserve(), &backend)?;
        assert_eq!(bytes, s.load(id)?.set.unwrap().manifest.len());
        // Inflate only the in-memory serialization fixture, never the payload.
        let extra = local::PART - bytes;
        a.manifest.0[1].path.extend(std::iter::repeat_n('x', extra));
        assert!(a.controller_manifest_fits(backend.scope())?);
        a.manifest.0[1].path.push('x');
        assert!(!a.controller_manifest_fits(backend.scope())?);
        Ok(())
    }
}
