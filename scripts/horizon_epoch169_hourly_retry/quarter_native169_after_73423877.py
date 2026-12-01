"""Prepare the quarter-core native build from the exact epoch 169 one-core build refusal."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import native169_after_73423877 as native
from following_prepare import git, need, read, reference
from native169_after_73293577 import install_native, operator_source

BASE = native.intake.ROOT
OLD = BASE / "native-build-operator-v1"
OLD_SEAL = "b5174ffbd66239128790b810947db2675eee963ac03bd510771b18fda5b7e841"
PRICE = dict(path=str(BASE / "native-build-v1/PRICE_1796150278736514695.json"),
             sha256="576ec5514bfee008e6d2bb3dd4546ba841ef83a4d3962df09677a4f347be226a")
OP = BASE / "native-build-operator-v2"
WORK = BASE / "native-build-v2"
SETTINGS = native.intake.P / "NATIVE_SOURCE_FIXTURE_V2.json"


def derive():
    old = runpy.run_path(str(OLD / "native.py"))
    parent = old["package"](OLD)
    need(parent["sha256"] == OLD_SEAL, "different original native operator")
    _, parts, recipe = old["inputs"]()
    orig = old["PLAN"]
    decision = read(PRICE)
    need(decision["source_plan"] == orig and decision["inputs"] == parts and not decision["fits"]
         and decision["charge"] == recipe["charge"] and decision["margin"]["cpu"] == -750000
         and decision["funding"]["cpu_after_other_bookings"] == 250000
         and min(decision["margin"][k] for k in ("home", "ram")) >= 0,
         "different refused native build or original phase evidence")
    need(not list((BASE / "native-build-v1").glob("BOOKING_*.json"))
         and not (BASE / "native-build-v1/COMPLETED.json").exists(), "original native booking needs reconciliation")
    charge = dict(recipe["charge"], cpu=250000)
    margin, fits = old["fits"](read(decision["roster"]), decision["funding"], charge)
    need(fits and margin == dict(decision["margin"], cpu=0), "different physical or sibling commitment")
    plan = dict(read(orig), next_native_build=dict(recipe, charge=charge),
                prior_native_operator=parent, prior_native_plan=orig, prior_refusal=PRICE)
    body = native.intake.prior.json_bytes(plan)
    pin = dict(path=str(SETTINGS), sha256=sha256(body).hexdigest())
    values = dict(OP="BASE/'native-build-operator-v2'", WORK="BASE/'native-build-v2'", PLAN=repr(pin),
                  UNIT_PREFIX="'horizon-169-from-73423877-quarter-native-'")
    code = operator_source((OLD / "native.py").read_text(), values)

    def replace(original, replacement):
        nonlocal code
        need(code.count(original) == 1, "different native compiler at " + original)
        code = code.replace(original, replacement)

    replace("cpu=1000000)", "cpu=250000)")
    replace("'CPUQuota=100%'", "'CPUQuota=25%'")
    replace("'cpu.max':'100000 100000'", "'cpu.max':'25000 100000'")
    replace("q,room=api['funding'](custody)", """need(not list((BASE/'native-build-v1').glob('BOOKING_*.json')), 'original native booking needs reconciliation')
        q,room=api['funding'](custody)
        window=dict(api['observation_window'](read(q['fleet'])), minimum_seconds=270)""")
    replace("margin=margins,charge=charge,fits=ok,", "margin=margins,charge=charge,fits=ok,observation_window=window,")
    replace("tp=save(WORK/('BOOKING_'", """need(api['fits_window'](window), 'four-minute native run and exit reserve would overlap the next observation')
        tp=save(WORK/('BOOKING_'""")
    compile(code, "native.py", "exec")
    return plan, body, pin, code, margin


def main(mode):
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    plan, body, pin, code, margin = derive()
    if mode == "seal":
        git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
        for module in (Path(__file__), Path(native.__file__)):
            need(module.read_bytes() == git(repo, "show", f"{revision}:{module.relative_to(repo)}"),
                 "unpublished quarter-core compiler operator")
        return install_native(BASE, WORK, OP, SETTINGS, plan, body, pin, code, version=2)
    return dict(source_plan=pin, parent=plan["prior_native_operator"], inputs=plan["input_operator"],
                charge=plan["next_native_build"]["charge"], margins=margin, code_sha256=sha256(code.encode()).hexdigest(),
                expected_completion=str(WORK / "COMPLETED.json"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the original native build owner")
    os.umask(0o077)
    print(json.dumps(main(args.mode), sort_keys=True), flush=True)
