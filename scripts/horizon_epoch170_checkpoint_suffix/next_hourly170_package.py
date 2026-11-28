"""Seal the next private 170 package and bind the workerless namespace proof."""
import argparse
import json
import os
from pathlib import Path
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import next_hourly170 as first_route
import hourly170_from_73787145 as following
from following_prepare import SEALER_SHA, git, need, read, reference, save, seal

ROOT = first_route.ROOT
INTERFACE = ROOT/"NEXT_HOURLY_WRITER_INTERFACE.json"


def local(name, root=ROOT):
    path = root/name
    ref = reference(path)
    need(path.resolve(strict=True) == path and path.stat().st_uid == 0, "unsafe local receipt " + name)
    return read(ref), ref


def checkpoint_proofs(source, route, *, install=False):
    if route is not following:
        return source
    need(source["pins"] == route.PAIR and source["route"] == route.UNIT
         and tuple(p["slot"] for p in source["endpoints"]) == route.SLOTS,
         "different checkpoint proof scope")
    directory = route.ROOT/"checkpoint-proofs-v1"
    plan = route.ROOT/"CHECKPOINT_PROOFS_PLAN.json"
    inputs, endpoints = {}, []
    for point in source["endpoints"]:
        slot = point["slot"]
        vote = read(point["vote"])
        name = f"reference-{slot}.json"
        inputs[name] = point["vote"]
        inputs[f"metadata-{slot}.json"] = point["metadata"]
        for field in ("block", "finalized_transaction", "native_decode"):
            inputs[f"{field}-{slot}.json"] = vote[field]
        endpoints.append(dict(point, vote=dict(path=str(directory/name), sha256=point["vote"]["sha256"])))
    if install:
        seal(directory, {name: (Path(ref["path"]), 0o444) for name, ref in inputs.items()}, plan)
    receipt = reference(directory/"deployment-seal-receipt.json")
    proof = read(receipt)
    need(proof["destination"] == str(directory) and proof["sealer_sha256"] == SEALER_SHA
         and proof["plan_sha256"] == reference(plan)["sha256"]
         and len(proof["members"]) == len(inputs)
         and {m["name"]: (m["source"], m["sha256"], m["mode"]) for m in proof["members"]}
             == {name: (ref["path"], ref["sha256"], "0444") for name, ref in inputs.items()},
         "sealed checkpoint proofs differ from the original pins")
    for name, original in inputs.items():
        path = directory/name
        info = path.lstat()
        need(path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode)
             and (info.st_uid, info.st_gid, info.st_nlink, stat.S_IMODE(info.st_mode)) == (0, 0, 1, 0o444)
             and reference(path)["sha256"] == original["sha256"], "changed sealed checkpoint proof " + name)
    return dict(source, endpoints=endpoints, checkpoint_proofs=receipt)


def package(custody_ref, predecessor_ref, staged_ref, route=first_route):
    root = route.ROOT
    os.umask(0o077)
    source = route.source()
    predecessor, stage = read(predecessor_ref), read(staged_ref)
    terminal = route.predecessor(predecessor["closed_comparison"],source["endpoints"][0])
    need(terminal == predecessor["actual_terminal"] and stage["predecessor"] == predecessor_ref
         and stage["no_replay_started"] and not stage["release_created"],
         "mismatched sealed predecessor or empty layout")
    static, ready = local("STATIC_GUARD_READY.json", root)
    need(stage["static_guard"] == ready and read(static["source"]) == source
         and [row["status"] for row in static["checks"]] == [0,1,1,1]
         and not static["worker_executed"], "different static gate or guard")
    bootstrap = route.local_bootstrap(custody_ref,source["endpoints"][0])
    source = checkpoint_proofs(source, route, install=True)
    source.update(predecessor=predecessor_ref, staged_layout=staged_ref,
                  closed_comparison=predecessor["closed_comparison"], preceding_terminal=terminal,
                  bootstrap=bootstrap, bootstrap_custody=custody_ref,
                  checkpoint_names="".join(p["name"]+"\n" for p in source["endpoints"]))
    body = route.service(source,bootstrap["path"])
    destination = root/"package"
    if destination.exists():
        receipt = reference(destination/"deployment-seal-receipt.json")
        members = read(receipt)["members"]
        need(read(receipt)["destination"] == str(destination)
             and all(reference(destination/row["name"])["sha256"] == row["sha256"] for row in members)
             and read(reference(destination/"source.json")) == source
             and (destination/route.UNIT).read_text() == body, "different existing sealed successor")
        return dict(package=receipt,source=reference(destination/"source.json"),
                    provenance=reference(destination/"PROVENANCE.json"),
                    service=reference(destination/route.UNIT),no_worker_started=True)
    repo = Path(__file__).resolve().parents[2]
    revision = git(repo,"rev-parse","HEAD").decode().strip()
    git(repo,"merge-base","--is-ancestor",revision,"origin/account-updates")
    files = {Path(route.__file__).name, "next_hourly170.py", "next_hourly170_package.py", "following_prepare.py", "closed_successor.py"}
    if route.UNIT == "horizon-qualify-170-from-73787145-ram-20261128-v1.service":
        files.add("hourly170_from_73780397.py")
    for name in sorted(files):
        path = Path(__file__).with_name(name).resolve()
        need(git(repo,"show",f"{revision}:{path.relative_to(repo)}") == path.read_bytes(),
             "unpublished package source " + name)

    staging = root/"package-source-v1"
    staging.mkdir(mode=0o700,exist_ok=True)
    need(staging.resolve(strict=True) == staging and staging.stat().st_uid == 0
         and not staging.stat().st_mode & 0o077, "foreign staging")
    source_ref = save(staging/"source.json",source)
    from closed_successor import persist
    persist(staging/"epoch-hashes.txt",source["checkpoint_names"].encode())
    persist(staging/route.UNIT,body.encode())
    source_proof = save(staging/"PROVENANCE.json",dict(source_revision=revision,static=ready,
        source=source_ref,predecessor=predecessor_ref,custody=custody_ref))
    members = {name:(staging/name,0o444) for name in ("source.json","epoch-hashes.txt",route.UNIT,"PROVENANCE.json")}
    for name in ("gate","guard"):
        tool = Path(static[name]["path"])
        need(reference(tool) == static[name], "changed static " + name)
        members[name] = tool,0o555
    receipt = seal(root/"package",members,root/"PACKAGE_PLAN.json")
    return dict(package=receipt,source=reference(root/"package/source.json"),
                provenance=source_proof, service=reference(root/"package"/route.UNIT), no_worker_started=True)


def document(preflight_ref, route=first_route):
    root = route.ROOT
    preflight = read(preflight_ref)
    source, src = local("package/source.json", root)
    stage = read(source["staged_layout"])
    spec = reference(root/"package"/route.UNIT)
    deploy = reference(root/"package/deployment-seal-receipt.json")
    namespaces = read(preflight["namespace"])
    need(preflight["source"] == src and preflight["service"] == spec and preflight["seal"] == deploy
         and preflight["scope"] == [source["first"],source["last"]] and preflight["route_accepted"]
         and not preflight["worker_executed"] and namespaces["report"]["private_mounts"]
         and namespaces["report"]["scratch"]["bytes"] == source["scratch_noswap_tmpfs"]
         and namespaces["report"]["limits"]["memory.max"] == str(source["producer_memory"])
         and namespaces["no_host_scratch_payload"] and stage["no_replay_started"],
         "different workerless namespace or exact source preflight")
    expected = checkpoint_proofs(route.source(), route)
    need(all(source.get(key) == value for key, value in expected.items()), "sealed source belongs to another route")
    old = read(expected["previous"])
    profile = dict(old["profile"], bootstrap=source["endpoints"][0]["slot"], first=source["first"],
        last=source["last"], positions=source["positions"], checkpoints=[source["endpoints"][1]["name"]],
        host_unit=route.UNIT, sealed_package=deploy, namespace=preflight["namespace"])
    guard = route.UNIT.replace("-qualify-","-guard-")
    run = Path(source["run"])
    return dict(schema="horizon-170-next-hourly-writer-interface-v1", profile=profile, source_packet=src,
        previous_interface=expected["previous"], predecessor=source["predecessor"], retained_comparison=source["closed_comparison"],
        staged_layout=source["staged_layout"], following_input=dict(single_copy=True, archive=source["bootstrap"],
            custody=source["bootstrap_custody"]), expected_producer_unit=route.UNIT, expected_guard_unit=guard,
        expected_guard_timer=guard.replace(".service",".timer"), bootstrap=profile["bootstrap"],
        first_new_slot=source["first"], last=source["last"], run=str(run), log=str(run/"producer.log"),
        barrier=str(root/"barrier/allow"), guard_receipts=str(root/"guard-receipts"),
        namespace=preflight["namespace"], source_preflight=preflight_ref,
        guard_sha=reference(root/"package/guard")["sha256"], guard_seal=deploy,
        actor_path=str(root/"SUCCESSOR_ACTOR.json"), release_path=str(root/"SUCCESSOR_RELEASE.json"),
        plan_path=str(root/"ACTUAL_GUARD_PLAN.json"), enrollment_path=str(root/"WRITER_ENROLLMENT.json"),
        no_worker_started=True, publication_authorized=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase",choices=("seal","interface"))
    parser.add_argument("path")
    parser.add_argument("sha256")
    parser.add_argument("--bootstrap-slot", type=int, choices=(73_773_645, 73_780_397, 73_787_145), default=73_773_645)
    args = parser.parse_args()
    route = first_route
    if args.bootstrap_slot == 73_780_397:
        import hourly170_from_73780397 as route
    elif args.bootstrap_slot == 73_787_145:
        import hourly170_from_73787145 as route
    root = route.ROOT
    pin = dict(path=args.path,sha256=args.sha256)
    if args.phase == "seal":
        result = package(pin, reference(root/"PREDECESSOR_READY.json"), reference(root/"STAGED_LAYOUT.json"), route)
    else:
        result = save(root/"NEXT_HOURLY_WRITER_INTERFACE.json", document(pin, route))
    print(json.dumps(result,sort_keys=True))
