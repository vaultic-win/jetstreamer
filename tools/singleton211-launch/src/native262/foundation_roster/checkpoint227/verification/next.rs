//! Admit and account for epoch 227 verification through the next checkpoint.
use super::*;

pub(in super::super::super) const UNIT: &str =
    "foundation-227-98111185-checkpoint-verification-v1.service";
pub(in super::super::super) const SCHEMA: &str =
    "foundation-epoch227-98111185-checkpoint-verification-roster-v1";
pub(in super::super::super) const QUOTE: &str = "epoch227_98111185_verification_quote";
pub(in super::super::super) const DISPATCH: &str = "--verify227-98111185-event";
pub(in super::super::super) const VERIFY: &str = "--verify227-98111185-run";
pub(in super::super::super) const RAM: u64 = 8 << 30;
pub(in super::super::super) const DISK: u64 = 128 << 20;

const ORIGINAL_STATE: &str =
    "/var/lib/jetstreamer/horizon227-checkpoint-98111185-private-verification-v1";
const RETRY_PREPARATION_SHA: Option<&str> =
    option_env!("JETSTREAMER_EPOCH227_98111185_RETRY_PREPARATION_SHA256");
const STATE: &str = if RETRY_PREPARATION_SHA.is_some() {
    "/var/lib/jetstreamer/horizon227-checkpoint-98111185-private-verification-v2"
} else {
    ORIGINAL_STATE
};
const IMAGE: &str = if RETRY_PREPARATION_SHA.is_some() {
    "/var/lib/jetstreamer/horizon227-98111185-verification-roster-v3/horizon-native262-foundation-roster"
} else {
    "/var/lib/jetstreamer/horizon227-98111185-verification-roster-v2/horizon-native262-foundation-roster"
};
const FAILED_INVOCATION: &str = "4bcdf404c72a4398b4842364beef47cd";
const LAUNCH: &str = "c509c23e22f09e1afd1e572600b2982abb36849306c49c115f3904857276ddfd";
const REPLAY: &str = "6cb53bb58a0449b2812ada8709d25689";
const POSITIONS: u64 = NEXT.last - FIRST_ARCHIVE + 1;
const SHARED: u64 = REPAIR.last - FIRST_ARCHIVE + 1;
const ADMISSION_SCHEMA: &str = "foundation-epoch227-98111185-private-verifier-admission-v1";
const LAUNCH_SCHEMA: &str = "foundation-epoch227-98111185-private-verifier-launch-v1";

fn launch_ref() -> Bound {
    Bound::new(Path::new(NEXT.state).join("launch.json"), LAUNCH)
}

fn archive_identity(archive: &Bound) -> Result<Value> {
    let path = Path::new(NEXT.run_root).join("output/epoch-227-through-98111185.jet");
    archive_identity_in(archive, &path, 16 << 30)
}

fn retained_poh(n: &mut Native, terminal: &Bound, archive: &Bound, stamp: &Value) -> Result<Bound> {
    let state = Path::new(ORIGINAL_STATE);
    let plan = Bound::new(
        state.join("admission.json"),
        "02af096d2b7cbd8fa14e1ccc8678ead4f3274167544df274de4df9fda505da1d",
    );
    let launch = Bound::new(
        state.join("launch.json"),
        "3d003cb5ee1e3ea7c4492fdf65fb0d531f09db668fe9abd2e9fd30c4329cf5dd",
    )
    .sealed()?;
    let fit = binding(&plan.sealed()?["roster"])?.sealed()?;
    let original = &fit[QUOTE];
    ensure!(
        launch["admission"] == json!(plan)
            && launch["owner"]["InvocationID"] == FAILED_INVOCATION
            && launch["owner"]["Id"] == UNIT
            && original["terminal"] == json!(terminal)
            && original["archive"] == json!(archive)
            && original["archive_identity"] == *stamp,
        "epoch 227 retained PoH is outside the original admitted archive scope"
    );
    let exit = n.run(
        "/usr/bin/journalctl",
        &[
            "-b",
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={UNIT}"),
            &format!("INVOCATION_ID={FAILED_INVOCATION}"),
            "MESSAGE_ID=98e322203f7a4ed290d09fe03c09fe15",
        ],
    )?;
    let exit: Value =
        serde_json::from_slice(&exit).context("epoch 227 overlap failure PID 1 exit")?;
    ensure!(
        exit["UNIT"] == UNIT
            && exit["INVOCATION_ID"] == FAILED_INVOCATION
            && exit["EXIT_CODE"] == "exited"
            && exit["EXIT_STATUS"] == "1",
        "epoch 227 retained overlap failure has a different PID 1 exit"
    );
    let poh = Bound::new(
        state.join("full-poh.log"),
        "2318cad5b456d2c92e2e17e80863f18c71c66a667cc5966b27d0b27cdf798c7a",
    );
    poh.artifact()?;
    Ok(poh)
}

pub(in super::super::super) fn prepare(n: &mut Native) -> Result<Value> {
    let terminal = state_binding(&NEXT, "terminal.json")?;
    let result = terminal.sealed()?;
    let replay = registration(&NEXT, &launch_ref())?;
    ensure!(
        replay["invocation_id"] == REPLAY
            && check_terminal(&NEXT, &result, &replay, &launch_ref())? == 0
            && result["terminal_checkpoint_verified"] == true,
        "epoch 227 needs its exact verified 98,111,185 checkpoint"
    );
    require_guard_drained(n, &NEXT)?;
    for unit in [NEXT.unit, NEXT.controller, super::UNIT, UNIT] {
        let owner = n.show_fields(unit, "Id,ActiveState,InvocationID,ControlGroup,MainPID,Job")?;
        ensure!(
            drained(&owner, unit),
            "epoch 227 verification conflicts with {unit}"
        );
    }
    let pid1 = binding(&result["pid1"])?;
    let events = n.run(
        "/usr/bin/journalctl",
        &[
            "-b",
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={}", NEXT.unit),
            &format!("INVOCATION_ID={REPLAY}"),
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ],
    )?;
    let event: Value =
        serde_json::from_slice(&events).context("epoch 227 next replay PID 1 exit")?;
    ensure!(
        pid1.path == Path::new(NEXT.state).join("pid1.jsonl")
            && pid1
                .bytes(true)?
                .split(|byte| *byte == b'\n')
                .any(|line| serde_json::from_slice::<Value>(line).is_ok_and(|row| row == event)),
        "epoch 227 next replay PID 1 evidence differs"
    );
    let preparation = match RETRY_PREPARATION_SHA {
        Some(sha) => Bound::new(
            "/var/lib/jetstreamer/horizon227-checkpoint-98111185-private-overlap-tools-v2/preparation.json",
            sha,
        ),
        None => Bound::new(
            "/var/lib/jetstreamer/horizon227-checkpoint-98111185-private-overlap-tools-v1/preparation.json",
            "ffd3ca5d314492049c7774e15aba914980c543af0d833e30b8acfbc07cb7feed",
        ),
    };
    let prepared = preparation.sealed()?;
    let predecessor = binding(&prepared["predecessor"])?;
    require_completed(n, &predecessor)?;
    let image = installed(IMAGE)?;
    ensure!(
        std::env::current_exe()? == image.path
            && prepared["launch"] == json!(launch_ref())
            && prepared["full_poh_positions"] == POSITIONS
            && prepared["overlap_positions"] == SHARED
            && prepared["publication_authorized"] == false,
        "epoch 227 next verification preparation differs"
    );
    let compare = binding(&prepared["image"])?;
    let reader = Bound::new(
        "/var/lib/jetstreamer/horizon258-current-reader-35844779b-qualification-v1/verify_archive",
        "9a6fe12fb2ead69d913d2d56ae247b51e8cc5224e54e7afeb2792a038a8b8995",
    );
    compare.artifact()?;
    reader.artifact()?;
    let archive = binding(&result["private_output"])?;
    let stamp = archive_identity(&archive)?;
    let mut scope = json!({
        "unit":UNIT,"replay_launch":launch_ref(),"terminal":terminal,"archive":archive,
        "archive_identity":stamp,"reader":reader,"comparator":compare,"image":image,
        "preparation":preparation,"positions":POSITIONS,"shared_positions":SHARED,
        "archive_copy_bytes":0,"publication_authorized":false
    });
    if RETRY_PREPARATION_SHA.is_some() {
        let poh = retained_poh(n, &terminal, &archive, &stamp)?;
        ensure!(
            prepared["schema"]
                == "foundation-epoch227-98111185-private-overlap-retry-preparation-v2"
                && prepared["retained_full_poh"] == json!(poh),
            "epoch 227 retry preparation differs from its retained PoH"
        );
        scope["retained_full_poh"] = json!(poh);
    }
    Ok(scope)
}

pub(in super::super) fn completed_predecessor(expected_replay: &Bound) -> Result<Bound> {
    ensure!(
        *expected_replay == launch_ref(),
        "epoch 227 predecessor invocation changed"
    );
    let terminal_ref = state_binding(&NEXT, "terminal.json")?;
    let terminal = terminal_ref.sealed()?;
    let replay = registration(&NEXT, expected_replay)?;
    ensure!(
        check_terminal(&NEXT, &terminal, &replay, expected_replay)? == 0
            && terminal["terminal_checkpoint_verified"] == true,
        "epoch 227 predecessor did not reach the verified checkpoint"
    );
    let state = Path::new(STATE);
    let path = state.join("verification.json");
    let reference = Bound::new(&path, hash(&path)?);
    let proof = reference.sealed()?;
    let launched_ref = binding(&proof["launch"])?;
    ensure!(
        launched_ref.path == state.join("launch.json"),
        "foreign epoch 227 verifier launch"
    );
    let launched = launched_ref.sealed()?;
    let scope = checked_admission(&binding(&launched["admission"])?)?;
    let archive = binding(&terminal["private_output"])?;
    ensure!(
        proof["schema"] == "foundation-epoch227-98111185-private-full-and-overlap-v1"
            && proof["replay_invocation"] == REPLAY
            && proof["verification_invocation"] == launched["owner"]["InvocationID"]
            && launched["owner"]["Id"] == UNIT
            && proof["positions"] == POSITIONS
            && proof["overlap_positions"] == SHARED
            && proof["slots"] == json!([FIRST_ARCHIVE, NEXT.last])
            && proof["terminal"] == json!(terminal_ref)
            && proof["archive"] == json!(archive)
            && proof["terminal_blockhash"] == NEXT.blockhash
            && proof["publication_authorized"] == false
            && scope["terminal"] == json!(terminal_ref)
            && scope["archive"] == json!(archive)
            && scope["archive_identity"] == archive_identity(&archive)?,
        "epoch 227 full PoH and overlap proof does not match the retained predecessor"
    );
    let poh = binding(&proof["full_poh"])?;
    let overlap = binding(&proof["normalized_overlap"])?;
    let retained_poh_matches = if RETRY_PREPARATION_SHA.is_some() {
        poh.path == Path::new(ORIGINAL_STATE).join("full-poh.log")
            && scope["retained_full_poh"] == json!(poh)
    } else {
        poh.path == state.join("full-poh.log")
    };
    ensure!(
        retained_poh_matches && overlap.path == state.join("overlap.json"),
        "foreign epoch 227 verification transcripts"
    );
    poh.artifact()?;
    overlap.artifact()?;
    Ok(reference)
}

pub(in super::super::super) fn require_completed(n: &mut Native, reference: &Bound) -> Result<()> {
    ensure!(
        *reference == completed_predecessor(&launch_ref())?,
        "epoch 227 verification changed"
    );
    let verified = reference.sealed()?;
    let iid = text(&verified, "verification_invocation")?;
    ensure!(hex(iid, 32), "invalid epoch 227 verification invocation");
    require_guard_drained(n, &NEXT)?;
    for unit in [UNIT, NEXT.unit, NEXT.controller] {
        let owner = n.show_fields(unit, "Id,ActiveState,InvocationID,MainPID,ControlGroup,Job")?;
        ensure!(
            drained(&owner, unit),
            "epoch 227 predecessor still owns {unit}"
        );
    }
    let journal = n.run(
        "/usr/bin/journalctl",
        &[
            "-b",
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={UNIT}"),
            &format!("INVOCATION_ID={iid}"),
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ],
    )?;
    let event: Value =
        serde_json::from_slice(&journal).context("epoch 227 verifier PID 1 success")?;
    ensure!(
        event["INVOCATION_ID"] == iid && event["UNIT"] == UNIT,
        "foreign epoch 227 verifier terminal"
    );
    Ok(())
}

fn checked_admission(reference: &Bound) -> Result<Value> {
    ensure!(
        reference.path == Path::new(STATE).join("admission.json"),
        "foreign epoch 227 plan"
    );
    let admission = reference.sealed()?;
    let fit = binding(&admission["roster"])?.sealed()?;
    let scope = &fit[QUOTE];
    ensure!(
        admission["schema"] == ADMISSION_SCHEMA
            && admission["publication_authorized"] == false
            && fit["schema"] == SCHEMA
            && fit["capacity"]["fits"] == true
            && fit["capacity"]["cpus"] == "18 19"
            && fit["capacity"]["candidate_total_memory_bytes"] == RAM
            && fit["capacity"]["candidate_disk_bytes"] == DISK
            && scope["unit"] == UNIT
            && scope["replay_launch"] == json!(launch_ref())
            && scope["publication_authorized"] == false
            && scope["positions"] == POSITIONS
            && scope["shared_positions"] == SHARED,
        "epoch 227 next verifier exceeds its admitted scope"
    );
    Ok(scope.clone())
}

fn owner_for(n: &mut Native, admission: &Bound) -> Result<AuxiliaryOwner> {
    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let memory = live::finite_owner(&owner, UNIT, text(&owner, "InvocationID")?, RAM)?;
    let pid: u64 = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let command = [IMAGE, VERIFY, &admission.sha256].join("\0") + "\0";
    ensure!(
        owner["AllowedCPUs"] == CPUS
            && fs::read_link(proc.join("exe"))? == Path::new(IMAGE)
            && fs::read(proc.join("cmdline"))? == command.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 227 next verifier invocation or process changed"
    );
    Ok(AuxiliaryOwner {
        launch: admission.clone(),
        owner,
        memory,
        ticks,
    })
}

pub(in super::super::super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let state = Path::new(STATE);
    let admission = Bound::new(
        state.join("admission.json"),
        hash(&state.join("admission.json"))?,
    );
    checked_admission(&admission)?;
    let launch = Bound::new(state.join("launch.json"), hash(&state.join("launch.json"))?);
    let proof = launch.sealed()?;
    let mut active = owner_for(n, &admission)?;
    ensure!(
        proof["schema"] == LAUNCH_SCHEMA
            && proof["admission"] == json!(admission)
            && proof["process_start_ticks"] == active.ticks,
        "epoch 227 next verifier launch binding changed"
    );
    live::same_owner(&proof["owner"], &active.owner)?;
    active.launch = launch;
    Ok(active)
}

pub(in super::super::super) fn dispatch(n: &mut Native, fit: &Bound) -> Result<Bound> {
    let measured = fit.sealed()?;
    ensure!(
        measured["schema"] == SCHEMA
            && measured["capacity"]["fits"] == true
            && latest_completion()? == binding(&measured["completion"])?
            && prepare(n)? == measured[QUOTE],
        "epoch 227 next verification requires a fresh complete fit"
    );
    let state = Path::new(STATE);
    fs::DirBuilder::new().mode(0o700).create(state)?;
    let admission = save_json(
        state,
        "admission.json",
        &json!({
            "schema":ADMISSION_SCHEMA,"roster":fit,"publication_authorized":false
        }),
    )?;
    checked_admission(&admission)?;
    n.run(
        "/usr/bin/systemd-run",
        &[
            "--quiet",
            "--no-block",
            "--service-type=exec",
            &format!("--unit={UNIT}"),
            "--property=MemoryMax=8G",
            "--property=MemorySwapMax=0",
            "--property=AllowedCPUs=18-19",
            "--property=KillMode=control-group",
            "--property=Restart=no",
            "--property=RuntimeMaxSec=9000",
            "--property=LimitFSIZE=16M",
            "--property=LimitCORE=0",
            "--property=ProtectSystem=strict",
            "--property=ProtectHome=read-only",
            "--property=ProtectControlGroups=yes",
            "--property=NoNewPrivileges=yes",
            "--property=PrivateNetwork=yes",
            "--property=UMask=0077",
            &format!("--property=ReadWritePaths={STATE}"),
            "--setenv=RUST_MIN_STACK=67108864",
            "--",
            IMAGE,
            VERIFY,
            &admission.sha256,
        ],
    )?;
    for _ in 0..50 {
        let owner = n.show_fields(UNIT, "Id,ActiveState,InvocationID,MainPID")?;
        if owner["ActiveState"] == "active"
            && owner["MainPID"].as_str().is_some_and(|pid| pid != "0")
        {
            let actual = owner_for(n, &admission)?;
            return save_json(
                state,
                "launch.json",
                &json!({
                    "schema":LAUNCH_SCHEMA,"admission":admission,"owner":actual.owner,
                    "process_start_ticks":actual.ticks,"publication_authorized":false
                }),
            );
        }
        ensure!(
            owner["ActiveState"] != "failed",
            "epoch 227 verifier failed at startup"
        );
        std::thread::sleep(std::time::Duration::from_millis(150));
    }
    bail!("epoch 227 verifier did not return a live invocation");
}

pub(in super::super::super) fn execute(sha: &str) -> Result<Value> {
    ensure!(
        unsafe { libc::geteuid() } == 0 && std::env::current_exe()? == Path::new(IMAGE),
        "foreign epoch 227 next verifier image"
    );
    let state = Path::new(STATE);
    let admission = Bound::new(state.join("admission.json"), sha);
    let scope = checked_admission(&admission)?;
    let invocation = std::env::var("INVOCATION_ID")?;
    ensure!(
        hex(&invocation, 32)
            && fs::read_to_string("/proc/self/cgroup")?.trim()
                == format!("0::/system.slice/{UNIT}"),
        "epoch 227 next verification is outside its admitted cgroup"
    );
    let launch_file = state.join("launch.json");
    let deadline = std::time::Instant::now() + std::time::Duration::from_secs(12);
    while !launch_file.is_file() {
        ensure!(
            std::time::Instant::now() < deadline,
            "awaiting epoch 227 verification launch"
        );
        std::thread::sleep(std::time::Duration::from_millis(100));
    }
    let launch = Bound::new(&launch_file, hash(&launch_file)?);
    let owner = launch.sealed()?;
    ensure!(
        owner["schema"] == LAUNCH_SCHEMA
            && owner["admission"] == json!(admission)
            && owner["owner"]["InvocationID"] == invocation
            && owner["owner"]["MainPID"] == std::process::id().to_string(),
        "epoch 227 next verification launch changed"
    );
    let archive = binding(&scope["archive"])?;
    let terminal = binding(&scope["terminal"])?;
    ensure!(
        archive_identity(&archive)? == scope["archive_identity"],
        "epoch 227 archive changed"
    );
    let full = if RETRY_PREPARATION_SHA.is_some() {
        let full = binding(&scope["retained_full_poh"])?;
        ensure!(
            full.path == Path::new(ORIGINAL_STATE).join("full-poh.log"),
            "foreign retained epoch 227 full PoH"
        );
        full
    } else {
        step(
            state,
            "full-poh.log",
            &binding(&scope["reader"])?,
            &[
                archive.path.to_str().context("archive path")?,
                "--full",
                "--anchor",
                &(FIRST_ARCHIVE - 1).to_string(),
                ANCHOR,
                "--expected-terminal",
                &NEXT.last.to_string(),
                NEXT.blockhash,
                "--threads",
                "2",
            ],
        )?
    };
    let log = String::from_utf8(full.bytes(true)?)?;
    ensure!(
        log.lines()
            .any(|line| line.trim() == "slot frames visited: 47,186")
            && log
                .lines()
                .any(|line| line.trim().starts_with("PoH recompute: ")
                    && line.ends_with(" OK, 0 mismatched"))
            && log.contains(&format!(
                "CANONICAL TERMINAL OK: expected slot={} blockhash={}",
                NEXT.last, NEXT.blockhash
            )),
        "epoch 227 full PoH did not certify all slots through 98,111,185"
    );
    let overlap = step(
        state,
        "overlap.json",
        &binding(&scope["comparator"])?,
        &["compare-227-98111185-retained-overlap", &terminal.sha256],
    )?;
    let result = overlap.sealed()?;
    ensure!(
        result["schema"] == "foundation-epoch227-98111185-retained-overlap-v1"
            && result["positions"] == SHARED
            && result["successor_terminal"] == json!(terminal)
            && result["successor_archive"] == json!(archive)
            && result["successor_invocation"] == REPLAY
            && result["publication_authorized"] == false
            && archive_identity(&archive)? == scope["archive_identity"],
        "epoch 227 normalized overlap does not bind the admitted checkpoint"
    );
    terminal.sealed()?;
    Ok(json!(save_json(
        state,
        "verification.json",
        &json!({
            "schema":"foundation-epoch227-98111185-private-full-and-overlap-v1",
            "epoch":227,"verification_invocation":invocation,"replay_invocation":REPLAY,
            "launch":launch,"terminal":terminal,"archive":archive,"slots":[FIRST_ARCHIVE,NEXT.last],
            "positions":POSITIONS,"overlap_positions":SHARED,"full_poh":full,"normalized_overlap":overlap,
            "terminal_blockhash":NEXT.blockhash,"publication_authorized":false
        })
    )?))
}
