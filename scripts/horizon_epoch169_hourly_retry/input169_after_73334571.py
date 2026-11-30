"""Prepare the adjacent epoch 169 snapshot inputs for slots 73,334,572 through 73,341,365."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73327837 as predecessor
from following_prepare import need, read, reference

prior = predecessor.prior
P = prior.PRIVATE / "epoch169-after-73334571-20261130-v1"
ROOT = prior.RT / "epoch169-from-73334571-20261130-v1"
PREV = predecessor.ROOT
FIRST, LAST = 73_334_572, 73_341_365
IID = "a110baa8804a420d822e64c27973e085"
BOOT_HASH = "bf27590d6f2d3ec4c28d18bfc36a1a8f298a4d48e915f2d600a2231d592d3ec8"
META = dict(path=str(P / "GENERATION_73341365.json"),
            sha256="87ff029b832ae5490b0cbac4cdb81b0706413c5d27ecde25b1ba7cdaf210c4c3")
GRANT = dict(path=str(PREV / "split-v1/GRANT.json"),
             sha256="dba3e5d97bd69164e9ec4cea7b47a6677443b617e7a554250675aee87feee5f1")
OPERATOR = dict(path=str(PREV / "input-operator-v1/deployment-seal-receipt.json"),
                sha256="894358d3ee0cde54718355e0c3543fbfc39c6a35cecf5ee795a1394cbcf3535a")
PREFETCH = dict(path=str(PREV / "INPUT_PREFETCH_HANDOFF_V3.json"),
                sha256="ca54f0c6f001f206aeef711352fac6d0544e933a8df87acf71f153069ecc083d")
PAIR_SHA = "0d3cffbe19a5026be92d9693304e0b719061c24414c612090852d2e5b0bddac2"


def material():
    return predecessor.predecessor.checkpoint_material(
        predecessor.P, PAIR_SHA, META, PREV, BOOT_HASH, FIRST, LAST,
        (1634787437192387, 2127197406, 1634787434798608, 2132323120))


def check(route):
    names = reference(predecessor.P / "checkpoints.txt")
    for live, handoff in ((True, read(PREFETCH)), (False, read(reference(PREV / "INPUT_HANDOFF.json")))):
        package = handoff["operator"]
        if not live:
            need(package == OPERATOR, "different preceding closed operator")
        prior.package(package)
        files = predecessor.readers(handoff["pair"], handoff["predecessor" if live else "custody"],
                                    names, live, predecessor)
        for filename, data in files.items():
            need(data == (Path(package["path"]).parent / filename).read_bytes(),
                 "different reconstructed " + filename)
    pair, _, entries = predecessor.prefetch.source_material(route)
    return dict(first=pair["first"], last=pair["last"], positions=pair["positions"],
                endpoints=entries, reproduced_predecessor_members=4)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "prefetch", "close"))
    mode = parser.parse_args().mode
    need(os.geteuid() == 0 and __debug__, "use the bound receipt owner")
    os.umask(0o077)
    route = sys.modules[__name__]
    print(json.dumps(check(route) if mode == "check" else predecessor.run(mode, route)))
