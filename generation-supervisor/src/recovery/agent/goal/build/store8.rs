//! Read-only excerpts for the original 1.6.20 worker and its ordered parent.
use super::*;
use crate::engine::STORE8_SHA;

#[cfg(test)]
mod tests;

// The deployment receipt binds the stock image and build.json at this revision.
// This worker has no instruction observer. Its trace is not signature-bound.
const REVISION: &str = "16f18d80cf72c0e932e989df39ddb2232932850d";
const SEAL: &str = "4823bc68970ad5fbdbc4dbea6057fa80ec2ead70bdf5ade7f8a5dca9c9794ad6";

pub(super) fn ordered(
    request: &Value,
    node: &str,
    focus: Focus,
    load: &mut impl FnMut(&str, &str) -> Result<String>,
) -> Option<Value> {
    let incident = &request["incident"];
    if !Focus::Worker16.available(232, request) || incident["worker_sha256"] != STORE8_SHA {
        return None;
    }
    let inputs = &request["replay_inputs"];
    if (!inputs.is_null() || request["diagnostic_replay"].is_object())
        && (inputs["same_worker"] != true
            || ["original", "diagnostic"].iter().any(|&role| {
                inputs[role]["worker_sha256"] != STORE8_SHA
                    || inputs[role]["parent_sha256"] != incident["parent_sha256"]
            }))
    {
        return None;
    }

    let (group, parts) = match focus {
        Focus::Response | Focus::Replay | Focus::Exchange | Focus::Worker16 => {
            ("outcomes", outcomes(node, load)?)
        }
        Focus::Transition16 | Focus::Freeze16 | Focus::BankHash16 | Focus::SlotHashes16 => {
            ("bank", bank(load)?)
        }
        _ => return None,
    };
    let mut build = json!({
        "node_revision":node,"worker_revision":REVISION,
        "worker_sha256":STORE8_SHA,"worker_seal_sha256":SEAL,
        "scope":"Read-only sources for the ordered images. The entry callback checks signatures before comparing errors. These sources cannot establish a voted slot or local Bank hash. The stock trace alone cannot identify a transaction. Only the current target can receive an edit."
    });
    if node == NODE {
        build["node_seal_sha256"] = json!(NODE_SEAL);
    } else {
        build["trace_node_sha256"] = json!(TRACE_IMAGE);
    }
    build[group] = parts;
    Some(build)
}

// Require the whole path through both ends of the same protocol. The consumer
// accumulates outcomes through a callback and verifies them at Writes or End.
fn outcomes(node: &str, load: &mut impl FnMut(&str, &str) -> Result<String>) -> Option<Value> {
    protocol_at(node, REVISION, load)?;
    let worker = load(REVISION, Focus::Worker16.source().0).ok()?;
    let main = load(REVISION, "historical-runtime/v1_6_20/worker/src/main.rs").ok()?;
    let client = load(node, Focus::Response.source().0).ok()?;
    let replay = load(node, Focus::Replay.source().0).ok()?;
    Some(json!({
        "worker_commit":reference(&worker,"fn commit_prevalidated_entry(","\n    fn validate_entry_batch(")?,
        "worker_errors":reference(&worker,"fn normalize_transaction_error(","\n#[cfg(test)]")?,
        "worker_chunks":reference(&main,"fn write_processed_entry<","\n#[cfg(test)]")?,
        "stream":entry_stream(&client)?,
        "normalize":reference(&client,"fn normalize_outcomes(","\nfn collect_entry_stream_item(")?,
        "callback":dispatch_parts(&replay)?,
        "verify":reference(&replay,"fn verify_outcomes(","\n    fn take_checkpoint_slot(")?,
    }))
}

fn bank(load: &mut impl FnMut(&str, &str) -> Result<String>) -> Option<Value> {
    let worker = load(REVISION, Focus::Transition16.source().0).ok()?;
    let bank = load(REVISION, Focus::SlotHashes16.source().0).ok()?;
    Some(json!({
        "advance":reference(&worker,"fn advance_to(","\n    fn maintain_accounts_storage(")?,
        "freeze":reference(&bank,"pub fn freeze(&self)","\n    // Should not be called outside of startup")?,
        "bank_hash":reference(&bank,"fn hash_internal_state(","\n    /// Recalculate the hash_internal_state")?,
        "child":reference(&bank,"fn _new_from_parent(","\n    /// Returns all ancestors excluding self.slot.")?,
        "slot_hashes":reference(&bank,"fn update_slot_hashes(","\n    pub fn get_slot_history(")?,
    }))
}
