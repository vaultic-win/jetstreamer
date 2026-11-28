"""Seal the adjacent 170 observer, shared-price extension, cadence candidate or guarded operator."""
import argparse
import ast
import fcntl
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"horizon_epoch143_bounded_entry_20261126_v1/writer")]
from closed_successor import persist
from derive143_bootstrap_retry import read_package
import adjacent_hourly170_operator as operator
import adjacent_hourly170_price as price
import adjacent_hourly170_receiver as receiver
import adjacent_hourly170_writer as writer
import hourly170_from_73780397 as route
from following_prepare import ROOT, git, need, read, reference, save, seal

PRICES = ROOT/"epoch162-first-hourly-completion-20261127-v2"
WRITERS = ROOT/"survivor172-cadence-20261122-v1"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
REPO = HERE.parents[1]


def frozen(p):
    st=p.lstat()
    need(p.resolve(strict=True)==p and p.is_file() and st.st_nlink==1 and st.st_uid==0 and not st.st_mode & 0o222,
         "changed deployed member " + str(p))
    return reference(p)


def source_revision(extra=()):
    revision = git(REPO,"rev-parse","HEAD").decode().strip()
    git(REPO,"merge-base","--is-ancestor",revision,"origin/account-updates")
    sources = (Path(__file__).name, "adjacent_hourly170_price.py", "adjacent_hourly170_receiver.py", "adjacent_hourly170_writer.py",
               "adjacent_hourly170_operator.py", "hourly170_from_73780397.py", "following_prepare.py", "next_hourly170.py",
               "next_hourly170_price.py", "stage_next_hourly170_cadence.py", "transition_v76.py",
               "derive_ram170_writer.py", "closed_successor.py", "qualify_adjacent_hourly170.py")
    for name in (*sources, *extra):
        path=(HERE/name).resolve()
        need(git(REPO,"show",revision+":"+str(path.relative_to(REPO)))==path.read_bytes(),"unpublished staging source "+name)
    return revision


def recent(directory, pattern, sealed):
    choices = [(int(match[1]), p) for p in directory.iterdir() if (match:=re.fullmatch(pattern,p.name))
               and (p/"deployment-seal-receipt.json").is_file()] if sealed else [
               (int(match[1]), p) for p in directory.iterdir() if (match:=re.fullmatch(pattern,p.name)) and p.is_file()]
    return max(choices)


def current(scope_sha, route=route):
    scope = dict(path=str(route.ROOT/"NEXT_HOURLY_WRITER_INTERFACE.json"),sha256=scope_sha)
    document=read(scope)
    need(document["previous_interface"]==route.SCOPE and document["profile"]["host_unit"]==route.UNIT
         and document["bootstrap"]==route.SLOTS[0] and document["last"]==route.SLOTS[1],
         "different interval or predecessor")
    version,pdir=recent(PRICES,r"issued-price-v([1-9][0-9]*)",True)
    writer_version,wpath=recent(WRITERS,r"FAILED166_CADENCE_V([1-9][0-9]*)_ACTIVE.json",False)
    pseal=frozen(pdir/"deployment-seal-receipt.json"); active_ref=reference(wpath); active=read(active_ref)
    wdir=Path(active["new"]["program"]).parent
    package=read(active["ready"])["package"]
    need(version>=44 and writer_version>=80 and wdir.parent==WRITERS
         and wdir.name==f"tools-cold168-retry5-failed166-v{writer_version}-entry146"
         and package==frozen(wdir/"deployment-seal-receipt.json") and not active["producer_mutations"],"different active registration lineage")
    return scope,pdir,pseal,writer_version,wdir,active_ref,active,package


def persist_members(stage, files, inherited=None):
    stage.mkdir(mode=0o700, exist_ok=True)
    need(stage.resolve(strict=True)==stage and stage.stat().st_uid==0 and not stage.stat().st_mode&0o077, "unsafe source stage")
    results={}
    for name,(body,mode) in files.items():
        need(name==Path(name).name and name not in ("SHA256SUMS","deployment-seal-receipt.json"), "unexpected output "+name)
        if name.endswith(".py"):
            ast.parse(body,filename=name)
        path=stage/name
        if inherited and (inherited/name).is_file() and (inherited/name).read_bytes()==body:
            path=inherited/name
            frozen(path)
        else:
            persist(path,body)
        results[name]=path,mode
    return results


def qualified_members(component, entries, passed, binding=None):
    if passed is None:
        return
    actual = {name:dict(sha256=reference(path)["sha256"], mode=f"{mode:o}") for name,(path,mode) in entries.items()}
    expected = dict(passed["members"][component])
    if component=="operator":
        # The native sealer timestamps its receipt. Check the real provider's typed
        # binding independently while comparing every executable byte with the fixture.
        expected.pop("binding.json")
        actual.pop("binding.json")
        need(read(reference(entries["binding.json"][0]))==binding
             and binding["preceding_writer"]==passed["previous_writer"] and binding["interface"]==passed["scope"],
             "operator receipt does not bind its qualified parent writer and interface")
    need(set(actual)==set(expected) and all(v["sha256"]==expected[k]["sha256"]
         and int(v["mode"],8)==int(expected[k]["mode"],8) for k,v in actual.items()),
         "prepared " + component + " differs from the native qualification")


def stage(component, scope_sha, source_sha, owner_sha, qualification=None, *, registration=None):
    if registration is None:
        target, observer, roster, cadence, launcher = route, receiver, price, writer, operator
        prefix, extra = "adjacent_hourly170", ()
    else:
        target, observer, roster, cadence, launcher = registration.components
        prefix, extra = observer.PREFIX, registration.sources
    scope,pdir,pseal,number,wdir,owner,active,package=current(scope_sha, target)
    revision=source_revision(extra)
    target_interface, target_receiver = prefix + "_interface", prefix + "_receiver"
    rdir=target.ROOT/"observer-modules-v1"
    if component=="receiver":
        files={k:(v,0o444) for k,v in observer.receiver_files(scope).items()}
        members=persist_members(target.ROOT/"observer-source-v1",files)
        return seal(rdir,members,target.ROOT/"OBSERVER_PLAN.json")
    recv=frozen(rdir/"deployment-seal-receipt.json")
    need(pseal["sha256"]==source_sha and owner["sha256"]==owner_sha,"price or writer advanced since coordination")
    passed=None if qualification is None else read(qualification)
    if passed is not None:
        need(passed["scope"]==scope and passed["revision"]==revision and passed["negative_disk"]<0
             and passed["premature_enrollment"] and not passed["worker_started"] and not passed["writer_activated"]
             and passed["handoff"]["registered"]==scope, "foreign or incomplete native qualification")
        if component=="price":
            need(passed["previous_price"]==pseal and passed["previous_writer"]==owner,
                 "qualified roster or native writer advanced")
        else:
            lineage=read(frozen(pdir/"SOURCE.json"))
            need(lineage["prior_shared_price"]==passed["previous_price"] and lineage[target_interface]==scope
                 and lineage[target_receiver]==recv,"live roster differs from the qualified adjacent price")
    if component=="price":
        old=read_package(pdir,source_sha)
        version=int(pdir.name[14:])+1
        destination=pdir.with_name(f"issued-price-v{version}")
        files=roster.derive(old,pseal,revision,scope,recv)
        output=target.ROOT/f"registration-price-v{version}"
        members=persist_members(output,files,pdir)
        qualified_members(component,members,passed)
        return seal(destination,members,output/"PLAN.json")
    if component=="writer":
        inherited=read_package(wdir,package["sha256"])
        destination, updates=cadence.build(inherited,owner,package,active,recv,number)
        files={name:(body,mode) for name,(body,mode) in inherited.items() if name!="SHA256SUMS"}
        for name,body in updates.items():
            files[name]=body,inherited.get(name,(None,0o444))[1]
        source=dict(source_revision=revision,previous=package,owner=owner,receiver=recv,interface=scope,updated=sorted(updates))
        files["SOURCE.json"]=(json.dumps(source,indent=2)+"\n").encode(),0o444
        output=target.ROOT/f"registration-writer-v{number+1}"
        members=persist_members(output,files,wdir)
        qualified_members(component,members,passed)
        return seal(destination,members,output/"PLAN.json")
    lineage=read(frozen(pdir/"SOURCE.json"))
    need(lineage[target_interface]==scope and lineage[target_receiver]==recv,
         "shared price has not enrolled the adjacent registration")
    ledger=read(active["ready"])
    parent=ledger["old_owner"] if ledger.get(target_interface)==scope else owner
    # A writer can descend from the first rollout before the guarded operator gets sealed.
    while read(read(parent)["ready"]).get(target_interface)==scope:
        parent=read(read(parent)["ready"])["old_owner"]
    binding=dict(provider=pseal,interface=scope,receiver=recv,source_revision=revision,preceding_writer=parent)
    files={k:(v,0o444) for k,v in launcher.members(read_package(launcher.OLD, launcher.OLD_SEAL)).items()}
    files["binding.json"]=(json.dumps(binding,indent=2)+"\n").encode(),0o444
    members=persist_members(target.ROOT/"operator-source-v1",files,launcher.OLD)
    qualified_members(component,members,passed,binding)
    return seal(target.ROOT/"operator-v1",members,target.ROOT/"OPERATOR_PLAN.json")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("component",choices=("receiver","price","writer","operator"))
    parser.add_argument("interface_sha256")
    parser.add_argument("--price-sha256")
    parser.add_argument("--writer-owner-sha256")
    parser.add_argument("--qualification",nargs=2,metavar=("PATH","SHA256"))
    args=parser.parse_args()
    need(args.component=="receiver" or args.qualification,"use the matched native fixture for the live issue")
    receipt_ref=dict(zip(("path","sha256"),args.qualification,strict=True)) if args.qualification else None
    need(os.geteuid()==0 and __debug__,"use the native sealer with validation")
    os.umask(0o077)
    with LOCK.open("rb") as file:
        fcntl.flock(file,fcntl.LOCK_EX)
        receipt=stage(args.component,args.interface_sha256,args.price_sha256,args.writer_owner_sha256,receipt_ref)
    print(json.dumps(receipt),flush=True)
