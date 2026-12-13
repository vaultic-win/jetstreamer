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

fn main() -> Result<()> {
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
