use super::*;

pub(super) const SCHEMA: &str = "foundation-epoch229-hourly-demotion-roster-v1";
pub(super) const UNIT: &str = "horizon-qualify-229-hourly-compact-transaction-demotion-v1.service";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon229-hourly-transaction-demotion-v1";
pub(super) const GUARD: &str = "horizon-229-hourly-transaction-demotion-protective-v1";
pub(super) const GUARD_SERVICE: &str =
    "horizon-229-hourly-transaction-demotion-protective-v1.service";
pub(super) const GUARD_BINARY: &str =
    "/var/lib/jetstreamer/horizon229-transaction-demotion-native-guard-v1/guard";
const RUN_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-transaction-demotion-v1";
pub(super) const CPUS: &str = "0-5,7,11-12";
pub(super) const EXCLUSIVE: &str = "0-5,7,11-12,64-69,71,75-76";
const PRODUCER_CPUS: &str = "0-5,7,12";
const SCRATCH: u64 = 72 << 30;
const PRODUCER: u64 = 104 << 30;
const GUARD_MEMORY: u64 = 1 << 30;
pub(super) const LAUNCHER: u64 = 512 << 20;
const HOME: u64 = 4 << 30;
const RECEIPTS: u64 = 80 << 20;
pub(super) const MEMORY: u64 = PRODUCER + GUARD_MEMORY + LAUNCHER;
pub(super) const DISK: u64 = HOME + RECEIPTS;

const SOURCE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon229-transaction-demotion-replay-placement-v1/scope-preparation.json",
    "2538b15dd21776ba4bee32cdd5f3395acad91237adadce88e27bd1477cb3e538",
);
const OLD_GUARD_FIXTURE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon229-hourly-native-split-fixture-v3/qualification.json",
    "b6ecc9ae561dd0d67ad098e35c57713d7c5cab9318b8b59f82bd9be90dae933f",
);

pub(super) fn inputs() -> Result<Value> {
    let source = Bound::new(SOURCE.0, SOURCE.1);
    let armed = source.sealed()?;
    let native_receipt = binding(&armed["native_acceptance"])?;
    let native = native_receipt.sealed()?;
    let prior = Bound::new(OLD_GUARD_FIXTURE.0, OLD_GUARD_FIXTURE.1);
    let guard_fixture = prior.sealed()?;
    let node = binding(&armed["node"])?;
    let worker = binding(&armed["worker"])?;
    let guard_path = Path::new(GUARD_BINARY);
    let guard_proof = guard_path.with_file_name("acceptance.json");
    let guard_receipt = Bound::new(&guard_proof, hash(&guard_proof)?);
    let guard_accepted = guard_receipt.sealed()?;
    let guard = binding(&guard_accepted["guard"])?;
    node.artifact()?;
    worker.artifact()?;
    guard.artifact()?;
    ensure!(
        armed["schema"] == "foundation-epoch229-hourly-demotion-prospective-scope-v1"
            && armed["epoch"] == 229
            && armed["slots"] == json!([98_939_267u64, 98_940_235u64])
            && armed["run_root"] == RUN_ROOT
            && armed["capability"]["run_root"] == RUN_ROOT
            && armed["capability"]["worker_sha256"] == worker.sha256
            && armed["capability"]["worker_spawned"] == false
            && armed["admission_issued"] == false
            && armed["publication_authorized"] == false
            && native["schema"] == "foundation-epoch229-hourly-native-binaries-handoff-v1"
            && native["native_worker_tests"] == 3
            && native["native_parent_tests"] == 2
            && native["replay_started"] == false
            && guard.path == guard_path
            && guard_accepted["schema"] == "foundation-epoch229-demotion-guard-acceptance-v1"
            && guard_accepted["source_revision"] == "f843827c74cad24edfeb6e4e4d12bd7ccb598878"
            && guard_accepted["guard_unit"] == UNIT
            && guard_accepted["run_root"] == RUN_ROOT
            && guard_accepted["exact_root_test_passed"] == true
            && guard_accepted["earlier_guard"] == armed["guard_reference"]
            && guard_fixture["guard"] == armed["guard_reference"],
        "epoch 229 private demotion replay input or guard binding changed"
    );
    Ok(json!({
        "scope":source,"native_acceptance":native_receipt,"guard_fixture":prior,"guard_acceptance":guard_receipt,
        "node":node,"worker":worker,"guard":guard,"issuer":guard_fixture["issuer"],
    }))
}

pub(super) fn quote(prepared: &Value, floor: u64) -> Result<Value> {
    ensure!(
        &inputs()? == prepared,
        "epoch 229 candidate bindings changed during roster fit"
    );
    Ok(json!({
        "inputs":prepared,"unit":UNIT,"run_root":RUN_ROOT,"first_slot":98_939_267_u64,"last_slot":98_940_235_u64,
        "producer_cpus":units::parse_cpu_list(PRODUCER_CPUS)?,"guard_cpu":11,
        "exclusive_online_cpus":units::parse_cpu_list(EXCLUSIVE)?,
        "producer_memory_bytes":PRODUCER,"guard_memory_bytes":GUARD_MEMORY,"launcher_memory_bytes":LAUNCHER,
        "tmpfs_bytes_inside_producer_cgroup":SCRATCH,"maximum_swap_bytes":0,
        "home_tree_bytes":HOME,"external_evidence_bytes":RECEIPTS,"minimum_free_bytes":floor,
        "historical_trace":false,"entry_replay_authorized":false,"publication_authorized":false,
    }))
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    let registration_path = Path::new(STATE).join("cadence-registration.json");
    let reference = Bound::new(&registration_path, hash(&registration_path)?);
    let registration = reference.sealed()?;
    let admission = binding(&registration["admission"])?.sealed()?;
    let roster = binding(&admission["roster"])?.sealed()?;
    let scope = &roster["epoch229_hourly_demotion_quote"];
    let floor = num(scope, "minimum_free_bytes")?;
    let expected = inputs()?;
    let profile = binding(&registration["profile"])?.sealed()?;
    let plan_ref = binding(&registration["guard_plan"])?;
    let plan = plan_ref.sealed()?;
    let sample_ref = binding(&registration["active_guard"])?;
    let sample = sample_ref.sealed()?;
    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let invocation = text(&owner, "InvocationID")?;
    let pid = text(&owner, "MainPID")?.parse::<u64>()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let node = binding(&expected["node"])?;
    let exe = fs::metadata(proc.join("exe"))?;
    let pinned = fs::metadata(&node.path)?;
    let argv = profile["argv"]
        .as_array()
        .context("epoch 229 argv")?
        .iter()
        .map(|arg| arg.as_str().context("epoch 229 argument"))
        .collect::<Result<Vec<_>>>()?
        .join("\0")
        + "\0";
    ensure!(
        registration["schema"] == "jetstreamer-historical-performance-launch-receipt-v1"
            && registration["epoch"] == 229
            && registration["unit"] == UNIT
            && registration["run_root"] == RUN_ROOT
            && registration["launched"] == true
            && registration["canonical_epoch_publication_authorized"] == false
            && registration["invocation_id"] == invocation
            && registration["main_pid"] == pid
            && registration["process_start_ticks"] == ticks
            && admission["schema"] == "foundation-epoch229-hourly-demotion-admission-v1"
            && admission["profile"] == registration["profile"]
            && admission["admitted"] == true
            && roster["schema"] == SCHEMA
            && roster["capacity"]["fits"] == true
            && roster["capacity"]["candidate_disk_bytes"] == DISK
            && roster["capacity"]["candidate_total_memory_bytes"] == MEMORY
            && scope == &quote(&expected, floor)?
            && profile["node"] == expected["node"]
            && profile["historical_trace"] == false
            && profile["source"] == expected["scope"]
            && profile["native_acceptance"] == expected["native_acceptance"]
            && profile["worker"]["sha256"] == expected["worker"]["sha256"]
            && registration["worker"] == profile["worker"]
            && profile["publication_authorized"] == false
            && plan["unit"] == UNIT
            && plan["invocation_id"] == invocation
            && plan["worker_root"] == RUN_ROOT
            && plan["minimum_free_bytes"] == floor
            && plan["maximum_root_physical_bytes"] == HOME
            && sample["plan"] == json!(plan_ref.path)
            && sample["plan_sha256"] == plan_ref.sha256
            && sample["guard_sha256"] == expected["guard"]["sha256"]
            && sample["trip_reason"].is_null()
            && sample["producer_invocation_id"] == invocation
            && units::parse_cpu_list(text(&owner, "AllowedCPUs")?)?
                == units::parse_cpu_list(PRODUCER_CPUS)?
            && (exe.dev(), exe.ino()) == (pinned.dev(), pinned.ino())
            && fs::read(proc.join("cmdline"))? == argv.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 229 launch, fit or live protection binding changed"
    );
    let memory = live::finite_owner(&owner, UNIT, invocation, PRODUCER)?;
    let guard_booking = json!({"sample":sample_ref,"floor_bytes":floor,"cap_bytes":HOME});
    Ok(LiveReplay {
        reference,
        unit: UNIT,
        owner,
        memory,
        ticks,
        guard_booking,
        receipt_disk: RECEIPTS,
    })
}

pub(super) fn release_observation(
    n: &mut Native,
    rows: &mut Vec<Value>,
) -> Result<Option<Bound>> {
    let Some(index) = rows.iter().position(|row| row["producer"]["Id"] == UNIT) else {
        return Ok(None);
    };
    let observed = &rows[index];
    let invocation = text(&observed["producer"], "InvocationID")?;
    let main_pid = text(&observed["producer"], "MainPID")?.parse::<u64>()?;
    let state = Path::new(STATE);
    let path = state.join("terminal.json");
    let reference = Bound::new(&path, hash(&path)?);
    let terminal = reference.sealed()?;
    let launch_ref = binding(&terminal["launch"])?;
    let launch = launch_ref.sealed()?;
    let drained = n.show_fields(UNIT, "ActiveState,MainPID,ControlGroup,Job")?;
    ensure!(
        observed["epoch"] == 229
            && observed["phase"] == "diagnostic-qualification"
            && observed["ordinary_replay_claim"] == false
            && launch_ref.path == state.join("cadence-registration.json")
            && launch["unit"] == UNIT
            && launch["invocation_id"] == invocation
            && launch["main_pid"] == main_pid
            && terminal["schema"] == "foundation-epoch229-hourly-demotion-terminal-v1"
            && terminal["epoch"] == 229
            && terminal["invocation_id"] == invocation
            && terminal["exit_status"] == 0
            && terminal["guard_drained"] == true
            && terminal["producer"] == drained
            && drained == json!({"ActiveState":"inactive","MainPID":"0","ControlGroup":"","Job":""})
            && !Path::new("/sys/fs/cgroup/system.slice").join(UNIT).exists(),
        "epoch 229 terminal does not bind the accepted replay and producer drain"
    );
    let event = n.run(
        "/usr/bin/journalctl",
        &[
            "-b",
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={UNIT}"),
            &format!("INVOCATION_ID={invocation}"),
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ],
    )?;
    let event: Value = serde_json::from_slice(&event).context("epoch 229 PID 1 exit")?;
    let pid1 = binding(&terminal["pid1"])?;
    ensure!(pid1.path == state.join("pid1.jsonl"), "epoch 229 PID 1 receipt path changed");
    trusted_parents(&pid1.path)?;
    let retained = pid1.bytes(true)?;
    ensure!(
        retained.split(|byte| *byte == b'\n').any(|line| {
            serde_json::from_slice::<Value>(line).is_ok_and(|row| row == event)
        }),
        "epoch 229 retained exit does not match PID 1"
    );
    rows.remove(index);
    Ok(Some(reference))
}

pub(super) fn require_guard_drained(n: &mut Native) -> Result<()> {
    let timer = n.show_fields(&format!("{GUARD}.timer"), "ActiveState,Job")?;
    let service = n.show_fields(GUARD_SERVICE, "ActiveState,MainPID,ControlGroup,Job")?;
    ensure!(
        timer["ActiveState"] == "inactive"
            && timer["Job"] == ""
            && matches!(service["ActiveState"].as_str(), Some("inactive" | "failed"))
            && service["MainPID"] == "0"
            && service["ControlGroup"] == ""
            && service["Job"] == ""
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(GUARD_SERVICE)
                .exists(),
        "epoch 229 guard must drain before releasing its booking"
    );
    Ok(())
}
