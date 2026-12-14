//! Linux managed trees. Use only the opened root and no-crossing descriptor lookups.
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

pub(super) const PART: usize = 32 * 1024 * 1024;

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub(super) struct Identity {
    dev: u64,
    inode: u64,
    mount: u64,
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
pub(super) fn private_root(root: &Path) -> Result<File> {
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
pub(super) fn open_dir(dir: &File, path: &str) -> Result<File> {
    open(dir, path, libc::O_RDONLY | libc::O_DIRECTORY, 0)
}
pub(super) fn read_file(dir: &File, path: &str) -> Result<File> {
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
    let a = component(from)?;
    let b = component(to)?;
    let fd = dir.as_raw_fd();
    if unsafe { libc::renameat2(fd, a.as_ptr(), fd, b.as_ptr(), libc::RENAME_NOREPLACE) } != 0 {
        return Err(io::Error::last_os_error().into());
    }
    dir.sync_all()?;
    Ok(())
}
pub(super) fn present(dir: &File, name: &str) -> Result<bool> {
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
pub(super) struct Entry {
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
    fn same_metadata(&self, other: &Self, partial: bool) -> bool {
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
        if !self.directory {
            let mut h = Sha256::new();
            let mut left = self.size;
            let mut buf = vec![0; (left.min(PART as u64)) as usize];
            while left > 0 {
                let size = left.min(PART as u64) as usize;
                file.read_exact(&mut buf[..size])?;
                h.update(&buf[..size]);
                self.parts.push(sha(&buf[..size]));
                left -= size as u64;
            }
            self.hash = hex::encode(h.finalize());
        }
        file.sync_all()?;
        ensure!(
            self.same_metadata(&Self::inspect(file, self.path.clone())?, false),
            "file changed during scan"
        );
        Ok(self)
    }
}

#[derive(Default, Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub(super) struct Manifest(pub Vec<Entry>);
impl Manifest {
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
fn walk(dir: &File, base: &str, items: &mut Vec<Entry>) -> Result<()> {
    let list = fs::read_dir(format!("/proc/self/fd/{}", dir.as_raw_fd()))?;
    let mut names = Vec::new();
    for item in list {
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
        let mut file = if entry.directory {
            open_dir(dir, &name)?
        } else {
            read_file(dir, &name)?
        };
        let idx = items.len();
        let directory = entry.directory;
        items.push(entry);
        if directory {
            walk(&file, &path, items)?;
        }
        items[idx] = items[idx].clone().freeze(&mut file)?;
    }
    Ok(())
}
pub(super) fn snapshot(root: &File, name: &str) -> Result<Manifest> {
    let mut dir = open_dir(root, name)?;
    let mut items = vec![Entry::inspect(&dir, String::new())?];
    ensure!(
        items[0].mode == 0o700,
        "artifact directory must remain private"
    );
    walk(&dir, "", &mut items)?;
    items[0] = items[0].clone().freeze(&mut dir)?;
    Ok(Manifest(items))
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
pub(super) fn remove_manifest(
    root: &File,
    name: &str,
    expected: &Manifest,
    partial: bool,
    check_unused: impl FnOnce() -> Result<()>,
) -> Result<()> {
    let remaining = if partial {
        if !present(root, name)? {
            return check_unused();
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
    check_unused()?;
    for item in expected.0[..remaining].iter().rev() {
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
        let component = component(leaf)?;
        let flags = if item.directory {
            libc::AT_REMOVEDIR
        } else {
            0
        };
        if unsafe { libc::unlinkat(parent.as_raw_fd(), component.as_ptr(), flags) } != 0 {
            return Err(io::Error::last_os_error().into());
        }
        parent.sync_all()?;
    }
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
    pub fn add(&self, path: &Path) -> Result<()> {
        self.git(&[
            "add",
            "--detach",
            "--",
            path.to_str().context("checkout path")?,
            &self.revision,
        ])?;
        let tree = fs::OpenOptions::new()
            .read(true)
            .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
            .open(path)?;
        tree.set_permissions(
            <fs::Permissions as std::os::unix::fs::PermissionsExt>::from_mode(0o700),
        )?;
        tree.sync_all()?;
        Ok(())
    }
    pub fn registered(&self, path: &Path) -> Result<bool> {
        let list = self.git(&["list", "--porcelain", "-z"])?;
        let rows = list.split(|b| *b == 0).collect::<Vec<_>>();
        for (i, row) in rows.iter().enumerate() {
            if row.strip_prefix(b"worktree ") == Some(path.as_os_str().as_bytes()) {
                ensure!(
                    rows.get(i + 1).copied() == Some(format!("HEAD {}", self.revision).as_bytes())
                        && rows.get(i + 2).copied() == Some(&b"detached"[..]),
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
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct CensusRequest {
    canonical_root: PathBuf,
    artifact: Uuid,
}

fn parse_request(bytes: &[u8]) -> Result<CensusRequest> {
    ensure!(bytes.len() <= MAX_REQUEST, "oversized census request");
    let request: CensusRequest = serde_json::from_slice(bytes)?;
    let root = &request.canonical_root;
    ensure!(
        !request.artifact.is_nil()
            && root.parent().is_some()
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
    ensure!(depth <= 128, "tree too deep");
    for entry in fs::read_dir(format!("/proc/self/fd/{}", dir.as_raw_fd()))? {
        let entry = entry?;
        let name = entry.file_name();
        let name = name.to_str().context("invalid child")?;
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

/// Only called by the fixed-path census binary. No mutating operations or
/// output data. It accepts the sudo caller's private root plus a UUID.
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
    let root = &request.canonical_root;
    ensure!(fs::canonicalize(root)? == *root, "noncanonical census root");
    let parent = fs::OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
        .open(root)?;
    let meta = parent.metadata()?;
    ensure!(
        meta.uid() == uid && meta.mode() & 0o7777 == 0o700,
        "invalid census ownership"
    );
    let name = request.artifact.to_string();
    let mut ids = BTreeSet::new();
    if present(&parent, &name)? {
        let dir = open_dir(&parent, &name)?;
        let m = dir.metadata()?;
        ensure!(
            m.uid() == uid && m.mode() & 0o7777 == 0o700,
            "unexpected artifact owner"
        );
        ids.insert((m.dev(), m.ino()));
        owned_ids(&dir, uid, 0, &mut ids)?;
    }
    scan_host(&root.join(name), &ids)
}

pub(super) fn check_processes(target: &Path, manifest: &Manifest) -> Result<()> {
    use std::{io::Write, process::Stdio};
    if unsafe { libc::geteuid() } == 0 {
        let ids = manifest.0.iter().map(|e| (e.id.dev, e.id.inode)).collect();
        return scan_host(target, &ids);
    }
    let path = Path::new(HELPER);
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
    let request = CensusRequest {
        canonical_root: target.parent().context("no storage root")?.to_path_buf(),
        artifact: Uuid::parse_str(
            target
                .file_name()
                .and_then(|s| s.to_str())
                .context("no artifact ID")?,
        )?,
    };
    let body = serde_json::to_vec(&request)?;
    parse_request(&body)?;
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
        .write_all(&body);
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
