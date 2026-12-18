//! Single-file retirement beneath a pinned private directory. The original
//! live directory also contains later epochs, so it is never swept or moved.
use super::*;
use std::{
    ffi::CString,
    io::Write,
    os::{fd::AsRawFd, unix::fs::PermissionsExt},
};

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Member {
    pub path: PathBuf,
    pub sha256: String,
    parent: (u64, u64),
    pub stamp: replay::Identity,
}

fn root_id(dir: &File) -> Result<(u64, u64)> {
    let m = dir.metadata()?;
    Ok((m.dev(), m.ino()))
}

fn split(path: &Path) -> Result<(File, &str)> {
    let parent = path.parent().context("no live artifact parent")?;
    let name = path
        .file_name()
        .and_then(|s| s.to_str())
        .context("invalid live artifact path")?;
    ensure!(
        parent.join(name).as_os_str() == path.as_os_str(),
        "noncanonical live artifact path"
    );
    Ok((local::private_root(parent)?, name))
}

impl Member {
    pub fn new(path: PathBuf, sha256: String, stamp: replay::Identity) -> Result<Self> {
        let (parent, _) = split(&path)?;
        let id = root_id(&parent)?;
        ensure!(
            hash(&sha256)
                && stamp.device == id.0
                && stamp.uid == unsafe { libc::geteuid() }
                && stamp.length > 0
                && stamp.link_count == 1
                && stamp.mode & libc::S_IFMT == libc::S_IFREG
                && matches!(stamp.mode & 0o7777, 0o400 | 0o440 | 0o640),
            "unsafe closed file"
        );
        Ok(Self {
            path,
            sha256,
            parent: id,
            stamp,
        })
    }
    pub fn archive(a: &replay::Archive) -> Result<Self> {
        ensure!(
            a.identity.mode & 0o7777 == 0o440 && a.bytes == a.identity.length,
            "unfrozen archive"
        );
        Self::new(a.path.clone(), a.sha256.clone(), a.identity.clone())
    }
    pub fn sidecar(a: &replay::Archive, stamp: Option<replay::Identity>) -> Result<Self> {
        let path = a.path.with_extension("jet.sha256");
        let line = r2::checksum_bytes(a.epoch, &a.sha256)?;
        let actual = match stamp {
            Some(i) => i,
            None => {
                let (dir, name) = split(&path)?;
                replay::Identity::from(&local::read_file(&dir, name)?.metadata()?)
            }
        };
        ensure!(
            actual.length == line.len() as u64,
            "incorrect checksum length"
        );
        Self::new(path, sha(line), actual)
    }
    fn at(&self) -> Result<(File, &str)> {
        let (parent, name) = split(&self.path)?;
        ensure!(
            root_id(&parent)? == self.parent,
            "foreign retirement directory"
        );
        Ok((parent, name))
    }
    pub fn present(&self) -> Result<bool> {
        let (parent, name) = self.at()?;
        if !local::present(&parent, name)? {
            return Ok(false);
        }
        self.exact(&parent, name)?;
        Ok(true)
    }
    fn exact(&self, parent: &File, name: &str) -> Result<()> {
        ensure!(
            self.stamp == replay::Identity::from(&local::read_file(parent, name)?.metadata()?),
            "closed artifact replaced"
        );
        Ok(())
    }
    pub fn verify(&self) -> Result<()> {
        ensure!(self.present()?, "missing file without intent");
        r2::Bound {
            path: self.path.clone(),
            sha256: self.sha256.clone(),
        }
        .verify()?;
        ensure!(self.present()?, "changed during retirement scan");
        Ok(())
    }
    pub fn remove(&self, census: &Census, fence: &dyn Fn() -> Result<()>) -> Result<()> {
        let (parent, name) = self.at()?;
        self.exact(&parent, name)?;
        census(&self.path, &self.stamp)?;
        fence()?;
        ensure!(self.present()?, "artifact vanished during census");
        let leaf = CString::new(name)?;
        self.exact(&parent, name)?;
        // SAFETY: parent is a pinned directory and name a single checked component.
        if unsafe { libc::unlinkat(parent.as_raw_fd(), leaf.as_ptr(), 0) } != 0 {
            return Err(std::io::Error::last_os_error().into());
        }
        parent.sync_all()?;
        ensure!(!self.present()?, "removed live file reappeared");
        Ok(())
    }
}

pub(super) type Census<'a> = dyn Fn(&Path, &replay::Identity) -> Result<()> + 'a;

pub(super) fn marker(path: &Path, body: &[u8], create: bool) -> Result<()> {
    let (root, name) = split(path)?;
    if !local::present(&root, name)? {
        ensure!(create, "missing retirement marker");
        let mut tmp = tempfile::NamedTempFile::new_in(path.parent().unwrap())?;
        tmp.write_all(body)?;
        tmp.as_file()
            .set_permissions(fs::Permissions::from_mode(0o400))?;
        tmp.as_file().sync_all()?;
        tmp.persist_noclobber(path)?;
        root.sync_all()?;
    }
    let m = local::read_file(&root, name)?.metadata()?;
    ensure!(
        m.uid() == unsafe { libc::geteuid() }
            && m.mode() & 0o7777 == 0o400
            && m.len() == body.len() as u64
            && r2::Bound {
                path: path.to_owned(),
                sha256: sha(body)
            }
            .read()?
                == body,
        "foreign or mutable retirement marker"
    );
    Ok(())
}
