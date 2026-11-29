//! Admit the closed epoch 262 pair to the ordinary current-reader uploader.
use super::*;
use crate::handoff252::delivery::{recheck_fit, register, write_json};
use std::{env, os::unix::fs::FileTypeExt, path::PathBuf};

const UNIT: &str = "horizon-upload-262-current-reader-v2.service";
const STATE: &str = "/var/lib/jetstreamer/horizon262-current-reader-delivery-v2";
const RELEASE: &str = "/home/sol/.jetstreamer-private/horizon262-delivery-fleet-v4/acceptance.json";
const PRIOR_UNIT: &str = "horizon-upload-262-current-reader-v1.service";
const PRIOR_STATE: &str = "/var/lib/jetstreamer/horizon262-current-reader-delivery-v1";
const REPAIR: &str = "/var/lib/jetstreamer/horizon262-current-reader-delivery-v1/failed-plan-evidence-v1/completion.json";
const REPAIR_SHA: &str = "47db5e0f076aab6721c299b7b798121c29f80a9ae8d4b6a85c2f594d0d39eff6";
const DEPLOYMENT_SCHEMA: &str = "foundation-epoch262-delivery-fleet-release-v1";
const CONTROLLER: &str = "/var/lib/jetstreamer/horizon-seven-publication-controller-v222";
const THREAD: &str = "01a1f8f4-293b-7a91-a36e-2e7658bba721";
const RUN: &str = "/usr/bin/systemd-run";
const AUTH: &str = "EnvironmentFile=/etc/jetstreamer/horizon-r2-upload.env";
const PLAN: &str =
    "/var/lib/jetstreamer/horizon262-current-reader-preparation-v1/epoch-262-plan.json";
const PLAN_SHA: &str = "a8718fb62b04f6d2f13b3bbccfb99be7b48fe607c0d273cb8014fbbdc0ce4efe";
const QUALIFICATION: &str =
    "/var/lib/jetstreamer/horizon262-ordinary-eight-thread-reader-qualification-v1/acceptance.json";
const QUALIFICATION_SHA: &str = "344e65425ef0737846ac53016abeb1ded36c361c6d96864cd1e1da9992d011ed";
const UPLOADER: &str =
    "/home/sol/.jetstreamer-private/horizon-r2-reader-example-equivalence-v1/jetstreamer-r2";
const UPLOADER_SHA: &str = "0e707d8da4d33f006d6be030eb4733331b10b631b217e68473700ec8d7ae732b";

fn text<'a>(value: &'a Value, field: &str) -> Result<&'a str> {
    value[field]
        .as_str()
        .with_context(|| format!("missing {field}"))
}

pub(crate) fn check_file(binding: &Value, path: &Path, limit: u64) -> Result<()> {
    ensure!(
        binding["path"] == json!(path)
            && fs::symlink_metadata(path)?.mode() & 0o222 == 0
            && binding["sha256"] == sha256(&read_bound(path, limit, 0)?.0),
        "epoch 262 delivery deployment changed at {}",
        path.display()
    );
    Ok(())
}

pub(crate) fn check_reader_evidence(plan: &Value, epoch: u64) -> Result<()> {
    // The sealed Horizon pipeline includes all plugin code and is larger than
    // the other reader artifacts and metadata.
    for (key, maximum_bytes) in [
        ("pipeline", 512 << 20),
        ("full_verifier", 128 << 20),
        ("qualification", 1 << 20),
    ] {
        let item = &plan[key];
        check_file(item, Path::new(text(item, "path")?), maximum_bytes)?;
    }
    let signed = &plan["qualification"];
    let qualification = pinned_json(text(signed, "path")?, text(signed, "sha256")?)?;
    let boundary = &plan["epoch_expectations"][epoch.to_string()];
    check_file(boundary, Path::new(text(boundary, "path")?), 1 << 20)?;
    let expected = pinned_json(text(boundary, "path")?, text(boundary, "sha256")?)?;
    for field in [&qualification["source_build_evidence"], &expected["independent_evidence"]] {
        for binding in field.as_array().context("current-reader evidence list")? {
            check_file(binding, Path::new(text(binding, "path")?), 128 << 20)?;
        }
    }
    Ok(())
}

fn verify_prior_failure(plan: &Value) -> Result<Value> {
    let repaired = pinned_json(REPAIR, REPAIR_SHA)?;
    let reference = &repaired["intent"];
    let failed = pinned_json(text(reference, "path")?, text(reference, "sha256")?)?;
    let terminal = properties(
        PRIOR_UNIT,
        "Id,ActiveState,SubState,InvocationID,MainPID,ExecMainStatus,Result,Job,ControlGroup",
    )?;
    let claim = &failed["failed_claim"];
    let claim_path = format!("{PRIOR_STATE}/pipeline-claim.json");
    let original = pinned_json(&claim_path, text(claim, "sha256")?)?;
    ensure!(
        repaired["schema"] == "foundation-epoch262-reader-evidence-repair-v1"
            && repaired["epoch"] == 262
            && repaired["retry_admitted"] == false
            && failed["plan"] == *plan
            && claim["path"] == claim_path
            && original["unit"] == PRIOR_UNIT
            && original["invocation_id"] == terminal["InvocationID"]
            && terminal == failed["failed_terminal"]
            && terminal["ActiveState"] == "failed"
            && terminal["MainPID"] == "0"
            && terminal["Result"] == "exit-code"
            && terminal["ControlGroup"] == ""
            && terminal["Job"] == "",
        "epoch 262 retry requires the exact drained reader-evidence failure"
    );
    Ok(json!({"path":REPAIR,"sha256":REPAIR_SHA}))
}

fn deployment(digest: &str) -> Result<Value> {
    let release = pinned_json(RELEASE, digest)?;
    ensure!(
        release["schema"] == DEPLOYMENT_SCHEMA
            && release["epoch"] == 262
            && release["publication_authorized"] == false
            && release["reader_plan"] == json!({"path":PLAN,"sha256":PLAN_SHA}),
        "foreign epoch 262 delivery release"
    );
    check_file(&release["runner"], &env::current_exe()?, 16 << 20)?;
    for field in ["observer", "fleet", "roster"] {
        let image = &release[field];
        check_file(image, Path::new(text(image, "path")?), 128 << 20)?;
    }
    for (field, name) in [
        ("controller", "cycle.py"),
        ("native_binding", "native_binding_replays.py"),
        ("delivery_adapter", "delivery261.py"),
    ] {
        check_file(&release[field], &Path::new(CONTROLLER).join(name), 1 << 20)?;
    }
    Ok(json!({"path":RELEASE,"sha256":digest}))
}

pub(crate) fn git_directory(repository: &str, flag: &str) -> Result<PathBuf> {
    let raw = command(
        "/usr/sbin/runuser",
        &[
            "-u",
            "ubuntu",
            "--",
            "/usr/bin/git",
            "-C",
            repository,
            "rev-parse",
            "--path-format=absolute",
            flag,
        ],
    )?;
    let path = PathBuf::from(std::str::from_utf8(&raw)?.trim());
    let metadata = fs::symlink_metadata(&path)?;
    ensure!(
        path.canonicalize()? == path
            && metadata.is_dir()
            && metadata.uid() == 1000
            && path.starts_with("/home/ubuntu/workspace/jetstreamer/.git")
            && !path
                .as_os_str()
                .as_encoded_bytes()
                .iter()
                .any(u8::is_ascii_whitespace),
        "epoch 262 reader Git metadata scope changed"
    );
    Ok(path)
}

pub(crate) fn launch(quote_path: &Path, quote_sha: &str, release_sha: &str) -> Result<Value> {
    ensure!(
        unsafe { libc::geteuid() } == 0 && env::var("CODEX_THREAD_ID").as_deref() == Ok(THREAD),
        "epoch 262 delivery requires the Foundation controller"
    );
    ensure!(
        quote_path
            .file_name()
            .is_some_and(|name| name == "roster.json")
            && quote_path.parent().is_some_and(|name| name.parent()
                == Some(Path::new("/var/lib/jetstreamer"))
                && name
                    .file_name()
                    .and_then(|name| name.to_str())
                    .is_some_and(|name| name.starts_with("horizon262-foundation-roster-"))),
        "epoch 262 delivery quote path is outside the roster"
    );
    let _cadence = cadence_lock()?;
    let release = deployment(release_sha)?;
    let quote = pinned_json(quote_path.to_str().context("quote path")?, quote_sha)?;
    let fit = &quote["capacity"];
    let reference = &quote["delivery_quote"]["handoff"];
    ensure!(
        quote["schema"] == "foundation-epoch262-delivery-roster-binding-v1"
            && quote["epoch"] == 262
            && quote["admission_issued"] == false
            && fit["candidate_disk_bytes"] == (1u64 << 30)
            && fit["candidate_total_memory_bytes"] == (64u64 << 30)
            && fit["cpus"] == "24 25 26 27 28 29 30 31"
            && quote["delivery_quote"]["producer_unit"] == UNIT
            && quote["delivery_quote"]["archive_copy_bytes"] == 0
            && reference["path"] == format!("{DIRECTORY}/completion.json"),
        "epoch 262 delivery quote scope changed"
    );
    let handoff = pinned_json(text(reference, "path")?, text(reference, "sha256")?)?;
    let terminal = collect(&EPOCH_262)?;
    let read_plan = json!({"path":PLAN,"sha256":PLAN_SHA});
    let plan = pinned_json(PLAN, PLAN_SHA)?;
    let prior_failure = verify_prior_failure(&read_plan)?;
    check_reader_evidence(&plan, 262)?;
    let qualification = pinned_json(QUALIFICATION, QUALIFICATION_SHA)?;
    let timer = properties(TIMER, "ActiveState,Job")?;
    ensure!(
        handoff["schema"] == "foundation-epoch262-local-delivery-handoff-v1"
            && handoff["terminal"] == terminal
            && terminal["state"] == "local-cohort-committed"
            && handoff["read_plan"] == read_plan
            && qualification["target_epoch"] == 262
            && qualification["proposed_plan"] == read_plan
            && qualification["threads"] == plan["threads"]
            && terminal["archive"]["identity"]["length"]
                .as_u64()
                .zip(plan["maximum_archive_bytes"].as_u64())
                .is_some_and(|(length, max)| length <= max)
            && timer == json!({"ActiveState":"inactive","Job":""})
            && guard_drained(
                &properties(GUARD, "ActiveState,MainPID,ControlPID,ControlGroup,Job")?,
                GUARD
            ),
        "epoch 262 delivery requires the unchanged committed pair and drained guard"
    );
    let uploader = json!({"path":UPLOADER,"sha256":UPLOADER_SHA});
    check_file(&uploader, Path::new(UPLOADER), 128 << 20)?;
    let state = Path::new(STATE);
    let _output = receipt_lock(state)?;
    let source = format!("{}/output", EPOCH_262.run);
    let receipts = state.join("receipts");
    let receipts_name = receipts.to_str().context("receipt path")?;
    let args = [
        UPLOADER,
        "sync",
        &source,
        "--epochs",
        "262-262",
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
        let prior: Value = serde_json::from_slice(&bytes)?;
        ensure!(
            prior["schema"] == "foundation-epoch262-delivery-booking-v1"
                && prior["handoff"] == *reference
                && prior["reader_plan"] == read_plan
                && prior["argv"] == json!(args)
                && prior["prior_failure"] == prior_failure
                && prior["deployment"] == release,
            "different epoch 262 booking already exists"
        );
        let claim = state.join("pipeline-claim.json");
        if claim.try_exists()? {
            let (body, _) = read_bound(&claim, 1 << 20, 0)?;
            let old: Value = serde_json::from_slice(&body)?;
            ensure!(
                old["unit"] == UNIT
                    && old["epoch"] == 262
                    && old["evidence"][0] == json!({"path":booking_path,"sha256":sha256(&bytes)}),
                "foreign epoch 262 delivery claim"
            );
            return Ok(json!({"path":claim,"sha256":sha256(&body)}));
        }
        return register(
            state,
            json!({"path":booking_path,"sha256":sha256(&bytes)}),
            &args,
            262,
            UNIT,
        );
    }
    ensure!(
        properties(UNIT, "LoadState,ActiveState,MainPID,Job")?
            == json!({"LoadState":"not-found","ActiveState":"inactive","MainPID":"0","Job":""}),
        "epoch 262 uploader already exists"
    );
    recheck_fit(&quote, &EPOCH_262)?;
    let socket = env::var("SSH_AUTH_SOCK").context("missing reader SSH agent")?;
    let meta = fs::symlink_metadata(&socket)?;
    ensure!(
        meta.file_type().is_socket() && meta.uid() == 1000,
        "epoch 262 reader SSH agent changed"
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
            "--unit=foundation-262-delivery-inventory",
            &format!("--property={AUTH}"),
            "--setenv=TOKIO_WORKER_THREADS=2",
            "--",
            UPLOADER,
            "inventory",
            &source,
            "--epochs",
            "262-262",
        ],
    )?)?;
    ensure!(
        inventory["schema"] == "jetstreamer-horizon-r2-inventory-v1"
            && inventory["anomalies"] == 0
            && inventory["entries"]
                .as_array()
                .is_some_and(|rows| rows.len() == 1
                    && rows[0]["epoch"] == 262
                    && rows[0]["state"] == "missing"),
        "epoch 262 canonical pair is no longer absent"
    );
    let _ = receipt_lock(&receipts)?;
    let playback = Path::new(text(&plan, "scratch_directory")?);
    ensure!(playback == Path::new(PRIOR_STATE).join("playback"), "epoch 262 playback scratch changed");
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
    recheck_fit(&quote, &EPOCH_262)?;
    let closed = write_json(&state.join("producer-terminal.json"), &terminal)?;
    let inventory = write_json(&state.join("authenticated-missing-pair.json"), &inventory)?;
    let booking = write_json(
        &booking_path,
        &json!({
            "schema":"foundation-epoch262-delivery-booking-v1","epoch":262,"unit":UNIT,
            "closed_producer":closed,"handoff":reference,"storage_quote":{"path":quote_path,"sha256":quote_sha},
            "reader_plan":read_plan,"uploader":uploader,"authenticated_missing_pair":inventory,
            "staging_copy_required":false,"launch_properties":props,"deployment":release,"argv":args,
            "prior_failure":prior_failure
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
    argv.extend(args.iter().map(|argument| (*argument).to_string()));
    command(RUN, &argv.iter().map(String::as_str).collect::<Vec<_>>())?;
    register(state, booking, &args, 262, UNIT)
}
