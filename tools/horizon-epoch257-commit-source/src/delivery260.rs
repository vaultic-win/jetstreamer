//! Admit the closed epoch 260 pair to the current-reader uploader.
use super::*;
use crate::handoff252::delivery::{recheck_fit, register, write_json};
use crate::handoff252::{guard_drained, pinned_json, properties, receipt_lock};
use crate::handoff262::{
    cadence_lock,
    delivery::{check_file, check_reader_evidence, git_directory},
};
use std::{env, os::unix::fs::FileTypeExt};

const UNIT: &str = "horizon-upload-260-current-reader-v1.service";
const STATE: &str = "/var/lib/jetstreamer/horizon260-current-reader-delivery-v1";
const RELEASE: &str = "/home/sol/.jetstreamer-private/horizon260-delivery-fleet-v1/acceptance.json";
const HANDOFF: &str = "/var/lib/jetstreamer/horizon260-local-delivery-handoff-v1/completion.json";
const HANDOFF_SHA: &str = "370f2574b0e668dbc0ee789c461034ca2dc7eab921911ef723aadc11e0f02c81";
const PROFILE: &str =
    "/var/lib/jetstreamer/horizon260-local-delivery-handoff-v1/reader-profile-equivalence.json";
const PROFILE_SHA: &str = "ab054458677d76e8e18f98e6bd5bbcb6c358e3aa62fb5cc354ae1c3a73d3d73c";
const PLAN: &str =
    "/var/lib/jetstreamer/horizon260-current-reader-preparation-v1/epoch-260-plan.json";
const PLAN_SHA: &str = "63332b9f4dede410d96cb2ba9f7b20a06771a34f4d42ef5b807c993a878e73e8";
const UPLOADER: &str =
    "/home/sol/.jetstreamer-private/horizon-r2-reader-example-equivalence-v1/jetstreamer-r2";
const UPLOADER_SHA: &str = "0e707d8da4d33f006d6be030eb4733331b10b631b217e68473700ec8d7ae732b";
const AUTH: &str = "EnvironmentFile=/etc/jetstreamer/horizon-r2-upload.env";
const RUN: &str = "/usr/bin/systemd-run";
const TIMER: &str = "horizon-260-singleton-protective-v1.timer";
const GUARD: &str = "horizon-260-singleton-protective-v1.service";

fn text<'a>(value: &'a Value, field: &str) -> Result<&'a str> {
    value[field]
        .as_str()
        .with_context(|| format!("missing {field}"))
}

pub(super) fn launch(quote_path: &Path, quote_sha: &str, release_sha: &str) -> Result<Value> {
    ensure!(
        unsafe { libc::geteuid() } == 0
            && env::var("CODEX_THREAD_ID").as_deref() == Ok("01a1f8f4-293b-7a91-a36e-2e7658bba721"),
        "epoch 260 delivery requires the Foundation controller"
    );
    ensure!(
        quote_path
            .file_name()
            .is_some_and(|name| name == "roster.json")
            && quote_path
                .parent()
                .is_some_and(|directory| directory.parent()
                    == Some(Path::new("/var/lib/jetstreamer"))
                    && directory
                        .file_name()
                        .and_then(|name| name.to_str())
                        .is_some_and(|name| name.starts_with("horizon262-foundation-roster-"))),
        "epoch 260 delivery quote path is outside the roster"
    );
    let _lock = cadence_lock()?;
    let release = pinned_json(RELEASE, release_sha)?;
    let read_plan = json!({"path":PLAN,"sha256":PLAN_SHA});
    let profile = json!({"path":PROFILE,"sha256":PROFILE_SHA});
    let reference = json!({"path":HANDOFF,"sha256":HANDOFF_SHA});
    ensure!(
        release["schema"] == "foundation-epoch260-delivery-fleet-release-v1"
            && release["epoch"] == 260
            && release["publication_authorized"] == false
            && release["reader_plan"] == read_plan
            && release["profile_equivalence"] == profile,
        "foreign epoch 260 delivery deployment"
    );
    check_file(&release["runner"], &env::current_exe()?, 16 << 20)?;
    let control = Path::new("/var/lib/jetstreamer/horizon-seven-publication-controller-v222");
    for (field, name) in [
        ("controller", "cycle.py"),
        ("delivery_adapter", "delivery261.py"),
    ] {
        check_file(&release[field], &control.join(name), 1 << 20)?;
    }
    let quote = pinned_json(quote_path.to_str().context("quote path")?, quote_sha)?;
    let fit = &quote["capacity"];
    ensure!(
        quote["schema"] == "foundation-epoch260-delivery-roster-binding-v1"
            && quote["epoch"] == 260
            && quote["admission_issued"] == false
            && fit["candidate_disk_bytes"] == (1u64 << 30)
            && fit["candidate_total_memory_bytes"] == (64u64 << 30)
            && fit["cpus"] == "24 25 26 27 28 29 30 31"
            && quote["delivery_quote"]["producer_unit"] == UNIT
            && quote["delivery_quote"]["handoff"] == reference
            && quote["delivery_quote"]["archive_copy_bytes"] == 0,
        "epoch 260 delivery quote scope changed"
    );
    let state = Path::new(STATE);
    let _output = receipt_lock(state)?;
    let handoff = pinned_json(HANDOFF, HANDOFF_SHA)?;
    let prepared = pinned_json(PROFILE, PROFILE_SHA)?;
    let plan = pinned_json(PLAN, PLAN_SHA)?;
    let terminal = collect(&EPOCH_260)?;
    ensure!(
        properties(TIMER, "ActiveState,Job")? == json!({"ActiveState":"inactive","Job":""})
            && guard_drained(
                &properties(GUARD, "ActiveState,MainPID,ControlPID,ControlGroup,Job")?,
                GUARD
            ),
        "epoch 260 replay guard has not drained"
    );
    ensure!(
        handoff["terminal"] == terminal
            && handoff["read_plan"] == read_plan
            && prepared["handoff"] == reference
            && prepared["plan"] == read_plan
            && prepared["threads"] == 8
            && prepared["verified_fixture_slots"] == 432000
            && terminal["archive"]["identity"]["length"]
                .as_u64()
                .zip(plan["maximum_archive_bytes"].as_u64())
                .is_some_and(|(length, limit)| length <= limit),
        "the exact committed epoch 260 pair or reader changed"
    );
    check_reader_evidence(&plan, 260)?;
    let uploader = json!({"path":UPLOADER,"sha256":UPLOADER_SHA});
    check_file(&uploader, Path::new(UPLOADER), 128 << 20)?;
    let source = format!("{}/output", EPOCH_260.run);
    let receipts = state.join("receipts");
    let receipts_name = receipts.to_str().context("receipt path")?;
    let args = [
        UPLOADER,
        "sync",
        &source,
        "--epochs",
        "260-260",
        "--concurrency",
        "1",
        "--receipt-directory",
        receipts_name,
        "--current-reader-plan",
        PLAN,
        "--current-reader-plan-sha256",
        PLAN_SHA,
    ];
    let booking_path = state.join("booking.json");
    if booking_path.try_exists()? {
        let (bytes, _) = read_bound(&booking_path, 1 << 20, 0)?;
        let booking: Value = serde_json::from_slice(&bytes)?;
        ensure!(
            booking["epoch"] == 260
                && booking["unit"] == UNIT
                && booking["handoff"] == reference
                && booking["reader_plan"] == read_plan
                && booking["argv"] == json!(args)
                && booking["deployment"] == json!({"path":RELEASE,"sha256":release_sha}),
            "different epoch 260 booking already exists"
        );
        let booking = json!({"path":booking_path,"sha256":sha256(&bytes)});
        let path = state.join("pipeline-claim.json");
        if path.try_exists()? {
            let (bytes, _) = read_bound(&path, 1 << 20, 0)?;
            let claim: Value = serde_json::from_slice(&bytes)?;
            ensure!(
                claim["epoch"] == 260 && claim["unit"] == UNIT && claim["evidence"][0] == booking,
                "different epoch 260 delivery claim exists"
            );
            return Ok(json!({"path":path,"sha256":sha256(&bytes)}));
        }
        return register(state, booking, &args, 260, UNIT);
    }
    ensure!(
        properties(UNIT, "LoadState,ActiveState,MainPID,Job")?
            == json!({"LoadState":"not-found","ActiveState":"inactive","MainPID":"0","Job":""}),
        "an epoch 260 delivery owner already exists"
    );
    recheck_fit(&quote, &EPOCH_260)?;
    let socket = env::var("SSH_AUTH_SOCK").context("missing reader SSH agent")?;
    let meta = fs::symlink_metadata(&socket)?;
    ensure!(
        meta.file_type().is_socket() && meta.uid() == 1000,
        "reader SSH agent changed"
    );
    let repository = text(&plan, "repository")?;
    let git = git_directory(repository, "--git-dir")?;
    let common = git_directory(repository, "--git-common-dir")?;
    let inventory: Value = serde_json::from_slice(&command(
        RUN,
        &[
            "--quiet",
            "--wait",
            "--pipe",
            "--collect",
            "--unit=foundation-260-delivery-inventory",
            &format!("--property={AUTH}"),
            "--setenv=TOKIO_WORKER_THREADS=2",
            "--",
            UPLOADER,
            "inventory",
            &source,
            "--epochs",
            "260-260",
        ],
    )?)?;
    ensure!(
        inventory["schema"] == "jetstreamer-horizon-r2-inventory-v1"
            && inventory["anomalies"] == 0
            && inventory["entries"]
                .as_array()
                .is_some_and(|rows| rows.len() == 1
                    && rows[0]["epoch"] == 260
                    && rows[0]["state"] == "missing"),
        "epoch 260 canonical pair is no longer absent"
    );
    let _ = receipt_lock(&receipts)?;
    let playback = Path::new(text(&plan, "scratch_directory")?);
    let _ = receipt_lock(playback)?;
    let log = state.join("operation.log");
    let props = [
        "Type=exec".into(),
        "User=root".into(),
        "Restart=no".into(),
        "KillMode=control-group".into(),
        "RuntimeMaxSec=2d".into(),
        "AllowedCPUs=24-31".into(),
        "MemoryMax=64G".into(),
        "MemorySwapMax=0".into(),
        "ProtectHome=read-only".into(),
        "ProtectSystem=strict".into(),
        "NoNewPrivileges=yes".into(),
        "LimitCORE=0".into(),
        "UMask=0077".into(),
        AUTH.into(),
        format!("ReadOnlyPaths={source}"),
        format!(
            "ReadWritePaths={STATE} {} {} {}",
            playback.display(),
            git.display(),
            common.display()
        ),
        format!("StandardOutput=append:{}", log.display()),
        "StandardError=inherit".into(),
    ];
    recheck_fit(&quote, &EPOCH_260)?;
    let closed = write_json(&state.join("producer-terminal.json"), &terminal)?;
    let inventory = write_json(&state.join("authenticated-missing-pair.json"), &inventory)?;
    let booking = write_json(
        &booking_path,
        &json!({
            "schema":"foundation-epoch260-delivery-booking-v1","epoch":260,"unit":UNIT,
            "closed_producer":closed,"handoff":reference,"storage_quote":{"path":quote_path,"sha256":quote_sha},
            "reader_plan":read_plan,"uploader":uploader,"authenticated_missing_pair":inventory,
            "staging_copy_required":false,"launch_properties":props,
            "deployment":{"path":RELEASE,"sha256":release_sha},"argv":args
        }),
    )?;
    let mut argv = vec![
        format!("--unit={UNIT}"),
        format!("--setenv=SSH_AUTH_SOCK={socket}"),
    ];
    argv.extend(
        props
            .iter()
            .map(|property| format!("--property={property}")),
    );
    argv.push("--".into());
    argv.extend(args.iter().map(|arg| (*arg).to_owned()));
    command(RUN, &argv.iter().map(String::as_str).collect::<Vec<_>>())?;
    register(state, booking, &args, 260, UNIT)
}
