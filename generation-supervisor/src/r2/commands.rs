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

/// This is the *only* mutation recipe for immutable objects. Pass it only
/// to a publisher whose mutation authority is externally generation-fenced.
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
        part_size_mib: 64,
        concurrency: 8,
    }
    .args(false)
}

impl Delivery {
    pub fn args(&self, verify_only: bool) -> Result<Vec<String>> {
        campaign(self.epoch)?;
        self.reader_plan.validate()?;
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
        Ok(vec![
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
        ])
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
