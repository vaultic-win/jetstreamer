//! Receipt bindings for the retained-bootstrap epoch 227 replay.
use super::*;

const FIXTURE: &str =
    "/var/lib/jetstreamer/horizon227-checkpoint-98233224-retained-startup-fixture-v1";
const RUNTIME: &str =
    "/var/lib/jetstreamer/horizon227-checkpoint-98233224-retained-runtime-inputs-v1";
const SOURCE: &str =
    "/var/lib/jetstreamer/horizon227-98233224-retained-worker-preparation-v1/source-scope.json";
const SOURCE_SHA: &str = "83f87877bcddeb772b187a7f82a0c42e71c9578815aaa957d178d29d0b0f5c84";
const POH_COMPLETION_SHA: &str = "c7c075ceb6439da23122cb76ea2b98ca4e77cc5f8eef7c5a3bdacee74197f8ae";
const VERIFIER: &str = "qa-foundation-227-98225281-private-verification-v1.service";
const OUTPUT_COUNT: u64 = 15_869;

fn check_manifest(manifest: &Value, source: &Value) -> Result<()> {
    let (bootstrap, _, first_archive) = RETAINED_98233224.checkpoint_start();
    ensure!(
        manifest["epoch"] == 227
            && manifest["bootstrap"]["slot"] == bootstrap
            && manifest["bootstrap"] == source["bootstrap_checkpoint"]
            && manifest["terminal"]["slot"] == CHECKPOINT_98225281.last
            && manifest["terminal"] == source["overlap_checkpoint"]
            && manifest["output_slot_start"] == first_archive
            && manifest["output_slot_count"] == CHECKPOINT_98225281.last - first_archive + 1,
        "epoch 227 retained manifest does not bind both the bootstrap and overlap Bank"
    );
    Ok(())
}

fn check_namespace(profile: &Value, capability: &Value) -> Result<()> {
    let reference = binding(&profile["namespace_preflight"])?;
    ensure!(
        reference.path == Path::new(RUNTIME).join("verified-drain.json"),
        "epoch 227 retained namespace receipt path changed"
    );
    let drain = reference.sealed()?;
    let report = &drain["verification"];
    let process_ref = binding(&drain["process_result"])?;
    ensure!(
        process_ref.path == Path::new(RUNTIME).join("process-result.json"),
        "epoch 227 retained namespace process receipt path changed"
    );
    let process = process_ref.sealed()?;
    let parent = binding(&drain["parent"])?;
    ensure!(
        parent.path == Path::new(SOURCE).with_file_name("parent-verified-drain.json"),
        "epoch 227 retained namespace parent receipt path changed"
    );
    let parent = parent.sealed()?;
    let mounts = report["mounts"]
        .as_array()
        .context("epoch 227 retained namespace mounts")?;
    let mount_roles = mounts
        .iter()
        .map(|row| text(row, "role"))
        .collect::<Result<Vec<_>>>()?;
    ensure!(
        drain["replay_admitted"] == false
            && drain["publication_authorized"] == false
            && parent["source_scope"] == profile["source"]
            && parent["schema"] == "foundation-epoch227-98233224-retained-parent-verified-drain-v1"
            && parent["replay_admitted"] == false
            && parent["publication_authorized"] == false
            && parent["node"]["sha256"] == profile["node"]["sha256"]
            && !text(&drain, "pid1_success_cursor")?.is_empty()
            && process["returncode"] == 0
            && serde_json::from_str::<Value>(text(&process, "stdout")?)? == *report
            && process["admission"]["sha256"] == report["admission_sha256"]
            && report["schema"] == "foundation-epoch227-98233224-retained-readonly-preflight-v1"
            && hex(text(report, "invocation_id")?, 32)
            && report["node"] == profile["node"]
            && report["worker"] == profile["worker"]
            && report["capability"] == *capability
            && report["first_slot"] == profile["first_replay_slot"]
            && report["last_slot"] == RETAINED_98233224.last
            && report["scratch_tmpfs_noswap"] == true
            && report["archive_written"] == false
            && report["worker_started"] == false
            && mount_roles
                == [
                    "genesis",
                    "bootstrap",
                    "checkpoint_names",
                    "index",
                    "index",
                    "index"
                ],
        "epoch 227 retained namespace did not prove the exact idle runtime bindings"
    );

    let inputs = mounts
        .iter()
        .map(|row| {
            let target = text(row, "destination")?;
            let reported_source = text(row, "source")?;
            let source = if reported_source == "@SEALED_BUNDLE@/epoch-hashes.txt" {
                text(&profile["checkpoint_names"], "path")?
            } else {
                reported_source
            };
            let identity = &row["identity"];
            Ok(json!({
                "source": source,
                "target": target,
                "stamp": [
                    num(identity, "device")?,
                    num(identity, "inode")?,
                    num(identity, "bytes")?,
                    num(identity, "ctime_ns")?,
                    num(identity, "mtime_ns")?,
                ],
            }))
        })
        .collect::<Result<Vec<_>>>()?;
    ensure!(
        profile["inputs"] == json!(inputs),
        "epoch 227 retained replay mounts differ from namespace proof"
    );
    Ok(())
}

pub(super) fn check_startup_fixture(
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
                == format!("foundation-epoch227-checkpoint-{}-retained-startup-fixture-v1", route.last)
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

pub(super) fn check_bootstrap(declared: &Value) -> Result<()> {
    let path = Path::new(text(declared, "path")?);
    let metadata = fs::symlink_metadata(path)?;
    let ns = |sec: i64, nano: i64| i128::from(sec) * 1_000_000_000 + i128::from(nano);
    ensure!(
        path.canonicalize()? == path
            && metadata.is_file()
            && metadata.uid() == 0
            && metadata.nlink() == 1
            && metadata.mode() & 0o222 == 0
            && metadata.len() == num(declared, "bytes")?
            && metadata.dev() == num(declared, "device")?
            && metadata.ino() == num(declared, "inode")?
            && ns(metadata.mtime(), metadata.mtime_nsec())
                == i128::from(num(declared, "mtime_ns")?)
            && ns(metadata.ctime(), metadata.ctime_nsec())
                == i128::from(num(declared, "ctime_ns")?),
        "epoch 227 retained bootstrap inode changed after custody"
    );
    Ok(())
}

pub(super) fn check_profile(
    profile: &Value,
    capability: &Value,
    fixture: &Value,
    predecessor_launch: &Bound,
) -> Result<Bound> {
    let source_ref = binding(&profile["source"])?;
    ensure!(
        source_ref.path == Path::new(SOURCE) && source_ref.sha256 == SOURCE_SHA,
        "epoch 227 retained source binding changed"
    );
    let source = source_ref.sealed()?;
    let (bootstrap, first_replay, first_archive) = RETAINED_98233224.checkpoint_start();
    let argv = profile["argv"]
        .as_array()
        .context("epoch 227 retained replay argv")?;
    ensure!(
        profile["bootstrap_slot"] == bootstrap
            && profile["first_replay_slot"] == first_replay
            && profile["first_archive_slot"] == first_archive
            && profile["bootstrap"] == source["bootstrap"]
            && profile["genesis"] == source["genesis"]
            && binding(&profile["checkpoint_names"])?.path
                == Path::new(SOURCE).with_file_name("epoch-hashes.txt")
            && profile["checkpoint_names"]["sha256"] == source["checkpoint_names"]["sha256"]
            && profile["archive_output_cap_bytes"] == 5_u64 << 30
            && capability["schema"] == "jetstreamer-private-epoch227-98233224-capability-v1"
            && capability["bootstrap_slot"] == bootstrap
            && capability["first_archive_slot"] == first_archive
            && capability["worker_path"] == profile["worker"]["path"]
            && capability["overlap_checkpoint"] == source["overlap_checkpoint"]
            && capability["worker_started"] == false
            && capability["publication_authorized"] == false
            && argv.first() == Some(&profile["node"]["path"])
            && capability["argv"] == json!(&argv[1..])
            && source["replay_positions"] == OUTPUT_COUNT
            && source["terminal_slot"] == RETAINED_98233224.last,
        "epoch 227 retained replay profile, linked capability or inert startup scope changed"
    );
    ensure!(
        binding(&profile["guard"])?.path == Path::new(RETAINED_98233224.guard_binary),
        "epoch 227 retained guard binary path changed"
    );
    check_namespace(profile, capability)?;
    check_startup_fixture(profile, fixture, &RETAINED_98233224, Path::new(FIXTURE))?;

    let manifest_ref = binding(&profile["predecessor_manifest"])?;
    let proof = binding(&profile["predecessor_verification"])?;
    let predecessor = &CHECKPOINT_98225281;
    ensure!(
        predecessor_launch.path == Path::new(predecessor.state).join("launch.json")
            && predecessor_launch.sha256 == "01dac5239a8022a8304d0f72613b86efbfbb0029eb0ad05b2329abab787a1a84",
        "epoch 227 retained predecessor launch does not match its accepted digest"
    );
    // This completed producer was already registered and fully verified. Some
    // earlier checkpoint outputs were retired after their own verification.
    let accepted = predecessor_launch.sealed()?;
    ensure!(
        accepted["schema"] == predecessor.launch_schema
            && accepted["epoch"] == 227
            && accepted["unit"] == predecessor.unit
            && accepted["profile"] == source["prior_runtime_profile"]
            && accepted["publication_authorized"] == false,
        "epoch 227 retained predecessor launch has foreign scope"
    );
    let verified = check_predecessor_verification(
        predecessor,
        &proof,
        predecessor_launch,
        &accepted,
        POH_COMPLETION_SHA,
        7_300,
    )?;
    let drain = binding(&profile["predecessor_poh_drain"])?;
    let poh = drain.sealed()?;
    ensure!(
        json!(manifest_ref) == source["overlap_manifest"]
            && json!(drain) == source["overlap_poh_drain"]
            && verified["terminal"] == source["overlap_terminal"]
            && verified["manifest"]["sha256"] == manifest_ref.sha256
            && verified["full_poh_verified"] == true
            && poh["completion"] == json!(proof)
            && poh["publication_authorized"] == false
            && !text(&poh, "pid1_success_cursor")?.is_empty(),
        "epoch 227 retained replay does not bind the drained full PoH overlap"
    );
    check_manifest(&manifest_ref.sealed()?, &source)?;

    let custody = binding(&source["bootstrap_custody"])?.sealed()?;
    let footprint = binding(&source["bootstrap_footprint"])?.sealed()?;
    ensure!(
        custody["bootstrap_slot"] == bootstrap
            && custody["input"] == source["bootstrap"]
            && custody["copy_drained"] == true
            && custody["whole_file_sha256_verified_by_restore"] == true
            && footprint["bootstrap"] == source["bootstrap_custody"]
            && footprint["snapshot_extracted"] == false
            && footprint["independently_rehashed_snapshot"]["sha256"]
                == source["bootstrap"]["sha256"]
            && footprint["independently_rehashed_snapshot"]["inode"]
                == source["bootstrap"]["inode"]
            && footprint["verified_snapshot_sha256"] == source["bootstrap"]["sha256"],
        "epoch 227 retained bootstrap is missing exact custody and independent footprint proof"
    );
    check_bootstrap(&source["bootstrap"])?;
    Ok(proof)
}

pub(in super::super) fn require_predecessor(n: &mut Native, inputs: &Value) -> Result<()> {
    let proof = binding(&inputs["predecessor_full_poh"])?;
    ensure!(
        proof.sha256 == POH_COMPLETION_SHA,
        "epoch 227 retained PoH completion changed"
    );
    require_predecessor_drained(n, &CHECKPOINT_98225281, VERIFIER, &proof.sealed()?)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn retained_route_prices_the_full_replay_with_the_old_span_as_overlap() {
        let route = &RETAINED_98233224;
        assert_eq!(
            route.checkpoint_start(),
            (98_217_355, 98_217_356, 98_217_356)
        );
        assert_eq!(route.last - route.checkpoint_start().2 + 1, OUTPUT_COUNT);
        assert_eq!(route.output_name(), "epoch-227-through-98233224.jet");
        assert_eq!(route.accounts_hash, "B7eSQFEBXvV4nFWLG3jGo4413P4BKayVjiRxz1Xd5tnc");
        assert_eq!(route.cpu_group(), ("8,10,16-23", "8,10,16-23,72,74,80-87"));
        assert_eq!(route.disk(), (5 << 30) + (96 << 20));
        assert!(disjoint_predecessor(route).is_err());
    }

    #[test]
    fn retained_manifest_rejects_a_different_bank_at_either_binding() {
        let bootstrap = json!({"slot": 98_217_355, "bank_hash": "bootstrap"});
        let overlap = json!({"slot": 98_225_281, "bank_hash": "overlap"});
        let source = json!({"bootstrap_checkpoint": bootstrap, "overlap_checkpoint": overlap});
        let manifest = json!({
            "epoch": 227, "bootstrap": bootstrap, "terminal": overlap,
            "output_slot_start": 98_217_356, "output_slot_count": 7_926,
        });
        check_manifest(&manifest, &source).unwrap();
        for field in ["bootstrap", "terminal"] {
            let mut foreign = manifest.clone();
            foreign[field]["bank_hash"] = json!("foreign");
            assert!(check_manifest(&foreign, &source).is_err());
        }
    }
}
