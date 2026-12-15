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
