"""Render staged metadata for native preflight after the exact retained namespace drains."""
import argparse
import copy
import hashlib
import json
import os
import re
from pathlib import Path

V = Path("/var/lib/jetstreamer")
KIT = V / "horizon230-99689371-retained-workerless-dec12-v2"
STATE = V / "horizon230-99689371-retained-disk-dec12-v2"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-230-99689371-retained-v2")
FIXTURE = ROOT.with_name(ROOT.name + "-fixture-v1")
FIRST, END = 99665645, 99689371



def read(ref):
    path = Path(ref["path"])
    assert path.resolve() == path and path.is_file() and path.stat().st_size < 4 << 20
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == ref["sha256"], path
    return json.loads(raw)


FAILED_STATE = V / "horizon230-99689371-retained-disk-dec12-v1"
FAILED_UNIT = "horizon-qualify-230-99689371-retained-disk-v1.service"
FAILED_INVOCATION = "1d77cf51874f4131bfee8d78491abc84"
FAILED_GUARD_INVOCATION = "6063ff5872704ff68d0ec707233b0792"
FAILURE_RECEIPTS = {
    "terminal": {"path": str(FAILED_STATE/"terminal.json"), "sha256": "baa8bf9f5257946f9f4b8045a317ce50c087a045949b3801335a10eeab5d4e0a"},
    "intent": {"path": str(FAILED_STATE/"guard-receipts/stop-intent.json"), "sha256": "d2e45338b58858db2d6acd3d91f1f003316dcae0ba532f612c568c7d3629e04e"},
    "drain": {"path": str(FAILED_STATE/"guard-receipts/stop-completion.json"), "sha256": "dc809f02df685d1b098da858218b4309d89a9735ebc45bc4b154c33bd29fbe93"},
}


def resource_failure():
    terminal, intent, drain = (read(FAILURE_RECEIPTS[k]) for k in ("terminal", "intent", "drain"))
    assert terminal["unit"] == FAILED_UNIT and terminal["state"] == "failed-needs-repair"
    assert terminal["last_slot"] == END and terminal.get("private_output") is None
    assert terminal["guard_drained"] and terminal["producer_drained"] and not terminal["publication_authorized"]
    assert terminal["invocation_id"] == intent["producer_invocation_id"] == drain["producer_invocation_id"] == FAILED_INVOCATION
    assert intent["reason"] == intent["sample"]["trip_reason"] == "root-physical-budget"
    assert intent["sample"]["guard_invocation_id"] == FAILED_GUARD_INVOCATION
    assert intent["sample"]["root_physical_observation"]["conservative_physical_bytes"] == 206803169280
    assert intent["sample"]["maximum_root_physical_bytes"] == 192 << 30
    assert drain["intent"] == FAILURE_RECEIPTS["intent"]["path"] and drain["plan_sha256"] == intent["plan_sha256"]
    assert drain["terminal"]["active"] == "inactive" and drain["terminal"]["pid"] == 0 and drain["terminal"]["cgroup"] == ""
    assert drain["scratch_deleted"] is False and drain["r2_mutations"] is False
    return FAILURE_RECEIPTS


def material(member, digest):
    return {"path": str(KIT / member), "sha256": digest}


def evidence(drain, scope, observed, sample, plan):
    assert all(drain[k] is True for k in ("guard_drained", "producer_drained"))
    assert all(drain[k] is False for k in ("worker_started", "production_admitted", "publication_authorized"))
    assert drain["schema"] == "foundation-230-99689371-retained-namespace-drain-v1"
    assert drain["node"] == plan["node"] and drain["worker"] == plan["worker"]
    assert drain["invocation"] == observed["invocation"] == sample["producer_invocation_id"]
    assert re.fullmatch("[a-f0-9]{32}", drain["invocation"])
    assert drain["guard_invocation"] == sample["guard_invocation_id"]
    assert drain["pid1_success_cursor"].startswith("s=") and drain["guard_pid1_success_cursor"].startswith("s=")
    assert sample["trip_reason"] is None and sample["workers"] == [] and sample["producer_stop_enabled"]
    assert observed["kernel_worker_execve_errno"] == "EACCES" and observed["bound_worker_noexec"] and observed["returncode"] == 1
    assert observed["readonly_inputs"] == 4 and observed["uid1000_input_opens"] and observed["metadata_readonly_noexec"]
    assert observed["worker_started"] is False and observed["worker_source_sha256"] == plan["worker"]["sha256"]
    assert observed["metadata_aliases"] == plan["metadata_aliases"]
    assert all(scope[k] == v for k, v in plan.items()) and scope["source"]["prospect"] == plan["source_prospect"]


def render(drain_sha):
    drain_ref = material("verified-drain.json", drain_sha)
    drain = read(drain_ref)
    scope, observed, guard_sample = (read(drain[k]) for k in ("scope", "stdout", "guard"))
    plan_ref = scope["source"]["plan"]
    assert plan_ref["path"] == str(KIT / "namespace-plan.json")
    seal = json.loads((KIT / "deployment-seal-receipt.json").read_bytes())
    [member] = [r for r in seal["members"] if r["name"] == "namespace-plan.json"]
    assert member["sha256"] == plan_ref["sha256"]
    plan = read(plan_ref)
    evidence(drain, scope, observed, guard_sample, plan)
    prospect = read(plan["source_prospect"])
    assert plan["source_prospect"] == material("source-candidate.json", plan["source_candidate"]["sha256"])
    packet = read(prospect["source_inputs"])
    old = read(packet["profile"])
    closure = prospect["closed_predecessor"]
    prior = read(closure["terminal"])
    bank = read(packet["bank"])
    assert prior["private_output"]["bootstrap_checkpoint"] == prospect["cold"] == bank["result"]["checkpoint"]
    assert prior["private_output"]["terminal_checkpoint"] == prospect["seam"]
    assert all(old[k] == plan[k] for k in ("node", "worker", "guard"))
    assert old["bootstrap_custody"] == prospect["bootstrap_custody"]
    assert prospect["intermediate"] == old["required_warm_seam"]
    def relocated(s):
        return s.replace(str(FIXTURE),str(ROOT))
    extent = dict(schema="foundation-epoch230-99689371-retained-recorded-extent-v1", source=plan["source_prospect"],
        recorded_start_slot=FIRST,recorded_end_slot=END,recorded_positions=23727,recorded_poh_blocks=22500,
        recorded_skips=1227,indexed_bytes=19400465774,warmup_positions=0,warmup_blocks=0,
        overlap_positions=15540,new_positions=8187,publication_authorized=False)
    prof = copy.deepcopy(old)
    bindings=[dict(r,destination=relocated(r["destination"])) for r in plan["bindings"]]
    aliases=[dict(r,destination=relocated(r["destination"])) for r in plan["metadata_aliases"]]
    prof.update(schema="foundation-epoch230-99689371-retained-disk-runtime-profile-v1",
        unit="horizon-qualify-230-99689371-retained-disk-v2.service",guard_unit="horizon-230-99689371-retained-disk-protective-v2",
        terminal_unit="epoch230-99689371-retained-disk-terminal-v2.service",state=str(STATE),run_root=str(ROOT),slots=[FIRST, END],
        last_slot=END,expected_positions=23727,expected_recorded_positions=23727,expected_poh_blocks=22500,expected_recorded_poh_blocks=22500,
        expected_terminal_blockhash=prospect["target_blockhash"],expected_terminal_accounts_hash="2n92BMm9XpfsVwGnjYawRvfKcnpJiGbd9WAsx4JRniMN",
        recorded_first_slot=FIRST,archive=str(ROOT/f"output/epoch-230-slots-{FIRST}-{END}.jet"),argv=list(map(relocated,plan["argv"])),
        environment={k:relocated(v) for k,v in plan["environment"].items()},source=plan["source_prospect"],prepared_source=plan["source_prospect"],
        extent=ref("recorded-extent.json",extent),fixture_pid1_drain=drain_ref,exact_disk_namespace_fixture=drain_ref,
        predecessor_terminal=closure["terminal"],predecessor_poh_drain=closure["drain"],
        checkpoint_names=plan["checkpoint_names"],readonly_bindings=bindings,metadata_aliases=aliases,
        strict_overlap_required={**prospect["overlap"], "first": FIRST, "last": 99681184,"raw_write_start":117325814527,"raw_write_end_exclusive":prospect["seam"]["next_write_version"]},
        required_warm_seam=prospect["seam"],expected_cold_bootstrap=prospect["cold"],
        intermediate_checkpoint=prospect["intermediate"], predecessor_full_poh=closure["full_poh"], predecessor_strict_overlap=closure["strict_overlap"],
        predecessor_completion=closure["completion"], source_compiler_acceptance=plan["source_compiler_acceptance"],
        normalized_history_accepted=False,new_positions=8187,new_blocks=7800,new_skips=387,cpu_selection={"producer":list(range(32,38)),"guard":46,"terminal":47},
        guard_cpu=46,terminal_cpu=47,exclusive_cpus=[*range(32,38),46,47,*range(96,102),110,111])
    prof["properties"].update(AllowedCPUs="32-37",CPUAffinity="32-37")
    old_root = old["run_root"]
    prof["readonly_directories"] = [v.replace(old_root, str(ROOT)) for v in old["readonly_directories"]]
    prof["retry_after"] = resource_failure()
    prof["disk_bytes_whole_tree"] = 288 << 30
    prof["placement_home_bytes"] = prof["disk_bytes_whole_tree"] + prof["filesystem_guard_sampling_allowance_bytes"] + prof["disk_bytes_evidence"]
    assert prof["placement_home_bytes"] == (298 << 30) + (128 << 20)
    assert prof["archive"] == str(ROOT / "output/epoch-230-slots-99665645-99689371.jet")
    assert all(Path(m["destination"]).is_relative_to(ROOT) for m in prof["readonly_bindings"])
    prf=ref("profile.json",prof)
    proof=dict(schema="foundation-epoch230-99689371-retained-disk-preflight-v1",profile=prf,first_slot=FIRST,last_slot=END,
        restored_bank=packet["bank"],bootstrap_custody=prospect["bootstrap_custody"],predecessor_terminal=prof["predecessor_terminal"],
        predecessor_poh_drain=prof["predecessor_poh_drain"],verified_predecessor=closure["completion"],
        compiled_source=prof["compiled_source"],fixture_pid1_drain=drain_ref,exact_disk_namespace_fixture=drain_ref,
        qualified_namespace_stdout=drain["stdout"],fixture_inputs=scope["bindings"],fixture_scope=drain["scope"],
        native_mount_and_cli_preflight_passed=True,worker_started=False,production_admitted=False,publication_authorized=False)
    proof["retry_after"] = prof["retry_after"]
    return {"recorded-extent.json":extent,"profile.json":prof,"preflight.json":proof}


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2)+"\n").encode()


def ref(name, value):
    return {"path": str(STATE/name), "sha256": hashlib.sha256(encode(value)).hexdigest()}


if __name__ == "__main__":
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("fixture_drain_sha")
    args.add_argument("stage",type=Path)
    a=args.parse_args()
    assert __debug__ and os.geteuid()==0 and re.fullmatch("[0-9a-f]{64}",a.fixture_drain_sha)
    assert a.stage.is_absolute() and a.stage.resolve()==a.stage and not a.stage.exists()
    members=render(a.fixture_drain_sha)
    a.stage.mkdir(mode=0o700)
    for name,val in members.items():
        with (a.stage/name).open("xb") as f:
            os.fchmod(f.fileno(),0o400);f.write(encode(val));f.flush();os.fsync(f.fileno())
    print(json.dumps({key:ref(key,val) for key,val in members.items()},sort_keys=True))
