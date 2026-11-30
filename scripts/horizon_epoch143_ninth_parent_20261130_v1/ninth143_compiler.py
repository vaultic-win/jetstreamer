"""Prepare the ninth epoch 143 parent compiler from its qualified eighth operator and ninth recipe."""
import argparse
import ast
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ninth143_parent as parent
import ninth143_predecessor as previous
import eighth143_compiler as old
from sixth143_compiler import member, WORKER
from sixth143_parent import one
from ninth143_inputs import BASE, DEST as BOOTSTRAP_DIR, git, need, read, reference, save, seal
from closed_successor import persist

DEST = BASE / "parent-operator-v1"
SOURCE = BOOTSTRAP_DIR / "compiler-source"
RECIPE = dict(path=str(BASE/"parent-build-recipe-v1/deployment-seal-receipt.json"),
              sha256="f7df0e49dafc637b74d71faaa503a0e2a47514852e955cdbfdbb0a0b18b60502")
PRIOR = dict(path=str(old.DEST/"deployment-seal-receipt.json"),
             sha256="2e62ad8be718b3c9dfa954af830ef7e719e1e3517c99f59786e173079b5ec06c")
PREFIX_PLAN = dict(path=str(previous.PLAN),sha256="9d6374e9ee892ef1589b343f9a0a6750b866f6a43dc4afb987ebf302d896366b")


def inputs():
    restore = reference(BASE/"VERIFIED_BOOTSTRAP.json")
    custody = read(restore)
    pair = read(previous.PAIR)
    prep = read(PREFIX_PLAN)
    need(pair == previous.incoming.source_pair() and prep == previous.plan()
         and prep["producer"] == previous.ACTOR and prep["invocation"] == previous.IID
         and custody["pair"] == previous.PAIR and not custody["publication_authorized"],
         "different ninth source or eighth reader plan")
    needed = previous.shared.custody(previous.shared.adapter(),pair,read(pair["bootstrap"]),
                                     custody["intent"],previous.INTAKE)
    need(needed==restore, "different verified ninth bootstrap")
    return restore, previous.PAIR


def programs(bootstrap_sha):
    build, proof = parent.render()
    need(build == member(RECIPE,"build.sh") and proof["source_pair"] == previous.PAIR, "different ninth parent recipe")
    book = member(PRIOR,"book.py").decode()
    for prior, new in ((old.BASE.name,BASE.name),(old.parent.REVISION,parent.REVISION),
                       ("05fd099c91934d7a30c7672e6e3dc82ec015d3f708e9f425ad77b47b03835fed",bootstrap_sha),(old.PREFIX_PLAN["sha256"],PREFIX_PLAN["sha256"]),
                       ("SEVENTH_PREFIX_READER_PLAN.json",PREFIX_PLAN["path"].rsplit("/",1)[1])):
        book = one(book,prior,new)
    book = book.replace("horizon-143-eighth-parent-", "horizon-143-ninth-parent-").replace("eighth-checkpoint","ninth-checkpoint")
    book = one(book,"private eighth epoch 143 node","private ninth epoch 143 node")
    funding = member(PRIOR, "compiler_funding.py").decode().replace("eighth143_compiler_roster","ninth143_compiler_roster")
    need("ninth143_compiler_roster" in funding and "eighth143_compiler" not in funding, "wrong ninth price entrypoint")
    ast.parse(funding)
    program = {"__name__":"ninth_parent_fixture","__file__":str(DEST / "book.py")}
    exec(compile(book,program["__file__"],"exec"),program)
    need(program["REVISION"] == parent.REVISION and program["SCOPE"] == BASE and program["OP"] == DEST
         and program["UNIT"].fullmatch("horizon-143-ninth-parent-123.service")
         and not program["UNIT"].fullmatch("horizon-143-eighth-parent-123.service")
         and program["RAM"] == program["DISK"] == 6<<30 and program["CPU"] == 1_000_000,
         "different compiler allocation or identity")
    return {"build.sh":build,"book.py":book.encode(),"compiler_funding.py":funding.encode()},program


def controls():
    bootstrap, accepted = inputs()
    files, program = programs(bootstrap["sha256"])
    api = runpy.run_path(str(program["PRICER"] / "stage.py"))
    verified = program["verify_source"](api,SOURCE)
    need(verified["bootstrap"] == bootstrap and verified["predecessor"] == PREFIX_PLAN
         and verified["worker"]["sha256"] == WORKER, "different exact ninth compile inputs")
    return files,dict(prior=PRIOR,recipe=RECIPE,inputs=verified,source_pair=accepted,
                      source_checkout=str(SOURCE),source_revision=parent.REVISION,
                      provider_api="ninth143_compiler_roster",compiler_executed=False)


def stage():
    files, details = controls()
    repo = HERE.parents[1]
    paths = [Path(m.__file__).resolve() for m in (sys.modules[__name__],parent,previous,old)]
    names = [str(p.relative_to(repo)) for p in paths]
    rev = git(repo,"log","-1","--format=%H","HEAD","--",*names).decode().strip()
    git(repo,"merge-base","--is-ancestor",rev,"origin/account-updates")
    for path,name in zip(paths,names,strict=True):
        need(git(repo,"show",rev+":"+name) == path.read_bytes(),"unpublished ninth compiler control "+name)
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
