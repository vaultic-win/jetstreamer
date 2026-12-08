//! Account for the private V4 assembly alongside its live retained-prefix holder.
use super::{holding296_prefix_poh as holder, *};

pub(super) const UNIT: &str = "foundation-296-v4-private-assembly-v1.service";
pub(super) const CPUS: &str = "18-21";
pub(super) const EXCLUSIVE: &str = "18-21,82-85";
const MEMORY: u64 = 16 << 30;
const OUTPUT_CAP: u64 = 256 << 30;
const EVIDENCE: u64 = 256 << 20;
const STATE: &str = "/var/lib/jetstreamer/horizon296-v4-private-assembly-v1";
const SELECTOR_DRAIN: &str =
    "/var/lib/jetstreamer/horizon296-retained-prefix-selection-v3/drain.json";

pub(super) struct Active {
    pub(super) owner: AuxiliaryOwner,
    output: Option<allocation::GrowingOutput>,
}

impl Active {
    pub(super) fn reserve(&self, guard_roots: &Value) -> Result<(u64, Option<Value>)> {
        // Include the full remaining obligation if the output has not opened,
        // its physical extents are changing, or a guard already accounts for it.
        let allocation = self
            .output
            .as_ref()
            .and_then(|output| output.recheck(guard_roots, OUTPUT_CAP).ok());
        let physical = allocation
            .as_ref()
            .map_or(Ok(0), |proof| num(proof, "allocated_data_bytes"))?;
        Ok((remaining(physical)?, allocation))
    }
}

fn remaining(physical: u64) -> Result<u64> {
    ensure!(physical <= OUTPUT_CAP, "assembled output exceeds its bound");
    capacity::add(OUTPUT_CAP - physical, EVIDENCE)
}

pub(super) fn active(n: &mut Native, holder: &AuxiliaryOwner) -> Result<Active> {
    let state = Path::new(STATE);
    let destination = state.join("output/epoch-296.jet");
    let launch_path = state.join("launch.json");
    trusted_parents(&launch_path)?;
    let launch = Bound::new(&launch_path, hash(&launch_path)?);
    let record = launch.sealed()?;
    let admission = binding(&record["admission"])?;
    let booking = admission.sealed()?;
    let preparation = binding(&booking["preparation"])?;
    let prepared = preparation.sealed()?;
    let drain = binding(&prepared["selector_drain"])?;
    let closed = drain.sealed()?;
    let previous = binding(&closed["admission"])?.sealed()?;
    let census = binding(&booking["census"])?.sealed()?;
    let image = binding(&booking["image"])?;
    image.artifact()?;

    let owner = n.show_fields(UNIT, OWNER_FIELDS)?;
    let invocation = text(&owner, "InvocationID")?;
    let memory = live::finite_owner(&owner, UNIT, invocation, MEMORY)?;
    let pid = text(&owner, "MainPID")?.parse()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let cgroup =
        Path::new("/sys/fs/cgroup").join(text(&owner, "ControlGroup")?.trim_start_matches('/'));
    let args = [
        image.path.to_str().context("assembly image path")?,
        "assemble-v4",
        admission.path.to_str().context("assembly admission path")?,
        admission.sha256.as_str(),
    ];
    let holder_iid = text(&holder.owner, "InvocationID")?;
    ensure!(
        record["schema"] == "foundation-epoch296-v4-private-assembly-launch-v1"
            && record["process_start_ticks"] == ticks
            && record["publication_authorized"] == false
            && record["image"] == booking["image"]
            && record["output"] == json!(destination)
            && [
                "Id",
                "ActiveState",
                "InvocationID",
                "MainPID",
                "ControlGroup",
                "AllowedCPUs",
                "MemoryMax",
                "MemorySwapMax"
            ]
            .into_iter()
            .all(|key| owner[key] == record["owner"][key])
            && admission.path == state.join("admission.json")
            && booking["schema"] == "foundation-epoch296-v4-private-assembly-admission-v1"
            && booking["unit"] == UNIT
            && booking["assembly_admitted"] == true
            && booking["publication_authorized"] == false
            && booking["output_bytes"] == OUTPUT_CAP
            && booking["evidence_bytes"] == EVIDENCE
            && booking["memory_bytes"] == MEMORY
            && booking["cpus"] == json!([18, 19, 20, 21])
            && booking["holder"] == json!(holder.launch)
            && holder.owner["Id"] == holder::RETRY_RESTORE_UNIT
            && preparation.path == state.join("preparation.json")
            && prepared["schema"] == "foundation-epoch296-v4-assembly-preparation-v1"
            && prepared["epoch"] == 296
            && prepared["first"] == 127_872_000
            && prepared["last"] == 128_303_999
            && prepared["assembly_admitted"] == false
            && prepared["publication_authorized"] == false
            && drain.path == Path::new(SELECTOR_DRAIN)
            && closed["schema"] == "foundation-epoch296-selector-verified-drain-v1"
            && !text(&closed, "pid1_success_cursor")?.is_empty()
            && closed["holder_invocation"] == holder_iid
            && closed["assembly_admitted"] == false
            && closed["publication_authorized"] == false
            && previous["holder"] == json!(holder.launch)
            && previous["holder_invocation"] == holder_iid
            && census["schema"] == "foundation-active-capacity-census-v1"
            && census["capacity"]["fits"] == true
            && census["capacity"]["protected_226_suffix_state"] == "verified-closed"
            && census["admission_issued"] == false
            && census["publication_authorized"] == false
            && census["active_prefix_restore_296_launch"] == json!(holder.launch)
            && census["active_prefix_selection_296_launch"].is_null()
            && owner["AllowedCPUs"] == CPUS
            && fs::read_to_string(cgroup.join("cpuset.cpus.effective"))?.trim() == CPUS
            && fs::read_link(process.join("exe"))? == image.path
            && metadata_identity(&fs::metadata(process.join("exe"))?) == identity(&image.path)?
            && fs::read(process.join("cmdline"))? == (args.join("\0") + "\0").as_bytes(),
        "epoch 296 private assembly launch, holder, image or bounded scope changed"
    );
    let output = allocation::GrowingOutput::first_named(
        &process,
        &destination,
        fs::metadata(FILESYSTEM)?.dev(),
        0,
    )
    .ok()
    .flatten();
    ensure!(
        process_ticks(pid)? == ticks,
        "epoch 296 assembler changed during sampling"
    );
    Ok(Active {
        owner: AuxiliaryOwner {
            launch,
            owner,
            memory,
            ticks,
        },
        output,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn assembly_charges_only_remaining_physical_growth_and_evidence() -> Result<()> {
        assert_eq!(remaining(0)?, OUTPUT_CAP + EVIDENCE);
        assert_eq!(remaining(64 << 30)?, (192 << 30) + EVIDENCE);
        assert_eq!(remaining(OUTPUT_CAP)?, EVIDENCE);
        assert!(remaining(OUTPUT_CAP + 1).is_err());
        Ok(())
    }
}
