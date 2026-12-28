use super::*;
use anyhow::bail;
use serde_json::{Value, json};
use std::{fs, io::Write, os::unix::fs::PermissionsExt};
use uuid::Uuid;

pub(super) fn private_dir(directory: &Path) -> Result<()> {
    absolute(directory)?;
    let m = directory.symlink_metadata()?;
    ensure!(
        directory.canonicalize()? == directory
            && m.is_dir()
            && m.uid() == unsafe { libc::geteuid() }
            && m.mode() & 0o777 == 0o700,
        "journal must be a private owned directory"
    );
    Ok(())
}

/// A crash can leave an unreferenced temporary inode. It cannot leave a
/// partial authoritative record or replace a different committed record.
pub(super) fn commit(directory: &Path, name: &str, body: &[u8]) -> Result<Bound> {
    commit_checked(directory, name, body, || Ok(()))
}

fn commit_checked(
    directory: &Path,
    name: &str,
    body: &[u8],
    guard: impl FnOnce() -> Result<()>,
) -> Result<Bound> {
    private_dir(directory)?;
    let path = directory.join(name);
    let tmp = directory.join(format!(".pending-{}", Uuid::new_v4()));
    let mut f = File::options()
        .write(true)
        .mode(0o600)
        .create_new(true)
        .open(&tmp)?;
    f.write_all(body)?;
    f.set_permissions(fs::Permissions::from_mode(0o400))?;
    f.sync_all()?;
    // RENAME_NOREPLACE also avoids a crash between hard-link and unlink
    // leaving the authoritative file with link count 2.
    use std::{ffi::CString, os::unix::ffi::OsStrExt};
    let src = CString::new(tmp.as_os_str().as_bytes())?;
    let dst = CString::new(path.as_os_str().as_bytes())?;
    // A sync can stall. Check again at the publication boundary, while the
    // candidate is still private and any earlier landing is untouched.
    if let Err(error) = guard() {
        fs::remove_file(tmp)?;
        return Err(error);
    }
    // SAFETY: Both stable paths are NUL terminated for the duration of the syscall.
    if unsafe {
        libc::renameat2(
            libc::AT_FDCWD,
            src.as_ptr(),
            libc::AT_FDCWD,
            dst.as_ptr(),
            libc::RENAME_NOREPLACE,
        )
    } != 0
    {
        let e = std::io::Error::last_os_error();
        fs::remove_file(tmp)?;
        if e.kind() != std::io::ErrorKind::AlreadyExists {
            return Err(e.into());
        }
    }
    File::open(directory)?.sync_all()?;
    let bound = Bound {
        path,
        sha256: digest(body),
    };
    bound.verify()?;
    Ok(bound)
}

pub(super) fn existing(path: &Path) -> Result<Option<Bound>> {
    match path.symlink_metadata() {
        Ok(m) => {
            // A landing can contain up to 10,000 part-event references.
            ensure!(
                m.len() <= 16 * 1024 * 1024
                    && m.mode() & 0o222 == 0
                    && m.uid() == unsafe { libc::geteuid() },
                "untrusted journal entry"
            );
            let file = open_file(path)?;
            let mut bytes = Vec::new();
            file.take(m.len() + 1).read_to_end(&mut bytes)?;
            let b = Bound {
                path: path.to_owned(),
                sha256: digest(&bytes),
            };
            b.verify()?;
            Ok(Some(b))
        }
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(None),
        Err(e) => Err(e.into()),
    }
}

fn identifier(s: &str) -> bool {
    !s.is_empty()
        && s.len() <= 256
        && s.bytes()
            .all(|b| b.is_ascii_alphanumeric() || b"._:-".contains(&b))
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct SupervisorPlan {
    pub epoch: u64,
    pub attempt_id: String,
    pub operation_id: String,
    pub generation: u64,
    pub destination: Destination,
    pub delivery: Delivery,
    pub archive_sha256: String,
    pub archive_length: u64,
    /// Only assigned after the parent proves an owned immutable handoff.
    pub staged_etag: Option<String>,
    /// An exclusive, markerless replacement. Preserve the exact original
    /// serialized plan and every historical order digest when absent.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub replace_archive: Option<ArchiveReplacement>,
    pub uploader_sha256: String,
}

impl SupervisorPlan {
    // Forecast hint only. Mirror the uploader's supervised staged pin,
    // including the exact number of multipart boundaries for this order.
    pub(crate) fn has_staged_layout(&self) -> bool {
        let Some((hash, count)) = self.staged_etag.as_deref().and_then(|t| t.split_once('-'))
        else {
            return false;
        };
        let mib = self.delivery.part_size_mib;
        if self.replace_archive.is_some() || !(5..=5120).contains(&mib) {
            return false;
        }
        let parts = self.archive_length.div_ceil(mib << 20);
        (1..=10_000).contains(&parts) && lower_hex(hash, 32) && count == parts.to_string()
    }

    pub(super) fn body(&self, verify: bool) -> Result<(Vec<String>, Vec<u8>)> {
        self.destination.validate()?;
        ensure!(
            self.epoch == self.delivery.epoch
                && identifier(&self.attempt_id)
                && identifier(&self.operation_id)
                && self.generation > 0
                && self.archive_length > 0
                && lower_hex(&self.archive_sha256, 64)
                && lower_hex(&self.uploader_sha256, 64),
            "incomplete supervised upload"
        );
        if let Some(tag) = &self.staged_etag {
            etag(tag)?;
        }
        if let Some(old) = &self.replace_archive {
            ensure!(
                !verify && self.staged_etag.is_none(),
                "conflicting replacement plan"
            );
            old.validate(&self.archive_sha256)?;
        }
        let args = self.delivery.args(verify)?;
        ensure!(
            self.archive_length
                .div_ceil(self.delivery.part_size_mib << 20)
                <= 10_000,
            "too many parts"
        );
        let bytes = serde_json::to_vec(
            &json!({"schema":"generation-supervisor-sync-v1","plan":self,"args":args}),
        )?;
        ensure!(bytes.len() <= 65536, "oversized supervised plan");
        Ok((args, bytes))
    }

    pub(crate) fn check_destination(&self, row: &InventoryEntry, verify: bool) -> Result<()> {
        use InventoryState::*;
        row.validate()?;
        ensure!(row.epoch == self.epoch, "wrong destination epoch");
        if let Some(old) = &self.replace_archive {
            old.validate(&self.archive_sha256)?;
            ensure!(
                !verify && self.staged_etag.is_none() && old.matches(row),
                "replacement target changed before execution"
            );
        } else {
            ensure!(
                matches!(
                    (row.state, verify),
                    (Missing, false) | (ArchiveOnly, false) | (ReadyPair, true)
                ) && row.archive_etag == self.staged_etag,
                "destination changed before execution"
            );
        }
        Ok(())
    }

    pub(super) fn completion_condition(&self) -> (&'static str, &str) {
        match &self.replace_archive {
            Some(old) => ("if_match", &old.etag),
            None => ("if_none_match", "*"),
        }
    }

    pub(super) fn completion_matches(&self, complete: &Value) -> bool {
        let (key, value) = self.completion_condition();
        complete[key] == value
            && !(complete.get("if_match").is_some() && complete.get("if_none_match").is_some())
    }

    pub(super) fn create_intent(&self) -> Result<Value> {
        let mut intent = json!({
            "key": archive_key(self.epoch)?, "length": self.archive_length,
            "sha256": self.archive_sha256, "part_size": self.delivery.part_size_mib << 20
        });
        if let Some(old) = &self.replace_archive {
            intent["replacement_verified"] = json!(old);
        }
        Ok(intent)
    }

    /// Call only after locking the destination, pinning this generation at
    /// the writer broker, and persisting an exclusive effect in the parent.
    pub fn prepare(&self, dir: &Path) -> Result<Vec<String>> {
        self.prepare_mode(dir, false)
    }
    pub fn prepare_verify(&self, dir: &Path) -> Result<Vec<String>> {
        ensure!(
            self.staged_etag.is_some(),
            "verify needs an existing immutable pair"
        );
        self.prepare_mode(dir, true)
    }
    fn prepare_mode(&self, dir: &Path, verify: bool) -> Result<Vec<String>> {
        let (mut args, bytes) = self.body(verify)?;
        private_dir(dir)?;
        ensure!(
            !dir.starts_with(&self.delivery.directory)
                && !dir.join("disarmed").try_exists()?
                && !dir.join("started.json").try_exists()?,
            "already started, disarmed or unsafe journal"
        );
        self.delivery.reader_plan.verify()?;
        let plan = commit(dir, "plan.json", &bytes)?;
        args.extend([
            "--supervisor-plan".into(),
            absolute(&plan.path)?.into(),
            "--supervisor-plan-sha256".into(),
            plan.sha256,
        ]);
        Ok(args)
    }
    /// An acknowledged revocation prevents future sends. Never hand over
    /// the external authority until the original executor is also drained.
    pub fn disarm(&self, dir: &Path) -> Result<()> {
        let plan = existing(&dir.join("plan.json"))?.context("missing plan")?;
        ensure!(
            plan.sha256 == digest(&self.body(false)?.1)
                || plan.sha256 == digest(&self.body(true)?.1),
            "wrong revocation target"
        );
        commit(dir, "disarmed", plan.sha256.as_bytes())?;
        Ok(())
    }

    fn check_parts(
        &self,
        etag: &str,
        local_composite: Option<&str>,
        mut event: impl FnMut(&str) -> Result<Value>,
    ) -> Result<()> {
        let key = archive_key(self.epoch)?;
        let part = self.delivery.part_size_mib << 20;
        ensure!(
            event("create-intent")? == self.create_intent()?,
            "multipart intent changed"
        );
        let id = event("upload-id")?;
        ensure!(
            id["key"] == key && id["upload_id"].as_str().is_some_and(|s| !s.is_empty()),
            "missing owned multipart ID"
        );
        let count = self.archive_length.div_ceil(part);
        let mut md5 = md5::Md5::new();
        let mut hash = Sha256::new();
        for i in 1..=count {
            let ack = event(&format!("part-{i}"))?;
            let tag = ack["etag"].as_str().context("missing part ETag")?;
            let sha = ack["sha256"].as_str().context("missing part hash")?;
            ensure!(
                ack["number"] == i
                    && ack["length"] == part.min(self.archive_length - (i - 1) * part)
                    && ack["md5"] == tag
                    && lower_hex(tag, 32)
                    && lower_hex(sha, 64),
                "wrong acknowledged part"
            );
            md5.update(hex::decode(tag)?);
            hash.update(hex::decode(sha)?);
        }
        use base64::Engine;
        let composite = base64::engine::general_purpose::STANDARD.encode(hash.finalize());
        let (condition, value) = self.completion_condition();
        let expected = json!({
            "key":key, "parts":count, "etag":etag,
            "composite_sha256":composite, (condition):value
        });
        ensure!(
            local_composite.is_none_or(|expected| composite == expected)
                && format!("{:x}-{count}", md5.finalize()) == etag
                && event("complete-intent")? == expected,
            "wrong multipart completion"
        );
        Ok(())
    }

    /// Reconcile one prior terminal delivery against the exact current pair.
    /// Returns (proved multipart ownership, proved marker intent). A missing
    /// object cannot resolve an uncertain create or an unacknowledged commit.
    pub fn predecessor(
        &self,
        dir: &Path,
        verify: bool,
        row: &InventoryEntry,
    ) -> Result<(bool, bool)> {
        row.validate()?;
        ensure!(row.epoch == self.epoch, "foreign predecessor");
        if !dir.try_exists()? {
            return Ok((false, false));
        }
        private_dir(dir)?;
        let exists = |name: &str| existing(&dir.join(format!("{name}.json")));
        let Some(plan) = exists("plan")? else {
            ensure!(
                fs::read_dir(dir)?.next().is_none(),
                "orphaned delivery journal"
            );
            return Ok((false, false));
        };
        ensure!(
            plan.sha256 == digest(&self.body(verify)?.1),
            "previous delivery intent changed"
        );
        let event = |name: &str| -> Result<Value> {
            let b = exists(name)?.context("missing delivery event")?;
            let v: Value = serde_json::from_slice(&b.read()?)?;
            ensure!(
                v["event"] == name
                    && v["plan_sha256"] == plan.sha256
                    && v["at_unix_millis"].as_u64().is_some_and(|t| t > 0),
                "invalid previous event"
            );
            Ok(v["detail"].clone())
        };
        let create = exists("create-intent")?.is_some();
        let commit = exists("commit-intent")?.is_some();
        if !create {
            for key in ["upload-id", "part-1", "complete-intent"] {
                ensure!(exists(key)?.is_none(), "orphaned multipart event")
            }
            if let Some(old) = &self.replace_archive {
                ensure!(
                    !commit && exists("staged")?.is_none(),
                    "replacement bypassed multipart creation"
                );
                // An interrupted read of the old archive creates no upload
                // rights. It is safe to start over with an unchanged pin.
                if old.matches(row) {
                    return Ok((false, false));
                }
            }
        }
        if row.state == InventoryState::Missing {
            ensure!(
                !create
                    && !commit
                    && self.staged_etag.is_none()
                    && self.replace_archive.is_none()
                    && exists("staged")?.is_none(),
                "unresolved multipart or marker intent, preserve the original upload"
            );
            return Ok((false, false));
        }
        let tag = row.archive_etag.as_deref().context("no staged archive")?;
        ensure!(
            row.archive_length == Some(self.archive_length)
                && row.archive_metadata_sha256.as_ref() == Some(&self.archive_sha256),
            "staged bytes changed"
        );
        if create {
            ensure!(
                !verify
                    && self.staged_etag.is_none()
                    && event("local-accepted")?["sha256"] == self.archive_sha256,
                "unqualified multipart creator"
            );
            self.check_parts(tag, None, event)?;
        } else if let Some(old) = &self.staged_etag {
            ensure!(old == tag, "staging identity changed");
        }
        if commit {
            let v = event("commit-intent")?;
            let staged = event("staged")?;
            ensure!(
                !verify
                    && (create || self.staged_etag.is_some())
                    && row.state == InventoryState::ReadyPair
                    && event("local-accepted")?["sha256"] == self.archive_sha256
                    && staged["length"] == self.archive_length
                    && staged["etag"] == tag
                    && event("bytes-verified")?
                        == json!({"length": self.archive_length, "etag": tag, "sha256": self.archive_sha256})
                    && v["key"] == checksum_key(self.epoch)?
                    && v["archive_etag"] == tag
                    && v["if_none_match"] == "*"
                    && v["body"] == json!(checksum_bytes(self.epoch, &self.archive_sha256)?)
                    && v["playback"] == event("playback-verified")?,
                "ambiguous marker commit"
            );
        }
        Ok((create, commit))
    }

    /// Re-validate retained evidence after the scope drained. The worker
    /// already verified the local 250GB archive and the authenticated pair.
    pub fn check_landing(&self, dir: &Path, wrapper: &Value, proof: &Value) -> Result<()> {
        let receipt: Bound = serde_json::from_value(proof["receipt"].clone())?;
        let pair: Pair = serde_json::from_value(proof["pair"].clone())?;
        ensure!(
            wrapper["schema"] == "generation-supervisor-landing-v1"
                && wrapper["writer_generation"] == self.generation
                && wrapper["attempt_id"] == self.attempt_id
                && wrapper["operation_id"] == self.operation_id
                && wrapper["epoch"] == self.epoch
                && wrapper["delivery"] == *proof
                && proof["destination"] == json!(self.destination)
                && proof["epoch"] == self.epoch
                && proof["archive_sha256"] == self.archive_sha256
                && proof["reader_plan"] == json!(self.delivery.reader_plan)
                && receipt.path
                    == self
                        .delivery
                        .receipt_directory
                        .join(format!("epoch-{}.r2.json", self.epoch))
                && wrapper["identity"]
                    == digest(&serde_json::to_vec(&json!([self.destination, pair]))?),
            "wrong landing identity"
        );
        let head = pair.archive.as_ref().context("missing committed archive")?;
        ensure!(
            head.length == self.archive_length,
            "committed length changed"
        );
        checked_boundary(proof, self.epoch)?;
        let plan: Bound = serde_json::from_value(wrapper["plan"].clone())?;
        ensure!(
            plan.path == dir.join("plan.json")
                && existing(&plan.path)?.as_ref() == Some(&plan)
                && (plan.sha256 == digest(&self.body(false)?.1)
                    || plan.sha256 == digest(&self.body(true)?.1)),
            "landing plan changed"
        );
        let events: Vec<Bound> = serde_json::from_value(wrapper["events"].clone())?;
        ensure!(
            events
                .iter()
                .any(|b| b.path == dir.join("marker-observed.json")),
            "missing marker confirmation"
        );
        for b in events {
            ensure!(
                b.path.parent() == Some(dir) && existing(&b.path)?.as_ref() == Some(&b),
                "changed delivery event"
            );
        }
        Ok(())
    }

    pub(super) fn events(
        &self,
        dir: &Path,
        proof: &VerifiedDelivery,
        local_composite: &str,
        guard: &mut dyn FnMut() -> Result<()>,
    ) -> Result<(Bound, Vec<Bound>)> {
        private_dir(dir)?;
        let plan = existing(&dir.join("plan.json"))?.context("absent upload intent")?;
        let verify = self.replace_archive.is_none() && plan.sha256 == digest(&self.body(true)?.1);
        ensure!(
            verify || plan.sha256 == digest(&self.body(false)?.1),
            "wrong upload generation or intent"
        );
        let mut events = Vec::new();
        let mut event = |kind: &str| -> Result<Value> {
            // A multipart journal may contain 10,000 part acknowledgements.
            guard()?;
            let r = existing(&dir.join(format!("{kind}.json")))?
                .with_context(|| format!("missing {kind}"))?;
            let v: Value = serde_json::from_slice(&r.read()?)?;
            ensure!(
                v["event"] == kind
                    && v["plan_sha256"] == plan.sha256
                    && v["at_unix_millis"].as_u64().is_some_and(|t| t > 0),
                "unbound upload event"
            );
            events.push(r);
            Ok(v["detail"].clone())
        };
        let archive = proof.pair.archive.as_ref().context("archive")?;
        ensure!(
            self.epoch == proof.epoch
                && self.destination == proof.destination
                && self.archive_sha256 == proof.archive_sha256
                && self.archive_length == archive.length
                && self.staged_etag.as_ref().is_none_or(|x| x == &archive.etag),
            "wrong generation output"
        );
        ensure!(
            event("started")?["pid"].as_u64().is_some_and(|pid| pid > 1),
            "missing uploader PID"
        );
        let local = event("local-accepted")?;
        ensure!(
            local["sha256"] == self.archive_sha256,
            "unbound local acceptance"
        );
        for (field, key) in [
            ("archive", archive_key(self.epoch)?),
            ("checksum", checksum_key(self.epoch)?),
        ] {
            let m = open_file(&self.delivery.directory.join(key))?.metadata()?;
            ensure!(
                local[field]
                    == json!({"device":m.dev(),"inode":m.ino(),"length":m.len(),"modified_seconds":m.mtime(),"modified_nanoseconds":m.mtime_nsec()}),
                "local file changed after acceptance"
            );
        }
        if self.staged_etag.is_some() {
            for event in ["create-intent", "upload-id", "part-1", "complete-intent"] {
                ensure!(
                    existing(&dir.join(format!("{event}.json")))?.is_none(),
                    "unexpected upload in staged recovery"
                );
            }
        } else {
            self.check_parts(&archive.etag, Some(local_composite), &mut event)?;
        }
        ensure!(
            event("staged")?
                == json!({"etag":archive.etag,"length":self.archive_length,"native_composite_sha256":archive.checksum_sha256})
                && event("bytes-verified")?
                    == json!({"etag":archive.etag,"length":self.archive_length,"sha256":self.archive_sha256})
                && event("playback-verified")? == json!(proof.remote),
            "inconsistent staged readback"
        );
        if !verify {
            ensure!(
                event("commit-intent")?
                    == json!({"key":checksum_key(self.epoch)?,"if_none_match":"*","body":checksum_bytes(self.epoch,&self.archive_sha256)?,
                "archive_etag":archive.etag,"playback":proof.remote}),
                "missing or inconsistent commit intent"
            );
            ensure!(
                event("marker-response")?["confirmed"].is_boolean(),
                "missing marker acknowledgement state"
            );
        } else if dir.join("commit-intent.json").try_exists()?
            || dir.join("marker-response.json").try_exists()?
        {
            bail!("unexpected mutation intent in verification");
        }
        let marker = event("marker-observed")?;
        let object = proof.pair.checksum.as_ref().context("marker absent")?;
        ensure!(
            marker["key"] == checksum_key(self.epoch)?
                && marker["etag"] == object.etag
                && marker["sha256"] == proof.sidecar_body_sha256
                && marker["version"] == json!(object.version)
                && (marker["modified_unix_seconds"].is_null()
                    || marker["modified_unix_seconds"].is_u64()),
            "marker observation changed"
        );
        // The receipt can survive a process exit just before its optional
        // acknowledgement. The previous steps and authenticated pair cannot.
        if dir.join("receipt.json").try_exists()? {
            ensure!(
                event("receipt")? == json!(proof.receipt),
                "archive receipt changed"
            );
        }
        Ok((plan, events))
    }

    pub fn accept(&self, dir: &Path, live: &LiveR2) -> Result<VerifiedDelivery> {
        self.accept_checked(dir, live, || Ok(()))
    }

    /// As [Self::accept], polling on every local archive read (at most 256
    /// KiB), during journal validation and immediately before landing.
    pub(crate) fn accept_checked(
        &self,
        dir: &Path,
        live: &LiveR2,
        mut guard: impl FnMut() -> Result<()>,
    ) -> Result<VerifiedDelivery> {
        ensure!(
            self.destination == live.destination,
            "delivery destination changed"
        );
        let (proof, composite) = live.verify_with_composite(&self.delivery, &mut guard)?;
        let (plan, events) = self.events(dir, &proof, &composite, &mut guard)?;
        let path = dir.join("landing.json");
        let accepted = if let Some(b) = existing(&path)? {
            let v: Value = serde_json::from_slice(&b.read()?)?;
            v["accepted_at_utc"]
                .as_str()
                .context("landing time")?
                .to_string()
        } else {
            chrono::Utc::now().to_rfc3339()
        };
        let find = |name: &str| -> Result<Option<Value>> {
            events
                .iter()
                .find(|b| b.path == dir.join(name))
                .map(|b| Ok(serde_json::from_slice::<Value>(&b.read()?)?))
                .transpose()
        };
        let marker = find("marker-observed.json")?.context("missing observed marker")?;
        let response = find("marker-response.json")?;
        let provenance = if response
            .as_ref()
            .is_some_and(|r| r["detail"]["confirmed"] == true)
        {
            "acknowledged"
        } else if response.is_some() {
            "ambiguous-reconciled"
        } else {
            "existing-pair"
        };
        let id = digest(&serde_json::to_vec(&json!([self.destination, proof.pair]))?);
        guard()?;
        commit_checked(
            dir,
            "landing.json",
            &serde_json::to_vec(&json!({
                "schema":"generation-supervisor-landing-v1","identity":id,"epoch":self.epoch,"attempt_id":self.attempt_id,
                "operation_id":self.operation_id,"writer_generation":self.generation,"plan":plan,"events":events,
                "accepted_at_utc":accepted,"delivery":proof,"marker_provenance":provenance,
                "marker_first_observed_millis":marker["at_unix_millis"],
                "marker_modified_seconds":marker["detail"]["modified_unix_seconds"]
            }))?,
            guard,
        )?;
        Ok(proof)
    }
}

#[test]
fn guard_refusal_at_rename_never_publishes_or_replaces_a_landing() -> Result<()> {
    let root = super::tests::tmp();
    let dir = root.path();
    let path = dir.join("landing.json");
    for existing_landing in [false, true] {
        let prior = if existing_landing {
            Some(commit(dir, "landing.json", b"original")?)
        } else {
            None
        };
        let error = commit_checked(dir, "landing.json", b"candidate", || {
            // The final poll runs after staging, immediately before rename.
            assert_eq!(
                fs::read_dir(dir)?.count(),
                usize::from(existing_landing) + 1
            );
            assert_eq!(existing(&path)?, prior);
            bail!("landing guard stopped")
        })
        .unwrap_err();
        assert_eq!(error.to_string(), "landing guard stopped");
        assert_eq!(existing(&path)?, prior);
        assert_eq!(fs::read_dir(dir)?.count(), usize::from(existing_landing));
    }
    Ok(())
}
