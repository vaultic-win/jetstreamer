//! Book the retained epoch 230 disk successor comparison while the cadence observes it.
use super::*;

pub(super) const UNIT: &str = "qa-foundation-230-99633916-private-overlap-v1.service";
pub(super) const CPUS: &str = "26-27";
pub(super) const EXCLUSIVE: &str = "26-27,90-91";
pub(super) const DISK: u64 = 64 << 20;
const MEMORY: u64 = 16 << 30;
const RUNTIME_SECONDS: u64 = 55 * 60;
const STATE: &str = "/var/lib/jetstreamer/horizon230-99633916-private-overlap-v1";
const TERMINAL: &str = "/var/lib/jetstreamer/horizon230-99633916-disk-production-v1/terminal.json";
const RECOVERED: &str =
    "/var/lib/jetstreamer/horizon230-99633916-disk-production-v1/terminal-manifest-recovery.json";
const REJECTION_SHA: &str = "88867f9a0d36065c658f8b1d0de7fca6694cc75594c33123e94c79fe5928a780";
const DIAGNOSIS: (&str, &str) = (
    "/var/lib/jetstreamer/horizon230-99633916-disk-production-v1/manifest-revision-diagnosis.json",
    "479aec6229f362c1782947deeaa3d5a1ad6b40275b1ae7e50f25e797839f73a8",
);
const VERIFICATION: &str = "/var/lib/jetstreamer/horizon230-99633916-private-verification-v1";
const VERIFIER: &str = "qa-foundation-230-99633916-private-verification-v1.service";
const PRODUCER: &str = "horizon-qualify-230-retained-99633916-disk-v1.service";
const INVOCATION: &str = "3774ef6c9dec4343a37029ac01e29af4";
const BUILD_ROOT: &str = "/var/lib/jetstreamer/horizon230-99633916-private-overlap-build-v2";
const CONTROLLER: &str = "qa-230-retained-99633916-disk-controller-v1.service";
const WATCHER: &str = "epoch230-retained-99633916-disk-terminal-v1.service";
const GUARD: &str = "horizon-230-retained-99633916-disk-protective-v1.service";
const TIMER: &str = "horizon-230-retained-99633916-disk-protective-v1.timer";
const PLAN: (&str, &str) = (
    "/var/lib/jetstreamer/horizon230-99633916-post-exit-verification-preparation-v1/verify-segment-plan.json",
    "cc3d0f2f5be8b8e3fe922d955721bca31487eaeb2cf8a02b162cc99d8d1eeadd",
);
const COMPARATOR_SOURCE: &str =
    "tools/horizon266-overlap-compare/src/terminal/hourly230_99633916.rs";
const COMPARATOR_SHA: &str = "64350fb3d70cf944d3188ad68954d26f63d94985468d8c40960fdd3752df73b0";
const COMMAND: &str = "compare-hourly230-99633916-retained-overlap";
const ADMISSION: &str = "foundation-epoch230-99633916-private-overlap-admission-v1";
const LAUNCH: &str = "foundation-epoch230-99633916-private-overlap-launch-v1";

fn suffix_226_closed(census: &Value, fleet: Option<&Value>) -> bool {
    let capacity = &census["capacity"];
    if capacity["protected_226_suffix_state"] == "verified-closed" {
        return true;
    }
    if capacity["protected_226_suffix_state"] != "outside-quote"
        || capacity["pending_suffix226_disk_bytes"] != 0
        || capacity["pending_suffix226_memory_bytes"] != 0
        || [
            "active_delivery_226_claim",
            "active_suffix_226_registration",
            "active_assembly_226_registration",
            "active_verification_226_launch",
            "active_holding_226_launch",
        ]
        .into_iter()
        .any(|key| census.get(key) != Some(&Value::Null))
    {
        return false;
    }
    let Some(entries) = fleet.and_then(|fleet| fleet["inventory"]["entries"].as_array()) else {
        return false;
    };
    let mut pairs = entries.iter().filter(|entry| entry["epoch"] == 226);
    pairs.next().is_some_and(|entry| {
        entry["state"] == "ready-pair"
            && entry["archive_length"]
                .as_u64()
                .is_some_and(|bytes| bytes > 0)
            && entry["sidecar_sha256"]
                .as_str()
                .is_some_and(|sha| hex(sha, 64))
            && entry["sidecar_sha256"] == entry["archive_metadata_sha256"]
            && pairs.next().is_none()
    })
}

fn validate_booking(
    book: &Value,
    census: &Value,
    fleet: Option<&Value>,
    args: &[&str],
) -> Result<()> {
    let capacity = &census["capacity"];
    ensure!(
        book["schema"] == ADMISSION
            && book["unit"] == UNIT
            && book["argv"] == json!(args)
            && book["cpus"] == json!([26, 27])
            && book["memory_bytes"] == MEMORY
            && book["disk_bytes"] == DISK
            && book["runtime_seconds"] == RUNTIME_SECONDS
            && book["publication_authorized"] == false
            && census["schema"] == "foundation-active-capacity-census-v1"
            && census["admission_issued"] == false
            && census["publication_authorized"] == false
            && capacity["inherited_non_guard_disk_bytes"] == 0
            && capacity["fits"] == true
            && suffix_226_closed(census, fleet)
            && num(capacity, "disk_margin_bytes")? >= DISK
            && num(capacity, "host_total_memory_bytes")?
                >= capacity::add(num(capacity, "required_hard_memory_bytes")?, MEMORY)?
            && num(capacity, "available_memory_bytes")?
                >= capacity::add(num(capacity, "required_remaining_memory_bytes")?, MEMORY)?,
        "epoch 230 retained comparison lacks its exact booking"
    );
    for unit in [PRODUCER, WATCHER, CONTROLLER, GUARD, VERIFIER, UNIT] {
        ensure!(
            census["owners"][unit].is_null(),
            "epoch 230 comparison still overlaps {unit}"
        );
    }
    for key in ["home", "hard_ram", "live_ram"] {
        ensure!(
            book["margins"][key].as_u64().is_some(),
            "epoch 230 overlap protected {key} margin is missing or negative"
        );
    }
    Ok(())
}

fn member(root: &Path, receipt: &Value, filename: &str) -> Result<Bound> {
    let reference = binding(receipt)?;
    ensure!(
        reference.path == root.join(filename),
        "foreign epoch 230 overlap {filename}"
    );
    Ok(reference)
}

fn validate_proof(
    terminal: &Bound,
    closed: &Value,
    drain: &Value,
    completion: &Value,
    launch: &Value,
    booking: &Value,
) -> Result<()> {
    let plan = Bound::new(PLAN.0, PLAN.1);
    let output = &closed["private_output"];
    ensure!(
        closed["schema"] == "foundation-epoch230-hourly-terminal-v1"
            && closed["epoch"] == 230
            && closed["unit"] == PRODUCER
            && closed["invocation_id"] == INVOCATION
            && closed["state"] == "checkpoint-verified"
            && closed["failure"].is_null()
            && closed["producer_drained"] == true
            && closed["guard_drained"] == true
            && closed["producer"]["Id"] == PRODUCER
            && closed["producer"]["InvocationID"] == INVOCATION
            && closed["producer"]["Result"] == "success"
            && closed["producer"]["ExecMainStatus"] == "0"
            && closed["first_recorded_slot"] == 99_603_084
            && closed["last_slot"] == 99_633_916
            && closed["recorded_positions"] == 30_833
            && closed["publication_authorized"] == false
            && output["native_manifest_complete_verified"] == true
            && drain["producer_terminal"] == json!(terminal)
            && drain["full_poh_verified"] == true
            && !text(drain, "pid1_success_cursor")?.is_empty()
            && drain["publication_authorized"] == false
            && completion["schema"]
                == "foundation-epoch230-99633916-retained-private-verification-completion-v1"
            && completion["epoch"] == 230
            && completion["preparation"] == json!(plan)
            && completion["launch"] == drain["launch"]
            && completion["terminal"] == json!(terminal)
            && completion["producer_invocation"] == INVOCATION
            && completion["verifier_invocation"] == launch["owner"]["InvocationID"]
            && completion["positions"] == 30_833
            && completion["blocks"] == 28_800
            && completion["verified"] == true
            && completion["full_poh_verified"] == true
            && completion["publication_authorized"] == false
            && launch["owner"]["Id"] == VERIFIER
            && hex(text(&launch["owner"], "InvocationID")?, 32)
            && launch["publication_authorized"] == false
            && booking["plan"] == json!(plan)
            && booking["publication_authorized"] == false
            && booking["closure"]["terminal"] == json!(terminal)
            && booking["closure"]["boot"] == closed["boot_id"]
            && booking["closure"]["archive"] == completion["archive"]
            && booking["closure"]["manifest"] == completion["manifest"]
            && output["archive"] == completion["archive"]
            && output["manifest"] == completion["manifest"],
        "epoch 230 retained comparison lacks its drained full PoH proof"
    );
    Ok(())
}

fn verification_gate(terminal: &Bound, verifier_drain: &Bound) -> Result<()> {
    let root = Path::new(VERIFICATION);
    ensure!(
        [TERMINAL, RECOVERED]
            .iter()
            .any(|path| terminal.path == Path::new(path))
            && verifier_drain.path == root.join("verified-drain.json"),
        "foreign epoch 230 terminal or verifier drain"
    );
    let closed = terminal.sealed()?;
    if terminal.path == Path::new(RECOVERED) {
        let rejected = Bound::new(TERMINAL, REJECTION_SHA);
        let diagnosis = Bound::new(DIAGNOSIS.0, DIAGNOSIS.1);
        let original = rejected.sealed()?;
        let evidence = diagnosis.sealed()?;
        ensure!(
            closed["supersedes_terminal"] == json!(rejected)
                && closed["manifest_revision_diagnosis"] == json!(diagnosis)
                && original["state"] == "failed-needs-repair"
                && original["private_output"].is_null()
                && original["invocation_id"] == closed["invocation_id"]
                && original["pid1_exit"] == closed["pid1_exit"]
                && original["launch"] == closed["launch"]
                && original["producer"] == closed["producer"]
                && evidence["terminal"] == json!(rejected)
                && evidence["publication_authorized"] == false,
            "epoch 230 overlap lacks its original manifest rejection or diagnosis"
        );
    } else {
        ensure!(
            closed["supersedes_terminal"].is_null()
                && closed["manifest_revision_diagnosis"].is_null(),
            "ordinary epoch 230 overlap has recovery-only bindings"
        );
    }
    let drain = verifier_drain.sealed()?;
    let completion = member(root, &drain["completion"], "completion.json")?.sealed()?;
    let launch = member(root, &drain["launch"], "launch.json")?.sealed()?;
    let booking = member(root, &launch["admission"], "admission.json")?.sealed()?;
    validate_proof(terminal, &closed, &drain, &completion, &launch, &booking)
}

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let root = Path::new(STATE);
    let path = root.join("launch.json");
    trusted_parents(&path)?;
    let launch = Bound::new(&path, hash(&path)?);
    let registered = launch.sealed()?;
    let admission = member(root, &registered["admission"], "admission.json")?;
    let booked = admission.sealed()?;
    let census = binding(&booked["roster"])?.sealed()?;
    let build_root = Path::new(BUILD_ROOT);
    let build_ref = member(build_root, &booked["build_drain"], "verified-drain.json")?;
    let build = build_ref.sealed()?;
    let image = member(
        build_root,
        &build["artifact"],
        "output/horizon266-overlap-compare",
    )?;
    let provenance = member(build_root, &build["build"], "output/build.json")?.sealed()?;
    ensure!(
        build["schema"] == "foundation-epoch230-99633916-overlap-build-drain-v2"
            && build["publication_authorized"] == false
            && !text(&build, "pid1_success_cursor")?.is_empty()
            && build["invocation_id"] == provenance["invocation_id"]
            && provenance["publication_authorized"] == false
            && provenance["artifacts"]["horizon266-overlap-compare"] == json!(image)
            && provenance["compiled_sources"][COMPARATOR_SOURCE] == COMPARATOR_SHA
            && booked["binary"] == json!(image),
        "foreign epoch 230 overlap image"
    );
    image.artifact()?;
    member(root, &booked["actor"], "dispatch-manifest-recovery.py")?.artifact()?;
    let terminal = binding(&booked["terminal"])?;
    let verifier_drain = binding(&booked["verification"])?;
    verification_gate(&terminal, &verifier_drain)?;
    let timer = n.show_fields(TIMER, "ActiveState,InvocationID,Job")?;
    ensure!(
        timer["ActiveState"] == "inactive" && timer["InvocationID"] == "" && timer["Job"] == "",
        "epoch 230 retained comparison overlaps its guard timer"
    );
    let args = [
        image.path.to_str().context("epoch 230 comparator path")?,
        COMMAND,
        &verifier_drain.sha256,
    ];
    let fleet = if census["capacity"]["protected_226_suffix_state"] == "outside-quote" {
        ensure!(
            booked["ready_226_fleet"] == census["fleet"],
            "epoch 230 booking does not bind the authenticated epoch 226 fleet inventory"
        );
        Some(binding(&census["fleet"])?.json()?)
    } else {
        None
    };
    validate_booking(&booked, &census, fleet.as_ref(), &args)?;

    let owner = n.show_fields(
        UNIT,
        &format!("{OWNER_FIELDS},RuntimeMaxUSec,PrivateNetwork,LimitFSIZE"),
    )?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, iid, MEMORY)?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let limit = text(&owner, "LimitFSIZE")?.parse::<u64>()?;
    ensure!(
        registered["schema"] == LAUNCH
            && registered["publication_authorized"] == false
            && registered["process_start_ticks"] == ticks
            && [
                "Id",
                "InvocationID",
                "MainPID",
                "ControlGroup",
                "AllowedCPUs",
                "MemoryMax",
                "MemorySwapMax"
            ]
            .into_iter()
            .all(|key| owner[key] == registered["owner"][key] && !owner[key].is_null())
            && owner["AllowedCPUs"] == CPUS
            && owner["RuntimeMaxUSec"] == "55min"
            && owner["PrivateNetwork"] == "yes"
            && limit == 8 << 20
            && metadata_identity(&fs::metadata(process.join("exe"))?) == identity(&image.path)?
            && fs::read(process.join("cmdline"))? == (args.join("\0") + "\0").as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 230 retained comparison process identity or resource limits changed"
    );
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_disk_overlap_rejects_failed_producer_or_foreign_poh() {
        let terminal = Bound::new(TERMINAL, "a".repeat(64));
        let archive = json!({"path":"archive","sha256":"b".repeat(64)});
        let manifest = json!({"path":"manifest","sha256":"c".repeat(64)});
        let plan = Bound::new(PLAN.0, PLAN.1);
        let iid = "1".repeat(32);
        let boot = "2".repeat(32);
        let mut closed = json!({
            "schema":"foundation-epoch230-hourly-terminal-v1", "epoch":230,
            "unit":PRODUCER, "invocation_id":INVOCATION, "state":"checkpoint-verified",
            "guard_drained":true, "producer_drained":true, "publication_authorized":false,
            "producer":{"Id":PRODUCER,"InvocationID":INVOCATION,"Result":"success","ExecMainStatus":"0"},
            "first_recorded_slot":99_603_084, "last_slot":99_633_916, "recorded_positions":30_833,
            "boot_id":boot, "private_output":{
                "archive":archive, "manifest":manifest, "native_manifest_complete_verified":true,
            },
        });
        let drain = json!({
            "producer_terminal":terminal, "full_poh_verified":true, "pid1_success_cursor":"cursor",
            "publication_authorized":false, "launch":{"path":"launch","sha256":"d".repeat(64)},
        });
        let launch =
            json!({"owner":{"Id":VERIFIER,"InvocationID":iid},"publication_authorized":false});
        let mut completion = json!({
            "schema":"foundation-epoch230-99633916-retained-private-verification-completion-v1",
            "epoch":230, "preparation":plan, "launch":drain["launch"], "terminal":terminal,
            "producer_invocation":INVOCATION,"verifier_invocation":iid,
            "positions":30_833,"blocks":28_800,"archive":archive,"manifest":manifest,
            "verified":true,"full_poh_verified":true,"publication_authorized":false,
        });
        let booking = json!({
            "plan":plan,"publication_authorized":false,
            "closure":{"terminal":terminal,"archive":archive,"manifest":manifest,"boot":boot},
        });
        assert!(validate_proof(&terminal, &closed, &drain, &completion, &launch, &booking).is_ok());
        closed["guard_drained"] = json!(false);
        assert!(
            validate_proof(&terminal, &closed, &drain, &completion, &launch, &booking).is_err()
        );
        closed["guard_drained"] = json!(true);
        completion["positions"] = json!(22_820);
        assert!(
            validate_proof(&terminal, &closed, &drain, &completion, &launch, &booking).is_err()
        );
        completion["positions"] = json!(30_833);
        completion["verifier_invocation"] = json!("3".repeat(32));
        assert!(
            validate_proof(&terminal, &closed, &drain, &completion, &launch, &booking).is_err()
        );
    }

    #[test]
    fn exact_disk_overlap_booking_and_drained_owners() {
        let argv = ["comparator", COMMAND, "verified"];
        let mut booking = json!({
            "schema": ADMISSION, "unit": UNIT, "argv": argv, "cpus":[26,27],
            "memory_bytes": MEMORY, "disk_bytes": DISK, "runtime_seconds": RUNTIME_SECONDS,
            "publication_authorized": false,
            "margins": {"home":0, "hard_ram":0, "live_ram":0}
        });
        let mut census = json!({
            "schema":"foundation-active-capacity-census-v1", "admission_issued": false, "publication_authorized": false,
            "owners":{}, "capacity":{
                "fits":true, "inherited_non_guard_disk_bytes": 0, "protected_226_suffix_state":"verified-closed", "disk_margin_bytes": DISK,
                "host_total_memory_bytes": MEMORY + 100, "required_hard_memory_bytes":100,
                "available_memory_bytes": MEMORY + 50, "required_remaining_memory_bytes":50
            }
        });
        assert!(validate_booking(&booking, &census, None, &argv).is_ok());
        booking["runtime_seconds"] = json!(3600);
        assert!(validate_booking(&booking, &census, None, &argv).is_err());
        booking["runtime_seconds"] = json!(RUNTIME_SECONDS);
        for unit in [PRODUCER, WATCHER, CONTROLLER, GUARD, VERIFIER, UNIT] {
            census["owners"][unit] = json!({"systemd": {"Id":unit}});
            assert!(validate_booking(&booking, &census, None, &argv).is_err());
            census["owners"].as_object_mut().unwrap().remove(unit);
        }
        census["capacity"]["required_remaining_memory_bytes"] = json!(51);
        assert!(validate_booking(&booking, &census, None, &argv).is_err());
    }

    #[test]
    fn exact_disk_overlap_outside_quote_requires_ready_226_pair() {
        let mut census = json!({
            "capacity": {"protected_226_suffix_state": "outside-quote",
                         "pending_suffix226_disk_bytes": 0, "pending_suffix226_memory_bytes": 0},
            "active_delivery_226_claim": null, "active_suffix_226_registration": null,
            "active_assembly_226_registration": null, "active_verification_226_launch": null,
            "active_holding_226_launch": null,
        });
        let sha = "a".repeat(64);
        let mut fleet = json!({"inventory":{"entries":[{"epoch":226,"state":"ready-pair","archive_length":1,
            "sidecar_sha256":sha,"archive_metadata_sha256":sha}]}});
        assert!(!suffix_226_closed(&census, None));
        assert!(suffix_226_closed(&census, Some(&fleet)));
        fleet["inventory"]["entries"][0]["archive_metadata_sha256"] = json!("b".repeat(64));
        assert!(!suffix_226_closed(&census, Some(&fleet)));
        fleet["inventory"]["entries"][0]["archive_metadata_sha256"] = json!(sha);
        census["active_verification_226_launch"] = json!({"owner": "active"});
        assert!(!suffix_226_closed(&census, Some(&fleet)));
        census["active_verification_226_launch"] = Value::Null;
        census["capacity"]["pending_suffix226_memory_bytes"] = json!(1);
        assert!(!suffix_226_closed(&census, Some(&fleet)));
    }
}
