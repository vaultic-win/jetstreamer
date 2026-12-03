"""Advance epoch 162 from the verified checkpoint at slot 70,231,234."""

import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from advance_twentyfourth162 import advance, need
from qualify_thirtyseventh162_indexes import BASE, PREVIOUS


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "use the verified checkpoint controller")
    os.umask(0o077)
    advance(name="thirtyseventh", base=BASE, previous=PREVIOUS, interface_name="INTERFACE_54_V2.json",
            previous_index_name="HELD_INDEX_ACCESS_V2.json")
