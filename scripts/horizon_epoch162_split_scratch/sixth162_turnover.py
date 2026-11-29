"""Qualify and register the sixth epoch 162 checkpoint on the existing 166 donor allocation."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import sixth162_packages as packages
import sixth162_writer as writer
from sixth162_packages import INDEX, INTERFACE, frozen, need, op, read, release
from checkpoint169_registration import shared
from checkpoint169_turnover import latest_fleet, member_values, sealed_values
from derive143_bootstrap_retry import read_package
from following_prepare import git, save, seal
from stage_adjacent_hourly170 import persist_members


def revision():
    repo = HERE.parents[1]
    paths = [HERE / n for n in ("sixth162_turnover.py","sixth162_writer.py","sixth162_packages.py","sixth162_quote.py",
             "sixth162_account.py","qualify_sixth162.py","qualify_sixth162_indexes.py","sixth162_operator.py","sixth162_release.py","fourth162_first_progress.py")]
    args = [str(p.relative_to(repo)) for p in paths]
    rev = git(repo,"log","-1","--format=%H","HEAD","--",*args).decode().strip()
    git(repo,"merge-base","--is-ancestor",rev,"origin/account-updates")
    for src,rel in zip(paths,args,strict=True):
        need(git(repo,"show",rev+":"+rel)==src.read_bytes(),"unpublished sixth source "+rel)
    return rev


def stage(component,current,rev,root,expected=None):
    pv,base,price,wv,owner,active,ready = current
    if component == "price":
        target = base.with_name(f"issued-price-v{pv+1}")
        files = packages.price(read_package(base,price["sha256"]),base,target,price,rev)
    else:
        base = Path(ready["package"]["path"]).parent
        target = base.with_name(f"tools-cold168-retry5-failed166-v{wv+1}-entry146")
        files = writer.writer(read_package(base,ready["package"]["sha256"]),base,target,wv,owner,active,ready,rev)
    wanted = member_values(files)
    need(expected is None or expected==wanted,"sixth "+component+" differs from its qualified parent")
    tmp = root / (component+"-"+target.name+"-"+rev)
    entries = persist_members(tmp,files,base)
    result = seal(target,entries,tmp/"PLAN.json")
    need(sealed_values(result)==wanted,"different sealed sixth "+component)
    return result


def proposal(directory,version,owner,head,package):
    info=packages.checked()
    args=[sys.executable,"-IB",str(directory/"status_cycle.py"),f"--check-v{version}-handoff",head["path"],head["sha256"]]
    result=json.loads(subprocess.check_output(args,timeout=180))
    need(result["package"]==package and result["old_owner"]==owner and result["fleet"]==head==latest_fleet()
         and result["sixth162_interface"]==INTERFACE and result["sixth162_predecessor"]==info["previous"]
         and result["sixth162_indexes"]==INDEX and result["sixth162_collection"]==info["previous_collection"]
         and result["sixth162_provider"]==info["provider"] and result["sixth162_reader"]==frozen(directory/"sixth162_status.py")
         and result["sixth162_reader"]["sha256"]==info["reader"]["sha256"]
         and result["terminal_private_invocations"][read(op.PRIOR)["unit"]]==op.IID and op.UNIT not in result["protected_private_assignments"],
         "different sixth 162 cadence handoff")
    return result


def validated(pin,rev):
    doc=read(pin)
    path=Path(pin["path"])
    need(path.parent==op.BASE and path.name.startswith("SIXTH162_REGISTRATION_QA_") and pin==frozen(path)
         and doc["revision"]==rev and doc["interface"]==INTERFACE and doc["indexes"]==INDEX and doc["private_mounts"]
         and doc["price_members"] and doc["writer_members"] and all(doc["checks"].values())
         and doc["cutover"]["exact_cli_exit"]==0 and doc["cutover"]["fixture_lock_transferred"]
         and not doc["cutover"]["production_lock_transferred"] and not doc["production_started"]
         and doc["writer_parent"]==doc["handoff"]["old_owner"] and doc["fleet"]==doc["handoff"]["fleet"],
         "invalid sixth 162 package qualification")
    return doc


def issue(mode,current,rev,proof):
    pv,d,price,wv,owner,active,ready=current
    if price==proof["price_parent"]:
        need(mode=="issue-price" and owner==proof["writer_parent"],"issue the qualified sixth price before the writer")
        return stage("price",current,rev,op.BASE,proof["price_members"])
    src=read(frozen(d/"SOURCE.json"))
    need(src.get("sixth162_interface")==INTERFACE and src["sixth162_revision"]==rev
         and src["prior_shared_price"]==proof["price_parent"] and sealed_values(price)==proof["price_members"],
         "different current sixth 162 price")
    if mode=="issue-price":
        return price
    if ready.get("sixth162_interface")==INTERFACE:
        need(ready["old_owner"]==proof["writer_parent"] and sealed_values(ready["package"])==proof["writer_members"],
             "another writer superseded the qualified sixth 162 handoff")
        return ready["package"] if mode=="issue-writer" else active["ready"]
    need(owner==proof["writer_parent"] and ready["package"]==proof["writer_parent_package"],"sixth writer parent changed")
    if mode=="issue-writer":
        return stage("writer",current,rev,op.BASE,proof["writer_members"])
    dest=Path(ready["package"]["path"]).parent.with_name(f"tools-cold168-retry5-failed166-v{wv+1}-entry146")
    pkg=frozen(dest/"deployment-seal-receipt.json")
    need(sealed_values(pkg)==proof["writer_members"],"unqualified sixth 162 writer")
    return save(op.BASE/f"SIXTH162_V{wv+1}_HANDOFF_{time.time_ns()}.json",proposal(dest,wv+1,owner,latest_fleet(),pkg))


def dispatch(mode,current,rev):
    info=packages.checked()
    _,directory,price,_,owner,_,ready=current
    issued=read(frozen(directory/"SOURCE.json"))
    need(issued["sixth162_interface"]==ready["sixth162_interface"]==INTERFACE and issued["sixth162_indexes"]==ready["sixth162_indexes"]==INDEX
         and issued["sixth162_collection"]==ready["sixth162_collection"]==info["previous_collection"]
         and issued["sixth162_revision"]==rev and ready["sixth162_reader"]["sha256"]==info["reader"]["sha256"],
         "unregistered sixth replay")
    launcher=runpy.run_path(str(release.PACKAGE/"launch.py"))
    layout=launcher["l"]
    spec=dict(schema="horizon-private-162-sixth-enrollment-v1",writer_active=owner,operator=info["provider"],
              capacity=frozen(directory/"sixth162_price.py"),whole_roster=price,source_commit=rev,interface=INTERFACE,
              donor=dict(path=str(layout.DONOR),sha256=layout.DONOR_SHA),fifth_terminal=info["previous"],
              previous_collection=info["previous_collection"],held_indexes=INDEX,guard_validation=info["guard_validation"],
              bootstrap=info["bootstrap"]["verified_local_custody"],kernel_qualification=info["kernel_qualification"])
    if os.path.lexists(layout.DATA):
        old,registration=layout.pinned(launcher["ENROLL"])
        actor,held=layout.pinned(layout.DATA/"HELD_OWNER.json")
        iid=actor["producer_invocation_id"]
        need(old["interface"]==INTERFACE and old["fifth_terminal"]==info["previous"] and actor["producer_unit"]==op.UNIT,
             "different existing sixth enrollment")
        if not (layout.DATA/"GRANT.json").exists():
            closure,pin=layout.pinned(layout.DATA/"UNRELEASED_GUARD_CLOSURE.json")
            need(closure["held"]==held and closure["no_grant"] and closure["invocation"]==iid and closure["enrollment"]==registration,
                 "incomplete sixth gate closure")
            return dict(invocation=iid,unreleased_closure=pin)
        grant,pin=layout.pinned(layout.DATA/"GRANT.json")
        need(grant["held"]==held and grant["iid"]==iid and grant["writer"]==registration and layout.bound(grant["postguard"])["fits"],
             "foreign sixth grant")
        return dict(invocation=iid,grant=pin)
    preview=layout.save(op.BASE/f"SIXTH162_PREVIEW_{time.time_ns()}.json",dict(spec,preview=True),0o400)
    quote=runpy.run_path(spec["capacity"]["path"])["quote"]("prestart",None,layout.profile(36),preview)
    result=dict(price=layout.save(op.BASE/f"SIXTH162_QUOTE_{time.time_ns()}.json",quote,0o400),
                **{k:quote[k] for k in ("fits","home_margin","ram_margin","guard_floor")})
    if quote["fits"]:
        launcher["validate_quote"](quote,"prestart",None,preview)
        if mode=="launch":
            result["enrollment"]=layout.save(launcher["ENROLL"],spec,0o400)
            result.update(launcher["launch"]())
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("fixture","issue-price","issue-writer","ready","quote","launch"))
    parser.add_argument("--qualification",nargs=2,metavar=("PATH","SHA256"))
    args=parser.parse_args()
    need(os.geteuid()==0 and __debug__,"run the private 162 registration controller")
    rev=revision()
    os.umask(0o077)
    with shared.LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        current=shared.current()
        if args.mode=="fixture":
            from qualify_sixth162 import qualify
            result=qualify(current,rev)
        elif args.mode in ("issue-price","issue-writer","ready"):
            need(args.qualification,"supply the exact qualification")
            result=issue(args.mode,current,rev,validated(dict(zip(("path","sha256"),args.qualification,strict=True)),rev))
        else:
            result=dispatch(args.mode,current,rev)
        print(json.dumps(result,sort_keys=True),flush=True)
