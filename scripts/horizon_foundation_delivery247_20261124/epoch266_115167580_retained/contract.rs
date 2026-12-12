//! Shared exact checkpoint and actual fixture binding for the private retained backfill.
use anyhow::{ensure, Context, Result};
use serde_json::{json, Value};
pub fn contract() -> Value { serde_json::from_str(include_str!("production-contract.json")).expect("committed contract") }
pub fn chain(value: &Value) -> Result<()> {
    let expected = contract();
    ensure!(value == &expected["checkpoint_chain"], "all six ten-field checkpoints must match exactly");
    let rows = value.as_array().context("six checkpoints")?;
    ensure!(rows.len() == 6 && rows[0]["next_write_version"] == 188195934302_u64
        && rows[5]["next_write_version"] == 188292340613_u64, "raw cursor range");
    Ok(())
}
pub fn check(profile: &Value, source: &Value) -> Result<()> {
    let c=contract();
    chain(&profile["checkpoint_chain"])?;
    chain(&source["checkpoint_chain"])?;
    for key in ["positions","blocks","skips","indexed_bytes","first_slot","last_slot","cursor_policy","overlap","new_segment","cold_bank","bootstrap_custody","closed_predecessor"] {
        ensure!(source[key]==c[key], "source contract drift: {key}");
    }
    ensure!(profile["source"]==c["source"] && profile["source_acceptance"]==c["source_acceptance"]
        && profile["exact_disk_namespace_fixture"]==c["negative"] && profile["positive_worker_eof_fixture"]==c["positive"]
        && profile["raw_overlap_range"]==json!([188195934302_u64,188292340613_u64])
        && profile["coldest_intermediate_checkpoint"]==c["checkpoint_chain"][1]
        && profile["oldest_intermediate_checkpoint"]==c["checkpoint_chain"][2]
        && profile["older_intermediate_checkpoint"]==c["checkpoint_chain"][3]
        && profile["intermediate_checkpoint"]==c["checkpoint_chain"][4]
        && profile["strict_overlap_reference"]==c["checkpoint_chain"][5]
        && profile["strict_overlap_positions"]==27990
        && profile["strict_overlap_blocks"]==22400
        && profile["strict_overlap_skips"]==5590
        && profile["strict_overlap_last_slot"]==115161723
        && source["target_snapshot"]["fresh_metadata_authenticated"]==true
        && source["snapshot_payload_read"]==false && source["archive_payload_read"]==false
        && source["finalized_edges"]["115161724"]["previousBlockhash"]==c["checkpoint_chain"][5]["last_blockhash"]
        && source["finalized_edges"]["115167580"]["blockhash"]==c["terminal_blockhash"]
        && profile["bootstrap_bank_witness"]==c["cold_bank"]
        && profile["predecessor_poh_drain"]==c["closed_predecessor"]["drain"]
        && profile["normalization_authorized"]==false && profile["publication_authorized"]==false,
        "private runtime checkpoint/source/fixture binding");
    Ok(())
}
pub fn positive(proof: &Value, profile: &Value) -> Result<()> {
    let c=contract();
    ensure!(proof["schema"]=="foundation-266-115167580-eof-namespace-drain-v1"
        && proof["fixture_drained"]==true && proof["copied_worker_eof_qualified"]==true
        && proof["worker_started"]==true && proof["namespace_preflight_passed"]==true
        && proof["privileges_dropped"]==true && proof["negative_fixture"]==c["negative"]
        && proof["source_acceptance"]==c["source_acceptance"] && proof["source_candidate"]==c["source"]
        && proof["parent"]["sha256"]==profile["node"]["sha256"] && proof["worker"]["sha256"]==profile["worker"]["sha256"]
        && proof["guard_copy"]["original"]==proof["guard_sample"]
        && proof["guard_copy"]["readable"]["sha256"]==proof["guard_sample"]["sha256"]
        && proof["guard_copy"]["readable_identity"]["uid"]==0 && proof["guard_copy"]["readable_identity"]["gid"]==1000
        && proof["guard_copy"]["readable_identity"]["mode"]==288 && proof["guard_copy"]["original_identity"]["mode"]==256
        && proof["publication_authorized"]==false && proof["production_admitted"]==false, "positive copied-worker EOF fixture");
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn complete_checkpoint_chain_rejects_every_field_and_missing_seam() {
        let c=contract(); let original=&c["checkpoint_chain"]; chain(original).unwrap();
        for i in 0..6 { for key in original[i].as_object().unwrap().keys() {
            let mut changed=original.clone(); changed[i][key]=Value::Null;
            assert!(chain(&changed).is_err(),"checkpoint {i} field {key}");
        }}
        let mut changed=original.clone();changed.as_array_mut().unwrap().remove(3);assert!(chain(&changed).is_err());
        let mut changed=original.clone();changed[5]["next_write_version"]=json!(188292340614_u64);assert!(chain(&changed).is_err());
    }
}
