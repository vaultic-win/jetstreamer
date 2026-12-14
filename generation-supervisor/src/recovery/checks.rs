//! Independent checks run by the controller. No generated code is executed.
//! A matching source check closes only the defect it names, never an epoch.
use super::{V, agent, json, sha};
use anyhow::{Result, ensure};

const WRITER: &str = "513abf795ea04adcea247bbd570c491f1769b8fae0cce5f062c50734e73df640";
const SEALER: &str = "jetstreamer-utils/src/seal_deployment_bin.rs";
const READER: &str = "0ec25f2f7516aa52ea77a80c4a5f67d6b87cee19c24ec721342d76ca64c32b8e";
const ACCOUNTS: &str = "historical-runtime/v1_6_20/vendor/solana-runtime-1.6.20/src/accounts.rs";
const ACCOUNTS_HASH: &str = "5bd873faf65b08a90a2f81658cebf423d8039c7f2dc6ae6e49669326b1700b5e";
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

// All three feature arguments are bool. Rust syntax and even type checking
// cannot distinguish a nonce test from a demotion test. Restrict the proposal
// to the signed fixture's store case and keep the downstream one-line record.
fn store_proposal(original: &str, candidate: &str) -> bool {
    let Some((prefix, body)) = original.split_once(STORE_TEST) else {
        return false;
    };
    let Some((_, suffix)) = body.split_once(NEXT_TEST) else {
        return false;
    };
    let Some(body) = candidate
        .strip_prefix(prefix)
        .and_then(|s| s.strip_prefix(STORE_TEST))
        .and_then(|s| s.strip_suffix(suffix))
        .and_then(|s| s.strip_suffix(NEXT_TEST))
    else {
        return false;
    };
    let compact = body.split_whitespace().collect::<String>();
    let Some((_, args)) = compact.split_once("db.store_cached(") else {
        return false;
    };
    let Some((args, _)) = args.split_once(");") else {
        return false;
    };
    args.trim_end_matches(',').ends_with(",true,active,true")
        && compact.matches("store_cached(").count() == 1
        && compact.contains("check_synthetic_store(true);")
        && compact.contains("check_synthetic_store(false);")
        && compact.contains("fncheck_synthetic_store(active:bool)")
        && compact.contains("assert_eq!(writes.len(),expected);")
        && compact.contains("assert_eq!(after-before,expectedasu64);")
        && compact.contains("assert_ne!(inverse,measured);")
        && compact.contains("ifactive{println!(\"syntheticstoreactivation=true")
        && compact.matches("println!(").count() == 1
        && !compact.contains("#[")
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
        let proposal = original.replace(STORE_TEST,&format!("{STORE_TEST}\ncheck_synthetic_store(true);\ncheck_synthetic_store(false);\n}}\nfn check_synthetic_store(active: bool) {{"))
            .replace("true, true, true,", "true, active, true,")
            .replace("if CANDIDATE { 9 } else { 10 }","if !active { 11 } else if CANDIDATE { 9 } else { 10 }")
            .replace("if !CANDIDATE {\n        expected_keys.push(8);", "if !active || !CANDIDATE {\n        expected_keys.push(8);")
            .replace("expected_keys.push(10);", "if !active { expected_keys.push(9); } expected_keys.push(10);")
            .replace("if CANDIDATE {\n        leaves.push", "if active && CANDIDATE {\n        leaves.push")
            .replace("println!(\"synthetic", "if active { println!(\"synthetic")
            .replace("inverse, nominal);", "inverse, nominal); }");
        assert!(!denies_change(path, &original, &proposal));
        for (a, b) in [
            ("true, active, true,", "true, true, active,"),
            ("true, active, true,", "active, true, true,"),
            ("check_synthetic_store(false);", ""),
            ("if active { println!", "if true { println!"),
            ("assert_ne!(inverse, measured);", ""),
            ("fn vote_binds_parent", "fn other"),
        ] {
            assert!(
                denies_change(path, &original, &proposal.replace(a, b)),
                "{a}"
            );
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
