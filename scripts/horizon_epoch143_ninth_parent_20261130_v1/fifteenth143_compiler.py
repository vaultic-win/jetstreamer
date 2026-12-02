"""Bind the fifteenth epoch 143 compiler to its restored checkpoint."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fifteenth143_compiler_recipe as recipe
import fifteenth143_prefix as intake
import fourteenth143_compiler as previous
from closed_successor import persist
from sixth143_compiler import WORKER, member
from sixth143_parent import one

BASE = intake.BASE
DEST = BASE / "parent-operator-v1"
SOURCE = intake.previous.PRIVATE / BASE.name / "compiler-source"
PRIOR = dict(path=str(previous.DEST / "deployment-seal-receipt.json"),
             sha256="dbd3c93f57a1fd49ea8d8164f34142c4ec241954caa4c7be870082b284538a4a")
PRIOR_INPUTS = dict(path=str(previous.BASE / "PARENT_COMPILER_OPERATOR.json"),
                    sha256="c74a1a2d242b82fad4fbe559520181ad98239b08dde1b4be5b9430a85f6dc6c2")
PROVIDER_API = "fifteenth143_compiler_roster"


def controls_for(route, previous, source, recipe_pin):
    intake, recipe = route.intake, route.recipe
    base, dest = route.BASE, route.DEST
    ordinal, preceding = base.name.split("-")[1], previous.BASE.name.split("-")[1]
    need, read, reference = intake.need, intake.read, intake.reference
    pair_pin = reference(base / "GENERATION_PINNED_PAIR.json")
    accepted = reference(intake.READER.acceptance)
    bootstrap = reference(base / "VERIFIED_BOOTSTRAP.json")
    pair, restore = read(pair_pin), read(bootstrap)
    closed = intake.prefix.closed(intake.plan(), intake.READER)
    verified = read(accepted)
    inbound = intake.shared.Intake(ordinal, intake.READER.last, base, intake.previous.PRIVATE / base.name,
                                   pair_pin, intake.READER.invocation)
    need(restore["predecessor_completed"] and restore["predecessor_acceptance"] == pair["predecessor"] == accepted
         and verified["terminal"] == closed["native"] and verified["segment_manifest"] == closed["manifest"]
         and intake.shared.custody(intake.shared.adapter(), pair, read(pair["bootstrap"]), restore["intent"], inbound) == bootstrap,
         "different verified " + ordinal + " checkpoint")
    script, record = recipe.recipe()
    if recipe_pin is not None:
        need(member(recipe_pin, "build.sh") == script
             and json.loads(member(recipe_pin, "RECIPE.json")) == dict(record, script_sha256=sha256(script).hexdigest()),
             "different sealed " + ordinal + " compiler recipe")

    evidence = read(route.PRIOR_INPUTS)
    need(evidence["package"] == route.PRIOR and evidence["source_revision"] == recipe.previous.REVISION
         and evidence["recipe"] == recipe.PRIOR_RECIPE and evidence["inputs"]["worker"]["sha256"] == WORKER,
         "different " + preceding + " compiler inputs")
    book = member(route.PRIOR, "book.py").decode()
    for before, after in (
        (previous.BASE.name, base.name),
        (recipe.previous.REVISION, recipe.REVISION),
        (evidence["inputs"]["bootstrap"]["sha256"], bootstrap["sha256"]),
        (evidence["inputs"]["predecessor"]["sha256"], accepted["sha256"]),
        (Path(evidence["inputs"]["predecessor"]["path"]).name, intake.READER.acceptance.name),
        (f"private {preceding} epoch 143 node", f"private {ordinal} epoch 143 node"),
    ):
        book = one(book, before, after)
    book = book.replace(f"{preceding}-parent-", f"{ordinal}-parent-").replace(
        f"{preceding}-checkpoint", f"{ordinal}-checkpoint")
    funding = member(route.PRIOR, "compiler_funding.py").decode()
    need(funding.count(evidence["provider_api"]) == 2, "different " + preceding + " compiler quote route")
    funding = funding.replace(evidence["provider_api"], route.PROVIDER_API)
    program = {"__file__": str(dest / "book.py"), "__name__": ordinal + "_compiler_fixture"}
    exec(compile(book, program["__file__"], "exec"), program)
    compile(funding, "compiler_funding.py", "exec")
    need(program["SCOPE"] == base and program["REVISION"] == recipe.REVISION
         and program["UNIT"].fullmatch(f"horizon-143-{ordinal}-parent-123.service")
         and (program["CPU"], program["RAM"], program["DISK"]) == (1_000_000, 6 << 30, 6 << 30),
         "different " + ordinal + " compiler allocation")
    api = runpy.run_path(str(program["PRICER"] / "stage.py"))
    inputs = program["verify_source"](api, source)
    need(inputs["bootstrap"] == bootstrap and inputs["predecessor"] == accepted and inputs["worker"]["sha256"] == WORKER,
         "different " + ordinal + " compiler input seal")
    files = {"build.sh": script, "book.py": book.encode(), "compiler_funding.py": funding.encode()}
    return files, dict(prior=route.PRIOR, inputs=inputs, source_pair=pair_pin, source_checkout=str(route.SOURCE),
                       source_revision=recipe.REVISION, provider_api=route.PROVIDER_API, recipe=recipe_pin,
                       compiler_executed=False)


def controls(*, source=SOURCE, recipe_pin=None):
    return controls_for(sys.modules[__name__], previous, source, recipe_pin)


def stage_for(route, files, details):
    intake = route.intake
    intake.previous.published_source(route.__file__, __file__, route.recipe.__file__, intake.__file__)
    directory = route.BASE / "parent-operator-source-v1"
    directory.mkdir(mode=0o700, exist_ok=True)
    for name, data in files.items():
        persist(directory / name, data)
    package = intake.shared.seal(route.DEST, {name: (directory / name, 0o555 if name == "build.sh" else 0o444)
                                             for name in files}, route.BASE / "PARENT_COMPILER_OPERATOR_PLAN.json")
    return intake.save(route.BASE / "PARENT_COMPILER_OPERATOR.json", dict(details, package=package))


def stage(files, details):
    return stage_for(sys.modules[__name__], files, details)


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
