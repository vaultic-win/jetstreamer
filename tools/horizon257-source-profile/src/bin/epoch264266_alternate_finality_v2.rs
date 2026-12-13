//! Pinned, offline compact/raw/finalized comparison. Never accepts a source or edits a table.
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    os::unix::fs::{FileExt, MetadataExt, OpenOptionsExt},
    path::Path,
};
const PINS: &[u8] = include_bytes!(
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch264266_pre_gcs_compact/pins.json"
);
const PIN: &str = "1c7bddff59dbae296145ad8aa29cca420d468d4e3ed269e8a57758bfbc786236";
const DIAG: &[u8] = include_bytes!(
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch264266_compact_diagnosis/evidence.json"
);
const DIAG_SHA: &str = "e413c2687a926f42fbfa71f575f01ad1e9c87cbf96a4ba9ac70603200336189b";
fn sha(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}
fn num(v: &Value, k: &str) -> Result<u64> {
    v[k].as_u64().with_context(|| format!("integer {k}"))
}
fn text<'a>(v: &'a Value, k: &str) -> Result<&'a str> {
    v[k].as_str().with_context(|| format!("string {k}"))
}
fn le(b: &[u8]) -> u64 {
    let mut a = [0; 8];
    a[..b.len()].copy_from_slice(b);
    u64::from_le_bytes(a)
}
// XXH64, seed zero. Same compact format and Eytzinger lookup as LocalSlotIndex;
// inline implementation avoids a new native library binding.
const P1: u64 = 11400714785074694791;
const P2: u64 = 14029467366897019727;
const P3: u64 = 1609587929392839161;
const P4: u64 = 9650029242287828579;
const P5: u64 = 2870177450012600261;
fn round(a: u64, x: u64) -> u64 {
    a.wrapping_add(x.wrapping_mul(P2))
        .rotate_left(31)
        .wrapping_mul(P1)
}
fn xxh(b: &[u8]) -> u64 {
    let mut i = 0;
    let mut h;
    if b.len() >= 32 {
        let mut a = [P1.wrapping_add(P2), P2, 0, 0u64.wrapping_sub(P1)];
        while i + 32 <= b.len() {
            for v in &mut a {
                *v = round(*v, le(&b[i..i + 8]));
                i += 8;
            }
        }
        h = a[0]
            .rotate_left(1)
            .wrapping_add(a[1].rotate_left(7))
            .wrapping_add(a[2].rotate_left(12))
            .wrapping_add(a[3].rotate_left(18));
        for v in a {
            h = (h ^ round(0, v)).wrapping_mul(P1).wrapping_add(P4);
        }
    } else {
        h = P5;
    }
    h = h.wrapping_add(b.len() as u64);
    while i + 8 <= b.len() {
        h = (h ^ round(0, le(&b[i..i + 8])))
            .rotate_left(27)
            .wrapping_mul(P1)
            .wrapping_add(P4);
        i += 8;
    }
    if i + 4 <= b.len() {
        h = (h ^ le(&b[i..i + 4]).wrapping_mul(P1))
            .rotate_left(23)
            .wrapping_mul(P2)
            .wrapping_add(P3);
        i += 4;
    }
    while i < b.len() {
        h = (h ^ (b[i] as u64).wrapping_mul(P5))
            .rotate_left(11)
            .wrapping_mul(P1);
        i += 1;
    }
    h ^= h >> 33;
    h = h.wrapping_mul(P2);
    h ^= h >> 29;
    h = h.wrapping_mul(P3);
    h ^ (h >> 32)
}
fn bucket(key: &[u8], n: usize) -> usize {
    let n = n as u64;
    let h = xxh(key);
    let mut u = h % n;
    if (h - u) / n < u {
        u ^= u >> 33;
        u = u.wrapping_mul(0xff51afd7ed558ccd);
        u ^= u >> 33;
        u = u.wrapping_mul(0xc4ceb9fe1a85ec53);
        u ^= u >> 33;
    }
    (u % n) as usize
}
fn compact(bytes: &[u8], slot: u64) -> Result<Option<Vec<u8>>> {
    ensure!(
        bytes.len() >= 25 && &bytes[..8] == b"compiszd" && bytes[24] == 1,
        "compact header"
    );
    let header = 12usize
        .checked_add(le(&bytes[8..12]) as usize)
        .context("header overflow")?;
    let value = le(&bytes[12..20]) as usize;
    let n = le(&bytes[20..24]) as usize;
    let end_header = header
        .checked_add(n.checked_mul(16).context("descriptors overflow")?)
        .context("header end")?;
    ensure!(
        value == 36 && n > 0 && header >= 25 && end_header <= bytes.len(),
        "compact dimensions"
    );
    let key = slot.to_le_bytes();
    let at = header + 16 * bucket(&key, n);
    let d = &bytes[at..at + 16];
    let count = le(&d[4..8]) as usize;
    let width = d[8] as usize;
    let offset = le(&d[10..16]) as usize;
    ensure!(
        (1..=8).contains(&width) && d[9] == 0,
        "bucket width/reserved"
    );
    let stride = value + width;
    let end = offset
        .checked_add(count.checked_mul(stride).context("bucket count")?)
        .context("bucket end")?;
    ensure!(offset >= end_header && end <= bytes.len(), "bucket bounds");
    let mut keybuf = [0; 40];
    keybuf[..4].copy_from_slice(&d[..4]);
    keybuf[32..].copy_from_slice(&key);
    let hash = xxh(&keybuf) & (u64::MAX >> (64 - width * 8));
    let mut i = 0;
    while i < count {
        let at = offset + i * stride;
        let v = le(&bytes[at..at + width]);
        if v == hash {
            let cid = bytes[at + width..at + stride].to_vec();
            ensure!(cid.starts_with(&[1, 0x71, 0x12, 0x20]), "CID encoding");
            return Ok(Some(cid));
        }
        i = i
            .checked_mul(2)
            .and_then(|x| x.checked_add(1 + usize::from(v < hash)))
            .context("tree index")?;
    }
    Ok(None)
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
    seen: BTreeMap<String, (String, Value)>,
}
impl Inputs {
    fn bytes(&mut self, r: &Value) -> Result<Vec<u8>> {
        let path = Path::new(text(r, "path")?);
        let pin = text(r, "sha256")?;
        ensure!(
            path.is_absolute() && path.canonicalize()? == path && pin.len() == 64,
            "canonical pinned input"
        );
        let mut f = OpenOptions::new()
            .read(true)
            .custom_flags(0x20000)
            .open(path)?;
        let m = f.metadata()?;
        ensure!(
            m.is_file() && m.nlink() == 1 && m.len() > 0 && m.len() <= 32 << 20,
            "bounded input"
        );
        let mut bytes = Vec::new();
        (&mut f).take((32 << 20) + 1).read_to_end(&mut bytes)?;
        let id = stamp(&m);
        ensure!(
            bytes.len() as u64 == m.len()
                && stamp(&f.metadata()?) == id
                && stamp(&fs::symlink_metadata(path)?) == id
                && sha(&bytes) == pin,
            "input identity or digest"
        );
        let record = (pin.to_owned(), id);
        if let Some(old) = self
            .seen
            .insert(path.to_string_lossy().into_owned(), record.clone())
        {
            ensure!(old == record, "conflicting input");
        }
        Ok(bytes)
    }
    fn json(&mut self, r: &Value) -> Result<Value> {
        Ok(serde_json::from_slice(&self.bytes(r)?)?)
    }
    fn recheck(&self) -> Result<()> {
        let mut q = Self::default();
        for (p, (h, _)) in &self.seen {
            q.bytes(&json!({"path":p,"sha256":h}))?;
        }
        ensure!(q.seen == self.seen, "input drift");
        Ok(())
    }
}
fn page(q: &Value, r: &Value, first: u64, last: u64) -> Result<Vec<u64>> {
    ensure!(
        q["jsonrpc"] == "2.0"
            && q["method"] == "getBlocks"
            && q["params"] == json!([first,last,{"commitment":"finalized"}])
            && r["jsonrpc"] == "2.0"
            && r["id"] == q["id"]
            && r.get("error").is_none()
            && first <= last
            && last - first < 500,
        "exact finalized page"
    );
    let slots = r["result"]
        .as_array()
        .context("slots")?
        .iter()
        .map(|v| v.as_u64().context("slot integer"))
        .collect::<Result<Vec<_>>>()?;
    ensure!(
        slots.windows(2).all(|x| x[0] < x[1]) && slots.iter().all(|x| first <= *x && *x <= last),
        "sorted page range"
    );
    Ok(slots)
}
fn raw_row(raw: &[u8], epoch: u64, slot: u64) -> Result<(u64, u64)> {
    ensure!(
        raw.len() == 432000 * 12 && slot >= epoch * 432000 && slot < (epoch + 1) * 432000,
        "raw dimensions"
    );
    let at = ((slot - epoch * 432000) * 12) as usize;
    let offset = le(&raw[at..at + 8]);
    let size = le(&raw[at + 8..at + 12]);
    ensure!(size != 0 || offset == 0, "nonzero skip offset");
    offset.checked_add(size).context("extent overflow")?;
    Ok((offset, size))
}
fn compare(epoch: u64) -> Result<Value> {
    ensure!(
        sha(PINS) == PIN && matches!(epoch, 264 | 266),
        "compiled scope"
    );
    let pins: Value = serde_json::from_slice(PINS)?;
    let s = &pins["epochs"][epoch.to_string()];
    let first = num(s, "first")?;
    let seam = num(s, "seam")?;
    let last = num(s, "last")?;
    let mut input = Inputs::default();
    let capture = input.json(&s["capture"])?;
    let closure = input.json(&s["closure"])?;
    ensure!(
        closure["epoch"] == epoch
            && closure["verified_positions"] == seam - first + 1
            && closure["publication_authorized"] == false,
        "retained strict history"
    );
    let mut produced = BTreeSet::new();
    let mut expected = seam + 1;
    for v in s["pages"].as_array().context("pages")? {
        let a = num(v, "first")?;
        let z = num(v, "last")?;
        ensure!(a == expected && z <= last, "no RPC gap or overlap");
        let q = input.json(&v["request"])?;
        let r = input.json(&v["response"])?;
        for slot in page(&q, &r, a, z)? {
            ensure!(produced.insert(slot), "duplicate finalized slot");
        }
        expected = z + 1;
    }
    ensure!(
        expected == last + 1
            && produced.len() as u64 == num(s, "new_blocks")?
            && last - seam - produced.len() as u64 == num(s, "new_skips")?,
        "complete finalized census"
    );
    let mut edges = BTreeMap::new();
    for v in s["edges"].as_array().context("edges")? {
        let slot = num(v, "slot")?;
        let q = input.json(&v["request"])?;
        let r = input.json(&v["response"])?;
        ensure!(
            q["method"] == "getBlock"
                && q["params"]
                    == json!([slot,{"commitment":"finalized","maxSupportedTransactionVersion":0,"rewards":false,"transactionDetails":"none"}])
                && r["id"] == q["id"]
                && r.get("error").is_none(),
            "exact header request"
        );
        let h = &r["result"];
        ensure!(
            h.as_object().is_some_and(|x| x.len() == 5) && h.get("transactions").is_none(),
            "header-only response"
        );
        for k in ["blockhash", "previousBlockhash"] {
            let x = text(h, k)?;
            ensure!(
                (32..=44).contains(&x.len())
                    && x.bytes().all(|b| {
                        b"123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz".contains(&b)
                    }),
                "header hash"
            );
        }
        for k in ["parentSlot", "blockHeight", "blockTime"] {
            num(h, k)?;
        }
        ensure!(edges.insert(slot, h.clone()).is_none(), "duplicate edge");
    }
    let next = *produced.first().context("first")?;
    let prev = *produced.range(..last).next_back().context("parent")?;
    ensure!(
        produced.contains(&last)
            && edges.get(&next).context("first edge")?["parentSlot"] == seam
            && edges[&next]["previousBlockhash"] == edges.get(&seam).context("seam")?["blockhash"]
            && edges.get(&last).context("last edge")?["parentSlot"] == prev
            && edges[&last]["previousBlockhash"]
                == edges.get(&prev).context("previous edge")?["blockhash"],
        "seam and terminal continuity"
    );
    let raw = input.bytes(&s["raw"])?;
    let compact_bytes = input.bytes(&s["compact"])?;
    ensure!(
        compact_bytes.len() as u64 == num(&s["compact"], "bytes")?,
        "compact length"
    );
    let mut disagreements = vec![];
    let (mut rp, mut cp, mut rold, mut cold) = (0, 0, 0, 0);
    for slot in first..=last {
        let (offset, size) = raw_row(&raw, epoch, slot)?;
        let r = size != 0;
        let cid = compact(&compact_bytes, slot)?;
        let c = cid.is_some();
        let finalized = if slot > seam {
            Some(produced.contains(&slot))
        } else {
            None
        };
        if slot <= seam {
            rold += u64::from(r);
            cold += u64::from(c);
        } else {
            rp += u64::from(r);
            cp += u64::from(c);
        }
        if r != c || finalized.is_some_and(|x| x != r || x != c) {
            disagreements.push(json!({"slot":slot,"scope":if slot<=seam{"retained-prefix"}else{"finalized-suffix"},"raw_present":r,"compact_present":c,"finalized_present":finalized,"raw_offset":offset,"raw_size":size,"compact_cid_hex":cid.map(|b|b.iter().map(|x|format!("{x:02x}")).collect::<String>()),"classification":"unclassified","correction_authorized":false}));
        }
    }
    input.recheck()?;
    Ok(
        json!({"schema":"foundation-264266-pre-gcs-compact-comparison-v1","epoch":epoch,"source_pins_sha256":PIN,"first":first,"seam":seam,"last":last,"new_positions":last-seam,"full_positions":last-first+1,"finalized_blocks":produced.len(),"raw_prefix_blocks":rold,"compact_prefix_blocks":cold,"raw_suffix_blocks":rp,"compact_suffix_blocks":cp,"disagreements":disagreements,"capture":s["capture"],"capture_time":capture.get("completed_utc").or_else(||capture.get("captured_at")),"closed_predecessor":s["closure"],"inputs":input.seen,"raw_and_compact_bytes_read":raw.len()+compact_bytes.len(),"snapshot_or_archive_payload_bytes_read":0,"authenticated_gcs":false,"source_qualified":false,"normalization_authorized":false,"replay_admitted":false,"publication_authorized":false,"fresh_fit":false,"live_custody_rechecked":false}),
    )
}
fn hex_bytes(bytes: &[u8]) -> String {
    bytes.iter().map(|v| format!("{v:02x}")).collect()
}
static KEYED_BYTES: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
fn read_at(file: &File, size: u64, offset: u64, count: usize) -> Result<Vec<u8>> {
    ensure!(
        count > 0 && count <= 65536 && offset.checked_add(count as u64).is_some_and(|v| v <= size),
        "bounded keyed index read"
    );
    let used = KEYED_BYTES.fetch_add(count as u64, std::sync::atomic::Ordering::Relaxed);
    ensure!(used + count as u64 <= 1 << 20, "keyed CID index read cap");
    let mut out = vec![0; count];
    file.read_exact_at(&mut out, offset)?;
    Ok(out)
}
fn accepted_history(i: &mut Inputs, epoch: u64) -> Result<Value> {
    ensure!(sha(DIAG) == DIAG_SHA, "compiled diagnostic evidence");
    let evidence: Value = serde_json::from_slice(DIAG)?;
    let e = &evidence["epochs"][epoch.to_string()];
    let accepted = i.json(&e["acceptance"])?;
    let build = i.json(&evidence["build"])?;
    ensure!(
        accepted["source_revision"] == evidence["base"] && accepted["mode"] == epoch.to_string(),
        "actual comparison source and mode"
    );
    ensure!(
        accepted["invocation_id"] == e["invocation_id"] && accepted["physically_drained"] == true,
        "comparison IID and drain"
    );
    ensure!(
        accepted["compiler_acceptance"] == evidence["build"]
            && accepted["artifact"] == build["artifact"],
        "single accepted compiler artifact"
    );
    ensure!(
        build["tests_passed"] == true
            && build["normal_test_count"] == 8
            && build["ignored_selected_count"] == 0
            && build["physically_drained"] == true,
        "actual original eight tests"
    );
    for name in [
        "source_qualified",
        "publication_authorized",
        "replay_admitted",
        "normalization_authorized",
    ] {
        ensure!(
            accepted[name] == false && build[name] == false,
            "no historical authority"
        );
    }
    let drain = i.json(&e["drain"])?;
    let launch = i.json(&e["launch"])?;
    let actual = i.json(&e["build"])?;
    let source = i.json(&e["source"])?;
    ensure!(
        accepted["verified_drain"] == e["drain"]
            && accepted["proposal"] == e["comparison"]
            && accepted["source"] == e["source"],
        "exact recorded references"
    );
    ensure!(
        drain["launch"] == e["launch"]
            && drain["build"] == e["build"]
            && accepted["build"] == e["build"],
        "original result links"
    );
    ensure!(
        drain["physically_drained"] == true
            && drain["invocation_id"] == accepted["invocation_id"]
            && drain["pid1_success"] == accepted["pid1_success"],
        "actual PID1 success"
    );
    ensure!(
        drain["namespace_drained"]
            == json!({"consumers":[],"matching_mounts":[],"namespace_handles":[],"namespace_pids":[]}),
        "original namespace closed"
    );
    ensure!(
        launch["owner"]["InvocationID"] == accepted["invocation_id"]
            && actual["permit"] == e["launch"]
            && source["revision"] == evidence["base"],
        "genuine source and permit"
    );
    let comparison = i.json(&e["comparison"])?;
    ensure!(
        comparison["disagreements"] == e["expected_disagreements"],
        "all actual compact exceptions retained"
    );
    for old in e["prior_source_records"]
        .as_array()
        .context("prior sources")?
    {
        i.json(old)?;
    }
    Ok(e.clone())
}
fn cid_identity(m: &fs::Metadata, r: &Value) -> Result<()> {
    ensure!(
        m.is_file()
            && m.nlink() == 1
            && m.dev() == num(r, "device")?
            && m.ino() == num(r, "inode")?
            && m.len() == num(r, "size")?,
        "original CID index inode and bytes"
    );
    ensure!(
        m.mode() & 0o7777 == num(r, "mode")? as u32
            && m.uid() == num(r, "uid")? as u32
            && m.gid() == num(r, "gid")? as u32,
        "original CID permissions unchanged"
    );
    ensure!(
        m.mtime() as i128 * 1_000_000_000 + m.mtime_nsec() as i128 == num(r, "mtime_ns")? as i128
            && m.ctime() as i128 * 1_000_000_000 + m.ctime_nsec() as i128
                == num(r, "ctime_ns")? as i128,
        "original CID timestamps"
    );
    Ok(())
}
fn unclassified(v: &Value) -> Result<()> {
    for key in [
        "source_qualified",
        "normalization_authorized",
        "correction_authorized",
        "replay_admitted",
        "publication_authorized",
        "authenticated_gcs",
        "car_payload_verified",
    ] {
        ensure!(v[key] == false, "diagnostic authority {key}");
    }
    ensure!(
        v["classification"] == "unclassified" && v["whole_cid_index_hashed"] == false,
        "diagnostic only"
    );
    Ok(())
}
fn diagnose(epoch: u64) -> Result<Value> {
    ensure!(matches!(epoch, 264 | 266), "diagnostic epoch");
    let mut i = Inputs::default();
    let evidence = accepted_history(&mut i, epoch)?;
    let original = i.json(&evidence["comparison"])?;
    let current = compare(epoch)?;
    ensure!(
        current == original,
        "reproduce exact accepted comparison with every exception"
    );
    let pins: Value = serde_json::from_slice(PINS)?;
    let scope = &pins["epochs"][epoch.to_string()];
    let bytes = i.bytes(&scope["compact"])?;
    let raw = i.bytes(&scope["raw"])?;
    let cid_ref = &evidence["cid_index"];
    let path = Path::new(text(cid_ref, "path")?);
    ensure!(
        path.is_absolute() && path.canonicalize()? == path,
        "canonical held CID index"
    );
    let file = OpenOptions::new()
        .read(true)
        .custom_flags(0x20000)
        .open(path)?;
    cid_identity(&file.metadata()?, cid_ref)?;
    cid_identity(&fs::symlink_metadata(path)?, cid_ref)?;
    let mut rows = Vec::new();
    let mut requests = BTreeSet::new();
    let mut matches: BTreeMap<String, Vec<u64>> = BTreeMap::new();
    for candidate in evidence["expected_disagreements"]
        .as_array()
        .context("candidates")?
    {
        matches
            .entry(text(candidate, "compact_cid_hex")?.to_owned())
            .or_default();
    }
    for slot in epoch * 432000..(epoch + 1) * 432000 {
        if let Some(cid) = compact(&bytes, slot)? {
            if let Some(keys) = matches.get_mut(&hex_bytes(&cid)) {
                keys.push(slot);
            }
        }
    }
    for candidate in evidence["expected_disagreements"]
        .as_array()
        .context("candidates")?
    {
        let slot = num(candidate, "slot")?;
        requests.insert(slot);
        let primary = compact_trace(&bytes, epoch, slot)?;
        let key = compact(&bytes, slot)?.context("actual compact candidate")?;
        ensure!(
            primary["matched"]["cid_hex"] == candidate["compact_cid_hex"]
                && hex_bytes(&key) == text(candidate, "compact_cid_hex")?,
            "actual lookup CID unchanged"
        );
        let section = cid_trace(&file, num(cid_ref, "size")?, &key)?;
        let keys = matches
            .get(text(candidate, "compact_cid_hex")?)
            .context("full epoch matches")?;
        ensure!(
            keys.iter().filter(|s| **s == slot).count() == 1,
            "candidate appears exactly once"
        );
        let mut alternatives = Vec::new();
        for other in keys {
            let trace = compact_trace(&bytes, epoch, *other)?;
            let (offset, size) = raw_row(&raw, epoch, *other)?;
            requests.insert(*other);
            alternatives.push(json!({"query_slot":other,"trace":trace,"raw_present":size>0,"raw_offset":offset,"raw_size":size,
              "raw_extent_matches_cid_section":section["section"]["offset"]==offset && section["section"]["length"]==size,
              "same_bucket_descriptor":trace["bucket_descriptor_hex"]==primary["bucket_descriptor_hex"] && trace["bucket_number"]==primary["bucket_number"],
              "same_matched_row":trace["matched"]==primary["matched"],"same_truncated_hash":trace["truncated_hash"]==primary["truncated_hash"] && trace["hash_width_bytes"]==primary["hash_width_bytes"],
              "distinct_full_hash":trace["full_hash"]!=primary["full_hash"],"independent_finality_required":true,"original_car_frame_verified":false}));
        }
        rows.push(json!({"candidate":candidate,"classification":"unclassified","correction_authorized":false,
          "slot_index_trace":primary,"cid_index_trace":section,"same_cid_query_keys_in_full_epoch":alternatives}));
    }
    i.recheck()?;
    cid_identity(&file.metadata()?, cid_ref)?;
    cid_identity(&fs::symlink_metadata(path)?, cid_ref)?;
    let result = json!({"schema":"foundation-264266-compact-collision-diagnostic-v1","epoch":epoch,"evidence_sha256":DIAG_SHA,
      "original_comparison":evidence["comparison"],"original_acceptance":evidence["acceptance"],"original_disagreements":evidence["expected_disagreements"],
      "original_comparison_reproduced":true,"candidate_count":rows.len(),"candidates":rows,"collision_search_range":[epoch*432000,(epoch+1)*432000-1],"collision_search_positions":432000,
      "independent_finality_slots":requests,"cid_index":cid_ref,"cid_index_bytes_read":KEYED_BYTES.load(std::sync::atomic::Ordering::Relaxed),"whole_cid_index_hashed":false,
      "small_input_identities":i.seen,"classification":"unclassified","source_qualified":false,"normalization_authorized":false,"correction_authorized":false,
      "replay_admitted":false,"publication_authorized":false,"authenticated_gcs":false,"car_payload_verified":false,"snapshot_or_archive_payload_bytes_read":0});
    unclassified(&result)?;
    Ok(result)
}
fn compact_trace(bytes: &[u8], epoch: u64, slot: u64) -> Result<Value> {
    ensure!(
        bytes.len() >= 25 && &bytes[..8] == b"compiszd" && bytes[24] == 1,
        "trace compact header"
    );
    let header = 12 + le(&bytes[8..12]) as usize;
    let value = le(&bytes[12..20]) as usize;
    let buckets = le(&bytes[20..24]) as usize;
    ensure!(
        value == 36
            && buckets > 0
            && header >= 25
            && header
                .checked_add(buckets * 16)
                .is_some_and(|n| n <= bytes.len()),
        "trace compact layout"
    );
    ensure!(
        (epoch * 432000..(epoch + 1) * 432000).contains(&slot),
        "trace epoch bounds"
    );
    let key = slot.to_le_bytes();
    let bucket = bucket(&key, buckets);
    let directory_offset = header + bucket * 16;
    let d = &bytes[directory_offset..directory_offset + 16];
    let count = le(&d[4..8]) as usize;
    let width = d[8] as usize;
    let offset = le(&d[10..16]) as usize;
    ensure!(
        (1..=8).contains(&width) && d[9] == 0 && count > 0,
        "trace bucket"
    );
    let stride = value + width;
    ensure!(
        offset >= header + buckets * 16
            && offset
                .checked_add(
                    count
                        .checked_mul(stride)
                        .context("trace entries overflow")?
                )
                .is_some_and(|end| end <= bytes.len()),
        "trace bucket bounds"
    );
    let mut preimage = [0u8; 40];
    preimage[..4].copy_from_slice(&d[..4]);
    preimage[32..].copy_from_slice(&key);
    let full_hash = xxh(&preimage);
    let target = full_hash & (u64::MAX >> (64 - width * 8));
    let mut index = 0usize;
    let mut steps = Vec::new();
    let mut matched = Value::Null;
    while index < count {
        ensure!(steps.len() < 64, "trace depth bound");
        let at = offset + index * stride;
        let row = &bytes[at..at + stride];
        let actual = le(&row[..width]);
        steps.push(json!({"tree_index":index,"file_offset":at,"row_hex":hex_bytes(row),"stored_truncated_hash":actual}));
        if actual == target {
            let cid = &row[width..];
            ensure!(
                cid.starts_with(&[1, 0x71, 0x12, 0x20]),
                "trace CID encoding"
            );
            matched = json!({"row_offset":at,"row_hex":hex_bytes(row),"cid_hex":hex_bytes(cid)});
            break;
        }
        index = index
            .checked_mul(2)
            .and_then(|i| i.checked_add(1 + usize::from(actual < target)))
            .context("trace tree overflow")?;
    }
    Ok(
        json!({"query_slot":slot,"key_hex":hex_bytes(&key),"header_hex":hex_bytes(&bytes[..header]),"bucket_count":buckets,"bucket_number":bucket,"bucket_directory_offset":directory_offset,"bucket_descriptor_hex":hex_bytes(d),"hash_width_bytes":width,"hash_preimage_hex":hex_bytes(&preimage),"full_hash":full_hash,"truncated_hash":target,"steps":steps,"matched":matched}),
    )
}
fn cid_trace(file: &File, size: u64, cid: &[u8]) -> Result<Value> {
    ensure!(
        cid.len() == 36 && cid.starts_with(&[1, 0x71, 0x12, 0x20]),
        "trace CID key"
    );
    let p = read_at(file, size, 0, 25)?;
    ensure!(
        &p[..8] == b"compiszd" && p[24] == 1 && le(&p[12..20]) == 9,
        "trace CID header"
    );
    let header = 12 + le(&p[8..12]);
    let buckets = le(&p[20..24]) as usize;
    ensure!(
        header >= 25 && header <= 65536 && buckets > 0 && header + buckets as u64 * 16 <= size,
        "trace CID directory"
    );
    let head = read_at(file, size, 0, header as usize)?;
    ensure!(
        head.windows(b"cid-to-offset-and-size".len())
            .any(|w| w == b"cid-to-offset-and-size"),
        "trace CID kind"
    );
    let bucket = bucket(cid, buckets);
    let directory = header + bucket as u64 * 16;
    let d = read_at(file, size, directory, 16)?;
    let entries = le(&d[4..8]);
    let width = d[8] as usize;
    let offset = le(&d[10..16]);
    let stride = width + 9;
    ensure!(
        (1..=8).contains(&width)
            && d[9] == 0
            && offset >= header + buckets as u64 * 16
            && offset
                .checked_add(
                    entries
                        .checked_mul(stride as u64)
                        .context("trace CID count overflow")?
                )
                .is_some_and(|x| x <= size),
        "trace CID bucket"
    );
    let mut preimage = vec![0; 32];
    preimage[..4].copy_from_slice(&d[..4]);
    preimage.extend_from_slice(cid);
    let full_hash = xxh(&preimage);
    let target = full_hash & (u64::MAX >> (64 - width * 8));
    let mut index = 0;
    let mut steps = Vec::new();
    let mut section = Value::Null;
    while index < entries {
        ensure!(steps.len() < 64, "trace CID depth bound");
        let at = offset + index * stride as u64;
        let row = read_at(file, size, at, stride)?;
        let actual = le(&row[..width]);
        steps.push(json!({"tree_index":index,"file_offset":at,"row_hex":hex_bytes(&row),"stored_truncated_hash":actual}));
        if actual == target {
            let start = le(&row[width..width + 6]);
            let length = le(&row[width + 6..]);
            ensure!(
                start > 0 && length > 0 && start.checked_add(length).is_some(),
                "trace CID section"
            );
            section = json!({"offset":start,"length":length,"end_exclusive":start+length,"matched_row_offset":at});
            break;
        }
        index = index
            .checked_mul(2)
            .and_then(|i| i.checked_add(1 + u64::from(actual < target)))
            .context("trace CID tree overflow")?;
    }
    ensure!(!section.is_null(), "diagnostic CID did not resolve");
    Ok(
        json!({"query_cid_hex":hex_bytes(cid),"index_size":size,"header_hex":hex_bytes(&head),"bucket_count":buckets,"bucket_number":bucket,"bucket_directory_offset":directory,"bucket_descriptor_hex":hex_bytes(&d),"hash_width_bytes":width,"hash_preimage_hex":hex_bytes(&preimage),"full_hash":full_hash,"truncated_hash":target,"steps":steps,"section":section,"whole_index_hashed":false,"payload_read":false}),
    )
}

fn diagnostic_cli() -> Result<()> {
    let a: Vec<_> = std::env::args().skip(1).collect();
    ensure!(a.len() == 2, "expected EPOCH NEW_OUTPUT_JSON");
    let epoch = a[0].parse()?;
    let out = Path::new(&a[1]);
    let parent = out.parent().context("output parent")?;
    ensure!(
        out.is_absolute()
            && parent.canonicalize()? == parent
            && out.extension().is_some_and(|x| x == "json"),
        "canonical output"
    );
    let v = diagnose(epoch)?;
    let mut b = serde_json::to_vec_pretty(&v)?;
    b.push(b'\n');
    ensure!(b.len() < 32 << 20, "bounded evidence");
    let mut f = OpenOptions::new()
        .create_new(true)
        .write(true)
        .mode(0o600)
        .custom_flags(0x20000)
        .open(out)?;
    f.write_all(&b)?;
    f.sync_all()?;
    File::open(parent)?.sync_all()?;
    println!("{} {}", sha(&b), out.display());
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn xxhash_reference_vectors() {
        assert_eq!(xxh(b""), 0xef46db3751d8e999);
        assert_eq!(xxh(b"a"), 0xd24ec4f1a98c6e5b);
        assert_eq!(
            xxh(b"The quick brown fox jumps over the lazy dog"),
            0x0b242d361fda71bc
        );
    }
    #[test]
    fn compiled_pins() {
        assert_eq!(sha(PINS), PIN);
        let v: Value = serde_json::from_slice(PINS).unwrap();
        assert_eq!(v["epochs"]["264"]["new_blocks"], 6300);
        assert_eq!(v["epochs"]["266"]["new_blocks"], 5400);
        assert_eq!(v["source_qualified"], false);
    }
    fn fixture(slot: u64) -> Vec<u8> {
        let mut b = vec![0; 85];
        b[..8].copy_from_slice(b"compiszd");
        b[8..12].copy_from_slice(&13u32.to_le_bytes());
        b[12..20].copy_from_slice(&36u64.to_le_bytes());
        b[20..24].copy_from_slice(&1u32.to_le_bytes());
        b[24] = 1;
        b[29..33].copy_from_slice(&1u32.to_le_bytes());
        b[33] = 8;
        b[35..41].copy_from_slice(&41u64.to_le_bytes()[..6]);
        let mut key = [0; 40];
        key[32..].copy_from_slice(&slot.to_le_bytes());
        b[41..49].copy_from_slice(&xxh(&key).to_le_bytes());
        b[49..53].copy_from_slice(&[1, 0x71, 0x12, 0x20]);
        b
    }
    #[test]
    fn compact_present_and_absent() {
        let b = fixture(114163221);
        assert!(compact(&b, 114163221).unwrap().is_some());
        assert!(compact(&b, 114163220).unwrap().is_none());
    }
    #[test]
    fn malformed_compact_rejected() {
        let b = fixture(1);
        for n in [0, 8, 24, 40, 84] {
            assert!(compact(&b[..n], 1).is_err());
        }
        for (i, x) in [(0, 0), (24, 0), (33, 0), (33, 9), (34, 1), (49, 0)] {
            let mut c = b.clone();
            c[i] = x;
            assert!(compact(&c, 1).is_err());
        }
    }
    #[test]
    fn raw_bounds_and_skip() {
        let mut b = vec![0; 432000 * 12];
        assert_eq!(raw_row(&b, 264, 264 * 432000).unwrap(), (0, 0));
        b[0] = 1;
        assert!(raw_row(&b, 264, 264 * 432000).is_err());
        assert!(raw_row(&b, 264, 263 * 432000).is_err());
        assert!(raw_row(&b[..b.len() - 1], 264, 264 * 432000).is_err());
    }
    fn pages() -> (Value, Value) {
        (
            json!({"jsonrpc":"2.0","id":1,"method":"getBlocks","params":[1,3,{"commitment":"finalized"}]}),
            json!({"jsonrpc":"2.0","id":1,"result":[1,3]}),
        )
    }
    #[test]
    fn exact_public_page() {
        let (q, r) = pages();
        assert_eq!(page(&q, &r, 1, 3).unwrap(), vec![1, 3]);
    }
    #[test]
    fn wrong_commitment_or_id_rejected() {
        let (q, r) = pages();
        let mut c = q.clone();
        c["params"][2]["commitment"] = json!("confirmed");
        assert!(page(&c, &r, 1, 3).is_err());
        let mut c = r;
        c["id"] = json!(2);
        assert!(page(&q, &c, 1, 3).is_err());
    }
    #[test]
    fn duplicate_unsorted_or_outside_slots_rejected() {
        let (q, r) = pages();
        for s in [
            json!([1, 1]),
            json!([3, 1]),
            json!([0, 3]),
            json!([1, 4]),
            json!([true]),
        ] {
            let mut c = r.clone();
            c["result"] = s;
            assert!(page(&q, &c, 1, 3).is_err());
        }
    }
}

#[cfg(test)]
mod diagnostic_tests {
    use super::*;
    #[test]
    fn pinned_actual_nine_disagreements() {
        assert_eq!(sha(DIAG), DIAG_SHA);
        let v: Value = serde_json::from_slice(DIAG).unwrap();
        assert_eq!(
            v["epochs"]["264"]["expected_disagreements"]
                .as_array()
                .unwrap()
                .len(),
            2
        );
        assert_eq!(
            v["epochs"]["266"]["expected_disagreements"]
                .as_array()
                .unwrap()
                .len(),
            7
        );
    }
    #[test]
    fn diagnostic_authorities_fail_closed() {
        let mut v = json!({"classification":"unclassified","whole_cid_index_hashed":false,"source_qualified":false,"normalization_authorized":false,"correction_authorized":false,"replay_admitted":false,"publication_authorized":false,"authenticated_gcs":false,"car_payload_verified":false});
        unclassified(&v).unwrap();
        for k in [
            "source_qualified",
            "normalization_authorized",
            "correction_authorized",
            "replay_admitted",
            "publication_authorized",
            "authenticated_gcs",
            "car_payload_verified",
        ] {
            v[k] = json!(true);
            assert!(unclassified(&v).is_err());
            v[k] = json!(false);
        }
    }
    #[test]
    fn trace_rejects_wrong_epoch_and_truncation() {
        let bytes = vec![0; 85];
        assert!(compact_trace(&bytes, 264, 114136033).is_err());
        assert!(compact_trace(&bytes[..24], 266, 115173324).is_err());
    }
    #[test]
    #[ignore = "requires the exact accepted diagnostic metadata; no indexes"]
    fn genuine_accepted_comparisons_and_closure() -> Result<()> {
        let mut inputs = Inputs::default();
        for epoch in [264, 266] {
            accepted_history(&mut inputs, epoch)?;
        }
        inputs.recheck()
    }
}

const FINALITY_BASIS: &[u8] = include_bytes!(
    "../../../../scripts/horizon_foundation_delivery247_20261124/epoch264266_alternate_native_v2/native-basis.json"
);
const FINALITY_SHA: &str = "e8c5605597d892fc189945516d6eeaf4d57b720284af311c4407b9d3c46d29e5";

fn utc_seconds(timestamp: &str) -> Result<u64> {
    let t = timestamp.strip_suffix("+00:00").context("UTC timestamp")?;
    ensure!(
        t.is_ascii() && (t.len() == 19 || t.len() == 26),
        "UTC timestamp width"
    );
    let digits = |a: usize, b: usize| -> Result<u64> {
        ensure!(
            t[a..b].bytes().all(|x| x.is_ascii_digit()),
            "timestamp digits"
        );
        Ok(t[a..b].parse()?)
    };
    ensure!(
        &t[4..5] == "-"
            && &t[7..8] == "-"
            && &t[10..11] == "T"
            && &t[13..14] == ":"
            && &t[16..17] == ":",
        "UTC delimiters"
    );
    if t.len() == 26 {
        ensure!(&t[19..20] == ".", "timestamp precision");
        digits(20, 26)?;
    }
    let (y, m, d) = (digits(0, 4)?, digits(5, 7)?, digits(8, 10)?);
    let (h, min, sec) = (digits(11, 13)?, digits(14, 16)?, digits(17, 19)?);
    ensure!(
        y >= 1970 && (1..=12).contains(&m) && h < 24 && min < 60 && sec < 60,
        "UTC timestamp fields"
    );
    let leap = |year: u64| u64::from(year % 4 == 0 && (year % 100 != 0 || year % 400 == 0));
    let months = [31, 28 + leap(y), 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
    ensure!(d >= 1 && d <= months[m as usize - 1], "calendar day");
    let days = (1970..y).map(|yr| 365 + leap(yr)).sum::<u64>()
        + months[..m as usize - 1].iter().sum::<u64>()
        + d
        - 1;
    Ok(((days * 24 + h) * 60 + min) * 60 + sec)
}

fn header_hash(s: &str) -> Result<()> {
    const ALPHABET: &[u8] = b"123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz";
    ensure!((32..=44).contains(&s.len()), "base58 block hash length");
    let mut value = [0u8; 32];
    for c in s.bytes() {
        let mut carry = ALPHABET
            .iter()
            .position(|&x| x == c)
            .context("base58 character")?;
        for b in value.iter_mut().rev() {
            carry += usize::from(*b) * 58;
            *b = carry as u8;
            carry >>= 8;
        }
        ensure!(carry == 0, "block hash overflow");
    }
    let leading = value.iter().take_while(|&&n| n == 0).count();
    ensure!(
        leading < 32 && leading == s.bytes().take_while(|&n| n == b'1').count(),
        "32-byte nonzero canonical hash"
    );
    Ok(())
}

fn finality_basis() -> Result<Value> {
    ensure!(
        sha(FINALITY_BASIS) == FINALITY_SHA,
        "compiled finality basis"
    );
    Ok(serde_json::from_slice(FINALITY_BASIS)?)
}
fn encoded(v: &Value) -> Result<Vec<u8>> {
    let mut b = serde_json::to_vec_pretty(v)?;
    b.push(b'\n');
    Ok(b)
}
fn header(slot: u64, epoch: u64, h: &Value) -> Result<()> {
    ensure!(
        h.as_object().context("header")?.len() == 5
            && (h["blockTime"].is_null() || h["blockTime"].is_i64())
            && (epoch * 432000..slot).contains(&num(h, "parentSlot")?)
            && (1..=slot).contains(&num(h, "blockHeight")?)
            && h["blockhash"] != h["previousBlockhash"],
        "header-only earlier parent"
    );
    header_hash(text(h, "blockhash")?)?;
    header_hash(text(h, "previousBlockhash")?)?;
    Ok(())
}
fn metadata(i: &mut Inputs, r: &Value, uid: u32) -> Result<Value> {
    let path = Path::new(text(r, "path")?);
    let m = fs::symlink_metadata(path)?;
    ensure!(
        m.is_file()
            && m.nlink() == 1
            && m.uid() == uid
            && m.gid() == uid
            && m.mode() & 0o7777 == 0o400
            && m.len() <= 2 << 20,
        "closed bounded metadata"
    );
    i.json(r)
}
fn flags(v: &Value, keys: &[&str]) -> Result<()> {
    for key in keys {
        ensure!(v[*key] == false, "authority flag {key}");
    }
    Ok(())
}
fn closed(a: &Value, d: &Value) -> Result<()> {
    ensure!(
        a["invocation_id"] == d["invocation_id"]
            && a["unit"] == d["unit"]
            && a["build"] == d["build"]
            && a["launch"] == d["launch"]
            && a["pid1_success"] == d["pid1_success"]
            && text(d, "pid1_success")?.starts_with("s=")
            && a["physically_drained"] == true
            && d["physically_drained"] == true
            && d["namespace_drained"]
                == json!({"consumers":[],"matching_mounts":[],"namespace_handles":[],"namespace_pids":[]}),
        "exact PID1 invocation and namespace drain"
    );
    flags(
        a,
        &[
            "source_qualified",
            "normalization_authorized",
            "publication_authorized",
            "replay_admitted",
            "authenticated_gcs_checked",
        ],
    )
}
fn prior_diagnostic(i: &mut Inputs, b: &Value, epoch: u64) -> Result<Value> {
    let e = &b["epochs"][epoch.to_string()];
    let c = &e["controls"];
    let build = &e["compiler"];
    let a = metadata(i, &c["accepted"], 0)?;
    let d = metadata(i, &c["drain"], 0)?;
    let ba = metadata(i, &build["accepted"], 0)?;
    let bd = metadata(i, &build["drain"], 0)?;
    closed(&a, &d)?;
    closed(&ba, &bd)?;
    ensure!(
        a["verified_drain"] == c["drain"]
            && ba["verified_drain"] == build["drain"]
            && a["compiler_acceptance"] == build["accepted"]
            && a["artifact"] == ba["artifact"]
            && a["proposal"] == c["packet"]
            && a["original_index_comparison"] == true
            && ba["tests_passed"] == true
            && ba["normal_test_count"] == 11
            && ba["ignored_selected_count"] == 1,
        "exact qualified diagnostic chain"
    );
    let p = metadata(i, &c["packet"], 0)?;
    unclassified(&p)?;
    ensure!(p["epoch"] == epoch, "diagnostic epoch");
    Ok(p)
}
fn collision_pair(row: &Value, p: &Value) -> Result<Value> {
    let gap = num(p, "gap")?;
    let alternate = num(p, "alternate")?;
    let candidate = &row["candidate"];
    let t = &row["slot_index_trace"];
    ensure!(
        candidate["slot"] == gap
            && candidate["raw_present"] == false
            && candidate["raw_offset"] == 0
            && candidate["raw_size"] == 0
            && candidate["compact_present"] == true
            && candidate["compact_cid_hex"] == p["cid"]
            && row["correction_authorized"] == false,
        "exact compact-only query"
    );
    let keys = row["same_cid_query_keys_in_full_epoch"]
        .as_array()
        .context("pair keys")?;
    let mut expected = [gap, alternate];
    expected.sort_unstable();
    ensure!(
        keys.len() == 2
            && keys[0]["query_slot"] == expected[0]
            && keys[1]["query_slot"] == expected[1],
        "exact full-epoch pair"
    );
    for (n, slot) in [gap, alternate].into_iter().enumerate() {
        let k = keys
            .iter()
            .find(|k| k["query_slot"] == slot)
            .context("key")?;
        let trace = &k["trace"];
        ensure!(
            trace["query_slot"] == slot
                && trace["key_hex"] == hex_bytes(&slot.to_le_bytes())
                && trace["full_hash"] == p["hashes"][n]
                && trace["bucket_number"] == p["bucket"]
                && trace["hash_width_bytes"] == 3
                && trace["truncated_hash"] == p["truncated"]
                && num(trace, "full_hash")? & 0xff_ffff == num(p, "truncated")?
                && trace["matched"]["cid_hex"] == p["cid"]
                && trace["matched"]["row_offset"] == p["row"]
                && trace["matched"] == t["matched"]
                && trace["bucket_descriptor_hex"] == t["bucket_descriptor_hex"]
                && trace["steps"] == t["steps"]
                && k["same_bucket_descriptor"] == true
                && k["same_matched_row"] == true
                && k["same_truncated_hash"] == true
                && k["distinct_full_hash"] == (slot != gap)
                && k["raw_present"] == (slot == alternate)
                && k["independent_finality_required"] == true
                && k["original_car_frame_verified"] == false,
            "exact distinct full hashes, shared low24 lookup path"
        );
        if slot == gap {
            ensure!(*trace == *t, "candidate trace");
        } else {
            ensure!(
                trace["hash_preimage_hex"] != t["hash_preimage_hex"]
                    && trace["full_hash"] != t["full_hash"]
                    && k["raw_offset"] == p["raw"][0]
                    && k["raw_size"] == p["raw"][1],
                "real alternate raw range"
            );
        }
    }
    let section = &row["cid_index_trace"]["section"];
    ensure!(
        *section == p["section"]
            && row["cid_index_trace"]["query_cid_hex"] == p["cid"]
            && row["cid_index_trace"]["payload_read"] == false
            && row["cid_index_trace"]["whole_index_hashed"] == false,
        "exact bounded keyed CID section"
    );
    let offset = p["raw"][0].as_u64().context("raw offset")?;
    let size = p["raw"][1].as_u64().context("raw size")?;
    let end = offset.checked_add(size).context("raw overflow")?;
    ensure!(
        size > 0
            && num(section, "offset")? >= offset
            && num(section, "length")? > 0
            && num(section, "offset")?.checked_add(num(section, "length")?) == Some(end)
            && num(section, "end_exclusive")? == end,
        "CID section is the tail of the original alternate raw range"
    );
    Ok(
        json!({"gap":gap,"alternate":alternate,"cid":p["cid"],"hashes":p["hashes"],"bucket":p["bucket"],"truncated":p["truncated"],"row":p["row"],"original_raw":p["raw"],"cid_section":section,"original_car_frame_verified":false}),
    )
}
fn rpc_header_query(id: &str, slot: u64) -> Value {
    json!({"jsonrpc":"2.0","id":id,"method":"getBlock","params":[slot,{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}]})
}
fn candidate_files(
    i: &mut Inputs,
    receipt: &Value,
    root: &str,
    id: &str,
    q: &Value,
) -> Result<Value> {
    let pair = &receipt["records"][id];
    for role in ["request", "response"] {
        ensure!(
            text(&pair[role], "path")? == format!("{root}/{id}.{role}.json"),
            "candidate request path"
        );
    }
    ensure!(
        metadata(i, &pair["request"], 1000)? == *q,
        "exact finalized candidate request"
    );
    let r = metadata(i, &pair["response"], 1000)?;
    ensure!(
        r["jsonrpc"] == "2.0"
            && r["id"] == q["id"]
            && (r.get("result").is_some() != r.get("error").is_some()),
        "candidate response envelope"
    );
    Ok(r)
}
fn owner(
    owner: &Value,
    r: &Value,
    unit: &Value,
    summary: &Value,
    batch: &str,
    schema: &str,
) -> Result<()> {
    ensure!(
        owner["schema"] == schema
            && owner["batch"] == batch
            && owner["report"] == *r
            && owner["invocation_id"] == *unit
            && owner["summary"] == *summary
            && owner["original_pid_drained"] == true
            && owner["cgroup_drained"] == true
            && text(owner, "pid1_success")?.starts_with("s="),
        "actual owner IID, report, PID1 and physical drain"
    );
    Ok(())
}
fn absence(i: &mut Inputs, batch: &str, b: &Value, epoch: u64) -> Result<Value> {
    let m = &b["manifest"];
    let refs = &m["controls"];
    let h = metadata(i, &refs["headers"], 1000)?;
    let x = metadata(i, &refs["headers_drain"], 0)?;
    owner(
        &x,
        &refs["headers"],
        &h["invocation_id"],
        &h["observations"],
        batch,
        "foundation-264266-headers-exit-v1",
    )?;
    ensure!(
        h["schema"] == "foundation-264266-compact-finality-capture-v1"
            && h["batch"] == batch
            && h["epoch"] == epoch
            && h["endpoint"] == "https://api.mainnet-beta.solana.com/"
            && h["invocation_id"] == b["candidate_invocation"],
        "exact accepted candidate capture"
    );
    flags(
        &h,
        &[
            "source_qualified",
            "correction_authorized",
            "replay_admitted",
            "publication_authorized",
            "payload_read",
        ],
    )?;
    let root = Path::new(text(&refs["headers"], "path")?)
        .parent()
        .context("candidate root")?
        .to_str()
        .context("utf8")?;
    let mut result = Vec::new();
    let pairs = m["pairs"].as_object().context("pairs")?;
    ensure!(
        h["records"].as_object().context("records")?.len() == 4 * pairs.len(),
        "exact candidate records"
    );
    for key in pairs.keys() {
        let gap: u64 = key.parse()?;
        let first = (epoch * 432000).max(gap - 128);
        let last = ((epoch + 1) * 432000 - 1).min(gap + 128);
        let tag = format!("window-{gap}");
        let q = json!({"jsonrpc":"2.0","id":tag,"method":"getBlocks","params":[first,last,{"commitment":"finalized"}]});
        let r = candidate_files(i, &h, root, &tag, &q)?;
        let slots = page(&q, &r, first, last)?;
        ensure!(!slots.contains(&gap), "independent finalized absence");
        let left = *slots
            .iter()
            .filter(|n| **n < gap)
            .max()
            .context("previous")?;
        let right = *slots.iter().filter(|n| **n > gap).min().context("next")?;
        let mut headers = BTreeMap::new();
        for slot in [left, gap, right] {
            let id = format!("header-{slot}");
            let r = candidate_files(i, &h, root, &id, &rpc_header_query(&id, slot))?;
            if slot == gap {
                ensure!(
                    r["error"]["code"] == -32009 && r.get("result").is_none(),
                    "missing error needs independent bridge"
                );
            } else {
                header(slot, epoch, &r["result"])?;
                headers.insert(slot, r["result"].clone());
            }
        }
        ensure!(
            headers[&right]["parentSlot"] == left
                && headers[&right]["previousBlockhash"] == headers[&left]["blockhash"]
                && num(&headers[&right], "blockHeight")?
                    == num(&headers[&left], "blockHeight")? + 1,
            "independent consecutive neighbor bridge"
        );
        let expected = json!({"candidate":gap,"page_first":first,"page_last":last,"candidate_in_finalized_page":false,"previous_finalized":left,"next_finalized":right,
            "neighbors_available":true,"neighbor_bridge":true,"candidate_header_returned":false,"candidate_error_code":-32009,"candidate_absence_independently_supported":true,
            "candidate_page_header_conflict":false,"classification":"unclassified","missing_error_alone_is_gap_proof":false,"correction_authorized":false,"source_qualified":false});
        result.push(expected);
    }
    ensure!(
        h["observations"] == json!(result),
        "reproduced full absence summary"
    );
    Ok(json!(result))
}
fn iid(v: &str) -> Result<()> {
    ensure!(
        v.len() == 32
            && v.bytes()
                .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
            && v.bytes().any(|b| b != b'0'),
        "actual invocation"
    );
    Ok(())
}
fn ordinal(i: &mut Inputs, r: &Value, root: &str, n: usize) -> Result<Value> {
    ensure!(
        text(r, "path")? == format!("{root}/{n:02}.json"),
        "fixed ordinal path"
    );
    let d = metadata(i, r, 1000)?;
    let st = fs::symlink_metadata(text(r, "path")?)?;
    ensure!(
        r["identity"]
            == json!([
                st.dev(),
                st.ino(),
                st.len(),
                st.mtime() * 1_000_000_000 + st.mtime_nsec(),
                st.ctime() * 1_000_000_000 + st.ctime_nsec()
            ]),
        "ordinal inode and timestamps"
    );
    Ok(d)
}
fn event_record(
    doc: &Value,
    q: &Value,
    index: usize,
    b: &Value,
    previous: &mut (u64, u64),
    starts: &mut BTreeMap<String, u64>,
) -> Result<Value> {
    let unit = text(doc, "invocation_id")?;
    iid(unit)?;
    ensure!(
        doc["schema"] == "foundation-264266-alternate-finalized-query-v1"
            && doc["release_sha256"] == b["release_sha256"]
            && doc["ordinal"] == index
            && doc["endpoint"] == "https://api.mainnet-beta.solana.com"
            && doc["request"] == *q
            && doc["request_sha256"] == sha(&encoded(q)?),
        "exact ordinal request"
    );
    let raw = text(doc, "response_utf8")?.as_bytes();
    ensure!(!raw.is_empty() && raw.len() <= 8192, "bounded RPC response");
    let reply: Value = serde_json::from_slice(raw)?;
    ensure!(
        reply.as_object().context("response")?.len() == 3
            && reply["jsonrpc"] == "2.0"
            && reply["id"] == q["id"]
            && reply.get("result").is_some(),
        "successful exact response"
    );
    let events = doc["attempts"].as_array().context("events")?;
    ensure!(
        (1..=2).contains(&events.len()),
        "one transient retry maximum"
    );
    for (ix, event) in events.iter().enumerate() {
        let start = num(event, "started_ns")?;
        let end = num(event, "ended_ns")?;
        ensure!(
            event["attempt"] == ix + 1
                && start > 0
                && end >= start
                && (previous.0 == 0
                    || start
                        .checked_sub(previous.0)
                        .is_some_and(|delta| delta >= previous.1.max(4) * 1_000_000_000))
                && utc_seconds(text(event, "started_at")?)?
                    <= utc_seconds(text(event, "ended_at")?)?,
            "actual ordered request timing"
        );
        let first = *starts.entry(unit.to_owned()).or_insert(start);
        ensure!(
            end.checked_sub(first)
                .is_some_and(|delta| delta < 90_000_000_000),
            "per-invocation ninety second bound"
        );
        let delay = if ix + 1 == events.len() {
            ensure!(
                event["status"] == 200
                    && event["response_sha256"] == sha(raw)
                    && event.get("retry").is_none(),
                "successful attempt matches raw reply"
            );
            4
        } else {
            ensure!(
                event.get("response_sha256").is_none(),
                "no false success bytes"
            );
            if event["retry"] == "http" {
                ensure!(
                    matches!(num(event, "status")?, 408 | 429 | 500 | 502 | 503 | 504),
                    "transient HTTP only"
                );
                let delay = num(event, "delay")?;
                ensure!((4..=90).contains(&delay), "bounded Retry-After");
                delay
            } else {
                ensure!(
                    event["retry"] == "transport" && event.get("status").is_none(),
                    "transport retry only"
                );
                4
            }
        };
        *previous = (end, delay);
    }
    Ok(reply["result"].clone())
}
fn alternate_query(slot: u64, parent: u64, part: usize) -> Result<Value> {
    ensure!(part < 3, "three requests per alternate");
    if part == 0 {
        Ok(rpc_header_query(&format!("target-{slot}"), slot))
    } else {
        ensure!((slot - 256..slot).contains(&parent), "bounded real parent");
        if part == 1 {
            Ok(rpc_header_query(&format!("parent-{slot}"), parent))
        } else {
            Ok(
                json!({"jsonrpc":"2.0","id":format!("page-{slot}"),"method":"getBlocks","params":[parent.min(slot-4),slot+4,{"commitment":"finalized"}]}),
            )
        }
    }
}
fn alternate_edge(epoch: u64, gap: u64, slot: u64, rows: &[Value]) -> Result<Value> {
    ensure!(rows.len() == 3, "alternate triplet");
    let h = &rows[0];
    let p = &rows[1];
    let parent = num(h, "parentSlot")?;
    header(slot, epoch, h)?;
    header(parent, epoch, p)?;
    ensure!(
        (slot - 256..slot).contains(&parent)
            && h["previousBlockhash"] == p["blockhash"]
            && num(h, "blockHeight")? == num(p, "blockHeight")? + 1,
        "alternate parent and height bridge"
    );
    let entries = rows[2]
        .as_array()
        .context("page")?
        .iter()
        .map(|v| v.as_u64().context("slot"))
        .collect::<Result<Vec<_>>>()?;
    ensure!(
        entries.windows(2).all(|w| w[0] < w[1])
            && entries
                .iter()
                .all(|s| (parent.min(slot - 4)..=slot + 4).contains(s))
            && entries.windows(2).any(|w| w == [parent, slot]),
        "consecutive parent and alternate in finalized page"
    );
    Ok(
        json!({"candidate":gap,"slot":slot,"parent":parent,"block_height":h["blockHeight"],"blockhash":h["blockhash"],"parent_blockhash":p["blockhash"],"page":rows[2],"bridge":true,"finalized_alternate_present":true}),
    )
}

fn recovered_policy(h: &Value, c: &Value, o: &Value, f: &Value, policy: &Value, manifest: &Value) -> Result<()> {
    let old = text(policy, "original_invocation")?;
    let new = text(c, "invocation_id")?;
    iid(new)?;
    ensure!(new != old && h["invocation_id"] == old, "collector and failed capture are distinct");
    ensure!(f["schema"] == "foundation-264266-alternate-headers-serialization-failed-drain-v1"
        && f["invocation_id"] == old && f["exit_code"] == 1 && f["accepted"] == false
        && f["physically_drained"] == true && f["no_more_requests"] == true
        && f["pairs_key_type_mismatch"] == true && f["byte_reassembly_equal"] == true,
        "original capture remains a drained failure");
    ensure!(c["schema"] == "foundation-264-alternate-recovered-capture-v2"
        && c["unit"] == policy["unit"] && c["boot"] == policy["boot"]
        && c["original_invocation"] == old && c["old_exit_code"] == 1
        && c["old_capture_success"] == false && c["old_bytes_unchanged"] == true
        && c["reconstructed_bytes_equal"] == true && c["rpc_requests"] == 0
        && c["payload_bytes_read"] == 0 && c["actor_sha256"] == manifest["actor_sha256"]
        && c["failed_capture"] == policy["references"]["failed-drain.json"]
        && c["retrieval"] == policy["references"]["retrieval.json"]
        && c["records"] == h["records"] && c["summary"] == h["summary"]
        && c["ledger"] == f["ledger"], "exact new read-only collector proof");
    flags(c, &["source_qualified", "replay_admitted", "publication_authorized", "correction_authorized"])?;
    ensure!(o["schema"] == "foundation-264-alternate-collector-exit-v2"
        && o["unit"] == policy["unit"] && o["batch"] == "264"
        && o["invocation_id"] == new && o["original_invocation"] == old
        && o["collector_pid_drained"] == true && o["cgroup_drained"] == true
        && o["original_capture_accepted"] == false && o["original_capture_exit_code"] == 1
        && o["failed_capture"] == c["failed_capture"] && o["retrieval"] == c["retrieval"]
        && o["summary"] == h["summary"] && text(o, "pid1_success")?.starts_with("s="),
        "new successful collector only; never promotes original exit");
    flags(o, &["source_qualified", "replay_admitted", "publication_authorized"])?;
    Ok(())
}
fn recovery_owner(i: &mut Inputs, h: &Value, plan: &Value) -> Result<()> {
    let basis = finality_basis()?;
    let recovery = &basis["recovery264"];
    let policy = &recovery["policy"];
    let refs = &policy["references"];
    ensure!(plan["alternate"] == refs["retrieval.json"]
        && text(&plan["owner"], "path")? == text(policy, "collector_owner")?
        && text(&plan["collection"], "path")? == format!("{}/output/collection.json", text(policy, "kit")?)
        && plan["prior_owners"] == json!([]), "exact recovery proof paths");
    let f = metadata(i, &refs["failed-drain.json"], 0)?;
    let e = metadata(i, &refs["exit.json"], 0)?;
    let l = metadata(i, &refs["launch.json"], 0)?;
    let a = metadata(i, &refs["admission.json"], 0)?;
    let c = metadata(i, &plan["collection"], 0)?;
    let o = metadata(i, &plan["owner"], 0)?;
    recovered_policy(h, &c, &o, &f, policy, &recovery["manifest"])?;
    ensure!(f["failure"] == refs["exit.json"] && f["launch"] == refs["launch.json"]
        && f["admission"] == refs["admission.json"] && l["admission"] == refs["admission.json"]
        && e["launch"] == refs["launch.json"] && e["exit"] == 1 && e["stdout"] == ""
        && text(&e, "stderr")?.contains("assert docs[-1]==doc and len(docs)==n+1")
        && text(&e, "stderr")?.ends_with("AssertionError\n")
        && l["owner"]["Id"] == policy["original_unit"]
        && l["owner"]["InvocationID"] == policy["original_invocation"]
        && text(&l["owner"], "MainPID")? == num(policy, "original_pid")?.to_string()
        && l["start_ticks"] == policy["original_ticks"]
        && f["actor"] == a["source"] && f["actor"]["sha256"] == policy["original_actor_sha256"]
        && f["retrieval"] == refs["retrieval.json"] && f["release_sha256"] == policy["original_release"],
        "entire failed original owner chain");
    let scans = f["checks"].as_array().context("two original physical scans")?;
    ensure!(scans.len() == 2, "two original scans");
    for scan in scans {
        ensure!(scan["cgroup_absent"] == true && scan["missing_pid"] == policy["original_pid"]
            && scan["scan"] == json!({"consumers":[],"matching_mounts":[],"namespace_handles":[],"namespace_pids":[]})
            && scan["properties"]["InvocationID"] == policy["original_invocation"]
            && scan["properties"]["ExecMainStatus"] == "1"
            && scan["properties"]["ActiveState"] == "failed"
            && scan["properties"]["MainPID"] == "0" && scan["properties"]["ControlGroup"] == "",
            "failed capture original process and namespace drained");
    }
    let events = f["pid1"].as_array().context("actual failed PID1 events")?;
    ensure!(events.len() == 2, "two failure PID1 events");
    for event in events {
        ensure!(event["_PID"] == "1" && event["_UID"] == "0" && event["_BOOT_ID"] == policy["boot"]
            && event["UNIT"] == policy["original_unit"] && event["INVOCATION_ID"] == policy["original_invocation"]
            && text(event, "__CURSOR")?.starts_with("s=") && !text(event, "MESSAGE")?.ends_with("Deactivated successfully."),
            "original IID never claimed successful");
    }
    ensure!(events[0]["EXIT_STATUS"] == "1" && events[1]["UNIT_RESULT"] == "exit-code", "failed PID1 status");
    ensure!(o["report"] == plan["collection"] && c["release_sha256"] == recovery["release_sha256"], "bound new collector");
    let new_launch = metadata(i, &o["launch"], 0)?;
    let new_exit = metadata(i, &o["exit"], 0)?;
    let admission = metadata(i, &c["admission"], 0)?;
    let permit = metadata(i, &c["permit"], 0)?;
    ensure!(new_exit["exit"] == 0 && new_exit["launch"] == o["launch"]
        && new_exit["report"] == plan["collection"] && new_launch["admission"] == c["admission"]
        && new_launch["owner"]["Id"] == policy["unit"] && new_launch["owner"]["InvocationID"] == c["invocation_id"]
        && admission["schema"] == "foundation-264-alternate-collector-admission-v2"
        && admission["unit"] == policy["unit"] && admission["release_sha256"] == recovery["release_sha256"]
        && permit["schema"] == "foundation-264-alternate-collector-permit-v2"
        && permit["invocation_id"] == c["invocation_id"] && permit["unit"] == policy["unit"]
        && permit["admission_sha256"] == c["admission"]["sha256"]
        && text(&new_launch["owner"], "MainPID")? == num(&permit, "pid")?.to_string()
        && new_launch["start_ticks"] == permit["ticks"], "new actual collector admission, launch and exit");
    let proof = &o["pid1_event"];
    ensure!(proof["_PID"] == "1" && proof["_UID"] == "0" && proof["_BOOT_ID"] == policy["boot"]
        && proof["UNIT"] == policy["unit"] && proof["INVOCATION_ID"] == c["invocation_id"]
        && proof["__CURSOR"] == o["pid1_success"] && text(proof, "MESSAGE")?.ends_with("Deactivated successfully.")
        && o["namespace_drained"] == json!({"consumers":[],"matching_mounts":[],"namespace_handles":[],"namespace_pids":[]}),
        "independent successful collector PID1 and physical namespace closure");
    Ok(())
}

fn alternate(i: &mut Inputs, batch: &str, b: &Value, plan: &Value, epoch: u64) -> Result<Value> {
    let m = &b["manifest"];
    let root = text(m, "root")?;
    let r = &plan["alternate"];
    ensure!(
        text(r, "path")? == format!("{root}/retrieval.json"),
        "fixed alternate retrieval"
    );
    let dir = fs::symlink_metadata(root)?;
    ensure!(
        dir.is_dir() && dir.uid() == 1000 && dir.gid() == 1000 && dir.mode() & 0o7777 == 0o700,
        "private alternate evidence directory"
    );
    let h = metadata(i, r, 1000)?;
    if batch == "264" {
        recovery_owner(i, &h, plan)?;
    } else {
        ensure!(text(&plan["owner"], "path")? == format!("/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/{batch}-alternate-finality-owner-dec13-v2/drain.json"), "exact V2 owner path");
        let x = metadata(i, &plan["owner"], 0)?;
        owner(&x, r, &h["invocation_id"], &h["summary"], batch, "foundation-264266-alternate-headers-exit-v2")?;
    }
    ensure!(
        h["schema"] == "foundation-264266-alternate-finality-headers-v1"
            && h["batch"] == batch
            && h["epoch"] == epoch
            && h["pairs"] == m["pairs"]
            && h["controls"] == m["controls"]
            && h["release_sha256"] == b["release_sha256"]
            && h["actor_sha256"] == m["actor_sha256"]
            && h["endpoint"] == m["endpoint"]
            && h["directory"] == json!([dir.dev(), dir.ino()])
            && h["classification"] == "unclassified",
        "exact alternate receipt and actor"
    );
    flags(
        &h,
        &[
            "source_qualified",
            "correction_authorized",
            "publication_authorized",
            "replay_admitted",
            "payload_read",
        ],
    )?;
    let begin = utc_seconds(text(&h, "started_at")?)?;
    let finish = utc_seconds(text(&h, "captured_at")?)?;
    ensure!(
        finish.checked_sub(begin).is_some_and(|delta| delta <= 90),
        "capture wall time"
    );
    let unit = text(&h, "invocation_id")?;
    iid(unit)?;
    let files = h["records"].as_array().context("records")?;
    let count = num(m, "requests")? as usize;
    ensure!(
        files.len() == count && fs::read_dir(root)?.count() == count + 1,
        "exact record set"
    );
    let retained = if h["continuation"].is_null() {
        0
    } else {
        let c = &h["continuation"];
        let old = text(c, "previous_invocation")?;
        iid(old)?;
        let n = num(c, "retained")? as usize;
        ensure!(old != unit && n <= count, "distinct resumed invocation");
        let ledger = json!({"directory":h["directory"],"files":&files[..n]});
        let prefix =
            json!({"release_sha256":b["release_sha256"],"prior_invocation":old,"retained":ledger});
        ensure!(
            c["prefix_sha256"] == sha(&encoded(&prefix)?),
            "exact owner-approved retained prefix"
        );
        n
    };
    let mut calls = Vec::<String>::new();
    let mut starts = BTreeMap::new();
    let mut previous = (0, 4);
    let mut summaries = Vec::new();
    let slots = m["slots"].as_array().context("slots")?;
    for (n, s) in slots.iter().enumerate() {
        let slot = s.as_u64().context("alternate")?;
        let mut parent = 0;
        let mut rows = Vec::new();
        let (gap, _) = m["pairs"]
            .as_object()
            .context("pairs")?
            .iter()
            .find(|(_, v)| **v == slot)
            .context("gap")?;
        for part in 0..3 {
            let ix = n * 3 + part;
            let doc = ordinal(i, &files[ix], root, ix)?;
            let iid = text(&doc, "invocation_id")?;
            ensure!(
                (ix >= retained) == (iid == unit),
                "exact preserved invocation prefix"
            );
            if calls.last().map(String::as_str) != Some(iid) {
                ensure!(!calls.iter().any(|old| old == iid), "no reused invocation");
                calls.push(iid.to_owned());
            }
            let q = alternate_query(slot, parent, part)?;
            let response = event_record(&doc, &q, ix, b, &mut previous, &mut starts)?;
            if part == 0 {
                parent = num(&response, "parentSlot")?;
            }
            rows.push(response);
        }
        let edge = alternate_edge(epoch, gap.parse()?, slot, &rows)?;
        if let Some(prev) = summaries.last() {
            let prev: &Value = prev;
            let ds = slot - num(prev, "slot")?;
            let dh = num(&edge, "block_height")?
                .checked_sub(num(prev, "block_height")?)
                .context("height regression")?;
            ensure!(dh > 0 && dh <= ds, "monotone finalized heights");
        }
        summaries.push(edge);
    }
    ensure!(
        h["summary"] == json!(summaries) && h["invocation_order"] == json!(calls),
        "entire alternate summary and invocations"
    );
    let prior = plan["prior_owners"]
        .as_array()
        .context("prior owner drains")?;
    let older: Vec<_> = calls.iter().filter(|call| call.as_str() != unit).collect();
    ensure!(
        prior.len() == older.len(),
        "every retained invocation needs closed owner proof"
    );
    for (reference, old) in prior.iter().zip(older) {
        let d = metadata(i, reference, 0)?;
        ensure!(
            d["schema"] == "foundation-264266-alternate-partial-exit-v1"
                && d["batch"] == batch
                && d["invocation_id"] == *old
                && d["original_pid_drained"] == true
                && d["cgroup_drained"] == true
                && text(&d, "pid1_event")?.starts_with("s=")
                && d["release_sha256"] == b["release_sha256"],
            "owner closed each earlier partial invocation"
        );
    }
    ensure!(
        stamp(&dir) == stamp(&fs::symlink_metadata(root)?),
        "alternate directory unchanged"
    );
    Ok(
        json!({"retrieval":r,"owner":plan["owner"],"collection":plan["collection"],"prior_owners":prior,"summary":summaries,"invocations":calls}),
    )
}
fn finality(epoch: u64, plan: &Value) -> Result<Value> {
    ensure!(
        matches!(epoch, 264 | 266)
            && plan["schema"] == "foundation-264266-alternate-native-plan-v2"
            && plan["epoch"] == epoch,
        "exact finality scope"
    );
    let b = finality_basis()?;
    let basis = &b["epochs"][epoch.to_string()];
    let mut i = Inputs::default();
    let accepted = prior_diagnostic(&mut i, &b, epoch)?;
    ensure!(
        KEYED_BYTES.load(std::sync::atomic::Ordering::Relaxed) == 0,
        "one independent epoch per process"
    );
    let actual = diagnose(epoch)?;
    ensure!(
        actual == accepted,
        "entire original indexed diagnosis reproduced unchanged"
    );
    let required: Vec<&str> = if epoch == 264 {
        vec!["264"]
    } else {
        vec!["266a", "266b"]
    };
    ensure!(
        plan["batches"]
            .as_object()
            .context("plan batches")?
            .keys()
            .map(String::as_str)
            .eq(required.iter().copied()),
        "exact batch set"
    );
    let mut proofs = BTreeMap::new();
    let mut absence_slots = BTreeSet::new();
    let mut alternates = BTreeMap::new();
    for batch in required {
        let bb = &b["batches"][batch];
        let absent = absence(&mut i, batch, bb, epoch)?;
        for row in absent.as_array().context("absences")? {
            ensure!(
                absence_slots.insert(num(row, "candidate")?),
                "unique absence"
            );
        }
        let alt = alternate(&mut i, batch, bb, &plan["batches"][batch], epoch)?;
        for row in alt["summary"].as_array().context("alternates")? {
            ensure!(
                alternates
                    .insert(num(row, "candidate")?, row.clone())
                    .is_none(),
                "unique alternate"
            );
        }
        proofs.insert(batch, json!({"absence":absent,"alternate":alt}));
    }
    let pairs = basis["pairs"].as_array().context("compiled pairs")?;
    let rows = accepted["candidates"].as_array().context("candidates")?;
    ensure!(
        pairs.len() == rows.len()
            && pairs.len() == absence_slots.len()
            && pairs.len() == alternates.len(),
        "complete paired proof"
    );
    let mut exclusions = Vec::new();
    for (row, p) in rows.iter().zip(pairs) {
        let gap = num(p, "gap")?;
        ensure!(
            absence_slots.contains(&gap)
                && alternates.get(&gap).context("independent alternate")?["slot"] == p["alternate"],
            "independent facts join exact pair"
        );
        exclusions.push(collision_pair(row, p)?);
    }
    let original = i.json(&accepted["original_comparison"])?;
    ensure!(
        original["disagreements"] == accepted["original_disagreements"],
        "exact original comparison disagreement set"
    );
    let pins: Value = serde_json::from_slice(PINS)?;
    let scope = &pins["epochs"][epoch.to_string()];
    let raw = i.bytes(&scope["raw"])?;
    let compact_bytes = i.bytes(&scope["compact"])?;
    let first = num(scope, "first")?;
    let last = num(scope, "last")?;
    let mut count = 0;
    for slot in first..=last {
        let (_, size) = raw_row(&raw, epoch, slot)?;
        let found = compact(&compact_bytes, slot)?.is_some();
        if absence_slots.contains(&slot) {
            ensure!(size == 0 && found, "exact read-only collision exclusion");
        } else {
            ensure!(
                (size > 0) == found,
                "unreviewed original raw/compact discrepancy at {slot}"
            );
        }
        count += u64::from(size > 0);
    }
    i.recheck()?;
    Ok(
        json!({"schema":"foundation-264266-alternate-finality-proof-v2","epoch":epoch,"basis_sha256":FINALITY_SHA,
        "diagnostic":basis["controls"]["packet"],"diagnostic_reproduced_exactly":true,"original_comparison":accepted["original_comparison"],
        "original_disagreements":accepted["original_disagreements"],"exclusions":exclusions,"independent_finality":proofs,
        "first":first,"last":last,"positions_rechecked":last-first+1,"produced_positions":count,"original_index_mutated":false,
        "classification":"exact-truncated-slot-hash-collision","source_qualified":false,"correction_authorized":false,"normalization_authorized":false,
        "replay_admitted":false,"publication_authorized":false,"authenticated_gcs":false,"car_payload_verified":false,"snapshot_or_archive_payload_bytes_read":0,
        "source_refs":i.seen,"plan":plan}),
    )
}
fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    ensure!(args.len() == 4, "EPOCH PLAN_PATH PLAN_SHA NEW_OUTPUT_JSON");
    let epoch: u64 = args[0].parse()?;
    let mut inputs = Inputs::default();
    let reference = json!({"path":args[1],"sha256":args[2]});
    let path = Path::new(&args[1]);
    let m = fs::symlink_metadata(path)?;
    ensure!(
        m.uid() == 0 && m.gid() == 0 && m.is_file() && m.nlink() == 1 && m.mode() & 0o7777 == 0o444,
        "sealed root specification"
    );
    let spec = inputs.json(&reference)?;
    ensure!(
        spec["schema"] == "foundation-264266-alternate-compare-spec-v1"
            && spec["mode"] == epoch.to_string(),
        "admitted exact epoch specification"
    );
    let plan = spec["finality_plans"][epoch.to_string()].clone();
    let mut result = finality(epoch, &plan)?;
    inputs.recheck()?;
    result["plan_reference"] = reference;
    let out = Path::new(&args[3]);
    let parent = out.parent().context("output parent")?;
    ensure!(
        out.is_absolute()
            && parent.canonicalize()? == parent
            && out.extension().is_some_and(|v| v == "json"),
        "canonical new output"
    );
    let raw = encoded(&result)?;
    ensure!(raw.len() < 4 << 20, "bounded evidence");
    let mut f = OpenOptions::new()
        .create_new(true)
        .write(true)
        .mode(0o600)
        .custom_flags(0x20000)
        .open(out)?;
    f.write_all(&raw)?;
    f.sync_all()?;
    File::open(parent)?.sync_all()?;
    println!("{} {}", sha(&raw), out.display());
    Ok(())
}
#[cfg(test)]
mod finality_tests {
    use super::*;
    const A: &str = "FdYmqj2w3cC2f5H7CyFMhGpawiyCrTLkmN8oNPMRnj3B";
    const B: &str = "QcJh8eLDqRcuXa5mfzmRyFqSGz6PCkfDg3bab4BojXD";
    const C: &str = "6GwqmWma5jX2AKCTGZq1XP4GZrwro42gj4DuykYCsN12";
    fn synthetic(p: &Value) -> Value {
        let gap = num(p, "gap").unwrap();
        let alternate = num(p, "alternate").unwrap();
        let trace = |slot: u64, n: usize| {
            json!({"query_slot":slot,"key_hex":hex_bytes(&slot.to_le_bytes()),"full_hash":p["hashes"][n],"hash_preimage_hex":format!("preimage-{slot}"),
            "bucket_number":p["bucket"],"hash_width_bytes":3,"truncated_hash":p["truncated"],"bucket_descriptor_hex":"same",
            "matched":{"cid_hex":p["cid"],"row_offset":p["row"]},"steps":[{"same":"path"}]})
        };
        let primary = trace(gap, 0);
        let mut keys = Vec::new();
        for (n, slot) in [gap, alternate].into_iter().enumerate() {
            keys.push(json!({"query_slot":slot,"trace":trace(slot,n),"same_bucket_descriptor":true,"same_matched_row":true,"same_truncated_hash":true,
            "distinct_full_hash":slot!=gap,"raw_present":slot==alternate,"raw_offset":if slot==gap{json!(0)}else{p["raw"][0].clone()},
            "raw_size":if slot==gap{json!(0)}else{p["raw"][1].clone()},"independent_finality_required":true,"original_car_frame_verified":false}));
        }
        keys.sort_by_key(|v| num(v, "query_slot").unwrap());
        json!({"candidate":{"slot":gap,"raw_present":false,"raw_offset":0,"raw_size":0,"compact_present":true,"compact_cid_hex":p["cid"]},"correction_authorized":false,
            "slot_index_trace":primary,"same_cid_query_keys_in_full_epoch":keys,"cid_index_trace":{"section":p["section"],"query_cid_hex":p["cid"],"payload_read":false,"whole_index_hashed":false}})
    }
    #[test]
    fn compiled_nine_exact_pairs() {
        let b = finality_basis().unwrap();
        assert_eq!(b["epochs"]["264"]["pairs"].as_array().unwrap().len(), 2);
        assert_eq!(b["epochs"]["266"]["pairs"].as_array().unwrap().len(), 7);
        for epoch in [264, 266] {
            for p in b["epochs"][epoch.to_string()]["pairs"].as_array().unwrap() {
                collision_pair(&synthetic(p), p).unwrap();
            }
        }
        assert_eq!(b["batches"]["264"]["manifest"]["requests"], 6);
        assert_eq!(b["batches"]["266a"]["manifest"]["requests"], 12);
        assert_eq!(b["batches"]["266b"]["manifest"]["requests"], 9);
    }
    #[test]
    fn collision_policy_rejects_widened_or_changed_pair() {
        let b = finality_basis().unwrap();
        let p = &b["epochs"]["264"]["pairs"][0];
        let original = synthetic(p);
        for (field, value) in [
            ("raw_present", json!(true)),
            ("compact_cid_hex", json!("foreign")),
            ("slot", json!(0)),
        ] {
            let mut bad = original.clone();
            bad["candidate"][field] = value;
            assert!(collision_pair(&bad, p).is_err());
        }
        let mut bad = original.clone();
        bad["same_cid_query_keys_in_full_epoch"]
            .as_array_mut()
            .unwrap()
            .pop();
        assert!(collision_pair(&bad, p).is_err());
        for field in ["bucket_number", "full_hash", "truncated_hash", "key_hex"] {
            let mut bad = original.clone();
            bad["same_cid_query_keys_in_full_epoch"][1]["trace"][field] = json!(0);
            assert!(collision_pair(&bad, p).is_err());
        }
        let mut bad = original;
        bad["cid_index_trace"]["section"]["end_exclusive"] = json!(0);
        assert!(collision_pair(&bad, p).is_err());
    }
    #[test]
    fn finalized_alternate_requires_real_parent_and_page() {
        let slot = 114096100;
        let child = json!({"blockhash":A,"previousBlockhash":B,"parentSlot":slot-2,"blockHeight":900,"blockTime":1});
        let parent = json!({"blockhash":B,"previousBlockhash":C,"parentSlot":slot-3,"blockHeight":899,"blockTime":1});
        let rows = vec![
            child,
            parent,
            json!([slot - 4, slot - 3, slot - 2, slot, slot + 1]),
        ];
        alternate_edge(264, 114158848, slot, &rows).unwrap();
        let mut bad = rows.clone();
        bad[2] = json!([slot - 2, slot - 1, slot]);
        assert!(alternate_edge(264, 114158848, slot, &bad).is_err());
        let mut bad = rows.clone();
        bad[1]["blockhash"] = json!(C);
        assert!(alternate_edge(264, 114158848, slot, &bad).is_err());
        let mut bad = rows;
        bad[1]["blockHeight"] = json!(898);
        assert!(alternate_edge(264, 114158848, slot, &bad).is_err());
        assert!(header_hash(&"1".repeat(32)).is_err());
    }
    #[test]
    fn request_scope_never_fetches_payload() {
        let q = alternate_query(114096100, 114096099, 1).unwrap();
        assert_eq!(q["params"][1]["transactionDetails"], "none");
        assert_eq!(q["params"][1]["rewards"], false);
        assert!(alternate_query(114096100, 114096100 - 257, 2).is_err());
        assert!(alternate_query(114096100, 114096100, 1).is_err());
        assert!(alternate_query(114096100, 0, 3).is_err());
    }
    #[test]
    fn owner_pid1_and_physical_drain_are_required() {
        let reference = json!({"path":"/exact/retrieval.json","sha256":"a".repeat(64)});
        let unit = json!("b".repeat(32));
        let summary = json!([]);
        let value = json!({"schema":"exact-schema","batch":"264","report":reference,"invocation_id":unit,"summary":summary,"pid1_success":"s=actual","original_pid_drained":true,"cgroup_drained":true});
        owner(&value, &reference, &unit, &summary, "264", "exact-schema").unwrap();
        for key in [
            "original_pid_drained",
            "cgroup_drained",
            "pid1_success",
            "invocation_id",
            "report",
        ] {
            let mut bad = value.clone();
            bad[key] = Value::Null;
            assert!(owner(&bad, &reference, &unit, &summary, "264", "exact-schema").is_err());
        }
    }
    #[test]
    fn actual_attempt_bytes_spacing_and_retry_after() {
        let b = finality_basis().unwrap();
        let batch = &b["batches"]["264"];
        let q = alternate_query(114096100, 0, 0).unwrap();
        let reply = json!({"jsonrpc":"2.0","id":q["id"],"result":{}});
        let raw = String::from_utf8(encoded(&reply).unwrap()).unwrap();
        let doc = json!({"schema":"foundation-264266-alternate-finalized-query-v1","release_sha256":batch["release_sha256"],"ordinal":0,"endpoint":"https://api.mainnet-beta.solana.com","request":q,
            "request_sha256":sha(&encoded(&q).unwrap()),"invocation_id":"a".repeat(32),"response_utf8":raw,"attempts":[{"attempt":1,"started_ns":10_000_000_000u64,"ended_ns":10_000_000_100u64,
             "started_at":"2026-12-13T22:00:00+00:00","ended_at":"2026-12-13T22:00:00+00:00","status":200,"response_sha256":sha(raw.as_bytes())}]});
        event_record(&doc, &q, 0, batch, &mut (0, 4), &mut BTreeMap::new()).unwrap();
        assert!(
            event_record(
                &doc,
                &q,
                0,
                batch,
                &mut (9_000_000_000, 4),
                &mut BTreeMap::new()
            )
            .is_err()
        );
        let mut bad = doc.clone();
        bad["attempts"][0]["response_sha256"] = json!("0".repeat(64));
        assert!(event_record(&bad, &q, 0, batch, &mut (0, 4), &mut BTreeMap::new()).is_err());
        let mut bad = doc;
        bad["request"]["params"][1]["transactionDetails"] = json!("full");
        assert!(event_record(&bad, &q, 0, batch, &mut (0, 4), &mut BTreeMap::new()).is_err());
    }
    #[test]
    #[ignore = "exact approved closed metadata only; never reads indexes"]
    fn genuine_diagnostic_and_candidate_metadata() {
        let b = finality_basis().unwrap();
        let mut i = Inputs::default();
        for epoch in [264, 266] {
            let p = prior_diagnostic(&mut i, &b, epoch).unwrap();
            let rows = p["candidates"].as_array().unwrap();
            let expected = b["epochs"][epoch.to_string()]["pairs"].as_array().unwrap();
            for (row, pair) in rows.iter().zip(expected) {
                collision_pair(row, pair).unwrap();
            }
        }
        for (batch, epoch) in [("264", 264), ("266a", 266), ("266b", 266)] {
            absence(&mut i, batch, &b["batches"][batch], epoch).unwrap();
        }
        i.recheck().unwrap();
    }
}

#[cfg(test)]
mod recovery_tests {
    use super::*;
    fn fixture() -> (Value,Value,Value,Value,Value,Value) {
        let b=finality_basis().unwrap();let p=b["recovery264"]["policy"].clone();let m=b["recovery264"]["manifest"].clone();
        let old=p["original_invocation"].clone();let new="ec".repeat(16);
        let h=json!({"invocation_id":old,"records":[1,2,3,4,5,6],"summary":[1,2]});
        let f=json!({"schema":"foundation-264266-alternate-headers-serialization-failed-drain-v1","invocation_id":old,
            "exit_code":1,"accepted":false,"physically_drained":true,"no_more_requests":true,
            "pairs_key_type_mismatch":true,"byte_reassembly_equal":true,"ledger":{"files":[1,2,3,4,5,6,7]}});
        let c=json!({"schema":"foundation-264-alternate-recovered-capture-v2","unit":p["unit"],"boot":p["boot"],
            "invocation_id":new,"original_invocation":old,"old_exit_code":1,"old_capture_success":false,
            "old_bytes_unchanged":true,"reconstructed_bytes_equal":true,"rpc_requests":0,"payload_bytes_read":0,
            "actor_sha256":m["actor_sha256"],"failed_capture":p["references"]["failed-drain.json"],
            "retrieval":p["references"]["retrieval.json"],"records":h["records"],"summary":h["summary"],"ledger":f["ledger"],
            "source_qualified":false,"replay_admitted":false,"publication_authorized":false,"correction_authorized":false});
        let o=json!({"schema":"foundation-264-alternate-collector-exit-v2","unit":p["unit"],"batch":"264",
            "invocation_id":new,"original_invocation":old,"collector_pid_drained":true,"cgroup_drained":true,
            "original_capture_accepted":false,"original_capture_exit_code":1,"failed_capture":c["failed_capture"],
            "retrieval":c["retrieval"],"summary":h["summary"],"pid1_success":"s=new-collector",
            "source_qualified":false,"replay_admitted":false,"publication_authorized":false});
        (h,c,o,f,p,m)
    }
    #[test]
    fn recovered_capture_requires_distinct_collector_and_failed_old_exit() {
        let (h,c,o,f,p,m)=fixture();recovered_policy(&h,&c,&o,&f,&p,&m).unwrap();
        for key in ["exit_code","accepted","invocation_id","physically_drained"] {
            let mut bad=f.clone();bad[key]=Value::Null;assert!(recovered_policy(&h,&c,&o,&bad,&p,&m).is_err());
        }
        let mut bad=c.clone();bad["invocation_id"]=p["original_invocation"].clone();
        assert!(recovered_policy(&h,&bad,&o,&f,&p,&m).is_err());
        let mut bad=o.clone();bad["original_capture_accepted"]=json!(true);
        assert!(recovered_policy(&h,&c,&bad,&f,&p,&m).is_err());
    }
    #[test]
    fn recovered_capture_rejects_missing_proof_flags_and_references() {
        let (h,c,o,f,p,m)=fixture();
        for key in ["failed_capture","retrieval","records","summary","ledger","actor_sha256","rpc_requests","old_bytes_unchanged","reconstructed_bytes_equal","source_qualified"] {
            let mut bad=c.clone();bad[key]=Value::Null;assert!(recovered_policy(&h,&bad,&o,&f,&p,&m).is_err(),"{key}");
        }
        for key in ["collector_pid_drained","cgroup_drained","pid1_success","invocation_id","original_capture_exit_code"] {
            let mut bad=o.clone();bad[key]=Value::Null;assert!(recovered_policy(&h,&c,&bad,&f,&p,&m).is_err(),"{key}");
        }
    }
    #[test]
    fn v2_manifests_bind_exact_new_actor_and_paths() {
        let b=finality_basis().unwrap();
        for batch in ["266a","266b"] {
            let m=&b["batches"][batch]["manifest"];
            assert!(text(m,"root").unwrap().ends_with("-dec13-v2"));
            assert_eq!(m["actor_sha256"],"a038b33f3193e69dac34709801741e5a3e9cca0afbbb70cebc3c664e3fe11c07");
            assert!(m["pairs"].as_object().unwrap().keys().all(|k|k.parse::<u64>().is_ok()));
        }
        assert_eq!(b["batches"]["264"]["manifest"]["actor_sha256"],"fc0ba3df38857752e28c6e304cd73d42b4d13247f73192ed9e2da07744e4f5db");
        assert!(text(&b["batches"]["264"]["manifest"],"root").unwrap().ends_with("-dec13-v1"));
    }
}
