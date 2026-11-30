"""Qualify the gate and guard for epoch 169 slots 73,314,142 through 73,320,933."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73314141 as intake
import native169_after_73293577 as previous
from following_prepare import git, need, read, reference

REV = "e9427438fc7d571cbe54e138238b08304b454020"
SOURCE = intake.P / "source-native"
STAGE = intake.ROOT / "input-prefetch-v2"
INPUT_SEAL = "93f07afb90d3bf98c4cc9c38cafc322e0cf96cf6442399405470e2ff031e1aa3"
PAIR = "55782531b2ac4b5fd6e77a0834f8383d2ad513eaca467d22b278834eecdecdb3"
CUSTODY = "33987ffd4ca029cf9ad787346c21b6ca030034d9d474130ebae5fc5ec6370622"


def source_plan():
    prior = {"path": str(intake.PREV / "native-build-v1/COMPLETED.json"),
             "sha256": "2852192980ba80564934900107bba017006cb5cacca31d49c1d0b50d55e4a278"}
    summary = read(prior)
    completed = read(summary["build"])
    old = read(summary["settings"])
    recipe = old["next_native_build"]
    need(completed["plan"] == summary["settings"] and completed["commands"] == recipe["command_argv"]
         and completed["compiled_inputs"] == recipe["source_hashes"], "different qualified predecessor build")
    git(SOURCE, "merge-base", "--is-ancestor", REV, "origin/account-updates")
    hashes = {}
    for name, old_hash in recipe["source_hashes"].items():
        raw = (SOURCE / name).read_bytes()
        need(raw == git(SOURCE, "show", REV + ":" + name), "different source for " + name)
        hashes[name] = sha256(raw).hexdigest()
        need((hashes[name] != old_hash) == (name in (previous.GATE, previous.GUARD, previous.INDEXES)),
             "unexpected change in compiled inputs for " + name)
    commands = [[arg.replace(old["source_checkout"], str(SOURCE))
                    .replace("epoch169_from_73307237", "epoch169_from_73314141")
                    .replace("epoch169-from-73307237", "epoch169-from-73314141") for arg in row]
                for row in recipe["command_argv"]]
    need(sum("epoch169_from_73314141" in row for row in commands) == 2
         and sum('feature="epoch169-from-73314141"' in row for row in commands) == 2,
         "missing gate or guard feature in test or release")
    pair = {"path": str(intake.P / "PREFETCH_PAIR.json"), "sha256": PAIR}
    data = read(pair)
    need((data["first"], data["last"], data["positions"]) == (73_314_142, 73_320_933, 6_792),
         "different epoch 169 interval")
    return dict(source_revision=REV, source_checkout=str(SOURCE), prior_completion=prior,
                input_operator=dict(path=str(STAGE / "deployment-seal-receipt.json"), sha256=INPUT_SEAL),
                checkpoint_pair=pair, next_native_build=dict(recipe, source_hashes=hashes, command_argv=commands))


def install():
    plan = source_plan()
    api = runpy.run_path(str(STAGE / "stage.py"))
    pair, custody, witness, _ = api["inputs"]()
    need(api["package"](STAGE) == plan["input_operator"]
         and reference(intake.P / "PREFETCH_PREDECESSOR.json")["sha256"] == CUSTODY, "different custody")
    phases = {}
    for name in ("fixture", "terminal", "bootstrap"):
        pin = reference(intake.P / (name.upper() + "_READ_COMPLETE.json"))
        need(api["confirm"](name, read(pin)["intent"], pair, witness) == pin, "different completed " + name)
        phases[name] = pin["sha256"]
    old_operator = intake.PREV / "native-build-operator-v1"
    intake.prior.package({"path": str(old_operator / "deployment-seal-receipt.json"),
                          "sha256": "de0a6577a4b940dcdf7d3f3d888a49e5572d227a3001c2f1ec6960a48e1ec7c1"})
    body = intake.prior.json_bytes(plan)
    settings = intake.P / "NATIVE_SOURCE_FIXTURE.json"
    pin = intake.prior.pin_bytes(settings, body)
    values = {"BASE": f"Path({str(intake.ROOT)!r})", "PRIVATE": f"Path({str(intake.P)!r})",
              "SOURCE": f"Path({str(SOURCE)!r})", "STAGE": "BASE/'input-prefetch-v2'",
              "PLAN": repr(pin), "INPUT_SHA": repr(INPUT_SEAL), "NATIVE_REV": repr(REV),
              "UNIT_PREFIX": repr("horizon-169-from-73314141-native-"), "PHASES": repr(phases)}
    code = previous.operator_source((old_operator / "native.py").read_text(), values)
    old = "record['checkpoint_pair']==ref(PRIVATE/'CHECKPOINT_PAIR.json')"
    need(code.count(old)==1, "unknown input-pair check in prior native operator")
    code=code.replace(old, "record['checkpoint_pair']==ref(PRIVATE/'PREFETCH_PAIR.json')")
    return previous.install_native(intake.ROOT, intake.ROOT / "native-build-v1",
                                   intake.ROOT / "native-build-operator-v1", settings, plan, body, pin, code)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the qualified build controller")
    os.umask(0o077)
    print(json.dumps(install() if args.mode == "seal" else source_plan(), sort_keys=True))
