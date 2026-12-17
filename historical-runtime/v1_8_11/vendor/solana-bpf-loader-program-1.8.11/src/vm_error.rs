//! Classify the pinned rbpf error before it is reduced to an InstructionError.
//! Never format the error. Its payload may contain guest strings or addresses.

use crate::{syscalls::SyscallError, BpfError};
use solana_rbpf::{elf::ElfError, error::EbpfError, verifier::VerifierError, vm::Config};
use solana_runtime::vm_failure::{
    self, DeployStep, ElfFailure, LoaderFailure, LoaderProgram, VerifierFailure,
};
use solana_sdk::hash::hash;

/// Keep rbpf's actual instruction numbers. A section, symbol index,
/// collision hash, relocation type or virtual address is never a position.
pub(super) fn elf_failure(error: &ElfError) -> ElfFailure {
    use ElfError::*;
    let mut instruction = None;
    let kind = match error {
        FailedToParse(_) => "FailedToParse",
        EntrypointOutOfBounds => "EntrypointOutOfBounds",
        InvalidEntrypoint => "InvalidEntrypoint",
        FailedToGetSection(_) => "FailedToGetSection",
        UnresolvedSymbol(name, instruction, file_offset) => {
            return ElfFailure {
                kind: "UnresolvedSymbol",
                instruction: Some(*instruction),
                file_offset: Some(*file_offset),
                symbol_sha256: Some(hash(name.as_bytes()).to_bytes()),
            };
        }
        SectionNotFound(_) => "SectionNotFound",
        RelativeJumpOutOfBounds(position) => {
            instruction = Some(*position);
            "RelativeJumpOutOfBounds"
        }
        SymbolHashCollision(_) => "SymbolHashCollision",
        WrongEndianess => "WrongEndianess",
        WrongAbi => "WrongAbi",
        WrongMachine => "WrongMachine",
        WrongClass => "WrongClass",
        NotOneTextSection => "NotOneTextSection",
        BssNotSupported => "BssNotSupported",
        WritableSectionNotSupported(_) => "WritableSectionNotSupported",
        AddressOutsideLoadableSection(_) => "AddressOutsideLoadableSection",
        InvalidVirtualAddress(_) => "InvalidVirtualAddress",
        UnknownRelocation(_) => "UnknownRelocation",
        FailedToReadRelocationInfo => "FailedToReadRelocationInfo",
        WrongType => "WrongType",
        UnknownSymbol(_) => "UnknownSymbol",
        ValueOutOfBounds => "ValueOutOfBounds",
    };
    ElfFailure {
        kind,
        instruction,
        file_offset: None,
        symbol_sha256: None,
    }
}

/// Only expose the pinned verifier variant and its reported dump index.
/// The opcode, register values, branch destinations and immediates are private.
fn verifier_failure(error: &VerifierError) -> VerifierFailure {
    use VerifierError::*;
    let (kind, instruction) = match error {
        ProgramLengthNotMultiple => ("ProgramLengthNotMultiple", None),
        ProgramTooLarge(_) => ("ProgramTooLarge", None),
        NoProgram => ("NoProgram", None),
        DivisionByZero(i) => ("DivisionByZero", Some(i)),
        UnsupportedLEBEArgument(i) => ("UnsupportedLEBEArgument", Some(i)),
        LDDWCannotBeLast => ("LDDWCannotBeLast", None),
        IncompleteLDDW(i) => ("IncompleteLDDW", Some(i)),
        InfiniteLoop(i) => ("InfiniteLoop", Some(i)),
        JumpOutOfCode(_, i) => ("JumpOutOfCode", Some(i)),
        JumpToMiddleOfLDDW(_, i) => ("JumpToMiddleOfLDDW", Some(i)),
        InvalidSourceRegister(i) => ("InvalidSourceRegister", Some(i)),
        CannotWriteR10(i) => ("CannotWriteR10", Some(i)),
        InvalidDestinationRegister(i) => ("InvalidDestinationRegister", Some(i)),
        UnknownOpCode(_, i) => ("UnknownOpCode", Some(i)),
        ShiftWithOverflow(_, _, i) => ("ShiftWithOverflow", Some(i)),
        InvalidRegister(i) => ("InvalidRegister", Some(i)),
    };
    VerifierFailure {
        kind,
        instruction: instruction.copied(),
    }
}

/// Executable::from_elf is called with no verifier, so its only error source
/// is Executable::load (ElfError). The subsequent explicit verifier check
/// uses BpfError::VerifierError. Commit to the original, unrelocated input.
pub(super) fn record_deploy_validation(
    max_data_len: usize,
    data: &[u8],
    config: &Config,
    error: &EbpfError<BpfError>,
) {
    let program = LoaderProgram {
        len: data.len(),
        sha256: hash(data).to_bytes(),
        reject_unresolved_syscalls: config.reject_unresolved_syscalls,
        reject_section_virtual_address_file_offset_mismatch: config
            .reject_section_virtual_address_file_offset_mismatch,
        verify_mul64_imm_nonzero: config.verify_mul64_imm_nonzero,
        verify_shift32_imm: config.verify_shift32_imm,
        reject_all_writable_sections: config.reject_all_writable_sections,
    };
    let step = match error {
        EbpfError::ElfError(e) => DeployStep::FromElf(program, elf_failure(e)),
        EbpfError::UserError(BpfError::VerifierError(e)) => {
            DeployStep::Verify(program, verifier_failure(e))
        }
        _ => return,
    };
    vm_failure::record_loader(LoaderFailure { max_data_len, step });
}

fn syscall_kind(error: &SyscallError) -> &'static str {
    use SyscallError::*;
    match error {
        InvalidString(..) => "InvalidString",
        Abort => "Abort",
        Panic(..) => "Panic",
        InvokeContextBorrowFailed => "InvokeContextBorrowFailed",
        MalformedSignerSeed(..) => "MalformedSignerSeed",
        BadSeeds(_) => "BadSeeds",
        ProgramNotSupported(_) => "ProgramNotSupported",
        InstructionError(_) => "InstructionError",
        UnalignedPointer => "UnalignedPointer",
        TooManySigners => "TooManySigners",
        InstructionTooLarge(..) => "InstructionTooLarge",
        TooManyAccounts => "TooManyAccounts",
        CopyOverlapping => "CopyOverlapping",
        ReturnDataTooLarge(..) => "ReturnDataTooLarge",
    }
}

pub(super) fn classify(
    error: &EbpfError<BpfError>,
) -> (&'static str, Option<&'static str>, Option<usize>) {
    use EbpfError::*;
    let (kind, pc) = match error {
        UserError(BpfError::SyscallError(error)) => {
            return ("SyscallError", Some(syscall_kind(error)), None);
        }
        UserError(BpfError::VerifierError(_)) => ("BpfVerifierError", None),
        ElfError(_) => ("ElfError", None),
        SycallAlreadyRegistered(_) => ("SycallAlreadyRegistered", None),
        SyscallNotRegistered(_) => ("SyscallNotRegistered", None),
        SyscallAlreadyBound(_) => ("SyscallAlreadyBound", None),
        CallDepthExceeded(pc, _) => ("CallDepthExceeded", Some(pc)),
        ExitRootCallFrame => ("ExitRootCallFrame", None),
        DivideByZero(pc) => ("DivideByZero", Some(pc)),
        ExecutionOverrun(pc) => ("ExecutionOverrun", Some(pc)),
        CallOutsideTextSegment(pc, _) => ("CallOutsideTextSegment", Some(pc)),
        ExceededMaxInstructions(pc, _) => ("ExceededMaxInstructions", Some(pc)),
        JitNotCompiled => ("JitNotCompiled", None),
        InvalidVirtualAddress(_) => ("InvalidVirtualAddress", None),
        InvalidMemoryRegion(_) => ("InvalidMemoryRegion", None),
        // MemoryMapping initializes pc to zero until the VM fills it in.
        AccessViolation(pc, ..) => ("AccessViolation", Some(pc).filter(|&&pc| pc != 0)),
        StackAccessViolation(pc, ..) => ("StackAccessViolation", Some(pc).filter(|&&pc| pc != 0)),
        InvalidInstruction(pc) => ("InvalidInstruction", Some(pc)),
        UnsupportedInstruction(pc) => ("UnsupportedInstruction", Some(pc)),
        ExhausedTextSegment(pc) => ("ExhausedTextSegment", Some(pc)),
        LibcInvocationFailed(..) => ("LibcInvocationFailed", None),
        VerifierError(_) => ("VerifierError", None),
    };
    (kind, None, pc.copied())
}

#[cfg(test)]
mod tests {
    use super::*;
    use solana_rbpf::memory_region::AccessType;
    use solana_sdk::instruction::InstructionError;

    #[test]
    fn elf_unresolved_symbol_uses_the_pinned_rbpf_dump_number_and_no_vm_pc() {
        use solana_rbpf::{ebpf, elf::Executable, vm::TestInstructionMeter};

        let executable = Executable::<BpfError, TestInstructionMeter>::new_from_text_bytes(
            Default::default(),
            &[0; 9 * ebpf::INSN_SIZE],
            Default::default(),
            Default::default(),
        );
        let error = executable.report_unresolved_symbol(8).unwrap_err();
        assert_eq!(classify(&error), ("ElfError", None, None));
        let elf = match error {
            EbpfError::ElfError(error) => elf_failure(&error),
            _ => panic!("expected an ELF error"),
        };
        assert_eq!(ebpf::ELF_INSN_DUMP_OFFSET, 29);
        assert_eq!(ebpf::INSN_SIZE, 8);
        assert_eq!(elf.kind, "UnresolvedSymbol");
        assert_eq!(elf.instruction, Some(37));
        assert_eq!(elf.file_offset, Some(64));
        assert_eq!(elf.symbol_sha256, Some(hash(b"Unknown").to_bytes()));
    }

    #[test]
    fn elf_projection_strips_guest_strings_addresses_and_symbol_indices() {
        use ElfError::*;
        let name = "guest-symbol";
        let unresolved = elf_failure(&UnresolvedSymbol(name.into(), 39, 80));
        assert_eq!(
            unresolved.symbol_sha256,
            Some(hash(name.as_bytes()).to_bytes())
        );
        assert!(!format!("{:?}", unresolved).contains(name));
        let jump = elf_failure(&RelativeJumpOutOfBounds(35));
        assert_eq!(jump.kind, "RelativeJumpOutOfBounds");
        assert_eq!(jump.instruction, Some(35));
        assert_eq!(jump.file_offset, None);
        assert_eq!(jump.symbol_sha256, None);
        for (error, kind) in &[
            (FailedToParse(name.into()), "FailedToParse"),
            (FailedToGetSection(name.into()), "FailedToGetSection"),
            (SectionNotFound(name.into()), "SectionNotFound"),
            (InvalidVirtualAddress(u64::MAX), "InvalidVirtualAddress"),
            (UnknownSymbol(usize::MAX), "UnknownSymbol"),
            (SymbolHashCollision(123), "SymbolHashCollision"),
        ] {
            assert_eq!(
                elf_failure(error),
                ElfFailure {
                    kind: *kind,
                    instruction: None,
                    file_offset: None,
                    symbol_sha256: None,
                }
            );
        }
    }

    #[test]
    fn verifier_position_excludes_program_bytes_immediates_and_destinations() {
        use VerifierError::*;
        for (error, kind, index) in &[
            (ProgramTooLarge(123456), "ProgramTooLarge", None),
            (JumpOutOfCode(usize::MAX, 37), "JumpOutOfCode", Some(37)),
            (UnknownOpCode(255, 42), "UnknownOpCode", Some(42)),
            (
                ShiftWithOverflow(100, 64, 30),
                "ShiftWithOverflow",
                Some(30),
            ),
        ] {
            assert_eq!(
                verifier_failure(error),
                VerifierFailure {
                    kind: *kind,
                    instruction: *index
                }
            );
        }
    }

    #[test]
    fn only_report_instruction_positions_and_closed_error_names() {
        assert_eq!(
            classify(&EbpfError::ExceededMaxInstructions(31, 10)),
            ("ExceededMaxInstructions", None, Some(31)),
        );
        assert_eq!(
            classify(&EbpfError::StackAccessViolation(
                37,
                AccessType::Store,
                789,
                8,
                4
            )),
            ("StackAccessViolation", None, Some(37)),
        );
        assert_eq!(
            classify(&EbpfError::AccessViolation(
                0,
                AccessType::Load,
                456,
                8,
                "input"
            )),
            ("AccessViolation", None, None),
        );
        assert_eq!(
            classify(&EbpfError::InvalidVirtualAddress(123)),
            ("InvalidVirtualAddress", None, None),
        );
        assert_eq!(
            classify(&EbpfError::LibcInvocationFailed(
                "name",
                vec!["details".into()],
                1
            )),
            ("LibcInvocationFailed", None, None),
        );
    }

    #[test]
    fn syscall_subclasses_never_include_guest_text() {
        let panic = SyscallError::Panic("guest-filename".into(), 8, 9);
        assert_eq!(
            classify(&panic.into()),
            ("SyscallError", Some("Panic"), None)
        );
        let instruction =
            SyscallError::InstructionError(InstructionError::BorshIoError("guest-text".into()));
        assert_eq!(
            classify(&instruction.into()),
            ("SyscallError", Some("InstructionError"), None)
        );
        assert_eq!(
            classify(&SyscallError::Abort.into()),
            ("SyscallError", Some("Abort"), None)
        );
    }
}
