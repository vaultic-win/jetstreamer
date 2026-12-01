"""Qualify the funded guard comparison and the normal writer handoff for the unreleased 169 retry."""
from copy import deepcopy
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

import checkpoint169_turnover as deploy
from checkpoint169_registration import need, read, shared
from following169_fixture import repeated_projection
from following169_retry_registration import ACCOUNT, KEY, OLD_ACCOUNT, OLD_KEY, Route, op
from following_prepare import save
import fixture_writer_cutover
from next169_first_progress import first
from qualify_adjacent_hourly170 import overlay
from qualify_checkpoint169 import refused
from qualify_fifth162_retry import compare_assignments

G = 1 << 30
CONTROL = 64 << 20
OUTPUT = 4 * G
RECENT162 = ("twentyfourth", "twentythird", "twentysecond", "twentyfirst", "twentieth", "nineteenth", "eighteenth",
             "seventeenth", "sixteenth", "fifteenth")


def registrations(contract):
    if getattr(contract, "after_73430871", False):
        import registered169_after_73430871 as current
    elif getattr(contract, "after_73423877", False):
        import registered169_after_73423877 as current
    elif getattr(contract, "after_73417069", False):
        import registered169_after_73417069 as current
    elif getattr(contract, "after_73410088", False):
        import registered169_after_73410088 as current
    elif getattr(contract, "after_73403037", False):
        import registered169_after_73403037 as current
    elif getattr(contract, "after_73396174", False):
        import registered169_after_73396174 as current
    elif getattr(contract, "after_73389294", False):
        import registered169_after_73389294 as current
    elif getattr(contract, "after_73382400", False):
        import registered169_after_73382400 as current
    elif getattr(contract, "after_73375639", False):
        import registered169_after_73375639 as current
    elif getattr(contract, "after_73368852", False):
        import registered169_after_73368852 as current
    elif getattr(contract, "after_73361960", False):
        import registered169_after_73361960 as current
    elif getattr(contract, "after_73355110", False):
        import registered169_after_73355110 as current
    elif getattr(contract, "after_73348190", False):
        import registered169_after_73348190 as current
    elif getattr(contract, "after_73341365", False):
        import registered169_after_73341365 as current
    elif getattr(contract, "after_73334571", False):
        import registered169_after_73334571 as current
    elif getattr(contract, "after_73327837", False):
        import registered169_after_73327837 as current
    elif getattr(contract, "after_73320933", False):
        import registered169_after_73320933 as current
    elif getattr(contract, "after_73314141", False):
        import registered169_after_73314141 as current
    elif getattr(contract, "after_73307237", False):
        import registered169_after_73307237 as current
    elif getattr(contract, "after_73300335", False):
        import registered169_after_73300335 as current
    elif getattr(contract, "after_73293577", False):
        import registered169_after_73293577 as current
    elif getattr(contract, "after_73286733", False):
        import registered169_after_73286733 as current
    elif getattr(contract, "after_73279774", False):
        import registered169_after_73279774 as current
    else:
        return (ACCOUNT, KEY, OLD_ACCOUNT, Route, contract.original.old["field"],
                contract.closed["held"], contract.closed["lease"], None)
    return (current.ACCOUNT, current.KEY, current.OLD_ACCOUNT, current.ROUTE, contract.old["field"],
            contract.info["previous_held"], contract.info["previous_lease"], contract.info["previous_grant"])


def cases(whole, peer, rules, reporter, head, contract, *, observed_fleet=None):
    account, key, prior_account, route, field, previous_held, previous_lease, previous_grant = registrations(contract)
    physical=None
    if getattr(contract,"after_73314141",False):
        budget=rules["physical_module"]()
        physical=budget["current"](whole,read(contract.info["scope"]),whole[account+"_accounting"]["remaining_output"],"prestart",None)
    def quote(row, phase="prestart", iid=None, *, home=None, ram=None, proposal=True, scenario=None):
        return rules["geometry"](row,phase,iid,row["available_home"] if home is None else home,
                                 row["available_ram"] if ram is None else ram,proposal=proposal,
                                 **({"physical":physical if scenario is None else scenario} if physical else {}))

    proposed = quote(whole)
    bad = dict(unregistered_start=refused(lambda:quote(whole,proposal=False),"wrong image or borrowed compute"))
    low = quote(whole,home=(physical["required"] if physical else whole["required_home"])-1)
    bad["underfunded_disk"] = not low["fits"] and low["home_margin"] < 0
    low = quote(whole,ram=whole["required_ram"]-1)
    bad["underfunded_ram"] = not low["fits"] and low["ram_margin"] < 0
    debited = deepcopy(whole)
    debited[prior_account+"_accounting"]["additional_home"] -= 1
    bad["underpaid_predecessor"] = refused(lambda:quote(debited),"previous 169 image and controls" if previous_grant else "unreleased 169 image or controls")
    bad["duplicate_image"] = refused(lambda:peer["checked_reserve"](whole,True),"duplicate 169 image")
    reader = dict(bound=read,idle=lambda unit:None)
    fleet = read(head) if observed_fleet is None else observed_fleet
    custody = peer["custody"](reader,fleet)
    need(custody == whole[account+"_accounting"]["previous"] and custody["terminal"]==contract.previous
         and custody["grant"]==contract.info["previous_grant"],"changed completed 169 checkpoint")
    def altered(name,value):
        return dict(reader,bound=lambda pin:dict(read(pin),**{name:value}) if pin==contract.previous else read(pin))
    bad["missing_grant"] = refused(lambda:peer["custody"](altered("grant",None),fleet),"retained 169 inode")
    bad["wrong_output"] = refused(lambda:peer["custody"](altered("image",[0,0,0]),fleet),"retained 169 inode")
    foreign = dict(fleet)
    foreign[field] = dict(fleet[field],producer_invocation_id="7"*32)
    bad["wrong_invocation"] = refused(lambda:peer["custody"](reader,foreign),"retained 169 inode")
    duplicate = dict(fleet,actual_active_private_diagnostics=fleet["actual_active_private_diagnostics"]+[fleet[field]])
    bad["overlap"] = refused(lambda:peer["prior_fleet"](reader,duplicate),"foreign live 169")
    actual = reporter["report169"](whole,read)
    need(actual["phase"]=="terminal" and actual["invocation_id"]==route.previous_iid and actual["held"]==previous_held
         and actual["lease"]==previous_lease and actual["grant"]==previous_grant,"wrong 169 loan")
    funded = deepcopy(whole)
    funded.update(available_home=whole["available_home"]+128*G,home_margin=128*G,
                  available_ram=whole["required_ram"]+G,ram_margin=G,fits=True)
    first_quote=quote(funded)
    floor=first_quote["guard_floor"]
    iid="1"*32
    funded[account+"_accounting"].update(phase="held",enrollment={"fixture":True},writer_enrolled=True,observed_floor=floor,
             owner=dict(phase="held",unit={"Id":route.unit},invocation_id=iid,release=None))
    if physical:
        qualified=quote(funded,"postguard",iid)
        common=budget["common"]
        inventory=physical["inventory"]
        high=funded["available_home"]+1
        sibling=dict(minimum_free=high,remaining_cap=16*G,overlap_growth=2*G)
        own,overlap,required=common["physical_floor"](inventory,physical["candidate"],physical["auxiliaries"],[*physical["active"],sibling])
        stronger=quote(funded,"postguard",iid,scenario=dict(physical,guard_floor=own,live_floor=overlap,required=required))
        bad["startup_charge_once"]=physical["candidate"]==whole[account+"_accounting"]["remaining_output"]+CONTROL
        bad["independent_floor"]=qualified["fits"] and qualified["guard_floor"]==inventory["minimum"]==floor
        bad["full_budget_retained"]=required>=overlap+physical["candidate"]+sibling["overlap_growth"]
        bad["foreign_held"]=refused(lambda:quote(funded,"postguard","2"*32),"different 169 held gate")
        bad["independent_increase_refused"]=not stronger["fits"] and stronger["guard_floor"]==floor and stronger["required_home"]>high
        wrong=deepcopy(funded)
        wrong[account+"_accounting"]["observed_floor"]+=1
        bad["different_installed_floor"]=refused(lambda:quote(wrong,"postguard",iid),"native guard differs from inventory")
        need(all(bad.values()),"missing physical guard or custody checks")
        return proposed,bad
    # This is the exact extra seen on both prior held transitions. Full HOME must still cover it.
    inclusive=floor+CONTROL
    joint=funded["fifth162_simultaneous_runways"]
    joint["minimum_floor"]=inclusive
    funded[key+"_joint_guard_requirement"]=inclusive+joint["total"]
    comparisons=funded["held_guard_floor_comparisons"]["comparisons"]
    comparisons[route.unit]=dict(epoch=169,invocation=iid,installed=floor,independent=floor-1,inclusive=inclusive)
    qualified=quote(funded,"postguard",iid)
    bad["startup_charge_once"]=first_quote["fits"] and first_quote["startup_allowance"]>0 and qualified["startup_allowance"]==0
    bad["independent_floor"]=qualified["fits"] and qualified["guard_floor"]==floor and qualified["inclusive_runway_floor"]==inclusive
    bad["full_budget_retained"]=qualified["required_home"]>=inclusive+joint["total"]
    bad["foreign_held"]=refused(lambda:quote(funded,"postguard","2"*32),"different 169 held gate")
    comparisons[route.unit]["independent"]=floor+1
    stronger=quote(funded,"postguard",iid)
    bad["independent_increase_refused"]=not stronger["fits"] and stronger["guard_floor"]==floor+1
    need(all(bad.values()),"missing held-floor or custody checks")
    return proposed,bad


def seventh162_assignment(booking, row, handoff, ordinal="seventh"):
    need(ordinal in ("seventh", "eighth", "ninth", "tenth", "eleventh", "twelfth", "thirteenth", "fourteenth", *RECENT162),
         "unregistered 162 checkpoint")
    prefix = ordinal+"162_"
    unit = read(handoff[prefix+"interface"])["unit"]
    protected = handoff["protected_private_assignments"].get(unit)
    closed = handoff["terminal_private_invocations"].get(unit)
    owner = booking["owner"]
    need(booking["writer_enrolled"] and booking["previous"]["terminal"] == handoff[prefix+"predecessor"]
         and (owner is None) == (row is None), "seventh 162 custody or owner differs")
    if row is None:
        need(booking["phase"] == "precharged" and protected is None and closed is None,
             "unexpected seventh 162 assignment")
        return dict(unit=unit, phase="precharged", invocation=None)
    phase, iid = row["phase"], row["producer_invocation_id"]
    actor = read(row["held_owner"])
    plan = read(actor["guard_plan"])
    need(booking["charged"] and booking["phase"] == owner["phase"] == phase
         and owner["unit"]["Id"] == row["unit"]["Id"] == actor["producer_unit"] == plan["unit"] == unit
         and owner["invocation_id"] == actor["producer_invocation_id"] == plan["invocation_id"] == iid
         and owner["actor"] == row["held_owner"] and actor == row["actor"]
         and owner["guard_plan"] == actor["guard_plan"] and booking["observed_floor"] == plan["minimum_free_bytes"]
         and owner["terminal"] == row["terminal"], "seventh 162 price and native owner differ")
    if phase == "terminal":
        need(row["terminal"] and closed == iid and protected is None, "seventh 162 terminal assignment differs")
    else:
        sample = read(row["guard"])
        need(phase in ("worker", "bootstrap") and row["unit"]["InvocationID"] == iid and closed is None
             and protected == dict(unit=unit, iid=iid, pid=row["unit"]["MainPID"], intent=row["held_owner"])
             and row["release"] and owner["release"] == row["release"] and owner["worker"] == row["worker"]
             and row["guard_plan"] == actor["guard_plan"] and sample["producer_invocation_id"] == iid
             and sample["plan_sha256"] == actor["guard_plan"]["sha256"] and sample["trip_reason"] is None,
             "seventh 162 protected assignment or guard differs")
    return dict(unit=unit, phase=phase, invocation=iid, held=row["held_owner"], guard_plan=actor["guard_plan"],
                guard=row.get("guard"), terminal=row["terminal"])


def recent162_views(contract, fleet, directory, handoff, sealed_reader):
    views = {}
    current = fleet
    if getattr(contract, "after_73355110", False):
        for ordinal in RECENT162:
            prefix = ordinal + "162"
            if prefix + "_interface" in handoff:
                peer = runpy.run_path(str(directory / (prefix + "_peer.py")))
                reader = runpy.run_path(handoff[prefix + "_reader"]["path"])
                views[ordinal] = reader["current"](current)
                current = peer["prior_fleet"](sealed_reader, current)
    return current, views


def preserved172(allocation, registration, sample):
    owner = allocation["owner"]
    phase = owner["phase"]
    need(allocation["operator"] == registration["operator"] and allocation["epoch"] == 172
         and allocation["unit"] == "horizon-retained-publish-172-20261129-v1.service"
         and allocation["memory_max"] == 8*G and allocation["cpu_micros_per_second"] == 2_000_000
         and allocation["additional_ram"] == allocation["additional_cpu"] == allocation["resource_credit_bytes"] == 0
         and not allocation["replay_lane"] and allocation["charged"] == (phase != "closed"),
         "different 172 serial publication allocation")
    if phase == "reserved":
        need(sample is None, "unexpected 172 publisher")
    else:
        need(phase in ("running","awaiting_verified_receipt","failed_drained","closed") and sample and sample["phase"] == phase,
             "172 publisher is crossing its ownership boundary")
        if phase == "closed":
            closure = read(owner["closure"])
            need(sample["actor"] == closure["actor"] and sample["terminal"] == closure["event"]
                 and closure["verified_native_ready_pair"], "different verified 172 closure")
        else:
            actor = read(owner["actor"])
            need(sample["actor"] == owner["actor"] and sample["invocation"] == actor["invocation"]
                 and owner["attempt"] == actor["attempt"], "different 172 publisher actor")
    return dict(phase=phase,sample=sample,operator=registration["operator"],charged=allocation["charged"])


def check_postguard(proof,contract):
    account, key, prior_account, route, field, held, lease, grant = registrations(contract)
    lane,old=proof["checkpoint"],proof["predecessor"]
    if grant is None:
        need(old["owner"]["unreleased_guard_closure"]==op.CLOSURE, "different closed 169 guard")
    else:
        need(old["owner"]["terminal"]==contract.end["pid1"] and contract.end["grant"]==grant and
             contract.end["private_checkpoint_matched"] and proof["siblings"].get("sixth_162_accounting"),
             "different completed 169 checkpoint or missing sixth 162 booking")
        seventh = proof["seventh162"]
        need(proof["siblings"]["seventh_162_accounting"] ==
             seventh162_assignment(seventh["booking"], seventh["observation"], proof["handoff"]),
             "different seventh 162 qualification")
        if getattr(contract,"after_73286733",False) or getattr(contract,"after_73293577",False):
            import adopt167_169
            eighth = proof["eighth162"]
            publisher = proof["publication167"]
            owner = proof["handoff"]["protected_167_publisher"]
            if getattr(contract, "after_73334571", False):
                from check169_after_73334571 import publisher_cases
                directory=Path(proof["writer_package"]["path"]).parent
                account167=publisher_cases(directory,publisher,owner=owner)["observed"]
            else:
                account167=adopt167_169.accounting(publisher,owner,read,need)
            need(proof["siblings"]["eighth_162_accounting"] ==
                 seventh162_assignment(eighth["booking"], eighth["observation"], proof["handoff"], "eighth")
                 and proof["siblings"]["publication167"] == account167
                 and proof["complete_cutover"]["endpoints"]["publication167"] == owner
                 and all(proof["checks"][name] for name in ("different_publisher","different_publisher_pid","publisher_charge")),
                 "different eighth 162 or epoch 167 publisher qualification")
    if getattr(contract, "after_73300335", False):
        ninth = proof["ninth162"]
        if getattr(contract,"after_73314141",False):
            tenth=proof["tenth162"]
            if getattr(contract,"after_73320933",False) and "eleventh162_interface" in proof["handoff"]:
                eleventh=proof["eleventh162"]
                need(proof["siblings"]["eleventh_162_accounting"]==seventh162_assignment(
                     eleventh["booking"],eleventh["observation"],proof["handoff"],"eleventh"),"different eleventh 162 reservation")
            need(proof["siblings"]["tenth_162_accounting"]==seventh162_assignment(
                 tenth["booking"],tenth["observation"],proof["handoff"],"tenth"),"different tenth 162 reservation")
        if getattr(contract,"after_73327837",False) and "twelfth162_interface" in proof["handoff"]:
            twelfth=proof["twelfth162"]
            need(proof["siblings"]["twelfth_162_accounting"]==seventh162_assignment(
                 twelfth["booking"],twelfth["observation"],proof["handoff"],"twelfth"),"different twelfth 162 reservation")
        if getattr(contract,"after_73334571",False) and "thirteenth162_interface" in proof["handoff"]:
            if getattr(contract,"after_73341365",False) and "fourteenth162_interface" in proof["handoff"]:
                item = proof["fourteenth162"]
                need(proof["siblings"]["fourteenth_162_accounting"] == seventh162_assignment(
                     item["booking"],item["observation"],proof["handoff"],"fourteenth"), "different fourteenth 162 reservation")
            thirteenth=proof["thirteenth162"]
            need(proof["siblings"]["thirteenth_162_accounting"] == seventh162_assignment(
                thirteenth["booking"],thirteenth["observation"],proof["handoff"],"thirteenth"), "different thirteenth 162 reservation")
        need(ninth["observation"] and proof["siblings"]["ninth_162_accounting"] ==
             seventh162_assignment(ninth["booking"],ninth["observation"],proof["handoff"],"ninth"),
             "different ninth 162 reservation or owner")
    if getattr(contract, "after_73355110", False):
        handoff = proof["handoff"]
        need("fifteenth162_interface" in handoff, "missing fifteenth 162 registration")
        for ordinal in RECENT162:
            prefix = ordinal + "162"
            if prefix + "_interface" in handoff:
                item = proof[prefix]
                need(proof["siblings"][ordinal + "_162_accounting"] == seventh162_assignment(
                    item["booking"], item["observation"], handoff, ordinal), "different " + ordinal + " 162 assignment")
    if getattr(contract,"after_73293577",False) and "publication172" in proof["handoff"]:
        handoff = proof["handoff"]
        sample = handoff["protected_172_publisher"]
        need(proof["complete_cutover"]["endpoints"]["publication172"] == sample and
             proof["siblings"]["publication172"] == preserved172(proof["publication172"],handoff["publication172"],sample),
             "different 172 publisher across the 169 transition")
    need(old["phase"]=="terminal" and old["owner"]["actor"]==held
         and old["owner"]["lease"]==lease and old["owner"]["invocation_id"]==route.previous_iid
         and proof["projection"]==contract.additional["held_index_access"]
         and lane["previous"]["terminal"]==contract.previous and lane["previous"]["grant"]==contract.info["previous_grant"]
         and all(row["additional_home"]==OUTPUT+CONTROL and row["additional_ram"]==row["additional_cpu"]==row["resident_bytes"]==0
                 for row in (lane,old)) and proof["siblings"] and proof["simultaneous_runways"]["epoch169"]==OUTPUT
         and all(proof["checks"].get(k) for k in ("independent_floor","independent_increase_refused","full_budget_retained",
                   "startup_charge_once","first_progress","repeatable_projection","duplicate_image")),
         "incorrect 169 retry qualification")


def run(contract,current,revision):
    account, key, prior_account, route, *_ = registrations(contract)
    pv,pdir,parent,wv,owner,active,ready=current
    need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt") and key+"_interface" not in ready,
         "use a private mount namespace before registration")
    baseline=runpy.run_path(str(pdir/"capacity.py"))["complete_roster"](False,active143_for_retry=True)
    group=Path("/sys/fs/cgroup")/Path(Path("/proc/self/cgroup").read_text().strip().removeprefix("0::/"))
    limit=int((group/"memory.max").read_text())
    quota,period=map(int,(group/"cpu.max").read_text().split())
    loan=baseline["base_169"]["native"]["adjacent_169_effective_cap"]
    old=baseline[prior_account+"_accounting"]
    workspace_margin = baseline["home_margin"]
    physical_workspace = None
    if getattr(contract, "after_73320933", False):
        if getattr(contract, "after_73334571", False):
            import check169_after_73334571 as source_check
        elif getattr(contract, "after_73327837", False):
            import check169_after_73327837 as source_check
        else:
            import check169_after_73320933 as source_check
        baseline_pin = save(route.base/f"CHECKPOINT169_REGISTRATION_ROSTER_{time.time_ns()}.json",baseline)
        derivation = (source_check.run(revision,baseline_pin,contract) if getattr(contract,"after_73334571",False)
                      else source_check.run(revision,baseline_pin))
        input_price = contract.operator.PRICING_SEAL
        directory = Path(input_price["path"]).parent
        intake = runpy.run_path(str(directory / "stage.py"))
        need(intake["package"](directory) == input_price, "different physical fixture price")
        custody = intake["inputs"]()[1]
        fs = os.statvfs(route.base)
        physical_workspace = intake["input_room"](baseline, custody, fs.f_bavail * fs.f_frsize, baseline["available_ram"])
        workspace_margin = physical_workspace["available_for_input"]
    need(limit<=512<<20 and int((group/"memory.swap.max").read_text())==0 and quota<=2*period
         and old["phase"]=="terminal" and old["owner"]["invocation_id"]==route.previous_iid and loan["selected"] and loan["producer_max"]==48*G
         and not any(r["epoch"]==169 for r in baseline["base_169"]["observed_actors"])
         and baseline["package"]==parent and baseline["writer"]==owner and workspace_margin>=2<<20
         and baseline["available_ram"]>=baseline["required_ram"]-loan["producer_max"]+limit+CONTROL
         and not os.path.lexists(route.base/"split-v1"),"occupied 169 loan or insufficient fixture resources")
    subprocess.run(["/usr/bin/mount","-t","tmpfs","-o","size=96M,noswap,mode=0700","tmpfs","/tmp"],check=True)
    scratch=Path("/tmp")
    for root in (shared.price.PRICE_ROOT,shared.price.WRITER_ROOT): overlay(scratch,root)
    price=deploy.stage("price",contract,current,revision,scratch)
    writer=deploy.stage("writer",contract,current,revision,scratch)
    p,w=(Path(x["path"]).parent for x in (price,writer))
    whole=runpy.run_path(str(p/"capacity.py"))["complete_roster"](False,active143_for_retry=True,**{key:True})
    head=whole["fleet"]
    lane,old=(whole[k+"_accounting"] for k in (account,prior_account))
    need(whole["package"]==price and whole["writer"]==owner and head==deploy.latest_fleet()
         and lane["charged"] and lane["phase"]=="precharged" and not lane["owner"] and not lane["writer_enrolled"]
         and whole["original_172_accounting"]["retained_home_cap"]==288*G and whole["private_verification167"]
         and whole["publication168_allocation"],"lost existing booking or independent work")
    peer=runpy.run_path(str(p/(key+"_peer.py")))
    proposed,checks=cases(whole,peer,runpy.run_path(str(p/(key+"_price.py"))),runpy.run_path(str(p/"fifth162_runways.py")),head,contract)
    newest = getattr(contract,"after_73286733",False) or getattr(contract,"after_73293577",False)
    successor = newest or getattr(contract,"after_73279774",False)
    slot = route.first-1 if successor else 73_272_879
    for tx in (True,False):
        progress_pin = {"interface_sha256":contract.interface["sha256"]} if getattr(contract,"after_73334571",False) else {}
        try: first("3"*32,tx,bootstrap_slot=slot,retry=not successor,**progress_pin)
        except FileNotFoundError as e: need(Path(e.filename)==route.base/"split-v1/HELD_OWNER.json","wrong progress reader")
        else: raise ValueError("progress accepted an unstarted producer")
    checks["first_progress"]=True
    checks["repeatable_projection"]=repeated_projection(peer,w,scratch,route)
    proposal=deploy.proposal(w,wv+1,owner,head,writer,contract)
    siblings=compare_assignments(whole,proposal)
    names = [prior_account+"_accounting", "fifth_162_third_accounting", "hourly170_from_73794079_accounting", "fourth_hourly_143_accounting"]
    if successor:
        names.append("sixth_162_accounting")
    for name in names:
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
    if successor:
        observer = runpy.run_path(proposal["seventh162_reader"]["path"])
        booking = whole["seventh_162_accounting"]
        fleet = read(head)
        seventh_fleet = fleet
        recent162 = {}
        if newest:
            # The seventh reader accepts a single 162 owner. The registered eighth
            # peer validates its live identity before projecting it out of that view.
            eighth_peer = runpy.run_path(str(p / "eighth162_peer.py"))
            sealed_reader = runpy.run_path(str(p / "successor_price.py"))
            eighth_fleet = fleet
            if getattr(contract, "after_73300335", False):
                ninth_peer = runpy.run_path(str(p / "ninth162_peer.py"))
                ninth_fleet=fleet
                if getattr(contract,"after_73314141",False):
                    tenth_peer=runpy.run_path(str(p/"tenth162_peer.py"))
                    tenth_fleet=fleet
                    if getattr(contract,"after_73320933",False) and "eleventh162_interface" in proposal:
                        eleventh_peer=runpy.run_path(str(p/"eleventh162_peer.py"))
                        eleventh_fleet=fleet
                        if getattr(contract,"after_73327837",False) and "twelfth162_interface" in proposal:
                            twelfth_peer=runpy.run_path(str(p/"twelfth162_peer.py"))
                            twelfth_fleet=fleet
                            if getattr(contract,"after_73334571",False) and "thirteenth162_interface" in proposal:
                                thirteenth_peer=runpy.run_path(str(p/"thirteenth162_peer.py"))
                                thirteenth_fleet=fleet
                                if getattr(contract,"after_73341365",False) and "fourteenth162_interface" in proposal:
                                    fourteenth_peer=runpy.run_path(str(p/"fourteenth162_peer.py"))
                                    fourteenth_fleet, recent162 = recent162_views(contract, fleet, p, proposal, sealed_reader)
                                    thirteenth_fleet=fourteenth_peer["prior_fleet"](sealed_reader,fourteenth_fleet)
                                twelfth_fleet=thirteenth_peer["prior_fleet"](sealed_reader,thirteenth_fleet)
                            eleventh_fleet=twelfth_peer["prior_fleet"](sealed_reader,twelfth_fleet)
                        tenth_fleet=eleventh_peer["prior_fleet"](sealed_reader,eleventh_fleet)
                    ninth_fleet=tenth_peer["prior_fleet"](sealed_reader,tenth_fleet)
                eighth_fleet = ninth_peer["prior_fleet"](sealed_reader, ninth_fleet)
            seventh_fleet = eighth_peer["prior_fleet"](sealed_reader, eighth_fleet)
        observation = observer["current"](seventh_fleet)
        siblings["seventh_162_accounting"] = seventh162_assignment(booking, observation, proposal)
    if newest:
        import adopt167_169
        eighth_reader = runpy.run_path(proposal["eighth162_reader"]["path"])
        eighth = dict(booking=whole["eighth_162_accounting"],observation=eighth_reader["current"](eighth_fleet))
        siblings["eighth_162_accounting"] = seventh162_assignment(eighth["booking"],eighth["observation"],proposal,"eighth")
        if getattr(contract, "after_73300335", False):
            reader = runpy.run_path(proposal["ninth162_reader"]["path"])
            ninth = dict(booking=whole["ninth_162_accounting"], observation=reader["current"](ninth_fleet))
            siblings["ninth_162_accounting"] = seventh162_assignment(ninth["booking"],ninth["observation"],proposal,"ninth")
        if getattr(contract,"after_73314141",False):
            tenth_reader=runpy.run_path(proposal["tenth162_reader"]["path"])
            tenth=dict(booking=whole["tenth_162_accounting"],observation=tenth_reader["current"](tenth_fleet))
            siblings["tenth_162_accounting"]=seventh162_assignment(tenth["booking"],tenth["observation"],proposal,"tenth")
        if getattr(contract,"after_73320933",False) and "eleventh162_interface" in proposal:
            eleventh_reader=runpy.run_path(proposal["eleventh162_reader"]["path"])
            eleventh=dict(booking=whole["eleventh_162_accounting"],observation=eleventh_reader["current"](eleventh_fleet))
            siblings["eleventh_162_accounting"]=seventh162_assignment(eleventh["booking"],eleventh["observation"],proposal,"eleventh")
        if getattr(contract,"after_73327837",False) and "twelfth162_interface" in proposal:
            twelfth_reader=runpy.run_path(proposal["twelfth162_reader"]["path"])
            twelfth=dict(booking=whole["twelfth_162_accounting"],observation=twelfth_reader["current"](twelfth_fleet))
            siblings["twelfth_162_accounting"]=seventh162_assignment(twelfth["booking"],twelfth["observation"],proposal,"twelfth")
        publisher = whole["publication167_allocation"]
        pub_owner = proposal["protected_167_publisher"]
        if getattr(contract,"after_73334571",False):
            from check169_after_73334571 import publisher_cases
            if "thirteenth162_interface" in proposal:
                reader=runpy.run_path(proposal["thirteenth162_reader"]["path"])
                if getattr(contract,"after_73341365",False) and "fourteenth162_interface" in proposal:
                    newest_reader=runpy.run_path(proposal["fourteenth162_reader"]["path"])
                    fourteenth=dict(booking=whole["fourteenth_162_accounting"],observation=newest_reader["current"](fourteenth_fleet))
                    siblings["fourteenth_162_accounting"]=seventh162_assignment(fourteenth["booking"],fourteenth["observation"],proposal,"fourteenth")
                thirteenth=dict(booking=whole["thirteenth_162_accounting"],observation=reader["current"](thirteenth_fleet))
                siblings["thirteenth_162_accounting"]=seventh162_assignment(thirteenth["booking"],thirteenth["observation"],proposal,"thirteenth")
            witness=publisher_cases(w,publisher,owner=pub_owner)
            siblings["publication167"]=witness["observed"]
            checks.update(witness["refused"])
        else:
            siblings["publication167"] = adopt167_169.accounting(publisher,pub_owner,read,need)
            checks["different_publisher"] = refused(lambda:adopt167_169.accounting(publisher,dict(pub_owner,invocation="f"*32),read,need),
                                                   "different epoch 167 publication reservation")
            checks["different_publisher_pid"] = refused(lambda:adopt167_169.accounting(publisher,dict(pub_owner,pid=pub_owner["pid"]+1),read,need),
                                                       "different epoch 167 publication reservation")
            checks["publisher_charge"] = refused(lambda:adopt167_169.accounting(dict(publisher,additional_home=1),pub_owner,read,need),
                                                "incorrect epoch 167 publication charge")
    recent_evidence = {}
    if getattr(contract, "after_73355110", False):
        need("fifteenth" in recent162, "missing enrolled fifteenth 162 reader")
        for ordinal, recent_row in recent162.items():
            key162 = ordinal + "_162_accounting"
            booking162 = whole[key162]
            siblings[key162] = seventh162_assignment(booking162, recent_row, proposal, ordinal)
            recent_evidence[ordinal + "162"] = dict(booking=booking162, observation=recent_row)
    if getattr(contract,"after_73293577",False) and "publication172" in ready:
        siblings["publication172"] = preserved172(whole["publication172_allocation"],ready["publication172"],
                                                  proposal["protected_172_publisher"])
    # Historical capacity providers also import named observer modules. Start
    # with the candidate writer's own imports, exactly as its production CLI does.
    exercise_args = dict(proposal=save(scratch / "HANDOFF.json", proposal), pre=active["new"],
                         old_dir=str(Path(active["new"]["program"]).parent), new_dir=str(w),
                         operation_lock=str(shared.LOCK), head=head)
    exercise_timeout = 120
    if any(getattr(contract, phase, False) for phase in ("after_73417069", "after_73423877", "after_73430871")):
        exercise_args["cutover_timeout"] = 120
        exercise_timeout = 180
    cycle = json.loads(subprocess.check_output(
        [sys.executable, "-IB", str(fixture_writer_cutover.THIS), "exercise", str(scratch)],
        input=json.dumps(exercise_args), text=True, timeout=exercise_timeout,
    ))
    proof=dict(revision=revision,interface=contract.interface,previous=contract.previous,previous_iid=route.previous_iid,
               private_mounts=True,price_parent=parent,writer_parent=owner,writer_package=ready["package"],fleet=head,
               price_members=deploy.sealed_values(price),writer_members=deploy.sealed_values(writer),handoff=proposal,
               complete_cutover=cycle,price=proposed,checks=checks,predecessor=old,checkpoint=lane,siblings=siblings,
               projection=contract.additional["held_index_access"],simultaneous_runways=whole["fifth162_simultaneous_runways"],production_started=False)
    if physical_workspace is not None:
        compiler = whole["fifth143_compiler_accounting"]
        need(compiler == baseline["fifth143_compiler_accounting"] and not compiler["resource_credit_bytes"],
             "compiler changed during 169 qualification")
        proof.update(fixture_workspace=physical_workspace,source_check=derivation,compiler143=compiler)
    if getattr(contract,"after_73314141",False):
        proof["tenth162"]=tenth
        if "eleventh_162_accounting" in siblings:
            proof["eleventh162"]=eleventh
    if getattr(contract, "after_73300335", False):
        proof["ninth162"] = ninth
    proof.update(recent_evidence)
    if "fourteenth_162_accounting" in siblings:
        proof["fourteenth162"]=fourteenth
    if "thirteenth_162_accounting" in siblings:
        proof["thirteenth162"]=thirteenth
    if "twelfth_162_accounting" in siblings:
        proof["twelfth162"]=twelfth
    if "publication172" in siblings:
        proof["publication172"] = whole["publication172_allocation"]
    if newest:
        proof["eighth162"] = eighth
        proof["publication167"] = publisher
    if successor:
        proof["seventh162"] = dict(booking=booking, observation=observation)
    check_postguard(proof,contract)
    pin=save(route.base/f"CHECKPOINT169_REGISTRATION_QA_{time.time_ns()}.json",proof)
    deploy.check_proof(pin,contract,revision)
    return dict(qualification=pin,price_version=pv+1,writer_version=wv+1,price_parent=parent,writer_parent=owner,fleet=head,
                **{k:proposed[k] for k in ("fits","home_margin","ram_margin")})
