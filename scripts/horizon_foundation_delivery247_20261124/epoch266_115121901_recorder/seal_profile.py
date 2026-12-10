"""Bind epoch 266's corrected recorder to its existing eight-field Bank and verified sources."""
import argparse
import hashlib
import json
import os
from pathlib import Path

BASE = Path("/var/lib/jetstreamer")
OLD = BASE / "horizon266-115121901-standalone-disk-v1"
STATE = BASE / "horizon266-115121901-recorder-disk-v1"
IMAGES = BASE / "horizon266-115121901-recorder-workerless-dec10-v1"
FIXTURE = BASE / "horizon266-115121901-recorder-workerless-dec10-v2"
BUILD = BASE / "horizon266-115121901-generic-parent-cargo-dec10-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-266-115121901-recorder-v1")
UNIT = "horizon-qualify-266-115121901-recorder-disk-v1.service"
GUARD = "horizon-266-115121901-recorder-disk-protective-v1"
TERMINAL = "epoch266-115121901-recorder-disk-terminal-v1.service"
GIB = 1 << 30
FIRST, LAST = 115_114_664, 115_121_901
IDENTITY = ("device", "inode", "size", "ctime_ns", "mtime_ns")

def reference(path):
    path = Path(path)
    with path.open("rb") as stream:
        return {"path": str(path), "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}

def checked(path, digest):
    item = reference(path)
    assert item["sha256"] == digest, path
    return item

def document(item):
    assert reference(item["path"]) == item
    return json.loads(Path(item["path"]).read_bytes())

def identity(path):
    stat = Path(path).stat()
    return dict(zip(IDENTITY, (stat.st_dev, stat.st_ino, stat.st_size, stat.st_ctime_ns, stat.st_mtime_ns), strict=True))

def profile():
    previous = checked(OLD / "profile.json", "c4f235b6daece19bb278e32b61121bbca6cb051c10723fe520728d628f306b3b")
    result = document(previous)
    build_ref = checked(BUILD / "verified-drain.json", "10debe44c78edf0dfe59995e27eb45484d6ba3bcd6b3b78c5f9a7b506e007075")
    build = document(build_ref)
    assert build["effective_node_features"] == [] and build["tests_passed"] and build["cargo_artifact_readback"]["all_declared_files_verified"]
    fixture_ref = checked(FIXTURE / "verified-drain.json", "9576ab5a404a94890123fd7882826145154d9076a78c951d7b765f68eee71b28")
    fixture = document(fixture_ref)
    scope = document(fixture["fixture_scope"])["profile"]
    assert fixture["fixture_drained"] and fixture["namespace_preflight_passed"] and not fixture["worker_started"]
    assert scope["run_root"] == str(ROOT) and (scope["first_slot"],scope["last_slot"]) == (FIRST,LAST)
    native = document(fixture["stdout"])
    assert native["kernel_worker_execve_errno"] == "EACCES" and native["worker_exec_mount_noexec"] and not native["worker_started"]
    node, worker = reference(IMAGES / "node"), reference(IMAGES / "worker")
    assert node["sha256"] == build["parent"]["sha256"] and worker["sha256"] == result["worker"]["sha256"] == build["worker"]["sha256"]
    assert native["bound_worker_source_sha256"] == worker["sha256"] and native["capability"]["runtime_profile"] == "solana-v1.8.11"
    shared = checked(STATE / "compiled-source.json", "539e5d28860ba2e1c7df93b3f721f3c3720177de6693fd09713dba1a56a8b62d")
    assert document(shared)["native_verification"] == build_ref
    for name in ("source", "guard", "checkpoint_names", "bootstrap_custody", "predecessor_terminal", "predecessor_poh_drain", "predecessor_overlap", "continuity", "bootstrap_bank_witness"):
        assert reference(result[name]["path"]) == result[name]
    bank = document(result["bootstrap_bank_witness"])
    bank_scope = json.loads((BASE / "horizon266-115121901-bootstrap-bank-v2/scope.json").read_bytes())
    assert bank["producer_drained"] and bank["guard_drained"] and bank_scope["worker_sha256"] == worker["sha256"]
    trial = bank["result"]
    assert trial["comparison"]["consensus_match"] and not trial["comparison"]["differing_consensus_fields"]
    assert trial["replay_entries_processed"] == 0 and trial["checkpoint"]["slot"] == FIRST-1
    assert trial["checkpoint"]["next_write_version"] == 188099809422 and trial["reference"] == result["restored_bank_reference"]
    assert trial["reference"]["next_write_version"] == 188061772358
    old_root = result["run_root"]
    bindings = scope["readonly_bindings"].copy()
    assert len(bindings) == 5
    for row in bindings:
        assert identity(row["path"]) == {key: row[key] for key in IDENTITY}
    worker_dest = ROOT / "ledger/historical-worker"
    bindings.append(dict(kind="worker", destination=str(worker_dest), **worker, **identity(worker["path"])))
    env = {k: v.replace(old_root, str(ROOT)) for k,v in result["environment"].items()}
    env["JETSTREAMER_HISTORICAL_WORKER_V1_8_11"] = str(worker_dest)
    props = dict(result["properties"], AllowedCPUs="56-61", CPUAffinity="56-61")
    proposal = dict(result["placement_proposal"], producer_cpus=list(range(56,62)), guard_cpu=62, terminal_cpu=63, disk_bytes_whole_tree=256*GIB)
    assert result["expected_positions"] == LAST-FIRST+1 and result["expected_poh_blocks"] == 6700
    result.update(schema="foundation-epoch266-115121901-recorder-disk-runtime-profile-v1",state=str(STATE),run_root=str(ROOT),unit=UNIT,
        guard_unit=GUARD,guard_timer=GUARD+".timer",terminal_unit=TERMINAL,archive=result["archive"].replace(old_root,str(ROOT)),argv=scope["argv"],
        environment=env,node=node,worker=worker,readonly_bindings=bindings,cpu_selection=dict(producer=list(range(56,62)),guard=62,terminal=63),
        guard_cpu=62,terminal_cpu=63,exclusive_cpus=list(range(56,64))+list(range(120,128)),disk_bytes_whole_tree=256*GIB,
        placement_home_bytes=(256+8)*GIB+(128<<20),properties=props,placement_proposal=proposal,previous_profile=previous,
        source_revision=build["revision"],compiled_source=build_ref,merged_source=shared,producer_deployment=build_ref,guard_fixture=fixture_ref,
        fixture_pid1_drain=fixture_ref,exact_disk_namespace_fixture=fixture_ref,namespace_fixture=fixture_ref)
    return result

def preflight(p):
    fixture = document(p["exact_disk_namespace_fixture"])
    prev = document(checked(OLD/"preflight.json","9c92f7ab9d11384ac28227d1e4edf56458136078b282ecfcffadb5c9028ce73e"))
    assert prev["native_mount_and_cli_preflight_passed"] and not prev["worker_started"]
    previous_terminal = document(p["predecessor_terminal"])
    assert previous_terminal["state"] == "local-segment-committed" and previous_terminal["guard_drained"]
    assert document(p["continuity"])["bank_restore_drain"] == p["bootstrap_bank_witness"]
    prior_failure = reference(OLD/"terminal.json")
    failed = document(prior_failure)
    assert failed["state"] == "failed-needs-repair" and failed["guard_drained"] and failed["producer_drained"]
    observed=[dict(destination=row["destination"],identity=identity(row["path"])) for row in p["readonly_bindings"]]
    prev.update(schema="foundation-epoch266-115121901-recorder-disk-preflight-v1",profile=reference(STATE/"profile.json"),
        exact_disk_namespace_fixture=p["exact_disk_namespace_fixture"],guard_fixture=p["exact_disk_namespace_fixture"],fixture_inputs=observed,
        qualified_namespace_stdout=fixture["stdout"],compiled_source=p["compiled_source"],original_failed_terminal=prior_failure,
        original_worker_bank_reused=True,source_revision=p["source_revision"],kernel_worker_execve_errno="EACCES")
    return prev

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight",action="store_true")
    parser.add_argument("--seal",action="store_true")
    args=parser.parse_args()
    assert os.geteuid()==0 and __debug__
    obj=profile()
    if args.preflight:
        assert obj == document(reference(STATE/"profile.json"))
        obj=preflight(obj)
    target=STATE / ("preflight.json" if args.preflight else "profile.json")
    data=(json.dumps(obj,sort_keys=True,indent=2)+"\n").encode()
    if args.seal:
        with target.open("xb") as f:
            os.fchown(f.fileno(),0,1000);os.fchmod(f.fileno(),0o440);f.write(data);f.flush();os.fsync(f.fileno())
        print(json.dumps(reference(target)))
    else:print(data.decode(),end="")

if __name__=="__main__":main()
