"""Price the fourteenth epoch 170 window from the drained thirteenth booking."""

from following_prepare import need, read
from funding_73800728 import evaluate as direct_booking, physical

OLD = "hourly170_from_73847915_accounting"
CURRENT = "hourly170_from_73854775_accounting"
IID = "77669a7f742e4686b53a67b7cfa1b832"
READER_BUILD_SHA = "d7a74cc9d58a780e39b3aa44e9484b6765b92dc9dad12e486238e2ae17640640"
READER_UNIT = "horizon-170-73854775-independent-close-v1.service"
READER_IID = "30e28203c849431988dabc25d6b4cabd"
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
         and native["unit"] == READER_UNIT and native["invocation"] == READER_IID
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
