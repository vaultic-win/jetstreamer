"""Prepare the bounded gate and guard build for the separate twelfth retry."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]

from following_prepare import git, need, read, reference
from native169_after_73293577 import GATE, GUARD, INDEXES, install_native, operator_source
from verify_twelfth169_retry import ROOT, verified_predecessors

SOURCE = HERE.parents[1]
BASE = ROOT.with_name("epoch169-from-73361960-20261130-v2")
BUILD = ROOT / "native-build-v1/COMPLETED.json"
BUILD_SHA256 = "db8d979b090b01622b3923d9c290f904e643f2dd0d3d3b4e373eeb07a01cd12c"
OPERATOR = ROOT / "native-build-operator-v1"
OPERATOR_SHA256 = "e635daa8c2289fbbf1eda0dcf66b3a8438318270d33dd38a9e521d1b0e7c2052"
VERSION = 2
SETTINGS = SOURCE.parent / f"NATIVE_RETRY_SOURCE_FIXTURE_V{VERSION}.json"


def source_plan(revision):
    git(SOURCE, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for filename in (Path(__file__), HERE / "verify_twelfth169_retry.py", HERE / "native169_after_73293577.py"):
        need(filename.read_bytes() == git(SOURCE, "show", f"{revision}:{filename.relative_to(SOURCE)}"),
             f"Unpublished retry source {filename.name}")
    predecessors = verified_predecessors()
    build = read({"path": str(BUILD), "sha256": BUILD_SHA256})
    accepted = read(build["build"])
    former = read(build["settings"])
    recipe = former["next_native_build"]
    need(accepted["plan"] == build["settings"] and accepted["commands"] == recipe["command_argv"]
         and accepted["compiled_inputs"] == recipe["source_hashes"] and not accepted["production_started"],
         "Different previous twelfth build")
    hashes = {}
    for name, previous_hash in recipe["source_hashes"].items():
        contents = (SOURCE / name).read_bytes()
        need(contents == git(SOURCE, "show", f"{revision}:{name}"), f"Unpublished compiled input {name}")
        hashes[name] = sha256(contents).hexdigest()
        need((hashes[name] != previous_hash) == (name in (GATE, GUARD, INDEXES)), f"Unexpected compiled change in {name}")
    commands = []
    for row in recipe["command_argv"]:
        argv = [arg.replace(former["source_checkout"], str(SOURCE)) for arg in row]
        config = []
        if "epoch169_from_73361960" in argv:
            config = ["--cfg", "epoch169_from_73361960_retry"]
        if 'feature="epoch169-from-73361960"' in argv:
            config = ["--cfg", 'feature="epoch169-from-73361960-retry"']
        if config:
            need(argv[-2] == "-o" and Path(argv[-1]).parent == Path("/tmp"),
                 "Native recipe does not end with its pinned output")
            argv[-2:-2] = config
        commands.append(argv)
    need(len(commands) == 6 and sum("epoch169_from_73361960_retry" in row for row in commands) == 2
         and sum('feature="epoch169-from-73361960-retry"' in row for row in commands) == 2,
         "Incomplete retry gate or guard build")
    return dict(former, source_revision=revision, source_checkout=str(SOURCE),
                prior_completion={"path": str(BUILD), "sha256": BUILD_SHA256},
                retry_predecessors=predecessors,
                next_native_build=dict(recipe, source_hashes=hashes, command_argv=commands))


def install(revision, plan):
    seal = read({"path": str(OPERATOR / "deployment-seal-receipt.json"), "sha256": OPERATOR_SHA256})
    member, = [entry for entry in seal["members"] if entry["name"] == "native.py"]
    original = OPERATOR / "native.py"
    source = original.read_bytes()
    need(reference(original)["sha256"] == member["sha256"] == sha256(source).hexdigest(),
         "Different previous native build operator")
    body = (json.dumps(plan, indent=2, sort_keys=True) + "\n").encode()
    setting = {"path": str(SETTINGS), "sha256": sha256(body).hexdigest()}
    work = BASE / f"native-build-v{VERSION}"
    operator = BASE / f"native-build-operator-v{VERSION}"
    code = operator_source(source.decode(), {
        "BASE": f"Path({str(BASE)!r})",
        "OP": f"BASE / {operator.name!r}",
        "WORK": f"BASE / {work.name!r}",
        "STAGE": f"Path({str(ROOT / 'input-prefetch-v3')!r})",
        "SOURCE": f"Path({str(SOURCE)!r})",
        "PLAN": repr(setting),
        "NATIVE_REV": repr(revision),
        "UNIT_PREFIX": repr("horizon-169-from-73361960-retry-native-"),
    })
    anchor = "    d=record['next_native_build']"
    need(code.count(anchor) == 1, "Different native build validation")
    code = code.replace(anchor, """    predecessors = record['retry_predecessors']
    for key in ('failed_attempt', 'peer_terminal_custody', 'peer_guard_drain'):
        read(predecessors[key])
""" + anchor, 1)
    BASE.mkdir(mode=0o700, exist_ok=True)
    st = BASE.lstat()
    need(BASE.resolve(strict=True) == BASE and st.st_uid == 0 and not st.st_mode & 0o077,
         "Unsafe retry build root")
    return install_native(BASE, work, operator, SETTINGS, plan, body, setting, code, version=VERSION)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "seal"))
    parser.add_argument("revision")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "Use the privileged receipt reader")
    os.umask(0o077)
    result = source_plan(args.revision)
    print(json.dumps(install(args.revision, result) if args.mode == "seal" else result, sort_keys=True))
