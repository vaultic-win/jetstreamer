//! Metadata-only source qualification for a retained-bootstrap epoch 266 successor.
//! This grants no runtime, snapshot, strict-overlap or publication authority.
#![recursion_limit = "256"]
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeMap,
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::{Path, PathBuf},
};

const BOOT: u64 = 115_133_733;
const FIRST: u64 = BOOT + 1;
const SEAM: u64 = 115_143_762;
const NEW_FIRST: u64 = SEAM + 1;
const LAST: u64 = 115_150_480;
const PACKET_SHA: &str = "ad95f08b2256763195f6ebab56a70e277f3f97bf38ce71b07238197c19cd95ac";
const PRODUCER: &str = "f728a5ed4df04679a59d938e4eeb4f7c";
const VERIFIER: &str = "3b6cb6a68d504db6b2345c135ab64d32";
const CHECKPOINT_KEYS: [&str; 10] = [
    "slot",
    "bank_hash",
    "accounts_hash",
    "last_blockhash",
    "capitalization",
    "transaction_count",
    "tick_height",
    "slot_complete",
    "next_write_version",
    "write_count",
];

fn sha(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}
fn text<'a>(v: &'a Value, key: &str) -> Result<&'a str> {
    v[key]
        .as_str()
        .with_context(|| format!("missing string {key}"))
}
fn number(v: &Value, key: &str) -> Result<u64> {
    v[key]
        .as_u64()
        .with_context(|| format!("missing integer {key}"))
}
fn identity(m: &fs::Metadata) -> Value {
    json!({"device":m.dev(), "inode":m.ino(), "bytes":m.len(), "mtime_ns":m.mtime() as i128*1_000_000_000+m.mtime_nsec() as i128, "ctime_ns":m.ctime() as i128*1_000_000_000+m.ctime_nsec() as i128})
}
fn same_identity(actual: &Value, expected: &Value) -> Result<()> {
    for k in ["device", "inode", "bytes", "mtime_ns", "ctime_ns"] {
        ensure!(
            actual[k].is_number() && expected[k].is_number() && actual[k] == expected[k],
            "identity drift: {k}"
        );
    }
    Ok(())
}
fn fingerprint(m: &fs::Metadata) -> Value {
    json!({"identity":identity(m),"uid":m.uid(),"gid":m.gid(),"mode":m.mode(),"nlink":m.nlink()})
}
#[derive(Default)]
struct Inputs {
    refs: BTreeMap<String, String>,
    identities: BTreeMap<String, Value>,
}
impl Inputs {
    fn bytes(&mut self, r: &Value) -> Result<Vec<u8>> {
        let p = Path::new(text(r, "path")?);
        ensure!(
            p.is_absolute() && p.canonicalize()? == p,
            "noncanonical input path"
        );
        let mut f = File::open(p)?;
        let before = f.metadata()?;
        ensure!(
            before.is_file() && before.nlink() == 1 && before.len() <= 32 << 20,
            "metadata file kind, links or size"
        );
        let mut b = Vec::new();
        (&mut f).take((32 << 20) + 1).read_to_end(&mut b)?;
        ensure!(b.len() <= 32 << 20, "metadata grew beyond bound");
        ensure!(
            fingerprint(&before) == fingerprint(&f.metadata()?)
                && fingerprint(&before) == fingerprint(&fs::symlink_metadata(p)?),
            "input changed while reading"
        );
        let digest = sha(&b);
        ensure!(
            digest == text(r, "sha256")?,
            "input digest: {}",
            p.display()
        );
        if let Some(prior) = self
            .refs
            .insert(p.to_string_lossy().into_owned(), digest.clone())
        {
            ensure!(prior == digest, "conflicting input references");
        }
        let key = p.to_string_lossy().into_owned();
        if let Some(prior) = self.identities.insert(key, fingerprint(&before)) {
            ensure!(
                prior == fingerprint(&before),
                "metadata identity changed between reads"
            );
        }
        Ok(b)
    }
    fn json(&mut self, r: &Value) -> Result<Value> {
        Ok(serde_json::from_slice(&self.bytes(r)?)?)
    }
    fn recheck(&self) -> Result<()> {
        let mut final_reads = Self::default();
        for (p, h) in &self.refs {
            final_reads.bytes(&json!({"path":p,"sha256":h}))?;
        }
        ensure!(
            final_reads.identities == self.identities,
            "metadata identity changed before write"
        );
        Ok(())
    }
}
fn iid(v: &Value) -> bool {
    v.as_str().is_some_and(|s| {
        s.len() == 32
            && s.bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
    })
}
fn checkpoint(actual: &Value, expected: &Value) -> Result<()> {
    for k in CHECKPOINT_KEYS {
        ensure!(
            !expected[k].is_null() && !actual[k].is_null() && actual[k] == expected[k],
            "checkpoint field {k}"
        );
    }
    ensure!(actual["slot_complete"] == true, "incomplete checkpoint");
    Ok(())
}

const START: u64 = 266 * 432_000;
const CAR_BYTES: u64 = 396_186_095_544;
const PARENT_SHA: &str = "74025876e73cfaa97de9bc4672abc896d46ba10cd5d574da4ab548a97e307a51";
const WORKER_SHA: &str = "763f1aff1f752f0d9886f0f2324a73c9c66a154269d28931575744316bb2f220";
const PARENT_REV: &str = "6763de72d34a2fbb146401b6cca330d8e19f657a";
fn index_rows(raw: &[u8], first: u64, last: u64, car_bytes: u64) -> Result<(Vec<u64>, u64)> {
    ensure!(
        raw.len() == 432_000 * 12 && first >= START && first <= last && last < START + 432_000,
        "index interval"
    );
    let mut slots = Vec::new();
    let mut total = 0u64;
    let mut previous_end = None;
    for slot in first..=last {
        let o = (slot - START) as usize * 12;
        let offset = u64::from_le_bytes(raw[o..o + 8].try_into()?);
        let len = u32::from_le_bytes(raw[o + 8..o + 12].try_into()?) as u64;
        if len != 0 {
            ensure!(
                offset.checked_add(len).is_some_and(|end| end <= car_bytes),
                "out-of-bounds extent at {slot}"
            );
            if let Some(end) = previous_end {
                ensure!(offset == end, "noncontiguous raw extents at {slot}");
            }
            previous_end = offset.checked_add(len);
            slots.push(slot);
            total = total
                .checked_add(len)
                .context("index byte total overflow")?;
        } else {
            ensure!(offset == 0, "skipped row has a nonzero offset at {slot}");
        }
    }
    Ok((slots, total))
}
fn intermediate() -> Value {
    json!({"accounts_hash":"EXpr8NDEmUqwqofAJym25nvkvyZrmwt5i1k2PHideb6N","bank_hash":"G1q6zgK3DtCYeu4sFioNGwy5zfhxhW1bTBVwL9SRw9NY","capitalization":512822608603743859u64,"last_blockhash":"CAySg74t9gpKMGcsj5Z3jUnJKVzAdvwQFoZnDMjJT7JY","next_write_version":188211659243u64,"slot":115139016,"slot_complete":true,"tick_height":7368897088u64,"transaction_count":50031845814u64,"write_count":2793})
}
fn seam() -> Value {
    json!({"accounts_hash": "FGGSPiTbwXNWZS9ZBrx1NJuMRZnpe3gu3GqYVf88GXYo", "bank_hash": "G6BALiQeQYhXYfQM6Q1ZBbk1PEmEyva1mK5YMZNngPoz", "capitalization": 512822599087768694u64, "last_blockhash": "GPnruXAywSCFNQSgdj3oLfCTVeHRsGTLXbduvrTwyQ3L", "next_write_version": 188224526877u64, "slot": 115143762, "slot_complete": true, "tick_height": 7369200832u64, "transaction_count": 50034614610u64, "write_count": 1603})
}
fn cold() -> Value {
    json!({"accounts_hash":"SRsecfKeWwM78dEJWopuTWussjjjeHtRMm7Kr32vutR","bank_hash":"5P5bC85j4vkp15C11ne6c38XSRmgBbaVcNGi3GhKHwr2","capitalization":512822620773657099u64,"last_blockhash":"6VTMvAicfXjQb25av4uQRATANSTBwP6y6Kw6e1ZvvPYd","next_write_version":188195934302u64,"slot":BOOT,"slot_complete":true,"tick_height":7368558976u64,"transaction_count":50028315420u64,"write_count":0})
}
fn old_warm() -> Value {
    let mut v = cold();
    v["next_write_version"] = json!(188191376711u64);
    v["write_count"] = json!(1559);
    v
}
fn packet_scope(p: &Value) -> Result<()> {
    ensure!(
        p["schema"] == "foundation-266-115150480-retained-source-inputs-v1"
            && p["epoch"] == 266
            && p["bootstrap"] == BOOT
            && p["first"] == FIRST
            && p["seam"] == SEAM
            && p["recorded_first"] == NEW_FIRST
            && p["last"] == LAST
            && p["car_bytes"] == CAR_BYTES,
        "input scope"
    );
    for k in [
        "fresh_terminal_metadata_authenticated",
        "archive_payload_read",
        "snapshot_payload_read",
        "replay_admitted",
        "publication_authorized",
    ] {
        ensure!(p[k] == false, "unexpected authority {k}");
    }
    checkpoint(&p["expected_cold"], &cold())?;
    checkpoint(&p["expected_seam"], &seam())?;
    checkpoint(&p["expected_intermediate"], &intermediate())?;
    checkpoint(&p["old_warm_reference"], &old_warm())?;
    Ok(())
}
fn closure(p: &Value, t: &Value, c: &Value, d: &Value) -> Result<()> {
    ensure!(
        t["schema"] == "foundation-epoch266-115143762-retained-disk-terminal-v1"
            && t["state"] == "checkpoint-verified"
            && t["epoch"] == 266
            && t["bootstrap_slot"] == BOOT
            && t["first_slot"] == FIRST
            && t["first_recorded_slot"] == FIRST
            && t["last_slot"] == SEAM
            && t["recorded_positions"] == 10029
            && t["failure"].is_null(),
        "terminal scope"
    );
    ensure!(
        iid(&t["invocation_id"])
            && t["invocation_id"] == PRODUCER
            && c["producer_invocation"] == PRODUCER
            && iid(&c["verifier_invocation"])
            && c["verifier_invocation"] == VERIFIER
            && d["verifier_invocation"] == c["verifier_invocation"],
        "producer/verifier identity"
    );
    ensure!(
        t["boot_id"] == "6d947943ee2d44eaa0b5bf86f46c9f1f"
            && t["producer_drained"] == true
            && t["guard_drained"] == true
            && t["producer"]["Result"] == "success"
            && t["producer"]["ExecMainStatus"] == "0"
            && t["producer"]["MainPID"] == "0"
            && t["producer"]["ControlGroup"] == ""
            && t["guard"]["MainPID"] == "0"
            && t["guard"]["ControlGroup"] == "",
        "closed owners"
    );
    // The accepted guard drained after producer completion; do not invent a successful guard exit.
    ensure!(
        c["terminal"] == p["terminal"]
            && d["completion"] == p["completion"]
            && !c["launch"].is_null()
            && d["launch"] == c["launch"],
        "closed receipt bindings"
    );
    ensure!(
        c["full_poh_verified"] == true
            && c["positions"] == 10029
            && c["blocks"] == 7400
            && c["skipped_slots"] == 2629
            && d["guarded_producer_closed"] == true
            && !text(d, "pid1_success_cursor")?.is_empty(),
        "PoH/physical drain"
    );
    for v in [t, c, d] {
        ensure!(v["publication_authorized"] == false, "private predecessor");
    }
    checkpoint(&t["private_output"]["terminal_checkpoint"], &seam())?;
    checkpoint(&t["private_output"]["bootstrap_checkpoint"], &cold())?;
    for k in ["archive", "manifest"] {
        ensure!(
            c[k] == t["private_output"][k] && text(&c[k], "sha256")?.len() == 64,
            "output cross-binding"
        );
    }
    Ok(())
}
fn predecessor_overlap(
    p: &Value,
    c: &Value,
    full: &Value,
    strict: &Value,
    old: &Value,
) -> Result<()> {
    ensure!(
        c["schema"] == "foundation-epoch266-115143762-independent-private-full-and-overlap-v1"
            && c["strict_overlap_verified"] == true
            && c["overlap_positions"] == 5283
            && c["full_poh"] == p["full_poh"]
            && c["strict_overlap"] == p["strict_overlap"]
            && full["schema"] == "foundation-epoch266-115143762-independent-private-poh-v1",
        "completed predecessor"
    );
    for k in [
        "terminal",
        "launch",
        "producer_invocation",
        "verifier_invocation",
        "reader",
        "tip",
        "archive",
        "manifest",
        "positions",
        "blocks",
        "skipped_slots",
        "full_poh_verified",
        "publication_authorized",
    ] {
        ensure!(!full[k].is_null() && full[k] == c[k], "predecessor PoH {k}");
    }
    ensure!(
        strict["schema"] == "foundation-epoch266-115143762-strict-retained-overlap-v1"
            && strict["epoch"] == 266
            && strict["first_slot"] == FIRST
            && strict["last_slot"] == 115139016
            && strict["positions"] == 5283
            && strict["blocks"] == 4000
            && strict["skipped_slots"] == 1283
            && strict["strict_overlap_accepted"] == true
            && strict["publication_authorized"] == false
            && strict["raw_write_start"] == cold()["next_write_version"]
            && strict["raw_write_end_exclusive"] == intermediate()["next_write_version"]
            && strict["normalized_sha256"]
                == "2ea3e77d9f8e183fda67d172e3a44829fc5313a74bbc59a27f1e18b6fa108390"
            && strict["successor_archive"] == full["archive"]
            && strict["successor_invocation"] == PRODUCER
            && strict["successor"] == p["terminal"]
            && strict["successor_full_poh"] == p["full_poh"]
            && strict["predecessor_archive"] == old["closed_predecessor"]["archive"]
            && strict["predecessor"] == old["closed_predecessor"]["terminal"]
            && strict["predecessor_full_poh"] == old["closed_predecessor"]["completion"]
            && strict["predecessor_verified_drain"] == old["closed_predecessor"]["drain"],
        "predecessor strict overlap"
    );
    checkpoint(&old["overlap"]["checkpoint"], &intermediate())?;
    Ok(())
}
fn cold_bank(b: &Value) -> Result<()> {
    ensure!(
        b["producer_drained"] == true
            && b["guard_drained"] == true
            && !text(b, "pid1_success_cursor")?.is_empty()
            && b["result"]["comparison"]["consensus_match"] == true
            && b["result"]["comparison"]["differing_consensus_fields"] == json!([])
            && b["result"]["comparison"]["write_version_cursor_match"] == false
            && b["result"]["replay_entries_processed"] == 0
            && b["result"]["invocation_id"] == "0c406972016a4817bd718155e8931de5"
            && b["publication_authorized"] == false,
        "genuine zero-entry Bank"
    );
    checkpoint(&b["result"]["checkpoint"], &cold())?;
    checkpoint(&b["result"]["reference"], &old_warm())?;
    Ok(())
}
const BOOTSTRAP_GENERATION: u64 = 1_641_767_236_403_795;

fn matching_bootstrap_generations(source: &Value, custody: &Value) -> bool {
    source.as_str() == Some(BOOTSTRAP_GENERATION.to_string().as_str())
        && custody.as_u64() == Some(BOOTSTRAP_GENERATION)
}

fn held_files(p: &Value, profile: &Value, t: &Value, custody: &Value) -> Result<Vec<Value>> {
    ensure!(
        custody["epoch"] == 266
            && custody["slot"] == BOOT
            && custody["single_copy"] == true
            && custody["producer_drained"] == true
            && custody["readback_drained"] == true
            && custody["publication_authorized"] == false
            && custody["bytes"] == 16_462_310_613u64
            && custody["generation"].as_u64() == Some(BOOTSTRAP_GENERATION)
            && custody["sha256"]
                == "1ecf04147e8fa7515a2a280af63aeac567c45a8a57b8ab0771a07bb50749eea2",
        "flat bootstrap custody"
    );
    let declared = p["held_inputs"].as_array().context("held inputs")?;
    let bindings = profile["readonly_bindings"]
        .as_array()
        .context("readonly bindings")?;
    ensure!(declared.len() == 8 && bindings.len() == 6, "exact held set");
    let mut expected = Vec::new();
    for k in ["archive", "manifest"] {
        let r = &t["private_output"][k];
        expected.push(json!({"kind":k,"path":r["path"],"identity":r["identity"],"uid":1000,"gid":1000,"mode":0o600}));
    }
    for r in bindings {
        let mut id = r.clone();
        id["bytes"] = r["size"].clone();
        let matches = declared
            .iter()
            .filter(|v| v["path"] == r["path"])
            .collect::<Vec<_>>();
        ensure!(matches.len() == 1, "missing/duplicate binding");
        let row = matches[0];
        same_identity(&row["identity"], &id)?;
        ensure!(
            row["kind"] == r["kind"]
                && row["sha256"] == r["sha256"]
                && row["uid"] == 0
                && number(row, "mode")? & 0o222 == 0,
            "readonly held provenance"
        );
        expected.push(row.clone());
    }
    ensure!(&expected == declared, "held set order/identity");
    let boot = declared
        .iter()
        .filter(|r| r["kind"] == "bootstrap")
        .collect::<Vec<_>>();
    ensure!(
        boot.len() == 1
            && boot[0]["path"] == custody["path"]
            && boot[0]["sha256"] == custody["sha256"]
            && boot[0]["uid"] == 0
            && boot[0]["gid"] == 1000
            && boot[0]["mode"] == 0o440,
        "bootstrap binding"
    );
    same_identity(&boot[0]["identity"], custody)?;
    let mut out = Vec::new();
    for r in declared {
        let path = Path::new(text(r, "path")?);
        let m = fs::symlink_metadata(path)?;
        ensure!(
            path.is_absolute()
                && path.canonicalize()? == path
                && m.is_file()
                && m.nlink() == 1
                && u64::from(m.uid()) == number(r, "uid")?
                && u64::from(m.gid()) == number(r, "gid")?
                && u64::from(m.mode() & 0o7777) == number(r, "mode")?,
            "held inode custody"
        );
        same_identity(&identity(&m), &r["identity"])?;
        out.push(json!({"path":path,"fingerprint":fingerprint(&m)}));
    }
    Ok(out)
}
fn slots(v: &Value) -> Result<Vec<u64>> {
    v.as_array()
        .context("slot array")?
        .iter()
        .map(|s| s.as_u64().context("noninteger slot"))
        .collect()
}
fn response<'a>(q: &Value, r: &'a Value) -> Result<&'a Value> {
    ensure!(
        q["jsonrpc"] == "2.0"
            && r["jsonrpc"] == "2.0"
            && !q["id"].is_null()
            && q["id"] == r["id"]
            && r.get("error").is_none(),
        "RPC response binding"
    );
    Ok(&r["result"])
}
fn page(p: &Value, q: &Value, r: &Value, low: u64, high: u64) -> Result<Vec<u64>> {
    ensure!(
        p["first"] == low
            && p["last"] == high
            && q["method"] == "getBlocks"
            && q["params"] == json!([low,high,{"commitment":"finalized"}]),
        "page scope/commitment"
    );
    let s = slots(response(q, r)?)?;
    ensure!(
        s.iter().all(|n| (low..=high).contains(n))
            && s.windows(2).all(|w| w[0] < w[1])
            && p["count"] == s.len(),
        "page order/count"
    );
    Ok(s)
}
fn census(inputs: &mut Inputs, p: &Value, c: &Value, expected: &[u64]) -> Result<Value> {
    ensure!(
        c["schema"] == "foundation-266-115150480-index-finalized-comparison-v1"
            && c["epoch"] == 266
            && c["first_slot"] == NEW_FIRST
            && c["last_slot"] == LAST
            && c["blocks"] == 5800
            && c["skips"] == 918
            && c["indexed_bytes"] == 6_189_736_537u64
            && c["predecessor"] == p["terminal"]
            && c["raw_index"] == p["raw_index"]
            && c["replay_admitted"] == false
            && c["terminal_snapshot_metadata_refreshed"] == false,
        "census totals/authority"
    );
    let pages = c["pages"].as_array().context("pages")?;
    ensure!(
        pages.len() == 27 && expected.len() == 5800,
        "complete pages"
    );
    let mut actual = Vec::new();
    for (v, low) in pages.iter().zip((NEW_FIRST..=LAST).step_by(256)) {
        actual.extend(page(
            v,
            &inputs.json(&v["request"])?,
            &inputs.json(&v["response"])?,
            low,
            (low + 255).min(LAST),
        )?);
    }
    ensure!(actual == expected, "raw/finalized slots");
    let e = &c["edges"];
    ensure!(e.as_object().context("edges")?.len() == 3, "edge set");
    let mut edges = BTreeMap::new();
    for slot in [SEAM, NEW_FIRST, LAST] {
        let v = &e[slot.to_string()];
        let q = inputs.json(&v["request"])?;
        let r = inputs.json(&v["response"])?;
        ensure!(
            q["method"] == "getBlock"
                && q["params"]
                    == json!([slot,{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}]),
            "edge request"
        );
        let edge = response(&q, &r)?;
        ensure!(edge.is_object(), "edge result");
        for k in [
            "blockhash",
            "parentSlot",
            "previousBlockhash",
            "blockHeight",
            "blockTime",
        ] {
            ensure!(!edge[k].is_null() && edge[k] == v[k], "edge metadata {k}");
        }
        edges.insert(slot.to_string(), edge.clone());
    }
    let edges = json!(edges);
    ensure!(
        edges[SEAM.to_string()]["blockhash"] == seam()["last_blockhash"]
            && edges[SEAM.to_string()]["parentSlot"] == 115143761
            && edges[SEAM.to_string()]["blockHeight"] == 103859000
            && edges[NEW_FIRST.to_string()]["parentSlot"] == SEAM
            && edges[NEW_FIRST.to_string()]["previousBlockhash"] == seam()["last_blockhash"]
            && edges[NEW_FIRST.to_string()]["blockhash"]
                == "J1oG1efweKMSCSSYqMJymqz92CaBSxA6e3Z16B3cLF7o"
            && edges[NEW_FIRST.to_string()]["blockHeight"] == 103859001
            && edges[LAST.to_string()]["blockhash"]
                == "J1yLyX8qqDxmmtXHew1xumB1LFdenNUF6hS6puUTEXTA"
            && edges[LAST.to_string()]["blockHeight"] == 103864800
            && edges[LAST.to_string()]["parentSlot"] == expected[expected.len() - 2],
        "edge continuity"
    );
    Ok(edges)
}
fn cached_endpoint(listing: &Value, p: &Value) -> Result<Value> {
    let name =
        "114910768/hourly/snapshot-115150480-GqHUR2h7JH8RzCGZyZ71PEqGzXcUnZFKZtQMudUgLoMH.tar.zst";
    let rows = listing
        .as_array()
        .context("cached listing")?
        .iter()
        .filter(|r| r["metadata"]["name"] == name)
        .collect::<Vec<_>>();
    ensure!(rows.len() == 1, "endpoint count");
    let r = rows[0];
    let m = &r["metadata"];
    ensure!(
        m["bucket"] == "mainnet-beta-ledger-us-ny5"
            && m["generation"] == "1641767238769383"
            && m["size"] == "16533797761"
            && m["md5Hash"] == "lsxpEHdQNntgqgVPPxrWIg=="
            && m["crc32c"] == "C4NCTg=="
            && r["type"] == "cloud_object"
            && r["url"] == format!("gs://mainnet-beta-ledger-us-ny5/{name}#1641767238769383")
            && *r == p["cached_endpoint"]
            && p["fresh_terminal_metadata_authenticated"] == false,
        "cached identity/authority"
    );
    Ok(r.clone())
}
fn provenance(inputs: &mut Inputs, p: &Value, profile: &Value) -> Result<Value> {
    ensure!(
        profile["prepared_source"] == p["prior_source"]
            && profile["bootstrap_custody"] == p["custody"]
            && profile["bootstrap_bank_witness"] == p["cold_bank"]
            && profile["compiled_source"] == p["parent_build"]
            && profile["merged_source"] == p["parent_source"]
            && profile["node"]["sha256"] == PARENT_SHA
            && profile["worker"]["sha256"] == WORKER_SHA,
        "profile provenance"
    );
    let b = inputs.json(&p["parent_build"])?;
    let s = inputs.json(&p["parent_source"])?;
    ensure!(
        b["tests_passed"] == true
            && b["cgroup_drained"] == true
            && b["mount_drained"] == true
            && b["systemd"]["Result"] == "success"
            && b["systemd"]["MainPID"] == "0"
            && b["systemd"]["ControlGroup"] == ""
            && !text(&b, "pid1_success_cursor")?.is_empty()
            && b["artifact"]["sha256"] == PARENT_SHA
            && b["worker"]["sha256"] == WORKER_SHA
            && b["revision"] == PARENT_REV
            && b["effective_node_features"] == json!([])
            && s["compiled_source"] == PARENT_REV
            && s["qualified_parent"] == b["artifact"]
            && s["qualified_worker"] == b["worker"]
            && s["native_verification"] == p["parent_build"]
            && s["qualified_source_manifest"] == b["source_manifest"],
        "qualified parent history"
    );
    let m = inputs.json(&b["source_manifest"])?;
    ensure!(
        m["source"] == PARENT_REV
            && m["blobs"]
                .as_array()
                .context("source blobs")?
                .iter()
                .any(|v| v["path"] == "jetstreamer-node/src/main.rs"
                    && v["sha256"]
                        == "70ed36d5e968dcac4893146c3a8856f17d8dcc65a52ec74d01195094af940300"),
        "parent manifest"
    );
    Ok(
        json!({"build":p["parent_build"],"source":p["parent_source"],"source_manifest":b["source_manifest"],"revision":PARENT_REV,"parent":profile["node"],"worker":profile["worker"],"new_scope_namespace_qualified":false,"new_scope_runtime_qualified":false}),
    )
}
fn run(packet: &Path, out: &Path) -> Result<()> {
    ensure!(
        out.is_absolute()
            && !out.exists()
            && out.parent().context("output parent")?.canonicalize()? == out.parent().unwrap(),
        "new canonical output required"
    );
    let mut inputs = Inputs::default();
    let packet_ref = json!({"path":packet,"sha256":PACKET_SHA});
    let p = inputs.json(&packet_ref)?;
    packet_scope(&p)?;
    let profile = inputs.json(&p["profile"])?;
    let t = inputs.json(&p["terminal"])?;
    let c = inputs.json(&p["completion"])?;
    let d = inputs.json(&p["drain"])?;
    closure(&p, &t, &c, &d)?;
    let custody = inputs.json(&p["custody"])?;
    cold_bank(&inputs.json(&p["cold_bank"])?)?;
    let held = held_files(&p, &profile, &t, &custody)?;
    let provenance = provenance(&mut inputs, &p, &profile)?;
    let old = inputs.json(&p["prior_source"])?;
    let full = inputs.json(&p["full_poh"])?;
    let strict = inputs.json(&p["strict_overlap"])?;
    predecessor_overlap(&p, &c, &full, &strict, &old)?;
    let previous_packet = inputs.json(&p["prior_inputs"])?;
    let initial = inputs.json(&p["initial_source"])?;
    ensure!(
        old["source_inputs"] == p["prior_inputs"]
            && previous_packet["prior_source"] == p["initial_source"]
            && old["bootstrap_custody"] == p["custody"]
            && old["cold_bank"] == p["cold_bank"],
        "retained lineage"
    );
    let mut prior_finalized = slots(&initial["finalized_slots"])?;
    prior_finalized.extend(slots(&old["finalized_new_slots"])?);
    let raw = inputs.bytes(&p["raw_index"])?;
    ensure!(
        p["raw_index"]["sha256"]
            == "9a78c74ecedbaf592c7650a32148b478a1ef937eb9c19fc7b4e70435d6759b75"
            && old["raw_index"]["sha256"] == p["raw_index"]["sha256"],
        "raw provenance"
    );
    let (all, nbytes) = index_rows(&raw, FIRST, LAST, CAR_BYTES)?;
    let (prior, obytes) = index_rows(&raw, FIRST, SEAM, CAR_BYTES)?;
    let (new, nnew) = index_rows(&raw, NEW_FIRST, LAST, CAR_BYTES)?;
    ensure!(
        all.len() == 13200
            && prior.len() == 7400
            && new.len() == 5800
            && nbytes == 12_135_966_440
            && obytes == 5_946_229_903
            && nnew == 6_189_736_537
            && all == [prior.clone(), new.clone()].concat()
            && prior_finalized == prior
            && old["epoch"] == 266
            && old["bootstrap_slot"] == BOOT
            && old["first_slot"] == FIRST
            && old["last_slot"] == SEAM
            && old["positions"] == 10029
            && old["blocks"] == 7400
            && old["skips"] == 2629
            && old["indexed_bytes"] == obytes
            && initial["raw_index_census_verified"] == true
            && initial["raw_index"]["sha256"] == p["raw_index"]["sha256"],
        "retained/disjoint membership"
    );
    ensure!(
        old["finalized_edges"][SEAM.to_string()]["blockhash"] == seam()["last_blockhash"]
            && matching_bootstrap_generations(
                &initial["input_metadata"]["bootstrap"]["generation"],
                &custody["generation"]
            )
            && initial["input_metadata"]["bootstrap"]["accounts_hash"] == cold()["accounts_hash"],
        "old endpoint/bootstrap"
    );
    let nc = inputs.json(&p["new_census"])?;
    let edges = census(&mut inputs, &p, &nc, &new)?;
    let listing = inputs.json(&p["cached_listing"])?;
    let endpoint = cached_endpoint(&listing, &p)?;
    let result = json!({"schema":"foundation-266-115150480-retained-source-candidate-v1","epoch":266,
 "bootstrap_slot":BOOT,"first_slot":FIRST,"recorded_first_slot":FIRST,"new_segment_first_slot":NEW_FIRST,"last_slot":LAST,"positions":16747,"blocks":13200,"skips":3547,"indexed_bytes":nbytes,
 "overlap":{"first":FIRST,"last":SEAM,"positions":10029,"blocks":7400,"skips":2629,"strict_comparison_required":true,"comparison_scope":"all 10029 overlap positions and every archive record field","all_ten_checkpoint_fields_required":true,"checkpoint":seam(),"intermediate_checkpoint":intermediate()},
 "new_segment":{"first":NEW_FIRST,"last":LAST,"positions":6718,"blocks":5800,"skips":918,"indexed_bytes":nnew},
 "cursor_policy":{"normalize":false,"cold":cold(),"seam":seam(),"intermediate":intermediate(),"historical_warm_reference":old_warm(),"historical_cold_minus_warm":4557591,"historical_delta_may_be_applied":false},
 "source_inputs":packet_ref,"metadata_refs":inputs.refs,"raw_index":p["raw_index"],"finalized_new_slots":new,"finalized_edges":edges,"bootstrap_custody":p["custody"],"cold_bank":p["cold_bank"],
 "closed_predecessor":{"terminal":p["terminal"],"completion":p["completion"],"full_poh":p["full_poh"],"strict_overlap":p["strict_overlap"],"drain":p["drain"],"archive":c["archive"],"manifest":c["manifest"],"guard_exit_record":t["guard"]},"held_identities":held,"runtime_provenance":provenance,
 "target_snapshot":{"cached_listing":p["cached_listing"],"row":endpoint,"authority":"retained historical NY5 listing; not freshly authenticated","fresh_metadata_authenticated":false},
 "required_before_replay":["qualified source build and actual metadata execution","explicit target-checkpoint provenance acceptance or authenticated metadata","new-scope namespace/noexec fixture","same cold Bank ten-field attestation in actual replay","qualified native/collector/fleet/guard/terminal/full-PoH/strict-overlap controls","fresh full resource fit and guarded admission"],
 "new_snapshot_payload_bytes":0,"archive_payload_read":false,"snapshot_payload_read":false,"current_replay_verified":false,"strict_overlap_verified":false,"new_runtime_qualified":false,"replay_admitted":false,"publication_authorized":false});
    inputs.recheck()?;
    ensure!(
        held_files(&p, &profile, &t, &custody)? == held,
        "held identities changed before write"
    );
    let mut bytes = serde_json::to_vec_pretty(&result)?;
    bytes.push(b'\n');
    let mut f = OpenOptions::new()
        .create_new(true)
        .write(true)
        .mode(0o400)
        .open(out)?;
    f.write_all(&bytes)?;
    f.sync_all()?;
    File::open(out.parent().context("output parent")?)?.sync_all()?;
    println!("{} {}", sha(&bytes), out.display());
    Ok(())
}
fn main() -> Result<()> {
    let a = std::env::args_os().skip(1).collect::<Vec<_>>();
    ensure!(
        a.len() == 2,
        "usage: epoch266_115150480_retained_source INPUTS_JSON NEW_OUTPUT_JSON"
    );
    run(&PathBuf::from(&a[0]), &PathBuf::from(&a[1]))
}
#[cfg(test)]
mod tests {
    use super::*;
    fn packet() -> Value {
        json!({"schema":"foundation-266-115150480-retained-source-inputs-v1","epoch":266,"bootstrap":BOOT,"first":FIRST,"seam":SEAM,"recorded_first":NEW_FIRST,"last":LAST,"car_bytes":CAR_BYTES,"expected_cold":cold(),"expected_seam":seam(),"expected_intermediate":intermediate(),"old_warm_reference":old_warm(),"fresh_terminal_metadata_authenticated":false,"archive_payload_read":false,"snapshot_payload_read":false,"replay_admitted":false,"publication_authorized":false})
    }
    #[test]
    fn packet_rejects_scope_and_authority_escalation() {
        let p = packet();
        packet_scope(&p).unwrap();
        for k in [
            "epoch",
            "bootstrap",
            "first",
            "seam",
            "recorded_first",
            "last",
            "car_bytes",
        ] {
            let mut v = p.clone();
            v[k] = json!(1);
            assert!(packet_scope(&v).is_err());
        }
        for k in [
            "fresh_terminal_metadata_authenticated",
            "archive_payload_read",
            "snapshot_payload_read",
            "replay_admitted",
            "publication_authorized",
        ] {
            let mut v = p.clone();
            v[k] = json!(true);
            assert!(packet_scope(&v).is_err());
        }
    }
    #[test]
    fn checkpoint_rejects_every_missing_or_changed_field() {
        for a in [cold(), intermediate(), seam(), old_warm()] {
            checkpoint(&a, &a).unwrap();
            for k in CHECKPOINT_KEYS {
                let mut b = a.clone();
                b.as_object_mut().unwrap().remove(k);
                assert!(checkpoint(&b, &a).is_err());
                b[k] = json!("changed");
                assert!(checkpoint(&b, &a).is_err());
            }
        }
    }
    #[test]
    fn identity_rejects_all_five_drifts_and_absence() {
        let a = json!({"device":1,"inode":2,"bytes":3,"mtime_ns":4,"ctime_ns":5});
        same_identity(&a, &a).unwrap();
        for k in ["device", "inode", "bytes", "mtime_ns", "ctime_ns"] {
            let mut b = a.clone();
            b[k] = json!(999);
            assert!(same_identity(&b, &a).is_err());
            b.as_object_mut().unwrap().remove(k);
            assert!(same_identity(&b, &a).is_err());
        }
    }
    fn row(raw: &mut [u8], slot: u64, off: u64, len: u32) {
        let n = (slot - START) as usize * 12;
        raw[n..n + 8].copy_from_slice(&off.to_le_bytes());
        raw[n + 8..n + 12].copy_from_slice(&len.to_le_bytes());
    }
    #[test]
    fn raw_index_rejects_bounds_gaps_overflow_and_false_skips() {
        let mut b = vec![0u8; 432000 * 12];
        row(&mut b, FIRST, 10, 5);
        row(&mut b, FIRST + 2, 15, 7);
        assert_eq!(
            index_rows(&b, FIRST, FIRST + 2, 22).unwrap(),
            (vec![FIRST, FIRST + 2], 12)
        );
        assert!(index_rows(&b, FIRST, FIRST + 2, 21).is_err());
        row(&mut b, FIRST + 2, 16, 7);
        assert!(index_rows(&b, FIRST, FIRST + 2, 23).is_err());
        row(&mut b, FIRST + 2, 15, 7);
        row(&mut b, FIRST + 1, 1, 0);
        assert!(index_rows(&b, FIRST, FIRST + 2, 22).is_err());
        row(&mut b, FIRST + 1, 0, 0);
        row(&mut b, FIRST, u64::MAX, 5);
        assert!(index_rows(&b, FIRST, FIRST + 2, u64::MAX).is_err());
        assert!(index_rows(&b, START - 1, FIRST, 22).is_err());
        assert!(index_rows(&b, FIRST, START + 432000, 22).is_err());
        assert!(index_rows(&b[..12], FIRST, FIRST + 2, 22).is_err());
    }
    #[test]
    fn pages_reject_foreign_scope_commitment_id_order_and_duplicates() {
        let p = json!({"first":10,"last":13,"count":3});
        let q = json!({"jsonrpc":"2.0","method":"getBlocks","id":7,"params":[10,13,{"commitment":"finalized"}]});
        let r = json!({"jsonrpc":"2.0","id":7,"result":[10,12,13]});
        assert_eq!(page(&p, &q, &r, 10, 13).unwrap(), vec![10, 12, 13]);
        for s in [
            json!([10, 10, 13]),
            json!([12, 10, 13]),
            json!([9, 12, 13]),
            json!([10, 12]),
        ] {
            let mut v = r.clone();
            v["result"] = s;
            assert!(page(&p, &q, &v, 10, 13).is_err());
        }
        let mut v = q.clone();
        v["params"][2]["commitment"] = json!("confirmed");
        assert!(page(&p, &v, &r, 10, 13).is_err());
        assert!(page(&p, &q, &r, 11, 13).is_err());
        for (k, v) in [
            ("id", json!(8)),
            ("error", Value::Null),
            ("jsonrpc", json!("1.0")),
        ] {
            let mut b = r.clone();
            b[k] = v;
            assert!(page(&p, &q, &b, 10, 13).is_err());
        }
    }
    #[test]
    fn verifier_id_rejects_missing_short_uppercase_and_nonhex() {
        assert!(iid(&json!(VERIFIER)));
        for v in [
            Value::Null,
            json!(""),
            json!("a".repeat(31)),
            json!("A".repeat(32)),
            json!("z".repeat(32)),
        ] {
            assert!(!iid(&v));
        }
    }
    fn closed() -> (Value, Value, Value, Value) {
        let p =
            json!({"terminal":{"path":"t","sha256":"t"},"completion":{"path":"c","sha256":"c"}});
        let t = json!({"schema":"foundation-epoch266-115143762-retained-disk-terminal-v1","state":"checkpoint-verified","epoch":266,"bootstrap_slot":BOOT,"first_slot":FIRST,"first_recorded_slot":FIRST,"last_slot":SEAM,"recorded_positions":10029,"failure":null,"invocation_id":PRODUCER,"boot_id":"6d947943ee2d44eaa0b5bf86f46c9f1f","producer_drained":true,"guard_drained":true,"producer":{"Result":"success","ExecMainStatus":"0","MainPID":"0","ControlGroup":""},"guard":{"Result":"exit-code","ExecMainStatus":"1","MainPID":"0","ControlGroup":""},"publication_authorized":false,"private_output":{"terminal_checkpoint":seam(),"bootstrap_checkpoint":cold(),"archive":{"sha256":"a".repeat(64)},"manifest":{"sha256":"b".repeat(64)}}});
        let c = json!({"terminal":p["terminal"],"producer_invocation":PRODUCER,"verifier_invocation":VERIFIER,"launch":{"path":"l","sha256":"l"},"full_poh_verified":true,"positions":10029,"blocks":7400,"skipped_slots":2629,"publication_authorized":false,"archive":t["private_output"]["archive"],"manifest":t["private_output"]["manifest"]});
        let d = json!({"completion":p["completion"],"launch":c["launch"],"verifier_invocation":VERIFIER,"guarded_producer_closed":true,"pid1_success_cursor":"cursor","publication_authorized":false});
        (p, t, c, d)
    }
    #[test]
    fn closure_rejects_partial_foreign_or_unclosed_receipts() {
        let (p, t, c, d) = closed();
        closure(&p, &t, &c, &d).unwrap();
        for (k, v) in [
            ("full_poh_verified", json!(false)),
            ("positions", json!(5282)),
            ("blocks", json!(3999)),
            ("skipped_slots", json!(1282)),
            ("producer_invocation", json!("a".repeat(32))),
            ("verifier_invocation", Value::Null),
            ("terminal", json!({})),
            ("archive", json!({})),
        ] {
            let mut b = c.clone();
            b[k] = v;
            assert!(closure(&p, &t, &b, &d).is_err());
        }
        for (k, v) in [
            ("completion", json!({})),
            ("launch", json!({})),
            ("pid1_success_cursor", json!("")),
            ("guarded_producer_closed", json!(false)),
            ("verifier_invocation", json!("b".repeat(32))),
        ] {
            let mut b = d.clone();
            b[k] = v;
            assert!(closure(&p, &t, &c, &b).is_err());
        }
        for (k, v) in [
            ("guard_drained", json!(false)),
            ("producer_drained", json!(false)),
            ("boot_id", json!("foreign")),
            ("failure", json!("failure")),
        ] {
            let mut b = t.clone();
            b[k] = v;
            assert!(closure(&p, &b, &c, &d).is_err());
        }
    }
    #[test]
    fn cold_bank_keeps_all_ten_fields_without_cursor_translation() {
        let b = json!({"producer_drained":true,"guard_drained":true,"pid1_success_cursor":"cursor","publication_authorized":false,"result":{"comparison":{"consensus_match":true,"differing_consensus_fields":[],"write_version_cursor_match":false},"replay_entries_processed":0,"invocation_id":"0c406972016a4817bd718155e8931de5","checkpoint":cold(),"reference":old_warm()}});
        cold_bank(&b).unwrap();
        for k in CHECKPOINT_KEYS {
            let mut v = b.clone();
            v["result"]["checkpoint"][k] = json!("changed");
            assert!(cold_bank(&v).is_err());
        }
        let mut v = b.clone();
        v["result"]["checkpoint"] = old_warm();
        assert!(cold_bank(&v).is_err());
        v = b.clone();
        v["result"]["replay_entries_processed"] = json!(1);
        assert!(cold_bank(&v).is_err());
    }
    #[test]
    fn cached_metadata_cannot_claim_fresh_auth_or_change_generation() {
        let name = "114910768/hourly/snapshot-115150480-GqHUR2h7JH8RzCGZyZ71PEqGzXcUnZFKZtQMudUgLoMH.tar.zst";
        let row = json!({"type":"cloud_object","url":format!("gs://mainnet-beta-ledger-us-ny5/{name}#1641767238769383"),"metadata":{"name":name,"bucket":"mainnet-beta-ledger-us-ny5","generation":"1641767238769383","size":"16533797761","md5Hash":"lsxpEHdQNntgqgVPPxrWIg==","crc32c":"C4NCTg=="}});
        let p = json!({"cached_endpoint":row,"fresh_terminal_metadata_authenticated":false});
        let listing = json!([row]);
        cached_endpoint(&listing, &p).unwrap();
        let mut b = p.clone();
        b["fresh_terminal_metadata_authenticated"] = json!(true);
        assert!(cached_endpoint(&listing, &b).is_err());
        for k in ["generation", "size", "md5Hash", "crc32c", "name", "bucket"] {
            let mut b = listing.clone();
            b[0]["metadata"][k] = json!("changed");
            assert!(cached_endpoint(&b, &p).is_err());
        }
        assert!(cached_endpoint(&json!([row, row]), &p).is_err());
        assert!(cached_endpoint(&json!([]), &p).is_err());
    }
    #[test]
    fn bootstrap_generation_matches_each_receipt_schema() {
        let source = json!("1641767236403795");
        let custody = json!(1641767236403795u64);
        assert!(matching_bootstrap_generations(&source, &custody));
        assert!(!matching_bootstrap_generations(&custody, &source));
        assert!(!matching_bootstrap_generations(
            &source,
            &json!(1641767236403796u64)
        ));
        assert!(!matching_bootstrap_generations(
            &json!("01641767236403795"),
            &custody
        ));
        assert!(!matching_bootstrap_generations(&Value::Null, &Value::Null));
    }
    #[test]
    fn real_predecessor_rejects_altered_poh_or_strict_proofs() -> Result<()> {
        let mut inputs = Inputs::default();
        let p = inputs.json(&json!({"path":"/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/266-next-115150480/retained-source-v1/source-inputs.json","sha256":PACKET_SHA}))?;
        let c = inputs.json(&p["completion"])?;
        let full = inputs.json(&p["full_poh"])?;
        let strict = inputs.json(&p["strict_overlap"])?;
        let old = inputs.json(&p["prior_source"])?;
        predecessor_overlap(&p, &c, &full, &strict, &old)?;
        for k in [
            "launch",
            "verifier_invocation",
            "positions",
            "blocks",
            "skipped_slots",
            "full_poh_verified",
            "archive",
        ] {
            let mut v = full.clone();
            v[k] = Value::Null;
            assert!(predecessor_overlap(&p, &c, &v, &strict, &old).is_err());
        }
        for k in [
            "successor",
            "successor_invocation",
            "strict_overlap_accepted",
            "raw_write_start",
            "raw_write_end_exclusive",
            "predecessor_verified_drain",
            "normalized_sha256",
            "positions",
        ] {
            let mut v = strict.clone();
            v[k] = Value::Null;
            assert!(predecessor_overlap(&p, &c, &full, &v, &old).is_err());
        }
        Ok(())
    }
    #[test]
    fn count_and_cursor_domains_remain_distinct() {
        assert_eq!(SEAM - FIRST + 1, 10029);
        assert_eq!(LAST - NEW_FIRST + 1, 6718);
        assert_eq!(LAST - FIRST + 1, 16747);
        assert_eq!(7400 + 5800, 13200);
        assert_eq!(2629 + 918, 3547);
        assert_eq!(
            number(&cold(), "next_write_version").unwrap()
                - number(&old_warm(), "next_write_version").unwrap(),
            4557591
        );
        assert_eq!(cold()["write_count"], 0);
        assert_eq!(seam()["write_count"], 1603);
        assert_ne!(
            cold()["next_write_version"],
            old_warm()["next_write_version"]
        );
        assert_ne!(seam()["next_write_version"], cold()["next_write_version"]);
    }
}
