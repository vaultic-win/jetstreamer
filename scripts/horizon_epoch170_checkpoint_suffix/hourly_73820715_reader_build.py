"""Compile the native custody reader for the protected replay ending at slot 73,827,564."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from following_prepare import ROOT as RUNTIME
from hourly_73773645_reader_build import RECIPE, build_reader, checked_bindings

ROOT = RUNTIME / "epoch170-from-73820715-ram-20261130-v1"
UNIT = "horizon-qualify-170-from-73820715-ram-20261130-v1.service"
IID = "8386ffa92d41408b9d2ffd2f3f97e073"
SCOPE = dict(path=str(ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json"),
             sha256="dd93e55568c5c914a6d742660ecdee6da4cc75e0c47972aa670c5c98f7fc2c13")


def bindings():
    return checked_bindings(ROOT, SCOPE, UNIT, IID,
        "e737c468808bb102db4ac15c37ba2ce71249a0a129b9382e1a5214c6df059bc9",
        "0057d36e1791b0e32372a07dd41d1d33c0003fbdce5fb79463c24d3c0c26362a")


if __name__ == "__main__":
    build_reader(ROOT, SCOPE, 73_820_715, "hourly_73820715_checkpoints.rs", bindings, Path(__file__))
