"""Derive the fourteenth private epoch 170 launcher from its sealed predecessor."""
from operator_73807326 import adjacent_members
import receiver_73854775 as receiver

OLD = receiver.route.PREVIOUS / "operator-v1"
OLD_SEAL = "641415c44cab99de5eeecb7756db9ed5e2b85eef342eecd8812da2643bbdbc07"


def members(files):
    return adjacent_members(files, receiver, receiver.OLDER + "_interface",
                            ("funding_73854775.py", "funding_73847915.py", "funding_73800728.py"))
