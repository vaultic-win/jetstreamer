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
const SEAM: u64 = 114_149_276;
const NEW_FIRST: u64 = SEAM + 1;
const LAST: u64 = 114_156_709;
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
                offset > 0 && offset.checked_add(len).is_some_and(|end| end <= car_bytes),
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
const PLAN_SHA: &str = "f9144619d8fe5791e8692aceaec3ad80ed992cef95726741e5620517cdc04cfa";
const PRODUCER: &str = "b89da0d1590444719e8a5f9fd574f6a4";
const RUNTIME: &str = "/var/lib/jetstreamer/horizon264-114149276-retained-disk-v3";
const VERIFICATION: &str =
    "/var/lib/jetstreamer/horizon264-114149276-retained-private-verification-v3";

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
        p["schema"] == "foundation-264-114156709-retained-prospect-v1"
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
    counts(&p["full"], 28173, 26800, 1373, 30_951_839_983)?;
    counts(&p["overlap"], 20740, 19700, 1040, 22_880_728_035)?;
    counts(&p["new"], 7433, 7100, 333, 8_071_111_948)?;
    let prior = inputs.json(&p["prior_prospect"])?;
    ensure!(
        p["prior_prospect"]["sha256"]
            == "41a5d74d254f222a7b81620ba9117e01ca7c97e7975dd8dec921e6becc2c0994"
            && prior["schema"] == "foundation-264-114149276-retained-source-candidate-v1"
            && prior["epoch"] == 264
            && prior["first_slot"] == FIRST
            && prior["last_slot"] == SEAM
            && prior["full"] == p["overlap"],
        "sealed predecessor scope and extent"
    );
    let source_inputs = inputs.json(&prior["source_inputs"])?;
    ensure!(
        prior["source_inputs"]["sha256"]
            == "848948413181f86b415a7c0b9a35041cc2d363bfecd9a684f4daa4254891da35"
            && source_inputs["index"] == p["index"]
            && source_inputs["listing"] == p["listing"],
        "prior raw index and listing"
    );
    let raw = inputs.bytes(&p["index"])?;
    let (all, bytes) = index_rows(&raw, FIRST, LAST, CAR_BYTES)?;
    let (old, old_bytes) = index_rows(&raw, FIRST, SEAM, CAR_BYTES)?;
    let (new, new_bytes) = index_rows(&raw, NEW_FIRST, LAST, CAR_BYTES)?;
    let older_source = inputs.json(&source_inputs["prior_prospect"])?;
    let former_pages = inputs.json(&source_inputs["census"])?;
    let mut inherited = slots(&older_source["finalized_slots"])?;
    ensure!(
        inherited.len() == 12600
            && inherited.last() == Some(&114_141_852)
            && former_pages["raw_index"] == p["index"]
            && former_pages["first_slot"] == 114_141_853
            && former_pages["last_slot"] == SEAM
            && former_pages["predecessor_source"] == source_inputs["prior_prospect"],
        "inherited finalized history"
    );
    let former = former_pages["pages"]
        .as_array()
        .context("former finalized pages")?;
    ensure!(former.len() == 29, "former page count");
    for (row, lo) in former.iter().zip((114_141_853..=SEAM).step_by(256)) {
        inherited.extend(page(
            row,
            &inputs.json(&row["request"])?,
            &inputs.json(&row["response"])?,
            lo,
            (lo + 255).min(SEAM),
        )?);
    }
    ensure!(
        bytes == 30_951_839_983
            && old_bytes == 22_880_728_035
            && new_bytes == 8_071_111_948
            && old.len() == 19700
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
            && census["skips"] == 333
            && census["indexed_bytes"] == new_bytes
            && census["raw_index"] == p["index"]
            && census["predecessor_source"] == p["prior_prospect"],
        "census scope"
    );
    let pages = census["pages"].as_array().context("pages")?;
    ensure!(pages.len() == 30, "page count");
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
                == "GcpAUFdRDDrsSrtuAR3iAvReQv9yD9fswMzHrBD8aUNp"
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
    let prior_names = String::from_utf8(inputs.bytes(&prior["checkpoint_names"])?)?;
    let new_name = text(p, "target")?
        .rsplit('/')
        .next()
        .context("endpoint name")?;
    ensure!(
        prior_names.lines().count() == 4
            && prior_names.ends_with('\n')
            && new_name
                == "snapshot-114156709-9HjkCAtLR4K8Qt6fdsuPCeHvusa1nfBm9vMb6HNVa35B.tar.zst"
            && names == format!("{prior_names}{new_name}\n"),
        "five exact checkpoint names"
    );
    let metadata = inputs.json(&p["target_metadata"])?;
    let raw = &metadata["object"];
    let cached = &raw["metadata"];
    ensure!(
        metadata["authenticated_this_turn"] == false
            && metadata["source"]["sha256"]
                == "53598bcbb0685e3c660c107816f5822370b41bbef52c7459c033acdd6c514b36"
            && p["target_metadata"]["sha256"]
                == "836a97979ff86cf58c3c33e567c5fd4b49c1e81d3b7db9579aa53817846c3a83"
            && raw["url"] == format!("{}#1641253010123779", text(p, "target")?)
            && cached["generation"] == "1641253010123779"
            && cached["size"] == "15671678522"
            && cached["crc32c"] == "qDzUYA=="
            && cached["md5Hash"] == "T6A+FBvVVJQDMMLIfER/Mw=="
            && p["target_generation"] == 1641253010123779u64
            && p["target_size"] == 15671678522u64,
        "cached generation-bound checkpoint metadata"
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
        t["schema"] == "foundation-epoch264-114149276-retained-disk-terminal-v3"
            && t["epoch"] == 264
            && t["unit"] == "horizon-qualify-264-114149276-retained-disk-v3.service"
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
            && t["producer"]["Id"] == "horizon-qualify-264-114149276-retained-disk-v3.service"
            && t["producer"]["ControlGroup"] == ""
            && t["guard"]["ControlGroup"] == ""
            && t["first_recorded_slot"] == FIRST
            && t["bootstrap_slot"] == BOOT
            && t["last_slot"] == SEAM
            && t["recorded_positions"] == 20740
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
        seam.as_object().context("checkpoint object")?.len() == CHECKPOINT_KEYS.len(),
        "exact ten checkpoint fields"
    );
    for k in CHECKPOINT_KEYS {
        ensure!(!seam[k].is_null(), "seam field {k}");
    }
    for k in [
        "slot",
        "capitalization",
        "transaction_count",
        "tick_height",
        "next_write_version",
        "write_count",
    ] {
        number(seam, k)?;
    }
    for k in ["bank_hash", "accounts_hash", "last_blockhash"] {
        ensure!(!text(seam, k)?.is_empty(), "empty checkpoint hash");
    }
    ensure!(
        seam["slot"] == SEAM
            && seam["slot_complete"] == true
            && seam["accounts_hash"] == "3YMXU9ESaBYJUNSfbNv22h4dycNrFi3uV1uELpBs13bD"
            && seam["last_blockhash"] == "E9xUvXjrDE78Xuf55fXHoAVqKkbwSfCcTMXddKtd9A2Q"
            && number(seam, "next_write_version")?
                > number(&p["intermediate"], "next_write_version")?
            && seam["write_count"].is_u64(),
        "real warm seam"
    );
    ensure!(
        full["schema"] == "foundation-epoch264-114149276-independent-private-poh-v1"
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
            && full["positions"] == 20740
            && full["blocks"] == 19700
            && full["skipped_slots"] == 1040
            && full["publication_authorized"] == false,
        "predecessor PoH"
    );
    ensure!(
        c["schema"] == "foundation-epoch264-114149276-independent-private-full-and-overlap-v1"
            && c["full_poh"] == refs["full_poh"]
            && c["strict_overlap"] == refs["strict_overlap"]
            && c["strict_overlap_verified"] == true
            && c["overlap_positions"] == 13316,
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
        strict["schema"] == "foundation-epoch264-114149276-strict-retained-overlap-v1"
            && strict["epoch"] == 264
            && strict["first_slot"] == FIRST
            && strict["last_slot"] == 114141852
            && strict["positions"] == 13316
            && strict["blocks"] == 12600
            && strict["skipped_slots"] == 716
            && strict["predecessor"] == older["terminal"]
            && strict["predecessor_full_poh"] == older["completion"]
            && strict["predecessor_verified_drain"] == older["drain"]
            && strict["predecessor_archive"] == prev["verified_archive"]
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

const HISTORY: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-next-114156709/retained-source-dec12-v1/source-prospect.json";
const PROFILE_SHA: &str = "c98249c84aa6236bf4b110cc06f5cb0f5a91fece1c5ca899480301204b3df7d8";
const REGISTRATION_SHA: &str = "e2a709a7062c64fa7692075fdb5cf7a93d2d8621601b357ee10c11874e93c75e";
const FRESH: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-next-114156709-fresh-metadata-v1026.json";
const FRESH_SHA: &str = "64114d710ed18510ef25fd07035db98f39be45d67d8dc160c293a9ba838a5a13";
const OLD_ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v1";
const LIVE_ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v3";
const UNIT: &str = "horizon-qualify-264-114149276-retained-disk-v3.service";
const GUARD: &str = "horizon-264-114149276-retained-disk-protective-v3.service";
const TIMER: &str = "horizon-264-114149276-retained-disk-protective-v3.timer";
const WATCHER: &str = "epoch264-114149276-retained-disk-terminal-v3.service";
const VERIFY_UNIT: &str = "qa-foundation-264-114149276-retained-private-verification-v3.service";

fn reference(path: impl AsRef<Path>, digest: &str) -> Value {
    json!({"path":path.as_ref(),"sha256":digest})
}
fn fresh_metadata(v: &Value) -> Result<()> {
    let name =
        "114047032/hourly/snapshot-114156709-9HjkCAtLR4K8Qt6fdsuPCeHvusa1nfBm9vMb6HNVa35B.tar.zst";
    ensure!(
        v["kind"] == "storage#object"
            && v["bucket"] == "mainnet-beta-ledger-us-ny5"
            && v["name"] == name
            && v["generation"] == "1641253010123779"
            && v["size"] == "15671678522"
            && v["crc32c"] == "qDzUYA=="
            && v["md5Hash"] == "T6A+FBvVVJQDMMLIfER/Mw=="
            && v["etag"] == "CIPYnvXflvUCEAE="
            && v["id"] == format!("mainnet-beta-ledger-us-ny5/{name}/1641253010123779"),
        "fresh endpoint identity"
    );
    Ok(())
}

// The prior packet remains historical. Only its metadata destination root changes;
// payload identity, bytes, hash, custody and the exact stock executables do not.
fn transition(
    historical: &Value,
    profile: &Value,
    registration: &Value,
    fresh: &Value,
) -> Result<Value> {
    fresh_metadata(fresh)?;
    ensure!(
        historical["expected_producer"] == "51bc42829c2a405aaee31939f6417dc9"
            && historical["profile"]["sha256"]
                == "fb287351cd7d5f401b826590ec6aec716c0db286384ef7451cd99eb0cf1a8bfc"
            && historical["registration"]["sha256"]
                == "df08b2995dca2d41070f1faa90e7b1128806703fecfeb6ffd6e91c800c6af765",
        "historical failed generation"
    );
    let pref = reference(Path::new(RUNTIME).join("profile.json"), PROFILE_SHA);
    let regref = reference(
        Path::new(RUNTIME).join("cadence-registration.json"),
        REGISTRATION_SHA,
    );
    ensure!(
        registration["invocation_id"] == PRODUCER
            && registration["unit"] == UNIT
            && registration["profile"] == pref
            && registration["target_slot"] == SEAM
            && registration["bootstrap_slot"] == BOOT
            && registration["first_replay_slot"] == FIRST
            && registration["run_root"] == LIVE_ROOT
            && registration["main_pid"] == 252497
            && registration["kind"] == "epoch264-private-114149276-retained-startup3-disk-window"
            && registration["canonical_epoch_publication_authorized"] == false,
        "actual V3 predecessor registration"
    );
    ensure!(
        profile["epoch"] == 264
            && profile["unit"] == UNIT
            && profile["run_root"] == LIVE_ROOT
            && profile["last_slot"] == SEAM
            && profile["bootstrap_slot"] == BOOT
            && profile["prepared_source"] == historical["prior_prospect"]
            && profile["bootstrap_custody"] == historical["custody"]
            && registration["bootstrap_custody"] == historical["custody"]
            && profile["bootstrap_bank_witness"] == historical["bank"]
            && profile["node"] == historical["node"]
            && profile["worker"] == historical["worker"]
            && profile["expected_cold_bootstrap"] == historical["cold"]
            && profile["required_warm_seam"] == historical["intermediate"]
            && profile["publication_authorized"] == false,
        "actual V3 profile binding"
    );
    let mut expected = historical["input_bindings"].clone();
    let bindings = expected
        .as_array_mut()
        .context("historical input bindings")?;
    ensure!(bindings.len() == 7, "seven held inputs");
    for row in bindings {
        let suffix = text(row, "destination")?
            .strip_prefix(OLD_ROOT)
            .context("historical destination")?;
        ensure!(suffix.starts_with('/'), "destination boundary");
        row["destination"] = json!(format!("{LIVE_ROOT}{suffix}"));
    }
    ensure!(
        profile["readonly_bindings"] == expected,
        "held identity drift beyond exact destination relocation"
    );
    let mut p = historical.clone();
    p["schema"] = json!("foundation-264-114156709-retained-v3-prospect-v1");
    p["historical_prospect"] = reference(HISTORY, PLAN_SHA);
    p["profile"] = pref;
    p["registration"] = regref;
    p["input_bindings"] = expected;
    p["expected_producer"] = json!(PRODUCER);
    p["fresh_target_metadata"] = reference(FRESH, FRESH_SHA);
    p["fresh_gcs_metadata"] = json!(true);
    p["current_gcs_metadata_gate"] =
        json!("parent-authenticated exact metadata; endpoint payload not requested");
    // A registration is deliberately insufficient to fill any closure gate.
    p["predecessor_full_poh_verified"] = json!(false);
    p["predecessor_strict_overlap_verified"] = json!(false);
    p["predecessor_pid1_and_physical_closure_verified"] = json!(false);
    Ok(p)
}

fn static_packet(i: &mut Inputs) -> Result<(Value, Value)> {
    let old = i.json(&reference(HISTORY, PLAN_SHA))?;
    bounded_source(i, &old)?;
    let profile = i.json(&reference(
        Path::new(RUNTIME).join("profile.json"),
        PROFILE_SHA,
    ))?;
    let reg = i.json(&reference(
        Path::new(RUNTIME).join("cadence-registration.json"),
        REGISTRATION_SHA,
    ))?;
    let fresh = i.json(&reference(FRESH, FRESH_SHA))?;
    let p = transition(&old, &profile, &reg, &fresh)?;
    let prior = i.json(&p["prior_prospect"])?;
    let bank = i.json(&p["bank"])?;
    let cust = i.json(&p["custody"])?;
    ensure!(
        bank["result"]["comparison"]["consensus_match"] == true
            && bank["result"]["replay_entries_processed"] == 0
            && bank["producer_drained"] == true
            && bank["guard_drained"] == true
            && bank["result"]["checkpoint"] == p["cold"]
            && p["cold"]["next_write_version"] == 182944945730u64
            && p["cold"]["write_count"] == 0,
        "retained cold Bank"
    );
    ensure!(
        prior["intermediate"] == p["older_intermediate"]
            && prior["seam"] == p["intermediate"]
            && p["intermediate"]["next_write_version"] == 183010474163u64
            && p["intermediate"]["write_count"] == 1576
            && prior["node"] == p["node"]
            && prior["worker"] == p["worker"],
        "prior checkpoint/image provenance"
    );
    let bootstrap = profile["readonly_bindings"]
        .as_array()
        .context("bindings")?
        .iter()
        .find(|row| row["kind"] == "bootstrap")
        .context("bootstrap binding")?;
    ensure!(
        cust["slot"] == BOOT
            && cust["single_copy"] == true
            && cust["readback_drained"] == true
            && cust["producer_drained"] == true
            && cust["path"] == bootstrap["path"]
            && cust["sha256"] == bootstrap["sha256"],
        "retained bootstrap receipt"
    );
    // No payload stats or scans in preparation; current custody is rechecked by close/admission.
    let result = json!({"schema":"foundation-264-114156709-retained-v3-static-source-v1",
        "epoch":264,"prospect":p,"metadata_refs":i.refs,
        "original_entry_source_verified":true,"fresh_endpoint_metadata_verified":true,
        "held_payload_identity_rechecked":false,"predecessor_full_poh_verified":false,
        "predecessor_strict_overlap_verified":false,"predecessor_pid1_and_physical_closure_verified":false,
        "successor_replay_admitted":false,"publication_authorized":false});
    Ok((result, profile))
}

fn closed_unit(v: &Value, unit: &str, iid: &str) -> Result<()> {
    ensure!(
        v["Id"] == unit
            && v["InvocationID"] == iid
            && v["ActiveState"] == "inactive"
            && v["MainPID"] == "0"
            && v["ControlPID"] == "0"
            && v["ControlGroup"] == ""
            && v["Job"] == ""
            && v["Result"] == "success"
            && v["ExecMainStatus"] == "0",
        "exact successful drained unit"
    );
    Ok(())
}
fn numeric_string(v: &Value, k: &str) -> Result<u64> {
    text(v, k)?
        .parse::<u64>()
        .with_context(|| format!("noninteger property {k}"))
}
fn guard_policy(t: &Value, late: Option<&Value>) -> Result<()> {
    let g = &t["guard"];
    let timer = &t["timer"];
    ensure!(
        timer["Id"] == TIMER
            && timer["ActiveState"] == "inactive"
            && timer["Job"] == ""
            && timer["InvocationID"] == "",
        "guard timer not drained"
    );
    ensure!(
        g["Id"] == GUARD
            && g["MainPID"] == "0"
            && g["ControlPID"] == "0"
            && g["ControlGroup"] == ""
            && g["Job"] == "",
        "guard not drained"
    );
    if g["ActiveState"] == "inactive" {
        ensure!(
            g["Result"] == "success" && g["ExecMainStatus"] == "0" && late.is_none(),
            "ordinary guard closure"
        );
    } else {
        let e = late.context("late guard requires exact invocation-bound event")?;
        ensure!(
            g["ActiveState"] == "failed"
                && g["Result"] == "exit-code"
                && g["ExecMainStatus"] == "1"
                && e["MESSAGE"] == "guarded producer disappeared without a stop intent"
                && e["_SYSTEMD_UNIT"] == GUARD
                && e["_SYSTEMD_INVOCATION_ID"] == g["InvocationID"]
                && e["_BOOT_ID"] == t["boot_id"]
                && text(e, "__CURSOR")?.starts_with("s="),
            "unsupported guard failure"
        );
        let exited = numeric_string(&t["producer"], "ExecMainExitTimestampMonotonic")?;
        let started = numeric_string(g, "ExecMainStartTimestampMonotonic")?;
        let event = numeric_string(e, "__MONOTONIC_TIMESTAMP")?;
        let stopped = numeric_string(g, "ExecMainExitTimestampMonotonic")?;
        ensure!(
            exited > 0 && exited < started && started <= event && event <= stopped,
            "guard failure was not strictly after successful producer exit"
        );
    }
    Ok(())
}

// Parent exports these small physical observations only after real drain. They are
// not inferred from startup or from a completed archive and do not replace full/strict receipts.
fn physical_policy(
    p: &Value,
    refs: &Value,
    t: &Value,
    d: &Value,
    launch: &Value,
    admission: &Value,
    exit: &Value,
    watcher: &Value,
    physical: &Value,
    late: Option<&Value>,
) -> Result<()> {
    ensure!(
        physical["schema"] == "foundation-264-114149276-v3-physical-closure-v1"
            && physical["terminal"] == refs["terminal"]
            && physical["verification_drain"] == refs["drain"]
            && physical["boot_id"] == t["boot_id"]
            && hex(&t["boot_id"], 32)
            && physical["producer_invocation"] == PRODUCER
            && physical["verifier_invocation"] == d["verifier_invocation"]
            && physical["publication_authorized"] == false,
        "physical closure scope"
    );
    closed_unit(&physical["producer"], UNIT, PRODUCER)?;
    closed_unit(
        &physical["watcher"],
        WATCHER,
        text(&watcher["watcher"], "InvocationID")?,
    )?;
    closed_unit(
        &physical["verifier"],
        VERIFY_UNIT,
        text(d, "verifier_invocation")?,
    )?;
    ensure!(
        physical["producer"] == t["producer"]
            && physical["guard"] == t["guard"]
            && physical["timer"] == t["timer"]
            && physical["producer_pid"] == 252497
            && physical["producer_pid_alive"] == false
            && physical["run_root"] == LIVE_ROOT
            && physical["remaining_cgroup_members"] == json!([])
            && physical["remaining_mounts"] == json!([]),
        "physical producer/guard/cgroup/mount closure"
    );
    guard_policy(t, late)?;
    ensure!(
        exit["launch"] == p["registration"]
            && exit["producer_invocation"] == PRODUCER
            && exit["properties"] == t["producer"]
            && exit["producer_pid"] == 252497
            && exit["boot_id"] == t["boot_id"]
            && t["producer_pid"] == 252497,
        "producer PID1 receipt"
    );
    ensure!(
        watcher["unit"] == WATCHER
            && watcher["registration"] == p["registration"]
            && watcher["publication_authorized"] == false,
        "terminal watcher"
    );
    ensure!(
        admission["terminal"] == refs["terminal"]
            && admission["closure"]["terminal"] == refs["terminal"]
            && admission["closure"]["registration"] == p["registration"]
            && admission["closure"]["watcher"] == refs["watcher"]
            && launch["admission"] == refs["admission"],
        "verifier admission closure"
    );
    for (unit, iid, cursor) in [
        (UNIT, PRODUCER, &admission["closure"]["pid1_success"][UNIT]),
        (
            WATCHER,
            text(&watcher["watcher"], "InvocationID")?,
            &admission["closure"]["pid1_success"][WATCHER],
        ),
        (
            VERIFY_UNIT,
            text(d, "verifier_invocation")?,
            &d["pid1_success_cursor"],
        ),
    ] {
        let event = &physical["pid1_success"][unit];
        ensure!(
            cursor.as_str().is_some_and(|s| s.starts_with("s="))
                && event["cursor"] == *cursor
                && event["unit"] == unit
                && event["invocation_id"] == iid
                && event["boot_id"] == t["boot_id"]
                && event["pid"] == 1
                && event["result"] == "success",
            "exact PID1 success event"
        );
    }
    Ok(())
}

fn write_new(out: &Path, result: &Value) -> Result<()> {
    ensure!(
        out.is_absolute()
            && !out.exists()
            && out.parent().context("output parent")?.canonicalize()? == out.parent().unwrap(),
        "new canonical output path"
    );
    let mut b = serde_json::to_vec_pretty(result)?;
    b.push(b'\n');
    let mut f = OpenOptions::new()
        .create_new(true)
        .write(true)
        .mode(0o400)
        .open(out)?;
    f.write_all(&b)?;
    f.sync_all()?;
    File::open(out.parent().unwrap())?.sync_all()?;
    println!("{} {}", sha(&b), out.display());
    Ok(())
}
fn prepare(out: &Path) -> Result<()> {
    let mut i = Inputs::default();
    let (packet, _) = static_packet(&mut i)?;
    i.recheck()?;
    write_new(out, &packet)
}
fn close(
    prepared: &Path,
    prepared_sha: &str,
    manifest: &Path,
    manifest_sha: &str,
    out: &Path,
) -> Result<()> {
    let mut i = Inputs::default();
    let (expected, profile) = static_packet(&mut i)?;
    let prepared_ref = reference(prepared, prepared_sha);
    ensure!(
        i.json(&prepared_ref)? == expected,
        "static packet differs from actual pinned metadata"
    );
    let p = &expected["prospect"];
    let prior = i.json(&p["prior_prospect"])?;
    let manifest_ref = reference(manifest, manifest_sha);
    let m = i.json(&manifest_ref)?;
    ensure!(
        m["schema"] == "foundation-264-114156709-v3-closure-references-v1"
            && m["prepared"] == prepared_ref
            && m["publication_authorized"] == false,
        "closure reference scope"
    );
    let r = &m["receipts"];
    let v = Path::new(VERIFICATION);
    let runtime = Path::new(RUNTIME);
    let t = receipt(&mut i, &r["terminal"], &runtime.join("terminal.json"))?;
    let full = receipt(&mut i, &r["full_poh"], &v.join("poh-completion.json"))?;
    let strict = receipt(&mut i, &r["strict_overlap"], &v.join("strict-overlap.json"))?;
    let c = receipt(&mut i, &r["completion"], &v.join("completion.json"))?;
    let d = receipt(&mut i, &r["drain"], &v.join("verified-drain.json"))?;
    let launch = receipt(&mut i, &r["launch"], &v.join("launch.json"))?;
    closure(p, &prior, r, &t, &full, &strict, &c, &d, &launch)?;
    let admission = receipt(&mut i, &r["admission"], &v.join("admission.json"))?;
    ensure!(
        r["pid1_exit"] == t["pid1_exit"],
        "exact PID1 exit reference"
    );
    let exit = receipt(
        &mut i,
        &r["pid1_exit"],
        Path::new(text(&r["pid1_exit"], "path")?),
    )?;
    let watcher = receipt(
        &mut i,
        &r["watcher"],
        &runtime.join("terminal-watcher.json"),
    )?;
    let physical = receipt(
        &mut i,
        &r["physical_closure"],
        Path::new(text(&r["physical_closure"], "path")?),
    )?;
    let late = if r["guard_late_event"].is_null() {
        None
    } else {
        Some(receipt(
            &mut i,
            &r["guard_late_event"],
            Path::new(text(&r["guard_late_event"], "path")?),
        )?)
    };
    physical_policy(
        p,
        r,
        &t,
        &d,
        &launch,
        &admission,
        &exit,
        &watcher,
        &physical,
        late.as_ref(),
    )?;
    let held = held_inputs(p, &profile)?;
    let archive = text(&profile, "archive")?;
    let outputs = vec![
        output_identity(&full["archive"], archive)?,
        output_identity(&full["manifest"], &format!("{archive}.segment.json"))?,
    ];
    let result = json!({"schema":"foundation-264-114156709-retained-v3-source-candidate-v1",
        "epoch":264,"bootstrap_slot":BOOT,"first_slot":FIRST,"recorded_first_slot":FIRST,"last_slot":LAST,"new_first_slot":NEW_FIRST,
        "full":p["full"],"new":p["new"],"overlap":p["overlap"],"cold":p["cold"],
        "older_intermediate":p["older_intermediate"],"intermediate":p["intermediate"],
        "seam":t["private_output"]["terminal_checkpoint"],"closed_predecessor":r,
        "producer_invocation":PRODUCER,"verified_archive":full["archive"],"verified_manifest":full["manifest"],
        "source_inputs":prepared_ref,"closure_binding":manifest_ref,"source_refs":i.refs,
        "node":p["node"],"worker":p["worker"],"held_inputs":p["input_bindings"],
        "bootstrap_custody":p["custody"],"checkpoint_names":p["checkpoint_names"],"finalized_index":p["census"],
        "target_uri":p["target"],"target_blockhash":p["target_blockhash"],"terminal_accounts_hash":p["target_accounts_hash"],
        "terminal_generation":p["target_generation"],"terminal_size":p["target_size"],"terminal_metadata":p["fresh_target_metadata"],"terminal_cached_metadata":p["target_metadata"],
        "fresh_gcs_metadata":true,"snapshot_payload_bytes_to_transfer":0,
        "predecessor_full_poh_verified":true,"predecessor_strict_overlap_verified":true,"predecessor_pid1_and_physical_closure_verified":true,
        "strict_all_record_fields_required":true,"raw_write_translation":false,"successor_full_poh_verified":false,
        "successor_strict_overlap_verified":false,"replay_admitted":false,"publication_authorized":false});
    i.recheck()?;
    ensure!(
        held_inputs(p, &profile)? == held
            && vec![
                output_identity(&full["archive"], archive)?,
                output_identity(&full["manifest"], &format!("{archive}.segment.json"))?
            ] == outputs,
        "custody changed before candidate write"
    );
    write_new(out, &result)
}
fn main() -> Result<()> {
    let a = std::env::args().skip(1).collect::<Vec<_>>();
    match a.first().map(String::as_str) {
        Some("prepare") if a.len() == 2 => prepare(Path::new(&a[1])),
        Some("close") if a.len() == 6 => close(
            Path::new(&a[1]),
            &a[2],
            Path::new(&a[3]),
            &a[4],
            Path::new(&a[5]),
        ),
        _ => anyhow::bail!(
            "usage: epoch264_114156709_retained_v3_source prepare NEW_OUTPUT | close PREPARED SHA256 CLOSURE_REFERENCES SHA256 NEW_OUTPUT"
        ),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn fixtures() -> (Value, Value, Value, Value) {
        let refv = json!({"path":"/metadata/source","sha256":"a".repeat(64)});
        let cold = json!({"slot":BOOT,"next_write_version":182944945730u64,"write_count":0});
        let mid = json!({"slot":114141852,"next_write_version":183010474163u64});
        let old = json!({"expected_producer":"51bc42829c2a405aaee31939f6417dc9",
            "profile":{"sha256":"fb287351cd7d5f401b826590ec6aec716c0db286384ef7451cd99eb0cf1a8bfc"},
            "registration":{"sha256":"df08b2995dca2d41070f1faa90e7b1128806703fecfeb6ffd6e91c800c6af765"},
            "prior_prospect":refv,"custody":refv,"bank":refv,"node":refv,"worker":refv,"cold":cold,"intermediate":mid,
            "input_bindings":(0..7).map(|n|json!({"path":format!("/held/{n}"),"sha256":"b".repeat(64),
                "inode":n+1,"size":123,"uid":0,"destination":format!("{OLD_ROOT}/input/{n}")})).collect::<Vec<_>>()});
        let mut bindings = old["input_bindings"].clone();
        for row in bindings.as_array_mut().unwrap() {
            row["destination"] = json!(
                row["destination"]
                    .as_str()
                    .unwrap()
                    .replace(OLD_ROOT, LIVE_ROOT)
            );
        }
        let profile = json!({"epoch":264,"unit":UNIT,"run_root":LIVE_ROOT,"last_slot":SEAM,"bootstrap_slot":BOOT,
            "prepared_source":refv,"bootstrap_custody":refv,"bootstrap_bank_witness":refv,"node":refv,"worker":refv,
            "expected_cold_bootstrap":cold,"required_warm_seam":mid,"publication_authorized":false,"readonly_bindings":bindings});
        let reg = json!({"invocation_id":PRODUCER,"unit":UNIT,"profile":reference(Path::new(RUNTIME).join("profile.json"),PROFILE_SHA),
            "target_slot":SEAM,"bootstrap_slot":BOOT,"first_replay_slot":FIRST,"run_root":LIVE_ROOT,"main_pid":252497,
            "kind":"epoch264-private-114149276-retained-startup3-disk-window","bootstrap_custody":refv,"canonical_epoch_publication_authorized":false});
        let fresh = json!({"kind":"storage#object","bucket":"mainnet-beta-ledger-us-ny5",
            "name":"114047032/hourly/snapshot-114156709-9HjkCAtLR4K8Qt6fdsuPCeHvusa1nfBm9vMb6HNVa35B.tar.zst",
            "id":"mainnet-beta-ledger-us-ny5/114047032/hourly/snapshot-114156709-9HjkCAtLR4K8Qt6fdsuPCeHvusa1nfBm9vMb6HNVa35B.tar.zst/1641253010123779",
            "generation":"1641253010123779","size":"15671678522","crc32c":"qDzUYA==","md5Hash":"T6A+FBvVVJQDMMLIfER/Mw==","etag":"CIPYnvXflvUCEAE="});
        (old, profile, reg, fresh)
    }
    #[test]
    fn exact_v3_transition_retains_input_identity_and_pending_gates() -> Result<()> {
        let (old, profile, reg, fresh) = fixtures();
        let p = transition(&old, &profile, &reg, &fresh)?;
        assert_eq!(p["expected_producer"], PRODUCER);
        assert_eq!(p["input_bindings"], profile["readonly_bindings"]);
        assert_eq!(old["expected_producer"], "51bc42829c2a405aaee31939f6417dc9");
        for k in [
            "predecessor_full_poh_verified",
            "predecessor_strict_overlap_verified",
            "predecessor_pid1_and_physical_closure_verified",
        ] {
            assert_eq!(p[k], false);
        }
        Ok(())
    }
    #[test]
    fn stale_or_failed_registration_cannot_be_promoted() {
        let (old, profile, reg, fresh) = fixtures();
        for iid in [
            "51bc42829c2a405aaee31939f6417dc9",
            "1243936706b64072a49dcd96dbaa4715",
            "00000000000000000000000000000000",
        ] {
            let mut bad = reg.clone();
            bad["invocation_id"] = json!(iid);
            assert!(transition(&old, &profile, &bad, &fresh).is_err());
        }
        for key in [
            "unit",
            "profile",
            "target_slot",
            "main_pid",
            "run_root",
            "kind",
        ] {
            let mut bad = reg.clone();
            bad[key] = Value::Null;
            assert!(transition(&old, &profile, &bad, &fresh).is_err());
        }
    }
    #[test]
    fn only_exact_held_destination_relocation_is_allowed() {
        let (old, profile, reg, fresh) = fixtures();
        for key in ["path", "sha256", "inode", "size", "uid", "destination"] {
            let mut bad = profile.clone();
            bad["readonly_bindings"][0][key] = Value::Null;
            assert!(transition(&old, &bad, &reg, &fresh).is_err());
        }
        let mut bad = profile.clone();
        bad["readonly_bindings"].as_array_mut().unwrap().pop();
        assert!(transition(&old, &bad, &reg, &fresh).is_err());
    }
    #[test]
    fn wrong_fresh_gcs_identity_is_rejected() {
        let (_, _, _, fresh) = fixtures();
        assert!(fresh_metadata(&fresh).is_ok());
        for key in [
            "kind",
            "bucket",
            "name",
            "id",
            "generation",
            "size",
            "crc32c",
            "md5Hash",
            "etag",
        ] {
            let mut bad = fresh.clone();
            bad[key] = Value::Null;
            assert!(fresh_metadata(&bad).is_err());
        }
    }
    #[test]
    fn raw_zero_overflow_skip_and_noncontiguous_extents_are_rejected() {
        let mut raw = vec![0; 432000 * 12];
        let at = (FIRST - START) as usize * 12;
        raw[at + 8..at + 12].copy_from_slice(&1u32.to_le_bytes());
        assert!(index_rows(&raw, FIRST, FIRST, CAR_BYTES).is_err());
        raw[at..at + 8].copy_from_slice(&u64::MAX.to_le_bytes());
        assert!(index_rows(&raw, FIRST, FIRST, CAR_BYTES).is_err());
        raw[at..at + 8].copy_from_slice(&10u64.to_le_bytes());
        assert_eq!(
            index_rows(&raw, FIRST, FIRST, CAR_BYTES).unwrap(),
            (vec![FIRST], 1)
        );
        raw[at + 12..at + 20].copy_from_slice(&12u64.to_le_bytes());
        assert!(index_rows(&raw, FIRST, FIRST + 1, CAR_BYTES).is_err());
        raw[at + 20..at + 24].copy_from_slice(&1u32.to_le_bytes());
        assert!(index_rows(&raw, FIRST, FIRST + 1, CAR_BYTES).is_err());
        raw[at + 12..at + 20].copy_from_slice(&11u64.to_le_bytes());
        assert_eq!(
            index_rows(&raw, FIRST, FIRST + 1, CAR_BYTES).unwrap(),
            (vec![FIRST, FIRST + 1], 2)
        );
    }
    fn drained(unit: &str, iid: &str) -> Value {
        json!({"Id":unit,"InvocationID":iid,"ActiveState":"inactive","MainPID":"0","ControlPID":"0",
            "ControlGroup":"","Job":"","Result":"success","ExecMainStatus":"0"})
    }
    fn guards() -> (Value, Value) {
        let mut producer = drained(UNIT, PRODUCER);
        producer["ExecMainExitTimestampMonotonic"] = json!("100");
        let mut g = drained(GUARD, &"a".repeat(32));
        g["ActiveState"] = json!("failed");
        g["Result"] = json!("exit-code");
        g["ExecMainStatus"] = json!("1");
        g["ExecMainStartTimestampMonotonic"] = json!("101");
        g["ExecMainExitTimestampMonotonic"] = json!("103");
        let t = json!({"boot_id":"b".repeat(32),"producer":producer,"guard":g,
            "timer":{"Id":TIMER,"ActiveState":"inactive","Job":"","InvocationID":""}});
        let e = json!({"MESSAGE":"guarded producer disappeared without a stop intent","_SYSTEMD_UNIT":GUARD,
            "_SYSTEMD_INVOCATION_ID":"a".repeat(32),"_BOOT_ID":"b".repeat(32),"__CURSOR":"s=guard","__MONOTONIC_TIMESTAMP":"102"});
        (t, e)
    }
    #[test]
    fn post_success_late_guard_requires_exact_event_and_order() -> Result<()> {
        let (t, e) = guards();
        guard_policy(&t, Some(&e))?;
        assert!(guard_policy(&t, None).is_err());
        for key in [
            "MESSAGE",
            "_SYSTEMD_UNIT",
            "_SYSTEMD_INVOCATION_ID",
            "_BOOT_ID",
            "__CURSOR",
        ] {
            let mut bad = e.clone();
            bad[key] = Value::Null;
            assert!(guard_policy(&t, Some(&bad)).is_err());
        }
        for time in ["99", "100", "104"] {
            let mut bad = e.clone();
            bad["__MONOTONIC_TIMESTAMP"] = json!(time);
            assert!(guard_policy(&t, Some(&bad)).is_err());
        }
        let mut bad = t.clone();
        bad["producer"]["ExecMainExitTimestampMonotonic"] = json!("101");
        assert!(guard_policy(&bad, Some(&e)).is_err());
        Ok(())
    }
    #[test]
    fn normal_guard_requires_drain_and_cannot_mask_failed_branch() -> Result<()> {
        let (mut t, e) = guards();
        t["guard"] = drained(GUARD, &"a".repeat(32));
        guard_policy(&t, None)?;
        assert!(guard_policy(&t, Some(&e)).is_err());
        for key in [
            "Id",
            "MainPID",
            "ControlPID",
            "ControlGroup",
            "Job",
            "Result",
            "ExecMainStatus",
        ] {
            let mut bad = t.clone();
            bad["guard"][key] = Value::Null;
            assert!(guard_policy(&bad, None).is_err());
        }
        let mut bad = t.clone();
        bad["timer"]["ActiveState"] = json!("active");
        assert!(guard_policy(&bad, None).is_err());
        Ok(())
    }
    fn closure_fixture() -> (Value, Value, Value, BTreeMap<String, Value>) {
        let r = json!({"terminal":{"sha256":"1"},"full_poh":{"sha256":"2"},"strict_overlap":{"sha256":"3"},
            "completion":{"sha256":"4"},"drain":{"sha256":"5"},"launch":{"sha256":"6"}});
        let cold = json!({"next_write_version":182944945730u64});
        let mid = json!({"next_write_version":183010474163u64});
        let p = json!({"cold":cold,"intermediate":mid,"registration":{"sha256":"r"}});
        let prior = json!({"closed_predecessor":{"terminal":{"sha256":"o1"},"completion":{"sha256":"o2"},"drain":{"sha256":"o3"}},"verified_archive":{"sha256":"oa"}});
        let seam = json!({"slot":SEAM,"bank_hash":"bank","accounts_hash":"3YMXU9ESaBYJUNSfbNv22h4dycNrFi3uV1uELpBs13bD",
            "last_blockhash":"E9xUvXjrDE78Xuf55fXHoAVqKkbwSfCcTMXddKtd9A2Q","capitalization":1,"transaction_count":2,
            "tick_height":3,"slot_complete":true,"next_write_version":183010474164u64,"write_count":4});
        let t = json!({"schema":"foundation-epoch264-114149276-retained-disk-terminal-v3","epoch":264,"unit":UNIT,
            "invocation_id":PRODUCER,"state":"checkpoint-verified","failure":null,"producer_drained":true,"guard_drained":true,
            "producer":drained(UNIT,PRODUCER),"guard":drained(GUARD,&"a".repeat(32)),"first_recorded_slot":FIRST,
            "bootstrap_slot":BOOT,"last_slot":SEAM,"recorded_positions":20740,"publication_authorized":false,"launch":p["registration"],
            "private_output":{"bootstrap_checkpoint":cold,"native_manifest_complete_verified":true,"terminal_checkpoint":seam,
                "archive":{"sha256":"archive"},"manifest":{"sha256":"manifest"}}});
        let full = json!({"schema":"foundation-epoch264-114149276-independent-private-poh-v1","terminal":r["terminal"],
            "producer_invocation":PRODUCER,"verifier_invocation":"c".repeat(32),"launch":r["launch"],
            "archive":t["private_output"]["archive"],"manifest":t["private_output"]["manifest"],"reader":{"sha256":"reader"},
            "full_poh_verified":true,"positions":20740,"blocks":19700,"skipped_slots":1040,"publication_authorized":false});
        let mut complete = full.clone();
        complete["schema"] =
            json!("foundation-epoch264-114149276-independent-private-full-and-overlap-v1");
        complete["full_poh"] = r["full_poh"].clone();
        complete["strict_overlap"] = r["strict_overlap"].clone();
        complete["strict_overlap_verified"] = json!(true);
        complete["overlap_positions"] = json!(13316);
        let strict = json!({"schema":"foundation-epoch264-114149276-strict-retained-overlap-v1","epoch":264,
            "first_slot":FIRST,"last_slot":114141852,"positions":13316,"blocks":12600,"skipped_slots":716,
            "predecessor":prior["closed_predecessor"]["terminal"],"predecessor_full_poh":prior["closed_predecessor"]["completion"],
            "predecessor_verified_drain":prior["closed_predecessor"]["drain"],"predecessor_archive":prior["verified_archive"],
            "successor":r["terminal"],"successor_invocation":PRODUCER,"successor_archive":full["archive"],"successor_full_poh":r["full_poh"],
            "raw_write_start":cold["next_write_version"],"raw_write_end_exclusive":mid["next_write_version"],
            "strict_overlap_accepted":true,"normalized_sha256":"d".repeat(64),"publication_authorized":false});
        let drain = json!({"completion":r["completion"],"launch":r["launch"],"verifier_invocation":full["verifier_invocation"],
            "guarded_producer_closed":true,"pid1_success_cursor":"s=verifier","publication_authorized":false});
        let launch =
            json!({"terminal":r["terminal"],"owner":{"InvocationID":full["verifier_invocation"]}});
        let docs = [
            ("terminal", t),
            ("full_poh", full),
            ("strict_overlap", strict),
            ("completion", complete),
            ("drain", drain),
            ("launch", launch),
        ]
        .into_iter()
        .map(|(k, v)| (k.to_owned(), v))
        .collect();
        (p, prior, r, docs)
    }
    #[test]
    fn full_strict_and_pid1_closure_are_independent_required_gates() -> Result<()> {
        let (p, prior, r, docs) = closure_fixture();
        let check = |d: &BTreeMap<String, Value>| {
            closure(
                &p,
                &prior,
                &r,
                &d["terminal"],
                &d["full_poh"],
                &d["strict_overlap"],
                &d["completion"],
                &d["drain"],
                &d["launch"],
            )
        };
        check(&docs)?;
        let mut old_schema = docs.clone();
        old_schema.get_mut("terminal").unwrap()["schema"] =
            json!("foundation-epoch264-114149276-retained-disk-terminal-v1");
        assert!(check(&old_schema).is_err());
        for (doc, field) in [
            ("terminal", "invocation_id"),
            ("terminal", "guard_drained"),
            ("terminal", "launch"),
            ("full_poh", "full_poh_verified"),
            ("full_poh", "blocks"),
            ("full_poh", "verifier_invocation"),
            ("strict_overlap", "strict_overlap_accepted"),
            ("strict_overlap", "predecessor"),
            ("strict_overlap", "raw_write_end_exclusive"),
            ("completion", "strict_overlap"),
            ("completion", "strict_overlap_verified"),
            ("drain", "pid1_success_cursor"),
            ("drain", "guarded_producer_closed"),
        ] {
            let mut bad = docs.clone();
            bad.get_mut(doc).unwrap()[field] = Value::Null;
            assert!(check(&bad).is_err(), "{doc}:{field}");
        }
        for field in CHECKPOINT_KEYS {
            let mut bad = docs.clone();
            bad.get_mut("terminal").unwrap()["private_output"]["terminal_checkpoint"]
                .as_object_mut()
                .unwrap()
                .remove(field);
            assert!(check(&bad).is_err(), "missing checkpoint {field}");
        }
        let mut bad = docs.clone();
        bad.get_mut("terminal").unwrap()["private_output"]["terminal_checkpoint"]["extra"] =
            json!(true);
        assert!(check(&bad).is_err());
        Ok(())
    }
    #[test]
    fn closed_unit_rejects_live_or_foreign_owner() -> Result<()> {
        let unit = drained(UNIT, PRODUCER);
        closed_unit(&unit, UNIT, PRODUCER)?;
        for key in [
            "Id",
            "InvocationID",
            "ActiveState",
            "MainPID",
            "ControlPID",
            "ControlGroup",
            "Job",
            "Result",
            "ExecMainStatus",
        ] {
            let mut bad = unit.clone();
            bad[key] = Value::Null;
            assert!(closed_unit(&bad, UNIT, PRODUCER).is_err());
        }
        Ok(())
    }
    #[test]
    fn rpc_page_is_finalized_ordered_and_request_bound() -> Result<()> {
        let p = json!({"first":NEW_FIRST,"last":NEW_FIRST+1,"count":2});
        let q = json!({"jsonrpc":"2.0","id":7,"method":"getBlocks","params":[NEW_FIRST,NEW_FIRST+1,{"commitment":"finalized"}]});
        let r = json!({"jsonrpc":"2.0","id":7,"result":[NEW_FIRST,NEW_FIRST+1]});
        page(&p, &q, &r, NEW_FIRST, NEW_FIRST + 1)?;
        let mut bad = r.clone();
        bad["id"] = json!(8);
        assert!(page(&p, &q, &bad, NEW_FIRST, NEW_FIRST + 1).is_err());
        bad = r.clone();
        bad["result"] = json!([NEW_FIRST + 1, NEW_FIRST]);
        assert!(page(&p, &q, &bad, NEW_FIRST, NEW_FIRST + 1).is_err());
        let mut weak = q.clone();
        weak["params"][2]["commitment"] = json!("confirmed");
        assert!(page(&p, &weak, &r, NEW_FIRST, NEW_FIRST + 1).is_err());
        Ok(())
    }
    #[test]
    fn physical_closure_requires_actual_pid1_and_all_drains() -> Result<()> {
        let (p, _, mut refs, mut docs) = closure_fixture();
        refs["watcher"] = json!({"sha256":"watcher"});
        refs["admission"] = json!({"sha256":"admission"});
        let (mut t, _) = guards();
        t["guard"] = drained(GUARD, &"a".repeat(32));
        t["producer_pid"] = json!(252497);
        let watcher = json!({"unit":WATCHER,"registration":p["registration"],"publication_authorized":false,"watcher":drained(WATCHER,&"e".repeat(32))});
        let exit = json!({"launch":p["registration"],"producer_invocation":PRODUCER,"properties":t["producer"],"producer_pid":252497,"boot_id":t["boot_id"]});
        let admission = json!({"terminal":refs["terminal"],"closure":{"terminal":refs["terminal"],"registration":p["registration"],"watcher":refs["watcher"],"pid1_success":{UNIT:"s=producer",WATCHER:"s=watcher"}}});
        docs.get_mut("launch").unwrap()["admission"] = refs["admission"].clone();
        let d = &docs["drain"];
        let launch = &docs["launch"];
        let mut physical = json!({"schema":"foundation-264-114149276-v3-physical-closure-v1","terminal":refs["terminal"],
            "verification_drain":refs["drain"],"boot_id":t["boot_id"],"producer_invocation":PRODUCER,
            "verifier_invocation":d["verifier_invocation"],"publication_authorized":false,
            "producer":t["producer"],"guard":t["guard"],"timer":t["timer"],"watcher":watcher["watcher"],
            "verifier":drained(VERIFY_UNIT,d["verifier_invocation"].as_str().unwrap()),"producer_pid":252497,
            "producer_pid_alive":false,"run_root":LIVE_ROOT,"remaining_cgroup_members":[],"remaining_mounts":[],"pid1_success":{}});
        for (unit, iid, cursor) in [
            (UNIT, PRODUCER, "s=producer"),
            (WATCHER, "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee", "s=watcher"),
            (
                VERIFY_UNIT,
                "cccccccccccccccccccccccccccccccc",
                "s=verifier",
            ),
        ] {
            physical["pid1_success"][unit] = json!({"unit":unit,"invocation_id":iid,"cursor":cursor,"boot_id":t["boot_id"],"pid":1,"result":"success"});
        }
        let check = |v: &Value| {
            physical_policy(
                &p, &refs, &t, d, launch, &admission, &exit, &watcher, v, None,
            )
        };
        check(&physical)?;
        for key in [
            "terminal",
            "verification_drain",
            "producer_invocation",
            "verifier_invocation",
            "producer_pid_alive",
            "remaining_cgroup_members",
            "remaining_mounts",
            "pid1_success",
        ] {
            let mut bad = physical.clone();
            bad[key] = Value::Null;
            assert!(check(&bad).is_err(), "{key}");
        }
        for unit in [UNIT, WATCHER, VERIFY_UNIT] {
            let mut bad = physical.clone();
            bad["pid1_success"][unit]["pid"] = json!(1000);
            assert!(check(&bad).is_err());
        }
        Ok(())
    }
}
