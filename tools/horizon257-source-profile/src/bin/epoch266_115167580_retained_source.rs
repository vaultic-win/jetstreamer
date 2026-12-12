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
    path::Path,
};

const BOOT: u64 = 115_133_733;
const FIRST: u64 = BOOT + 1;
const SEAM: u64 = 115_161_723;
const NEW_FIRST: u64 = SEAM + 1;
const LAST: u64 = 115_167_580;
const START: u64 = 266 * 432_000;
const CAR_BYTES: u64 = 396_186_095_544;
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
const PARENT_SHA: &str = "74025876e73cfaa97de9bc4672abc896d46ba10cd5d574da4ab548a97e307a51";
const WORKER_SHA: &str = "763f1aff1f752f0d9886f0f2324a73c9c66a154269d28931575744316bb2f220";
const PARENT_REV: &str = "6763de72d34a2fbb146401b6cca330d8e19f657a";

const PLAN_SHA: &str = "61518366a4fc316351e67d48d2eeb844eaf5adceadabfc986f7944a769a337f1";
const PRODUCER: &str = "959a191fbefc4e09a9f068b90aeeb84a";
const RUNTIME: &str = "/var/lib/jetstreamer/horizon266-115161723-retained-disk-dec12-v1";
const VERIFICATION: &str =
    "/var/lib/jetstreamer/horizon266-115161723-retained-private-verification-v1";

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
        p["schema"] == "foundation-266-115167580-retained-prospect-v1"
            && p["epoch"] == 266
            && p["first_slot"] == FIRST
            && p["new_first_slot"] == NEW_FIRST
            && p["bootstrap_slot"] == BOOT
            && p["seam_slot"] == SEAM
            && p["last_slot"] == LAST,
        "source scope"
    );
    ensure!(
        p["seam_identity_pending"] == false
            && p["predecessor_full_and_strict_verified"] == false
            && p["closure_binding_required"] == true
            && p["full_poh_verified"] == false
            && p["strict_overlap_verified"] == false
            && p["fresh_gcs_metadata"] == true
            && p["replay_admitted"] == false
            && p["publication_authorized"] == false,
        "prospect authority"
    );
    counts(&p["full"], 33847, 27600, 6247, 26_363_918_191)?;
    counts(&p["overlap"], 27990, 22400, 5590, 20_556_059_010)?;
    counts(&p["new"], 5857, 5200, 657, 5_807_859_181)?;
    let prior = inputs.json(&p["prior_prospect"])?;
    ensure!(
        p["prior_prospect"]["sha256"]
            == "9590d1d308d75c7eeec5fcfaf76ac7ccb6eeb14901be16dd997452845f9cbc58"
            && prior["epoch"] == 266
            && prior["raw_index"] == p["index"]
            && prior["first_slot"] == FIRST
            && prior["last_slot"] == SEAM
            && prior["positions"] == 27990
            && prior["blocks"] == 22400
            && prior["skips"] == 5590,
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
    let previous = inputs.json(&source_inputs["prior_prospect"])?;
    let previous_inputs = inputs.json(&previous["source_inputs"])?;
    let older = inputs.json(&previous_inputs["prior_prospect"])?;
    let older_inputs = inputs.json(&older["source_inputs"])?;
    let initial = inputs.json(&older_inputs["initial_source"])?;
    let earlier = inputs.json(&older_inputs["prior_source"])?;
    let mut inherited = slots(&initial["finalized_slots"])?;
    inherited.extend(slots(&earlier["finalized_new_slots"])?);
    inherited.extend(slots(&older["finalized_new_slots"])?);
    inherited.extend(slots(&previous["finalized_new_slots"])?);
    inherited.extend(slots(&prior["finalized_new_slots"])?);
    ensure!(
        bytes == 26_363_918_191
            && old_bytes == 20_556_059_010
            && new_bytes == 5_807_859_181
            && old.len() == 22400
            && old == inherited
            && new.len() == 5200
            && all == [old, new.clone()].concat(),
        "retained raw interval"
    );
    let census = inputs.json(&p["census"])?;
    ensure!(
        census["first_slot"] == NEW_FIRST
            && census["last_slot"] == LAST
            && census["blocks"] == 5200
            && census["skips"] == 657
            && census["raw_index"] == p["index"]
            && census["payload_bytes_read"] == 0,
        "census scope"
    );
    let pages = census["pages"].as_array().context("pages")?;
    ensure!(pages.len() == 23, "page count");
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
        edges[SEAM.to_string()]["blockhash"]
            == prior["finalized_edges"][SEAM.to_string()]["blockhash"]
            && edges[NEW_FIRST.to_string()]["parentSlot"] == SEAM
            && edges[NEW_FIRST.to_string()]["previousBlockhash"]
                == edges[SEAM.to_string()]["blockhash"]
            && edges[LAST.to_string()]["blockhash"]
                == "DoYByMoXYK8KTxehATCHacbJZzCq5Pjv9k1rRkZzWibQ"
            && edges[LAST.to_string()]["parentSlot"] == new[new.len() - 2]
            && number(&edges[LAST.to_string()], "blockHeight")?
                .checked_sub(number(&edges[SEAM.to_string()], "blockHeight")?)
                == Some(5200)
            && number(&edges[NEW_FIRST.to_string()], "blockHeight")?
                == number(&edges[SEAM.to_string()], "blockHeight")? + 1
            && number(&edges[SEAM.to_string()], "blockTime")?
                <= number(&edges[NEW_FIRST.to_string()], "blockTime")?
            && number(&edges[NEW_FIRST.to_string()], "blockTime")?
                < number(&edges[LAST.to_string()], "blockTime")?,
        "header ancestry"
    );
    let listing = inputs.json(&p["listing"])?;
    ensure!(
        p["listing"]["sha256"]
            == "819e95fa4d2e2ea8de95971a7303a57a9bc178dd568b566a17e7ce891a62c2bb",
        "NY5 listing"
    );
    let prefix = "114910768/hourly/snapshot-";
    let mut following = Vec::new();
    for row in listing.as_array().context("listing rows")? {
        if let Some(name) = row["metadata"]["name"]
            .as_str()
            .and_then(|n| n.strip_prefix(prefix))
        {
            let (number, _) = name.split_once('-').context("snapshot name")?;
            let slot = number.parse::<u64>()?;
            if slot > SEAM {
                following.push((slot, row));
            }
        }
    }
    following.sort_by_key(|x| x.0);
    ensure!(
        following
            .first()
            .is_some_and(|(slot, row)| *slot == LAST && **row == p["cached_endpoint"])
            && following.iter().filter(|(slot, _)| *slot == LAST).count() == 1,
        "adjacent cached endpoint"
    );
    let row = &p["cached_endpoint"];
    let m = &row["metadata"];
    let name = "snapshot-115167580-GDpwM5cr8gLtKUbu2RL5ebccKv6772Pf97A2Zc1cohLs.tar.zst";
    ensure!(
        m["name"] == format!("114910768/hourly/{name}")
            && m["bucket"] == "mainnet-beta-ledger-us-ny5"
            && m["generation"] == "1641767233993758"
            && m["size"] == "16592143561"
            && m["md5Hash"] == "Me700v+NnNENr199gqz7Hw=="
            && m["crc32c"] == "hSPmVw=="
            && p["target_generation"] == 1641767233993758u64
            && p["target_size"] == 16592143561u64
            && row["url"] == p["target"]
            && row["url"]
                == format!(
                    "gs://mainnet-beta-ledger-us-ny5/114910768/hourly/{name}#1641767233993758"
                ),
        "cached generation or name"
    );
    ensure!(
        p["fresh_target_metadata"]["sha256"]
            == "982f18700a522e14f57f70a06630555333b417aa4191cf94236e0c5d0d60ef1d",
        "exact fresh GCS metadata"
    );
    let fresh = inputs.json(&p["fresh_target_metadata"])?;
    ensure!(
        fresh == *m,
        "fresh GCS identity differs from cached exact generation"
    );
    ensure!(
        p["fresh_metadata_prospect"]["sha256"]
            == "c67ab8ca891d49e4760d0a165c2dd6bae1b0e6279d23b01b47b7039c490f8cbf",
        "original metadata prospect"
    );
    let prospect = inputs.json(&p["fresh_metadata_prospect"])?;
    ensure!(
        prospect["fresh_finalized_rpc"] == p["census"]
            && prospect["actual_predecessor_checkpoint"] == p["seam"]
            && prospect["actual_predecessor_terminal"] == p["terminal"],
        "captured prospect binding"
    );
    let old_names = String::from_utf8(inputs.bytes(&p["prior_checkpoint_names"])?)?;
    ensure!(
        old_names.lines().count() == 6
            && old_names.ends_with('\n')
            && inputs.bytes(&p["checkpoint_names"])? == format!("{old_names}{name}\n").as_bytes(),
        "seven checkpoint names"
    );
    Ok(())
}

fn held_inputs(p: &Value, profile: &Value) -> Result<Vec<Value>> {
    let bindings = profile["readonly_bindings"]
        .as_array()
        .context("bindings")?;
    ensure!(
        bindings.len() == 6 && profile["readonly_bindings"] == p["input_bindings"],
        "six exact held bindings"
    );
    let mut seen = BTreeMap::new();
    let custody = p["held_input_custody"].as_array().context("held custody")?;
    ensure!(custody.len() == bindings.len(), "custody count");
    for (r, c) in bindings.iter().zip(custody) {
        ensure!(
            c["path"] == r["path"]
                && c["sha256"] == r["sha256"]
                && c["uid"] == 0
                && number(c, "mode")? & 0o222 == 0,
            "held custody row"
        );
        let path = Path::new(text(r, "path")?);
        let m = fs::symlink_metadata(path)?;
        ensure!(
            path.is_absolute()
                && path.canonicalize()? == path
                && m.is_file()
                && m.nlink() == 1
                && u64::from(m.uid()) == number(c, "uid")?
                && u64::from(m.gid()) == number(c, "gid")?
                && u64::from(m.mode() & 0o7777) == number(c, "mode")?,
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
        t["schema"] == "foundation-epoch266-115161723-retained-disk-terminal-v1"
            && t["epoch"] == 266
            && t["unit"] == "horizon-qualify-266-115161723-retained-disk-v1.service"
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
            && t["recorded_positions"] == 27990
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
    ensure!(
        seam.as_object().is_some_and(|m| m.len() == 10)
            && ["bank_hash", "accounts_hash", "last_blockhash"]
                .iter()
                .all(|k| seam[*k].as_str().is_some_and(|v| !v.is_empty()))
            && [
                "slot",
                "capitalization",
                "transaction_count",
                "tick_height",
                "next_write_version",
                "write_count"
            ]
            .iter()
            .all(|k| seam[*k].is_u64()),
        "checkpoint types"
    );
    for k in CHECKPOINT_KEYS {
        ensure!(!seam[k].is_null(), "seam field {k}");
    }
    ensure!(
        seam == &p["seam"]
            && seam["slot"] == SEAM
            && seam["slot_complete"] == true
            && seam["accounts_hash"] == "7KZi6rKZB1kQfts5pW1dSCA7jnaXWE21h6fDaeQdfcqm"
            && seam["last_blockhash"] == "7q5DjxiyaxLttMmtrZQogdFNsANjRb7Drsz7Amtqh81c"
            && number(seam, "next_write_version")?
                > number(&p["intermediate"], "next_write_version")?
            && seam["write_count"].is_u64(),
        "real warm seam"
    );
    ensure!(
        full["schema"] == "foundation-epoch266-115161723-independent-private-poh-v1"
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
            && full["positions"] == 27990
            && full["blocks"] == 22400
            && full["skipped_slots"] == 5590
            && full["publication_authorized"] == false,
        "predecessor PoH"
    );
    ensure!(
        c["schema"] == "foundation-epoch266-115161723-independent-private-full-and-overlap-v1"
            && c["full_poh"] == refs["full_poh"]
            && c["strict_overlap"] == refs["strict_overlap"]
            && c["strict_overlap_verified"] == true
            && c["overlap_positions"] == 21683,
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
        strict["schema"] == "foundation-epoch266-115161723-strict-retained-overlap-v1"
            && strict["epoch"] == 266
            && strict["first_slot"] == FIRST
            && strict["last_slot"] == 115155416
            && strict["positions"] == 21683
            && strict["blocks"] == 17200
            && strict["skipped_slots"] == 4483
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
fn reconcile(r: &Value, z: &Value, full: &Value, d: &Value) -> Result<()> {
    ensure!(
        z["schema"] == "foundation-strict-collector-reconciliation-v1"
            && z["epoch"] == 266
            && z["terminal"] == r["terminal"]
            && z["full_poh"] == r["full_poh"]
            && z["strict"] == r["strict_overlap"]
            && z["verification"] == r["drain"]
            && z["verified_positions"] == 27990
            && z["overlap"] == 21683
            && z["worker_invocation"] == full["verifier_invocation"]
            && z["worker_success"]["__CURSOR"] == d["pid1_success_cursor"]
            && z["publication_authorized"] == false,
        "collector closure"
    );
    ensure!(
        hex(&z["collector_invocation"], 32)
            && z["collector_invocation"] != "00000000000000000000000000000000"
            && z["collector_invocation"] != z["worker_invocation"],
        "collector identity"
    );
    for (key, iid) in [
        ("worker_success", &z["worker_invocation"]),
        ("collector_end", &z["collector_invocation"]),
    ] {
        let event = &z[key];
        ensure!(
            event["_PID"] == "1"
                && &event["INVOCATION_ID"] == iid
                && event["_BOOT_ID"] == z["boot"]
                && event["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448",
            "PID1 closure"
        );
    }
    ensure!(
        serde_json::from_str::<Value>(text(&z["collector_record"], "MESSAGE")?)? == r["drain"],
        "collector drain message"
    );
    for key in ["worker_state", "collector_state"] {
        let state = &z[key];
        ensure!(
            state["MainPID"] == "0"
                && state["ControlPID"] == "0"
                && state["ControlGroup"] == ""
                && state["Result"] == "success"
                && state["ExecMainStatus"] == "0"
                && state["ActiveState"] == "inactive",
            "physical drain"
        );
    }
    Ok(())
}
fn provenance(inputs: &mut Inputs, p: &Value, profile: &Value) -> Result<Value> {
    ensure!(
        profile["prepared_source"] == p["prior_prospect"]
            && profile["bootstrap_custody"] == p["custody"]
            && profile["bootstrap_bank_witness"] == p["bank"]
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
            && profile["epoch"] == 266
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
            && p["cold"] == profile["restored_bank_reference"]
            && p["cold"]["next_write_version"] == 188195934302u64
            && p["cold"]["write_count"] == 0,
        "cold Bank"
    );
    ensure!(
        p["intermediate"] == prior["overlap"]["checkpoint"]
            && p["intermediate"] == profile["strict_overlap_reference"]
            && p["intermediate"]["next_write_version"] == 188269652132u64
            && p["intermediate"]["write_count"] == 1573
            && p["older_intermediate"] == profile["intermediate_checkpoint"]
            && p["older_intermediate"] == prior["overlap"]["intermediate_checkpoint"]
            && p["oldest_intermediate"] == profile["older_intermediate_checkpoint"]
            && p["oldest_intermediate"] == prior["overlap"]["older_intermediate_checkpoint"]
            && p["coldest_intermediate"] == profile["oldest_intermediate_checkpoint"]
            && p["coldest_intermediate"] == prior["overlap"]["oldest_intermediate_checkpoint"],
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
            && prior["runtime_provenance"]["parent"] == p["node"]
            && prior["runtime_provenance"]["worker"] == p["worker"],
        "generic stock image provenance"
    );
    let provenance = provenance(&mut i, &p, &profile)?;
    ensure!(
        cust["generation"] == 1641767236403795u64
            && cust["bytes"] == 16462310613u64
            && cust["sha256"] == "1ecf04147e8fa7515a2a280af63aeac567c45a8a57b8ab0771a07bb50749eea2",
        "snapshot identity"
    );
    ensure!(
        p["checkpoint_chain"]
            == json!([
                p["cold"],
                p["coldest_intermediate"],
                p["oldest_intermediate"],
                p["older_intermediate"],
                p["intermediate"],
                p["seam"]
            ]),
        "ordered checkpoint chain"
    );
    ensure!(
        p["seam"]["slot"] == SEAM
            && p["seam"]["next_write_version"] == 188292340613u64
            && p["seam"]["write_count"] == 1558,
        "actual predecessor raw cursor"
    );
    ensure!(
        p["worker_execution_route"] == profile["worker_execution_route"]
            && p["worker_execution_route"]["method"] == "hash-copy-then-exec"
            && p["worker_execution_route"]["source_mount_noexec"] == true
            && p["worker_execution_route"]["guarded_probe_required"] == true
            && p["worker_execution_route"]["probe_protocol_frames"] == 0,
        "qualified private worker execution route"
    );
    let held = held_inputs(&p, &profile)?;
    let bindref = json!({"path":binding,"sha256":binding_sha});
    let b = i.json(&bindref)?;
    ensure!(
        b["schema"] == "foundation-266-115167580-predecessor-closure-binding-v1"
            && b["source_inputs"] == pref
            && b["cold_checkpoint"] == p["cold"],
        "late-bound receipt scope"
    );
    let r = &b["receipts"];
    ensure!(
        r["terminal"] == p["terminal"],
        "exact original terminal receipt"
    );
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
    let reconciled = receipt(
        &mut i,
        &r["closure"],
        Path::new(text(&r["closure"], "path")?),
    )?;
    reconcile(r, &reconciled, &full, &d)?;

    ensure!(
        b["actual_predecessor_checkpoint"] == t["private_output"]["terminal_checkpoint"]
            && b["actual_predecessor_checkpoint"] == p["seam"]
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
    let (new_slots, new_bytes) = index_rows(&i.bytes(&p["index"])?, NEW_FIRST, LAST, CAR_BYTES)?;
    let census = i.json(&p["census"])?;
    let seam = &t["private_output"]["terminal_checkpoint"];
    let prior_refs = json!({
        "terminal":r["terminal"], "completion":r["completion"], "full_poh":r["full_poh"],
        "strict_overlap":r["strict_overlap"], "drain":r["drain"],
        "archive":full["archive"], "manifest":full["manifest"], "guard_exit_record":t["guard"],
    });
    let result = json!({
        "schema":"foundation-266-115167580-retained-source-candidate-v1", "epoch":266,
        "bootstrap_slot":BOOT, "first_slot":FIRST, "recorded_first_slot":FIRST,
        "last_slot":LAST, "new_segment_first_slot":NEW_FIRST,
        "positions":33847, "blocks":27600, "skips":6247, "indexed_bytes":26_363_918_191u64,
        "overlap":{
            "first":FIRST, "last":SEAM, "positions":27990, "blocks":22400, "skips":5590,
            "indexed_bytes":20_556_059_010u64, "strict_comparison_required":true,
            "comparison_scope":"all 27990 overlap positions and every archive record field",
            "all_ten_checkpoint_fields_required":true, "checkpoint":seam,
            "intermediate_checkpoint":p["intermediate"], "older_intermediate_checkpoint":p["older_intermediate"], "oldest_intermediate_checkpoint":p["oldest_intermediate"], "coldest_intermediate_checkpoint":p["coldest_intermediate"]
        },
        "new_segment":{"first":NEW_FIRST,"last":LAST,"positions":5857,"blocks":5200,"skips":657,"indexed_bytes":new_bytes},
        "cursor_policy":{
            "normalize":false, "cold":p["cold"], "seam":seam, "intermediate":p["intermediate"],
            "older_intermediate":p["older_intermediate"], "oldest_intermediate":p["oldest_intermediate"], "coldest_intermediate":p["coldest_intermediate"], "historical_warm_reference":bank["result"]["reference"],
            "historical_delta_may_be_applied":false
        },
        "source_inputs":pref, "closure_binding":bindref, "checkpoint_chain":p["checkpoint_chain"], "worker_execution_route":p["worker_execution_route"], "metadata_refs":i.refs, "raw_index":p["index"],
        "finalized_new_slots":new_slots, "finalized_edges":census["edges"], "checkpoint_names":p["checkpoint_names"],
        "bootstrap_custody":p["custody"], "cold_bank":p["bank"], "closed_predecessor":prior_refs,
        "held_identities":p["held_input_custody"], "closed_output_identities":outputs, "runtime_provenance":provenance,
        "target_snapshot":{"cached_listing":p["listing"],"row":p["cached_endpoint"],
            "authority":"root-authenticated exact GCS generation","fresh_metadata_authenticated":true,"fresh_metadata":p["fresh_target_metadata"]},
        "required_before_replay":["new-scope namespace/noexec fixture","actual ten-field cold Bank and retained seam continuity",
            "qualified replay, guard, terminal, full-PoH and strict-overlap controls","fresh resource fit and guarded admission"],
        "new_snapshot_payload_bytes":0,"archive_payload_read":false,"snapshot_payload_read":false,
        "current_replay_verified":false,"strict_overlap_verified":false,"new_runtime_qualified":false,
        "replay_admitted":false,"publication_authorized":false
    });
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
        "usage: epoch266_115167580_retained_source PLAN REAL_CLOSURE SHA256 NEW_OUTPUT"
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
    #[test]
    fn exact_interval_counts() -> Result<()> {
        counts(
            &json!({"positions":33847,"blocks":27600,"skips":6247,"indexed_bytes":26363918191u64}),
            33847,
            27600,
            6247,
            26363918191,
        )?;
        assert_eq!(SEAM - FIRST + 1, 27990);
        assert_eq!(LAST - NEW_FIRST + 1, 5857);
        Ok(())
    }
    #[test]
    fn altered_counts_rejected() {
        for key in ["positions", "blocks", "skips", "indexed_bytes"] {
            let mut v = json!({"positions":33847,"blocks":27600,"skips":6247,"indexed_bytes":26363918191u64});
            v[key] = json!(0);
            assert!(counts(&v, 33847, 27600, 6247, 26363918191).is_err());
        }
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
    fn raw_discontinuous_extent_rejected() {
        let mut r = vec![0; 432000 * 12];
        let n = (FIRST - START) as usize * 12;
        r[n + 8] = 1;
        r[n + 12..n + 20].copy_from_slice(&2u64.to_le_bytes());
        r[n + 20] = 1;
        assert!(index_rows(&r, FIRST, FIRST + 1, CAR_BYTES).is_err());
    }
    #[test]
    fn digest_and_invocation_require_lower_hex() {
        for n in [32, 64] {
            assert!(hex(&json!("a".repeat(n)), n));
            for s in [String::new(), "G".repeat(n), "a".repeat(n - 1)] {
                assert!(!hex(&json!(s), n));
            }
        }
    }
    #[test]
    fn finalized_rpc_scope_rejected() {
        let q = json!({"jsonrpc":"2.0","id":"x","method":"getBlocks","params":[NEW_FIRST,LAST,{"commitment":"finalized"}]});
        let r = json!({"jsonrpc":"2.0","id":"x","result":[NEW_FIRST]});
        let p = json!({"first":NEW_FIRST,"last":LAST,"count":1});
        assert!(page(&p, &q, &r, NEW_FIRST, LAST).is_ok());
        let mut b = q.clone();
        b["params"][2]["commitment"] = json!("confirmed");
        assert!(page(&p, &b, &r, NEW_FIRST, LAST).is_err());
        let mut b = r;
        b["id"] = json!("foreign");
        assert!(page(&p, &q, &b, NEW_FIRST, LAST).is_err());
    }
    #[test]
    fn incomplete_closure_and_identity_rejected() {
        let v = json!({});
        assert!(reconcile(&v, &v, &v, &v).is_err());
        assert!(closure(&v, &v, &v, &v, &v, &v, &v, &v, &v).is_err());
        assert!(same_identity(&json!({"device":1}), &json!({"device":1})).is_err());
    }
    #[test]
    #[ignore = "root-admitted exact metadata qualification only"]
    fn actual_source_metadata() -> Result<()> {
        let mut i = Inputs::default();
        let p=i.json(&json!({"path":"/home/ubuntu/.jetstreamer-private/foundation266-successor-v1014-dec12/scripts/horizon_foundation_delivery247_20261124/epoch266_115167580_retained_source/source-prospect.json","sha256":PLAN_SHA}))?;
        bounded_source(&mut i, &p)?;
        let profile = i.json(&p["profile"])?;
        held_inputs(&p, &profile)?;
        provenance(&mut i, &p, &profile)?;
        i.recheck()
    }
}
