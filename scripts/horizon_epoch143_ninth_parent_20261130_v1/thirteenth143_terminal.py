"""Arm the exact PID 1 completion handlers for epoch 143’s thirteenth replay."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import thirteenth143_registration as registration
from eleventh143_terminal import main

TEMPLATE = dict(
    path=str(registration.BASE.with_name("epoch143-twelfth-hourly-20261201-v1")
             / "terminal-operator-v1/deployment-seal-receipt.json"),
    sha256="6d894756a76c4d54d89c5eed3c472051fca0a0618c3cd99c49bf4774351140bb",
)


if __name__ == "__main__":
    main(__file__, __doc__, registration=registration, template=TEMPLATE,
         predecessor="twelfth", ordinal="thirteenth")
