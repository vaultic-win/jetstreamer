"""Bind the fourteenth epoch 143 compiler to its restored checkpoint."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fourteenth143_compiler_recipe as recipe
import fourteenth143_prefix as intake
import thirteenth143_compiler as previous
from closed_successor import persist
from sixth143_compiler import WORKER, member
from sixth143_parent import one

BASE = intake.BASE
DEST = BASE / "parent-operator-v1"
SOURCE = intake.previous.PRIVATE / BASE.name / "compiler-source"
PRIOR = dict(path=str(previous.DEST / "deployment-seal-receipt.json"),
             sha256="bbc8c457211a19a7a387bd06a26633bde41a7915884390218377a121d4102c19")
PRIOR_INPUTS = dict(path=str(previous.BASE / "PARENT_COMPILER_OPERATOR.json"),
                    sha256="bd5d46c2deed9da07e6d1990ab4cda28fa26d1145c5a017e81ffc07787d24d28")
PROVIDER_API = "fourteenth143_compiler_roster"


def controls(*, source=SOURCE, recipe_pin=None):
    need, read, reference = intake.need, intake.read, intake.reference
    pair_pin = reference(BASE / "GENERATION_PINNED_PAIR.json")
    accepted = reference(intake.READER.acceptance)
    bootstrap = reference(BASE / "VERIFIED_BOOTSTRAP.json")
    pair, restore = read(pair_pin), read(bootstrap)
    closed = intake.prefix.closed(intake.plan(), intake.READER)
    verified = read(accepted)
    inbound = intake.shared.Intake("fourteenth", intake.READER.last, BASE, SOURCE.parent,
                                   pair_pin, intake.READER.invocation)
    need(restore["predecessor_completed"] and restore["predecessor_acceptance"] == pair["predecessor"] == accepted
         and verified["terminal"] == closed["native"] and verified["segment_manifest"] == closed["manifest"]
         and intake.shared.custody(intake.shared.adapter(), pair, read(pair["bootstrap"]), restore["intent"], inbound) == bootstrap,
         "different verified fourteenth checkpoint")
    script, record = recipe.recipe()
    if recipe_pin is not None:
        need(member(recipe_pin, "build.sh") == script
             and json.loads(member(recipe_pin, "RECIPE.json")) == dict(record, script_sha256=sha256(script).hexdigest()),
             "different sealed fourteenth compiler recipe")

    evidence = read(PRIOR_INPUTS)
    need(evidence["package"] == PRIOR and evidence["source_revision"] == recipe.previous.REVISION
         and evidence["recipe"] == recipe.PRIOR_RECIPE and evidence["inputs"]["worker"]["sha256"] == WORKER,
         "different thirteenth compiler inputs")
    book = member(PRIOR, "book.py").decode()
    for before, after in (
        (previous.BASE.name, BASE.name),
        (recipe.previous.REVISION, recipe.REVISION),
        (evidence["inputs"]["bootstrap"]["sha256"], bootstrap["sha256"]),
        (evidence["inputs"]["predecessor"]["sha256"], accepted["sha256"]),
        (Path(evidence["inputs"]["predecessor"]["path"]).name, intake.READER.acceptance.name),
        ("private thirteenth epoch 143 node", "private fourteenth epoch 143 node"),
    ):
        book = one(book, before, after)
    book = book.replace("thirteenth-parent-", "fourteenth-parent-").replace("thirteenth-checkpoint", "fourteenth-checkpoint")
    funding = member(PRIOR, "compiler_funding.py").decode()
    need(funding.count(evidence["provider_api"]) == 2, "different thirteenth compiler quote route")
    funding = funding.replace(evidence["provider_api"], PROVIDER_API)
    program = {"__file__": str(DEST / "book.py"), "__name__": "fourteenth_compiler_fixture"}
    exec(compile(book, program["__file__"], "exec"), program)
    compile(funding, "compiler_funding.py", "exec")
    need(program["SCOPE"] == BASE and program["REVISION"] == recipe.REVISION
         and program["UNIT"].fullmatch("horizon-143-fourteenth-parent-123.service")
         and (program["CPU"], program["RAM"], program["DISK"]) == (1_000_000, 6 << 30, 6 << 30),
         "different fourteenth compiler allocation")
    api = runpy.run_path(str(program["PRICER"] / "stage.py"))
    inputs = program["verify_source"](api, source)
    need(inputs["bootstrap"] == bootstrap and inputs["predecessor"] == accepted and inputs["worker"]["sha256"] == WORKER,
         "different fourteenth compiler input seal")
    files = {"build.sh": script, "book.py": book.encode(), "compiler_funding.py": funding.encode()}
    return files, dict(prior=PRIOR, inputs=inputs, source_pair=pair_pin, source_checkout=str(SOURCE),
                       source_revision=recipe.REVISION, provider_api=PROVIDER_API, recipe=recipe_pin,
                       compiler_executed=False)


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
    parser.add_argument("--source", type=Path, default=SOURCE)
    args = parser.parse_args()
    os.umask(0o077)
    intake.need(os.geteuid() == 0 and __debug__, "use the compiler receipt owner")
    recipe_pin = None
    if args.mode == "stage":
        intake.need(args.source == SOURCE, "use the compiler's exact source workspace")
        recipe_pin = intake.reference(BASE / "parent-build-recipe-v1/deployment-seal-receipt.json")
    files, details = controls(source=args.source, recipe_pin=recipe_pin)
    result = details if args.mode == "check" else stage(files, details)
    print(json.dumps(result, sort_keys=True), flush=True)
