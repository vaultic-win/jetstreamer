"""Compile the native custody reader for the protected replay ending at slot 73,861,391."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from following_prepare import ROOT as RUNTIME
from hourly_73773645_reader_build import build_reader, checked_bindings

ROOT = RUNTIME / "epoch170-from-73854775-ram-20261201-v1"
UNIT = "horizon-qualify-170-from-73854775-ram-20261201-v1.service"
IID = "6b69bbe9b21843409afd6981aecdc8eb"
SCOPE = dict(path=str(ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json"),
             sha256="801fa28c26bf09f2b306e63cc41b66b7ce6188dcca96d117f77bfea4b8d09930")


def bindings():
    return checked_bindings(ROOT, SCOPE, UNIT, IID,
        "1d3b74495df8aeb783d3b656d333c9a6b199449334fafe3235a4ea5c17c212da",
        "a18bf6dc6a6e8b100167381dbe2eccf3f0acc111501a68d47cdab2e20c0bbb7b")


if __name__ == "__main__":
    build_reader(ROOT, SCOPE, 73_854_775, "hourly_73854775_checkpoints.rs", bindings, Path(__file__))
