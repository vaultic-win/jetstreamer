//! The saved allocation scan covers the whole campaign. Artifact custody and
//! transfer progress still come from the separate storage journal.
use super::*;
use crate::accounting::Entry;

pub(super) const STALE_AFTER: i64 = 15 * 60;
const RETENTION: &str = "Idle agent scratch and proven drained diagnostic copies are disposable.";

// Inventory runs and registered artifacts share one header in the storage tab.
pub(super) fn columns(
    width: usize,
    epoch: &str,
    kind: &str,
    state: &str,
    bytes: &str,
    age_or_run: &str,
) -> String {
    if width >= 54 {
        format!("{epoch:<5}  {kind:<10} {state:<14} {bytes:<9}  {age_or_run}")
    } else {
        format!("{epoch:<3} {kind:<10} {bytes:<9} {state:<14} {age_or_run}")
    }
}

fn file_count(files: u64) -> String {
    match files {
        1 => "1 file".into(),
        n => format!("{} files", grouped(n)),
    }
}

fn run_id(entry: &Entry) -> String {
    if entry.kind == "diagnostic" {
        if let Ok(id) = uuid::Uuid::parse_str(&entry.id) {
            return id.to_string();
        }
    } else if !entry.id.is_empty()
        && entry.id.len() <= 72
        && entry
            .id
            .bytes()
            .all(|c| c.is_ascii_alphanumeric() || matches!(c, b'-' | b'_'))
    {
        return label(&entry.id);
    }
    "[withheld]".into()
}

impl View {
    pub(super) fn inventory_items(&self, width: usize) -> Vec<Item> {
        let Some(report) = &self.allocation else {
            return Vec::new();
        };
        let age = self.at.saturating_sub(report.finished);
        let valid_time = report.started > 0 && report.started <= report.finished && age >= 0;
        let stale = !valid_time || age > STALE_AFTER;
        let when = if valid_time {
            format!("{} ago", duration(age))
        } else {
            "age unknown".into()
        };
        let mut summary = format!("Inventory   {} allocated", size(report.bytes));
        if !report.complete {
            summary.push_str(" · partial");
        }
        if stale {
            summary.push_str(" · stale");
        }
        summary.push_str(&format!(" · {when}"));
        let mut detail = vec![
            summary.clone(),
            format!("Scan finished   {}", timestamp(report.finished)),
            "Registered artifacts are included in the scan. Check each artifact's release gate separately.".into(),
            RETENTION.into(),
        ];
        let mut groups = BTreeMap::<&str, (u64, u64)>::new();
        let mut runs = vec![];
        for entry in &report.entries {
            let kind = match entry.kind.as_str() {
                "diagnostic" => "Diagnostic",
                "agent" => "Agent",
                "operation" => "Operation",
                "attempt" => "Attempt",
                "status" => "Status",
                "state" => "State",
                "artifact" => "Artifact",
                "unassigned" => "Unassigned",
                "repair" => "Repair",
                "staging" => "Staging",
                _ => "Other",
            };
            let (bytes, files) = groups.entry(kind).or_default();
            *bytes = bytes.saturating_add(entry.bytes);
            *files = files.saturating_add(entry.files);
            if matches!(entry.kind.as_str(), "diagnostic" | "agent") {
                runs.push((entry, kind));
            }
        }
        for (kind, (bytes, files)) in groups {
            detail.push(format!("{kind}   {}   {}", size(bytes), file_count(files)));
        }
        let mut rows = wrap(&summary, width);
        if !runs.is_empty() {
            rows.push(clip(RETENTION, width));
        }
        let mut items = vec![Item {
            bar: None,
            group: Group::Other,
            key: "inventory".into(),
            rows,
            tint: if stale || !report.complete {
                GOLD
            } else {
                AQUA
            },
            detail,
        }];
        // Preserve every run, including older diagnostics for the same epoch.
        runs.sort_by_key(|(entry, _)| std::cmp::Reverse(entry.bytes));
        for (entry, kind) in runs {
            let id = run_id(entry);
            let status = match entry.status.as_str() {
                "active" | "drained" | "interrupted" | "unconfirmed" | "orphan" | "retained"
                | "unbound" | "missing" | "retired" | "legacy hold" | "reappeared" | "removing"
                | "pending" => entry.status.as_str(),
                _ => "unknown",
            };
            let epoch = entry.epoch.map_or_else(|| "—".into(), |n| n.to_string());
            let bytes = size(entry.bytes);
            let row = columns(width, &epoch, kind, status, &bytes, &id);
            items.push(Item {
                bar: None,
                group: Group::Other,
                key: format!("inventory:{kind}:{epoch}:{}", state::sha(&entry.id)),
                rows: vec![clip(&row, width)],
                tint: TEXT,
                detail: vec![
                    format!("{kind}   Epoch {epoch}   {id}"),
                    format!(
                        "At scan   {status}   {} bytes allocated   {}",
                        grouped(entry.bytes),
                        file_count(entry.files)
                    ),
                    summary.clone(),
                    RETENTION.into(),
                ],
            });
        }
        items
    }
}
