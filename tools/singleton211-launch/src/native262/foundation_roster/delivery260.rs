//! Capacity binding for delivery of the committed epoch 260 singleton.
use super::*;

pub(super) const REPLAY: &str = "horizon-qualify-260-singleton-v1.service";
pub(super) const UNIT: &str = "horizon-upload-260-current-reader-v1.service";
pub(super) const CPUS: &str = delivery262::CPUS;
pub(super) const EXCLUSIVE: &str = delivery262::EXCLUSIVE;
pub(super) const MEMORY: u64 = delivery262::MEMORY;
pub(super) const RECEIPTS: u64 = delivery262::RECEIPTS;
pub(super) const SCHEMA: &str = "foundation-epoch260-delivery-roster-binding-v1";
const HANDOFF: (&str, &str) = (
    "/var/lib/jetstreamer/horizon260-local-delivery-handoff-v1/completion.json",
    "370f2574b0e668dbc0ee789c461034ca2dc7eab921911ef723aadc11e0f02c81",
);
const CLAIM: &str =
    "/var/lib/jetstreamer/horizon260-current-reader-delivery-v1/pipeline-claim.json";
const TIMER: &str = "horizon-260-singleton-protective-v1.timer";
const GUARD: &str = "horizon-260-singleton-protective-v1.service";
const COLLECTOR: (&str, &str) = (
    "/var/lib/jetstreamer/horizon262-local-delivery-handoff-tools-v1/horizon-epoch257-commit-source",
    "ade236391ba19473984c625e9d0305603aae911dc65a63bf1745367c190e3495",
);

pub(super) fn claim() -> Result<Bound> {
    let path = Path::new(CLAIM);
    trusted_parents(path)?;
    Ok(Bound::new(path, hash(path)?))
}

pub(super) fn handoff() -> Bound {
    Bound::new(HANDOFF.0, HANDOFF.1)
}

pub(super) fn booked(booking: &Value, fit: &Value, launch: &Value) -> Result<bool> {
    let reference = handoff();
    let evidence = reference.sealed()?;
    let terminal = binding(&booking["closed_producer"])?.sealed()?;
    let quote = &fit["delivery_quote"];
    Ok(booking["handoff"] == json!(reference)
        && terminal == evidence["terminal"]
        && booking["reader_plan"] == evidence["read_plan"]
        && booking["staging_copy_required"] == false
        && fit["schema"] == SCHEMA
        && fit["epoch"] == 260
        && fit["capacity"]["candidate_disk_bytes"] == RECEIPTS
        && fit["capacity"]["candidate_total_memory_bytes"] == MEMORY
        && fit["capacity"]["cpus"] == "24 25 26 27 28 29 30 31"
        && quote["handoff"] == json!(reference)
        && quote["producer_unit"] == UNIT
        && quote["archive_copy_bytes"] == 0
        && quote["delivery_memory_max_bytes"] == MEMORY
        && launch["argv"] == booking["argv"])
}

pub(super) fn closed(n: &mut Native) -> Result<Bound> {
    let reference = handoff();
    let saved = reference.sealed()?;
    let terminal = binding(&saved["producer_completion"])?.sealed()?;
    let guard_drain = binding(&saved["guard_drain"])?.sealed()?;
    let registration = binding(&saved["registration"])?.sealed()?;
    let preparation = binding(&saved["preparation"])?.sealed()?;
    let timer = n.show_fields(TIMER, "ActiveState,Job")?;
    let guard = n.show_fields(GUARD, "ActiveState,MainPID,ControlPID,ControlGroup,Job")?;
    ensure!(
        saved["schema"] == "foundation-epoch260-local-delivery-handoff-v1"
            && saved["epoch"] == 260
            && saved["read_plan"] == preparation["reader_plan"]
            && saved["publication_authorized"] == false
            && saved["terminal"] == terminal["terminal"]
            && saved["terminal"]["invocation_id"] == registration["invocation_id"]
            && guard_drain["terminal"] == saved["producer_completion"]
            && guard_drain["producer"]["invocation_id"] == registration["invocation_id"]
            && timer["ActiveState"] == "inactive"
            && timer["Job"] == ""
            && matches!(guard["ActiveState"].as_str(), Some("inactive" | "failed"))
            && guard["MainPID"] == "0"
            && guard["ControlPID"] == "0"
            && guard["ControlGroup"] == ""
            && guard["Job"] == ""
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(GUARD)
                .exists(),
        "epoch 260 terminal handoff or guard drain differs"
    );
    let collector = Bound::new(COLLECTOR.0, COLLECTOR.1);
    collector.artifact()?;
    let current: Value = serde_json::from_slice(&n.run(COLLECTOR.0, &["--epoch260"])?)?;
    collector.artifact()?;
    ensure!(
        current == saved["terminal"]
            && current["state"] == "local-cohort-committed"
            && current["unit"] == REPLAY,
        "epoch 260 committed archive changed after handoff"
    );
    Ok(reference)
}
