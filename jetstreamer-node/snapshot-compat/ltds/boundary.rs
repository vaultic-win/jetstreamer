//! The first E1008 Bank activates LTDS fee-only semantics. The 100M block
//! limit remains inactive until the next epoch.
use super::{
    BOOTSTRAP, Bank, END, FEATURE_PROGRAM, FIRST, Pubkey, ReadableAccount, activation_stored,
};

pub(super) const KEY: Pubkey =
    Pubkey::from_str_const("LTDSzjZKFJMKHYpNycG1FrWwGGTaFFwqEFjB5GGLNVD");
pub(super) const BLOCK_LIMIT: Pubkey =
    Pubkey::from_str_const("P1BCUMpAC7V2GRBRiJCNUgpMyWZhoqt3LKo712ePqsz");
pub(super) const FORMALIZE: Pubkey =
    Pubkey::from_str_const("DeS7sR48ZcFTUmt5FFEVDr1v1bh73aAbZiZq3SYr8Eh8");
pub(super) const SHREDS: Pubkey =
    Pubkey::from_str_const("disCA4efguFL6Wqa4pGdG7jpjC7C5uiKzKnhEBqchBe");
pub(super) const SHREDS_SINCE: u64 = 434_160_000;
pub(super) const VAT: Pubkey =
    Pubkey::from_str_const("VAT9huvhPjRN9cyrPytq9rwvEJ3J4ADtjdncgZRyANJ");
pub(super) const VAT_SINCE: u64 = 434_592_000;
pub(super) const ALPENGLOW: Pubkey =
    Pubkey::from_str_const("mustRekeyVm2QHYB3JPefBiU4BY3Z6JkW2k3Scw5GWP");
const OLD_SHREDS: Pubkey = Pubkey::from_str_const("shredXP8xLjJWp1AWh3gAFsFn4GSH1vohhCMDHw5koU");

const _: () = assert!(
    SHREDS_SINCE < VAT_SINCE
        && VAT_SINCE < BOOTSTRAP
        && BOOTSTRAP < FIRST - 1
        && FIRST == 435_456_000
        && END == 435_888_000
);

// commission::PRIOR already checks the SHREDS and VAT slots on every Bank.
pub(super) fn matches(bank: &Bank) -> bool {
    let set = &bank.feature_set;
    let flags = set.runtime_features();
    let active = bank.slot() >= FIRST;
    set.activated_slot(&KEY) == active.then_some(FIRST)
        && set.inactive().contains(&KEY) != active
        && flags.define_ltds_fee_only_semantics == active
        && flags.formalize_loaded_transaction_data_size
        && !set.inactive().contains(&FORMALIZE)
        && !set.inactive().contains(&SHREDS)
        && !set.inactive().contains(&VAT)
        && !set.is_active(&OLD_SHREDS)
        && !set.inactive().contains(&OLD_SHREDS)
        && [ALPENGLOW, BLOCK_LIMIT]
            .iter()
            .all(|id| !set.is_active(id) && set.inactive().contains(id))
}

fn pending(bank: &Bank, id: &Pubkey, slot: u64) -> bool {
    bank.get_account(id).is_some_and(|request| {
        request.owner() == &FEATURE_PROGRAM
            && !request.executable()
            && request.lamports() > 0
            && request.data() == [0; 9]
    }) && bank.compute_pending_activation_slot(id) == Some(slot)
}

// Read accounts at restore, on both sides of the crossing and at final freeze.
pub(super) fn check_boundary(bank: &Bank) -> bool {
    let set = &bank.feature_set;
    let terminal = bank.slot() == END - 1;
    if !matches(bank)
        || set
            .active()
            .iter()
            .any(|(id, slot)| *id != KEY && *slot > BOOTSTRAP)
        || !set
            .activated_slot(&FORMALIZE)
            .is_some_and(|slot| activation_stored(bank, &FORMALIZE, slot))
        || set.inactive().iter().any(|id| {
            *id != KEY
                && !(terminal && *id == BLOCK_LIMIT)
                && bank.compute_pending_activation_slot(id).is_some()
        })
        || [OLD_SHREDS, ALPENGLOW].iter().any(|id| {
            bank.get_account(id)
                .is_some_and(|a| a.owner() == &FEATURE_PROGRAM)
        })
        || (!terminal && bank.get_account(&BLOCK_LIMIT).is_some())
    {
        return false;
    }

    match bank.slot() {
        BOOTSTRAP => bank.get_account(&KEY).is_none() || pending(bank, &KEY, FIRST),
        slot if slot == FIRST - 1 => bank.is_frozen() && pending(bank, &KEY, FIRST),
        FIRST => activation_stored(bank, &KEY, FIRST),
        _ => terminal && bank.is_frozen() && activation_stored(bank, &KEY, FIRST),
    }
}

pub(super) fn pending_block_limit(bank: &Bank) -> bool {
    pending(bank, &BLOCK_LIMIT, END)
}
