"""Prepare a new private replay of Bank 73,265,924 with traversable index projections."""

import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch162_split_scratch")]
import checkpoint169_registration as original
from following_prepare import git, need
from projection_seed import repair_layout
from second_interval import seal

OLD = original.ROUTE.base
NEW = OLD.with_name("epoch169-from-73265924-20261128-v2")
UNIT = original.ROUTE.unit.replace("-v1.", "-v2.")
FIELD = original.ROUTE.field + "_retry"
KEY = original.KEY + "_retry"
ACCOUNT = original.ACCOUNT + "_retry"
IID = "0dcc2ef183a14d65843335d8817498f1"
OP = NEW / "operator-48-v1"
OLD_INTERFACE = dict(path=str(OLD/"INTERFACE_48.json"),sha256="6e9dba41a66b83ac3fb9e6f52e1a58a4e7afe6391e4caec1651d167fe6b0e45a")
def receipt(name, digest):
    return dict(path=str(OLD/"split-v1"/(name+".json")), sha256=digest)

CLOSED = receipt("TERMINAL","53f863540175a9f8a92e9d302f33dbd07d928c56437630f5067be55310482d96")
HELD = receipt("HELD_OWNER","6596cb02fbbd83ebb854634de1778f54e681998a352712c5d2fca7f1bc696f7d")
GRANT = receipt("GRANT","63d39a147422298926ed2c4b72b4fa3e211547de1c5002b8ba422b9749a6699f")
LEASE = receipt("LEASE","a2c502e2ca13a2c910ca5f2ca7b37ddb2a01fe118b054ef65e153e7607224f3c")
INCIDENT = dict(path=str(OLD/"FIRST_PROGRESS_CLOSED_0dcc2ef1.json"),sha256="8345692668d41eb47d861862371e14b36f46ebeee90a8eabdc4e21a98559b1d0")

def move(text):
    return (text.replace("169-from-73265924-20261128-v1","169-from-73265924-20261128-v2")
            .replace(original.ROUTE.alias,original.ROUTE.alias.replace("-v1","-v2")))

def closure():
    old=original.Contract(OLD_INTERFACE["sha256"],"8a2bc240e1d5d6ee5c1db248bb363dc29d46334d4307d2224a6fae6c672f1f02")
    info=old.info
    adapter=runpy.run_path(info["reader"]["path"])
    l=adapter["api"]()
    failed,actor,grant,lease,incident=map(l.bound,(CLOSED,HELD,GRANT,LEASE,INCIDENT))
    image=l.IMAGE.lstat()
    need(failed["held"]==grant["held"]==incident["held"]==HELD and incident["grant"]==GRANT
         and grant["iid"]==incident["invocation"]==actor["producer_invocation_id"]==IID
         and l.bound(actor["intent"])["lease"]==LEASE and lease["donor"]==info["previous_lease"]
         and failed["pid1"]==adapter["native_end"](l,actor) and failed["pid1"]["EXIT_STATUS"]=="1"
         and incident["blocks"]==0 and not incident["transactions_proven"] and not incident["wrote_canonical"]
         and "compact-indexes/169: Permission denied" in incident["error"]["MESSAGE"]
         and not any(failed[k] for k in ("private_checkpoint_matched","complete_epoch","canonical_writes","resource_credit_bytes"))
         and l.IMAGE.resolve(strict=True)==l.IMAGE and image.st_uid==0 and image.st_nlink==1
         and stat.S_ISREG(image.st_mode) and not image.st_mode&0o222 and image.st_size==4<<30
         and failed["image_path"]==str(l.IMAGE) and failed["image"]==actor["mounts"]["image"]==[image.st_dev,image.st_ino,image.st_size]
         and not subprocess.check_output(["/usr/sbin/losetup","-j",str(l.IMAGE)]).strip(),"different failed epoch 169 booking or image")
    for unit in (l.UNIT,l.TIMER,l.TIMER.replace(".timer",".service")):
        m=l.manager(unit)
        need(m["ActiveState"] in ("failed","inactive") and m.get("MainPID","0")==m.get("ControlPID","0")=="0"
             and not m["Job"] and not m.get("ControlGroup"),"failed 169 producer or guard is occupied")
    return old,dict(interface=OLD_INTERFACE,terminal=CLOSED,held=HELD,grant=GRANT,lease=LEASE,
                    invocation=IID,first_progress_closure=INCIDENT,image=failed["image"],image_path=str(l.IMAGE),
                    resource_credit_bytes=0)

def prepare(revision):
    need(os.geteuid()==0 and __debug__,"validated root context required")
    repo=HERE.parents[1]
    git(repo,"merge-base","--is-ancestor",revision,"origin/account-updates")
    for p in (Path(__file__).resolve(),HERE.parent/"horizon_epoch162_split_scratch/projection_seed.py",
              HERE.parent/"horizon_epoch162_split_scratch/layout.py",Path(original.__file__)):
        need(git(repo,"show",revision+":"+str(p.relative_to(repo)))==p.read_bytes(),"unpublished "+p.name)
    preceding,failure=closure()
    info=preceding.info
    l=runpy.run_path(str(original.ROUTE.pkg/"layout.py"))
    pin=original.frozen(NEW/"static-proof-v1/NATIVE_GUARD_VALIDATED.json")
    native=l["bound"](pin)
    need(native["seal"]==original.frozen(NEW/"static-v1/deployment-seal-receipt.json")
         and native["guard"]==original.frozen(NEW/"static-v1/guard") and native["hold"]==original.frozen(NEW/"static-v1/hold")
         and [r["exit"] for r in native["cases"]]==[0,1,1,1,1,1],"wrong native retry scope")
    old=l["scope"]()
    rows=l["sources"]()
    profile=json.loads(move(json.dumps(old["profile"])))
    for row,prev in zip(profile["readonly_projections"],rows,strict=True):
        if prev["source"]==info["gate"]["path"]:
            row.update(source=native["hold"]["path"],identity=l["identity"](native["hold"]["path"]))
        elif prev["source"]!=str(OLD/"barrier"):
            row["source"]=prev["source"]
    save=l["save"]
    history=save(NEW/"FAILED_ATTEMPT.json",failure,0o400)
    scope=dict(old,schema="horizon-private-169-checkpoint-73265924-retry-v2",unit=UNIT,source_commit=revision,
               profile=profile,failed_attempt=history,first_hourly_gate=native["hold"],first_hourly_guard=native["guard"],
               native_source=l["bound"](original.frozen(NEW/"static-v1/SOURCE.json"))["source_commit"],
               guard_deployment=native["seal"],native_guard_validation=pin)
    sr=save(NEW/"SCOPE_48.json",scope,0o400)
    members={}
    source=NEW/"operator-source";source.mkdir(mode=0o700,exist_ok=True)
    need(source.resolve(strict=True)==source and source.stat().st_uid==0 and not source.stat().st_mode&0o077,"untrusted operator stage")
    for member in l["bound"](info["provider"])["members"]:
        name=member["name"]
        if not name.endswith(".py"):
            continue
        p=original.ROUTE.pkg/name
        need(l["digest"](p)==member["sha256"] and p.parent==original.ROUTE.pkg,"changed prior operator")
        text=move(p.read_text())
        if name=="layout.py":
            text=repair_layout(text).replace(info["scope"]["sha256"],sr["sha256"]).replace(info["guard"]["sha256"],native["guard"]["sha256"])
        if name in ("launch.py","status169.py"):
            text=text.replace(original.KEY+"_",KEY+"_").replace(original.ACCOUNT+"_",ACCOUNT+"_")
            text=text.replace(original.KEY.upper()+"_ENROLLMENT",KEY.upper()+"_ENROLLMENT")
            text=text.replace("checkpoint-73265924-fleet-price-v1","checkpoint-73265924-retry-fleet-price-v1")
        if name=="status169.py":
            text=text.replace('FIELD = "'+original.ROUTE.field+'"','FIELD = "'+FIELD+'"')
            mark='    end = l.bound(model["previous"])'
            need(text.count(mark)==1,"changed private checkpoint reader")
            text=text.replace(mark,'''    failed = l.bound(model["failed_attempt"])
    old_row = fleet.get("current_private169_from_73265924")
    terminal = l.bound(failed["terminal"])
    l.need(old_row and old_row["phase"] == "terminal" and old_row["unit"]["Id"] == l.bound(failed["held"])["producer_unit"]
           and old_row["producer_invocation_id"] == failed["invocation"] and old_row["held_owner"] == terminal["held"] == failed["held"]
           and old_row["terminal"] == terminal["pid1"] and not terminal["private_checkpoint_matched"], "unclosed 169 predecessor")
'''+mark)
        compile(text,name,"exec")
        save(source/name,text.encode())
        members[name]=(source/name,0o444)
    need(set(members)=={"layout.py","launch.py","status169.py","terminal_bank.py","close.py"},"incomplete retry operator")
    save(source/"ORIGIN.json",dict(scope=sr,revision=revision,native=pin,prior=OLD_INTERFACE,closed=history))
    members["ORIGIN.json"]=(source/"ORIGIN.json",0o444)
    deployed=seal(members,OP,save,plan_root=NEW)
    observed=runpy.run_path(str(OP/"layout.py"))
    plan=observed["guard_plan"]("1"*32,observed["MIN_FLOOR"])
    need(plan==l["pinned"](NEW/"static-proof-v1/exact.json")[0] and observed["sources"]()==profile["readonly_projections"]
         and observed["UNIT"]==UNIT and observed["RUN"]!=l["RUN"] and observed["IMAGE"]!=l["IMAGE"]
         and observed["DATA"]==NEW/"split-v1" and observed["GUARDS"]==NEW/"guard-receipts"
         and observed["ALLOW"]==NEW/"barrier/allow" and observed["profile"](44)==l["profile"](44)
         and "--unit="+UNIT in observed["producer_argv"](44,scope,observed["sources"]()),"different retry mount, unit or guard")
    return save(NEW/"INTERFACE_48.json",dict(info,field=FIELD,unit=UNIT,scope=sr,provider=deployed,
                reader=original.frozen(OP/"status169.py"),gate=native["hold"],guard=native["guard"],
                guard_validation=pin,failed_attempt=history,failed_terminal=CLOSED,prior_interface=OLD_INTERFACE),0o400)

if __name__=="__main__":
    print(json.dumps(prepare(sys.argv[1])),flush=True)
