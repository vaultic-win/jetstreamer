"""Derive the sixteenth private epoch 170 launcher from its sealed predecessor."""
from operator_73807326 import adjacent_members
import receiver_73868047 as receiver

OLD = receiver.route.PREVIOUS / "operator-v1"
OLD_SEAL = "ef8e264664417e21b9a506c775d348730f4117fcb1ba8d9c9b481b83ffbce096"


def members(files):
    return adjacent_members(files, receiver, receiver.OLDER + "_interface",
                            ("funding_73868047.py", "funding_73800728.py"))
