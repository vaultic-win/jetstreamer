"""Prepare inert exact E264 dispatcher and producer seal plans; never launch work."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
SOURCE="scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_after212/"
SEALER=Path("/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment")
SEALER_SHA="2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"

def data(doc):return (json.dumps(doc,indent=2,sort_keys=True)+"\n").encode()
def ref(p):return dict(path=str(p),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())
def put(p,body):
    raw=data(body)
    with p.open("xb") as f:os.fchmod(f.fileno(),0o400);f.write(raw);f.flush();os.fsync(f.fileno())
    return ref(p)
def git(*args):return subprocess.check_output(["git","-c","safe.directory="+str(TREE),"-C",str(TREE),*args],timeout=90)
def seal_plan(stage,destination,members):
    plan=dict(schema="jetstreamer-sealed-deployment-plan-v1",destination=str(destination),
        members=[dict(name=name,source=str(path),sha256=ref(path)["sha256"],mode=0o444) for name,path in members.items()])
    proof=put(stage/(destination.name+"-plan.json"),plan)
    return dict(plan=proof,command=[str(SEALER),proof["path"],"--plan-sha256",proof["sha256"],"--self-sha256",SEALER_SHA])
def source(revision,tip):
    for name in ("dispatch.py","launch.py","prepare.py","install.py"):
        for commit in (revision,tip):assert git("show",commit+":"+SOURCE+name)==(HERE/name).read_bytes()

def root_source(args):
    assert __debug__ and os.geteuid()==0 and args.stage.is_absolute() and args.stage.resolve()==args.stage
    assert not os.path.lexists(args.stage)
    tip=git("rev-parse","origin/account-updates").decode().strip()
    assert re.fullmatch("[a-f0-9]{40}",args.operator_revision)
    git("merge-base","--is-ancestor",args.operator_revision,tip)
    source(args.operator_revision,tip)
    assert ref(SEALER)["sha256"]==SEALER_SHA
    d=runpy.run_path(str(HERE/"dispatch.py"));v=d["original"]();h=v["helper"]()
    old=d["preserved"](h)
    assert not os.path.lexists(v["ROOT"]) and not (d["RUNTIME"]/"admission.json").exists()
    return d,v,h,old,tip

def dispatch(args):
    d,v,h,old,tip=root_source(args)
    assert not os.path.lexists(d["NEW"])
    scope=dict(schema="foundation-epoch264-114149276-after212-dispatch-v1",publication_authorized=False,admission_issued=False,
        handback_unit=d["DISPATCH"],collection_unit=d["COLLECTION"],verifier_unit=d["UNIT"],verifier_cpus=[28,29],
        producer=v["PRODUCER"],guarded_replay_profile=old["guarded_replay_profile"],reader=old["reader"],
        worker_scope=d["ref"](d["STATE"]/"dispatch-scope.json",d["OLD"]["dispatch-scope.json"]),
        prior_installation=d["ref"](d["STATE"]/"installation.json",d["OLD"]["installation.json"]),
        actor=d["ref"](d["NEW"]/"verify-private.py",ref(HERE/"dispatch.py")["sha256"]),
        native=d["ref"](Path(args.native[0]),args.native[1]),fleet=d["ref"](Path(args.fleet[0]),args.fleet[1]),
        roster_release=d["ref"](Path(args.native_release[0]),args.native_release[1]),private=args.private,published=args.published)
    d["validate_scope"](scope,old);d["qualify_controls"](v,h,scope)
    boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-","")
    for role in ("native","fleet"):
        build=h["bound"](scope[role]);launch=h["bound"](build["launch"]);admission=h["bound"](launch["admission"])
        h["drained"](admission["unit"])
        assert build["pid1_success"]==h["clean_success"](admission["unit"],launch["owner"]["InvocationID"],boot)
    args.stage.mkdir(mode=0o700)
    scope_stage=put(args.stage/"dispatch-scope.json",scope)
    scope_ref=d["ref"](d["NEW"]/"dispatch-scope.json",scope_stage["sha256"])
    old_unit=(d["STATE"]/d["DISPATCH"]).read_text()
    before=f"ExecStart=/usr/bin/python3 -IB {d['STATE']/'verify-private.py'} dispatch {d['OLD']['dispatch-scope.json']}"
    after=f"ExecStart=/usr/bin/python3 -IB {d['NEW']/'verify-private.py'} dispatch {scope_ref['sha256']}"
    assert old_unit.count(before)==1
    unit=args.stage/d["DISPATCH"]
    with unit.open("x") as f:os.fchmod(f.fileno(),0o400);f.write(old_unit.replace(before,after))
    result=seal_plan(args.stage,d["NEW"],{"verify-private.py":HERE/"dispatch.py","dispatch-scope.json":args.stage/"dispatch-scope.json",d["DISPATCH"]:unit,"install.py":HERE/"install.py"})
    proof=put(args.stage/"prepared.json",dict(schema="foundation-epoch264-after212-inert-dispatch-preparation-v1",scope=scope_ref,
        operator_revision=args.operator_revision,scope_body=scope,publication_authorized=False,admission_issued=False,**result))
    print(json.dumps(dict(prepared=proof,**result)))

def producer(args):
    d,v,h,old,tip=root_source(args)
    l=runpy.run_path(str(HERE/"launch.py"))
    assert not os.path.lexists(l["PRODUCER_KIT"])
    scope_ref=ref(d["NEW"]/"dispatch-scope.json");scope=h["bound"](scope_ref)
    d["validate_scope"](scope,old);native=d["qualify_controls"](v,h,scope)
    d["installed"](v,h,scope_ref)
    confirmation=ref(d["NEW"]/"verified-installation.json");verified=h["bound"](confirmation)
    assert verified["scope"]==scope_ref and verified["switched"] and verified["original_files_unchanged"] and verified["original_link_retained"]
    previous=h["bound"](old["roster_release"])
    fleet=h["bound"](scope["fleet"])
    fields=previous["retained264_114149276_startup3"]|{"launcher":d["ref"](l["PRODUCER_KIT"]/"launch.py",ref(HERE/"launch.py")["sha256"])}
    release=dict(schema="foundation-epoch264-114149276-after212-producer-release-v1",operator_revision=args.operator_revision,
        boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),publication_authorized=False,admission_issued=False,
        candidate_memory_bytes=158376919040,candidate_home_bytes=530562678784,roster=native,fleet=fleet["artifact"],
        native_builds=dict(roster=scope["native"],fleet=scope["fleet"],collector=previous["native_builds"]["collector"]),
        retained264_114149276_startup3=fields,retained_verifier_release=old["roster_release"],retained_verifier_installation=scope["prior_installation"],
        dispatcher_actor=scope["actor"],dispatcher_scope=scope_ref,dispatcher_installation=ref(d["NEW"]/"installation.json"),verified_installation=confirmation)
    args.stage.mkdir(mode=0o700)
    digest=hashlib.sha256(data(release)).hexdigest();name="producer-release-"+digest+".json"
    put(args.stage/name,release)
    result=seal_plan(args.stage,l["PRODUCER_KIT"],{"launch.py":HERE/"launch.py",name:args.stage/name})
    command=["systemd-run","--scope","--quiet","--unit="+l["STARTUP_SCOPE"],"--property=MemoryMax=512M","--property=MemorySwapMax=0","--","/usr/bin/python3","-IB",str(l["PRODUCER_KIT"]/"launch.py"),"launch",digest]
    proof=put(args.stage/"prepared.json",dict(release=d["ref"](l["PRODUCER_KIT"]/name,digest),production_command=command,
        publication_authorized=False,admission_issued=False,**result))
    print(json.dumps(dict(prepared=proof,production_command=command,**result)))

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="op",required=True)
    for name in ("dispatch","producer"):
        q=sub.add_parser(name);q.add_argument("--operator-revision",required=True);q.add_argument("--stage",required=True,type=Path)
        if name=="dispatch":
            for key in ("native","fleet","native-release"):q.add_argument("--"+key,nargs=2,required=True,metavar=("PATH","SHA256"))
            q.add_argument("--private",required=True);q.add_argument("--published",required=True)
    args=p.parse_args();globals()[args.op](args)
if __name__=="__main__":main()
