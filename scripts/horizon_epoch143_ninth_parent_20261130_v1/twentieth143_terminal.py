"""Bind the terminal handlers to the exact twentieth epoch 143 replay."""

from functools import partial
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh143_terminal import main
from twentieth143_registration import SCOPE, shared

registration = SimpleNamespace(
    BASE=SCOPE.base, UNIT=SCOPE.unit, IID=SCOPE.iid, FIRST=SCOPE.first, LAST=SCOPE.last,
    static_inputs=partial(shared.static_inputs, SCOPE), sealed_member=shared.sealed_member,
)
TEMPLATE = dict(
    path=str(SCOPE.base.with_name("epoch143-nineteenth-hourly-20261203-v1")
             / "terminal-operator-v1/deployment-seal-receipt.json"),
    sha256="cd9721ae46c32ba7951ebabd5e8b6a9c699ee47eff2ecec961f5b3b71872e462",
)

if __name__ == "__main__":
    main(__file__, __doc__, registration=registration, template=TEMPLATE, predecessor="nineteenth",
         ordinal="twentieth")
