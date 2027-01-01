//! The E1006 Bank activates the validator admission ticket (SIMD-0357).
//! Require the on-chain request and the activation written by Agave.
use super::{
    BOOTSTRAP, Bank, END, FEATURE_PROGRAM, FIRST, Pubkey, ReadableAccount, activation_stored,
};

pub(super) const KEY: Pubkey =
    Pubkey::from_str_const("VAT9huvhPjRN9cyrPytq9rwvEJ3J4ADtjdncgZRyANJ");
pub(super) const SHREDS: Pubkey =
    Pubkey::from_str_const("disCA4efguFL6Wqa4pGdG7jpjC7C5uiKzKnhEBqchBe");
pub(super) const SHREDS_SINCE: u64 = 434_160_000;
pub(super) const ALPENGLOW: Pubkey =
    Pubkey::from_str_const("mustRekeyVm2QHYB3JPefBiU4BY3Z6JkW2k3Scw5GWP");
const OLD_SHREDS: Pubkey = Pubkey::from_str_const("shredXP8xLjJWp1AWh3gAFsFn4GSH1vohhCMDHw5koU");

const _: () = assert!(
    SHREDS_SINCE < BOOTSTRAP && BOOTSTRAP < FIRST - 1 && FIRST == 434_592_000 && END == 435_024_000
);

// commission::PRIOR checks the real SIMD-0337 activation on every Bank.
pub(super) fn matches(bank: &Bank) -> bool {
    let set = &bank.feature_set;
    let active = bank.slot() >= FIRST;
    set.activated_slot(&KEY) == active.then_some(FIRST)
        && set.inactive().contains(&KEY) != active
        && !set.inactive().contains(&SHREDS)
        && !set.is_active(&OLD_SHREDS)
        && !set.inactive().contains(&OLD_SHREDS)
        && !set.is_active(&ALPENGLOW)
        && set.inactive().contains(&ALPENGLOW)
}

// Read accounts only on restore, the frozen parent and the opening Bank.
pub(super) fn check_boundary(bank: &Bank) -> bool {
    let set = &bank.feature_set;
    if !matches(bank)
        || set
            .active()
            .iter()
            .any(|(id, slot)| *id != KEY && *slot > BOOTSTRAP)
        || set
            .inactive()
            .iter()
            .any(|id| *id != KEY && bank.compute_pending_activation_slot(id).is_some())
        || [OLD_SHREDS, ALPENGLOW].iter().any(|id| {
            bank.get_account(id)
                .is_some_and(|a| a.owner() == &FEATURE_PROGRAM)
        })
    {
        return false;
    }

    if bank.slot() == FIRST {
        return activation_stored(bank, &KEY, FIRST);
    }
    // The request may arrive during warmup, but must exist before the crossing.
    let Some(request) = bank.get_account(&KEY) else {
        return bank.slot() == BOOTSTRAP;
    };
    (bank.slot() == BOOTSTRAP || (bank.slot() == FIRST - 1 && bank.is_frozen()))
        && request.owner() == &FEATURE_PROGRAM
        && !request.executable()
        && request.lamports() > 0
        && request.data() == [0; 9]
        && bank.compute_pending_activation_slot(&KEY) == Some(FIRST)
}
