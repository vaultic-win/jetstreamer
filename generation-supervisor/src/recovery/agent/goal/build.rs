//! Read-only historical source for a reviewed image pair. Neither the
//! incident nor the model chooses a Git revision, filename or excerpt.
use super::*;
mod store8;
mod symbol;

// The node seal binds its image and parent-source.txt. The worker seal
// binds its image, qualification.json (exact_source) and source.SHA256SUMS.
// These identify deployment records, not a reproduction or a retry basis.
pub(super) const NODE_IMAGE: &str =
    "71c4ab059f8b08a9ba0321f5f038db1acd4483c2c2da799bc9bcce89bc8e9471";
// Only this exact probe-qualified deployment can select the alternate Git
// sources. Never treat the base image's seal as a seal on the trace build.
pub(super) const TRACE_NODE: &str = "412678229c6b5eb3da5e1ba0f51d878409157bd0";
pub(super) const TRACE_IMAGE: &str =
    "e9085dd00a253663ca141c74428bfeace6e9f72c016060f5772bd18221cef1a4";
pub(super) const WORKER_IMAGE: &str =
    "a09800fd088aaa3086387a2f0d1aba4b311ba1c92b1d0d1d84e2154e9a727e25";
const NODE_SEAL: &str = "3c5af751221b95ea0b535e090c373ddcb73a06f2e1d7783a8c7abade64c7df1c";
const WORKER_SEAL: &str = "388680eef161e5808d425011a0758c36ffdc2dc9ce3a57218ef74d1fab77ba03";
pub(super) const NODE: &str = "88cfc82b7a2e9b9848d777ea616be3102278943f";
pub(super) const WORKER: &str = "1dc5025454610bb141626a4e31b85e5ec7317445";
const BPF_LOADER: &str =
    "historical-runtime/v1_8_11/vendor/solana-bpf-loader-program-1.8.11/src/lib.rs";

// Long functions must be complete, in source order, with each part
// independently bounded and screened. Never splice around a missing arm.
fn entry_stream(src: &str) -> Option<Vec<String>> {
    contiguous_parts(
        src,
        &[
            "fn process_entry_stream<F>(",
            "ResponseBody::EntryProcessedChunk(chunk) => {",
            "protocol::EntryProcessedChunkBody::Writes(writes) => {",
            "protocol::EntryProcessedChunkBody::End {",
            "pub fn freeze_checkpoint(",
        ],
    )
}

fn contiguous_parts(src: &str, markers: &[&str]) -> Option<Vec<String>> {
    let tail = &src[src.find(*markers.first()?)?..];
    let last = *markers.last()?;
    let end = tail.find(last)? + last.len();
    let mut rest = &tail[..end];
    markers
        .windows(2)
        .map(|pair| {
            let part = reference(rest, pair[0], pair[1])?;
            rest = &rest[part.len()..];
            Some(part)
        })
        .collect()
}

fn protocol_at(
    node: &str,
    worker: &str,
    load: &mut impl FnMut(&str, &str) -> Result<String>,
) -> Option<String> {
    const PROTOCOL: &str = "historical-runtime/protocol-schema/src/lib.rs";
    let source = load(node, PROTOCOL).ok()?;
    (load(worker, PROTOCOL).ok()? == source).then_some(source)
}

fn shared_protocol(load: &mut impl FnMut(&str, &str) -> Result<String>) -> Option<String> {
    protocol_at(NODE, WORKER, load)
}

fn dispatch_parts(replay: &str) -> Option<Vec<String>> {
    contiguous_parts(
        replay,
        &[
            "fn process_ready_batch(",
            "HistoricalEntryStreamItem::End {",
            "pub(crate) fn verify_latest_bank(",
        ],
    )
}

// Compare the transaction subtotal, complete wire size and checkpoint split
// from the same node. Require the two images to agree on the wire format.
fn batches(load: &mut impl FnMut(&str, &str) -> Result<String>) -> Option<Value> {
    let replay = load(NODE, "jetstreamer-node/src/historical_replay.rs").ok()?;
    let node = load(NODE, "jetstreamer-node/src/historical.rs").ok()?;
    let protocol = shared_protocol(load)?;
    Some(json!({
        "limits":reference(&replay, "const HISTORICAL_BATCH_MAX_SLOTS:", "\n#[cfg(test)]")?,
        "encode":reference(&replay, "fn process_ready_entries_batched(", "\n    fn process_ready_batch(")?,
        "partition":reference(&replay, "fn partition_entry_batches(", "\nfn checkpoint_refresh_required(")?,
        "checkpoint":reference(&replay, "fn take_checkpoint_slot(", "\n    fn verify_checkpoint(")?,
        "dispatch_parts":dispatch_parts(&replay)?,
        "request":reference(&node, "pub fn process_entries_with<F>(", "\n    fn process_entry_stream<F>(")?,
        "validate":reference(&node, "fn validate_encoded_transactions(", "\nfn validate_account_write(")?,
        "wire":reference(&protocol, "pub const PROTOCOL_VERSION:", "\n#[derive(Clone, Debug, Deserialize, Eq, PartialEq, Serialize)]\npub struct Response {")?,
    }))
}

// The worker tags writes per execution wave. Its scheduling and signature
// lookup must be interpreted with the bank's lock policy from that build.
fn attribution(load: &mut impl FnMut(&str, &str) -> Result<String>) -> Option<Value> {
    let runtime = load(WORKER, "historical-runtime/v1_8_11/worker/src/runtime.rs").ok()?;
    let bank = load(
        WORKER,
        "historical-runtime/v1_8_11/vendor/solana-runtime-1.8.11/src/bank.rs",
    )
    .ok()?;
    let accounts = load(
        WORKER,
        "historical-runtime/v1_8_11/vendor/solana-runtime-1.8.11/src/accounts.rs",
    )
    .ok()?;
    Some(json!({
        "waves":reference(&runtime, "fn transaction_waves(", "\nfn normalize_account_write(")?,
        "prepare":reference(&bank, "pub fn prepare_batch<", "\n    pub fn prepare_hashed_batch<")?,
        "demotion":reference(&bank, "pub fn demote_program_write_locks(", "\n    pub fn stakes_remove_delegation_if_inactive_enabled(")?,
        "locks":reference(&accounts, "pub fn lock_accounts<", "\n    /// Once accounts are unlocked")?,
        "conflict":reference(&accounts, "fn lock_account(", "\n    fn unlock_account(")?,
    }))
}

fn recorder(load: &mut impl FnMut(&str, &str) -> Result<String>) -> Option<Value> {
    let replay = load(NODE, "jetstreamer-node/src/historical_replay.rs").ok()?;
    let plugin = load(NODE, "jetstreamer-node/src/plugin.rs").ok()?;
    let horizon = load(NODE, "jetstreamer-node/src/horizon.rs").ok()?;
    Some(json!({
        "emit":reference(&replay, "fn emit_writes(", "\n    fn pause_completed_bounded_warmup(")?,
        "notify":reference(&plugin, "pub fn notify_transaction_range(", "\npub fn notify_block(")?,
        "update":reference(&horizon, "pub fn note_historical_account_update(", "\n/// A committed transaction")?,
        "record":reference(&horizon, "fn record_owned_update(", "\n    /// Records a whole batch")?,
        "commit":reference(&horizon, "pub fn record_committed_entry(", "\n    /// Emits everything still buffered")?,
        "route":reference(&horizon, "fn route_update(", "\n    /// Requires a decoded parent link")?,
    }))
}

// The reader counts transactions before the node skips a resumed prefix.
// The encoder checks one transaction. See batches for the whole-frame check.
fn entry_assembly(load: &mut impl FnMut(&str, &str) -> Result<String>) -> Option<Value> {
    let firehose = load(NODE, "jetstreamer-firehose/src/firehose.rs").ok()?;
    let main = load(NODE, "jetstreamer-node/src/main.rs").ok()?;
    let client = load(NODE, "jetstreamer-node/src/historical.rs").ok()?;
    let replay = load(NODE, "jetstreamer-node/src/historical_replay.rs").ok()?;
    Some(json!({
        "source":reference(&firehose, "Transaction(tx) => {\n                                let versioned_tx = tx.as_parsed()?;", "\n                            Block(block) => {")?,
        "notify":reference(&main, "impl SourcedTransactionNotifier for BankTransactionNotifier", "\nstruct BankBlockParentNotifier")?,
        "buffer":reference(&main, "fn push_entry(\n        &mut self,", "\n    fn buffered_transaction_count(")?,
        "select":reference(&replay, "pub(crate) fn process_ready_entries(", "\n    fn process_ready_entries_sequential(")?,
        "legacy":reference(&client, "pub fn encode_legacy_transaction(", "\n/// Normalize a current transaction status")?,
    }))
}

// Older guardians masked several words in the channel error. This is only
// a search hint for the read-only references, never a classification.
fn queue_clue(request: &Value) -> bool {
    [&request["incident"], &request["diagnostic_replay"]]
        .iter()
        .any(|run| {
            run["diagnostic"]["stderr_excerpt"]
                .as_str()
                .is_some_and(|text| {
                    text.contains("ready entry channel closed:")
                        || text.contains("[redacted] entry [redacted] closed:")
                })
        })
}

// A sender can notice disconnection before the consumer is joined. Include
// the first-error rule and the verifier override together with both ends.
fn ready_queue(load: &mut impl FnMut(&str, &str) -> Result<String>) -> Option<Value> {
    let main = load(NODE, "jetstreamer-node/src/main.rs").ok()?;
    let drain = load(NODE, "jetstreamer-node/src/ready_entry_drain.rs").ok()?;
    Some(json!({
        "record":reference(&main, "impl ReplayFailure {", "\nmod slot_presence;")?,
        "notify":reference(&main, "impl EntryNotifier for BankEntryNotifier {", "\nstruct BankBlockParentNotifier {")?,
        "send":reference(&main, "fn send_ready_entries(", "\nfn enforce_firehose_backpressure(")?,
        "receive":reference(&main, "let ready_queue_capacity = ready_entry_queue_capacity();", "\n    let slot_range = replay_start..")?,
        "drain":reference(&drain, "pub(crate) fn consume<T>(", "\n#[cfg(test)]")?,
        "shutdown":reference(&main, "let _ = progress_handle.join();", "\n    if let Some(verifier) = snapshot_verifier.as_ref() {")?,
    }))
}

// Keep the drain, bank refresh and evidence checks in the same group.
// A planned checkpoint or progress sample cannot establish the terminal slot.
fn finalization(load: &mut impl FnMut(&str, &str) -> Result<String>) -> Option<Value> {
    let main = load(NODE, "jetstreamer-node/src/main.rs").ok()?;
    let replay = load(NODE, "jetstreamer-node/src/historical_replay.rs").ok()?;
    Some(json!({
        "shutdown":reference(&main, "let _ = progress_handle.join();", "\n    if let Some(SnapshotExportRequest::RegisteredHandoff(output_directory)) = snapshot_export")?,
        "bank":reference(&replay, "pub(crate) fn verify_latest_bank(", "\n    pub(crate) fn export_snapshot(")?,
        "refresh":reference(&replay, "fn checkpoint_refresh_required(", "\nfn checkpoint_initialized_state(")?,
        "assemble":reference(&replay, "fn assemble_evidence(", "\n#[cfg(test)]\nmod tests")?,
    }))
}

// Slot emission can happen before the final writer flush and sync.
fn slot_emission(load: &mut impl FnMut(&str, &str) -> Result<String>) -> Option<Value> {
    let horizon = load(NODE, "jetstreamer-node/src/horizon.rs").ok()?;
    Some(json!({
        "flush":reference(&horizon, "fn emit_complete_below(", "\n    fn emit_slot(")?,
        "emit_parts":contiguous_parts(&horizon, &[
            "fn emit_slot(&mut self, slot: Slot, mut assembly: SlotAssembly)",
            "for (tx_index, committed) in assembly.txs.iter().enumerate() {",
            "\n}\n\n#[cfg(test)]\nmod tests",
        ])?,
        "finish":reference(&horizon, "fn finish_inner(", "\n}\n\nimpl RecorderState {")?,
    }))
}

// Only a follow-up investigation needs both sides of the comparison.
// Keep a pair together or omit it, including on a missing or unsafe excerpt.
fn comparison(focus: Focus, load: &mut impl FnMut(&str, &str) -> Result<String>) -> Option<Value> {
    if focus == Focus::Reader {
        let frames = load(NODE, "jetstreamer-firehose/src/node.rs").ok()?;
        let firehose = load(NODE, "jetstreamer-firehose/src/firehose.rs").ok()?;
        let metadata = load(NODE, "jetstreamer-firehose/src/transaction_status_meta.rs").ok()?;
        // A referenced fragment that cannot be found is an error before
        // the missing-status policy. Neither path proves an observed failure.
        return Some(json!({
            "reader_fragments":reference(&frames, "pub(crate) fn reassemble_dataframes_bounded(", "\n    /// Iterates over every node")?,
            "reader_hash":reference(&frames, "pub fn verify_hash(", "\n/// Unified representation")?,
            "reader_source":reference(&firehose, "let reassembled_metadata = nodes.reassemble_dataframes_bounded(", "let message_hash =")?,
            "reader_frame":reference(&firehose, "fn decode_transaction_status_meta_from_frame(", "\n#[derive(Debug, Default)]\nstruct DecodedRewards")?,
            "reader_decode":reference(&metadata, "fn validate_decoded_metadata(", "\n#[cfg(test)]")?,
        }));
    }
    if !matches!(focus, Focus::Replay | Focus::Response) {
        return None;
    }
    let runtime = load(WORKER, "historical-runtime/v1_8_11/worker/src/runtime.rs").ok()?;
    let node = load(NODE, "jetstreamer-node/src/historical.rs").ok()?;
    let commit = reference(
        &runtime,
        "fn commit_prevalidated_entry(",
        "\n    fn validate_entry_batch(",
    )?;
    if focus == Focus::Replay {
        let replay = load(NODE, "jetstreamer-node/src/historical_replay.rs").ok()?;
        let protocol = shared_protocol(load)?;
        Some(json!({
            "worker_commit":commit,
            "worker_errors":reference(&runtime, "fn normalize_transaction_error(", "\n#[cfg(test)]")?,
            "node_errors":reference(&node, "pub fn normalize_transaction_error(", "\n/// Convert a historical transaction status")?,
            "shared_errors":reference(&protocol, "pub enum TransactionError {", "\n#[derive(Clone, Debug, Deserialize, Eq, PartialEq, Serialize)]\npub struct WorkerError {")?,
            "node_verification":reference(&replay, "fn verify_outcomes(", "\n    fn take_checkpoint_slot(")?,
        }))
    } else {
        let db = load(
            WORKER,
            "historical-runtime/v1_8_11/vendor/solana-runtime-1.8.11/src/accounts_db.rs",
        )
        .ok()?;
        Some(json!({
            "worker_commit":commit,
            "worker_advance":reference(&runtime, "fn advance_to(", "\n    #[cfg(feature = \"epoch271-boundary-trace\")]\n    fn new_child_with_reward_trace(")?,
            "worker_drain":reference(&runtime, "fn freeze_root_and_drain(", "\n    #[cfg(test)]\n    fn from_test_bank(")?,
            "worker_write":reference(&runtime, "fn normalize_account_write(", "\nfn normalize_transaction_error(")?,
            "worker_storage":reference(&db, "pub fn ordered_account_writes_since(", "\n    pub fn set_hash(")?,
            "node_writes":reference(&node, "fn validate_account_write(", "\nfn validate_write_versions(")?,
        }))
    }
}

fn detail(focus: Focus, data: &mut Value, mut load: impl FnMut(&str, &str) -> Result<String>) {
    if focus == Focus::Reader {
        if let Ok(src) = load(NODE, "jetstreamer-node/src/compatibility/missing_status.rs") {
            data["resolver"] = json!(reference(
                &src,
                "pub(crate) fn resolve_missing_transaction_status(",
                "\n#[cfg(test)]"
            ));
            data["audited_range"] = json!(reference(
                &src,
                "for record in wire.records {",
                "let key = (record.slot, record.transaction_slot_index);"
            ));
        }
        if let Ok(src) = load(
            NODE,
            "jetstreamer-node/src/compatibility/canonical_missing_status.rs",
        ) {
            data["canonical_range"] =
                json!(reference(&src, "const AUDIT_SLOT_START:", "\n#[derive("));
            data["canonical_resolver"] = json!(reference(
                &src,
                "pub(crate) fn resolve_canonical_missing_transaction_status(",
                "\n#[cfg(test)]"
            ));
        }
    } else if focus == Focus::Response
        && let Some(src) = shared_protocol(&mut load)
    {
        data["shared_limits"] = json!(reference(
            &src,
            "pub const PROTOCOL_VERSION:",
            "pub const MAINNET_GENESIS_HASH:"
        ));
        data["shared_framing"] = json!(reference(&src, "pub fn write_frame<", "\n#[cfg(test)]"));
    }
}

// These are leads for interpreting a checked mismatch, never a reconstruction
// of slot hashes, VM logs, or the identity of an invoked program.
fn instruction_context(
    request: &Value,
    load: &mut impl FnMut(&str, &str) -> Result<String>,
) -> Option<Value> {
    let replay = &request["diagnostic_replay"];
    let incident = &request["incident"];
    let mismatch = &replay["diagnostic"]["execution_mismatch"];
    if replay["state"] != "failed"
        || replay["production"] != false
        || mismatch["expected"] != "Success"
        || replay["epoch"] != request["epoch"].as_u64()?
        || replay["epoch"] != incident["epoch"]
        || replay["original"] != incident["operation"].as_str()?
    {
        return None;
    }
    let slot = mismatch["slot"].as_u64()?;
    let transaction = mismatch["transaction"].as_u64()?;
    let instruction = &mismatch["actual"]["Error"]["InstructionError"];
    let index = u8::try_from(instruction["instruction_index"].as_u64()?).ok()?;
    let position = &replay["finalized_position"];
    if instruction["error"] == "InvalidAccountData" {
        let comparison = &position["instruction_comparison"];
        let worker = &replay["diagnostic"]["worker_execution"]["matched"];
        if position["chain_success"] != true
            || position["signature_matched"] != true
            || position["slot"] != slot
            || position["transaction"] != transaction
            || position["instruction"] != index
            || position["top_level_program"] != UPGRADEABLE_LOADER
            || comparison["matches_worker_program"] != true
            || comparison["matches_worker_data"] != true
            || worker["error"] != instruction["error"]
            || worker["slot"] != slot
            || worker["entry"] != mismatch["entry"].as_u64()?
            || worker["instruction_index"] != index
            || worker["signature_sha256"].as_str()? != mismatch["signature_sha256"].as_str()?
            || worker["program_id"]
                != hex::encode(bs58::decode(UPGRADEABLE_LOADER).into_vec().ok()?)
            || worker["instruction_data_sha256"].as_str()? != comparison["data_sha256"].as_str()?
        {
            return None;
        }
        let loader = load(WORKER, BPF_LOADER).ok()?;
        let mut parts = json!({
            "scope":"The ordered loader can return InvalidAccountData before VM execution. Deployment is a candidate until the exact instruction is checked. Use matched.loader.step for the local failure site when recorded. Source excerpts alone cannot establish the branch.",
            "dispatch":reference(&loader, "fn process_instruction_common(", "UpgradeableLoaderInstruction::InitializeBuffer =>")?,
            "deploy_parts":contiguous_parts(&loader, &[
                "UpgradeableLoaderInstruction::DeployWithMaxDataLen { max_data_len } =>",
                "// Create ProgramData account",
                "UpgradeableLoaderInstruction::Upgrade =>",
            ])?,
            "create_executor":reference(&loader, "fn map_ebpf_error(", "\nfn write_program_data(")?,
        });
        if let Some(found) = symbol::identify(request, slot, transaction, index, load) {
            parts["unresolved_symbol"] = found;
        }
        return Some(parts);
    }
    const BANK: &str = "historical-runtime/v1_8_11/vendor/solana-runtime-1.8.11/src/bank.rs";
    if instruction["error"] == "ProgramFailedToComplete" {
        let bank = load(WORKER, BANK).ok()?;
        let loader = load(WORKER, BPF_LOADER).ok()?;
        let mut parts = json!({
            "scope":"Compare worker_commit recording flags with the Bank parameters and possible loader errors. These sources cannot identify the executed branch or recover a VM trace.",
            "bank_execution":reference(&bank, "pub fn load_execute_and_commit_transactions(", "\n    /// Process a Transaction. This is used for unit tests")?,
            "loader_execution":reference(&loader, "impl Executor for BpfExecutor {", "\n#[cfg(test)]")?,
        });
        if let Some(found) = symbol::identify(request, slot, transaction, index, load) {
            parts["unresolved_symbol"] = found;
        }
        return Some(parts);
    }

    // Custom codes are program-specific. Only use this search hint for
    // the matching finalized position already checked by lane::comparison.
    if instruction["error"] != json!({"Custom":2})
        || position["chain_success"] != true
        || position["slot"] != slot
        || position["transaction"] != transaction
        || position["instruction"] != index
        || position["top_level_program"] != "Vote111111111111111111111111111111111111111"
    {
        return None;
    }
    let bank = load(WORKER, BANK).ok()?;
    let runtime = load(WORKER, "historical-runtime/v1_8_11/worker/src/runtime.rs").ok()?;
    Some(json!({
        "scope":"The finalized instruction is a positional lead only. Check signature_matched separately. These excerpts describe possible paths only. Use worker_execution.matched for the observed instruction and local SlotHashes. Its vote.boundary, when present, includes the preceding local Bank hash and opening reward totals if available. Compare the signed predecessor_vote at that exact preceding slot. Never substitute the last blockhash for either Bank hash.",
        "worker_advance":reference(&runtime, "fn advance_to(", "\n    #[cfg(feature = \"epoch271-boundary-trace\")]\n    fn new_child_with_reward_trace(")?,
        "child_bank_parts":contiguous_parts(&bank, &[
            "fn _new_from_parent(",
            "let parent_epoch = parent.epoch();",
            "\n    /// Returns all ancestors excluding self.slot.",
        ])?,
        "slot_hashes":reference(&bank, "fn update_slot_hashes(", "\n    pub fn get_slot_history(")?,
    }))
}

fn attach(prompt: &mut Value, name: &str, data: Value) {
    prompt["read_only_references"]["ordered_build"][name] = data;
    if !input::allowed(&prompt.to_string()) {
        prompt["read_only_references"]["ordered_build"]
            .as_object_mut()
            .unwrap()
            .remove(name);
    }
}

// This reference belongs to the enrolled replacement. The original order
// and the editable source can each name a different build. Read only the
// current controller request, never a revision proposed in chat history.
fn replacement_bank(prompt: &mut Value, load: &mut impl FnMut(&str, &str) -> Result<String>) {
    let request = &prompt["evidence"]["request"];
    let basis = &request["retry_basis"];
    let fix = &basis["worker_repair"];
    let Some(rev) = fix["source_revision"].as_str() else {
        return;
    };
    let valid_pin = |s: &str, width| {
        s.len() == width
            && s.bytes().any(|b| b != b'0')
            && s.bytes().all(|b| matches!(b, b'0'..=b'9' | b'a'..=b'f'))
    };
    let matches_incident = |key: &str, field: &str| {
        fix[key].as_str().is_some_and(|pin| {
            valid_pin(pin, 64) && request["incident"][field].as_str() == Some(pin)
        })
    };
    if !valid_pin(rev, 40)
        || basis["stage"] != "replay"
        || basis["restart_stage"] != true
        || fix["profile"] != crate::executor::MAINNET_WORKER_REPLY.trim_end()
        || !matches_incident("base_worker_sha256", "worker_sha256")
        || !matches_incident("failure_sha256", "failure_sha256")
        || !Focus::FeatureAccounts18
            .available(request["epoch"].as_u64().unwrap_or_default(), request)
    {
        return;
    }
    let path = Focus::FeatureAccounts18.source().0;
    let Ok(src) = load(rev, path) else { return };
    let Some(excerpt) = reference(
        &src,
        "pub const MAINNET_FEATURE_ACCOUNTS:",
        "\n/// Mainnet's turbine_peers_shuffle ID",
    ) else {
        return;
    };
    if !excerpt.contains("pub fn feature_account_id(") {
        return;
    }
    let item = json!({"source_revision":rev,"feature_accounts":excerpt});
    let refs = &mut prompt["read_only_references"];
    refs["replacement_bank"] = item;
    if !input::allowed(&prompt.to_string()) {
        prompt["read_only_references"]
            .as_object_mut()
            .unwrap()
            .remove("replacement_bank");
    }
}

// Never displace the original evidence, history or editable target.
fn add_build(prompt: &mut Value, build: Value) -> bool {
    prompt["read_only_references"]["ordered_build"] = build;
    if input::allowed(&prompt.to_string()) {
        return true;
    }
    prompt["read_only_references"]
        .as_object_mut()
        .unwrap()
        .remove("ordered_build");
    false
}

pub(super) fn supplement(
    prompt: &mut Value,
    focus: Focus,
    mut load: impl FnMut(&str, &str) -> Result<String>,
) {
    if focus != Focus::Delivery {
        replacement_bank(prompt, &mut load);
    }
    let request = &prompt["evidence"]["request"];
    let incident = &request["incident"];
    if focus == Focus::Delivery {
        return;
    }
    let node =
        if incident["parent_sha256"] == NODE_IMAGE && incident["trace_source_revision"].is_null() {
            NODE
        } else if incident["parent_sha256"] == TRACE_IMAGE
            && incident["base_parent_sha256"] == NODE_IMAGE
            && incident["trace_source_revision"] == TRACE_NODE
        {
            TRACE_NODE
        } else {
            return;
        };
    if request["runtime_selection"]["runtime"] == "solana-v1.6.20" {
        if let Some(group) = store8::ordered(request, node, focus, &mut load) {
            add_build(prompt, group);
        }
        return;
    }
    if request["runtime_selection"]["runtime"] != "solana-v1.8.11"
        || incident["worker_sha256"] != WORKER_IMAGE
    {
        return;
    }
    // Each source group names the node or worker role. Resolve all node
    // references together, even protocol and queue excerpts on later turns.
    let mut load = |role: &str, path: &str| load(if role == NODE { node } else { role }, path);
    let follow_up = request["cycle"].as_u64().is_some_and(|cycle| cycle > 1);
    let show_queue = follow_up
        && matches!(focus, Focus::Replay | Focus::Guard | Focus::Response)
        && queue_clue(request);
    let mut extra = json!({});
    let mut build = json!({
        "node_revision":node,
        "worker_revision":WORKER, "worker_seal_sha256":WORKER_SEAL,
        "scope":"Deployment sources for the ordered images only. Runtime selection describes the plan, not observed execution. Source alone cannot identify the failing branch. Only the current target can receive an edit."
    });
    if node == NODE {
        build["node_seal_sha256"] = json!(NODE_SEAL);
    } else {
        build["trace_node_sha256"] = json!(TRACE_IMAGE);
    }
    if let Ok(src) = load(NODE, "jetstreamer-node/src/compatibility.rs") {
        build["runtime_range"] = json!(reference(
            &src,
            "pub const SOLANA_V1_7_15_CANDIDATE_END_SLOT_EXCLUSIVE:",
            "/// Start of epoch 940"
        ));
        build["status_cutoff"] = json!(reference(
            &src,
            "pub const SOLANA_V1_3_19_CANDIDATE_END_SLOT_EXCLUSIVE:",
            "pub const SOLANA_V1_3_23_CANDIDATE_START_SLOT:"
        ));
        build["status_bounds"] = json!(reference(
            &src,
            "pub const OLD_FAITHFUL_STATUS_REQUIRED_START_SLOT:",
            "/// Mainnet genesis identity"
        ));
        build["status_policy"] = json!(reference(
            &src,
            "pub const fn transaction_status_validation_at(",
            "/// Builds exact ordered execution spans"
        ));
    }
    if matches!(focus, Focus::Reader | Focus::Replay) {
        if let Ok(src) = load(NODE, "jetstreamer-firehose/src/firehose.rs") {
            // Select the sourced notification path, not the earlier parallel decoder.
            if let Some((_, tail)) = src.rsplit_once("let status_meta_available = ") {
                build["status_available_expression"] = json!(reference(
                    tail,
                    "!reassembled_metadata.is_empty();",
                    "let message_hash ="
                ));
                build["status_notification"] = json!(reference(
                    tail,
                    "status: if status_meta_available {",
                    "transaction: &versioned_tx,"
                ));
            }
        }
        if let Ok(src) = load(NODE, "jetstreamer-node/src/main.rs") {
            build["metadata_input"] = json!(reference(
                &src,
                "fn resolve_transaction_metadata_input(",
                "\nimpl SourcedTransactionNotifier for BankTransactionNotifier"
            ));
            build["expected_status"] = json!(reference(
                &src,
                "let (expected_status, reconstruct_fee, status_meta) = match",
                "\n        if let Some(existing) = &self.txs[index]"
            ));
        }
    } else {
        if let Ok(src) = load(NODE, "jetstreamer-node/src/historical.rs") {
            if focus == Focus::Response {
                extra["ordered_entry_stream_parts"] = json!(entry_stream(&src));
                extra["entry_end"] = json!(reference(
                    &src,
                    "fn validate_entry_end(",
                    "\nfn is_reconstructed_confirmed_block_slot("
                ));
                extra["write_versions"] = json!(reference(
                    &src,
                    "fn validate_write_versions(",
                    "\nfn timeout_from_env("
                ));
            }
            build["batch_support"] = json!(reference(
                &src,
                "const SOLANA_V1_8_11_BACKEND_ID:",
                "\nconst DEFAULT_CONTROL_TIMEOUT:"
            ));
            build["spawn"] = json!(reference(
                &src,
                "fn spawn_guarded_worker(",
                "\nfn spawn_bound_worker("
            ));
            build["reap"] = json!(reference(
                &src,
                "fn kill_and_reap(",
                "\nfn validate_response_id("
            ));
        }
        if let Ok(src) = load(WORKER, "historical-runtime/v1_8_11/worker/src/main.rs") {
            if focus == Focus::Response {
                extra["worker_chunks"] = json!(reference(
                    &src,
                    "fn write_processed_entry<",
                    "\n#[cfg(test)]"
                ));
            }
            build["worker_backend"] =
                json!(reference(&src, "const BACKEND_ID:", "\nstruct Worker {"));
            build["worker_batch"] = json!(reference(
                &src,
                "fn process_entry_batch<",
                "\nfn classify_runtime_error("
            ));
            build["worker_loop"] =
                json!(reference(&src, "fn main()", "\nfn write_worker_response<"));
        }
    }
    if !add_build(prompt, build) {
        return;
    }
    if matches!(focus, Focus::Reader | Focus::Response) {
        detail(focus, &mut extra, &mut load);
        if !extra.as_object().unwrap().is_empty() {
            attach(prompt, "detail", extra);
        }
    }
    if !follow_up {
        return;
    }
    // For edits to the historical runtime include the deployed commit and
    // error projection, distinct from the editable branch excerpt.
    let comparison_focus = if focus.worker18() {
        Focus::Replay
    } else {
        focus
    };
    if let Some(pair) = comparison(comparison_focus, &mut load) {
        attach(prompt, "comparison", pair);
    }
    if matches!(focus, Focus::Replay | Focus::Exchange)
        && let Some(parts) = batches(&mut load)
    {
        attach(prompt, "batches", parts);
    }
    if matches!(focus, Focus::Response | Focus::Recorder) {
        if let Some(parts) = attribution(&mut load) {
            attach(prompt, "attribution", parts);
        }
        if let Some(parts) = recorder(&mut load) {
            attach(prompt, "recorder", parts);
        }
    }
    if matches!(focus, Focus::Reader | Focus::Replay)
        && let Some(parts) = entry_assembly(&mut load)
    {
        attach(prompt, "entry_assembly", parts);
    }
    if focus == Focus::Replay
        && let Some(parts) = finalization(&mut load)
    {
        attach(prompt, "finalization", parts);
    }
    if matches!(focus, Focus::Response | Focus::Replay)
        && let Some(parts) = slot_emission(&mut load)
    {
        attach(prompt, "slot_emission", parts);
    }
    if show_queue && let Some(parts) = ready_queue(&mut load) {
        attach(prompt, "ready_queue", parts);
    }
    if (matches!(focus, Focus::Replay | Focus::Response) || focus.worker18())
        && prompt["read_only_references"]["ordered_build"]["comparison"].is_object()
        && let Some(mut parts) = instruction_context(&prompt["evidence"]["request"], &mut load)
    {
        // The optional name lookup must never cost us the Bank and loader
        // excerpts that would have fit without it.
        if parts.get("unresolved_symbol").is_some() {
            attach(prompt, "instruction_context", parts.clone());
            if prompt["read_only_references"]["ordered_build"]["instruction_context"].is_object() {
                return;
            }
            parts.as_object_mut().unwrap().remove("unresolved_symbol");
        }
        attach(prompt, "instruction_context", parts);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn prompt() -> Value {
        json!({"evidence":{"request":{
            "incident":{"parent_sha256":NODE_IMAGE,"worker_sha256":WORKER_IMAGE},
            "runtime_selection":{"runtime":"solana-v1.8.11"}}},
            "read_only_references":{},"target":"current","source_excerpt":"editable"})
    }

    #[test]
    fn enrolled_bank_uses_the_replacement_revision_and_a_fixed_safe_window() {
        let mut v = prompt();
        let request = &mut v["evidence"]["request"];
        request["epoch"] = json!(298);
        request["incident"]["epoch"] = json!(298);
        request["incident"]["failure_sha256"] = json!(sha("failed"));
        let rev = "a".repeat(40);
        request["retry_basis"] = json!({"stage":"replay","restart_stage":true,
            "worker_repair":{"source_revision":rev,
                "profile":"solana-v1.8.11 mainnet-feature-accounts-v1",
                "base_worker_sha256":WORKER_IMAGE,"failure_sha256":sha("failed")}});
        let src = checkout(&rev, Focus::FeatureAccounts18.source().0).unwrap();
        let base = v.clone();
        replacement_bank(&mut v, &mut |r, path| {
            assert_eq!(r, rev);
            assert_eq!(path, Focus::FeatureAccounts18.source().0);
            Ok(src.clone())
        });
        let info = &v["read_only_references"]["replacement_bank"];
        assert_eq!(info["source_revision"], rev);
        let bank = info["feature_accounts"].as_str().unwrap();
        assert!(
            bank.contains("return_data_syscall_enabled")
                && bank.contains("ed25519_program_enabled")
        );
        assert!(!bank.contains("pub mod mainnet_turbine"));
        assert_eq!(v["evidence"], base["evidence"]);
        assert_eq!(v["source_excerpt"], base["source_excerpt"]);
        for field in [
            "/stage",
            "/restart_stage",
            "/worker_repair/source_revision",
            "/worker_repair/profile",
            "/worker_repair/base_worker_sha256",
            "/worker_repair/failure_sha256",
        ] {
            let mut bad = base.clone();
            *bad["evidence"]["request"]["retry_basis"]
                .pointer_mut(field)
                .unwrap() = json!("foreign");
            replacement_bank(&mut bad, &mut |_, _| unreachable!());
        }
        for value in [Value::Null, json!(34), json!("0".repeat(64)), json!("bad")] {
            let mut bad = base.clone();
            let request = &mut bad["evidence"]["request"];
            request["incident"]["failure_sha256"] = value.clone();
            request["retry_basis"]["worker_repair"]["failure_sha256"] = value;
            replacement_bank(&mut bad, &mut |_, _| unreachable!());
        }
        for input in [
            src.replace("pub fn feature_account_id(", "removed("),
            src.replace("const MAINNET_RETURN_DATA", "private key"),
            src.replace("/// Mainnet's turbine_peers_shuffle ID", "removed"),
        ] {
            let mut data = base.clone();
            replacement_bank(&mut data, &mut |_, _| Ok(input.clone()));
            assert_eq!(data, base);
        }
        let mut data = base.clone();
        data["extra"] = json!("x".repeat(240 * 1024 - base.to_string().len() - 20));
        let prior = data.clone();
        replacement_bank(&mut data, &mut |_, _| Ok(src.clone()));
        assert_eq!(data, prior);
    }

    #[test]
    fn require_both_ordered_images_and_a_verified_route_before_reading_git() {
        let mut v = prompt();
        supplement(&mut v, Focus::Delivery, |_, _| unreachable!());
        assert_eq!(v, prompt());
        for field in [
            "/incident/parent_sha256",
            "/incident/worker_sha256",
            "/runtime_selection",
            "/runtime_selection/runtime",
        ] {
            let mut v = prompt();
            *v["evidence"]["request"].pointer_mut(field).unwrap() = json!("other");
            let original = v.clone();
            supplement(&mut v, Focus::Replay, |_, _| unreachable!());
            assert_eq!(v, original);
        }
    }

    #[test]
    fn traced_incidents_use_only_the_qualified_node_and_original_worker_sources() {
        let mut v = prompt();
        let request = &mut v["evidence"]["request"];
        request["cycle"] = json!(2);
        request["incident"]["parent_sha256"] = json!(TRACE_IMAGE);
        request["incident"]["base_parent_sha256"] = json!(NODE_IMAGE);
        request["incident"]["trace_source_revision"] = json!(TRACE_NODE);
        for field in [
            "base_parent_sha256",
            "parent_sha256",
            "trace_source_revision",
            "worker_sha256",
        ] {
            let mut changed = v.clone();
            changed["evidence"]["request"]["incident"][field] = json!("0".repeat(64));
            supplement(&mut changed, Focus::Replay, |_, _| unreachable!());
        }
        let mut roles = std::collections::BTreeSet::new();
        supplement(&mut v, Focus::Replay, |rev, _| {
            roles.insert(rev.to_owned());
            bail!("missing optional excerpt")
        });
        assert_eq!(roles, [TRACE_NODE.to_owned(), WORKER.to_owned()].into());
        let info = &v["read_only_references"]["ordered_build"];
        assert_eq!(info["node_revision"], TRACE_NODE);
        assert_eq!(info["trace_node_sha256"], TRACE_IMAGE);
        assert!(info.get("node_seal_sha256").is_none());
    }

    #[test]
    fn separate_revisions_are_read_only_and_scoped_to_the_question() {
        for focus in [
            Focus::Reader,
            Focus::Replay,
            Focus::Exchange,
            Focus::Guard,
            Focus::Response,
        ] {
            let mut v = prompt();
            let reader = matches!(focus, Focus::Reader | Focus::Replay);
            supplement(&mut v, focus, |rev, path| {
                if path.ends_with("missing_status.rs") || path.contains("protocol-schema/") {
                    bail!("no optional history");
                }
                assert_eq!(
                    rev,
                    if path.starts_with("historical-runtime/") {
                        WORKER
                    } else {
                        NODE
                    }
                );
                Ok(match path {
                    "jetstreamer-node/src/compatibility.rs" => "pub const SOLANA_V1_7_15_CANDIDATE_END_SLOT_EXCLUSIVE: boundary\n/// Start of epoch 940",
                    "jetstreamer-node/src/main.rs" if reader => "let (expected_status, reconstruct_fee, status_meta) = match example\n        if let Some(existing) = &self.txs[index]",
                    "jetstreamer-firehose/src/firehose.rs" if reader => "let status_meta_available = !reassembled_metadata.is_empty();let message_hash = status: if status_meta_available { observed } transaction: &versioned_tx,",
                    "jetstreamer-node/src/historical.rs" if !reader => "fn spawn_guarded_worker() {}\nfn spawn_bound_worker(",
                    "historical-runtime/v1_8_11/worker/src/main.rs" if !reader => "fn process_entry_batch<W>() {}\nfn classify_runtime_error(",
                    _ => unreachable!(),
                }.into())
            });
            let build = &v["read_only_references"]["ordered_build"];
            assert!(build["runtime_range"].is_string());
            assert_eq!(build["status_notification"].is_string(), reader);
            assert_eq!(build["expected_status"].is_string(), reader);
            assert_eq!(build["spawn"].is_string(), !reader);
            assert_eq!(build["worker_batch"].is_string(), !reader);
            assert_eq!(v["target"], "current");
            assert_eq!(v["source_excerpt"], "editable");
        }
    }

    #[test]
    fn follow_up_evidence_uses_complete_reader_and_wire_contracts() {
        let load = checkout;
        let mut reader = prompt();
        supplement(&mut reader, Focus::Reader, load);
        let info = &reader["read_only_references"]["ordered_build"]["detail"];
        assert!(
            info["resolver"]
                .as_str()
                .unwrap()
                .contains("record.signature != *signature")
        );
        assert!(
            info["canonical_resolver"]
                .as_str()
                .unwrap()
                .contains("FIRST_MISSING_SLOT..=LAST_MISSING_SLOT")
        );
        assert!(
            info["canonical_range"]
                .as_str()
                .unwrap()
                .contains("89_856_106")
        );
        assert!(
            info["audited_range"]
                .as_str()
                .unwrap()
                .contains("OLD_FAITHFUL_UNTRUSTED_STATUS_ASSOCIATION_END_SLOT_EXCLUSIVE")
        );
        assert!(info.get("worker_chunks").is_none());
        let mut response = prompt();
        supplement(&mut response, Focus::Response, load);
        let info = &response["read_only_references"]["ordered_build"]["detail"];
        let src = load(NODE, "jetstreamer-node/src/historical.rs").unwrap();
        let start = src.find("fn process_entry_stream<F>(").unwrap();
        let end = src[start..].find("pub fn freeze_checkpoint(").unwrap() + start;
        let parts: Vec<String> =
            serde_json::from_value(info["ordered_entry_stream_parts"].clone()).unwrap();
        assert_eq!(parts.concat(), src[start..end]);
        assert!(parts.iter().all(|part| part.len() <= 8192));
        for key in [
            "entry_end",
            "write_versions",
            "worker_chunks",
            "shared_limits",
            "shared_framing",
        ] {
            assert!(info[key].is_string(), "{key}");
        }
        assert!(info.get("resolver").is_none());
        assert!(input::allowed(&response.to_string()));
    }

    #[test]
    fn missing_unsafe_or_unmatched_stream_parts_never_form_a_complete_reference() {
        let src = "fn process_entry_stream<F>(one ResponseBody::EntryProcessedChunk(chunk) => { two protocol::EntryProcessedChunkBody::Writes(writes) => { three protocol::EntryProcessedChunkBody::End { four pub fn freeze_checkpoint(";
        assert_eq!(entry_stream(src).unwrap().len(), 4);
        for edit in [
            src.replace("Writes(writes)", "Changed"),
            src.replace("three", "authorization:"),
            src.replace("two", &"x".repeat(8192)),
            src.replace("three", "pub fn freeze_checkpoint("),
        ] {
            assert!(entry_stream(&edit).is_none());
        }
        let mut v = prompt();
        supplement(&mut v, Focus::Response, |rev, path| {
            if path.ends_with("protocol-schema/src/lib.rs") {
                Ok(format!(
                    "pub const PROTOCOL_VERSION: 5; pub const MAINNET_GENESIS_HASH: {rev}"
                ))
            } else {
                bail!("missing")
            }
        });
        assert!(v["read_only_references"]["ordered_build"]["detail"]["shared_limits"].is_null());
    }

    pub(super) fn checkout(_: &str, path: &str) -> Result<String> {
        Ok(fs::read_to_string(
            Path::new(env!("CARGO_MANIFEST_DIR")).join("..").join(path),
        )?)
    }

    pub(super) fn mismatch_prompt(error: Value) -> Value {
        let mut v = prompt();
        let r = &mut v["evidence"]["request"];
        r["epoch"] = json!(210);
        r["cycle"] = json!(2);
        r["incident"]["epoch"] = json!(210);
        r["incident"]["operation"] = json!("original");
        r["diagnostic_replay"] = json!({
            "epoch":210,"original":"original","state":"failed","production":false,
            "diagnostic":{"execution_mismatch":{"slot":90720001,"transaction":7,"expected":"Success",
                "actual":{"Error":{"InstructionError":{"instruction_index":1,"error":error}}}}},
        });
        v
    }

    #[test]
    fn acknowledged_history_frees_room_for_instruction_context_only_in_its_thread() -> Result<()> {
        let home = tempfile::tempdir()?;
        let id = Uuid::new_v4();
        let seed = input::Injection::new(
            home.path(),
            id,
            "prior",
            &Value::Null,
            json!({"evidence":{"entry":"first","request":{},"history":{"messages":[],"older_records":0}}}),
            |_| {},
        )?;
        let mut v = mismatch_prompt(json!("ProgramFailedToComplete"));
        v["evidence"]["entry"] = json!("second");
        let feedback = json!({"body":{"message":{"role":"agent","coordinator":"continuing"}}});
        v["evidence"]["history"] = json!({"older_records":7,"messages":[
            {"digest":"first","body":{"message":{"role":"controller","context":"x".repeat(92*1024)}}},
            feedback
        ]});
        let add = |p: &mut Value| supplement(p, Focus::Replay, checkout);
        // Reproduce an overflowing last group with the full history while
        // leaving all earlier comparisons and new feedback intact.
        let mut size = v.clone();
        size["evidence"]["history"]["messages"][0]["body"]["message"]["context"] = json!("");
        add(&mut size);
        assert!(size["read_only_references"]["ordered_build"]["instruction_context"].is_object());
        let pad = 240 * 1024 - size.to_string().len() - 92 * 1024 + 1024;
        v["padding"] = json!("x".repeat(pad));
        assert!(input::allowed(&v.to_string()));
        let send = |thread| -> Result<Value> {
            let sent =
                input::Injection::new(home.path(), thread, "next", &Value::Null, v.clone(), add)?;
            assert!(input::allowed(&sent.text));
            Ok(serde_json::from_str(&sent.text)?)
        };
        let full = send(id)?;
        assert_eq!(full["evidence"]["history"], v["evidence"]["history"]);
        let ordered = &full["read_only_references"]["ordered_build"];
        assert!(ordered["comparison"].is_object());
        assert!(ordered.get("instruction_context").is_none());
        seed.acknowledge();
        assert_eq!(send(Uuid::new_v4())?, full);
        let resumed = send(id)?;
        assert_eq!(
            resumed["evidence"]["history"],
            json!({"older_records":8,"messages":[feedback]})
        );
        assert_eq!(resumed["evidence"]["request"], v["evidence"]["request"]);
        assert!(resumed["read_only_references"]["ordered_build"]["instruction_context"]["loader_execution"].is_string());
        Ok(())
    }

    #[test]
    fn failed_vm_exposes_both_recording_flags_and_loader_error_paths() {
        for focus in [Focus::Replay, Focus::Response] {
            let mut v = mismatch_prompt(json!("ProgramFailedToComplete"));
            let evidence = v["evidence"].clone();
            supplement(&mut v, focus, |rev, file| {
                if file.starts_with("historical-runtime/v1_8_11/") {
                    assert_eq!(rev, WORKER);
                }
                checkout(rev, file)
            });
            let build = &v["read_only_references"]["ordered_build"];
            assert!(build["comparison"]["worker_commit"].is_string());
            let parts = &build["instruction_context"];
            assert!(
                parts["bank_execution"]
                    .as_str()
                    .unwrap()
                    .contains("enable_log_recording: bool")
            );
            let loader = parts["loader_execution"].as_str().unwrap();
            assert!(loader.contains("SyscallError::InstructionError(error)"));
            assert!(loader.contains("InstructionError::ProgramFailedToComplete"));
            assert!(parts.get("slot_hashes").is_none());
            assert_eq!(v["evidence"], evidence);
            assert_eq!(v["target"], "current");
        }
    }

    fn loader_prompt() -> Value {
        let mut v = mismatch_prompt(json!("InvalidAccountData"));
        let replay = &mut v["evidence"]["request"]["diagnostic_replay"];
        let mismatch = &mut replay["diagnostic"]["execution_mismatch"];
        mismatch["entry"] = json!(518);
        mismatch["signature_sha256"] = json!(sha([42; 64]));
        replay["diagnostic"]["worker_execution"] = json!({"matched":{
            "slot":90720001,"entry":518,"instruction_index":1,"signature_sha256":sha([42;64]),
            "error":"InvalidAccountData","instruction_data_sha256":sha("instruction"),
            "program_id":hex::encode(bs58::decode(UPGRADEABLE_LOADER).into_vec().unwrap())
        }});
        replay["finalized_position"] = json!({
            "slot":90720001,"transaction":7,"instruction":1,"chain_success":true,
            "signature_matched":true,"retry_authorized":false,"top_level_program":UPGRADEABLE_LOADER,
            "instruction_comparison":{"data_sha256":sha("instruction"),
                "matches_worker_program":true,"matches_worker_data":true}
        });
        v
    }

    #[test]
    fn loader_references_cover_deployment_and_executor_before_any_vm() {
        for focus in [Focus::Replay, Focus::Response] {
            let mut v = loader_prompt();
            let before = v["evidence"].clone();
            supplement(&mut v, focus, |revision, path| {
                if path.contains("solana-bpf-loader") {
                    assert_eq!((revision, path), (WORKER, BPF_LOADER));
                }
                checkout(revision, path)
            });
            let parts = &v["read_only_references"]["ordered_build"]["instruction_context"];
            assert!(
                parts["dispatch"]
                    .as_str()
                    .unwrap()
                    .contains("process_loader_upgradeable_instruction")
            );
            let deploy: Vec<String> =
                serde_json::from_value(parts["deploy_parts"].clone()).unwrap();
            assert!(deploy.iter().all(|s| s.len() <= 8192 && safe(s)));
            for marker in [
                "DeployWithMaxDataLen",
                "Buffer account too small",
                "MessageProcessor::native_invoke",
                "buffer_data_offset",
                "set_executable(true)",
            ] {
                assert!(deploy.concat().contains(marker), "{marker}");
            }
            let executor = parts["create_executor"].as_str().unwrap();
            for marker in [
                "fn map_ebpf_error",
                "InvalidAccountData",
                "pub fn create_executor",
                "from_elf",
                "verifier::check",
            ] {
                assert!(executor.contains(marker), "{marker}");
            }
            assert!(parts.get("loader_execution").is_none());
            assert_eq!(v["evidence"], before);
            assert!(input::allowed(&v.to_string()));
        }
    }

    #[test]
    fn loader_references_require_the_bound_site_and_complete_safe_windows() {
        let prompt = loader_prompt();
        let request = &prompt["evidence"]["request"];
        for field in [
            "/finalized_position/slot",
            "/finalized_position/transaction",
            "/finalized_position/instruction",
            "/finalized_position/top_level_program",
            "/finalized_position/chain_success",
            "/finalized_position/signature_matched",
            "/finalized_position/instruction_comparison/matches_worker_program",
            "/finalized_position/instruction_comparison/matches_worker_data",
            "/finalized_position/instruction_comparison/data_sha256",
            "/diagnostic/worker_execution/matched/program_id",
            "/diagnostic/worker_execution/matched/instruction_data_sha256",
            "/diagnostic/worker_execution/matched/signature_sha256",
        ] {
            let mut changed = request.clone();
            *changed["diagnostic_replay"].pointer_mut(field).unwrap() = serde_json::Value::Null;
            assert!(
                instruction_context(&changed, &mut |_, _| unreachable!()).is_none(),
                "{field}"
            );
        }
        for substitution in ["missing", "// Create ProgramData account authorization:"] {
            assert!(
                instruction_context(request, &mut |rev, path| {
                    assert_eq!((rev, path), (WORKER, BPF_LOADER));
                    Ok(checkout(rev, path)?.replace("// Create ProgramData account", substitution))
                })
                .is_none()
            );
        }
    }

    #[test]
    fn vote_lead_requires_the_same_finalized_position() {
        let mut v = mismatch_prompt(json!({"Custom":2}));
        let r = &mut v["evidence"]["request"];
        assert!(instruction_context(r, &mut |_, _| unreachable!()).is_none());
        r["diagnostic_replay"]["finalized_position"] = json!({
            "slot":90720001,"transaction":7,"instruction":1,"chain_success":true,
            "signature_matched":false,"retry_authorized":false,
            "top_level_program":"Vote111111111111111111111111111111111111111"
        });
        for (key, other) in [
            ("slot", json!(90720002)),
            ("transaction", json!(8)),
            ("instruction", json!(2)),
            ("chain_success", json!(false)),
            ("top_level_program", json!("other")),
        ] {
            let mut wrong = r.clone();
            wrong["diagnostic_replay"]["finalized_position"][key] = other;
            assert!(instruction_context(&wrong, &mut |_, _| unreachable!()).is_none());
        }
        let before = r.clone();
        supplement(&mut v, Focus::Replay, checkout);
        let parts = &v["read_only_references"]["ordered_build"]["instruction_context"];
        let child: Vec<String> = serde_json::from_value(parts["child_bank_parts"].clone()).unwrap();
        assert!(child.concat().contains("parent_hash: parent.hash()"));
        assert_eq!(
            child.concat().matches("new.update_slot_hashes()").count(),
            2
        );
        assert!(
            parts["worker_advance"]
                .as_str()
                .unwrap()
                .contains("Bank::new_from_parent")
        );
        assert!(
            parts["slot_hashes"]
                .as_str()
                .unwrap()
                .contains("slot_hashes.add(self.parent_slot, self.parent_hash)")
        );
        assert!(
            parts["scope"]
                .as_str()
                .unwrap()
                .contains("positional lead only")
        );
        assert_eq!(v["evidence"]["request"], before);
    }

    #[test]
    fn instruction_references_ignore_unrelated_or_incomplete_evidence() {
        let v = mismatch_prompt(json!("ProgramFailedToComplete"));
        let replay = &v["evidence"]["request"];
        for (path, value) in [
            ("/state", json!("running")),
            ("/production", json!(true)),
            ("/epoch", json!(211)),
            ("/original", json!("elsewhere")),
            ("/diagnostic/execution_mismatch/expected", json!("Error")),
            (
                "/diagnostic/execution_mismatch/actual/Error/InstructionError/instruction_index",
                json!(256),
            ),
            (
                "/diagnostic/execution_mismatch/actual/Error/InstructionError/error",
                json!("other"),
            ),
        ] {
            let mut wrong = replay.clone();
            *wrong["diagnostic_replay"].pointer_mut(path).unwrap() = value;
            assert!(instruction_context(&wrong, &mut |_, _| unreachable!()).is_none());
        }
        for (cycle, focus) in [(1, Focus::Replay), (2, Focus::Reader), (2, Focus::Guard)] {
            let mut other = v.clone();
            other["evidence"]["request"]["cycle"] = json!(cycle);
            supplement(&mut other, focus, |rev, file| {
                assert!(!file.contains("solana-bpf-loader"));
                checkout(rev, file)
            });
        }
    }

    #[test]
    fn partial_or_oversized_instruction_context_never_replaces_earlier_evidence() {
        let v = mismatch_prompt(json!("ProgramFailedToComplete"));
        let mut base = v.clone();
        supplement(&mut base, Focus::Replay, |rev, path| {
            ensure!(!path.contains("solana-bpf-loader"), "unavailable");
            checkout(rev, path)
        });
        let build = &base["read_only_references"]["ordered_build"];
        assert!(build["comparison"].is_object());
        assert!(build.get("instruction_context").is_none());
        let mut unsafe_ref = v.clone();
        supplement(&mut unsafe_ref, Focus::Replay, |rev, path| {
            Ok(checkout(rev, path)?.replace(
                "impl Executor for BpfExecutor {",
                "impl Executor for BpfExecutor { authorization:",
            ))
        });
        assert_eq!(unsafe_ref, base);
        let mut tight = v;
        tight["source_excerpt"] = json!("x".repeat(240 * 1024 - base.to_string().len()));
        supplement(&mut tight, Focus::Replay, checkout);
        assert_eq!(tight["read_only_references"], base["read_only_references"]);
        assert!(input::allowed(&tight.to_string()));
    }

    #[test]
    fn follow_up_shows_batch_and_wave_boundaries_only_for_matching_focus() {
        for cycle in [1, 2] {
            for focus in [
                Focus::Replay,
                Focus::Exchange,
                Focus::Response,
                Focus::Guard,
            ] {
                let mut v = prompt();
                v["evidence"]["request"]["cycle"] = json!(cycle);
                supplement(&mut v, focus, checkout);
                let build = &v["read_only_references"]["ordered_build"];
                let batch = &build["batches"];
                let writes = &build["attribution"];
                assert_eq!(
                    batch.is_object(),
                    cycle > 1 && matches!(focus, Focus::Replay | Focus::Exchange)
                );
                assert_eq!(writes.is_object(), cycle > 1 && focus == Focus::Response);
                assert_eq!(build["recorder"].is_object(), writes.is_object());
                if batch.is_object() {
                    for (field, marker) in [
                        ("limits", "32 * 1024 * 1024"),
                        ("encode", "saturating_add(8)"),
                        ("partition", "crosses_checkpoint"),
                        ("checkpoint", "state.current_slot != slot"),
                        ("request", "validate_request_frame_size(&body)?"),
                        ("validate", "bincode::serialized_size(body)"),
                        ("wire", "ProcessEntries(Vec<EntryRequest>)"),
                    ] {
                        assert!(batch[field].as_str().unwrap().contains(marker), "{field}");
                    }
                    let src = checkout(NODE, "jetstreamer-node/src/historical_replay.rs").unwrap();
                    let start = src.find("fn process_ready_batch(").unwrap();
                    let end = src[start..]
                        .find("pub(crate) fn verify_latest_bank(")
                        .unwrap();
                    let parts: Vec<String> =
                        serde_json::from_value(batch["dispatch_parts"].clone()).unwrap();
                    assert_eq!(parts.concat(), src[start..start + end]);
                    assert!(parts.iter().all(|p| p.len() <= 8192));
                }
                if writes.is_object() {
                    for (field, marker) in [
                        ("emit", "write.transaction_signature"),
                        ("notify", "TRANSACTION_CURSOR.lock()"),
                        ("update", "recorder.record_owned_update("),
                        ("record", "state.route_update("),
                        ("commit", "state.emit_complete_below("),
                        ("route", "assembly.post_orphans.push(update)"),
                    ] {
                        assert!(
                            build["recorder"][field].as_str().unwrap().contains(marker),
                            "{field}"
                        );
                    }
                    for (field, marker) in [
                        ("waves", "fn writable_key_attribution("),
                        ("prepare", "self.demote_program_write_locks()"),
                        ("demotion", "feature_set::demote_program_write_locks"),
                        ("locks", "get_account_keys_by_lock_type"),
                        ("conflict", "TransactionError::AccountInUse"),
                    ] {
                        assert!(writes[field].as_str().unwrap().contains(marker), "{field}");
                    }
                }
                assert!(input::allowed(&v.to_string()));
                assert_eq!(v["source_excerpt"], "editable");
            }
        }
    }

    #[test]
    fn follow_up_traces_entry_sizes_checkpoint_refresh_and_archive_close() {
        for cycle in [1, 2] {
            for focus in [
                Focus::Reader,
                Focus::Replay,
                Focus::Response,
                Focus::Exchange,
                Focus::Guard,
            ] {
                let mut v = prompt();
                v["evidence"]["request"]["cycle"] = json!(cycle);
                supplement(&mut v, focus, checkout);
                let build = &v["read_only_references"]["ordered_build"];
                let entry = &build["entry_assembly"];
                let finish = &build["finalization"];
                let slots = &build["slot_emission"];
                assert_eq!(
                    entry.is_object(),
                    cycle > 1 && matches!(focus, Focus::Reader | Focus::Replay)
                );
                assert_eq!(finish.is_object(), cycle > 1 && focus == Focus::Replay);
                assert_eq!(
                    slots.is_object(),
                    cycle > 1 && matches!(focus, Focus::Response | Focus::Replay)
                );
                if entry.is_object() {
                    for (key, expected) in [
                        ("source", "entry.transactions.len()"),
                        ("notify", "entry.num_transactions as usize"),
                        ("buffer", "entry.start_index.max(processed_tx)"),
                        ("buffer", "tx_count: effective_count"),
                        ("select", "self.process_ready_entries_batched(entries)"),
                        ("legacy", "bincode::serialize(&legacy)"),
                        ("legacy", "encoded.len() > protocol::MAX_FRAME_BYTES"),
                    ] {
                        assert!(entry[key].as_str().unwrap().contains(expected), "{key}");
                    }
                }
                if finish.is_object() {
                    let mut sequence = finish["shutdown"].as_str().unwrap();
                    for step in [
                        "ready_entry_drain::close(",
                        "scheduler.verify_complete(",
                        "replay_executor.verify_latest_bank()?",
                        "replay_executor.freeze_latest_bank()?",
                        "replay_executor.historical_evidence()?",
                        "horizon::finish_checkpoint_segment(",
                        "horizon::finish()?",
                    ] {
                        sequence = sequence.split_once(step).unwrap().1;
                    }
                    assert_eq!(
                        finish["bank"]
                            .as_str()
                            .unwrap()
                            .matches("self.checkpoint_current(slot)")
                            .count(),
                        2
                    );
                    assert!(
                        finish["refresh"]
                            .as_str()
                            .unwrap()
                            .contains("last_checkpoint_slot != Some(slot)")
                    );
                    assert!(
                        finish["assemble"]
                            .as_str()
                            .unwrap()
                            .contains("terminal.slot != current_slot")
                    );
                }
                if slots.is_object() {
                    let file = checkout(NODE, "jetstreamer-node/src/horizon.rs").unwrap();
                    let start = file.find("fn emit_slot(").unwrap();
                    let end = file[start..].find("\n}\n\n#[cfg(test)]").unwrap();
                    let parts: Vec<String> =
                        serde_json::from_value(slots["emit_parts"].clone()).unwrap();
                    assert_eq!(parts.concat(), file[start..start + end]);
                    assert!(parts.iter().all(|s| s.len() <= 8192));
                    assert!(
                        slots["flush"]
                            .as_str()
                            .unwrap()
                            .contains("self.emit_slot(slot, assembly)")
                    );
                    assert!(
                        slots["finish"]
                            .as_str()
                            .unwrap()
                            .contains("failed to sync archive directory")
                    );
                }
                assert!(input::allowed(&v.to_string()));
            }
        }
    }

    #[test]
    fn closed_queue_exposes_both_ends_and_error_precedence_only_on_follow_up() {
        for (run, line) in [
            (
                "diagnostic_replay",
                "error: [redacted] entry [redacted] closed: [redacted] on a [redacted]",
            ),
            (
                "incident",
                "error: ready entry channel closed: sending on a disconnected channel",
            ),
        ] {
            for (focus, cycle, expected) in [
                (Focus::Replay, 1, false),
                (Focus::Reader, 2, false),
                (Focus::Guard, 2, true),
                (Focus::Replay, 2, true),
                (Focus::Response, 2, true),
            ] {
                let mut v = prompt();
                let request = &mut v["evidence"]["request"];
                request["cycle"] = json!(cycle);
                request[run]["diagnostic"]["stderr_excerpt"] = json!(line);
                let original = v.clone();
                supplement(&mut v, focus, checkout);
                let build = &v["read_only_references"]["ordered_build"];
                let queue = &build["ready_queue"];
                assert_eq!(queue.is_object(), expected);
                assert_eq!(v["evidence"], original["evidence"]);
                assert!(input::allowed(&v.to_string()));
                if expected {
                    for (field, text) in [
                        ("record", "if guard.is_none()"),
                        ("notify", "send_ready_entries("),
                        ("send", "failure.record("),
                        ("receive", "ready_failure.error_message()"),
                        ("drain", "process(entries)?"),
                        ("drain", "consumer panicked before verified drainage"),
                        ("shutdown", "ready_entry_drain::close("),
                        ("shutdown", "verifier.error_summary()"),
                        ("shutdown", "failure.error_message()"),
                    ] {
                        assert!(queue[field].as_str().unwrap().contains(text), "{field}");
                    }
                }
            }
        }
    }

    #[test]
    fn queue_sources_are_atomic_and_last_in_the_budget() {
        let mut v = prompt();
        v["evidence"]["request"]["cycle"] = json!(2);
        assert!(!queue_clue(&v["evidence"]["request"]));
        v["evidence"]["request"]["incident"]["diagnostic"]["stderr_excerpt"] =
            json!("error: ready entry channel closed: sending on a disconnected channel");
        let mut base = v.clone();
        supplement(&mut base, Focus::Replay, |revision, path| {
            ensure!(!path.ends_with("ready_entry_drain.rs"), "missing");
            checkout(revision, path)
        });
        let build = &base["read_only_references"]["ordered_build"];
        assert!(build.get("ready_queue").is_none());
        assert!(build["finalization"].is_object());
        for (from, to) in [
            ("fn send_ready_entries(", "absent"),
            ("process(entries)?", "authorization:"),
            ("impl ReplayFailure {", "absent"),
        ] {
            assert!(
                ready_queue(&mut |revision, path| {
                    assert_eq!(revision, NODE);
                    Ok(checkout(revision, path)?.replace(from, to))
                })
                .is_none()
            );
        }
        v["source_excerpt"] = json!("x".repeat(240 * 1024 - base.to_string().len()));
        supplement(&mut v, Focus::Replay, checkout);
        assert_eq!(v["read_only_references"], base["read_only_references"]);
        assert!(input::allowed(&v.to_string()));
    }

    #[test]
    fn bounded_follow_up_keeps_prior_evidence_when_extensions_do_not_fit() {
        let mut v = prompt();
        v["evidence"]["request"]["cycle"] = json!(2);
        let mut base = v.clone();
        supplement(&mut base, Focus::Replay, |rev, file| {
            Ok(checkout(rev, file)?
                .replace("pub fn encode_legacy_transaction(", "absent")
                .replace("fn assemble_evidence(", "absent")
                .replace("fn emit_slot(", "absent"))
        });
        let old = &base["read_only_references"];
        assert!(old["ordered_build"]["batches"].is_object());
        for key in ["entry_assembly", "finalization", "slot_emission"] {
            assert!(old["ordered_build"].get(key).is_none());
        }
        v["source_excerpt"] = json!("x".repeat(240 * 1024 - base.to_string().len()));
        supplement(&mut v, Focus::Replay, checkout);
        assert_eq!(&v["read_only_references"], old);
        assert!(input::allowed(&v.to_string()));
    }

    #[test]
    fn incomplete_source_groups_do_not_displace_existing_evidence() {
        for (focus, group, path, from, to) in [
            (
                Focus::Reader,
                "entry_assembly",
                "main.rs",
                "tx_count: effective_count",
                "authorization:",
            ),
            (
                Focus::Replay,
                "finalization",
                "main.rs",
                "let _ = progress_handle.join();",
                "absent",
            ),
            (
                Focus::Response,
                "slot_emission",
                "horizon.rs",
                "preserve_initial_poh_anchor(",
                "authorization:",
            ),
            (
                Focus::Replay,
                "slot_emission",
                "horizon.rs",
                "for (tx_index, committed)",
                "absent",
            ),
            (
                Focus::Replay,
                "batches",
                "historical_replay.rs",
                "HistoricalEntryStreamItem::End {",
                "absent",
            ),
            (
                Focus::Exchange,
                "batches",
                "historical.rs",
                "fn validate_account_write(",
                "absent",
            ),
            (
                Focus::Replay,
                "batches",
                "protocol-schema/src/lib.rs",
                "pub struct Request {",
                "pub struct Other {",
            ),
            (
                Focus::Response,
                "recorder",
                "horizon.rs",
                "fn record_owned_update(",
                "absent",
            ),
            (
                Focus::Response,
                "attribution",
                "accounts.rs",
                "fn lock_account(",
                "absent",
            ),
            (
                Focus::Response,
                "attribution",
                "bank.rs",
                "pub fn prepare_batch<",
                "pub fn prepare_batch< authorization:",
            ),
        ] {
            let mut v = prompt();
            v["evidence"]["request"]["cycle"] = json!(2);
            supplement(&mut v, focus, |rev, file| {
                let text = checkout(rev, file)?;
                if file.ends_with(path) && (!file.contains("protocol-schema/") || rev == WORKER) {
                    assert!(text.contains(from));
                    Ok(text.replace(from, to))
                } else {
                    Ok(text)
                }
            });
            let build = &v["read_only_references"]["ordered_build"];
            assert!(build.get(group).is_none(), "{path}");
            assert_eq!(build["node_revision"], NODE);
            assert!(input::allowed(&v.to_string()));
        }
    }

    #[test]
    fn comparison_is_for_follow_up_decisions_only() {
        for cycle in [1, 2] {
            for focus in [Focus::Replay, Focus::Response, Focus::Reader, Focus::Guard] {
                let mut v = prompt();
                v["evidence"]["request"]["turn"] = json!(15);
                v["evidence"]["request"]["cycle"] = json!(cycle);
                supplement(&mut v, focus, |revision, path| {
                    if !path.contains("protocol-schema/") {
                        assert_eq!(
                            revision,
                            if path.starts_with("historical-runtime/") {
                                WORKER
                            } else {
                                NODE
                            }
                        );
                    }
                    checkout(revision, path)
                });
                let pair = &v["read_only_references"]["ordered_build"]["comparison"];
                assert_eq!(v["source_excerpt"], "editable");
                assert_eq!(v["target"], "current");
                assert!(input::allowed(&v.to_string()));
                if cycle == 1 || focus == Focus::Guard {
                    assert!(pair.is_null());
                    continue;
                }
                if focus == Focus::Reader {
                    for (key, expected) in [
                        ("reader_fragments", "Missing CID:"),
                        ("reader_fragments", "Expected DataFrame, got"),
                        ("reader_hash", "data hash mismatch:"),
                        ("reader_source", "!reassembled_metadata.is_empty()"),
                        ("reader_frame", "decompressed.as_slice()"),
                        ("reader_decode", "metadata.pre_balances.is_empty()"),
                        (
                            "reader_decode",
                            "OldFaithfulMetaEncoding::Protobuf => decode_protobuf",
                        ),
                    ] {
                        assert!(pair[key].as_str().unwrap().contains(expected), "{key}");
                    }
                    assert!(pair["worker_commit"].is_null());
                    continue;
                }
                assert!(
                    pair["worker_commit"]
                        .as_str()
                        .unwrap()
                        .contains(".map(normalize_transaction_error)")
                );
                if focus == Focus::Replay {
                    for (key, expected) in [
                        ("node_errors", "Old::Custom(*code)"),
                        ("worker_errors", "WireInstructionError::Custom(code)"),
                        ("shared_errors", "instruction_index: u8"),
                        ("node_verification", "actual.error != expected_error"),
                    ] {
                        assert!(pair[key].as_str().unwrap().contains(expected), "{key}");
                    }
                    assert!(pair["worker_drain"].is_null());
                } else {
                    for (key, expected) in [
                        ("worker_advance", "self.freeze_root_and_drain()?"),
                        ("worker_drain", "self.write_cursor = next;"),
                        ("worker_write", "write_version: write.write_version"),
                        ("worker_storage", "writes.sort_unstable_by_key"),
                        ("node_writes", "advanced && actual == previous_slot"),
                    ] {
                        assert!(pair[key].as_str().unwrap().contains(expected), "{key}");
                    }
                    assert!(pair["node_errors"].is_null());
                }
            }
        }
    }

    #[test]
    fn incomplete_or_unsafe_source_cannot_supply_a_comparison() {
        for (focus, target, from, to) in [
            (Focus::Reader, "node.rs", "Missing CID:", "authorization:"),
            (
                Focus::Reader,
                "firehose.rs",
                "fn decode_transaction_status_meta_from_frame(",
                "absent",
            ),
            (
                Focus::Replay,
                "protocol-schema/src/lib.rs",
                "Custom(u32)",
                "Custom(u64)",
            ),
            (
                Focus::Replay,
                "worker/src/runtime.rs",
                "WireInstructionError::Custom(code)",
                "authorization:",
            ),
            (
                Focus::Response,
                "accounts_db.rs",
                "pub fn ordered_account_writes_since(",
                "absent",
            ),
        ] {
            let result = comparison(focus, &mut |revision, path| {
                let text = checkout(revision, path)?;
                let source = if focus == Focus::Reader { NODE } else { WORKER };
                if revision == source && path.ends_with(target) {
                    assert!(text.contains(from));
                    return Ok(text.replace(from, to));
                }
                Ok(text)
            });
            assert!(result.is_none());
        }
        let mut v = prompt();
        v["evidence"]["request"]["cycle"] = json!(2);
        let mut base = v.clone();
        supplement(&mut base, Focus::Response, |rev, path| {
            if path.ends_with("accounts_db.rs") {
                bail!("no storage history")
            }
            checkout(rev, path)
        });
        assert!(base["read_only_references"]["ordered_build"]["detail"]["entry_end"].is_string());
        // Budget only for the pre-existing detail, attribution and recorder.
        // Including the slot group here would inflate the original budget.
        let groups = base["read_only_references"]["ordered_build"]
            .as_object_mut()
            .unwrap();
        assert!(groups.remove("slot_emission").is_some());
        assert!(!groups.contains_key("comparison"));
        v["source_excerpt"] = json!("x".repeat(240 * 1024 - base.to_string().len()));
        supplement(&mut v, Focus::Response, checkout);
        assert_eq!(v["read_only_references"], base["read_only_references"]);
    }

    #[test]
    fn extras_yield_to_the_original_prompt_at_the_input_limit() {
        let mut v = prompt();
        let load = |_: &str, path: &str| -> Result<String> {
            if path.ends_with("canonical_missing_status.rs") {
                return Ok(format!(
                    "const AUDIT_SLOT_START: {}\n#[derive(",
                    "x".repeat(4096)
                ));
            }
            bail!("not present")
        };
        let mut base = v.clone();
        supplement(&mut base, Focus::Reader, |_, _| bail!("missing"));
        let remaining = 240 * 1024 - base.to_string().len();
        v["source_excerpt"] = json!("x".repeat(remaining));
        supplement(&mut v, Focus::Reader, load);
        assert!(input::allowed(&v.to_string()));
        assert_eq!(v["read_only_references"], base["read_only_references"]);
    }

    #[test]
    fn absent_history_and_oversized_or_unsafe_references_do_not_block_repair() {
        let mut v = prompt();
        supplement(&mut v, Focus::Exchange, |rev, _| {
            if rev == NODE {
                bail!("missing object")
            }
            Ok("fn main() { authorization: }\nfn write_worker_response<".into())
        });
        assert!(!v.to_string().contains("authorization"));
        let b = &v["read_only_references"]["ordered_build"];
        assert!(b["spawn"].is_null() && b["worker_loop"].is_null());
        assert_eq!(b["worker_revision"], WORKER);
        let mut v = prompt();
        let remaining = 240 * 1024 - v.to_string().len();
        v["source_excerpt"] = json!("x".repeat(remaining));
        let before = v.clone();
        supplement(&mut v, Focus::Replay, |_, _| bail!("unavailable"));
        assert!(input::allowed(&v.to_string()));
        assert_eq!(v, before);
    }
}
