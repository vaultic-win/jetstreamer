"""Prepare the private epoch 169 replay from the matched Bank at slot 73,341,365."""
import argparse
from functools import partial
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checkpoint169_after_73334571 as prior
import native169_after_73341365 as build
from input169_after_73341365 import FIRST, IID, LAST, P as INPUT, ROOT

common, shared = prior.common, prior.shared
BASE, PREP = ROOT, ROOT / "VERIFIED_NEXT_INPUTS_AND_NATIVE_ROUTE.json"
FIELD, KEY, ACCOUNT = "current_private169_from_73341365", "checkpoint169_73341365", "checkpoint_169_73341365"
PAIR = common.pinned(INPUT / "CHECKPOINT_PAIR.json", "8acdb1f614e22426ad1585b664d3260a1b96e98e90c7d30d22f9c6942f54c256")
CUSTODY = common.pinned(INPUT / "PREDECESSOR_CUSTODY.json", "0ea107651de242a26d0e8fe2b129f82350804f81b2c7cb6d1f554d99fad74f25")
INPUT_SEAL = common.pinned(build.STAGE / "deployment-seal-receipt.json", build.INPUT_SEAL)
PRICING_SEAL = common.pinned(ROOT / "input-operator-v1/deployment-seal-receipt.json",
                            "0a0ee29a0a93e00b15013d0a99412ff4167924496da8f9ba84364292827640d6")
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
    unit = "horizon-qualify-169-from-73341365-20261130-v1.service"
    alias = "/run/horizon-169-from-73341365-v1"
    field = FIELD
    generations = (1634787434798608, 1634787435864560)
    sizes = (2_132_323_120, 2_133_829_513)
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
