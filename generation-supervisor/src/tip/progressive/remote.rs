//! The remote commit is a compare-and-swap of the very same manifest. A
//! transport error leaves no presumed success. The next invocation reads
//! authenticated state again and adopts only an identical immutable prefix.
use super::*;

type Fence<'a> = dyn FnMut() -> Result<()> + 'a;

trait Backend {
    fn manifest(&self, epoch: u64) -> Result<Option<r2::Object>>;
    fn install(&self, epoch: u64, chunk: &Chunk, file: File, check: &mut Fence<'_>) -> Result<()>;
    fn advance(&self, epoch: u64, old: Option<&r2::Object>, bytes: Vec<u8>) -> Result<()>;
}

impl Backend for LiveR2 {
    fn manifest(&self, epoch: u64) -> Result<Option<r2::Object>> {
        self.early_manifest(epoch)
    }
    fn install(&self, epoch: u64, c: &Chunk, file: File, check: &mut Fence<'_>) -> Result<()> {
        self.early_install(epoch, &c.sha256, c.len, file, check)
    }
    fn advance(&self, epoch: u64, old: Option<&r2::Object>, bytes: Vec<u8>) -> Result<()> {
        self.early_advance(epoch, old, bytes)
    }
}

/// Explicit opt-in. Call from a blocking worker with the enrolled destination
/// and live generation/ownership check. The check is invoked before any write.
/// Objects are create-only. The manifest moves forward only after the new
/// objects pass signed HEAD checks. No canonical key is reachable here.
pub fn replicate(
    root: &Path,
    epoch: u64,
    live: &LiveR2,
    mut check: impl FnMut() -> Result<()>,
) -> Result<Progress> {
    sync(root, epoch, live, &mut check)
}

fn prefix(store: &Store, old: &Manifest, new: &Manifest) -> Result<()> {
    if old == new {
        return Ok(());
    }
    ensure!(
        old.index_footer.is_none()
            && old.epoch == new.epoch
            && old.header == new.header
            && old.bucket_slots == new.bucket_slots
            && old.format_version == new.format_version
            && old.count() <= new.count()
            && old.bytes < new.bytes
            && new.pages.starts_with(&old.pages)
            && new.page(store, old.pages.len())?.starts_with(&old.buckets),
        "early manifest conflict or rollback"
    );
    Ok(())
}

fn sync(root: &Path, epoch: u64, remote: &impl Backend, check: &mut Fence<'_>) -> Result<Progress> {
    check()?;
    let store = Store::open(root, epoch)?;
    let (local, raw) = store.manifest(epoch)?.context("no published buckets")?;
    let seen = remote.manifest(epoch)?;
    let old = seen
        .as_ref()
        .map(|o| Manifest::parse(&o.bytes, epoch))
        .transpose()?;
    if let Some(prior) = store.small(".replicated")? {
        prefix(
            &store,
            &Manifest::parse(&prior, epoch)?,
            old.as_ref().context("remote manifest disappeared")?,
        )?;
    }
    if let Some(old) = &old {
        prefix(&store, old, &local)?;
    }
    if old.as_ref() != Some(&local) {
        let install = |chunk: &Chunk, check: &mut Fence<'_>| {
            remote.install(epoch, chunk, store.object(chunk)?, check)
        };
        let mut bytes = old.as_ref().map_or(local.header.len, |o| o.bytes);
        if old.is_none() {
            install(&local.header, check)?;
        }
        let start = old.as_ref().map_or(0, Manifest::count);
        for p in start / PAGE..=local.pages.len() {
            let page = local.page(&store, p)?;
            for chunk in page.iter().skip(start.saturating_sub(p * PAGE)) {
                check()?;
                install(chunk, check)?;
                bytes += chunk.len;
            }
            if let Some(page) = local.pages.get(p) {
                install(page, check)?;
            }
        }
        if let Some(end) = &local.index_footer {
            install(end, check)?;
            bytes += end.len;
        }
        ensure!(bytes == local.bytes, "wrong remote length or gap");
        check()?;
        remote.advance(epoch, seen.as_ref(), raw.clone())?;
        let echoed = remote
            .manifest(epoch)?
            .context("missing manifest after update")?;
        ensure!(echoed.bytes == raw, "manifest changed during update");
    }
    if store.small(".replicated")?.as_ref() != Some(&raw) {
        store.replace(".replicated", &raw)?;
    }
    Ok(local.summary(&raw))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{
        cell::{Cell, RefCell},
        collections::BTreeMap,
        fs,
        io::Read,
    };

    #[derive(Default)]
    struct Fake {
        manifest: RefCell<Option<r2::Object>>,
        chunks: RefCell<BTreeMap<String, Vec<u8>>>,
        lose_ack: Cell<bool>,
        puts: Cell<usize>,
    }
    impl Backend for Fake {
        fn manifest(&self, _: u64) -> Result<Option<r2::Object>> {
            Ok(self.manifest.borrow().clone())
        }
        fn install(
            &self,
            _: u64,
            chunk: &Chunk,
            mut file: File,
            check: &mut Fence<'_>,
        ) -> Result<()> {
            check()?;
            let mut bytes = Vec::new();
            file.read_to_end(&mut bytes)?;
            ensure!(
                digest(&bytes) == chunk.sha256 && chunk.len == bytes.len() as u64,
                "bad object"
            );
            let mut chunks = self.chunks.borrow_mut();
            let prior = chunks.entry(chunk.name()).or_insert_with(|| bytes.clone());
            ensure!(prior == &bytes, "immutable conflict");
            Ok(())
        }
        fn advance(&self, _: u64, old: Option<&r2::Object>, bytes: Vec<u8>) -> Result<()> {
            let mut current = self.manifest.borrow_mut();
            ensure!(old == current.as_ref(), "CAS");
            self.puts.set(self.puts.get() + 1);
            *current = Some(r2::Object {
                etag: digest(&bytes),
                bytes,
                version: None,
            });
            ensure!(!self.lose_ack.replace(false), "lost CAS response");
            Ok(())
        }
    }

    #[test]
    fn lost_ack_resume_extension_and_remote_rollback() -> Result<()> {
        let temp = tempfile::tempdir()?;
        let root = temp.path().join("spool");
        let file = temp.path().join("epoch-1001.jet");
        let (raw, _) = super::super::tests::fixture();
        fs::write(&file, &raw)?;
        let first = publish(&root, &file, 1001, 1001 * SLOTS + 54_000 - 1)?.unwrap();
        let fake = Fake::default();
        let mut n = 0;
        assert!(
            sync(&root, 1001, &fake, &mut || {
                n += 1;
                ensure!(n < 4, "expired fence");
                Ok(())
            })
            .is_err()
        );
        assert!(fake.manifest.borrow().is_none());
        fake.lose_ack.set(true);
        assert!(sync(&root, 1001, &fake, &mut || Ok(())).is_err());
        assert_eq!(sync(&root, 1001, &fake, &mut || Ok(()))?, first);
        assert_eq!(fake.puts.get(), 1);
        let old = fake.manifest(1001)?;
        let done = publish(&root, &file, 1001, 1002 * SLOTS - 1)?.unwrap();
        assert_eq!(sync(&root, 1001, &fake, &mut || Ok(()))?, done);
        assert_eq!(fake.puts.get(), 2);
        let m = Manifest::parse(&fake.manifest(1001)?.unwrap().bytes, 1001)?;
        let mut rebuilt = Vec::new();
        for c in std::iter::once(&m.header)
            .chain(&m.buckets)
            .chain(&m.index_footer)
        {
            rebuilt.extend_from_slice(&fake.chunks.borrow()[&c.name()]);
        }
        assert_eq!(rebuilt, raw);
        *fake.manifest.borrow_mut() = old;
        assert!(sync(&root, 1001, &fake, &mut || Ok(())).is_err());
        *fake.manifest.borrow_mut() = None;
        assert!(sync(&root, 1001, &fake, &mut || Ok(())).is_err());
        assert_eq!(fake.puts.get(), 2);
        Ok(())
    }
}
