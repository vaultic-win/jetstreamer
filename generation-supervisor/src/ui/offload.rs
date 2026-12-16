//! Distinguish the artifact journal from admission policy. An epoch can have
//! a local worker and an independent parked archive, or several scratch sets.
use super::*;
use storage::Phase as CopyPhase;

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub(super) enum Group {
    Server,
    External,
    Transfer,
    Remote,
    Queue,
    Other,
}
impl Group {
    pub(super) fn title(self) -> &'static str {
        match self {
            Self::Server => "On server",
            Self::External => "Remote workers",
            Self::Transfer => "R2 transfers",
            Self::Remote => "Offloaded · R2",
            Self::Queue => "Waiting & repair",
            Self::Other => "",
        }
    }
}

fn transfer_columns(
    width: usize,
    epoch: &str,
    state: &str,
    kind: &str,
    size: &str,
    timing: &str,
) -> String {
    if width < 57 {
        format!("{epoch:<3} {state:<10}  {timing}")
    } else {
        format!("{epoch:<5}  {state:<10} {kind:<9} {size:<8} {timing}")
    }
}

pub(super) fn heading(width: usize) -> String {
    let timing = if width < 90 {
        "Age / ETA / Progress"
    } else {
        "Elapsed / ETA / Progress"
    };
    clip(
        &transfer_columns(
            width,
            if width < 57 { "Ep" } else { "Epoch" },
            "State",
            "Artifact",
            "Size",
            timing,
        ),
        width,
    )
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Transfer {
    Queued,
    Reserved,
    Uploading,
    Verifying,
    Parked,
    Evicting,
    Remote,
    AwaitRestore,
    Restoring,
    Installing,
    Confirming,
    Cleanup,
}
impl Transfer {
    fn tag(self) -> &'static str {
        match self {
            Self::Queued => "Queued",
            Self::Reserved => "Reserved",
            Self::Uploading => "Uploading",
            Self::Verifying => "Verifying",
            Self::Parked => "Verified",
            Self::Evicting => "Evicting",
            Self::Remote => "Offloaded",
            Self::AwaitRestore => "Return due",
            Self::Restoring => "Restoring",
            Self::Installing => "Installing",
            Self::Confirming => "Confirming",
            Self::Cleanup => "R2 cleanup",
        }
    }

    fn group(self) -> Group {
        match self {
            Self::Remote | Self::AwaitRestore => Group::Remote,
            _ => Group::Transfer,
        }
    }
}

#[derive(Default, Debug)]
pub(super) struct Counts {
    total: u64,
    uploaded: u64,
    verified: u64,
    removed: u64,
    total_bytes: Option<u64>,
    uploaded_bytes: u64,
    verified_bytes: u64,
    downloaded: u64,
    downloaded_bytes: u64,
    stage_start: Option<i64>,
    // The first observed batch is a baseline, never a rate sample.
    samples: BTreeMap<i64, u64>,
}

// Include the manifest in the transfer size. ETags acknowledge completed
// uploads and current-generation checks acknowledge completed readbacks.
pub(super) fn counts(
    c: &rusqlite::Connection,
    storage: &[StorageSummary],
    generation: Option<i64>,
) -> Result<BTreeMap<uuid::Uuid, Counts>> {
    let mut out = BTreeMap::new();
    // A read-only view may attach before either journal migration. A single
    // unknown length also makes the whole set unsuitable for byte progress.
    let schema = c.prepare("SELECT * FROM storage_objects LIMIT 0")?;
    let checked = if schema.column_index("verified").is_ok() {
        "verified = ?1 AND etag IS NOT NULL"
    } else {
        "0"
    };
    let length = if schema.column_index("bytes").is_ok() {
        "CASE WHEN typeof(bytes) = 'integer' AND bytes >= 0 THEN bytes END"
    } else {
        "NULL"
    };
    let column = |name: &'static str| {
        if schema.column_index(name).is_ok() {
            name
        } else {
            "NULL"
        }
    };
    let upload = column("uploaded_at");
    let verify = column("verified_at");
    let download = column("downloaded_at");
    let mut query = c.prepare(&format!(
        "SELECT {length}, etag IS NOT NULL, coalesce({checked},0), absent_at, {upload}, {verify}, {download}
         FROM storage_objects WHERE set_id = ?2"
    ))?;
    let mut start = if c.table_exists(None, "storage_journal")? {
        Some(c.prepare("SELECT max(at) FROM storage_journal WHERE id=? AND event IN
            ('reserved immutable objects','verify all remote bytes','restore intent','conditional cleanup authority')")?)
    } else {
        None
    };
    for item in storage {
        let Some(set) = item.scratch_set else {
            continue;
        };
        if !matches!(
            item.phase,
            CopyPhase::Uploading
                | CopyPhase::Verifying
                | CopyPhase::Restoring
                | CopyPhase::Deleting
        ) {
            continue;
        }
        let mut progress = Counts {
            total_bytes: Some(0),
            ..Counts::default()
        };
        if let Some(start) = &mut start {
            progress.stage_start = start.query_row([item.id.to_string()], |r| r.get(0))?;
        }
        let mut rows = query.query(rusqlite::params![generation, set.to_string()])?;
        while let Some(row) = rows.next()? {
            let bytes = row.get::<_, Option<u64>>(0)?;
            let n = bytes.unwrap_or_default();
            progress.total += 1;
            progress.total_bytes = progress
                .total_bytes
                .zip(bytes)
                .and_then(|(sum, n)| sum.checked_add(n));
            let uploaded: bool = row.get(1)?;
            let verified: bool = row.get(2)?;
            let removed: Option<i64> = row.get(3)?;
            let downloaded: Option<i64> = row.get(6)?;
            if uploaded {
                progress.uploaded += 1;
                progress.uploaded_bytes += n;
            }
            if verified {
                progress.verified += 1;
                progress.verified_bytes += n;
            }
            if downloaded.is_some() {
                progress.downloaded += 1;
                progress.downloaded_bytes += n;
            }
            progress.removed += u64::from(removed.is_some());
            let stamp = match item.phase {
                CopyPhase::Uploading if uploaded => row.get(4)?,
                CopyPhase::Verifying if verified => row.get(5)?,
                CopyPhase::Restoring => downloaded,
                CopyPhase::Deleting => removed,
                _ => None,
            };
            if let Some(t) = stamp {
                *progress.samples.entry(t).or_default() += if item.phase == CopyPhase::Deleting {
                    1
                } else {
                    n
                };
            }
        }
        out.insert(set, progress);
    }
    Ok(out)
}

impl Counts {
    fn eta(&self, phase: CopyPhase, at: i64) -> Option<i64> {
        let remaining = match phase {
            CopyPhase::Uploading => self.total_bytes?.checked_sub(self.uploaded_bytes)?,
            CopyPhase::Verifying => self.total_bytes?.checked_sub(self.verified_bytes)?,
            CopyPhase::Restoring => self.total_bytes?.checked_sub(self.downloaded_bytes)?,
            CopyPhase::Deleting => self.total.checked_sub(self.removed)?,
            _ => return None,
        };
        let mut samples = self.samples.range(at.saturating_sub(300)..=at);
        let (&first, _) = samples.next()?;
        let (&last, _) = self.samples.last_key_value()?;
        let units: u64 = samples.map(|(_, v)| v).sum();
        if units == 0
            || remaining == 0
            || last <= first
            || !(0..=90).contains(&at.saturating_sub(last))
        {
            return None;
        }
        let secs = (remaining as u128 * (last - first) as u128).div_ceil(units as u128);
        i64::try_from(secs).ok()
    }
}

impl View {
    fn transfer(&self, s: &StorageSummary) -> Option<Transfer> {
        use CopyPhase::*;
        let proposed =
            &self.routes["lane_policy"][s.epoch.to_string()]["artifacts"][s.id.to_string()];
        let current = self.routes["at"]
            .as_i64()
            .is_some_and(|t| (0..=70).contains(&self.at.saturating_sub(t)))
            && self.routes["storage_mode"]["valid_until"]
                .as_i64()
                .is_some_and(|expiry| expiry > self.at)
            && self.routes["storage_mode"]["paused"] == false
            && serde_json::from_value::<CopyPhase>(proposed["phase"].clone()).ok() == Some(s.phase);
        Some(match s.phase {
            Retained | Cleared if current && proposed["state"] == "offload_queued" => {
                Transfer::Queued
            }
            Reserved => Transfer::Reserved,
            Uploading => Transfer::Uploading,
            Verifying => Transfer::Verifying,
            Parked => Transfer::Parked,
            Evicting => Transfer::Evicting,
            RemoteOnly if current && proposed["state"] == "restore_queued" => {
                Transfer::AwaitRestore
            }
            RemoteOnly => Transfer::Remote,
            Restoring => Transfer::Restoring,
            Installing => Transfer::Installing,
            Restored => Transfer::Confirming,
            DeletePending | Deleting => Transfer::Cleanup,
            _ => return None,
        })
    }

    pub(super) fn object_progress(&self, s: &StorageSummary, width: usize) -> Option<String> {
        let counts = self.transfer_counts.get(&s.scratch_set?)?;
        if counts.total == 0 {
            return None;
        }
        let (done, bytes) = match s.phase {
            CopyPhase::Uploading => (counts.uploaded, Some(counts.uploaded_bytes)),
            CopyPhase::Verifying => (counts.verified, Some(counts.verified_bytes)),
            CopyPhase::Deleting => (counts.removed, None),
            CopyPhase::Restoring if counts.downloaded > 0 => {
                (counts.downloaded, Some(counts.downloaded_bytes))
            }
            _ => return None,
        };
        let objects = format!("{}/{} objects", grouped(done), grouped(counts.total));
        let (p, label) =
            if let Some((bytes, total)) = bytes.zip(counts.total_bytes).filter(|&(_, n)| n > 0) {
                let p = 100. * bytes as f64 / total as f64;
                let mut label = format!("{:>6} {}/{}", pct(p), size(bytes), size(total));
                if label.len() + 2 + objects.len() <= width {
                    label.push_str(&format!("  {objects}"));
                } else if label.len() > width {
                    label = pct(p);
                }
                (p, label)
            } else {
                let p = 100. * done as f64 / counts.total as f64;
                let label = if width >= objects.len() + 7 {
                    format!("{:>6} {objects}", pct(p))
                } else if width >= objects.len() {
                    objects
                } else {
                    format!("{}/{} obj", grouped(done), grouped(counts.total))
                };
                (p, label)
            };
        let n = width.saturating_sub(label.len() + 1).min(24);
        Some(if n >= 3 {
            format!("{} {label}", meter(p, n))
        } else {
            label
        })
    }

    pub(super) fn transfers(&self, width: usize) -> Vec<Item> {
        let mut rows: Vec<_> = self
            .storage
            .iter()
            .filter(|s| self.includes_epoch(s.epoch))
            .filter_map(|s| self.transfer(s).map(|t| (s, t)))
            .collect();
        rows.sort_by_key(|(s, t)| (t.group(), matches!(t, Transfer::Queued), s.epoch, s.id));
        rows.into_iter()
            .map(|(s, t)| {
                let age = duration(s.age_secs.min(i64::MAX as u64) as i64);
                let kind = format!("{:?}", s.kind);
                let counts = s.scratch_set.and_then(|id| self.transfer_counts.get(&id));
                let elapsed = match t {
                    Transfer::Queued | Transfer::AwaitRestore => "—".into(),
                    _ => counts
                        .and_then(|c| c.stage_start)
                        .filter(|t| *t <= self.at)
                        .map_or_else(|| age.clone(), |t| duration(self.at - t)),
                };
                let eta = counts
                    .filter(|_| !self.stale())
                    .and_then(|c| c.eta(s.phase, self.at))
                    .map_or_else(|| "—".into(), duration);
                let timing = if width >= 90 {
                    format!("Elapsed {elapsed}  ETA {eta}")
                } else {
                    let short = |s: &str| s.split_whitespace().next().unwrap_or("—").to_string();
                    format!("Age {} ETA {}", short(&elapsed), short(&eta))
                };
                let mut line = transfer_columns(
                    width,
                    &s.epoch.to_string(),
                    t.tag(),
                    &kind,
                    &size(s.bytes),
                    &timing,
                );
                if let Some(progress) =
                    self.object_progress(s, width.saturating_sub(line.chars().count() + 2))
                {
                    line.push_str(&format!("  {progress}"));
                }
                let mut detail = vec![
                    format!("Epoch {}   R2 · {}   {kind}", s.epoch, t.tag()),
                    format!("Stage elapsed {elapsed}    ETA {eta}"),
                    format!("Artifact {}   {}   Updated {age} ago", s.id, size(s.bytes)),
                    format!("Storage   {:?}   {}", s.phase, label(&s.reason)),
                ];
                if let Some(progress) = self.object_progress(s, 64) {
                    detail.push(progress);
                }
                if let Some(e) = self.epochs.iter().find(|e| e.epoch == s.epoch) {
                    detail.extend(self.details(e));
                }
                Item {
                    bar: None,
                    group: t.group(),
                    key: format!("transfer:{}", s.id),
                    rows: vec![clip(&line, width)],
                    tint: match t {
                        Transfer::Remote => OK,
                        Transfer::Queued | Transfer::AwaitRestore => GOLD,
                        _ => AQUA,
                    },
                    detail,
                }
            })
            .collect()
    }

    pub(super) fn storage_lane(&self, e: &Epoch) -> bool {
        self.storage
            .iter()
            .any(|s| s.epoch == e.epoch && self.transfer(s).is_some())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn transfer_eta_uses_only_this_stage_and_fresh_distinct_samples() {
        let mut c = Counts {
            total: 10,
            removed: 3,
            total_bytes: Some(1000),
            uploaded_bytes: 800,
            verified_bytes: 500,
            downloaded_bytes: 200,
            samples: BTreeMap::from([(1, 99999), (350, 700)]),
            ..Counts::default()
        };
        assert_eq!(c.eta(CopyPhase::Uploading, 400), None);
        c.samples.insert(360, 100);
        assert_eq!(c.eta(CopyPhase::Uploading, 400), Some(20));
        assert_eq!(c.eta(CopyPhase::Verifying, 400), Some(50));
        assert_eq!(c.eta(CopyPhase::Restoring, 400), Some(80));
        assert_eq!(c.eta(CopyPhase::Restoring, 451), None);
        assert_eq!(c.eta(CopyPhase::Restoring, 359), None);
        assert_eq!(c.eta(CopyPhase::RemoteOnly, 400), None);
        c.uploaded_bytes = 1000;
        assert_eq!(c.eta(CopyPhase::Uploading, 400), None);
        c.total_bytes = None;
        assert_eq!(c.eta(CopyPhase::Verifying, 400), None);
        c.samples.insert(360, 2);
        assert_eq!(c.eta(CopyPhase::Deleting, 400), Some(35));
    }
}
