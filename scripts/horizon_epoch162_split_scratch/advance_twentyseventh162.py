"""Advance epoch 162 from its verified twenty-sixth checkpoint."""

import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from advance_twentyfourth162 import advance, need
from qualify_twentyseventh162_indexes import BASE, PREVIOUS


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "use the verified checkpoint controller")
    os.umask(0o077)
    advance(name="twentyseventh", base=BASE, previous=PREVIOUS)
