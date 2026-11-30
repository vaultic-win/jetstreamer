"""Qualify the eighth epoch 143 gate and guard on the exact seventh native toolchain."""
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
import eighth143_predecessor as prefix
import seventh143_native_tools as previous
import sixth143_native_tools as machinery
from eighth143_inputs import require_owner
from eighth143_inputs import BASE, shared, git, need, read, reference, save

REVISION = "d5c1acbb8c63d5415061279fd3004b2a3f0245c8"
PRIOR = dict(path=str(previous.OUTPUT / "BUILD.json"),
             sha256="cf31735b6cdc591c87784f10b8c9dcf21037e2ace745a25e7ba6f34b6b88a133")
PRIOR_SEAL = "841dc72ec068aac3ff88cf170903f9aea91304bd857d030d4c2d7ea1661fcfa0"
UNIT = "horizon-143-eighth-native-"
OUTPUT = BASE / "native-tools-v1"
GATE, GUARD = previous.GATE, previous.GUARD
GUARD_TEST = "eighth_hourly_143_guard_requires_its_own_tree_and_receipts"
PROPERTIES = (
    "CPUQuota=100%", "CPUQuotaPeriodSec=100ms", "MemoryMax=1G", "MemorySwapMax=0", "TasksMax=64",
    "RuntimeMaxSec=250", "TimeoutStopSec=8", "Restart=no", "ProtectSystem=strict", "ProtectHome=read-only",
    "PrivateDevices=yes", "PrivateNetwork=yes", "NoNewPrivileges=yes", "UMask=0077", "LimitCORE=0",
    "TemporaryFileSystem=/tmp:rw,nosuid,nodev,exec,noswap,size=160M,mode=1777",
)


def source_plan(source):
    need(source.resolve(strict=True) == source and git(source, "rev-parse", "HEAD").decode().strip() == REVISION,
         "use the exact eighth gate and guard checkout")
    git(source, "merge-base", "--is-ancestor", REVISION, "origin/account-updates")
    pin = dict(path=str(previous.OUTPUT / "deployment-seal-receipt.json"), sha256=PRIOR_SEAL)
    seal, built = read(pin), read(PRIOR)
    row, = (row for row in seal["members"] if row["name"] == "BUILD.json")
    original = read(built["booking"])
    prior = original["plan"]
    need(row["sha256"] == PRIOR["sha256"] and built["source"] == prior["revision"] == previous.REVISION
         and original["quote"]["fits"] and not built["producer_started"]
         and {GATE, GUARD}.issubset(built["compiled_inputs"])
         and all(prior["inputs"][name] == digest for name, digest in built["compiled_inputs"].items()),
         "different completed seventh native build")
    hashes = {}
    for name in prior["inputs"]:
        raw = (source / name).read_bytes()
        need(raw == git(source, "show", f"{REVISION}:{name}"), "changed native compile input " + name)
        hashes[name] = sha256(raw).hexdigest()
    need(all(hashes[name] == digest for name, digest in built["compiled_inputs"].items() if name not in {GATE, GUARD})
         and all(hashes[name] != prior["inputs"][name] for name in (GATE, GUARD)),
         "unexpected changes in eighth gate or guard dependencies")
    selectors = {"epoch143_seventh_hourly": "epoch143_eighth_hourly",
                 'feature="epoch143-seventh-hourly"': 'feature="epoch143-eighth-hourly"'}
    commands = [[selectors.get(argument, argument).replace(prior["source"], str(source)) for argument in args]
                for args in prior["commands"]]
    need(all(sum(selector in args for args in commands) == 2 for selector in selectors.values())
         and reference(Path(commands[0][0]))["sha256"] == prior["compiler"], "different eighth toolchain")
    for path, digest in prior["externs"].items():
        need(reference(Path(path))["sha256"] == digest, "different compiler library " + path)
    return dict(source=str(source), revision=REVISION, previous=pin, previous_build=PRIOR, pair=prefix.PAIR,
                inputs=hashes, compiled_members=sorted(built["compiled_inputs"]), commands=commands,
                compiler=prior["compiler"], externs=prior["externs"])


def book(source):
    plan = source_plan(source)
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for module in (Path(__file__), Path(previous.__file__), Path(machinery.__file__), Path(prefix.__file__), Path(shared.__file__)):
        path = module.resolve()
        need(path.read_bytes() == git(repo, "show", f"{revision}:{path.relative_to(repo)}"),
             "unpublished native compile controller " + path.name)
    need(prefix.plan()==read(reference(prefix.PLAN)), "different seventh producer or verification plan")
    api = shared.adapter()
    with api["LOCK"].open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        completed = sorted(BASE.glob("native-tools-[0-9]*/BUILD.json"))
        if completed:
            need(len(completed) == 1, "ambiguous eighth native build")
            return machinery.finish(api, completed[0].parent, plan, output=OUTPUT)
        need(not OUTPUT.exists(), "native tool deployment lacks its build")
        quote, roster = shared.quote(api, machinery.DISK, machinery.RAM, 1_000_000,
                                     time_needed=275, owner_check=require_owner, intake=prefix.INTAKE)
        need(quote["fits"], "eighth native tools exceed available resources or cadence window")
        stamp = str(time.time_ns())
        unit = UNIT + stamp + ".service"
        root = BASE / ("native-tools-" + stamp)
        root.mkdir(mode=0o700)
        (root / "test-files").mkdir(mode=0o700)
        properties = [*PROPERTIES, "ReadWritePaths=" + str(root)]
        script = Path(__file__).resolve()
        ticket = save(root / "BOOKING.json", dict(unit=unit, source=revision, operator=reference(script),
                      plan=plan, roster=save(root / "ROSTER.json", roster), quote=quote, properties=properties))
        subprocess.run(["systemd-run", "--quiet", "--wait", "--pipe", "--service-type=exec", "--unit=" + unit,
                        *["--property=" + value for value in properties], "--", "/usr/bin/python3", "-IB", str(script),
                        "worker", ticket["path"], ticket["sha256"]], check=True, timeout=265)
        return machinery.finish(api, root, plan, output=OUTPUT)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for mode in ("check", "build"):
        modes.add_parser(mode).add_argument("source", type=Path)
    run = modes.add_parser("worker")
    run.add_argument("ticket")
    run.add_argument("digest")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the retained build receipt owner")
    os.umask(0o077)
    if args.mode == "worker":
        result = machinery.build_tools(dict(path=args.ticket, sha256=args.digest), base=BASE, unit_prefix=UNIT,
                                      operator=Path(__file__).resolve(), recipe=source_plan, revision=REVISION,
                                      guard_test=GUARD_TEST)
    else:
        result = source_plan(args.source) if args.mode == "check" else book(args.source)
    print(json.dumps(result, sort_keys=True), flush=True)
