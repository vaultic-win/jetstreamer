//! Synchronous AccountsDB maintenance for the E1000 and E1001 proof producers.

use super::rooted_memory::{Queue, Stage, emit};
use super::{
    Bank, BankForks, DEFAULT_ACCOUNTS_MAINTENANCE_ROOT_STRIDE, DEFAULT_ROOT_INTERVAL, ReplayCursor,
    ReplayFailure, Slot,
};
use std::{
    panic::{AssertUnwindSafe, catch_unwind, resume_unwind},
    sync::{Arc, RwLockWriteGuard},
};

const CLEAN_INTERVAL: Slot = DEFAULT_ROOT_INTERVAL * DEFAULT_ACCOUNTS_MAINTENANCE_ROOT_STRIDE;

#[derive(Debug, PartialEq, Eq)]
enum Pass {
    Flush,
    FlushAndClean,
}

// Compare the actual fork root with the newly frozen parent. A skipped
// boundary has no Bank, and a bootstrap can already be inside an interval.
fn due(root: Slot, parent: Slot) -> Result<Option<Pass>, String> {
    if parent < root {
        return Err(format!("frozen parent {parent} behind fork root {root}"));
    }
    if parent / DEFAULT_ROOT_INTERVAL == root / DEFAULT_ROOT_INTERVAL {
        return Ok(None);
    }
    Ok(Some(if parent / CLEAN_INTERVAL > root / CLEAN_INTERVAL {
        Pass::FlushAndClean
    } else {
        Pass::Flush
    }))
}

fn check_flush(root: Slot, flushed: Slot) -> Result<(), String> {
    if flushed < root {
        return Err(format!(
            "accounts flushed through {flushed}, expected root {root}"
        ));
    }
    Ok(())
}

/// The caller holds the execution gate through this entire pass. Consume the
/// forks guard so no cache or storage work can accidentally run under it.
pub(super) fn advance(
    mut forks: RwLockWriteGuard<'_, BankForks>,
    parent: &Arc<Bank>,
    cursor: &ReplayCursor,
    failure: &ReplayFailure,
    scheduler: Option<&super::TransactionScheduler>,
) -> Result<Option<Slot>, String> {
    let slot = parent.slot();
    let work = || {
        let root = forks.root();
        let Some(pass) = due(root, slot)? else {
            if slot / 128 > parent.parent_slot() / 128 {
                let banks = forks.banks().len();
                drop(forks);
                emit(
                    parent,
                    root,
                    banks,
                    scheduler.and_then(Queue::read),
                    Stage::Sample,
                );
            }
            return Ok(None);
        };
        if !parent.is_frozen()
            || !forks
                .get(slot)
                .is_some_and(|bank| Arc::ptr_eq(&bank, parent))
            || !forks
                .working_bank()
                .parent()
                .is_some_and(|bank| Arc::ptr_eq(&bank, parent))
        {
            return Err(format!("missing frozen replay parent at slot {slot}"));
        }
        cursor.update_inflight_stage("root_set");
        emit(
            parent,
            root,
            forks.banks().len(),
            scheduler.and_then(Queue::read),
            Stage::BeforeRoot,
        );
        forks.set_root(slot, None, None);
        if forks.root() != slot || !Arc::ptr_eq(&forks.root_bank(), parent) {
            return Err(format!(
                "failed to root frozen replay parent at slot {slot}"
            ));
        }
        let banks = forks.banks().len();
        drop(forks);
        let sample = |stage| emit(parent, slot, banks, scheduler.and_then(Queue::read), stage);
        sample(Stage::AfterRoot);
        parent.force_flush_accounts_cache();
        sample(Stage::AfterFlush);
        let db = &parent.rc.accounts.accounts_db;
        check_flush(slot, db.accounts_cache.fetch_max_flush_root())?;
        if pass == Pass::FlushAndClean {
            // set_root detaches the Bank's ancestors. Use the preceding
            // produced slot as Bank::clean_accounts' anchor without pinning
            // that entire chain through flush, clean, and shrink.
            let through = parent.parent_slot().saturating_sub(1);
            db.clean_accounts(Some(through), false, parent.epoch_schedule());
            sample(Stage::AfterClean);
            parent.shrink_candidate_slots();
            sample(Stage::AfterShrink);
        }
        Ok(Some(slot))
    };

    // Plain Bank lookup errors can skip a slot group. Stop replay instead.
    // AccountsDB can also panic on a failed write. Never resume replay then.
    match catch_unwind(AssertUnwindSafe(work)) {
        Ok(result) => result.inspect_err(|message| failure.record(message.clone())),
        Err(payload) => {
            failure.record(format!("accounts maintenance panicked at slot {slot}"));
            resume_unwind(payload)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use solana_pubkey::Pubkey;
    use solana_runtime::genesis_utils::create_genesis_config_with_leader;
    use std::sync::{RwLock, atomic::AtomicBool};

    #[test]
    fn bootstrap_and_epoch_boundaries_use_the_actual_root() {
        assert_eq!(due(431_981_560, 431_981_560), Ok(None));
        assert_eq!(due(431_981_560, 431_981_567), Ok(None));
        assert_eq!(due(431_981_560, 431_981_568), Ok(Some(Pass::Flush)));
        assert_eq!(due(431_998_976, 431_999_999), Ok(None));
        assert_eq!(due(431_998_976, 432_000_000), Ok(Some(Pass::Flush)));
        assert_eq!(due(432_431_795, 432_432_000), Ok(None));
        assert_eq!(due(432_431_795, 432_432_128), Ok(Some(Pass::Flush)));
        assert!(due(432_432_128, 432_432_127).is_err());
    }

    #[test]
    fn skipped_boundaries_and_large_gaps_cannot_lose_a_pass() {
        let mut root = 0;
        let mut passes = Vec::new();
        for parent in [1023, 1025, 1026, 2048, 3074, 4100, 4101, 10_336, 11_264] {
            if let Some(pass) = due(root, parent).unwrap() {
                passes.push((parent, pass));
                root = parent;
            }
        }
        assert_eq!(
            passes,
            [
                (1025, Pass::Flush),
                (2048, Pass::Flush),
                (3074, Pass::Flush),
                (4100, Pass::FlushAndClean),
                (10_336, Pass::FlushAndClean),
                (11_264, Pass::Flush),
            ]
        );
    }

    #[test]
    fn flush_watermark_must_cover_the_frozen_parent() {
        assert!(check_flush(1025, 1024).is_err());
        assert!(check_flush(1025, 1025).is_ok());
        assert!(check_flush(1025, 1026).is_ok());
    }

    fn synthetic_forks() -> (Pubkey, Arc<RwLock<BankForks>>) {
        let leader = Pubkey::new_unique();
        let mut config =
            create_genesis_config_with_leader(1_000_000_000, &leader, 1_000_000_000).genesis_config;
        let schedule = &mut config.epoch_schedule;
        schedule.warmup = false;
        schedule.first_normal_epoch = 0;
        schedule.first_normal_slot = 0;
        schedule.slots_per_epoch = 8192;
        schedule.leader_schedule_slot_offset = 8192;
        (leader, BankForks::new_rw_arc(Bank::new_for_tests(&config)))
    }

    #[test]
    fn real_root_flush_clean_and_shrink_preserve_bank_and_child_clock() {
        let (leader, forks) = synthetic_forks();
        let cursor = ReplayCursor::new();
        let failure = ReplayFailure::new(Arc::new(AtomicBool::new(false)));
        for (slot, expected) in [
            (1025, None),
            (1026, Some(1025)),
            (4097, None),
            (4098, Some(4097)),
        ] {
            let parent = forks.read().unwrap().working_bank();
            parent.freeze();
            let child = Bank::new_from_parent(Arc::clone(&parent), &leader, slot);
            let clock = child.clock();
            let frozen_hash = parent.hash();
            let snapshot_hash = parent.get_snapshot_hash();
            let mut guard = forks.write().unwrap();
            guard.insert(child);
            assert_eq!(
                advance(guard, &parent, &cursor, &failure, None),
                Ok(expected)
            );
            let guard = forks.try_read().unwrap();
            assert_eq!(guard.working_bank().clock(), clock);
            assert_eq!(parent.hash(), frozen_hash);
            assert_eq!(parent.get_snapshot_hash(), snapshot_hash);
            if let Some(root) = expected {
                assert_eq!(guard.root(), root);
                assert_eq!(guard.banks().len(), 2);
                let cache = &parent.rc.accounts.accounts_db.accounts_cache;
                assert!(cache.fetch_max_flush_root() >= root);
            }
        }
        assert!(!failure.shutdown_requested());
    }

    #[test]
    fn missing_root_bank_stops_replay_before_pruning() {
        let (leader, forks) = synthetic_forks();
        let genesis = forks.read().unwrap().working_bank();
        let missing = Arc::new(Bank::new_from_parent(genesis, &leader, 1024));
        missing.freeze();
        let failure = ReplayFailure::new(Arc::new(AtomicBool::new(false)));
        let guard = forks.write().unwrap();
        let error = advance(guard, &missing, &ReplayCursor::new(), &failure, None).unwrap_err();
        assert_eq!(failure.error_message(), Some(error));
        assert!(failure.shutdown_requested());
        assert_eq!(forks.read().unwrap().root(), 0);
    }
}
