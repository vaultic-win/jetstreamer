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


PREVIOUS_NATIVE = "315e1251c9e1fbc8d451be548a3e583ab6450ef125fbc97b4441ccc83640049c"
PREVIOUS_OPERATOR = "2bc05a08bf5b89f54d165ce394905a03fdd3c7d66b9a420e6e7612eab83de7fd"


def source_plan(route=None, *, template_root=None, closed=False, previous_version=1):
    route = route or sys.modules[__name__]
    intake, source, revision = route.intake, route.SOURCE, route.REV
    boot, old_boot = intake.FIRST - 1, intake.predecessor.FIRST - 1
    previous_root = template_root or intake.PREV
    prior = {"path": str(previous_root / f"native-build-v{previous_version}/COMPLETED.json"),
             "sha256": route.PREVIOUS_NATIVE}
    summary = read(prior)
    completed = read(summary["build"])
    old = read(summary["settings"])
    recipe = old["next_native_build"]
    need(completed["plan"] == summary["settings"] and completed["commands"] == recipe["command_argv"]
         and completed["compiled_inputs"] == recipe["source_hashes"], "different qualified predecessor build")
    git(source, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    hashes = {}
    for name, old_hash in recipe["source_hashes"].items():
        raw = (source / name).read_bytes()
        need(raw == git(source, "show", revision + ":" + name), "different source for " + name)
        hashes[name] = sha256(raw).hexdigest()
        need((hashes[name] != old_hash) == (name in (previous.GATE, previous.GUARD, previous.INDEXES)),
             "unexpected change in compiled inputs for " + name)
    commands = [[arg.replace(old["source_checkout"], str(source))
                    .replace(f"epoch169_from_{old_boot}", f"epoch169_from_{boot}")
                    .replace(f"epoch169-from-{old_boot}", f"epoch169-from-{boot}") for arg in row]
                for row in recipe["command_argv"]]
    need(sum(f"epoch169_from_{boot}" in row for row in commands) == 2
         and sum(f'feature="epoch169-from-{boot}"' in row for row in commands) == 2,
         "missing gate or guard feature in test or release")
    pair_name = "CHECKPOINT_PAIR.json" if closed else "PREFETCH_PAIR.json"
    pair = {"path": str(intake.P / pair_name), "sha256": route.PAIR}
    data = read(pair)
    need((data["first"], data["last"], data["positions"]) == (intake.FIRST, intake.LAST, intake.LAST-boot),
         "different epoch 169 interval")
    return dict(source_revision=revision, source_checkout=str(source), prior_completion=prior,
                input_operator=dict(path=str(route.STAGE / "deployment-seal-receipt.json"), sha256=route.INPUT_SEAL),
                checkpoint_pair=pair, next_native_build=dict(recipe, source_hashes=hashes, command_argv=commands))


def install(route=None, *, template_root=None, closed=False, previous_version=1, version=1):
    route = route or sys.modules[__name__]
    intake = route.intake
    plan = source_plan(route, template_root=template_root, closed=closed, previous_version=previous_version)
    api = runpy.run_path(str(route.STAGE / "stage.py"))
    pair, custody, witness, _ = api["inputs"]()
    custody_name = "PREDECESSOR_CUSTODY.json" if closed else "PREFETCH_PREDECESSOR.json"
    need(api["package"](route.STAGE) == plan["input_operator"]
         and reference(intake.P / custody_name)["sha256"] == route.CUSTODY, "different custody")
    phases = {}
    for name in ("fixture", "terminal", "bootstrap"):
        pin = reference(intake.P / (name.upper() + "_READ_COMPLETE.json"))
        need(api["confirm"](name, read(pin)["intent"], pair, witness) == pin, "different completed " + name)
        phases[name] = pin["sha256"]
    old_operator = (template_root or intake.PREV) / f"native-build-operator-v{previous_version}"
    intake.prior.package({"path": str(old_operator / "deployment-seal-receipt.json"),
                          "sha256": route.PREVIOUS_OPERATOR})
    body = intake.prior.json_bytes(plan)
    settings = intake.P / ("NATIVE_SOURCE_FIXTURE.json" if version == 1 else f"NATIVE_SOURCE_FIXTURE_V{version}.json")
    pin = intake.prior.pin_bytes(settings, body)
    values = {"BASE": f"Path({str(intake.ROOT)!r})", "PRIVATE": f"Path({str(intake.P)!r})",
              "SOURCE": f"Path({str(route.SOURCE)!r})", "STAGE": f"BASE/{route.STAGE.name!r}",
              "PLAN": repr(pin), "INPUT_SHA": repr(route.INPUT_SEAL), "NATIVE_REV": repr(route.REV),
              "UNIT_PREFIX": repr(f"horizon-169-from-{intake.FIRST-1}-native-"), "PHASES": repr(phases)}
    code = previous.operator_source((old_operator / "native.py").read_text(), values)
    old_pair = Path(read(read(plan["prior_completion"])["settings"])["checkpoint_pair"]["path"]).name
    next_pair = Path(plan["checkpoint_pair"]["path"]).name
    pair_check = f"record['checkpoint_pair']==ref(PRIVATE/{old_pair!r})"
    need(code.count(pair_check) == 1, "wrong checkpoint fixture input")
    code = code.replace(pair_check, pair_check.replace(repr(old_pair), repr(next_pair)))
    old = "return margin, bool(q['fits'] and min(margin.values())>=0)"
    physical = "return margin, bool(room['physical'] and min(margin.values())>=0)"
    need(code.count(old) + code.count(physical) == 1, "unexpected prior native build admission")
    code = code.replace(old, physical)
    return previous.install_native(intake.ROOT, intake.ROOT / f"native-build-v{version}",
                                   intake.ROOT / f"native-build-operator-v{version}", settings, plan, body, pin, code,
                                   version=version)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the qualified build controller")
    os.umask(0o077)
    print(json.dumps(install() if args.mode == "seal" else source_plan(), sort_keys=True))
