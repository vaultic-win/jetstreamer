"""Prepare the native sixth-parent compiler launcher from the fifth booked operator."""
import argparse
import ast
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sixth143_parent as parent
from sixth143_inputs import BASE, PAIR, git, need, read, reference, save, seal
from closed_successor import persist

DEST = BASE / "parent-operator-v1"
BUILD_SEAL = "7853084d3d1fff93164df1dba577f69e1be4e0fa0a525ad2e2ddd9e419e696ee"
BOOTSTRAP = "907dd99f33103e44c6c2225b85e29cd8b7637bda9341a83ecfe986e1257bedd2"
PREFIX_PLAN = "fe4a1224d93ec6509891608779b98ab5e76eeac6cd317bfe294ae3105ed372cd"
WORKER = "2cca500106d274ebfbbc8c5bfa0e6e8343cd5e41003f9e82c93282800732d8c8"
SOURCE = Path("/home/sol/.jetstreamer-private/epoch143-sixth-prep-20261130.A3ZeR11T/compiler-source")


def member(package, name):
    manifest = read(package)
    folder = Path(package["path"]).parent
    row, = [item for item in manifest["members"] if item["name"] == name]
    path = folder / name
    pin = reference(path)
    need(manifest["destination"] == str(folder) and row["sha256"] == pin["sha256"]
         and path.lstat().st_uid == 0 and not path.lstat().st_mode & 0o222, "different sealed " + name)
    return path.read_bytes()


def controls():
    recipe = dict(path=str(parent.DEST / "deployment-seal-receipt.json"), sha256=BUILD_SEAL)
    operator = dict(path=str(parent.PRIOR / "deployment-seal-receipt.json"), sha256=parent.PRIOR_SEAL)
    build = member(recipe, "build.sh")
    expected, report = parent.render()
    need(build == expected and report["source_pair"] == PAIR, "different sixth build recipe")
    book = member(operator, "book.py").decode()
    funding = member(operator, "compiler_funding.py").decode()
    old = "    bootstrap = RT / 'epoch143-fifth-bootstrap-20261129-v1/VERIFIED_BOOTSTRAP.json'\n"
    before, _, rest = book.partition(old)
    end = '    worker = Path('
    discard, middle, after = rest.partition(end)
    need(middle == end and 'fourth-hourly-20261128-v1/retry-v4/terminal-capture-v1' in discard,
         "different predecessor inputs")
    book = before + "    bootstrap = SCOPE / 'VERIFIED_BOOTSTRAP.json'\n    previous = SCOPE / 'FIFTH_PREFIX_READER_PLAN.json'\n" + middle + after
    book = parent.one(book, "RT / 'epoch143-fifth-hourly-20261129-v1'", "RT / " + repr(BASE.name))
    book = parent.one(book, "SCOPE / 'parent-operator-v7'", "SCOPE / " + repr(DEST.name))
    book = parent.one(book, parent.PREVIOUS, parent.REVISION)
    book = parent.one(book, "4be50f49c0f6599bafa8ee436f174ede508673615c57364a29501a4a8f176f12", BOOTSTRAP)
    book = parent.one(book, "d6b85b99688895600620310d031018c1843e897bfc1f5cb3ff1e3710251abc04", PREFIX_PLAN)
    book = book.replace("horizon-143-fifth-parent-", "horizon-143-sixth-parent-").replace("fifth-checkpoint", "sixth-checkpoint")
    book = parent.one(book, "private fifth epoch 143 node", "private sixth epoch 143 node")
    funding = funding.replace("compiler143_roster", "sixth143_compiler_roster")
    ast.parse(book)
    ast.parse(funding)
    program = {"__name__":"sixth_parent_fixture", "__file__":str(DEST / "book.py")}
    exec(compile(book, program["__file__"], "exec"), program)
    api = runpy.run_path(str(program["PRICER"] / "stage.py"))
    inputs = program["verify_source"](api, SOURCE)
    need(program["SCOPE"] == BASE and program["OP"] == DEST and program["REVISION"] == parent.REVISION
         and program["UNIT"].fullmatch("horizon-143-sixth-parent-123.service")
         and not program["UNIT"].fullmatch("horizon-143-fifth-parent-123.service")
         and program["RAM"] == program["DISK"] == 6 << 30 and program["CPU"] == 1_000_000
         and {name: pin["sha256"] for name, pin in inputs.items()} ==
             {"bootstrap": BOOTSTRAP, "predecessor": PREFIX_PLAN, "worker": WORKER},
         "wrong compiler scope or verified inputs")
    return {"book.py": book.encode(), "compiler_funding.py": funding.encode(), "build.sh": build}, dict(
        prior=operator, recipe=recipe, inputs=inputs, source_checkout=str(SOURCE), source_revision=parent.REVISION,
        provider_api="sixth143_compiler_roster", compiler_executed=False)


def stage():
    files, details = controls()
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for source in (Path(__file__), Path(parent.__file__)):
        need(git(repo, "show", revision+":"+str(source.relative_to(repo))) == source.read_bytes(),
             "unpublished compiler control " + source.name)
    staging = BASE / "parent-operator-source-v1"
    staging.mkdir(mode=0o700, exist_ok=True)
    for name, body in files.items():
        persist(staging/name, body)
    package = seal(DEST, {n:(staging/n,0o555 if n=="build.sh" else 0o444) for n in files},
                   BASE / "PARENT_COMPILER_OPERATOR_PLAN.json")
    return save(BASE / "PARENT_COMPILER_OPERATOR.json", dict(details, package=package, revision=revision))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "stage"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0, "requires access to sealed evidence")
    result = controls()[1] if args.mode == "check" else stage()
    print(json.dumps(result))
