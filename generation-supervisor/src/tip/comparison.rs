//! Read-only comparison of independently produced JETs. The reader runs in
//! the separate, co-installed Horizon `compare_tip` executable. Its success
//! never grants write access, promotes a pair, or retires the early copy.
use super::{MAX_EPOCH, SLOTS};
use crate::replay::Bound;
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::os::fd::AsRawFd;
use std::{
    fs::{File, Metadata},
    io::Read,
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    path::{Path, PathBuf},
    process::{Command, Stdio},
};

#[derive(Serialize, Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Difference {
    pub slot: u64,
    pub live: String,
    pub backfill: String,
}

#[derive(Serialize, Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Summary {
    pub provenance_sha256: String,
    pub normalized_sha256: String,
    pub blocks: u64,
    pub transactions: u64,
    pub account_updates: u64,
    pub first_write_version: u64,
    pub next_write_version: u64,
}

#[derive(Serialize, Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Comparison {
    pub schema: String,
    pub epoch: u64,
    pub live_sha256: String,
    pub car_sha256: String,
    pub matches: bool,
    pub live: Summary,
    pub backfill: Summary,
    pub mismatch: Option<Difference>,
}

#[derive(Deserialize)]
struct Receipt {
    schema: String,
    epoch: u64,
    archive_path: PathBuf,
    archive_sha256: String,
    provenance_sha256: String,
    plan_sha256: String,
    first_block_slot: u64,
    successor_slot: Option<u64>,
    archive_dev: u64,
    archive_ino: u64,
    archive_length: u64,
    archive_mtime: (i64, i64),
    first_slot: u64,
    last_slot: u64,
    finalized_slot: u64,
    parent_slot: u64,
    parent_blockhash: String,
    terminal_slot: u64,
    terminal_blockhash: String,
    blocks: u64,
    transactions: u64,
    account_updates: u64,
}

fn sha(s: &str) -> bool {
    s.len() == 64
        && s.bytes().any(|b| b != b'0')
        && s.bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

impl Receipt {
    fn covers(&self, epoch: u64) -> bool {
        if !(1001..=MAX_EPOCH).contains(&epoch) {
            return false;
        }
        let start = epoch * SLOTS;
        let last = start + SLOTS - 1;
        self.schema == "jetstreamer-live-epoch-v1"
            && self.epoch == epoch
            && self.first_slot == start
            && self.last_slot == last
            && self.finalized_slot >= last
            && self.parent_slot < start
            && sha(&self.plan_sha256)
            && sha(&self.provenance_sha256)
            && sha(&self.archive_sha256)
            && (start..=last).contains(&self.terminal_slot)
            && (start..=self.terminal_slot).contains(&self.first_block_slot)
            && (1..=self.terminal_slot - self.first_block_slot + 1).contains(&self.blocks)
            && match self.successor_slot {
                Some(next) => next > last && next <= self.finalized_slot,
                None => self.terminal_slot == last,
            }
    }
}

fn regular(path: &Path) -> Result<(File, Metadata)> {
    ensure!(
        path.is_absolute() && path.canonicalize()? == path,
        "noncanonical comparison path"
    );
    let f = File::options()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    let m = f.metadata()?;
    ensure!(
        m.is_file()
            && m.nlink() == 1
            && m.mode() & 0o7022 == 0
            && [0, unsafe { libc::geteuid() }].contains(&m.uid()),
        "unsafe comparison input"
    );
    Ok((f, m))
}

fn small(path: &Path) -> Result<Vec<u8>> {
    let (f, m) = regular(path)?;
    ensure!((1..=16384).contains(&m.len()), "unexpected receipt size");
    let mut raw = Vec::new();
    f.take(m.len() + 1).read_to_end(&mut raw)?;
    ensure!(raw.len() as u64 == m.len(), "receipt changed");
    Ok(raw)
}

fn sidecar(path: &Path, epoch: u64) -> Result<String> {
    let line = String::from_utf8(small(&path.with_extension("jet.sha256"))?)?;
    let value = line
        .strip_suffix(&format!("  epoch-{epoch}.jet\n"))
        .context("wrong JET checksum name")?;
    ensure!(sha(value), "invalid archive digest");
    Ok(value.to_owned())
}

fn validate(c: &Comparison, receipt: &Receipt, car: &str, status: Option<i32>) -> Result<()> {
    let start = receipt.first_slot;
    ensure!(
        c.schema == "jetstreamer-tip-comparison-v1"
            && c.epoch == receipt.epoch
            && c.live_sha256 == receipt.archive_sha256
            && c.car_sha256 == car
            && c.live_sha256 != c.car_sha256
            && c.live.provenance_sha256 == receipt.provenance_sha256
            && c.live.provenance_sha256 != c.backfill.provenance_sha256
            && c.live.blocks == receipt.blocks
            && c.live.transactions == receipt.transactions
            && c.live.account_updates == receipt.account_updates
            && status == Some(if c.matches { 0 } else { 2 }),
        "independent comparison does not bind both producers"
    );
    for s in [&c.live, &c.backfill] {
        ensure!(
            sha(&s.normalized_sha256)
                && sha(&s.provenance_sha256)
                && (1..=SLOTS).contains(&s.blocks)
                && s.account_updates > 0
                && s.transactions > 0
                && s.first_write_version.checked_add(s.account_updates)
                    == Some(s.next_write_version),
            "invalid comparison summary"
        );
    }
    ensure!(
        if c.matches {
            c.mismatch.is_none()
                && c.live.normalized_sha256 == c.backfill.normalized_sha256
                && (c.live.blocks, c.live.transactions, c.live.account_updates)
                    == (
                        c.backfill.blocks,
                        c.backfill.transactions,
                        c.backfill.account_updates,
                    )
        } else {
            c.live.normalized_sha256 != c.backfill.normalized_sha256
                && c.mismatch.as_ref().is_some_and(|m| {
                    (start..start + SLOTS).contains(&m.slot)
                        && sha(&m.live)
                        && sha(&m.backfill)
                        && m.live != m.backfill
                })
        },
        "inconsistent comparison proof"
    );
    Ok(())
}

/// Compare two closed epoch-N.jet paths and their canonical local SHA sidecars
/// against live-N.json. The caller owns external provenance enrollment and
/// independent admission of the CAR replay. This function never publishes.
pub fn compare(live: &Path, backfill: &Path, epoch: u64) -> Result<Comparison> {
    run(None, live, backfill, epoch)
}

#[derive(Deserialize)]
struct Agave {
    schema: String,
    epoch: u64,
    runtime: String,
    plan_sha256: String,
    epoch_hashes_sha256: String,
    provenance_sha256: String,
    archive_path: PathBuf,
    archive_sha256: String,
    parent_slot: u64,
    parent_blockhash: String,
    first_block_slot: u64,
    terminal_slot: u64,
    terminal_blockhash: String,
    archive: Stamp,
    checksum: Stamp,
}

type Stamp = crate::replay::Identity;

fn stamp(m: &Metadata) -> Stamp {
    m.into()
}

/// Rebind the retained reader result on restart, including when the archive
/// pair has already been removed. Neither receipt is a cleanup candidate.
pub(crate) fn corroborated(
    c: &Comparison,
    live: &crate::replay::Archive,
    car: &crate::replay::Archive,
    plan: &str,
) -> Result<Stamp> {
    let proof = |a: &crate::replay::Archive| -> Result<Vec<u8>> {
        let bytes = small(&a.receipt.path)?;
        ensure!(
            a.transaction_id == a.receipt.sha256
                && crate::state::sha(&bytes) == a.receipt.sha256
                && regular(&a.receipt.path)?.1.mode() & 0o222 == 0,
            "unbound producer receipt"
        );
        Ok(bytes)
    };
    let a: Receipt = serde_json::from_slice(&proof(live)?)?;
    let b: Agave = serde_json::from_slice(&proof(car)?)?;
    ensure!(
        c.matches
            && a.covers(live.epoch)
            && a.plan_sha256 == plan
            && a.archive_path == live.path
            && a.archive_sha256 == live.sha256
            && a.archive_dev == live.identity.device
            && a.archive_ino == live.identity.inode
            && a.archive_mtime
                == (
                    live.identity.modified_seconds,
                    live.identity.modified_nanoseconds
                )
            && a.archive_length == live.bytes
            && a.terminal_slot == live.terminal_slot
            && a.terminal_blockhash == live.terminal_blockhash
            && b.schema == "jetstreamer-agave-singleton-receipt-v1"
            && b.runtime == "agave-v3"
            && b.epoch == a.epoch
            && b.epoch == car.epoch
            && b.archive == car.identity
            && b.archive_path == car.path
            && sha(&b.archive_sha256)
            && b.archive_sha256 == car.sha256
            && b.plan_sha256 != plan
            && sha(&b.plan_sha256)
            && sha(&b.epoch_hashes_sha256)
            && b.provenance_sha256 == c.backfill.provenance_sha256
            && b.parent_slot == a.parent_slot
            && b.parent_blockhash == a.parent_blockhash
            && b.first_block_slot == a.first_block_slot
            && b.terminal_slot == a.terminal_slot
            && b.terminal_blockhash == a.terminal_blockhash
            && b.terminal_slot == car.terminal_slot
            && b.terminal_blockhash == car.terminal_blockhash,
        "retained comparison differs from original receipts"
    );
    validate(c, &a, &car.sha256, Some(0))?;
    Ok(b.checksum)
}

/// Local diagnostic with a co-installed helper. For an enrolled comparison
/// use compare_pinned, which holds the measured executable fd across exec.
pub fn compare_from_receipts(
    live_receipt: &Path,
    agave_receipt: &Path,
    epoch: u64,
) -> Result<Comparison> {
    pair(None, live_receipt, agave_receipt, epoch)
}

/// Compare a closed live epoch with an independent verified Agave replay.
/// Enforced over the exact two receipts, their archive and sidecar identities,
/// and a content-pinned reader. Neither a match nor a mismatch grants a write.
pub fn compare_pinned(
    tool: &Bound,
    live_receipt: &Path,
    agave_receipt: &Path,
    epoch: u64,
) -> Result<Comparison> {
    pair(Some(tool), live_receipt, agave_receipt, epoch)
}

fn pair(
    tool: Option<&Bound>,
    live_receipt: &Path,
    agave_receipt: &Path,
    epoch: u64,
) -> Result<Comparison> {
    let live_proof = small(live_receipt)?;
    let car_proof = small(agave_receipt)?;
    let l: Receipt = serde_json::from_slice(&live_proof)?;
    let a: Agave = serde_json::from_slice(&car_proof)?;
    ensure!(
        l.archive_path.with_file_name(format!("live-{epoch}.json")) == live_receipt
            && regular(live_receipt)?.1.mode() & 0o222 == 0
            && regular(agave_receipt)?.1.mode() & 0o222 == 0
            && a.schema == "jetstreamer-agave-singleton-receipt-v1"
            && a.runtime == "agave-v3"
            && a.epoch == epoch
            && a.plan_sha256 != l.plan_sha256
            && sha(&a.plan_sha256)
            && sha(&a.epoch_hashes_sha256)
            && sha(&a.provenance_sha256)
            && a.provenance_sha256 != l.provenance_sha256
            && a.parent_slot == l.parent_slot
            && a.parent_blockhash == l.parent_blockhash
            && a.first_block_slot == l.first_block_slot
            && a.terminal_slot == l.terminal_slot
            && a.terminal_blockhash == l.terminal_blockhash,
        "independent producer receipts disagree on epoch, origin or chain boundaries"
    );
    let verify = || -> Result<()> {
        ensure!(
            a.archive == stamp(&regular(&a.archive_path)?.1)
                && a.checksum == stamp(&regular(&a.archive_path.with_extension("jet.sha256"))?.1)
                && a.archive_sha256 == sidecar(&a.archive_path, epoch)?
                && small(live_receipt)? == live_proof
                && small(agave_receipt)? == car_proof,
            "independent producer receipt or output changed"
        );
        Ok(())
    };
    verify()?;
    let result = run(tool, &l.archive_path, &a.archive_path, epoch)?;
    ensure!(
        result.car_sha256 == a.archive_sha256
            && result.backfill.provenance_sha256 == a.provenance_sha256,
        "backfill digest or provenance changed"
    );
    verify()?;
    Ok(result)
}

fn run(tool: Option<&Bound>, live: &Path, backfill: &Path, epoch: u64) -> Result<Comparison> {
    ensure!(
        (1001..=MAX_EPOCH).contains(&epoch),
        "unsupported live epoch"
    );
    let name = format!("epoch-{epoch}.jet");
    for path in [live, backfill] {
        ensure!(
            path.file_name().and_then(|s| s.to_str()) == Some(&name),
            "unexpected archive filename"
        );
    }
    let receipt = live.with_file_name(format!("live-{epoch}.json"));
    let proof = small(&receipt)?;
    let r: Receipt = serde_json::from_slice(&proof)?;
    let (_, a) = regular(live)?;
    let (_, b) = regular(backfill)?;
    let car = sidecar(backfill, epoch)?;
    ensure!(
        r.covers(epoch)
            && r.archive_path == live
            && (a.dev(), a.ino()) != (b.dev(), b.ino())
            && (a.dev(), a.ino()) == (r.archive_dev, r.archive_ino)
            && a.len() == r.archive_length
            && (a.mtime(), a.mtime_nsec()) == r.archive_mtime
            && r.archive_sha256 == sidecar(live, epoch)?
            && r.archive_sha256 != car,
        "live receipt or source identity mismatch"
    );
    let exe = match tool {
        Some(t) => t.open_executable()?,
        None => {
            let (f, m) = regular(&std::env::current_exe()?.with_file_name("compare_tip")).context(
                "install the Horizon compare_tip executable beside generation-supervisor",
            )?;
            ensure!(m.mode() & 0o111 != 0, "comparison reader is not executable");
            f
        }
    };
    let exe_stamp = stamp(&exe.metadata()?);
    let result = Command::new(format!("/proc/self/fd/{}", exe.as_raw_fd()))
        .env_clear()
        .stdin(Stdio::null())
        .arg(epoch.to_string())
        .arg(live)
        .arg(&r.archive_sha256)
        .arg(backfill)
        .arg(&car)
        .arg(r.parent_slot.to_string())
        .arg(&r.parent_blockhash)
        .arg(r.terminal_slot.to_string())
        .arg(&r.terminal_blockhash)
        .output()?;
    ensure!(
        matches!(result.status.code(), Some(0 | 2)) && result.stdout.len() <= 16384,
        "archive comparison failed: {}",
        String::from_utf8_lossy(&result.stderr[..result.stderr.len().min(1024)])
    );
    let comparison: Comparison = serde_json::from_slice(&result.stdout)?;
    validate(&comparison, &r, &car, result.status.code())?;
    ensure!(
        stamp(&exe.metadata()?) == exe_stamp
            && stamp(&regular(live)?.1) == stamp(&a)
            && stamp(&regular(backfill)?.1) == stamp(&b)
            && proof == small(&receipt)?
            && r.archive_sha256 == sidecar(live, epoch)?
            && car == sidecar(backfill, epoch)?,
        "comparison inputs changed"
    );
    Ok(comparison)
}

#[cfg(test)]
mod tests;
