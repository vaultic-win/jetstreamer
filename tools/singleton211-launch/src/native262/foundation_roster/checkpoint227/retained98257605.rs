//! Exact retained bootstrap, namespace and startup contract for the next 227 span.
use super::*;

const FIXTURE: &str =
    "/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-startup-fixture-v1";
const TOOLS: &str = "/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-fixture-tools-v1";
const RUNTIME: &str =
    "/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-runtime-inputs-v1";
const NAMESPACE: &str =
    "/var/lib/jetstreamer/horizon227-98257605-retained-workerless-dec12-v1/verified-drain.json";
const NAMESPACE_SHA: &str = "e809c24bdd651213cfb05171aebebe57fc374d54a19e26eb2a62f3411a8f8db7";
const SCOPE_SHA: &str = "773a3db6cd6402c77f05854fb6eb59d1749b2d88f39def53e83a96c0db1ab91a";
const SOURCE_SHA: &str = "d899b6d8966584e23f2bfc3df03dd8c422b05a627c56bfbe9d4d18aab4745d49";
const GUARD_SHA: &str = "6266b63f12370a39e9586b98c0cad5e42f3f7e792ef16ee9a94b7be48c7446b1";
const GUARD_ACCEPTANCE_SHA: &str =
    "e8a14737c16c497bfb6a3adaa3261326b7ace5943ae501ba22ee47b24c781787";
const POH_SHA: &str = "247b17d24d6d0c7549905798bc0455964cc6fcf313fa6596a0dc1a012daed8e6";
const POH_DRAIN_SHA: &str = "84ca266003d5913ade9bef90736e56b19868dd7514cc72aeaa1261ecd7899c4c";
const PREDECESSOR_LAUNCH_SHA: &str =
    "961eb5bc2d92e4a3dde3d320447e37aa249ee2102882b4b3d7b8aaff77cd9b58";
const VERIFIER: &str = "qa-foundation-227-98249569-private-verification-v1.service";
const CHECKPOINT_FIELDS: &[&str] = &[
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

fn same_checkpoint(actual: &Value, expected: &Value) -> bool {
    CHECKPOINT_FIELDS.iter().all(|field| {
        !expected[*field].is_null()
            && !actual[*field].is_null()
            && actual[*field] == expected[*field]
    })
}

fn check_namespace_values(
    profile: &Value,
    capability: &Value,
    drain: &Value,
    scope: &Value,
) -> Result<()> {
    ensure!(
        drain["schema"] == "foundation-227-98257605-retained-namespace-drain-v1"
            && drain["invocation"] == "839dabc06b8242748921c4cad2e54899"
            && !text(drain, "pid1_success_cursor")?.is_empty()
            && drain["scope"] == profile["namespace_scope"]
            && drain["scope"]["sha256"] == SCOPE_SHA
            && drain["producer_drained"] == true
            && drain["guard_drained"] == true
            && drain["bootstrap_copy_completed_before_denial"] == true
            && drain["kernel_worker_execve_errno"] == "EACCES"
            && drain["worker_started"] == false
            && drain["bank_witness"] == false
            && drain["production_admitted"] == false
            && drain["publication_authorized"] == false
            && drain["node"] == profile["node"]
            && drain["worker"] == profile["worker"]
            && drain["node"]["sha256"]
                == "6b0b6c78f1634da694f3ebc17d6ddfded64a35bd311a504a1e51f779fb57841c"
            && drain["worker"]["sha256"]
                == "141f213ab0454ccc15bb58f37fc340a409c75ff6b12bb551f3246ef0b6becd81"
            && scope["schema"] == "foundation-227-98257605-retained-workerless-scope-v1"
            && scope["node"] == profile["node"]
            && scope["worker"] == profile["worker"]
            && scope["expected_capability"] == *capability
            && scope["argv"] == profile["argv"]
            && scope["semantic_contract"] == profile["semantic_contract"],
        "epoch 227 next namespace must retain genuine denial, drain and exact accepted runtime"
    );
    let mounts = scope["bindings"]
        .as_array()
        .context("next retained namespace bindings")?;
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
        "epoch 227 next namespace requires all seven exact input roles"
    );
    let inputs = mounts.iter().map(|row| Ok(json!({
        "source": text(row,"path")?, "target": text(row,"destination")?,
        "stamp": [num(row,"device")?,num(row,"inode")?,num(row,"size")?,num(row,"ctime_ns")?,num(row,"mtime_ns")?],
    }))).collect::<Result<Vec<_>>>()?;
    ensure!(
        profile["inputs"] == json!(inputs),
        "epoch 227 next held-input identity changed"
    );
    Ok(())
}

fn check_semantics(
    profile: &Value,
    source: &Value,
    capability: &Value,
    manifest: &Value,
) -> Result<()> {
    let route = &RETAINED_98257605;
    let semantic = &profile["semantic_contract"];
    ensure!(
        source["schema"] == "foundation-epoch227-98257605-retained-source-preparation-v1"
            && semantic["range"] == source["range"]
            && semantic["observed_retained_checkpoints"] == source["observed_retained_checkpoints"]
            && semantic["cursor_lineage"] == source["cursor_lineage"]
            && semantic["required_strict_overlap"] == source["required_strict_overlap"]
            && source["range"]["first_slot"] == 98_217_356
            && source["range"]["last_slot"] == route.last
            && source["range"]["positions"] == 40_250
            && source["range"]["blocks"] == 37_800
            && source["range"]["skips"] == 2_450
            && source["required_strict_overlap"]["positions"] == 32_214
            && source["required_strict_overlap"]["blocks"] == 30_300
            && source["required_strict_overlap"]["skips"] == 1_914
            && source["required_strict_overlap"]["last_slot"] == 98_249_569
            && source["required_strict_overlap"]["verified"] == false
            && source["required_strict_overlap"]["normalization_authorized"] == false
            && source["cursor_lineage"]["difference_is_normalization_authority"] == false
            && source["cursor_lineage"]["future_terminal_cursor"].is_null()
            && source["cursor_lineage"]["retained_cold"] == 112_109_474_228_u64
            && source["cursor_lineage"]["next_extension_starts_at_raw_cursor"]
                == 112_208_418_753_u64
            && source["required_strict_overlap"]["raw_write_versions"]
                == json!({"start":112_109_474_228_u64,"end":112_208_418_753_u64})
            && profile["production_authorized"] == false
            && profile["publication_authorized"] == false
            && profile["launch_admitted"] == false
            && profile["bootstrap"] == source["retained_bootstrap"]
            && profile["bootstrap_slot"] == 98_217_355
            && profile["first_replay_slot"] == 98_217_356
            && profile["first_archive_slot"] == 98_217_356
            && profile["terminal_slot"] == route.last
            && profile["output_positions"] == 40_250
            && profile["finalized_blocks"] == 37_800
            && profile["skips"] == 2_450
            && profile["archive_output_cap_bytes"] == 16_u64 << 30
            && profile["producer_memory_bytes"] == route.producer_memory()
            && profile["guard_memory_bytes"] == GUARD_MEMORY
            && profile["controller_memory_bytes"] == CONTROLLER_MEMORY
            && profile["producer_cpus"] == json!([16,17,18,19,28,29,30,31])
            && profile["guard_cpus"] == json!([26])
            && profile["controller_cpus"] == json!([27])
            && capability["worker_path"] == profile["worker"]["path"]
            && capability["worker_started"] == false
            && capability["publication_authorized"] == false
            && profile["argv"].as_array().context("retained argv")?.first()
                == Some(&profile["node"]["path"])
            && capability["argv"]
                == json!(&profile["argv"].as_array().context("retained argv")?[1..])
            && manifest["epoch"] == 227
            && manifest["output_slot_start"] == 98_217_356
            && manifest["output_slot_count"] == 32_214,
        "epoch 227 next range, cursor, memory or strict-overlap contract changed"
    );
    let checkpoints = &source["observed_retained_checkpoints"];
    for slot in ["98217355", "98225281", "98233224", "98241655", "98249569"] {
        ensure!(
            same_checkpoint(
                &semantic["observed_retained_checkpoints"][slot],
                &checkpoints[slot]
            ),
            "epoch 227 next profile omitted or altered an observed checkpoint field"
        );
    }
    ensure!(
        same_checkpoint(&manifest["bootstrap"], &checkpoints["98217355"])
            && same_checkpoint(&manifest["terminal"], &checkpoints["98249569"])
            && same_checkpoint(&capability["overlap_checkpoint"], &checkpoints["98249569"]),
        "epoch 227 next manifest or runtime changed a ten-field cold checkpoint"
    );
    Ok(())
}

pub(super) fn check_profile(
    profile: &Value,
    capability: &Value,
    fixture: &Value,
    launch: &Bound,
) -> Result<Bound> {
    let source_ref = binding(&profile["source"])?;
    let namespace_ref = binding(&profile["namespace_preflight"])?;
    let scope_ref = binding(&profile["namespace_scope"])?;
    let guard_ref = binding(&profile["guard_acceptance"])?;
    ensure!(
        source_ref.path == Path::new(TOOLS).join("source-preparation.json")
            && source_ref.sha256 == SOURCE_SHA
            && namespace_ref.path == Path::new(NAMESPACE)
            && namespace_ref.sha256 == NAMESPACE_SHA
            && scope_ref.path == Path::new(NAMESPACE).with_file_name("scope.json")
            && scope_ref.sha256 == SCOPE_SHA
            && guard_ref.path
                == Path::new(RETAINED_98257605.guard_binary)
                    .parent()
                    .context("guard output")?
                    .parent()
                    .context("guard kit")?
                    .join("accepted-build.json")
            && guard_ref.sha256 == GUARD_ACCEPTANCE_SHA
            && profile["guard"]["sha256"] == GUARD_SHA
            && binding(&profile["guard"])?.path == Path::new(RETAINED_98257605.guard_binary)
            && launch.path == Path::new(RETAINED_98249569.state).join("launch.json")
            && launch.sha256 == PREDECESSOR_LAUNCH_SHA,
        "epoch 227 next accepted source, namespace, guard or predecessor changed"
    );
    let source = source_ref.sealed()?;
    let namespace = namespace_ref.sealed()?;
    let scope = scope_ref.sealed()?;
    let guard = guard_ref.sealed()?;
    ensure!(
        guard["cgroup_drained"] == true
            && guard["tests_passed"] == true
            && !text(&guard, "pid1_success_cursor")?.is_empty()
            && guard["guard"] == profile["guard"],
        "epoch 227 next guard compiler was not actually accepted and drained"
    );
    check_namespace_values(profile, capability, &namespace, &scope)?;
    let manifest_ref = binding(&profile["predecessor_manifest"])?;
    ensure!(
        manifest_ref.path == Path::new(RUNTIME).join("predecessor-segment.json")
            && manifest_ref.sha256 == source["evidence"]["predecessor_manifest"]["sha256"]
            && profile["checkpoint_names"]["path"]
                == json!(Path::new(RUNTIME).join("epoch-hashes.txt"))
            && profile["checkpoint_names"]["sha256"]
                == source["evidence"]["checkpoint_names"]["sha256"],
        "epoch 227 next sealed runtime metadata changed"
    );
    check_semantics(profile, &source, capability, &manifest_ref.sealed()?)?;
    let proof = binding(&profile["predecessor_verification"])?;
    let strict_ref = binding(&profile["predecessor_strict_overlap"])?;
    let poh_drain_ref = binding(&profile["predecessor_poh_drain"])?;
    ensure!(
        profile["predecessor_launch"] == source["evidence"]["predecessor_launch"]
            && json!(proof) == source["evidence"]["predecessor_full_poh_completion"]
            && json!(strict_ref) == source["evidence"]["earlier_strict24300_result"]
            && json!(poh_drain_ref) == source["evidence"]["predecessor_full_poh_drain"]
            && poh_drain_ref.sha256 == POH_DRAIN_SHA,
        "epoch 227 next predecessor evidence changed"
    );
    poh_drain_ref.sealed()?;
    let accepted = launch.sealed()?;
    let verified = check_predecessor_verification(
        &RETAINED_98249569,
        &proof,
        launch,
        &accepted,
        POH_SHA,
        30_300,
    )?;
    let strict = strict_ref.sealed()?;
    ensure!(
        verified["full_poh_verified"] == true
            && verified["positions"] == 32_214
            && verified["manifest"]["sha256"] == manifest_ref.sha256
            && strict["strict_overlap_accepted"] == true
            && strict["positions"] == 24_300
            && strict["successor_verification"] == json!(proof)
            && strict["successor_archive"]["path"] == verified["archive"]["path"]
            && strict["successor_archive"]["sha256"] == verified["archive"]["sha256"]
            && strict["successor_invocation"] == accepted["invocation_id"]
            && strict["publication_authorized"] == false,
        "epoch 227 next predecessor must have genuine full PoH and retained earlier overlap"
    );
    retained98233224::check_bootstrap(&source["retained_bootstrap"])?;
    retained98233224::check_startup_fixture(
        profile,
        fixture,
        &RETAINED_98257605,
        Path::new(FIXTURE),
    )?;
    Ok(proof)
}

fn predecessor_boot(drain: &Value) -> Result<&str> {
    let boot = text(drain, "pid1_success_cursor")?
        .split(';')
        .find_map(|part| part.strip_prefix("b="))
        .context("epoch 227 predecessor success cursor boot")?;
    ensure!(hex(boot, 32), "invalid retained predecessor boot");
    Ok(boot)
}

fn check_predecessor_success(event: &Value, drain: &Value, iid: &str) -> Result<()> {
    ensure!(
        hex(iid, 32)
            && drain["verifier_invocation"] == iid
            && event["INVOCATION_ID"] == iid
            && event["UNIT"] == VERIFIER
            && event["_BOOT_ID"] == predecessor_boot(drain)?
            && event["__CURSOR"] == drain["pid1_success_cursor"],
        "epoch 227 predecessor PID1 success differs from its retained drain"
    );
    Ok(())
}

pub(in super::super) fn require_predecessor(n: &mut Native, inputs: &Value) -> Result<()> {
    let proof = binding(&inputs["predecessor_full_poh"])?;
    ensure!(
        proof.sha256 == POH_SHA,
        "epoch 227 next predecessor full PoH changed"
    );
    // This predecessor completed on a retained boot. Never query the current boot implicitly.
    let verified = proof.sealed()?;
    let drain = Bound::new(
        "/var/lib/jetstreamer/horizon227-98249569-private-verification-v1/verified-drain.json",
        POH_DRAIN_SHA,
    )
    .sealed()?;
    let iid = text(&verified, "verifier_invocation")?;
    ensure!(
        hex(iid, 32) && drain["verifier_invocation"] == iid && drain["completion"] == json!(proof),
        "epoch 227 predecessor drain identity changed"
    );
    let boot = predecessor_boot(&drain)?;
    require_guard_drained(n, &RETAINED_98249569)?;
    for unit in [
        VERIFIER,
        RETAINED_98249569.unit,
        RETAINED_98249569.controller,
    ] {
        ensure!(
            drained(
                &n.show_fields(unit, "Id,ActiveState,MainPID,ControlGroup,Job")?,
                unit
            ),
            "epoch 227 predecessor still owns {unit}"
        );
    }
    let rows = n.run(
        "/usr/bin/journalctl",
        &[
            "--boot",
            boot,
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={VERIFIER}"),
            &format!("INVOCATION_ID={iid}"),
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ],
    )?;
    let event: Value =
        serde_json::from_slice(&rows).context("retained epoch 227 verifier PID1 success")?;
    check_predecessor_success(&event, &drain, iid)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retained_98257605_prices_the_full_span_and_preserves_historical_placement() {
        let route = &RETAINED_98257605;
        assert_eq!(
            route.checkpoint_start(),
            (98_217_355, 98_217_356, 98_217_356)
        );
        assert_eq!(route.last - route.checkpoint_start().2 + 1, 40_250);
        assert_eq!(route.memory(), (177 << 30) + (512 << 20));
        assert_eq!(route.disk(), (16 << 30) + (96 << 20));
        assert_eq!(route.tmpfs_bytes(), 128 << 30);
        assert_eq!(route.producer_cpus(), "16-19,28-31");
        assert_eq!(route.guard_cpu(), 26);
        assert_eq!(route.controller_cpu(), ("27", "27,91"));
        assert_eq!(route.cpu_group(), ("16-19,26-31", "16-19,26-31,80-83,90-95"));
        assert_eq!(RETAINED_98249569.guard_cpu(), 36);
        assert_eq!(RETAINED_98249569.controller_cpu(), ("37", "37,101"));
        assert_eq!(RETAINED_98249569.tmpfs_bytes(), 128 << 30);
        assert_eq!(RETAINED_98249569.producer_memory(), 176 << 30);
    }
    #[test]
    fn retained_98257605_requires_every_raw_checkpoint_field() {
        let expected = json!({"slot":98217355,"bank_hash":"bank","accounts_hash":"accounts","last_blockhash":"block",
            "capitalization":1,"transaction_count":2,"tick_height":3,"slot_complete":true,"write_count":0,"next_write_version":112109474228_u64});
        assert!(same_checkpoint(&expected, &expected));
        for field in CHECKPOINT_FIELDS {
            let mut changed = expected.clone();
            changed[*field] = json!("different");
            assert!(
                !same_checkpoint(&changed, &expected),
                "accepted changed {field}"
            );
            changed.as_object_mut().unwrap().remove(*field);
            assert!(
                !same_checkpoint(&changed, &expected),
                "accepted missing {field}"
            );
        }
    }
    fn actual_namespace_values() -> (Value, Value, Value, Value, Value) {
        let source: Value = serde_json::from_str(include_str!("../../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_98257605_retained/source-preparation.json")).unwrap();
        let scope: Value = serde_json::from_str(include_str!("../../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_98257605_retained/namespace-scope.json")).unwrap();
        let drain: Value = serde_json::from_str(include_str!("../../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_98257605_retained/namespace-drain.json")).unwrap();
        let inputs: Vec<_> = scope["bindings"]
            .as_array()
            .unwrap()
            .iter()
            .map(|r| {
                json!({
                    "source":r["path"],"target":r["destination"],
                    "stamp":[r["device"],r["inode"],r["size"],r["ctime_ns"],r["mtime_ns"]],
                })
            })
            .collect();
        let profile = json!({"namespace_scope":drain["scope"],"node":drain["node"],"worker":drain["worker"],
            "argv":scope["argv"],"semantic_contract":scope["semantic_contract"],"inputs":inputs,
            "bootstrap":source["retained_bootstrap"],"bootstrap_slot":98217355,"first_replay_slot":98217356,
            "first_archive_slot":98217356,"terminal_slot":98257605,"output_positions":40250,"finalized_blocks":37800,"skips":2450,
            "archive_output_cap_bytes":16_u64<<30,"producer_memory_bytes":176_u64<<30,
            "guard_memory_bytes":1_u64<<30,"controller_memory_bytes":512_u64<<20,
            "producer_cpus":[16,17,18,19,28,29,30,31],"guard_cpus":[26],"controller_cpus":[27],
            "production_authorized":false,"publication_authorized":false,"launch_admitted":false});
        let manifest = json!({"epoch":227,"output_slot_start":98217356,"output_slot_count":32214,
            "bootstrap":source["observed_retained_checkpoints"]["98217355"],
            "terminal":source["observed_retained_checkpoints"]["98249569"]});
        (profile, source, scope, drain, manifest)
    }
    #[test]
    fn retained_98257605_namespace_rejects_foreign_runtime_mounts_and_missing_drain() {
        let (profile, _, scope, drain, _) = actual_namespace_values();
        let cap = &scope["expected_capability"];
        check_namespace_values(&profile, cap, &drain, &scope).unwrap();
        for (path, value) in [
            ("/invocation", json!("foreign")),
            ("/producer_drained", json!(false)),
            ("/guard_drained", json!(false)),
            ("/kernel_worker_execve_errno", json!("ENOENT")),
            ("/worker_started", json!(true)),
            ("/bank_witness", json!(true)),
            ("/node/sha256", json!("old")),
            ("/scope/sha256", json!("old")),
        ] {
            let mut changed = drain.clone();
            *changed.pointer_mut(path).unwrap() = value;
            assert!(
                check_namespace_values(&profile, cap, &changed, &scope).is_err(),
                "accepted {path}"
            );
        }
        for (path, value) in [
            ("/bindings/1/inode", json!(0)),
            ("/bindings/6/kind", json!("index")),
            ("/expected_capability/worker_sha256", json!("old")),
        ] {
            let mut changed = scope.clone();
            *changed.pointer_mut(path).unwrap() = value;
            assert!(
                check_namespace_values(&profile, cap, &drain, &changed).is_err(),
                "accepted {path}"
            );
        }
        let mut changed = scope.clone();
        changed["bindings"].as_array_mut().unwrap().pop();
        assert!(check_namespace_values(&profile, cap, &drain, &changed).is_err());
    }
    #[test]
    fn retained_98257605_semantics_reject_cursor_normalization_and_incomplete_checkpoints() {
        let (profile, source, scope, manifest_drain, manifest) = actual_namespace_values();
        let _ = manifest_drain;
        let cap = &scope["expected_capability"];
        check_semantics(&profile, &source, cap, &manifest).unwrap();
        for (path, value) in [
            (
                "/semantic_contract/cursor_lineage/difference_is_normalization_authority",
                json!(true),
            ),
            (
                "/semantic_contract/required_strict_overlap/positions",
                json!(24300),
            ),
            ("/output_positions", json!(32214)),
            ("/producer_memory_bytes", json!(148_u64 << 30)),
            ("/controller_cpus", json!([8])),
            ("/publication_authorized", json!(true)),
        ] {
            let mut changed = profile.clone();
            *changed.pointer_mut(path).unwrap() = value;
            assert!(
                check_semantics(&changed, &source, cap, &manifest).is_err(),
                "accepted {path}"
            );
        }
        for field in CHECKPOINT_FIELDS {
            let mut changed = manifest.clone();
            changed["bootstrap"][*field] = Value::Null;
            assert!(
                check_semantics(&profile, &source, cap, &changed).is_err(),
                "accepted missing {field}"
            );
            let mut changed = cap.clone();
            changed["overlap_checkpoint"][*field] = Value::Null;
            assert!(
                check_semantics(&profile, &source, &changed, &manifest).is_err(),
                "accepted missing {field}"
            );
        }
    }
    #[test]
    fn retained_98257605_predecessor_success_uses_the_recorded_boot_and_cursor() {
        let iid = "fabfd089d1d24f378ae9f416609c5e50";
        let boot = "6d947943ee2d44eaa0b5bf86f46c9f1f";
        let cursor = format!("s=retained;i=e57c55;b={boot};m=1baf90c3fc2");
        let drain = json!({"verifier_invocation":iid,"pid1_success_cursor":cursor});
        let event = json!({"INVOCATION_ID":iid,"UNIT":VERIFIER,"_BOOT_ID":boot,"__CURSOR":cursor});
        assert_eq!(predecessor_boot(&drain).unwrap(), boot);
        check_predecessor_success(&event, &drain, iid).unwrap();
        for key in ["INVOCATION_ID", "UNIT", "_BOOT_ID", "__CURSOR"] {
            let mut changed = event.clone();
            changed[key] = json!("foreign");
            assert!(
                check_predecessor_success(&changed, &drain, iid).is_err(),
                "accepted {key}"
            );
        }
        for cursor in ["", "b=current", "b=", "i=e57c55"] {
            let mut changed = drain.clone();
            changed["pid1_success_cursor"] = json!(cursor);
            assert!(predecessor_boot(&changed).is_err());
        }
    }
    #[test]
    #[ignore = "requires the actual root-sealed startup fixture and held input metadata"]
    fn retained_98257605_revalidates_actual_namespace_startup_and_profile() {
        let path = Path::new(RETAINED_98257605.state).join("profile.json");
        let reference = Bound::new(&path, hash(&path).unwrap());
        inputs(&RETAINED_98257605, &reference).unwrap();
    }
}
