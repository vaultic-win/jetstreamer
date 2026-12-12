//! Keep the cold qualification and the checkpoint continuation separately bounded.
#[cfg(not(feature = "epoch231-checkpoint-continuation"))]
pub(crate) const BOOTSTRAP_SLOT: u64 = 99_791_404;
#[cfg(not(feature = "epoch231-checkpoint-continuation"))]
pub(crate) const END_EXCLUSIVE: u64 = 99_803_090;
#[cfg(not(feature = "epoch231-checkpoint-continuation"))]
pub(crate) const BACKEND_ID: &str = "solana-v1.6.20-epoch231-called-program-demotion-candidate";

#[cfg(all(
    feature = "epoch231-checkpoint-continuation",
    not(any(
        feature = "epoch231-checkpoint-99849803",
        feature = "epoch231-checkpoint-99857650",
        feature = "epoch231-checkpoint-99865367",
        feature = "epoch231-checkpoint-99873490",
        feature = "epoch231-checkpoint-99881173",
        feature = "epoch231-checkpoint-99888826",
        feature = "epoch231-checkpoint-99896114",
        feature = "epoch231-checkpoint-99904088",
        feature = "epoch231-checkpoint-99911642",
        feature = "epoch231-checkpoint-99919374",
        feature = "epoch231-retained-99934488",
        feature = "epoch231-retained-99941839",
        feature = "epoch231-retained-99950049",
        feature = "epoch231-retained-99958116"
    ))
))]
pub(crate) const BOOTSTRAP_SLOT: u64 = 99_803_089;
// The 231–232 cohort must run through epoch 232 after checking root 100,655,540.
#[cfg(all(
    feature = "epoch231-checkpoint-continuation",
    not(any(
        feature = "epoch231-checkpoint-99849803",
        feature = "epoch231-checkpoint-99857650",
        feature = "epoch231-checkpoint-99865367",
        feature = "epoch231-checkpoint-99873490",
        feature = "epoch231-checkpoint-99881173",
        feature = "epoch231-checkpoint-99888826",
        feature = "epoch231-checkpoint-99896114",
        feature = "epoch231-checkpoint-99904088",
        feature = "epoch231-checkpoint-99911642",
        feature = "epoch231-checkpoint-99919374",
        feature = "epoch231-retained-99934488",
        feature = "epoch231-retained-99941839",
        feature = "epoch231-retained-99950049",
        feature = "epoch231-retained-99958116"
    ))
))]
pub(crate) const END_EXCLUSIVE: u64 = 100_656_000;

#[cfg(feature = "epoch231-checkpoint-99849803")]
pub(crate) const BOOTSTRAP_SLOT: u64 = 99_841_973;
#[cfg(feature = "epoch231-checkpoint-99849803")]
pub(crate) const END_EXCLUSIVE: u64 = 99_849_804;

#[cfg(feature = "epoch231-checkpoint-99857650")]
pub(crate) const BOOTSTRAP_SLOT: u64 = 99_849_803;
#[cfg(feature = "epoch231-checkpoint-99857650")]
pub(crate) const END_EXCLUSIVE: u64 = 99_857_651;
#[cfg(feature = "epoch231-checkpoint-99865367")]
pub(crate) const BOOTSTRAP_SLOT: u64 = 99_857_650;
#[cfg(feature = "epoch231-checkpoint-99865367")]
pub(crate) const END_EXCLUSIVE: u64 = 99_865_368;
#[cfg(feature = "epoch231-checkpoint-99873490")]
pub(crate) const BOOTSTRAP_SLOT: u64 = 99_865_367;
#[cfg(feature = "epoch231-checkpoint-99873490")]
pub(crate) const END_EXCLUSIVE: u64 = 99_873_491;
#[cfg(feature = "epoch231-checkpoint-99881173")]
pub(crate) const BOOTSTRAP_SLOT: u64 = 99_873_490;
#[cfg(feature = "epoch231-checkpoint-99881173")]
pub(crate) const END_EXCLUSIVE: u64 = 99_881_174;
#[cfg(feature = "epoch231-checkpoint-99888826")]
pub(crate) const BOOTSTRAP_SLOT: u64 = 99_873_490;
#[cfg(feature = "epoch231-checkpoint-99888826")]
pub(crate) const END_EXCLUSIVE: u64 = 99_888_827;
#[cfg(feature = "epoch231-checkpoint-99896114")]
pub(crate) const BOOTSTRAP_SLOT: u64 = 99_873_490;
#[cfg(feature = "epoch231-checkpoint-99896114")]
pub(crate) const END_EXCLUSIVE: u64 = 99_896_115;
#[cfg(feature = "epoch231-checkpoint-99904088")]
pub(crate) const BOOTSTRAP_SLOT: u64 = 99_873_490;
#[cfg(feature = "epoch231-checkpoint-99904088")]
pub(crate) const END_EXCLUSIVE: u64 = 99_904_089;
#[cfg(feature = "epoch231-checkpoint-99911642")]
pub(crate) const BOOTSTRAP_SLOT: u64 = 99_873_490;
#[cfg(feature = "epoch231-checkpoint-99911642")]
pub(crate) const END_EXCLUSIVE: u64 = 99_911_643;
#[cfg(feature = "epoch231-checkpoint-99919374")]
pub(crate) const BOOTSTRAP_SLOT: u64 = 99_873_490;
#[cfg(feature = "epoch231-checkpoint-99919374")]
pub(crate) const END_EXCLUSIVE: u64 = 99_919_375;
#[cfg(feature = "epoch231-retained-99934488")]
pub(crate) const BOOTSTRAP_SLOT: u64 = 99_919_374;
#[cfg(feature = "epoch231-retained-99934488")]
pub(crate) const END_EXCLUSIVE: u64 = 99_934_489;
#[cfg(feature = "epoch231-retained-99941839")]
pub(crate) const BOOTSTRAP_SLOT: u64 = 99_919_374;
#[cfg(feature = "epoch231-retained-99941839")]
pub(crate) const END_EXCLUSIVE: u64 = 99_941_840;
#[cfg(feature = "epoch231-retained-99950049")]
pub(crate) const BOOTSTRAP_SLOT: u64 = 99_919_374;
#[cfg(feature = "epoch231-retained-99950049")]
pub(crate) const END_EXCLUSIVE: u64 = 99_950_050;

#[cfg(feature = "epoch231-retained-99958116")]
pub(crate) const BOOTSTRAP_SLOT: u64 = 99_919_374;
#[cfg(feature = "epoch231-retained-99958116")]
pub(crate) const END_EXCLUSIVE: u64 = 99_958_117;

#[cfg(feature = "epoch231-checkpoint-continuation")]
pub(crate) const BACKEND_ID: &str = "solana-v1.6.20-epoch231-checkpoint-continuation-candidate";

pub(crate) fn validate_snapshot(slot: u64) -> Result<(), String> {
    if slot != BOOTSTRAP_SLOT {
        return Err(format!(
            "epoch 231 candidate requires snapshot {}",
            BOOTSTRAP_SLOT
        ));
    }
    Ok(())
}
