//! Qualified-prefix, finalized-page and original compact index checks for the
//! E212 successor. No snapshot fetch, replay, service management or publication.
//! Compact readers and collision witnesses are inherited from the accepted V2
//! source. Retaining the old binary source verbatim protects its custody.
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

fn qualify(
    basis_path: &str,
    end: u64,
    digest: &str,
    out: &Path,
    not_before: Option<u64>,
) -> Result<Value> {
    let authenticated = not_before.is_some();
    let root = capture_root(end)?;
    ensure!(
        out.is_absolute()
            && out.canonicalize()? == out
            && out.is_dir()
            && fs::symlink_metadata(out)?.uid() == 0
            && fs::symlink_metadata(out)?.mode() & 0o7777 == 0o700
            && fs::read_dir(out)?.next().is_none(),
        "fresh canonical private output directory"
    );
    let mut i = Inputs::default();
    let basis_ref = reference(basis_path, BASIS_SHA);
    let basis = i.json(&basis_ref)?;
    let before = retained_stamps(&basis)?;
    let docs = historical(&mut i, &basis)?;
    let name = if authenticated {
        "retrieval.json"
    } else {
        "rpc.json"
    };
    let capture_ref = reference(format!("{root}/{name}"), digest);
    let capture = capture(&mut i, &basis, end, &capture_ref, authenticated)?;
    if let (Some(receipt), Some(since)) = (&capture.joined, not_before) {
        fresh_metadata(receipt, since, now_seconds()?)?;
    }
    let prior = &basis["prefix"];
    let refs = &basis["references"];
    let inputs = &basis["prior"]["held_inputs"];
    let prefix = i.bytes(&prior["finalized_bitmap"])?;
    ensure!(
        sha(&prefix) == PREFIX_BITS_SHA,
        "accepted prior 56,625-bit bitmap"
    );
    let bits = bitmap(&prefix, &capture.slots, end)?;
    let slot_bytes = i.bytes(&inputs[2])?;
    ensure!(
        slot_bytes.len() == 14_609_503 && inputs[3]["size"] == 7_736_993_734u64,
        "index sizes"
    );
    let hits = compact_rows(&slot_bytes, BOOT, end)?;
    compare_presence(&bits, &hits, end, capture.slots.len())?;
    let cid = File::open(text(&inputs[3], "path")?)?;
    ensure!(
        fingerprint(&cid.metadata()?) == before[3],
        "opened original CID index identity"
    );
    let size = number(&inputs[3], "size")?;
    let correction = collision_proof(
        &mut i,
        &docs["static_source"]["request"],
        &slot_bytes,
        &cid,
        size,
    )?;
    ensure!(
        correction == prior["compact_correction"],
        "historical collision proof changed"
    );
    let old = i.json(&prior["source_rows"])?;
    let (sections, car_end) = compare_sections(&cid, size, &hits, &capture.slots, &old)?;
    let old_names = String::from_utf8(i.bytes(&prior["checkpoint_names"])?)?;
    let (names, checkpoints) = names_and_obligations(&basis, &old_names, end, &capture.headers)?;
    let check = |i: &Inputs| -> Result<()> {
        i.recheck()?;
        ensure!(
            before == retained_stamps(&basis)? && fingerprint(&cid.metadata()?) == before[3],
            "held input or closed output drift"
        );
        Ok(())
    };
    check(&i)?;
    let bitmap_ref = output(&out.join("finalized.bits"), &bits)?;
    let section_ref = output(
        &out.join("compact-candidates.json"),
        &encoded(&json!(sections))?,
    )?;
    let names_ref = output(&out.join("epoch-hashes.txt"), names.as_bytes())?;
    let count = capture.slots.len() as u64;
    let mut summary = capture.rpc["summary"].clone();
    summary["index_comparison_pending"] = json!(false);
    let mut packet = json!({
        "schema":"foundation-212-after91692166-original-comparison-v1",
        "epoch":212,"bootstrap_slot":BOOT,"first_slot":FIRST,"last_slot":end,
        "source_bounds":[FIRST,end],"new_bounds":[SEAM+1,end],
        "profile":refs["profile"],"registration":refs["launch"],"basis":basis_ref,
        "capture":capture_ref,"headers":capture.headers,"summary":summary,"rpc_summary":capture.rpc["summary"],
        "held_inputs":inputs,"held_bootstrap":basis["prior"]["bootstrap_custody"],
        "held_bank":basis["prior"]["bootstrap_bank_witness"],
        "verified_archive":prior["archive"],"verified_manifest":prior["manifest"],
        "checkpoint_obligations":prior["checkpoint_obligations"],
        "new_checkpoint_requirements":checkpoints,"checkpoint_names":names_ref,
        "finalized_bitmap":bitmap_ref,"source_rows":section_ref,
        "all_exclusions":EXCLUSIONS,"compact_only_new":[],"unresolved_compact_candidates":[],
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
        "target_blockhash":capture.headers[end.to_string()]["blockhash"],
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
    if let Some(joined) = &capture.joined {
        packet["objects"] = joined["objects"].clone();
        packet["rpc"] = joined["rpc"].clone();
    }
    // Read back all new artifacts before publishing a packet that refers to them.
    for r in [&bitmap_ref, &section_ref, &names_ref] {
        i.bytes(r)?;
    }
    check(&i)?;
    let compared = output(&out.join("original-comparison.json"), &encoded(&packet)?)?;
    if !authenticated {
        return Ok(compared);
    }
    packet["schema"] = json!("foundation-212-after91692166-retained-source-candidate-v1");
    packet["source"] = compared.clone();
    packet["source_qualified"] = json!(true);
    packet["gcs_not_before_unix"] = json!(not_before);
    packet["closure_binding"] = refs["collector_closure"].clone();
    i.bytes(&compared)?;
    check(&i)?;
    fresh_metadata(
        capture.joined.as_ref().context("GCS metadata")?,
        not_before.context("GCS window")?,
        now_seconds()?,
    )?;
    output(&out.join("source-candidate.json"), &encoded(&packet)?)
}

unsafe extern "C" {
    fn geteuid() -> u32;
}
fn main() -> Result<()> {
    ensure!(unsafe { geteuid() } == 0, "root qualification only");
    let args = std::env::args().skip(1).collect::<Vec<_>>();
    ensure!(
        (args.len() == 5 && args[0] == "compare") || (args.len() == 6 && args[0] == "qualify"),
        "usage: epoch212_after91692166_retained_source compare|qualify BASIS_JSON END_SLOT CAPTURE_SHA256 NEW_ROOT_0700_DIR [GCS_NOT_BEFORE_UNIX_FOR_QUALIFY]"
    );
    let result = qualify(
        &args[1],
        args[2].parse()?,
        &args[3],
        Path::new(&args[4]),
        args.get(5).map(|value| value.parse::<u64>()).transpose()?,
    )?;
    println!("{}", serde_json::to_string(&result)?);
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
}
