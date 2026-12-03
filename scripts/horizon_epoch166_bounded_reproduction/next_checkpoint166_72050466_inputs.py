"""Bind the signed epoch 166 interval through 72,057,246 after predecessor PoH."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from following166_verify import after_72043593_prefix
from next166_enrollment import AFTER_72043593
from next166_terminal_event import verified_route
from next_checkpoint166_72029823_inputs import checked_binding, checked_proposal
from next_checkpoint166_inputs import runtime, save_bound_source

BOOT, END = 72_050_466, 72_057_246
UNIT = "horizon-qualify-166-from-72050466-20261203-v1.service"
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


def checked_source():
    pin, source = runtime.document(STATE / "SIGNED_SOURCE_PAIR.json")
    runtime.need(source == binding(), "different bound epoch 166 successor input")
    event = runtime.read(source["producer_terminal"])
    return pin, dict(event, invocation=event["pid1"]["INVOCATION_ID"]), source["bootstrap_object"]


def projection():
    from next166_capacity import price
    from next_checkpoint166_capacity import check_drained_predecessor

    def predecessor(fleet, roster, disk, terminal):
        return check_drained_predecessor(fleet, roster, disk, terminal, scope=verified_route(AFTER_72043593),
                                         field=AFTER_72043593.field, account_name=AFTER_72043593.account)

    return price(*checked_source(), boot=BOOT, end=END, unit=UNIT, check_predecessor=predecessor)


def bind():
    return save_bound_source(STATE, binding)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("preview", "check", "bind"))
    args = parser.parse_args()
    runtime.need(os.geteuid() == 0 and __debug__, "use the exact epoch 166 evidence owner")
    os.umask(0o077)
    result = {"preview": lambda: proposal()[0], "check": binding,
              "bind": bind}[args.action]()
    print(json.dumps(result, sort_keys=True), flush=True)
