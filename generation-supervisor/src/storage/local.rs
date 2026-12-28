//! Linux managed trees. Use only the opened root and no-crossing descriptor lookups.
pub(super) mod agave;
pub(crate) mod disposable;
use super::*;
use std::{
    ffi::CString,
    fs,
    io::{self, Read},
    os::fd::{AsRawFd, FromRawFd},
    os::unix::{
        ffi::OsStrExt,
        fs::{MetadataExt, OpenOptionsExt},
    },
    process::Command,
};

pub(crate) const PART: usize = 32 * 1024 * 1024;

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Identity {
    dev: u64,
    inode: u64,
    mount: u64,
}
impl Identity {
    pub(super) fn mount(&self) -> u64 {
        self.mount
    }
    pub(super) fn same_mount(&self, other: &Identity) -> bool {
        self.dev == other.dev && self.mount == other.mount
    }
}
pub(super) fn identity(file: &File) -> Result<Identity> {
    let meta = file.metadata()?;
    let info = fs::read_to_string(format!("/proc/self/fdinfo/{}", file.as_raw_fd()))?;
    let mount = info
        .lines()
        .find_map(|line| line.strip_prefix("mnt_id:"))
        .context("missing mount ID")?
        .trim()
        .parse()?;
    Ok(Identity {
        dev: meta.dev(),
        inode: meta.ino(),
        mount,
    })
}
/// A bind mount can expose the same device while still preventing a rename.
pub(crate) fn require_same_mount(left: &File, right: &File) -> Result<()> {
    ensure!(
        identity(left)?.same_mount(&identity(right)?),
        "different mounts"
    );
    Ok(())
}

pub(crate) fn private_root(root: &Path) -> Result<File> {
    ensure!(
        root.is_absolute() && root.parent().is_some() && fs::canonicalize(root)? == root,
        "require an exact private root"
    );
    let dir = fs::OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
        .open(root)?;
    let meta = dir.metadata()?;
    ensure!(
        meta.uid() == unsafe { libc::geteuid() } && meta.mode() & 0o7777 == 0o700,
        "managed storage root must be owner-only 0700"
    );
    Ok(dir)
}

fn component(s: &str) -> Result<CString> {
    ensure!(
        !s.is_empty() && s != "." && s != ".." && !s.contains('/'),
        "invalid storage component"
    );
    Ok(CString::new(s)?)
}
fn open(dir: &File, path: &str, flags: i32, mode: u64) -> Result<File> {
    ensure!(
        !path.is_empty()
            && path
                .split('/')
                .all(|s| !s.is_empty() && s != "." && s != ".."),
        "invalid managed path"
    );
    let name = CString::new(path)?;
    let mut how: libc::open_how = unsafe { std::mem::zeroed() };
    how.flags = (flags
        | libc::O_CLOEXEC
        | libc::O_NOFOLLOW
        | if flags & libc::O_PATH == 0 {
            libc::O_NONBLOCK
        } else {
            0
        }) as u64;
    how.mode = mode;
    how.resolve = libc::RESOLVE_BENEATH | libc::RESOLVE_NO_SYMLINKS | libc::RESOLVE_NO_XDEV;
    // SAFETY: name, how and the borrowed directory live through this syscall.
    let fd = unsafe {
        libc::syscall(
            libc::SYS_openat2,
            dir.as_raw_fd(),
            name.as_ptr(),
            &how,
            std::mem::size_of_val(&how),
        )
    };
    if fd < 0 {
        return Err(io::Error::last_os_error().into());
    }
    Ok(unsafe { File::from_raw_fd(fd as i32) })
}
pub(crate) fn open_dir(dir: &File, path: &str) -> Result<File> {
    open(dir, path, libc::O_RDONLY | libc::O_DIRECTORY, 0)
}
pub(crate) fn read_file(dir: &File, path: &str) -> Result<File> {
    let file = open(dir, path, libc::O_RDONLY, 0)?;
    let m = file.metadata()?;
    ensure!(
        m.is_file() && m.nlink() == 1,
        "expected one regular file with one link"
    );
    Ok(file)
}
pub(super) fn mkdir(dir: &File, name: &str) -> Result<File> {
    let leaf = component(name)?;
    if unsafe { libc::mkdirat(dir.as_raw_fd(), leaf.as_ptr(), 0o700) } != 0 {
        return Err(io::Error::last_os_error().into());
    }
    let child = open_dir(dir, name)?;
    child.sync_all()?;
    dir.sync_all()?;
    Ok(child)
}
pub(super) fn install(dir: &File, from: &str, to: &str) -> Result<()> {
    install_between(dir, from, dir, to)
}
pub(super) fn install_between(from_dir: &File, from: &str, to_dir: &File, to: &str) -> Result<()> {
    let a = component(from)?;
    let b = component(to)?;
    let src = from_dir.as_raw_fd();
    let dst = to_dir.as_raw_fd();
    if src != dst {
        ensure!(
            identity(from_dir)?.same_mount(&identity(to_dir)?),
            "installation crosses a mount"
        );
    }
    if unsafe { libc::renameat2(src, a.as_ptr(), dst, b.as_ptr(), libc::RENAME_NOREPLACE) } != 0 {
        return Err(io::Error::last_os_error().into());
    }
    // Attempt both syncs even if the first one fails after the rename.
    let installed = to_dir.sync_all();
    if src != dst {
        from_dir.sync_all()?;
    }
    installed?;
    Ok(())
}
pub(crate) fn present(dir: &File, name: &str) -> Result<bool> {
    component(name)?;
    match open(dir, name, libc::O_PATH, 0) {
        Ok(_) => Ok(true),
        Err(err)
            if err
                .downcast_ref::<io::Error>()
                .is_some_and(|e| e.kind() == io::ErrorKind::NotFound) =>
        {
            Ok(false)
        }
        Err(err) => Err(err),
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub(crate) struct Entry {
    id: Identity,
    pub path: String,
    pub directory: bool,
    pub mode: u32,
    pub uid: u32,
    pub gid: u32,
    pub size: u64,
    allocated: u64,
    modified: (i64, i64),
    changed: (i64, i64),
    pub hash: String,
    pub parts: Vec<String>,
}
impl Entry {
    pub(super) fn identity(&self) -> &Identity {
        &self.id
    }
    pub(super) fn matches_archive(&self, id: &crate::replay::Identity) -> bool {
        self.id.dev == id.device
            && self.id.inode == id.inode
            && self.size == id.length
            && id.link_count == 1
            && id.uid == self.uid
            && id.gid == self.gid
            && self.mode == id.mode & 0o777
            && self.modified == (id.modified_seconds, id.modified_nanoseconds)
            && self.changed == (id.changed_seconds, id.changed_nanoseconds)
    }
    fn inspect(file: &File, path: String) -> Result<Self> {
        let m = file.metadata()?;
        ensure!(
            m.is_dir() || (m.is_file() && m.nlink() == 1),
            "symlink, special file or unexpected link"
        );
        ensure!(
            m.mode() & 0o7002 == 0 && m.uid() == unsafe { libc::geteuid() },
            "untrusted mode or owner"
        );
        Self::from_metadata(file, path, &m)
    }
    fn from_metadata(file: &File, path: String, m: &fs::Metadata) -> Result<Self> {
        Ok(Self {
            id: identity(file)?,
            path,
            directory: m.is_dir(),
            mode: m.mode() & 0o777,
            uid: m.uid(),
            gid: m.gid(),
            size: if m.is_dir() { 0 } else { m.len() },
            allocated: m.blocks() * 512,
            modified: (m.mtime(), m.mtime_nsec()),
            changed: (m.ctime(), m.ctime_nsec()),
            hash: String::new(),
            parts: vec![],
        })
    }
    pub(super) fn matches_recovery_file(&self, stamp: &super::held_jets::Stamp) -> bool {
        !self.directory
            && self.id.dev == stamp.device
            && self.id.inode == stamp.inode
            && self.uid == stamp.uid
            && self.gid == stamp.gid
            && self.mode == stamp.mode
            && self.size == stamp.bytes
            && self.allocated == stamp.allocated
            && self.modified == stamp.modified
            && self.changed >= stamp.changed
    }
    pub(super) fn same_metadata(&self, other: &Self, partial: bool) -> bool {
        self.id == other.id
            && self.path == other.path
            && self.directory == other.directory
            && self.mode == other.mode
            && self.uid == other.uid
            && self.gid == other.gid
            && self.size == other.size
            && (self.directory && partial
                || (self.changed == other.changed && self.modified == other.modified))
    }
    pub fn same_data(&self, other: &Self) -> bool {
        self.path == other.path
            && self.directory == other.directory
            && self.mode == other.mode
            && self.uid == other.uid
            && self.gid == other.gid
            && self.size == other.size
            && self.hash == other.hash
            && self.parts == other.parts
    }
    fn freeze(mut self, file: &mut File) -> Result<Self> {
        scans::check()?;
        if !self.directory {
            let mut h = Sha256::new();
            let mut left = self.size;
            let mut buf = vec![0; (left.min(PART as u64)) as usize];
            while left > 0 {
                let size = left.min(PART as u64) as usize;
                scans::read(file, &mut buf[..size])?;
                if self.size > PART as u64 {
                    h.update(&buf[..size]);
                }
                self.parts.push(sha(&buf[..size]));
                left -= size as u64;
            }
            self.hash = if self.parts.len() == 1 {
                self.parts[0].clone()
            } else {
                hex::encode(h.finalize())
            };
        }
        file.sync_all()?;
        let synced = Self::inspect(file, self.path.clone())?;
        ensure!(
            self.same_metadata(&synced, false),
            "file changed during scan"
        );
        // Delayed allocation can change st_blocks at fsync without changing
        // the file's identity or bytes. Price the resulting allocation.
        self.allocated = synced.allocated;
        Ok(self)
    }
}

#[derive(Default, Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub(crate) struct Manifest(pub Vec<Entry>);
impl Manifest {
    pub(super) fn check_landed(
        &self,
        archive: &crate::replay::Archive,
        tail: Option<&crate::replay::TailMember>,
    ) -> Result<()> {
        use crate::r2;
        let mut expected = BTreeMap::new();
        let mut add = |n: u64, digest: &str, bytes: u64| -> Result<()> {
            let checksum = r2::checksum_bytes(n, digest)?;
            expected.insert(r2::archive_key(n)?, (bytes, digest.to_owned()));
            expected.insert(
                r2::checksum_key(n)?,
                (checksum.len() as u64, sha(&checksum)),
            );
            Ok(())
        };
        add(archive.epoch, &archive.sha256, archive.bytes)?;
        if let Some(other) = tail {
            add(other.epoch, &other.sha256, other.archive.length)?;
        }
        let key = r2::archive_key(archive.epoch)?;
        let mut identities = BTreeMap::from([(key, &archive.identity)]);
        if let Some(t) = tail {
            identities.insert(r2::archive_key(t.epoch)?, &t.archive);
            identities.insert(r2::checksum_key(t.epoch)?, &t.checksum);
        }
        let mut indexes = BTreeMap::new();
        for item in &self.0 {
            if item.path.is_empty() && item.directory {
                continue;
            }
            if item.directory && item.path == "compact-indexes" {
                continue;
            }
            if let Some(index) = item.path.strip_prefix("compact-indexes/") {
                let (epoch, name) = index.split_once('/').unwrap_or((index, ""));
                let n = epoch.parse::<u64>()?;
                ensure!(
                    n.to_string() == epoch
                        && (archive.epoch - 1..=tail.map_or(archive.epoch, |p| p.epoch))
                            .contains(&n),
                    "foreign compact index directory"
                );
                if !item.directory {
                    let (cid, _) = lanes::index_name(n, name).context("unknown compact index")?;
                    ensure!(
                        *indexes.entry(n).or_insert(cid) == cid
                            && cid
                                .bytes()
                                .all(|c| c.is_ascii_lowercase() || (b'2'..=b'7').contains(&c)),
                        "conflicting compact index"
                    );
                } else {
                    ensure!(name.is_empty(), "unexpected nested index directory");
                }
                continue;
            }
            ensure!(!item.directory, "nested archive output");
            if item.path == "genesis.bin" {
                ensure!(
                    item.size == 132_347
                        && item.hash
                            == "45296998a6f8e2a784db5d9f95e18fc23f70441a1039446801089879b08c7ef0",
                    "unrecognized genesis"
                );
                continue;
            }
            if let Some(id) = identities.get(&item.path) {
                ensure!(
                    item.matches_archive(id),
                    "local archive differs from committed producer inode"
                );
            }
            ensure!(
                expected.remove(&item.path) == Some((item.size, item.hash.clone())),
                "unverified file in archive output"
            );
        }
        ensure!(expected.is_empty(), "missing local archive or sidecar");
        Ok(())
    }

    pub fn allocated(&self) -> u64 {
        self.0.iter().map(|e| e.allocated).sum()
    }
    pub fn logical(&self) -> u64 {
        self.0.iter().map(|e| e.size).sum()
    }
    pub fn digest(&self) -> Result<String> {
        Ok(sha(&serde_json::to_vec(self)?))
    }
    pub fn same_data(&self, other: &Self) -> bool {
        self.0.len() == other.0.len() && self.0.iter().zip(&other.0).all(|(a, b)| a.same_data(b))
    }
}
fn walk(dir: &File, base: &str, items: &mut Vec<Entry>, freeze: bool) -> Result<()> {
    let list = fs::read_dir(format!("/proc/self/fd/{}", dir.as_raw_fd()))?;
    let mut names = Vec::new();
    for item in list {
        scans::check()?;
        let name = item?
            .file_name()
            .into_string()
            .map_err(|_| anyhow::anyhow!("non-UTF8 artifact path"))?;
        ensure!(
            !name.chars().any(char::is_control),
            "control bytes in artifact path"
        );
        names.push(name);
    }
    names.sort_unstable();
    for name in names {
        scans::check()?;
        let path = if base.is_empty() {
            name.clone()
        } else {
            format!("{base}/{name}")
        };
        ensure!(
            path.len() < 4096 && path.matches('/').count() < 128,
            "tree too deep"
        );
        let probe = open(dir, &name, libc::O_PATH, 0)?;
        let entry = Entry::inspect(&probe, path.clone())?;
        if !freeze && !entry.directory {
            items.push(entry);
            continue;
        }
        let mut file = if entry.directory {
            open_dir(dir, &name)?
        } else {
            read_file(dir, &name)?
        };
        let idx = items.len();
        let directory = entry.directory;
        items.push(entry);
        if directory {
            walk(&file, &path, items, freeze)?;
        }
        if freeze {
            items[idx] = items[idx].clone().freeze(&mut file)?;
        }
    }
    Ok(())
}
/// Metadata only. An operator can move a root-owned recovery file into a
/// private recovery directory without changing its owner or opening it for
/// reading. This is never a content manifest for retirement or transfer.
pub(crate) fn recovery_metadata(dir: &File) -> Result<Manifest> {
    recovery_tree(dir, unsafe { libc::geteuid() })
}

fn recovery_tree(dir: &File, uid: u32) -> Result<Manifest> {
    let meta = dir.metadata()?;
    ensure!(
        meta.is_dir() && meta.uid() == uid && meta.mode() & 0o7777 == 0o700,
        "invalid recovery directory"
    );
    let mut entries = vec![Entry::from_metadata(dir, String::new(), &meta)?];
    for item in fs::read_dir(format!("/proc/self/fd/{}", dir.as_raw_fd()))? {
        let name = item?
            .file_name()
            .into_string()
            .map_err(|_| anyhow::anyhow!("invalid recovery name"))?;
        entries.push(recovery_member(dir, &name, uid)?);
    }
    entries.sort_by(|a, b| a.path.cmp(&b.path));
    Ok(Manifest(entries))
}

fn recovery_member(dir: &File, name: &str, uid: u32) -> Result<Entry> {
    component(name)?;
    let f = open(dir, name, libc::O_PATH, 0)?;
    let m = f.metadata()?;
    ensure!(
        m.is_file()
            && m.nlink() == 1
            && (m.uid() == 0 || m.uid() == uid)
            && matches!(
                m.mode() & 0o7777,
                0o400 | 0o440 | 0o444 | 0o600 | 0o640 | 0o644
            ),
        "unexpected file in recovery archive"
    );
    Entry::from_metadata(&f, name.to_owned(), &m)
}

// Recovery imports are flat. Only their directory timestamps and block
// count may change as a suffix is removed. File stamps remain exact.
pub(super) fn recovery_remainder(
    root: &File,
    name: &str,
    expected: &Manifest,
    partial: bool,
) -> Result<usize> {
    if partial && !present(root, name)? {
        return Ok(0);
    }
    let actual = recovery_metadata(&open_dir(root, name)?)?;
    ensure!(
        if partial {
            actual.0.len() <= expected.0.len()
                && expected.0[0].same_metadata(&actual.0[0], true)
                && actual.0[1..] == expected.0[1..actual.0.len()]
        } else {
            actual == *expected
        },
        "recovery tree differs from the confirmed import"
    );
    Ok(actual.0.len())
}

pub(crate) fn unlink_recovery_member(dir: &File, item: &Entry) -> Result<()> {
    ensure!(
        !item.directory && *item == recovery_member(dir, &item.path, unsafe { libc::geteuid() })?,
        "recovery member changed at unlink"
    );
    unlink_entry(dir, &item.path, false)
}

pub(super) fn remove_recovery(
    root: &File,
    name: &str,
    expected: &Manifest,
    partial: bool,
    unused: impl FnOnce(bool) -> Result<()>,
    fence: impl Fn() -> Result<()>,
) -> Result<()> {
    let remaining = recovery_remainder(root, name, expected, partial)?;
    unused(remaining == 0)?;
    for item in expected.0[..remaining].iter().rev() {
        fence()?;
        let dir = open_dir(root, name)?;
        let head = Entry::inspect(&dir, String::new())?;
        ensure!(
            expected.0[0].same_metadata(&head, true),
            "recovery directory changed at unlink"
        );
        if item.directory {
            unlink_entry(root, name, true)?;
        } else {
            unlink_recovery_member(&dir, item)?;
        }
    }
    Ok(())
}

/// Enumerate a complete portable tree without opening any regular file for
/// reading. Never use this as the content proof for parking or retirement.
pub(super) fn portable_metadata(root: &File, name: &str) -> Result<Manifest> {
    let dir = open_dir(root, name)?;
    let mut m = Manifest(vec![Entry::inspect(&dir, String::new())?]);
    walk(&dir, "", &mut m.0, false)?;
    check_metadata(root, name, &m)?;
    Ok(m)
}

impl Manifest {
    /// renameat2 updates the moved directory's ctime, never its children.
    pub(super) fn same_relocated_metadata(&self, before: &Self) -> bool {
        let (Some(root), Some(old)) = (self.0.first(), before.0.first()) else {
            return false;
        };
        let mut expected = old.clone();
        expected.changed = root.changed;
        root.directory && root.path.is_empty() && root == &expected && self.0[1..] == before.0[1..]
    }
}

// Validate all entry names and types before reading any file contents.
pub(crate) fn portable_snapshot(
    root: &File,
    name: &str,
    validate: impl FnOnce(&Manifest) -> Result<()>,
) -> Result<Manifest> {
    let dir = open_dir(root, name)?;
    let mut m = Manifest(vec![Entry::inspect(&dir, String::new())?]);
    walk(&dir, "", &mut m.0, false)?;
    // The census checks this process too. Hold only the parent across
    // that check, then reopen the candidate and revalidate its inode.
    drop(dir);
    validate(&m)?;
    let mut dir = open_dir(root, name)?;
    ensure!(m.0[0].identity() == &identity(&dir)?, "candidate replaced");
    for item in m.0.iter_mut().skip(1).rev() {
        let mut f = if item.directory {
            open_dir(&dir, &item.path)?
        } else {
            read_file(&dir, &item.path)?
        };
        ensure!(
            item.same_metadata(&Entry::inspect(&f, item.path.clone())?, false),
            "changed lane member"
        );
        *item = item.clone().freeze(&mut f)?;
    }
    m.0[0] = m.0[0].clone().freeze(&mut dir)?;
    check_metadata(root, name, &m)?;
    Ok(m)
}
pub(super) fn snapshot(root: &File, name: &str) -> Result<Manifest> {
    let mut dir = open_dir(root, name)?;
    let mut items = vec![Entry::inspect(&dir, String::new())?];
    ensure!(
        items[0].mode == 0o700,
        "artifact directory must remain private"
    );
    walk(&dir, "", &mut items, true)?;
    items[0] = items[0].clone().freeze(&mut dir)?;
    Ok(Manifest(items))
}

/// Reconstruct exactly the regular three-entry manifest. The guardian read
/// the payload through EOF and reported its identity *after* the rename.
/// Unlike the handoff itself, this comparison accepts no ctime change.
pub(super) fn bootstrap_snapshot(
    root: &File,
    name: &str,
    proof: &crate::replay::FileProof,
    parts: Vec<String>,
    expected_intent: &[u8],
) -> Result<Manifest> {
    let mut dir = open_dir(root, name)?;
    let parent = Entry::inspect(&dir, String::new())?;
    let leaf = proof
        .path
        .file_name()
        .and_then(|s| s.to_str())
        .context("snapshot name")?;
    ensure!(
        parent.mode == 0o700
            && proof.bytes > 0
            && parts.len() as u64 == proof.bytes.div_ceil(PART as u64)
            && (parts.len() != 1 || parts[0] == proof.sha256),
        "invalid bootstrap parts"
    );
    check_hash(&proof.sha256)?;
    for hash in &parts {
        check_hash(hash)?;
    }
    let mut manifest = portable_metadata(root, name)?;
    let [base, intent, snapshot] = manifest.0.as_mut_slice() else {
        bail!("unexpected bootstrap tree");
    };
    ensure!(
        parent.same_metadata(base, false)
            && intent.path == ".snapshot-intent-v1.json"
            && !intent.directory
            && intent.mode == 0o400
            && intent.size == expected_intent.len() as u64
            && snapshot.path == leaf
            && !snapshot.directory
            && snapshot.mode == 0o400
            && snapshot.size == proof.bytes,
        "wrong bootstrap directory or members"
    );
    let mut record = read_file(&dir, &intent.path)?;
    *intent = intent.clone().freeze(&mut record)?;
    ensure!(
        intent.hash == sha(expected_intent),
        "changed bootstrap intent"
    );
    let file = read_file(&dir, leaf)?;
    file.sync_all()?;
    let synced = Entry::inspect(&file, leaf.into())?;
    ensure!(
        snapshot.same_metadata(&synced, false)
            && crate::replay::Identity::from(&file.metadata()?) == proof.identity,
        "bootstrap changed after acquisition"
    );
    snapshot.allocated = synced.allocated;
    snapshot.hash = proof.sha256.clone();
    snapshot.parts = parts;
    *base = parent.freeze(&mut dir)?;
    check_metadata(root, name, &manifest)?;
    Ok(manifest)
}

/// A failed, uncommitted replay may leave an empty archive inode. Only
/// the exact epoch name *and* zero length prove it cannot hold an archive.
/// Never walk an unknown directory or hash a potentially useful archive.
pub(super) fn failed_output(root: &File, name: &str, epoch: Option<u64>) -> Result<Manifest> {
    let mut dir = open_dir(root, name)?;
    let parent = Entry::inspect(&dir, String::new())?;
    ensure!(parent.mode == 0o700, "output root must remain private");
    let archive = epoch.map(|n| format!("epoch-{n}.jet"));
    let mut entries = vec![];
    for entry in fs::read_dir(format!("/proc/self/fd/{}", dir.as_raw_fd()))? {
        let leaf = entry?.file_name();
        let leaf = leaf.to_str().context("unrecognized output")?;
        ensure!(
            leaf == "genesis.bin" || archive.as_deref() == Some(leaf),
            "unexpected replay output"
        );
        let mut file = read_file(&dir, leaf)?;
        let entry = Entry::inspect(&file, leaf.into())?;
        if leaf == "genesis.bin" {
            ensure!(
                entry.size == 132_347 && entry.mode == 0o400,
                "unexpected genesis metadata"
            );
            let entry = entry.freeze(&mut file)?;
            ensure!(
                entry.hash == "45296998a6f8e2a784db5d9f95e18fc23f70441a1039446801089879b08c7ef0",
                "unrecognized mainnet genesis"
            );
            entries.push(entry);
        } else {
            ensure!(
                entry.size == 0 && matches!(entry.mode, 0o400 | 0o600),
                "retain potential archive"
            );
            entries.push(entry.freeze(&mut file)?);
        }
    }
    entries.sort_by(|a, b| a.path.cmp(&b.path));
    entries.insert(0, parent.freeze(&mut dir)?);
    Ok(Manifest(entries))
}

/// Revalidate every previously hashed entry and directory under the same
/// private mutation fence. A changed child list changes its parent ctime.
pub(super) fn check_metadata(root: &File, name: &str, expected: &Manifest) -> Result<()> {
    let dir = open_dir(root, name)?;
    for e in &expected.0 {
        scans::check()?;
        let fd = if e.path.is_empty() {
            dir.try_clone()?
        } else {
            open(&dir, &e.path, libc::O_PATH, 0)?
        };
        let actual = Entry::inspect(&fd, e.path.clone())?;
        ensure!(
            e.same_metadata(&actual, false),
            "identity changed since full verification"
        );
    }
    Ok(())
}

/// Reconciliation allows an already removed suffix. Replaced files, even if their
/// content is identical, never match. Parent ctimes change during partial deletion.
pub(crate) fn remove_manifest(
    root: &File,
    name: &str,
    expected: &Manifest,
    partial: bool,
    check_unused: impl FnOnce(bool) -> Result<()>,
    before_unlink: impl Fn() -> Result<()>,
) -> Result<()> {
    let remaining = if partial {
        if !present(root, name)? {
            return check_unused(true);
        }
        let actual = snapshot(root, name)?;
        ensure!(actual.0.len() <= expected.0.len(), "unregistered child");
        for (item, saved) in actual.0.iter().zip(&expected.0) {
            ensure!(
                saved.same_metadata(item, true) && saved.same_data(item),
                "tree changed before retirement"
            );
        }
        actual.0.len()
    } else {
        // The complete tree was just hashed before the intent. Revalidate
        // metadata here, keeping the final process check close to unlink.
        check_metadata(root, name, expected)?;
        expected.0.len()
    };
    check_unused(false)?;
    for item in expected.0[..remaining].iter().rev() {
        // A large tree can take many fsyncs. Recheck authority before each
        // member, leaving the exact physical identity check next to unlinkat.
        scans::check()?;
        before_unlink()?;
        let path = if item.path.is_empty() {
            name.to_owned()
        } else {
            format!("{name}/{}", item.path)
        };
        let (parent, leaf) = match path.rsplit_once('/') {
            Some((base, leaf)) => (open_dir(root, base)?, leaf),
            None => (root.try_clone()?, path.as_str()),
        };
        let entry = Entry::inspect(&open(&parent, leaf, libc::O_PATH, 0)?, item.path.clone())?;
        ensure!(
            item.same_metadata(&entry, true),
            "identity changed at unlink"
        );
        unlink_entry(&parent, leaf, item.directory)?;
    }
    Ok(())
}

fn unlink_entry(parent: &File, leaf: &str, directory: bool) -> Result<()> {
    scans::check()?;
    let component = component(leaf)?;
    let flags = if directory { libc::AT_REMOVEDIR } else { 0 };
    if unsafe { libc::unlinkat(parent.as_raw_fd(), component.as_ptr(), flags) } != 0 {
        return Err(io::Error::last_os_error().into());
    }
    parent.sync_all()?;
    Ok(())
}

fn references(bytes: &[u8], target: &Path) -> bool {
    let needle = target.as_os_str().as_bytes();
    bytes.windows(needle.len()).enumerate().any(|(i, w)| {
        w == needle
            && (i == 0
                || matches!(
                    bytes[i - 1],
                    0 | b'=' | b':' | b' ' | b'\t' | b'"' | b'\'' | b','
                ))
            && bytes
                .get(i + needle.len())
                .is_none_or(|b| matches!(b, 0 | b'/' | b':' | b' ' | b'\n' | b'"' | b'\'' | b','))
    })
}

// A reaped task has no /proc entry. An exited task still awaiting wait(2)
// has an entry but no fs_struct. A zombie *leader* can have living sibling
// threads, so do not rely on the state letter alone. Parse after the final
// ')' because comm can contain arbitrary bytes, whitespace and parentheses.
fn lone_zombie(stat: &[u8]) -> bool {
    let Some(end) = stat.iter().rposition(|&b| b == b')') else {
        return false;
    };
    let mut fields = stat[end + 1..]
        .split(u8::is_ascii_whitespace)
        .filter(|s| !s.is_empty());
    // /proc/PID/stat field 3 is state, field 20 is num_threads.
    fields.next() == Some(b"Z".as_slice()) && fields.nth(16) == Some(b"1".as_slice())
}
fn no_live_threads(path: &Path) -> Result<bool> {
    let before = fs::read(path.join("stat"))?;
    if !lone_zombie(&before) {
        return Ok(false);
    }
    let tasks = fs::read_dir(path.join("task"))?
        .map(|e| e.map(|entry| entry.file_name()))
        .collect::<io::Result<Vec<_>>>()?;
    Ok(tasks.len() == 1
        && Some(tasks[0].as_os_str()) == path.file_name()
        && fs::read(path.join("stat"))? == before)
}

fn process(path: &Path, target: &Path, ids: &BTreeSet<(u64, u64)>) -> Result<()> {
    for name in ["cmdline", "maps"] {
        let data = fs::read(path.join(name))?;
        ensure!(!references(&data, target), "active {name} reference");
        if name == "maps" {
            for line in data.split(|b| *b == b'\n').filter(|l| !l.is_empty()) {
                let mut fields = line
                    .split(u8::is_ascii_whitespace)
                    .filter(|f| !f.is_empty())
                    .skip(3);
                let dev = std::str::from_utf8(fields.next().context("missing mapping device")?)?;
                let inode: u64 =
                    std::str::from_utf8(fields.next().context("missing mapping inode")?)?
                        .parse()?;
                if inode != 0 {
                    let (maj, min) = dev.split_once(':').context("missing mapping major")?;
                    let dev =
                        libc::makedev(u32::from_str_radix(maj, 16)?, u32::from_str_radix(min, 16)?);
                    ensure!(!ids.contains(&(dev, inode)), "mapped artifact inode");
                }
            }
        }
    }
    let examine = |p: &Path| -> Result<()> {
        let link = fs::read_link(p)?;
        ensure!(
            !references(link.as_os_str().as_bytes(), target),
            "active process reference"
        );
        let meta = fs::metadata(p)?;
        ensure!(
            !ids.contains(&(meta.dev(), meta.ino())),
            "open artifact inode"
        );
        Ok(())
    };
    for name in ["cwd", "root", "exe"] {
        if let Err(e) = examine(&path.join(name)) {
            if e.downcast_ref::<io::Error>()
                .is_some_and(|io| io.kind() == io::ErrorKind::NotFound)
                && fs::read(path.join("cmdline"))?.is_empty()
                && (name == "exe" || no_live_threads(path)?)
            {
                continue;
            }
            return Err(e);
        }
    }
    for fd in fs::read_dir(path.join("fd"))? {
        let p = fd?.path();
        if let Err(e) = examine(&p) {
            if e.downcast_ref::<io::Error>()
                .is_some_and(|io| io.kind() == io::ErrorKind::NotFound)
                && !p.try_exists()?
            {
                continue;
            }
            return Err(e);
        }
    }
    Ok(())
}

fn scan_host(target: &Path, ids: &BTreeSet<(u64, u64)>) -> Result<()> {
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "cannot establish a full host process census without privilege"
    );
    ensure!(
        !references(&fs::read("/proc/self/mountinfo")?, target),
        "artifact mount present"
    );

    for item in fs::read_dir("/proc")? {
        let entry = item?;
        if entry.file_name().as_bytes().iter().all(u8::is_ascii_digit) {
            let path = entry.path();
            if let Err(err) = process(&path, target, ids)
                && path.try_exists()?
            {
                return Err(err).with_context(|| {
                    format!(
                        "cannot retire: PID {} referenced tree or was not inspectable",
                        entry.file_name().to_string_lossy()
                    )
                });
            }
        }
    }
    Ok(())
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub(super) struct Checkout {
    repository: PathBuf,
    revision: String,
    identity: Identity,
}
impl Checkout {
    pub fn new(repo: &Path, revision: &str) -> Result<Self> {
        ensure!(
            repo.is_absolute()
                && fs::canonicalize(repo)? == repo
                && matches!(revision.len(), 40 | 64)
                && revision.bytes().all(|b| b.is_ascii_hexdigit()),
            "require canonical repository and full revision"
        );
        Ok(Self {
            repository: repo.into(),
            revision: revision.into(),
            identity: identity(&File::open(repo)?)?,
        })
    }
    fn git(&self, args: &[&str]) -> Result<Vec<u8>> {
        ensure!(
            Self::new(&self.repository, &self.revision)? == *self,
            "repository changed"
        );
        let out = Command::new("/usr/bin/git")
            .env_clear()
            .env("PATH", "/usr/bin:/bin")
            .env("GIT_CONFIG_NOSYSTEM", "1")
            .env("GIT_TERMINAL_PROMPT", "0")
            .arg("-C")
            .arg(&self.repository)
            .args([
                "-c",
                "core.hooksPath=/dev/null",
                "-c",
                "core.fsmonitor=false",
                "worktree",
            ])
            .args(args)
            .output()?;
        ensure!(
            out.status.success(),
            "Git refused registered worktree operation"
        );
        Ok(out.stdout)
    }
    // A linked checkout leaves administrative data and patch objects in
    // another repository. Fetch just the approved tip via upload-pack so
    // every object lives in the epoch, even when the source is local.
    pub fn clone_epoch(&self, path: &Path, epoch: u64) -> Result<()> {
        ensure!(
            Self::new(&self.repository, &self.revision)? == *self,
            "source changed"
        );
        let branch = format!("repair/epoch-{epoch}");
        let run = |args: &[&str]| -> Result<Vec<u8>> {
            // Bound the whole Git process group, including upload-pack. A
            // failed or timed-out fetch remains enrolled in Writing.
            let out = Command::new("/usr/bin/timeout")
                .args(["--kill-after=5s", "120s", "/usr/bin/git"])
                .env_clear()
                .env("PATH", "/usr/bin:/bin")
                .env("GIT_CONFIG_NOSYSTEM", "1")
                .env("GIT_CONFIG_GLOBAL", "/dev/null")
                .env("GIT_NO_REPLACE_OBJECTS", "1")
                .env("GIT_NO_LAZY_FETCH", "1")
                .env("GIT_TERMINAL_PROMPT", "0")
                .env(
                    "GIT_ALLOW_PROTOCOL",
                    if args[0] == "fetch" { "file" } else { "" },
                )
                .current_dir(path)
                .env("TMPDIR", path)
                .args([
                    "-c",
                    "core.hooksPath=/dev/null",
                    "-c",
                    "core.fsmonitor=false",
                    "-c",
                    "gc.auto=0",
                ])
                .args(args)
                .output()?;
            ensure!(out.status.success(), "epoch repository {} failed", args[0]);
            Ok(out.stdout)
        };
        let format = if self.revision.len() == 40 {
            "--object-format=sha1"
        } else {
            "--object-format=sha256"
        };
        run(&[
            "init",
            "--quiet",
            "--template=",
            format,
            "--initial-branch",
            &branch,
            ".",
        ])?;
        // Never materialize a symlink in a managed artifact, even during
        // interrupted checkout. The sandbox excludes the historical stub.
        run(&["config", "core.symlinks", "false"])?;
        run(&[
            "fetch",
            "--depth=1",
            "--no-tags",
            "--no-write-fetch-head",
            "--no-auto-maintenance",
            "--no-recurse-submodules",
            "--",
            self.repository.to_str().context("repository path")?,
            &self.revision,
        ])?;
        run(&["checkout", "--quiet", "-b", &branch, &self.revision])?;
        ensure!(
            run(&["rev-list", "--all"])? == format!("{}\n", self.revision).as_bytes()
                && run(&["for-each-ref", "--format=%(refname)"])?
                    == format!("refs/heads/{branch}\n").as_bytes()
                && !path.join(".git/objects/info/alternates").try_exists()?,
            "expected one independent epoch branch and revision"
        );
        Ok(())
    }
    // Only old, already registered linked worktrees use these operations.
    pub fn registered(&self, path: &Path) -> Result<bool> {
        let list = self.git(&["list", "--porcelain", "-z"])?;
        let rows = list.split(|b| *b == 0).collect::<Vec<_>>();
        for (i, row) in rows.iter().enumerate() {
            if row.strip_prefix(b"worktree ") == Some(path.as_os_str().as_bytes()) {
                ensure!(
                    rows.get(i + 1).copied() == Some(format!("HEAD {}", self.revision).as_bytes())
                        && rows.get(i + 2).copied() == Some(&b"detached"[..])
                        && rows.get(i + 3).is_some_and(|r| r.is_empty()),
                    "not the enrolled detached checkout"
                );
                return Ok(true);
            }
        }
        Ok(false)
    }
    pub fn verify(&self, path: &Path) -> Result<()> {
        ensure!(self.registered(path)?, "checkout not registered with Git");
        let gitfile = fs::symlink_metadata(path.join(".git"))?;
        ensure!(
            gitfile.is_file() && gitfile.nlink() == 1,
            "invalid checkout registration"
        );
        Ok(())
    }
    pub fn remove(&self, path: &Path) -> Result<()> {
        self.verify(path)?;
        self.git(&["remove", "--", path.to_str().context("checkout path")?])?;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn manifest_prices_synced_blocks_and_rejects_changed_file_identity() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let path = tmp.path().join("item");
        fs::write(&path, b"complete")?;
        let mut file = File::open(&path)?;
        file.sync_all()?;
        let mut initial = Entry::inspect(&file, "item".into())?;
        // Model the outstanding block reservation seen before ext4 writeback.
        initial.allocated += 4096;
        let sealed = initial.clone().freeze(&mut file)?;
        assert_eq!(sealed.allocated, file.metadata()?.blocks() * 512);
        assert_eq!(sealed.hash, sha(b"complete"));
        let other = tmp.path().join("replacement");
        fs::write(&other, b"complete")?;
        assert!(initial.freeze(&mut File::open(other)?).is_err());
        Ok(())
    }

    #[test]
    fn revocation_stops_each_unlink_and_only_final_absence_relaxes_census() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let root = File::open(tmp.path())?;
        mkdir(&root, "input")?;
        let path = tmp.path().join("input");
        fs::write(path.join("first"), b"a")?;
        fs::write(path.join("last"), b"b")?;
        let manifest = snapshot(&root, "input")?;
        let calls = std::cell::Cell::new(0);
        let present = |absent: bool| {
            ensure!(!absent, "unexpected absence");
            Ok(())
        };
        let result = remove_manifest(&root, "input", &manifest, false, present, || {
            calls.set(calls.get() + 1);
            ensure!(calls.get() == 1, "authorization withdrawn");
            Ok(())
        });
        assert_eq!(result.unwrap_err().to_string(), "authorization withdrawn");
        assert!(!path.join("last").exists());
        assert_eq!(fs::read(path.join("first"))?, b"a");
        remove_manifest(&root, "input", &manifest, true, present, || Ok(()))?;
        assert!(!path.exists());
        remove_manifest(
            &root,
            "input",
            &manifest,
            true,
            |absent| {
                assert!(absent);
                Ok(())
            },
            || panic!("no members remain"),
        )?;
        Ok(())
    }

    #[test]
    fn process_paths_have_boundaries() {
        let target = Path::new("/data/scratch");
        assert!(references(b"tool\0--dir=/data/scratch/child\0", target));
        assert!(references(b"/data/scratch (deleted)", target));
        assert!(!references(b"/data/scratch-store8", target));
    }
}

pub(super) fn resume_file(parent: &File, name: &str) -> Result<File> {
    component(name)?;
    let file = if present(parent, name)? {
        let prior = read_file(parent, name)?;
        let meta = prior.metadata()?;
        ensure!(
            meta.uid() == unsafe { libc::geteuid() } && meta.mode() & 0o002 == 0,
            "staging owner or permissions changed"
        );
        // A completed read-only member needs no further writes.
        if meta.mode() & 0o200 == 0 {
            prior
        } else {
            open(parent, name, libc::O_RDWR, 0)?
        }
    } else {
        open(
            parent,
            name,
            libc::O_RDWR | libc::O_CREAT | libc::O_EXCL,
            0o600,
        )?
    };
    ensure!(file.metadata()?.nlink() == 1, "unexpected staging link");
    Ok(file)
}

const HELPER: &str = "/usr/local/libexec/generation-supervisor-census";
const MAX_REQUEST: usize = 8192;
// Keep the original UUID wire format. The second form has no artifact
// field, so a UUID-only helper must refuse it, even for a UUID-shaped lane.
#[derive(Serialize, Deserialize)]
#[serde(untagged)]
enum CensusRequest {
    Artifact(ArtifactRequest),
    Lane(LaneRequest),
    Held(HeldRequest),
    Closed(ClosedRequest),
    Agave(AgaveRequest),
    Diagnostic(DiagnosticRequest),
}

// The diagnostic workspace UUID and its nested state are both pinned.
// Never accept a user-selected relative path or a caller-supplied inode list.
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct DiagnosticRequest {
    canonical_root: PathBuf,
    diagnostic_agave_v1: Uuid,
    directory: Identity,
    state: Identity,
    archive_name: String,
    bootstrap_slot: u64,
}

// A separate wire shape keeps ordinary artifact scans link-free. The
// privileged side derives every input inode, including both ends of aliases.
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct AgaveRequest {
    canonical_root: PathBuf,
    agave_v1: Uuid,
    directory: Identity,
    archive_name: String,
    bootstrap_slot: u64,
}

// A live output directory may also contain the *next* active epoch. Limit
// the census to a single previously measured member. Derive the actual
// inode using openat2 beneath the caller's own private directory.
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct ClosedRequest {
    canonical_root: PathBuf,
    closed_v1: String,
    directory: Identity,
    file: crate::replay::Identity,
}
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct HeldRequest {
    canonical_root: PathBuf,
    held_v1: Uuid,
    directory: Identity,
    missing_ok: bool,
}
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct ArtifactRequest {
    canonical_root: PathBuf,
    artifact: Uuid,
}
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct LaneRequest {
    canonical_root: PathBuf,
    lane_v1: String,
    directory: Identity,
    missing_ok: bool,
}

fn parse_request(bytes: &[u8]) -> Result<CensusRequest> {
    ensure!(bytes.len() <= MAX_REQUEST, "oversized census request");
    let request: CensusRequest = serde_json::from_slice(bytes)?;
    let root = match &request {
        CensusRequest::Artifact(r) => {
            ensure!(!r.artifact.is_nil(), "invalid artifact ID");
            &r.canonical_root
        }
        CensusRequest::Diagnostic(r) => {
            let fields: serde_json::Value = serde_json::from_slice(bytes)?;
            ensure!(
                fields["directory"].is_object()
                    && fields["state"].is_object()
                    && !r.diagnostic_agave_v1.is_nil()
                    && r.canonical_root.ends_with("diagnostics/epoch-1000")
                    && r.directory.inode != 0
                    && r.directory.mount != 0
                    && r.state.inode != 0
                    && r.directory.same_mount(&r.state)
                    && r.bootstrap_slot > 0,
                "invalid diagnostic census"
            );
            agave::validate_archive(&r.archive_name, r.bootstrap_slot)?;
            &r.canonical_root
        }
        CensusRequest::Agave(r) => {
            let fields: serde_json::Value = serde_json::from_slice(bytes)?;
            ensure!(
                fields["directory"].is_object()
                    && !r.agave_v1.is_nil()
                    && r.directory.inode != 0
                    && r.directory.mount != 0
                    && r.bootstrap_slot > 0,
                "invalid Agave census request"
            );
            agave::validate_archive(&r.archive_name, r.bootstrap_slot)?;
            &r.canonical_root
        }
        CensusRequest::Held(r) => {
            let n = r
                .canonical_root
                .file_name()
                .and_then(|v| v.to_str())
                .and_then(|s| s.strip_prefix("epoch-"))
                .context("expected epoch directory")?;
            let epoch: u64 = n.parse()?;
            ensure!(
                !r.held_v1.is_nil()
                    && r.directory.inode != 0
                    && r.directory.mount != 0
                    && (1..=1_000_000).contains(&epoch)
                    && epoch.to_string() == n,
                "invalid recovery census request"
            );
            &r.canonical_root
        }
        CensusRequest::Lane(r) => {
            check_name(&r.lane_v1)?;
            let fields: serde_json::Value = serde_json::from_slice(bytes)?;
            let normalized: PathBuf = r.canonical_root.components().collect();
            ensure!(
                fields["directory"].is_object()
                    && !r.lane_v1.contains(':')
                    && r.directory.inode != 0
                    && r.directory.mount != 0
                    && normalized.as_os_str() == r.canonical_root.as_os_str(),
                "invalid lane census request"
            );
            &r.canonical_root
        }
        CensusRequest::Closed(r) => {
            let name = &r.closed_v1;
            check_name(name)?;
            let archive = name
                .strip_prefix("epoch-")
                .and_then(|s| {
                    s.strip_suffix(".jet")
                        .or_else(|| s.strip_suffix(".jet.sha256"))
                })
                .is_some_and(|s| {
                    s.parse::<u64>()
                        .is_ok_and(|n| crate::replay::modern_epoch(n) && n.to_string() == s)
                });
            let snapshot = name
                .strip_prefix("snapshot-")
                .and_then(|s| {
                    s.strip_suffix(".tar.zst")
                        .or_else(|| s.strip_suffix(".tar.lz4"))
                })
                .and_then(|s| s.split_once('-'))
                .is_some_and(|(slot, hash)| {
                    slot.parse::<u64>()
                        .is_ok_and(|n| n > 0 && n.to_string() == slot)
                        && (32..=44).contains(&hash.len())
                        && hash.bytes().all(|b| b.is_ascii_alphanumeric())
                });
            ensure!(
                (archive || snapshot)
                    && r.directory.inode != 0
                    && r.directory.mount != 0
                    && r.file.inode != 0
                    && r.file.link_count == 1
                    && r.file.length > 0
                    && r.file.mode & libc::S_IFMT == libc::S_IFREG
                    && matches!(r.file.mode & 0o7777, 0o400 | 0o440 | 0o640),
                "invalid closed-file census request"
            );
            &r.canonical_root
        }
    };
    ensure!(
        root.parent().is_some()
            && root.is_absolute()
            && !root
                .components()
                .any(|piece| matches!(piece, std::path::Component::ParentDir))
            && !root
                .as_os_str()
                .as_bytes()
                .iter()
                .any(|b| b.is_ascii_control()),
        "invalid managed root"
    );
    Ok(request)
}

// Derive all inode identities from the invoking user's own managed tree. The
// caller cannot query arbitrary inode numbers or send any program arguments.
fn owned_ids(dir: &File, uid: u32, depth: usize, ids: &mut BTreeSet<(u64, u64)>) -> Result<()> {
    owned_children(dir, uid, depth, ids, None)
}
fn owned_children(
    dir: &File,
    uid: u32,
    depth: usize,
    ids: &mut CensusIds,
    already_scanned: Option<&str>,
) -> Result<()> {
    ensure!(depth <= 128, "tree too deep");
    for entry in fs::read_dir(format!("/proc/self/fd/{}", dir.as_raw_fd()))? {
        let entry = entry?;
        let name = entry.file_name();
        let name = name.to_str().context("invalid child")?;
        if already_scanned == Some(name) {
            continue;
        }
        component(name)?;
        let child = open(dir, name, libc::O_PATH, 0)?;
        let meta = child.metadata()?;
        ensure!(
            meta.uid() == uid && (meta.is_dir() || (meta.is_file() && meta.nlink() == 1)),
            "unowned census target"
        );
        ensure!(
            ids.len() < 2_000_000 && ids.insert((meta.dev(), meta.ino())),
            "unexpected entry"
        );
        if meta.is_dir() {
            owned_ids(&open_dir(dir, name)?, uid, depth + 1, ids)?;
        }
    }
    Ok(())
}

type CensusIds = BTreeSet<(u64, u64)>;

// Close the candidate directory before scanning /proc so that the helper
// itself cannot appear as a user of the tree.
fn census_tree(request: &CensusRequest, uid: u32) -> Result<(PathBuf, CensusIds)> {
    let (root, name, expected, missing_ok) = match request {
        CensusRequest::Artifact(r) => (&r.canonical_root, r.artifact.to_string(), None, true),
        CensusRequest::Diagnostic(r) => (
            &r.canonical_root,
            r.diagnostic_agave_v1.to_string(),
            Some(&r.directory),
            false,
        ),
        CensusRequest::Agave(r) => (
            &r.canonical_root,
            r.agave_v1.to_string(),
            Some(&r.directory),
            false,
        ),
        CensusRequest::Held(r) => (
            &r.canonical_root,
            r.held_v1.to_string(),
            Some(&r.directory),
            r.missing_ok,
        ),
        CensusRequest::Lane(r) => (
            &r.canonical_root,
            r.lane_v1.clone(),
            Some(&r.directory),
            r.missing_ok,
        ),
        CensusRequest::Closed(r) => (
            &r.canonical_root,
            r.closed_v1.clone(),
            Some(&r.directory),
            false,
        ),
    };
    ensure!(
        fs::canonicalize(root)?.as_os_str() == root.as_os_str(),
        "noncanonical census root"
    );
    let parent = fs::OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
        .open(root)?;
    let meta = parent.metadata()?;
    ensure!(
        meta.uid() == uid
            && meta.mode() & 0o7777 == 0o700
            && fs::read_link(format!("/proc/self/fd/{}", parent.as_raw_fd()))?.as_os_str()
                == root.as_os_str(),
        "invalid census ownership"
    );
    if let Some(expected) = expected {
        ensure!(identity(&parent)?.same_mount(expected), "wrong lane mount");
    }
    let mut ids = BTreeSet::new();
    if let CensusRequest::Closed(r) = request {
        let file = open(&parent, &name, libc::O_PATH, 0)?;
        let m = file.metadata()?;
        ensure!(
            identity(&parent)? == r.directory
                && m.is_file()
                && m.uid() == uid
                && m.nlink() == 1
                && crate::replay::Identity::from(&m) == r.file,
            "closed file changed"
        );
        ids.insert((m.dev(), m.ino()));
        return Ok((root.join(name), ids));
    }
    if present(&parent, &name)? {
        let dir = open_dir(&parent, &name)?;
        let m = dir.metadata()?;
        ensure!(
            m.uid() == uid && m.mode() & 0o7777 == 0o700,
            "unexpected artifact owner"
        );
        if let Some(expected) = expected {
            ensure!(&identity(&dir)? == expected, "lane directory replaced");
        }
        ids.insert((m.dev(), m.ino()));
        if let CensusRequest::Agave(r) = request {
            ids = agave::census(&dir, &r.archive_name, r.bootstrap_slot, uid)?;
        } else if let CensusRequest::Diagnostic(r) = request {
            let state = open_dir(&dir, "state")?;
            ensure!(identity(&state)? == r.state, "diagnostic state replaced");
            ids.extend(agave::census(
                &state,
                &r.archive_name,
                r.bootstrap_slot,
                uid,
            )?);
            // Include ordinary input/output members without allowing links there.
            owned_children(&dir, uid, 0, &mut ids, Some("state"))?;
        } else if matches!(request, CensusRequest::Held(_)) {
            // Derive inodes inside the caller's private UUID directory. Never
            // accept inode lists, follow links, open data, or descend a tree.
            let members = recovery_tree(&dir, uid)?;
            for item in &members.0[1..] {
                let (index, leaf) = item
                    .path
                    .split_once('-')
                    .context("unrecognized recovery file")?;
                let epoch = root
                    .file_name()
                    .and_then(|v| v.to_str())
                    .and_then(|v| v.strip_prefix("epoch-"))
                    .context("missing epoch")?
                    .parse()?;
                ensure!(
                    index.len() >= 6
                        && index.bytes().all(|c| c.is_ascii_digit())
                        && [
                            super::held_jets::Scope::Jets,
                            super::held_jets::Scope::Inputs
                        ]
                        .into_iter()
                        .any(|s| s.kind(leaf, epoch).is_some()),
                    "unrecognized recovery member"
                );
                ensure!(
                    ids.insert((item.id.dev, item.id.inode)),
                    "duplicate recovery member"
                );
            }
        } else {
            owned_ids(&dir, uid, 0, &mut ids)?;
        }
    } else {
        // Only a final absence check may reach this branch for a lane.
        // Never feed user-supplied inode numbers to the privileged scan.
        ensure!(missing_ok, "lane directory missing");
    }
    Ok((root.join(name), ids))
}

/// Only called by the fixed-path census binary. No mutating operations or
/// output data. The request names a single child of the caller's private root.
#[doc(hidden)]
pub fn privileged_census(input: impl Read) -> Result<()> {
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "privileged census unavailable"
    );
    let uid: u32 = std::env::var("SUDO_UID")?.parse()?;
    ensure!(uid != 0, "expected non-root caller");
    let mut bytes = vec![];
    input.take(MAX_REQUEST as u64 + 1).read_to_end(&mut bytes)?;
    let request = parse_request(&bytes)?;
    let (target, ids) = census_tree(&request, uid)?;
    scan_host(&target, &ids)
}

pub(crate) fn check_processes(target: &Path, manifest: &Manifest) -> Result<()> {
    if unsafe { libc::geteuid() } == 0 {
        let ids = manifest.0.iter().map(|e| (e.id.dev, e.id.inode)).collect();
        return scan_host(target, &ids);
    }
    let request = ArtifactRequest {
        canonical_root: target.parent().context("no storage root")?.to_path_buf(),
        artifact: Uuid::parse_str(
            target
                .file_name()
                .and_then(|s| s.to_str())
                .context("no artifact ID")?,
        )?,
    };
    checked_helper(&serde_json::to_vec(&CensusRequest::Artifact(request))?)
}

pub(super) fn check_agave_processes(
    target: &Path,
    manifest: &Manifest,
    archive_name: &str,
    bootstrap_slot: u64,
) -> Result<()> {
    if unsafe { libc::geteuid() } == 0 {
        return check_processes(target, manifest);
    }
    let body = CensusRequest::Agave(AgaveRequest {
        canonical_root: target.parent().context("no cache parent")?.to_owned(),
        agave_v1: Uuid::parse_str(
            target
                .file_name()
                .and_then(|v| v.to_str())
                .context("no cache ID")?,
        )?,
        directory: manifest
            .0
            .first()
            .context("empty cache census")?
            .identity()
            .clone(),
        archive_name: archive_name.into(),
        bootstrap_slot,
    });
    checked_helper(&serde_json::to_vec(&body)?)
}

pub(super) fn check_held_processes(
    target: &Path,
    manifest: &Manifest,
    missing_ok: bool,
) -> Result<()> {
    let head = manifest.0.first().context("missing recovery manifest")?;
    let body = serde_json::to_vec(&CensusRequest::Held(HeldRequest {
        canonical_root: target.parent().context("no epoch directory")?.to_owned(),
        held_v1: Uuid::parse_str(
            target
                .file_name()
                .and_then(|v| v.to_str())
                .context("no recovery ID")?,
        )?,
        directory: head.identity().clone(),
        missing_ok,
    }))?;
    if unsafe { libc::geteuid() } == 0 {
        let (path, mut ids) = census_tree(&parse_request(&body)?, 0)?;
        ids.extend(manifest.0.iter().map(|e| (e.id.dev, e.id.inode)));
        return scan_host(&path, &ids);
    }
    checked_helper(&body)
}

pub(crate) fn check_closed_processes(
    target: &Path,
    expected: &crate::replay::Identity,
) -> Result<()> {
    let root = target.parent().context("missing closed file root")?;
    let name = target
        .file_name()
        .and_then(|s| s.to_str())
        .context("missing closed file name")?;
    ensure!(
        root.join(name).as_os_str() == target.as_os_str(),
        "inexact closed file path"
    );
    let body = serde_json::to_vec(&CensusRequest::Closed(ClosedRequest {
        canonical_root: root.into(),
        closed_v1: name.into(),
        directory: identity(&private_root(root)?)?,
        file: expected.clone(),
    }))?;
    if unsafe { libc::geteuid() } == 0 {
        let (path, ids) = census_tree(&parse_request(&body)?, 0)?;
        return scan_host(&path, &ids);
    }
    checked_helper(&body)
}

pub(crate) fn check_lane_processes(
    target: &Path,
    manifest: &Manifest,
    missing_ok: bool,
) -> Result<()> {
    let uid = unsafe { libc::geteuid() };
    let head = manifest.0.first().context("missing lane manifest")?;
    ensure!(
        head.path.is_empty() && head.directory && head.uid == uid && head.mode == 0o700,
        "invalid lane manifest root"
    );
    let root = target.parent().context("no lane parent")?;
    let name = target
        .file_name()
        .and_then(|s| s.to_str())
        .context("no lane name")?;
    ensure!(
        root.join(name).as_os_str() == target.as_os_str(),
        "inexact lane path"
    );
    let body = serde_json::to_vec(&CensusRequest::Lane(LaneRequest {
        canonical_root: root.to_path_buf(),
        lane_v1: name.to_owned(),
        directory: head.identity().clone(),
        missing_ok,
    }))?;
    if uid == 0 {
        let (path, mut ids) = census_tree(&parse_request(&body)?, uid)?;
        ids.extend(manifest.0.iter().map(|e| (e.id.dev, e.id.inode)));
        return scan_host(&path, &ids);
    }
    checked_helper(&body)
}

fn helper_installation(path: &Path) -> Result<()> {
    let meta = fs::symlink_metadata(path)
        .context("install the protected generation-supervisor-census helper")?;
    ensure!(
        fs::canonicalize(path)? == path
            && meta.is_file()
            && meta.nlink() == 1
            && meta.uid() == 0
            && meta.gid() == 0
            && meta.mode() & 0o7777 == 0o555,
        "invalid census helper installation"
    );
    for ancestor in path.ancestors().skip(1) {
        let m = fs::symlink_metadata(ancestor)?;
        ensure!(
            m.is_dir() && m.uid() == 0 && m.mode() & 0o022 == 0,
            "writable helper ancestor"
        );
    }
    Ok(())
}

fn census_warning(uid: u32, path: &Path) -> Option<String> {
    if uid == 0 {
        return None;
    }
    let error = helper_installation(path).err()?;
    Some(format!(
        "WARNING · Local cleanup requires {HELPER} ({error:#}). See Process census in README-storage.md."
    ))
}

/// Report installation errors early. Never run sudo or probe process ownership
/// during setup. The collector still checks the helper on every request.
pub fn report_census_installation() {
    if let Some(message) = census_warning(unsafe { libc::geteuid() }, Path::new(HELPER)) {
        eprintln!("{message}");
    }
}

fn checked_helper(body: &[u8]) -> Result<()> {
    use std::{io::Write, process::Stdio};
    parse_request(body)?;
    helper_installation(Path::new(HELPER))?;
    let mut child = Command::new("/usr/bin/sudo")
        .args(["-n", HELPER])
        .env_clear()
        .env("PATH", "/usr/bin:/bin")
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()?;
    let sent = child
        .stdin
        .take()
        .context("missing helper input")?
        .write_all(body);
    let output = child.wait_with_output()?;
    sent?;
    ensure!(
        output.status.success() && output.stdout == b"unreferenced-v1\n",
        "process census refused or unavailable"
    );
    Ok(())
}

#[cfg(test)]
mod privilege_tests {
    use super::*;
    use serde_json::json;
    use std::os::unix::fs::{PermissionsExt, symlink};

    #[test]
    fn missing_or_substituted_checker_warns_before_cleanup() -> Result<()> {
        let temp = tempfile::tempdir()?;
        let path = temp.path().join("generation-supervisor-census");
        let warning = census_warning(1000, &path).unwrap();
        assert!(warning.contains(HELPER) && warning.contains("Local cleanup"));
        assert!(!path.exists());
        assert!(census_warning(0, &path).is_none());
        let staged = temp.path().join("versioned");
        fs::write(&staged, b"staged")?;
        assert!(census_warning(1000, &staged).is_some());
        fs::set_permissions(&staged, fs::Permissions::from_mode(0o555))?;
        symlink(&staged, &path)?;
        assert!(
            census_warning(1000, &path)
                .unwrap()
                .contains("invalid census")
        );
        assert!(helper_installation(&path).is_err());
        assert_eq!(fs::read(&staged)?, b"staged");
        Ok(())
    }

    #[test]
    fn agave_census_is_separate_read_only_and_directory_bound() -> Result<()> {
        let temp = tempfile::tempdir()?;
        let root = temp.path().join("private");
        crate::state::private(&root)?;
        let id = Uuid::new_v4();
        let path = root.join(id.to_string());
        crate::state::private(&path)?;
        let dir = private_root(&path)?;
        let run = path.join("scratch/accounts-run");
        let farm = run.join("snapshot/42");
        fs::create_dir_all(&farm)?;
        let source = run.join("41.1");
        fs::write(&source, b"fixture")?;
        fs::hard_link(&source, farm.join("41.1"))?;
        let uid = unsafe { libc::geteuid() };
        let check =
            |v: &serde_json::Value| census_tree(&parse_request(&serde_json::to_vec(v)?)?, uid);
        let original = json!({"canonical_root":root,"artifact":id});
        assert!(check(&original).is_err());
        let msg = json!({"canonical_root":root,"agave_v1":id,"directory":identity(&dir)?,
            "archive_name":"snapshot-42-11111111111111111111111111111111.tar.zst","bootstrap_slot":42});
        let (target, ids) = check(&msg)?;
        assert_eq!(target, path);
        let meta = source.metadata()?;
        assert_eq!(meta.nlink(), 2);
        assert!(ids.contains(&(meta.dev(), meta.ino())));
        assert_eq!(ids.len(), 6);
        for (field, value) in [
            ("agave_v1", json!(Uuid::nil())),
            ("agave_v1", json!(Uuid::new_v4())),
            ("artifact", json!(id)),
            ("missing_ok", json!(true)),
            ("bootstrap_slot", json!(43)),
            ("archive_name", json!("../unsafe")),
            ("directory", json!(identity(&private_root(&root)?)?)),
        ] {
            let mut bad = msg.clone();
            bad[field] = value;
            assert!(check(&bad).is_err(), "{field}");
        }
        fs::hard_link(source, temp.path().join("foreign"))?;
        assert!(check(&msg).is_err());
        Ok(())
    }

    #[test]
    fn closed_census_derives_only_the_bound_file_in_a_private_parent() -> Result<()> {
        let temp = tempfile::tempdir()?;
        let root = temp.path().join("capture");
        crate::state::private(&root)?;
        let uid = unsafe { libc::geteuid() };
        let original = root.join("epoch-1000.jet");
        fs::write(&original, b"bound")?;
        fs::set_permissions(&original, fs::Permissions::from_mode(0o440))?;
        let meta = original.metadata()?;
        fs::write(root.join("epoch-1002.jet.partial"), b"active")?;
        let mut msg = json!({"canonical_root":root,"closed_v1":"epoch-1000.jet",
            "directory":identity(&private_root(&root)?)?,"file":crate::replay::Identity::from(&meta)});
        let check =
            |msg: &serde_json::Value| census_tree(&parse_request(&serde_json::to_vec(msg)?)?, uid);
        let (target, ids) = check(&msg)?;
        assert_eq!(target, original);
        assert_eq!(ids, BTreeSet::from([(meta.dev(), meta.ino())]));
        let checksum = "epoch-1000.jet.sha256";
        let sidecar = root.join(checksum);
        fs::write(&sidecar, b"digest")?;
        fs::set_permissions(&sidecar, fs::Permissions::from_mode(0o440))?;
        let mut sidecar_msg = msg.clone();
        sidecar_msg["closed_v1"] = json!(checksum);
        sidecar_msg["file"] = json!(crate::replay::Identity::from(&sidecar.metadata()?));
        assert_eq!(check(&sidecar_msg)?.0, sidecar);
        for name in [
            "../../epoch-1000.jet",
            "epoch-999.jet",
            "epoch-1000.jet.partial",
            "epoch-1002.jet",
            "live-1000.json",
            "epoch-01000.jet",
            "snapshot-.tar.zst",
        ] {
            let mut wrong = msg.clone();
            wrong["closed_v1"] = json!(name);
            assert!(check(&wrong).is_err());
        }
        for field in ["uid", "inode", "length", "mode", "changed_nanoseconds"] {
            let mut wrong = msg.clone();
            wrong["file"][field] = json!(1111);
            assert!(check(&wrong).is_err());
        }
        let name = "snapshot-123456789-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA.tar.zst";
        fs::rename(&original, root.join(name))?;
        symlink(name, &original)?;
        assert!(check(&msg).is_err());
        msg["closed_v1"] = json!(name);
        msg["file"] = json!(crate::replay::Identity::from(&root.join(name).metadata()?));
        assert!(check(&msg).is_ok());
        Ok(())
    }

    #[test]
    fn held_census_is_flat_and_bound_to_the_epoch_and_directory() -> Result<()> {
        let temp = tempfile::tempdir()?;
        let p = temp.path().join("epoch-296");
        let id = Uuid::new_v4();
        let d = p.join(id.to_string());
        crate::state::private(&d)?;
        let dir = private_root(&d)?;
        let uid = unsafe { libc::geteuid() };
        let mut msg =
            json!({"canonical_root":p,"held_v1":id,"directory":identity(&dir)?,"missing_ok":false});
        let check =
            |msg: &serde_json::Value| census_tree(&parse_request(&serde_json::to_vec(msg)?)?, uid);
        let file = d.join("000001-epoch-296.jet");
        fs::write(&file, [7; 128])?;
        fs::set_permissions(&file, fs::Permissions::from_mode(0o400))?;
        assert_eq!(check(&msg)?.1.len(), 2);
        let mut altered = msg.clone();
        altered["directory"]["inode"] = json!(1);
        assert!(check(&altered).is_err());
        altered = msg.clone();
        altered["extra"] = json!(1);
        assert!(check(&altered).is_err());
        let foreign = d.join("000002-epoch-295.jet");
        fs::hard_link(&file, &foreign)?;
        assert!(check(&msg).is_err());
        fs::remove_file(&foreign)?;
        fs::rename(&file, &foreign)?;
        assert!(check(&msg).is_err());
        fs::remove_file(&foreign)?;
        fs::create_dir(&foreign)?;
        assert!(check(&msg).is_err());
        fs::remove_dir(&foreign)?;
        fs::remove_dir(&d)?;
        assert!(check(&msg).is_err());
        msg["missing_ok"] = json!(true);
        assert!(check(&msg)?.1.is_empty());
        Ok(())
    }

    #[test]
    fn lane_census_has_a_distinct_closed_wire_format() -> Result<()> {
        let name = Uuid::new_v4();
        let legacy = json!({"canonical_root":"/tmp/fixture","artifact":name});
        let old = parse_request(&serde_json::to_vec(&legacy)?)?;
        assert!(matches!(old, CensusRequest::Artifact(_)));
        assert_eq!(serde_json::to_value(&old)?, legacy);
        let lane = json!({
            "canonical_root":"/tmp/fixture", "lane_v1":name,
            "directory":{"dev":17,"inode":33,"mount":25}, "missing_ok":false
        });
        let bytes = serde_json::to_vec(&lane)?;
        let new = parse_request(&bytes)?;
        assert!(matches!(new, CensusRequest::Lane(_)));
        assert_eq!(serde_json::to_value(&new)?, lane);
        assert!(serde_json::from_slice::<ArtifactRequest>(&bytes).is_err());
        assert!(parse_request(br#"["/tmp/fixture","lane",[17,33,25],false]"#).is_err());
        for field in ["canonical_root", "lane_v1", "directory", "missing_ok"] {
            let mut incomplete = lane.clone();
            incomplete.as_object_mut().unwrap().remove(field);
            assert!(parse_request(&serde_json::to_vec(&incomplete)?).is_err());
        }
        for (field, bad) in [
            ("artifact", json!(name)),
            ("extra", json!("unexpected")),
            ("canonical_root", json!("/tmp//fixture")),
            ("canonical_root", json!("/tmp/./fixture")),
            ("canonical_root", json!("/tmp/../fixture")),
            ("canonical_root", json!("relative")),
            ("lane_v1", json!("")),
            ("lane_v1", json!(".")),
            ("lane_v1", json!("..")),
            ("lane_v1", json!(".hidden")),
            ("lane_v1", json!("epoch:253")),
            ("lane_v1", json!("lane/child")),
            ("lane_v1", json!("lane\n")),
            ("lane_v1", json!("a".repeat(161))),
            ("directory", json!({"dev":17,"mount":25})),
            ("directory", json!([17, 33, 25])),
            ("directory", json!({"dev":17,"inode":0,"mount":25})),
            ("directory", json!({"dev":17,"inode":33,"mount":0})),
            (
                "directory",
                json!({"dev":17,"inode":33,"mount":25,"extra":1}),
            ),
            ("missing_ok", json!(1)),
        ] {
            let mut malformed = lane.clone();
            malformed[field] = bad;
            assert!(
                parse_request(&serde_json::to_vec(&malformed)?).is_err(),
                "{field}"
            );
        }
        Ok(())
    }

    #[test]
    fn lane_census_requires_exact_owned_directory_or_explicit_final_absence() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let path = tmp.path();
        fs::set_permissions(path, fs::Permissions::from_mode(0o700))?;
        let root = private_root(path)?;
        let name = "epoch-253.replay_1";
        let lane = mkdir(&root, name)?;
        fs::write(path.join(name).join("input"), b"data")?;
        let expected = identity(&lane)?;
        let uid = lane.metadata()?.uid();
        let request = |missing_ok, id: &Identity| {
            parse_request(&serde_json::to_vec(&json!({
                "canonical_root":path, "lane_v1":name,
                "directory":id, "missing_ok":missing_ok
            }))?)
        };
        let normal = request(false, &expected)?;
        let final_check = request(true, &expected)?;
        let (target, ids) = census_tree(&normal, uid)?;
        assert_eq!(target, path.join(name));
        assert_eq!(ids.len(), 2);
        assert!(ids.contains(&(expected.dev, expected.inode)));
        assert!(census_tree(&normal, uid ^ 1).is_err());
        for key in ["dev", "inode", "mount"] {
            let mut changed = serde_json::to_value(&expected)?;
            changed[key] = json!(changed[key].as_u64().unwrap() + 1);
            let changed = serde_json::from_value(changed)?;
            assert!(census_tree(&request(true, &changed)?, uid).is_err());
        }
        for dir in [path, target.as_path()] {
            fs::set_permissions(dir, fs::Permissions::from_mode(0o750))?;
            assert!(census_tree(&normal, uid).is_err());
            fs::set_permissions(dir, fs::Permissions::from_mode(0o700))?;
        }
        fs::rename(&target, path.join("parked"))?;
        assert!(census_tree(&normal, uid).is_err());
        assert!(census_tree(&final_check, uid)?.1.is_empty());
        symlink(path.join("parked"), &target)?;
        assert!(census_tree(&final_check, uid).is_err());
        fs::remove_file(&target)?;
        mkdir(&root, name)?;
        assert!(census_tree(&final_check, uid).is_err());
        Ok(())
    }

    #[test]
    fn install_between_keeps_identity_and_refuses_replacement() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        fs::set_permissions(tmp.path(), fs::Permissions::from_mode(0o700))?;
        let root = private_root(tmp.path())?;
        let from = mkdir(&root, "from")?;
        let to = mkdir(&root, "to")?;
        let staged = mkdir(&from, "staged")?;
        let prior = mkdir(&to, "occupied")?;
        let manifest = snapshot(&from, "staged")?;
        let expected = manifest.0[0].identity();
        assert_eq!(&identity(&staged)?, expected);
        assert!(expected.same_mount(&identity(&to)?));
        assert!(install_between(&from, "../from/staged", &to, "lane").is_err());
        assert!(install_between(&from, "staged", &to, "occupied").is_err());
        assert_eq!(identity(&open_dir(&to, "occupied")?)?, identity(&prior)?);
        install_between(&from, "staged", &to, "lane")?;
        assert_eq!(&identity(&open_dir(&to, "lane")?)?, expected);
        assert!(!present(&from, "staged")?);
        Ok(())
    }

    #[test]
    fn missing_fs_links_require_an_exited_single_thread_group() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let p = tmp.path().join("42");
        fs::create_dir_all(p.join("task/42"))?;
        let stat = |state: &str, threads: u32| {
            format!("42 (a ) name) {state} {}{threads} 0 123", "0 ".repeat(16))
        };
        for (status, n) in [("Z", 2), ("S", 1), ("R", 1), ("D", 1)] {
            fs::write(p.join("stat"), stat(status, n))?;
            assert!(!no_live_threads(&p)?);
        }
        assert!(!lone_zombie(b"42 (bad) Z 1"));
        fs::write(p.join("stat"), stat("Z", 1))?;
        assert!(no_live_threads(&p)?);
        fs::create_dir(p.join("task/43"))?;
        assert!(!no_live_threads(&p)?);
        Ok(())
    }
    #[test]
    fn census_rejects_arbitrary_traversal_and_payloads() -> Result<()> {
        let mut seed =
            serde_json::json!({"canonical_root":"/tmp/fixture","artifact":Uuid::new_v4()});
        assert!(parse_request(&serde_json::to_vec(&seed)?).is_ok());
        seed["cmd"] = serde_json::json!("any");
        assert!(parse_request(&serde_json::to_vec(&seed)?).is_err());
        seed.as_object_mut().unwrap().remove("cmd");
        for path in ["/", ".", "../../tmp", "/tmp/\npath", "/tmp/../root"] {
            seed["canonical_root"] = serde_json::json!(path);
            assert!(
                parse_request(&serde_json::to_vec(&seed)?).is_err(),
                "{path}"
            );
        }
        assert!(parse_request(&vec![b' '; MAX_REQUEST + 1]).is_err());
        Ok(())
    }
}
