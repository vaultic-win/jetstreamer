//! Release the exact epoch 263 restore after fresh fleet admission and its first real guard.
use super::*;
use std::os::unix::fs::DirBuilderExt;
mod terminal;

const TIMER: &str = "horizon-native263-protective-v1.timer";
const TOKEN_ROOT: &str = "/var/lib/jetstreamer/horizon-native263-startup-tokens";
const HARNESS_SHA: &str = "873f6affe18ae1c598a416ef91115d357f6a61e9a971ad96af511b1d87571d63";
const GUARD_SHA: &str = "ecf93519e776ebef5d0e99919f0d805ef42e3ecd82fc1eb5473a6fb4351baedb";
const GUARD: &str = "/var/lib/jetstreamer/horizon263-native-input-cold-v1/horizon263-native-guard";
const GENESIS_SHA: &str = "133f7eaefcd59466f3b291aadd1b0d3522432072cf5b539445218c6c125ea945";
const WORKER: &str = "/var/lib/jetstreamer/horizon-supported235-shrink-debt-e3f15eb2-v1/jetstreamer-historical-worker-v1-7-15";
const WORKER_SHA: &str = "c3b2c33420bcf6b6809d7f0b43309e7d57d2791a88e2d4074d21d4f636c521e4";
const SCRATCH: u64 = ROOT_CAP;
const EXPECTED_FILESYSTEM: &str = FILESYSTEM;
const CADENCE_TIMER: &str = "foundation-publication-cadence-v222.timer";
const RESTORE_SECONDS: u64 = 1200;

struct RestoreRelease {
    first_guard: Bound,
    source: Bound,
    until: u64,
}

fn published_source() -> Result<Bound> {
    let reference = Bound::new(
        std::env::var("HORIZON263_SOURCE_PUBLICATION")?,
        std::env::var("HORIZON263_SOURCE_PUBLICATION_SHA256")?,
    );
    let value = reference.sealed()?;
    let executable = binding(&value["controller"])?;
    executable.artifact()?;
    ensure!(
        value["schema"] == "foundation-epoch263-merged-restore-source-v1"
            && value["branch"] == "refs/heads/account-updates"
            && hex(text(&value, "source_commit")?, 40)
            && hex(text(&value, "verified_remote_commit")?, 40)
            && value["remote_contains_source"] == true
            && num(&value, "compiled_source_count")? > 0
            && executable.path == fs::canonicalize("/proc/self/exe")?
            && value["harness"] == json!(Bound::new(HARNESS, HARNESS_SHA))
            && value["guard"] == json!(Bound::new(GUARD, GUARD_SHA))
            && value["publication_authorized"] == false,
        "epoch 263 merged source evidence differs from the executable"
    );
    Ok(reference)
}

fn accepted_first_fire() -> Result<Bound> {
    let reference = Bound::new(
        "/var/lib/jetstreamer/horizon262-foundation-roster-263-first-fire-v492-v4/first-fire.json",
        "d03fe8d3481aadcbccdb433af433b22322b0cc4962cfeb49d50b517e823b6b47",
    );
    let proof = reference.sealed()?;
    let prior = binding(&proof["held_fit"])?.sealed()?;
    let startup = binding(&proof["startup_plan"])?.sealed()?;
    ensure!(
        proof["schema"] == "foundation-epoch263-first-guard-qualification-v1"
            && proof["epoch"] == 263
            && proof["units_drained"] == true
            && proof["token_issued"] == false
            && proof["worker_started"] == false
            && prior["capacity"]["fits"] == true
            && prior["candidate_held"] == true
            && startup["harness"] == json!(Bound::new(HARNESS, HARNESS_SHA))
            && startup["guard"] == json!(Bound::new(GUARD, GUARD_SHA)),
        "epoch 263 first-guard qualification changed"
    );
    Ok(reference)
}

fn restore_deadline(n: &mut Native) -> Result<u64> {
    let next = crate::peer_window::deadline(n, CADENCE_TIMER)?;
    let usable = next
        .checked_sub(30_000_000)
        .context("fleet timer deadline")?;
    ensure!(
        usable >= capacity::add(mono()?, (RESTORE_SECONDS + 60) * 1_000_000)?,
        "epoch 263 restore requires its measured window after the next accepted fleet cycle"
    );
    Ok(usable)
}

mod first_guard {
    include!("../../../../../native265-launch/src/first_guard.rs");
}

fn untouched(n: &mut Native) -> Result<()> {
    for unit in [UNIT, GUARD_UNIT, TIMER] {
        let state = n.show_fields(unit, "Id,LoadState,ActiveState,Job")?;
        ensure!(
            state["LoadState"] == "not-found"
                && state["ActiveState"] == "inactive"
                && state["Job"] == "",
            "epoch 263 qualification unit already exists: {unit}"
        );
    }
    Ok(())
}

fn read_only_directory(path: &Path) -> Result<()> {
    if !path.try_exists()? {
        fs::DirBuilder::new().mode(0o700).create(path)?;
        fs::set_permissions(path, fs::Permissions::from_mode(0o755))?;
    }
    let meta = fs::symlink_metadata(path)?;
    ensure!(
        path.canonicalize()? == path
            && meta.is_dir()
            && meta.uid() == 0
            && meta.mode() & 0o7777 == 0o755,
        "unsafe native token directory"
    );
    Ok(())
}

fn capture(
    n: &mut Native,
    controller: Controller<'_>,
    fit: &Value,
    fit_ref: &Bound,
    preflight: &Bound,
    restore: Option<RestoreRelease>,
) -> Result<Value> {
    let guard = Bound::new(GUARD, GUARD_SHA);
    let harness = Bound::new(HARNESS, HARNESS_SHA);
    let static_scope = preflight.sealed()?;
    let inputs = binding(&static_scope["input_packet"])?;
    ensure!(
        static_scope["guard"] == json!(guard) && static_scope["harness"] == json!(harness),
        "epoch 263 sealed restore images changed"
    );

    let scratch = &fit["capacity"]["candidate_mount"];
    let floor = crate::native262::startup_guard_floor(
        num(&fit["capacity"], "protected_existing_disk_bytes")?,
        num(&fit["capacity"], "available_disk_bytes")?,
    )?;
    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?;
    let boot = boot.trim();
    let package = format!("{}-{}", std::process::id(), mono()?);
    let admission_dir = PathBuf::from(format!(
        "{FILESYSTEM}/horizon-native263-admission-{package}"
    ));
    let startup_dir = PathBuf::from(format!(
        "{FILESYSTEM}/horizon-native263-startup-plan-{package}"
    ));
    let guard_dir = PathBuf::from(format!(
        "{FILESYSTEM}/horizon-native263-guard-binding-{package}"
    ));
    read_only_directory(Path::new(TOKEN_ROOT))?;
    let wall = now()?;
    let issued = mono()?;
    let expires = capacity::add(issued, 60_000_000)?;
    n.deadline = Some(n.deadline.context("controller deadline")?.min(expires));
    let operation = if restore.is_some() {
        "native-cold"
    } else {
        "first-fire-qualification"
    };
    let mut admission = json!({"schema":"horizon-native263-current-fleet-admission-v1",
        "epoch":263,"mode":"native-cold","operation":operation,
        "unit":UNIT,"guard_unit":GUARD_UNIT,"admitted":true,"fit":fit_ref,
        "maximum_memory_bytes":PRODUCER_MEMORY,"candidate_incremental_peak_bytes":RECEIPT_DISK,
        "protected_existing_floor_bytes":floor,"boot_id":boot,"harness":harness,"guard":guard,
        "disk_filesystem":FILESYSTEM,"disk_device":fit["filesystem_device"],"tmpfs":scratch,
        "worker":Bound::new(WORKER,WORKER_SHA),"input_packet":inputs,
        "source_publication":restore.as_ref().map_or(preflight, |value| &value.source),"observer":fit["observer"],"fleet":fit["fleet"],
        "issued_unix_seconds":wall,"expires_unix_seconds":wall+60,
        "first_guard_qualification":restore.as_ref().map(|value| &value.first_guard)});
    deny_authority(&mut admission);
    let admission = save_json(&n.root, "admission.json", &admission)?;
    n.seal(&admission_dir, &[("admission.json", admission.clone())])?;
    let admission = Bound::new(admission_dir.join("admission.json"), admission.sha256);
    let plan = json!({"schema":"horizon-native263-startup-plan-v1","epoch":263,
        "operation":operation,"unit":UNIT,"guard_unit":GUARD_UNIT,
        "worker_root":ROOT,"bootstrap_slot":BOOTSTRAP_263_SLOT,
        "snapshot_sha256":static_scope["inputs"]["snapshot_sha256"],"worker":Bound::new(WORKER,WORKER_SHA),
        "genesis_sha256":GENESIS_SHA,"input_packet":inputs,"maximum_root_physical_bytes":ROOT_CAP,
        "maximum_memory_bytes":PRODUCER_MEMORY,"token_root":TOKEN_ROOT,"boot_id":boot,
        "harness":harness,"guard":guard,"admission":admission,"minimum_free_bytes":floor,
        "issued_monotonic_us":issued,"expires_monotonic_us":expires});
    let pr = save_json(&n.root, "startup-plan.json", &plan)?;
    n.seal(&startup_dir, &[("plan.json", pr.clone())])?;
    let pr = Bound::new(startup_dir.join("plan.json"), pr.sha256);

    n.run(
        "/usr/bin/systemd-run",
        &[
            "--quiet",
            &format!("--unit={UNIT}"),
            "--property=Type=exec",
            "--property=User=ubuntu",
            "--property=Group=ubuntu",
            "--property=Restart=no",
            "--property=KillMode=control-group",
            "--property=Delegate=no",
            "--property=AllowedCPUs=32-39",
            "--property=CPUQuota=800%",
            "--property=TasksMax=512",
            "--property=MemoryHigh=100000000000",
            &format!("--property=MemoryMax={PRODUCER_MEMORY}"),
            "--property=MemorySwapMax=0",
            &format!(
                "--property=RuntimeMaxSec={}",
                if restore.is_some() {
                    RESTORE_SECONDS
                } else {
                    2700
                }
            ),
            "--property=TimeoutStopSec=30s",
            "--property=ProtectSystem=strict",
            "--property=ProtectHome=read-only",
            "--property=PrivateNetwork=yes",
            "--property=PrivateDevices=yes",
            "--property=ProtectControlGroups=yes",
            "--property=RestrictAddressFamilies=AF_UNIX",
            "--property=InaccessiblePaths=/tmp /var/tmp /dev/shm",
            "--property=OOMPolicy=kill",
            "--property=OOMScoreAdjust=1000",
            "--property=NoNewPrivileges=yes",
            "--property=CapabilityBoundingSet=",
            "--property=UMask=0077",
            &format!("--property=WorkingDirectory={ROOT}"),
            &format!("--property=ReadWritePaths={ROOT}"),
            "--setenv=RUST_MIN_STACK=134217728",
            "--setenv=SOLANA_RAYON_THREADS=8",
            "--setenv=JETSTREAMER_HISTORICAL_POH_THREADS=2",
            &format!(
                "--setenv=JETSTREAMER_EPOCH263_STARTUP_PLAN={}",
                pr.path.display()
            ),
            &format!(
                "--setenv=JETSTREAMER_EPOCH263_STARTUP_PLAN_SHA256={}",
                pr.sha256
            ),
            HARNESS,
        ],
    )?;
    let (held, start_ticks) = held_owner(n, true)?;
    let iid = text(&held, "InvocationID")?;
    let pid = text(&held, "MainPID")?.parse::<u64>()?;
    absent(&Path::new(TOKEN_ROOT).join(iid))?;
    let receipts = PathBuf::from(format!(
        "{FILESYSTEM}/horizon-native263-guard-receipts-{iid}"
    ));
    fs::DirBuilder::new().mode(0o700).create(&receipts)?;
    let guard_plan = json!({"schema":"jetstreamer-horizon-standalone-guard-plan-v1",
        "unit":UNIT,"invocation_id":iid,"filesystem":FILESYSTEM,"boot_id":boot,
        "main_start_ticks":start_ticks,"native_main":{"main_pid":pid,"executable":HARNESS,"sha256":HARNESS_SHA},
        "minimum_free_bytes":floor,"worker_root":ROOT,"maximum_root_physical_bytes":ROOT_CAP,
        "maximum_worker_vmas":3500000,"receipt_directory":receipts});
    let gp = save_json(&n.root, "guard-plan.json", &guard_plan)?;
    n.seal(&guard_dir, &[("guard-plan.json", gp.clone())])?;
    let gp = Bound::new(guard_dir.join("guard-plan.json"), gp.sha256);
    let gp_path = gp.path.to_str().context("guard plan path")?;
    n.run(
        GUARD,
        &[
            gp_path,
            "--plan-sha256",
            &gp.sha256,
            "--self-sha256",
            GUARD_SHA,
            "--validate-plan-only",
        ],
    )?;
    n.run(
        "/usr/bin/systemd-run",
        &[
            "--quiet",
            &format!("--unit={GUARD_UNIT}"),
            "--on-active=1s",
            "--timer-property=OnUnitInactiveSec=30s",
            "--timer-property=AccuracySec=1s",
            "--timer-property=RandomizedDelaySec=0",
            "--property=Type=oneshot",
            "--property=Restart=no",
            "--property=AllowedCPUs=96",
            "--property=CPUQuota=100%",
            "--property=TasksMax=64",
            &format!("--property=MemoryMax={GUARD_MEMORY}"),
            "--property=MemorySwapMax=0",
            "--property=TimeoutStartSec=30s",
            "--property=ProtectSystem=strict",
            "--property=ProtectHome=read-only",
            "--property=PrivateNetwork=yes",
            "--property=NoNewPrivileges=yes",
            "--property=UMask=0077",
            "--property=CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE",
            "--property=AmbientCapabilities=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE",
            &format!("--property=ReadWritePaths={}", receipts.display()),
            GUARD,
            gp_path,
            "--plan-sha256",
            &gp.sha256,
            "--self-sha256",
            GUARD_SHA,
        ],
    )?;

    let guard_fields = "Id,ActiveState,SubState,InvocationID,MainPID,ControlPID,Result,ExecMainStatus,AllowedCPUs,MemoryMax,MemorySwapMax,TriggeredBy";
    let completed = loop {
        let state = n.show_fields(GUARD_UNIT, guard_fields)?;
        ensure!(
            state["ActiveState"] != "failed",
            "epoch 263 first guard failed"
        );
        if state["ActiveState"] == "inactive"
            && state["SubState"] == "dead"
            && state["InvocationID"].as_str().is_some_and(|id| hex(id, 32))
        {
            ensure!(
                state["Result"] == "success"
                    && state["ExecMainStatus"] == "0"
                    && state["MainPID"] == "0"
                    && state["ControlPID"] == "0"
                    && state["AllowedCPUs"] == "96"
                    && state["MemoryMax"] == GUARD_MEMORY.to_string()
                    && state["MemorySwapMax"] == "0"
                    && state["TriggeredBy"] == TIMER,
                "epoch 263 guard completion differs from the measured guard envelope"
            );
            break state;
        }
        std::thread::sleep(Duration::from_millis(250));
    };
    let gid = text(&completed, "InvocationID")?;
    let sample_path = receipts.join(format!("sample-{gid}.json"));
    let sample_ref = Bound::new(&sample_path, hash(&sample_path)?);
    let sample = sample_ref.json()?;
    let journal = n.run(
        "/usr/bin/journalctl",
        &[
            "--all",
            "--no-pager",
            "--output=json",
            "--boot=0",
            "_PID=1",
            &format!("UNIT={GUARD_UNIT}"),
            &format!("INVOCATION_ID={gid}"),
        ],
    )?;
    let journal = serde_json::Deserializer::from_slice(&journal)
        .into_iter::<Value>()
        .collect::<std::result::Result<Vec<_>, _>>()?;
    let journal = json!(journal);
    let held_proof = json!({"invocation_id":iid,"main_pid":pid,"guard_invocation_id":gid,
        "guard_plan":gp,"recorded_monotonic_us":mono()?});
    first_guard::first_guard(&plan, &held_proof, &guard_plan, &sample, &journal, now()?)?;
    let root = &sample["root_physical_observation"];
    ensure!(
        root["device"] == scratch["device"]
            && root["inode"] == scratch["inode"]
            && root["free_inodes"] == scratch["free_inodes"]
            && root["conservative_physical_bytes"] == 0,
        "epoch 263 first guard did not see the exact empty scratch mount"
    );
    let peer_held = measure(
        n,
        Some(Controller {
            held: true,
            ..controller
        }),
        Some(Quote::Restore263(preflight.clone())),
    )?;
    ensure!(
        peer_held["capacity"]["fits"] == true
            && peer_held["candidate_held"] == true
            && peer_held["fleet"] == fit["fleet"]
            && peer_held["observer"] == fit["observer"]
            && peer_held["capacity"]["candidate_mount"] == *scratch
            && num(&peer_held["capacity"], "protected_existing_disk_bytes")? <= floor,
        "epoch 263 held fleet fit differs from the original admission"
    );
    ensure!(
        n.show_fields(GUARD_UNIT, guard_fields)? == completed,
        "epoch 263 candidate guard fired again during first-fire qualification"
    );
    let (last, ticks) = held_owner(n, true)?;
    live::same_owner(&held, &last)?;
    ensure!(
        ticks == start_ticks,
        "epoch 263 held invocation was replaced"
    );
    absent(&Path::new(TOKEN_ROOT).join(iid))?;
    let held_fit = save_json(&n.root, "held-fit.json", &peer_held)?;
    let journal_ref = save_json(&n.root, "guard-PID1.json", &journal)?;
    let mut proof = json!({"schema":"foundation-epoch263-first-guard-qualification-v1","epoch":263,
        "fit":fit_ref,"held_fit":held_fit,"admission":admission,"startup_plan":pr,"guard_plan":gp,
        "producer_invocation":iid,"guard_invocation":gid,"guard_sample":sample_ref,"guard_pid1":journal_ref,
        "entry_replay":false,"token_issued":false,"worker_started":false,"publication_authorized":false});
    if let Some(release) = restore {
        let guard_proof = PathBuf::from(format!("{FILESYSTEM}/horizon-native263-first-fire-{iid}"));
        n.seal(
            &guard_proof,
            &[
                ("guard-sample.json", sample_ref.clone()),
                ("guard-PID1.json", journal_ref.clone()),
            ],
        )?;
        let token_root = Path::new(TOKEN_ROOT).join(iid);
        let mut token = json!({"schema":"horizon-native263-first-guard-token-v1",
            "startup_plan_sha256":pr.sha256,"unit":UNIT,"invocation_id":iid,"main_pid":pid,
            "harness":harness,"guard":guard,"boot_id":boot,"admission":admission,
            "guard_invocation_id":gid,"guard_plan":gp,"recorded_monotonic_us":mono()?,
            "guard_sample":Bound::new(guard_proof.join("guard-sample.json"), sample_ref.sha256),
            "guard_pid1_journal":Bound::new(guard_proof.join("guard-PID1.json"), journal_ref.sha256)});
        deny_authority(&mut token);
        first_guard::first_guard(&plan, &token, &guard_plan, &sample, &journal, now()?)?;
        let token_ref = save_json(&n.root, "guard-admission.json", &token)?;
        let sha_ref = save(
            &n.root,
            "guard-admission.sha256",
            format!("{}\n", token_ref.sha256).as_bytes(),
        )?;
        let next = crate::peer_window::deadline(n, TIMER)?;
        ensure!(
            mono()?.checked_add(2_000_000).is_some_and(|now| now < next)
                && n.show_fields(GUARD_UNIT, guard_fields)? == completed,
            "epoch 263 guard window expired before token release"
        );
        let (owner, ticks) = held_owner(n, true)?;
        live::same_owner(&held, &owner)?;
        ensure!(
            ticks == start_ticks,
            "epoch 263 replaced before token release"
        );
        n.seal(
            &token_root,
            &[
                ("guard-admission.json", token_ref.clone()),
                ("guard-admission.sha256", sha_ref),
            ],
        )?;
        let delivered = Bound::new(token_root.join("guard-admission.json"), token_ref.sha256);
        proof["schema"] = json!("foundation-epoch263-guarded-restore-v1");
        proof["token_issued"] = json!(true);
        proof["first_guard_qualification"] = json!(release.first_guard);
        proof["source_publication"] = json!(release.source);
        proof["guard_token"] = json!(delivered);
        let launch = save_json(&n.root, "restore-launch.json", &proof)?;
        println!(
            "epoch 263 restore token issued for {iid}; launch receipt {}",
            launch.path.display()
        );
        n.deadline = Some(release.until);
        proof["terminal"] = terminal::collect(n, &proof, boot, &receipts, wall, pid)?;
        proof["worker_started"] = json!(true);
    }
    Ok(proof)
}

pub(in crate::native262::foundation_roster) fn execute(
    n: &mut Native,
    controller: Controller<'_>,
    restore: bool,
) -> Result<Value> {
    untouched(n)?;
    let preflight = preparation()?;
    let fit = measure(
        n,
        Some(controller),
        Some(Quote::Restore263(preflight.clone())),
    )?;
    ensure!(
        fit["capacity"]["fits"] == true,
        "epoch 263 live qualification does not fit"
    );
    let fit_ref = save_json(&n.root, "roster.json", &fit)?;
    let window = if restore {
        Some(RestoreRelease {
            first_guard: accepted_first_fire()?,
            source: published_source()?,
            until: restore_deadline(n)?,
        })
    } else {
        None
    };
    let result = capture(n, controller, &fit, &fit_ref, &preflight, window);
    // A separate cleanup clock does not extend the original token or admission deadline.
    n.deadline = Some(capacity::add(mono()?, 25_000_000)?);
    for unit in [UNIT, TIMER, GUARD_UNIT] {
        let state = n.show_fields(unit, "LoadState,ActiveState,Job")?;
        if state["LoadState"] != "not-found" {
            n.run("/usr/bin/systemctl", &["stop", unit])?;
        }
        let drained = n.show_fields(unit, "ActiveState,Job")?;
        ensure!(
            matches!(drained["ActiveState"].as_str(), Some("inactive" | "failed"))
                && drained["Job"] == "",
            "qualification unit failed to drain: {unit}"
        );
    }
    if !restore {
        ensure!(
            scratch(true, num(&fit, "filesystem_device")?)? == fit["capacity"]["candidate_mount"],
            "epoch 263 qualification scratch changed before retirement"
        );
    }
    let mut proof = result?;
    proof["units_drained"] = json!(true);
    Ok(proof)
}
