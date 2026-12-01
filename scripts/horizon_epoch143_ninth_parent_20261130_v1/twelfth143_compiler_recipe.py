"""Prepare the bounded twelfth node build from the accepted eleventh compiler."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import twelfth143_prefix as intake
from sixth143_compiler import member
from sixth143_parent import MODULE, one, stage_recipe

REVISION = "a62ab7e38bf4fc00b44e3228cd2a06dc0e361c93"
PRIOR_BASE = intake.previous.BASE
PRIOR_RECIPE = dict(path=str(PRIOR_BASE / "parent-build-recipe-v1/deployment-seal-receipt.json"),
                    sha256="30238e3652156dcccea8569c6d79e87d061fd0424e98bd2c2b19552fd61b3025")
PRIOR_EXIT = dict(path=str(PRIOR_BASE / "parent-build-v1/attempt-1796108840056557097/NATIVE_EXIT.json"),
                  sha256="f2469f8cd6965ca3f75570d55c060feaff8d427138e891765e83bc960b702af3")
PREVIOUS_TEST = "eleventh_interval_binds_its_own_plan_and_the_tenth_terminal"
CURRENT_TEST = "twelfth_interval_binds_its_own_plan_and_the_eleventh_terminal"
RUN = "/home/sol/.jetstreamer-private/epoch143-twelfth-hourly-20261201-v1"


def recipe():
    repo = HERE.parents[1]
    git, need, read = intake.shared.git, intake.need, intake.read
    git(repo, "merge-base", "--is-ancestor", REVISION, "origin/account-updates")
    body = git(repo, "show", f"{REVISION}:{MODULE}")
    source = read(intake.PREVIEW)
    bootstrap = Path(read(source["bootstrap"])["name"]).name
    need(all(token.encode() in body for token in (
        str(source["last"]), bootstrap, intake.READER.invocation, RUN, f"fn {CURRENT_TEST}()",
    )), "different twelfth node route")
    prior_exit = read(PRIOR_EXIT)
    need(prior_exit["outcome"] == "qualified" and prior_exit["native"]["Result"] == "success"
         and prior_exit["native"]["ExecMainStatus"] == "0", "different prior compiler outcome")
    record = json.loads(member(PRIOR_RECIPE, "RECIPE.json"))
    program = member(PRIOR_RECIPE, "build.sh")
    digest = record.pop("script_sha256")
    need(sha256(program).hexdigest() == digest and record["expected_route_tests"] == 10,
         "different accepted eleventh node recipe")
    script = program.decode()
    for old, new in (
        (record["source_revision"], REVISION),
        ("horizon-143-eleventh-parent-", "horizon-143-twelfth-parent-"),
        ("10 passed; 0 failed;", "11 passed; 0 failed;"),
        ('"$eleventh"', '"$twelfth"'),
        ("eleventh=/home/sol/.jetstreamer-private/epoch143-eleventh-hourly-20261201-v1", f"twelfth={RUN}"),
    ):
        script = one(script, old, new)
    script = script.replace("--epoch143-eleventh-hourly-plan", "--epoch143-twelfth-hourly-plan")
    script = script.replace("ELEVENTH_RECOGNIZED", "TWELFTH_RECOGNIZED")
    match = f"rg -q '{PREVIOUS_TEST} \\.\\.\\. ok' \"$evidence/route-tests.log\""
    script = one(script, match, match + "\n" + match.replace(PREVIOUS_TEST, CURRENT_TEST))
    subprocess.run(["/bin/bash", "-n"], input=script, text=True, check=True)
    del record["source_preview"]
    return script.encode(), dict(record, schema="horizon-143-twelfth-parent-build-recipe-v1",
                                 source_revision=REVISION, compiled_parser=dict(path=MODULE, sha256=sha256(body).hexdigest()),
                                 source_preview=intake.PREVIEW, prior_operator=PRIOR_RECIPE, prior_compiler_exit=PRIOR_EXIT,
                                 expected_route_tests=11)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "stage"))
    args = parser.parse_args()
    intake.need(os.geteuid() == 0 and __debug__, "use the compiler receipt owner")
    os.umask(0o077)
    script, result = recipe()
    if args.mode == "stage":
        intake.previous.published_source(__file__)
        result = stage_recipe(intake.BASE, script, result)
    print(json.dumps(result, sort_keys=True), flush=True)
