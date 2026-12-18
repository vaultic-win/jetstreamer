//! Early access to an append-only, finalized JET. Never writes the canonical
//! archive, checksum, inventory, status or any verification receipt.
//!
//! Each epoch has a single commit point, `early-access/v1/epoch-N/manifest.json`.
//! Chunks are immutable original bytes named `<sha256>.bin` alongside it. The
//! header comes first, followed by full pages (each an immutable JSON array
//! of 256 bucket references), the remaining inline buckets, and finally the
//! original index and footer. Paging bounds manifest rewrites at live rates.
//! Only a closed, contiguous archive has a trailer and whole-file SHA-256.
//! These are transport checks. Even a complete early copy remains unverified.

use crate::r2::{self, LiveR2};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::{
    fs::File,
    os::unix::fs::{FileExt, MetadataExt},
    path::{Path, PathBuf},
};
use store::Store;

mod remote;
mod store;
#[cfg(test)]
pub(crate) mod tests;
mod wire;

pub use remote::replicate;

const SLOTS: u64 = 432_000;
const PAGE: usize = 256;
const SCHEMA: &str = "jetstreamer-early-access-v1";
const MANIFEST: &str = "manifest.json";
pub(crate) const MAX_MANIFEST: usize = 1 << 20;

fn digest(bytes: &[u8]) -> String {
    hex::encode(Sha256::digest(bytes))
}

fn is_digest(value: &str) -> bool {
    value.len() == 64
        && value
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Chunk {
    len: u64,
    sha256: String,
}

impl Chunk {
    fn check(&self, max: u64) -> Result<()> {
        ensure!(
            (1..=max).contains(&self.len) && is_digest(&self.sha256),
            "invalid early object"
        );
        Ok(())
    }

    fn name(&self) -> String {
        format!("{}.bin", self.sha256)
    }
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Manifest {
    schema: String,
    epoch: u64,
    independently_verified: bool,
    format_version: u64,
    bucket_slots: u64,
    header: Chunk,
    pages: Vec<Chunk>,
    buckets: Vec<Chunk>,
    finalized_through: u64,
    bytes: u64,
    index_footer: Option<Chunk>,
    archive_sha256: Option<String>,
}

/// A durable, unverified early-access observation. `finalized_through` is the
/// inclusive last slot actually stored, never the producer's larger watermark.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Progress {
    pub epoch: u64,
    pub finalized_through: u64,
    pub buckets: usize,
    pub bytes: u64,
    pub complete: bool,
    pub archive_sha256: Option<String>,
    pub manifest_key: String,
    pub manifest_sha256: String,
}

/// Enumerate a closed local spool from the committed hash chain. Never turn
/// a directory listing (which may include foreign files) into an allowlist.
pub(crate) fn inventory(
    root: &Path,
    progress: &Progress,
    replicated: bool,
    source: &crate::replay::Identity,
) -> Result<std::collections::BTreeMap<String, String>> {
    let n = progress.epoch;
    let store = Store::existing_epoch(root, n)?;
    let checkpoint = store.closed_checkpoint(progress, source)?;
    let raw = store.small(MANIFEST)?.context("missing early manifest")?;
    let m = Manifest::parse(&raw, n)?;
    ensure!(
        progress.complete && &m.summary(&raw) == progress,
        "uncommitted early coverage"
    );
    let mut members = std::collections::BTreeMap::from([
        (MANIFEST.into(), progress.manifest_sha256.clone()),
        (".checkpoint".into(), digest(&checkpoint)),
    ]);
    if replicated {
        ensure!(
            store.small(".replicated")?.as_ref() == Some(&raw),
            "missing remote checkpoint"
        );
        members.insert(".replicated".into(), progress.manifest_sha256.clone());
    }
    let entries = m.entries(&store)?;
    for c in std::iter::once(&m.header)
        .chain(&m.pages)
        .chain(&entries)
        .chain(&m.index_footer)
    {
        members.insert(c.name(), c.sha256.clone());
    }
    Ok(members)
}

impl Manifest {
    fn count(&self) -> usize {
        self.pages.len() * PAGE + self.buckets.len()
    }

    fn summary(&self, raw: &[u8]) -> Progress {
        Progress {
            epoch: self.epoch,
            finalized_through: self.finalized_through,
            buckets: self.count(),
            bytes: self.bytes,
            complete: self.index_footer.is_some(),
            archive_sha256: self.archive_sha256.clone(),
            manifest_key: format!("early-access/v1/epoch-{}/{MANIFEST}", self.epoch),
            manifest_sha256: digest(raw),
        }
    }

    fn parse(raw: &[u8], epoch: u64) -> Result<Self> {
        let m: Self = serde_json::from_slice(raw)?;
        ensure!(
            m.schema == SCHEMA
                && m.epoch == epoch
                && !m.independently_verified
                && matches!(m.format_version, 1 | 2)
                && (1..=65535).contains(&m.bucket_slots)
                && m.buckets.len() < PAGE
                && m.count() > 0
                && m.count() as u64 <= SLOTS.div_ceil(m.bucket_slots)
                && m.finalized_through
                    == epoch * SLOTS + SLOTS.min(m.count() as u64 * m.bucket_slots) - 1
                && (1..=5 << 40).contains(&m.bytes)
                && serde_json::to_vec(&m)? == raw,
            "invalid or foreign early manifest"
        );
        m.header.check(wire::MAX_HEADER)?;
        for page in &m.pages {
            page.check(MAX_MANIFEST as u64)?;
        }
        for bucket in &m.buckets {
            bucket.check(wire::MAX_BUCKET)?;
        }
        match (&m.index_footer, &m.archive_sha256) {
            (None, None) => (),
            (Some(end), Some(hash))
                if is_digest(hash) && m.finalized_through + 1 == (epoch + 1) * SLOTS =>
            {
                end.check(wire::MAX_TRAILER)?
            }
            _ => anyhow::bail!("invalid early completion"),
        }
        Ok(m)
    }

    fn page(&self, store: &Store, i: usize) -> Result<Vec<Chunk>> {
        if i == self.pages.len() {
            return Ok(self.buckets.clone());
        }
        let raw = store.read(&self.pages[i])?;
        let page: Vec<Chunk> = serde_json::from_slice(&raw)?;
        ensure!(page.len() == PAGE, "incorrect bucket page size");
        for c in &page {
            c.check(wire::MAX_BUCKET)?;
        }
        Ok(page)
    }

    fn entries(&self, store: &Store) -> Result<Vec<Chunk>> {
        let mut entries = Vec::with_capacity(self.count());
        for p in 0..=self.pages.len() {
            entries.extend(self.page(store, p)?);
        }
        ensure!(
            self.header.len
                + entries.iter().map(|c| c.len).sum::<u64>()
                + self.index_footer.as_ref().map_or(0, |c| c.len)
                == self.bytes,
            "inconsistent coverage"
        );
        Ok(entries)
    }

    fn append(&mut self, store: &Store, chunk: Chunk, last_slot: u64) -> Result<()> {
        self.finalized_through = last_slot;
        self.bytes += chunk.len;
        self.buckets.push(chunk);
        if self.buckets.len() == PAGE {
            self.pages
                .push(store.put(&serde_json::to_vec(&self.buckets)?)?);
            self.buckets.clear();
        }
        Ok(())
    }
}

/// Snapshot a trusted rooted producer's `epoch-N.jet.partial` or a closed
/// `epoch-N.jet`. The caller supplies a separately observed **inclusive**
/// finality bound. A short live header, bucket or payload is ordinary lag.
/// Returns None until at least one whole finalized bucket becomes visible.
/// Repeating the same call is harmless, including after an interrupted write.
/// `root` is a private absolute spool, independent of the producer's directory.
pub fn publish(
    root: &Path,
    source: &Path,
    epoch: u64,
    finalized_through: u64,
) -> Result<Option<Progress>> {
    publish_with_floor(root, source, epoch, finalized_through, 0)
}

/// Enforce the capture volume's free-space floor throughout catch-up. This
/// check is repeated before staging each frame, including an initial backfill.
pub fn publish_with_floor(
    root: &Path,
    source: &Path,
    epoch: u64,
    finalized_through: u64,
    disk_floor: u64,
) -> Result<Option<Progress>> {
    let name = r2::archive_key(epoch)?;
    let live = source
        .file_name()
        .is_some_and(|s| s == format!("{name}.partial").as_str());
    ensure!(
        live || source.file_name().is_some_and(|s| s == name.as_str()),
        "unexpected JET source name"
    );
    let store = Store::open(root, epoch)?.with_floor(disk_floor);
    let previous = store.manifest(epoch)?;
    let f = store::open_source(source)?;
    let before = f.metadata()?;
    let size = before.len();
    ensure!(size <= 5 << 40, "oversized JET");
    if let Some((old, _)) = &previous {
        ensure!(
            old.bytes <= size && old.finalized_through <= finalized_through,
            "source or finality rollback"
        );
        ensure!(
            old.index_footer.is_none() || (!live && size == old.bytes),
            "closed JET changed"
        );
    }
    let Some((head, version, width)) = wire::header(&f, size, epoch)? else {
        ensure!(live && previous.is_none(), "truncated JET header");
        return Ok(None);
    };
    let start = epoch * SLOTS;
    let end = start + SLOTS;
    let mut m = if let Some((old, _)) = &previous {
        ensure!(
            old.header.sha256 == digest(&head)
                && old.format_version == version
                && old.bucket_slots == width,
            "producer changed JET generation"
        );
        old.clone()
    } else {
        Manifest {
            schema: SCHEMA.to_owned(),
            epoch,
            independently_verified: false,
            format_version: version,
            bucket_slots: width,
            header: store.put(&head)?,
            pages: vec![],
            buckets: vec![],
            bytes: head.len() as u64,
            finalized_through: start - 1,
            index_footer: None,
            archive_sha256: None,
        }
    };
    // The replay may atomically rename the original inode. A restarted writer
    // may also regenerate it, but may only continue a byte-identical prefix.
    let seal = !live && finalized_through >= end - 1 && m.index_footer.is_none();
    let identity = store::identity(&before);
    let changed = store.changed_source(&identity)?;
    let mut whole = Sha256::new();
    if previous.is_some() && (seal || changed || m.index_footer.is_some()) {
        let entries = m.entries(&store)?;
        store.verify_prefix(&f, &m, &entries, &mut whole)?;
    } else {
        whole.update(&head);
        if previous.is_some() && m.index_footer.is_none() {
            // Recheck the seam, even if a writer truncated and appended to
            // the same inode between ticks. Older bytes are immutable objects.
            let last = m.page(&store, (m.count() - 1) / PAGE)?.pop().unwrap();
            store.verify_chunk(&f, m.bytes - last.len, &last, &mut Sha256::new())?;
        }
    }
    while m.finalized_through < end - 1 {
        let first = m.finalized_through + 1;
        let count = width.min(end - first);
        if first + count - 1 > finalized_through {
            break;
        }
        let Some(frame) = wire::bucket(&f, m.bytes, size, first, count, version)? else {
            ensure!(live, "closed JET missing bucket at {first}");
            break;
        };
        let chunk = store.stage(&f, m.bytes, &frame, &mut whole)?;
        m.append(&store, chunk, first + count - 1)?;
    }
    if m.count() == 0 {
        return Ok(None);
    }
    if seal {
        let len = size - m.bytes;
        ensure!(
            (49..=wire::MAX_TRAILER).contains(&len),
            "missing or oversized index"
        );
        let mut raw = vec![0; len as usize];
        f.read_exact_at(&mut raw, m.bytes)?;
        wire::trailer(&raw, &m, &m.entries(&store)?)?;
        whole.update(&raw);
        m.index_footer = Some(store.put(&raw)?);
        m.archive_sha256 = Some(hex::encode(whole.finalize()));
        m.bytes = size;
    }
    let after = store::open_source(source)?.metadata()?;
    ensure!(
        after.dev() == before.dev()
            && after.ino() == before.ino()
            && (store::identity(&after) == identity || (live && after.len() > size)),
        "JET changed during publication"
    );
    let raw = serde_json::to_vec(&m)?;
    if previous.as_ref().is_none_or(|(_, old)| raw != *old) || changed {
        store.commit(&raw, &identity)?;
    }
    Ok(Some(m.summary(&raw)))
}
