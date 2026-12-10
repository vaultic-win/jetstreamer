//! Book the retained epoch 229 trace comparison while the cadence observes it.
use super::*;
pub(super) mod token_trial;

pub(super) const UNIT: &str = "qa-foundation-229-98977566-trace-overlap-v1.service";
pub(super) const CPUS: &str = "4-5";
pub(super) const EXCLUSIVE: &str = "4-5,68-69";
pub(super) const DISK: u64 = 64 << 20;
const MEMORY: u64 = 16 << 30;
const RUNTIME_SECONDS: u64 = 55 * 60;
const STATE: &str = "/var/lib/jetstreamer/horizon229-98977566-trace-overlap-v1";
const TERMINAL: &str = "/var/lib/jetstreamer/horizon229-98977566-trace-runtime-v1/terminal.json";
const VERIFICATION: &str = "/var/lib/jetstreamer/horizon229-98977566-trace-verification-v1";
const VERIFIER: &str = "qa-foundation-229-98977566-private-verification-v1.service";
const PRODUCER: &str = "horizon-qualify-229-hourly-98978468-bank98977566-trace-v1.service";
const INVOCATION: &str = "f39d7f526fbd4eac9e1645fa4a9df383";
const BUILD_DRAIN: (&str, &str) = (
    "/var/lib/jetstreamer/horizon229-98977566-private-overlap-build-v1/verified-drain.json",
    "f0025d76d64ea43cf51b674764e400ccd7834afc33e6b7d90fef8095305d38bc",
);
const COMMAND: &str = "compare-229-98977566-trace-retained-overlap";
const ADMISSION: &str = "foundation-epoch229-98977566-trace-overlap-admission-v1";
const LAUNCH: &str = "foundation-epoch229-98977566-trace-overlap-launch-v1";

fn validate_booking(book: &Value, census: &Value, args: &[&str]) -> Result<()> {
    let capacity = &census["capacity"];
    ensure!(
        book["schema"] == ADMISSION
            && book["unit"] == UNIT
            && book["argv"] == json!(args)
            && book["cpus"] == json!([4, 5])
            && book["memory_bytes"] == MEMORY
            && book["disk_bytes"] == DISK
            && book["runtime_seconds"] == RUNTIME_SECONDS
            && book["publication_authorized"] == false
            && census["schema"] == "foundation-active-capacity-census-v1"
            && census["admission_issued"] == false
            && capacity["fits"] == true
            && capacity["protected_226_suffix_state"] == "verified-closed"
            && census["owners"][PRODUCER].is_null()
            && census["owners"][VERIFIER].is_null()
            && census["owners"][UNIT].is_null()
            && num(capacity, "disk_margin_bytes")? >= DISK
            && num(capacity, "host_total_memory_bytes")?
                >= capacity::add(num(capacity, "required_hard_memory_bytes")?, MEMORY)?
            && num(capacity, "available_memory_bytes")?
                >= capacity::add(num(capacity, "required_remaining_memory_bytes")?, MEMORY)?,
        "epoch 229 retained trace comparison lacks its exact booking"
    );
    for key in ["home", "hard_ram", "live_ram"] {
        ensure!(
            book["margins"][key].as_u64().is_some(),
            "epoch 229 overlap protected {key} margin is missing or negative"
        );
    }
    Ok(())
}

fn member(root: &Path, receipt: &Value, filename: &str) -> Result<Bound> {
    let reference = binding(receipt)?;
    ensure!(
        reference.path == root.join(filename),
        "foreign epoch 229 overlap {filename}"
    );
    Ok(reference)
}

fn verification_gate(terminal: &Bound, verifier_drain: &Bound) -> Result<()> {
    let root = Path::new(VERIFICATION);
    ensure!(
        terminal.path == Path::new(TERMINAL)
            && verifier_drain.path == root.join("verified-drain.json"),
        "foreign epoch 229 terminal or verifier drain"
    );
    let closed = terminal.sealed()?;
    let drain = verifier_drain.sealed()?;
    let completion = member(root, &drain["completion"], "completion.json")?.sealed()?;
    let launch = member(root, &drain["launch"], "launch.json")?.sealed()?;
    let booking = member(root, &launch["admission"], "admission.json")?.sealed()?;
    ensure!(
        closed["schema"] == "foundation-epoch229-hourly-demotion-terminal-v1"
            && closed["epoch"] == 229
            && closed["invocation_id"] == INVOCATION
            && closed["exit_status"] == 0
            && closed["guard_drained"] == true
            && closed["terminal_checkpoint_verified"] == true
            && closed["protective_stop"].is_null()
            && closed["publication_authorized"] == false
            && drain["producer_terminal"] == json!(terminal)
            && drain["full_poh_verified"] == true
            && !text(&drain, "pid1_success")?.is_empty()
            && drain["publication_authorized"] == false
            && completion["launch"] == drain["launch"]
            && completion["positions"] == 39_202
            && completion["full_poh_verified"] == true
            && completion["publication_authorized"] == false
            && launch["owner"]["Id"] == VERIFIER
            && hex(text(&launch["owner"], "InvocationID")?, 32)
            && launch["publication_authorized"] == false
            && booking["publication_authorized"] == false
            && booking["closure"]["terminal"] == json!(terminal)
            && booking["closure"]["archive"] == completion["archive"]
            && completion["archive"]["path"] == closed["private_output"]["path"]
            && completion["archive"]["sha256"] == closed["private_output"]["sha256"]
            && completion["archive"]["identity"]["bytes"] == closed["output_bytes"],
        "epoch 229 retained trace comparison lacks its drained full PoH proof"
    );
    Ok(())
}

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let root = Path::new(STATE);
    let path = root.join("launch.json");
    trusted_parents(&path)?;
    let launch = Bound::new(&path, hash(&path)?);
    let registered = launch.sealed()?;
    let admission = member(root, &registered["admission"], "admission.json")?;
    let booked = admission.sealed()?;
    let census = binding(&booked["roster"])?.sealed()?;
    let build = Bound::new(BUILD_DRAIN.0, BUILD_DRAIN.1).sealed()?;
    let image = binding(&build["artifact"])?;
    ensure!(
        build["schema"] == "foundation-epoch229-98977566-overlap-build-drain-v1"
            && build["publication_authorized"] == false
            && booked["binary"] == json!(image),
        "foreign epoch 229 overlap image"
    );
    image.artifact()?;
    let terminal = binding(&booked["terminal"])?;
    let verifier_drain = binding(&booked["verification"])?;
    verification_gate(&terminal, &verifier_drain)?;
    let args = [
        image.path.to_str().context("epoch 229 comparator path")?,
        COMMAND,
        &terminal.sha256,
        &verifier_drain.sha256,
    ];
    validate_booking(&booked, &census, &args)?;

    let owner = n.show_fields(
        UNIT,
        &format!("{OWNER_FIELDS},RuntimeMaxUSec,PrivateNetwork,LimitFSIZE"),
    )?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, iid, MEMORY)?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let limit = text(&owner, "LimitFSIZE")?.parse::<u64>()?;
    ensure!(
        registered["schema"] == LAUNCH
            && registered["publication_authorized"] == false
            && registered["process_start_ticks"] == ticks
            && [
                "Id",
                "InvocationID",
                "MainPID",
                "ControlGroup",
                "AllowedCPUs",
                "MemoryMax",
                "MemorySwapMax"
            ]
            .into_iter()
            .all(|key| owner[key] == registered["owner"][key] && !owner[key].is_null())
            && owner["AllowedCPUs"] == CPUS
            && owner["RuntimeMaxUSec"] == "55min"
            && owner["PrivateNetwork"] == "yes"
            && limit == 8 << 20
            && metadata_identity(&fs::metadata(process.join("exe"))?) == identity(&image.path)?
            && fs::read(process.join("cmdline"))? == (args.join("\0") + "\0").as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 229 retained comparison process identity or resource limits changed"
    );
    Ok(AuxiliaryOwner {
        launch,
        owner,
        memory,
        ticks,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_trace_overlap_booking_and_drained_owners() {
        let argv = ["comparator", COMMAND, "terminal", "verified"];
        let mut booking = json!({
            "schema": ADMISSION, "unit": UNIT, "argv": argv, "cpus":[4,5],
            "memory_bytes": MEMORY, "disk_bytes": DISK, "runtime_seconds": RUNTIME_SECONDS,
            "publication_authorized": false,
            "margins": {"home":0, "hard_ram":0, "live_ram":0}
        });
        let mut census = json!({
            "schema":"foundation-active-capacity-census-v1", "admission_issued": false,
            "owners":{}, "capacity":{
                "fits":true, "protected_226_suffix_state":"verified-closed", "disk_margin_bytes": DISK,
                "host_total_memory_bytes": MEMORY + 100, "required_hard_memory_bytes":100,
                "available_memory_bytes": MEMORY + 50, "required_remaining_memory_bytes":50
            }
        });
        assert!(validate_booking(&booking, &census, &argv).is_ok());
        booking["runtime_seconds"] = json!(3600);
        assert!(validate_booking(&booking, &census, &argv).is_err());
        booking["runtime_seconds"] = json!(RUNTIME_SECONDS);
        for unit in [PRODUCER, VERIFIER, UNIT] {
            census["owners"][unit] = json!({"systemd": {"Id":unit}});
            assert!(validate_booking(&booking, &census, &argv).is_err());
            census["owners"].as_object_mut().unwrap().remove(unit);
        }
        census["capacity"]["required_remaining_memory_bytes"] = json!(51);
        assert!(validate_booking(&booking, &census, &argv).is_err());
    }
}
