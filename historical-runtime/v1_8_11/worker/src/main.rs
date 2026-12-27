mod leader_schedule;
mod observation;
mod observation_wire;
mod poh_backend;
mod runtime;
mod snapshot;

use jetstreamer_historical_protocol::{
    read_frame, write_frame, AccountWrite, BackendQualification, EntryProcessed,
    EntryProcessedChunk, EntryProcessedChunkBody, EntryRequest, Handshake, Request, RequestBody,
    Response, ResponseBody, TransactionOutcome, WorkerError, WorkerErrorCode, MAINNET_GENESIS_HASH,
    MAX_FRAME_BYTES, PROTOCOL_VERSION,
};
use runtime::{ProcessEntriesError, RuntimeState};
use solana_sdk::system_instruction::MAX_PERMITTED_DATA_LENGTH;
use std::{io, mem};

#[cfg(all(feature = "turbine-return-data-observer", feature = "poh-force-soft"))]
compile_error!("turbine-return-data-observer requires ordinary PoH dispatch");

#[cfg(all(feature = "turbine-ed25519-observer", feature = "poh-force-soft"))]
compile_error!("turbine-ed25519-observer requires ordinary PoH dispatch");

#[cfg(all(feature = "ed25519-only-observer", feature = "poh-force-soft"))]
compile_error!("ed25519-only-observer requires ordinary PoH dispatch");

const _: [(); 1] = [(); (cfg!(feature = "turbine-return-data-observer")
    == solana_runtime::bank::TURBINE_RETURN_DATA_OBSERVER) as usize];
const _: [(); 1] = [(); (cfg!(feature = "turbine-ed25519-observer")
    == solana_runtime::bank::TURBINE_ED25519_OBSERVER) as usize];
const _: [(); 1] = [(); (cfg!(feature = "ed25519-only-observer")
    == solana_runtime::bank::ED25519_ONLY_OBSERVER) as usize];
const MAINNET_FEATURE_ACCOUNTS: bool = !cfg!(any(
    feature = "passive-loader-observer",
    feature = "turbine-only-observer",
    feature = "epoch271-boundary-trace"
));
const _: [(); 1] =
    [(); (MAINNET_FEATURE_ACCOUNTS == solana_runtime::bank::MAINNET_FEATURE_ACCOUNTS) as usize];

const BACKEND_ID: &str = "solana-v1.8.11";
const SOLANA_TAG: &str = "v1.8.11";
const SOLANA_COMMIT: &str = "423a4d65461e36fefb371a2f164c20c4e7ed5afa";
const TURBINE_FEATURE: &str = "4VvpgRD6UsHvkXwpuQhtR5NG1G4esMaExeWuSEpsYRUa";
const ENTRY_CHUNK_TARGET_BYTES: u64 = (MAX_FRAME_BYTES / 2) as u64;
const ENTRY_CHUNK_OVERHEAD_BYTES: u64 = 256;

struct Worker {
    hello_complete: bool,
    state: Option<RuntimeState>,
    trace: Option<observation::Trace>,
}

impl Worker {
    fn new() -> Self {
        Self {
            hello_complete: false,
            state: None,
            trace: None,
        }
    }

    fn handle(&mut self, request: Request) -> (Response, bool) {
        let request_id = request.id;
        let fatal_on_error = matches!(
            &request.body,
            RequestBody::ProcessEntry(_) | RequestBody::ProcessEntries(_)
        );
        let result = self.handle_body(request.body);
        match result {
            Ok((body, shutdown)) => (Response { request_id, body }, shutdown),
            Err(error) => (
                Response {
                    request_id,
                    body: ResponseBody::Error(error),
                },
                fatal_on_error,
            ),
        }
    }

    fn handle_body(&mut self, body: RequestBody) -> Result<(ResponseBody, bool), WorkerError> {
        match body {
            RequestBody::Hello { protocol_version } => {
                if protocol_version != PROTOCOL_VERSION {
                    return Err(worker_error(
                        WorkerErrorCode::ProtocolVersionMismatch,
                        format!(
                            "parent protocol version {} does not match worker version {}",
                            protocol_version, PROTOCOL_VERSION
                        ),
                    ));
                }
                self.hello_complete = true;
                Ok((ResponseBody::Handshake(handshake()), false))
            }
            RequestBody::Initialize {
                ledger_path,
                initial_state,
                scratch_root,
            } => {
                self.require_hello()?;
                if self.state.is_some() {
                    return Err(worker_error(
                        WorkerErrorCode::AlreadyInitialized,
                        "worker is already initialized".to_string(),
                    ));
                }
                let (mut state, initialized) =
                    RuntimeState::initialize(&ledger_path, &initial_state, scratch_root.as_deref())
                        .map_err(|message| {
                            worker_error(WorkerErrorCode::InvalidGenesis, message)
                        })?;
                state.trace = self.trace.take();
                self.state = Some(state);
                Ok((ResponseBody::Initialized(initialized), false))
            }
            RequestBody::ProcessEntry(entry) => {
                self.require_hello()?;
                let state = self.state.as_mut().ok_or_else(|| {
                    worker_error(
                        WorkerErrorCode::NotInitialized,
                        "initialize the worker before replay".to_string(),
                    )
                })?;
                let processed = state.process_entry(entry).map_err(classify_runtime_error)?;
                Ok((ResponseBody::EntryProcessed(processed), false))
            }
            RequestBody::ProcessEntries(entries) => {
                let _ = entries;
                Err(worker_error(
                    WorkerErrorCode::Internal,
                    "ProcessEntries must use the streaming response path".to_string(),
                ))
            }
            RequestBody::FreezeCheckpoint { slot } => {
                self.require_hello()?;
                let state = self.state.as_mut().ok_or_else(|| {
                    worker_error(
                        WorkerErrorCode::NotInitialized,
                        "initialize the worker before checkpointing".to_string(),
                    )
                })?;
                let checkpoint = state
                    .freeze_checkpoint(slot)
                    .map_err(|message| worker_error(WorkerErrorCode::Runtime, message))?;
                Ok((ResponseBody::Checkpoint(checkpoint), false))
            }
            RequestBody::ExportSnapshot { .. } => {
                self.require_hello()?;
                Err(worker_error(
                    WorkerErrorCode::UnsupportedOperation,
                    "snapshot export is supported only by the Solana v1.0.7 worker".to_string(),
                ))
            }
            RequestBody::Ping => Ok((ResponseBody::Pong, false)),
            RequestBody::Shutdown => Ok((ResponseBody::ShuttingDown, true)),
        }
    }

    fn require_hello(&self) -> Result<(), WorkerError> {
        if self.hello_complete {
            Ok(())
        } else {
            Err(worker_error(
                WorkerErrorCode::ProtocolVersionMismatch,
                "Hello must be the first stateful request".to_string(),
            ))
        }
    }

    fn process_entry_batch<W: io::Write>(
        &mut self,
        request_id: u64,
        entries: Vec<EntryRequest>,
        output: &mut W,
    ) -> io::Result<bool> {
        if let Err(error) = self.require_hello() {
            write_error(output, request_id, error)?;
            return Ok(false);
        }
        let state = match self.state.as_mut() {
            Some(state) => state,
            None => {
                write_error(
                    output,
                    request_id,
                    worker_error(
                        WorkerErrorCode::NotInitialized,
                        "initialize the worker before replay".to_string(),
                    ),
                )?;
                return Ok(false);
            }
        };
        let result = state.process_entries_with(entries, |processed| {
            write_processed_entry(output, request_id, processed)
        });
        match result {
            Ok(()) => Ok(false),
            Err(ProcessEntriesError::Runtime(message)) => {
                write_error(output, request_id, classify_runtime_error(message))?;
                // A commit-path error may follow earlier bank mutations and
                // response chunks. Never accept another request afterward.
                Ok(true)
            }
            // A framing or pipe error after mutation terminates main without
            // attempting to continue on an unknowable session.
            Err(ProcessEntriesError::Emit(error)) => Err(error),
        }
    }
}

fn handshake() -> Handshake {
    Handshake {
        protocol_version: PROTOCOL_VERSION,
        backend_id: BACKEND_ID.to_string(),
        qualification: BackendQualification::Candidate,
        solana_tag: SOLANA_TAG.to_string(),
        solana_commit: SOLANA_COMMIT.to_string(),
        rust_toolchain: env!("HISTORICAL_RUSTC_VERSION").to_string(),
        target: env!("HISTORICAL_BUILD_TARGET").to_string(),
        required_genesis_hash: MAINNET_GENESIS_HASH.to_string(),
    }
}

fn classify_runtime_error(message: String) -> WorkerError {
    let code = if message.starts_with("entry batch") {
        WorkerErrorCode::InvalidRequest
    } else if message.starts_with("entry slot") {
        WorkerErrorCode::NonMonotonicSlot
    } else if message.starts_with("entry index") {
        WorkerErrorCode::InvalidEntryOrder
    } else if message.contains("leader schedule") || message.contains("epoch vote accounts") {
        WorkerErrorCode::MissingLeaderSchedule
    } else if message.starts_with("failed to decode transaction") {
        WorkerErrorCode::TransactionDecode
    } else {
        WorkerErrorCode::Runtime
    };
    worker_error(code, message)
}

fn worker_error(code: WorkerErrorCode, message: String) -> WorkerError {
    WorkerError { code, message }
}

// Probe the linked Bank separately from the unchanged upstream handshake.
// The probe identifies a build profile. It does not qualify an executable.
fn mainnet_feature_profile() -> bool {
    use solana_runtime::bank::{
        feature_account_id, mainnet_turbine_peers_shuffle_feature as turbine,
    };
    use solana_sdk::{feature_set, genesis_config::ClusterType};

    let mainnet = Some(ClusterType::MainnetBeta);
    let mut features = feature_set::FeatureSet::default();
    turbine::register(ClusterType::MainnetBeta, &mut features);
    let return_data = feature_set::return_data_syscall_enabled::id();
    let ed = feature_set::ed25519_program_enabled::id();
    MAINNET_FEATURE_ACCOUNTS
        && !cfg!(feature = "poh-force-soft")
        && turbine::id().to_string() == TURBINE_FEATURE
        && [turbine::id(), return_data, ed]
            .iter()
            .all(|k| features.inactive.contains(k) && !features.is_active(k))
        && feature_account_id(mainnet, &return_data).to_string()
            == "DwScAzPUjuv65TMbDnFY7AgwmotzWy3xpEJMXM3hZFaB"
        && feature_account_id(mainnet, &ed).to_string()
            == "6ppMXNYLhVd7GcsZ5uV11wQEW7spppiMVfqQv5SXhDpX"
}

fn main() -> io::Result<()> {
    let mut args = std::env::args_os().skip(1);
    let arg = args.next();
    let extra = args.next();
    if let Some(flag) = arg.as_deref() {
        if flag == "--probe-worker-mainnet-features-v1" {
            if extra.is_some() || !mainnet_feature_profile() {
                std::process::exit(1);
            }
            println!("solana-v1.8.11 mainnet-feature-accounts-v1");
            return Ok(());
        }
        // An ordinary worker must never qualify as one of the old observers.
        if MAINNET_FEATURE_ACCOUNTS {
            std::process::exit(1);
        }
    }
    let trace = observation::Trace::inherited();
    let probe = match (arg.as_deref(), extra) {
        (Some(arg), None) if arg == "--probe-worker-trace-v1" => {
            Some(observation_wire::Observation::probe())
        }
        (Some(arg), None) if arg == "--probe-worker-boundary-v1" => {
            Some(observation_wire::Observation::boundary_probe())
        }
        (Some(arg), None) if arg == "--probe-worker-freeze-v1" => {
            Some(observation_wire::Observation::freeze_probe())
        }
        #[cfg(not(feature = "passive-loader-observer"))]
        (Some(arg), None) if arg == "--probe-worker-turbine-v1" => {
            use solana_runtime::bank::mainnet_turbine_peers_shuffle_feature as turbine;
            use solana_sdk::{feature_set::FeatureSet, genesis_config::ClusterType};

            let mut features = FeatureSet::default();
            turbine::register(ClusterType::MainnetBeta, &mut features);
            if turbine::id().to_string() != TURBINE_FEATURE
                || !features.inactive.contains(&turbine::id())
                || features.is_active(&turbine::id())
            {
                std::process::exit(1);
            }
            Some(observation_wire::Observation::freeze_probe())
        }
        #[cfg(feature = "passive-loader-observer")]
        (Some(arg), None)
            if arg == "--probe-worker-loader-v1"
                || arg == "--probe-worker-turbine-loader-v1"
                || arg == "--probe-worker-turbine-return-data-v1"
                || arg == "--probe-worker-turbine-ed25519-v1"
                || arg == "--probe-worker-return-data-v1"
                || arg == "--probe-worker-ed25519-v1"
                || arg == "--probe-worker-ed25519-only-v1" =>
        {
            use solana_runtime::bank::{
                feature_account_id, mainnet_turbine_peers_shuffle_feature as turbine,
            };
            use solana_sdk::{
                feature_set::{ed25519_program_enabled, return_data_syscall_enabled, FeatureSet},
                genesis_config::ClusterType,
            };

            let turbine_loader = arg == "--probe-worker-turbine-loader-v1";
            let turbine_return_data = arg == "--probe-worker-turbine-return-data-v1";
            let turbine_ed25519 = arg == "--probe-worker-turbine-ed25519-v1";
            let keep_turbine = turbine_loader || turbine_return_data || turbine_ed25519;
            let combined = arg == "--probe-worker-ed25519-v1";
            let ed25519_only = arg == "--probe-worker-ed25519-only-v1";
            let ed25519 = combined || ed25519_only || turbine_ed25519;
            let return_data = combined || arg == "--probe-worker-return-data-v1";
            let alias = return_data || turbine_return_data || turbine_ed25519;
            let legacy = return_data_syscall_enabled::id();
            let account = feature_account_id(Some(ClusterType::MainnetBeta), &legacy);
            let ed_key = ed25519_program_enabled::id();
            let ed_account = feature_account_id(Some(ClusterType::MainnetBeta), &ed_key);
            let mut features = FeatureSet::default();
            turbine::register(ClusterType::MainnetBeta, &mut features);
            // Each observer has one identifying probe. Check the actual Bank
            // lookups and the pending turbine feature before answering it.
            if turbine_loader != cfg!(feature = "turbine-loader-observer")
                || turbine_return_data != cfg!(feature = "turbine-return-data-observer")
                || turbine_ed25519 != cfg!(feature = "turbine-ed25519-observer")
                || turbine::id().to_string() != TURBINE_FEATURE
                || feature_account_id(Some(ClusterType::MainnetBeta), &turbine::id())
                    != turbine::id()
                || features.inactive.contains(&turbine::id()) != keep_turbine
                || features.is_active(&turbine::id())
                || return_data != cfg!(feature = "return-data-observer")
                || legacy.to_string() != "BJVXq6NdLC7jCDGjfqJv7M1XHD4Y13VrpDqRF2U7UBcC"
                || (account != legacy) != alias
                || (alias && account.to_string() != "DwScAzPUjuv65TMbDnFY7AgwmotzWy3xpEJMXM3hZFaB")
                || feature_account_id(Some(ClusterType::Development), &legacy) != legacy
                || !features.inactive.contains(&legacy)
                || features.is_active(&legacy)
                || combined != cfg!(feature = "ed25519-observer")
                || ed25519_only != cfg!(feature = "ed25519-only-observer")
                || ed_key.to_string() != "E1TvTNipX8TKNHrhRC8SMuAwQmGY58TZ4drdztP3Gxwc"
                || (ed_account != ed_key) != ed25519
                || (ed25519
                    && ed_account.to_string() != "6ppMXNYLhVd7GcsZ5uV11wQEW7spppiMVfqQv5SXhDpX")
                || feature_account_id(Some(ClusterType::Development), &ed_key) != ed_key
                || !features.inactive.contains(&ed_key)
                || features.is_active(&ed_key)
            {
                std::process::exit(1);
            }
            Some(observation_wire::Observation::loader_probe())
        }
        (Some(arg), None) if arg == "--probe-worker-elf-v1" => {
            Some(observation_wire::Observation::elf_probe())
        }
        _ => None,
    };
    if let Some(frame) = probe {
        if !trace.as_ref().map_or(false, |t| t.send(&frame)) {
            std::process::exit(1);
        }
        return Ok(());
    }
    let stdin = io::stdin();
    let stdout = io::stdout();
    let mut input = stdin.lock();
    let mut output = stdout.lock();
    let mut worker = Worker::new();
    worker.trace = trace;
    while let Some(request) = read_frame::<Request, _>(&mut input)? {
        let request_id = request.id;
        let shutdown = match request.body {
            RequestBody::ProcessEntries(entries) => {
                worker.process_entry_batch(request_id, entries, &mut output)?
            }
            body => {
                let (response, shutdown) = worker.handle(Request {
                    id: request_id,
                    body,
                });
                write_worker_response(&mut output, response)?;
                shutdown
            }
        };
        if shutdown {
            break;
        }
    }
    Ok(())
}

fn write_worker_response<W: io::Write>(output: &mut W, response: Response) -> io::Result<()> {
    let request_id = response.request_id;
    match response.body {
        ResponseBody::EntryProcessed(entry) => write_processed_entry(output, request_id, entry),
        body => write_frame(output, &Response { request_id, body }),
    }
}

fn write_error<W: io::Write>(
    output: &mut W,
    request_id: u64,
    error: WorkerError,
) -> io::Result<()> {
    write_frame(
        output,
        &Response {
            request_id,
            body: ResponseBody::Error(error),
        },
    )
}

fn write_processed_entry<W: io::Write>(
    output: &mut W,
    request_id: u64,
    entry: EntryProcessed,
) -> io::Result<()> {
    let EntryProcessed {
        slot,
        entry_index,
        outcomes,
        writes,
        tick_height,
        slot_complete,
        next_write_version,
    } = entry;
    let mut sequence = 0u32;
    write_outcome_chunks(
        output,
        request_id,
        slot,
        entry_index,
        &mut sequence,
        outcomes,
    )?;
    write_account_chunks(output, request_id, slot, entry_index, &mut sequence, writes)?;
    write_entry_chunk(
        output,
        request_id,
        EntryProcessedChunk {
            slot,
            entry_index,
            sequence,
            body: EntryProcessedChunkBody::End {
                tick_height,
                slot_complete,
                next_write_version,
            },
        },
    )
}

fn write_outcome_chunks<W: io::Write>(
    output: &mut W,
    request_id: u64,
    slot: u64,
    entry_index: u64,
    sequence: &mut u32,
    outcomes: Vec<TransactionOutcome>,
) -> io::Result<()> {
    let mut chunk = Vec::new();
    let mut bytes = ENTRY_CHUNK_OVERHEAD_BYTES;
    for outcome in outcomes {
        let item_bytes = serialized_size(&outcome)?;
        if !chunk.is_empty() && bytes.saturating_add(item_bytes) > ENTRY_CHUNK_TARGET_BYTES {
            flush_outcomes(output, request_id, slot, entry_index, sequence, &mut chunk)?;
            bytes = ENTRY_CHUNK_OVERHEAD_BYTES;
        }
        bytes = bytes.saturating_add(item_bytes);
        chunk.push(outcome);
    }
    if !chunk.is_empty() {
        flush_outcomes(output, request_id, slot, entry_index, sequence, &mut chunk)?;
    }
    Ok(())
}

fn flush_outcomes<W: io::Write>(
    output: &mut W,
    request_id: u64,
    slot: u64,
    entry_index: u64,
    sequence: &mut u32,
    chunk: &mut Vec<TransactionOutcome>,
) -> io::Result<()> {
    write_entry_chunk(
        output,
        request_id,
        EntryProcessedChunk {
            slot,
            entry_index,
            sequence: *sequence,
            body: EntryProcessedChunkBody::Outcomes(mem::replace(chunk, Vec::new())),
        },
    )?;
    *sequence = sequence
        .checked_add(1)
        .ok_or_else(|| io::Error::new(io::ErrorKind::InvalidData, "entry chunk overflow"))?;
    Ok(())
}

fn write_account_chunks<W: io::Write>(
    output: &mut W,
    request_id: u64,
    slot: u64,
    entry_index: u64,
    sequence: &mut u32,
    writes: Vec<AccountWrite>,
) -> io::Result<()> {
    let mut chunk = Vec::new();
    let mut bytes = ENTRY_CHUNK_OVERHEAD_BYTES;
    for write in writes {
        if write.data.len() as u64 > MAX_PERMITTED_DATA_LENGTH {
            return Err(io::Error::new(
                io::ErrorKind::InvalidData,
                "historical account write exceeds v1.8.11's maximum account-data length",
            ));
        }
        let item_bytes = serialized_size(&write)?;
        if item_bytes.saturating_add(ENTRY_CHUNK_OVERHEAD_BYTES) > ENTRY_CHUNK_TARGET_BYTES {
            return Err(io::Error::new(
                io::ErrorKind::InvalidData,
                "one historical account write exceeds the entry chunk limit",
            ));
        }
        if !chunk.is_empty() && bytes.saturating_add(item_bytes) > ENTRY_CHUNK_TARGET_BYTES {
            flush_writes(output, request_id, slot, entry_index, sequence, &mut chunk)?;
            bytes = ENTRY_CHUNK_OVERHEAD_BYTES;
        }
        bytes = bytes.saturating_add(item_bytes);
        chunk.push(write);
    }
    if !chunk.is_empty() {
        flush_writes(output, request_id, slot, entry_index, sequence, &mut chunk)?;
    }
    Ok(())
}

fn flush_writes<W: io::Write>(
    output: &mut W,
    request_id: u64,
    slot: u64,
    entry_index: u64,
    sequence: &mut u32,
    chunk: &mut Vec<AccountWrite>,
) -> io::Result<()> {
    write_entry_chunk(
        output,
        request_id,
        EntryProcessedChunk {
            slot,
            entry_index,
            sequence: *sequence,
            body: EntryProcessedChunkBody::Writes(mem::replace(chunk, Vec::new())),
        },
    )?;
    *sequence = sequence
        .checked_add(1)
        .ok_or_else(|| io::Error::new(io::ErrorKind::InvalidData, "entry chunk overflow"))?;
    Ok(())
}

fn write_entry_chunk<W: io::Write>(
    output: &mut W,
    request_id: u64,
    chunk: EntryProcessedChunk,
) -> io::Result<()> {
    write_frame(
        output,
        &Response {
            request_id,
            body: ResponseBody::EntryProcessedChunk(chunk),
        },
    )
}

fn serialized_size<T: serde::Serialize>(value: &T) -> io::Result<u64> {
    bincode::serialized_size(value)
        .map_err(|error| io::Error::new(io::ErrorKind::InvalidData, error))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::convert::TryInto;

    #[test]
    fn only_the_ordinary_worker_identifies_the_mainnet_profile() {
        assert_eq!(
            mainnet_feature_profile(),
            !cfg!(any(
                feature = "passive-loader-observer",
                feature = "turbine-only-observer",
                feature = "epoch271-boundary-trace",
                feature = "poh-force-soft"
            ))
        );
    }

    #[cfg(not(any(
        feature = "passive-loader-observer",
        feature = "turbine-only-observer",
        feature = "epoch271-boundary-trace"
    )))]
    #[test]
    fn mainnet_features_use_the_account_and_first_produced_slot() {
        use solana_runtime::bank::Bank;
        use solana_sdk::{
            account::WritableAccount,
            epoch_schedule::EpochSchedule,
            feature::{self, Feature},
            feature_set::{ed25519_program_enabled, return_data_syscall_enabled},
            genesis_config::{create_genesis_config, ClusterType},
            pubkey::Pubkey,
            system_program,
        };
        use std::sync::Arc;

        let mappings = [
            (
                return_data_syscall_enabled::id(),
                "DwScAzPUjuv65TMbDnFY7AgwmotzWy3xpEJMXM3hZFaB"
                    .parse::<Pubkey>()
                    .unwrap(),
            ),
            (
                ed25519_program_enabled::id(),
                "6ppMXNYLhVd7GcsZ5uV11wQEW7spppiMVfqQv5SXhDpX"
                    .parse::<Pubkey>()
                    .unwrap(),
            ),
        ];
        // The first eight slots of mainnet epoch 273 were skipped. Vary the
        // child slot too, so a hard-coded activation cannot pass this test.
        let schedule = EpochSchedule::custom(432_000, 432_000, false);
        let first = schedule.get_first_slot_in_epoch(273) + 8;
        assert_eq!(first, 117_936_008);
        let active = feature::create_account(
            &Feature {
                activated_at: Some(0),
            },
            1_000_000,
        );
        let mut invalid = active.clone();
        invalid.set_owner(system_program::id());
        let pending = feature::create_account(&Feature::default(), 1_000_000);
        let future = feature::create_account(
            &Feature {
                activated_at: Some(first + 1),
            },
            1_000_000,
        );
        for (record, slot, restored, expected) in &[
            (None, first, None, None),
            (Some(invalid), first, None, None),
            (Some(future), first, None, None),
            (Some(active.clone()), first, Some(0), Some(0)),
            (Some(pending.clone()), first, None, Some(first)),
            (Some(pending), first + 1, None, Some(first + 1)),
        ] {
            let (mut genesis, _) = create_genesis_config(1_000_000_000);
            genesis.cluster_type = ClusterType::MainnetBeta;
            genesis.epoch_schedule = schedule;
            for &(sdk, canonical) in &mappings {
                // Deliberate decoys. Missing or invalid mainnet accounts must
                // never activate via these legacy addresses.
                genesis.add_account(sdk, active.clone());
                if let Some(account) = record {
                    genesis.add_account(canonical, account.clone());
                }
            }
            let parent = Arc::new(Bank::new(&genesis));
            let child = Bank::new_from_parent(&parent, &Pubkey::default(), *slot);
            let (_, writes) = child
                .accounts()
                .accounts_db
                .ordered_account_writes_since(*slot, 0);
            for &(sdk, canonical) in &mappings {
                assert_eq!(parent.feature_set.activated_slot(&sdk), *restored);
                assert_eq!(child.feature_set.activated_slot(&sdk), *expected);
                assert!(!child.feature_set.is_active(&canonical));
                assert!(!writes.iter().any(|w| w.pubkey == sdk));
                assert_eq!(
                    writes.iter().filter(|w| w.pubkey == canonical).count(),
                    if expected != restored { 1 } else { 0 }
                );
                if expected != restored {
                    let stored = child.get_account(&canonical).unwrap();
                    assert_eq!(
                        feature::from_account(&stored).unwrap().activated_at,
                        *expected
                    );
                } else {
                    assert_eq!(&child.get_account(&canonical), record);
                }
            }
        }
    }

    #[test]
    fn return_data_alias_is_mainnet_only_and_profile_specific() {
        use solana_runtime::bank::feature_account_id;
        use solana_sdk::{feature_set, genesis_config::ClusterType, pubkey::Pubkey};

        let legacy = feature_set::return_data_syscall_enabled::id();
        let canonical = "DwScAzPUjuv65TMbDnFY7AgwmotzWy3xpEJMXM3hZFaB"
            .parse::<Pubkey>()
            .unwrap();
        assert_ne!(legacy, canonical);
        let mainnet = Some(ClusterType::MainnetBeta);
        let expected = if MAINNET_FEATURE_ACCOUNTS
            || cfg!(any(
                feature = "return-data-observer",
                feature = "turbine-return-data-observer",
                feature = "turbine-ed25519-observer"
            )) {
            canonical
        } else {
            legacy
        };
        assert_eq!(feature_account_id(mainnet, &legacy), expected);
        assert_eq!(feature_account_id(mainnet, &canonical), canonical);
        for &cluster in &[
            None,
            Some(ClusterType::Devnet),
            Some(ClusterType::Testnet),
            Some(ClusterType::Development),
        ] {
            assert_eq!(feature_account_id(cluster, &legacy), legacy);
        }
        let other = feature_set::add_compute_budget_program::id();
        assert_eq!(feature_account_id(mainnet, &other), other);
        assert_eq!(
            feature_account_id(mainnet, &feature_set::sol_log_data_syscall_enabled::id())
                .to_string(),
            "6uaHcKPGUy4J7emLBgUTeufhJdiwhngW6a1R9B7c2ob9"
        );
    }

    #[test]
    fn ed25519_alias_is_mainnet_only_and_profile_specific() {
        use solana_runtime::bank::feature_account_id;
        use solana_sdk::{feature_set, genesis_config::ClusterType, pubkey::Pubkey};

        let legacy = feature_set::ed25519_program_enabled::id();
        assert_eq!(
            legacy.to_string(),
            "E1TvTNipX8TKNHrhRC8SMuAwQmGY58TZ4drdztP3Gxwc"
        );
        let canonical = "6ppMXNYLhVd7GcsZ5uV11wQEW7spppiMVfqQv5SXhDpX"
            .parse::<Pubkey>()
            .unwrap();
        let mainnet = Some(ClusterType::MainnetBeta);
        let expected = if MAINNET_FEATURE_ACCOUNTS
            || cfg!(any(
                feature = "ed25519-observer",
                feature = "ed25519-only-observer",
                feature = "turbine-ed25519-observer"
            )) {
            canonical
        } else {
            legacy
        };
        assert_eq!(feature_account_id(mainnet, &legacy), expected);
        assert_eq!(feature_account_id(mainnet, &canonical), canonical);
        for &cluster in &[
            None,
            Some(ClusterType::Devnet),
            Some(ClusterType::Testnet),
            Some(ClusterType::Development),
        ] {
            assert_eq!(feature_account_id(cluster, &legacy), legacy);
        }
    }

    // One self-contained signature using the SDK's 14-byte offset record.
    pub(super) fn signed_ed25519_instruction(
        payer: &solana_sdk::signature::Keypair,
    ) -> solana_sdk::instruction::Instruction {
        use solana_sdk::signature::Signer;

        let message = b"ed25519 dispatch";
        let mut data = vec![1, 0];
        for &field in &[
            48,
            u16::MAX,
            16,
            u16::MAX,
            112,
            message.len() as u16,
            u16::MAX,
        ] {
            data.extend_from_slice(&field.to_le_bytes());
        }
        data.extend_from_slice(payer.pubkey().as_ref());
        data.extend_from_slice(payer.sign_message(message).as_ref());
        data.extend_from_slice(message);
        solana_sdk::instruction::Instruction {
            program_id: solana_sdk::ed25519_program::id(),
            accounts: vec![],
            data,
        }
    }

    #[test]
    fn ed25519_restored_feature_controls_builtin_dispatch() {
        use solana_runtime::bank::Bank;
        use solana_sdk::{
            ed25519_program,
            feature::{self, Feature},
            feature_set::{ed25519_program_enabled, remove_native_loader},
            genesis_config::{create_genesis_config, ClusterType},
            instruction::InstructionError,
            native_loader,
            signature::Signer,
            transaction::{Transaction, TransactionError},
        };

        // As in a restored Bank, the executable account already exists. Only
        // the feature account can cause the native processor to be registered.
        let (mut genesis, payer) = create_genesis_config(1_000_000_000);
        genesis.cluster_type = ClusterType::MainnetBeta;
        let program = ed25519_program::id();
        let executable = native_loader::create_loadable_account_for_test("ed25519_program");
        genesis.add_account(program, executable.clone());
        let active = feature::create_account(
            &Feature {
                activated_at: Some(0),
            },
            1_000_000,
        );
        genesis.add_account(remove_native_loader::id(), active.clone());
        let canonical = "6ppMXNYLhVd7GcsZ5uV11wQEW7spppiMVfqQv5SXhDpX"
            .parse()
            .unwrap();
        genesis.add_account(canonical, active.clone());
        let bank = Bank::new(&genesis);
        let enabled = MAINNET_FEATURE_ACCOUNTS
            || cfg!(any(
                feature = "ed25519-observer",
                feature = "ed25519-only-observer",
                feature = "turbine-ed25519-observer"
            ));
        let legacy = ed25519_program_enabled::id();
        assert!(bank.feature_set.is_active(&remove_native_loader::id()));
        assert_eq!(bank.feature_set.is_active(&legacy), enabled);
        assert!(!bank.feature_set.is_active(&canonical));
        assert_eq!(bank.get_account(&canonical), Some(active));
        assert_eq!(bank.get_account(&program), Some(executable));
        assert!(bank.get_account(&legacy).is_none());

        let mut tx = Transaction::new_signed_with_payer(
            &[signed_ed25519_instruction(&payer)],
            Some(&payer.pubkey()),
            &[&payer],
            bank.last_blockhash(),
        );
        assert_eq!(tx.verify_precompiles(&bank.feature_set), Ok(()));
        let outcome = bank.process_transaction(&tx);
        if enabled {
            assert_eq!(outcome, Ok(()));
            *tx.message.instructions[0].data.last_mut().unwrap() ^= 1;
            assert!(tx.verify_precompiles(&bank.feature_set).is_err());
        } else {
            assert_eq!(
                outcome,
                Err(TransactionError::InstructionError(
                    0,
                    InstructionError::UnsupportedProgramId
                ))
            );
        }
    }

    #[cfg(any(
        feature = "ed25519-only-observer",
        feature = "turbine-ed25519-observer"
    ))]
    #[test]
    fn ed25519_only_requires_the_mainnet_account_and_its_activation_slot() {
        use solana_runtime::bank::{mainnet_turbine_peers_shuffle_feature, Bank};
        use solana_sdk::{
            account::WritableAccount,
            feature::{self, Feature},
            feature_set::{ed25519_program_enabled, return_data_syscall_enabled},
            genesis_config::{create_genesis_config, ClusterType},
            pubkey::Pubkey,
            system_program,
        };
        use std::sync::Arc;

        let ed = ed25519_program_enabled::id();
        let canonical = "6ppMXNYLhVd7GcsZ5uV11wQEW7spppiMVfqQv5SXhDpX"
            .parse::<Pubkey>()
            .unwrap();
        let return_data = "DwScAzPUjuv65TMbDnFY7AgwmotzWy3xpEJMXM3hZFaB"
            .parse::<Pubkey>()
            .unwrap();
        let turbine = mainnet_turbine_peers_shuffle_feature::id();
        let active = feature::create_account(
            &Feature {
                activated_at: Some(0),
            },
            1_000_000,
        );
        let mut wrong_owner = active.clone();
        wrong_owner.set_owner(system_program::id());
        let pending = feature::create_account(&Feature::default(), 1_000_000);
        let future = feature::create_account(
            &Feature {
                activated_at: Some(u64::MAX),
            },
            1_000_000,
        );
        for (account, activates) in &[(wrong_owner, false), (future, false), (pending, true)] {
            let (mut genesis, _) = create_genesis_config(1_000_000);
            genesis.cluster_type = ClusterType::MainnetBeta;
            // A valid account at the SDK address must never serve as a fallback.
            genesis.add_account(ed, active.clone());
            genesis.add_account(return_data, active.clone());
            genesis.add_account(turbine, active.clone());
            genesis.add_account(canonical, account.clone());
            let parent = Arc::new(Bank::new(&genesis));
            assert_eq!(parent.feature_set.activated_slot(&ed), None);
            let slot = genesis.epoch_schedule.get_first_slot_in_epoch(1) + 1;
            let child = Bank::new_from_parent(&parent, &Pubkey::default(), slot);
            let expected = if *activates { Some(slot) } else { None };
            assert_eq!(child.feature_set.activated_slot(&ed), expected);
            assert!(!child.feature_set.is_active(&canonical));
            let retained = if cfg!(feature = "turbine-ed25519-observer") {
                Some(0)
            } else {
                None
            };
            for id in &[return_data_syscall_enabled::id(), turbine] {
                assert_eq!(parent.feature_set.activated_slot(id), retained);
                assert_eq!(child.feature_set.activated_slot(id), retained);
            }
            let (_, writes) = child
                .accounts()
                .accounts_db
                .ordered_account_writes_since(slot, 0);
            assert_eq!(
                writes.iter().filter(|w| w.pubkey == canonical).count(),
                if *activates { 1 } else { 0 }
            );
            assert!(!writes.iter().any(|w| w.pubkey == ed));
            if *activates {
                let stored = child.get_account(&canonical).unwrap();
                assert_eq!(
                    feature::from_account(&stored).unwrap().activated_at,
                    expected
                );
            }
        }
    }

    #[test]
    fn return_data_activation_uses_the_feature_account_and_actual_child_slot() {
        use solana_runtime::bank::Bank;
        use solana_sdk::{
            feature::{self, Feature},
            feature_set::return_data_syscall_enabled,
            genesis_config::{create_genesis_config, ClusterType},
            pubkey::Pubkey,
        };
        use std::sync::Arc;

        let (mut genesis, _) = create_genesis_config(1_000_000);
        genesis.cluster_type = ClusterType::MainnetBeta;
        let legacy = return_data_syscall_enabled::id();
        let canonical = "DwScAzPUjuv65TMbDnFY7AgwmotzWy3xpEJMXM3hZFaB"
            .parse::<Pubkey>()
            .unwrap();
        let pending = feature::create_account(&Feature::default(), 1_000_000);
        genesis.add_account(canonical, pending.clone());
        let parent = Arc::new(Bank::new(&genesis));
        assert_eq!(parent.feature_set.activated_slot(&legacy), None);
        assert_eq!(parent.get_account(&canonical), Some(pending.clone()));

        let slot = genesis.epoch_schedule.get_first_slot_in_epoch(1) + 1;
        let child = Bank::new_from_parent(&parent, &Pubkey::default(), slot);
        let enabled = MAINNET_FEATURE_ACCOUNTS
            || cfg!(any(
                feature = "return-data-observer",
                feature = "turbine-return-data-observer",
                feature = "turbine-ed25519-observer"
            ));
        let activation = if enabled { Some(slot) } else { None };
        assert_eq!(child.feature_set.activated_slot(&legacy), activation);
        assert!(!child.feature_set.is_active(&canonical));
        assert!(child.get_account(&legacy).is_none());
        let account = child.get_account(&canonical).unwrap();
        assert_eq!(
            feature::from_account(&account).unwrap().activated_at,
            activation
        );
        let (_, writes) = child
            .accounts()
            .accounts_db
            .ordered_account_writes_since(slot, 0);
        assert_eq!(
            writes.iter().filter(|w| w.pubkey == canonical).count(),
            if enabled { 1 } else { 0 }
        );
        assert!(!writes.iter().any(|w| w.pubkey == legacy));
    }

    #[cfg(feature = "turbine-return-data-observer")]
    #[test]
    fn turbine_return_data_preserves_turbine_and_ignores_the_ed25519_alias() {
        use solana_runtime::bank::{mainnet_turbine_peers_shuffle_feature, Bank};
        use solana_sdk::{
            feature::{self, Feature},
            feature_set::{ed25519_program_enabled, return_data_syscall_enabled},
            genesis_config::{create_genesis_config, ClusterType},
            pubkey::Pubkey,
        };
        use std::sync::Arc;

        let (mut genesis, _) = create_genesis_config(1_000_000);
        genesis.cluster_type = ClusterType::MainnetBeta;
        let turbine = mainnet_turbine_peers_shuffle_feature::id();
        let legacy = return_data_syscall_enabled::id();
        let canonical = "DwScAzPUjuv65TMbDnFY7AgwmotzWy3xpEJMXM3hZFaB"
            .parse::<Pubkey>()
            .unwrap();
        let ed_alias = "6ppMXNYLhVd7GcsZ5uV11wQEW7spppiMVfqQv5SXhDpX"
            .parse::<Pubkey>()
            .unwrap();
        let active = feature::create_account(
            &Feature {
                activated_at: Some(0),
            },
            1_000_000,
        );
        genesis.add_account(turbine, active.clone());
        genesis.add_account(ed_alias, active);
        genesis.add_account(
            canonical,
            feature::create_account(&Feature::default(), 1_000_000),
        );
        let parent = Arc::new(Bank::new(&genesis));
        assert_eq!(parent.feature_set.activated_slot(&turbine), Some(0));
        assert!(!parent.feature_set.is_active(&legacy));
        assert!(!parent.feature_set.is_active(&ed25519_program_enabled::id()));

        let slot = genesis.epoch_schedule.get_first_slot_in_epoch(1) + 1;
        let child = Bank::new_from_parent(&parent, &Pubkey::default(), slot);
        assert_eq!(child.feature_set.activated_slot(&turbine), Some(0));
        assert_eq!(child.feature_set.activated_slot(&legacy), Some(slot));
        assert!(!child.feature_set.is_active(&canonical));
        assert!(!child.feature_set.is_active(&ed25519_program_enabled::id()));
        assert!(child.get_account(&legacy).is_none());
        let account = child.get_account(&canonical).unwrap();
        assert_eq!(
            feature::from_account(&account).unwrap().activated_at,
            Some(slot)
        );
    }

    #[test]
    fn turbine_activation_is_isolated_from_passive_loader_diagnostics() {
        use solana_runtime::bank::{mainnet_turbine_peers_shuffle_feature, Bank};
        use solana_sdk::{
            feature::{self, Feature},
            genesis_config::{create_genesis_config, ClusterType},
            pubkey::Pubkey,
        };
        use std::sync::Arc;

        let (mut genesis, _) = create_genesis_config(1_000_000);
        genesis.cluster_type = ClusterType::MainnetBeta;
        let id = mainnet_turbine_peers_shuffle_feature::id();
        let pending = feature::create_account(&Feature::default(), 1_000_000);
        genesis.add_account(id, pending.clone());
        let parent = Arc::new(Bank::new(&genesis));
        let enabled = cfg!(any(
            not(feature = "passive-loader-observer"),
            feature = "turbine-loader-observer",
            feature = "turbine-return-data-observer",
            feature = "turbine-ed25519-observer"
        ));
        assert_eq!(parent.feature_set.inactive.contains(&id), enabled);
        assert_eq!(parent.get_account(&id).unwrap(), pending);

        // Skip the first possible slot. The activation slot comes from the actual child.
        let slot = genesis.epoch_schedule.get_first_slot_in_epoch(1) + 1;
        let child = Arc::new(Bank::new_from_parent(&parent, &Pubkey::default(), slot));
        if !enabled {
            assert_eq!(child.feature_set.activated_slot(&id), None);
            assert_eq!(child.get_account(&id).unwrap(), pending);
            let (_, writes) = child
                .accounts()
                .accounts_db
                .ordered_account_writes_since(slot, 0);
            assert!(!writes.iter().any(|write| write.pubkey == id));
            return;
        }
        assert_eq!(child.feature_set.activated_slot(&id), Some(slot));
        assert!(!child.feature_set.inactive.contains(&id));
        let (account, modified) = child.get_account_modified_slot(&id).unwrap();
        assert_eq!(modified, slot);
        assert_eq!(
            feature::from_account(&account).unwrap().activated_at,
            Some(slot)
        );
        let (_, writes) = child
            .accounts()
            .accounts_db
            .ordered_account_writes_since(slot, 0);
        assert_eq!(writes.iter().filter(|write| write.pubkey == id).count(), 1);

        // Freezing the child can advance rent_epoch independently of feature
        // activation. Compare the next Bank with the actual frozen account.
        child.freeze();
        let (frozen, modified) = child.get_account_modified_slot(&id).unwrap();
        assert_eq!(modified, slot);
        assert_eq!(
            feature::from_account(&frozen).unwrap().activated_at,
            Some(slot)
        );
        let next_slot = genesis.epoch_schedule.get_first_slot_in_epoch(2);
        let next = Bank::new_from_parent(&child, &Pubkey::default(), next_slot);
        assert_eq!(next.feature_set.activated_slot(&id), Some(slot));
        assert_eq!(next.get_account_modified_slot(&id), Some((frozen, slot)));
    }

    fn processed_entry(entry_index: u64) -> jetstreamer_historical_protocol::EntryProcessed {
        jetstreamer_historical_protocol::EntryProcessed {
            slot: 3,
            entry_index,
            outcomes: Vec::new(),
            writes: Vec::new(),
            tick_height: entry_index + 1,
            slot_complete: false,
            next_write_version: 0,
        }
    }

    fn account_write(write_version: u64, data_len: usize) -> AccountWrite {
        AccountWrite {
            slot: 3,
            write_version,
            transaction_signature: None,
            pubkey: vec![write_version as u8; 32],
            lamports: 1,
            owner: vec![2; 32],
            executable: false,
            rent_epoch: 0,
            data: vec![write_version as u8; data_len],
            stored_hash: vec![3; 32],
        }
    }

    #[test]
    fn large_entry_writes_are_losslessly_split_below_the_frame_cap() {
        let mut entry = processed_entry(0);
        entry.writes = (0..7)
            .map(|version| account_write(version, MAX_PERMITTED_DATA_LENGTH as usize))
            .collect();
        entry.next_write_version = 7;
        let mut bytes = Vec::new();
        write_processed_entry(&mut bytes, 9, entry).unwrap();

        let mut input = bytes.as_slice();
        let mut versions = Vec::new();
        let mut sequences = Vec::new();
        let mut saw_end = false;
        while let Some(response) = read_frame::<Response, _>(&mut input).unwrap() {
            assert_eq!(response.request_id, 9);
            match response.body {
                ResponseBody::EntryProcessedChunk(chunk) => {
                    sequences.push(chunk.sequence);
                    match chunk.body {
                        EntryProcessedChunkBody::Writes(writes) => {
                            assert!(!saw_end);
                            for write in writes {
                                assert_eq!(write.data.len(), MAX_PERMITTED_DATA_LENGTH as usize);
                                versions.push(write.write_version);
                            }
                        }
                        EntryProcessedChunkBody::End {
                            next_write_version, ..
                        } => {
                            assert!(!saw_end);
                            assert_eq!(next_write_version, 7);
                            saw_end = true;
                        }
                        other => panic!("unexpected entry chunk: {:?}", other),
                    }
                }
                other => panic!("unexpected streamed response: {:?}", other),
            }
        }
        assert_eq!(versions, (0..7).collect::<Vec<_>>());
        assert_eq!(sequences, (0..sequences.len() as u32).collect::<Vec<_>>());
        assert!(saw_end);

        let mut framed = bytes.as_slice();
        while !framed.is_empty() {
            let length = u32::from_le_bytes(framed[..4].try_into().unwrap()) as usize;
            assert!(length <= MAX_FRAME_BYTES);
            framed = &framed[4 + length..];
        }
    }

    #[test]
    fn account_write_above_protocol_limit_is_rejected_before_output() {
        let mut entry = processed_entry(0);
        entry.writes = vec![account_write(0, MAX_PERMITTED_DATA_LENGTH as usize + 1)];
        entry.next_write_version = 1;
        let mut bytes = Vec::new();
        let error = write_processed_entry(&mut bytes, 9, entry).unwrap_err();
        assert_eq!(error.kind(), io::ErrorKind::InvalidData);
        assert!(error.to_string().contains("maximum account-data length"));
        assert!(bytes.is_empty());
    }

    #[test]
    fn handshake_is_explicitly_unqualified_candidate() {
        let handshake = handshake();
        assert_eq!(handshake.protocol_version, PROTOCOL_VERSION);
        assert_eq!(handshake.backend_id, "solana-v1.8.11");
        assert_eq!(
            handshake.solana_commit,
            "423a4d65461e36fefb371a2f164c20c4e7ed5afa"
        );
        assert_eq!(
            handshake.rust_toolchain,
            "rustc 1.52.1 (9bc8c42bb 2021-05-09)"
        );
        assert_eq!(handshake.target, "x86_64-unknown-linux-gnu");
        assert_eq!(handshake.qualification, BackendQualification::Candidate);
    }

    #[test]
    fn stateful_requests_require_matching_hello() {
        let mut worker = Worker::new();
        let (response, _) = worker.handle(Request {
            id: 9,
            body: RequestBody::FreezeCheckpoint { slot: 0 },
        });
        match response.body {
            ResponseBody::Error(error) => {
                assert_eq!(error.code, WorkerErrorCode::ProtocolVersionMismatch)
            }
            other => panic!("unexpected response: {:?}", other),
        }
    }

    #[test]
    fn snapshot_export_fails_closed_as_unsupported() {
        let mut worker = Worker::new();
        worker.handle(Request {
            id: 1,
            body: RequestBody::Hello {
                protocol_version: PROTOCOL_VERSION,
            },
        });
        let (response, shutdown) = worker.handle(Request {
            id: 2,
            body: RequestBody::ExportSnapshot {
                slot: 619_848,
                output_directory: "/tmp".to_string(),
                expected_accounts_hash: vec![0; 32],
            },
        });
        assert!(!shutdown);
        match response.body {
            ResponseBody::Error(error) => {
                assert_eq!(error.code, WorkerErrorCode::UnsupportedOperation)
            }
            other => panic!("unexpected response: {:?}", other),
        }
    }
}
