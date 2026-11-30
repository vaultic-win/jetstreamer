"""Prepare the adjacent epoch 169 snapshot inputs for slots 73,361,961 through 73,368,852."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73355110 as predecessor
from input169_after_73320933 import checkpoint_material
from input169_after_73327837 import prefetch, readers, run
from following_prepare import need, read, reference

prior = predecessor.prior
P = prior.PRIVATE / "epoch169-after-73361960-20261130-v1"
ROOT = prior.RT / "epoch169-from-73361960-20261130-v1"
PREV = predecessor.ROOT
FIRST, LAST = 73_361_961, 73_368_852
IID = "ec5f40a42e5043a2bad3cec6bbc0855b"
BOOT_HASH = "a8e8f348918c68bd8eb48c1300228e806f0a783d218ef195465892c53a3eb04b"
META = dict(path=str(P / "GENERATION_73368852.json"),
            sha256="f3a91661cc1a80fc0df09cac8386c438d5dadb7c20b9defe204f29d7534ee4a5")
GRANT = dict(path=str(PREV / "split-v1/GRANT.json"),
             sha256="4660db6273729044aac00af313ad342a8e51251440bdfeb32d59665a39c0d3c7")
OPERATOR = dict(path=str(PREV / "input-operator-v1/deployment-seal-receipt.json"),
                sha256="84d0c824331888f0399c0afdecea8d215fb56618ec154d98d056b5b6951c9243")
PREFETCH = dict(path=str(PREV / "INPUT_PREFETCH_HANDOFF_V3.json"),
                sha256="9925990156839f7806be723c84f5d2adeceddb56afa3fb6596b8d09b94bd03e7")
PAIR_SHA = "22cd7f2c87ed3a7c8e404345563aa5fc0502dda7b5c063f66fc8556dae2343f6"


def material():
    return checkpoint_material(
        predecessor.P, PAIR_SHA, META, PREV, BOOT_HASH, FIRST, LAST,
        (1634787435940173, 2144974532, 1634787438328376, 2142085003))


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
