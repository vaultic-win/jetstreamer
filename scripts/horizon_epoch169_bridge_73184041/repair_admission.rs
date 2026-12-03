//! Validate the short repair's immutable evidence and reuse the existing charge.
use super::*;

const SCHEMA: &str = "horizon-169-short-repair-scope-v1";
const RESTORE_INVOCATION: &str = "a337e0238fba4037aea36ce276593061";
const RESTORE_UNIT: &str = "horizon-control-bound-bank-state-probe-20261203-v5.service";

fn registered_scope() -> Scope {
    Scope {
        schema: SCHEMA.into(),
        prefix: parse_pin(RETAINED, RETAINED_SHA),
        bootstrap: parse_pin(BOOT_PROOF, BOOT_PROOF_SHA),
        prefix_exit: parse_pin(RETAINED_BOOKING, RETAINED_BOOKING_SHA),
        bootstrap_exit: parse_pin(BOOT_ACCEPTED, BOOT_ACCEPTED_SHA),
    }
}

fn validate_scope(scope: &Scope) -> Result<()> {
    let expected = registered_scope();
    ensure!(
        scope.schema == expected.schema
            && scope.prefix == expected.prefix
            && scope.bootstrap == expected.bootstrap
            && scope.prefix_exit == expected.prefix_exit
            && scope.bootstrap_exit == expected.bootstrap_exit,
        "short repair scope pins differ"
    );
    Ok(())
}

pub(super) fn exact_boot_counters(checkpoint: &Value) -> bool {
    checkpoint["capitalization"] == 492_831_409_568_178_671u64
        && checkpoint["transaction_count"] == 15_187_182_820u64
        && checkpoint["next_write_version"] == 53_954_533_662u64
}

fn valid_prefix(prefix: &Value) -> bool {
    let result = &prefix["result"]["result"];
    prefix["booking"] == json!(parse_pin(RETAINED_BOOKING, RETAINED_BOOKING_SHA))
        && prefix["payload_verified"] == true
        && prefix["publication_authorized"] == false
        && prefix["invocation"] == "aa33ef33319946549be2a1a013c79f36"
        && result["schema"] == "horizon-retained-buckets-full-poh-v1"
        && result["epoch"] == 169
        && result["first_slot"] == 73_184_042
        && result["retained_end_slot"] == 73_238_313
        && result["retained_slots"] == 54_272
        && result["produced_blocks"] == 48_510
        && result["poh_recomputed_blocks"] == 48_510
        && result["plaintext_sha256"]
            == "ba9ab9cb69019c42bf61e4641ac44ce8b57d6ad0bdc5d1aad2dd474e48056c1c"
        && result["complete_archive"] == false
        && result["publication_authorized"] == false
}

pub(super) fn validate_projected_proofs(scope: &Scope) -> Result<Value> {
    validate_scope(scope)?;
    let alias = Path::new(ALIAS);
    let prefix = loaded(&Pin {
        path: alias.join("RETAINED_FULL_POH.json"),
        sha256: scope.prefix.sha256.clone(),
    })?;
    let restore = loaded(&Pin {
        path: alias.join("BOOTSTRAP_PROOF.json"),
        sha256: scope.bootstrap.sha256.clone(),
    })?;
    ensure!(
        valid_prefix(&prefix) && bootstrap_invariant(&restore),
        "projected short repair evidence differs"
    );
    Ok(restore["checkpoint"].clone())
}

pub(super) fn check_scope(scope: &Scope) -> Result<Value> {
    validate_scope(scope)?;
    let prefix = loaded(&scope.prefix)?;
    let restore = loaded(&scope.bootstrap)?;
    let closed = loaded(&scope.bootstrap_exit)?;
    let status = &closed["pid1"];
    ensure!(
        valid_prefix(&prefix)
            && bootstrap_invariant(&restore)
            && closed["native"] == json!(scope.bootstrap)
            && closed["unit"] == RESTORE_UNIT
            && closed["invocation"] == RESTORE_INVOCATION
            && closed["cgroup_drained"] == true
            && closed["image_detached"] == true
            && closed["replay_admitted"] == false
            && closed["publication_authorized"] == false
            && status["_PID"] == "1"
            && status["UNIT"] == RESTORE_UNIT
            && status["INVOCATION_ID"] == RESTORE_INVOCATION
            && status["MESSAGE_ID"] == DONE,
        "short repair lacks the exact independent PoH and clean restore"
    );
    fixed(
        PathBuf::from(RETAINED_BOOKING),
        RETAINED_BOOKING_SHA,
        32 << 10,
    )?;
    fixed(
        state(&format!("{PARENT_DIR}/deployment-seal-receipt.json")),
        PARENT_SEAL,
        32 << 10,
    )?;
    fixed(
        state(&format!("{WORKER_DIR}/deployment-seal-receipt.json")),
        WORKER_SEAL,
        32 << 10,
    )?;
    let failed = loaded(&parse_pin(ORIGINAL_FAILURE, ORIGINAL_FAILURE_SHA))?;
    ensure!(
        failed["producer"]["Id"] == ORIGINAL_UNIT
            && failed["producer"]["InvocationID"] == ORIGINAL_INVOCATION
            && failed["producer"]["MainPID"] == "0"
            && failed["producer"]["ControlGroup"] == ""
            && failed["pid1_exit"]["_PID"] == "1"
            && failed["pid1_exit"]["INVOCATION_ID"] == ORIGINAL_INVOCATION
            && failed["pid1_exit"]["EXIT_STATUS"] == "1"
            && failed["terminal_manifest_exists"] == false,
        "short repair cannot succeed the differently bound failed bridge"
    );
    #[cfg(feature = "epoch169-short-repair-retry")]
    require_drained_short_repair()?;
    Ok(restore["checkpoint"].clone())
}

#[cfg(feature = "epoch169-short-repair-retry")]
fn require_drained_short_repair() -> Result<()> {
    const FAILED_UNIT: &str = "horizon-qualify-169-repair-73231504-20261203-v1.service";
    const FAILED_INVOCATION: &str = "0587ddd8c209471fb47aba655e6ba015";
    let failed = loaded(&parse_pin(
        "/var/lib/jetstreamer/horizon_runtime_data/epoch169-repair-73231504-20261203-v1/TERMINAL_BANK_MISMATCH_CUSTODY.json",
        "4f09ca45dc2c86815473ac5239abe9d7d0792646f4b09653e17fe1506adcf239",
    ))?;
    let producer = &failed["producer"];
    let exit = &failed["pid1"];
    ensure!(
        failed["schema"] == "horizon-169-short-repair-failed-terminal-custody-v1"
            && producer["Id"] == FAILED_UNIT
            && producer["InvocationID"] == FAILED_INVOCATION
            && producer["MainPID"] == "0"
            && producer["ControlGroup"] == ""
            && exit["_PID"] == "1"
            && exit["UNIT"] == FAILED_UNIT
            && exit["INVOCATION_ID"] == FAILED_INVOCATION
            && exit["EXIT_STATUS"] == "1"
            && failed["resource_credit_bytes"] == 0
            && failed["publication_authorized"] == false,
        "short repair retry requires the exact failed producer and drained guard custody"
    );
    Ok(())
}

pub(super) fn create_scope() -> Result<Scope> {
    let scope = registered_scope();
    check_scope(&scope)?;
    Ok(scope)
}

pub(super) fn static_plan() -> Result<Value> {
    let scope = create_scope()?;
    let mut encoded = serde_json::to_vec_pretty(&serde_json::to_value(&scope)?)?;
    encoded.push(b'\n');
    let sha = digest(&encoded);
    Ok(json!({
        "scope": scope, "scope_sha256": sha, "profile": profile(),
        "argv": launch_argv(&sha), "replay_launch_authorized": false,
        "publication_authorized": false, "resource_credit_bytes": 0,
    }))
}

fn charged_original(roster: &Value) -> Result<()> {
    let old = &roster["epoch169_bridge_accounting"];
    ensure!(
        old["unit"] == ORIGINAL_UNIT
            && old["phase"] == "awaiting-terminal"
            && old["booking"] == json!(parse_pin(ORIGINAL_BOOKING, ORIGINAL_BOOKING_SHA))
            && old["active_memory_bytes"] == PRODUCER_RAM + GUARD_RAM
            && old["resource_credit_bytes"] == 0,
        "original bridge is missing its already charged drained booking"
    );
    Ok(())
}

pub(super) fn require_charged_original(roster: &Value) -> Result<()> {
    charged_original(roster)?;
    let old = manager(ORIGINAL_UNIT)?;
    drained(ORIGINAL_UNIT, &old)?;
    ensure!(
        old["ActiveState"] == "failed"
            && old["InvocationID"] == ORIGINAL_INVOCATION
            && old["Result"] == "exit-code",
        "original bridge has a different live owner or exit"
    );
    for unit in [
        "horizon-guard-169-bridge-73184041-20261202-v1.service",
        "horizon-guard-169-bridge-73184041-20261202-v1.timer",
    ] {
        let row = manager(unit)?;
        drained(unit, &row)?;
        ensure!(
            row["ActiveState"] == "inactive",
            "original bridge guard is still active"
        );
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn short_repair_plan_binds_the_sealed_169_scope() -> Result<()> {
        let scope = registered_scope();
        validate_scope(&scope)?;
        assert_eq!(profile()["positions"], 6_936);
        assert_eq!(profile()["output_maximum_bytes"], 8u64 << 30);
        assert_eq!(profile()["producer"]["memory_max_bytes"], 56u64 << 30);
        assert_eq!(profile()["producer"]["runtime_seconds"], 18_000);
        assert_eq!(BRIDGE_EXTRA_RAM, 0);
        let args = launch_argv("fixture");
        assert!(args.contains(&format!("--unit={UNIT}")));
        assert!(
            args.iter()
                .any(|arg| arg.contains("projection/BOOTSTRAP_PROOF.json"))
        );
        assert!(
            args.iter()
                .any(|arg| arg.contains("short-parent-tools-v1/jetstreamer-node"))
        );
        assert!(args.iter().all(|arg| !arg.contains(ORIGINAL_UNIT)));
        let mut foreign = scope;
        foreign.bootstrap.sha256 = RETAINED_SHA.into();
        assert!(validate_scope(&foreign).is_err());
        Ok(())
    }

    #[test]
    fn foreign_or_live_donor_cannot_fund_the_repair() -> Result<()> {
        let mut roster = json!({"epoch169_bridge_accounting":{
            "unit":ORIGINAL_UNIT,"phase":"awaiting-terminal",
            "active_memory_bytes":PRODUCER_RAM+GUARD_RAM,"resource_credit_bytes":0,
            "booking":parse_pin(ORIGINAL_BOOKING, ORIGINAL_BOOKING_SHA),
        }});
        charged_original(&roster)?;
        roster["epoch169_bridge_accounting"]["phase"] = json!("replaying");
        assert!(charged_original(&roster).is_err());
        roster["epoch169_bridge_accounting"]["phase"] = json!("awaiting-terminal");
        roster["epoch169_bridge_accounting"]["booking"]["sha256"] = json!(RETAINED_SHA);
        assert!(charged_original(&roster).is_err());
        Ok(())
    }
}
