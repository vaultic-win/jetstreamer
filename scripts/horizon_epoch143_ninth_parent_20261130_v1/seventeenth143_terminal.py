"""Arm the exact PID 1 completion handlers for epoch 143's seventeenth replay."""

from functools import partial
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh143_terminal import main
from seventeenth143_registration import SCOPE, shared

registration = SimpleNamespace(
    BASE=SCOPE.base, UNIT=SCOPE.unit, IID=SCOPE.iid, FIRST=SCOPE.first, LAST=SCOPE.last,
    static_inputs=partial(shared.static_inputs, SCOPE), sealed_member=shared.sealed_member,
)
TEMPLATE = dict(
    path=str(SCOPE.base.with_name("epoch143-sixteenth-hourly-20261202-v1")
             / "terminal-operator-v1/deployment-seal-receipt.json"),
    sha256="d0ba7b7441d0c09cfcd47315feb0517fe43a1f1e31775c8536f3bdb1d53d33ac",
)

if __name__ == "__main__":
    main(__file__, __doc__, registration=registration, template=TEMPLATE,
         predecessor="sixteenth", ordinal="seventeenth")
