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
    validate_preflight(&focused::RETAINED_DISK_264, 20_000, FIXTURE, FIXTURE_PID1)
}

pub(super) mod successor {
    use super::*;

    pub(in crate::native262::foundation_roster) const FLAG: &str = "--checkpoint264-114086812-retained-disk-quote";
    pub(in crate::native262::foundation_roster) const UNIT: &str = "horizon-qualify-264-114086812-retained-disk-v1.service";
    pub(in crate::native262::foundation_roster) const GUARD: &str = "horizon-264-114086812-retained-disk-protective-v1";
    pub(in crate::native262::foundation_roster) const ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-264-114086812-retained-disk-v1";
    pub(in crate::native262::foundation_roster) const STATE: &str = "/var/lib/jetstreamer/horizon264-114086812-retained-disk-v1";
    pub(in crate::native262::foundation_roster) const FIRST: u64 = 114_079_613;
    pub(in crate::native262::foundation_roster) const LAST: u64 = 114_086_812;
    pub(in crate::native262::foundation_roster) const TERMINAL: &str = "epoch264-114086812-retained-disk-terminal-v1.service";
    pub(in crate::native262::foundation_roster) const MONITOR: &str = "monitor-hourly264-114086812-disk-terminal";
    pub(in crate::native262::foundation_roster) const ROSTER_SCHEMA: &str = "foundation-epoch264-114086812-disk-roster-v1";
    pub(in crate::native262::foundation_roster) const PROFILE_SHA: &str =
        match option_env!("JETSTREAMER_EPOCH264_114086812_DISK_PROFILE_SHA256") { Some(sha) => sha, None => "" };
    pub(in crate::native262::foundation_roster) const PREFLIGHT_SHA: &str =
        match option_env!("JETSTREAMER_EPOCH264_114086812_DISK_PREFLIGHT_SHA256") { Some(sha) => sha, None => "" };

    pub(in crate::native262::foundation_roster) fn preflight() -> Result<Bound> {
        let scope = &focused::RETAINED_DISK_264_SUCCESSOR;
        let profile = scope.profile().sealed()?;
        let fixture_ref = binding(&profile["exact_disk_namespace_fixture"])?;
        let pid1_ref = binding(&profile["fixture_pid1_drain"])?;
        let fixture_path = "/var/lib/jetstreamer/horizon264-114086812-retained-disk-preparation-v1-fixture";
        ensure!(
            fixture_ref.path == Path::new(fixture_path).join("verified-drain.json")
                && pid1_ref.path == Path::new(fixture_path).join("pid1-drain-proof.json"),
            "epoch 264 successor fixture paths changed"
        );
        let terminal_ref = binding(&profile["predecessor_terminal"])?;
        let poh = binding(&profile["predecessor_poh_drain"])?.sealed()?;
        let terminal = terminal_ref.sealed()?;
        let source = binding(&profile["prepared_source"])?.sealed()?;
        let intake = binding(&profile["bootstrap_custody"])?.sealed()?;
        ensure!(
            terminal_ref.path == Path::new(super::STATE).join("terminal.json")
                && terminal["unit"] == super::UNIT && terminal["state"] == "checkpoint-verified"
                && terminal["last_slot"] == FIRST - 1 && terminal["producer_drained"] == true
                && terminal["guard_drained"] == true && terminal["publication_authorized"] == false
                && poh["terminal"] == json!(terminal_ref) && poh["publication_authorized"] == false
                && source["verified_predecessor"]["terminal"] == json!(terminal_ref)
                && source["verified_predecessor"]["poh"] == profile["predecessor_poh_drain"]
                && source["source"] == profile["source"]
                && intake["source"] == profile["prepared_source"]
                && intake["bootstrap_slot"] == FIRST - 1
                && intake["copy_drained"] == true && intake["whole_file_sha256_verified_by_restore"] == true
                && intake["publication_authorized"] == false,
            "epoch 264 successor lacks its verified drained predecessor or exact bootstrap"
        );
        validate_preflight(scope, 6_700, (fixture_ref.path.to_str().context("fixture path")?, &fixture_ref.sha256),
            (pid1_ref.path.to_str().context("fixture PID 1 path")?, &pid1_ref.sha256))
    }

    pub(in crate::native262::foundation_roster) fn live(n: &mut Native) -> Result<LiveReplay> {
        disk230::live_ext4(n, &focused::RETAINED_DISK_264_SUCCESSOR, preflight()?, SAMPLING, STARTUP_MEMORY)
    }
}

fn validate_preflight(
    scope: &focused::Focused,
    expected_blocks: u64,
    fixture: (&str, &str),
    pid1: (&str, &str),
) -> Result<Bound> {
    let profile_ref = scope.profile();
    let profile = profile_ref.sealed()?;
    let reference = Bound::new(Path::new(scope.state).join("preflight.json"), scope.preflight_sha);
    let ready = reference.sealed()?;
    let fixture_ref = Bound::new(fixture.0, fixture.1);
    let fixture = fixture_ref.sealed()?;
    let pid1_ref = Bound::new(pid1.0, pid1.1);
    let pid1 = pid1_ref.sealed()?;
    let observed = binding(&fixture["stdout"])?.sealed()?;
    ensure!(
        profile["schema"] == format!("foundation-epoch264-{}-disk-runtime-profile-v1", scope.last)
            && profile["unit"] == scope.unit
            && profile["run_root"] == scope.root
            && profile["first_slot"] == scope.first
            && profile["last_slot"] == scope.last
            && profile["bootstrap_slot"] == scope.first - 1
            && profile["expected_positions"] == scope.last - scope.first + 1
            && profile["expected_poh_blocks"] == expected_blocks
            && profile["disk_bytes_whole_tree"] == TREE
            && profile["filesystem_guard_sampling_allowance_bytes"] == SAMPLING
            && profile["disk_bytes_evidence"] == RECEIPTS
            && profile["placement_home_bytes"] == TREE + SAMPLING + RECEIPTS
            && profile["producer_ram_bytes"] == MEMORY
            && profile["startup_controller_ram_bytes"] == STARTUP_MEMORY
            && profile["guard_ram_bytes"] == 1 << 30
            && profile["terminal_ram_bytes"] == 2u64 << 30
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
            && ready["schema"] == scope.preflight_schema
            && ready["profile"] == json!(profile_ref)
            && ready["exact_disk_namespace_fixture"] == json!(fixture_ref)
            && ready["fixture_pid1_drain"] == json!(pid1_ref)
            && ready["first_slot"] == scope.first
            && ready["last_slot"] == scope.last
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
        let destination = Path::new(text(row, "destination")?).strip_prefix(scope.root)?;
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

const RECOVERED_230: (&str, &str) = (
    "/var/lib/jetstreamer/horizon230-99633916-disk-production-v1/terminal-manifest-recovery.json",
    "8376fa37524f8eb6719d381d0559010757dcd5c2d547e04580f65c28470f4dcb",
);
const RELEASE_296: (&str, &str) = (
    "/var/lib/jetstreamer/horizon296-post-assembly-prefix-release-v1/release.json",
    "52d4580f101343134fd02f068b9f7e4b77b725e4021aa4666179701256ec23d4",
);
const HOLDER_296: &str = "foundation-296-retained-prefix-restore-v2.service";
const MOUNT_296: &str = "/run/foundation-296-retained-prefix-v2";

fn recovered_predecessor(original_ref: &Bound, original: &Value, recovered: &Value) -> bool {
    original["state"] == "failed-needs-repair"
        && original["private_output"].is_null()
        && recovered["state"] == "checkpoint-verified"
        && recovered["failure"].is_null()
        && recovered["supersedes_terminal"] == json!(original_ref)
        && [
            "launch",
            "pid1_exit",
            "producer",
            "guard",
            "timer",
            "invocation_id",
            "unit",
            "last_slot",
            "producer_drained",
            "guard_drained",
            "publication_authorized",
        ]
        .iter()
        .all(|key| original[*key] == recovered[*key])
        && recovered["producer"]["Result"] == "success"
        && recovered["producer"]["ExecMainStatus"] == "0"
        && recovered["producer_drained"] == true
        && recovered["guard_drained"] == true
        && recovered["publication_authorized"] == false
        && recovered["private_output"]["native_manifest_complete_verified"] == true
        && recovered["private_output"]["terminal_checkpoint"]["slot"] == 99_633_916
}

pub(super) fn require_turnover(n: &mut Native) -> Result<(Bound, Bound)> {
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
    let controller = n.show_fields(
        disk230::CONTROLLER,
        "ActiveState,MainPID,ControlPID,ControlGroup,Job",
    )?;
    ensure!(
        matches!(
            controller["ActiveState"].as_str(),
            Some("inactive" | "failed")
        ) && controller["MainPID"] == "0"
            && controller["ControlPID"] == "0"
            && controller["ControlGroup"] == ""
            && controller["Job"] == ""
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(disk230::CONTROLLER)
                .try_exists()?,
        "epoch 264 requires the epoch 230 startup controller drain"
    );
    let original = terminal.sealed()?;
    let checkpoint = if original["state"] == "checkpoint-verified" {
        terminal
    } else {
        let recovered = Bound::new(RECOVERED_230.0, RECOVERED_230.1);
        ensure!(
            recovered_predecessor(&terminal, &original, &recovered.sealed()?),
            "epoch 264 requires the exact recovered epoch 230 checkpoint and original guard drain"
        );
        recovered
    };
    let release = Bound::new(RELEASE_296.0, RELEASE_296.1);
    let closed = release.sealed()?;
    let holder = n.show_fields(
        HOLDER_296,
        "ActiveState,MainPID,ControlPID,ControlGroup,Job",
    )?;
    ensure!(
        closed["private_tmpfs_absent"] == true
            && closed["holder_memory_reservation_released"] == 144u64 << 30
            && closed["publication_authorized"] == false
            && closed["remote_mutations"] == false
            && holder
                == json!({"ActiveState":"inactive","MainPID":"0","ControlPID":"0","ControlGroup":"","Job":""})
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(HOLDER_296)
                .try_exists()?
            && !fs::read_to_string("/proc/self/mountinfo")?
                .lines()
                .any(|line| line.split_whitespace().nth(4) == Some(MOUNT_296)),
        "epoch 264 requires the measured epoch 296 prefix holder drain"
    );
    Ok((checkpoint, release))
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
    #[ignore = "requires the sealed Foundation successor fixture"]
    fn recorded_264_successor_fixture_passes_preflight() {
        successor::preflight().expect("the exact successor fixture and predecessor must pass native admission checks");
    }

    #[test]
    #[ignore = "requires the sealed Foundation production fixture"]
    fn recorded_264_fixture_passes_preflight() {
        preflight().expect("the exact staged ext4 fixture must pass native admission checks");
    }

    #[test]
    fn recovered_230_terminal_must_match_the_original_drained_invocation() {
        let original_ref = Bound::new("/terminal.json", "a".repeat(64));
        let original = json!({
            "state": "failed-needs-repair",
            "launch": {"path": "/launch.json"},
            "pid1_exit": {"path": "/pid1-exit.json"},
            "producer": {"Result": "success", "ExecMainStatus": "0"},
            "guard": {"ActiveState": "inactive"},
            "timer": {"ActiveState": "inactive"},
            "invocation_id": "original",
            "unit": disk230::UNIT,
            "last_slot": 99_633_916,
            "producer_drained": true,
            "guard_drained": true,
            "publication_authorized": false,
        });
        let mut recovered = original.clone();
        recovered["state"] = json!("checkpoint-verified");
        recovered["supersedes_terminal"] = json!(original_ref);
        recovered["private_output"] = json!({
            "native_manifest_complete_verified": true,
            "terminal_checkpoint": {"slot": 99_633_916},
        });
        assert!(recovered_predecessor(&original_ref, &original, &recovered));

        for (field, replacement) in [
            ("pid1_exit", json!({"path": "/foreign-exit.json"})),
            ("invocation_id", json!("replacement")),
            ("guard_drained", json!(false)),
            (
                "supersedes_terminal",
                json!({"path": "/foreign-terminal.json"}),
            ),
        ] {
            let mut changed = recovered.clone();
            changed[field] = replacement;
            assert!(
                !recovered_predecessor(&original_ref, &original, &changed),
                "{field}"
            );
        }
    }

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
