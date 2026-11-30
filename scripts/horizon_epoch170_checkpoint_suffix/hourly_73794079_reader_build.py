"""Compile the native custody reader for the protected replay ending at slot 73,800,728."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from following_prepare import ROOT as RUNTIME
from hourly_73773645_reader_build import RECIPE, build_reader, checked_bindings

ROOT = RUNTIME / "epoch170-from-73794079-ram-20261128-v1/retry-v5"
UNIT = "horizon-qualify-170-from-73794079-ram-20261128-v1.service"
IID = "6003d71634fd418c9ac2119f13391ec3"
SCOPE = dict(path=str(ROOT / "RETRY_WRITER_INTERFACE.json"),
             sha256="26b9ac001924eb563532e16f31f0b53e2a26d2a07597fa4748f6901aeb67cc05")


def bindings():
    return checked_bindings(ROOT, SCOPE, UNIT, IID,
        "c9e2c4ab498f959dc2826809a56f9fb6f6a1b8822c60f2b77cc3fc6065f953a3",
        "761e370221c92709bf07e006d2aa3aa75e360f46daa3260a4391198290404810")


if __name__ == "__main__":
    build_reader(ROOT, SCOPE, 73_794_079, "hourly_73794079_checkpoints.rs", bindings, Path(__file__))
