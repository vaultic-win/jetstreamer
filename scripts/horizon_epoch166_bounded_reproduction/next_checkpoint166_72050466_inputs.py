"""Bind the signed epoch 166 interval through 72,057,246 after predecessor PoH."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from following166_verify import after_72043593_prefix
from next166_enrollment import AFTER_72043593
from next_checkpoint166_72029823_inputs import checked_binding, checked_proposal
from next_checkpoint166_inputs import runtime, save_bound_source

BOOT, END = 72_050_466, 72_057_246
STATE = runtime.RUNTIME / "epoch166-next-checkpoint-input-72050466-20261203-v1"
PREVIEW = dict(
    path="/home/sol/.jetstreamer-private/anza-epoch166-72057246-evidence-20261203/sealed/SUCCESSOR_PREVIEW.json",
    sha256="406562bdc30c06399dd3dbdeeeb0a86bbaa3b6aec123f9cb7c4826fe78543ced",
)
GENERATIONS = ("1634787354231372", "1634787364234561")


def proposal():
    return checked_proposal(PREVIEW, BOOT, END, GENERATIONS)


def binding():
    preview, objects = proposal()
    return checked_binding(preview, objects, PREVIEW, after_72043593_prefix(independent=True),
                           AFTER_72043593.boot, BOOT, END)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("preview", "check", "bind"))
    args = parser.parse_args()
    runtime.need(os.geteuid() == 0 and __debug__, "use the exact epoch 166 evidence owner")
    os.umask(0o077)
    result = {"preview": lambda: proposal()[0], "check": binding,
              "bind": lambda: save_bound_source(STATE, binding)}[args.action]()
    print(json.dumps(result, sort_keys=True), flush=True)
