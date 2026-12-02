"""Advance epoch 162 from the verified checkpoint at slot 70,210,048."""

import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from advance_twentyfourth162 import advance, need
from qualify_thirtythird162_indexes import BASE, PREVIOUS


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "use the verified checkpoint controller")
    os.umask(0o077)
    advance(name="thirtythird", base=BASE, previous=PREVIOUS, interface_name="INTERFACE_54_V2.json",
            previous_index_name="HELD_INDEX_ACCESS_V2.json")
