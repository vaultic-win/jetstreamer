use super::*;

pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon271-v1814-runtime-v2";
pub(super) const UNIT: &str = "horizon-perf-epoch271-v1814@v2.service";
pub(super) const NODE: &str =
    "/var/lib/jetstreamer/horizon271-v1814-streaming-node-v1/jetstreamer-node";
const EXIT: &str = "/var/lib/jetstreamer/horizon271-streaming-pid1-exit-v1/evidence/pid1-exit.json";
const ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-v2";
const GUARD: &str = "horizon-271-v1814-protective-v2.service";
const TIMER: &str = "horizon-271-v1814-protective-v2.timer";
const BOOTSTRAP: u64 = 117_070_995;
const FIRST: u64 = 117_072_000;
const LAST: u64 = 117_081_376;
const BOOTSTRAP_HASH: &str = "EifesC7yYAkAU5AmJHXCh2oz7jjVo3SEzntLSsCYep8k";
const TERMINAL_HASH: &str = "3nLkvBtttXLPHijHcqJsxCXjB8Vs59GjAwvpMv4cE1jA";
const WORKER: &str = "0aab133520e23bf55e81a2a7e1f8189569009a41e6323d79887ee5ec2c4725f3";

fn check_manifest(manifest: &HistoricalSegmentManifest) -> Result<()> {
    ensure!(
        manifest.epoch == 271
            && manifest.output_slot_start == FIRST
            && manifest.output_slot_count == LAST - FIRST + 1
            && manifest.bootstrap.slot == BOOTSTRAP
            && manifest.bootstrap.slot_complete
            && manifest.bootstrap.accounts_hash == BOOTSTRAP_HASH
            && manifest.terminal.slot == LAST
            && manifest.terminal.slot_complete
            && manifest.terminal.accounts_hash == TERMINAL_HASH
            && manifest.runtime.runtime_profile == "solana-v1.8.14"
            && manifest.runtime.runtime_revision == "9c01d90c709cc2208dbbfedb12705bbaee320c91"
            && manifest.runtime.genesis_hash == GENESIS
            && sha256_hex_string(&manifest.worker_executable_sha256) == WORKER,
        "epoch 271 hourly segment manifest differs from the admitted replay and checkpoint"
    );
    Ok(())
}

pub(super) fn finish(launch_sha: &str) -> Result<Value> {
    require_root()?;
    let state = Path::new(STATE);
    let completion = state.join("terminal.json");
    let (launch_ref, launch, pid) = exit::streaming_271_launch(launch_sha)?;
    let invocation = string(&launch, "invocation_id")?;
    ensure!(launch["run_root"] == ROOT, "foreign epoch 271 replay root");
    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?
        .trim()
        .replace('-', "");
    let exit_ref = predecessor::sealed_document(Path::new(EXIT))?.0;
    let captured = exit::read_271_streaming(&exit_ref, &launch_ref, invocation, pid, &boot)?;
    let group = format!("/system.slice/{UNIT}");
    let verify_exit = || -> Result<UnitState> {
        let current = unit_state(UNIT)?;
        let retained = clean_exit(
            &current,
            Some(&captured),
            UNIT,
            invocation,
            pid,
            producer_drained(&group)?,
        )?;
        Ok(retained.clone())
    };
    let producer = verify_exit()?;
    let manager = manager_events(UNIT)?;
    window230::check_manager(
        UNIT,
        invocation,
        &manager,
        &boot,
        state_timestamp(&producer, "ExecMainExitTimestampMonotonic")?,
    )?;

    let archive_path = Path::new(ROOT).join("output/epoch-271-v1-8-14-diagnostic.jet");
    let manifest_path = archive_path.with_extension("jet.segment.json");
    let (archive, archive_id) = open_source(&archive_path)?;
    let (manifest_file, manifest_id) = open_source(&manifest_path)?;
    let manifest = native_archive(
        &archive_path,
        &manifest_path,
        &archive,
        archive_id,
        &manifest_file,
        manifest_id,
    )?;
    check_manifest(&manifest)?;
    verify_archive_terminal(&archive, &manifest)?;
    let manifest_sha = digest(&read_small(&manifest_file, manifest_id)?);
    let evidence = json!({
        "registration": launch_ref, "pid1_exit": exit_ref,
        "archive": {"path":archive_path,"identity":archive_id,"sha256":sha256_hex_string(&manifest.archive_sha256)},
        "segment_manifest": {"path":manifest_path,"identity":manifest_id,"sha256":manifest_sha},
        "terminal_checkpoint":manifest.terminal, "manager_events":manager,
        "canonical_epoch_publication_authorized":false,
    });

    let token_ref: Reference = serde_json::from_value(launch["launch_token"].clone())?;
    let token = token_ref.read()?;
    let timer_invocation = string(&token, "guard_timer_invocation")?;
    ensure!(
        token["unit"] == UNIT
            && token["invocation_id"] == invocation
            && token["guard_plan"] == launch["guard_plan"]
            && hex(timer_invocation, 32),
        "epoch 271 guard token differs"
    );
    let _lock = predecessor::lock_cadence()?;
    let recheck = || -> Result<()> {
        ensure!(
            verify_exit()? == producer
                && manager_events(UNIT)? == manager
                && launch_ref.read()? == launch
                && token_ref.read()? == token
                && !archive_path.with_extension("jet.sha256").try_exists()?,
            "epoch 271 terminal evidence changed"
        );
        unchanged(&archive_path, &archive, archive_id)?;
        unchanged(&manifest_path, &manifest_file, manifest_id)
    };
    recheck()?;
    let timer = json!(predecessor::timer_state(TIMER)?);
    let armed = timer["ActiveState"] == "active";
    ensure!(
        timer["Id"] == TIMER
            && timer["Job"] == ""
            && if armed {
                timer["Unit"] == GUARD && timer["InvocationID"] == timer_invocation
            } else {
                timer["ActiveState"] == "inactive"
            },
        "epoch 271 guard timer identity changed"
    );
    let intent = state.join("terminal-drain-intent.json");
    let intent_body = json!({"evidence":evidence,"guard_timer_invocation":timer_invocation});
    if intent.try_exists()? {
        ensure!(
            predecessor::sealed_document(&intent)?.1 == intent_body,
            "epoch 271 terminal drain intent changed"
        );
    } else {
        ensure!(
            armed,
            "epoch 271 guard timer stopped without a drain intent"
        );
        predecessor::seal_in_state(&intent, &intent_body)?;
    }
    if armed {
        command("/usr/bin/systemctl", &["--system", "stop", TIMER])?;
    }
    let timer_after = json!(predecessor::timer_state(TIMER)?);
    ensure!(
        timer_after["ActiveState"] == "inactive" && timer_after["Job"] == "",
        "epoch 271 guard timer has not drained"
    );
    let guard = json!(predecessor::guard_drained(GUARD)?);
    recheck()?;

    let subset = |fields: &[&str], state: &Value| {
        Value::Object(
            fields
                .iter()
                .map(|field| ((*field).into(), state[field].clone()))
                .collect(),
        )
    };
    let done = json!({
        "schema":"foundation-epoch271-v1814-streaming-terminal-v1",
        "epoch":271, "registration":launch_ref, "pid1_exit":exit_ref,
        "producer":subset(&["Id","ActiveState","SubState","InvocationID","MainPID","ControlPID","ControlGroup","Job","Result","ExecMainStatus"], &json!(producer)),
        "guard_drained":subset(&["ActiveState","MainPID","ControlPID","ControlGroup","Job"], &guard),
        "timer_drained":subset(&["ActiveState","Job"], &timer_after),
        "hourly_checkpoint_verified":true, "evidence":evidence,
        "canonical_epoch_publication_authorized":false,
        "next_action":"Price and admit the private epoch 271 full replay through slot 117515824 against the current roster.",
    });
    let terminal = if completion.try_exists()? {
        let (reference, existing) = predecessor::sealed_document(&completion)?;
        ensure!(existing == done, "epoch 271 terminal receipt changed");
        reference
    } else {
        predecessor::seal_in_state(&completion, &done)?
    };
    Ok(json!({"terminal":terminal}))
}
