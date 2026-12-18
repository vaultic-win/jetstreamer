//! Framing shared by both JSHZN versions. The progressive lane checks container
//! integrity and exact byte coverage. Slot decoding and PoH stay in the verifier.
use super::*;
use std::io::ErrorKind;
use xxhash_rust::xxh64::xxh64;

pub(super) const MAX_HEADER: u64 = (1 << 20) + 17;
pub(super) const MAX_BUCKET: u64 = 772 << 20;
pub(super) const MAX_TRAILER: u64 = (64 << 20) + 48;

fn take<'a>(src: &mut &'a [u8], n: usize) -> Result<&'a [u8]> {
    let (value, rest) = src
        .split_at_checked(n)
        .ok_or_else(|| std::io::Error::from(ErrorKind::UnexpectedEof))?;
    *src = rest;
    Ok(value)
}

// Lencode fields are *not* LEB128, even in V2 (only dedupe IDs changed).
fn integer(src: &mut &[u8]) -> Result<u64> {
    let first = take(src, 1)?[0];
    if first < 128 {
        return Ok(first.into());
    }
    let n = usize::from(first - 128);
    ensure!((1..=8).contains(&n), "invalid integer length");
    let bytes = take(src, n)?;
    ensure!(
        bytes[n - 1] != 0 && (n > 1 || bytes[0] >= 128),
        "noncanonical integer"
    );
    let mut le = [0; 8];
    le[..n].copy_from_slice(bytes);
    Ok(u64::from_le_bytes(le))
}

fn partial<T>(parsed: Result<T>) -> Result<Option<T>> {
    match parsed {
        Err(e)
            if e.downcast_ref::<std::io::Error>()
                .is_some_and(|e| e.kind() == ErrorKind::UnexpectedEof) =>
        {
            Ok(None)
        }
        other => other.map(Some),
    }
}

fn header_size(mut bytes: &[u8]) -> Result<u64> {
    let len = bytes.len();
    ensure!(take(&mut bytes, 8)? == b"JSHZN1\0\0", "invalid JET magic");
    let size = integer(&mut bytes)?;
    ensure!((1..=1 << 20).contains(&size), "invalid header size");
    Ok((len - bytes.len()) as u64 + size)
}

pub(super) fn header(file: &File, size: u64, epoch: u64) -> Result<Option<(Vec<u8>, u64, u64)>> {
    let mut prefix = [0; 17];
    let n = size.min(17) as usize;
    file.read_exact_at(&mut prefix[..n], 0)?;
    let Some(len) = partial(header_size(&prefix[..n]))?.filter(|len| *len <= size) else {
        return Ok(None);
    };
    let mut raw = vec![0; len as usize];
    file.read_exact_at(&mut raw, 0)?;
    let mut fields = &raw[8..];
    integer(&mut fields)?;
    let version = integer(&mut fields)?;
    let width = integer(&mut fields)?;
    ensure!(
        (1..=65535).contains(&width)
            && integer(&mut fields)? == epoch
            && integer(&mut fields)? == epoch * SLOTS
            && integer(&mut fields)? == SLOTS,
        "wrong epoch or slot range"
    );
    integer(&mut fields)?; // the prime table is authenticated by the independent reader
    ensure!(
        matches!((version, integer(&mut fields)?), (1, 0) | (2, 1)),
        "unsupported archive version or flags"
    );
    integer(&mut fields)?; // created_unix_ms
    for _ in 0..2 {
        // writer_version and reserved are flagged blobs
        let flagged = integer(&mut fields)?;
        take(&mut fields, (flagged >> 1) as usize)?;
    }
    ensure!(fields.is_empty(), "excess bytes in JET header");
    Ok(Some((raw, version, width)))
}

pub(super) struct Bucket {
    pub len: u64,
    pub header: usize,
    pub checksum: u64,
}

pub(super) fn bucket(
    file: &File,
    position: u64,
    size: u64,
    first: u64,
    count: u64,
    version: u64,
) -> Result<Option<Bucket>> {
    let mut buf = [0; 6 * 9 + 32];
    let available = size - position;
    let n = available.min(buf.len() as u64) as usize;
    file.read_exact_at(&mut buf[..n], position)?;
    let mut f = &buf[..n];
    let result = partial((|| {
        ensure!(
            integer(&mut f)? == first && integer(&mut f)? == count,
            "bucket gap or invalid width at {first}"
        );
        let codec = integer(&mut f)?;
        let raw = integer(&mut f)?;
        let stored = integer(&mut f)?;
        let checksum = integer(&mut f)?;
        take(&mut f, 32)?; // fixed PoH anchor
        let header = n - f.len();
        ensure!(
            codec <= version
                && (1..=768 << 20).contains(&raw)
                && (1..=MAX_BUCKET - header as u64).contains(&stored)
                && (codec != 0 || stored == raw),
            "invalid bucket framing at {first}"
        );
        Ok(Bucket {
            len: header as u64 + stored,
            header,
            checksum,
        })
    })())?;
    Ok(result.filter(|b| b.len <= available))
}

// Only the final *.jet is closed. Require every index row to name exactly
// the observed byte span; accepting a valid footer checksum alone is unsafe.
pub(super) fn trailer(raw: &[u8], manifest: &Manifest, buckets: &[Chunk]) -> Result<()> {
    ensure!(
        (49..=MAX_TRAILER).contains(&(raw.len() as u64)),
        "invalid trailer length"
    );
    let (index, footer) = raw.split_at(raw.len() - 48);
    let field = |i| u64::from_le_bytes(footer[i..i + 8].try_into().unwrap());
    ensure!(
        field(0) == manifest.bytes
            && field(8) == index.len() as u64
            && field(16) == buckets.len() as u64
            && field(24) == xxh64(index, 0)
            && field(32) == 0
            && &footer[40..] == b"\0\0NZHSJ1",
        "invalid JET footer or index checksum"
    );
    let mut f = index;
    ensure!(
        integer(&mut f)? == buckets.len() as u64,
        "wrong bucket count"
    );
    let mut offset = manifest.header.len;
    for (i, chunk) in buckets.iter().enumerate() {
        ensure!(
            integer(&mut f)? == manifest.epoch * SLOTS + i as u64 * manifest.bucket_slots
                && integer(&mut f)? == offset
                && integer(&mut f)? == chunk.len,
            "wrong bucket index entry {i}"
        );
        offset += chunk.len;
    }
    ensure!(
        f.is_empty() && offset == manifest.bytes,
        "index does not cover archive"
    );
    Ok(())
}
