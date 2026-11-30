"""Prepare the private epoch 169 replay from the matched Bank at slot 73,355,110."""
import argparse
from functools import partial
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checkpoint169_after_73348190 as prior
import native169_after_73355110 as build
from input169_after_73355110 import FIRST, IID, LAST, P as INPUT, ROOT

common, shared = prior.common, prior.shared
BASE, PREP = ROOT, ROOT / "VERIFIED_NEXT_INPUTS_AND_NATIVE_ROUTE.json"
FIELD, KEY, ACCOUNT = "current_private169_from_73355110", "checkpoint169_73355110", "checkpoint_169_73355110"
PAIR = common.pinned(INPUT / "CHECKPOINT_PAIR.json", "22cd7f2c87ed3a7c8e404345563aa5fc0502dda7b5c063f66fc8556dae2343f6")
CUSTODY = common.pinned(INPUT / "PREDECESSOR_CUSTODY.json", "1e951e29e87b6556480f674aeedf7240c4dddea13dd7689135ba2166f3feab93")
INPUT_SEAL = common.pinned(build.STAGE / "deployment-seal-receipt.json", build.INPUT_SEAL)
PRICING_SEAL = common.pinned(ROOT / "input-operator-v1/deployment-seal-receipt.json",
                            "84d0c824331888f0399c0afdecea8d215fb56618ec154d98d056b5b6951c9243")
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
    unit = "horizon-qualify-169-from-73355110-20261130-v1.service"
    alias = "/run/horizon-169-from-73355110-v1"
    field = FIELD
    generations = (1634787437712057, 1634787435940173)
    sizes = (2_135_066_688, 2_144_974_532)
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
