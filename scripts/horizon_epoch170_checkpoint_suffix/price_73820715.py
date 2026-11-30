"""Register the ninth epoch 170 owner and its eighth checkpoint booking."""
from price_73814094 import derive as derive_adjacent
from price_73807326 import certificates as checked_receiver
import receiver_73820715 as receiver

ROSTER = receiver.PREFIX + "_roster.py"
PREVIOUS_ROSTER_SHA = "6e387022f0ed14c9e2a78a1ac1ab47552b50482e46214e39516c2cb5c9800f4a"


def certificates():
    return checked_receiver(receiver)


def derive(files, parent, revision, scope, package, terminal):
    return derive_adjacent(files, parent, revision, scope, package, terminal, receiver=receiver,
                           previous_roster_sha=PREVIOUS_ROSTER_SHA, ordinal="ninth", predecessor_ordinal="eighth")
