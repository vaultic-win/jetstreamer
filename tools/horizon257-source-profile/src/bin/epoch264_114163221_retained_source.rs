//! Inert next-source validator. Actual compilation and metadata/index execution belong to the operator.
//! No snapshot/archive payload, network, replay admission, or publication operations are implemented.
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

const PINS: &str = include_str!(
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114163221_native_source/pins.json"
);
const PINS_SHA: &str = "f5a27422c3105a9b0524fa70c57a3343f76be436535e177ab76d5c007554ad3a";
const FIRST: u64 = 114_128_537;
const SEAM: u64 = 114_156_709;
const LAST: u64 = 114_163_221;
const EPOCH_START: u64 = 264 * 432_000;
const CAR_BYTES: u64 = 459_422_737_957;
const RAW: &str =
    "/var/lib/jetstreamer/horizon264-114058310-slot-ranges-v1/epoch-264-slot-ranges.raw";
const RAW_SHA: &str = "c3f2979e58799fae329aa06e4aa93633f08143299b833bbd90df6b1851395511";

fn sha(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}
fn text<'a>(v: &'a Value, k: &str) -> Result<&'a str> {
    v[k].as_str().with_context(|| format!("string {k}"))
}
fn num(v: &Value, k: &str) -> Result<u64> {
    v[k].as_u64().with_context(|| format!("integer {k}"))
}
fn rpc_source(s: &str) -> Result<()> {
    let host = s
        .strip_prefix("https://")
        .context("HTTPS RPC only")?
        .split('/')
        .next()
        .context("RPC authority")?;
    ensure!(
        !host.is_empty()
            && s.is_ascii()
            && !s
                .chars()
                .any(|c| c.is_whitespace() || matches!(c, '@' | '?' | '#')),
        "credential-free RPC source"
    );
    Ok(())
}
fn header(v: &Value) -> Result<()> {
    ensure!(
        v.as_object().is_some_and(|m| m.len() == 5),
        "header-only object"
    );
    for k in ["blockhash", "previousBlockhash"] {
        let h = text(v, k)?;
        ensure!(
            (32..=44).contains(&h.len())
                && h.bytes().all(
                    |b| b"123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz".contains(&b)
                ),
            "base58 header hash"
        );
    }
    for k in ["parentSlot", "blockHeight", "blockTime"] {
        num(v, k)?;
    }
    Ok(())
}
fn stamp(m: &fs::Metadata) -> Value {
    json!([
        m.dev(),
        m.ino(),
        m.len(),
        m.mode(),
        m.uid(),
        m.gid(),
        m.nlink(),
        m.mtime(),
        m.mtime_nsec(),
        m.ctime(),
        m.ctime_nsec()
    ])
}
#[derive(Default)]
struct Inputs {
    seen: BTreeMap<String, (String, Value, bool)>,
}
impl Inputs {
    fn bytes(&mut self, r: &Value, immutable: bool) -> Result<Vec<u8>> {
        ensure!(
            r.as_object().is_some_and(|o| o.len() == 2),
            "reference fields"
        );
        let p = Path::new(text(r, "path")?);
        let h = text(r, "sha256")?;
        ensure!(
            h.len() == 64
                && h.bytes()
                    .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b)),
            "digest"
        );
        ensure!(p.is_absolute() && p.canonicalize()? == p, "canonical input");
        let raw = p == Path::new(RAW) && h == RAW_SHA;
        ensure!(
            raw || matches!(p.extension().and_then(|s| s.to_str()), Some("json" | "txt")),
            "metadata or exact original raw table only"
        );
        let cap = if raw { 6 << 20 } else { 2 << 20 };
        let mut f = File::open(p)?;
        let a = f.metadata()?;
        ensure!(
            a.is_file() && a.nlink() == 1 && a.len() > 0 && a.len() <= cap,
            "bounded regular file"
        );
        if immutable {
            ensure!(a.uid() == 0 && a.mode() & 0o222 == 0, "immutable receipt");
        }
        let mut b = Vec::new();
        (&mut f).take(cap + 1).read_to_end(&mut b)?;
        ensure!(
            stamp(&a) == stamp(&f.metadata()?)
                && stamp(&a) == stamp(&fs::symlink_metadata(p)?)
                && b.len() as u64 == a.len()
                && sha(&b) == h,
            "input identity/digest drift"
        );
        let value = (h.to_owned(), stamp(&a), immutable);
        if let Some(old) = self
            .seen
            .insert(p.to_string_lossy().into_owned(), value.clone())
        {
            ensure!(old == value, "conflicting input");
        }
        Ok(b)
    }
    fn json(&mut self, r: &Value) -> Result<Value> {
        Ok(serde_json::from_slice(&self.bytes(r, true)?)?)
    }
    fn recheck(&self) -> Result<()> {
        let mut other = Self::default();
        for (p, (h, _, immutable)) in &self.seen {
            other.bytes(&json!({"path":p,"sha256":h}), *immutable)?;
        }
        ensure!(
            self.seen == other.seen,
            "input identity changed before output"
        );
        Ok(())
    }
}

fn index(raw: &[u8], first: u64, last: u64) -> Result<(Vec<u64>, u64)> {
    ensure!(
        raw.len() == 432_000 * 12
            && EPOCH_START <= first
            && first <= last
            && last < EPOCH_START + 432_000,
        "raw extent"
    );
    let mut slots = Vec::new();
    let mut total = 0u64;
    let mut end = None;
    for slot in first..=last {
        let at = ((slot - EPOCH_START) * 12) as usize;
        let offset = u64::from_le_bytes(raw[at..at + 8].try_into()?);
        let len = u32::from_le_bytes(raw[at + 8..at + 12].try_into()?) as u64;
        if len == 0 {
            ensure!(offset == 0, "skip has extent");
            continue;
        }
        let next = offset.checked_add(len).context("raw overflow")?;
        ensure!(
            next <= CAR_BYTES && end.is_none_or(|old| old == offset),
            "CAR bounds/continuity"
        );
        end = Some(next);
        total = total.checked_add(len).context("byte overflow")?;
        slots.push(slot);
    }
    Ok((slots, total))
}

fn ref_at(path: &str, digest: &Value) -> Value {
    json!({"path":path,"sha256":digest})
}
fn named(i: &mut Inputs, pins: &Value, name: &str) -> Result<Value> {
    let path = format!("{}/{}", text(pins, "rpc_directory")?, name);
    let h = &pins["rpc_sha256"][name];
    ensure!(h.is_string(), "named archived RPC");
    // These genuine historical responses are user-owned, hash-pinned small JSON.
    Ok(serde_json::from_slice(&i.bytes(&ref_at(&path, h), false)?)?)
}
fn rpc(i: &mut Inputs, pins: &Value, q: Value) -> Result<Value> {
    let id = text(&q, "id")?;
    ensure!(
        named(i, pins, &format!("{id}.request.json"))? == q,
        "exact request"
    );
    let r = named(i, pins, &format!("{id}.response.json"))?;
    ensure!(
        r.as_object().is_some_and(|m| m.len() == 3)
            && r["id"] == q["id"]
            && r["jsonrpc"] == "2.0"
            && !r["result"].is_null(),
        "successful bound RPC"
    );
    Ok(r["result"].clone())
}
fn finalized(i: &mut Inputs, pins: &Value, new: &[u64]) -> Result<Value> {
    let capture = i.json(&pins["rpc_capture"])?;
    ensure!(
        capture["sha256"] == pins["rpc_sha256"]
            && capture["rpc_summary"] == pins["rpc_summary"]
            && capture["authenticated_gcs"] == false,
        "honest prior capture"
    );
    let mut found = Vec::new();
    for low in (SEAM + 1..=LAST).step_by(256) {
        let high = (low + 255).min(LAST);
        let a = rpc(
            i,
            pins,
            json!({"jsonrpc":"2.0","id":format!("blocks-{low}-{high}"),"method":"getBlocks","params":[low,high,{"commitment":"finalized"}]}),
        )?;
        let rows = a
            .as_array()
            .context("page array")?
            .iter()
            .map(|s| s.as_u64().context("integer slot"))
            .collect::<Result<Vec<_>>>()?;
        ensure!(
            rows.iter().all(|s| (low..=high).contains(s)) && rows.windows(2).all(|x| x[0] < x[1]),
            "page bounds/order"
        );
        found.extend(rows);
    }
    ensure!(
        found == new
            && new.len() == 6300
            && new.first() == Some(&(SEAM + 1))
            && new.last() == Some(&LAST),
        "all original-index/finalized slots equal"
    );
    let mut edges = serde_json::Map::new();
    for slot in [SEAM, new[0], new[new.len() - 2], LAST] {
        let r = rpc(
            i,
            pins,
            json!({"jsonrpc":"2.0","id":format!("block-{slot}"),"method":"getBlock","params":[slot,{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}]}),
        )?;
        header(&r)?;
        edges.insert(slot.to_string(), r);
    }
    let e = Value::Object(edges);
    let seam = &e[SEAM.to_string()];
    let first = &e[new[0].to_string()];
    let parent = &e[new[new.len() - 2].to_string()];
    let last = &e[LAST.to_string()];
    ensure!(
        first["parentSlot"] == SEAM
            && first["previousBlockhash"] == seam["blockhash"]
            && num(first, "blockHeight")? == num(seam, "blockHeight")? + 1,
        "first seam join"
    );
    ensure!(
        last["parentSlot"] == new[new.len() - 2]
            && last["previousBlockhash"] == parent["blockhash"]
            && num(last, "blockHeight")? == num(parent, "blockHeight")? + 1,
        "last parent join"
    );
    ensure!(
        num(last, "blockHeight")?.checked_sub(num(seam, "blockHeight")?) == Some(new.len() as u64)
            && parent["parentSlot"] == new[new.len() - 3],
        "full census height"
    );
    ensure!(
        seam["blockhash"]
            == pins["basis"]["expected_checkpoints"][SEAM.to_string()]["last_blockhash"]
            && last["blockhash"] == pins["rpc_summary"]["terminal_blockhash"],
        "native seam and target hashes"
    );
    Ok(e)
}
fn decimal(v: &Value) -> Result<String> {
    let n = if let Some(s) = v.as_str() {
        s.parse::<u64>()?
    } else {
        v.as_u64().context("unsigned integer")?
    };
    ensure!(n > 0, "nonzero integer");
    Ok(n.to_string())
}
fn metadata(raw: &Value, expected: &Value) -> Result<()> {
    for k in ["bucket", "name", "etag"] {
        ensure!(raw[k] == expected[k], "exact metadata identity {k}");
    }
    ensure!(
        decimal(&raw["generation"])? == text(expected, "generation")?
            && decimal(&raw["size"])? == num(expected, "size")?.to_string(),
        "generation/size"
    );
    for (target, keys) in [
        ("crc32c", ["crc32c", "crc32c_hash"]),
        ("md5", ["md5Hash", "md5_hash"]),
    ] {
        let mut present = false;
        for key in keys {
            if let Some(v) = raw.get(key) {
                ensure!(v == &expected[target], "digest alias conflict");
                present = true;
            }
        }
        ensure!(present, "missing digest");
    }
    let id = format!(
        "{}/{}/{}",
        text(expected, "bucket")?,
        text(expected, "name")?,
        text(expected, "generation")?
    );
    let mut present = false;
    for (key, want) in [
        ("id", id),
        ("storage_url", text(expected, "url")?.to_owned()),
    ] {
        if let Some(v) = raw.get(key) {
            ensure!(v == &Value::String(want), "generation-qualified alias");
            present = true;
        }
    }
    ensure!(present, "missing versioned identity");
    Ok(())
}
fn freshness(proof: &Value, now: u64) -> Result<()> {
    let observed = num(proof, "observed_unix_secs")?;
    let low = num(proof, "not_before_unix_secs")?;
    let age = num(proof, "max_age_seconds")?;
    ensure!(
        low > 0
            && observed >= low
            && age > 0
            && age <= 1800
            && now.checked_sub(observed).is_some_and(|x| x <= age),
        "fresh authenticated metadata required"
    );
    Ok(())
}
fn storage(i: &mut Inputs, p: &Value, pins: &Value) -> Result<Value> {
    let g = i.json(&p["gcs"])?;
    ensure!(
        g["schema"] == "foundation-264-114163221-fresh-gcs-v1"
            && g["qualified_controls"] == pins["current_controls"]
            && g["authenticated"] == true
            && g["payload_bytes_read"] == 0
            && g["objects"].as_object().is_some_and(|m| m.len() == 3),
        "fresh authenticated GCS scope"
    );
    freshness(
        &g,
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)?
            .as_secs(),
    )?;
    for slot in [FIRST - 1, SEAM, LAST] {
        let key = slot.to_string();
        let expected = &pins["gcs"][&key];
        let row = i.json(&g["objects"][&key])?;
        ensure!(
            row["authenticated"] == true
                && row["metadata_only"] == true
                && row["expected"] == *expected
                && row["observed"] == *expected
                && row["url"] == expected["url"]
                && row["observed_unix_secs"] == g["observed_unix_secs"],
            "exact authenticated generation"
        );
        ensure!(
            i.json(&row["request"])?
                == json!([
                    "gcloud",
                    "storage",
                    "objects",
                    "describe",
                    expected["url"],
                    "--format=json",
                    "--quiet"
                ]),
            "pinned metadata command"
        );
        metadata(&i.json(&row["metadata"])?, expected)?;
    }
    Ok(g)
}
fn history(i: &mut Inputs, pins: &Value) -> Result<()> {
    let b = &pins["basis"];
    let h = &b["prior_history"];
    let v = &h["verification"];
    let terminal = i.json(&h["terminal"])?;
    let closed = i.json(&v["reconciliation"])?;
    let full = i.json(&v["full"])?;
    let strict = i.json(&v["strict"])?;
    let drain = i.json(&v["drain"])?;
    let _completion = i.json(&v["completion"])?;
    let failed = i.json(&h["failed_dispatch"])?;
    let fixed = i.json(&h["repaired_dispatch"])?;
    let _launch = i.json(&h["launch"])?;
    let _admission = i.json(&h["admission"])?;
    ensure!(
        terminal["state"] == "checkpoint-verified"
            && terminal["failure"].is_null()
            && terminal["invocation_id"] == h["invocation"]
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && terminal["recorded_positions"] == 28173,
        "exact terminal closure"
    );
    ensure!(
        terminal["private_output"]["terminal_checkpoint"]
            == b["expected_checkpoints"][SEAM.to_string()]
            && terminal["private_output"]["archive"] == b["original_archive"]
            && terminal["private_output"]["manifest"] == b["original_manifest"],
        "closed checkpoint/output references"
    );
    let producer = &terminal["producer"];
    let guard = &terminal["guard"];
    ensure!(
        producer["Result"] == "success"
            && producer["ExecMainStatus"] == "0"
            && guard["Result"] == "exit-code"
            && guard["ExecMainStatus"] == "1"
            && guard["InvocationID"] == h["guard_invocation"],
        "preserve successful producer and failed guard"
    );
    let pt = text(producer, "ExecMainExitTimestampMonotonic")?.parse::<u64>()?;
    let gt = text(guard, "ExecMainExitTimestampMonotonic")?.parse::<u64>()?;
    ensure!(
        gt.checked_sub(pt) == Some(57323353),
        "actual late guard order"
    );
    ensure!(
        failed["physically_drained"] == true
            && failed["verifier_started"] == false
            && failed["verification_accepted"] == false
            && failed["actual_schema"] == terminal["schema"]
            && failed["expected_schema"] != terminal["schema"],
        "preserve original schema failure"
    );
    ensure!(
        fixed["dispatch_success"] == true
            && fixed["physically_drained"] == true
            && fixed["invocation_id"] == "77d2067d3b48424a9a92d25878550741",
        "actual repaired dispatch"
    );
    ensure!(
        full["full_poh_verified"] == true
            && full["positions"] == 28173
            && strict["strict_overlap_accepted"] == true
            && strict["positions"] == 20740,
        "independent historical proofs"
    );
    ensure!(
        !closed.is_null() && !drain.is_null(),
        "pinned physical verification/collector closure"
    );
    let profile = i.json(&b["prior_profile"])?;
    let pre = i.json(&b["prior_preflight"])?;
    let source = i.json(&b["source"])?;
    let accepted = i.json(&b["source_acceptance"])?;
    let compiler = i.json(&pins["compiler_acceptance"])?;
    ensure!(
        accepted["compiler_acceptance"] == pins["compiler_acceptance"]
            && accepted["proposal"] == b["source"]
            && accepted["metadata_qualification_succeeded"] == true
            && accepted["physically_drained"] == true,
        "actual source close"
    );
    ensure!(
        compiler["tests_passed"] == true
            && compiler["normal_test_count"] == 11
            && compiler["physically_drained"] == true
            && compiler["artifact"] == accepted["artifact"],
        "actual donor source compilation"
    );
    ensure!(
        pre["profile"] == b["prior_profile"]
            && pre["native_mount_and_cli_preflight_passed"] == true
            && pre["copied_worker_eof_qualified"] == true
            && profile["source"] == b["source"]
            && source["full"]["positions"] == 28173,
        "retained qualified source"
    );
    ensure!(
        profile["node"] == b["node"]
            && profile["worker"] == b["worker"]
            && source["raw_write_translation"] == false
            && source["strict_all_record_fields_required"] == true,
        "retained semantics"
    );
    let custody = i.json(&b["bootstrap_custody"])?;
    let _bank = i.json(&b["bootstrap_bank_witness"])?;
    ensure!(
        custody["sha256"] == b["proposed_readonly_bindings"][0]["sha256"],
        "retained bootstrap custody reference"
    );
    Ok(())
}
fn qualify(path: &Path, expected: &str) -> Result<(Value, Inputs)> {
    ensure!(sha(PINS.as_bytes()) == PINS_SHA, "compiled pins");
    let pins: Value = serde_json::from_str(PINS)?;
    let mut i = Inputs::default();
    let packet_ref = json!({"path":path,"sha256":expected});
    let p = i.json(&packet_ref)?;
    ensure!(
        p["schema"] == "foundation-264-114163221-native-source-packet-v1"
            && p["epoch"] == 264
            && p["first_slot"] == FIRST
            && p["seam_slot"] == SEAM
            && p["last_slot"] == LAST
            && p["bootstrap_slot"] == FIRST - 1
            && p["pins_sha256"] == PINS_SHA,
        "source scope"
    );
    ensure!(
        p["basis"] == pins["basis"]
            && p["current_controls"] == pins["current_controls"]
            && p["resource_policy"] == pins["resource_policy"],
        "fixed historical/control/resource bindings"
    );
    for k in [
        "native_index_verified",
        "current_fit",
        "replay_admitted",
        "publication_authorized",
    ] {
        ensure!(p[k] == false, "no input authority");
    }
    ensure!(p["new_snapshot_payload_bytes"] == 0, "no payload intake");
    history(&mut i, &pins)?;
    let ix = i.json(&pins["index_only"])?;
    ensure!(
        ix == pins["expected_index_summary"],
        "prior exact index observation"
    );
    let raw_ref = json!({"path":RAW,"sha256":RAW_SHA});
    let raw = i.bytes(&raw_ref, false)?;
    let (old, old_bytes) = index(&raw, FIRST, SEAM)?;
    let (new, new_bytes) = index(&raw, SEAM + 1, LAST)?;
    let (all, total) = index(&raw, FIRST, LAST)?;
    ensure!(
        old.len() == 26800
            && old_bytes == 30951839983
            && old.last() == Some(&SEAM)
            && new.len() == 6300
            && new_bytes == 7303812379
            && total == 38255652362
            && all == [old, new.clone()].concat(),
        "exact original raw extents"
    );
    ensure!(
        p["full"] == pins["full"] && p["new"] == pins["new"],
        "exact source totals"
    );
    let edges = finalized(&mut i, &pins, &new)?;
    ensure!(
        p["finalized_new_slots"] == json!(new) && p["finalized_edges"] == edges,
        "packet copies genuine metadata"
    );
    let g = storage(&mut i, &p, &pins)?;
    let out = json!({"schema":"foundation-264-114163221-retained-source-candidate-v1","epoch":264,"bootstrap_slot":FIRST-1,"first_slot":FIRST,"last_slot":LAST,"source_inputs":packet_ref,"source_pins_sha256":PINS_SHA,
    "full":pins["full"],"new":pins["new"],"strict":pins["basis"]["strict"],"checkpoint_obligations":pins["basis"]["expected_checkpoints"],"checkpoint_names_sha256":pins["basis"]["checkpoint_names_sha256"],"target":pins["gcs"][LAST.to_string()],"target_blockhash":edges[LAST.to_string()]["blockhash"],"prior_history":pins["basis"]["prior_history"],"node":pins["basis"]["node"],"worker":pins["basis"]["worker"],"input_bindings":pins["basis"]["proposed_readonly_bindings"],"raw_index":raw_ref,"finalized_new_slots":new,"resource_policy":pins["resource_policy"],"gcs":p["gcs"],"gcs_observed_unix_secs":g["observed_unix_secs"],"metadata_and_original_index_validated":true,"output_custody_rechecked":false,"fresh_fit":false,"runtime_qualified":false,"snapshot_payload_bytes_to_transfer":0,"replay_admitted":false,"publication_authorized":false});
    i.recheck()?;
    Ok((out, i))
}
fn main() -> Result<()> {
    let args = std::env::args().collect::<Vec<_>>();
    ensure!(args.len() == 4, "usage: SOURCE PACKET SHA256 NEW_OUTPUT");
    let (value, inputs) = qualify(Path::new(&args[1]), &args[2])?;
    let output = PathBuf::from(&args[3]);
    ensure!(
        output.is_absolute()
            && output.parent().context("parent")?.canonicalize()?
                == output.parent().context("parent")?,
        "output path"
    );
    let mut raw = serde_json::to_vec_pretty(&value)?;
    raw.push(b'\n');
    inputs.recheck()?;
    let mut f = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o400)
        .open(&output)?;
    f.write_all(&raw)?;
    f.sync_all()?;
    File::open(output.parent().context("output parent")?)?.sync_all()?;
    println!("{} {}", sha(&raw), output.display());
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn source_scope() {
        assert_eq!(LAST - FIRST + 1, 34685);
        assert_eq!(SEAM - FIRST + 1, 28173);
        assert_eq!(LAST - SEAM, 6512);
    }
    #[test]
    fn exact_compiled_pins() {
        assert_eq!(sha(PINS.as_bytes()), PINS_SHA);
        let p: Value = serde_json::from_str(PINS).unwrap();
        assert_eq!(
            p["basis"]["strict"]["raw_write_end_exclusive"],
            183083200142u64
        );
        assert_eq!(p["resource_policy"]["replay_tree_cap_bytes"], 484u64 << 30);
    }
    #[test]
    fn raw_truncated() {
        assert!(index(&[0; 12], FIRST, LAST).is_err());
    }
    #[test]
    fn raw_nonzero_skip() {
        let mut b = vec![0; 432000 * 12];
        b[((FIRST - EPOCH_START) * 12) as usize] = 1;
        assert!(index(&b, FIRST, LAST).is_err());
    }
    #[test]
    fn raw_overflow() {
        let mut b = vec![0; 432000 * 12];
        let n = ((FIRST - EPOCH_START) * 12) as usize;
        b[n..n + 8].copy_from_slice(&u64::MAX.to_le_bytes());
        b[n + 8] = 1;
        assert!(index(&b, FIRST, FIRST).is_err());
    }
    #[test]
    fn raw_gap() {
        let mut b = vec![0; 432000 * 12];
        let n = ((FIRST - EPOCH_START) * 12) as usize;
        b[n + 8] = 1;
        b[n + 12..n + 20].copy_from_slice(&2u64.to_le_bytes());
        b[n + 20] = 1;
        assert!(index(&b, FIRST, FIRST + 1).is_err());
    }
    #[test]
    fn raw_skip_and_contiguous() {
        let mut b = vec![0; 432000 * 12];
        let n = ((FIRST - EPOCH_START) * 12) as usize;
        b[n + 8] = 3;
        b[n + 24..n + 32].copy_from_slice(&3u64.to_le_bytes());
        b[n + 32] = 5;
        assert_eq!(
            index(&b, FIRST, FIRST + 2).unwrap(),
            (vec![FIRST, FIRST + 2], 8)
        );
    }
    #[test]
    fn no_metadata_freshness_downgrade() {
        let p = json!({"observed_unix_secs":1000,"not_before_unix_secs":900,"max_age_seconds":100});
        assert!(freshness(&p, 1050).is_ok());
        assert!(freshness(&p, 1101).is_err());
        assert!(freshness(&p, 999).is_err());
        let mut q = p.clone();
        q["not_before_unix_secs"] = json!(1001);
        assert!(freshness(&q, 1050).is_err());
        q = p;
        q["max_age_seconds"] = json!(1801);
        assert!(freshness(&q, 1050).is_err());
    }
    #[test]
    fn metadata_alias_and_generation() {
        let e = json!({"bucket":"b","name":"n","etag":"e","generation":"123","size":3,"md5":"m","crc32c":"c","url":"gs://b/n#123"});
        let mut r = json!({"bucket":"b","name":"n","etag":"e","generation":"123","size":"3","md5Hash":"m","crc32c":"c","id":"b/n/123"});
        assert!(metadata(&r, &e).is_ok());
        r["crc32c_hash"] = json!("other");
        assert!(metadata(&r, &e).is_err());
        r.as_object_mut().unwrap().remove("crc32c_hash");
        r["generation"] = json!(124);
        assert!(metadata(&r, &e).is_err());
    }
    #[test]
    fn header_rejects_payload() {
        assert!(header(&json!({"transactions":[]})).is_err());
    }
    #[test]
    #[ignore = "operator must bind genuine fresh GCS and original index in admitted source build"]
    fn actual_source_metadata() {
        let p = option_env!("JETSTREAMER_E264_114163221_PACKET_PATH").expect("packet path");
        let h = option_env!("JETSTREAMER_E264_114163221_PACKET_SHA256").expect("packet digest");
        let (v, _) = qualify(Path::new(p), h).unwrap();
        assert_eq!(v["metadata_and_original_index_validated"], true);
        assert_eq!(v["replay_admitted"], false);
    }
}
