"""Verify the exact epoch 169 retry inputs against the installed registration parents."""
import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from checkpoint169_registration import frozen, need, read, shared
from checkpoint169_turnover import latest_fleet
from prepare_twelfth169_retry import ACCOUNT, BASE, KEY, OLD_INTERFACE, Route as OperatorRoute
import registered169_after_73361960 as original
from verify_twelfth169_retry import verified_predecessors


class Route(OperatorRoute):
    key, account = KEY, ACCOUNT


class Contract:
    key, route = KEY, Route
    schema = "horizon-private-169-checkpoint-73361960-retry-enrollment-v1"
    held_outcome = True
    twelfth_retry = True

    def __init__(self, interface_sha, indexes_sha, current, fleet):
        result = verify_inputs(interface_sha, indexes_sha, current, fleet)
        self.interface = result["interface"]
        self.indexes = result["indexes"]
        self.info = read(self.interface)
        self.previous = result["verified_bank"]
        self.end = read(self.previous)
        self.original = result["original_interface"]
        self.old = read(self.original)
        self.predecessors = result["predecessors"]
        self.closed = read(self.predecessors["failed_attempt"])
        self.additional = {
            "held_index_access": self.indexes,
            "unreleased_attempt": self.predecessors["failed_attempt"],
            "unreleased_interface": self.original,
        }

    def parents(self, ledger, ready):
        for field, pin in {
            "interface": self.original, "predecessor": self.previous,
            "provider": self.old["provider"], "donor": self.info["previous_lease"],
            "held_index_access": read(self.indexes)["predecessor_indexes"],
        }.items():
            key = original.KEY + "_" + field
            need(ledger[key] == ready[key] == pin, "different original registration " + key)


def index_signatures(receipt):
    return sorted((tuple(row["identity"]), row["header"], row["position"]) for row in receipt["actual"]["indexes"])


def verify_inputs(interface_sha, indexes_sha, current, fleet_pin):
    interface = frozen(BASE / "INTERFACE_48.json")
    indexes = frozen(BASE / "HELD_INDEX_ACCESS.json")
    need((interface["sha256"], indexes["sha256"]) == (interface_sha, indexes_sha), "different retry input digests")
    info, access = read(interface), read(indexes)
    scope = read(info["scope"])
    predecessors = verified_predecessors()
    _, price_dir, price, _, writer, _, ready = current
    ledger = read(frozen(price_dir / "SOURCE.json"))
    registered = original.Contract(
        OLD_INTERFACE["sha256"], original.ELEVENTH_TERMINAL,
        package_sha=frozen(original.ROUTE.base / "PRIVATE_PACKAGE_COMPLETE.json")["sha256"],
        indexes_sha=ledger[original.KEY + "_held_index_access"]["sha256"],
    )
    lineage = ledger
    if KEY + "_interface" not in ready and KEY + "_interface" in ledger:
        pending = {
            "interface": interface, "predecessor": registered.previous,
            "provider": info["provider"], "donor": info["previous_lease"],
            "held_index_access": indexes, "unreleased_attempt": predecessors["failed_attempt"],
            "unreleased_interface": registered.interface,
        }
        expected = {KEY + "_" + name: pin for name, pin in pending.items()}
        installed = {name: pin for name, pin in ledger.items() if name.startswith(KEY + "_")}
        need(installed == expected and not any(name.startswith(KEY + "_") for name in ready),
             "different pending retry price or incomplete writer registration")
        lineage = {name: pin for name, pin in ledger.items() if name not in expected}
    registered.parents(lineage, ready)
    for name, pin in {
        "interface": registered.interface, "predecessor": registered.previous,
        "provider": registered.info["provider"], "donor": registered.info["previous_lease"],
        **registered.additional,
    }.items():
        key = original.KEY + "_" + name
        need(ledger[key] == ready[key] == pin, "different original registration " + key)
    need(info["original_interface"] == registered.interface == OLD_INTERFACE
         and info["retry_predecessors"] == scope["retry_predecessors"] == predecessors
         and info["unit"] == scope["unit"] == Route.unit and info["field"] == Route.field
         and (info["first_slot"], info["last_slot"]) == (Route.first, Route.last)
         and all(info[name] == registered.info[name] for name in (
             "first_slot", "last_slot", "previous", "previous_interface", "previous_held",
             "previous_grant", "previous_lease", "bootstrap", "terminal", "source_packet"))
         and info["provider"] == frozen(Route.pkg / "deployment-seal-receipt.json")
         and info["reader"] == frozen(Route.pkg / "status169.py")
         and info["gate"] == scope["first_hourly_gate"] and info["guard"] == scope["first_hourly_guard"]
         and info["guard_validation"] == scope["native_guard_validation"]
         and not scope["resource_credit_bytes"] and not scope["canonical_publication_authorized"],
         "different retry operator, scope or verified precursor")

    actual = access["actual"]
    need(access["interface"] == interface and access["native"] == info["guard_validation"]
         and access["helper"] == frozen(Route.pkg / "held169_outcome.py")
         and access["predecessor_indexes"] == registered.additional["held_index_access"]
         and access["production_unit"] == Route.unit and access["fixture_unit"] == actual["unit"]
         and actual["invocation"] == access["pid1"]["INVOCATION_ID"]
         and (actual["uid"], actual["gid"]) == (1001, 1003)
         and len({row["mount_id"] for row in actual["indexes"]}) == 3
         and index_signatures(access) == index_signatures(read(access["predecessor_indexes"]))
         and all(row["header"] == b"compiszd".hex() and row["position"] == 8 for row in actual["indexes"])
         and access["guard"]["validated"] and not access["production_started"],
         "different retry index witness")

    fleet, closure = read(fleet_pin), read(predecessors["failed_attempt"])
    original_owner = fleet[original.ROUTE.field]
    executing = [lane for lane in fleet["actual_active_private_diagnostics"] if lane["epoch"] == 169]
    retry = fleet.get(Route.field)
    need(not executing or (retry is not None and executing == [retry]
         and ready.get(KEY + "_interface") == ledger.get(KEY + "_interface") == interface
         and retry["unit"]["Id"] == Route.unit and retry["phase"] in ("bootstrap", "worker")
         and read(retry["held_owner"]) == retry["actor"]
         and retry["producer_invocation_id"] == retry["unit"]["InvocationID"]
             == retry["actor"]["producer_invocation_id"]
         and not retry["resource_credit_bytes"]), "overlapping or foreign retry lane")
    need(original_owner["phase"] == "terminal" and closure["no_grant"]
         and original_owner["producer_invocation_id"] == closure["invocation"]
         and original_owner["unit"]["Id"] == closure["unit"] == original.ROUTE.unit
         and original_owner["held_owner"] == closure["held"] and original_owner["terminal"] == closure["pid1"]
         and original_owner["unreleased_guard_closure"] == predecessors["failed_attempt"]
         and not original_owner["resource_credit_bytes"], "original retry predecessor has incomplete drain")
    return {"interface": interface, "indexes": indexes, "verified_bank": registered.previous,
            "original_interface": registered.interface, "predecessors": predecessors,
            "price_parent": price, "writer_parent": writer, "fleet": fleet_pin}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("interface_sha256")
    parser.add_argument("indexes_sha256")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the checkpoint operator")
    current, fleet = shared.current(), latest_fleet()
    result = verify_inputs(args.interface_sha256, args.indexes_sha256, current, fleet)
    need(shared.current() == current and latest_fleet() == fleet, "registration parents changed during input check")
    print(json.dumps(result, sort_keys=True))
