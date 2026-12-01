"""Prepare the epoch 169 replay after the verified Bank at slot 73,375,639."""
import argparse
from functools import partial
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checkpoint169_after_73368852 as prior
import native169_after_73375639 as build
from input169_after_73375639 import FIRST, IID, LAST, P as INPUT, PREV, ROOT

common, shared = prior.common, prior.shared
BASE, PREP = ROOT, ROOT / "VERIFIED_NEXT_INPUTS_AND_NATIVE_ROUTE.json"
FIELD = "current_private169_from_73375639"
KEY = "checkpoint169_73375639"
ACCOUNT = "checkpoint_169_73375639"
PAIR = common.pinned(INPUT / "CHECKPOINT_PAIR.json", build.PAIR)
CUSTODY = common.pinned(INPUT / "PREDECESSOR_CUSTODY.json", build.CUSTODY)
INPUT_SEAL = common.pinned(build.STAGE / "deployment-seal-receipt.json", build.INPUT_SEAL)
PRICING_SEAL = INPUT_SEAL
native_inputs = partial(shared.native_inputs, base=BASE, package=build.STAGE, operator=INPUT_SEAL,
                        pair_ref=PAIR, native_base=build.REV)
predecessor = partial(shared.predecessor, PAIR, CUSTODY, first=FIRST, last=LAST,
                      previous_unit=prior.Route.unit, iid=IID)


class Route(prior.Route):
    first, last = FIRST, LAST
    previous_first = prior.Route.first
    previous_root, previous_pkg = PREV, prior.Route.pkg
    previous_unit, previous_alias, previous_run = prior.Route.unit, prior.Route.alias, prior.Route.run
    previous_iid = IID
    previous_route_suffix = ""
    base, run, pkg = BASE, common.prior.PRIVATE / BASE.name, BASE / "operator-48-v1"
    unit = "horizon-qualify-169-from-73375639-20261130-v1.service"
    alias = "/run/horizon-169-from-73375639-v1"
    field = FIELD
    generations = (1634787438960538, 1634787437514400)
    sizes = (2_133_709_558, 2_145_340_180)
    sources = [Path(__file__).resolve(), Path(build.__file__).resolve(), Path(build.intake.__file__).resolve(),
               *prior.Route.sources]
    preparation_file, pair, predecessor_custody = PREP, PAIR, CUSTODY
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
