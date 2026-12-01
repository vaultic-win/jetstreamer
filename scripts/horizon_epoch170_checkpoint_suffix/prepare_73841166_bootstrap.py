"""Restore the next epoch 170 bootstrap from the verified collected predecessor."""
import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hourly_73834369_reader_build as reader
import prepare_73800728_bootstrap as restore
import prepare_73834369_bootstrap as previous
from following_prepare import need, read, reference


PRIVATE = Path("/home/sol/.jetstreamer-private/epoch170-after-73841166-20261201-v1")
PAIR = dict(path=str(PRIVATE / "NEXT_CHECKPOINT_INPUTS.json"),
            sha256="34a5e19b88b10a6e17b399582a8817dcc0ede4d10308b972b84bea2bb0d6731c")
BOUNDS = (73_841_167, 73_847_915, 6_749)
GENERATIONS = (1_634_787_468_731_201, 1_634_787_467_215_206)
LENGTHS = (2_164_108_875, 2_167_225_937)
CONTROL, CONTROL_SHA = previous.CONTROL, previous.CONTROL_SHA
LOCK = restore.LOCK


def sources():
    pair, bindings, credentials = restore.sources(reader, PAIR, BOUNDS, GENERATIONS, LENGTHS,
                                                   CONTROL, CONTROL_SHA)
    need(pair["schema"] == "horizon-170-adjacent-authenticated-source-v1" and not pair["bootstrap_restored"]
         and read(reader.SCOPE)["last"] == pair["bootstrap"]["slot"] == BOUNDS[0] - 1
         and pair["terminal"]["slot"] == BOUNDS[1]
         and pair["predecessor_static"] == reference(reader.ROOT / "STATIC_GUARD_READY.json"),
         "different verified epoch 170 continuation")
    return pair, bindings, credentials


def predecessor(pair, bindings):
    return restore.predecessor(pair, bindings, reader)


def booking(whole, bindings, prior):
    lane = whole["hourly170_from_73834369_accounting"]
    actor = lane["actor"]
    end, drain = read(prior["custody"]), read(prior["drain"])
    grant = read(bindings["release"])
    guard = read(drain["guard_plan"])
    native = whole["base_169"]["native"]
    need(actor["phase"] == "terminal" and actor["invocation"] == reader.IID
         and actor["interface"] == lane["scope"] == reader.SCOPE
         and actor["actor"] == bindings["actor"] and actor["release"] == bindings["release"]
         and actor["native_terminal"] == end["native_producer"]["producer"]
         and actor["guard_plan"] == drain["guard_plan"] == grant["guard_plan"]
         and drain["reader_capacity_released"] and guard["invocation_id"] == reader.IID
         and lane["producer_booking_reused"] and lane["producer_memory"] == 56 << 30
         and lane["producer_memory"] == native["ram_retry_cost"]["producer_memory_max"]
         and not lane["resident_credit"] and not lane["additional_ram"]
         and not any(entry["epoch"] == 170 for entry in native["observed_actors"]),
         "different closed replay or retained booking")
    return lane


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "restore"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the adjacent restore operator")
    if args.mode == "check":
        pair, bindings, _ = sources()
        result = dict(source=PAIR, predecessor=predecessor(pair, bindings), first=pair["first"], last=pair["last"])
    else:
        result = restore.execute(sources, predecessor, PRIVATE, PAIR, CONTROL, booking, __file__)
    print(json.dumps(result, sort_keys=True), flush=True)
