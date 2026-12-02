"""Stage epoch 147's third-hourly launch inputs after namespace qualification."""

import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import successor_admission as previous
import third_hourly_inputs as inputs
import third_hourly_profile as candidate

CONTROL = inputs.RUN.with_name(inputs.RUN.name + "-control-v1")
NAMESPACE = inputs.pin(inputs.BASE / "THIRD_HOURLY_NAMESPACE_1796215503676697365.json",
                       "b1a9203ad95170af06b93d66d47ed93cd278ec2b8db7026c26a253726c14056c")
STATIC = inputs.pin(inputs.BASE / "THIRD_HOURLY_STATIC_ACCEPTED.json",
                    "9c3c3d9de8f3f65fddb2d96439caf5b215573c5dfbc058cbb4e6a10cfd7149ef")
TERMINAL = inputs.pin(inputs.BASE / "PREFIX_TERMINAL.json",
                      "e50405d9f6d3d1b3433cc6fbcb309c09695ff8c6f5252e5db206d778fb842475")


def bindings():
    profile = candidate.profile()
    namespace, static, prefix, terminal = map(inputs.read, (NAMESPACE, STATIC, candidate.PREFIX, TERMINAL))
    report, validation = namespace["report"], static["guard_validation"]
    plan = profile["profile"]
    guard = inputs.read(static["guard_plan"])
    exit_record = terminal["terminal"]["pid1"]
    inputs.need(namespace["accepted_inputs"] == profile and static["bootstrap"] == candidate.BOOTSTRAP
                and static["predecessor"] == candidate.PREFIX and prefix["terminal"] == TERMINAL
                and exit_record["INVOCATION_ID"] == inputs.PREDECESSOR and exit_record["UNIT"] == inputs.UNIT
                and exit_record["_PID"] == "1" and exit_record["MESSAGE_ID"] == inputs.DONE
                and static["profile"]["path"] == str(CONTROL / "PRODUCTION_PROFILE_V1.json")
                and inputs.read(static["profile"]) == plan and not static["worker_started"],
                "different independently verified third-hourly inputs")
    inputs.need(report["profile_sha256"] == namespace["fixture_sha256"] and not report["producer_executed"]
                and report["runtime_scope"] == [inputs.BOOT + 1, inputs.LAST]
                and report["projected_inputs"] == len(plan["mounts"]) == 7
                and report["limits"] == {"memory.max": str(plan["producer_memory_bytes"]), "memory.swap.max": "0",
                                         "cpu.max": "50000 100000", "pids.max": "256"}
                and validation["validated"] and validation["plan_sha256"] == static["guard_plan"]["sha256"]
                and validation["unit"] == guard["unit"] == inputs.NEXT_UNIT
                and guard["worker_root"] == str(inputs.RUN)
                and guard["receipt_directory"] == str(CONTROL / "guard-receipts")
                and guard["maximum_root_physical_bytes"] == plan["scratch_with_output_bytes"]
                and not validation["replay_launch_authorized"], "different third-hourly guard or native namespace")
    inputs.drain()
    previous.vacant(inputs.NEXT_UNIT)
    return dict(profile=static["profile"], guard_plan=static["guard_plan"], guard_validation=validation,
                namespace=NAMESPACE, predecessor=candidate.PREFIX, worker_started=False)


def stage(scope):
    repo = HERE.parents[1]
    revision = previous.git(repo, "rev-parse", "HEAD").decode().strip()
    previous.git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for member in (__file__, candidate.__file__, inputs.__file__, previous.__file__):
        path = Path(member).resolve()
        inputs.need(path.read_bytes() == previous.git(repo, "show", f"{revision}:{path.relative_to(repo)}"),
                    "third-hourly staging source changed")
    return previous.immutable(CONTROL / "PRODUCTION_GUARD_QA_V1.json", scope)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "stage"))
    args = parser.parse_args()
    inputs.need(os.geteuid() == 0 and __debug__, "use the exact replay evidence owner")
    os.umask(0o077)
    scope = bindings()
    print(json.dumps(stage(scope) if args.mode == "stage" else scope, sort_keys=True), flush=True)
