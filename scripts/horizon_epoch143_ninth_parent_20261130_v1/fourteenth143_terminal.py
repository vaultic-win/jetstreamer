"""Arm the exact PID 1 completion handlers for epoch 143’s fourteenth replay."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fourteenth143_registration as registration
from eleventh143_terminal import main

TEMPLATE = dict(
    path=str(registration.BASE.with_name("epoch143-thirteenth-hourly-20261201-v1")
             / "terminal-operator-v1/deployment-seal-receipt.json"),
    sha256="754660c6c0a7883f34bc6a822638a74d12341bd40220235902b25d61632cedb6",
)


if __name__ == "__main__":
    main(__file__, __doc__, registration=registration, template=TEMPLATE,
         predecessor="thirteenth", ordinal="fourteenth")
