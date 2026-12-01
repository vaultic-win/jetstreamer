//! Invocation-bound accounting for the private epoch 227 hourly checkpoint replay.
use super::*;

pub const UNIT: &str = "horizon-qualify-227-v1625-checkpoint-98095759-v1.service";
pub const RUN_ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98095759-v1";
pub const STATE: &str = "/var/lib/jetstreamer/horizon227-checkpoint-98095759-production-v1";
pub const LAUNCH_SCHEMA: &str = "foundation-epoch227-checkpoint-98095759-launch-v1";
pub const FIRST: u64 = 98_063_465;
pub const LAST: u64 = 98_095_759;
pub(super) const SCHEMA: &str = "foundation-epoch227-checkpoint-98095759-roster-v1";
pub(super) const QUOTE_FLAG: &str = "--checkpoint227-98095759-quote";
pub(super) const QUOTE: &str = "epoch227_checkpoint_quote";
pub(super) const GUARD: &str = "horizon-227-checkpoint-98095759-protective-v1";
pub(super) const GUARD_SERVICE: &str = "horizon-227-checkpoint-98095759-protective-v1.service";
pub(super) const GUARD_BINARY: &str =
    "/var/lib/jetstreamer/horizon227-checkpoint-98095759-runtime-assets-v1/guard";
const GUARD_TIMER: &str = "horizon-227-checkpoint-98095759-protective-v1.timer";
const CONTROLLER: &str = "qa-227-checkpoint-98095759-controller-v1.service";
const CONTROLLER_CPU: u64 = 8;
pub(super) const CONTROLLER_EXCLUSIVE: &str = "8,72";
const GUARD_CPU: u64 = 10;
const PRODUCER_CPUS: &str = "24-31";
pub(super) const CPUS: &str = "8,10,24-31";
pub(super) const EXCLUSIVE: &str = "8,10,24-31,72,74,88-95";
const PRODUCER_MEMORY: u64 = 160 << 30;
const GUARD_MEMORY: u64 = 1 << 30;
pub(super) const CONTROLLER_MEMORY: u64 = 512 << 20;
pub(super) const MEMORY: u64 = PRODUCER_MEMORY + GUARD_MEMORY + CONTROLLER_MEMORY;
const TMPFS: u64 = 112 << 30;
const HOME_BYTES: u64 = (12 << 30) + (80 << 20);
const EVIDENCE_BYTES: u64 = 16 << 20;
pub(super) const DISK: u64 = HOME_BYTES + EVIDENCE_BYTES;
const MINIMUM_FREE: u64 = 3_770_104_987_645;
const BOOTSTRAP: u64 = FIRST - 1;
const FIRST_ARCHIVE: u64 = 98_064_000;
const ACCOUNTS_HASH: &str = "4R7SEkHXa1ZZxmureWFc6cTYUwY8fD7m1cMvWfU7zwyg";
const BLOCKHASH: &str = "AdAcNtC3uKsXqCi4DR9wwtmJoFEewsV5nXGVoBGPpdKZ";
const ASSETS: &str = "/var/lib/jetstreamer/horizon227-checkpoint-98095759-runtime-assets-v1";
const SOURCE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-checkpoint-98095759-source-v1/source.json",
    "e3c128bd52e1ed92ffc86800678c0500bafa8f6121848ea703a5c7a2c054554f",
);
const WORKER: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-checkpoint-98095759-worker-v1/jetstreamer-historical-worker-v1-6-25",
    "2c223cdf36e61e4f843fba52ace4cd04cd198c1812d4996ba83a8698d2d6e6fe",
);
const CHECKPOINT_NAMES: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-checkpoint-98095759-runtime-inputs-v1/epoch-hashes.txt",
    "f3ee6d288790098f0e79d9d9aa8d5c17fe659aa2d24410d720c5dbe1fd7c3da5",
);

fn read_profile(reference: &Bound) -> Result<Value> {
    ensure!(
        reference.path == Path::new(STATE).join("profile.json"),
        "epoch 227 checkpoint profile path changed"
    );
    let profile = reference.sealed()?;
    let node = binding(&profile["node"])?;
    let worker = binding(&profile["worker"])?;
    let guard = binding(&profile["guard"])?;
    let parent = binding(&profile["parent_acceptance"])?;
    let capability = binding(&profile["capability"])?;
    let guard_acceptance = binding(&profile["guard_acceptance"])?;
    let fixture = binding(&profile["startup_fixture"])?;
    let source = binding(&profile["source"])?;
    let checkpoint_names = binding(&profile["checkpoint_names"])?;
    let assets = Path::new(ASSETS);
    ensure!(
        profile["schema"] == "foundation-epoch227-checkpoint-98095759-profile-v1"
            && profile["unit"] == UNIT
            && profile["run_root"] == RUN_ROOT
            && profile["bootstrap_slot"] == BOOTSTRAP
            && profile["first_replay_slot"] == FIRST
            && profile["first_archive_slot"] == FIRST_ARCHIVE
            && profile["terminal_slot"] == LAST
            && profile["publication_authorized"] == false
            && node.path == assets.join("jetstreamer-node")
            && guard.path == Path::new(GUARD_BINARY)
            && parent.path == assets.join("parent-acceptance.json")
            && capability.path == assets.join("capability.json")
            && guard_acceptance.path == assets.join("guard-acceptance.json")
            && worker == Bound::new(WORKER.0, WORKER.1)
            && source == Bound::new(SOURCE.0, SOURCE.1)
            && checkpoint_names == Bound::new(CHECKPOINT_NAMES.0, CHECKPOINT_NAMES.1),
        "epoch 227 checkpoint profile differs from the exact private replay scope"
    );

    let inputs = source.sealed()?;
    let accepted_parent = parent.sealed()?;
    let capability = capability.sealed()?;
    let accepted_guard = guard_acceptance.sealed()?;
    let startup = fixture.sealed()?;
    let mut argv = vec![json!(node.path)];
    argv.extend(
        capability["argv"]
            .as_array()
            .context("epoch 227 capability argv")?
            .iter()
            .cloned(),
    );
    ensure!(
        inputs["range"]["checkpoint_end_slot_inclusive"] == LAST
            && inputs["ending_checkpoint"]["accounts_hash"] == ACCOUNTS_HASH
            && inputs["ending_checkpoint"]["last_blockhash"] == BLOCKHASH
            && inputs["native_replay_admitted"] == false
            && inputs["publication_authorized"] == false
            && accepted_parent["schema"] == "foundation-epoch227-98095759-native-parent-build-v1"
            && accepted_parent["node"]["sha256"] == node.sha256
            && accepted_parent["capability"]["sha256"] == profile["capability"]["sha256"]
            && accepted_parent["publication_authorized"] == false
            && accepted_parent["replay_started"] == false
            && capability["schema"] == "jetstreamer-private-epoch227-98095759-capability-v1"
            && capability["epoch"] == 227
            && capability["runtime"] == "solana-v1.6.25"
            && capability["bootstrap_slot"] == BOOTSTRAP
            && capability["first_archive_slot"] == FIRST_ARCHIVE
            && capability["terminal_slot"] == LAST
            && capability["terminal_accounts_hash"] == ACCOUNTS_HASH
            && capability["terminal_blockhash"] == BLOCKHASH
            && capability["worker_path"] == json!(worker.path)
            && capability["worker_sha256"] == worker.sha256
            && capability["worker_started"] == false
            && capability["publication_authorized"] == false
            && profile["argv"] == json!(argv)
            && accepted_guard["schema"]
                == "foundation-epoch227-checkpoint-98095759-guard-acceptance-v1"
            && accepted_guard["guard"] == profile["guard"]
            && accepted_guard["guard_unit"] == UNIT
            && accepted_guard["compiler_drained"] == true
            && accepted_guard["startup_fixture"] == profile["startup_fixture"]
            && accepted_guard["publication_authorized"] == false
            && startup["schema"] == "foundation-epoch227-checkpoint-98095759-startup-fixture-v1"
            && startup["guard"] == profile["guard"]
            && startup["fixture_drained"] == true
            && startup["initial_output_empty"] == true
            && startup["original_run_root_reusable"] == true
            && startup["actual_historical_worker_started"] == false,
        "epoch 227 checkpoint parent, guard or stopped startup fixture does not match"
    );
    node.artifact()?;
    worker.artifact()?;
    guard.artifact()?;
    trusted_parents(&checkpoint_names.path)?;
    checkpoint_names.bytes(true)?;
    Ok(profile)
}

pub(super) fn inputs(profile: &Bound) -> Result<Value> {
    let scope = read_profile(profile)?;
    Ok(json!({
        "profile": profile, "node":scope["node"], "worker":scope["worker"], "guard":scope["guard"],
        "source":scope["source"], "capability":scope["capability"],
        "startup_fixture":scope["startup_fixture"],
    }))
}

pub(super) fn quote(prepared: &Value, floor: u64) -> Result<Value> {
    ensure!(
        floor >= MINIMUM_FREE && inputs(&binding(&prepared["profile"])?)? == *prepared,
        "epoch 227 checkpoint source or protected floor changed during pricing"
    );
    Ok(quote_evidence(prepared, floor)?)
}

fn quote_evidence(prepared: &Value, floor: u64) -> Result<Value> {
    Ok(json!({
        "inputs":prepared, "unit":UNIT, "run_root":RUN_ROOT, "bootstrap_slot":BOOTSTRAP,
        "first_replay_slot":FIRST, "first_archive_slot":FIRST_ARCHIVE, "terminal_slot":LAST,
        "terminal_accounts_hash":ACCOUNTS_HASH, "terminal_blockhash":BLOCKHASH,
        "producer_cpus":units::parse_cpu_list(PRODUCER_CPUS)?, "guard_cpu":GUARD_CPU,
        "controller_cpu":CONTROLLER_CPU, "exclusive_online_cpus":units::parse_cpu_list(EXCLUSIVE)?,
        "producer_memory_bytes":PRODUCER_MEMORY, "guard_memory_bytes":GUARD_MEMORY,
        "controller_memory_bytes":CONTROLLER_MEMORY, "tmpfs_bytes_inside_producer_cgroup":TMPFS,
        "maximum_swap_bytes":0, "home_tree_bytes":HOME_BYTES, "external_evidence_bytes":EVIDENCE_BYTES,
        "minimum_free_bytes":floor, "natural_completion":true, "publication_authorized":false,
        "entry_replay_authorized":false,
    }))
}

fn state_binding(name: &str) -> Result<Bound> {
    let path = Path::new(STATE).join(name);
    trusted_parents(&path)?;
    Ok(Bound::new(&path, hash(&path)?))
}

fn guard_sample(sample: &Value, plan: &Bound, launch: &Value, guard: &Value) -> bool {
    sample["schema"] == "jetstreamer-horizon-standalone-guard-sample-v1"
        && sample["plan"] == json!(plan.path)
        && sample["plan_sha256"] == plan.sha256
        && sample["guard_sha256"] == guard["sha256"]
        && sample["producer_invocation_id"] == launch["invocation_id"]
        && sample["producer"]["pid"] == launch["main_pid"]
        && sample["producer"]["cgroup"] == format!("/system.slice/{UNIT}")
        && sample["producer_stop_enabled"] == true
        && sample["trip_reason"].is_null()
        && sample["remote_mutations"] == false
        && sample["r2_mutations"] == false
}

fn registration(reference: &Bound) -> Result<Value> {
    let state = Path::new(STATE);
    ensure!(
        reference.path == state.join("launch.json"),
        "epoch 227 checkpoint launch path changed"
    );
    let launch = reference.sealed()?;
    let invocation = text(&launch, "invocation_id")?;
    let pid = num(&launch, "main_pid")?;
    let ticks = num(&launch, "process_start_ticks")?;
    let profile_ref = binding(&launch["profile"])?;
    let roster = binding(&launch["roster"])?.sealed()?;
    let quote = &roster[QUOTE];
    let floor = num(quote, "minimum_free_bytes")?;
    let prepared = inputs(&profile_ref)?;
    let profile = profile_ref.sealed()?;
    let plan_ref = binding(&launch["guard_plan"])?;
    let plan = plan_ref.sealed()?;
    let release_ref = binding(&launch["startup_release"])?;
    let release = release_ref.sealed()?;
    let startup_ref = binding(&release["published_sample"])?;
    let startup_sample = startup_ref.sealed()?;
    let first_sample = binding(&launch["active_guard"])?;
    let sample = first_sample.sealed()?;
    let workers = sample["workers"]
        .as_array()
        .context("epoch 227 protected worker list")?;
    let guard_scope = &plan["epoch227_split_storage"]["scope"];
    let issued = &release["producer"];
    let protected_start = &startup_sample["epoch227_startup"];
    let append = &launch["append_log"];

    ensure!(
        launch["schema"] == LAUNCH_SCHEMA
            && launch["epoch"] == 227
            && launch["unit"] == UNIT
            && launch["run_root"] == RUN_ROOT
            && launch["publication_authorized"] == false
            && launch["executable"] == profile["node"]
            && launch["argv"] == profile["argv"]
            && hex(invocation, 32)
            && pid > 0
            && ticks > 0
            && roster["schema"] == SCHEMA
            && roster["admission_issued"] == false
            && roster["candidate_held"] == false
            && roster["capacity"]["fits"] == true
            && roster["capacity"]["candidate_disk_bytes"] == DISK
            && roster["capacity"]["candidate_total_memory_bytes"] == MEMORY
            && roster["capacity"]["guard_floor_bytes"] == floor
            && floor >= MINIMUM_FREE
            && quote == &quote_evidence(&prepared, floor)?
            && plan_ref.path == state.join("guard-plan.json")
            && plan["unit"] == UNIT
            && plan["invocation_id"] == invocation
            && plan["worker_root"] == RUN_ROOT
            && plan["minimum_free_bytes"] == floor
            && plan["maximum_root_physical_bytes"] == HOME_BYTES
            && plan["receipt_directory"] == json!(state.join("guard-receipts"))
            && plan["bounded_canary"].is_null()
            && plan["bounded_measurement"].is_null()
            && guard_scope["unit"] == UNIT
            && guard_scope["invocation_id"] == invocation
            && guard_scope["main_pid"] == pid
            && num(guard_scope, "mount_namespace_inode")? > 0
            && release_ref.path == state.join("startup-release.json")
            && release["guard_plan"] == launch["guard_plan"]
            && release["source_sample"]["sha256"] == startup_ref.sha256
            && startup_ref.path
                == state
                    .join("startup")
                    .join(invocation)
                    .join("guard-sample.json")
            && issued["unit"] == UNIT
            && issued["producer_invocation_id"] == invocation
            && issued["main_pid"] == pid
            && issued["main_pid_start_ticks"] == ticks
            && issued["mount_namespace_inode"] == guard_scope["mount_namespace_inode"]
            && protected_start["producer_invocation_id"] == invocation
            && protected_start["main_pid"] == pid
            && protected_start["main_pid_start_ticks"] == ticks
            && protected_start["mount_namespace_inode"] == issued["mount_namespace_inode"]
            && guard_sample(&startup_sample, &plan_ref, &launch, &profile["guard"])
            && (first_sample.path == state.join("active-guard.json")
                || first_sample.path.parent()
                    == Some(Path::new(text(&plan, "receipt_directory")?)))
            && guard_sample(&sample, &plan_ref, &launch, &profile["guard"])
            && matches!(workers.as_slice(), [worker]
                if worker[0].as_u64().is_some_and(|pid| pid > 0)
                    && worker[1].as_u64().is_some_and(|vmas| vmas > 0))
            && append["path"] == json!(state.join("replay.log"))
            && num(append, "device")? > 0
            && num(append, "inode")? > 0,
        "epoch 227 checkpoint launch, complete fit or invocation-bound startup proof changed"
    );
    Ok(launch)
}

/// Revalidate the sealed registration for the private checkpoint's fleet claim.
pub fn launch_evidence(path: &Path, sha: &str) -> Result<Value> {
    registration(&Bound::new(path, sha))
}

/// Match systemd and the real post-startup node before accounting for this producer.
pub fn check_live_process(launch: &Value, owner: &Value) -> Result<()> {
    let pid = num(launch, "main_pid")?;
    let ticks = num(launch, "process_start_ticks")?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let exe = fs::metadata(proc.join("exe"))?;
    let pinned = fs::metadata(text(&launch["executable"], "path")?)?;
    let argv = launch["argv"]
        .as_array()
        .context("epoch 227 checkpoint argv")?
        .iter()
        .map(|arg| arg.as_str().context("epoch 227 checkpoint argument"))
        .collect::<Result<Vec<_>>>()?
        .join("\0")
        + "\0";
    let append = &launch["append_log"];
    let stdout = proc.join("fd/1");
    let log = fs::metadata(&stdout)?;
    ensure!(
        owner["Id"] == UNIT
            && owner["MainPID"] == pid.to_string()
            && owner["InvocationID"] == launch["invocation_id"]
            && owner["ControlGroup"] == format!("/system.slice/{UNIT}")
            && process_ticks(pid)? == ticks
            && (exe.dev(), exe.ino()) == (pinned.dev(), pinned.ino())
            && fs::read(proc.join("cmdline"))? == argv.as_bytes()
            && fs::read_link(stdout)? == Path::new(text(append, "path")?)
            && log.is_file()
            && log.uid() == 0
            && log.nlink() == 1
            && log.mode() & 0o077 == 0
            && log.dev() == num(append, "device")?
            && log.ino() == num(append, "inode")?
            && process_ticks(pid)? == ticks,
        "epoch 227 checkpoint live node, append log or producer limits changed"
    );
    Ok(())
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    let reference = state_binding("launch.json")?;
    let launch = registration(&reference)?;
    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    check_live_process(&launch, &owner)?;
    ensure!(
        units::parse_cpu_list(text(&owner, "AllowedCPUs")?)?
            == units::parse_cpu_list(PRODUCER_CPUS)?,
        "epoch 227 checkpoint producer CPU placement changed"
    );
    let memory = live::finite_owner(
        &owner,
        UNIT,
        text(&launch, "invocation_id")?,
        PRODUCER_MEMORY,
    )?;
    let plan = binding(&launch["guard_plan"])?.sealed()?;
    let pid = num(&launch, "main_pid")?;
    ensure!(
        fs::metadata(format!("/proc/{pid}/ns/mnt"))?.ino()
            == num(
                &plan["epoch227_split_storage"]["scope"],
                "mount_namespace_inode"
            )?
            && process_ticks(pid)? == num(&launch, "process_start_ticks")?,
        "epoch 227 checkpoint guard no longer protects the exact live mount namespace"
    );
    Ok(LiveReplay {
        reference,
        unit: UNIT,
        owner,
        memory,
        ticks: num(&launch, "process_start_ticks")?,
        guard_booking: json!({
            "sample":launch["active_guard"], "floor_bytes":plan["minimum_free_bytes"], "cap_bytes":HOME_BYTES,
        }),
        receipt_disk: EVIDENCE_BYTES,
    })
}

pub(super) fn active_controller(n: &mut Native) -> Result<Option<Value>> {
    let controller = n.show_fields(CONTROLLER, OWNER_FIELDS)?;
    if drained(&controller, CONTROLLER) {
        return Ok(None);
    }
    ensure!(
        controller["AllowedCPUs"] == CONTROLLER_CPU.to_string(),
        "epoch 227 checkpoint supervisor CPU changed"
    );
    live::finite_owner(
        &controller,
        CONTROLLER,
        text(&controller, "InvocationID")?,
        CONTROLLER_MEMORY,
    )?;
    Ok(Some(controller))
}

fn drained(unit: &Value, name: &str) -> bool {
    unit["Id"] == name
        && matches!(unit["ActiveState"].as_str(), Some("inactive" | "failed"))
        && unit["MainPID"] == "0"
        && unit["ControlGroup"] == ""
        && unit["Job"] == ""
        && !Path::new("/sys/fs/cgroup/system.slice").join(name).exists()
}

pub(super) fn require_guard_drained(n: &mut Native) -> Result<()> {
    let timer = n.show_fields(GUARD_TIMER, "ActiveState,Job")?;
    let service = n.show_fields(GUARD_SERVICE, "Id,ActiveState,MainPID,ControlGroup,Job")?;
    ensure!(
        timer["ActiveState"] == "inactive"
            && timer["Job"] == ""
            && drained(&service, GUARD_SERVICE),
        "epoch 227 checkpoint guard has not drained"
    );
    Ok(())
}

fn check_terminal(terminal: &Value, launch: &Value, launch_ref: &Bound) -> Result<u64> {
    let exit_status = num(terminal, "exit_status")?;
    let verified = terminal["terminal_checkpoint_verified"]
        .as_bool()
        .context("epoch 227 terminal checkpoint must say whether it was verified")?;
    let stopped = !terminal["protective_stop"].is_null();
    if stopped {
        ensure!(
            binding(&terminal["protective_stop"])?.path
                == Path::new(STATE).join("guard-receipts/stop-completion.json"),
            "epoch 227 terminal protective-stop evidence path changed"
        );
    }
    if verified {
        let output = binding(&terminal["private_output"])?;
        ensure!(
            output.path == Path::new(RUN_ROOT).join(format!("output/epoch-227-through-{LAST}.jet"))
                && hex(&output.sha256, 64),
            "epoch 227 terminal private archive identity changed"
        );
    }
    ensure!(
        terminal["schema"] == "foundation-epoch227-checkpoint-98095759-terminal-v1"
            && terminal["epoch"] == 227
            && terminal["unit"] == UNIT
            && terminal["invocation_id"] == launch["invocation_id"]
            && terminal["launch"] == json!(launch_ref)
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && terminal["publication_authorized"] == false
            && (!verified
                || (exit_status == 0
                    && !stopped
                    && terminal["terminal_accounts_hash"] == ACCOUNTS_HASH
                    && terminal["terminal_blockhash"] == BLOCKHASH
                    && terminal["private_output"].is_object())),
        "epoch 227 checkpoint terminal differs from its launch or canonical checkpoint"
    );
    Ok(exit_status)
}

pub(super) fn release_observation(n: &mut Native, rows: &mut Vec<Value>) -> Result<Option<Bound>> {
    let Some(index) = rows.iter().position(|row| row["producer"]["Id"] == UNIT) else {
        return Ok(None);
    };
    let observed = &rows[index];
    let reference = state_binding("terminal.json")?;
    let terminal = reference.sealed()?;
    let launch_ref = binding(&terminal["launch"])?;
    let launch = registration(&launch_ref)?;
    let exit_status = check_terminal(&terminal, &launch, &launch_ref)?;
    let invocation = text(&launch, "invocation_id")?;
    let producer = n.show_fields(UNIT, "Id,ActiveState,MainPID,InvocationID,ControlGroup,Job")?;
    let controller = n.show_fields(CONTROLLER, "Id,ActiveState,MainPID,ControlGroup,Job")?;
    require_guard_drained(n)?;
    ensure!(
        observed["epoch"] == 227
            && observed["phase"] == "diagnostic-qualification"
            && observed["ordinary_replay_claim"] == false
            && observed["producer"]["InvocationID"] == invocation
            && observed["producer"]["MainPID"] == num(&launch, "main_pid")?.to_string()
            && observed["producer"]["ControlGroup"] == format!("/system.slice/{UNIT}")
            && observed["launch_receipt"] == json!(launch_ref.path)
            && observed["launch_receipt_sha256"] == launch_ref.sha256
            && drained(&producer, UNIT)
            && drained(&controller, CONTROLLER)
            && (producer["InvocationID"] == "" || producer["InvocationID"] == invocation),
        "epoch 227 checkpoint terminal does not bind the last fleet owner and complete drain"
    );
    let event_id = if exit_status == 0 {
        "7ad2d189f7e94e70a38c781354912448"
    } else {
        "98e322203f7a4ed290d09fe03c09fe15"
    };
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
            &format!("MESSAGE_ID={event_id}"),
        ],
    )?;
    let event: Value = serde_json::from_slice(&event).context("epoch 227 checkpoint PID 1 exit")?;
    let pid1 = binding(&terminal["pid1"])?;
    ensure!(
        pid1.path == Path::new(STATE).join("pid1.jsonl"),
        "epoch 227 checkpoint PID 1 evidence path changed"
    );
    trusted_parents(&pid1.path)?;
    ensure!(
        event["UNIT"] == UNIT
            && event["INVOCATION_ID"] == invocation
            && (exit_status == 0 || event["EXIT_STATUS"] == exit_status.to_string())
            && pid1.bytes(true)?.split(|byte| *byte == b'\n').any(|line| {
                serde_json::from_slice::<Value>(line).is_ok_and(|row| row == event)
            }),
        "epoch 227 checkpoint PID 1 exit differs from preserved evidence"
    );
    rows.remove(index);
    Ok(Some(reference))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn natural_checkpoint_requires_verified_hashes_and_private_output() {
        let launch_ref = Bound::new(Path::new(STATE).join("launch.json"), "a".repeat(64));
        let launch = json!({"invocation_id":"a".repeat(32)});
        let terminal = json!({
            "schema":"foundation-epoch227-checkpoint-98095759-terminal-v1",
            "epoch":227, "unit":UNIT, "invocation_id":launch["invocation_id"], "launch":launch_ref,
            "producer_drained":true, "guard_drained":true, "publication_authorized":false,
            "exit_status":0, "terminal_checkpoint_verified":true, "protective_stop":null,
            "terminal_accounts_hash":ACCOUNTS_HASH, "terminal_blockhash":BLOCKHASH,
            "private_output":Bound::new(Path::new(RUN_ROOT).join(format!("output/epoch-227-through-{LAST}.jet")), "b".repeat(64)),
        });
        assert_eq!(check_terminal(&terminal, &launch, &launch_ref).unwrap(), 0);
        for (key, value) in [
            ("guard_drained", json!(false)),
            ("invocation_id", json!("b".repeat(32))),
            ("exit_status", json!(1)),
            ("terminal_blockhash", json!("other")),
            ("terminal_accounts_hash", json!("other")),
            ("private_output", Value::Null),
            (
                "protective_stop",
                json!(Bound::new(
                    Path::new(STATE).join("guard-receipts/stop-completion.json"),
                    "c".repeat(64)
                )),
            ),
        ] {
            let mut changed = terminal.clone();
            changed[key] = value;
            assert!(
                check_terminal(&changed, &launch, &launch_ref).is_err(),
                "accepted {key}"
            );
        }
        let mut failure = terminal;
        failure["exit_status"] = json!(1);
        failure["terminal_checkpoint_verified"] = json!(false);
        failure["private_output"] = Value::Null;
        assert_eq!(check_terminal(&failure, &launch, &launch_ref).unwrap(), 1);
    }
}
