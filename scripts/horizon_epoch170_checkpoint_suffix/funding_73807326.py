"""Price the seventh adjacent 170 replay from its registered, fully drained predecessor."""
from funding_73800728 import evaluate as price_previous, physical
from following_prepare import need, read

OLD = "hourly170_from_73800728_accounting"
CURRENT = "hourly170_from_73807326_accounting"
IID = "b4ad9fc0d2404dcb91220749404f6172"


def evaluate(whole, scope, proof, disk, phase, *, old_key=OLD, current_key=CURRENT, previous_iid=IID):
    # The sixth replay was admitted directly and its actual guard sample funded the native reader.
    closed = read(proof["predecessor"])
    end = read(closed["custody"])
    original = whole[old_key]
    intent = read(original["intent"])
    native = read(read(end["reader_start"])["fit"])["funded_read"]
    accepted = read(read(end["bindings"]["release"])["post_guard_capacity"])
    need(native["fits"] and native["original_intent"] == original["intent"] and
         native["original_price"] == intent["price"] and native["retired_producer_bytes"] == 56 << 30
         and accepted["scope"] == proof["previous_interface"] and accepted["phase"] == "post-guard"
         and accepted["retained170_booking"] == end["bindings"]["actor"] and accepted["fits"],
         "different directly admitted epoch 170 booking")
    return price_previous(whole,scope,proof,disk,phase,old_key=old_key,current_key=current_key,
                          previous_iid=previous_iid,previous_intent="intent")
