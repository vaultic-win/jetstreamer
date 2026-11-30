"""Bind the adjacent NY5 inputs after epoch 169 checkpoint 73,327,837."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73320933 as predecessor
from following_prepare import git, need, read, reference, seal
from input169_after_73300335 import persist_json, rewrite

prior, prefetch = predecessor.prior, predecessor.prefetch
P = prior.PRIVATE / "epoch169-after-73327837-20261130-v1"
ROOT = prior.RT / "epoch169-from-73327837-20261130-v1"
PREV = predecessor.ROOT
FIRST, LAST = 73_327_838, 73_334_571
IID = "8b46180c534c4fd493a82781c58e0c46"
BOOT_HASH = "f28da92b0fd809a6e50ee8ae06dc2535486e7aaf7c28655de782dc6aff92e81a"
META = dict(path=str(P / "GENERATION_73334571.json"),sha256="2ba5b5887e36638ccbe4752c4bab52d77b0950963766666be10426abba1dda37")
GRANT = dict(path=str(PREV / "split-v1/GRANT.json"),sha256="61928029d17268f745fe7906da0bfca63154d9a6048496e269d92982cc1c1732")
OPERATOR = dict(path=str(PREV / "input-operator-v1/deployment-seal-receipt.json"),sha256="35353d1c96a070485837ea22286b593b235a4af65b6144d6a921ecd06041528b")
PREFETCH = dict(path=str(PREV / "INPUT_PREFETCH_HANDOFF_V3.json"),sha256="d2dd3a561661e81b66b032b63e1d176085e4df2495e01a8f724442f05e39ad18")
PAIR_SHA = "d8825b8b104a4e2e60a523506e1f02bb745064b39ddb5b1f9da8787d06ea3d14"


def material():
    return predecessor.checkpoint_material(predecessor.P,PAIR_SHA,META,PREV,BOOT_HASH,FIRST,LAST,
                                         (1634787437156938,2125038546,1634787437192387,2127197406))


def readers(pair, custody, names, live):
    handoff = read(PREFETCH) if live else read(reference(PREV / "INPUT_HANDOFF.json"))
    package = handoff["operator"]
    prior.package(package)
    folder = Path(package["path"]).parent
    need(package == (read(PREFETCH)["operator"] if live else OPERATOR), "different preceding input operator")
    previous_custody = handoff["predecessor"] if live else handoff["custody"]
    common = {"73320933": "73327837", handoff["pair"]["sha256"]:pair["sha256"], predecessor.BOOT_HASH:BOOT_HASH}
    shared_stage = dict(common, **{previous_custody["sha256"]:custody["sha256"],
                        reference(predecessor.P/"checkpoints.txt")["sha256"]:names["sha256"],
                        "checkpoint_169_73314141_accounting":"checkpoint_169_73320933_accounting",predecessor.IID:IID,
                        "1634787433130418,2120896257,1634787437156938,2125038546":"1634787437156938,2125038546,1634787437192387,2127197406"})
    stream = dict(common, **{"SLOT = 73_327_837":"SLOT = 73_334_571","1634787437156938":"1634787437192387",
                             "(73_320_934, SLOT, 6_904)":"(73_327_838, SLOT, 6_734)","2_125_038_546":"2_127_197_406"})
    return {"stage.py":rewrite((folder/"stage.py").read_text(),shared_stage),
            "stream.py":rewrite((folder/"stream.py").read_text(),stream)}


def prefetched(pair, custody, names, route):
    need(route is sys.modules[__name__],"different checkpoint inputs")
    return readers(pair,custody,names,True)


def run(mode):
    repo = HERE.parents[1]
    revision = git(repo,"rev-parse","HEAD").decode().strip()
    git(repo,"merge-base","--is-ancestor",revision,"origin/account-updates")
    for f in (Path(__file__), Path(predecessor.__file__), Path(prefetch.__file__)):
        need(git(repo,"show",revision+":"+str(f.relative_to(repo)))==f.read_bytes(),"unpublished source "+f.name)
    if mode == "prefetch":
        return prefetch.main(sys.modules[__name__],version=3,derive=prefetched)
    pair,custody,names,source = predecessor.closed_inputs(sys.modules[__name__])
    ROOT.mkdir(mode=0o700,exist_ok=True)
    staging = ROOT/"input-source-v1"
    staging.mkdir(mode=0o700,exist_ok=True)
    files = {}
    for name,body in readers(pair,custody,names,False).items():
        prior.persist(staging/name,body,0o444)
        files[name] = staging/name,0o444
    pkg = seal(ROOT/"input-operator-v1",files,ROOT/"INPUT_OPERATOR_V1_PLAN.json")
    return persist_json(ROOT/"INPUT_HANDOFF.json",dict(revision=revision,operator=pkg,pair=pair,custody=custody,
                        source=source,predecessor=read(source)["predecessor"],next=["fixture","terminal","bootstrap"]))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("prefetch","close","check"))
    mode=parser.parse_args().mode
    need(os.geteuid()==0 and __debug__,"use the bound receipt owner")
    os.umask(0o077)
    if mode=="check":
        r=prefetch.source_material(sys.modules[__name__])
        print(json.dumps(dict(first=r[0]["first"],last=r[0]["last"],positions=r[0]["positions"],endpoints=r[2])))
    else:
        print(json.dumps(run(mode)))
