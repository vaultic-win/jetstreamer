//! Binding for the mixed-worker epoch 167 archive. The ordinary two native
//! readers and all file/receipt custody checks are shared with epoch 168.
use super::{Inputs, Scope, required_declared};
use crate::custody::{Bound, Opened, bound, is_digest, num, reference, string};
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
use std::{fs, os::unix::fs::MetadataExt, path::Path};

pub const SCHEMA: &str = "horizon-167-private-mixed-verification-scope-v1";
pub const ADMISSION: &str = "horizon-167-private-native-scan-admission-v1";
pub const STATE: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch167-assembly-20261127-v1/assembly-turnover-v1";
pub const VERIFY: &str =
    "/var/lib/jetstreamer/horizon_runtime_data/epoch167-exact-private-verification-20261128-v1";
pub const UNIT: &str = "horizon-167-private-v3-assembly-20261127-v1.service";
pub const IID: &str = "ef910ddc2a6545bf9691d23389ad0bfa";
const OUT: &str = "/home/sol/.jetstreamer-private/epoch167-private-assembly-20261127-v1/output";
const PROVENANCE: &str = "450aae58fbe803ec4f3e99b74436e4355df84f7a3294fd6d6f0061ff62e8387f";
const LAST_HASH: &str = "76NscCJt2diYHF8a7vxwiMHMK9A2Tr3wDaMY42WjzVFs";
const PARENT_HASH: &str = "B7m4wZyEx3Y5t6oXBucy44Jp8mf3Cx1BWeM2HzwButv";
const INDEX: &str = "379692ca3092bcbdd29c968606dc72cf6703a7e41a8c4a774ee4540ba51d9cf7";
pub const BOOK: &str = "76196db58c045a44b3b910823a60ae16db769302c4bff681ccd1598eb3b856e9";
const PREFIX: &str = "b7616cb735d906b87ca3140d60339121a4be78c6ff9a4c485c9c6a1e61735960";
const QUAL: &str = "6fa7b5a802ac3bc501af9b1f0cd6bc772f5e877d24bb76a7344324e6f9cffe55";
const DISPATCH: &str = "34f8da8e9b786d6374f371252485fd794f4c64bee47d2adcafc554455099053e";
const TERMINAL: &str = "71141c7de11f90d96733a7dcdfc948369dc20ed97f6962e5fe355bc91e3ff34b";
const PLAN: &str = "39eafe811028a46ac73e65afdb2d3ad5c8d910266d4a8ad4fa864a1ba24132c6";
const EDGES: &str = "2d535c174f71bd580bf3b9385e5f4362a139cf7d2ae2a5635d3f48699c60c0b1";
pub const RAM: u64 = 2 << 30;

fn transactions(expected: &Value) -> Result<()> {
    let binding = reference(expected, "signature_census")?;
    ensure!(
        binding.sha256 == "bad0a4f0df099ce230adc449d16b5bb342f4f202a1d3e0ba723e7e76629fdd2c",
        "different transaction census"
    );
    let manifest = binding.json()?;
    let tables = manifest["indexes"].as_array().context("signature tables")?;
    ensure!(
        tables.len() == 2
            && manifest["epoch"] == 167
            && manifest["root_cid"]
                == "bafyreienhstqouv46ysqm2r5dqeixnhmil3qem77x76q5hicq4egi3uzhi",
        "wrong epoch transaction indexes"
    );
    for (row, header) in tables.iter().zip([118usize, 32usize]) {
        let tab = reference(row, "buckets_file")?;
        tab.binary()?;
        let b = fs::read(&tab.path)?;
        ensure!(
            b.len() == header + 20645 * 16
                && num(row, "first_bucket_offset")? == b.len() as u64
                && b.get(..8)
                    == Some(if header == 118 {
                        b"compiszd"
                    } else {
                        b"rdcecidx"
                    }),
            "signature table width or type changed"
        );
        let mut end = b.len() as u64;
        let mut count = 0u64;
        for r in b[header..].chunks_exact(16) {
            let n = u32::from_le_bytes(r[4..8].try_into()?) as u64;
            let mut ofs = [0; 8];
            ofs[..6].copy_from_slice(&r[10..16]);
            ensure!(
                r[8] == 3 && r[9] == 0 && u64::from_le_bytes(ofs) == end,
                "signature-index bucket is discontinuous"
            );
            end = end
                .checked_add(n * 39)
                .context("signature index overflow")?;
            count += n;
        }
        ensure!(
            end == num(row, "remote_bytes")?
                && count == 206441591
                && expected["transactions"] == count,
            "different native transaction count"
        );
    }
    Ok(())
}
pub fn check_identity(s: &Scope) -> Result<()> {
    if s.fixture {
        ensure!(
            s.epoch == 251
                && s.unit.starts_with("horizon-167-verifier-fixture-")
                && s.assembly_dir.starts_with("/home/sol/.jetstreamer-private"),
            "wrong 167 fixture"
        );
    } else {
        ensure!(
            s.epoch == 167
                && s.invocation == IID
                && s.unit == UNIT
                && s.assembly_dir == Path::new(OUT).join("accepted")
                && s.plan.sha256 == PLAN
                && s.preparation.sha256 == BOOK
                && s.native_launch.sha256 == DISPATCH
                && s.selected.sha256 == QUAL
                && s.selected_native.sha256 == TERMINAL
                && s.lineage.sha256 == PREFIX
                && s.terminal_edge.sha256 == EDGES
                && s.preparation.path == Path::new(STATE).join("BOOKED.json")
                && s.native_launch.path == Path::new(STATE).join("DISPATCH_RESULT.json")
                && s.selected.path == Path::new(STATE).join("QUALIFIED.json")
                && s.selected_native.path == Path::new(STATE).join("SOURCE_TERMINAL.json"),
            "wrong epoch 167 source, output or owner"
        );
    }
    Ok(())
}
pub fn inputs(s: &Scope) -> Result<(Value, Value)> {
    let e = s.expectation.json()?;
    let plan = s.plan.json()?;
    let booking = s.preparation.json()?;
    let dispatch = s.native_launch.json()?;
    let src = s.selected.json()?;
    let acceptance = s.selected_native.json()?;
    let prefix = s.lineage.json()?;
    let edges = s.terminal_edge.json()?;
    let end = s.epoch * 432000 + 431999;
    let first = end - 431999;
    let seam = num(&prefix, "last_slot")?;
    ensure!(
        plan["epoch"] == s.epoch
            && Path::new(string(&plan, "output_directory")?).join("accepted") == s.assembly_dir
            && booking["unit"] == s.unit
            && dispatch["unit"]["Id"] == s.unit
            && dispatch["unit"]["InvocationID"] == s.invocation
            && plan["publication_authorized"] == false
            && booking["publication_authorized"] == false
            && e["epoch"] == s.epoch
            && e["schema"] == "horizon-current-reader-epoch-expectation-v1"
            && e["slots"] == 432000
            && e["first_slot"] == first
            && e["terminal_slot"] == end
            && prefix["independently_decoded"] == true
            && prefix["first_slot"] == first
            && seam < end
            && src["source_epoch_last"] == end
            && src["publication_authorized"] == false
            && src["v3_sha256"] == e["provenance_sha256"]
            && is_digest(string(&src, "v3_sha256")?)
            && src["epoch_last_blockhash"] == e["terminal_blockhash"]
            && acceptance["private_only"] == true
            && acceptance["terminal"]["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
            && acceptance["terminal"]["INVOCATION_ID"] == src["invocation"],
        "invalid mixed-worker sources or selection"
    );
    for (doc, field, r) in [
        (&plan, "qualification", &s.selected),
        (&booking, "plan", &s.plan),
        (&dispatch, "booking", &s.preparation),
        (&acceptance, "qualification", &s.selected),
    ] {
        required_declared(doc, field, r)?;
    }
    ensure!(
        plan["prefix_result"]["sha256"] == s.lineage.sha256
            && src["prefix_result"] == plan["prefix_result"],
        "different selected prefix"
    );
    let left = num(&prefix, "raw_end_exclusive")?
        .checked_sub(num(&prefix, "raw_start")?)
        .context("invalid prefix write interval")?;
    let right = num(&src, "selected_raw_end_exclusive")?
        .checked_sub(num(&src, "selected_raw_start")?)
        .context("invalid tail write interval")?;
    ensure!(
        left.checked_add(right) == e["normalized_writes"].as_u64()
            && num(&e, "blocks")?.checked_add(num(&e, "skipped")?) == Some(432000),
        "wrong independent counts"
    );
    let parent = reference(&e, "incoming_parent")?.json()?;
    let head = reference(&e, "incoming_first")?.json()?;
    ensure!(
        head["result"]["parentSlot"] == e["parent_slot"]
            && num(&e, "parent_slot")? < first
            && head["result"]["previousBlockhash"] == e["parent_blockhash"]
            && parent["result"]["blockhash"] == e["parent_blockhash"]
            && edges["anchors"][end.to_string()]["block"]["blockhash"] == e["terminal_blockhash"]
            && edges["anchors"][(end + 1).to_string()]["block"]["parentSlot"] == end
            && edges["anchors"][(end + 1).to_string()]["block"]["previousBlockhash"]
                == e["terminal_blockhash"],
        "wrong chain boundaries"
    );
    if !s.fixture {
        transactions(&e)?;
        ensure!(
            src["schema"] == "horizon-167-qualified-mixed-worker-sources-v1"
                && src["invocation"] == "ab8147b379d144a696b1d210127ea866"
                && seam == 72509256
                && src["post_epoch_slots_excluded"] == 6855
                && edges["commitment"] == "finalized"
                && e["provenance_sha256"] == PROVENANCE
                && e["parent_slot"] == 72143999
                && e["parent_blockhash"] == PARENT_HASH
                && e["terminal_blockhash"] == LAST_HASH
                && e["blocks"] == 378884
                && e["skipped"] == 53116
                && e["normalized_writes"] == 588841420
                && e["incoming_parent"]["sha256"]
                    == "04fbf1df6df505cd54f63674338f0a0f7a02a255f39028a2899b0af8547d2660"
                && e["incoming_first"]["sha256"]
                    == "86ce8ae9c2ecd8fe6b57aa12c10e1b7aff68b3e7ae4659b1ec6208f87bce5a5f"
                && e["index"]["sha256"] == INDEX
                && edges["indexes"][0]["sha256"] == INDEX
                && src["old_bank"]["slot_hashes"]["bank_hash"]
                    == src["new_bank"]["slot_hashes"]["bank_hash"]
                && src["old_bank"]["worker_sha256"] != src["new_bank"]["worker_sha256"],
            "epoch 167 boundary, basis or counts differ"
        );
    }
    Ok((e, plan))
}
pub fn assembly(input: &Inputs, doc: &Value) -> Result<()> {
    let s = &input.scope;
    let archive = s.assembly_dir.join(format!("epoch-{}.jet", s.epoch));
    let end = s.epoch * 432000 + 431999;
    ensure!(
        doc["schema"] == "horizon-167-private-mixed-worker-assembly-v1"
            && doc["epoch"] == s.epoch
            && doc["unit"] == s.unit
            && doc["invocation"] == s.invocation
            && doc["publication_authorized"] == false
            && doc["private_archive"] == json!(archive)
            && is_digest(string(doc, "archive_sha256")?)
            && doc["first_slot"] == end - 431999
            && doc["last_slot"] == end
            && doc["slots"] == 432000
            && doc["blocks"] == input.expectation["blocks"]
            && doc["normalized_writes"] == input.expectation["normalized_writes"]
            && doc["v3_sha256"] == input.expectation["provenance_sha256"]
            && doc["transactions"].is_u64()
            && doc["transactions"] == input.expectation["transactions"]
            && (1..=128 << 30).contains(&num(doc, "archive_bytes")?),
        "wrong mixed-worker archive or count"
    );
    required_declared(doc, "plan", &s.plan)?;
    required_declared(doc, "source_qualification", &s.selected)?;
    if !s.fixture {
        let terminal = bound(&Path::new(STATE).join("PRIVATE_TERMINAL.json"))?.json()?;
        let assembly = bound(&s.assembly_dir.join("assembly.json"))?;
        let file = Opened::open(&archive)?;
        let m = fs::symlink_metadata(&archive)?;
        ensure!(
            terminal["booking"] == json!(s.preparation)
                && terminal["success"] == true
                && terminal["native_terminal"]["INVOCATION_ID"] == IID
                && terminal["native_terminal"]["UNIT"] == UNIT
                && terminal["native_terminal"]["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448"
                && terminal["publication_authorized"] == false
                && terminal["private_assembly"] == json!(assembly)
                && terminal["archive_identity"]
                    == json!([
                        m.dev(),
                        m.ino(),
                        m.len(),
                        m.mtime(),
                        m.mtime_nsec(),
                        m.ctime(),
                        m.ctime_nsec()
                    ])
                && (m.dev(), m.ino()) == (64512, 119216481)
                && m.mode() & 0o777 == 0o400
                && num(doc, "archive_bytes")? == m.len()
                && assembly.json()? == *doc,
            "private assembly terminal or original output inode changed"
        );
        file.unchanged()?;
    }
    Ok(())
}
pub fn check_admission(s: &Scope, a: &Value) -> Result<()> {
    ensure!(
        a["ram_bytes"] == RAM && a["resource_credit_bytes"] == 0,
        "wrong 167 native scan limits"
    );
    if !s.fixture {
        let unit = string(a, "scan_unit")?;
        ensure!(
            unit.strip_prefix("horizon-167-private-archive-verify-")
                .and_then(|v| v.strip_suffix(".service"))
                .is_some_and(|n| !n.is_empty() && n.bytes().all(|b| b.is_ascii_digit()))
                && Path::new(string(a, "output")?).parent() == Some(Path::new(VERIFY))
                && a["assembly_booking"] == json!(s.preparation)
                && a["assembly_receipt"]
                    == json!(bound(&Path::new(STATE).join("PRIVATE_TERMINAL.json"))?)
                && a["authorization"] == "private full and current-plugin verification"
                && a["canonical_writes"] == false,
            "different 167 scan admission"
        );
        let q: Bound = reference(a, "whole_roster")?;
        let roster = q.json()?;
        ensure!(
            roster["resource_credit_bytes"] == 0
                && roster["epoch167_private_assembly"]["phase"] == "closed"
                && roster["epoch167_private_assembly"]["terminal"] == a["assembly_receipt"]
                && roster["closed_167_suballocations"]["unassigned"]["ram_bytes"]
                    .as_u64()
                    .is_some_and(|v| v >= RAM)
                && roster["closed_167_suballocations"]["unassigned"]["cpu_micros_per_second"]
                    .as_u64()
                    .is_some_and(|v| v >= 1_000_000),
            "167 turnover reservation is unavailable"
        );
    }
    Ok(())
}
