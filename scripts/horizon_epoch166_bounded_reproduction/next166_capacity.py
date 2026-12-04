"""Price the epoch 166 successor against the drained predecessor and live roster."""

import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import capture_enrollment as capture
import capture_enrollment_runtime as route

MIB = 1 << 20
BOOT = 72_004_310
END = 72_010_490
NEXT_UNIT = "horizon-qualify-166-from-72004310-20261202-v1.service"
NEXT_INPUT = route.RUNTIME / "epoch166-next-window-input-20261202-v1"
SIGNED_SHA = "cfeaf5466bbfa18c3d67a73f44ebe228221817395bf274bb908b4e8edb121b59"
TERMINAL_SHA = "16a3b26d231cafa54d82fc857c593bba5c8a6098ebddaf77d83699e1661c0932"


def checked_source():
    pin, source = route.document(NEXT_INPUT / "SIGNED_SOURCE_PAIR.json", SIGNED_SHA)
    route.need(
        source["epoch"] == 166
        and (source["first_slot"], source["last_slot"], source["positions"]) == (BOOT + 1, END, END - BOOT)
        and [item["slot"] for item in source["checkpoints"]] == [BOOT, END]
        and source["terminal"]["sha256"] == TERMINAL_SHA
        and not source["replay_admitted"] and not source["publication_authorized"],
        "different signed epoch 166 successor",
    )
    metadata = route.read(source["metadata"])
    bootstrap = metadata["objects"][str(BOOT)]
    route.need(
        bootstrap["generation"] == source["checkpoints"][0]["generation"]
        and bootstrap["size"] > 0,
        "different input generation for the epoch 166 successor",
    )
    route.read(source["accepted_prefix"])
    return pin, route.read(source["terminal"]), bootstrap


def checked_predecessor(fleet, roster, disk, terminal):
    previous = fleet[route.FIELD]
    booked = roster[route.ACCOUNT]
    route.need(
        previous["phase"] == booked["owner"]["phase"] == "drained"
        and route.identity(previous) == route.identity(booked["owner"])
        and previous["actor"]["invocation_id"] == terminal["invocation"]
        and previous["terminal"] == terminal["terminal"]
        and previous["terminal"]["result"] == route.SUCCESS
        and previous["terminal"]["status"] == "0"
        and booked["charge"] == route.amounts(previous) == dict(home=0, ram=0, cpu=0)
        and disk["writes"].get(route.UNIT, 0) == 0,
        "different or undrained epoch 166 capture predecessor",
    )
    route.check_population({key: value for key, value in roster.items() if key != route.ACCOUNT}, previous)
    return fleet["authenticated_inventory"]


def projection():
    source, terminal, bootstrap = checked_source()
    return price(source, terminal, bootstrap, boot=BOOT, end=END, unit=NEXT_UNIT,
                 check_predecessor=checked_predecessor)


def price(source, terminal, bootstrap, *, boot, end, unit, check_predecessor, worker_cap=None):
    parents = capture.parents()
    provider, writer = parents
    fleet_pin = capture.latest_fleet()
    fleet = capture.read(fleet_pin)
    roster, disk = capture.census(parents)
    route.need(
        roster["fleet"] == fleet_pin and fleet["all_active_status_reports_authenticated_readback"]
        and 0 <= time.time() - roster["recorded_unix_seconds"] <= 90,
        "stale successor capacity census",
    )
    inventory = check_predecessor(fleet, roster, disk, terminal)
    item, = (row for row in capture.read(inventory)["entries"] if row["epoch"] == 166)
    route.need(item["state"] == "missing", "epoch 166 is outside the authenticated missing inventory")
    retained = route.closed170_replay_allocation(roster)
    precharged = retained["previously_charged_ram"] if retained else 0

    charge = route.amounts(dict(phase="vacant"))
    if worker_cap is not None:
        route.need(0 < worker_cap <= route.CAP, "invalid scoped epoch 166 worker cap")
        charge["home"] = worker_cap + route.CONTROL
    restore = dict(home=((bootstrap["size"] + 4095) // 4096) * 4096 + 128 * MIB,
                   ram=1024 * MIB, cpu=500_000)
    cpu = capture.cpu_headroom(roster, candidate_unit=unit, candidate_micros=charge["cpu"])
    next_guard = unit.replace("-qualify-", "-guard-", 1)
    guards = capture.periodic_guards(disk, next_guard, "projection")
    native_caps = capture.stable_cpu_owners(cpu["native_caps"], guards)
    route.need(next_guard not in cpu["native_caps"] and next_guard not in guards,
               "the successor guard is already active")
    for guard_unit, guard in guards.items():
        cpu["guarded_and_prepared_micros"] += guard["quota"] - cpu["native_caps"].get(guard_unit, (0, 0))[1]
    home, ram = capture.sys_availability()
    limits = dict(available_home=home, available_ram=ram)
    replay_margin, floor = capture.margins(
        roster, disk, cpu, charge, False, precharged_ram=precharged, producer=unit, **limits,
    )
    restore_margin, _ = capture.margins(roster, disk, cpu, restore, False, producer=unit, **limits)
    route.need(
        capture.parents() == parents and capture.latest_fleet() == fleet_pin
        and capture.periodic_guards(disk, next_guard, "projection") == guards
        and capture.stable_cpu_owners(capture.native_limits(), guards) == native_caps,
        "capacity owners changed during the epoch 166 quote",
    )
    return dict(
        schema="horizon-166-capture-successor-capacity-v1", epoch=166, first=boot + 1, last=end,
        source=source, fleet=fleet_pin, inventory=inventory, provider=provider, writer=writer,
        predecessor=terminal["invocation"], retained_170=retained,
        replay=dict(charge=charge, margin=replay_margin, fits=min(replay_margin.values()) >= 0),
        bootstrap=dict(size=bootstrap["size"], generation=bootstrap["generation"], charge=restore,
                       margin=restore_margin, fits=min(restore_margin.values()) >= 0),
        protected_raw_floor_bytes=floor, observed_at_unix_seconds=int(time.time()),
        resource_credit_bytes=0, replay_launch_authorized=False,
    )


if __name__ == "__main__":
    route.need(os.geteuid() == 0 and __debug__, "use the sealed native census reader")
    print(json.dumps(projection(), sort_keys=True))
