"""Qualify and issue the shared price with owner-specific held-guard comparisons."""
import argparse
import ast
import fcntl
from hashlib import sha256
from copy import deepcopy
import json
import os
from pathlib import Path
import runpy
import sys
import time

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent/'horizon_epoch170_checkpoint_suffix'),
                str(HERE.parent/'horizon_epoch143_bounded_entry_20261126_v1/writer')]
from following_prepare import git, need, read, reference, save, seal
from stage_adjacent_hourly170 import LOCK, PRICES, persist_members
from derive143_bootstrap_retry import read_package
from qualify_adjacent_hourly170 import overlay

PARENT = dict(path=str(PRICES/"issued-price-v62/deployment-seal-receipt.json"),
              sha256="807a2a9a4d07f49fe0143b8ec71be9fe432ca33b820ef660ed165b5067862714")
OLD, NEW = Path(PARENT["path"]).parent, PRICES/"issued-price-v63"
RT = PRICES.parent
CASE169 = dict(path=str(RT/"epoch169-from-73272879-20261128-v1/CHECKPOINT169_73272879_PRICE_DECLINED_postguard_1795907832254658417.json"),
               sha256="f0a1fb1ab4427e8969b1c111096051e71e475cc45d3730b681090b1a352a2cff")
CASE170 = dict(path=str(RT/"epoch170-from-73794079-ram-20261128-v1/ROOT_POST_GUARD_DIAGNOSIS_1795908777239850052.json"),
               sha256="0478668049d45c4e9b8f106ef95cf695170811b55ac71f2cb60418d0fe8801a0")
OUT = RT/"epoch169-from-73272879-20261128-v2/independent-floor-v63"
NAME = "held_guard_floors.py"
LOAD = 'runpy.run_path(str(Path(__file__).with_name("held_guard_floors.py")))'
M = 1<<20


def revision():
    paths = [str(p.relative_to(REPO)) for p in (HERE/NAME,Path(__file__).resolve())]
    rev = git(REPO, "log", "-1", "--format=%H", "HEAD", "--", *paths).decode().strip()
    git(REPO, "merge-base", "--is-ancestor", rev, "origin/account-updates")
    for p in paths:
        need(git(REPO,"show",rev+":"+p) == (REPO/p).read_bytes(), "source differs from merged "+p)
    return rev


def members(rev):
    inherited = read_package(OLD, PARENT["sha256"])
    need(len(inherited)==81 and NAME not in inherited, "different shared price membership")
    files = {n:(b.replace(bytes(OLD),bytes(NEW)) if n.endswith(".py") else b, m)
             for n,(b,m) in inherited.items() if n!="SHA256SUMS"}
    files[NAME] = (HERE/NAME).read_bytes(),0o444
    def edit(name,old,new):
        raw,mode = files[name]
        need(raw.count(old.encode())==1,"changed accounting anchor "+name+" "+old[:70])
        files[name] = raw.replace(old.encode(),new.encode()),mode
    edit("capacity.py","'fourth143_account.py','fourth143_guard.py'", "'fourth143_account.py','fourth143_guard.py','"+NAME+"'")
    price = "price143_floor_retry.py"
    edit(price,"def protect(core,", "import runpy\nfrom pathlib import Path\n\n\ndef protect(core,")
    edit(price,"    checked = []","    checked = []\n    observed_guards = []")
    token='        checked.append(floor["minimum_free_bytes"])'
    edit(price,token,token+'\n        observed_guards.append((epoch, unit, invocation, floor["minimum_free_bytes"]))')
    token='    floor = max(9_470_567_509_909, quote["required_home"] - remaining, *checked)'
    edit(price,token,token+'\n    ordinary_floor = max(9_470_567_509_909, quote["required_home"]-remaining)')
    token="        floor = max(floor, live['floor'])"
    edit(price,token,token+'\n        ordinary_floor = max(ordinary_floor, live["floor"])')
    token='    required = max(quote["required_home"], floor + remaining)'
    edit(price,token,'    '+LOAD+'["start"](quote, observed_guards, ordinary_floor)\n'+token)
    name="third143_account.py"
    token="    required_home = max(whole['required_home'] + added_home, future_floor + runway)"
    edit(name,token,token+'\n    whole["held_guard_floor_comparisons"]["ordinary_third"] = max(whole["required_home"] - prior_runway + EVIDENCE, owner["floor"] if live(owner) else 0)')
    name="fifth162_runways.py"
    edit(name,'import os\n"""Reconcile','import runpy\nimport os\n"""Reconcile')
    token="    if successor['charged'] and successor['phase'] != 'terminal':"
    edit(name,token,'''    ordinary_floor = max(9_470_567_509_909, raw["guard_floor"], whole.get("epoch143_installed_guard_floor") or 0,
                         whole["guard_floor"]-runway143-runway169-runway170, whole["required_home"]-growth,
                         sibling-runway169-runway170-remaining)
    previous_required = max(whole["required_home"],whole["epoch143_protected_runway_required_home"],
                            whole["available_home"]-whole["home_margin"],
                            *(v for k,v in whole.items() if k.endswith("_joint_guard_requirement")))
    applies = any(row["charged"] and row["phase"] != "terminal" for row in (successor,fifth))
    '''+LOAD+'["joint"](whole, ordinary=ordinary_floor, previous_required=previous_required,\n        has_joint_requirement=applies, growth=growth, inclusive=floor)\n'+token)
    name="fourth143_account.py"
    token="    current_170=whole['hourly170_from_73794079_accounting']['actor']"
    edit(name,token,"    preceding_170_floor = floor170\n"+token)
    token="    whole['required_home']=checked['required_home']"
    edit(name,token,"    "+LOAD+'["fourth"](whole,inputs,checked,preceding_170_floor,current_170)\n'+token)
    hist = json.loads(files["SOURCE.json"][0])
    need(hist["hourly170_from_73794079_interface"] and hist["fourth_hourly143_contract"]
         and hist["checkpoint169_73272879_interface"] and hist["fifth162_exit_booking"],"absent incumbent")
    hist.update(revision=rev,prior_shared_price=PARENT,held_guard_comparisons=dict(source=rev,cases=[CASE169,CASE170]))
    files["SOURCE.json"] = (json.dumps(hist,sort_keys=True,indent=2)+"\n").encode(),0o444
    for name,(body,_) in files.items():
        if name.endswith(".py"):
            ast.parse(body,filename=name)
    return files


def make(stage, rev):
    files = members(rev)
    expected = {n:[sha256(b).hexdigest(),m] for n,(b,m) in files.items()}
    staged = persist_members(stage,files,OLD)
    result = seal(NEW,staged,stage/"PLAN.json")
    actual = {m["name"]:[m["sha256"],int(m["mode"],8)] for m in read(result)["members"]}
    need(actual==expected, "independent-floor issuer produced different members")
    return result,actual


def latest():
    return max(int(p.name[14:]) for p in PRICES.glob("issued-price-v*") if p.name[14:].isdigit()
               and (p/"deployment-seal-receipt.json").is_file())


def historical_cases(policy):
    evidence=[]
    for epoch,pin in ((169,CASE169),(170,CASE170)):
        refusal=read(pin)
        q=refusal if epoch==169 else refusal["exact"]
        whole=q["whole_roster"]
        row = (whole["checkpoint_169_73272879_accounting"]["owner"] if epoch==169
               else whole["hourly170_from_73794079_accounting"]["actor"])
        unit = row["unit"]["Id"] if isinstance(row["unit"],dict) else row["unit"]
        iid = row.get("invocation_id") or row["invocation"]
        guard = read(row["guard_plan"])
        installed=guard["minimum_free_bytes"]
        need((guard["unit"],guard["invocation_id"])==(unit,iid) and row["phase"]=="held"
             and not row["release"] and q["home_margin"]>0 and q["ram_margin"]>0,"different held event")
        fourth=whole["fourth_hourly_143_accounting"]
        inputs, geometry=fourth["inputs"], fourth["geometry"]
        extra=0 if epoch==169 else q["verification172"]["home"]+whole["fifth162_exit_recorder"]["home"]
        need(geometry["sibling_floor"]==installed+64*M and q["guard_floor"]==installed+64*M+extra
             and inputs["incumbent_floor"]==installed and inputs["protected"]>=installed, "unrelated recorded floor increase")
        # Use the exact issued pre-arm financial floor as an independent input in this recorded
        # transition fixture. Live quotes derive ordinary components from the current roster.
        pre=read(read(row["lease"])["prestart"]) if epoch==169 else read(dict(
            path=str(Path(pin["path"]).with_name("SUCCESSOR_HELD_FIT.json")),
            sha256="4f4a587f53a8fd1a3f069142c1979dfe0d5706f7ef15ba319f1f33ff59715ac3"))
        initial=pre["whole_roster"]["fourth_hourly_143_accounting"]["inputs"]["incumbent_floor"]
        old=dict(whole)
        others=[v for v in old["observed_sibling_guard_floors"] if v!=installed]
        need(len(others)==1 and len(others)+1==len(old["observed_sibling_guard_floors"]), "historical fixture changed")
        raw=old["base_169"]["native"]["observed_actors"]
        peer,=[v for v in raw if v["unit"]!=unit]
        policy["start"](old,[(peer["epoch"],peer["unit"],peer["invocation_id"],others[0]),(epoch,unit,iid,installed)],initial)
        old[policy["BASIS"]]["ordinary_third"]=initial
        total=inputs["prior_runway"]+sum(inputs["sibling_runways"])
        # Where the old joint requirement exactly dominated the reported total, reproduce
        # that branch using the archived pre-arm economic comparison. All inclusive figures
        # are required to reproduce the recorded fourth guard before comparing the candidate.
        parent_protected=min(inputs["protected"],initial+total) if inputs["protected"]==installed+total else inputs["protected"]
        policy["joint"](old,ordinary=initial,previous_required=parent_protected,has_joint_requirement=epoch==169,
                        growth=total,inclusive=installed)
        policy["fourth"](old,inputs,geometry,0,row if epoch==170 else None)
        basis=old[policy["BASIS"]]["comparisons"][unit]
        need(policy["compare"](old,unit,iid,installed,extra=extra)==installed and basis["inclusive"]==installed+64*M,
             "recorded repeated guard charge unresolved")
        # A raised independent commitment, low funds and a same-value sibling cannot be discounted.
        changed=dict(inputs)
        delta=512*M
        changed["protected"] += delta+total
        stronger=deepcopy(old)
        stronger[policy["BASIS"]]["previous_required"]=changed["protected"]
        realgeom=dict(geometry,sibling_floor=changed["protected"]-total+geometry["evidence"])
        realgeom["minimum_free"]=realgeom["sibling_floor"]
        policy["fourth"](stronger,changed,realgeom,0,row if epoch==170 else None)
        stronger["fifth162_simultaneous_runways"]=dict(old["fifth162_simultaneous_runways"],minimum_floor=realgeom["minimum_free"])
        need(policy["compare"](stronger,unit,iid,installed,extra=extra)>installed, "raised independent commitment was lost")
        evidence.append(dict(epoch=epoch,receipt=pin,actor=row["actor"],guard=row["guard_plan"],unit=unit,iid=iid,
                             installed=installed,prior_issued=q["guard_floor"],replayed_independent=basis["independent"],
                             extra=extra,remaining_home=q["home_margin"],remaining_ram=q["ram_margin"]))
    return evidence


def negatives(policy):
    # One of two equal floors cannot stand in for the other owner's guard.
    iid="1"*32
    unit="guard-a.service"
    floor=9_600_000_000_000
    sample={"observed_sibling_guard_floors":[floor,floor],
            "resource_credit_bytes":0,"fifth162_simultaneous_runways":{"minimum_floor":floor}}
    policy["start"](sample,[(169,unit,iid,floor),(170,"guard-b.service","2"*32,floor)],floor-500*M)
    policy["joint"](sample,ordinary=floor-300*M,previous_required=floor+200*M,has_joint_requirement=False,
                    growth=200*M,inclusive=floor)
    need(policy["compare"](sample,unit,iid,floor,extra=M)==floor+M,"equal installed sibling guard was omitted")
    for bad_iid,bad_floor in (("3"*32,floor),(iid,floor-1)):
        try:
            policy["compare"](sample,unit,bad_iid,bad_floor)
        except ValueError:
            continue
        raise ValueError("accepted foreign guard")
    return ["equally priced sibling retained","foreign invocation","different installed floor"]


def qualify(rev):
    need(latest()==62 and not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt"),
         "isolated P62 successor fixture required")
    temp=Path("/tmp")
    group=Path("/sys/fs/cgroup")/Path("/proc/self/cgroup").read_text().strip().split(":",2)[2].lstrip("/")
    from subprocess import check_output
    fs=os.statvfs(temp)
    opts=check_output(["findmnt","-n","-o","FSTYPE,OPTIONS","-T",temp],text=True).split()
    need((group/"memory.max").read_text().strip()==str(384*M) and (group/"memory.swap.max").read_text().strip()=="0"
         and (group/"cpu.max").read_text().split()==["50000","100000"] and opts[0]=="tmpfs" and "noswap" in opts[1].split(",")
         and fs.f_blocks*fs.f_frsize<=48*M, "unexpected QA envelope")
    before=runpy.run_path(str(OLD/"capacity.py"))["complete_roster"](False,active143_for_retry=True)
    scan=before["private_verification167"]
    loan=before["base_169"]["native"]["adjacent_169_effective_cap"]
    need(before["package"]==PARENT and scan and not before["resource_credit_bytes"] and loan["selected"]
         and not any(v["epoch"]==169 for v in before["base_169"]["native"]["observed_actors"])
         and before["checkpoint_169_73272879_accounting"]["phase"]=="terminal"
         and before["ram_margin"] >= 384*M+(3<<30) and before["home_margin"]>=128*M,
         "no room above the closed 169 compute booking and incumbent verification reservations")
    overlay(temp,PRICES)
    pin,values=make(temp/"source",rev)
    candidate=runpy.run_path(str(NEW/"capacity.py"))["complete_roster"](False,active143_for_retry=True)
    hist=read(reference(NEW/"SOURCE.json"))
    need(candidate["package"]==pin and candidate["writer"]==before["writer"] and candidate["fleet"]==before["fleet"]
         and hist["prior_shared_price"]==PARENT and not candidate["resource_credit_bytes"]
         and candidate["hourly170_from_73794079_accounting"]["actor"]==before["hourly170_from_73794079_accounting"]["actor"]
         and candidate["checkpoint_169_73272879_accounting"]["owner"]==before["checkpoint_169_73272879_accounting"]["owner"]
         and all(candidate[k] for k in ("epoch157_lanej_rotation","original_172_accounting","fifth162_exit_recorder",
                 "private_verification167","publication168_allocation","fourth_hourly_143_accounting"))
         and candidate["home_margin"]<=candidate["available_home"]-candidate["required_home"]
         and candidate["ram_margin"]<=candidate["available_ram"]-candidate["required_ram"],
         "shared price lost a native actor or complete HOME/RAM commitment")
    policy=runpy.run_path(str(NEW/NAME))
    cases=historical_cases(policy)
    checks=negatives(policy)
    result=dict(source=rev,parent=PARENT,fixture=pin,members=values,writer=candidate["writer"],fleet=candidate["fleet"],
                original_169_and_170=candidates_identity(candidate),cases=cases,negative=checks,
                native=save(OUT/("FULL_ROSTER_"+str(time.time_ns())+".json"),candidate),
                guard_trace=candidate[policy["BASIS"]],budget=dict(cpu_micros=500000,ram=384*M,home=8*M,tmpfs=48*M),
                producer_started=False,writer_mutated=False)
    return save(OUT/("QUALIFIED_"+str(time.time_ns())+".json"),result)


def candidates_identity(full):
    a=full["checkpoint_169_73272879_accounting"]["owner"]
    b=full["hourly170_from_73794079_accounting"]["actor"]
    return [[a["unit"]["Id"],a["invocation_id"],a["phase"]],[b["unit"],b["invocation"],b["phase"]]]


def issue(rev,proof):
    need(Path(proof["path"]).parent==OUT and Path(proof["path"]).name.startswith("QUALIFIED_")
         and latest()==62,"source or price lineage changed")
    passed=read(proof)
    full=read(passed["native"])
    need(passed["source"]==rev and passed["parent"]==PARENT and full["package"]==passed["fixture"]
         and candidates_identity(full)==passed["original_169_and_170"] and [x["receipt"] for x in passed["cases"]]==[CASE169,CASE170]
         and len(passed["negative"])==3 and not passed["writer_mutated"] and not passed["producer_started"],
         "foreign owner-floor qualification")
    sealed,actual=make(OUT/("production-"+rev),rev)
    need(passed["members"]==actual,"production price differs from qualification")
    return sealed


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_subparsers(dest="mode",required=True)
    modes.add_parser("qualify")
    command=modes.add_parser("issue")
    command.add_argument("path")
    command.add_argument("sha256")
    args=parser.parse_args()
    need(os.geteuid()==0 and __debug__,"validated root context required")
    os.umask(0o077)
    with LOCK.open("rb") as ledger:
        fcntl.flock(ledger,fcntl.LOCK_EX)
        source=revision()
        OUT.mkdir(mode=0o700,exist_ok=True)
        out=qualify(source) if args.mode=="qualify" else issue(source,dict(path=args.path,sha256=args.sha256))
    print(json.dumps(out),flush=True)
