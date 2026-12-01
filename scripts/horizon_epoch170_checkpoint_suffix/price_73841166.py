"""Register the twelfth epoch 170 owner and its eleventh checkpoint booking."""
from price_73814094 import derive as derive_adjacent
from price_73807326 import certificates as checked_receiver
import receiver_73841166 as receiver

ROSTER = receiver.PREFIX + "_roster.py"
PREVIOUS_ROSTER_SHA = "0d50fc968fa4f3abccbe39987070aeedcd2b3ebfc95372a0019c609d02379ed9"


def certificates():
    return checked_receiver(receiver)


def derive(files, parent, revision, scope, package, terminal):
    return derive_adjacent(files, parent, revision, scope, package, terminal, receiver=receiver,
                           previous_roster_sha=PREVIOUS_ROSTER_SHA, ordinal="twelfth", predecessor_ordinal="eleventh")
