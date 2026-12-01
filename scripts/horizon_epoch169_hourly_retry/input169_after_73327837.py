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


def generation_tuple(pair):
    return ",".join(str(pair[key][field]) for key in ("bootstrap", "terminal")
                    for field in ("generation", "size"))


def readers(pair, custody, names, live, route=None, *, template_root=None, accounting=None):
    route = route or sys.modules[__name__]
    old = route.predecessor
    template_root = template_root or route.PREV
    handoff = read(route.PREFETCH) if live else read(reference(template_root / "INPUT_HANDOFF.json"))
    package = handoff["operator"]
    if not live:
        need(package == route.OPERATOR, "different preceding closed input operator")
    replacement = None if live else getattr(route, "CLOSED_TEMPLATE", None)
    if replacement:
        need(Path(replacement["path"]).parent == template_root / "input-operator-v2",
             "different reviewed closed input template")
        package = replacement
    prior.package(package)
    folder = Path(package["path"]).parent
    source_dir = "input-prefetch-v3" if live else "input-operator-v2" if replacement else "input-operator-v1"
    need(folder == template_root / source_dir,
         "different preceding input operator path")
    before, after = read(handoff["pair"]), read(pair)
    need(before["first"] == old.FIRST and before["last"] == old.LAST == route.FIRST - 1
         and after["first"] == route.FIRST and after["last"] == route.LAST
         and before["terminal"] == after["bootstrap"], "nonadjacent pair")
    previous_custody = handoff["predecessor"] if live else handoff["custody"]
    previous_accounting = getattr(route, "PREVIOUS_ACCOUNTING",
                                  f"checkpoint_169_{old.predecessor.FIRST - 1}_accounting")
    common = {str(old.FIRST - 1): str(route.FIRST - 1),
              handoff["pair"]["sha256"]: pair["sha256"], old.BOOT_HASH: route.BOOT_HASH}
    stage = common | {
        previous_custody["sha256"]: custody["sha256"],
        reference(old.P / "checkpoints.txt")["sha256"]: names["sha256"],
        previous_accounting: accounting or f"checkpoint_169_{old.FIRST - 1}_accounting",
        old.IID: route.IID, generation_tuple(before): generation_tuple(after),
    }
    def slot_expression(data):
        return f"({data['first']:_}, SLOT, {data['positions']:_})"
    stream = common | {
        f"SLOT = {old.LAST:_}": f"SLOT = {route.LAST:_}",
        before["terminal"]["generation"]: after["terminal"]["generation"],
        slot_expression(before): slot_expression(after),
        f"{before['terminal']['size']:_}": f"{after['terminal']['size']:_}",
    }
    if replacement:
        stage["OP = ROOT/'input-operator-v2'"] = "OP = ROOT/'input-operator-v1'"
        stage[old.ROOT.name] = route.ROOT.name
        stage[old.P.name] = stream[old.P.name] = route.P.name
    return {"stage.py": rewrite((folder / "stage.py").read_text(), stage),
            "stream.py": rewrite((folder / "stream.py").read_text(), stream)}


def prefetched(pair, custody, names, route):
    return readers(pair, custody, names, True, route)


def run(mode, route=None, *, template_root=None, accounting=None, closed_options=None):
    route = route or sys.modules[__name__]
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for module in (route, route.predecessor, sys.modules[__name__], predecessor, prefetch, prior):
        f = Path(module.__file__)
        need(git(repo, "show", revision + ":" + str(f.relative_to(repo))) == f.read_bytes(),
             "unpublished source " + f.name)
    if mode == "prefetch":
        return prefetch.main(route, version=3, derive=prefetched)
    need(mode == "close", "unknown input phase")
    pair, custody, names, source = predecessor.closed_inputs(route, **(closed_options or {}))
    route.ROOT.mkdir(mode=0o700, exist_ok=True)
    staging = route.ROOT / "input-source-v1"
    staging.mkdir(mode=0o700, exist_ok=True)
    files = {}
    for name, body in readers(pair, custody, names, False, route, template_root=template_root, accounting=accounting).items():
        prior.persist(staging / name, body, 0o444)
        files[name] = staging / name, 0o444
    package = seal(route.ROOT / "input-operator-v1", files, route.ROOT / "INPUT_OPERATOR_V1_PLAN.json")
    return persist_json(route.ROOT / "INPUT_HANDOFF.json",
                        dict(revision=revision, operator=package, pair=pair, custody=custody,
                             source=source, predecessor=read(source)["predecessor"],
                             next=["fixture", "terminal", "bootstrap"]))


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
