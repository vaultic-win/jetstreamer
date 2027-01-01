//! E1007 retains SIMD-0337 and SIMD-0357. LTDS can be requested during
//! replay, but the Bank which will process that request is outside E1007.
use super::{BOOTSTRAP, Bank, END, FEATURE_PROGRAM, FIRST, Pubkey, ReadableAccount};

pub(super) const SHREDS: Pubkey =
    Pubkey::from_str_const("disCA4efguFL6Wqa4pGdG7jpjC7C5uiKzKnhEBqchBe");
pub(super) const SHREDS_SINCE: u64 = 434_160_000;
pub(super) const VAT: Pubkey =
    Pubkey::from_str_const("VAT9huvhPjRN9cyrPytq9rwvEJ3J4ADtjdncgZRyANJ");
pub(super) const VAT_SINCE: u64 = 434_592_000;
pub(super) const LTDS: Pubkey =
    Pubkey::from_str_const("LTDSzjZKFJMKHYpNycG1FrWwGGTaFFwqEFjB5GGLNVD");
pub(super) const ALPENGLOW: Pubkey =
    Pubkey::from_str_const("mustRekeyVm2QHYB3JPefBiU4BY3Z6JkW2k3Scw5GWP");
const OLD_SHREDS: Pubkey = Pubkey::from_str_const("shredXP8xLjJWp1AWh3gAFsFn4GSH1vohhCMDHw5koU");

const _: () = assert!(
    SHREDS_SINCE < VAT_SINCE
        && VAT_SINCE < BOOTSTRAP
        && BOOTSTRAP < FIRST - 1
        && FIRST == 435_024_000
        && END == 435_456_000
);

// commission::PRIOR checks the two active slots on every Bank.
pub(super) fn matches(bank: &Bank) -> bool {
    let set = &bank.feature_set;
    !set.inactive().contains(&SHREDS)
        && !set.inactive().contains(&VAT)
        && !set.is_active(&ALPENGLOW)
        && set.inactive().contains(&ALPENGLOW)
        && [OLD_SHREDS, LTDS]
            .iter()
            .all(|id| !set.is_active(id) && !set.inactive().contains(id))
}

pub(super) fn check_boundary(bank: &Bank) -> bool {
    let set = &bank.feature_set;
    matches(bank)
        && (bank.slot() != FIRST - 1 || bank.is_frozen())
        && set.active().values().all(|slot| *slot <= BOOTSTRAP)
        && set
            .inactive()
            .iter()
            .all(|id| bank.compute_pending_activation_slot(id).is_none())
        && [OLD_SHREDS, ALPENGLOW].iter().all(|id| {
            bank.get_account(id)
                .is_none_or(|a| a.owner() != &FEATURE_PROGRAM)
        })
        && (bank.slot() == END - 1 || bank.get_account(&LTDS).is_none())
}

// Agave can inspect a request by address without registering or activating it.
pub(super) fn pending_ltds(bank: &Bank) -> bool {
    bank.get_account(&LTDS).is_some_and(|request| {
        request.owner() == &FEATURE_PROGRAM
            && !request.executable()
            && request.lamports() > 0
            && request.data() == [0; 9]
    }) && bank.compute_pending_activation_slot(&LTDS) == Some(END)
}
