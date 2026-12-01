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
