//! Read-only historical source for a reviewed image pair. Neither the
//! incident nor the model chooses a Git revision, filename or excerpt.
use super::*;

// The node seal binds its image and parent-source.txt. The worker seal
// binds its image, qualification.json (exact_source) and source.SHA256SUMS.
// These identify deployment records, not a reproduction or a retry basis.
const NODE_IMAGE: &str = "71c4ab059f8b08a9ba0321f5f038db1acd4483c2c2da799bc9bcce89bc8e9471";
const WORKER_IMAGE: &str = "a09800fd088aaa3086387a2f0d1aba4b311ba1c92b1d0d1d84e2154e9a727e25";
const NODE_SEAL: &str = "3c5af751221b95ea0b535e090c373ddcb73a06f2e1d7783a8c7abade64c7df1c";
const WORKER_SEAL: &str = "388680eef161e5808d425011a0758c36ffdc2dc9ce3a57218ef74d1fab77ba03";
const NODE: &str = "88cfc82b7a2e9b9848d777ea616be3102278943f";
const WORKER: &str = "1dc5025454610bb141626a4e31b85e5ec7317445";

// Long functions must be complete, in source order, with each part
// independently bounded and screened. Never splice around a missing arm.
fn entry_stream(src: &str) -> Option<Vec<String>> {
    let markers = [
        "fn process_entry_stream<F>(",
        "ResponseBody::EntryProcessedChunk(chunk) => {",
        "protocol::EntryProcessedChunkBody::Writes(writes) => {",
        "protocol::EntryProcessedChunkBody::End {",
        "pub fn freeze_checkpoint(",
    ];
    let start = src.find(markers[0])?;
    let tail = &src[start..];
    let end = tail.find(markers[4])? + markers[4].len();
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
    } else if focus == Focus::Response {
        const PROTOCOL: &str = "historical-runtime/protocol-schema/src/lib.rs";
        if let Ok(src) = load(NODE, PROTOCOL)
            && load(WORKER, PROTOCOL).is_ok_and(|worker| worker == src)
        {
            data["shared_limits"] = json!(reference(
                &src,
                "pub const PROTOCOL_VERSION:",
                "pub const MAINNET_GENESIS_HASH:"
            ));
            data["shared_framing"] =
                json!(reference(&src, "pub fn write_frame<", "\n#[cfg(test)]"));
        }
    }
}

pub(super) fn supplement(
    prompt: &mut Value,
    focus: Focus,
    mut load: impl FnMut(&str, &str) -> Result<String>,
) {
    let request = &prompt["evidence"]["request"];
    let incident = &request["incident"];
    if focus == Focus::Delivery
        || request["runtime_selection"]["runtime"] != "solana-v1.8.11"
        || incident["parent_sha256"] != NODE_IMAGE
        || incident["worker_sha256"] != WORKER_IMAGE
    {
        return;
    }
    let mut extra = json!({});
    let mut build = json!({
        "node_revision":NODE, "node_seal_sha256":NODE_SEAL,
        "worker_revision":WORKER, "worker_seal_sha256":WORKER_SEAL,
        "scope":"Deployment sources for the ordered images only. Runtime selection describes the plan, not observed execution. Source alone cannot identify the failing branch. Only the current target can receive an edit."
    });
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
    // Never displace the original evidence, history or editable target.
    prompt["read_only_references"]["ordered_build"] = build;
    if !input::allowed(&prompt.to_string()) {
        prompt["read_only_references"]
            .as_object_mut()
            .unwrap()
            .remove("ordered_build");
        return;
    }
    if matches!(focus, Focus::Reader | Focus::Response) {
        detail(focus, &mut extra, load);
        if !extra.as_object().unwrap().is_empty() {
            prompt["read_only_references"]["ordered_build"]["detail"] = extra;
            if !input::allowed(&prompt.to_string()) {
                prompt["read_only_references"]["ordered_build"]
                    .as_object_mut()
                    .unwrap()
                    .remove("detail");
            }
        }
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
        let load = |_: &str, path: &str| -> Result<String> {
            Ok(fs::read_to_string(
                Path::new(env!("CARGO_MANIFEST_DIR")).join("..").join(path),
            )?)
        };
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
