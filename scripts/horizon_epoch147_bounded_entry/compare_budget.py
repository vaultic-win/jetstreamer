"""Compare the retained bounded epoch 147 envelope with an existing complete held-index booking."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aggregate_entry import PACKET, bound, check

MEASUREMENT = "5067a6e323e3f13a05f4b3b2269d4f31cd8c9b3fa2e785fc4c83dd9182e5b882"
NEIGHBOR = Path("/var/lib/jetstreamer/horizon_runtime_data/epoch146-full-local-admission-20261126-v1/FULL146_PROTECTED_PROFILE.json")
NEIGHBOR_SHA = "aa4bc64c56516e64dffcead1d3c8f3b5ad70c085e7c6b46dec02e283f019fbb6"


def percent_cpu(margin):
    check(margin.endswith("%"), "unexpected CPU quota format")
    return int(margin[:-1]) * 10_000


def compare(booking, expected):
    entry = bound(booking, expected)
    check(entry["fit"] and entry["exclusive_lock_through_exit"] and set(entry["margin"]) == {"home", "ram", "cpu"},
          "expected a complete native held-index booking")
    roster = bound(Path(entry["roster"]["path"]), entry["roster"]["sha256"])
    fleet = roster["fleet"]
    bound(Path(fleet["path"]), fleet["sha256"])
    reference = entry["physical"]["inventory"]["inventory"]
    bound(Path(reference["path"]), reference["sha256"])
    check(entry["physical"]["live_floor"] >= entry["physical"]["inventory"]["minimum"]
          and entry["physical"]["lanes"] and entry["physical"]["required"] >= entry["physical"]["live_floor"],
          "physical comparison lacks a protected roster")
    envelope = bound(PACKET / "BOUNDED147_PLACEMENT_174808.json", MEASUREMENT)
    neighbor = bound(NEIGHBOR, NEIGHBOR_SHA)
    disk = envelope["candidate_scratch_with_archive"] + envelope["candidate_control"]
    ram = envelope["candidate_producer_ram"] + envelope["candidate_guard_ram"]
    guard_cpu = percent_cpu(neighbor["guard"]["CPUQuota"])
    worker_cpu = percent_cpu(neighbor["producer"]["properties"]["CPUQuota"])
    margin = entry["margin"]
    return dict(booking_sha256=expected, roster_sha256=entry["roster"]["sha256"], fleet_sha256=fleet["sha256"],
                envelope_sha256=MEASUREMENT, neighbor_sha256=NEIGHBOR_SHA, available_after_other_bookings=margin,
                candidate_disk_bytes=disk, candidate_ram_bytes=ram, after_disk_bytes=margin["home"] - disk,
                after_ram_bytes=margin["ram"] - ram, after_adjacent_cpu_micros=margin["cpu"] - (worker_cpu + guard_cpu),
                after_worker_entry_fixture_cpu_micros=margin["cpu"] - 1_000_000,
                isolated_entry_fixture_cpu={"producer_micros": 500_000, "guard_micros": 500_000},
                sample_only=True, live_admission=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("booking", type=Path)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    print(json.dumps(compare(args.booking, args.sha256), indent=2))
