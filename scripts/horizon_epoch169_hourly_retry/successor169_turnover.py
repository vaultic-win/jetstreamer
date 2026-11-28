"""Qualify the V44 fleet price, then enroll the 169 successor through its normal launcher."""
import argparse
from copy import deepcopy
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import derive_successor169_price as price
import next169_turnover as previous
from successor169_operator import Successor

operator, need = price.operator, price.need
BASE, PACKAGE = Successor.base, Successor.pkg
ISSUED = BASE/"SHARED_PRICE_V44.json"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
PUBLICATION = HERE.parent/"horizon_epoch168_private_verify/publication"


def published(revision):
    paths = [Path(__file__).resolve(), HERE/"derive_successor169_price.py", HERE/"derive_next169_price.py",
             HERE/"next169_turnover.py", HERE/"next169_operator.py", HERE/"successor169_operator.py",
             PUBLICATION/"qualify_v39.py"]
    operator.published(revision, paths)


def plan(revision, layout):
    predecessor = operator.reference(price.OLD/"deployment-seal-receipt.json")
    original = previous.inherited(price.OLD, predecessor)
    final = price.extend(original, revision, predecessor)
    stage = BASE/("shared-price-v44-"+revision)
    stage.mkdir(mode=0o700,exist_ok=True)
    need(stage.resolve(strict=True)==stage and stage.stat().st_uid==0 and not stage.stat().st_mode & 0o077,
         "unsafe V44 stage")
    members = []
    for name,(body,mode) in final.items():
        path = price.OLD/name
        if original.get(name) != (body,mode):
            path = stage/name
            layout.save(path,body,mode)
        members.append(dict(name=name,source=str(path),sha256=layout.digest(path),mode=mode))
    return layout.save(stage/"PLAN.json",dict(schema="jetstreamer-sealed-deployment-plan-v1",
                                destination=str(price.NEW),members=members),0o400)


def seal(plan_ref, layout):
    manifest = layout.bound(plan_ref)
    need(manifest["destination"]==str(price.NEW),"different V44 destination")
    sealer = operator.prior.shared.SEALER
    need(layout.digest(sealer)==operator.prior.shared.SEALER_SHA,"different deployment sealer")
    if not price.NEW.exists():
        subprocess.run([sealer,plan_ref["path"],"--plan-sha256",plan_ref["sha256"],"--self-sha256",layout.digest(sealer)],
                       check=True,stdout=subprocess.DEVNULL)
    record, ref = layout.pinned(price.NEW/"deployment-seal-receipt.json")
    need(record["plan_sha256"]==plan_ref["sha256"],"different existing V44")
    return ref


def proposal(whole, module):
    cpu = whole["donor_compute"]
    old = whole["next_169_accounting"]
    next_row = whole["successor_169_accounting"]
    model = operator.bind(price.INTERFACE)
    need(old["phase"] == "terminal" and old["owner"]["invocation_id"] == Successor.previous_iid
         and old["owner"]["lease"] == model["previous_lease"] and old["additional_home"] == (4<<30)+(64<<20)
         and old["additional_ram"] == old["resident_bytes"] == 0
         and next_row["predecessor"] == price.TERMINAL and next_row["charged"] and next_row["writer_enrolled"] and next_row["owner"] is None
         and next_row["additional_home"] == (4<<30)+(64<<20) and not next_row["additional_ram"]
         and cpu["usable_166_cpu_micros"] == 5_750_000 and not whole["resource_credit_bytes"],
         "unexpected or unfunded sequential image and donor")
    free = os.statvfs(BASE)
    ram = next(int(line.split()[1])*1024 for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemAvailable:"))
    return module["geometry"](whole,"prestart",None,free.f_bavail*free.f_frsize,ram)


def exercise(layout,seal_ref,revision,plan_ref):
    common = runpy.run_path(str(price.NEW/"capacity.py"))
    rules = runpy.run_path(str(price.NEW/"successor169_price.py"))
    peer = runpy.run_path(str(price.NEW/"successor169_peer.py"))
    ordinary = common["whole_roster"]()
    full = common["complete_roster"](False,successor169=True)
    need(full["package"]==seal_ref and ordinary["package"]==seal_ref and not ordinary["successor_169_accounting"]["charged"]
         and ordinary["next169_joint_guard_requirement"] == full["next169_joint_guard_requirement"] == 0
         and full["private_verification167"] and full["returned_unassigned_167_ram"]
         and full["fourth_162_accounting"]["charged"] and full["original_172_accounting"]["retained_home_cap"]==288<<30,
         "missing V43 controller/scan, prior 169 custody, 162 or 172 commitments")
    q = proposal(full,rules)
    refused=[]
    def reject(name, operation):
        try:
            operation()
        except (KeyError,ValueError):
            refused.append(name)
            return
        raise ValueError("qualification accepted "+name)
    bad=deepcopy(full);bad["next_169_accounting"]["additional_home"]-=1
    reject("underpaid predecessor",lambda:peer["checked_reserve"](bad,True))
    bad=deepcopy(full);bad["next_169_accounting"]["owner"]["lease"]={"path":"foreign","sha256":"0"*64}
    reject("changed lease",lambda:peer["checked_reserve"](bad,True))
    reject("double candidate charge",lambda:peer["checked_reserve"](deepcopy(full),True))
    bad = deepcopy(full)
    bad["successor_169_accounting"]["writer_enrolled"] = False
    reject("unenrolled production",lambda:rules["geometry"](bad,"prestart",None,bad["available_home"],bad["available_ram"]))
    reject("foreign held invocation",lambda:rules["geometry"](full,"postguard","9"*32,full["available_home"],full["available_ram"]))
    bad = deepcopy(full)
    bad["available_ram"]=bad["required_ram"]-1
    need(not rules["geometry"](bad,"prestart",None,bad["available_home"],bad["available_ram"])["fits"],
         "insufficient RAM was admitted")
    return dict(source_commit=revision,plan=plan_ref,package=seal_ref,predecessor=price.TERMINAL,
                required_checks=refused,negative_ram_refused=True,geometry=q,whole_roster=full,ordinary=ordinary,
                based_on_writer=full["writer"],production_admitted=False)


def enrollment(layout,revision,issued=None):
    if issued is None:
        issued=layout.bound(operator.reference(ISSUED))
    directory=previous.earlier.latest()
    version=int(directory.name.removeprefix("issued-price-v"))
    need(directory.parent==price.ROOT and version>=44 and issued["package"]==operator.reference(price.NEW/"deployment-seal-receipt.json")
         and issued["predecessor"]==operator.reference(price.OLD/"deployment-seal-receipt.json"),"different V44 issuance")
    source=operator.bind(price.INTERFACE)
    link=operator.reference(directory/"deployment-seal-receipt.json")
    current=link
    lineage=[]
    for number in range(version,43,-1):
        d=price.ROOT/f"issued-price-v{number}"
        bundle=layout.bound(link)
        meta,mref=layout.pinned(d/"SOURCE.json")
        need(link["path"]==str(d/"deployment-seal-receipt.json") and bundle["destination"]==str(d)
             and any(m["name"]=="SOURCE.json" and m["sha256"]==mref["sha256"] for m in bundle["members"])
             and meta["successor169_interface"]==price.INTERFACE and meta["successor169_predecessor"]==price.TERMINAL
             and meta["successor169_donor"]==source["previous_lease"] and meta["next169_interface"]==source["previous_interface"]
             and all(any(m["name"]==n and m["sha256"]==layout.digest(price.NEW/n) for m in bundle["members"])
                     for n in ("successor169_peer.py","successor169_price.py")), "another provider replaced the 169 registration")
        lineage.append(link);link=meta["prior_shared_price"]
    need(lineage[-1]==issued["package"] and link==issued["predecessor"],"V44 ancestry changed")
    owners = previous.CADENCE.glob("FAILED166_CADENCE_V*_ACTIVE.json")
    active=max(owners,key=lambda p:int(p.name.split("_V")[1].split("_")[0]))
    writer,ref=layout.pinned(active)
    ready=layout.bound(writer["ready"])
    need(ready["successor169_interface"]==price.INTERFACE and ready["successor169_scope"]==source["scope"]
         and ready["successor169_provider"]==source["provider"] and ready["successor169_reader"]["sha256"]==source["reader"]["sha256"]
         and ready["successor169_predecessor"]==price.TERMINAL and ready["successor169_donor"]==source["previous_lease"]
         and ready["next169_interface"]==source["previous_interface"]
         and ready["fourth162_interface"]["sha256"]=="d0aeddbde2ebef0a6a015dfd06e8917c0842cd7701f1b559fdb3887acd88d396"
         and source["previous"]==layout.scope()["previous"]==price.TERMINAL,"wrong writer/price/custody")
    return dict(schema="horizon-private-169-successor-enrollment-v1",writer_active=ref,operator=source["provider"],
                donor=source["previous_lease"],capacity=operator.reference(directory/"successor169_price.py"),
                whole_roster=current,source_commit=revision,price_lineage=lineage,interface=price.INTERFACE,
                previous=price.TERMINAL,guard_validation=source["guard_validation"],
                bootstrap=source["bootstrap"]["verified_local_custody"],reduced_memory_qualification=source["reduced_memory_qualification"])


def run(mode,revision):
    published(revision)
    module = runpy.run_path(str(PACKAGE/"launch.py"))
    layout = module["l"]
    need(os.geteuid()==0 and __debug__ and layout.PKG==PACKAGE and layout.DONOR_SHA==operator.bind(price.INTERFACE)["previous_lease"]["sha256"],
         "wrong sealed operator")
    if mode=="fixture":
        need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt"),"fixture needs a private mount namespace")
        sys.path.insert(0,str(PUBLICATION))
        from qualify_v39 import isolate
        isolate(Path(tempfile.mkdtemp(dir=BASE,prefix="v44-ns-")))
    with LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if mode in ("plan","fixture","issue"):
            latest=previous.earlier.latest()
            need(latest==price.OLD or mode=="issue" and latest==price.NEW,"unexpected provider order")
            made=plan(revision,layout)
            stage = Path(made["path"]).parent
            if mode=="plan":return made
            if mode=="issue":
                validation=layout.bound(operator.reference(stage/"QUALIFIED.json"))
                need(validation["source_commit"]==revision and validation["plan"]==made and validation["negative_ram_refused"]
                     and len(validation["required_checks"])==5 and validation["production_entry"]["fits"],"missing positive V44 qualification")
            sr=seal(made,layout)
            if mode=="fixture":
                qa=exercise(layout,sr,revision,made)
                previous_seal = operator.reference(price.OLD/"deployment-seal-receipt.json")
                spec = enrollment(layout,revision,dict(package=sr,predecessor=previous_seal))
                preview = layout.save(stage/f"FIXTURE_PREVIEW_{time.time_ns()}.json",dict(spec,preview=True),0o400)
                checked = runpy.run_path(spec["capacity"]["path"])["quote"]("prestart",None,layout.profile(44),preview)
                if checked["fits"]:
                    module["validate_quote"](checked,"prestart",None,preview)
                qa["production_entry"] = checked
                evidence = layout.save(stage/f"FIXTURE_{time.time_ns()}.json",qa,0o400)
                if checked["fits"] and not (stage/"QUALIFIED.json").exists():
                    layout.save(stage/"QUALIFIED.json",qa,0o400)
                return dict(fixture=evidence,fits=checked["fits"],home_margin=checked["home_margin"],ram_margin=checked["ram_margin"])
            res=layout.save(ISSUED,dict(package=sr,plan=made,predecessor=operator.reference(price.OLD/"deployment-seal-receipt.json"),
                source_commit=revision,qualification=operator.reference(stage/"QUALIFIED.json"),interface=price.INTERFACE,private_predecessor=price.TERMINAL),0o400)
            return dict(issued=res,package=sr)
        if mode=="forecast":
            common=runpy.run_path(str(price.NEW/"capacity.py")); lane=runpy.run_path(str(price.NEW/"successor169_price.py"))
            current=common["complete_roster"](False,successor169=True);q=proposal(current,lane)
            ref=layout.save(BASE/f"SUCCESSOR169_FORECAST_{time.time_ns()}.json",dict(geometry=q,whole_roster=current,production_admitted=False),0o400)
            return dict(receipt=ref,**{k:q[k] for k in ("fits","home_margin","ram_margin","guard_floor")})
        spec=enrollment(layout,revision)
        if layout.DATA.exists():
            held,hr=layout.pinned(layout.DATA/"HELD_OWNER.json");grant,gr=layout.pinned(layout.DATA/"GRANT.json")
            existing,ref=layout.pinned(module["ENROLL"])
            need(existing==spec and grant["writer"]==ref and grant["held"]==hr and grant["iid"]==held["producer_invocation_id"]
                 and layout.bound(grant["postguard"])["fits"],"another existing 169 grant")
            return dict(grant=gr,invocation=grant["iid"])
        request=layout.save(BASE/f"SUCCESSOR169_PREVIEW_{time.time_ns()}.json",dict(spec,preview=True),0o400)
        q=runpy.run_path(spec["capacity"]["path"])["quote"]("prestart",None,layout.profile(44),request)
        result=dict(price=layout.save(BASE/f"SUCCESSOR169_PRICE_{time.time_ns()}.json",q,0o400),fits=q["fits"],
                    home_margin=q["home_margin"],ram_margin=q["ram_margin"],guard_floor=q["guard_floor"])
        if mode in ("enroll","launch") and q["fits"]:
            module["validate_quote"](q,"prestart",None,request)
            result["enrollment"]=layout.save(module["ENROLL"],spec,0o400)
            if mode=="launch":
                result["launch"]=module["launch"]()
        return result


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("plan","fixture","issue","forecast","quote","enroll","launch"))
    cli.add_argument("revision")
    opts=cli.parse_args()
    print(json.dumps(run(opts.mode,opts.revision),sort_keys=True),flush=True)
