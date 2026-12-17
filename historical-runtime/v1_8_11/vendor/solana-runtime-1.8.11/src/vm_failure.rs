//! Opt-in, thread-local observations for one synchronous Bank execution batch.
//! Nothing here is part of a transaction result, log collector or Bank state.

use solana_sdk::{instruction::InstructionError, pubkey::Pubkey, transaction::TransactionError};
use std::{
    cell::RefCell,
    marker::PhantomData,
    mem::{discriminant, Discriminant},
    rc::Rc,
};

// Only failures allocate entries. Drop excess observations, never
// reuse another transaction's entry if a wave exhausts the diagnostic budget.
const MAX_FAILURES: usize = 4096;

/// Fixed-size projection of rbpf's ELF error. Dump instruction numbers
/// have their own coordinate system and never supply the execution PC.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct ElfFailure {
    pub kind: &'static str,
    pub instruction: Option<usize>,
    pub file_offset: Option<usize>,
    pub symbol_sha256: Option<[u8; 32]>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct VmFailure {
    pub program_id: Pubkey,
    pub kind: &'static str,
    pub syscall: Option<&'static str>,
    pub invoke_depth: usize,
    pub pc: Option<usize>,
    pub elf: Option<ElfFailure>,
    pub units_before: u64,
    pub units_after: u64,
    pub use_jit: bool,
}

/// A direct upgradeable-loader deployment, before any VM ran. Only the
/// validation steps have an executable input and an actual rbpf config.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct LoaderFailure {
    pub max_data_len: usize,
    pub step: DeployStep,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum DeployStep {
    ProgramState,
    BufferState,
    InvalidBuffer,
    NativeInvoke,
    FromElf(LoaderProgram, ElfFailure),
    Verify(LoaderProgram, VerifierFailure),
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct LoaderProgram {
    pub len: usize,
    pub sha256: [u8; 32],
    pub reject_unresolved_syscalls: bool,
    pub reject_section_virtual_address_file_offset_mismatch: bool,
    pub verify_mul64_imm_nonzero: bool,
    pub verify_shift32_imm: bool,
    pub reject_all_writable_sections: bool,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct VerifierFailure {
    pub kind: &'static str,
    pub instruction: Option<usize>,
}

#[derive(Default)]
pub struct WaveFailures {
    vm: Vec<(usize, u8, VmFailure)>,
    loader: Vec<(usize, u8, LoaderFailure)>,
}

impl WaveFailures {
    /// Indices are local to the Bank batch and the top-level transaction message.
    pub fn get(&self, batch_index: usize, instruction_index: u8) -> Option<&VmFailure> {
        self.vm
            .binary_search_by_key(&(batch_index, instruction_index), |(tx, ix, _)| (*tx, *ix))
            .ok()
            .map(|i| &self.vm[i].2)
    }

    pub fn loader(&self, batch_index: usize, instruction_index: u8) -> Option<&LoaderFailure> {
        self.loader
            .binary_search_by_key(&(batch_index, instruction_index), |(tx, ix, _)| (*tx, *ix))
            .ok()
            .map(|i| &self.loader[i].2)
    }
}

// The sole payload needed to disambiguate program errors is the custom code.
// Never copy the unbounded string from BorshIoError into the observer.
type ErrorKey = (Discriminant<InstructionError>, Option<u32>);

fn error_key(error: &InstructionError) -> ErrorKey {
    let code = match error {
        InstructionError::Custom(code) => Some(*code),
        _ => None,
    };
    (discriminant(error), code)
}

struct Pending {
    failure: VmFailure,
    error: ErrorKey,
    depth: usize,
    forwarded: bool,
}

#[derive(Default)]
struct State {
    pending: Option<Pending>,
    loader: Option<LoaderFailure>,
    failures: WaveFailures,
}

thread_local! {
    static WAVE: RefCell<Option<State>> = RefCell::new(None);
}

/// Keep the guard on this thread and wrap exactly one Bank batch. Dropping an
/// unfinished guard also drops its pending failure, including during unwinding.
#[must_use]
pub struct WaveCapture {
    previous: Option<State>,
    _thread: PhantomData<Rc<()>>,
}

pub fn capture_wave() -> WaveCapture {
    WaveCapture {
        previous: WAVE.with(|wave| wave.replace(Some(State::default()))),
        _thread: PhantomData,
    }
}

/// Avoid hashing ELF symbols when the diagnostic channel is disabled.
pub fn capturing() -> bool {
    WAVE.with(|wave| wave.borrow().is_some())
}

impl WaveCapture {
    pub fn finish(self) -> WaveFailures {
        WAVE.with(|wave| {
            wave.borrow_mut()
                .take()
                .map(|s| s.failures)
                .unwrap_or_default()
        })
    }
}

impl Drop for WaveCapture {
    fn drop(&mut self) {
        WAVE.with(|wave| wave.replace(self.previous.take()));
    }
}

/// The BPF loader calls this immediately before dispatching a CPI. Earlier
/// callees cannot account for this invocation's result.
pub fn begin_cpi() {
    WAVE.with(|wave| {
        if let Some(state) = wave.borrow_mut().as_mut() {
            state.pending = None;
        }
    });
}

/// Called only on the CPI syscall branch that returns the callee's error.
pub fn forward_cpi(error: &InstructionError) {
    WAVE.with(|wave| {
        if let Some(pending) = wave.borrow_mut().as_mut().and_then(|s| s.pending.as_mut()) {
            pending.forwarded = pending.error == error_key(error);
        }
    });
}

/// Record the deepest failure only when each enclosing BPF frame forwards
/// that same error through the CPI syscall. An independent trap supersedes it.
pub fn record(failure: VmFailure, error: &InstructionError) {
    WAVE.with(|wave| {
        if let Some(state) = wave.borrow_mut().as_mut() {
            let depth = failure.invoke_depth;
            let error = error_key(error);
            let failure = match state.pending.take() {
                Some(inner)
                    if inner.forwarded
                        && inner.depth.checked_sub(1) == Some(depth)
                        && inner.error == error
                        && failure.syscall == Some("InstructionError") =>
                {
                    inner.failure
                }
                _ => failure,
            };
            state.pending = Some(Pending {
                failure,
                error,
                depth,
                forwarded: false,
            });
        }
    });
}

/// Called exclusively on direct DeployWithMaxDataLen errors. Loader errors
/// cannot be forwarded through a VM frame. An error that crosses a CPI is
/// accounted for by the VM channel alone.
pub fn record_loader(failure: LoaderFailure) {
    WAVE.with(|wave| {
        if let Some(state) = wave.borrow_mut().as_mut() {
            state.loader = Some(failure);
        }
    });
}

/// The Bank enumerates every batch slot, including pre-execution failures.
/// Only accept a VM failure that reached the top level and survived the Bank's
/// final result checks. Consume it even when the transaction succeeded.
pub(crate) fn finish_transaction(batch_index: usize, result: &Result<(), TransactionError>) {
    WAVE.with(|wave| {
        if let Some(state) = wave.borrow_mut().as_mut() {
            if let (
                Some(loader),
                Err(TransactionError::InstructionError(ix, InstructionError::InvalidAccountData)),
            ) = (state.loader.take(), result)
            {
                if state.failures.loader.len() < MAX_FAILURES {
                    state.failures.loader.push((batch_index, *ix, loader));
                }
            }
            if let (Some(pending), Err(TransactionError::InstructionError(ix, error))) =
                (state.pending.take(), result)
            {
                if pending.depth == 1
                    && pending.error == error_key(error)
                    && state.failures.vm.len() < MAX_FAILURES
                {
                    state.failures.vm.push((batch_index, *ix, pending.failure));
                }
            }
        }
    });
}

#[cfg(test)]
mod tests {
    use super::*;
    use InstructionError::ProgramFailedToComplete as Trap;

    fn failure(depth: usize) -> VmFailure {
        VmFailure {
            program_id: Pubkey::new_unique(),
            kind: "ExceededMaxInstructions",
            syscall: None,
            invoke_depth: depth,
            pc: Some(31),
            elf: None,
            units_before: 10,
            units_after: 0,
            use_jit: false,
        }
    }

    fn wrapper(depth: usize) -> VmFailure {
        VmFailure {
            kind: "SyscallError",
            syscall: Some("InstructionError"),
            pc: None,
            ..failure(depth)
        }
    }

    fn finish_error(batch_index: usize, ix: u8, error: InstructionError) {
        finish_transaction(
            batch_index,
            &Err(TransactionError::InstructionError(ix, error)),
        );
    }

    #[test]
    fn exact_batch_and_instruction_even_when_preceding_slots_did_not_execute() {
        let scope = capture_wave();
        let first = failure(1);
        let second = failure(1);
        record(first, &Trap);
        finish_error(2, 4, Trap);
        finish_error(3, 4, Trap);
        record(second, &Trap);
        finish_error(5, 4, Trap);
        let errors = scope.finish();
        assert_eq!(errors.get(0, 4), None);
        assert_eq!(errors.get(2, 3), None);
        assert_eq!(errors.get(2, 4), Some(&first));
        assert_eq!(errors.get(3, 4), None);
        assert_eq!(errors.get(5, 4), Some(&second));
    }

    #[test]
    fn propagating_cpi_retains_the_actual_trap_and_its_own_meter() {
        let scope = capture_wave();
        let leaf = failure(3);
        record(leaf, &Trap);
        forward_cpi(&Trap);
        record(wrapper(2), &Trap);
        forward_cpi(&Trap);
        record(wrapper(1), &Trap);
        finish_error(0, 1, Trap);
        assert_eq!(scope.finish().get(0, 1), Some(&leaf));
    }

    #[test]
    fn forwarded_elf_detail_is_scoped_to_the_failed_instruction() {
        assert!(!capturing());
        let scope = capture_wave();
        assert!(capturing());
        let leaf = VmFailure {
            kind: "ElfError",
            pc: None,
            elf: Some(ElfFailure {
                kind: "UnresolvedSymbol",
                instruction: Some(37),
                file_offset: Some(64),
                symbol_sha256: Some([11; 32]),
            }),
            ..failure(2)
        };
        record(leaf, &Trap);
        forward_cpi(&Trap);
        record(wrapper(1), &Trap);
        finish_error(2, 4, Trap);
        finish_error(3, 4, Trap);
        let failures = scope.finish();
        assert!(!capturing());
        assert_eq!(failures.get(2, 4), Some(&leaf));
        assert_eq!(failures.get(3, 4), None);
    }

    #[test]
    fn swallowed_or_replaced_cpi_and_bank_errors_do_not_leak() {
        let scope = capture_wave();
        record(failure(2), &Trap);
        finish_error(0, 1, Trap);
        record(failure(2), &Trap);
        let outer = wrapper(1);
        record(outer, &Trap); // no forwarding branch taken
        finish_error(1, 2, Trap);
        record(failure(1), &Trap);
        finish_transaction(2, &Ok(()));
        finish_error(3, 1, Trap);
        record(failure(1), &InstructionError::Custom(1));
        finish_error(4, 3, InstructionError::Custom(2));
        record(failure(2), &Trap);
        begin_cpi();
        forward_cpi(&Trap);
        record(outer, &Trap);
        finish_error(5, 2, Trap);
        let errors = scope.finish();
        assert_eq!(errors.vm.len(), 2);
        assert_eq!(errors.get(1, 2), Some(&outer));
        assert_eq!(errors.get(5, 2), Some(&outer));
    }

    #[test]
    fn thread_local_scopes_restore_and_discard_unfinished_observations() {
        let scope = capture_wave();
        let first = failure(1);
        record(first, &Trap);
        {
            let _unfinished = capture_wave();
            record(failure(1), &Trap);
            finish_error(0, 0, Trap);
        }
        std::thread::spawn(|| {
            record(failure(1), &Trap);
            finish_error(0, 0, Trap);
        })
        .join()
        .unwrap();
        finish_error(1, 0, Trap);
        let errors = scope.finish();
        assert_eq!(errors.get(0, 0), None);
        assert_eq!(errors.get(1, 0), Some(&first));
        assert!(capture_wave().finish().vm.is_empty());
    }

    #[test]
    fn loader_only_survives_matching_bank_results_in_the_same_wave() {
        let loader = LoaderFailure {
            max_data_len: 1024,
            step: DeployStep::BufferState,
        };
        record_loader(loader);
        let wave = capture_wave();
        finish_error(0, 1, InstructionError::InvalidAccountData);
        record_loader(loader);
        finish_error(1, 1, Trap);
        record_loader(loader);
        finish_transaction(2, &Ok(()));
        finish_error(3, 1, InstructionError::InvalidAccountData);
        record_loader(loader);
        finish_error(5, 1, InstructionError::InvalidAccountData);
        finish_error(6, 1, InstructionError::InvalidAccountData);
        let failures = wave.finish();
        assert_eq!(failures.loader.len(), 1);
        assert_eq!(failures.loader(5, 1), Some(&loader));
        assert_eq!(failures.loader(5, 0), None);
        assert_eq!(failures.get(5, 1), None);
    }

    #[test]
    fn loader_budget_does_not_evict_vm_failures() {
        let wave = capture_wave();
        for tx in 0..=MAX_FAILURES {
            record_loader(LoaderFailure {
                max_data_len: tx,
                step: DeployStep::InvalidBuffer,
            });
            finish_error(tx, 1, InstructionError::InvalidAccountData);
        }
        record(failure(1), &Trap);
        finish_error(MAX_FAILURES + 1, 0, Trap);
        let failures = wave.finish();
        assert_eq!(failures.loader.len(), MAX_FAILURES);
        assert_eq!(failures.loader(MAX_FAILURES, 1), None);
        assert_eq!(failures.vm.len(), 1);
    }

    #[test]
    fn overflow_drops_only_excess_observations() {
        let scope = capture_wave();
        let vm = failure(1);
        for tx in 0..=MAX_FAILURES {
            record(vm, &Trap);
            finish_error(tx, 0, Trap);
        }
        let errors = scope.finish();
        assert_eq!(errors.vm.len(), MAX_FAILURES);
        assert_eq!(errors.get(0, 0), Some(&vm));
        assert_eq!(errors.get(MAX_FAILURES, 0), None);
    }
}
