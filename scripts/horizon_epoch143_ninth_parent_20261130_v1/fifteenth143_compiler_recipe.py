"""Derive the fifteenth epoch 143 parent build from the sealed fourteenth compiler."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fifteenth143_prefix as intake
import fourteenth143_compiler_recipe as previous
import fourteenth143_prefix as prior_intake
from sixth143_compiler import member
from sixth143_parent import MODULE, one, stage_recipe

REVISION = "ec66234bd4885459a14f37f4ab662a7902723bf6"
PRIOR_BASE = prior_intake.BASE
PRIOR_RECIPE = dict(path=str(PRIOR_BASE / "parent-build-recipe-v1/deployment-seal-receipt.json"),
                    sha256="77699b8d148809aa64216432b2ff05d51af94ea6ed8f5c65ad41d6caf822f9e0")
PRIOR_EXIT = dict(path=str(PRIOR_BASE / "parent-build-v1/attempt-1796176032687456597/NATIVE_EXIT.json"),
                  sha256="5cf1bc132962b4052f0befc20cb2500d5f967d505158c1dd40ad2cf04e27d8f6")
CURRENT_TEST = "fifteenth_interval_binds_its_own_plan_and_the_fourteenth_terminal"
RUN = "/home/sol/.jetstreamer-private/epoch143-fifteenth-hourly-20261202-v1"


def recipe():
    repo = HERE.parents[1]
    git, need, read = intake.shared.git, intake.need, intake.read
    git(repo, "merge-base", "--is-ancestor", REVISION, "origin/account-updates")
    body = git(repo, "show", f"{REVISION}:{MODULE}")
    source = read(intake.PREVIEW)
    bootstrap = Path(read(source["bootstrap"])["name"]).name
    need(all(token.encode() in body for token in (
        str(source["last"]), bootstrap, intake.READER.invocation, RUN, f"fn {CURRENT_TEST}()",
    )), "different fifteenth node route")
    prior_exit = read(PRIOR_EXIT)
    need(prior_exit["outcome"] == "qualified" and prior_exit["native"]["Result"] == "success"
         and prior_exit["native"]["ExecMainStatus"] == "0", "different fourteenth compiler outcome")
    record = json.loads(member(PRIOR_RECIPE, "RECIPE.json"))
    program = member(PRIOR_RECIPE, "build.sh")
    need(sha256(program).hexdigest() == record.pop("script_sha256")
         and record["source_revision"] == previous.REVISION and record["expected_route_tests"] == 13,
         "different accepted fourteenth node recipe")
    script = program.decode()
    for old, new in (
        (previous.REVISION, REVISION),
        ("horizon-143-fourteenth-parent-", "horizon-143-fifteenth-parent-"),
        ("13 passed; 0 failed;", "14 passed; 0 failed;"),
        ('"$fourteenth"', '"$fifteenth"'),
        (f"fourteenth={previous.RUN}", f"fifteenth={RUN}"),
    ):
        script = one(script, old, new)
    script = script.replace("--epoch143-fourteenth-hourly-plan", "--epoch143-fifteenth-hourly-plan")
    script = script.replace("FOURTEENTH_RECOGNIZED", "FIFTEENTH_RECOGNIZED")
    match = f"rg -q '{previous.CURRENT_TEST} \\.\\.\\. ok' \"$evidence/route-tests.log\""
    script = one(script, match, match + "\n" + match.replace(previous.CURRENT_TEST, CURRENT_TEST))
    subprocess.run(["/bin/bash", "-n"], input=script, text=True, check=True)
    return script.encode(), dict(record, schema="horizon-143-fifteenth-parent-build-recipe-v1",
                                 source_revision=REVISION, compiled_parser=dict(path=MODULE, sha256=sha256(body).hexdigest()),
                                 source_preview=intake.PREVIEW, prior_operator=PRIOR_RECIPE, prior_compiler_exit=PRIOR_EXIT,
                                 expected_route_tests=14)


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
