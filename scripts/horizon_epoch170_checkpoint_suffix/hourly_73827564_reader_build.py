"""Compile the native custody reader for the protected replay ending at slot 73,834,369."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from following_prepare import ROOT as RUNTIME
from hourly_73773645_reader_build import RECIPE, build_reader, checked_bindings

ROOT = RUNTIME / "epoch170-from-73827564-ram-20261130-v1"
UNIT = "horizon-qualify-170-from-73827564-ram-20261130-v1.service"
IID = "6d03580ea08b4a5f8f36209530feba35"
SCOPE = dict(path=str(ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json"),
             sha256="80151978070490a1c7866425d2e7895ba21462554d7688d640e51db06fcb96df")


def bindings():
    return checked_bindings(ROOT, SCOPE, UNIT, IID,
        "a358969b972fa3f7acb38975fa9082c10e06a8ad455dc2aca584534f01a4d622",
        "ff7af1e64ae4e7e3b9ddc12b8b66e4a0afcdda681a8b98d46d5249daee160dc6")


if __name__ == "__main__":
    build_reader(ROOT, SCOPE, 73_827_564, "hourly_73827564_checkpoints.rs", bindings, Path(__file__))
