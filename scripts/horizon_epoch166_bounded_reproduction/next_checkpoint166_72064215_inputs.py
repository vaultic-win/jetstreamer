"""Bind epoch 166 through slot 72,070,826 after independent predecessor PoH."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from following166_verify import after_72057246_prefix
from next166_enrollment import AFTER_72057246
from next_checkpoint166_72029823_inputs import checked_binding, checked_proposal
from next_checkpoint166_inputs import runtime, save_bound_source

BOOT, END = 72_064_215, 72_070_826
STATE = runtime.RUNTIME / "epoch166-next-checkpoint-input-72064215-20261204-v1"
PREVIEW = dict(
    path="/home/sol/.jetstreamer-private/anza-epoch166-72070826-evidence-20261204/sealed/SUCCESSOR_PREVIEW.json",
    sha256="0293e874f11f566e1fb67e08cf0f98cdaecb301e8a37c3e2fd59205296ea64d1",
)
GENERATIONS = ("1634787397781223", "1634787352856011")


def proposal():
    return checked_proposal(PREVIEW, BOOT, END, GENERATIONS)


def binding():
    preview, objects = proposal()
    prefix = after_72057246_prefix(independent=True)
    return checked_binding(preview, objects, PREVIEW, prefix, AFTER_72057246.boot, BOOT, END)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("preview", "check", "bind"))
    args = parser.parse_args()
    runtime.need(os.geteuid() == 0 and __debug__, "use the exact epoch 166 evidence owner")
    os.umask(0o077)
    actions = {"preview": lambda: proposal()[0], "check": binding, "bind": lambda: save_bound_source(STATE, binding)}
    print(json.dumps(actions[args.action](), sort_keys=True), flush=True)
