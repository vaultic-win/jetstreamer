"""Qualify epoch 143's twelfth gate and guard after the verified snapshot restore."""

import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import twelfth143_prefix as intake
import eleventh143_native_tools as prior
from tenth143_native_tools import GATE, GUARD, PROPERTIES

shared, prefix, machinery = intake.shared, intake.prefix, prior.machinery
BASE = intake.BASE
BOOTSTRAP = BASE / "VERIFIED_BOOTSTRAP.json"
need, read, reference, save = intake.need, intake.read, intake.reference, intake.save
REVISION = "a62ab7e38bf4fc00b44e3228cd2a06dc0e361c93"
PREVIOUS = dict(path=str(prior.OUTPUT / "deployment-seal-receipt.json"),
                sha256="e8d45561d36f2bfb304763d056299257cb7903d1b4a717659bf24ed9aaf45f86")
PREVIOUS_BUILD = dict(path=str(prior.OUTPUT / "BUILD.json"),
                      sha256="19be4ab5b541a51e4659ca8bfe1113fcc7297444875b06aba85e0f3a343ad72c")
OUTPUT = BASE / "native-tools-v1"
UNIT = "horizon-143-twelfth-native-"
GUARD_TEST = "twelfth_hourly_143_guard_requires_its_own_tree_and_receipts"


def compiler_plan(source):
    need(source.resolve(strict=True) == source and shared.git(source, "rev-parse", "HEAD").decode().strip() == REVISION,
         "use the exact qualified-source candidate for the twelfth gate and guard")
    shared.git(source, "merge-base", "--is-ancestor", REVISION, "origin/account-updates")
    seal, build = read(PREVIOUS), read(PREVIOUS_BUILD)
    member, = [member for member in seal["members"] if member["name"] == "BUILD.json"]
    booking = read(build["booking"])
    plan = booking["plan"]
    changed = {GATE, GUARD}
    need(member["sha256"] == PREVIOUS_BUILD["sha256"] and build["source"] == plan["revision"] == prior.REVISION
         and booking["quote"]["fits"] and not build["producer_started"]
         and changed.issubset(build["compiled_inputs"])
         and all(plan["inputs"][name] == digest for name, digest in build["compiled_inputs"].items()),
         "different completed eleventh native build")
    hashes = {}
    for name in plan["inputs"]:
        raw = (source / name).read_bytes()
        need(raw == shared.git(source, "show", f"{REVISION}:{name}"), "changed native compiler input " + name)
        hashes[name] = sha256(raw).hexdigest()
    need(all((hashes[name] != digest) == (name in changed) for name, digest in build["compiled_inputs"].items()),
         "different twelfth native compiler dependency scope")
    selectors = {"epoch143_eleventh_hourly": "epoch143_twelfth_hourly",
                 'feature="epoch143-eleventh-hourly"': 'feature="epoch143-twelfth-hourly"'}
    commands = [[selectors.get(arg, arg).replace(plan["source"], str(source)) for arg in command]
                for command in plan["commands"]]
    need(all(sum(selector in command for command in commands) == 2 for selector in selectors.values())
         and reference(Path(commands[0][0]))["sha256"] == plan["compiler"], "different native compiler or features")
    for name, digest in plan["externs"].items():
        need(reference(Path(name))["sha256"] == digest, "different native compiler library " + name)
    return dict(source=str(source), revision=REVISION, previous=PREVIOUS, previous_build=PREVIOUS_BUILD,
                inputs=hashes, compiled_members=sorted(build["compiled_inputs"]), commands=commands,
                compiler=plan["compiler"], externs=plan["externs"])


def source_plan(source):
    return dict(compiler_plan(source), pair=reference(BASE / "GENERATION_PINNED_PAIR.json"),
                predecessor=reference(intake.READER.acceptance), bootstrap=reference(BOOTSTRAP))


def book(source):
    prior.intake.published_source(__file__, intake.__file__, prior.__file__, machinery.__file__)
    plan = source_plan(source)
    pair, boot = read(plan["pair"]), read(plan["bootstrap"])
    scope = intake.plan()
    restore = shared.Intake("twelfth", intake.READER.last, BASE, prior.intake.PRIVATE / BASE.name,
                            plan["pair"], intake.READER.invocation)
    api = shared.adapter()
    with api["LOCK"].open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        closed = prefix.closed(scope, intake.READER)
        need(boot["predecessor_completed"] and boot["predecessor_acceptance"] == pair["predecessor"] == plan["predecessor"]
             and read(plan["predecessor"])["terminal"] == closed["native"]
             and pair["preceding_owner"] == intake.ACTOR
             and shared.custody(api, pair, read(pair["bootstrap"]), boot["intent"], restore) == plan["bootstrap"],
             "different restored twelfth input")
        completed = list(BASE.glob("native-tools-[0-9]*/BUILD.json"))
        if completed:
            need(len(completed) == 1, "ambiguous twelfth native build")
            return machinery.finish(api, completed[0].parent, plan, output=OUTPUT)
        need(not OUTPUT.exists(), "native tool deployment lacks its build")
        quote, roster = intake.quote(api, machinery.DISK, machinery.RAM, 1_000_000,
                                     time_needed=275, closed_prefix=closed)
        need(quote["fits"], "twelfth native tools exceed available resources or the cadence window")
        stamp = str(time.time_ns())
        unit = UNIT + stamp + ".service"
        root = BASE / ("native-tools-" + stamp)
        root.mkdir(mode=0o700)
        (root / "test-files").mkdir(mode=0o700)
        properties = [*PROPERTIES, "ReadWritePaths=" + str(root)]
        script = Path(__file__).resolve()
        ticket = save(root / "BOOKING.json", dict(unit=unit, source=plan["revision"], operator=reference(script),
                      plan=plan, roster=save(root / "ROSTER.json", roster), quote=quote, properties=properties))
        subprocess.run(["systemd-run", "--quiet", "--wait", "--pipe", "--service-type=exec", "--unit=" + unit,
                        *["--property=" + property for property in properties], "--", "/usr/bin/python3", "-IB",
                        str(script), "worker", ticket["path"], ticket["sha256"]], check=True, timeout=265)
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
                                       guard_test=GUARD_TEST)
    else:
        result = compiler_plan(args.source) if args.mode == "check" else book(args.source)
    print(json.dumps(result, sort_keys=True), flush=True)
