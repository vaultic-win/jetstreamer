//! Book ordinary delivery after the exact private epoch 271 extraction.
use super::*;
use std::os::unix::fs::{DirBuilderExt, FileTypeExt};

pub(super) const UNIT: &str = "horizon-upload-271-current-reader-v1.service";
pub(super) const CPUS: &str = "40-47";
pub(super) const EXCLUSIVE: &str = "40-47,104-111";
pub(super) const MEMORY: u64 = 64 << 30;
pub(super) const RECEIPTS: u64 = 1 << 30;
pub(super) const SCHEMA: &str = "foundation-epoch271-delivery-roster-binding-v1";
pub(super) const FLAG: &str = "--delivery271-quote";
pub(super) const START: &str = "--delivery271-start";
pub(super) const EVENT: &str = "--delivery271-event";
pub(super) const CHECK_VIEW: &str = "--delivery271-check-view";
pub(super) const DISPATCH_UNIT: &str = "epoch271-ordinary-delivery-dispatch-v1.service";
const STATE: &str = "/var/lib/jetstreamer/horizon271-current-reader-delivery-v1";
const VIEW: &str = "/var/lib/jetstreamer/horizon271-current-reader-delivery-v1/view";
const VIEW_ARCHIVE: &str =
    "/var/lib/jetstreamer/horizon271-current-reader-delivery-v1/view/epoch-271.jet";
const PLAYBACK: &str = "/var/lib/jetstreamer/horizon271-current-reader-plan-v1/playback";
pub(super) const AUTH: &str = "--property=EnvironmentFile=/etc/jetstreamer/horizon-r2-upload.env";
const PREPARATION: &str = "/var/lib/jetstreamer/horizon271-current-reader-plan-v1/preparation.json";
const READER_PLAN: &str = "/var/lib/jetstreamer/horizon271-current-reader-plan-v1/reader-plan.json";
const EXTRACTION: &str = "/var/lib/jetstreamer/horizon271-extraction-production-v1/completion.json";
const ARCHIVE: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-271-v1814-tail-v3/output/epoch-271.jet";
pub(super) const UPLOADER: (&str, &str) = (
    "/home/sol/.jetstreamer-private/horizon-r2-reader-example-equivalence-v1/jetstreamer-r2",
    "0e707d8da4d33f006d6be030eb4733331b10b631b217e68473700ec8d7ae732b",
);

pub(super) fn claim() -> Result<Bound> {
    let path = Path::new(STATE).join("pipeline-claim.json");
    trusted_parents(&path)?;
    Ok(Bound::new(&path, hash(&path)?))
}

fn require_candidate(archive: &Value) -> Result<()> {
    let path = Path::new(ARCHIVE);
    let current = identity(path)?;
    let ctime_ns = i128::from(current.8) * 1_000_000_000 + i128::from(current.9);
    ensure!(
        archive["path"] == ARCHIVE
            && current.3 == 1000
            && current.4 & 0o7777 == 0o400
            && archive["bytes"] == current.2
            && current.2 > 0
            && archive["device"] == current.0
            && archive["inode"] == current.1
            && archive["ctime_ns"].as_i64().map(i128::from) == Some(ctime_ns)
            && hex(text(archive, "sha256")?, 64),
        "epoch 271 extracted archive no longer matches its sealed identity"
    );
    Ok(())
}

pub(super) fn prepare(n: &mut Native) -> Result<Value> {
    let source = Path::new(PREPARATION);
    ensure!(
        source.try_exists()?,
        "epoch 271 delivery awaits the extracted current-reader plan"
    );
    trusted_parents(source)?;
    let reference = Bound::new(source, hash(source)?);
    let data = reference.sealed()?;
    let extraction = binding(&data["extraction_completion"])?;
    ensure!(
        extraction.path == Path::new(EXTRACTION),
        "epoch 271 extraction receipt path changed"
    );
    let extracted = extraction.sealed()?;
    let candidate = &data["candidate"];
    let plan = binding(&data["reader_plan"])?;
    let reader = plan.sealed()?;
    let expectation = binding(&reader["epoch_expectations"]["271"])?.sealed()?;
    ensure!(
        data["schema"] == "foundation-epoch271-ordinary-reader-plan-preparation-v1"
            && extracted["schema"] == "foundation-epoch271-extraction-completion-v1"
            && extracted["publication_authorized"] == false
            && extracted["verified_slots"] == 432_000
            && extracted["candidate"] == *candidate
            && data["epoch"] == 271
            && data["publication_authorized"] == false
            && plan.path == Path::new(READER_PLAN)
            && reader["schema"] == "horizon-current-reader-plan-v1"
            && reader["threads"] == 8
            && reader["scratch_directory"] == PLAYBACK
            && reader["maximum_archive_bytes"] == candidate["bytes"]
            && expectation["epoch"] == 271
            && expectation["parent_slot"] == 117_071_999
            && expectation["terminal_slot"] == 117_503_999
            && hex(text(&expectation, "provenance_sha256")?, 64),
        "epoch 271 delivery plan or extracted bounds changed"
    );
    require_candidate(candidate)?;
    let owner = n.show_fields(extraction271::UNIT, "ActiveState,MainPID,ControlGroup,Job")?;
    ensure!(
        owner["ActiveState"] == "inactive"
            && owner["MainPID"] == "0"
            && owner["ControlGroup"] == ""
            && owner["Job"] == ""
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(extraction271::UNIT)
                .exists(),
        "epoch 271 extraction has not drained"
    );
    let replay = capitalization271::extraction_terminal(n, true)?;
    let upload = Bound::new(UPLOADER.0, UPLOADER.1);
    upload.artifact()?;
    Ok(json!({
        "handoff":reference,"extraction":extraction,"replay_terminal":replay,"candidate":candidate,
        "reader_plan":plan,"uploader":upload,"producer_unit":UNIT,
        "archive_copy_bytes":0,"delivery_memory_max_bytes":MEMORY,
        "receipt_scratch_maximum_bytes":RECEIPTS,"publication_authorized":false
    }))
}

fn uploader_argv(plan: &Bound) -> Vec<String> {
    [
        UPLOADER.0,
        "sync",
        VIEW,
        "--epochs",
        "271-271",
        "--concurrency",
        "1",
        "--receipt-directory",
        &format!("{STATE}/receipts"),
        "--current-reader-plan",
        READER_PLAN,
        "--current-reader-plan-sha256",
        &plan.sha256,
    ]
    .map(str::to_owned)
    .to_vec()
}

fn inventory_missing(inventory: &Value) -> bool {
    inventory_missing_for(inventory, 271)
}

pub(super) fn inventory_missing_for(inventory: &Value, epoch: u64) -> bool {
    inventory["schema"] == "jetstreamer-horizon-r2-inventory-v1"
        && inventory["first_epoch"] == epoch
        && inventory["last_epoch"] == epoch
        && inventory["requested_epochs"] == 1
        && inventory["anomalies"] == 0
        && inventory["entries"].as_array().is_some_and(|entries| {
            matches!(entries.as_slice(), [entry] if entry["epoch"] == epoch
                && entry["state"] == "missing"
                && entry["archive_etag"].is_null()
                && entry["sidecar_sha256"].is_null())
        })
}

pub(super) fn booked(booking: &Value, fit: &Value, launch: &Value) -> Result<bool> {
    let quote = &fit["delivery_quote"];
    let handoff = binding(&booking["handoff"])?;
    let prepared = handoff.sealed()?;
    let inventory = binding(&booking["fresh_authenticated_inventory"])?.sealed()?;
    let plan = binding(&booking["reader_plan"])?;
    require_candidate(&prepared["candidate"])?;
    Ok(handoff.path == Path::new(PREPARATION)
        && quote["handoff"] == json!(handoff)
        && quote["candidate"] == prepared["candidate"]
        && quote["producer_unit"] == UNIT
        && quote["archive_copy_bytes"] == 0
        && quote["reader_plan"] == booking["reader_plan"]
        && prepared["reader_plan"] == booking["reader_plan"]
        && quote["uploader"] == booking["uploader"]
        && fit["schema"] == SCHEMA
        && fit["epoch"] == 271
        && fit["capacity"]["candidate_disk_bytes"] == RECEIPTS
        && fit["capacity"]["candidate_total_memory_bytes"] == MEMORY
        && fit["capacity"]["cpus"] == "40 41 42 43 44 45 46 47"
        && inventory_missing(&inventory)
        && booking["staging_copy_required"] == false
        && booking["argv"] == json!(uploader_argv(&plan))
        && launch["argv"] == booking["argv"])
}

pub(super) fn validate_mount(process: &Path, source: &Path, target: &Path) -> Result<()> {
    let source = fs::metadata(source)?;
    let mounted = fs::symlink_metadata(process.join("root").join(target.strip_prefix("/")?))?;
    let mounts = fs::read_to_string(process.join("mountinfo"))?;
    let target = target.to_str().context("archive view path")?;
    ensure!(
        metadata_identity(&source) == metadata_identity(&mounted)
            && mounts.lines().any(|line| {
                let mut fields = line.split_whitespace().skip(4);
                fields.next() == Some(target)
                    && fields
                        .next()
                        .is_some_and(|flags| flags.split(',').any(|flag| flag == "ro"))
            }),
        "uploader is outside its admitted read-only archive view"
    );
    Ok(())
}

pub(super) fn active_mount(pid: u64, booking: &Value) -> Result<()> {
    let process = PathBuf::from(format!("/proc/{pid}"));
    let mut command = Vec::new();
    for arg in booking["argv"]
        .as_array()
        .context("epoch 271 delivery argv")?
    {
        command.extend_from_slice(
            arg.as_str()
                .context("epoch 271 delivery argument")?
                .as_bytes(),
        );
        command.push(0);
    }
    ensure!(
        fs::read_link(process.join("exe"))? == Path::new(UPLOADER.0)
            && fs::read(process.join("cmdline"))? == command,
        "epoch 271 uploader executable or arguments changed"
    );
    validate_mount(&process, Path::new(ARCHIVE), Path::new(VIEW_ARCHIVE))
}

fn checksum(candidate: &Value) -> Result<String> {
    let hash = text(candidate, "sha256")?;
    ensure!(hex(hash, 64), "invalid epoch 271 archive digest");
    Ok(format!("{hash}  epoch-271.jet\n"))
}

pub(super) fn check_view(sha256: &str) -> Result<()> {
    let booking = Bound::new(Path::new(STATE).join("booking.json"), sha256).sealed()?;
    let fit = binding(&booking["storage_quote"])?.sealed()?;
    ensure!(
        fit["capacity"]["fits"] == true && booked(&booking, &fit, &booking)?,
        "epoch 271 binding changed before uploader exec"
    );
    let candidate = &fit["delivery_quote"]["candidate"];
    validate_mount(
        Path::new("/proc/self"),
        Path::new(ARCHIVE),
        Path::new(VIEW_ARCHIVE),
    )?;
    let sidecar = binding(&booking["local_checksum"])?;
    ensure!(
        sidecar.path == Path::new(VIEW).join("epoch-271.jet.sha256")
            && sidecar.bytes(true)? == checksum(candidate)?.as_bytes(),
        "epoch 271 private checksum view changed"
    );
    Ok(())
}

pub(super) fn ssh_agent(n: &mut Native) -> Result<String> {
    let usable = |n: &mut Native, path: &Path| -> Result<String> {
        let info = fs::symlink_metadata(path)?;
        ensure!(
            path.is_absolute() && info.file_type().is_socket() && info.uid() == 1000,
            "epoch 271 SSH agent is outside operator custody"
        );
        let socket = path.to_str().context("SSH agent path")?;
        n.run(
            "/usr/bin/env",
            &[&format!("SSH_AUTH_SOCK={socket}"), "/usr/bin/ssh-add", "-l"],
        )?;
        Ok(socket.to_owned())
    };
    if let Some(path) = std::env::var_os("SSH_AUTH_SOCK")
        && let Ok(socket) = usable(n, Path::new(&path))
    {
        return Ok(socket);
    }
    let directory = Path::new("/home/ubuntu/.ssh/agent");
    let info = fs::symlink_metadata(directory)?;
    ensure!(
        info.is_dir() && info.uid() == 1000 && info.mode() & 0o022 == 0,
        "epoch 271 SSH agent directory is outside operator custody"
    );
    let mut candidates = Vec::new();
    for entry in fs::read_dir(directory)? {
        let entry = entry?;
        let info = fs::symlink_metadata(entry.path())?;
        if info.file_type().is_socket() && info.uid() == 1000 {
            candidates.push((info.mtime(), entry.path()));
        }
    }
    candidates.sort_unstable_by(|a, b| b.cmp(a));
    for (_, path) in candidates {
        if let Ok(socket) = usable(n, &path) {
            return Ok(socket);
        }
    }
    bail!("epoch 271 needs the current SSH agent with a loaded identity")
}

pub(super) fn preflight(n: &mut Native) -> Result<Bound> {
    prepare(n)?;
    absent(Path::new(STATE))?;
    let cadence = n.show_fields(
        "foundation-publication-cadence-v222.service",
        "ExecStart,ActiveState,Job",
    )?;
    let command = text(&cadence, "ExecStart")?;
    ensure!(
        cadence["ActiveState"] == "inactive"
            && cadence["Job"] == ""
            && (command.contains("/cycle-epoch271-ordinary-delivery-v2.py run ;")
                || cycle_matches(command, "cycle-epoch227-98118328-v1.py",
                    "/var/lib/jetstreamer/horizon227-checkpoint-98118328-cadence-v1/acceptance.json",
                    "foundation-epoch227-98118328-cadence-v1")?
                || cycle_matches(command, "cycle-epoch263-ordinary-delivery-v1.py",
                    "/var/lib/jetstreamer/horizon263-ordinary-delivery-cadence-v1/acceptance.json",
                    "foundation-epoch263-ordinary-delivery-cadence-v1")?
                || retained229_cycle_matches(command)?
                || retained258_cycle_matches(command)?
                || cycle_matches(command, "cycle-epoch231-99819190-v1.py",
                    "/var/lib/jetstreamer/horizon231-hourly-99819190-fleet-release-v1/acceptance.json",
                    "foundation-epoch231-99819190-fleet-release-v1")?
                || cycle_matches(command, "cycle-epoch227-98125998-v1.py",
                    "/var/lib/jetstreamer/horizon227-checkpoint-98125998-cadence-v1/acceptance.json",
                    "foundation-epoch227-98125998-cadence-v1")?
                || cycle_matches(command, "cycle-epoch231-99819190-v2.py",
                    "/var/lib/jetstreamer/horizon231-99819190-retry-fleet-release-v1/acceptance.json",
                    "foundation-epoch231-99819190-retry-fleet-release-v1")?
                || cycle_matches(command, "cycle-epoch231-99819190-epoch271-phase-status-v1.py",
                    "/var/lib/jetstreamer/horizon271-local-playback-status-v1/cadence-release.json",
                    "foundation-epoch271-live-projection-status-release-v1")?),
        "epoch 271 delivery needs its installed fleet observer cadence"
    );
    ssh_agent(n)?;
    let identity = n.show_fields(UNIT, "LoadState,ActiveState,MainPID,Job")?;
    ensure!(
        identity
            == json!({"LoadState":"not-found","ActiveState":"inactive","MainPID":"0","Job":""}),
        "epoch 271 delivery has an existing unit or job"
    );
    let inventory: Value = serde_json::from_slice(&n.run(
        "/usr/bin/systemd-run",
        &[
            "--quiet",
            "--wait",
            "--pipe",
            "--collect",
            AUTH,
            "--property=MemoryMax=256M",
            "--property=MemorySwapMax=0",
            "--property=RuntimeMaxSec=12s",
            "--property=ProtectSystem=strict",
            "--setenv=TOKIO_WORKER_THREADS=2",
            "--",
            UPLOADER.0,
            "inventory",
            STATE,
            "--epochs",
            "271-271",
        ],
    )?)?;
    ensure!(
        inventory_missing(&inventory),
        "epoch 271 canonical pair is not missing"
    );
    save_json(&n.root, "launch-inventory.json", &inventory)
}

pub(super) fn cycle_matches(command: &str, cycle: &str, release: &str, schema: &str) -> Result<bool> {
    let path = Path::new("/var/lib/jetstreamer/horizon-seven-publication-controller-v222").join(cycle);
    if !command.contains(&format!(" {} run ;", path.display())) {
        return Ok(false);
    }
    let receipt = Bound::new(release, hash(Path::new(release))?).sealed()?;
    let reference = binding(&receipt["cycle"])?;
    reference.bytes(true)?;
    Ok(receipt["schema"] == schema && reference.path == path && receipt["publication_authorized"] == false)
}

pub(super) fn retained229_cycle_matches(command: &str) -> Result<bool> {
    Ok(cycle_matches(
        command,
        "cycle-epoch229-98970796-retained-v1.py",
        "/var/lib/jetstreamer/horizon229-98970796-retained-fleet-v1/acceptance.json",
        "foundation-epoch229-retained98970796-fleet-release-v1",
    )? || cycle_matches(
        command,
        "cycle-epoch229-98965860-repair-v1.py",
        "/var/lib/jetstreamer/horizon229-98965860-repair-fleet-v1/acceptance.json",
        "foundation-epoch229-bank98965860-fleet-release-v1",
    )?)
}

pub(super) fn retained258_cycle_matches(command: &str) -> Result<bool> {
    Ok(cycle_matches(
        command,
        "cycle-epoch258-retained-recovery-v1.py",
        "/var/lib/jetstreamer/horizon258-retained-recovery-cadence-v1/acceptance.json",
        "foundation-epoch258-retained-recovery-cadence-v1",
    )? || cycle_matches(
        command,
        "cycle-epoch266-115052244-v1.py",
        "/var/lib/jetstreamer/horizon266-window-115052244-extension-fleet-v1/acceptance.json",
        "foundation-epoch266-window-115052244-fleet-release-v1",
    )? || cycle_matches(
        command,
        "cycle-epoch231-99811168-v1.py",
        "/var/lib/jetstreamer/horizon231-hourly-99811168-fleet-release-v1/acceptance.json",
        "foundation-epoch231-hourly-fleet-release-v1",
    )? || corrected231_cycle_matches(command)?)
}

fn corrected231_cycle_matches(command: &str) -> Result<bool> {
    let directory = Path::new("/var/lib/jetstreamer/horizon-seven-publication-controller-v222");
    let cycle = directory.join("cycle-epoch231-99811168-native-status-v1.py");
    if !command.contains(&format!(" {} run ;", cycle.display())) {
        return Ok(false);
    }
    let installation = Bound::new(
        directory.join("epoch231-native-status-v633-installation.json"),
        "03e56610cd921cffd6e98d9e59738ea9df61f764ee7ec2b7af5485e48c792318",
    ).sealed()?;
    let digest = text(&installation, "cycle_sha256")?;
    Bound::new(&cycle, digest).bytes(true)?;
    Ok(installation["cycle"] == json!(cycle)
        && installation["cadence"] == "foundation-publication-cadence-v222.service")
}

pub(super) fn git_write_paths(n: &mut Native, plan: &Bound) -> Result<BTreeSet<String>> {
    let plan = plan.sealed()?;
    let home = Path::new("/home/ubuntu");
    let repository = text(&plan, "repository")?;
    ensure!(
        Path::new(repository).starts_with(home),
        "foreign reader repository"
    );
    let directory = Path::new(repository);
    ensure!(
        directory.canonicalize()? == directory && fs::metadata(directory)?.uid() == 1000,
        "reader repository is outside operator custody"
    );
    let paths = n.run(
        "/usr/bin/git",
        &[
            "-c",
            &format!("safe.directory={repository}"),
            "-C",
            repository,
            "rev-parse",
            "--path-format=absolute",
            "--git-dir",
            "--git-common-dir",
        ],
    )?;
    let paths: Vec<&str> = std::str::from_utf8(&paths)?.lines().collect();
    ensure!(paths.len() == 2, "missing reader Git directories");
    let mut writable = BTreeSet::new();
    for path in paths {
        let directory = Path::new(path);
        ensure!(
            directory.starts_with(home)
                && directory.canonicalize()? == directory
                && directory.is_dir()
                && fs::metadata(directory)?.uid() == 1000
                && !path.contains(char::is_whitespace),
            "foreign reader Git writable directory"
        );
        writable.insert(path.to_owned());
    }
    Ok(writable)
}

pub(super) fn recheck_fit(n: &mut Native, fit: &Value) -> Result<()> {
    let owners = fit["owners"]
        .as_object()
        .context("epoch 271 complete owners")?;
    ensure!(
        fresh(num(fit, "recorded_unix_seconds")?, now()?, 60).is_ok()
            && latest_completion()? == binding(&fit["completion"])?
            && listed_owners(n)? == owners.keys().cloned().collect(),
        "delivery capacity observation or owners changed"
    );
    for (unit, row) in owners {
        let actual = n.show_fields(unit, OWNER_FIELDS)?;
        live::same_owner(&row["systemd"], &actual)?;
        for field in ["AllowedCPUs", "MemoryMax", "MemorySwapMax"] {
            ensure!(
                actual[field] == row["systemd"][field],
                "delivery peer {unit} changed {field}"
            );
        }
        let pid = text(&actual, "MainPID")?.parse()?;
        ensure!(
            process_ticks(pid)? == num(row, "process_start_ticks")?,
            "delivery peer process changed"
        );
    }
    let (total, available_memory, available_disk) = live::resources_at(Path::new(FILESYSTEM))?;
    let capacity = &fit["capacity"];
    ensure!(
        available_disk >= num(capacity, "required_disk_bytes")?
            && total == num(capacity, "host_total_memory_bytes")?
            && available_memory >= num(capacity, "required_remaining_memory_bytes")?,
        "delivery prestart resource headroom fell below the fitted budget"
    );
    Ok(())
}

pub(super) fn dispatch(n: &mut Native, fit: &Bound, inventory: &Bound) -> Result<Bound> {
    let measured = fit.sealed()?;
    let quote = &measured["delivery_quote"];
    ensure!(
        measured["schema"] == SCHEMA
            && measured["capacity"]["fits"] == true
            && inventory_missing(&inventory.sealed()?)
            && prepare(n)? == *quote,
        "epoch 271 delivery requires the unchanged candidate, missing pair and fresh fit"
    );
    let state = Path::new(STATE);
    let view = Path::new(VIEW);
    let plan = binding(&quote["reader_plan"])?;
    let git_dirs = git_write_paths(n, &plan)?;
    let agent = ssh_agent(n)?;
    let image = std::env::current_exe()?;
    let prestart = Bound::new(&image, hash(&image)?);
    prestart.artifact()?;
    let prestart_path = image.to_str().context("epoch 271 verifier image path")?;
    ensure!(
        !prestart_path.contains(char::is_whitespace),
        "invalid prestart image path"
    );
    ensure!(
        fs::read_dir(PLAYBACK)?.next().is_none(),
        "epoch 271 playback scratch is already in use"
    );
    recheck_fit(n, &measured)?;
    for directory in [state, view, &state.join("receipts")] {
        fs::DirBuilder::new().mode(0o700).create(directory)?;
    }
    save(view, "epoch-271.jet", b"")?;
    let local_checksum = save(
        view,
        "epoch-271.jet.sha256",
        checksum(&quote["candidate"])?.as_bytes(),
    )?;
    let argv = uploader_argv(&plan);
    let booking_record = json!({
        "schema":"foundation-epoch271-delivery-booking-v1","epoch":271,"unit":UNIT,
        "handoff":quote["handoff"],"reader_plan":plan,"uploader":quote["uploader"],
        "storage_quote":fit,"fresh_authenticated_inventory":inventory,"local_checksum":local_checksum,
        "prestart":prestart,"staging_copy_required":false,"argv":argv,
    });
    let booking = save_json(state, "booking.json", &booking_record)?;
    File::open(state.parent().context("delivery parent")?)?.sync_all()?;

    let writable = git_dirs.into_iter().collect::<Vec<_>>().join(" ");
    let mut args = vec![
        "--quiet".to_owned(),
        format!("--unit={UNIT}"),
        "--service-type=exec".to_owned(),
        format!("--setenv=SSH_AUTH_SOCK={agent}"),
        AUTH.to_owned(),
        format!("--property=AllowedCPUs={CPUS}"),
        format!("--property=MemoryMax={MEMORY}"),
        "--property=MemorySwapMax=0".to_owned(),
        "--property=Delegate=no".to_owned(),
        "--property=Restart=no".to_owned(),
        "--property=KillMode=control-group".to_owned(),
        "--property=RuntimeMaxSec=2d".to_owned(),
        "--property=ProtectHome=read-only".to_owned(),
        "--property=ProtectSystem=strict".to_owned(),
        "--property=ProtectControlGroups=yes".to_owned(),
        "--property=NoNewPrivileges=yes".to_owned(),
        "--property=LimitCORE=0".to_owned(),
        "--property=UMask=0077".to_owned(),
        format!("--property=ReadWritePaths={STATE} {PLAYBACK} {writable}"),
        format!("--property=ReadOnlyPaths={VIEW}"),
        format!("--property=BindReadOnlyPaths={ARCHIVE}:{VIEW_ARCHIVE}"),
        format!(
            "--property=ExecStartPre={prestart_path} {CHECK_VIEW} {}",
            booking.sha256
        ),
        format!("--property=StandardOutput=append:{STATE}/operation.log"),
        "--property=StandardError=inherit".to_owned(),
        "--".to_owned(),
    ];
    args.extend(argv.iter().cloned());
    recheck_fit(n, &measured)?;
    n.run(
        "/usr/bin/systemd-run",
        &args.iter().map(String::as_str).collect::<Vec<_>>(),
    )?;

    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let invocation = text(&owner, "InvocationID")?;
    let pid = text(&owner, "MainPID")?.parse()?;
    live::finite_owner(&owner, UNIT, invocation, MEMORY)?;
    ensure!(
        owner["AllowedCPUs"] == CPUS,
        "epoch 271 uploader CPU scope changed"
    );
    let ticks = process_ticks(pid)?;
    active_mount(pid, &booking_record)?;
    live::same_owner(&owner, &n.show_fields(UNIT, OWNER_FIELDS)?)?;
    ensure!(
        process_ticks(pid)? == ticks,
        "epoch 271 uploader process changed"
    );
    let launch = save_json(
        state,
        "launch.json",
        &json!({
            "schema":"foundation-epoch271-current-reader-delivery-launch-v1",
            "booking":booking,"owner":owner,"process_start_ticks":ticks,"argv":argv,
        }),
    )?;
    save_json(
        state,
        "pipeline-claim.json",
        &json!({
            "epoch":271,"phase":"upload-readback","unit":UNIT,"invocation_id":invocation,
            "expected_exec_start":owner["ExecStart"],"evidence":[booking,launch],
        }),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_the_exact_missing_epoch_is_eligible() {
        let expected = json!({
            "schema":"jetstreamer-horizon-r2-inventory-v1","first_epoch":271,"last_epoch":271,
            "requested_epochs":1,"anomalies":0,
            "entries":[{"epoch":271,"state":"missing","archive_etag":null,"sidecar_sha256":null}],
        });
        assert!(inventory_missing(&expected));
        for (field, value) in [
            ("epoch", json!(272)),
            ("state", json!("archive-only")),
            ("archive_etag", json!("a-retained-object")),
            ("sidecar_sha256", json!("a-retained-sidecar")),
        ] {
            let mut changed = expected.clone();
            changed["entries"][0][field] = value;
            assert!(!inventory_missing(&changed));
        }
    }

    #[test]
    #[ignore = "requires an isolated systemd bind-mount fixture"]
    fn read_only_mount_binds_the_exact_single_link_archive() {
        let root = PathBuf::from(std::env::var_os("HORIZON_271_VIEW_FIXTURE").unwrap());
        let source = root.join("archive");
        let view = root.join("read-only");
        validate_mount(Path::new("/proc/self"), &source, &view).unwrap();
        assert!(validate_mount(Path::new("/proc/self"), &source, &root.join("writable")).is_err());
        assert!(validate_mount(Path::new("/proc/self"), &root.join("other"), &view).is_err());
        assert_eq!(fs::read(&source).unwrap(), fs::read(&view).unwrap());
        assert_eq!(fs::metadata(&source).unwrap().nlink(), 1);
    }
}
