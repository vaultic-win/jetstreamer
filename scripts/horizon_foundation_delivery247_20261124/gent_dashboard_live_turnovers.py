"""Project Foundation's current retained replay and private assembly."""

from datetime import UTC, datetime
import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gent_dashboard_live_delivery_retained_227 as dashboard

BASE = Path("/var/lib/jetstreamer")
REPLAY = "horizon-qualify-227-v1625-checkpoint-retained-98241655-v1.service"
ASSEMBLY = "foundation-296-v4-private-assembly-v2.service"
ASSEMBLY_LOG = re.compile(r"epoch 296 V4 assembly wrote ([0-9]+) bytes")
previous_rows = dashboard.lane_rows


def replay_row(fleet, observer, sample):
    owner = next((row for row in fleet["active"] if (row.get("producer") or {}).get("Id") == REPLAY), None)
    if not owner or owner["epoch"] != 227 or owner["bounds"] != [98_217_356, 98_241_655]:
        return None
    producer = owner["producer"]
    invocation = producer["InvocationID"]
    claims = [claim for claim in fleet["diagnostics"] if claim["live"]
              and claim["unit"] == producer and claim["launch_invocation_id"] == invocation]
    evidence = [row["observation"] for row in observer["diagnostic_replays"]
                if row["producer_unit"] == REPLAY and row["status"] == "observed"
                and row["expected_producer_invocation_id"] == invocation]
    if len(claims) != 1 or len(evidence) != 1 or claims[0]["launch_receipt_sha256"] != owner["launch_receipt_sha256"]:
        return None
    observation = evidence[0]
    work = observation["useful_work"]
    first, last = work["first"], work["last"]
    delta = last["slot"] - first["slot"]
    age = sample.timestamp() - last["realtime_microseconds"] / 1_000_000
    if (not observation["invocation_binding_stable"] or work["journal_invocation_id"] != invocation
            or not work["sufficient_for_rates"] or not 0 <= age <= 300
            or not 98_217_356 <= first["slot"] < last["slot"] <= 98_241_655
            or delta <= 0 or delta != work["slot_delta"] or work["slots_per_second"] <= 0):
        return None
    minutes = max(1, round((98_241_655 - last["slot"]) / work["slots_per_second"] / 60))
    return {
        "epoch": 227, "state": "Progressing", "work": "Interval replay", "executing_replay": True,
        "slot": last["slot"], "slot_delta": delta, "through": 98_241_655,
        "progress_first": 98_217_356, "progress_last": 98_241_655,
        "started_at": datetime.fromtimestamp(first["realtime_microseconds"] / 1_000_000, UTC).isoformat(),
        "attention": f"Guarded replay is advancing. Private checkpoint estimate is {minutes} minutes.",
    }


def assembly_row(sample):
    state = BASE / "horizon296-v4-private-assembly-v2"
    if (state / "completion.json").exists() or not (state / "launch.json").exists():
        return None
    path = state / "launch.json"
    launch = dashboard.bound(dashboard.receipt_ref(path))
    owner = launch["owner"]
    if (launch["schema"] != "foundation-epoch296-v4-private-assembly-launch-v2"
            or launch["publication_authorized"] is not False or owner["Id"] != ASSEMBLY
            or owner["ActiveState"] != "active"):
        return None
    invocation = owner["InvocationID"]
    limit = int(sample.timestamp())
    journal = subprocess.run([
        "/usr/bin/journalctl", "-b", "--no-pager", "-o", "json", "-n", "32",
        f"--since=@{limit - 300}", f"--until=@{limit + 1}", f"_SYSTEMD_UNIT={ASSEMBLY}",
        f"_SYSTEMD_INVOCATION_ID={invocation}", f"_PID={owner['MainPID']}",
        "--grep=^epoch 296 V4 assembly wrote [0-9]+ bytes$",
    ], timeout=10, text=True, capture_output=True)
    if journal.returncode != 0:
        return None
    points = []
    for line in journal.stdout.splitlines():
        row = json.loads(line)
        when = int(row["__REALTIME_TIMESTAMP"]) / 1_000_000
        if when <= sample.timestamp() and (match := ASSEMBLY_LOG.fullmatch(row["MESSAGE"])):
            points.append((when, int(match[1])))
    if len(points) < 2:
        return None
    points.sort()
    previous_at, previous = points[0]
    latest_at, latest = points[-1]
    if latest_at <= previous_at or latest <= previous:
        return None
    size = max(latest, 230_000_000_000)
    remaining = (size - latest) * (latest_at - previous_at) / (latest - previous)
    return {
        "epoch": 296, "state": "Progressing", "work": "Private archive assembly", "executing_replay": False,
        "slot": None, "verification_delta": latest - previous, "completed_bytes": latest, "total_bytes": size,
        "attention": (f"Assembly estimate is {max(1, round(remaining / 60))} minutes from the measured output rate. "
                      "Full verification follows assembly."),
    }


def lane_rows(fleet, observer, sample, forecasts):
    rows = previous_rows(fleet, observer, sample, forecasts)
    for project in (lambda: replay_row(fleet, observer, sample), lambda: assembly_row(sample)):
        try:
            replacement = project()
        except (KeyError, ValueError, OSError, TypeError, subprocess.SubprocessError):
            continue
        if replacement is not None:
            rows = [row for row in rows if row["epoch"] != replacement["epoch"]]
            rows.append(replacement)
    return rows


if __name__ == "__main__":
    dashboard.lane_rows = lane_rows
    dashboard.publish_latest(refresh_render=True)
