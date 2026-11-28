"""Prepare the final adjacent interval in the sealed epoch 170 checkpoint packet."""
import argparse
import json
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import next_hourly170 as prior
from following_prepare import ROOT as RUNTIME, need, read, reference


PREVIOUS = prior.ROOT
ROOT = RUNTIME / "epoch170-from-73780397-ram-20261128-v1"
DEST = ROOT
SCOPE = dict(path=str(PREVIOUS / "NEXT_HOURLY_WRITER_INTERFACE.json"),
             sha256="e0e29124718eeb7d630559b27704ff989b768c49944ff3912564ab0087e33359")
PACKAGE = dict(path=str(PREVIOUS / "package/deployment-seal-receipt.json"),
               sha256="c3a498deb08276dc001881bd9f9119edc596cc81106d50dec7faaa80751a69a9")
IID = "2f29696f86564cc092152ddad1567ae3"
SLOTS = (73_780_397, 73_787_145)
GENERATIONS = (1_634_787_462_637_589, 1_634_787_462_972_552)
LENGTHS = (2_145_581_770, 2_147_838_670)
ALIAS = "/run/horizon-170-from-73780397-v1"
OLD_ALIAS = prior.ALIAS
UNIT = "horizon-qualify-170-from-73780397-ram-20261128-v1.service"


def source():
    scope = read(SCOPE)
    previous = read(scope["source_packet"])
    endpoints = prior.checkpoint_endpoints(SLOTS, GENERATIONS, LENGTHS)
    profile = scope["profile"]
    need(profile["sealed_package"] == PACKAGE and scope["last"] == SLOTS[0]
         and profile["checkpoints"] == [endpoints[0]["name"]]
         and previous["endpoints"][-1] == endpoints[0] and previous["pins"] == prior.PIN_SEAL,
         "different adjacent checkpoint or predecessor")
    run = Path(scope["run"]).with_name("from-73780397-to-73787145-ram-v1")
    return dict(schema="horizon-170-adjacent-hourly-source-v1", previous=SCOPE, pins=prior.PIN_SEAL,
                preceding_invocation=IID, route=UNIT, run=str(run), alias=ALIAS,
                first=SLOTS[0]+1, last=SLOTS[1], positions=SLOTS[1]-SLOTS[0], endpoints=endpoints,
                producer_memory=profile["producer_memory_bytes"], scratch_noswap_tmpfs=profile["scratch_noswap_tmpfs_bytes"],
                home_tree_cap=profile["new_home_total_bytes"], guard_memory=profile["guard_memory_bytes"],
                control_home=profile["new_control_bytes"], archive_publication_authorized=False,
                replay_launch_authorized=False)


def service(packet, snapshot_path):
    return hourly_service(packet, snapshot_path, SCOPE, PACKAGE, prior.ALIAS, PREVIOUS, DEST)


def hourly_service(packet, snapshot_path, prior_scope, prior_package, old_alias, old_root, new_root):
    scope = read(prior_scope)
    member = prior.sealed_member(prior_package, scope["expected_producer_unit"])
    body = Path(member["path"]).read_text()
    alias = packet["alias"]
    old_snapshot = read(scope["following_input"]["custody"])["destination"]
    old_bind = f"BindReadOnlyPaths={old_snapshot}:{old_alias}/{Path(old_snapshot).name}"
    start, end = packet["endpoints"]
    description = f"from slot {scope['bootstrap']} through {scope['last']}"
    need(body.count(old_bind) == body.count(description) == 1 and Path(snapshot_path).name == start["name"],
         "unexpected preceding bootstrap or service")
    body = body.replace(old_bind, f"BindReadOnlyPaths={snapshot_path}:{alias}/{start['name']}")
    body = body.replace(description, f"from slot {start['slot']} through {end['slot']}")
    body = body.replace(scope["run"], packet["run"]).replace(str(old_root)+"/", str(new_root)+"/")
    body = body.replace(old_alias+"/", alias+"/")
    need(scope["run"] not in body and str(old_root)+"/" not in body and old_alias+"/" not in body
         and f"ExecStart={alias}/gate\n" in body and f"MemoryMax={packet['producer_memory']}\n" in body,
         "service retained predecessor storage or changed its native limits")
    return body


def predecessor(comparison, endpoint):
    exit_ref = reference(PREVIOUS / "hourly-exit/PID1_EXIT.json")
    return prior.predecessor(comparison, endpoint, scope_ref=SCOPE, exit_ref=exit_ref, invocation=IID)


def local_bootstrap(custody, endpoint):
    return prior.local_bootstrap(custody, endpoint, generation=GENERATIONS[0])


def prepare(closed_sha, exit_sha, custody):
    packet = source()
    comparison = dict(path=str(PREVIOUS/"HOURLY_CLOSED_COMPARISON.json"),sha256=closed_sha)
    exit_ref = dict(path=str(PREVIOUS/"hourly-exit/PID1_EXIT.json"),sha256=exit_sha)
    first, last = packet["endpoints"]
    terminal = prior.predecessor(comparison,first,scope_ref=SCOPE,exit_ref=exit_ref,invocation=IID)
    bootstrap = prior.local_bootstrap(custody,first,generation=GENERATIONS[0])
    return packet | dict(previous_native_exit=exit_ref, closed_comparison=comparison,
                         preceding_terminal=terminal, bootstrap=bootstrap, bootstrap_custody=custody,
                         service=service(packet,bootstrap["path"]),checkpoint_names=first["name"]+"\n"+last["name"]+"\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--previous-close',nargs=2,metavar=('COMPARISON_SHA256','PID1_EXIT_SHA256'))
    parser.add_argument('--custody',nargs=2,metavar=('PATH','SHA256'))
    args=parser.parse_args()
    if args.previous_close or args.custody:
        need(args.previous_close and args.custody,"supply the closed comparison, native exit and bootstrap custody together")
        result=prepare(*args.previous_close,dict(zip(('path','sha256'),args.custody,strict=True)))
    else:
        result=source()
    print(json.dumps(result,sort_keys=True))
