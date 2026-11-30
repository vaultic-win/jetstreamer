//! Select the one signed message whose invoked Token account is read-only at this boundary.
use super::Message;
use std::{cell::Cell, ptr};

pub const SLOT: u64 = 98_939_329;
pub const WIRE: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98939329-tx392.bin");
// The legacy fixture has one compact-length byte and a single 64-byte signature.
pub const MESSAGE_OFFSET: usize = 65;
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
    if slot != SLOT
        || wire != &WIRE[..]
        || message.serialize().as_slice() != &WIRE[MESSAGE_OFFSET..]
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
