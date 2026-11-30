"""Qualify the thirteenth checkpoint gate and guard under the accepted twelfth owner."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from qualify_twelfth162_native import run
from thirteenth162_inputs import following_interval

SOURCE_PLAN = "68a819eabdf9b61959e9f55a75b8f0037901e0da319d0c790a066e48ff24bf25"

if __name__ == "__main__":
    print(json.dumps(run(following_interval(), SOURCE_PLAN)), flush=True)
