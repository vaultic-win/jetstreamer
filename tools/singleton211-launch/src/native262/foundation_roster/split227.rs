use super::*;

pub(super) const SCHEMA: &str = "foundation-epoch227-split-comparison-roster-v1";
pub(super) const UNIT: &str = "horizon-qualify-227-v1625-bounded-resource-split-v1.service";
pub(super) const RUN_ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/bounded-resource-227-v1625-split-v1";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon227-split-production-v1";
pub(super) const GUARD: &str = "horizon-227-split-production-protective-v1";
pub(super) const GUARD_SERVICE: &str = "horizon-227-split-production-protective-v1.service";
const GUARD_TIMER: &str = "horizon-227-split-production-protective-v1.timer";
const CONTROLLER: &str = "qa-227-split-controller-v1.service";
const GUARD_SLICE: &str = "system-qa227split.slice";
pub(super) const GUARD_BINARY: &str =
    "/var/lib/jetstreamer/horizon227-startup-runner-fixture-v1/native-periodic/guard";
pub(super) const PRODUCER_CPUS: &str = "24-31";
pub(super) const GUARD_CPU: u64 = 10;
pub(super) const CPUS: &str = "10,24-31";
pub(super) const EXCLUSIVE: &str = "10,24-31,74,88-95";
pub(super) const PRODUCER_MEMORY: u64 = 144 << 30;
pub(super) const GUARD_MEMORY: u64 = 1 << 30;
pub(super) const HOME_BYTES: u64 = (12 << 30) + (80 << 20);
pub(super) const EXTERNAL_EVIDENCE: u64 = 16 << 20;
const TMPFS: u64 = 96 << 30;
const TARGET: u64 = 98_091_122;
const MINIMUM_FREE: u64 = 3_770_104_987_645;
const RUNNER: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-split-runtime-assets-v1/runner",
    "a156d556958aca83422b2ffe1ad2fdafd8c8935292463579a684f98ccb0f73be",
);
const CAPABILITY: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-split-runtime-assets-v1/capability.json",
    "aaedaf707c6d36eb98e539a0a94daba78c58db330e25098e4f5b50212e9fa620",
);
const FIXTURE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-startup-runner-fixture-v1/native-periodic/qualification.json",
    "d9838b1702ec58159b5335d1980894ad503ed42874cef4ca402ce5f1994b8d46",
);
const VOTE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-bounded-replay-expected-vote-v1/expected-vote.json",
    "452bbb8366bc812f6f74a74a711485b1ff28f92b5d92b6cbb1b58e61e0a80a80",
);

pub(super) fn inputs() -> Result<Value> {
    let runner = Bound::new(RUNNER.0, RUNNER.1);
    runner.artifact()?;
    let capability = Bound::new(CAPABILITY.0, CAPABILITY.1);
    let checked = capability.sealed()?;
    let plan = Bound::new(
        text(&checked["bindings"], "plan_path")?,
        text(&checked["bindings"], "plan_sha256")?,
    );
    let scope = plan.sealed()?;
    ensure!(
        checked["schema"] == "jetstreamer-private-epoch227-v1625-comparison-capability-v1"
            && hex(text(&checked, "invocation_id")?, 32)
            && checked["bindings"]["self_sha256"] == runner.sha256
            && checked["node_sha256"] == scope["node"]["sha256"]
            && checked["worker_started"] == false
            && checked["entry_replay"] == false
            && checked["target_slot"] == TARGET
            && scope["target_slot"] == TARGET
            && checked["split_storage"]["scratch_cap_bytes"] == TMPFS
            && checked["split_storage"]["all_three_index_projections_verified"] == true
            && checked["split_storage"]["scratch_device_separate_from_home"] == true,
        "epoch 227 real-parent preflight differs from the bounded replay"
    );
    let fixture = Bound::new(FIXTURE.0, FIXTURE.1);
    let tested = fixture.sealed()?;
    let guard = binding(&tested["guard"])?;
    guard.artifact()?;
    ensure!(
        tested["schema"] == "foundation-epoch227-native-guarded-startup-fixture-v1"
            && guard.path == Path::new(GUARD_BINARY)
            && tested["real_guard_samples"] == true
            && tested["cases"]["passes"]["published_sample"].is_object()
            && tested["cases"]["expires"]["stop_completion"].is_object(),
        "epoch 227 native startup handoff is unqualified"
    );
    let vote = Bound::new(VOTE.0, VOTE.1);
    let expected = vote.sealed()?;
    ensure!(
        expected["schema"] == "foundation-epoch227-bounded-replay-expected-vote-v1"
            && expected["epoch"] == 227
            && expected["slot"] == TARGET
            && expected["positive_replay_vote_observed"] == false,
        "epoch 227 canonical vote packet differs"
    );
    Ok(json!({
        "runner":runner,"guard":guard,"native_startup_fixture":fixture,
        "capability":capability,"capability_plan":plan,"expected_vote":vote
    }))
}

pub(super) fn quote(prepared: &Value, protected_floor: u64) -> Result<Value> {
    ensure!(
        protected_floor >= MINIMUM_FREE && &inputs()? == prepared,
        "epoch 227 protected floor or qualified inputs changed during the roster fit"
    );
    Ok(json!({
        "inputs":prepared,"unit":UNIT,"run_root":RUN_ROOT,"target_slot":TARGET,
        "producer_cpus":units::parse_cpu_list(PRODUCER_CPUS)?,"guard_cpu":GUARD_CPU,
        "exclusive_online_cpus":units::parse_cpu_list(EXCLUSIVE)?,
        "producer_memory_bytes":PRODUCER_MEMORY,"guard_memory_bytes":GUARD_MEMORY,
        "tmpfs_bytes":TMPFS,"maximum_swap_bytes":0,"home_tree_and_evidence_bytes":HOME_BYTES,
        "external_evidence_bytes":EXTERNAL_EVIDENCE,
        "minimum_free_bytes":protected_floor,"entry_replay_authorized":false
    }))
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    let state = Path::new(STATE);
    let registration_path = state.join("launch.json");
    let reference = Bound::new(&registration_path, hash(&registration_path)?);
    let launch = reference.sealed()?;
    let quote_ref = binding(&launch["roster"])?;
    let admitted = quote_ref.sealed()?;
    let scope = &admitted["epoch227_split_comparison_quote"];
    let input = inputs()?;
    let runner = binding(&input["runner"])?;
    let runner_plan = binding(&launch["runner_plan"])?;
    let runner_scope = runner_plan.sealed()?;
    let release = binding(&launch["startup_release"])?.sealed()?;
    let guard_plan = binding(&release["guard_plan"])?;
    let guard = guard_plan.sealed()?;
    let sample_pin = binding(&release["published_sample"])?;
    let sample = sample_pin.sealed()?;
    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let invocation = text(&owner, "InvocationID")?;
    let pid = text(&owner, "MainPID")?.parse::<u64>()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let mounted_exe = fs::metadata(proc.join("exe"))?;
    let pinned_exe = fs::metadata(&runner.path)?;
    let argv = [
        runner.path.to_str().context("epoch 227 runner path")?,
        runner_plan
            .path
            .to_str()
            .context("epoch 227 runner plan path")?,
        "--plan-sha256",
        &runner_plan.sha256,
        "--self-sha256",
        &runner.sha256,
    ]
    .join("\0")
        + "\0";
    ensure!(
        launch["schema"] == "foundation-epoch227-split-launch-v1"
            && launch["epoch"] == 227
            && launch["unit"] == UNIT
            && launch["invocation_id"] == invocation
            && launch["main_pid"] == pid
            && launch["process_start_ticks"] == ticks
            && launch["publication_authorized"] == false
            && admitted["schema"] == SCHEMA
            && admitted["capacity"]["fits"] == true
            && admitted["capacity"]["candidate_disk_bytes"] == HOME_BYTES + EXTERNAL_EVIDENCE
            && admitted["capacity"]["candidate_total_memory_bytes"]
                == PRODUCER_MEMORY + GUARD_MEMORY
            && scope == &quote(&input, num(&scope, "minimum_free_bytes")?)?,
        "epoch 227 launch does not match its accepted fit"
    );
    let floor = num(scope, "minimum_free_bytes")?;
    let released = &release["producer"];
    let published = &sample["epoch227_startup"];
    ensure!(
        runner_scope["unit"] == UNIT
            && runner_scope["run_root"] == RUN_ROOT
            && runner_scope["minimum_free_bytes"] == floor
            && runner_scope["target_slot"] == TARGET
            && release["source_sample"]["sha256"] == sample_pin.sha256
            && sample_pin.path
                == state
                    .join("startup")
                    .join(invocation)
                    .join("guard-sample.json")
            && released["unit"] == UNIT
            && released["producer_invocation_id"] == invocation
            && released["main_pid"] == pid
            && released["main_pid_start_ticks"] == ticks
            && released["mount_namespace_inode"] == fs::metadata(proc.join("ns/mnt"))?.ino()
            && published["producer_invocation_id"] == invocation
            && published["main_pid"] == pid
            && published["main_pid_start_ticks"] == ticks
            && published["mount_namespace_inode"] == released["mount_namespace_inode"]
            && sample["guard_sha256"] == input["guard"]["sha256"]
            && sample["plan_sha256"] == guard_plan.sha256
            && sample["plan"] == json!(guard_plan.path)
            && sample["trip_reason"].is_null()
            && guard["unit"] == UNIT
            && guard["invocation_id"] == invocation
            && guard["worker_root"] == RUN_ROOT
            && guard["minimum_free_bytes"] == floor
            && guard["maximum_root_physical_bytes"] == HOME_BYTES
            && owner["AllowedCPUs"] == PRODUCER_CPUS
            && (mounted_exe.dev(), mounted_exe.ino()) == (pinned_exe.dev(), pinned_exe.ino())
            && fs::read(proc.join("cmdline"))? == argv.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 227 startup release or live invocation changed"
    );
    let memory = live::finite_owner(&owner, UNIT, invocation, PRODUCER_MEMORY)?;
    let guard_booking = json!({"sample":sample_pin,"floor_bytes":floor,"cap_bytes":HOME_BYTES});
    Ok(LiveReplay {
        reference,
        unit: UNIT,
        owner,
        memory,
        ticks,
        guard_booking,
        receipt_disk: EXTERNAL_EVIDENCE,
    })
}

pub(super) fn release_observation(n: &mut Native, rows: &mut Vec<Value>) -> Result<Option<Bound>> {
    let Some(index) = rows.iter().position(|row| row["producer"]["Id"] == UNIT) else {
        return Ok(None);
    };
    let observed = &rows[index];
    let owner = &observed["producer"];
    let invocation = text(owner, "InvocationID")?;
    let pid = text(owner, "MainPID")?.parse::<u64>()?;
    let state = Path::new(STATE);
    let path = state.join("terminal.json");
    let reference = Bound::new(&path, hash(&path)?);
    let terminal = reference.sealed()?;
    let launch_ref = binding(&terminal["launch"])?;
    let launch = launch_ref.sealed()?;
    let producer = n.show_fields(UNIT, "Id,ActiveState,MainPID,InvocationID,ControlGroup,Job")?;
    let guard = &terminal["guard_drained"];
    let controller = n.show_fields(CONTROLLER, "ActiveState,MainPID,ControlGroup,Job")?;
    ensure!(
        observed["epoch"] == 227
            && observed["phase"] == "bounded-replay"
            && observed["ordinary_replay_claim"] == false
            && hex(invocation, 32)
            && pid > 0
            && owner["ControlGroup"] == format!("/system.slice/{UNIT}")
            && launch_ref.path == state.join("launch.json")
            && launch["schema"] == "foundation-epoch227-split-launch-v1"
            && launch["unit"] == UNIT
            && launch["invocation_id"] == invocation
            && launch["main_pid"] == pid
            && terminal["schema"] == "foundation-epoch227-split-terminal-v1"
            && terminal["epoch"] == 227
            && terminal["unit"] == UNIT
            && terminal["invocation_id"] == invocation
            && terminal["producer_drained"]["Id"] == UNIT
            && guard["Id"] == GUARD_SERVICE
            && matches!(guard["ActiveState"].as_str(), Some("inactive" | "failed"))
            && guard["MainPID"] == "0"
            && guard["ControlGroup"] == ""
            && guard["Job"] == ""
            && terminal["producer_exit"]["Result"] == "success"
            && terminal["publication_authorized"] == false
            && ["Id", "ActiveState", "MainPID", "ControlGroup", "Job"]
                .iter()
                .all(|key| terminal["producer_drained"][*key] == producer[*key])
            && producer["ActiveState"] == "inactive"
            && producer["MainPID"] == "0"
            && producer["ControlGroup"] == ""
            && producer["Job"] == ""
            && (producer["InvocationID"] == "" || producer["InvocationID"] == invocation)
            && controller == json!({"ActiveState":"inactive","MainPID":"0","ControlGroup":"","Job":""})
            && !Path::new("/sys/fs/cgroup/system.slice").join(UNIT).exists()
            && !Path::new("/sys/fs/cgroup/system.slice").join(GUARD_SLICE).join(CONTROLLER).exists(),
        "epoch 227 terminal does not bind the accepted replay and drained controller"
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
    let event: Value = serde_json::from_slice(&event).context("epoch 227 PID 1 exit")?;
    ensure!(
        event["UNIT"] == UNIT && event["INVOCATION_ID"] == invocation,
        "epoch 227 PID 1 exit differs from the accepted replay"
    );
    rows.remove(index);
    Ok(Some(reference))
}

pub(super) fn require_guard_drained(n: &mut Native) -> Result<()> {
    let timer = n.show_fields(GUARD_TIMER, "ActiveState,Job")?;
    let service = n.show_fields(GUARD_SERVICE, "ActiveState,MainPID,ControlGroup,Job")?;
    ensure!(
        timer["ActiveState"] == "inactive"
            && timer["Job"] == ""
            && matches!(service["ActiveState"].as_str(), Some("inactive" | "failed"))
            && service["MainPID"] == "0"
            && service["ControlGroup"] == ""
            && service["Job"] == ""
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(GUARD_SLICE)
                .join(GUARD_SERVICE)
                .exists(),
        "epoch 227 guard must drain before releasing its booking"
    );
    Ok(())
}
