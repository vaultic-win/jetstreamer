use super::super::tests::checkout;
use super::*;

fn request() -> Value {
    let images = json!({"parent_sha256":TRACE_IMAGE,"worker_sha256":crate::engine::STORE8_SHA});
    json!({"target":"existing","source_excerpt":"editable","read_only_references":{},
        "evidence":{"request":{"epoch":232,"cycle":2,
        "runtime_selection":{"runtime":"solana-v1.6.20"},
        "incident":{"epoch":232,"parent_sha256":TRACE_IMAGE,"worker_sha256":crate::engine::STORE8_SHA,
          "trace_source_revision":TRACE_NODE,"base_parent_sha256":NODE_IMAGE},
        "replay_inputs":{"original":images,"diagnostic":images,"same_worker":true}}}})
}

#[test]
fn ordered_result_path_includes_the_callback_and_signature_check() {
    for focus in [
        Focus::Response,
        Focus::Exchange,
        Focus::Replay,
        Focus::Worker16,
    ] {
        let mut v = request();
        supplement(&mut v, focus, checkout);
        let info = &v["read_only_references"]["ordered_build"];
        assert_eq!(info["node_revision"], TRACE_NODE);
        assert_eq!(
            info["worker_revision"],
            "16f18d80cf72c0e932e989df39ddb2232932850d"
        );
        assert_eq!(info["worker_sha256"], crate::engine::STORE8_SHA);
        assert_ne!(info["worker_seal_sha256"], WORKER_SEAL);
        let q = &info["outcomes"];
        assert!(
            q["worker_commit"]
                .as_str()
                .unwrap()
                .contains("results.execution_results")
        );
        assert!(q["worker_chunks"].as_str().unwrap().contains("Outcomes"));
        assert!(
            q["normalize"]
                .as_str()
                .unwrap()
                .contains("error: outcome.error")
        );
        for (key, role, start, end) in [
            (
                "stream",
                Focus::Response,
                "fn process_entry_stream<F>(",
                "pub fn freeze_checkpoint(",
            ),
            (
                "callback",
                Focus::Replay,
                "fn process_ready_batch(",
                "pub(crate) fn verify_latest_bank(",
            ),
        ] {
            let parts: Vec<String> = serde_json::from_value(q[key].clone()).unwrap();
            let src = checkout(TRACE_NODE, role.source().0).unwrap();
            let tail = &src[src.find(start).unwrap()..];
            assert_eq!(parts.concat(), tail.split_once(end).unwrap().0);
            assert!(parts.iter().all(|s| s.len() <= 8192));
        }
        let verify = q["verify"].as_str().unwrap();
        assert!(
            verify.contains("entry.start_index + offset") && verify.contains("actual.signature")
        );
        assert!(input::allowed(&v.to_string()));
        assert_eq!(v["evidence"], request()["evidence"]);
        assert_eq!(v["source_excerpt"], "editable");
    }
}

#[test]
fn only_matching_stock_images_can_select_historical_blobs() {
    for path in [
        "/epoch",
        "/runtime_selection/runtime",
        "/incident/epoch",
        "/incident/worker_sha256",
        "/incident/parent_sha256",
        "/incident/base_parent_sha256",
        "/incident/trace_source_revision",
        "/incident/reader_sha256",
        "/incident/exhausted",
        "/replay_inputs/same_worker",
        "/replay_inputs/original/parent_sha256",
        "/replay_inputs/diagnostic/parent_sha256",
        "/replay_inputs/original/worker_sha256",
        "/replay_inputs/diagnostic/worker_sha256",
    ] {
        let mut v = request();
        let r = &mut v["evidence"]["request"];
        r["incident"]["reader_sha256"] = Value::Null;
        r["incident"]["exhausted"] = Value::Null;
        *r.pointer_mut(path).unwrap() = json!("foreign");
        supplement(&mut v, Focus::Replay, |_, _| unreachable!("{path}"));
        assert!(v["read_only_references"]["ordered_build"].is_null());
    }
    let mut v = request();
    v["evidence"]["request"]["replay_inputs"] = Value::Null;
    v["evidence"]["request"]["diagnostic_replay"] = json!({"state":"failed"});
    supplement(&mut v, Focus::Response, |_, _| unreachable!());
    for focus in [
        Focus::Delivery,
        Focus::Worker18,
        Focus::BankHash18,
        Focus::Reader,
    ] {
        supplement(&mut request(), focus, |_, _| unreachable!());
    }
}

#[test]
fn original_and_trace_select_their_own_node_and_the_same_worker() {
    for node in [NODE, TRACE_NODE] {
        let mut v = request();
        if node == NODE {
            let r = &mut v["evidence"]["request"];
            r["incident"]["parent_sha256"] = json!(NODE_IMAGE);
            r["incident"]["base_parent_sha256"] = Value::Null;
            r["incident"]["trace_source_revision"] = Value::Null;
            r["replay_inputs"] = Value::Null;
        }
        supplement(&mut v, Focus::Exchange, |rev, path| {
            if path.starts_with("jetstreamer-node/") {
                assert_eq!(rev, node)
            } else if path.starts_with("historical-runtime/v1_6_20/") {
                assert_eq!(rev, REVISION)
            } else {
                assert_eq!(path, "historical-runtime/protocol-schema/src/lib.rs");
                assert!(rev == REVISION || rev == node)
            }
            checkout(rev, path)
        });
        let info = &v["read_only_references"]["ordered_build"];
        assert_eq!(info["node_revision"], node);
        assert_eq!(info["node_seal_sha256"].is_string(), node == NODE);
        assert_eq!(info["trace_node_sha256"].is_string(), node == TRACE_NODE);
        assert_eq!(info["worker_seal_sha256"], SEAL);
    }
}

#[test]
fn bank_questions_show_only_the_stock_transition_and_hashes() {
    for focus in [
        Focus::Transition16,
        Focus::SlotHashes16,
        Focus::BankHash16,
        Focus::Freeze16,
    ] {
        let mut v = request();
        supplement(&mut v, focus, |rev, path| {
            assert_eq!(rev, REVISION);
            assert!(path.starts_with("historical-runtime/v1_6_20/"));
            checkout(rev, path)
        });
        let info = &v["read_only_references"]["ordered_build"];
        let b = &info["bank"];
        for (k, needle) in [
            ("advance", "freeze_root_and_drain"),
            ("freeze", "self.hash_internal_state()"),
            ("child", "update_slot_hashes"),
            ("slot_hashes", "parent_hash"),
            ("bank_hash", "accounts_delta_hash"),
        ] {
            assert!(b[k].as_str().is_some_and(|s| s.contains(needle)), "{k}");
        }
        assert!(info.get("outcomes").is_none());
        assert!(input::allowed(&v.to_string()));
    }
}

#[test]
fn preserve_evidence_when_the_group_is_incomplete_unsafe_or_too_large() {
    for fault in 0..5 {
        let mut v = request();
        if fault == 4 {
            v["evidence"]["history"] = json!("h".repeat(230 * 1024));
        }
        let original = v.clone();
        supplement(&mut v, Focus::Replay, |rev, path| {
            let mut src = checkout(rev, path)?;
            if fault == 0 && path.ends_with("runtime.rs") {
                bail!("unavailable");
            }
            if fault == 1 && path.ends_with("protocol-schema/src/lib.rs") && rev == REVISION {
                src.push(' ');
            }
            if fault == 2 {
                src = src.replace("fn normalize_outcomes(", "fn other(");
            }
            if fault == 3 {
                src = src.replace("entry.start_index + offset", "authorization:");
            }
            Ok(src)
        });
        assert!(v == original, "fault {fault}");
    }
}
