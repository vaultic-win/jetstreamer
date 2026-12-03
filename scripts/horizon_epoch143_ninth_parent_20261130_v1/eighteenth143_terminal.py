"""Bind the terminal handlers to the exact eighteenth epoch 143 replay."""

from functools import partial
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh143_terminal import main
from eighteenth143_registration import SCOPE, shared

registration = SimpleNamespace(
    BASE=SCOPE.base, UNIT=SCOPE.unit, IID=SCOPE.iid, FIRST=SCOPE.first, LAST=SCOPE.last,
    static_inputs=partial(shared.static_inputs, SCOPE), sealed_member=shared.sealed_member,
)
TEMPLATE = dict(
    path=str(SCOPE.base.with_name("epoch143-seventeenth-hourly-20261202-v1")
             / "terminal-operator-v1/deployment-seal-receipt.json"),
    sha256="9ccf16555b0143b59e1fd08292289f06636f00fb1cb03800ee186ceca393afad",
)

if __name__ == "__main__":
    main(__file__, __doc__, registration=registration, template=TEMPLATE, predecessor="seventeenth",
         ordinal="eighteenth", dates=("20261202", "20261203"))
