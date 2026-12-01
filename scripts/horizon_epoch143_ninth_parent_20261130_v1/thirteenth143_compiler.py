"""Bind the staged thirteenth node recipe to the exact restored checkpoint."""

import argparse
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import thirteenth143_compiler_recipe as recipe
import thirteenth143_prefix as intake
from sixth143_compiler import WORKER, member
from sixth143_parent import one
from closed_successor import persist

BASE = intake.BASE
DEST = BASE / "parent-operator-v1"
SOURCE = intake.previous.PRIVATE / BASE.name / "compiler-source"
PRIOR = dict(path=str(recipe.PRIOR_BASE / "parent-operator-v1/deployment-seal-receipt.json"),
             sha256="0f3e7b860bbda6a223810d0ff27de788ad4433e759173a79e5d10bdd20c14766")
RECIPE = dict(path=str(BASE / "parent-build-recipe-v1/deployment-seal-receipt.json"),
              sha256="dbd9a9828cda92e64248be8575d5a8babe385ca67b113b91167d73e3ca76a2ca")


def controls():
    read, reference, need = intake.read, intake.reference, intake.need
    pair_pin = reference(BASE / "GENERATION_PINNED_PAIR.json")
    accepted = reference(intake.READER.acceptance)
    bootstrap = reference(BASE / "VERIFIED_BOOTSTRAP.json")
    pair, restore = read(pair_pin), read(bootstrap)
    scope = intake.plan()
    closed = intake.prefix.closed(scope, intake.READER)
    verified = read(accepted)
    inbound = intake.shared.Intake("thirteenth", intake.READER.last, BASE, SOURCE.parent, pair_pin, intake.READER.invocation)
    need(restore["predecessor_completed"] and restore["predecessor_acceptance"] == pair["predecessor"] == accepted
         and verified["terminal"] == closed["native"] and verified["segment_manifest"] == closed["manifest"]
         and intake.shared.custody(intake.shared.adapter(), pair, read(pair["bootstrap"]), restore["intent"], inbound) == bootstrap,
         "different verified thirteenth checkpoint")
    script = member(RECIPE, "build.sh")
    checked, record = recipe.recipe()
    need(script == checked and json.loads(member(RECIPE, "RECIPE.json"))["source_revision"] == record["source_revision"],
         "different sealed thirteenth compiler recipe")
    book = member(PRIOR, "book.py").decode()
    prior_record = json.loads(member(recipe.PRIOR_RECIPE, "RECIPE.json"))
    for before, after in (
        (recipe.PRIOR_BASE.name, BASE.name),
        (prior_record["source_revision"], recipe.REVISION),
        ("4ce9f6735b1c96eaf8abdb7010a3a06e67315d54bab7666de978501a46bf71be", bootstrap["sha256"]),
        (reference(recipe.prior_intake.READER.acceptance)["sha256"], accepted["sha256"]),
        (recipe.prior_intake.READER.acceptance.name, intake.READER.acceptance.name),
        ("private twelfth epoch 143 node", "private thirteenth epoch 143 node"),
    ):
        book = one(book, before, after)
    book = book.replace("twelfth-parent-", "thirteenth-parent-").replace("twelfth-checkpoint", "thirteenth-checkpoint")
    funding = member(PRIOR, "compiler_funding.py").decode()
    need(funding.count("twelfth143_compiler_roster") == 2, "different prior compiler quote route")
    funding = funding.replace("twelfth143_compiler_roster", "thirteenth143_compiler_roster")
    program = {"__file__": str(DEST / "book.py"), "__name__": "thirteenth_compiler_fixture"}
    exec(compile(book, program["__file__"], "exec"), program)
    need(program["SCOPE"] == BASE and program["REVISION"] == recipe.REVISION
         and program["UNIT"].fullmatch("horizon-143-thirteenth-parent-123.service")
         and (program["CPU"], program["RAM"], program["DISK"]) == (1_000_000, 6 << 30, 6 << 30),
         "different thirteenth compiler allocation")
    api = runpy.run_path(str(program["PRICER"] / "stage.py"))
    inputs = program["verify_source"](api, SOURCE)
    need(inputs["bootstrap"] == bootstrap and inputs["predecessor"] == accepted and inputs["worker"]["sha256"] == WORKER,
         "different thirteenth compiler input seal")
    files = {"build.sh": script, "book.py": book.encode(), "compiler_funding.py": funding.encode()}
    details = dict(prior=PRIOR, inputs=inputs, source_pair=pair_pin, source_checkout=str(SOURCE),
                   source_revision=recipe.REVISION, provider_api="thirteenth143_compiler_roster",
                   recipe=RECIPE, compiler_executed=False)
    return files, details


def stage(files, details):
    intake.previous.published_source(__file__, recipe.__file__, intake.__file__)
    directory = BASE / "parent-operator-source-v1"
    directory.mkdir(mode=0o700, exist_ok=True)
    for name, data in files.items():
        persist(directory / name, data)
    package = intake.shared.seal(DEST, {name: (directory / name, 0o555 if name == "build.sh" else 0o444)
                                       for name in files}, BASE / "PARENT_COMPILER_OPERATOR_PLAN.json")
    return intake.save(BASE / "PARENT_COMPILER_OPERATOR.json", dict(details, package=package))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "stage"))
    args = parser.parse_args()
    os.umask(0o077)
    intake.need(os.geteuid() == 0 and __debug__, "use the compiler receipt owner")
    files, details = controls()
    result = details if args.mode == "check" else stage(files, details)
    print(json.dumps(result, sort_keys=True), flush=True)
