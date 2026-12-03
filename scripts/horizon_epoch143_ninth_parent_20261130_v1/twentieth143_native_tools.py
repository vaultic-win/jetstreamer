"""Build the epoch 143 gate and guard for the restored twentieth checkpoint."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import twentieth143_prefix as intake
import nineteenth143_native_tools as prior
from thirteenth143_native_tools import compiler_plan as qualify_tools
from tenth143_native_tools import PROPERTIES

shared, prefix, machinery = intake.shared, intake.prefix, prior.machinery
need, read, reference, save = intake.need, intake.read, intake.reference, intake.save
BASE = intake.BASE
BOOTSTRAP = BASE / "VERIFIED_BOOTSTRAP.json"
OUTPUT = BASE / "native-tools-v1"
UNIT = "horizon-143-twentieth-native-"
REVISION = "03a32ecb3763cf666182b6749b809b6552c779bb"
PREVIOUS = dict(path=str(prior.OUTPUT / "deployment-seal-receipt.json"),
                sha256="528f55def767f9989a5f0c7098898bb9757e1bed9d281cb24fc4c4febf6708dc")
PREVIOUS_BUILD = dict(path=str(prior.OUTPUT / "BUILD.json"),
                      sha256="fcf5c0c6ca6b95103883c4a6ebea21b5c9aa615437e99ce1b986a4ef7c9c8046")
CPU = 250_000
RUNTIME = 180


def compiler_plan(source):
    return qualify_tools(
        source, revision=REVISION, previous=PREVIOUS, previous_build=PREVIOUS_BUILD,
        previous_revision=prior.REVISION, names=("nineteenth", "twentieth"),
        changed_dependencies={
            "scripts/horizon_epoch169_bridge_73184041/repair_scope.rs":
                "44665fae423735be4c908ba5a1545ada1555de42dcb9433921237c11e68aeeb2",
        },
    )


def source_plan(source):
    return dict(compiler_plan(source), pair=reference(BASE / "GENERATION_PINNED_PAIR.json"),
                predecessor=reference(intake.READER.acceptance), bootstrap=reference(BOOTSTRAP))


def book(source):
    intake.previous.published_source(__file__, intake.__file__, prior.__file__, machinery.__file__)
    plan = source_plan(source)
    pair, boot = read(plan["pair"]), read(plan["bootstrap"])
    scope = intake.plan()
    restore = shared.Intake("twentieth", intake.READER.last, BASE, intake.previous.PRIVATE / BASE.name,
                            plan["pair"], intake.READER.invocation)
    api = shared.adapter()
    with api["LOCK"].open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        closed = prefix.closed(scope, intake.READER)
        need(boot["predecessor_completed"] and boot["predecessor_acceptance"] == pair["predecessor"] == plan["predecessor"]
             and read(plan["predecessor"])["terminal"] == closed["native"]
             and pair["preceding_owner"] == intake.ACTOR
             and shared.custody(api, pair, read(pair["bootstrap"]), boot["intent"], restore) == plan["bootstrap"],
             "different restored twentieth input")
        completed = list(BASE.glob("native-tools-[0-9]*/BUILD.json"))
        if completed:
            need(len(completed) == 1, "ambiguous twentieth native build")
            return machinery.finish(api, completed[0].parent, plan, output=OUTPUT)
        need(not OUTPUT.exists(), "native tool deployment lacks its build")
        price, roster = intake.quote(api, machinery.DISK, machinery.RAM, CPU,
                                     time_needed=RUNTIME + 25, closed_prefix=closed)
        need(price["fits"], f"twentieth native quote refused: {price['margins']}, "
             f"{round(price['observer_deadline'] - time.time())} seconds to observation")
        stamp = str(time.time_ns())
        unit = UNIT + stamp + ".service"
        root = BASE / ("native-tools-" + stamp)
        root.mkdir(mode=0o700)
        (root / "test-files").mkdir(mode=0o700)
        properties = [prop for prop in PROPERTIES if not prop.startswith(("CPUQuota=", "RuntimeMaxSec="))]
        properties.extend((f"CPUQuota={CPU / 10_000:g}%", f"RuntimeMaxSec={RUNTIME}", "ReadWritePaths=" + str(root)))
        script = Path(__file__).resolve()
        ticket = save(root / "BOOKING.json", dict(unit=unit, source=REVISION, operator=reference(script),
                      plan=plan, roster=save(root / "ROSTER.json", roster), quote=price, properties=properties))
        subprocess.run(["systemd-run", "--quiet", "--wait", "--pipe", "--service-type=exec", "--unit=" + unit,
                        *["--property=" + prop for prop in properties], "--", "/usr/bin/python3", "-IB",
                        str(script), "worker", ticket["path"], ticket["sha256"]], check=True, timeout=RUNTIME + 15)
        return machinery.finish(api, root, plan, output=OUTPUT)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for mode in ("check", "build"):
        modes.add_parser(mode).add_argument("source", type=Path)
    worker = modes.add_parser("worker")
    worker.add_argument("ticket")
    worker.add_argument("digest")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the retained build receipt owner")
    os.umask(0o077)
    if args.mode == "worker":
        result = machinery.build_tools(dict(path=args.ticket, sha256=args.digest), base=BASE, unit_prefix=UNIT,
                                       operator=Path(__file__).resolve(), recipe=source_plan, revision=REVISION,
                                       guard_test="twentieth_hourly_143_guard_requires_its_own_tree_and_receipts")
    else:
        result = compiler_plan(args.source) if args.mode == "check" else book(args.source)
    print(json.dumps(result, sort_keys=True), flush=True)
