//! Charge the private epoch 212 retained comparison across standing observations.
use super::*;

pub(super) const UNIT: &str = "qa-foundation-212-91635541-private-overlap-v1.service";
pub(super) const WITNESS_UNIT: &str = "foundation-212-91635541-boundary-witness-v1.service";
const WITNESS_STATE: &str = "/var/lib/jetstreamer/horizon212-91635541-boundary-witness-v1";
const WITNESS_BUILD: &str =
    "/var/lib/jetstreamer/horizon264-114079612-overlap-development-build-v1/output/build.json";
const WITNESS_BUILD_SHA: &str = "f2ca606fbaeea3b2a541bf568b4da9e7bcc22ff0d4f41446589c56cb54c9b9aa";
const WITNESS_BINARY: &str = "/var/lib/jetstreamer/horizon264-114079612-overlap-development-build-v1/output/horizon266-overlap-compare";
const WITNESS_COMMAND: &str = "compare-hourly212-91635541-boundary";
const FAILURE_SHA: &str = "bb207da2002adcac5ad9b50fd4e9125c1bc940613a7800105cb22b9116da6259";
pub(super) const CPUS: &str = "40-43";
pub(super) const EXCLUSIVE: &str = "40-43,104-107";
const MEMORY: u64 = 32 << 30;
const RUNTIME_SECONDS: u64 = 3600;
const STATE: &str = "/var/lib/jetstreamer/horizon212-91635541-private-overlap-v1";
const BUILD: &str = "/var/lib/jetstreamer/horizon212-91635541-private-overlap-build-v1";
const BINARY: &str = "/var/lib/jetstreamer/horizon212-91635541-private-overlap-build-v1/output/horizon266-overlap-compare";
const COMMAND: &str = "compare-hourly212-91635541-retained-overlap";
const DRAIN: (&str, &str) = (
    "/var/lib/jetstreamer/horizon212-91635541-private-verification-v1/verified-drain.json",
    "4946c9945bf33e86a5a08b9211d5c7cc90fab899ed7ca959f100808191829bd9",
);
const SCOPE_SHA: &str = "1125c167ea47b2e795dcca862ef6d2888dfb38de238ffa6c7b48a8b66ad5832a";
const SOURCE: &str = "tools/horizon266-overlap-compare/src/terminal/hourly212_91635541.rs";
const SOURCE_SHA: &str = "7fd9b8a2af70be8865a377547296cad2e4644a346917372c6dedc3f583bb06ba";
const ADMISSION: &str = "foundation-epoch212-91635541-private-overlap-admission-v1";
const LAUNCH: &str = "foundation-epoch212-91635541-private-overlap-launch-v1";

fn command(unit: &str) -> &[&str] {
    if unit == WITNESS_UNIT {
        &[WITNESS_BINARY, WITNESS_COMMAND, DRAIN.1, FAILURE_SHA]
    } else {
        &[BINARY, COMMAND, DRAIN.1]
    }
}

fn validate_booking(book: &Value, census: &Value, unit: &str) -> Result<()> {
    let capacity = &census["capacity"];
    ensure!(
        book["schema"] == ADMISSION
            && book["unit"] == unit
            && book["argv"] == json!(command(unit))
            && book["cpus"] == json!([40, 41, 42, 43])
            && book["ram_bytes"] == MEMORY
            && book["home_bytes"] == overlap212::DISK
            && book["runtime_seconds"] == RUNTIME_SECONDS
            && book["publication_authorized"] == false
            && census["schema"] == "foundation-active-capacity-census-v1"
            && census["admission_issued"] == false
            && census["publication_authorized"] == false
            && capacity["fits"] == true
            && capacity["protected_226_suffix_state"] == "verified-closed"
            && capacity["candidate_disk_bytes"] == 0
            && capacity["candidate_total_memory_bytes"] == 0
            && capacity["inherited_non_guard_disk_bytes"] == 0
            && num(capacity, "disk_margin_bytes")? >= overlap212::DISK
            && num(capacity, "host_total_memory_bytes")?
                >= capacity::add(num(capacity, "required_hard_memory_bytes")?, MEMORY)?
            && num(capacity, "available_memory_bytes")?
                >= capacity::add(num(capacity, "required_remaining_memory_bytes")?, MEMORY)?,
        "epoch 212 retained comparison lacks its exact booking"
    );
    for key in ["home", "hard_ram", "live_ram"] {
        ensure!(
            book["margins"][key].as_u64().is_some(),
            "epoch 212 comparison lacks protected {key} margin"
        );
    }
    for unit in [
        UNIT,
        WITNESS_UNIT,
        overlap212::UNIT,
        overlap212::BOUNDARY_UNIT,
        "horizon-qualify-212-hourly-91635541-v2.service",
        "qa-foundation-212-91635541-private-verification-v1.service",
    ] {
        ensure!(
            census["owners"][unit].is_null(),
            "epoch 212 comparison overlaps {unit}"
        );
    }
    Ok(())
}

fn exact_member(value: &Value, path: &Path) -> Result<Bound> {
    let reference = binding(value)?;
    ensure!(
        reference.path == path,
        "epoch 212 foreign reference: {}",
        path.display()
    );
    Ok(reference)
}

fn validate_build(
    build: &Value,
    closure: &Value,
    qualification: &Value,
    image: &Bound,
    drain: &Bound,
) -> Result<()> {
    ensure!(
        build["schema"] == "foundation-epoch212-91635541-overlap-build-v1"
            && build["publication_authorized"] == false
            && build["artifact"] == json!(image)
            && build["compiled_sources"][SOURCE] == SOURCE_SHA
            && closure["schema"] == "foundation-epoch212-91635541-overlap-build-drain-v1"
            && closure["publication_authorized"] == false
            && closure["invocation_id"] == build["invocation_id"]
            && closure["artifact"] == build["artifact"]
            && closure["qualification"] == build["qualification"]
            && !text(closure, "pid1_success_cursor")?.is_empty()
            && qualification["schema"]
                == "foundation-epoch212-91635541-private-overlap-preflight-v1"
            && qualification["epoch"] == 212
            && qualification["successor_verification_drain"] == json!(drain)
            && qualification["bank"]["slot"] == 91_628_579
            && qualification["strict_overlap_verified"] == false
            && qualification["suffix_bytes_verified"] == false
            && qualification["publication_authorized"] == false,
        "epoch 212 comparison lacks the exact qualified and drained artifact"
    );
    Ok(())
}

pub(super) fn active(n: &mut Native, unit: &str) -> Result<AuxiliaryOwner> {
    let witness = unit == WITNESS_UNIT;
    ensure!(witness || unit == UNIT, "foreign epoch 212 comparison unit");
    let root = Path::new(if witness { WITNESS_STATE } else { STATE });
    let launch_path = root.join("launch.json");
    trusted_parents(&launch_path)?;
    let launch = Bound::new(&launch_path, hash(&launch_path)?);
    let registered = launch.sealed()?;
    let book = exact_member(&registered["admission"], &root.join("admission.json"))?.sealed()?;
    let census = binding(&book["census"])?.sealed()?;
    validate_booking(&book, &census, unit)?;
    let scope = Bound::new(Path::new(STATE).join("scope.json"), SCOPE_SHA);
    let verified_drain = Bound::new(DRAIN.0, DRAIN.1);
    ensure!(
        book["scope"] == json!(scope) && book["verification_drain"] == json!(verified_drain),
        "foreign epoch 212 overlap inputs"
    );
    scope.sealed()?;
    verified_drain.sealed()?;
    let image = if witness {
        let failure = Bound::new(Path::new(STATE).join("failed-drain.json"), FAILURE_SHA);
        let failed = failure.sealed()?;
        let build = Bound::new(WITNESS_BUILD, WITNESS_BUILD_SHA);
        let compiled = build.sealed()?;
        let image = exact_member(&book["comparator"], Path::new(WITNESS_BINARY))?;
        ensure!(
            book["strict_failure"] == json!(failure)
                && failed["scope"] == json!(scope)
                && failed["verification_drain"] == json!(verified_drain)
                && failed["first_mismatch_slot"] == 91_584_001
                && failed["strict_overlap_accepted"] == false
                && failed["publication_authorized"] == false
                && book["build"] == json!(build)
                && compiled["artifact"] == json!(image)
                && compiled["publication_authorized"] == false,
            "epoch 212 boundary witness lacks its exact build and strict failure"
        );
        image
    } else {
        let build_root = Path::new(BUILD);
        let build_closed = exact_member(
            &book["build_drain"],
            &build_root.join("verified-drain.json"),
        )?
        .sealed()?;
        let build = exact_member(
            &build_closed["result"],
            &build_root.join("output/build.json"),
        )?
        .sealed()?;
        let qualified = exact_member(
            &build["qualification"],
            &build_root.join("output/qualification.json"),
        )?
        .sealed()?;
        let image = exact_member(&book["comparator"], Path::new(BINARY))?;
        validate_build(&build, &build_closed, &qualified, &image, &verified_drain)?;
        image
    };
    image.artifact()?;

    let owner = n.show_fields(
        unit,
        &format!(
            "{OWNER_FIELDS},LimitFSIZE,PrivateNetwork,ProtectHome,ProtectSystem,RuntimeMaxUSec"
        ),
    )?;
    let invocation = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, unit, invocation, MEMORY)?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let argv = command(unit)
        .iter()
        .flat_map(|arg| arg.bytes().chain([0]))
        .collect::<Vec<_>>();
    ensure!(
        registered["schema"] == LAUNCH
            && registered["publication_authorized"] == false
            && registered["process_start_ticks"] == ticks
            && ["Id", "InvocationID", "MainPID", "ControlGroup"]
                .into_iter()
                .all(|field| owner[field] == registered["owner"][field])
            && units::parse_cpu_list(text(&owner, "AllowedCPUs")?)? == units::parse_cpu_list(CPUS)?
            && owner["LimitFSIZE"] == (8_u64 << 20).to_string()
            && owner["PrivateNetwork"] == "yes"
            && owner["ProtectHome"] == "read-only"
            && owner["ProtectSystem"] == "strict"
            && owner["RuntimeMaxUSec"] == "1h"
            && fs::read_link(process.join("exe"))? == image.path
            && metadata_identity(&fs::metadata(process.join("exe"))?) == identity(&image.path)?
            && fs::read(process.join("cmdline"))? == argv
            && fs::read_to_string(process.join("cgroup"))?.trim()
                == format!("0::{}", text(&owner, "ControlGroup")?)
            && process_ticks(pid)? == ticks,
        "epoch 212 overlap invocation or resource envelope changed"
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
    fn booking_preserves_resources_and_the_confirmed_226_pair() {
        let book = json!({"schema":ADMISSION,"unit":UNIT,"argv":[BINARY,COMMAND,DRAIN.1],
            "cpus":[40,41,42,43],"ram_bytes":MEMORY,"home_bytes":overlap212::DISK,"runtime_seconds":3600,
            "publication_authorized":false,"margins":{"home":1,"hard_ram":1,"live_ram":1}});
        let fit = json!({"schema":"foundation-active-capacity-census-v1","admission_issued":false,
            "publication_authorized":false,"owners":{},"capacity":{"fits":true,"protected_226_suffix_state":"verified-closed",
            "candidate_disk_bytes":0,"candidate_total_memory_bytes":0,"inherited_non_guard_disk_bytes":0,
            "disk_margin_bytes":overlap212::DISK,"host_total_memory_bytes":MEMORY+1,"required_hard_memory_bytes":1,
            "available_memory_bytes":MEMORY+2,"required_remaining_memory_bytes":2}});
        validate_booking(&book, &fit, UNIT).unwrap();
        let mut witness = book.clone();
        witness["unit"] = json!(WITNESS_UNIT);
        assert!(validate_booking(&witness, &fit, WITNESS_UNIT).is_err());
        witness["argv"] = json!(command(WITNESS_UNIT));
        validate_booking(&witness, &fit, WITNESS_UNIT).unwrap();
        for (field, value) in [
            ("runtime_seconds", json!(3599)),
            ("cpus", json!([40, 41])),
            ("ram_bytes", json!(MEMORY - 1)),
        ] {
            let mut other = book.clone();
            other[field] = value;
            assert!(validate_booking(&other, &fit, UNIT).is_err());
        }
        let mut other = fit.clone();
        other["capacity"]["protected_226_suffix_state"] = json!("outside-quote");
        assert!(validate_booking(&book, &other, UNIT).is_err());
        let mut other = fit;
        other["owners"][overlap212::BOUNDARY_UNIT] = json!({"active":true});
        assert!(validate_booking(&book, &other, UNIT).is_err());
    }

    #[test]
    fn build_requires_exact_input_and_invocation() {
        let image = Bound::new(BINARY, "a".repeat(64));
        let drain = Bound::new(DRAIN.0, DRAIN.1);
        let build = json!({"schema":"foundation-epoch212-91635541-overlap-build-v1","publication_authorized":false,
            "artifact":image,"compiled_sources":{SOURCE:SOURCE_SHA},"invocation_id":"a","qualification":{"test":1}});
        let closed = json!({"schema":"foundation-epoch212-91635541-overlap-build-drain-v1","publication_authorized":false,
            "artifact":image,"invocation_id":"a","pid1_success_cursor":"cursor","qualification":{"test":1}});
        let qualified = json!({"schema":"foundation-epoch212-91635541-private-overlap-preflight-v1","epoch":212,
            "successor_verification_drain":drain,"bank":{"slot":91628579},"strict_overlap_verified":false,
            "suffix_bytes_verified":false,"publication_authorized":false});
        validate_build(&build, &closed, &qualified, &image, &drain).unwrap();
        let mut other = closed.clone();
        other["invocation_id"] = json!("b");
        assert!(validate_build(&build, &other, &qualified, &image, &drain).is_err());
        let mut other = qualified;
        other["strict_overlap_verified"] = json!(true);
        assert!(validate_build(&build, &closed, &other, &image, &drain).is_err());
    }
}
