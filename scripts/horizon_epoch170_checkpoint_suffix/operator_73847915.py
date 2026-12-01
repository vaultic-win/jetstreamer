"""Derive the thirteenth private epoch 170 launcher from its sealed predecessor."""
from operator_73807326 import adjacent_members
import receiver_73847915 as receiver

OLD = receiver.route.PREVIOUS / "operator-v1"
OLD_SEAL = "ce92270b937e177f88536471f6507e10c41a05dcf099d3d4d5fb2b0ff568ba1c"


def members(files):
    return adjacent_members(files, receiver, receiver.OLDER + "_interface",
                            ("funding_73847915.py", "funding_73841166.py", "funding_73800728.py"))
