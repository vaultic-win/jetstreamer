//! Source, paired namespace proofs, startup and raw predecessor obligations for E227 98265248.
use super::*;
#[path = "retained98265248_v7_alias.rs"]
mod alias;

pub(super) fn registration_alias(launch: &Value) -> Result<()> { alias::registration(launch).map(|_| ()) }
pub(super) fn live_alias(launch: &Value) -> Result<()> { alias::live(launch) }

const FIXTURE: &str =
    "/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-startup-fixture-v7";
const RUNTIME: &str =
    "/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-runtime-inputs-v1";
const TOOLS: &str = "/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-fixture-tools-v7-eof5-postguardfailure";
const DENIAL: &str =
    "/var/lib/jetstreamer/horizon227-98265248-retained-workerless-dec13-v4/verified-drain.json";
const EOF_DRAIN: &str =
    "/var/lib/jetstreamer/horizon227-98265248-retained-worker-eof-dec13-v5/verified-drain.json";
const PREREQS: &str = "/home/ubuntu/.jetstreamer-private/227-retained-98265248-receipts-v4-eof5-after212v2/startup-prerequisites.json";
const PREVIOUS: (&str, &str) = (
    "/home/ubuntu/.jetstreamer-private/epoch227-98265248-actual-prefix-v997-dec12/native-binding.json",
    "8a17302b45292bb2c5cda078449f5c997670dd5b9baac9a6a6ee994976b7c1c8",
);
const CLOSURE: (&str, &str) = (
    "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-strict-collector-closure-v997.json",
    "3950ee1c140c6a6df3d77c883b60c15c3428172b1cb50ed38b7f02fbfd3f3173",
);
const FAILURE: (&str, &str) = (
    "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-strict-98257605-timeout-v994-dec12-v1/failure.json",
    "77e521c722f0b2a9d540905ac945b1eeb7fc337c982a408758867f94f0327724",
);
const SOURCE_SHA: &str = "8ba42d6cf5c9ab78ba0bfd15e91f9e85c60aca95ef1e8166fdfa0283664f308e";
const FULL_SHA: &str = "fdf3fa1f8f602898f9adb4118795774c5404b3eeaab6c0b356b5c768353611f5";
const FULL_DRAIN: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-98257605-private-verification-v1/verified-drain.json",
    "f679082bbf45b77227fdd3ca84dec1b2dd5aef957124d415a99da00a77952a65",
);
const STRICT_DRAIN: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-98257605-strict-recovery-dec12-v1/verified-drain.json",
    "6f11885de17fcc5ad1b8d28e40cda30b35fd543de507012484eb6eced46d9fca",
);
const FULL: &str = "qa-foundation-227-98257605-private-verification-v1.service";
const STRICT: &str = "qa-foundation-227-98257605-strict-recovery-v1.service";
const COLLECT: &str = "foundation-227-98257605-strict-recovery-collect-v1.service";
const RAW_START: u64 = 112_109_474_228;
const RAW_END: u64 = 112_232_703_399;
const CHECKPOINTS: [&str; 6] = [
    "98217355", "98225281", "98233224", "98241655", "98249569", "98257605",
];
const FIELDS: [&str; 10] = [
    "slot",
    "bank_hash",
    "accounts_hash",
    "last_blockhash",
    "capitalization",
    "transaction_count",
    "tick_height",
    "slot_complete",
    "write_count",
    "next_write_version",
];

// Only these four immutable original metadata documents live outside /var/lib.
// Bound::bytes(true) verifies root ownership, canonical paths, a single link,
// no write bits, digest and the same descriptor identity before and after.
fn original(row: &Value, pair: (&str, &str)) -> Result<Value> {
    let reference = Bound::new(pair.0, pair.1);
    ensure!(*row == json!(reference), "foreign E227 historical metadata");
    Ok(serde_json::from_slice(&reference.bytes(true)?)?)
}
fn pinned(row: &Value, path: impl Into<PathBuf>, sha: &str) -> Result<Value> {
    let reference = Bound::new(path, sha);
    ensure!(*row == json!(reference), "foreign E227 retained document");
    reference.sealed()
}
fn same_checkpoint(a: &Value, b: &Value) -> bool {
    FIELDS.iter().all(|&k| !b[k].is_null() && a[k] == b[k]) && b["slot_complete"] == true
}
fn equal_fields(a: &Value, b: &Value, fields: &[&str]) -> bool {
    fields.iter().all(|&k| !b[k].is_null() && a[k] == b[k])
}

fn namespace_values(
    profile: &Value,
    cap: &Value,
    p: &Value,
    d: &Value,
    eof: &Value,
    s: &Value,
) -> Result<()> {
    alias::generation(profile,p)?;
    ensure!(
        p["schema"] == "foundation-epoch227-98265248-guarded-startup-inputs-v4"
            && p["copied_worker_eof_qualified"] == true
            && p["namespace_qualified"] == true
            && p["guard_qualification_pending"] == false
            && p["guarded_startup_pending"] == true
            && p["control_enrollment_pending"] == true
            && p["replay_admitted"] == false
            && equal_fields(
                profile,
                p,
                &[
                    "visible_root",
                    "namespace_alias",
                    "retained_failure",
                    "retained_bootstrap_failure",
                    "retained_eof_failure",
                    "eof_retry",
                    "guard_qualification",
                    "node",
                    "worker",
                    "argv",
                    "environment",
                    "worker_acceptance",
                    "namespace_preflight",
                    "namespace_scope",
                    "copied_worker_eof_drain",
                    "worker_copy_proof",
                    "parent_drain",
                    "inputs",
                    "checkpoint_names",
                    "predecessor_manifest",
                    "semantic_contract",
                    "required_strict_overlap"
                ]
            )
            && equal_fields(
                s,
                p,
                &[
                    "argv",
                    "environment",
                    "node",
                    "worker",
                    "bindings",
                    "checkpoint_names",
                    "execution_source_hashes",
                    "expected_capability",
                    "semantic_contract"
                ]
            )
            && s["schema"] == "foundation-227-98265248-retained-workerless-scope-v4"
            && s["worker_started"] == false
            && s["production_admitted"] == false
            && s["publication_authorized"] == false
            && s["predecessor_segment"] == p["predecessor_manifest"]
            && s["expected_capability"] == *cap,
        "E227 guarded preparation, profile or capability changed"
    );
    ensure!(
        d["schema"] == "foundation-227-98265248-retained-namespace-drain-v4"
            && hex(text(d,"invocation")?,32) && text(d,"invocation")? != "0".repeat(32)
            && d["scope"] == p["namespace_scope"]
            && d["scope"] == eof["evidence"]["denial_scope"]
            && d["parent_verified_drain"] == p["parent_drain"]
            && d["kernel_worker_execve_errno"] == "EACCES"
            && d["worker_started"] == false
            && d["host_retry_root_absent"] == true
            && d["private_alias_drained"] == true && d["original_host_preserved"] == true
            && d["alias"] == p["namespace_alias"]
            && d["alias"] == eof["evidence"]["alias"]
            && d["bootstrap_copy_completed_before_denial"] == true
            && d["node"] == p["node"]
            && d["node"]["sha256"]
                == "415e84de407be58b27a7466937d025ab2169e17ad77f8b376e4e659393601fbe"
            && d["worker"]["sha256"]
                == "4c58f250520a3da3b206cf0d08106a9fb0d0d7e0adc4a8dc22133d9e6b702c12",
        "E227 independent noexec fixture changed"
    );
    ensure!(
        eof["schema"] == "foundation-227-98265248-eof-namespace-drain-v2"
            && hex(text(&eof["producer"],"InvocationID")?,32)
            && eof["producer"]["InvocationID"] != d["invocation"]
            && eof["producer"]["InvocationID"] != "0".repeat(32)
            && eof["producer"]["ControlGroup"] == "/system.slice/horizon-qualify-227-98265248-retained-worker-eof-dec13-v5.service"
            && eof["eof_retry"] == p["eof_retry"]
            && eof["eof_retry"]["failure"] == p["retained_eof_failure"]
            && eof["eof_retry"]["failure"] == json!({
                "receipt":{"path":"/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-v4-eof-transport-failure-dec13-v1/failure.json",
                    "sha256":"3283ea1c0fcd565f71bc9933d8b25e8be5a98d6d7445d5cb81bbd348fd777956"},
                "invocation":"1ff955b46b7f48b9b0a133b6f11c8e82","checkpoint_credit":false,"retirement_authorized":false})
            && eof["eof_retry"]["negative"] == p["namespace_preflight"]
            && eof["eof_retry"]["source"]["path"] == "/var/lib/jetstreamer/horizon227-98265248-retained-worker-eof-tools-dec13-v5-after212v2/source.json"
            && eof["worker_started"] == true
            && eof["copied_worker_eof_qualified"] == true
            && eof["fixture_drained"] == true
            && eof["privileges_dropped"] == true
            && eof["namespace_preflight_passed"] == true
            && eof["replay_requested"] == false
            && eof["initialize_request_sent"] == false
            && eof["stdin_bytes_sent"].as_u64() == Some(0)
            && eof["negative_fixture"] == p["namespace_preflight"]
            && eof["evidence"]["denial"] == p["namespace_preflight"]
            && eof["parent"]["sha256"] == p["node"]["sha256"]
            && eof["parent_drain"] == p["parent_drain"]
            && eof["stdout"] == p["worker_copy_proof"]
            && eof["source_candidate"] == p["source"]
            && eof["source_candidate"]["sha256"] == SOURCE_SHA
            && profile["copied_worker_eof_qualified"] == true,
        "E227 positive EOF probe is not the zero-input, privilege-dropped copy"
    );
    for doc in [d, eof] {
        ensure!(
            doc["worker"] == p["worker"]
                && doc["worker_acceptance"] == p["worker_acceptance"]
                && !text(doc, "pid1_success_cursor")?.is_empty()
                && !text(doc, "guard_pid1_success_cursor")?.is_empty()
                && doc["guard_drained"] == true
                && doc["producer_drained"] == true
                && doc["publication_authorized"] == false
                && doc["production_admitted"] == false
                && doc["bank_witness"] == false,
            "E227 namespace process or guard did not drain"
        );
    }
    let mounts = s["bindings"].as_array().context("missing E227 bindings")?;
    let roles = mounts
        .iter()
        .map(|row| text(row, "kind"))
        .collect::<Result<Vec<_>>>()?;
    ensure!(
        roles
            == [
                "genesis",
                "bootstrap",
                "checkpoint_names",
                "index",
                "index",
                "index",
                "predecessor_manifest"
            ],
        "E227 requires all seven immutable mount roles"
    );
    let inputs=mounts.iter().map(|r| Ok(json!({"source":text(r,"path")?,"target":text(r,"destination")?,
        "stamp":[num(r,"device")?,num(r,"inode")?,num(r,"size")?,num(r,"ctime_ns")?,num(r,"mtime_ns")?]}))).collect::<Result<Vec<_>>>()?;
    ensure!(
        profile["inputs"] == json!(inputs)
            && profile["bootstrap_stamp"] == profile["inputs"][1]["stamp"]
            && equal_fields(
                &profile["bootstrap"],
                &mounts[1],
                &["path", "sha256", "device", "inode", "ctime_ns", "mtime_ns"]
            )
            && profile["bootstrap"]["bytes"] == mounts[1]["size"]
            && mounts[1] == p["bootstrap"],
        "E227 input identity, bootstrap or destination changed"
    );
    for (key, index) in [
        ("genesis", 0),
        ("checkpoint_names", 2),
        ("predecessor_manifest", 6),
    ] {
        let row = &mounts[index];
        ensure!(
            profile[key] == json!({"path":row["path"],"sha256":row["sha256"]}),
            "E227 wrong {key} binding"
        );
    }
    Ok(())
}

fn semantics(profile: &Value, source: &Value, cap: &Value, manifest: &Value) -> Result<()> {
    let route = &RETAINED_98265248_V7;
    let sem = &profile["semantic_contract"];
    let observed = &source["observed_checkpoints"];
    let ext = &source["new_segment"];
    ensure!(
        source["schema"] == "foundation-227-98265248-compiler-input-v1"
            && source["bootstrap"] == 98_217_355
            && source["full"] == json!({"positions":47893,"blocks":44900,"skips":2993})
            && source["strict"] == json!({"positions":40250,"blocks":37800,"skips":2450})
            && ext["first_slot"] == 98_257_606
            && ext["last_slot"] == route.last
            && ext["positions"] == 7643
            && ext["blocks"] == 7100
            && ext["skips"] == 543
            && ext["terminal_accounts_hash"] == route.accounts_hash
            && ext["terminal_blockhash"] == route.blockhash
            && ext["terminal_accounts_hash"] == cap["terminal_accounts_hash"]
            && ext["terminal_blockhash"] == cap["terminal_blockhash"]
            && source["previous_raw_start"] == RAW_START
            && source["previous_raw_end"] == RAW_END
            && source["original_strict_unit_succeeded"] == false
            && source["translation_authorized"] == false
            && source["publication_authorized"] == false
            && source["replay_admitted"] == false,
        "E227 wrong source range or authority"
    );
    let cursor = &sem["cursor_lineage"];
    ensure!(
        sem["range"]
            == json!({"bootstrap_slot":98217355,"first_slot":98217356,"last_slot":98265248,
            "end_exclusive":98265249,"positions":47893,"blocks":44900,"skips":2993})
            && sem["required_strict_overlap"] == profile["required_strict_overlap"]
            && sem["required_strict_overlap"]
                == json!({"first_slot":98217356,"last_slot":98257605,
            "positions":40250,"blocks":37800,"skips":2450,"normalization_authorized":false,
            "verified":false,"predecessor_manifest":profile["predecessor_manifest"],
            "raw_write_versions":{"start":RAW_START,"end":RAW_END}})
            && cursor["retained_cold"] == RAW_START
            && cursor["next_extension_starts_at_raw_cursor"] == RAW_END
            && cursor["original_warm"] == 112_106_315_547_u64
            && cursor["arithmetic_difference_only"] == 3_158_681
            && cursor["difference_is_normalization_authority"] == false
            && cursor.get("future_terminal_cursor") == Some(&Value::Null)
            && observed["98217355"]["next_write_version"] == RAW_START
            && observed["98257605"]["next_write_version"] == RAW_END,
        "E227 full coverage or raw overlap boundary changed"
    );
    ensure!(
        profile["epoch"] == 227
            && profile["unit"] == route.unit
            && profile["run_root"] == route.run_root
            && profile["visible_root"] == RETAINED_98265248.run_root
            && profile["bootstrap_slot"] == 98_217_355
            && profile["first_replay_slot"] == 98_217_356
            && profile["first_archive_slot"] == 98_217_356
            && profile["terminal_slot"] == route.last
            && profile["output_positions"] == 47_893
            && profile["finalized_blocks"] == 44_900
            && profile["skips"] == 2_993
            && profile["archive_output_cap_bytes"] == (20_u64 << 30)
            && profile["maximum_root_physical_bytes"] == route.home_bytes()
            && profile["producer_memory_bytes"] == route.producer_memory()
            && profile["tmpfs_bytes"] == route.tmpfs_bytes()
            && profile["guard_memory_bytes"] == GUARD_MEMORY
            && profile["controller_memory_bytes"] == CONTROLLER_MEMORY
            && profile["producer_cpus"] == json!([38, 39, 40, 41])
            && profile["guard_cpus"] == json!([44])
            && profile["controller_cpus"] == json!([45])
            && profile["excluded_siblings"] == json!([102, 103, 104, 105, 106, 107, 108, 109])
            && [
                "production_authorized",
                "publication_authorized",
                "translation_authorized",
                "bank_witness",
                "launch_admitted",
                "strict_overlap_verified"
            ]
            .iter()
            .all(|&key| profile[key] == false)
            && cap["worker_path"] == profile["worker"]["path"]
            && cap["worker_sha256"] == profile["worker"]["sha256"]
            && cap["worker_started"] == false
            && cap["publication_authorized"] == false
            && profile["argv"].as_array().context("E227 argv")?.first()
                == Some(&profile["node"]["path"])
            && cap["argv"] == json!(&profile["argv"].as_array().context("E227 argv")?[1..]),
        "E227 wrong resource envelope, execution path or authority"
    );
    ensure!(
        observed
            .as_object()
            .context("E227 checkpoint object")?
            .len()
            == CHECKPOINTS.len()
            && sem["observed_retained_checkpoints"] == *observed
            && manifest["epoch"] == 227
            && manifest["output_slot_start"] == 98_217_356
            && manifest["output_slot_count"] == 40_250
            && same_checkpoint(&manifest["bootstrap"], &observed["98217355"])
            && same_checkpoint(&manifest["terminal"], &observed["98257605"])
            && same_checkpoint(&cap["overlap_checkpoint"], &observed["98257605"]),
        "E227 retained range, manifest or terminal changed"
    );
    for key in CHECKPOINTS {
        let expected = &observed[key];
        ensure!(
            expected.as_object().context("E227 checkpoint")?.len() == FIELDS.len()
                && expected["slot"] == key.parse::<u64>()?
                && same_checkpoint(&sem["observed_retained_checkpoints"][key], expected),
            "E227 missing checkpoint or changed field at {key}"
        );
    }
    Ok(())
}

fn startup_values(fixture: &Value, permit: &Value, retained: &Value, intent: &Value) -> Result<()> {
    let release = &fixture["release"];
    let checked = permit["verified_guard_samples"]
        .as_object()
        .context("verified E227 startup samples")?;
    ensure!(
        fixture["inert_binary"]["sha256"]
            == "f19e100f406dfa3a0b03bb0c0b8b01c46ba9a71fc94c552818e0fb8305b24df9"
            && !text(fixture, "producer_pid1_success_cursor")?.is_empty()
            && permit["schema"] == "foundation-227-98265248-inert-allow-exit-v1"
            && permit["producer"] == release["producer"]
            && permit["timer"] == release["timer"]
            && permit["timer_drained"] == true
            && permit["guard_drained"] == true
            && permit["guard_plan"] == fixture["guard_plan"]
            && permit["active_sample"] == fixture["first_protected_worker"]
            && permit["actual_historical_worker_started"] == false
            && permit["publication_authorized"] == false
            && permit["inert_child_finished"]["sha256"] == digest(b"closed\n")
            && checked.len() >= 2
            && checked.values().any(|row| *row == release["source_sample"])
            && checked
                .values()
                .any(|row| row["sha256"] == permit["active_sample"]["sha256"]),
        "E227 inert runner exit or guard success not proven"
    );
    let files = retained["files"]
        .as_object()
        .context("E227 fixture originals")?;
    ensure!(
        retained["producer_restarted"] == false
            && files.len() == 8
            && [
                "receipts/startup-consumed.json",
                "receipts/startup-ready.json",
                "output/finished",
                "ledger/historical-worker"
            ]
            .iter()
            .all(|&key| files.contains_key(key))
            && files["output/finished"][7] == permit["inert_child_finished"]["sha256"]
            && files["receipts/startup-ready.json"][7] == release["ready"]["sha256"]
            && intent["original_root"] == RETAINED_98265248_V7.run_root
            && intent["retained"] == json!(Path::new(FIXTURE).join("inert-originals"))
            && intent["files"] == retained["files"],
        "E227 inert fixture retention changed"
    );
    Ok(())
}
fn check_startup_fixture(
    profile: &Value,
    fixture: &Value,
    route: &Scope,
    root: &Path,
) -> Result<()> {
    let invocation = text(fixture, "invocation")?;
    ensure!(
        hex(invocation, 32)
            && binding(&profile["startup_fixture"])?.path == root.join("startup-fixture.json")
            && fixture["schema"]
                == format!("foundation-epoch227-checkpoint-{}-retained-startup-fixture-v7", route.last)
            && fixture["runner_sha256"] == profile["runner"]["sha256"]
            && fixture["issuer_sha256"] == profile["issuer"]["sha256"]
            && fixture["initial_output_empty"] == true
            && fixture["original_run_root_reusable"] == true,
        "epoch 227 retained inert startup fixture identity changed"
    );
    let release = &fixture["release"];
    let producer = &release["producer"];
    let plan_ref = binding(&fixture["guard_plan"])?;
    let active_ref = binding(&fixture["first_protected_worker"])?;
    let startup_ref = binding(&release["published_sample"])?;
    ensure!(
        plan_ref.path == root.join("guard-plan.json")
            && active_ref.path == root.join("active-guard.json")
            && startup_ref.path
                == root
                    .join("startup")
                    .join(invocation)
                    .join("guard-sample.json")
            && release["guard_plan"] == fixture["guard_plan"]
            && release["source_sample"]["sha256"] == startup_ref.sha256
            && producer["unit"] == route.unit
            && producer["producer_invocation_id"] == invocation,
        "epoch 227 retained inert startup did not use its exact invocation and guard"
    );
    let plan = plan_ref.sealed()?;
    let active = active_ref.sealed()?;
    let startup = startup_ref.sealed()?;
    let scope = &plan["epoch227_split_storage"]["scope"];
    let startup_identity = &startup["epoch227_startup"];
    ensure!(
        plan["unit"] == route.unit
            && plan["worker_root"] == route.run_root
            && plan["invocation_id"] == invocation
            && plan["maximum_root_physical_bytes"] == route.home_bytes()
            && plan["receipt_directory"] == json!(root.join("guard-receipts"))
            && scope["main_pid"] == producer["main_pid"]
            && scope["mount_namespace_inode"] == producer["mount_namespace_inode"]
            && num(producer, "main_pid")? > 0
            && num(producer, "main_pid_start_ticks")? > 0
            && num(producer, "mount_namespace_inode")? > 0
            && startup_identity["main_pid"] == producer["main_pid"]
            && startup_identity["main_pid_start_ticks"] == producer["main_pid_start_ticks"]
            && startup_identity["mount_namespace_inode"] == producer["mount_namespace_inode"]
            && [startup, active].iter().all(|sample| {
                sample["plan"] == json!(plan_ref.path)
                    && sample["plan_sha256"] == plan_ref.sha256
                    && sample["producer_invocation_id"] == invocation
                    && sample["guard_sha256"] == profile["guard"]["sha256"]
                    && sample["trip_reason"].is_null()
                    && sample["epoch227_split_storage"]["error"].is_null()
                    && sample["epoch227_split_storage"]["binding"] == plan["epoch227_split_storage"]
            }),
        "epoch 227 retained inert startup lacks compatible live guard samples"
    );
    Ok(())
}

fn startup(profile: &Value, fixture: &Value) -> Result<()> {
    let root = Path::new(FIXTURE);
    check_startup_fixture(profile, fixture, &RETAINED_98265248_V7, root)?;
    alias::fixture(profile,fixture)?;
    let fit_ref=binding(&fixture["fixture_fit"])?;
    ensure!(fit_ref.path==root.join("fixture-fit.json"),"foreign E227 startup fit");
    let fit=fit_ref.sealed()?;
    let assets=binding(&fit["fixture_assets"])?;
    ensure!(assets.path==Path::new(TOOLS).join("asset-bindings.json"),"foreign E227 startup assets");
    assets.sealed()?;
    ensure!(fit["schema"]=="foundation-epoch227-98265248-retained-inert-fixture-fit-v2"
        && fit["guard"]==profile["guard"] && fit["admission_issued"]==true
        && fit["replay_admitted"]==false && fit["publication_authorized"]==false
        && fit["physical_cpus"]==json!([38,44,102,108])
        && fit["producer_memory_bytes"]==(512_u64<<20) && fit["guard_memory_bytes"]==(1_u64<<30)
        && fit["controller_memory_bytes"]==(512_u64<<20) && fit["incremental_disk_bytes"]==(144_u64<<20)
        && fit["tmpfs_virtual_bytes"]==(160_u64<<30) && fit["tmpfs_physical_within_producer_memory"]==true,
        "E227 guarded inert startup fit changed");
    let permit = binding(&fixture["allow_exit"])?;
    let retained = binding(&fixture["retention"])?;
    ensure!(
        permit.path
            == root
                .join("startup")
                .join(text(fixture, "invocation")?)
                .join("allow-exit.json")
            && retained.path == root.join("retention-complete.json"),
        "E227 startup closure path changed"
    );
    let retained = retained.sealed()?;
    let intent = binding(&retained["intent"])?;
    ensure!(
        intent.path == root.join("retention-intent.json"),
        "foreign E227 retention intent"
    );
    startup_values(fixture, &permit.sealed()?, &retained, &intent.sealed()?)
}

fn receipt(doc: &Value, drain: &Value, proof: &Value, prior: &Value) -> Result<()> {
    ensure!(
        hex(text(doc, "verifier_invocation")?, 32)
            && doc["verified"] == true
            && doc["full_poh_verified"] == true
            && doc["producer_invocation"] == prior["producer_invocation"]
            && doc["terminal"] == prior["terminal"]
            && drain["verifier_invocation"] == doc["verifier_invocation"]
            && drain["completion"] == *proof
            && drain["guarded_producer_closed"] == true
            && drain["verifier_drained"] == true
            && drain["publication_authorized"] == false
            && doc["publication_authorized"] == false
            && !text(drain, "pid1_success_cursor")?.is_empty(),
        "E227 prior completion or drain mismatch"
    );
    Ok(())
}

fn recovery(
    prior: &Value,
    full: &Value,
    strict: &Value,
    drain: &Value,
    result: &Value,
    close: &Value,
    failure: &Value,
) -> Result<()> {
    receipt(strict, drain, &prior["strict"], prior)?;
    ensure!(
        prior["original_unit_succeeded"] == false
            && prior["terminal_raw_next_write_version"] == RAW_END
            && failure["schema"] == "foundation-epoch227-98257605-strict-timeout-v1"
            && failure["timed_out_seconds"] == 1710
            && failure["no_cgroup"] == true
            && failure["strict_verified"] == false
            && failure["publication_authorized"] == false
            && failure["attempt"]["Id"] == "qa-foundation-227-98257605-private-overlap-v1.service"
            && failure["attempt"]["InvocationID"] == "a238f994f2574c51b482f4a0d2a85b1d"
            && failure["attempt"]["MainPID"] == "0"
            && failure["attempt"]["ControlGroup"] == ""
            && failure["full_poh"]
                == json!({"path":Path::new(FULL_DRAIN.0).with_file_name("completion.json"),"sha256":FULL_SHA})
            && failure["full_drain"] == prior["full_drain"]
            && strict["failed_invocation"] == failure["attempt"]["InvocationID"]
            && strict["verifier_invocation"] != strict["failed_invocation"]
            && strict["original_unit_succeeded"] == false
            && drain["original_unit_succeeded"] == false
            && strict["failure"] == prior["original_failure"]
            && strict["failure"] == drain["failure"]
            && strict["normalization_authorized"] == false
            && strict["strict_overlap_verified"] == true
            && strict["full_poh"]
                == json!({"completion":prior["full"],"drain":prior["full_drain"]})
            && strict["full_poh"] == drain["full_poh"]
            && drain["normalization_authorized"] == false
            && strict["strict_overlap"] == prior["strict_result"]
            && strict["strict_overlap"] == drain["strict_overlap"]
            && close["worker_invocation"] == strict["verifier_invocation"]
            && close["verification"] == prior["strict_drain"]
            && close["strict"] == prior["strict_result"]
            && close["terminal"] == prior["terminal"]
            && close["publication_authorized"] == false
            && close["worker_success"]["__CURSOR"] == drain["pid1_success_cursor"],
        "E227 strict timeout was not preserved with an independent successful recovery"
    );
    ensure!(
        result["normalization_authorized"] == false
            && result["publication_authorized"] == false
            && result["strict_overlap_accepted"] == true
            && result["positions"] == 32_214
            && result["blocks"] == 30_300
            && result["skips"] == 1_914
            && result["raw_write_versions"] == json!({"start":RAW_START,"end":112208418753_u64})
            && result["successor_verification"] == prior["full"]
            && result["successor_drain"] == prior["full_drain"]
            && result["successor_terminal"] == prior["terminal"]
            && result["successor_invocation"] == prior["producer_invocation"]
            && result["successor_archive"] == prior["archive"]
            && result["successor_archive"]["path"] == full["archive"]["path"]
            && result["successor_archive"]["sha256"] == full["archive"]["sha256"]
            && result["plan"] == strict["comparison_plan"]
            && result["plan"] == prior["comparison_plan"],
        "E227 recovered strict comparison changed its original verified prefix"
    );
    Ok(())
}

fn prior_receipts(profile: &Value, source: &Value, prior: &Value, launch: &Bound) -> Result<Bound> {
    let route = &RETAINED_98257605;
    ensure!(
        launch.path == Path::new(route.state).join("launch.json")
            && launch.sha256 == "f2ecbdd5972c386337ff0849791ec8f7d7c382aef95efbafd220c12a7ac74f7b"
            && prior["launch"] == json!(launch)
            && profile["previous_recovery"]
                == json!({"predecessor":source["predecessor"],"full_drain":FULL_DRAIN.1,
            "strict_recovery_drain":STRICT_DRAIN.1,"original_strict_unit_succeeded":false})
            && source["full_drain"] == FULL_DRAIN.1
            && source["strict_recovery_drain"] == STRICT_DRAIN.1,
        "E227 wrong predecessor identity or provenance"
    );
    for (current, old) in [
        ("predecessor_terminal", "terminal"),
        ("predecessor_verification", "full"),
        ("predecessor_poh_drain", "full_drain"),
        ("predecessor_strict_overlap", "strict_result"),
        ("predecessor_strict_recovery", "strict"),
        ("predecessor_strict_drain", "strict_drain"),
        ("predecessor_strict_collector", "collector_closure"),
        ("predecessor_strict_original_failure", "original_failure"),
    ] {
        ensure!(
            !prior[old].is_null() && profile[current] == prior[old],
            "E227 changed {old}"
        );
    }
    let prior_launch = launch.sealed()?;
    let old = pinned(
        &profile["predecessor_profile"],
        Path::new(route.state).join("profile.json"),
        "bd7d33df9b267eddee6a355687de15c9627fc7c0c7cc8023baef45a8063d4bc0",
    )?;
    ensure!(
        prior_launch["profile"] == profile["predecessor_profile"]
            && equal_fields(
                profile,
                &old,
                &[
                    "bootstrap",
                    "bootstrap_stamp",
                    "genesis",
                    "bootstrap_footprint"
                ]
            ),
        "E227 prior retained bootstrap identity changed"
    );
    let proof = binding(&prior["full"])?;
    let full =
        check_predecessor_verification(route, &proof, launch, &prior_launch, FULL_SHA, 37_800)?;
    let full_drain = pinned(&prior["full_drain"], FULL_DRAIN.0, FULL_DRAIN.1)?;
    receipt(&full, &full_drain, &prior["full"], prior)?;
    ensure!(
        full["positions"] == 40_250
            && full["skipped_slots"] == 2_450
            && full["manifest"]["sha256"] == profile["predecessor_manifest"]["sha256"]
            && full["manifest"]["sha256"] == prior["manifest"]["sha256"],
        "E227 incomplete predecessor"
    );
    let drain = pinned(&prior["strict_drain"], STRICT_DRAIN.0, STRICT_DRAIN.1)?;
    let strict = pinned(
        &prior["strict"],
        Path::new(STRICT_DRAIN.0).with_file_name("completion.json"),
        "54ce74d477c495b9014a725e4fcf4a8bde7a54a8b214ecf0c1bc8aed4d4f1f60",
    )?;
    let result = pinned(
        &prior["strict_result"],
        Path::new(STRICT_DRAIN.0).with_file_name("result.json"),
        "41209c92a63eb4bb7eeb77e7481cd64dbf1b355eb7beccac6d01db1d6a184c76",
    )?;
    recovery(
        prior,
        &full,
        &strict,
        &drain,
        &result,
        &original(&prior["collector_closure"], CLOSURE)?,
        &original(&prior["original_failure"], FAILURE)?,
    )?;
    Ok(proof)
}

pub(super) fn check_profile(
    profile: &Value,
    cap: &Value,
    fixture: &Value,
    launch: &Bound,
) -> Result<Bound> {
    let route = &RETAINED_98265248_V7;
    let p = original(&profile["prerequisites"], (PREREQS,text(&profile["prerequisites"],"sha256")?))?;
    let source = pinned(
        &profile["source"],
        Path::new(TOOLS).join("source-preparation.json"),
        SOURCE_SHA,
    )?;
    let namespace = pinned(
        &profile["namespace_preflight"],
        DENIAL,
        "7955755c6542feb0d2810c8ccc2e368af16351de426824f963c676b8dcd050e0",
    )?;
    let scope = pinned(
        &profile["namespace_scope"],
        Path::new(DENIAL).with_file_name("scope.json"),
        text(&profile["namespace_scope"], "sha256")?,
    )?;
    let eof = pinned(
        &profile["copied_worker_eof_drain"],
        EOF_DRAIN,
        text(&profile["copied_worker_eof_drain"], "sha256")?,
    )?;
    namespace_values(profile, cap, &p, &namespace, &eof, &scope)?;
    alias::denial(&namespace)?;
    let manifest = pinned(
        &profile["predecessor_manifest"],
        Path::new(RUNTIME).join("predecessor-segment.json"),
        "f8a102d894f9c1b16d6f489ce884a5f5d5a76e0637a9a66052e1e7043df6181d",
    )?;
    ensure!(
        binding(&profile["checkpoint_names"])?.path == Path::new(RUNTIME).join("epoch-hashes.txt")
            && binding(&profile["runner"])?.path
                == Path::new(TOOLS).join("epoch227_checkpoint_startup.py")
            && binding(&profile["issuer"])?.path
                == Path::new(TOOLS).join("epoch227_split_startup.py")
            && binding(&profile["capability"])?.path
                == Path::new(route.state).join("capability.json"),
        "E227 foreign runtime or startup tool"
    );
    semantics(profile, &source, cap, &manifest)?;
    let guard_path = Path::new(route.guard_binary);
    let guard_sha=option_env!("JETSTREAMER_EPOCH227_98265248_V7_GUARD_SHA256").context("compile with the actual qualified V7 guard digest")?;
    let guard_build_sha=option_env!("JETSTREAMER_EPOCH227_98265248_V7_GUARD_ACCEPTANCE_SHA256").context("compile with the actual V7 guard acceptance")?;
    let guard=pinned(&profile["guard_acceptance"],guard_path.parent().context("guard output")?.parent().context("guard kit")?.join("accepted-build.json"),guard_build_sha)?;
    let drain=pinned(&guard["verified_drain"],guard_path.parent().unwrap().parent().unwrap().join("verified-drain.json"),text(&guard["verified_drain"],"sha256")?)?;
    ensure!(guard["schema"]=="foundation-227-98265248-guard-build-accepted-v7"
        && guard["prerequisites"]==json!(Bound::new("/home/ubuntu/.jetstreamer-private/227-retained-98265248-receipts-v1/startup-prerequisites.json","dc6473232d654032b867aa5294d7a838a0dcea94d5b708ec1876ba5618f46639"))
        && guard["prior_guard"]==json!(Bound::new("/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-guard-build-dec13-v4/accepted-build.json","814e613dc53ad70745e8d1457c70af42c30b99133823cf86e0838504802b2cad"))
        && guard["failed_fixture"]==json!(Bound::new("/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-v6-inert-startup-guard-failure-dec13-v1/failure.json","afe972c3c3f7200c7f589f3d4e7019dada3cea3442ffce5e38ae2f20e2bf5522"))
        && guard["tests_passed"]==true && guard["cgroup_drained"]==true && drain["cgroup_gone"]==true
        && hex(text(&guard,"invocation_id")?,32) && guard["invocation_id"] != "0".repeat(32) && guard["invocation_id"]==drain["invocation_id"]
        && guard["production_admitted"]==false && guard["publication_authorized"]==false
        && guard["guard"]==profile["guard"] && guard["guard"]==json!(Bound::new(guard_path,guard_sha))
        && profile["runtime_guard_qualification"]==json!({"acceptance":profile["guard_acceptance"],"drain":guard["verified_drain"],"guard":profile["guard"],"invocation_id":guard["invocation_id"]}),
        "E227 V7 guard did not qualify against the exact bootstrap producer and private alias");
    let guard_root = guard_path.parent().unwrap().parent().unwrap();
    let deployment = &profile["guard_deployment"];
    let sealed = pinned(&deployment["seal"], guard_root.join("deployment-seal-receipt.json"), text(&deployment["seal"], "sha256")?)?;
    let recipe = pinned(&deployment["recipe"], guard_root.join("compiler-recipe.json"), text(&deployment["recipe"], "sha256")?)?;
    let publication = pinned(&deployment["publication"], guard_root.join("source-publication.json"), text(&deployment["publication"], "sha256")?)?;
    let admitted = pinned(&deployment["admission"], guard_root.join("admission.json"), text(&deployment["admission"], "sha256")?)?;
    let controls = pinned(&deployment["controls"], guard_root.join("controls-binding.json"), text(&deployment["controls"], "sha256")?)?;
    ensure!(deployment["acceptance"] == profile["guard_acceptance"]
        && deployment["recipe"] == guard["recipe"] && deployment["publication"] == recipe["publication"]
        && sealed["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
        && sealed["destination"] == guard_root.to_str().context("guard kit utf8")?
        && sealed["sealer_sha256"] == "2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"
        && ["remote_mutations", "r2_mutations", "publication_authorized", "replay_launch_authorized"].iter().all(|k| sealed[*k] == false)
        && sealed["members"].as_array().context("guard deployment members")?.len() == 38
        && recipe["source_revision"] == guard["source_revision"] && publication["revision"] == guard["source_revision"]
        && publication["remote_contained"] == true && publication["publication_authorized"] == false
        && admitted["recipe"] == deployment["recipe"] && admitted["source_publication"] == deployment["publication"]
        && admitted["controls"]["controls"] == controls && admitted["control_pair"]["activation"] == controls,
        "E227 V7 guard deployment does not match its actual accepted compiler");
    retained98233224::check_bootstrap(&profile["bootstrap"])?;
    startup(profile, fixture)?;
    prior_receipts(
        profile,
        &source,
        &original(&source["predecessor"], PREVIOUS)?,
        launch,
    )
}

fn event_values(row: &Value, unit: &str, iid: &str, boot: &str, cursor: &str) -> Result<()> {
    ensure!(
        hex(boot, 32)
            && hex(iid, 32)
            && cursor
                .split(';')
                .any(|s| s.strip_prefix("b=") == Some(boot))
            && row["UNIT"] == unit
            && row["INVOCATION_ID"] == iid
            && row["_BOOT_ID"] == boot
            && row["__CURSOR"] == cursor
            && row["_PID"] == "1"
            && row["_UID"] == "0"
            && row["MESSAGE_ID"] == "7ad2d189f7e94e70a38c781354912448",
        "E227 retained predecessor PID1 success changed"
    );
    Ok(())
}

fn success(n: &mut Native, unit: &str, iid: &str, boot: &str, cursor: &str) -> Result<()> {
    ensure!(
        hex(boot, 32) && hex(iid, 32),
        "invalid retained E227 identity"
    );
    let rows = n.run(
        "/usr/bin/journalctl",
        &[
            &format!("--boot={boot}"),
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={unit}"),
            &format!("INVOCATION_ID={iid}"),
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ],
    )?;
    let event: Value =
        serde_json::from_slice(&rows).context("retained E227 predecessor PID1 success")?;
    event_values(&event, unit, iid, boot, cursor)
}

pub(in super::super) fn require_predecessor(n: &mut Native, inputs: &Value) -> Result<()> {
    let route = &RETAINED_98257605;
    require_guard_drained(n, route)?;
    for name in [
        route.unit,
        route.controller,
        FULL,
        STRICT,
        COLLECT,
        "foundation-227-98257605-private-verification-dispatch-v1.service",
        "foundation-227-98257605-private-verification-collect-v1.service",
        "foundation-227-98257605-private-overlap-dispatch-v1.service",
        "qa-foundation-227-98257605-private-overlap-v1.service",
        "foundation-227-98257605-private-overlap-collect-v1.service",
        "foundation-227-98257605-strict-recovery-dispatch-v1.service",
    ] {
        let row = n.show_fields(name, "Id,ActiveState,MainPID,ControlPID,ControlGroup,Job")?;
        ensure!(
            drained(&row, name) && row["ControlPID"] == "0",
            "E227 predecessor still owns {name}"
        );
    }
    let full = Bound::new(FULL_DRAIN.0, FULL_DRAIN.1).sealed()?;
    let strict = Bound::new(STRICT_DRAIN.0, STRICT_DRAIN.1).sealed()?;
    let close = original(&inputs["predecessor_strict_collector"], CLOSURE)?;
    ensure!(
        inputs["predecessor_full_poh"] == full["completion"]
            && full["completion"]["sha256"] == FULL_SHA
            && inputs["predecessor_strict_recovery"] == strict["completion"]
            && strict["original_unit_succeeded"] == false
            && strict["full_poh"]["completion"] == full["completion"],
        "E227 predecessor full verification or strict recovery substitution"
    );
    for (name, row) in [(FULL, &full), (STRICT, &strict)] {
        success(
            n,
            name,
            text(row, "verifier_invocation")?,
            text(row, "boot_id")?,
            text(row, "pid1_success_cursor")?,
        )?;
    }
    let end = &close["collector_end"];
    success(
        n,
        COLLECT,
        text(&close, "collector_invocation")?,
        text(end, "_BOOT_ID")?,
        text(end, "__CURSOR")?,
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    fn source() -> Value {
        let bytes = include_bytes!(
            "../../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_retained/source-preparation.json"
        );
        assert_eq!(digest(bytes), SOURCE_SHA);
        serde_json::from_slice(bytes).unwrap()
    }
    fn synthetic() -> (Value, Value, Value, Value) {
        let source = source();
        let route = &RETAINED_98265248_V7;
        let checkpoints = &source["observed_checkpoints"];
        let overlap = json!({"first_slot":98217356,"last_slot":98257605,"positions":40250,"blocks":37800,
            "skips":2450,"normalization_authorized":false,"verified":false,"predecessor_manifest":{"path":"test"},
            "raw_write_versions":{"start":RAW_START,"end":RAW_END}});
        let mut profile = json!({"unit":route.unit,"run_root":route.run_root,"visible_root":RETAINED_98265248.run_root,"epoch":227,"argv":["node","test"],
            "worker":{"path":"worker","sha256":"test"},"node":{"path":"node"},
            "bootstrap_slot":98217355,"first_replay_slot":98217356,"first_archive_slot":98217356,"terminal_slot":98265248,
            "output_positions":47893,"finalized_blocks":44900,"skips":2993,"archive_output_cap_bytes":20_u64<<30,
            "maximum_root_physical_bytes":route.home_bytes(),"producer_memory_bytes":208_u64<<30,
            "tmpfs_bytes":160_u64<<30,"guard_memory_bytes":1_u64<<30,"controller_memory_bytes":512_u64<<20,
            "producer_cpus":[38,39,40,41],"guard_cpus":[44],"controller_cpus":[45],"excluded_siblings":[102,103,104,105,106,107,108,109],
            "translation_authorized":false,"bank_witness":false,"strict_overlap_verified":false,"launch_admitted":false,
            "production_authorized":false,"publication_authorized":false,"required_strict_overlap":overlap,
            "predecessor_manifest":{"path":"test"}});
        profile["semantic_contract"] = json!({"observed_retained_checkpoints":checkpoints,
            "range":{"bootstrap_slot":98217355,"first_slot":98217356,"last_slot":98265248,"end_exclusive":98265249,
                "positions":47893,"blocks":44900,"skips":2993},
            "required_strict_overlap":overlap,"cursor_lineage":{"retained_cold":RAW_START,"next_extension_starts_at_raw_cursor":RAW_END,
                "original_warm":112106315547_u64,"arithmetic_difference_only":3158681,
                "future_terminal_cursor":null,"difference_is_normalization_authority":false}});
        let cap = json!({"argv":["test"],"worker_started":false,"publication_authorized":false,"worker_path":"worker","worker_sha256":"test",
            "overlap_checkpoint":checkpoints["98257605"],"terminal_accounts_hash":route.accounts_hash,"terminal_blockhash":route.blockhash});
        let manifest = json!({"epoch":227,"output_slot_start":98217356,"output_slot_count":40250,
            "bootstrap":checkpoints["98217355"],"terminal":checkpoints["98257605"]});
        (profile, source, cap, manifest)
    }
    #[test]
    fn retained_98265248_v7_exact_placement_preserves_every_predecessor() {
        let r = &RETAINED_98265248_V7;
        assert_eq!(by_unit(r.unit).unwrap().last, r.last);
        assert_eq!(by_flag(r.quote_flag).unwrap().unit, r.unit);
        assert_eq!(r.checkpoint_start(), (98_217_355, 98_217_356, 98_217_356));
        assert_eq!(r.last - r.checkpoint_start().2 + 1, 47_893);
        assert_eq!(r.memory(), (209 << 30) + (512 << 20));
        assert_eq!(r.home_bytes(), (20 << 30) + (80 << 20));
        assert_eq!(r.disk(), (30 << 30) + (208 << 20));
        assert_eq!(r.tmpfs_bytes(), 160 << 30);
        assert_eq!(r.producer_cpus(), "38-41");
        assert_eq!(r.quote_width(), 6);
        for route in ROUTES {
            let cpus = units::parse_cpu_list(route.cpu_group().0).unwrap();
            assert_eq!(cpus.len(), route.quote_width(), "{}", route.unit);
            if ![r.unit, RETAINED_98265248.unit].contains(&route.unit) {
                assert_eq!(route.quote_width(), 10);
            }
        }
        assert_eq!(
            r.cpu_group(),
            ("38-41,44-45", "38-41,44-45,102-105,108-109")
        );
        assert_eq!(r.guard_cpu(), 44);
        assert_eq!(r.controller_cpu(), ("45", "45,109"));
        assert_eq!(RETAINED_98257605.disk(), (16 << 30) + (96 << 20));
        assert_eq!(RETAINED_98257605.producer_cpus(), "16-19,28-31");
        assert_eq!(RETAINED_98257605.guard_cpu(), 26);
        assert_eq!(RETAINED_98257605.controller_cpu(), ("27", "27,91"));
    }
    #[test]
    fn retained_98265248_v7_rejects_any_raw_field_or_missing_checkpoint() {
        let (p, s, c, m) = synthetic();
        semantics(&p, &s, &c, &m).unwrap();
        for key in CHECKPOINTS {
            for field in FIELDS {
                let mut changed = p.clone();
                changed["semantic_contract"]["observed_retained_checkpoints"][key][field] =
                    Value::Null;
                assert!(
                    semantics(&changed, &s, &c, &m).is_err(),
                    "accepted {key} {field}"
                );
            }
        }
        for field in FIELDS {
            let mut cap = c.clone();
            cap["overlap_checkpoint"][field] = Value::Null;
            assert!(semantics(&p, &s, &cap, &m).is_err());
            for k in ["bootstrap", "terminal"] {
                let mut changed = m.clone();
                changed[k].as_object_mut().unwrap().remove(field);
                assert!(semantics(&p, &s, &c, &changed).is_err());
            }
        }
    }
    #[test]
    fn retained_98265248_v7_rejects_translation_and_coverage_or_budget_drift() {
        let (p, s, c, m) = synthetic();
        semantics(&p, &s, &c, &m).unwrap();
        for (k, v) in [
            ("/required_strict_overlap/verified", json!(true)),
            ("/strict_overlap_verified", json!(true)),
            (
                "/required_strict_overlap/raw_write_versions/end",
                json!(RAW_END - 1),
            ),
            (
                "/semantic_contract/cursor_lineage/future_terminal_cursor",
                json!(RAW_END),
            ),
            (
                "/semantic_contract/cursor_lineage/difference_is_normalization_authority",
                json!(true),
            ),
            ("/semantic_contract/range/positions", json!(40250)),
            ("/translation_authorized", json!(true)),
            ("/publication_authorized", json!(true)),
            ("/launch_admitted", json!(true)),
            ("/archive_output_cap_bytes", json!(16_u64 << 30)),
            ("/producer_cpus", json!([38, 39, 40, 41, 42, 43])),
            ("/guard_cpus", json!([26])),
            ("/tmpfs_bytes", json!(128_u64 << 30)),
        ] {
            let mut changed = p.clone();
            *changed.pointer_mut(k).unwrap() = v;
            assert!(semantics(&changed, &s, &c, &m).is_err(), "accepted {k}");
        }
    }
    #[test]
    fn retained_98265248_v7_requires_exact_prior_boot_cursor_and_unit() {
        let boot = "6d947943ee2d44eaa0b5bf86f46c9f1f";
        let iid = "cdd0e16bc5374851bbfd365de73b3ac8";
        let cursor = format!("s=retained;b={boot};i=fixture");
        let event = json!({"_BOOT_ID":boot,"_PID":"1","_UID":"0","UNIT":STRICT,"__CURSOR":cursor,
            "INVOCATION_ID":iid,"MESSAGE_ID":"7ad2d189f7e94e70a38c781354912448"});
        event_values(&event, STRICT, iid, boot, &cursor).unwrap();
        assert!(event_values(&event, FULL, iid, boot, &cursor).is_err());
        for key in [
            "_BOOT_ID",
            "_PID",
            "_UID",
            "UNIT",
            "__CURSOR",
            "INVOCATION_ID",
            "MESSAGE_ID",
        ] {
            let mut changed = event.clone();
            changed[key] = json!("foreign");
            assert!(event_values(&changed, STRICT, iid, boot, &cursor).is_err());
        }
    }
    #[test]
    #[ignore = "requires the actual accepted guard, namespace and inert startup"]
    fn retained_98265248_v7_revalidates_real_profile_and_both_namespace_paths() {
        let path = Path::new(RETAINED_98265248_V7.state).join("profile.json");
        let reference = Bound::new(&path, hash(&path).unwrap());
        let evidence = inputs(&RETAINED_98265248_V7, &reference).unwrap();
        let profile = reference.sealed().unwrap();
        let p = original(&profile["prerequisites"], (PREREQS,text(&profile["prerequisites"],"sha256").unwrap())).unwrap();
        let d = binding(&p["namespace_preflight"])
            .unwrap()
            .sealed()
            .unwrap();
        let s = binding(&p["namespace_scope"]).unwrap().sealed().unwrap();
        let eof = binding(&p["copied_worker_eof_drain"])
            .unwrap()
            .sealed()
            .unwrap();
        let cap = &s["expected_capability"];
        namespace_values(&profile, cap, &p, &d, &eof, &s).unwrap();
        for key in [
            "worker_started",
            "copied_worker_eof_qualified",
            "stdin_bytes_sent",
            "privileges_dropped",
            "replay_requested",
            "initialize_request_sent",
            "producer_drained",
            "guard_drained",
            "negative_fixture",
            "stdout",
            "parent_drain",
        ] {
            let mut changed = eof.clone();
            changed[key] = Value::Null;
            assert!(
                namespace_values(&profile, cap, &p, &d, &changed, &s).is_err(),
                "accepted absent EOF {key}"
            );
        }
        for key in [
            "kernel_worker_execve_errno",
            "worker_started",
            "invocation",
            "host_retry_root_absent",
            "private_alias_drained",
            "original_host_preserved",
            "alias",
            "guard_pid1_success_cursor",
        ] {
            let mut changed = d.clone();
            changed[key] = Value::Null;
            assert!(
                namespace_values(&profile, cap, &p, &changed, &eof, &s).is_err(),
                "accepted absent denial {key}"
            );
        }
        for i in 0..7 {
            let mut changed = s.clone();
            changed["bindings"][i]["inode"] = json!(0);
            assert!(namespace_values(&profile, cap, &p, &d, &eof, &changed).is_err());
        }
        assert_eq!(
            evidence["copied_worker_eof_drain"],
            profile["copied_worker_eof_drain"]
        );
        assert_eq!(
            evidence["predecessor_strict_collector"],
            profile["predecessor_strict_collector"]
        );
    }
    #[test]
    #[ignore = "requires sealed predecessor strict recovery with the original timeout"]
    fn retained_98265248_v7_rejects_erasure_or_relabeling_of_the_original_timeout() {
        let prior = original(&source()["predecessor"], PREVIOUS).unwrap();
        let doc = |key: &str| binding(&prior[key]).unwrap().sealed().unwrap();
        let (full, strict, drain, result) = (
            doc("full"),
            doc("strict"),
            doc("strict_drain"),
            doc("strict_result"),
        );
        let close = original(&prior["collector_closure"], CLOSURE).unwrap();
        let failure = original(&prior["original_failure"], FAILURE).unwrap();
        recovery(&prior, &full, &strict, &drain, &result, &close, &failure).unwrap();
        for key in [
            "original_unit_succeeded",
            "failure",
            "verified",
            "normalization_authorized",
            "verifier_invocation",
            "strict_overlap",
            "full_poh",
            "comparison_plan",
            "strict_overlap_verified",
            "terminal",
            "producer_invocation",
        ] {
            let mut changed = strict.clone();
            changed[key] = Value::Null;
            assert!(
                recovery(&prior, &full, &changed, &drain, &result, &close, &failure).is_err(),
                "accepted absent {key}"
            );
        }
        let mut changed = drain.clone();
        changed["original_unit_succeeded"] = json!(true);
        assert!(recovery(&prior, &full, &strict, &changed, &result, &close, &failure).is_err());
        for key in [
            "positions",
            "blocks",
            "raw_write_versions",
            "normalization_authorized",
            "successor_archive",
            "successor_verification",
        ] {
            let mut changed = result.clone();
            changed[key] = Value::Null;
            assert!(recovery(&prior, &full, &strict, &drain, &changed, &close, &failure).is_err());
        }
    }
}
