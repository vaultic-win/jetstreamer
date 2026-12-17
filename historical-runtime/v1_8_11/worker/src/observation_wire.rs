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
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub loader: Option<Loader>,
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
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub boundary: Option<Boundary>,
}

/// A frozen epoch-opening bank, observed as the immediate parent of this vote.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Boundary {
    pub parent_slot: u64,
    pub parent_hash: String,
    pub slot: u64,
    pub bank_hash: String,
    pub last_blockhash: String,
    pub capitalization: u64,
    pub signature_count: u64,
    pub transition: Transition,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub freeze: Option<Freeze>,
}

/// Additional inputs to the frozen Bank hash and an independent commitment
/// to its staking and voting records. A missing commitment is unknown.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Freeze {
    pub accounts_delta_hash: String,
    /// Eight bytes, in the order used by extend_and_hash, when applicable.
    pub hard_fork_data: Option<String>,
    pub reward_records_sha256: Option<String>,
}

/// Only the child-construction drain, excluding the preceding freeze and
/// subsequent entries. Both ends of the write-version range are inclusive.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Transition {
    pub parent_epoch: u64,
    pub epoch: u64,
    pub optimize_epoch_boundary_updates: bool,
    pub write_count: u64,
    pub first_write_version: u64,
    pub last_write_version: u64,
    pub slot_hashes_write_version: u64,
    pub rewards: Option<Rewards>,
}

#[derive(Clone, Debug, Default, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Rewards {
    pub staking_count: u64,
    pub staking_lamports: u64,
    pub voting_count: u64,
    pub voting_lamports: u64,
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
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub elf: Option<Elf>,
}

/// BPFLoaderUpgradeab1e11111111111111111111111, decoded as 32 bytes.
pub const UPGRADEABLE_LOADER: &str =
    "02a8f6914e88a1b0e210153ef763ae2b00c2b93d16c124d2c0537a1004800000";

/// Only direct DeployWithMaxDataLen failures before VM execution. The input
/// commitment and verifier flags are absent until executable validation.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Loader {
    pub step: LoaderStep,
    pub max_data_len: u64,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub program_len: Option<u64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub program_sha256: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub flags: Option<LoaderFlags>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub elf: Option<Elf>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub verifier: Option<Verifier>,
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub enum LoaderStep {
    ProgramState,
    BufferState,
    InvalidBuffer,
    NativeInvoke,
    FromElf,
    Verify,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct LoaderFlags {
    pub reject_unresolved_syscalls: bool,
    pub reject_section_virtual_address_file_offset_mismatch: bool,
    pub verify_mul64_imm_nonzero: bool,
    pub verify_shift32_imm: bool,
    pub reject_all_writable_sections: bool,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Verifier {
    pub kind: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub instruction: Option<u64>,
}

/// Sanitized solana_rbpf 0.2.19 ElfError. Instruction is the number
/// reported for an ELF dump. The execution PC remains a separate field.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Elf {
    pub kind: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub instruction: Option<u64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub file_offset: Option<u64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub symbol_sha256: Option<String>,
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

fn lower_hex(s: &str, len: usize) -> bool {
    s.len() == len && s.bytes().all(|c| matches!(c, b'0'..=b'9' | b'a'..=b'f'))
}

fn digest(s: &str) -> bool {
    lower_hex(s, 64)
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
            && self.vote.as_ref().map_or(true, |vote| vote.valid(self))
            && self.loader.as_ref().map_or(true, |loader| {
                self.vm.is_none()
                    && self.vote.is_none()
                    && self.program_id == UPGRADEABLE_LOADER
                    && self.account_count >= 8
                    && self.error == InstructionError::InvalidAccountData
                    && loader.valid()
            })
            && self.vm.as_ref().map_or(true, |vm| {
                vm.valid()
                    && (vm.elf.is_none() || self.error == InstructionError::ProgramFailedToComplete)
            })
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
            loader: None,
            vm: Some(Vm {
                program_id: "02".repeat(32),
                kind: "ExceededMaxInstructions".into(),
                syscall: None,
                invoke_depth: 1,
                pc: Some(7),
                units_before: 200_000,
                units_after: 0,
                use_jit: false,
                elf: None,
            }),
        }
    }

    pub fn elf_probe() -> Self {
        let mut frame = Self::probe();
        let vm = frame.vm.as_mut().unwrap();
        vm.kind = "ElfError".into();
        vm.pc = None;
        vm.elf = Some(Elf {
            kind: "UnresolvedSymbol".into(),
            instruction: Some(37),
            file_offset: Some(64),
            symbol_sha256: Some("0b".repeat(32)),
        });
        frame
    }

    // Only the passive build and the guardian can run this probe.
    #[allow(dead_code)]
    pub fn loader_probe() -> Self {
        let mut frame = Self::probe();
        frame.program_id = UPGRADEABLE_LOADER.into();
        frame.error = InstructionError::InvalidAccountData;
        frame.vm = None;
        frame.account_count = 8;
        frame.accounts = (0..8)
            .map(|index| Account {
                index,
                key: format!("{:02x}", 16 + index).repeat(32),
                signer: index == 0 || index == 7,
                writable: index < 4,
            })
            .collect();
        frame.loader = Some(Loader {
            step: LoaderStep::FromElf,
            max_data_len: 2048,
            program_len: Some(1024),
            program_sha256: Some("0c".repeat(32)),
            flags: Some(LoaderFlags {
                reject_unresolved_syscalls: true,
                reject_section_virtual_address_file_offset_mismatch: true,
                verify_mul64_imm_nonzero: false,
                verify_shift32_imm: true,
                reject_all_writable_sections: true,
            }),
            elf: Self::elf_probe().vm.unwrap().elf,
            verifier: None,
        });
        frame
    }

    pub fn boundary_probe() -> Self {
        let mut frame = Self::probe();
        frame.program_id =
            "0761481d357474bb7c4d7624ebd3bdb3d8355e73d11043fc0da3538000000000".into();
        frame.error = InstructionError::Custom(2);
        frame.vm = None;
        frame.vote = Some(Vote {
            slot_count: 2,
            slots: vec![40, 41],
            hash: "07".repeat(32),
            slot_hash: Some(frame.parent_hash.clone()),
            status: VoteStatus::Mismatch,
            boundary: Some(Boundary {
                parent_slot: 40,
                parent_hash: "08".repeat(32),
                slot: frame.parent_slot,
                bank_hash: frame.parent_hash.clone(),
                last_blockhash: "09".repeat(32),
                capitalization: 5_000_000,
                signature_count: 17,
                transition: Transition {
                    parent_epoch: 1,
                    epoch: 2,
                    optimize_epoch_boundary_updates: true,
                    write_count: 10,
                    first_write_version: 100,
                    last_write_version: 109,
                    slot_hashes_write_version: 106,
                    rewards: Some(Rewards {
                        staking_count: 2,
                        staking_lamports: 20,
                        voting_count: 1,
                        voting_lamports: 3,
                    }),
                },
                freeze: None,
            }),
        });
        frame
    }

    pub fn freeze_probe() -> Self {
        let mut frame = Self::boundary_probe();
        // SHA256(SHA256(parent || delta || 17u64 LE || last) || 1u64 LE).
        frame.parent_hash =
            "1b2e590c0c9a42b148b2d312b969322541bfc0f4e21cdfca3a66888153392bff".into();
        let vote = frame.vote.as_mut().unwrap();
        vote.slot_hash = Some(frame.parent_hash.clone());
        let boundary = vote.boundary.as_mut().unwrap();
        boundary.bank_hash = frame.parent_hash.clone();
        boundary.freeze = Some(Freeze {
            accounts_delta_hash: "0a".repeat(32),
            hard_fork_data: Some("0100000000000000".into()),
            reward_records_sha256: Some(
                "9ba6203c1c80368de0d7700a7e93b99b7ca52d0b62741cdf12237ffaf88e1376".into(),
            ),
        });
        frame
    }
}

impl Freeze {
    fn valid(&self) -> bool {
        digest(&self.accounts_delta_hash)
            && self
                .hard_fork_data
                .as_deref()
                .map_or(true, |s| lower_hex(s, 16))
            && self.reward_records_sha256.as_deref().map_or(true, digest)
    }
}

impl Boundary {
    pub fn matches(&self, frame: &Observation) -> bool {
        let t = &self.transition;
        frame.program_id == "0761481d357474bb7c4d7624ebd3bdb3d8355e73d11043fc0da3538000000000"
            && frame.error == InstructionError::Custom(2)
            && self.parent_slot < self.slot
            && self.slot == frame.parent_slot
            && self.slot < frame.bank_slot
            && self.bank_hash == frame.parent_hash
            && digest(&self.parent_hash)
            && digest(&self.last_blockhash)
            && self.freeze.as_ref().map_or(true, Freeze::valid)
            && t.parent_epoch < t.epoch
            && t.first_write_version <= t.slot_hashes_write_version
            && t.slot_hashes_write_version <= t.last_write_version
            && t.last_write_version
                .checked_sub(t.first_write_version)
                .and_then(|n| n.checked_add(1))
                == Some(t.write_count)
            && t.rewards.as_ref().map_or(true, |r| {
                (r.staking_count != 0 || r.staking_lamports == 0)
                    && (r.voting_count != 0 || r.voting_lamports == 0)
            })
            && frame.vote.as_ref().map_or(false, |vote| {
                vote.status == VoteStatus::Mismatch
                    && vote.slots.last() == Some(&self.slot)
                    && vote.slot_hash.as_ref() == Some(&self.bank_hash)
            })
    }
}

impl Vote {
    fn valid(&self, frame: &Observation) -> bool {
        if !self.boundary.as_ref().map_or(true, |b| b.matches(frame)) {
            return false;
        }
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

impl Loader {
    fn valid(&self) -> bool {
        // In this SDK the ProgramData header uses 45 bytes of the account.
        const MAX_PROGRAM_LEN: u64 = 10 * 1024 * 1024 - 45;
        let flags = match self.step {
            LoaderStep::FromElf | LoaderStep::Verify => match (
                self.program_len,
                self.program_sha256.as_deref(),
                self.flags.as_ref(),
            ) {
                (Some(len), Some(hash), Some(flags))
                    if len != 0
                        && len <= self.max_data_len
                        && self.max_data_len <= MAX_PROGRAM_LEN
                        && digest(hash) =>
                {
                    flags
                }
                _ => return false,
            },
            _ => {
                // Native invocation follows the nonempty buffer/size checks.
                return self.program_len.is_none()
                    && self.program_sha256.is_none()
                    && self.flags.is_none()
                    && self.elf.is_none()
                    && self.verifier.is_none()
                    && (self.step != LoaderStep::NativeInvoke
                        || (self.max_data_len != 0 && self.max_data_len <= MAX_PROGRAM_LEN));
            }
        };
        match (self.step, &self.elf, &self.verifier) {
            (LoaderStep::FromElf, Some(elf), None) => {
                elf.valid()
                    && (elf.kind != "UnresolvedSymbol" || flags.reject_unresolved_syscalls)
                    && (elf.kind != "WritableSectionNotSupported"
                        || flags.reject_all_writable_sections)
            }
            (LoaderStep::Verify, None, Some(v)) => v.valid(),
            _ => false,
        }
    }
}

impl Verifier {
    fn valid(&self) -> bool {
        // As in the ELF diagnostic, this is a dump number, not an execution PC.
        match self.kind.as_str() {
            "ProgramLengthNotMultiple" | "ProgramTooLarge" | "NoProgram" | "LDDWCannotBeLast" => {
                self.instruction.is_none()
            }
            "DivisionByZero"
            | "UnsupportedLEBEArgument"
            | "IncompleteLDDW"
            | "InfiniteLoop"
            | "JumpOutOfCode"
            | "JumpToMiddleOfLDDW"
            | "InvalidSourceRegister"
            | "CannotWriteR10"
            | "InvalidDestinationRegister"
            | "UnknownOpCode"
            | "ShiftWithOverflow"
            | "InvalidRegister" => self.instruction.map_or(false, |n| n >= 29),
            _ => false,
        }
    }
}

impl Elf {
    fn valid(&self) -> bool {
        // Pinned rbpf ebpf constants. Both its relocation and runtime
        // reporting paths use file_offset / INSN_SIZE + ELF_INSN_DUMP_OFFSET.
        const INSN_SIZE: u64 = 8;
        const ELF_INSN_DUMP_OFFSET: u64 = 29;
        match (
            self.kind.as_str(),
            self.instruction,
            self.file_offset,
            self.symbol_sha256.as_deref(),
        ) {
            ("UnresolvedSymbol", Some(instruction), Some(offset), Some(symbol)) => {
                instruction.checked_sub(ELF_INSN_DUMP_OFFSET) == Some(offset / INSN_SIZE)
                    && digest(symbol)
            }
            ("RelativeJumpOutOfBounds", Some(instruction), None, None) => {
                instruction >= ELF_INSN_DUMP_OFFSET
            }
            (kind, None, None, None) => matches!(
                kind,
                "FailedToParse"
                    | "EntrypointOutOfBounds"
                    | "InvalidEntrypoint"
                    | "FailedToGetSection"
                    | "SectionNotFound"
                    | "SymbolHashCollision"
                    | "WrongEndianess"
                    | "WrongAbi"
                    | "WrongMachine"
                    | "WrongClass"
                    | "NotOneTextSection"
                    | "BssNotSupported"
                    | "WritableSectionNotSupported"
                    | "AddressOutsideLoadableSection"
                    | "InvalidVirtualAddress"
                    | "UnknownRelocation"
                    | "FailedToReadRelocationInfo"
                    | "WrongType"
                    | "UnknownSymbol"
                    | "ValueOutOfBounds"
            ),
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
            || self.elf.as_ref().map_or(false, |elf| {
                self.kind != "ElfError" || self.pc.is_some() || !elf.valid()
            })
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn loader_only_allows_consistent_deploy_evidence() {
        use serde_json::json;
        let probe = Observation::loader_probe();
        assert!(probe.valid());
        let bytes = serde_json::to_vec(&probe).unwrap();
        assert!(bytes.len() <= MAX_FRAME);
        assert_eq!(
            serde_json::from_slice::<Observation>(&bytes).unwrap(),
            probe
        );
        let prior = serde_json::to_value(Observation::elf_probe()).unwrap();
        assert!(prior.get("loader").is_none());
        let good = serde_json::to_value(&probe).unwrap();
        let rejects = |v| !serde_json::from_value::<Observation>(v).map_or(false, |f| f.valid());
        for (key, bad) in &[
            ("error", json!("ProgramFailedToComplete")),
            ("program_id", json!("02".repeat(32))),
            ("vm", json!(Observation::probe().vm)),
            ("vote", json!(Observation::boundary_probe().vote)),
        ] {
            let mut packet = good.clone();
            packet[*key] = bad.clone();
            assert!(rejects(packet));
        }
        let mut short = probe.clone();
        short.account_count = 7;
        short.accounts.truncate(7);
        assert!(!short.valid());
        for (key, bad) in &[
            ("step", json!("guest text")),
            ("step", json!("Verify")),
            ("step", json!("ProgramState")),
            ("program_sha256", json!("AA".repeat(32))),
            ("program_len", json!(0)),
            ("max_data_len", json!(1023)),
            ("max_data_len", json!(u64::MAX)),
            ("elf", json!({"kind": "UnresolvedSymbol"})),
            ("verifier", json!({"kind": "NoProgram"})),
            ("log", json!("guest text")),
        ] {
            let mut packet = good.clone();
            packet["loader"][*key] = bad.clone();
            assert!(rejects(packet));
        }
        for key in &[
            "flags",
            "step",
            "program_len",
            "program_sha256",
            "elf",
            "max_data_len",
        ] {
            let mut packet = good.clone();
            packet["loader"].as_object_mut().unwrap().remove(*key);
            assert!(rejects(packet));
        }
        let mut packet = good.clone();
        packet["loader"]["flags"]["reject_unresolved_syscalls"] = json!(false);
        assert!(rejects(packet));
        let mut packet = good.clone();
        packet["loader"]["flags"]["untrusted"] = json!(true);
        assert!(rejects(packet));

        let mut packet = good.clone();
        packet["loader"].as_object_mut().unwrap().remove("elf");
        packet["loader"]["step"] = json!("Verify");
        packet["loader"]["verifier"] = json!({"kind":"UnknownOpCode", "instruction":29});
        assert!(!rejects(packet.clone()));
        for bad in &[
            json!({"kind":"UnknownOpCode"}),
            json!({"kind":"UnknownOpCode", "instruction":28}),
            json!({"kind":"UnknownOpCode", "instruction":29, "opcode":255}),
            json!({"kind":"NoProgram", "instruction":29}),
            json!({"kind":"guest text"}),
        ] {
            packet["loader"]["verifier"] = bad.clone();
            assert!(rejects(packet.clone()));
        }
        packet["loader"]["verifier"] = json!({"kind":"NoProgram"});
        assert!(!rejects(packet));
        let mut early = good;
        for kind in &[
            "ProgramState",
            "BufferState",
            "InvalidBuffer",
            "NativeInvoke",
        ] {
            early["loader"] = json!({"step":kind, "max_data_len":2048});
            assert!(!rejects(early.clone()));
            early["loader"]["program_len"] = json!(1);
            assert!(rejects(early.clone()));
        }
    }

    #[test]
    fn elf_rejects_mismatched_vm_and_invented_details() {
        use serde_json::json;
        let good = serde_json::to_value(Observation::elf_probe()).unwrap();
        let rejects = |v| !serde_json::from_value::<Observation>(v).map_or(false, |f| f.valid());
        for (key, bad) in &[
            ("kind", json!("InvalidVirtualAddress")),
            ("syscall", json!("Abort")),
            ("pc", json!(37)),
        ] {
            let mut value = good.clone();
            value["vm"][*key] = bad.clone();
            assert!(rejects(value));
        }
        let mut value = good.clone();
        value["error"] = json!("InvalidArgument");
        assert!(rejects(value));
        for (key, bad) in &[
            ("kind", json!("guest text")),
            ("kind", json!("UnknownSymbol")),
            ("kind", json!("RelativeJumpOutOfBounds")),
            ("instruction", json!(28)),
            ("instruction", json!(36)),
            ("instruction", json!(u64::MAX)),
            ("file_offset", json!(72)),
            ("symbol_sha256", json!("AA".repeat(32))),
            ("symbol_sha256", json!("aa".repeat(31))),
            ("symbol_sha256", json!("guest-symbol")),
            ("name", json!("guest-symbol")),
            ("address", json!(123)),
        ] {
            let mut value = good.clone();
            value["vm"]["elf"][*key] = bad.clone();
            assert!(rejects(value));
        }
        for key in &["kind", "instruction", "file_offset", "symbol_sha256"] {
            let mut value = good.clone();
            value["vm"]["elf"].as_object_mut().unwrap().remove(*key);
            assert!(rejects(value));
        }
        let mut value = good;
        value["vm"]["elf"] = json!({"kind": "RelativeJumpOutOfBounds", "instruction": 29});
        assert!(!rejects(value.clone()));
        value["vm"]["elf"]["instruction"] = json!(28);
        assert!(rejects(value.clone()));
        value["vm"]["elf"] = json!({"kind": "UnknownSymbol"});
        assert!(!rejects(value.clone()));
        value["vm"]["elf"]["instruction"] = json!(37);
        assert!(rejects(value));
    }
}
