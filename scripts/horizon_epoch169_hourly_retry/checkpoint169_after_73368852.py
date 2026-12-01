"""Prepare epoch 169's next private replay after the verified v2 retry."""
import argparse
from functools import partial
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checkpoint169_after_73361960 as prior
import native169_after_73368852 as build
from input169_after_73368852 import FAILED, FIRST, IID, LAST, P as INPUT, PREV, ROOT

common, shared = prior.common, prior.shared
BASE, PREP = ROOT, ROOT / "VERIFIED_NEXT_INPUTS_AND_NATIVE_ROUTE.json"
FIELD, KEY, ACCOUNT = "current_private169_from_73368852", "checkpoint169_73368852", "checkpoint_169_73368852"
PAIR = common.pinned(INPUT / "CHECKPOINT_PAIR.json", build.PAIR)
CUSTODY = common.pinned(INPUT / "PREDECESSOR_CUSTODY.json", build.CUSTODY)
INPUT_SEAL = common.pinned(build.STAGE / "deployment-seal-receipt.json", build.INPUT_SEAL)
PRICING_SEAL = INPUT_SEAL
native_inputs = partial(shared.native_inputs, base=BASE, package=build.STAGE, operator=INPUT_SEAL,
                        pair_ref=PAIR, native_base=build.REV)


def predecessor():
    pair, pins, interface = shared.predecessor(
        PAIR, CUSTODY, first=FIRST, last=LAST, previous_unit=Route.previous_unit, iid=IID)
    scope = common.bind(pins["scope"])
    retry = scope["retry_predecessors"]
    common.need(interface["scope"] == pins["scope"] and interface["retry_predecessors"] == retry
                and retry["failed_attempt"] == FAILED and common.bind(FAILED)["no_grant"]
                and not retry["resource_credit_bytes"], "different epoch 169 retry lineage")
    common.bind(retry["peer_guard_drain"])
    return pair, pins, interface


class Route(prior.Route):
    first, last = FIRST, LAST
    previous_first = prior.Route.first
    previous_root, previous_pkg = PREV, PREV / "operator-48-v1"
    previous_unit = prior.Route.unit.replace("-v1.service", "-v2.service")
    previous_alias = prior.Route.alias.removesuffix("-v1") + "-v2"
    previous_run = prior.Route.run.with_name(PREV.name)
    previous_iid = IID
    previous_route_suffix = "-retry"
    base, run, pkg = BASE, common.prior.PRIVATE / BASE.name, BASE / "operator-48-v1"
    unit = "horizon-qualify-169-from-73368852-20261130-v1.service"
    alias = "/run/horizon-169-from-73368852-v1"
    field = FIELD
    generations = (1634787438328376, 1634787438960538)
    sizes = (2_142_085_003, 2_133_709_558)
    sources = [Path(__file__).resolve(), Path(build.__file__).resolve(), Path(build.intake.__file__).resolve(),
               Path(shared.__file__).resolve(), *prior.Route.sources]
    preparation_file, pair, predecessor_custody = PREP, PAIR, CUSTODY
    previous_key, key = prior.KEY + "_retry", KEY
    previous_account, account = prior.ACCOUNT + "_retry", ACCOUNT
    previous_field, former_parent_field = prior.FIELD + "_retry", prior.Route.previous_field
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
