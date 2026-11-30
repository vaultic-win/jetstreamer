"""Compile the native custody reader for the protected replay ending at slot 73,814,094."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from following_prepare import ROOT as RUNTIME
from hourly_73773645_reader_build import RECIPE, build_reader, checked_bindings

ROOT = RUNTIME / "epoch170-from-73807326-ram-20261130-v1"
UNIT = "horizon-qualify-170-from-73807326-ram-20261130-v1.service"
IID = "f74ad8cd3b1c46b19911810cdeb7ef99"
SCOPE = dict(path=str(ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json"),
             sha256="64aec4f49f6a62400e652d471e6eb52c2724b63254b3e2e4eb0cbe0472fc5f97")


def bindings():
    return checked_bindings(ROOT, SCOPE, UNIT, IID,
        "a42aea19c163a10d58afbf6febf7af2067a4169413e153ca06a9553f3c215cc7",
        "910f3544ceec7db4d1c580f99979f96a7abb797e4d589a496f60384ee5597013")


if __name__ == "__main__":
    build_reader(ROOT, SCOPE, 73_807_326, "hourly_73807326_checkpoints.rs", bindings, Path(__file__))
