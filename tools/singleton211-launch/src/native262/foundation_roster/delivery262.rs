//! Capacity binding for delivery of the committed epoch 262 singleton.
use super::*;

pub(super) const REPLAY: &str = "horizon-qualify-262-singleton-v1.service";
pub(super) const UNIT: &str = "horizon-upload-262-current-reader-v2.service";
pub(super) const CPUS: &str = "24-31";
pub(super) const EXCLUSIVE: &str = "24-31,88-95";
pub(super) const MEMORY: u64 = 64 << 30;
pub(super) const RECEIPTS: u64 = 1 << 30;
pub(super) const SCHEMA: &str = "foundation-epoch262-delivery-roster-binding-v1";
const HANDOFF: &str = "/var/lib/jetstreamer/horizon262-local-delivery-handoff-v1/completion.json";
const CLAIM: &str = "/var/lib/jetstreamer/horizon262-current-reader-delivery-v2/pipeline-claim.json";
const TIMER: &str = "horizon-262-singleton-protective-v1.timer";
const GUARD: &str = "horizon-262-singleton-protective-v1.service";
const REGISTRATION: (&str, &str) = (
    "/var/lib/jetstreamer/horizon262-full-guard-v1/cadence-registration.json",
    "1d509e8cf8217b6bff3d911cc340bb9d68b919450c5d29ab9a6f103c6581ca35",
);
const PREPARATION: (&str, &str) = (
    "/var/lib/jetstreamer/horizon262-current-reader-preparation-v1/preparation.json",
    "09f53a3bb746fce8dd87d20dcf4e66460cb213ed028ac7fb17470a18de90acf9",
);
const COLLECTOR: (&str, &str) = (
    "/var/lib/jetstreamer/horizon262-local-delivery-handoff-tools-v1/horizon-epoch257-commit-source",
    "ade236391ba19473984c625e9d0305603aae911dc65a63bf1745367c190e3495",
);

pub(super) fn claim() -> Result<Bound> {
    let path = Path::new(CLAIM);
    trusted_parents(path)?;
    Ok(Bound::new(path, hash(path)?))
}

pub(super) fn handoff() -> Result<Bound> {
    let path = Path::new(HANDOFF);
    ensure!(path.try_exists()?, "epoch 262 delivery requires the closed replay handoff");
    Ok(Bound::new(path, hash(path)?))
}

pub(super) fn booked(booking: &Value, fit: &Value, launch: &Value) -> Result<bool> {
    let reference = binding(&booking["handoff"])?;
    let terminal = binding(&booking["closed_producer"])?.sealed()?;
    let handoff = reference.sealed()?;
    let repair_ref = binding(&booking["prior_failure"])?;
    let repair = repair_ref.sealed()?;
    let quote = &fit["delivery_quote"];
    Ok(repair["schema"] == "foundation-epoch262-reader-evidence-repair-v1"
        && repair["epoch"] == 262
        && repair["retry_admitted"] == false
        && reference.path == Path::new(HANDOFF)
        && handoff["terminal"] == terminal
        && handoff["read_plan"] == booking["reader_plan"]
        && booking["staging_copy_required"] == false
        && fit["schema"] == SCHEMA
        && fit["epoch"] == 262
        && fit["capacity"]["candidate_disk_bytes"] == RECEIPTS
        && fit["capacity"]["candidate_total_memory_bytes"] == MEMORY
        && fit["capacity"]["cpus"] == "24 25 26 27 28 29 30 31"
        && quote["handoff"] == json!(reference)
        && quote["producer_unit"] == UNIT
        && quote["archive_copy_bytes"] == 0
        && quote["delivery_memory_max_bytes"] == MEMORY
        && launch["argv"] == booking["argv"])
}

pub(super) fn closed(n: &mut Native) -> Result<Option<Bound>> {
    let path = Path::new(HANDOFF);
    if !path.try_exists()? {
        return Ok(None);
    }
    let reference = Bound::new(path, hash(path)?);
    let handoff = reference.sealed()?;
    let registration = Bound::new(REGISTRATION.0, REGISTRATION.1);
    let preparation = Bound::new(PREPARATION.0, PREPARATION.1);
    let plan = preparation.sealed()?;
    let timer = n.show_fields(TIMER, "ActiveState,Job")?;
    let guard = n.show_fields(GUARD, "ActiveState,MainPID,ControlPID,ControlGroup,Job")?;
    ensure!(
        handoff["schema"] == "foundation-epoch262-local-delivery-handoff-v1"
            && handoff["epoch"] == 262
            && handoff["registration"] == json!(registration)
            && handoff["preparation"] == json!(preparation)
            && handoff["read_plan"] == plan["reader_plan"]
            && handoff["publication_authorized"] == false
            && timer["ActiveState"] == "inactive"
            && timer["Job"] == ""
            && matches!(guard["ActiveState"].as_str(), Some("inactive" | "failed"))
            && guard["MainPID"] == "0"
            && guard["ControlPID"] == "0"
            && guard["ControlGroup"] == ""
            && guard["Job"] == ""
            && !Path::new("/sys/fs/cgroup/system.slice").join(GUARD).exists(),
        "epoch 262 terminal handoff or guard drain differs"
    );
    let collector = Bound::new(COLLECTOR.0, COLLECTOR.1);
    collector.artifact()?;
    let terminal: Value = serde_json::from_slice(&n.run(COLLECTOR.0, &["--epoch262"])?)?;
    collector.artifact()?;
    ensure!(
        terminal["state"] == "local-cohort-committed"
            && terminal["unit"] == REPLAY
            && terminal["invocation_id"] == registration.sealed()?["invocation_id"]
            && handoff["terminal"] == terminal,
        "epoch 262 committed archive changed after handoff"
    );
    Ok(Some(reference))
}

pub(super) fn release_sample(rows: &mut Vec<Value>, proof: &Bound) -> Result<()> {
    if let Some(index) = rows.iter().position(|row| row["producer"]["Id"] == REPLAY) {
        let row = &rows[index];
        let registration = Bound::new(REGISTRATION.0, REGISTRATION.1).sealed()?;
        ensure!(
            row["epoch"] == 262
                && row["phase"] == "replay"
                && row["producer"]["InvocationID"] == registration["invocation_id"]
                && row["producer"]["MainPID"] == registration["main_pid"].to_string()
                && row["producer"]["ControlGroup"] == format!("/system.slice/{REPLAY}")
                && proof.sealed()?["terminal"]["invocation_id"] == registration["invocation_id"],
            "sampled epoch 262 replay does not match the closed invocation"
        );
        rows.remove(index);
    }
    Ok(())
}
