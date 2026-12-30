//! A closed account cache can have hundreds of thousands of manifest entries.
//! Reuse its small summary across polls only for identical serialized data.
//! The caller always reads the current blocker and age. Store mutations still
//! load the entire artifact under the storage fence.
use super::*;
use ring::digest::{self, SHA256};
use std::{collections::VecDeque, sync::Mutex};

const CAPACITY: usize = 32;
const MIN_BYTES: usize = 1024 * 1024;
static RECENT: Mutex<VecDeque<(digest::Digest, StorageSummary)>> = Mutex::new(VecDeque::new());

fn key(data: &str) -> Option<digest::Digest> {
    (data.len() >= MIN_BYTES).then(|| digest::digest(&SHA256, data.as_bytes()))
}

fn lookup(node: &str, key: digest::Digest) -> Option<StorageSummary> {
    let rows = RECENT.lock().ok()?;
    let (_, item) = rows
        .iter()
        .find(|(k, item)| k.as_ref() == key.as_ref() && item.node == node)?;
    Some(item.clone())
}

pub(super) fn known_local_cache(node: &str, data: &str) -> bool {
    key(data).is_some_and(|k| lookup(node, k).is_some())
}

pub(super) fn read(db: &Connection, node: &str, data: &str) -> Result<StorageSummary> {
    let key = key(data);
    if let Some(item) = key.and_then(|k| lookup(node, k)) {
        return Ok(item);
    }

    let a: Artifact = serde_json::from_str(data)?;
    // Exclude every possible cold candidate, and rows whose summary depends
    // on other tables (archive inventory and scratch object counts).
    let local = a.kind == Kind::Cache
        && a.set.is_none()
        && a.lane.is_none()
        && !a.proofs.contains_key(&Gate::Yielded);
    let item = StorageSummary::from_artifact(db, node, a)?;
    if let Some(key) = key
        && local
        && item.creator.len() <= 160
        && item.consumers.len() <= 16
        && item.consumers.iter().all(|s| s.len() <= 160)
        && let Ok(mut rows) = RECENT.lock()
    {
        if rows.len() == CAPACITY {
            rows.pop_front();
        }
        rows.push_back((key, item.clone()));
    }
    Ok(item)
}
