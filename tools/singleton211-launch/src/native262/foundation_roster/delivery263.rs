//! Zero-copy delivery of the verified epoch 263 local cohort.
use super::*;
use std::os::unix::fs::DirBuilderExt;

pub(super) const UNIT: &str = "horizon-upload-263-current-reader-v1.service";
pub(super) const CPUS: &str = "16-23";
pub(super) const EXCLUSIVE: &str = "16-23,80-87";
pub(super) const MEMORY: u64 = 64 << 30;
pub(super) const RECEIPTS: u64 = 1 << 30;
pub(super) const SCHEMA: &str = "foundation-epoch263-delivery-roster-binding-v1";
pub(super) const QUOTE: &str = "--delivery263-quote";
pub(super) const START: &str = "--delivery263-start";
pub(super) const CHECK_VIEW: &str = "--delivery263-check-view";
const STATE: &str = "/var/lib/jetstreamer/horizon263-current-reader-delivery-v1";
const OUTPUT: &str = "/home/ubuntu/.jetstreamer-private/qualification-263-singleton-v1/output";
const PLAYBACK: &str = "/var/lib/jetstreamer/horizon258-263-cohort-terminal-v1/epoch-263/playback";
const PREPARATION: (&str, &str) = (
    "/var/lib/jetstreamer/horizon263-current-reader-delivery-prepare-v2/preparation.json",
    "6792816438d72f6151c646ce7c925271696afb05fc1bdf2f4bda5288aeeba541",
);

pub(super) fn claim() -> Result<Bound> {
    let path = Path::new(STATE).join("pipeline-claim.json");
    trusted_parents(&path)?;
    Ok(Bound::new(&path, hash(&path)?))
}

fn check_source(file: &Value, expected: &Path) -> Result<()> {
    ensure!(
        file["path"] == json!(expected),
        "foreign epoch 263 output path"
    );
    let (dev, ino, len, uid, mode, links, mtime, mtime_ns, ctime, ctime_ns) = identity(expected)?;
    ensure!(
        file["identity"]
            == json!({"device":dev,"inode":ino,"length":len,"uid":uid,"mode":mode,
            "gid":fs::symlink_metadata(expected)?.gid(),
            "link_count":links,"modified_seconds":mtime,"modified_nanoseconds":mtime_ns,
            "changed_seconds":ctime,"changed_nanoseconds":ctime_ns})
            && len > 0
            && uid == 1000
            && mode & 0o222 == 0
            && hex(text(file, "sha256")?, 64),
        "epoch 263 output identity changed"
    );
    Ok(())
}

fn candidate() -> Result<Value> {
    let prepared = Bound::new(PREPARATION.0, PREPARATION.1);
    let data = prepared.sealed()?;
    let handoff = binding(&data["previous_handoff"])?;
    let local = handoff.sealed()?;
    let completion = binding(&local["completion"])?.sealed()?;
    let seam = binding(&local["native_boundary"])?.sealed()?;
    let plan = binding(&data["reader_plan"])?;
    let read_plan = plan.sealed()?;
    let prior_plan = binding(&local["read_plan"])?.sealed()?;
    let expectation = binding(&read_plan["epoch_expectations"]["263"])?.sealed()?;
    let terminal = &completion["terminal"];
    let archive = &local["archive"];
    let checksum = &local["checksum"];
    ensure!(
        data["schema"] == "foundation-epoch263-compatible-current-reader-preparation-v1"
            && data["epoch"] == 263
            && data["admission_issued"] == false
            && data["archive_copy_bytes"] == 0
            && data["publication_authorized"] == false
            && local["schema"] == "foundation-epoch263-local-delivery-handoff-v1"
            && local["epoch"] == 263
            && local["publication_authorized"] == false
            && completion["schema"] == "foundation-epoch263-committed-guard-drain-v1"
            && completion["epoch"] == 263
            && completion["capacity_released"] == true
            && completion["producer"] == replay263::UNIT
            && completion["publication_authorized"] == false
            && local["terminal"] == *terminal
            && terminal["state"] == "local-cohort-committed"
            && terminal["invocation_id"] == completion["invocation_id"]
            && terminal["archive"] == *archive
            && terminal["sidecar"] == *checksum
            && seam["schema"] == "foundation-epoch262-263-adjacent-boundary-v1"
            && seam["verified"] == true
            && seam["publication_authorized"] == false
            && seam["right_closure"] == local["completion"]
            && read_plan["schema"] == "horizon-current-reader-plan-v1"
            && read_plan["threads"] == 8
            && read_plan["scratch_directory"] == PLAYBACK
            && read_plan["epoch_expectations"]
                .as_object()
                .is_some_and(|rows| rows.len() == 1)
            && expectation["epoch"] == 263
            && read_plan["epoch_expectations"] == prior_plan["epoch_expectations"]
            && read_plan["pipeline"] == prior_plan["pipeline"]
            && read_plan["full_verifier"] == prior_plan["full_verifier"],
        "epoch 263 needs the exact committed pair, boundary and current reader"
    );
    let output = Path::new(OUTPUT);
    check_source(archive, &output.join("epoch-263.jet"))?;
    let checksum_path = output.join("epoch-263.jet.sha256");
    check_source(checksum, &checksum_path)?;
    let expected = format!("{}  epoch-263.jet\n", text(archive, "sha256")?);
    let digest = text(checksum, "sha256")?;
    ensure!(
        num(&checksum["identity"], "length")? <= 256
            && fs::read(&checksum_path)? == expected.as_bytes()
            && hash(&checksum_path)? == digest,
        "epoch 263 local checksum changed"
    );
    let uploader = Bound::new(delivery271::UPLOADER.0, delivery271::UPLOADER.1);
    uploader.artifact()?;
    Ok(
        json!({"handoff":handoff,"preparation":prepared,"archive":archive,"checksum":checksum,
        "reader_plan":plan,"uploader":uploader,"producer_unit":UNIT,"archive_copy_bytes":0,
        "delivery_memory_max_bytes":MEMORY,"receipt_scratch_maximum_bytes":RECEIPTS,
        "publication_authorized":false}),
    )
}

pub(super) fn prepare(n: &mut Native) -> Result<Value> {
    for unit in [
        replay263::UNIT.to_owned(),
        format!("{}.service", replay263::GUARD),
    ] {
        let owner = n.show_fields(&unit, "ActiveState,MainPID,ControlPID,ControlGroup,Job")?;
        ensure!(
            matches!(owner["ActiveState"].as_str(), Some("inactive" | "failed"))
                && owner["MainPID"] == "0"
                && owner["ControlPID"] == "0"
                && owner["ControlGroup"] == ""
                && owner["Job"] == ""
                && !Path::new("/sys/fs/cgroup/system.slice")
                    .join(&unit)
                    .exists(),
            "epoch 263 producer or guard still owns the output"
        );
    }
    let timer = n.show_fields(&format!("{}.timer", replay263::GUARD), "ActiveState,Job")?;
    ensure!(
        timer["ActiveState"] == "inactive" && timer["Job"] == "",
        "epoch 263 timer not drained"
    );
    candidate()
}

fn argv(plan: &Bound) -> Result<Vec<String>> {
    Ok([
        delivery271::UPLOADER.0,
        "sync",
        OUTPUT,
        "--epochs",
        "263-263",
        "--concurrency",
        "1",
        "--receipt-directory",
        &format!("{STATE}/receipts"),
        "--current-reader-plan",
        plan.path.to_str().context("epoch 263 reader plan path")?,
        "--current-reader-plan-sha256",
        &plan.sha256,
    ]
    .map(str::to_owned)
    .to_vec())
}

pub(super) fn booked(booking: &Value, fit: &Value, launch: &Value) -> Result<bool> {
    let quote = &fit["delivery_quote"];
    let plan = binding(&booking["reader_plan"])?;
    let inventory = binding(&booking["fresh_authenticated_inventory"])?.sealed()?;
    let terminal = binding(&booking["closed_producer"])?;
    let handoff = binding(&quote["handoff"])?.sealed()?;
    Ok(quote == &candidate()?
        && booking["handoff"] == quote["handoff"]
        && terminal.path == Path::new(STATE).join("producer-terminal.json")
        && terminal.sealed()? == handoff["terminal"]
        && booking["reader_plan"] == quote["reader_plan"]
        && booking["uploader"] == quote["uploader"]
        && fit["epoch"] == 263
        && fit["schema"] == SCHEMA
        && fit["capacity"]["fits"] == true
        && fit["capacity"]["candidate_disk_bytes"] == RECEIPTS
        && fit["capacity"]["candidate_total_memory_bytes"] == MEMORY
        && fit["capacity"]["cpus"] == "16 17 18 19 20 21 22 23"
        && delivery271::inventory_missing_for(&inventory, 263)
        && booking["staging_copy_required"] == false
        && booking["argv"] == json!(argv(&plan)?)
        && launch["argv"] == booking["argv"])
}

fn check_mounts(process: &Path) -> Result<()> {
    for name in ["epoch-263.jet", "epoch-263.jet.sha256"] {
        let path = Path::new(OUTPUT).join(name);
        delivery271::validate_mount(process, &path, &path)?;
    }
    Ok(())
}

pub(super) fn check_view(digest: &str) -> Result<()> {
    let booking = Bound::new(Path::new(STATE).join("booking.json"), digest).sealed()?;
    let fit = binding(&booking["storage_quote"])?.sealed()?;
    ensure!(
        booked(&booking, &fit, &booking)?,
        "epoch 263 binding changed before exec"
    );
    check_mounts(Path::new("/proc/self"))
}

pub(super) fn active_mount(pid: u64, booking: &Value) -> Result<()> {
    let process = PathBuf::from(format!("/proc/{pid}"));
    let command = argv(&binding(&booking["reader_plan"])?)?.join("\0") + "\0";
    ensure!(
        fs::read_link(process.join("exe"))? == Path::new(delivery271::UPLOADER.0)
            && fs::read(process.join("cmdline"))? == command.as_bytes(),
        "epoch 263 live delivery executable or arguments changed"
    );
    check_mounts(&process)
}

pub(super) fn dispatch(n: &mut Native, fit: &Bound) -> Result<Bound> {
    let measured = fit.sealed()?;
    let quote = &measured["delivery_quote"];
    let state = Path::new(STATE);
    ensure!(
        measured["schema"] == SCHEMA
            && measured["capacity"]["fits"] == true
            && quote == &prepare(n)?,
        "epoch 263 delivery requires an unchanged candidate and fresh fit"
    );
    let cadence = n.show_fields(
        "foundation-publication-cadence-v222.service",
        "ExecStart,ActiveState,Job",
    )?;
    ensure!(
        cadence["ActiveState"] == "inactive"
            && cadence["Job"] == ""
            && (delivery271::cycle_matches(
                text(&cadence, "ExecStart")?,
                "cycle-epoch263-ordinary-delivery-v1.py",
                "/var/lib/jetstreamer/horizon263-ordinary-delivery-cadence-v1/acceptance.json",
                "foundation-epoch263-ordinary-delivery-cadence-v1"
            )? || delivery271::retained229_cycle_matches(text(&cadence, "ExecStart")?)?
                || delivery271::retained258_cycle_matches(text(&cadence, "ExecStart")?)?),
        "epoch 263 delivery needs its installed fleet observer cadence"
    );
    absent(state)?;
    ensure!(
        fs::read_dir(PLAYBACK)?.next().is_none(),
        "epoch 263 playback scratch is in use"
    );
    let inventory: Value = serde_json::from_slice(&n.run(
        "/usr/bin/systemd-run",
        &[
            "--quiet",
            "--wait",
            "--pipe",
            "--collect",
            delivery271::AUTH,
            "--property=MemoryMax=256M",
            "--property=MemorySwapMax=0",
            "--property=RuntimeMaxSec=12s",
            "--setenv=TOKIO_WORKER_THREADS=2",
            "--",
            delivery271::UPLOADER.0,
            "inventory",
            STATE,
            "--epochs",
            "263-263",
        ],
    )?)?;
    ensure!(
        delivery271::inventory_missing_for(&inventory, 263),
        "epoch 263 canonical pair is not missing"
    );
    let inventory = save_json(&n.root, "launch-inventory.json", &inventory)?;
    let plan = binding(&quote["reader_plan"])?;
    let writable = delivery271::git_write_paths(n, &plan)?
        .into_iter()
        .collect::<Vec<_>>()
        .join(" ");
    let agent = delivery271::ssh_agent(n)?;
    let image = std::env::current_exe()?;
    let prestart = Bound::new(&image, hash(&image)?);
    prestart.artifact()?;
    let check_image = image.to_str().context("epoch 263 prestart image path")?;
    ensure!(
        !check_image.contains(char::is_whitespace),
        "unsafe epoch 263 prestart executable path"
    );
    delivery271::recheck_fit(n, &measured)?;
    for directory in [state, &state.join("receipts")] {
        fs::DirBuilder::new().mode(0o700).create(directory)?;
    }
    let argv = argv(&plan)?;
    let handoff = binding(&quote["handoff"])?.sealed()?;
    let terminal = save_json(state, "producer-terminal.json", &handoff["terminal"])?;
    let record = json!({"schema":"foundation-epoch263-delivery-booking-v1","epoch":263,"unit":UNIT,
        "handoff":quote["handoff"],"reader_plan":plan,"uploader":quote["uploader"],"storage_quote":fit,
        "closed_producer":terminal,
        "fresh_authenticated_inventory":inventory,"prestart":prestart,"staging_copy_required":false,"argv":argv});
    let booking = save_json(state, "booking.json", &record)?;
    File::open(state.parent().context("epoch 263 state parent")?)?.sync_all()?;
    delivery271::recheck_fit(n, &measured)?;
    let mut options = vec![
        "--quiet".to_owned(),
        format!("--unit={UNIT}"),
        "--service-type=exec".to_owned(),
        format!("--setenv=SSH_AUTH_SOCK={agent}"),
        delivery271::AUTH.to_owned(),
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
        format!(
            "--property=BindReadOnlyPaths={OUTPUT}/epoch-263.jet {OUTPUT}/epoch-263.jet.sha256"
        ),
        format!(
            "--property=ExecStartPre={check_image} {CHECK_VIEW} {}",
            booking.sha256
        ),
        format!("--property=StandardOutput=append:{STATE}/operation.log"),
        "--property=StandardError=inherit".to_owned(),
        "--".to_owned(),
    ];
    options.extend(argv.iter().cloned());
    n.run(
        "/usr/bin/systemd-run",
        &options.iter().map(String::as_str).collect::<Vec<_>>(),
    )?;
    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let invocation = text(&owner, "InvocationID")?;
    let pid = text(&owner, "MainPID")?.parse()?;
    live::finite_owner(&owner, UNIT, invocation, MEMORY)?;
    ensure!(
        owner["AllowedCPUs"] == CPUS,
        "epoch 263 uploader CPU scope changed"
    );
    let ticks = process_ticks(pid)?;
    active_mount(pid, &record)?;
    live::same_owner(&owner, &n.show_fields(UNIT, OWNER_FIELDS)?)?;
    ensure!(
        process_ticks(pid)? == ticks,
        "epoch 263 uploader process changed"
    );
    let launch = save_json(
        state,
        "launch.json",
        &json!({
            "schema":"foundation-epoch263-current-reader-delivery-launch-v1",
            "booking":booking,"owner":owner,"process_start_ticks":ticks,"argv":argv
        }),
    )?;
    save_json(
        state,
        "pipeline-claim.json",
        &json!({"epoch":263,"phase":"upload-readback","unit":UNIT,
        "invocation_id":invocation,"expected_exec_start":owner["ExecStart"],"evidence":[booking,launch]}),
    )
}
