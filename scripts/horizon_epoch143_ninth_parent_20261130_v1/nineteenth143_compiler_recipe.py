"""Derive the nineteenth epoch 143 parent build from the sealed eighteenth compiler."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import nineteenth143_prefix as intake
import eighteenth143_compiler_recipe as previous
import eighteenth143_prefix as prior_intake
from sixth143_compiler import member
from sixth143_parent import MODULE, one, stage_recipe

REVISION = "e800edac5096ec2392d6a5c8fb5b20382a1553e7"
PRIOR_BASE = prior_intake.BASE
PRIOR_RECIPE = dict(path=str(PRIOR_BASE / "parent-build-recipe-v1/deployment-seal-receipt.json"),
                    sha256="2f1cbdd4fa374e3e98bdd8274e6b3c27755b9a44111555f9913b037459b1f7db")
PRIOR_EXIT = dict(path=str(PRIOR_BASE / "independent-compiler-v1/parent-build-v1/attempt-1796271943296837672/NATIVE_EXIT.json"),
                  sha256="cfc2521c9e114e4fbea29a2e7fc0004341d3a5b8d8f472b882ef33278c773c17")
CURRENT_TEST = "nineteenth_interval_binds_its_own_plan_and_signed_endpoints"
RUN = "/home/sol/.jetstreamer-private/epoch143-nineteenth-hourly-20261203-v1"


def recipe():
    repo = HERE.parents[1]
    git, need, read = intake.shared.git, intake.need, intake.read
    git(repo, "merge-base", "--is-ancestor", REVISION, "origin/account-updates")
    body = git(repo, "show", f"{REVISION}:{MODULE}")
    source = read(intake.PREVIEW)
    bootstrap = Path(read(source["bootstrap"])["name"]).name
    need(all(token.encode() in body for token in (
        str(source["last"]), bootstrap, intake.READER.invocation, RUN, f"fn {CURRENT_TEST}()",
    )), "different nineteenth node route")
    prior_exit = read(PRIOR_EXIT)
    need(prior_exit["outcome"] == "qualified" and prior_exit["native"]["Result"] == "success"
         and prior_exit["native"]["ExecMainStatus"] == "0", "different eighteenth compiler outcome")
    record = json.loads(member(PRIOR_RECIPE, "RECIPE.json"))
    program = member(PRIOR_RECIPE, "build.sh")
    need(sha256(program).hexdigest() == record.pop("script_sha256")
         and record["source_revision"] == previous.REVISION and record["expected_route_tests"] == 17,
         "different accepted eighteenth node recipe")
    script = program.decode()
    for old, new in (
        (previous.REVISION, REVISION),
        ("horizon-143-eighteenth-parent-", "horizon-143-nineteenth-parent-"),
        ("17 passed; 0 failed;", "18 passed; 0 failed;"),
        ('"$eighteenth"', '"$nineteenth"'),
        (f"eighteenth={previous.RUN}", f"nineteenth={RUN}"),
    ):
        script = one(script, old, new)
    script = script.replace("--epoch143-eighteenth-hourly-plan", "--epoch143-nineteenth-hourly-plan")
    script = script.replace("EIGHTEENTH_RECOGNIZED", "NINETEENTH_RECOGNIZED")
    match = f"rg -q '{previous.CURRENT_TEST} \\.\\.\\. ok' \"$evidence/route-tests.log\""
    script = one(script, match, match + "\n" + match.replace(previous.CURRENT_TEST, CURRENT_TEST))
    subprocess.run(["/bin/bash", "-n"], input=script, text=True, check=True)
    return script.encode(), dict(record, schema="horizon-143-nineteenth-parent-build-recipe-v1",
                                 source_revision=REVISION, compiled_parser=dict(path=MODULE, sha256=sha256(body).hexdigest()),
                                 source_preview=intake.PREVIEW, prior_operator=PRIOR_RECIPE, prior_compiler_exit=PRIOR_EXIT,
                                 expected_route_tests=18)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "stage"))
    args = parser.parse_args()
    intake.need(os.geteuid() == 0 and __debug__, "use the compiler receipt owner")
    os.umask(0o077)
    script, result = recipe()
    if args.mode == "stage":
        intake.previous.published_source(__file__, previous.__file__, intake.__file__)
        result = stage_recipe(intake.BASE, script, result)
    print(json.dumps(result, sort_keys=True), flush=True)
