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

#[cfg(feature = "epoch229-bank-98965860")]
pub const NINTH_SLOT: u64 = 98_965_860;
#[cfg(feature = "epoch229-bank-98965860")]
pub const NINTH_WIRE: &[u8; 625] = include_bytes!("../../../../fixtures/epoch229-98965860-tx542.bin");

#[cfg(feature = "epoch229-bank-98966282")]
pub const TENTH_SLOT: u64 = 98_966_282;
#[cfg(feature = "epoch229-bank-98966282")]
pub const TENTH_WIRE: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98966282-tx692.bin");

#[cfg(feature = "epoch229-bank-98971814")]
pub const ELEVENTH_SLOT: u64 = 98_971_814;
#[cfg(feature = "epoch229-bank-98971814")]
pub const ELEVENTH_WIRE: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98971814-tx174.bin");

#[cfg(feature = "epoch229-bank-98972164")]
pub const TWELFTH_SLOT: u64 = 98_972_164;
#[cfg(feature = "epoch229-bank-98972164")]
pub const TWELFTH_WIRE: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98972164-tx108.bin");

#[cfg(feature = "epoch229-bank-98975264")]
pub const THIRTEENTH_SLOT: u64 = 98_975_264;
#[cfg(feature = "epoch229-bank-98975264")]
pub const THIRTEENTH_WIRE: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98975264-tx116.bin");

#[cfg(feature = "epoch229-bank-98977565")]
pub const FOURTEENTH_SLOT: u64 = 98_977_565;
#[cfg(feature = "epoch229-bank-98977565")]
pub const FOURTEENTH_WIRE: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98977565-tx2316.bin");

#[cfg(feature = "epoch229-bank-98978313")]
pub const FIFTEENTH_SLOT: u64 = 98_978_313;
#[cfg(feature = "epoch229-bank-98978313")]
pub const FIFTEENTH_WIRE: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98978313-tx148.bin");

#[cfg(feature = "epoch229-bank-98979572")]
pub const SLOT_98979572: u64 = 98_979_572;
#[cfg(feature = "epoch229-bank-98979572")]
pub const WIRE_98979572: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98979572-tx1060.bin");

#[cfg(feature = "epoch229-bank-98981869")]
pub const SLOT_98981869: u64 = 98_981_869;
#[cfg(feature = "epoch229-bank-98981869")]
pub const WIRE_98981869: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98981869-tx116.bin");

#[cfg(feature = "epoch229-bank-98984299")]
pub const SLOT_98984299: u64 = 98_984_299;
#[cfg(feature = "epoch229-bank-98984299")]
pub const WIRE_98984299: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98984299-tx267.bin");

#[cfg(feature = "epoch229-bank-98985338")]
pub const SLOT_98985338: u64 = 98_985_338;
#[cfg(feature = "epoch229-bank-98985338")]
pub const WIRE_98985338: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98985338-tx481.bin");

#[cfg(feature = "epoch229-bank-98989414")]
pub const SLOT_98989414: u64 = 98_989_414;
#[cfg(feature = "epoch229-bank-98989414")]
pub const WIRE_98989414: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98989414-tx97.bin");

#[cfg(feature = "epoch229-bank-98989675")]
pub const SLOT_98989675: u64 = 98_989_675;
#[cfg(feature = "epoch229-bank-98989675")]
pub const WIRE_98989675: &[u8; 415] = include_bytes!("../../../../fixtures/epoch229-98989675-tx469.bin");

#[cfg(feature = "epoch229-hourly-transaction-demotion")]
pub const SIGNED_MESSAGES: &[(u64, &[u8], usize)] = &[
    (SLOT, WIRE, 3),
    (LATER_SLOT, LATER_WIRE, 3),
    (THIRD_SLOT, THIRD_WIRE, 3),
    (FOURTH_SLOT, FOURTH_WIRE, 3),
    (FIFTH_SLOT, FIFTH_WIRE, 3),
    (SIXTH_SLOT, SIXTH_WIRE, 3),
    (SEVENTH_SLOT, SEVENTH_WIRE, 3),
    (EIGHTH_SLOT, EIGHTH_WIRE, 3),
    #[cfg(feature = "epoch229-bank-98965860")]
    (NINTH_SLOT, NINTH_WIRE, 8),
    #[cfg(feature = "epoch229-bank-98966282")]
    (TENTH_SLOT, TENTH_WIRE, 3),
    #[cfg(feature = "epoch229-bank-98971814")]
    (ELEVENTH_SLOT, ELEVENTH_WIRE, 3),
    #[cfg(feature = "epoch229-bank-98972164")]
    (TWELFTH_SLOT, TWELFTH_WIRE, 3),
    #[cfg(feature = "epoch229-bank-98975264")]
    (THIRTEENTH_SLOT, THIRTEENTH_WIRE, 3),
    #[cfg(feature = "epoch229-bank-98977565")]
    (FOURTEENTH_SLOT, FOURTEENTH_WIRE, 3),
    #[cfg(feature = "epoch229-bank-98978313")]
    (FIFTEENTH_SLOT, FIFTEENTH_WIRE, 3),
    #[cfg(feature = "epoch229-bank-98979572")]
    (SLOT_98979572, WIRE_98979572, 3),
    #[cfg(feature = "epoch229-bank-98981869")]
    (SLOT_98981869, WIRE_98981869, 3),
    #[cfg(feature = "epoch229-bank-98984299")]
    (SLOT_98984299, WIRE_98984299, 3),
    #[cfg(feature = "epoch229-bank-98985338")]
    (SLOT_98985338, WIRE_98985338, 3),
    #[cfg(feature = "epoch229-bank-98989414")]
    (SLOT_98989414, WIRE_98989414, 3),
    #[cfg(feature = "epoch229-bank-98989675")]
    (SLOT_98989675, WIRE_98989675, 3),
];

#[cfg(all(feature = "epoch229-hourly-transaction-demotion", feature = "epoch230-hourly-transaction-demotion"))]
compile_error!("epoch 229 and 230 scoped transaction demotion are mutually exclusive");

#[cfg(feature = "epoch230-hourly-transaction-demotion")]
pub const EPOCH230_SLOT: u64 = if cfg!(feature = "epoch230-hourly-99641735") {
    99_635_808
} else {
    99_605_380
};
#[cfg(feature = "epoch230-hourly-transaction-demotion")]
pub const EPOCH230_WIRE: &[u8; 625] = if cfg!(feature = "epoch230-hourly-99641735") {
    include_bytes!("../../../../fixtures/epoch230-99635808-tx1370.bin")
} else {
    include_bytes!("../../../../fixtures/epoch230-99605380-tx1275.bin")
};

#[cfg(all(feature = "epoch230-hourly-transaction-demotion", not(feature = "epoch229-hourly-transaction-demotion")))]
pub const SIGNED_MESSAGES: &[(u64, &[u8], usize)] = &[(EPOCH230_SLOT, EPOCH230_WIRE, 8)];

mod token {
    crate::declare_id!("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA");
}

thread_local! {
    static ACTIVE: Cell<(*const Message, usize)> = Cell::new((ptr::null(), 0));
}

pub(super) fn selected(message: &Message, index: usize) -> bool {
    ACTIVE.with(|active| {
        let (selected_message, selected_index) = active.get();
        index == selected_index && ptr::eq(selected_message, message)
    })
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
    let (expected, token_index) = SIGNED_MESSAGES
        .iter()
        .find_map(|&(signed_slot, expected, index)| (signed_slot == slot).then(|| (expected, index)))
        .ok_or("scoped signed Token transaction slot differs")?;
    if wire != &expected[..]
        || message.serialize().as_slice() != &expected[MESSAGE_OFFSET..]
        || message.account_keys.get(token_index) != Some(&token::id())
        || message.program_index(1) != Some(token_index)
    {
        return Err("scoped signed Token transaction binding differs");
    }

    type Match = (*const Message, usize);
    struct Restore<'a>(&'a Cell<Match>, Match);
    impl Drop for Restore<'_> {
        fn drop(&mut self) {
            self.0.set(self.1);
        }
    }

    Ok(ACTIVE.with(|active| {
        let _restore = Restore(active, active.replace((message, token_index)));
        commit()
    }))
}
