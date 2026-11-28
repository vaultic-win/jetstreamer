"""Build the checkpoint reader for the guarded interval ending at Bank 73,787,145."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from following_prepare import ROOT as RUNTIME
from hourly_73773645_reader_build import RECIPE, build_reader, checked_bindings

ROOT = RUNTIME / "epoch170-from-73780397-ram-20261128-v1"
UNIT = "horizon-qualify-170-from-73780397-ram-20261128-v1.service"
IID = "3b885e6027b5423f9f4edc946f705304"
SCOPE = dict(path=str(ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json"),
             sha256="953f863eaebbf6b0b9020f155dac1588af061909de7f2d8e64272ab3027b5961")


def bindings():
    return checked_bindings(ROOT, SCOPE, UNIT, IID,
        "efbaa9e6d713efaa5c04aa67eb07936f7b46c023cc932d45fd164902cf285f30",
        "e9124a9c7d13d9d849c0f58b5dc77e6007825b2ed1c375e9d0768d7583dacbc3")


if __name__ == "__main__":
    build_reader(ROOT, SCOPE, 73_780_397, "hourly_73780397_checkpoints.rs", bindings, Path(__file__))
