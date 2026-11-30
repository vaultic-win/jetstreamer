"""Prepare the adjacent epoch 169 snapshot inputs for slots 73,355,111 through 73,361,960."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73348190 as predecessor
from input169_after_73320933 import checkpoint_material
from input169_after_73327837 import prefetch, readers, run
from following_prepare import need, read, reference

prior = predecessor.prior
P = prior.PRIVATE / "epoch169-after-73355110-20261130-v1"
ROOT = prior.RT / "epoch169-from-73355110-20261130-v1"
PREV = predecessor.ROOT
FIRST, LAST = 73_355_111, 73_361_960
IID = "89f5fe4c06c84966a5a0e9bfaa5cfa43"
BOOT_HASH = "7e1342611352bc81855dd8ffe5eddd4df9688586aac7435c82b594ab44b3982e"
META = dict(path=str(P / "GENERATION_73361960.json"),
            sha256="80f90d2449706c8f19cb1cd9ffded1eba3a4ecfc62603461adc4602df8d0f38b")
GRANT = dict(path=str(PREV / "split-v1/GRANT.json"),
             sha256="3a99fde2274db0c1f7943e5411749362663f341db244e8997e81c09201da4f90")
OPERATOR = dict(path=str(PREV / "input-operator-v1/deployment-seal-receipt.json"),
                sha256="09b84e0da5588c2d1f10fd9d432a59fa1b41d9a4376eb74e80b427763b60ef1a")
PREFETCH = dict(path=str(PREV / "INPUT_PREFETCH_HANDOFF_V3.json"),
                sha256="6e8714fbcdc3f2ad6c6405cc74a2cca995bf68a86d3d382fda7acba853ce63a6")
PAIR_SHA = "4f182ab583b716efe33b7e148dfc4b96a0e6202536510ea5bfec30d0b80e285e"


def material():
    return checkpoint_material(
        predecessor.P, PAIR_SHA, META, PREV, BOOT_HASH, FIRST, LAST,
        (1634787437712057, 2135066688, 1634787435940173, 2144974532))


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
