//! Price the exact prepared epoch 256 singleton against the shared live roster.
use super::*;
#[path = "full_singleton_dispatch.rs"]
pub(super) mod dispatch;

const STATE: &str = "/var/lib/jetstreamer/horizon256-full-replay-runtime-v1";
const DEPLOY: &str = "/var/lib/jetstreamer/horizon256-singleton-dispatch-v1";
const RUNNER: &str =
    "/var/lib/jetstreamer/horizon256-singleton-dispatch-v1/horizon-epoch256-singleton";
const GUARD_SERVICE: &str = "horizon-256-singleton-protective-v1.service";
const TIMER: &str = "horizon-256-singleton-protective-v1.timer";
const GUARD_CPU_PROPERTY: &str = "AllowedCPUs=48";
const RELEASE_SCHEMA: &str = "foundation-epoch256-guard-release-v1";
const ADMISSION_SCHEMA: &str = "foundation-epoch256-full-replay-admission-v1";

pub(super) const CPUS: &str = "48-55";
pub(super) const EXCLUSIVE: &str = "48-55,112-119";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch256-full-replay-roster-binding-v1";
const EPOCH: u64 = 256;
pub(super) const UNIT: &str = "horizon-qualify-256-singleton-v1.service";
pub(super) const GUARD: &str = "horizon-256-singleton-protective-v1";
pub(super) const PROFILE_SHA: &str =
    "6bea7df4fc9dd672d9f6938c9aeb180ebf7f3602c1c3cbbc59c07ae6ec706975";
pub(super) const REGISTRATION: ReplayRegistration = ReplayRegistration {
    epoch: EPOCH,
    unit: UNIT,
    receipt: (
        "/var/lib/jetstreamer/horizon256-full-replay-runtime-v1/cadence-registration.json",
        "",
    ),
    schema: "foundation-epoch256-replay-cadence-registration-v1",
    node_key: "node",
    receipt_disk: DISK_RECEIPTS,
};
pub(super) const ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-256-singleton-v1";
const HANDOFF: (&str, &str) = (
    "/var/lib/jetstreamer/horizon256-full-replay-runtime-v1/preparation.json",
    "8449e033363bc956a3ae15c3b213183acb5e3ff40abf2d7794871b978a21e4f7",
);
const CAP: u64 = 514_359_320_727;
const MEMORY: u64 = 160 << 30;
const BOOTSTRAP_SLOT: u64 = 110_591_110;
const CHECKPOINT_SLOT: u64 = 111_022_650;

fn check_bootstrap(bootstrap: &Value, restored: &Value) -> Result<()> {
    let path = Path::new(text(bootstrap, "path")?);
    let (device, inode, length, uid, mode, _, mtime, mtime_ns, ctime, ctime_ns) = identity(path)?;
    ensure!(
        uid == 1000
            && mode & 0o022 == 0
            && bootstrap["device"] == device
            && bootstrap["inode"] == inode
            && bootstrap["size"] == length
            && bootstrap["mtime_ns"].as_i64().map(i128::from)
                == Some(i128::from(mtime) * 1_000_000_000 + i128::from(mtime_ns))
            && bootstrap["ctime_ns"].as_i64().map(i128::from)
                == Some(i128::from(ctime) * 1_000_000_000 + i128::from(ctime_ns))
            && bootstrap["generation"] == 1639314144411280u64
            && bootstrap["generation"] == restored["snapshot_generation"]
            && bootstrap["sha256"] == restored["snapshot_sha256"],
        "epoch 256 staged bootstrap differs from the qualified restore"
    );
    Ok(())
}

pub(super) fn quote() -> Result<FullReplayQuote> {
    let reference = Bound::new(HANDOFF.0, HANDOFF.1);
    let handoff = reference.sealed()?;
    let inputs = binding(&handoff["inputs"])?;
    let source = inputs.sealed()?;
    let profile_ref = binding(&handoff["profile"])?;
    let profile = profile_ref.sealed()?;
    let namespace = binding(&handoff["namespace"])?.sealed()?;
    let guard_plan = binding(&handoff["guard_plan"])?;
    let guard = guard_plan.sealed()?;
    let validation = binding(&handoff["guard_validation"])?.sealed()?;
    // These durable invocation receipts are root-writable. Read them through
    // their digest bindings, which also check ownership and file identity.
    let restore_ref = binding(&source["restore"])?;
    trusted_parents(&restore_ref.path)?;
    let restore = restore_ref.json()?;
    let restored_ref = binding(&restore["native_result"])?;
    trusted_parents(&restored_ref.path)?;
    let restored = restored_ref.json()?;
    let capacity = &handoff["capacity_model"];
    ensure!(
        handoff["schema"] == "foundation-epoch256-full-static-handoff-v1"
            && handoff["epoch"] == EPOCH
            && handoff["admission_issued"] == false
            && handoff["replay_launched"] == false
            && handoff["publication_authorized"] == false
            && source["schema"] == "foundation-epoch256-full-replay-input-envelope-v1"
            && source["epoch"] == EPOCH
            && source["full_replay_admitted"] == false
            && source["publication_authorized"] == false
            && source["capacity_model"] == *capacity
            && source["terminal_checkpoint"]["slot"] == CHECKPOINT_SLOT
            && source["terminal_checkpoint"]["generation"] == 1639566907008841u64
            && capacity["working_tree_cap_bytes"] == CAP
            && capacity["producer_memory_max_bytes"] == MEMORY
            && capacity["receipt_reserve_bytes"] == DISK_RECEIPTS
            && capacity["guard_memory_max_bytes"] == 1u64 << 30
            && capacity["cpus"] == CPUS
            && profile["unit"] == UNIT
            && profile["worker_root"] == ROOT
            && profile["allowed_cpus"] == CPUS
            && profile["inputs"] == json!(inputs)
            && profile["static_guard_plan"] == json!(guard_plan)
            && profile["maximum_memory_bytes"] == MEMORY
            && profile["maximum_root_physical_bytes"] == CAP
            && profile["readonly_bindings"] == source["readonly_bindings"]
            && namespace["profile"] == json!(profile_ref)
            && namespace["host_guard_sees_empty_placeholders"] == true
            && namespace["private_state_writable"] == true
            && namespace["worker_started"] == false
            && guard["unit"] == UNIT
            && guard["worker_root"] == ROOT
            && guard["maximum_root_physical_bytes"] == CAP
            && validation["unit"] == UNIT
            && validation["validated"] == true
            && validation["producer_signaled"] == false
            && validation["plan_sha256"] == guard_plan.sha256
            && restore["schema"] == "foundation-epoch256-native-restore-ram-qualification-v1"
            && restore["epoch"] == EPOCH
            && restore["slot"] == BOOTSTRAP_SLOT
            && restored["slot"] == BOOTSTRAP_SLOT
            && restored["replay_entries_sent"] == 0
            && restored["matched_pinned_accounts_root"] == true
            && restored["worker_shutdown_succeeded"] == true
            && restored["worker_sha256"] == source["worker"]["sha256"],
        "epoch 256 replay, restored checkpoint, or namespace evidence differs"
    );
    binding(&source["node"])?.artifact()?;
    binding(&source["worker"])?.artifact()?;
    binding(&profile["guard"])?.artifact()?;
    binding(&source["manifest"])?.sealed()?;
    let overrides = binding(&source["slot_ranges_override"])?.sealed()?;
    let ranges = overrides["entries"]
        .as_array()
        .context("epoch 256 slot-range overrides")?;
    let binds = source["readonly_bindings"]
        .as_array()
        .context("epoch 256 read-only projections")?;
    ensure!(binds.len() == 4, "epoch 256 projection count changed");
    check_bootstrap(&source["bootstrap"], &restored)?;
    for artifact in ranges.iter().chain(&binds[1..]) {
        Bound::new(text(artifact, "path")?, text(artifact, "sha256")?).artifact()?;
    }
    Ok(FullReplayQuote {
        epoch: EPOCH,
        reference,
        inputs,
        working_disk: CAP,
        producer_memory: MEMORY,
    })
}

/// Charge the remaining writes of the live peers and this run's receipts.
/// Each peer already enforces its own free-space threshold.
pub(super) fn guard_floor(protected_bytes: u64, incumbent_floor: u64) -> Result<u64> {
    protected_bytes
        .checked_sub(incumbent_floor)
        .and_then(|writes| writes.checked_add(DISK_RECEIPTS))
        .context("epoch 256 guard floor exceeds the measured capacity")
}

fn check_previous_run() -> Result<()> {
    let previous=Path::new(ROOT).join("state/destination-e87d3309e8955a50c10dd582a942fdf1f28aee684707a7df42252f420c3d9c42/work/root-cohort-256-256");
    let preflight = "run-2570997-1795766123794412704";
    let roots = fs::read_dir(&previous)?
        .map(|entry| entry.map(|d| d.file_name()))
        .collect::<std::io::Result<Vec<_>>>()?;
    ensure!(
        roots.len() == 1
            && roots[0] == preflight
            && hash(&previous.join(preflight).join("cohort-state.json"))?
                == "5b5db479b167627527ff06662b7aa0180c4770b66b6b9d40d7d919a1d1f5e39f",
        "epoch 256 has an unreconciled run"
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn physical_placement_rejects_a_sibling_owned_by_a_guard() {
        let cores = units::parse_cpu_list(EXCLUSIVE).unwrap();
        let guard = |cpus| json!({"AllowedCPUs": cpus});
        assert!(require_disjoint_cpus(EPOCH, &cores, "guard", &guard("112")).is_err());
        assert!(require_disjoint_cpus(EPOCH, &cores, "guard", &guard("111")).is_ok());
    }

    #[test]
    fn guard_floor_follows_live_writes_and_receipts() {
        let prior_floor = 3_770_104_987_645;
        assert_eq!(guard_floor(0, 0).unwrap(), DISK_RECEIPTS);
        assert_eq!(
            guard_floor(prior_floor, prior_floor).unwrap(),
            DISK_RECEIPTS
        );
        assert_eq!(
            guard_floor(prior_floor + 71, prior_floor).unwrap(),
            DISK_RECEIPTS + 71
        );
        assert!(guard_floor(1, 2).is_err());
        assert!(guard_floor(u64::MAX, 0).is_err());
    }
}
