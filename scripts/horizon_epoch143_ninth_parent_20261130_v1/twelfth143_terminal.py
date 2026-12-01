"""Arm the exact PID 1 completion handlers for epoch 143’s twelfth replay."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import twelfth143_registration as registration
from eleventh143_terminal import main

TEMPLATE = dict(
    path=str(registration.BASE.with_name("epoch143-eleventh-hourly-20261201-v1")
             / "terminal-operator-v1/deployment-seal-receipt.json"),
    sha256="dfa4122d31a92ca2a88395eb1114d55302be8f092ee3e2848a90673597cb2c72",
)


if __name__ == "__main__":
    main(__file__, __doc__, registration=registration, template=TEMPLATE,
         predecessor="eleventh", ordinal="twelfth")
