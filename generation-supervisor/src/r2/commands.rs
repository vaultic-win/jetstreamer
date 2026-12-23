//! Exact argv recipes for the qualified Rust engines. No shell, caller flags,
//! credentials, unbounded selection, retirement, or orphan repair route.
use super::*;

pub fn inventory_args(directory: &Path, first: u64, last: u64) -> Result<Vec<String>> {
    campaign(first)?;
    campaign(last)?;
    ensure!(
        first <= last && last - first < 1000,
        "reversed inventory range"
    );
    Ok(vec![
        "inventory".into(),
        absolute(directory)?.into(),
        "--epochs".into(),
        format!("{first}-{last}"),
    ])
}

pub fn status_inspect_args(first: u64, last: u64) -> Result<Vec<Vec<String>>> {
    campaign(first)?;
    campaign(last)?;
    ensure!(
        first <= last && last - first < 1000,
        "reversed status range"
    );
    Ok((first..=last)
        .collect::<Vec<_>>()
        .chunks(16)
        .map(|epochs| {
            let mut argv = vec!["status-inspect".into()];
            argv.extend(epochs.iter().map(u64::to_string));
            argv
        })
        .collect())
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Delivery {
    pub epoch: u64,
    pub directory: PathBuf,
    pub receipt_directory: PathBuf,
    pub reader_plan: Bound,
    pub part_size_mib: u64,
    pub concurrency: u64,
}

const DEFAULT_PART_MIB: u64 = 64;
const DEFAULT_CONCURRENCY: u64 = 8;
const MAX_ARCHIVE_BYTES: u64 = (5 << 40) - (5 << 30);

/// Choose (part size in MiB, concurrency) from the immutable archive length.
/// A staged retry must reproduce the original part boundaries and multipart ETag.
pub fn multipart_layout(archive_bytes: u64) -> Result<(u64, u64)> {
    ensure!(
        (1..=MAX_ARCHIVE_BYTES).contains(&archive_bytes),
        "archive length {archive_bytes} outside R2 multipart range 1..={MAX_ARCHIVE_BYTES}"
    );
    // Round up to whole MiB across at most 10,000 parts. Keep the original
    // 512 MiB payload budget unless even a single part needs more (up to 524 MiB).
    let part_size_mib = archive_bytes.div_ceil(10_000 << 20).max(DEFAULT_PART_MIB);
    let concurrency = (DEFAULT_PART_MIB * DEFAULT_CONCURRENCY / part_size_mib).max(1);
    Ok((part_size_mib, concurrency))
}

/// Default recipe for archives up to 625 GiB. Supervised deliveries use
/// `multipart_layout` and `Delivery::args` with the proven archive length.
/// Pass only to a publisher whose mutation authority is generation-fenced.
pub fn sync_args(
    epoch: u64,
    directory: &Path,
    receipts: &Path,
    reader_plan: &Path,
    reader_plan_sha256: &str,
) -> Result<Vec<String>> {
    Delivery {
        epoch,
        directory: directory.into(),
        receipt_directory: receipts.into(),
        reader_plan: Bound {
            path: reader_plan.into(),
            sha256: reader_plan_sha256.into(),
        },
        part_size_mib: DEFAULT_PART_MIB,
        concurrency: DEFAULT_CONCURRENCY,
    }
    .args(false)
}

impl Delivery {
    pub fn args(&self, verify_only: bool) -> Result<Vec<String>> {
        self.args_for_recovery(verify_only, false)
    }

    /// Build the normal supervised command, optionally enabling the explicit
    /// archive-only recovery overwrite. The overwrite flag is valid only for
    /// a sync, never for verify, and is never inferred from an existing ETag.
    pub fn args_for_recovery(
        &self,
        verify_only: bool,
        overwrite_existing: bool,
    ) -> Result<Vec<String>> {
        campaign(self.epoch)?;
        self.reader_plan.validate()?;
        ensure!(
            !verify_only || !overwrite_existing,
            "overwrite is invalid for verify"
        );
        ensure!(
            (5..=5120).contains(&self.part_size_mib) && (1..=64).contains(&self.concurrency),
            "outside uploader limits"
        );
        ensure!(
            !self.receipt_directory.starts_with(&self.directory)
                && !self.directory.starts_with(&self.receipt_directory),
            "overlapping archive and receipt directories"
        );
        let n = self.epoch;
        let mut args = vec![
            if verify_only { "verify" } else { "sync" }.into(),
            absolute(&self.directory)?.into(),
            "--epochs".into(),
            format!("{n}-{n}"),
            "--receipt-directory".into(),
            absolute(&self.receipt_directory)?.into(),
            "--current-reader-plan".into(),
            absolute(&self.reader_plan.path)?.into(),
            "--current-reader-plan-sha256".into(),
            self.reader_plan.sha256.clone(),
            "--part-size-mib".into(),
            self.part_size_mib.to_string(),
            "--concurrency".into(),
            self.concurrency.to_string(),
        ];
        if overwrite_existing {
            args.push("--overwrite-existing".into());
        }
        Ok(args)
    }
}

pub fn public_audit_args(
    epoch: u64,
    inventory: &Path,
    reports: &Path,
    parallelism: u32,
) -> Result<Vec<String>> {
    campaign(epoch)?;
    ensure!(
        (1..=256).contains(&parallelism),
        "invalid partition concurrency"
    );
    Ok(vec![
        format!("{epoch}:{epoch}"),
        PUBLIC_ORIGIN.into(),
        "--verify-only".into(),
        "--slot-ranges".into(),
        "--threads".into(),
        "256".into(),
        "--max-active-partitions".into(),
        parallelism.to_string(),
        "--archive-inventory".into(),
        absolute(inventory)?.into(),
        "--verification-report-dir".into(),
        absolute(reports)?.into(),
    ])
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct StatusPublication {
    pub directory: PathBuf,
    pub receipt_directory: PathBuf,
    pub observer: Bound,
    pub controller_invocation_id: String,
    pub producer_invocation_id: String,
    pub status: EpochStatus,
}

impl StatusPublication {
    pub fn args(&self) -> Result<Vec<String>> {
        let s = &self.status;
        let n = s.epoch;
        s.validate(n, false)?;
        self.observer.validate()?;
        ensure!(
            !self.receipt_directory.starts_with(&self.directory)
                && lower_hex(&self.controller_invocation_id, 32)
                && lower_hex(&self.producer_invocation_id, 32),
            "unsafe status binding"
        );
        Ok(vec![
            "status-publish".into(),
            absolute(&self.directory)?.into(),
            "--epochs".into(),
            format!("{n}-{n}"),
            "--receipt-directory".into(),
            absolute(&self.receipt_directory)?.into(),
            "--observer-receipt".into(),
            absolute(&self.observer.path)?.into(),
            "--observer-sha256".into(),
            self.observer.sha256.clone(),
            "--expected-controller-invocation-id".into(),
            self.controller_invocation_id.clone(),
            "--expected-producer-invocation-id".into(),
            self.producer_invocation_id.clone(),
            "--elapsed-execution-millis".into(),
            s.elapsed_execution_millis.to_string(),
            "--estimated-remaining-millis".into(),
            s.estimated_remaining_millis.to_string(),
            "--phase".into(),
            s.phase.as_str().into(),
        ])
    }
}

pub fn status_delete_args(
    epoch: u64,
    directory: &Path,
    receipts: &Path,
    archive_receipts: &Path,
    publication: &Bound,
) -> Result<Vec<String>> {
    campaign(epoch)?;
    publication.validate()?;
    ensure!(
        publication.path.parent() == Some(receipts)
            && !receipts.starts_with(directory)
            && !archive_receipts.starts_with(directory),
        "unsafe receipt scope"
    );
    Ok(vec![
        "status-delete".into(),
        absolute(directory)?.into(),
        "--epochs".into(),
        format!("{epoch}-{epoch}"),
        "--receipt-directory".into(),
        absolute(receipts)?.into(),
        "--archive-receipt-directory".into(),
        absolute(archive_receipts)?.into(),
        "--status-publication-receipt".into(),
        absolute(&publication.path)?.into(),
        "--status-publication-sha256".into(),
        publication.sha256.clone(),
    ])
}

pub fn fallback_preflight_args(
    ready: bool,
    plan: &Bound,
    engine_sha256: &str,
) -> Result<Vec<String>> {
    plan.validate()?;
    ensure!(lower_hex(engine_sha256, 64), "missing engine pin");
    Ok(vec![
        if ready {
            "status-delete-fallback-ready"
        } else {
            "status-delete-fallback-inactive"
        }
        .into(),
        absolute(&plan.path)?.into(),
        "--plan-sha256".into(),
        plan.sha256.clone(),
        "--self-sha256".into(),
        engine_sha256.into(),
        "--check-only".into(),
    ])
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn multipart_layout_preserves_existing_uploads_and_rejects_invalid_lengths() -> Result<()> {
        let old_limit = 625 << 30;
        assert_eq!(multipart_layout(1)?, (64, 8));
        assert_eq!(multipart_layout(old_limit)?, (64, 8));
        assert_eq!(multipart_layout(old_limit + 1)?, (65, 7));
        assert_eq!(multipart_layout(1 << 40)?, (105, 4));
        let limit = (5 << 40) - (5 << 30);
        assert_eq!(multipart_layout(limit)?, (524, 1));
        for invalid in [0, limit + 1, u64::MAX] {
            assert!(multipart_layout(invalid).is_err());
        }
        Ok(())
    }

    #[test]
    fn multipart_layout_uses_smallest_sufficient_parts_and_bounded_workers() -> Result<()> {
        for mib in 64u64..=524 {
            let first = if mib == 64 {
                1
            } else {
                ((mib - 1) << 20) * 10_000 + 1
            };
            let last = ((mib << 20) * 10_000).min(MAX_ARCHIVE_BYTES);
            for bytes in [first, last] {
                let (part, workers) = multipart_layout(bytes)?;
                assert_eq!(part, mib);
                assert!(bytes.div_ceil(part << 20) <= 10_000);
                assert!((1..=8).contains(&workers));
                assert!(part * workers <= 512 || (part > 512 && workers == 1));
                assert!(part * (workers + 1) > 512);
            }
        }
        Ok(())
    }
}
