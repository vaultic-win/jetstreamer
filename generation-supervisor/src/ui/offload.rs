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
}

// The scratch manifest is itself a transfer object. ETags acknowledge uploads,
// while the current lease's checks acknowledge readback. Neither counts bytes.
pub(super) fn counts(
    c: &rusqlite::Connection,
    storage: &[StorageSummary],
    generation: Option<i64>,
) -> Result<BTreeMap<uuid::Uuid, Counts>> {
    let mut out = BTreeMap::new();
    // A read-only view can attach before the first upgraded controller.
    let mut query = c.prepare(if crate::storage::has_readback_column(c)? {
        "SELECT count(*), count(etag),
           count(CASE WHEN verified=? AND etag IS NOT NULL THEN 1 END),
           count(absent_at) FROM storage_objects WHERE set_id=?"
    } else {
        "SELECT count(*), count(etag), 0, count(absent_at) FROM storage_objects WHERE set_id=?2"
    })?;
    for item in storage.iter().filter(|s| {
        matches!(
            s.phase,
            CopyPhase::Uploading | CopyPhase::Verifying | CopyPhase::Deleting
        )
    }) {
        if let Some(set) = item.scratch_set {
            let progress =
                query.query_row(rusqlite::params![generation, set.to_string()], |r| {
                    Ok(Counts {
                        total: r.get(0)?,
                        uploaded: r.get(1)?,
                        verified: r.get(2)?,
                        removed: r.get(3)?,
                    })
                })?;
            out.insert(set, progress);
        }
    }
    Ok(out)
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
        let done = match s.phase {
            CopyPhase::Uploading => counts.uploaded,
            CopyPhase::Verifying => counts.verified,
            CopyPhase::Deleting => counts.removed,
            _ => return None,
        };
        let p = 100. * done as f64 / counts.total as f64;
        let units = format!("{done}/{} objects", counts.total);
        let label = format!("{:>6} {units}", pct(p));
        let n = width.saturating_sub(label.len() + 1).min(24);
        Some(if n >= 3 {
            format!("{} {label}", meter(p, n))
        } else if width >= label.len() {
            label
        } else {
            units
        })
    }

    pub(super) fn transfers(&self, width: usize) -> Vec<Item> {
        let mut rows: Vec<_> = self
            .storage
            .iter()
            .filter_map(|s| self.transfer(s).map(|t| (s, t)))
            .collect();
        rows.sort_by_key(|(s, t)| (t.group(), matches!(t, Transfer::Queued), s.epoch, s.id));
        rows.into_iter()
            .map(|(s, t)| {
                let age = duration(s.age_secs.min(i64::MAX as u64) as i64);
                let kind = format!("{:?}", s.kind);
                let mut line = format!(
                    "{:>5}  {:<10} {:<9} {:>8}",
                    s.epoch,
                    t.tag(),
                    kind,
                    size(s.bytes)
                );
                if let Some(progress) =
                    self.object_progress(s, width.saturating_sub(line.len() + 2))
                {
                    line.push_str(&format!("  {progress}"));
                } else if width >= 54 {
                    line.push_str(&format!("  updated {age} ago"));
                }
                let mut detail = vec![
                    format!("Epoch {}   R2 · {}   {kind}", s.epoch, t.tag()),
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
