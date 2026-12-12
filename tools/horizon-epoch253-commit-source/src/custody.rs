//! Only recorded controls are read by --check-epoch253-custody. Keep the
//! original three root-write-only guard sample modes under exact digest pins.
use super::*;

const PINS: &[u8] = include_bytes!("custody.json");
const NODE_SHA: &str = "67691e853b6700d8e15f65a7c3ab8ea589f50597013707155561e7a1f29f56d0";
const WORKER: &str = "/var/lib/jetstreamer/horizon-supported235-shrink-debt-e3f15eb2-v1/jetstreamer-historical-worker-v1-7-15";
const WORKER_SHA: &str = "c3b2c33420bcf6b6809d7f0b43309e7d57d2791a88e2d4074d21d4f636c521e4";
const GUARD_SHA: &str = "938889f9dcca0b4bf271cf8c2cbad985edc3d841f944d132f1e96c8fad81386d";
const FLOOR: u64 = 792_279_445_655;
const CAP: u64 = 506_191_984_640;

pub(super) fn reference(pins: &Value, name: &str) -> Value {
    json!({"path":pins[name]["path"],"sha256":pins[name]["sha256"]})
}

pub(super) fn load() -> Result<(Value, Value)> {
    let pins: Value = serde_json::from_slice(PINS)?;
    let mut docs = json!({});
    let members = pins.as_object().context("E253 pins")?;
    ensure!(members.len() == 17, "E253 pin count");
    for (name, spec) in members {
        let mode = match name.as_str() {
            "active_guard" | "first_guard" | "progress_guard" => 0o600,
            "token" | "manifest" => 0o444,
            _ => 0o400,
        };
        let path = Path::new(text(spec, "path")?);
        let length = spec["length"].as_u64().context("record length")?;
        ensure!(
            spec["mode"] == mode
                && length <= 128 * 1024
                && path.starts_with("/var/lib/jetstreamer"),
            "control pin {name}"
        );
        let (raw, _) = read_bound(path, length, 0, mode)?;
        ensure!(
            raw.len() as u64 == length && sha256(&raw) == spec["sha256"],
            "control changed: {name}"
        );
        docs[name.as_str()] = serde_json::from_slice(&raw)?;
    }
    Ok((pins, docs))
}

fn guard(sample: &Value, plan: &Value, phase: &str) -> Result<()> {
    let p = &sample["producer"];
    let (id, state, sub, pid) = if phase == "first" {
        (
            "c79cf949674d4ef2b8f22c7326c30042",
            "activating",
            "start-pre",
            0,
        )
    } else if phase == "progress" {
        ("504e74456b124be58bbea71b8b72e485", "active", "running", PID)
    } else {
        ensure!(phase == "registration", "unexpected guard phase");
        ("2e0398e278fd44fe8c7da01fdf40ac39", "active", "running", PID)
    };
    ensure!(
        sample["schema"] == "jetstreamer-horizon-standalone-guard-sample-v1"
            && sample["guard_invocation_id"] == id
            && sample["guard_sha256"] == GUARD_SHA
            && sample["plan"] == plan["path"]
            && sample["plan_sha256"] == plan["sha256"]
            && sample["producer_invocation_id"] == IID
            && sample["producer_stop_enabled"] == true
            && sample["minimum_free_bytes"] == FLOOR
            && sample["maximum_root_physical_bytes"] == CAP
            && sample["maximum_worker_vmas"] == 3_500_000
            && sample.get("trip_reason") == Some(&Value::Null)
            && sample.get("worker_observation_error") == Some(&Value::Null)
            && sample.get("root_physical_observation_error") == Some(&Value::Null)
            && sample["r2_mutations"] == false
            && sample["remote_mutations"] == false
            && p["active"] == state
            && p["sub"] == sub
            && p["pid"] == pid
            && p["invocation_id"] == IID
            && p["restart_policy"] == "no"
            && p["restarts"] == 0
            && p["result"] == "success"
            && p["cgroup"] == format!("/system.slice/{PRODUCER}"),
        "guard release/sample"
    );
    Ok(())
}

pub(super) fn validate(pins: &Value, docs: &Value) -> Result<()> {
    let r = |key: &str| reference(pins, key);
    for name in [
        "registration",
        "admission",
        "profile",
        "inputs",
        "progress",
        "preparation",
    ] {
        ensure!(
            docs[name]["epoch"] == 253 && docs[name]["publication_authorized"] == false,
            "foreign or publishing {name}"
        );
    }
    let reg = &docs["registration"];
    let token = &docs["token"];
    let admission = &docs["admission"];
    let handoff = &docs["handoff"];
    let guard_plan = &docs["guard_plan"];
    let profile = &docs["profile"];
    let source = &docs["inputs"];
    let prep = &docs["preparation"];
    let worker = json!({"path":WORKER,"sha256":WORKER_SHA});
    ensure!(
        reg["schema"] == "foundation-epoch253-replay-cadence-registration-v1"
            && reg["unit"] == PRODUCER
            && reg["run_root"] == ROOT
            && reg["invocation_id"] == IID
            && reg["main_pid"] == PID
            && reg["ready"] == false
            && reg["worker"] == worker
            && reg["profile"] == r("profile")
            && reg["handoff"] == r("handoff")
            && reg["admission"] == r("admission")
            && reg["active_guard"] == r("active_guard"),
        "registration identity or references"
    );
    // The release token has no epoch or publication flag. These are bound via
    // admission and registration. The exact timer field is guard_timer_invocation.
    ensure!(
        handoff["producer"] == PRODUCER
            && handoff["invocation_id"] == IID
            && handoff["ready"] == false
            && handoff["launch_token"] == r("token")
            && handoff["admission"] == r("admission")
            && handoff["guard_plan"] == r("guard_plan")
            && token["schema"] == "foundation-epoch253-guard-release-v1"
            && token["unit"] == PRODUCER
            && token["invocation_id"] == IID
            && token["guard_timer_invocation"] == TIMER_IID
            && token["admission"] == r("admission")
            && token["guard_plan"] == r("guard_plan")
            && token["first_guard"] == r("first_guard"),
        "guard token or release chain"
    );
    ensure!(
        admission["schema"] == "foundation-epoch253-full-replay-admission-v1"
            && admission["boot_id"] == BOOT_UUID
            && admission["guard_minimum_free_bytes"] == FLOOR
            && admission["profile"] == r("profile")
            && admission["roster"] == r("roster")
            && docs["roster"]["epoch"] == 253
            && docs["roster"]["schema"] == "foundation-epoch253-full-replay-roster-binding-v1"
            && guard_plan["schema"] == "jetstreamer-horizon-standalone-guard-plan-v1"
            && guard_plan["unit"] == PRODUCER
            && guard_plan["invocation_id"] == IID
            && guard_plan["worker_root"] == ROOT
            && guard_plan["maximum_root_physical_bytes"] == CAP
            && guard_plan["minimum_free_bytes"] == FLOOR
            && guard_plan["maximum_worker_vmas"] == 3_500_000,
        "admission or actual guard plan"
    );
    guard(&docs["first_guard"], &pins["guard_plan"], "first")?;
    guard(&docs["active_guard"], &pins["guard_plan"], "registration")?;
    guard(&docs["progress_guard"], &pins["guard_plan"], "progress")?;
    ensure!(
        prep["schema"] == "foundation-epoch253-full-static-handoff-v1"
            && prep["profile"] == r("profile")
            && prep["inputs"] == r("inputs")
            && prep["guard_plan"] == r("static_guard_plan")
            && prep["guard_validation"] == r("guard_validation")
            && prep["namespace"] == r("namespace")
            && docs["namespace"]["profile"] == r("profile")
            && docs["namespace"]["private_state_writable"] == true
            && docs["namespace"]["worker_started"] == false
            && docs["namespace"]["host_guard_sees_empty_placeholders"] == true
            && docs["guard_validation"]["validated"] == true
            && docs["guard_validation"]["unit"] == PRODUCER
            && docs["guard_validation"]["plan_sha256"] == pins["static_guard_plan"]["sha256"]
            && docs["static_guard_plan"]["unit"] == PRODUCER
            && docs["static_guard_plan"]["worker_root"] == ROOT,
        "static E253 preparation"
    );
    let manifest = text(&pins["manifest"], "path")?;
    let fingerprint = format!("sha256:{FINGERPRINT}");
    let archive = format!("{ROOT}/input/snapshot-{BOOTSTRAP}-{BOOTSTRAP_HASH}.tar.zst");
    ensure!(
        profile["schema"] == "foundation-epoch253-full-runtime-profile-v1"
            && profile["unit"] == PRODUCER
            && profile["worker_root"] == ROOT
            && profile["guard_unit"] == GUARD.strip_suffix(".service").context("guard stem")?
            && profile["guard"]["sha256"] == GUARD_SHA
            && profile["inputs"] == r("inputs")
            && profile["static_guard_plan"] == r("static_guard_plan")
            && profile["maximum_root_physical_bytes"] == CAP
            && profile["properties"]["Restart"] == "no"
            && profile["argv"]
                == json!([
                    NODE,
                    "253",
                    OUTPUT,
                    "--verify",
                    "--root-checkpoint-cohort",
                    format!("--cohort-manifest={manifest}"),
                    format!("--cohort-manifest-fingerprint={fingerprint}"),
                    format!("--snapshot-archive={archive}")
                ])
            && profile["environment"]["JETSTREAMER_PRIVATE_RUN_ROOT"] == format!("{ROOT}/state"),
        "producer command or state directory"
    );
    ensure!(
        source["schema"] == "foundation-epoch253-full-replay-input-envelope-v1"
            && source["node"] == json!({"path":NODE,"sha256":NODE_SHA})
            && source["worker"] == worker
            && source["manifest"] == r("manifest")
            && source["slot_ranges_override"]
                == json!({
                "path":profile["environment"]["JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST"],
                "sha256":profile["environment"]["JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256"]})
            && source["readonly_bindings"] == profile["readonly_bindings"]
            && source["readonly_bindings"][0]["destination"] == archive
            && source["readonly_bindings"][0]["sha256"] == source["bootstrap"]["sha256"]
            && source["readonly_bindings"][0]["path"] == source["bootstrap"]["path"]
            && source["readonly_bindings"][0]["bytes"] == source["bootstrap"]["size"]
            && profile["properties"]["AllowedCPUs"] == "8-15"
            && profile["properties"]["MemoryMax"] == "128000000000"
            && profile["properties"]["MemorySwapMax"] == "0"
            && source["bootstrap"]["generation"] == 1_638_564_437_434_808u64
            && source["terminal_checkpoint"]["slot"] == CHECKPOINT
            && source["terminal_checkpoint"]["generation"] == 1_638_818_595_616_653u64
            && source["terminal_checkpoint"]["accounts_hash"] == CHECKPOINT_HASH,
        "node, worker or admitted checkpoint"
    );
    let binds = source["readonly_bindings"]
        .as_array()
        .context("input bindings")?;
    let observed = docs["namespace"]["bindings"]
        .as_array()
        .context("namespace bindings")?;
    ensure!(
        binds.len() == 4 && observed.len() == binds.len(),
        "expected four mounts"
    );
    for (binding, actual) in binds.iter().zip(observed.iter()) {
        ensure!(
            actual["mount_read_only"] == true
                && ["destination", "bytes", "device", "inode"]
                    .iter()
                    .all(|&k| actual[k] == binding[k]),
            "namespace mount differs from input"
        );
    }
    let manifest = &docs["manifest"];
    let mut epochs = manifest["manifest"]["epochs"]
        .as_array()
        .context("manifest epochs")?
        .iter()
        .filter(|entry| entry["epoch"] == 253);
    let epoch = epochs.next().context("manifest lacks E253")?;
    let [checkpoint] = epoch["post_bootstrap_root_checkpoints"]
        .as_array()
        .context("checkpoints")?
        .as_slice()
    else {
        bail!("expected one E253 checkpoint")
    };
    ensure!(
        epochs.next().is_none()
            && manifest["manifest_fingerprint"] == fingerprint
            && epoch["verification_cohort"] == json!({"first_epoch":253,"last_epoch":253})
            && epoch["bootstrap"]["slot"] == BOOTSTRAP
            && epoch["bootstrap"]["accounts_hash"] == BOOTSTRAP_HASH
            && epoch["bootstrap"]["generation"] == source["bootstrap"]["generation"]
            && *checkpoint == source["terminal_checkpoint"]
            && checkpoint["slot"] == CHECKPOINT
            && checkpoint["accounts_hash"] == CHECKPOINT_HASH
            && checkpoint["generation"] == source["terminal_checkpoint"]["generation"],
        "singleton manifest membership or checkpoint"
    );
    let progress = &docs["progress"];
    ensure!(
        progress["schema"] == "foundation-epoch253-first-protected-progress-v1"
            && progress["registration"] == r("registration")
            && progress["active_guard"] == r("progress_guard")
            && progress["invocation_id"] == IID
            && progress["boot_id"] == BOOT
            && progress["admission"] == r("admission"),
        "first protected progress registration"
    );
    let samples = progress["first_native_samples"]
        .as_array()
        .context("samples")?;
    ensure!(samples.len() == 2, "progress sample count");
    for (sample, slot) in samples.iter().zip([109_296_056, 109_296_085]) {
        let journal = &sample["journal"];
        ensure!(
            sample["slot"] == slot
                && journal["_BOOT_ID"] == BOOT
                && journal["_PID"] == PID.to_string()
                && journal["_SYSTEMD_UNIT"] == PRODUCER
                && journal["_SYSTEMD_INVOCATION_ID"] == IID
                && text(journal, "MESSAGE")?
                    .contains(&format!("progress slot {slot}/{EPOCH_END} ")),
            "foreign E253 initial progress"
        );
    }
    Ok(())
}

pub(super) fn check() -> Result<Value> {
    let (pins, docs) = load()?;
    validate(&pins, &docs)?;
    Ok(
        json!({"schema":"foundation-epoch253-terminal-custody-v1","epoch":253,
        "state":"static-custody-verified","unit":PRODUCER,"invocation_id":IID,"main_pid":PID,
        "boot_id":BOOT,"registration":reference(&pins,"registration"),
        "guard_token":reference(&pins,"token"),"guard_timer_invocation":TIMER_IID,
        "control_pins_sha256":sha256(PINS),"control_count":17,
        "terminal_checked":false,"capacity_released":false,"publication_authorized":false}),
    )
}
