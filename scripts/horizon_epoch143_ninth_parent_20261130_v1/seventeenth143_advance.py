"""Qualify and start the sealed epoch 143 seventeenth replay."""

import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from seventeenth143_registration import SCOPE
from sixteenth143_registration import need
from sixteenth143_advance import advance


if __name__ == "__main__":
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the verified checkpoint controller")
    print(json.dumps(advance(SCOPE, str(HERE / "seventeenth143_registration.py"), source=__file__),
                     sort_keys=True), flush=True)
