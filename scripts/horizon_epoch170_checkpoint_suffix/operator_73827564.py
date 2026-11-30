"""Derive the tenth private epoch 170 launcher from its sealed predecessor."""
from operator_73807326 import adjacent_members
import receiver_73827564 as receiver

OLD = receiver.route.PREVIOUS / "operator-v1"
OLD_SEAL = "3be7444dd576cb862d7c2b2174cbc9d57aa493ac29eb94002b5abaf85e8e9051"


def members(files):
    return adjacent_members(files, receiver, receiver.OLDER + "_interface",
                            ("funding_73827564.py", "funding_73807326.py", "funding_73800728.py"))
