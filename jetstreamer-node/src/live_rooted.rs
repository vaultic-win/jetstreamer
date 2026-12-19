//! Follow an independent, transaction-history-enabled Agave validator. The
//! running validator owns consensus and Blockstore. This process owns a
//! separate Bank, accounts database, and private, append-only JET output.
use crate::{
    Bank, BankReplay, BootstrapStateKind, Hash, ProgressAccountsUpdateNotifier, ReadyEntry,
    ReplayBootstrap, ReplayCursor, ReplayFailure, ReplayProgress, RestartTracker,
    ScheduledTransaction, Slot, SlotPresenceMap, TransactionScheduler, TransactionStatusMeta,
    build_archive_provenance, compatibility, horizon, load_bank_from_snapshot_archive,
    parse_snapshot_archive_name, validate_mainnet_genesis_in,
};
use anyhow::{Context, Result, bail, ensure};
use jetstreamer_node::archive_checksum::open_regular_nofollow;
use rayon::prelude::*;
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::{
    fs::{self, File},
    io::{Read, Write},
    os::unix::fs::{DirBuilderExt, MetadataExt, PermissionsExt},
    path::{Path, PathBuf},
    sync::{Arc, Mutex, atomic::AtomicBool},
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};
mod archive;
pub(super) mod manifest;
mod source;
use archive::{Active, Receipt};
use source::{Anchor, View};

const SLOTS: u64 = 432_000;
pub(super) const WIDTH: u16 = 8;
const MAX_JSON: u64 = 64 << 10;

// Tests that install the process-global recorder share this lock.
#[cfg(test)]
static RECORDING_TEST: Mutex<()> = Mutex::new(());

fn raw_cursor(bank: &Bank) -> u64 {
    bank.rc
        .accounts
        .accounts_db
        .write_version
        .load(std::sync::atomic::Ordering::Acquire)
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    ledger: PathBuf,
    snapshot: PathBuf,
    scratch: PathBuf,
    output: PathBuf,
    first_epoch: u64,
    last_epoch: Option<u64>,
    #[serde(default = "default_poll")]
    poll_ms: u64,
    #[serde(default = "default_stall")]
    stall_secs: u64,
}

fn default_poll() -> u64 {
    1000
}
fn default_stall() -> u64 {
    300
}

fn now() -> Result<u64> {
    Ok(SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs())
}

fn bytes(path: &Path) -> Result<Vec<u8>> {
    let mut data = Vec::new();
    open_regular_nofollow(path)?
        .take(MAX_JSON + 1)
        .read_to_end(&mut data)?;
    ensure!(
        data.len() <= MAX_JSON as usize,
        "oversized metadata at {}",
        path.display()
    );
    Ok(data)
}

fn write(path: &Path, data: &[u8], replace: bool) -> Result<()> {
    let parent = path.parent().context("missing parent")?;
    let mut temp = tempfile::NamedTempFile::new_in(parent)?;
    temp.write_all(data)?;
    if !replace {
        temp.as_file()
            .set_permissions(fs::Permissions::from_mode(0o400))?;
    }
    temp.as_file().sync_all()?;
    if replace {
        temp.persist(path)?;
    } else {
        temp.persist_noclobber(path)?;
    }
    File::open(parent)?.sync_all()?;
    Ok(())
}

fn json(path: &Path, data: &impl Serialize, replace: bool) -> Result<()> {
    write(path, &serde_json::to_vec(data)?, replace)
}

fn head(start: u64) -> Result<Slot> {
    ensure!(
        (1_000..=1_000_000).contains(&start),
        "outside live epoch range"
    );
    Ok(start * SLOTS)
}

impl Plan {
    fn check(&self) -> Result<()> {
        ensure!(
            self.schema == "jetstreamer-live-rooted-v1",
            "invalid live plan schema"
        );
        let start = head(self.first_epoch)?;
        if let Some(last) = self.last_epoch {
            ensure!(head(last)? >= start, "backwards live range");
        }
        ensure!(
            (250..=30_000).contains(&self.poll_ms) && (30..=86_400).contains(&self.stall_secs),
            "invalid poll or stall timeout"
        );
        ensure!(
            !crate::skip_snapshot_verify()
                && crate::env_truthy_default("JETSTREAMER_ENFORCE_ARCHIVE_HASH", true),
            "live mode requires full snapshot verification"
        );
        for path in [&self.ledger, &self.scratch, &self.output, &self.snapshot] {
            ensure!(
                path.is_absolute() && path.canonicalize()? == *path,
                "expected canonical absolute path {}",
                path.display()
            );
        }
        for path in [&self.scratch, &self.output] {
            let m = fs::metadata(path)?;
            ensure!(
                m.is_dir() && m.mode() & 0o077 == 0 && m.uid() == unsafe { libc::geteuid() },
                "{} must be a private directory owned by this user",
                path.display()
            );
            ensure!(
                !self.snapshot.starts_with(path)
                    && !self.ledger.starts_with(path)
                    && !path.starts_with(&self.ledger),
                "ledger, snapshot and replay outputs must be isolated"
            );
        }
        ensure!(
            !self.scratch.starts_with(&self.output) && !self.output.starts_with(&self.scratch),
            "scratch and output must be disjoint"
        );
        let rocks = self.ledger.join("rocksdb");
        ensure!(
            rocks.canonicalize()? == rocks && rocks.join("CURRENT").is_file(),
            "missing primary Blockstore"
        );
        let slot = snapshot_slot(&self.snapshot)?;
        ensure!(
            slot >= compatibility::AGAVE_V3_VERIFIED_START_SLOT && slot < start,
            "full snapshot must precede the first requested slot and support Agave v3"
        );
        open_regular_nofollow(&self.snapshot)?;
        Ok(())
    }

    fn partial(&self, epoch: u64) -> PathBuf {
        self.output.join(format!("epoch-{epoch}.jet.partial"))
    }
    fn closed(&self, epoch: u64) -> PathBuf {
        self.output.join(format!("epoch-{epoch}.jet"))
    }
    fn receipt(&self, epoch: u64) -> PathBuf {
        self.output.join(format!("live-{epoch}.json"))
    }
    fn retired(&self, epoch: u64) -> PathBuf {
        self.output.join(format!("live-{epoch}.retired.json"))
    }
    fn pending(&self, epoch: u64) -> PathBuf {
        self.scratch.join(format!("live-{epoch}.pending"))
    }
    fn checkpoint(&self) -> PathBuf {
        self.scratch.join("live-checkpoint.json")
    }

    // A progress watermark is advisory and only describes a current partial.
    // During a long restore, only the checkpoint is authoritative. Completed
    // archives have separate immutable receipts.
    fn clear_progress(&self) -> Result<()> {
        match fs::remove_file(self.scratch.join("live-progress.json")) {
            Ok(()) => File::open(&self.scratch)?.sync_all()?,
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => (),
            Err(e) => return Err(e.into()),
        }
        Ok(())
    }

    fn bind(&self, digest: &str) -> Result<(File, File)> {
        self.check()?;
        let scratch = File::open(&self.scratch)?;
        let out = File::open(&self.output)?;
        scratch.try_lock().context("live scratch already in use")?;
        out.try_lock().context("live output already in use")?;
        let marker = self.scratch.join("live-plan.sha256");
        if marker.try_exists()? {
            ensure!(
                bytes(&marker)? == digest.as_bytes(),
                "scratch bound to another plan"
            );
        } else {
            ensure!(
                fs::read_dir(&self.scratch)?.next().is_none(),
                "refuse unbound nonempty live scratch"
            );
            write(&marker, digest.as_bytes(), false)?;
        }
        self.clear_progress()?;
        Ok((scratch, out))
    }
}

fn snapshot_slot(file: &Path) -> Result<Slot> {
    let name = file
        .file_name()
        .and_then(|s| s.to_str())
        .context("invalid snapshot path")?;
    Ok(parse_snapshot_archive_name(name)
        .map_err(anyhow::Error::msg)?
        .0)
}

/// Blockstore and replay agree on the snapshot's frozen bank before it
/// becomes a source anchor. This allows a restart to use a more recent full
/// archive retained by the same validator, never one beyond the prefix.
fn snapshot_for(plan: &Plan, through: Slot) -> Result<PathBuf> {
    let mut selected = (snapshot_slot(&plan.snapshot)?, plan.snapshot.clone());
    for item in fs::read_dir(&plan.ledger)? {
        let item = item?;
        let path = item.path();
        if !item.file_type()?.is_file() {
            continue;
        }
        if let Ok(slot) = snapshot_slot(&path)
            && slot > selected.0
            && slot <= through
        {
            selected = (slot, path);
        }
    }
    Ok(selected.1)
}

fn backend(plan: &Plan, snapshot: &Path, start: Slot) -> Result<BankReplay> {
    manifest::inspect(snapshot)
        .with_context(|| format!("checking live snapshot {}", snapshot.display()))?
        .require_v3()?;
    let admitted =
        validate_mainnet_genesis_in(&plan.ledger, &plan.scratch).map_err(anyhow::Error::msg)?;
    let ReplayBootstrap::Genesis {
        ref genesis_bin_path,
        ..
    } = admitted
    else {
        bail!("missing mainnet genesis");
    };
    let notifier = ProgressAccountsUpdateNotifier {
        progress: Arc::new(ReplayProgress::new(start)),
        live_start_slot: start,
    };
    // Extraction markers refer to a shared accounts-run directory. Scope
    // both to this verified snapshot, never another fork or bootstrap.
    let work = plan.scratch.join(format!(
        "replay-{}",
        snapshot
            .file_name()
            .context("snapshot name")?
            .to_str()
            .context("non-UTF8 snapshot")?
    ));
    if !work.try_exists()? {
        fs::DirBuilder::new().mode(0o700).create(&work)?;
    }
    ensure!(work.canonicalize()? == work, "invalid scratch path");
    let bank = load_bank_from_snapshot_archive(
        genesis_bin_path.parent().context("genesis path")?,
        &work,
        snapshot,
        Some(Arc::new(notifier)),
    )
    .map_err(anyhow::Error::msg)?;
    ensure!(
        bank.slot() == snapshot_slot(snapshot)?
            && bank.rc.accounts.accounts_db.has_accounts_update_notifier(),
        "live bootstrap mismatch or missing account notifications"
    );
    Ok(executor(bank, start))
}

fn executor(bank: Bank, start: Slot) -> BankReplay {
    // Entries arrive as whole ordered blocks. The firehose scheduler is only
    // used by BankReplay for its program-cache maintenance barrier.
    let scheduler = Arc::new(TransactionScheduler::new(
        start,
        presence(start),
        Arc::new(RestartTracker::new()),
        0,
    ));
    BankReplay::new(
        bank,
        None,
        Some(crate::DEFAULT_ROOT_INTERVAL),
        Arc::new(ReplayFailure::new(Arc::new(AtomicBool::new(false)))),
        Arc::new(ReplayCursor::new()),
        scheduler,
        Arc::new(Mutex::new(())),
        start,
        true,
        true,
        crate::DEFAULT_ACCOUNTS_MAINTENANCE_ROOT_STRIDE,
    )
}

fn presence(start: Slot) -> Arc<SlotPresenceMap> {
    // There is no old-faithful index for this stream. An empty range gives
    // no hints. Only a checked parent edge can authorize skipping frames.
    Arc::new(SlotPresenceMap {
        start,
        end_inclusive: start - 1,
        states: Vec::new(),
        next_present_after: Vec::new(),
    })
}

pub(super) fn run(args: &[String]) -> Result<()> {
    let [path, digest] = args else {
        bail!("usage: jetstreamer-node --live-rooted PLAN.json SHA256")
    };
    let raw = bytes(Path::new(path))?;
    ensure!(
        format!("{:x}", Sha256::digest(&raw)) == *digest,
        "live plan digest mismatch"
    );
    let plan: Plan = serde_json::from_slice(&raw)?;
    let _locks = plan.bind(digest)?;
    env_logger::Builder::from_env(
        env_logger::Env::default().default_filter_or(crate::DEFAULT_LOG_FILTER),
    )
    .try_init()
    .ok();
    follow(&plan, digest)
}

fn follow(plan: &Plan, digest: &str) -> Result<()> {
    let mut epoch = plan.first_epoch;
    let mut previous: Option<Receipt> = None;
    while let Some(receipt) = archive::resume_close(plan, epoch, digest)? {
        receipt.validate(plan, epoch, digest, previous.as_ref())?;
        if plan.last_epoch == Some(epoch) {
            return Ok(());
        }
        previous = Some(receipt);
        epoch += 1;
    }
    let mut resume = archive::checkpoint(plan, epoch, digest)?;
    let start = head(epoch)?;
    let through = if let Some(point) = &resume {
        point.terminal.slot
    } else if let Some(prior) = &previous {
        prior.terminal_slot
    } else {
        snapshot_slot(&plan.snapshot)?
    };
    let snapshot = snapshot_for(plan, through)?;
    let replay = backend(plan, &snapshot, start)?;
    let mut bank = replay
        .bank_forks()
        .read()
        .map_err(|_| anyhow::anyhow!("bank forks poisoned"))?
        .working_bank();
    let bootstrap = (bank.slot(), bank.get_snapshot_hash().0);
    let mut parent = Anchor::frozen(&bank)?;
    // Carry the actual end of each frozen slot forward. A counter jump
    // between slots must not silently establish a new raw origin.
    let mut raw_start = raw_cursor(&bank);
    let mut active: Option<Active> = None;
    let mut last_change = Instant::now();
    loop {
        let mut view = View::open(&plan.ledger, parent)?;
        let mut changed = false;
        while let Some(root) = view.next(parent)? {
            root.verify(parent, &replay)?;
            let slot = root.anchor.slot;
            let start = head(epoch)?;
            let end = start + SLOTS;
            // Warmup from the verified snapshot, including a previously
            // flushed prefix, uses the exact same status/PoH/Bank checks.
            let next = resume.as_ref().map_or(start, |point| point.next_slot);
            if slot < next {
                let child = root.anchor;
                bank = root.replay(&view, &replay, parent)?;
                raw_start = raw_cursor(&bank);
                parent = child;
                changed = true;
                last_change = Instant::now();
                continue;
            }
            if active.is_none() {
                ensure!(slot < end, "epoch {epoch} has no rooted block");
                let state_hash = bank.get_snapshot_hash().0;
                if let Some(prior) = previous.as_ref() {
                    prior.check_successor(resume.as_ref(), parent, slot)?;
                }
                if let Some(point) = &resume {
                    ensure!(
                        parent == point.terminal,
                        "checkpoint disagrees with the replayed parent"
                    );
                } else if let Some(prior) = previous.as_ref() {
                    ensure!(
                        prior.matches(parent, state_hash),
                        "live epoch boundary mismatch"
                    );
                }
                let origin = if epoch == plan.first_epoch {
                    (
                        BootstrapStateKind::SnapshotArchive,
                        bootstrap.0,
                        bootstrap.1,
                    )
                } else {
                    (BootstrapStateKind::CarriedBank, parent.slot, state_hash)
                };
                active = Some(Active::begin(
                    plan,
                    digest,
                    epoch,
                    parent,
                    origin,
                    resume.take(),
                )?);
            }
            if slot >= end {
                // A skipped tail is only justified by a COMPLETE rooted
                // successor with this exact parent. Never end on max_root
                // alone, or because a slot is unavailable.
                let open = active.take().context("missing epoch recorder")?;
                let receipt = open.finish(
                    plan,
                    parent,
                    bank.get_snapshot_hash().0,
                    view.finalized,
                    Some(slot),
                )?;
                if plan.last_epoch == Some(epoch) {
                    return Ok(());
                }
                previous = Some(receipt);
                epoch += 1;
                let start = head(epoch)?;
                ensure!(slot < start + SLOTS, "refusing empty epoch");
                active = Some(Active::begin(
                    plan,
                    digest,
                    epoch,
                    parent,
                    (
                        BootstrapStateKind::CarriedBank,
                        parent.slot,
                        bank.get_snapshot_hash().0,
                    ),
                    None,
                )?);
            }
            let open = active.as_mut().context("missing active epoch")?;
            open.skip(parent.slot + 1, slot);
            let child = root.anchor;
            // Capture the complete allocation interval, including Bank
            // creation and freeze writes, before publishing any of the slot.
            bank = root
                .replay(&view, &replay, parent)
                .with_context(|| format!("replaying rooted slot {slot}"))?;
            let raw_end = raw_cursor(&bank);
            open.record(plan, parent, child, view.finalized, raw_start..raw_end)?;
            raw_start = raw_end;
            parent = child;
            changed = true;
            last_change = Instant::now();
            if slot == head(epoch)? + SLOTS - 1 {
                let receipt = active.take().context("missing epoch")?.finish(
                    plan,
                    parent,
                    bank.get_snapshot_hash().0,
                    view.finalized,
                    None,
                )?;
                if plan.last_epoch == Some(epoch) {
                    return Ok(());
                }
                previous = Some(receipt);
                epoch += 1;
            }
        }
        drop(view);
        if !changed {
            ensure!(
                last_change.elapsed() < Duration::from_secs(plan.stall_secs),
                "no complete rooted child of {} before stall timeout. Check ledger retention, transaction history and validator health",
                parent.slot
            );
            std::thread::sleep(Duration::from_millis(plan.poll_ms));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    pub(super) fn plan(home: &Path) -> Result<Plan> {
        let mut plan: Plan = serde_json::from_value(serde_json::json!({
            "schema":"jetstreamer-live-rooted-v1",
            "first_epoch":1000,"ledger":home.join("ledger"),"scratch":home.join("scratch"),
            "output":home.join("out"),"snapshot":home.join("unused")
        }))?;
        for dir in [&plan.ledger, &plan.scratch, &plan.output] {
            fs::DirBuilder::new().mode(0o700).create(dir)?;
        }
        fs::create_dir(plan.ledger.join("rocksdb"))?;
        fs::write(plan.ledger.join("rocksdb/CURRENT"), b"")?;
        plan.snapshot = home.join(format!(
            "snapshot-{}-{}.tar.zst",
            head(plan.first_epoch)? - 100,
            Hash::new_unique()
        ));
        fs::write(&plan.snapshot, b"")?;
        Ok(plan)
    }

    #[test]
    fn exclusive_plan_and_bytes_are_bound_before_bootstrap() -> Result<()> {
        let home = tempfile::tempdir()?;
        let plan = plan(home.path())?;
        let digest = "a".repeat(64);
        let locks = plan.bind(&digest)?;
        assert!(plan.bind(&digest).is_err());
        drop(locks);
        assert!(plan.bind(&"b".repeat(64)).is_err());
        write(&plan.scratch.join("live-progress.json"), b"stale", true)?;
        let _locks = plan.bind(&digest)?;
        assert!(!plan.scratch.join("live-progress.json").exists());
        let path = home.path().join("plan.json");
        fs::write(&path, b"{}")?;
        let bad = run(&[path.to_str().unwrap().to_owned(), digest]).unwrap_err();
        assert!(bad.to_string().contains("digest mismatch"));
        assert!(run(&[]).is_err());
        Ok(())
    }

    #[test]
    fn rejects_wrong_range_permissions_and_aliases() -> Result<()> {
        let home = tempfile::tempdir()?;
        let mut p = plan(home.path())?;
        p.check()?;
        assert_eq!(head(1000)?, 432_000_000);
        assert!(head(999).is_err());
        p.last_epoch = Some(1000);
        p.check()?;
        p.first_epoch = 1001;
        assert!(p.check().is_err());
        p.last_epoch = None;
        p.check()?;
        fs::set_permissions(&p.output, fs::Permissions::from_mode(0o755))?;
        assert!(p.check().is_err());
        fs::set_permissions(&p.output, fs::Permissions::from_mode(0o700))?;
        let original = p.output.clone();
        p.output = home.path().join("alias");
        std::os::unix::fs::symlink(&original, &p.output)?;
        assert!(p.check().is_err());
        p.output = p.scratch.clone();
        assert!(p.check().is_err());
        p.output = original;
        p.snapshot = home.path().join(format!(
            "snapshot-{}-{}.tar.zst",
            head(1001)?,
            Hash::new_unique()
        ));
        fs::write(&p.snapshot, b"")?;
        assert!(p.check().is_err());
        Ok(())
    }

    #[test]
    fn restart_candidate_cannot_jump_over_unrecorded_slots() -> Result<()> {
        let home = tempfile::tempdir()?;
        let p = plan(home.path())?;
        let start = head(p.first_epoch)?;
        let candidate = p
            .ledger
            .join(format!("snapshot-{start}-{}.tar.zst", Hash::new_unique()));
        fs::write(&candidate, b"")?;
        fs::write(
            p.ledger.join(format!(
                "snapshot-{}-{}.tar.zst",
                start + 1,
                Hash::new_unique()
            )),
            b"",
        )?;
        assert_eq!(snapshot_for(&p, start - 1)?, p.snapshot);
        assert_eq!(snapshot_for(&p, start)?, candidate);
        Ok(())
    }
}
