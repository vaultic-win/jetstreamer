//! Indexed, multi-volume archive for scratch. The encrypted manifest provides
//! all paths, modes, lengths, and block hashes. Volumes are concatenations of
//! whole content blocks in manifest order, with no per-file padding or headers.
//! This also lets an older upload contribute its immutable initial volumes.
use super::*;
use std::os::unix::fs::FileExt;

pub(super) const VOLUME: usize = 256 * 1024 * 1024;
pub(super) const BATCH: usize = 4;
pub(super) const fn index_fits(bytes: usize) -> bool {
    bytes <= VOLUME
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize)]
#[serde(rename_all = "snake_case", deny_unknown_fields)]
pub(super) enum Layout {
    IndexedV2 { single_block_prefix: usize },
}

impl Layout {
    pub(super) fn new(single_block_prefix: usize) -> Self {
        Self::IndexedV2 {
            single_block_prefix,
        }
    }
}

#[derive(Serialize, Debug)]
pub(super) struct Block {
    pub file: usize,
    pub offset: u64,
    pub length: usize,
    pub digest: String,
}

// Bind ordered block boundaries as well as content, without a second full
// local read just to assign immutable keys. Single blocks retain their keys.
fn digest(blocks: &[Block]) -> Result<String> {
    if let [block] = blocks {
        Ok(block.digest.clone())
    } else {
        Ok(sha(&serde_json::to_vec(&("scratch-indexed-v2", blocks))?))
    }
}

#[cfg(test)]
pub(super) fn volumes(
    scope: &ScratchScope,
    set: Uuid,
    source: &Manifest,
    layout: Option<Layout>,
) -> Result<Vec<Object>> {
    volumes_in_space(scope, set, source, layout, ObjectSpace::Legacy)
}

pub(super) fn volumes_in_space(
    scope: &ScratchScope,
    set: Uuid,
    source: &Manifest,
    layout: Option<Layout>,
    space: ObjectSpace,
) -> Result<Vec<Object>> {
    let mut out = Vec::new();
    let mut blocks = Vec::new();
    let mut length = 0;
    let mut singles = match layout {
        Some(Layout::IndexedV2 {
            single_block_prefix,
        }) => single_block_prefix,
        None => usize::MAX,
    };
    let mut emit = |blocks: Vec<Block>, length| -> Result<()> {
        out.push(Object {
            scope: scope.clone(),
            space,
            set,
            ordinal: out.len(),
            digest: digest(&blocks)?,
            length,
            manifest: false,
            blocks,
        });
        Ok(())
    };
    for (file, entry) in source.0.iter().enumerate() {
        ensure!(
            (!entry.directory || entry.size == 0)
                && entry.size.div_ceil(local::PART as u64) == entry.parts.len() as u64,
            "invalid scratch block count"
        );
        for (i, hash) in entry.parts.iter().enumerate() {
            check_hash(hash)?;
            let offset = i as u64 * local::PART as u64;
            let n = (entry.size - offset).min(local::PART as u64) as usize;
            if length + n > VOLUME {
                emit(std::mem::take(&mut blocks), length)?;
                length = 0;
            }
            blocks.push(Block {
                file,
                offset,
                length: n,
                digest: hash.clone(),
            });
            length += n;
            if singles > 0 {
                emit(std::mem::take(&mut blocks), length)?;
                length = 0;
                singles -= 1;
            }
        }
    }
    ensure!(layout.is_none() || singles == 0, "invalid archive prefix");
    if length != 0 {
        emit(blocks, length)?;
    }
    Ok(out)
}

pub(super) fn read(dir: &File, source: &Manifest, volume: &Object) -> Result<Vec<u8>> {
    let mut body = vec![0; volume.length];
    let mut cursor = 0;
    for block in &volume.blocks {
        let entry = &source.0[block.file];
        let file = local::read_file(dir, &entry.path)?;
        ensure!(
            local::identity(&file)? == *entry.identity(),
            "archive input replaced"
        );
        let end = cursor + block.length;
        file.read_exact_at(&mut body[cursor..end], block.offset)?;
        cursor = end;
    }
    volume.verify(&body)?;
    Ok(body)
}

pub(super) fn verify(blocks: &[Block], mut data: &[u8], expected: &str) -> Result<()> {
    ensure!(digest(blocks)? == expected, "scratch archive index changed");
    for block in blocks {
        let (bytes, rest) = data
            .split_at_checked(block.length)
            .context("short scratch archive")?;
        ensure!(sha(bytes) == block.digest, "scratch body changed");
        data = rest;
    }
    ensure!(data.is_empty(), "trailing scratch archive data");
    Ok(())
}
