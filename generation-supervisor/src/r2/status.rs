use super::*;
use anyhow::bail;
use chrono::{DateTime, Datelike, Duration, NaiveDateTime, SecondsFormat, Utc};
use serde_json::Value;
use std::collections::BTreeMap;

pub const STATUS_LIMIT: usize = 16 * 1024;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum StatusPhase {
    Verification,
    Replay,
    Upload,
    Readback,
}

impl StatusPhase {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::Verification => "verification",
            Self::Replay => "replay",
            Self::Upload => "upload",
            Self::Readback => "readback",
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct EpochStatus {
    pub epoch: u64,
    pub jet_size_bytes: u64,
    pub elapsed_execution_millis: u64,
    pub estimated_remaining_millis: u64,
    pub sampled_at_utc: String,
    pub phase: StatusPhase,
}

fn timestamp(value: &str) -> Result<DateTime<Utc>> {
    let date = NaiveDateTime::parse_from_str(value, "%Y-%m-%dT%H:%M:%SZ")?.and_utc();
    ensure!(
        (1..=9999).contains(&date.year())
            && date.timestamp_subsec_nanos() == 0
            && value == date.to_rfc3339_opts(SecondsFormat::Secs, true),
        "noncanonical UTC timestamp"
    );
    Ok(date)
}
impl EpochStatus {
    /// Never use PUT time to refresh an old prediction. The precise sample
    /// determines elapsed time, the public truncated sample anchors the ETA.
    pub fn measured(
        epoch: u64,
        jet_size_bytes: u64,
        origin: DateTime<Utc>,
        sample: DateTime<Utc>,
        predicted: DateTime<Utc>,
        phase: StatusPhase,
    ) -> Result<Self> {
        ensure!(
            origin <= sample && predicted > sample,
            "invalid origin or elapsed landing prediction"
        );
        let sampled_at_utc = sample.to_rfc3339_opts(SecondsFormat::Secs, true);
        let delta = predicted - timestamp(&sampled_at_utc)?;
        let floor = delta.num_milliseconds();
        let status = Self {
            epoch,
            jet_size_bytes,
            elapsed_execution_millis: (sample - origin).num_milliseconds().try_into()?,
            estimated_remaining_millis: u64::try_from(floor)?
                + u64::from(delta > Duration::milliseconds(floor)),
            sampled_at_utc,
            phase,
        };
        status.validate(epoch, false)?;
        Ok(status)
    }

    pub fn validate(&self, epoch: u64, committed: bool) -> Result<()> {
        campaign(epoch)?;
        ensure!(self.epoch == epoch, "status epoch mismatch");
        ensure!(
            committed || self.estimated_remaining_millis > 0,
            "zero time remaining before commit"
        );
        let sample = timestamp(&self.sampled_at_utc)?;
        let elapsed = Duration::try_milliseconds(self.elapsed_execution_millis.try_into()?)
            .context("elapsed time overflow")?;
        ensure!(
            sample
                .checked_sub_signed(elapsed)
                .is_some_and(|t| t.year() > 0),
            "elapsed time underflow"
        );
        self.landing()?;
        Ok(())
    }
    pub fn landing(&self) -> Result<DateTime<Utc>> {
        let millis = Duration::try_milliseconds(self.estimated_remaining_millis.try_into()?)
            .context("ETA overflow")?;
        timestamp(&self.sampled_at_utc)?
            .checked_add_signed(millis)
            .filter(|t| t.year() <= 9999)
            .context("unrepresentable ETA")
    }
    pub fn encode(&self) -> Result<Vec<u8>> {
        self.validate(self.epoch, false)?;
        let mut bytes = serde_json::to_vec_pretty(self)?;
        bytes.push(b'\n');
        ensure!(bytes.len() <= STATUS_LIMIT, "oversized status");
        Ok(bytes)
    }
    pub fn decode(epoch: u64, bytes: &[u8], committed: bool) -> Result<Self> {
        ensure!(bytes.len() <= STATUS_LIMIT, "oversized status");
        // Deserializing the struct directly is intentional. A Value round
        // trip silently drops duplicate fields, including duplicate epochs.
        let status: Self = serde_json::from_slice(bytes)?;
        status.validate(epoch, committed)?;
        Ok(status)
    }
}

/// Describes what the attempt is entitled to measure. A staged cohort must
/// supply its own private directory rather than the final import location.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum Output {
    Uncreated,
    Growing {
        device: u64,
        inode: u64,
    },
    Sealed {
        device: u64,
        inode: u64,
        length: u64,
    },
}

pub fn measure_output(directory: &Path, epoch: u64, expected: Output) -> Result<u64> {
    absolute(directory)?;
    ensure!(
        directory.canonicalize()? == directory,
        "aliased output directory"
    );
    let parent = File::options()
        .read(true)
        .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
        .open(directory)?;
    let m = parent.metadata()?;
    ensure!(m.mode() & 0o022 == 0, "unsafe output directory");
    let path = directory.join(archive_key(epoch)?);
    let result = if expected == Output::Uncreated {
        match path.symlink_metadata() {
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => 0,
            Err(e) => return Err(e.into()),
            Ok(_) => bail!("unknown archive already exists"),
        }
    } else {
        let file = open_file(&path)?;
        let meta = file.metadata()?;
        match expected {
            Output::Growing { device, inode } => ensure!(
                (meta.dev(), meta.ino()) == (device, inode),
                "replaced growing archive"
            ),
            Output::Sealed {
                device,
                inode,
                length,
            } => ensure!(
                (meta.dev(), meta.ino(), meta.len()) == (device, inode, length)
                    && stamp(&meta) == stamp(&file.metadata()?),
                "sealed output changed"
            ),
            Output::Uncreated => unreachable!(),
        }
        let after = path.symlink_metadata()?;
        ensure!(
            after.nlink() == 1
                && after.is_file()
                && (after.dev(), after.ino()) == (meta.dev(), meta.ino())
                && after.len() >= meta.len()
                && (matches!(expected, Output::Growing { .. }) || stamp(&after) == stamp(&meta)),
            "output changed identity"
        );
        meta.len()
    };
    let after = directory.symlink_metadata()?;
    ensure!(
        after.is_dir() && (after.dev(), after.ino()) == (m.dev(), m.ino()),
        "attempt directory replaced"
    );
    Ok(result)
}

/// Only a view for dashboard comparison. Native status-inspect loses raw JSON
/// bytes, so these objects may not serve as ownership or version evidence.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct InspectedStatus {
    pub key: String,
    pub etag: Option<String>,
    pub payload: Option<EpochStatus>,
}

pub fn parse_status_batch(bytes: &[u8], epochs: &[u64]) -> Result<Vec<InspectedStatus>> {
    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    struct Batch {
        bucket: String,
        objects: Vec<InspectedStatus>,
        r2_mutations: bool,
    }
    ensure!(
        bytes.len() <= 1024 * 1024
            && (1..=16).contains(&epochs.len())
            && epochs.windows(2).all(|w| w[0] < w[1]),
        "invalid status batch"
    );
    let batch: Batch = serde_json::from_slice(bytes)?;
    ensure!(
        batch.bucket == BUCKET && !batch.r2_mutations && batch.objects.len() == epochs.len(),
        "partial or wrong status batch"
    );
    let raw: Value = serde_json::from_slice(bytes)?;
    for (i, (row, &epoch)) in batch.objects.iter().zip(epochs).enumerate() {
        ensure!(
            row.key == status_key(epoch)? && raw["objects"][i].get("payload").is_some(),
            "missing or reordered status object"
        );
        match (&row.etag, &row.payload) {
            (Some(tag), Some(status)) => {
                etag(tag)?;
                status.validate(epoch, true)?;
            }
            (None, None) if raw["objects"][i].get("etag").is_none() => {}
            _ => bail!("uncertain status absence"),
        }
    }
    Ok(batch.objects)
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct StatusAudit {
    pub epoch: u64,
    pub inventory: InventoryState,
    pub status: Option<EpochStatus>,
    pub action: StatusAction,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum StatusAction {
    Absent,
    Initial,
    Refresh,
    ReconcilePair,
    ProveInactive,
    Conflict,
}

/// Audit all keys at the same accepted cut, including idle and cohort members.
/// An observed report alone never transfers ownership or permits retirement.
pub fn audit_statuses(
    report: &InventoryReport,
    batches: &[Vec<InspectedStatus>],
    claimed: &std::collections::BTreeSet<u64>,
) -> Result<Vec<StatusAudit>> {
    audit_statuses_for(FIRST, LAST, report, batches, claimed)
}

pub fn audit_statuses_for(
    first: u64,
    last: u64,
    report: &InventoryReport,
    batches: &[Vec<InspectedStatus>],
    claimed: &std::collections::BTreeSet<u64>,
) -> Result<Vec<StatusAudit>> {
    report.validate(first, last)?;
    ensure!(
        claimed.iter().all(|n| (first..=last).contains(n)),
        "outside campaign"
    );
    for n in claimed {
        campaign(*n)?;
    }
    let rows = batches.iter().flatten().collect::<Vec<_>>();
    ensure!(
        rows.len() == report.entries.len(),
        "incomplete status cycle"
    );
    report
        .entries
        .iter()
        .zip(rows)
        .map(|(entry, row)| {
            let epoch = entry.epoch;
            ensure!(
                row.key == status_key(epoch)? && row.etag.is_some() == row.payload.is_some(),
                "incomplete status cycle"
            );
            if let Some(tag) = &row.etag {
                etag(tag)?;
            }
            let action = match entry.state {
                InventoryState::ReadyPair => StatusAction::ReconcilePair,
                InventoryState::Missing | InventoryState::ArchiveOnly => {
                    match (claimed.contains(&epoch), &row.payload) {
                        (_, Some(s)) if s.validate(epoch, false).is_err() => StatusAction::Conflict,
                        (true, Some(_)) => StatusAction::Refresh,
                        (true, None) => StatusAction::Initial,
                        (false, Some(_)) => StatusAction::ProveInactive,
                        (false, None) => StatusAction::Absent,
                    }
                }
                _ => StatusAction::Conflict,
            };
            Ok(StatusAudit {
                epoch,
                inventory: entry.state,
                status: row.payload.clone(),
                action,
            })
        })
        .collect()
}

/// Imported historical publication plus the *original* observed raw bytes.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct OwnedStatus {
    pub epoch: u64,
    pub object: Object,
    pub owner: String,
    pub receipt: Bound,
}

impl OwnedStatus {
    pub fn validated(&self) -> Result<EpochStatus> {
        self.object.validate(STATUS_LIMIT)?;
        let status = EpochStatus::decode(self.epoch, &self.object.bytes, true)?;
        let raw = self.receipt.read()?;
        let r: Value = serde_json::from_slice(&raw)?;
        ensure!(
            r["epoch"] == self.epoch
                && r["key"] == status_key(self.epoch)?
                && !self.owner.is_empty(),
            "wrong owned receipt"
        );
        match r["schema"].as_str() {
            Some("jetstreamer-horizon-r2-status-authenticated-publication-receipt-v1")
            | Some("jetstreamer-horizon-r2-status-authenticated-pipeline-publication-receipt-v1") =>
            {
                ensure!(
                    r["bucket"] == BUCKET
                        && r["authenticated_readback"] == true
                        && r["object_etag"] == self.object.etag
                        && r["status"] == serde_json::to_value(&status)?
                        && self.object.bytes == status.encode()?
                        && r["verified_unix_seconds"].as_u64().is_some_and(|x| x > 0),
                    "invalid native status proof"
                );
                let observer = Bound {
                    path: r["observer_receipt"]
                        .as_str()
                        .context("observer path")?
                        .into(),
                    sha256: r["observer_receipt_sha256"]
                        .as_str()
                        .context("observer digest")?
                        .into(),
                };
                observer.verify()?;
                if r["schema"]
                    == "jetstreamer-horizon-r2-status-authenticated-pipeline-publication-receipt-v1"
                {
                    let binding = &r["pipeline_binding"];
                    ensure!(
                        r["controller_invocation_id"] == ""
                            && r["producer_invocation_id"] == ""
                            && binding["invocation_id"] == self.owner
                            && lower_hex(&self.owner, 32)
                            && binding["origin_invocation_id"]
                                .as_str()
                                .is_some_and(|s| lower_hex(s, 32))
                            && binding["expected_exec_start"]
                                .as_str()
                                .is_some_and(|s| s.starts_with("{ path=")),
                        "invalid pipeline binding"
                    );
                    for key in ["fleet", "model"] {
                        Bound {
                            path: binding[format!("{key}_path")]
                                .as_str()
                                .context("binding path")?
                                .into(),
                            sha256: binding[format!("{key}_sha256")]
                                .as_str()
                                .context("binding digest")?
                                .into(),
                        }
                        .verify()?;
                    }
                    let phase = binding["claim_phase"].as_str();
                    ensure!(
                        match phase {
                            Some("upload-readback") => status.phase != StatusPhase::Replay,
                            Some(
                                "full-verification"
                                | "plugin-verification"
                                | "private-cold-snapshot-verification"
                                | "private-warmup-reproduction"
                                | "local-publication"
                                | "producer-finalization"
                                | "controller-import-handoff",
                            ) => status.phase == StatusPhase::Verification,
                            _ => false,
                        },
                        "wrong pipeline phase"
                    );
                } else {
                    ensure!(
                        r["producer_invocation_id"] == self.owner
                            && lower_hex(&self.owner, 32)
                            && r["controller_invocation_id"]
                                .as_str()
                                .is_some_and(|s| lower_hex(s, 32))
                            && r.get("pipeline_binding").is_none(),
                        "invalid native binding"
                    );
                }
            }
            Some("horizon-status-only-correction-completion-v1") => {
                // A legacy correction has no invocation field. Bind ownership
                // to the exact trusted correction reference until a proven handoff.
                ensure!(
                    self.owner == self.receipt.sha256
                        && r["after_sha256"] == digest(&self.object.bytes)
                        && r["before_sha256"]
                            .as_str()
                            .is_some_and(|s| lower_hex(s, 64))
                        && r["conditional_header"] == "If-Match"
                        && r["authenticated_exact_byte_readback"] == true
                        && r["archive_or_sidecar_mutation"] == false
                        && r["sampled_at_utc"] == status.sampled_at_utc
                        && r["phase"] == status.phase.as_str()
                        && r["after_etag"] == format!("\"{}\"", self.object.etag),
                    "invalid fallback proof"
                );
                let tag = r["before_etag"].as_str().context("missing prior tag")?;
                etag(
                    tag.strip_prefix('"')
                        .and_then(|s| s.strip_suffix('"'))
                        .context("unquoted prior tag")?,
                )?;
            }
            Some("generation-supervisor-status-publication-v1") => {
                ensure!(
                    r["bucket"] == BUCKET
                        && r["owner"] == self.owner
                        && r["object"] == serde_json::to_value(&self.object)?
                        && r["readback_sha256"] == digest(&self.object.bytes)
                        && r["authenticated_readback"] == true,
                    "invalid publication proof"
                );
            }
            _ => bail!("unknown status publication format"),
        }
        Ok(status)
    }
}

pub fn latest_owned(epoch: u64, owned: &[OwnedStatus]) -> Result<Option<&OwnedStatus>> {
    let mut times = BTreeMap::new();
    for receipt in owned {
        ensure!(receipt.epoch == epoch, "foreign status");
        let status = receipt.validated()?;
        if let Some(prior) = times.insert(status.sampled_at_utc, receipt) {
            ensure!(
                prior.owner == receipt.owner && prior.object == receipt.object,
                "equal-time status conflict"
            );
        }
    }
    Ok(times.last_key_value().map(|(_, r)| *r))
}
