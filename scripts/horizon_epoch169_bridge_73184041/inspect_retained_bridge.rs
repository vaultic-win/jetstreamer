//! Inventory only the physical headers of epoch 169's exact failed bridge.
use jetstreamer_horizon::archive::{BucketHeader, FORMAT_VERSION_V2, MAGIC_END, parse_file_header};
use lencode::prelude::Decode;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    fs::{Metadata, OpenOptions},
    io::{Read, Seek, SeekFrom},
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::Path,
};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const SOURCE: &str = "/home/sol/.jetstreamer-private/epoch169-bridge-73184041-20261202-v1/v158/epoch-169-through-73238440.jet";
const INVOCATION: &str = "bb63ea1b5d9646679d5badc881c080ee";
const BYTES: u64 = 14_834_148_507;
const FIRST: u64 = 73_184_042;
const TARGET: u64 = 73_238_440;
const LEFT_POH: &str = "3jgK2ovFPPDYgH6x4QhfnF4SKNPqSqm5n5xTpSACWTYz";
const BUCKET_HEADER_CAP: u64 = 128;

fn stamp(meta: Metadata) -> Result<Value> {
    let identity = (
        meta.dev(),
        meta.ino(),
        meta.len(),
        meta.nlink(),
        meta.uid(),
        meta.gid(),
        meta.mode() & 0o777,
        meta.mtime(),
        meta.mtime_nsec(),
        meta.ctime(),
        meta.ctime_nsec(),
    );
    if !meta.is_file()
        || identity
            != (
                64512, 119490871, BYTES, 1, 1001, 1003, 0o600, 1796266129, 727643870, 1796266129,
                727643870,
            )
    {
        return Err("different retained bridge inode, extent or custody".into());
    }
    Ok(
        json!({"device":meta.dev(), "inode":meta.ino(), "bytes":meta.len(),
              "mtime_ns":meta.mtime() * 1_000_000_000 + meta.mtime_nsec(),
              "ctime_ns":meta.ctime() * 1_000_000_000 + meta.ctime_nsec()}),
    )
}

fn walk(
    reader: &mut (impl Read + Seek),
    epoch: u64,
    first: u64,
    declared: u64,
    anchor: Option<&str>,
) -> Result<Value> {
    let size = reader.seek(SeekFrom::End(0))?;
    let mut tail = [0; 8];
    reader.seek(SeekFrom::End(-8))?;
    reader.read_exact(&mut tail)?;
    if tail == MAGIC_END {
        return Err("retained input has closing footer magic".into());
    }
    reader.seek(SeekFrom::Start(0))?;
    let mut prefix = Vec::new();
    reader.take(4096).read_to_end(&mut prefix)?;
    let (header, header_end) = parse_file_header(&prefix)?;
    let width = u64::from(header.bucket_slots);
    if header.format_version != FORMAT_VERSION_V2
        || header.epoch != epoch
        || header.slot_start != first
        || header.slot_count != declared
        || width == 0
    {
        return Err("different V2 retained archive declaration".into());
    }
    let mut headers = Sha256::new();
    headers.update(&prefix[..header_end]);
    let mut offset = header_end as u64;
    let mut covered = 0;
    let mut buckets = 0;
    let mut last = Value::Null;
    let mut suffix = Value::Null;
    while offset < size && covered < declared {
        reader.seek(SeekFrom::Start(offset))?;
        let mut raw = Vec::new();
        reader.take(BUCKET_HEADER_CAP).read_to_end(&mut raw)?;
        let mut cursor = lencode::io::Cursor::new(&raw);
        let bucket = match BucketHeader::decode_ext(&mut cursor, None) {
            Ok(value) => value,
            Err(_) if size - offset < BUCKET_HEADER_CAP => {
                suffix = json!({"offset":offset,"bytes":size-offset,"reason":"unparseable-short-header"});
                break;
            }
            Err(_) => return Err(format!("invalid bucket header at byte {offset}").into()),
        };
        let slot = first.checked_add(covered).ok_or("slot overflow")?;
        let count = width.min(declared - covered);
        if bucket.first_slot != slot
            || u64::from(bucket.slot_count) != count
            || bucket.stored_len == 0
            || bucket.stored_len > 512 << 20
            || bucket.uncompressed_len == 0
            || bucket.uncompressed_len > 512 << 20
            || (buckets == 0
                && anchor.is_some_and(|hash| bucket.poh_start_hash.to_string() != hash))
        {
            return Err(
                format!("different bucket declaration at byte {offset}, slot {slot}").into(),
            );
        }
        let payload = offset
            .checked_add(cursor.position() as u64)
            .ok_or("header extent overflow")?;
        let end = payload
            .checked_add(bucket.stored_len)
            .ok_or("payload extent overflow")?;
        if end > size {
            suffix = json!({"offset":offset,"bytes":size-offset,"reason":"short-payload","expected_end":end,
                            "first_slot":slot});
            break;
        }
        headers.update(&raw[..cursor.position()]);
        last = json!({"byte_offset":offset,"end_exclusive":end,"first_slot":slot,
                      "last_slot":slot+count-1,"stored_bytes":bucket.stored_len,
                      "stored_xxh64":bucket.xxh64,"poh_start_hash":bucket.poh_start_hash.to_string()});
        offset = end;
        covered += count;
        buckets += 1;
    }
    if buckets == 0 || (covered == declared && offset != size) {
        return Err("no complete buckets or unexpected bytes after declared coverage".into());
    }
    Ok(
        json!({"epoch":epoch,"declared_first_slot":first,"declared_slots":declared,
              "bucket_width":width,"complete_physical_buckets":buckets,"positions_present":covered,
              "last_position_present":first+covered-1,"complete_prefix_bytes":offset,
              "physical_tail":suffix,"last_bucket":last,"headers_sha256":format!("{:x}",headers.finalize()),
              "payload_checksums_verified":false,"poh_verified":false,"publication_authorized":false}),
    )
}

fn main() -> Result<()> {
    if std::env::args_os().len() != 1 {
        return Err("the exact retained bridge inventory takes no arguments".into());
    }
    let path = Path::new(SOURCE);
    if path.canonicalize()? != path {
        return Err("indirect retained archive".into());
    }
    let mut file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK | libc::O_NOATIME)
        .open(path)?;
    let opening = stamp(file.metadata()?)?;
    if opening != stamp(path.symlink_metadata()?)? {
        return Err("retained path was replaced while opening".into());
    }
    let result = walk(&mut file, 169, FIRST, TARGET - FIRST + 1, Some(LEFT_POH))?;
    if opening != stamp(file.metadata()?)? || opening != stamp(path.symlink_metadata()?)? {
        return Err("retained path changed during header inventory".into());
    }
    println!(
        "{}",
        json!({"schema":"horizon-169-failed-bridge-header-inventory-v1","archive":SOURCE,
                           "producer_invocation":INVOCATION,"stamp":opening,"inventory":result})
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use jetstreamer_horizon::archive::{ArchiveReader, ArchiveWriter, ArchiveWriterConfig};
    use std::io::Cursor;

    #[test]
    fn distinguishes_present_buckets_from_full_or_torn_archives() {
        let config = ArchiveWriterConfig {
            bucket_slots: 2,
            ..ArchiveWriterConfig::default()
        };
        let mut writer = ArchiveWriter::new(Vec::new(), 1, 10, 5, config).unwrap();
        for slot in 10..15 {
            writer.write_skipped_slot(slot).unwrap();
        }
        let raw = writer.finish().unwrap().0;
        let reader = ArchiveReader::open(Cursor::new(&raw)).unwrap();
        let second = reader.bucket_index()[1].offset as usize;
        let third = reader.bucket_index()[2].offset as usize;
        let end = third + reader.bucket_index()[2].len as usize;
        let prefix = walk(&mut Cursor::new(&raw[..second]), 1, 10, 5, None).unwrap();
        assert_eq!(prefix["last_position_present"], 11);
        assert_eq!(prefix["complete_prefix_bytes"], second);
        assert_eq!(prefix["payload_checksums_verified"], false);
        let torn = walk(&mut Cursor::new(&raw[..third - 1]), 1, 10, 5, None).unwrap();
        assert_eq!(torn["complete_prefix_bytes"], second);
        assert_eq!(torn["physical_tail"]["reason"], "short-payload");
        let full_body = walk(&mut Cursor::new(&raw[..end]), 1, 10, 5, None).unwrap();
        assert_eq!(full_body["positions_present"], 5);
        assert!(walk(&mut Cursor::new(&raw), 1, 10, 5, None).is_err());
    }
}
