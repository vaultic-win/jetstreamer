//! Metadata-only source qualification for a retained-bootstrap epoch 230 successor.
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

const BOOT: u64 = 99_665_644;
const FIRST: u64 = BOOT + 1;
const SEAM: u64 = 99_689_371;
const NEW_FIRST: u64 = SEAM + 1;
const LAST: u64 = 99_698_428;
const START: u64 = 230 * 432_000;
const CAR_BYTES: u64 = 346_845_649_691;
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
const PLAN_SHA: &str = "2b81724d1ec2b99f0e3559f7e67403a2643891485ea7dffa76cd598998ecc549";
const PRODUCER: &str = "721f54b9866d4322bd4a0555b10ba887";
const RUNTIME: &str = "/var/lib/jetstreamer/horizon230-99689371-retained-disk-dec12-v2";
const VERIFICATION: &str =
    "/var/lib/jetstreamer/horizon230-99689371-retained-private-verification-v2";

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
        p["schema"] == "foundation-230-99698428-retained-prospect-v2"
            && p["epoch"] == 230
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
    counts(&p["full"], 32784, 31100, 1684, 26_682_150_578)?;
    counts(&p["overlap"], 23727, 22500, 1227, 19_400_465_774)?;
    counts(&p["new"], 9057, 8600, 457, 7_281_684_804)?;
    let prefix = inputs.json(&p["prefix_source"])?;
    let suffix = inputs.json(&p["suffix_source"])?;
    let prior = inputs.json(&p["prior_prospect"])?;
    let old_packet = inputs.json(&p["prior_packet"])?;
    let accepted = inputs.json(&p["prior_compiler_acceptance"])?;
    ensure!(
        accepted["tests_passed"] == true
            && accepted["actual_source_validation_succeeded"] == true
            && accepted["cgroup_drained"] == true
            && text(&accepted, "pid1_success")?.starts_with("s=")
            && accepted["proposal"] == inputs.json(&p["census"])?["predecessor_source"]
            && accepted["proposal"]["sha256"] == p["prior_prospect"]["sha256"]
            && prior["source_inputs"] == p["prior_packet"]
            && prior["full"] == p["overlap"]
            && old_packet["prefix_source"] == p["prefix_source"]
            && old_packet["suffix_source"] == p["suffix_source"]
            && old_packet["index"] == p["index"]
            && prefix["raw_index"] == p["index"]
            && suffix["raw_index"] == p["index"]
            && suffix["previous_source"] == p["prefix_source"]
            && prefix["first_slot"] == FIRST
            && prefix["last_slot"] == 99673304
            && suffix["first_slot"] == 99673305
            && suffix["last_slot"] == 99681184
            && prior["cold"] == p["cold"]
            && prior["intermediate"] == p["earlier_intermediate"]
            && prior["seam"] == p["intermediate"],
        "accepted predecessor and retained source lineage"
    );
    let raw = inputs.bytes(&p["index"])?;
    let (all, bytes) = index_rows(&raw, FIRST, LAST, CAR_BYTES)?;
    let (old, old_bytes) = index_rows(&raw, FIRST, SEAM, CAR_BYTES)?;
    let (new, new_bytes) = index_rows(&raw, NEW_FIRST, LAST, CAR_BYTES)?;
    let mut inherited = slots(&prefix["finalized_slots"])?;
    inherited.extend(slots(&suffix["finalized_slots"])?);
    let old_census = inputs.json(&old_packet["census"])?;
    let old_pages = old_census["pages"]
        .as_array()
        .context("predecessor finalized pages")?;
    ensure!(
        old_pages.len() == 32 && old_census["raw_index"] == p["index"],
        "prior finalized scope"
    );
    for (row, low) in old_pages.iter().zip((99681185..=SEAM).step_by(256)) {
        inherited.extend(page(
            row,
            &inputs.json(&row["request"])?,
            &inputs.json(&row["response"])?,
            low,
            (low + 255).min(SEAM),
        )?);
    }
    ensure!(
        bytes == 26_682_150_578
            && old_bytes == 19_400_465_774
            && new_bytes == 7_281_684_804
            && old.len() == 22500
            && new.len() == 8600
            && old == inherited
            && all == [old, new.clone()].concat(),
        "retained raw interval"
    );
    let census = inputs.json(&p["census"])?;
    ensure!(
        census["first_slot"] == NEW_FIRST
            && census["last_slot"] == LAST
            && census["blocks"] == 8600
            && census["skips"] == 457
            && census["indexed_bytes"] == new_bytes
            && census["raw_index"] == p["index"]
            && census["predecessor_source"] == accepted["proposal"],
        "census scope"
    );
    let pages = census["pages"].as_array().context("pages")?;
    ensure!(pages.len() == 36, "page count");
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
        edges[SEAM.to_string()]["blockhash"] == prior["target_blockhash"]
            && edges[NEW_FIRST.to_string()]["parentSlot"] == SEAM
            && edges[NEW_FIRST.to_string()]["previousBlockhash"]
                == edges[SEAM.to_string()]["blockhash"]
            && edges[LAST.to_string()]["blockhash"]
                == "a511BKLZBwhdoddSWVxbEWAfVR4wWLar9744tR99SGX"
            && edges[LAST.to_string()]["parentSlot"] == new[new.len() - 2],
        "header ancestry"
    );
    let listing = inputs.json(&p["listing"])?;
    let rows = listing.as_array().context("historical FR2 listing")?;
    let mut following = Vec::new();
    for row in rows {
        let m = &row["metadata"];
        if m["bucket"] != "mainnet-beta-ledger-europe-fr2" {
            continue;
        }
        if let Some(name) = text(m, "name")?.strip_prefix("99359376/hourly/snapshot-") {
            let (s, _) = name.split_once('-').context("snapshot slot")?;
            let slot = s.parse::<u64>()?;
            if slot > SEAM {
                following.push((slot, row));
            }
        }
    }
    following.sort_by_key(|(slot, _)| *slot);
    ensure!(
        following.first().map(|(s, row)| (*s, *row)) == Some((LAST, &p["target"]))
            && following.iter().filter(|(s, _)| *s == LAST).count() == 1,
        "adjacent FR2 endpoint"
    );
    let m = &p["target"]["metadata"];
    ensure!(
        m["generation"] == "1633495975401790"
            && m["size"] == "10527600514"
            && m["crc32c"] == "ETvzAg=="
            && m["md5Hash"] == "6xRs04yk7ijQzXhBiMnbkQ==",
        "historical endpoint identity"
    );
    let names = String::from_utf8(inputs.bytes(&p["checkpoint_names"])?)?;
    let old_names = String::from_utf8(inputs.bytes(&prior["checkpoint_names"])?)?;
    let endpoint = text(m, "name")?
        .rsplit('/')
        .next()
        .context("endpoint name")?;
    ensure!(
        names == format!("{old_names}{endpoint}\n")
            && names.lines().count() == 5
            && endpoint == "snapshot-99698428-DCqUXsRBPb7XEmsXFNkCu737g1cbgKD5aN36rWvtQWiJ.tar.zst",
        "checkpoint names"
    );
    Ok(())
}

fn held_custody(kind: &str, uid: u32, gid: u32, mode: u32) -> bool {
    match kind {
        "bootstrap" => (uid, gid, mode) == (0, 1000, 0o440),
        "slot-to-cid" => (uid, gid, mode) == (1000, 1000, 0o600),
        "cid-to-offset-and-size" => (uid, gid, mode) == (1000, 1000, 0o400),
        "genesis" => (uid, gid, mode) == (0, 0, 0o444),
        _ => false,
    }
}

fn held_inputs(p: &Value, profile: &Value) -> Result<Vec<Value>> {
    let bindings = profile["readonly_bindings"]
        .as_array()
        .context("bindings")?;
    let mut seen = BTreeMap::new();
    for r in bindings {
        let kind = text(r, "kind")?;
        let expected = &p["input_bindings"][kind];
        for (k, v) in expected.as_object().context("bound input")? {
            ensure!(r[k] == *v, "binding: {kind}:{k}");
        }
        let path = Path::new(text(r, "path")?);
        let m = fs::symlink_metadata(path)?;
        ensure!(
            m.is_file()
                && m.nlink() == 1
                && path.canonicalize()? == path
                && u64::from(m.uid()) == number(r, "uid")?
                && u64::from(m.gid()) == number(r, "gid")?
                && u64::from(m.mode() & 0o7777) == number(r, "mode")?
                && held_custody(kind, m.uid(), m.gid(), m.mode() & 0o7777),
            "held input custody: {kind}"
        );
        let mut expected_id = r.clone();
        expected_id["bytes"] = r["size"].clone();
        same_identity(&identity(&m), &expected_id)?;
        if kind == "slot-to-cid" {
            // The original compact index is owner-writable on the host. The
            // qualified namespace binds it read-only. Recheck its content
            // before and after validating the closure, along with the inode.
            ensure!(m.len() == 15_715_981, "compact index size");
            ensure!(
                expected["sha256"]
                    == "e243e4dac4dcb599dc5405a2bd59896792393eb88b4ddee01386e20001a9c2e6",
                "compact index hash pin"
            );
            Inputs::default().bytes(expected)?;
            ensure!(
                fingerprint(&m) == fingerprint(&fs::symlink_metadata(path)?),
                "compact index changed"
            );
        }
        ensure!(
            seen.insert(kind, fingerprint(&m)).is_none(),
            "repeated input kind"
        );
    }
    ensure!(
        seen.keys().copied().collect::<Vec<_>>()
            == [
                "bootstrap",
                "cid-to-offset-and-size",
                "genesis",
                "slot-to-cid"
            ],
        "held input set"
    );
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
fn checkpoint_chain(p: &Value, t: &Value) -> Result<()> {
    let expected = [&p["cold"], &p["earlier_intermediate"], &p["intermediate"], &p["seam"]];
    ensure!(p["checkpoint_chain"] == json!(expected), "four exact checkpoints");
    let events = t["private_output"]["native_events"].as_array().context("native events")?;
    let mut checkpoints = Vec::new();
    for event in events {
        if let Some((_, row)) = text(event, "MESSAGE")?.split_once("historical checkpoint ") {
            ensure!(event["_SYSTEMD_INVOCATION_ID"] == PRODUCER
                && event["_SYSTEMD_UNIT"] == "horizon-qualify-230-99689371-retained-disk-v2.service"
                && event["_BOOT_ID"] == t["boot_id"] && event["_EXE"] == p["node"]["path"]
                && event["_UID"] == "1000", "checkpoint native identity");
            let mut checkpoint = json!({});
            for item in row.split_whitespace() {
                let (key, value) = item.split_once('=').context("checkpoint token")?;
                let key = match key { "transactions" => "transaction_count", "complete" => "slot_complete", "writes" => "write_count", k => k };
                ensure!(CHECKPOINT_KEYS.contains(&key) && checkpoint.get(key).is_none(), "checkpoint key");
                checkpoint[key] = match key {
                    "bank_hash" | "accounts_hash" | "last_blockhash" => json!(value),
                    "slot_complete" => json!(value.parse::<bool>()?),
                    _ => json!(value.parse::<u64>()?),
                };
            }
            ensure!(checkpoint.as_object().context("checkpoint")?.len() == 10, "ten fields");
            checkpoints.push(checkpoint);
        }
    }
    ensure!(json!(checkpoints) == p["checkpoint_chain"], "native ten-field sequence");
    ensure!(p["next_strict_scope"] == json!({"first_slot":FIRST,"last_slot":SEAM,"positions":23727,"blocks":22500,"skips":1227,"raw_write_start":117325814527u64,"raw_write_end_exclusive":117404387187u64,"all_record_fields_required":true,"raw_write_translation":false}), "next strict scope");
    Ok(())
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
        t["schema"] == "foundation-epoch230-99689371-retained-disk-terminal-v2"
            && t["epoch"] == 230
            && t["unit"] == "horizon-qualify-230-99689371-retained-disk-v2.service"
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
            && t["recorded_positions"] == 23727
            && t["publication_authorized"] == false,
        "closed retained replay"
    );
    checkpoint_chain(p, t)?;
    ensure!(*refs == p["accepted_predecessor"], "exact accepted predecessor receipts");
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
        *seam == p["seam"]
            && seam["slot"] == SEAM
            && seam["slot_complete"] == true
            && seam["accounts_hash"] == "2n92BMm9XpfsVwGnjYawRvfKcnpJiGbd9WAsx4JRniMN"
            && seam["last_blockhash"] == "372axwQeHB5beBxB8kRDcUNkeAhCA4bY1a9NQdkfbtbM"
            && number(seam, "next_write_version")?
                > number(&p["intermediate"], "next_write_version")?
            && seam["write_count"].is_u64(),
        "real warm seam"
    );
    ensure!(
        full["schema"] == "foundation-epoch230-99689371-independent-private-poh-v1"
            && full["terminal"] == refs["terminal"]
            && full["producer_invocation"] == PRODUCER
            && full["verifier_invocation"] == "f5f31215664b4961afed22c28202f677"
            && full["launch"] == refs["launch"]
            && launch["owner"]["InvocationID"] == full["verifier_invocation"]
            && full["archive"] == output["archive"]
            && full["manifest"] == output["manifest"]
            && full["full_poh_verified"] == true
            && full["positions"] == 23727
            && full["blocks"] == 22500
            && full["skipped_slots"] == 1227
            && full["publication_authorized"] == false,
        "predecessor PoH"
    );
    ensure!(
        c["schema"] == "foundation-epoch230-99689371-independent-private-full-and-overlap-v1"
            && c["full_poh"] == refs["full_poh"]
            && c["strict_overlap"] == refs["strict_overlap"]
            && c["strict_overlap_verified"] == true
            && c["overlap_positions"] == 15540,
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
        strict["schema"] == "foundation-epoch230-99689371-strict-retained-overlap-v1"
            && strict["epoch"] == 230
            && strict["first_slot"] == FIRST
            && strict["last_slot"] == 99681184
            && strict["positions"] == 15540
            && strict["blocks"] == 14700
            && strict["skipped_slots"] == 840
            && strict["predecessor"] == older["terminal"]
            && strict["predecessor_completion"] == older["completion"]
            && strict["predecessor_full_poh"] == older["full_poh"]
            && strict["predecessor_verified_drain"] == older["drain"]
            && strict["predecessor_archive"] == prev["verified_archive"]
            && strict["successor"] == refs["terminal"]
            && strict["successor_invocation"] == PRODUCER
            && strict["successor_archive"] == full["archive"]
            && strict["successor_full_poh"] == refs["full_poh"]
            && strict["raw_write_start"] == p["cold"]["next_write_version"]
            && strict["raw_write_end_exclusive"] == p["intermediate"]["next_write_version"]
            && strict["strict_overlap_accepted"] == true
            && strict["normalized_sha256"] == "68b9d72a238ef85a8690cddcda4852f5d141c9d83e510784cf31cbb44e455f28"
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
            && profile["epoch"] == 230
            && profile["prepared_source"] == p["prior_prospect"]
            && profile["bootstrap_custody"] == p["custody"]
            && profile["bootstrap_bank_witness"] == p["bank"],
        "producer and source binding"
    );
    let prior = i.json(&p["prior_prospect"])?;
    let bank = i.json(&p["bank"])?;
    let cust = i.json(&p["custody"])?;
    let compiled = i.json(&p["stock_source_review"])?;
    ensure!(
        bank["result"]["comparison"]["consensus_match"] == true
            && bank["result"]["replay_entries_processed"] == 0
            && bank["producer_drained"] == true
            && bank["guard_drained"] == true
            && bank["result"]["checkpoint"] == p["cold"]
            && p["cold"] == profile["expected_cold_bootstrap"]
            && p["cold"]["next_write_version"] == 117325814527u64
            && p["cold"]["write_count"] == 0,
        "cold Bank"
    );
    ensure!(
        p["intermediate"] == prior["seam"]
            && p["intermediate"] == profile["required_warm_seam"]
            && p["intermediate"]["next_write_version"] == 117377034019u64
            && p["intermediate"]["write_count"] == 653,
        "retained intermediate"
    );
    ensure!(
        reg["bootstrap_custody"] == p["custody"]
            && cust["slot"] == BOOT
            && cust["single_copy"] == true
            && cust["readback_drained"] == true
            && cust["producer_drained"] == true
            && cust["path"] == p["input_bindings"]["bootstrap"]["path"]
            && cust["sha256"] == p["input_bindings"]["bootstrap"]["sha256"],
        "snapshot custody"
    );
    ensure!(
        profile["node"] == p["node"]
            && profile["worker"] == p["worker"]
            && compiled["stock_node"] == p["node"]
            && compiled["stock_worker"] == p["worker"]
            && profile["compiled_source"] == p["stock_source_review"],
        "generic stock image provenance"
    );
    let held = held_inputs(&p, &profile)?;
    let bindref = json!({"path":binding,"sha256":binding_sha});
    let b = i.json(&bindref)?;
    ensure!(
        b["schema"] == "foundation-230-99698428-predecessor-closure-binding-v2"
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
    let target = text(&profile, "archive")?;
    let closed_outputs = || -> Result<Vec<Value>> {
        Ok(vec![
            output_identity(&full["archive"], target)?,
            output_identity(&full["manifest"], &format!("{target}.segment.json"))?,
        ])
    };
    let outputs = closed_outputs()?;
    let result = json!({"schema":"foundation-230-99698428-retained-source-candidate-v2","epoch":230,"bootstrap_slot":BOOT,"first_slot":FIRST,"last_slot":LAST,"recorded_first_slot":FIRST,"new_first_slot":NEW_FIRST,"full":p["full"],"new":p["new"],"overlap":p["overlap"],"strict_all_record_fields_required":true,"raw_write_translation":false,"required_checkpoint_chain":p["checkpoint_chain"],"required_strict_scope":p["next_strict_scope"],"cold":p["cold"],"intermediate":p["intermediate"],"seam":t["private_output"]["terminal_checkpoint"],"closure_binding":bindref,"closed_predecessor":r,"verified_archive":full["archive"],"verified_manifest":full["manifest"],"source_inputs":pref,"source_refs":i.refs,"node":p["node"],"worker":p["worker"],"held_inputs":p["input_bindings"],"bootstrap_custody":p["custody"],"target_metadata":p["target"],"checkpoint_names":p["checkpoint_names"],"target_blockhash":"a511BKLZBwhdoddSWVxbEWAfVR4wWLar9744tR99SGX","fresh_gcs_metadata":false,"snapshot_payload_bytes_to_transfer":0,"successor_full_poh_verified":false,"successor_strict_overlap_verified":false,"replay_admitted":false,"publication_authorized":false});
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
        "usage: epoch230_99698428_retained_v2_source PLAN REAL_CLOSURE SHA256 NEW_OUTPUT"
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
        inputs.json(&json!({"path":"/home/ubuntu/.jetstreamer-private/230-successor-v1004-evidence-dec12/source-prospect.json","sha256":PLAN_SHA}))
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
            b["readonly_bindings"][0][k] = json!("changed");
            assert!(held_inputs(&p, &b).is_err())
        }
        assert!(held_custody("slot-to-cid", 1000, 1000, 0o600));
        for mode in [0o400, 0o620, 0o660, 0o666, 0o700] {
            assert!(!held_custody("slot-to-cid", 1000, 1000, mode));
        }
        for kind in ["bootstrap", "cid-to-offset-and-size", "genesis", "foreign"] {
            assert!(!held_custody(kind, 1000, 1000, 0o600));
        }
        for (uid, gid) in [(0, 0), (0, 1000), (1000, 0)] {
            assert!(!held_custody("slot-to-cid", uid, gid, 0o600));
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
        for key in CHECKPOINT_KEYS {
            let mut changed = docs.clone();
            changed.get_mut("terminal").unwrap()["private_output"]["terminal_checkpoint"][key] = Value::Null;
            assert!(check(&changed).is_err(), "seam {key}");
        }
        for n in 0..4 {
            let mut changed = docs.clone();
            changed.get_mut("terminal").unwrap()["private_output"]["native_events"][n]["_SYSTEMD_INVOCATION_ID"] = json!("foreign");
            assert!(check(&changed).is_err(), "native checkpoint {n}");
        }
        let mut old = docs.clone();
        old.get_mut("terminal").unwrap()["schema"] = json!("foundation-epoch230-99689371-retained-disk-terminal-v1");
        assert!(check(&old).is_err());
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
