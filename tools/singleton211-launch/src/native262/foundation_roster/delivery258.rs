//! Book the current-reader delivery of the committed epoch 258 archive.
use super::*;

pub(super) const UNIT: &str = "horizon-upload-258-current-reader-v1.service";
pub(super) const RETRY_UNIT: &str = "horizon-upload-258-current-reader-v2.service";
pub(super) const CPUS: &str = replay258::CPUS;
pub(super) const EXCLUSIVE: &str = "48-55,112-119";
pub(super) const MEMORY: u64 = 64 << 30;
pub(super) const RECEIPTS: u64 = 1 << 30;
pub(super) const SCHEMA: &str = "foundation-epoch258-delivery-roster-binding-v1";
const STATE: &str = "/var/lib/jetstreamer/horizon258-current-reader-delivery-v1";
const RETRY_STATE: &str = "/var/lib/jetstreamer/horizon258-current-reader-delivery-v2";
const RETRY_PLAN: (&str, &str) = (
    "/var/lib/jetstreamer/horizon258-reader-manifest-equivalence-30748f809-v1/reader-plan.json",
    "22dd69e9c136e95ef76ac45b2a2806c33adad4e1238b7e4eb6895a2d31e1cbdd",
);
const RETRY_PREDECESSOR: (&str, &str) = (
    "/var/lib/jetstreamer/horizon258-reader-manifest-equivalence-30748f809-v1/prior-publisher-closure.json",
    "99b57b892c5f4453ed5d899fa148b7f75a9af97147124703e25054891173db65",
);
const OUTPUT: &str = "/home/ubuntu/.jetstreamer-private/qualification-258-singleton-v1/output";
const UPLOADER: (&str, &str) = (
    "/home/sol/.jetstreamer-private/horizon-r2-reader-example-equivalence-v1/jetstreamer-r2",
    "0e707d8da4d33f006d6be030eb4733331b10b631b217e68473700ec8d7ae732b",
);
const PREPARATION: (&str, &str) = (
    "/var/lib/jetstreamer/horizon258-263-cohort-terminal-v1/epoch-258/preparation.json",
    "177e1468d5508e37c0b529b304ee50b60d7c1b486e683c7ceba0ae67d262d205",
);

pub(super) const RECOVERY_UNIT: &str = "horizon-upload-258-current-reader-v3.service";
const RECOVERY_STATE: &str = "/var/lib/jetstreamer/horizon258-current-reader-delivery-v3";
const RETRY_INVOCATION: &str = "5a7becee5ffb4d36a65e5c5cd2ca66cd";
const RECOVERY_INVOCATION: &str = "fa32f1e3831b4877b2d92e8f0da77d9f";
const CURRENT_UNIT: &str = "horizon-upload-258-current-reader-v4.service";
const CURRENT_STATE: &str = "/var/lib/jetstreamer/horizon258-current-reader-delivery-v4";
const CURRENT_PLAN: (&str, &str) = (
    "/var/lib/jetstreamer/horizon258-current-reader-35844779b-qualification-v1/reader-plan.json",
    "cc205c41f9a8243473a51d3f551828b4fa4b916b12d6d20a3a2652bf7a0500b6",
);
const RETAINED_UNIT: &str = "horizon-upload-258-current-reader-v5.service";
const RETAINED_STATE: &str = "/var/lib/jetstreamer/horizon258-current-reader-delivery-v5";
const CURRENT_INVOCATION: &str = "8fb8d9af21904420b5c4ef3aa1bec950";
const RETAINED_PLAN: (&str, &str) = (
    "/var/lib/jetstreamer/horizon258-retained-reader-v5-assets/reader-plan.json",
    "480ee5c3902be65457ab79fefbddca8cab5a0a44995dbb2e2ad729745fb274c2",
);
const RETAINED_UPLOADER: (&str, &str) = (
    "/var/lib/jetstreamer/horizon258-retained-reader-v5-assets/jetstreamer-r2",
    "15bfaf57370eadd367cf732009f107529a0daca741241cf06a65055e8d9e4a25",
);
const RETAINED_PLAYBACK: (&str, &str) = (
    "/var/lib/jetstreamer/horizon258-retained-public-playback-8fb8d9af-v1/retained-playback.json",
    "d208b11b32af4ccbdd71a274861d63848d9b661c9c6b6542145bb4b14cfa844d",
);
const PID1_FAILURE: &str = "d9b373ed55a64feb8242e02dbe79a49c";

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) enum Route {
    Initial,
    Retry,
    Recovery,
    CurrentRecovery,
    RetainedRecovery,
}

impl Route {
    pub(super) fn from_unit(unit: &str) -> Option<Self> {
        match unit {
            UNIT => Some(Self::Initial),
            RETRY_UNIT => Some(Self::Retry),
            RECOVERY_UNIT => Some(Self::Recovery),
            CURRENT_UNIT => Some(Self::CurrentRecovery),
            RETAINED_UNIT => Some(Self::RetainedRecovery),
            _ => None,
        }
    }

    pub(super) fn unit(self) -> &'static str {
        match self {
            Self::Initial => UNIT,
            Self::Retry => RETRY_UNIT,
            Self::Recovery => RECOVERY_UNIT,
            Self::CurrentRecovery => CURRENT_UNIT,
            Self::RetainedRecovery => RETAINED_UNIT,
        }
    }

    fn state(self) -> &'static str {
        match self {
            Self::Initial => STATE,
            Self::Retry => RETRY_STATE,
            Self::Recovery => RECOVERY_STATE,
            Self::CurrentRecovery => CURRENT_STATE,
            Self::RetainedRecovery => RETAINED_STATE,
        }
    }

    pub(super) fn is_staged(self) -> bool {
        matches!(self, Self::Recovery | Self::CurrentRecovery | Self::RetainedRecovery)
    }

    fn predecessor(self) -> Result<(Self, &'static str, &'static str)> {
        match self {
            Self::Recovery => Ok((Self::Retry, RETRY_INVOCATION,
                "foundation-epoch258-current-reader-recovery-handoff-v1")),
            Self::CurrentRecovery => Ok((Self::Recovery, RECOVERY_INVOCATION,
                "foundation-epoch258-current-reader-recovery-handoff-v2")),
            Self::RetainedRecovery => Ok((Self::CurrentRecovery, CURRENT_INVOCATION,
                "foundation-epoch258-current-reader-recovery-handoff-v3")),
            _ => bail!("epoch 258 route has no staged predecessor"),
        }
    }

    pub(super) fn claim(self) -> Result<Bound> {
        sealed_member(self, "pipeline-claim.json")
    }
}

fn sealed_member(route: Route, name: &str) -> Result<Bound> {
    let path = Path::new(route.state()).join(name);
    trusted_parents(&path)?;
    Ok(Bound::new(&path, hash(&path)?))
}

fn staged_args(row: &Value, archive: &Value) -> Result<Vec<String>> {
    ensure!(
        row["epoch"] == 258 && row["sidecar_sha256"].is_null(),
        "epoch 258 recovery target or sidecar changed"
    );
    if row["state"] == "missing" {
        ensure!(
            row["archive_etag"].is_null()
                && row["archive_length"].is_null()
                && row["archive_metadata_sha256"].is_null(),
            "missing epoch 258 target reported an archive"
        );
        return Ok(Vec::new());
    }
    let etag = text(row, "archive_etag")?;
    let (digest, count) = etag
        .split_once('-')
        .map_or((etag, None), |(a, b)| (a, Some(b)));
    let strong = hex(digest, 32)
        && count.is_none_or(|parts| {
            parts
                .parse::<u64>()
                .is_ok_and(|number| number > 0 && number.to_string() == parts)
        });
    let bytes = num(row, "archive_length")?;
    ensure!(
        row["state"] == "archive-only"
            && strong
            && bytes > 0
            && archive["identity"]["length"] == bytes
            && row["archive_metadata_sha256"] == archive["sha256"],
        "epoch 258 staged archive identity differs from the committed local archive"
    );
    Ok(vec![
        "--staged-archive-etag".into(),
        etag.into(),
        "--staged-archive-bytes".into(),
        bytes.to_string(),
    ])
}

fn recovery_quote(input: &Bound, route: Route) -> Result<Value> {
    let (prior, invocation, schema) = route.predecessor()?;
    let recovery_ref = sealed_member(route, "handoff.json")?;
    let handoff = recovery_ref.sealed()?;
    let reader = binding(&handoff["reader_plan"])?;
    let plan = reader.sealed()?;
    let launch_ref = sealed_member(prior, "launch.json")?;
    let launch = launch_ref.sealed()?;
    let preparation = Bound::new(PREPARATION.0, PREPARATION.1).sealed()?;
    let original_plan = match prior {
        Route::Retry => Bound::new(RETRY_PLAN.0, RETRY_PLAN.1).sealed()?,
        Route::CurrentRecovery => Bound::new(CURRENT_PLAN.0, CURRENT_PLAN.1).sealed()?,
        _ => sealed_member(prior, "reader-plan.json")?.sealed()?,
    };
    let terminal = &handoff["prior_terminal"];
    let pid1 = &handoff["prior_pid1"];
    let inventory = binding(&handoff["authenticated_inventory"])?.sealed()?;
    let row = inventory["entries"]
        .as_array()
        .filter(|rows| rows.len() == 1)
        .context("epoch 258 recovery inventory count")?;
    ensure!(
        handoff["schema"] == schema
            && handoff["epoch"] == 258
            && handoff["publication_authorized"] == false
            && binding(&handoff["closed_replay"])? == *input
            && binding(&handoff["prior_claim"])? == prior.claim()?
            && binding(&handoff["prior_launch"])? == launch_ref
            && launch["owner"]["InvocationID"] == invocation
            && terminal["InvocationID"] == invocation
            && terminal["ActiveState"] == "failed"
            && terminal["Result"] == "exit-code"
            && terminal["ExecMainStatus"]
                .as_str()
                .is_some_and(|status| status != "0" && !status.is_empty())
            && terminal["MainPID"] == "0"
            && terminal["NRestarts"] == "0"
            && terminal["Job"] == ""
            && terminal["ControlGroup"] == ""
            && pid1["UNIT"] == prior.unit()
            && pid1["INVOCATION_ID"] == invocation
            && pid1["_PID"] == "1"
            && pid1["_UID"] == "0"
            && pid1["MESSAGE_ID"] == PID1_FAILURE
            && pid1["UNIT_RESULT"] == "exit-code"
            && plan["schema"] == "horizon-current-reader-plan-v1"
            && plan["threads"] == original_plan["threads"]
            && plan["pipeline"] == original_plan["pipeline"]
            && (match route {
                Route::CurrentRecovery => reader == Bound::new(CURRENT_PLAN.0, CURRENT_PLAN.1)
                    && row[0]["state"] == "archive-only",
                Route::RetainedRecovery => reader == Bound::new(RETAINED_PLAN.0, RETAINED_PLAN.1)
                    && row[0]["state"] == "archive-only"
                    && plan["full_verifier"] == original_plan["full_verifier"],
                _ => plan["full_verifier"] == original_plan["full_verifier"],
            })
            && plan["epoch_expectations"] == original_plan["epoch_expectations"]
            && plan["epoch_expectations"]["258"] == preparation["independent_boundary"]
            && inventory["schema"] == "jetstreamer-horizon-r2-inventory-v1"
            && inventory["first_epoch"] == 258
            && inventory["last_epoch"] == 258,
        "epoch 258 recovery handoff differs from its closed publisher, reader or inventory"
    );
    let committed = input.sealed()?;
    let args = staged_args(&row[0], &committed["terminal"]["archive"])?;
    let mut quote = json!({
        "handoff": input, "recovery_handoff": recovery_ref,
        "producer_unit": route.unit(), "reader_plan": reader,
        "archive_copy_bytes": 0, "delivery_memory_max_bytes": MEMORY,
        "receipt_scratch_maximum_bytes": RECEIPTS,
        "authenticated_inventory": handoff["authenticated_inventory"], "staged_args": args,
    });
    if route == Route::RetainedRecovery {
        let proof = Bound::new(RETAINED_PLAYBACK.0, RETAINED_PLAYBACK.1);
        let retained = proof.sealed()?;
        ensure!(
            retained["schema"] == "foundation-epoch258-retained-public-playback-v1"
                && retained["epoch"] == 258
                && retained["uploader_unit"] == prior.unit()
                && retained["uploader_invocation"] == invocation
                && retained["launch"] == json!(launch_ref)
                && retained["booking"] == launch["booking"]
                && retained["original_plan"] == json!(Bound::new(CURRENT_PLAN.0, CURRENT_PLAN.1))
                && retained["pid1"] == *pid1
                && retained["archive"] == row[0]
                && retained["local_and_public_reports_equal"] == true
                && retained["sidecar_present"] == false
                && retained["publication_authorized"] == false,
            "epoch 258 retained playback no longer matches the staged recovery handoff"
        );
        quote["retained_playback"] = json!(proof);
    }
    Ok(quote)
}

pub(super) fn recovery_inventory_matches(input: &Bound, row: &Value, route: Route) -> Result<bool> {
    let recovery = recovery_quote(input, route)?;
    let committed = input.sealed()?;
    let observed = staged_args(row, &committed["terminal"]["archive"])?;
    Ok(json!(observed) == recovery["staged_args"])
}

pub(super) fn check_recovery_predecessor(n: &mut Native, route: Route) -> Result<()> {
    let (prior, invocation, _) = route.predecessor()?;
    let unit = prior.unit();
    let data = sealed_member(route, "handoff.json")?.sealed()?;
    let observed = n.show_fields(
        unit,
        "ActiveState,MainPID,ControlGroup,Job,InvocationID,NRestarts,Result,ExecMainStatus",
    )?;
    let journal = n.run(
        "/usr/bin/journalctl",
        &[
            "--boot",
            "--no-pager",
            "--output=json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={unit}"),
            &format!("INVOCATION_ID={invocation}"),
            &format!("MESSAGE_ID={PID1_FAILURE}"),
        ],
    )?;
    let events = std::str::from_utf8(&journal)?
        .lines()
        .map(serde_json::from_str::<Value>)
        .collect::<std::result::Result<Vec<_>, _>>()?;
    ensure!(
        observed == data["prior_terminal"]
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(unit)
                .exists()
            && events.as_slice() == [data["prior_pid1"].clone()],
        "epoch 258 recovery predecessor closure changed"
    );
    Ok(())
}

pub(super) fn input(n: &mut Native) -> Result<Bound> {
    let terminal = cohort_drain::EPOCH258.closed(n, None)?;
    let body = terminal.sealed()?;
    let preparation = Bound::new(PREPARATION.0, PREPARATION.1).sealed()?;
    let reader_plan = binding(&preparation["reader_plan"])?.sealed()?;
    let inv = &body["invocation_id"];
    let archive = &body["terminal"]["archive"];
    let sidecar = &body["terminal"]["sidecar"];
    ensure!(
        body["terminal"]["epoch"] == 258
            && body["terminal"]["invocation_id"] == *inv
            && archive["path"] == format!("{OUTPUT}/epoch-258.jet")
            && sidecar["path"] == format!("{OUTPUT}/epoch-258.jet.sha256")
            && preparation["epoch"] == 258
            && preparation["publication_authorized"] == false
            && reader_plan["schema"] == "horizon-current-reader-plan-v1"
            && reader_plan["epoch_expectations"]["258"] == preparation["independent_boundary"]
            && archive["identity"]["length"]
                .as_u64()
                .is_some_and(|length| length > 0
                    && length <= reader_plan["maximum_archive_bytes"].as_u64().unwrap_or(0)),
        "epoch 258 terminal archive differs from the current-reader preparation"
    );
    Ok(terminal)
}

pub(super) fn quote(input: &Bound, route: Route) -> Result<Value> {
    if route.is_staged() {
        return recovery_quote(input, route);
    }
    let retry = route == Route::Retry;
    let preparation = Bound::new(PREPARATION.0, PREPARATION.1).sealed()?;
    let reader = if retry {
        let reader = Bound::new(RETRY_PLAN.0, RETRY_PLAN.1);
        let plan = reader.sealed()?;
        ensure!(
            plan["schema"] == "horizon-current-reader-plan-v1"
                && plan["epoch_expectations"]["258"] == preparation["independent_boundary"],
            "epoch 258 retry changed the boundary evidence"
        );
        reader
    } else {
        binding(&preparation["reader_plan"])?
    };
    let mut quote = json!({
        "handoff": input, "producer_unit": route.unit(), "reader_plan": reader,
        "archive_copy_bytes": 0, "delivery_memory_max_bytes": MEMORY,
        "receipt_scratch_maximum_bytes": RECEIPTS,
    });
    if retry {
        let predecessor = Bound::new(RETRY_PREDECESSOR.0, RETRY_PREDECESSOR.1);
        let closed = predecessor.sealed()?;
        ensure!(
            closed["schema"] == "foundation-epoch258-reader-retry-prior-closure-v1"
                && closed["corrected_reader_plan"] == quote["reader_plan"]
                && binding(&closed["failed_claim"])? == Route::Initial.claim()?
                && closed["failed_terminal"]["ActiveState"] == "failed"
                && closed["failed_terminal"]["MainPID"] == "0"
                && closed["pid1"]["UNIT"] == UNIT
                && closed["pid1"]["INVOCATION_ID"] == closed["failed_terminal"]["InvocationID"],
            "epoch 258 retry predecessor closure changed"
        );
        quote["prior_publisher_closure"] = json!(predecessor);
    }
    Ok(quote)
}

pub(super) fn booked(booking: &Value, fit: &Value, launch: &Value, route: Route) -> Result<bool> {
    let handoff = binding(&booking["handoff"])?;
    let terminal = handoff.sealed()?;
    let prepared = quote(&handoff, route)?;
    let is_recovery = route.is_staged();
    let inventory_key = if is_recovery {
        "authenticated_inventory"
    } else {
        "authenticated_missing_pair"
    };
    let target = binding(&booking[inventory_key])?.sealed()?;
    let rows = target["entries"]
        .as_array()
        .context("epoch 258 authenticated inventory rows")?;
    let uploader = binding(&booking["uploader"])?;
    let (uploader_path, uploader_sha) = if route == Route::RetainedRecovery {
        RETAINED_UPLOADER
    } else {
        UPLOADER
    };
    ensure!(
        uploader == Bound::new(uploader_path, uploader_sha),
        "epoch 258 uploader differs"
    );
    uploader.artifact()?;
    let reader = binding(&prepared["reader_plan"])?;
    let range = "258-258";
    let mut argv = json!([
        uploader.path,
        "sync",
        OUTPUT,
        "--epochs",
        range,
        "--concurrency",
        "1",
        "--receipt-directory",
        format!("{}/receipts", route.state()),
        "--current-reader-plan",
        reader.path,
        "--current-reader-plan-sha256",
        reader.sha256,
    ]);
    if is_recovery {
        argv.as_array_mut().context("epoch 258 base argv")?.extend(
            prepared["staged_args"]
                .as_array()
                .context("epoch 258 staged argv")?
                .iter()
                .cloned(),
        );
    }
    if route == Route::RetainedRecovery {
        argv.as_array_mut()
            .context("epoch 258 retained recovery argv")?
            .push(json!("--recover-staged-258"));
    }
    Ok(terminal["epoch"] == 258
        && terminal["capacity_released"] == true
        && terminal["publication_authorized"] == false
        && target["schema"] == "jetstreamer-horizon-r2-inventory-v1"
        && target["first_epoch"] == 258
        && target["last_epoch"] == 258
        && rows.len() == 1
        && rows[0]["epoch"] == 258
        && (if is_recovery {
            booking["authenticated_inventory"] == prepared["authenticated_inventory"]
                && booking["recovery_handoff"] == prepared["recovery_handoff"]
        } else {
            rows[0]["state"] == "missing"
        })
        && booking["unit"] == route.unit()
        && booking["reader_plan"] == prepared["reader_plan"]
        && (route != Route::Retry
            || booking["prior_publisher_closure"] == prepared["prior_publisher_closure"])
        && booking["staging_copy_required"] == false
        && booking["argv"] == argv
        && launch["argv"] == argv
        && fit["schema"] == SCHEMA
        && fit["epoch"] == 258
        && fit["capacity"]["candidate_disk_bytes"] == RECEIPTS
        && fit["capacity"]["candidate_total_memory_bytes"] == MEMORY
        && fit["capacity"]["cpus"] == "48 49 50 51 52 53 54 55"
        && fit["delivery_quote"] == prepared)
}

pub(super) fn drained_sample(n: &mut Native, fleet: &Value) -> Result<Option<Value>> {
    let mut sampled = fleet["active"].as_array().context("Foundation active roster")?.iter()
        .filter(|row| row["epoch"] == 258 && row["phase"] == "upload-readback");
    let Some(row) = sampled.next() else { return Ok(None) };
    ensure!(sampled.next().is_none(), "duplicate sampled epoch 258 delivery");
    let unit = text(&row["unit"], "Id")?;
    let route = Route::from_unit(unit).context("unknown sampled epoch 258 delivery")?;
    let claim_ref = route.claim()?;
    let claim = claim_ref.sealed()?;
    let invocation = text(&claim, "invocation_id")?;
    let refs = claim["evidence"].as_array().context("epoch 258 delivery evidence")?;
    ensure!(refs.len() == 2 && hex(invocation, 32), "invalid epoch 258 delivery claim");
    let booking_ref = binding(&refs[0])?;
    let launch_ref = binding(&refs[1])?;
    let booking = booking_ref.sealed()?;
    let launch = launch_ref.sealed()?;
    let fit = binding(&booking["storage_quote"])?.sealed()?;
    ensure!(
        claim["epoch"] == 258 && claim["unit"] == unit && claim["phase"] == "upload-readback"
            && row["unit"]["InvocationID"] == invocation
            && row["expected_invocation_id"] == invocation && row["evidence"] == claim["evidence"]
            && booking_ref.path == claim_ref.path.with_file_name("booking.json")
            && launch_ref.path == claim_ref.path.with_file_name("launch.json")
            && binding(&launch["booking"])? == booking_ref
            && launch["owner"]["InvocationID"] == invocation
            && booked(&booking, &fit, &launch, route)?,
        "epoch 258 sampled delivery differs from its launch binding"
    );
    for field in ["Id", "InvocationID", "ActiveState", "SubState", "MainPID",
                  "ControlGroup", "NRestarts"] {
        ensure!(row["unit"][field] == launch["owner"][field],
            "epoch 258 sampled delivery changed {field}");
    }
    ensure!(
        live::command_identity(text(&row["unit"], "ExecStart")?)?
            == live::command_identity(text(&launch["owner"], "ExecStart")?)?,
        "epoch 258 sampled delivery changed ExecStart"
    );
    ensure!(
        row["unit"]["LoadState"] == "loaded" && row["unit"]["ActiveState"] == "active"
            && row["unit"]["SubState"] == "running",
        "epoch 258 sample did not observe an active publisher"
    );
    let terminal = n.show_fields(unit, "LoadState,ActiveState,MainPID,ControlGroup,Job,InvocationID,NRestarts,Result,ExecMainStatus")?;
    let success = route != Route::Initial && terminal["ActiveState"] == "inactive" && terminal["Result"] == "success"
        && terminal["ExecMainStatus"] == "0";
    let failed = terminal["ActiveState"] == "failed" && terminal["Result"] == "exit-code"
        && terminal["ExecMainStatus"] != "0";
    let collected_success = route == Route::RetainedRecovery && success
        && terminal["LoadState"] == "not-found" && terminal["InvocationID"] == "";
    ensure!(
        ((success || failed) && terminal["InvocationID"] == invocation || collected_success)
            && terminal["MainPID"] == "0" && terminal["ControlGroup"] == "" && terminal["Job"] == ""
            && terminal["NRestarts"] == "0"
            && !Path::new("/sys/fs/cgroup/system.slice").join(unit).exists(),
        "epoch 258 delivery did not drain with its sampled invocation"
    );
    let event_id = if success { "7ad2d189f7e94e70a38c781354912448" } else { "d9b373ed55a64feb8242e02dbe79a49c" };
    let journal = n.run("/usr/bin/journalctl", &[
        "--boot", "--no-pager", "--output=json", "_PID=1", "_UID=0",
        &format!("UNIT={unit}"), &format!("INVOCATION_ID={invocation}"),
        &format!("MESSAGE_ID={event_id}"),
    ])?;
    let events = std::str::from_utf8(&journal)?.lines().map(serde_json::from_str::<Value>)
        .collect::<std::result::Result<Vec<_>, _>>()?;
    ensure!(events.len() == 1 && events[0]["UNIT"] == unit
        && events[0]["INVOCATION_ID"] == invocation && (success || events[0]["UNIT_RESULT"] == "exit-code")
        && events[0]["_PID"] == "1" && events[0]["_UID"] == "0"
        && events[0]["MESSAGE_ID"] == event_id,
        "missing exact PID 1 closure for the sampled epoch 258 delivery"
    );
    let mut evidence = json!({"claim":claim_ref,"systemd":terminal,"pid1":events[0]});
    if collected_success {
        // PID 1 can unload the transient service before the next roster sample.
        // Keep the exact journal binding and require the retained route's durable receipt.
        const STARTED: &str = "39f53479d3a045ac8e11786248231fbf";
        let last_start = n.run("/usr/bin/journalctl", &[
            "--boot", "--no-pager", "--output=json", "--lines=1", "_PID=1", "_UID=0",
            &format!("UNIT={unit}"), &format!("MESSAGE_ID={STARTED}"),
        ])?;
        let last_start: Value = serde_json::from_slice(&last_start)?;
        ensure!(last_start["INVOCATION_ID"] == invocation && last_start["UNIT"] == unit
            && last_start["MESSAGE_ID"] == STARTED && last_start["_PID"] == "1"
            && last_start["_UID"] == "0" && last_start["_BOOT_ID"] == events[0]["_BOOT_ID"]
            && text(&last_start, "__MONOTONIC_TIMESTAMP")?.parse::<u64>()?
                < text(&events[0], "__MONOTONIC_TIMESTAMP")?.parse::<u64>()?,
            "epoch 258 retained delivery has a different last start");
        let receipt_ref = sealed_member(route, "receipts/epoch-258.r2.json")?;
        let receipt = receipt_ref.sealed()?;
        let target = &booking["fresh_authenticated_inventory"];
        let inventory = binding(target)?.sealed()?;
        let rows = inventory["entries"].as_array().context("retained epoch 258 inventory entries")?;
        ensure!(rows.len() == 1 && rows[0]["state"] == "archive-only" && rows[0]["epoch"] == 258,
            "retained epoch 258 inventory differs from the sampled booking");
        ensure!(receipt["schema"] == "jetstreamer-horizon-r2-receipt-v1"
            && receipt["epoch"] == 258 && receipt["archive_key"] == "epoch-258.jet"
            && receipt["checksum_key"] == "epoch-258.jet.sha256"
            && receipt["archive_etag"] == rows[0]["archive_etag"]
            && receipt["archive_length"] == rows[0]["archive_length"]
            && receipt["archive_sha256"] == rows[0]["archive_metadata_sha256"]
            && receipt["remote_sha256_readback"] == true,
            "epoch 258 retained delivery receipt differs from the sampled booking");
        let playback_ref = binding(&receipt["current_reader_playback"])?;
        let playback = playback_ref.sealed()?;
        ensure!(playback["epoch"] == 258 && playback["reader_plan"] == booking["reader_plan"]
            && playback["local_playback"].is_object() && playback["remote_playback"].is_object(),
            "epoch 258 retained delivery has no verified playback receipt");
        let ready_ref = sealed_member(route, "final-authenticated-inventory.json")?;
        let ready = ready_ref.sealed()?;
        let rows = ready["entries"].as_array().context("retained epoch 258 ready inventory")?;
        ensure!(ready["schema"] == "jetstreamer-horizon-r2-inventory-v1"
            && ready["anomalies"] == 0 && rows.len() == 1 && rows[0]["epoch"] == 258
            && rows[0]["state"] == "ready-pair" && rows[0]["archive_length"] == receipt["archive_length"]
            && rows[0]["archive_etag"] == receipt["archive_etag"]
            && rows[0]["archive_metadata_sha256"] == receipt["archive_sha256"]
            && rows[0]["sidecar_sha256"] == receipt["archive_sha256"],
            "epoch 258 retained delivery has no matching authenticated ready pair");
        evidence["pid1_last_start"] = last_start;
        evidence["ready_receipt"] = json!(receipt_ref);
        evidence["playback_receipt"] = json!(playback_ref);
        evidence["ready_inventory"] = json!(ready_ref);
    }
    Ok(Some(evidence))
}


#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn staged_recovery_arguments_require_the_local_archive_identity_and_no_sidecar() {
        let digest = "a".repeat(64);
        let etag = format!("{}-33", "b".repeat(32));
        let archive = json!({"sha256": digest, "identity": {"length": 123}});
        let row = json!({"epoch": 258, "state": "archive-only", "archive_etag": etag,
            "archive_length": 123, "archive_metadata_sha256": digest, "sidecar_sha256": null});
        assert_eq!(
            staged_args(&row, &archive).unwrap(),
            ["--staged-archive-etag", &etag, "--staged-archive-bytes", "123"]
        );

        for (field, value) in [
            ("epoch", json!(257)),
            ("state", json!("ready-pair")),
            ("archive_etag", json!(format!("W/\"{etag}\""))),
            ("archive_length", json!(124)),
            ("archive_metadata_sha256", json!("c".repeat(64))),
            ("sidecar_sha256", json!(digest)),
        ] {
            let mut changed = row.clone();
            changed[field] = value;
            assert!(staged_args(&changed, &archive).is_err(), "{field}");
        }
        let missing = json!({"epoch": 258, "state": "missing", "archive_etag": null,
            "archive_length": null, "archive_metadata_sha256": null, "sidecar_sha256": null});
        assert!(staged_args(&missing, &archive).unwrap().is_empty());
    }
}
