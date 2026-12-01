"""Advance the verified epoch 169 package to guarded replay."""
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from launch169_after_73375639 import advance, need
import registered169_after_73382400 as registration


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "use the verified checkpoint controller")
    os.umask(0o077)
    advance(registration)
