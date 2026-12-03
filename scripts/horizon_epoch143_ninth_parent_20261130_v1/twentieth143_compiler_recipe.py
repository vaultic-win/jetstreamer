"""Derive the twentieth epoch 143 parent build from the sealed nineteenth compiler."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import twentieth143_prefix as intake
import nineteenth143_compiler_recipe as previous
import nineteenth143_prefix as prior_intake
from sixth143_compiler import member
from sixth143_parent import MODULE, one, stage_recipe

REVISION = "03a32ecb3763cf666182b6749b809b6552c779bb"
PRIOR_BASE = prior_intake.BASE
PRIOR_RECIPE = dict(path=str(PRIOR_BASE / "parent-build-recipe-v1/deployment-seal-receipt.json"),
                    sha256="633bc50ed9a3637eae9d5bffc956b93fc0d9830b7e061c57a556dd42207e091c")
PRIOR_EXIT = dict(path=str(PRIOR_BASE / "independent-compiler-v1/parent-build-v1/attempt-1796299983232449201/NATIVE_EXIT.json"),
                  sha256="aae5792c49df70c89b1dcd436017fa030942479c75b4e8759174b5f0e176e482")
CURRENT_TEST = "twentieth_interval_binds_the_released_predecessor_and_signed_endpoint"
RUN = "/home/sol/.jetstreamer-private/epoch143-twentieth-hourly-20261203-v1"


def recipe():
    repo = HERE.parents[1]
    git, need, read = intake.shared.git, intake.need, intake.read
    git(repo, "merge-base", "--is-ancestor", REVISION, "origin/account-updates")
    body = git(repo, "show", f"{REVISION}:{MODULE}")
    source = read(intake.PREVIEW)
    bootstrap = Path(read(source["bootstrap"])["name"]).name
    need(all(token.encode() in body for token in (
        str(source["last"]), bootstrap, intake.READER.invocation, RUN, f"fn {CURRENT_TEST}()",
    )), "different twentieth node route")
    prior_exit = read(PRIOR_EXIT)
    need(prior_exit["outcome"] == "qualified" and prior_exit["native"]["Result"] == "success"
         and prior_exit["native"]["ExecMainStatus"] == "0", "different nineteenth compiler outcome")
    record = json.loads(member(PRIOR_RECIPE, "RECIPE.json"))
    program = member(PRIOR_RECIPE, "build.sh")
    need(sha256(program).hexdigest() == record.pop("script_sha256")
         and record["source_revision"] == previous.REVISION and record["expected_route_tests"] == 18,
         "different accepted nineteenth node recipe")
    script = program.decode()
    for old, new in (
        (previous.REVISION, REVISION),
        ("horizon-143-nineteenth-parent-", "horizon-143-twentieth-parent-"),
        ("18 passed; 0 failed;", "19 passed; 0 failed;"),
        ('"$nineteenth"', '"$twentieth"'),
        (f"nineteenth={previous.RUN}", f"twentieth={RUN}"),
    ):
        script = one(script, old, new)
    script = script.replace("--epoch143-nineteenth-hourly-plan", "--epoch143-twentieth-hourly-plan")
    script = script.replace("NINETEENTH_RECOGNIZED", "TWENTIETH_RECOGNIZED")
    match = f"rg -q '{previous.CURRENT_TEST} \\.\\.\\. ok' \"$evidence/route-tests.log\""
    script = one(script, match, match + "\n" + match.replace(previous.CURRENT_TEST, CURRENT_TEST))
    subprocess.run(["/bin/bash", "-n"], input=script, text=True, check=True)
    return script.encode(), dict(record, schema="horizon-143-twentieth-parent-build-recipe-v1",
                                 source_revision=REVISION, compiled_parser=dict(path=MODULE, sha256=sha256(body).hexdigest()),
                                 source_preview=intake.PREVIEW, prior_operator=PRIOR_RECIPE, prior_compiler_exit=PRIOR_EXIT,
                                 expected_route_tests=19)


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
