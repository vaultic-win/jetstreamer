"""Price the fifteenth epoch 170 window from the drained fourteenth booking."""

from pathlib import Path
import re

from following_prepare import need, read
from funding_73800728 import evaluate as direct_booking, physical

OLD = "hourly170_from_73854775_accounting"
CURRENT = "hourly170_from_73861391_accounting"
IID = "6b69bbe9b21843409afd6981aecdc8eb"
READER_BUILD_SHA = "2de3f293276985c9469c06daeaf75457f604627f6c1edd60fe07d0a52e8d54e7"
READER_UNIT = "horizon-170-73861391-independent-close-v1.service"
BANK_FIELDS = ("slot", "bank_hash", "accounts_hash", "last_blockhash", "capitalization",
               "transaction_count", "tick_height", "slot_complete")


def evaluate(whole, scope, proof, disk, phase):
    predecessor = read(proof["predecessor"])
    custody = read(predecessor["custody"])
    drain = read(predecessor["drain"])
    bindings = custody["bindings"]
    build = read(custody["reader_start"])
    native = custody["native_read"]
    comparison = read(custody["comparison"])
    endpoint = custody["actual_terminal"]
    accepted = read(read(bindings["release"])["post_guard_capacity"])
    need(custody["reader_start"]["sha256"] == READER_BUILD_SHA
         and build["bindings"] == custody["native_producer"]["bindings"] == drain["bindings"] == bindings
         and not build["canonical_publication_authorized"] and build["native_tests"]
         and native["unit"] == READER_UNIT and re.fullmatch("[0-9a-f]{32}", native["invocation"])
         and native["report"]["path"] == str(Path(custody["comparison"]["path"]).parent / "native-closed-v1/REPORT.json")
         and read(native["report"]) == comparison and comparison["checkpoints"][-1] == endpoint
         and predecessor["closed_comparison"] == custody["comparison"]
         and predecessor["archive"] == custody["archive"]
         and predecessor["actual_terminal"] == {key: endpoint[key] for key in BANK_FIELDS}
         and drain["reader_capacity_released"] and not drain["publication_authorized"]
         and accepted["scope"] == proof["previous_interface"] and accepted["phase"] == "post-guard"
         and accepted["retained170_booking"] == bindings["actor"] and accepted["fits"],
         "different collected predecessor or independent archive read")
    return direct_booking(whole, scope, proof, disk, phase, old_key=OLD, current_key=CURRENT,
                          previous_iid=IID, previous_intent="intent")
