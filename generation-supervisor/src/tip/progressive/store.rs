use super::*;
use anyhow::bail;
use fs2::FileExt as Lock;
use std::{
    fs::{self, DirBuilder, Metadata, Permissions},
    io::{ErrorKind, Read, Write},
    os::unix::fs::{DirBuilderExt, OpenOptionsExt, PermissionsExt},
};
use tempfile::NamedTempFile;
use xxhash_rust::xxh64::Xxh64;

#[derive(Serialize, Deserialize, Eq, PartialEq)]
pub(super) struct Identity {
    dev: u64,
    ino: u64,
    size: u64,
    mtime: (i64, i64),
    ctime: (i64, i64),
}

pub(super) fn identity(m: &Metadata) -> Identity {
    Identity {
        dev: m.dev(),
        ino: m.ino(),
        size: m.len(),
        mtime: (m.mtime(), m.mtime_nsec()),
        ctime: (m.ctime(), m.ctime_nsec()),
    }
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Checkpoint {
    source: Identity,
    manifest_sha256: String,
}

pub(super) fn open_source(path: &Path) -> Result<File> {
    ensure!(
        path.is_absolute() && path.canonicalize()? == path,
        "noncanonical JET path"
    );
    let f = File::options()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    let m = f.metadata()?;
    ensure!(
        m.is_file() && m.nlink() == 1,
        "expected single-link regular file"
    );
    Ok(f)
}

pub(super) struct Store {
    dir: PathBuf,
    lock: File,
    floor: u64,
}

impl Drop for Store {
    fn drop(&mut self) {
        // A concurrently forked child may still have this open description.
        let _ = Lock::unlock(&self.lock);
    }
}

impl Store {
    pub fn open(root: &Path, epoch: u64) -> Result<Self> {
        Self::directory(root, epoch, true)
    }

    pub fn existing_epoch(root: &Path, epoch: u64) -> Result<Self> {
        Self::directory(root, epoch, false)
    }

    fn directory(root: &Path, epoch: u64, create: bool) -> Result<Self> {
        r2::archive_key(epoch)?;
        ensure!(root.is_absolute(), "relative early spool path");
        let mut dir = root.to_owned();
        for name in ["", "early-access", "v1", &format!("epoch-{epoch}")] {
            if !name.is_empty() {
                dir.push(name);
            }
            let parent = dir.parent().context("cannot use / as spool")?;
            ensure!(parent.canonicalize()? == parent, "indirect early spool");
            if create {
                match DirBuilder::new().mode(0o700).create(&dir) {
                    Ok(_) => File::open(parent)?.sync_all()?,
                    Err(e) if e.kind() == ErrorKind::AlreadyExists => (),
                    Err(e) => return Err(e.into()),
                }
            }
            let m = dir.symlink_metadata()?;
            ensure!(
                m.is_dir() && m.uid() == unsafe { libc::geteuid() } && m.mode() & 0o077 == 0,
                "early spool must be private"
            );
        }
        let lock = File::options()
            .read(true)
            .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
            .open(&dir)?;
        Lock::try_lock_exclusive(&lock).context("early publisher busy")?;
        Ok(Self {
            dir,
            lock,
            floor: 0,
        })
    }

    pub fn with_floor(mut self, floor: u64) -> Self {
        self.floor = floor;
        self
    }

    fn existing(&self, name: &str) -> Result<Option<File>> {
        let path = self.dir.join(name);
        match path.symlink_metadata() {
            Err(e) if e.kind() == ErrorKind::NotFound => return Ok(None),
            Ok(m) => ensure!(
                m.is_file() && m.mode() & 0o777 == 0o400 && m.uid() == unsafe { libc::geteuid() },
                "unsafe early object"
            ),
            Err(e) => return Err(e.into()),
        }
        Ok(Some(open_source(&path)?))
    }

    pub fn object(&self, chunk: &Chunk) -> Result<File> {
        let f = self
            .existing(&chunk.name())?
            .context("missing early object")?;
        ensure!(
            f.metadata()?.len() == chunk.len,
            "early object size mismatch"
        );
        Ok(f)
    }

    pub fn small(&self, name: &str) -> Result<Option<Vec<u8>>> {
        let Some(f) = self.existing(name)? else {
            return Ok(None);
        };
        let mut bytes = Vec::new();
        f.take(MAX_MANIFEST as u64 + 1).read_to_end(&mut bytes)?;
        ensure!(bytes.len() <= MAX_MANIFEST, "oversized early record");
        Ok(Some(bytes))
    }

    pub fn read(&self, chunk: &Chunk) -> Result<Vec<u8>> {
        let raw = self.small(&chunk.name())?.context("missing bucket page")?;
        ensure!(
            chunk.len == raw.len() as u64 && digest(&raw) == chunk.sha256,
            "corrupt bucket page"
        );
        Ok(raw)
    }

    fn checkpoint(&self, name: &str) -> Result<Option<Checkpoint>> {
        self.small(name)?
            .map(|b| serde_json::from_slice(&b))
            .transpose()
            .map_err(Into::into)
    }

    // Cleanup must never manufacture a missing directory, settle a pending
    // publication, or accept a checkpoint belonging to another source.
    pub fn closed_checkpoint(
        &self,
        progress: &Progress,
        source: &crate::replay::Identity,
    ) -> Result<Vec<u8>> {
        ensure!(
            self.existing(".next")?.is_none(),
            "unfinished early publication"
        );
        let raw = self.small(".checkpoint")?.context("no early checkpoint")?;
        let c: Checkpoint = serde_json::from_slice(&raw)?;
        ensure!(
            c.manifest_sha256 == progress.manifest_sha256
                && c.source.dev == source.device
                && c.source.ino == source.inode
                && c.source.size == source.length
                && c.source.mtime == (source.modified_seconds, source.modified_nanoseconds)
                && c.source.ctime == (source.changed_seconds, source.changed_nanoseconds),
            "unbound early checkpoint"
        );
        Ok(raw)
    }

    // Crash between the committed manifest rename and local checkpoint rename:
    // recover the latter only when it names the exact committed manifest.
    pub fn manifest(&self, epoch: u64) -> Result<Option<(Manifest, Vec<u8>)>> {
        let stable = self.checkpoint(".checkpoint")?;
        let Some(raw) = self.small(MANIFEST)? else {
            ensure!(stable.is_none(), "early manifest disappeared");
            return Ok(None);
        };
        let m = Manifest::parse(&raw, epoch)?;
        let hash = digest(&raw);
        if self
            .checkpoint(".next")?
            .is_some_and(|c| c.manifest_sha256 == hash)
        {
            self.settle()?;
        } else {
            ensure!(
                stable.is_some_and(|c| c.manifest_sha256 == hash),
                "early manifest rollback"
            );
        }
        Ok(Some((m, raw)))
    }

    pub fn changed_source(&self, current: &Identity) -> Result<bool> {
        let Some(prior) = self.checkpoint(".checkpoint")? else {
            return Ok(true);
        };
        let old = prior.source;
        Ok(old != *current
            && (old.ino != current.ino || old.dev != current.dev || old.size >= current.size))
    }

    fn settle(&self) -> Result<()> {
        fs::rename(self.dir.join(".next"), self.dir.join(".checkpoint"))?;
        self.lock.sync_all()?;
        Ok(())
    }

    pub fn commit(&self, raw: &[u8], identity: &Identity) -> Result<()> {
        self.replace(
            ".next",
            &serde_json::to_vec(&serde_json::json!({
                "source":identity, "manifest_sha256":digest(raw)
            }))?,
        )?;
        self.replace(MANIFEST, raw)?;
        self.settle()
    }

    fn temp(&self, len: u64) -> Result<NamedTempFile> {
        // Allow for filesystem allocation rounding and the local commit
        // records. An interrupted batch is resumed from the last manifest.
        ensure!(
            fs2::available_space(&self.dir)?
                > self
                    .floor
                    .saturating_add(len)
                    .saturating_add(2 * MAX_MANIFEST as u64),
            "insufficient space for early object above disk floor"
        );
        Ok(NamedTempFile::new_in(&self.dir)?)
    }

    fn freeze(&self, temp: &NamedTempFile) -> Result<()> {
        temp.as_file()
            .set_permissions(Permissions::from_mode(0o400))?;
        temp.as_file().sync_all()?;
        Ok(())
    }

    pub fn replace(&self, name: &str, bytes: &[u8]) -> Result<()> {
        ensure!(bytes.len() <= MAX_MANIFEST, "early record too large");
        self.existing(name)?;
        let mut temp = self.temp(bytes.len() as u64)?;
        temp.write_all(bytes)?;
        self.freeze(&temp)?;
        temp.persist(self.dir.join(name))?;
        self.lock.sync_all()?;
        Ok(())
    }

    // An interrupted transaction may have installed a chunk but never committed
    // a manifest. Adopt it only after checking its actual bytes.
    fn install(&self, temp: NamedTempFile, chunk: Chunk) -> Result<Chunk> {
        self.freeze(&temp)?;
        match temp.persist_noclobber(self.dir.join(chunk.name())) {
            Ok(_) => (),
            Err(e) if e.error.kind() == ErrorKind::AlreadyExists => {
                verify_object(self.object(&chunk)?, &chunk)?;
            }
            Err(e) => return Err(e.into()),
        }
        self.lock.sync_all()?;
        Ok(chunk)
    }

    pub fn put(&self, bytes: &[u8]) -> Result<Chunk> {
        let mut temp = self.temp(bytes.len() as u64)?;
        temp.write_all(bytes)?;
        self.install(
            temp,
            Chunk {
                len: bytes.len() as u64,
                sha256: digest(bytes),
            },
        )
    }

    pub fn stage(
        &self,
        source: &File,
        offset: u64,
        frame: &wire::Bucket,
        whole: &mut Sha256,
    ) -> Result<Chunk> {
        let mut temp = self.temp(frame.len)?;
        let mut hash = Xxh64::new(0);
        let mut skip = frame.header;
        let sha256 = stream(source, offset, frame.len, |bytes| {
            let start = skip.min(bytes.len());
            hash.update(&bytes[start..]);
            skip -= start;
            whole.update(bytes);
            temp.write_all(bytes)?;
            Ok(())
        })?;
        ensure!(
            hash.digest() == frame.checksum,
            "JET bucket checksum mismatch at offset {offset}"
        );
        self.install(
            temp,
            Chunk {
                len: frame.len,
                sha256,
            },
        )
    }

    pub fn verify_chunk(
        &self,
        source: &File,
        offset: u64,
        chunk: &Chunk,
        whole: &mut Sha256,
    ) -> Result<()> {
        // Check the stored bytes as well as the original source. Merely
        // re-statting a read-only object misses equal-length corruption.
        let object = self.object(chunk)?;
        let mut buf = vec![0; chunk.len.min(1 << 20) as usize];
        let mut at = 0;
        let sha = stream(source, offset, chunk.len, |bytes| {
            object.read_exact_at(&mut buf[..bytes.len()], at)?;
            ensure!(
                bytes == &buf[..bytes.len()],
                "early object differs from JET at {}",
                offset + at
            );
            at += bytes.len() as u64;
            whole.update(bytes);
            Ok(())
        })?;
        ensure!(
            sha == chunk.sha256,
            "published JET prefix changed at {offset}"
        );
        Ok(())
    }

    pub fn verify_prefix(
        &self,
        source: &File,
        m: &Manifest,
        buckets: &[Chunk],
        whole: &mut Sha256,
    ) -> Result<()> {
        let mut offset = 0;
        for c in std::iter::once(&m.header)
            .chain(buckets)
            .chain(&m.index_footer)
        {
            self.verify_chunk(source, offset, c, whole)?;
            offset += c.len;
        }
        if let Some(hash) = &m.archive_sha256 {
            ensure!(
                hex::encode(whole.clone().finalize()) == *hash,
                "closed JET digest changed"
            );
        }
        Ok(())
    }
}

fn stream(
    file: &File,
    offset: u64,
    len: u64,
    mut visit: impl FnMut(&[u8]) -> Result<()>,
) -> Result<String> {
    let mut buf = vec![0; len.min(1 << 20) as usize];
    let mut hash = Sha256::new();
    let mut done = 0;
    while done < len {
        let n = (len - done).min(buf.len() as u64) as usize;
        file.read_exact_at(&mut buf[..n], offset + done)?;
        hash.update(&buf[..n]);
        visit(&buf[..n])?;
        done += n as u64;
    }
    Ok(hex::encode(hash.finalize()))
}

pub(super) fn verify_object(f: File, c: &Chunk) -> Result<()> {
    if stream(&f, 0, c.len, |_| Ok(()))? != c.sha256 {
        bail!("corrupt immutable early object");
    }
    Ok(())
}
