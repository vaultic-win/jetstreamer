"""Register the exact staged fifth-143 compiler with the currently issued capacity provider."""
import argparse
import ast
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
SCRIPTS=HERE.parent
sys.path[:0]=[str(SCRIPTS/"horizon_epoch143_bounded_entry_20261126_v1/writer"),
              str(SCRIPTS/"horizon_epoch170_checkpoint_suffix"),str(SCRIPTS/"horizon_epoch169_hourly_retry")]
from checkpoint169_registration import shared
from following_prepare import git, need, read, reference, save, seal
from stage_adjacent_hourly170 import frozen, persist_members
from fourth143_operator import once
from fifth143_registration import members, signature, head, invoke, LOCK
from stage_fifth143 import sealed_member
from qualify_adjacent_hourly170 import overlay

RT=Path("/var/lib/jetstreamer/horizon_runtime_data")
BASE=RT/"epoch143-fifth-hourly-20261129-v1"
FILES=("compiler143_provider.py","compiler143_census.py","test_compiler143_census.py")


def source():
    repo=SCRIPTS.parent
    paths=[str((HERE/n).relative_to(repo)) for n in FILES]
    rev=git(repo,"log","-1","--format=%H","HEAD","--",*paths).decode().strip()
    git(repo,"merge-base","--is-ancestor",rev,"origin/account-updates")
    for p,name in zip(paths,FILES,strict=True):
        need(git(repo,"show",rev+":"+p)==(HERE/name).read_bytes(),"unpublished compiler registration "+name)
    return rev


def descriptor(operator,*,allow_previous_fixture=False):
    p=Path(operator["path"])
    need(p.parent.parent==BASE and re.fullmatch(r"parent-operator-v[1-9][0-9]*",p.parent.name)
         and p.name=="deployment-seal-receipt.json" and p.is_file() and frozen(p)==operator
         and (int(p.parent.name.split("-v")[-1])>=7 or allow_previous_fixture and p.parent.name=="parent-operator-v6"),
         "unqualified compiler package path")
    need({m["name"] for m in read(operator)["members"]}=={"book.py","compiler_funding.py","build.sh"},"unexpected compiler operator members")
    script=sealed_member(operator,"build.sh")
    return dict(schema="horizon-143-private-fifth-compiler-census-v1",operator=operator,script=script)


def derive(files, prior, scope, rev):
    old=Path(prior["path"]).parent
    version=int(re.fullmatch(r"issued-price-v([1-9][0-9]*)",old.name)[1])
    target=old.with_name(f"issued-price-v{version+1}")
    out={n:(b.replace(bytes(old),bytes(target)) if n.endswith(".py") else b,m) for n,(b,m) in files.items()
         if n!="SHA256SUMS"}
    def edit(n,a,b):
        text,mode=out[n]
        out[n]=once(text.decode(),a,b).encode(),mode
    out["compiler143_census.py"]=(Path(__file__).with_name("compiler143_census.py").read_bytes(),0o444)
    out["compiler143_registration.json"]=(json.dumps(scope,sort_keys=True,indent=2).encode()+b"\n",0o444)
    edit("capacity.py","'fifth143_preparation.py'", "'fifth143_preparation.py','compiler143_census.py','compiler143_registration.json'")
    marker="def fourth143_roster():"
    edit("capacity.py",marker,"def compiler143_roster(seconds=7200):\n    whole = whole_roster()\n"
         "    evaluator = runpy.run_path(str(Path(__file__).with_name('compiler143_census.py')))\n"
         "    room = evaluator['reservation'](whole,seconds)\n"
         "    return dict(fleet=whole['fleet'],writer=whole['writer'],package=whole['package'],compiler=whole['fifth143_compiler_accounting'],room=room,operator=evaluator['read'](evaluator['sealed'](evaluator['SCOPE'])[1])['operator'])\n\n\n"+marker)
    marker='    closed172["expose"](whole)'
    edit("capacity.py",marker,marker+"\n    compiler143 = runpy.run_path(str(Path(__file__).with_name('compiler143_census.py')))"
         "\n    compiler143['account'](whole,third143 or fourth143 or locals().get('fifth143'))")
    name="idle143_compute_return.py"
    edit(name,"def observation(core, fleet, closed, *, masked):","def observation(core, fleet, closed, *, masked, compiler=None):")
    marker="    if recorder['active']:"
    edit(name,marker,"    if compiler:\n        need(not active and not recorder['active'] and compiler['unit'] in live\n"
         "             and compiler['unit'] not in pending, 'compiler overlaps active 143 or is in transition')\n"
         "        allowed.add(compiler['unit'])\n"+marker)
    marker='    actual = observation(core, fleet, closed, masked=True)'
    edit(name,marker,"    compiler = runpy.run_path(str(Path(__file__).with_name('compiler143_census.py')))['current']()\n"
         "    actual = observation(core, fleet, closed, masked=True, compiler=compiler)")
    marker="return dict(authority=AUTHORITY, returned_ram=RETURNED, retained_ram=READER, physical_disk_release_bytes=0)"
    edit(name,marker,marker[:-1]+", compiler143=compiler)")
    ledger=json.loads(out["SOURCE.json"][0])
    need("fifth143_compiler_registration" not in ledger,"duplicate compiler registration")
    ledger.update(revision=rev,prior_shared_price=prior,fifth143_compiler_registration=scope)
    out["SOURCE.json"]=(json.dumps(ledger,sort_keys=True,indent=2).encode()+b"\n",0o444)
    for n,(b,_) in out.items():
        if n.endswith(".py"):
            ast.parse(b,filename=n)
    return target,out


def deploy(prior,scope,rev,scratch,expected=None):
    target,files=derive(members(prior),prior,scope,rev)
    values=signature(files)
    need(expected is None or expected==values,"different compiler package after qualification")
    folder=scratch/("compiler-registration-"+target.name+"-"+rev+"-"+scope["operator"]["sha256"][:16])
    staged=persist_members(folder,files,Path(prior["path"]).parent)
    package=seal(target,staged,folder/"PLAN.json")
    need(signature(members(package))==values,"compiler package differs")
    return package,values


def exercise(parent,scope,rev,scratch,owner,*,smoke=False):
    candidate,values=deploy(parent,scope,rev,scratch)
    quote=invoke(candidate,"whole_roster")
    need(quote["fifth143_compiler_accounting"]==dict(active=False,owner=None,resource_credit_bytes=0)
         and quote["package"]==candidate and quote["writer"]==owner and quote["fleet"]==head()
         and quote["fourth_hourly_143_accounting"]["owner"]["iid"]=="379ae43bb99f4d03bdd925547a831ab5",
         "wrong ordinary no-compiler census")
    priced=runpy.run_path(str(Path(candidate["path"]).with_name("compiler143_census.py")))["reservation"](quote,7200)
    if not smoke:
        compiler_root=Path(scope["operator"]["path"]).parent
        operator=runpy.run_path(str(compiler_root/"book.py"))
        op_api=runpy.run_path(str(operator["PRICER"]/"stage.py"))
        source_checkout=Path(read(frozen(operator["STAGE"]/"attempt-1796019083046421616/BOOKING.json"))["source"])
        operator["verify_source"](op_api,source_checkout)
        latest=operator["funding"](op_api,7200)
        need(latest["package"]==candidate and latest["operator"]==scope["operator"]
             and latest["writer"]==owner and latest["room"]["seconds"]==7200,"registered operator quote did not reach the candidate")
        priced=latest["room"]
    test=runpy.run_path(str(HERE/"test_compiler143_census.py"))["qualification"](candidate,scope,quote)
    result=dict(source=rev,isolated=True,smoke=smoke,production_started=False,
                parent=parent,owner=owner,scope=scope,fixture_package=candidate,members=values,checks=test,
                fleet=quote["fleet"],room=priced,running=quote["base_169"]["native"]["observed_actors"])
    return result


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode",choices=("smoke","qualify","issue"))
    ap.add_argument("operator");ap.add_argument("sha256")
    ap.add_argument("--proof",nargs=2,metavar=("PATH","SHA256"))
    a=ap.parse_args()
    need(os.geteuid()==0 and __debug__,"requires privileged immutable evidence access")
    os.umask(0o077)
    rev=source()
    scope=descriptor(dict(path=a.operator,sha256=a.sha256),allow_previous_fixture=a.mode=="smoke")
    if a.mode!="issue":
        need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt"),"requires private mounts")
        _,pdir,parent,_,owner,_,_=shared.current()
        scratch=Path("/tmp")
        subprocess.run(["mount","--make-rprivate","/"],check=True)
        subprocess.run(["mount","-t","tmpfs","-o","size=96M,noswap,nodev,nosuid,mode=0700","tmpfs",str(scratch)],check=True)
        overlay(scratch,pdir.parent)
        result=exercise(parent,scope,rev,scratch,owner,smoke=a.mode=="smoke")
        if a.mode=="smoke":
            result.pop("members")
            return result
        return save(BASE/f"COMPILER_PROVIDER_QA_{time.time_ns()}.json",result)
    need(a.proof,"requires actual compiler qualification")
    proof=dict(zip(("path","sha256"),a.proof,strict=True))
    path=Path(proof["path"])
    need(path.parent==BASE and re.fullmatch(r"COMPILER_PROVIDER_QA_[0-9]+\.json",path.name)
         and frozen(path)==proof,"wrong compiler proof")
    q=read(proof)
    need(q["source"]==rev and q["scope"]==scope and q["isolated"] and not q["smoke"] and
         not q["production_started"] and all(q["checks"].values()),"unqualified compiler package")
    with LOCK.open("rb") as locked:
        fcntl.flock(locked,fcntl.LOCK_EX)
        _,_,cur,_,owner,_,_=shared.current()
        need(owner==q["owner"] and (cur==q["parent"] or cur["path"]==q["fixture_package"]["path"]
             and signature(members(cur))==q["members"]),"price or writer advanced")
        return deploy(q["parent"],scope,rev,BASE,q["members"])[0]


if __name__=="__main__":
    print(json.dumps(main(),sort_keys=True),flush=True)
