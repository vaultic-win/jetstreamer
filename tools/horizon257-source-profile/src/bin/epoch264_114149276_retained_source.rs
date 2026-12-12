//! Metadata-only source qualification for a retained-bootstrap epoch 264 successor.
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
    path::Path,
};

const BOOT: u64 = 114_128_536;
const FIRST: u64 = BOOT + 1;
const SEAM: u64 = 114_141_852;
const NEW_FIRST: u64 = SEAM + 1;
const LAST: u64 = 114_149_276;
const START: u64 = 264 * 432_000;
const CAR_BYTES: u64 = 459_422_737_957;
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
const PLAN_SHA: &str = "848948413181f86b415a7c0b9a35041cc2d363bfecd9a684f4daa4254891da35";
const PRODUCER: &str = "a19ee20ad6fc461dbcc4600240daf368";
const RUNTIME: &str = "/var/lib/jetstreamer/horizon264-114141852-retained-disk-v1";
const VERIFICATION: &str =
    "/var/lib/jetstreamer/horizon264-114141852-retained-private-verification-v1";

fn counts(v: &Value, positions: u64, blocks: u64, skips: u64, bytes: u64) -> Result<()> {
    ensure!(
        v["positions"] == positions
            && v["blocks"] == blocks
            && v["skips"] == skips
            && v["indexed_bytes"] == bytes,
        "interval totals"
    );
    Ok(())
}
fn receipt(inputs: &mut Inputs, row: &Value, expected: &Path) -> Result<Value> {
    ensure!(
        text(row, "path")? == expected.to_str().context("path encoding")?,
        "unexpected receipt path"
    );
    let m = fs::symlink_metadata(expected)?;
    ensure!(
        m.uid() == 0 && m.mode() & 0o222 == 0,
        "receipt write custody: {}",
        expected.display()
    );
    inputs.json(row)
}
fn bounded_source(inputs: &mut Inputs, p: &Value) -> Result<()> {
    ensure!(
        p["schema"] == "foundation-264-114149276-retained-prospect-v1"
            && p["epoch"] == 264
            && p["first_slot"] == FIRST
            && p["new_first_slot"] == NEW_FIRST
            && p["bootstrap_slot"] == BOOT
            && p["seam_slot"] == SEAM
            && p["last_slot"] == LAST,
        "source scope"
    );
    ensure!(
        p["full_poh_verified"] == false
            && p["strict_overlap_verified"] == false
            && p["fresh_gcs_metadata"] == false
            && p["replay_admitted"] == false
            && p["publication_authorized"] == false,
        "prospect authority"
    );
    counts(&p["full"], 20740, 19700, 1040, 22_880_728_035)?;
    counts(&p["overlap"], 13316, 12600, 716, 14_630_977_057)?;
    counts(&p["new"], 7424, 7100, 324, 8_249_750_978)?;
    let prior = inputs.json(&p["prior_prospect"])?;
    ensure!(
        p["prior_prospect"]["sha256"]
            == "eeb986f6b1ef6b29bd132a1d9f1468f1363f78050247580c6feba62f2d00d733"
            && prior["epoch"] == 264
            && prior["raw_index"] == p["index"]
            && prior["first_slot"] == FIRST
            && prior["last_slot"] == SEAM
            && prior["positions"] == 13316
            && prior["blocks"] == 12600
            && prior["skips"] == 716,
        "sealed predecessor extent"
    );
    let source_inputs = inputs.json(&prior["source_inputs"])?;
    ensure!(
        source_inputs["listing"] == p["listing"],
        "listing reference"
    );

    let raw = inputs.bytes(&p["index"])?;
    let (all, bytes) = index_rows(&raw, FIRST, LAST, CAR_BYTES)?;
    let (old, old_bytes) = index_rows(&raw, FIRST, SEAM, CAR_BYTES)?;
    let (new, new_bytes) = index_rows(&raw, NEW_FIRST, LAST, CAR_BYTES)?;
    let inherited = slots(&prior["finalized_slots"])?;
    ensure!(
        bytes == 22_880_728_035
            && old_bytes == 14_630_977_057
            && new_bytes == 8_249_750_978
            && old.len() == 12600
            && new.len() == 7100
            && old == inherited
            && all == [old, new.clone()].concat(),
        "retained raw interval"
    );
    let census = inputs.json(&p["census"])?;
    ensure!(
        census["first_slot"] == NEW_FIRST
            && census["last_slot"] == LAST
            && census["blocks"] == 7100
            && census["skips"] == 324
            && census["indexed_bytes"] == new_bytes
            && census["raw_index"] == p["index"]
            && census["predecessor_source"] == p["prior_prospect"],
        "census scope"
    );
    let pages = census["pages"].as_array().context("pages")?;
    ensure!(pages.len() == 29, "page count");
    let mut finalized = Vec::new();
    for (row, low) in pages.iter().zip((NEW_FIRST..=LAST).step_by(256)) {
        finalized.extend(page(
            row,
            &inputs.json(&row["request"])?,
            &inputs.json(&row["response"])?,
            low,
            (low + 255).min(LAST),
        )?);
    }
    ensure!(finalized == new, "finalized slots differ from index");
    let edges = &census["edges"];
    for slot in [SEAM, NEW_FIRST, LAST] {
        let row = &edges[slot.to_string()];
        let q = inputs.json(&row["request"])?;
        let r = inputs.json(&row["response"])?;
        ensure!(
            q["method"] == "getBlock"
                && q["params"]
                    == json!([slot,{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}]),
            "finalized header scope"
        );
        let actual = response(&q, &r)?;
        for key in [
            "blockhash",
            "previousBlockhash",
            "parentSlot",
            "blockHeight",
            "blockTime",
        ] {
            ensure!(
                !row[key].is_null() && row[key] == actual[key],
                "header {slot}:{key}"
            );
        }
    }
    ensure!(
        edges[SEAM.to_string()]["blockhash"] == prior["edges"][SEAM.to_string()]["blockhash"]
            && edges[NEW_FIRST.to_string()]["parentSlot"] == SEAM
            && edges[NEW_FIRST.to_string()]["previousBlockhash"]
                == edges[SEAM.to_string()]["blockhash"]
            && edges[LAST.to_string()]["blockhash"]
                == "E9xUvXjrDE78Xuf55fXHoAVqKkbwSfCcTMXddKtd9A2Q"
            && edges[LAST.to_string()]["parentSlot"] == new[new.len() - 2],
        "header ancestry"
    );
    let listing = inputs.json(&p["listing"])?;
    ensure!(
        p["listing"]["sha256"]
            == "61518b2ab20ea10dc2cd4b1573b45ce72b3d52ee08a7d111e4db1c3ccbdc5419"
            && listing["uri"] == "gs://mainnet-beta-ledger-us-ny5/114047032/hourly/snapshot-114*",
        "historical NY5 listing"
    );
    let mut following = Vec::new();
    for row in listing["rows"].as_array().context("listing rows")? {
        let uri = row.as_str().context("listing URI")?;
        if let Some(name) =
            uri.strip_prefix("gs://mainnet-beta-ledger-us-ny5/114047032/hourly/snapshot-")
        {
            let (s, _) = name.split_once('-').context("snapshot slot")?;
            let slot = s.parse::<u64>()?;
            if slot > SEAM {
                following.push((slot, uri));
            }
        }
    }
    following.sort_by_key(|r| r.0);
    ensure!(
        following.first() == Some(&(LAST, text(p, "target")?))
            && following.iter().filter(|r| r.0 == LAST).count() == 1,
        "adjacent NY5 endpoint"
    );
    let names = String::from_utf8(inputs.bytes(&p["checkpoint_names"])?)?;
    let mut expected = prior["checkpoint_names"]
        .as_array()
        .context("checkpoint names")?
        .iter()
        .map(|v| v.as_str().context("checkpoint name"))
        .collect::<Result<Vec<_>>>()?;
    let new_name = text(p, "target")?
        .rsplit('/')
        .next()
        .context("endpoint name")?;
    ensure!(
        new_name == "snapshot-114149276-3YMXU9ESaBYJUNSfbNv22h4dycNrFi3uV1uELpBs13bD.tar.zst"
            && p["target_generation"].is_null()
            && p["target_size"].is_null(),
        "filename-only endpoint"
    );
    expected.push(new_name);
    ensure!(
        expected.len() == 4 && names == format!("{}\n", expected.join("\n")),
        "checkpoint names"
    );
    Ok(())
}

fn held_inputs(p: &Value, profile: &Value) -> Result<Vec<Value>> {
    let bindings = profile["readonly_bindings"]
        .as_array()
        .context("bindings")?;
    ensure!(
        bindings.len() == 7 && profile["readonly_bindings"] == p["input_bindings"],
        "seven exact held bindings"
    );
    let mut seen = BTreeMap::new();
    for r in bindings {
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
            "bound input custody"
        );
        let mut expected = r.clone();
        expected["bytes"] = r["size"].clone();
        same_identity(&identity(&m), &expected)?;
        ensure!(
            seen.insert(path.to_owned(), fingerprint(&m)).is_none(),
            "duplicate input path"
        );
    }
    Ok(seen.into_values().collect())
}

fn output_identity(r: &Value, expected: &str) -> Result<Value> {
    ensure!(
        r["path"] == expected && hex(&r["sha256"], 64),
        "output reference"
    );
    let path = Path::new(expected);
    let m = fs::symlink_metadata(path)?;
    ensure!(
        m.is_file()
            && m.nlink() == 1
            && path.canonicalize()? == path
            && m.uid() == 1000
            && m.gid() == 1000
            && m.mode() & 0o7777 == 0o600,
        "output custody"
    );
    same_identity(&identity(&m), &r["identity"])?;
    Ok(fingerprint(&m))
}
fn hex(v: &Value, len: usize) -> bool {
    v.as_str().is_some_and(|s| {
        s.len() == len
            && s.bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
    })
}
fn closure(
    p: &Value,
    prev: &Value,
    refs: &Value,
    t: &Value,
    full: &Value,
    strict: &Value,
    c: &Value,
    d: &Value,
    launch: &Value,
) -> Result<()> {
    ensure!(
        t["schema"] == "foundation-epoch264-114141852-retained-disk-terminal-v1"
            && t["epoch"] == 264
            && t["unit"] == "horizon-qualify-264-114141852-retained-disk-v1.service"
            && t["invocation_id"] == PRODUCER
            && t["state"] == "checkpoint-verified"
            && t["failure"].is_null()
            && t["producer_drained"] == true
            && t["guard_drained"] == true
            && t["producer"]["InvocationID"] == PRODUCER
            && t["producer"]["Result"] == "success"
            && t["producer"]["ExecMainStatus"] == "0"
            && t["producer"]["MainPID"] == "0"
            && t["guard"]["MainPID"] == "0"
            && t["producer"]["ControlGroup"] == ""
            && t["guard"]["ControlGroup"] == ""
            && t["first_recorded_slot"] == FIRST
            && t["bootstrap_slot"] == BOOT
            && t["last_slot"] == SEAM
            && t["recorded_positions"] == 13316
            && t["publication_authorized"] == false,
        "closed retained replay"
    );
    let output = &t["private_output"];
    ensure!(
        output["bootstrap_checkpoint"] == p["cold"]
            && output["native_manifest_complete_verified"] == true,
        "terminal bootstrap"
    );
    let seam = &output["terminal_checkpoint"];
    for k in CHECKPOINT_KEYS {
        ensure!(!seam[k].is_null(), "seam field {k}");
    }
    ensure!(
        seam["slot"] == SEAM
            && seam["slot_complete"] == true
            && seam["accounts_hash"] == "LacY7qRov96jHS8ztPiskqJrq8AvTc7qzww83VpEHrd"
            && seam["last_blockhash"] == "A9crjHUQ842Aw4P6vVszhxtE6hUwZJdRVM7fejiGKkgM"
            && number(seam, "next_write_version")?
                > number(&p["intermediate"], "next_write_version")?
            && seam["write_count"].is_u64(),
        "real warm seam"
    );
    ensure!(
        full["schema"] == "foundation-epoch264-114141852-independent-private-poh-v1"
            && full["terminal"] == refs["terminal"]
            && full["producer_invocation"] == PRODUCER
            && hex(&full["verifier_invocation"], 32)
            && full["verifier_invocation"] != "00000000000000000000000000000000"
            && launch["terminal"] == refs["terminal"]
            && t["launch"] == p["registration"]
            && full["launch"] == refs["launch"]
            && launch["owner"]["InvocationID"] == full["verifier_invocation"]
            && full["archive"] == output["archive"]
            && full["manifest"] == output["manifest"]
            && full["full_poh_verified"] == true
            && full["positions"] == 13316
            && full["blocks"] == 12600
            && full["skipped_slots"] == 716
            && full["publication_authorized"] == false,
        "predecessor PoH"
    );
    ensure!(
        c["schema"] == "foundation-epoch264-114141852-independent-private-full-and-overlap-v1"
            && c["full_poh"] == refs["full_poh"]
            && c["strict_overlap"] == refs["strict_overlap"]
            && c["strict_overlap_verified"] == true
            && c["overlap_positions"] == 6770,
        "full and overlap"
    );
    for key in [
        "launch",
        "terminal",
        "positions",
        "blocks",
        "skipped_slots",
        "archive",
        "manifest",
        "reader",
        "verifier_invocation",
        "producer_invocation",
        "full_poh_verified",
        "publication_authorized",
    ] {
        ensure!(
            !full[key].is_null() && c[key] == full[key],
            "completion field {key}"
        )
    }
    let older = &prev["closed_predecessor"];
    ensure!(
        strict["schema"] == "foundation-epoch264-114141852-strict-retained-overlap-v1"
            && strict["epoch"] == 264
            && strict["first_slot"] == FIRST
            && strict["last_slot"] == 114135306
            && strict["positions"] == 6770
            && strict["blocks"] == 6300
            && strict["skipped_slots"] == 470
            && strict["predecessor"] == older["terminal"]
            && strict["predecessor_full_poh"] == older["completion"]
            && strict["predecessor_verified_drain"] == older["drain"]
            && strict["predecessor_archive"] == older["archive"]
            && strict["successor"] == refs["terminal"]
            && strict["successor_invocation"] == PRODUCER
            && strict["successor_archive"] == full["archive"]
            && strict["successor_full_poh"] == refs["full_poh"]
            && strict["raw_write_start"] == p["cold"]["next_write_version"]
            && strict["raw_write_end_exclusive"] == p["intermediate"]["next_write_version"]
            && strict["strict_overlap_accepted"] == true
            && hex(&strict["normalized_sha256"], 64)
            && strict["publication_authorized"] == false,
        "prior strict comparison"
    );
    ensure!(
        d["completion"] == refs["completion"]
            && d["launch"] == refs["launch"]
            && d["verifier_invocation"] == c["verifier_invocation"]
            && d["guarded_producer_closed"] == true
            && text(d, "pid1_success_cursor")?.starts_with("s=")
            && d["publication_authorized"] == false,
        "verification drain"
    );
    Ok(())
}
fn run(plan: &Path, binding: &Path, binding_sha: &str, out: &Path) -> Result<()> {
    ensure!(
        out.is_absolute()
            && !out.exists()
            && out.parent().context("output parent")?.canonicalize()? == out.parent().unwrap(),
        "new canonical output path"
    );
    let mut i = Inputs::default();
    let pref = json!({"path":plan,"sha256":PLAN_SHA});
    let p = i.json(&pref)?;
    bounded_source(&mut i, &p)?;
    let profile = i.json(&p["profile"])?;
    let reg = i.json(&p["registration"])?;
    ensure!(
        reg["invocation_id"] == PRODUCER
            && reg["profile"] == p["profile"]
            && reg["target_slot"] == SEAM
            && profile["epoch"] == 264
            && profile["prepared_source"] == p["prior_prospect"]
            && profile["bootstrap_custody"] == p["custody"]
            && profile["bootstrap_bank_witness"] == p["bank"],
        "producer and source binding"
    );
    let prior = i.json(&p["prior_prospect"])?;
    let bank = i.json(&p["bank"])?;
    let cust = i.json(&p["custody"])?;
    let bootstrap = profile["readonly_bindings"]
        .as_array()
        .context("bindings")?
        .iter()
        .find(|row| row["kind"] == "bootstrap")
        .context("bootstrap")?;
    ensure!(
        bank["result"]["comparison"]["consensus_match"] == true
            && bank["result"]["replay_entries_processed"] == 0
            && bank["producer_drained"] == true
            && bank["guard_drained"] == true
            && bank["result"]["checkpoint"] == p["cold"]
            && p["cold"] == profile["expected_cold_bootstrap"]
            && p["cold"]["next_write_version"] == 182944945730u64
            && p["cold"]["write_count"] == 0,
        "cold Bank"
    );
    ensure!(
        p["intermediate"] == prior["overlap"]["checkpoint"]
            && p["intermediate"] == profile["required_warm_seam"]
            && p["intermediate"]["next_write_version"] == 182977348015u64
            && p["intermediate"]["write_count"] == 1533,
        "retained intermediate"
    );
    ensure!(
        reg["bootstrap_custody"] == p["custody"]
            && cust["slot"] == BOOT
            && cust["single_copy"] == true
            && cust["readback_drained"] == true
            && cust["producer_drained"] == true
            && cust["path"] == bootstrap["path"]
            && cust["sha256"] == bootstrap["sha256"],
        "snapshot custody"
    );
    ensure!(
        profile["node"] == p["node"]
            && profile["worker"] == p["worker"]
            && prior["prior_node"] == p["node"]
            && prior["prior_worker"] == p["worker"],
        "generic stock image provenance"
    );
    let held = held_inputs(&p, &profile)?;
    let bindref = json!({"path":binding,"sha256":binding_sha});
    let b = i.json(&bindref)?;
    ensure!(
        b["schema"] == "foundation-264-114149276-predecessor-closure-binding-v1"
            && b["plan"] == pref,
        "late-bound receipt scope"
    );
    let r = &b["receipts"];
    let v = Path::new(VERIFICATION);
    let t = receipt(
        &mut i,
        &r["terminal"],
        &Path::new(RUNTIME).join("terminal.json"),
    )?;
    let full = receipt(&mut i, &r["full_poh"], &v.join("poh-completion.json"))?;
    let strict = receipt(&mut i, &r["strict_overlap"], &v.join("strict-overlap.json"))?;
    let c = receipt(&mut i, &r["completion"], &v.join("completion.json"))?;
    let d = receipt(&mut i, &r["drain"], &v.join("verified-drain.json"))?;
    let launch = receipt(&mut i, &r["launch"], &v.join("launch.json"))?;
    closure(&p, &prior, r, &t, &full, &strict, &c, &d, &launch)?;
    ensure!(
        b["actual_predecessor_checkpoint"] == t["private_output"]["terminal_checkpoint"]
            && b["producer_invocation"] == PRODUCER
            && b["verifier_invocation"] == d["verifier_invocation"]
            && b["publication_authorized"] == false
            && b["successor_replay_admitted"] == false,
        "closure binding fields"
    );
    let target = text(&profile, "archive")?;
    let closed_outputs = || -> Result<Vec<Value>> {
        Ok(vec![
            output_identity(&full["archive"], target)?,
            output_identity(&full["manifest"], &format!("{target}.segment.json"))?,
        ])
    };
    let outputs = closed_outputs()?;
    let result = json!({"schema":"foundation-264-114149276-retained-source-candidate-v1","epoch":264,"bootstrap_slot":BOOT,"first_slot":FIRST,"last_slot":LAST,"recorded_first_slot":FIRST,"new_first_slot":NEW_FIRST,"full":p["full"],"new":p["new"],"overlap":p["overlap"],"strict_all_record_fields_required":true,"raw_write_translation":false,"cold":p["cold"],"intermediate":p["intermediate"],"seam":t["private_output"]["terminal_checkpoint"],"closure_binding":bindref,"closed_predecessor":r,"verified_archive":full["archive"],"verified_manifest":full["manifest"],"source_inputs":pref,"source_refs":i.refs,"node":p["node"],"worker":p["worker"],"held_inputs":p["input_bindings"],"bootstrap_custody":p["custody"],"target_uri":p["target"],"terminal_generation":null,"terminal_size":null,"terminal_accounts_hash":p["target_accounts_hash"],"checkpoint_names":p["checkpoint_names"],"target_blockhash":"E9xUvXjrDE78Xuf55fXHoAVqKkbwSfCcTMXddKtd9A2Q","fresh_gcs_metadata":false,"snapshot_payload_bytes_to_transfer":0,"successor_full_poh_verified":false,"successor_strict_overlap_verified":false,"replay_admitted":false,"publication_authorized":false});
    i.recheck()?;
    ensure!(
        held_inputs(&p, &profile)? == held && closed_outputs()? == outputs,
        "identities changed before publication"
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
    File::open(out.parent().unwrap())?.sync_all()?;
    println!("{} {}", sha(&bytes), out.display());
    Ok(())
}
fn main() -> Result<()> {
    let argv = std::env::args().skip(1).collect::<Vec<_>>();
    ensure!(
        argv.len() == 4,
        "usage: epoch264_114149276_retained_source PLAN REAL_CLOSURE SHA256 NEW_OUTPUT"
    );
    run(
        Path::new(&argv[0]),
        Path::new(&argv[1]),
        &argv[2],
        Path::new(&argv[3]),
    )
}
#[cfg(test)]
mod tests {
    use super::*;
    fn plan(inputs: &mut Inputs) -> Result<Value> {
        inputs.json(&json!({"path":"/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-next-114149276/retained-source-dec12-v1/source-prospect.json","sha256":PLAN_SHA}))
    }
    #[test]
    fn real_source_and_disjoint_intervals() -> Result<()> {
        let mut i = Inputs::default();
        let p = plan(&mut i)?;
        bounded_source(&mut i, &p)?;
        let pr = i.json(&p["profile"])?;
        held_inputs(&p, &pr)?;
        i.recheck()
    }
    #[test]
    fn altered_scope_or_counts_rejected() -> Result<()> {
        let mut i = Inputs::default();
        let p = plan(&mut i)?;
        for key in [
            "first_slot",
            "new_first_slot",
            "seam_slot",
            "last_slot",
            "bootstrap_slot",
        ] {
            let mut b = p.clone();
            b[key] = json!(1);
            assert!(bounded_source(&mut i, &b).is_err())
        }
        for key in ["full", "overlap", "new"] {
            for field in ["blocks", "positions", "skips", "indexed_bytes"] {
                let mut b = p.clone();
                b[key][field] = json!(0);
                assert!(bounded_source(&mut i, &b).is_err())
            }
        }
        Ok(())
    }
    #[test]
    fn held_inode_or_owner_drift_rejected() -> Result<()> {
        let mut i = Inputs::default();
        let p = plan(&mut i)?;
        let pr = i.json(&p["profile"])?;
        for k in [
            "inode", "size", "uid", "gid", "mode", "mtime_ns", "ctime_ns", "device",
        ] {
            let mut b = pr.clone();
            b["readonly_bindings"][0][k] = json!(number(&pr["readonly_bindings"][0], k)? + 1);
            assert!(held_inputs(&p, &b).is_err());
            let mut candidate = p.clone();
            candidate["input_bindings"] = b["readonly_bindings"].clone();
            assert!(held_inputs(&candidate, &b).is_err());
        }
        Ok(())
    }
    #[test]
    fn raw_extent_overflow_and_skipped_offsets_rejected() {
        let mut r = vec![0; 432000 * 12];
        let n = (FIRST - START) as usize * 12;
        r[n..n + 8].copy_from_slice(&1u64.to_le_bytes());
        assert!(index_rows(&r, FIRST, FIRST, CAR_BYTES).is_err());
        r[n + 8] = 1;
        r[n..n + 8].copy_from_slice(&u64::MAX.to_le_bytes());
        assert!(index_rows(&r, FIRST, FIRST, CAR_BYTES).is_err());
    }
    #[test]
    fn verifier_digest_and_iid_require_lower_hex() {
        for n in [32, 64] {
            assert!(hex(&json!("a".repeat(n)), n));
            for v in [
                Value::Null,
                json!(""),
                json!("a".repeat(n - 1)),
                json!("G".repeat(n)),
            ] {
                assert!(!hex(&v, n))
            }
        }
    }
    #[test]
    fn real_closure_and_mutations() -> Result<()> {
        let mut i = Inputs::default();
        let p = plan(&mut i)?;
        let old = i.json(&p["prior_prospect"])?;
        let v = Path::new(VERIFICATION);
        let mut refs = json!({});
        let mut docs = BTreeMap::new();
        for (key, path) in [
            ("terminal", Path::new(RUNTIME).join("terminal.json")),
            ("full_poh", v.join("poh-completion.json")),
            ("strict_overlap", v.join("strict-overlap.json")),
            ("completion", v.join("completion.json")),
            ("drain", v.join("verified-drain.json")),
            ("launch", v.join("launch.json")),
        ] {
            ensure!(
                fs::symlink_metadata(&path)?.len() <= 1 << 20,
                "large receipt"
            );
            refs[key] = json!({"path":path,"sha256":sha(&fs::read(&path)?)});
            docs.insert(key, receipt(&mut i, &refs[key], &path)?);
        }
        let check = |d: &BTreeMap<&str, Value>| {
            closure(
                &p,
                &old,
                &refs,
                &d["terminal"],
                &d["full_poh"],
                &d["strict_overlap"],
                &d["completion"],
                &d["drain"],
                &d["launch"],
            )
        };
        check(&docs)?;
        for (doc, key) in [
            ("terminal", "invocation_id"),
            ("terminal", "guard_drained"),
            ("full_poh", "verifier_invocation"),
            ("full_poh", "positions"),
            ("completion", "strict_overlap"),
            ("strict_overlap", "predecessor"),
            ("strict_overlap", "normalized_sha256"),
            ("strict_overlap", "raw_write_end_exclusive"),
            ("drain", "completion"),
            ("drain", "pid1_success_cursor"),
        ] {
            let mut changed = docs.clone();
            changed.get_mut(doc).unwrap()[key] = Value::Null;
            assert!(check(&changed).is_err());
        }
        i.recheck()
    }
}
