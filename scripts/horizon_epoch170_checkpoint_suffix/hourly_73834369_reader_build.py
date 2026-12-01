"""Compile the native custody reader for the protected replay ending at slot 73,841,166."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from following_prepare import ROOT as RUNTIME
from hourly_73773645_reader_build import RECIPE, build_reader, checked_bindings

ROOT = RUNTIME / "epoch170-from-73834369-ram-20261130-v1"
UNIT = "horizon-qualify-170-from-73834369-ram-20261130-v1.service"
IID = "74470f3305f6451389dae9c8b8f585df"
SCOPE = dict(path=str(ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json"),
             sha256="c4ca2791435e6af0d3ea719d21e97ea417ede0bf5f7477bb85e3559df4a7fe9b")


def bindings():
    return checked_bindings(ROOT, SCOPE, UNIT, IID,
        "7a34f570e80aed6a3efab2299184c95d2df356f4f83f8af1907891fa628c42ff",
        "ad8c619465a73eb367d99d29c38a60cab46a71b4911ccde2da66cac2c56198bf")


if __name__ == "__main__":
    build_reader(ROOT, SCOPE, 73_834_369, "hourly_73834369_checkpoints.rs", bindings, Path(__file__),
                 collected=True)
