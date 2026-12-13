//! Exact E212 retained-source metadata and bounded original-index qualification.
//! Static source and predecessor closure are separate; neither admits a replay.
#![recursion_limit = "256"]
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
const SEAM: u64 = 91_685_157;
const LAST: u64 = 91_692_166;
const PRODUCER: &str = "81595794aea3435482d5e644561d7f1f";
const VERIFY_IID: &str = "1433ce1d17854b6b8c108e38cd382319";
const STATE: &str = "/var/lib/jetstreamer/horizon212-91685157-retained-disk-dec12-v1";
const VERIFY: &str = "/var/lib/jetstreamer/horizon212-91685157-retained-private-verification-v1";
const CAPTURE: &str = "/home/ubuntu/.jetstreamer-private/epoch212-91692166-header-capture-dec13-v1";
const OLD_SOURCE: &str =
    "/home/ubuntu/.jetstreamer-private/epoch212-91685157-source-dec12-v1/source.json";
const OLD_SOURCE_SHA: &str = "b1667651de1bff6945cb1e583d6c65eeb7fa62fbbbab389e2d38c0dacf3a4d10";
const PROFILE_SHA: &str = "489de47930ed288d2515d1e8b64cc32756f94ca35a54f361dbba330ebc475e40";
const REG_SHA: &str = "b8a7087c07ec6c67292783079496b9a9895b09b41e8a013adb06489b044025ce";
const TERMINAL_SHA: &str = "b32b82d43f6b270b5344234f115920fda3d6697abfc5c87cdddfc91e46bf3b12";
const UNIT: &str = "horizon-qualify-212-91685157-retained-disk-v1.service";
const GUARD: &str = "horizon-212-91685157-retained-disk-protective-v1.service";
const TIMER: &str = "horizon-212-91685157-retained-disk-protective-v1.timer";
const WATCHER: &str = "epoch212-91685157-retained-disk-terminal-v1.service";
const VERIFY_UNIT: &str = "qa-foundation-212-91685157-retained-private-verification-v1.service";
const LIVE_ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-212-91685157-retained-v1";
const LAUNCH_SHA: &str = "469c8a82ac206a79efc2f1e57e332eed9c7a8a888b3e7b81adca157dfd94296c";
const ADMISSION_SHA: &str = "5f5df9790be9db22d8639f7a26eed0d4eefff72d2caa709114fb95d5681766b5";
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
    pair: &Value,
    name: &str,
    method: &str,
    params: Value,
    inputs: &mut Inputs,
) -> Result<Value> {
    for key in ["request", "response"] {
        ensure!(
            pair[key]["path"] == format!("{CAPTURE}/{name}.{key}.json"),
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
fn capture(inputs: &mut Inputs, r: &Value) -> Result<(Value, Vec<u64>, Value)> {
    ensure!(
        r["path"] == format!("{CAPTURE}/retrieval.json"),
        "fixed capture receipt"
    );
    let c = inputs.json(r)?;
    ensure!(
        c["schema"] == "foundation-212-91692166-finalized-capture-v1"
            && c["source"] == "https://api.mainnet-beta.solana.com"
            && c["network_metadata_only"] == true,
        "capture schema"
    );
    for key in [
        "payload_read",
        "source_qualified",
        "admission_issued",
        "publication_authorized",
    ] {
        ensure!(c[key] == false, "capture cannot promote {key}");
    }
    let objects = [
        (
            "bootstrap",
            BOOT,
            "FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4",
            "1629232349262936",
            8615654334u64,
            "nhIyuw==",
            "EWCDVnSuRohQ5QCPfSqOyA==",
        ),
        (
            "seam",
            SEAM,
            "GcoNPvZGV2UMG4zxrNKpk2Ne6rgXmYjYZ7QVewGMDKVG",
            "1629232332809949",
            8666033767,
            "euDULw==",
            "V6XTAEPqDAIp528eWU812w==",
        ),
        (
            "terminal",
            LAST,
            "5FXBLFkMpTiTTJjDhZxsd2prANdjUbWPkiq9D2x2Jy2t",
            "1629232342933916",
            8672408392,
            "YoSOhQ==",
            "F142sHRkFxmwdAljjdqJNw==",
        ),
    ];
    ensure!(
        c["objects"].as_object().context("GCS objects")?.len() == 3,
        "exact object set"
    );
    for (role, slot, accounts, generation, size, crc, md5) in objects {
        let g = &c["objects"][role];
        let name = format!("91583512/hourly/snapshot-{slot}-{accounts}.tar.zst");
        let uri = format!("gs://mainnet-beta-ledger-us-ny5/{name}#{generation}");
        ensure!(
            g["target"] == uri
                && g["authenticated"] == true
                && g["payload_bytes_read"] == 0
                && g["metadata"]["path"] == format!("{CAPTURE}/{role}.gcs-metadata.json"),
            "GCS receipt"
        );
        let m = inputs.json(&g["metadata"])?;
        object_identity(&m, &name, generation, size, crc, md5)?;
    }
    let pages = c["pages"].as_array().context("capture pages")?;
    ensure!(pages.len() == 15, "all finalized pages");
    let mut slots = Vec::new();
    for (pair, start) in pages.iter().zip((SEAM + 1..=LAST).step_by(500)) {
        let end = (start + 499).min(LAST);
        let result = request(
            pair,
            &format!("blocks-{start}-{end}"),
            "getBlocks",
            json!([start,end,{"commitment":"finalized"}]),
            inputs,
        )?;
        let values = result
            .as_array()
            .context("slot list")?
            .iter()
            .map(|x| x.as_u64().context("integer slot"))
            .collect::<Result<Vec<_>>>()?;
        ensure!(
            values.len() <= 500
                && values.iter().all(|v| (*v >= start) && (*v <= end))
                && values.windows(2).all(|v| v[0] < v[1]),
            "page bounds or duplicates"
        );
        slots.extend(values);
    }
    ensure!(
        slots.len() >= 2
            && slots.last() == Some(&LAST)
            && slots.windows(2).all(|v| v[0] < v[1])
            && c["finalized_slots"] == json!(slots),
        "complete finalized census"
    );
    let mut edges = BTreeMap::new();
    ensure!(
        c["boundaries"].as_object().context("boundary set")?.len() == 3,
        "exact boundaries"
    );
    for slot in [SEAM, slots[0], LAST] {
        let pair = &c["boundaries"][slot.to_string()];
        let result = request(
            pair,
            &format!("block-{slot}"),
            "getBlock",
            json!([slot,{"commitment":"finalized","transactionDetails":"none","rewards":false,"maxSupportedTransactionVersion":0}]),
            inputs,
        )?;
        ensure!(
            pair["result"] == result
                && result
                    .get("transactions")
                    .is_none_or(|v| v.is_null() || v.as_array().is_some_and(Vec::is_empty))
                && result
                    .get("rewards")
                    .is_none_or(|v| v.is_null() || v.as_array().is_some_and(Vec::is_empty)),
            "metadata-only header"
        );
        for key in ["blockhash", "previousBlockhash"] {
            ensure!(!text(&result, key)?.is_empty(), "nonempty block identity");
        }
        edges.insert(slot, result);
    }
    let old = &edges[&SEAM];
    let first = &edges[&slots[0]];
    let last = &edges[&LAST];
    ensure!(
        old["blockhash"] == "5ShUefjqEzrQchwCqT4f5Lp9ZP642EuSV93YdPWrdMaS"
            && old["blockHeight"] == 81890300
            && first["parentSlot"] == SEAM
            && first["previousBlockhash"] == old["blockhash"]
            && first["blockHeight"] == 81890301,
        "seam continuity"
    );
    ensure!(
        number(last, "blockHeight")? == 81890300 + slots.len() as u64
            && last["parentSlot"] == slots[slots.len() - 2],
        "terminal continuity"
    );
    Ok((c, slots, json!(edges)))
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
fn prior_slots(inputs: &mut Inputs, old: &Value) -> Result<Vec<u64>> {
    let bits = inputs.bytes(&old["finalized_bitmap"])?;
    ensure!(
        sha(&bits) == "541e885f1c1c0b1ca1e147bd8f968263a60557a0473b36315c74ffda5eec0e8b"
            && bits.len() == 6202,
        "accepted prefix bitmap"
    );
    let mut slots = Vec::new();
    for slot in FIRST..=SEAM {
        let n = (slot - FIRST) as usize;
        if bits[n / 8] & (1 << (n % 8)) != 0 {
            slots.push(slot);
        }
    }
    ensure!(
        slots.len() == 43300
            && slots.last() == Some(&SEAM)
            && u64::from(*bits.last().context("bitmap tail")?) >> ((SEAM - FIRST) % 8 + 1) == 0,
        "full prefix census"
    );
    Ok(slots)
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
            && v["range"] == json!([FIRST, LAST])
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

fn exclusion_policy(excluded: &[u64], finalized: &BTreeSet<u64>) -> Result<()> {
    ensure!(
        excluded == [91638123, 91647491, 91659980, GAP],
        "only four independently established exclusions"
    );
    ensure!(
        finalized.len() == 49400 && finalized.range(SEAM + 1..=LAST).count() == 6100,
        "complete finalized extent"
    );
    ensure!(
        finalized
            .range(91686815..=91686824)
            .copied()
            .eq([91686815, 91686824]),
        "gap must have both known neighbors only"
    );
    ensure!(
        excluded.iter().all(|s| !finalized.contains(s)) && !finalized.contains(&OTHER),
        "no exclusion of actual block or foreign query"
    );
    Ok(())
}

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

fn static_packet(manifest_ref: &Value, out: &Path, write: bool) -> Result<Value> {
    let mut inputs = Inputs::default();
    let manifest = inputs.json(manifest_ref)?;
    ensure!(
        manifest["schema"] == "foundation-212-91692166-static-request-v1"
            && manifest["publication_authorized"] == false,
        "static request"
    );
    let profile_ref = reference(format!("{STATE}/profile.json"), PROFILE_SHA);
    let profile = inputs.json(&profile_ref)?;
    let old_ref = reference(OLD_SOURCE, OLD_SOURCE_SHA);
    let old = inputs.json(&old_ref)?;
    ensure!(
        profile["source"] == old_ref
            && old["source_bounds"] == json!([FIRST, SEAM])
            && old["full_positions"] == 49616
            && old["full_blocks"] == 43300
            && old["full_skips"] == 6316
            && old["all_exclusions"] == json!([91638123, 91647491, 91659980]),
        "exact accepted prefix source"
    );
    let (captured, new_slots, edges) = capture(&mut inputs, &manifest["capture"])?;
    let mut all = prior_slots(&mut inputs, &old)?;
    all.extend(&new_slots);
    let rows = profile["readonly_bindings"]
        .as_array()
        .context("held inputs")?;
    ensure!(rows.len() == 4, "four unchanged held inputs");
    let mut stamps = Vec::new();
    for row in rows {
        stamps.push(stamp(row)?);
    }
    let slot = rows
        .iter()
        .find(|r| r["kind"] == "slot-to-cid")
        .context("slot index")?;
    let cid = rows
        .iter()
        .find(|r| r["kind"] == "cid-to-offset-and-size")
        .context("CID index")?;
    ensure!(
        slot["size"] == 14609503
            && slot["sha256"] == "64e38cb36f20b1a305655ba29952009380eed2b23d43d613b3b93c5fda2313f9"
            && cid["size"] == 7736993734u64
            && cid["sha256"] == "27cfc6c27e96fff045146bc081cf3afa7910c01674a00c6164e4942ad54591f2",
        "exact original indexes"
    );
    let bytes = inputs.bytes(slot)?;
    let hits = compact_rows(&bytes, BOOT, LAST)?;
    let found = hits.iter().map(|(s, _)| *s).collect::<BTreeSet<_>>();
    let desired = all.iter().copied().collect::<BTreeSet<_>>();
    ensure!(
        found.contains(&BOOT) && desired.is_subset(&found),
        "every finalized slot in original index"
    );
    let excluded = found
        .difference(&desired)
        .copied()
        .filter(|s| *s != BOOT)
        .collect::<Vec<_>>();
    exclusion_policy(&excluded, &desired)?;
    let file = File::open(text(cid, "path")?)?;
    let file_before = fingerprint(&file.metadata()?);
    ensure!(file_before == stamp(cid)?, "CID opened identity");
    let size = number(cid, "size")?;
    let correction = collision_proof(&mut inputs, manifest_ref, &bytes, &file, size)?;
    let mut compact = Vec::new();
    let mut previous_end = 57098682501u64;
    for (s, key) in hits
        .iter()
        .filter(|(s, _)| *s >= SEAM && desired.contains(s))
    {
        let (offset, length) = cid_section(&file, size, key)?;
        if *s == SEAM {
            ensure!(offset + length == previous_end, "seam original offset");
        } else {
            ensure!(offset >= previous_end, "original block order");
            previous_end = offset + length;
        }
        compact.push(json!([
            s,
            offset,
            length,
            key.iter().map(|b| format!("{b:02x}")).collect::<String>()
        ]));
    }
    ensure!(
        compact.len() == 6101
            && compact
                .iter()
                .map(|r| r[0].as_u64().unwrap())
                .eq(std::iter::once(SEAM).chain(new_slots.iter().copied())),
        "one original CAR row per finalized slot"
    );
    ensure!(
        compact.first().context("seam row")?[0] == SEAM
            && compact.last().context("terminal row")?[0] == LAST,
        "original index endpoints"
    );
    let old_rows = inputs.json(&old["source_rows"])?;
    ensure!(
        old_rows.as_array().context("prior rows")?.last() == compact.first(),
        "accepted seam row equality"
    );
    let custody = inputs.json(&profile["bootstrap_custody"])?;
    ensure!(
        custody["input"]["sha256"] == rows[0]["sha256"]
            && custody["input"]["generation"] == "1629232349262936"
            && custody["bootstrap_slot"] == BOOT
            && custody["whole_file_sha256_verified_by_restore"] == true,
        "existing bootstrap custody"
    );
    let mut names = String::from_utf8(inputs.bytes(&profile["checkpoint_names"])?)?;
    ensure!(
        names.lines().count() == 8 && names.ends_with('\n'),
        "eight prior checkpoint names"
    );
    names.push_str("snapshot-91692166-5FXBLFkMpTiTTJjDhZxsd2prANdjUbWPkiq9D2x2Jy2t.tar.zst\n");
    let mut bitmap = vec![0u8; ((LAST - FIRST + 8) / 8) as usize];
    for slot in &all {
        let n = (*slot - FIRST) as usize;
        bitmap[n / 8] |= 1 << (n % 8);
    }
    for (row, before) in rows.iter().zip(&stamps) {
        ensure!(&stamp(row)? == before, "held identity changed");
    }
    ensure!(
        fingerprint(&file.metadata()?) == file_before,
        "CID file changed"
    );
    inputs.recheck()?;
    ensure!(
        out.is_dir()
            && fs::symlink_metadata(out)?.uid() == 0
            && fs::symlink_metadata(out)?.mode() & 0o7777 == 0o700,
        "private root output"
    );
    let mut artifact = |name: &str, bytes: &[u8]| -> Result<Value> {
        let path = out.join(name);
        let r = reference(&path, &sha(bytes));
        if write {
            output(&path, bytes)?;
        } else {
            ensure!(inputs.bytes(&r)? == bytes, "static output differs");
        }
        Ok(r)
    };
    let names_ref = artifact("epoch-hashes.txt", names.as_bytes())?;
    let bitmap_ref = artifact("finalized.bits", &bitmap)?;
    let row_ref = artifact("compact-candidates.json", &encoded(&json!(compact))?)?;
    // Generated files are validated separately and excluded from the reproducible input map.
    for r in [&names_ref, &bitmap_ref, &row_ref] {
        inputs.refs.remove(text(r, "path")?);
        inputs.identities.remove(text(r, "path")?);
    }
    inputs.recheck()?;
    let result = json!({"schema":"foundation-212-91692166-static-source-v2","request":manifest_ref,"epoch":212,"bootstrap_slot":BOOT,"source_bounds":[FIRST,LAST],"new_bounds":[SEAM+1,LAST],"old_source":old_ref,"profile":profile_ref,"capture":manifest["capture"],"headers":edges,"held_inputs":rows,"held_bootstrap":profile["bootstrap_custody"],"held_bank":profile["bootstrap_bank_witness"],"checkpoint_names":names_ref,"finalized_bitmap":bitmap_ref,"source_rows":row_ref,"full_positions":LAST-FIRST+1,"full_blocks":all.len(),"full_skips":LAST-FIRST+1-all.len() as u64,"new_positions":LAST-SEAM,"new_blocks":new_slots.len(),"new_skips":LAST-SEAM-new_slots.len() as u64,"all_exclusions":excluded,"compact_only_new":[GAP],"compact_correction":correction,"unresolved_compact_candidates":[],"car_start":57098682501u64,"car_end_exclusive":previous_end,"indexed_new_bytes":previous_end-57098682501u64,"indexed_full_bytes":28108978241u64+previous_end-57098682501u64,"raw_cold_start":92024232604u64,"original_warm_cursor":92000597123u64,"objects":captured["objects"],"held_input_identities_rechecked":true,"original_index_full_presence_verified":true,"original_suffix_sections_verified":true,"predecessor_independent_closed":false,"successor_full_poh_verified":false,"successor_strict_overlap_verified":false,"replay_admitted":false,"publication_authorized":false,"source_refs":inputs.refs});
    Ok(result)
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
            g["InvocationID"] == "f7a887374881495bb31ba194c79171bd",
            "exact historical guard invocation"
        );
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
fn retired_service(row: &Value, unit: &str) -> Result<()> {
    ensure!(
        row == &json!({"Id":unit,"InvocationID":"","ActiveState":"inactive","LoadState":"not-found",
                           "MainPID":"0","ControlPID":"0","ControlGroup":"","Job":"","Result":"success",
                           "ExecMainStatus":"0"}),
        "transient unit still present or pending {unit}"
    );
    Ok(())
}
fn pid1_pair(ev: &Value, unit: &str, iid: &str, boot: &str) -> Result<()> {
    for (name, msg) in [
        ("start", "39f53479d3a045ac8e11786248231fbf"),
        ("exit", "7ad2d189f7e94e70a38c781354912448"),
    ] {
        let row = &ev[name];
        ensure!(
            row["_PID"] == "1"
                && row["_UID"] == "0"
                && row["_BOOT_ID"] == boot
                && row["UNIT"] == unit
                && row["INVOCATION_ID"] == iid
                && row["MESSAGE_ID"] == msg
                && text(row, "__CURSOR")?.starts_with("s="),
            "actual PID1 event for {unit}"
        );
    }
    ensure!(
        ev["exit"]["__CURSOR"] == ev["cursor"]
            && numeric_string(&ev["start"], "__MONOTONIC_TIMESTAMP")?
                < numeric_string(&ev["exit"], "__MONOTONIC_TIMESTAMP")?,
        "PID1 success order and cursor"
    );
    Ok(())
}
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
        physical["schema"] == "foundation-212-91685157-physical-closure-v2"
            && physical["terminal"] == refs["terminal"]
            && physical["verification_drain"] == refs["drain"]
            && physical["boot_id"] == t["boot_id"]
            && t["boot_id"] == "6d947943ee2d44eaa0b5bf86f46c9f1f"
            && physical["producer_invocation"] == PRODUCER
            && physical["verifier_invocation"] == d["verifier_invocation"]
            && physical["publication_authorized"] == false,
        "physical closure scope"
    );
    closed_unit(&physical["producer"], UNIT, PRODUCER)?;
    // The manager has collected these successful transient units. Never
    // insert historical IIDs into the current not-found systemd properties.
    ensure!(
        physical["absent_pids"] == json!([113318, 113374, 968016])
            && watcher["watcher"]["MainPID"] == "113374"
            && launch["owner"]["MainPID"] == "968016"
            && physical["guard_late_event"] == refs["guard_late_event"]
            && refs["physical_closure"]["sha256"]
                == "bea4eab28a5bc63e7a81171cbd819360170539e46192a6b7d732f6f4de3689bf"
            && refs["guard_late_event"]["sha256"]
                == "36bea8167200442afd887ee143e7253876858a82dfd41a9599f010c629506ef4"
            && physical["current_units"]
                .as_object()
                .context("unit set")?
                .len()
                == 3,
        "sealed physical observations"
    );
    ensure!(
        physical["producer"] == t["producer"]
            && physical["guard"] == t["guard"]
            && physical["timer"] == t["timer"]
            && physical["producer_pid"] == 113318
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
            && exit["producer_pid"] == 113318
            && exit["boot_id"] == t["boot_id"]
            && t["producer_pid"] == 113318,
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
        retired_service(&physical["current_units"][unit], unit)?;
        pid1_pair(event, unit, iid, text(t, "boot_id")?)?;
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

fn receipt(i: &mut Inputs, r: &Value, path: impl AsRef<Path>) -> Result<Value> {
    let path = path.as_ref();
    ensure!(
        r["path"] == path.to_string_lossy().as_ref(),
        "exact receipt path"
    );
    let m = fs::symlink_metadata(path)?;
    ensure!(
        m.uid() == 0 && m.mode() & 0o222 == 0,
        "unsealed operational proof"
    );
    i.json(r)
}
fn closure_policy(
    r: &Value,
    t: &Value,
    full: &Value,
    strict: &Value,
    c: &Value,
    d: &Value,
    launch: &Value,
    profile: &Value,
) -> Result<()> {
    ensure!(
        t["schema"] == "foundation-epoch212-91685157-retained-disk-terminal-v1"
            && t["state"] == "checkpoint-verified"
            && t["invocation_id"] == PRODUCER
            && t["failure"].is_null()
            && t["recorded_positions"] == 49616
            && t["first_recorded_slot"] == FIRST
            && t["last_slot"] == SEAM
            && t["producer_drained"] == true
            && t["guard_drained"] == true
            && t["launch"] == reference(format!("{STATE}/cadence-registration.json"), REG_SHA),
        "genuine producer closure"
    );
    ensure!(
        full["schema"] == "foundation-epoch212-91685157-independent-private-poh-v1"
            && full["full_poh_verified"] == true
            && full["positions"] == 49616
            && full["blocks"] == 43300
            && full["skipped_slots"] == 6316,
        "full predecessor PoH"
    );
    ensure!(
        strict["schema"] == "foundation-epoch212-91685157-strict-retained-overlap-v1"
            && strict["strict_overlap_accepted"] == true
            && strict["successor_invocation"] == PRODUCER
            && strict["first_slot"] == FIRST
            && strict["last_slot"] == 91677935
            && strict["positions"] == 42394
            && strict["blocks"] == 37000
            && strict["skipped_slots"] == 5394
            && strict["raw_write_start"] == 92024232604u64
            && strict["raw_write_end_exclusive"] == 92118811955u64,
        "exact raw retained overlap"
    );
    ensure!(
        strict["predecessor"] == profile["predecessor_terminal"]
            && strict["predecessor_verified_drain"] == profile["predecessor_poh_drain"],
        "strict predecessor provenance"
    );
    ensure!(
        c["schema"] == "foundation-epoch212-91685157-independent-private-full-and-overlap-v1"
            && c["full_poh_verified"] == true
            && c["strict_overlap_verified"] == true
            && c["overlap_positions"] == 42394
            && d["guarded_producer_closed"] == true
            && text(d, "pid1_success_cursor")?.starts_with("s="),
        "actual combined completion and drain"
    );
    for row in [full, c, d] {
        ensure!(
            row["verifier_invocation"] == VERIFY_IID && row["launch"] == r["launch"],
            "exact verifier invocation/launch"
        );
    }
    ensure!(
        launch["owner"]["InvocationID"] == VERIFY_IID
            && launch["owner"]["Id"] == VERIFY_UNIT
            && launch["terminal"] == r["terminal"]
            && full["producer_invocation"] == PRODUCER
            && c["producer_invocation"] == PRODUCER,
        "production/verification binding"
    );
    ensure!(
        d["completion"] == r["completion"]
            && c["full_poh"] == r["full_poh"]
            && c["strict_overlap"] == r["strict_overlap"]
            && strict["successor_full_poh"] == r["full_poh"]
            && full["terminal"] == r["terminal"]
            && c["terminal"] == r["terminal"]
            && strict["successor"] == r["terminal"],
        "verification receipt joins"
    );
    for key in ["archive", "manifest"] {
        ensure!(
            full[key] == t["private_output"][key] && c[key] == full[key],
            "exact output verification"
        );
    }
    ensure!(
        strict["successor_archive"] == full["archive"]
            && t["private_output"]["native_manifest_complete_verified"] == true,
        "strict same archive"
    );
    for row in [t, full, strict, c, d] {
        ensure!(row["publication_authorized"] == false, "private scope");
    }
    Ok(())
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
fn close(prepared_ref: &Value, closure_ref: &Value, out: &Path) -> Result<Value> {
    let mut i = Inputs::default();
    let prepared = i.json(prepared_ref)?;
    ensure!(
        prepared_ref["path"]
            .as_str()
            .context("static path")?
            .ends_with("/static-source.json"),
        "static packet name"
    );
    // Replay the original metadata/index qualification; a hand-edited static packet cannot close.
    let expected = static_packet(
        &prepared["request"],
        Path::new(text(prepared_ref, "path")?)
            .parent()
            .context("static directory")?,
        false,
    )?;
    ensure!(
        prepared == expected,
        "static packet is not reproducible from exact inputs"
    );
    let manifest = i.json(closure_ref)?;
    ensure!(
        manifest["schema"] == "foundation-212-91692166-closure-references-v1"
            && manifest["prepared"] == *prepared_ref
            && manifest["publication_authorized"] == false,
        "closure manifest scope"
    );
    let r = &manifest["receipts"];
    let frozen=i.json(&reference("/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-91685157-physical-closure-v1033-v2/receipts.json",
        "9f50bf64eb0b85eea85a1e48dca3e19217675b9711a79c5f3c9fb3b0d9fdb64f"))?;
    ensure!(
        r == &frozen,
        "predecessor receipts differ from observed closure"
    );
    for (key, path, digest) in [
        ("terminal", format!("{STATE}/terminal.json"), TERMINAL_SHA),
        ("launch", format!("{VERIFY}/launch.json"), LAUNCH_SHA),
        (
            "admission",
            format!("{VERIFY}/admission.json"),
            ADMISSION_SHA,
        ),
        (
            "watcher",
            format!("{STATE}/terminal-watcher.json"),
            "7fb1739ab70785a7b398e4e63e8141927f2776770d8326ba70e2751f3342f6a9",
        ),
        (
            "pid1_exit",
            format!("{STATE}/exit/pid1-exit.json"),
            "12659fb37403478113b4c4bf860e71b8767f03f4e933938b34588576fd196751",
        ),
    ] {
        ensure!(
            r[key] == reference(path, digest),
            "fixed actual closure input {key}"
        );
    }
    let profile = receipt(
        &mut i,
        &prepared["profile"],
        format!("{STATE}/profile.json"),
    )?;
    let registration_ref = reference(format!("{STATE}/cadence-registration.json"), REG_SHA);
    let registration = receipt(
        &mut i,
        &registration_ref,
        format!("{STATE}/cadence-registration.json"),
    )?;
    ensure!(
        registration["profile"] == prepared["profile"]
            && registration["invocation_id"] == PRODUCER
            && registration["unit"] == UNIT
            && registration["run_root"] == LIVE_ROOT,
        "historical registration"
    );
    let t = receipt(&mut i, &r["terminal"], format!("{STATE}/terminal.json"))?;
    let full = receipt(
        &mut i,
        &r["full_poh"],
        format!("{VERIFY}/poh-completion.json"),
    )?;
    let strict = receipt(
        &mut i,
        &r["strict_overlap"],
        format!("{VERIFY}/strict-overlap.json"),
    )?;
    let completed = receipt(
        &mut i,
        &r["completion"],
        format!("{VERIFY}/completion.json"),
    )?;
    let drain = receipt(&mut i, &r["drain"], format!("{VERIFY}/verified-drain.json"))?;
    let launch = receipt(&mut i, &r["launch"], format!("{VERIFY}/launch.json"))?;
    let admission = receipt(&mut i, &r["admission"], format!("{VERIFY}/admission.json"))?;
    closure_policy(r, &t, &full, &strict, &completed, &drain, &launch, &profile)?;
    let exit = receipt(
        &mut i,
        &r["pid1_exit"],
        format!("{STATE}/exit/pid1-exit.json"),
    )?;
    ensure!(t["pid1_exit"] == r["pid1_exit"], "terminal PID1 proof");
    let watcher = receipt(
        &mut i,
        &r["watcher"],
        format!("{STATE}/terminal-watcher.json"),
    )?;
    let physical = receipt(
        &mut i,
        &r["physical_closure"],
        text(&r["physical_closure"], "path")?,
    )?;
    let late = receipt(
        &mut i,
        &r["guard_late_event"],
        text(&r["guard_late_event"], "path")?,
    )?;
    physical_policy(
        &json!({"registration":registration_ref}),
        r,
        &t,
        &drain,
        &launch,
        &admission,
        &exit,
        &watcher,
        &physical,
        Some(&late),
    )?;
    let archive = format!("{LIVE_ROOT}/output/epoch-212-slots-91635542-91685157.jet");
    let native_path = format!("{archive}.segment.json");
    let archive_before = output_stamp(&full["archive"], &archive)?;
    let manifest_before = output_stamp(&full["manifest"], &native_path)?;
    ensure!(
        full["archive"]["sha256"]
            == "4d2029449af58ba927270c61d2ee7d2bcbde89b9e6f13fe72d07b308ea0869c6"
            && full["archive"]["identity"]["bytes"] == 13740466293u64
            && full["manifest"]["sha256"]
                == "32e7d189019d841004ea1f26dd32abf3647454c894f892aa18bb5e596de48146",
        "exact retained archive identity"
    );
    let native = i.json(&full["manifest"])?;
    let last = &native["terminal"];
    let cold = &native["bootstrap"];
    exact_checkpoint(last, SEAM)?;
    exact_checkpoint(cold, BOOT)?;
    ensure!(
        last == &t["private_output"]["terminal_checkpoint"]
            && cold == &t["private_output"]["bootstrap_checkpoint"]
            && cold == &profile["checkpoint_obligations"][BOOT.to_string()]
            && last["next_write_version"] == 92134885252u64
            && last["accounts_hash"] == "GcoNPvZGV2UMG4zxrNKpk2Ne6rgXmYjYZ7QVewGMDKVG"
            && last["bank_hash"] == "sAPQnUjyMThLt43kbpFJQHD9V5dRKTFQFTGYbvLCnWa"
            && last["last_blockhash"] == prepared["headers"][SEAM.to_string()]["blockhash"],
        "actual complete native tuple"
    );
    ensure!(
        native["epoch"] == 212
            && native["output_slot_start"] == FIRST
            && native["output_slot_count"] == 49616
            && native["worker_executable_sha256"] == profile["worker"]["sha256"]
            && native["archive_sha256"] == full["archive"]["sha256"]
            && native["emitted_raw_write_versions"]
                == json!({"start":92024232604u64,"end":92134885252u64}),
        "native extent/cursor/image"
    );
    let mut checkpoints = profile["checkpoint_obligations"].clone();
    ensure!(
        checkpoints
            .as_object()
            .context("prior checkpoint map")?
            .len()
            == 7,
        "seven prior checkpoint obligations"
    );
    for (key, value) in checkpoints.as_object().unwrap() {
        exact_checkpoint(value, key.parse()?)?;
    }
    checkpoints[SEAM.to_string()] = last.clone();
    let held = profile["readonly_bindings"]
        .as_array()
        .context("held inputs")?;
    let held_before = held.iter().map(stamp).collect::<Result<Vec<_>>>()?;
    let result = json!({"schema":"foundation-212-91692166-retained-source-candidate-v2","epoch":212,"bootstrap_slot":BOOT,"first_slot":FIRST,"last_slot":LAST,"source":prepared_ref,"closure_binding":closure_ref,"closed_predecessor":r,"registration":registration_ref,"profile":prepared["profile"],"held_inputs":held,"held_bootstrap":profile["bootstrap_custody"],"held_bank":profile["bootstrap_bank_witness"],"verified_archive":full["archive"],"verified_manifest":full["manifest"],"checkpoint_obligations":checkpoints,"future_strict_positions":49616,"future_strict_blocks":43300,"future_strict_skips":6316,"future_strict_raw_range":{"start":92024232604u64,"end_exclusive":92134885252u64},"full_positions":prepared["full_positions"],"full_blocks":prepared["full_blocks"],"full_skips":prepared["full_skips"],"new_positions":prepared["new_positions"],"new_blocks":prepared["new_blocks"],"new_skips":prepared["new_skips"],"finalized_bitmap":prepared["finalized_bitmap"],"checkpoint_names":prepared["checkpoint_names"],"source_rows":prepared["source_rows"],"all_exclusions":prepared["all_exclusions"],"compact_correction":prepared["compact_correction"],"unresolved_compact_candidates":[],"target_blockhash":prepared["headers"][LAST.to_string()]["blockhash"],"terminal_accounts_hash":"5FXBLFkMpTiTTJjDhZxsd2prANdjUbWPkiq9D2x2Jy2t","snapshot_payload_bytes_to_transfer":0,"predecessor_full_poh_verified":true,"predecessor_strict_overlap_verified":true,"predecessor_pid1_and_physical_closure_verified":true,"strict_all_record_fields_required":true,"raw_write_translation":false,"successor_native_ready":false,"successor_full_poh_verified":false,"successor_strict_overlap_verified":false,"replay_admitted":false,"publication_authorized":false,"source_refs":i.refs});
    i.recheck()?;
    ensure!(
        held.iter().map(stamp).collect::<Result<Vec<_>>>()? == held_before
            && output_stamp(&full["archive"], &archive)? == archive_before
            && output_stamp(&full["manifest"], &native_path)? == manifest_before,
        "held or output identity changed before write"
    );
    output(out, &encoded(&result)?)
}
unsafe extern "C" {
    fn geteuid() -> u32;
}
fn main() -> Result<()> {
    ensure!(
        unsafe { geteuid() } == 0,
        "root-owned qualification required"
    );
    let args = std::env::args().skip(1).collect::<Vec<_>>();
    let result = match args.first().map(String::as_str) {
        Some("prepare") if args.len() == 4 => {
            let out = Path::new(&args[3]);
            let value = static_packet(&reference(&args[1], &args[2]), out, true)?;
            output(&out.join("static-source.json"), &encoded(&value)?)?
        }
        Some("close") if args.len() == 6 => close(
            &reference(&args[1], &args[2]),
            &reference(&args[3], &args[4]),
            Path::new(&args[5]),
        )?,
        _ => anyhow::bail!(
            "usage: epoch212_91692166_retained_source_v2 prepare REQUEST SHA256 EXISTING_ROOT_0700_OUTPUT_DIR | close STATIC SHA256 CLOSURE_REFERENCES SHA256 NEW_OUTPUT"
        ),
    };
    println!("{}", serde_json::to_string(&result)?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn checkpoint() -> Value {
        json!({"slot":SEAM,"accounts_hash":"GcoNPvZGV2UMG4zxrNKpk2Ne6rgXmYjYZ7QVewGMDKVG","bank_hash":"sAPQnUjyMThLt43kbpFJQHD9V5dRKTFQFTGYbvLCnWa","last_blockhash":"5ShUefjqEzrQchwCqT4f5Lp9ZP642EuSV93YdPWrdMaS","capitalization":501828342304546011u64,"transaction_count":24022442487u64,"tick_height":5867850112u64,"slot_complete":true,"next_write_version":92134885252u64,"write_count":381})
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
        assert!(exact_checkpoint(&v, LAST).is_err());
    }
    fn unit(name: &str, iid: &str) -> Value {
        json!({"Id":name,"InvocationID":iid,"ActiveState":"inactive","MainPID":"0","ControlPID":"0","ControlGroup":"","Job":"","Result":"success","ExecMainStatus":"0"})
    }
    #[test]
    fn successful_unit_requires_exact_identity_and_complete_drain() {
        let v = unit(UNIT, PRODUCER);
        assert!(closed_unit(&v, UNIT, PRODUCER).is_ok());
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
            assert!(closed_unit(&bad, UNIT, PRODUCER).is_err());
        }
    }
    fn late_guard_fixture() -> (Value, Value) {
        // Synthetic unit-test metadata, never written to a production receipt path.
        let t = json!({"boot_id":"6d947943ee2d44eaa0b5bf86f46c9f1f","producer":{"ExecMainExitTimestampMonotonic":"266881331707"},"timer":{"Id":TIMER,"ActiveState":"inactive","InvocationID":"","Job":""},"guard":{"Id":GUARD,"InvocationID":"f7a887374881495bb31ba194c79171bd","ActiveState":"failed","MainPID":"0","ControlPID":"0","ControlGroup":"","Job":"","Result":"exit-code","ExecMainStatus":"1","ExecMainStartTimestampMonotonic":"266941781168","ExecMainExitTimestampMonotonic":"266941837187"}});
        let e = json!({"MESSAGE":"guarded producer disappeared without a stop intent","_SYSTEMD_UNIT":GUARD,"_SYSTEMD_INVOCATION_ID":"f7a887374881495bb31ba194c79171bd","_BOOT_ID":"6d947943ee2d44eaa0b5bf86f46c9f1f","__CURSOR":"s=synthetic-test-only","__MONOTONIC_TIMESTAMP":"266941800000"});
        (t, e)
    }
    #[test]
    fn only_exact_post_exit_guard_event_is_explainable() {
        let (t, e) = late_guard_fixture();
        assert!(guard_policy(&t, Some(&e)).is_ok());
        assert!(guard_policy(&t, None).is_err());
        for key in [
            "MESSAGE",
            "_SYSTEMD_UNIT",
            "_SYSTEMD_INVOCATION_ID",
            "_BOOT_ID",
            "__CURSOR",
        ] {
            let mut bad = e.clone();
            bad[key] = json!("changed");
            assert!(guard_policy(&t, Some(&bad)).is_err());
        }
        for timestamp in ["0", "266881331706", "266941837188"] {
            let mut bad = e.clone();
            bad["__MONOTONIC_TIMESTAMP"] = json!(timestamp);
            assert!(guard_policy(&t, Some(&bad)).is_err());
        }
        let mut bad = t.clone();
        bad["guard"]["ExecMainStartTimestampMonotonic"] = json!("266881331707");
        assert!(guard_policy(&bad, Some(&e)).is_err());
    }
    fn closure_fixture() -> (Value, Value, Value, Value, Value, Value, Value, Value) {
        let reference = |name: &str| json!({"path":format!("/synthetic-test-only/{name}"),"sha256":"a".repeat(64)});
        let r = json!({"terminal":reference("terminal"),"full_poh":reference("full"),"strict_overlap":reference("strict"),"completion":reference("completion"),"launch":reference("launch")});
        let archive = reference("archive");
        let native = reference("manifest");
        let t = json!({"schema":"foundation-epoch212-91685157-retained-disk-terminal-v1","state":"checkpoint-verified","invocation_id":PRODUCER,"failure":null,"recorded_positions":49616,"first_recorded_slot":FIRST,"last_slot":SEAM,"producer_drained":true,"guard_drained":true,"launch":super::reference(format!("{STATE}/cadence-registration.json"),REG_SHA),"private_output":{"archive":archive,"manifest":native,"native_manifest_complete_verified":true},"publication_authorized":false});
        let p = json!({"predecessor_terminal":reference("older-terminal"),"predecessor_poh_drain":reference("older-drain")});
        let full = json!({"schema":"foundation-epoch212-91685157-independent-private-poh-v1","full_poh_verified":true,"positions":49616,"blocks":43300,"skipped_slots":6316,"verifier_invocation":VERIFY_IID,"producer_invocation":PRODUCER,"launch":r["launch"],"terminal":r["terminal"],"archive":archive,"manifest":native,"publication_authorized":false});
        let strict = json!({"schema":"foundation-epoch212-91685157-strict-retained-overlap-v1","strict_overlap_accepted":true,"successor_invocation":PRODUCER,"first_slot":FIRST,"last_slot":91677935,"positions":42394,"blocks":37000,"skipped_slots":5394,"raw_write_start":92024232604u64,"raw_write_end_exclusive":92118811955u64,"predecessor":p["predecessor_terminal"],"predecessor_verified_drain":p["predecessor_poh_drain"],"successor_full_poh":r["full_poh"],"successor":r["terminal"],"successor_archive":archive,"publication_authorized":false});
        let mut completed = full.clone();
        completed["schema"] =
            json!("foundation-epoch212-91685157-independent-private-full-and-overlap-v1");
        completed["strict_overlap_verified"] = json!(true);
        completed["overlap_positions"] = json!(42394);
        completed["full_poh"] = r["full_poh"].clone();
        completed["strict_overlap"] = r["strict_overlap"].clone();
        let drain = json!({"guarded_producer_closed":true,"pid1_success_cursor":"s=synthetic-test-only","verifier_invocation":VERIFY_IID,"launch":r["launch"],"completion":r["completion"],"publication_authorized":false});
        let launch =
            json!({"owner":{"InvocationID":VERIFY_IID,"Id":VERIFY_UNIT},"terminal":r["terminal"]});
        (r, t, full, strict, completed, drain, launch, p)
    }
    #[test]
    fn exact_full_strict_completion_joins_are_required() {
        let (r, t, f, s, c, d, l, p) = closure_fixture();
        assert!(closure_policy(&r, &t, &f, &s, &c, &d, &l, &p).is_ok());
        for key in [
            "full_poh_verified",
            "positions",
            "blocks",
            "skipped_slots",
            "producer_invocation",
            "verifier_invocation",
            "launch",
            "terminal",
            "archive",
            "manifest",
            "publication_authorized",
        ] {
            let mut bad = f.clone();
            bad[key] = Value::Null;
            assert!(closure_policy(&r, &t, &bad, &s, &c, &d, &l, &p).is_err());
        }
        for key in [
            "strict_overlap_accepted",
            "successor_invocation",
            "first_slot",
            "last_slot",
            "positions",
            "blocks",
            "skipped_slots",
            "raw_write_start",
            "raw_write_end_exclusive",
            "predecessor",
            "predecessor_verified_drain",
            "successor_full_poh",
            "successor",
            "successor_archive",
        ] {
            let mut bad = s.clone();
            bad[key] = Value::Null;
            assert!(closure_policy(&r, &t, &f, &bad, &c, &d, &l, &p).is_err());
        }
    }
    #[test]
    fn successful_archive_cannot_substitute_for_real_drain_or_completion() {
        let (r, t, f, s, c, d, l, p) = closure_fixture();
        for key in [
            "guarded_producer_closed",
            "pid1_success_cursor",
            "verifier_invocation",
            "launch",
            "completion",
        ] {
            let mut bad = d.clone();
            bad[key] = Value::Null;
            assert!(closure_policy(&r, &t, &f, &s, &c, &bad, &l, &p).is_err());
        }
        for key in [
            "full_poh_verified",
            "strict_overlap_verified",
            "overlap_positions",
            "verifier_invocation",
            "full_poh",
            "strict_overlap",
        ] {
            let mut bad = c.clone();
            bad[key] = Value::Null;
            assert!(closure_policy(&r, &t, &f, &s, &bad, &d, &l, &p).is_err());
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
            assert!(compact_rows(&bytes, FIRST, LAST).is_err());
        }
        let mut bytes = vec![0; 41];
        bytes[..8].copy_from_slice(b"compiszd");
        bytes[8..12].copy_from_slice(&13u32.to_le_bytes());
        bytes[12..20].copy_from_slice(&36u64.to_le_bytes());
        bytes[20..24].copy_from_slice(&1u32.to_le_bytes());
        bytes[24] = 1;
        assert!(compact_rows(&bytes, 211 * 432000, LAST).is_err());
        assert!(compact_rows(&bytes, FIRST, 213 * 432000).is_err());
    }
    #[test]
    fn full_byte_prefix_bitmap_tail_is_valid_without_shift_overflow() {
        assert_eq!((SEAM - FIRST + 1) % 8, 0);
        let last = 0xffu8;
        assert_eq!(u64::from(last) >> ((SEAM - FIRST) % 8 + 1), 0);
        assert_eq!(LAST - FIRST + 1, 56625);
    }

    #[test]
    fn four_exclusions_are_exact_and_preserve_all_produced_slots() {
        let mut seen: BTreeSet<u64> = (FIRST..=SEAM)
            .filter(|x| ![91638123, 91647491, 91659980].contains(x))
            .take(43300)
            .collect();
        seen.extend(
            (SEAM + 1..=LAST)
                .filter(|x| !(91686816..91686824).contains(x))
                .take(6100),
        );
        let mut exclusions = [91638123, 91647491, 91659980, GAP];
        exclusion_policy(&exclusions, &seen).unwrap();
        assert!(exclusion_policy(&exclusions[..3], &seen).is_err());
        for n in 0..4 {
            let save = exclusions[n];
            exclusions[n] += 1;
            assert!(exclusion_policy(&exclusions, &seen).is_err());
            exclusions[n] = save;
        }
        seen.remove(&91686824);
        seen.insert(GAP);
        assert!(exclusion_policy(&exclusions, &seen).is_err());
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
        let mut v = json!({"schema":"foundation-212-91692166-compact-candidates-diagnostic-v1","epoch":212,"range":[FIRST,LAST],"full_positions":56625,"complete_candidate_set":true,"classification":"unclassified-compact-only-candidates"});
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
    fn retired_units_require_absence_and_independent_pid1_exit() {
        let mut state = json!({"Id":VERIFY_UNIT,"InvocationID":"","ActiveState":"inactive","LoadState":"not-found","MainPID":"0","ControlPID":"0","Job":"","ControlGroup":"","Result":"success","ExecMainStatus":"0"});
        retired_service(&state, VERIFY_UNIT).unwrap();
        for k in [
            "MainPID",
            "ControlPID",
            "Job",
            "ControlGroup",
            "InvocationID",
            "LoadState",
            "ExecMainStatus",
            "Result",
            "Id",
        ] {
            let mut bad = state.clone();
            bad[k] = json!("1");
            assert!(retired_service(&bad, VERIFY_UNIT).is_err());
        }
        state["InvocationID"] = json!(VERIFY_IID);
        assert!(retired_service(&state, VERIFY_UNIT).is_err());
        let e = |msg: &str, clock: &str| json!({"_PID":"1","_UID":"0","_BOOT_ID":"boot","UNIT":VERIFY_UNIT,"INVOCATION_ID":VERIFY_IID,"MESSAGE_ID":msg,"__CURSOR":format!("s={clock}"),"__MONOTONIC_TIMESTAMP":clock});
        let pair = json!({"cursor":"s=2","start":e("39f53479d3a045ac8e11786248231fbf","1"),"exit":e("7ad2d189f7e94e70a38c781354912448","2")});
        pid1_pair(&pair, VERIFY_UNIT, VERIFY_IID, "boot").unwrap();
        for k in [
            "_PID",
            "_UID",
            "_BOOT_ID",
            "UNIT",
            "INVOCATION_ID",
            "MESSAGE_ID",
            "__CURSOR",
            "__MONOTONIC_TIMESTAMP",
        ] {
            let mut bad = pair.clone();
            bad["exit"][k] = Value::Null;
            assert!(pid1_pair(&bad, VERIFY_UNIT, VERIFY_IID, "boot").is_err());
        }
    }
}
