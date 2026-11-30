"""Register the seventh epoch 143 parent compiler against its closed sixth replay and native admission."""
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

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import seventh143_compiler as compiler
import sixth143_provider as old
from seventh143_inputs import ACTOR, BASE, IID, git, need, read, reference, save, seal

prior = old.prior
one = old.one
CENSUS = "e15fae98df229fad9f2178e8982080fb544ad3843f8b7b42ffd93edf80f67eb3"
ROOM = "54e10ec7bf47bcd42678057c3ce19ae2b9b64c27a8d478bb0881771163ff0634"
EXIT = dict(path=str(old.BASE/"parent-build-v1/attempt-1796044249665635966/NATIVE_EXIT.json"),
            sha256="b557bb4b795b04829c2b7a54a27dd31fed82668a0ffbacb64aa0badcaadbe85c")


def revision():
    repo = HERE.parents[1]
    names = [str(Path(module.__file__).resolve().relative_to(repo))
             for module in (sys.modules[__name__],compiler,compiler.parent,compiler.previous,old,old.prior)]
    rev = git(repo,"log","-1","--format=%H","HEAD","--",*names).decode().strip()
    git(repo,"merge-base","--is-ancestor",rev,"origin/account-updates")
    for name in names:
        need(git(repo,"show",rev+":"+name) == (repo/name).read_bytes(), "unpublished seventh compiler source "+name)
    return rev


def descriptor():
    proof = read(reference(BASE/"PARENT_COMPILER_OPERATOR.json"))
    operator = reference(compiler.DEST/"deployment-seal-receipt.json")
    files, expected = compiler.controls()
    need(proof["package"] == operator and all(proof[key] == val for key,val in expected.items())
         and all(compiler.old.member(operator,name) == body for name,body in files.items()),
         "different seventh operator, bootstrap or verified prefix")
    scope = dict(schema="horizon-143-private-seventh-compiler-census-v1",
                 operator=operator,script=reference(compiler.DEST/"build.sh"))
    return scope,proof["inputs"]["bootstrap"]["sha256"]


def members(source, scope, bootstrap):
    raw = source["sixth143_compiler_census.py"][0]
    need(sha256(raw).hexdigest() == CENSUS and sha256(source["sixth143_room.py"][0]).hexdigest()==ROOM,
         "different sixth census or compiler accounting")
    census = raw.decode()
    for before,after in ((old.BASE.name,BASE.name),(compiler.old.parent.REVISION,compiler.parent.REVISION),
                         (compiler.old.BOOTSTRAP,bootstrap),(compiler.old.PREFIX_PLAN,compiler.PREFIX_PLAN["sha256"]),
                         ("sixth143_compiler_registration.json","seventh143_compiler_registration.json"),
                         ("horizon-143-private-sixth-compiler-census-v1",scope["schema"])):
        census = one(census,before,after)
    census = census.replace("horizon-143-sixth-parent-", "horizon-143-seventh-parent-")
    room = source["sixth143_room.py"][0].decode()
    for before,after in ((str(old.BASE),str(BASE)),(old.room.IW,IID),(old.room.ACTOR,ACTOR["sha256"]),
                         (old.room.OPERATOR["sha256"],scope["operator"]["sha256"]),
                         ('BASE.with_name("epoch143-fifth-hourly-20261129-v1")','BASE.with_name('+repr(old.BASE.name)+')'),
                         ("attempt-1796024040643361015","attempt-1796044249665635966"),
                         (old.room.PRIOR_EXIT["sha256"],EXIT["sha256"]),
                         ("horizon-qualify-143-fifth-hourly-20261129-v1.service",compiler.previous.UNIT)):
        room = one(room,before,after)
    replacements = {"sixth143_compiler_accounting":"seventh143_compiler_accounting",
                    "fifth143_compiler_accounting":"sixth143_compiler_accounting",
                    "fifth_hourly_143_accounting":"sixth_hourly_143_accounting",
                    "sixth143_future_image":"seventh143_future_image","sixth143_compiler":"seventh143_compiler"}
    room = re.sub("|".join(replacements), lambda match:replacements[match[0]],room)
    return census.encode(),room.encode()


def derive(parent, rev, scope, bootstrap):
    folder = Path(parent["path"]).parent
    version = int(re.fullmatch(r"issued-price-v([1-9][0-9]*)",folder.name)[1])
    target = folder.with_name(f"issued-price-v{version+1}")
    source = prior.members(parent)
    need("seventh143_room.py" not in source, "seventh compiler already registered")
    out = {k:(b.replace(bytes(folder),bytes(target)) if k.endswith(".py") else b,m)
           for k,(b,m) in source.items() if k!="SHA256SUMS"}
    c,r = members(source,scope,bootstrap)
    out["seventh143_compiler_census.py"] = c,0o444
    out["seventh143_room.py"] = r,0o444
    out["seventh143_compiler_registration.json"] = (json.dumps(scope,sort_keys=True,indent=2)+"\n").encode(),0o444

    def edit(name, before, after):
        body,mode = out[name]
        out[name] = one(body.decode(),before,after).encode(),mode

    anchor = "'sixth143_room.py'"
    edit("capacity.py",anchor,anchor+",'seventh143_compiler_census.py','seventh143_compiler_registration.json','seventh143_room.py'")
    anchor = "def sixth143_compiler_roster(seconds=7200):"
    edit("capacity.py",anchor,'''def seventh143_compiler_roster(seconds=7200):
    whole = complete_roster(False, active143_for_retry=True)
    compiler = runpy.run_path(str(Path(__file__).with_name("seventh143_room.py")))
    room = compiler["reservation"](whole, seconds)
    return dict(fleet=whole["fleet"], writer=whole["writer"], package=whole["package"],
                compiler=whole["seventh143_compiler_accounting"], room=room, operator=compiler["OPERATOR"])


'''+anchor)
    anchor = '    return pricing["account"](debited, base["native"]["raw"]["sixth_hourly_143_owner"], owner["native"](), sixth143, owner)'
    edit("capacity.py",anchor, anchor.replace("return ","debited = ")+'''
    compiler = runpy.run_path(str(Path(__file__).with_name("seventh143_compiler_census.py")))["current"]()
    room = runpy.run_path(str(Path(__file__).with_name("seventh143_room.py")))
    return room["account"](debited, compiler, third143 or fourth143 or fifth143 or sixth143)''')
    anchor = '    need(not (compiler and sixth), "overlapping epoch 143 compiler bookings")'
    edit("idle143_compute_return.py",anchor,'''    seventh = runpy.run_path(str(Path(__file__).with_name("seventh143_compiler_census.py")))["current"]()
    need(sum(bool(owner) for owner in (compiler,sixth,seventh)) <= 1, "overlapping epoch 143 compiler bookings")''')
    edit("idle143_compute_return.py", "compiler=compiler or sixth)", "compiler=compiler or sixth or seventh)")
    edit("idle143_compute_return.py", "sixth143_compiler=sixth)", "sixth143_compiler=sixth, seventh143_compiler=seventh)")
    ledger=json.loads(out["SOURCE.json"][0])
    ledger.update(revision=rev,prior_shared_price=parent,seventh143_compiler_registration=scope)
    out["SOURCE.json"]=(json.dumps(ledger,sort_keys=True,indent=2)+"\n").encode(),0o444
    for name,(body,_) in out.items():
        if name.endswith(".py"):
            ast.parse(body,filename=name)
    return target,out


def deploy(parent,rev,where,scope,boot,expected=None):
    target, files = derive(parent,rev,scope,boot)
    sig = prior.signature(files)
    need(expected is None or sig == expected, "seventh compiler provider differs from qualification")
    stage = where/("seventh-compiler-"+target.name+"-"+rev+"-"+parent["sha256"][:12])
    staged = prior.persist_members(stage,files,Path(parent["path"]).parent)
    package = seal(target,staged,stage/"PLAN.json")
    need(prior.signature(prior.members(package)) == sig,"different installed price")
    return package,sig


def qualify(root,parent,writer,rev,scope,boot):
    need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt"),"requires private fixture mounts")
    scratch=Path("/tmp")
    subprocess.run(["mount","--make-rprivate","/"],check=True)
    subprocess.run(["mount","-t","tmpfs","-o","size=96M,noswap,nodev,nosuid,mode=0700","tmpfs",str(scratch)],check=True)
    prior.overlay(scratch,root.parent)
    packet,sig=deploy(parent,rev,scratch,scope,boot)
    module=Path(packet["path"]).with_name("capacity.py")
    query="""import json,runpy,sys
from pathlib import Path
p=Path(sys.argv[1]);sys.path.insert(0,str(p.parent))
print(json.dumps(runpy.run_path(str(p))["seventh143_compiler_roster"](7200)))"""
    q=json.loads(subprocess.check_output([sys.executable,"-IB","-c",query,str(module)],text=True))
    room=q["room"]
    need(q["package"]==packet and q["fleet"]==prior.head() and q["writer"]==writer and q["operator"]==scope["operator"]
         and q["compiler"]==dict(active=False,owner=None,resource_credit_bytes=0) and room["original_actor"]["iid"]==IID
         and room["preceding_drained"] and room["prior_compiler"]==EXIT and room["booked_ram"]==6<<30
         and room["booked_cpu_micros"]==1_000_000 and room["inherited_output_bytes"]==256<<20
         and room["fits"]==(min(room["ram_margin"],room["home_margin"])>=0), "foreign qualified price or compiler")
    proof=read(reference(BASE/"PARENT_COMPILER_OPERATOR.json"))
    fixture=old.native_fixture(scope,census_path=module.with_name("seventh143_compiler_census.py"),
                               actual_image=old.room.IMAGE,input_fixture=dict(source=str(compiler.SOURCE),inputs=proof["inputs"]))
    need(fixture["passed"], "seventh compiler namespace identity fixture failed")
    return save(BASE/f"SEVENTH_COMPILER_PROVIDER_QA_{time.time_ns()}.json",
                dict(revision=rev,parent=parent,writer=writer,scope=scope,members=sig,package=packet,
                     quote=q,native_fixture=fixture,producer_started=False))


def main(action, receipt):
    _,pdir,parent,_,writer,_,_=prior.shared.current()
    if action == "templates":
        scope=dict(schema="horizon-143-private-seventh-compiler-census-v1",
                   operator=dict(path=str(compiler.DEST/"deployment-seal-receipt.json"),sha256="a"*64),
                   script=dict(path=str(compiler.DEST/"build.sh"),sha256="9"*64))
        target,files = derive(parent,"fixture",scope,"8"*64)
        return dict(parent=parent,target=str(target),members=len(files),native_issued=False)
    rev=revision()
    scope,boot=descriptor()
    if action=="qualify": return qualify(pdir,parent,writer,rev,scope,boot)
    proof=dict(zip(("path","sha256"),receipt,strict=True))
    path=Path(proof["path"])
    need(path.parent==BASE and re.fullmatch(r"SEVENTH_COMPILER_PROVIDER_QA_[0-9]+\.json",path.name)
         and prior.frozen(path)==proof, "different seventh compiler fixture")
    q=read(proof)
    need(q["revision"]==rev and q["scope"]==scope and not q["producer_started"]
         and q["quote"]["operator"]==scope["operator"] and q["native_fixture"]["passed"],
         "different qualified source or native fixture")
    with prior.LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        _,_,active,_,live,_,_=prior.shared.current()
        need(live==q["writer"] and (active==q["parent"] or active["path"]==q["package"]["path"]
             and prior.signature(prior.members(active))==q["members"]), "provider or writer advanced")
        return deploy(q["parent"],rev,BASE,scope,boot,q["members"])[0]


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("templates","qualify","issue"))
    cli.add_argument("receipt",nargs="*")
    args=cli.parse_args()
    need(os.geteuid()==0 and __debug__,"use the receipt owner")
    os.umask(0o077)
    print(json.dumps(main(args.action,args.receipt)),flush=True)
