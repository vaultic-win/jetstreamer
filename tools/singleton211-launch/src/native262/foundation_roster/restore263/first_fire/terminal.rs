use super::*;

fn read_result(name: &str, limit: u64) -> Result<Vec<u8>> {
    let path = Path::new(ROOT).join(name);
    let mut file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(&path)?;
    let m = file.metadata()?;
    ensure!(
        m.is_file()
            && m.uid() == 1000
            && m.gid() == 1000
            && m.nlink() == 1
            && m.len() <= limit
            && m.mode() & 0o777 == 0o600,
        "invalid epoch 263 private result file"
    );
    let identity = metadata_identity(&m);
    let mut bytes = Vec::new();
    (&mut file).take(limit + 1).read_to_end(&mut bytes)?;
    ensure!(
        bytes.len() as u64 == m.len()
            && metadata_identity(&file.metadata()?) == identity
            && metadata_identity(&path.symlink_metadata()?) == identity,
        "epoch 263 result changed while captured"
    );
    Ok(bytes)
}

fn rows(raw: &[u8]) -> Result<Vec<Value>> {
    Ok(serde_json::Deserializer::from_slice(raw)
        .into_iter::<Value>()
        .collect::<std::result::Result<Vec<_>, _>>()?)
}

fn clean_producer_end(raw: &[u8], boot: &str, iid: &str) -> Result<u64> {
    let mut started = false;
    let mut end = None;
    for row in rows(raw)? {
        ensure!(
            row["_PID"] == "1"
                && row["_UID"] == "0"
                && row["_BOOT_ID"] == boot.replace('-', "")
                && row["UNIT"] == UNIT
                && row["INVOCATION_ID"] == iid,
            "foreign producer journal row"
        );
        let message = text(&row, "MESSAGE")?;
        match text(&row, "MESSAGE_ID")? {
            "7d4958e842da4a758f6c1cdc7b36dcc5"
                if message.starts_with(&format!("Starting {UNIT} -")) => {}
            "39f53479d3a045ac8e11786248231fbf"
                if message.starts_with(&format!("Started {UNIT} -")) =>
            {
                ensure!(!started && end.is_none(), "repeated producer start");
                started = true;
            }
            "7ad2d189f7e94e70a38c781354912448"
                if message == format!("{UNIT}: Deactivated successfully.") =>
            {
                ensure!(started && end.is_none(), "invalid producer terminal order");
                end = Some(text(&row, "__MONOTONIC_TIMESTAMP")?.parse()?);
            }
            "ae8f7b866b0347b9af31fe1c80b127c0"
                if message.starts_with(&format!("{UNIT}: Consumed ")) => {}
            _ => bail!("epoch 263 producer recorded a failed terminal event"),
        }
    }
    end.context("epoch 263 successful producer completion missing")
}

pub(super) fn collect(
    n: &mut Native,
    proof: &Value,
    boot: &str,
    receipts: &Path,
    wall: u64,
    pid: u64,
) -> Result<Value> {
    let iid = text(proof, "producer_invocation")?;
    let mut first_progress = false;
    let state = loop {
        let state = n.show_fields(
            UNIT,
            "Id,ActiveState,SubState,MainPID,InvocationID,Result,ExecMainStatus,Job",
        )?;
        if matches!(state["ActiveState"].as_str(), Some("inactive" | "failed"))
            && state["Job"] == ""
        {
            break state;
        }
        ensure!(
            state["InvocationID"] == iid && state["MainPID"] == pid.to_string(),
            "epoch 263 restore invocation changed"
        );
        let stderr = Path::new(ROOT).join("worker.stderr");
        if !first_progress && stderr.try_exists()? {
            first_progress = true;
            println!("epoch 263 protected worker started under {iid}");
        }
        std::thread::sleep(Duration::from_secs(10));
    };
    let marker = n.run(
        "/usr/bin/journalctl",
        &[
            "--all",
            "--no-pager",
            "--output=json",
            "--boot=0",
            "_PID=1",
            &format!("UNIT={UNIT}"),
            &format!("INVOCATION_ID={iid}"),
        ],
    )?;
    let producer_pid1 = save(&n.root, "producer-PID1.jsonl", &marker)?;
    let log = read_result("worker.stderr", 8 << 20)
        .and_then(|bytes| save(&n.root, "worker.stderr", &bytes));
    let end = clean_producer_end(&marker, boot, iid)?;
    ensure!(
        state["MainPID"] == "0"
            && state["Result"] == "success"
            && state["ExecMainStatus"] == "0"
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(UNIT)
                .try_exists()?,
        "epoch 263 producer did not exit cleanly"
    );
    let log = log?;
    let raw_result = read_result("native-result.json", 64 << 10)?;
    let result: Value = serde_json::from_slice(&raw_result)?;
    let result_ref = save(&n.root, "native-result.json", &raw_result)?;
    let plan = binding(&proof["startup_plan"])?.sealed()?;
    let worker = num(&result, "worker_pid")?;
    ensure!(
        result["schema"] == "horizon263-exact-worker-cold-input-result-v1"
            && result["epoch"] == 263
            && result["bootstrap_slot"] == BOOTSTRAP_263_SLOT
            && result["bootstrap_sha256"] == plan["snapshot_sha256"]
            && result["genesis_sha256"] == GENESIS_SHA
            && result["worker"] == json!(Bound::new(WORKER, WORKER_SHA))
            && worker > 1
            && worker != pid
            && result["accounts_hash"] == "9VhNZirsXzcu2X1P3PE9TbB9XNHJ383LVFuaMtDFguAo"
            && result["full_accounts_commitment_verified"] == true
            && result["worker_shutdown_acknowledged"] == true
            && result["worker_reaped"] == true
            && result["entry_replay"] == false
            && result["publication_authorized"] == false
            && result["first_guard"]["invocation_id"] == iid
            && result["first_guard"]["main_pid"] == pid
            && result["first_guard"]["token"] == proof["guard_token"],
        "epoch 263 restore result identity differs"
    );

    loop {
        let guard = n.show_fields(GUARD_UNIT, "ActiveState,Job")?;
        ensure!(
            guard["ActiveState"] != "failed",
            "epoch 263 guard failed at terminal"
        );
        if guard["ActiveState"] == "inactive" && guard["Job"] == "" {
            break;
        }
        std::thread::sleep(Duration::from_millis(250));
    }
    let guard_pid1 = n.run(
        "/usr/bin/journalctl",
        &[
            "--all",
            "--no-pager",
            "--output=json",
            "--boot=0",
            "--since",
            &format!("@{}", wall),
            "_PID=1",
            &format!("UNIT={GUARD_UNIT}"),
        ],
    )?;
    let history_ref = save(&n.root, "guard-history-PID1.jsonl", &guard_pid1)?;
    let mut groups = BTreeMap::<String, Vec<Value>>::new();
    for row in rows(&guard_pid1)? {
        groups
            .entry(text(&row, "INVOCATION_ID")?.to_owned())
            .or_default()
            .push(row);
    }
    let gp_ref = binding(&proof["guard_plan"])?;
    let gp = gp_ref.sealed()?;
    let mut history = Vec::new();
    for (gid, events) in groups {
        let start = events
            .iter()
            .find(|r| r["MESSAGE_ID"] == "7d4958e842da4a758f6c1cdc7b36dcc5")
            .context("guard history lacks actual start")?;
        let start = text(start, "__MONOTONIC_TIMESTAMP")?.parse::<u64>()?;
        if start < num(&plan, "issued_monotonic_us")? || start >= end {
            continue;
        }
        let (start, finished) = full211_window::guard_clocks(&events, boot, GUARD_UNIT, &gid)?;
        ensure!(hex(&gid, 32), "invalid epoch 263 guard invocation");
        let path = receipts.join(format!("sample-{gid}.json"));
        let sample_ref = Bound::new(&path, hash(&path)?);
        let sample = sample_ref.json()?;
        ensure!(
            sample["guard_invocation_id"] == gid
                && sample["producer_invocation_id"] == iid
                && sample["plan_sha256"] == gp_ref.sha256
                && sample["guard_sha256"] == GUARD_SHA
                && sample["producer"]["pid"] == pid
                && sample["native_main"] == gp["native_main"]
                && sample["producer_stop_enabled"] == true
                && sample["trip_reason"].is_null()
                && sample["worker_observation_error"].is_null()
                && sample["root_physical_observation_error"].is_null()
                && sample["root_physical_observation"]["exceeds_budget"] == false,
            "invalid epoch 263 restore guard sample"
        );
        let worker_seen = sample["workers"]
            .as_array()
            .context("missing guard worker census")?
            .iter()
            .any(|row| row[0] == worker);
        history.push((start, finished, gid, sample_ref, worker_seen));
    }
    history.sort_by_key(|row| row.0);
    ensure!(
        history
            .first()
            .is_some_and(|row| row.2 == proof["guard_invocation"])
            && history.windows(2).all(|w| w[1]
                .0
                .checked_sub(w[0].1)
                .is_some_and(|gap| (29_000_000..=32_000_000).contains(&gap)))
            && history
                .last()
                .is_some_and(|row| end.saturating_sub(row.1) <= 32_000_000)
            && history.iter().any(|row| row.4),
        "epoch 263 guard history is incomplete"
    );
    Ok(
        json!({"native_result":result_ref,"worker_stderr":log,"terminal_manager":state,
        "terminal_monotonic_microseconds":end,"producer_pid1":producer_pid1,
        "guard_history_pid1":history_ref,"guard_samples":history,"protected_worker_pid":worker,
        "native_input_qualified":true,"entry_replay":false,"publication_authorized":false}),
    )
}
