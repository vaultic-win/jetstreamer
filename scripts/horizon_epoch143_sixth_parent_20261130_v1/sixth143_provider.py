"""Qualify the sixth epoch 143 compiler extension against the installed price provider."""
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
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch143_fifth_parent_20261129_v1")]
import compiler143_provider as prior
import sixth143_compiler as compiler
import sixth143_room as room
from following_prepare import git, need, read, reference, save, seal
from sixth143_parent import one
from test_compiler143_native import exercise as native_fixture

BASE = compiler.BASE
CENSUS_SHA = "916b7e57d9c5ced64415e1a2e45b7d91a729c3ead1f8db31611501080b5a5027"
FILES = (Path(__file__), Path(room.__file__), Path(compiler.__file__), Path(native_fixture.__code__.co_filename))


def revision():
    repo = HERE.parents[1]
    paths = [str(p.relative_to(repo)) for p in FILES]
    rev = git(repo, "log", "-1", "--format=%H", "HEAD", "--", *paths).decode().strip()
    git(repo, "merge-base", "--is-ancestor", rev, "origin/account-updates")
    for path, name in zip(FILES, paths, strict=True):
        need(git(repo, "show", rev+":"+name) == path.read_bytes(), "unpublished compiler extension " + path.name)
    return rev


def descriptor():
    sealed = read(room.OPERATOR)
    script = reference(compiler.DEST / "build.sh")
    proof = read(reference(BASE / "PARENT_COMPILER_OPERATOR.json"))
    need(proof["package"] == room.OPERATOR and sealed["destination"] == str(compiler.DEST)
         and proof["source_revision"] == compiler.parent.REVISION and
         script["sha256"] == "6904876d467460ec9eef6a58c4fad49c7de4ca0db443f3343da952b4e724df00",
         "different sealed sixth compiler")
    return dict(schema="horizon-143-private-sixth-compiler-census-v1", operator=room.OPERATOR, script=script)


def census(raw):
    need(sha256(raw).hexdigest() == CENSUS_SHA, "different authenticated fifth compiler census")
    code = raw.decode().split("def account(whole,prospective_143):")[0]
    need(code.endswith("\n\n") and "def current():" in code, "different census boundary")
    for a, b in (
        ("epoch143-fifth-hourly-20261129-v1", BASE.name),
        ("compiler143_registration.json", "sixth143_compiler_registration.json"),
        (compiler.parent.PREVIOUS, compiler.parent.REVISION),
        ("4be50f49c0f6599bafa8ee436f174ede508673615c57364a29501a4a8f176f12", compiler.BOOTSTRAP),
        ("d6b85b99688895600620310d031018c1843e897bfc1f5cb3ff1e3710251abc04", compiler.PREFIX_PLAN),
        ('PREC = "379ae43bb99f4d03bdd925547a831ab5"\n', ""),
        ("horizon-143-private-fifth-compiler-census-v1","horizon-143-private-sixth-compiler-census-v1"),
    ):
        code = one(code,a,b)
    need(code.count("horizon-143-fifth-parent-") == 2, "different compiler unit patterns")
    return code.replace("horizon-143-fifth-parent-","horizon-143-sixth-parent-").encode()


def derive(parent, rev):
    old = Path(parent["path"]).parent
    version = int(re.fullmatch(r"issued-price-v([1-9][0-9]*)", old.name)[1])
    target = old.with_name(f"issued-price-v{version+1}")
    source = prior.members(parent)
    out = {k:(b.replace(bytes(old),bytes(target)) if k.endswith(".py") else b,m)
           for k,(b,m) in source.items() if k!="SHA256SUMS"}
    scope = descriptor()
    out["sixth143_compiler_census.py"] = census(source["compiler143_census.py"][0]),0o444
    out["sixth143_compiler_registration.json"] = (json.dumps(scope,sort_keys=True,indent=2)+"\n").encode(),0o444
    out["sixth143_room.py"] = Path(room.__file__).read_bytes(),0o444

    def edit(name, old_text, new_text):
        body, mode = out[name]
        out[name] = one(body.decode(),old_text,new_text).encode(),mode

    marker = "'compiler143_registration.json'"
    edit("capacity.py",marker,marker+",'sixth143_compiler_census.py','sixth143_compiler_registration.json','sixth143_room.py'")
    marker = "def compiler143_roster(seconds=7200):"
    edit("capacity.py",marker,'''def sixth143_compiler_roster(seconds=7200):
    whole = complete_roster(False, active143_for_retry=True)
    compiler = runpy.run_path(str(Path(__file__).with_name("sixth143_room.py")))
    room = compiler["reservation"](whole, seconds)
    return dict(fleet=whole["fleet"], writer=whole["writer"], package=whole["package"],
                compiler=whole["sixth143_compiler_accounting"], room=room, operator=compiler["OPERATOR"])


'''+marker)
    marker = "    return calculator['account'](debited,base['native']['raw']['fifth_hourly_143_owner'],fifth['native'](),fifth143,fifth)"
    edit("capacity.py",marker,marker.replace("return ", "debited = ") + '''
    sixth = runpy.run_path(str(Path(__file__).with_name("sixth143_compiler_census.py")))["current"]()
    room = runpy.run_path(str(Path(__file__).with_name("sixth143_room.py")))
    return room["account"](debited, sixth, third143 or fourth143 or fifth143)''')
    marker = "    actual = observation(core, fleet, closed, masked=True, compiler=compiler)"
    edit("idle143_compute_return.py",marker,'''    sixth = runpy.run_path(str(Path(__file__).with_name("sixth143_compiler_census.py")))["current"]()
    need(not (compiler and sixth), "overlapping epoch 143 compiler bookings")
    actual = observation(core, fleet, closed, masked=True, compiler=compiler or sixth)''')
    edit("idle143_compute_return.py","compiler143=compiler)","compiler143=compiler, sixth143_compiler=sixth)")
    ledger = json.loads(out["SOURCE.json"][0])
    need("sixth143_compiler_registration" not in ledger, "compiler already registered")
    ledger.update(revision=rev, prior_shared_price=parent, sixth143_compiler_registration=scope)
    out["SOURCE.json"] = (json.dumps(ledger,sort_keys=True,indent=2)+"\n").encode(),0o444
    for name,(body,_) in out.items():
        if name.endswith(".py"):
            ast.parse(body, filename=name)
    return target,out


def deploy(parent, rev, scratch, expected=None):
    target, files = derive(parent,rev)
    sig = prior.signature(files)
    need(expected is None or expected == sig, "compiler provider differs from its qualification")
    folder = scratch/("sixth-compiler-"+target.name+"-"+rev+"-"+parent["sha256"][:12])
    staged = prior.persist_members(folder,files,Path(parent["path"]).parent)
    package = seal(target,staged,folder/"PLAN.json")
    need(prior.signature(prior.members(package))==sig, "different installed compiler provider")
    return package,sig


def check(parent, rev, live, scratch):
    package, sig = deploy(parent,rev,scratch)
    # Fresh interpreter per call preserves each sealed provider's module identities.
    program = Path(package["path"]).with_name("capacity.py")
    query = """import json,runpy,sys
from pathlib import Path
p=Path(sys.argv[1]);sys.path.insert(0,str(p.parent))
q=runpy.run_path(str(p))['sixth143_compiler_roster'](7200)
print(json.dumps(q))"""
    sample = json.loads(subprocess.check_output([sys.executable,"-IB","-c",query,str(program)],text=True))
    need(sample["package"]==package and sample["writer"]==live and sample["fleet"]==prior.head()
         and sample["operator"]==room.OPERATOR and sample["compiler"]==dict(active=False,owner=None,resource_credit_bytes=0),
         "different native compiler price or fleet")
    room_probe = sample["room"]
    need(room_probe["original_actor"]["iid"] == room.IW and room_probe["inherited_output_bytes"] == 256<<20
         and room_probe["prior_compiler"] == room.PRIOR_EXIT and room_probe["booked_ram"]==6<<30
         and room_probe["booked_cpu_micros"]==1_000_000 and
         room_probe["fits"] == (room_probe["preceding_drained"] and min(room_probe["ram_margin"],room_probe["home_margin"])>=0),
         "unexpected compiler charge or overlap")
    scope = descriptor()
    binder = runpy.run_path(str(compiler.DEST / "book.py"))
    api = runpy.run_path(str(binder["PRICER"] / "stage.py"))
    inputs = binder["verify_source"](api, compiler.SOURCE)
    exercise = native_fixture(scope, census_path=program.with_name("sixth143_compiler_census.py"),
                              actual_image=room.PRIOR / "parent-build-v1/compiler.ext4",
                              input_fixture=dict(source=str(compiler.SOURCE),inputs=inputs))
    need(exercise["passed"], "sixth compiler fixture did not bind its native process")
    return dict(revision=rev,parent=parent,writer=live,scope=scope,members=sig,
                package=package,quote=sample,native_fixture=exercise,producer_started=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("templates","qualify","issue"))
    cli.add_argument("proof",nargs="*")
    args = cli.parse_args()
    need(os.geteuid()==0 and __debug__, "use sealed root receipts")
    os.umask(0o077)
    _, pdir, parent, _, writer, _, _ = prior.shared.current()
    if args.action == "templates":
        target, files = derive(parent,"template")
        result=dict(from_provider=parent, target=str(target), modules=len(files), native_issued=False)
    elif args.action == "qualify":
        rev = revision()
        need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt"),"requires private mount namespace")
        scratch=Path("/tmp")
        subprocess.run(["mount","--make-rprivate","/"],check=True)
        subprocess.run(["mount","-t","tmpfs","-o","size=96M,noswap,nodev,nosuid,mode=0700","tmpfs",str(scratch)],check=True)
        prior.overlay(scratch,pdir.parent)
        result = save(BASE/f"SIXTH_COMPILER_PROVIDER_QA_{time.time_ns()}.json",check(parent,rev,writer,scratch))
    else:
        rev = revision()
        pin=dict(zip(("path","sha256"),args.proof,strict=True))
        path=Path(pin["path"])
        need(path.parent==BASE and re.fullmatch(r"SIXTH_COMPILER_PROVIDER_QA_[0-9]+\.json",path.name)
             and prior.frozen(path)==pin,"invalid compiler QA receipt")
        q=read(pin)
        need(q["revision"]==rev and q["scope"]==descriptor() and not q["producer_started"]
             and q["quote"]["operator"]==room.OPERATOR and q["native_fixture"]["passed"], "wrong isolated compiler receipt")
        with prior.LOCK.open("rb") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            _,_,cur,_,owner,_,_=prior.shared.current()
            need(owner==q["writer"] and (cur==q["parent"] or cur["path"]==q["package"]["path"]
                 and prior.signature(prior.members(cur))==q["members"]), "compiler provider or writer has advanced")
            result=deploy(q["parent"],rev,BASE,q["members"])[0]
    print(json.dumps(result),flush=True)
