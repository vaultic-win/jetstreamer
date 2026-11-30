"""Qualify the seventh epoch 143 parent build recipe against the completed sixth build."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import seventh143_inputs as inputs
import sixth143_parent as previous

REVISION = "6a5618be8a4cfd47ae7208d93ea450bd4841b764"
MODULE_SHA = "88308ef3243b8feb76cf9da82ad589f1195bfa6bbf3d5b0aceff601d3b147d81"


def render():
    repo = HERE.parents[1]
    inputs.git(repo, "merge-base", "--is-ancestor", REVISION, "origin/account-updates")
    module = inputs.git(repo, "show", f"{REVISION}:{previous.MODULE}")
    pair_pin = inputs.reference(inputs.BASE / "GENERATION_PINNED_PAIR.json")
    pair = inputs.read(pair_pin)
    inputs.need(pair == inputs.source_pair() and sha256(module).hexdigest() == MODULE_SHA
                and inputs.IID.encode() in module and str(pair["last"]).encode() in module
                and Path(inputs.read(pair["bootstrap"])["name"]).name.encode() in module,
                "compiled seventh route differs from its sixth predecessor or source pair")

    last_seal = inputs.reference(previous.DEST / "deployment-seal-receipt.json")
    completed = inputs.read(dict(path=str(previous.BASE / "parent-build-v1/attempt-1796044249665635966/NATIVE_EXIT.json"),
                                 sha256="b557bb4b795b04829c2b7a54a27dd31fed82668a0ffbacb64aa0badcaadbe85c"))
    inputs.need(last_seal["sha256"] == "7853084d3d1fff93164df1dba577f69e1be4e0fa0a525ad2e2ddd9e419e696ee"
                and completed["outcome"] == "qualified" and completed["native"]["Result"] == "success"
                and completed["native"]["ExecMainStatus"] == "0", "different sixth parent completion")
    sealed = inputs.read(last_seal)
    prior = previous.DEST / "build.sh"
    prior_pin = inputs.reference(prior)
    members = {m["name"]: m["sha256"] for m in sealed["members"]}
    old_scope = inputs.read(dict(path=str(previous.DEST / "RECIPE.json"), sha256=members["RECIPE.json"]))
    inputs.need(prior_pin["sha256"] == members["build.sh"] == old_scope["script_sha256"]
                and old_scope["expected_route_tests"] == 5 and old_scope["source_revision"] == previous.REVISION,
                "unexpected sixth tests or recipe")
    script = previous.one(prior.read_text(), previous.REVISION, REVISION)
    script = previous.one(script, "horizon-143-sixth-parent-", "horizon-143-seventh-parent-")
    script = previous.one(script, "5 passed; 0 failed;", "6 passed; 0 failed;")
    check = r"""rg -q 'sixth_interval_binds_its_own_plan_and_the_fifth_terminal \.\.\. ok' "$evidence/route-tests.log" """.rstrip()
    seventh_test = "seventh_interval_binds_its_own_plan_and_the_sixth_terminal"
    inputs.need(f"fn {seventh_test}()".encode() in module, "missing seventh route fixture")
    script = previous.one(script, check, check + "\n" + check.replace(
        "sixth_interval_binds_its_own_plan_and_the_fifth_terminal", seventh_test))
    script = previous.one(script, "sixth=/home/sol/.jetstreamer-private/epoch143-sixth-hourly-20261130-v1",
                          "seventh=/home/sol/.jetstreamer-private/epoch143-seventh-hourly-20261130-v1")
    script = previous.one(script, '"$sixth"', '"$seventh"').replace("--epoch143-sixth-hourly-plan", "--epoch143-seventh-hourly-plan")
    script = script.replace("SIXTH_RECOGNIZED", "SEVENTH_RECOGNIZED")
    subprocess.run(["/bin/bash", "-n"], input=script, text=True, check=True)
    scope = dict(old_scope, schema="horizon-143-seventh-parent-build-recipe-v1", source_revision=REVISION,
                 compiled_parser=dict(path=previous.MODULE, sha256=MODULE_SHA), source_pair=pair_pin,
                 prior_operator=last_seal, prior_script=prior_pin, expected_route_tests=6)
    scope.pop("script_sha256")
    return script.encode(), scope


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "stage"))
    args = parser.parse_args()
    os.umask(0o077)
    body, scope = render()
    if args.mode == "stage":
        result = previous.stage_recipe(inputs.BASE, body, scope)
    else:
        result = dict(revision=REVISION, script_sha256=sha256(body).hexdigest(), expected_route_tests=6)
    print(json.dumps(result), flush=True)
