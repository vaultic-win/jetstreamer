"""Qualify the eighth epoch 143 parent build recipe against the completed seventh build."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eighth143_inputs as inputs
import seventh143_parent as previous
from sixth143_parent import MODULE, one, stage_recipe

REVISION = "acbdd4c87879dcc9b774660e0cc45148f16d7f22"
MODULE_SHA = "74db816d0e5e77086819838127aaf73b024c3fb7168ebd9eadc2aa870100b09c"


def render():
    repo = HERE.parents[1]
    inputs.git(repo, "merge-base", "--is-ancestor", REVISION, "origin/account-updates")
    module = inputs.git(repo, "show", f"{REVISION}:{MODULE}")
    pair_pin = inputs.reference(inputs.BASE / "GENERATION_PINNED_PAIR.json")
    pair = inputs.read(pair_pin)
    inputs.need(pair == inputs.source_pair() and sha256(module).hexdigest() == MODULE_SHA
                and inputs.IID.encode() in module and str(pair["last"]).encode() in module
                and Path(inputs.read(pair["bootstrap"])["name"]).name.encode() in module,
                "compiled eighth route differs from its seventh predecessor or source pair")

    last_seal = inputs.reference((previous.inputs.BASE / "parent-build-recipe-v1") / "deployment-seal-receipt.json")
    completed = inputs.read(dict(path=str(previous.inputs.BASE / "parent-build-v1/attempt-1796056523813174120/NATIVE_EXIT.json"),
                                 sha256="c8e9354138cd84d9ededbaabdca67d5eb9cb36993af68dc7400829e86a52d472"))
    inputs.need(last_seal["sha256"] == "ad193e4c1c7b3deb770f695688a0ab4c4c5c86e178aa87cff223955883d4e51e"
                and completed["outcome"] == "qualified" and completed["native"]["Result"] == "success"
                and completed["native"]["ExecMainStatus"] == "0", "different seventh parent completion")
    sealed = inputs.read(last_seal)
    prior = (previous.inputs.BASE / "parent-build-recipe-v1") / "build.sh"
    prior_pin = inputs.reference(prior)
    members = {m["name"]: m["sha256"] for m in sealed["members"]}
    old_scope = inputs.read(dict(path=str((previous.inputs.BASE / "parent-build-recipe-v1") / "RECIPE.json"), sha256=members["RECIPE.json"]))
    inputs.need(prior_pin["sha256"] == members["build.sh"] == old_scope["script_sha256"]
                and old_scope["expected_route_tests"] == 6 and old_scope["source_revision"] == previous.REVISION,
                "unexpected seventh tests or recipe")
    script = one(prior.read_text(), previous.REVISION, REVISION)
    script = one(script, "horizon-143-seventh-parent-", "horizon-143-eighth-parent-")
    script = one(script, "6 passed; 0 failed;", "7 passed; 0 failed;")
    check = r"""rg -q 'seventh_interval_binds_its_own_plan_and_the_sixth_terminal \.\.\. ok' "$evidence/route-tests.log" """.rstrip()
    eighth_test = "eighth_interval_binds_its_own_plan_and_the_seventh_terminal"
    inputs.need(f"fn {eighth_test}()".encode() in module, "missing eighth route fixture")
    script = one(script, check, check + "\n" + check.replace(
        "seventh_interval_binds_its_own_plan_and_the_sixth_terminal", eighth_test))
    script = one(script, "seventh=/home/sol/.jetstreamer-private/epoch143-seventh-hourly-20261130-v1",
                          "eighth=/home/sol/.jetstreamer-private/epoch143-eighth-hourly-20261130-v1")
    script = one(script, '"$seventh"', '"$eighth"').replace("--epoch143-seventh-hourly-plan", "--epoch143-eighth-hourly-plan")
    script = script.replace("SEVENTH_RECOGNIZED", "EIGHTH_RECOGNIZED")
    subprocess.run(["/bin/bash", "-n"], input=script, text=True, check=True)
    scope = dict(old_scope, schema="horizon-143-eighth-parent-build-recipe-v1", source_revision=REVISION,
                 compiled_parser=dict(path=MODULE, sha256=MODULE_SHA), source_pair=pair_pin,
                 prior_operator=last_seal, prior_script=prior_pin, expected_route_tests=7)
    scope.pop("script_sha256")
    return script.encode(), scope


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "stage"))
    args = parser.parse_args()
    os.umask(0o077)
    body, scope = render()
    if args.mode == "stage":
        result = stage_recipe(inputs.BASE, body, scope)
    else:
        result = dict(revision=REVISION, script_sha256=sha256(body).hexdigest(), expected_route_tests=7)
    print(json.dumps(result), flush=True)
