//! Bounded, no-follow reads and crash-safe, no-replace installation on Linux.
use super::{ReplayPlan, Snapshot};
use anyhow::{Context, Result, ensure};
use base64::{Engine, engine::general_purpose::STANDARD};
use crc::{CRC_32_ISCSI, Crc};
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
    pub(super) fn executable(&self) -> Result<()> {
        self.validate()?;
        let proof = measure(&self.path, None)?;
        ensure!(
            proof.identity.mode & 0o111 != 0
                && proof.identity.mode & 0o222 == 0
                && proof.sha256 == self.sha256,
            "executable binding mismatch: {}",
            self.path.display()
        );
        Ok(())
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

pub(super) fn measure(path: &Path, snapshot: Option<&Snapshot>) -> Result<FileProof> {
    let (mut file, stamp) = open(path)?;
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
    let mut buf = vec![0; 1 << 20];
    let mut left = stamp.length;
    while left > 0 {
        let chunk = left.min(buf.len() as u64) as usize;
        file.read_exact(&mut buf[..chunk])?;
        sha.update(&buf[..chunk]);
        if snapshot.is_some() {
            checksum.update(&buf[..chunk]);
        }
        if let Some(m) = md5.as_mut() {
            m.update(&buf[..chunk]);
        }
        left -= chunk as u64;
    }
    unchanged(path, &file, &stamp)?;
    if let Some(s) = snapshot {
        ensure!(
            STANDARD.encode(checksum.finalize().to_be_bytes()) == s.crc32c,
            "snapshot CRC32C mismatch"
        );
        ensure!(
            md5.map(|m| STANDARD.encode(m.finalize())) == s.md5_hash,
            "snapshot MD5 mismatch"
        );
    }
    Ok(FileProof {
        path: path.to_owned(),
        bytes: stamp.length,
        sha256: hex::encode(sha.finalize()),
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

impl ReplayPlan {
    pub(super) fn sdk_staging_path(&self) -> PathBuf {
        self.snapshot_dir().join("snapshot.partial_.gstmp")
    }
    fn intent(&self) -> Result<(PathBuf, Vec<u8>)> {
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
    /// Only called by download after an exact generation metadata check and
    /// after establishing that neither staging name was already in use.
    pub(super) fn enroll_download(&self) -> Result<()> {
        let (path, bytes) = self.intent()?;
        put_once(&path, &bytes)
    }

    /// Call in the replacement executor under its exclusive epoch lock, only
    /// after previous scope drain and a fresh accept_preflight. The intent
    /// binds the previous successful metadata probe to this same generation,
    /// attempt and private directory inode. Never trust the SDK's filename
    /// alone. Unknown files and full-sized checksum failures are preserved.
    pub fn recover_download(&self) -> Result<Option<FileProof>> {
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
            return self.verify_snapshot().map(Some);
        }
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
        if id.length == self.snapshot.size {
            return self.install_from(&path).map(Some);
        }
        ensure!(
            id.length < self.snapshot.size
                && id.mode & 0o7777 == 0o600
                && self.storage.is_some()
                && dir
                    .file_name()
                    .and_then(|s| s.to_str())
                    .is_some_and(|s| uuid::Uuid::parse_str(s)
                        .is_ok_and(|u| u.get_version_num() == 4 && u.to_string() == s)),
            "retain oversized, non-private or unmanaged staging data"
        );
        // Move the known short write to a fresh name before unlink. A changed
        // inode, link count or any metadata mismatch preserves it for review.
        // An interruption leaves only this attempt's registered artifact.
        let token = uuid::Uuid::new_v4();
        let parked = dir.join(format!(".interrupted-{token}"));
        let receipt = serde_json::json!({"intent_sha256":digest(&expected),"short":id,"path":path,"parked":parked});
        put_once(
            &dir.join(format!(".interrupted-{token}.json")),
            &serde_json::to_vec(&receipt)?,
        )?;
        unchanged(&intent, &claim, &claim_id)?;
        unchanged(&path, &file, &id)?;
        publish(&path, &parked)?;
        let current = Identity::from(&file.metadata()?);
        let mut before = id;
        before.changed_seconds = current.changed_seconds;
        before.changed_nanoseconds = current.changed_nanoseconds;
        ensure!(before == current, "short download changed during isolation");
        unchanged(&parked, &file, &current)?;
        let m = fs::symlink_metadata(&dir)?;
        ensure!(
            (m.dev(), m.ino()) == (stamp.dev(), stamp.ino()),
            "snapshot directory rebound"
        );
        fs::remove_file(&parked)?;
        directory.sync_all()?;
        ensure!(file.metadata()?.nlink() == 0, "short download still linked");
        Ok(None)
    }

    /// Install only a complete, rehashed GCS object. A crash after the rename is
    /// recovered by validating the installed inode again, never overwriting it.
    pub fn install_snapshot(&self) -> Result<FileProof> {
        self.validate()?;
        ensure_private(&self.snapshot_dir(), false)?;
        let staged = self.staging_path();
        let dest = self.snapshot_path();
        if dest.try_exists()? {
            return self.verify_snapshot();
        }
        self.install_from(&staged)
    }

    fn install_from(&self, staged: &Path) -> Result<FileProof> {
        let dest = self.snapshot_path();
        let mut proof = measure(staged, Some(&self.snapshot))?;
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
        self.validate()?;
        ensure_private(&self.snapshot_dir(), false)?;
        let proof = measure(&self.snapshot_path(), Some(&self.snapshot))?;
        ensure!(proof.identity.mode & 0o222 == 0, "snapshot is writable");
        Ok(proof)
    }
}
