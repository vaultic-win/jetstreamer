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
const SEAM: u64 = 115_167_580;
const NEW_FIRST: u64 = SEAM + 1;
const LAST: u64 = 115_174_703;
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
        ensure!(
            matches!(p.extension().and_then(|e| e.to_str()), Some("json" | "txt"))
                || (p == Path::new(RAW_PATH) && r["sha256"] == RAW_SHA),
            "metadata or the single pinned slot-range table only"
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

const PLAN_PATH: &str = "/home/ubuntu/.jetstreamer-private/foundation266-independent115174703-joint-dec13-v1/scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_retained_source/source-prospect.json";
const BINDING_PATH: &str = "/home/ubuntu/.jetstreamer-private/foundation266-independent115174703-joint-dec13-v1/scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_retained_source/closure-binding.json";
const BINDING_SHA: &str = "b1ffe3401a76a8135dcd03688a1d77b762a3855e07261a28c81a84fa3d4dc503";
const RAW_PATH: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/266-next-115133733/epoch-266-slot-ranges.raw";
const PLAN_SHA: &str = "88d10faf58ed34b1d3797133a548061ada0775f7bcd0f0878ed90db6d1f4ea65";
const PRODUCER: &str = "b2a851cce4094015bf98df5d67debdb2";
const RUNTIME: &str = "/var/lib/jetstreamer/horizon266-115167580-retained-disk-dec12-v1";
const VERIFICATION: &str =
    "/var/lib/jetstreamer/horizon266-115167580-retained-private-verification-v1";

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

const PROSPECT_SHA: &str = "dc5b5e00faa145ec435f4fa858cbdfa04452bb8c8622c61aa4c0f7d891280c91";
const RAW_SHA: &str = "9a78c74ecedbaf592c7650a32148b478a1ef937eb9c19fc7b4e70435d6759b75";
const VERIFIER: &str = "508043d430504282a9470835c457aa88";
const COLLECTOR: &str = "25c4ab7c97a84e4bb3853b0bb9f2c8ba";
const COLLECTOR_UNIT: &str = "foundation-266-115167580-retained-verification-collect-v1.service";
const WORKER_UNIT: &str = "qa-foundation-266-115167580-retained-private-verification-v1.service";
const RECONCILIATION: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/266-strict-collector-closure-v1033.json";
const RECONCILIATION_SHA: &str = "bf4c620baba0930c0b306fb75fc08fe36b76b0836cb66d58d8f0aaca9aba1ecb";
const PREVIOUS_BYTES: u64 = 26_363_918_191;
const STEPS: [u64; 7] = [
    BOOT, 115139016, 115143762, 115150480, 115155416, 115161723, SEAM,
];
const CURSORS: [u64; 7] = [
    188195934302,
    188211659243,
    188224526877,
    188252779262,
    188269652132,
    188292340613,
    188318781042,
];
const WRITES: [u64; 7] = [0, 2793, 1603, 1606, 1573, 1558, 1611];

fn validate_capture(p: &Value, cap: &Value) -> Result<()> {
    ensure!(
        p["schema"] == "foundation-266-115174703-retained-prospect-v1"
            && cap["schema"] == "foundation-266-115174703-prospect-v1"
            && p["prospect"]["sha256"] == PROSPECT_SHA
            && p["epoch"] == 266
            && cap["epoch"] == 266
            && p["first_slot"] == FIRST
            && cap["first"] == FIRST
            && p["new_first_slot"] == NEW_FIRST
            && p["bootstrap_slot"] == BOOT
            && cap["bootstrap"] == BOOT
            && p["seam_slot"] == SEAM
            && cap["seam"] == SEAM
            && p["last_slot"] == LAST
            && cap["terminal"] == LAST,
        "scope"
    );
    ensure!(
        cap["payload_bytes_read"] == 0
            && cap["legacy_reused_after_revalidation"] == true
            && cap["new_bootstrap_requested"] == false
            && cap["admission_authorized"] == false
            && cap["publication_authorized"] == false
            && p["closure_binding_required"] == true
            && p["indexed_bytes_pending_native_scan"] == true
            && p["new_snapshot_payload_bytes"] == 0
            && p["archive_payload_bytes_read"] == 0
            && p["full_poh_verified"] == false
            && p["strict_overlap_verified"] == false
            && p["replay_admitted"] == false
            && p["publication_authorized"] == false,
        "prospect authority"
    );
    ensure!(
        p["captured_receipts"] == cap["previous"]
            && p["census"] == cap["finalized"]
            && p["seam"] == cap["prior_checkpoint"]
            && p["gcs"] == cap["gcs"]
            && p["prior_checkpoint_names"] == cap["checkpoint_names"]
            && p["registration"] == cap["previous"]["registration"]
            && p["terminal"] == cap["previous"]["terminal"]
            && p["profile"] == cap["previous"]["profile"]
            && p["expected_producer"] == PRODUCER
            && cap["raw_write_start"] == CURSORS[0]
            && cap["raw_write_end_exclusive"] == CURSORS[6],
        "original capture links"
    );
    ensure!(
        p["full"] == json!({"positions":40970,"blocks":34000,"skips":6970})
            && p["new"] == json!({"positions":7123,"blocks":6400,"skips":723})
            && cap["full_positions"] == 40970
            && cap["full_blocks"] == 34000
            && cap["full_skips"] == 6970
            && cap["strict_positions"] == 33847
            && cap["new_positions"] == 7123
            && cap["new_blocks"] == 6400
            && cap["new_skips"] == 723,
        "capture totals"
    );
    counts(&p["overlap"], 33847, 27600, 6247, PREVIOUS_BYTES)
}

fn census_page(inputs: &mut Inputs, row: &Value, low: u64) -> Result<Vec<u64>> {
    let high = (low + 255).min(LAST);
    let q = inputs.json(&row["request_ref"])?;
    let a = inputs.json(&row["response"])?;
    ensure!(
        q == row["request"] && q["id"] == format!("foundation266-next-blocks-{low}-{high}"),
        "page binding"
    );
    page(row, &q, &a, low, high)
}

fn header(
    row: &Value,
    q: &Value,
    r: &Value,
    expected: &Value,
    name: &str,
    slot: u64,
) -> Result<()> {
    ensure!(
        row["slot"] == slot
            && row["request"] == *q
            && q == &json!({"method":"getBlock","id":format!("foundation266-next-block-{name}-{slot}"),"jsonrpc":"2.0","params":[slot,{"commitment":"finalized","maxSupportedTransactionVersion":0,"rewards":false,"transactionDetails":"none"}]}),
        "header request"
    );
    let v = response(q, r)?;
    ensure!(
        expected["slot"] == slot
            && v.as_object().is_some_and(|m| m.len() == 5)
            && expected.as_object().is_some_and(|m| m.len() == 6),
        "header size"
    );
    for key in [
        "blockhash",
        "previousBlockhash",
        "blockTime",
        "blockHeight",
        "parentSlot",
    ] {
        ensure!(
            !v[key].is_null() && v[key] == expected[key],
            "header {slot} field {key}"
        );
    }
    Ok(())
}

fn inherited(inputs: &mut Inputs, prior: &Value, index: &Value) -> Result<Vec<u64>> {
    let mut head = prior.clone();
    let mut ranges = Vec::new();
    for slot in [SEAM, 115161723, 115155416, 115150480] {
        ensure!(
            head["epoch"] == 266
                && head["first_slot"] == FIRST
                && head["last_slot"] == slot
                && head["raw_index"] == *index,
            "historical interval {slot}"
        );
        ranges.push(slots(&head["finalized_new_slots"])?);
        let src = inputs.json(&head["source_inputs"])?;
        if slot == 115150480 {
            let previous = inputs.json(&src["prior_source"])?;
            ensure!(
                previous["epoch"] == 266
                    && previous["first_slot"] == FIRST
                    && previous["last_slot"] == 115143762
                    && previous["raw_index"] == *index,
                "historical interval 115143762"
            );
            ranges.push(slots(&previous["finalized_new_slots"])?);
            let initial = inputs.json(&src["initial_source"])?;
            ensure!(
                initial["epoch"] == 266
                    && initial["last_slot"] == 115139016
                    && initial["first_slot"] == FIRST
                    && initial["raw_index"]["path"]
                        == "/var/lib/jetstreamer/horizon266-115139016-next-source-dec10-v1/slot-ranges.raw"
                    && initial["raw_index"]["sha256"] == RAW_SHA,
                "historical start"
            );
            ranges.push(slots(&initial["finalized_slots"])?);
        } else {
            head = inputs.json(&src["prior_prospect"])?;
        }
    }
    ensure!(ranges.len() == 6, "inherited segment count");
    Ok(ranges.into_iter().rev().flatten().collect())
}

fn storage_row(row: &Value, observed: &Value, filename: &str) -> Result<()> {
    let m = &row["metadata"];
    let generation = text(m, "generation")?;
    let size = text(m, "size")?.parse::<u64>()?;
    let name = format!("114910768/hourly/{filename}");
    let expected = json!({"bucket":"mainnet-beta-ledger-us-ny5","name":name,"generation":generation,
     "size":size,"md5":text(m,"md5Hash")?,"crc32c":text(m,"crc32c")?,"etag":text(m,"etag")?});
    ensure!(
        m["name"] == name
            && m["bucket"] == expected["bucket"]
            && row["url"] == format!("gs://mainnet-beta-ledger-us-ny5/{name}#{generation}")
            && observed["url"] == row["url"]
            && observed["authenticated"] == true
            && observed["metadata_only"] == true
            && observed["expected"] == expected
            && observed["observed"] == expected,
        "GCS object binding"
    );
    Ok(())
}

fn storage(inputs: &mut Inputs, p: &Value, cap: &Value) -> Result<()> {
    let g = inputs.json(&p["gcs"])?;
    ensure!(
        g["schema"] == "foundation-266-115174703-gcs-metadata-v1"
            && g["payload_bytes_read"] == 0
            && g["publication_authorized"] == false
            && g["objects"].as_object().is_some_and(|o| o.len() == 3)
            && g["listing"] == p["listing"]
            && p["listing"]["sha256"]
                == "819e95fa4d2e2ea8de95971a7303a57a9bc178dd568b566a17e7ce891a62c2bb",
        "verified object inventory"
    );
    let listing = inputs.json(&g["listing"])?;
    let mut records = BTreeMap::new();
    for row in listing.as_array().context("NY5 listing")? {
        if let Some(n) = row["metadata"]["name"]
            .as_str()
            .and_then(|n| n.strip_prefix("114910768/hourly/snapshot-"))
        {
            let slot = n
                .split_once('-')
                .context("NY5 filename")?
                .0
                .parse::<u64>()?;
            if (BOOT..=LAST).contains(&slot) {
                ensure!(records.insert(slot, row).is_none(), "duplicate checkpoint");
            }
        }
    }
    ensure!(records.len() == 8, "adjacent NY5 targets");
    let mut names = String::new();
    for (i, slot) in STEPS.iter().copied().enumerate() {
        let point = &p["checkpoint_chain"][i];
        let name = format!("snapshot-{slot}-{}.tar.zst", text(point, "accounts_hash")?);
        let row = records.get(&slot).context("retained checkpoint name")?;
        ensure!(
            row["metadata"]["name"] == format!("114910768/hourly/{name}"),
            "retained NY5 name"
        );
        if slot == BOOT || slot == SEAM {
            storage_row(row, &inputs.json(&g["objects"][slot.to_string()])?, &name)?;
        }
        names.push_str(&name);
        names.push('\n');
    }
    ensure!(
        inputs.bytes(&p["prior_checkpoint_names"])? == names.as_bytes(),
        "previous seven names"
    );
    let filename = "snapshot-115174703-7aPm2ekTfjVfZpbKPx1EVLGVaGBYzWJCo6264hzYseRv.tar.zst";
    names.push_str(filename);
    names.push('\n');
    ensure!(
        inputs.bytes(&p["checkpoint_names"])? == names.as_bytes()
            && cap["additional_name"] == filename,
        "eight recorded names"
    );
    let row = *records.get(&LAST).context("missing terminal snapshot")?;
    let m = &row["metadata"];
    ensure!(
        p["cached_endpoint"] == *row
            && p["target"] == row["url"]
            && p["target_accounts_hash"] == "7aPm2ekTfjVfZpbKPx1EVLGVaGBYzWJCo6264hzYseRv"
            && m["generation"] == "1641767239367223"
            && p["target_generation"] == 1641767239367223u64
            && m["size"] == "16623720539"
            && p["target_size"] == 16623720539u64
            && m["md5Hash"] == "H+fLy/EnPOFVnzCz/PG15w=="
            && m["crc32c"] == "yBp/4w=="
            && m["etag"] == "CLf07MjbpfUCEAE="
            && g["objects"][LAST.to_string()] == p["fresh_target_metadata"],
        "target generation and digests"
    );
    storage_row(row, &inputs.json(&p["fresh_target_metadata"])?, filename)
}

fn bounded_source(inputs: &mut Inputs, p: &Value) -> Result<(Vec<u64>, u64, u64)> {
    let cap = inputs.json(&p["prospect"])?;
    validate_capture(p, &cap)?;
    let prior = inputs.json(&p["prior_prospect"])?;
    let approved = inputs.json(&p["prior_acceptance"])?;
    ensure!(
        p["prior_prospect"]["sha256"]
            == "f2c0f5f18af6f127fc5a0198f9d73bc26ec34223c5d6c161f0c33fcbc99216a1"
            && p["prior_acceptance"]["sha256"]
                == "be6e7053fd53a50ce42f2723799cec519128d9eb71581dade188fec9432913dd"
            && approved["proposal"] == p["prior_prospect"]
            && approved["actual_source_validation_succeeded"] == true
            && approved["actual_metadata_test_succeeded"] == true
            && approved["cgroup_drained"] == true
            && approved["tests_passed"] == true
            && approved["normal_test_count"] == 7
            && text(&approved, "pid1_success")?.starts_with("s=")
            && approved["publication_authorized"] == false
            && prior["raw_index"] == p["index"]
            && p["index"]["sha256"] == RAW_SHA
            && p["index"]["path"] == RAW_PATH
            && prior["checkpoint_names"]["sha256"] == p["prior_checkpoint_names"]["sha256"],
        "previous source qualification"
    );
    counts(&prior, 33847, 27600, 6247, PREVIOUS_BYTES)?;
    let raw = inputs.bytes(&p["index"])?;
    let (all, bytes) = index_rows(&raw, FIRST, LAST, CAR_BYTES)?;
    let (old, old_bytes) = index_rows(&raw, FIRST, SEAM, CAR_BYTES)?;
    let (new, new_bytes) = index_rows(&raw, NEW_FIRST, LAST, CAR_BYTES)?;
    ensure!(
        old_bytes == PREVIOUS_BYTES
            && new_bytes > 0
            && old_bytes.checked_add(new_bytes) == Some(bytes)
            && old.len() == 27600
            && old == inherited(inputs, &prior, &p["index"])?
            && old.last() == Some(&SEAM)
            && new.len() == 6400
            && new.first() == Some(&NEW_FIRST)
            && new.ends_with(&[LAST - 2, LAST - 1, LAST])
            && all == [old, new.clone()].concat(),
        "partition and inherited index coverage"
    );
    let f = inputs.json(&p["census"])?;
    ensure!(
        f["schema"] == "foundation-266-115174703-finalized-census-v1"
            && f["epoch"] == 266
            && f["commitment"] == "finalized"
            && f["first"] == NEW_FIRST
            && f["last"] == LAST
            && f["positions"] == 7123
            && f["produced"] == 6400
            && f["skipped"] == 723
            && f["payload_bytes_read"] == 0
            && f["publication_authorized"] == false
            && f["replay_admitted"] == false
            && f["source"] == "https://api.mainnet-beta.solana.com",
        "independent finalized census"
    );
    let pages = f["ranges"].as_array().context("finalized pages")?;
    ensure!(
        pages.len() == 28 && pages.len() == (NEW_FIRST..=LAST).step_by(256).count(),
        "page coverage"
    );
    let mut finalized = Vec::new();
    for (row, low) in pages.iter().zip((NEW_FIRST..=LAST).step_by(256)) {
        finalized.extend(census_page(inputs, row, low)?);
    }
    ensure!(finalized == new, "finalized/RPC versus index mismatch");
    let e = &cap["edges"];
    ensure!(
        f["edges"].as_object().is_some_and(|m| m.len() == 4)
            && e.as_object().is_some_and(|m| m.len() == 4),
        "four endpoint headers"
    );
    for (name, slot) in [
        ("first", NEW_FIRST),
        ("last", LAST),
        ("parent", LAST - 1),
        ("seam", SEAM),
    ] {
        let r = &f["edges"][name];
        header(
            r,
            &inputs.json(&r["request_ref"])?,
            &inputs.json(&r["response"])?,
            &e[name],
            name,
            slot,
        )?;
    }
    for (from, to) in [("seam", "first"), ("parent", "last")] {
        ensure!(
            e[from]["slot"] == e[to]["parentSlot"]
                && e[from]["blockhash"] == e[to]["previousBlockhash"]
                && number(&e[from], "blockHeight")?.checked_add(1)
                    == Some(number(&e[to], "blockHeight")?)
                && number(&e[from], "blockTime")? <= number(&e[to], "blockTime")?,
            "header ancestry"
        );
    }
    ensure!(
        e["seam"]["blockhash"] == p["seam"]["last_blockhash"]
            && e["seam"]["blockhash"] == prior["finalized_edges"][SEAM.to_string()]["blockhash"]
            && e["last"]["blockhash"] == p["target_blockhash"]
            && p["target_blockhash"] == "6Ntwmsk5qKkEeQs6Y5HkEmoksV7zFDGChrTmoeQGiBnc"
            && e["parent"]["parentSlot"] == LAST - 2
            && number(&e["last"], "blockHeight")?.checked_sub(number(&e["seam"], "blockHeight")?)
                == Some(6400)
            && number(&e["first"], "blockTime")? < number(&e["parent"], "blockTime")?,
        "last block and parent"
    );
    storage(inputs, p, &cap)?;
    Ok((new, new_bytes, bytes))
}

fn retained_chain(p: &Value, profile: &Value, prior: &Value) -> Result<()> {
    let chain = p["checkpoint_chain"].as_array().context("checkpoints")?;
    ensure!(
        chain.len() == 7
            && profile["checkpoint_chain"] == prior["checkpoint_chain"]
            && profile["checkpoint_chain"]
                .as_array()
                .is_some_and(|previous| previous[..] == chain[..6]),
        "retained six checkpoints"
    );
    for (i, item) in chain.iter().enumerate() {
        ensure!(
            item.as_object().is_some_and(|m| m.len() == 10)
                && CHECKPOINT_KEYS.iter().all(|k| !item[*k].is_null())
                && item["slot"] == STEPS[i]
                && item["slot_complete"] == true
                && item["next_write_version"] == CURSORS[i]
                && item["write_count"] == WRITES[i],
            "checkpoint {i} fields or cursor"
        );
    }
    ensure!(
        chain[0] == p["cold"] && chain[6] == p["seam"],
        "checkpoint endpoints"
    );
    for (i, key, previous) in [
        (1, "coldest_intermediate", "coldest_intermediate_checkpoint"),
        (2, "earlier_intermediate", "oldest_intermediate_checkpoint"),
        (3, "oldest_intermediate", "older_intermediate_checkpoint"),
        (4, "older_intermediate", "intermediate_checkpoint"),
        (5, "intermediate", "strict_overlap_reference"),
    ] {
        ensure!(
            chain[i] == p[key]
                && p[key] == profile[previous]
                && p[key] == prior["overlap"][if i == 5 { "checkpoint" } else { previous }],
            "checkpoint continuity {i}"
        );
    }
    Ok(())
}

fn witness(
    p: &Value,
    inputs: &mut Inputs,
    r: &Value,
    reg: &Value,
    t: &Value,
    launch: &Value,
) -> Result<()> {
    let captured = &p["captured_receipts"];
    for (expected, key) in [
        ("poh", "full_poh"),
        ("strict", "strict_overlap"),
        ("terminal", "terminal"),
        ("completion", "completion"),
        ("drain", "drain"),
        ("launch", "launch"),
    ] {
        ensure!(captured[expected] == r[key], "captured receipt {key}");
    }
    let runtime = Path::new(RUNTIME);
    let pid = receipt(
        inputs,
        &captured["pid1"],
        &runtime.join("exit/pid1-exit.json"),
    )?;
    let watcher = receipt(
        inputs,
        &captured["watcher"],
        &runtime.join("terminal-watcher.json"),
    )?;
    let ad = receipt(
        inputs,
        &captured["admission"],
        &Path::new(VERIFICATION).join("admission.json"),
    )?;
    let guard = &t["guard"];
    ensure!(
        pid["schema"] == "foundation-epoch266-115167580-retained-disk-pid1-exit-v1"
            && t["pid1_exit"] == captured["pid1"]
            && pid["properties"] == t["producer"]
            && pid["boot_id"] == t["boot_id"]
            && pid["producer_invocation"] == PRODUCER
            && pid["producer_pid"] == reg["main_pid"]
            && t["producer_pid"] == reg["main_pid"]
            && pid["launch"] == captured["registration"]
            && guard["InvocationID"] == "70c3a1b374824a03b296cb9a4b2bb856"
            && guard["Id"] == "horizon-266-115167580-retained-disk-protective-v1.service"
            && guard["Result"] == "exit-code"
            && guard["ActiveState"] == "failed"
            && guard["ExecMainStatus"] == "1"
            && guard["ControlPID"] == "0"
            && guard["Job"] == "",
        "original producer and drained guard"
    );
    let close = &ad["closure"];
    ensure!(
        ad["publication_authorized"] == false
            && ad["terminal"] == r["terminal"]
            && launch["admission"] == captured["admission"]
            && watcher["registration"] == p["registration"]
            && watcher["publication_authorized"] == false
            && watcher["private_verification_installed"] == ad["scope"]
            && close["watcher"] == captured["watcher"]
            && close["terminal"] == r["terminal"]
            && close["registration"] == p["registration"]
            && text(&close["pid1_success"], text(&watcher, "unit")?)?.starts_with("s="),
        "original admission"
    );
    let events = t["manager_events"]
        .as_array()
        .context("original terminal events")?;
    let success = events
        .iter()
        .filter(|v| v["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448")
        .collect::<Vec<_>>();
    ensure!(
        success.len() == 1
            && success[0]["INVOCATION_ID"] == PRODUCER
            && success[0]["UNIT"] == t["unit"]
            && success[0]["_BOOT_ID"] == t["boot_id"]
            && success[0]["_PID"] == "1"
            && success[0]["_UID"] == "0"
            && text(success[0], "__CURSOR")? == text(&close["pid1_success"], text(t, "unit")?)?,
        "original PID1 success"
    );
    Ok(())
}

fn bank_history(bank: &Value, cold: &Value) -> Result<()> {
    let old = &bank["result"]["reference"];
    ensure!(
        old["next_write_version"] == 188191376711u64
            && old["write_count"] == 1559
            && cold["next_write_version"] == 188195934302u64
            && cold["write_count"] == 0
            && bank["result"]["comparison"]["write_version_cursor_match"] == false
            && bank["result"]["comparison"]["differing_consensus_fields"] == json!([]),
        "raw cursor history"
    );
    for key in &CHECKPOINT_KEYS[..8] {
        ensure!(
            !cold[*key].is_null() && cold[*key] == old[*key],
            "cold/warm consensus field {key}"
        );
    }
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
    ensure!(custody == bindings, "original custody rows");
    for (r, c) in bindings.iter().zip(custody) {
        ensure!(
            c["path"] == r["path"]
                && c["sha256"] == r["sha256"]
                && hex(&c["sha256"], 64)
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
            && s.bytes().any(|b| b != b'0')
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
        t["schema"] == "foundation-epoch266-115167580-retained-disk-terminal-v1"
            && t["epoch"] == 266
            && t["unit"] == "horizon-qualify-266-115167580-retained-disk-v1.service"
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
            && t["recorded_positions"] == 33847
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
            && seam["accounts_hash"] == "GDpwM5cr8gLtKUbu2RL5ebccKv6772Pf97A2Zc1cohLs"
            && seam["last_blockhash"] == "DoYByMoXYK8KTxehATCHacbJZzCq5Pjv9k1rRkZzWibQ"
            && number(seam, "next_write_version")?
                > number(&p["intermediate"], "next_write_version")?
            && seam["write_count"].is_u64(),
        "real warm seam"
    );
    ensure!(
        full["schema"] == "foundation-epoch266-115167580-independent-private-poh-v1"
            && full["terminal"] == refs["terminal"]
            && full["producer_invocation"] == PRODUCER
            && full["verifier_invocation"] == VERIFIER
            && hex(&full["verifier_invocation"], 32)
            && full["verifier_invocation"] != "00000000000000000000000000000000"
            && launch["terminal"] == refs["terminal"]
            && t["launch"] == p["registration"]
            && full["launch"] == refs["launch"]
            && launch["owner"]["InvocationID"] == full["verifier_invocation"]
            && full["archive"] == output["archive"]
            && full["manifest"] == output["manifest"]
            && full["full_poh_verified"] == true
            && full["positions"] == 33847
            && full["blocks"] == 27600
            && full["skipped_slots"] == 6247
            && full["publication_authorized"] == false,
        "predecessor PoH"
    );
    ensure!(
        c["schema"] == "foundation-epoch266-115167580-independent-private-full-and-overlap-v1"
            && c["full_poh"] == refs["full_poh"]
            && c["strict_overlap"] == refs["strict_overlap"]
            && c["strict_overlap_verified"] == true
            && c["overlap_positions"] == 27990,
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
        strict["schema"] == "foundation-epoch266-115167580-strict-retained-overlap-v1"
            && strict["epoch"] == 266
            && strict["first_slot"] == FIRST
            && strict["last_slot"] == 115161723
            && strict["positions"] == 27990
            && strict["blocks"] == 22400
            && strict["skipped_slots"] == 5590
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
fn reconcile(r: &Value, z: &Value, full: &Value, d: &Value, t: &Value) -> Result<()> {
    ensure!(
        z["schema"] == "foundation-strict-collector-reconciliation-v1"
            && z["epoch"] == 266
            && z["boot"] == t["boot_id"]
            && hex(&z["boot"], 32)
            && z["worker_invocation"] == VERIFIER
            && z["collector_invocation"] == COLLECTOR
            && z["collector_invocation"] != PRODUCER
            && r["closure"]["sha256"] == RECONCILIATION_SHA
            && z["terminal"] == r["terminal"]
            && z["full_poh"] == r["full_poh"]
            && z["strict"] == r["strict_overlap"]
            && z["verification"] == r["drain"]
            && z["verified_positions"] == 33847
            && z["overlap"] == 27990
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
    ensure!(
        z["worker_success"]["UNIT"] == WORKER_UNIT
            && z["worker_state"]["Id"] == WORKER_UNIT
            && z["collector_end"]["UNIT"] == COLLECTOR_UNIT
            && z["collector_state"]["Id"] == COLLECTOR_UNIT
            && z["collector_start"]["_PID"] == "1"
            && z["collector_start"]["MESSAGE_ID"] == "39f53479d3a045ac8e11786248231fbf"
            && z["collector_start"]["UNIT"] == COLLECTOR_UNIT
            && z["collector_start"]["_BOOT_ID"] == z["boot"]
            && z["collector_record"]["_BOOT_ID"] == z["boot"]
            && z["collector_start"]["INVOCATION_ID"] == COLLECTOR
            && z["collector_record"]["_SYSTEMD_INVOCATION_ID"] == COLLECTOR,
        "collector start or echo provenance"
    );
    let mut last = 0u64;
    for key in [
        "worker_success",
        "collector_start",
        "collector_record",
        "collector_end",
    ] {
        let current = text(&z[key], "__MONOTONIC_TIMESTAMP")?.parse::<u64>()?;
        ensure!(current > last, "collector chronology");
        last = current;
    }
    for key in ["worker_state", "collector_state"] {
        let state = &z[key];
        ensure!(
            state["MainPID"] == "0"
                && state["ControlPID"] == "0"
                && state["ControlGroup"] == ""
                && state["Job"] == ""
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
            && profile["source_acceptance"] == p["prior_acceptance"]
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
    ensure!(
        m["blobs"]
            .as_array()
            .context("source blobs")?
            .iter()
            .any(|v| v["path"] == "jetstreamer-node/src/historical.rs"
                && v["sha256"] == p["worker_execution_route"]["parent_historical_source_sha256"]),
        "qualified private-copy implementation"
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
    ensure!(
        plan == Path::new(PLAN_PATH)
            && binding == Path::new(BINDING_PATH)
            && binding_sha == BINDING_SHA,
        "exact prospect and reconciled closure only"
    );
    let mut i = Inputs::default();
    let pref = json!({"path":plan,"sha256":PLAN_SHA});
    let p = i.json(&pref)?;
    let (new_slots, new_bytes, total_bytes) = bounded_source(&mut i, &p)?;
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
    retained_chain(&p, &profile, &prior)?;
    bank_history(&bank, &p["cold"])?;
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
        p["seam"]["slot"] == SEAM
            && p["seam"]["next_write_version"] == 188318781042u64
            && p["seam"]["write_count"] == 1611,
        "actual predecessor raw cursor"
    );
    ensure!(
        p["worker_execution_route"] == profile["worker_execution_route"]
            && p["worker_execution_route"]["method"] == "hash-copy-then-exec"
            && p["worker_execution_route"]["parent_revision"] == PARENT_REV
            && p["worker_execution_route"]["parent_source_manifest"]
                == provenance["source_manifest"]
            && p["worker_execution_route"]["parent_historical_source_sha256"]
                == "b703a57f4e7590065e8e7693290a747d73ee5b0ca52b420f7884e8d844eebaa6"
            && p["worker_execution_route"]["runtime_copy_mode"] == 0o550u64
            && p["worker_execution_route"]["source_mount_noexec"] == true
            && p["worker_execution_route"]["guarded_probe_required"] == true
            && p["worker_execution_route"]["probe_protocol_frames"] == 0,
        "qualified private worker execution route"
    );
    let held = held_inputs(&p, &profile)?;
    let bindref = json!({"path":binding,"sha256":binding_sha});
    let b = i.json(&bindref)?;
    ensure!(
        b["schema"] == "foundation-266-115174703-predecessor-closure-binding-v1"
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
    witness(&p, &mut i, r, &reg, &t, &launch)?;
    closure(&p, &prior, r, &t, &full, &strict, &c, &d, &launch)?;
    let reconciled = receipt(&mut i, &r["closure"], Path::new(RECONCILIATION))?;
    reconcile(r, &reconciled, &full, &d, &t)?;

    ensure!(
        b["actual_predecessor_checkpoint"] == t["private_output"]["terminal_checkpoint"]
            && b["actual_predecessor_checkpoint"] == p["seam"]
            && b["producer_invocation"] == PRODUCER
            && b["all_ten_checkpoint_fields_required"] == true
            && b["strict_overlap_required_positions"] == 33847
            && b["raw_write_start"] == CURSORS[0]
            && b["raw_write_end_exclusive"] == CURSORS[6]
            && b["output_custody_rechecked"] == false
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
    let capture = i.json(&p["prospect"])?;
    let mut headers = BTreeMap::new();
    for label in ["seam", "first", "parent", "last"] {
        let h = &capture["edges"][label];
        headers.insert(number(h, "slot")?.to_string(), h);
    }
    let seam = &t["private_output"]["terminal_checkpoint"];
    let prior_refs = json!({
        "terminal":r["terminal"], "completion":r["completion"], "full_poh":r["full_poh"],
        "strict_overlap":r["strict_overlap"], "drain":r["drain"],
        "archive":full["archive"], "manifest":full["manifest"], "guard_exit_record":t["guard"],
    });
    let result = json!({
        "schema":"foundation-266-115174703-retained-source-candidate-v1", "epoch":266,
        "bootstrap_slot":BOOT, "first_slot":FIRST, "recorded_first_slot":FIRST,
        "last_slot":LAST, "new_segment_first_slot":NEW_FIRST,
        "positions":40970, "blocks":34000, "skips":6970, "indexed_bytes":total_bytes,
        "overlap":{
            "first":FIRST, "last":SEAM, "positions":33847, "blocks":27600, "skips":6247,
            "indexed_bytes":PREVIOUS_BYTES, "strict_comparison_required":true,
            "comparison_scope":"all 33847 overlap positions and every archive record field",
            "all_ten_checkpoint_fields_required":true, "checkpoint":seam,
            "intermediate_checkpoint":p["intermediate"], "older_intermediate_checkpoint":p["older_intermediate"], "oldest_intermediate_checkpoint":p["oldest_intermediate"], "earlier_intermediate_checkpoint":p["earlier_intermediate"], "coldest_intermediate_checkpoint":p["coldest_intermediate"]
        },
        "new_segment":{"first":NEW_FIRST,"last":LAST,"positions":7123,"blocks":6400,"skips":723,"indexed_bytes":new_bytes},
        "cursor_policy":{
            "normalize":false, "cold":p["cold"], "seam":seam, "intermediate":p["intermediate"],
            "older_intermediate":p["older_intermediate"], "oldest_intermediate":p["oldest_intermediate"], "earlier_intermediate":p["earlier_intermediate"], "coldest_intermediate":p["coldest_intermediate"], "historical_warm_reference":bank["result"]["reference"],
            "historical_delta_may_be_applied":false
        },
        "source_inputs":pref, "original_capture":p["prospect"], "gcs":p["gcs"], "closure_binding":bindref, "checkpoint_chain":p["checkpoint_chain"], "worker_execution_route":p["worker_execution_route"], "metadata_refs":i.refs, "raw_index":p["index"],
        "finalized_new_slots":new_slots, "finalized_edges":headers, "checkpoint_names":p["checkpoint_names"],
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
        "usage: epoch266_115174703_retained_source PLAN REAL_CLOSURE SHA256 NEW_OUTPUT"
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
            &json!({"positions":33847,"blocks":27600,"skips":6247,"indexed_bytes":PREVIOUS_BYTES}),
            33847,
            27600,
            6247,
            PREVIOUS_BYTES,
        )?;
        assert_eq!(SEAM - FIRST + 1, 33847);
        assert_eq!(LAST - FIRST + 1, 40970);
        assert_eq!(LAST - NEW_FIRST + 1, 7123);
        Ok(())
    }
    #[test]
    fn altered_counts_rejected() {
        for key in ["positions", "blocks", "skips", "indexed_bytes"] {
            let mut v = json!({"positions":33847,"blocks":27600,"skips":6247,"indexed_bytes":PREVIOUS_BYTES});
            v[key] = json!(0);
            assert!(counts(&v, 33847, 27600, 6247, PREVIOUS_BYTES).is_err());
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
            for s in [
                String::new(),
                "G".repeat(n),
                "0".repeat(n),
                "a".repeat(n - 1),
            ] {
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
        assert!(reconcile(&v, &v, &v, &v, &v).is_err());
        assert!(closure(&v, &v, &v, &v, &v, &v, &v, &v, &v).is_err());
        assert!(same_identity(&json!({"device":1}), &json!({"device":1})).is_err());
    }
    #[test]
    fn require_adjacent_authenticated_generation() {
        let filename = "snapshot-115174703-test.tar.zst";
        let name = format!("114910768/hourly/{filename}");
        let url = format!("gs://mainnet-beta-ledger-us-ny5/{name}#7");
        let m = json!({"name":name,"bucket":"mainnet-beta-ledger-us-ny5","generation":"7","size":"12","etag":"test","md5Hash":"md5","crc32c":"crc"});
        let row = json!({"url":url,"metadata":m});
        let expected = json!({"name":name,"bucket":"mainnet-beta-ledger-us-ny5","generation":"7","size":12,"etag":"test","md5":"md5","crc32c":"crc"});
        let good = json!({"authenticated":true,"metadata_only":true,"expected":expected,"observed":expected,"url":url});
        assert!(storage_row(&row, &good, filename).is_ok());
        for key in [
            "generation",
            "size",
            "name",
            "bucket",
            "md5",
            "crc32c",
            "etag",
        ] {
            let mut bad = good.clone();
            bad["observed"][key] = Value::Null;
            assert!(storage_row(&row, &bad, filename).is_err());
        }
        for key in ["authenticated", "metadata_only", "url"] {
            let mut bad = good.clone();
            bad[key] = json!(false);
            assert!(storage_row(&row, &bad, filename).is_err());
        }
    }

    #[test]
    fn reject_relabelled_edge_or_different_header() {
        let q = json!({"method":"getBlock","id":format!("foundation266-next-block-last-{LAST}"),"jsonrpc":"2.0","params":[LAST,{"commitment":"finalized","maxSupportedTransactionVersion":0,"rewards":false,"transactionDetails":"none"}]});
        let e = json!({"slot":LAST,"blockTime":44,"blockHeight":33,"parentSlot":LAST-1,"previousBlockhash":"p","blockhash":"f"});
        let row = json!({"slot":LAST,"request":q});
        let mut result = e.clone();
        result.as_object_mut().unwrap().remove("slot");
        let r = json!({"jsonrpc":"2.0","result":result,"id":q["id"]});
        assert!(header(&row, &q, &r, &e, "last", LAST).is_ok());
        assert!(header(&row, &q, &r, &e, "seam", LAST).is_err());
        for k in [
            "blockTime",
            "blockHeight",
            "parentSlot",
            "previousBlockhash",
            "blockhash",
        ] {
            let mut bad = r.clone();
            bad["result"][k] = Value::Null;
            assert!(header(&row, &q, &bad, &e, "last", LAST).is_err());
        }
    }

    #[test]
    fn reject_historical_cursor_substitution() {
        let mut cold = json!({"slot":BOOT,"write_count":0,"next_write_version":CURSORS[0]});
        for key in &CHECKPOINT_KEYS[1..8] {
            cold[*key] = json!(1);
        }
        let mut warm = cold.clone();
        warm["next_write_version"] = json!(188191376711u64);
        warm["write_count"] = json!(1559);
        let bank = json!({"result":{"reference":warm,"comparison":{"differing_consensus_fields":[],"write_version_cursor_match":false}}});
        assert!(bank_history(&bank, &cold).is_ok());
        assert!(bank_history(&bank, &warm).is_err());
        for key in CHECKPOINT_KEYS {
            let mut bad = cold.clone();
            bad[key] = Value::Null;
            assert!(bank_history(&bank, &bad).is_err());
        }
    }

    #[test]
    fn reject_dropped_or_replaced_checkpoint() {
        let mut rows = Vec::new();
        for i in 0..7 {
            let mut v = json!({"slot":STEPS[i],"next_write_version":CURSORS[i],"write_count":WRITES[i],"slot_complete":true});
            for key in &CHECKPOINT_KEYS[1..7] {
                v[*key] = json!(1);
            }
            rows.push(v);
        }
        let p = json!({"checkpoint_chain":rows,"cold":rows[0],"coldest_intermediate":rows[1],"earlier_intermediate":rows[2],"oldest_intermediate":rows[3],"older_intermediate":rows[4],"intermediate":rows[5],"seam":rows[6]});
        let pr = json!({"checkpoint_chain":&rows[..6],"coldest_intermediate_checkpoint":rows[1],"oldest_intermediate_checkpoint":rows[2],"older_intermediate_checkpoint":rows[3],"intermediate_checkpoint":rows[4],"strict_overlap_reference":rows[5]});
        let previous = json!({"checkpoint_chain":&rows[..6],"overlap":{"coldest_intermediate_checkpoint":rows[1],"oldest_intermediate_checkpoint":rows[2],"older_intermediate_checkpoint":rows[3],"intermediate_checkpoint":rows[4],"checkpoint":rows[5]}});
        assert!(retained_chain(&p, &pr, &previous).is_ok());
        for index in 0usize..7 {
            for key in CHECKPOINT_KEYS {
                let mut bad = p.clone();
                bad["checkpoint_chain"][index][key] = Value::Null;
                assert!(retained_chain(&bad, &pr, &previous).is_err());
            }
        }
    }
    #[test]
    fn reject_each_closed_file_identity_change() {
        let a = json!({"device":100,"inode":111,"bytes":20,"mtime_ns":33,"ctime_ns":42});
        assert!(same_identity(&a, &a).is_ok());
        for key in ["device", "inode", "bytes", "mtime_ns", "ctime_ns"] {
            let mut changed = a.clone();
            changed[key] = json!(1);
            assert!(same_identity(&a, &changed).is_err());
            changed[key] = Value::Null;
            assert!(same_identity(&a, &changed).is_err());
        }
    }
    #[test]
    fn reject_reordered_or_undrained_collector() {
        let r = json!({"terminal":1,"full_poh":2,"strict_overlap":3,"drain":{"path":"test"},"closure":{"sha256":RECONCILIATION_SHA}});
        let boot = "1".repeat(32);
        let event = |unit: &str, iid: &str, mark: &str| json!({"_PID":"1","INVOCATION_ID":iid,"UNIT":unit,"_BOOT_ID":boot,"__MONOTONIC_TIMESTAMP":mark,"MESSAGE_ID":"7ad2d189f7e94e70a38c781354912448"});
        let state = |unit: &str| json!({"Id":unit,"Job":"","ControlPID":"0","MainPID":"0","ControlGroup":"","Result":"success","ExecMainStatus":"0","ActiveState":"inactive"});
        let mut z = json!({"schema":"foundation-strict-collector-reconciliation-v1","epoch":266,"boot":boot,
            "worker_invocation":VERIFIER,"collector_invocation":COLLECTOR,"terminal":1,"full_poh":2,"strict":3,
            "verification":r["drain"],"verified_positions":33847,"overlap":27990,"publication_authorized":false,
            "worker_state":state(WORKER_UNIT),"collector_state":state(COLLECTOR_UNIT),
            "worker_success":event(WORKER_UNIT,VERIFIER,"10"),"collector_start":event(COLLECTOR_UNIT,COLLECTOR,"20"),
            "collector_record":{"_BOOT_ID":boot,"_SYSTEMD_INVOCATION_ID":COLLECTOR,"MESSAGE":r["drain"].to_string(),"__MONOTONIC_TIMESTAMP":"30"},
            "collector_end":event(COLLECTOR_UNIT,COLLECTOR,"40")});
        z["worker_success"]["__CURSOR"] = json!("s=cursor");
        z["collector_start"]["MESSAGE_ID"] = json!("39f53479d3a045ac8e11786248231fbf");
        let check = |v: &Value| {
            reconcile(
                &r,
                v,
                &json!({"verifier_invocation":VERIFIER}),
                &json!({"pid1_success_cursor":"s=cursor"}),
                &json!({"boot_id":boot}),
            )
        };
        assert!(check(&z).is_ok());
        for (section, key, bad) in [
            ("collector_start", "__MONOTONIC_TIMESTAMP", "10"),
            ("collector_record", "__MONOTONIC_TIMESTAMP", "41"),
            ("collector_record", "MESSAGE", "{}"),
            ("collector_record", "_SYSTEMD_INVOCATION_ID", VERIFIER),
            ("collector_end", "UNIT", WORKER_UNIT),
            ("collector_end", "_PID", "3"),
            ("worker_success", "__CURSOR", "s=other"),
            ("worker_state", "Job", "pending"),
            ("worker_state", "ControlGroup", "/foreign"),
            ("collector_state", "MainPID", "42"),
            ("collector_state", "Result", "failed"),
        ] {
            let mut changed = z.clone();
            changed[section][key] = json!(bad);
            assert!(check(&changed).is_err(), "{section} {key}");
        }
    }
    #[test]
    #[ignore = "root-admitted exact metadata qualification only"]
    fn actual_source_metadata() -> Result<()> {
        let mut i = Inputs::default();
        let p = i.json(&json!({"path":PLAN_PATH,"sha256":PLAN_SHA}))?;
        bounded_source(&mut i, &p)?;
        let profile = i.json(&p["profile"])?;
        let prior = i.json(&p["prior_prospect"])?;
        retained_chain(&p, &profile, &prior)?;
        bank_history(&i.json(&p["bank"])?, &p["cold"])?;
        held_inputs(&p, &profile)?;
        provenance(&mut i, &p, &profile)?;
        let b = i.json(&json!({"path":BINDING_PATH,"sha256":BINDING_SHA}))?;
        let r = &b["receipts"];
        let t = i.json(&r["terminal"])?;
        let reg = i.json(&p["registration"])?;
        let full = i.json(&r["full_poh"])?;
        let strict = i.json(&r["strict_overlap"])?;
        let combined = i.json(&r["completion"])?;
        let launch = i.json(&r["launch"])?;
        let drain = i.json(&r["drain"])?;
        let proof = i.json(&r["closure"])?;
        witness(&p, &mut i, r, &reg, &t, &launch)?;
        closure(
            &p, &prior, r, &t, &full, &strict, &combined, &drain, &launch,
        )?;
        reconcile(r, &proof, &full, &drain, &t)?;
        for key in CHECKPOINT_KEYS {
            let mut bad = t.clone();
            bad["private_output"]["terminal_checkpoint"][key] = Value::Null;
            assert!(
                closure(
                    &p, &prior, r, &bad, &full, &strict, &combined, &drain, &launch
                )
                .is_err()
            );
        }
        for key in [
            "raw_write_start",
            "raw_write_end_exclusive",
            "normalized_sha256",
            "predecessor_archive",
            "successor_archive",
        ] {
            let mut bad = strict.clone();
            bad[key] = Value::Null;
            assert!(closure(&p, &prior, r, &t, &full, &bad, &combined, &drain, &launch).is_err());
        }
        i.recheck()
    }
}
