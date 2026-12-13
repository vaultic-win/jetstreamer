//! Recovered parent replay after the verified epoch 212 checkpoint at 91,635,541.
use super::*;

pub(super) const FLAG: &str = "--retained212-91664048-disk-quote";
pub(super) const UNIT: &str = "horizon-qualify-212-91664048-retained-disk-v1.service";
pub(super) const GUARD: &str = "horizon-212-91664048-retained-disk-protective-v1";
pub(super) const TERMINAL: &str = "epoch212-91664048-retained-disk-terminal-v1.service";
pub(super) const MONITOR: &str = "monitor-hourly212-91664048-retained-disk-terminal";
pub(super) const STATE: &str = "/var/lib/jetstreamer/horizon212-91664048-retained-disk-dec11-v1";
pub(super) const ROOT: &str =
    "/home/ubuntu/.jetstreamer-private/qualification-212-91664048-retained-v1";
pub(super) const KIND: &str = "epoch212-private-91664048-retained-disk-window";
pub(super) const FIRST: u64 = 91_635_542;
pub(super) const LAST: u64 = 91_664_048;
pub(super) const CPUS: &str = "40-43";
pub(super) const RAM: u64 = 144 << 30;
pub(super) const TREE: u64 = 320 << 30;
pub(super) const SAMPLING: u64 = 10 << 30;
pub(super) const PROFILE_SHA: &str =
    "833e4d5dd584adae89c8f59811a2e4acc50709978a3309bddf95dae8aacf7ce8";
pub(super) const PREFLIGHT_SHA: &str =
    "cd5747bd7a7f13cb30c40c975886e5c0440658e0756ae812527eba759ad0986b";
pub(super) const PREFLIGHT_SCHEMA: &str = "foundation-epoch212-91664048-retained-disk-preflight-v1";
pub(super) const ROSTER_SCHEMA: &str = "foundation-epoch212-91664048-retained-disk-roster-v1";

pub(super) fn preflight() -> Result<Bound> {
    let profile_ref = focused::RETAINED_91664048_212.profile();
    let profile = profile_ref.sealed()?;
    let proof_ref = Bound::new(Path::new(STATE).join("preflight.json"), PREFLIGHT_SHA);
    let proof = proof_ref.sealed()?;
    let bank = binding(&proof["restored_bank"])?.sealed()?;
    let fixture = binding(&proof["exact_disk_namespace_fixture"])?.sealed()?;
    let observed = binding(&fixture["stdout"])?.sealed()?;
    let custody = binding(&profile["bootstrap_custody"])?.sealed()?;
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
    let extent = binding(&profile["extent"])?.sealed()?;
    let recovery = binding(&profile["parent_requalification"])?.sealed()?;
    let compiled = binding(&profile["compiled_source"])?.sealed()?;
    validate_recovery(&profile, &proof, &compiled, &recovery)?;
    let prospective = binding(&profile["prospective_inputs"])?.sealed()?;
    let overlap = binding(&profile["verified_overlap"]["terminal"])?.sealed()?;
    let overlap_completion = binding(&profile["verified_overlap"]["completion"])?.sealed()?;
    let overlap_drain = binding(&profile["verified_overlap"]["drain"])?.sealed()?;
    let names_ref = binding(&profile["checkpoint_names"])?;
    names_ref.artifact()?;
    let names = fs::read_to_string(&names_ref.path)?;
    valid_recovered_predecessor(&profile)?;
    validate_extent(
        &profile,
        &prospective,
        &overlap,
        &overlap_completion,
        &overlap_drain,
        &names,
    )?;

    let helper = Bound::new(
        "/var/lib/jetstreamer/horizon212-91664048-runtime-build-dec11-v1/accepted-build.json",
        "b8114e6af29ab6662fb25492b87914efb1eebbef2ff110ab51a3167a7bdfcbec",
    )
    .sealed()?;
    let operator = Bound::new(
        "/var/lib/jetstreamer/horizon212-91664048-workerless-dec11-v1/source.json",
        "0fbf66d3908c57886444a597062f5fc12fd8f171eb914f1477f31da1df65bfe2",
    )
    .sealed()?;
    validate_helper(&helper, &operator, &profile)?;
    let fixture_scope = binding(&fixture["scope"])?.sealed()?;
    ensure!(
        fixture_scope["node"] == profile["node"]
            && fixture_scope["worker"] == profile["worker"]
            && fixture_scope["freeze"] == profile["bootstrap_bank_witness"]
            && fixture_scope["bindings"] == proof["fixture_inputs"],
        "retained epoch 212 fixture scope changed"
    );
    ensure!(
        proof["profile"] == json!(profile_ref)
            && proof["schema"] == PREFLIGHT_SCHEMA
            && proof["native_mount_and_cli_preflight_passed"] == true
            && proof["restored_bank"] == profile["bootstrap_bank_witness"]
            && proof["exact_disk_namespace_fixture"] == profile["exact_disk_namespace_fixture"]
            && fixture["stdout"] == proof["qualified_namespace_stdout"]
            && fixture["scope"] == proof["fixture_scope"]
            && fixture["producer_drained"] == true
            && fixture["guard_drained"] == true
            && fixture["worker_started"] == false
            && observed["invocation"] == fixture["invocation"]
            && observed["kernel_worker_execve_errno"] == "EACCES"
            && observed["bound_worker_noexec"] == true
            && observed["returncode"] == 1
            && observed["worker_started"] == false
            && observed["worker_source_sha256"] == profile["worker"]["sha256"]
            && observed["readonly_inputs"] == 4
            && observed["uid1000_input_opens"] == true
            && observed["metadata_readonly_noexec"] == true
            && observed["metadata_aliases"] == fixture_scope["metadata_aliases"]
            && fixture_scope["checkpoint_names"] == profile["checkpoint_names"]
            && fixture_scope["source"] == operator,
        "retained epoch 212 executable, namespace or guard evidence changed"
    );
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
            && extent["recorded_positions"] == 28507
            && extent["recorded_poh_blocks"] == 24900
            && extent["recorded_skips"] == 3607
            && custody["copy_drained"] == true
            && custody["whole_file_sha256_verified_by_restore"] == true,
        "retained epoch 212 frozen Bank, input custody, predecessor or requested extent changed"
    );
    ensure!(
        profile["schema"] == "foundation-epoch212-91664048-retained-disk-runtime-profile-v1"
            && profile["unit"] == UNIT
            && profile["run_root"] == ROOT
            && profile["slots"] == json!([FIRST, LAST])
            && profile["properties"]["AllowedCPUs"] == CPUS
            && profile["producer_ram_bytes"] == RAM
            && profile["guard_cpu"] == 44
            && profile["terminal_cpu"] == 45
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
        members.len() == 4 && namespace.len() == 4,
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
    binding(&profile["recovered_parent"])?.artifact()?;
    Ok(proof_ref)
}

pub(super) fn live(n: &mut Native) -> Result<LiveReplay> {
    let live = disk230::live_ext4(
        n,
        &focused::RETAINED_91664048_212,
        preflight()?,
        SAMPLING,
        disk230::CONTROLLER_MEMORY,
    )?;
    let profile = focused::RETAINED_91664048_212.profile().sealed()?;
    let pid: u64 = text(&live.owner, "MainPID")?.parse()?;
    let destination = format!("{ROOT}/metadata/epoch-hashes.txt");
    let source = binding(&profile["checkpoint_names"])?;
    source.artifact()?;
    let original = fs::metadata(&source.path)?;
    let visible = fs::metadata(format!("/proc/{pid}/root{destination}"))?;
    let mounts = fs::read_to_string(format!("/proc/{pid}/mountinfo"))?;
    ensure!(
        mounts.lines().any(|line| {
            let mut fields = line.split_whitespace();
            fields.nth(4) == Some(destination.as_str())
                && fields.next().is_some_and(|options| {
                    let flags = options.split(',').collect::<BTreeSet<_>>();
                    flags.contains("ro") && flags.contains("noexec")
                })
        }) && (original.dev(), original.ino(), original.len())
            == (visible.dev(), visible.ino(), visible.len()),
        "retained epoch 212 metadata alias escaped readonly/noexec custody"
    );
    ensure!(
        process_ticks(pid)? == live.ticks,
        "metadata alias producer PID changed"
    );
    Ok(live)
}

fn validate_helper(helper: &Value, operator: &Value, profile: &Value) -> Result<()> {
    ensure!(
        helper["schema"] == "foundation-212-91664048-runtime-consumer-build-v1"
            && helper["tests_passed"] == true
            && helper["cgroup_drained"] == true
            && helper["normal_tests_passed"] == 13
            && helper["ignored_tests_passed"] == 2
            && helper["actual_retained_input_tests_passed"] == true
            && helper["source_revision"] == "b6bf65a934ddedc840dc1d80929b1cc2a2aa03d9"
            && helper["source"]["sha256"]
                == "9d82c03b8812df884acce72a737336a166232fbc64c71d7f2acd2419b1ea9fed"
            && helper["parent_verified_drain"] == profile["parent_verified_drain"]
            && helper["artifact"]["sha256"] == operator["runtime_consumer"]["sha256"]
            && operator["runtime_consumer"]["sha256"]
                == "9b058f6e58f16169f7c8925983a84e3862b67923b88b7d9f337bfe3672d8c6d5"
            && operator["parent_verified_drain"] == profile["parent_verified_drain"]
            && operator["prospective_inputs"] == profile["prospective_inputs"]
            && operator["runner"]["sha256"]
                == "385aeb2a339db0c1364fa59106c54402047dde7b5adc255c2c38ec4755b79acb",
        "retained 212 runtime helper or real namespace dependency changed"
    );
    Ok(())
}

fn validate_recovery(
    profile: &Value,
    proof: &Value,
    compiled: &Value,
    recovery: &Value,
) -> Result<()> {
    ensure!(
        profile["parent_verified_drain"] == profile["parent_requalification"]
            && profile["parent_requalification"] == proof["parent_requalification"]
            && profile["parent_requalification"]["sha256"]
                == "75db864c2bf6b274583cd7f759d755ae35ab330158eed6d2b798d18f0c7921c4"
            && compiled["parent_requalification"] == profile["parent_requalification"]
            && compiled["stock_node"] == profile["node"]
            && compiled["stock_worker"] == profile["worker"]
            && compiled["recovered_parent"] == profile["recovered_parent"]
            && compiled["namespace"] == profile["exact_disk_namespace_fixture"]
            && compiled["original_compiler_success_claimed"] == true
            && profile["original_compiler_success_claimed"] == true
            && profile["normalized_history_accepted"] == false
            && profile["node"]["sha256"]
                == "08b8c8e59bb680158640fdb6b9a5009b3452a769f12ca85d70b1343e550aa044"
            && profile["worker"]["sha256"]
                == "3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a"
            && recovery["schema"] == "foundation-212-91664048-parent-verified-drain-v1"
            && recovery["tests_passed"] == true
            && recovery["source_revision"] == "7565e19c1229b0b041908e88a739e737066adf14"
            && recovery["effective_node_features"] == json!([])
            && recovery["cargo_artifact_readback"]["all_declared_files_verified"] == true
            && recovery["parent"] == profile["recovered_parent"]
            && recovery["worker"] == profile["worker"]
            && recovery["pid1_success_cursor"]
                .as_str()
                .is_some_and(|s| s.starts_with("s="))
            && recovery["cgroup_drained"] == true
            && recovery["mount_drained"] == true,
        "retained parent requires genuine compiler, Cargo readback and physical drain"
    );
    Ok(())
}

fn validate_extent(
    profile: &Value,
    prospective: &Value,
    overlap: &Value,
    completion: &Value,
    drain: &Value,
    names: &str,
) -> Result<()> {
    ensure!(
        prospective["schema"] == "foundation-212-91664048-retained-post-parent-inputs-v1"
            && prospective["first"] == FIRST
            && prospective["last"] == LAST
            && prospective["positions"] == 28507
            && prospective["blocks"] == 24900
            && prospective["skips"] == 3607
            && prospective["new_positions"] == 7141
            && prospective["new_blocks"] == 6200
            && prospective["new_skips"] == 941
            && profile["verified_overlap"] == prospective["verified_overlap"]
            && prospective["node"] == profile["node"]
            && prospective["worker"] == profile["worker"]
            && prospective["argv"] == profile["argv"]
            && prospective["environment"] == profile["environment"]
            && prospective["read_only_source_bindings"] == profile["readonly_bindings"]
            && prospective["checkpoint_names"] == profile["checkpoint_names"]
            && profile["metadata_aliases"]
                == json!([{"original":profile["checkpoint_names"],"destination":format!("{ROOT}/metadata/epoch-hashes.txt")}])
            && profile["argv"][5] == format!("--epoch-hashes={ROOT}/metadata/epoch-hashes.txt")
            && prospective["parent_verified_drain"] == profile["parent_verified_drain"]
            && profile["strict_overlap_required"] == prospective["strict_overlap_required"]
            && profile["runtime_maximum_seconds"] == 36000
            && profile["properties"]["RuntimeMaxSec"] == "36000"
            && profile["overlap_comparison_required"] == true,
        "retained 212 extent or exact runtime changed"
    );
    for value in [
        &profile["verified_overlap"],
        &profile["strict_overlap_required"],
    ] {
        ensure!(
            value["first"] == FIRST
                && value["last"] == 91656907
                && value["positions"] == 21366
                && value["blocks"] == 18700
                && value["skips"] == 2666
                && value["raw_write_start"] == 92024232604u64
                && value["raw_write_end_exclusive"] == 92071525255u64,
            "strict prefix extent or raw cursor changed"
        );
    }
    ensure!(
        profile["predecessor_original_unit_succeeded"] == false
            && profile["verified_overlap"]["original_unit_succeeded"] == false
            && completion["original_unit_succeeded"] == false
            && drain["original_unit_succeeded"] == false
            && completion["terminal"] == profile["predecessor_terminal"]
            && drain["completion"] == profile["verified_overlap"]["completion"]
            && overlap["state"] == "checkpoint-verified"
            && overlap["last_slot"] == 91656907
            && overlap["producer_drained"] == true
            && overlap["guard_drained"] == true
            && completion["full_poh_verified"] == true
            && completion["strict_overlap_verified"] == true
            && completion["positions"] == 21366
            && completion["blocks"] == 18700
            && completion["skipped_slots"] == 2666
            && completion["archive"] == overlap["private_output"]["archive"]
            && drain["overlap_unit_succeeded"] == true
            && drain["recovery_cgroup_gone"] == true,
        "recovered predecessor is not original verifier success"
    );
    ensure!(
        names.lines().collect::<Vec<_>>()
            == vec![
                "snapshot-91635541-FRDec6BZ4BPPZpBTWkimCK6yWupUG9XqYkXJXYpSgfK4.tar.zst",
                "snapshot-91642648-6wNCfEE4AbYLwAC6wErPUJoG4X8UrCfsV45Kqc1TtSiV.tar.zst",
                "snapshot-91649763-BTG5t8meqsasTXvbiM431oAUWh4Pew1sGWrhWbjD1YiE.tar.zst",
                "snapshot-91656907-7E1tXvqcRziVUJ7RkodBHPgTvxkHg8AJkMjYBmJwp3RN.tar.zst",
                "snapshot-91664048-HeDnUEcZAnJR5GiSRyTgv42TE2fdPWiRVoC4HHUCamuz.tar.zst"
            ],
        "all five checkpoint names required"
    );
    Ok(())
}

fn valid_recovered_predecessor(profile: &Value) -> Result<()> {
    let source = binding(&profile["source"])?.sealed()?;
    let c = &source["completed_predecessor"];
    let t = binding(&c["terminal"])?.sealed()?;
    let done = binding(&c["completion"])?.sealed()?;
    let d = binding(&c["recovery_drain"])?.sealed()?;
    let p = binding(&c["full_poh"])?.sealed()?;
    let strict = binding(&c["strict_overlap"])?.sealed()?;
    let composite = binding(&c["composite_acceptance"])?;
    ensure!(
        composite == Bound::new(
            "/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-strict-accepted-dec11-v1/composite-acceptance.json",
            "dc6586198296216164877d22347027278d775a5cdf2c2f057a21be67db7c5583",
        ),
        "foreign epoch 212 recovery acceptance"
    );
    // The original recovery receipt lives in the private audit directory.
    let a = serde_json::from_slice(&composite.bytes(true)?)?;
    ensure!(
        recovery_fields(c, &t, &done, &d, &p, &strict, &a),
        "recovered predecessor composite changed"
    );
    ensure!(
        c["terminal"] == profile["predecessor_terminal"]
            && c["recovery_drain"] == profile["predecessor_poh_drain"]
            && c["composite_acceptance"] == profile["predecessor_composite"]
            && t["private_output"]["terminal_checkpoint"]
                == source["checkpoint_obligations"]["91656907"]
            && t["private_output"]["archive"] == profile["strict_overlap_required"]["archive"],
        "predecessor source/profile bindings changed"
    );
    Ok(())
}
fn iid(v: &Value) -> bool {
    v.as_str().is_some_and(|s| {
        s.len() == 32
            && s.bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
            && s.bytes().any(|b| b != b'0')
    })
}
fn recovery_fields(
    c: &Value,
    t: &Value,
    done: &Value,
    d: &Value,
    p: &Value,
    s: &Value,
    a: &Value,
) -> bool {
    done["schema"] == "foundation-epoch212-91656907-recovered-full-and-overlap-v1"
        && d["schema"] == "foundation-epoch212-91656907-recovered-verification-drain-v1"
        && a["schema"] == "foundation-epoch212-91656907-recovery-acceptance-v1"
        && iid(&c["producer_invocation"])
        && iid(&c["full_poh_invocation"])
        && iid(&c["overlap_invocation"])
        && c["full_poh_invocation"] != c["overlap_invocation"]
        && t["invocation_id"] == c["producer_invocation"]
        && p["producer_invocation"] == c["producer_invocation"]
        && p["verifier_invocation"] == c["full_poh_invocation"]
        && [done, d, a].iter().all(|x| {
            x["full_poh_invocation"] == c["full_poh_invocation"]
                && x["overlap_invocation"] == c["overlap_invocation"]
                && x["original_unit_succeeded"] == false
        })
        && [done, a].iter().all(|x| {
            x["full_poh"] == c["full_poh"]
                && x["strict_overlap"] == c["strict_overlap"]
                && x["full_poh_verified"] == true
                && x["strict_overlap_verified"] == true
        })
        && a["positions"] == 21366
        && a["overlap_positions"] == 14222
        && done["overlap_positions"] == 14222
        && a["completion"] == c["completion"]
        && a["recovery_drain"] == c["recovery_drain"]
        && d["completion"] == c["completion"]
        && d["overlap_unit_succeeded"] == true
        && d["producer_closed"] == true
        && d["recovery_cgroup_gone"] == true
        && d["pid1_success_cursor"]
            .as_str()
            .is_some_and(|x| !x.is_empty())
        && t["state"] == "checkpoint-verified"
        && t["producer_drained"] == true
        && t["guard_drained"] == true
        && done["terminal"] == c["terminal"]
        && p["terminal"] == c["terminal"]
        && s["successor"] == c["terminal"]
        && [done, p].iter().all(|x| {
            x["positions"] == 21366
                && x["blocks"] == 18700
                && x["skipped_slots"] == 2666
                && x["archive"] == t["private_output"]["archive"]
                && x["manifest"] == t["private_output"]["manifest"]
        })
        && p["full_poh_verified"] == true
        && s["strict_overlap_accepted"] == true
        && s["positions"] == 14222
        && s["blocks"] == 12500
        && s["skipped_slots"] == 1722
        && s["raw_write_start"] == 92024232604_u64
        && s["raw_write_end_exclusive"] == 92055904684_u64
        && s["successor_archive"] == t["private_output"]["archive"]
        && s["successor_full_poh"] == c["full_poh"]
        && s["successor_invocation"] == c["producer_invocation"]
        && [t, done, d, p, s, a]
            .iter()
            .all(|x| x["publication_authorized"] == false)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[ignore = "requires actual sealed new profile"]
    fn retained_212_91664048_quote_binds_guard_floor_and_recovered_lineage() {
        let profile = focused::RETAINED_91664048_212.profile().sealed().unwrap();
        let mut value = json!({});
        bind_focused_ext4_quote(&mut value, &focused::RETAINED_91664048_212, 1000, 100).unwrap();
        let q = &value[focused::RETAINED_91664048_212.quote_key()];
        assert_eq!(q["minimum_free_bytes"], json!(900 + disk230::RECEIPTS));
        assert_eq!(
            q["profile"],
            json!(focused::RETAINED_91664048_212.profile())
        );
        assert_eq!(q["predecessor_terminal"], profile["predecessor_terminal"]);
        assert_eq!(q["predecessor_poh_drain"], profile["predecessor_poh_drain"]);
    }
    #[test]
    fn retained_212_91664048_preserves_terminal_control_union_and_envelope() {
        let controls = terminal_control_scopes().collect::<Vec<_>>();
        assert_eq!(controls.len(), FIRST_HOURLY.len() + 4);
        let extra = [
            focused::RETAINED_99941839_231_WATCHER.terminal_unit,
            focused::RETAINED_99950049_231_WATCHER.terminal_unit,
            focused::RETAINED_99958116_231_WATCHER.terminal_unit,
            focused::RETAINED_99958116_RETRY_231_WATCHER.terminal_unit,
        ];
        assert_eq!(extra.iter().copied().collect::<BTreeSet<_>>().len(), 4);
        for unit in extra {
            assert!(!FIRST_HOURLY.iter().any(|s| s.terminal_unit == unit));
            assert_eq!(controls.iter().filter(|s| s.terminal_unit == unit).count(), 1);
        }
        assert_eq!(
            controls
                .iter()
                .map(|s| s.terminal_unit)
                .collect::<BTreeSet<_>>()
                .len(),
            controls.len()
        );
        assert!(FIRST_HOURLY.iter().all(|old| {
            controls
                .iter()
                .any(|s| s.terminal_unit == old.terminal_unit)
        }));
        let retained = controls
            .iter()
            .find(|s| s.terminal_unit == focused::RETAINED_99941839_231_WATCHER.terminal_unit)
            .unwrap();
        assert_eq!(retained.replay.control_memory(), 2 << 30);
        assert_eq!(retained.replay.unit, focused::RETAINED_99941839_231.unit);
        assert_eq!(retained.terminal_cpu, 6);
        assert_eq!(retained.terminal_cores, "6,70");
        let successor = controls
            .iter()
            .find(|s| s.terminal_unit == focused::RETAINED_99950049_231_WATCHER.terminal_unit)
            .unwrap();
        assert_eq!(successor.replay.unit, focused::RETAINED_99950049_231.unit);
        assert_eq!(successor.terminal_cpu, 44);
        assert_eq!(successor.terminal_cores, "44,108");
        let latest = controls
            .iter()
            .find(|s| s.terminal_unit == focused::RETAINED_99958116_231_WATCHER.terminal_unit)
            .unwrap();
        assert_eq!(latest.replay.unit, focused::RETAINED_99958116_231.unit);
        assert_eq!(latest.guard_cpu, 26);
        assert_eq!(latest.terminal_cpu, 27);
        assert_eq!(latest.terminal_cores, "27,91");
        let retry = controls
            .iter()
            .find(|s| s.terminal_unit == focused::RETAINED_99958116_RETRY_231_WATCHER.terminal_unit)
            .unwrap();
        assert_eq!(
            retry.terminal_unit,
            "epoch231-99958116-retained-terminal-dec13-v2.service"
        );
        assert_eq!(retry.replay.unit, focused::RETAINED_99958116_RETRY_231.unit);
        assert_ne!(retry.replay.unit, latest.replay.unit);
        assert_eq!(retry.replay.control_memory(), 2 << 30);
        assert_eq!(retry.all_cpus, "16-19,26-27");
        assert_eq!(retry.exclusive, "16-19,26-27,80-83,90-91");
        assert_eq!(retry.guard_cpu, 26);
        assert_eq!(retry.terminal_cpu, 27);
        assert_eq!(retry.terminal_cores, "27,91");
        assert_eq!(focused::RETAINED_91664048_212.control_memory(), 2 << 30);
    }

    #[test]
    #[ignore = "requires the sealed retained 212 profile, Bank, namespace and full overlap predecessor"]
    fn retained_212_91664048_revalidates_the_observed_namespace_and_bank() {
        super::preflight().unwrap();
        let profile = focused::RETAINED_91664048_212.profile().sealed().unwrap();
        let proof = Bound::new(Path::new(STATE).join("preflight.json"), PREFLIGHT_SHA)
            .sealed()
            .unwrap();
        let compiled = binding(&profile["compiled_source"])
            .unwrap()
            .sealed()
            .unwrap();
        let recovery = binding(&profile["parent_requalification"])
            .unwrap()
            .sealed()
            .unwrap();
        for key in ["tests_passed", "cgroup_drained", "mount_drained"] {
            let mut bad = recovery.clone();
            bad[key] = json!(false);
            assert!(validate_recovery(&profile, &proof, &compiled, &bad).is_err());
        }
        let mut bad = recovery.clone();
        bad["cargo_artifact_readback"]["all_declared_files_verified"] = json!(false);
        assert!(validate_recovery(&profile, &proof, &compiled, &bad).is_err());
        let helper = Bound::new(
            "/var/lib/jetstreamer/horizon212-91664048-runtime-build-dec11-v1/accepted-build.json",
            "b8114e6af29ab6662fb25492b87914efb1eebbef2ff110ab51a3167a7bdfcbec",
        )
        .sealed()
        .unwrap();
        let operator = binding(
            &binding(&profile["exact_disk_namespace_fixture"])
                .unwrap()
                .sealed()
                .unwrap()["scope"],
        )
        .unwrap()
        .sealed()
        .unwrap()["source"]
            .clone();
        validate_helper(&helper, &operator, &profile).unwrap();
        for key in [
            "tests_passed",
            "cgroup_drained",
            "actual_retained_input_tests_passed",
        ] {
            let mut bad = helper.clone();
            bad[key] = json!(false);
            assert!(validate_helper(&bad, &operator, &profile).is_err());
        }
        let prospective = binding(&profile["prospective_inputs"])
            .unwrap()
            .sealed()
            .unwrap();
        let overlap = binding(&profile["verified_overlap"]["terminal"])
            .unwrap()
            .sealed()
            .unwrap();
        let completion = binding(&profile["verified_overlap"]["completion"])
            .unwrap()
            .sealed()
            .unwrap();
        let drain = binding(&profile["verified_overlap"]["drain"])
            .unwrap()
            .sealed()
            .unwrap();
        let names =
            fs::read_to_string(binding(&profile["checkpoint_names"]).unwrap().path).unwrap();
        for key in [
            "positions",
            "blocks",
            "skips",
            "new_positions",
            "new_blocks",
            "new_skips",
        ] {
            let mut bad = prospective.clone();
            bad[key] = json!(0);
            assert!(
                validate_extent(&profile, &bad, &overlap, &completion, &drain, &names).is_err()
            );
        }
        for row in names.lines() {
            assert!(
                validate_extent(
                    &profile,
                    &prospective,
                    &overlap,
                    &completion,
                    &drain,
                    &names.replace(row, "foreign-checkpoint")
                )
                .is_err()
            );
        }
        for key in [
            "raw_write_start",
            "raw_write_end_exclusive",
            "positions",
            "blocks",
            "skips",
        ] {
            let mut bad = profile.clone();
            bad["strict_overlap_required"][key] = json!(0);
            assert!(
                validate_extent(&bad, &prospective, &overlap, &completion, &drain, &names).is_err()
            );
        }
        let mut bad = profile.clone();
        bad["metadata_aliases"] = json!([]);
        assert!(
            validate_extent(&bad, &prospective, &overlap, &completion, &drain, &names).is_err()
        );
        let mut bad = profile.clone();
        bad["overlap_comparison_required"] = json!(false);
        assert!(
            validate_extent(&bad, &prospective, &overlap, &completion, &drain, &names).is_err()
        );
    }
}
