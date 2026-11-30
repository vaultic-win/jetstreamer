"""Prepare the seventh epoch 143 parent compiler from its qualified sixth operator and seventh recipe."""
import argparse
import ast
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import seventh143_parent as parent
import seventh143_predecessor as previous
import sixth143_compiler as old
from seventh143_inputs import BASE, DEST as BOOTSTRAP_DIR, git, need, read, reference, save, seal
from closed_successor import persist

DEST = BASE / "parent-operator-v1"
SOURCE = BOOTSTRAP_DIR / "compiler-source"
RECIPE = dict(path=str(BASE/"parent-build-recipe-v1/deployment-seal-receipt.json"),
              sha256="ad193e4c1c7b3deb770f695688a0ab4c4c5c86e178aa87cff223955883d4e51e")
PRIOR = dict(path=str(old.DEST/"deployment-seal-receipt.json"),
             sha256="caad2e73f28f943ab17cb4d663ac71cddc65b669a1366ebae8b2facd20d90e6b")
PREFIX_PLAN = dict(path=str(previous.PLAN),sha256="ea81f85ca1287a4d707d74b28fd0d7ef1ec7548844e86d3737139b52c23a8c18")


def inputs():
    checked = reference(BASE/"SEVENTH_VERIFIED_INPUTS.json")
    ready = read(checked)
    restore = ready["source_restore"]
    local = read(restore)
    pair = read(previous.PAIR)
    need(ready["schema"] == "anza-epoch143-seventh-verified-inputs-v1" and ready["source_pair"] == previous.PAIR
         and ready["predecessor_reader_plan"] == PREFIX_PLAN and read(PREFIX_PLAN) == previous.plan()
         and ready["predecessor_acceptance"] == reference(previous.READER.acceptance)
         and ready["sixth_native_drain"] == reference(previous.DRAIN)
         and ready["sixth_terminal"] == read(ready["sixth_native_drain"])["closure"]["native"]
         and ready["private_native_custody"] == local["local_native_custody"] and local["pair"] == previous.PAIR
         and read(pair["bootstrap"])["size"] == ready["local_file"]["size"]
         and not ready["publication_authorized"], "different seventh bootstrap or predecessor")
    return restore,checked


def programs(bootstrap_sha):
    build, proof = parent.render()
    need(build == old.member(RECIPE,"build.sh") and proof["source_pair"] == previous.PAIR, "different seventh parent recipe")
    book = old.member(PRIOR,"book.py").decode()
    for prior, new in ((old.BASE.name,BASE.name),(old.parent.REVISION,parent.REVISION),
                       (old.BOOTSTRAP,bootstrap_sha),(old.PREFIX_PLAN,PREFIX_PLAN["sha256"]),
                       ("FIFTH_PREFIX_READER_PLAN.json",PREFIX_PLAN["path"].rsplit("/",1)[1])):
        book = old.parent.one(book,prior,new)
    book = book.replace("horizon-143-sixth-parent-", "horizon-143-seventh-parent-").replace("sixth-checkpoint","seventh-checkpoint")
    book = old.parent.one(book,"private sixth epoch 143 node","private seventh epoch 143 node")
    funding = old.member(PRIOR, "compiler_funding.py").decode().replace("sixth143_compiler_roster","seventh143_compiler_roster")
    need("seventh143_compiler_roster" in funding and "sixth143_compiler" not in funding, "wrong seventh price entrypoint")
    ast.parse(funding)
    program = {"__name__":"seventh_parent_fixture","__file__":str(DEST / "book.py")}
    exec(compile(book,program["__file__"],"exec"),program)
    need(program["REVISION"] == parent.REVISION and program["SCOPE"] == BASE and program["OP"] == DEST
         and program["UNIT"].fullmatch("horizon-143-seventh-parent-123.service")
         and not program["UNIT"].fullmatch("horizon-143-sixth-parent-123.service")
         and program["RAM"] == program["DISK"] == 6<<30 and program["CPU"] == 1_000_000,
         "different compiler allocation or identity")
    return {"build.sh":build,"book.py":book.encode(),"compiler_funding.py":funding.encode()},program


def controls():
    bootstrap, accepted = inputs()
    files, program = programs(bootstrap["sha256"])
    api = runpy.run_path(str(program["PRICER"] / "stage.py"))
    verified = program["verify_source"](api,SOURCE)
    need(verified["bootstrap"] == bootstrap and verified["predecessor"] == PREFIX_PLAN
         and verified["worker"]["sha256"] == old.WORKER, "different exact seventh compile inputs")
    return files,dict(prior=PRIOR,recipe=RECIPE,inputs=verified,verified_inputs=accepted,
                      source_checkout=str(SOURCE),source_revision=parent.REVISION,
                      provider_api="seventh143_compiler_roster",compiler_executed=False)


def stage():
    files, details = controls()
    repo = HERE.parents[1]
    paths = [Path(m.__file__).resolve() for m in (sys.modules[__name__],parent,previous,old)]
    names = [str(p.relative_to(repo)) for p in paths]
    rev = git(repo,"log","-1","--format=%H","HEAD","--",*names).decode().strip()
    git(repo,"merge-base","--is-ancestor",rev,"origin/account-updates")
    for path,name in zip(paths,names,strict=True):
        need(git(repo,"show",rev+":"+name) == path.read_bytes(),"unpublished seventh compiler control "+name)
    stage_dir = BASE/"parent-operator-source-v1"
    stage_dir.mkdir(mode=0o700,exist_ok=True)
    for name,body in files.items():
        persist(stage_dir/name,body)
    package = seal(DEST,{n:(stage_dir/n,0o555 if n=="build.sh" else 0o444) for n in files},
                   BASE/"PARENT_COMPILER_OPERATOR_PLAN.json")
    return save(BASE/"PARENT_COMPILER_OPERATOR.json",dict(details,package=package,revision=rev))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("templates","check","stage"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__,"use the private receipt owner")
    if args.mode == "templates":
        files, _ = programs("a"*64)
        result = dict(recipe=RECIPE,prior=PRIOR,templates=sorted(files),executed=False)
    else:
        result = controls()[1] if args.mode == "check" else stage()
    print(json.dumps(result),flush=True)
