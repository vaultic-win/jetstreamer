//! Retire the four exact expired Foundation status publications after owner reconciliation.
use super::*;
use std::{os::fd::AsRawFd, os::unix::fs::PermissionsExt};

const BUCKET: &str = "solana-archive-with-accounts-data";
const LOCAL_ARCHIVES: &str = "/home/ubuntu/horizon";
const PLANS: &str = "/home/ubuntu/.jetstreamer-private/";
const LOCK: &str = "/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock";
const PLAN: &str = "foundation-expired-status-cleanup-plan-v1";
const INTENT: &str = "foundation-expired-status-cleanup-intent-v1";
const DONE: &str = "foundation-expired-status-cleanup-completion-v1";
const CLEAN_EXIT: &str = "7ad2d189f7e94e70a38c781354912448";
const STOPPED: &str = "9d1aaa27d60140bd96365438aad20286";
const OPERATOR: &str = "01a1f8f4-293b-7a91-a36e-2e7658bba721";
const REPAIR_292_UNIT: &str = "foundation-292-bootstrap-repair-v335.service";
const REPAIR_292_INVOCATION: &str = "342ada05faec42af85f50f531841acba";
const NATIVE_275_STATUS: &str = "ea62e4a77370bc2f8c39b43cb37960e0b74b4b0d32adc2cfd556a353f395bbd6";

#[derive(Clone, Copy)]
struct Profile {
    epoch: u64,
    etag: &'static str,
    raw: &'static str,
    publication: &'static str,
    publication_intent: &'static str,
    terminal: &'static str,
    unit: &'static str,
    invocation: &'static str,
}

const PROFILES: [Profile; 4] = [
    Profile {
        epoch: 228,
        etag: "2fa05b4a5c8d59da321cd3f9d5de3cc7",
        raw: "a98091af26734323815407c9764de4905561cab2d682f29346e5e6a02665f4ad",
        publication: "72fa8d15029193b7b80662687f6e229632674dbdd88a6203e45460a8492f826c",
        publication_intent: "0125c219e2df40b1c40876bdcfd762ee2aaf01f91c20784fd598766338d4eff5",
        terminal: "51cc6b025cc91653d592f4788afaa1ffa3ff3b7a3ba086f6e4ac6147916919af",
        unit: "horizon-qualify-228-demotion-root-tail-16d4b158-v1.service",
        invocation: "5566869f329b46309aa8a2ea8f46047a",
    },
    Profile {
        epoch: 275,
        etag: "39eff2dcc1e880e3d855db2a6857ec0e",
        raw: "c6bccc415483fb2921327fd48d4f25ed5fe792a3250577615e7f4e522e7ba6e6",
        publication: "b56789fcbda4a253065493517f49f4b107de1b51b2cd7a8a22e7f25df23540d7",
        publication_intent: "fed938f017f91be073a6c562133abfe50f7f841ea36a48f891debd116d25c55b",
        terminal: "3bf7f295b21105b6af847f4d27a293b87bf4e5aa2a9b888016ac238d332709aa",
        unit: "horizon-qualify-275-root-singleton-v301.service",
        invocation: "356b1b94bd19492abc2085991a99aa35",
    },
    Profile {
        epoch: 288,
        etag: "b5ff37a80951cae3eb2b13409926e71f",
        raw: "f33137b8ecee8108b55a27d7f83bc302386d81c41e100c1adb8c9388426b7fe5",
        publication: "a91ce3cedccafb345d40513eca05eca7f85a23c7fc1c8aebd442451e90c4aced",
        publication_intent: "77a80de88e9e97cbf2dfec654144ad09bcfd5c401521480baa567da2457244fb",
        terminal: "fe0895438e423135c37541fcfab74452e75be1d0661d7fa8bc25899f1515c6a6",
        unit: "horizon-qualify-288-root-shrink-debt-v1.service",
        invocation: "88edf4dd09f343c9ac90cfff907c7b18",
    },
    Profile {
        epoch: 292,
        etag: "7617d72f3a05f0bba89b73e275e186fd",
        raw: "399d27eb10d092176d3c25f3b9157a0a61ae4ab1976cd49ea9eb76b2663d0936",
        publication: "2061cd22d0596e311e33e19925c11347de993543b6cce279af1c9ea58103fa33",
        publication_intent: "ab7bf6af7eff3115f8b091fc8ce4bb70d31edd43f140712c0031502a1955b35a",
        terminal: "81cf3186abb14fb2033104606e761baa0b57b1d6468d206ca28511e1fffef48d",
        unit: "horizon-qualify-292-root-singleton-v322.service",
        invocation: "ed9666c18ff34ef3bb1cca59131a323b",
    },
];

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Cleanup {
    schema: String,
    epoch: u64,
    fleet: Bound,
    publication: Bound,
    publication_intent: Bound,
    raw_status: Bound,
    terminal: Bound,
    #[serde(default)]
    owner_pid1_exit: Option<Bound>,
    repair_backlog: Bound,
    exclusive_foundation_ownership: bool,
    no_active_operator_or_subagent_repair: bool,
    authenticated_other_host_handoffs: Vec<Value>,
}

fn read_json(reference: &Bound, label: &str) -> Result<Value> {
    Ok(serde_json::from_slice(&bound_bytes(
        reference,
        64 << 10,
        label,
    )?)?)
}

fn nested(value: &Value, label: &str) -> Result<Value> {
    read_json(&serde_json::from_value(value.clone())?, label)
}

fn profile(plan: &Cleanup) -> Result<Profile> {
    let profile = PROFILES
        .iter()
        .copied()
        .find(|entry| entry.epoch == plan.epoch)
        .context("unsupported Foundation expired status epoch")?;
    ensure!(
        plan.schema == PLAN
            && plan.exclusive_foundation_ownership
            && plan.no_active_operator_or_subagent_repair
            && plan.authenticated_other_host_handoffs.is_empty(),
        "Foundation owner review is missing or has current work"
    );
    ensure!(
        plan.publication.sha256 == profile.publication
            && plan.publication_intent.sha256 == profile.publication_intent
            && plan.raw_status.sha256 == profile.raw
            && plan.terminal.sha256 == profile.terminal,
        "Foundation expired status receipt identity changed"
    );
    Ok(profile)
}

fn published_status(plan: &Cleanup, profile: Profile, key: &str) -> Result<(EpochStatus, Vec<u8>)> {
    let raw = bound_bytes(
        &plan.raw_status,
        MAX_STATUS_BYTES,
        "original status readback",
    )?;
    let status: EpochStatus = serde_json::from_slice(&raw)?;
    validate_epoch_status(&status, profile.epoch)?;
    let publication = read_json(&plan.publication, "original publication")?;
    let intent = read_json(&plan.publication_intent, "original publication intent")?;
    ensure!(
        publication["key"] == key
            && intent["key"] == key
            && publication["intent"] == json!(plan.publication_intent)
            && publication["readback"] == json!(plan.raw_status)
            && publication["etag"] == format!("\"{}\"", profile.etag)
            && publication["authenticated_exact_byte_readback"] == true,
        "publication does not bind the exact Foundation status key and bytes"
    );
    if profile.epoch == 275 {
        let binding: Bound = serde_json::from_value(publication["native"].clone())?;
        ensure!(
            binding.sha256 == NATIVE_275_STATUS,
            "epoch 275 native publication changed"
        );
        bound_bytes(&binding, MAX_STATUS_BYTES, "native 275 status publication")?;
        let (receipt, path, digest) = latest_status_publication_receipt(
            binding
                .path
                .parent()
                .context("status receipt has no parent")?,
            BUCKET,
            profile.epoch,
        )?;
        ensure!(
            path == binding.path
                && digest == binding.sha256
                && receipt.status == status
                && receipt.object_etag == profile.etag
                && receipt.controller_invocation_id == profile.invocation
                && receipt.producer_invocation_id == profile.invocation
                && intent["owner"]["unit"] == profile.unit
                && intent["owner"]["invocation_id"] == profile.invocation
                && intent["payload"] == json!(status),
            "epoch 275 native publication was replaced or has a different replay owner"
        );
    } else {
        match profile.epoch {
            228 => ensure!(
                intent["owner"]
                    == json!({"controller":OPERATOR,"epoch":228,"phase":"full-replay preparation"})
                    && intent["payload"] == json!(status),
                "epoch 228 operator publication differs"
            ),
            288 => ensure!(
                intent["owner"]
                    == json!({"controller":OPERATOR,"epoch":288,"phase":"physical-budget repair"})
                    && intent["terminal"] == json!(plan.terminal),
                "epoch 288 operator publication differs"
            ),
            292 => ensure!(
                intent["owner"]["InvocationID"] == REPAIR_292_INVOCATION
                    && intent["epoch"] == 292
                    && intent["terminal"]["stop"]
                        == read_json(&plan.terminal, "292 terminal")?["stop_receipt"],
                "epoch 292 repair publication differs"
            ),
            _ => unreachable!("bounded profiles"),
        }
        if profile.epoch != 228 {
            let payload: Bound = serde_json::from_value(intent["payload"].clone())?;
            ensure!(
                publication["archive_publication_authorized"] == false
                    && bound_bytes(&payload, MAX_STATUS_BYTES, "original operator payload")? == raw,
                "operator replacement bytes differ from authenticated readback"
            );
        }
    }
    Ok((status, raw))
}

fn exit_identity(event: &Value, unit: &str, invocation: &str) -> bool {
    event["UNIT"] == unit
        && event["INVOCATION_ID"] == invocation
        && matches!(event["MESSAGE_ID"].as_str(), Some(CLEAN_EXIT | STOPPED))
}

fn exit_event(event: &Value, unit: &str, invocation: &str) -> bool {
    event["_PID"] == "1" && event["_UID"] == "0" && exit_identity(event, unit, invocation)
}

fn additional_owner_exit(plan: &Cleanup, profile: Profile) -> Result<()> {
    let (digest, unit, invocation) = match profile.epoch {
        275 => (
            "065caf450ffe568e6d38ca3c56ac86647607980a5281a2ca60ceb4ac3686ec16",
            profile.unit,
            profile.invocation,
        ),
        292 => (
            "7e1c9a52d566feb4330c91deca922e36ca1f2ed1fa77db2b8ab9b7065b8b333c",
            REPAIR_292_UNIT,
            REPAIR_292_INVOCATION,
        ),
        _ => {
            ensure!(
                plan.owner_pid1_exit.is_none(),
                "unexpected additional owner exit"
            );
            return Ok(());
        }
    };
    let reference = plan
        .owner_pid1_exit
        .as_ref()
        .context("exact additional owner PID 1 exit missing")?;
    ensure!(
        reference.sha256 == digest
            && exit_event(
                &read_json(reference, "additional owner PID 1 exit")?,
                unit,
                invocation
            ),
        "additional owner PID 1 exit differs"
    );
    Ok(())
}

fn drained(row: &Value) -> bool {
    row["ActiveState"] == "inactive"
        && row["MainPID"] == "0"
        && matches!(row["ControlGroup"].as_str(), None | Some(""))
        && matches!(row["Job"].as_str(), None | Some(""))
}

fn exact_terminal(plan: &Cleanup, profile: Profile) -> Result<()> {
    let terminal = read_json(&plan.terminal, "retained original terminal")?;
    let events = match profile.epoch {
        228 => {
            ensure!(
                terminal["producer_drained"] == true && terminal["last_slot"] == 98_520_511,
                "original 228 producer did not close at the recorded guard stop"
            );
            terminal["pid1"].clone()
        }
        275 | 292 => {
            let native = nested(&terminal["native_exit"], "original PID 1 exit evidence")?;
            let started = nested(&terminal["registration"], "original producer registration")?;
            ensure!(
                terminal["epoch"] == profile.epoch
                    && terminal["producer"]["Id"] == profile.unit
                    && drained(&terminal["producer"])
                    && drained(&terminal["guard_drained"])
                    && terminal["timer_drained"]["ActiveState"] == "inactive"
                    && started["epoch"] == profile.epoch
                    && started["producer"] == profile.unit
                    && started["invocation_id"] == profile.invocation,
                "original replay, guard or timer drain differs"
            );
            if profile.epoch == 275 {
                native["manager_journal"].clone()
            } else {
                native["pid1_records"].clone()
            }
        }
        288 => {
            ensure!(
                terminal["epoch"] == 288
                    && terminal["unit"] == profile.unit
                    && terminal["invocation_id"] == profile.invocation
                    && terminal["guard_drained"] == true
                    && drained(&terminal["producer"])
                    && drained(&terminal["guard_service_after"])
                    && terminal["guard_timer_after"]["ActiveState"] == "inactive",
                "original 288 producer/guard drain differs"
            );
            json!([terminal["pid1_stop"]])
        }
        _ => unreachable!("bounded profiles"),
    };
    ensure!(
        events
            .as_array()
            .is_some_and(|events| events.iter().any(|event| {
                // The original 275 guard terminal stored selected fields from the PID 1 journal.
                // Its exact original `_PID` and `_UID` are re-bound by the separate exit record.
                if profile.epoch == 275 {
                    exit_identity(event, profile.unit, profile.invocation)
                } else {
                    exit_event(event, profile.unit, profile.invocation)
                }
            })),
        "original producer PID 1 exit is absent"
    );
    additional_owner_exit(plan, profile)
}

fn target_claim(claim: &Value, epoch: u64) -> bool {
    claim["epoch"] == epoch
        || claim["scope_first_epoch"]
            .as_u64()
            .zip(claim["scope_last_epoch"].as_u64())
            .is_some_and(|(first, last)| first <= epoch && epoch <= last)
}

fn fleet_clear(
    fleet: &Value,
    profile: Profile,
    key: &str,
    status: &EpochStatus,
    next_action: &str,
    absent: bool,
) -> Result<()> {
    let mut entries = fleet["epochs"]
        .as_array()
        .context("fleet epochs absent")?
        .iter()
        .filter(|row| row["epoch"] == profile.epoch);
    let row = entries.next().context("fleet target epoch absent")?;
    ensure!(entries.next().is_none(), "fleet target epoch is not unique");
    let observed = &row["status"];
    let exact = observed["key"] == key
        && observed["etag"] == profile.etag
        && observed["sha256"] == profile.raw
        && observed["payload"] == json!(status)
        && observed["classification"] == "stale-or-orphaned"
        && observed["current_eta_valid"] == false;
    ensure!(
        row["state"] == "failed-needs-repair"
            && row["next_action"] == next_action
            && (exact || (absent && observed.is_null())),
        "fleet has a changed status or repair state"
    );
    for role in ["active", "pipelines", "diagnostics"] {
        for claim in fleet[role]
            .as_array()
            .with_context(|| format!("fleet {role} absent"))?
        {
            if target_claim(claim, profile.epoch) {
                ensure!(
                    role != "active"
                        && claim["live"] == false
                        && matches!(
                            claim["unit"]["ActiveState"].as_str(),
                            Some("inactive" | "failed")
                        )
                        && claim["unit"]["MainPID"] == "0"
                        && matches!(claim["unit"]["ControlGroup"].as_str(), None | Some("")),
                    "fleet still has an active target {role} claim"
                );
            }
        }
    }
    if let Some(auxiliary) = fleet["auxiliary_diagnostics"].as_array() {
        ensure!(
            !auxiliary
                .iter()
                .any(|row| target_claim(row, profile.epoch) && row["live"] != false),
            "fleet still has an auxiliary target claim"
        );
    }
    Ok(())
}

pub(super) fn target_unit(name: &str, epoch: u64) -> bool {
    if name
        .split(|c: char| !c.is_ascii_digit())
        .any(|part| part.parse::<u64>() == Ok(epoch))
    {
        return true;
    }
    let parts: Vec<_> = name.split('-').collect();
    parts.windows(2).any(|pair| {
        let first = pair[0]
            .strip_prefix('e')
            .or_else(|| pair[0].strip_prefix("epoch"));
        first
            .and_then(|first| first.parse::<u64>().ok())
            .zip(pair[1].parse::<u64>().ok())
            .is_some_and(|(first, last)| {
                201 <= first && first <= epoch && epoch <= last && last <= 300
            })
    })
}

fn loaded_cleared_228(owner: &Value, profile: Profile) -> bool {
    profile.epoch == 228
        && owner["Id"] == profile.unit
        && owner["LoadState"] == "loaded"
        && owner["SubState"] == "dead"
        && owner["InvocationID"] == ""
        && owner["ControlGroup"] == ""
        && owner["NRestarts"] == "0"
        && owner["Result"] == "success"
        && drained(owner)
}

fn exact_cleared_228_lifecycle(records: &[Value], profile: Profile) -> bool {
    let mut deactivated_boot = None;
    let mut stopped = false;
    for event in records {
        if event["_PID"] != "1" || event["_UID"] != "0" || event["UNIT"] != profile.unit {
            return false;
        }
        if event["INVOCATION_ID"] != profile.invocation {
            if deactivated_boot.is_some() {
                return false;
            }
            continue;
        }
        match event["MESSAGE_ID"].as_str() {
            Some(CLEAN_EXIT) if deactivated_boot.is_none() => {
                deactivated_boot = event["_BOOT_ID"].as_str().filter(|boot| !boot.is_empty());
            }
            Some(STOPPED)
                if deactivated_boot.is_some() && event["_BOOT_ID"].as_str() == deactivated_boot =>
            {
                stopped = true;
            }
            Some(CLEAN_EXIT | STOPPED) => return false,
            // Later accounting messages for the same closed invocation are normal.
            Some("7d4958e842da4a758f6c1cdc7b36dcc5" | "39f53479d3a045ac8e11786248231fbf")
                if deactivated_boot.is_some() =>
            {
                return false;
            }
            _ => (),
        }
    }
    stopped
}

fn verify_loaded_cleared_228(owner: &Value, profile: Profile) -> Result<()> {
    // Query the unit across invocations to catch a newer start even after PID 1
    // has cleared its InvocationID too.
    let journal = ProcessCommand::new("journalctl")
        .args([
            "--no-pager",
            "--output=json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={}", profile.unit),
        ])
        .output()?;
    ensure!(
        journal.status.success(),
        "cannot authenticate epoch 228 unit journal"
    );
    let records = std::str::from_utf8(&journal.stdout)?
        .lines()
        .map(serde_json::from_str)
        .collect::<serde_json::Result<Vec<Value>>>()?;
    ensure!(
        exact_cleared_228_lifecycle(&records, profile),
        "epoch 228 exact PID 1 closure is incomplete or has a newer invocation"
    );
    let job = ProcessCommand::new("systemctl")
        .args(["show", profile.unit, "--property=Job", "--value"])
        .output()?;
    ensure!(
        job.status.success()
            && std::str::from_utf8(&job.stdout)?.trim().is_empty()
            && fleet::unit(profile.unit)? == *owner,
        "epoch 228 loaded owner changed or acquired a job during journal verification"
    );
    Ok(())
}

fn unit_census(fleet: &Value, profile: Profile) -> Result<Value> {
    let current = claim_census(fleet, None)?;
    let mut target = serde_json::Map::new();
    let possible_owners = current.as_object().context("missing manager census")?;
    for name in possible_owners
        .keys()
        .filter(|name| target_unit(name, profile.epoch))
    {
        let owner = &possible_owners[name];
        ensure!(
            matches!(owner["ActiveState"].as_str(), Some("inactive" | "failed"))
                && owner["MainPID"] == "0"
                && owner["ControlGroup"] == "",
            "target has active, queued or draining owner {name}"
        );
        target.insert(name.clone(), owner.clone());
    }
    let mut exact = vec![(profile.unit, profile.invocation)];
    if profile.epoch == 292 {
        exact.push((REPAIR_292_UNIT, REPAIR_292_INVOCATION));
    }
    for (name, invocation) in exact {
        let owner = fleet::unit(name)?;
        let cleared_228 = loaded_cleared_228(&owner, profile);
        ensure!(
            drained(&owner)
                && (owner["InvocationID"] == invocation
                    || (owner["LoadState"] == "not-found" && owner["InvocationID"] == "")
                    || cleared_228)
                && !Path::new("/sys/fs/cgroup/system.slice")
                    .join(name)
                    .try_exists()?,
            "original target owner is live, replaced or undrained: {name}"
        );
        if cleared_228 {
            verify_loaded_cleared_228(&owner, profile)?;
        }
        inactive_status::no_pending_owner_trigger(name, owner["LoadState"] == "not-found")?;
        target.insert(name.into(), owner);
    }
    let listing = ProcessCommand::new("systemctl")
        .args([
            "list-units",
            "--type=service,timer,path",
            "--state=activating,active,deactivating",
            "--output=json",
            "--no-pager",
        ])
        .output()?;
    ensure!(
        listing.status.success(),
        "target trigger/service discovery failed"
    );
    for row in serde_json::from_slice::<Vec<Value>>(&listing.stdout)? {
        let name = row["unit"].as_str().context("manager row omits unit")?;
        ensure!(
            row["sub"] == "exited" || !target_unit(name, profile.epoch),
            "target has live or queued unit or trigger: {name}"
        );
    }
    let jobs = ProcessCommand::new("systemctl")
        .args([
            "list-jobs",
            "--no-legend",
            "--no-pager",
            "--plain",
            "--full",
        ])
        .output()?;
    ensure!(
        jobs.status.success(),
        "target pending jobs discovery failed"
    );
    for name in inactive_status::queued_job_units(&jobs.stdout)? {
        ensure!(
            !target_unit(name, profile.epoch),
            "target has pending manager job: {name}"
        );
    }
    Ok(Value::Object(target))
}

async fn no_delivery(s3: &Client, r2: &R2Config, epoch: u64) -> Result<()> {
    let local = Path::new(LOCAL_ARCHIVES);
    ensure!(
        local.canonicalize()? == local && local.is_dir(),
        "Foundation archive directory changed"
    );
    for leaf in [
        format!("epoch-{epoch}.jet"),
        format!("epoch-{epoch}.jet.sha256"),
    ] {
        match fs::symlink_metadata(local.join(leaf)) {
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => (),
            Ok(_) => bail!("target has a staged local delivery"),
            Err(error) => return Err(error.into()),
        }
    }
    status_inactive::no_remote_delivery(s3, r2, epoch).await?;
    let transfers = s3
        .list_multipart_uploads()
        .bucket(&r2.bucket)
        .prefix(format!("epoch-{epoch}."))
        .max_uploads(1000)
        .send()
        .await?;
    ensure!(
        transfers.is_truncated() != Some(true) && transfers.uploads().is_empty(),
        "target has a staged or ambiguous multipart upload"
    );
    Ok(())
}

fn private_directory(path: &Path) -> Result<&Path> {
    let parent = path.parent().context("cleanup plan has no directory")?;
    let metadata = fs::symlink_metadata(parent)?;
    ensure!(
        parent.starts_with(PLANS)
            && parent.canonicalize()? == parent
            && metadata.is_dir()
            && metadata.uid() == 0
            && metadata.mode() & 0o077 == 0,
        "Foundation cleanup plan requires root-private receipt directory"
    );
    Ok(parent)
}

pub(super) fn lock_cadence() -> Result<File> {
    let path = Path::new(LOCK);
    let metadata = fs::symlink_metadata(path)?;
    ensure!(
        metadata.is_file()
            && metadata.uid() == 0
            && metadata.nlink() == 1
            && metadata.mode() & 0o022 == 0
            && path.canonicalize()? == path,
        "Foundation cadence lock changed"
    );
    let lock = File::open(path)?;
    ensure!(
        unsafe { libc::flock(lock.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) } == 0,
        "Foundation cadence lock is busy"
    );
    Ok(lock)
}

fn save(path: &Path, value: &Value) -> Result<()> {
    let parent = private_directory(path)?;
    let mut file = tempfile::Builder::new()
        .prefix(".expired-status-")
        .tempfile_in(parent)?;
    file.as_file()
        .set_permissions(fs::Permissions::from_mode(0o600))?;
    serde_json::to_writer_pretty(file.as_file_mut(), value)?;
    file.as_file_mut().write_all(b"\n")?;
    file.as_file().sync_all()?;
    file.persist_noclobber(path).map_err(|error| error.error)?;
    File::open(parent)?.sync_all()?;
    Ok(())
}

fn validate_recovery(
    identity: &Value,
    intent: Option<&Value>,
    completion: Option<&Value>,
    present: bool,
) -> Result<()> {
    recovery_state(present, intent.is_some(), completion.is_some())?;
    if let Some(intent) = intent {
        ensure!(
            intent["schema"] == INTENT
                && intent["identity"] == *identity
                && intent["archive_completion_claimed"] == false,
            "existing Foundation cleanup intent differs"
        );
    }
    if let Some(completion) = completion {
        ensure!(
            completion["schema"] == DONE
                && completion["intent"] == *intent.context("missing intent")?
                && completion["authenticated_status_absent_after"] == true
                && completion["archive_completion_claimed"] == false,
            "existing Foundation cleanup completion differs"
        );
    }
    Ok(())
}

pub(super) async fn run() -> Result<()> {
    let args: Vec<_> = env::args().collect();
    ensure!(
        (args.len() == 7 || (args.len() == 8 && args[7] == "--check-only"))
            && args[3] == "--plan-sha256"
            && args[5] == "--self-sha256",
        "usage: jetstreamer-r2 status-retire-foundation-expired PLAN --plan-sha256 HEX --self-sha256 HEX [--check-only]"
    );
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "Foundation status cleanup requires root"
    );
    let mut hasher = Sha256::new();
    let mut executable = File::open("/proc/self/exe")?;
    let mut buffer = [0u8; 64 << 10];
    loop {
        let count = executable.read(&mut buffer)?;
        if count == 0 {
            break;
        }
        hasher.update(&buffer[..count]);
    }
    ensure!(
        hex_lower(&hasher.finalize()) == args[6],
        "Foundation status cleanup executable digest mismatch"
    );
    let plan_ref = Bound {
        path: args[2].clone().into(),
        sha256: args[4].clone(),
    };
    let directory = private_directory(&plan_ref.path)?;
    let plan: Cleanup = serde_json::from_slice(&bound_bytes(
        &plan_ref,
        MAX_STATUS_BYTES,
        "Foundation cleanup plan",
    )?)?;
    let profile = profile(&plan)?;
    let key = format!("epoch-{}.epoch-status.json", profile.epoch);
    let intent_path = directory.join(format!(
        "epoch-{}.foundation-expired-intent.json",
        profile.epoch
    ));
    let done_path = directory.join(format!(
        "epoch-{}.foundation-expired-completion.json",
        profile.epoch
    ));
    let _lock = lock_cadence()?;
    let (status, raw) = published_status(&plan, profile, &key)?;
    exact_terminal(&plan, profile)?;
    let repair = read_json(&plan.repair_backlog, "open repair backlog")?;
    let next_action = repair["next_action"]
        .as_str()
        .context("repair action missing")?;
    ensure!(
        repair["schema"] == "jetstreamer-horizon-open-epoch-repair-v1"
            && repair["epoch"] == profile.epoch
            && repair["open"] == true
            && repair["historical_terminal"] == json!(plan.terminal)
            && repair["close_only_after_verified_r2_ready_pair"] == true
            && !next_action.trim().is_empty(),
        "Foundation status cleanup requires preserved open repair evidence"
    );
    let fleet = fresh_fleet(&plan.fleet)?;
    let r2 = r2_config_from_env()?;
    ensure!(r2.bucket == BUCKET, "wrong Foundation status bucket");
    let s3 = s3_client(&r2);
    let current = get_mutable_object(&s3, BUCKET, &key).await?;
    if let Some(current) = &current {
        same_status(current, &raw, profile.etag)?;
    }
    fleet_clear(
        &fleet,
        profile,
        &key,
        &status,
        next_action,
        current.is_none(),
    )?;
    let before = unit_census(&fleet, profile)?;
    no_delivery(&s3, &r2, profile.epoch).await?;
    // The immutable object identity survives fresh fleet plans and interrupted calls.
    let identity = json!({"bucket":BUCKET,"epoch":profile.epoch,"key":key,"etag":profile.etag,
        "status":status,"publication":plan.publication,"publication_intent":plan.publication_intent,
        "original_readback":plan.raw_status,"terminal":plan.terminal,"owner_pid1_exit":plan.owner_pid1_exit});
    let prior = existing(&intent_path)?;
    let completion = existing(&done_path)?;
    validate_recovery(
        &identity,
        prior.as_ref(),
        completion.as_ref(),
        current.is_some(),
    )?;
    if completion.is_some() || args.len() == 8 {
        ensure!(
            unit_census(&fleet, profile)? == before,
            "target claim census changed during Foundation preflight"
        );
        println!(
            "epoch {}: Foundation expired status preflight passed",
            profile.epoch
        );
        return Ok(());
    }
    let intent = if let Some(prior) = prior {
        prior
    } else {
        let intent = json!({"schema":INTENT,"identity":identity,"initial_plan":plan_ref,
            "initial_fleet":plan.fleet,"initial_claim_census":before,"archive_completion_claimed":false});
        save(&intent_path, &intent)?;
        intent
    };
    ensure!(
        existing(&intent_path)? == Some(intent.clone()),
        "durable Foundation cleanup intent changed"
    );
    no_delivery(&s3, &r2, profile.epoch).await?;
    if current.is_some() {
        let recheck = get_mutable_object(&s3, BUCKET, &key)
            .await?
            .context("exact status disappeared before conditional deletion")?;
        same_status(&recheck, &raw, profile.etag)?;
        ensure!(
            unit_census(&fleet, profile)? == before,
            "target claim census changed before Foundation deletion"
        );
        conditional_delete_epoch_status(&s3, BUCKET, profile.epoch, profile.etag).await?;
    }
    ensure!(
        get_mutable_object(&s3, BUCKET, &key).await?.is_none(),
        "status remains after Foundation cleanup"
    );
    no_delivery(&s3, &r2, profile.epoch).await?;
    ensure!(
        unit_census(&fleet, profile)? == before,
        "target claim appeared after cleanup; refresh its active status"
    );
    save(
        &done_path,
        &json!({"schema":DONE,"intent":intent,"final_fleet":plan.fleet,
        "conditional_delete_request_sent_in_this_invocation":current.is_some(),
        "recovered_absence_from_matching_durable_intent":current.is_none(),
        "authenticated_status_absent_after":true,"unchanged_claim_census":true,
        "archive_completion_claimed":false,"verified_unix_seconds":SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs()}),
    )?;
    println!("{}", done_path.display());
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn status(epoch: u64) -> EpochStatus {
        EpochStatus {
            epoch,
            jet_size_bytes: 1,
            elapsed_execution_millis: 1,
            estimated_remaining_millis: 1000,
            sampled_at_utc: "2026-11-24T19:58:12Z".into(),
            phase: "replay".into(),
        }
    }

    fn bound(sha256: &str) -> Bound {
        Bound {
            path: PathBuf::from("/private/proof.json"),
            sha256: sha256.into(),
        }
    }

    fn plan(profile: Profile) -> Cleanup {
        Cleanup {
            schema: PLAN.into(),
            epoch: profile.epoch,
            fleet: bound(profile.raw),
            publication: bound(profile.publication),
            publication_intent: bound(profile.publication_intent),
            raw_status: bound(profile.raw),
            terminal: bound(profile.terminal),
            owner_pid1_exit: None,
            repair_backlog: bound(profile.terminal),
            exclusive_foundation_ownership: true,
            no_active_operator_or_subagent_repair: true,
            authenticated_other_host_handoffs: vec![],
        }
    }

    #[test]
    fn exact_foundation_scope_rejects_foreign_object_owner_or_receipt() {
        for expected in PROFILES {
            let mut p = plan(expected);
            assert_eq!(profile(&p).unwrap().epoch, expected.epoch);
            p.raw_status.sha256 = "0".repeat(64);
            assert!(profile(&p).is_err());
            p.raw_status.sha256 = expected.raw.into();
            p.no_active_operator_or_subagent_repair = false;
            assert!(profile(&p).is_err());
            p.no_active_operator_or_subagent_repair = true;
            p.authenticated_other_host_handoffs
                .push(json!({"owner":"other"}));
            assert!(profile(&p).is_err());
        }
        let mut p = plan(PROFILES[0]);
        p.epoch = 226;
        assert!(profile(&p).is_err());
    }

    #[test]
    fn foundation_fleet_rejects_live_and_replaced_status() {
        let profile = PROFILES[0];
        let status = status(profile.epoch);
        let key = "epoch-228.epoch-status.json";
        let mut fleet = json!({"epochs":[{"epoch":228,"state":"failed-needs-repair","next_action":"repair",
            "status":{"key":key,"etag":profile.etag,"sha256":profile.raw,"payload":status,
                "classification":"stale-or-orphaned","current_eta_valid":false}}],
            "active":[],"pipelines":[{"epoch":228,"live":false,"unit":{
                 "ActiveState":"inactive","MainPID":"0","ControlGroup":""}}],"diagnostics":[]});
        assert!(fleet_clear(&fleet, profile, key, &status, "repair", false).is_ok());
        fleet["pipelines"][0]["live"] = json!(true);
        assert!(fleet_clear(&fleet, profile, key, &status, "repair", false).is_err());
        fleet["pipelines"][0]["live"] = json!(false);
        fleet["diagnostics"] =
            json!([{"scope_first_epoch":227,"scope_last_epoch":229,"live":true}]);
        assert!(fleet_clear(&fleet, profile, key, &status, "repair", false).is_err());
        fleet["diagnostics"] = json!([]);
        fleet["epochs"][0]["status"]["etag"] = json!("changed");
        assert!(fleet_clear(&fleet, profile, key, &status, "repair", true).is_err());
        fleet["epochs"][0]["status"] = Value::Null;
        assert!(fleet_clear(&fleet, profile, key, &status, "repair", false).is_err());
        assert!(fleet_clear(&fleet, profile, key, &status, "repair", true).is_ok());
    }

    #[test]
    fn foundation_manager_rejects_foreign_exit_and_finds_queued_scope() {
        let p = PROFILES[1];
        let mut event = json!({"UNIT":p.unit,"INVOCATION_ID":p.invocation,
                               "MESSAGE_ID":CLEAN_EXIT,"_UID":"0","_PID":"1"});
        assert!(exit_event(&event, p.unit, p.invocation));
        event["_PID"] = json!("42");
        assert!(!exit_event(&event, p.unit, p.invocation));
        event["_PID"] = json!("1");
        event["INVOCATION_ID"] = json!("other");
        assert!(!exit_event(&event, p.unit, p.invocation));
        assert!(target_unit("horizon-perf-epoch275-q@v1.service", 275));
        assert!(target_unit(
            "jetstreamer-root-sweep-e273-277-lane-b.service",
            275
        ));
        assert!(target_unit("foundation-275-next.path", 275));
        assert!(!target_unit("foundation-296-counter-2750.service", 275));
        assert!(!target_unit("foundation-274-next.service", 275));
    }

    #[test]
    fn loaded_cleared_228_requires_exact_stop_and_no_newer_invocation() {
        let profile = PROFILES[0];
        let owner = json!({"Id":profile.unit,"LoadState":"loaded","ActiveState":"inactive",
            "SubState":"dead","MainPID":"0","ControlGroup":"","Job":"","InvocationID":"",
            "NRestarts":"0","Result":"success"});
        assert!(loaded_cleared_228(&owner, profile));
        assert!(!loaded_cleared_228(&owner, PROFILES[1]));
        for (field, changed) in [
            ("Job", "42"),
            ("ControlGroup", "/system.slice/old"),
            ("InvocationID", "replacement"),
            ("ActiveState", "activating"),
            ("SubState", "running"),
            ("MainPID", "294"),
            ("NRestarts", "1"),
        ] {
            let mut changed_owner = owner.clone();
            changed_owner[field] = json!(changed);
            assert!(!loaded_cleared_228(&changed_owner, profile), "{field}");
        }
        let event = |message, invocation, boot| {
            json!({"UNIT":profile.unit,"INVOCATION_ID":invocation,
            "MESSAGE_ID":message,"_PID":"1","_UID":"0","_BOOT_ID":boot})
        };
        let clean = event(CLEAN_EXIT, profile.invocation, "boot-original");
        let stop = event(STOPPED, profile.invocation, "boot-original");
        let started = "39f53479d3a045ac8e11786248231fbf";
        let mut records = vec![
            event(started, "earlier", "earlier-boot"),
            clean.clone(),
            stop.clone(),
        ];
        records.push(event(
            "ae8f7b866b0347b9af31fe1c80b127c0",
            profile.invocation,
            "boot-original",
        ));
        assert!(exact_cleared_228_lifecycle(&records, profile));
        records.push(event(started, "replacement", "later-boot"));
        assert!(!exact_cleared_228_lifecycle(&records, profile));
        assert!(!exact_cleared_228_lifecycle(
            &[stop.clone(), clean.clone()],
            profile
        ));
        assert!(!exact_cleared_228_lifecycle(
            &[
                clean.clone(),
                event(STOPPED, profile.invocation, "other-boot")
            ],
            profile
        ));
        assert!(!exact_cleared_228_lifecycle(&[clean], profile));
    }

    #[test]
    fn foundation_restart_and_compare_require_the_exact_durable_identity() {
        let p = PROFILES[0];
        let identity = json!({"epoch":p.epoch,"etag":p.etag});
        let intent =
            json!({"schema":INTENT,"identity":identity,"archive_completion_claimed":false});
        let completion = json!({"schema":DONE,"intent":intent,"authenticated_status_absent_after":true,
                                "archive_completion_claimed":false});
        assert!(validate_recovery(&identity, None, None, true).is_ok());
        assert!(validate_recovery(&identity, None, None, false).is_err());
        assert!(validate_recovery(&identity, Some(&intent), None, false).is_ok());
        assert!(validate_recovery(&identity, Some(&intent), Some(&completion), true).is_err());
        assert!(validate_recovery(&identity, Some(&intent), Some(&completion), false).is_ok());
        assert!(validate_recovery(&json!({"epoch":275}), Some(&intent), None, false).is_err());
        let mut object = MutableRemoteObject {
            bytes: b"body".to_vec(),
            etag: p.etag.into(),
        };
        assert!(same_status(&object, b"body", p.etag).is_ok());
        assert!(same_status(&object, b"changed", p.etag).is_err());
        object.etag = "newer-etag".into();
        assert!(same_status(&object, b"body", p.etag).is_err());
    }
}
