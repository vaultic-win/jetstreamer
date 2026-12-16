//! Lossy replay evidence, deliberately outside the historical protocol.
//! Never wait for or read from a guardian, and never use stderr as a fallback.
use crate::observation_wire::{
    Account, Cursor, Observation, Vm, Vote, VoteStatus, FD_ENV, MAX_FRAME, MAX_KEYS, MAX_VOTE_SLOTS,
};
use jetstreamer_historical_protocol::InstructionError;
use solana_runtime::{bank::Bank, vm_failure::VmFailure};
use solana_sdk::{
    account::from_account,
    hash::{hash, Hasher},
    program_utils::limited_deserialize,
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

pub(crate) struct Trace(UnixDatagram);

impl Trace {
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
            Some(Self(UnixDatagram::from_raw_fd(owned)))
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
                self.0.as_raw_fd(),
                buf.as_ptr() as *const _,
                len,
                libc::MSG_DONTWAIT | libc::MSG_NOSIGNAL,
            ) == len as isize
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
    ) {
        if let Some(frame) = project(
            bank,
            entry,
            offset,
            transaction,
            instruction_index,
            error,
            vm,
        ) {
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
        vm: vm.map(|v| Vm {
            program_id: hex(v.program_id.as_ref()),
            kind: v.kind.into(),
            syscall: v.syscall.map(String::from),
            invoke_depth: v.invoke_depth as u64,
            pc: v.pc.map(|n| n as u64),
            units_before: v.units_before,
            units_after: v.units_after,
            use_jit: v.use_jit,
        }),
    })
}

#[cfg(test)]
pub(crate) fn test_pair() -> (Trace, UnixDatagram) {
    let (tx, rx) = UnixDatagram::pair().unwrap();
    rx.set_nonblocking(true).unwrap();
    (Trace(tx), rx)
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
        assert_ne!(trace.0.as_raw_fd(), tx.as_raw_fd());
        for fd in &[trace.0.as_raw_fd(), tx.as_raw_fd()] {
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
        tx.0.set_write_timeout(Some(std::time::Duration::from_millis(50)))
            .unwrap();
        assert!((0..32768).any(|_| !tx.send(&probe)));
        drop(rx);
        assert!(!tx.send(&probe));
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
