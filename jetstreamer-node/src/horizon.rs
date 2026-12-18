//! Horizon archive recorder.
//!
//! Assembles the two data streams the node produces into per-slot horizon
//! archive frames and streams them to an
//! [`ArchiveWriter`](jetstreamer_horizon::archive::ArchiveWriter):
//!
//! - **Input side (firehose thread)**: the original chain's block metadata
//!   (rewards, blockhashes, block time/height) via
//!   [`record_block_meta`](HorizonRecorder::record_block_meta). Transactions
//!   and entries also originate here but travel through the
//!   `TransactionScheduler` so they reach the recorder on the replay thread
//!   in execution order, paired with their original `TransactionStatusMeta`.
//! - **Replay side (ready-entry thread)**: geyser account updates in true
//!   bank execution order via
//!   [`record_account_update`](HorizonRecorder::record_account_update)
//!   (transaction-owned when the store carried a `txn`, orphan otherwise),
//!   and committed entries with their transactions via
//!   [`record_committed_entry`](HorizonRecorder::record_committed_entry).
//!
//! # Slot lifecycle
//!
//! A slot's frame can only close once its bank froze (the freeze emits the
//! end-of-slot "post" orphan updates: fee distribution, incinerator, …),
//! and the bank for slot `S` freezes when the bank for the next replayed
//! slot is created. Both recorder entry points therefore double as the
//! advance signal: any activity tagged with slot `S` proves every earlier
//! slot is complete, so buffered assemblies `< S` are emitted. Stream
//! order also guarantees the input-side block metadata for those slots
//! arrived before any later slot's entries, so emission never has to wait.
//!
//! Frames are written in canonical wire order (epoch meta → pre-orphans →
//! transactions → post-orphans → block meta → entries); gap slots between
//! consecutive blocks are emitted as leader-skipped frames after checking
//! the slot-presence map (a gap that old-faithful says *should* have a
//! block means the archive would be silently incomplete — fatal).
//!
//! Integrity violations panic: the archive is the product of the run, and
//! the node's replay machinery already treats divergence as fatal.

use std::collections::{BTreeMap, HashMap, HashSet};
use std::fs::{File, OpenOptions};
use std::io::{BufWriter, Write};
use std::path::Path;
use std::str::FromStr;
use std::sync::{Arc, Mutex, RwLock};

use jetstreamer_horizon::account_updates::AccountUpdateView;
use jetstreamer_horizon::archive::{
    ArchiveProvenance, ArchiveStats, ArchiveWriter, ArchiveWriterConfig, BlockMeta, EntryRecord,
    EpochMeta, RuntimeStateCheckpoint,
};
use jetstreamer_horizon::convert;
use jetstreamer_horizon::transactions::Transaction;
use log::info;
use solana_account::{AccountSharedData, ReadableAccount};
use solana_address::Address;
use solana_clock::Slot;
use solana_hash::Hash;
use solana_runtime::bank::KeyedRewardsAndNumPartitions;
use solana_signature::Signature;
use solana_transaction::versioned::VersionedTransaction;
use solana_transaction_status::TransactionStatusMeta;

use crate::SlotPresenceMap;

#[cfg(test)]
use crate::SlotPresenceState;

/// The active archive recorder. Swappable so one process can record an entire
/// range of epochs back to back, writing an independent `.jet` per epoch: each
/// epoch installs a fresh recorder via [`init`] and tears it down via
/// [`finish`]. The holder is only written at epoch boundaries (when replay is
/// paused), so reads on the account-update hot path are effectively
/// uncontended.
static RECORDER: RwLock<Option<Arc<HorizonRecorder>>> = RwLock::new(None);

// Diagnostic counters for the per-account-update hot path. The recorder
// mutex is taken once per account write (~30k/s) from whatever thread is
// committing the batch — i.e. concurrently from the parallel execution
// workers — so if `held`/`wait` approach replay wall-time, the recorder is
// serializing execution at its own mutex rather than execution being the
// true floor.
static RECORDER_HELD_US: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
static RECORDER_WAIT_US: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);

/// (mutex-held µs, mutex-wait µs) accumulated across the account-update hot
/// path since process start. Read by the progress logger.
pub fn recorder_contention_us() -> (u64, u64) {
    use std::sync::atomic::Ordering;
    (
        RECORDER_HELD_US.load(Ordering::Relaxed),
        RECORDER_WAIT_US.load(Ordering::Relaxed),
    )
}

/// Lock-free mirror of the archive's running on-disk size, updated as
/// buckets flush. Zero until recording is enabled and the first bucket
/// flushes.
static ARCHIVE_BYTES_WRITTEN: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);

/// Current horizon archive size in bytes (0 if recording is disabled).
/// Lock-free — safe to call from the progress thread.
pub fn archive_bytes_written() -> u64 {
    ARCHIVE_BYTES_WRITTEN.load(std::sync::atomic::Ordering::Relaxed)
}

/// Installs the active recorder for one epoch's archive. Call before that
/// epoch's replay starts; pair with [`finish`] when it ends. Errors if a
/// recorder is still installed (the previous epoch must be finished first).
pub fn init(
    path: &Path,
    epoch: u64,
    slot_start: Slot,
    slot_count: u64,
    presence: Arc<SlotPresenceMap>,
    provenance: &ArchiveProvenance,
    expected_initial_parent: Option<(Slot, Hash)>,
) -> Result<(), String> {
    // Refuse a second recorder before touching its output path. A failed init
    // must not truncate or create an archive beside the still-active recorder.
    let mut slot = RECORDER
        .write()
        .map_err(|_| "horizon recorder lock poisoned".to_string())?;
    if slot.is_some() {
        return Err("horizon recorder already initialized".to_string());
    }
    let recorder = HorizonRecorder::create(
        path,
        epoch,
        slot_start,
        slot_count,
        presence,
        Some(provenance),
        expected_initial_parent,
    )?;
    *slot = Some(Arc::new(recorder));
    Ok(())
}

/// Live producers expose an append-only prefix while the epoch is still
/// open. Only publish a byte count after the whole bucket has reached the
/// underlying File. The ordinary archival writer keeps its larger buffers.
#[allow(clippy::too_many_arguments)]
pub(super) fn init_live(
    path: &Path,
    epoch: u64,
    slot_start: Slot,
    slot_count: u64,
    presence: Arc<SlotPresenceMap>,
    provenance: &ArchiveProvenance,
    parent: (Slot, Hash),
    resume: Option<(File, Slot)>,
) -> Result<(), String> {
    let mut slot = RECORDER
        .write()
        .map_err(|_| "horizon recorder lock poisoned".to_string())?;
    if slot.is_some() {
        return Err("horizon recorder already initialized".into());
    }
    *slot = Some(Arc::new(HorizonRecorder::create_with_config(
        path,
        epoch,
        slot_start,
        slot_count,
        presence,
        Some(provenance),
        Some(parent),
        ArchiveWriterConfig {
            bucket_slots: crate::live_rooted::WIDTH,
            zstd_level: 3,
            ..ArchiveWriterConfig::default()
        },
        0,
        resume,
    )?));
    Ok(())
}

#[cfg(test)]
pub(super) fn init_transfer_test(path: &Path, parent: Hash, presence: Arc<SlotPresenceMap>) {
    // The temporary genesis fixture has no mainnet archive provenance.
    let recorder =
        HorizonRecorder::create(path, 0, 1, 1, presence, None, Some((0, parent))).unwrap();
    assert!(
        RECORDER
            .write()
            .unwrap()
            .replace(Arc::new(recorder))
            .is_none()
    );
}

#[cfg(test)]
pub(super) fn interrupt_live_test() {
    RECORDER.write().unwrap().take();
}

/// Finalizes and removes the active recorder (writes the footer + bucket
/// index), returning its stats. No-op returning `Ok(None)` when recording is
/// disabled. Clears the slot so the next epoch's [`init`] can install a fresh
/// archive.
pub fn finish() -> Result<Option<ArchiveStats>, String> {
    finish_recorder(None, false)
}

/// Finalize an exact checkpoint segment and release its active recorder.
/// This requires the same producer-drain and freeze ordering as [`finish`].
pub fn finish_checkpoint_segment(
    checkpoint: &RuntimeStateCheckpoint,
) -> Result<Option<ArchiveStats>, String> {
    finish_recorder(Some(checkpoint), false)
}

/// Release the recorder after closing an explicitly incomplete checkpoint
/// source. See [`HorizonRecorder::close_checkpoint_prefix_source`].
pub fn close_checkpoint_prefix_source(
    checkpoint: &RuntimeStateCheckpoint,
) -> Result<Option<ArchiveStats>, String> {
    finish_recorder(Some(checkpoint), true)
}

fn finish_recorder(
    checkpoint: Option<&RuntimeStateCheckpoint>,
    close_prefix_source: bool,
) -> Result<Option<ArchiveStats>, String> {
    let recorder = RECORDER
        .write()
        .map_err(|_| "horizon recorder lock poisoned".to_string())?
        .take();
    match (recorder, checkpoint) {
        (Some(recorder), Some(checkpoint)) => {
            if close_prefix_source {
                recorder
                    .close_checkpoint_prefix_source(checkpoint)
                    .map(Some)
            } else {
                recorder.finish_checkpoint_segment(checkpoint).map(Some)
            }
        }
        (Some(recorder), None) => recorder.finish().map(Some),
        (None, _) => Ok(None),
    }
}

/// Returns the active recorder when archive output is enabled. The returned
/// handle keeps the recorder alive for the duration of the call even if a
/// concurrent [`finish`] runs (which it never does during replay).
#[inline]
pub fn recorder() -> Option<Arc<HorizonRecorder>> {
    RECORDER.read().ok()?.clone()
}

/// Allows a slot to be recorded as skipped when a decoded block's parent link
/// proves that the slot is outside the canonical chain.
/// No-op when recording is disabled.
pub fn note_chain_confirmed_skipped(slot: Slot) {
    if let Some(recorder) = recorder() {
        let mut state = recorder.lock();
        if slot < state.slot_start {
            return;
        }
        if slot > state.slot_end_inclusive {
            panic!(
                "horizon: chain-confirmed skipped slot {slot} is outside recorder range {}..={}",
                state.slot_start, state.slot_end_inclusive
            );
        }
        state.chain_confirmed_skipped.insert(slot);
    }
}

/// One account update, owned (the geyser notification's buffers are only
/// borrowed for the duration of the callback).
struct OwnedAccountUpdate {
    pubkey: Address,
    lamports: u64,
    owner: Address,
    executable: bool,
    rent_epoch: u64,
    write_version: u64,
    data: Vec<u8>,
}

impl OwnedAccountUpdate {
    /// Copies a live geyser notification into an owned update (the only
    /// allocation/copy on the account-update path — the `data` memcpy).
    fn capture(
        pubkey: &solana_pubkey::Pubkey,
        account: &AccountSharedData,
        write_version: u64,
    ) -> Self {
        Self {
            pubkey: Address::new_from_array(pubkey.to_bytes()),
            lamports: account.lamports(),
            owner: Address::new_from_array(account.owner().to_bytes()),
            executable: account.executable(),
            rent_epoch: account.rent_epoch(),
            write_version,
            data: account.data().to_vec(),
        }
    }

    fn as_view(&self) -> AccountUpdateView<'_> {
        AccountUpdateView {
            pubkey: self.pubkey,
            lamports: self.lamports,
            owner: self.owner,
            executable: self.executable,
            rent_epoch: self.rent_epoch,
            write_version: self.write_version,
            data: &self.data,
        }
    }
}

/// A captured account update awaiting merge into the recorder, tagged with
/// its slot and owning-transaction signature (`None` for orphan writes).
pub struct CapturedUpdate {
    slot: Slot,
    signature: Option<Signature>,
    update: OwnedAccountUpdate,
}

thread_local! {
    /// Per-thread capture buffer. When `Some`, account-update notifications
    /// land here instead of taking the recorder mutex; the same thread that
    /// enabled capture drains it (see [`begin_capture`] / [`take_captured`]).
    /// Each batch executes on a single thread, so the captured updates are
    /// perfectly ordered with no cross-thread merge.
    static CAPTURE: std::cell::RefCell<Option<Vec<CapturedUpdate>>> =
        const { std::cell::RefCell::new(None) };
}

/// Enables capture on the current thread (call before executing a batch).
pub fn begin_capture() {
    CAPTURE.with(|c| *c.borrow_mut() = Some(Vec::new()));
}

/// Disables capture on the current thread and returns what was collected.
pub fn take_captured() -> Vec<CapturedUpdate> {
    CAPTURE.with(|c| c.borrow_mut().take().unwrap_or_default())
}

/// Records one geyser account update. On a capturing thread (inside batch
/// execution) it pushes lock-free into the thread-local buffer; otherwise
/// (runtime-direct orphan writes on the coordinator) it falls back to the
/// recorder's locking path. No-op when recording is disabled.
pub fn note_account_update(
    slot: Slot,
    pubkey: &solana_pubkey::Pubkey,
    account: &AccountSharedData,
    signature: Option<Signature>,
    write_version: u64,
) {
    let Some(recorder) = recorder() else {
        return;
    };
    let update = OwnedAccountUpdate::capture(pubkey, account, write_version);
    let captured = CAPTURE.with(|c| {
        if let Some(buf) = c.borrow_mut().as_mut() {
            buf.push(CapturedUpdate {
                slot,
                signature,
                update,
            });
            None
        } else {
            Some(update)
        }
    });
    // Not on a capturing thread → orphan write; record directly.
    if let Some(update) = captured {
        recorder.record_owned_update(slot, signature, update);
    }
}

/// Records an account write emitted by an isolated historical runtime.
///
/// The worker protocol owns its buffers, so this adapter consumes `data`
/// directly instead of constructing a current-Agave account or copying the
/// payload through the borrowed Geyser interface. The remaining routing is
/// identical to an in-process notification: `signature == None` is a runtime
/// pre/post orphan; `Some` attributes the write to that transaction.
#[allow(clippy::too_many_arguments)]
pub fn note_historical_account_update(
    slot: Slot,
    pubkey: Address,
    lamports: u64,
    owner: Address,
    executable: bool,
    rent_epoch: u64,
    write_version: u64,
    data: Vec<u8>,
    signature: Option<Signature>,
) {
    let Some(recorder) = recorder() else {
        return;
    };
    recorder.record_owned_update(
        slot,
        signature,
        OwnedAccountUpdate {
            pubkey,
            lamports,
            owner,
            executable,
            rent_epoch,
            write_version,
            data,
        },
    );
}

/// A committed transaction paired with its original chain metadata.
struct CommittedTx {
    tx: VersionedTransaction,
    meta: TransactionStatusMeta,
}

/// Everything buffered for one in-flight slot.
#[derive(Default)]
struct SlotAssembly {
    pre_orphans: Vec<OwnedAccountUpdate>,
    post_orphans: Vec<OwnedAccountUpdate>,
    /// Updates keyed by the owning transaction's first signature.
    tx_updates: HashMap<Signature, Vec<OwnedAccountUpdate>>,
    /// Committed transactions in slot-index order.
    txs: Vec<CommittedTx>,
    /// Entry records in entry-index order (ticks included).
    entries: Vec<EntryRecord>,
}

impl SlotAssembly {
    /// AccountsDb reserves raw numbers per batch. Independent batches can
    /// finish in either order and a different snapshot can reset the counter.
    /// Validate the entire frozen slot before replacing the raw numbers with
    /// epoch-local ordinals in precisely the order used by emit_slot.
    fn normalize_live_writes(
        &mut self,
        raw: std::ops::Range<u64>,
        archive_start: u64,
    ) -> Result<(), String> {
        let count = self.pre_orphans.len()
            + self.tx_updates.values().map(Vec::len).sum::<usize>()
            + self.post_orphans.len();
        if raw.end.checked_sub(raw.start) != Some(count as u64) {
            return Err("live write counter disagrees with captured updates".into());
        }
        let end = archive_start
            .checked_add(count as u64)
            .ok_or("live write ordinal overflow")?;
        let mut next = archive_start;
        // Size this table from captured writes, never from an unchecked
        // counter delta. MAX cannot be an ordinal with a representable end.
        let mut ordinal = vec![u64::MAX; count];
        let mut last = HashMap::new();
        let mut visit = |updates: &[OwnedAccountUpdate]| -> Result<(), String> {
            for update in updates {
                let version = update.write_version;
                if !raw.contains(&version) {
                    return Err("live write outside frozen slot counter range".into());
                }
                let entry = &mut ordinal[(version - raw.start) as usize];
                if *entry != u64::MAX {
                    return Err("duplicate live write version".into());
                }
                if last
                    .insert(update.pubkey, version)
                    .is_some_and(|v| v >= version)
                {
                    return Err("live writes reversed for the same account".into());
                }
                *entry = next;
                next += 1;
            }
            Ok(())
        };
        visit(&self.pre_orphans)?;
        for committed in &self.txs {
            let signature = committed
                .tx
                .signatures
                .first()
                .ok_or("unsigned live transaction")?;
            if let Some(updates) = self.tx_updates.get(signature) {
                visit(updates)?;
            }
        }
        visit(&self.post_orphans)?;
        if next != end {
            return Err("live writes without a committed transaction".into());
        }
        for update in self
            .pre_orphans
            .iter_mut()
            .chain(self.tx_updates.values_mut().flatten())
            .chain(&mut self.post_orphans)
        {
            update.write_version = ordinal[(update.write_version - raw.start) as usize];
        }
        Ok(())
    }
}

/// Original chain block metadata buffered from the input side.
#[derive(Debug, PartialEq)]
struct BufferedBlockMeta {
    parent_slot: Slot,
    parent_blockhash: Hash,
    blockhash: Hash,
    rewards: Vec<(Address, solana_reward_info::RewardInfo)>,
    num_partitions: Option<u64>,
    block_time: Option<i64>,
    block_height: Option<u64>,
    executed_transaction_count: u64,
    entry_count: u64,
}

// A resumed live stream keeps its original header and published buckets.
// The fresh encoder still computes its own offsets; the live closer rebuilds
// the index from the actual bucket boundaries. Other users always write
// through, including during construction.
struct RecorderSink {
    inner: BufWriter<File>,
    starting: Option<Arc<std::sync::atomic::AtomicBool>>,
}

impl Write for RecorderSink {
    fn write(&mut self, bytes: &[u8]) -> std::io::Result<usize> {
        if self
            .starting
            .as_ref()
            .is_some_and(|flag| flag.load(std::sync::atomic::Ordering::Relaxed))
        {
            return Ok(bytes.len());
        }
        self.inner.write(bytes)
    }

    fn flush(&mut self) -> std::io::Result<()> {
        self.inner.flush()
    }
}

struct RecorderState {
    writer: ArchiveWriter<RecorderSink>,
    first_unwritten: Slot,
    archive_parent: File,
    epoch: u64,
    slot_start: Slot,
    slot_end_inclusive: Slot,
    assemblies: BTreeMap<Slot, SlotAssembly>,
    block_metas: BTreeMap<Slot, BufferedBlockMeta>,
    #[cfg(original_entry_replay)]
    original_entry_counts: BTreeMap<Slot, u64>,
    last_emitted: Option<Slot>,
    last_emitted_blockhash: Option<Hash>,
    expected_initial_parent: Option<(Slot, Hash)>,
    epoch_meta_written: bool,
    // Reusable encode scratches (large; allocated once on the heap).
    tx_scratch: Box<Transaction>,
    meta_scratch: Box<BlockMeta>,
    epoch_scratch: Box<EpochMeta>,
    presence: std::sync::Arc<SlotPresenceMap>,
    /// Slots proven skipped by decoded parent links.
    chain_confirmed_skipped: HashSet<Slot>,
    finished: bool,
}

pub struct HorizonRecorder {
    state: Mutex<RecorderState>,
}

impl HorizonRecorder {
    /// Opens the archive file and builds a recorder for `slot_start ..
    /// slot_start + slot_count`.
    fn create(
        path: &Path,
        epoch: u64,
        slot_start: Slot,
        slot_count: u64,
        presence: std::sync::Arc<SlotPresenceMap>,
        provenance: Option<&ArchiveProvenance>,
        expected_initial_parent: Option<(Slot, Hash)>,
    ) -> Result<Self, String> {
        Self::create_with_config(
            path,
            epoch,
            slot_start,
            slot_count,
            presence,
            provenance,
            expected_initial_parent,
            ArchiveWriterConfig::default(),
            8 << 20,
            None,
        )
    }

    #[allow(clippy::too_many_arguments)]
    fn create_with_config(
        path: &Path,
        epoch: u64,
        slot_start: Slot,
        slot_count: u64,
        presence: Arc<SlotPresenceMap>,
        provenance: Option<&ArchiveProvenance>,
        expected_initial_parent: Option<(Slot, Hash)>,
        config: ArchiveWriterConfig,
        capacity: usize,
        resume: Option<(File, Slot)>,
    ) -> Result<Self, String> {
        let slot_end_inclusive = slot_count
            .checked_sub(1)
            .and_then(|count| slot_start.checked_add(count))
            .ok_or_else(|| "horizon archive range is empty or overflows".to_string())?;
        let parent = path
            .parent()
            .filter(|p| !p.as_os_str().is_empty())
            .unwrap_or(Path::new("."));
        let archive_parent = File::open(parent)
            .map_err(|err| format!("failed to open horizon archive directory: {err}"))?;
        let (file, first_unwritten, starting) = match resume {
            Some((file, start)) => (
                file,
                start,
                Some(Arc::new(std::sync::atomic::AtomicBool::new(true))),
            ),
            None => {
                let mut options = OpenOptions::new();
                if capacity == 0 {
                    use std::os::unix::fs::OpenOptionsExt;
                    options.mode(0o600);
                }
                let file = options
                    .write(true)
                    .create_new(true)
                    .open(path)
                    .map_err(|err| {
                        format!("failed to create horizon archive {}: {err}", path.display())
                    })?;
                (file, slot_start, None)
            }
        };
        let sink = RecorderSink {
            inner: BufWriter::with_capacity(capacity, file),
            starting: starting.clone(),
        };
        let writer = match provenance {
            Some(provenance) => ArchiveWriter::new_with_provenance(
                sink, epoch, slot_start, slot_count, config, provenance,
            ),
            None => ArchiveWriter::new(sink, epoch, slot_start, slot_count, config),
        }
        .map_err(|err| format!("failed to initialize horizon archive writer: {err}"))?;
        if let Some(starting) = starting {
            starting.store(false, std::sync::atomic::Ordering::Relaxed);
        }
        let continued_epoch = first_unwritten > slot_start
            && expected_initial_parent.is_some_and(|(slot, _)| slot >= slot_start);
        Ok(HorizonRecorder {
            state: Mutex::new(RecorderState {
                writer,
                first_unwritten,
                archive_parent,
                epoch,
                slot_start,
                slot_end_inclusive,
                assemblies: BTreeMap::new(),
                block_metas: BTreeMap::new(),
                #[cfg(original_entry_replay)]
                original_entry_counts: BTreeMap::new(),
                last_emitted: None,
                last_emitted_blockhash: None,
                expected_initial_parent,
                epoch_meta_written: continued_epoch,
                tx_scratch: Transaction::new_boxed(),
                meta_scratch: BlockMeta::new_boxed(),
                epoch_scratch: EpochMeta::new_boxed(),
                presence,
                chain_confirmed_skipped: HashSet::new(),
                finished: false,
            }),
        })
    }

    fn lock(&self) -> std::sync::MutexGuard<'_, RecorderState> {
        self.state.lock().expect("horizon recorder lock poisoned")
    }

    /// Bind a complete byte/PoH-verified original slot's actual entry count.
    /// Only the separate private 141adapter calls this; all other source block
    /// metadata stays unchanged, including transaction counts and rewards.
    #[cfg(original_entry_replay)]
    pub fn record_original_entry_count(&self, slot: Slot, count: u64) -> Result<(), String> {
        let mut state = self.lock();
        if slot < state.slot_start {
            return Ok(());
        } // Unrecorded warmup.
        if state.finished
            || slot > state.slot_end_inclusive
            || state.last_emitted.is_some_and(|last| slot <= last)
            || count == 0
            || count > 262_144
        {
            return Err("cannot change original entry count for emitted/out-of-range slot".into());
        }
        if state
            .original_entry_counts
            .get(&slot)
            .is_some_and(|old| *old != count)
        {
            return Err("conflicting verified original entry counts".into());
        }
        state.original_entry_counts.insert(slot, count);
        if let Some(meta) = state.block_metas.get_mut(&slot) {
            meta.entry_count = count;
        }
        Ok(())
    }

    /// Logs writer progress every `LOG_PROGRESS_EVERY_N_SLOTS` slots.
    /// Called from the block-metadata notifier alongside the existing
    /// periodic replay log.
    pub fn maybe_log_progress(&self, slot: Slot) {
        const LOG_PROGRESS_EVERY_N_SLOTS: u64 = 100;
        if !slot.is_multiple_of(LOG_PROGRESS_EVERY_N_SLOTS) {
            return;
        }
        let state = self.lock();
        let stats = *state.writer.stats();
        let emitted = state.last_emitted;
        drop(state);
        let ratio = if stats.uncompressed_payload_bytes > 0 {
            format!(
                "{:.1}%",
                stats.bytes_written as f64 * 100.0 / stats.uncompressed_payload_bytes as f64
            )
        } else {
            "n/a".to_string()
        };
        info!(
            target: "jetstreamer_node_horizon",
            "horizon progress: emitted_slot={} slots={} blocks={} txs={} tx_updates={} orphan_updates={} written={} ({} of raw payload)",
            emitted.map(|s| s.to_string()).unwrap_or_else(|| "none".to_string()),
            stats.slots,
            stats.blocks,
            stats.transactions,
            stats.account_updates,
            stats.orphan_account_updates,
            stats.bytes_written,
            ratio,
        );
    }

    /// Buffers the original chain's block metadata (firehose thread).
    /// Idempotent per slot — firehose restarts may re-deliver.
    #[allow(clippy::too_many_arguments)] // mirrors the geyser notification's field set
    pub fn record_block_meta(
        &self,
        slot: Slot,
        parent_slot: Slot,
        parent_blockhash: &str,
        blockhash: &str,
        rewards: &KeyedRewardsAndNumPartitions,
        block_time: Option<i64>,
        block_height: Option<u64>,
        executed_transaction_count: u64,
        entry_count: u64,
    ) {
        let mut state = self.lock();
        if state.finished || slot < state.slot_start {
            return;
        }
        if slot > state.slot_end_inclusive {
            panic!(
                "horizon: block metadata slot {slot} is outside recorder range {}..={}",
                state.slot_start, state.slot_end_inclusive
            );
        }
        let parent_blockhash = Hash::from_str(parent_blockhash).unwrap_or_else(|err| {
            panic!("horizon: unparseable parent blockhash for slot {slot}: {err}")
        });
        let blockhash = Hash::from_str(blockhash)
            .unwrap_or_else(|err| panic!("horizon: unparseable blockhash for slot {slot}: {err}"));
        #[cfg(original_entry_replay)]
        let entry_count = state
            .original_entry_counts
            .get(&slot)
            .copied()
            .unwrap_or(entry_count);
        let meta = BufferedBlockMeta {
            parent_slot,
            parent_blockhash,
            blockhash,
            rewards: rewards
                .keyed_rewards
                .iter()
                .map(|(pubkey, info)| (Address::new_from_array(pubkey.to_bytes()), *info))
                .collect(),
            num_partitions: rewards.num_partitions,
            block_time,
            block_height,
            executed_transaction_count,
            entry_count,
        };
        // Re-delivery after a firehose restart replaces the buffered copy;
        // already-emitted slots are simply dropped.
        if state.last_emitted.is_some_and(|last| slot <= last) {
            return;
        }
        if let Some(existing) = state.block_metas.get(&slot) {
            if existing != &meta {
                panic!("horizon: conflicting block metadata redelivery for slot {slot}");
            }
            return;
        }
        state.block_metas.insert(slot, meta);
    }

    /// Records one geyser account update (replay thread, bank execution
    /// order). `txn_signature` is the owning transaction's first signature
    /// for transaction stores, `None` for runtime-direct (orphan) writes.
    ///
    /// Direct (locking) record entry point. In production the orphan path
    /// reaches the recorder via [`note_account_update`] and transaction
    /// updates via the lock-free capture path, so this is exercised mainly
    /// by tests driving a recorder instance directly.
    #[cfg_attr(not(test), allow(dead_code))]
    pub fn record_account_update(
        &self,
        slot: Slot,
        pubkey: &solana_pubkey::Pubkey,
        account: &AccountSharedData,
        txn_signature: Option<Signature>,
        write_version: u64,
    ) {
        let update = OwnedAccountUpdate::capture(pubkey, account, write_version);
        self.record_owned_update(slot, txn_signature, update);
    }

    /// Records a pre-built owned update through the recorder mutex. Shared
    /// by the orphan direct path and the batched capture-merge path.
    fn record_owned_update(
        &self,
        slot: Slot,
        signature: Option<Signature>,
        update: OwnedAccountUpdate,
    ) {
        use std::sync::atomic::Ordering;
        let wait_start = std::time::Instant::now();
        let mut state = self.lock();
        let held_start = std::time::Instant::now();
        RECORDER_WAIT_US.fetch_add(
            held_start.duration_since(wait_start).as_micros() as u64,
            Ordering::Relaxed,
        );
        if !state.finished && slot >= state.slot_start {
            if slot > state.slot_end_inclusive {
                panic!(
                    "horizon: account update slot {slot} is outside recorder range {}..={}",
                    state.slot_start, state.slot_end_inclusive
                );
            }
            state.route_update(slot, signature, update);
        }
        RECORDER_HELD_US.fetch_add(held_start.elapsed().as_micros() as u64, Ordering::Relaxed);
    }

    /// Records a whole batch's worth of transaction-owned account updates,
    /// captured lock-free during execution (see [`begin_capture`]). Taken
    /// once per batch on the coordinator thread — off the hot path — so the
    /// recorder mutex sees per-entry frequency, not per-account-write.
    pub fn record_captured_updates(&self, captured: Vec<CapturedUpdate>) {
        if captured.is_empty() {
            return;
        }
        use std::sync::atomic::Ordering;
        let wait_start = std::time::Instant::now();
        let mut state = self.lock();
        let held_start = std::time::Instant::now();
        RECORDER_WAIT_US.fetch_add(
            held_start.duration_since(wait_start).as_micros() as u64,
            Ordering::Relaxed,
        );
        if !state.finished {
            for c in captured {
                if c.slot < state.slot_start {
                    continue;
                }
                if c.slot > state.slot_end_inclusive {
                    panic!(
                        "horizon: captured account update slot {} is outside recorder range {}..={}",
                        c.slot, state.slot_start, state.slot_end_inclusive
                    );
                }
                state.route_update(c.slot, c.signature, c.update);
            }
        }
        RECORDER_HELD_US.fetch_add(held_start.elapsed().as_micros() as u64, Ordering::Relaxed);
    }

    /// Records a verified, committed entry (replay thread, entry order).
    /// Ticks pass an empty `txs`.
    pub fn record_committed_entry(
        &self,
        slot: Slot,
        entry_index: usize,
        num_hashes: u64,
        txs: Vec<(VersionedTransaction, TransactionStatusMeta)>,
    ) {
        let mut state = self.lock();
        if state.finished || slot < state.slot_start {
            return;
        }
        if slot > state.slot_end_inclusive {
            panic!(
                "horizon: committed entry slot {slot} is outside recorder range {}..={}",
                state.slot_start, state.slot_end_inclusive
            );
        }
        state.emit_complete_below(slot);
        let assembly = state.assemblies.entry(slot).or_default();
        if assembly.entries.len() != entry_index {
            panic!(
                "horizon: entry discontinuity at slot {slot}: got entry {entry_index}, expected {} \
                 (mid-slot resume is not supported while recording an archive)",
                assembly.entries.len()
            );
        }
        assembly.entries.push(EntryRecord {
            num_hashes,
            tx_count: txs.len() as u32,
        });
        for (tx, meta) in txs {
            assembly.txs.push(CommittedTx { tx, meta });
        }
    }

    /// The live caller has frozen this bank and checked its hash against
    /// Blockstore. Emit without waiting for a write in the following slot.
    pub(super) fn emit_live_frozen(
        &self,
        slot: Slot,
        raw: std::ops::Range<u64>,
        archive_start: u64,
    ) -> Result<ArchiveStats, String> {
        let mut state = self.lock();
        if state.assemblies.len() != 1
            || state.block_metas.len() != 1
            || !state.block_metas.contains_key(&slot)
        {
            return Err(format!("expected exactly one live slot at {slot}"));
        }
        state
            .assemblies
            .get_mut(&slot)
            .ok_or_else(|| format!("missing live assembly for slot {slot}"))?
            .normalize_live_writes(raw, archive_start)
            .map_err(|error| format!("slot {slot}: {error}"))?;
        state.emit_complete_below(slot.checked_add(1).ok_or("live slot overflow")?);
        if state.last_emitted != Some(slot) {
            return Err(format!("live recorder did not emit slot {slot}"));
        }
        Ok(*state.writer.stats())
    }

    /// Emits everything still buffered (including trailing leader-skipped
    /// slots), finalizes the archive, and returns the writer stats.
    ///
    /// The caller must freeze the final replayed bank first so the last
    /// slot's post-transaction orphan updates have been recorded.
    pub fn finish(&self) -> Result<ArchiveStats, String> {
        self.finish_inner(None, false)
    }

    /// Close a predeclared segment only at its exact complete runtime
    /// checkpoint. The caller must drain producers and record freeze writes
    /// first. This cannot shorten a full-epoch writer or authorize a restart;
    /// native restore, checkpoint equality and admission remain separate gates.
    pub fn finish_checkpoint_segment(
        &self,
        checkpoint: &RuntimeStateCheckpoint,
    ) -> Result<ArchiveStats, String> {
        self.finish_inner(Some(checkpoint), false)
    }

    /// Close a private source at an earlier frozen block without filling the
    /// unexecuted suffix with skipped frames. Its original header/provenance
    /// remain unchanged, so this is deliberately NOT a complete archive.
    /// Producers must be drained, including freeze writes, with no buffered
    /// input beyond the checkpoint. Then re-encode through
    /// `reencode_closed_checkpoint_prefix` into a new private dense segment
    /// and independently validate it before binding any snapshot or resume.
    pub fn close_checkpoint_prefix_source(
        &self,
        checkpoint: &RuntimeStateCheckpoint,
    ) -> Result<ArchiveStats, String> {
        self.finish_inner(Some(checkpoint), true)
    }

    fn finish_inner(
        &self,
        checkpoint: Option<&RuntimeStateCheckpoint>,
        close_prefix_source: bool,
    ) -> Result<ArchiveStats, String> {
        let mut state = self.lock();
        if state.finished {
            return Err("horizon recorder already finished".to_string());
        }
        if let Some(checkpoint) = checkpoint {
            let boundary_matches = if close_prefix_source {
                checkpoint.slot >= state.slot_start && checkpoint.slot < state.slot_end_inclusive
            } else {
                checkpoint.slot == state.slot_end_inclusive
            };
            if !checkpoint.slot_complete || !boundary_matches {
                return Err(if close_prefix_source {
                    "checkpoint must complete a block inside the declared range"
                } else {
                    "checkpoint must complete the predeclared segment boundary"
                }
                .into());
            }
            if state.assemblies.keys().any(|slot| *slot > checkpoint.slot)
                || state.block_metas.keys().any(|slot| *slot > checkpoint.slot)
            {
                return Err("checkpoint segment contains buffered data beyond its boundary".into());
            }
        }
        state.emit_complete_below(Slot::MAX);
        if let Some(checkpoint) = checkpoint {
            if state.last_emitted != Some(checkpoint.slot)
                || state.last_emitted_blockhash != Some(checkpoint.last_blockhash)
            {
                return Err("recorded terminal block does not match the runtime checkpoint".into());
            }
        }
        if state.last_emitted.is_none() {
            return Err(format!(
                "horizon archive {}..={} contains no block from which to prove its initial PoH anchor",
                state.slot_start, state.slot_end_inclusive
            ));
        }
        // Trailing leader-skipped slots through the end of the range.
        let next = state
            .last_emitted
            .map(|s| s + 1)
            .unwrap_or(state.slot_start);
        let close_end = if close_prefix_source {
            checkpoint
                .expect("prefix closure requires a checkpoint")
                .slot
        } else {
            state.slot_end_inclusive
        };
        for slot in next..=close_end {
            state.check_gap_slot_skipped(slot);
            state.writer.write_skipped_slot(slot).map_err(|err| {
                format!("horizon: failed to write trailing skipped slot {slot}: {err}")
            })?;
        }
        state.finished = true;
        if !state.block_metas.is_empty() {
            let leftover: Vec<Slot> = state.block_metas.keys().copied().collect();
            return Err(format!(
                "horizon: {} block metadata record(s) were never emitted (slots {:?}…)",
                leftover.len(),
                &leftover[..leftover.len().min(8)]
            ));
        }
        // `finish` consumes the writer; swap in a placeholder writer is not
        // possible, so rebuild via take. The writer is moved out by value.
        let state = &mut *state;
        let writer = std::mem::replace(
            &mut state.writer,
            ArchiveWriter::new(
                RecorderSink {
                    inner: BufWriter::new(
                        File::create("/dev/null").map_err(|err| err.to_string())?,
                    ),
                    starting: None,
                },
                state.epoch,
                state.slot_start,
                1,
                ArchiveWriterConfig::default(),
            )
            .map_err(|err| err.to_string())?,
        );
        let (sink, stats) = writer
            .finish()
            .map_err(|err| format!("horizon: failed to finalize archive: {err}"))?;
        let file = sink
            .inner
            .into_inner()
            .map_err(|err| format!("horizon: failed to flush archive: {err}"))?;
        file.sync_all()
            .map_err(|err| format!("horizon: failed to sync archive: {err}"))?;
        state
            .archive_parent
            .sync_all()
            .map_err(|err| format!("horizon: failed to sync archive directory: {err}"))?;
        info!(
            "horizon {}: slots={} blocks={} txs={} tx_updates={} orphan_updates={} \
             epochs={} buckets={} bytes={} (payload {} uncompressed)",
            if close_prefix_source {
                "checkpoint source closed (incomplete declared range)"
            } else {
                "archive complete"
            },
            stats.slots,
            stats.blocks,
            stats.transactions,
            stats.account_updates,
            stats.orphan_account_updates,
            stats.epochs,
            stats.buckets,
            stats.bytes_written,
            stats.uncompressed_payload_bytes,
        );
        Ok(stats)
    }
}

impl RecorderState {
    /// Files one update into the right slot assembly: keyed by signature for
    /// transaction-owned writes, or pre/post-transaction orphan groups for
    /// runtime-direct writes (phase decided by whether the slot has seen its
    /// first committed transaction yet — matching the writer's wire order).
    fn route_update(
        &mut self,
        slot: Slot,
        signature: Option<Signature>,
        update: OwnedAccountUpdate,
    ) {
        self.emit_complete_below(slot);
        let assembly = self.assemblies.entry(slot).or_default();
        match signature {
            Some(sig) => assembly.tx_updates.entry(sig).or_default().push(update),
            None if assembly.txs.is_empty() => assembly.pre_orphans.push(update),
            None => assembly.post_orphans.push(update),
        }
    }

    /// Emits every buffered assembly with slot < `boundary`. Activity for
    /// `boundary` proves those slots' banks froze (their post-orphans are
    /// in), and stream order guarantees their input-side block metadata
    /// already arrived.
    fn emit_complete_below(&mut self, boundary: Slot) {
        while let Some((&slot, _)) = self.assemblies.first_key_value() {
            if slot >= boundary {
                break;
            }
            let assembly = self.assemblies.remove(&slot).expect("assembly present");
            self.emit_slot(slot, assembly);
        }
    }

    /// Requires a decoded parent link before recording a leader-skipped slot.
    /// Either historical index may be wrong, so neither can certify absence.
    fn check_gap_slot_skipped(&self, slot: Slot) {
        if self.chain_confirmed_skipped.contains(&slot) {
            return;
        }
        panic!(
            "horizon: slot {slot} has no decoded parent-link proof of being skipped \
             (index hint: {:?}); refusing to record it as leader-skipped",
            self.presence.state(slot)
        );
    }

    fn emit_slot(&mut self, slot: Slot, mut assembly: SlotAssembly) {
        let buffered_meta = self.block_metas.get(&slot).unwrap_or_else(|| {
            panic!("horizon: no block metadata buffered for replayed slot {slot}")
        });
        if self.last_emitted.is_none()
            && slot > 0
            && buffered_meta.parent_blockhash == Hash::default()
        {
            panic!("horizon: first non-genesis block {slot} has a zero parent blockhash");
        }
        if let Some(previous_slot) = self.last_emitted {
            if buffered_meta.parent_slot != previous_slot {
                panic!(
                    "horizon: block {slot} names parent {}, expected previously emitted block {previous_slot}",
                    buffered_meta.parent_slot
                );
            }
            let previous_blockhash = self
                .last_emitted_blockhash
                .expect("emitted slot must retain its blockhash");
            if buffered_meta.parent_blockhash != previous_blockhash {
                panic!(
                    "horizon: block {slot} parent blockhash {} does not match block {previous_slot} hash {previous_blockhash}",
                    buffered_meta.parent_blockhash
                );
            }
        } else if let Some((expected_parent_slot, expected_parent_hash)) =
            self.expected_initial_parent
        {
            if buffered_meta.parent_slot != expected_parent_slot {
                panic!(
                    "horizon: first block {slot} names parent {}, expected bootstrap parent {expected_parent_slot}",
                    buffered_meta.parent_slot
                );
            }
            if buffered_meta.parent_blockhash != expected_parent_hash {
                panic!(
                    "horizon: first block {slot} parent blockhash {} does not match bootstrap parent {expected_parent_slot} hash {expected_parent_hash}",
                    buffered_meta.parent_blockhash
                );
            }
        } else if slot == 0 {
            if buffered_meta.parent_slot != 0 {
                panic!(
                    "horizon: genesis block names parent {}, expected 0",
                    buffered_meta.parent_slot
                );
            }
        } else if buffered_meta.parent_slot >= self.slot_start {
            panic!(
                "horizon: first emitted block {slot} requires unrecorded in-range parent {}",
                buffered_meta.parent_slot
            );
        }

        // A segment may begin with skipped slots. Their PoH value is unchanged,
        // so the first real block's parent blockhash is also the anchor for the
        // archive's declared start. Persist it before staging any leading gap;
        // otherwise a standalone segment silently gets an all-zero anchor and
        // cannot participate in a strict cross-runtime merge.
        if self.last_emitted.is_none() {
            let initial_poh_anchor = self
                .block_metas
                .get(&slot)
                .unwrap_or_else(|| {
                    panic!("horizon: no block metadata buffered for replayed slot {slot}")
                })
                .parent_blockhash;
            self.writer
                .preserve_initial_poh_anchor(self.slot_start, initial_poh_anchor)
                .unwrap_or_else(|err| {
                    panic!(
                        "horizon: failed to preserve initial PoH anchor for {} at first block {slot}: {err}",
                        self.slot_start
                    )
                });
        }
        // Leader-skipped frames for the gap since the previous block.
        let next = self
            .last_emitted
            .map(|s| s + 1)
            .unwrap_or(self.first_unwritten);
        for gap_slot in next..slot {
            self.check_gap_slot_skipped(gap_slot);
            self.writer
                .write_skipped_slot(gap_slot)
                .unwrap_or_else(|err| {
                    panic!("horizon: failed to write skipped slot {gap_slot}: {err}")
                });
        }

        let block_meta = self.block_metas.remove(&slot).unwrap_or_else(|| {
            panic!("horizon: no block metadata buffered for replayed slot {slot}")
        });

        self.writer
            .begin_slot(slot)
            .unwrap_or_else(|err| panic!("horizon: begin_slot({slot}) failed: {err}"));

        // The epoch notification rides the epoch's first block frame.
        if !self.epoch_meta_written {
            let em = &mut self.epoch_scratch;
            em.clear();
            em.epoch = self.epoch;
            em.start_slot = self.slot_start;
            em.slot_count = self.slot_end_inclusive - self.slot_start + 1;
            em.first_block_slot = slot;
            em.num_reward_partitions = block_meta.num_partitions;
            self.writer
                .write_epoch_meta(em)
                .unwrap_or_else(|err| panic!("horizon: write_epoch_meta failed: {err}"));
            self.epoch_meta_written = true;
        }

        for update in &assembly.pre_orphans {
            self.writer
                .write_orphan_update(&update.as_view())
                .unwrap_or_else(|err| {
                    panic!("horizon: pre-orphan update failed at slot {slot}: {err}")
                });
        }

        for (tx_index, committed) in assembly.txs.iter().enumerate() {
            let scratch = &mut self.tx_scratch;
            convert::populate_transaction(scratch, &committed.tx, &committed.meta).unwrap_or_else(
                |err| {
                    panic!(
                        "horizon: transaction conversion failed at slot {slot} index {tx_index} \
                         sig {:?}: {err}",
                        committed.tx.signatures.first()
                    )
                },
            );
            let sig = committed.tx.signatures.first().unwrap_or_else(|| {
                panic!("horizon: transaction without signature at slot {slot} index {tx_index}")
            });
            if let Some(updates) = assembly.tx_updates.remove(sig) {
                for update in &updates {
                    scratch
                        .push_account_update(&update.as_view())
                        .unwrap_or_else(|err| {
                            panic!(
                                "horizon: account update overflow at slot {slot} sig {sig}: {err}"
                            )
                        });
                }
            }
            self.writer
                .write_transaction(scratch)
                .unwrap_or_else(|err| {
                    panic!(
                        "horizon: write_transaction failed at slot {slot} index {tx_index}: {err}"
                    )
                });
        }

        if !assembly.tx_updates.is_empty() {
            let stray: Vec<String> = assembly
                .tx_updates
                .keys()
                .take(4)
                .map(|sig| sig.to_string())
                .collect();
            panic!(
                "horizon: {} account update group(s) at slot {slot} reference transactions that \
                 were never committed (e.g. {stray:?})",
                assembly.tx_updates.len()
            );
        }

        for update in &assembly.post_orphans {
            self.writer
                .write_orphan_update(&update.as_view())
                .unwrap_or_else(|err| {
                    panic!("horizon: post-orphan update failed at slot {slot}: {err}")
                });
        }

        let meta = &mut self.meta_scratch;
        meta.clear();
        meta.slot = slot;
        meta.parent_slot = block_meta.parent_slot;
        meta.parent_blockhash = block_meta.parent_blockhash;
        meta.blockhash = block_meta.blockhash;
        meta.block_time = block_meta.block_time;
        meta.block_height = block_meta.block_height;
        meta.executed_transaction_count = block_meta.executed_transaction_count;
        meta.entry_count = block_meta.entry_count;
        meta.num_partitions = block_meta.num_partitions;
        for (pubkey, info) in &block_meta.rewards {
            meta.rewards
                .try_push(convert::reward_from_info(*pubkey, info))
                .unwrap_or_else(|_| {
                    panic!(
                        "horizon: block rewards overflow at slot {slot} ({} rewards)",
                        block_meta.rewards.len()
                    )
                });
        }

        self.writer
            .end_slot(meta, &assembly.entries)
            .unwrap_or_else(|err| panic!("horizon: end_slot({slot}) failed: {err}"));
        // Mirror the running file size into a lock-free atomic so the
        // progress thread can read it without contending the recorder mutex.
        // `bytes_written` steps up as buckets flush (every ~128 slots).
        ARCHIVE_BYTES_WRITTEN.store(
            self.writer.stats().bytes_written,
            std::sync::atomic::Ordering::Relaxed,
        );
        self.last_emitted = Some(slot);
        self.last_emitted_blockhash = Some(block_meta.blockhash);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use jetstreamer_horizon::archive::{ArchiveReader, BlockNotification, SlotVisitor};
    use solana_account::Account;
    use solana_pubkey::Pubkey;

    fn presence_map(start: Slot, states: &[SlotPresenceState]) -> std::sync::Arc<SlotPresenceMap> {
        let end_inclusive = start + states.len() as u64 - 1;
        let mut next_present_after = vec![None; states.len()];
        let mut next: Option<Slot> = None;
        for (i, state) in states.iter().enumerate().rev() {
            next_present_after[i] = next;
            if *state == SlotPresenceState::Present {
                next = Some(start + i as u64);
            }
        }
        std::sync::Arc::new(SlotPresenceMap {
            start,
            end_inclusive,
            states: states.to_vec(),
            next_present_after,
        })
    }

    fn pk(byte: u8) -> Pubkey {
        Pubkey::new_from_array([byte; 32])
    }

    fn account(lamports: u64, data: &[u8], owner: u8) -> AccountSharedData {
        AccountSharedData::from(Account {
            lamports,
            data: data.to_vec(),
            owner: pk(owner),
            executable: false,
            rent_epoch: u64::MAX,
        })
    }

    fn legacy_tx(sig_byte: u8, key: u8) -> (VersionedTransaction, TransactionStatusMeta) {
        let tx = VersionedTransaction {
            signatures: vec![Signature::from([sig_byte; 64])],
            message: solana_message::VersionedMessage::Legacy(solana_message::legacy::Message {
                header: solana_message::MessageHeader {
                    num_required_signatures: 1,
                    ..Default::default()
                },
                account_keys: vec![pk(key)],
                recent_blockhash: solana_hash::Hash::new_unique(),
                instructions: vec![],
            }),
        };
        let meta = TransactionStatusMeta {
            fee: 5_000 + sig_byte as u64,
            pre_balances: vec![100],
            post_balances: vec![90],
            ..Default::default()
        };
        (tx, meta)
    }

    #[test]
    fn live_versions_follow_wire_order_across_parallel_batches_and_freeze() {
        let mut slot = SlotAssembly::default();
        let update = |key, raw| OwnedAccountUpdate::capture(&pk(key), &account(50, &[], 9), raw);
        slot.pre_orphans.push(update(1, 90));
        let mut signatures = vec![];
        // Two independent batches committed in reverse order. The third
        // transaction and freeze write touch the first account again.
        for (i, (key, raw)) in [(1, 92), (2, 91), (1, 93)].into_iter().enumerate() {
            let (tx, meta) = legacy_tx(i as u8 + 1, key);
            let sig = tx.signatures[0];
            signatures.push(sig);
            slot.txs.push(CommittedTx { tx, meta });
            slot.tx_updates.insert(sig, vec![update(key, raw)]);
        }
        slot.post_orphans.push(update(1, 94));
        slot.normalize_live_writes(90..95, 301).unwrap();
        assert_eq!(slot.pre_orphans[0].write_version, 301);
        for (i, sig) in signatures.iter().enumerate() {
            assert_eq!(slot.tx_updates[sig][0].write_version, 302 + i as u64);
        }
        assert_eq!(slot.post_orphans[0].write_version, 305);
    }

    #[test]
    fn live_versions_reject_missing_duplicate_or_reversed_notifications() {
        let mut slot = SlotAssembly::default();
        let update = |key, raw| OwnedAccountUpdate::capture(&pk(key), &account(50, &[], 9), raw);
        slot.pre_orphans.push(update(1, 11));
        assert!(slot.normalize_live_writes(11..13, 0).is_err());
        assert!(slot.normalize_live_writes(10..11, 0).is_err());
        assert!(slot.normalize_live_writes(11..12, u64::MAX).is_err());
        slot.post_orphans.push(update(2, 11));
        assert!(slot.normalize_live_writes(11..13, 0).is_err());
        slot.post_orphans[0] = update(1, 10);
        assert!(slot.normalize_live_writes(10..12, 0).is_err());
        assert_eq!(slot.pre_orphans[0].write_version, 11);
        slot.post_orphans.clear();
        slot.tx_updates
            .insert(Signature::default(), vec![update(1, 12)]);
        assert!(slot.normalize_live_writes(11..13, 0).is_err());
        assert!(
            SlotAssembly::default()
                .normalize_live_writes(98..98, 10)
                .is_ok()
        );
    }

    /// (slot, blockhash, n_rewards, pre write_versions, post
    /// write_versions, entries as (num_hashes, tx_count)).
    type BlockSnapshot = (Slot, Hash, usize, Vec<u64>, Vec<u64>, Vec<(u64, u32)>);
    /// (slot, tx_index, sig, fee, updates as (pubkey, write_version, data)).
    type TxSnapshot = (Slot, u32, Signature, u64, Vec<(Address, u64, Vec<u8>)>);

    #[derive(Default)]
    struct Collected {
        epochs: Vec<(u64, u64, u64, Option<u64>)>, // (epoch, first_block_slot, slot_count, partitions)
        skipped: Vec<Slot>,
        blocks: Vec<BlockSnapshot>,
        txs: Vec<TxSnapshot>,
    }

    impl SlotVisitor for Collected {
        fn on_epoch(&mut self, meta: &EpochMeta) {
            self.epochs.push((
                meta.epoch,
                meta.first_block_slot,
                meta.slot_count,
                meta.num_reward_partitions,
            ));
        }

        fn on_transaction(&mut self, slot: Slot, tx_index: u32, tx: &Transaction) {
            let updates = tx
                .iter_account_updates()
                .map(|(m, d)| (m.pubkey, m.write_version, d.to_vec()))
                .collect();
            self.txs
                .push((slot, tx_index, tx.signatures[0], tx.fee, updates));
        }

        fn on_block(&mut self, notification: &BlockNotification, entries: &[EntryRecord]) {
            match notification {
                BlockNotification::Skipped(s) => self.skipped.push(s.slot),
                BlockNotification::Block(meta) => self.blocks.push((
                    meta.slot,
                    meta.blockhash,
                    meta.rewards.len(),
                    meta.pre_updates
                        .iter()
                        .map(|(m, _)| m.write_version)
                        .collect(),
                    meta.post_updates
                        .iter()
                        .map(|(m, _)| m.write_version)
                        .collect(),
                    entries.iter().map(|e| (e.num_hashes, e.tx_count)).collect(),
                )),
            }
        }
    }

    /// Reproduce the producer's conversion at slot 115114667, transaction 1777.
    /// The single-entry frame isolates its signed transaction from the rest of the block.
    #[test]
    fn epoch266_recorder_roundtrips_signed_200_instruction_transaction() {
        std::thread::Builder::new()
            .stack_size(128 * 1024 * 1024)
            .spawn(epoch266_signed_transaction_body)
            .unwrap()
            .join()
            .unwrap();
    }

    fn epoch266_signed_transaction_body() {
        use base64::Engine;
        use bincode::Options;
        use jetstreamer_horizon::transactions::VersionedMessage as ArchiveMessage;
        use sha2::{Digest, Sha256};
        use solana_message::compiled_instruction::CompiledInstruction;
        use solana_message::{MessageHeader, VersionedMessage, legacy::Message};

        const SLOT: u64 = 115_114_667;
        const SIGNATURE: &str = "4n1v68ajJr8DyLE9bhCpRYxaaTTuoG4HPZWKp7XcR8qTARrPX6sA4MNTjxxmytgKk5VQJYV6G8Md3vuyxPdVoU4U";
        let response: serde_json::Value = serde_json::from_slice(include_bytes!(
            "../tests/fixtures/epoch266-slot115114667-transaction.json"
        ))
        .unwrap();
        let result = &response["result"];
        assert_eq!(result["slot"], SLOT);
        assert_eq!(result["transactionIndex"], 1777);
        assert_eq!(result["version"], "legacy");
        assert_eq!(result["transaction"][1], "base64");
        let wire = base64::engine::general_purpose::STANDARD
            .decode(result["transaction"][0].as_str().unwrap())
            .unwrap();
        assert_eq!(wire.len(), 967);
        assert_eq!(
            format!("{:x}", Sha256::digest(&wire)),
            "c45dcfa8d8c40c02018eaea06e0d7f8eac4fca655dc272169625ea77f8ab13a0"
        );
        let original: VersionedTransaction = bincode::DefaultOptions::new()
            .with_fixint_encoding()
            .reject_trailing_bytes()
            .deserialize(&wire)
            .unwrap();
        original.sanitize().unwrap();
        original.verify_and_hash_message().unwrap();
        assert_eq!(original.signatures.len(), 1);
        assert_eq!(original.signatures[0].to_string(), SIGNATURE);
        assert_eq!(
            format!("{:x}", Sha256::digest(original.message.serialize())),
            "fe2010cd1eb2b277c8c4d95aeb11cb031835d3d107b50075b54b4dea3163b051"
        );
        assert_eq!(original.message.instructions().len(), 200);

        let meta = &result["meta"];
        assert_eq!(meta["err"], serde_json::Value::Null);
        assert_eq!(meta["status"], serde_json::json!({"Ok": null}));
        for field in [
            "innerInstructions",
            "preTokenBalances",
            "postTokenBalances",
            "rewards",
        ] {
            assert_eq!(meta[field], serde_json::json!([]), "{field}");
        }
        assert_eq!(
            meta["loadedAddresses"],
            serde_json::json!({"writable": [], "readonly": []})
        );
        let original_meta = TransactionStatusMeta {
            status: Ok(()),
            fee: meta["fee"].as_u64().unwrap(),
            pre_balances: serde_json::from_value(meta["preBalances"].clone()).unwrap(),
            post_balances: serde_json::from_value(meta["postBalances"].clone()).unwrap(),
            inner_instructions: Some(vec![]),
            log_messages: Some(serde_json::from_value(meta["logMessages"].clone()).unwrap()),
            pre_token_balances: Some(vec![]),
            post_token_balances: Some(vec![]),
            rewards: Some(vec![]),
            ..Default::default()
        };

        struct Readback<'a> {
            wire: &'a [u8],
            meta: &'a TransactionStatusMeta,
            seen: bool,
        }
        impl SlotVisitor for Readback<'_> {
            fn on_transaction(&mut self, slot: Slot, index: u32, archive: &Transaction) {
                assert_eq!((slot, index), (SLOT, 0));
                assert!(!self.seen);
                assert!(archive.status.is_ok());
                assert_eq!(archive.fee, self.meta.fee);
                assert_eq!(
                    archive.pre_balances.as_slice(),
                    self.meta.pre_balances.as_slice()
                );
                assert_eq!(
                    archive.post_balances.as_slice(),
                    self.meta.post_balances.as_slice()
                );
                let logs = self.meta.log_messages.as_ref().unwrap();
                assert_eq!(logs.len(), 146);
                assert!(
                    archive
                        .log_messages
                        .as_ref()
                        .unwrap()
                        .iter()
                        .eq(logs.iter().map(|line| line.as_bytes()))
                );
                let ArchiveMessage::Legacy(message) = &archive.message else {
                    panic!("epoch 266 fixture lost its legacy message");
                };
                assert_eq!(message.instructions.len(), 200);
                // Rebuild solely from the decoded archive. Matching the entire signed
                // packet covers the header, account-key ordering, all instruction
                // program indices, account indices and data, and the original signature.
                let rebuilt = VersionedTransaction {
                    signatures: archive.signatures.as_slice().to_vec(),
                    message: VersionedMessage::Legacy(Message {
                        header: MessageHeader {
                            num_required_signatures: message.header.num_required_signatures,
                            num_readonly_signed_accounts: message
                                .header
                                .num_readonly_signed_accounts,
                            num_readonly_unsigned_accounts: message
                                .header
                                .num_readonly_unsigned_accounts,
                        },
                        account_keys: message
                            .account_keys
                            .iter()
                            .map(|key| Pubkey::new_from_array(key.to_bytes()))
                            .collect(),
                        recent_blockhash: Hash::new_from_array(message.recent_blockhash.to_bytes()),
                        instructions: message
                            .instructions
                            .iter()
                            .map(|ix| CompiledInstruction {
                                program_id_index: ix.program_id_index,
                                accounts: ix.accounts.to_vec(),
                                data: ix.data.to_vec(),
                            })
                            .collect(),
                    }),
                };
                rebuilt.verify_and_hash_message().unwrap();
                assert_eq!(bincode::serialize(&rebuilt).unwrap(), self.wire);
                self.seen = true;
            }
        }

        let directory = tempfile::tempdir().unwrap();
        let path = directory.path().join("private.jet");
        let recorder = HorizonRecorder::create(
            &path,
            266,
            SLOT,
            1,
            presence_map(SLOT, &[SlotPresenceState::Present]),
            None,
            None,
        )
        .unwrap();
        recorder.record_block_meta(
            SLOT,
            SLOT - 1,
            &Hash::new_unique().to_string(),
            &Hash::new_unique().to_string(),
            &KeyedRewardsAndNumPartitions {
                keyed_rewards: vec![],
                num_partitions: None,
            },
            None,
            None,
            1,
            1,
        );
        recorder.record_committed_entry(SLOT, 0, 1, vec![(original, original_meta.clone())]);
        let stats = recorder.finish().unwrap();
        assert_eq!((stats.slots, stats.blocks, stats.transactions), (1, 1, 1));
        let mut reader =
            ArchiveReader::open(std::io::BufReader::new(File::open(path).unwrap())).unwrap();
        let mut check = Readback {
            wire: &wire,
            meta: &original_meta,
            seen: false,
        };
        assert_eq!(reader.read_slots(SLOT, 1, &mut check).unwrap(), 1);
        assert!(check.seen);
    }

    /// Drives the recorder through a realistic two-block scenario (in true
    /// replay event order) and verifies the archive reads back exactly.
    #[test]
    fn recorder_end_to_end() {
        std::thread::Builder::new()
            .stack_size(128 * 1024 * 1024)
            .spawn(recorder_end_to_end_body)
            .expect("spawn test thread")
            .join()
            .expect("join test thread");
    }

    #[cfg(original_entry_replay)]
    #[test]
    fn original_count_binding_handles_both_metadata_orders_without_changing_transactions() {
        let presence = presence_map(
            100,
            &[SlotPresenceState::Present, SlotPresenceState::Present],
        );
        let directory = tempfile::tempdir().unwrap();
        let recorder = HorizonRecorder::create(
            &directory.path().join("private.jet"),
            1,
            100,
            2,
            presence,
            None,
            None,
        )
        .unwrap();
        let parent = Hash::new_unique().to_string();
        let final_hash = Hash::new_unique().to_string();
        let rewards = KeyedRewardsAndNumPartitions {
            keyed_rewards: vec![],
            num_partitions: None,
        };
        recorder.record_block_meta(
            100,
            99,
            &parent,
            &final_hash,
            &rewards,
            Some(123),
            Some(456),
            2,
            1,
        );
        recorder.record_original_entry_count(100, 4).unwrap();
        recorder.record_block_meta(
            100,
            99,
            &parent,
            &final_hash,
            &rewards,
            Some(123),
            Some(456),
            2,
            1,
        );
        recorder.record_original_entry_count(101, 8).unwrap();
        recorder.record_block_meta(
            101,
            100,
            &final_hash,
            &parent,
            &rewards,
            Some(124),
            Some(457),
            3,
            2,
        );
        {
            let state = recorder.lock();
            assert_eq!(state.block_metas[&100].entry_count, 4);
            assert_eq!(state.block_metas[&100].executed_transaction_count, 2);
            assert_eq!(state.block_metas[&100].block_time, Some(123));
            assert_eq!(state.block_metas[&101].entry_count, 8);
            assert_eq!(state.block_metas[&101].executed_transaction_count, 3);
        }
        assert!(recorder.record_original_entry_count(100, 5).is_err());
        assert!(recorder.record_original_entry_count(102, 4).is_err());
        recorder.record_original_entry_count(99, 4).unwrap(); // Unrecorded warmup.
        recorder.lock().last_emitted = Some(100);
        assert!(recorder.record_original_entry_count(100, 4).is_err());
    }

    fn recorder_end_to_end_body() {
        // Slots 100..=109: blocks at 100 and 105, everything else
        // leader-skipped.
        let mut states = vec![SlotPresenceState::Missing; 10];
        states[0] = SlotPresenceState::Present;
        states[5] = SlotPresenceState::Present;
        let presence = presence_map(100, &states);

        let dir = tempfile::tempdir().expect("tempdir");
        let path = dir.path().join("test.jet");
        let recorder = HorizonRecorder::create(&path, 42, 100, 10, presence, None, None)
            .expect("create recorder");
        {
            let mut state = recorder.lock();
            state.chain_confirmed_skipped.extend(101..105);
            state.chain_confirmed_skipped.extend(106..110);
        }

        let poh_anchor = solana_hash::Hash::new_unique();
        let bh_100 = solana_hash::Hash::new_unique();
        let bh_105 = solana_hash::Hash::new_unique();
        let (tx1, meta1) = legacy_tx(0xA1, 1);
        let (tx2, meta2) = legacy_tx(0xA2, 2);
        let (tx3, meta3) = legacy_tx(0xB1, 3);
        let sig1 = tx1.signatures[0];
        let sig2 = tx2.signatures[0];
        let sig3 = tx3.signatures[0];

        // --- input side: block metadata arrives ahead of replay ---
        recorder.record_block_meta(
            100,
            99,
            &poh_anchor.to_string(),
            &bh_100.to_string(),
            &KeyedRewardsAndNumPartitions {
                keyed_rewards: vec![(
                    pk(9),
                    solana_reward_info::RewardInfo {
                        reward_type: solana_reward_info::RewardType::Voting,
                        lamports: 10,
                        post_balance: 100,
                        commission: Some(5),
                    },
                )],
                num_partitions: Some(7),
            },
            Some(111),
            Some(50),
            2,
            2,
        );

        // --- replay side, slot 100 ---
        // Bank creation: slot-start orphan (sysvar rewrite).
        recorder.record_account_update(100, &pk(10), &account(1, b"sysvar", 20), None, 1);
        // Entry 0: tick.
        recorder.record_committed_entry(100, 0, 8, Vec::new());
        // Entry 1: two transactions; their stores arrive during execution.
        recorder.record_account_update(100, &pk(1), &account(90, b"alpha", 21), Some(sig1), 2);
        recorder.record_account_update(100, &pk(2), &account(80, b"beta", 21), Some(sig2), 3);
        recorder.record_committed_entry(100, 1, 4, vec![(tx1, meta1), (tx2, meta2)]);
        // Freeze of slot 100 (during slot 105's bank creation): slot-end orphan.
        recorder.record_account_update(100, &pk(11), &account(7, b"fees", 20), None, 4);

        // --- input side: slot 105 block metadata ---
        recorder.record_block_meta(
            105,
            100,
            &bh_100.to_string(),
            &bh_105.to_string(),
            &KeyedRewardsAndNumPartitions {
                keyed_rewards: vec![],
                num_partitions: None,
            },
            Some(222),
            Some(51),
            1,
            1,
        );

        // --- replay side, slot 105 (pre-orphan triggers emit of slot 100) ---
        recorder.record_account_update(105, &pk(10), &account(2, b"sysvar2", 20), None, 5);
        recorder.record_account_update(105, &pk(3), &account(70, b"gamma", 21), Some(sig3), 6);
        recorder.record_committed_entry(105, 0, 9, vec![(tx3, meta3)]);
        // Final freeze (driven by `freeze_latest_bank` in the real flow).
        recorder.record_account_update(105, &pk(11), &account(8, b"fees2", 20), None, 7);

        let stats = recorder.finish().expect("finish");
        assert_eq!(stats.slots, 10);
        assert_eq!(stats.blocks, 2);
        assert_eq!(stats.transactions, 3);
        assert_eq!(stats.account_updates, 3);
        assert_eq!(stats.orphan_account_updates, 4);
        assert_eq!(stats.epochs, 1);

        // --- read back and verify ---
        let bytes = std::fs::read(&path).expect("read archive");
        let mut reader = ArchiveReader::open(std::io::Cursor::new(bytes)).expect("open archive");
        reader.verify_chain = true;
        let mut collected = Collected::default();
        let visited = reader.read_slots(100, 64, &mut collected).expect("read");
        assert_eq!(visited, 10);

        assert_eq!(collected.epochs, vec![(42, 100, 10, Some(7))]);
        assert_eq!(
            collected.skipped,
            vec![101, 102, 103, 104, 106, 107, 108, 109]
        );

        assert_eq!(collected.blocks.len(), 2);
        let (slot, blockhash, n_rewards, pre, post, entries) = &collected.blocks[0];
        assert_eq!(*slot, 100);
        assert_eq!(*blockhash, bh_100);
        assert_eq!(*n_rewards, 1);
        assert_eq!(pre, &[1]);
        assert_eq!(post, &[4]);
        assert_eq!(entries, &[(8, 0), (4, 2)]);
        let (slot, blockhash, n_rewards, pre, post, entries) = &collected.blocks[1];
        assert_eq!(*slot, 105);
        assert_eq!(*blockhash, bh_105);
        assert_eq!(*n_rewards, 0);
        assert_eq!(pre, &[5]);
        assert_eq!(post, &[7]);
        assert_eq!(entries, &[(9, 1)]);

        assert_eq!(collected.txs.len(), 3);
        let (slot, tx_index, sig, fee, updates) = &collected.txs[0];
        assert_eq!((*slot, *tx_index, *sig, *fee), (100, 0, sig1, 5_000 + 0xA1));
        assert_eq!(
            updates,
            &[(Address::new_from_array([1; 32]), 2, b"alpha".to_vec())]
        );
        let (slot, tx_index, sig, _, updates) = &collected.txs[1];
        assert_eq!((*slot, *tx_index, *sig), (100, 1, sig2));
        assert_eq!(updates[0].2, b"beta".to_vec());
        let (slot, tx_index, sig, _, updates) = &collected.txs[2];
        assert_eq!((*slot, *tx_index, *sig), (105, 0, sig3));
        assert_eq!(updates[0].2, b"gamma".to_vec());
    }

    #[test]
    fn ignores_warmup_events_before_the_declared_output_range() {
        let presence = presence_map(100, &[SlotPresenceState::Present]);
        let dir = tempfile::tempdir().expect("tempdir");
        let path = dir.path().join("warmup.jet");
        let recorder = HorizonRecorder::create(&path, 1, 100, 1, presence, None, None)
            .expect("create recorder");

        // A qualification may replay earlier state to reach the output range.
        // Even malformed metadata from that warm-up must not enter this file.
        recorder.record_block_meta(
            99,
            98,
            "not-a-hash",
            "not-a-hash",
            &KeyedRewardsAndNumPartitions {
                keyed_rewards: vec![],
                num_partitions: None,
            },
            None,
            None,
            0,
            1,
        );
        recorder.record_account_update(99, &pk(1), &account(1, b"warmup", 2), None, 1);
        recorder.record_committed_entry(99, 0, 1, Vec::new());

        let anchor = Hash::new_unique();
        let blockhash = Hash::new_unique();
        recorder.record_block_meta(
            100,
            99,
            &anchor.to_string(),
            &blockhash.to_string(),
            &KeyedRewardsAndNumPartitions {
                keyed_rewards: vec![],
                num_partitions: None,
            },
            None,
            None,
            0,
            1,
        );
        recorder.record_committed_entry(100, 0, 1, Vec::new());
        let stats = recorder.finish().expect("finish");
        assert_eq!(stats.slots, 1);
        assert_eq!(stats.blocks, 1);
        assert_eq!(stats.account_updates, 0);

        let bytes = std::fs::read(path).expect("read archive");
        let mut reader = ArchiveReader::open(std::io::Cursor::new(bytes)).expect("open archive");
        reader.verify_chain = true;
        let mut collected = Collected::default();
        assert_eq!(reader.read_slots(100, 1, &mut collected).expect("read"), 1);
        assert_eq!(collected.blocks.len(), 1);
        assert_eq!(collected.blocks[0].0, 100);
    }

    #[test]
    fn checkpoint_segment_requires_exact_frozen_terminal_and_keeps_declared_extent() {
        use jetstreamer_horizon::archive::AccountsHashKind;
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("segment.jet");
        let recorder = HorizonRecorder::create(
            &path,
            1,
            100,
            1,
            presence_map(100, &[SlotPresenceState::Present]),
            None,
            None,
        )
        .unwrap();
        let anchor = Hash::new_unique();
        let (tx, tx_meta) = legacy_tx(0x37, 1);
        let terminal = solana_entry::entry::next_hash(&anchor, 1, std::slice::from_ref(&tx));
        recorder.record_block_meta(
            100,
            99,
            &anchor.to_string(),
            &terminal.to_string(),
            &KeyedRewardsAndNumPartitions {
                keyed_rewards: vec![],
                num_partitions: None,
            },
            None,
            None,
            1,
            1,
        );
        recorder.record_committed_entry(100, 0, 1, vec![(tx, tx_meta)]);
        // A genuine post-freeze orphan must survive checkpoint closure.
        recorder.record_account_update(100, &pk(1), &account(5, b"freeze", 2), None, 10);
        let checkpoint = RuntimeStateCheckpoint {
            slot: 100,
            bank_hash: Hash::new_unique(),
            accounts_hash_kind: AccountsHashKind::LegacyAccountsHash,
            accounts_hash: Hash::new_unique(),
            last_blockhash: terminal,
            capitalization: 5,
            transaction_count: 1,
            tick_height: 1,
            slot_complete: true,
            next_write_version: 11,
        };
        for invalid in [
            RuntimeStateCheckpoint {
                slot: 99,
                ..checkpoint
            },
            RuntimeStateCheckpoint {
                slot: 101,
                ..checkpoint
            },
            RuntimeStateCheckpoint {
                slot_complete: false,
                ..checkpoint
            },
            RuntimeStateCheckpoint {
                last_blockhash: Hash::new_unique(),
                ..checkpoint
            },
        ] {
            assert!(recorder.finish_checkpoint_segment(&invalid).is_err());
        }
        let stats = recorder.finish_checkpoint_segment(&checkpoint).unwrap();
        assert_eq!(stats.slots, 1);
        assert!(recorder.finish_checkpoint_segment(&checkpoint).is_err());
        let mut reader = ArchiveReader::open(File::open(path).unwrap()).unwrap();
        assert_eq!(
            (reader.header().slot_start, reader.header().slot_count),
            (100, 1)
        );
        assert!(reader.has_complete_slot_coverage().unwrap());
        reader.verify_chain = true;
        let mut collected = Collected::default();
        assert_eq!(reader.read_slots(100, 1, &mut collected).unwrap(), 1);
        assert_eq!(collected.blocks[0].1, terminal);
        assert_eq!(collected.blocks[0].4, vec![10]);
    }

    #[test]
    fn checkpoint_prefix_source_never_fabricates_unexecuted_suffix_or_discards_buffered_input() {
        use jetstreamer_horizon::archive::AccountsHashKind;
        for buffered_future in 0..3 {
            let dir = tempfile::tempdir().unwrap();
            let path = dir.path().join("private-closed-source.jet");
            let recorder = HorizonRecorder::create(
                &path,
                1,
                100,
                3,
                presence_map(100, &[SlotPresenceState::Present; 3]),
                None,
                None,
            )
            .unwrap();
            let anchor = Hash::new_unique();
            let (tx, tx_meta) = legacy_tx(0x38, 1);
            let terminal = solana_entry::entry::next_hash(&anchor, 1, std::slice::from_ref(&tx));
            let rewards = KeyedRewardsAndNumPartitions {
                keyed_rewards: vec![],
                num_partitions: None,
            };
            recorder.record_block_meta(
                100,
                99,
                &anchor.to_string(),
                &terminal.to_string(),
                &rewards,
                None,
                None,
                1,
                1,
            );
            recorder.record_committed_entry(100, 0, 1, vec![(tx, tx_meta)]);
            recorder.record_account_update(100, &pk(1), &account(5, b"freeze", 2), None, 10);
            let checkpoint = RuntimeStateCheckpoint {
                slot: 100,
                bank_hash: Hash::new_unique(),
                accounts_hash_kind: AccountsHashKind::LegacyAccountsHash,
                accounts_hash: Hash::new_unique(),
                last_blockhash: terminal,
                capitalization: 5,
                transaction_count: 1,
                tick_height: 1,
                slot_complete: true,
                next_write_version: 11,
            };
            // The ordinary API still refuses the earlier checkpoint.
            assert!(recorder.finish_checkpoint_segment(&checkpoint).is_err());
            for invalid in [
                RuntimeStateCheckpoint {
                    slot: 99,
                    ..checkpoint
                },
                RuntimeStateCheckpoint {
                    slot: 102,
                    ..checkpoint
                },
                RuntimeStateCheckpoint {
                    slot_complete: false,
                    ..checkpoint
                },
                RuntimeStateCheckpoint {
                    last_blockhash: Hash::new_unique(),
                    ..checkpoint
                },
            ] {
                assert!(recorder.close_checkpoint_prefix_source(&invalid).is_err());
            }
            if buffered_future == 1 {
                recorder.record_block_meta(
                    101,
                    100,
                    &terminal.to_string(),
                    &Hash::new_unique().to_string(),
                    &rewards,
                    None,
                    None,
                    0,
                    1,
                );
            } else if buffered_future == 2 {
                recorder.record_account_update(101, &pk(1), &account(6, b"future", 2), None, 11);
            }
            if buffered_future != 0 {
                assert!(
                    recorder
                        .close_checkpoint_prefix_source(&checkpoint)
                        .is_err()
                );
                assert!(!recorder.lock().finished);
                continue;
            }
            let stats = recorder
                .close_checkpoint_prefix_source(&checkpoint)
                .unwrap();
            assert_eq!((stats.slots, stats.blocks), (1, 1));
            assert!(
                recorder
                    .close_checkpoint_prefix_source(&checkpoint)
                    .is_err()
            );
            let mut reader = ArchiveReader::open(File::open(path).unwrap()).unwrap();
            assert_eq!(reader.header().slot_count, 3);
            assert!(!reader.has_complete_slot_coverage().unwrap());
            let mut collected = Collected::default();
            assert_eq!(reader.read_slots(100, 3, &mut collected).unwrap(), 1);
            assert_eq!(collected.blocks[0].4, vec![10]);
        }
    }

    #[test]
    fn recorder_create_preserves_existing_files_and_rejects_invalid_ranges() {
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("retained.jet");
        std::fs::write(&path, b"retained archive sentinel").unwrap();
        let presence = presence_map(100, &[SlotPresenceState::Present]);
        assert!(HorizonRecorder::create(&path, 1, 100, 1, presence.clone(), None, None).is_err());
        let link = dir.path().join("symlink.jet");
        std::os::unix::fs::symlink(&path, &link).unwrap();
        assert!(HorizonRecorder::create(&link, 1, 100, 1, presence.clone(), None, None).is_err());
        assert_eq!(std::fs::read(&path).unwrap(), b"retained archive sentinel");
        let absent = dir.path().join("invalid.jet");
        for (start, count) in [(100, 0), (u64::MAX, 2)] {
            assert!(
                HorizonRecorder::create(&absent, 1, start, count, presence.clone(), None, None)
                    .is_err()
            );
            assert!(!absent.exists());
        }
    }

    #[test]
    fn refuses_all_skipped_archive_without_a_proven_poh_anchor() {
        let states = vec![SlotPresenceState::Missing; 3];
        let presence = presence_map(200, &states);
        let dir = tempfile::tempdir().expect("tempdir");
        let path = dir.path().join("all-skipped.jet");
        let recorder = HorizonRecorder::create(&path, 1, 200, 3, presence, None, None)
            .expect("create recorder");

        let error = recorder
            .finish()
            .expect_err("an all-skipped range has no independently proven PoH anchor");
        assert!(
            error.contains("contains no block"),
            "unexpected error: {error}"
        );
    }

    #[test]
    #[should_panic(expected = "refusing to record it as leader-skipped")]
    fn refuses_to_skip_unproven_index_present_slot() {
        let states = vec![SlotPresenceState::Present; 3];
        let presence = presence_map(200, &states);
        let dir = tempfile::tempdir().expect("tempdir");
        let path = dir.path().join("bad.jet");
        let recorder = HorizonRecorder::create(&path, 1, 200, 3, presence, None, None)
            .expect("create recorder");
        recorder.record_block_meta(
            202,
            199,
            &Hash::new_unique().to_string(),
            &Hash::new_unique().to_string(),
            &KeyedRewardsAndNumPartitions {
                keyed_rewards: vec![],
                num_partitions: None,
            },
            None,
            None,
            0,
            1,
        );
        recorder.record_committed_entry(202, 0, 1, Vec::new());
        let _ = recorder.finish();
    }

    #[test]
    #[should_panic(expected = "refusing to record it as leader-skipped")]
    fn refuses_to_skip_unproven_index_missing_slot() {
        let states = vec![SlotPresenceState::Missing; 3];
        let presence = presence_map(200, &states);
        let dir = tempfile::tempdir().expect("tempdir");
        let path = dir.path().join("unproven-missing.jet");
        let recorder = HorizonRecorder::create(&path, 1, 200, 3, presence, None, None)
            .expect("create recorder");
        let anchor = Hash::new_unique();
        let blockhash = Hash::new_unique();
        recorder.record_block_meta(
            202,
            199,
            &anchor.to_string(),
            &blockhash.to_string(),
            &KeyedRewardsAndNumPartitions {
                keyed_rewards: vec![],
                num_partitions: None,
            },
            None,
            None,
            0,
            1,
        );
        recorder.record_committed_entry(202, 0, 1, Vec::new());
        let _ = recorder.finish();
    }

    #[test]
    fn chain_confirmed_present_slots_record_as_skipped() {
        let states = vec![SlotPresenceState::Present; 3];
        let presence = presence_map(200, &states);
        let dir = tempfile::tempdir().expect("tempdir");
        let path = dir.path().join("chain-confirmed.jet");
        let recorder = HorizonRecorder::create(&path, 1, 200, 3, presence, None, None)
            .expect("create recorder");
        {
            let mut state = recorder.lock();
            state.chain_confirmed_skipped.insert(200);
            state.chain_confirmed_skipped.insert(201);
        }
        let anchor = Hash::new_unique();
        let blockhash = Hash::new_unique();
        recorder.record_block_meta(
            202,
            199,
            &anchor.to_string(),
            &blockhash.to_string(),
            &KeyedRewardsAndNumPartitions {
                keyed_rewards: vec![],
                num_partitions: None,
            },
            None,
            None,
            0,
            1,
        );
        recorder.record_committed_entry(202, 0, 1, Vec::new());
        let stats = recorder.finish().expect("finish should not panic");
        assert_eq!(stats.slots, 3);
        assert_eq!(stats.blocks, 1);
    }

    #[test]
    #[should_panic(expected = "expected previously emitted block 200")]
    fn rejects_noncanonical_parent_slot_between_emitted_blocks() {
        let presence = presence_map(
            200,
            &[SlotPresenceState::Present, SlotPresenceState::Present],
        );
        let dir = tempfile::tempdir().expect("tempdir");
        let path = dir.path().join("wrong-parent-slot.jet");
        let recorder = HorizonRecorder::create(&path, 1, 200, 2, presence, None, None)
            .expect("create recorder");
        let anchor = Hash::new_unique();
        let first_hash = Hash::new_unique();
        recorder.record_block_meta(
            200,
            199,
            &anchor.to_string(),
            &first_hash.to_string(),
            &KeyedRewardsAndNumPartitions {
                keyed_rewards: vec![],
                num_partitions: None,
            },
            None,
            None,
            0,
            1,
        );
        recorder.record_committed_entry(200, 0, 1, Vec::new());
        recorder.record_block_meta(
            201,
            199,
            &first_hash.to_string(),
            &Hash::new_unique().to_string(),
            &KeyedRewardsAndNumPartitions {
                keyed_rewards: vec![],
                num_partitions: None,
            },
            None,
            None,
            0,
            1,
        );
        recorder.record_committed_entry(201, 0, 1, Vec::new());
        let _ = recorder.finish();
    }

    #[test]
    #[should_panic(expected = "does not match block 200 hash")]
    fn rejects_noncanonical_parent_hash_between_emitted_blocks() {
        let presence = presence_map(
            200,
            &[SlotPresenceState::Present, SlotPresenceState::Present],
        );
        let dir = tempfile::tempdir().expect("tempdir");
        let path = dir.path().join("wrong-parent-hash.jet");
        let recorder = HorizonRecorder::create(&path, 1, 200, 2, presence, None, None)
            .expect("create recorder");
        let anchor = Hash::new_unique();
        let first_hash = Hash::new_unique();
        recorder.record_block_meta(
            200,
            199,
            &anchor.to_string(),
            &first_hash.to_string(),
            &KeyedRewardsAndNumPartitions {
                keyed_rewards: vec![],
                num_partitions: None,
            },
            None,
            None,
            0,
            1,
        );
        recorder.record_committed_entry(200, 0, 1, Vec::new());
        recorder.record_block_meta(
            201,
            200,
            &Hash::new_unique().to_string(),
            &Hash::new_unique().to_string(),
            &KeyedRewardsAndNumPartitions {
                keyed_rewards: vec![],
                num_partitions: None,
            },
            None,
            None,
            0,
            1,
        );
        recorder.record_committed_entry(201, 0, 1, Vec::new());
        let _ = recorder.finish();
    }

    #[test]
    #[should_panic(expected = "does not match bootstrap parent 199 hash")]
    fn rejects_wrong_bootstrap_parent_hash() {
        let presence = presence_map(200, &[SlotPresenceState::Present]);
        let dir = tempfile::tempdir().expect("tempdir");
        let path = dir.path().join("wrong-bootstrap-parent.jet");
        let expected_anchor = Hash::new_unique();
        let recorder = HorizonRecorder::create(
            &path,
            1,
            200,
            1,
            presence,
            None,
            Some((199, expected_anchor)),
        )
        .expect("create recorder");
        recorder.record_block_meta(
            200,
            199,
            &Hash::new_unique().to_string(),
            &Hash::new_unique().to_string(),
            &KeyedRewardsAndNumPartitions {
                keyed_rewards: vec![],
                num_partitions: None,
            },
            None,
            None,
            0,
            1,
        );
        recorder.record_committed_entry(200, 0, 1, Vec::new());
        let _ = recorder.finish();
    }

    #[test]
    #[should_panic(expected = "has a zero parent blockhash")]
    fn rejects_zero_initial_parent_hash() {
        let presence = presence_map(200, &[SlotPresenceState::Present]);
        let dir = tempfile::tempdir().expect("tempdir");
        let path = dir.path().join("zero-parent.jet");
        let recorder = HorizonRecorder::create(&path, 1, 200, 1, presence, None, None)
            .expect("create recorder");
        recorder.record_block_meta(
            200,
            199,
            &Hash::default().to_string(),
            &Hash::new_unique().to_string(),
            &KeyedRewardsAndNumPartitions {
                keyed_rewards: vec![],
                num_partitions: None,
            },
            None,
            None,
            0,
            1,
        );
        recorder.record_committed_entry(200, 0, 1, Vec::new());
        let _ = recorder.finish();
    }
}
