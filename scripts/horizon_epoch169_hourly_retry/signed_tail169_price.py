"""Quote the final signed epoch 169 replay against current measured overlap."""
import os
from pathlib import Path
import runpy
import time

from types import SimpleNamespace

tail = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("signed_tail169_account.py"))))


def geometry(whole, checked, phase, invocation=None, *, barrier=None):
    tail.need(phase in ("prestart", "postguard"), "unknown signed-tail admission phase")
    launch = tail.launch_profile(checked, barrier if phase == "prestart" else None)
    lane = whole[tail.ACCOUNT]
    owner = lane["owner"]
    tail.prechecked_reservation(whole)
    tail.need(lane["charged"] and lane["additional_home"] == lane["remaining_output"] + tail.CONTROL
              and lane["additional_ram"] == lane["additional_cpu"] == lane["resident_bytes"] == 0,
              "signed tail did not inherit the existing compute reservation")
    if phase == "prestart":
        tail.need(owner is None and lane["phase"] == "precharged" and invocation is None,
                  "signed tail is already occupied")
    else:
        tail.need(owner and lane["enrollment"] and lane["writer_enrolled"] and lane["phase"] == "held"
                  and owner["invocation_id"] == invocation and not owner["release"],
                  "foreign signed-tail held invocation")
    path = Path(__file__).with_name("physical169_73437750.py")
    physical = runpy.run_path(str(path))
    common = physical["common"]
    fleet = checked(whole["fleet"])
    tail.predecessor(checked, fleet)
    scope = checked(tail.PREVIOUS_INTERFACE)["scope"]
    actors = whole["base_169"]["native"]["observed_actors"]
    ours = [r for r in actors if r["epoch"] == 169]
    tail.need(0 <= time.time() - whole["recorded_unix_seconds"] <= 90
              and not whole["preparation_only"] and len({r["epoch"] for r in actors}) == len(actors)
              and (not ours if phase == "prestart" else len(ours) == 1
                   and ours[0]["unit"] == tail.UNIT and ours[0]["invocation_id"] == invocation),
              "stale, overlapping, or foreign signed-tail native quote")
    inventory = common["century_reserve"](fleet)
    tail.need(inventory["minimum"] == launch["guard"]["required_home_floor"],
              "current lifetime floor requires a new signed-tail native plan")
    span = physical["duration"](scope)
    lanes = [physical["sibling_budget"](r, whole, fleet, time.time(), span["seconds"])
             for r in actors if r["epoch"] != 169]
    auxiliary = physical["named_writes"](whole)
    floor, overlap, required = common["physical_floor"](inventory, lane["additional_home"], auxiliary, lanes)
    model = dict(guard_floor=floor, live_floor=overlap, required=required, inventory=inventory,
                 candidate=lane["additional_home"], active=lanes, auxiliaries=auxiliary, overlap=span,
                 maximum_scratch_per_lane=common["SCRATCH_CEILING"])
    fs = os.statvfs(tail.RUN)
    free = fs.f_bavail * fs.f_frsize
    ram = next(int(line.split()[1]) * 1024 for line in Path("/proc/meminfo").read_text().splitlines()
               if line.startswith("MemAvailable:"))
    result = physical["evaluate"](model, whole, free, ram, lane["observed_floor"], phase)
    return dict(schema="horizon-169-signed-tail-fleet-price-v1", phase=phase, unit=tail.UNIT,
                held_invocation=invocation, enrollment=lane["enrollment"], interface=tail.INTERFACE,
                donor=tail.DONOR, predecessor=tail.PREVIOUS, writer=whole["writer"], fleet=whole["fleet"],
                available_ram=ram, current_free_home=free, recorded_unix=time.time(),
                exclusive_169_lease=True, resource_credit_bytes=0, **result)
