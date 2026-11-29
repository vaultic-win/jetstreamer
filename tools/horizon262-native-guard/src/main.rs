//! Exact-worker protective guard for the selected Foundation epoch.
#[path = "../../horizon265-native-guard/src/processes.rs"]
mod processes;
#[cfg(not(feature = "epoch263"))]
mod profile;
#[cfg(feature = "epoch263")]
#[path = "profile263.rs"]
mod profile;
#[path = "../../horizon261-native-guard/src/root_budget.rs"]
mod root_budget;
#[cfg(not(feature = "epoch263"))]
#[path = "../../horizon262-native-input/src/tmpfs.rs"]
mod tmpfs;
#[cfg(feature = "epoch263")]
#[path = "../../horizon262-native-input/src/tmpfs263.rs"]
mod tmpfs;
include!("../../horizon265-native-guard/src/shared.rs");
