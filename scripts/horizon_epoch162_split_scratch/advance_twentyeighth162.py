"""Advance epoch 162 from its verified twenty-seventh checkpoint."""

import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from advance_twentyfourth162 import advance, need
from qualify_twentyeighth162_indexes import BASE, PREVIOUS


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "use the verified checkpoint controller")
    os.umask(0o077)
    advance(name="twentyeighth", base=BASE, previous=PREVIOUS)
