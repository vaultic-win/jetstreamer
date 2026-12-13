//! Exact ext4 storage and native resource bindings for the private epoch 230 interval.
use super::*;

pub(super) const FLAG: &str = "--retained230-99633916-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-230-retained-99633916-disk-v1.service";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-230-retained-99633916-split-v1";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon230-99633916-disk-production-v1";
pub(super) const GUARD: &str = "horizon-230-retained-99633916-disk-protective-v1";
pub(super) const GUARD_IMAGE: &str =
    "/var/lib/jetstreamer/horizon229-98947168-scratch96-guard-v1/guard";
pub(super) const CONTROLLER: &str = "qa-230-retained-99633916-disk-controller-v1.service";
pub(super) const CONTROLLER_CPUS: &str = "63";
pub(super) const CONTROLLER_MEMORY: u64 = 512 << 20;
pub(super) const TERMINAL: &str = "epoch230-retained-99633916-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly230-99633916-disk-terminal";
pub(super) const KIND: &str = "epoch230-private-retained-99633916-disk-window";
pub(super) const FIRST: u64 = 99_603_084;
pub(super) const LAST: u64 = 99_633_916;
pub(super) const PRODUCER_CPUS: &str = "26-27,56-57,59-62";
pub(super) const ALL_CPUS: &str = "26-27,46-47,56-57,59-63";
pub(super) const EXCLUSIVE: &str = "26-27,46-47,56-57,59-63,90-91,110-111,120-121,123-127";
pub(super) const TREE: u64 = 464 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const RECEIPTS: u64 = 128 << 20;
pub(super) const PRODUCER_MEMORY: u64 = 128 << 30;
pub(super) const TERMINAL_MEMORY: u64 = 2 << 30;
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch230-99633916-disk-roster-v1";
pub(super) const PROFILE: &str =
    "/var/lib/jetstreamer/horizon230-99633916-disk-preparation-v1/runtime-profile.json";
pub(super) const PROFILE_SHA: &str =
    "73d67a29327c050bb1f98d06af6e62dcf2300c4d8985167c7a15d67b18d24b93";
pub(super) const PREFLIGHT: &str =
    "/var/lib/jetstreamer/horizon230-99633916-disk-exact-namespace-fixture-v1/verified-drain.json";
pub(super) const PREFLIGHT_SHA: &str =
    "9439ebcb05ad9edd31c57223d14e2e273bf796dc483c0b9c9f4f236e6d73d6d0";
const DEVICE: u64 = 66305;

pub(super) fn worker_floor(protected: u64, incumbent_floor: u64) -> Result<u64> {
    protected
        .checked_sub(incumbent_floor)
        .and_then(|growth| growth.checked_add(RECEIPTS))
        .context("epoch 230 disk guard floor overflow")
}

pub(super) fn held_input(input: &Value) -> Result<(u64, u64, u64)> {
    held_input_on_device(input, DEVICE)
}

pub(super) fn held_input_on_device(input: &Value, device: u64) -> Result<(u64, u64, u64)> {
    let path = Path::new(text(input, "path")?);
    let meta = fs::symlink_metadata(path)?;
    let nanos = |seconds: i64, remainder: i64| seconds as i128 * 1_000_000_000 + remainder as i128;
    ensure!(
        path.canonicalize()? == path
            && meta.is_file()
            && meta.dev() == device
            && meta.dev() == num(input, "device")?
            && meta.ino() == num(input, "inode")?
            && meta.len() == num(input, "size")?
            && nanos(meta.ctime(), meta.ctime_nsec()) == i128::from(num(input, "ctime_ns")?)
            && nanos(meta.mtime(), meta.mtime_nsec()) == i128::from(num(input, "mtime_ns")?),
        "epoch 230 retained source identity changed at {}",
        path.display()
    );
    Ok((meta.dev(), meta.ino(), meta.len()))
}

pub(super) fn preflight() -> Result<Bound> {
    let reference = Bound::new(PREFLIGHT, PREFLIGHT_SHA);
    let probe = reference.sealed()?;
    let profile = Bound::new(PROFILE, PROFILE_SHA).sealed()?;
    let trial = binding(&profile["trial"])?;
    let _ = trial.sealed()?;
    let tiny = binding(&profile["whole_tree_guard_fixture"])?.sealed()?;
    let source = binding(&profile["source_readback"])?.sealed()?;
    let guard = binding(&profile["guard"])?;
    ensure!(
        guard.path == Path::new(GUARD_IMAGE) && profile["guard"] == profile["guard_binary"],
        "epoch 230 disk guard image differs"
    );
    guard.artifact()?;
    let node = binding(&profile["node"])?;
    let worker = binding(&profile["worker"])?;
    node.artifact()?;
    worker.artifact()?;
    let row = &probe["observed"];
    let capability = &row["capability"];
    ensure!(
        profile["schema"] == "foundation-epoch230-99633916-disk-runtime-profile-v1"
            && profile["epoch"] == 230
            && profile["unit"] == UNIT
            && profile["run_root"] == ROOT
            && profile["slots"] == json!([FIRST, LAST])
            && profile["argv"][0] == json!(node.path)
            && profile["first_slot"] == FIRST
            && profile["last_slot"] == LAST
            && profile["disk_bytes_whole_tree"] == TREE
            && profile["disk_bytes_evidence"] == RECEIPTS
            && profile["filesystem_guard_sampling_allowance_bytes"] == SAMPLING
            && profile["placement_home_bytes"] == TREE + SAMPLING + RECEIPTS
            && profile["producer_ram_bytes"] == PRODUCER_MEMORY
            && profile["guard_ram_bytes"] == 1_u64 << 30
            && profile["terminal_ram_bytes"] == TERMINAL_MEMORY
            && profile["controller_ram_bytes"] == CONTROLLER_MEMORY
            && profile["guard_cpu"] == 46
            && profile["terminal_cpu"] == 47
            && profile["controller_cpu"] == 63
            && profile["swap_bytes"] == 0
            && profile["tmpfs_bytes"] == 0
            && profile["retained_input_bytes_to_transfer"] == 0
            && profile["properties"]["AllowedCPUs"] == PRODUCER_CPUS
            && profile["exact_disk_namespace_fixture"] == json!(reference)
            && profile["production_admitted"] == false
            && profile["publication_authorized"] == false
            && tiny["fixture_drained"] == true
            && tiny["historical_worker_started"] == false
            && tiny["scratch_fstype"] == "ext4"
            && tiny["root_device"] == DEVICE
            && tiny["unlinked_open_file_probe"]["included_in_tree_sample"] == false
            && source["positions"] == LAST - FIRST + 1
            && source["blocks"] == 28_800
            && source["bootstrap_payload_transfer_bytes"] == 0
            && source["source"] == profile["source"]
            && source["publication_authorized"] == false
            && probe["namespace_drained"] == true
            && probe["worker_spawned"] == false
            && probe["replay_admitted"] == false
            && probe["publication_authorized"] == false
            && row["scratch_fstype"] == "ext4"
            && row["scratch_device"] == DEVICE
            && row["scratch_tmpfs_noswap"] == false
            && row["exit"] == 0
            && capability["bootstrap_slot"] == FIRST - 1
            && capability["terminal_slot"] == LAST
            && capability["output_slot_start"] == FIRST
            && capability["worker_sha256"] == worker.sha256
            && capability["run_root"] == ROOT
            && capability["worker_spawned"] == false,
        "epoch 230 disk profile, isolated fixtures or retained lineage differ"
    );
    let inputs = profile["readonly_bindings"]
        .as_array()
        .context("epoch 230 retained inputs")?;
    let observed = row["binds"]
        .as_array()
        .context("epoch 230 fixture mount identities")?;
    ensure!(
        inputs.len() == 5 && observed.len() == inputs.len(),
        "epoch 230 mount count differs"
    );
    for (input, proof) in inputs.iter().zip(observed) {
        let (dev, inode, len) = held_input(input)?;
        ensure!(
            proof == &format!("{dev}:{inode}:{len}"),
            "fixture projection identity differs"
        );
    }
    let custody = binding(&profile["bootstrap_custody"])?;
    custody.sealed()?;
    Ok(reference)
}

pub(super) fn active_controller(n: &mut Native) -> Result<Option<Value>> {
    let owner = n.show_fields(CONTROLLER, OWNER_FIELDS)?;
    if matches!(owner["ActiveState"].as_str(), Some("inactive" | "failed")) {
        ensure!(
            owner["MainPID"] == "0" && owner["ControlGroup"] == "" && owner["Job"] == "",
            "epoch 230 disk controller still owns execution"
        );
        return Ok(None);
    }
    let path = Path::new(STATE).join("controller-launch.json");
    let receipt = Bound::new(&path, hash(&path)?).sealed()?;
    let profile = Bound::new(PROFILE, PROFILE_SHA);
    ensure!(
        receipt["schema"] == "foundation-epoch230-99633916-disk-controller-launch-v1"
            && receipt["profile"] == json!(profile)
            && receipt["publication_authorized"] == false
            && owner["AllowedCPUs"] == CONTROLLER_CPUS
            && owner["MemorySwapMax"] == "0",
        "epoch 230 disk supervisor differs from its admitted scope"
    );
    live::same_owner(&receipt["owner"], &owner)?;
    live::finite_owner(
        &owner,
        CONTROLLER,
        text(&owner, "InvocationID")?,
        CONTROLLER_MEMORY,
    )?;
    Ok(Some(owner))
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    live_ext4(
        n,
        &focused::RETAINED_DISK_230,
        preflight()?,
        SAMPLING,
        CONTROLLER_MEMORY,
    )
}

pub(super) mod stock {
    use super::*;

    pub(in crate::native262::foundation_roster) const FLAG: &str = "--stock230-99641735-disk-quote";
    pub(in crate::native262::foundation_roster) const UNIT: &str = "horizon-qualify-230-99641735-stock-disk-v1.service";
    pub(in crate::native262::foundation_roster) const GUARD: &str = "horizon-230-99641735-stock-disk-protective-v1";
    pub(in crate::native262::foundation_roster) const TERMINAL: &str = "epoch230-99641735-stock-disk-terminal-v1.service";
    pub(in crate::native262::foundation_roster) const MONITOR: &str = "monitor-hourly230-99641735-stock-disk-terminal";
    pub(in crate::native262::foundation_roster) const ROOT: &str = "/home/ubuntu/.jetstreamer-private/qualification-230-99641735-stock-v1";
    pub(in crate::native262::foundation_roster) const STATE: &str = "/var/lib/jetstreamer/horizon230-99641735-stock-disk-v1";
    pub(in crate::native262::foundation_roster) const KIND: &str = "epoch230-private-99641735-stock-disk-window";
    pub(in crate::native262::foundation_roster) const FIRST: u64 = 99_633_917;
    pub(in crate::native262::foundation_roster) const LAST: u64 = 99_641_735;
    pub(in crate::native262::foundation_roster) const CPUS: &str = "16-21";
    pub(in crate::native262::foundation_roster) const ALL_CPUS: &str = "16-23";
    pub(in crate::native262::foundation_roster) const EXCLUSIVE: &str = "16-23,80-87";
    pub(in crate::native262::foundation_roster) const RAM: u64 = 144 << 30;
    pub(in crate::native262::foundation_roster) const ROSTER_SCHEMA: &str = "foundation-epoch230-99641735-stock-disk-roster-v1";
    pub(in crate::native262::foundation_roster) const PROFILE_SHA: &str =
        "4b2d1e7b51ce2cf71754c3f361f847ae2cded4b884c8b90836126dd0b70f8446";
    pub(in crate::native262::foundation_roster) const PREFLIGHT_SHA: &str =
        "7d3005a8f2316c21cae6c0c212cd694bbf18915a4290ed5b6f9e263578486c27";

    pub(in crate::native262::foundation_roster) fn preflight() -> Result<Bound> {
        let scope = &focused::STOCK_DISK_230;
        let profile_ref = scope.profile();
        let profile = profile_ref.sealed()?;
        let proof_ref = Bound::new(Path::new(STATE).join("preflight.json"), PREFLIGHT_SHA);
        let proof = proof_ref.sealed()?;
        let fixture = binding(&profile["exact_disk_namespace_fixture"])?.sealed()?;
        let bank = binding(&profile["bootstrap_bank_witness"])?.sealed()?;
        let source = binding(&profile["prepared_source"])?.sealed()?;
        let custody = binding(&profile["bootstrap_custody"])?.sealed()?;
        let terminal = binding(&profile["predecessor_terminal"])?.sealed()?;
        let poh = binding(&profile["predecessor_poh_drain"])?.sealed()?;
        let overlap = binding(&profile["predecessor_overlap"])?.sealed()?;
        ensure!(
            proof["schema"] == scope.preflight_schema
                && proof["profile"] == json!(profile_ref)
                && proof["native_mount_and_cli_preflight_passed"] == true
                && proof["worker_started"] == false
                && proof["bootstrapped_from"] == profile["bootstrap_custody"]
                && proof["restored_bank"] == profile["bootstrap_bank_witness"]
                && proof["exact_disk_namespace_fixture"] == profile["exact_disk_namespace_fixture"]
                && fixture["fixture_drained"] == true && fixture["worker_started"] == false
                && profile["schema"] == "foundation-epoch230-99641735-stock-disk-runtime-profile-v1"
                && profile["unit"] == UNIT && profile["run_root"] == ROOT
                && profile["slots"] == json!([FIRST, LAST])
                && profile["expected_positions"] == LAST - FIRST + 1
                && profile["expected_poh_blocks"] == 7_400
                && profile["properties"]["AllowedCPUs"] == CPUS
                && profile["producer_ram_bytes"] == RAM
                && profile["guard_cpu"] == 22 && profile["terminal_cpu"] == 23
                && profile["guard_ram_bytes"] == 1_u64 << 30
                && profile["terminal_ram_bytes"] == TERMINAL_MEMORY
                && profile["startup_controller_ram_bytes"] == CONTROLLER_MEMORY
                && profile["disk_bytes_whole_tree"] == TREE
                && profile["filesystem_guard_sampling_allowance_bytes"] == SAMPLING
                && profile["placement_home_bytes"] == TREE + SAMPLING + RECEIPTS
                && profile["scratch_fstype"] == "ext4"
                && profile["tmpfs_bytes"] == 0 && profile["swap_bytes"] == 0
                && profile["production_admitted"] == false && proof["production_admitted"] == false
                && bank["consensus_match"] == true && bank["result"]["replay_entries_processed"] == 0
                && bank["producer_drained"] == true && bank["guard_drained"] == true
                && bank["result"]["checkpoint"]["next_write_version"] == profile["expected_restored_write_cursor"]
                && bank["result"]["reference"] == source["bootstrap_checkpoint"]
                && bank["result"]["reference"]["next_write_version"] == profile["retained_predecessor_write_cursor"]
                && source["terminal"] == profile["predecessor_terminal"]
                && source["verified_drain"] == profile["predecessor_poh_drain"]
                && source["strict_overlap_drain"] == profile["predecessor_overlap"]
                && terminal["state"] == "checkpoint-verified" && terminal["last_slot"] == FIRST - 1
                && terminal["producer_drained"] == true && terminal["guard_drained"] == true
                && ["copy_drained", "whole_file_sha256_verified_by_restore"].iter().all(|key| custody[key] == true)
                && custody["source"] == profile["prepared_source"]
                && [profile.clone(), proof.clone(), bank, fixture, source, custody, terminal, poh, overlap]
                    .iter().all(|value| value["publication_authorized"] == false),
            "epoch 230 stock preflight does not bind the exact drained Bank and input lineage"
        );
        for field in ["node", "worker", "guard"] {
            binding(&profile[field])?.artifact()?;
        }
        let inputs = profile["readonly_bindings"].as_array().context("epoch 230 stock mounts")?;
        let observed = proof["fixture_inputs"].as_array().context("epoch 230 stock fixture mounts")?;
        ensure!(inputs.len() == 4 && inputs.len() == observed.len(), "stock input census changed");
        for (input, observed) in inputs.iter().zip(observed) {
            held_input(input)?;
            for field in ["device", "inode", "size", "ctime_ns", "mtime_ns"] {
                ensure!(input[field] == observed["identity"][field], "stock mount identity changed");
            }
        }
        Ok(proof_ref)
    }

    pub(in crate::native262::foundation_roster) fn live(n: &mut Native) -> Result<LiveReplay> {
        live_ext4(n, &focused::STOCK_DISK_230, preflight()?, SAMPLING, CONTROLLER_MEMORY)
    }
}

pub(super) fn ext4_receipt_schemas(scope: &focused::Focused) -> (String, String) {
    if scope.unit == disk266::recorder::UNIT {
        (disk266::recorder::ADMISSION_SCHEMA.to_owned(), disk266::recorder::RELEASE_SCHEMA.to_owned())
    } else if scope.unit == recorder266_115127248::UNIT {
        (recorder266_115127248::ADMISSION_SCHEMA.to_owned(), recorder266_115127248::RELEASE_SCHEMA.to_owned())
    } else if scope.unit == recorder266_115133733::UNIT {
        (recorder266_115133733::ADMISSION_SCHEMA.to_owned(), recorder266_115133733::RELEASE_SCHEMA.to_owned())
    } else if scope.unit == retained266_115155416::UNIT {
        (retained266_115155416::ADMISSION_SCHEMA.to_owned(), retained266_115155416::RELEASE_SCHEMA.to_owned())
    } else if scope.unit == retained266_115161723::UNIT {
        (retained266_115161723::ADMISSION_SCHEMA.to_owned(), retained266_115161723::RELEASE_SCHEMA.to_owned())
    } else if scope.unit == retained266_115167580::UNIT {
        (retained266_115167580::ADMISSION_SCHEMA.to_owned(), retained266_115167580::RELEASE_SCHEMA.to_owned())
    } else if scope.unit == retained266_115174703::UNIT {
        (retained266_115174703::ADMISSION_SCHEMA.to_owned(), retained266_115174703::RELEASE_SCHEMA.to_owned())
    } else if scope.unit == retained266_115150480::UNIT {
        (retained266_115150480::ADMISSION_SCHEMA.to_owned(), retained266_115150480::RELEASE_SCHEMA.to_owned())
    } else if scope.unit == retained266_115143762::UNIT {
        (retained266_115143762::ADMISSION_SCHEMA.to_owned(), retained266_115143762::RELEASE_SCHEMA.to_owned())
    } else if scope.unit == recorder266_115139016::UNIT {
        (recorder266_115139016::ADMISSION_SCHEMA.to_owned(), recorder266_115139016::RELEASE_SCHEMA.to_owned())
    } else if scope.unit == disk230_corrected::UNIT {
        (disk230_corrected::ADMISSION_SCHEMA.to_owned(), disk230_corrected::RELEASE_SCHEMA.to_owned())
    } else {
        (format!("foundation-epoch{}-focused-admission-v1", scope.epoch),
         format!("foundation-epoch{}-{}-disk-guard-release-fit-v1", scope.epoch, scope.last))
    }
}

pub(super) fn checked_ext4_owner_affinity(scope: &focused::Focused, owner: &Value) -> Result<()> {
    ensure!(units::parse_cpu_list(text(owner, "AllowedCPUs")?)? == units::parse_cpu_list(scope.cpus)?
        && owner["MemorySwapMax"] == "0", "ext4 producer CPU or swap limit changed");
    Ok(())
}

pub(super) fn live_ext4(
    n: &mut Native,
    scope: &focused::Focused,
    preflight: Bound,
    sampling: u64,
    startup_memory: u64,
) -> Result<LiveReplay> {
    let hourly =
        focused::first_hourly(scope.unit).context("disk replay has no hourly registration")?;
    let profile_ref = scope.profile();
    let profile = profile_ref.sealed()?;
    let state = Path::new(scope.state);
    let path = state.join("cadence-registration.json");
    let reference = Bound::new(&path, hash(&path)?);
    let launch = reference.sealed()?;
    let admission = binding(&launch["admission"])?.sealed()?;
    let quote = binding(&admission["roster"])?.sealed()?;
    let quote_key = scope.quote_key();
    let focused_quote = &quote[quote_key.as_str()];
    let plan_ref = binding(&launch["guard_plan"])?;
    let plan = plan_ref.sealed()?;
    let active = binding(&launch["active_guard"])?;
    let guard=if scope.unit==retained229_99001853_v5::UNIT {
        let value=active.json()?;
        let id=text(&value,"guard_invocation_id")?;
        ensure!(hex(id,32) && active.path==state.join(format!("guard-receipts/sample-{id}.json")),
            "V5 guard evidence path changed");
        value
    } else { active.sealed()? };
    let release = binding(&launch["guard_release_fit"])?.sealed()?;
    let startup = binding(&release["startup_release"])?.sealed()?;
    let held = binding(&startup["source_sample"])?.json()?;
    let node = binding(&profile["node"])?;
    let owner = n.show_fields(scope.unit, OWNER_FIELDS)?;
    let invocation = text(&launch, "invocation_id")?;
    let pid = text(&owner, "MainPID")?.parse::<u64>()?;
    let ticks = process_ticks(pid)?;
    let process = PathBuf::from(format!("/proc/{pid}"));
    let mapped = fs::metadata(process.join("exe"))?;
    let sealed = fs::metadata(node.path)?;
    let mount_ns = fs::metadata(process.join("ns/mnt"))?.ino();
    let root = process
        .join("root")
        .join(scope.root.trim_start_matches('/'));
    let scratch = fs::metadata(root.join("scratch"))?;
    let backing = fs::metadata(Path::new(scope.root).join("scratch"))?;
    let exact_argv = profile["argv"]
        .as_array()
        .context("epoch 230 disk producer argv")?;
    let mut argv = Vec::new();
    for arg in exact_argv {
        argv.extend_from_slice(arg.as_str().context("epoch 230 disk argument")?.as_bytes());
        argv.push(0);
    }
    ensure!(
        scope.receipt_disk == RECEIPTS,
        "unknown ext4 guard evidence allowance"
    );
    let (admission_schema, release_schema) = ext4_receipt_schemas(scope);
    let floor = worker_floor(
        num(&quote["capacity"], "protected_existing_disk_bytes")?,
        num(&quote["capacity"], "guard_floor_bytes")?,
    )?;
    ensure!(
        launch["schema"] == "jetstreamer-historical-performance-launch-receipt-v1"
            && launch["kind"] == scope.kind
            && launch["epoch"] == scope.epoch
            && launch["unit"] == scope.unit
            && launch["run_root"] == scope.root
            && launch["main_pid"] == pid
            && launch["process_start_ticks"] == ticks
            && launch["bootstrap_slot"] == scope.first - 1
            && launch["first_replay_slot"] == scope.first
            && launch["target_slot"] == scope.last
            && launch["terminal_slot"] == scope.last
            && launch["launched"] == true
            && launch["canonical_epoch_publication_authorized"] == false
            && launch["profile"] == json!(profile_ref)
            && launch["worker"] == profile["worker"]
            && launch["bootstrap_custody"] == profile["bootstrap_custody"]
            && admission["schema"] == admission_schema
            && admission["admitted"] == true
            && admission["publication_authorized"] == false
            && admission["profile"] == launch["profile"]
            && admission["bootstrap_custody"] == launch["bootstrap_custody"]
            && admission["first_slot"] == scope.first
            && admission["last_slot"] == scope.last
            && admission["minimum_free_bytes"] == floor
            && admission["preflight"] == json!(preflight)
            && quote["schema"] == hourly.roster_schema
            && quote["capacity"]["fits"] == true
            && quote["capacity"]["candidate_disk_bytes"]
                == scope.scratch_cap + sampling + scope.receipt_disk
            && quote["capacity"]["candidate_total_memory_bytes"]
                == scope.producer_memory + (1 << 30) + scope.control_memory() + startup_memory
            && focused_quote["preflight"] == admission["preflight"]
            && focused_quote["minimum_free_bytes"] == floor
            && plan_ref.path == state.join("guard-plan.json")
            && plan["filesystem"] == "/home/ubuntu"
            && plan["worker_root"] == (if scope.unit == retained229_99001853_v5::UNIT { retained229_99001853_v5::VISIBLE } else { scope.root })
            && plan["unit"] == scope.unit
            && plan["invocation_id"] == invocation
            && plan["maximum_root_physical_bytes"] == scope.scratch_cap
            && plan["minimum_free_bytes"] == floor
            && plan["receipt_directory"] == json!(state.join("guard-receipts"))
            && release["schema"] == release_schema
            && release["roster"] == admission["roster"]
            && release["guard_plan"] == launch["guard_plan"]
            && release["invocation_id"] == invocation
            && release["publication_authorized"] == false
            && startup["guard_plan"] == launch["guard_plan"]
            && startup["producer"]["producer_invocation_id"] == invocation
            && startup["producer"]["main_pid"] == pid
            && startup["disk_layout"]["mount_namespace_inode"] == mount_ns
            && startup["disk_layout"]["filesystem"] == "ext4"
            && startup["disk_layout"]["writable"][format!("{}/scratch", scope.root)]["device"]
                == DEVICE
            && startup["disk_layout"]["writable"][format!("{}/scratch", scope.root)]["inode"]
                == scratch.ino()
            && held["producer_stop_enabled"] == true
            && held["trip_reason"].is_null()
            && held["plan_sha256"] == plan_ref.sha256
            && held["producer_invocation_id"] == invocation
            && guard["producer_stop_enabled"] == true
            && guard["trip_reason"].is_null()
            && guard["guard_sha256"] == profile["guard"]["sha256"]
            && guard["plan_sha256"] == plan_ref.sha256
            && guard["producer_invocation_id"] == invocation
            && guard["producer"]["pid"] == pid
            && (mapped.dev(), mapped.ino()) == (sealed.dev(), sealed.ino())
            && (scratch.dev(), scratch.ino()) == (backing.dev(), backing.ino())
            && scratch.dev() == DEVICE
            && fs::read(process.join("cmdline"))? == argv
            && process_ticks(pid)? == ticks,
        "ext4 replay admission, exact guard release or live producer changed"
    );
    if scope.unit == retained266_115155416::UNIT {
        retained266_115155416::live_startup(&startup, &profile, invocation, pid, mount_ns)?;
    }
    if scope.unit == retained266_115161723::UNIT {
        retained266_115161723::live_startup(&startup, &profile, invocation, pid, mount_ns)?;
    }
    if scope.unit == retained266_115167580::UNIT {
        retained266_115167580::live_startup(&startup, &profile, invocation, pid, mount_ns)?;
    }
    if scope.unit == retained266_115174703::UNIT {
        retained266_115174703::live_startup(&startup, &profile, invocation, pid, mount_ns)?;
    }
    if scope.unit == retained229_99001853_v5::UNIT {
        retained229_99001853_v5::live_startup(&launch, &startup, &profile, invocation, pid, mount_ns)?;
    }
    focused::Focused::verify_live_readonly_inputs(&profile, pid)?;
    checked_ext4_owner_affinity(scope, &owner)?;
    let memory = live::finite_owner(&owner, scope.unit, invocation, scope.producer_memory)?;
    Ok(LiveReplay {
        reference,
        unit: scope.unit,
        owner,
        memory,
        ticks,
        guard_booking: json!({"sample":active,"floor_bytes":floor,"cap_bytes":scope.scratch_cap}),
        receipt_disk: scope.receipt_disk + sampling,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn retained_266_115161723_active_service_affinity_preserves_the_exact_six_cores() -> Result<()> {
        let scope = &focused::RETAINED_115161723_266;
        let owner = json!({"AllowedCPUs":"56-61","MemorySwapMax":"0"});
        checked_ext4_owner_affinity(scope, &owner)?;
        for cpus in ["56-60", "56-62", "56-63", "56-61,120-125", "0-5"] {
            let mut changed=owner.clone();changed["AllowedCPUs"]=json!(cpus);
            assert!(checked_ext4_owner_affinity(scope,&changed).is_err(), "{cpus}");
        }
        for swap in [Value::Null,json!("1"),json!("max")] {
            let mut changed=owner.clone();changed["MemorySwapMax"]=swap;
            assert!(checked_ext4_owner_affinity(scope,&changed).is_err());
        }
        assert_eq!(scope.producer_memory,192 << 30);
        assert_eq!(scope.scratch_cap,160 << 30);
        Ok(())
    }
    #[test]
    fn retained_266_115167580_active_service_affinity_preserves_the_exact_six_cores() -> Result<()> {
        let scope = &focused::RETAINED_115167580_266;
        let owner = json!({"AllowedCPUs":"56-61","MemorySwapMax":"0"});
        checked_ext4_owner_affinity(scope, &owner)?;
        for cpus in ["56-60", "56-62", "56-63", "56-61,120-125", "0-5"] {
            let mut changed=owner.clone();changed["AllowedCPUs"]=json!(cpus);
            assert!(checked_ext4_owner_affinity(scope,&changed).is_err(), "{cpus}");
        }
        for swap in [Value::Null,json!("1"),json!("max")] {
            let mut changed=owner.clone();changed["MemorySwapMax"]=swap;
            assert!(checked_ext4_owner_affinity(scope,&changed).is_err());
        }
        assert_eq!(scope.producer_memory,192 << 30);
        assert_eq!(scope.scratch_cap,208 << 30);
        Ok(())
    }
    #[test]
    fn retained_266_115174703_active_service_affinity_preserves_the_exact_six_cores() -> Result<()> {
        let scope = &focused::RETAINED_115174703_266;
        let owner = json!({"AllowedCPUs":"56-61","MemorySwapMax":"0"});
        checked_ext4_owner_affinity(scope, &owner)?;
        for cpus in ["56-60", "56-62", "56-63", "56-61,120-125", "0-5"] {
            let mut changed=owner.clone();changed["AllowedCPUs"]=json!(cpus);
            assert!(checked_ext4_owner_affinity(scope,&changed).is_err(), "{cpus}");
        }
        for swap in [Value::Null,json!("1"),json!("max")] {
            let mut changed=owner.clone();changed["MemorySwapMax"]=swap;
            assert!(checked_ext4_owner_affinity(scope,&changed).is_err());
        }
        assert_eq!(scope.producer_memory,224 << 30);
        assert_eq!(scope.scratch_cap,272 << 30);
        Ok(())
    }

    #[test]
    fn candidate_cpu_and_guard_charges_match_the_ext4_trial() -> Result<()> {
        let all = units::parse_cpu_list(ALL_CPUS)?;
        let producer = units::parse_cpu_list(PRODUCER_CPUS)?;
        let cpus = units::parse_cpu_list(EXCLUSIVE)?;
        assert_eq!(producer, units::parse_cpu_list("26-27 56-57 59-62")?);
        assert_eq!(producer.len(), 8);
        assert_eq!(all.len(), 11);
        assert_eq!(cpus.len(), 22);
        assert!(producer.is_subset(&all));
        for cpu in all {
            assert!(cpus.contains(&cpu) && cpus.contains(&(cpu + 64)));
        }
        assert_eq!(TREE + SAMPLING + RECEIPTS, 509_087_842_304);
        assert_eq!(worker_floor(64 << 30, 16 << 30)?, (48 << 30) + RECEIPTS);
        assert!(worker_floor(16 << 30, 64 << 30).is_err());
        Ok(())
    }
}
