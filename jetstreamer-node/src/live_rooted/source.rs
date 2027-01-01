//! Read a consistent Agave secondary, never an RPC transaction projection.
//! A secondary in the pinned Agave release has no public catch-up method.
//! Drop it and reopen at the end of each finite batch to refresh its view
//! and release old SSTs held while the validator compacts its ledger.
use super::*;
use solana_entry::entry::{Entry, EntrySlice};
use solana_ledger::{
    blockstore::{Blockstore, BlockstoreError},
    blockstore_options::{AccessType, BlockstoreOptions},
};
use solana_runtime::bank::KeyedRewardsAndNumPartitions;
use solana_transaction_status::{
    VersionedConfirmedBlockWithEntries, VersionedTransactionWithStatusMeta,
};

const MAX_BATCH: usize = 256;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub(super) struct Anchor {
    pub slot: Slot,
    pub blockhash: Hash,
    pub bank_hash: Hash,
    pub height: u64,
}

impl Anchor {
    pub fn frozen(bank: &Bank) -> Result<Self> {
        ensure!(
            bank.is_complete() && bank.is_frozen(),
            "incomplete bank at {}",
            bank.slot()
        );
        Ok(Self {
            slot: bank.slot(),
            blockhash: bank.last_blockhash(),
            bank_hash: bank.hash(),
            height: bank.block_height(),
        })
    }
}

pub(super) struct Root {
    pub anchor: Anchor,
    meta: solana_transaction_status::VersionedConfirmedBlock,
    entries: Vec<Entry>,
    statuses: Vec<TransactionStatusMeta>,
}

pub(super) struct View {
    store: Blockstore,
    slots: std::vec::IntoIter<Slot>,
    pub finalized: Slot,
}

impl View {
    pub fn open(ledger: &Path, parent: Anchor) -> Result<Self> {
        let store = Blockstore::open_with_options(
            ledger,
            BlockstoreOptions {
                access_type: AccessType::Secondary,
                ..BlockstoreOptions::default()
            },
        )
        .context("opening validator ledger as a RocksDB secondary")?;
        let finalized = store.max_root();
        ensure!(
            store.is_root(parent.slot)
                && store.get_bank_hash(parent.slot) == Some(parent.bank_hash),
            "root {} absent, pruned or disagrees with replay Bank. Restore retained ledger history",
            parent.slot
        );
        let slots = store
            .rooted_slot_iterator(parent.slot.checked_add(1).context("end of slots")?)?
            .take(MAX_BATCH)
            .collect::<Vec<_>>()
            .into_iter();
        Ok(Self {
            store,
            slots,
            finalized,
        })
    }

    pub fn next(&mut self, parent: Anchor) -> Result<Option<Root>> {
        let Some(slot) = self.slots.next() else {
            return Ok(None);
        };
        // Freeze metadata and transaction statuses are asynchronous. Retry from
        // the SAME parent in a fresh view. Never advance to another block here.
        let Some(bank_hash) = self.store.get_bank_hash(slot) else {
            return Ok(None);
        };
        let result = self.store.get_rooted_block_with_entries(slot, true);
        let block = match result {
            Ok(block) => block,
            Err(BlockstoreError::MissingTransactionMetadata | BlockstoreError::SlotUnavailable) => {
                return Ok(None);
            }
            Err(e) => {
                return Err(e).with_context(|| format!("reading complete rooted slot {slot}"));
            }
        };
        if block.block.block_time.is_none() || block.block.block_height.is_none() {
            return Ok(None);
        }
        Root::checked(parent, slot, bank_hash, block).map(Some)
    }
}

impl Root {
    fn checked(
        parent: Anchor,
        slot: Slot,
        bank_hash: Hash,
        block: VersionedConfirmedBlockWithEntries,
    ) -> Result<Self> {
        let meta = &block.block;
        let blockhash = meta.blockhash.parse()?;
        ensure!(
            slot > parent.slot
                && meta.parent_slot == parent.slot
                && meta.previous_blockhash == parent.blockhash.to_string(),
            "rooted child {slot} does not extend {}. Missing data cannot establish a skip",
            parent.slot
        );
        let height = parent
            .height
            .checked_add(1)
            .context("block height overflow")?;
        ensure!(
            meta.block_time.is_some() && meta.block_height == Some(height),
            "incomplete or nonconsecutive block metadata at {slot}"
        );
        ensure!(
            blockhash != Hash::default()
                && bank_hash != Hash::default()
                && block
                    .entries
                    .last()
                    .is_some_and(|e| e.hash == blockhash && e.num_transactions == 0),
            "invalid terminal tick or root hash at {slot}"
        );
        let mut meta = block.block;
        let (entries, statuses) = decode(block.entries, std::mem::take(&mut meta.transactions))?;
        Ok(Self {
            anchor: Anchor {
                slot,
                blockhash,
                bank_hash,
                height,
            },
            meta,
            entries,
            statuses,
        })
    }

    /// This includes the first root beyond the requested range when its
    /// parent link proves the preceding epoch's skipped tail.
    pub fn verify(&self, parent: Anchor, replay: &BankReplay) -> Result<()> {
        let slot = self.anchor.slot;
        ensure!(
            self.entries.verify(&parent.blockhash, &replay.replay_pool),
            "PoH verification failed at slot {slot}"
        );
        let valid_signatures = replay.replay_pool.install(|| {
            self.entries.par_iter().all(|e| {
                e.transactions
                    .iter()
                    .all(|tx| tx.verify_and_hash_message().is_ok())
            })
        });
        ensure!(
            valid_signatures,
            "invalid signed transaction at slot {slot}"
        );
        Ok(())
    }

    /// Replay the checked entries in order and attest their frozen Bank.
    pub fn replay(self, view: &View, replay: &BankReplay, parent: Anchor) -> Result<Arc<Bank>> {
        let slot = self.anchor.slot;
        let bank = replay.bank_for_slot(slot).map_err(anyhow::Error::msg)?;
        ensure!(
            bank.parent_slot() == parent.slot && bank.parent_hash() == parent.bank_hash,
            "unexpected runtime parent at {slot}"
        );
        let n = self.statuses.len() as u64;
        let Self {
            meta,
            entries,
            statuses,
            ..
        } = self;
        ensure!(
            bank.tick_height().checked_add(entries.tick_count()) == Some(bank.max_tick_height()),
            "incomplete tick stream at {slot}"
        );
        let hashes = bank.hashes_per_tick().context("expected mainnet PoH")?;
        ensure!(
            hashes > 0 && entries.verify_tick_hash_count(&mut 0, hashes),
            "invalid tick hash count at slot {slot}"
        );
        let count = entries.len() as u64;
        replay.process_ready_entries(ready(slot, entries, statuses));
        if let Some(error) = replay.failure.error_message() {
            bail!("{error}");
        }
        // Follow Agave's final FEC checks before freezing. This reads
        // the same secondary that supplied the complete rooted entries.
        let block_id =
            view.store
                .check_last_fec_set_and_get_block_id(slot, bank.hash(), &bank.feature_set)?;
        bank.set_block_id(block_id);
        bank.freeze();
        ensure!(
            Anchor::frozen(&bank)? == self.anchor,
            "frozen Agave Bank mismatch at {slot}"
        );
        ensure!(
            meta.block_time == Some(bank.clock().unix_timestamp),
            "block time mismatch at {slot}"
        );

        // Agave only writes the rewards CF for nonempty rewards/partitions.
        // Compare even the implicit empty case to the independently replayed
        // bank, so an absent async write cannot masquerade as zero rewards.
        let rewards = KeyedRewardsAndNumPartitions {
            keyed_rewards: meta
                .rewards
                .into_iter()
                .map(|r| {
                    Ok((
                        r.pubkey.parse()?,
                        solana_reward_info::RewardInfo {
                            reward_type: r.reward_type.context("missing reward type")?,
                            lamports: r.lamports,
                            post_balance: r.post_balance,
                            commission: r.commission,
                        },
                    ))
                })
                .collect::<Result<_>>()?,
            num_partitions: meta.num_partitions,
        };
        let actual = bank.get_rewards_and_num_partitions();
        ensure!(
            actual.num_partitions == rewards.num_partitions
                && actual.keyed_rewards == rewards.keyed_rewards,
            "block reward mismatch at {slot}"
        );
        if let Some(recorder) = horizon::recorder() {
            recorder.record_block_meta(
                slot,
                meta.parent_slot,
                &meta.previous_blockhash,
                &meta.blockhash,
                &rewards,
                meta.block_time,
                meta.block_height,
                n,
                count,
            );
        }
        Ok(bank)
    }
}

fn decode(
    summaries: Vec<solana_transaction_status::EntrySummary>,
    records: Vec<VersionedTransactionWithStatusMeta>,
) -> Result<(Vec<Entry>, Vec<TransactionStatusMeta>)> {
    let mut entries = Vec::with_capacity(summaries.len());
    let mut statuses = Vec::with_capacity(records.len());
    let mut records = records.into_iter();
    for summary in summaries {
        ensure!(
            summary.starting_transaction_index == statuses.len()
                && summary.num_transactions <= records.len() as u64,
            "noncontiguous entry transaction range"
        );
        let mut transactions = Vec::with_capacity(summary.num_transactions as usize);
        for record in records.by_ref().take(summary.num_transactions as usize) {
            let tx = record.transaction;
            tx.sanitize()
                .map_err(|e| anyhow::anyhow!("unsanitized root transaction: {e}"))?;
            let meta = record.meta;
            let keys = tx.message.static_account_keys().len()
                + meta.loaded_addresses.writable.len()
                + meta.loaded_addresses.readonly.len();
            ensure!(
                meta.pre_balances.len() == keys
                    && meta.post_balances.len() == keys
                    && meta.compute_units_consumed.is_some(),
                "incomplete rooted transaction status"
            );
            // A failed fee-only transaction can have no execution trace.
            // Successful transactions must retain extended RPC metadata.
            ensure!(
                meta.status.is_err()
                    || (meta.log_messages.is_some() && meta.inner_instructions.is_some()),
                "missing execution trace. Enable extended transaction metadata storage"
            );
            transactions.push(tx);
            statuses.push(meta);
        }
        entries.push(Entry {
            num_hashes: summary.num_hashes,
            hash: summary.hash,
            transactions,
        });
    }
    ensure!(records.len() == 0, "unclaimed transaction status records");
    Ok((entries, statuses))
}

fn ready(slot: Slot, entries: Vec<Entry>, statuses: Vec<TransactionStatusMeta>) -> Vec<ReadyEntry> {
    let mut statuses = statuses.into_iter();
    let mut start = 0;
    entries
        .into_iter()
        .enumerate()
        .map(|(entry_index, e)| {
            let start_index = start;
            let tx_count = e.transactions.len();
            start += tx_count;
            let txs = e
                .transactions
                .into_iter()
                .map(|tx| {
                    let status_meta = statuses.next().expect("paired statuses from decode");
                    ScheduledTransaction {
                        tx,
                        expected_status: Some(status_meta.status.clone()),
                        reconstruct_fee: false,
                        status_meta,
                    }
                })
                .collect();
            ReadyEntry {
                slot,
                entry_index,
                start_index,
                txs,
                hash: e.hash,
                num_hashes: e.num_hashes,
                tx_count,
            }
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    use solana_entry::entry::create_ticks;
    use solana_ledger::shred::{ProcessShredsStats, ReedSolomonCache, Shredder};
    use solana_runtime::genesis_utils::create_genesis_config;
    use solana_transaction_status::EntrySummary;

    #[test]
    fn secondary_reopens_only_at_a_complete_rooted_edge() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let primary = Blockstore::open(dir.path())?;
        let keys = create_genesis_config(1_000_000_000);
        let write_slot = |slot, parent, ticks: &[Entry]| -> Result<()> {
            let data = Shredder::new(slot, parent, 0, 0)
                .unwrap()
                .make_merkle_shreds_from_entries(
                    &keys.mint_keypair,
                    ticks,
                    true,
                    Hash::new_unique(),
                    0,
                    0,
                    &ReedSolomonCache::default(),
                    &mut ProcessShredsStats::default(),
                )
                .filter(|s| s.is_data())
                .collect::<Vec<_>>();
            primary.insert_shreds(data, None, true)?;
            Ok(())
        };
        let prev = create_ticks(4, 2, Hash::new_unique());
        write_slot(9, 8, &prev)?;
        let parent = Anchor {
            slot: 9,
            height: 7,
            blockhash: prev.last().unwrap().hash,
            bank_hash: Hash::new_unique(),
        };
        primary.insert_bank_hash(9, parent.bank_hash, true);
        primary.set_roots([9].iter())?;
        let entries = create_ticks(8, 2, parent.blockhash);
        write_slot(11, 9, &entries)?;
        let hash = Hash::new_unique();
        primary.insert_bank_hash(11, hash, true);
        // Unrooted data and partial metadata cannot advance the cursor.
        let mut old = View::open(dir.path(), parent)?;
        primary.set_roots([11].iter())?;
        assert!(old.next(parent)?.is_none());
        drop(old);
        assert!(View::open(dir.path(), parent)?.next(parent)?.is_none());
        primary.set_block_time(11, 100)?;
        primary.set_block_height(11, 8)?;
        let mut view = View::open(dir.path(), parent)?;
        let child = view.next(parent)?.unwrap();
        assert_eq!(view.finalized, 11);
        assert_eq!(
            child.anchor,
            Anchor {
                slot: 11,
                height: 8,
                blockhash: entries.last().unwrap().hash,
                bank_hash: hash
            }
        );
        assert!(view.next(child.anchor)?.is_none());
        drop(view);
        for wrong in [
            Anchor {
                height: 5,
                ..parent
            },
            Anchor {
                blockhash: Hash::new_unique(),
                ..parent
            },
        ] {
            assert!(View::open(dir.path(), wrong)?.next(wrong).is_err());
        }
        assert!(
            View::open(
                dir.path(),
                Anchor {
                    bank_hash: Hash::new_unique(),
                    ..parent
                }
            )
            .is_err()
        );
        assert!(View::open(dir.path(), Anchor { slot: 10, ..parent }).is_err());
        Ok(())
    }

    #[test]
    fn rejects_holes_and_missing_transactions() {
        let summary = |start, count| EntrySummary {
            starting_transaction_index: start,
            num_transactions: count,
            num_hashes: 2,
            hash: Hash::new_unique(),
        };
        assert!(decode(vec![summary(0, 0), summary(1, 0)], vec![]).is_err());
        assert!(decode(vec![summary(0, 1)], vec![]).is_err());
        let (entries, status) = decode(vec![summary(0, 0), summary(0, 0)], vec![]).unwrap();
        let r = ready(123, entries, status);
        assert_eq!(r.len(), 2);
        assert_eq!(r[1].entry_index, 1);
        assert_eq!(r[1].start_index, 0);
    }

    #[test]
    #[cfg(not(rooted_successor))]
    fn rooted_transfer_replays_and_matches_the_independent_bank() -> Result<()> {
        run_transfer()
    }

    #[test]
    #[cfg(rooted_e1001)]
    fn e1001_only_image_refuses_the_live_transfer() {
        let err = run_transfer().unwrap_err();
        assert_eq!(err.to_string(), "unexpected SIMD-0406 parent at slot 1");
    }

    #[test]
    #[cfg(rooted_e1002)]
    fn e1002_only_image_refuses_the_live_transfer() {
        let err = run_transfer().unwrap_err();
        assert_eq!(
            err.to_string(),
            "unexpected SIMD-0406/0431 parent at slot 1"
        );
    }

    #[test]
    #[cfg(rooted_e1003)]
    fn e1003_only_image_refuses_the_live_transfer() {
        let err = run_transfer().unwrap_err();
        assert_eq!(
            err.to_string(),
            "unexpected SIMD-0406/0431/0291 parent at slot 1"
        );
    }

    #[test]
    #[cfg(rooted_e1004)]
    fn e1004_only_image_refuses_the_live_transfer() {
        let err = run_transfer().unwrap_err();
        assert_eq!(
            err.to_string(),
            "unexpected SIMD-0406/0431/0291 parent at slot 1"
        );
    }

    #[test]
    #[cfg(rooted_e1005)]
    fn e1005_only_image_refuses_the_live_transfer() {
        let err = run_transfer().unwrap_err();
        assert_eq!(
            err.to_string(),
            "unexpected SIMD-0406/0431/0291/0337 parent at slot 1"
        );
    }

    #[test]
    #[cfg(rooted_e1006)]
    fn e1006_only_image_refuses_the_live_transfer() {
        let err = run_transfer().unwrap_err();
        assert_eq!(
            err.to_string(),
            "unexpected SIMD-0406/0431/0291/0337/0357 parent at slot 1"
        );
    }

    #[test]
    #[cfg(rooted_e1007)]
    fn e1007_only_image_refuses_the_live_transfer() {
        let err = run_transfer().unwrap_err();
        assert_eq!(
            err.to_string(),
            "unexpected SIMD-0406/0431/0291/0337/0357 parent at slot 1"
        );
    }

    #[test]
    #[cfg(rooted_e1008)]
    fn e1008_only_image_refuses_the_live_transfer() {
        let err = run_transfer().unwrap_err();
        assert_eq!(
            err.to_string(),
            "unexpected SIMD-0406/0431/0291/0337/0357/0186 parent at slot 1"
        );
    }

    #[test]
    #[cfg(rooted_e1009)]
    fn e1009_only_image_refuses_the_live_transfer() {
        let err = run_transfer().unwrap_err();
        assert_eq!(
            err.to_string(),
            "unexpected SIMD-0406/0431/0291/0337/0357/0186/0286 parent at slot 1"
        );
    }

    fn run_transfer() -> Result<()> {
        std::thread::Builder::new()
            .stack_size(32 << 20)
            .spawn(transfer)?
            .join()
            .unwrap()
    }

    fn transfer() -> Result<()> {
        use solana_message::{Message, MessageHeader, compiled_instruction::CompiledInstruction};
        use solana_pubkey::Pubkey;
        use solana_transaction::Transaction;
        let leader = Pubkey::new_unique();
        let mut config = crate::live_rooted::manifest::pre_admission_genesis(
            1_000_000_000,
            &leader,
            1_000_000_000,
        );
        config.genesis_config.poh_config.hashes_per_tick = Some(4);
        config.genesis_config.ticks_per_slot = 4;
        let dir = tempfile::tempdir()?;
        let primary = Blockstore::open(dir.path())?;
        let insert = |slot, entries: &[Entry]| -> Result<()> {
            let shreds = Shredder::new(slot, 0, 0, 0)
                .unwrap()
                .make_merkle_shreds_from_entries(
                    &config.mint_keypair,
                    entries,
                    true,
                    Hash::new_unique(),
                    0,
                    0,
                    &ReedSolomonCache::default(),
                    &mut ProcessShredsStats::default(),
                )
                .filter(|s| s.is_data())
                .collect::<Vec<_>>();
            primary.insert_shreds(shreds, None, true)?;
            Ok(())
        };
        let initial = create_ticks(4, 4, config.genesis_config.hash());
        let genesis = |notifier| {
            let b = Bank::new_from_genesis(
                &config.genesis_config,
                Arc::default(),
                vec![],
                None,
                solana_runtime::bank::BankTestConfig::default().accounts_db_config,
                notifier,
                Some(leader),
                Arc::default(),
                None,
                None,
            );
            for tick in &initial {
                b.register_tick_for_test(&tick.hash);
            }
            b.freeze();
            b
        };
        let g = genesis(None);
        let parent = Anchor::frozen(&g)?;
        let (g, _forks) = g.wrap_with_bank_forks_for_tests();
        let child = Bank::new_from_parent(g, &leader, 1);
        crate::set_alpenglow_ticks(&child);
        let payer = Pubkey::new_from_array(config.mint_keypair.to_bytes()[32..].try_into()?);
        let payee = Pubkey::new_unique();
        let mut tx = Transaction::new_unsigned(Message {
            header: MessageHeader {
                num_required_signatures: 1,
                num_readonly_signed_accounts: 0,
                num_readonly_unsigned_accounts: 1,
            },
            account_keys: vec![payer, payee, Pubkey::default()],
            recent_blockhash: parent.blockhash,
            instructions: vec![CompiledInstruction {
                program_id_index: 2,
                accounts: vec![0, 1],
                data: [2u32.to_le_bytes().to_vec(), 100u64.to_le_bytes().to_vec()].concat(),
            }],
        });
        tx.try_sign(&[&config.mint_keypair], parent.blockhash)?;
        let balances = || {
            tx.message
                .account_keys
                .iter()
                .map(|k| child.get_balance(k))
                .collect::<Vec<_>>()
        };
        let pre_balances = balances();
        let committed = child.process_transaction_with_metadata(tx.clone())?;
        committed.status?;
        let status = TransactionStatusMeta {
            pre_balances,
            post_balances: balances(),
            inner_instructions: Some(vec![]),
            compute_units_consumed: Some(committed.executed_units),
            log_messages: committed.log_messages,
            ..Default::default()
        };
        let tick_len = child.hashes_per_tick().unwrap();
        let mut entries = vec![Entry::new(&parent.blockhash, 1, vec![tx.clone()])];
        while !child.is_complete() {
            let next = Entry::new(
                &entries.last().unwrap().hash,
                tick_len - u64::from(entries.len() == 1),
                vec![],
            );
            child.register_tick_for_test(&next.hash);
            entries.push(next);
        }
        insert(0, &initial)?;
        insert(1, &entries)?;
        child.set_block_id(primary.check_last_fec_set_and_get_block_id(
            1,
            child.hash(),
            &child.feature_set,
        )?);
        child.freeze();
        let expected = Anchor::frozen(&child)?;
        primary.insert_bank_hash(0, parent.bank_hash, true);
        primary.insert_bank_hash(1, expected.bank_hash, true);
        primary.set_block_height(1, expected.height)?;
        primary.set_block_time(1, child.clock().unix_timestamp)?;
        primary.set_roots([0, 1].iter())?;
        // Entries and roots alone are insufficient. A later status write
        // makes the same slot replayable without advancing past it.
        assert!(View::open(dir.path(), parent)?.next(parent)?.is_none());
        primary.write_transaction_status(1, tx.signatures[0], std::iter::empty(), status, 0)?;
        let mut view = View::open(dir.path(), parent)?;
        let root = view.next(parent)?.context("rooted transfer missing")?;
        let start = genesis(Some(Arc::new(ProgressAccountsUpdateNotifier {
            progress: Arc::new(ReplayProgress::new(1)),
            live_start_slot: 1,
        })));
        let before = raw_cursor(&start);
        let replay = executor(start, 1);
        root.verify(parent, &replay)?;
        let mut tampered = Root::checked(
            parent,
            1,
            expected.bank_hash,
            primary.get_rooted_block_with_entries(1, true)?,
        )?;
        tampered.entries[0].hash = Hash::new_unique();
        assert!(tampered.verify(parent, &replay).is_err());
        let mut tampered = Root::checked(
            parent,
            1,
            expected.bank_hash,
            primary.get_rooted_block_with_entries(1, true)?,
        )?;
        tampered.entries[0].transactions[0]
            .message
            .set_recent_blockhash(Hash::new_unique());
        assert!(tampered.verify(parent, &replay).is_err());
        let mut missing = primary.get_rooted_block_with_entries(1, true)?;
        missing.block.transactions[0].meta.inner_instructions = None;
        assert!(Root::checked(parent, 1, expected.bank_hash, missing).is_err());
        let mut malformed = primary.get_rooted_block_with_entries(1, true)?;
        malformed.block.transactions[0].transaction.message =
            solana_message::VersionedMessage::Legacy(Message::default());
        assert!(Root::checked(parent, 1, expected.bank_hash, malformed).is_err());
        if cfg!(rooted_successor) {
            // Refusal precedes any recording. Leave the shared recorder untouched.
            return root.replay(&view, &replay, parent).map(|_| ());
        }
        let _lock = RECORDING_TEST.lock().unwrap();
        horizon::init_transfer_test(
            &dir.path().join("transfer.jet"),
            parent.blockhash,
            presence(1),
        );
        let bank = root.replay(&view, &replay, parent)?;
        let after = raw_cursor(&bank);
        let stats = horizon::recorder()
            .unwrap()
            .emit_live_frozen(1, before..after, 0)
            .map_err(anyhow::Error::msg)?;
        assert_eq!(stats.transactions, 1);
        assert!(stats.account_updates >= 2);
        assert!(stats.orphan_account_updates > 0);
        assert_eq!(
            after - before,
            stats.account_updates + stats.orphan_account_updates
        );
        horizon::finish().map_err(anyhow::Error::msg)?;
        assert_eq!(bank.get_balance(&payee), 100);
        assert_eq!(Anchor::frozen(&bank)?, expected);
        Ok(())
    }
}
