"""Register the eleventh epoch 170 owner and its tenth checkpoint booking."""
from price_73814094 import derive as derive_adjacent
from price_73807326 import certificates as checked_receiver
import receiver_73834369 as receiver

ROSTER = receiver.PREFIX + "_roster.py"
PREVIOUS_ROSTER_SHA = "fc259f3b8959af215bcd1af8f584f2fb21ac30428b4026f525320a8454c196a0"


def certificates():
    return checked_receiver(receiver)


def derive(files, parent, revision, scope, package, terminal):
    return derive_adjacent(files, parent, revision, scope, package, terminal, receiver=receiver,
                           previous_roster_sha=PREVIOUS_ROSTER_SHA, ordinal="eleventh", predecessor_ordinal="tenth")
