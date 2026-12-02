"""Derive the private epoch 147 profile through slot 63,529,677."""

import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import third_hourly_inputs as inputs
from successor_profile import profile_for

BOOTSTRAP = inputs.pin(inputs.BASE / "BOOTSTRAP_ACCEPTED.json",
                       "0413ab084a5d75b2478f377e9b105ec39c68f4bc764e427d410870dba4747a2a")
CHECKPOINTS = inputs.pin(inputs.BASE / "qualification-checkpoints.txt",
                         "f87bd2a0a0bc3e6099bcd7076fbad110bb24189a706942dffb05bcd66953e379")
PREFIX = inputs.pin(inputs.BASE / "PREFIX_ACCEPTED.json",
                    "cc02f0384c5eda31157b6752f6765bbed4e046690601449d7cdb4a65c0f30b1e")


def profile():
    candidate = profile_for(inputs, BOOTSTRAP, CHECKPOINTS, inputs.BASE / "PREFIX_ACCEPTED.json",
                            "horizon-147-second-hourly-independent-prefix-acceptance-v1")
    inputs.need(candidate["predecessor_prefix"] == PREFIX, "different accepted second-hourly archive")
    return candidate


if __name__ == "__main__":
    inputs.need(os.geteuid() == 0 and __debug__, "use the exact replay evidence owner")
    print(json.dumps(profile(), sort_keys=True))
