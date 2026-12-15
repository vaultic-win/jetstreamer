//! Numeric-only replay telemetry shared with generation-supervisor.
//! A record describes the parent replay process, never a durable checkpoint.
use serde::{Deserialize, Serialize};

pub const FD_ENV: &str = "JETSTREAMER_REPLAY_TRACE_FD";
pub const FAILURE_PREFIX: &[u8] = b"replay counters on failure ";
pub const MAX_FRAME: usize = 1536;

#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Entry {
    pub slot: u64,
    pub entry: u64,
    pub tx_start: u64,
    pub tx_count: u64,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Stage {
    Start,
    Execute,
    Verify,
    Applied,
    Sample,
    Failure,
}

#[derive(Clone, Copy, Debug, Default, Eq, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Counts {
    pub latest_slot: u64,
    pub last_tx_slot: u64,
    pub last_entry_slot: u64,
    pub last_block_meta_slot: u64,
    pub last_account_update_slot: u64,
    pub tx_count: u64,
    pub account_update_count: u64,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Frame {
    pub version: u8,
    pub seq: u64,
    pub epoch: u64,
    pub stage: Stage,
    /// The most recent entry transition, retained across samples and failures.
    /// None until this member has started processing entries.
    pub activity: Option<Stage>,
    pub current: Option<Entry>,
    pub applied: Option<Entry>,
    pub counts: Counts,
}
