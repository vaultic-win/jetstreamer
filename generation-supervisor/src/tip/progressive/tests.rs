use super::*;
use std::{
    fs,
    io::{Read, Write},
    os::unix::fs::{PermissionsExt, symlink},
};
use xxhash_rust::xxh64::xxh64;

const EPOCH: u64 = 1001;
const START: u64 = EPOCH * SLOTS;
const END: u64 = START + SLOTS - 1;
const WIDTH: u64 = 54_000;

fn int(dst: &mut Vec<u8>, n: u64) {
    if n < 128 {
        dst.push(n as u8);
    } else {
        let count = (64 - n.leading_zeros()).div_ceil(8) as usize;
        dst.push(128 + count as u8);
        dst.extend(&n.to_le_bytes()[..count]);
    }
}

fn ints(values: &[u64]) -> Vec<u8> {
    let mut result = Vec::new();
    for v in values {
        int(&mut result, *v);
    }
    result
}

fn header(width: u64) -> Vec<u8> {
    let raw = ints(&[2, width, EPOCH, START, SLOTS, 851, 1, 123, 0, 0]);
    let mut head = b"JSHZN1\0\0".to_vec();
    int(&mut head, raw.len() as u64);
    head.extend(raw);
    head
}

fn bucket(first: u64, count: u64) -> Vec<u8> {
    let mut data = Vec::new();
    for slot in first..first + count {
        int(&mut data, slot);
        data.push(0); // skipped
    }
    let bytes = data.len() as u64;
    let mut frame = ints(&[first, count, 0, bytes, bytes, xxh64(&data, 0)]);
    frame.extend([0; 32]);
    frame.extend(data);
    frame
}

pub(crate) fn fixture() -> (Vec<u8>, Vec<usize>) {
    let mut file = header(WIDTH);
    let mut boundaries = vec![file.len()];
    let mut index = ints(&[SLOTS.div_ceil(WIDTH)]);
    for slot in (START..=END).step_by(WIDTH as usize) {
        let chunk = bucket(slot, WIDTH.min(END - slot + 1));
        index.extend(ints(&[slot, file.len() as u64, chunk.len() as u64]));
        file.extend(chunk);
        boundaries.push(file.len());
    }
    let pos = file.len() as u64;
    file.extend(&index);
    for n in [
        pos,
        index.len() as u64,
        SLOTS.div_ceil(WIDTH),
        xxh64(&index, 0),
        0,
    ] {
        file.extend(n.to_le_bytes());
    }
    file.extend(b"\0\0NZHSJ1");
    (file, boundaries)
}

#[test]
fn horizon_v2_zstd_writer_prefix_is_visible_at_the_eighth_slot() -> Result<()> {
    // First frame of ArchiveWriter::new(Vec::new(), 1001, 1001 * 432000,
    // 432000, ..) with bucket_slots=8 and eight write_skipped_slot calls.
    // Keep an independent fixture from the real writer alongside the
    // synthetic framing below so an encoding change breaks this test.
    let raw = hex::decode(concat!(
        "4a53485a4e31000026020882e903848063c6198380970688fb12cb7541d34467",
        "01868288218aa2010a302e392e3000848063c61908013027882f9ea121e46f26fe",
        "0000000000000000000000000000000000000000000000000000000000000000",
        "28b52ffd2030f5000090848063c61900848182838485868763c619000624b0d30102728c7423b9"
    ))?;
    let dir = tempfile::tempdir()?;
    let spool = dir.path().join("spool");
    let partial = dir.path().join("epoch-1001.jet.partial");
    fs::write(&partial, &raw)?;
    assert!(publish(&spool, &partial, EPOCH, START + 6)?.is_none());
    let p = publish(&spool, &partial, EPOCH, START + 7)?.unwrap();
    assert_eq!(
        (p.bytes, p.buckets, p.finalized_through),
        (raw.len() as u64, 1, START + 7)
    );
    assert!(!p.complete && p.archive_sha256.is_none());
    Ok(())
}

#[test]
fn torn_writes_resume_through_final_rename_and_exact_reconstruction() -> Result<()> {
    let temp = tempfile::tempdir()?;
    let root = temp.path().join("spool");
    let live = temp.path().join("epoch-1001.jet.partial");
    let closed = temp.path().join("epoch-1001.jet");
    let (raw, ends) = fixture();
    let mut writer = File::create(&live)?;
    let mut offset = 0;
    for boundary in [1, 9, ends[0] - 1, ends[0], ends[0] + 2, ends[1] - 1] {
        writer.write_all(&raw[offset..boundary])?;
        offset = boundary;
        assert!(publish(&root, &live, EPOCH, END)?.is_none());
    }
    writer.write_all(&raw[offset..ends[2]])?;
    assert!(publish(&root, &live, EPOCH, START + WIDTH - 2)?.is_none());
    let first = publish(&root, &live, EPOCH, START + WIDTH - 1)?.unwrap();
    assert_eq!(first.bytes, ends[1] as u64);
    assert_eq!(first.buckets, 1);
    assert!(!first.complete);
    assert_eq!(
        first,
        publish(&root, &live, EPOCH, START + WIDTH - 1)?.unwrap()
    );
    assert!(publish(&root, &live, EPOCH, START).is_err());
    writer.write_all(&raw[ends[2]..])?;
    drop(writer);
    let all = publish(&root, &live, EPOCH, END)?.unwrap();
    assert!(!all.complete);
    assert_eq!(all.finalized_through, END);
    fs::rename(&live, &closed)?;
    let finished = publish(&root, &closed, EPOCH, END)?.unwrap();
    assert!(finished.complete);
    assert_eq!(finished.archive_sha256, Some(digest(&raw)));
    let store = Store::open(&root, EPOCH)?;
    let (manifest, _) = store.manifest(EPOCH)?.unwrap();
    let mut rebuilt = Vec::new();
    for c in std::iter::once(&manifest.header)
        .chain(&manifest.entries(&store)?)
        .chain(&manifest.index_footer)
    {
        let mut part = Vec::new();
        store.object(c)?.read_to_end(&mut part)?;
        assert_eq!(digest(&part), c.sha256);
        rebuilt.extend(part);
    }
    assert_eq!(rebuilt, raw);
    assert_eq!(fs::read(closed)?, raw);
    assert!(!root.join("epoch-1001.jet").exists());
    assert!(!root.join("epoch-1001.jet.sha256").exists());
    Ok(())
}

#[test]
fn immutable_page_rollover_and_counterfeit_prefix() -> Result<()> {
    let temp = tempfile::tempdir()?;
    let root = temp.path().join("spool");
    let live = temp.path().join("epoch-1001.jet.partial");
    let mut bytes = header(8);
    let hdr = bytes.len();
    for i in 0..258 {
        bytes.extend(bucket(START + 8 * i, 8));
    }
    fs::write(&live, &bytes)?;
    let p = publish(&root, &live, EPOCH, START + 255 * 8 - 1)?.unwrap();
    let old = fs::read(root.join(&p.manifest_key))?;
    let next = publish(&root, &live, EPOCH, END)?.unwrap();
    assert_eq!(next.buckets, 258);
    let now = fs::read(root.join(&p.manifest_key))?;
    let m = Manifest::parse(&now, EPOCH)?;
    assert_eq!(m.pages.len(), 1);
    assert_eq!(m.buckets.len(), 2);
    assert!(now.len() < old.len());
    // A regenerated inode is admissible only with an identical byte prefix.
    let replacement = temp.path().join("regenerated");
    bytes[hdr + 39] ^= 1;
    fs::write(&replacement, &bytes)?;
    fs::rename(replacement, &live)?;
    assert!(publish(&root, &live, EPOCH, END).is_err());
    assert_eq!(fs::read(root.join(&p.manifest_key))?, now);
    let dir = root.join(&p.manifest_key).parent().unwrap().to_owned();
    fs::rename(dir.join(".checkpoint"), dir.join(".next"))?;
    // Crash after manifest install, before checkpoint rename.
    assert!(Store::open(&root, EPOCH)?.manifest(EPOCH)?.is_some());
    let rollback = dir.join("rollback");
    fs::write(&rollback, old)?;
    fs::set_permissions(&rollback, fs::Permissions::from_mode(0o400))?;
    fs::rename(rollback, root.join(&p.manifest_key))?;
    assert!(Store::open(&root, EPOCH)?.manifest(EPOCH).is_err());
    Ok(())
}

#[test]
fn refuses_wrong_bucket_checksum_gap_unsafe_paths_and_live_rewrites() -> Result<()> {
    let temp = tempfile::tempdir()?;
    let root = temp.path().join("spool");
    let live = temp.path().join("epoch-1001.jet.partial");
    let mut raw = header(8);
    raw.extend(bucket(START, 8));
    let offset = raw.len();
    fs::write(&live, &raw)?;
    let p = publish(&root, &live, EPOCH, END)?.unwrap();
    for mut next in [
        bucket(START + 9, 8),
        bucket(START + 8, 7),
        bucket(START + 8, 8),
    ] {
        if next == bucket(START + 8, 8) {
            *next.last_mut().unwrap() ^= 1;
        }
        raw.truncate(offset);
        raw.extend(next);
        fs::write(&live, &raw)?;
        assert!(publish(&root, &live, EPOCH, END).is_err());
        assert_eq!(
            digest(&fs::read(root.join(&p.manifest_key))?),
            p.manifest_sha256
        );
    }
    raw.truncate(offset - 1);
    fs::write(&live, &raw)?;
    assert!(publish(&root, &live, EPOCH, END).is_err());
    fs::remove_file(&live)?;
    let other = temp.path().join("other");
    fs::write(&other, &raw)?;
    symlink(&other, &live)?;
    assert!(publish(&root, &live, EPOCH, END).is_err());
    let fake = temp.path().join("fake");
    symlink(&root, &fake)?;
    assert!(Store::open(&fake, EPOCH).is_err());
    assert!(!root.join("epoch-1001.jet.sha256").exists());
    Ok(())
}

#[test]
fn forged_index_and_footer_cannot_complete() -> Result<()> {
    let (mut raw, ends) = fixture();
    let temp = tempfile::tempdir()?;
    let root = temp.path().join("spool");
    let closed = temp.path().join("epoch-1001.jet");
    let index = *ends.last().unwrap();
    let footer = raw.len() - 48;
    let valid = raw.clone();
    raw[index + 3] ^= 1;
    // Valid index checksum, wrong covered slot.
    let hash = xxh64(&raw[index..footer], 0);
    raw[footer + 24..footer + 32].copy_from_slice(&hash.to_le_bytes());
    fs::write(&closed, &raw)?;
    assert!(publish(&root, &closed, EPOCH, END).is_err());
    fs::write(&closed, &valid[..valid.len() - 1])?;
    assert!(publish(&root, &closed, EPOCH, END).is_err());
    assert!(Store::open(&root, EPOCH)?.manifest(EPOCH)?.is_none());
    fs::write(&closed, &valid)?;
    assert!(publish(&root, &closed, EPOCH, END)?.unwrap().complete);
    Ok(())
}

#[test]
fn spool_space_and_equal_size_corruption_block_completion() -> Result<()> {
    let temp = tempfile::tempdir()?;
    let root = temp.path().join("spool");
    let closed = temp.path().join("epoch-1001.jet");
    let (raw, _) = fixture();
    fs::write(&closed, &raw)?;
    assert!(publish_with_floor(&root, &closed, EPOCH, END, u64::MAX).is_err());
    assert!(Store::open(&root, EPOCH)?.manifest(EPOCH)?.is_none());
    let prefix = publish(&root, &closed, EPOCH, START + 2 * WIDTH - 1)?.unwrap();
    let manifest = root.join(&prefix.manifest_key);
    let before = fs::read(&manifest)?;
    let m = Manifest::parse(&before, EPOCH)?;
    let chunk = manifest.with_file_name(m.buckets[0].name());
    let mut bytes = fs::read(&chunk)?;
    bytes[10] ^= 1;
    fs::remove_file(&chunk)?;
    fs::write(&chunk, bytes)?;
    fs::set_permissions(&chunk, fs::Permissions::from_mode(0o400))?;
    assert!(publish(&root, &closed, EPOCH, END).is_err());
    assert_eq!(fs::read(manifest)?, before);
    Ok(())
}
