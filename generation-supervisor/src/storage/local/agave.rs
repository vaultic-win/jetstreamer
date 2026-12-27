//! Agave's archive loader builds a temporary hardlink farm. After a successful,
//! drained singleton, reduce only the redundant names so normal cache closure
//! can still require a link-free tree. Inventory alone never authorizes
//! disposal. A separate diagnostic protocol governs pre-landing scratch.
mod diagnostic;
pub(in crate::storage) mod reviewed;
use super::*;
pub(crate) use diagnostic::{AccountSweep, DiagnosticCache};

const ACCOUNTS: &str = "scratch/accounts-run";

struct Layout {
    farm: String,
    extract: String,
    snapshots: String,
    bank: String,
    pointer: String,
}

impl Layout {
    fn new(archive_name: &str, slot: u64) -> Result<Self> {
        let hash = archive_name
            .strip_suffix(".tar.zst")
            .or_else(|| archive_name.strip_suffix(".tar.lz4"))
            .and_then(|s| s.strip_prefix(&format!("snapshot-{slot}-")))
            .context("wrong Agave bootstrap name")?;
        ensure!(
            (32..=44).contains(&hash.len())
                && bs58::decode(hash).onto(&mut [0u8; 32][..]).ok() == Some(32),
            "invalid Agave bootstrap hash"
        );
        let farm = format!("{ACCOUNTS}/snapshot/{slot}");
        let extract = format!("scratch/.snapshot-extract-{archive_name}");
        let snapshots = format!("{extract}/snapshots");
        let bank = format!("{snapshots}/{slot}");
        let pointer = format!("{bank}/accounts_hardlinks/account_path_0");
        Ok(Self {
            farm,
            extract,
            snapshots,
            bank,
            pointer,
        })
    }

    // O_PATH | O_NOFOLLOW with an empty readlinkat path reads the captured
    // symlink itself. Resolve the expected directory independently beneath
    // the cache, and compare raw bytes (including redundant separators).
    fn check_pointer(&self, cache: &File, link: &File) -> Result<()> {
        let target = open_dir(cache, &self.farm)?;
        let path = fs::read_link(format!("/proc/self/fd/{}", target.as_raw_fd()))?;
        let expected = path.as_os_str().as_bytes();
        let mut bytes = vec![0u8; expected.len() + 1];
        // SAFETY: link is live and the output buffer has the given length.
        let n = unsafe {
            libc::readlinkat(
                link.as_raw_fd(),
                c"".as_ptr(),
                bytes.as_mut_ptr().cast(),
                bytes.len(),
            )
        };
        if n < 0 {
            return Err(io::Error::last_os_error().into());
        }
        ensure!(
            path.is_absolute() && &bytes[..n as usize] == expected,
            "wrong Agave snapshot symlink target"
        );
        Ok(())
    }

    // The lowest rank survives. The loader's link_or_copy may have made
    // the snapshot file a separate inode from the pristine appendvec.
    fn role<'a>(&self, path: &'a str, version_dir: &str) -> Result<(&'a str, usize)> {
        let (dir, leaf) = path.rsplit_once('/').context("unexpected Agave link")?;
        if matches!(leaf, "version" | "status_cache") {
            let source = if leaf == "version" {
                version_dir
            } else {
                &self.snapshots
            };
            ensure!(
                dir == source || dir == self.bank,
                "wrong snapshot metadata path"
            );
            return Ok((leaf, usize::from(dir == self.bank)));
        }
        let decimal = |s: &str| s.parse::<u64>().is_ok_and(|n| n.to_string() == s);
        ensure!(
            leaf.split_once('.')
                .is_some_and(|(slot, id)| decimal(slot) && decimal(id)),
            "unexpected hardlink in Agave cache"
        );
        let rank = if dir == ACCOUNTS {
            0
        } else if dir == self.farm {
            1
        } else if dir == "scratch/accounts-run/run" {
            2
        } else {
            bail!("unexpected appendvec location")
        };
        Ok((leaf, rank))
    }
}

// Stable traversal permits a second, streaming comparison after dropping
// every descriptor in the cache for the host process census.
fn walk(
    dir: &File,
    path: String,
    visit: &mut impl FnMut(&File, String, &fs::Metadata) -> Result<()>,
) -> Result<()> {
    let before = dir.metadata()?;
    if !before.is_dir() {
        return visit(dir, path, &before);
    }
    let prefix = if path.is_empty() {
        String::new()
    } else {
        format!("{path}/")
    };
    visit(dir, path, &before)?;
    let mut names = Vec::new();
    for entry in fs::read_dir(format!("/proc/self/fd/{}", dir.as_raw_fd()))? {
        let name = entry?
            .file_name()
            .into_string()
            .map_err(|_| anyhow::anyhow!("non-UTF8 Agave path"))?;
        ensure!(!name.chars().any(char::is_control), "invalid Agave path");
        names.push(name);
    }
    names.sort_unstable();
    for name in names {
        let child = format!("{prefix}{name}");
        ensure!(
            child.len() < 4096 && child.matches('/').count() < 128,
            "tree too deep"
        );
        walk(&open(dir, &name, libc::O_PATH, 0)?, child, visit)?;
    }
    let after = dir.metadata()?;
    ensure!(
        (before.ctime(), before.ctime_nsec()) == (after.ctime(), after.ctime_nsec()),
        "Agave directory changed during scan"
    );
    Ok(())
}

struct Inventory {
    manifest: Manifest,
    links: Vec<u64>,
    dirs: BTreeMap<String, usize>,
    pointer: Option<usize>,
    // (surviving file, redundant name), ordered by inode.
    redundant: Vec<(usize, usize)>,
}

impl Inventory {
    fn inspect(cache: &File, uid: u32, layout: &Layout) -> Result<Self> {
        let mut tree = Self {
            manifest: Manifest::default(),
            links: Vec::new(),
            dirs: BTreeMap::new(),
            pointer: None,
            redundant: Vec::new(),
        };
        let mut files = Vec::new();
        let version = format!("{}/version", layout.extract);
        let mut version_dir = &layout.snapshots;
        walk(cache, String::new(), &mut |fd, path, m| {
            let i = tree.manifest.0.len();
            ensure!(
                i < 2_000_000 && m.uid() == uid,
                "untrusted Agave cache member"
            );
            if path.is_empty() {
                ensure!(
                    m.is_dir() && m.mode() & 0o7777 == 0o700,
                    "expected private Agave cache"
                );
            }
            if path == layout.pointer {
                ensure!(
                    m.is_symlink() && m.nlink() == 1,
                    "invalid Agave snapshot symlink"
                );
                layout.check_pointer(cache, fd)?;
                tree.pointer = Some(i);
            } else {
                ensure!(m.mode() & 0o7002 == 0, "untrusted Agave cache permissions");
                if m.is_dir() {
                    tree.dirs.insert(path.clone(), i);
                } else {
                    ensure!(
                        m.is_file() && (1..=3).contains(&m.nlink()),
                        "unexpected Agave cache member"
                    );
                    if path == version {
                        version_dir = &layout.extract;
                    }
                    files.push(i);
                }
            }
            tree.links.push(m.nlink());
            tree.manifest.0.push(Entry::from_metadata(fd, path, m)?);
            Ok(())
        })?;

        let entries = &tree.manifest.0;
        // All lookups are NO_XDEV. Sort indices, never groups of cloned paths.
        files.sort_unstable_by_key(|&i| entries[i].id.inode);
        for group in files.chunk_by(|&a, &b| entries[a].id == entries[b].id) {
            let first = &entries[group[0]];
            ensure!(
                group.iter().all(|&i| tree.links[i] == group.len() as u64),
                "unaccounted Agave hardlink"
            );
            if group.len() == 1 {
                continue;
            }
            let (name, _) = layout.role(&first.path, version_dir)?;
            let mut roles = [None; 3];
            for &i in group {
                let item = &entries[i];
                let (leaf, rank) = layout.role(&item.path, version_dir)?;
                ensure!(
                    leaf == name
                        && roles[rank].replace(i).is_none()
                        && item.changed == first.changed
                        && item.modified == first.modified
                        && item.size == first.size
                        && item.mode == first.mode
                        && item.gid == first.gid,
                    "inconsistent Agave hardlink group"
                );
            }
            let mut aliases = roles.into_iter().flatten();
            let keep = aliases.next().context("empty Agave alias set")?;
            for alias in aliases.rev() {
                tree.redundant.push((keep, alias));
            }
        }
        Ok(tree)
    }
}

/// The privileged helper derives its own inode set with the identical
/// shape checks. It never accepts an inode list from the requester.
pub(super) fn census(dir: &File, archive_name: &str, slot: u64, uid: u32) -> Result<CensusIds> {
    let layout = Layout::new(archive_name, slot)?;
    let tree = Inventory::inspect(dir, uid, &layout)?;
    Ok(tree
        .manifest
        .0
        .iter()
        .map(|e| (e.id.dev, e.id.inode))
        .collect())
}

pub(super) fn validate_archive(archive_name: &str, slot: u64) -> Result<()> {
    Layout::new(archive_name, slot).map(|_| ())
}

impl Inventory {
    // openat2 forbids changing mounts at any component. Recheck all other
    // identity fields without reopening /proc/fdinfo for every alias.
    fn check(&self, i: usize, m: &fs::Metadata) -> Result<()> {
        let item = &self.manifest.0[i];
        ensure!(
            item.id.dev == m.dev()
                && item.id.inode == m.ino()
                && item.directory == m.is_dir()
                && (m.is_dir()
                    || if self.pointer == Some(i) {
                        m.is_symlink()
                    } else {
                        m.is_file()
                    })
                && self.links[i] == m.nlink()
                && item.mode == m.mode() & 0o7777
                && item.uid == m.uid()
                && item.gid == m.gid()
                && (item.directory || item.size == m.len())
                && item.allocated == m.blocks() * 512
                && item.modified == (m.mtime(), m.mtime_nsec())
                && item.changed == (m.ctime(), m.ctime_nsec()),
            "Agave cache identity changed"
        );
        Ok(())
    }

    fn revalidate(&self, cache: &File, layout: &Layout) -> Result<()> {
        let mut i = 0;
        walk(cache, String::new(), &mut |fd, path, m| {
            ensure!(
                self.manifest.0.get(i).is_some_and(|e| e.path == path),
                "changed Agave cache membership"
            );
            self.check(i, m)?;
            if self.pointer == Some(i) {
                layout.check_pointer(cache, fd)?;
            }
            i += 1;
            Ok(())
        })?;
        ensure!(i == self.manifest.0.len(), "incomplete Agave cache");
        Ok(())
    }

    fn reduce(
        &mut self,
        cache: &File,
        layout: &Layout,
        victim: usize,
        keep: Option<usize>,
        dirty: &mut BTreeMap<usize, File>,
    ) -> Result<()> {
        self.check(0, &cache.metadata()?)?;
        let (path, name) = self.manifest.0[victim]
            .path
            .rsplit_once('/')
            .context("missing alias parent")?;
        let parent = open_dir(cache, path)?;
        let dir = self.dirs[path];
        self.check(dir, &parent.metadata()?)?;
        let survivor = if let Some(k) = keep {
            let fd = open(cache, &self.manifest.0[k].path, libc::O_PATH, 0)?;
            self.check(k, &fd.metadata()?)?;
            ensure!(self.links[k] >= 2, "last Agave file link");
            Some((k, fd))
        } else {
            ensure!(self.pointer == Some(victim), "unexpected Agave symlink");
            let target = open_dir(cache, &layout.farm)?;
            let farm = *self
                .dirs
                .get(&layout.farm)
                .context("missing Agave snapshot directory")?;
            self.check(farm, &target.metadata()?)?;
            None
        };
        let leaf = component(name)?;
        let fd = open(&parent, name, libc::O_PATH, 0)?;
        // Compare with the surviving inode. Its nlink and ctime were refreshed
        // after any preceding removal in this group.
        self.check(keep.unwrap_or(victim), &fd.metadata()?)?;
        if keep.is_none() {
            layout.check_pointer(cache, &fd)?;
        }
        // SAFETY: parent and the checked leaf component outlive unlinkat.
        if unsafe { libc::unlinkat(parent.as_raw_fd(), leaf.as_ptr(), 0) } != 0 {
            return Err(io::Error::last_os_error().into());
        }
        let parent = dirty.entry(dir).or_insert(parent);
        let m = parent.metadata()?;
        let item = &mut self.manifest.0[dir];
        item.modified = (m.mtime(), m.mtime_nsec());
        item.changed = (m.ctime(), m.ctime_nsec());
        item.allocated = m.blocks() * 512;
        self.check(dir, &m)?;
        if let Some((k, survivor)) = survivor {
            let m = survivor.metadata()?;
            self.links[k] -= 1;
            self.manifest.0[k].changed = (m.ctime(), m.ctime_nsec());
            self.check(k, &m)?;
        }
        Ok(())
    }
}

/// Caller holds the storage lock and proves the successful replay and drain.
/// Every partial prefix leaves a valid set of names for a fresh inventory.
pub(crate) fn normalize(
    root: &File,
    name: &str,
    archive_name: &str,
    slot: u64,
    check_unused: impl FnMut(&Manifest) -> Result<()>,
    before_unlink: impl Fn() -> Result<()>,
) -> Result<u64> {
    component(name)?;
    normalize_at(root, name, archive_name, slot, check_unused, before_unlink)
}

fn normalize_at(
    root: &File,
    name: &str,
    archive_name: &str,
    slot: u64,
    mut check_unused: impl FnMut(&Manifest) -> Result<()>,
    before_unlink: impl Fn() -> Result<()>,
) -> Result<u64> {
    let layout = Layout::new(archive_name, slot)?;
    let mut tree = Inventory::inspect(&open_dir(root, name)?, unsafe { libc::geteuid() }, &layout)?;
    if tree.pointer.is_none() && tree.redundant.is_empty() {
        return Ok(0);
    }
    check_unused(&tree.manifest)?;
    tree.revalidate(&open_dir(root, name)?, &layout)?;
    let mut dirty = BTreeMap::new();
    let mut removed = 0;
    // Only a handful of directories ever change. Sync them in bounded batches
    // and also on an interrupted pass, avoiding one fsync per appendvec.
    let sync = |dirs: &mut BTreeMap<usize, File>| -> Result<()> {
        for dir in dirs.values() {
            dir.sync_all()?;
        }
        dirs.clear();
        Ok(())
    };
    let actions = tree.pointer.into_iter().map(|i| (i, None)).chain(
        std::mem::take(&mut tree.redundant)
            .into_iter()
            .map(|(k, i)| (i, Some(k))),
    );
    let result = (|| -> Result<()> {
        for (victim, keep) in actions {
            before_unlink()?;
            tree.reduce(&open_dir(root, name)?, &layout, victim, keep, &mut dirty)?;
            removed += 1;
            if removed % 4096 == 0 {
                sync(&mut dirty)?;
            }
        }
        Ok(())
    })();
    sync(&mut dirty)?;
    result?;
    Ok(removed)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;
    use std::os::unix::fs::{PermissionsExt, symlink};

    const ARCHIVE: &str = "snapshot-42-11111111111111111111111111111111.tar.zst";
    const FARM: &str = "scratch/accounts-run/snapshot/42";
    const ORIGINAL: &str = "scratch/accounts-run/41.3";
    const RUN: &str = "scratch/accounts-run/run/41.3";

    struct Fixture {
        _tmp: tempfile::TempDir,
        root: File,
        cache: PathBuf,
        layout: Layout,
    }

    impl Fixture {
        fn new() -> Result<Self> {
            let tmp = tempfile::tempdir()?;
            let root = File::open(tmp.path())?;
            let cache = tmp.path().canonicalize()?.join("cache");
            mkdir(&root, "cache")?;
            let layout = Layout::new(ARCHIVE, 42)?;
            fs::create_dir_all(cache.join(FARM))?;
            fs::create_dir_all(cache.join("scratch/accounts-run/run"))?;
            fs::create_dir_all(cache.join(&layout.bank).join("accounts_hardlinks"))?;
            fs::write(cache.join(ORIGINAL), b"appendvec")?;
            fs::hard_link(cache.join(ORIGINAL), cache.join(FARM).join("41.3"))?;
            fs::hard_link(cache.join(ORIGINAL), cache.join(RUN))?;
            fs::write(cache.join("scratch/accounts-run/run/43.4"), b"new")?;
            for (dir, leaf) in [
                (&layout.extract, "version"),
                (&layout.snapshots, "status_cache"),
            ] {
                let source = cache.join(dir).join(leaf);
                fs::write(&source, leaf)?;
                fs::hard_link(&source, cache.join(&layout.bank).join(leaf))?;
            }
            symlink(cache.join(FARM), cache.join(&layout.pointer))?;
            fs::write(cache.join("agave-receipt.json"), b"retained evidence")?;
            Ok(Self {
                _tmp: tmp,
                root,
                cache,
                layout,
            })
        }
        fn run(&self) -> Result<u64> {
            normalize(&self.root, "cache", ARCHIVE, 42, |_| Ok(()), || Ok(()))
        }
        fn ids(&self) -> Result<CensusIds> {
            census(&open_dir(&self.root, "cache")?, ARCHIVE, 42, unsafe {
                libc::geteuid()
            })
        }
        fn assert_normal(&self) -> Result<()> {
            assert!(!self.cache.join(&self.layout.pointer).is_symlink());
            assert_eq!(fs::metadata(self.cache.join(ORIGINAL))?.nlink(), 1);
            assert_eq!(fs::read(self.cache.join(ORIGINAL))?, b"appendvec");
            assert_eq!(
                fs::read(self.cache.join("scratch/accounts-run/run/43.4"))?,
                b"new"
            );
            assert_eq!(
                fs::read(self.cache.join("agave-receipt.json"))?,
                b"retained evidence"
            );
            assert_eq!(
                fs::read(self.cache.join(&self.layout.snapshots).join("status_cache"))?,
                b"status_cache"
            );
            let manifest = snapshot(&self.root, "cache")?;
            assert_eq!(manifest.0.len(), self.ids()?.len());
            assert_eq!(self.run()?, 0);
            Ok(())
        }
    }

    #[test]
    fn only_typed_internal_aliases_are_reduced() -> Result<()> {
        let f = Fixture::new()?;
        assert!(snapshot(&f.root, "cache").is_err());
        let ids = f.ids()?;
        let dir = fs::metadata(&f.cache)?;
        assert!(ids.contains(&(dir.dev(), dir.ino())));
        assert_eq!(fs::metadata(f.cache.join(ORIGINAL))?.nlink(), 3);
        let count = normalize(
            &f.root,
            "cache",
            ARCHIVE,
            42,
            |manifest| {
                assert_eq!(ids.len() + 4, manifest.0.len());
                assert!(
                    manifest
                        .0
                        .iter()
                        .all(|e| e.hash.is_empty() && e.parts.is_empty())
                );
                assert_eq!(
                    ids,
                    manifest
                        .0
                        .iter()
                        .map(|e| (e.id.dev, e.id.inode))
                        .collect::<CensusIds>()
                );
                Ok(())
            },
            || Ok(()),
        )?;
        assert_eq!(count, 5);
        assert_eq!(
            fs::read(f.cache.join(&f.layout.extract).join("version"))?,
            b"version"
        );
        f.assert_normal()
    }

    #[test]
    fn copy_fallback_preserves_both_inodes_and_secondary_version() -> Result<()> {
        let f = Fixture::new()?;
        fs::rename(
            f.cache.join(&f.layout.extract).join("version"),
            f.cache.join(&f.layout.snapshots).join("version"),
        )?;
        fs::remove_file(f.cache.join(ORIGINAL))?;
        fs::write(f.cache.join(ORIGINAL), b"appendvec")?;
        assert_eq!(f.run()?, 4);
        assert!(f.cache.join(FARM).join("41.3").is_file());
        assert!(f.cache.join(&f.layout.snapshots).join("version").is_file());
        f.assert_normal()
    }

    #[test]
    fn invalid_aliases_reject_the_whole_tree_before_mutation() -> Result<()> {
        for case in [
            "outside",
            "different",
            "bank",
            "version",
            "pointer",
            "other",
            "special",
            "writable",
        ] {
            let f = Fixture::new()?;
            let extra = f.cache.join("agave-receipt.json");
            let link = f.cache.join(&f.layout.pointer);
            match case {
                "outside" => fs::hard_link(extra, f.cache.parent().unwrap().join("foreign"))?,
                "different" => fs::rename(
                    f.cache.join(RUN),
                    f.cache.join("scratch/accounts-run/run/41.4"),
                )?,
                "bank" => fs::rename(
                    f.cache.join(FARM).join("41.3"),
                    f.cache.join("scratch/accounts-run/41.4"),
                )?,
                "version" => fs::rename(
                    f.cache.join(&f.layout.bank).join("version"),
                    f.cache.join("version"),
                )?,
                "pointer" => {
                    fs::remove_file(&link)?;
                    symlink(format!("{}/", f.cache.join(FARM).display()), link)?;
                }
                "other" => symlink(f.cache.join(FARM), f.cache.join("other"))?,
                "special" => {
                    std::os::unix::net::UnixListener::bind(f.cache.join("socket"))?;
                }
                "writable" => fs::set_permissions(extra, fs::Permissions::from_mode(0o666))?,
                _ => unreachable!(),
            }
            assert!(f.ids().is_err(), "{case}");
            assert!(f.run().is_err(), "{case}");
            assert_eq!(fs::metadata(f.cache.join(ORIGINAL))?.nlink(), 3);
            assert!(f.cache.join(&f.layout.pointer).is_symlink());
        }
        Ok(())
    }

    #[test]
    fn census_refusal_or_swap_does_not_authorize_a_single_unlink() -> Result<()> {
        for case in ["busy", "symlink", "inode", "links"] {
            let f = Fixture::new()?;
            let p = f.cache.join(&f.layout.pointer);
            let result = normalize(
                &f.root,
                "cache",
                ARCHIVE,
                42,
                |_| {
                    match case {
                        "busy" => bail!("busy"),
                        "symlink" => {
                            fs::remove_file(&p)?;
                            symlink(&f.cache, &p)?;
                        }
                        "inode" => {
                            fs::remove_file(f.cache.join(RUN))?;
                            fs::write(f.cache.join(RUN), b"replacement")?;
                        }
                        "links" => fs::hard_link(f.cache.join(ORIGINAL), f.cache.join("extra"))?,
                        _ => unreachable!(),
                    }
                    Ok(())
                },
                || panic!("unlink after census drift"),
            );
            assert!(result.is_err(), "{case}");
            assert!(p.is_symlink());
            assert!(f.cache.join(RUN).is_file());
        }
        Ok(())
    }

    #[test]
    fn final_guard_then_identity_check_detect_last_moment_replacement() -> Result<()> {
        for case in ["link", "new_alias", "write", "removed_survivor"] {
            let f = Fixture::new()?;
            let p = f.cache.join(&f.layout.pointer);
            if case != "link" {
                fs::remove_file(&p)?;
                for leaf in ["status_cache", "version"] {
                    fs::remove_file(f.cache.join(&f.layout.bank).join(leaf))?;
                }
            }
            let result = normalize(
                &f.root,
                "cache",
                ARCHIVE,
                42,
                |_| Ok(()),
                || {
                    match case {
                        "link" => {
                            fs::remove_file(&p)?;
                            symlink(&f.cache, &p)?;
                        }
                        "new_alias" => fs::hard_link(
                            f.cache.join(RUN),
                            f.cache.parent().unwrap().join("outside"),
                        )?,
                        "write" => fs::write(f.cache.join(ORIGINAL), b"changed")?,
                        "removed_survivor" => fs::remove_file(f.cache.join(ORIGINAL))?,
                        _ => unreachable!(),
                    }
                    Ok(())
                },
            );
            assert!(result.is_err(), "{case}");
            assert!(f.cache.join(RUN).is_file());
            if case == "link" {
                assert_eq!(fs::read_link(p)?, f.cache);
            }
        }
        Ok(())
    }

    #[test]
    fn every_interrupted_prefix_resumes_with_a_fresh_census() -> Result<()> {
        for stop in 0..5 {
            let f = Fixture::new()?;
            let count = Cell::new(0);
            let result = normalize(
                &f.root,
                "cache",
                ARCHIVE,
                42,
                |_| Ok(()),
                || {
                    ensure!(count.get() < stop, "authority revoked");
                    count.set(count.get() + 1);
                    Ok(())
                },
            );
            assert!(result.is_err());
            assert_eq!(count.get(), stop);
            assert_eq!(f.run()?, 5 - stop);
            f.assert_normal()?;
        }
        Ok(())
    }

    #[test]
    fn exact_bootstrap_required() -> Result<()> {
        validate_archive(ARCHIVE, 42)?;
        validate_archive(&ARCHIVE.replace(".zst", ".lz4"), 42)?;
        for name in [
            ARCHIVE.replace("42-", "042-"),
            ARCHIVE.replace(".zst", ".gz"),
            format!("../{ARCHIVE}"),
            ARCHIVE.replace("11", "00"),
        ] {
            assert!(validate_archive(&name, 42).is_err());
        }
        let f = Fixture::new()?;
        assert!(normalize(&f.root, "cache", ARCHIVE, 43, |_| Ok(()), || Ok(())).is_err());
        Ok(())
    }
}
