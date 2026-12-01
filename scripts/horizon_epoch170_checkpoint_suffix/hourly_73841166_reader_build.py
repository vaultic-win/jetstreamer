"""Compile the native custody reader for the protected replay ending at slot 73,847,915."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from following_prepare import ROOT as RUNTIME
from hourly_73773645_reader_build import build_reader, checked_bindings

ROOT = RUNTIME / "epoch170-from-73841166-ram-20261130-v1"
UNIT = "horizon-qualify-170-from-73841166-ram-20261130-v1.service"
IID = "9effac48a61f421380055b46e5800bc9"
SCOPE = dict(path=str(ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json"),
             sha256="26fa04b434edd8813bd4240bc16e6cb8ff430fb582e18e0acf23eb3ff17e06f8")


def bindings():
    return checked_bindings(ROOT, SCOPE, UNIT, IID,
        "cc153decefa437d8afae9ccabffadb8de79ca70c528c509f8b02fcb47e4db73d",
        "5afe66bb83b8517fd2868cdfd4ddc6923d86e3c1c80893595dc940ea0d14af47")


if __name__ == "__main__":
    build_reader(ROOT, SCOPE, 73_841_166, "hourly_73841166_checkpoints.rs", bindings, Path(__file__))
