//! Follow finalized mainnet while treating archive availability and publication
//! authorization as separate facts. A poll can never extend an owner release.
mod discovery;
pub use discovery::{Tracker, backfill_available, snapshot, summary};
pub const SLOTS: u64 = 432_000;
pub const MAX_EPOCH: u64 = 1_000_000;
pub mod capture;
pub mod comparison;
pub mod progressive;

use crate::state::{Campaign, Phase, State, get, now};
use anyhow::{Result, ensure};
use serde_json::{Value, json};

/// SIMD-0385, mainnet feature txv1aq4pp281K9um3tnPgkfX8UqtFT6wcVW3hNezGLL.
/// Activation permits v1. It doesn't imply that every block contains one.
/// Keep discovery independent of the legacy/v0 Horizon message codec.
pub fn transaction_warning(epoch: u64) -> Option<&'static str> {
    const V1_ACTIVATION_SLOT: u64 = 447_120_000;
    (epoch >= V1_ACTIVATION_SLOT / SLOTS).then_some("E1035+ transaction v1 unsupported")
}

fn confidence(closed: bool, open: bool, verified: bool, audit: Option<&Value>) -> &'static str {
    match audit.map(|a| a["matches"].as_bool()) {
        Some(Some(true)) if verified => "corroborated",
        Some(Some(true)) => "complete",
        Some(_) => "disputed",
        None if verified => "verified",
        None if closed => "complete",
        None if open => "live",
        None => "pending",
    }
}

/// Source, verification and delivery are independent. Never promote a pair
/// seen in an inventory to a local verification or landing.
pub fn report(db: &State) -> Result<Value> {
    let tx = db.conn.unchecked_transaction()?;
    let config = get::<Campaign>(&tx, "campaign")?.unwrap_or_else(|| db.config.clone());
    ensure!(config.track_tip, "tip requires an N-tip campaign");
    let snap = snapshot(&tx)?;
    let live = get::<capture::Status>(&tx, "capture_progress")?;
    let as_of = now();
    let newest = snap.newest_car_at(as_of);
    let mut rows = vec![];
    let mut holes = vec![];
    let mut awaiting = vec![];
    for e in db.epochs()? {
        let n = e.epoch;
        let closed = get::<Value>(&tx, &format!("tip_closed:{n}"))?;
        let open = live.as_ref().is_some_and(|p| p.epoch == n);
        let managed = get::<Value>(&tx, &format!("archive:{n}"))?;
        let verified = get::<Value>(&tx, &format!("tip_verified:{n}"))?;
        let audit = get::<Value>(&tx, &format!("comparison:{n}"))?;
        let landed = e.phase == Phase::Landed
            && e.landed.is_some()
            && tx.query_row(
                "SELECT EXISTS(SELECT 1 FROM landings WHERE epoch=?)",
                [n],
                |r| r.get::<_, bool>(0),
            )?;
        let source = snap.sources.get(&n);
        let ready = snap.available_at(n, as_of);
        if !ready && snap.chain.is_some_and(|h| n < h.epoch) {
            holes.push(n);
        }
        let from_live = get::<Value>(&tx, &format!("live_archive:{n}"))?.is_some();
        if from_live && audit.is_none() {
            awaiting.push(n);
        }
        let status = confidence(
            closed.is_some() || managed.is_some(),
            open,
            verified.is_some() || landed,
            audit.as_ref(),
        );
        rows.push(
            json!({"epoch":n,"stage":e.phase,"old_faithful":source,"trust":status,
            "backfill_available":ready,"car_ready_until":source.and_then(discovery::Source::ready_until),
            "landed":landed,"inventory":e.inventory,"live_receipt":closed,
            "early_local":get::<Value>(&tx,&format!("early:{n}"))?,
            "early_published":get::<Value>(&tx,&format!("early_remote:{n}"))?,
            "verification":verified,"comparison":audit}),
        );
    }
    let mut gates = serde_json::Map::new();
    for key in [
        "mainnet",
        "tip",
        "rooted_writer",
        "live_capture",
        "live_closure",
        "tip_audit",
        "lease",
        "binding",
    ] {
        if let Some(message) = get::<Option<String>>(&tx, &format!("gate:{key}"))?.flatten() {
            gates.insert(key.into(), Value::String(message));
        }
    }
    let result = json!({"gates":gates,"campaign":config.id,"range":format!("{}-tip",config.first),"as_of":as_of,
        "transaction_warning":transaction_warning(config.last),
        "paused":db.paused()?,"mainnet":snap.chain,"rpc_failures":snap.rpc_failures,
        "old_faithful":newest,"awaiting_car_or_index":holes,"awaiting_comparison":awaiting,
        "capture":live,"behind_slots":snap.chain.zip(live.as_ref()).map(|(h,s)|h.finalized_slot.saturating_sub(s.recorded_slot)),
        "next_poll":snap.next_poll,"epochs":rows});
    tx.commit()?;
    Ok(result)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn publication_and_audit_are_separate_from_local_confidence() {
        assert_eq!(confidence(false, false, false, None), "pending");
        assert_eq!(confidence(false, true, false, None), "live");
        assert_eq!(confidence(true, true, false, None), "complete");
        assert_eq!(confidence(true, false, true, None), "verified");
        assert_eq!(
            confidence(true, false, true, Some(&json!({"matches":true}))),
            "corroborated"
        );
        for bad in [Value::Null, json!({"matches":false}), json!({"matches":1})] {
            assert_eq!(confidence(true, false, true, Some(&bad)), "disputed");
        }
    }
}
