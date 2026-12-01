"""Derive the tenth epoch 143 parent build from the verified ninth recipe."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ninth143_compiler as previous
from sixth143_compiler import member, WORKER
from sixth143_parent import MODULE, one, stage_recipe
from tenth143_inputs import ACCEPTED, BASE, PACKET, git, inputs, need, read, reference, save, shared
from closed_successor import persist

REVISION = "f524c5ffd0219bb78da7aef800055768cf74ca9a"
MODULE_SHA = "92f7b4ba65814aef49a5704409cfe13051462efd5ae520f95e8ea4fed6bfed74"
PRIOR = dict(path=str(previous.DEST / "deployment-seal-receipt.json"),
             sha256="8fac7bd72cad4ee93087c48af942e0d7f2c6fa6b615e63c2ae106c260cde85c7")
EXIT = dict(path=str(previous.BASE / "parent-build-v1/attempt-1796080632418442224/NATIVE_EXIT.json"),
            sha256="d3da3ee55942a30011f9d2487933043481ae0c95cec82df849f4dd92f7fbabdc")
DEST = BASE / "parent-operator-v1"
SOURCE = PACKET / "compiler-source"


def bootstrap_inputs():
    pair, boot, _ = inputs()
    pin = reference(BASE / "GENERATION_PINNED_PAIR.json")
    restore = reference(BASE / "VERIFIED_BOOTSTRAP.json")
    receipt = read(restore)
    need(read(pin) == pair and receipt["pair"] == pin and receipt["source"] == pair["bootstrap"]
         and receipt["predecessor_completed"] and receipt["predecessor_acceptance"] == ACCEPTED
         and not receipt["publication_authorized"], "different restored tenth bootstrap")
    intake = shared.Intake("tenth", pair["first"] - 1, BASE, PACKET, pin, pair["preceding_invocation"])
    need(shared.custody(shared.adapter(), pair, boot, receipt["intent"], intake) == restore,
         "different ninth checkpoint or local restore identity")
    return pin, restore, pair, boot


def recipe(pair_pin, pair, boot):
    repo = HERE.parents[1]
    git(repo, "merge-base", "--is-ancestor", REVISION, "origin/account-updates")
    body = git(repo, "show", f"{REVISION}:{MODULE}")
    need(sha256(body).hexdigest() == MODULE_SHA and str(pair["last"]).encode() in body
         and Path(boot["name"]).name.encode() in body and pair["preceding_invocation"].encode() in body,
         "different tenth compiled parser")
    completion = read(EXIT)
    need(completion["outcome"] == "qualified" and completion["native"]["Result"] == "success"
         and completion["native"]["ExecMainStatus"] == "0", "unqualified prior compiler exit")
    prior = previous.RECIPE
    script = member(prior, "build.sh").decode()
    before = json.loads(member(prior, "RECIPE.json"))
    need(before["source_revision"] == previous.parent.REVISION and before["expected_route_tests"] == 8,
         "unexpected ninth compiler recipe")
    for old, new in (
        (previous.parent.REVISION, REVISION), ("horizon-143-ninth-parent-", "horizon-143-tenth-parent-"),
        ("8 passed; 0 failed;", "9 passed; 0 failed;"), ('"$ninth"', '"$tenth"'),
        ("ninth=/home/sol/.jetstreamer-private/epoch143-ninth-hourly-20261130-v1",
         "tenth=/home/sol/.jetstreamer-private/epoch143-tenth-hourly-20261130-v1"),
    ):
        script = one(script, old, new)
    script = script.replace("--epoch143-ninth-hourly-plan", "--epoch143-tenth-hourly-plan")
    script = script.replace("NINTH_RECOGNIZED", "TENTH_RECOGNIZED")
    anchor = r"""rg -q 'ninth_interval_binds_its_own_plan_and_the_eighth_terminal \.\.\. ok' "$evidence/route-tests.log" """
    test = "tenth_interval_binds_its_own_plan_and_the_ninth_terminal"
    need(f"fn {test}()".encode() in body, "missing exact tenth parser test")
    anchor = anchor.rstrip()
    script = one(script, anchor, anchor + "\n" + anchor.replace(
        "ninth_interval_binds_its_own_plan_and_the_eighth_terminal", test))
    subprocess.run(["/bin/bash", "-n"], input=script, text=True, check=True)
    prior_script = reference(previous.BASE / "parent-build-recipe-v1/build.sh")
    need(prior_script["sha256"] == before.pop("script_sha256"), "different prior build script")
    return script.encode(), dict(before, schema="horizon-143-tenth-parent-build-recipe-v1",
                                 source_revision=REVISION, compiled_parser=dict(path=MODULE, sha256=MODULE_SHA),
                                 source_pair=pair_pin, prior_operator=prior, prior_script=prior_script,
                                 expected_route_tests=9)


def controls():
    pair_pin, restore, pair, boot = bootstrap_inputs()
    script, record = recipe(pair_pin, pair, boot)
    book = member(PRIOR, "book.py").decode()
    for old, new in ((previous.BASE.name, BASE.name), (previous.parent.REVISION, REVISION),
                     ("3a288e65984b7594104013b5f632c8a39e53b271847b96eb5ac7eea900605338", restore["sha256"]),
                     (previous.PREFIX_PLAN["sha256"], ACCEPTED["sha256"]),
                     ("EIGHTH_PREFIX_READER_PLAN.json", Path(ACCEPTED["path"]).name)):
        book = one(book, old, new)
    book = book.replace("ninth-parent-", "tenth-parent-").replace("ninth-checkpoint", "tenth-checkpoint")
    book = one(book, "private ninth epoch 143 node", "private tenth epoch 143 node")
    funding = member(PRIOR, "compiler_funding.py").decode()
    need(funding.count("ninth143_compiler_roster") == 2, "different inherited compiler price entry")
    funding = funding.replace("ninth143_compiler_roster", "tenth143_compiler_roster")
    program = {"__name__": "tenth_compiler_fixture", "__file__": str(DEST / "book.py")}
    exec(compile(book, program["__file__"], "exec"), program)
    need(program["REVISION"] == REVISION and program["SCOPE"] == BASE
         and program["UNIT"].fullmatch("horizon-143-tenth-parent-123.service")
         and program["RAM"] == program["DISK"] == 6 << 30 and program["CPU"] == 1_000_000,
         "different qualified compiler allocation")
    api = runpy.run_path(str(program["PRICER"] / "stage.py"))
    verified = program["verify_source"](api, SOURCE)
    need(verified["bootstrap"] == restore and verified["predecessor"] == ACCEPTED
         and verified["worker"]["sha256"] == WORKER, "different exact tenth compile inputs")
    files = {"build.sh": script, "book.py": book.encode(), "compiler_funding.py": funding.encode()}
    details = dict(prior=PRIOR, inputs=verified, source_pair=pair_pin, source_checkout=str(SOURCE),
                   source_revision=REVISION, provider_api="tenth143_compiler_roster", compiler_executed=False)
    return files, details, record


def stage(files, details, recipe_record):
    repo = HERE.parents[1]
    entry = Path(__file__).resolve()
    rev = git(repo, "log", "-1", "--format=%H", "HEAD", "--", str(entry)).decode().strip()
    git(repo, "merge-base", "--is-ancestor", rev, "origin/account-updates")
    need(entry.read_bytes() == git(repo, "show", f"{rev}:{entry.relative_to(repo)}"),
         "unpublished tenth compiler control")
    recipe_pin = stage_recipe(BASE, files["build.sh"], recipe_record)
    directory = BASE / "parent-operator-source-v1"
    directory.mkdir(mode=0o700, exist_ok=True)
    for name, body in files.items():
        persist(directory / name, body)
    package = shared.seal(DEST, {name: (directory / name, 0o555 if name == "build.sh" else 0o444) for name in files},
                          BASE / "PARENT_COMPILER_OPERATOR_PLAN.json")
    return save(BASE / "PARENT_COMPILER_OPERATOR.json", dict(details, package=package, recipe=recipe_pin, revision=rev))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "stage"))
    options = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the compiler receipt owner")
    os.umask(0o077)
    files, details, recipe_record = controls()
    print(json.dumps(stage(files, details, recipe_record) if options.mode == "stage" else details,
                     sort_keys=True), flush=True)
