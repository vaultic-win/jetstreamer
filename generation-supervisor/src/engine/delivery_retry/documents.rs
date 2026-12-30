//! Closed evidence for a failed local check before any upload intent.
//! The caller holds the original run lock and authenticates the effect.
use crate::{
    engine::retirement,
    executor::{Action, Order, Progress, ResultFile},
    repair::digest,
    state::{Phase, Sample, State, sha},
    storage::local,
};
use anyhow::{Context, Result, bail, ensure};
use serde_json::{Value, json};
use std::{collections::BTreeMap, io::Read, os::unix::fs::MetadataExt, path::Path};

#[cfg(test)]
pub(super) mod tests;

const ERROR: &str = "Local checks failed: Local checks engine returned Some(1), outputs retained";
const START: &str = "delivery/started.json";
const PLAN: &str = "delivery/plan.json";

// portable_snapshot checks ownership, rejects hard links and special files,
// and uses openat2 without symlink or mount crossings. Reject foreign names
// before it reads any regular file, including any unexpected receipt.
fn layout(manifest: &local::Manifest) -> Result<()> {
    ensure!(
        manifest.0.len() == 13,
        "incomplete or extended delivery journal"
    );
    let gid = unsafe { libc::getegid() };
    for e in &manifest.0 {
        let valid = match e.path.as_str() {
            "" | "delivery" | "receipts" => e.directory && e.mode == 0o700,
            "run.lock" | "delivery/status-commit.lock" => {
                !e.directory && e.mode == 0o600 && e.size == 0
            }
            PLAN | START => !e.directory && e.mode == 0o400 && (1..=65536).contains(&e.size),
            "order.json" | "owner.json" | "progress.json" | "result.json" | "drain.json"
            | "spawn.json" => !e.directory && e.mode == 0o600 && (1..16 << 20).contains(&e.size),
            _ => false,
        };
        ensure!(
            valid && e.gid == gid,
            "unexpected delivery member, mode or group"
        );
    }
    Ok(())
}

fn check_failure(order: &Order, raw: &str) -> Result<ResultFile> {
    let r: ResultFile = serde_json::from_str(raw)?;
    ensure!(
        serde_json::to_string(&r)? == raw
            && r.id == order.id
            && r.spec_sha256 == order.digest()?
            && !r.safe
            && r.exit == Some(1)
            && r.error.as_deref() == Some(ERROR)
            && r.result.is_null()
            && r.replay_failure.is_none()
            && r.bootstrap_parts.is_none(),
        "expected the original local check failure"
    );
    let o = &r.owner;
    let cpus = order
        .cpus
        .iter()
        .map(usize::to_string)
        .collect::<Vec<_>>()
        .join(",");
    ensure!(
        order.issued > 0
            && (order.issued..=r.observed).contains(&o.observed)
            && o.matched
            && !o.remote
            && o.host == order.node
            && o.boot == order.boot
            && o.unit == order.unit()
            && order.matches_group(&o.cgroup)
            && digest(&o.iid, 32)
            && o.iid.bytes().any(|b| b != b'0')
            && o.pid > 1
            && o.ticks > 0
            && Path::new(&o.exe).is_absolute()
            && o.ram == order.memory
            && o.cpus == cpus
            && o.phase == Phase::LocalChecks.name(),
        "delivery guardian does not match the order"
    );
    Ok(r)
}

fn check_progress(
    order: &Order,
    result: &ResultFile,
    spawn: &str,
    progress: &str,
) -> Result<Progress> {
    let owner = &result.owner;
    let launch: Value = serde_json::from_str(spawn)?;
    let pid = u32::try_from(launch["pid"].as_u64().context("launcher PID")?)?;
    let ticks = launch["ticks"].as_u64().context("launcher start")?;
    ensure!(
        pid > 1
            && pid != owner.pid
            && ticks > 0
            && ticks <= owner.ticks
            && spawn == serde_json::to_string(&json!({"pid":pid,"ticks":ticks,"boot":order.boot}))?,
        "invalid delivery launcher"
    );
    let p: Progress = serde_json::from_str(progress)?;
    let s = &p.sample;
    // During local checks the guardian records allocation and cgroup RAM,
    // with no transfer, replay or verification counters.
    let expected = Sample {
        at: s.at,
        ram: s.ram,
        resident: s.resident,
        peak: s.peak,
        ..Sample::default()
    };
    ensure!(
        progress == serde_json::to_string(&p)?
            && p.phase == Phase::LocalChecks
            && p.child > 1
            && p.child != owner.pid
            && p.child != pid
            && p.child_ticks >= owner.ticks
            && (owner.observed..=result.observed).contains(&s.at)
            && s.ram.is_some()
            && s.peak >= s.resident
            && s == &expected,
        "invalid final delivery progress"
    );
    Ok(p)
}

pub(super) fn collect(db: &State, order: &Order, raw: &str) -> Result<BTreeMap<String, String>> {
    let Action::Deliver {
        publisher,
        plan,
        verify: false,
    } = &order.action
    else {
        bail!("expected an original sync");
    };
    let id = order.id.to_string();
    let epoch = order.plan.epoch;
    let d = &plan.delivery;
    let reader = order.plan.reader.as_ref().context("missing reader plan")?;
    publisher.validate()?;
    plan.destination.validate()?;
    ensure!(
        order.dir.as_os_str() == db.dir.join("ops").join(&id).as_os_str()
            && order.node == db.config.node
            && order.generation > 0
            && order.generation as u64 == plan.generation
            && order.attempt > 0
            && plan.attempt_id == format!("{epoch}-{}", order.attempt)
            && plan.operation_id == id
            && plan.epoch == epoch
            && d.epoch == epoch
            && plan.staged_etag.is_none()
            && plan.replace_archive.is_none()
            && (d.part_size_mib, d.concurrency)
                == crate::r2::multipart_layout(plan.archive_length)?
            && digest(&plan.archive_sha256, 64)
            && plan.uploader_sha256 == publisher.sha256
            && d.directory == order.plan.output_dir()
            && d.receipt_directory == order.dir.join("receipts")
            && d.reader_plan.path == reader.path
            && d.reader_plan.sha256 == reader.sha256,
        "delivery plan is not bound to this original sync"
    );
    let args = d.args(false)?;
    let body = json!({"schema":"generation-supervisor-sync-v1","plan":plan,"args":args});
    let plan_hash = sha(serde_json::to_vec(&body)?);
    let receipt = check_failure(order, raw)?;

    let ops = local::open_dir(&local::private_root(&db.dir)?, "ops")?;
    let meta = ops.metadata()?;
    ensure!(
        meta.uid() == unsafe { libc::geteuid() } && meta.mode() & 0o7777 == 0o700,
        "unsafe operations directory"
    );
    let manifest = local::portable_snapshot(&ops, &id, layout)?;
    let dir = local::open_dir(&ops, &id)?;
    let hashes: BTreeMap<_, _> = manifest
        .0
        .into_iter()
        .filter(|e| !e.directory)
        .map(|e| (e.path, e.hash))
        .collect();
    let matches = |name: &str, pin: &str| hashes.get(name).is_some_and(|h| h == pin);
    let read = |name: &str| -> Result<String> {
        let mut text = String::new();
        local::read_file(&dir, name)?
            .take(16 << 20)
            .read_to_string(&mut text)?;
        ensure!(matches(name, &sha(&text)), "changed delivery evidence");
        Ok(text)
    };
    ensure!(
        hashes.len() == 10
            && matches("order.json", &receipt.spec_sha256)
            && matches("owner.json", &sha(serde_json::to_vec(&receipt.owner)?))
            && matches("result.json", &sha(raw))
            && matches(PLAN, &plan_hash),
        "delivery order, owner, failure or plan differs from the original"
    );
    let progress = check_progress(
        order,
        &receipt,
        &read("spawn.json")?,
        &read("progress.json")?,
    )?;
    let started: Value = serde_json::from_str(&read(START)?)?;
    let millis = started["at_unix_millis"]
        .as_i64()
        .context("missing delivery start")?;
    let mut event = json!({"event":"started","plan_sha256":plan_hash,"at_unix_millis":millis,
        "detail":{"pid":progress.child}});
    // The separate publisher wrote sorted object keys.
    event.sort_all_objects();
    ensure!(
        progress.exe == publisher.path
            && (receipt.owner.observed..=progress.sample.at).contains(&(millis / 1000))
            && matches(START, &sha(serde_json::to_vec(&event)?)),
        "unbound delivery start"
    );
    let drain = retirement::checked_drain(&db.conn, order, &receipt, raw)?;
    let expected = json!({"id":order.id,"epoch":epoch,"owner":receipt.owner,"exit":receipt.exit,
        "physically_drained":true,"result_sha256":sha(raw)});
    ensure!(
        matches("drain.json", &drain) && sha(serde_json::to_vec(&expected)?) == drain,
        "unbound delivery drain"
    );
    Ok(hashes)
}
