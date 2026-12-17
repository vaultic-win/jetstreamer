//! Match only public names from the sealed worker's register_syscalls.
//! Neither the trace nor a newer checkout supplies strings to display.
use super::*;

const SYSCALLS: &str =
    "historical-runtime/v1_8_11/vendor/solana-bpf-loader-program-1.8.11/src/syscalls.rs";
const SOURCE_SHA256: &str = "dc8b4c104862f3907afd67fa22173d9c6317df671079120d70d40e2aa311ab4f";

// Registration order and invoke_context.is_feature_active conditions in
// WORKER. Keep the trailing underscores, which are part of the ABI.
const REGISTRY: &[(&str, Option<&str>)] = &[
    ("abort", None),
    ("sol_panic_", None),
    ("sol_log_", None),
    ("sol_log_64_", None),
    ("sol_log_compute_units_", None),
    ("sol_log_pubkey", None),
    ("sol_create_program_address", None),
    ("sol_try_find_program_address", None),
    ("sol_sha256", None),
    ("sol_keccak256", Some("keccak256_syscall_enabled")),
    (
        "sol_secp256k1_recover",
        Some("secp256k1_recover_syscall_enabled"),
    ),
    ("sol_get_clock_sysvar", Some("sysvar_via_syscall")),
    ("sol_get_epoch_schedule_sysvar", Some("sysvar_via_syscall")),
    ("sol_get_fees_sysvar", Some("sysvar_via_syscall")),
    ("sol_get_rent_sysvar", Some("sysvar_via_syscall")),
    ("sol_memcpy_", Some("memory_ops_syscalls")),
    ("sol_memmove_", Some("memory_ops_syscalls")),
    ("sol_memcmp_", Some("memory_ops_syscalls")),
    ("sol_memset_", Some("memory_ops_syscalls")),
    ("sol_invoke_signed_c", None),
    ("sol_invoke_signed_rust", None),
    ("sol_alloc_free_", None),
    ("sol_set_return_data", Some("return_data_syscall_enabled")),
    ("sol_get_return_data", Some("return_data_syscall_enabled")),
    ("sol_log_data", Some("sol_log_data_syscall_enabled")),
];

fn digest(value: &Value) -> Option<&str> {
    value
        .as_str()
        .filter(|s| s.len() == 64 && s.bytes().all(|b| matches!(b, b'0'..=b'9' | b'a'..=b'f')))
}

// instruction_context already checked the failed diagnostic, original
// operation, epoch and Success -> ProgramFailedToComplete mismatch. Rejoin
// the checked parent entry to the matched worker, never the last wave or
// sampled progress. A nested VM can have a different program ID.
pub(super) fn identify(
    request: &Value,
    slot: u64,
    transaction: u64,
    index: u8,
    load: &mut impl FnMut(&str, &str) -> Result<String>,
) -> Option<Value> {
    let replay = &request["diagnostic_replay"];
    let failure = &replay["diagnostic"];
    let mismatch = &failure["execution_mismatch"];
    let current = &failure["trace"]["last"]["current"];
    let worker = &failure["worker_execution"]["matched"];
    let vm = &worker["vm"];
    let elf = &vm["elf"];
    if elf["kind"] != "UnresolvedSymbol"
        || replay["attempt"] != request["incident"]["attempt"].as_u64()?
        || replay["operation"] == replay["original"]
        || failure["id"] != replay["operation"].as_str()?
        || failure["schema"] != "generation-supervisor-replay-failure-v2"
        || failure["spec_sha256"] != digest(&replay["spec_sha256"])?
        || failure["exit"] != replay["exit"].as_i64()?
        || failure["exit"] == 0
        || digest(&replay["receipt_sha256"]).is_none()
        || replay["base_worker_sha256"] != WORKER_IMAGE
        || digest(&replay["worker_sha256"])? == WORKER_IMAGE
        || failure["stderr_hint"] != "transaction_mismatch"
        || failure["worker_execution"]["received"].as_u64()? == 0
    {
        return None;
    }
    let offset = worker["offset"].as_u64()?;
    if worker["error"] != "ProgramFailedToComplete"
        || worker["slot"] != slot
        || worker["bank_slot"] != slot
        || current["slot"] != slot
        || current["entry"] != mismatch["entry"].as_u64()?
        || worker["entry"] != current["entry"]
        || offset >= current["tx_count"].as_u64()?
        || current["tx_start"].as_u64()?.checked_add(offset)? != transaction
        || worker["instruction_index"] != index
        || worker["signature_sha256"] != digest(&mismatch["signature_sha256"])?
    {
        return None;
    }
    let program = digest(&worker["program_id"])?;
    let executing = digest(&vm["program_id"])?;
    if vm["kind"] != "ElfError"
        || vm["use_jit"] != false
        || !vm.get("pc")?.is_null()
        || !vm.get("syscall")?.is_null()
        || !(1..=64).contains(&vm["invoke_depth"].as_u64()?)
        || (vm["invoke_depth"] == 1 && executing != program)
        // rbpf 0.2.19 dump instruction = file offset / 8 + 29.
        || elf["instruction"].as_u64()?.checked_sub(29)? != elf["file_offset"].as_u64()? / 8
    {
        return None;
    }

    let hash = digest(&elf["symbol_sha256"])?;
    let (name, feature) = REGISTRY
        .iter()
        .copied()
        // rbpf can report this literal fallback. Other unmatched digests
        // must never be called Unknown or decoded from an external label.
        .chain([("Unknown", None)])
        .find(|(name, _)| sha(name) == hash)?;
    if sha(load(WORKER, SYSCALLS).ok()?) != SOURCE_SHA256 {
        return None;
    }
    let meaning = match (name, feature) {
        ("Unknown", _) => {
            "The digest matches rbpf's fallback label. The symbol remains unidentified."
        }
        (_, Some("return_data_syscall_enabled")) => {
            "The ordered loader registers sol_set_return_data and sol_get_return_data together only when return_data_syscall_enabled::id() is active. Check the SDK feature account lookup and the restored Bank's activation slot."
        }
        (_, Some(_)) => "The ordered loader requires the named feature to register this syscall.",
        (_, None) => "The ordered loader registers this name unconditionally.",
    };
    Some(json!({
        "name": name, "feature_gate": feature, "syscalls_sha256": SOURCE_SHA256,
        "registration": meaning,
        "scope": "Digest match only. This cannot establish feature activation, a cause or permission to retry."
    }))
}

#[cfg(test)]
mod tests {
    use super::super::tests::{checkout, mismatch_prompt};
    use super::*;

    const SET_RETURN_DATA: &str =
        "7b4a7f66f223c29e7aec58098e36a208a5c16990bda3d125adaa476d1419e768";
    const SYMBOL: &str =
        "/read_only_references/ordered_build/instruction_context/unresolved_symbol";

    fn pinned(rev: &str, path: &str) -> Result<String> {
        let source = checkout(rev, path)?;
        if path != SYSCALLS {
            return Ok(source);
        }
        assert_eq!(rev, WORKER);
        // The checkout adds two observation calls outside register_syscalls.
        // Recreate the exact historical fixture only in this test loader.
        let original = source
            .replace("    solana_runtime::vm_failure::begin_cpi();\n", "")
            .replace(
                "            solana_runtime::vm_failure::forward_cpi(&err);\n",
                "",
            );
        assert_eq!(sha(&original), SOURCE_SHA256);
        Ok(original)
    }

    fn failure() -> Value {
        let mut prompt = mismatch_prompt(json!("ProgramFailedToComplete"));
        let request = &mut prompt["evidence"]["request"];
        request["epoch"] = json!(295);
        request["incident"]["epoch"] = json!(295);
        request["incident"]["attempt"] = json!(1);
        let replay = &mut request["diagnostic_replay"];
        replay["epoch"] = json!(295);
        replay["attempt"] = json!(1);
        replay["operation"] = json!("diagnostic");
        replay["spec_sha256"] = json!(sha("spec"));
        replay["receipt_sha256"] = json!(sha("drain"));
        replay["exit"] = json!(1);
        replay["base_worker_sha256"] = json!(WORKER_IMAGE);
        replay["worker_sha256"] = json!(sha("observer"));
        let report = &mut replay["diagnostic"];
        report["schema"] = json!("generation-supervisor-replay-failure-v2");
        report["id"] = json!("diagnostic");
        report["spec_sha256"] = json!(sha("spec"));
        report["exit"] = json!(1);
        report["stderr_hint"] = json!("transaction_mismatch");
        let slot = 295 * crate::planner::SLOTS + 1;
        report["execution_mismatch"]["slot"] = json!(slot);
        report["execution_mismatch"]["entry"] = json!(3);
        report["execution_mismatch"]["signature_sha256"] = json!(sha("signature"));
        report["trace"] =
            json!({"last":{"current":{"slot":slot,"entry":3,"tx_start":5,"tx_count":4}}});
        report["worker_execution"] = json!({"received":1,"matched":{
            "slot":slot,"bank_slot":slot,"entry":3,"offset":2,"signature_sha256":sha("signature"),
            "instruction_index":1,"program_id":sha("program"),"error":"ProgramFailedToComplete",
            "vm":{"kind":"ElfError","invoke_depth":1,"program_id":sha("program"),"use_jit":false,
                "pc":null,"syscall":null,"elf":{"kind":"UnresolvedSymbol","symbol_sha256":SET_RETURN_DATA,
                    "instruction":37,"file_offset":64}}
        }});
        prompt
    }

    #[test]
    fn registry_exactly_matches_the_ordered_worker_and_its_feature_checks() -> Result<()> {
        let source = pinned(WORKER, SYSCALLS)?;
        let body = reference(
            &source,
            "pub fn register_syscalls(",
            "\n    Ok(syscall_registry)",
        )
        .unwrap();
        let mut gate = None;
        let mut entries = vec![];
        for line in body.lines().map(str::trim) {
            if let Some(rest) = line.strip_prefix("if invoke_context.is_feature_active(&") {
                gate = Some(rest.strip_suffix("::id()) {").unwrap());
            } else if line == "}" {
                gate = None;
            } else if let Some((_, literal)) = line.split_once("b\"") {
                entries.push((literal.split_once('"').unwrap().0, gate));
            }
        }
        assert_eq!(entries.as_slice(), REGISTRY);
        assert_eq!(
            entries.len(),
            body.matches("register_syscall_by_name(").count()
        );
        Ok(())
    }

    #[test]
    fn return_data_digest_exposes_the_feature_condition_without_assuming_activation() {
        assert_eq!(sha("sol_set_return_data"), SET_RETURN_DATA);
        for focus in [Focus::Replay, Focus::Response] {
            let mut prompt = failure();
            let evidence = prompt["evidence"].clone();
            supplement(&mut prompt, focus, pinned);
            let symbol = prompt.pointer(SYMBOL).unwrap();
            assert_eq!(symbol["name"], "sol_set_return_data");
            assert_eq!(symbol["feature_gate"], "return_data_syscall_enabled");
            assert_eq!(symbol["syscalls_sha256"], SOURCE_SHA256);
            assert!(
                symbol["scope"]
                    .as_str()
                    .unwrap()
                    .contains("cannot establish feature activation")
            );
            assert!(symbol.get("retry_authorized").is_none());
            assert_eq!(prompt["evidence"], evidence);
            assert!(input::allowed(&prompt.to_string()));
        }
    }

    #[test]
    fn names_are_exact_even_for_an_inner_vm_and_the_literal_unknown_fallback() {
        for (label, feature) in REGISTRY.iter().copied().chain([("Unknown", None)]) {
            let mut prompt = failure();
            let request = &mut prompt["evidence"]["request"];
            let vm = &mut request["diagnostic_replay"]["diagnostic"]["worker_execution"]["matched"]
                ["vm"];
            vm["invoke_depth"] = json!(2);
            vm["program_id"] = json!(sha("inner"));
            vm["elf"]["symbol_sha256"] = json!(sha(label));
            let parts = instruction_context(request, &mut pinned).unwrap();
            let symbol = &parts["unresolved_symbol"];
            assert_eq!(symbol["name"], label);
            assert_eq!(symbol["feature_gate"], json!(feature));
            assert_eq!(
                symbol["registration"]
                    .as_str()
                    .unwrap()
                    .contains("fallback"),
                label == "Unknown"
            );
        }
    }

    #[test]
    fn inconsistent_or_unrecognized_evidence_never_loads_a_symbol_source() {
        for (field, value) in [
            ("/attempt", json!(2)),
            ("/receipt_sha256", Value::Null),
            ("/operation", json!("original")),
            ("/base_worker_sha256", json!(sha("different"))),
            ("/worker_sha256", json!(WORKER_IMAGE)),
            ("/diagnostic/spec_sha256", json!(sha("other"))),
            ("/diagnostic/id", json!("another")),
            ("/diagnostic/exit", json!(0)),
            ("/diagnostic/trace/last/current/tx_start", json!(u64::MAX)),
            ("/diagnostic/trace/last/current/tx_count", json!(2)),
            ("/diagnostic/execution_mismatch/transaction", json!(8)),
            (
                "/diagnostic/execution_mismatch/signature_sha256",
                json!(sha("other")),
            ),
            ("/diagnostic/worker_execution/received", json!(0)),
            ("/diagnostic/worker_execution/matched/entry", json!(4)),
            ("/diagnostic/worker_execution/matched/bank_slot", json!(0)),
            ("/diagnostic/worker_execution/matched/offset", json!(1)),
            (
                "/diagnostic/worker_execution/matched/instruction_index",
                json!(2),
            ),
            (
                "/diagnostic/worker_execution/matched/error",
                json!("InvalidAccountData"),
            ),
            (
                "/diagnostic/worker_execution/matched/vm/kind",
                json!("ProgramStatus"),
            ),
            ("/diagnostic/worker_execution/matched/vm/pc", json!(0)),
            (
                "/diagnostic/worker_execution/matched/vm/syscall",
                json!("Abort"),
            ),
            (
                "/diagnostic/worker_execution/matched/vm/use_jit",
                json!(true),
            ),
            (
                "/diagnostic/worker_execution/matched/vm/program_id",
                json!(sha("other")),
            ),
            (
                "/diagnostic/worker_execution/matched/vm/elf/kind",
                json!("FailedToParse"),
            ),
            (
                "/diagnostic/worker_execution/matched/vm/elf/instruction",
                json!(38),
            ),
            (
                "/diagnostic/worker_execution/matched/vm/elf/symbol_sha256",
                json!(sha("sol_log")),
            ),
            (
                "/diagnostic/worker_execution/matched/vm/elf/symbol_sha256",
                json!(sha("private-label")),
            ),
        ] {
            let mut prompt = failure();
            let request = &mut prompt["evidence"]["request"];
            *request["diagnostic_replay"].pointer_mut(field).unwrap() = value;
            let parts = instruction_context(request, &mut |rev, path| {
                assert_ne!(path, SYSCALLS, "{field}");
                checkout(rev, path)
            })
            .unwrap();
            assert!(parts["loader_execution"].is_string());
            assert!(parts.get("unresolved_symbol").is_none(), "{field}");
        }
    }

    #[test]
    fn missing_changed_or_over_budget_registry_keeps_every_prior_reference() {
        let mut prior = failure();
        supplement(&mut prior, Focus::Replay, |rev, path| {
            ensure!(path != SYSCALLS, "optional source unavailable");
            checkout(rev, path)
        });
        let mut changed = failure();
        supplement(&mut changed, Focus::Replay, |rev, path| {
            let mut source = pinned(rev, path)?;
            if path == SYSCALLS {
                source.push_str("// changed");
            }
            Ok(source)
        });
        assert_eq!(changed, prior);
        let mut tight = failure();
        let padding = 240 * 1024 - prior.to_string().len();
        tight["source_excerpt"] = json!("x".repeat("editable".len() + padding));
        supplement(&mut tight, Focus::Replay, pinned);
        assert_eq!(tight.to_string().len(), 240 * 1024);
        assert_eq!(tight["read_only_references"], prior["read_only_references"]);
        assert_eq!(tight["evidence"], prior["evidence"]);
        assert!(input::allowed(&tight.to_string()));
    }
}
