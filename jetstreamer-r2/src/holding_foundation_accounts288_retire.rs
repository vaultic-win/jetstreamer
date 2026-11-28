//! Retire the exact restored shard while preserving its root and the other shards.
use super::*;
use std::os::fd::AsRawFd;

#[path = "../../scripts/horizon_standard_backfill_scratch_retirement_20261110_v1/source/stopped_tree.rs"]
mod stopped_tree;

const CHECK: &str = "holding-foundation-288-accounts-check-retire";
const APPLY: &str = "holding-foundation-288-accounts-retire";
const LEDGER_LIMIT: u64 = 64 << 20;
const CYCLE_LOCK: &str =
    "/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock";
const LOCAL_LOCK: &str = "/home/ubuntu/.jetstreamer-private/r2-receipts/local-mutation.lock";
const SCANNER: &str =
    "/home/ubuntu/.codex/diagnostics/horizon248-retirement-preflight-v233-a1/scheduled-readers.py";
const SCANNER_SHA: &str = "37658a5146f2e09bd50927cb5d07cb75cdbb129a237513d5fdec2901c524ef64";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    schema: String,
    mapping: Bound,
    shard: u8,
    custody: Bound,
    local_private_retirement_authorized: bool,
}

pub(in super::super) fn command(action: &str) -> bool {
    matches!(action, CHECK | APPLY)
}

fn lock(path: &str, uid: u32) -> Result<File> {
    let path = Path::new(path);
    let file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(path)?;
    let stat = file.metadata()?;
    ensure!(
        path.canonicalize()? == path
            && stat.is_file()
            && stat.uid() == uid
            && stat.nlink() == 1
            && stat.mode() & 0o077 == 0
            && unsafe { libc::flock(file.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) } == 0,
        "epoch 288 retirement lock is unsafe or busy"
    );
    Ok(file)
}

fn journal(filters: &[String]) -> Result<Value> {
    let output = Command::new("/usr/bin/journalctl")
        .args(["--quiet", "--no-pager", "-o", "json", "--lines=2"])
        .args(filters)
        .output()?;
    ensure!(
        output.status.success(),
        "cannot inspect epoch 288 shard custody journal"
    );
    serde_json::from_slice(&output.stdout)
        .context("missing unique epoch 288 shard custody journal event")
}

fn custody_exit(launch: &Value, receipt: &Path) -> Result<(Value, Value)> {
    let owner = &launch["actual"];
    let iid = owner["InvocationID"]
        .as_str()
        .context("missing shard invocation")?;
    let pid = owner["MainPID"].as_str().context("missing shard PID")?;
    let props = closure::properties(UNIT, iid, true)?;
    ensure!(
        props["ActiveState"] == "inactive"
            && props["SubState"] == "dead"
            && props["Result"] == "success"
            && props["ExecMainStatus"] == "0"
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(UNIT)
                .try_exists()?,
        "epoch 288 shard custody has not drained successfully"
    );
    let terminal = journal(&[
        "_PID=1".into(),
        "_UID=0".into(),
        format!("UNIT={UNIT}"),
        format!("INVOCATION_ID={iid}"),
        "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448".into(),
    ])?;
    let report = journal(&[
        format!("_PID={pid}"),
        "_UID=0".into(),
        format!("_SYSTEMD_UNIT={UNIT}"),
        format!("_SYSTEMD_INVOCATION_ID={iid}"),
        format!("MESSAGE={}", receipt.display()),
    ])?;
    ensure!(
        terminal["UNIT"] == UNIT
            && terminal["INVOCATION_ID"] == iid
            && report["_SYSTEMD_UNIT"] == UNIT
            && report["_SYSTEMD_INVOCATION_ID"] == iid
            && report["_EXE"] == launch["image"]["path"]
            && terminal["_BOOT_ID"]
                .as_str()
                .is_some_and(|id| is_lower_hex(id, 32))
            && terminal["_BOOT_ID"] == report["_BOOT_ID"],
        "epoch 288 shard receipt differs from the exact clean invocation"
    );
    Ok((terminal, report))
}

fn key_identity(shard: u8, report: &Value) -> Result<Value> {
    let key = openpgp::key_file(
        Path::new(STATE288),
        &format!("accounts-shard-{shard}.key"),
        false,
    )?;
    let observed_at = report["__REALTIME_TIMESTAMP"]
        .as_str()
        .context("missing custody report time")?
        .parse::<i128>()?;
    let stamp = Stamp::of(&key.symlink_metadata()?);
    let raw = read_stable_bounded(&key, 65, "retained shard custody key")?;
    ensure!(
        stamp.ctime_ns <= observed_at * 1000
            && stamp.mtime_ns <= observed_at * 1000
            && Stamp::of(&key.symlink_metadata()?) == stamp,
        "epoch 288 shard key changed after authenticated restore"
    );
    Ok(json!({"path":key,"identity":stamp,"sha256":hex_lower(&Sha256::digest(&raw))}))
}

async fn authenticate(client: &Client, custody: &Value, source: &Bound, shard: u8) -> Result<()> {
    let m = &custody["manifest"];
    let clear_sha = m["plaintext_sha256"]
        .as_str()
        .context("missing shard archive digest")?;
    let clear_length = m["plaintext_length"]
        .as_u64()
        .context("missing shard archive length")?;
    let wire_sha = m["ciphertext_sha256"]
        .as_str()
        .context("missing shard ciphertext digest")?;
    let wire_length = m["ciphertext_length"]
        .as_u64()
        .context("missing shard ciphertext length")?;
    let etag = m["object_etag"]
        .as_str()
        .context("missing shard ciphertext ETag")?;
    let (part_digest, part_count) = etag
        .split_once('-')
        .context("missing shard multipart ETag")?;
    let key = format!("{SUBPREFIX}encrypted-accounts288/shard-{shard}-{clear_sha}.blob");
    ensure!(
        m["schema"] == "foundation-epoch288-encrypted-shard-manifest-v1"
            && m["epoch"] == 288
            && m["shard"] == shard
            && m["format"] == FORMAT
            && m["object_key"] == key
            && m["source"] == json!(source)
            && m["ordered_members_verified"] == true
            && m["every_member_compared_before_upload"] == true
            && m["canonical_archive"] == false
            && m["resumable_checkpoint"] == false
            && digest(clear_sha)
            && digest(wire_sha)
            && (1..=MAX_BUNDLE).contains(&clear_length)
            && (clear_length..=clear_length + CIPHER_OVERHEAD).contains(&wire_length)
            && is_lower_hex(part_digest, 32)
            && part_count == wire_length.div_ceil(DEFAULT_PART_SIZE).to_string(),
        "epoch 288 shard remote scope or restored sparse archive differs"
    );
    let (name, intent) = wire_intent(source, &key, wire_sha, wire_length, clear_sha, clear_length)?;
    let mut raw = serde_json::to_vec_pretty(&intent)?;
    raw.push(b'\n');
    saved(&Bound {
        path: Path::new(STATE).join("receipts").join(name),
        sha256: hex_lower(&Sha256::digest(&raw)),
    })?;
    let bytes = serde_json::to_vec(m)?;
    let sha = hex_lower(&Sha256::digest(&bytes));
    let marker = manifest_key(&sha)?;
    ensure!(
        custody["manifest_sha256"] == sha && custody["manifest_key"] == marker,
        "foreign shard manifest address"
    );
    let owner = get_mutable_object(client, BUCKET, &format!("{}owner.json", host::PREFIX))
        .await?
        .context("missing Foundation holding owner")?;
    ensure!(
        owner.bytes == owner_bytes()?,
        "foreign Foundation holding owner"
    );
    let manifest = get_mutable_object(client, BUCKET, &marker)
        .await?
        .context("missing epoch 288 shard manifest")?;
    ensure!(
        manifest.bytes == bytes,
        "authenticated epoch 288 shard manifest differs"
    );
    let body = head_archive(client, BUCKET, &key)
        .await?
        .context("missing epoch 288 shard ciphertext")?;
    remote_matches(&body, &key, wire_length, wire_sha, Some(etag))
}

fn require_closed(shard: &Shard) -> Result<()> {
    let archive = shard.closed["source"]["path"]
        .as_str()
        .context("missing epoch 288 archive")?;
    partial288::verify_stopped(&shard.closed, Path::new(archive))?;
    for line in fs::read_to_string("/proc/self/mountinfo")?.lines() {
        let path = line
            .split_ascii_whitespace()
            .nth(4)
            .context("invalid mount evidence")?;
        ensure!(
            !Path::new(path).starts_with(&shard.source),
            "mount under the epoch 288 retirement shard"
        );
    }
    no_references(&shard.source)?;
    let run = shard
        .source
        .ancestors()
        .find(|path| {
            path.parent().is_some_and(|parent| {
                parent.file_name().and_then(|v| v.to_str()) == Some("root-cohort-288-288")
            })
        })
        .context("missing exact stopped 288 run root")?;
    let script = r#"import hashlib,json,sys
from pathlib import Path
path=Path(sys.argv[1]); raw=path.read_bytes()
assert hashlib.sha256(raw).hexdigest()==sys.argv[2]
old=b'roots=[p.parents[1] for p in targets]'; assert raw.count(old)==1
ns={'EXACT_RUN_ROOT':Path(sys.argv[3]),'__name__':'scheduled_census'}
exec(compile(raw.replace(old,b'roots=[EXACT_RUN_ROOT for p in targets]'),str(path),'exec'),ns)
ns['TARGETS']=[sys.argv[4]]
print(json.dumps(ns['scan']()))"#;
    let output = Command::new("/usr/bin/python3")
        .args(["-B", "-c", script, SCANNER, SCANNER_SHA])
        .arg(run)
        .arg(&shard.source)
        .output()?;
    ensure!(
        output.status.success(),
        "cannot inspect scheduled epoch 288 shard references"
    );
    let census: Value = serde_json::from_slice(&output.stdout)?;
    ensure!(
        census["remaining"] == json!([])
            && census["unresolved"] == json!([])
            && census["inspected_command_sources"]
                .as_u64()
                .is_some_and(|n| n > 0),
        "scheduled work still references the proposed epoch 288 retirement shard"
    );
    Ok(())
}

fn bound(path: &Path, limit: u64) -> Result<Bound> {
    let raw = read_stable_bounded(path, limit, "epoch 288 shard retirement record")?;
    Ok(Bound {
        path: path.into(),
        sha256: hex_lower(&Sha256::digest(&raw)),
    })
}

pub(in super::super) async fn run(action: &str, input: Value, spec: &Bound) -> Result<()> {
    let plan: Plan = serde_json::from_value(input)?;
    let apply = action == APPLY;
    ensure!(
        plan.shard < 4
            && plan.schema == "foundation-epoch288-shard-retirement-plan-v1"
            && (!apply || plan.local_private_retirement_authorized),
        "foreign or unauthorized epoch 288 shard retirement"
    );
    mapping(&plan.mapping)?;
    let shard = Shard::open(plan.shard)?;
    let (launch_ref, launch) = accounts_registration(plan.shard)?;
    let park: Bound = serde_json::from_value(launch["spec"].clone())?;
    let custody_path = Path::new(STATE)
        .join("receipts")
        .join(format!("accounts288-custody-{}.json", park.sha256));
    ensure!(
        plan.custody.path == custody_path,
        "foreign shard custody receipt path"
    );
    let (terminal, report) = custody_exit(&launch, &custody_path)?;
    let custody = saved(&plan.custody)?;
    ensure!(
        custody["schema"] == "foundation-epoch288-encrypted-shard-custody-v1"
            && custody["epoch"] == 288
            && custody["shard"] == plan.shard
            && custody["bucket"] == BUCKET
            && custody["plan"] == json!(park)
            && custody["admission"] == launch["admission"]
            && custody["invocation_id"] == launch["actual"]["InvocationID"]
            && custody["remote_ciphertext_sha256_verified"] == true
            && custody["remote_authenticated_decryption_verified"] == true
            && custody["restored_archive_reread_verified"] == true
            && custody["source_revalidated"] == true
            && custody["local_retirement_authorized"] == false
            && custody["publication_authorized"] == false,
        "epoch 288 shard lacks completed authenticated restore evidence"
    );
    let source: Bound = serde_json::from_value(launch["source"].clone())?;
    let inspected = saved(&source)?;
    let allocated = inspected["allocated_bytes"]
        .as_u64()
        .context("missing 288 shard allocation")?;
    let entries = inspected["entries"]
        .as_u64()
        .context("missing 288 shard count")?;
    let device = inspected["directory_identity"]["device"]
        .as_u64()
        .context("missing shard device")?;
    let inode = inspected["directory_identity"]["inode"]
        .as_u64()
        .context("missing shard inode")?;
    ensure!(
        inspected["source"] == json!(shard.source),
        "retained shard plan points elsewhere"
    );
    let key = key_identity(plan.shard, &report)?;
    let config = r2_config_from_env()?;
    ensure!(config.bucket == BUCKET, "foreign epoch 288 holding bucket");
    authenticate(&s3_client(&config), &custody, &source, plan.shard).await?;

    let state = accounts_run_root(plan.shard);
    private(&state)?;
    let _cadence = lock(CYCLE_LOCK, 0)?;
    let _local = lock(LOCAL_LOCK, 1000)?;
    require_closed(&shard)?;
    ensure!(
        key_identity(plan.shard, &report)? == key,
        "shard key changed after remote recheck"
    );
    let root = stopped_tree::open_root(&shard.source, device, inode)?;
    let authorization = json!({
        "schema":"foundation-288-shard-retirement-scope-v1","epoch":288,"shard":plan.shard,
        "source":source,"launch":launch_ref,"custody":plan.custody,"key":key,
        "pid1_exit_cursor":terminal["__CURSOR"],"custody_report_cursor":report["__CURSOR"],
    });
    let ledger_path = state.join("retirement-ledger.json");
    let intent_path = state.join("retirement-intent.json");
    let completion_path = state.join("retirement-completion.json");
    let capture = || stopped_tree::capture(&root, device, 1000, 1000);
    if !apply {
        ensure!(
            !intent_path.try_exists()?,
            "epoch 288 shard retirement has already started"
        );
        let ledger = capture()?;
        ensure!(
            shard.snapshot()?.receipt == inspected && ledger.len() == usize::try_from(entries)? + 1,
            "epoch 288 shard changed since authenticated packing"
        );
        stopped_tree::validate_remaining(&ledger, &capture()?, false)?;
        persist_with_limit(
            &ledger_path,
            &json!({"authorization":authorization,"ledger":ledger}),
            LEDGER_LIMIT,
        )?;
        println!("{}", json!(bound(&ledger_path, LEDGER_LIMIT)?));
        return Ok(());
    }

    let ledger_ref = bound(&ledger_path, LEDGER_LIMIT)?;
    let qualified = evidence_with_limit(&ledger_ref, true, LEDGER_LIMIT)?;
    let ledger: stopped_tree::Ledger = serde_json::from_value(qualified["ledger"].clone())?;
    ensure!(
        qualified["authorization"] == authorization
            && ledger.len() == usize::try_from(entries)? + 1,
        "epoch 288 shard retirement check belongs to a different source"
    );
    let intent =
        json!({"authorization":authorization,"qualification":ledger_ref,"apply_plan":spec});
    let resuming = intent_path.try_exists()?;
    if resuming {
        ensure!(
            saved(&bound(&intent_path, 1 << 20)?)? == intent,
            "conflicting epoch 288 shard retirement intent"
        );
    }
    let remaining = capture()?;
    stopped_tree::validate_remaining(&ledger, &remaining, resuming)?;
    if completion_path.try_exists()? {
        let completion = bound(&completion_path, 1 << 20)?;
        ensure!(
            resuming
                && remaining.len() == 1
                && saved(&completion)?["intent"] == json!(bound(&intent_path, 1 << 20)?),
            "epoch 288 shard completion differs from remaining source"
        );
        println!("{}", json!(completion));
        return Ok(());
    }
    let before = available(&shard.source)?;
    persist(&intent_path, &intent)?;
    drop(remaining);
    let removed = stopped_tree::remove_contents(&root, &ledger, device, 1000, 1000)?;
    ensure!(
        shard.source.symlink_metadata()?.ino() == inode && capture()?.len() == 1,
        "epoch 288 shard root changed during retirement"
    );
    let done = json!({
        "schema":"foundation-epoch288-shard-retirement-completion-v1","epoch":288,"shard":plan.shard,
        "intent":bound(&intent_path,1<<20)?,"removed_members_this_attempt":removed,
        "verified_allocated_bytes_removed":allocated,"free_before_attempt_bytes":before,
        "free_after_bytes":available(&shard.source)?,"empty_root_retained":true,
        "requires_fresh_capacity_observation":true,"remote_mutations":false,"publication_authorized":false
    });
    persist(&completion_path, &done)?;
    println!("{}", json!(bound(&completion_path, 1 << 20)?));
    Ok(())
}
