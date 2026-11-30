"""Qualify the ninth epoch 143 parent build recipe against the completed eighth build."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ninth143_inputs as inputs
import eighth143_parent as previous
from sixth143_parent import MODULE, one, stage_recipe

REVISION = "d02680d28720d13b832d9dd2491d81239e7286fd"
MODULE_SHA = "35ff4cf1db8ae9a54258bcbbfb0aec34bbc711fb5ffdff574bab11a870ababec"


def render():
    repo = HERE.parents[1]
    inputs.git(repo, "merge-base", "--is-ancestor", REVISION, "origin/account-updates")
    module = inputs.git(repo, "show", f"{REVISION}:{MODULE}")
    pair_pin = inputs.reference(inputs.BASE / "GENERATION_PINNED_PAIR.json")
    pair = inputs.read(pair_pin)
    inputs.need(pair == inputs.source_pair() and sha256(module).hexdigest() == MODULE_SHA
                and inputs.IID.encode() in module and str(pair["last"]).encode() in module
                and Path(inputs.read(pair["bootstrap"])["name"]).name.encode() in module,
                "compiled ninth route differs from its eighth predecessor or source pair")

    last_seal = inputs.reference((previous.inputs.BASE / "parent-build-recipe-v1") / "deployment-seal-receipt.json")
    completed = inputs.read(dict(path=str(previous.inputs.BASE / "parent-build-v1/attempt-1796071040748969631/NATIVE_EXIT.json"),
                                 sha256="309de7c95209ca736981e2f3c0b0f9791704b6118833896edafe7c5ac7189265"))
    inputs.need(last_seal["sha256"] == "b8aa1203165f63ffdcac039b3e98f7f5252615c675438a97747ce45575f9b3d2"
                and completed["outcome"] == "qualified" and completed["native"]["Result"] == "success"
                and completed["native"]["ExecMainStatus"] == "0", "different eighth parent completion")
    sealed = inputs.read(last_seal)
    prior = (previous.inputs.BASE / "parent-build-recipe-v1") / "build.sh"
    prior_pin = inputs.reference(prior)
    members = {m["name"]: m["sha256"] for m in sealed["members"]}
    old_scope = inputs.read(dict(path=str((previous.inputs.BASE / "parent-build-recipe-v1") / "RECIPE.json"), sha256=members["RECIPE.json"]))
    inputs.need(prior_pin["sha256"] == members["build.sh"] == old_scope["script_sha256"]
                and old_scope["expected_route_tests"] == 7 and old_scope["source_revision"] == previous.REVISION,
                "unexpected eighth tests or recipe")
    script = one(prior.read_text(), previous.REVISION, REVISION)
    script = one(script, "horizon-143-eighth-parent-", "horizon-143-ninth-parent-")
    script = one(script, "7 passed; 0 failed;", "8 passed; 0 failed;")
    check = r"""rg -q 'eighth_interval_binds_its_own_plan_and_the_seventh_terminal \.\.\. ok' "$evidence/route-tests.log" """.rstrip()
    ninth_test = "ninth_interval_binds_its_own_plan_and_the_eighth_terminal"
    inputs.need(f"fn {ninth_test}()".encode() in module, "missing ninth route fixture")
    script = one(script, check, check + "\n" + check.replace(
        "eighth_interval_binds_its_own_plan_and_the_seventh_terminal", ninth_test))
    script = one(script, "eighth=/home/sol/.jetstreamer-private/epoch143-eighth-hourly-20261130-v1",
                          "ninth=/home/sol/.jetstreamer-private/epoch143-ninth-hourly-20261130-v1")
    script = one(script, '"$eighth"', '"$ninth"').replace("--epoch143-eighth-hourly-plan", "--epoch143-ninth-hourly-plan")
    script = script.replace("EIGHTH_RECOGNIZED", "NINTH_RECOGNIZED")
    subprocess.run(["/bin/bash", "-n"], input=script, text=True, check=True)
    scope = dict(old_scope, schema="horizon-143-ninth-parent-build-recipe-v1", source_revision=REVISION,
                 compiled_parser=dict(path=MODULE, sha256=MODULE_SHA), source_pair=pair_pin,
                 prior_operator=last_seal, prior_script=prior_pin, expected_route_tests=8)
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
        result = dict(revision=REVISION, script_sha256=sha256(body).hexdigest(), expected_route_tests=8)
    print(json.dumps(result), flush=True)
