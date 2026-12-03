"""Stage a guarded epoch 147 interval after both input receipts arrive."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fourth_hourly_inputs as inputs
import fourth_hourly_profile as candidate
import successor_admission as shared
import production_profile as production

CONTROL = inputs.RUN.with_name(inputs.RUN.name + "-control-v1")
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
need = inputs.need


def published_source(route):
    identity = shared.revision()
    repo = Path(identity["repository"])
    files = [Path(__file__).resolve(), Path(route.__file__), Path(candidate.__file__)]
    if route.NAME == "eighth-hourly":
        files.append(HERE / "seventh_hourly_inputs.py")
    for path in files:
        need(path.read_bytes() == shared.git(repo, "show", f"{identity['commit']}:{path.relative_to(repo)}"),
             "unpublished epoch 147 stage input " + path.name)
    return identity["commit"]


def prepare_directories(run, control):
    shared.private_directory(run, 1001, 1003, 0o700)
    for name in ("output", "private", "scratch", "temp"):
        path = run / name
        shared.private_directory(path, 1001, 1003, 0o700)
        need(not any(path.iterdir()), "epoch 147 workspace already contains " + name)
    shared.private_directory(control, 0, 0, 0o711)
    for name, mode in (("control-v1", 0o755), ("guard-receipts", 0o700)):
        path = control / name
        shared.private_directory(path, 0, 0, mode)
        need(not any(path.iterdir()), "epoch 147 control already contains " + name)


def namespace(plan, route, control):
    nonce = str(time.time_ns())
    ordinal = route.NAME.removesuffix("-hourly")
    unit = f"horizon-147-{ordinal}-namespace-{nonce}.service"
    fixture = dict(plan, unit=unit)
    fixture_pin = shared.immutable(control / f"NAMESPACE_PROFILE_{nonce}.json", fixture, exposed=True)
    props = production.properties(fixture, Path(fixture_pin["path"]), control / "control-v1")
    props.remove(f"RuntimeMaxSec={fixture['runtime_seconds']}")
    props.append("RuntimeMaxSec=30s")
    command = ["/usr/bin/systemd-run", "--quiet", "--wait", "--pipe", "--collect", "--service-type=exec",
               "--unit=" + unit, *["--property=" + value for value in props],
               "--", "/usr/bin/python3", "-IB", str(production.PROGRAM), "probe", fixture_pin["sha256"]]
    report = json.loads(subprocess.check_output(command, text=True, timeout=55))
    need(report["profile_sha256"] == fixture_pin["sha256"] and not report["producer_executed"]
         and report["projected_inputs"] == len(plan["mounts"]) == 7
         and report["runtime_scope"] == [route.BOOT + 1, route.LAST], "different namespace probe result")
    return fixture_pin, report


def guard_plan(route, control, profile):
    held = route.read(route.ACTOR)
    template = route.read(held["guard_plan"])
    need(template["unit"] == route.UNIT and template["invocation_id"] == route.PREDECESSOR
         and template["worker_root"] == str(route.PRIOR_RUN)
         and template["receipt_directory"] == str(route.PRIOR_CONTROL / "guard-receipts")
         and template["maximum_root_physical_bytes"] == profile["scratch_with_output_bytes"]
         and profile["unit"] == route.NEXT_UNIT and profile["root"] == str(route.RUN),
         "different predecessor guard or successor guard scope")
    return dict(template, unit=route.NEXT_UNIT, invocation_id="a" * 32,
                worker_root=str(route.RUN), receipt_directory=str(control / "guard-receipts"))


def stage(route=inputs, profile=candidate.profile):
    revision = published_source(route)
    control = route.RUN.with_name(route.RUN.name + "-control-v1")
    scope = profile()
    plan = scope["profile"]
    need(plan["unit"] == route.NEXT_UNIT and plan["root"] == str(route.RUN)
         and (plan["first"], plan["last"]) == (route.BOOT + 1, route.LAST),
         "different epoch 147 replay scope")
    route.drain()
    shared.vacant(route.NEXT_UNIT)
    prepare_directories(route.RUN, control)
    namespace_path = route.BASE / (route.NAME.upper().replace("-", "_") + "_NAMESPACE.json")
    if namespace_path.exists():
        namespace_proof = route.read(route.exact_file(namespace_path))
        need(namespace_proof["accepted_inputs"] == scope
             and namespace_proof["report"]["profile_sha256"] == namespace_proof["fixture_profile"]["sha256"]
             and not namespace_proof["report"]["producer_executed"], "different retained namespace proof")
        route.read(namespace_proof["fixture_profile"])
    else:
        fixture, report = namespace(plan, route, control)
        namespace_proof = dict(source=revision, accepted_inputs=scope, fixture_profile=fixture,
                               fixture_sha256=fixture["sha256"], report=report)
    ns = shared.immutable(namespace_path, namespace_proof)
    profile_pin = shared.immutable(control / "PRODUCTION_PROFILE_V1.json", plan, exposed=True)
    guard = shared.immutable(control / "GUARD_STATIC_V1.json", guard_plan(route, control, plan))
    validation = json.loads(shared.first.command(
        *map(str, shared.first.guard_command(Path(guard["path"]))), "--validate-plan-only"))
    need(validation["validated"] and validation["plan_sha256"] == guard["sha256"]
         and validation["unit"] == route.NEXT_UNIT and not validation["producer_signaled"]
         and not validation["replay_launch_authorized"], "native checkpoint static guard refused")
    qa = shared.immutable(control / "PRODUCTION_GUARD_QA_V1.json", dict(
        profile=profile_pin, guard_plan=guard, guard_validation=validation, namespace=ns,
        predecessor=scope["predecessor_prefix"], worker_started=False))
    return dict(profile=profile_pin, guard_qa=qa, predecessor=scope["predecessor_prefix"], namespace=ns)


def fifth_profile():
    import fifth_hourly_inputs as fifth

    checkpoints = fifth.pin(fifth.BASE / "qualification-checkpoints.txt",
                            "d3c80c940c8de23b98a48388806c1899a824a94bea9dbd11472c91c78bbea08b")
    return candidate.profile_for_window(fifth, checkpoints, "horizon-147-fourth-hourly-independent-prefix-acceptance-v1")


def sixth_profile():
    import sixth_hourly_inputs as sixth

    source = sixth.pin(sixth.BASE / "SOURCE.json",
                       "5ff2ac82b26584a2fd882039f99978aba0b233893cfdda83629fef3b9ce025db")
    need(sixth.exact_file(source["path"]) == source, "different sealed sixth-hourly source")
    checkpoints = sixth.pin(sixth.BASE / "qualification-checkpoints.txt",
                            "ea2ec30b965b125918d6594f4aa8e9549cc075abf954bc8b681d161dbdc3977f")
    return candidate.profile_for_window(sixth, checkpoints, "horizon-147-fifth-hourly-independent-prefix-acceptance-v1")


def seventh_profile():
    import seventh_hourly_inputs as seventh

    source = seventh.pin(seventh.BASE / "SOURCE.json",
                         "1ec461be4f13f4d8bd8abcaf992ab9ec88866139fca1e74946bc38a6232c7985")
    need(seventh.exact_file(source["path"]) == source, "different sealed seventh-hourly source")
    checkpoints = seventh.pin(seventh.BASE / "qualification-checkpoints.txt",
                               "2f939a552b7fdd031bd65eb8f6a028cf2015a65f2f77a7bf1c920b39e7aea957")
    return candidate.profile_for_window(seventh, checkpoints, "horizon-147-sixth-hourly-independent-prefix-acceptance-v1")


def eighth_profile():
    import eighth_hourly_inputs as eighth

    source = eighth.root_pin(eighth.BASE / "SOURCE.json")
    need(eighth.read(source) == eighth.source(), "different sealed eighth-hourly source")
    checkpoints = eighth.root_pin(eighth.BASE / "qualification-checkpoints.txt", 0o444)
    return candidate.profile_for_window(eighth, checkpoints, "horizon-147-seventh-hourly-independent-prefix-acceptance-v1")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    window = parser.add_mutually_exclusive_group()
    window.add_argument("--fifth-hourly", action="store_true")
    window.add_argument("--sixth-hourly", action="store_true")
    window.add_argument("--seventh-hourly", action="store_true")
    window.add_argument("--eighth-hourly", action="store_true")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact replay evidence owner")
    os.umask(0o077)
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if args.fifth_hourly:
            import fifth_hourly_inputs

            result = stage(fifth_hourly_inputs, fifth_profile)
        elif args.sixth_hourly:
            import sixth_hourly_inputs

            result = stage(sixth_hourly_inputs, sixth_profile)
        elif args.seventh_hourly:
            import seventh_hourly_inputs

            result = stage(seventh_hourly_inputs, seventh_profile)
        elif args.eighth_hourly:
            import eighth_hourly_inputs

            result = stage(eighth_hourly_inputs, eighth_profile)
        else:
            result = stage()
        print(json.dumps(result, sort_keys=True), flush=True)
