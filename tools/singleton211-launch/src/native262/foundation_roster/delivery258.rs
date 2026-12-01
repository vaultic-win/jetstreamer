//! Book the current-reader delivery of the committed epoch 258 archive.
use super::*;

pub(super) const UNIT: &str = "horizon-upload-258-current-reader-v1.service";
pub(super) const CPUS: &str = replay258::CPUS;
pub(super) const EXCLUSIVE: &str = "48-55,112-119";
pub(super) const MEMORY: u64 = 64 << 30;
pub(super) const RECEIPTS: u64 = 1 << 30;
pub(super) const SCHEMA: &str = "foundation-epoch258-delivery-roster-binding-v1";
const STATE: &str = "/var/lib/jetstreamer/horizon258-current-reader-delivery-v1";
const OUTPUT: &str = "/home/ubuntu/.jetstreamer-private/qualification-258-singleton-v1/output";
const UPLOADER: (&str, &str) = (
    "/home/sol/.jetstreamer-private/horizon-r2-reader-example-equivalence-v1/jetstreamer-r2",
    "0e707d8da4d33f006d6be030eb4733331b10b631b217e68473700ec8d7ae732b",
);
const PREPARATION: (&str, &str) = (
    "/var/lib/jetstreamer/horizon258-263-cohort-terminal-v1/epoch-258/preparation.json",
    "177e1468d5508e37c0b529b304ee50b60d7c1b486e683c7ceba0ae67d262d205",
);

pub(super) fn claim() -> Result<Bound> {
    let path = Path::new(STATE).join("pipeline-claim.json");
    trusted_parents(&path)?;
    Ok(Bound::new(&path, hash(&path)?))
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

pub(super) fn quote(input: &Bound) -> Result<Value> {
    let plan = Bound::new(PREPARATION.0, PREPARATION.1).sealed()?;
    Ok(json!({
        "handoff": input, "producer_unit": UNIT, "reader_plan": plan["reader_plan"],
        "archive_copy_bytes": 0, "delivery_memory_max_bytes": MEMORY,
        "receipt_scratch_maximum_bytes": RECEIPTS,
    }))
}

pub(super) fn booked(booking: &Value, fit: &Value, launch: &Value) -> Result<bool> {
    let handoff = binding(&booking["handoff"])?;
    let terminal = handoff.sealed()?;
    let prepared = quote(&handoff)?;
    let target = binding(&booking["authenticated_missing_pair"])?.sealed()?;
    let rows = target["entries"]
        .as_array()
        .context("epoch 258 authenticated inventory rows")?;
    let uploader = binding(&booking["uploader"])?;
    ensure!(
        uploader == Bound::new(UPLOADER.0, UPLOADER.1),
        "epoch 258 uploader differs"
    );
    uploader.artifact()?;
    let reader = binding(&prepared["reader_plan"])?;
    let range = "258-258";
    let argv = json!([
        uploader.path,
        "sync",
        OUTPUT,
        "--epochs",
        range,
        "--concurrency",
        "1",
        "--receipt-directory",
        format!("{STATE}/receipts"),
        "--current-reader-plan",
        reader.path,
        "--current-reader-plan-sha256",
        reader.sha256,
    ]);
    Ok(terminal["epoch"] == 258
        && terminal["capacity_released"] == true
        && terminal["publication_authorized"] == false
        && target["schema"] == "jetstreamer-horizon-r2-inventory-v1"
        && target["first_epoch"] == 258
        && target["last_epoch"] == 258
        && rows.len() == 1
        && rows[0]["epoch"] == 258
        && rows[0]["state"] == "missing"
        && booking["reader_plan"] == prepared["reader_plan"]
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
    let claim_ref = claim()?;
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
        claim["epoch"] == 258 && claim["unit"] == UNIT && claim["phase"] == "upload-readback"
            && row["unit"]["Id"] == UNIT && row["unit"]["InvocationID"] == invocation
            && row["expected_invocation_id"] == invocation && row["evidence"] == claim["evidence"]
            && booking_ref.path == claim_ref.path.with_file_name("booking.json")
            && launch_ref.path == claim_ref.path.with_file_name("launch.json")
            && binding(&launch["booking"])? == booking_ref
            && launch["owner"]["InvocationID"] == invocation
            && booked(&booking, &fit, &launch)?,
        "epoch 258 sampled delivery differs from its launch binding"
    );
    for field in ["Id", "InvocationID", "ActiveState", "SubState", "MainPID",
                  "ControlGroup", "NRestarts", "ExecStart"] {
        ensure!(row["unit"][field] == launch["owner"][field],
            "epoch 258 sampled delivery changed {field}");
    }
    ensure!(
        row["unit"]["LoadState"] == "loaded" && row["unit"]["ActiveState"] == "active"
            && row["unit"]["SubState"] == "running",
        "epoch 258 sample did not observe an active publisher"
    );
    let terminal = n.show_fields(UNIT, "ActiveState,MainPID,ControlGroup,Job,InvocationID,NRestarts,Result,ExecMainStatus")?;
    ensure!(
        terminal["ActiveState"] == "failed" && terminal["InvocationID"] == invocation
            && terminal["MainPID"] == "0" && terminal["ControlGroup"] == "" && terminal["Job"] == ""
            && terminal["NRestarts"] == "0" && terminal["Result"] == "exit-code"
            && terminal["ExecMainStatus"] != "0"
            && !Path::new("/sys/fs/cgroup/system.slice").join(UNIT).exists(),
        "epoch 258 delivery did not drain with its sampled failed invocation"
    );
    let journal = n.run("/usr/bin/journalctl", &[
        "--boot", "--no-pager", "--output=json", "_PID=1", "_UID=0",
        &format!("UNIT={UNIT}"), &format!("INVOCATION_ID={invocation}"),
        "MESSAGE_ID=d9b373ed55a64feb8242e02dbe79a49c",
    ])?;
    let events = std::str::from_utf8(&journal)?.lines().map(serde_json::from_str::<Value>)
        .collect::<std::result::Result<Vec<_>, _>>()?;
    ensure!(events.len() == 1 && events[0]["UNIT"] == UNIT
        && events[0]["INVOCATION_ID"] == invocation && events[0]["UNIT_RESULT"] == "exit-code"
        && events[0]["_PID"] == "1" && events[0]["_UID"] == "0"
        && events[0]["MESSAGE_ID"] == "d9b373ed55a64feb8242e02dbe79a49c",
        "missing exact PID 1 closure for the sampled epoch 258 delivery"
    );
    Ok(Some(json!({"claim":claim_ref,"systemd":terminal,"pid1":events[0]})))
}
