"""Derive the eleventh private epoch 170 launcher from its sealed predecessor."""
from operator_73807326 import adjacent_members
import receiver_73834369 as receiver

OLD = receiver.route.PREVIOUS / "operator-v1"
OLD_SEAL = "8f3d9e7c2ac6d693e385d0cd6f2a5a226f58072d188d17566b96b32c2f647341"


def members(files):
    return adjacent_members(files, receiver, receiver.OLDER + "_interface",
                            ("funding_73834369.py", "funding_73807326.py", "funding_73800728.py"))
