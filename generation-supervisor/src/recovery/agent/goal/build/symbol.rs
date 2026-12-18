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

// instruction_context checked the finalized top-level loader, signed position
// and instruction digest. Bind the local validation failure to the separate
// deployment receipt too. The instruction commits to capacity, not ELF bytes.
fn deployment_elf<'a>(replay: &Value, worker: &'a Value) -> Option<&'a Value> {
    let position = &replay["finalized_position"];
    let deploy = &position["loader"];
    let loader = &worker["loader"];
    let capacity = deploy["max_data_len"].as_u64()?;
    let len = loader["program_len"].as_u64()?;
    let elf = &loader["elf"];
    let mut instruction = [0u8; 12];
    instruction[..4].copy_from_slice(&2u32.to_le_bytes());
    instruction[4..].copy_from_slice(&capacity.to_le_bytes());
    if position["retry_authorized"] != false
        || digest(&position["receipt_sha256"]).is_none()
        || digest(&deploy["receipt_sha256"]).is_none()
        || deploy["instruction"] != "DeployWithMaxDataLen"
        || position["parent_slot"] != worker["parent_slot"].as_u64()?
        || deploy["accounts_sha256"] != digest(&worker["accounts_sha256"])?
        || worker["account_count"].as_u64()? < 8
        || worker["instruction_data_sha256"] != sha(instruction)
        || !worker["vm"].is_null()
        || !worker["vote"].is_null()
        || loader["step"] != "FromElf"
        || !loader["verifier"].is_null()
        || loader["max_data_len"] != capacity
        || !(1..=capacity).contains(&len)
        || digest(&loader["program_sha256"]).is_none()
        || loader["flags"]["reject_unresolved_syscalls"] != true
        || elf["file_offset"].as_u64()? >= len
    {
        return None;
    }
    Some(elf)
}

// Rejoin the checked parent entry to the matched worker, never the last
// wave or sampled progress. Only the execution path can name an inner VM.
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
    if replay["attempt"] != request["incident"]["attempt"].as_u64()?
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
    if worker["error"] != mismatch["actual"]["Error"]["InstructionError"]["error"]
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
    let deployment = worker["error"] == "InvalidAccountData";
    let elf = if deployment {
        deployment_elf(replay, worker)?
    } else {
        let vm = &worker["vm"];
        let program = digest(&worker["program_id"])?;
        let executing = digest(&vm["program_id"])?;
        if worker["error"] != "ProgramFailedToComplete"
            || !worker["loader"].is_null()
            || vm["kind"] != "ElfError"
            || vm["use_jit"] != false
            || !vm.get("pc")?.is_null()
            || !vm.get("syscall")?.is_null()
            || !(1..=64).contains(&vm["invoke_depth"].as_u64()?)
            || (vm["invoke_depth"] == 1 && executing != program)
        {
            return None;
        }
        &vm["elf"]
    };
    if elf["kind"] != "UnresolvedSymbol"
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
    let mut found = json!({
        "name": name, "feature_gate": feature, "syscalls_sha256": SOURCE_SHA256,
        "registration": meaning,
        "scope": "Digest match only. This cannot establish feature activation, a cause or permission to retry."
    });
    if deployment {
        found["site"] = json!("DeployWithMaxDataLen.FromElf");
        found["scope"] = json!(
            "The local loader rejected this symbol during ELF validation before VM execution. This digest match cannot establish feature activation, historical buffer contents, a cause or permission to retry."
        );
    }
    Some(found)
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

    fn deploy_failure() -> Value {
        let mut prompt = failure();
        let request = &mut prompt["evidence"]["request"];
        let slot = 290 * crate::planner::SLOTS + 1;
        request["epoch"] = json!(290);
        request["incident"]["epoch"] = json!(290);
        let replay = &mut request["diagnostic_replay"];
        replay["epoch"] = json!(290);
        let report = &mut replay["diagnostic"];
        let mismatch = &mut report["execution_mismatch"];
        mismatch["slot"] = json!(slot);
        mismatch["actual"]["Error"]["InstructionError"]["error"] = json!("InvalidAccountData");
        report["trace"]["last"]["current"]["slot"] = json!(slot);
        let worker = &mut report["worker_execution"]["matched"];
        let elf = worker["vm"]["elf"].take();
        worker["vm"] = Value::Null;
        worker["error"] = json!("InvalidAccountData");
        worker["slot"] = json!(slot);
        worker["bank_slot"] = json!(slot);
        worker["parent_slot"] = json!(slot - 1);
        worker["program_id"] = json!(hex::encode(
            bs58::decode(UPGRADEABLE_LOADER).into_vec().unwrap()
        ));
        worker["account_count"] = json!(8);
        worker["accounts_sha256"] = json!(sha("ordered accounts"));
        let data = sha([2, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0]);
        worker["instruction_data_sha256"] = json!(data);
        worker["loader"] = json!({
            "step":"FromElf", "max_data_len":2048, "program_len":1024,
            "program_sha256":sha("local program"), "elf":elf,
            "flags":{"reject_unresolved_syscalls":true}
        });
        replay["finalized_position"] = json!({
            "slot":slot,"parent_slot":slot-1,"transaction":7,"instruction":1,
            "top_level_program":UPGRADEABLE_LOADER,"receipt_sha256":sha("position"),
            "chain_success":true,"signature_matched":true,"retry_authorized":false,
            "instruction_comparison":{"data_sha256":data,"matches_worker_data":true,
                "matches_worker_program":true},
            "loader":{"instruction":"DeployWithMaxDataLen","max_data_len":2048,
                "accounts_sha256":sha("ordered accounts"),"receipt_sha256":sha("deployment")}
        });
        prompt
    }

    #[test]
    fn deployment_symbol_is_pre_execution_and_uses_the_pinned_registry() {
        for focus in [Focus::Replay, Focus::Response] {
            let mut prompt = deploy_failure();
            let original = prompt["evidence"].clone();
            supplement(&mut prompt, focus, pinned);
            let found = prompt.pointer(SYMBOL).unwrap();
            assert_eq!(found["name"], "sol_set_return_data");
            assert_eq!(found["site"], "DeployWithMaxDataLen.FromElf");
            assert_eq!(found["feature_gate"], "return_data_syscall_enabled");
            assert_eq!(found["syscalls_sha256"], SOURCE_SHA256);
            assert!(
                found["scope"]
                    .as_str()
                    .unwrap()
                    .contains("before VM execution")
            );
            assert!(found.get("retry_authorized").is_none());
            assert_eq!(prompt["evidence"], original);
        }
        let mut prompt = deploy_failure();
        supplement(&mut prompt, Focus::Replay, |rev, path| {
            let mut source = pinned(rev, path)?;
            if path == SYSCALLS {
                source.push(' ');
            }
            Ok(source)
        });
        assert!(prompt.pointer(SYMBOL).is_none());
        assert!(
            prompt["read_only_references"]["ordered_build"]["instruction_context"]["deploy_parts"]
                .is_array()
        );
    }

    #[test]
    fn deployment_requires_the_signed_capacity_ordered_accounts_and_local_elf_failure() {
        for (field, value) in [
            ("/finalized_position/receipt_sha256", Value::Null),
            ("/finalized_position/parent_slot", json!(0)),
            ("/finalized_position/retry_authorized", json!(true)),
            ("/finalized_position/loader", Value::Null),
            ("/finalized_position/loader/receipt_sha256", Value::Null),
            ("/finalized_position/loader/instruction", json!("Upgrade")),
            (
                "/finalized_position/loader/accounts_sha256",
                json!(sha("other")),
            ),
            ("/finalized_position/loader/max_data_len", json!(2049)),
            ("/diagnostic/trace/last/current/tx_start", json!(4)),
            ("/diagnostic/worker_execution/matched/vm", json!({})),
            (
                "/diagnostic/worker_execution/matched/account_count",
                json!(7),
            ),
            (
                "/diagnostic/worker_execution/matched/loader/step",
                json!("Verify"),
            ),
            (
                "/diagnostic/worker_execution/matched/loader/max_data_len",
                json!(2049),
            ),
            (
                "/diagnostic/worker_execution/matched/loader/program_len",
                json!(2049),
            ),
            (
                "/diagnostic/worker_execution/matched/loader/program_sha256",
                Value::Null,
            ),
            (
                "/diagnostic/worker_execution/matched/loader/flags/reject_unresolved_syscalls",
                json!(false),
            ),
            (
                "/diagnostic/worker_execution/matched/loader/elf/kind",
                json!("UnknownSymbol"),
            ),
            (
                "/diagnostic/worker_execution/matched/loader/elf/file_offset",
                json!(65_536),
            ),
            (
                "/diagnostic/worker_execution/matched/loader/elf/instruction",
                json!(38),
            ),
            (
                "/diagnostic/worker_execution/matched/loader/elf/symbol_sha256",
                json!(sha("unlisted")),
            ),
        ] {
            let mut prompt = deploy_failure();
            let request = &mut prompt["evidence"]["request"];
            *request["diagnostic_replay"].pointer_mut(field).unwrap() = value;
            let parts = instruction_context(request, &mut |rev, path| {
                assert_ne!(path, SYSCALLS, "{field}");
                checkout(rev, path)
            })
            .unwrap();
            assert!(parts["deploy_parts"].is_array());
            assert!(parts.get("unresolved_symbol").is_none(), "{field}");
        }
        // Matching labels and limits cannot replace canonical instruction bytes.
        let mut prompt = deploy_failure();
        let request = &mut prompt["evidence"]["request"];
        let replay = &mut request["diagnostic_replay"];
        replay["finalized_position"]["loader"]["max_data_len"] = json!(2049);
        replay["diagnostic"]["worker_execution"]["matched"]["loader"]["max_data_len"] = json!(2049);
        let parts = instruction_context(request, &mut pinned).unwrap();
        assert!(parts.get("unresolved_symbol").is_none());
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
