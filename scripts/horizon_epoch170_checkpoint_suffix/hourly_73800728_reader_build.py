"""Compile the native custody reader for the protected replay ending at slot 73,807,326."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from following_prepare import ROOT as RUNTIME
from hourly_73773645_reader_build import RECIPE, build_reader, checked_bindings

ROOT = RUNTIME / "epoch170-from-73800728-ram-20261130-v1"
UNIT = "horizon-qualify-170-from-73800728-ram-20261130-v1.service"
IID = "b4ad9fc0d2404dcb91220749404f6172"
SCOPE = dict(path=str(ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json"),
             sha256="23698aef0e46cb7d8795d57b647b5dd13bc3bd1f7cd0dcaa4f079341ae10cc91")


def bindings():
    return checked_bindings(ROOT, SCOPE, UNIT, IID,
        "f9b13c5a0659eba0b2265d169bc7643dffeb8e17753deee77c21d82abe3a372b",
        "0418da639ff182d111e4d0c3573b569d8f265953e6d980159ad32eef6f69ccf5")


if __name__ == "__main__":
    build_reader(ROOT, SCOPE, 73_800_728, "hourly_73800728_checkpoints.rs", bindings, Path(__file__))
