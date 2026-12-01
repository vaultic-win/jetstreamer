"""Restore the epoch 170 bootstrap after the verified 73,847,915 handoff."""
import argparse
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hourly_73841166_reader_build as reader
from following_prepare import need, read, reference
from installed_physical import compiler_disk
import prepare_73800728_bootstrap as restore
from stage_adjacent_hourly170 import PRICES, WRITERS, recent

PRIVATE = Path("/home/sol/.jetstreamer-private/epoch170-after-73847915-20261201-v1")
PAIR = dict(path=str(PRIVATE / "NEXT_CHECKPOINT_INPUTS.json"),
            sha256="dd5c0297fe51ac1995683de5c6ed4d505e926895972b1e8804f1e857e43f8f92")
CONTROL = reader.ROOT.with_name("epoch170-from-73827564-ram-20261130-v1") / "reader-control-v1/custody.py"
CONTROL_SHA = "650a18f328528383857b403747160bb31a40f6c9b53cee67fdd5e3913ba2a51f"
KEY = "hourly170_from_73841166_accounting"
LOCK = restore.LOCK


def sources():
    pair, bindings, credentials = restore.sources(reader, PAIR, (73_847_916, 73_854_775, 6860),
        (1_634_787_467_215_206, 1_634_787_466_780_308), (2_167_225_937, 2_168_886_435), CONTROL, CONTROL_SHA)
    need(pair["schema"] == "horizon-170-adjacent-authenticated-source-v1" and not pair["bootstrap_restored"]
         and read(reader.SCOPE)["last"] == pair["bootstrap"]["slot"] == pair["first"] - 1
         and pair["terminal"]["slot"] == pair["last"]
         and pair["predecessor_static"] == reference(reader.ROOT / "STATIC_GUARD_READY.json"),
         "different 170 bootstrap source or predecessor seal")
    return pair, bindings, credentials


def predecessor(pair, bindings):
    return restore.predecessor(pair, bindings, reader)


def current():
    return (recent(PRICES, r"issued-price-v([1-9][0-9]*)", True),
            recent(WRITERS, r"FAILED166_CADENCE_V([1-9][0-9]*)_ACTIVE.json", False))


def current_roster(reader, key):
    parents = current()
    (_, provider), (_, active) = parents
    price = reference(provider / "deployment-seal-receipt.json")
    writer = reference(active)
    state = read(writer)
    ready = read(state["ready"])
    program = Path(state["new"]["program"])
    whole = runpy.run_path(str(provider / "capacity.py"))["complete_roster"](False, active143_for_retry=True)
    fleet_ref = whole["fleet"]
    fleet = read(fleet_ref)
    latest = max(reader.ROOT.parent.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
                 key=lambda p: p.stat().st_mtime_ns)
    need(current() == parents and fleet_ref == reference(latest) and fleet["owner"] == "/root"
         and whole["package"] == price and whole["writer"] == writer and not whole["preparation_only"]
         and not (whole["resource_credit_bytes"] or state["producer_mutations"])
         and ready["package"] == reference(program.parent / "deployment-seal-receipt.json")
         and ready[key.removesuffix("_accounting") + "_interface"] == whole[key]["scope"] == reader.SCOPE,
         "current fleet or enrolled 170 writer changed")
    return whole, dict(provider=price, writer=writer, program=reference(program))


def shared():
    return current_roster(reader, KEY)


def disk_headroom(whole, private=PRIVATE):
    provider = Path(whole["package"]["path"]).parent
    physical = compiler_disk(dict(read=read, ref=reference, need=need), provider, whole)
    fs = os.statvfs(private)
    available = min(whole["available_home"], fs.f_bavail * fs.f_frsize)
    floor = physical["required"] + whole["closed_167_suballocations"]["checksum_read"]["home_evidence_bytes"]
    need(private.stat().st_dev == Path("/home/sol").stat().st_dev, "different bootstrap filesystem")
    return dict(available=available, required_floor=floor, margin=available - floor, physical=physical)


def booking(whole, bindings, closure, reader=reader, key=KEY):
    lane = whole[key]
    actor = lane["actor"]
    custody, drain = (read(closure[key]) for key in ("custody", "drain"))
    grant = read(bindings["release"])
    need(actor["phase"] == "terminal" and actor["invocation"] == bindings["invocation"] == reader.IID
         and actor["interface"] == lane["scope"] == bindings["scope"] == reader.SCOPE
         and actor["actor"] == bindings["actor"] and actor["release"] == bindings["release"]
         and actor["native_terminal"] == custody["native_producer"]["producer"]
         and actor["guard_plan"] == drain["guard_plan"] == grant["guard_plan"]
         and drain["reader_capacity_released"] and lane["producer_booking_reused"]
         and lane["producer_memory"] == read(reader.SCOPE)["profile"]["producer_memory_bytes"] == 56 << 30
         and not (lane["resident_credit"] or lane["additional_ram"])
         and not any(owner["epoch"] == 170 for owner in whole["base_169"]["native"]["observed_actors"]),
         "different closed 170 replay or retained producer booking")
    return lane


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "restore"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the private receipt owner")
    os.umask(0o077)
    if args.mode == "check":
        pair, bindings, _ = sources()
        result = dict(source=PAIR, first=pair["first"], last=pair["last"], invocation=bindings["invocation"])
    else:
        result = restore.execute(sources, predecessor, PRIVATE, PAIR, Path(__file__), booking, __file__)
    print(json.dumps(result, sort_keys=True), flush=True)
