"""Derive the guarded epoch 147 replay through slot 63,536,691."""

import json
import os
from pathlib import Path
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fourth_hourly_inputs as inputs
from successor_profile import profile_for

CHECKPOINTS = inputs.pin(inputs.BASE / "qualification-checkpoints.txt",
                         "ecdeba2bdf880297e1a9acef1dd3bc517353caba4fafdc4643611db2d31a442e")


def profile_for_window(route, checkpoints, prefix_schema):
    bootstrap = route.BASE / "BOOTSTRAP_ACCEPTED.json"
    info = bootstrap.lstat()
    route.need((info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (0, 0, 0o400),
                "different epoch 147 bootstrap receipt custody")
    return profile_for(route, route.exact_file(bootstrap), checkpoints, route.BASE / "PREFIX_ACCEPTED.json",
                       prefix_schema)


def profile():
    return profile_for_window(inputs, CHECKPOINTS, "horizon-147-third-hourly-independent-prefix-acceptance-v1")


if __name__ == "__main__":
    inputs.need(os.geteuid() == 0 and __debug__, "use the exact replay evidence owner")
    print(json.dumps(profile(), sort_keys=True))
