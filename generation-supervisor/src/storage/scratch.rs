mod replay_return;
pub(crate) mod transfer;
mod upload;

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
    #[serde(default, skip_serializing_if = "Option::is_none")]
    archive: Option<archive::Layout>,
    source: M,
    /// New sets may opt into node-independent epoch keys. Keeping this field
    /// at the end with an omitted false value leaves every old manifest byte
    /// sequence unchanged while allowing resumed journals to retain their
    /// original namespace.
    #[serde(default, skip_serializing_if = "is_false")]
    epoch_keys: bool,
}

fn is_false(value: &bool) -> bool {
    !*value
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
        self.controller_manifest_bytes_for_space(scope, false)
    }

    fn controller_manifest_bytes_for_space(
        &self,
        scope: &ScratchScope,
        epoch_keys: bool,
    ) -> Result<usize> {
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
            archive: Some(archive::Layout::new(0)),
            source: &self.manifest,
            epoch_keys,
        };
        let mut size = Size::default();
        serde_json::to_writer(&mut size, &contents)?;
        Ok(size.0)
    }

    pub(super) fn controller_manifest_fits(&self, scope: &ScratchScope) -> Result<bool> {
        Ok(archive::index_fits(self.controller_manifest_bytes(scope)?))
    }

    fn controller_manifest_fits_for_space(
        &self,
        scope: &ScratchScope,
        epoch_keys: bool,
    ) -> Result<bool> {
        Ok(archive::index_fits(
            self.controller_manifest_bytes_for_space(scope, epoch_keys)?,
        ))
    }
}

#[derive(Serialize, Deserialize)]
pub(super) struct Set {
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub(super) repair: Option<manage::repair::Pin>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    recipient: Option<ScratchScope>,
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
        let mut c: Contents = serde_json::from_str(&self.manifest)?;
        if let Some(recipient) = &self.recipient {
            ensure!(
                c.epoch_keys
                    && recipient == scope
                    && recipient.campaign.is_some()
                    && c.scope.account == scope.account
                    && c.scope.bucket == scope.bucket,
                "unexpected recipient"
            );
            c.scope = recipient.clone();
        }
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
            archive::index_fits(manifest.len()),
            "scratch manifest exceeds bounded size"
        );
        let space = if self.epoch_keys {
            ObjectSpace::Epoch(self.epoch)
        } else {
            ObjectSpace::Legacy
        };
        let mut out =
            archive::volumes_in_space(&self.scope, self.set, &self.source, self.archive, space)?;
        out.push(Object {
            scope: self.scope.clone(),
            space,
            set: self.set,
            ordinal: out.len(),
            digest: sha(manifest.as_bytes()),
            length: manifest.len(),
            manifest: true,
            blocks: Vec::new(),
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
        // An imported download record describes the source host. Its bytes
        // were checked before the source parked this set. A new host must
        // never dereference those paths or substitute its own provenance.
        if a.phase == Cleared
            && self.db.table_exists(None, "settings")?
            && let Some(original) =
                crate::state::get::<String>(self.db, &format!("received-intent:{}", a.id))?
        {
            ensure!(original == entry.hash, "imported snapshot intent changed");
            return Ok(());
        }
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
        ensure!(!row.cleared, "scratch object retired");
        Self::read_back(b, o, &row.etag.context("missing scratch upload")?)
    }

    fn read_back(b: &dyn ScratchBackend, o: &Object, tag: &str) -> Result<Download> {
        let d = b.fetch(o)?.context("expected remote member is absent")?;
        valid_tag(&d.etag)?;
        ensure!(d.etag == tag, "scratch object replaced");
        o.verify(&d.body)?;
        Ok(d)
    }

    /// Reserve one closed tree. Reissuing park while interrupted continues the
    /// same keys. A fresh spill after a completed restore always gets a new set.
    pub fn park(&self, id: Uuid, plan: Parking, b: &dyn ScratchBackend) -> Result<Uuid> {
        let mut a = self.reserve_spill(id, plan, b, None, None)?;
        self.finish_spill(&mut a, b)
    }

    pub(super) fn park_for_controller(
        &self,
        id: Uuid,
        restart_cursor: String,
        reservation: Reservation,
        b: &dyn ScratchBackend,
    ) -> Result<Uuid> {
        let mut a = self.reserve_controller_spill(id, restart_cursor, reservation, b)?;
        self.finish_spill(&mut a, b)
    }

    pub(super) fn reserve_controller_spill(
        &self,
        id: Uuid,
        restart_cursor: String,
        reservation: Reservation,
        b: &dyn ScratchBackend,
    ) -> Result<Artifact> {
        self.reserve_automatic(id, restart_cursor, reservation, b, None)
    }

    pub(super) fn reserve_automatic(
        &self,
        id: Uuid,
        restart_cursor: String,
        reservation: Reservation,
        b: &dyn ScratchBackend,
        repair: Option<manage::repair::Pin>,
    ) -> Result<Artifact> {
        let set = Uuid::new_v4();
        let controller = format!("controller-{set}");
        self.reserve_spill(
            id,
            Parking {
                consumers: BTreeSet::from([controller.clone()]),
                restart_cursor,
                reservation,
            },
            b,
            Some((set, controller)),
            repair,
        )
    }

    // Sealed trees are indivisible. Reject the whole upload instead of
    // dropping members or changing the bytes promised by an existing journal.
    fn check_upload_tree(a: &Artifact) -> Result<()> {
        // Every directory has a manifest entry, including empty directories.
        // Only relative paths in the actual payload count.
        ensure!(
            !a.manifest
                .0
                .iter()
                .any(|e| e.directory && Path::new(&e.path).ends_with("target")),
            "scratch upload contains a target directory"
        );
        Ok(())
    }

    fn reserve_spill(
        &self,
        id: Uuid,
        plan: Parking,
        b: &dyn ScratchBackend,
        controller: Option<(Uuid, String)>,
        repair: Option<manage::repair::Pin>,
    ) -> Result<Artifact> {
        let mut a = self.load(id)?;
        if let Some(pin) = &repair {
            ensure!(controller.is_some(), "manual repair spill");
            // Only the Reserved CAS below may persist the suspended pin.
            pin.suspend(&mut a)?;
        }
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
            Self::check_upload_tree(&a)?;
            if let Some(reason) = a.blocker(true) {
                bail!("{reason}")
            }
            if controller.is_some() {
                ensure!(
                    a.controller_manifest_fits_for_space(b.scope(), b.epoch_keys())?,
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
                archive: Some(archive::Layout::new(0)),
                source: a.manifest.clone(),
                epoch_keys: b.epoch_keys(),
            };
            let manifest = serde_json::to_string(&c)?;
            c.objects(&manifest)?;
            a.set = Some(Set {
                repair,
                recipient: None,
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
                !c.epoch_keys || b.epoch_keys(),
                "epoch scratch set requires epoch-key transport"
            );
            ensure!(
                plan.consumers == c.consumers && plan.restart_cursor == c.restart_cursor,
                "outstanding spill identity mismatch"
            );
            self.renew(&mut a, plan.reservation)?;
        }
        Ok(a)
    }

    fn finish_spill(&self, a: &mut Artifact, b: &dyn ScratchBackend) -> Result<Uuid> {
        let set = a
            .set
            .as_ref()
            .context("missing spill")?
            .contents(a, b.scope())?
            .set;
        if a.phase != RemoteOnly {
            self.resume(a, b)?;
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

    fn record_objects(db: &Connection, objects: &[Object]) -> Result<()> {
        let mut insert = db.prepare(
            "INSERT INTO storage_objects(set_id,ordinal,binding,bytes) VALUES(?,?,?,?)
             ON CONFLICT(set_id,ordinal) DO UPDATE SET bytes=excluded.bytes
             WHERE binding=excluded.binding AND (bytes IS NULL OR bytes=excluded.bytes)",
        )?;
        for o in objects {
            ensure!(
                insert.execute(params![o.set.to_string(), o.ordinal, o.key(), o.length])? == 1,
                "scratch binding conflict"
            );
        }
        Ok(())
    }

    /// V1 uploaded serially. The first missing acknowledgement is the only
    /// PUT that could have escaped its journal entry. Keep that key too, so
    /// even a late response cannot strand an orphan. Never repack a committed
    /// manifest, or an upload whose final manifest PUT might be in flight.
    fn upgrade_upload(
        &self,
        a: &mut Artifact,
        c: &mut Contents,
        objects: &mut Vec<Object>,
    ) -> Result<()> {
        if c.archive.is_some() || !matches!(a.phase, Reserved | Uploading) {
            return Ok(());
        }
        let count: usize = self.db.query_row(
            "SELECT count(*) FROM storage_objects WHERE set_id=?",
            [c.set.to_string()],
            |r| r.get(0),
        )?;
        let mut prefix = 0;
        if count != 0 || a.phase == Uploading {
            ensure!(count == objects.len(), "incomplete scratch journal");
            for o in objects.iter() {
                let row = self.lookup(o)?;
                ensure!(
                    row.intent.is_none() && !row.cleared && row.verified.is_none(),
                    "unexpected scratch upload history"
                );
                if let Some(tag) = row.etag {
                    valid_tag(&tag)?;
                    ensure!(o.ordinal == prefix, "noncontiguous legacy upload");
                    prefix += 1;
                }
            }
            if prefix >= count - 1 {
                return Ok(());
            }
            if a.phase == Uploading {
                prefix += 1;
            } else {
                ensure!(prefix == 0, "unexpected reserved acknowledgements");
            }
        }
        c.archive = Some(archive::Layout::new(prefix));
        let manifest = serde_json::to_string(c)?;
        if !archive::index_fits(manifest.len()) {
            // Preserve the existing layout if a larger index would not fit.
            c.archive = None;
            return Ok(());
        }
        let next = c.objects(&manifest)?;
        ensure!(
            next.len() <= objects.len()
                && next
                    .iter()
                    .zip(objects.iter())
                    .take(prefix)
                    .all(|(new, old)| new.key() == old.key() && new.length == old.length),
            "scratch prefix changed"
        );
        self.scratch_mutation_fence(a)?;
        a.set.as_mut().context("missing scratch set")?.manifest = manifest.clone();
        self.save_with(a, Uploading, "indexed archive upgrade", &manifest, |tx| {
            let n = tx.execute(
                "DELETE FROM storage_objects WHERE set_id=? AND ordinal>=? AND etag IS NULL AND delete_intent IS NULL AND absent_at IS NULL AND verified IS NULL",
                params![c.set.to_string(), prefix])?;
            ensure!(n == count - prefix, "scratch prefix conflict");
            Self::record_objects(tx, &next)
        })?;
        *objects = next;
        Ok(())
    }

    fn acknowledge(&self, o: &Object, tag: String) -> Result<()> {
        valid_tag(&tag)?;
        ensure!(self.db.execute(
            "UPDATE storage_objects SET etag=?,uploaded_at=unixepoch() WHERE set_id=? AND ordinal=? AND binding=? AND etag IS NULL AND delete_intent IS NULL AND absent_at IS NULL",
            params![tag, o.set.to_string(), o.ordinal, o.key()]
        )? == 1, "duplicate upload acknowledgement");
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

    // Progress only. The staged bytes, not this timestamp, are authoritative
    // after a crash. A resumed transfer rechecks the full tree before install.
    fn downloaded(&self, o: &Object) -> Result<()> {
        self.db.execute(
            "UPDATE storage_objects SET bytes=?,downloaded_at=unixepoch() WHERE set_id=? AND ordinal=? AND binding=? AND downloaded_at IS NULL",
            params![o.length,o.set.to_string(),o.ordinal,o.key()])?;
        Ok(())
    }

    /// The current file ends inside the requested block. Following volumes
    /// starting in that same file are missing too. Fetch only those, in order,
    /// leaving later files alone until their staged prefixes have been checked.
    fn restore_window(
        &self,
        b: &dyn ScratchBackend,
        remaining: &[Object],
        file: usize,
    ) -> Result<std::collections::VecDeque<(usize, Vec<u8>)>> {
        let mut batch = Vec::new();
        for o in remaining.iter().take(archive::BATCH) {
            if !batch.is_empty()
                && (self.parts_left.get() == Some(0)
                    || o.blocks.first().is_none_or(|block| block.file != file))
            {
                break;
            }
            self.take_part()?;
            let row = self.lookup(o)?;
            ensure!(
                !row.cleared && row.intent.is_none(),
                "scratch object retired"
            );
            batch.push((o, row.etag.context("missing scratch upload")?));
        }
        parallel::transfer(b, batch, |backend, (o, tag)| {
            Ok((o.ordinal, Self::read_back(backend, o, &tag)?.body))
        })
        .into_iter()
        .collect()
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
            let index = objects.last().context("missing restore index")?;
            self.verify_object(b, index)?;
            self.downloaded(index)?;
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
            // Every block belongs to exactly one authenticated volume, even
            // when the volume crosses files or a file spans several volumes.
            let mut parts = objects.iter().flat_map(|o| {
                o.blocks.iter().scan(0, move |offset, block| {
                    let start = *offset;
                    *offset += block.length;
                    Some((o, block, start))
                })
            });
            let mut window = std::collections::VecDeque::new();
            for (index, e) in c.source.0.iter().enumerate().skip(1) {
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
                    let (o, block, start) = parts.next().context("missing restore part")?;
                    ensure!(
                        index == block.file && file.stream_position()? == block.offset,
                        "scratch block out of order"
                    );
                    let available = file
                        .metadata()?
                        .len()
                        .saturating_sub(file.stream_position()?)
                        as usize;
                    // Completed prefixes are fully hashed in the final staging
                    // scan. Avoid repeatedly scanning the same multi-GB prefix.
                    if self.parts_left.get().is_some() && available >= block.length {
                        file.seek_relative(block.length as i64)?;
                    } else if available >= block.length {
                        let mut bytes = vec![0; block.length];
                        file.read_exact(&mut bytes)?;
                        ensure!(sha(&bytes) == block.digest, "conflicting staged block");
                    } else {
                        let mut prefix = vec![0; available];
                        file.read_exact(&mut prefix)?;
                        if window.is_empty() {
                            window = self.restore_window(b, &objects[o.ordinal..], index)?;
                        }
                        let (ordinal, body) = window.front().context("empty restore window")?;
                        ensure!(*ordinal == o.ordinal, "unexpected restore volume");
                        let bytes = &body[start..start + block.length];
                        ensure!(bytes.starts_with(&prefix), "conflicting partial download");
                        self.lane_fence(a)?;
                        ensure!(
                            reservation.expires_at > now()
                                && fs2::available_space(&self.root)? as u128
                                    >= reservation.floor as u128
                                        + reservation.other_growth as u128
                                        + block.length as u128,
                            "restore headroom lost"
                        );
                        file.write_all(&bytes[prefix.len()..])?;
                    }
                    if start + block.length == o.length
                        && window
                            .front()
                            .is_some_and(|(ordinal, _)| *ordinal == o.ordinal)
                    {
                        self.downloaded(o)?;
                        window.pop_front();
                    }
                }
                file.set_permissions(std::fs::Permissions::from_mode(e.mode))?;
                file.sync_all()?;
                parent.sync_all()?;
            }
            ensure!(parts.next().is_none(), "unexpected scratch blocks");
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

    fn open_transfer(
        &self,
        a: &mut Artifact,
        b: &dyn ScratchBackend,
    ) -> Result<(Contents, Vec<Object>)> {
        self.fence()?;
        self.lane_fence(a)?;
        // A previously reserved spill can resume without reserve_spill.
        // Readback, restore and cleanup of older sets must still work.
        if matches!(a.phase, Reserved | Uploading) {
            Self::check_upload_tree(a)?;
        }
        self.bind_scope(b.scope())?;
        let set = a.set.as_ref().context("missing parked set")?;
        let mut c = set.contents(a, b.scope())?;
        let mut objects = c.objects(&set.manifest)?;
        b.authenticate_owner()?;
        self.upgrade_upload(a, &mut c, &mut objects)?;
        // A legacy set has no byte counters. Restore the exact denominators
        // from its existing immutable index without inventing timestamps.
        if c.archive.is_none()
            && matches!(a.phase, Uploading | Verifying | Restoring)
            && self.db.query_row::<bool, _, _>(
                "SELECT EXISTS(SELECT 1 FROM storage_objects WHERE set_id=? AND bytes IS NULL)",
                [c.set.to_string()],
                |r| r.get(0),
            )?
        {
            let tx = self.db.unchecked_transaction()?;
            for o in &objects {
                ensure!(tx.execute(
                    "UPDATE storage_objects SET bytes=?1 WHERE set_id=?2 AND ordinal=?3 AND binding=?4 AND (bytes IS NULL OR bytes=?1)",
                    params![o.length,o.set.to_string(),o.ordinal,o.key()])? == 1, "scratch binding conflict");
            }
            tx.commit()?;
        }
        Ok((c, objects))
    }

    pub(super) fn resume(&self, a: &mut Artifact, b: &dyn ScratchBackend) -> Result<()> {
        if matches!(
            a.phase,
            Reserved | Uploading | Verifying | Parked | Evicting
        ) {
            return self.resume_spills(std::slice::from_mut(a), b);
        }
        let (c, objects) = self.open_transfer(a, b)?;
        match a.phase {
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
        // A cache index can be much larger than a single local hashing block.
        let extra = local::PART - bytes + 1;
        a.manifest.0[1].path.extend(std::iter::repeat_n('x', extra));
        assert!(a.controller_manifest_fits(backend.scope())?);
        assert_eq!(
            a.controller_manifest_bytes(backend.scope())?,
            local::PART + 1
        );
        assert!(archive::index_fits(archive::VOLUME));
        assert!(!archive::index_fits(archive::VOLUME + 1));
        Ok(())
    }
}

#[cfg(test)]
mod archive_tests {
    use super::*;
    use crate::storage::tests::{Backend, reserve};
    use std::{fs, os::unix::fs::PermissionsExt};

    fn cache(s: &Store<'_>, files: usize) -> Result<Uuid> {
        cache_named(s, files, "accounts")
    }

    fn cache_named(s: &Store<'_>, files: usize, name: &str) -> Result<Uuid> {
        let id = s.allocate(229, Kind::Cache, "archive-test")?;
        let root = s.begin(id)?;
        let accounts = root.join(name);
        fs::create_dir(&accounts)?;
        for i in 0..files {
            fs::write(accounts.join(format!("{i}.0")), format!("block-{i:04}"))?;
        }
        fs::create_dir(root.join("empty-dir"))?;
        fs::write(root.join("empty"), "")?;
        freeze(s, id)?;
        Ok(id)
    }

    fn freeze(s: &Store<'_>, id: Uuid) -> Result<()> {
        s.close(id)?;
        for g in [
            Gate::Drained,
            Gate::NoStagedUsers,
            Gate::SafeForScratch,
            Gate::RestartQualified,
        ] {
            s.prove(id, g, &sha(b"checked"))?;
        }
        Ok(())
    }

    fn open<'a>(db: &'a Connection, root: &Path, generation: u64) -> Result<Store<'a>> {
        fs::set_permissions(root, fs::Permissions::from_mode(0o700))?;
        init(db)?;
        let mut s = Store::open(db, "test-node", root, generation)?;
        s.probe = Some(|_| Ok(()));
        Ok(s)
    }

    #[test]
    fn target_directories_block_the_whole_spill_before_reservation() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let db = Connection::open_in_memory()?;
        let s = open(&db, dir.path(), 1)?;
        let b = Backend::new();
        for name in ["target", "nested/target", "sub/crate/target/debug"] {
            let id = s.allocate(229, Kind::Cache, "archive-test")?;
            let root = s.begin(id)?;
            fs::create_dir_all(root.join(name))?;
            fs::write(root.join("data"), "keep")?;
            if name.ends_with("debug") {
                fs::write(root.join(name).join("binary"), "keep")?;
            }
            freeze(&s, id)?;
            let err = s
                .park_for_controller(id, sha(b"checked"), reserve(), &b)
                .unwrap_err();
            assert!(err.to_string().contains("target directory"));
            let a = s.load(id)?;
            assert_eq!(a.phase, Retained);
            assert!(a.set.is_none());
            s.check_tree(&a)?;
        }
        assert_eq!(b.object_count(), 0);
        assert_eq!(b.fetches.get(), 0);

        let id = s.allocate(229, Kind::Cache, "archive-test")?;
        let root = s.begin(id)?;
        fs::create_dir(root.join("target-data"))?;
        fs::write(root.join("target-data/target"), "regular file")?;
        freeze(&s, id)?;
        s.park_for_controller(id, sha(b"checked"), reserve(), &b)?;
        assert_eq!(b.object_count(), 2);
        Ok(())
    }

    #[test]
    fn thousands_of_files_use_one_data_put_and_one_restore_get() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let db = Connection::open_in_memory()?;
        let s = open(&db, dir.path(), 1)?;
        let id = cache(&s, 2048)?;
        let original = s.load(id)?.manifest;
        let b = Backend::new();
        let mut r = reserve();
        r.staging = original.logical();
        let set = s.park_for_controller(id, sha(b"checked"), r.clone(), &b)?;
        assert_eq!(b.object_count(), 2);
        let before = b.fetches.get();
        let path = s.restore(id, set, r, &b)?;
        assert_eq!(b.fetches.get() - before, 2); // authenticated index + volume
        assert!(path.join("empty-dir").is_dir());
        assert_eq!(fs::read(path.join("accounts/2037.0"))?, b"block-2037");
        assert!(s.load(id)?.manifest.same_data(&original));
        s.accept_restore(id, set, &format!("controller-{set}"), &sha(b"ok"), &b)?;
        assert_eq!(b.object_count(), 0);
        Ok(())
    }

    /// Recreate a V1 serial upload using only the old journal fields. One
    /// response is missing even though the corresponding PUT succeeded.
    fn legacy(s: &Store<'_>, b: &Backend, full: bool) -> Result<(Uuid, Uuid, Vec<String>)> {
        legacy_named(s, b, full, "accounts")
    }

    fn legacy_named(
        s: &Store<'_>,
        b: &Backend,
        full: bool,
        name: &str,
    ) -> Result<(Uuid, Uuid, Vec<String>)> {
        let id = cache_named(s, 8, name)?;
        let set = Uuid::new_v4();
        let mut a = s.load(id)?;
        let c = Contents {
            set,
            artifact: id,
            scope: b.scope().clone(),
            creator: a.creator.clone(),
            epoch: a.epoch,
            generation: a.generation,
            consumers: BTreeSet::from(["old".to_owned()]),
            controller: None,
            restart_cursor: sha(b"cursor"),
            archive: None,
            source: a.manifest.clone(),
            epoch_keys: false,
        };
        let manifest = serde_json::to_string(&c)?;
        assert!(!manifest.contains("\"archive\":"));
        assert!(!manifest.contains("\"epoch_keys\":"));
        let objects = c.objects(&manifest)?;
        assert_eq!(objects.len(), 9);
        a.set = Some(Set {
            repair: None,
            recipient: None,
            manifest: manifest.clone(),
            reservation: reserve(),
            staging: None,
            accepted: BTreeMap::new(),
            receipt: None,
        });
        s.save(&mut a, Reserved, "upload intent", &manifest)?;
        let root = local::open_dir(&s.lock, &id.to_string())?;
        let mut keys = vec![];
        for o in &objects {
            s.db.execute(
                "INSERT INTO storage_objects(set_id,ordinal,binding) VALUES(?,?,?)",
                params![set.to_string(), o.ordinal, o.key()],
            )?;
            if !full && o.ordinal >= 3 {
                continue;
            }
            let data = if o.manifest {
                manifest.as_bytes().to_vec()
            } else {
                archive::read(&root, &c.source, o)?
            };
            let tag = b.put_if_absent(o, &data)?;
            keys.push(o.key());
            if if full { !o.manifest } else { o.ordinal < 2 } {
                s.acknowledge(o, tag)?;
            }
        }
        s.save(
            &mut a,
            Uploading,
            "reserved immutable objects",
            &set.to_string(),
        )?;
        Ok((id, set, keys))
    }

    #[test]
    fn legacy_target_spill_cannot_upload_more_but_completed_sets_can_return() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let root = dir.path().join("target");
        fs::create_dir(&root)?;
        let db = Connection::open_in_memory()?;
        let s = open(&db, &root, 1)?;
        let b = Backend::new();
        let (id, _, keys) = legacy_named(&s, &b, false, "target")?;
        let err = s.resume(&mut s.load(id)?, &b).unwrap_err();
        assert!(err.to_string().contains("target directory"));
        assert_eq!(b.object_count(), keys.len());
        assert_eq!(b.fetches.get(), 0);
        assert_eq!(s.load(id)?.phase, Uploading);

        let (id, set, _) = legacy_named(&s, &b, true, "target")?;
        let mut a = s.load(id)?;
        // Model the last pre-upgrade acknowledgement and transition to readback.
        let index = a.set.as_ref().unwrap();
        let objects = index.contents(&a, b.scope())?.objects(&index.manifest)?;
        let manifest = objects.last().unwrap();
        s.acknowledge(manifest, b.fetch(manifest)?.unwrap().etag)?;
        s.save(
            &mut a,
            Verifying,
            "verify all remote bytes",
            &set.to_string(),
        )?;
        s.resume(&mut a, &b)?;
        let path = s.restore(id, set, reserve(), &b)?;
        assert_eq!(fs::read(path.join("target/0.0"))?, b"block-0000");
        s.accept_restore(id, set, "old", &sha(b"accepted"), &b)?;
        assert_eq!(b.object_count(), keys.len());
        Ok(())
    }

    #[test]
    fn migration_reconciles_lost_reply_and_keeps_old_blobs_until_restore() -> Result<()> {
        for full in [false, true] {
            let dir = tempfile::tempdir()?;
            let db = Connection::open_in_memory()?;
            let b = Backend::new();
            let (id, set, keys) = legacy(&open(&db, dir.path(), 1)?, &b, full)?;
            let s = open(&db, dir.path(), 2)?;
            assert_eq!(s.recover(Some(&b))?[0].phase, RemoteOnly);
            let a = s.load(id)?;
            let index = a.set.as_ref().unwrap();
            let c = index.contents(&a, b.scope())?;
            let objects = c.objects(&index.manifest)?;
            assert_eq!(objects.len(), if full { 9 } else { 5 });
            assert_eq!(b.object_count(), objects.len());
            for (old, new) in keys.iter().zip(&objects) {
                assert_eq!(old, &new.key());
                assert!(s.lookup(new)?.etag.is_some());
            }
            assert_eq!(c.archive.is_none(), full);
            drop(s);
            let s = open(&db, dir.path(), 3)?;
            let root = s.restore(id, set, reserve(), &b)?;
            for i in 0..8 {
                assert_eq!(
                    fs::read_to_string(root.join(format!("accounts/{i}.0")))?,
                    format!("block-{i:04}")
                );
            }
            s.accept_restore(id, set, "old", &sha(b"accepted"), &b)?;
            assert_eq!(b.object_count(), 0);
        }
        Ok(())
    }

    #[test]
    fn restore_window_respects_journal_order_file_boundary_and_tick_limit() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let db = Connection::open_in_memory()?;
        let b = Backend::new();
        let s = open(&db, dir.path(), 1)?;
        let (id, _, _) = legacy(&s, &b, true)?;
        s.recover(Some(&b))?;
        let a = s.load(id)?;
        let set = a.set.as_ref().unwrap();
        let mut objects = set.contents(&a, b.scope())?.objects(&set.manifest)?;
        assert_eq!(
            db.query_row("SELECT count(bytes) FROM storage_objects", [], |r| r
                .get::<_, usize>(0))?,
            objects.len()
        );
        // Simulate six consecutive volumes of one file using small V1
        // objects. Their keys depend only on content, ordinal and scope.
        for o in &mut objects[..6] {
            o.blocks[0].file = 0;
        }
        let before = b.fetches.get();
        let first = s.restore_window(&b, &objects, 0)?;
        assert_eq!(first.len(), archive::BATCH);
        assert_eq!(first[3], (3, b"block-0003".to_vec()));
        assert_eq!(s.restore_window(&b, &objects[4..], 0)?.len(), 2);
        s.parts_left.set(Some(1));
        assert_eq!(s.restore_window(&b, &objects, 0)?.len(), 1);
        assert!(
            s.restore_window(&b, &objects, 0)
                .unwrap_err()
                .is::<BatchComplete>()
        );
        assert_eq!(b.fetches.get() - before, 7);
        Ok(())
    }

    #[test]
    fn archive_upgrade_is_atomic_and_rejects_ambiguous_history() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let db = Connection::open_in_memory()?;
        let b = Backend::new();
        let s = open(&db, dir.path(), 1)?;
        let (id, _, _) = legacy(&s, &b, false)?;
        let before = s.load(id)?;
        db.execute_batch("CREATE TRIGGER fail_upgrade BEFORE INSERT ON storage_journal BEGIN SELECT RAISE(ABORT,'forced rollback'); END;")?;
        assert!(s.resume(&mut s.load(id)?, &b).is_err());
        assert_eq!(
            before.set.unwrap().manifest,
            s.load(id)?.set.unwrap().manifest
        );
        assert_eq!(
            db.query_row("SELECT count(*) FROM storage_objects", [], |r| r
                .get::<_, usize>(0))?,
            9
        );
        db.execute_batch("DROP TRIGGER fail_upgrade; UPDATE storage_objects SET etag='unexpected' WHERE ordinal=6;")?;
        assert!(s.resume(&mut s.load(id)?, &b).is_err());
        assert_eq!(b.object_count(), 3);
        assert!(dir.path().join(id.to_string()).exists());
        Ok(())
    }

    #[test]
    fn volume_boundaries_preserve_order_and_detect_bad_content() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let db = Connection::open_in_memory()?;
        let b = Backend::new();
        let s = open(&db, dir.path(), 1)?;
        let mut source = s.load(cache(&s, 2)?)?.manifest;
        let set = Uuid::new_v4();
        let layout = Some(archive::Layout::new(0));
        let a = archive::volumes(b.scope(), set, &source, layout)?;
        assert_eq!(a.len(), 1);
        a[0].verify(b"block-0000block-0001")?;
        assert!(a[0].verify(b"block-0001block-0000").is_err());
        assert!(a[0].verify(b"block-0000block-0002").is_err());
        assert!(a[0].verify(b"block-0000").is_err());
        assert!(archive::volumes(b.scope(), set, &source, Some(archive::Layout::new(3))).is_err());
        // No large allocation or disk write needed for the boundary model.
        let first = source.0.iter_mut().find(|e| e.size > 0).unwrap();
        first.size = archive::VOLUME as u64 + 1;
        first.parts = vec![sha(b"fixture"); archive::VOLUME / local::PART + 1];
        let a = archive::volumes(b.scope(), set, &source, layout)?;
        assert_eq!(a.len(), 2);
        assert_eq!(a[0].length, archive::VOLUME);
        assert_eq!(a[1].blocks[0].offset, archive::VOLUME as u64);
        assert_eq!(a[1].length, 11);
        assert_eq!(a[1].blocks.len(), 2);
        Ok(())
    }
}
