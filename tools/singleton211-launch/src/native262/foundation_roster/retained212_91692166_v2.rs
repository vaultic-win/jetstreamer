//! Recovered parent replay after the verified epoch 212 checkpoint at 91,635,541.
use super::*;

pub(super) const FLAG: &str = "--retained212-91692166-v2-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-212-91692166-retained-disk-v2.service";
pub(super) const GUARD: &str = "horizon-212-91692166-retained-disk-protective-v2";
pub(super) const TERMINAL: &str = "epoch212-91692166-retained-disk-terminal-v2.service";
pub(super) const MONITOR: &str = "monitor-hourly212-91692166-retained-disk-terminal-v2";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon212-91692166-retained-disk-dec13-v2";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-212-91692166-retained-v2";
pub(super) const KIND: &str = "epoch212-private-91692166-retained-disk-retry-window";
pub(super) const FIRST: u64 = 91_635_542;
pub(super) const LAST: u64 = 91_692_166;
pub(super) const CPUS: &str = "20-23";
pub(super) const RAM: u64 = 144 << 30;
pub(super) const TREE: u64 = 160 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const PROFILE_SHA: &str =
    "7ccac78193418352a88366e050bcd837da1054f904002a1e39d1ea6fefb17bcb";
pub(super) const PREFLIGHT_SHA: &str =
    "971a7730557cf87e3ef7664c7b515aaeefb84812983d0f84f8d2aff63702a4b1";
pub(super) const PREFLIGHT_SCHEMA: &str = "foundation-212-91692166-retained-disk-preflight-v1";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch212-91692166-retained-disk-roster-v1";

mod retained_proof {
    include!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_retained_retry_v2/lineage.rs");
}

pub(super) fn preflight()->Result<Bound>{
    let profile_ref=focused::RETAINED_91692166_212_V2.profile();
    let profile=profile_ref.sealed()?;
    let proof_ref=Bound::new(Path::new(STATE).join("preflight.json"),PREFLIGHT_SHA);
    let proof=proof_ref.sealed()?;
    retained_proof::validate(&profile,&proof)?;
    ensure!(proof["schema"]==PREFLIGHT_SCHEMA && proof["profile"]==json!(profile_ref),
        "retained E212 profile reference differs");
    let bank=binding(&profile["bootstrap_bank_witness"])?.sealed()?;
    let custody=binding(&profile["bootstrap_custody"])?.sealed()?;
    let fixture=binding(&profile["exact_disk_namespace_fixture"])?.sealed()?;
    let extent=binding(&profile["extent"])?.sealed()?;
    let terminal = Bound::new(
        "/var/lib/jetstreamer/horizon212-hourly-91635541-runtime-v2/terminal.json",
        "1133332e91be92896addce70b69c3a3ae215377d91454b78ccabf64a312705e2",
    )
    .sealed()?;
    let drain = Bound::new(
        "/var/lib/jetstreamer/horizon212-91635541-private-verification-v1/verified-drain.json",
        "4946c9945bf33e86a5a08b9211d5c7cc90fab899ed7ca959f100808191829bd9",
    )
    .sealed()?;
    let completion = binding(&drain["completion"])?.sealed()?;
    let result = &bank["result"];
    for key in [
        "slot",
        "bank_hash",
        "accounts_hash",
        "last_blockhash",
        "capitalization",
        "transaction_count",
        "tick_height",
        "slot_complete",
    ] {
        ensure!(
            !result["checkpoint"][key].is_null()
                && result["checkpoint"][key] == result["reference"][key],
            "retained epoch 212 consensus field changed: {key}"
        );
    }
    ensure!(
        bank["cursor_comparison"]["verified_normalized_history"] == false,
        "cold Bank equality cannot authorize normalized history"
    );
    ensure!(
        bank["guard_drained"] == true
            && bank["producer_drained"] == true
            && result["comparison"]["consensus_match"] == true
            && result["comparison"]["differing_consensus_fields"] == json!([])
            && result["replay_entries_processed"] == 0
            && result["worker_handshake"]["backend_id"] == "solana-v1.6.16"
            && result["checkpoint"]["slot"] == FIRST - 1
            && result["checkpoint"]["write_count"] == 0
            && result["checkpoint"]["next_write_version"] == 92_024_232_604u64
            && result["reference"]["next_write_version"] == 92_000_597_123u64
            && result["reference"] == terminal["private_output"]["terminal_checkpoint"]
            && terminal["state"] == "checkpoint-verified"
            && terminal["last_slot"] == FIRST - 1
            && terminal["guard_drained"] == true
            && terminal["producer_drained"] == true
            && completion["full_poh_verified"] == true
            && completion["closure"]["terminal"]["sha256"]
                == "1133332e91be92896addce70b69c3a3ae215377d91454b78ccabf64a312705e2"
            && completion["closure"]["archive"] == terminal["private_output"]["archive"]
            && custody["bootstrap_slot"] == FIRST - 1
            && custody["input"]["bytes"] == 8_615_654_334u64
            && custody["input"]["generation"] == "1629232349262936"
            && custody["input"]["sha256"]
                == "8bb6912db78f09d25c05184fefa0d80434a97c71cbc53450e3d6e01318990b10"
            && result["reference"]["write_count"] == 982
            && extent["recorded_start_slot"] == FIRST
            && extent["recorded_end_slot"] == LAST
            && extent["recorded_positions"] == 56625
            && extent["recorded_poh_blocks"] == 49400
            && extent["recorded_skips"] == 7225
            && custody["copy_drained"] == true
            && custody["whole_file_sha256_verified_by_restore"] == true,
        "retained epoch 212 frozen Bank, input custody, predecessor or requested extent changed"
    );
    ensure!(
        profile["schema"] == "foundation-epoch212-91692166-retained-disk-runtime-profile-v1"
            && profile["unit"] == UNIT
            && profile["run_root"] == ROOT
            && profile["slots"] == json!([FIRST, LAST])
            && profile["properties"]["AllowedCPUs"] == CPUS
            && profile["properties"]["CPUAffinity"] == CPUS
            && profile["producer_ram_bytes"] == RAM
            && profile["guard_cpu"] == 24
            && profile["terminal_cpu"] == 25
            && profile["disk_bytes_whole_tree"] == TREE
            && profile["filesystem_guard_sampling_allowance_bytes"] == SAMPLING
            && profile["placement_home_bytes"] == TREE + SAMPLING + disk230::RECEIPTS
            && profile["tmpfs_bytes"] == 0
            && profile["swap_bytes"] == 0
            && profile["retained_input_bytes_to_transfer"] == 0
            && profile["production_admitted"] == false
            && proof["production_admitted"] == false
            && [
                &profile,
                &proof,
                &bank,
                &fixture,
                &terminal,
                &completion,
                &custody,
                &extent
            ]
            .iter()
            .all(|doc| doc["publication_authorized"] == false),
        "retained epoch 212 private allocation changed"
    );
    for field in ["node", "worker", "guard"] {
        binding(&profile[field])?.artifact()?;
    }
    let members = profile["readonly_bindings"]
        .as_array()
        .context("retained epoch 212 inputs")?;
    let namespace = proof["fixture_inputs"]
        .as_array()
        .context("retained epoch 212 namespace inputs")?;
    ensure!(
        members.len() == 4 && namespace.len() == 6,
        "retained epoch 212 input count changed"
    );
    let mut snapshot_count = 0;
    for (asset, mount) in members.iter().zip(namespace) {
        if asset["path"] == custody["input"]["path"] {
            ensure!(
                asset["sha256"] == custody["input"]["sha256"]
                    && asset["inode"] == custody["input"]["inode"]
                    && asset["size"] == custody["input"]["bytes"],
                "epoch 212 ext4 bootstrap disagrees with receiver custody"
            );
            disk230::held_input_on_device(asset, num(&custody["input"], "device")?)?;
            snapshot_count += 1;
        } else {
            disk230::held_input(asset)?;
        }
        for key in [
            "path", "sha256", "device", "inode", "size", "ctime_ns", "mtime_ns",
        ] {
            ensure!(
                asset[key] == mount[key],
                "retained epoch 212 mount identity changed"
            );
        }
    }
    ensure!(
        snapshot_count == 1,
        "epoch 212 bootstrap binding count changed"
    );
    for member in &namespace[4..] {
        let file=fs::metadata(text(member,"path")?)?;
        ensure!(member["device"]==file.dev() && member["inode"]==file.ino() && member["size"]==file.len()
            && member["mode"]==(file.mode()&0o7777) && member["uid"]==file.uid() && member["gid"]==file.gid()
            && file.is_file() && file.nlink()==1,"E212 metadata or worker input changed");
    }
    for key in ["checkpoint_names","recovered_parent","ext4_layout_helper"] {
        binding(&profile[key])?.artifact()?;
    }
    Ok(proof_ref)
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    let live = disk230::live_ext4(
        n,
        &focused::RETAINED_91692166_212_V2,
        preflight()?,
        SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )?;
    let profile = focused::RETAINED_91692166_212_V2.profile().sealed()?;
    let pid: u64 = text(&live.owner, "MainPID")?.parse()?;
    current_mounts(pid)?;
    let launched = live.reference.sealed()?;
    let release = binding(&launched["guard_release_fit"])?.sealed()?;
    let startup = binding(&release["startup_release"])?.sealed()?;
    let mount=fs::metadata(format!("/proc/{pid}/ns/mnt"))?.ino();
    retained_proof::startup(&startup,&profile,text(&launched,"invocation_id")?,pid,mount)?;
    ensure!(process_ticks(pid)?==live.ticks, "E212 producer changed");
    Ok(live)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retained_212_91692166_v2_preserves_ownership_and_cost(){
        assert_eq!((FIRST,LAST,CPUS),(91635542,91692166,"20-23"));
        assert_eq!(TREE+SAMPLING+disk230::RECEIPTS,182670327808u64);
        assert_eq!(RAM+(3<<30)+disk230::CONTROLLER_MEMORY,147*(1u64<<30)+(512<<20));
        let current=&focused::RETAINED_91692166_212_V2;
        let prior=&focused::RETAINED_91685157_212;
        assert_ne!(current.unit,prior.unit);
        assert_ne!(current.state,prior.state);
        assert_ne!(current.profile().sha256,prior.profile().sha256);
        assert_eq!(current.profile().sha256,PROFILE_SHA);
        assert_eq!(retained_proof::PREFLIGHT,PREFLIGHT_SHA);
    }
    #[test]
    #[ignore="requires sealed E212 production profile and both namespace receipts"]
    fn retained_212_91692166_v2_validates_actual_replay_inputs(){
        let proof=preflight().unwrap();
        assert_eq!(proof.sha256,PREFLIGHT_SHA);
        let p=focused::RETAINED_91692166_212_V2.profile().sealed().unwrap();
        let f=proof.sealed().unwrap();
        for key in ["copied_worker_fixture","parent_confirmation","checkpoint_obligations",
                 "bootstrap_bank_witness","worker_execution_route","verified_overlap"] {
            let mut bad=p.clone();
            bad[key]=Value::Null;
            assert!(retained_proof::validate(&bad,&f).is_err(),"{key}");
        }
    }
}

fn current_mounts(pid:u64)->Result<()> {
    let f=retained_proof::preflight()?;
    let mounts=fs::read_to_string(format!("/proc/{pid}/mountinfo"))?;
    let inputs=f["fixture_inputs"].as_array().context("E212 startup bindings")?;
    for row in inputs {
        let target=row["destination"].as_str().context("E212 destination")?;
        let mut matching=mounts.lines().filter(|l|l.split_whitespace().nth(4)==Some(target));
        let fields=matching.next().context("E212 mount missing")?;
        let flags=fields.split_whitespace().nth(5).context("E212 mount flags")?.split(',').collect::<Vec<_>>();
        let alias=fs::metadata(format!("/proc/{pid}/root{target}"))?;
        ensure!(matching.next().is_none() && ["ro","nosuid","nodev","noexec"].iter().all(|f|flags.contains(f))
           && row["inode"]==alias.ino() && row["device"]==alias.dev() && row["size"]==alias.len(),
           "E212 mount {target} changed");
    }
    Ok(())
}
