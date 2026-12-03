//! Book the independent epoch 229 overlap verifier while cadence runs.
use super::*;

pub(super) const UNIT: &str = "foundation-229-98971814-repair-private-overlap-v1.service";
pub(super) const CPUS: &str = "4-5";
pub(super) const EXCLUSIVE: &str = "4-5,68-69";
pub(super) const DISPATCH: &str = "--dispatch-229-98971814-overlap";
pub(super) const FINISH: &str = "--finish-229-98971814-overlap";
const MEMORY: u64 = 12 << 30;
pub(super) const DISK: u64 = 64 << 20;
const STATE: &str = "/var/lib/jetstreamer/horizon229-98971814-repair-overlap-production-v1";
const FULL_POH: &str =
    "/var/lib/jetstreamer/horizon229-98971814-repair-private-verification-v1/full-poh.json";
const TERMINAL: &str =
    "/var/lib/jetstreamer/horizon229-98971814-repair-production-v1/terminal.json";
const PRODUCER_INVOCATION: &str = "5bcf46e87f4846109ac447c0014d9208";
const ARCHIVE: &str = "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98971814-v1/output/epoch-229-98939267-98978468.jet";
const BLOCKHASH: &str = "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ";
const FULL_UNIT: &str = "epoch229-98971814-repair-full-poh-v1.service";
const FINISH_UNIT: &str = "qa-229-98971814-overlap-finish-v1.service";
const DISPATCH_UNIT: &str = "qa-229-98971814-overlap-dispatch-v1.service";
const PREDECESSOR: (&str, &str) = (
    "/var/lib/jetstreamer/horizon229-98970796-fourth-repair-private-verification-v1/verification.json",
    "f3d4af84faa200b03f90e52c46f3eb5157e038dcc6ad9d9768b088889d037adf",
);
const PREDECESSOR_ARCHIVE: &str = "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98970796-bank98966282-v1/output/epoch-229-98939267-98970796.jet";
const SUPPORT: [(&str, &str); 3] = [
    (
        "epoch231-hourly-99834333-terminal-v1.service",
        "12be50ba650c4e87bd9635cd6c6ff6ce",
    ),
    (
        "epoch266-window-115057217-extension-exit.service",
        "a5f5b5851b1b44d592d08eb09791be4a",
    ),
    (
        "qa-227-checkpoint-98133478-controller-v1.service",
        "6502bda1ac424fe5987eb2ab3e395c86",
    ),
];
const IMAGE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon229-98971814-repair-overlap-build-v2/output/horizon266-overlap-compare",
    match option_env!("JETSTREAMER_EPOCH229_BANK98971814_COMPARATOR_SHA256") {
        Some(digest) => digest,
        None => "",
    },
);

fn check_full_proof(full: &Value, closed: &Value, terminal: &Bound) -> Result<()> {
    ensure!(
        full["schema"] == "foundation-epoch229-98971814-repair-private-full-poh-v1"
            && full["epoch"] == 229
            && full["positions"] == 39_202
            && full["terminal_blockhash"] == BLOCKHASH
            && full["publication_authorized"] == false
            && full["ready"]["terminal"] == json!(terminal)
            && full["ready"]["archive"] == closed["private_output"]
            && full["ready"]["replay_invocation"] == PRODUCER_INVOCATION
            && closed["schema"] == "foundation-epoch229-hourly-demotion-terminal-v1"
            && closed["epoch"] == 229
            && closed["invocation_id"] == PRODUCER_INVOCATION
            && closed["exit_status"] == 0
            && closed["terminal_checkpoint_verified"] == true
            && closed["guard_drained"] == true
            && closed["publication_authorized"] == false
            && closed["protective_stop"].is_null()
            && closed["private_output"]["path"] == ARCHIVE,
        "epoch 229 overlap lacks its verified producer terminal and full PoH proof"
    );
    Ok(())
}

fn sealed_path(path: &Path) -> Result<Bound> {
    trusted_parents(path)?;
    let reference = Bound::new(path, hash(path)?);
    reference.sealed()?;
    Ok(reference)
}

fn verify_idle(n: &mut Native, unit: &str) -> Result<()> {
    let owner = n.show_fields(unit, "ActiveState,MainPID,ControlGroup,Job")?;
    ensure!(
        owner["ActiveState"] == "inactive"
            && owner["MainPID"] == "0"
            && owner["ControlGroup"] == ""
            && owner["Job"] == "",
        "waiting for {unit} to drain"
    );
    Ok(())
}

fn comparator_argv(terminal: &Bound) -> [&str; 3] {
    [
        IMAGE.0,
        "compare-229-98971814-retained-overlap",
        terminal.sha256.as_str(),
    ]
}

fn validate_process(owner: &Value, image: &Bound, terminal: &Bound, ticks: u64) -> Result<()> {
    let pid = text(owner, "MainPID")?.parse()?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let argv = comparator_argv(terminal)
        .into_iter()
        .flat_map(|arg| arg.bytes().chain([0]))
        .collect::<Vec<_>>();
    ensure!(
        owner["AllowedCPUs"] == CPUS
            && owner["LimitFSIZE"] == (8_u64 << 20).to_string()
            && owner["PrivateNetwork"] == "yes"
            && process_ticks(pid)? == ticks
            && fs::read_link(process.join("exe"))? == image.path
            && metadata_identity(&fs::metadata(process.join("exe"))?) == identity(&image.path)?
            && fs::read(process.join("cmdline"))? == argv
            && process_ticks(pid)? == ticks,
        "epoch 229 overlap process identity or booking changed"
    );
    Ok(())
}

fn admits(n: &mut Native, roster: &Value) -> Result<Value> {
    let caps = &roster["capacity"];
    ensure!(
        roster["schema"] == "foundation-active-capacity-census-v1"
            && roster["admission_issued"] == false
            && caps["fits"] == true,
        "epoch 229 overlap requires the complete native roster"
    );
    let exclusive = units::parse_cpu_list(EXCLUSIVE)?;
    replay296::verify_cpu_group(CPUS, &exclusive)?;
    let owners = roster["owners"]
        .as_object()
        .context("overlap roster owners")?;
    let periodic = roster["periodic_guards"]
        .as_object()
        .context("overlap roster guards")?;
    let mut represented = BTreeSet::new();
    let mut support = BTreeMap::new();
    let mut memory = capacity::add(MEMORY, 512 << 20)?;
    for (unit, saved) in owners {
        let current = n.show_fields(
            unit,
            "InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax",
        )?;
        ensure!(
            current
                .as_object()
                .context("owner fields")?
                .iter()
                .all(|(key, value)| saved["systemd"][key] == *value)
                && process_ticks(text(&current, "MainPID")?.parse()?)?
                    == num(saved, "process_start_ticks")?
                && units::parse_cpu_list(text(&current, "AllowedCPUs")?)?.is_disjoint(&exclusive),
            "epoch 229 overlap custody or CPU conflict at {unit}"
        );
        represented.insert(unit.to_owned());
    }
    for guard in periodic.values() {
        let unit = text(guard, "unit")?;
        let timer = n.show_fields(text(guard, "timer")?, "ActiveState,InvocationID,Unit")?;
        let service = n.show_fields(unit, "AllowedCPUs,CPUQuotaPerSecUSec")?;
        let cpus = text(&service, "AllowedCPUs")?;
        let disjoint = if cpus.is_empty() {
            unit == replay296::GUARD_SERVICE && service["CPUQuotaPerSecUSec"] == "1s"
        } else {
            units::parse_cpu_list(cpus)?.is_disjoint(&exclusive)
        };
        ensure!(
            timer["ActiveState"] == "active"
                && timer["InvocationID"] == guard["timer_invocation_id"]
                && timer["Unit"] == unit
                && disjoint,
            "epoch 229 overlap guard or CPU conflict at {unit}"
        );
        represented.insert(unit.to_owned());
    }
    let active = n.run(
        "/usr/bin/systemctl",
        &[
            "list-units",
            "--type=service",
            "--state=running,activating",
            "--plain",
            "--no-pager",
            "--no-legend",
        ],
    )?;
    let loose = std::str::from_utf8(&active)?
        .lines()
        .filter_map(|line| line.split_whitespace().next());
    for unit in loose.filter(|unit| {
        [
            "qa-",
            "epoch",
            "horizon-",
            "foundation-",
            "archive-",
            "jetstreamer-",
        ]
        .into_iter()
        .any(|prefix| unit.starts_with(prefix))
    }) {
        if represented.contains(unit)
            || [
                DISPATCH_UNIT,
                "horizon-import-239-protective-20261117-v3.service",
                "horizon-import-244-protective-20261117-v2.service",
            ]
            .contains(&unit)
        {
            continue;
        }
        let (_, iid) = SUPPORT
            .iter()
            .find(|(name, _)| *name == unit)
            .with_context(|| format!("unbooked epoch 229 overlap support {unit}"))?;
        let current = n.show_fields(unit, "InvocationID,AllowedCPUs,MemoryMax")?;
        ensure!(
            current["InvocationID"] == *iid
                && units::parse_cpu_list(text(&current, "AllowedCPUs")?)?.is_disjoint(&exclusive),
            "epoch 229 overlap support changed: {unit}"
        );
        memory = capacity::add(memory, text(&current, "MemoryMax")?.parse()?)?;
        support.insert(unit.to_string(), current);
    }
    let device = fs::metadata(FILESYSTEM)?.dev();
    let (total, available, free) = live::resources_at(Path::new(FILESYSTEM))?;
    ensure!(
        num(roster, "filesystem_device")? == device
            && free.min(num(caps, "available_disk_bytes")?)
                >= capacity::add(num(caps, "protected_existing_disk_bytes")?, DISK)?
            && total.min(num(caps, "host_total_memory_bytes")?)
                >= capacity::add(num(caps, "required_hard_memory_bytes")?, memory)?
            && available.min(num(caps, "available_memory_bytes")?)
                >= capacity::add(num(caps, "required_remaining_memory_bytes")?, memory)?,
        "epoch 229 overlap falls below the protected disk or RAM floor"
    );
    Ok(json!(support))
}

pub(super) fn dispatch(n: &mut Native) -> Result<Bound> {
    let root = Path::new(STATE);
    let launch = root.join("launch.json");
    if launch.try_exists()? {
        return sealed_path(&launch);
    }
    ensure!(
        !root.try_exists()?,
        "reconcile the prior epoch 229 overlap admission"
    );
    let terminal = sealed_path(Path::new(TERMINAL))?;
    let full = sealed_path(Path::new(FULL_POH))?;
    check_full_proof(&full.sealed()?, &terminal.sealed()?, &terminal)?;
    for unit in [
        FULL_UNIT,
        "horizon-qualify-229-hourly-98978468-bank98971814-v1.service",
        "qa-229-hourly-98978468-bank98971814-controller-v1.service",
        "horizon-229-hourly-98978468-bank98971814-protective-v1.service",
        UNIT,
    ] {
        verify_idle(n, unit)?;
    }
    let guard = n.show_fields(
        "horizon-229-hourly-98978468-bank98971814-protective-v1.timer",
        "ActiveState,Job",
    )?;
    ensure!(
        guard["ActiveState"] == "inactive" && guard["Job"] == "",
        "epoch 229 guard timer is live"
    );
    let image = Bound::new(IMAGE.0, IMAGE.1);
    image.artifact()?;
    let roster = measure(n, None, Some(Quote::Census))?;
    let support = admits(n, &roster)?;
    let roster = save_json(&n.root, "roster.json", &roster)?;
    let admission = json!({
        "schema":"foundation-epoch229-98971814-repair-overlap-admission-v1", "unit":UNIT,
        "roster":roster,"terminal":terminal,"full_poh":full,"binary":image,"supplemental_owners":support,
        "memory_bytes":MEMORY,"disk_bytes":DISK,"publication_authorized":false,
    });
    use std::os::unix::fs::DirBuilderExt;
    fs::DirBuilder::new().mode(0o700).create(root)?;
    let admission = save_json(root, "admission.json", &admission)?;
    let arguments = [
        "--quiet".to_string(),
        format!("--unit={UNIT}"),
        "--property=Type=exec".to_string(),
        "--property=Restart=no".to_string(),
        "--property=KillMode=control-group".to_string(),
        "--property=UMask=0077".to_string(),
        format!("--property=AllowedCPUs={CPUS}"),
        format!("--property=CPUAffinity={CPUS}"),
        format!("--property=MemoryMax={MEMORY}"),
        "--property=MemorySwapMax=0".to_string(),
        "--property=RuntimeMaxSec=3600".to_string(),
        "--property=LimitFSIZE=8M".to_string(),
        "--property=NoNewPrivileges=yes".to_string(),
        "--property=ProtectControlGroups=yes".to_string(),
        "--property=ProtectSystem=strict".to_string(),
        "--property=ProtectHome=read-only".to_string(),
        "--property=PrivateNetwork=yes".to_string(),
        "--property=PrivateTmp=yes".to_string(),
        format!("--property=ReadWritePaths={STATE}"),
        format!("--property=BindReadOnlyPaths={ARCHIVE} {PREDECESSOR_ARCHIVE}"),
        format!("--property=StandardOutput=append:{STATE}/overlap.json"),
        "--property=StandardError=journal".to_string(),
        format!("--property=OnSuccess={FINISH_UNIT}"),
        "--setenv=RUST_MIN_STACK=67108864".to_string(),
    ];
    let argv = arguments
        .iter()
        .map(String::as_str)
        .chain(comparator_argv(&terminal))
        .collect::<Vec<_>>();
    n.run("/usr/bin/systemd-run", &argv)?;
    let owner = n.show_fields(UNIT, &format!("{OWNER_FIELDS},LimitFSIZE,PrivateNetwork"))?;
    live::finite_owner(&owner, UNIT, text(&owner, "InvocationID")?, MEMORY)?;
    let ticks = process_ticks(text(&owner, "MainPID")?.parse()?)?;
    validate_process(&owner, &image, &terminal, ticks)?;
    save_json(
        root,
        "launch.json",
        &json!({
            "schema":"foundation-epoch229-98971814-repair-overlap-launch-v1","admission":admission,
            "owner":owner,"process_start_ticks":ticks,"publication_authorized":false,
        }),
    )
}

pub(super) fn finish(n: &mut Native) -> Result<Bound> {
    let root = Path::new(STATE);
    let complete = root.join("completion.json");
    if complete.try_exists()? {
        return sealed_path(&complete);
    }
    let launch = sealed_path(&root.join("launch.json"))?;
    let launched = launch.sealed()?;
    let invocation = text(&launched["owner"], "InvocationID")?;
    ensure!(hex(invocation, 32), "invalid epoch 229 overlap invocation");
    verify_idle(n, UNIT)?;
    let success = format!("INVOCATION_ID={invocation}");
    let unit = format!("UNIT={UNIT}");
    let events = n.run(
        "/usr/bin/journalctl",
        &[
            "--no-pager",
            "-b",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &unit,
            &success,
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ],
    )?;
    let mut lines = std::str::from_utf8(&events)?.lines();
    let exit: Value =
        serde_json::from_str(lines.next().context("overlap exit success is missing")?)?;
    ensure!(
        lines.next().is_none() && exit["UNIT"] == UNIT && exit["INVOCATION_ID"] == invocation,
        "overlap exit success did not bind its unique invocation"
    );
    let admission = binding(&launched["admission"])?.sealed()?;
    let terminal = binding(&admission["terminal"])?;
    let full = binding(&admission["full_poh"])?;
    check_full_proof(&full.sealed()?, &terminal.sealed()?, &terminal)?;
    let path = root.join("overlap.json");
    let file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(&path)?;
    let metadata = file.metadata()?;
    ensure!(
        metadata.is_file()
            && metadata.uid() == 0
            && metadata.nlink() == 1
            && metadata.mode() & 0o022 == 0
            && metadata.len() <= 8 << 20,
        "invalid epoch 229 overlap output custody"
    );
    file.set_permissions(fs::Permissions::from_mode(0o400))?;
    file.sync_all()?;
    let result = sealed_path(&path)?;
    let verified = result.sealed()?;
    let previous = Bound::new(PREDECESSOR.0, PREDECESSOR.1);
    check_result(
        &verified,
        &previous,
        &previous.sealed()?["ready"]["archive"],
        &terminal,
        &terminal.sealed()?["private_output"],
    )?;
    save_json(
        root,
        "completion.json",
        &json!({
            "schema":"foundation-epoch229-98971814-repair-private-full-and-overlap-v1",
            "launch":launch,"result":result,"full_poh":full,"terminal":terminal,
            "pid1_success_cursor":exit["__CURSOR"],"verifier_invocation":invocation,
            "positions":39_202,"overlap_positions":31_530,"normalized_sha256":verified["normalized_sha256"],
            "original_epoch_root_still_required":true,"publication_authorized":false,
        }),
    )
}

fn check_result(
    result: &Value,
    previous: &Bound,
    previous_archive: &Value,
    terminal: &Bound,
    archive: &Value,
) -> Result<()> {
    ensure!(
        result["schema"] == "foundation-epoch229-98971814-private-retained-overlap-v1"
            && result["epoch"] == 229
            && result["first_slot"] == 98_939_267
            && result["last_slot"] == 98_970_796
            && result["positions"] == 31_530
            && result["predecessor_verification"] == json!(previous)
            && &result["predecessor_archive"] == previous_archive
            && result["successor_terminal"] == json!(terminal)
            && &result["successor_archive"] == archive
            && result["successor_invocation"] == PRODUCER_INVOCATION
            && result["publication_authorized"] == false
            && result["original_epoch_root_still_required"] == true
            && hex(text(result, "normalized_sha256")?, 64),
        "epoch 229 normalized overlap proof did not bind the entire retained range"
    );
    Ok(())
}

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let owner = n.show_fields(UNIT, &format!("{OWNER_FIELDS},LimitFSIZE,PrivateNetwork"))?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, iid, MEMORY)?;
    let root = Path::new(STATE);
    let launch_path = root.join("launch.json");
    trusted_parents(&launch_path)?;
    let launch = Bound::new(&launch_path, hash(&launch_path)?);
    let registration = launch.sealed()?;
    let admission = binding(&registration["admission"])?;
    ensure!(
        admission.path == root.join("admission.json"),
        "foreign epoch 229 overlap admission"
    );
    let admitted = admission.sealed()?;
    let image = binding(&admitted["binary"])?;
    let terminal = binding(&admitted["terminal"])?;
    let full = binding(&admitted["full_poh"])?;
    ensure!(
        image == Bound::new(IMAGE.0, IMAGE.1)
            && terminal.path == Path::new(TERMINAL)
            && full.path == Path::new(FULL_POH),
        "foreign epoch 229 overlap executable, terminal, or full PoH proof"
    );
    check_full_proof(&full.sealed()?, &terminal.sealed()?, &terminal)?;
    let roster = binding(&admitted["roster"])?.sealed()?;
    let fit = &roster["capacity"];
    ensure!(
        registration["schema"] == "foundation-epoch229-98971814-repair-overlap-launch-v1"
            && registration["publication_authorized"] == false
            && admitted["schema"] == "foundation-epoch229-98971814-repair-overlap-admission-v1"
            && admitted["unit"] == UNIT
            && admitted["memory_bytes"] == MEMORY
            && admitted["disk_bytes"] == DISK
            && admitted["publication_authorized"] == false
            && roster["schema"] == "foundation-active-capacity-census-v1"
            && roster["admission_issued"] == false
            && fit["fits"] == true
            && num(fit, "disk_margin_bytes")? >= DISK
            && num(fit, "host_total_memory_bytes")?
                >= capacity::add(num(fit, "required_hard_memory_bytes")?, MEMORY)?
            && num(fit, "available_memory_bytes")?
                >= capacity::add(num(fit, "required_remaining_memory_bytes")?, MEMORY)?,
        "epoch 229 overlap lacks its resource admission"
    );
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    ensure!(
        registration["process_start_ticks"] == ticks
            && ["Id", "InvocationID", "MainPID", "ControlGroup"]
                .into_iter()
                .all(|key| owner[key] == registration["owner"][key]),
        "epoch 229 overlap process identity or booking changed"
    );
    validate_process(&owner, &image, &terminal, ticks)?;
    image.artifact()?;
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn full_poh_must_bind_the_whole_successor_archive_and_clean_close() {
        let terminal = Bound::new(TERMINAL, "a".repeat(64));
        let archive = json!({"path": ARCHIVE, "sha256": "b".repeat(64)});
        let mut closed = json!({
            "schema":"foundation-epoch229-hourly-demotion-terminal-v1", "epoch":229,
            "invocation_id":PRODUCER_INVOCATION,"exit_status":0,"terminal_checkpoint_verified":true,
            "guard_drained":true,"publication_authorized":false,"protective_stop":null,"private_output":archive
        });
        let mut full = json!({
            "schema":"foundation-epoch229-98971814-repair-private-full-poh-v1", "epoch":229,
            "positions":39_202,"terminal_blockhash":BLOCKHASH,"publication_authorized":false,
            "ready":{"terminal":terminal,"archive":archive,"replay_invocation":PRODUCER_INVOCATION}
        });
        assert!(check_full_proof(&full, &closed, &terminal).is_ok());
        full["positions"] = json!(31_530);
        assert!(check_full_proof(&full, &closed, &terminal).is_err());
        full["positions"] = json!(39_202);
        closed["guard_drained"] = json!(false);
        assert!(check_full_proof(&full, &closed, &terminal).is_err());
    }

    #[test]
    fn overlap_result_requires_both_bound_archives_and_all_positions() {
        let terminal = Bound::new(TERMINAL, "a".repeat(64));
        let previous = Bound::new(PREDECESSOR.0, PREDECESSOR.1);
        let archive = json!({"path": ARCHIVE, "sha256": "b".repeat(64)});
        let prior = json!({"path": PREDECESSOR_ARCHIVE, "sha256": "c".repeat(64)});
        let mut report = json!({
            "schema":"foundation-epoch229-98971814-private-retained-overlap-v1",
            "epoch":229,"first_slot":98_939_267,"last_slot":98_970_796,"positions":31_530,
            "normalized_sha256":"d".repeat(64),"predecessor_verification":previous,
            "predecessor_archive":prior,"successor_terminal":terminal,"successor_archive":archive,
            "successor_invocation":PRODUCER_INVOCATION,"publication_authorized":false,
            "original_epoch_root_still_required":true,
        });
        assert!(check_result(&report, &previous, &prior, &terminal, &archive).is_ok());
        report["positions"] = json!(31_529);
        assert!(check_result(&report, &previous, &prior, &terminal, &archive).is_err());
        report["positions"] = json!(31_530);
        report["successor_archive"]["sha256"] = json!("e".repeat(64));
        assert!(check_result(&report, &previous, &prior, &terminal, &archive).is_err());
    }
}
