//! Independent read-only verification for live-rooted and Old Faithful JETs.
//!
//! compare_tip EPOCH LIVE.jet LIVE_SHA256 BACKFILL.jet BACKFILL_SHA256
//!             PARENT_SLOT PARENT_BLOCKHASH TERMINAL_SLOT TERMINAL_BLOCKHASH
//!
//! Exit 0 for identical normalized semantics and 2 for a proven difference
//! between two valid inputs. Exit 1 invalidates the observation. Never write a
//! delivery receipt or alter either archive here.
//!
//! Each archive must contain a dense, globally contiguous range of account
//! write versions, strictly increasing for each account. Parallel replay may
//! assign independent writes in another order within a slot. Compare writes
//! by their original notification ordinal across epoch, pre-transaction,
//! transaction and post-transaction sections. All other fields are preserved.
mod events;
#[path = "../../../jetstreamer-horizon/examples/verify_archive/poh.rs"]
mod poh;
#[cfg(test)]
mod tests;

use jetstreamer_horizon::archive::{
    ArchiveFormatError, ArchiveProvenance, ArchiveReader, BootstrapStateKind, RuntimeAdmission,
    TransactionMetadataPolicy,
};
use serde::Serialize;
use sha2::{Digest, Sha256};
use solana_hash::Hash;
use std::{
    fs::{File, Metadata},
    io::{self, Read, Seek, SeekFrom},
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::Path,
    process::ExitCode,
};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
type Chain = (u64, Hash);
const SLOTS: u64 = 432_000;
const MAINNET: &str = "5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d";

#[derive(Clone, Copy)]
struct Epoch {
    number: u64,
    slots: u64,
    parent: Chain,
    terminal: Chain,
}
impl Epoch {
    fn start(&self) -> u64 {
        self.number * SLOTS
    }

    fn valid_anchors(&self) -> bool {
        (1_000..=1_000_000).contains(&self.number)
            && self.parent.0 < self.start()
            && (self.start()..self.start() + self.slots).contains(&self.terminal.0)
            && self.parent.1 != Hash::default()
            && self.terminal.1 != Hash::default()
    }
}

#[derive(Serialize)]
struct Summary {
    provenance_sha256: String,
    normalized_sha256: String,
    blocks: u64,
    transactions: u64,
    account_updates: u64,
    first_write_version: u64,
    next_write_version: u64,
}

fn hex(digest: &[u8]) -> String {
    use std::fmt::Write;
    digest.iter().fold(String::new(), |mut out, b| {
        write!(out, "{b:02x}").unwrap();
        out
    })
}

// ArchiveReader loads the footer first, then reads each stored bucket once.
// Hash only contiguous reads; append the small index and footer at the end.
// This avoids a second full disk pass on a multi-hundred-GB archive.
struct Measure {
    file: File,
    position: u64,
    through: u64,
    hash: Sha256,
}
impl Read for Measure {
    fn read(&mut self, dst: &mut [u8]) -> io::Result<usize> {
        let n = self.file.read(dst)?;
        if self.position == self.through {
            self.hash.update(&dst[..n]);
            self.through += n as u64;
        }
        self.position += n as u64;
        Ok(n)
    }
}
impl Seek for Measure {
    fn seek(&mut self, to: SeekFrom) -> io::Result<u64> {
        self.position = self.file.seek(to)?;
        Ok(self.position)
    }
}

fn stamp(m: &Metadata) -> (u64, u64, u64, i64, i64, i64, i64) {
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

fn open(path: &Path) -> Result<File> {
    if !path.is_absolute() || path.canonicalize()? != path {
        return Err("noncanonical input".into());
    }
    let f = File::options()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    let m = f.metadata()?;
    if !m.is_file() || m.nlink() != 1 || m.mode() & 0o022 != 0 || !(1..=5 << 40).contains(&m.len())
    {
        return Err("unsafe archive".into());
    }
    Ok(f)
}

fn inspect(
    epoch: Epoch,
    path: &Path,
    expected: &str,
    live: bool,
) -> Result<(Summary, Vec<[u8; 32]>)> {
    let file = open(path)?;
    let original = stamp(&file.metadata()?);
    let mut measured = Measure {
        file,
        position: 0,
        through: 0,
        hash: Sha256::new(),
    };
    let mut visitor = events::Visitor::new(epoch);
    let provenance_sha256;
    {
        let mut reader = ArchiveReader::open(&mut measured)?;
        reader.verify_chain = true;
        let h = reader.header();
        let Some(ArchiveProvenance::V1(p)) = reader.provenance()? else {
            return Err("expected independent in-process producer provenance".into());
        };
        let route = if live {
            "rooted-blockstore-v1"
        } else {
            "old-faithful-to-horizon-v2"
        };
        let version = p
            .generation_profile
            .strip_prefix("jetstreamer-node/")
            .and_then(|s| s.strip_suffix(&format!("/{route}@{}", p.runtime_revision)));
        if h.epoch != epoch.number
            || h.slot_count != epoch.slots
            || h.slot_start != epoch.start()
            || version.is_none_or(|v| v.is_empty() || v.contains('/'))
            || p.runtime_profile != "agave-v3"
            || p.runtime_admission != RuntimeAdmission::Verified
            || p.genesis_hash.to_string() != MAINNET
            || p.transaction_metadata != TransactionMetadataPolicy::observed()
            || p.bootstrap_state_hash == Hash::default()
            || p.bootstrap_slot >= epoch.start()
            || !(p.bootstrap_state_kind == BootstrapStateKind::SnapshotArchive
                || (live && p.bootstrap_state_kind == BootstrapStateKind::CarriedBank))
        {
            return Err("unexpected epoch, runtime, bootstrap, or producer profile".into());
        }
        provenance_sha256 = hex(&Sha256::digest(&h.meta.reserved));
        let width = u64::from(h.bucket_slots);
        if reader.bucket_count() as u64 != epoch.slots.div_ceil(width) {
            return Err("missing bucket".into());
        }
        for index in 0..reader.bucket_count() {
            let first = epoch.start() + index as u64 * width;
            let count = width.min(epoch.start() + epoch.slots - first);
            let seen = reader.read_bucket_with_header(index, &mut visitor, |h, v| {
                if h.first_slot != first
                    || v.slot != first
                    || u64::from(h.slot_count) != count
                    || h.poh_start_hash != v.parent.1
                {
                    return Err(ArchiveFormatError::InvalidContainerLayout(
                        "wrong bucket interval or PoH anchor",
                    ));
                }
                Ok(())
            })?;
            visitor.check()?;
            if seen != count {
                return Err("short bucket".into());
            }
        }
    }
    if measured.through > original.2 || original.2 - measured.through > (64 << 20) + 48 {
        return Err("noncontiguous archive reads".into());
    }
    measured.seek(SeekFrom::Start(measured.through))?;
    let remaining = original.2 - measured.through;
    io::copy(&mut (&mut measured).take(remaining), &mut io::sink())?;
    if measured.through != original.2
        || hex(&measured.hash.finalize()) != expected
        || stamp(&measured.file.metadata()?) != original
        || stamp(&open(path)?.metadata()?) != original
    {
        return Err("file digest or identity changed".into());
    }
    visitor.finish(provenance_sha256)
}

fn compare(
    epoch: Epoch,
    live_path: &Path,
    live_sha: &str,
    car_path: &Path,
    car_sha: &str,
) -> Result<serde_json::Value> {
    let left = stamp(&open(live_path)?.metadata()?);
    let right = stamp(&open(car_path)?.metadata()?);
    if (left.0, left.1) == (right.0, right.1) || live_sha == car_sha {
        return Err("independent sources required".into());
    }
    let (live, a) = inspect(epoch, live_path, live_sha, true)?;
    let (backfill, b) = inspect(epoch, car_path, car_sha, false)?;
    if stamp(&open(live_path)?.metadata()?) != left || stamp(&open(car_path)?.metadata()?) != right
    {
        return Err("input changed while comparing".into());
    }
    let mismatch = a.iter().zip(&b).position(|(x, y)| x != y).map(|i| {
        serde_json::json!({
            "slot":epoch.start()+i as u64,"live":hex(&a[i]),"backfill":hex(&b[i])
        })
    });
    Ok(serde_json::json!({
        "schema":"jetstreamer-tip-comparison-v1","epoch":epoch.number,
        "live_sha256":live_sha,"car_sha256":car_sha,
        "matches":mismatch.is_none(),"mismatch":mismatch,"live":live,"backfill":backfill,
    }))
}

fn run() -> Result<ExitCode> {
    let args = std::env::args().skip(1).collect::<Vec<_>>();
    let [n, live, sha, car, car_sha, p, ph, t, th] = args.as_slice() else {
        return Err("expected EPOCH LIVE LIVE_SHA CAR CAR_SHA PARENT_SLOT PARENT_HASH TERMINAL_SLOT TERMINAL_HASH".into());
    };
    let epoch = Epoch {
        number: n.parse()?,
        slots: SLOTS,
        parent: (p.parse()?, ph.parse()?),
        terminal: (t.parse()?, th.parse()?),
    };
    if !epoch.valid_anchors()
        || [sha, car_sha].iter().any(|v| {
            v.len() != 64
                || !v
                    .bytes()
                    .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
        })
    {
        return Err("invalid epoch, hash or anchor".into());
    }
    let result = compare(epoch, Path::new(live), sha, Path::new(car), car_sha)?;
    println!("{result}");
    Ok(if result["matches"] == true {
        ExitCode::SUCCESS
    } else {
        ExitCode::from(2)
    })
}

fn main() -> ExitCode {
    run().unwrap_or_else(|error| {
        eprintln!("tip comparison: {error}");
        ExitCode::FAILURE
    })
}
