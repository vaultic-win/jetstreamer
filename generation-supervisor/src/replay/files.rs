//! Bounded, no-follow reads and crash-safe, no-replace installation on Linux.
mod handoff;
pub(crate) mod pacing;
use super::{ReplayPlan, Snapshot};
use anyhow::{Context, Result, ensure};
use base64::{Engine, engine::general_purpose::STANDARD};
use crc::{CRC_32_ISCSI, Crc};
pub use handoff::BootstrapHandoff;
use md5::Md5;
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::{
    ffi::CString,
    fs::{self, File, Metadata, OpenOptions, Permissions},
    io::{Read, Write},
    os::unix::{
        ffi::OsStrExt,
        fs::{DirBuilderExt, MetadataExt, OpenOptionsExt, PermissionsExt},
    },
    path::{Component, Path, PathBuf},
};

// Another thread can fork while recovery holds an advisory lock. Closing our
// fd alone leaves the same open file description locked in the child until
// exec. Release it explicitly on every return, including validation errors.
struct RecoveryLock<'a>(&'a File);
impl<'a> RecoveryLock<'a> {
    fn acquire(file: &'a File) -> std::io::Result<Self> {
        fs2::FileExt::try_lock_exclusive(file)?;
        Ok(Self(file))
    }
}
impl Drop for RecoveryLock<'_> {
    fn drop(&mut self) {
        let _ = fs2::FileExt::unlock(self.0);
    }
}
#[test]
fn recovery_lock_survives_only_its_critical_section() -> Result<()> {
    let dir = tempfile::tempdir()?;
    let original = File::open(dir.path())?;
    let contender = File::open(dir.path())?;
    let lock = RecoveryLock::acquire(&original)?;
    let inherited = original.try_clone()?;
    assert!(RecoveryLock::acquire(&contender).is_err());
    drop(lock);
    let _next = RecoveryLock::acquire(&contender)?;
    drop(inherited);
    Ok(())
}

pub(super) fn digest(bytes: &[u8]) -> String {
    hex::encode(Sha256::digest(bytes))
}
pub(super) fn sha(value: &str) -> bool {
    value.len() == 64
        && value
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

pub(super) fn utf8(path: &Path) -> Result<&str> {
    path.to_str().context("non-UTF8 path")
}
pub(super) fn absolute(path: &Path) -> Result<()> {
    let text = utf8(path)?;
    ensure!(
        path.is_absolute()
            && path.file_name().is_some()
            && path
                .components()
                .all(|c| matches!(c, Component::RootDir | Component::Normal(_)))
            && !text.contains("//")
            && !text.ends_with('/')
            && !text.contains("/./")
            && !text.chars().any(char::is_control),
        "noncanonical absolute path required"
    );
    Ok(())
}

pub(super) fn ensure_private(path: &Path, create: bool) -> Result<()> {
    absolute(path)?;
    if create && !path.try_exists()? {
        let parent = path.parent().context("no parent")?;
        ensure!(
            fs::canonicalize(parent)? == parent,
            "symlink in parent directory"
        );
        fs::DirBuilder::new().mode(0o700).create(path)?;
        File::open(parent)?.sync_all()?;
    }
    let m = fs::symlink_metadata(path)?;
    ensure!(
        m.is_dir()
            && m.uid() == unsafe { libc::geteuid() }
            && m.mode() & 0o7777 == 0o700
            && fs::canonicalize(path)? == path,
        "expected own private 0700 directory: {}",
        path.display()
    );
    Ok(())
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Bound {
    pub path: PathBuf,
    pub sha256: String,
}
impl Bound {
    pub fn validate(&self) -> Result<()> {
        absolute(&self.path)?;
        ensure!(sha(&self.sha256), "noncanonical SHA-256");
        Ok(())
    }
    pub(super) fn read(&self) -> Result<Vec<u8>> {
        self.validate()?;
        let bytes = small(&self.path, 16 << 20)?;
        ensure!(
            digest(&bytes) == self.sha256,
            "input digest mismatch: {}",
            self.path.display()
        );
        Ok(bytes)
    }
    pub(crate) fn executable(&self) -> Result<()> {
        self.open_executable().map(drop)
    }
    pub(crate) fn open_executable(&self) -> Result<File> {
        self.validate()?;
        let (proof, file) = measure_open(&self.path, None, |_| Ok(()))?;
        ensure!(
            proof.identity.mode & 0o111 != 0
                && proof.identity.mode & 0o222 == 0
                && proof.sha256 == self.sha256,
            "executable binding mismatch: {}",
            self.path.display()
        );
        Ok(file)
    }
}

// Matches jetstreamer-node's publication receipt exactly, including nanoseconds.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Identity {
    pub device: u64,
    pub inode: u64,
    pub mode: u32,
    pub uid: u32,
    pub gid: u32,
    pub link_count: u64,
    pub length: u64,
    pub modified_seconds: i64,
    pub modified_nanoseconds: i64,
    pub changed_seconds: i64,
    pub changed_nanoseconds: i64,
}
impl From<&Metadata> for Identity {
    fn from(m: &Metadata) -> Self {
        Self {
            device: m.dev(),
            inode: m.ino(),
            mode: m.mode(),
            uid: m.uid(),
            gid: m.gid(),
            link_count: m.nlink(),
            length: m.len(),
            modified_seconds: m.mtime(),
            modified_nanoseconds: m.mtime_nsec(),
            changed_seconds: m.ctime(),
            changed_nanoseconds: m.ctime_nsec(),
        }
    }
}

pub(super) fn identity(path: &Path) -> Result<Identity> {
    absolute(path)?;
    let m = fs::symlink_metadata(path)?;
    ensure!(
        m.is_file()
            && m.nlink() == 1
            && m.mode() & 0o7022 == 0
            && (m.uid() == unsafe { libc::geteuid() } || m.uid() == 0)
            && fs::canonicalize(path)? == path,
        "unsafe artifact: {}",
        path.display()
    );
    Ok(Identity::from(&m))
}

fn open(path: &Path) -> Result<(File, Identity)> {
    let stamp = identity(path)?;
    let file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK | libc::O_CLOEXEC)
        .open(path)?;
    ensure!(
        Identity::from(&file.metadata()?) == stamp,
        "artifact changed at open"
    );
    Ok((file, stamp))
}
fn unchanged(path: &Path, file: &File, stamp: &Identity) -> Result<()> {
    ensure!(
        Identity::from(&file.metadata()?) == *stamp && identity(path)? == *stamp,
        "artifact changed during read: {}",
        path.display()
    );
    Ok(())
}
pub(super) fn small(path: &Path, max: u64) -> Result<Vec<u8>> {
    let (file, stamp) = open(path)?;
    ensure!((1..=max).contains(&stamp.length), "invalid metadata length");
    let mut bytes = Vec::with_capacity(stamp.length as usize);
    (&file).take(stamp.length + 1).read_to_end(&mut bytes)?;
    ensure!(
        bytes.len() as u64 == stamp.length,
        "short or growing metadata"
    );
    unchanged(path, &file, &stamp)?;
    Ok(bytes)
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct FileProof {
    pub path: PathBuf,
    pub bytes: u64,
    pub sha256: String,
    pub identity: Identity,
}

#[derive(Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct BadChecksum {
    sha256: String,
    crc32c: String,
    md5: Option<String>,
}
impl std::fmt::Display for BadChecksum {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("snapshot checksum mismatch")
    }
}
impl std::error::Error for BadChecksum {}

pub(super) fn measure(path: &Path, snapshot: Option<&Snapshot>) -> Result<FileProof> {
    measure_open(path, snapshot, |_| Ok(())).map(|(proof, _)| proof)
}

pub(super) fn measure_checked(
    path: &Path,
    snapshot: Option<&Snapshot>,
    guard: &mut dyn FnMut() -> Result<()>,
) -> Result<FileProof> {
    measure_progress(path, snapshot, |_| guard())
}

pub(super) fn measure_progress(
    path: &Path,
    snapshot: Option<&Snapshot>,
    mut guard: impl FnMut(u64) -> Result<()>,
) -> Result<FileProof> {
    let (proof, file) = measure_open(path, snapshot, &mut guard)?;
    // The final read may have blocked. Check again before accepting the
    // digest, then rebind the open descriptor and name across the callback.
    guard(proof.bytes)?;
    unchanged(path, &file, &proof.identity)?;
    Ok(proof)
}

fn measure_open(
    path: &Path,
    snapshot: Option<&Snapshot>,
    guard: impl FnMut(u64) -> Result<()>,
) -> Result<(FileProof, File)> {
    let (file, stamp) = open(path)?;
    let proof = measure_file(path, &file, stamp, snapshot, guard, |_| {})?;
    Ok((proof, file))
}

// Read from the freshly opened descriptor whose identity the caller checked.
// In particular a handoff must hash the file under its recovery lock.
fn measure_file(
    path: &Path,
    mut file: &File,
    stamp: Identity,
    snapshot: Option<&Snapshot>,
    mut guard: impl FnMut(u64) -> Result<()>,
    mut on_chunk: impl FnMut(&[u8]),
) -> Result<FileProof> {
    ensure!(
        stamp.length > 0 && snapshot.is_none_or(|s| s.size == stamp.length),
        "invalid length: {}",
        path.display()
    );
    let mut sha = Sha256::new();
    let crc = Crc::<u32>::new(&CRC_32_ISCSI);
    let mut checksum = crc.digest();
    let mut md5 = snapshot
        .and_then(|s| s.md5_hash.as_ref())
        .map(|_| Md5::new());
    let mut pace = pacing::Pace::for_file(snapshot.is_some());
    let mut buf = vec![0; pace.chunk()];
    let mut left = stamp.length;
    while left > 0 {
        guard(stamp.length - left)?;
        pace.before_read(|| guard(stamp.length - left))?;
        let chunk = left.min(buf.len() as u64) as usize;
        let due = pace.due(chunk);
        crate::storage::scans::read(&mut file, &mut buf[..chunk])?;
        sha.update(&buf[..chunk]);
        on_chunk(&buf[..chunk]);
        if snapshot.is_some() {
            checksum.update(&buf[..chunk]);
        }
        if let Some(m) = md5.as_mut() {
            m.update(&buf[..chunk]);
        }
        pacing::settle(due);
        left -= chunk as u64;
    }
    unchanged(path, file, &stamp)?;
    let sha256 = hex::encode(sha.finalize());
    if let Some(s) = snapshot {
        let crc32c = STANDARD.encode(checksum.finalize().to_be_bytes());
        let md5 = md5.map(|m| STANDARD.encode(m.finalize()));
        if crc32c != s.crc32c || md5 != s.md5_hash {
            return Err(BadChecksum {
                sha256,
                crc32c,
                md5,
            }
            .into());
        }
    }
    Ok(FileProof {
        path: path.to_owned(),
        bytes: stamp.length,
        sha256,
        identity: stamp,
    })
}

fn publish(staged: &Path, dest: &Path) -> Result<()> {
    let parent = dest.parent().context("destination parent")?;
    ensure!(staged.parent() == Some(parent), "cross-directory install");
    let directory = File::open(parent)?;
    let from = CString::new(staged.as_os_str().as_bytes())?;
    let to = CString::new(dest.as_os_str().as_bytes())?;
    // Both C strings outlive the syscall. RENAME_NOREPLACE also refuses dangling symlinks.
    let rc = unsafe {
        libc::renameat2(
            libc::AT_FDCWD,
            from.as_ptr(),
            libc::AT_FDCWD,
            to.as_ptr(),
            libc::RENAME_NOREPLACE,
        )
    };
    if rc != 0 {
        return Err(std::io::Error::last_os_error().into());
    }
    directory.sync_all()?;
    Ok(())
}

pub(super) fn put_once(dest: &Path, bytes: &[u8]) -> Result<()> {
    if dest.try_exists()? {
        ensure!(
            small(dest, bytes.len() as u64)? == bytes,
            "existing evidence differs"
        );
        return Ok(());
    }
    let staged = dest.with_file_name(format!(".{}.tmp", uuid::Uuid::new_v4()));
    let mut out = OpenOptions::new()
        .create_new(true)
        .write(true)
        .mode(0o400)
        .open(&staged)?;
    out.write_all(bytes)?;
    out.sync_all()?;
    publish(&staged, dest)
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Interrupted {
    intent_sha256: String,
    #[serde(alias = "short")]
    staged: Identity,
    #[serde(default)]
    rejected: Option<BadChecksum>,
    path: PathBuf,
    parked: PathBuf,
}

impl ReplayPlan {
    /// Read only the pinned, sealed input. Never link it into a diagnostic
    /// workspace or hand its path to the replay child. A failed copy stays
    /// private and partial, and cannot be mistaken for an installed snapshot.
    pub(super) fn diagnostic_snapshot(
        &self,
        source: &FileProof,
        mut guard: impl FnMut(u64, Option<u64>) -> Result<()>,
    ) -> Result<()> {
        self.validate()?;
        let dir = source.path.parent().context("snapshot parent")?;
        let dest = self.snapshot_path();
        ensure!(
            self.storage.is_none()
                && !self.root.starts_with(dir)
                && !source.path.starts_with(&self.root)
                && source.path.file_name() == dest.file_name()
                && source.bytes == self.snapshot.size
                && source.identity.length == source.bytes
                && source.identity.mode & 0o222 == 0
                && sha(&source.sha256),
            "invalid diagnostic snapshot binding"
        );
        ensure_private(dir, false)?;
        let (mut file, stamp) = open(&source.path)?;
        ensure!(stamp == source.identity, "diagnostic snapshot changed");
        let parent = self.root.parent().context("diagnostic root parent")?;
        ensure!(
            fs::canonicalize(parent)? == parent,
            "aliased diagnostic parent"
        );
        fs::DirBuilder::new().mode(0o700).create(&self.root)?;
        ensure_private(&self.root, false)?;
        File::open(parent)?.sync_all()?;

        let staged = self.staging_path();
        guard(0, None)?;
        let mut copy = OpenOptions::new()
            .create_new(true)
            .write(true)
            .mode(0o400)
            .open(&staged)?;
        let mut pace = pacing::Pace::for_file(true);
        let mut buf = vec![0; pace.chunk()];
        let mut copied = 0;
        while copied < source.bytes {
            let n = (source.bytes - copied).min(buf.len() as u64) as usize;
            pace.before_read(|| guard(copied, None))?;
            let due = pace.due(n);
            file.read_exact(&mut buf[..n])?;
            pacing::settle(due);
            guard(copied, None)?;
            copy.write_all(&buf[..n])?;
            copied += n as u64;
        }
        copy.sync_all()?;
        // Validate the destination bytes, not just the input stream. The
        // inventory checks cover CRC32C and optional MD5, the receipt SHA-256.
        let (measured, _) = measure_open(&staged, Some(&self.snapshot), |verified| {
            guard(copied, Some(verified))
        })?;
        ensure!(
            measured.sha256 == source.sha256
                && measured.identity.mode & 0o7777 == 0o400
                && measured.identity == Identity::from(&copy.metadata()?),
            "diagnostic snapshot copy does not match its receipt"
        );
        guard(copied, Some(measured.bytes))?;
        unchanged(&source.path, &file, &stamp)?;
        unchanged(&staged, &copy, &measured.identity)?;
        publish(&staged, &dest)
    }

    pub(super) fn sdk_staging_path(&self) -> PathBuf {
        self.snapshot_dir().join("snapshot.partial_.gstmp")
    }
    pub(crate) fn intent(&self) -> Result<(PathBuf, Vec<u8>)> {
        let dir = self.snapshot_dir();
        let m = fs::symlink_metadata(&dir)?;
        let claim = serde_json::json!({
            "schema":"generation-supervisor-gcs-intent-v1",
            "epoch":self.epoch,"manifest":self.manifest_fingerprint,
            "snapshot":self.snapshot,"attempt":self.root,"directory":dir,
            "device":m.dev(),"inode":m.ino(),"managed":self.storage,
            "staging":self.staging_path(),"gcloud_staging":self.sdk_staging_path(),
        });
        Ok((
            dir.join(".snapshot-intent-v1.json"),
            serde_json::to_vec(&claim)?,
        ))
    }
    /// Only called by download or handoff after an exact generation metadata check and
    /// after establishing that neither staging name was already in use.
    pub(super) fn enroll_download(&self) -> Result<()> {
        let (path, bytes) = self.intent()?;
        put_once(&path, &bytes)
    }

    fn managed_download(&self) -> bool {
        self.storage.is_some()
            && self
                .snapshot_dir()
                .file_name()
                .and_then(|n| n.to_str())
                .is_some_and(|n| {
                    uuid::Uuid::parse_str(n)
                        .is_ok_and(|id| id.get_version_num() == 4 && id.to_string() == n)
                })
    }

    // The recovery journal precedes rename. A crash can leave the source,
    // the isolated file, or just the journal. Keep the receipt in the
    // attempt's private evidence directory so a later valid input can park.
    fn finish_interruption(
        &self,
        directory: &File,
        token: uuid::Uuid,
        guard: &mut dyn FnMut() -> Result<()>,
    ) -> Result<()> {
        let dir = self.snapshot_dir();
        ensure!(
            self.managed_download() && !self.root.starts_with(&dir),
            "unmanaged download"
        );
        let name = format!(".interrupted-{token}.json");
        let path = dir.join(&name);
        let (intent, expected) = self.intent()?;
        let (claim, claim_id) = open(&intent)?;
        let (record, record_id) = open(&path)?;
        let bytes = small(&path, 64 * 1024)?;
        let r: Interrupted = serde_json::from_slice(&bytes)?;
        let stamp = directory.metadata()?;
        let owner = unsafe { libc::geteuid() };
        let current_dir = || -> Result<()> {
            let m = fs::symlink_metadata(&dir)?;
            ensure!(
                m.is_dir() && (m.dev(), m.ino()) == (stamp.dev(), stamp.ino()),
                "snapshot directory rebound"
            );
            Ok(())
        };
        current_dir()?;
        ensure!(
            [&claim_id, &record_id]
                .iter()
                .all(|id| id.uid == owner && id.device == stamp.dev() && id.mode & 0o7777 == 0o400)
                && small(&intent, 64 * 1024)? == expected
                && r.intent_sha256 == digest(&expected)
                && r.staged.uid == owner
                && r.staged.device == stamp.dev()
                && r.staged.link_count == 1
                && r.staged.mode == (libc::S_IFREG | 0o600)
                && (if r.rejected.is_some() {
                    r.staged.length == self.snapshot.size
                } else {
                    r.staged.length < self.snapshot.size
                })
                && (r.path == self.staging_path()
                    || (r.rejected.is_none() && r.path == self.sdk_staging_path()))
                && r.parked == dir.join(format!(".interrupted-{token}")),
            "foreign interrupted download journal"
        );
        // If the crash preceded the rename, the original inode must still
        // match, including ctime. Never consume a journal for a replacement.
        match fs::symlink_metadata(&r.path) {
            Ok(_) => {
                let (source, id) = open(&r.path)?;
                let _held = RecoveryLock::acquire(&source)?;
                ensure!(id == r.staged, "interrupted staging file changed");
                guard()?;
                unchanged(&intent, &claim, &claim_id)?;
                unchanged(&path, &record, &record_id)?;
                current_dir()?;
                unchanged(&r.path, &source, &id)?;
                publish(&r.path, &r.parked)?;
            }
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => (),
            Err(e) => return Err(e.into()),
        }
        let mut original = r.staged;
        match fs::symlink_metadata(&r.parked) {
            Ok(_) => {
                let (file, id) = open(&r.parked)?;
                let _held = RecoveryLock::acquire(&file)?;
                original.changed_seconds = id.changed_seconds;
                original.changed_nanoseconds = id.changed_nanoseconds;
                ensure!(original == id, "isolated download changed");
                if let Some(bad) = &r.rejected {
                    let err = measure_checked(&r.parked, Some(&self.snapshot), guard)
                        .err()
                        .context("isolated snapshot has valid bytes")?;
                    ensure!(
                        err.downcast::<BadChecksum>()? == *bad,
                        "checksum failure did not reproduce"
                    );
                }
                // A rejected checksum returns before the successful-read guard.
                // Check again after the last read, before rebinding and unlinking.
                guard()?;
                unchanged(&intent, &claim, &claim_id)?;
                unchanged(&path, &record, &record_id)?;
                current_dir()?;
                unchanged(&r.parked, &file, &id)?;
                fs::remove_file(&r.parked)?;
                directory.sync_all()?;
                ensure!(
                    file.metadata()?.nlink() == 0,
                    "discarded download still linked"
                );
            }
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => (),
            Err(e) => return Err(e.into()),
        }
        ensure_private(&self.root, true)?;
        let archived = self.root.join(name);
        put_once(&archived, &bytes)?;
        File::open(&self.root)?.sync_all()?;
        current_dir()?;
        unchanged(&path, &record, &record_id)?;
        fs::remove_file(&path)?;
        directory.sync_all()?;
        Ok(())
    }

    /// Call in the replacement executor under its exclusive epoch lock, only
    /// after previous scope drain and a fresh accept_preflight. The intent
    /// binds the previous successful metadata probe to this same generation,
    /// attempt and private directory inode. Never trust the SDK's filename
    /// alone. Unknown files and full-sized checksum failures are preserved.
    pub fn recover_download(&self) -> Result<Option<FileProof>> {
        self.recover_download_checked(|| Ok(()))
    }

    pub(crate) fn recover_download_checked(
        &self,
        mut guard: impl FnMut() -> Result<()>,
    ) -> Result<Option<FileProof>> {
        self.reconcile_staging(false, &mut guard)
    }

    #[cfg(test)]
    pub(crate) fn completed_download(&self, metadata: &[u8]) -> Result<FileProof> {
        self.completed_download_checked(metadata, || Ok(()))
    }

    /// Only the executor that just drained this download can discard a
    /// checksum-invalid full write. Keep the integrity failure visible.
    pub(crate) fn completed_download_checked(
        &self,
        metadata: &[u8],
        mut guard: impl FnMut() -> Result<()>,
    ) -> Result<FileProof> {
        self.accept_preflight(metadata)?;
        self.reconcile_staging(true, &mut guard)?
            .context("incomplete download")
    }

    fn reconcile_staging(
        &self,
        just_downloaded: bool,
        guard: &mut dyn FnMut() -> Result<()>,
    ) -> Result<Option<FileProof>> {
        ensure!(
            self.bootstrap_handoff.is_none(),
            "local bootstrap requires handoff"
        );
        self.validate()?;
        let dir = self.snapshot_dir();
        let present = |p: &Path| -> Result<bool> {
            match fs::symlink_metadata(p) {
                Ok(_) => Ok(true),
                Err(err) if err.kind() == std::io::ErrorKind::NotFound => Ok(false),
                Err(err) => Err(err.into()),
            }
        };
        if self.storage.is_none() && !present(&dir)? {
            return Ok(None);
        }
        ensure_private(&dir, false)?;
        let directory = OpenOptions::new()
            .read(true)
            .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
            .open(&dir)?;
        let _directory_lock =
            RecoveryLock::acquire(&directory).context("snapshot recovery already active")?;
        let stamp = directory.metadata()?;
        if self.managed_download() {
            for entry in fs::read_dir(&dir)? {
                let name = entry?.file_name();
                let Some(id) = name
                    .to_str()
                    .and_then(|s| s.strip_prefix(".interrupted-"))
                    .and_then(|s| s.strip_suffix(".json"))
                else {
                    continue;
                };
                if let Ok(token) = uuid::Uuid::parse_str(id)
                    && token.get_version_num() == 4
                    && token.to_string() == id
                {
                    self.finish_interruption(&directory, token, guard)?;
                }
            }
        }
        let target = self.snapshot_path();
        let mut files = Vec::new();
        for p in [target.clone(), self.staging_path(), self.sdk_staging_path()] {
            if present(&p)? {
                files.push(p)
            }
        }
        ensure!(files.len() <= 1, "multiple GCS files need reconciliation");
        let Some(path) = files.pop() else {
            return Ok(None);
        };
        if path == target {
            return self.verify_snapshot_checked(guard).map(Some);
        }
        ensure!(
            !just_downloaded || path == self.staging_path(),
            "SDK staging still present after download"
        );
        let (intent, expected) = self.intent()?;
        let (claim, claim_id) = open(&intent).context("missing or unsafe download intent")?;
        ensure!(
            claim_id.uid == unsafe { libc::geteuid() }
                && claim_id.device == stamp.dev()
                && claim_id.mode & 0o7777 == 0o400
                && small(&intent, 64 * 1024)? == expected,
            "different GCS generation, directory or attempt"
        );
        let (file, id) = open(&path)?;
        let _file_lock = RecoveryLock::acquire(&file).context("download file still held")?;
        ensure!(
            id.uid == claim_id.uid && id.device == stamp.dev() && id.mode & 0o7111 == 0,
            "foreign or executable staging file"
        );
        unchanged(&intent, &claim, &claim_id)?;
        let rejected = if id.length == self.snapshot.size {
            match self.install_from(&path, guard) {
                Ok(proof) => return Ok(Some(proof)),
                Err(err) if just_downloaded && err.is::<BadChecksum>() => {
                    Some(err.downcast::<BadChecksum>()?)
                }
                Err(err) => return Err(err),
            }
        } else {
            None
        };
        ensure!(
            id.length <= self.snapshot.size && id.mode & 0o7777 == 0o600 && self.managed_download(),
            "retain oversized, non-private or unmanaged staging data"
        );
        // Move the known bad write to a fresh name before unlink. A changed
        // inode, link count or any metadata mismatch preserves it for review.
        // An interruption leaves only this attempt's registered artifact.
        guard()?;
        unchanged(&intent, &claim, &claim_id)?;
        unchanged(&path, &file, &id)?;
        let token = uuid::Uuid::new_v4();
        let parked = dir.join(format!(".interrupted-{token}"));
        let receipt = serde_json::json!({"intent_sha256":digest(&expected),"staged":id,"path":path,"parked":parked,"rejected":rejected});
        put_once(
            &dir.join(format!(".interrupted-{token}.json")),
            &serde_json::to_vec(&receipt)?,
        )?;
        guard()?;
        unchanged(&intent, &claim, &claim_id)?;
        unchanged(&path, &file, &id)?;
        publish(&path, &parked)?;
        drop(_file_lock);
        self.finish_interruption(&directory, token, guard)?;
        if let Some(err) = rejected {
            return Err(err.into());
        }
        Ok(None)
    }

    /// Install only a complete, rehashed GCS object. A crash after the rename is
    /// recovered by validating the installed inode again, never overwriting it.
    pub fn install_snapshot(&self) -> Result<FileProof> {
        ensure!(
            self.bootstrap_handoff.is_none(),
            "local bootstrap requires handoff"
        );
        self.validate()?;
        ensure_private(&self.snapshot_dir(), false)?;
        let staged = self.staging_path();
        let dest = self.snapshot_path();
        if dest.try_exists()? {
            return self.verify_snapshot();
        }
        self.install_from(&staged, &mut || Ok(()))
    }

    fn install_from(
        &self,
        staged: &Path,
        guard: &mut dyn FnMut() -> Result<()>,
    ) -> Result<FileProof> {
        let dest = self.snapshot_path();
        let mut proof = measure_checked(staged, Some(&self.snapshot), guard)?;
        let (file, stamp) = open(staged)?;
        ensure!(
            proof.identity == stamp && stamp.uid == unsafe { libc::geteuid() },
            "staging file replaced or foreign"
        );
        file.set_permissions(Permissions::from_mode(0o400))?;
        file.sync_all()?;
        let before = Identity::from(&file.metadata()?);
        ensure!(
            before.inode == stamp.inode
                && before.length == stamp.length
                && before.modified_seconds == stamp.modified_seconds
                && before.modified_nanoseconds == stamp.modified_nanoseconds
                && before.mode & 0o7777 == 0o400,
            "staging file changed during seal"
        );
        guard()?;
        unchanged(staged, &file, &before)?;
        publish(staged, &dest)?;
        let after = Identity::from(&file.metadata()?);
        let mut expected = before;
        expected.changed_seconds = after.changed_seconds;
        expected.changed_nanoseconds = after.changed_nanoseconds;
        ensure!(after == expected, "installed snapshot changed");
        unchanged(&dest, &file, &after)?;
        proof.identity = after;
        proof.path = dest;
        Ok(proof)
    }

    pub fn verify_snapshot(&self) -> Result<FileProof> {
        self.verify_snapshot_checked(|| Ok(()))
    }

    pub(super) fn verify_snapshot_checked(
        &self,
        mut guard: impl FnMut() -> Result<()>,
    ) -> Result<FileProof> {
        self.verify_snapshot_progress(|_| guard())
    }

    pub(super) fn verify_snapshot_progress(
        &self,
        guard: impl FnMut(u64) -> Result<()>,
    ) -> Result<FileProof> {
        self.validate()?;
        ensure_private(&self.snapshot_dir(), false)?;
        let proof = measure_progress(&self.snapshot_path(), Some(&self.snapshot), guard)?;
        ensure!(proof.identity.mode & 0o222 == 0, "snapshot is writable");
        if let Some(pin) = &self.bootstrap_handoff {
            ensure!(proof.sha256 == pin.file.sha256, "bootstrap SHA-256 changed");
        }
        Ok(proof)
    }
}

#[cfg(test)]
mod download_guard_tests {
    use super::*;
    use crate::replay::tests::{fixture, login, metadata};

    fn staged(bytes: &[u8]) -> Result<(tempfile::TempDir, ReplayPlan, Vec<u8>)> {
        let (tmp, plan) = fixture();
        let [s, c, o] = [(); 3].map(|_| tmp.path().join(uuid::Uuid::new_v4().to_string()));
        ensure_private(&s, true)?;
        let plan = plan.with_storage(s, c, o)?;
        let approved = serde_json::to_vec(&metadata(&plan))?;
        plan.download(&login(), &approved)?;
        fs::write(plan.staging_path(), bytes)?;
        fs::set_permissions(plan.staging_path(), Permissions::from_mode(0o600))?;
        Ok((tmp, plan, approved))
    }

    fn stop_at(call: usize) -> impl FnMut() -> Result<()> {
        let mut n = 0;
        move || {
            n += 1;
            ensure!(n != call, "guard stop");
            Ok(())
        }
    }

    #[test]
    fn guard_covers_download_install_and_recovery_of_staged_or_installed_bytes() -> Result<()> {
        let (_tmp, plan, approved) = staged(b"snapshot bytes")?;
        let original = identity(&plan.staging_path())?;
        for call in [1, 2] {
            let err = plan
                .completed_download_checked(&approved, stop_at(call))
                .unwrap_err();
            assert_eq!(err.to_string(), "guard stop");
            let err = plan.recover_download_checked(stop_at(call)).unwrap_err();
            assert_eq!(err.to_string(), "guard stop");
            assert_eq!(identity(&plan.staging_path())?, original);
            assert!(!plan.snapshot_path().exists());
        }
        // A stop after chmod and fsync can leave an already sealed staging
        // file. Recovery must verify it again before publishing the name.
        let err = plan
            .completed_download_checked(&approved, stop_at(3))
            .unwrap_err();
        assert_eq!(err.to_string(), "guard stop");
        let sealed = identity(&plan.staging_path())?;
        assert_eq!(sealed.inode, original.inode);
        assert_eq!(sealed.mode & 0o7777, 0o400);
        assert!(!plan.snapshot_path().exists());
        let proof = plan.recover_download()?.unwrap();
        assert_eq!(proof.identity.inode, original.inode);
        let err = plan.recover_download_checked(stop_at(2)).unwrap_err();
        assert_eq!(err.to_string(), "guard stop");
        assert_eq!(plan.recover_download()?, Some(proof));
        Ok(())
    }

    #[test]
    fn guard_stops_rejection_before_journal_and_during_isolated_recheck() -> Result<()> {
        let wrong: &[u8] = b"snapshot wrong";
        let (_tmp, plan, approved) = staged(wrong)?;
        let dir = plan.snapshot_dir();
        let err = plan
            .completed_download_checked(&approved, stop_at(2))
            .unwrap_err();
        assert_eq!(err.to_string(), "guard stop");
        assert_eq!(fs::read(plan.staging_path())?, wrong);
        assert_eq!(fs::read_dir(&dir)?.count(), 2);

        // Interrupt after journaling and before rename. Recovery must check
        // the guard again before isolation, during rehash and before unlink.
        let err = plan
            .completed_download_checked(&approved, || {
                ensure!(fs::read_dir(&dir)?.count() == 2, "journaled");
                Ok(())
            })
            .unwrap_err();
        assert_eq!(err.to_string(), "journaled");
        let err = plan.recover_download_checked(stop_at(1)).unwrap_err();
        assert_eq!(err.to_string(), "guard stop");
        assert_eq!(fs::read(plan.staging_path())?, wrong);
        // The first retry starts with a staged file, the second with its
        // parked inode. The second guard polls before and after rehash respectively.
        for _ in 0..2 {
            let err = plan.recover_download_checked(stop_at(2)).unwrap_err();
            assert_eq!(err.to_string(), "guard stop");
            assert!(!plan.staging_path().exists());
            assert_eq!(fs::read_dir(&dir)?.count(), 3);
        }
        assert!(plan.recover_download()?.is_none());
        assert_eq!(fs::read_dir(&dir)?.count(), 1);
        Ok(())
    }
}
