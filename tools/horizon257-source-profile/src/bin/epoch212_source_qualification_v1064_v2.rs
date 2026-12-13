//! E212 exact seven-query reader comparison and optional authenticated qualification.
//! Reproduce the exact original refusal and complete diagnostic before
//! validating the three identified lookup collisions. Offline metadata only.
#![recursion_limit = "512"]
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
const BOOT: u64 = 91_635_541;
const FIRST: u64 = BOOT + 1;

const SEAM: u64 = 91_692_166;
const NEXT: [u64; 4] = [91_699_179, 91_706_305, 91_713_367, 91_720_454];
const BASIS_SHA: &str = "605d8a3975f1f83706715467498eeec2dc9c7b0e7644b7ace32e5273269a7e25";
const PREFIX_BITS_SHA: &str = "1a5bc1b59341948d9a70ee00139b7ceff4bea164259779083eb75d8f9c10d199";
const SEAM_HEIGHT: u64 = 81_896_400;
const OLD_CAR_END: u64 = 61_151_135_096;
const OLD_CAR_BYTES: u64 = 32_161_430_836;
const RAW_OPEN: u64 = 92_024_232_604;
const RAW_SEAM: u64 = 92_150_856_689;
const WORKER: &str = "qa-foundation-212-91692166-retained-private-verification-v2.service";
const COLLECT: &str = "foundation-212-91692166-retained-verification-collect-v2.service";
const PRODUCER_UNIT: &str = "horizon-qualify-212-91692166-retained-disk-v2.service";
const WATCHER: &str = "epoch212-91692166-retained-disk-terminal-v2.service";
const EXCLUSIONS: [u64; 4] = [91_638_123, 91_647_491, 91_659_980, 91_686_820];
const SEAM_BOOT: &str = "6d947943ee2d44eaa0b5bf86f46c9f1f";
const PRODUCER_IID: &str = "a3582e9404984d6f8ab3671779b28b79";
const VERIFY_IID: &str = "c46e600cb1c5471db3dfd8dbe1574ce0";
const COLLECT_IID: &str = "3f4e5baf3cb44b709e08f2a3605f2e6f";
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
#[link(name = "libxxhash.so.0", kind = "dylib", modifiers = "+verbatim")]
unsafe extern "C" {
    fn XXH64(data: *const u8, len: usize, seed: u64) -> u64;
}
fn xxh(b: &[u8]) -> u64 {
    unsafe { XXH64(b.as_ptr(), b.len(), 0) }
}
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
fn decimal(v: &Value) -> Option<u64> {
    v.as_u64().or_else(|| {
        v.as_str().and_then(|s| {
            if !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit()) {
                s.parse().ok()
            } else {
                None
            }
        })
    })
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
fn le(b: &[u8]) -> u64 {
    let mut a = [0; 8];
    a[..b.len()].copy_from_slice(b);
    u64::from_le_bytes(a)
}
fn bucket_number(key: &[u8], count: usize) -> usize {
    let n = count as u64;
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
fn compact_rows(bytes: &[u8], first: u64, last: u64) -> Result<Vec<(u64, Vec<u8>)>> {
    ensure!(
        bytes.len() >= 25 && &bytes[..8] == b"compiszd" && bytes[24] == 1,
        "compact header"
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
        "compact layout"
    );
    ensure!(
        first >= 212 * 432000 && first <= last && last < 213 * 432000,
        "compact epoch bounds"
    );
    let mut slots = Vec::new();
    for slot in first..=last {
        let key = slot.to_le_bytes();
        let o = header + 16 * bucket_number(&key, buckets);
        let d = &bytes[o..o + 16];
        let count = le(&d[4..8]) as usize;
        let width = d[8] as usize;
        let offset = le(&d[10..16]) as usize;
        ensure!(
            (1..=8).contains(&width) && d[9] == 0 && count > 0,
            "compact bucket"
        );
        let stride = value + width;
        let end = offset
            .checked_add(count.checked_mul(stride).context("bucket overflow")?)
            .context("bucket end overflow")?;
        ensure!(
            offset >= header + buckets * 16 && end <= bytes.len(),
            "compact bucket bounds"
        );
        let mut prefix = [0; 40];
        prefix[..4].copy_from_slice(&d[..4]);
        prefix[32..].copy_from_slice(&key);
        let hash = xxh(&prefix) & (u64::MAX >> (64 - width * 8));
        let mut i = 0;
        while i < count {
            let at = offset + i * stride;
            let actual = le(&bytes[at..at + width]);
            if actual == hash {
                let cid = bytes[at + width..at + stride].to_vec();
                ensure!(
                    cid.starts_with(&[1, 0x71, 0x12, 0x20]) && cid.len() == 36,
                    "original CID encoding"
                );
                slots.push((slot, cid));
                break;
            }
            i = 2 * i + 1 + usize::from(actual < hash);
        }
    }
    Ok(slots)
}

fn reference(path: impl AsRef<Path>, digest: &str) -> Value {
    json!({"path":path.as_ref(),"sha256":digest})
}
fn exact_checkpoint(v: &Value, slot: u64) -> Result<()> {
    let keys = v
        .as_object()
        .context("checkpoint object")?
        .keys()
        .map(String::as_str)
        .collect::<BTreeSet<_>>();
    ensure!(
        keys == CHECKPOINT_KEYS.into_iter().collect()
            && v["slot"] == slot
            && v["slot_complete"] == true,
        "ten-field checkpoint"
    );
    for k in [
        "capitalization",
        "transaction_count",
        "tick_height",
        "next_write_version",
        "write_count",
    ] {
        number(v, k)?;
    }
    for k in ["bank_hash", "accounts_hash", "last_blockhash"] {
        ensure!(!text(v, k)?.is_empty(), "empty checkpoint hash");
    }
    Ok(())
}
fn request(
    capture: &str,
    pair: &Value,
    name: &str,
    method: &str,
    params: Value,
    inputs: &mut Inputs,
) -> Result<Value> {
    for key in ["request", "response"] {
        ensure!(
            pair[key]["path"] == format!("{capture}/{name}.{key}.json"),
            "capture path"
        );
        let m = fs::symlink_metadata(text(&pair[key], "path")?)?;
        ensure!(
            m.uid() == 1000 && m.mode() & 0o7777 == 0o400 && m.len() <= 1 << 20,
            "capture custody"
        );
    }
    let q = inputs.json(&pair["request"])?;
    let r = inputs.json(&pair["response"])?;
    ensure!(
        q == json!({"jsonrpc":"2.0","id":name,"method":method,"params":params}),
        "exact finalized query"
    );
    ensure!(
        r["jsonrpc"] == "2.0"
            && r["id"] == name
            && r.get("error").is_none()
            && !r["result"].is_null(),
        "bound response"
    );
    Ok(r["result"].clone())
}
fn object_identity(
    m: &Value,
    name: &str,
    generation: &str,
    size: u64,
    crc: &str,
    md5: &str,
) -> Result<()> {
    let bucket = "mainnet-beta-ledger-us-ny5";
    ensure!(
        m.is_object()
            && m["bucket"] == bucket
            && m["name"] == name
            && decimal(&m["generation"]) == Some(generation.parse()?)
            && decimal(&m["size"]) == Some(size),
        "exact GCS object fields"
    );
    let mut identified = false;
    for (key, expected) in [
        ("storage_url", format!("gs://{bucket}/{name}#{generation}")),
        ("id", format!("{bucket}/{name}/{generation}")),
    ] {
        if let Some(value) = m.get(key) {
            ensure!(
                value.as_str() == Some(expected.as_str()),
                "GCS identity alias {key}"
            );
            identified = true;
        }
    }
    ensure!(identified, "missing GCS version identity");
    for (keys, expected) in [
        (["crc32c_hash", "crc32c"], crc),
        (["md5_hash", "md5Hash"], md5),
    ] {
        let mut found = false;
        for key in keys {
            if let Some(value) = m.get(key) {
                ensure!(value.as_str() == Some(expected), "GCS digest alias {key}");
                found = true;
            }
        }
        ensure!(found, "missing mandatory GCS digest");
    }
    Ok(())
}
fn stamp(row: &Value) -> Result<Value> {
    let path = Path::new(text(row, "path")?);
    let m = fs::symlink_metadata(path)?;
    ensure!(
        path.canonicalize()? == path && m.is_file() && m.nlink() == 1,
        "held source canonical inode"
    );
    let mut expected = row.clone();
    expected["bytes"] = row["size"].clone();
    same_identity(&identity(&m), &expected)?;
    for (k, actual) in [
        ("uid", m.uid()),
        ("gid", m.gid()),
        ("mode", m.mode() & 0o7777),
    ] {
        ensure!(row[k] == actual, "held custody {k}");
    }
    Ok(fingerprint(&m))
}
fn read_at(file: &File, size: u64, offset: u64, count: usize) -> Result<Vec<u8>> {
    ensure!(
        count <= 65536
            && offset
                .checked_add(count as u64)
                .is_some_and(|end| end <= size),
        "bounded keyed index read"
    );
    let mut b = vec![0; count];
    file.read_exact_at(&mut b, offset)?;
    Ok(b)
}
fn cid_section(file: &File, size: u64, cid: &[u8]) -> Result<(u64, u64)> {
    ensure!(
        cid.len() == 36 && cid.starts_with(&[1, 0x71, 0x12, 0x20]),
        "exact original CID"
    );
    let p = read_at(file, size, 0, 25)?;
    ensure!(
        &p[..8] == b"compiszd" && p[24] == 1 && le(&p[12..20]) == 9,
        "CID compact header"
    );
    let header = 12 + le(&p[8..12]);
    let count = le(&p[20..24]) as usize;
    ensure!(
        header >= 25 && header <= 65536 && count > 0 && header + count as u64 * 16 <= size,
        "CID directory bounds"
    );
    let head = read_at(file, size, 0, header as usize)?;
    ensure!(
        head.windows(b"cid-to-offset-and-size".len())
            .any(|w| w == b"cid-to-offset-and-size"),
        "CID index kind"
    );
    let b = read_at(
        file,
        size,
        header + bucket_number(cid, count) as u64 * 16,
        16,
    )?;
    let entries = le(&b[4..8]);
    let width = b[8] as usize;
    let start = le(&b[10..16]);
    ensure!((1..=8).contains(&width) && b[9] == 0, "CID bucket");
    let stride = width + 9;
    ensure!(
        start >= header + count as u64 * 16
            && start
                .checked_add(
                    entries
                        .checked_mul(stride as u64)
                        .context("CID count overflow")?
                )
                .is_some_and(|x| x <= size),
        "CID bucket bounds"
    );
    let mut key = vec![0; 32];
    key[..4].copy_from_slice(&b[..4]);
    key.extend_from_slice(cid);
    let target = xxh(&key) & (u64::MAX >> (64 - width * 8));
    let mut index = 0;
    while index < entries {
        let row = read_at(file, size, start + index * stride as u64, stride)?;
        let actual = le(&row[..width]);
        if actual == target {
            let offset = le(&row[width..width + 6]);
            let bytes = le(&row[width + 6..]);
            ensure!(
                offset > 0 && bytes > 0 && offset.checked_add(bytes).is_some(),
                "positive original extent"
            );
            return Ok((offset, bytes));
        }
        index = index
            .checked_mul(2)
            .and_then(|v| v.checked_add(1 + u64::from(actual < target)))
            .context("CID tree index overflow")?;
    }
    anyhow::bail!("original CID did not resolve")
}
fn output(path: &Path, bytes: &[u8]) -> Result<Value> {
    ensure!(
        path.is_absolute()
            && path.parent().context("output parent")?.canonicalize()? == path.parent().unwrap(),
        "canonical output directory"
    );
    let mut f = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o400)
        .open(path)?;
    f.write_all(bytes)?;
    f.sync_all()?;
    File::open(path.parent().unwrap())?.sync_all()?;
    Ok(reference(path, &sha(bytes)))
}
fn encoded(v: &Value) -> Result<Vec<u8>> {
    let mut b = serde_json::to_vec_pretty(v)?;
    b.push(b'\n');
    Ok(b)
}
fn hex_bytes(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}
fn compact_trace(bytes: &[u8], slot: u64) -> Result<Value> {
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
        (212 * 432000..213 * 432000).contains(&slot),
        "trace epoch bounds"
    );
    let key = slot.to_le_bytes();
    let bucket = bucket_number(&key, buckets);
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
    let bucket = bucket_number(cid, buckets);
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
fn diagnostic_policy(v: &Value) -> Result<()> {
    ensure!(
        v["schema"] == "foundation-212-91692166-compact-candidates-diagnostic-v1"
            && v["epoch"] == 212
            && v["range"] == json!([FIRST, SEAM])
            && v["full_positions"] == 56625,
        "diagnostic exact scope"
    );
    for key in [
        "source_accepted",
        "correction_authorized",
        "replay_admitted",
        "publication_authorized",
        "payload_read",
        "whole_cid_index_hashed",
    ] {
        ensure!(v[key] == false, "diagnostic cannot authorize {key}");
    }
    ensure!(
        v["classification"] == "unclassified-compact-only-candidates"
            && v["complete_candidate_set"] == true,
        "diagnostic has no inferred correction"
    );
    Ok(())
}

const GAP: u64 = 91_686_820;
const OTHER: u64 = 91_751_825;
const DIAGNOSTIC: &str =
    "/var/lib/jetstreamer/horizon212-91692166-compact-diagnostic-build-dec13-v1";
const EVIDENCE: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-slot-91686820-finalized-headers-v1032-v1";
const COLLIDING_CID: &str =
    "017112202716f39ab75563c15da5733e4f0b1248fe492592be6bfc58e5e757c644239d61";

fn trace_policy(a: &Value, b: &Value) -> Result<()> {
    for (trace, slot, hash) in [
        (a, GAP, 3361623920743229694u64),
        (b, OTHER, 18236257295625038078u64),
    ] {
        ensure!(
            trace["query_slot"] == slot
                && trace["full_hash"] == hash
                && trace["bucket_number"] == 6
                && trace["hash_width_bytes"] == 3
                && trace["truncated_hash"] == 5974270
                && hash & 0xff_ffff == 5974270
                && trace["matched"]["row_offset"] == 2366545
                && trace["matched"]["cid_hex"] == COLLIDING_CID,
            "exact compact lookup for {slot}"
        );
    }
    ensure!(
        a["matched"] == b["matched"]
            && a["bucket_descriptor_hex"] == b["bucket_descriptor_hex"]
            && a["full_hash"] != b["full_hash"]
            && a["hash_preimage_hex"] != b["hash_preimage_hex"],
        "two full keys, one truncated row"
    );
    Ok(())
}

fn headers_policy(h: &BTreeMap<String, Value>) -> Result<()> {
    let lookup = |id: &str| h.get(id).context("missing finalized lookup");
    let pages = lookup("group-91686815")?;
    ensure!(
        pages["result"] == json!([91686815, 91686824]),
        "unbroken independent gap census"
    );
    ensure!(
        lookup("group-91751821")?["result"]
            == json!([
                91751821, 91751822, 91751823, 91751824, 91751825, 91751826, 91751827, 91751829
            ]),
        "real colliding slot produced"
    );
    let gap = lookup("header-91686820")?;
    ensure!(
        gap.get("result").is_none() && gap["error"]["code"] == -32009,
        "expected absent block response"
    );
    let x = &lookup("header-91686815")?["result"];
    let y = &lookup("header-91686824")?["result"];
    ensure!(
        x["blockHeight"] == 81891746
            && y["blockHeight"] == 81891747
            && y["parentSlot"] == 91686815
            && x["blockhash"] == "FhWUikEikJ22WpfdM63dMqYTQn3hnHM6FQuqqrcTkqz4"
            && y["previousBlockhash"] == x["blockhash"]
            && y["blockhash"] == "GH6BcL4xtCAiYLyeGgpJCv2apbsQR9Kx3wK95hSjKwSb",
        "finalized successors must bridge the exact gap"
    );
    let other = &lookup("header-91751825")?["result"];
    ensure!(
        other["blockHeight"] == 81948446
            && other["parentSlot"] == 91751824
            && other["blockhash"] == "EmiVGwi4wt6jgrWbMqoRUnDYDnrX5APmj4Ds5qcpUn3e",
        "actual alternate header"
    );
    Ok(())
}

fn collision_proof(
    i: &mut Inputs,
    request: &Value,
    slot_index: &[u8],
    cid_file: &File,
    size: u64,
) -> Result<Value> {
    let approved = reference(
        format!("{DIAGNOSTIC}/accepted-build.json"),
        "4fdc5560070d53310adbfdb7b9ed5dcec495c04f11469c4177d3f1dfedaf18d9",
    );
    let accepted = i.json(&approved)?;
    let dr = reference(
        format!("{DIAGNOSTIC}/verified-drain.json"),
        "447d7123ab77f299521d458292b17a7775005d41f12e96a63c3788ba330266f0",
    );
    let drain = i.json(&dr)?;
    ensure!(
        accepted["schema"] == "foundation-212-91692166-bounded-diagnostic-build-v1"
            && accepted["verified_drain"] == dr
            && accepted["tests_passed"] == true
            && accepted["normal_test_count"] == 10
            && accepted["invocation_id"] == "a96bef4e87eb46759bb7e318cc167704"
            && drain["physically_drained"] == true
            && drain["publication_authorized"] == false,
        "actual diagnostic PID1 and drain"
    );
    for k in ["build", "launch", "unit", "invocation_id", "pid1_success"] {
        ensure!(
            drain[k] == accepted[k] && !drain[k].is_null(),
            "diagnostic chain {k}"
        );
    }
    let packet = reference(
        format!("{DIAGNOSTIC}/output/diagnostic.json"),
        "04210de64ca8d944af1cd43a4d6ffdabd4005d83ce155f385afba3deddd1af75",
    );
    ensure!(
        accepted["proposal"] == packet
            && accepted["diagnostic_completed"] == true
            && accepted["source_accepted"] == false
            && accepted["correction_authorized"] == false,
        "diagnosis alone has no authority"
    );
    let d = i.json(&packet)?;
    diagnostic_policy(&d)?;
    ensure!(
        d["request"] == *request
            && d["candidate_count"] == 1
            && d["new_compact_only_slots"] == json!([GAP])
            && d["existing_exclusions"] == json!([91638123, 91647491, 91659980])
            && d["collision_search_positions"] == 432000,
        "complete previous evidence"
    );
    let proof_ref = reference(
        format!("{EVIDENCE}/verified.json"),
        "4076ab7512d93888fe88d42d261e49551930656ad8d7a612750e033bb0f332b8",
    );
    let proof = i.json(&proof_ref)?;
    ensure!(
        proof["diagnostic"] == packet
            && proof["slot"] == GAP
            && proof["matching_key"] == OTHER
            && proof["linked_headers_verified"] == true
            && proof["block_error"] == -32009
            && proof["original_failure"] == d["failure"]
            && proof["original_failure"]["sha256"]
                == "16a73690bb5245a4122bcc0b5ce59b4ac5b5e24702e35795913ddb4a5c28b928"
            && proof["source_accepted"] == false
            && proof["correction_authorized"] == false
            && proof["publication_authorized"] == false,
        "supplement provenance"
    );
    i.json(&proof["original_failure"])?;
    let retrieval = reference(
        format!("{EVIDENCE}/retrieval.json"),
        "30548fe2e1471101fd5e0264f13a7f9cf2ab8fc699b8b4d3b8d0aecf26294bb1",
    );
    ensure!(
        proof["retrieval"] == retrieval,
        "independent request evidence"
    );
    let raw = i.json(&retrieval)?;
    ensure!(
        raw["endpoint"] == "https://api.mainnet-beta.solana.com"
            && raw["diagnostic"] == packet
            && raw["records"].as_object().context("records")?.len() == 6
            && raw["payload_read"] == false,
        "exact finalized metadata"
    );
    let mut headers = BTreeMap::new();
    for (slot, end) in [
        (91686815u64, 91686824u64),
        (91751821, 91751829),
        (91686815, 0),
        (GAP, 0),
        (91686824, 0),
        (OTHER, 0),
    ] {
        let (id, method, params) = if end == 0 {
            (
                format!("header-{slot}"),
                "getBlock",
                json!([slot,{"commitment":"finalized","maxSupportedTransactionVersion":0,"rewards":false,"transactionDetails":"none"}]),
            )
        } else {
            (
                format!("group-{slot}"),
                "getBlocks",
                json!([slot,end,{"commitment":"finalized"}]),
            )
        };
        let rec = &raw["records"][&id];
        let req = i.json(&rec["request"])?;
        let res = i.json(&rec["response"])?;
        ensure!(
            req == json!({"jsonrpc":"2.0","id":id,"method":method,"params":params})
                && res["jsonrpc"] == "2.0"
                && res["id"] == id
                && (res.get("error").is_some() == (slot == GAP)),
            "bound finalized request and response"
        );
        ensure!(headers.insert(id, res).is_none(), "duplicate lookup");
    }
    headers_policy(&headers)?;
    let a = compact_trace(slot_index, GAP)?;
    let b = compact_trace(slot_index, OTHER)?;
    trace_policy(&a, &b)?;
    let row = &d["candidates"][0];
    ensure!(
        row["query_slot"] == GAP
            && row["slot_index_trace"] == a
            && row["candidate_absent_from_finalized_census"] == true,
        "exact observed diagnostic row"
    );
    let alternates = row["same_cid_query_keys_in_full_epoch"]
        .as_array()
        .context("alternate keys")?;
    ensure!(alternates.len() == 2, "unique alternate");
    for (alt, trace, local) in [(&alternates[0], &a, true), (&alternates[1], &b, false)] {
        let mut traced = trace.clone();
        traced["in_requested_replay_range"] = json!(local);
        traced["recorded_finalized_in_bound_capture_or_prefix"] = json!(false);
        ensure!(alt == &traced, "exact alternate query-path evidence");
    }
    let keys = compact_rows(slot_index, 212 * 432000, 213 * 432000 - 1)?
        .into_iter()
        .filter(|(_, key)| hex_bytes(key) == COLLIDING_CID)
        .collect::<Vec<_>>();
    ensure!(
        keys.iter().map(|(s, _)| *s).eq([GAP, OTHER]),
        "all and only two query keys"
    );
    let keyed = cid_trace(cid_file, size, &keys[0].1)?;
    ensure!(
        keyed == row["cid_index_trace"]
            && keyed["section"]["offset"] == 94937478758u64
            && keyed["section"]["length"] == 56748,
        "same original CID section"
    );
    Ok(
        json!({"query_slot":GAP,"matching_key":OTHER,"verified_headers":proof_ref,"retrieval":retrieval,
              "diagnostic":packet,"accepted_diagnostic_build":approved,"diagnostic_drain":dr,"original_failure":d["failure"],
              "truncated_hash":5974270,"cid":COLLIDING_CID,"bucket":6,"row":2366545,"payload_read":false}),
    )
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
fn output_stamp(row: &Value, path: &str) -> Result<Value> {
    ensure!(
        row["path"] == path && Path::new(path).canonicalize()? == Path::new(path),
        "exact output path"
    );
    let m = fs::symlink_metadata(path)?;
    ensure!(m.is_file() && m.nlink() == 1, "retained output kind");
    same_identity(&identity(&m), &row["identity"])?;
    Ok(fingerprint(&m))
}

/// Captures and production scope are independently checked. The only two
/// accepted targets are the next checkpoint or the exact four-checkpoint span.
fn checkpoints(end: u64) -> Result<&'static [u64]> {
    match end {
        91_699_179 => Ok(&NEXT[..1]),
        91_720_454 => Ok(&NEXT),
        _ => anyhow::bail!("unreviewed E212 endpoint"),
    }
}

fn capture_root(end: u64) -> Result<String> {
    checkpoints(end)?;
    Ok(format!(
        "/home/ubuntu/.jetstreamer-private/epoch212-after91692166-to-{end}-headers-dec13-v1"
    ))
}

fn capture_file(i: &mut Inputs, r: &Value, root: &str, name: &str) -> Result<Value> {
    let path = format!("{root}/{name}");
    ensure!(r["path"] == path, "unexpected capture path");
    let m = fs::symlink_metadata(&path)?;
    ensure!(
        m.uid() == 1000 && m.mode() & 0o7777 == 0o400 && m.len() <= 1 << 20,
        "capture custody"
    );
    i.json(r)
}

fn suffix_summary(
    basis: &Value,
    end: u64,
    slots: &[u64],
    headers: &BTreeMap<u64, Value>,
) -> Result<Value> {
    let targets = checkpoints(end)?;
    ensure!(
        slots.len() >= 2
            && slots[0] > SEAM
            && slots[0] < NEXT[0]
            && slots.last() == Some(&end)
            && slots.windows(2).all(|pair| pair[0] < pair[1]),
        "finalized ordering and endpoints"
    );
    let old = headers.get(&SEAM).context("seam")?;
    let first = headers.get(&slots[0]).context("first finalized")?;
    ensure!(
        headers.len() == targets.len() + 2
            && *old == basis["prefix"]["terminal_header"]
            && old["blockHeight"] == SEAM_HEIGHT
            && first["parentSlot"] == SEAM
            && first["previousBlockhash"] == old["blockhash"]
            && first["blockHeight"] == SEAM_HEIGHT + 1,
        "first block must extend the verified seam"
    );
    let mut counts = BTreeMap::new();
    for &target in targets {
        let header = headers.get(&target).context("checkpoint header")?;
        let pos = slots
            .binary_search(&target)
            .ok()
            .context("checkpoint missing from finality")?;
        ensure!(
            pos > 0
                && header["parentSlot"] == slots[pos - 1]
                && header["blockHeight"] == SEAM_HEIGHT + pos as u64 + 1,
            "checkpoint parent or height"
        );
        if let Some(parent) = headers.get(&slots[pos - 1]) {
            ensure!(
                header["previousBlockhash"] == parent["blockhash"],
                "checkpoint edge"
            );
        }
        counts.insert(target, pos + 1);
    }
    let count = slots.len() as u64;
    Ok(
        json!({"first_new":slots[0],"new_positions":end-SEAM,"new_blocks":count,
        "new_skips":end-SEAM-count,"full_positions":end-FIRST+1,"full_blocks":49_400+count,
        "full_skips":7_225+end-SEAM-count,"terminal_blockhash":headers[&end]["blockhash"],
        "checkpoint_block_counts":counts,"finalized":true,"index_comparison_pending":true}),
    )
}

// The capture actor emits datetime.now(timezone.utc).isoformat(). Reject
// non-UTC, malformed and ambiguous timestamps without extra dependencies.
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

fn fresh_metadata(receipt: &Value, not_before: u64, now: u64) -> Result<()> {
    let sealed = utc_seconds(text(receipt, "authenticated_at")?)?;
    ensure!(
        not_before >= 1_797_182_521 && not_before <= sealed && sealed <= now,
        "GCS window must follow predecessor closure and start at the root-selected time"
    );
    let mut first = sealed;
    for row in receipt["objects"]
        .as_object()
        .context("GCS entries")?
        .values()
    {
        let captured = utc_seconds(text(row, "captured_at")?)?;
        ensure!(
            not_before <= captured && captured <= sealed,
            "unbound GCS lookup timestamp"
        );
        first = first.min(captured);
    }
    ensure!(now - first <= 1800, "GCS metadata older than 1800 seconds");
    Ok(())
}

fn now_seconds() -> Result<u64> {
    Ok(std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)?
        .as_secs())
}

fn validate_metadata(
    i: &mut Inputs,
    basis: &Value,
    root: &str,
    end: u64,
    rpc: &Value,
    receipt: &Value,
) -> Result<()> {
    let mut bound = receipt.as_object().context("joined capture")?.clone();
    ensure!(
        receipt["schema"] == "foundation-212-after91692166-finalized-capture-v1"
            && !text(receipt, "authenticated_at")?.is_empty(),
        "authenticated evidence required"
    );
    for key in ["objects", "rpc", "authenticated_at"] {
        bound.remove(key);
    }
    bound.insert(
        "schema".into(),
        json!("foundation-212-after91692166-finalized-pages-v1"),
    );
    ensure!(
        Value::Object(bound) == *rpc,
        "original finalized RPC evidence changed"
    );
    let mut roles = vec!["bootstrap".to_string(), "seam".to_string()];
    roles.extend(
        checkpoints(end)?
            .iter()
            .map(|slot| format!("checkpoint-{slot}")),
    );
    ensure!(
        receipt["objects"]
            .as_object()
            .context("authenticated GCS objects")?
            .len()
            == roles.len(),
        "wrong authenticated checkpoint count"
    );
    for role in roles {
        let pin = &basis["gcs_metadata_candidates"][&role];
        let name = text(pin, "name")?;
        let generation = text(pin, "generation")?;
        let obj = &receipt["objects"][&role];
        ensure!(
            obj["authenticated"] == true
                && obj["payload_bytes_read"] == 0
                && obj["target"] == format!("gs://mainnet-beta-ledger-us-ny5/{name}#{generation}")
                && !text(obj, "captured_at")?.is_empty(),
            "authenticated exact generation"
        );
        let row = capture_file(
            i,
            &obj["metadata"],
            root,
            &format!("{role}.gcs-metadata.json"),
        )?;
        object_identity(
            &row,
            name,
            generation,
            number(pin, "size")?,
            text(pin, "crc32c")?,
            text(pin, "md5")?,
        )?;
        let mut identity = pin.clone();
        identity["etag"] = row["etag"].clone();
        ensure!(
            obj["identity"] == identity,
            "GCS receipt disagrees with describe for {role}"
        );
    }
    Ok(())
}

struct Capture {
    rpc: Value,
    joined: Option<Value>,
    slots: Vec<u64>,
    headers: Value,
}

fn capture(
    i: &mut Inputs,
    basis: &Value,
    end: u64,
    reference: &Value,
    authenticated: bool,
) -> Result<Capture> {
    let root = capture_root(end)?;
    let dir = fs::symlink_metadata(&root)?;
    ensure!(
        dir.is_dir() && dir.uid() == 1000 && dir.mode() & 0o7777 == 0o700,
        "capture directory"
    );
    let joined = if authenticated {
        Some(capture_file(i, reference, &root, "retrieval.json")?)
    } else {
        None
    };
    let rpc_ref = joined.as_ref().map(|v| &v["rpc"]).unwrap_or(reference);
    let rpc = capture_file(i, rpc_ref, &root, "rpc.json")?;
    ensure!(
        rpc["schema"] == "foundation-212-after91692166-finalized-pages-v1"
            && rpc["source"] == "https://api.mainnet-beta.solana.com"
            && rpc["basis_sha256"] == BASIS_SHA
            && rpc["through"] == end
            && rpc["network_metadata_only"] == true
            && ["objects", "rpc", "authenticated_at"]
                .iter()
                .all(|key| rpc.get(*key).is_none()),
        "RPC evidence scope"
    );
    for key in [
        "payload_read",
        "source_qualified",
        "admission_issued",
        "publication_authorized",
    ] {
        ensure!(rpc[key] == false, "RPC evidence promoted {key}");
    }
    if let Some(receipt) = joined.as_ref() {
        validate_metadata(i, basis, &root, end, &rpc, receipt)?;
    }
    let pages = rpc["pages"].as_array().context("finalized pages")?;
    let starts = (SEAM + 1..=end).step_by(500);
    ensure!(pages.len() == starts.clone().count(), "every page required");
    let mut slots = Vec::new();
    for (pair, lo) in pages.iter().zip(starts) {
        let hi = (lo + 499).min(end);
        let results = request(
            &root,
            pair,
            &format!("blocks-{lo}-{hi}"),
            "getBlocks",
            json!([lo,hi,{"commitment":"finalized"}]),
            i,
        )?;
        let list = results.as_array().context("getBlocks result")?;
        ensure!(list.len() <= 500, "oversized page");
        for row in list {
            let slot = row.as_u64().context("finalized slot")?;
            ensure!((lo..=hi).contains(&slot), "out-of-page slot");
            slots.push(slot);
        }
    }
    ensure!(
        slots.len() >= 2 && rpc["finalized_slots"] == json!(slots),
        "saved slot set"
    );
    let mut edges = BTreeMap::new();
    ensure!(
        rpc["boundaries"].as_object().context("headers")?.len() == checkpoints(end)?.len() + 2,
        "header count"
    );
    for slot in [SEAM, slots[0]]
        .into_iter()
        .chain(checkpoints(end)?.iter().copied())
    {
        let pair = &rpc["boundaries"][slot.to_string()];
        let value = request(
            &root,
            pair,
            &format!("block-{slot}"),
            "getBlock",
            json!([slot,{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}]),
            i,
        )?;
        ensure!(
            pair["result"] == value
                && ["transactions", "rewards"].iter().all(|key| value
                    .get(*key)
                    .is_none_or(|v| v.is_null() || v.as_array().is_some_and(Vec::is_empty))),
            "metadata-only header"
        );
        for key in ["blockhash", "previousBlockhash"] {
            ensure!(!text(&value, key)?.is_empty(), "empty header hash");
        }
        ensure!(edges.insert(slot, value).is_none(), "duplicate header");
    }
    ensure!(
        rpc["summary"] == suffix_summary(basis, end, &slots, &edges)?,
        "finalized coverage summary"
    );
    let mut bytes = 0;
    for (path, id) in &i.identities {
        if Path::new(path).parent() == Some(Path::new(&root)) {
            bytes += number(&id["identity"], "bytes")?;
        }
    }
    ensure!(bytes <= 32 << 20, "capture evidence cap");
    Ok(Capture {
        rpc,
        joined,
        slots,
        headers: json!(edges),
    })
}

fn pid1_event(event: &Value, unit: &str, iid: &str, success: bool) -> Result<u64> {
    let message_id = if success {
        "7ad2d189f7e94e70a38c781354912448"
    } else {
        "39f53479d3a045ac8e11786248231fbf"
    };
    ensure!(
        event["_BOOT_ID"] == SEAM_BOOT
            && event["_PID"] == "1"
            && event["INVOCATION_ID"] == iid
            && event["UNIT"] == unit
            && event["MESSAGE_ID"] == message_id
            && !text(event, "__CURSOR")?.is_empty(),
        "mismatched PID1 event"
    );
    numeric_string(event, "__MONOTONIC_TIMESTAMP")
}

fn collector_policy(c: &Value, drain: &Value, refs: &Value) -> Result<()> {
    ensure!(
        c["schema"] == "foundation-strict-collector-reconciliation-v1"
            && c["epoch"] == 212
            && c["boot"] == SEAM_BOOT
            && c["worker_invocation"] == VERIFY_IID
            && c["collector_invocation"] == COLLECT_IID
            && c["publication_authorized"] == false
            && c["verified_positions"] == 56_625
            && c["overlap"] == 49_616,
        "reconciled collector"
    );
    for key in ["terminal", "full_poh", "strict", "verification"] {
        ensure!(
            c[key] == refs[key] && c[key].is_object(),
            "collector reference {key}"
        );
    }
    for (key, unit) in [("worker_state", WORKER), ("collector_state", COLLECT)] {
        let p = &c[key];
        ensure!(
            p["Id"] == unit
                && p["ActiveState"] == "inactive"
                && p["Result"] == "success"
                && p["ExecMainStatus"] == "0"
                && p["MainPID"] == "0"
                && p["ControlPID"] == "0"
                && p["ControlGroup"] == ""
                && p["Job"] == "",
            "unclosed {unit}"
        );
    }
    let worker = pid1_event(&c["worker_success"], WORKER, VERIFY_IID, true)?;
    let start = pid1_event(&c["collector_start"], COLLECT, COLLECT_IID, false)?;
    let finish = pid1_event(&c["collector_end"], COLLECT, COLLECT_IID, true)?;
    let record = &c["collector_record"];
    let emitted = numeric_string(record, "__MONOTONIC_TIMESTAMP")?;
    ensure!(
        worker < start
            && start <= emitted
            && emitted < finish
            && record["_BOOT_ID"] == SEAM_BOOT
            && record["_SYSTEMD_INVOCATION_ID"] == COLLECT_IID
            && serde_json::from_str::<Value>(text(record, "MESSAGE")?)? == refs["verification"]
            && c["worker_success"]["__CURSOR"] == drain["pid1_success_cursor"],
        "collector must report this worker's verified drain"
    );
    Ok(())
}

fn historical_producer(basis: &Value, t: &Value, profile: &Value, reg: &Value) -> Result<()> {
    let refs = &basis["references"];
    ensure!(
        t["epoch"] == 212
            && t["state"] == "checkpoint-verified"
            && t["failure"].is_null()
            && t["unit"] == PRODUCER_UNIT
            && t["invocation_id"] == PRODUCER_IID
            && t["boot_id"] == SEAM_BOOT
            && t["producer_drained"] == true
            && t["guard_drained"] == true
            && t["publication_authorized"] == false
            && t["launch"] == refs["launch"]
            && t["bootstrap_slot"] == BOOT
            && t["first_recorded_slot"] == FIRST
            && t["first_slot"] == FIRST
            && t["last_slot"] == SEAM
            && t["recorded_positions"] == 56_625,
        "historical producer extent"
    );
    ensure!(
        reg["invocation_id"] == PRODUCER_IID
            && reg["unit"] == PRODUCER_UNIT
            && reg["main_pid"] == t["producer_pid"]
            && reg["profile"] == refs["profile"]
            && reg["run_root"] == profile["run_root"]
            && reg["worker"] == profile["worker"]
            && reg["node_path"] == profile["node"]["path"]
            && reg["canonical_epoch_publication_authorized"] == false,
        "producer registration"
    );
    closed_unit(&t["producer"], PRODUCER_UNIT, PRODUCER_IID)?;
    // The recorded post-exit guard failed. It is never promoted to a success.
    let guard = &t["guard"];
    ensure!(
        *guard == basis["prior"]["guard_after_producer"]
            && guard["InvocationID"] == "049a2d5c15cf4507b321157e818d7b9a"
            && guard["ActiveState"] == "failed"
            && guard["Result"] == "exit-code"
            && guard["ExecMainStatus"] == "1"
            && guard["MainPID"] == "0"
            && guard["ControlPID"] == "0"
            && guard["Job"] == ""
            && guard["ControlGroup"] == ""
            && numeric_string(guard, "ExecMainStartTimestampMonotonic")?
                > numeric_string(&t["producer"], "ExecMainExitTimestampMonotonic")?
            && t["timer"]["ActiveState"] == "inactive"
            && t["timer"]["Job"] == "",
        "exact late guard failure"
    );
    Ok(())
}

fn full_and_strict(
    refs: &Value,
    profile: &Value,
    t: &Value,
    source: &Value,
    full: &Value,
    strict: &Value,
    completion: &Value,
    drain: &Value,
    launch: &Value,
    admission: &Value,
) -> Result<()> {
    let po = &t["private_output"];
    ensure!(
        full["full_poh_verified"] == true
            && full["launch"] == refs["verification_launch"]
            && full["terminal"] == refs["terminal"]
            && full["verifier_invocation"] == VERIFY_IID
            && full["producer_invocation"] == PRODUCER_IID
            && full["positions"] == 56_625
            && full["blocks"] == 49_400
            && full["skipped_slots"] == 7_225
            && full["archive"] == po["archive"]
            && full["manifest"] == po["manifest"]
            && full["reader"]["sha256"]
                == "123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a"
            && full["publication_authorized"] == false,
        "full PoH receipt"
    );
    let old = &source["closed_predecessor"];
    ensure!(
        strict["strict_overlap_accepted"] == true
            && strict["epoch"] == 212
            && strict["predecessor"] == old["terminal"]
            && strict["predecessor_verified_drain"] == old["drain"]
            && strict["predecessor_full_poh"] == old["full_poh"]
            && strict["predecessor_archive"] == profile["strict_overlap_required"]["archive"]
            && strict["successor"] == refs["terminal"]
            && strict["successor_full_poh"] == refs["full_poh"]
            && strict["successor_archive"] == po["archive"]
            && strict["successor_invocation"] == PRODUCER_IID
            && strict["first_slot"] == FIRST
            && strict["last_slot"] == 91_685_157
            && strict["positions"] == 49_616
            && strict["blocks"] == 43_300
            && strict["skipped_slots"] == 6316
            && strict["raw_write_start"] == RAW_OPEN
            && strict["raw_write_end_exclusive"] == 92_134_885_252u64
            && strict["publication_authorized"] == false,
        "verified prior strict overlap"
    );
    let mut expected = full.clone();
    expected["schema"] =
        json!("foundation-epoch212-91692166-independent-private-full-and-overlap-v1");
    expected["full_poh"] = refs["full_poh"].clone();
    expected["strict_overlap"] = refs["strict"].clone();
    expected["strict_overlap_verified"] = json!(true);
    expected["overlap_positions"] = json!(49_616);
    ensure!(
        *completion == expected
            && drain["completion"] == refs["verification_completion"]
            && drain["launch"] == refs["verification_launch"]
            && drain["verifier_invocation"] == VERIFY_IID
            && drain["guarded_producer_closed"] == true
            && drain["publication_authorized"] == false,
        "completion and drain chain"
    );
    ensure!(
        launch["owner"]["Id"] == WORKER
            && launch["owner"]["InvocationID"] == VERIFY_IID
            && launch["terminal"] == refs["terminal"]
            && launch["admission"] == refs["verification_admission"]
            && admission["terminal"] == refs["terminal"]
            && admission["verifier"] == full["reader"]
            && admission["publication_authorized"] == false
            && admission["closure"]["registration"] == refs["launch"]
            && admission["closure"]["terminal"] == refs["terminal"],
        "actual verification admission"
    );
    Ok(())
}

fn historical_checkpoints(profile: &Value, t: &Value, prefix: &Value) -> Result<()> {
    let checkpoints = &prefix["checkpoint_obligations"];
    ensure!(
        checkpoints.as_object().context("checkpoints")?.len() == 9,
        "nine historical checkpoints"
    );
    let mut observed = profile["checkpoint_obligations"].clone();
    ensure!(
        observed.as_object().context("prior obligations")?.len() == 8,
        "eight earlier checkpoints"
    );
    observed[SEAM.to_string()] = t["private_output"]["terminal_checkpoint"].clone();
    ensure!(*checkpoints == observed, "historical checkpoint changes");
    for (slot, row) in checkpoints.as_object().unwrap() {
        exact_checkpoint(row, slot.parse()?)?;
    }
    let cold = &checkpoints[BOOT.to_string()];
    let seam = &checkpoints[SEAM.to_string()];
    ensure!(
        *cold == t["private_output"]["bootstrap_checkpoint"]
            && cold["next_write_version"] == RAW_OPEN
            && seam["last_blockhash"] == prefix["terminal_header"]["blockhash"]
            && seam["next_write_version"] == RAW_SEAM
            && seam["bank_hash"] == "6RkkyzZWaXvBW3NdiFbqmsB2SezQLiCKZ3RTmoNeBZ3T"
            && seam["accounts_hash"] == "5FXBLFkMpTiTTJjDhZxsd2prANdjUbWPkiq9D2x2Jy2t",
        "actual raw range and terminal Bank"
    );
    Ok(())
}

fn source_policy(basis: &Value, docs: &Value) -> Result<()> {
    let refs = &basis["references"];
    let profile = &docs["profile"];
    let preflight = &docs["preflight"];
    let parent = &docs["parent_confirmation"];
    let build = &docs["parent_verified_drain"];
    let compiled = &docs["compiled_source"];
    let source = &docs["source_candidate"];
    let fixed = &docs["static_source"];
    let prefix = &basis["prefix"];
    ensure!(
        preflight["profile"] == refs["profile"]
            && preflight["native_mount_and_cli_preflight_passed"] == true
            && preflight["negative_worker_started"] == false
            && preflight["positive_worker_eof_reaped"] == true
            && preflight["protocol_frames_sent"] == 0
            && profile["node"] == basis["prior"]["node"]
            && profile["worker"] == basis["prior"]["worker_binary"]
            && profile["readonly_bindings"] == basis["prior"]["held_inputs"]
            && profile["source"] == refs["source_candidate"]
            && profile["compiled_source"] == refs["compiled_source"]
            && profile["parent_confirmation"] == refs["parent_confirmation"]
            && profile["parent_verified_drain"] == refs["parent_verified_drain"]
            && profile["original_compiler_success_claimed"] == false
            && profile["requalified_compiler_success_claimed"] == true,
        "prior runtime and replacement parent"
    );
    ensure!(
        parent["verified_drain"] == refs["parent_verified_drain"]
            && parent["parent"] == build["parent"]
            && parent["publication_authorized"] == false
            && parent["replay_admitted"] == false
            && parent["interrupted_parent"] == profile["interrupted_parent"]
            && parent["interrupted_parent"]["original_iid"]
                == basis["prior"]["historical_parent_interrupted_iid"]
            && parent["interrupted_parent"]["compiler_success_claimed"] == false
            && parent["interrupted_parent"]["failed_target_reused"] == false
            && build["tests_passed"] == true
            && build["mount_drained"] == true
            && build["cgroup_drained"] == true
            && build["worker"] == profile["worker"]
            && build["parent"]["sha256"] == profile["node"]["sha256"]
            && build["source_packet"] == refs["source_candidate"]
            && build["invocation"] == "35b5848a4ada4072bea0d3038a9cc0ae"
            && compiled["parent"]["compiler_invocation"] == build["invocation"]
            && compiled["parent"]["exact"] == 26
            && compiled["parent"]["ignored"] == 7
            && compiled["parent"]["verified_drain"] == refs["parent_verified_drain"]
            && compiled["parent"]["revision"] == build["source_revision"]
            && compiled["source"] == refs["source_candidate"],
        "parent build history"
    );
    ensure!(
        source["schema"] == "foundation-212-91692166-retained-source-candidate-v2"
            && source["source"] == refs["static_source"]
            && fixed["capture"] == refs["capture"]
            && fixed["source_bounds"] == json!([FIRST, SEAM])
            && fixed["car_end_exclusive"] == OLD_CAR_END
            && fixed["indexed_full_bytes"] == OLD_CAR_BYTES
            && fixed["source_rows"] == prefix["source_rows"]
            && fixed["finalized_bitmap"] == prefix["finalized_bitmap"]
            && fixed["compact_only_new"] == json!([GAP])
            && fixed["request"]["sha256"]
                == "2e4886cc10735391ccde4f56e0dd17a3c1fa47ba755378351b469466c0d3a450"
            && fixed["original_index_full_presence_verified"] == true
            && fixed["original_suffix_sections_verified"] == true
            && source["compact_correction"] == prefix["compact_correction"]
            && source["full_blocks"] == 49_400
            && source["full_positions"] == 56_625
            && source["full_skips"] == 7_225
            && source["all_exclusions"] == json!(EXCLUSIONS)
            && source["unresolved_compact_candidates"] == json!([])
            && source["checkpoint_obligations"] == profile["checkpoint_obligations"]
            && source["held_bootstrap"] == profile["bootstrap_custody"]
            && source["held_bank"] == profile["bootstrap_bank_witness"]
            && source["checkpoint_names"]["sha256"] == profile["checkpoint_names"]["sha256"]
            && source["raw_write_translation"] == false
            && source["strict_all_record_fields_required"] == true
            && docs["capture"]["boundaries"][SEAM.to_string()]["result"]
                == prefix["terminal_header"],
        "original corrected source and predecessor checkpoint"
    );
    Ok(())
}

fn historical(i: &mut Inputs, basis: &Value) -> Result<Value> {
    let refs = &basis["references"];
    let mut d = json!({});
    for (name, reference) in refs.as_object().context("pinned references")? {
        d[name.as_str()] = i.json(reference)?;
    }
    source_policy(basis, &d)?;
    let t = &d["terminal"];
    let p = &d["profile"];
    let prefix = &basis["prefix"];
    let admit = &d["verification_admission"];
    historical_producer(basis, t, p, &d["launch"])?;
    historical_checkpoints(p, t, prefix)?;
    collector_policy(&d["collector_closure"], &d["verification"], refs)?;
    full_and_strict(
        refs,
        p,
        t,
        &d["source_candidate"],
        &d["full_poh"],
        &d["strict"],
        &d["verification_completion"],
        &d["verification"],
        &d["verification_launch"],
        admit,
    )?;
    let watcher = i.json(&admit["closure"]["watcher"])?;
    let exit = i.json(&t["pid1_exit"])?;
    let prod_event = &t["manager_events"][2];
    pid1_event(prod_event, PRODUCER_UNIT, PRODUCER_IID, true)?;
    ensure!(
        exit["properties"] == t["producer"]
            && exit["launch"] == refs["launch"]
            && exit["producer_invocation"] == PRODUCER_IID
            && exit["boot_id"] == SEAM_BOOT
            && exit["producer_pid"] == t["producer_pid"]
            && watcher["registration"] == refs["launch"]
            && watcher["unit"] == WATCHER
            && watcher["watcher"]["InvocationID"] == "1afdcca448734780971611bd2607ac8a"
            && admit["closure"]["pid1_success"][PRODUCER_UNIT] == prod_event["__CURSOR"]
            && !text(&admit["closure"]["pid1_success"], WATCHER)?.is_empty(),
        "producer PID1 and watcher"
    );
    let output = &t["private_output"];
    ensure!(
        output["archive"] == prefix["archive"]
            && output["manifest"] == prefix["manifest"]
            && output["native_manifest_complete_verified"] == true,
        "private output identity"
    );
    let native = i.json(&prefix["manifest"])?;
    ensure!(
        native["terminal"] == output["terminal_checkpoint"]
            && native["bootstrap"] == output["bootstrap_checkpoint"]
            && native["epoch"] == 212
            && native["output_slot_start"] == FIRST
            && native["output_slot_count"] == 56_625
            && native["worker_executable_sha256"] == p["worker"]["sha256"]
            && native["archive_sha256"] == prefix["archive"]["sha256"]
            && native["emitted_raw_write_versions"] == json!({"start":RAW_OPEN,"end":RAW_SEAM}),
        "native manifest and raw versions"
    );
    let custody = i.json(&p["bootstrap_custody"])?;
    ensure!(
        custody["input"]["sha256"] == p["readonly_bindings"][0]["sha256"]
            && custody["input"]["generation"] == "1629232349262936"
            && custody["bootstrap_slot"] == BOOT
            && custody["whole_file_sha256_verified_by_restore"] == true,
        "existing bootstrap custody"
    );
    i.json(&p["bootstrap_bank_witness"])?;
    i.json(&d["static_source"]["request"])?;
    Ok(d)
}

fn bitmap(prefix: &[u8], slots: &[u64], end: u64) -> Result<Vec<u8>> {
    checkpoints(end)?;
    // 56,625 positions use 7,078 complete bytes and one low bit.
    ensure!(
        prefix.len() == 7079
            && prefix[7078] == 1
            && prefix.iter().map(|byte| byte.count_ones()).sum::<u32>() == 49_400,
        "valid partial prefix byte"
    );
    ensure!(
        slots.first().is_some_and(|s| *s > SEAM)
            && slots.last() == Some(&end)
            && slots.windows(2).all(|p| p[0] < p[1]),
        "strictly ordered suffix"
    );
    let mut bits = prefix.to_vec();
    bits.resize((end - FIRST + 1).div_ceil(8) as usize, 0);
    for &slot in slots {
        let bit = (slot - FIRST) as usize;
        bits[bit / 8] |= 1 << (bit % 8);
    }
    Ok(bits)
}

fn compare_presence(
    bits: &[u8],
    hits: &[(u64, Vec<u8>)],
    end: u64,
    suffix_count: usize,
) -> Result<()> {
    let present = |s: u64| {
        let bit = (s - FIRST) as usize;
        bits[bit / 8] & (1 << (bit % 8)) != 0
    };
    ensure!(
        bits.len() == (end - FIRST + 1).div_ceil(8) as usize,
        "bitmap length"
    );
    let desired = (FIRST..=end)
        .filter(|s| present(*s))
        .collect::<BTreeSet<_>>();
    ensure!(
        desired.len() == 49_400 + suffix_count
            && desired.range(SEAM + 1..=end).count() == suffix_count
            && desired.contains(&SEAM)
            && desired.contains(&end)
            && desired
                .range(91686815..=91686824)
                .copied()
                .eq([91686815, 91686824]),
        "complete exact prefix including the bridged historical gap"
    );
    let found = hits.iter().map(|(s, _)| *s).collect::<BTreeSet<_>>();
    ensure!(
        hits.len() == found.len() && found.contains(&BOOT) && desired.is_subset(&found),
        "missing or duplicate original compact positions"
    );
    let extra = found
        .difference(&desired)
        .copied()
        .filter(|s| *s != BOOT)
        .collect::<Vec<_>>();
    ensure!(
        extra == EXCLUSIONS,
        "unexpected compact-only slots {extra:?}; require separate diagnostic and finality"
    );
    Ok(())
}

fn names_and_obligations(
    basis: &Value,
    old: &str,
    end: u64,
    headers: &Value,
) -> Result<(String, Value)> {
    let known = &basis["prefix"]["checkpoint_obligations"];
    let mut names = String::new();
    for slot in [
        BOOT, 91642648, 91649763, 91656907, 91664048, 91671049, 91677935, 91685157, SEAM,
    ] {
        let hash = text(&known[slot.to_string()], "accounts_hash")?;
        names.push_str(&format!("snapshot-{slot}-{hash}.tar.zst\n"));
    }
    ensure!(names == old, "nine original checkpoint names and accounts");
    let mut obligations = json!({});
    for &slot in checkpoints(end)? {
        let object = &basis["gcs_metadata_candidates"][format!("checkpoint-{slot}")];
        let name = text(object, "name")?
            .strip_prefix("91583512/hourly/")
            .context("hourly prefix")?;
        let hash = name
            .strip_prefix(&format!("snapshot-{slot}-"))
            .and_then(|n| n.strip_suffix(".tar.zst"))
            .context("checkpoint identity")?;
        names.push_str(name);
        names.push('\n');
        let h = &headers[slot.to_string()];
        ensure!(
            !text(h, "blockhash")?.is_empty(),
            "future checkpoint header"
        );
        obligations[slot.to_string()] = json!({"slot":slot,"accounts_hash":hash,"last_blockhash":h["blockhash"],
            "block_height":h["blockHeight"],"native_ten_field_tuple_observed":false});
    }
    Ok((names, obligations))
}

fn compare_sections(
    file: &File,
    size: u64,
    hits: &[(u64, Vec<u8>)],
    slots: &[u64],
    old: &Value,
) -> Result<(Vec<Value>, u64)> {
    let mut expected = std::iter::once(SEAM).chain(slots.iter().copied());
    let mut sections = Vec::with_capacity(slots.len() + 1);
    let mut end = OLD_CAR_END;
    let old_seam = old
        .as_array()
        .and_then(|rows| rows.last())
        .context("prior CAR row")?;
    for (slot, key) in hits.iter().filter(|(s, _)| *s >= SEAM) {
        ensure!(
            Some(*slot) == expected.next(),
            "every new finalized slot must have one original row"
        );
        let (offset, bytes) = cid_section(file, size, key)?;
        let row = json!([slot, offset, bytes, hex_bytes(key)]);
        let next = offset.checked_add(bytes).context("CAR overflow")?;
        if *slot == SEAM {
            ensure!(row == *old_seam && next == end, "exact original CAR seam");
        } else {
            ensure!(offset >= end && bytes > 0, "ordered original CAR extents");
            end = next;
        }
        sections.push(row);
    }
    ensure!(
        expected.next().is_none() && sections.len() == slots.len() + 1 && end > OLD_CAR_END,
        "complete keyed original sections"
    );
    Ok((sections, end))
}

fn retained_stamps(basis: &Value) -> Result<Vec<Value>> {
    let held = basis["prior"]["held_inputs"]
        .as_array()
        .context("held pieces")?;
    ensure!(
        held.len() == 4
            && held[0]["kind"] == "bootstrap"
            && held[1]["kind"] == "genesis"
            && held[2]["kind"] == "slot-to-cid"
            && held[3]["kind"] == "cid-to-offset-and-size",
        "four original held input roles"
    );
    let mut stamps = held.iter().map(stamp).collect::<Result<Vec<_>>>()?;
    for key in ["archive", "manifest"] {
        let r = &basis["prefix"][key];
        stamps.push(output_stamp(r, text(r, "path")?)?);
    }
    Ok(stamps)
}

const LAST: u64 = NEXT[3];
const FAILED_IID: &str = "dbe9b36533ef4950b7f8b7f7f9d4453b";
const BASE_RPC: &str = "45a6fb0fb5bc0361dbff809e7d764496d1f1a171c105e00041336a45fb74a867";
const ORIGINAL_BUILD: &str = "/var/lib/jetstreamer/horizon212-after91692166-source-build-dec13-v1";
const FAILED: &str =
    "/var/lib/jetstreamer/horizon212-after91692166-91720454-source-compare-dec13-v1";
const HEADERS: &str = "/home/ubuntu/.jetstreamer-private/epoch212-three-compact-headers-dec13-v1";
const GAPS: [(u64, u64, u64, u64); 3] = [
    (91699443, 91699447, 91699448, 81902626),
    (91700824, 91700826, 91700829, 81903857),
    (91712943, 91712944, 91712952, 81914545),
];
const FAILED_TEXT: &str = "Error: unexpected compact-only slots [91638123, 91647491, 91659980, 91686820, 91699447, 91700826, 91712944]; require separate diagnostic and finality\n";

const FAILED_UNIT: &str =
    "qa-foundation-212-after91692166-91720454-source-compare-dec13-v1.service";
const FAILURE: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-after91692166-compare-failure-v1060-dec13-v1.json";
const FAILURE_SHA: &str = "b11854966c1e54da641e5b98354a459fcdf33c7e66186d8b5a1e488e426807ed";

fn refusal(v: &Value) -> Result<()> {
    ensure!(
        v["schema"] == "foundation-212-after91692166-three-compact-failure-v1"
            && v["boot"] == SEAM_BOOT
            && v["unit"] == FAILED_UNIT
            && v["invocation_id"] == FAILED_IID
            && v["start_ticks"] == 32483170
            && v["unclassified"] == json!(GAPS.map(|(_, s, _, _)| s))
            && v["physical_drain"] == true,
        "exact original failed comparison drain"
    );
    for k in [
        "comparison_accepted",
        "source_qualified",
        "replay_admitted",
        "publication_authorized",
    ] {
        ensure!(v[k] == false, "failure is not authority: {k}");
    }
    let state = &v["owner"];
    ensure!(
        state["Id"] == FAILED_UNIT
            && state["InvocationID"] == FAILED_IID
            && state["ActiveState"] == "failed"
            && state["Result"] == "exit-code"
            && state["ExecMainStatus"] == "1"
            && state["ExecMainPID"] == "2284068"
            && state["MainPID"] == "0"
            && state["ControlPID"] == "0"
            && state["ControlGroup"] == ""
            && state["Job"] == ""
            && state["NRestarts"] == "0",
        "drained exact failed owner"
    );
    let events = v["journal"].as_array().context("original failure events")?;
    let ids = [
        "39f53479d3a045ac8e11786248231fbf",
        "98e322203f7a4ed290d09fe03c09fe15",
        "d9b373ed55a64feb8242e02dbe79a49c",
    ];
    ensure!(
        events.len() == 3
            && events[1]["EXIT_CODE"] == "exited"
            && events[1]["EXIT_STATUS"] == "1"
            && events[2]["UNIT_RESULT"] == "exit-code",
        "failed command lifecycle"
    );
    let mut previous = 0;
    for (entry, id) in events.iter().zip(ids) {
        let when = numeric_string(entry, "__MONOTONIC_TIMESTAMP")?;
        ensure!(
            entry["MESSAGE_ID"] == id
                && entry["UNIT"] == FAILED_UNIT
                && entry["_BOOT_ID"] == SEAM_BOOT
                && entry["INVOCATION_ID"] == FAILED_IID
                && text(entry, "__CURSOR")?.starts_with("s=")
                && when > previous,
            "failed command provenance"
        );
        previous = when;
    }
    Ok(())
}

fn original_failure(i: &mut Inputs, rpc: &Value) -> Result<Value> {
    let accepted = reference(
        format!("{ORIGINAL_BUILD}/accepted-build.json"),
        "9139b31490b4090b24c176293ff51150c11aa74d66186d265a0d697c69dce9e8",
    );
    let a = i.json(&accepted)?;
    let d = i.json(&a["verified_drain"])?;
    ensure!(
        a["invocation_id"] == "aec5a46319af43d399cd6ac59add0fad"
            && a["tests_passed"] == true
            && a["normal_test_count"] == 14
            && a["ignored_selected_count"] == 1
            && d["physically_drained"] == true
            && d["invocation_id"] == a["invocation_id"]
            && d["pid1_success"] == a["pid1_success"]
            && a["artifact"]["sha256"]
                == "2a9fd4a0397edcc8619ebcd9b4628021ae458bd573e84f06efaafeae7b808a57"
            && a["rpc"] == *rpc
            && a["source_qualified"] == false,
        "exact accepted comparison executable"
    );
    let admit = reference(
        format!("{FAILED}/admission.json"),
        "098dd3d517ee4f47a7869e014271cbeda464e73108060fdf0ad8d0749bed7334",
    );
    let launched = reference(
        format!("{FAILED}/launch.json"),
        "c704a3ec3bfb2367324ebc0db59b312d25dd394ee9528beccd1745614564357d",
    );
    let exited = reference(
        format!("{FAILED}/exit.json"),
        "689f9d42b0f859dd1393120a50e0c4a01c6fd6a00187e950182cee000d3a2431",
    );
    let error = reference(
        format!("{FAILED}/output/failed-command.json"),
        "0eb8a260204d74adfe5461614505494e332b8c94a27922f0cc5bfad948eb9f03",
    );
    let (plan, launch, exit, failed) = (
        i.json(&admit)?,
        i.json(&launched)?,
        i.json(&exited)?,
        i.json(&error)?,
    );
    ensure!(
        plan["compiler_acceptance"] == accepted
            && plan["rpc"] == *rpc
            && launch["admission"] == admit
            && launch["owner"]["InvocationID"] == FAILED_IID
            && launch["unit"] == plan["unit"]
            && exit["unit"] == plan["unit"]
            && exit["launch"] == launched
            && exit["admission"] == admit
            && exit["exit"] == 1
            && failed["admission"] == admit
            && failed["unit"] == plan["unit"]
            && failed["invocation_id"] == FAILED_IID
            && failed["rpc"] == *rpc
            && failed["command"]["argv"][0] == a["artifact"]["path"]
            && failed["command"]["argv"][1] == "compare"
            && failed["command"]["argv"][3] == "91720454"
            && failed["command"]["argv"][4] == BASE_RPC
            && failed["command"]["exit_code"] == 1
            && failed["command"]["stdout"] == FAILED_TEXT
            && failed["source_qualified"] == false
            && failed["publication_authorized"] == false
            && failed["replay_admitted"] == false,
        "exact refused invocation"
    );
    let failure = reference(FAILURE, FAILURE_SHA);
    let closure = i.json(&failure)?;
    refusal(&closure)?;
    ensure!(
        closure["admission"] == admit
            && closure["launch"] == launched
            && closure["exit"] == exited
            && closure["failed_command"] == error
            && closure["unit"] == plan["unit"]
            && closure["start_ticks"] == launch["start_ticks"]
            && closure["owner"]["ExecMainPID"] == launch["owner"]["MainPID"],
        "failed command closure links"
    );
    Ok(
        json!({"accepted_build":accepted,"admission":admit,"launch":launched,"exit":exited,"drain":failure,
        "failed_command":error,"invocation_id":FAILED_IID,"failure":FAILED_TEXT}),
    )
}

fn gap_observation(
    left: u64,
    gap: u64,
    right: u64,
    height: u64,
    results: &BTreeMap<String, Value>,
) -> Result<Value> {
    let get = |key: String| results.get(&key).context("missing edge response");
    let page = &get(format!("group-{left}"))?["result"];
    let a = &get(format!("header-{left}"))?["result"];
    let b = &get(format!("header-{right}"))?["result"];
    let candidate = get(format!("header-{gap}"))?;
    for h in [a, b] {
        ensure!(
            number(h, "parentSlot")? > 0
                && number(h, "blockHeight")? > 0
                && !text(h, "blockhash")?.is_empty()
                && !text(h, "previousBlockhash")?.is_empty(),
            "valid finalized edge"
        );
    }
    let missing = candidate.get("result").is_none();
    ensure!(
        if missing {
            matches!(
                candidate["error"]["code"].as_i64(),
                Some(-32009) | Some(-32007)
            )
        } else {
            candidate["result"].is_object() && candidate.get("error").is_none()
        },
        "inconclusive error cannot establish absence"
    );
    Ok(
        json!({"candidate":gap,"page":page,"error_code":candidate["error"]["code"],
        "header_returned":!missing,"expected_pair":*page==json!([left,right]),
        "bridge":a["blockHeight"]==height && b["blockHeight"]==height+1 &&
            b["parentSlot"]==left && b["previousBlockhash"]==a["blockhash"]}),
    )
}

fn independent(i: &mut Inputs, r: &Value, rpc: &Value, slots: &[u64]) -> Result<Value> {
    let m = fs::symlink_metadata(HEADERS)?;
    ensure!(
        m.is_dir() && m.uid() == 1000 && m.mode() & 0o7777 == 0o700,
        "header capture custody"
    );
    let h = capture_file(i, r, HEADERS, "retrieval.json")?;
    ensure!(
        h["schema"] == "foundation-e212-three-compact-finalized-headers-v1"
            && h["original_rpc"] == *rpc
            && h["comparison_invocation"] == FAILED_IID
            && h["endpoint"] == "https://api.mainnet-beta.solana.com"
            && h["classification"] == "unclassified"
            && h["records"].as_object().context("records")?.len() == 12,
        "header scope"
    );
    for k in [
        "source_accepted",
        "correction_authorized",
        "publication_authorized",
        "replay_admitted",
        "payload_read",
    ] {
        ensure!(h[k] == false, "no authority for {k}");
    }
    let mut observations = Vec::new();
    let mut records = BTreeMap::new();
    for (left, gap, right, height) in GAPS {
        let at = slots.partition_point(|&s| s < gap);
        ensure!(
            at > 0
                && slots.get(at - 1) == Some(&left)
                && slots.get(at) == Some(&right)
                && height == SEAM_HEIGHT + at as u64,
            "original finalized neighbors"
        );
        for (slot, last) in [(left, right), (left, 0), (gap, 0), (right, 0)] {
            let (id, method, params) = if last == 0 {
                (
                    format!("header-{slot}"),
                    "getBlock",
                    json!([slot,{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}]),
                )
            } else {
                (
                    format!("group-{slot}"),
                    "getBlocks",
                    json!([slot,last,{"commitment":"finalized"}]),
                )
            };
            let row = &h["records"][id.as_str()];
            let req = capture_file(i, &row["request"], HEADERS, &format!("{id}.request.json"))?;
            let res = capture_file(i, &row["response"], HEADERS, &format!("{id}.response.json"))?;
            ensure!(
                req == json!({"jsonrpc":"2.0","id":id,"method":method,"params":params})
                    && res["jsonrpc"] == "2.0"
                    && res["id"] == id
                    && (res.get("error").is_some() ^ res.get("result").is_some())
                    && (slot == gap || res.get("error").is_none()),
                "exact request-response binding"
            );
            if last == 0 {
                for key in ["transactions", "rewards"] {
                    ensure!(
                        res["result"][key].is_null() || res["result"][key] == json!([]),
                        "header only"
                    );
                }
            } else {
                let page = res["result"].as_array().context("neighbor census")?;
                let mut previous = left - 1;
                for entry in page {
                    let v = entry.as_u64().context("slot")?;
                    ensure!(previous < v && v <= right, "neighbor order");
                    previous = v;
                }
            }
            ensure!(
                records.insert(id, res).is_none(),
                "duplicate header response"
            );
        }
        observations.push(gap_observation(left, gap, right, height, &records)?);
    }
    ensure!(
        h["summary"] == json!(observations),
        "exact raw summary binding"
    );
    Ok(json!({"retrieval":r,"observations":observations,"raw_responses":records}))
}

fn candidate_set(finalized: &BTreeSet<u64>, found: &BTreeSet<u64>) -> Result<Vec<u64>> {
    ensure!(
        found.contains(&BOOT) && finalized.is_subset(found),
        "original slot no longer resolves"
    );
    let extras = found
        .difference(finalized)
        .copied()
        .filter(|&s| s != BOOT)
        .collect::<BTreeSet<_>>();
    let historical = BTreeSet::from(EXCLUSIONS);
    ensure!(
        historical.is_subset(&extras),
        "historical compact discrepancy disappeared"
    );
    let observed = extras.difference(&historical).copied().collect::<Vec<_>>();
    ensure!(
        observed == GAPS.map(|(_, s, _, _)| s),
        "failed comparison and raw scan disagree"
    );
    Ok(observed)
}

fn unclassified(v: &Value) -> Result<()> {
    ensure!(
        v["schema"] == "foundation-e212-three-compact-diagnostic-v1"
            && v["classification"] == "unclassified"
            && v["new_compact_only_slots"] == json!(GAPS.map(|(_, s, _, _)| s))
            && v["candidate_count"] == 3
            && v["collision_search_positions"] == 432000,
        "complete diagnostic"
    );
    for k in [
        "source_accepted",
        "source_qualified",
        "correction_authorized",
        "publication_authorized",
        "replay_admitted",
        "payload_read",
        "whole_cid_index_hashed",
        "normalization_authorized",
        "authenticated_gcs_checked",
    ] {
        ensure!(v[k] == false, "diagnostic cannot authorize {k}");
    }
    Ok(())
}

const EPOCH_FIRST: u64 = 212 * 432000;
const EPOCH_LAST: u64 = 213 * 432000 - 1;

// A matching CID need not be an original key. Keep all matching query paths,
// even when they use different rows, even outside the requested range.
fn annotate(trace: &mut Value, candidate: &Value, in_census: bool) -> Result<()> {
    let position = number(trace, "query_slot")?;
    ensure!(
        text(&trace["matched"], "cid_hex")? == text(&candidate["matched"], "cid_hex")?,
        "same lookup CID"
    );
    trace["in_requested_replay_range"] = json!((FIRST..=LAST).contains(&position));
    trace["recorded_finalized_in_bound_capture_or_prefix"] = json!(in_census);
    trace["same_bucket_descriptor"] = json!(
        trace["bucket_number"] == candidate["bucket_number"]
            && trace["bucket_descriptor_hex"] == candidate["bucket_descriptor_hex"]
    );
    trace["same_row"] = json!(trace["matched"] == candidate["matched"]);
    trace["same_truncated_hash"] = json!(
        trace["hash_width_bytes"] == candidate["hash_width_bytes"]
            && trace["truncated_hash"] == candidate["truncated_hash"]
    );
    trace["distinct_full_hash"] = json!(trace["full_hash"] != candidate["full_hash"]);
    Ok(())
}

const DIAG_DIR: &str =
    "/var/lib/jetstreamer/horizon212-after91692166-three-compact-diagnostic-dec13-v1";
const DIAG_IID: &str = "f8445c5117074492b3907e04ffa97e10";
const EDGE_HEADERS_SHA: &str = "229544ee70af42efdd722f3ced5ae0a212819888832f9d41d4b2ccf98cf393e8";
const AUDIT: &str = "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g";
const ALT_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/epoch212-alternate-finality-headers-dec13-v1";
const ALT_RELEASE: &str = "0e64c3d412e7709f45ab1596a9d9670e1d0806ab5279e05d59be005edd9cddf8";
const ALT_ACTOR: &str = "f92cb1307c053fbbe5712bfbf99f5694e9a92c0cc7148acbcff1ef0393401def";
const ALT_SLOTS: [u64; 3] = [91691175, 91804409, 91862028];
const RPC_ENDPOINT: &str = "https://api.mainnet-beta.solana.com";

struct Pair {
    gap: u64,
    alternate: u64,
    bucket: u64,
    truncated: u64,
    row: u64,
    hashes: [u64; 2],
    cid: &'static str,
    section: [u64; 3],
}
const PAIRS: [Pair; 3] = [
    Pair {
        gap: 91699447,
        alternate: 91691175,
        bucket: 32,
        truncated: 1654221,
        row: 12464542,
        hashes: [15684216117249261005, 3727361296142253517],
        cid: "0171122079b1a509e46f0792e11a456ef7ab984be075bb8b88c59c9ef3e5533f10d0ff36",
        section: [60581934141, 14700, 5827373122],
    },
    Pair {
        gap: 91700826,
        alternate: 91862028,
        bucket: 15,
        truncated: 11646448,
        row: 5901934,
        hashes: [12841638560988771824, 15064280804864669168],
        cid: "01711220385442f75f0bd38ceb5875f9c29cd79d5d7e468e8643b3d85c48732591d7aae9",
        section: [157302217528, 43493, 4218411694],
    },
    Pair {
        gap: 91712944,
        alternate: 91804409,
        bucket: 26,
        truncated: 2077786,
        row: 10176958,
        hashes: [18076448802929095770, 3193857853368546394],
        cid: "017112205eca158993bba2d43ffcec45c030967c634010e39a8e98a07f2a9c44ff6bae2d",
        section: [125074660773, 42057, 3394682410],
    },
];

fn diagnostic_pins() -> Value {
    json!({
        "accepted":reference(format!("{DIAG_DIR}/accepted-build.json"),"a50a91225be73edd62019fb59e2b148c983749bc628d0653be6e642c8c2ee03b"),
        "drain":reference(format!("{DIAG_DIR}/verified-drain.json"),"70e533f8b0d7fc799ac149d2a5a6a8d9bb75d6b00b9a607b8af594f8eff136a9"),
        "packet":reference(format!("{DIAG_DIR}/output/diagnostic.json"),"7b9726edd9fa9263124098fee2406f707c1371ba2dd86ddde6df0576e5e87c63"),
        "headers":reference(format!("{HEADERS}/retrieval.json"),EDGE_HEADERS_SHA),
        "headers_drain":reference(format!("{AUDIT}/212-three-compact-headers-resume-owner-dec13-v1/drain.json"),"427fab542dadb47c4bd8275134f002d56c1529a31dfb27660cd8a746d736ca0f")
    })
}

fn control(i: &mut Inputs, r: &Value) -> Result<Value> {
    let meta = fs::symlink_metadata(text(r, "path")?)?;
    ensure!(
        meta.uid() == 0
            && meta.gid() == 0
            && meta.mode() & 0o7777 == 0o400
            && meta.len() <= 1 << 20,
        "immutable owner metadata"
    );
    i.json(r)
}

fn accepted_diagnostic(i: &mut Inputs) -> Result<Value> {
    let pins = diagnostic_pins();
    let accepted = control(i, &pins["accepted"])?;
    let drained = control(i, &pins["drain"])?;
    let old = control(i, &pins["packet"])?;
    let edge = control(i, &pins["headers_drain"])?;
    unclassified(&old)?;
    ensure!(
        accepted["proposal"] == pins["packet"]
            && accepted["verified_drain"] == pins["drain"]
            && accepted["headers"] == pins["headers"]
            && old["independent_headers"]["retrieval"] == pins["headers"]
            && accepted["invocation_id"] == DIAG_IID
            && drained["invocation_id"] == DIAG_IID
            && accepted["unit"] == drained["unit"]
            && accepted["physically_drained"] == true
            && accepted["source_sha256"]
                == "41b0f0d5ed31f3c103060d7a4f1ba3d9acc57e582748a993cb91f405bc5a47ad"
            && accepted["tests_passed"] == true
            && accepted["normal_test_count"] == 18
            && accepted["ignored_selected_count"] == 2
            && drained["physically_drained"] == true
            && drained["pid1_success"] == accepted["pid1_success"]
            && text(&drained, "pid1_success")?.starts_with("s=")
            && drained["namespace_drained"]
                == json!({"consumers":[],"matching_mounts":[],"namespace_handles":[],"namespace_pids":[]})
            && edge["report"] == pins["headers"]
            && edge["summary"] == old["independent_headers"]["observations"]
            && edge["original_pid_drained"] == true
            && edge["cgroup_drained"] == true
            && text(&edge, "pid1_success")?.starts_with("s=")
            && old["existing_exclusions"] == json!(EXCLUSIONS)
            && old["alternate_slots_requiring_independent_finality"] == json!(ALT_SLOTS),
        "accepted diagnostic, edge retrieval and physical closure"
    );
    Ok(old)
}

// The only relocatable input is the identical checked-in basis file.
fn reproduced(old: &Value, actual: &Value) -> Result<()> {
    let mut p = actual.clone();
    let old_path = text(&old["basis"], "path")?;
    let new_path = text(&p["basis"], "path")?.to_owned();
    ensure!(
        old["basis"]["sha256"] == BASIS_SHA && p["basis"]["sha256"] == BASIS_SHA,
        "basis digest"
    );
    let refs = p["source_refs"]
        .as_object_mut()
        .context("source references")?;
    ensure!(
        refs.remove(&new_path) == Some(json!(BASIS_SHA))
            && refs.insert(old_path.to_owned(), json!(BASIS_SHA)).is_none(),
        "one basis path relocation"
    );
    p["basis"] = old["basis"].clone();
    ensure!(
        p == *old,
        "complete original refusal and diagnostic reproduced, including both original-index searches"
    );
    Ok(())
}

fn pair_policy(row: &Value, p: &Pair) -> Result<()> {
    let gap = p.gap;
    let (left, _, right, height) = GAPS.into_iter().find(|r| r.1 == gap).context("gap")?;
    let observation = &row["independent_header_observation"];
    ensure!(
        row["query_slot"] == gap
            && row["candidate_absent_from_finalized_census"] == true
            && row["nearby_finalized"]
                == json!({"previous_finalized_slot":left,"next_finalized_slot":right,"previous_block_height":height})
            && *observation
                == json!({"candidate":gap,"page":[left,right],"expected_pair":true,
            "bridge":true,"error_code":-32009,"header_returned":false}),
        "independently bridged finalized gap"
    );
    let a = &row["slot_index_trace"];
    let cid = &row["cid_index_trace"];
    let [offset, length, at] = p.section;
    ensure!(
        cid["query_cid_hex"] == p.cid
            && cid["section"]
                == json!({"offset":offset,"length":length,"end_exclusive":offset+length,"matched_row_offset":at})
            && cid["payload_read"] == false
            && cid["whole_index_hashed"] == false,
        "exact keyed CID extent"
    );
    let keys = row["same_cid_query_keys_in_full_epoch"]
        .as_array()
        .context("two query keys")?;
    let mut order = [gap, p.alternate];
    order.sort_unstable();
    ensure!(
        keys.len() == 2 && keys[0]["query_slot"] == order[0] && keys[1]["query_slot"] == order[1],
        "exact two matching full-epoch keys"
    );
    for (slot, expected) in [gap, p.alternate].into_iter().zip(p.hashes) {
        let t = keys
            .iter()
            .find(|t| t["query_slot"] == slot)
            .context("expected key")?;
        ensure!(
            t["key_hex"] == hex_bytes(&slot.to_le_bytes())
                && t["full_hash"] == expected
                && t["bucket_number"] == p.bucket
                && t["hash_width_bytes"] == 3
                && t["truncated_hash"] == p.truncated
                && expected & 0xff_ffff == p.truncated
                && t["matched"]["cid_hex"] == p.cid
                && t["matched"]["row_offset"] == p.row
                && t["matched"] == a["matched"]
                && t["bucket_descriptor_hex"] == a["bucket_descriptor_hex"]
                && t["steps"] == a["steps"]
                && t["same_bucket_descriptor"] == true
                && t["same_row"] == true
                && t["same_truncated_hash"] == true
                && t["distinct_full_hash"] == (slot != gap)
                && t["recorded_finalized_in_bound_capture_or_prefix"] == (slot == ALT_SLOTS[0]),
            "same truncated key path, distinct full slot hashes"
        );
        if slot == gap {
            ensure!(
                a.as_object()
                    .context("gap trace")?
                    .iter()
                    .all(|(k, v)| t[k.as_str()] == *v),
                "exact gap trace"
            );
        } else {
            ensure!(
                t["hash_preimage_hex"] != a["hash_preimage_hex"]
                    && t["full_hash"] != a["full_hash"],
                "distinct full preimages"
            );
        }
    }
    Ok(())
}

fn iid_policy(s: &str) -> Result<()> {
    ensure!(
        s.len() == 32
            && s.bytes().all(|b| matches!(b,b'0'..=b'9'|b'a'..=b'f'))
            && s.bytes().any(|b| b != b'0')
            && ![
                DIAG_IID,
                FAILED_IID,
                "aa96ddb07eb34eb9b743ab30485c406e",
                "92e97f926a554dd6ada58c96eab5863e"
            ]
            .contains(&s),
        "independent systemd invocation"
    );
    Ok(())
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

fn header_policy(slot: u64, h: &Value) -> Result<()> {
    ensure!(
        h.as_object().context("header object")?.len() == 5
            && h.get("blockTime").is_some()
            && (h["blockTime"].is_null() || h["blockTime"].is_i64())
            && (EPOCH_FIRST..slot).contains(&number(h, "parentSlot")?)
            && (1..=slot).contains(&number(h, "blockHeight")?)
            && h["blockhash"] != h["previousBlockhash"],
        "header-only result and earlier parent"
    );
    header_hash(text(h, "blockhash")?)?;
    header_hash(text(h, "previousBlockhash")?)?;
    Ok(())
}

fn ancestry(slot: u64, h: &Value, p: &Value, page: &Value, previous: (u64, u64)) -> Result<Value> {
    ensure!(ALT_SLOTS.contains(&slot), "unreviewed alternate");
    header_policy(slot, h)?;
    let parent = number(h, "parentSlot")?;
    header_policy(parent, p)?;
    let height = number(h, "blockHeight")?;
    let before = number(p, "blockHeight")?;
    ensure!(
        slot - parent <= 256 && before + 1 == height && h["previousBlockhash"] == p["blockhash"],
        "adjacent finalized headers"
    );
    let entries = page
        .as_array()
        .context("finalized alternate page")?
        .iter()
        .map(|v| v.as_u64().context("numeric page slot"))
        .collect::<Result<Vec<_>>>()?;
    let low = parent.min(slot - 4);
    ensure!(
        entries.iter().all(|n| (low..=slot + 4).contains(n))
            && entries.windows(2).all(|x| x[0] < x[1])
            && entries.windows(2).any(|x| x[0] == parent && x[1] == slot),
        "parent and alternate must be consecutive members of the finalized page"
    );
    if slot == ALT_SLOTS[0] {
        ensure!(
            height == 81895544
                && parent == 91691174
                && entries.iter().copied().eq(slot - 4..=slot + 4),
            "independent prefix heights and finalized bitmap"
        );
    } else {
        let (prior_slot, prior_height) = previous;
        ensure!(
            prior_slot < parent
                && prior_height < before
                && before - prior_height <= parent - prior_slot,
            "monotone finalized ancestry past the earlier confirmed alternate"
        );
    }
    Ok(
        json!({"slot":slot,"parent":parent,"block_height":height,"blockhash":h["blockhash"],
              "parent_blockhash":p["blockhash"],"page":page,"bridge":true}),
    )
}

fn rpc_query(slot: u64, parent: u64, n: usize) -> Result<Value> {
    ensure!(ALT_SLOTS.contains(&slot) && n < 3, "alternate query domain");
    if n == 0 || n == 1 {
        let (role, key) = if n == 0 {
            ("target", slot)
        } else {
            ("parent", parent)
        };
        ensure!(
            n == 0 || (slot - 256..slot).contains(&key),
            "parent request domain"
        );
        Ok(
            json!({"id":format!("{role}-{slot}"),"jsonrpc":"2.0","method":"getBlock",
            "params":[key,{"commitment":"finalized","maxSupportedTransactionVersion":0,"rewards":false,"transactionDetails":"none"}]}),
        )
    } else {
        ensure!((slot - 256..slot).contains(&parent), "page request domain");
        Ok(
            json!({"id":format!("page-{slot}"),"jsonrpc":"2.0","method":"getBlocks",
            "params":[parent.min(slot-4),slot+4,{"commitment":"finalized"}]}),
        )
    }
}

fn replay_record(doc: &Value, q: &Value, index: usize, prior_end: &mut u64) -> Result<Value> {
    ensure!(
        doc["schema"] == "foundation-e212-finalized-query-v1"
            && doc["release_sha256"] == ALT_RELEASE
            && doc["ordinal"] == index
            && doc["endpoint"] == RPC_ENDPOINT
            && doc["request"] == *q
            && doc["request_sha256"] == sha(&encoded(&doc["request"])?),
        "exact finalized request"
    );
    iid_policy(text(doc, "invocation_id")?)?;
    let raw = text(doc, "response_utf8")?.as_bytes();
    ensure!(!raw.is_empty() && raw.len() <= 8192, "bounded RPC metadata");
    let reply: Value = serde_json::from_slice(raw)?;
    ensure!(
        reply.as_object().context("reply object")?.len() == 3
            && reply["jsonrpc"] == "2.0"
            && reply["id"] == q["id"]
            && reply.get("result").is_some(),
        "successful exact RPC response"
    );
    let events = doc["attempts"].as_array().context("request attempts")?;
    ensure!(
        (1..=2).contains(&events.len()),
        "at most one transport retry"
    );
    for (k, event) in events.iter().enumerate() {
        let start = number(event, "started_ns")?;
        let end = number(event, "ended_ns")?;
        ensure!(
            event["attempt"] == k + 1
                && start > 0
                && start <= end
                && (*prior_end == 0
                    || start
                        .checked_sub(*prior_end)
                        .is_some_and(|d| d >= 4_000_000_000))
                && utc_seconds(text(event, "started_at")?)?
                    <= utc_seconds(text(event, "ended_at")?)?,
            "bounded monotonic request timing"
        );
        if k + 1 == events.len() {
            ensure!(
                event["status"] == 200
                    && event["response_sha256"] == sha(raw)
                    && event.get("retry").is_none(),
                "actual reply bytes and successful status"
            );
        } else {
            ensure!(
                (event["retry"] == "transport" && event.get("status").is_none())
                    || (event["retry"] == "http"
                        && matches!(number(event, "status")?, 408 | 429 | 500 | 502 | 503 | 504)),
                "transient failure only"
            );
        }
        *prior_end = end;
    }
    Ok(reply["result"].clone())
}

fn owner_proof(owner: &Value, r: &Value, alt: &Value) -> Result<()> {
    let iid = text(alt, "invocation_id")?;
    iid_policy(iid)?;
    ensure!(
        owner["schema"] == "foundation-212-headers-exit-v1"
            && owner["report"] == *r
            && owner["summary"] == alt["summary"]
            && owner["original_pid_drained"] == true
            && owner["cgroup_drained"] == true
            && text(owner, "pid1_success")?.starts_with("s=")
            && owner["invocation_id"] == iid,
        "exact owner invocation, successful PID 1 event and physical drain"
    );
    Ok(())
}

fn independently_finalized(i: &mut Inputs, r: &Value, owner_ref: &Value) -> Result<Value> {
    let owner_path = Path::new(text(owner_ref, "path")?);
    let parent = owner_path.parent().context("owner package")?;
    ensure!(
        owner_path.file_name().and_then(|n| n.to_str()) == Some("drain.json")
            && parent.parent() == Some(Path::new(AUDIT))
            && parent
                .file_name()
                .and_then(|n| n.to_str())
                .is_some_and(|s| s.starts_with("212-alternate-finality-")),
        "fixed owner drain package"
    );
    let owner = control(i, owner_ref)?;
    let meta = fs::symlink_metadata(ALT_ROOT)?;
    ensure!(
        meta.is_dir() && meta.uid() == 1000 && meta.gid() == 1000 && meta.mode() & 0o7777 == 0o700,
        "private alternate RPC evidence"
    );
    let alt = capture_file(i, r, ALT_ROOT, "retrieval.json")?;
    owner_proof(&owner, r, &alt)?;
    ensure!(
        alt["schema"] == "foundation-e212-alternate-finality-headers-v1"
            && alt["directory"] == json!([meta.dev(), meta.ino()])
            && alt["controls"] == diagnostic_pins()
            && alt["endpoint"] == RPC_ENDPOINT
            && alt["actor_sha256"] == ALT_ACTOR
            && alt["release_sha256"] == ALT_RELEASE
            && alt["classification"] == "unclassified"
            && alt["source_qualified"] == false
            && alt["correction_authorized"] == false
            && alt["publication_authorized"] == false
            && alt["replay_admitted"] == false
            && alt["payload_read"] == false,
        "independent finality receipt only"
    );
    let files = alt["records"]
        .as_array()
        .context("alternate request records")?;
    ensure!(
        files.len() == 9 && fs::read_dir(ALT_ROOT)?.count() == 10,
        "exact nine RPC records and receipt"
    );
    let retained = if alt["continuation"].is_null() {
        0
    } else {
        let prev = text(&alt["continuation"], "previous_invocation")?;
        iid_policy(prev)?;
        let n = number(&alt["continuation"], "retained")? as usize;
        ensure!(n <= 9 && alt["invocation_id"] != prev, "retained prefix");
        let retained = json!({"directory":alt["directory"],"files":&files[..n]});
        let prefix =
            json!({"prior_invocation":prev,"release_sha256":ALT_RELEASE,"retained":retained});
        ensure!(
            alt["continuation"]["prefix_sha256"] == sha(&encoded(&prefix)?),
            "exact preserved reply prefix"
        );
        n
    };
    let mut calls: Vec<String> = Vec::new();
    let mut end = 0;
    let mut results = Vec::new();
    let mut previous = (OTHER, 81948446);
    for (ix, slot) in ALT_SLOTS.into_iter().enumerate() {
        let mut rows = Vec::new();
        let mut parent = 0;
        for part in 0..3 {
            let index = ix * 3 + part;
            let file = &files[index];
            let doc = capture_file(i, file, ALT_ROOT, &format!("{index:02}.json"))?;
            let stamp = identity(&fs::symlink_metadata(text(file, "path")?)?);
            ensure!(
                file["identity"]
                    == json!([
                        stamp["device"],
                        stamp["inode"],
                        stamp["bytes"],
                        stamp["mtime_ns"],
                        stamp["ctime_ns"]
                    ]),
                "RPC evidence identity"
            );
            let iid = text(&doc, "invocation_id")?;
            ensure!(
                (index >= retained) == (alt["invocation_id"] == iid),
                "invocation prefix"
            );
            if calls.last().map(String::as_str) != Some(iid) {
                ensure!(!calls.iter().any(|v| v == iid), "no reused invocation");
                calls.push(iid.to_owned());
            }
            let q = rpc_query(slot, parent, part)?;
            let row = replay_record(&doc, &q, index, &mut end)?;
            if part == 0 {
                parent = number(&row, "parentSlot")?;
            }
            rows.push(row);
        }
        let edge = ancestry(slot, &rows[0], &rows[1], &rows[2], previous)?;
        if ix > 0 {
            previous = (slot, number(&edge, "block_height")?);
        }
        results.push(edge);
    }
    ensure!(
        alt["summary"] == json!(results)
            && alt["invocation_order"] == json!(calls)
            && fingerprint(&meta) == fingerprint(&fs::symlink_metadata(ALT_ROOT)?),
        "complete alternate summary"
    );
    Ok(
        json!({"retrieval":r,"drain":owner_ref,"invocation_id":alt["invocation_id"],"summary":results,"records":files}),
    )
}

// Callers must supply only a fully re-derived diagnostic and the independently
// validated alternate edges. No exclusions can be selected by an input packet.
fn certified_pairs(
    packet: &Value,
    finality: &Value,
    old: &Value,
    finalized: &BTreeSet<u64>,
) -> Result<Value> {
    let rows = packet["candidates"]
        .as_array()
        .context("collision candidates")?;
    let edges = finality["summary"]
        .as_array()
        .context("alternate results")?;
    ensure!(
        rows.len() == 3
            && edges.len() == 3
            && edges
                .iter()
                .map(|e| e["slot"].as_u64())
                .eq(ALT_SLOTS.map(Some)),
        "all three and only three matching alternatives"
    );
    let mut proof = Vec::new();
    for (p, row) in PAIRS.iter().zip(rows) {
        pair_policy(row, p)?;
        ensure!(!finalized.contains(&p.gap), "gap cannot be a finalized key");
        let edge = edges
            .iter()
            .find(|e| e["slot"] == p.alternate)
            .context("correct independent alternate")?;
        ensure!(
            edge["bridge"] == true
                && edge["page"]
                    .as_array()
                    .context("edge page")?
                    .contains(&json!(p.alternate)),
            "matched finalized query key"
        );
        if p.alternate == ALT_SLOTS[0] {
            let key = json!([p.alternate, p.section[0], p.section[1], p.cid]);
            ensure!(
                old.as_array()
                    .context("prior source rows")?
                    .iter()
                    .filter(|r| r[0] == p.alternate)
                    .eq([&key]),
                "verified prefix row retained exactly"
            );
            ensure!(
                finalized.range(p.alternate - 4..=p.alternate + 4).count() == 9
                    && finalized.range(p.alternate + 1..=SEAM).count() == 856
                    && edge["block_height"] == SEAM_HEIGHT - 856,
                "existing finalized prefix independently confirms alternate height"
            );
        } else {
            ensure!(
                p.alternate > LAST && !finalized.contains(&p.alternate),
                "no extension of the capture"
            );
        }
        proof.push(json!({"query_slot":p.gap,"matching_key":p.alternate,"bucket":p.bucket,"row":p.row,
            "full_hashes":p.hashes,"truncated_hash":p.truncated,"width_bytes":3,"cid_hex":p.cid,
            "section":row["cid_index_trace"]["section"],"independent_gap":row["independent_header_observation"],
            "independent_alternate":edge,"payload_read":false}));
    }
    Ok(json!(proof))
}

const ALT_KIT: &str = "/var/lib/jetstreamer/horizon212-after91692166-alternate-finality-dec13-v1";
const ALT_UNIT: &str = "qa-foundation-212-after91692166-alternate-finality-dec13-v1.service";
const ALT_IID: &str = "55314dfd4ae04d23aff2bca956782f7b";
const ALT_RETRIEVAL: &str = "56445593ec91db5425ff7e8ab19e58e6ac319ab8db037bd2c1063168a29d7ce4";
const ALT_OWNER: &str = "9f221f8f86793ff8f307db62636c17f92b399aaa448f4c9df15bd259f05099a8";
const ALT_PACKET: &str = "4dc2112b0c3eff00a05575b437dfdf43768971e015073c90b6b8b69a60c726d6";
const OFFLINE_ROOT: &str = "/var/lib/jetstreamer/horizon212-91720454-source-policy-build-dec13-v2";
const AUTH_ROOT: &str = "/var/lib/jetstreamer/horizon212-91720454-source-policy-qualify-dec13-v2";
const OFFLINE_UNIT: &str = "qa-foundation-212-91720454-source-policy-build-dec13-v2.service";
const COMPACT_SHA: &str = "64e38cb36f20b1a305655ba29952009380eed2b23d43d613b3b93c5fda2313f9";
const MEMBERSHIP_SHA: &str = "a2ec8ec282fb4bbe1cb82257d6e91465bbab416f8e49892c6327d8140ddf920c";
const NAMES_SHA: &str = "9977cbfb0d652961e285eb9377ed7d5cf8edca005b881d7438e09f74157a18fe";
const ROWS_SHA: &str = "137f2cdf3a239167c6f026ac1c19c00f4d17c858f2a5a9d433c51a00bc08797d";
const SKIPS: [u64; 7] = [
    91638123, 91647491, 91659980, 91686820, 91699447, 91700826, 91712944,
];
const EARLIEST_AUTH: u64 = 1_797_198_304;

// This policy has no access to an index writer. It only changes the boolean
// returned by seven exact lookups in one full retained-input generation.
fn reader_scope(
    index_epoch: u64,
    target_epoch: u64,
    first: u64,
    last: u64,
    compact_sha: &str,
) -> Result<&'static [u64]> {
    ensure!(
        (index_epoch, target_epoch, first, last) == (212, 212, FIRST, LAST)
            && compact_sha == COMPACT_SHA,
        "wrong index, epoch or reader bounds"
    );
    ensure!(
        &SKIPS[..4] == EXCLUSIONS.as_slice() && &SKIPS[4..] == PAIRS.map(|p| p.gap).as_slice(),
        "reader proof set"
    );
    Ok(&SKIPS)
}

fn reader_present(slot: u64, legacy: bool, finalized: bool, skipped: &[u64]) -> Result<bool> {
    ensure!(
        (FIRST..=LAST).contains(&slot) && skipped == SKIPS.as_slice(),
        "reader outside exact policy"
    );
    let observed = if skipped.contains(&slot) {
        ensure!(
            legacy && !finalized,
            "missing or now-finalized compact alias {slot}"
        );
        false
    } else {
        legacy
    };
    ensure!(observed == finalized, "unproved disagreement at {slot}");
    Ok(observed)
}

fn reader_policy(
    observed: &BTreeSet<u64>,
    finalized: &BTreeSet<u64>,
    index_sha: &str,
) -> Result<Value> {
    let skipped = reader_scope(212, 212, FIRST, LAST, index_sha)?;
    ensure!(
        observed.len() == 74108
            && observed.first() == Some(&BOOT)
            && observed.last() == Some(&LAST)
            && finalized.len() == 74100
            && finalized.contains(&ALT_SLOTS[0]),
        "exact coverage including real prefix alternate"
    );
    let mut allowed = 0;
    for slot in FIRST..=LAST {
        if reader_present(
            slot,
            observed.contains(&slot),
            finalized.contains(&slot),
            skipped,
        )? {
            allowed += 1;
        }
    }
    ensure!(allowed == 74100, "retained block count");
    Ok(
        json!({"schema":"foundation-e212-exact-reader-policy-v1","index_epoch":212,"target_epoch":212,
        "bounds":[FIRST,LAST],"compact_sha256":index_sha,"bitmap_sha256":MEMBERSHIP_SHA,
        "skip_only_on_legacy_hit":skipped,"source_query_count":84913,"legacy_hits":74107,
        "retained_blocks":allowed,"retained_skips":10813,"index_mutation":false,
        "other_windows_authorized":false,"parent_installed":false,"proof":alternate_pins()["comparison"]}),
    )
}

fn alternate_pins() -> Value {
    json!({
        "acceptance":reference(format!("{ALT_KIT}/accepted-build.json"),"7b54ea6292cb8fa037aa68482ff5abd70a21489f6c193831873d1c071db975b0"),
        "drain":reference(format!("{ALT_KIT}/verified-drain.json"),"35c83486bac6fba69ecdc8b13c9246fbf56103becb5d2e2e1ab8fdb1ae44e220"),
        "comparison":reference(format!("{ALT_KIT}/output/original-comparison.json"),ALT_PACKET),
        "retrieval":reference(format!("{ALT_ROOT}/retrieval.json"),ALT_RETRIEVAL),
        "owner":reference(format!("{AUDIT}/212-alternate-finality-owner-dec13-v1/drain.json"),ALT_OWNER)
    })
}

fn verified_exit(accepted: &Value, drain: &Value, unit: &str) -> Result<()> {
    let iid = text(accepted, "invocation_id")?;
    iid_policy(iid)?;
    ensure!(
        accepted["unit"] == unit
            && drain["unit"] == unit
            && drain["invocation_id"] == iid
            && drain["boot"] == SEAM_BOOT
            && drain["build"] == accepted["build"]
            && drain["launch"] == accepted["launch"]
            && accepted["launch"] == accepted["permit"]
            && drain["publication_authorized"] == false
            && drain["pid1_success"] == accepted["pid1_success"]
            && text(drain, "pid1_success")?.starts_with("s=")
            && drain["physically_drained"] == true
            && accepted["physically_drained"] == true
            && drain["namespace_drained"]
                == json!({"consumers":[],"matching_mounts":[],"namespace_handles":[],"namespace_pids":[]}),
        "exact comparison owner, PID 1 success and no consumers"
    );
    for field in [
        "source_accepted",
        "source_qualified",
        "correction_authorized",
        "publication_authorized",
        "replay_admitted",
        "payload_read",
        "whole_cid_index_hashed",
        "normalization_authorized",
        "authenticated_gcs_checked",
    ] {
        ensure!(accepted[field] == false, "unexpected authority {field}");
    }
    Ok(())
}

fn alternate_policy(accepted: &Value, drain: &Value, old: &Value) -> Result<()> {
    let pins = alternate_pins();
    verified_exit(accepted, drain, ALT_UNIT)?;
    ensure!(
        accepted["invocation_id"] == ALT_IID
            && accepted["mode"] == "verify"
            && accepted["schema"] == "foundation-e212-alternate-finality-bounded-v1"
            && accepted["source_revision"] == "daf6fd2e326058b51f3bfd81fa0f476cbf502e54"
            && accepted["source_sha256"]
                == "ddd1849e5bd03e1370b7d4081cd8d74f0b270351fbaf7a200b488f2fbb4b85ec"
            && accepted["artifact"]
                == reference(
                    format!("{ALT_KIT}/output/source"),
                    "f24e1b0b3fea26ee216ebd2a5aa0fa81339a6da73d63c542ae6f8dcff14aa8e4"
                )
            && accepted["verified_drain"] == pins["drain"]
            && accepted["proposal"] == pins["comparison"]
            && accepted["comparison_completed"] == true
            && accepted["tests_passed"] == true
            && accepted["normal_test_count"] == 23
            && accepted["ignored_selected_count"] == 3
            && accepted["prior_diagnostic"] == diagnostic_pins()
            && accepted["alternate"] == old["alternate_finality"]
            && accepted["alternate"]["retrieval"] == pins["retrieval"]
            && accepted["alternate"]["drain"] == pins["owner"],
        "accepted alternate-finality implementation and controls"
    );
    ensure!(
        old["source_refs"]
            .as_object()
            .context("closed source references")?
            .len()
            == 220
            && old["classification"] == "three-exact-compact-lookup-collisions"
            && old["all_exclusions"] == json!(SKIPS)
            && old["prior_exclusions"] == json!(EXCLUSIONS)
            && old["compact_only_new"] == json!(&SKIPS[4..])
            && old["car_end_exclusive"] == 77_228_057_912u64
            && old["indexed_new_bytes"] == 16_076_922_816u64
            && old["indexed_full_bytes"] == 48_238_353_652u64
            && old["finalized_bitmap"]
                == reference(format!("{ALT_KIT}/output/finalized.bits"), MEMBERSHIP_SHA)
            && old["checkpoint_names"]
                == reference(format!("{ALT_KIT}/output/epoch-hashes.txt"), NAMES_SHA)
            && old["source_rows"]
                == reference(
                    format!("{ALT_KIT}/output/compact-candidates.json"),
                    ROWS_SHA
                ),
        "prior index comparison and all prior exceptions"
    );
    Ok(())
}

fn accepted_alternate(i: &mut Inputs) -> Result<Value> {
    let pins = alternate_pins();
    let accepted = control(i, &pins["acceptance"])?;
    let drained = control(i, &pins["drain"])?;
    let old = control(i, &pins["comparison"])?;
    alternate_policy(&accepted, &drained, &old)?;
    Ok(old)
}

fn former_output(i: &mut Inputs, item: &Value, data: &[u8]) -> Result<()> {
    let m = fs::symlink_metadata(text(item, "path")?)?;
    ensure!(
        m.uid() == 0
            && m.gid() == 0
            && m.mode() & 0o7777 == 0o400
            && m.len() == data.len() as u64
            && i.bytes(item)?.as_slice() == data,
        "prior output bytes or custody changed"
    );
    Ok(())
}

fn bound_digest(s: &str) -> Result<()> {
    ensure!(
        s.len() == 64
            && s.bytes().all(|b| matches!(b,b'0'..=b'9'|b'a'..=b'f'))
            && s.bytes().any(|b| b != b'0'),
        "exact receipt digest"
    );
    Ok(())
}

fn precise_capture(v: &Value, field: &str) -> Result<u128> {
    let s = text(v, field)?;
    let seconds = utc_seconds(s)? as u128;
    let micros = if s.len() == 32 {
        s[20..26].parse::<u128>()?
    } else {
        0
    };
    Ok(seconds * 1_000_000 + micros)
}

fn system_micros() -> Result<u128> {
    Ok(std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)?
        .as_micros())
}

fn authenticated_window(joined: &Value, not_before: u64, now_us: u128) -> Result<()> {
    ensure!(
        not_before >= EARLIEST_AUTH
            && joined["rpc"] == reference(format!("{}/rpc.json", capture_root(LAST)?), BASE_RPC)
            && joined["through"] == LAST
            && joined["schema"] == "foundation-212-after91692166-finalized-capture-v1",
        "authenticated phase must follow the accepted alternate comparison and reuse its RPC"
    );
    fresh_metadata(joined, not_before, (now_us / 1_000_000).try_into()?)?;
    let sealed = precise_capture(joined, "authenticated_at")?;
    ensure!(sealed <= now_us, "future authentication timestamp");
    let objects = joined["objects"]
        .as_object()
        .context("six authenticated descriptions")?;
    ensure!(objects.len() == 6, "exact generation count");
    let mut stamp = u128::from(not_before) * 1_000_000;
    for key in [
        "bootstrap",
        "seam",
        "checkpoint-91699179",
        "checkpoint-91706305",
        "checkpoint-91713367",
        "checkpoint-91720454",
    ] {
        let row = &joined["objects"][key];
        let when = precise_capture(row, "captured_at")?;
        ensure!(
            when >= stamp
                && when <= sealed
                && now_us - when <= 1_800_000_000
                && row["authenticated"] == true
                && row["payload_bytes_read"] == 0,
            "ordered metadata only"
        );
        stamp = when;
    }
    Ok(())
}

struct Auth<'a> {
    build: &'a str,
    retrieval: &'a str,
    not_before: u64,
}

fn bind_offline(i: &mut Inputs, sha: &str, expected: &Value) -> Result<Value> {
    let binding = reference(format!("{OFFLINE_ROOT}/accepted-build.json"), sha);
    let prior = control(i, &binding)?;
    ensure!(
        prior["verified_drain"]["path"] == format!("{OFFLINE_ROOT}/verified-drain.json")
            && prior["proposal"]["path"]
                == format!("{OFFLINE_ROOT}/output/offline-comparison.json")
            && prior["artifact"]["path"] == format!("{OFFLINE_ROOT}/output/source")
            && std::env::current_exe()?.as_path() == Path::new(text(&prior["artifact"], "path")?),
        "same binary and actual offline acceptance"
    );
    let d = control(i, &prior["verified_drain"])?;
    verified_exit(&prior, &d, OFFLINE_UNIT)?;
    ensure!(
        prior["schema"] == "foundation-e212-reader-policy-bounded-v2"
            && prior["mode"] == "build"
            && prior["invocation_id"] != ALT_IID
            && prior["tests_passed"] == true
            && prior["comparison_completed"] == true
            && prior["prior_comparison"] == alternate_pins()
            && prior["failed_build_v1"]
                == reference(
                    format!("{AUDIT}/212-91720454-source-policy-build-failed-v1064-dec13-v1.json"),
                    "85480bdf4cf95b41d991f8d319a6439cb32921a57d1a4e9eb36f27efb9e9c901",
                )
            && prior["normal_test_count"] == 28
            && prior["ignored_selected_count"] == 4
            && prior.get("compiler_acceptance") == Some(&Value::Null)
            && prior.get("gcs") == Some(&Value::Null),
        "offline acceptance including all inherited and new tests"
    );
    let artifact = fs::symlink_metadata(text(&prior["artifact"], "path")?)?;
    ensure!(
        artifact.uid() == 0 && artifact.gid() == 0 && artifact.mode() & 0o7777 == 0o555,
        "sealed compiler artifact"
    );
    i.bytes(&prior["artifact"])?;
    let proof = control(i, &prior["proposal"])?;
    ensure!(
        proof == *expected,
        "independent offline reader comparison differs"
    );
    Ok(
        json!({"acceptance":binding,"drain":prior["verified_drain"],"comparison":prior["proposal"],"artifact":prior["artifact"]}),
    )
}

fn checked_join<'a>(offline: &Capture, fresh: &'a Capture) -> Result<&'a Value> {
    ensure!(
        offline.joined.is_none()
            && fresh.rpc == offline.rpc
            && fresh.slots == offline.slots
            && fresh.headers == offline.headers,
        "GCS join changed RPC metadata"
    );
    fresh.joined.as_ref().context("missing GCS capture")
}

fn verify(basis_path: &str, out: &Path, auth: Option<Auth<'_>>) -> Result<Value> {
    let header_sha = EDGE_HEADERS_SHA;
    let alternate_sha = ALT_RETRIEVAL;
    let drain_path = format!("{AUDIT}/212-alternate-finality-owner-dec13-v1/drain.json");
    let drain_sha = ALT_OWNER;
    let expected = if auth.is_some() {
        AUTH_ROOT
    } else {
        OFFLINE_ROOT
    };
    ensure!(
        out == Path::new(expected).join("output").as_path()
            && out.canonicalize()? == out
            && out.is_dir()
            && fs::symlink_metadata(out)?.uid() == 0
            && fs::symlink_metadata(out)?.mode() & 0o7777 == 0o700,
        "private canonical output for this phase"
    );
    for name in ["offline-comparison.json", "source-candidate.json"] {
        ensure!(!out.join(name).try_exists()?, "unused output paths");
    }
    if let Some(config) = &auth {
        bound_digest(config.build)?;
        bound_digest(config.retrieval)?;
        ensure!(
            config.not_before >= EARLIEST_AUTH && config.not_before <= now_seconds()?,
            "capture start"
        );
    }

    let mut i = Inputs::default();
    let basis_ref = reference(basis_path, BASIS_SHA);
    let basis = i.json(&basis_ref)?;
    let before = retained_stamps(&basis)?;
    let docs = historical(&mut i, &basis)?;
    let rpc_ref = reference(format!("{}/rpc.json", capture_root(LAST)?), BASE_RPC);
    let closure = original_failure(&mut i, &rpc_ref)?;
    let bound = self::capture(&mut i, &basis, LAST, &rpc_ref, false)?;
    ensure!(
        bound.slots.len() == 24700 && bound.joined.is_none(),
        "unchanged four-boundary census"
    );
    let extra_headers = independent(
        &mut i,
        &reference(format!("{HEADERS}/retrieval.json"), header_sha),
        &rpc_ref,
        &bound.slots,
    )?;
    let prefix = &basis["prefix"];
    let bits0 = i.bytes(&prefix["finalized_bitmap"])?;
    ensure!(sha(&bits0) == PREFIX_BITS_SHA, "original prefix");
    let bits = bitmap(&bits0, &bound.slots, LAST)?;
    ensure!(
        sha(&bits) == "a2ec8ec282fb4bbe1cb82257d6e91465bbab416f8e49892c6327d8140ddf920c",
        "exact combined bitmap"
    );
    let finalized = (FIRST..=LAST)
        .filter(|s| {
            let bit = (*s - FIRST) as usize;
            bits[bit / 8] & (1 << (bit % 8)) != 0
        })
        .collect::<BTreeSet<_>>();
    ensure!(finalized.len() == 74100, "all 74,100 finalized positions");
    let held = &basis["prior"]["held_inputs"];
    let slot_bytes = i.bytes(&held[2])?;
    let size = number(&held[3], "size")?;
    ensure!(
        slot_bytes.len() == 14609503 && size == 7736993734,
        "original index sizes"
    );
    let hits = compact_rows(&slot_bytes, BOOT, LAST)?;
    let refused = compare_presence(&bits, &hits, LAST, bound.slots.len())
        .expect_err("expected original refusal");
    ensure!(
        format!("Error: {refused}\n") == FAILED_TEXT,
        "reproduce only the observed refusal"
    );
    let observed = hits.iter().map(|(s, _)| *s).collect::<BTreeSet<_>>();
    let slots = candidate_set(&finalized, &observed)?;
    let file = File::open(text(&held[3], "path")?)?;
    ensure!(
        fingerprint(&file.metadata()?) == before[3],
        "original CID descriptor"
    );
    let prior_proof = collision_proof(
        &mut i,
        &docs["static_source"]["request"],
        &slot_bytes,
        &file,
        size,
    )?;
    ensure!(
        prior_proof == prefix["compact_correction"] && prefix["exclusions"] == json!(EXCLUSIONS),
        "preserve earlier proof and exclusions"
    );
    let epoch = compact_rows(&slot_bytes, EPOCH_FIRST, EPOCH_LAST)?;
    let mut rows = Vec::new();
    let mut requested = BTreeSet::new();
    for (index, slot) in slots.iter().copied().enumerate() {
        let (left, _, right, height) = GAPS[index];
        let (_, key) = hits
            .iter()
            .find(|(s, _)| *s == slot)
            .context("compact candidate")?;
        let primary = compact_trace(&slot_bytes, slot)?;
        let keyed = cid_trace(&file, size, key)?;
        let (offset, length) = cid_section(&file, size, key)?;
        ensure!(
            primary["matched"]["cid_hex"] == hex_bytes(key)
                && keyed["query_cid_hex"] == primary["matched"]["cid_hex"]
                && keyed["section"]["offset"] == offset
                && keyed["section"]["length"] == length,
            "exact CID row and extent"
        );
        let mut alternatives = Vec::new();
        for (other, other_key) in &epoch {
            if key != other_key {
                continue;
            }
            let mut trace = compact_trace(&slot_bytes, *other)?;
            annotate(&mut trace, &primary, finalized.contains(other))?;
            alternatives.push(trace);
            if *other != slot {
                requested.insert(*other);
            }
        }
        ensure!(
            alternatives
                .iter()
                .filter(|a| a["query_slot"] == slot)
                .count()
                == 1,
            "include candidate itself once"
        );
        rows.push(json!({"query_slot":slot,"candidate_absent_from_finalized_census":true,
            "classification":"unclassified","raw_payload_read":false,
            "slot_index_trace":primary,"cid_index_trace":keyed,"same_cid_query_keys_in_full_epoch":alternatives,
            "nearby_finalized":{"previous_finalized_slot":left,"next_finalized_slot":right,"previous_block_height":height},
            "independent_header_observation":extra_headers["observations"][index]}));
    }
    let packet = json!({"schema":"foundation-e212-three-compact-diagnostic-v1","epoch":212,
        "basis":basis_ref,"rpc":rpc_ref,"rpc_summary":bound.rpc["summary"],"headers":bound.headers,
        "independent_headers":extra_headers,"original_refusal":closure,
        "range":[FIRST,LAST],"new_bounds":[SEAM+1,LAST],"full_positions":84913,"full_blocks":74100,"full_skips":10813,
        "new_positions":28288,"new_blocks":24700,"new_skips":3588,"combined_bitmap_sha256":sha(&bits),
        "profile":basis["references"]["profile"],"registration":basis["references"]["launch"],
        "held_inputs":held,"closed_predecessor":basis["references"],"prior_compact_correction":prior_proof,
        "existing_exclusions":EXCLUSIONS,"new_compact_only_slots":slots,"all_compact_only_slots":EXCLUSIONS.iter().chain(slots.iter()).copied().collect::<Vec<_>>(),
        "candidate_count":rows.len(),"candidates":rows,"classification":"unclassified","complete_candidate_set":true,
        "collision_search_range":[EPOCH_FIRST,EPOCH_LAST],"collision_search_positions":432000,
        "alternate_slots_requiring_independent_finality":requested,"source_refs":i.refs,
        "source_accepted":false,"source_qualified":false,"correction_authorized":false,
        "publication_authorized":false,"replay_admitted":false,"payload_read":false,
        "whole_cid_index_hashed":false,"normalization_authorized":false,"authenticated_gcs_checked":false});
    unclassified(&packet)?;
    let accepted = accepted_diagnostic(&mut i)?;
    reproduced(&accepted, &packet)?;
    let alternate_ref = reference(format!("{ALT_ROOT}/retrieval.json"), alternate_sha);
    let owner_ref = reference(drain_path, drain_sha);
    let finality = independently_finalized(&mut i, &alternate_ref, &owner_ref)?;
    let old = i.json(&prefix["source_rows"])?;
    let proofs = certified_pairs(&packet, &finality, &old, &finalized)?;
    let supplemental = PAIRS.iter().map(|p| p.gap).collect::<BTreeSet<_>>();
    ensure!(
        supplemental.len() == 3 && supplemental.iter().copied().eq(slots.iter().copied()),
        "remove only the proved gap queries from the comparison input"
    );
    let policy = reader_policy(&observed, &finalized, &sha(&slot_bytes))?;
    let retained = hits
        .into_iter()
        .filter(|(slot, _)| !supplemental.contains(slot))
        .collect::<Vec<_>>();
    ensure!(
        retained
            .iter()
            .any(|(s, k)| *s == ALT_SLOTS[0] && hex_bytes(k) == PAIRS[0].cid),
        "real prefix slot cannot be filtered"
    );
    compare_presence(&bits, &retained, LAST, bound.slots.len())?;
    let (sections, car_end) = compare_sections(&file, size, &retained, &bound.slots, &old)?;
    let refs = &basis["references"];
    let inputs = held;
    let prior = prefix;
    let correction = prior_proof;
    let capture_ref = rpc_ref;
    let end = LAST;
    let cid = file;
    let authenticated = false;
    let old_names = String::from_utf8(i.bytes(&prior["checkpoint_names"])?)?;
    let (names, checkpoints) = names_and_obligations(&basis, &old_names, end, &bound.headers)?;
    let check = |i: &Inputs| -> Result<()> {
        i.recheck()?;
        ensure!(
            before == retained_stamps(&basis)? && fingerprint(&cid.metadata()?) == before[3],
            "held input or closed output drift"
        );
        Ok(())
    };
    check(&i)?;

    let bitmap_ref = reference(format!("{ALT_KIT}/output/finalized.bits"), MEMBERSHIP_SHA);
    let section_ref = reference(
        format!("{ALT_KIT}/output/compact-candidates.json"),
        ROWS_SHA,
    );
    let names_ref = reference(format!("{ALT_KIT}/output/epoch-hashes.txt"), NAMES_SHA);

    let count = bound.slots.len() as u64;
    let mut summary = bound.rpc["summary"].clone();
    summary["index_comparison_pending"] = json!(false);
    let packet = json!({
        "schema":"foundation-212-after91692166-alternate-finality-comparison-v1",
        "epoch":212,"bootstrap_slot":BOOT,"first_slot":FIRST,"last_slot":end,
        "source_bounds":[FIRST,end],"new_bounds":[SEAM+1,end],
        "profile":refs["profile"],"registration":refs["launch"],"basis":basis_ref,
        "capture":capture_ref,"headers":bound.headers,"summary":summary,"rpc_summary":bound.rpc["summary"],
        "held_inputs":inputs,"held_bootstrap":basis["prior"]["bootstrap_custody"],
        "held_bank":basis["prior"]["bootstrap_bank_witness"],
        "verified_archive":prior["archive"],"verified_manifest":prior["manifest"],
        "checkpoint_obligations":prior["checkpoint_obligations"],
        "new_checkpoint_requirements":checkpoints,"checkpoint_names":names_ref,
        "finalized_bitmap":bitmap_ref,"source_rows":section_ref,
        "prior_exclusions":EXCLUSIONS,
        "all_exclusions":EXCLUSIONS.iter().chain(supplemental.iter()).copied().collect::<Vec<_>>(),
        "compact_only_new":supplemental,"independent_collision_proofs":proofs,
        "alternate_finality":finality,"prior_diagnostic":diagnostic_pins(),
        "original_refusal":packet["original_refusal"],"diagnostic_reproduced":true,
        "prior_exclusions_preserved":true,"collision_search_positions":432000,
        "collision_search_range":[EPOCH_FIRST,EPOCH_LAST],"classification":"three-exact-compact-lookup-collisions",
        "car_payload_decoded":false,"payload_read":false,"whole_cid_index_hashed":false,
        "normalization_authorized":false,"source_accepted":false,"correction_authorized":false,"unresolved_compact_candidates":[],
        "compact_correction":correction,"car_start":OLD_CAR_END,"car_end_exclusive":car_end,
        "indexed_new_bytes":car_end-OLD_CAR_END,"indexed_full_bytes":OLD_CAR_BYTES+car_end-OLD_CAR_END,
        "full_positions":end-FIRST+1,"full_blocks":49_400+count,"full_skips":7_225+end-SEAM-count,
        "new_positions":end-SEAM,"new_blocks":count,"new_skips":end-SEAM-count,
        "future_strict_positions":56_625,"future_strict_blocks":49_400,"future_strict_skips":7225,
        "future_strict_raw_range":{"start":RAW_OPEN,"end_exclusive":RAW_SEAM},
        "closed_predecessor":{"terminal":refs["terminal"],"full_poh":refs["full_poh"],"strict_overlap":refs["strict"],
           "completion":refs["verification_completion"],"drain":refs["verification"],"collector":refs["collector_closure"],
           "launch":refs["verification_launch"],"admission":refs["verification_admission"],
           "watcher":docs["verification_admission"]["closure"]["watcher"],"pid1_exit":docs["terminal"]["pid1_exit"]},
        "prior_failed_guard_after_exit":basis["prior"]["guard_after_producer"],
        "target_blockhash":bound.headers[end.to_string()]["blockhash"],
        "terminal_accounts_hash":checkpoints[end.to_string()]["accounts_hash"],
        "snapshot_payload_bytes_to_transfer":0,"original_index_full_presence_verified":true,
        "original_suffix_sections_verified":true,"predecessor_full_poh_verified":true,
        "predecessor_strict_overlap_verified":true,"predecessor_collector_reconciled":true,
        "predecessor_pid1_and_physical_closure_verified":true,"held_input_identities_rechecked":true,
        "strict_all_record_fields_required":true,"raw_write_translation":false,
        "source_qualified":false,"authenticated_gcs_checked":authenticated,
        "successor_native_ready":false,"successor_full_poh_verified":false,
        "successor_strict_overlap_verified":false,"replay_admitted":false,"publication_authorized":false,
        "source_refs":i.refs
    });

    // Consume prior evidence only after reproducing its entire input map.
    let accepted = accepted_alternate(&mut i)?;
    reproduced(&accepted, &packet)?;
    former_output(&mut i, &bitmap_ref, &bits)?;
    former_output(&mut i, &section_ref, &encoded(&json!(sections))?)?;
    former_output(&mut i, &names_ref, names.as_bytes())?;
    ensure!(
        independently_finalized(&mut i, &alternate_ref, &owner_ref)? == finality,
        "alternate drift before output"
    );
    check(&i)?;

    let mut proof = packet;
    proof["schema"] = json!("foundation-e212-91720454-reader-comparison-v1");
    proof["prior_comparison"] = alternate_pins();
    proof["reader_policy"] = policy;
    ensure!(i.refs.len() == 226, "offline proof reference set");
    proof["source_refs"] = json!(i.refs);
    proof["gcs_required"] = json!(true);
    proof["index_mutation"] = json!(false);
    let Some(auth) = auth else {
        return output(&out.join("offline-comparison.json"), &encoded(&proof)?);
    };
    let offline = bind_offline(&mut i, auth.build, &proof)?;
    let retrieved = reference(
        format!("{}/retrieval.json", capture_root(LAST)?),
        auth.retrieval,
    );
    let fresh = self::capture(&mut i, &basis, LAST, &retrieved, true)?;
    let joined = checked_join(&bound, &fresh)?;
    authenticated_window(joined, auth.not_before, system_micros()?)?;
    proof["schema"] = json!("foundation-212-after91692166-retained-source-candidate-v2");
    proof["source"] = offline["comparison"].clone();
    proof["offline"] = offline;
    proof["capture"] = retrieved;
    proof["rpc"] = joined["rpc"].clone();
    proof["objects"] = joined["objects"].clone();
    proof["gcs_not_before_unix"] = json!(auth.not_before);
    proof["authenticated_at"] = joined["authenticated_at"].clone();
    proof["closure_binding"] = refs["collector_closure"].clone();
    ensure!(i.refs.len() == 237, "fully joined evidence reference set");
    proof["source_refs"] = json!(i.refs);
    proof["source_qualified"] = json!(true);
    proof["authenticated_gcs_checked"] = json!(true);
    let contents = encoded(&proof)?;
    check(&i)?;
    authenticated_window(joined, auth.not_before, system_micros()?)?;
    output(&out.join("source-candidate.json"), &contents)
}

unsafe extern "C" {
    fn geteuid() -> u32;
}

fn main() -> Result<()> {
    ensure!(
        unsafe { geteuid() } == 0,
        "root-only bounded source service"
    );
    let args = std::env::args().skip(1).collect::<Vec<_>>();
    let written = match args.as_slice() {
        [op, basis, out] if op == "offline" => verify(basis, Path::new(out), None)?,
        [op, basis, out, build, retrieval, start] if op == "qualify" => verify(
            basis,
            Path::new(out),
            Some(Auth {
                build,
                retrieval,
                not_before: start.parse()?,
            }),
        )?,
        _ => anyhow::bail!(
            "offline BASIS OUTPUT or qualify BASIS OUTPUT ACCEPTED_BUILD_SHA RETRIEVAL_SHA GCS_NOT_BEFORE_UNIX"
        ),
    };
    println!("{}", serde_json::to_string(&written)?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn checkpoint() -> Value {
        json!({"slot":SEAM,"accounts_hash":"5FXBLFkMpTiTTJjDhZxsd2prANdjUbWPkiq9D2x2Jy2t","bank_hash":"6RkkyzZWaXvBW3NdiFbqmsB2SezQLiCKZ3RTmoNeBZ3T","last_blockhash":"61dUtY75QELp8WJ9kGZ6kmu5PvEQyv1ChjN5hCWX931d","capitalization":501828327908516227u64,"transaction_count":24027467988u64,"tick_height":5868298688u64,"slot_complete":true,"next_write_version":RAW_SEAM,"write_count":172})
    }
    #[test]
    fn exact_ten_field_checkpoint_rejects_missing_extra_and_incomplete() {
        let v = checkpoint();
        assert!(exact_checkpoint(&v, SEAM).is_ok());
        for key in CHECKPOINT_KEYS {
            let mut bad = v.clone();
            bad.as_object_mut().unwrap().remove(key);
            assert!(exact_checkpoint(&bad, SEAM).is_err());
        }
        let mut extra = v.clone();
        extra["translated_raw_cursor"] = json!(0);
        assert!(exact_checkpoint(&extra, SEAM).is_err());
        let mut bad = v.clone();
        bad["slot_complete"] = json!(false);
        assert!(exact_checkpoint(&bad, SEAM).is_err());
        assert!(exact_checkpoint(&v, NEXT[0]).is_err());
    }
    fn unit(name: &str, iid: &str) -> Value {
        json!({"Id":name,"InvocationID":iid,"ActiveState":"inactive","MainPID":"0","ControlPID":"0","ControlGroup":"","Job":"","Result":"success","ExecMainStatus":"0"})
    }
    #[test]
    fn successful_unit_requires_exact_identity_and_complete_drain() {
        let v = unit(PRODUCER_UNIT, PRODUCER_IID);
        assert!(closed_unit(&v, PRODUCER_UNIT, PRODUCER_IID).is_ok());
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
            let mut bad = v.clone();
            bad[key] = json!("changed");
            assert!(closed_unit(&bad, PRODUCER_UNIT, PRODUCER_IID).is_err());
        }
    }
    #[test]
    fn raw_and_normalized_gcs_require_every_provided_identity_and_hash_alias() {
        let name = "91583512/hourly/snapshot-91692166-5FXBLFkMpTiTTJjDhZxsd2prANdjUbWPkiq9D2x2Jy2t.tar.zst";
        let generation = "1629232342933916";
        let size = 8672408392u64;
        let crc = "YoSOhQ==";
        let md5 = "F142sHRkFxmwdAljjdqJNw==";
        let check = |v: &Value| object_identity(v, name, generation, size, crc, md5);
        let normal = json!({"bucket":"mainnet-beta-ledger-us-ny5","name":name,"storage_url":format!("gs://mainnet-beta-ledger-us-ny5/{name}#{generation}"),"generation":generation,"size":size.to_string(),"crc32c_hash":crc,"md5_hash":md5});
        let raw = json!({"bucket":"mainnet-beta-ledger-us-ny5","name":name,"id":format!("mainnet-beta-ledger-us-ny5/{name}/{generation}"),"generation":1629232342933916u64,"size":size,"crc32c":crc,"md5Hash":md5});
        assert!(check(&normal).is_ok());
        assert!(check(&raw).is_ok());
        let mut both = normal.clone();
        for key in ["id", "crc32c", "md5Hash"] {
            both[key] = raw[key].clone();
        }
        assert!(check(&both).is_ok());
        for key in [
            "bucket",
            "name",
            "generation",
            "size",
            "storage_url",
            "id",
            "crc32c_hash",
            "crc32c",
            "md5_hash",
            "md5Hash",
        ] {
            for value in [Value::Null, json!("changed")] {
                let mut bad = both.clone();
                bad[key] = value;
                assert!(check(&bad).is_err(), "{key}");
            }
        }
        for (source, keys) in [
            (&normal, ["storage_url", "crc32c_hash", "md5_hash"]),
            (&raw, ["id", "crc32c", "md5Hash"]),
        ] {
            for key in keys {
                let mut bad = source.clone();
                bad.as_object_mut().unwrap().remove(key);
                assert!(check(&bad).is_err());
            }
        }
        for key in ["generation", "size"] {
            for value in [
                json!(true),
                json!(1.0),
                json!("+1"),
                json!(" 1"),
                json!("١"),
            ] {
                let mut bad = normal.clone();
                bad[key] = value;
                assert!(check(&bad).is_err());
            }
        }
    }
    #[test]
    fn compact_bounds_and_unknown_layouts_fail_closed() {
        for bytes in [vec![], vec![0; 25], b"compiszd".to_vec()] {
            assert!(compact_rows(&bytes, FIRST, SEAM).is_err());
        }
        let mut bytes = vec![0; 41];
        bytes[..8].copy_from_slice(b"compiszd");
        bytes[8..12].copy_from_slice(&13u32.to_le_bytes());
        bytes[12..20].copy_from_slice(&36u64.to_le_bytes());
        bytes[20..24].copy_from_slice(&1u32.to_le_bytes());
        bytes[24] = 1;
        assert!(compact_rows(&bytes, 211 * 432000, SEAM).is_err());
        assert!(compact_rows(&bytes, FIRST, 213 * 432000).is_err());
    }
    fn test_trace(s: u64, hash: u64) -> Value {
        json!({"query_slot":s,"full_hash":hash,"bucket_number":6,"hash_width_bytes":3,"hash_preimage_hex":s.to_string(),"bucket_descriptor_hex":"bound",
     "truncated_hash":5974270,"matched":{"row_offset":2366545,"cid_hex":COLLIDING_CID}})
    }
    #[test]
    fn exact_low_24_bit_collision_only() {
        let a = test_trace(GAP, 3361623920743229694);
        let b = test_trace(OTHER, 18236257295625038078);
        trace_policy(&a, &b).unwrap();
        assert!(trace_policy(&b, &a).is_err());
        for key in [
            "query_slot",
            "full_hash",
            "bucket_number",
            "hash_width_bytes",
            "truncated_hash",
            "matched",
            "bucket_descriptor_hex",
        ] {
            let mut bad = b.clone();
            bad[key] = Value::Null;
            assert!(trace_policy(&a, &bad).is_err());
        }
        for key in ["row_offset", "cid_hex"] {
            let mut bad = a.clone();
            bad["matched"][key] = Value::Null;
            assert!(trace_policy(&bad, &b).is_err());
        }
    }
    fn test_headers() -> BTreeMap<String, Value> {
        serde_json::from_value(json!({
     "header-91686815":{"result":{"blockHeight":81891746,"blockhash":"FhWUikEikJ22WpfdM63dMqYTQn3hnHM6FQuqqrcTkqz4"}},
     "header-91686824":{"result":{"blockHeight":81891747,"parentSlot":91686815,"previousBlockhash":"FhWUikEikJ22WpfdM63dMqYTQn3hnHM6FQuqqrcTkqz4","blockhash":"GH6BcL4xtCAiYLyeGgpJCv2apbsQR9Kx3wK95hSjKwSb"}},
     "header-91686820":{"error":{"code":-32009}},
     "header-91751825":{"result":{"blockHeight":81948446,"parentSlot":91751824,"blockhash":"EmiVGwi4wt6jgrWbMqoRUnDYDnrX5APmj4Ds5qcpUn3e"}},
     "group-91686815":{"result":[91686815,91686824]},
     "group-91751821":{"result":[91751821,91751822,91751823,91751824,91751825,91751826,91751827,91751829]}
    })).unwrap()
    }
    #[test]
    fn independent_headers_require_both_edges_and_actual_alternate() {
        let h = test_headers();
        headers_policy(&h).unwrap();
        for k in h.keys() {
            let mut bad = h.clone();
            bad.remove(k);
            assert!(headers_policy(&bad).is_err());
        }
        for field in [
            "previousBlockhash",
            "parentSlot",
            "blockhash",
            "blockHeight",
        ] {
            let mut bad = h.clone();
            bad.get_mut("header-91686824").unwrap()["result"][field] = Value::Null;
            assert!(headers_policy(&bad).is_err());
        }
        let mut bad = h.clone();
        bad.get_mut("header-91686820").unwrap()["result"] = json!({});
        assert!(headers_policy(&bad).is_err());
    }
    #[test]
    fn missing_slot_error_cannot_prove_a_gap_alone() {
        let mut h = test_headers();
        h.get_mut("group-91686815").unwrap()["result"] = json!([91686815, GAP, 91686824]);
        assert!(headers_policy(&h).is_err());
        let mut h = test_headers();
        h.get_mut("header-91686820").unwrap()["error"]["code"] = json!(-32001);
        assert!(headers_policy(&h).is_err());
    }
    #[test]
    fn diagnostic_grants_no_replay_or_correction_authority() {
        let mut v = json!({"schema":"foundation-212-91692166-compact-candidates-diagnostic-v1","epoch":212,"range":[FIRST,SEAM],"full_positions":56625,"complete_candidate_set":true,"classification":"unclassified-compact-only-candidates"});
        let keys = [
            "source_accepted",
            "correction_authorized",
            "replay_admitted",
            "publication_authorized",
            "payload_read",
            "whole_cid_index_hashed",
        ];
        for k in keys {
            v[k] = json!(false);
        }
        diagnostic_policy(&v).unwrap();
        for k in keys {
            let mut changed = v.clone();
            changed[k] = json!(true);
            assert!(diagnostic_policy(&changed).is_err());
        }
    }

    #[test]
    fn only_the_two_reviewed_targets_are_accepted() {
        assert_eq!(checkpoints(NEXT[0]).unwrap(), &NEXT[..1]);
        assert_eq!(checkpoints(NEXT[3]).unwrap(), &NEXT[..]);
        for value in [
            SEAM,
            NEXT[0] - 1,
            NEXT[0] + 1,
            NEXT[1],
            NEXT[2],
            NEXT[3] + 1,
            OTHER,
        ] {
            assert!(capture_root(value).is_err());
        }
    }

    fn synthetic_prefix() -> Vec<u8> {
        let mut bits = vec![0; 7079];
        let mut desired = BTreeSet::from([91_686_815u64, 91_686_824, SEAM]);
        for slot in FIRST..SEAM {
            if desired.len() == 49_400 {
                break;
            }
            if !EXCLUSIONS.contains(&slot) {
                desired.insert(slot);
            }
        }
        for slot in desired {
            let bit = (slot - FIRST) as usize;
            bits[bit / 8] |= 1 << (bit % 8);
        }
        bits
    }

    #[test]
    fn non_byte_aligned_prefix_carries_the_first_suffix_position() {
        let old = synthetic_prefix();
        assert_eq!((SEAM - FIRST + 1) % 8, 1);
        let hits = bitmap(
            &old,
            &[SEAM + 1, SEAM + 7, SEAM + 8, SEAM + 9, NEXT[0]],
            NEXT[0],
        )
        .unwrap();
        assert_eq!(hits[7078], 0b10000011);
        assert_eq!(hits[7079], 0b00000011);
        assert_eq!(hits[..7078], old[..7078]);
        for last in [0, 3, 255] {
            let mut bad = old.clone();
            bad[7078] = last;
            assert!(bitmap(&bad, &[SEAM + 1, NEXT[0]], NEXT[0]).is_err());
        }
        assert!(bitmap(&old, &[SEAM, NEXT[0]], NEXT[0]).is_err());
    }

    #[test]
    fn all_four_exclusions_and_only_those_exclusions_are_required() {
        let slots = [SEAM + 1, NEXT[0]];
        let bits = bitmap(&synthetic_prefix(), &slots, NEXT[0]).unwrap();
        let mut rows: Vec<(u64, Vec<u8>)> = (BOOT..=NEXT[0])
            .filter(|&s| {
                if s == BOOT || EXCLUSIONS.contains(&s) {
                    return true;
                }
                let bit = (s - FIRST) as usize;
                bits[bit / 8] & (1 << (bit % 8)) != 0
            })
            .map(|slot| (slot, vec![]))
            .collect();
        assert!(compare_presence(&bits, &rows, NEXT[0], slots.len()).is_ok());
        for omitted in [BOOT, GAP, SEAM, SEAM + 1, NEXT[0]] {
            let mut broken = rows.clone();
            broken.retain(|r| r.0 != omitted);
            assert!(compare_presence(&bits, &broken, NEXT[0], slots.len()).is_err());
        }
        rows.push((SEAM + 2, vec![]));
        assert!(compare_presence(&bits, &rows, NEXT[0], slots.len()).is_err());
    }

    #[test]
    fn all_intermediate_headers_and_heights_must_match() {
        let old = json!({"blockHeight":SEAM_HEIGHT,"blockhash":"verified"});
        let basis = json!({"prefix":{"terminal_header":old}});
        let slots = [SEAM + 2, NEXT[0], NEXT[1], NEXT[2], NEXT[3]];
        let mut headers = BTreeMap::from([(SEAM, old)]);
        let mut prior = SEAM;
        for (n, slot) in slots.iter().enumerate() {
            let hash = headers[&prior]["blockhash"].clone();
            headers.insert(
                *slot,
                json!({"blockHeight":SEAM_HEIGHT+n as u64+1,"parentSlot":prior,
                "previousBlockhash":hash,"blockhash":slot.to_string()}),
            );
            prior = *slot;
        }
        let good = suffix_summary(&basis, NEXT[3], &slots, &headers).unwrap();
        assert_eq!(good["new_positions"], 28288);
        assert_eq!(good["full_positions"], 84913);
        assert_eq!(good["first_new"], SEAM + 2);
        for slot in slots {
            for key in ["parentSlot", "previousBlockhash", "blockHeight"] {
                let mut bad = headers.clone();
                bad.get_mut(&slot).unwrap()[key] = Value::Null;
                assert!(suffix_summary(&basis, NEXT[3], &slots, &bad).is_err());
            }
        }
        assert!(suffix_summary(&basis, NEXT[3], &[SEAM + 2, NEXT[3]], &headers).is_err());
    }

    #[test]
    fn independent_gcs_window_rejects_replay_and_futures() {
        let t = "2026-12-13T17:22:01.831657+00:00";
        let n = 1_797_182_521u64;
        assert_eq!(utc_seconds(t).unwrap(), n);
        for bad in [
            "",
            "2026-02-29T17:22:01+00:00",
            "2026-12-13T17:22:60+00:00",
            "2026-12-13T17:22:01+01:00",
            "2026-12-13T17:22:01.00000x+00:00",
        ] {
            assert!(utc_seconds(bad).is_err());
        }
        let r = json!({"authenticated_at":t,"objects":{"seam":{"captured_at":t}}});
        assert!(fresh_metadata(&r, n, n + 1800).is_ok());
        for (lo, now) in [(n - 1, n), (n + 1, n + 10), (n, n - 1), (n, n + 1801)] {
            assert!(fresh_metadata(&r, lo, now).is_err());
        }
        let mut bad = r.clone();
        bad["objects"]["seam"]["captured_at"] = json!("2026-12-13T17:21:59+00:00");
        assert!(fresh_metadata(&bad, n, n).is_err());
    }

    #[test]
    fn pid1_success_requires_the_actual_boot_unit_and_invocation() {
        let event = json!({"_PID":"1","_BOOT_ID":SEAM_BOOT,"UNIT":COLLECT,"INVOCATION_ID":COLLECT_IID,
            "MESSAGE_ID":"7ad2d189f7e94e70a38c781354912448","__CURSOR":"proof","__MONOTONIC_TIMESTAMP":"25"});
        assert_eq!(pid1_event(&event, COLLECT, COLLECT_IID, true).unwrap(), 25);
        for key in event.as_object().unwrap().keys() {
            let mut bad = event.clone();
            bad[key.as_str()] = Value::Null;
            assert!(pid1_event(&bad, COLLECT, COLLECT_IID, true).is_err());
        }
        assert!(pid1_event(&event, COLLECT, VERIFY_IID, true).is_err());
        assert!(pid1_event(&event, COLLECT, COLLECT_IID, false).is_err());
    }

    #[test]
    #[ignore = "admitted root check with CWD set to the SHA-bound source package"]
    fn actual_prior_closed_receipts_and_identity_negatives() -> Result<()> {
        let mut inputs = Inputs::default();
        let path = std::env::current_dir()?.join("basis.json");
        let basis = inputs.json(&reference(path, BASIS_SHA))?;
        let docs = historical(&mut inputs, &basis)?;
        let refs = &basis["references"];
        for key in [
            "collector_invocation",
            "worker_invocation",
            "verified_positions",
            "overlap",
            "collector_start",
            "collector_end",
            "collector_record",
            "worker_success",
            "worker_state",
            "collector_state",
            "full_poh",
            "strict",
            "verification",
        ] {
            let mut bad = docs["collector_closure"].clone();
            bad[key] = Value::Null;
            assert!(collector_policy(&bad, &docs["verification"], refs).is_err());
        }
        for key in [
            "InvocationID",
            "ExecMainStatus",
            "ExecMainStartTimestampMonotonic",
            "ControlGroup",
            "MainPID",
        ] {
            let mut bad = docs["terminal"].clone();
            bad["guard"][key] = Value::Null;
            assert!(historical_producer(&basis, &bad, &docs["profile"], &docs["launch"]).is_err());
        }
        for (name, key) in [
            ("full_poh", "verifier_invocation"),
            ("full_poh", "positions"),
            ("strict", "successor_archive"),
            ("strict", "raw_write_end_exclusive"),
            ("verification_completion", "full_poh"),
            ("verification", "launch"),
            ("verification_launch", "owner"),
            ("verification_admission", "closure"),
        ] {
            let mut bad = docs.clone();
            bad[name][key] = Value::Null;
            assert!(
                full_and_strict(
                    refs,
                    &bad["profile"],
                    &bad["terminal"],
                    &bad["source_candidate"],
                    &bad["full_poh"],
                    &bad["strict"],
                    &bad["verification_completion"],
                    &bad["verification"],
                    &bad["verification_launch"],
                    &bad["verification_admission"]
                )
                .is_err()
            );
        }
        for key in CHECKPOINT_KEYS {
            let mut bad = docs["terminal"].clone();
            bad["private_output"]["terminal_checkpoint"][key] = Value::Null;
            assert!(historical_checkpoints(&docs["profile"], &bad, &basis["prefix"]).is_err());
        }
        for (document, field) in [
            ("profile", "readonly_bindings"),
            ("profile", "bootstrap_bank_witness"),
            ("preflight", "positive_worker_eof_reaped"),
            ("preflight", "protocol_frames_sent"),
            ("parent_confirmation", "interrupted_parent"),
            ("parent_verified_drain", "invocation"),
            ("parent_verified_drain", "mount_drained"),
            ("parent_verified_drain", "cgroup_drained"),
            ("compiled_source", "parent"),
            ("static_source", "request"),
            ("static_source", "original_index_full_presence_verified"),
            ("source_candidate", "compact_correction"),
            ("source_candidate", "all_exclusions"),
            ("source_candidate", "raw_write_translation"),
            ("capture", "boundaries"),
        ] {
            let mut changed = docs.clone();
            changed[document][field] = Value::Null;
            assert!(
                source_policy(&basis, &changed).is_err(),
                "{document}/{field}"
            );
        }
        let bits = inputs.bytes(&basis["prefix"]["finalized_bitmap"])?;
        let names = String::from_utf8(inputs.bytes(&basis["prefix"]["checkpoint_names"])?)?;
        assert_eq!(sha(&bits), PREFIX_BITS_SHA);
        for end in [NEXT[0], NEXT[3]] {
            let mut headers = json!({});
            for slot in checkpoints(end)? {
                headers[slot.to_string()] = json!({"blockhash":"synthetic","blockHeight":1});
            }
            let (_, obligations) = names_and_obligations(&basis, &names, end, &headers)?;
            assert_eq!(
                obligations.as_object().unwrap().len(),
                checkpoints(end)?.len()
            );
        }
        let extended = bitmap(&bits, &[SEAM + 1, NEXT[0]], NEXT[0])?;
        assert_eq!(extended[7078], 3);
        inputs.recheck()
    }

    #[test]
    fn refusal_requires_exact_unmodified_difference() -> Result<()> {
        let wanted = BTreeSet::from([SEAM, LAST]);
        let gaps = GAPS.map(|(_, s, _, _)| s);
        let found = wanted
            .iter()
            .copied()
            .chain([BOOT])
            .chain(EXCLUSIONS)
            .chain(gaps)
            .collect::<BTreeSet<_>>();
        assert_eq!(candidate_set(&wanted, &found)?, gaps);
        for position in &found {
            let mut changed = found.clone();
            changed.remove(position);
            assert!(candidate_set(&wanted, &changed).is_err());
        }
        let mut extra = found.clone();
        extra.insert(SEAM + 2);
        assert!(candidate_set(&wanted, &extra).is_err());
        Ok(())
    }

    #[test]
    fn missing_header_is_not_a_linked_gap() -> Result<()> {
        let fake = |height: u64, hash: &str| json!({"result":{"blockHeight":height,"parentSlot":40,"blockhash":hash,"previousBlockhash":"left"}});
        let mut replies = BTreeMap::from([
            ("group-40".into(), json!({"result":[40,43]})),
            ("header-40".into(), fake(100, "left")),
            ("header-41".into(), json!({"error":{"code":-32009}})),
            ("header-43".into(), fake(101, "right")),
        ]);
        let observation = gap_observation(40, 41, 43, 100, &replies)?;
        assert!(
            observation["bridge"] == true
                && observation["expected_pair"] == true
                && observation["header_returned"] == false
        );
        for (key, value) in [
            ("blockHeight", json!(102)),
            ("parentSlot", json!(41)),
            ("previousBlockhash", json!("different")),
        ] {
            let mut changed = replies.clone();
            changed.get_mut("header-43").unwrap()["result"][key] = value;
            assert_eq!(gap_observation(40, 41, 43, 100, &changed)?["bridge"], false);
        }
        replies.get_mut("group-40").unwrap()["result"] = json!([40, 41, 43]);
        assert_eq!(
            gap_observation(40, 41, 43, 100, &replies)?["expected_pair"],
            false
        );
        replies.insert("header-41".into(), fake(101, "unexpected"));
        assert_eq!(
            gap_observation(40, 41, 43, 100, &replies)?["header_returned"],
            true
        );
        replies.insert("header-41".into(), json!({"error":{"code":-32005}}));
        assert!(gap_observation(40, 41, 43, 100, &replies).is_err());
        replies.remove("header-43");
        assert!(gap_observation(40, 41, 43, 100, &replies).is_err());
        Ok(())
    }

    #[test]
    fn alternate_keys_do_not_grant_any_authority() -> Result<()> {
        let packet = json!({"schema":"foundation-e212-three-compact-diagnostic-v1","classification":"unclassified",
            "candidate_count":3,"collision_search_positions":432000,"new_compact_only_slots":[91699447,91700826,91712944],
            "source_accepted":false,"source_qualified":false,"correction_authorized":false,"publication_authorized":false,
            "replay_admitted":false,"payload_read":false,"whole_cid_index_hashed":false,"normalization_authorized":false,"authenticated_gcs_checked":false});
        unclassified(&packet)?;
        for key in packet.as_object().unwrap().keys() {
            let mut bad = packet.clone();
            bad[key.as_str()] = json!(true);
            assert!(unclassified(&bad).is_err());
        }
        Ok(())
    }

    #[test]
    fn distinguish_same_cid_from_same_row() -> Result<()> {
        let a = test_trace(GAP, 3361623920743229694);
        let mut b = test_trace(OTHER, 18236257295625038078);
        annotate(&mut b, &a, false)?;
        assert!(
            b["same_row"] == true
                && b["same_bucket_descriptor"] == true
                && b["distinct_full_hash"] == true
        );
        b["matched"]["row_offset"] = json!(1);
        annotate(&mut b, &a, false)?;
        assert_eq!(b["same_row"], false);
        b["matched"]["cid_hex"] = json!("wrong");
        assert!(annotate(&mut b, &a, false).is_err());
        Ok(())
    }

    #[test]
    #[ignore = "admitted read-only verification of the exact failed comparison"]
    fn genuine_comparison_failed_and_drained() -> Result<()> {
        let mut i = Inputs::default();
        let rpc = reference(format!("{}/rpc.json", capture_root(LAST)?), BASE_RPC);
        let proof = original_failure(&mut i, &rpc)?;
        let actual = i.json(&proof["drain"])?;
        for key in [
            "invocation_id",
            "unit",
            "boot",
            "start_ticks",
            "physical_drain",
            "unclassified",
            "comparison_accepted",
            "source_qualified",
            "publication_authorized",
            "replay_admitted",
        ] {
            let mut bad = actual.clone();
            bad[key] = Value::Null;
            assert!(refusal(&bad).is_err());
        }
        for key in [
            "MainPID",
            "ExecMainPID",
            "InvocationID",
            "NRestarts",
            "ExecMainStatus",
            "ControlGroup",
            "Job",
        ] {
            let mut bad = actual.clone();
            bad["owner"][key] = Value::Null;
            assert!(refusal(&bad).is_err());
        }
        for index in 0..3usize {
            for key in [
                "INVOCATION_ID",
                "UNIT",
                "MESSAGE_ID",
                "_BOOT_ID",
                "__CURSOR",
                "__MONOTONIC_TIMESTAMP",
            ] {
                let mut bad = actual.clone();
                bad["journal"][index][key] = Value::Null;
                assert!(refusal(&bad).is_err());
            }
        }
        i.recheck()
    }

    const HA: &str = "FdYmqj2w3cC2f5H7CyFMhGpawiyCrTLkmN8oNPMRnj3B";
    const HB: &str = "QcJh8eLDqRcuXa5mfzmRyFqSGz6PCkfDg3bab4BojXD";
    const HC: &str = "6GwqmWma5jX2AKCTGZq1XP4GZrwro42gj4DuykYCsN12";
    fn sample_header(slot: u64, height: u64, hash: &str, previous: &str) -> Value {
        json!({"parentSlot":slot,"blockHeight":height,"blockTime":1630000000,"blockhash":hash,"previousBlockhash":previous})
    }

    #[test]
    fn finalized_alternate_requires_linked_parent_and_unbroken_page() -> Result<()> {
        let h = sample_header(91804390, 81990000, HA, HB);
        let p = sample_header(91804389, 81989999, HB, HC);
        let check = |target: &Value, previous: &Value, page: &Value| {
            ancestry(91804409, target, previous, page, (OTHER, 81948446))
        };
        let page = json!([91804390, 91804409, 91804410]);
        check(&h, &p, &page)?;
        for bad in [
            json!([91804409]),
            json!([91804390, 91804408, 91804409]),
            json!([91804390, 91804409, 91804409]),
            json!([91804390, 91804409, 91804414]),
            json!([91804389, 91804390, 91804409]),
        ] {
            assert!(check(&h, &p, &bad).is_err());
        }
        for (k, v) in [
            ("blockHeight", json!(81990001)),
            ("parentSlot", json!(91804391)),
            ("previousBlockhash", json!(HC)),
            ("blockhash", json!("garbage")),
            ("transactions", json!([])),
            ("blockhash", json!("1".repeat(32))),
        ] {
            let mut bad = h.clone();
            bad[k] = v;
            assert!(check(&bad, &p, &page).is_err());
        }
        assert!(ancestry(91804409, &h, &p, &page, (OTHER, 81989999)).is_err());
        assert!(ancestry(91804409, &h, &p, &page, (OTHER, 81895544)).is_err());
        Ok(())
    }

    #[test]
    fn finalized_prefix_alternate_cannot_change_height_or_page() -> Result<()> {
        let a = sample_header(91691174, 81895544, HA, HB);
        let b = sample_header(91691173, 81895543, HB, HC);
        let page = json!((91691171..=91691179).collect::<Vec<_>>());
        ancestry(91691175, &a, &b, &page, (OTHER, 81948446))?;
        let x = sample_header(91691174, 81895543, HA, HB);
        let y = sample_header(91691173, 81895542, HB, HC);
        assert!(ancestry(91691175, &x, &y, &page, (OTHER, 81948446)).is_err());
        assert!(
            ancestry(
                91691175,
                &a,
                &b,
                &json!([91691174, 91691175]),
                (OTHER, 81948446)
            )
            .is_err()
        );
        Ok(())
    }

    #[test]
    fn alternate_response_binds_exact_parent_query_raw_bytes_and_time() -> Result<()> {
        let q = rpc_query(91804409, 91804390, 1)?;
        assert_eq!(q["params"][0], 91804390);
        assert_eq!(rpc_query(91804409, 91804390, 2)?["params"][0], 91804390);
        assert!(rpc_query(91804409, 91804000, 1).is_err());
        let v = sample_header(91804389, 81989999, HB, HC);
        let raw = serde_json::to_string(&json!({"id":q["id"],"jsonrpc":"2.0","result":v}))?;
        let t = "2026-12-13T21:00:00+00:00";
        let r = json!({"schema":"foundation-e212-finalized-query-v1","ordinal":4,"request":q,"request_sha256":sha(&encoded(&q)?),
            "response_utf8":raw,"invocation_id":"ed".repeat(16),"release_sha256":ALT_RELEASE,"endpoint":RPC_ENDPOINT,
            "attempts":[{"attempt":1,"started_ns":5_000_000_000u64,"ended_ns":5_000_000_100u64,"status":200,
                "started_at":t,"ended_at":t,"response_sha256":sha(raw.as_bytes())}]});
        assert_eq!(replay_record(&r, &q, 4, &mut 0)?, v);
        for key in [
            "response_utf8",
            "request",
            "request_sha256",
            "release_sha256",
            "invocation_id",
            "endpoint",
            "ordinal",
            "attempts",
        ] {
            let mut bad = r.clone();
            bad[key] = Value::Null;
            assert!(replay_record(&bad, &q, 4, &mut 0).is_err());
        }
        let mut prior = 1_000_000_001;
        assert!(replay_record(&r, &q, 4, &mut prior).is_err());
        Ok(())
    }

    #[test]
    fn alternate_owner_must_have_genuine_invocation_and_drain() -> Result<()> {
        let receipt = json!({"invocation_id":"ab".repeat(16),"summary":[1,2,3]});
        let r = reference(format!("{ALT_ROOT}/retrieval.json"), &"c".repeat(64));
        let owner = json!({"schema":"foundation-212-headers-exit-v1","report":r,"summary":receipt["summary"],
               "invocation_id":receipt["invocation_id"],"pid1_success":"s=example",
               "original_pid_drained":true,"cgroup_drained":true});
        owner_proof(&owner, &r, &receipt)?;
        for key in [
            "invocation_id",
            "pid1_success",
            "original_pid_drained",
            "cgroup_drained",
            "report",
            "summary",
            "schema",
        ] {
            let mut bad = owner.clone();
            bad[key] = Value::Null;
            assert!(owner_proof(&bad, &r, &receipt).is_err());
        }
        for iid in [DIAG_IID, FAILED_IID, "00000000000000000000000000000000", ""] {
            assert!(iid_policy(iid).is_err());
        }
        Ok(())
    }

    #[test]
    fn reproduced_diagnostic_relocates_only_identical_basis_bytes() -> Result<()> {
        let mut old = json!({"basis":reference("/old",BASIS_SHA),"source_refs":{"/old":BASIS_SHA,"/other":"a"}});
        let mut new = json!({"basis":reference("/new",BASIS_SHA),"source_refs":{"/new":BASIS_SHA,"/other":"a"}});
        reproduced(&old, &new)?;
        old["source_refs"]["/other"] = json!("b");
        assert!(reproduced(&old, &new).is_err());
        new["source_refs"]["/other"] = json!("b");
        new["source_refs"]["/old"] = json!(BASIS_SHA);
        assert!(reproduced(&old, &new).is_err());
        Ok(())
    }

    #[test]
    #[ignore = "reads only the immutable diagnostic and its verified prior owner controls"]
    fn actual_three_collision_rows_reject_key_trace_extent_and_gap_drift() -> Result<()> {
        let mut i = Inputs::default();
        let old = accepted_diagnostic(&mut i)?;
        for (index, p) in PAIRS.iter().enumerate() {
            let row = &old["candidates"][index];
            pair_policy(row, p)?;
            for key in [
                "bridge",
                "error_code",
                "expected_pair",
                "header_returned",
                "page",
                "candidate",
            ] {
                let mut bad = row.clone();
                bad["independent_header_observation"][key] = Value::Null;
                assert!(pair_policy(&bad, p).is_err());
            }
            for key in ["offset", "length", "matched_row_offset", "end_exclusive"] {
                let mut bad = row.clone();
                bad["cid_index_trace"]["section"][key] = Value::Null;
                assert!(pair_policy(&bad, p).is_err());
            }
            for k in 0..2usize {
                for key in [
                    "query_slot",
                    "matched",
                    "steps",
                    "bucket_number",
                    "full_hash",
                    "hash_width_bytes",
                    "truncated_hash",
                    "bucket_descriptor_hex",
                    "same_row",
                    "same_truncated_hash",
                    "same_bucket_descriptor",
                    "distinct_full_hash",
                ] {
                    let mut bad = row.clone();
                    bad["same_cid_query_keys_in_full_epoch"][k][key] = Value::Null;
                    assert!(pair_policy(&bad, p).is_err());
                }
            }
            let mut bad = row.clone();
            bad["same_cid_query_keys_in_full_epoch"]
                .as_array_mut()
                .unwrap()
                .push(json!(null));
            assert!(pair_policy(&bad, p).is_err());
        }
        i.recheck()
    }

    #[test]
    fn reader_scope_is_bound_to_one_generation_and_original_compact_hash() -> Result<()> {
        assert_eq!(reader_scope(212, 212, FIRST, LAST, COMPACT_SHA)?, &SKIPS);
        for (i, e, first, last, sha) in [
            (211, 212, FIRST, LAST, COMPACT_SHA),
            (212, 213, FIRST, LAST, COMPACT_SHA),
            (212, 212, FIRST + 1, LAST, COMPACT_SHA),
            (212, 212, FIRST, LAST + 1, COMPACT_SHA),
            (212, 212, FIRST, NEXT[0], COMPACT_SHA),
            (212, 212, FIRST, SEAM, COMPACT_SHA),
            (212, 212, FIRST, LAST, MEMBERSHIP_SHA),
        ] {
            assert!(reader_scope(i, e, first, last, sha).is_err());
        }
        Ok(())
    }

    #[test]
    fn every_excluded_lookup_requires_both_a_hit_and_finalized_absence() -> Result<()> {
        for slot in SKIPS {
            assert!(!reader_present(slot, true, false, &SKIPS)?);
            for (raw, produced) in [(true, true), (false, true), (false, false)] {
                assert!(reader_present(slot, raw, produced, &SKIPS).is_err());
            }
            assert!(reader_present(slot, true, false, &EXCLUSIONS).is_err());
            assert!(reader_present(slot + 1, true, true, &SKIPS)?);
            assert!(!reader_present(slot - 1, false, false, &SKIPS)?);
            assert!(reader_present(slot + 1, true, false, &SKIPS).is_err());
            assert!(reader_present(slot - 1, false, true, &SKIPS).is_err());
        }
        assert!(reader_present(ALT_SLOTS[0], true, true, &SKIPS)?);
        for foreign in [BOOT, LAST + 1, ALT_SLOTS[1], ALT_SLOTS[2]] {
            assert!(reader_present(foreign, true, true, &SKIPS).is_err());
        }
        Ok(())
    }

    #[test]
    fn exact_reader_rejects_unrelated_or_displaced_aliases() -> Result<()> {
        let mut finalized = (FIRST..=LAST)
            .filter(|s| !SKIPS.contains(s))
            .take(74099)
            .collect::<BTreeSet<_>>();
        finalized.insert(LAST);
        let mut raw = finalized.clone();
        raw.extend(SKIPS);
        raw.insert(BOOT);
        reader_policy(&raw, &finalized, COMPACT_SHA)?;
        for slot in SKIPS.into_iter().chain([BOOT, ALT_SLOTS[0], SEAM, LAST]) {
            let mut changed = raw.clone();
            changed.remove(&slot);
            changed.insert(LAST - 1);
            assert!(reader_policy(&changed, &finalized, COMPACT_SHA).is_err());
        }
        finalized.remove(&ALT_SLOTS[0]);
        finalized.insert(SKIPS[0]);
        assert!(reader_policy(&raw, &finalized, COMPACT_SHA).is_err());
        Ok(())
    }

    #[test]
    fn joined_capture_requires_current_six_objects_and_original_finalized_rpc() -> Result<()> {
        let stamp = "2026-12-13T21:46:00+00:00";
        let now = utc_seconds(stamp)?;
        let mut joined = json!({"schema":"foundation-212-after91692166-finalized-capture-v1",
            "rpc":reference(format!("{}/rpc.json",capture_root(LAST)?),BASE_RPC),"through":LAST,
            "authenticated_at":stamp,"objects":{}});
        for k in [
            "bootstrap",
            "seam",
            "checkpoint-91699179",
            "checkpoint-91706305",
            "checkpoint-91713367",
            "checkpoint-91720454",
        ] {
            joined["objects"][k] =
                json!({"captured_at":stamp,"authenticated":true,"payload_bytes_read":0});
        }
        let limit = u128::from(now + 1800) * 1_000_000;
        authenticated_window(&joined, now, limit)?;
        assert!(authenticated_window(&joined, now, limit + 1).is_err());
        let mut future = joined.clone();
        future["authenticated_at"] = json!("2026-12-13T21:46:00.000001+00:00");
        assert!(authenticated_window(&future, now, u128::from(now) * 1_000_000).is_err());
        for (start, end) in [
            (EARLIEST_AUTH - 1, now),
            (now + 1, now + 1),
            (now, now - 1),
            (now, now + 1801),
        ] {
            assert!(authenticated_window(&joined, start, u128::from(end) * 1_000_000).is_err());
        }
        for path in [
            "/rpc/sha256",
            "/through",
            "/schema",
            "/authenticated_at",
            "/objects/bootstrap/authenticated",
            "/objects/seam/payload_bytes_read",
            "/objects/checkpoint-91720454",
            "/objects/checkpoint-91699179/captured_at",
        ] {
            let mut bad = joined.clone();
            *bad.pointer_mut(path).unwrap() = Value::Null;
            assert!(authenticated_window(&bad, now, u128::from(now) * 1_000_000).is_err());
        }
        Ok(())
    }

    #[test]
    fn authenticated_capture_must_match_the_offline_capture() -> Result<()> {
        let pair = |joined| Capture {
            rpc: json!({"through":LAST}),
            slots: vec![SEAM + 1, LAST],
            headers: json!({"hash":"original"}),
            joined,
        };
        let offline = pair(None);
        let joined = json!({"rpc":"same"});
        let mut fresh = pair(Some(joined.clone()));
        assert_eq!(checked_join(&offline, &fresh)?, &joined);
        assert!(checked_join(&offline, &offline).is_err());
        assert!(checked_join(&fresh, &fresh).is_err());
        fresh.rpc = Value::Null;
        assert!(checked_join(&offline, &fresh).is_err());
        fresh.rpc = offline.rpc.clone();
        fresh.slots.reverse();
        assert!(checked_join(&offline, &fresh).is_err());
        fresh.slots.reverse();
        fresh.headers = Value::Null;
        assert!(checked_join(&offline, &fresh).is_err());
        Ok(())
    }

    #[test]
    #[ignore = "reads the immutable alternate comparison and custody metadata without opening an index"]
    fn actual_alternate_acceptance_rejects_foreign_build_or_drain() -> Result<()> {
        let mut i = Inputs::default();
        let p = accepted_alternate(&mut i)?;
        let pins = alternate_pins();
        let accepted = control(&mut i, &pins["acceptance"])?;
        let drain = control(&mut i, &pins["drain"])?;
        for k in [
            "source_revision",
            "source_sha256",
            "artifact",
            "invocation_id",
            "verified_drain",
            "prior_diagnostic",
            "alternate",
            "tests_passed",
            "normal_test_count",
            "ignored_selected_count",
            "proposal",
            "physically_drained",
            "source_qualified",
            "publication_authorized",
        ] {
            let mut bad = accepted.clone();
            bad[k] = Value::Null;
            assert!(alternate_policy(&bad, &drain, &p).is_err());
        }
        for k in [
            "unit",
            "invocation_id",
            "boot",
            "namespace_drained",
            "pid1_success",
            "physically_drained",
            "launch",
            "build",
        ] {
            let mut bad = drain.clone();
            bad[k] = Value::Null;
            assert!(alternate_policy(&accepted, &bad, &p).is_err());
        }
        for k in [
            "all_exclusions",
            "prior_exclusions",
            "compact_only_new",
            "source_rows",
            "car_end_exclusive",
            "source_refs",
        ] {
            let mut bad = p.clone();
            bad[k] = Value::Null;
            assert!(alternate_policy(&accepted, &drain, &bad).is_err());
        }
        i.recheck()
    }
}
