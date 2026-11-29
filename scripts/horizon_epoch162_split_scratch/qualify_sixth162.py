"""Exercise the paired native roster and cadence handoff without starting a sixth producer."""
from copy import deepcopy
import datetime as dt
import os
from pathlib import Path
import runpy
import subprocess
import time
from types import SimpleNamespace

import sixth162_turnover as deploy
from sixth162_turnover import INDEX, INTERFACE, frozen, latest_fleet, need, op, read, release, save, sealed_values, shared
from fixture_writer_cutover import exercise
from fourth162_first_progress import event_reader
from qualify_adjacent_hourly170 import overlay
from qualify_fifth162_retry import compare_assignments, refusal

G = 1 << 30


def wire_turnover(directory, head, scratch):
    api=runpy.run_path(str(directory/"status_cycle.py"))
    route=api["second162_route"]
    fleet=read(head)
    previous=route.completed_fifth(fleet)
    need(route.current(fleet)==previous and previous["producer_invocation_id"]==op.IID
         and not route.fifth.current(fleet),"different fifth or sixth wire owner")
    event=fleet["complete_active_status_receipts"]["162"]
    old=read(event)
    capture=read(INDEX)["actual"]
    iid=capture["invocation"]
    held=save(scratch/"NEXT_HELD.json",dict(producer_invocation_id=iid,start_ticks=capture["start_ticks"]))
    row=dict(epoch=162,unit=dict(Id=op.UNIT,InvocationID=iid),actor=dict(producer_unit=op.UNIT),
             held_owner=held,producer_invocation_id=iid,phase="held",worker=None,native_diagnostic=None,
             canonical_replay_claimed=False,archive_publication_authorized=False)
    now=dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    c=SimpleNamespace(fleet=fleet,now=now,stamp=now.strftime("%Y-%m-%dT%H:%M:%SZ"),prior=read(fleet["authenticated_status_audit"]))
    after,extra=route.forecast(c,row,old["after_status"],old,event,api["delivery_eta"].estimate)
    need(extra[route.STATUS_KEY]==held and extra["producer_invocation_id"]==iid
         and extra["private162_sixth_turnover"]["previous_receipt"]==event and after["phase"]=="verification",
         "next sixth status failed to carry the verified predecessor")
    return extra["private162_sixth_turnover"]


def prices(model, issuer, current_169):
    def quote(whole, phase="prestart", iid=None, proposal=True):
        return issuer["geometry"](whole,phase,iid,whole["available_home"],whole["available_ram"],issuer["MEASURED"],proposal=proposal)
    real = quote(model)
    checks = dict(no_unregistered_producer=refusal(lambda:quote(model,proposal=False),"unbooked sixth"))
    short = dict(model,available_home=model["required_home"]-1)
    checks["underfunded_home"] = not quote(short)["fits"] and quote(short)["home_margin"] < 0
    short = dict(model,available_ram=model["required_ram"]-1)
    checks["underfunded_ram"] = not quote(short)["fits"] and quote(short)["ram_margin"] == -1
    bad = deepcopy(model)
    bad["fifth_162_third_accounting"]["additional_home"] -= 1
    checks["underpaid_fifth"] = refusal(lambda:quote(bad),"fifth checkpoint custody")
    funded = deepcopy(model)
    funded.update(fits=True,home_margin=128*G,available_home=model["available_home"]+128*G,ram_margin=8*G,available_ram=model["required_ram"]+8*G)
    pre = quote(funded)
    need(pre["fits"] and pre["prestart_armed_cushion"]>0,"funded sixth fixture cannot arm a guard")
    floor=pre["guard_floor"]
    iid=read(INDEX)["actual"]["invocation"]
    row=funded["sixth_162_accounting"]
    row.update(phase="held",observed_floor=floor,writer_enrolled=True,enrollment=dict(fixture=True),
               owner=dict(phase="held",unit=dict(Id=op.UNIT),invocation_id=iid,actor={"fixture":"sixth"},lease={"fixture":"lease"},
                          guard_plan={"fixture":"sixth guard"},release=None))
    # Preserve the inclusive joint HOME requirement when the new guard is itself observed.
    joint=funded["fifth162_simultaneous_runways"]
    inclusive=floor+(64<<20)
    joint["minimum_floor"]=inclusive
    funded["fifth162_joint_guard_requirement"]=inclusive+joint["total"]
    comparison=dict(epoch=162,invocation=iid,installed=floor,independent=floor-1,inclusive=inclusive)
    funded["held_guard_floor_comparisons"]["comparisons"][op.UNIT]=comparison
    post=quote(funded,"postguard",iid)
    checks["inclusive_home_and_independent_floor"] = (post["fits"] and post["guard_floor"]==floor
            and post["required_home"]>=inclusive+joint["total"] and post["startup_drawdown_bytes"]==issuer["MEASURED"])
    checks["foreign_held"] = refusal(lambda:quote(funded,"postguard","0"*32),"different held sixth")
    comparison["independent"]=floor+1
    changed=quote(funded,"postguard",iid)
    checks["stronger_independent_guard"] = not changed["fits"] and changed["guard_floor"] > floor
    launcher=runpy.run_path(str(release.PACKAGE/"launch.py"))
    confirm=runpy.run_path(str(release.PACKAGE/"fifth162_gate_census.py"))["current_release"]
    supplied=dict(fleet=model["fleet"],whole_roster=model,peers={"169":current_169})
    confirm(launcher["l"],supplied)
    checks["current_169_borrower"] = True
    if current_169["phase"] != "terminal":
        earlier=model["checkpoint_169_73265924_third_accounting"]["owner"]
        foreign=dict(supplied,peers={"169": dict(current_169,invocation_id=earlier["invocation_id"])})
        checks["previous_169_borrower"] = refusal(lambda:confirm(launcher["l"],foreign),"native census changed")
    need(all(checks.values()),"incomplete sixth refusal checks")
    return real,pre,post,checks


def qualify(current,rev):
    pv,d,price,wv,owner,active,ready=current
    need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt") and not os.path.lexists(op.DATA), "use a private sixth registration fixture")
    baseline=runpy.run_path(str(d/"capacity.py"))["complete_roster"](False,active143_for_retry=True)
    group=Path("/sys/fs/cgroup")/Path(Path("/proc/self/cgroup").read_text().strip().removeprefix("0::/"))
    limit=int((group/"memory.max").read_text())
    quota,period=map(int,(group/"cpu.max").read_text().split())
    loan=baseline["base_169"]["native"]["fourth162_effective_cap"]
    need(baseline["package"]==price and baseline["writer"]==owner and loan["selected"] and loan["producer_max"]==54*G
         and not any(a["epoch"]==162 for a in baseline["base_169"]["native"]["observed_actors"]) and limit<=512<<20
         and int((group/"memory.swap.max").read_text())==0 and quota<=2*period and baseline["home_margin"]>=2<<20
         and baseline["available_ram"]>=baseline["required_ram"]-loan["producer_max"]+limit+(64<<20), "occupied or underfunded sixth fixture")
    subprocess.run(["/usr/bin/mount","-t","tmpfs","-o","size=96M,noswap,mode=0700","tmpfs","/tmp"],check=True)
    scratch=Path("/tmp")
    for parent in (shared.price.PRICE_ROOT,shared.price.WRITER_ROOT):
        overlay(scratch,parent)
    p=deploy.stage("price",current,rev,scratch)
    w=deploy.stage("writer",current,rev,scratch)
    pd,wd=(Path(pin["path"]).parent for pin in (p,w))
    model=runpy.run_path(str(pd/"capacity.py"))["complete_roster"](False,sixth162=True,active143_for_retry=True)
    lane=model["sixth_162_accounting"]
    head=model["fleet"]
    need(model["package"]==p and model["writer"]==owner and head==latest_fleet() and lane["charged"]
         and lane["phase"]=="precharged" and not lane["owner"] and not lane["writer_enrolled"]
         and lane["remaining_output"]==3*G==model["fifth162_simultaneous_runways"]["epoch162"]
         and model["fifth_162_accounting"]==model["fifth_162_retry_accounting"]
         and all(model[k]["additional_home"]==3*G+(64<<20) and model[k]["phase"]=="terminal" for k in
                 ("closed_fifth_162_accounting","fifth_162_retry_accounting","fifth_162_third_accounting"))
         and len({model[k]["owner"]["invocation_id"] for k in ("closed_fifth_162_accounting","fifth_162_retry_accounting","fifth_162_third_accounting")})==3
         and model["private_verification167"] and model["publication168_allocation"]
         and model["original_172_accounting"]["retained_home_cap"]==288*G,"sixth booking omits predecessor custody or incumbent work")
    actual=runpy.run_path(str(pd/"fifth162_runways.py"))["report169"](model,read)
    physical,pre,post,checks=prices(model,runpy.run_path(str(pd/"sixth162_price.py")),actual)
    handoff=deploy.proposal(wd,wv+1,owner,head,w)
    siblings=compare_assignments(model,handoff)
    fleet=read(head)
    canonical={r["unit"]["Id"]:r for r in fleet["actual_executing_replays"]+fleet["actual_active_bootstraps"]}
    need(handoff["config"]==fleet["sole_next_observer"],"different next coordinated observer")
    for actor in model["base_169"]["native"]["observed_actors"]:
        unit=actor["unit"]
        if unit in canonical:
            row=canonical[unit]
            need(row["unit"]["InvocationID"]==row["actor"]["producer_invocation_id"]==actor["invocation_id"]
                 and row["observer_config"]["expected_producer_invocation_id"]==actor["invocation_id"],"different canonical owner")
            captured=dict(iid=actor["invocation_id"],unit=unit,phase=row["phase"])
        else:
            captured=handoff["protected_private_assignments"][unit]
            need(captured["iid"]==actor["invocation_id"],"writer and price diverge on "+unit)
        siblings[actor["unit"]]=captured
    checks["previous_162"] = handoff["terminal_private_invocations"][read(op.PRIOR)["unit"]]==op.IID
    reader=event_reader(True,interval="sixth")
    for tx in (False,True):
        try:
            reader("3"*32,tx)
        except FileNotFoundError as e:
            need(Path(e.filename)==op.DATA/"HELD_OWNER.json","different sixth progress reader")
        else:
            raise ValueError("accepted an unstarted sixth event reader")
    checks["first_guarded_event_route"]=True
    wire=wire_turnover(wd,head,scratch)
    checks["wire_predecessor"] = wire["completed_fifth"]==lane["previous"]["terminal"]
    cycle=exercise(scratch,save(scratch/"HANDOFF.json",handoff),active["new"],Path(active["new"]["program"]).parent,wd,shared.LOCK,head)
    report=dict(revision=rev,interface=INTERFACE,indexes=INDEX,fleet=head,private_mounts=True,price_parent=price,writer_parent=owner,
                writer_parent_package=ready["package"],price_members=sealed_values(p),writer_members=sealed_values(w),handoff=handoff,
                peer_169=actual,checked_siblings=siblings,runways=model["fifth162_simultaneous_runways"],lane=lane,physical_price=physical,
                funded_prestart=pre,funded_postguard=post,checks=checks,cutover=cycle,wire_turnover=wire,production_started=False)
    receipt=save(op.BASE/f"SIXTH162_REGISTRATION_QA_{time.time_ns()}.json",report)
    deploy.validated(receipt,rev)
    return dict(qualification=receipt,price_parent=price,writer_parent=owner,price_version=pv+1,writer_version=wv+1,
                **{k:physical[k] for k in ("fits","home_margin","ram_margin","guard_floor")})
