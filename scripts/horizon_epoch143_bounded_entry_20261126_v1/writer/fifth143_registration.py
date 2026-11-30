"""Qualify the fifth 143 price and writer privately, then issue the exact qualified bytes."""
import argparse
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
REPO = SCRIPTS.parent
sys.path[:0] = [str(HERE),str(SCRIPTS/"horizon_epoch170_checkpoint_suffix"),str(SCRIPTS/"horizon_epoch169_hourly_retry")]
from checkpoint169_registration import shared
from following_prepare import git, need, read, reference, save, seal
from stage_adjacent_hourly170 import frozen, persist_members
from qualify_adjacent_hourly170 import overlay
from fixture_writer_cutover import exercise
from fourth143_registration import head, members, signature
import fifth143_launch as route
import fifth143_price
import fifth143_writer
from stage_fifth143 import sealed_member

LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
STATIC = route.BASE/"FIFTH_STATIC.json"
FILES = ("fifth143_price.py","fifth143_runway.py","fifth143_writer.py","fifth143_transition.py",
         "fifth143_registration.py","fifth143_launch.py","stage_fifth143.py")


def revision():
    paths = [str((HERE/n).relative_to(REPO)) for n in FILES]
    rev = git(REPO,"log","-1","--format=%H","HEAD","--",*paths).decode().strip()
    git(REPO,"merge-base","--is-ancestor",rev,"origin/account-updates")
    for local,name in zip(FILES,paths,strict=True):
        need((HERE/local).read_bytes()==git(REPO,"show",rev+":"+name),"unpublished "+local)
    return rev


def static_inputs(smoke):
    if smoke:
        # A never-installed source-test binding exercises the actual idle catalog. It cannot be issued.
        dummy = {"path":str(route.BASE/"UNQUALIFIED_SOURCE_TEST.json"),"sha256":"a"*64}
        static = dict(contract=dict(dummy,path=str(route.BASE/"contract-v1/LAUNCH_PROFILE.json")),operator=dummy,inputs=route.ACCEPTED)
        old = {n:Path(sealed_member(route.OLD_OPERATOR,n)["path"]).read_text()
               for n in ("launch_fourth_hourly143.py","fourth143_guard.py","capture_fourth_hourly143.py")}
        return static,route.members(old)["fifth143_guard.py"]
    info = read(frozen(STATIC))
    need(info["inputs"]==route.ACCEPTED and read(info["contract"])["operator"]==info["operator"]
         and read(info["qualified_parent"])["outcome"]=="qualified" and not info["producer_started"],
         "missing qualified fifth parent or operator")
    guard = sealed_member(info["operator"],"fifth143_guard.py")
    return info,Path(guard["path"]).read_text()


def build(kind, parent, owner, active, ready, static, rev, guard, scratch, expected=None):
    if kind == "price":
        target, files = fifth143_price.derive(members(parent),parent,static,rev,guard)
    else:
        target, files = fifth143_writer.derive(members(parent),owner,active,ready,static,rev,guard)
    digest = signature(files)
    if expected is not None:
        need(digest==expected,"different "+kind+" bytes after qualification")
    local = scratch/(target.name+"-"+rev+"-"+parent["sha256"][:12])
    staged = persist_members(local, files, Path(parent["path"]).parent)
    package = seal(target,staged,local/"DEPLOY.json")
    need(signature(members(package))==digest,"deployed "+kind+" differs")
    return package,digest


def invoke(package, action, *args):
    path = Path(package["path"]).parent/"capacity.py"
    cmd = [sys.executable,"-IB","-c","import json,runpy,sys; print(json.dumps(runpy.run_path(sys.argv[1])[sys.argv[2]]()))",str(path),action]
    return json.loads(subprocess.check_output(cmd,text=True,timeout=240))


def projection_cases(view,pop,fleet,parent,status):
    need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt"),"private forecast projection required")
    profile = view.PROFILE
    iid = "a"*32
    actor = dict(unit=profile.unit, contract=profile.contract, producer_invocation_id=iid)
    pin = save(Path("/tmp")/"fifth-source-fixture-actor.json",actor)
    row = dict(epoch=143,phase="bootstrap",unit=dict(Id=profile.unit,InvocationID=iid,MainPID="1234"),actor=actor,
               held_owner=pin,canonical_replay_claimed=False,archive_publication_authorized=False,resource_credit_bytes=0,
               observer_config=None,transaction_replay_claimed=False)
    def with_row(candidate):
        return dict(fleet,**{profile.field:candidate},actual_active_private_diagnostics=[
            *fleet["actual_active_private_diagnostics"],candidate])
    need(view.legacy_fleet(with_row(row))==fleet,"fifth projection lost fourth history or a sibling")
    bad = dict(row,unit=dict(row["unit"],InvocationID="b"*32))
    try:
        view.legacy_fleet(with_row(bad))
    except (ValueError,RuntimeError,AssertionError):
        pass
    else:
        raise ValueError("foreign fifth invocation was accepted")
    config = dict(range="143",producer_unit=profile.unit,expected_producer_invocation_id=iid)
    context = SimpleNamespace(next_cfg=dict(diagnostic_replays=[dict(range="162"),dict(range="143")]))
    pop.project_all(context,[(profile,dict(row,phase="worker",observer_config=config))])
    need(context.next_cfg["diagnostic_replays"]==[dict(range="162"),config],"wrong fifth observer or displaced sibling")
    previous = read(status)
    now = datetime.now(timezone.utc)
    clock = SimpleNamespace(now=now,stamp=now.isoformat(),prior=dict(inventory=previous["delivery_forecast"]["inventory"]))
    forecast, detail = view.forecast(clock,row,previous)
    preceding,_ = view.forecast(clock,parent,previous)
    need(detail[view.ACTOR_FIELD]==pin and detail[view.PROGRESS_FIELD] is None and detail["producer_invocation_id"]==iid
         and forecast["estimated_remaining_millis"]==sum(detail["planning_milliseconds"].values())
         and forecast["phase"]==preceding["phase"]=="verification" and forecast["epoch"]==143
         and detail["delivery_forecast"]["projected_archive_bytes"]>0,"wrong fifth ETA or missing fourth history")
    return dict(bootstrap_forecast=forecast["phase"],rejected_foreign_invocation=True,observer_projection=True,
                sibling_census_preserved=True)


def writer_checks(package, owner, version, static, smoke, *, fixture=False):
    directory = Path(package["path"]).parent
    fleet_ref = head()
    fleet = read(fleet_ref)
    api = runpy.run_path(str(directory/"status_cycle.py"))
    pop = api["hourly_population"]
    view = api["fifth_hourly143"]
    parent = fleet[view.previous.PROFILE.field]
    need(view.PROFILE.unit==route.UNIT and view.PROFILE.contract==static["contract"]
         and view.PROFILE.bootstrap==route.FIRST-1 and view.PROFILE.terminal==route.LAST,
         "wrong fifth reader scope")
    context = SimpleNamespace(fleet=fleet,fleet_ref=fleet_ref,sample_ref=parent["observer"])
    rows = pop.census(context)
    pop.recheck_all(rows)
    need(rows[-1]==(view.PROFILE,None) and rows[-2][1]["held_owner"]==parent["held_owner"]
         and rows[-2][1]["native_terminal"]==parent["native_terminal"] and parent["actor"]["producer_invocation_id"]==route.PREVIOUS,
         "lost closed fourth interval or competing fifth worker")
    protected, closed = api[f"transition_v{version}"].native_assignments(fleet)
    need(closed[parent["unit"]["Id"]]==route.PREVIOUS and route.UNIT not in protected,"foreign fifth owner")
    status, = (r["current_authenticated_status_receipt"] for r in fleet["epochs"] if r["epoch"]==143)
    need(view.baseline(status)==status,"changed 143 public status chain")
    result = dict(fleet=fleet_ref,closed_143=route.PREVIOUS,protected=protected,public_baseline=status,prestart=True)
    if fixture:
        result["projection_cases"] = projection_cases(view,pop,fleet,parent,status)
    if smoke:
        return result
    handoff = json.loads(subprocess.check_output([sys.executable,"-IB",str(directory/"status_cycle.py"),
             f"--check-v{version}-handoff",fleet_ref["path"],fleet_ref["sha256"]],text=True,timeout=180))
    need(handoff["package"]==package and handoff["old_owner"]==owner
         and handoff["fifth_hourly143_contract"]==static["contract"] and handoff["fifth_hourly143_operator"]==static["operator"]
         and handoff["fifth_hourly143_prefix"]==read(static["contract"])["prefix_acceptance"]
         and handoff["fifth_hourly143_guard"]==frozen(directory/"fifth143_guard.py")
         and handoff["fifth_hourly143_reader"]==frozen(directory/"fifth_hourly143.py")
         and handoff["terminal_private_invocations"][parent["unit"]["Id"]]==route.PREVIOUS,"different ordinary handoff")
    result["handoff"] = handoff
    return result


def qualify(current, rev, smoke):
    pv,pdir,prior,wv,owner,active,ready = current
    need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt"),"requires a private mount namespace")
    static,guard = static_inputs(smoke)
    scratch = Path("/tmp")
    subprocess.run(["mount","--make-rprivate","/"],check=True)
    subprocess.run(["mount","-t","tmpfs","-o","size=96M,noswap,nodev,nosuid,mode=0700","tmpfs",str(scratch)],check=True)
    original = (pdir.parent, Path(ready["package"]["path"]).parent.parent)
    for family in original:
        overlay(scratch,family)
    p,pfiles = build("price",prior,owner,active,ready,static,rev,guard,scratch)
    w,wfiles = build("writer",ready["package"],owner,active,ready,static,rev,guard,scratch)
    whole = invoke(p,"whole_roster")
    need(whole["package"]==p and whole["writer"]==owner and whole["fleet"]==head() and
         whole["fifth_hourly_143_accounting"]==dict(phase="prepared",owner=None,charged=False)
         and whole["fourth_hourly_143_accounting"]["phase"]=="drained"
         and whole["fourth_hourly_143_accounting"]["owner"]["iid"]==route.PREVIOUS
         and whole["fourth_hourly_143_accounting"]["combined_ram"]==41<<30,
         "different incumbent or newly charged idle worker")
    price_result = dict(phase=whole["fifth_hourly_143_accounting"],fleet=whole["fleet"],
                        existing=whole["base_169"]["native"]["observed_actors"])
    if smoke:
        calc=runpy.run_path(str(Path(p["path"]).parent/"fifth143_runway.py"))
        budget, evaluated=calc["physical_admission"](whole,"prestart",None,60<<30,28_800)
        need(budget["candidate"]==(60<<30)+(64<<20) and budget["guard_floor"]==budget["inventory"]["minimum"]
             and {a["unit"] for a in budget["active"]}=={a["unit"] for a in price_result["existing"]},
             "wrong lifetime reservation or omitted sibling")
        price_result.update(prospective_upper_bound_only=True,physical=budget,
                            read_time_home_margin=evaluated["home_margin"],read_time_ram_margin=evaluated["ram_margin"])
    else:
        q = invoke(p,"fifth143_roster")
        row = q["fifth_hourly_143_accounting"]
        disk = q["fifth143_physical"]
        need(q["package"]==p and q["writer"]==owner and q["fleet"]==whole["fleet"]
             and row["charged"] and row["phase"]=="prospective" and not row["owner"]
             and row["additional_cpu"]==row["additional_ram"]==0 and row["combined_ram"]==41<<30
             and row["remaining_runway"]+row["current_tree"]==60<<30
             and disk["candidate"]==row["remaining_runway"]+(64<<20)
             and disk["guard_floor"]==disk["inventory"]["minimum"] and disk["required"]==q["required_home"]
             and q["fits"]==(min(q["home_margin"],q["ram_margin"])>=0),"unbound fifth physical quote")
        price_result.update(fits=q["fits"],home_margin=q["home_margin"],ram_margin=q["ram_margin"],physical=disk)
    checked = writer_checks(w,owner,wv+1,static,smoke,fixture=True)
    record = dict(source=rev,price_parent=prior,writer_parent=owner,writer_package=ready["package"],
                  fixture_price=p,fixture_writer=w,price=price_result,writer=checked,source_only=smoke,
                  isolated=True,production_started=False)
    if smoke:
        return record
    isolated = exercise(scratch,save(scratch/"FIFTH_HANDOFF.json",checked["handoff"]),active["new"],
                        Path(ready["package"]["path"]).parent,Path(w["path"]).parent,LOCK,checked["fleet"])
    need(isolated["exact_cli_exit"]==0 and isolated["fixture_lock_transferred"] and not isolated["production_lock_transferred"],
         "private writer takeover unverified")
    record.update(static=frozen(STATIC),price_members=pfiles,writer_members=wfiles,cutover=isolated)
    return save(route.BASE/f"FIFTH_REGISTRATION_QA_{time.time_ns()}.json",record)


def issue(mode, current, rev, proof):
    pv,pdir,active_price,wv,owner,active,ready = current
    path = Path(proof["path"])
    need(path.parent==route.BASE and re.fullmatch(r"FIFTH_REGISTRATION_QA_[0-9]+\.json",path.name)
         and frozen(path)==proof,"wrong fifth qualification receipt")
    passed = read(proof)
    need(passed["source"]==rev and not passed["source_only"] and passed["isolated"] and not passed["production_started"]
         and passed["writer_parent"]==owner and passed["writer_package"]==ready["package"] and passed["static"]==frozen(STATIC)
         and passed["cutover"]["exact_cli_exit"]==0 and passed["cutover"]["fixture_lock_transferred"]
         and not passed["cutover"]["production_lock_transferred"],"different parent or unqualified handoff")
    prior = passed["price_parent"]
    static,guard = static_inputs(False)
    if mode=="issue-price":
        need(active_price==prior or signature(members(active_price))==passed["price_members"],"price advanced")
        return build("price",prior,owner,active,ready,static,rev,guard,route.BASE,passed["price_members"])[0]
    need(signature(members(active_price))==passed["price_members"] and active_price["path"]==passed["fixture_price"]["path"],
         "fifth price must be installed on its qualified parent")
    if mode=="issue-writer":
        return build("writer",ready["package"],owner,active,ready,static,rev,guard,route.BASE,passed["writer_members"])[0]
    writer = frozen(Path(passed["fixture_writer"]["path"]))
    need(signature(members(writer))==passed["writer_members"],"unqualified installed writer")
    result = writer_checks(writer,owner,wv+1,static,False)
    return save(route.BASE/f"FIFTH_WRITER_HANDOFF_{time.time_ns()}.json",result["handoff"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("parents","smoke","qualify","issue-price","issue-writer","ready"))
    parser.add_argument("--proof",nargs=2,metavar=("PATH","SHA256"))
    args=parser.parse_args()
    os.umask(0o077)
    need(os.geteuid()==0 and __debug__,"requires privileged immutable receipt access")
    if args.mode=="parents":
        pv,_,prior,wv,owner,_,_=shared.current()
        return dict(price_version=pv,price=prior,writer_version=wv,writer=owner)
    rev=revision()
    if args.mode in ("smoke","qualify"):
        return qualify(shared.current(),rev,args.mode=="smoke")
    need(args.proof,"qualified package proof required")
    with LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        return issue(args.mode,shared.current(),rev,dict(zip(("path","sha256"),args.proof,strict=True)))


if __name__=="__main__":
    print(json.dumps(main(),sort_keys=True),flush=True)
