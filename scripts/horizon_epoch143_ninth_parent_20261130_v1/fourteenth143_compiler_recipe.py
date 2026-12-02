"""Derive the fourteenth epoch 143 parent build from the sealed thirteenth compiler."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fourteenth143_prefix as intake
import thirteenth143_compiler_recipe as previous
import thirteenth143_prefix as prior_intake
from sixth143_compiler import member
from sixth143_parent import MODULE, one, stage_recipe

REVISION = "b73e3c5b3cd85c00c409cc68d190c81adc7b8660"
PRIOR_BASE = prior_intake.BASE
PRIOR_RECIPE = dict(path=str(PRIOR_BASE / "parent-build-recipe-v1/deployment-seal-receipt.json"),
                    sha256="dbd9a9828cda92e64248be8575d5a8babe385ca67b113b91167d73e3ca76a2ca")
PRIOR_EXIT = dict(path=str(PRIOR_BASE / "parent-build-v1/attempt-1796147195356687827/NATIVE_EXIT.json"),
                  sha256="21ab8c06d17f65761eeb38352184cac52eb757b364102e7e41245aeaeff5f57a")
CURRENT_TEST = "fourteenth_interval_binds_its_own_plan_and_the_thirteenth_terminal"
RUN = "/home/sol/.jetstreamer-private/epoch143-fourteenth-hourly-20261201-v1"


def recipe():
    repo = HERE.parents[1]
    git, need, read = intake.shared.git, intake.need, intake.read
    git(repo, "merge-base", "--is-ancestor", REVISION, "origin/account-updates")
    body = git(repo, "show", f"{REVISION}:{MODULE}")
    source = read(intake.PREVIEW)
    bootstrap = Path(read(source["bootstrap"])["name"]).name
    need(all(token.encode() in body for token in (
        str(source["last"]), bootstrap, intake.READER.invocation, RUN, f"fn {CURRENT_TEST}()",
    )), "different fourteenth node route")
    prior_exit = read(PRIOR_EXIT)
    need(prior_exit["outcome"] == "qualified" and prior_exit["native"]["Result"] == "success"
         and prior_exit["native"]["ExecMainStatus"] == "0", "different thirteenth compiler outcome")
    record = json.loads(member(PRIOR_RECIPE, "RECIPE.json"))
    program = member(PRIOR_RECIPE, "build.sh")
    need(sha256(program).hexdigest() == record.pop("script_sha256")
         and record["source_revision"] == previous.REVISION and record["expected_route_tests"] == 12,
         "different accepted thirteenth node recipe")
    script = program.decode()
    for old, new in (
        (previous.REVISION, REVISION),
        ("horizon-143-thirteenth-parent-", "horizon-143-fourteenth-parent-"),
        ("12 passed; 0 failed;", "13 passed; 0 failed;"),
        ('"$thirteenth"', '"$fourteenth"'),
        (f"thirteenth={previous.RUN}", f"fourteenth={RUN}"),
    ):
        script = one(script, old, new)
    script = script.replace("--epoch143-thirteenth-hourly-plan", "--epoch143-fourteenth-hourly-plan")
    script = script.replace("THIRTEENTH_RECOGNIZED", "FOURTEENTH_RECOGNIZED")
    match = f"rg -q '{previous.CURRENT_TEST} \\.\\.\\. ok' \"$evidence/route-tests.log\""
    script = one(script, match, match + "\n" + match.replace(previous.CURRENT_TEST, CURRENT_TEST))
    subprocess.run(["/bin/bash", "-n"], input=script, text=True, check=True)
    return script.encode(), dict(record, schema="horizon-143-fourteenth-parent-build-recipe-v1",
                                 source_revision=REVISION, compiled_parser=dict(path=MODULE, sha256=sha256(body).hexdigest()),
                                 source_preview=intake.PREVIEW, prior_operator=PRIOR_RECIPE, prior_compiler_exit=PRIOR_EXIT,
                                 expected_route_tests=13)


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
