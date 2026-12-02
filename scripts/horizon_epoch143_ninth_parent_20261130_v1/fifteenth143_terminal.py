"""Arm the exact PID 1 completion handlers for epoch 143’s fifteenth replay."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fifteenth143_registration as registration
from eleventh143_terminal import main

TEMPLATE = dict(
    path=str(registration.BASE.with_name("epoch143-fourteenth-hourly-20261201-v1")
             / "terminal-operator-v1/deployment-seal-receipt.json"),
    sha256="fd0b8102720ccf153707499daaa0f12b592f29c7106cbde3b3bba4691004c8c0",
)


if __name__ == "__main__":
    main(__file__, __doc__, registration=registration, template=TEMPLATE,
         predecessor="fourteenth", ordinal="fifteenth", dates=("20261201", "20261202"))
