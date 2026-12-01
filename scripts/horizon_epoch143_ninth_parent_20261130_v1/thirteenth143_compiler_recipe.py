"""Prepare the bounded thirteenth node build from the accepted twelfth compiler."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import thirteenth143_prefix as intake
import twelfth143_prefix as prior_intake
from sixth143_compiler import member
from sixth143_parent import MODULE, one, stage_recipe

REVISION = "e7251f0e07c941f475056e4adc4e22f23fa889df"
PRIOR_BASE = prior_intake.BASE
PRIOR_RECIPE = dict(path=str(PRIOR_BASE / "parent-build-recipe-v1/deployment-seal-receipt.json"),
                    sha256="498ad43fe7b92583c9881e69704363cc5775c925b2d447d3e2d6624b2143d86b")
PRIOR_EXIT = dict(path=str(PRIOR_BASE / "parent-build-v1/attempt-1796125674723550047/NATIVE_EXIT.json"),
                  sha256="5882926376adbf9f7b1f6a51e0c824d43d011f7ffaa64740f2f6906db8b4fd9d")
PREVIOUS_TEST = "twelfth_interval_binds_its_own_plan_and_the_eleventh_terminal"
CURRENT_TEST = "thirteenth_interval_binds_its_own_plan_and_the_twelfth_terminal"
RUN = "/home/sol/.jetstreamer-private/epoch143-thirteenth-hourly-20261201-v1"


def recipe():
    repo = HERE.parents[1]
    git, need, read = intake.shared.git, intake.need, intake.read
    git(repo, "merge-base", "--is-ancestor", REVISION, "origin/account-updates")
    body = git(repo, "show", f"{REVISION}:{MODULE}")
    source = read(intake.PREVIEW)
    bootstrap = Path(read(source["bootstrap"])["name"]).name
    need(all(token.encode() in body for token in (
        str(source["last"]), bootstrap, intake.READER.invocation, RUN, f"fn {CURRENT_TEST}()",
    )), "different thirteenth node route")
    prior_exit = read(PRIOR_EXIT)
    need(prior_exit["outcome"] == "qualified" and prior_exit["native"]["Result"] == "success"
         and prior_exit["native"]["ExecMainStatus"] == "0", "different prior compiler outcome")
    record = json.loads(member(PRIOR_RECIPE, "RECIPE.json"))
    program = member(PRIOR_RECIPE, "build.sh")
    digest = record.pop("script_sha256")
    need(sha256(program).hexdigest() == digest and record["expected_route_tests"] == 11,
         "different accepted twelfth node recipe")
    script = program.decode()
    for old, new in (
        (record["source_revision"], REVISION),
        ("horizon-143-twelfth-parent-", "horizon-143-thirteenth-parent-"),
        ("11 passed; 0 failed;", "12 passed; 0 failed;"),
        ('"$twelfth"', '"$thirteenth"'),
        ("twelfth=/home/sol/.jetstreamer-private/epoch143-twelfth-hourly-20261201-v1", f"thirteenth={RUN}"),
    ):
        script = one(script, old, new)
    script = script.replace("--epoch143-twelfth-hourly-plan", "--epoch143-thirteenth-hourly-plan")
    script = script.replace("TWELFTH_RECOGNIZED", "THIRTEENTH_RECOGNIZED")
    match = f"rg -q '{PREVIOUS_TEST} \\.\\.\\. ok' \"$evidence/route-tests.log\""
    script = one(script, match, match + "\n" + match.replace(PREVIOUS_TEST, CURRENT_TEST))
    subprocess.run(["/bin/bash", "-n"], input=script, text=True, check=True)
    del record["source_preview"]
    return script.encode(), dict(record, schema="horizon-143-thirteenth-parent-build-recipe-v1",
                                 source_revision=REVISION, compiled_parser=dict(path=MODULE, sha256=sha256(body).hexdigest()),
                                 source_preview=intake.PREVIEW, prior_operator=PRIOR_RECIPE, prior_compiler_exit=PRIOR_EXIT,
                                 expected_route_tests=12)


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
