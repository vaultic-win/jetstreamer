"""Advance epoch 162 from the verified checkpoint at slot 70,202,955."""

import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from advance_twentyfourth162 import PYTHON, advance, invoke, need
from qualify_thirtysecond162_indexes import BASE, PREVIOUS


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "use the verified checkpoint controller")
    os.umask(0o077)
    operator = [*PYTHON, str(HERE / "thirtysecond162_operator.py")]
    for action in ("stage-scope", "seal"):
        invoke([*operator, action])
    advance(name="thirtysecond", base=BASE, previous=PREVIOUS, interface_name="INTERFACE_54_V2.json")
