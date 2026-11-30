"""Prepare the adjacent epoch 169 snapshot inputs for slots 73,348,191 through 73,355,110."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73341365 as predecessor
from input169_after_73320933 import checkpoint_material
from input169_after_73327837 import prefetch, readers, run
from following_prepare import need, read, reference

prior = predecessor.prior
P = prior.PRIVATE / "epoch169-after-73348190-20261130-v1"
ROOT = prior.RT / "epoch169-from-73348190-20261130-v1"
PREV = predecessor.ROOT
FIRST, LAST = 73_348_191, 73_355_110
IID = "6c2992536c394a5b948d9b2b6ab6dbec"
BOOT_HASH = "374d9bc394e9bc9e6bd02f90e6605bb3867974c9c99a2307138ef4525a6c5b4f"
META = dict(path=str(P / "GENERATION_73355110.json"),
            sha256="e3d631a579ff0c13dd0585bb34158bcdd356f9553995a6859efc7d6d462bf7b0")
GRANT = dict(path=str(PREV / "split-v1/GRANT.json"),
             sha256="597483e3e65e1383f7ff64c928ca69ec2cc7806ace96d6aebe9979f7fd3d5042")
OPERATOR = dict(path=str(PREV / "input-operator-v1/deployment-seal-receipt.json"),
                sha256="0a0ee29a0a93e00b15013d0a99412ff4167924496da8f9ba84364292827640d6")
PREFETCH = dict(path=str(PREV / "INPUT_PREFETCH_HANDOFF_V3.json"),
                sha256="c5a729836b49fd42a422229c88f91c9cb287fec6aec15769c3f4d7fd26d4ff88")
PAIR_SHA = "8acdb1f614e22426ad1585b664d3260a1b96e98e90c7d30d22f9c6942f54c256"


def material():
    return checkpoint_material(
        predecessor.P, PAIR_SHA, META, PREV, BOOT_HASH, FIRST, LAST,
        (1634787435864560, 2133829513, 1634787437712057, 2135066688))


def check(route):
    names = reference(predecessor.P / "checkpoints.txt")
    for live, handoff in ((True, read(PREFETCH)), (False, read(reference(PREV / "INPUT_HANDOFF.json")))):
        package = handoff["operator"]
        if not live:
            need(package == OPERATOR, "different preceding closed operator")
        prior.package(package)
        files = readers(
            handoff["pair"], handoff["predecessor" if live else "custody"], names, live, predecessor
        )
        for filename, data in files.items():
            need(data == (Path(package["path"]).parent / filename).read_bytes(),
                 "different reconstructed " + filename)
    pair, _, entries = prefetch.source_material(route)
    return dict(first=pair["first"], last=pair["last"], positions=pair["positions"],
                endpoints=entries, reproduced_predecessor_members=4)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "prefetch", "close"))
    mode = parser.parse_args().mode
    need(os.geteuid() == 0 and __debug__, "use the bound receipt owner")
    os.umask(0o077)
    route = sys.modules[__name__]
    print(json.dumps(check(route) if mode == "check" else run(mode, route)))
