"""Compile the native custody reader for the protected replay ending at slot 73,854,775."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from following_prepare import ROOT as RUNTIME
from hourly_73773645_reader_build import build_reader, checked_bindings

ROOT = RUNTIME / "epoch170-from-73847915-ram-20261201-v1"
UNIT = "horizon-qualify-170-from-73847915-ram-20261201-v1.service"
IID = "77669a7f742e4686b53a67b7cfa1b832"
SCOPE = dict(path=str(ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json"),
             sha256="a40d67af0c29c8f3427acbfc0bf953eb5890df78234eae5b14e11e256f2aa5ed")


def bindings():
    return checked_bindings(ROOT, SCOPE, UNIT, IID,
        "94ba5e084de1e57654abbaa3bea7e284cc99959ac566d20da8f6541f30b66745",
        "e2a3e92b905b7acd8d4ac64a41366eb93ab0c8bb180621ab962556c90ab15f74")


if __name__ == "__main__":
    build_reader(ROOT, SCOPE, 73_847_915, "hourly_73847915_checkpoints.rs", bindings, Path(__file__))
