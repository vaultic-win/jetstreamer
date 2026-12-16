//! Classify the pinned rbpf error before it is reduced to an InstructionError.
//! Never format the error. Its payload may contain guest strings or addresses.

use crate::{syscalls::SyscallError, BpfError};
use solana_rbpf::error::EbpfError;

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
