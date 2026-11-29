"""Exercise the complete price, sole-writer transition and predecessor image in an isolated mount namespace."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

import checkpoint169_turnover as deploy
from checkpoint169_registration import need, read, shared
from following169_registration import ACCOUNT, KEY, OLD_ACCOUNT, OLD_KEY, ROUTE
from following_prepare import save
from fixture_writer_cutover import exercise
from next169_first_progress import first
from qualify_adjacent_hourly170 import overlay
from qualify_checkpoint169 import cases
from qualify_fifth162_retry import compare_assignments


def repeated_projection(peer, writer, scratch, route=ROUTE):
    iid = "3" * 32
    actor = {"producer_unit": route.unit, "producer_invocation_id": iid}
    held = save(scratch / "PROJECTION_FIXTURE_HELD.json", actor)
    row = dict(epoch=169, phase="worker", unit={"Id": route.unit, "InvocationID": iid}, actor=actor,
               held_owner=held, producer_invocation_id=iid, canonical_replay_claimed=False,
               archive_publication_authorized=False, resource_credit_bytes=0)
    sibling = {"epoch": 170}
    fleet = {route.field: row, "actual_active_private_diagnostics": [sibling, row]}
    expected = {"actual_active_private_diagnostics": [sibling]}
    def held_actor(path):
        need(path == route.base / "split-v1/HELD_OWNER.json", "price opened another held owner")
        return actor, held
    def price_view(value):
        return peer["prior_fleet"]({"read": held_actor}, value)
    price_once = price_view(fleet)
    need(price_once == expected and price_view(price_once) == expected, "169 price projection lost the sibling or retained an active row")
    # Load the exact staged writer the same way as its normal CLI, in a separate interpreter.
    code = """import json, runpy, sys
from pathlib import Path
entry = Path(sys.argv[1])
route = runpy.run_path(str(entry))["retry169_status"]
assert route.UNIT == sys.argv[2]
fleet = json.load(sys.stdin)
once = route.legacy_fleet(fleet)
print(json.dumps([once, route.legacy_fleet(once)]))"""
    output = subprocess.check_output([sys.executable, "-IB", "-c", code, str(writer / "status_cycle.py"), route.unit],
                                     input=json.dumps(fleet).encode(), timeout=60)
    need(json.loads(output) == [expected, expected], "169 writer projection lost the sibling or retained an active row")
    return True


def check_following(proof, contract):
    old=proof["predecessor"]
    need(proof["projection"] == contract.additional["held_index_access"] and proof["checks"]["startup_charge_once"]
         and proof["checks"]["first_progress_held_owner"]
         and proof["checks"]["duplicate_image"] and proof["checks"]["repeatable_projection"] and proof["siblings"] and old["owner"]["invocation_id"] == ROUTE.previous_iid
         and old["owner"]["actor"] == contract.info["previous_held"] and old["owner"]["lease"] == contract.info["previous_lease"]
         and old["phase"] == "terminal" and old["charged"] and old["additional_home"] == (4<<30)+(64<<20)
         and old["resident_bytes"] == old["additional_ram"] == old["additional_cpu"] == 0
         and proof["checkpoint"]["previous"]["terminal"] == contract.previous and
         proof["checkpoint"]["previous"]["grant"] == contract.info["previous_grant"], "custody or shared native fixture changed")


def run(contract, current, revision):
    pv,pdir,parent,wv,owner,active,ready=current
    need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt") and KEY+"_interface" not in ready,"use a disjoint private fixture")
    base=runpy.run_path(str(pdir/"capacity.py"))["complete_roster"](False,active143_for_retry=True)
    group=Path("/sys/fs/cgroup")/Path(Path("/proc/self/cgroup").read_text().strip().removeprefix("0::/"))
    cap=int((group/"memory.max").read_text())
    quota,period=map(int,(group/"cpu.max").read_text().split())
    loan=base["base_169"]["native"]["adjacent_169_effective_cap"]
    need(cap<=512<<20 and int((group/"memory.swap.max").read_text())==0 and quota<=2*period
         and loan["selected"] and loan["producer_max"]==48<<30 and base["package"]==parent and base["writer"]==owner
         and not any(r["epoch"]==169 for r in base["base_169"]["observed_actors"])
         and base[OLD_ACCOUNT+"_accounting"]["owner"]["invocation_id"]==ROUTE.previous_iid
         and not os.path.lexists(ROUTE.base/"split-v1"),"169 loan is occupied or fixture bounds changed")
    room=base["available_ram"]-(base["required_ram"]-loan["producer_max"]+cap+(64<<20))
    need(room>=0 and base["home_margin"]>=2<<20,"fixture lacks its idle-lane allowance")
    subprocess.run(["/usr/bin/mount","-t","tmpfs","-o","size=96M,noswap,mode=0700","tmpfs","/tmp"],check=True)
    scratch=Path("/tmp")
    for directory in (shared.price.PRICE_ROOT,shared.price.WRITER_ROOT):
        overlay(scratch,directory)
    price=deploy.stage("price",contract,current,revision,scratch)
    writer=deploy.stage("writer",contract,current,revision,scratch)
    p,w=(Path(r["path"]).parent for r in (price,writer))
    whole=runpy.run_path(str(p/"capacity.py"))["complete_roster"](False,active143_for_retry=True,**{KEY:True})
    head=whole["fleet"]
    lane,old=(whole[k+"_accounting"] for k in (ACCOUNT,OLD_ACCOUNT))
    need(whole["package"]==price and whole["writer"]==owner and head==deploy.latest_fleet() and lane["charged"]
         and lane["owner"] is None and not lane["writer_enrolled"] and lane["phase"]=="precharged"
         and lane["additional_home"]==(4<<30)+(64<<20) and lane["additional_cpu"]==lane["additional_ram"]==0
         and whole["original_172_accounting"]["retained_home_cap"]==288<<30 and whole["private_verification167"]
         and whole["publication168_allocation"] and whole["third143_exit_recorder"]
         and whole["hourly170_from_73787145_accounting"]["scope"]==ready["hourly170_from_73787145_interface"],
         "shared candidate lost a current owner or added a second 169 compute booking")
    rules=runpy.run_path(str(p/(KEY+"_price.py")))
    joint=runpy.run_path(str(p/"fifth162_runways.py"))
    peer=runpy.run_path(str(p/(KEY+"_peer.py")))
    proposed,bad=cases(whole,lane,rules,joint,peer,contract,head,account=ACCOUNT,previous_account=OLD_ACCOUNT,measured_startup=True)
    # Both recorders must resolve the registered reader and this interval's own held producer.
    for transactions in (False, True):
        try:
            first("3" * 32, transactions, bootstrap_slot=ROUTE.first - 1)
        except FileNotFoundError as error:
            need(Path(error.filename) == ROUTE.base / "split-v1/HELD_OWNER.json", "first progress opened a different path")
        else:
            raise ValueError("first progress accepted an unstarted producer")
    bad["first_progress_held_owner"] = True
    bad["repeatable_projection"] = repeated_projection(peer, w, scratch)
    from qualify_checkpoint169 import refused
    bad["duplicate_image"]=refused(lambda:peer["checked_reserve"](whole,True),"duplicate 169 image")
    incumbent=joint["report169"](whole,read)
    need(incumbent["phase"]=="terminal" and incumbent["invocation_id"]==ROUTE.previous_iid and
         incumbent["grant"]==contract.info["previous_grant"] and incumbent["lease"]==contract.info["previous_lease"],"different 169 predecessor")
    handoff=deploy.proposal(w,wv+1,owner,head,writer,contract)
    siblings=compare_assignments(whole,handoff)
    for field in ("fifth_162_retry_accounting", "fifth_162_third_accounting", OLD_ACCOUNT + "_accounting",
                  "hourly170_from_73787145_accounting"):
        booked = whole.get(field, {})
        actor = booked.get("owner") or booked.get("actor")
        if actor is None:
            continue
        unit = actor["unit"]
        if isinstance(unit, dict):
            unit = unit["Id"]
        iid = actor.get("invocation_id") or actor.get("invocation") or actor.get("iid")
        if actor["phase"] in ("terminal", "drained"):
            registered = handoff["terminal_private_invocations"].get(unit)
        else:
            registered = handoff["protected_private_assignments"].get(unit, {}).get("iid")
        need(iid and registered == iid, "different writer and price assignment for " + unit)
        siblings[field] = {"unit": unit, "phase": actor["phase"], "invocation": iid}

    need(handoff[OLD_KEY+"_interface"]==ready[OLD_KEY+"_interface"] and handoff["closed169_retry"]==ready["closed169_retry"]
         and handoff["third143_guard_retry"]==ready["third143_guard_retry"] and
         handoff["hourly170_from_73787145_interface"]==ready["hourly170_from_73787145_interface"],"handoff lost a local owner")
    cycle=exercise(scratch,save(scratch/"HANDOFF.json",handoff),active["new"],Path(active["new"]["program"]).parent,w,shared.LOCK,head)
    result=dict(revision=revision,interface=contract.interface,previous=contract.previous,previous_iid=ROUTE.previous_iid,
                private_mounts=True,price_parent=parent,writer_parent=owner,writer_package=ready["package"],
                price_members=deploy.sealed_values(price),writer_members=deploy.sealed_values(writer),handoff=handoff,fleet=head,
                complete_cutover=cycle,price=proposed,checks=bad,predecessor=old,checkpoint=lane,
                projection=contract.additional["held_index_access"],siblings=siblings,simultaneous_runways=whole["fifth162_simultaneous_runways"],
                production_started=False)
    pin=save(ROUTE.base/f"CHECKPOINT169_REGISTRATION_QA_{time.time_ns()}.json",result)
    deploy.check_proof(pin,contract,revision)
    return dict(qualification=pin,price_version=pv+1,writer_version=wv+1,price_parent=parent,writer_parent=owner,fleet=head,
                **{k:proposed[k] for k in ("fits","home_margin","ram_margin")})
