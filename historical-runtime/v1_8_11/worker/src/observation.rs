//! Lossy replay evidence, deliberately outside the historical protocol.
//! Never wait for or read from a guardian, and never use stderr as a fallback.
use crate::observation_wire::{
    Account, Boundary, Cursor, Elf, Freeze, Loader, LoaderFlags, LoaderStep, Observation, Rewards,
    Transition, Verifier, Vm, Vote, VoteStatus, FD_ENV, MAX_FRAME, MAX_KEYS, MAX_VOTE_SLOTS,
};
use jetstreamer_historical_protocol::{AccountWrite, InstructionError};
use solana_runtime::{
    bank::{Bank, RewardInfo, RewardType},
    vm_failure::{DeployStep, ElfFailure, LoaderFailure, VmFailure},
};
use solana_sdk::{
    account::from_account,
    bpf_loader_upgradeable, feature_set,
    hash::{hash, Hasher},
    loader_upgradeable_instruction::UpgradeableLoaderInstruction,
    program_utils::limited_deserialize,
    pubkey::Pubkey,
    sysvar::{slot_hashes, slot_hashes::SlotHashes},
    transaction::Transaction,
};
use solana_vote_program::{vote_instruction::VoteInstruction, vote_state::Vote as NativeVote};
use std::{
    convert::TryFrom,
    mem,
    os::unix::{
        io::{AsRawFd, FromRawFd, RawFd},
        net::UnixDatagram,
    },
};

pub(crate) struct Trace {
    socket: UnixDatagram,
    pending: Option<(u64, Transition)>,
    boundary: Option<Boundary>,
}

// Never rescan AccountsDb or retain accounts. Cap all passes over the
// already materialized epoch records and never report a partial total.
const MAX_EPOCH_RECORDS: usize = 2_097_152;

fn rewards(bank: &Bank) -> Option<Rewards> {
    let records = bank.rewards.try_read().ok()?;
    if records.len() > MAX_EPOCH_RECORDS {
        return None;
    }
    let mut totals = Rewards::default();
    for (_, reward) in records.iter() {
        let (count, lamports) = match reward.reward_type {
            RewardType::Staking => (&mut totals.staking_count, &mut totals.staking_lamports),
            RewardType::Voting => (&mut totals.voting_count, &mut totals.voting_lamports),
            _ => continue,
        };
        *count += 1;
        *lamports = lamports.checked_add(u64::try_from(reward.lamports).ok()?)?;
    }
    Some(totals)
}

// Freeze also adds fee and rent records. Keep only staking and voting,
// including duplicates. Sorting these fixed-width bytes makes the digest
// independent of the order in which parallel rewards reached the Bank.
fn reward_records(records: &[(Pubkey, RewardInfo)]) -> Option<Vec<[u8; 49]>> {
    if records.len() > MAX_EPOCH_RECORDS {
        return None;
    }
    let mut rows = Vec::with_capacity(records.len());
    for (key, reward) in records {
        let mut row = [0; 49];
        row[0] = match reward.reward_type {
            RewardType::Staking => 1,
            RewardType::Voting => 2,
            _ => continue,
        };
        row[1..33].copy_from_slice(key.as_ref());
        row[33..41].copy_from_slice(&reward.lamports.to_le_bytes());
        row[41..].copy_from_slice(&reward.post_balance.to_le_bytes());
        rows.push(row);
    }
    Some(rows)
}

fn reward_digest(mut rows: Vec<[u8; 49]>) -> String {
    rows.sort_unstable();
    let mut h = Hasher::default();
    h.hash(b"jetstreamer-opening-rewards-v1\0");
    h.hash(&(rows.len() as u64).to_le_bytes());
    for row in &rows {
        h.hash(row);
    }
    hex(h.result().as_ref())
}

fn freeze(bank: &Bank) -> Option<Freeze> {
    let (delta, fork) = bank.take_freeze_inputs()?;
    // Drop the read guard before sorting. No partial digest on contention
    // or overflow, and no reward records retained on the trace.
    let rows = bank
        .rewards
        .try_read()
        .ok()
        .and_then(|r| reward_records(&r));
    Some(Freeze {
        accounts_delta_hash: hex(delta.as_ref()),
        hard_fork_data: fork.map(|buf| hex(&buf)),
        reward_records_sha256: rows.map(reward_digest),
    })
}

fn transition(parent_epoch: u64, bank: &Bank, writes: &[AccountWrite]) -> Option<Transition> {
    if parent_epoch >= bank.epoch() || writes.len() > MAX_EPOCH_RECORDS {
        return None;
    }
    let key = slot_hashes::id();
    let slot_hashes = writes
        .iter()
        .find(|w| w.pubkey.as_slice() == key.as_ref())?;
    Some(Transition {
        parent_epoch,
        epoch: bank.epoch(),
        // Both worker constructors use NewBankOptions::default(), so the
        // activated child feature selects the threaded reward branch.
        optimize_epoch_boundary_updates: bank
            .feature_set
            .is_active(&feature_set::optimize_epoch_boundary_updates::id()),
        write_count: writes.len() as u64,
        first_write_version: writes.first()?.write_version,
        last_write_version: writes.last()?.write_version,
        slot_hashes_write_version: slot_hashes.write_version,
        rewards: rewards(bank),
    })
}

impl Trace {
    fn new(socket: UnixDatagram) -> Self {
        Self {
            socket,
            pending: None,
            boundary: None,
        }
    }

    // Capture a transition only if we created that child. A restored bank
    // has no construction drain and cannot supply this evidence.
    pub fn child_created(&mut self, parent_epoch: u64, bank: &Bank, writes: &[AccountWrite]) {
        self.pending = transition(parent_epoch, bank, writes).map(|t| {
            bank.observe_freeze();
            (bank.slot(), t)
        });
    }

    pub fn frozen_parent(&mut self, bank: &Bank) {
        self.boundary = self.pending.take().and_then(|(slot, transition)| {
            if slot != bank.slot() || transition.epoch != bank.epoch() || !bank.is_frozen() {
                return None;
            }
            Some(Boundary {
                parent_slot: bank.parent_slot(),
                parent_hash: hex(bank.parent_hash().as_ref()),
                slot,
                bank_hash: hex(bank.hash().as_ref()),
                last_blockhash: hex(bank.last_blockhash().as_ref()),
                capitalization: bank.capitalization(),
                signature_count: bank.signature_count(),
                transition,
                freeze: freeze(bank),
            })
        });
    }

    pub fn inherited() -> Option<Self> {
        let raw = std::env::var(FD_ENV).ok()?;
        let fd = raw.parse::<RawFd>().ok()?;
        if raw != fd.to_string() {
            return None;
        }
        Self::from_inherited_fd(fd)
    }

    fn from_inherited_fd(fd: RawFd) -> Option<Self> {
        if fd < 3 || !anonymous_pair(fd) {
            return None;
        }
        // The environment does not transfer Rust ownership of an arbitrary
        // FD. Keep the original close-on-exec and own only our new duplicate.
        unsafe {
            if libc::fcntl(fd, libc::F_SETFD, libc::FD_CLOEXEC) != 0 {
                return None;
            }
            let owned = libc::fcntl(fd, libc::F_DUPFD_CLOEXEC, 3);
            if owned < 0 {
                return None;
            }
            Some(Self::new(UnixDatagram::from_raw_fd(owned)))
        }
    }

    pub fn cursor(&self, bank: &Bank, entry: u64, offset: usize, count: usize) {
        let cursor = Cursor {
            version: 1,
            slot: bank.slot(),
            parent_slot: bank.parent_slot(),
            entry,
            offset: offset as u64,
            count: count as u64,
        };
        // Even five u64::MAX values fit. Keep the hot path allocation-free.
        if cursor.valid() {
            self.send_json(&cursor, &mut [0; 256]);
        }
    }

    pub fn send(&self, frame: &Observation) -> bool {
        frame.valid() && self.send_json(frame, &mut [0; MAX_FRAME])
    }

    fn send_json(&self, frame: &impl serde::Serialize, buf: &mut [u8]) -> bool {
        let mut dst = &mut buf[..];
        if serde_json::to_writer(&mut dst, frame).is_err() {
            return false;
        }
        let remaining = dst.len();
        let len = buf.len() - remaining;
        // A full buffer, a lost peer, or an interrupted syscall loses one
        // observation. No retry, allocation queue or IPC backpressure.
        unsafe {
            libc::send(
                self.socket.as_raw_fd(),
                buf.as_ptr() as *const _,
                len,
                libc::MSG_DONTWAIT | libc::MSG_NOSIGNAL,
            ) == len as isize
        }
    }

    fn attach_boundary(&self, frame: &mut Observation, buf: &mut [u8]) {
        if let Some(b) = self.boundary.as_ref().filter(|b| b.matches(frame)) {
            if let Some(vote) = &mut frame.vote {
                vote.boundary = Some(b.clone());
            }
            // Keep older evidence in preference to new fields, before the
            // single nonblocking send. Never retry a failed socket write.
            if serde_json::to_writer(&mut *buf, &*frame).is_err() {
                if b.freeze.is_some() {
                    if let Some(boundary) = frame.vote.as_mut().and_then(|v| v.boundary.as_mut()) {
                        boundary.freeze = None;
                    }
                    if serde_json::to_writer(buf, &*frame).is_ok() {
                        return;
                    }
                }
                if let Some(vote) = &mut frame.vote {
                    vote.boundary = None;
                }
            }
        }
    }

    pub fn failure(
        &self,
        bank: &Bank,
        entry: u64,
        offset: usize,
        transaction: &Transaction,
        instruction_index: u8,
        error: &InstructionError,
        vm: Option<&VmFailure>,
        loader: Option<&LoaderFailure>,
    ) {
        if let Some(mut frame) = project(
            bank,
            entry,
            offset,
            transaction,
            instruction_index,
            error,
            vm,
            loader,
        ) {
            if self.boundary.is_some() {
                self.attach_boundary(&mut frame, &mut [0; MAX_FRAME]);
            }
            self.send(&frame);
        }
    }
}

// The historical worker is Linux-only. Both ends of socketpair(AF_UNIX,
// SOCK_DGRAM, ...) have an address containing only sa_family_t. Reject even
// abstract names as well as pathname sockets and unconnected datagrams.
fn anonymous_pair(fd: RawFd) -> bool {
    unsafe {
        let mut kind: libc::c_int = 0;
        let mut len = mem::size_of_val(&kind) as libc::socklen_t;
        if libc::getsockopt(
            fd,
            libc::SOL_SOCKET,
            libc::SO_TYPE,
            &mut kind as *mut _ as *mut _,
            &mut len,
        ) != 0
            || kind != libc::SOCK_DGRAM
        {
            return false;
        }
        let mut addr: libc::sockaddr = mem::zeroed();
        len = mem::size_of_val(&addr) as libc::socklen_t;
        let unnamed = mem::size_of::<libc::sa_family_t>() as libc::socklen_t;
        if libc::getsockname(fd, &mut addr, &mut len) != 0
            || len != unnamed
            || addr.sa_family != libc::AF_UNIX as libc::sa_family_t
        {
            return false;
        }
        len = mem::size_of_val(&addr) as libc::socklen_t;
        libc::getpeername(fd, &mut addr, &mut len) == 0
            && len == unnamed
            && addr.sa_family == libc::AF_UNIX as libc::sa_family_t
    }
}

fn hex(data: &[u8]) -> String {
    const DIGITS: &[u8] = b"0123456789abcdef";
    let mut out = String::with_capacity(data.len() * 2);
    for &byte in data {
        out.push(DIGITS[(byte >> 4) as usize] as char);
        out.push(DIGITS[(byte & 15) as usize] as char);
    }
    out
}

fn vote_context(vote: &NativeVote, history: Option<&SlotHashes>) -> Option<Vote> {
    let (status, slot_hash) = match (vote.slots.last(), history) {
        (None, _) => (VoteStatus::Empty, None),
        (Some(_), None) => (VoteStatus::Unavailable, None),
        (Some(slot), Some(history)) => match history.get(slot) {
            None => (VoteStatus::Missing, None),
            Some(h) => (
                if h == &vote.hash {
                    VoteStatus::Match
                } else {
                    VoteStatus::Mismatch
                },
                Some(hex(h.as_ref())),
            ),
        },
    };
    Some(Vote {
        slot_count: u16::try_from(vote.slots.len()).ok()?,
        slots: vote.slots[vote.slots.len().saturating_sub(MAX_VOTE_SLOTS)..].to_vec(),
        hash: hex(vote.hash.as_ref()),
        slot_hash,
        status,
        boundary: None,
    })
}

fn project(
    bank: &Bank,
    entry: u64,
    offset: usize,
    transaction: &Transaction,
    instruction_index: u8,
    error: &InstructionError,
    vm: Option<&VmFailure>,
    loader: Option<&LoaderFailure>,
) -> Option<Observation> {
    let message = &transaction.message;
    let ix = message.instructions.get(instruction_index as usize)?;
    let program_id = message.account_keys.get(ix.program_id_index as usize)?;
    let vote = if *program_id == solana_vote_program::id() {
        match limited_deserialize::<VoteInstruction>(&ix.data) {
            Ok(VoteInstruction::Vote(v)) | Ok(VoteInstruction::VoteSwitch(v, _)) => {
                let history = bank
                    .get_account(&slot_hashes::id())
                    .and_then(|a| from_account::<SlotHashes, _>(&a));
                vote_context(&v, history.as_ref())
            }
            _ => None,
        }
    } else {
        None
    };
    let account_count = u16::try_from(ix.accounts.len()).ok()?;
    let mut accounts = Vec::with_capacity(MAX_KEYS.min(ix.accounts.len()));
    let mut digest = Hasher::default();
    for &index in &ix.accounts {
        let key = message.account_keys.get(index as usize)?;
        // Commit to every ordered instruction account, including repeats.
        digest.hash(&[index]);
        digest.hash(key.as_ref());
        if accounts.len() < MAX_KEYS {
            accounts.push(Account {
                index,
                key: hex(key.as_ref()),
                signer: message.is_signer(index as usize),
                writable: message.is_writable(index as usize, bank.demote_program_write_locks()),
            });
        }
    }
    // Match the recorded deploy to the original top-level instruction. A
    // mismatch drops only the optional detail, never the basic observation.
    let loader = loader
        .filter(|failure| {
            cfg!(feature = "passive-loader-observer")
                && vm.is_none()
                && matches!(error, InstructionError::InvalidAccountData)
                && bpf_loader_upgradeable::check_id(program_id)
                && account_count >= 8
                && matches!(
                    limited_deserialize(&ix.data),
                    Ok(UpgradeableLoaderInstruction::DeployWithMaxDataLen { max_data_len })
                        if max_data_len == failure.max_data_len
                )
        })
        .map(Loader::from);
    Some(Observation {
        version: 1,
        slot: bank.slot(),
        entry,
        offset: offset as u64,
        signature_sha256: hex(hash(transaction.signatures.first()?.as_ref()).as_ref()),
        instruction_index,
        // The outcome was already normalized, including removal of any
        // Borsh error text. Require the same closed enum as the guardian.
        error: serde_json::from_value(serde_json::to_value(error).ok()?).ok()?,
        program_id: hex(program_id.as_ref()),
        instruction_data_sha256: hex(hash(&ix.data).as_ref()),
        account_count,
        accounts_sha256: hex(digest.result().as_ref()),
        accounts,
        bank_slot: bank.slot(),
        parent_slot: bank.parent_slot(),
        parent_hash: hex(bank.parent_hash().as_ref()),
        vote,
        vm: vm.map(Vm::from),
        loader,
    })
}

impl From<&VmFailure> for Vm {
    fn from(v: &VmFailure) -> Self {
        Self {
            program_id: hex(v.program_id.as_ref()),
            kind: v.kind.into(),
            syscall: v.syscall.map(String::from),
            invoke_depth: v.invoke_depth as u64,
            pc: v.pc.map(|n| n as u64),
            units_before: v.units_before,
            units_after: v.units_after,
            use_jit: v.use_jit,
            elf: v.elf.map(Elf::from),
        }
    }
}

impl From<ElfFailure> for Elf {
    fn from(elf: ElfFailure) -> Self {
        Self {
            kind: elf.kind.into(),
            instruction: elf.instruction.map(|n| n as u64),
            file_offset: elf.file_offset.map(|n| n as u64),
            symbol_sha256: elf.symbol_sha256.map(|sha| hex(&sha)),
        }
    }
}

impl From<&LoaderFailure> for Loader {
    fn from(failure: &LoaderFailure) -> Self {
        let (step, program, elf, verifier) = match failure.step {
            DeployStep::ProgramState => (LoaderStep::ProgramState, None, None, None),
            DeployStep::BufferState => (LoaderStep::BufferState, None, None, None),
            DeployStep::InvalidBuffer => (LoaderStep::InvalidBuffer, None, None, None),
            DeployStep::NativeInvoke => (LoaderStep::NativeInvoke, None, None, None),
            DeployStep::FromElf(p, e) => (LoaderStep::FromElf, Some(p), Some(Elf::from(e)), None),
            DeployStep::Verify(p, v) => (
                LoaderStep::Verify,
                Some(p),
                None,
                Some(Verifier {
                    kind: v.kind.into(),
                    instruction: v.instruction.map(|n| n as u64),
                }),
            ),
        };
        Self {
            step,
            max_data_len: failure.max_data_len as u64,
            program_len: program.map(|p| p.len as u64),
            program_sha256: program.map(|p| hex(&p.sha256)),
            flags: program.map(|p| LoaderFlags {
                reject_unresolved_syscalls: p.reject_unresolved_syscalls,
                reject_section_virtual_address_file_offset_mismatch: p
                    .reject_section_virtual_address_file_offset_mismatch,
                verify_mul64_imm_nonzero: p.verify_mul64_imm_nonzero,
                verify_shift32_imm: p.verify_shift32_imm,
                reject_all_writable_sections: p.reject_all_writable_sections,
            }),
            elf,
            verifier,
        }
    }
}

#[cfg(test)]
pub(crate) fn test_pair() -> (Trace, UnixDatagram) {
    let (tx, rx) = UnixDatagram::pair().unwrap();
    rx.set_nonblocking(true).unwrap();
    (Trace::new(tx), rx)
}

#[cfg(test)]
mod tests {
    use super::*;
    use solana_sdk::hash::Hash;
    use std::os::unix::net::UnixStream;

    #[test]
    fn requires_connected_unnamed_unix_datagrams() {
        let (tx, _peer) = UnixDatagram::pair().unwrap();
        assert!(anonymous_pair(tx.as_raw_fd()));
        let trace = Trace::from_inherited_fd(tx.as_raw_fd()).unwrap();
        assert_ne!(trace.socket.as_raw_fd(), tx.as_raw_fd());
        for fd in &[trace.socket.as_raw_fd(), tx.as_raw_fd()] {
            assert_eq!(unsafe { libc::fcntl(*fd, libc::F_GETFD) }, libc::FD_CLOEXEC);
        }
        drop(trace);
        assert!(anonymous_pair(tx.as_raw_fd()));
        let (stream, _peer) = UnixStream::pair().unwrap();
        assert!(!anonymous_pair(stream.as_raw_fd()));
        let named = tempfile::tempdir().unwrap();
        let path = named.path().join("evidence.sock");
        let receiver = UnixDatagram::bind(&path).unwrap();
        let sender = UnixDatagram::unbound().unwrap();
        assert!(!anonymous_pair(sender.as_raw_fd()));
        sender.connect(path).unwrap();
        assert!(!anonymous_pair(sender.as_raw_fd()));
        assert!(!anonymous_pair(receiver.as_raw_fd()));
    }

    #[test]
    fn datagrams_are_atomic_and_failure_is_lossy() {
        let (tx, rx) = test_pair();
        let probe = Observation::probe();
        assert!(tx.send(&probe));
        let mut buf = [0u8; MAX_FRAME + 1];
        let n = rx.recv(&mut buf).unwrap();
        assert_eq!(&buf[..n], serde_json::to_vec(&probe).unwrap().as_slice());
        let mut invalid = probe.clone();
        invalid.vm.as_mut().unwrap().kind = "untrusted log".into();
        assert!(!tx.send(&invalid));
        assert_eq!(
            rx.recv(&mut buf).unwrap_err().kind(),
            std::io::ErrorKind::WouldBlock
        );
        // Limit even a regressed blocking sender to a short wait.
        tx.socket
            .set_write_timeout(Some(std::time::Duration::from_millis(50)))
            .unwrap();
        assert!((0..32768).any(|_| !tx.send(&probe)));
        drop(rx);
        assert!(!tx.send(&probe));
    }

    #[test]
    fn elf_projection_is_bounded_and_preserves_legacy_bytes() {
        use solana_runtime::vm_failure::ElfFailure;
        let probe = Observation::elf_probe();
        let mut legacy = probe.clone();
        legacy.vm.as_mut().unwrap().elf = None;
        let bytes = serde_json::to_vec(&legacy).unwrap();
        assert_eq!(
            hex(hash(&bytes).as_ref()),
            "41da02facea06e9506ce9ac1c6167d4811edd0059f528c0891f5c75d0fd2a4cd"
        );
        let decoded: Observation = serde_json::from_slice(&bytes).unwrap();
        assert!(decoded.valid());
        assert_eq!(decoded, legacy);
        assert_eq!(serde_json::to_vec(&decoded).unwrap(), bytes);

        let mut vm = VmFailure {
            program_id: Pubkey::new_from_array([2; 32]),
            kind: "ElfError",
            syscall: None,
            invoke_depth: 1,
            pc: None,
            units_before: 200_000,
            units_after: 0,
            use_jit: false,
            elf: Some(ElfFailure {
                kind: "UnresolvedSymbol",
                instruction: Some(37),
                file_offset: Some(64),
                symbol_sha256: Some([11; 32]),
            }),
        };
        assert_eq!(Some(Vm::from(&vm)), probe.vm);
        assert!(probe.valid());
        let bytes = serde_json::to_vec(&probe).unwrap();
        assert_eq!(
            hex(hash(&bytes).as_ref()),
            "25e6f42857b4b4db40dfce5c24e20579eddad7659877051121edf690fbc39e16"
        );
        assert_eq!(
            serde_json::from_slice::<Observation>(&bytes).unwrap(),
            probe
        );
        vm.elf.as_mut().unwrap().symbol_sha256 = Some(hash(b"guest-symbol").to_bytes());
        let mut frame = probe;
        frame.vm = Some(Vm::from(&vm));
        let (trace, rx) = test_pair();
        assert!(trace.send(&frame));
        let mut buf = [0; MAX_FRAME + 1];
        let n = rx.recv(&mut buf).unwrap();
        assert!(n <= MAX_FRAME);
        let json = std::str::from_utf8(&buf[..n]).unwrap();
        assert!(!json.contains("guest-symbol"));
        assert!(json.contains("5575f53de1c65480c92fbf06059ac59a62a1459a4b6adc84dbfcc52e9a16d9a2"));
        assert_eq!(serde_json::from_str::<Observation>(json).unwrap(), frame);
    }

    #[test]
    fn vote_hash_is_compared_only_to_the_last_voted_slot() {
        let hash = Hash::new_from_array([9; 32]);
        let history = SlotHashes::new(&[(1, hash), (2, Hash::default())]);
        let mut vote = NativeVote::new(vec![1, 2], hash);
        let mismatch = vote_context(&vote, Some(&history)).unwrap();
        assert_eq!(mismatch.status, VoteStatus::Mismatch);
        assert_eq!(mismatch.slot_hash, Some("00".repeat(32)));
        vote.slots.pop();
        assert_eq!(
            vote_context(&vote, Some(&history)).unwrap().status,
            VoteStatus::Match
        );
        vote.slots = (0..128).collect();
        let missing = vote_context(&vote, Some(&history)).unwrap();
        assert_eq!(missing.status, VoteStatus::Missing);
        assert_eq!(missing.slot_count, 128);
        assert_eq!(missing.slots, (96..128).collect::<Vec<_>>());
        assert_eq!(
            vote_context(&vote, None).unwrap().status,
            VoteStatus::Unavailable
        );
        vote.slots.clear();
        assert_eq!(
            vote_context(&vote, Some(&history)).unwrap().status,
            VoteStatus::Empty
        );
    }

    #[test]
    fn freeze_captures_the_actual_fork_once_and_does_not_depend_on_a_reward_lock() {
        use solana_runtime::genesis_utils::create_genesis_config_with_leader;
        use solana_sdk::hash::{extend_and_hash, hashv};
        use std::sync::Arc;

        let leader = Pubkey::new_from_array([7; 32]);
        let mut genesis = create_genesis_config_with_leader(1_000_000, &leader, 500_000);
        genesis.genesis_config.ticks_per_slot = 1;
        let parent = Arc::new(Bank::new(&genesis.genesis_config));
        parent.register_tick(&Hash::new_from_array([1; 32]));
        parent.observe_freeze();
        parent.freeze();
        let held = parent.rewards.write().unwrap();
        let observed = freeze(&parent).unwrap();
        assert_eq!(observed.reward_records_sha256, None);
        assert_eq!(observed.hard_fork_data, None);
        assert!(freeze(&parent).is_none());
        drop(held);

        let child = Bank::new_from_parent(&parent, &leader, 1);
        child.hard_forks().write().unwrap().register(1);
        child.observe_freeze();
        child.register_tick(&Hash::new_from_array([2; 32]));
        child.freeze();
        let cursor = child.accounts().accounts_db.next_write_version();
        // Even a subsequent registration cannot change the frozen inputs.
        child.hard_forks().write().unwrap().register(1);
        let (delta, fork) = child.take_freeze_inputs().unwrap();
        assert_eq!(fork, Some(1u64.to_le_bytes()));
        let base = hashv(&[
            child.parent_hash().as_ref(),
            delta.as_ref(),
            &child.signature_count().to_le_bytes(),
            child.last_blockhash().as_ref(),
        ]);
        assert_eq!(extend_and_hash(&base, &fork.unwrap()), child.hash());
        assert_eq!(child.accounts().accounts_db.next_write_version(), cursor);
        assert!(child.take_freeze_inputs().is_none());
    }

    #[test]
    fn reward_commitment_sorts_fixed_width_bytes_and_preserves_duplicates() {
        use RewardType::{Fee, Rent, Staking, Voting};
        let record = |kind, key, lamports, post_balance| {
            (
                Pubkey::new_from_array([key; 32]),
                RewardInfo {
                    reward_type: kind,
                    lamports,
                    post_balance,
                    commission: None,
                },
            )
        };
        let digest = |records: &[_]| reward_digest(reward_records(records).unwrap());
        // Same independent vector as the finalized RPC comparison.
        assert_eq!(
            digest(&[record(Voting, 4, 7, 9), record(Staking, 3, 10, 20)]),
            "49865ae1b2654ac26b9c01318a39bb668016b81e82f30536232f54ae6531d8c5"
        );
        let stake = record(Staking, 4, -2, 256);
        let vote = record(Voting, 2, 3, 200);
        let mut rows = vec![
            vote,
            record(Fee, 5, 1, 1),
            stake,
            record(Staking, 4, 1, u64::MAX),
            record(Rent, 6, -1, 0),
            stake,
        ];
        let expected = "d5826521cd14bec25f5e7a88e127361ad7b6458584c76ee9f7e298742907e44e";
        assert_eq!(digest(&rows), expected);
        rows.reverse();
        rows[0].1.commission = Some(99);
        assert_eq!(digest(&rows), expected);
        rows.remove(0);
        assert_ne!(digest(&rows), expected);
        assert_eq!(
            digest(&[]),
            "911cb00d91e4c0cbd145c2ff9a03989e8fc246b74ec5d8c79d341dc2c96c69e6"
        );
        let stake = record(Staking, 1, 10, 100);
        let vote_probe = Observation::freeze_probe().vote.unwrap();
        let proof = vote_probe.boundary.unwrap().freeze.unwrap();
        assert_eq!(
            Some(digest(&[vote, stake, stake])),
            proof.reward_records_sha256
        );
    }

    #[test]
    fn freeze_preserves_legacy_probe_bytes_and_falls_back_before_dropping_boundary() {
        let old = Observation::boundary_probe();
        let full = Observation::freeze_probe();
        for (probe, sha) in &[
            (
                Observation::probe(),
                "794301b4a3e27f653032c2f8188c36167e6063eb163d2a849936288c4fec8e4c",
            ),
            (
                old,
                "68e15959f6b079a207b4e9f52f115b99ada6fdf58eac498e9326bd7a0681572a",
            ),
            (
                full.clone(),
                "3acfa5f159d0d99ab31f9379808033cec206bf2cf2c5514d62a4d8a6917b6e43",
            ),
        ] {
            let bytes = serde_json::to_vec(probe).unwrap();
            assert!(probe.valid());
            assert_eq!(hex(hash(&bytes).as_ref()), *sha);
            let decoded: Observation = serde_json::from_slice(&bytes).unwrap();
            assert_eq!(&decoded, probe);
        }
        let (mut trace, _) = test_pair();
        let mut frame = full.clone();
        trace.boundary = frame.vote.as_mut().unwrap().boundary.take();
        let mut legacy = full.clone();
        let vote = legacy.vote.as_mut().unwrap();
        vote.boundary.as_mut().unwrap().freeze = None;
        let mut buf = serde_json::to_vec(&legacy).unwrap();
        trace.attach_boundary(&mut frame, &mut buf);
        assert_eq!(frame, legacy);
        assert_eq!(buf, serde_json::to_vec(&legacy).unwrap());
        trace.attach_boundary(&mut frame, &mut [0; MAX_FRAME]);
        assert_eq!(frame, full);
    }

    #[test]
    fn freeze_rejects_malformed_optional_fields_and_unknown_payloads() {
        let value = serde_json::to_value(Observation::freeze_probe()).unwrap();
        for (key, bad) in &[
            ("accounts_delta_hash", "ff".repeat(31)),
            ("accounts_delta_hash", "AA".repeat(32)),
            ("hard_fork_data", "00".repeat(9)),
            ("hard_fork_data", "GG".repeat(8)),
            ("reward_records_sha256", String::new()),
            ("reward_records_sha256", "AB".repeat(32)),
        ] {
            let mut invalid = value.clone();
            invalid["vote"]["boundary"]["freeze"][*key] = serde_json::json!(bad);
            assert!(!serde_json::from_value::<Observation>(invalid)
                .unwrap()
                .valid());
        }
        let mut unknown = value.clone();
        unknown["vote"]["boundary"]["freeze"]["raw"] = serde_json::json!("untrusted");
        assert!(serde_json::from_value::<Observation>(unknown).is_err());
        let mut partial = value;
        partial["vote"]["boundary"]["freeze"]["hard_fork_data"] = serde_json::Value::Null;
        partial["vote"]["boundary"]["freeze"]["reward_records_sha256"] = serde_json::Value::Null;
        assert!(serde_json::from_value::<Observation>(partial)
            .unwrap()
            .valid());
    }

    #[test]
    fn boundary_requires_a_matching_parent_and_checked_transition() {
        let frame = Observation::boundary_probe();
        assert!(frame.valid());
        assert_eq!(frame.program_id, hex(solana_vote_program::id().as_ref()));
        let (mut trace, rx) = test_pair();
        let mut original = frame.clone();
        trace.boundary = original.vote.as_mut().unwrap().boundary.take();
        let mut small = serde_json::to_vec(&original).unwrap();
        assert!(!std::str::from_utf8(&small).unwrap().contains("boundary"));
        let mut legacy: Observation = serde_json::from_slice(&small).unwrap();
        trace.attach_boundary(&mut legacy, &mut small);
        assert_eq!(legacy, original);
        trace.attach_boundary(&mut legacy, &mut [0; MAX_FRAME]);
        assert_eq!(legacy, frame);
        assert!(trace.send(&legacy));
        let mut buf = [0; MAX_FRAME + 1];
        let n = rx.recv(&mut buf).unwrap();
        assert!(n <= MAX_FRAME);
        assert_eq!(
            serde_json::from_slice::<Observation>(&buf[..n]).unwrap(),
            frame
        );

        for (path, bad) in &[
            ("/parent_hash", serde_json::json!("01".repeat(32))),
            ("/parent_slot", serde_json::json!(39)),
            ("/program_id", serde_json::json!("03".repeat(32))),
            ("/error", serde_json::json!({"Custom": 3})),
            ("/vote/slots/1", serde_json::json!(40)),
            ("/vote/slot_hash", serde_json::json!("02".repeat(32))),
            ("/vote/status", serde_json::json!("Match")),
            ("/vote/boundary/slot", serde_json::json!(42)),
            ("/vote/boundary/parent_slot", serde_json::json!(41)),
            ("/vote/boundary/parent_hash", serde_json::json!("bad")),
            ("/vote/boundary/last_blockhash", serde_json::json!("bad")),
            ("/vote/boundary/transition/epoch", serde_json::json!(1)),
            (
                "/vote/boundary/transition/write_count",
                serde_json::json!(9),
            ),
            (
                "/vote/boundary/transition/slot_hashes_write_version",
                serde_json::json!(110),
            ),
            (
                "/vote/boundary/transition/rewards/staking_count",
                serde_json::json!(0),
            ),
        ] {
            let mut val = serde_json::to_value(&frame).unwrap();
            *val.pointer_mut(path).unwrap() = bad.clone();
            assert!(
                !serde_json::from_value::<Observation>(val).unwrap().valid(),
                "{}",
                path
            );
        }
        let mut val = serde_json::to_value(&frame).unwrap();
        val["vote"]["boundary"]["log"] = serde_json::json!("untrusted");
        assert!(serde_json::from_value::<Observation>(val).is_err());

        let vote = original.vote.as_mut().unwrap();
        vote.hash = vote.slot_hash.clone().unwrap();
        vote.status = VoteStatus::Match;
        trace.attach_boundary(&mut original, &mut [0; MAX_FRAME]);
        assert!(original.valid());
        assert!(original.vote.unwrap().boundary.is_none());
    }

    #[test]
    fn boundary_with_full_accounts_and_vote_tail_fits_one_datagram() {
        let mut frame = Observation::freeze_probe();
        frame.vm = Observation::probe().vm;
        let vm = frame.vm.as_mut().unwrap();
        vm.kind = "SyscallError".into();
        vm.syscall = Some("InvokeContextBorrowFailed".into());
        vm.invoke_depth = 64;
        vm.pc = Some(u64::MAX);
        vm.units_before = u64::MAX;
        vm.units_after = u64::MAX;
        frame.instruction_index = u8::MAX;
        frame.entry = u64::MAX;
        frame.offset = u64::MAX;
        frame.slot = u64::MAX;
        frame.bank_slot = frame.slot;
        frame.parent_slot = frame.slot - 1;
        frame.account_count = u16::MAX;
        frame.accounts[0].signer = false;
        frame.accounts[0].writable = false;
        frame.accounts[0].index = u8::MAX;
        frame.accounts = vec![frame.accounts[0].clone(); MAX_KEYS];
        let vote = frame.vote.as_mut().unwrap();
        vote.slot_count = u16::MAX;
        vote.slots = vec![frame.parent_slot; MAX_VOTE_SLOTS];
        let b = vote.boundary.as_mut().unwrap();
        b.slot = frame.parent_slot;
        b.parent_slot = b.slot - 1;
        b.capitalization = u64::MAX;
        b.signature_count = u64::MAX;
        let t = &mut b.transition;
        t.parent_epoch = u64::MAX - 1;
        t.epoch = u64::MAX;
        t.optimize_epoch_boundary_updates = false;
        t.first_write_version = 10_000_000_000_000_000_000;
        t.last_write_version = u64::MAX;
        t.write_count = t.last_write_version - t.first_write_version + 1;
        t.slot_hashes_write_version = t.last_write_version;
        let rewards = t.rewards.as_mut().unwrap();
        rewards.voting_count = u64::MAX;
        rewards.staking_count = u64::MAX;
        rewards.voting_lamports = u64::MAX;
        rewards.staking_lamports = u64::MAX;
        assert!(frame.valid());
        assert!(serde_json::to_vec(&frame).unwrap().len() <= MAX_FRAME);
    }

    #[test]
    fn wire_limits_and_closed_fields_are_enforced() {
        let mut frame = Observation::probe();
        frame.accounts = vec![frame.accounts[0].clone(); MAX_KEYS];
        frame.account_count = u16::MAX;
        frame.vote = Some(Vote {
            slot_count: u16::MAX,
            slots: vec![u64::MAX; MAX_VOTE_SLOTS],
            hash: "00".repeat(32),
            slot_hash: Some("01".repeat(32)),
            status: VoteStatus::Mismatch,
            boundary: None,
        });
        assert!(frame.valid());
        let bytes = serde_json::to_vec(&frame).unwrap();
        assert!(bytes.len() <= MAX_FRAME);
        assert_eq!(
            serde_json::from_slice::<Observation>(&bytes).unwrap(),
            frame
        );
        let mut value = serde_json::to_value(&frame).unwrap();
        value["vm"]["detail"] = serde_json::json!("untrusted text");
        assert!(serde_json::from_value::<Observation>(value).is_err());
        for (key, bad) in &[
            ("signature_sha256", serde_json::json!("NOT A SIGNATURE")),
            ("bank_slot", serde_json::json!(43)),
            ("accounts_sha256", serde_json::json!("AA".repeat(32))),
            ("account_count", serde_json::json!(1)),
            ("version", serde_json::json!(2)),
        ] {
            let mut value = serde_json::to_value(&frame).unwrap();
            value[*key] = bad.clone();
            assert!(!serde_json::from_value::<Observation>(value)
                .unwrap()
                .valid());
        }
        let mut invalid = frame.clone();
        invalid.vote.as_mut().unwrap().status = VoteStatus::Match;
        assert!(!invalid.valid());
        let mut invalid = frame.clone();
        invalid.vote.as_mut().unwrap().slots.push(0);
        assert!(!invalid.valid());
        frame.vm.as_mut().unwrap().syscall = Some("untrusted text".into());
        assert!(!frame.valid());
    }
}
