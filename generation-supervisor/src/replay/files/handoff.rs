//! Optional transfer from an exclusive, finished staging area. The managed
//! acquisition still owns the lane, the metadata probe and the snapshot proof.
use super::*;
use crate::storage::local::{PART, private_root, require_same_mount};
use std::os::fd::AsRawFd;

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct BootstrapHandoff {
    pub attempt: u64,
    pub versioned_uri: String,
    pub file: FileProof,
}

impl BootstrapHandoff {
    // Never require the old pathname on replay, renewal or journal reads.
    pub(in crate::replay) fn check_plan(&self, plan: &ReplayPlan) -> Result<()> {
        let f = &self.file;
        absolute(&f.path)?;
        ensure!(
            self.attempt > 0
                && plan.private_tail.is_none()
                && self.versioned_uri == plan.snapshot_uri()
                && f.path.file_name() == plan.snapshot_path().file_name()
                && !f.path.starts_with(&plan.root)
                && f.bytes == plan.snapshot.size
                && f.identity.length == f.bytes
                && f.identity.link_count == 1
                && f.identity.mode == libc::S_IFREG | 0o400
                && sha(&f.sha256)
                && f.sha256.bytes().any(|b| b != b'0'),
            "invalid sealed bootstrap handoff"
        );
        Ok(())
    }

    pub(crate) fn check_attempt(&self, attempt: u64) -> Result<()> {
        ensure!(
            self.attempt == attempt,
            "bootstrap handoff is for attempt {}, review a new source or rebind ordinary GCS acquisition for attempt {attempt}",
            self.attempt
        );
        Ok(())
    }

    /// Check custody before claiming a fresh attempt. No content is read and
    /// no reservation is made here. Once installed, the original name must
    /// disappear and only the acquisition intent can authorize recovery.
    pub fn verify_staged(&self, root: &Path) -> Result<()> {
        let source = &self.file;
        let parent = source.path.parent().context("missing staging parent")?;
        ensure!(
            !root.starts_with(parent) && !source.path.starts_with(root),
            "bootstrap staging must be separate from managed artifacts"
        );
        let from = private_root(parent)?;
        let to = private_root(root)?;
        let (file, stamp) = open(&source.path)?;
        ensure!(
            stamp == source.identity
                && stamp.uid == unsafe { libc::geteuid() }
                && stamp.gid == unsafe { libc::getegid() }
                && stamp.length == source.bytes
                && stamp.mode == libc::S_IFREG | 0o400,
            "staged bootstrap identity or permissions changed"
        );
        require_same_mount(&from, &to)?;
        require_same_mount(&from, &file)?;
        unchanged(&source.path, &file, &stamp)
    }

    fn check_moved_identity(&self, installed: &Identity) -> Result<()> {
        let mut expected = self.file.identity.clone();
        // A local rename changes ctime, never the inode, mtime or file data.
        expected.changed_seconds = installed.changed_seconds;
        expected.changed_nanoseconds = installed.changed_nanoseconds;
        ensure!(installed == &expected, "different bootstrap installed");
        Ok(())
    }

    pub(crate) fn check_install(&self, installed: &FileProof) -> Result<()> {
        self.check_moved_identity(&installed.identity)?;
        ensure!(
            installed.sha256 == self.file.sha256 && installed.bytes == self.file.bytes,
            "different bootstrap installed"
        );
        Ok(())
    }
}

fn absent(name: &Path) -> Result<bool> {
    match fs::symlink_metadata(name) {
        Ok(_) => Ok(false),
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(true),
        Err(e) => Err(e.into()),
    }
}

// Match the storage manifest's part boundaries independently of read size.
#[derive(Default)]
struct BootstrapParts {
    hash: Sha256,
    used: usize,
    digests: Vec<String>,
}

impl BootstrapParts {
    fn update(&mut self, mut bytes: &[u8]) {
        while !bytes.is_empty() {
            let (piece, rest) = bytes.split_at(bytes.len().min(PART - self.used));
            self.hash.update(piece);
            self.used += piece.len();
            if self.used == PART {
                self.flush();
            }
            bytes = rest;
        }
    }

    fn flush(&mut self) {
        self.digests
            .push(hex::encode(std::mem::take(&mut self.hash).finalize()));
        self.used = 0;
    }

    fn finish(mut self) -> Vec<String> {
        if self.used != 0 {
            self.flush();
        }
        self.digests
    }
}

impl ReplayPlan {
    #[cfg(test)]
    pub(crate) fn take_bootstrap(
        &self,
        metadata: &[u8],
        guard: impl FnMut(u64) -> Result<()>,
    ) -> Result<FileProof> {
        self.take_bootstrap_with_parts(metadata, guard)
            .map(|(proof, _)| proof)
    }

    /// The caller must have an authenticated managed acquisition order. Never
    /// create a child downloader on a discrepancy. A restart can find either
    /// the exact released source or the same inode under its final name.
    /// Compute the storage part digests from the very same snapshot read.
    pub(crate) fn take_bootstrap_with_parts(
        &self,
        metadata: &[u8],
        mut guard: impl FnMut(u64) -> Result<()>,
    ) -> Result<(FileProof, Vec<String>)> {
        self.accept_preflight(metadata)?;
        let pin = self.bootstrap_handoff.as_ref().context("missing handoff")?;
        let source = &pin.file;
        let src = source.path.parent().context("missing staging parent")?;
        let dir = self.snapshot_dir();
        let dest = self.snapshot_path();
        ensure!(
            self.managed_download()
                && source.identity.uid == unsafe { libc::geteuid() }
                && source.identity.gid == unsafe { libc::getegid() }
                && !dir.starts_with(src)
                && !source.path.starts_with(&dir),
            "expected an independent managed snapshot directory"
        );
        let from = private_root(src)?;
        let to = private_root(&dir)?;
        let _src_lock = RecoveryLock::acquire(&from)?;
        let _dst_lock = RecoveryLock::acquire(&to)?;
        require_same_mount(&from, &to)?;
        ensure!(
            from.metadata()?.dev() == source.identity.device
                && to.metadata()?.dev() == source.identity.device,
            "cross-device bootstrap handoff"
        );
        let (intent, expected) = self.intent()?;
        let installed = !absent(&dest)?;
        ensure!(
            installed == absent(&source.path)?,
            "ambiguous or missing bootstrap"
        );
        let check_directory = || -> Result<()> {
            for entry in fs::read_dir(&dir)? {
                let p = entry?.path();
                ensure!(p == intent || p == dest, "conflicting snapshot staging");
            }
            for (path, fd) in [(src, &from), (dir.as_path(), &to)] {
                let current = private_root(path)?.metadata()?;
                let pinned = fd.metadata()?;
                ensure!(
                    (current.dev(), current.ino()) == (pinned.dev(), pinned.ino()),
                    "bootstrap directory changed"
                );
            }
            Ok(())
        };
        check_directory()?;
        let path = if installed { &dest } else { &source.path };
        let (file, stamp) = open(path)?;
        require_same_mount(&from, &file)?;
        let _lock = RecoveryLock::acquire(&file)?;
        if installed {
            pin.check_moved_identity(&stamp)?;
        } else {
            ensure!(stamp == source.identity, "staged bootstrap changed");
        }
        // A paced check can take hours. Reject missing or foreign recovery
        // evidence before touching the payload and pin it across the read.
        let check_intent = || -> Result<Identity> {
            let record = identity(&intent)?;
            ensure!(
                record.uid == source.identity.uid
                    && record.device == stamp.device
                    && record.mode & 0o7777 == 0o400
                    && small(&intent, 64 * 1024)? == expected,
                "missing or changed acquisition intent"
            );
            Ok(record)
        };
        let prior = if installed || !absent(&intent)? {
            Some(check_intent()?)
        } else {
            None
        };
        let mut parts = BootstrapParts::default();
        let mut proof = measure_file(
            path,
            &file,
            stamp.clone(),
            Some(&self.snapshot),
            &mut guard,
            |chunk| parts.update(chunk),
        )?;
        pin.check_install(&proof)?;
        guard(proof.bytes)?;
        if prior.is_none() {
            check_directory()?;
            unchanged(path, &file, &stamp)?;
            ensure!(absent(&intent)?, "unexpected acquisition intent");
            self.enroll_download()?;
        }
        let record = check_intent()?;
        ensure!(
            prior.is_none_or(|pin| pin == record),
            "acquisition intent changed during verification"
        );
        check_directory()?;
        unchanged(path, &file, &stamp)?;
        if !installed {
            file.sync_all()?;
            let name = CString::new(dest.file_name().context("snapshot name")?.as_bytes())?;
            // SAFETY: both private directory descriptors and the identical,
            // manifest-checked basename stay live until renameat2 returns.
            let rc = unsafe {
                libc::renameat2(
                    from.as_raw_fd(),
                    name.as_ptr(),
                    to.as_raw_fd(),
                    name.as_ptr(),
                    libc::RENAME_NOREPLACE,
                )
            };
            if rc != 0 {
                return Err(std::io::Error::last_os_error().into());
            }
        }
        to.sync_all()?;
        from.sync_all()?;
        proof.identity = Identity::from(&file.metadata()?);
        proof.path = dest.clone();
        pin.check_install(&proof)?;
        unchanged(&dest, &file, &proof.identity)?;
        check_directory()?;
        ensure!(
            absent(&source.path)? && identity(&intent)? == record,
            "handoff changed"
        );
        Ok((proof, parts.finish()))
    }
}

#[test]
fn bootstrap_parts_consume_the_full_verified_read_once() -> Result<()> {
    let dir = tempfile::tempdir()?;
    let path = dir.path().join("snapshot");
    let mut data = vec![0xa5; 1 << 20];
    data.extend_from_slice(b"final unaligned bytes");
    put_once(&path, &data)?;
    let mut parts = BootstrapParts::default();
    let mut offsets = Vec::new();
    let (file, stamp) = open(&path)?;
    let proof = measure_file(
        &path,
        &file,
        stamp,
        None,
        |n| {
            offsets.push(n);
            Ok(())
        },
        |chunk| parts.update(chunk),
    )?;
    assert_eq!(offsets, [0, 1 << 20]);
    assert_eq!(proof.sha256, digest(&data));
    assert_eq!(parts.finish(), [proof.sha256]);
    Ok(())
}

#[test]
fn bootstrap_parts_follow_storage_boundaries_across_uneven_reads() {
    let mut data = vec![0x5a; PART];
    data[PART - 1] = 0x7f;
    data.extend_from_slice(b"short final part");
    let mut parts = BootstrapParts::default();
    parts.update(&data[..PART - 3]);
    parts.update(&data[PART - 3..PART + 5]);
    parts.update(&data[PART + 5..]);
    assert_eq!(
        parts.finish(),
        [digest(&data[..PART]), digest(&data[PART..])]
    );
}

#[test]
fn bootstrap_parts_omit_empty_final_part() {
    assert!(BootstrapParts::default().finish().is_empty());
    let data = vec![0x3c; PART];
    let mut parts = BootstrapParts::default();
    for chunk in data.chunks(1_000_003) {
        parts.update(chunk);
    }
    parts.update(&[]);
    assert_eq!(parts.finish(), [digest(&data)]);
}
