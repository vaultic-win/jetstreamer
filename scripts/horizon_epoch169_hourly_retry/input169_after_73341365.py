"""Prepare the adjacent epoch 169 snapshot inputs for slots 73,341,366 through 73,348,190."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73334571 as predecessor
from input169_after_73320933 import checkpoint_material
from input169_after_73327837 import prefetch, readers, run
from following_prepare import need, read, reference

prior = predecessor.prior
P = prior.PRIVATE / "epoch169-after-73341365-20261130-v1"
ROOT = prior.RT / "epoch169-from-73341365-20261130-v1"
PREV = predecessor.ROOT
FIRST, LAST = 73_341_366, 73_348_190
IID = "1859b5c642424c14905ccc8bcea443ae"
BOOT_HASH = "b3ea2ac2c0bac4c23cee3a5ab90f1aac11aaab9ee56727d384676d03d8bbb8cf"
META = dict(path=str(P / "GENERATION_73348190.json"),
            sha256="017fbd964ba45a321b25c52f8cd8b9ae8e6c5fa73640f9a4228f0ef282ab440b")
GRANT = dict(path=str(PREV / "split-v1/GRANT.json"),
             sha256="90494f16c893375b05abaf382c2ba4bd82da8763849fb927b887ba688d21d469")
OPERATOR = dict(path=str(PREV / "input-operator-v1/deployment-seal-receipt.json"),
                sha256="d6b7b9816544143be78e1138073ae1ae882d2b4c1b11f7554fa051cd967a5aeb")
PREFETCH = dict(path=str(PREV / "INPUT_PREFETCH_HANDOFF_V3.json"),
                sha256="92ef8e096747d8b51334e8253b95983e8dfb4321a9939dd0a5197e6ad7110a2d")
PAIR_SHA = "f4ef815135f8565b9a9892a65b51c159029a63426d68f6d59ccc47bdb3764619"


def material():
    return checkpoint_material(
        predecessor.P, PAIR_SHA, META, PREV, BOOT_HASH, FIRST, LAST,
        (1634787434798608, 2132323120, 1634787435864560, 2133829513))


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
