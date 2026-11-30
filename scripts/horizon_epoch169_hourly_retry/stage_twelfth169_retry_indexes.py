"""Exercise the retry gate's three exact read-only indexes in an isolated native fixture."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import sys
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]

import qualify_held169_indexes as fixture
from checkpoint169_registration import frozen, need, read
from following_prepare import git
from prepare_twelfth169_retry import BASE, OLD_INTERFACE, ROOT, SOURCE, Route, original, verified_predecessors
from stage169_after_73286733 import context, pricing

UNIT = "horizon-169-from-73361960-retry-held-index-fixture.service"


def qualify(revision):
    previous = verified_predecessors()
    interface = frozen(BASE / "INTERFACE_48.json")
    model = read(interface)
    need(model["original_interface"] == OLD_INTERFACE and model["retry_predecessors"] == previous
         and model["unit"] == Route.unit and model["field"] == Route.field, "Changed retry operator context")
    ctx = context(SimpleNamespace(BASE=BASE, FIRST=Route.first,
                                  INPUT_SEAL=original.INPUT_SEAL, PRICING_SEAL=original.PRICING_SEAL),
                  Path(__file__).resolve(), physical_price=True)
    need(ctx.api["package"](Route.pkg) == model["provider"]
         and model["reader"] == frozen(Route.pkg / "status169.py"), "Changed retry deployment")
    prior_indexes = frozen(ROOT / "HELD_INDEX_ACCESS.json")
    old_index = read(prior_indexes)
    need(old_index["interface"] == OLD_INTERFACE and not old_index["production_started"],
         "Invalid original twelfth index witness")
    final = BASE / "HELD_INDEX_ACCESS.json"
    if final.exists():
        pin = frozen(final)
        saved = read(pin)
        need(saved["interface"] == interface and saved["native"] == model["guard_validation"]
             and saved["predecessor_indexes"] == prior_indexes
             and saved["actual"]["invocation"] == saved["pid1"]["INVOCATION_ID"]
             and not saved["production_started"], "Different retained retry index witness")
        return pin

    layout = SimpleNamespace(**runpy.run_path(str(Route.pkg / "layout.py")))
    for unit in (UNIT, layout.UNIT, layout.TIMER, layout.TIMER.replace(".timer", ".service")):
        status = layout.manager(unit)
        need(status["ActiveState"] in ("inactive", "failed") and not status["Job"]
             and not status.get("ControlGroup"), f"Occupied retry unit {unit}")
    production_paths = (layout.DATA, layout.RUN, layout.ALLOW.parent)
    need(not any(os.path.lexists(path) for path in production_paths), "Retry production paths already exist")
    booking, _ = pricing("HELD_INDEX", dict(home=fixture.HOME_BUDGET, ram=fixture.CAP, cpu=500_000),
                         dict(interface=interface, predecessor=prior_indexes, source=revision, unit=UNIT), ctx)
    directory = BASE / f"held-index-fixture-{time.time_ns()}"
    directory.mkdir(mode=0o700)
    helper = Route.pkg / "held169_outcome.py"
    actual, guard, plan, pid1 = fixture.observe_fixture(layout, directory, UNIT, Path(__file__).resolve(), helper)
    seed = frozen(directory / "SEED.json")
    case, = read(seed)["cases"]
    prior = {(tuple(row["identity"]), row["header"], row["position"]) for row in old_index["actual"]["indexes"]}
    observed = {(tuple(row["identity"]), row["header"], row["position"]) for row in actual["indexes"]}
    need(case["exit"] == 0 and case["projections"] == 3
         and (case["producer_uid"], case["producer_gid"]) == (1001, 1003)
         and len(actual["indexes"]) == len(prior) == 3 and observed == prior
         and actual["invocation"] == pid1["INVOCATION_ID"] and not any(os.path.lexists(p) for p in production_paths),
         "Changed compact indexes, invocation or fixture drain")
    return layout.save(final, dict(interface=interface, native=model["guard_validation"], booking=booking,
                       helper=frozen(helper), predecessor_indexes=prior_indexes, seed=seed, actual=actual,
                       guard=guard, guard_plan=plan, pid1=pid1, fixture_unit=UNIT,
                       production_unit=layout.UNIT, production_started=False), 0o400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("qualify")
    actions.add_parser("inside").add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.action == "inside":
        fixture.inside(args.directory, package=Route.pkg, unit=UNIT)
    else:
        need(os.geteuid() == 0 and __debug__, "Use the privileged fixture controller")
        os.umask(0o077)
        revision = git(SOURCE, "rev-parse", "HEAD").decode().strip()
        original.common.published(revision, [Path(__file__).resolve(), Path(fixture.__file__).resolve()])
        api = runpy.run_path(str(Path(original.PRICING_SEAL["path"]).with_name("stage.py")))
        with api["LOCK"].open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            print(json.dumps(qualify(revision), sort_keys=True))
