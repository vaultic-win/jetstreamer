"""Derive the fifteenth private epoch 170 launcher from its sealed predecessor."""
from operator_73807326 import adjacent_members
import receiver_73861391 as receiver

OLD = receiver.route.PREVIOUS / "operator-v1"
OLD_SEAL = "d504bc10abbfff81b56f4081230ef4bdd7caa89c145dcdb0e16d2ee86b71e03b"


def members(files):
    return adjacent_members(files, receiver, receiver.OLDER + "_interface",
                            ("funding_73861391.py", "funding_73800728.py"))
