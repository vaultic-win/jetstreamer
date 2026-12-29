//! A scratch claim pins a directory, without conferring production authority.
//! Authority comes from the checked effect and the created directory, never
//! from a name in an inventory, an agent response, or a free-space estimate.
pub(crate) use super::agave::{AccountSweep, DiagnosticCache};
use super::*;

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub(crate) struct Scratch {
    parent: Identity,
    pub(super) directory: Identity,
}
impl Scratch {
    pub(crate) fn capture(path: &Path) -> Result<Self> {
        let p = private_root(path.parent().context("missing scratch parent")?)?;
        let name = path
            .file_name()
            .and_then(|s| s.to_str())
            .context("invalid scratch name")?;
        let d = private_root(path)?;
        let directory = identity(&d)?;
        ensure!(
            directory == identity(&open_dir(&p, name)?)?,
            "changed scratch mount"
        );
        Ok(Self {
            parent: identity(&p)?,
            directory,
        })
    }
    // The original parent must still match even after the ledger has moved.
    pub(in crate::storage) fn relocation_parent(&self, path: &Path) -> Result<(File, &Identity)> {
        let parent = private_root(path)?;
        ensure!(identity(&parent)? == self.parent, "scratch parent changed");
        Ok((parent, &self.directory))
    }
    // Check-only is deliberately separate from the mutating pass. A
    // partially removed tree has the same pinned root after a restart.
    pub(crate) fn clear(
        &self,
        path: &Path,
        check: impl FnOnce() -> Result<()>,
        mut fence: impl FnMut() -> Result<()>,
    ) -> Result<()> {
        let parent = private_root(path.parent().context("missing parent")?)?;
        let name = path
            .file_name()
            .and_then(|s| s.to_str())
            .context("invalid scratch name")?;
        ensure!(identity(&parent)? == self.parent, "scratch parent changed");
        if present(&parent, name)? {
            ensure!(Self::capture(path)? == *self, "scratch directory replaced");
            // No fd under the target may be held while doing the host scan.
            check()?;
            fence()?;
            let dir = open_dir(&parent, name)?;
            ensure!(
                identity(&dir)? == self.directory,
                "scratch root changed during census"
            );
            // No need to hash a disposable, potentially multi-TB copy. The
            // full tree check rejects links, unexpected owners and mounts.
            let mut ids = BTreeSet::new();
            owned_ids(&dir, unsafe { libc::geteuid() }, 0, &mut ids)?;
            let mut count = 0;
            clear_dir(&dir, &mut ids, &mut count, &mut fence, 0)?;
            ensure!(
                ids.is_empty() && identity(&open_dir(&parent, name)?)? == self.directory,
                "scratch membership changed"
            );
            fence()?;
            unlink(&parent, name, true)?;
        }
        parent.sync_all()?;
        ensure!(!present(&parent, name)?, "scratch reappeared");
        Ok(())
    }
}
fn unlink(parent: &File, name: &str, is_dir: bool) -> Result<()> {
    let leaf = component(name)?;
    let flags = if is_dir { libc::AT_REMOVEDIR } else { 0 };
    // SAFETY: the component and pinned directory live through unlinkat.
    if unsafe { libc::unlinkat(parent.as_raw_fd(), leaf.as_ptr(), flags) } != 0 {
        return Err(io::Error::last_os_error().into());
    }
    Ok(())
}
fn clear_dir(
    dir: &File,
    ids: &mut BTreeSet<(u64, u64)>,
    count: &mut usize,
    fence: &mut impl FnMut() -> Result<()>,
    depth: usize,
) -> Result<()> {
    ensure!(depth <= 128, "scratch too deep");
    let names = fs::read_dir(format!("/proc/self/fd/{}", dir.as_raw_fd()))?
        .map(|d| d.map(|x| x.file_name()))
        .collect::<io::Result<Vec<_>>>()?;
    for raw in names {
        if (*count).is_multiple_of(256) {
            fence()?;
        }
        *count += 1;
        let name = raw.to_str().context("invalid scratch component")?;
        let file = open(dir, name, libc::O_PATH, 0)?;
        let meta = file.metadata()?;
        let id = (meta.dev(), meta.ino());
        ensure!(
            ids.remove(&id)
                && meta.uid() == unsafe { libc::geteuid() }
                && (meta.is_dir() || meta.is_file() && meta.nlink() == 1),
            "unknown scratch entry"
        );
        if meta.is_dir() {
            let sub = open_dir(dir, name)?;
            ensure!(
                sub.metadata()?.ino() == meta.ino(),
                "scratch child replaced"
            );
            clear_dir(&sub, ids, count, fence, depth + 1)?;
        }
        let last = open(dir, name, libc::O_PATH, 0)?.metadata()?;
        ensure!(
            id == (last.dev(), last.ino()) && (last.is_dir() || last.nlink() == 1),
            "scratch changed at removal"
        );
        unlink(dir, name, meta.is_dir())?;
    }
    dir.sync_all()?;
    Ok(())
}
pub(crate) fn unused(path: &Path) -> Result<()> {
    check_processes(path, &Manifest::default())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::state::private;
    #[test]
    fn missing_census_interruption_and_root_replacement_are_fenced() -> Result<()> {
        let t = tempfile::tempdir()?;
        let base = t.path().join("epoch-11");
        let path = base.join(Uuid::new_v4().to_string());
        private(&path)?;
        let anchor = Scratch::capture(&path)?;
        for i in 0..300 {
            fs::write(path.join(format!("scratch-{i}")), b"contents")?;
        }
        assert!(
            anchor
                .clear(&path, || anyhow::bail!("busy"), || Ok(()))
                .is_err()
        );
        assert_eq!(fs::read_dir(&path)?.count(), 300);
        let mut laps = 0;
        assert!(
            anchor
                .clear(
                    &path,
                    || Ok(()),
                    || {
                        laps += 1;
                        ensure!(laps < 3, "interrupted");
                        Ok(())
                    }
                )
                .is_err()
        );
        assert_eq!(fs::read_dir(&path)?.count(), 44);
        fs::rename(&path, base.join("old"))?;
        private(&path)?;
        assert!(anchor.clear(&path, || Ok(()), || Ok(())).is_err());
        fs::remove_dir(&path)?;
        fs::rename(base.join("old"), &path)?;
        anchor.clear(&path, || Ok(()), || Ok(()))?;
        anchor.clear(&path, || panic!(), || Ok(()))?;
        assert!(!path.exists());
        Ok(())
    }
    #[test]
    fn links_never_authorize_disposal() -> Result<()> {
        let t = tempfile::tempdir()?;
        let p = t.path().join("epoch-13");
        private(&p)?;
        let outside = p.join("input");
        fs::write(&outside, b"preserve")?;
        let work = p.join("temporary");
        private(&work)?;
        let anchor = Scratch::capture(&work)?;
        let bad = work.join("link");
        std::os::unix::fs::symlink(&outside, &bad)?;
        assert!(anchor.clear(&work, || Ok(()), || Ok(())).is_err());
        fs::remove_file(&bad)?;
        fs::hard_link(&outside, &bad)?;
        assert!(anchor.clear(&work, || Ok(()), || Ok(())).is_err());
        assert_eq!(fs::read(outside)?, b"preserve");
        Ok(())
    }
}
