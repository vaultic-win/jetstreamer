"""Prepare the seventh epoch 170 terminal collector from its proven direct predecessor."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import prepare_73807326_custody as prepare
from closed_successor import persist
from following_prepare import git, need, read, reference, save, seal

ROOT = prepare.reader.ROOT
HANDOFF = dict(path=str(ROOT/"READER_CONTROL_HANDOFF.json"),
               sha256="1b57b980536a917157f4a4463ea3bd68a468381ec1ccfa91e2805389fe9169d9")
PRIOR = prepare.previous.ROOT/"terminal-control-v1/closed.py"
PRIOR_SHA = "c28dfa456d0058d975bf636418327cdc9bb2264487a13d5c55c779fd7d7719e6"


def members():
    handoff = read(HANDOFF)
    reader = ROOT/"reader-control-v1/custody.py"
    receipt = read(handoff["package"])
    (member,) = receipt["members"]
    guard = HERE/"after_ram170_drain.py"
    need(handoff["bindings"] == prepare.reader.bindings() and Path(receipt["destination"]) == reader.parent
         and member["name"] == reader.name and member["sha256"] == reference(reader)["sha256"]
         and reference(PRIOR)["sha256"] == PRIOR_SHA and reference(guard)["sha256"] ==
         "8872f02627c1e4ae29899b1cc0c3f62ac20d1129978b5fc9402034a5a590bdf8",
         "different direct predecessor, active reader or timer validator")
    code = prepare.replace(PRIOR.read_text(), repr(str(prepare.CONTROL)), repr(str(reader)))
    code = prepare.replace(code, "[73_800_728,73_807_326]", "[73_807_326,73_814_094]")
    code = prepare.replace(code, 'row=full["hourly170_from_73800728_accounting"]',
                           'row=full["hourly170_from_73807326_accounting"]')
    compile(code,"closed.py","exec")
    return code.encode(),guard


def stage():
    rev = prepare.source_revision()
    repo = HERE.parents[1]
    code,guard = members()
    for file in (Path(__file__).resolve(),guard):
        need(git(repo,"show",rev+":"+str(file.relative_to(repo))) == file.read_bytes(),
             "unpublished terminal source "+file.name)
    work = ROOT/"terminal-control-source-v1"
    work.mkdir(mode=0o700,exist_ok=True)
    program = work/"closed.py"
    persist(program,code)
    package = seal(ROOT/"terminal-control-v1",{"closed.py":(program,0o444),"guard.py":(guard,0o444)},work/"SEAL_PLAN.json")
    return save(ROOT/"TERMINAL_CONTROL_HANDOFF.json",dict(revision=rev,package=package,reader=HANDOFF,previous=reference(PRIOR)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("check","seal"))
    args = parser.parse_args()
    need(os.geteuid()==0 and __debug__,"use the private terminal custody owner")
    os.umask(0o077)
    print(json.dumps(dict(compiled_bytes=len(members()[0])) if args.mode=="check" else stage()))
