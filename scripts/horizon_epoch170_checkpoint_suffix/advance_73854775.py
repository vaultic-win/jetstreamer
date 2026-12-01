"""Advance the guarded epoch 170 replay after Bank 73,854,775."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from advance_73841166 import advance, need
import receiver_73854775


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "run as the checkpoint evidence owner")
    os.umask(0o077)
    driver = Path(__file__)
    action = driver.with_name("stage_73807326.py")
    print(json.dumps(advance(receiver_73854775, action, driver), sort_keys=True), flush=True)
