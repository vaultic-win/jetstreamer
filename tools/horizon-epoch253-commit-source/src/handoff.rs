//! A local release of the producer and guard booking. No reader, independent
//! boundary, delivery admission or publication decision is made here.
use super::*;
use std::{
    fs::OpenOptions,
    io::Write,
    os::unix::fs::{DirBuilderExt, OpenOptionsExt},
};

const CYCLE: &str = "/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock";
const DIRECTORY: &str = "/var/lib/jetstreamer/horizon253-local-delivery-handoff-v1";
const SCHEMA: &str = "foundation-epoch253-committed-guard-drain-v1";

fn cycle() -> Result<File> {
    let f = open_bound(
        Path::new(CYCLE),
        libc::O_RDONLY | libc::O_NOFOLLOW | libc::O_NONBLOCK,
    )?;
    let m = f.metadata()?;
    ensure!(
        m.is_file() && m.uid() == 0 && m.nlink() == 1 && m.mode() & 0o7077 == 0,
        "Foundation cycle lock custody"
    );
    lock(&f, libc::LOCK_EX)?;
    restat(Path::new(CYCLE), &identity(&m))?;
    Ok(f)
}

fn handoff_lock() -> Result<File> {
    let path = Path::new(DIRECTORY);
    match fs::DirBuilder::new().mode(0o700).create(path) {
        Ok(()) => open_bound(
            path.parent().context("receipt parent")?,
            libc::O_RDONLY | libc::O_DIRECTORY,
        )?
        .sync_all()?,
        Err(e) if e.kind() == ErrorKind::AlreadyExists => {}
        Err(e) => return Err(e.into()),
    }
    let d = open_bound(path, libc::O_RDONLY | libc::O_DIRECTORY)?;
    let m = d.metadata()?;
    ensure!(
        m.is_dir() && m.uid() == 0 && m.gid() == 0 && m.mode() & 0o7777 == 0o700,
        "E253 handoff directory custody"
    );
    lock(&d, libc::LOCK_EX)?;
    restat(path, &identity(&m))?;
    Ok(d)
}

/// The replay commit proves the manifest checkpoint. Only a separate full
/// verifier and plugin playback may attest all positions, including skips.
pub(super) fn requirement() -> Value {
    json!({
        "first_slot":EPOCH_START,"last_slot":EPOCH_END,"positions":EPOCH_END-EPOCH_START+1,
        "warmup_positions":EPOCH_START-BOOTSTRAP-1,"checkpoint_slot":CHECKPOINT,
        "checkpoint_generation":1_638_818_595_616_653u64,"checkpoint_accounts_hash":CHECKPOINT_HASH,
        "post_checkpoint_positions":EPOCH_END-CHECKPOINT,"full_local_verification_pending":true,
        "local_playback_pending":true,"archive_digest_readback_pending":true,"public_ready":false
    })
}

pub(super) fn record(
    custody: &Value,
    terminal: &Value,
    timer: &Value,
    guard: &Value,
) -> Result<Value> {
    ensure!(
        terminal["schema"] == "foundation-epoch253-committed-cohort-source-v1"
            && terminal["state"] == "local-cohort-committed"
            && terminal["unit"] == PRODUCER
            && terminal["epoch"] == 253
            && terminal["verified_checkpoint"]
                == json!({"slot":CHECKPOINT,
                "generation":1_638_818_595_616_653u64,"accounts_hash":CHECKPOINT_HASH})
            && terminal["terminal_bank"]["slot_complete"] == true
            && terminal["terminal_bank"]["slot"]
                .as_u64()
                .is_some_and(|slot| (CHECKPOINT..=EPOCH_END).contains(&slot))
            && terminal["invocation_id"] == IID
            && terminal["main_pid"] == PID
            && terminal["boot_id"] == BOOT
            && terminal["publication_authorized"] == false
            && custody["state"] == "static-custody-verified"
            && custody["publication_authorized"] == false
            && custody["invocation_id"] == IID
            && custody["guard_timer_invocation"] == TIMER_IID
            && !manager::timer_active(timer)?
            && manager::drained(guard, false),
        "invalid terminal or guard drain"
    );
    Ok(
        json!({"schema":SCHEMA,"epoch":253,"producer":PRODUCER,"invocation_id":IID,"main_pid":PID,
        "boot_id":BOOT,"registration":custody["registration"],"guard_token":custody["guard_token"],
        "control_pins_sha256":custody["control_pins_sha256"],"terminal":terminal,
        "timer":{"unit":TIMER,"original_invocation_id":TIMER_IID,"owner":timer},
        "guard":{"unit":GUARD,"owner":guard},"capacity_released":true,
        "verification_requirement":requirement(),
        "fresh_fleet_admission_pending":true,"fresh_target_inventory_pending":true,
        "publication_authorized":false}),
    )
}

pub(super) fn validate_saved(saved: &Value, expected: &Value) -> Result<()> {
    // A previously inactive timer or guard may have been garbage-collected.
    // Validate both snapshots independently and bind every other field exactly.
    ensure!(
        !manager::timer_active(&saved["timer"]["owner"])?
            && manager::drained(&saved["guard"]["owner"], false),
        "saved guard was not drained"
    );
    let mut actual = saved.clone();
    for field in ["timer", "guard"] {
        actual[field]["owner"] = expected[field]["owner"].clone();
    }
    ensure!(actual == *expected, "existing E253 handoff differs");
    Ok(())
}

fn publish(directory: &File, report: &Value) -> Result<()> {
    let tag = format!(".completion.{}.tmp", std::process::id());
    let path = Path::new(DIRECTORY).join(&tag);
    let mut output = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o400)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(&path)?;
    let mut body = serde_json::to_vec_pretty(report)?;
    body.push(b'\n');
    output.write_all(&body)?;
    output.sync_all()?;
    let (saved, id) = read_bound(&path, 1 << 20, 0, 0o400)?;
    ensure!(
        saved == body && id == identity(&output.metadata()?),
        "staged completion changed"
    );
    let temp = CString::new(tag)?;
    let dest = c"completion.json";
    let dir = directory.as_raw_fd();
    // SAFETY: the directory and both NUL-terminated basenames are live.
    // RENAME_NOREPLACE protects a retained completion even on a racing insert.
    if unsafe {
        libc::renameat2(
            dir,
            temp.as_ptr(),
            dir,
            dest.as_ptr(),
            libc::RENAME_NOREPLACE,
        )
    } != 0
    {
        return Err(std::io::Error::last_os_error())
            .context("persist E253 completion without replacement");
    }
    directory.sync_all()?;
    Ok(())
}

fn unchanged(destination: &native::Destination, terminal: &Value, pinned: &Value) -> Result<()> {
    ensure!(
        custody::check()? == *pinned
            && !manager::producer_active()?
            && destination.collect(&manager::events()?)? == *terminal
            && !manager::producer_active()?,
        "changed custody, owner or native terminal"
    );
    Ok(())
}

fn pending(state: &str) -> Value {
    json!({"epoch":253,"state":state,"unit":PRODUCER,"invocation_id":IID,"main_pid":PID,
        "archive_ready":false,"capacity_released":false,"publication_authorized":false})
}

pub(super) fn run(reconcile: bool, pinned: &Value) -> Result<Value> {
    if manager::producer_active()? {
        ensure!(
            manager::timer_active(&manager::timer()?)?,
            "producer lost its protective timer"
        );
        return Ok(pending("replay-active"));
    }
    let _cycle = if reconcile { Some(cycle()?) } else { None };
    ensure!(!manager::producer_active()?, "producer resumed");
    let events = manager::events()?;
    // Do not inspect the destination until both PID 1 and native commit agree.
    let dest = native::Destination::bind()?;
    let terminal = dest.collect(&events)?;
    ensure!(
        !manager::producer_active()?,
        "producer resumed during collection"
    );
    if !reconcile {
        return Ok(terminal);
    }

    let directory = handoff_lock()?;
    let path = Path::new(DIRECTORY).join("completion.json");
    let prior = match fs::symlink_metadata(&path) {
        Ok(_) => Some(read_bound(&path, 1 << 20, 0, 0o400)?),
        Err(e) if e.kind() == ErrorKind::NotFound => None,
        Err(e) => return Err(e.into()),
    };
    unchanged(&dest, &terminal, pinned)?;
    if prior.is_some() {
        ensure!(
            !manager::timer_active(&manager::timer()?)?,
            "timer active after prior handoff"
        );
    } else {
        manager::stop_original_timer()?;
    }
    if manager::guard()?.is_none() {
        ensure!(prior.is_none(), "guard returned after prior handoff");
        return Ok(pending("terminal-guard-draining"));
    }
    unchanged(&dest, &terminal, pinned)?;
    let timer = manager::timer()?;
    let guard = manager::guard()?.context("guard became busy during handoff")?;
    let expected = record(pinned, &terminal, &timer, &guard)?;
    if prior.is_none() {
        publish(&directory, &expected)?;
    }
    let (bytes, id) = read_bound(&path, 1 << 20, 0, 0o400)?;
    if let Some((old, before)) = prior {
        ensure!(bytes == old && id == before, "existing completion changed");
    }
    validate_saved(&serde_json::from_slice(&bytes)?, &expected)?;
    ensure!(
        !manager::timer_active(&manager::timer()?)?
            && manager::guard()?.is_some()
            && !manager::producer_active()?
            && dest.collect(&events)? == terminal,
        "post-handoff owner or output changed"
    );
    Ok(
        json!({"epoch":253,"state":"local-cohort-committed-guard-drained",
        "unit":PRODUCER,"invocation_id":IID,"capacity_released":true,"publication_authorized":false,
        "completion":{"path":path,"sha256":sha256(&bytes)}}),
    )
}
