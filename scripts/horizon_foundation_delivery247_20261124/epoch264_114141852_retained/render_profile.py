"""Bind the checked stock Bank, workerless namespace, repaired slot ranges and retained epoch 264 inputs."""
import os
from pathlib import Path
import json
import hashlib
import runpy

BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon264-114141852-retained-disk-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-264-114141852-retained-v1")
FIRST, LAST = 114128537, 114141852
UNIT = "horizon-qualify-264-114141852-retained-disk-v1.service"
GUARD = "horizon-264-114141852-retained-disk-protective-v1"
TERMINAL = "epoch264-114141852-retained-disk-terminal-v1.service"
GIB = 1 << 30
HELPER = BASE / "horizon230-99641735-corrected-disk-v1/seal_profile.py"
assert hashlib.sha256(HELPER.read_bytes()).hexdigest() == "d379122c128ca15f93ae18d6634661ee9a33c0141cd37875f95226653705c407"
common = runpy.run_path(str(HELPER))
reference, document, save, identity = [common[k] for k in ("reference", "document", "save", "identity")]


def render(state, prospective_sha, fixture_sha, freeze_sha):
    prospective = reference(BASE / "horizon264-114141852-retained-workerless-dec11-v1/prospective-inputs.json",
                            prospective_sha)
    fixture_ref = reference(BASE / "horizon264-114141852-retained-workerless-dec11-v1/verified-drain.json",
                            fixture_sha)
    plan, fixture = map(document, (prospective, fixture_ref))
    freeze = plan["bootstrap_bank_witness"]
    assert freeze["sha256"] == freeze_sha
    assert freeze["path"] == str(BASE / "horizon264-114135306-frozen-bank-dec10-v1/verified-drain.json")
    bank, scope, stdout, fit = map(document, (freeze, fixture["scope"], fixture["stdout"], fixture["fit"]))
    old = document(plan["previous_profile"])
    assert old["last_slot"] == 114135306 and old["epoch"] == plan["epoch"] == 264
    source, terminal, prior = map(document, (plan["source"], plan["predecessor_terminal"], plan["predecessor_full_poh_drain"]))
    completion = document(prior["completion"])
    assert terminal["state"] == "checkpoint-verified" and terminal["last_slot"] == 114135306
    assert terminal["guard_drained"] and terminal["producer_drained"] and not terminal["publication_authorized"]
    assert prior["completion"] == plan["predecessor_full_poh_completion"]
    assert completion["full_poh_verified"] and completion["terminal"] == plan["predecessor_terminal"]
    assert completion["archive"] == terminal["private_output"]["archive"] and completion["producer_invocation"] == terminal["invocation_id"]
    assert bank["launch"] == plan["guarded_probe_launch"]
    bank_launch = document(bank["launch"])
    assert bank_launch["owner"]["Id"] == "horizon-qualify-264-114135306-frozen-bank-dec10-v1.service"
    assert bank["result"]["invocation_id"] == bank_launch["owner"]["InvocationID"]
    result = bank["result"]
    assert bank["producer_drained"] and bank["guard_drained"] and bank["pid1_success_cursor"].startswith("s=")
    assert result["worker_handshake"]["backend_id"] == "solana-v1.7.15" and result["replay_entries_processed"] == 0
    cold, retained = result["checkpoint"], result["reference"]
    assert cold == terminal["private_output"]["bootstrap_checkpoint"]
    assert source["overlap"]["checkpoint"] == terminal["private_output"]["terminal_checkpoint"]
    assert source["overlap"]["strict_comparison_required"] and not source["strict_overlap_verified"]
    consensus = {"slot", "bank_hash", "accounts_hash", "last_blockhash", "capitalization", "transaction_count", "tick_height", "slot_complete"}
    assert cold.keys() == retained.keys() == consensus | {"next_write_version", "write_count"}
    assert all(type(cold[k]) is type(retained[k]) and cold[k] == retained[k] for k in consensus) and cold["slot_complete"] and cold["slot"] == FIRST-1
    assert result["comparison"]["consensus_match"] and not result["comparison"]["differing_consensus_fields"]
    assert type(cold["next_write_version"]) is int and 0 <= cold["next_write_version"] < 1 << 64
    assert type(cold["write_count"]) is int and cold["write_count"] == 0
    assert type(retained["next_write_version"]) is int and 0 <= retained["next_write_version"] < 1 << 64
    assert (retained["next_write_version"], retained["write_count"]) == (182940829740, 1628)
    assert result["comparison"]["write_version_cursor_match"] == (cold["next_write_version"] == retained["next_write_version"])
    assert scope["inputs"] == prospective and scope["freeze"] == freeze
    assert fixture["producer_drained"] and fixture["guard_drained"] and not fixture["worker_started"]
    assert stdout["invocation"] == fixture["invocation"] and stdout["kernel_worker_execve_errno"] == "EACCES"
    assert stdout["returncode"] == 1 and stdout["readonly_inputs"] == 7 and stdout["bound_worker_noexec"] and not stdout["worker_started"]
    assert fit["additional_retained_or_live_ram_bytes"] >= 26*GIB
    actor = Path(prospective["path"]).with_name("fixture.py")
    assert hashlib.sha256(actor.read_bytes()).hexdigest() == scope["source"]["runner"]["sha256"]
    assert runpy.run_path(str(actor))["retained_source"](plan) == source
    assert fixture["schema"] == "foundation-264-114141852-retained-namespace-drain-v1"
    assert stdout["uid1000_input_opens"] and fixture["guard_invocation"] == document(fixture["guard"])["guard_invocation_id"]
    assert fixture["guard_pid1_success_cursor"].startswith("s=") and fixture["pid1_success_cursor"].startswith("s=")
    recorded = source["finalized_slots"]
    assert len(recorded) == 12600 and recorded == sorted(set(recorded)) and (recorded[0],recorded[-1])==(FIRST,LAST)
    custody=document(plan["bootstrap_custody"])
    assert custody["epoch"]==264 and custody["slot"]==FIRST-1 and custody["bytes"] == 15549422023
    assert custody["generation"]==1641252998165930
    assert not source["fresh_terminal_metadata_authenticated"] and not source["terminal_object_custody_claimed"]
    assert custody["sha256"] == "a56c59035e28bcc06b0b834ff1cf0d00268de6a03a6d64da91f3a4dfa01f100a"
    assert custody["producer_drained"] and custody["readback_drained"] and custody["single_copy"] and not custody["mounts_created"]
    assert custody["readback_pid1_success"].startswith("s=")
    assert reference(BASE / "horizon264-114128536-direct-bootstrap-intake-dec10-v1/custody.json", "03f83850bf0015d9fdbae62d1903c7a0fbffcb8b032507e54073eb460422ff90") == plan["bootstrap_custody"]
    assert plan["node"]==fixture["node"]==scope["node"]==old["node"] and plan["worker"]==fixture["worker"]==scope["worker"]==old["worker"]
    assert stdout["worker_source_sha256"]==plan["worker"]["sha256"]
    for item in (plan["node"],plan["worker"],plan["checkpoint_names"],old["ext4_layout_helper"],scope["guard"]):
        reference(item["path"],item["sha256"])
    assert plan["checkpoint_names"] == scope["checkpoint_names"]
    assert Path(plan["checkpoint_names"]["path"]).read_text().splitlines()==source["checkpoint_names"]
    assert scope["worker_authorized"] is scope["publication_authorized"] is False
    assert all(doc["publication_authorized"] is False for doc in (plan,source,custody,terminal,completion,bank,fixture))
    rows=plan["read_only_source_bindings"]
    fixture_root=ROOT.with_name(ROOT.name+"-fixture-v1")
    def restore(value):
        return value.replace(str(fixture_root),str(ROOT))
    assert len(rows)==7 and len({row["destination"] for row in rows})==7
    for real, tested in zip(rows,scope["bindings"],strict=True):
        assert real==tested|{"destination":restore(tested["destination"])}
        assert all(real[k]==v for k,v in identity(Path(real["path"])).items())
    snapshot=next(row for row in rows if row["kind"]=="bootstrap")
    assert all(snapshot[k]==custody[k] for k in ("path","sha256","device","inode")) and snapshot["size"]==custody["bytes"]
    override, mounted=map(document,(plan["slot_ranges"],scope["slot_ranges"]))
    assert override["schema"]==mounted["schema"]=="jetstreamer-local-slot-ranges-overrides-v1"
    assert override["entries"]==[r|{"path":restore(r["path"])} for r in mounted["entries"]]
    ranges=[r for r in rows if r["kind"]=="raw-slot-range"]
    assert [(r["epoch"],r["path"],r["sha256"]) for r in override["entries"]]==[(e,r["destination"],r["sha256"]) for e,r in zip((263,264),ranges,strict=True)]
    assert plan["argv"]==[restore(x) for x in scope["argv"]]
    env={k:restore(v) for k,v in scope["environment"].items()}
    for key,refkey in (("JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST","path"),("JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256","sha256")):
        assert env[key]==scope["slot_ranges"][refkey]
        env[key]=plan["slot_ranges"][refkey]
    assert env==plan["environment"]
    cap=plan["placement_basis"]
    assert (cap["replay_tree_bytes"],cap["sampling_bytes"],cap["producer_ram_bytes"],cap["guard_ram_bytes"],cap["terminal_ram_bytes"])==(384*GIB,10*GIB,144*GIB,GIB,2*GIB)
    def put(name,data):
        bound=save(state/name,data)
        return bound|{"path":str(STATE/name)}
    extent=put("recorded-extent.json", dict(schema="foundation-epoch264-114141852-retained-recorded-extent-v1",source=plan["source"],recorded_start_slot=FIRST,recorded_end_slot=LAST,recorded_positions=13316,recorded_poh_blocks=12600,recorded_skips=716,indexed_bytes=14630977057,overlap_positions=6770,new_positions=6546,warmup_positions=0,warmup_blocks=0,publication_authorized=False))
    archive=str(ROOT/"output/epoch-264-slots-114128537-114141852.jet")
    assert "--horizon-output="+archive in plan["argv"]
    profile={k:old[k] for k in ("properties","ext4_layout_helper","readonly_directories","runtime_maximum_seconds","disk_bytes_evidence","guard_ram_bytes","terminal_ram_bytes","startup_controller_ram_bytes","producer_ram_bytes","filesystem_device","filesystem_guard_sampling_allowance_bytes","scratch_fstype","kernel_tree_quota","tmpfs_bytes","swap_bytes")}
    profile.update(schema="foundation-epoch264-114141852-retained-disk-runtime-profile-v1",epoch=264,run_root=str(ROOT),state=str(STATE),unit=UNIT,guard_unit=GUARD,guard_timer=GUARD+".timer",terminal_unit=TERMINAL,guard=scope["guard"],slots=[FIRST,LAST],first_slot=FIRST,recorded_first_slot=FIRST,last_slot=LAST,bootstrap_slot=FIRST-1,expected_positions=13316,expected_poh_blocks=12600,expected_recorded_positions=13316,expected_recorded_poh_blocks=12600,expected_warmup_positions=0,expected_warmup_blocks=0,expected_terminal_accounts_hash=source["terminal_accounts_hash"],expected_terminal_blockhash=source["terminal_blockhash"],expected_restored_write_cursor=cold["next_write_version"],retained_predecessor_write_cursor=retained["next_write_version"],archive=archive,prepared_source=plan["source"],source=plan["source"],extent=extent,previous_profile=plan["previous_profile"],exact_disk_namespace_fixture=fixture_ref,fixture_pid1_drain=fixture_ref,bootstrap_bank_witness=freeze,predecessor_terminal=plan["predecessor_terminal"],predecessor_poh_drain=plan["predecessor_full_poh_drain"],readonly_bindings=rows,disk_bytes_whole_tree=384*GIB,placement_home_bytes=394*GIB+(128<<20),cpu_selection={"producer":list(range(6)),"guard":6,"terminal":7},guard_cpu=6,terminal_cpu=7,exclusive_cpus=list(range(8))+list(range(64,72)),retained_input_bytes_to_transfer=0,production_admitted=False,publication_authorized=False)
    for k in ("argv","environment","node","worker","slot_ranges","bootstrap_custody","checkpoint_names"):profile[k]=plan[k]
    profile["properties"] = dict(profile["properties"], AllowedCPUs="0-5", CPUAffinity="0-5")
    profile.update(normalized_history_accepted=False,expected_cold_bootstrap=cold,
        required_warm_seam=source["overlap"]["checkpoint"],new_positions=6546,new_blocks=6300,new_skips=246,
        strict_overlap_required=dict(source["overlap"],raw_write_start=182944945730,raw_write_end_exclusive=182977348015))
    prof=put("profile.json",profile)
    pre=put("preflight.json",dict(schema="foundation-epoch264-114141852-retained-disk-preflight-v1",profile=prof,first_slot=FIRST,last_slot=LAST,restored_bank=freeze,bootstrap_custody=plan["bootstrap_custody"],predecessor_terminal=plan["predecessor_terminal"],predecessor_poh_drain=plan["predecessor_full_poh_drain"],verified_predecessor=prior["completion"],exact_disk_namespace_fixture=fixture_ref,fixture_pid1_drain=fixture_ref,qualified_namespace_stdout=fixture["stdout"],fixture_inputs=scope["bindings"],fixture_scope=fixture["scope"],fixture_slot_ranges=scope["slot_ranges"],slot_ranges=plan["slot_ranges"],native_mount_and_cli_preflight_passed=True,worker_started=False,production_admitted=False,publication_authorized=False))
    return {"profile":prof,"preflight":pre,"extent":extent}


if __name__=="__main__":
    import sys
    assert __debug__ and os.geteuid()==0 and len(sys.argv)==6 and sys.argv[1]=="render"
    stage=Path(sys.argv[2]);assert stage.is_dir() and stage.resolve()==stage and stage.stat().st_uid==0
    print(json.dumps(render(stage, *sys.argv[3:])))
