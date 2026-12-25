//! Offline E1000 loader qualification. Build this file twice with rustc --edition 2024,
//! using the exact agave_feature_set, agave_syscalls, solana_program_runtime (metrics,
//! JIT), solana_sdk_ids and sha2 (0.10) rlibs from each reviewed build.
//! Run `probe before PROGRAM WIRE` with the original dependencies and
//! `probe after PROGRAM WIRE` with the replacement. PROGRAM is the raw ELF,
//! WIRE the complete signed transaction. No instructions are executed.
use {
    agave_feature_set::{FeatureSet, enable_sbpf_v3_deployment_and_execution as v3},
    sha2::{Digest, Sha256},
    solana_program_runtime::{
        execution_budget::SVMTransactionExecutionBudget,
        loaded_programs::{
            DELAY_VISIBILITY_SLOT_OFFSET, LoadProgramMetrics, ProgramCacheEntry,
            ProgramCacheEntryOwner, ProgramCacheEntryType, ProgramRuntimeEnvironment,
        },
        solana_sbpf::{ebpf, elf::ElfError, memory_region::MemoryMapping, program::SBPFVersion},
    },
    std::{
        collections::BTreeMap, env, ffi::OsStr, fs::File, io::Read, process::ExitCode, sync::Arc,
    },
};

const PROGRAM: &str = "2afa21c90a56259c37b7991feb796a6921ac5487d3e16ec24180c22cf083aea8";
const COLD_IMAGE: &str = "9c5825895e924c1395b1b6f90d12fd298c13131a9d814beb77f4e7ddf996f2d1";
// DeployWithMaxDataLen at 431088662, then ExtendProgram at 431361688.
const CAPACITY: usize = 927_408 + 10_240;
const ACCOUNT_BYTES: usize = 36 + 45 + CAPACITY;
const WIRE: &str = "2b74315697f47ba286af42a139b86c0e60f41f66abecfd381bbe129a518fc689";
const LEGACY: &str = "BUwGLeF3Lxyfv1J1wY8biFHBB2hrk2QhbNftQf3VV3cC";
const MAINNET: &str = "5cC3foj77CWun58pC51ebHFUWavHWKarWyR5UUik7dnC";
const ACTIVATION: u64 = 428_976_000;
const DEPLOYMENT: u64 = 431_362_169;
const ENTRY_PC: usize = 37_242;

type Check<T> = Result<T, &'static str>;

fn pinned(path: &OsStr, size: u64, sha: &str) -> Check<Vec<u8>> {
    let file = File::open(path).map_err(|_| "open_input")?;
    let meta = file.metadata().map_err(|_| "input_metadata")?;
    if !meta.is_file() || meta.len() != size {
        return Err("input_shape");
    }
    let mut bytes = Vec::new();
    file.take(size + 1)
        .read_to_end(&mut bytes)
        .map_err(|_| "read_input")?;
    if bytes.len() as u64 != size || format!("{:x}", Sha256::digest(&bytes)) != sha {
        return Err("input_digest");
    }
    Ok(bytes)
}

// Finalized Feature account activations relevant to the 3.1.12 execution loader
// at slot 431984064. Start disabled, including the inactive Blake3, big mod exp,
// remaining CU, stricter ABI, direct mapping and test-only v0 controls.
fn environment(gate: &str, enabled: bool) -> Check<ProgramRuntimeEnvironment> {
    let mut features = FeatureSet::default();
    for (address, slot) in [
        ("JAN1trEUEtZjgXYzNBYHU9DYd7GnThhXfFP7SzPXkPsG", 208_656_004),
        ("79HWsX9rpnnJBPcdNURVqygpMAfxdrAirzAGAVmf92im", 209_088_008),
        ("7rcw5UtqgDTBBv2EcynNfYckgdAaH1MAsCjKgXMkN7Ri", 275_184_000),
        ("A16q37opZdQMCbe5qJ6xpBB9usykfv8jZaMkxvZQi4GJ", 275_616_000),
        ("EJJewYSddEEtSZHiqugnvhQHiWyZKjkFDQASd7oKSagn", 276_912_000),
        ("FL9RsQA6TVUoh5xJQ9d936RHSebA1NLQqe3Zv9sXZRpr", 278_208_000),
        ("HooKD5NC9QNxk25QuzCssB8ecrEzGt6eXEPBUxWp1LaR", 282_096_004),
        ("CLCoTADvV64PSrnR6QXty6Fwrt9Xc6EdxSJE4wLRePjq", 321_840_000),
        ("FKe75t4LXxGaQnVHdUKM6DSFifVVraGZ8LyNo7oPwy1Z", 330_912_000),
        ("JE86WkYvTrzW8HgNmrHY7dFYpCmSptUpKupbo2AdQ9cG", 349_488_000),
        ("F6UVKh1ujTEFK3en2SyAL3cdVnqko1FVEXWhmdLRu6WP", 356_400_000),
        (gate, ACTIVATION),
    ] {
        let id = address.parse().map_err(|_| "feature_address")?;
        // Bank restore only considers feature accounts in the compiled registry.
        if features.inactive().contains(&id) {
            features.activate(&id, slot);
        } else if address != MAINNET || enabled {
            return Err("feature_registry");
        }
    }
    let svm = features.runtime_features();
    if !svm.enable_sbpf_v1_deployment_and_execution
        || !svm.enable_sbpf_v2_deployment_and_execution
        || svm.enable_sbpf_v3_deployment_and_execution != enabled
    {
        return Err("sbpf_activation");
    }
    let budget = SVMTransactionExecutionBudget::new_with_defaults(svm.raise_cpi_nesting_limit_to_8);
    let env = agave_syscalls::create_program_runtime_environment_v1(&svm, &budget, false, false)
        .map_err(|_| "loader_environment")?;
    let max = if enabled {
        SBPFVersion::V3
    } else {
        SBPFVersion::V2
    };
    let config = env.get_config();
    if config.enabled_sbpf_versions != (SBPFVersion::V0..=max)
        || !config.aligned_memory_mapping
        || !config.enable_address_translation
        || config.reject_broken_elfs
        || config.enable_symbol_and_section_labels
    {
        return Err("loader_config");
    }
    Ok(Arc::new(env))
}

fn load(
    bytes: &[u8],
    env: ProgramRuntimeEnvironment,
) -> Result<ProgramCacheEntry, Box<dyn std::error::Error>> {
    // Both paths charge the full program and ProgramData accounts.
    // The cold-load path verifies and compiles. Cache reload would skip verification.
    ProgramCacheEntry::new(
        &solana_sdk_ids::bpf_loader_upgradeable::id(),
        env,
        DEPLOYMENT,
        DEPLOYMENT + DELAY_VISIBILITY_SLOT_OFFSET,
        bytes,
        ACCOUNT_BYTES,
        &mut LoadProgramMetrics::default(),
    )
}

fn before(bytes: &[u8]) -> Check<String> {
    if v3::ID.to_string() != LEGACY {
        return Err("legacy_feature_id");
    }
    for (gate, enabled, expected) in [
        (MAINNET, false, ElfError::UnsupportedSBPFVersion),
        (
            LEGACY,
            true,
            ElfError::FailedToParse("invalid file header".into()),
        ),
    ] {
        let error = load(bytes, environment(gate, enabled)?)
            .err()
            .ok_or("legacy_loaded")?;
        if error.downcast_ref::<ElfError>() != Some(&expected) {
            return Err("legacy_error");
        }
    }
    Ok(format!(
        r#""mode":"before","feature_id":"{LEGACY}","error":"UnsupportedSBPFVersion","gate_only_error":"invalid file header""#
    ))
}

fn after(bytes: &[u8]) -> Check<String> {
    if v3::ID.to_string() != MAINNET {
        return Err("v3_feature_id");
    }
    let entry = load(bytes, environment(MAINNET, true)?).map_err(|_| "load_verify_jit")?;
    if entry.account_owner != ProgramCacheEntryOwner::LoaderV3
        || entry.account_size != ACCOUNT_BYTES
        || entry.deployment_slot != DEPLOYMENT
        || entry.effective_slot != DEPLOYMENT + 1
    {
        return Err("program_identity");
    }
    let ProgramCacheEntryType::Loaded(executable) = &entry.program else {
        return Err("cache_entry");
    };
    let version = executable.get_sbpf_version();
    if version != SBPFVersion::V3
        || executable.get_entrypoint_instruction_offset() != ENTRY_PC
        || executable.get_compiled_program().is_none()
    {
        return Err("executable");
    }
    let (address, text) = executable.get_text_bytes();
    let ro = executable.get_ro_region();
    if address != 1 << 32
        || text.len() % ebpf::INSN_SIZE != 0
        || ro.vm_addr != 0
        || ro.len == 0
        || ro.writable
    {
        return Err("segments");
    }
    // Check that the configured aligned mapping really admits V3 read-only data at zero.
    let mapping = MemoryMapping::new(vec![ro], executable.get_config(), version)
        .map_err(|_| "rodata_mapping")?;
    if mapping.find_region(0).is_none() {
        return Err("rodata_lookup");
    }

    // V3 static external calls use src=0. The verifier and JIT can both succeed
    // with a missing syscall, so resolve every site, including unreachable code.
    let registry = executable.get_loader().get_function_registry();
    let mut calls = BTreeMap::new();
    for pc in 0..text.len() / ebpf::INSN_SIZE {
        let insn = ebpf::get_insn(text, pc);
        if insn.opc != ebpf::CALL_IMM || insn.src != 0 {
            continue;
        }
        let key = insn.imm as u32;
        let (name, _) = registry.lookup_by_key(key).ok_or("unregistered_syscall")?;
        if ebpf::hash_symbol_name(name) != key
            || name.is_empty()
            || !name.iter().all(|b| b.is_ascii_alphanumeric() || *b == b'_')
        {
            return Err("syscall_identity");
        }
        let name = std::str::from_utf8(name).map_err(|_| "syscall_name")?;
        *calls.entry((key, name)).or_insert(0usize) += 1;
    }
    if calls.is_empty() {
        return Err("no_static_syscalls");
    }
    let sites = calls
        .into_iter()
        .map(|((key, name), count)| format!(r#"{{"key":{key},"name":"{name}","sites":{count}}}"#))
        .collect::<Vec<_>>()
        .join(",");
    Ok(format!(
        r#""mode":"after","feature_id":"{MAINNET}","sbpf_version":3,"entry_pc":{ENTRY_PC},"verified":true,"jit":true,"syscalls":[{sites}]"#
    ))
}

fn run() -> Check<()> {
    let args: Vec<_> = env::args_os().skip(1).collect();
    let [mode, program, wire] = args.as_slice() else {
        return Err("usage");
    };
    let qualify = match mode.to_str() {
        Some("before") => before,
        Some("after") => after,
        _ => return Err("usage"),
    };
    let mut bytes = pinned(program, 937_560, PROGRAM)?;
    pinned(wire, 887, WIRE)?;
    let result = qualify(&bytes)?;
    // Upgrade copies the buffer and clears the remaining capacity. The cold
    // cache miss on replay loads everything after the ProgramData header.
    bytes.resize(CAPACITY, 0);
    if format!("{:x}", Sha256::digest(&bytes)) != COLD_IMAGE || qualify(&bytes)? != result {
        return Err("programdata_image");
    }
    println!(
        r#"{{"schema":"jetstreamer-sbpf-loader-v2","program_sha256":"{PROGRAM}","cold_image_sha256":"{COLD_IMAGE}","cold_image_bytes":{CAPACITY},"transaction_sha256":"{WIRE}","activation_slot":{ACTIVATION},"deployment_slot":{DEPLOYMENT},"executed":false,{result}}}"#
    );
    Ok(())
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(code) => {
            eprintln!(r#"{{"error":"{code}"}}"#);
            ExitCode::FAILURE
        }
    }
}
