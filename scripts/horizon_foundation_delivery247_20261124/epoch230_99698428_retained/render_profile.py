"""Render staged metadata for native preflight after the exact retained namespace drains."""
import argparse
import copy
import hashlib
import json
import os
import re
from pathlib import Path

V = Path("/var/lib/jetstreamer")
KIT = V / "horizon230-99698428-retained-workerless-dec12-v1"
STATE = V / "horizon230-99698428-retained-disk-dec12-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-230-99698428-retained-v1")
FIXTURE = ROOT.with_name(ROOT.name + "-fixture-v1")
FIRST, END = 99665645, 99698428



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
    assert drain["schema"] == "foundation-230-99698428-retained-namespace-drain-v1"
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
    extent = dict(schema="foundation-epoch230-99698428-retained-recorded-extent-v1", source=plan["source_prospect"],
        recorded_start_slot=FIRST,recorded_end_slot=END,recorded_positions=32784,recorded_poh_blocks=31100,
        recorded_skips=1684,indexed_bytes=26682150578,warmup_positions=0,warmup_blocks=0,
        overlap_positions=23727,new_positions=9057,publication_authorized=False)
    prof = copy.deepcopy(old)
    bindings=[dict(r,destination=relocated(r["destination"])) for r in plan["bindings"]]
    aliases=[dict(r,destination=relocated(r["destination"])) for r in plan["metadata_aliases"]]
    prof.update(schema="foundation-epoch230-99698428-retained-disk-runtime-profile-v1",
        unit="horizon-qualify-230-99698428-retained-disk-v1.service",guard_unit="horizon-230-99698428-retained-disk-protective-v1",
        terminal_unit="epoch230-99698428-retained-disk-terminal-v1.service",state=str(STATE),run_root=str(ROOT),slots=[FIRST, END],
        last_slot=END,expected_positions=32784,expected_recorded_positions=32784,expected_poh_blocks=31100,expected_recorded_poh_blocks=31100,
        expected_terminal_blockhash=prospect["target_blockhash"],expected_terminal_accounts_hash="DCqUXsRBPb7XEmsXFNkCu737g1cbgKD5aN36rWvtQWiJ",
        recorded_first_slot=FIRST,archive=str(ROOT/f"output/epoch-230-slots-{FIRST}-{END}.jet"),argv=list(map(relocated,plan["argv"])),
        environment={k:relocated(v) for k,v in plan["environment"].items()},source=plan["source_prospect"],prepared_source=plan["source_prospect"],
        extent=ref("recorded-extent.json",extent),fixture_pid1_drain=drain_ref,exact_disk_namespace_fixture=drain_ref,
        predecessor_terminal=closure["terminal"],predecessor_poh_drain=closure["drain"],
        checkpoint_names=plan["checkpoint_names"],readonly_bindings=bindings,metadata_aliases=aliases,
        strict_overlap_required={**prospect["overlap"], "first": FIRST, "last": 99689371,"raw_write_start":117325814527,"raw_write_end_exclusive":prospect["seam"]["next_write_version"]},
        required_warm_seam=prospect["seam"],expected_cold_bootstrap=prospect["cold"],
        earlier_intermediate_checkpoint=old["intermediate_checkpoint"], intermediate_checkpoint=prospect["intermediate"], predecessor_full_poh=closure["full_poh"], predecessor_strict_overlap=closure["strict_overlap"],
        predecessor_completion=closure["completion"], source_compiler_acceptance=plan["source_compiler_acceptance"],
        normalized_history_accepted=False,new_positions=9057,new_blocks=8600,new_skips=457,cpu_selection={"producer":list(range(32,38)),"guard":46,"terminal":47},
        guard_cpu=46,terminal_cpu=47,exclusive_cpus=[*range(32,38),46,47,*range(96,102),110,111])
    prof["properties"].update(AllowedCPUs="32-37",CPUAffinity="32-37")
    old_root = old["run_root"]
    prof["readonly_directories"] = [v.replace(old_root, str(ROOT)) for v in old["readonly_directories"]]
    prf=ref("profile.json",prof)
    proof=dict(schema="foundation-epoch230-99698428-retained-disk-preflight-v1",profile=prf,first_slot=FIRST,last_slot=END,
        restored_bank=packet["bank"],bootstrap_custody=prospect["bootstrap_custody"],predecessor_terminal=prof["predecessor_terminal"],
        predecessor_poh_drain=prof["predecessor_poh_drain"],verified_predecessor=closure["completion"],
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
