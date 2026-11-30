"""Price the next epoch 162 interval with the shared physical reserve and sibling growth."""

from hashlib import file_digest
import json
import math
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]

from following_prepare import need, read, reference

ROOT = Path("/var/lib/jetstreamer/horizon_runtime_data")
PHYSICAL_REVISION = "edb6ccdc6"
PHYSICAL_SHA256 = "e2cfb5ce65882d1148afbc4459ea30ecb332ae5ab7e98738703d6540aa9a19ae"
BOUNDARY = (70_054_025, 70_061_148)
UNIT = "horizon-qualify-162-eleventh-replay-20261130-v1.service"
NATIVE_START = "7d4958e842da4a758f6c1cdc7b36dcc5"
NATIVE_DONE = "7ad2d189f7e94e70a38c781354912448"
GIB = 1 << 30
MIB = 1 << 20
CANDIDATE = 3 * GIB + 64 * MIB
INTERVALS = tuple(
    ROOT / f"epoch162-{name}/split-v1/TERMINAL.json"
    for name in (
        "sixth-replay-20261128-v1", "seventh-replay-20261129-v1",
        "eighth-replay-20261129-v1", "ninth-replay-20261130-v1",
        "tenth-replay-20261130-v1",
    )
)


def overlap_history(paths=INTERVALS, boundary=BOUNDARY):
    intervals = []
    maximum = 0
    for path in paths:
        pin = reference(path)
        closed = read(pin)
        held = read(closed["held"])
        grant = read(closed["grant"])
        manifest = closed["archive"]["typed_manifest"]
        first, last = (manifest[name]["slot"] for name in ("bootstrap", "terminal"))
        unit = held["producer_unit"]
        invocation = held["producer_invocation_id"]
        need(closed["private_checkpoint_matched"] and not closed["canonical_writes"]
             and not closed["complete_epoch"] and not closed["resource_credit_bytes"]
             and grant["held"] == closed["held"] and grant["iid"] == invocation
             and last >= first + 1 and manifest["output_slot_start"] == first + 1
             and manifest["output_slot_count"] == last - first
             and (not intervals or intervals[-1]["terminal_slot"] == first),
             "different contiguous 162 checkpoint custody")
        logs = subprocess.check_output(["/usr/bin/journalctl", "--no-pager", "-q", "-o", "json",
              "_PID=1", "_UID=0", "UNIT="+unit, "INVOCATION_ID="+invocation,
              "MESSAGE_ID="+NATIVE_START, "MESSAGE_ID="+NATIVE_DONE], text=True, timeout=15)
        start, end = map(json.loads, logs.splitlines())
        need(start["MESSAGE_ID"] == NATIVE_START and end["MESSAGE_ID"] == NATIVE_DONE
             and start["_BOOT_ID"] == end["_BOOT_ID"] == held["boot_id"].replace("-", "")
             and all(end.get(key) == value for key, value in closed["pid1"].items()),
             "different 162 manager start or terminal")
        micros = int(end["__MONOTONIC_TIMESTAMP"]) - int(start["__MONOTONIC_TIMESTAMP"])
        need(micros > 0, "invalid 162 interval duration")
        seconds = math.ceil(micros / 1_000_000)
        scaled = max(seconds, math.ceil(seconds * (boundary[1] - boundary[0]) / (last - first)))
        maximum = max(maximum, scaled)
        intervals.append(dict(bootstrap_slot=first, terminal_slot=last, terminal=pin,
                              unit=unit, invocation=invocation, seconds=seconds,
                              start_cursor=start["__CURSOR"], exit_cursor=end["__CURSOR"]))
    return dict(seconds=math.ceil(maximum / 300) * 300,
                positions=boundary[1] - boundary[0], comparisons=intervals)


def auxiliaries(core, q):
    claims = {}
    for name, row in q.items():
        if (name.startswith("publication") and name.endswith("_allocation")
                and isinstance(row, dict) and row.get("charged")):
            if core["service_state"](row["unit"])["ActiveState"] == "active":
                need(row["archive_scratch_bytes"] == 0 and row["metadata_bytes"] >= 0,
                     "unpriced live publication scratch")
                claims[row["unit"]] = row["metadata_bytes"]
    prep = q["fifth143_preparation"]
    need(prep["future_home_bytes"] == prep["future_compiler_bytes"] + prep["future_control_bytes"]
         + prep["future_bootstrap_bytes"] and prep["physical_compiler_bytes"] >= 0,
         "unbound fifth 143 preparation")
    claims["fifth_143_preparation"] = prep["future_home_bytes"]
    releases = q["closed_167_suballocations"]
    for name, owner in releases["phases"].items():
        if owner["phase"] != "terminal":
            claims[owner["unit"]] = releases[name]["home_evidence_bytes"]
    rotation = q["epoch157_lanej_rotation"]
    if rotation["holder"]:
        claims["epoch157_rotation"] = rotation["sublease"]["home_bytes"]
    return claims


def calculate(physical, q, profile, *, held_invocation=None, unit=UNIT, boundary=BOUNDARY, predecessor=None):
    with physical.open("rb") as artifact:
        need(file_digest(artifact, "sha256").hexdigest() == PHYSICAL_SHA256,
             "different shared physical model")
    core = runpy.run_path(str(physical))
    need(profile["home_image"] == 3 * GIB and profile["control"] == 64 * MIB
         and profile["combined_ram"] == 55 * GIB and profile["producer_memory_max"] == 54 * GIB
         and profile["guard_memory_max"] == GIB and profile["swap_bytes"] == 0
         and profile["scratch_bytes"] == 36 * GIB and profile["producer_cpu_micros"] == 2_000_000
         and profile["guard_cpu_micros"] == 1_000_000,
         "different capped 162 profile")
    paths = INTERVALS
    if predecessor is not None:
        path = Path(predecessor["path"])
        need(reference(path) == predecessor, "different preceding checkpoint closure")
        paths = (*paths, path)
    comparison = overlap_history(paths, boundary)
    need(comparison["comparisons"][-1]["terminal_slot"] == boundary[0], "unclosed preceding interval")
    now = time.time()
    need(0 <= now-q["recorded_unix_seconds"] <= 90 and not q["preparation_only"]
         and not q["resource_credit_bytes"] and q["available_ram"] - q["required_ram"] == q["ram_margin"],
         "incomplete native roster")
    fleet = read(q["fleet"])
    inventory = core["century_reserve"](fleet)
    census = q["base_169"]["native"]["observed_actors"]
    need(len({row["epoch"] for row in census}) == len(census), "overlapping native replay owners")
    active, candidate = [], CANDIDATE
    own = [row for row in census if row["epoch"] == 162]
    need(not own if held_invocation is None else len(own) == 1 and own[0]["unit"] == unit
         and own[0]["invocation_id"] == held_invocation, "unexpected active 162 claim")
    for row in census:
        measured = core["live_budget"](row, q, fleet, now, comparison["seconds"])
        if row["epoch"] == 162:
            need(measured["cap"] == CANDIDATE and measured["minimum_free"] == inventory["minimum"],
                 "held 162 guard or cap differs from the range reserve")
            candidate = measured["remaining_cap"]
        else:
            active.append(measured)
    claims = auxiliaries(core, q)
    own_floor, admission_floor, required = core["physical_floor"](inventory, candidate, claims, active)
    fs = os.statvfs("/home/sol")
    available = min(q["available_home"], fs.f_bavail * fs.f_frsize)
    return dict(guard_floor=own_floor, live_floor=admission_floor, required_home=required,
                available_home=available, home_margin=available-required, candidate=candidate,
                active=active, auxiliaries=claims, inventory=inventory, overlap=comparison,
                source_revision=PHYSICAL_REVISION, range=boundary,
                fits=bool(available >= required and q["ram_margin"] >= 0))
