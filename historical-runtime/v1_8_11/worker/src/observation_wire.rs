//! Shared by the v1.8.11 worker and the evidence reader. This separate
//! datagram never changes historical IPC. All keys and hashes are lowercase
//! hexadecimal encodings of 32 bytes. No arbitrary diagnostic text is valid.
use serde::{Deserialize, Serialize};

pub const FD_ENV: &str = "JETSTREAMER_WORKER_TRACE_FD";
pub const MAX_FRAME: usize = 4096;
pub const MAX_KEYS: usize = 8;
pub const MAX_VOTE_SLOTS: usize = 32;

/// Pre-execution position. A tick has count zero and offset zero. A wave
/// identifies a half-open range within the entry, before the Bank executes it.
#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Cursor {
    pub version: u8,
    pub slot: u64,
    pub parent_slot: u64,
    pub entry: u64,
    pub offset: u64,
    pub count: u64,
}

impl Cursor {
    pub fn valid(&self) -> bool {
        self.version == 1
            && self.parent_slot <= self.slot
            && (self.count != 0 || self.offset == 0)
            && self.offset.checked_add(self.count).is_some()
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Observation {
    pub version: u8,
    pub slot: u64,
    pub entry: u64,
    pub offset: u64,
    pub signature_sha256: String,
    pub instruction_index: u8,
    pub error: InstructionError,
    pub program_id: String,
    pub instruction_data_sha256: String,
    pub account_count: u16,
    pub accounts_sha256: String,
    pub accounts: Vec<Account>,
    pub bank_slot: u64,
    pub parent_slot: u64,
    pub parent_hash: String,
    pub vote: Option<Vote>,
    pub vm: Option<Vm>,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Account {
    pub index: u8,
    pub key: String,
    pub signer: bool,
    pub writable: bool,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Vote {
    pub slot_count: u16,
    /// The tail preserves the last slot even when a malformed vote is long.
    pub slots: Vec<u64>,
    pub hash: String,
    /// The bank's SlotHashes value for the last slot, if present.
    pub slot_hash: Option<String>,
    pub status: VoteStatus,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub enum VoteStatus {
    Empty,
    Unavailable,
    Missing,
    Match,
    Mismatch,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Vm {
    pub program_id: String,
    pub kind: String,
    pub syscall: Option<String>,
    pub invoke_depth: u64,
    pub pc: Option<u64>,
    pub units_before: u64,
    pub units_after: u64,
    pub use_jit: bool,
}

// Exactly the normalized historical InstructionError vocabulary. The
// historical BorshIoError payload and VM error strings are never serialized.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub enum InstructionError {
    GenericError,
    InvalidArgument,
    InvalidInstructionData,
    InvalidAccountData,
    AccountDataTooSmall,
    InsufficientFunds,
    IncorrectProgramId,
    MissingRequiredSignature,
    AccountAlreadyInitialized,
    UninitializedAccount,
    UnbalancedInstruction,
    ModifiedProgramId,
    ExternalAccountLamportSpend,
    ExternalAccountDataModified,
    ReadonlyLamportChange,
    ReadonlyDataModified,
    DuplicateAccountIndex,
    ExecutableModified,
    RentEpochModified,
    NotEnoughAccountKeys,
    AccountDataSizeChanged,
    AccountNotExecutable,
    AccountBorrowFailed,
    AccountBorrowOutstanding,
    DuplicateAccountOutOfSync,
    Custom(u32),
    InvalidError,
    ExecutableDataModified,
    ExecutableLamportChange,
    ExecutableAccountNotRentExempt,
    UnsupportedProgramId,
    CallDepth,
    MissingAccount,
    ReentrancyNotAllowed,
    MaxSeedLengthExceeded,
    InvalidSeeds,
    InvalidRealloc,
    ComputationalBudgetExceeded,
    PrivilegeEscalation,
    ProgramEnvironmentSetupFailure,
    ProgramFailedToComplete,
    ProgramFailedToCompile,
    Immutable,
    IncorrectAuthority,
    BorshIoError,
    AccountNotRentExempt,
    InvalidAccountOwner,
    ArithmeticOverflow,
    UnsupportedSysvar,
    IllegalOwner,
}

fn digest(s: &str) -> bool {
    s.len() == 64 && s.bytes().all(|c| matches!(c, b'0'..=b'9' | b'a'..=b'f'))
}

impl Observation {
    pub fn valid(&self) -> bool {
        self.version == 1
            && self.bank_slot == self.slot
            && self.parent_slot <= self.slot
            && digest(&self.signature_sha256)
            && digest(&self.program_id)
            && digest(&self.instruction_data_sha256)
            && digest(&self.accounts_sha256)
            && digest(&self.parent_hash)
            && self.accounts.len() == MAX_KEYS.min(self.account_count as usize)
            && self.accounts.iter().all(|a| digest(&a.key))
            && self.vote.as_ref().map_or(true, Vote::valid)
            && self.vm.as_ref().map_or(true, Vm::valid)
    }

    /// Single deterministic packet for qualifying the inherited FD path.
    pub fn probe() -> Self {
        Self {
            version: 1,
            slot: 42,
            entry: 7,
            offset: 5,
            signature_sha256: "01".repeat(32),
            instruction_index: 1,
            error: InstructionError::ProgramFailedToComplete,
            program_id: "02".repeat(32),
            instruction_data_sha256: "03".repeat(32),
            account_count: 1,
            accounts_sha256: "04".repeat(32),
            accounts: vec![Account {
                index: 0,
                key: "05".repeat(32),
                signer: true,
                writable: true,
            }],
            bank_slot: 42,
            parent_slot: 41,
            parent_hash: "06".repeat(32),
            vote: None,
            vm: Some(Vm {
                program_id: "02".repeat(32),
                kind: "ExceededMaxInstructions".into(),
                syscall: None,
                invoke_depth: 1,
                pc: Some(7),
                units_before: 200_000,
                units_after: 0,
                use_jit: false,
            }),
        }
    }
}

impl Vote {
    fn valid(&self) -> bool {
        if !digest(&self.hash) || self.slots.len() != MAX_VOTE_SLOTS.min(self.slot_count as usize) {
            return false;
        }
        match (&self.status, &self.slot_hash) {
            (VoteStatus::Empty, None) => self.slots.is_empty(),
            (VoteStatus::Unavailable, None) | (VoteStatus::Missing, None) => !self.slots.is_empty(),
            (VoteStatus::Match, Some(h)) => !self.slots.is_empty() && h == &self.hash,
            (VoteStatus::Mismatch, Some(h)) => {
                !self.slots.is_empty() && digest(h) && h != &self.hash
            }
            _ => false,
        }
    }
}

impl Vm {
    fn valid(&self) -> bool {
        if !digest(&self.program_id)
            || self.invoke_depth == 0
            || self.invoke_depth > 64
            || self.units_after > self.units_before
        {
            return false;
        }
        // Spelling here matches the pinned solana_rbpf 0.2.19 variants.
        match (self.kind.as_str(), self.syscall.as_deref()) {
            ("SyscallError", Some(name)) => matches!(
                name,
                "InvalidString"
                    | "Abort"
                    | "Panic"
                    | "InvokeContextBorrowFailed"
                    | "MalformedSignerSeed"
                    | "BadSeeds"
                    | "ProgramNotSupported"
                    | "InstructionError"
                    | "UnalignedPointer"
                    | "TooManySigners"
                    | "InstructionTooLarge"
                    | "TooManyAccounts"
                    | "CopyOverlapping"
                    | "ReturnDataTooLarge"
            ),
            (kind, None) => matches!(
                kind,
                "ProgramStatus"
                    | "BpfVerifierError"
                    | "ElfError"
                    | "SycallAlreadyRegistered"
                    | "SyscallNotRegistered"
                    | "SyscallAlreadyBound"
                    | "CallDepthExceeded"
                    | "ExitRootCallFrame"
                    | "DivideByZero"
                    | "ExecutionOverrun"
                    | "CallOutsideTextSegment"
                    | "ExceededMaxInstructions"
                    | "JitNotCompiled"
                    | "InvalidVirtualAddress"
                    | "InvalidMemoryRegion"
                    | "AccessViolation"
                    | "StackAccessViolation"
                    | "InvalidInstruction"
                    | "UnsupportedInstruction"
                    | "ExhausedTextSegment"
                    | "LibcInvocationFailed"
                    | "VerifierError"
            ),
            _ => false,
        }
    }
}
