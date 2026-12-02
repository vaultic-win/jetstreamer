"""Add epoch 146's independent booking to the existing native capacity provider."""

import json
from pathlib import Path
import runpy
import subprocess

OPERATOR = None
OPERATOR_BINARY = None
UNIT = "horizon-retained-publish-146-20261202-v1.service"
CPU = 2_000_000
SHARED_MEMORY = 3008 << 20


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def account(whole, immutable):
    tool = OPERATOR_BINARY
    immutable(Path(OPERATOR["path"]), OPERATOR["sha256"])
    immutable(Path(tool["path"]), tool["sha256"])
    return json.loads(subprocess.check_output(
        [tool["path"], "account"], input=json.dumps(whole), text=True, timeout=40,
    ))


def geometry(whole):
    helper = runpy.run_path(str(Path(__file__).with_name("resume167_price.py")))
    physical = helper["measure_retained"](whole, Path(__file__).parent, epoch=146, unit=UNIT)
    booking = whole["publication146_allocation"]
    owner = booking["owner"]
    active = owner["phase"] in ("starting", "running")
    need(owner["phase"] != "transition", "epoch 146 publisher has no bound PID during transition")
    cpu = cpu_headroom(whole, candidate_unit=UNIT, candidate_micros=CPU, candidate_live=active)
    need(cpu["native_caps"] == native_limits(), "CPU owners changed during epoch 146 quote")
    if active:
        need(owner["native"]["Id"] == UNIT and owner["native"]["CPUQuotaPerSecUSec"] == "2s",
             "epoch 146 publisher CPU quota differs from its native owner")
    return dict(physical, cpu=cpu, shared_memory_allowance_bytes=SHARED_MEMORY,
                complete_cpu_micros=cpu["worst_busy_micros"] + cpu["guarded_and_prepared_micros"]
                + cpu["candidate_micros"])
