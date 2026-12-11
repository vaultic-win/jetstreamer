"""Render staged metadata for native preflight after the exact retained namespace drains."""
import argparse
import copy
import hashlib
import json
import os
import re
from pathlib import Path

V = Path("/var/lib/jetstreamer")
KIT = V / "horizon230-99681184-retained-workerless-dec11-v2"
STATE = V / "horizon230-99681184-retained-disk-dec11-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-230-99681184-retained-v1")
FIXTURE = ROOT.with_name(ROOT.name + "-fixture-v2")
FIRST, END = 99665645, 99681184
PLAN_SHA = "76e07e3dce7ad45c8d13fcf024d118e68266fb8001dac087bb47e85b37a4bbfb"


def read(ref):
    path = Path(ref["path"])
    assert path.resolve() == path and path.is_file() and path.stat().st_size < 4 << 20
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == ref["sha256"], path
    return json.loads(raw)


def material(member, digest):
    return {"path": str(KIT / member), "sha256": digest}


def evidence(drain, scope, observed, sample, plan):
    assert all(drain[k] is True for k in ("guard_drained", "producer_drained"))
    assert all(drain[k] is False for k in ("worker_started", "production_admitted", "publication_authorized"))
    assert drain["schema"] == "foundation-230-99681184-retained-namespace-drain-v1"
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
    assert plan_ref == material("namespace-plan.json", PLAN_SHA)
    plan = read(plan_ref)
    evidence(drain, scope, observed, guard_sample, plan)
    prospect = read(plan["source_prospect"])
    assert plan["source_prospect"] == material("source-prospect.json", "4de1499383079c9e817edc01d07e014d92599f3115a5fb4bcb7393d0affce72c")
    old = read(prospect["predecessor"]["profile"])
    prior = read(prospect["predecessor"]["terminal"])
    bank = read(prospect["bootstrap_bank"])
    assert prior["private_output"]["bootstrap_checkpoint"] == prospect["cold_bootstrap"] == bank["result"]["checkpoint"]
    assert prior["private_output"]["terminal_checkpoint"] == prospect["required_warm_seam"]
    assert all(old[k] == plan[k] for k in ("node", "worker", "guard"))
    assert old["bootstrap_custody"] == prospect["bootstrap_custody"]
    def relocated(s):
        return s.replace(str(FIXTURE),str(ROOT))
    extent = dict(schema="foundation-epoch230-99681184-retained-recorded-extent-v1", source=plan["source_prospect"],
        recorded_start_slot=FIRST,recorded_end_slot=END,recorded_positions=15540,recorded_poh_blocks=14700,
        recorded_skips=840,indexed_bytes=12646148222,warmup_positions=0,warmup_blocks=0,
        overlap_positions=7660,new_positions=7880,publication_authorized=False)
    prof = copy.deepcopy(old)
    bindings=[dict(r,destination=relocated(r["destination"])) for r in plan["bindings"]]
    aliases=[dict(r,destination=relocated(r["destination"])) for r in plan["metadata_aliases"]]
    prof.update(schema="foundation-epoch230-99681184-retained-disk-runtime-profile-v1",
        unit="horizon-qualify-230-99681184-retained-disk-v1.service",guard_unit="horizon-230-99681184-retained-disk-protective-v1",
        terminal_unit="epoch230-99681184-retained-disk-terminal-v1.service",state=str(STATE),run_root=str(ROOT),slots=[FIRST, END],
        last_slot=END,expected_positions=15540,expected_recorded_positions=15540,expected_poh_blocks=14700,expected_recorded_poh_blocks=14700,
        expected_terminal_blockhash=prospect["target_blockhash"],expected_terminal_accounts_hash=prospect["target_snapshot_object"]["accounts_hash"],
        recorded_first_slot=FIRST,archive=str(ROOT/f"output/epoch-230-slots-{FIRST}-{END}.jet"),argv=list(map(relocated,plan["argv"])),
        environment={k:relocated(v) for k,v in plan["environment"].items()},source=plan["source_prospect"],prepared_source=plan["source_prospect"],
        extent=ref("recorded-extent.json",extent),fixture_pid1_drain=drain_ref,exact_disk_namespace_fixture=drain_ref,
        predecessor_terminal=prospect["predecessor"]["terminal"],predecessor_poh_drain=prospect["predecessor"]["drain"],
        checkpoint_names=plan["checkpoint_names"],readonly_bindings=bindings,metadata_aliases=aliases,
        strict_overlap_required={**prospect["strict_overlap"],"raw_write_start":117325814527,"raw_write_end_exclusive":117351168029},
        required_warm_seam=prospect["required_warm_seam"],expected_cold_bootstrap=prospect["cold_bootstrap"],
        normalized_history_accepted=False,new_positions=7880,new_blocks=7500,new_skips=380,cpu_selection={"producer":list(range(18,24)),"guard":24,"terminal":25},
        guard_cpu=24,terminal_cpu=25,exclusive_cpus=[*range(18,26),*range(82,90)])
    prof["properties"].update(AllowedCPUs="18-23",CPUAffinity="18-23")
    prf=ref("profile.json",prof)
    proof=dict(schema="foundation-epoch230-99681184-retained-disk-preflight-v1",profile=prf,first_slot=FIRST,last_slot=END,
        restored_bank=prospect["bootstrap_bank"],bootstrap_custody=prospect["bootstrap_custody"],predecessor_terminal=prof["predecessor_terminal"],
        predecessor_poh_drain=prof["predecessor_poh_drain"],verified_predecessor=prospect["predecessor"]["completion"],
        compiled_source=prof["compiled_source"],fixture_pid1_drain=drain_ref,exact_disk_namespace_fixture=drain_ref,
        qualified_namespace_stdout=drain["stdout"],fixture_inputs=scope["bindings"],fixture_scope=drain["scope"],
        native_mount_and_cli_preflight_passed=True,worker_started=False,production_admitted=False,publication_authorized=False)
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
