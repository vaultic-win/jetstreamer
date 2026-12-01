"""Stage the next 169 package or qualify its original indexes under the controller's operation lock."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import checkpoint169_after_73286733 as scope
import qualify_held169_indexes as held_fixture
from following_prepare import git

M=1<<20

def context(module, program, *, physical_price=False, failed_package=None, cpu_quota=50):
    price_operator=getattr(module, "PRICING_SEAL", module.INPUT_SEAL)
    reader=runpy.run_path(str(Path(price_operator["path"]).with_name("stage.py")))
    return SimpleNamespace(scope=module, program=program, api=reader, physical_price=physical_price,
                           failed_package=failed_package, cpu_quota=cpu_quota,
                           unit=f"horizon-169-from-{module.FIRST-1}-held-index-fixture.service")

default=context(scope,Path(__file__).resolve())
need,ref,read,save=(default.api[k] for k in ("need","ref","read","save"))


def pricing(kind,charge,extra,ctx=default):
    scope,api=ctx.scope,ctx.api
    custody=api["inputs"]()[1]
    price_operator=getattr(scope, "PRICING_SEAL", scope.INPUT_SEAL)
    need(api["package"](Path(price_operator["path"]).parent)==price_operator,"different input operator")
    whole,room=api["funding"](custody)
    stamp=str(time.time_ns())
    margin={k:room[field]-charge[k] for k,field in (("home","available_for_input"),("ram","ram_after_other_bookings"),
                                                      ("cpu","cpu_after_other_bookings"))}
    roster_fits = whole["fits"]
    if ctx.physical_price:
        # This sealed reader accounts for the measured remaining growth of each active
        # guard. Preserve the roster's RAM and CPU commitments in the phase margins.
        checksum = whole["closed_167_suballocations"]["checksum_read"]["home_evidence_bytes"]
        need(whole["fits"] == (whole["home_margin"] >= 0 and whole["ram_margin"] >= 0)
             and room["protected_floor"] == room["physical"]["required"] + checksum
             and room["available_for_input"] == room["available_home"] - room["protected_floor"],
             "different complete physical phase price")
        roster_fits = room["available_for_input"] >= 0 and whole["ram_margin"] >= 0
    roster=save(scope.BASE/(kind+"_ROSTER_"+stamp+".json"),whole)
    price=save(scope.BASE/(kind+"_PRICE_"+stamp+".json"),dict(roster=roster,funding=room,charge=charge,margin=margin,
               fits=bool(roster_fits and min(margin.values())>=0),**extra))
    print(json.dumps(dict(price=price,margin=margin)),flush=True)
    need(read(price)["fits"],"current roster cannot admit "+kind)
    return price,stamp


def package(revision,completed,ctx=default):
    scope,api=ctx.scope,ctx.api
    existing=scope.BASE/"PRIVATE_PACKAGE_COMPLETE.json"
    if existing.exists():
        p=ref(existing);v=read(p)
        need(v["interface"]==ref(scope.BASE/"INTERFACE_48.json") and v["build"]==completed and v["source"]==revision,
             "different completed package")
        return p
    need(scope.native_inputs(completed)[2]["build"] and not (scope.BASE/"split-v1").exists(),"different native build or running route")
    for old in sorted(scope.BASE.glob("PACKAGE_JOB_*.json"),reverse=True):
        intent=ref(old);j=read(intent)
        need(j["build"]==completed, "different retained package build")
        state=subprocess.check_output(["systemctl","show",j["unit"],"-p","ActiveState","--value"],text=True).strip()
        need(state in ("inactive","failed"),"package unit is still running")
        success=subprocess.check_output(["journalctl","-q","--no-pager","-o","cat","_PID=1","_UID=0","UNIT="+j["unit"],
                                         "MESSAGE_ID="+api["SUCCESS"]]).strip()
        if j["source"] != revision:
            need(not success and ctx.failed_package is not None
                 and intent == ctx.failed_package["intent"], "different retained package booking")
            failed = subprocess.check_output(
                ["journalctl", "-q", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
                 "UNIT="+j["unit"], "MESSAGE_ID=98e322203f7a4ed290d09fe03c09fe15"],
                text=True).splitlines()
            events = [json.loads(row) for row in failed]
            need(len(events)==1 and events[0]["UNIT"]==j["unit"]
                 and events[0]["INVOCATION_ID"]==ctx.failed_package["invocation"]
                 and events[0]["COMMAND"]=="ExecStart" and events[0]["EXIT_CODE"]=="exited"
                 and events[0]["EXIT_STATUS"]=="1", "previous package did not exit with its recorded failure")
            continue
        if success:
            return finish(j,intent,ctx)
    price,tick=pricing("PACKAGE",{"home":8*M,"ram":256*M,"cpu":ctx.cpu_quota * 10000},dict(build=completed,source=revision),ctx)
    unit=f"horizon-169-{scope.FIRST-1}-package-{tick}.service"
    props=[f"CPUQuota={ctx.cpu_quota}%","MemoryMax=256M","MemorySwapMax=0","TasksMax=64","RuntimeMaxSec=5min","PrivateNetwork=yes",
           "PrivateDevices=yes","ProtectSystem=strict","ProtectHome=read-only","ReadWritePaths="+str(scope.BASE),
           "NoNewPrivileges=yes","PrivateTmp=yes","UMask=0077","LimitCORE=0"]
    j=dict(price=price,source=revision,build=completed,unit=unit,properties=props)
    intent=save(scope.BASE/("PACKAGE_JOB_"+tick+".json"),j)
    subprocess.run(["systemd-run","--quiet","--wait","--pipe","--service-type=exec","--unit="+unit,
                    *["--property="+v for v in props],"--","/usr/bin/python3","-IB",str(Path(scope.__file__).resolve()),
                    completed["path"],completed["sha256"],revision],check=True)
    return finish(j,intent,ctx)


def finish(job,intent,ctx=default):
    scope,api=ctx.scope,ctx.api
    interface=ref(scope.BASE/"INTERFACE_48.json")
    model=read(interface)
    prev=read(scope.CUSTODY)
    need(api["package"](scope.Route.pkg)==model["provider"] and model["previous"]==prev["terminal"] and
         model["first_slot"]==scope.FIRST and model["last_slot"]==scope.LAST,"different compact 169 interface")
    return save(scope.BASE/"PRIVATE_PACKAGE_COMPLETE.json",dict(booking=intent,pid1=api["successful"](job["unit"]),source=job["source"],
                build=job["build"],preparation=ref(scope.PREP),source_packet=ref(scope.BASE/"SOURCE_PACKET.json"),
                interface=interface,shared_price_or_writer_issued=False,production_started=False))


def indexes(revision,ctx=default):
    scope,api,UNIT=ctx.scope,ctx.api,ctx.unit
    interface=ref(scope.BASE/"INTERFACE_48.json");m=read(interface)
    layout=SimpleNamespace(**runpy.run_path(str(scope.Route.pkg/"layout.py")))
    pair,pins,_=scope.predecessor()
    route=scope.Route(ref(scope.PREP)["sha256"],read(scope.CUSTODY)["terminal"]["sha256"])
    route.history()
    need(api["package"](route.pkg)==m["provider"] and m["previous"]==route.terminal and m["guard_validation"]==route.validation,
         "unsealed index qualification route")
    final=scope.BASE/"HELD_INDEX_ACCESS.json"
    if final.exists():
        result=ref(final);saved=read(result)
        need(saved["interface"]==interface and saved["actual"]["invocation"]==saved["pid1"]["INVOCATION_ID"]
             and not saved["production_started"],"different existing index fixture")
        return result
    for name in (layout.UNIT,layout.TIMER,layout.TIMER.replace(".timer",".service"),UNIT):
        state=layout.manager(name)
        need(state["ActiveState"] in ("inactive","failed") and not state["Job"] and not state.get("ControlGroup"),"occupied "+name)
    need(all(not os.path.lexists(p) for p in (layout.DATA,layout.RUN,layout.ALLOW.parent)),"production namespace already occupied")
    price,tick=pricing("HELD_INDEX",dict(home=held_fixture.HOME_BUDGET,ram=held_fixture.CAP,cpu=ctx.cpu_quota * 10000),
                       dict(unit=UNIT,interface=interface,source=revision),ctx)
    stage=scope.BASE/("held-index-fixture-"+tick);stage.mkdir(mode=0o700)
    control=route.pkg/"held169_outcome.py"
    actual,guard,guard_plan,pid1=held_fixture.observe_fixture(layout,stage,UNIT,ctx.program,control,cpu_quota=ctx.cpu_quota)
    seed=ref(stage/"SEED.json");case,=read(seed)["cases"];previous=pins["index_qualification"]
    need(case["exit"]==0 and case["projections"]==3 and (case["producer_uid"],case["producer_gid"])==(1001,1003)
         and actual["invocation"]==pid1["INVOCATION_ID"] and len(actual["indexes"])==3
         and {tuple(i["identity"]) for i in actual["indexes"]}=={tuple(i["identity"]) for i in read(previous)["actual"]["indexes"]}
         and all(not os.path.lexists(p) for p in (layout.DATA,layout.RUN,layout.ALLOW.parent)), "index identity or drain changed")
    return save(final,dict(interface=interface,native=m["guard_validation"],booking=price,helper=ref(control),predecessor_indexes=previous,
                seed=seed,actual=actual,guard=guard,guard_plan=guard_plan,pid1=pid1,fixture_unit=UNIT,production_unit=layout.UNIT,
                production_started=False))


def main(ctx=default):
    scope,api,UNIT=ctx.scope,ctx.api,ctx.unit
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="command",required=True)
    p=commands.add_parser("package");p.add_argument("completion");p.add_argument("sha256")
    commands.add_parser("indexes")
    internal=commands.add_parser("inside");internal.add_argument("stage")
    args=parser.parse_args()
    if args.command=="inside":
        held_fixture.inside(Path(args.stage),package=scope.Route.pkg,unit=UNIT)
    else:
        os.umask(0o077);need(__debug__ and os.geteuid()==0,"run as the native controller")
        revision=git(HERE.parents[1],"rev-parse","HEAD").decode().strip()
        scope.common.published(revision,[ctx.program,Path(__file__).resolve(),Path(held_fixture.__file__).resolve(),*scope.Route.sources])
        with api["LOCK"].open("rb") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            result=package(revision,scope.common.pinned(Path(args.completion),args.sha256),ctx) if args.command=="package" else indexes(revision,ctx)
            print(json.dumps(result,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
