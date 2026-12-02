//! Verify the complete repaired checkpoint and its retained prefix after drain.
use super::*;
use std::{io::Write, os::unix::fs::DirBuilderExt};

pub(in super::super) mod next;

pub(in super::super) const UNIT: &str = "foundation-227-repair-checkpoint-verification-v1.service";
pub(in super::super) const CPUS: &str = "18-19";
pub(in super::super) const EXCLUSIVE: &str = "18-19,82-83";
pub(in super::super) const RAM: u64 = 4 << 30;
pub(in super::super) const DISK: u64 = 64 << 20;
pub(in super::super) const SCHEMA: &str =
    "foundation-epoch227-repair-checkpoint-verification-roster-v1";
pub(in super::super) const QUOTE: &str = "epoch227_repair_verification_quote";
pub(in super::super) const DISPATCH: &str = "--verify227-repair-event";
pub(in super::super) const VERIFY: &str = "--verify227-repair-run";
pub(in super::super) const PENDING: &str = "--verify227-repair-check-pending";

const STATE: &str =
    "/var/lib/jetstreamer/horizon227-checkpoint-98103492-repair-private-verification-v1";
const ORIGINAL_IMAGE: &str = "/var/lib/jetstreamer/horizon227-repair-verification-tools-v1/horizon-native262-foundation-roster";
const ORIGINAL_COMPARE: &str =
    "/var/lib/jetstreamer/horizon227-repair-verification-tools-v1/horizon266-overlap-compare";
const RETRY_COMPARE_SHA: Option<&str> = option_env!("JETSTREAMER_EPOCH227_BOUNDARY_COMPARE_SHA256");
const IMAGE: &str = if RETRY_COMPARE_SHA.is_some() {
    "/var/lib/jetstreamer/horizon227-repair-verification-retry-tools-v1/horizon-native262-foundation-roster"
} else {
    ORIGINAL_IMAGE
};
const RETRY_COMPARE: &str =
    "/var/lib/jetstreamer/horizon227-98064000-overlap-compare-tools-v1/horizon266-overlap-compare";
const FAILED_VERIFICATION: &str = "/var/lib/jetstreamer/horizon227-checkpoint-98103492-repair-private-verification-v1-overlap-failure-655024cd0ec84b579bef1de937bb0461";
const FAILED_COMPARISON_SHA: &str =
    "bf0774f3d042fdac7b8933a1468f78be3dae3e1c627b195320a74bbeff840210";
const FIRST_SLOT_DIAGNOSTIC_SHA: &str =
    "33bc6ac6730debce17abbbd17f0fb115fb6b1c1d23b275c7b2f363c100e45355";
const TRIGGER: &str = "epoch227-98103492-repair-verification-after-drain-v1.path";
const LAUNCH_SHA: &str = "ed93f2f3083cae50d0d4f5328f96189d393e17b3f9843f0ed3d0647bb95006c1";
const REPLAY: &str = "488789e733f24e8483d59219a5a49d9a";
const ANCHOR: &str = "FwjV7At7SUUpNynvxka4otenHTc9jKY91z8pLdeuv5Z1";
const POSITIONS: u64 = REPAIR.last - FIRST_ARCHIVE + 1;
const SHARED: u64 = PREDECESSOR.last - FIRST_ARCHIVE + 1;
const READER: (&str, &str) = (
    "/var/lib/jetstreamer/horizon-public-images-foundation-226-ab7cf5af-v1/verify_archive",
    "90219d1039c9ece9d9ac04ba3b611f6719bb41ce66e676e0ca3a56c19e6f5230",
);
const PRIOR: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-checkpoint-98095759-private-verification-v1/verification.json",
    "735776c546139c0d0dbd068cb89a11a0f1a232a27d5836e82fce7262564bd566",
);

fn installed(path: &str) -> Result<Bound> {
    let file = Bound::new(path, hash(Path::new(path))?);
    file.artifact()?;
    Ok(file)
}

fn launch_ref() -> Bound {
    Bound::new(Path::new(REPAIR.state).join("launch.json"), LAUNCH_SHA)
}

fn tools() -> Result<(Bound, Bound, Bound)> {
    let image = installed(IMAGE)?;
    ensure!(
        std::env::current_exe()? == image.path,
        "foreign verifier image"
    );
    let compare = match RETRY_COMPARE_SHA {
        Some(sha) => Bound::new(RETRY_COMPARE, sha),
        None => Bound::new(
            ORIGINAL_COMPARE,
            "ed45a9f52e9e6e8ec6caabbbff96e84b854bd60da157e10896a43270aa2b1733",
        ),
    };
    compare.artifact()?;
    let reader = Bound::new(READER.0, READER.1);
    reader.artifact()?;
    let prior = Bound::new(PRIOR.0, PRIOR.1).sealed()?;
    ensure!(
        prior["positions"] == SHARED
            && prior["full_poh_verified"] == true
            && prior["terminal_blockhash"] == PREDECESSOR.blockhash
            && prior["publication_authorized"] == false,
        "epoch 227 prefix qualification differs"
    );
    Ok((image, reader, compare))
}

fn retained_poh() -> Result<Bound> {
    let failed = Path::new(FAILED_VERIFICATION);
    let receipt = Bound::new(
        failed.join("normalized-mismatch.json"),
        FAILED_COMPARISON_SHA,
    )
    .sealed()?;
    ensure!(
        receipt["schema"] == "foundation-epoch227-98103492-overlap-failure-v1"
            && receipt["failed_slot"] == FIRST_ARCHIVE
            && receipt["exited"] == true
            && receipt["overlap_verified"] == false
            && receipt["successor_launched"] == false,
        "original epoch 227 verifier failure differs"
    );
    let original = binding(&receipt["full_poh"])?;
    ensure!(
        original.path == Path::new(STATE).join("full-poh.log"),
        "foreign original PoH log"
    );
    let poh = Bound::new(failed.join("full-poh.log"), original.sha256);
    poh.artifact()?;
    Ok(poh)
}

pub(in super::super) fn check_pending(n: &mut Native) -> Result<Value> {
    tools()?;
    absent(&Path::new(REPAIR.state).join("terminal.json"))?;
    absent(Path::new(STATE))?;
    let launch = registration(&REPAIR, &launch_ref())?;
    let owner = n.show_fields(REPAIR.unit, OWNER_FIELDS)?;
    live::finite_owner(&owner, REPAIR.unit, REPLAY, PRODUCER_MEMORY)?;
    ensure!(
        launch["invocation_id"] == REPLAY
            && owner["MainPID"] == num(&launch, "main_pid")?.to_string(),
        "repair replay owner differs"
    );
    Ok(
        json!({"wait_for":Path::new(REPAIR.state).join("terminal.json"),
              "positions":POSITIONS,"shared_positions":SHARED,"admission_issued":false}),
    )
}

pub(in super::super) fn prepare(n: &mut Native) -> Result<Value> {
    let terminal_ref = state_binding(&REPAIR, "terminal.json")?;
    let terminal = terminal_ref.sealed()?;
    let launch_ref = launch_ref();
    let launch = registration(&REPAIR, &launch_ref)?;
    ensure!(
        launch["invocation_id"] == REPLAY
            && check_terminal(&REPAIR, &terminal, &launch, &launch_ref)? == 0
            && terminal["terminal_checkpoint_verified"] == true,
        "epoch 227 repair needs a successful, verified checkpoint"
    );
    require_guard_drained(n, &REPAIR)?;
    for unit in [REPAIR.unit, REPAIR.controller, UNIT] {
        let owner = n.show_fields(unit, "Id,ActiveState,InvocationID,ControlGroup,MainPID,Job")?;
        ensure!(
            drained(&owner, unit)
                && (unit != REPAIR.unit
                    || owner["InvocationID"] == ""
                    || owner["InvocationID"] == REPLAY),
            "epoch 227 verification conflicts with {unit}"
        );
    }
    let (_, reader, compare) = tools()?;
    let archive = binding(&terminal["private_output"])?;
    let stamp = archive_identity(&archive)?;
    let pid1 = binding(&terminal["pid1"])?;
    ensure!(
        pid1.path == Path::new(REPAIR.state).join("pid1.jsonl"),
        "foreign repair journal"
    );
    trusted_parents(&pid1.path)?;
    let events = n.run(
        "/usr/bin/journalctl",
        &[
            "-b",
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={}", REPAIR.unit),
            &format!("INVOCATION_ID={REPLAY}"),
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ],
    )?;
    let event: Value = serde_json::from_slice(&events).context("epoch 227 repair PID 1 success")?;
    ensure!(
        pid1.bytes(true)?
            .split(|byte| *byte == b'\n')
            .any(|line| serde_json::from_slice::<Value>(line).is_ok_and(|saved| saved == event)),
        "epoch 227 repair exit differs from preserved PID 1 evidence"
    );
    let mut scope = json!({
        "unit":UNIT,"replay_launch":launch_ref,"terminal":terminal_ref,"archive":archive,
        "archive_identity":stamp,"reader":reader,"comparator":compare,"positions":POSITIONS,
        "shared_positions":SHARED,"archive_copy_bytes":0,"publication_authorized":false
    });
    if RETRY_COMPARE_SHA.is_some() {
        scope["retained_full_poh"] = json!(retained_poh()?);
    }
    Ok(scope)
}

fn archive_identity(archive: &Bound) -> Result<Value> {
    let path = Path::new(REPAIR.run_root).join("output/epoch-227-through-98103492.jet");
    archive_identity_in(archive, &path, HOME_BYTES)
}

fn archive_identity_in(archive: &Bound, path: &Path, limit: u64) -> Result<Value> {
    let info = identity(path)?;
    let parent = fs::symlink_metadata(path.parent().context("archive parent")?)?;
    ensure!(
        archive.path == path
            && path.canonicalize()? == path
            && hex(&archive.sha256, 64)
            && parent.is_dir()
            && parent.uid() == 0
            && parent.mode() & 0o222 == 0
            && info.3 == 0
            && info.4 & 0o222 == 0
            && info.5 == 1
            && (1..=limit).contains(&info.2),
        "epoch 227 repair archive is outside sealed local custody"
    );
    Ok(json!({"device":info.0,"inode":info.1,"length":info.2,
              "mtime":info.6,"mtime_ns":info.7,"ctime":info.8,"ctime_ns":info.9}))
}

pub(super) fn completed_predecessor(expected_replay: &Bound) -> Result<Bound> {
    ensure!(*expected_replay == launch_ref(), "epoch 227 predecessor invocation changed");
    let terminal_ref = state_binding(&REPAIR, "terminal.json")?;
    let terminal = terminal_ref.sealed()?;
    let replay = registration(&REPAIR, expected_replay)?;
    ensure!(
        check_terminal(&REPAIR, &terminal, &replay, expected_replay)? == 0
            && terminal["terminal_checkpoint_verified"] == true,
        "epoch 227 predecessor did not reach the verified checkpoint"
    );
    let state = Path::new(STATE);
    let path = state.join("verification.json");
    let reference = Bound::new(&path, hash(&path)?);
    let proof = reference.sealed()?;
    let launched_ref = binding(&proof["launch"])?;
    ensure!(launched_ref.path == state.join("launch.json"), "foreign epoch 227 verifier launch");
    let launched = launched_ref.sealed()?;
    let scope = checked_admission(&binding(&launched["admission"])?)?;
    let archive = binding(&terminal["private_output"])?;
    ensure!(
        proof["schema"] == "foundation-epoch227-98103492-repair-private-full-and-overlap-v1"
            && proof["replay_invocation"] == REPLAY
            && proof["verification_invocation"] == launched["owner"]["InvocationID"]
            && launched["owner"]["Id"] == UNIT
            && proof["positions"] == POSITIONS
            && proof["overlap_positions"] == SHARED
            && proof["slots"] == json!([FIRST_ARCHIVE, REPAIR.last])
            && proof["terminal"] == json!(terminal_ref)
            && proof["archive"] == json!(archive)
            && proof["terminal_blockhash"] == REPAIR.blockhash
            && proof["publication_authorized"] == false
            && scope["terminal"] == json!(terminal_ref)
            && scope["archive"] == json!(archive)
            && scope["archive_identity"] == archive_identity(&archive)?,
        "epoch 227 full PoH and overlap proof does not match the retained predecessor"
    );
    let poh = binding(&proof["full_poh"])?;
    let overlap = binding(&proof["normalized_overlap"])?;
    ensure!(poh.path == state.join("full-poh.log") && overlap.path == state.join("overlap.json"),
        "foreign epoch 227 verification transcripts");
    poh.artifact()?;
    overlap.artifact()?;
    Ok(reference)
}

pub(in super::super) fn require_completed(n: &mut Native, reference: &Bound) -> Result<()> {
    ensure!(*reference == completed_predecessor(&launch_ref())?, "epoch 227 verification changed");
    let verified = reference.sealed()?;
    let iid = text(&verified, "verification_invocation")?;
    ensure!(hex(iid, 32), "invalid epoch 227 verification invocation");
    require_guard_drained(n, &REPAIR)?;
    for unit in [UNIT, REPAIR.unit, REPAIR.controller] {
        let owner = n.show_fields(unit, "Id,ActiveState,InvocationID,MainPID,ControlGroup,Job")?;
        ensure!(drained(&owner, unit), "epoch 227 predecessor still owns {unit}");
    }
    let journal = n.run(
        "/usr/bin/journalctl",
        &[
            "-b", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
            &format!("UNIT={UNIT}"), &format!("INVOCATION_ID={iid}"),
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ],
    )?;
    let event: Value = serde_json::from_slice(&journal).context("epoch 227 verifier PID 1 success")?;
    ensure!(event["INVOCATION_ID"] == iid && event["UNIT"] == UNIT, "foreign epoch 227 verifier terminal");
    Ok(())
}

fn checked_admission(reference: &Bound) -> Result<Value> {
    ensure!(
        reference.path == Path::new(STATE).join("admission.json"),
        "foreign verifier plan"
    );
    let admission = reference.sealed()?;
    let fit = binding(&admission["roster"])?.sealed()?;
    let scope = &fit[QUOTE];
    ensure!(
        admission["schema"] == "foundation-epoch227-repair-verification-admission-v1"
            && admission["publication_authorized"] == false
            && fit["schema"] == SCHEMA
            && fit["capacity"]["fits"] == true
            && fit["capacity"]["cpus"] == "18 19"
            && fit["capacity"]["candidate_total_memory_bytes"] == RAM
            && fit["capacity"]["candidate_disk_bytes"] == DISK
            && scope["unit"] == UNIT
            && scope["publication_authorized"] == false
            && scope["replay_launch"] == json!(launch_ref())
            && scope["positions"] == POSITIONS
            && scope["shared_positions"] == SHARED,
        "epoch 227 verification plan is outside the admitted scope"
    );
    Ok(scope.clone())
}

fn owner_for(n: &mut Native, admission: &Bound) -> Result<AuxiliaryOwner> {
    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let iid = text(&owner, "InvocationID")?.to_owned();
    let memory = live::finite_owner(&owner, UNIT, &iid, RAM)?;
    let pid: u64 = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let expected = [IMAGE, VERIFY, &admission.sha256].join("\0") + "\0";
    ensure!(
        owner["AllowedCPUs"] == CPUS
            && fs::read_link(proc.join("exe"))? == Path::new(IMAGE)
            && fs::read(proc.join("cmdline"))? == expected.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 227 verifier owner or command changed"
    );
    Ok(AuxiliaryOwner {
        launch: admission.clone(),
        owner,
        memory,
        ticks,
    })
}

pub(in super::super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let path = Path::new(STATE).join("admission.json");
    let admission = Bound::new(&path, hash(&path)?);
    checked_admission(&admission)?;
    let registered = Path::new(STATE).join("launch.json");
    let launch = Bound::new(&registered, hash(&registered)?);
    let proof = launch.sealed()?;
    let mut active = owner_for(n, &admission)?;
    ensure!(
        proof["schema"] == "foundation-epoch227-repair-verification-launch-v1"
            && proof["admission"] == json!(admission)
            && proof["process_start_ticks"] == active.ticks,
        "epoch 227 verifier launch receipt differs"
    );
    live::same_owner(&proof["owner"], &active.owner)?;
    active.launch = launch;
    Ok(active)
}

pub(in super::super) fn dispatch(n: &mut Native, fit: &Bound) -> Result<Bound> {
    let state = Path::new(STATE);
    let roster = fit.sealed()?;
    ensure!(
        roster["schema"] == SCHEMA
            && roster["capacity"]["fits"] == true
            && latest_completion()? == binding(&roster["completion"])?,
        "epoch 227 verification lacks a fresh complete fit"
    );
    ensure!(
        &prepare(n)? == &roster[QUOTE],
        "epoch 227 checkpoint changed after fit"
    );
    if RETRY_COMPARE_SHA.is_none() {
        let path = n.show_fields(TRIGGER, "ActiveState")?;
        ensure!(
            path["ActiveState"] == "active",
            "epoch 227 verification trigger changed"
        );
        n.run("/usr/bin/systemctl", &["stop", TRIGGER])?;
    }
    fs::DirBuilder::new().mode(0o700).create(state)?;
    let admission = save_json(
        state,
        "admission.json",
        &json!({
            "schema":"foundation-epoch227-repair-verification-admission-v1",
            "roster":fit,"publication_authorized":false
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
            "--property=MemoryMax=4G",
            "--property=MemorySwapMax=0",
            "--property=AllowedCPUs=18-19",
            "--property=KillMode=control-group",
            "--property=Restart=no",
            if RETRY_COMPARE_SHA.is_some() {
                "--property=RuntimeMaxSec=9000"
            } else {
                "--property=RuntimeMaxSec=6000"
            },
            "--property=LimitFSIZE=16M",
            "--property=LimitCORE=0",
            "--property=ProtectSystem=strict",
            "--property=ProtectHome=read-only",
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
    for _ in 0..30 {
        let owner = n.show_fields(UNIT, "ActiveState,Job")?;
        if owner["ActiveState"] == "active" && owner["Job"] == "" {
            let actual = owner_for(n, &admission)?;
            return save_json(
                state,
                "launch.json",
                &json!({
                    "schema":"foundation-epoch227-repair-verification-launch-v1",
                    "admission":admission,"owner":actual.owner,"process_start_ticks":actual.ticks,
                    "publication_authorized":false
                }),
            );
        }
        ensure!(
            owner["ActiveState"] != "failed",
            "private verification failed at startup"
        );
        std::thread::sleep(std::time::Duration::from_millis(150));
    }
    bail!("private verification did not return an invocation");
}

fn step(root: &Path, leaf: &str, image: &Bound, args: &[&str]) -> Result<Bound> {
    image.artifact()?;
    let path = root.join(leaf);
    let file = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .open(&path)?;
    let launch = Command::new(&image.path)
        .args(args)
        .stdin(Stdio::null())
        .stdout(file.try_clone()?)
        .stderr(Stdio::inherit())
        .status();
    file.sync_all()?;
    file.set_permissions(fs::Permissions::from_mode(0o400))?;
    ensure!(
        launch?.success(),
        "epoch 227 verification step failed: {leaf}"
    );
    Ok(Bound::new(&path, hash(&path)?))
}

pub(in super::super) fn execute(sha: &str) -> Result<Value> {
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "private verification needs root"
    );
    let state = Path::new(STATE);
    let reference = Bound::new(state.join("admission.json"), sha);
    let scope = checked_admission(&reference)?;
    let (image, reader, compare) = tools()?;
    let invocation = std::env::var("INVOCATION_ID")?;
    let actual_cgroup = fs::read_to_string("/proc/self/cgroup")?;
    ensure!(
        hex(&invocation, 32)
            && actual_cgroup.trim() == format!("0::/system.slice/{UNIT}")
            && scope["reader"] == json!(reader)
            && scope["comparator"] == json!(compare),
        "private verifier is outside its authenticated systemd scope"
    );
    let launch = state.join("launch.json");
    let deadline = std::time::Instant::now() + std::time::Duration::from_secs(12);
    while !launch.is_file() {
        ensure!(
            std::time::Instant::now() < deadline,
            "awaiting native verifier launch proof"
        );
        std::thread::sleep(std::time::Duration::from_millis(100));
    }
    let launched = Bound::new(&launch, hash(&launch)?);
    let record = launched.sealed()?;
    ensure!(
        record["owner"]["InvocationID"] == invocation
            && record["owner"]["MainPID"] == std::process::id().to_string()
            && record["admission"] == json!(reference),
        "private verifier launch identity does not match this process"
    );
    let archive = binding(&scope["archive"])?;
    let terminal = binding(&scope["terminal"])?;
    ensure!(
        archive_identity(&archive)? == scope["archive_identity"],
        "verified archive changed"
    );
    let poh = if RETRY_COMPARE_SHA.is_some() {
        let prior = retained_poh()?;
        ensure!(
            scope["retained_full_poh"] == json!(prior),
            "retained PoH proof changed"
        );
        let path = state.join("full-poh.log");
        let mut file = OpenOptions::new()
            .write(true)
            .create_new(true)
            .mode(0o600)
            .open(&path)?;
        file.write_all(&prior.bytes(true)?)?;
        file.sync_all()?;
        file.set_permissions(fs::Permissions::from_mode(0o400))?;
        Bound::new(path, prior.sha256)
    } else {
        step(
            state,
            "full-poh.log",
            &reader,
            &[
                archive.path.to_str().context("archive path")?,
                "--full",
                "--anchor",
                &(FIRST_ARCHIVE - 1).to_string(),
                ANCHOR,
                "--expected-terminal",
                &REPAIR.last.to_string(),
                REPAIR.blockhash,
                "--threads",
                "1",
            ],
        )?
    };
    let log = String::from_utf8(poh.bytes(true)?)?;
    ensure!(
        log.lines()
            .any(|line| line.trim() == "slot frames visited: 39,493")
            && log
                .lines()
                .any(|line| line.trim().starts_with("PoH recompute: ")
                    && line.ends_with(" OK, 0 mismatched"))
            && log.contains(&format!(
                "CANONICAL TERMINAL OK: expected slot={} blockhash={}",
                REPAIR.last, REPAIR.blockhash
            )),
        "epoch 227 full PoH did not prove the complete repaired window"
    );
    let overlap = step(
        state,
        "overlap.json",
        &compare,
        &[
            if RETRY_COMPARE_SHA.is_some() {
                "compare-227-repair-boundary-overlap"
            } else {
                "compare-227-repair-retained-overlap"
            },
            PRIOR.1,
            &terminal.sha256,
        ],
    )?;
    let normalized = overlap.sealed()?;
    if RETRY_COMPARE_SHA.is_some() {
        let history = &normalized["boundary_account_histories"];
        ensure!(
            history["slot"] == FIRST_ARCHIVE
                && history["diagnostic"]["sha256"] == FIRST_SLOT_DIAGNOSTIC_SHA
                && history["retained_order_preserved_for_assembly"] == true
                && history["sha256"]
                    .as_str()
                    .is_some_and(|value| hex(value, 64)),
            "corrected epoch 227 overlap lacks its exact boundary proof"
        );
    }
    ensure!(
        normalized["schema"] == "foundation-epoch227-98103492-repair-retained-overlap-v1"
            && normalized["positions"] == SHARED
            && normalized["successor_terminal"] == json!(terminal)
            && normalized["successor_archive"] == json!(archive)
            && normalized["successor_invocation"] == REPLAY
            && normalized["publication_authorized"] == false
            && archive_identity(&archive)? == scope["archive_identity"],
        "epoch 227 verified overlap does not match the admitted repaired replay"
    );
    terminal.sealed()?;
    Ok(json!(save_json(
        state,
        "verification.json",
        &json!({
            "schema":"foundation-epoch227-98103492-repair-private-full-and-overlap-v1",
            "epoch":227,"verification_invocation":invocation,"replay_invocation":REPLAY,
            "image":image,"launch":launched,"terminal":terminal,"archive":archive,
            "slots":[FIRST_ARCHIVE,REPAIR.last],"positions":POSITIONS,"overlap_positions":SHARED,
            "full_poh":poh,"normalized_overlap":overlap,"terminal_blockhash":REPAIR.blockhash,
            "publication_authorized":false
        })
    )?))
}
