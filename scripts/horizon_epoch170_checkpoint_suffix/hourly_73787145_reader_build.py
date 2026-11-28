"""Build the checkpoint reader for the guarded interval ending at Bank 73,794,079."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from following_prepare import ROOT as RUNTIME
from hourly_73773645_reader_build import RECIPE, build_reader, checked_bindings

ROOT = RUNTIME / "epoch170-from-73787145-ram-20261128-v1"
UNIT = "horizon-qualify-170-from-73787145-ram-20261128-v1.service"
IID = "3dbac08e65834e7d8eb9c14fb43c6801"
SCOPE = dict(path=str(ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json"),
             sha256="3dc073c4e48e25e34e7de484650a959264a8a52a073f2bbd0c8d8c871164198b")


def bindings():
    return checked_bindings(ROOT, SCOPE, UNIT, IID,
        "6ff9093025f78d9141d11314700de2393274c7bdc080d7171363ca44209328f8",
        "e856c55885e90e19e636134007a5566ab00505ecd5c2004baf5b8e8fea957235")


if __name__ == "__main__":
    build_reader(ROOT, SCOPE, 73_787_145, "hourly_73787145_checkpoints.rs", bindings, Path(__file__))
