use super::*;
use anyhow::{Context, bail};
use std::collections::BTreeMap;

/// Matches jetstreamer-r2 inventory, including anomalies. Uncertain lookups
/// are errors, not an extra state that could be confused with Missing.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum InventoryState {
    Missing,
    ArchiveOnly,
    SidecarOnly,
    InvalidSidecar,
    MetadataMismatch,
    ReadyPair,
}

/// The only safe next step for an authenticated archive without its
/// canonical checksum sidecar. The archive is never treated as complete.
/// `ReuseRemote` means that a freshly regenerated local archive has the same
/// whole-file SHA-256 as the remote HEAD, so the uploader may skip the archive
/// transfer and continue with the normal readback, playback and marker path.
/// `OverwriteRemote` binds the exact predecessor for conditional replacement.
/// It never grants the standalone uploader's unconditional overwrite flag.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum ArchiveOnlyRecovery {
    ReuseRemote { etag: String },
    OverwriteRemote { pin: ArchiveReplacement },
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ArchiveReplacement {
    pub etag: String,
    pub length: u64,
    pub sha256: String,
}

impl ArchiveReplacement {
    pub(super) fn validate(&self, local_sha256: &str) -> Result<()> {
        etag(&self.etag)?;
        ensure!(
            self.length > 0 && lower_hex(&self.sha256, 64) && self.sha256 != local_sha256,
            "replacement requires a distinct authenticated predecessor"
        );
        Ok(())
    }

    pub fn matches(&self, row: &InventoryEntry) -> bool {
        row.state == InventoryState::ArchiveOnly
            && row.archive_etag.as_ref() == Some(&self.etag)
            && row.archive_length == Some(self.length)
            && row.archive_metadata_sha256.as_ref() == Some(&self.sha256)
            && row.sidecar_sha256.is_none()
    }
}

/// Decide how to recover an archive-only row after a *fresh* local generation.
/// This function intentionally has no mutation authority. Callers must supply
/// an authenticated inventory row, the freshly computed local SHA-256, and an
/// eligibility snapshot. The caller must set `eligible` only when the row is
/// owner-free, unheld, and has no operation, reservation, or retry. Active or
/// held rows remain blocked so an in-progress archive can never be adopted by
/// a new operation.
pub fn archive_only_recovery(
    entry: &InventoryEntry,
    local_sha256: &str,
    eligible: bool,
) -> Result<ArchiveOnlyRecovery> {
    entry.validate()?;
    ensure!(
        entry.state == InventoryState::ArchiveOnly,
        "expected archive-only row"
    );
    ensure!(
        eligible,
        "archive-only row is active, held, reserved, or retrying"
    );
    ensure!(
        lower_hex(local_sha256, 64),
        "invalid regenerated archive SHA-256"
    );
    let remote_etag = entry
        .archive_etag
        .clone()
        .context("archive-only row has no authenticated ETag")?;
    etag(&remote_etag)?;
    let remote_sha = entry
        .archive_metadata_sha256
        .as_deref()
        .context("archive-only row has no authenticated archive SHA-256 metadata")?;
    ensure!(
        lower_hex(remote_sha, 64),
        "invalid remote archive SHA-256 metadata"
    );
    if remote_sha == local_sha256 {
        Ok(ArchiveOnlyRecovery::ReuseRemote { etag: remote_etag })
    } else {
        Ok(ArchiveOnlyRecovery::OverwriteRemote {
            pin: ArchiveReplacement {
                etag: remote_etag,
                length: entry.archive_length.context("missing archive length")?,
                sha256: remote_sha.to_owned(),
            },
        })
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct InventoryEntry {
    pub epoch: u64,
    pub state: InventoryState,
    pub archive_length: Option<u64>,
    pub archive_etag: Option<String>,
    pub archive_metadata_sha256: Option<String>,
    /// Digest of the archive parsed from the canonical sidecar.
    pub sidecar_sha256: Option<String>,
    /// Presence only. Never a substitute for validating the actual checksum.
    pub native_composite_sha256: bool,
}

impl InventoryEntry {
    pub fn validate(&self) -> Result<()> {
        use InventoryState::*;
        campaign(self.epoch)?;
        let archive = self.archive_etag.is_some();
        ensure!(
            archive == self.archive_length.is_some() && self.archive_length != Some(0),
            "incomplete or empty archive"
        );
        if let Some(tag) = &self.archive_etag {
            etag(tag)?;
        }
        if let Some(legacy) = &self.archive_metadata_sha256 {
            ensure!(
                archive && lower_hex(legacy, 64),
                "invalid archive metadata SHA-256"
            );
        }
        if let Some(side) = &self.sidecar_sha256 {
            ensure!(lower_hex(side, 64), "invalid sidecar SHA-256");
        }
        ensure!(
            archive || !self.native_composite_sha256,
            "orphaned checksum metadata"
        );
        let mismatch = self
            .archive_metadata_sha256
            .as_ref()
            .zip(self.sidecar_sha256.as_ref())
            .is_some_and(|(a, b)| a != b);
        ensure!(
            match self.state {
                Missing => !archive && self.sidecar_sha256.is_none(),
                SidecarOnly => !archive, // even a malformed orphan blocks
                ArchiveOnly | InvalidSidecar => archive && self.sidecar_sha256.is_none(),
                ReadyPair => archive && self.sidecar_sha256.is_some() && !mismatch,
                MetadataMismatch => archive && mismatch,
            },
            "inconsistent authenticated pair classification"
        );
        Ok(())
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct InventoryReport {
    pub schema: String,
    pub first_epoch: u64,
    pub last_epoch: u64,
    pub requested_epochs: usize,
    pub ready_pairs: usize,
    pub archive_only: usize,
    pub missing: usize,
    pub anomalies: usize,
    pub entries: Vec<InventoryEntry>,
}

impl InventoryReport {
    pub fn validate(&self, first: u64, last: u64) -> Result<()> {
        campaign(first)?;
        campaign(last)?;
        ensure!(
            self.schema == "jetstreamer-horizon-r2-inventory-v1"
                && first <= last
                && last - first < 1000
                && self.first_epoch == first
                && self.last_epoch == last
                && self.requested_epochs == (last - first + 1) as usize
                && self.entries.len() == self.requested_epochs,
            "unexpected or partial inventory"
        );
        for (epoch, row) in (first..=last).zip(&self.entries) {
            ensure!(
                epoch == row.epoch,
                "missing, duplicate or reordered epoch {epoch}"
            );
            row.validate()
                .with_context(|| format!("invalid inventory epoch {epoch}"))?;
        }
        let count = |state| self.entries.iter().filter(|e| e.state == state).count();
        let ready = count(InventoryState::ReadyPair);
        let staged = count(InventoryState::ArchiveOnly);
        let missing = count(InventoryState::Missing);
        ensure!(
            (
                ready,
                staged,
                missing,
                self.entries.len() - ready - staged - missing
            ) == (
                self.ready_pairs,
                self.archive_only,
                self.missing,
                self.anomalies
            ),
            "wrong inventory counts"
        );
        Ok(())
    }
}

/// Strictly require every native field, even nullable ones. A truncated
/// summary cannot silently become evidence that both keys are absent.
pub fn parse_inventory(bytes: &[u8], first: u64, last: u64) -> Result<InventoryReport> {
    ensure!(bytes.len() <= 1024 * 1024, "oversized inventory");
    let report: InventoryReport = serde_json::from_slice(bytes)?;
    report.validate(first, last)?;
    let raw: serde_json::Value = serde_json::from_slice(bytes)?;
    ensure!(
        raw == serde_json::to_value(&report)?,
        "omitted inventory fields"
    );
    Ok(report)
}

pub fn checksum_bytes(epoch: u64, sha256: &str) -> Result<Vec<u8>> {
    ensure!(lower_hex(sha256, 64), "noncanonical archive SHA-256");
    Ok(format!("{sha256}  {}\n", archive_key(epoch)?).into_bytes())
}

pub fn parse_checksum(epoch: u64, bytes: &[u8]) -> Result<String> {
    ensure!(
        bytes.len() == 64 + 2 + archive_key(epoch)?.len() + 1,
        "noncanonical checksum length"
    );
    let hash = std::str::from_utf8(&bytes[..64])?;
    ensure!(
        checksum_bytes(epoch, hash)? == bytes,
        "noncanonical checksum key"
    );
    Ok(hash.to_owned())
}

/// Values from an authenticated HEAD. The concrete checksum type and value
/// stay attached to the archive when a report only records their presence.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ArchiveHead {
    pub length: u64,
    pub etag: String,
    pub version: Option<String>,
    pub content_type: String,
    pub metadata: BTreeMap<String, String>,
    pub checksum_type: Option<String>,
    pub checksum_sha256: Option<String>,
}

/// Raw authenticated GET. The wire bytes, not a JSON reconstruction, are the
/// value used for version comparisons, hashes and publication recovery.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Object {
    pub etag: String,
    pub bytes: Vec<u8>,
    pub version: Option<String>,
}

impl Object {
    pub(crate) fn validate(&self, limit: usize) -> Result<()> {
        etag(&self.etag)?;
        ensure!(
            self.bytes.len() <= limit && self.version.as_ref().is_none_or(|v| !v.is_empty()),
            "invalid or oversized object"
        );
        Ok(())
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Pair {
    pub epoch: u64,
    pub archive: Option<ArchiveHead>,
    pub checksum: Option<Object>,
}

impl Pair {
    pub fn classify(&self) -> Result<InventoryEntry> {
        use InventoryState::*;
        campaign(self.epoch)?;
        if let Some(object) = &self.checksum {
            object.validate(512)?;
        }
        let sha = self
            .checksum
            .as_ref()
            .and_then(|v| parse_checksum(self.epoch, &v.bytes).ok());
        let metadata = self
            .archive
            .as_ref()
            .and_then(|v| v.metadata.get("sha256"))
            .cloned();
        let row = InventoryEntry {
            epoch: self.epoch,
            state: match (&self.archive, &self.checksum, &sha) {
                (None, None, _) => Missing,
                (Some(_), None, _) => ArchiveOnly,
                (None, Some(_), _) => SidecarOnly,
                (Some(_), Some(_), None) => InvalidSidecar,
                (_, _, Some(d)) if metadata.as_ref().is_some_and(|v| v != d) => MetadataMismatch,
                _ => ReadyPair,
            },
            archive_length: self.archive.as_ref().map(|a| a.length),
            archive_etag: self.archive.as_ref().map(|a| a.etag.clone()),
            archive_metadata_sha256: metadata,
            sidecar_sha256: sha,
            native_composite_sha256: self
                .archive
                .as_ref()
                .is_some_and(|a| a.checksum_sha256.is_some()),
        };
        row.validate()?;
        Ok(row)
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum Verification {
    Unproved,
    Checking,
    CommitPending,
    ReceiptPending,
    FullyVerified,
    Disputed,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum LiveMetadata {
    Absent,
    WritePending,
    Current,
    RetirePending,
    Conflict,
}

/// A canonical checksum beside its archive marks a verified delivery. Only
/// the original operation can earn a new landing or supply boundary evidence.
pub fn reconcile_inventory(
    row: &InventoryEntry,
    previous: Option<&InventoryEntry>,
    verified: bool,
) -> Result<Verification> {
    row.validate()?;
    if let Some(old) = previous {
        old.validate()?;
        ensure!(row.epoch == old.epoch, "wrong prior epoch");
        if (old.state == InventoryState::ReadyPair && old != row)
            || (old.archive_etag.is_some()
                && (old.archive_etag != row.archive_etag
                    || old.archive_length != row.archive_length
                    || old.archive_metadata_sha256 != row.archive_metadata_sha256
                    || old.native_composite_sha256 != row.native_composite_sha256))
        {
            return Ok(Verification::Disputed);
        }
    }
    if verified && previous.is_none_or(|p| p.state != InventoryState::ReadyPair) {
        bail!("verified landing requires prior ready identity");
    }
    Ok(match row.state {
        InventoryState::ReadyPair => Verification::FullyVerified,
        InventoryState::Missing | InventoryState::ArchiveOnly => Verification::Unproved,
        _ => Verification::Disputed,
    })
}
