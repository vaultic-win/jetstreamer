//! The guarded ext4 retry of the retained epoch 264 checkpoint interval.
use super::*;

pub(super) const FLAG: &str = "--checkpoint264-114079612-retained-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-264-114079612-retained-disk-v1.service";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-264-114079612-retained-disk-v1";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon264-114079612-retained-disk-v1";
pub(super) const GUARD: &str = "horizon-264-114079612-retained-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch264-114079612-retained-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly264-114079612-disk-terminal";
pub(super) const KIND: &str = "epoch264-private-114079612-disk-window";
pub(super) const FIRST: u64 = 114_058_311;
pub(super) const LAST: u64 = 114_079_612;
pub(super) const CPUS: &str = "56-57,59-60";
pub(super) const ALL_CPUS: &str = "46-47,56-57,59-60";
pub(super) const EXCLUSIVE: &str = "46-47,56-57,59-60,110-111,120-121,123-124";
pub(super) const TREE: u64 = 424 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const RECEIPTS: u64 = 128 << 20;
pub(super) const MEMORY: u64 = 144 << 30;
pub(super) const STARTUP_MEMORY: u64 = 512 << 20;
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch264-114079612-disk-roster-v1";
pub(super) const PROFILE_SHA: &str =
    "8b7a75a527e6b7387491be67e58e2fe5256f02595ce6ab4ac04c69bf297b7ea3";
pub(super) const PREFLIGHT_SHA: &str =
    "bfcccaf9ed06d82135dbf30746ba3cd8d8d3be40d0fbee1b2478fb48699939fd";
const FIXTURE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon264-114079612-retained-disk-preparation-v1-fixture/verified-drain.json",
    "2a1f0b4ae0245ee2345fb3b317bfdef7f46ef3b005e7ce3cc5ca842ca8fb43cd",
);
const FIXTURE_PID1: (&str, &str) = (
    "/var/lib/jetstreamer/horizon264-114079612-retained-disk-preparation-v1-fixture/pid1-drain-proof.json",
    "d393bcf6e57ee73d56fa4a7e3527dfae5cae07601b7e0744582f868929b0befc",
);

pub(super) fn preflight() -> Result<Bound> {
    let profile_ref = focused::RETAINED_DISK_264.profile();
    let profile = profile_ref.sealed()?;
    let reference = Bound::new(Path::new(STATE).join("preflight.json"), PREFLIGHT_SHA);
    let ready = reference.sealed()?;
    let fixture_ref = Bound::new(FIXTURE.0, FIXTURE.1);
    let fixture = fixture_ref.sealed()?;
    let pid1_ref = Bound::new(FIXTURE_PID1.0, FIXTURE_PID1.1);
    let pid1 = pid1_ref.sealed()?;
    let observed = binding(&fixture["stdout"])?.sealed()?;
    ensure!(
        profile["schema"] == "foundation-epoch264-114079612-disk-runtime-profile-v1"
            && profile["unit"] == UNIT
            && profile["run_root"] == ROOT
            && profile["first_slot"] == FIRST
            && profile["last_slot"] == LAST
            && profile["bootstrap_slot"] == FIRST - 1
            && profile["expected_positions"] == LAST - FIRST + 1
            && profile["expected_poh_blocks"] == 20_000
            && profile["disk_bytes_whole_tree"] == TREE
            && profile["filesystem_guard_sampling_allowance_bytes"] == SAMPLING
            && profile["disk_bytes_evidence"] == RECEIPTS
            && profile["placement_home_bytes"] == TREE + SAMPLING + RECEIPTS
            && profile["producer_ram_bytes"] == MEMORY
            && profile["startup_controller_ram_bytes"] == STARTUP_MEMORY
            && profile["guard_ram_bytes"] == 1 << 30
            && profile["terminal_ram_bytes"] == 2 << 30
            && profile["guard_cpu"] == 46
            && profile["terminal_cpu"] == 47
            && profile["tmpfs_bytes"] == 0
            && profile["swap_bytes"] == 0
            && profile["retained_input_bytes_to_transfer"] == 0
            && profile["kernel_tree_quota"] == false
            && profile["production_admitted"] == false
            && profile["publication_authorized"] == false
            && profile["exact_disk_namespace_fixture"] == json!(fixture_ref)
            && profile["fixture_pid1_drain"] == json!(pid1_ref)
            && profile["guard"]["path"] == disk230::GUARD_IMAGE
            && ready["schema"] == "foundation-epoch264-114079612-disk-preflight-v1"
            && ready["profile"] == json!(profile_ref)
            && ready["exact_disk_namespace_fixture"] == json!(fixture_ref)
            && ready["fixture_pid1_drain"] == json!(pid1_ref)
            && ready["first_slot"] == FIRST
            && ready["last_slot"] == LAST
            && ready["bootstrapped_from"] == profile["bootstrap_custody"]
            && ready["native_mount_and_cli_preflight_passed"] == true
            && ready["worker_started"] == false
            && ready["production_admitted"] == false
            && ready["publication_authorized"] == false
            && pid1["verified_drain"] == json!(fixture_ref)
            && fixture["fixture_drained"] == true
            && fixture["worker_started"] == false
            && fixture["namespace_preflight_passed"] == true
            && observed["scratch_fstype"] == "ext4"
            && observed["tmpfs_bytes"] == 0
            && observed["scratch_device"] == profile["filesystem_device"]
            && observed["worker_started"] == false
            && observed["node_exit"] == 1
            && observed["fixture_invocation"] == fixture["producer"]["InvocationID"]
            && ready["fixture_inputs"] == observed["bindings"],
        "epoch 264 disk fixture, exact profile or retained lineage differs"
    );
    for key in ["node", "worker", "guard"] {
        binding(&profile[key])?.artifact()?;
    }
    binding(&profile["checkpoint_names"])?.bytes(true)?;
    binding(&profile["slot_ranges_manifest"])?.bytes(true)?;
    binding(&profile["bootstrap_custody"])?.sealed()?;
    let rows = profile["readonly_bindings"]
        .as_array()
        .context("264 disk held inputs")?;
    let mounts = observed["bindings"]
        .as_array()
        .context("264 disk mount proof")?;
    ensure!(
        rows.len() == 7 && mounts.len() == 7,
        "epoch 264 disk input count differs"
    );
    let fixture_scope = binding(&fixture["fixture_scope"])?.sealed()?;
    let fixture_root = Path::new(text(&fixture_scope["workerless_preflight"], "fixture")?);
    for (row, mount) in rows.iter().zip(mounts) {
        let (device, inode, size) = disk230::held_input(row)?;
        for field in ["device", "inode", "size", "ctime_ns", "mtime_ns"] {
            ensure!(
                row[field] == mount["identity"][field],
                "epoch 264 fixture identity changed"
            );
        }
        let destination = Path::new(text(row, "destination")?).strip_prefix(ROOT)?;
        ensure!(
            mount["destination"] == json!(fixture_root.join(destination))
                && num(&mount["identity"], "device")? == device
                && num(&mount["identity"], "inode")? == inode
                && num(&mount["identity"], "size")? == size,
            "epoch 264 fixture projection changed"
        );
    }
    Ok(reference)
}

pub(super) fn require_turnover(n: &mut Native) -> Result<Bound> {
    let root = Path::new(disk230::STATE);
    let launch_path = root.join("cadence-registration.json");
    let launch_ref = Bound::new(&launch_path, hash(&launch_path)?);
    let launch = launch_ref.sealed()?;
    let invocation = text(&launch, "invocation_id")?;
    let terminal = focused::first_hourly_drained(
        n,
        focused::first_hourly(disk230::UNIT).context("missing disk 230 scope")?,
        &json!({
            "phase":"diagnostic-qualification", "ordinary_replay_claim":false,
            "launch_receipt_sha256":launch_ref.sha256,
            "producer":{"InvocationID":invocation,"MainPID":num(&launch,"main_pid")?.to_string()},
        }),
    )?;
    ensure!(
        terminal.sealed()?["state"] == "checkpoint-verified",
        "epoch 264 requires the exact epoch 230 clean terminal and guard drain"
    );
    Ok(terminal)
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    disk230::live_ext4(
        n,
        &focused::RETAINED_DISK_264,
        preflight()?,
        SAMPLING,
        STARTUP_MEMORY,
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn ext4_turnover_preserves_the_230_overlap_and_296_verifier() -> Result<()> {
        let cores = units::parse_cpu_list(EXCLUSIVE)?;
        assert!(cores.is_disjoint(&units::parse_cpu_list("26-27,90-91,18-21,82-85")?));
        assert!(!cores.is_disjoint(&units::parse_cpu_list(disk230::EXCLUSIVE)?));
        assert_eq!(cores.len(), 12);
        assert_eq!(TREE + SAMPLING + RECEIPTS, 466_138_169_344);
        assert_eq!(MEMORY + (3 << 30) + STARTUP_MEMORY, 158_376_919_040);
        Ok(())
    }
}
