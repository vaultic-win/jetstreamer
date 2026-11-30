"""Qualify the gate and guard for epoch 169 slots 73,320,934 through 73,327,837."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73320933 as intake
import native169_after_73293577 as previous
from following_prepare import git, need, read, reference

REV = "aedd82c81cf13305cbd7c1719374e1a988e361d1"
SOURCE = intake.P / "source-native"
STAGE = intake.ROOT / "input-prefetch-v3"
INPUT_SEAL = "9197bc9c04ce7827ab51061a214f5e735898ae55383f392feb20e04ff0f2a73a"
PAIR = "da8c3fde4bfd34342c5c964af4f7991075ce9e8768419095541e3f56f7efe8cc"
CUSTODY = "3fb91267f5b1fb6825a23d4248ab99ce3bbed6163fb5d8781ce05656c746c2bd"


def source_plan():
    prior = {"path": str(intake.PREV / "native-build-v1/COMPLETED.json"),
             "sha256": "315e1251c9e1fbc8d451be548a3e583ab6450ef125fbc97b4441ccc83640049c"}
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
                    .replace("epoch169_from_73314141", "epoch169_from_73320933")
                    .replace("epoch169-from-73314141", "epoch169-from-73320933") for arg in row]
                for row in recipe["command_argv"]]
    need(sum("epoch169_from_73320933" in row for row in commands) == 2
         and sum('feature="epoch169-from-73320933"' in row for row in commands) == 2,
         "missing gate or guard feature in test or release")
    pair = {"path": str(intake.P / "PREFETCH_PAIR.json"), "sha256": PAIR}
    data = read(pair)
    need((data["first"], data["last"], data["positions"]) == (73_320_934, 73_327_837, 6_904),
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
                          "sha256": "2bc05a08bf5b89f54d165ce394905a03fdd3c7d66b9a420e6e7612eab83de7fd"})
    body = intake.prior.json_bytes(plan)
    settings = intake.P / "NATIVE_SOURCE_FIXTURE.json"
    pin = intake.prior.pin_bytes(settings, body)
    values = {"BASE": f"Path({str(intake.ROOT)!r})", "PRIVATE": f"Path({str(intake.P)!r})",
              "SOURCE": f"Path({str(SOURCE)!r})", "STAGE": "BASE/'input-prefetch-v3'",
              "PLAN": repr(pin), "INPUT_SHA": repr(INPUT_SEAL), "NATIVE_REV": repr(REV),
              "UNIT_PREFIX": repr("horizon-169-from-73320933-native-"), "PHASES": repr(phases)}
    code = previous.operator_source((old_operator / "native.py").read_text(), values)
    need("record['checkpoint_pair']==ref(PRIVATE/'PREFETCH_PAIR.json')" in code,
         "wrong checkpoint fixture input")
    old = "return margin, bool(q['fits'] and min(margin.values())>=0)"
    need(code.count(old)==1, "unexpected prior native build admission")
    code = code.replace(old, "return margin, bool(room['physical'] and min(margin.values())>=0)")
    return previous.install_native(intake.ROOT, intake.ROOT / "native-build-v1",
                                   intake.ROOT / "native-build-operator-v1", settings, plan, body, pin, code)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the qualified build controller")
    os.umask(0o077)
    print(json.dumps(install() if args.mode == "seal" else source_plan(), sort_keys=True))
