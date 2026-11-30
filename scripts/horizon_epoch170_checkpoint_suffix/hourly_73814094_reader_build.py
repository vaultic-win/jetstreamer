"""Compile the native custody reader for the protected replay ending at slot 73,820,715."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from following_prepare import ROOT as RUNTIME
from hourly_73773645_reader_build import RECIPE, build_reader, checked_bindings

ROOT = RUNTIME / "epoch170-from-73814094-ram-20261130-v1"
UNIT = "horizon-qualify-170-from-73814094-ram-20261130-v1.service"
IID = "1db01efb659949ea8c68c3503f5a67c7"
SCOPE = dict(path=str(ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json"),
             sha256="3add081aadec2f35174a7dd60cd1a601bb9465f674042bb4f0b43d9c43cf4376")


def bindings():
    return checked_bindings(ROOT, SCOPE, UNIT, IID,
        "7a1ea05518df6cf0dcf6ce158cee337bc7e26229bdf6b94eca5f2a6422bf09b4",
        "ccb62c60830b4682afd582c8b8f021b0594b7080880db2f970f8719f070df62d")


if __name__ == "__main__":
    build_reader(ROOT, SCOPE, 73_814_094, "hourly_73814094_checkpoints.rs", bindings, Path(__file__))
