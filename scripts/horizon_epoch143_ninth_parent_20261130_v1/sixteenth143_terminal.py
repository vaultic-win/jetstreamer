"""Arm the exact PID 1 completion handlers for epoch 143’s sixteenth replay."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sixteenth143_registration as registration
from eleventh143_terminal import main

TEMPLATE = dict(
    path=str(registration.BASE.with_name("epoch143-fifteenth-hourly-20261202-v1")
             / "terminal-operator-v1/deployment-seal-receipt.json"),
    sha256="83400685f0adf8fa05ee86b9be30c9bca0bdc46276a6314fedb20c62064e5486",
)


if __name__ == "__main__":
    main(__file__, __doc__, registration=registration, template=TEMPLATE,
         predecessor="fifteenth", ordinal="sixteenth")
