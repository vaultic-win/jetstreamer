//! Track the bounded verification of the retained epoch 212 overlap.
use super::*;

pub(super) const UNIT: &str = "qa-foundation-212-91628579-strict-overlap-v2.service";
pub(super) const CPUS: &str = "32-35";
pub(super) const EXCLUSIVE: &str = "32-35,96-99";
pub(super) const DISK: u64 = 128 << 20;
const MEMORY: u64 = 24 << 30;
const RUNTIME_SECONDS: u64 = 3600;
const STATE: &str =
    "/var/lib/jetstreamer/horizon212-hourly-91628579-runtime-v1/overlap-comparison-parallel-v2";
const TERMINAL: (&str, &str) = (
    "/var/lib/jetstreamer/horizon212-hourly-91628579-runtime-v1/terminal.json",
    "5bf4bbc395d517c9b8292e50b4a373dd444429418e0712f8ca4583321967a7a3",
);
const VERIFICATION: (&str, &str) = (
    "/var/lib/jetstreamer/horizon212-hourly-91628579-runtime-v1/verification-run-v1/completion.json",
    "3af4b76a9ba3418c40d366941e0b3cbc13b924b4070922e7fb4fe4006c735eb2",
);
const PREDECESSOR: (&str, &str) = (
    "/var/lib/jetstreamer/horizon212-hourly-91621382-runtime-v1/verification-run-v1/completion.json",
    "e145b35adfbbfbd275b978cc29fecb0ef30ece76a7ea961df6950533f4c3532e",
);
const COMPARATOR: (&str, &str) = (
    "/var/lib/jetstreamer/horizon264-114058310-scratch384-controls-build-v1/output/horizon266-overlap-compare",
    "0a64fb1f64ae24430fb1d1cc706a72be430bb0bdd34c4c51b76d4825c19177ff",
);

fn validate_booking(admission: &Value, fit: &Value, argv: &[&str]) -> Result<()> {
    let capacity = &fit["capacity"];
    ensure!(
        admission["schema"] == "foundation-epoch212-91628579-strict-overlap-admission-v2"
            && admission["unit"] == UNIT
            && admission["argv"] == json!(argv)
            && admission["cpus"] == json!([32, 33, 34, 35])
            && admission["ram_bytes"] == MEMORY
            && admission["home_bytes"] == DISK
            && admission["runtime_seconds"] == RUNTIME_SECONDS
            && admission["publication_authorized"] == false
            && fit["admission_issued"] == false
            && capacity["fits"] == true
            && capacity["protected_226_suffix_state"] == "verified-closed",
        "invalid epoch 212 overlap booking"
    );
    let margins = &admission["margins"];
    for key in ["home", "hard_ram", "live_ram"] {
        ensure!(
            margins[key].as_i64().is_some_and(|value| value >= 0),
            "epoch 212 overlap has no protected {key} margin"
        );
    }
    Ok(())
}

pub(super) fn active(n: &mut Native) -> Result<AuxiliaryOwner> {
    let owner = n.show_fields(
        UNIT,
        &format!("{OWNER_FIELDS},LimitFSIZE,PrivateNetwork,RuntimeMaxUSec"),
    )?;
    let iid = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, iid, MEMORY)?;

    let root = Path::new(STATE);
    let launch_path = root.join("launch.json");
    trusted_parents(&launch_path)?;
    let launch = Bound::new(&launch_path, hash(&launch_path)?);
    let registration = launch.sealed()?;
    let admission = binding(&registration["admission"])?;
    ensure!(
        admission.path == root.join("admission.json"),
        "foreign epoch 212 overlap admission"
    );
    let admitted = admission.sealed()?;
    let fit = binding(&admitted["census"])?.sealed()?;
    let terminal = Bound::new(TERMINAL.0, TERMINAL.1);
    let verification = Bound::new(VERIFICATION.0, VERIFICATION.1);
    let predecessor = Bound::new(PREDECESSOR.0, PREDECESSOR.1);
    let image = Bound::new(COMPARATOR.0, COMPARATOR.1);
    let argv = [
        COMPARATOR.0,
        "compare-hourly212-91628579-overlap",
        TERMINAL.1,
        VERIFICATION.1,
    ];
    validate_booking(&admitted, &fit, &argv)?;

    let closed = terminal.sealed()?;
    let verified = verification.sealed()?;
    let previous = predecessor.sealed()?;
    image.artifact()?;
    ensure!(
        admitted["terminal"] == json!(terminal)
            && admitted["verification"] == json!(verification)
            && admitted["predecessor_verification"] == json!(predecessor)
            && admitted["comparator"] == json!(image)
            && closed["state"] == "checkpoint-verified"
            && closed["producer_drained"] == true
            && closed["guard_drained"] == true
            && closed["last_slot"] == 91_628_579
            && verified["terminal"] == json!(terminal)
            && verified["producer_invocation"] == closed["invocation_id"]
            && verified["verified"] == true
            && verified["full_poh_verified"] == true
            && previous["verified"] == true
            && previous["full_poh_verified"] == true,
        "epoch 212 overlap input evidence changed"
    );

    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let cmdline = argv
        .iter()
        .flat_map(|arg| arg.bytes().chain([0]))
        .collect::<Vec<_>>();
    ensure!(
        registration["schema"] == "foundation-epoch212-91628579-strict-overlap-launch-v2"
            && registration["publication_authorized"] == false
            && registration["process_start_ticks"] == ticks
            && ["Id", "InvocationID", "MainPID", "ControlGroup"]
                .into_iter()
                .all(|field| owner[field] == registration["owner"][field])
            && units::parse_cpu_list(text(&owner, "AllowedCPUs")?)? == units::parse_cpu_list(CPUS)?
            && owner["LimitFSIZE"] == (8_u64 << 20).to_string()
            && owner["PrivateNetwork"] == "yes"
            && owner["RuntimeMaxUSec"] == "1h"
            && fs::read_link(process.join("exe"))? == image.path
            && metadata_identity(&fs::metadata(process.join("exe"))?) == identity(&image.path)?
            && fs::read(process.join("cmdline"))? == cmdline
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
    fn overlap_requires_the_longer_bounded_fit() {
        let argv = [
            COMPARATOR.0,
            "compare-hourly212-91628579-overlap",
            TERMINAL.1,
            VERIFICATION.1,
        ];
        let mut admission = json!({
            "schema":"foundation-epoch212-91628579-strict-overlap-admission-v2",
            "unit":UNIT, "argv":argv, "cpus":[32,33,34,35],
            "ram_bytes":MEMORY, "home_bytes":DISK, "runtime_seconds":RUNTIME_SECONDS,
            "publication_authorized":false, "margins":{"home":1,"hard_ram":1,"live_ram":1},
        });
        let fit = json!({"admission_issued":false,"capacity":{"fits":true,"protected_226_suffix_state":"verified-closed"}});
        assert!(validate_booking(&admission, &fit, &argv).is_ok());
        admission["runtime_seconds"] = json!(1680);
        assert!(validate_booking(&admission, &fit, &argv).is_err());
        admission["runtime_seconds"] = json!(RUNTIME_SECONDS);
        admission["margins"]["live_ram"] = json!(-1);
        assert!(validate_booking(&admission, &fit, &argv).is_err());
    }
}
