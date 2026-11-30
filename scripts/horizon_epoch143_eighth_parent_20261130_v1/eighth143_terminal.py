"""Attach the qualified PID1 outcome handlers to the genuine eighth 143 invocation after guarded progress."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import eighth143_compiler as compiler
import eighth143_writer as writer
import seventh143_terminal as old
from eighth143_inputs import IID as PREDECESSOR, need, read, save, seal
from sixth143_launch_members import sealed_member
from sixth143_terminal import HELPERS
from eighth143_inputs import ACTOR as PRECEDING_ACTOR
from following_prepare import git
from stage_adjacent_hourly170 import frozen
from closed_successor import persist

BASE=writer.BASE
UNIT="horizon-qualify-143-eighth-hourly-20261130-v1.service"
PACKAGE=dict(path=str(old.BASE/"terminal-operator-v1/deployment-seal-receipt.json"),
             sha256="3861c6c52a14cd979efffc82b39c6de17aece762e5b65dff1e339b9088dd2693")
PRECEDING_PROGRESS="ad92ca766da7d8ef793d3c69bc8e1d50c18c2a503567ddf2ae10e26153fb251a"


def programs(invocation,actor,progress):
    need(re.fullmatch("[0-9a-f]{32}",invocation) and int(invocation,16) and invocation!=PREDECESSOR,
         "different eighth producer")
    files={}
    for name in ("arm_seventh143_terminal.py","seventh143_terminal_event.py"):
        raw=compiler.member(PACKAGE,name)
        text=raw.decode()
        if name.startswith("arm_"):
            old_path=re.search(r"(?m)^sys.path\[:0\]=\[str\(HERE\),([^\n]+)\]$",text)
            need(old_path,"missing terminal helper path")
            # Hold the helper path until the genuine interval names have been advanced.
            text=writer.one(text,old_path[0],"sys.path[:0]=[str(HERE),__EIGHTH_HELPERS__]")
            text=writer.one(text,PRECEDING_ACTOR["sha256"],actor["sha256"])
            text=writer.one(text,PRECEDING_PROGRESS,progress["sha256"])
        else:
            text=writer.one(text,PREDECESSOR,invocation)
        text=text.replace("seventh","eighth")
        if name.startswith("arm_"):
            text=writer.one(text,"__EIGHTH_HELPERS__",repr(str(HELPERS)))
        new=name.replace("seventh","eighth")
        compile(text,new,"exec")
        files[new]=text.encode()
    return files


def arm():
    actor=frozen(BASE/"HELD_OWNER.json")
    progress=frozen(BASE/"FIRST_PROTECTED_PROGRESS.json")
    contract=frozen(BASE/"contract-v1/LAUNCH_PROFILE.json")
    record,observed,launch=read(actor),read(progress),read(contract)
    invocation=record["producer_invocation_id"]
    need(record["unit"]==launch["unit"]==UNIT and record["contract"]==contract and launch["predecessor_iid"]==PREDECESSOR
         and launch["prefix_acceptance"]["sha256"]==writer.prefix.reference(writer.prefix.READER.acceptance)["sha256"]
         and (launch["bootstrap_slot"],launch["start_slot"],launch["last_slot"])==(61_825_621,61_825_622,61_827_172)
         and observed["held_owner"]==actor and observed["producer_pid"]==record["producer_pid"]
         and observed["producer_invocation_id"]==invocation and observed["transactions"]>0
         and launch["start_slot"]<=observed["slot"]<=observed["last_requested_slot"]==launch["last_slot"]
         and observed["guard_before"] and observed["guard_after"] and not observed["archive_publication_authorized"],
         "different eighth replay, predecessor or first protected progress")
    files=programs(invocation,actor,progress)
    repo=HERE.parents[1]
    paths=[Path(__file__).resolve(),Path(old.__file__).resolve(),Path(compiler.__file__).resolve()]
    names=[str(p.relative_to(repo)) for p in paths]
    rev=git(repo,"log","-1","--format=%H","HEAD","--",*names).decode().strip()
    git(repo,"merge-base","--is-ancestor",rev,"origin/account-updates")
    for p,name in zip(paths,names,strict=True):
        need(git(repo,"show",rev+":"+name)==p.read_bytes(),"unpublished eighth terminal source "+name)
    stage=BASE/"terminal-deployment-source-v1"
    stage.mkdir(mode=0o700,exist_ok=True)
    need(stage.resolve(strict=True)==stage and stage.stat().st_uid==0 and not stage.stat().st_mode&0o077,
         "different terminal staging directory")
    source=save(stage/"SOURCE.json",dict(revision=rev,templates=PACKAGE,unit=UNIT,invocation=invocation,
                                          actor=actor,progress=progress,contract=contract))
    members={"SOURCE.json":(Path(source["path"]),0o444)}
    for name,raw in files.items():
        persist(stage/name,raw)
        members[name]=(stage/name,0o444)
    packet=seal(BASE/"terminal-operator-v1",members,stage/"PLAN.json")
    application=sealed_member(packet,"arm_eighth143_terminal.py")
    result=subprocess.check_output([sys.executable,"-IB",application["path"]],text=True)
    armed=frozen(BASE/"terminal-capture-v1/ARMED.json")
    body=read(armed)
    need(json.loads(result.splitlines()[-1])==armed and body["producer"]["InvocationID"]==invocation
         and body["bindings"]["actor"]==actor and body["bindings"]["progress"]==progress
         and body["producer_restarted"] is body["archive_publication_authorized"] is False,
         "different eighth terminal binding")
    return armed


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("templates","arm"))
    args=cli.parse_args()
    os.umask(0o077)
    need(os.geteuid()==0 and __debug__,"use the receipt owner")
    answer=sorted(programs("a"*32,{"sha256":"b"*64},{"sha256":"c"*64})) if args.mode=="templates" else arm()
    print(json.dumps(answer))
