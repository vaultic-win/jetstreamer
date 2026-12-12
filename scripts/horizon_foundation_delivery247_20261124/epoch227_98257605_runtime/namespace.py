"""Seal the next workerless test after the genuine worker and parent builds finish."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
P = runpy.run_path(str(HERE/"predecessor.py"))
ROOT = HERE.parents[2]
ref,checked = P["reference"],P["checked"]
DONOR = P["DONOR"]
NEW_KIT = P["KIT"]
SEALER = Path("/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment")
SEALER_SHA = "2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"

def put(path,raw):
    with path.open("xb") as f:
        os.fchmod(f.fileno(),0o400)
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    return ref(path)

def data(path,value):
    return put(path,(json.dumps(value,sort_keys=True,indent=2)+"\n").encode())

def check_revision(rev):
    git = ["git","-c","safe.directory="+str(ROOT),"-C",str(ROOT)]
    head = subprocess.check_output(git+["rev-parse","HEAD"],text=True).strip()
    assert head == rev and re.fullmatch("[0-9a-f]{40}",head)
    assert not subprocess.check_output(git+["status","--porcelain","--untracked-files=all"])
    remote = subprocess.check_output(git+["ls-remote","origin","refs/heads/account-updates"],text=True).split()[0]
    assert remote == subprocess.check_output(git+["rev-parse","origin/account-updates"],text=True).strip()
    subprocess.run(git+["merge-base","--is-ancestor",head,remote],check=True)

def template_fields(recipe,drain,build,worker,wr,binding):
    assert drain["schema"] == "foundation-227-98257605-parent-verified-drain-v1"
    assert drain["unit"] == "qa-foundation-227-98257605-parent-build-dec12-v1.service"
    assert re.fullmatch("[0-9a-f]{32}",drain["invocation"]) and re.fullmatch("[0-9a-f]{40}",drain["source_revision"])
    assert drain["pid1_success_cursor"] and drain["invocation"] == build["invocation"]
    assert drain["tests_passed"] is drain["mount_drained"] is drain["cgroup_drained"] is True
    assert binding["schema"] == "foundation-227-98257605-retained-worker-binding-v1"
    assert binding["publication_authorized"] is binding["replay_admitted"] is False
    assert binding["source"] == recipe["source_census"] and drain["source"] == build["source"]
    assert build["source"]["path"] == str(P["PARENT"]/"output/source.json")
    assert binding["worker_acceptance"] == wr
    assert binding["checkpoint_names"] == recipe["checkpoint_names"] and binding["predecessor_segment"] == recipe["predecessor_segment"]
    assert binding["worker_source_manifest"] == worker["source_manifest"]
    assert worker["schema"] == "foundation-227-98257605-worker-build-v1" and worker["pid1_success"] and worker["publication_authorized"] is worker["replay_admitted"] is False
    assert drain["worker"] == build["worker"] == worker["artifact"] == binding["worker"]
    assert worker["tests_passed"] == 10 and worker["cgroup_drained"] is worker["private_mount_namespace_drained"] is True
    assert drain["parent"] == build["parent"] and drain["parent"]["path"] == str(P["PARENT"]/"output/jetstreamer-node")
    assert recipe["worker"]["path"] == worker["artifact"]["path"] and recipe["worker_acceptance"]["path"] == wr["path"]
    assert len(recipe["tests"]) == 14 and set(recipe["tests"]) == set(drain["tests"]) == set(build["tests"])
    assert drain["cargo_artifact_readback"]["all_declared_files_verified"] is True
    assert drain["source_revision"] == build["revision"] and drain["replay_admitted"] is drain["publication_authorized"] is False
    return recipe | dict(worker=worker["artifact"],worker_acceptance=wr)

def fixture_text():
    text=(DONOR/"fixture.py").read_text()
    for old,new in [("98249570","98257606"),("98249569","98257605"),("snapshot verification: 5 snapshot hash(es)","snapshot verification: 6 snapshot hash(es)"),("4 post-bootstrap checkpoint(s)","5 post-bootstrap checkpoint(s)")]:
        assert old in text
        text=text.replace(old,new)
    # Historical donors can precede a reboot. Cursor metadata identifies that original boot.
    text=text.replace("'journalctl','-b','--cursor',item['cursor']", "'journalctl','--boot='+re.search(r'(?:^|;)b=([0-9a-f]{32})(?:;|$)',item['cursor']).group(1),'--cursor',item['cursor']")
    compile(text,"fixture.py","exec")
    return text

def mapped_contract(values,source_sha):
    t=(DONOR/"contract.py").read_text()
    t=t.replace("98249569","98257605").replace("parent-build-dec11-v2","parent-build-dec12-v1")
    t=t.replace("retained-workerless-dec11-v2","retained-workerless-dec12-v1")
    t=t.replace("b81ac07c4dfe1f2821c5b392b618fbf43aaee452409a9778e643172f4b5d6b3d",source_sha)
    t=t.replace("(32214,30300,1914)","(40250,37800,2450)").replace("(24300,22800,1500)","(32214,30300,1914)")
    t=t.replace("['observed_retained_checkpoints']['98241655']","['observed_retained_checkpoints']['98249569']")
    for k,v in values.items():
        t,n=re.subn(r"^"+k+r"=.*$",lambda _:k+"="+repr(v),t,flags=re.M)
        assert n==1,k
    compile(t,"contract.py","exec")
    return t

def make(args):
    assert os.geteuid()==0 and __debug__
    check_revision(args.revision)
    receipts=json.loads((HERE/"predecessor-pins.json").read_bytes())
    source=P["semantics"]()
    prior_scope=checked(receipts["scope"],P["OLD_NAMESPACE"]/"scope.json")
    pr=dict(path=str(P["PARENT"]/"verified-drain.json"),sha256=args.parent)
    wr=dict(path=str(P["WORKER"]/"accepted-build.json"),sha256=args.worker)
    drain=checked(pr,pr["path"]);build=checked(drain["build"],P["PARENT"]/"output/build.json")
    worker=checked(wr,wr["path"])
    compiled=checked(build["source"],P["PARENT"]/"output/source.json")
    assert compiled["worker_binding"]==drain["worker_binding"] and compiled["worker"]==worker["artifact"]
    assert compiled["source_manifest"]==drain["source_manifest"] and compiled["invocation"]==drain["invocation"]
    assert compiled["revision"]==drain["source_revision"]
    binding=checked(drain["worker_binding"],P["PARENT"]/"controls/verified-worker-input.json")
    recipe=template_fields(json.loads(P["RECIPE"].read_bytes()),drain,build,worker,wr,binding)
    for member in (drain["parent"],worker["artifact"],recipe["checkpoint_names"],recipe["predecessor_segment"]):
        assert ref(member["path"])==member
    native=dict(path=args.native[0],sha256=args.native[1])
    assert Path(native["path"]).is_relative_to(P["BASE"]) and Path(native["path"]).name=="native-roster-release.json"
    release=checked(native,native["path"]);accept=checked(release["build"],release["build"]["path"])
    assert accept["artifact"]==release["roster"]==ref(release["roster"]["path"]) and accept["tests_passed"] is True
    fit=ref(P["FITTER"]);assert fit["sha256"]==P["FIT_SHA"]
    assert not NEW_KIT.exists() and not args.stage.exists() and args.stage.is_absolute() and not args.stage.is_relative_to(ROOT)
    args.stage.mkdir(mode=0o700)
    sr=data(args.stage/"source-preparation.json",source)
    ctext=mapped_contract(dict(NATIVE=native,FIT=fit,PARENT_DRAIN=pr,PARENT_BUILD=drain["build"],PARENT_SHA=drain["parent"]["sha256"],PARENT_IID=drain["invocation"],PARENT_REVISION=drain["source_revision"],WORKER_BYTES=Path(worker["artifact"]["path"]).stat().st_size),sr["sha256"])
    put(args.stage/"contract.py",ctext.encode());put(args.stage/"fixture.py",fixture_text().encode())
    put(args.stage/"held-input-donor.json",(DONOR/"held-input-donor.json").read_bytes());data(args.stage/"parent-contract.json",recipe)
    c=runpy.run_path(str(args.stage/"contract.py"));cap=c["parent_fields"](drain,build)
    registered=drain["native_registered_checkout_inputs"];src={name:(ROOT/name).read_text() for name in c["EXECUTION_FILES"]}
    c["execution_order_fields"](src,registered)
    rows=c["held_rows"](checked(c["DONOR"],c["DONOR"]["path"]),recipe["checkpoint_names"],recipe["predecessor_segment"])
    for row,old in zip(rows,prior_scope["bindings"],strict=True):
        assert row["kind"]==old["kind"]
        if row["kind"] not in ("checkpoint_names","predecessor_manifest"):
            assert row==old|dict(destination=old["destination"].replace("retained-98249569-v1","retained-98257605-v1"))
        assert c["identity"](row["path"])=={k:row[k] for k in c["identity"](row["path"])}
        if row["kind"] in ("genesis","checkpoint_names","predecessor_manifest"):
            assert ref(row["path"])["sha256"]==row["sha256"]
    node=dict(path=str(NEW_KIT/"node"),sha256=drain["parent"]["sha256"])
    executable=dict(path=str(NEW_KIT/"worker"),sha256=worker["artifact"]["sha256"])
    env={k:v.replace(str(P["OLD_NAMESPACE"]),str(NEW_KIT)).replace("retained-98249569-v1","retained-98257605-v1") for k,v in prior_scope["environment"].items()}
    scope=dict(resources=c["LIMITS"],semantic_contract=c["SEMANTICS"],execution_source_hashes={n:registered[n] for n in src},
        schema="foundation-227-98257605-retained-workerless-scope-v1",node=node,worker=executable,argv=c["exact_argv"](node["path"]),environment=env,bindings=rows,metadata_aliases=[],
        checkpoint_names=recipe["checkpoint_names"],predecessor_segment=recipe["predecessor_segment"],guard=c["GUARD"],worker_cpu=28,guard_cpu=31,expected_capability=cap|dict(worker_path=executable["path"]),
        source=dict(native_release=native,fit_helper=fit,runner=dict(path=str(NEW_KIT/"fixture.py"),sha256=ref(args.stage/"fixture.py")["sha256"]),parent_verified_drain=pr),
        worker_started=False,production_admitted=False,publication_authorized=False)
    c["scope_fields"](scope)
    ps=data(args.stage/"prospective-inputs.json",scope)
    data(args.stage/"source.json",dict(schema="foundation-227-98257605-retained-namespace-source-v1",source_revision=args.revision,parent_verified_drain=pr,worker_acceptance=wr,
        held_input_donor=receipts["scope"],prospective_inputs=dict(path=str(NEW_KIT/"prospective-inputs.json"),sha256=ps["sha256"])))
    members=[dict(name=f.name,source=str(f),sha256=ref(f)["sha256"],mode=0o444) for f in sorted(args.stage.iterdir())]
    for name,item in (("node",drain["parent"]),("worker",worker["artifact"])):
        members.append(dict(name=name,source=item["path"],sha256=item["sha256"],mode=0o555))
    plan=data(args.stage/"deployment-plan.json",dict(schema="jetstreamer-sealed-deployment-plan-v1",destination=str(NEW_KIT),members=members))
    if args.seal:
        assert ref(SEALER)["sha256"]==SEALER_SHA
        subprocess.run([str(SEALER),plan["path"],"--plan-sha256",plan["sha256"],"--self-sha256",SEALER_SHA],check=True)
    return dict(plan=plan,sealed=args.seal,command=["sudo","-n","/usr/bin/python3","-IB",str(NEW_KIT/"fixture.py"),"qualify"])

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("revision","parent","worker"):parser.add_argument("--"+key,required=True)
    parser.add_argument("--native",nargs=2,required=True);parser.add_argument("--stage",type=Path,required=True);parser.add_argument("--seal",action="store_true")
    print(json.dumps(make(parser.parse_args())))
