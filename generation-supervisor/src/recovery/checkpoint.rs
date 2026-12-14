//! Offline E264 review. A replay ceiling is neither a physical measurement
//! nor a reservation. Keep this separate from the live capacity planner.
use crate::{planner::GIB, state::sha};
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};

const CAP_SHA: &str = "cd2eb6fc48477a780f7e4517d8a11306429c8dfa5808774ad737481f11d3a7e5";
const PINS_SHA: &str = "f5a27422c3105a9b0524fa70c57a3343f76be436535e177ab76d5c007554ad3a";
const HISTORY_SHA: &str = "e54458bb562e5ae55c08cbfd9ea3f24235a938911a7dec7f40f301310a010466";
const BOOT: u64 = 114_128_536;
const PRIOR: u64 = 114_156_709;
const TARGET: u64 = 114_163_221;
const REQUESTED: u64 = 484 * GIB;
const PREDECESSOR: u64 = 704 * GIB;
const CANDIDATE: u64 = 864 * GIB;
const OVERHEAD: u64 = 10 * GIB + (128 << 20);

// Numeric columns from the pinned prospective-budget.json. Each observation
// ends at the same failed guard sample. Keep private paths out of the binary.
const ANCHORS: [(u64, u64); 9] = [
    (114_129_255, 85_762_170_880),
    (114_130_977, 129_150_754_816),
    (114_132_647, 181_419_274_240),
    (114_134_240, 211_982_049_280),
    (114_135_811, 250_746_867_712),
    (114_137_570, 281_350_864_896),
    (114_139_240, 316_765_941_760),
    (114_141_080, 347_032_928_256),
    (114_142_769, 376_932_982_784),
];

pub(super) fn cap_review(cap: &str, pins: &str) -> Result<Value> {
    ensure!(
        sha(cap) == CAP_SHA && sha(pins) == PINS_SHA,
        "unrecognized E264 cap evidence"
    );
    review(&serde_json::from_str(cap)?, &serde_json::from_str(pins)?)
}

fn growth(bytes: u64, slots: u64, gap: u64) -> Result<u64> {
    ensure!(gap > 0, "empty growth interval");
    let scaled = u128::from(bytes) * u128::from(slots);
    u64::try_from(scaled.div_ceil(u128::from(gap))).context("oversize projection")
}

fn forecasts(cap: &Value) -> Result<[u64; 3]> {
    let input = &cap["forecast_input"];
    let read = |key: &str| input[key].as_u64().context("invalid forecast input");
    let latest = read("latest_measured_slot")?;
    let failed = read("failed_anchor_slot")?;
    let physical = read("failed_anchor_bytes")?;
    ensure!(
        read("bootstrap_slot")? == BOOT
            && read("target_slot")? == TARGET
            && read("new_positions")? == TARGET - PRIOR
            && read("full_positions")? == TARGET - BOOT
            && BOOT < failed
            && failed < latest
            && latest < PRIOR,
        "incorrect E264 forecast interval"
    );
    let recent = read("latest_measured_bytes")?
        .checked_add(growth(
            read("latest_delta_bytes")?,
            TARGET - latest,
            read("latest_delta_slots")?,
        )?)
        .context("oversize recent projection")?;
    let mut anchored = 0;
    for (slot, bytes) in ANCHORS {
        ensure!(slot < failed && bytes < physical, "invalid guard anchor");
        let extra = growth(physical - bytes, TARGET - slot, failed - slot)?;
        anchored = anchored.max(bytes.checked_add(extra).context("oversize anchor")?);
    }
    let stress = growth(physical, TARGET - BOOT, failed - BOOT)?;
    Ok([recent, anchored, stress])
}

fn review(cap: &Value, pins: &Value) -> Result<Value> {
    let policy = &pins["resource_policy"];
    let basis = &pins["basis"];
    ensure!(
        cap["schema"] == "foundation-264-114163221-offline-cap-reconciliation-v1"
            && pins["schema"] == "foundation-264-114163221-native-source-pins-v1"
            && cap["source_only"] == true
            && cap["observed_live"] == false
            && cap["allocated_or_reserved"] == false
            && cap["admission_issued"] == false
            && cap["resource_policy_changed"] == false
            && cap["actual_final_tree_at114156709_known"] == false
            && cap["reclamation_credited_bytes"] == 0
            && cap["closed_lane_future_growth_charge"] == 0
            && cap["new_snapshot_bytes"] == 0
            && pins["current_controls_are_live_admission"] == false
            && basis["transfer_bytes"] == 0
            && basis["current_fit"] == false
            && basis["reserved"] == false
            && basis["admission_issued"] == false
            && basis["publication_authorized"] == false
            && policy["capacity_projection_is_not_admission"] == true
            && policy["fresh_full_roster_required"] == true
            && policy["ledger_gate_required"] == true
            && policy["reserved"] == false
            && policy["replay_fit_issued"] == false,
        "E264 source evidence cannot grant authority"
    );
    for (key, from, to) in [
        ("strict", BOOT, PRIOR),
        ("new", PRIOR, TARGET),
        ("full", BOOT, TARGET),
    ] {
        ensure!(
            basis[key]["first_slot"] == from + 1
                && basis[key]["last_slot"] == to
                && basis[key]["positions"] == to - from
                && pins["rpc_summary"][key]["positions"] == to - from,
            "checkpoint extent mismatch"
        );
    }
    let history = cap["cap_history"]
        .as_array()
        .context("missing cap history")?;
    ensure!(
        history.len() == 3
            && history[0]["endpoint"] == 114_149_276
            && history[0]["cap_bytes"] == REQUESTED
            && history[1]["endpoint"] == PRIOR
            && history[1]["cap_bytes"] == PREDECESSOR
            && history[1]["evidence"] == basis["prior_profile"]
            && history[2]["endpoint"] == TARGET
            && history[2]["cap_bytes"] == CANDIDATE
            && cap["root_latest_preserved_tree_cap_bytes"] == REQUESTED
            && policy["replay_tree_cap_bytes"] == REQUESTED
            && policy["guard_sampling_bytes"] == 10 * GIB
            && policy["evidence_bytes"] == 128 << 20
            && cap["evidence"]
                .as_object()
                .context("missing evidence")?
                .values()
                .any(|v| v["sha256"] == HISTORY_SHA),
        "E264 cap history or policy mismatch"
    );
    let [recent, anchored, stress] = forecasts(cap)?;
    let options = cap["options"].as_array().context("missing cap options")?;
    let sizes = [484_u64, 704, 804, 832, 864];
    ensure!(options.len() == sizes.len(), "incomplete cap comparison");
    for (row, gib) in options.iter().zip(sizes) {
        let tree = gib * GIB;
        ensure!(
            row["tree_gib"] == gib
                && row["tree_bytes"] == tree
                && row["sampling_and_evidence_bytes"] == OVERHEAD
                && row["total_candidate_incremental_bytes"] == tree + OVERHEAD,
            "E264 candidate charge mismatch"
        );
        for (model, forecast) in [
            ("recent_slope", recent),
            ("anchored_max", anchored),
            ("proportional_stress", stress),
        ] {
            let margin = i64::try_from(tree)? - i64::try_from(forecast)?;
            ensure!(
                cap["forecasts_bytes"][model] == forecast
                    && row["forecast_margins_bytes"][model] == margin,
                "E264 forecast or signed margin mismatch"
            );
        }
    }
    Ok(json!({
        "target_slot": TARGET, "strict_positions": PRIOR - BOOT,
        "new_positions": TARGET - PRIOR, "full_positions": TARGET - BOOT,
        "requested_tree_bytes": REQUESTED, "predecessor_tree_bytes": PREDECESSOR,
        "candidate_tree_bytes": CANDIDATE, "candidate_incremental_bytes": CANDIDATE + OVERHEAD,
        "recent_slope_bytes": recent, "anchored_max_bytes": anchored,
        "proportional_stress_bytes": stress, "anchor_count": ANCHORS.len(),
        "requested_shortfall_bytes": recent.checked_sub(REQUESTED).context("requested margin")?,
        "predecessor_shortfall_bytes": recent.checked_sub(PREDECESSOR).context("prior margin")?,
        "candidate_stress_headroom_bytes": CANDIDATE.checked_sub(stress).context("stress margin")?,
        "final_tree_known": false, "reclamation_credited_bytes": 0, "new_snapshot_bytes": 0,
        "resource_policy_changed": false, "cap_selected": false, "current_fit": false,
        "reserved": false, "admission": false, "admission_issued": false,
        "replay_authorized": false, "publication_authorized": false
    }))
}

#[cfg(test)]
mod tests {
    use super::*;
    const CAP: &str = include_str!(
        "../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114163221_native_source/cap-reconciliation.json"
    );
    const PINS: &str = include_str!(
        "../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114163221_native_source/pins.json"
    );
    const HISTORY: &str = include_str!(
        "../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_retained_v3/prospective-budget.json"
    );

    #[test]
    fn historical_slopes_reach_the_same_guard_sample() -> Result<()> {
        assert_eq!(sha(HISTORY), HISTORY_SHA);
        let history: Value = serde_json::from_str(HISTORY)?;
        let cap: Value = serde_json::from_str(CAP)?;
        let input = &cap["forecast_input"];
        let rows = history["projections"].as_array().unwrap();
        assert_eq!(rows.len(), ANCHORS.len());
        for (row, (slot, bytes)) in rows.iter().zip(ANCHORS) {
            assert_eq!(row["anchor_slot"], slot);
            assert_eq!(row["anchor_bytes"], bytes);
            assert_eq!(
                input["failed_anchor_slot"],
                slot + row["observed_slot_gap"].as_u64().unwrap()
            );
            assert_eq!(
                input["failed_anchor_bytes"],
                bytes + row["growth_bytes"].as_u64().unwrap()
            );
        }
        Ok(())
    }

    #[test]
    fn cap_conflict_is_evidence_only() -> Result<()> {
        let v = cap_review(CAP, PINS)?;
        assert_eq!(v["recent_slope_bytes"], 768_157_337_366_u64);
        assert_eq!(v["anchored_max_bytes"], 808_357_696_886_u64);
        assert_eq!(v["proportional_stress_bytes"], 889_700_091_682_u64);
        assert_eq!(v["requested_shortfall_bytes"], 248_466_294_550_u64);
        assert_eq!(v["predecessor_shortfall_bytes"], 12_243_093_270_u64);
        assert_eq!(v["candidate_stress_headroom_bytes"], 38_012_844_254_u64);
        assert_eq!(v["candidate_incremental_bytes"], 938_584_571_904_u64);
        assert!(
            v.as_object()
                .unwrap()
                .values()
                .all(|f| f.is_u64() || f == false)
        );
        assert!(cap_review(&format!("{CAP} "), PINS).is_err());
        assert!(cap_review(CAP, &format!("{PINS} ")).is_err());
        Ok(())
    }

    #[test]
    fn rejects_policy_drift_and_arithmetic_errors_independently_of_hashes() -> Result<()> {
        let cap: Value = serde_json::from_str(CAP)?;
        let pins: Value = serde_json::from_str(PINS)?;
        for (path, bad) in [
            ("/admission_issued", json!(true)),
            ("/actual_final_tree_at114156709_known", json!(true)),
            ("/new_snapshot_bytes", json!(false)),
            ("/cap_history/1/cap_bytes", json!(REQUESTED)),
            ("/forecast_input/latest_delta_slots", json!(0)),
            ("/forecast_input/latest_measured_bytes", json!(u64::MAX)),
            ("/forecasts_bytes/anchored_max", json!(0)),
            ("/options/0/forecast_margins_bytes/recent_slope", json!(1)),
            (
                "/options/4/total_candidate_incremental_bytes",
                json!(CANDIDATE),
            ),
        ] {
            let mut changed = cap.clone();
            *changed.pointer_mut(path).unwrap() = bad;
            assert!(review(&changed, &pins).is_err(), "{path}");
        }
        for (path, bad) in [
            ("/resource_policy/replay_tree_cap_bytes", json!(CANDIDATE)),
            ("/resource_policy/replay_fit_issued", json!(true)),
            ("/basis/strict/last_slot", json!(TARGET)),
            ("/basis/prior_profile/sha256", Value::Null),
        ] {
            let mut changed = pins.clone();
            *changed.pointer_mut(path).unwrap() = bad;
            assert!(review(&cap, &changed).is_err(), "{path}");
        }
        Ok(())
    }
}
