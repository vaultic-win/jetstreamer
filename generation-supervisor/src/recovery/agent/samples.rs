//! Controller spot checks on authenticated, previously verified R2 pairs.
//! The monitor also uses the framing parser to locate local reader partitions.
//! Only sparse, independently decodable archive buckets enter the offline sandbox.
//! A successful sample says nothing about the rest of the archive.
use crate::{r2, state::sha};
use anyhow::{Context, Result, anyhow, ensure};
use reqwest::{StatusCode, blocking::Client, header};
use serde_json::{Value, json};
use std::{
    fs::{DirBuilder, File},
    io::{Read, Write},
    os::unix::fs::{DirBuilderExt, FileExt, OpenOptionsExt},
    path::Path,
    sync::atomic::{AtomicBool, Ordering},
    time::{Duration, Instant},
};
use xxhash_rust::xxh64::xxh64;

#[derive(Debug)]
pub(crate) struct Corruption {
    pub epoch: u64,
    pub reason: String,
    pub evidence: Value,
}

impl std::fmt::Display for Corruption {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "epoch {}: {}", self.epoch, self.reason)
    }
}
impl std::error::Error for Corruption {}

const SLOTS: u64 = 432_000;
const FOOTER: u64 = 48;
const MAX_HEADER: u64 = 1 << 20;
const MAX_BUCKET: u64 = 128 << 20;
const MAX_REQUEST: u64 = 4 << 20;
const MAX_INDEX: u64 = 16 << 20;

// Signed inventory is collected outside the sandbox. Never serialize an
// Observation into it (destination account, status and object metadata).
struct Budget<'a> {
    cancel: &'a AtomicBool,
    deadline: Instant,
}

impl Budget<'_> {
    fn remaining(&self) -> Result<Duration> {
        let left = self.deadline.saturating_duration_since(Instant::now());
        ensure!(
            !self.cancel.load(Ordering::Acquire) && !left.is_zero(),
            "R2 spot check cancelled or timed out"
        );
        Ok(left)
    }
}

// Stratify the *eligible* population in epoch order. Even a sparse inventory
// samples the early, middle and late ranges without replacement. No caller
// or proposed patch chooses epochs or buckets.
fn random(upper: u64) -> Result<u64> {
    use ring::rand::{SecureRandom, SystemRandom};
    ensure!(upper != 0, "no eligible spot checks");
    let limit = u64::MAX - u64::MAX % upper;
    let mut bytes = [0; 8];
    loop {
        SystemRandom::new()
            .fill(&mut bytes)
            .map_err(|_| anyhow!("sample entropy unavailable"))?;
        let n = u64::from_le_bytes(bytes);
        if n < limit {
            return Ok(n % upper);
        }
    }
}

fn select(rows: &[r2::Observation]) -> Result<Vec<&r2::Observation>> {
    let mut ready = Vec::new();
    let first = rows
        .first()
        .context("no authenticated inventory for spot checks")?;
    first.destination.validate()?;
    let mut seen = std::collections::BTreeSet::new();
    for row in rows {
        ensure!(
            row.destination == first.destination && seen.insert(row.pair.epoch),
            "mixed or duplicate archive inventory"
        );
        if row.pair.classify()?.state == r2::InventoryState::ReadyPair {
            ready.push(row);
        }
    }
    ready.sort_unstable_by_key(|row| row.pair.epoch);
    ensure!(
        ready.len() >= 3,
        "need previously verified R2 pairs from three epoch ranges"
    );
    let mut selected = Vec::with_capacity(3);
    for part in 0..3 {
        let group = &ready[part * ready.len() / 3..(part + 1) * ready.len() / 3];
        selected.push(group[random(group.len() as u64)? as usize]);
    }
    Ok(selected)
}

// Mirrors jetstreamer-firehose's pinned range reader. A partial response
// may neither follow redirects nor replace or decompress the object.
fn check_headers(
    status: StatusCode,
    headers: &header::HeaderMap,
    tag: &str,
    length: u64,
    offset: u64,
    bytes: u64,
) -> Result<()> {
    let expected_range = format!("bytes {offset}-{}/{length}", offset + bytes - 1);
    ensure!(
        status == StatusCode::PARTIAL_CONTENT,
        "public R2 did not serve a pinned range"
    );
    for (name, expected) in [
        (header::ETAG, format!("\"{tag}\"")),
        (header::CONTENT_RANGE, expected_range),
        (header::CONTENT_LENGTH, bytes.to_string()),
    ] {
        let all = headers.get_all(name);
        let mut actual = all.iter();
        ensure!(
            actual
                .next()
                .is_some_and(|v| v.as_bytes() == expected.as_bytes())
                && actual.next().is_none(),
            "R2 range identity mismatch"
        );
    }
    let all = headers.get_all(header::CONTENT_ENCODING);
    let mut enc = all.iter();
    ensure!(
        enc.next()
            .is_none_or(|v| v.as_bytes().eq_ignore_ascii_case(b"identity"))
            && enc.next().is_none(),
        "unexpected range encoding"
    );
    Ok(())
}

fn client() -> Result<Client> {
    Client::builder()
        .https_only(true)
        .no_proxy()
        .redirect(reqwest::redirect::Policy::none())
        .retry(reqwest::retry::never())
        .connect_timeout(Duration::from_secs(10))
        .build()
        .map_err(|_| anyhow!("R2 sample client unavailable"))
}

// A complete bucket can exceed one request's timeout on a slow connection.
// Never switch samples or refresh the deadline. Check each response against
// the original archive, and only expose the fully assembled logical range.
fn fetch_range(
    budget: &Budget<'_>,
    archive: &r2::ArchiveHead,
    offset: u64,
    bytes: u64,
    mut fetch: impl FnMut(u64, u64) -> Result<Vec<u8>>,
) -> Result<Vec<u8>> {
    ensure!(
        (1..=MAX_BUCKET).contains(&bytes)
            && bytes < archive.length
            && offset
                .checked_add(bytes)
                .is_some_and(|end| end <= archive.length),
        "R2 sample exceeds range budget"
    );
    let mut data = Vec::new();
    while (data.len() as u64) < bytes {
        budget.remaining()?;
        let done = data.len() as u64;
        let chunk = (bytes - done).min(MAX_REQUEST);
        let part = fetch(offset + done, chunk)?;
        ensure!(part.len() as u64 == chunk, "wrong R2 sample chunk length");
        if chunk == bytes {
            return Ok(part);
        }
        if done == 0 {
            data.reserve_exact(bytes as usize);
        }
        data.extend_from_slice(&part);
    }
    Ok(data)
}

fn get(
    client: &Client,
    budget: &Budget<'_>,
    row: &r2::Observation,
    offset: u64,
    bytes: u64,
) -> Result<Vec<u8>> {
    let archive = row.pair.archive.as_ref().context("missing archive")?;
    fetch_range(budget, archive, offset, bytes, |offset, bytes| {
        let response = client
            .get(format!(
                "{}{}",
                r2::PUBLIC_ORIGIN,
                r2::archive_key(row.pair.epoch)?
            ))
            .header(header::ACCEPT_ENCODING, "identity")
            .header(header::CACHE_CONTROL, "no-cache")
            .header(
                header::RANGE,
                format!("bytes={offset}-{}", offset + bytes - 1),
            )
            .header(header::IF_MATCH, format!("\"{}\"", archive.etag))
            .timeout(budget.remaining()?.min(Duration::from_secs(60)))
            .send()
            .map_err(|_| anyhow!("R2 sample transport failed"))?;
        body(response, budget, archive, offset, bytes)
    })
}

fn body(
    mut response: reqwest::blocking::Response,
    budget: &Budget<'_>,
    archive: &r2::ArchiveHead,
    offset: u64,
    bytes: u64,
) -> Result<Vec<u8>> {
    check_headers(
        response.status(),
        response.headers(),
        &archive.etag,
        archive.length,
        offset,
        bytes,
    )?;
    let mut data = Vec::with_capacity(bytes as usize);
    let mut buf = [0u8; 64 * 1024];
    loop {
        budget.remaining()?;
        let n = response
            .read(&mut buf)
            .map_err(|_| anyhow!("R2 sample body unavailable"))?;
        if n == 0 {
            break;
        }
        ensure!(data.len() + n <= bytes as usize, "oversized R2 sample");
        data.extend_from_slice(&buf[..n]);
    }
    ensure!(data.len() == bytes as usize, "short R2 sample");
    Ok(data)
}

// Framing integers use native Lencode for both JSHZN versions. Keep the
// controller independent of candidate decoding code. Full codec validation
// (including the prime table and every slot) belongs to the isolated reader.
fn integer(src: &mut &[u8]) -> Result<u64> {
    let (&first, rest) = src.split_first().context("short archive field")?;
    *src = rest;
    if first <= 127 {
        return Ok(u64::from(first));
    }
    let n = (first & 127) as usize;
    ensure!(
        (1..=8).contains(&n) && rest.len() >= n && rest[n - 1] != 0 && (n != 1 || rest[0] > 127),
        "invalid archive field"
    );
    let mut b = [0; 8];
    b[..n].copy_from_slice(&rest[..n]);
    *src = &rest[n..];
    Ok(u64::from_le_bytes(b))
}

#[derive(Debug)]
struct Footer {
    offset: u64,
    len: u64,
    count: u64,
    hash: u64,
}

fn footer(tail: &[u8], size: u64) -> Result<Footer> {
    ensure!(
        tail.len() == FOOTER as usize && tail[32..40] == [0; 8] && &tail[40..] == b"\0\0NZHSJ1",
        "invalid R2 archive footer"
    );
    let field = |p: usize| u64::from_le_bytes(tail[p..p + 8].try_into().unwrap());
    let f = Footer {
        offset: field(0),
        len: field(8),
        count: field(16),
        hash: field(24),
    };
    ensure!(
        (1..=MAX_INDEX).contains(&f.len)
            && (2..=SLOTS).contains(&f.count)
            && f.offset > 17
            && f.offset.checked_add(f.len + FOOTER) == Some(size),
        "invalid R2 archive index bounds"
    );
    Ok(f)
}

#[derive(Debug, Clone, Copy)]
struct Bucket {
    number: u64,
    first: u64,
    slots: u64,
    offset: u64,
    len: u64,
}

enum ChecksumTarget {
    Index,
    Bucket(Bucket),
}

impl ChecksumTarget {
    fn label(&self) -> &'static str {
        match self {
            Self::Index => "index",
            Self::Bucket(_) => "bucket",
        }
    }
}

fn header_len(prefix: &[u8]) -> Result<u64> {
    let mut rest = prefix
        .strip_prefix(b"JSHZN1\0\0")
        .context("bad archive magic")?;
    let size = integer(&mut rest)?;
    ensure!((1..=MAX_HEADER).contains(&size), "oversized archive header");
    Ok(size + (prefix.len() - rest.len()) as u64)
}

fn visit_buckets(
    epoch: u64,
    head: &[u8],
    footer: &Footer,
    index: &[u8],
    mut visit: impl FnMut(Bucket),
) -> Result<()> {
    ensure!(
        header_len(head)? == head.len() as u64,
        "unexpected archive header length"
    );
    let mut fields = &head[8..];
    integer(&mut fields)?;
    let version = integer(&mut fields)?;
    let width = integer(&mut fields)?;
    let start = epoch.checked_mul(SLOTS).context("epoch overflow")?;
    let end = start.checked_add(SLOTS).context("slot range overflow")?;
    ensure!(
        (1..=u16::MAX as u64).contains(&width)
            && integer(&mut fields)? == epoch
            && integer(&mut fields)? == start
            && integer(&mut fields)? == SLOTS
            && footer.count == SLOTS.div_ceil(width),
        "archive header or coverage mismatch"
    );
    integer(&mut fields)?; // prime table, checked by ArchiveReader::open
    ensure!(
        matches!((version, integer(&mut fields)?), (1, 0) | (2, 1)),
        "unsupported archive format"
    );
    let mut src = index;
    ensure!(
        integer(&mut src)? == footer.count,
        "archive bucket count mismatch"
    );
    let mut offset = head.len() as u64;
    for number in 0..footer.count {
        let first = integer(&mut src)?;
        let here = integer(&mut src)?;
        let len = integer(&mut src)?;
        ensure!(
            first == start + number * width && here == offset && (1..=772 << 20).contains(&len),
            "noncontiguous or invalid archive bucket"
        );
        offset = offset.checked_add(len).context("bucket overflow")?;
        visit(Bucket {
            number,
            first,
            slots: width.min(end - first),
            offset: here,
            len,
        });
    }
    ensure!(
        src.is_empty() && offset == footer.offset,
        "archive index does not cover bucket region"
    );
    Ok(())
}

fn choose(epoch: u64, head: &[u8], footer: &Footer, index: &[u8]) -> Result<Bucket> {
    let mut eligible = Vec::new();
    visit_buckets(epoch, head, footer, index, |bucket| {
        if bucket.len <= MAX_BUCKET {
            eligible.push(bucket);
        }
    })?;
    Ok(eligible[random(eligible.len() as u64)? as usize])
}

/// Byte spans assigned by firehose_horizon::partition_buckets for a full
/// epoch. Positional reads leave the worker's file position untouched. This
/// validates the layout for an estimate only, never the payload or playback.
pub(crate) fn local_playback_extents(
    file: &File,
    epoch: u64,
    threads: usize,
) -> Result<Vec<std::ops::Range<u64>>> {
    let meta = file.metadata()?;
    let size = meta.len();
    ensure!(
        meta.is_file() && (FOOTER + 18..=5 << 40).contains(&size),
        "invalid local archive size or type"
    );
    let mut tail = [0; FOOTER as usize];
    file.read_exact_at(&mut tail, size - FOOTER)?;
    let f = footer(&tail, size)?;
    ensure!(
        (1..=32).contains(&threads) && threads <= f.count as usize,
        "invalid or empty playback partition"
    );
    let mut prefix = [0; 17];
    file.read_exact_at(&mut prefix, 0)?;
    let len = header_len(&prefix)?;
    ensure!(len > 17 && len < f.offset, "bad archive framing");
    let mut head = vec![0; len as usize];
    head[..17].copy_from_slice(&prefix);
    file.read_exact_at(&mut head[17..], 17)?;
    let mut index = vec![0; f.len as usize];
    file.read_exact_at(&mut index, f.offset)?;
    ensure!(xxh64(&index, 0) == f.hash, "local index checksum mismatch");

    // Give one extra bucket to each of the first remainder workers.
    let per = f.count as usize / threads;
    let remainder = f.count as usize % threads;
    let mut ranges = Vec::with_capacity(threads);
    let mut start = len;
    visit_buckets(epoch, &head, &f, &index, |bucket| {
        let n = ranges.len() + 1;
        if bucket.number as usize + 1 == n * per + n.min(remainder) {
            let end = bucket.offset + bucket.len;
            ranges.push(start..end);
            start = end;
        }
    })?;
    ensure!(
        ranges.len() == threads && start == f.offset,
        "incomplete playback coverage"
    );
    Ok(ranges)
}

fn payload(bucket: Bucket, frame: &[u8]) -> Result<(u64, &[u8])> {
    let mut src = frame;
    ensure!(
        integer(&mut src)? == bucket.first && integer(&mut src)? == bucket.slots,
        "archive bucket slot mismatch"
    );
    ensure!(
        integer(&mut src)? <= 2 && integer(&mut src)? <= 768 << 20,
        "unsupported bucket framing"
    );
    let len = integer(&mut src)?;
    let hash = integer(&mut src)?;
    ensure!(
        src.len() as u64 == len.checked_add(32).context("bucket size overflow")?,
        "bucket header disagrees with index"
    );
    Ok((hash, &src[32..])) // skip the fixed PoH anchor
}

// A checksum comparison depends on *both* ranges, e.g. the footer and
// index. Independently refetch every relevant byte from the signed API and
// compare the canonical pair again. A failed decode, changed object, stale
// public cache, unsupported framing or transport failure is never sufficient
// evidence for a corruption decision.
fn corroborate(
    budget: &Budget<'_>,
    row: &r2::Observation,
    target: ChecksumTarget,
    expected: u64,
    observed: u64,
    ranges: &[(u64, &[u8])],
) -> Result<()> {
    if observed == expected {
        return Ok(());
    }
    let kind = target.label();
    let epoch = row.pair.epoch;
    let archive = row.pair.archive.as_ref().context("missing archive")?;
    let live = r2::LiveR2::from_env(&row.destination)
        .map_err(|_| anyhow!("suspect {kind} checksum; independent R2 reader unavailable"))?;
    confirm(
        row,
        target,
        expected,
        observed,
        ranges,
        |offset, len| {
            fetch_range(budget, archive, offset, len, |offset, len| {
                // The signed client allows 30s per request. Preserve the shared deadline.
                ensure!(
                    budget.remaining()? > Duration::from_secs(30),
                    "no time for archive confirmation"
                );
                let response = live
                    .sample_range(epoch, offset, offset + len - 1, &archive.etag)
                    .map_err(|_| {
                        anyhow!("suspect {kind} checksum; independent read unavailable")
                    })?;
                body(response, budget, archive, offset, len)
            })
        },
        || {
            ensure!(
                budget.remaining()? > Duration::from_secs(90),
                "no time for archive recheck"
            );
            let pair = live
                .pair(epoch)
                .map_err(|_| anyhow!("suspect {kind} checksum; pair recheck unavailable"))?;
            budget.remaining()?;
            Ok(pair)
        },
    )
}

fn confirm(
    row: &r2::Observation,
    target: ChecksumTarget,
    expected: u64,
    observed: u64,
    ranges: &[(u64, &[u8])],
    mut signed: impl FnMut(u64, u64) -> Result<Vec<u8>>,
    recheck: impl FnOnce() -> Result<r2::Pair>,
) -> Result<()> {
    let epoch = row.pair.epoch;
    let archive = row.pair.archive.as_ref().context("missing archive")?;
    ensure!(
        expected != observed && !ranges.is_empty(),
        "insufficient checksum evidence"
    );
    let mut evidence = Vec::new();
    for &(offset, data) in ranges {
        let len = data.len() as u64;
        ensure!(
            len > 0 && signed(offset, len)? == data,
            "signed and public R2 ranges disagree"
        );
        evidence.push(json!({"offset":offset, "bytes":len, "sha256":sha(data)}));
    }
    let pair = recheck()?;
    ensure!(
        pair == row.pair,
        "authenticated R2 pair changed during spot check"
    );
    let mut evidence = json!({"epoch":epoch, "etag":archive.etag, "archive_bytes":archive.length,
        "sidecar_sha256":pair.classify()?.sidecar_sha256, "ranges":evidence,
        "expected_xxh64":format!("{expected:016x}"), "observed_xxh64":format!("{observed:016x}"),
        "public_matches_authenticated":true, "pair_rechecked":true});
    if let ChecksumTarget::Bucket(bucket) = target {
        evidence["bucket"] = json!(bucket.number);
        evidence["first_slot"] = json!(bucket.first);
        evidence["slots"] = json!(bucket.slots);
    }
    Err(Corruption {
        epoch,
        reason: format!("confirmed {} checksum mismatch", target.label()),
        evidence,
    }
    .into())
}

fn output(path: &Path) -> Result<File> {
    Ok(File::options()
        .create_new(true)
        .write(true)
        .mode(0o400)
        .open(path)?)
}

fn sample(
    mut fetch: impl FnMut(u64, u64) -> Result<Vec<u8>>,
    budget: &Budget<'_>,
    row: &r2::Observation,
    dir: &Path,
) -> Result<Value> {
    let epoch = row.pair.epoch;
    let archive = row.pair.archive.as_ref().context("missing archive")?;
    let size = archive.length;
    ensure!(
        (FOOTER + 18..=5 << 40).contains(&size),
        "archive size outside R2 limits"
    );
    let tail = fetch(size - FOOTER, FOOTER)?;
    let f = footer(&tail, size)?;
    let index = fetch(f.offset, f.len)?;
    corroborate(
        budget,
        row,
        ChecksumTarget::Index,
        f.hash,
        xxh64(&index, 0),
        &[(size - FOOTER, &tail), (f.offset, &index)],
    )?;
    let mut head = fetch(0, 17)?;
    let len = header_len(&head)?;
    ensure!(len > 17 && len < f.offset, "bad archive framing");
    head.extend(fetch(17, len - 17)?);
    let bucket = choose(epoch, &head, &f, &index)?;
    let frame = fetch(bucket.offset, bucket.len)?;
    let (expected, data) = payload(bucket, &frame)?;
    corroborate(
        budget,
        row,
        ChecksumTarget::Bucket(bucket),
        expected,
        xxh64(data, 0),
        &[(bucket.offset, &frame)],
    )?;

    // Preserve the original offsets, index checksum and authenticated length.
    // Unselected bytes remain holes, and this is never a publication input.
    let file = output(&dir.join(r2::archive_key(epoch)?))?;
    file.set_len(size)?;
    let mut ranges = Vec::new();
    for (offset, data) in [
        (0, &head),
        (bucket.offset, &frame),
        (f.offset, &index),
        (size - FOOTER, &tail),
    ] {
        budget.remaining()?;
        file.write_all_at(data, offset)?;
        ranges.push(json!({"offset":offset,"bytes":data.len(),"sha256":sha(data)}));
    }
    Ok(
        json!({"epoch":epoch,"archive_bytes":size,"etag":archive.etag,
        "sidecar_sha256":row.pair.classify()?.sidecar_sha256,"ranges":ranges,
        "bucket":bucket.number,"first_slot":bucket.first,"slots":bucket.slots}),
    )
}

pub(super) fn collect(
    verified: &[r2::Observation],
    work: &Path,
    cancel: &AtomicBool,
    deadline: Instant,
) -> Result<Value> {
    let budget = Budget {
        cancel,
        deadline: deadline.min(Instant::now() + Duration::from_secs(1800)),
    };
    budget.remaining()?;
    let selected = select(verified)?;
    ensure!(
        work.is_absolute() && work.canonicalize()? == work,
        "noncanonical sample workspace"
    );
    let dir = work.join("samples");
    DirBuilder::new().mode(0o700).create(&dir)?;
    let client = client()?;
    let mut samples = Vec::new();
    for row in selected {
        samples.push(
            sample(
                |offset, bytes| get(&client, &budget, row, offset, bytes),
                &budget,
                row,
                &dir,
            )
            .with_context(|| format!("R2 spot check on epoch {}", row.pair.epoch))?,
        );
    }
    budget.remaining()?;
    let proof = json!({"schema":"r2-bucket-samples-v1","samples":samples,
        "validator_sha256":sha(VALIDATOR)});
    output(&dir.join("manifest.json"))?.write_all(&serde_json::to_vec(&proof)?)?;
    output(&dir.join("verify_samples.rs"))?.write_all(VALIDATOR.as_bytes())?;
    Ok(proof)
}

// Attached by merge_tests only to the disposable candidate export. Do not
// splice candidate or remote strings into Rust source or command arguments.
// The actual reader verifies index/payload checksums and reconstructs account
// data for every ordered callback in the bucket, including leader skips.
pub(super) const VALIDATOR: &str = r#"
use jetstreamer_horizon::archive::{ArchiveReader, BlockNotification, EntryRecord, SlotKind, SlotVisitor};
use sha2::{Digest, Sha256};
use std::{fs::File, io::{Read, Seek, SeekFrom}, path::PathBuf};

struct Check { next: u64, open: bool }
impl SlotVisitor for Check {
    fn on_slot_start(&mut self, slot: u64, _: SlotKind) {
        assert!(!self.open && slot == self.next);
        self.open = true;
    }
    fn on_block(&mut self, block: &BlockNotification, _: &[EntryRecord]) {
        assert!(self.open && block.slot() == self.next);
        self.next += 1;
        self.open = false;
    }
}
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let root = PathBuf::from(std::env::args_os().nth(1).unwrap());
    let manifest: serde_json::Value = serde_json::from_reader(File::open(root.join("manifest.json"))?)?;
    assert_eq!(manifest["schema"], "r2-bucket-samples-v1");
    let samples = manifest["samples"].as_array().unwrap();
    assert_eq!(samples.len(), 3);
    let mut previous = 0;
    for sample in samples {
        let epoch = sample["epoch"].as_u64().unwrap();
        assert!(epoch > previous);
        previous = epoch;
        let mut file = File::open(root.join(format!("epoch-{epoch}.jet")))?;
        assert_eq!(file.metadata()?.len(), sample["archive_bytes"].as_u64().unwrap());
        let ranges = sample["ranges"].as_array().unwrap();
        assert_eq!(ranges.len(), 4);
        for range in ranges {
            let size = range["bytes"].as_u64().unwrap();
            assert!((1..=128 << 20).contains(&size));
            file.seek(SeekFrom::Start(range["offset"].as_u64().unwrap()))?;
            let mut hash = Sha256::new();
            let mut reader = (&mut file).take(size);
            let mut buf = [0; 65536];
            while reader.limit() > 0 {
                let n = reader.read(&mut buf)?;
                assert_ne!(n, 0);
                hash.update(&buf[..n]);
            }
            assert_eq!(format!("{:x}", hash.finalize()), range["sha256"].as_str().unwrap());
        }
        let mut reader = ArchiveReader::open(file)?;
        reader.verify_chain = true;
        let header = reader.header();
        assert_eq!((header.epoch, header.slot_start, header.slot_count), (epoch, epoch * 432000, 432000));
        let number = sample["bucket"].as_u64().unwrap() as usize;
        let bucket = reader.bucket_index()[number];
        let first = sample["first_slot"].as_u64().unwrap();
        let count = sample["slots"].as_u64().unwrap();
        assert_eq!(bucket.first_slot, first);
        assert_eq!(bucket.offset, ranges[1]["offset"].as_u64().unwrap());
        assert_eq!(bucket.len, ranges[1]["bytes"].as_u64().unwrap());
        assert_eq!(count, (header.slot_start + header.slot_count - first).min(header.bucket_slots as u64));
        let mut check = Check { next: first, open: false };
        assert_eq!(reader.read_bucket(number, &mut check)?, count);
        assert!(count > 0 && !check.open && check.next == first + count);
    }
    Ok(())
}
"#;

#[cfg(test)]
pub(super) mod tests {
    use super::*;

    #[test]
    #[ignore = "reads three bounded public archive samples using a controller-supplied authenticated inventory"]
    fn live_r2_spot_check() -> Result<()> {
        let path = std::env::var_os("GS_R2_SAMPLE_INVENTORY")
            .context("set GS_R2_SAMPLE_INVENTORY to authenticated Observation array")?;
        let rows: Vec<r2::Observation> = serde_json::from_reader(File::open(&path)?)?;
        let root = tempfile::tempdir_in(Path::new(&path).parent().context("inventory path")?)?;
        let result = collect(
            &rows,
            root.path(),
            &AtomicBool::new(false),
            Instant::now() + Duration::from_secs(1800),
        )?;
        let selected = result["samples"].as_array().unwrap();
        assert_eq!(selected.len(), 3);
        for item in selected {
            eprintln!(
                "epoch {} bucket {} slots {} bytes {}",
                item["epoch"], item["bucket"], item["slots"], item["ranges"][1]["bytes"]
            );
        }
        Ok(())
    }

    pub(in crate::recovery::agent) fn row(epoch: u64) -> r2::Observation {
        r2::Observation {
            destination: r2::Destination {
                account: "0".repeat(32),
                bucket: r2::BUCKET.into(),
                public_origin: r2::PUBLIC_ORIGIN.into(),
            },
            pair: r2::Pair {
                epoch,
                archive: Some(r2::ArchiveHead {
                    length: 1 << 30,
                    etag: "test-41".into(),
                    version: None,
                    content_type: "binary/octet-stream".into(),
                    metadata: [("private".into(), "private-metadata".into())].into(),
                    checksum_sha256: None,
                    checksum_type: None,
                }),
                checksum: Some(r2::Object {
                    etag: "side".into(),
                    version: None,
                    bytes: r2::checksum_bytes(epoch, &"a".repeat(64)).unwrap(),
                }),
            },
            status: None,
        }
    }

    #[test]
    fn select_distinct_strata_from_canonical_pairs_only() -> Result<()> {
        let mut rows = [240, 290, 203, 241, 202, 292, 249].map(row);
        rows[6].pair.checksum = None;
        for _ in 0..8 {
            let pick = select(&rows)?;
            assert_eq!(pick.len(), 3);
            assert!(matches!(pick[0].pair.epoch, 202 | 203));
            assert!(matches!(pick[1].pair.epoch, 240 | 241));
            assert!(matches!(pick[2].pair.epoch, 290 | 292));
        }
        assert!(select(&rows[..2]).is_err());
        rows[2].destination.account = "b".repeat(32);
        assert!(select(&rows).is_err());
        rows[2] = row(290);
        assert!(select(&rows).is_err());
        rows[2] = row(203);
        rows[2].pair.archive.as_mut().unwrap().etag = "W/\"test\"".into();
        assert!(select(&rows).is_err());
        Ok(())
    }

    #[test]
    fn response_must_match_exact_signed_identity() -> Result<()> {
        use header::*;
        let mut good = HeaderMap::new();
        good.insert(ETAG, "\"tag\"".parse()?);
        good.insert(CONTENT_RANGE, "bytes 11-13/25".parse()?);
        good.insert(CONTENT_LENGTH, "3".parse()?);
        let check = |s, h: &HeaderMap| check_headers(s, h, "tag", 25, 11, 3);
        check(StatusCode::PARTIAL_CONTENT, &good)?;
        assert!(check(StatusCode::OK, &good).is_err());
        for (k, v) in [
            (ETAG, "W/\"tag\""),
            (ETAG, "\"other\""),
            (CONTENT_LENGTH, "4"),
            (CONTENT_RANGE, "bytes 11-13/24"),
            (CONTENT_RANGE, "bytes 12-14/25"),
            (CONTENT_ENCODING, "gzip"),
        ] {
            let mut bad = good.clone();
            bad.insert(k, v.parse()?);
            assert!(check(StatusCode::PARTIAL_CONTENT, &bad).is_err());
        }
        good.append(ETAG, "\"tag\"".parse()?);
        assert!(check(StatusCode::PARTIAL_CONTENT, &good).is_err());
        Ok(())
    }

    #[test]
    fn corrupt_requires_identical_signed_bytes_and_unchanged_pair() {
        let o = row(220);
        let evidence: &[(u64, &[u8])] = &[(100, b"bad"), (120, b"tag")];
        let check = |last: &[u8], pair: Result<r2::Pair>| {
            confirm(
                &o,
                ChecksumTarget::Index,
                3,
                4,
                evidence,
                |offset, bytes| {
                    assert_eq!(bytes, 3);
                    Ok(if offset == 100 {
                        b"bad".to_vec()
                    } else {
                        last.to_vec()
                    })
                },
                || pair,
            )
            .context("outer")
            .unwrap_err()
        };
        let err = check(b"tag", Ok(o.pair.clone()));
        let bad = err.downcast_ref::<Corruption>().unwrap();
        assert_eq!(bad.epoch, 220);
        for key in ["bucket", "first_slot", "slots"] {
            assert!(bad.evidence.get(key).is_none());
        }
        assert_eq!(bad.evidence["ranges"][0]["sha256"], sha(b"bad"));
        assert!(!bad.evidence.to_string().contains("private-metadata"));
        let mut changed = o.pair.clone();
        changed.archive.as_mut().unwrap().length += 1;
        assert!(!check(b"tag", Ok(changed)).is::<Corruption>());
        assert!(!check(b"tag", Err(anyhow!("transport"))).is::<Corruption>());
        assert!(!check(b"NEW", Ok(o.pair.clone())).is::<Corruption>());
    }

    #[test]
    fn confirmed_bucket_records_numeric_coordinates_and_full_frame_hash() -> Result<()> {
        let o = row(220);
        let first = 220 * SLOTS + 17 * 128;
        let mut frame = ints(&[first, 128, 0, 3, 3, xxh64(b"abc", 0)]);
        frame.extend([0; 32]);
        frame.extend(b"bad");
        let bucket = Bucket {
            number: 17,
            first,
            slots: 128,
            offset: 100,
            len: frame.len() as u64,
        };
        let (expected, data) = payload(bucket, &frame)?;
        let error = confirm(
            &o,
            ChecksumTarget::Bucket(bucket),
            expected,
            xxh64(data, 0),
            &[(bucket.offset, &frame)],
            |offset, len| {
                assert_eq!((offset, len), (bucket.offset, bucket.len));
                Ok(frame.clone())
            },
            || Ok(o.pair.clone()),
        )
        .unwrap_err();
        let bad = error.downcast_ref::<Corruption>().unwrap();
        assert_eq!(bad.reason, "confirmed bucket checksum mismatch");
        assert_eq!(bad.evidence["bucket"].as_u64(), Some(17));
        assert_eq!(bad.evidence["first_slot"].as_u64(), Some(first));
        assert_eq!(bad.evidence["slots"].as_u64(), Some(128));
        assert_eq!(bad.evidence["ranges"][0]["sha256"], sha(&frame));
        assert_eq!(
            bad.evidence["observed_xxh64"],
            format!("{:016x}", xxh64(b"bad", 0))
        );
        Ok(())
    }

    #[test]
    fn large_bucket_pins_every_subrange_without_skips_or_overlap() -> Result<()> {
        let archive = row(213).pair.archive.unwrap();
        let cancel = AtomicBool::new(false);
        let budget = Budget {
            cancel: &cancel,
            deadline: Instant::now() + Duration::from_secs(30),
        };
        let start = 123;
        let mut reads = vec![];
        let data = fetch_range(&budget, &archive, start, MAX_REQUEST * 2 + 7, |at, n| {
            reads.push((at, n));
            Ok(vec![reads.len() as u8; n as usize])
        })?;
        assert_eq!(
            reads,
            [
                (start, MAX_REQUEST),
                (start + MAX_REQUEST, MAX_REQUEST),
                (start + 2 * MAX_REQUEST, 7)
            ]
        );
        for (i, chunk) in data.chunks(MAX_REQUEST as usize).enumerate() {
            assert!(chunk.iter().all(|b| *b == i as u8 + 1));
        }
        for (offset, size) in [
            (0, 0),
            (u64::MAX, 2),
            (start, MAX_BUCKET + 1),
            (archive.length - 2, 3),
        ] {
            assert!(fetch_range(&budget, &archive, offset, size, |_, _| unreachable!()).is_err());
        }
        assert!(fetch_range(&budget, &archive, start, MAX_REQUEST + 1, |_, _| Ok(vec![])).is_err());
        let mut calls = 0;
        let err = fetch_range(&budget, &archive, start, MAX_REQUEST + 1, |_, n| {
            calls += 1;
            cancel.store(true, Ordering::Release);
            Ok(vec![0; n as usize])
        });
        assert!(err.unwrap_err().to_string().contains("cancelled"));
        assert_eq!(calls, 1);
        Ok(())
    }

    #[test]
    fn budget_rejects_early_abort_and_deadline_before_io() {
        for (abort, secs) in [(true, 60), (false, 0)] {
            let cancel = AtomicBool::new(abort);
            let deadline = Instant::now() + Duration::from_secs(secs);
            let e = collect(
                &[row(201), row(202), row(203)],
                Path::new(""),
                &cancel,
                deadline,
            )
            .unwrap_err();
            assert!(e.to_string().contains("cancelled"));
        }
    }

    fn ints(fields: &[u64]) -> Vec<u8> {
        let mut v = vec![];
        for &f in fields {
            if f < 128 {
                v.push(f as u8);
            } else {
                let width = 8 - f.leading_zeros() as usize / 8;
                v.push(128 + width as u8);
                v.extend(&f.to_le_bytes()[..width]);
            }
        }
        v
    }

    // Eight unequal frames, the last covering only 12,000 slots. Sparse
    // payloads exercise just the same framing reads as the live monitor.
    fn indexed_file(gap: bool) -> Result<(File, Vec<u64>)> {
        let start = SLOTS * 201;
        let fields = ints(&[2, 60000, 201, start, SLOTS, 42, 1, 0, 0, 0]);
        let mut head = b"JSHZN1\0\0".to_vec();
        head.push(fields.len() as u8);
        head.extend(fields);
        let file = tempfile::tempfile()?;
        file.write_all_at(&head, 0)?;
        let mut index = ints(&[8]);
        let mut bounds = vec![head.len() as u64];
        for i in 0..8 {
            let here = *bounds.last().unwrap();
            let len = 1000 + i * 17;
            index.extend(ints(&[
                start + i * 60000,
                here + u64::from(gap && i == 2),
                len,
            ]));
            bounds.push(here + len);
        }
        let offset = bounds[8];
        let mut tail = Vec::new();
        for v in [offset, index.len() as u64, 8, xxh64(&index, 0), 0] {
            tail.extend(v.to_le_bytes());
        }
        tail.extend(b"\0\0NZHSJ1");
        file.write_all_at(&index, offset)?;
        file.write_all_at(&tail, offset + index.len() as u64)?;
        Ok((file, bounds))
    }

    #[test]
    fn local_playback_extents_match_balanced_bucket_groups_without_seeking() -> Result<()> {
        use std::io::Seek;
        let (mut file, b) = indexed_file(false)?;
        file.seek(std::io::SeekFrom::Start(555))?;
        for (threads, cuts) in [
            (1, vec![0, 8]),
            (3, vec![0, 3, 6, 8]),
            (4, vec![0, 2, 4, 6, 8]),
            (5, vec![0, 2, 4, 6, 7, 8]),
        ] {
            let expected: Vec<_> = cuts.windows(2).map(|v| b[v[0]]..b[v[1]]).collect();
            assert_eq!(local_playback_extents(&file, 201, threads)?, expected);
        }
        assert_eq!(file.stream_position()?, 555);
        Ok(())
    }

    #[test]
    fn local_playback_extents_reject_unbound_or_invalid_layouts() -> Result<()> {
        let (file, b) = indexed_file(false)?;
        for (epoch, threads) in [
            (201, 0),
            (201, 9),
            (201, usize::MAX),
            (202, 4),
            (u64::MAX, 4),
        ] {
            assert!(local_playback_extents(&file, epoch, threads).is_err());
        }
        assert!(local_playback_extents(&indexed_file(true)?.0, 201, 4).is_err());
        let n = file.metadata()?.len();
        for pos in [0, 9, b[8], n - FOOTER + 8, n - FOOTER + 24, n - 1] {
            let mut byte = [0];
            file.read_exact_at(&mut byte, pos)?;
            file.write_all_at(&[byte[0] ^ 1], pos)?;
            assert!(local_playback_extents(&file, 201, 4).is_err());
            file.write_all_at(&byte, pos)?;
        }
        file.set_len(FOOTER - 1)?;
        assert!(local_playback_extents(&file, 201, 4).is_err());
        Ok(())
    }

    #[test]
    fn only_required_ranges_materialized_for_a_complete_index() -> Result<()> {
        let mut o = row(201);
        let start = SLOTS * 201;
        let width = 54000;
        let fields = ints(&[2, width, 201, start, SLOTS, 42, 1, 0, 0, 0]);
        let mut bytes = b"JSHZN1\0\0".to_vec();
        bytes.push(fields.len() as u8);
        bytes.extend(fields);
        let mut index = ints(&[8]);
        for number in 0..8 {
            let first = start + number * width;
            let mut frame = ints(&[first, width, 0, 3, 3, xxh64(b"abc", 0)]);
            frame.extend([0; 32]);
            frame.extend(b"abc");
            index.extend(ints(&[first, bytes.len() as u64, frame.len() as u64]));
            bytes.extend(frame);
        }
        let mut tail = vec![];
        for v in [
            bytes.len() as u64,
            index.len() as u64,
            8,
            xxh64(&index, 0),
            0,
        ] {
            tail.extend(v.to_le_bytes());
        }
        tail.extend(b"\0\0NZHSJ1");
        bytes.extend(&index);
        bytes.extend(&tail);
        let size = bytes.len() as u64;
        o.pair.archive.as_mut().unwrap().length = size;
        let root = tempfile::tempdir()?;
        let mut total = 0;
        let mut requests = 0;
        let result = sample(
            |offset, len| {
                total += len;
                requests += 1;
                Ok(bytes[offset as usize..(offset + len) as usize].to_vec())
            },
            &Budget {
                cancel: &AtomicBool::new(false),
                deadline: Instant::now() + Duration::from_secs(60),
            },
            &o,
            root.path(),
        )?;
        assert_eq!(requests, 5);
        assert!(total < size);
        assert_eq!(result["slots"], width);
        assert!(!result.to_string().contains("private-metadata"));
        let file = std::fs::read(root.path().join("epoch-201.jet"))?;
        assert_eq!(file.len(), bytes.len());
        for item in result["ranges"].as_array().unwrap() {
            let lo = item["offset"].as_u64().unwrap() as usize;
            let range = lo..lo + item["bytes"].as_u64().unwrap() as usize;
            assert_eq!(sha(&file[range.clone()]), item["sha256"].as_str().unwrap());
            assert_eq!(file[range.clone()], bytes[range]);
        }
        assert!(footer(&tail, size + 1).is_err());
        tail[32] = 1;
        assert!(footer(&tail, size).is_err());
        Ok(())
    }

    #[test]
    fn noncanonical_or_short_fields_are_errors() {
        for bad in [
            &[][..],
            &[128],
            &[129, 127],
            &[130, 128, 0],
            &[132, 1],
            &[137, 1],
        ] {
            assert!(integer(&mut &bad[..]).is_err());
        }
        for value in [0, 127, 128, 255, 256, 98765432, u64::MAX] {
            let data = ints(&[value]);
            assert_eq!(integer(&mut &data[..]).unwrap(), value);
        }
    }
}
