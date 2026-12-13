//! Each private epoch 229 worker has one authenticated bootstrap and terminal checkpoint.
#[cfg(all(
    feature = "epoch229-hourly-window-98986209-bank98979572",
    feature = "epoch229-hourly-window-98947808"
))]
compile_error!("the cold 98978468 bootstrap cannot use the retained 98939266 profile");
pub(crate) const ENABLED: bool = cfg!(any(
    feature = "epoch229-called-program-demotion",
    feature = "epoch229-hourly-transaction-demotion",
));
#[cfg(not(feature = "epoch229-hourly-transaction-demotion"))]
pub(crate) const BOOTSTRAP_SLOT: u64 = 98_927_417;
#[cfg(not(feature = "epoch229-hourly-transaction-demotion"))]
pub(crate) const END_EXCLUSIVE: u64 = 98_939_267;

#[cfg(feature = "epoch229-hourly-transaction-demotion")]
pub(crate) const BOOTSTRAP_SLOT: u64 = if cfg!(feature = "epoch229-hourly-window-98986209-bank98979572") {
    98_978_468
} else {
    98_939_266
};
#[cfg(all(
    feature = "epoch229-hourly-transaction-demotion",
    not(feature = "epoch229-hourly-window-98947808")
))]
pub(crate) const END_EXCLUSIVE: u64 = if cfg!(feature = "epoch229-hourly-window-99001853-retained") {
    99_001_854
} else if cfg!(feature = "epoch229-hourly-window-98994104-retained") {
    98_994_105
} else if cfg!(feature = "epoch229-hourly-window-98986209-bank98979572") {
    98_986_210
} else {
    98_940_236
};
#[cfg(feature = "epoch229-hourly-window-98947808")]
pub(crate) const END_EXCLUSIVE: u64 = if cfg!(feature = "epoch229-hourly-window-98986209-retained") {
    98_986_210
} else if cfg!(feature = "epoch229-hourly-window-98978468-retained") {
    98_978_469
} else if cfg!(feature = "epoch229-hourly-window-98970796-retained") {
    98_970_797
} else if cfg!(feature = "epoch229-hourly-window-98962939-retained") {
    98_962_940
} else if cfg!(feature = "epoch229-hourly-window-98955115-retained") {
    98_955_116
} else {
    98_947_809
};

pub(crate) fn validate_snapshot(slot: u64) -> Result<(), String> {
    if slot != BOOTSTRAP_SLOT {
        return Err(format!(
            "epoch 229 demotion requires the exact cold snapshot {}",
            BOOTSTRAP_SLOT
        ));
    }
    Ok(())
}

#[cfg(any(feature = "epoch229-hourly-transaction-demotion", feature = "epoch230-hourly-transaction-demotion"))]
pub(crate) fn find_hourly_transaction(
    slot: u64,
    wires: &[Vec<u8>],
    transactions: &[solana_sdk::transaction::Transaction],
) -> Result<Option<usize>, String> {
    use solana_sdk::message::epoch229_hourly_demotion::{MESSAGE_OFFSET, SIGNED_MESSAGES};
    let mut target = None;
    for (index, (wire, transaction)) in wires.iter().zip(transactions).enumerate() {
        let signature = transaction.signatures.first().map(|signature| signature.as_ref());
        let selected = SIGNED_MESSAGES.iter().find(|(signed_slot, expected, _)| {
            signature == Some(&expected[1..MESSAGE_OFFSET])
                || (slot == *signed_slot && wire.get(MESSAGE_OFFSET..) == Some(&expected[MESSAGE_OFFSET..]))
        });
        if let Some((signed_slot, expected, _)) = selected {
            if slot != *signed_slot || wire.as_slice() != &expected[..] || target.is_some() {
                return Err("unexpected or duplicate scoped Token transaction".into());
            }
            transaction
                .verify()
                .map_err(|error| format!("scoped transaction signature: {}", error))?;
            target = Some(index);
        }
    }
    Ok(target)
}
