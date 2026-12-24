//! Decode the retired Bank cache fields of Agave 4.1 full snapshots.
//! This module is compiled only into the separate historical node runtime.
use {
    super::{BankFieldsToDeserialize, BankRc, EpochSchedule, GenesisConfig, RentCollector},
    bincode::Options,
    serde::de::DeserializeOwned,
    solana_account::ReadableAccount,
    solana_accounts_db::{accounts_hash::AccountsLtHash, ancestors::Ancestors},
    solana_clock::{Clock, Slot},
    solana_pubkey::Pubkey,
    solana_rent::Rent,
    solana_sdk_ids::sysvar,
    std::cell::Cell,
};

thread_local! {
    static ARCHIVE: Cell<Option<Slot>> = const { Cell::new(None) };
}

/// The directory loader reconstructs the Bank synchronously on the calling thread.
/// Never infer permission from the serialized fields, a directory name or an environment variable.
pub fn with_full_archive<T>(slot: Slot, load: impl FnOnce() -> T) -> T {
    struct Reset;
    impl Drop for Reset {
        fn drop(&mut self) {
            ARCHIVE.set(None);
        }
    }
    assert!(ARCHIVE.get().is_none(), "nested archive load");
    ARCHIVE.set(Some(slot));
    let _reset = Reset;
    load()
}

fn invalid(reason: &str) -> bincode::Error {
    Box::new(bincode::ErrorKind::Custom(format!(
        "snapshot cache fields: {reason}"
    )))
}

fn sysvar_at<T: DeserializeOwned>(
    rc: &BankRc,
    ancestors: &Ancestors,
    slot: Slot,
    key: &Pubkey,
) -> bincode::Result<T> {
    let (account, written) = rc
        .accounts
        .load_with_fixed_root_do_not_populate_read_cache(ancestors, key)
        .ok_or_else(|| invalid("missing rooted sysvar"))?;
    if written > slot
        || !sysvar::check_id(account.owner())
        || account.executable()
        || account.lamports() == 0
    {
        return Err(invalid("invalid rooted sysvar account"));
    }
    bincode::options()
        .with_fixint_encoding()
        .reject_trailing_bytes()
        .deserialize(account.data())
}

pub(super) fn restore(
    bank: &mut BankFieldsToDeserialize,
    genesis: &GenesisConfig,
    rc: &BankRc,
    calculated: &AccountsLtHash,
    full: bool,
    limited: bool,
) -> bincode::Result<()> {
    let Some(slot) = ARCHIVE.get() else {
        return Ok(());
    };
    if !full
        || limited
        || rc.accounts.accounts_db.skip_initial_hash_calc
        || calculated != &bank.accounts_lt_hash
    {
        return Err(invalid("expected a verified full accounts index"));
    }
    if slot != bank.slot
        || bank.epoch_schedule != genesis.epoch_schedule
        || bank.slots_per_year.to_bits() != genesis.slots_per_year().to_bits()
    {
        return Err(invalid("archive slot or genesis schedule mismatch"));
    }
    // The old reader clones the serialized collector. Only the exact retired
    // layout can use the rooted reconstruction. Never fill in individual zeros.
    if bank.epoch != 0
        || !bank.ancestors.is_empty()
        || bank.collector_fees != 0
        || bincode::serialize(&bank.rent_collector)? != [0; 66]
    {
        return Err(invalid("mixed legacy and retired fields"));
    }
    let ancestors = Ancestors::from(vec![slot]);
    let schedule: EpochSchedule = sysvar_at(rc, &ancestors, slot, &sysvar::epoch_schedule::ID)?;
    if schedule != genesis.epoch_schedule {
        return Err(invalid("rooted EpochSchedule differs from genesis"));
    }
    let epoch = schedule.get_epoch(slot);
    let clock: Clock = sysvar_at(rc, &ancestors, slot, &sysvar::clock::ID)?;
    if clock.slot != slot
        || clock.epoch != epoch
        || clock.leader_schedule_epoch != schedule.get_leader_schedule_epoch(slot)
    {
        return Err(invalid("rooted Clock disagrees with slot or epoch"));
    }
    let rent: Rent = sysvar_at(rc, &ancestors, slot, &sysvar::rent::ID)?;
    if rent.lamports_per_byte_year == 0
        || !rent.exemption_threshold.is_finite()
        || rent.exemption_threshold <= 0.0
        || rent.burn_percent > 100
    {
        return Err(invalid("invalid rooted Rent"));
    }
    bank.ancestors = (&ancestors).into();
    bank.epoch = epoch;
    bank.rent_collector = RentCollector::new(epoch, schedule, genesis.slots_per_year(), rent);
    Ok(())
}
