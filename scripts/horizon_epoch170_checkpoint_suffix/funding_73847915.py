"""Price the thirteenth private epoch 170 replay from the released twelfth booking."""
from following_prepare import need, read
from funding_73800728 import evaluate as direct_booking, physical

OLD = "hourly170_from_73841166_accounting"
CURRENT = "hourly170_from_73847915_accounting"
IID = "9effac48a61f421380055b46e5800bc9"


def evaluate(whole, scope, proof, disk, phase):
    predecessor = read(proof["predecessor"])
    custody = read(predecessor["custody"])
    drain = read(predecessor["drain"])
    verified = read(custody["reader_start"])
    booking = read(verified["booking"])
    original = whole[OLD]
    funded = booking["whole_roster"][OLD]
    grant = read(custody["bindings"]["release"])
    accepted = read(grant["post_guard_capacity"])
    need(verified["bindings"] == booking["bindings"] == custody["bindings"]
         and verified["archive"] == custody["archive"]
         and verified["actual_terminal"] == custody["actual_terminal"]
         and read(verified["comparison"]) == read(custody["comparison"])
         and verified["native_producer"] == booking["native_producer"] == custody["native_producer"]["producer"]
         and verified["native_read"] == custody["native_read"]
         and verified["reader_start"]["INVOCATION_ID"] == verified["native_read"]["INVOCATION_ID"]
         and not (verified["archive_publication_authorized"] or booking["archive_publication_authorized"])
         and booking["guard"] == grant["guard_plan"] == drain["guard_plan"]
         and drain["reader_capacity_released"] and booking["memory_margin_after_build"] >= 0
         and booking["disk"]["margin"] >= 0 and funded["actor"]["phase"] == "terminal"
         and funded["actor"]["invocation"] == IID and funded["producer_memory"] == 56 << 30
         and funded["intent"] == original["intent"]
         and booking["original_price"] == read(original["intent"])["price"]
         and accepted["scope"] == proof["previous_interface"] and accepted["phase"] == "post-guard"
         and accepted["retained170_booking"] == custody["bindings"]["actor"] and accepted["fits"],
         "different collected predecessor or guarded epoch 170 booking")
    return direct_booking(whole, scope, proof, disk, phase, old_key=OLD, current_key=CURRENT,
                          previous_iid=IID, previous_intent="intent")
