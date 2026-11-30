"""Derive the ninth private epoch 170 launcher from its sealed predecessor."""
from operator_73807326 import adjacent_members
import receiver_73820715 as receiver

OLD = receiver.route.PREVIOUS / "operator-v1"
OLD_SEAL = "e1f531c076ea15a270dbb5b4d09144711ba157459998316155b61481ddaaca4a"


def members(files):
    return adjacent_members(files, receiver, receiver.OLDER + "_interface",
                            ("funding_73820715.py", "funding_73807326.py", "funding_73800728.py"))
