//! SIMD-0337 affects the feature account at the E1005 boundary. The CAR
//! contains entries, so replay never applies a shred placement filter here.
use super::{
    BOOTSTRAP, Bank, END, FEATURE_PROGRAM, FIRST, Pubkey, ReadableAccount, activation_stored,
};

const _: () = assert!(BOOTSTRAP < FIRST - 1 && FIRST == 434_160_000 && END == 434_592_000);
pub(super) const KEY: Pubkey =
    Pubkey::from_str_const("disCA4efguFL6Wqa4pGdG7jpjC7C5uiKzKnhEBqchBe");
const OLD: Pubkey = Pubkey::from_str_const("shredXP8xLjJWp1AWh3gAFsFn4GSH1vohhCMDHw5koU");

// Cheap checks on every Bank, including skipped-slot transitions.
pub(super) fn matches(bank: &Bank) -> bool {
    let active = bank.slot() >= FIRST;
    let set = &bank.feature_set;
    set.activated_slot(&KEY) == active.then_some(FIRST)
        && set.inactive().contains(&KEY) != active
        && !set.is_active(&OLD)
        && !set.inactive().contains(&OLD)
}

// Read feature accounts only on restore and on both sides of the crossing.
pub(super) fn check_boundary(bank: &Bank) -> bool {
    if !matches(bank)
        || bank
            .feature_set
            .active()
            .iter()
            .any(|(id, slot)| *id != KEY && *slot > BOOTSTRAP)
    {
        return false;
    }
    if bank.slot() == FIRST {
        return activation_stored(bank, &KEY, FIRST);
    }
    // The activation request may arrive after the snapshot. Once present
    // it must be the canonical pending account, never an early activation.
    let Some(request) = bank.get_account(&KEY) else {
        return bank.slot() == BOOTSTRAP;
    };
    if request.owner() != &FEATURE_PROGRAM
        || request.executable()
        || request.lamports() == 0
        || request.data() != [0; 9]
        || bank.compute_pending_activation_slot(&KEY) != Some(FIRST)
    {
        return false;
    }
    bank.slot() == BOOTSTRAP
        || (bank.slot() == FIRST - 1
            && bank.is_frozen()
            && bank
                .feature_set
                .inactive()
                .iter()
                .all(|id| *id == KEY || bank.compute_pending_activation_slot(id).is_none()))
}
