"""Qualify the gate and guard for epoch 169 slots 73,300,336 through 73,307,237."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73300335 as intake
import native169_after_73293577 as previous
from following_prepare import git, need, read, reference

REV = "2d8ba63ad7cace6d8fb618b572eafd42e7720477"
SOURCE = intake.P / "source-native"
STAGE = intake.ROOT / "input-operator-v2"
INPUT_SEAL = "ddf4bbc8443cc3eabc06bc6731b74b26a200dac54969d46e9edcafef6a23ddf4"
PAIR = "ffa22ba265ac16cff4399439c1feeef47cfb47119d7c09859d8f110fa6a6cfd5"
CUSTODY = "db83a6a8cdb47d7f88933e4f0806cf2371fcea9e42f9366bcd0e91c87361d52c"


def source_plan():
    prior = {"path": str(intake.PREV / "native-build-v1/COMPLETED.json"),
             "sha256": "1c7d123175cfc9a53977123cc0e09a837147240194b608d5ec764b098d4a4858"}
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
                    .replace("epoch169_from_73293577", "epoch169_from_73300335")
                    .replace("epoch169-from-73293577", "epoch169-from-73300335") for arg in row]
                for row in recipe["command_argv"]]
    need(sum("epoch169_from_73300335" in row for row in commands) == 2
         and sum('feature="epoch169-from-73300335"' in row for row in commands) == 2,
         "missing gate or guard feature in test or release")
    pair = {"path": str(intake.P / "CHECKPOINT_PAIR.json"), "sha256": PAIR}
    data = read(pair)
    need((data["first"], data["last"], data["positions"]) == (73_300_336, 73_307_237, 6_902),
         "different epoch 169 interval")
    return dict(source_revision=REV, source_checkout=str(SOURCE), prior_completion=prior,
                input_operator=dict(path=str(STAGE / "deployment-seal-receipt.json"), sha256=INPUT_SEAL),
                checkpoint_pair=pair, next_native_build=dict(recipe, source_hashes=hashes, command_argv=commands))


def install():
    plan = source_plan()
    api = runpy.run_path(str(STAGE / "stage.py"))
    pair, custody, witness, _ = api["inputs"]()
    need(api["package"](STAGE) == plan["input_operator"]
         and reference(intake.P / "PREDECESSOR_CUSTODY.json")["sha256"] == CUSTODY, "different custody")
    phases = {}
    for name in ("fixture", "terminal", "bootstrap"):
        pin = reference(intake.P / (name.upper() + "_READ_COMPLETE.json"))
        need(api["confirm"](name, read(pin)["intent"], pair, witness) == pin, "different completed " + name)
        phases[name] = pin["sha256"]
    old_operator = intake.PREV / "native-build-operator-v1"
    intake.prior.package({"path": str(old_operator / "deployment-seal-receipt.json"),
                          "sha256": "af99b6d3ce1c3e7775e467140e0feb2c55866bab760eb0964961c625910e883d"})
    body = intake.prior.json_bytes(plan)
    settings = intake.P / "NATIVE_SOURCE_FIXTURE.json"
    pin = intake.prior.pin_bytes(settings, body)
    values = {"BASE": f"Path({str(intake.ROOT)!r})", "PRIVATE": f"Path({str(intake.P)!r})",
              "SOURCE": f"Path({str(SOURCE)!r})", "STAGE": "BASE/'input-operator-v2'",
              "PLAN": repr(pin), "INPUT_SHA": repr(INPUT_SEAL), "NATIVE_REV": repr(REV),
              "UNIT_PREFIX": repr("horizon-169-from-73300335-native-"), "PHASES": repr(phases)}
    code = previous.operator_source((old_operator / "native.py").read_text(), values)
    return previous.install_native(intake.ROOT, intake.ROOT / "native-build-v1",
                                   intake.ROOT / "native-build-operator-v1", settings, plan, body, pin, code)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the qualified build controller")
    os.umask(0o077)
    print(json.dumps(install() if args.mode == "seal" else source_plan(), sort_keys=True))
