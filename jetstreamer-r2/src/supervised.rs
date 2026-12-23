//! Optional parent-supervised sync. Activated only by the two trailing plan
//! arguments. A generation owns one private operation directory. A durable
//! event precedes each mutating boundary; replaying an intent never resends it.
//! Cross-host fencing belongs to the parent credential broker. Local revocation
//! stops *future* requests; outstanding requests must drain before handoff.
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    fs::File,
    io::{Read, Write},
    os::unix::fs::{MetadataExt, OpenOptionsExt, PermissionsExt},
    path::{Path, PathBuf},
    sync::OnceLock,
    time::{SystemTime, UNIX_EPOCH},
};

static ACTIVE: OnceLock<Session> = OnceLock::new();

pub(super) struct Session {
    directory: PathBuf,
    identity: (u64, u64),
    digest: String,
    pub(super) plan: Value,
    pub(super) verify: bool,
    pub(super) replacement: Option<Replacement>,
}

/// The old object is a precondition for this single archive write. It is
/// never the expected identity for post-upload verification or publication.
#[derive(serde::Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Replacement {
    pub(super) etag: String,
    pub(super) length: u64,
    pub(super) sha256: String,
}

impl Replacement {
    fn parse(p: &Value, verify: bool) -> Result<Option<Self>> {
        ensure!(
            p.get("overwrite_existing").is_none(),
            "unscoped archive overwrite"
        );
        let Some(raw) = p.get("replace_archive") else {
            return Ok(None);
        };
        let old: Self = serde_json::from_value(raw.clone())?;
        let pin = super::StagedArchivePin::new(&old.etag, old.length)?;
        let new = p["archive_sha256"]
            .as_str()
            .context("missing new SHA-256")?;
        let hex = |s: &str| {
            s.len() == 64
                && s.bytes()
                    .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
        };
        ensure!(
            !verify
                && p.get("staged_etag") == Some(&Value::Null)
                && pin.etag == old.etag
                && hex(&old.sha256)
                && hex(new)
                && old.sha256 != new,
            "invalid markerless archive replacement"
        );
        Ok(Some(old))
    }

    pub(super) fn check(&self, remote: Option<&super::RemoteArchive>, marker: bool) -> Result<()> {
        let remote = remote.context("replacement target disappeared")?;
        ensure!(
            !marker
                && remote.etag == self.etag
                && remote.length == self.length
                && remote.metadata_sha256.as_ref() == Some(&self.sha256),
            "replacement target changed"
        );
        Ok(())
    }
}

fn check_root(path: &Path) -> Result<(u64, u64)> {
    let m = path.symlink_metadata()?;
    ensure!(
        path.is_absolute()
            && path.canonicalize()? == path
            && m.is_dir()
            && m.uid() == unsafe { libc::geteuid() }
            && m.mode() & 0o777 == 0o700,
        "unsafe supervisor root"
    );
    Ok((m.dev(), m.ino()))
}

impl Session {
    /// The standalone overwrite switch is never valid under supervision.
    /// Conditional replacement is selected only by the signed-off plan.
    pub(super) fn check_upload_scope(&self, key: &str, overwrite_existing: bool) -> Result<()> {
        let epoch = self.plan["epoch"]
            .as_u64()
            .context("missing upload epoch")?;
        ensure!(
            !self.verify
                && !overwrite_existing
                && self.plan.get("staged_etag") == Some(&Value::Null)
                && self.replacement.is_some() == self.plan.get("replace_archive").is_some()
                && key == format!("epoch-{epoch}.jet"),
            "supervised upload scope changed"
        );
        Ok(())
    }

    fn read(&self) -> Result<Value> {
        ensure!(
            check_root(&self.directory)? == self.identity
                && !self.directory.join("disarmed").try_exists()?,
            "supervisor operation revoked"
        );
        let path = self.directory.join("plan.json");
        let f = File::options()
            .read(true)
            .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
            .open(path)?;
        let m = f.metadata()?;
        ensure!(
            m.is_file()
                && m.nlink() == 1
                && m.uid() == unsafe { libc::geteuid() }
                && m.mode() & 0o777 == 0o400
                && m.len() <= 65536,
            "unsafe supervisor plan"
        );
        let mut bytes = Vec::new();
        f.take(65537).read_to_end(&mut bytes)?;
        ensure!(
            bytes.len() as u64 == m.len() && format!("{:x}", Sha256::digest(&bytes)) == self.digest,
            "changed supervisor plan"
        );
        Ok(serde_json::from_slice(&bytes)?)
    }

    pub(super) fn record(&self, kind: &str, detail: Value) -> Result<()> {
        self.read()?;
        let mut f = tempfile::NamedTempFile::new_in(&self.directory)?;
        let event = json!({
            "event":kind,"plan_sha256":self.digest,"at_unix_millis":SystemTime::now().duration_since(UNIX_EPOCH)?.as_millis(),
            "detail":detail
        });
        f.write_all(&serde_json::to_vec(&event)?)?;
        f.as_file()
            .set_permissions(std::fs::Permissions::from_mode(0o400))?;
        f.as_file().sync_all()?;
        f.persist_noclobber(self.directory.join(format!("{kind}.json")))?;
        File::open(&self.directory)?.sync_all()?;
        self.read()?;
        Ok(())
    }

    /// Preserve the first observed version and its original timestamp even
    /// if the final authenticated GET is made after an ambiguous PUT reply.
    pub(super) fn marker(&self, detail: Value) -> Result<()> {
        self.read()?;
        let path = self.directory.join("marker-observed.json");
        if !path.try_exists()? {
            return self.record("marker-observed", detail);
        }
        let f = File::options()
            .read(true)
            .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
            .open(path)?;
        let m = f.metadata()?;
        ensure!(
            m.is_file()
                && m.nlink() == 1
                && m.uid() == unsafe { libc::geteuid() }
                && m.len() < 16384
                && m.mode() & 0o777 == 0o400,
            "unsafe marker record"
        );
        let original: Value = serde_json::from_reader(f)?;
        ensure!(
            original["event"] == "marker-observed"
                && original["detail"] == detail
                && original["plan_sha256"] == self.digest,
            "marker identity changed during verification"
        );
        Ok(())
    }
}

pub(super) fn active() -> Option<&'static Session> {
    ACTIVE.get()
}

pub(super) fn check() -> Result<()> {
    if let Some(s) = active() {
        s.read()?;
    }
    Ok(())
}

/// Use the generation-fenced plan's existing object pin for staged sync.
/// This selects the fail-closed staged path without enabling any retained
/// playback recipe. Verification instead requires a marker already present.
fn staged_pin(p: &Value, verify: bool) -> Result<Option<super::StagedArchivePin>> {
    let tag = p
        .get("staged_etag")
        .context("missing archive disposition")?;
    if tag.is_null() {
        ensure!(!verify, "verification requires a staged archive");
        return Ok(None);
    }
    let tag = tag.as_str().context("invalid staged ETag")?;
    let length = p["archive_length"]
        .as_u64()
        .context("missing archive length")?;
    let pin = super::StagedArchivePin::new(tag, length)?;
    let part = p["delivery"]["part_size_mib"]
        .as_u64()
        .and_then(|mib| mib.checked_mul(1 << 20))
        .filter(|bytes| *bytes > 0)
        .context("invalid multipart part size")?;
    ensure!(
        pin.etag == tag && tag.ends_with(&format!("-{}", length.div_ceil(part))),
        "staged ETag does not match the supervised multipart layout"
    );
    Ok((!verify).then_some(pin))
}

/// Only evaluated for explicit sync or verify. Unsupervised commands do
/// not inherit any staging authority.
pub(super) fn bind(
    path: &Path,
    digest: &str,
    argv: &[String],
) -> Result<Option<super::StagedArchivePin>> {
    let directory = path.parent().context("plan parent")?;
    ensure!(
        path == directory.join("plan.json")
            && argv.first().is_some_and(|v| v == "sync" || v == "verify"),
        "wrong supervised command"
    );
    let mut s = Session {
        directory: directory.into(),
        identity: check_root(directory)?,
        digest: digest.into(),
        plan: Value::Null,
        verify: argv[0] == "verify",
        replacement: None,
    };
    let v = s.read()?;
    ensure!(
        v["schema"] == "generation-supervisor-sync-v1" && v["args"] == json!(argv),
        "supervisor argv differs"
    );
    let p = &v["plan"];
    let d = &p["delivery"];
    let n = p["epoch"].as_u64().context("epoch")?;
    let recipe = json!([
        argv[0],
        d["directory"],
        "--epochs",
        format!("{n}-{n}"),
        "--receipt-directory",
        d["receipt_directory"],
        "--current-reader-plan",
        d["reader_plan"]["path"],
        "--current-reader-plan-sha256",
        d["reader_plan"]["sha256"],
        "--part-size-mib",
        d["part_size_mib"].to_string(),
        "--concurrency",
        d["concurrency"].to_string()
    ]);
    ensure!(recipe == v["args"], "noncanonical supervisor recipe");
    let target = &p["destination"];
    let account = target["account"].as_str().context("account")?;
    let bucket = "solana-archive-with-accounts-data";
    let endpoint = format!("https://{account}.r2.cloudflarestorage.com/{bucket}");
    ensure!(
        account.len() == 32
            && account
                .bytes()
                .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
            && target["bucket"] == bucket
            && target["public_origin"] == "https://pub-e7795f13d2d04a5f829e49e8f3ef3011.r2.dev/"
            && std::env::var("HORIZON_S3_ENDPOINT").ok().as_ref() == Some(&endpoint)
            && p["generation"].as_u64().is_some_and(|n| n > 0)
            && p["epoch"] == p["delivery"]["epoch"]
            && p["epoch"]
                .as_u64()
                .is_some_and(|n| (1..=1_000_000).contains(&n))
            && !argv.iter().any(|s| s.starts_with("--recover")
                || matches!(
                    s.as_str(),
                    "--overwrite-existing"
                        | "--delete-local"
                        | "--repair-orphaned-archive"
                        | "--legacy-etag-only"
                        | "--foundation-296-verification-sha256"
                )),
        "supervisor scope mismatch"
    );
    let mut hash = Sha256::new();
    std::io::copy(&mut File::open("/proc/self/exe")?, &mut hash)?;
    ensure!(
        p["uploader_sha256"] == format!("{:x}", hash.finalize()),
        "supervised uploader changed"
    );
    s.replacement = Replacement::parse(p, s.verify)?;
    let pin = staged_pin(p, s.verify)?;
    s.plan = p.clone();
    s.record("started", json!({"pid":std::process::id()}))?;
    ACTIVE
        .set(s)
        .map_err(|_| anyhow::anyhow!("duplicate supervisor session"))?;
    Ok(pin)
}

pub(super) fn start(
    epoch: u64,
    origin: &str,
    length: u64,
    hash: &str,
    archive: Option<&super::RemoteArchive>,
    marker: bool,
) -> Result<()> {
    if let Some(s) = active() {
        let p = &s.plan;
        if let Some(old) = &s.replacement {
            old.check(archive, marker)?;
        } else {
            ensure!(
                p["staged_etag"] == json!(archive.map(|a| &a.etag)),
                "supervised destination changed"
            );
        }
        ensure!(
            p["epoch"] == epoch
                && p["destination"]["public_origin"] == origin
                && p["archive_sha256"] == hash
                && p["archive_length"] == length
                && marker == s.verify
                && (!s.verify || archive.is_some()),
            "supervisor source or remote inventory changed"
        );
        check()?;
    }
    Ok(())
}

pub(super) fn output_owner() -> u32 {
    if active().is_some() {
        unsafe { libc::geteuid() }
    } else {
        0
    }
}

/// The parent holds the same lock for an entire status CAS and readback.
/// A crash drops flock but leaves the pending file, so a reply lost across
/// a controller restart cannot race marker creation.
pub(super) fn commit_lock() -> Result<Option<File>> {
    use std::os::fd::AsRawFd;
    let Some(s) = active() else { return Ok(None) };
    s.read()?;
    let file = File::options()
        .create(true)
        .truncate(false)
        .read(true)
        .write(true)
        .custom_flags(libc::O_NOFOLLOW)
        .mode(0o600)
        .open(s.directory.join("status-commit.lock"))?;
    // SAFETY: Owned descriptor remains open until the caller drops the lock.
    if unsafe { libc::flock(file.as_raw_fd(), libc::LOCK_EX) } != 0 {
        return Err(std::io::Error::last_os_error().into());
    }
    s.read()?;
    ensure!(
        !s.directory.join("status-pending").try_exists()?,
        "unresolved status request"
    );
    Ok(Some(file))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    #[test]
    fn conditional_replacement_rejects_changed_object_marker_or_unbound_plan() -> Result<()> {
        let plan = json!({
            "epoch":256, "staged_etag":null, "archive_sha256":"a".repeat(64),
            "replace_archive":{"etag":"b".repeat(32) + "-2", "length":70000000, "sha256":"c".repeat(64)}
        });
        let pin = Replacement::parse(&plan, false)?.context("expected replacement")?;
        let mut session = Session {
            directory: PathBuf::new(),
            identity: (0, 0),
            digest: String::new(),
            plan: plan.clone(),
            verify: false,
            replacement: Replacement::parse(&plan, false)?,
        };
        session.check_upload_scope("epoch-256.jet", false)?;
        assert!(session.check_upload_scope("epoch-256.jet", true).is_err());
        assert!(session.check_upload_scope("epoch-257.jet", false).is_err());
        assert!(
            session
                .check_upload_scope("epoch-256.jet.sha256", false)
                .is_err()
        );
        session.verify = true;
        assert!(session.check_upload_scope("epoch-256.jet", false).is_err());
        session.verify = false;
        session.replacement = None;
        assert!(session.check_upload_scope("epoch-256.jet", false).is_err());
        session
            .plan
            .as_object_mut()
            .unwrap()
            .remove("replace_archive");
        session.check_upload_scope("epoch-256.jet", false)?;
        session.plan["staged_etag"] = json!(pin.etag);
        assert!(session.check_upload_scope("epoch-256.jet", false).is_err());
        let mut remote = super::super::RemoteArchive {
            etag: pin.etag.clone(),
            length: pin.length,
            metadata_sha256: Some(pin.sha256.clone()),
            composite_sha256: None,
            checksum_type: None,
            multipart_part_size: Some(64 << 20),
        };
        pin.check(Some(&remote), false)?;
        assert!(pin.check(Some(&remote), true).is_err());
        assert!(pin.check(None, false).is_err());
        remote.length -= 1;
        assert!(pin.check(Some(&remote), false).is_err());
        remote.length += 1;
        remote.metadata_sha256 = None;
        assert!(pin.check(Some(&remote), false).is_err());
        remote.metadata_sha256 = Some("a".repeat(64));
        assert!(pin.check(Some(&remote), false).is_err());
        remote.metadata_sha256 = Some(pin.sha256.clone());
        remote.etag.replace_range(..1, "e");
        assert!(pin.check(Some(&remote), false).is_err());
        assert!(Replacement::parse(&plan, true).is_err());
        assert!(Replacement::parse(&json!({"staged_etag":null}), false)?.is_none());
        assert!(Replacement::parse(&json!({"overwrite_existing":true}), false).is_err());
        for (k, v) in [
            ("/replace_archive/sha256", json!("a".repeat(64))),
            ("/replace_archive/etag", json!("*")),
            ("/replace_archive/etag", json!(format!("\"{}\"", pin.etag))),
            ("/replace_archive/length", json!(0)),
            ("/replace_archive", Value::Null),
            ("/staged_etag", json!(pin.etag)),
            ("/archive_sha256", json!("bad")),
        ] {
            let mut edited = plan.clone();
            *edited.pointer_mut(k).unwrap() = v;
            assert!(Replacement::parse(&edited, false).is_err(), "{k}");
        }
        Ok(())
    }

    #[test]
    fn staged_epoch_256_requires_the_pinned_object_and_absent_marker() -> Result<()> {
        const TAG: &str = "08714488e67aea9722473faf4e5f5127-2665";
        const LENGTH: u64 = 178_812_904_553;
        let plan = json!({
            "epoch":256, "staged_etag":TAG, "archive_length":LENGTH,
            "delivery":{"epoch":256,"part_size_mib":64}
        });
        let pin = staged_pin(&plan, false)?.context("missing recovery pin")?;
        let mut object = super::super::RemoteArchive {
            etag: TAG.to_owned(),
            length: LENGTH,
            multipart_part_size: Some(64 << 20),
            metadata_sha256: None,
            composite_sha256: None,
            checksum_type: None,
        };
        pin.authenticate(Some(&object), false)?;
        assert!(pin.authenticate(None, false).is_err());
        assert!(pin.authenticate(Some(&object), true).is_err());
        object.length += 1;
        assert!(pin.authenticate(Some(&object), false).is_err());
        object.length = LENGTH;
        object.etag.replace_range(..1, "f");
        assert!(pin.authenticate(Some(&object), false).is_err());

        // A verification-only plan must still use the existing pair checks.
        assert!(staged_pin(&plan, true)?.is_none());
        for (path, value) in [
            ("/archive_length", json!(0)),
            ("/delivery/part_size_mib", json!(0)),
            ("/delivery/part_size_mib", json!(128)),
            ("/staged_etag", json!(format!("\"{TAG}\""))),
            (
                "/staged_etag",
                json!("08714488e67aea9722473faf4e5f5127-2664"),
            ),
            ("/staged_etag", json!(false)),
        ] {
            let mut changed = plan.clone();
            *changed.pointer_mut(path).unwrap() = value;
            assert!(staged_pin(&changed, false).is_err(), "{path}");
        }
        Ok(())
    }

    #[test]
    fn fresh_upload_needs_explicitly_unstaged_plan() -> Result<()> {
        assert!(staged_pin(&json!({}), false).is_err());
        let fresh = json!({"staged_etag":null});
        assert!(staged_pin(&fresh, false)?.is_none());
        assert!(staged_pin(&fresh, true).is_err());
        Ok(())
    }

    #[test]
    fn no_clobber_marker_observation_and_revocation() -> Result<()> {
        let root = tempfile::tempdir()?;
        fs::set_permissions(root.path(), fs::Permissions::from_mode(0o700))?;
        let plan = root.path().join("plan.json");
        fs::write(&plan, b"{}")?;
        fs::set_permissions(&plan, fs::Permissions::from_mode(0o400))?;
        let session = Session {
            directory: root.path().into(),
            identity: check_root(root.path())?,
            digest: format!("{:x}", Sha256::digest(b"{}")),
            plan: Value::Null,
            verify: false,
            replacement: None,
        };
        session.record("started", json!({"pid":15}))?;
        assert!(session.record("started", json!({"pid":16})).is_err());
        let marker = json!({"etag":"etag","version":"1"});
        session.marker(marker.clone())?;
        let file = root.path().join("marker-observed.json");
        let first = fs::read(&file)?;
        session.marker(marker)?;
        assert_eq!(fs::read(&file)?, first);
        assert!(
            session
                .marker(json!({"etag":"etag","version":"2"}))
                .is_err()
        );
        fs::write(root.path().join("disarmed"), b"")?;
        assert!(session.record("commit-intent", Value::Null).is_err());
        assert!(!root.path().join("commit-intent.json").exists());
        Ok(())
    }
}
