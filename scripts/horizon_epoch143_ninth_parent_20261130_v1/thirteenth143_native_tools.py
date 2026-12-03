"""Qualify epoch 143's thirteenth gate and guard after the verified snapshot restore."""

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
import thirteenth143_prefix as intake
import twelfth143_native_tools as prior
from tenth143_native_tools import GATE, GUARD, PROPERTIES

shared, prefix, machinery = intake.shared, intake.prefix, prior.machinery
BASE = intake.BASE
BOOTSTRAP = BASE / "VERIFIED_BOOTSTRAP.json"
need, read, reference, save = intake.need, intake.read, intake.reference, intake.save
REVISION = "e7251f0e07c941f475056e4adc4e22f23fa889df"
PREVIOUS = dict(path=str(prior.OUTPUT / "deployment-seal-receipt.json"),
                sha256="cfa250108156d86668dfc7513e3d533a074d4ade10b26afd228cd1dcc53fefa1")
PREVIOUS_BUILD = dict(path=str(prior.OUTPUT / "BUILD.json"),
                      sha256="426cfc3a3e2208555f514e9dc851980a940476e855463531758d6e9d6e84d017")
OUTPUT = BASE / "native-tools-v1"
UNIT = "horizon-143-thirteenth-native-"
GUARD_TEST = "thirteenth_hourly_143_guard_requires_its_own_tree_and_receipts"


def compiler_plan(source, *, revision=REVISION, previous=PREVIOUS, previous_build=PREVIOUS_BUILD,
                  previous_revision=prior.REVISION, names=("twelfth", "thirteenth"),
                  changed_dependencies=None, added_dependencies=None):
    before, after = names
    need(source.resolve(strict=True) == source and shared.git(source, "rev-parse", "HEAD").decode().strip() == revision,
         f"use the exact qualified-source candidate for the {after} gate and guard")
    shared.git(source, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    seal, build = read(previous), read(previous_build)
    member, = [member for member in seal["members"] if member["name"] == "BUILD.json"]
    booking = read(build["booking"])
    plan = booking["plan"]
    changed_dependencies = changed_dependencies or {}
    added_dependencies = added_dependencies or {}
    changed = {GATE, GUARD, *changed_dependencies}
    need(member["sha256"] == previous_build["sha256"] and build["source"] == plan["revision"] == previous_revision
         and booking["quote"]["fits"] and not build["producer_started"]
         and changed.issubset(build["compiled_inputs"])
         and all(plan["inputs"][name] == digest for name, digest in build["compiled_inputs"].items()),
         f"different completed {before} native build")
    hashes = {}
    for name in plan["inputs"]:
        raw = (source / name).read_bytes()
        need(raw == shared.git(source, "show", f"{revision}:{name}"), "changed native compiler input " + name)
        hashes[name] = sha256(raw).hexdigest()
    need(all((hashes[name] != digest) == (name in changed) for name, digest in build["compiled_inputs"].items()),
         f"different {after} native compiler dependency scope")
    need(all(hashes[name] == digest for name, digest in changed_dependencies.items()),
         f"different {after} dependency content")
    for name, digest in added_dependencies.items():
        raw = (source / name).read_bytes()
        need(name not in hashes and sha256(raw).hexdigest() == digest
             and raw == shared.git(source, "show", f"{revision}:{name}"), "different new native input " + name)
        hashes[name] = digest
    selectors = {f"epoch143_{before}_hourly": f"epoch143_{after}_hourly",
                 f'feature="epoch143-{before}-hourly"': f'feature="epoch143-{after}-hourly"'}
    commands = [[selectors.get(arg, arg).replace(plan["source"], str(source)) for arg in command]
                for command in plan["commands"]]
    need(all(sum(selector in command for command in commands) == 2 for selector in selectors.values())
         and reference(Path(commands[0][0]))["sha256"] == plan["compiler"], "different native compiler or features")
    for name, digest in plan["externs"].items():
        need(reference(Path(name))["sha256"] == digest, "different native compiler library " + name)
    return dict(source=str(source), revision=revision, previous=previous, previous_build=previous_build,
                inputs=hashes, compiled_members=sorted(build["compiled_inputs"].keys() | added_dependencies.keys()),
                commands=commands,
                compiler=plan["compiler"], externs=plan["externs"])


def source_plan(source):
    return dict(compiler_plan(source), pair=reference(BASE / "GENERATION_PINNED_PAIR.json"),
                predecessor=reference(intake.READER.acceptance), bootstrap=reference(BOOTSTRAP))


def book(source):
    intake.previous.published_source(__file__, intake.__file__, prior.__file__, machinery.__file__)
    plan = source_plan(source)
    pair, boot = read(plan["pair"]), read(plan["bootstrap"])
    scope = intake.plan()
    restore = shared.Intake("thirteenth", intake.READER.last, BASE, intake.previous.PRIVATE / BASE.name,
                            plan["pair"], intake.READER.invocation)
    api = shared.adapter()
    with api["LOCK"].open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        closed = prefix.closed(scope, intake.READER)
        need(boot["predecessor_completed"] and boot["predecessor_acceptance"] == pair["predecessor"] == plan["predecessor"]
             and read(plan["predecessor"])["terminal"] == closed["native"]
             and pair["preceding_owner"] == intake.ACTOR
             and shared.custody(api, pair, read(pair["bootstrap"]), boot["intent"], restore) == plan["bootstrap"],
             "different restored thirteenth input")
        completed = list(BASE.glob("native-tools-[0-9]*/BUILD.json"))
        if completed:
            need(len(completed) == 1, "ambiguous thirteenth native build")
            return machinery.finish(api, completed[0].parent, plan, output=OUTPUT)
        need(not OUTPUT.exists(), "native tool deployment lacks its build")
        quote, roster = intake.quote(api, machinery.DISK, machinery.RAM, 1_000_000,
                                     time_needed=275, closed_prefix=closed)
        need(quote["fits"], "thirteenth native tools exceed available resources or the cadence window")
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
