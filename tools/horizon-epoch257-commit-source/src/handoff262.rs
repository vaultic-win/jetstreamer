//! Collect epoch 262 after replay and drain only its original guard timer.
use super::{
    handoff252::{guard_drained, persist, pinned_json, properties, receipt_lock, timer_needs_stop},
    *,
};
use std::os::fd::AsRawFd;

pub(super) mod delivery;

const PREPARATION: &str =
    "/var/lib/jetstreamer/horizon262-current-reader-preparation-v1/preparation.json";
const PREPARATION_SHA: &str = "09f53a3bb746fce8dd87d20dcf4e66460cb213ed028ac7fb17470a18de90acf9";
const REGISTRATION: &str =
    "/var/lib/jetstreamer/horizon262-full-guard-v1/cadence-registration.json";
const REGISTRATION_SHA: &str = "1d509e8cf8217b6bff3d911cc340bb9d68b919450c5d29ab9a6f103c6581ca35";
const TOKEN: &str = "/var/lib/jetstreamer/horizon262-full-tokens-v1/de99f16b104046929862a90e77fd1d8f/guard-admission.json";
const TOKEN_SHA: &str = "a20e390d250e91b36282c123d29858a8567376e134bf932cffc67597695feb55";
const TIMER: &str = "horizon-262-singleton-protective-v1.timer";
const GUARD: &str = "horizon-262-singleton-protective-v1.service";
const TIMER_FIELDS: &str = "LoadState,ActiveState,InvocationID,Unit,Job";
const CADENCE_LOCK: &str =
    "/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock";
const DIRECTORY: &str = "/var/lib/jetstreamer/horizon262-local-delivery-handoff-v1";

pub(super) fn cadence_lock() -> Result<fs::File> {
    let cadence = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW)
        .open(CADENCE_LOCK)?;
    let meta = cadence.metadata()?;
    ensure!(
        meta.is_file()
            && meta.uid() == 0
            && meta.nlink() == 1
            && meta.mode() & 0o077 == 0
            && unsafe { libc::flock(cadence.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) } == 0,
        "Foundation cadence is busy or its lock changed"
    );
    Ok(cadence)
}

pub(super) fn run() -> Result<Value> {
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "epoch 262 handoff requires root"
    );
    let preparation = pinned_json(PREPARATION, PREPARATION_SHA)?;
    let registration_ref = json!({"path":REGISTRATION,"sha256":REGISTRATION_SHA});
    let registration = pinned_json(REGISTRATION, REGISTRATION_SHA)?;
    let token = pinned_json(TOKEN, TOKEN_SHA)?;
    ensure!(
        preparation["schema"] == "foundation-epoch262-current-reader-preparation-v1"
            && preparation["epoch"] == 262
            && preparation["publication_authorized"] == false
            && preparation["producer_registration"] == registration_ref
            && registration["schema"] == "foundation-epoch262-replay-cadence-registration-v1"
            && registration["epoch"] == 262
            && registration["unit"] == EPOCH_262.unit
            && registration["run_root"] == EPOCH_262.run
            && registration["invocation_id"] == EPOCH_262.invocation
            && registration["main_pid"] == EPOCH_262.pid
            && token["epoch"] == 262
            && token["unit"] == EPOCH_262.unit
            && token["invocation_id"] == EPOCH_262.invocation
            && token["publication_authorized"] == false,
        "epoch 262 handoff, replay registration or guard token differs"
    );
    let timer_invocation = token["timer_invocation_id"]
        .as_str()
        .filter(|id| id.len() == 32 && id.bytes().all(|b| b.is_ascii_hexdigit()))
        .context("missing epoch 262 guard timer invocation")?;
    let terminal = collect(&EPOCH_262)?;
    if terminal["state"] == "replay-active" {
        ensure!(
            timer_needs_stop(&properties(TIMER, TIMER_FIELDS)?, GUARD, timer_invocation)?,
            "active epoch 262 replay has lost its guard timer"
        );
        return Ok(terminal);
    }
    ensure!(
        terminal["state"] == "local-cohort-committed",
        "uncommitted epoch 262 source"
    );

    let _cadence = cadence_lock()?;
    let directory = Path::new(DIRECTORY);
    let _handoff = receipt_lock(directory)?;
    ensure!(
        collect(&EPOCH_262)? == terminal,
        "epoch 262 source changed before guard drain"
    );
    if timer_needs_stop(&properties(TIMER, TIMER_FIELDS)?, GUARD, timer_invocation)? {
        command("/usr/bin/systemctl", &["stop", TIMER])?;
    }
    let stopped = properties(TIMER, TIMER_FIELDS)?;
    ensure!(
        !timer_needs_stop(&stopped, GUARD, timer_invocation)?,
        "epoch 262 guard timer is still active"
    );
    let guard = properties(GUARD, "ActiveState,MainPID,ControlPID,ControlGroup,Job")?;
    if !guard_drained(&guard, GUARD) {
        return Ok(json!({
            "epoch":262,"state":"terminal-guard-draining","unit":EPOCH_262.unit,
            "invocation_id":EPOCH_262.invocation,"publication_authorized":false
        }));
    }
    ensure!(
        collect(&EPOCH_262)? == terminal,
        "epoch 262 source changed after guard drain"
    );
    let path = directory.join("completion.json");
    let record = json!({
        "schema":"foundation-epoch262-local-delivery-handoff-v1","epoch":262,
        "preparation":{"path":PREPARATION,"sha256":PREPARATION_SHA},
        "registration":registration_ref,"guard_token":{"path":TOKEN,"sha256":TOKEN_SHA},
        "terminal":terminal,"timer":stopped,"guard":guard,
        "read_plan":preparation["reader_plan"],"independent_boundary":preparation["independent_boundary"],
        "fresh_fleet_admission_pending":true,"fresh_target_inventory_pending":true,
        "publication_authorized":false
    });
    if !path.try_exists()? {
        persist(&path, &serde_json::to_vec_pretty(&record)?)?;
    }
    let (body, _) = read_bound(&path, 1 << 20, 0)?;
    let saved: Value = serde_json::from_slice(&body)?;
    for field in [
        "schema",
        "epoch",
        "preparation",
        "registration",
        "guard_token",
        "terminal",
        "read_plan",
        "independent_boundary",
        "publication_authorized",
    ] {
        ensure!(
            saved[field] == record[field],
            "retained epoch 262 handoff differs at {field}"
        );
    }
    Ok(json!({
        "epoch":262,"state":"delivery-input-ready","unit":EPOCH_262.unit,
        "invocation_id":EPOCH_262.invocation,"publication_authorized":false,
        "completion":{"path":path,"sha256":sha256(&body)}
    }))
}
