"""Derive the seventeenth epoch 143 parent build from the sealed sixteenth compiler."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import seventeenth143_prefix as intake
import sixteenth143_compiler_recipe as previous
import sixteenth143_prefix as prior_intake
from sixth143_compiler import member
from sixth143_parent import MODULE, one, stage_recipe

REVISION = "c7158159307f864100b292e16514df856071b012"
PRIOR_BASE = prior_intake.BASE
PRIOR_RECIPE = dict(path=str(PRIOR_BASE / "parent-build-recipe-v1/deployment-seal-receipt.json"),
                    sha256="0165d25ed84d19be4ee737476124dc7fc7d8c1f0b3815cb3b68a451f04de722e")
PRIOR_EXIT = dict(path=str(PRIOR_BASE / "parent-build-v1/attempt-1796216445824865443/NATIVE_EXIT.json"),
                  sha256="5bb8f6ff4999f4dcc748b917f9996a7a1c0a999f2fbe4ae9a53444419852c0a4")
CURRENT_TEST = "seventeenth_interval_binds_its_own_plan_and_the_sixteenth_terminal"
RUN = "/home/sol/.jetstreamer-private/epoch143-seventeenth-hourly-20261202-v1"


def recipe():
    repo = HERE.parents[1]
    git, need, read = intake.shared.git, intake.need, intake.read
    git(repo, "merge-base", "--is-ancestor", REVISION, "origin/account-updates")
    body = git(repo, "show", f"{REVISION}:{MODULE}")
    source = read(intake.PREVIEW)
    bootstrap = Path(read(source["bootstrap"])["name"]).name
    need(all(token.encode() in body for token in (
        str(source["last"]), bootstrap, intake.READER.invocation, RUN, f"fn {CURRENT_TEST}()",
    )), "different seventeenth node route")
    prior_exit = read(PRIOR_EXIT)
    need(prior_exit["outcome"] == "qualified" and prior_exit["native"]["Result"] == "success"
         and prior_exit["native"]["ExecMainStatus"] == "0", "different sixteenth compiler outcome")
    record = json.loads(member(PRIOR_RECIPE, "RECIPE.json"))
    program = member(PRIOR_RECIPE, "build.sh")
    need(sha256(program).hexdigest() == record.pop("script_sha256")
         and record["source_revision"] == previous.REVISION and record["expected_route_tests"] == 15,
         "different accepted sixteenth node recipe")
    script = program.decode()
    for old, new in (
        (previous.REVISION, REVISION),
        ("horizon-143-sixteenth-parent-", "horizon-143-seventeenth-parent-"),
        ("15 passed; 0 failed;", "16 passed; 0 failed;"),
        ('"$sixteenth"', '"$seventeenth"'),
        (f"sixteenth={previous.RUN}", f"seventeenth={RUN}"),
    ):
        script = one(script, old, new)
    script = script.replace("--epoch143-sixteenth-hourly-plan", "--epoch143-seventeenth-hourly-plan")
    script = script.replace("SIXTEENTH_RECOGNIZED", "SEVENTEENTH_RECOGNIZED")
    match = f"rg -q '{previous.CURRENT_TEST} \\.\\.\\. ok' \"$evidence/route-tests.log\""
    script = one(script, match, match + "\n" + match.replace(previous.CURRENT_TEST, CURRENT_TEST))
    subprocess.run(["/bin/bash", "-n"], input=script, text=True, check=True)
    return script.encode(), dict(record, schema="horizon-143-seventeenth-parent-build-recipe-v1",
                                 source_revision=REVISION, compiled_parser=dict(path=MODULE, sha256=sha256(body).hexdigest()),
                                 source_preview=intake.PREVIEW, prior_operator=PRIOR_RECIPE, prior_compiler_exit=PRIOR_EXIT,
                                 expected_route_tests=16)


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
