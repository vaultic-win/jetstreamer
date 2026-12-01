"""Compile the native custody reader for the protected replay ending at slot 73,868,047."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from following_prepare import ROOT as RUNTIME
from hourly_73773645_reader_build import build_reader, checked_bindings

ROOT = RUNTIME / "epoch170-from-73861391-ram-20261201-v1"
UNIT = "horizon-qualify-170-from-73861391-ram-20261201-v1.service"
IID = "6676d2bc4538486aa68fb08aa943d5df"
SCOPE = dict(path=str(ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json"),
             sha256="ef2bb4be7c06db84b808453a26ab8dc579bc675b7d910fc92b7b41687801d8c4")


def bindings():
    return checked_bindings(ROOT, SCOPE, UNIT, IID,
        "ea31bd3276f25dfdd5b219a8000122d62f24daec946df88bfd3d94268e366b9d",
        "d3bb3357a1b60c5d2164421bf7634e3e4927bc846f6462aa62a724ae827b064a")


if __name__ == "__main__":
    build_reader(ROOT, SCOPE, 73_861_391, "hourly_73861391_checkpoints.rs", bindings, Path(__file__), cpu_quota=25_000)
