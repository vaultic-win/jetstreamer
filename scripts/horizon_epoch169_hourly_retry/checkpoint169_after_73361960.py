"""Prepare the private epoch 169 replay from the matched Bank at slot 73,361,960."""
import argparse
from functools import partial
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checkpoint169_after_73355110 as prior
import native169_after_73361960 as build
from input169_after_73361960 import FIRST, IID, LAST, P as INPUT, ROOT

common, shared = prior.common, prior.shared
BASE, PREP = ROOT, ROOT / "VERIFIED_NEXT_INPUTS_AND_NATIVE_ROUTE.json"
FIELD, KEY, ACCOUNT = "current_private169_from_73361960", "checkpoint169_73361960", "checkpoint_169_73361960"
PAIR = common.pinned(INPUT / "CHECKPOINT_PAIR.json", "ce5dcdfa2dd3c38f93ab1b7687dbaac4896dd3908f9a764c0fe9b334d794d3f3")
CUSTODY = common.pinned(INPUT / "PREDECESSOR_CUSTODY.json", "47df4202c41fb294701ad9dd12e7c999080673821514e14416a77961b32c4f2c")
INPUT_SEAL = common.pinned(build.STAGE / "deployment-seal-receipt.json", build.INPUT_SEAL)
PRICING_SEAL = common.pinned(ROOT / "input-operator-v1/deployment-seal-receipt.json",
                            "44a6013891ada282e1a0dad9556a390a4bb7461d2801e5e5be1b6a07c8174a2b")
predecessor = partial(shared.predecessor, PAIR, CUSTODY, first=FIRST, last=LAST,
                      previous_unit=prior.Route.unit, iid=IID)
native_inputs = partial(shared.native_inputs, base=ROOT, package=build.STAGE, operator=INPUT_SEAL,
                        pair_ref=common.pinned(INPUT / "PREFETCH_PAIR.json", build.PAIR), native_base=build.REV)


class Route(prior.Route):
    first, last = FIRST, LAST
    previous_first = prior.Route.first
    previous_root, previous_pkg = prior.BASE, prior.Route.pkg
    previous_unit, previous_alias, previous_run = prior.Route.unit, prior.Route.alias, prior.Route.run
    previous_iid = IID
    base, run, pkg = ROOT, common.prior.PRIVATE / ROOT.name, ROOT / "operator-48-v1"
    unit = "horizon-qualify-169-from-73361960-20261130-v1.service"
    alias = "/run/horizon-169-from-73361960-v1"
    field = FIELD
    generations = (1634787435940173, 1634787438328376)
    sizes = (2_144_974_532, 2_142_085_003)
    sources = [Path(__file__).resolve(), Path(build.__file__).resolve(), Path(build.intake.__file__).resolve(),
               *prior.Route.sources]
    preparation_file, pair, predecessor_custody = PREP, PAIR, CUSTODY
    closed_bootstrap_operator = PRICING_SEAL
    previous_key, key = prior.KEY, KEY
    previous_account, account = prior.ACCOUNT, ACCOUNT
    previous_field, former_parent_field = prior.FIELD, prior.Route.previous_field
    former_parent_iid = prior.Route.previous_iid
    previous_scope_depth = prior.Route.previous_scope_depth + 1
    previous_evidence = staticmethod(predecessor)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("completion")
    parser.add_argument("sha256")
    parser.add_argument("revision")
    args = parser.parse_args()
    pin = common.pinned(Path(args.completion), args.sha256)
    print(json.dumps(shared.prepare(pin, args.revision, Route, native_inputs, INPUT_SEAL), sort_keys=True))
