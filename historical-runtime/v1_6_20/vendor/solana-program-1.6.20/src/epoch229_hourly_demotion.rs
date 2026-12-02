//! Select the exact signed messages with a historical read-only invoked Token account.
use super::Message;
use std::{cell::Cell, ptr};

pub const SLOT: u64 = 98_939_329;
pub const WIRE: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98939329-tx392.bin");
// The legacy fixture has one compact-length byte and a single 64-byte signature.
pub const MESSAGE_OFFSET: usize = 65;
pub const LATER_SLOT: u64 = 98_940_329;
pub const LATER_WIRE: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98940329-tx851.bin");

pub const THIRD_SLOT: u64 = 98_941_808;
pub const THIRD_WIRE: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98941808-tx1520.bin");

pub const FOURTH_SLOT: u64 = 98_944_218;
pub const FOURTH_WIRE: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98944218-tx730.bin");

pub const FIFTH_SLOT: u64 = 98_947_168;
pub const FIFTH_WIRE: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98947168-tx577.bin");

pub const SIXTH_SLOT: u64 = 98_949_359;
pub const SIXTH_WIRE: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98949359-tx23.bin");

pub const SEVENTH_SLOT: u64 = 98_956_025;
pub const SEVENTH_WIRE: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98956025-tx2692.bin");
pub const EIGHTH_SLOT: u64 = 98_957_070;
pub const EIGHTH_WIRE: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98957070-tx736.bin");

pub const SIGNED_MESSAGES: [(u64, &[u8; 415]); 8] = [
    (SLOT, WIRE),
    (LATER_SLOT, LATER_WIRE),
    (THIRD_SLOT, THIRD_WIRE),
    (FOURTH_SLOT, FOURTH_WIRE),
    (FIFTH_SLOT, FIFTH_WIRE),
    (SIXTH_SLOT, SIXTH_WIRE),
    (SEVENTH_SLOT, SEVENTH_WIRE),
    (EIGHTH_SLOT, EIGHTH_WIRE),
];
const TOKEN_INDEX: usize = 3;

mod token {
    crate::declare_id!("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA");
}

thread_local! {
    static ACTIVE: Cell<*const Message> = Cell::new(ptr::null());
}

pub(super) fn selected(message: &Message, index: usize) -> bool {
    index == TOKEN_INDEX && ACTIVE.with(|active| ptr::eq(active.get(), message))
}

/// The native Bank borrows this same message for lock probes, execution, writeback and unlock
/// on the commit thread. The pointer is only compared, never dereferenced. Peers in the same
/// batch (including another copy of the message) keep their original writability.
pub fn with_signed_message<T>(
    slot: u64,
    wire: &[u8],
    message: &Message,
    commit: impl FnOnce() -> T,
) -> Result<T, &'static str> {
    let expected = SIGNED_MESSAGES
        .iter()
        .find_map(|(signed_slot, expected)| (*signed_slot == slot).then(|| *expected))
        .ok_or("epoch 229 hourly signed Token transaction slot differs")?;
    if wire != &expected[..]
        || message.serialize().as_slice() != &expected[MESSAGE_OFFSET..]
        || message.account_keys.get(TOKEN_INDEX) != Some(&token::id())
        || message.program_index(1) != Some(TOKEN_INDEX)
    {
        return Err("epoch 229 hourly signed Token transaction binding differs");
    }

    struct Restore<'a>(&'a Cell<*const Message>, *const Message);
    impl Drop for Restore<'_> {
        fn drop(&mut self) {
            self.0.set(self.1);
        }
    }

    Ok(ACTIVE.with(|active| {
        let _restore = Restore(active, active.replace(message));
        commit()
    }))
}
