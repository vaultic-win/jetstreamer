"""Qualify the funded guard comparison and the normal writer handoff for the unreleased 169 retry."""
from copy import deepcopy
import os
from pathlib import Path
import runpy
import subprocess
import time

import checkpoint169_turnover as deploy
from checkpoint169_registration import need, read, shared
from following169_fixture import repeated_projection
from following169_retry_registration import ACCOUNT, KEY, OLD_ACCOUNT, OLD_KEY, Route, op
from following_prepare import save
from fixture_writer_cutover import exercise
from next169_first_progress import first
from qualify_adjacent_hourly170 import overlay
from qualify_checkpoint169 import refused
from qualify_fifth162_retry import compare_assignments

G = 1 << 30
CONTROL = 64 << 20
OUTPUT = 4 * G


def cases(whole, peer, rules, reporter, head, contract):
    def quote(row, phase="prestart", iid=None, *, home=None, ram=None, proposal=True):
        return rules["geometry"](row,phase,iid,row["available_home"] if home is None else home,
                                 row["available_ram"] if ram is None else ram,proposal=proposal)

    proposed = quote(whole)
    bad = dict(unregistered_start=refused(lambda:quote(whole,proposal=False),"wrong image or borrowed compute"))
    low = quote(whole,home=whole["required_home"]-1)
    bad["underfunded_disk"] = not low["fits"] and low["home_margin"] < 0
    low = quote(whole,ram=whole["required_ram"]-1)
    bad["underfunded_ram"] = not low["fits"] and low["ram_margin"] < 0
    debited = deepcopy(whole)
    debited[OLD_ACCOUNT+"_accounting"]["additional_home"] -= 1
    bad["underpaid_predecessor"] = refused(lambda:quote(debited),"unreleased 169 image or controls")
    bad["duplicate_image"] = refused(lambda:peer["checked_reserve"](whole,True),"duplicate 169 image")
    reader = dict(bound=read,idle=lambda unit:None)
    fleet = read(head)
    custody = peer["custody"](reader,fleet)
    need(custody == whole[ACCOUNT+"_accounting"]["previous"] and custody["terminal"]==contract.previous
         and custody["grant"]==contract.info["previous_grant"],"changed completed 169 checkpoint")
    def altered(name,value):
        return dict(reader,bound=lambda pin:dict(read(pin),**{name:value}) if pin==contract.previous else read(pin))
    bad["missing_grant"] = refused(lambda:peer["custody"](altered("grant",None),fleet),"retained 169 inode")
    bad["wrong_output"] = refused(lambda:peer["custody"](altered("image",[0,0,0]),fleet),"retained 169 inode")
    field = contract.original.old["field"]
    foreign = dict(fleet)
    foreign[field] = dict(fleet[field],producer_invocation_id="7"*32)
    bad["wrong_invocation"] = refused(lambda:peer["custody"](reader,foreign),"retained 169 inode")
    duplicate = dict(fleet,actual_active_private_diagnostics=fleet["actual_active_private_diagnostics"]+[fleet[op.OLD.field]])
    bad["overlap"] = refused(lambda:peer["prior_fleet"](reader,duplicate),"foreign live 169")
    actual = reporter["report169"](whole,read)
    need(actual["phase"]=="terminal" and actual["invocation_id"]==op.IID and actual["held"]==contract.closed["held"]
         and actual["lease"]==contract.closed["lease"] and actual["grant"] is None,"wrong 169 loan")
    funded = deepcopy(whole)
    funded.update(available_home=whole["available_home"]+128*G,home_margin=128*G,
                  available_ram=whole["required_ram"]+G,ram_margin=G,fits=True)
    first_quote=quote(funded)
    floor=first_quote["guard_floor"]
    iid="1"*32
    funded[ACCOUNT+"_accounting"].update(phase="held",enrollment={"fixture":True},writer_enrolled=True,observed_floor=floor,
             owner=dict(phase="held",unit={"Id":op.UNIT},invocation_id=iid,release=None))
    # This is the exact extra seen on both prior held transitions. Full HOME must still cover it.
    inclusive=floor+CONTROL
    joint=funded["fifth162_simultaneous_runways"]
    joint["minimum_floor"]=inclusive
    funded[KEY+"_joint_guard_requirement"]=inclusive+joint["total"]
    comparisons=funded["held_guard_floor_comparisons"]["comparisons"]
    comparisons[op.UNIT]=dict(epoch=169,invocation=iid,installed=floor,independent=floor-1,inclusive=inclusive)
    qualified=quote(funded,"postguard",iid)
    bad["startup_charge_once"]=first_quote["fits"] and first_quote["startup_allowance"]>0 and qualified["startup_allowance"]==0
    bad["independent_floor"]=qualified["fits"] and qualified["guard_floor"]==floor and qualified["inclusive_runway_floor"]==inclusive
    bad["full_budget_retained"]=qualified["required_home"]>=inclusive+joint["total"]
    bad["foreign_held"]=refused(lambda:quote(funded,"postguard","2"*32),"different 169 held gate")
    comparisons[op.UNIT]["independent"]=floor+1
    stronger=quote(funded,"postguard",iid)
    bad["independent_increase_refused"]=not stronger["fits"] and stronger["guard_floor"]==floor+1
    need(all(bad.values()),"missing held-floor or custody checks")
    return proposed,bad


def check_postguard(proof,contract):
    lane,old=proof["checkpoint"],proof["predecessor"]
    need(old["phase"]=="terminal" and old["owner"]["actor"]==contract.closed["held"]
         and old["owner"]["lease"]==contract.closed["lease"] and old["owner"]["invocation_id"]==op.IID
         and old["owner"]["unreleased_guard_closure"]==op.CLOSURE and proof["projection"]==contract.additional["held_index_access"]
         and lane["previous"]["terminal"]==contract.previous and lane["previous"]["grant"]==contract.info["previous_grant"]
         and all(row["additional_home"]==OUTPUT+CONTROL and row["additional_ram"]==row["additional_cpu"]==row["resident_bytes"]==0
                 for row in (lane,old)) and proof["siblings"] and proof["simultaneous_runways"]["epoch169"]==OUTPUT
         and all(proof["checks"].get(k) for k in ("independent_floor","independent_increase_refused","full_budget_retained",
                   "startup_charge_once","first_progress","repeatable_projection","duplicate_image")),
         "incorrect 169 retry qualification")


def run(contract,current,revision):
    pv,pdir,parent,wv,owner,active,ready=current
    need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt") and KEY+"_interface" not in ready,
         "use a private mount namespace before registration")
    baseline=runpy.run_path(str(pdir/"capacity.py"))["complete_roster"](False,active143_for_retry=True)
    group=Path("/sys/fs/cgroup")/Path(Path("/proc/self/cgroup").read_text().strip().removeprefix("0::/"))
    limit=int((group/"memory.max").read_text())
    quota,period=map(int,(group/"cpu.max").read_text().split())
    loan=baseline["base_169"]["native"]["adjacent_169_effective_cap"]
    old=baseline[OLD_ACCOUNT+"_accounting"]
    need(limit<=512<<20 and int((group/"memory.swap.max").read_text())==0 and quota<=2*period
         and old["phase"]=="terminal" and old["owner"]["invocation_id"]==op.IID and loan["selected"] and loan["producer_max"]==48*G
         and not any(r["epoch"]==169 for r in baseline["base_169"]["observed_actors"])
         and baseline["package"]==parent and baseline["writer"]==owner and baseline["home_margin"]>=2<<20
         and baseline["available_ram"]>=baseline["required_ram"]-loan["producer_max"]+limit+CONTROL
         and not os.path.lexists(op.BASE/"split-v1"),"occupied 169 loan or insufficient fixture resources")
    subprocess.run(["/usr/bin/mount","-t","tmpfs","-o","size=96M,noswap,mode=0700","tmpfs","/tmp"],check=True)
    scratch=Path("/tmp")
    for root in (shared.price.PRICE_ROOT,shared.price.WRITER_ROOT): overlay(scratch,root)
    price=deploy.stage("price",contract,current,revision,scratch)
    writer=deploy.stage("writer",contract,current,revision,scratch)
    p,w=(Path(x["path"]).parent for x in (price,writer))
    whole=runpy.run_path(str(p/"capacity.py"))["complete_roster"](False,active143_for_retry=True,**{KEY:True})
    head=whole["fleet"]
    lane,old=(whole[k+"_accounting"] for k in (ACCOUNT,OLD_ACCOUNT))
    need(whole["package"]==price and whole["writer"]==owner and head==deploy.latest_fleet()
         and lane["charged"] and lane["phase"]=="precharged" and not lane["owner"] and not lane["writer_enrolled"]
         and whole["original_172_accounting"]["retained_home_cap"]==288*G and whole["private_verification167"]
         and whole["publication168_allocation"],"lost existing booking or independent work")
    peer=runpy.run_path(str(p/(KEY+"_peer.py")))
    proposed,checks=cases(whole,peer,runpy.run_path(str(p/(KEY+"_price.py"))),runpy.run_path(str(p/"fifth162_runways.py")),head,contract)
    for tx in (True,False):
        try: first("3"*32,tx,bootstrap_slot=73_272_879,retry=True)
        except FileNotFoundError as e: need(Path(e.filename)==op.BASE/"split-v1/HELD_OWNER.json","wrong progress reader")
        else: raise ValueError("progress accepted an unstarted producer")
    checks["first_progress"]=True
    checks["repeatable_projection"]=repeated_projection(peer,w,scratch,Route)
    proposal=deploy.proposal(w,wv+1,owner,head,writer,contract)
    siblings=compare_assignments(whole,proposal)
    for name in (OLD_ACCOUNT+"_accounting","fifth_162_third_accounting","hourly170_from_73794079_accounting","fourth_hourly_143_accounting"):
        row=whole[name]
        holder=row.get("owner") or row.get("actor")
        if holder:
            unit=holder["unit"]
            unit=unit["Id"] if isinstance(unit,dict) else unit
            iid=holder.get("invocation_id") or holder.get("invocation") or holder.get("iid")
            observed=(proposal["terminal_private_invocations"].get(unit) if holder["phase"] in ("terminal","drained")
                      else proposal["protected_private_assignments"].get(unit,{}).get("iid"))
            need(iid and observed==iid,"writer and price disagree for "+unit)
            siblings[name]=dict(unit=unit,invocation=iid,phase=holder["phase"])
    cycle=exercise(scratch,save(scratch/"HANDOFF.json",proposal),active["new"],Path(active["new"]["program"]).parent,w,shared.LOCK,head)
    proof=dict(revision=revision,interface=contract.interface,previous=contract.previous,previous_iid=op.IID,
               private_mounts=True,price_parent=parent,writer_parent=owner,writer_package=ready["package"],fleet=head,
               price_members=deploy.sealed_values(price),writer_members=deploy.sealed_values(writer),handoff=proposal,
               complete_cutover=cycle,price=proposed,checks=checks,predecessor=old,checkpoint=lane,siblings=siblings,
               projection=contract.additional["held_index_access"],simultaneous_runways=whole["fifth162_simultaneous_runways"],production_started=False)
    check_postguard(proof,contract)
    pin=save(op.BASE/f"CHECKPOINT169_REGISTRATION_QA_{time.time_ns()}.json",proof)
    deploy.check_proof(pin,contract,revision)
    return dict(qualification=pin,price_version=pv+1,writer_version=wv+1,price_parent=parent,writer_parent=owner,fleet=head,
                **{k:proposed[k] for k in ("fits","home_margin","ram_margin")})
