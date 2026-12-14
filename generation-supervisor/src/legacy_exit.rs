//! Observe the two imported Foundation jobs without adopting their authority.
//! Only the fixed metadata leaves below are opened. Neither the raw verifier
//! transcripts nor any launch command, environment, or archive is returned.
use crate::state::{Epoch, Owner, State as Db, boot, sha};
use anyhow::{Context, Result, ensure};
use serde_json::{Value as V, json};
use std::{
    fs,
    io::Read,
    os::unix::fs::{MetadataExt, OpenOptionsExt},
    process::Command,
};
mod playback;
pub(crate) use playback::live as public_reader;

const RUN: &str = "/var/lib/jetstreamer/horizon231-99958116-retained-runtime-dec13-v2";
const VERIFY: &str =
    "/var/lib/jetstreamer/horizon231-99958116-retained-private-verification-dec13-v2";
const DELIVERY: &str = "/var/lib/jetstreamer/horizon256-recovery-reader-delivery-dec13-v1";
const PRODUCER: &str =
    "horizon-qualify-checkpoint-continuation-231-99958116-retained-dec13-v2.service";
const WATCHER: &str = "epoch231-99958116-retained-terminal-dec13-v2.service";
const GUARD: &str = "horizon-231-99958116-retained-protective-dec13-v2.service";
const TIMER: &str = "horizon-231-99958116-retained-protective-dec13-v2.timer";
const DISPATCH: &str = "foundation-231-99958116-retained-verification-dispatch-dec13-v2.service";
const READER: &str = "qa-foundation-231-99958116-retained-private-verification-dec13-v2.service";
const COLLECT: &str = "foundation-231-99958116-retained-verification-collect-dec13-v2.service";
const UPLOAD: &str = "horizon-upload-256-recovery-reader-dec13-v1.service";
const FIELDS: &str = "Id,LoadState,ActiveState,SubState,InvocationID,MainPID,ControlPID,ControlGroup,Job,Result,Restart,NRestarts,ExecMainPID,ExecMainCode,ExecMainStatus,ExecMainStartTimestampMonotonic,ExecMainExitTimestampMonotonic,Type,ActiveEnterTimestampMonotonic,RuntimeMaxUSec,RuntimeRandomizedExtraUSec";
const LIMIT: usize = 65536;

fn iid(x: &V) -> bool {
    x.as_str()
        .is_some_and(|s| s.len() == 32 && s.bytes().all(|b| b.is_ascii_hexdigit()))
}

fn units(names: &[&str]) -> Result<V> {
    let out = Command::new("/usr/bin/systemctl")
        .args(["show", "--no-pager", "--property", FIELDS, "--"])
        .args(names)
        .output()?;
    ensure!(out.status.success(), "cannot sample legacy units");
    let mut rows = json!({});
    for block in std::str::from_utf8(&out.stdout)?.trim().split("\n\n") {
        let mut props = json!({});
        for line in block.lines() {
            let (key, value) = line.split_once('=').context("invalid systemd response")?;
            ensure!(
                FIELDS.split(',').any(|f| f == key),
                "unexpected systemd field"
            );
            props[key] = json!(value);
        }
        let name = props["Id"].as_str().context("missing unit id")?.to_owned();
        ensure!(
            names.contains(&name.as_str()) && rows.get(&name).is_none(),
            "unexpected unit"
        );
        rows[name] = props;
    }
    ensure!(
        names.iter().all(|n| rows[*n].is_object()),
        "incomplete systemd response"
    );
    Ok(rows)
}

fn measurement(db: &Db, n: u64) -> Result<V> {
    let (digest, data): (String, String) = db.conn.query_row(
        "SELECT sha,data FROM evidence WHERE epoch=? AND kind='measurement'",
        [n],
        |r| Ok((r.get(0)?, r.get(1)?)),
    )?;
    ensure!(sha(&data) == digest, "invalid imported measurement");
    let m: V = serde_json::from_str(&data)?;
    ensure!(m["key"] == json!(n.to_string()), "wrong measurement epoch");
    Ok(m)
}

// The unsupervised writer at 324499d0 creates this one file with mode
// 0600 and renames it into place. It is an observation only. Its content
// must be pinned by the separate immutable collector before completion.
const R2_RECEIPT: &str =
    "/var/lib/jetstreamer/horizon256-recovery-reader-delivery-dec13-v1/receipts/epoch-256.r2.json";
fn trusted_file(path: &str, mode: u32, uid: u32, links: u64) -> bool {
    mode & libc::S_IFMT == libc::S_IFREG
        && uid == 0
        && links == 1
        && (!path.starts_with(playback::FAILED_DIR) || mode & 0o7777 == 0o400)
        && (mode & 0o222 == 0 || (path == R2_RECEIPT && mode & 0o7777 == 0o600))
}

fn private_dirs(sudo: bool, dirs: &[&str]) -> Result<()> {
    if sudo {
        let out = Command::new("/usr/bin/sudo")
            .args(["-n", "/usr/bin/stat", "-c", "%f %u", "--"])
            .args(dirs)
            .output()?;
        let text = std::str::from_utf8(&out.stdout)?;
        let root_private = format!("{:x} 0", libc::S_IFDIR | 0o700);
        ensure!(
            out.status.success()
                && text.lines().count() == dirs.len()
                && text.lines().all(|line| line == root_private),
            "unexpected legacy reader directory"
        );
    } else {
        for dir in dirs {
            let st = fs::symlink_metadata(dir)?;
            ensure!(
                st.mode() == (libc::S_IFDIR | 0o700) && st.uid() == 0,
                "unexpected legacy reader directory"
            );
        }
    }
    Ok(())
}

// Only fixed leaves and a validated, PID-bound numeric scratch directory
// are allowed. A missing file is distinct from a permissions error.
fn bytes(path: &str, sudo: bool) -> Result<Option<Vec<u8>>> {
    let (mode, uid, links, size) = if sudo {
        let stat = Command::new("/usr/bin/sudo")
            .args(["-n", "/usr/bin/stat", "-c", "%f %u %h %s", "--", path])
            .output()?;
        if !stat.status.success() && stat.stderr.ends_with(b"No such file or directory\n") {
            return Ok(None);
        }
        ensure!(stat.status.success(), "cannot inspect legacy receipt");
        let mut fields = std::str::from_utf8(&stat.stdout)?.split_ascii_whitespace();
        let mut next = || fields.next().context("invalid receipt metadata");
        (
            u32::from_str_radix(next()?, 16)?,
            next()?.parse()?,
            next()?.parse()?,
            next()?.parse()?,
        )
    } else {
        let m = match fs::symlink_metadata(path) {
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(None),
            other => other?,
        };
        (m.mode(), m.uid(), m.nlink(), m.len())
    };
    ensure!(
        trusted_file(path, mode, uid, links) && size > 0 && size <= LIMIT as u64,
        "untrusted legacy metadata"
    );
    let data = if sudo {
        let output = Command::new("/usr/bin/sudo")
            .args([
                "-n",
                "/usr/bin/head",
                "-c",
                &(LIMIT + 1).to_string(),
                "--",
                path,
            ])
            .output()?;
        ensure!(output.status.success(), "unreadable legacy metadata");
        output.stdout
    } else {
        let mut data = Vec::new();
        fs::File::options()
            .read(true)
            .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
            .open(path)?
            .take((LIMIT + 1) as u64)
            .read_to_end(&mut data)?;
        data
    };
    ensure!(data.len() as u64 == size, "legacy metadata size changed");
    Ok(Some(data))
}

struct Receipts {
    sudo: bool,
    refs: V,
}

impl Receipts {
    fn read(&mut self, key: &str, root: &str, name: &str) -> Result<V> {
        let path = format!("{root}/{name}.json");
        let Some(data) = bytes(&path, self.sudo)? else {
            self.refs[key] = V::Null;
            return Ok(V::Null);
        };
        let doc: V = serde_json::from_slice(&data)?;
        ensure!(doc.is_object(), "invalid legacy receipt");
        self.refs[key] = json!({"path":path,"sha256":sha(&data)});
        Ok(doc)
    }

    fn bound(&mut self, key: &str, root: &str, name: &str, expected: &V) -> Result<V> {
        let doc = self.read(key, root, name)?;
        ensure!(
            doc.is_object() && self.refs[key] == *expected,
            "legacy receipt binding changed"
        );
        Ok(doc)
    }
}

fn launch_matches(launch: &V, owner: &Owner) -> bool {
    let row = &launch["owner"];
    row["Id"] == owner.unit
        && row["InvocationID"] == owner.iid
        && row["MainPID"] == json!(owner.pid.to_string())
        && row["ControlGroup"] == owner.cgroup
        && launch["process_start_ticks"] == owner.ticks
}

fn drained(row: &V) -> bool {
    matches!(row["ActiveState"].as_str(), Some("inactive" | "failed"))
        && row["MainPID"] == "0"
        && row["ControlPID"] == "0"
        && row["ControlGroup"] == ""
        && row["Job"] == ""
}

fn terminal_ok(t: &V, exit: &V, owner: &Owner, registration: &V) -> bool {
    let p = &t["producer"];
    t["schema"] == "foundation-epoch231-hourly-terminal-v1"
        && t["epoch"] == 231
        && t["boot_id"] == owner.boot.replace('-', "")
        && t["launch"] == *registration
        && t["unit"] == owner.unit
        && t["invocation_id"] == owner.iid
        && t["producer_pid"] == owner.pid
        && t["producer_drained"] == true
        && t["publication_authorized"] == false
        && p["Id"] == owner.unit
        && p["InvocationID"] == owner.iid
        && p["ExecMainPID"] == json!(owner.pid.to_string())
        && drained(p)
        && exit["schema"] == "foundation-epoch231-hourly-pid1-exit-v1"
        && exit["properties"] == *p
        && exit["launch"] == *registration
        && exit["producer_pid"] == owner.pid
        && exit["producer_invocation"] == owner.iid
        && exit["boot_id"] == t["boot_id"]
}

fn checkpoint_ok(t: &V) -> bool {
    t["state"] == "checkpoint-verified"
        && t["failure"].is_null()
        && t["producer"]["Result"] == "success"
        && t["producer"]["ExecMainCode"] == "1"
        && t["producer"]["ExecMainStatus"] == "0"
        && t["bootstrap_slot"] == 99919374
        && t["first_recorded_slot"] == 99919375
        && t["last_slot"] == 99958116
        && t["recorded_positions"] == 38742
        && t["private_output"]["terminal_checkpoint"]["slot"] == 99958116
        && t["private_output"]["terminal_checkpoint"]["slot_complete"] == true
}

fn after_exit(t: &V) -> bool {
    let time = |v: &V| v.as_str()?.parse::<u64>().ok();
    let exit = time(&t["producer"]["ExecMainExitTimestampMonotonic"]);
    let start = time(&t["guard"]["ExecMainStartTimestampMonotonic"]);
    matches!((exit, start), (Some(e), Some(s)) if e != 0 && e < s)
}

fn readback_ok(receipt: &V, archive: &V, size: u64) -> bool {
    receipt["schema"] == "jetstreamer-horizon-r2-receipt-v1"
        && receipt["epoch"] == 256
        && receipt["bucket"] == "solana-archive-with-accounts-data"
        && receipt["archive_key"] == "epoch-256.jet"
        && receipt["checksum_key"] == "epoch-256.jet.sha256"
        && receipt["remote_sha256_readback"] == true
        && size > 0
        && receipt["archive_length"] == size
        && receipt["archive_sha256"] == archive["sha256"]
        && receipt["archive_sha256"]
            .as_str()
            .is_some_and(|s| s.len() == 64 && s.bytes().all(|b| b.is_ascii_hexdigit()))
        && receipt["archive_etag"]
            .as_str()
            .is_some_and(|s| !s.is_empty())
        && receipt["current_reader_playback"].is_object()
}

fn delivery_done(c: &V, owner: &Owner, refs: &V, remote: &V) -> bool {
    c["schema"] == "foundation-epoch256-recovery-delivery-completion-v1"
        && c["epoch"] == 256
        && c["launch"] == refs["launch"]
        && c["invocation_id"] == owner.iid
        && c["physically_drained"] == true
        && c["pid1_success"].as_str().is_some_and(|v| !v.is_empty())
        && c["local_retirement_authorized"] == false
        && c["publication_authorized"] == false
        && c["readback"]["whole_sha256_readback"] == true
        && c["readback"]["full_epoch_positions"] == 432000
        && c["readback"]["archive_length"] == remote["archive_length"]
        && c["readback"]["archive_sha256"] == remote["archive_sha256"]
        && c["readback"]["archive_etag"] == remote["archive_etag"]
        && c["readback"]["receipt"] == refs["readback"]
        && c["readback"]["playback"] == remote["current_reader_playback"]
        && c["readback"]["verified_seconds"].is_u64()
        && c["readback"]["verified_seconds"] == remote["verified_unix_seconds"]
        && c["readback"]["reader_commit"] == playback::READER
        && ["local", "playback", "inventory"]
            .iter()
            .all(|k| refs[*k].is_object() && c["readback"][*k] == refs[*k])
}

pub(crate) fn original_uploader(o: &Owner) -> bool {
    !o.remote
        && o.unit == UPLOAD
        && o.iid == "9090da0046434fa5892be998b79f78f6"
        && o.boot == "6d947943-ee2d-44ea-a0b5-bf86f46c9f1f"
        && o.pid == 3236557
        && o.ticks == 31200480
}

fn failed_uploader(owner: &Owner, unit: &V) -> bool {
    !owner.matched
        && original_uploader(owner)
        && unit["Id"] == UPLOAD
        && unit["InvocationID"] == owner.iid
        && unit["LoadState"] == "loaded"
        && unit["ActiveState"] == "failed"
        && unit["SubState"] == "failed"
        && unit["Result"] == "exit-code"
        && unit["ExecMainPID"] == json!(owner.pid.to_string())
        && unit["ExecMainCode"] == "1"
        && unit["ExecMainStatus"] == "1"
        && unit["Restart"] == "no"
        && unit["NRestarts"] == "0"
        && drained(unit)
}

fn delivery(r: &mut Receipts, m: &V, owner: &Owner, size: u64, unit: &V) -> Result<V> {
    let launch = r.bound("launch", DELIVERY, "launch", &m["launch"])?;
    let claim = r.bound(
        "claim",
        DELIVERY,
        "pipeline-claim",
        &m["active_delivery_claim"],
    )?;
    ensure!(
        launch_matches(&launch, owner)
            && launch["schema"] == "foundation-epoch256-recovery-delivery-launch-v1"
            && claim["unit"] == UPLOAD
            && claim["epoch"] == 256
            && claim["invocation_id"] == owner.iid
            && claim["phase"] == "upload-readback"
            && claim["evidence"][0] == launch["admission"]
            && claim["evidence"][1] == m["launch"],
        "legacy upload claim mismatch"
    );
    let admission = r.bound("admission", DELIVERY, "admission", &launch["admission"])?;
    ensure!(
        admission["unit"] == UPLOAD
            && admission["epoch"] == 256
            && admission["archive"]["identity"]["length"] == size,
        "foreign delivery admission"
    );
    private_dirs(r.sudo, &[DELIVERY, &format!("{DELIVERY}/receipts")])?;
    let remote = r.read("readback", DELIVERY, "receipts/epoch-256.r2")?;
    let readback = readback_ok(&remote, &admission["archive"], size)
        && playback::check(r, owner, &launch, &remote).is_ok();
    let done = r.read("completion", DELIVERY, "completion")?;
    let matched = unit["InvocationID"] == owner.iid;
    let complete = readback
        && !owner.matched
        && unit["ActiveState"] == "inactive"
        && unit["MainPID"] == "0"
        && unit["ControlPID"] == "0"
        && unit["ControlGroup"] == ""
        && delivery_done(&done, owner, &r.refs, &remote);
    // Separate evidence of matching playback from the normal acceptance path.
    // A diagnostic read failure must never hide the original failed exit.
    let pending = remote.is_null()
        && done.is_null()
        && failed_uploader(owner, unit)
        && matches!(fs::symlink_metadata(format!("/sys/fs/cgroup{}", owner.cgroup)),
            Err(e) if e.kind() == std::io::ErrorKind::NotFound)
        && playback::unaccepted(r, owner, &launch, size).is_ok();
    let summary = if complete {
        "Legacy delivery collector recorded full readback and drain. Independent handoff required."
    } else if !done.is_null() {
        "Legacy delivery completion conflicts with the imported claim. Reconcile before handoff."
    } else if readback {
        "Legacy archive readback receipt recorded. Delivery collector and drain remain unconfirmed."
    } else if !remote.is_null() {
        "Legacy receipt present. Archive identity, playback or timing unconfirmed. Preserve the original job and evidence."
    } else if pending {
        "Local and public playback match all 432,000 slots. Uploader exited 1 before acceptance. Preserve archive and reports for finalization checks."
    } else if matched && unit["ActiveState"] == "failed" {
        "Legacy upload service failed. No accepted delivery or drain. Preserve the archive."
    } else if matched
        && owner.matched
        && unit["ActiveState"] == "active"
        && unit["SubState"] == "running"
        && unit["MainPID"] == json!(owner.pid.to_string())
    {
        "Legacy uploader active. Readback, public playback and collector completion remain unconfirmed."
    } else {
        "Legacy uploader unconfirmed. Require the original exit, readback and drain evidence."
    };
    Ok(
        json!({"summary":summary,"service_invocation_matches":matched,"archive_readback_bound":readback,
            "matching_reports_without_acceptance":pending,"delivery_completion_bound":complete}),
    )
}

fn dispatch_closed(dispatch: &V, dispatcher: &V, refs: &V, scope: &V) -> bool {
    let closed = &dispatch["closure"];
    dispatch.is_object()
        && iid(&dispatcher["InvocationID"])
        && dispatch["owner"]["Id"] == DISPATCH
        && dispatch["owner"]["InvocationID"] == dispatcher["InvocationID"]
        && dispatch["scope"] == refs["scope"]
        && dispatch["actor"] == scope["actor"]
        && dispatch["publication_authorized"] == false
        && closed["terminal"] == refs["terminal"]
        && closed["registration"] == refs["launch"]
        && closed["watcher"] == refs["watcher"]
        && [PRODUCER, WATCHER].iter().all(|u| {
            closed["pid1_success"][*u]
                .as_str()
                .is_some_and(|s| !s.is_empty())
        })
}

// The current boot and original producer were checked in inspect(). Only
// query the dispatcher after binding its closure to that same terminal.
// Never attach a journal message, stderr or command failure to the record.
fn stale_census_evidence(sudo: bool, invocation: &str) -> bool {
    let mut command = if sudo {
        let mut cmd = Command::new("/usr/bin/sudo");
        cmd.args(["-n", "/usr/bin/journalctl"]);
        cmd
    } else {
        Command::new("/usr/bin/journalctl")
    };
    command
        .args([
            "-b",
            "--quiet",
            "--no-pager",
            "--output=cat",
            "--case-sensitive=yes",
            "--grep=^stale/future evidence$",
            "-n",
            "1",
        ])
        .arg(format!("_SYSTEMD_UNIT={DISPATCH}"))
        .arg(format!("_SYSTEMD_INVOCATION_ID={invocation}"))
        .stderr(std::process::Stdio::null())
        .output()
        .is_ok_and(|out| out.status.success() && out.stdout == b"stale/future evidence\n")
}

fn admission_diagnostic(
    dispatcher: &V,
    bound_failure: bool,
    no_verification: bool,
    observed: impl FnOnce(&str) -> bool,
) -> Option<&'static str> {
    let invocation = &dispatcher["InvocationID"];
    if bound_failure
        && no_verification
        && dispatcher["Id"] == DISPATCH
        && iid(invocation)
        && observed(invocation.as_str()?)
    {
        Some("stale/future evidence")
    } else {
        None
    }
}

fn verifier(r: &mut Receipts, rows: &V, t: &V, watcher: &V, scope: &V) -> Result<V> {
    let dispatcher = &rows[DISPATCH];
    let dispatch = if iid(&dispatcher["InvocationID"]) {
        let name = format!("dispatch-{}", dispatcher["InvocationID"].as_str().unwrap());
        r.read("dispatch", VERIFY, &name)?
    } else {
        V::Null
    };
    let dispatch_bound = dispatch_closed(&dispatch, dispatcher, &r.refs, scope);
    let admission = r.read("verifier_admission", VERIFY, "admission")?;
    let launch = r.read("verifier_launch", VERIFY, "launch")?;
    let poh = r.read("full_poh", VERIFY, "poh-completion")?;
    let strict = r.read("strict_overlap", VERIFY, "strict-overlap")?;
    let done = r.read("completion", VERIFY, "completion")?;
    let drain = r.read("verified_drain", VERIFY, "verified-drain")?;
    let admitted = admission.is_object()
        && admission["scope"] == r.refs["scope"]
        && admission["terminal"] == r.refs["terminal"]
        && admission["publication_authorized"] == false
        && admission["actor"] == scope["actor"]
        && admission["verifier"] == scope["reader"];
    let vid = &launch["owner"]["InvocationID"];
    let launched = admitted
        && iid(vid)
        && launch["owner"]["Id"] == READER
        && launch["admission"] == r.refs["verifier_admission"]
        && launch["terminal"] == r.refs["terminal"];
    let full = launched
        && poh["schema"] == "foundation-epoch231-99958116-independent-private-poh-v1"
        && poh["launch"] == r.refs["verifier_launch"]
        && poh["terminal"] == r.refs["terminal"]
        && poh["archive"] == t["private_output"]["archive"]
        && poh["reader"] == scope["reader"]
        && poh["verifier_invocation"] == *vid
        && poh["producer_invocation"] == t["invocation_id"]
        && poh["positions"] == 38742
        && poh["blocks"] == 35600
        && poh["skipped_slots"] == 3142
        && poh["full_poh_verified"] == true
        && poh["publication_authorized"] == false;
    let overlap = full
        && strict["schema"] == "foundation-epoch231-99958116-strict-retained-overlap-v1"
        && strict["epoch"] == 231
        && strict["successor"] == r.refs["terminal"]
        && strict["successor_full_poh"] == r.refs["full_poh"]
        && strict["successor_invocation"] == t["invocation_id"]
        && strict["positions"] == 30675
        && strict["blocks"] == 28000
        && strict["skipped_slots"] == 2675
        && strict["strict_overlap_accepted"] == true
        && strict["publication_authorized"] == false;
    let complete = overlap
        && done["schema"] == "foundation-epoch231-99958116-independent-private-full-and-overlap-v1"
        && done["full_poh"] == r.refs["full_poh"]
        && done["strict_overlap"] == r.refs["strict_overlap"]
        && done["strict_overlap_verified"] == true
        && done["overlap_positions"] == 30675
        && [
            "launch",
            "terminal",
            "producer_invocation",
            "verifier_invocation",
            "full_poh_verified",
            "publication_authorized",
        ]
        .iter()
        .all(|k| done[*k] == poh[*k]);
    let verified = complete
        && drain["completion"] == r.refs["completion"]
        && drain["launch"] == r.refs["verifier_launch"]
        && drain["verifier_invocation"] == *vid
        && drain["guarded_producer_closed"] == true
        && drain["publication_authorized"] == false
        && drain["pid1_success_cursor"]
            .as_str()
            .is_some_and(|s| !s.is_empty());
    let watcher_ok = rows[WATCHER]["InvocationID"] == watcher["watcher"]["InvocationID"]
        && rows[WATCHER]["ActiveState"] == "inactive"
        && rows[WATCHER]["Result"] == "success"
        && rows[WATCHER]["ExecMainStatus"] == "0";
    let dispatch_failed = dispatch_bound
        && dispatcher["ActiveState"] == "failed"
        && dispatcher["Result"] == "exit-code"
        && dispatcher["ExecMainStatus"]
            .as_str()
            .and_then(|s| s.parse::<u32>().ok())
            .is_some_and(|code| code != 0);
    let no_verification = [&admission, &launch, &poh, &strict, &done, &drain]
        .iter()
        .all(|d| d.is_null());
    let diagnostic = admission_diagnostic(dispatcher, dispatch_failed, no_verification, |id| {
        stale_census_evidence(r.sudo, id)
    });
    let summary = if !checkpoint_ok(t) {
        "Producer exit recorded. Private checkpoint success is unconfirmed."
    } else if verified {
        "Private checkpoint, PoH, overlap and verifier drain recorded. Legacy handoff required."
    } else if complete {
        "Private verification completion recorded. Verifier drain still unconfirmed."
    } else if diagnostic.is_some() {
        "Checkpoint 99,958,116 recorded. Verification dispatch failed before admission. Census reported stale/future evidence. PoH and overlap pending."
    } else if dispatch_failed && no_verification {
        "Checkpoint 99,958,116 recorded. Verification dispatch failed before admission. PoH and overlap pending."
    } else if full {
        "Private PoH recorded. Check overlap, completion and verifier drain."
    } else if launched
        && rows[READER]["InvocationID"] == *vid
        && rows[READER]["ActiveState"] == "active"
    {
        "Private checkpoint recorded. Independent verifier active."
    } else {
        "Private checkpoint recorded. Check verification dispatch, PoH, overlap and drain."
    };
    Ok(
        json!({"summary":summary,"watcher_succeeded":watcher_ok,"dispatch_bound":dispatch_bound,
        "dispatch_failed":dispatch_failed,"dispatch_diagnostic":diagnostic,"admission_bound":admitted,"launch_bound":launched,
        "full_poh_bound":full,"strict_overlap_bound":overlap,"completion_bound":complete,
        "verified_drain_bound":verified}),
    )
}

fn checkpoint(r: &mut Receipts, m: &V, owner: &Owner, rows: &V) -> Result<V> {
    let launch = r.bound("launch", RUN, "cadence-registration", &m["launch"])?;
    let watcher = r.bound("watcher", RUN, "terminal-watcher", &m["terminal_watcher"])?;
    let scope = r.bound("scope", VERIFY, "dispatch-scope", &m["verifier_scope"])?;
    ensure!(
        launch_matches(&launch, owner)
            && launch["invocation_id"] == owner.iid
            && launch["epoch"] == 231
            && launch["unit"] == PRODUCER
            && launch["diagnostic_only"] == true
            && launch["canonical_epoch_publication_authorized"] == false
            && watcher["unit"] == WATCHER
            && watcher["registration"] == m["launch"]
            && iid(&watcher["watcher"]["InvocationID"])
            && watcher["publication_authorized"] == false
            && scope["producer"] == PRODUCER
            && scope["handback_unit"] == DISPATCH
            && scope["collection_unit"] == COLLECT
            && scope["publication_authorized"] == false
            && scope["guarded_replay_profile"] == launch["profile"]
            && scope["full_positions"] == 38742
            && scope["strict_positions"] == 30675,
        "legacy checkpoint registration mismatch"
    );
    let t = r.read("terminal", RUN, "terminal")?;
    if t.is_null() {
        return Ok(
            json!({"summary":"No terminal receipt for the imported producer. Original exit and drain required."}),
        );
    }
    let exit = r.bound("pid1_exit", RUN, "exit/pid1-exit", &t["pid1_exit"])?;
    ensure!(
        terminal_ok(&t, &exit, owner, &m["launch"]),
        "terminal conflicts with imported owner"
    );
    let guard = &t["guard"];
    let timer = &t["timer"];
    ensure!(
        guard["Id"] == GUARD && timer["Id"] == TIMER,
        "foreign guard or timer"
    );
    let mut result = verifier(r, rows, &t, &watcher, &scope)?;
    result["terminal"] = json!({"checkpoint_recorded":checkpoint_ok(&t),
        "last_slot":t["last_slot"].as_u64(),"positions":t["recorded_positions"].as_u64(),
        "archive_bytes":t["private_output"]["archive"]["identity"]["bytes"].as_u64(),
        "producer_drained":true,"producer_status":t["producer"]["ExecMainStatus"],
        "guard_drained":t["guard_drained"] == true && drained(guard),
        "timer_inactive":timer["ActiveState"] == "inactive" && timer["Job"] == "",
        "guard_failed_after_producer_exit":after_exit(&t) && guard["ActiveState"]=="failed" && guard["Result"]=="exit-code",
        "guard_invocation_matches":iid(&guard["InvocationID"]) && guard["InvocationID"] == rows[GUARD]["InvocationID"]});
    Ok(result)
}

/// A change in these observations can explain a hold but cannot release it.
/// Return only bounded facts, without a changing sample clock, so the controller
/// can avoid creating a new evidence row for every identical observation.
pub fn inspect(db: &Db, e: &Epoch, sudo: bool) -> Result<V> {
    let owner = e.owner.as_ref().context("no imported owner")?;
    ensure!(
        e.imported
            && e.operation.is_none()
            && !owner.remote
            && owner.host == db.config.node
            && owner.boot == boot()?
            && owner.pid > 1
            && owner.ticks > 0
            && iid(&json!(owner.iid))
            && owner.cgroup == format!("/system.slice/{}", owner.unit),
        "not the original local legacy owner"
    );
    let m = measurement(db, e.epoch)?;
    let mut r = Receipts {
        sudo,
        refs: json!({}),
    };
    let names: &[&str] = match (e.epoch, owner.unit.as_str()) {
        (231, PRODUCER) => &[PRODUCER, WATCHER, GUARD, TIMER, DISPATCH, READER, COLLECT],
        (256, UPLOAD) => &[UPLOAD],
        _ => anyhow::bail!("no bound observer for this legacy unit"),
    };
    let rows = units(names)?;
    let mut result = if e.epoch == 231 {
        checkpoint(&mut r, &m, owner, &rows)?
    } else {
        delivery(&mut r, &m, owner, e.archive_bytes, &rows[UPLOAD])?
    };
    result["epoch"] = json!(e.epoch);
    result["invocation_id"] = json!(owner.iid);
    result["units"] = rows;
    result["receipts"] = r.refs;
    result["handoff_required"] = V::Bool(true);
    result["release_authorized"] = V::Bool(false);
    result["publication_authorized"] = V::Bool(false);
    Ok(result)
}

// A physically absent writer is not a reservation against unrelated work.
// Neither of these observations transfers a claim or authorizes its files.
fn closed_observation(e: &Epoch, v: &V) -> bool {
    let Some(o) = e.owner.as_ref() else {
        return false;
    };
    if !e.held
        || !e.imported
        || e.operation.is_some()
        || o.remote
        || o.matched
        || v["invocation_id"] != o.iid
        || v["epoch"] != e.epoch
        || v["release_authorized"] != false
        || v["publication_authorized"] != false
        || v["handoff_required"] != true
    {
        return false;
    }
    match (e.epoch, o.unit.as_str()) {
        (231, PRODUCER) => {
            v["terminal"]["producer_drained"] == true
                && v["terminal"]["guard_drained"] == true
                && v["terminal"]["timer_inactive"] == true
                && v["terminal"]["checkpoint_recorded"] == true
                && v["dispatch_bound"] == true
                && v["dispatch_failed"] == true
                && v["admission_bound"] == false
                && v["launch_bound"] == false
        }
        (256, UPLOAD) => {
            v["matching_reports_without_acceptance"] == true
                && failed_uploader(o, &v["units"][UPLOAD])
        }
        _ => false,
    }
}

fn silent(rows: &V, names: &[&str]) -> bool {
    names.iter().all(|&name| {
        let u = &rows[name];
        u["Id"] == name
            && u["Job"] == ""
            && matches!(u["LoadState"].as_str(), Some("loaded" | "not-found"))
            && if name == TIMER {
                u["ActiveState"] == "inactive" && u["SubState"] == "dead"
            } else {
                drained(u)
                    && u["Restart"] == "no"
                    && u["NRestarts"] == "0"
                    && matches!(u["SubState"].as_str(), Some("dead" | "failed"))
            }
    })
}

pub(crate) fn sample_closed(db: &Db, e: &Epoch, sudo: bool) -> Result<()> {
    let key = format!("legacy_idle:{}", e.epoch);
    let now = crate::state::now();
    let proof = inspect(db, e, sudo)
        .ok()
        .filter(|v| closed_observation(e, v));
    let record=proof.map(|v|json!({"generation":db.generation,"at":now,"owner":e.owner,"units":v["units"],"receipts":v["receipts"]}));
    crate::state::put(&db.conn, &key, &record)
}

pub(crate) fn idle_claim(db: &Db, e: &Epoch) -> bool {
    let Some(o) = e.owner.as_ref() else {
        return false;
    };
    let names: &[&str] = match (e.epoch, o.unit.as_str()) {
        (231, PRODUCER) => &[PRODUCER, WATCHER, GUARD, TIMER, DISPATCH, READER, COLLECT],
        (256, UPLOAD) => &[UPLOAD],
        _ => return false,
    };
    if o.matched
        || o.remote
        || !e.held
        || !e.imported
        || e.operation.is_some()
        || boot().ok().as_ref() != Some(&o.boot)
    {
        return false;
    }
    let Ok(Some(proof)) = crate::state::get::<V>(&db.conn, &format!("legacy_idle:{}", e.epoch))
    else {
        return false;
    };
    if proof["generation"] != db.generation
        || proof["owner"] != json!(o)
        || !proof["at"]
            .as_i64()
            .is_some_and(|t| (0..=90).contains(&(crate::state::now() - t)))
        || !silent(&proof["units"], names)
    {
        return false;
    }
    let absent = |p: String| matches!(fs::symlink_metadata(p),Err(e) if e.kind()==std::io::ErrorKind::NotFound);
    (0..2).all(|_| {
        absent(format!("/proc/{}", o.pid))
            && names
                .iter()
                .all(|n| absent(format!("/sys/fs/cgroup/system.slice/{n}")))
            && units(names).is_ok_and(|u| u == proof["units"])
    })
}

#[test]
fn inactive_status_needs_no_job_group_or_restart() {
    let mut rows = json!({});
    rows[UPLOAD] = json!({"Id":UPLOAD,"Job":"","LoadState":"loaded","ActiveState":"failed","SubState":"failed","MainPID":"0","ControlPID":"0","ControlGroup":"","Restart":"no","NRestarts":"0"});
    assert!(silent(&rows, &[UPLOAD]));
    for field in [
        "Job",
        "MainPID",
        "ControlPID",
        "ControlGroup",
        "Restart",
        "NRestarts",
        "ActiveState",
        "SubState",
    ] {
        let mut modified = rows.clone();
        modified[UPLOAD][field] = json!("1");
        assert!(!silent(&modified, &[UPLOAD]));
    }
    assert!(!silent(&rows, &[TIMER, UPLOAD]));
}

#[cfg(test)]
mod tests {
    use super::*;
    fn owner(unit: &str) -> Owner {
        Owner {
            unit: unit.into(),
            host: "unit-test".into(),
            boot: "abc-def".into(),
            iid: "a".repeat(32),
            pid: 17,
            ticks: 23,
            cgroup: format!("/system.slice/{unit}"),
            exe: "/example".into(),
            ram: 1,
            cpus: "1".into(),
            phase: "external".into(),
            observed: 1,
            matched: false,
            remote: false,
        }
    }

    #[test]
    fn failed_uploader_diagnostic_only_applies_to_the_stopped_original() {
        let mut o = owner(UPLOAD);
        o.pid = 3236557;
        o.ticks = 31200480;
        o.boot = "6d947943-ee2d-44ea-a0b5-bf86f46c9f1f".into();
        o.iid = "9090da0046434fa5892be998b79f78f6".into();
        let row = json!({"Id":UPLOAD,"InvocationID":o.iid,"LoadState":"loaded",
            "ActiveState":"failed","SubState":"failed","Result":"exit-code",
            "ExecMainPID":"3236557","ExecMainCode":"1","ExecMainStatus":"1",
            "MainPID":"0","ControlPID":"0","Job":"","ControlGroup":"","Restart":"no","NRestarts":"0"});
        assert!(failed_uploader(&o, &row));
        for key in row.as_object().unwrap().keys() {
            let mut bad = row.clone();
            bad[key] = json!("other");
            assert!(!failed_uploader(&o, &bad), "{key}");
        }
        o.matched = true;
        assert!(!failed_uploader(&o, &row));
        let file = format!("{}/remote-plugin.json", playback::FAILED_DIR);
        assert!(trusted_file(&file, libc::S_IFREG | 0o400, 0, 1));
        for mode in [0o600, 0o440, 0o444, 0o500] {
            assert!(!trusted_file(&file, libc::S_IFREG | mode, 0, 1));
        }
    }

    #[test]
    fn admission_diagnostic_requires_exact_failed_dispatch_and_positive_evidence() {
        let id = "6f96c8a664b040a09a7d7834bb426ba8";
        let unit = json!({"Id":DISPATCH,"InvocationID":id});
        assert_eq!(
            admission_diagnostic(&unit, true, true, |query| query == id),
            Some("stale/future evidence")
        );
        assert_eq!(admission_diagnostic(&unit, true, true, |_| false), None);
        assert_eq!(
            admission_diagnostic(&unit, true, true, |query| query == "other"),
            None
        );
        for (row, failed, missing) in [
            (unit.clone(), false, true),
            (unit, true, false),
            (json!({"Id":WATCHER,"InvocationID":id}), true, true),
            (json!({"Id":DISPATCH,"InvocationID":"invalid"}), true, true),
            (json!({"Id":DISPATCH}), true, true),
        ] {
            assert!(
                admission_diagnostic(&row, failed, missing, |_| panic!("unbound journal query"))
                    .is_none()
            );
        }
    }

    #[test]
    fn pid1_exit_and_terminal_must_describe_the_same_producer() {
        let o = owner(PRODUCER);
        let registration = json!({"path":"registration","sha256":"digest"});
        let row = json!({"Id":PRODUCER,"InvocationID":o.iid,"ActiveState":"inactive","MainPID":"0",
            "ControlPID":"0","ControlGroup":"","Job":"","ExecMainPID":"17","Result":"success",
            "ExecMainStatus":"0","ExecMainCode":"1","ExecMainExitTimestampMonotonic":"100"});
        let terminal = json!({"epoch":231,"schema":"foundation-epoch231-hourly-terminal-v1",
            "boot_id":"abcdef","producer":row,"unit":PRODUCER,"producer_pid":17,
            "invocation_id":o.iid,"producer_drained":true,"publication_authorized":false,
            "launch":registration,"guard":{"ExecMainStartTimestampMonotonic":"101"},
            "bootstrap_slot":99919374,"first_recorded_slot":99919375,"recorded_positions":38742,
            "last_slot":99958116,"state":"checkpoint-verified","failure":null,
            "private_output":{"terminal_checkpoint":{"slot":99958116,"slot_complete":true}}});
        let exit = json!({"schema":"foundation-epoch231-hourly-pid1-exit-v1","properties":row,
            "boot_id":"abcdef","producer_pid":17,"producer_invocation":o.iid,"launch":registration});
        assert!(terminal_ok(&terminal, &exit, &o, &registration));
        assert!(checkpoint_ok(&terminal) && after_exit(&terminal));
        assert!(!terminal_ok(&terminal, &V::Null, &o, &registration));
        for key in [
            "producer_pid",
            "invocation_id",
            "launch",
            "publication_authorized",
            "boot_id",
            "producer_drained",
        ] {
            let mut bad = terminal.clone();
            bad[key] = V::Null;
            assert!(!terminal_ok(&bad, &exit, &o, &registration), "{key}");
        }
        let mut bad = terminal.clone();
        bad["producer"]["ExecMainStatus"] = json!("1");
        bad["guard"]["ExecMainStartTimestampMonotonic"] = json!("99");
        assert!(!checkpoint_ok(&bad) && !after_exit(&bad));
    }

    #[test]
    fn foreign_dispatch_failure_does_not_explain_this_checkpoint() {
        let unit = json!({"Id":DISPATCH,"InvocationID":"1".repeat(32)});
        let refs = json!({"watcher":"w","scope":"s","launch":"r","terminal":"t"});
        let scope = json!({"actor":"actor"});
        let mut dispatch = json!({"owner":unit,"scope":"s","actor":"actor","publication_authorized":false,
            "closure":{"terminal":"t","registration":"r","watcher":"w",
                "pid1_success":{(PRODUCER):"cursor-a",(WATCHER):"cursor-b"}}});
        assert!(dispatch_closed(&dispatch, &unit, &refs, &scope));
        assert!(!dispatch_closed(&dispatch, &V::Null, &refs, &scope));
        for key in ["terminal", "registration", "watcher", "pid1_success"] {
            let mut bad = dispatch.clone();
            bad["closure"][key] = V::Null;
            assert!(!dispatch_closed(&bad, &unit, &refs, &scope), "{key}");
        }
        dispatch["owner"]["InvocationID"] = json!("2".repeat(32));
        assert!(!dispatch_closed(&dispatch, &unit, &refs, &scope));
    }

    #[test]
    fn legacy_writer_mode_is_scoped_to_one_root_owned_single_link_file() {
        let mode = libc::S_IFREG | 0o600;
        assert!(trusted_file(R2_RECEIPT, mode, 0, 1));
        assert!(trusted_file("completion.json", libc::S_IFREG | 0o400, 0, 1));
        assert!(!trusted_file("completion.json", mode, 0, 1));
        assert!(!trusted_file(R2_RECEIPT, mode, 1, 1));
        assert!(!trusted_file(R2_RECEIPT, mode, 0, 2));
        assert!(!trusted_file(R2_RECEIPT, mode | 0o020, 0, 1));
        assert!(!trusted_file(R2_RECEIPT, libc::S_IFLNK | 0o600, 0, 1));
    }

    #[test]
    fn archive_readback_does_not_establish_collector_completion() {
        let o = owner(UPLOAD);
        let digest = "c".repeat(64);
        let refs = json!({"launch":{"path":"launch"},"readback":{"path":"readback"},
            "playback":{"path":"playback"},"inventory":{"path":"inventory"},"local":{"path":"local"}});
        let archive = json!({"sha256":digest});
        let receipt = json!({"schema":"jetstreamer-horizon-r2-receipt-v1","epoch":256,
            "bucket":"solana-archive-with-accounts-data","archive_key":"epoch-256.jet",
            "checksum_key":"epoch-256.jet.sha256","archive_sha256":digest,"archive_etag":"etag",
            "archive_length":77,"remote_sha256_readback":true,"current_reader_playback":{"path":"playback"},"verified_unix_seconds":120});
        assert!(readback_ok(&receipt, &archive, 77));
        assert!(!readback_ok(&receipt, &archive, 78));
        assert!(!delivery_done(&V::Null, &o, &refs, &receipt));
        let done = json!({"schema":"foundation-epoch256-recovery-delivery-completion-v1",
            "epoch":256,"launch":refs["launch"],"invocation_id":o.iid,"physically_drained":true,
            "pid1_success":"cursor","local_retirement_authorized":false,"publication_authorized":false,
            "readback":{"archive_sha256":digest,"archive_length":77,"archive_etag":"etag",
                "full_epoch_positions":432000,"whole_sha256_readback":true,"local":refs["local"],"inventory":refs["inventory"],
                "verified_seconds":120,"reader_commit":playback::READER,
                "playback":receipt["current_reader_playback"],"receipt":refs["readback"]}});
        assert!(delivery_done(&done, &o, &refs, &receipt));
        for key in [
            "local",
            "inventory",
            "playback",
            "receipt",
            "reader_commit",
            "verified_seconds",
        ] {
            let mut bad = done.clone();
            bad["readback"][key] = json!({});
            assert!(!delivery_done(&bad, &o, &refs, &receipt), "{key}");
        }
        for key in [
            "invocation_id",
            "launch",
            "readback",
            "physically_drained",
            "pid1_success",
            "publication_authorized",
        ] {
            let mut bad = done.clone();
            bad[key] = V::Null;
            assert!(!delivery_done(&bad, &o, &refs, &receipt), "{key}");
        }
    }
}
