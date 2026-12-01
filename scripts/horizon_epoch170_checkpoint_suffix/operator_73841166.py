"""Derive the twelfth private epoch 170 launcher from its sealed predecessor."""
from operator_73807326 import adjacent_members
import receiver_73841166 as receiver

OLD = receiver.route.PREVIOUS / "operator-v1"
OLD_SEAL = "c8370659a774382b644ae81306fa73888f3bccab2cd56bab1319dc3b53e2c986"


def members(files):
    return adjacent_members(files, receiver, receiver.OLDER + "_interface",
                            ("funding_73841166.py", "funding_73807326.py", "funding_73800728.py"))
