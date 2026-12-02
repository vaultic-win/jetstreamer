"""Stage the guarded fourth epoch 147 interval after both input receipts arrive."""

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


def published_source():
    identity = shared.revision()
    repo = Path(identity["repository"])
    files = (Path(__file__).resolve(), Path(inputs.__file__), Path(candidate.__file__))
    for path in files:
        need(path.read_bytes() == shared.git(repo, "show", f"{identity['commit']}:{path.relative_to(repo)}"),
             "unpublished epoch 147 stage input " + path.name)
    return identity["commit"]


def prepare_directories():
    shared.private_directory(inputs.RUN, 1001, 1003, 0o700)
    for name in ("output", "private", "scratch", "temp"):
        path = inputs.RUN / name
        shared.private_directory(path, 1001, 1003, 0o700)
        need(not any(path.iterdir()), "epoch 147 workspace already contains " + name)
    shared.private_directory(CONTROL, 0, 0, 0o711)
    for name, mode in (("control-v1", 0o755), ("guard-receipts", 0o700)):
        path = CONTROL / name
        shared.private_directory(path, 0, 0, mode)
        need(not any(path.iterdir()), "epoch 147 control already contains " + name)


def namespace(plan):
    nonce = str(time.time_ns())
    unit = f"horizon-147-fourth-namespace-{nonce}.service"
    fixture = dict(plan, unit=unit)
    fixture_pin = shared.immutable(CONTROL / f"NAMESPACE_PROFILE_{nonce}.json", fixture, exposed=True)
    props = production.properties(fixture, Path(fixture_pin["path"]), CONTROL / "control-v1")
    props.remove(f"RuntimeMaxSec={fixture['runtime_seconds']}")
    props.append("RuntimeMaxSec=30s")
    command = ["/usr/bin/systemd-run", "--quiet", "--wait", "--pipe", "--collect", "--service-type=exec",
               "--unit=" + unit, *["--property=" + value for value in props],
               "--", "/usr/bin/python3", "-IB", str(production.PROGRAM), "probe", fixture_pin["sha256"]]
    report = json.loads(subprocess.check_output(command, text=True, timeout=55))
    need(report["profile_sha256"] == fixture_pin["sha256"] and not report["producer_executed"]
         and report["projected_inputs"] == len(plan["mounts"]) == 7
         and report["runtime_scope"] == [inputs.BOOT + 1, inputs.LAST], "different namespace probe result")
    return fixture_pin, report


def stage():
    revision = published_source()
    scope = candidate.profile()
    plan = scope["profile"]
    need(plan["unit"] == inputs.NEXT_UNIT and plan["root"] == str(inputs.RUN)
         and (plan["first"], plan["last"]) == (inputs.BOOT + 1, inputs.LAST),
         "different epoch 147 replay scope")
    inputs.drain()
    shared.vacant(inputs.NEXT_UNIT)
    prepare_directories()
    namespace_path = inputs.BASE / "FOURTH_HOURLY_NAMESPACE.json"
    if namespace_path.exists():
        namespace_proof = inputs.read(inputs.exact_file(namespace_path))
        need(namespace_proof["accepted_inputs"] == scope
             and namespace_proof["report"]["profile_sha256"] == namespace_proof["fixture_profile"]["sha256"]
             and not namespace_proof["report"]["producer_executed"], "different retained namespace proof")
        inputs.read(namespace_proof["fixture_profile"])
    else:
        fixture, report = namespace(plan)
        namespace_proof = dict(source=revision, accepted_inputs=scope, fixture_profile=fixture,
                               fixture_sha256=fixture["sha256"], report=report)
    ns = shared.immutable(namespace_path, namespace_proof)
    profile = shared.immutable(CONTROL / "PRODUCTION_PROFILE_V1.json", plan, exposed=True)
    held = inputs.read(inputs.ACTOR)
    template = inputs.read(held["guard_plan"])
    static = dict(template, unit=inputs.NEXT_UNIT, invocation_id="a" * 32,
                  worker_root=str(inputs.RUN), receipt_directory=str(CONTROL / "guard-receipts"))
    guard = shared.immutable(CONTROL / "GUARD_STATIC_V1.json", static)
    validation = json.loads(shared.first.command(
        *map(str, shared.first.guard_command(Path(guard["path"]))), "--validate-plan-only"))
    need(validation["validated"] and validation["plan_sha256"] == guard["sha256"]
         and validation["unit"] == inputs.NEXT_UNIT and not validation["producer_signaled"]
         and not validation["replay_launch_authorized"], "native fourth checkpoint static guard refused")
    qa = shared.immutable(CONTROL / "PRODUCTION_GUARD_QA_V1.json", dict(
        profile=profile, guard_plan=guard, guard_validation=validation, namespace=ns,
        predecessor=scope["predecessor_prefix"], worker_started=False))
    return dict(profile=profile, guard_qa=qa, predecessor=scope["predecessor_prefix"], namespace=ns)


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "use the exact replay evidence owner")
    os.umask(0o077)
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        print(json.dumps(stage(), sort_keys=True), flush=True)
