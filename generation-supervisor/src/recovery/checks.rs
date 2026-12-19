//! Independent checks run by the controller. No generated code is executed.
//! A matching source check closes only the defect it names, never an epoch.
use super::{V, agent, json, sha};
use anyhow::{Result, ensure};

pub(super) const WRITER: &str = "513abf795ea04adcea247bbd570c491f1769b8fae0cce5f062c50734e73df640";
const SEALER: &str = "jetstreamer-utils/src/seal_deployment_bin.rs";
const READER: &str = "0ec25f2f7516aa52ea77a80c4a5f67d6b87cee19c24ec721342d76ca64c32b8e";
const ACCOUNTS: &str = "historical-runtime/v1_6_20/vendor/solana-runtime-1.6.20/src/accounts.rs";
const ACCOUNTS_HASH: &str = "5bd873faf65b08a90a2f81658cebf423d8039c7f2dc6ae6e49669326b1700b5e";
pub(super) const STORE_ORIGINAL: &str =
    "8ce798aa865ee843a5cd14ea456910fded08ada6329b85e4b9785d0d7994af2b";
const STORE_REVIEWED: &str = "f9c5e66fdb2d8a0ab869be4dc292105138fabc380acdf99512702c1285a02c85";
const STORE_TEST: &str = "fn unchanged_executable_is_a_physical_write_under_stock_policy() {";
const NEXT_TEST: &str = "#[test]\nfn vote_binds_parent_bank_not_poh_or_synthetic_sibling()";

fn store_contract(accounts: &str) -> Result<V> {
    ensure!(sha(accounts) == ACCOUNTS_HASH && accounts.contains(
        "fix_recent_blockhashes_sysvar_delay: bool,\n        demote_sysvar_write_locks: bool,\n        merge_nonce_error_into_system_error: bool,"
    ) && accounts.contains("if message.is_writable(i, demote_sysvar_write_locks)"),
        "unrecognized historical write predicate");
    Ok(json!({"accounts_sha256":ACCOUNTS_HASH,
        "trailing_flags":["fix_recent_blockhashes_sysvar_delay","demote_sysvar_write_locks","merge_nonce_error_into_system_error"],
        "expected_inactive_writes":11,"expected_active_writes":[10,10,9],
        "native_executed":false,"divergence_resolved":false}))
}

// Reproduce the reviewed edit independently of the proposed text. The helper
// creates fresh accounts for each branch. Only the middle flag is demotion.
fn reviewed_store(original: &str) -> Option<String> {
    if sha(original) != STORE_ORIGINAL {
        return None;
    }
    let (prefix, rest) = original.split_once(STORE_TEST)?;
    let (body, suffix) = rest.split_once(NEXT_TEST)?;
    let mut body = body.to_owned();
    for (before, after) in [
        ("true, true, true,", "true, active, true,"),
        (
            "let expected = if CANDIDATE { 9 } else { 10 };",
            "let demote_token = active && CANDIDATE;
    let expected = match (active, CANDIDATE) {
        (false, _) => 11,
        (true, false) => 10,
        (true, true) => 9,
    };",
        ),
        (
            "if !CANDIDATE {\n        expected_keys.push(8);",
            "if !demote_token {
        expected_keys.push(8);
    }
    if !active {
        expected_keys.push(9);",
        ),
        (
            "if CANDIDATE {\n        leaves.push",
            "if demote_token {\n        leaves.push",
        ),
        ("    println!(", "    if active {\n        println!("),
        (
            "CANDIDATE, after - before, measured, inverse, nominal);",
            "    CANDIDATE, after - before, measured, inverse, nominal);\n    }",
        ),
    ] {
        if body.matches(before).count() != 1 {
            return None;
        }
        body = body.replacen(before, after, 1);
    }
    let expected = format!(
        "{prefix}{STORE_TEST}
    check_synthetic_store(true);
    check_synthetic_store(false);
}}

fn check_synthetic_store(active: bool) {{{body}{NEXT_TEST}{suffix}"
    );
    (sha(&expected) == STORE_REVIEWED).then_some(expected)
}

fn store_proposal(original: &str, candidate: &str) -> bool {
    reviewed_store(original).as_deref() == Some(candidate)
}

fn mode_contract(writer: &str, reader: &str) -> Result<V> {
    ensure!(
        sha(writer) == WRITER && sha(reader) == READER,
        "unknown plan or receipt writer"
    );
    ensure!(
        writer.contains("sha256=binary['sha256'],mode=0o555)")
            && writer.contains("(C['WORKER'],'0555',binary['sha256'])")
            && reader.contains("mode: u32,")
            && reader.contains("mode: String,")
            && reader.contains(r#"mode: format!("{:04o}", member.mode)"#),
        "inconsistent plan types"
    );
    let plan_mode = serde_json::from_value::<u32>(json!(0o555_u32))?;
    let receipt_mode = format!("{plan_mode:04o}");
    ensure!(
        plan_mode == 365
            && receipt_mode == "0555"
            && serde_json::from_value::<u32>(json!(receipt_mode)).is_err()
            && serde_json::from_value::<String>(json!(plan_mode)).is_err(),
        "plan and receipt are distinct"
    );
    Ok(
        json!({"defect":"worker_handback_mode","plan_mode":plan_mode,"receipt_mode":receipt_mode,
        "writer_sha256":WRITER,"sealer_source_sha256":READER,"replay_authorized":false,
        "deployed":false,"publication_authorized":false,"divergence_resolved":false}),
    )
}

pub(super) fn checked_source(cfg: &agent::Config, n: u64, observations: &V) -> Result<Option<V>> {
    if n != 230 || observations["facts"]["handback"]["plan_mode_observed"] != "0555" {
        return Ok(None);
    }
    let writer = cfg.blob(agent::source(n).unwrap().0)?;
    if sha(&writer) != WRITER {
        return Ok(None);
    }
    let mut proof = mode_contract(&writer, &cfg.blob(SEALER)?)?;
    proof["store_contract"] = store_contract(&cfg.blob(ACCOUNTS)?)?;
    proof["revision"] = json!(cfg.revision);
    Ok(Some(proof))
}

pub(super) fn denies_change(path: &str, original: &str, candidate: &str) -> bool {
    if path == super::checkpoint::CAP_PATH {
        return true;
    }
    if agent::target(230, true).is_some_and(|(test, _)| path == test) {
        return !store_proposal(original, candidate);
    }
    // The checksum was never moved during rollback. Disallow the well-typed
    // but unsafe substitution of the archive's rename exception for it.
    if path == "jetstreamer-node/src/cohort_publication.rs" {
        let check = "require_namespace_identity(&checksum_path, Some(receipt_checksum_identity))?";
        return original.contains(check)
            && (!candidate.contains(check)
                || candidate.contains("require_namespace_identity_across_rename(&checksum_path,"));
    }
    false
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::recovery::handback;
    use std::{fs, path::Path};
    #[test]
    fn cap_evidence_is_read_only() {
        let path = agent::source(264).unwrap().0;
        assert!(denies_change(path, "{}", r#"{"admission_issued":true}"#));
    }
    #[test]
    fn old_plan_is_evidence_only_and_cannot_be_replaced() -> Result<()> {
        let mut plan = json!({"schema":"jetstreamer-sealed-deployment-plan-v1",
          "destination":"/var/lib/jetstreamer/horizon230-99695961-stock-worker-v1066-dec13-v4/worker/retained",
          "members":[{"mode":"0555","name":"jetstreamer-historical-worker-v1-6-20",
            "source":"/var/lib/jetstreamer/horizon230-99695961-stock-worker-v1066-dec13-v4/worker/candidate.bin",
            "sha256":"8a9785d783717c87729882e66438333c174562ac310dd476b1c2ebd116e2819f"}]});
        let result = handback(&plan)?;
        assert_eq!(result["plan_mode_required"], 365);
        assert_eq!(result["receipt_mode_required"], "0555");
        assert_eq!(plan["members"][0]["mode"], "0555");
        plan["members"][0]["mode"] = json!(365);
        assert!(handback(&plan).is_err());
        let base = Path::new(env!("CARGO_MANIFEST_DIR")).join("..");
        let source = fs::read_to_string(base.join(agent::source(230).unwrap().0))?;
        let reader = fs::read_to_string(base.join(SEALER))?;
        let proof = mode_contract(&source, &reader)?;
        assert_eq!(proof["divergence_resolved"], false);
        assert_eq!(proof["replay_authorized"], false);
        assert!(mode_contract(&source.replace("mode=0o555", "mode='0555'"), &reader).is_err());
        Ok(())
    }
    #[test]
    fn diagnostic_varies_demotion_and_preserves_the_nonce_policy() -> Result<()> {
        let base = Path::new(env!("CARGO_MANIFEST_DIR")).join("..");
        let accounts = fs::read_to_string(base.join(ACCOUNTS))?;
        let contract = store_contract(&accounts)?;
        assert_eq!(contract["trailing_flags"][1], "demote_sysvar_write_locks");
        assert!(store_contract(&accounts.replace("demote_sysvar_write_locks", "other")).is_err());
        let path = agent::target(230, true).unwrap().0;
        let original = fs::read_to_string(base.join(path))?;
        assert_eq!(sha(&original), STORE_ORIGINAL);
        let proposal = reviewed_store(&original).expect("reviewed diagnostic");
        assert_eq!(sha(&proposal), STORE_REVIEWED);
        assert!(!denies_change(path, &original, &proposal));
        let edit = |text: &str| {
            let start = text.find(STORE_TEST).unwrap();
            let end = text.find(NEXT_TEST).unwrap();
            text[start..end].to_owned()
        };
        let mut answer = json!({"file":path,"source_sha256":STORE_ORIGINAL,"candidate_sha256":STORE_REVIEWED,
            "advice":{"summary":"test","next":"no execution","original":edit(&original),"replacement":edit(&proposal)}});
        assert!(agent::stored_diagnostic(&original, &answer)?);
        answer["file"] = json!("other/epoch230_99695961.rs");
        assert!(!agent::stored_diagnostic(&original, &answer)?);
        answer["file"] = json!(agent::LEGACY_DIAGNOSTIC);
        assert!(agent::stored_diagnostic(&original, &answer)?);
        answer["advice"]["replacement"] = json!(edit(&proposal).replace("11,", "9,"));
        assert!(!agent::stored_diagnostic(&original, &answer)?);
        assert!(denies_change(path, &original, &original));
        assert!(denies_change(path, &format!("{original} "), &proposal));
        for (a, b) in [
            ("true, active, true,", "true, true, active,"),
            ("true, active, true,", "active, true, true,"),
            ("check_synthetic_store(false);", ""),
            (
                "check_synthetic_store(true);",
                "check_synthetic_store(false);",
            ),
            (
                "let demote_token = active && CANDIDATE;",
                "let demote_token = active || CANDIDATE;",
            ),
            ("(false, _) => 11", "(false, _) => 10"),
            ("(true, false) => 10", "(true, false) => 9"),
            ("(true, true) => 9", "(true, true) => 10"),
            ("if !demote_token {", "if !CANDIDATE {"),
            ("expected_keys.push(9);", "expected_keys.push(8);"),
            ("expected_keys.push(10);", ""),
            ("if demote_token {", "if CANDIDATE {"),
            ("hash_account(PARENT,", "hash_account(PARENT-1,"),
            ("before + i as u64", "before"),
            ("after - before, expected as u64", "after, expected as u64"),
            ("leaves.retain(|(k, _)| *k != token);", "leaves.clear();"),
            (
                "if active {\n        println!",
                "if true {\n        println!",
            ),
            ("activation=true candidate=", "activation=false candidate="),
            ("assert_ne!(inverse, measured);", ""),
            (
                "assert_eq!(writes.len(), expected);",
                "return; // assert_eq!(writes.len(), expected);",
            ),
            ("fn vote_binds_parent", "fn other"),
        ] {
            let changed = proposal.replacen(a, b, 1);
            assert_ne!(changed, proposal, "missing mutation anchor {a}");
            assert!(denies_change(path, &original, &changed), "{a}");
        }
        Ok(())
    }
    #[test]
    fn checksum_rollback_exception_is_denied() {
        let path = "jetstreamer-node/src/cohort_publication.rs";
        let strict =
            "require_namespace_identity(&checksum_path, Some(receipt_checksum_identity))?;";
        let relaxed =
            "require_namespace_identity_across_rename(&checksum_path, receipt_checksum_identity)?;";
        assert!(denies_change(path, strict, relaxed));
        assert!(!denies_change(path, strict, strict));
    }
}
