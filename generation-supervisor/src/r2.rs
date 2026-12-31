//! Canonical R2 operations. A parsed inventory is a snapshot, never authority
//! to create, replace, delete or claim a landing. Effect requests are typed
//! and must pass through a generation-fenced parent publisher.
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::{
    fs::File,
    io::Read,
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::{Path, PathBuf},
};

mod commands;
mod inventory;
mod journal;
mod promotion;
mod status;
pub use commands::*;
pub use inventory::*;
pub use journal::*;
pub use promotion::*;
pub use status::*;

// The supervised uploader contract is compiled as an embedded test module in
// this crate.  Keep the tiny remote identity mirror here so that the contract
// regression exercises the same staged-object checks without importing the
// uploader's private CLI types into production code.
#[cfg(test)]
#[derive(Debug)]
struct RemoteArchive {
    length: u64,
    etag: String,
    metadata_sha256: Option<String>,
    composite_sha256: Option<String>,
    // The embedded contract test never inspects the concrete SDK enum.
    // Keeping this as a unit preserves the fixture shape without pulling the
    // uploader's private AWS type into generation-supervisor.
    checksum_type: Option<()>,
    multipart_part_size: Option<u64>,
}

#[cfg(test)]
#[derive(Debug)]
struct StagedArchivePin {
    etag: String,
    length: u64,
}

#[cfg(test)]
impl StagedArchivePin {
    fn new(etag: &str, length: u64) -> Result<Self> {
        let etag = etag.trim_matches('"').to_owned();
        let valid = match etag.split_once('-') {
            Some((digest, parts)) => {
                digest.len() == 32
                    && digest
                        .bytes()
                        .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
                    && parts
                        .parse::<u64>()
                        .is_ok_and(|n| n > 0 && n.to_string() == parts)
            }
            None => {
                etag.len() == 32
                    && etag
                        .bytes()
                        .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
            }
        };
        ensure!(
            valid && length > 0,
            "invalid staged archive ETag or byte length"
        );
        Ok(Self { etag, length })
    }

    fn authenticate(&self, archive: Option<&RemoteArchive>, sidecar_present: bool) -> Result<()> {
        let archive = archive.context("staged archive is missing")?;
        ensure!(
            archive.etag == self.etag && archive.length == self.length,
            "authenticated staged archive ETag or byte length changed"
        );
        ensure!(!sidecar_present, "staged sidecar already exists");
        Ok(())
    }
}

pub const BUCKET: &str = "solana-archive-with-accounts-data";
pub const PUBLIC_ORIGIN: &str = "https://pub-e7795f13d2d04a5f829e49e8f3ef3011.r2.dev/";
pub const FIRST: u64 = 201;
pub const LAST: u64 = 300;
const SLOTS: u64 = 432_000;

fn campaign(epoch: u64) -> Result<()> {
    ensure!(
        (1..=1_000_000).contains(&epoch),
        "epoch outside supported range"
    );
    Ok(())
}

pub fn archive_key(epoch: u64) -> Result<String> {
    campaign(epoch)?;
    Ok(format!("epoch-{epoch}.jet"))
}
pub fn checksum_key(epoch: u64) -> Result<String> {
    Ok(format!("{}.sha256", archive_key(epoch)?))
}
pub fn status_key(epoch: u64) -> Result<String> {
    campaign(epoch)?;
    Ok(format!("epoch-{epoch}.epoch-status.json"))
}

fn lower_hex(value: &str, length: usize) -> bool {
    value.len() == length
        && value
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

fn etag(tag: &str) -> Result<()> {
    // The CLI emits normalized ETags. Only accept a strong ASCII value
    // that can be quoted exactly once as an HTTP condition.
    ensure!(
        !tag.is_empty()
            && tag.len() <= 256
            && tag
                .bytes()
                .all(|b| b.is_ascii_alphanumeric() || b"-._".contains(&b)),
        "invalid strong ETag"
    );
    Ok(())
}
fn digest(bytes: &[u8]) -> String {
    hex::encode(Sha256::digest(bytes))
}

/// Loaded from the enrolled destination, never inferred from an inventory or
/// a credential's endpoint. The same origin as the qualified reader is used.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Destination {
    pub account: String,
    pub bucket: String,
    pub public_origin: String,
}

impl Destination {
    pub fn validate(&self) -> Result<()> {
        ensure!(
            lower_hex(&self.account, 32)
                && self.bucket == BUCKET
                && self.public_origin == PUBLIC_ORIGIN,
            "unregistered R2 destination"
        );
        Ok(())
    }
    pub fn endpoint(&self) -> Result<String> {
        self.validate()?;
        Ok(format!(
            "https://{}.r2.cloudflarestorage.com/{}",
            self.account, self.bucket
        ))
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Bound {
    pub path: PathBuf,
    pub sha256: String,
}

fn absolute(path: &Path) -> Result<&str> {
    let text = path.to_str().context("path is not UTF-8")?;
    ensure!(
        path.is_absolute()
            && !text.contains(['\n', '\r', '\0'])
            && text[1..].split('/').all(|s| !matches!(s, "" | "." | "..")),
        "expected a canonical absolute path"
    );
    Ok(text)
}

fn open_file(path: &Path) -> Result<File> {
    absolute(path)?;
    ensure!(path.canonicalize()? == path, "noncanonical path");
    let file = File::options()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    let m = file.metadata()?;
    ensure!(
        m.is_file() && m.nlink() == 1,
        "expected single-link regular file"
    );
    Ok(file)
}
fn stamp(m: &std::fs::Metadata) -> (u64, u64, u64, i64, i64, i64, i64) {
    (
        m.dev(),
        m.ino(),
        m.len(),
        m.mtime(),
        m.mtime_nsec(),
        m.ctime(),
        m.ctime_nsec(),
    )
}

impl Bound {
    pub fn validate(&self) -> Result<()> {
        absolute(&self.path)?;
        ensure!(lower_hex(&self.sha256, 64), "invalid SHA-256");
        Ok(())
    }
    /// Check the original reference rather than trusting embedded JSON.
    /// The parent must also pin the trusted root and source qualification.
    pub fn verify(&self) -> Result<()> {
        self.read_checked(false).map(|_| ())
    }
    pub fn read(&self) -> Result<Vec<u8>> {
        self.read_checked(true)
    }
    fn read_checked(&self, capture: bool) -> Result<Vec<u8>> {
        self.validate()?;
        let mut f = open_file(&self.path)?;
        let before = f.metadata()?;
        ensure!(
            before.mode() & 0o022 == 0 && (!capture || before.len() <= 16 * 1024 * 1024),
            "unsafe evidence mode or size"
        );
        let mut data = Vec::new();
        let mut hash = Sha256::new();
        let mut buffer = [0; 65536];
        let mut left = before.len();
        while left > 0 {
            let n = left.min(buffer.len() as u64) as usize;
            f.read_exact(&mut buffer[..n])?;
            hash.update(&buffer[..n]);
            if capture {
                data.extend_from_slice(&buffer[..n]);
            }
            left -= n as u64;
        }
        ensure!(
            hex::encode(hash.finalize()) == self.sha256
                && stamp(&before) == stamp(&f.metadata()?)
                && stamp(&before) == stamp(&open_file(&self.path)?.metadata()?),
            "modified evidence"
        );
        Ok(data)
    }
}

mod live;
pub use live::{LiveR2, Observation};

mod mutation;
mod report;
pub use mutation::StatusOperation;
pub use report::report;
pub(crate) use report::{
    cleanup_landed_status, export_predecessor, import_predecessor, report_inner, report_peer,
    status_cleanup_pending,
};
#[cfg(test)]
pub(crate) use report::{report_with_takeover, tests::managed_replay_status};

#[cfg(test)]
#[allow(dead_code)]
#[path = "../../jetstreamer-r2/src/supervised.rs"]
mod uploader_contract;

#[cfg(test)]
mod tests;
