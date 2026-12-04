//! Close the first Foundation epoch 212 hourly replay and its exact guard.
use super::*;
use std::{
    thread,
    time::{Duration, Instant},
};

const STATE: &str = "/var/lib/jetstreamer/horizon212-hourly-91593602-runtime-v1";
const ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91593602-v1";
const UNIT: &str = "horizon-qualify-212-hourly-91593602-v1.service";
const GUARD: &str = "horizon-212-hourly-91593602-protective-v1.service";
const TIMER: &str = "horizon-212-hourly-91593602-protective-v1.timer";
const NODE: &str =
    "/var/lib/jetstreamer/horizon-focused-212-complete-span-store8-ca2e38b-v1/jetstreamer-node";
const WORKER: &str = "/var/lib/jetstreamer/horizon-focused-212-complete-span-store8-ca2e38b-v1/jetstreamer-historical-worker-v1-6-16-store8";
const WORKER_SHA: &str = "3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a";
const PROFILE_SHA: &str = "cfaa978e86faf4e5b2336a559246e38768e556fa553b1d4e9e70e17008609b56";
const PREFLIGHT_SHA: &str = "bcc388845d6ff09bca487c0b4a82144d5cc09ca09edb9063184bb4959beaf356";
const BOOTSTRAP: u64 = 91_583_512;
const FIRST_RECORD: u64 = 91_584_000;
const LAST: u64 = 91_593_602;
const BOOTSTRAP_ACCOUNTS: &str = "548ThATYndZ7kSzuEgkRx9eVd4MD4hbLgU9ydtjZbbKV";
const BOOTSTRAP_BLOCK: &str = "CYucBrvCbrXDUztH94De58FiRCDKXLgBV3kDPNKKXVpM";
const TERMINAL_ACCOUNTS: &str = "F7fkXZognMMDL73R5Ai92eqc7yMZCSRnyxwUbWc3feS1";
const TERMINAL_BLOCK: &str = "6bsMXbDc6Vzs55PFwaGiTW777WhiPtVJ5ATHuND5Y2Dy";
const REVISION: &str = "86c26f843276581509c3434acc2efbf4202c44e0";
const EXIT_SCHEMA: &str = "foundation-epoch212-hourly-pid1-exit-v1";
const TERMINAL_SCHEMA: &str = "foundation-epoch212-hourly-terminal-v1";
// The producer is bounded at 14,400 seconds. Keep a small allowance for
// watcher startup and the producer's terminal state settling.
const CAPTURE_MS: i32 = 14_450_000;

fn load(launch: &Reference) -> Result<(Value, Reference, Value)> {
    let state = Path::new(STATE);
    let row = launch.read()?;
    let invocation = string(&row, "invocation_id")?;
    let profile_ref: Reference = serde_json::from_value(row["profile"].clone())?;
    let admission_ref: Reference = serde_json::from_value(row["admission"].clone())?;
    let plan_ref: Reference = serde_json::from_value(row["guard_plan"].clone())?;
    let guard_ref: Reference = serde_json::from_value(row["active_guard"].clone())?;
    let token_ref: Reference = serde_json::from_value(row["launch_token"].clone())?;
    let release_ref: Reference = serde_json::from_value(row["guard_release_fit"].clone())?;
    ensure!(
        row["schema"] == "jetstreamer-historical-performance-launch-receipt-v1"
            && row["epoch"] == 212
            && row["kind"] == "epoch212-private-first-hourly-checkpoint"
            && row["unit"] == UNIT
            && row["run_root"] == ROOT
            && row["node_path"] == NODE
            && row["worker"] == json!({"path": WORKER, "sha256": WORKER_SHA})
            && row["launched"] == true
            && row["canonical_epoch_publication_authorized"] == false
            && row["remote_mutations"] == false
            && row["r2_mutations"] == false
            && hex(invocation, 32)
            && row["main_pid"]
                .as_u64()
                .is_some_and(|pid| (2..=u64::from(u32::MAX)).contains(&pid))
            && profile_ref == Reference::new(state.join("profile.json"), PROFILE_SHA)
            && admission_ref.path == state.join("admission.json")
            && plan_ref.path == state.join("guard-plan.json")
            && release_ref.path == state.join("guard-release-fit.json")
            && token_ref.path
                == state
                    .join("tokens")
                    .join(invocation)
                    .join("guard-admission.json"),
        "epoch 212 launch scope differs"
    );
    let profile = profile_ref.read()?;
    let admission = admission_ref.read()?;
    let plan = plan_ref.read()?;
    let guard = guard_ref.read_guard_sample(&state.join("guard-receipts"))?;
    let token = token_ref.read()?;
    let release = release_ref.read()?;
    ensure!(
        profile["source"] == row["bootstrap_custody"]
            && profile["worker"] == row["worker"]
            && admission["schema"] == "foundation-epoch212-focused-admission-v1"
            && admission["epoch"] == 212
            && admission["profile"] == row["profile"]
            && admission["bootstrap_custody"] == profile["source"]
            && admission["preflight"]
                == json!(Reference::new(state.join("preflight.json"), PREFLIGHT_SHA))
            && admission["first_slot"] == BOOTSTRAP + 1
            && admission["first_recorded_slot"] == FIRST_RECORD
            && admission["last_slot"] == LAST
            && admission["minimum_free_bytes"] == plan["minimum_free_bytes"]
            && admission["minimum_free_bytes"]
                .as_u64()
                .is_some_and(|bytes| bytes > 0)
            && admission["admitted"] == true
            && admission["publication_authorized"] == false
            && plan["unit"] == UNIT
            && plan["invocation_id"] == invocation
            && plan["worker_root"] == ROOT
            && plan["receipt_directory"] == json!(state.join("guard-receipts"))
            && plan["maximum_root_physical_bytes"] == 72u64 << 30
            && guard["producer_invocation_id"] == invocation
            && guard["producer"]["pid"] == row["main_pid"]
            && guard["producer"]["active"] == "active"
            && guard["guard_sha256"] == profile["guard"]["sha256"]
            && guard["plan_sha256"] == plan_ref.sha256
            && guard["producer_stop_enabled"] == true
            && guard["trip_reason"].is_null()
            && token["unit"] == UNIT
            && token["invocation_id"] == invocation
            && token["guard_plan"] == row["guard_plan"]
            && token["admission"] == row["admission"]
            && hex(string(&token, "guard_timer_invocation")?, 32)
            && release["schema"] == "foundation-epoch212-hourly-guard-release-fit-v1"
            && release["invocation_id"] == invocation
            && release["roster"] == admission["roster"]
            && release["guard_plan"] == row["guard_plan"]
            && release["publication_authorized"] == false,
        "epoch 212 profile, admission, guard or release does not bind the producer"
    );
    Ok((row, token_ref, token))
}

fn authorize_manifest(manifest: &HistoricalSegmentManifest) -> Result<()> {
    ensure!(
        manifest.epoch == 212
            && manifest.output_slot_start == FIRST_RECORD
            && manifest.output_slot_count == LAST - FIRST_RECORD + 1
            && manifest.bootstrap.slot == BOOTSTRAP
            && manifest.bootstrap.accounts_hash == BOOTSTRAP_ACCOUNTS
            && manifest.bootstrap.last_blockhash == BOOTSTRAP_BLOCK
            && manifest.bootstrap.slot_complete
            && manifest.terminal.slot == LAST
            && manifest.terminal.accounts_hash == TERMINAL_ACCOUNTS
            && manifest.terminal.last_blockhash == TERMINAL_BLOCK
            && manifest.terminal.slot_complete
            && manifest.runtime.runtime_profile == "solana-v1.6.16"
            && manifest.runtime.runtime_revision == REVISION
            && manifest.runtime.runtime_admission == SegmentRuntimeAdmission::Candidate
            && manifest.runtime.genesis_hash == GENESIS
            && sha256_hex_string(&manifest.worker_executable_sha256) == WORKER_SHA,
        "epoch 212 manifest does not bind the recorded extent, bootstrap, worker and checkpoint"
    );
    Ok(())
}

fn check_native_events(
    rows: &[Value],
    producer: &exit::Producer<'_>,
    boot: &str,
    captured: &UnitState,
    manifest: &HistoricalSegmentManifest,
    manifest_path: &Path,
) -> Result<()> {
    ensure!(
        rows.len() == 4,
        "expected four epoch 212 checkpoint and archive markers"
    );
    let pid = producer.pid.to_string();
    let group = format!("/system.slice/{UNIT}");
    let mut previous = state_timestamp(captured, "ExecMainStartTimestampMonotonic")?;
    let exit = state_timestamp(captured, "ExecMainExitTimestampMonotonic")?;
    let markers = [
        (
            "jetstreamer_node::historical_replay",
            checkpoint_message(&manifest.bootstrap),
        ),
        (
            "jetstreamer_node::historical_replay",
            checkpoint_message(&manifest.terminal),
        ),
        (
            "jetstreamer_node",
            "snapshot verification complete".to_owned(),
        ),
        (
            "jetstreamer_node",
            format!(
                "published verified historical segment evidence {}",
                manifest_path.display()
            ),
        ),
    ];
    for (row, (module, message)) in rows.iter().zip(markers) {
        let stamp = timestamp(row)?;
        let (prefix, body) = string(row, "MESSAGE")?
            .split_once("] ")
            .context("missing native log prefix")?;
        ensure!(
            row["_SYSTEMD_UNIT"] == UNIT
                && row["_SYSTEMD_INVOCATION_ID"] == producer.invocation
                && row["_SYSTEMD_CGROUP"] == group
                && row["_PID"] == pid
                && row["_UID"] == "1000"
                && row["_EXE"] == json!(producer.node)
                && row["_BOOT_ID"] == boot
                && previous < stamp
                && stamp < exit
                && prefix.starts_with('[')
                && prefix.ends_with(&format!(" INFO  {module}"))
                && body == message,
            "foreign or out-of-order epoch 212 native marker: {message}"
        );
        previous = stamp;
    }
    Ok(())
}

fn output(producer: &exit::Producer<'_>, boot: &str, captured: &UnitState) -> Result<Value> {
    let archive_path = Path::new(ROOT).join("output/epoch-212-through-91593602.jet");
    let manifest_path = archive_path.with_extension("jet.segment.json");
    ensure!(
        !archive_path.with_extension("jet.sha256").try_exists()?,
        "private epoch 212 output has a canonical checksum sidecar"
    );
    let (archive, archive_id) = open_source(&archive_path)?;
    let (manifest_file, manifest_id) = open_source(&manifest_path)?;
    let manifest_bytes = read_small(&manifest_file, manifest_id)?;
    let manifest: HistoricalSegmentManifest = serde_json::from_slice(&manifest_bytes)?;
    authorize_manifest(&manifest)?;
    let events = producer_events(UNIT, producer.invocation, BOOTSTRAP, LAST)?;
    check_native_events(&events, producer, boot, captured, &manifest, &manifest_path)?;
    ensure!(
        native_archive(
            &archive_path,
            &manifest_path,
            &archive,
            archive_id,
            &manifest_file,
            manifest_id
        )? == manifest,
        "native epoch 212 validator opened a different manifest"
    );
    verify_archive_terminal(&archive, &manifest)?;
    unchanged(&archive_path, &archive, archive_id)?;
    unchanged(&manifest_path, &manifest_file, manifest_id)?;
    Ok(json!({
        "archive": {"path": archive_path, "sha256": sha256_hex_string(&manifest.archive_sha256), "identity": archive_id},
        "manifest": {"path": manifest_path, "sha256": digest(&manifest_bytes), "identity": manifest_id},
        "bootstrap_checkpoint": manifest.bootstrap,
        "terminal_checkpoint": manifest.terminal,
        "native_events": events,
        "native_manifest_complete_verified": true,
        "independent_full_poh_verified": false,
    }))
}

fn check_timer(timer: &UnitState, invocation: &str) -> Result<bool> {
    ensure!(
        timer["Id"] == TIMER && timer["Job"].is_empty(),
        "epoch 212 guard timer identity or job differs"
    );
    match timer["ActiveState"].as_str() {
        "active" if timer["Unit"] == GUARD && timer["InvocationID"] == invocation => Ok(true),
        "inactive"
            if matches!(timer["Unit"].as_str(), "" | GUARD)
                && (timer["InvocationID"].is_empty() || timer["InvocationID"] == invocation) =>
        {
            Ok(false)
        }
        _ => bail!("foreign epoch 212 guard timer"),
    }
}

pub(super) fn monitor(launch_sha: &str) -> Result<Value> {
    require_root()?;
    let state = Path::new(STATE);
    let completion = state.join("terminal.json");
    let launch_ref = Reference::new(state.join("cadence-registration.json"), launch_sha);
    let (launch, token_ref, token) = load(&launch_ref)?;
    let invocation = string(&launch, "invocation_id")?;
    let producer = exit::Producer {
        unit: UNIT,
        invocation,
        pid: serde_json::from_value(launch["main_pid"].clone())?,
        node: Path::new(NODE),
    };
    let timer_iid = string(&token, "guard_timer_invocation")?;
    if completion.try_exists()? {
        let (reference, done) = predecessor::sealed_document(&completion)?;
        ensure!(
            done["schema"] == TERMINAL_SCHEMA
                && done["launch"] == json!(launch_ref)
                && done["invocation_id"] == invocation
                && done["guard_drained"] == true
                && done["publication_authorized"] == false,
            "foreign epoch 212 terminal receipt"
        );
        return Ok(json!({"terminal": reference}));
    }

    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?
        .trim()
        .replace('-', "");
    let exit_dir = state.join("exit");
    if !exit_dir.try_exists()? {
        exit::capture_registered(
            &producer,
            &launch_ref,
            &launch,
            EXIT_SCHEMA,
            CAPTURE_MS,
            &exit_dir,
        )?;
    }
    let exit_ref = predecessor::sealed_document(&exit_dir.join("pid1-exit.json"))?.0;
    let captured = exit::read_registered(&exit_ref, &launch_ref, &producer, EXIT_SCHEMA, &boot)?;
    let drained = || -> Result<UnitState> {
        let row = predecessor::guard_drained(UNIT)?;
        ensure!(
            row["Id"] == UNIT
                && ((row["LoadState"] == "not-found" && row["InvocationID"].is_empty())
                    || row == captured),
            "epoch 212 producer was replaced during closure"
        );
        Ok(row)
    };
    let group = format!("/system.slice/{UNIT}");
    let producer_state = drained()?;
    let manager = manager_events(UNIT)?;
    ensure!(
        manager
            .last()
            .is_some_and(|row| row["INVOCATION_ID"] == invocation
                && row["_PID"] == "1"
                && row["_UID"] == "0"
                && row["_BOOT_ID"] == boot),
        "latest epoch 212 PID1 lifecycle differs"
    );
    let checked = (|| -> Result<Value> {
        clean_exit(
            &producer_state,
            Some(&captured),
            UNIT,
            invocation,
            producer.pid,
            producer_drained(&group)?,
        )?;
        window230::check_manager(
            UNIT,
            invocation,
            &manager,
            &boot,
            state_timestamp(&captured, "ExecMainExitTimestampMonotonic")?,
        )?;
        output(&producer, &boot, &captured)
    })();
    let check_owner = || -> Result<()> {
        drained()?;
        ensure!(
            manager_events(UNIT)? == manager
                && launch_ref.read()? == launch
                && token_ref.read()? == token,
            "epoch 212 producer or launch evidence changed during closure"
        );
        Ok(())
    };

    let intent = state.join("terminal-drain-intent.json");
    let intent_body =
        json!({"launch": launch_ref, "pid1_exit": exit_ref, "timer_invocation_id": timer_iid});
    {
        let _lock = predecessor::lock_cadence()?;
        check_owner()?;
        let active = check_timer(&predecessor::timer_state(TIMER)?, timer_iid)?;
        if intent.try_exists()? {
            ensure!(
                predecessor::sealed_document(&intent)?.1 == intent_body,
                "epoch 212 guard drain intent differs"
            );
        } else {
            ensure!(
                active,
                "epoch 212 guard timer stopped outside its terminal drain"
            );
            predecessor::seal_in_state(&intent, &intent_body)?;
        }
        if active {
            command("/usr/bin/systemctl", &["--system", "stop", TIMER])?;
        }
    }
    // A guard firing can outlive the timer stop. Never hold the cadence lock
    // while waiting for that protective actor to finish.
    let deadline = Instant::now() + Duration::from_secs(95);
    loop {
        match predecessor::guard_drained(GUARD) {
            Ok(_) => break,
            Err(error) if Instant::now() >= deadline => {
                return Err(error.context("epoch 212 guard drain timed out"));
            }
            Err(_) => thread::sleep(Duration::from_millis(250)),
        }
    }
    let _lock = predecessor::lock_cadence()?;
    check_owner()?;
    let timer = predecessor::timer_state(TIMER)?;
    ensure!(
        !check_timer(&timer, timer_iid)?,
        "epoch 212 guard timer rearmed during drain"
    );
    let guard = predecessor::guard_drained(GUARD)?;
    let checked = checked.and_then(|output| {
        for field in ["archive", "manifest"] {
            let evidence = &output[field];
            let path = Path::new(string(evidence, "path")?);
            let identity: FileIdentity = serde_json::from_value(evidence["identity"].clone())?;
            ensure!(
                open_source(path)?.1 == identity,
                "epoch 212 {field} changed before terminal commit"
            );
        }
        Ok(output)
    });
    let (status, private_output, failure, next) = match checked {
        Ok(output) => (
            "checkpoint-verified",
            Some(output),
            None,
            "Independently verify the private epoch 212 archive's full PoH.",
        ),
        Err(error) => (
            "failed-needs-repair",
            None,
            Some(format!("{error:#}")),
            "Inspect the retained epoch 212 exit and private output before readmission.",
        ),
    };
    let terminal = predecessor::seal_in_state(
        &completion,
        &json!({
            "schema": TERMINAL_SCHEMA, "epoch": 212, "unit": UNIT, "invocation_id": invocation,
            "state": status, "launch": launch_ref, "pid1_exit": exit_ref, "producer": captured,
        "producer_pid": producer.pid, "producer_drained": true, "boot_id": boot,
            "bootstrap_slot": BOOTSTRAP, "first_slot": BOOTSTRAP + 1,
            "first_recorded_slot": FIRST_RECORD, "last_slot": LAST,
            "recorded_positions": LAST - FIRST_RECORD + 1, "warmup_positions": FIRST_RECORD - BOOTSTRAP - 1,
            "manager_events": manager, "guard_drained": true, "guard": guard, "timer": timer,
            "private_output": private_output, "failure": failure, "next_action": next,
            "publication_authorized": false,
        }),
    )?;
    Ok(json!({"terminal": terminal}))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_epoch212_manifest_excludes_warmup_and_binds_terminal() {
        let checkpoint = |slot, accounts_hash, last_blockhash| {
            json!({
                "slot": slot,
                "bank_hash": BOOTSTRAP_BLOCK,
                "accounts_hash": accounts_hash,
                "last_blockhash": last_blockhash,
                "capitalization": 5,
                "transaction_count": 2,
                "tick_height": 4,
                "slot_complete": true,
                "write_count": 1,
                "next_write_version": 2
            })
        };
        let mut manifest: HistoricalSegmentManifest = serde_json::from_value(json!({
            "schema_version": 1,
            "epoch": 212,
            "output_slot_start": FIRST_RECORD,
            "output_slot_count": 9603,
            "runtime": {
                "generation_profile": "mainnet-historical",
                "runtime_profile": "solana-v1.6.16",
                "runtime_admission": "candidate",
                "runtime_revision": REVISION,
                "runtime_toolchain": "rustc 1.51.0",
                "runtime_target": "x86_64-unknown-linux-gnu",
                "genesis_hash": GENESIS,
            },
            "worker_executable_sha256": WORKER_SHA,
            "archive_sha256": WORKER_SHA,
            "bootstrap": checkpoint(BOOTSTRAP, BOOTSTRAP_ACCOUNTS, BOOTSTRAP_BLOCK),
            "terminal": checkpoint(LAST, TERMINAL_ACCOUNTS, TERMINAL_BLOCK),
            "emitted_raw_write_versions": {"start": 1, "end": 2}
        }))
        .unwrap();
        assert!(authorize_manifest(&manifest).is_ok());
        manifest.output_slot_start = BOOTSTRAP + 1;
        manifest.output_slot_count = LAST - BOOTSTRAP;
        assert!(authorize_manifest(&manifest).is_err());
        manifest.output_slot_start = FIRST_RECORD;
        manifest.output_slot_count = 9603;
        manifest.terminal.last_blockhash = BOOTSTRAP_BLOCK.into();
        assert!(authorize_manifest(&manifest).is_err());
    }

    #[test]
    fn foreign_or_unexpected_epoch212_timer_never_authorizes_stop() {
        let invocation = "1234567890abcdef1234567890abcdef";
        let mut timer = UnitState::from([
            ("Id".into(), TIMER.into()),
            ("Job".into(), "".into()),
            ("ActiveState".into(), "active".into()),
            ("Unit".into(), GUARD.into()),
            ("InvocationID".into(), invocation.into()),
        ]);
        assert!(check_timer(&timer, invocation).unwrap());
        assert!(check_timer(&timer, "00000000000000000000000000000000").is_err());
        timer.insert("ActiveState".into(), "inactive".into());
        assert!(!check_timer(&timer, invocation).unwrap());
        assert!(check_timer(&timer, "00000000000000000000000000000000").is_err());
    }
}
