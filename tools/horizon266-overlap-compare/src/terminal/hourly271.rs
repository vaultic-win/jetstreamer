use super::*;

pub(super) struct Replay {
    pub(super) state: &'static str,
    pub(super) unit: &'static str,
    pub(super) node: &'static str,
    pub(super) root: &'static str,
    pub(super) kind: &'static str,
    pub(super) last: u64,
    pub(super) exit_path: &'static str,
    pub(super) exit_schema: &'static str,
    pub(super) capture_timeout_ms: i32,
    guard: &'static str,
    timer: &'static str,
    archive: &'static str,
    terminal_hash: &'static str,
    worker: &'static str,
    terminal_schema: &'static str,
    next_action: &'static str,
}

pub(super) const HOURLY: Replay = Replay {
    state: "/var/lib/jetstreamer/horizon271-v1814-runtime-v2",
    unit: "horizon-perf-epoch271-v1814@v2.service",
    node: "/var/lib/jetstreamer/horizon271-v1814-streaming-node-v1/jetstreamer-node",
    exit_path: "/var/lib/jetstreamer/horizon271-streaming-pid1-exit-v1/evidence/pid1-exit.json",
    exit_schema: "foundation-epoch271-v1814-streaming-pid1-exit-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-v2",
    guard: "horizon-271-v1814-protective-v2.service",
    timer: "horizon-271-v1814-protective-v2.timer",
    kind: "europe-rooted-vote-comparison",
    last: 117_081_376,
    capture_timeout_ms: 7_300_000,
    archive: "epoch-271-v1-8-14-diagnostic.jet",
    terminal_hash: "3nLkvBtttXLPHijHcqJsxCXjB8Vs59GjAwvpMv4cE1jA",
    worker: "0aab133520e23bf55e81a2a7e1f8189569009a41e6323d79887ee5ec2c4725f3",
    terminal_schema: "foundation-epoch271-v1814-streaming-terminal-v1",
    next_action: "Price and admit the private epoch 271 full replay through slot 117515824 against the current roster.",
};

pub(super) const TAIL: Replay = Replay {
    state: "/var/lib/jetstreamer/horizon271-v1814-tail-runtime-v1",
    unit: "horizon-perf-epoch271-v1814@tail-v1.service",
    node: "/var/lib/jetstreamer/horizon271-v1814-tail-node-v1/jetstreamer-node",
    exit_path: "/var/lib/jetstreamer/horizon271-tail-pid1-exit-v1/evidence/pid1-exit.json",
    exit_schema: "foundation-epoch271-v1814-tail-pid1-exit-v1",
    root: "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v1",
    guard: "horizon-271-v1814-tail-protective-v1.service",
    timer: "horizon-271-v1814-tail-protective-v1.timer",
    kind: "epoch271-private-verification-tail",
    last: 117_515_824,
    capture_timeout_ms: 433_000_000,
    archive: "epoch-271-with-verification-tail.jet",
    terminal_hash: "7tSMYJiQq4tsgVWiSL8UmCjCfXJ2uuwoBwdHQfm3qGCb",
    worker: "afb62e7d116f5d094d1c79ea39a4eb03e70440005fec582753c784a7b7d2f32d",
    terminal_schema: "foundation-epoch271-v1814-tail-terminal-v1",
    next_action: "Admit extraction of exactly slots 117072000–117503999, then verify the extracted epoch with the current reader.",
};

pub(super) const TAIL_RETRY: Replay = Replay {
    state: "/var/lib/jetstreamer/horizon271-v1814-tail-runtime-v2",
    unit: "horizon-perf-epoch271-v1814@tail-v2.service",
    root: "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v2",
    exit_path: "/var/lib/jetstreamer/horizon271-tail-pid1-exit-v2/evidence/pid1-exit.json",
    guard: "horizon-271-v1814-tail-protective-v2.service",
    timer: "horizon-271-v1814-tail-protective-v2.timer",
    ..TAIL
};

pub(super) const CODEC_RETRY: Replay = Replay {
    state: "/var/lib/jetstreamer/horizon271-v1814-tail-runtime-v3",
    unit: "horizon-perf-epoch271-v1814@tail-v3.service",
    node: "/var/lib/jetstreamer/horizon271-v1814-codec-node-e57aa2d6-v1/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v3",
    exit_path: "/var/lib/jetstreamer/horizon271-tail-pid1-exit-v3/evidence/pid1-exit.json",
    guard: "horizon-271-v1814-tail-protective-v3.service",
    timer: "horizon-271-v1814-tail-protective-v3.timer",
    terminal_schema: "foundation-epoch271-v1814-tail-codec-terminal-v1",
    ..TAIL
};

pub(super) const BOOTSTRAP: u64 = 117_070_995;
const FIRST: u64 = 117_072_000;
const BOOTSTRAP_HASH: &str = "EifesC7yYAkAU5AmJHXCh2oz7jjVo3SEzntLSsCYep8k";

fn check_manifest(scope: &Replay, manifest: &HistoricalSegmentManifest) -> Result<()> {
    ensure!(
        manifest.epoch == 271
            && manifest.output_slot_start == FIRST
            && manifest.output_slot_count == scope.last - FIRST + 1
            && manifest.bootstrap.slot == BOOTSTRAP
            && manifest.bootstrap.slot_complete
            && manifest.bootstrap.accounts_hash == BOOTSTRAP_HASH
            && manifest.terminal.slot == scope.last
            && manifest.terminal.slot_complete
            && manifest.terminal.accounts_hash == scope.terminal_hash
            && manifest.runtime.runtime_profile == "solana-v1.8.14"
            && manifest.runtime.runtime_revision == "9c01d90c709cc2208dbbfedb12705bbaee320c91"
            && manifest.runtime.genesis_hash == GENESIS
            && sha256_hex_string(&manifest.worker_executable_sha256) == scope.worker,
        "epoch 271 segment manifest differs from the admitted replay and checkpoint"
    );
    Ok(())
}

pub(super) fn finish(scope: &Replay, launch_sha: &str) -> Result<Value> {
    require_root()?;
    let state = Path::new(scope.state);
    let unit = scope.unit;
    let completion = state.join("terminal.json");
    let (launch_ref, launch, pid) = exit::replay_271_launch(scope, launch_sha)?;
    let invocation = string(&launch, "invocation_id")?;
    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?
        .trim()
        .replace('-', "");
    let exit_ref = predecessor::sealed_document(Path::new(scope.exit_path))?.0;
    let captured = exit::read_271_replay(scope, &exit_ref, &launch_ref, invocation, pid, &boot)?;
    let group = format!("/system.slice/{unit}");
    let verify_exit = || -> Result<UnitState> {
        let current = unit_state(unit)?;
        let retained = clean_exit(
            &current,
            Some(&captured),
            unit,
            invocation,
            pid,
            producer_drained(&group)?,
        )?;
        Ok(retained.clone())
    };
    let producer = verify_exit()?;
    let manager = manager_events(unit)?;
    window230::check_manager(
        unit,
        invocation,
        &manager,
        &boot,
        state_timestamp(&producer, "ExecMainExitTimestampMonotonic")?,
    )?;

    let archive_path = Path::new(scope.root).join("output").join(scope.archive);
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
    check_manifest(scope, &manifest)?;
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
        token["unit"] == unit
            && token["invocation_id"] == invocation
            && token["guard_plan"] == launch["guard_plan"]
            && hex(timer_invocation, 32),
        "epoch 271 guard token differs"
    );
    let _lock = predecessor::lock_cadence()?;
    let recheck = || -> Result<()> {
        ensure!(
            verify_exit()? == producer
                && manager_events(unit)? == manager
                && launch_ref.read()? == launch
                && token_ref.read()? == token
                && !archive_path.with_extension("jet.sha256").try_exists()?,
            "epoch 271 terminal evidence changed"
        );
        unchanged(&archive_path, &archive, archive_id)?;
        unchanged(&manifest_path, &manifest_file, manifest_id)
    };
    recheck()?;
    let timer = json!(predecessor::timer_state(scope.timer)?);
    let armed = timer["ActiveState"] == "active";
    ensure!(
        timer["Id"] == scope.timer
            && timer["Job"] == ""
            && if armed {
                timer["Unit"] == scope.guard && timer["InvocationID"] == timer_invocation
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
        command("/usr/bin/systemctl", &["--system", "stop", scope.timer])?;
    }
    let timer_after = json!(predecessor::timer_state(scope.timer)?);
    ensure!(
        timer_after["ActiveState"] == "inactive" && timer_after["Job"] == "",
        "epoch 271 guard timer has not drained"
    );
    let guard = json!(predecessor::guard_drained(scope.guard)?);
    recheck()?;

    let subset = |fields: &[&str], state: &Value| {
        Value::Object(
            fields
                .iter()
                .map(|field| ((*field).into(), state[field].clone()))
                .collect(),
        )
    };
    let mut done = json!({
        "schema":scope.terminal_schema,
        "epoch":271, "registration":launch_ref, "pid1_exit":exit_ref,
        "producer":subset(&["Id","ActiveState","SubState","InvocationID","MainPID","ControlPID","ControlGroup","Job","Result","ExecMainStatus"], &json!(producer)),
        "guard_drained":subset(&["ActiveState","MainPID","ControlPID","ControlGroup","Job"], &guard),
        "timer_drained":subset(&["ActiveState","Job"], &timer_after),
        "evidence":evidence,
        "canonical_epoch_publication_authorized":false,
        "next_action":scope.next_action,
    });
    if scope.unit == HOURLY.unit {
        done["hourly_checkpoint_verified"] = json!(true);
    } else {
        done["verification_tail_checkpoint_verified"] = json!(true);
        done["last_epoch_slot"] = json!(117_503_999u64);
    }
    let terminal = if completion.try_exists()? {
        let (reference, existing) = predecessor::sealed_document(&completion)?;
        ensure!(existing == done, "epoch 271 terminal receipt changed");
        reference
    } else {
        predecessor::seal_in_state(&completion, &done)?
    };
    Ok(json!({"terminal":terminal}))
}
