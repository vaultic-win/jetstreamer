//! E1009 raises the block limit to 100M CU. SIMD-0306 was already active,
//! so Agave also recalculates the writable-account limit on the same Bank.
use super::{
    BOOTSTRAP, Bank, END, FEATURE_PROGRAM, FIRST, Pubkey, ReadableAccount, activation_stored,
};

pub(super) const KEY: Pubkey =
    Pubkey::from_str_const("P1BCUMpAC7V2GRBRiJCNUgpMyWZhoqt3LKo712ePqsz");
pub(super) const ACCOUNT_LIMIT: Pubkey =
    Pubkey::from_str_const("htsptAwi2yRoZH83SKaUXykeZGtZHgxkS2QwW1pssR8");
pub(super) const ACCOUNT_LIMIT_SINCE: u64 = 379_296_000;
pub(super) const LTDS: Pubkey =
    Pubkey::from_str_const("LTDSzjZKFJMKHYpNycG1FrWwGGTaFFwqEFjB5GGLNVD");
pub(super) const LTDS_SINCE: u64 = 435_456_000;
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
    ACCOUNT_LIMIT_SINCE < SHREDS_SINCE
        && SHREDS_SINCE < VAT_SINCE
        && VAT_SINCE < LTDS_SINCE
        && LTDS_SINCE < BOOTSTRAP
        && BOOTSTRAP < FIRST - 1
        && FIRST == 435_888_000
        && END == 436_320_000
);

// commission::PRIOR checks the activation slots of the earlier features.
// Read the actual limits under one guard. The tracker is rebuilt on restore
// and each child inherits limits separately from its feature set.
pub(super) fn matches(bank: &Bank) -> bool {
    let set = &bank.feature_set;
    let flags = set.runtime_features();
    let active = bank.slot() >= FIRST;
    let (block, account) = if active {
        (100_000_000, 40_000_000)
    } else {
        (60_000_000, 24_000_000)
    };
    set.activated_slot(&KEY) == active.then_some(FIRST)
        && set.inactive().contains(&KEY) != active
        && flags.define_ltds_fee_only_semantics
        && flags.formalize_loaded_transaction_data_size
        && [FORMALIZE, SHREDS, VAT, LTDS, ACCOUNT_LIMIT]
            .iter()
            .all(|id| !set.inactive().contains(id))
        && !set.is_active(&OLD_SHREDS)
        && !set.inactive().contains(&OLD_SHREDS)
        && !set.is_active(&ALPENGLOW)
        && set.inactive().contains(&ALPENGLOW)
        && bank.read_cost_tracker().is_ok_and(|tracker| {
            tracker.get_block_limit() == block
                && tracker.get_account_limit() == account
                && tracker.get_vote_limit() == 36_000_000
        })
}

fn pending(bank: &Bank) -> bool {
    bank.get_account(&KEY).is_some_and(|request| {
        request.owner() == &FEATURE_PROGRAM
            && !request.executable()
            && request.lamports() > 0
            && request.data() == [0; 9]
    }) && bank.compute_pending_activation_slot(&KEY) == Some(FIRST)
}

// Read accounts at restore, on both sides of the crossing and at final freeze.
pub(super) fn check_boundary(bank: &Bank) -> bool {
    let set = &bank.feature_set;
    if !matches(bank)
        || set
            .active()
            .iter()
            .any(|(id, slot)| *id != KEY && *slot > BOOTSTRAP)
        || !set
            .activated_slot(&FORMALIZE)
            .is_some_and(|slot| activation_stored(bank, &FORMALIZE, slot))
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

    match bank.slot() {
        BOOTSTRAP => bank.get_account(&KEY).is_none() || pending(bank),
        slot if slot == FIRST - 1 => bank.is_frozen() && pending(bank),
        FIRST => activation_stored(bank, &KEY, FIRST),
        slot => slot == END - 1 && bank.is_frozen() && activation_stored(bank, &KEY, FIRST),
    }
}
