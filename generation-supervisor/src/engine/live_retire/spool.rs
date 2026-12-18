//! A closed spool is one private, immutable epoch. Unknown names, leftover
//! temporary objects, and incomplete replication are explicit blockers.
use super::*;
use crate::tip::progressive::{self, Progress};

#[derive(Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Spool {
    root: PathBuf,
    epoch: u64,
    progress: Progress,
    source: replay::Identity,
    replicated: bool,
}
impl Spool {
    pub fn bind(
        c: &Connection,
        root: Option<&Path>,
        a: &replay::Archive,
        remote: bool,
    ) -> Result<Option<Self>> {
        let epoch = a.epoch;
        let local = get::<Progress>(c, &format!("early:{epoch}"))?;
        let confirmed = get::<Progress>(c, &format!("early_remote:{epoch}"))?;
        let Some(root) = root else {
            ensure!(
                local.is_none() && confirmed.is_none(),
                "unbound early access records"
            );
            return Ok(None);
        };
        let progress = local.context("local early spool still pending")?;
        ensure!(
            progress.complete
                && progress.epoch == epoch
                && progress.bytes == a.bytes
                && progress.archive_sha256.as_ref() == Some(&a.sha256)
                && progress.manifest_key == format!("early-access/v1/epoch-{epoch}/manifest.json")
                && hash(&progress.manifest_sha256)
                && (!remote || confirmed.is_some())
                && confirmed.as_ref().is_none_or(|s| s == &progress),
            "early spool incomplete or changed"
        );
        Ok(Some(Self {
            root: root.into(),
            source: a.identity.clone(),
            epoch,
            progress,
            replicated: confirmed.is_some(),
        }))
    }
    fn parent(&self) -> Result<(File, String)> {
        let dir = local::open_dir(&local::private_root(&self.root)?, "early-access/v1")?;
        ensure!(
            dir.metadata()?.mode() & 0o7777 == 0o700
                && dir.metadata()?.uid() == unsafe { libc::geteuid() },
            "unsafe early parent"
        );
        Ok((dir, format!("epoch-{}", self.epoch)))
    }
    pub fn snap(&self) -> Result<local::Manifest> {
        let (parent, name) = self.parent()?;
        let inventory =
            progressive::inventory(&self.root, &self.progress, self.replicated, &self.source)?;
        let manifest = local::portable_snapshot(&parent, &name, |m| {
            ensure!(
                m.0.len() == inventory.len() + 1
                    && m.0[0].mode == 0o700
                    && m.0[1..].iter().all(|f| !f.directory
                        && f.mode == 0o400
                        && inventory.contains_key(&f.path)),
                "untracked object in early spool"
            );
            Ok(())
        })?;
        ensure!(
            manifest.0[1..]
                .iter()
                .all(|f| inventory.get(&f.path) == Some(&f.hash)),
            "corrupt early spool"
        );
        Ok(manifest)
    }

    pub fn gone(&self) -> Result<()> {
        let (parent, name) = self.parent()?;
        ensure!(!local::present(&parent, &name)?, "early spool reappeared");
        Ok(())
    }

    pub fn remove(
        &self,
        m: &local::Manifest,
        resume: bool,
        confirm: &dyn Fn() -> Result<()>,
        fence: &dyn Fn() -> Result<()>,
        census: impl FnOnce(&Path, &local::Manifest, bool) -> Result<()>,
    ) -> Result<()> {
        let (parent, name) = self.parent()?;
        let target = self.root.join("early-access/v1").join(&name);
        let mut held = None;
        local::remove_manifest(
            &parent,
            &name,
            m,
            resume,
            |absent| {
                confirm()?;
                census(&target, m, absent)?;
                if !absent {
                    let dir = local::open_dir(&parent, &name)?;
                    dir.try_lock_exclusive()
                        .context("early publisher still active")?;
                    held = Some(dir);
                }
                Ok(())
            },
            fence,
        )?;
        parent.sync_all()?;
        self.gone()
    }
}
