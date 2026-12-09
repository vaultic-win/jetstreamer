//! Bind each epoch 230 candidate to its own snapshot and terminal checkpoint.
pub(crate) const ENABLED: bool = cfg!(any(
    feature = "epoch230-called-program-demotion",
    feature = "epoch230-hourly-transaction-demotion",
));
#[cfg(not(any(feature = "epoch230-vote-boundary-demotion", feature = "epoch230-hourly-transaction-demotion")))]
pub(crate) const BOOTSTRAP_SLOT: u64 = 99_359_376;
#[cfg(not(any(feature = "epoch230-vote-boundary-demotion", feature = "epoch230-hourly-transaction-demotion")))]
pub(crate) const END_EXCLUSIVE: u64 = 99_375_856;
#[cfg(all(
    feature = "epoch230-called-program-demotion",
    not(feature = "epoch230-vote-boundary-demotion")
))]
pub(crate) const BACKEND_ID: &str = "solana-v1.6.20-epoch230-called-program-demotion-candidate";

#[cfg(feature = "epoch230-vote-boundary-demotion")]
pub(crate) const BOOTSTRAP_SLOT: u64 = 99_430_284;
#[cfg(feature = "epoch230-vote-boundary-demotion")]
pub(crate) const END_EXCLUSIVE: u64 = 99_437_434;
#[cfg(feature = "epoch230-vote-boundary-demotion")]
pub(crate) const BACKEND_ID: &str = "solana-v1.6.20-epoch230-vote-boundary-demotion-candidate";

#[cfg(feature = "epoch230-hourly-transaction-demotion")]
pub(crate) const BOOTSTRAP_SLOT: u64 = if cfg!(feature = "epoch230-hourly-99641735") {
    99_633_916
} else {
    99_603_083
};
#[cfg(feature = "epoch230-hourly-transaction-demotion")]
pub(crate) const END_EXCLUSIVE: u64 =
    if cfg!(feature = "epoch230-hourly-99641735") {
        99_641_736
    } else if option_env!("JETSTREAMER_EPOCH230_99633916_RETAINED").is_some() {
        99_633_917
    } else if option_env!("JETSTREAMER_EPOCH230_99625903_RETAINED").is_some() {
        99_625_904
    } else if option_env!("JETSTREAMER_EPOCH230_99618434_RETAINED").is_some() {
        99_618_435
    } else {
        99_610_875
    };
#[cfg(feature = "epoch230-hourly-transaction-demotion")]
pub(crate) const BACKEND_ID: &str = if cfg!(feature = "epoch230-hourly-99641735") {
    "solana-v1.6.20-epoch230-hourly-99641735-candidate"
} else {
    "solana-v1.6.20-epoch230-hourly-transaction-demotion-candidate"
};

pub(crate) fn validate_snapshot(slot: u64) -> Result<(), String> {
    if slot != BOOTSTRAP_SLOT {
        return Err(format!(
            "epoch 230 demotion requires the exact cold snapshot {}",
            BOOTSTRAP_SLOT
        ));
    }
    Ok(())
}
