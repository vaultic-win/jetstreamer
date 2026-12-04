"""Bind the terminal handlers to the exact twentyfirst epoch 143 replay."""

from functools import partial
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh143_terminal import main
from twentyfirst143_registration import SCOPE, shared

registration = SimpleNamespace(
    BASE=SCOPE.base, UNIT=SCOPE.unit, IID=SCOPE.iid, FIRST=SCOPE.first, LAST=SCOPE.last,
    static_inputs=partial(shared.static_inputs, SCOPE), sealed_member=shared.sealed_member,
)
TEMPLATE = dict(
    path=str(SCOPE.base.with_name("epoch143-twentieth-hourly-20261203-v1")
             / "terminal-operator-v1/deployment-seal-receipt.json"),
    sha256="46ca90bf974a9d164fdd66705b5d45b552fdc4d0ead8c81d9f9b1fa79c3fcbcf",
)

if __name__ == "__main__":
    main(__file__, __doc__, registration=registration, template=TEMPLATE, predecessor="twentieth",
         ordinal="twentyfirst", dates=("20261203", "20261204"))
