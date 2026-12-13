"""Freeze only the E229 V5 preflight and startup members for review.

The actual cold and focused admissions require the accepted controls and fresh
placement. No producer or verification services are installed by this phase.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/"preflight.py"))
A=runpy.run_path(str(HERE/"launch.py"))
S,C,TREE=(P[k] for k in ("S","C","TREE"))
I,H=C["I"],C["H"]
V=runpy.run_path(str(HERE/"verify_private.py"))
SHA=P["SHA"]
U=Path("/run/systemd/system")
OLD=P["V1"]
OPERATOR=("launch.py","strict_prefix.py","placement.py")
for key in ("STATE","ROOT","GUARD","TERMINAL"):
    assert A[key]==V[{"STATE":"RUNTIME","ROOT":"ROOT","GUARD":"GUARD","TERMINAL":"WATCHER"}[key]]
assert A["PARENT"]==P["V5"] and A["VERIFY"]==V["STATE"]


def git(*argv):
    return subprocess.check_output(["git","-c","safe.directory="+str(TREE),"-C",str(TREE),*argv],timeout=90)


def source(path,revision):
    assert path.resolve(strict=True)==path and path.is_relative_to(TREE)
    m=path.lstat()
    assert stat.S_ISREG(m.st_mode) and m.st_nlink==1 and 0<m.st_size<=16<<20
    raw=git("show",revision+":"+str(path.relative_to(TREE)))
    assert path.read_bytes()==raw and m==path.lstat()
    assert git("show","origin/account-updates:"+str(path.relative_to(TREE)))==raw
    return raw


def checked_revision(revision):
    assert C["exact"](revision,40)==git("rev-parse","HEAD").decode().strip()
    assert not git("status","--porcelain")
    git("merge-base","--is-ancestor",revision,"origin/account-updates")
    return revision


def runtime_members(get):
    files=dict(P["ACTOR_PATHS"])
    files["history.json"]=C["V4"]/"history.json"
    files.update({name:HERE/name for name in OPERATOR})
    profiles={"profile.json":HERE/"profile-contract.json","preflight.json":HERE/"preflight-contract.json"}
    files.update(profiles)
    files["peer231.py"]=HERE.with_name("epoch231_99958116_after227_dec13")/"peer231.py"
    files["peer227.py"]=HERE.with_name("epoch231_99958116_production_dec13")/"peer227.py"
    values={key:get(path) for key,path in files.items()}
    for key,name in (("profile.json","PROFILE"),("preflight.json","PREFLIGHT")):
        assert A["reference"](S/key,values[key])==A[name]
    assert SHA(values["history.json"])==H["PIN_SHA"]
    profile=json.loads(values["profile.json"])
    assert {k:SHA(values[k]) for k in C["ACTOR_FILES"]}==profile["actor_hashes"]
    assert len(values)==14 and "release.json" not in values
    return values


def plan(stage,dest,files):
    assert files and dest in (S,A["VERIFY"])
    assert not os.path.lexists(dest)
    assert all(Path(k).name==k and k not in ("","..",".","SHA256SUMS","deployment-seal-receipt.json") for k in files)
    assert stage.is_absolute() and stage.parent.resolve(strict=True)==stage.parent
    assert not any(stage.is_relative_to(p) for p in
        (S,A["VERIFY"],TREE,P["KIT"],P["HOST"],P["VISIBLE"],P["TRACE"],C["PRIOR"],H["OLD_TRACE"],H["OLD_STATE"]))
    I["mkdir"](stage)
    rows=[]
    for k,data in sorted(files.items()):
        assert isinstance(data,bytes) and 0<len(data)<=16<<20
        item=I["save"](stage/k,data,0o400,0)
        rows.append(dict(name=k,source=item["path"],sha256=item["sha256"],mode=0o444))
    packet=dict(schema="jetstreamer-sealed-deployment-plan-v1",destination=str(dest),members=rows)
    ref=I["save"](stage/"deployment-plan.json",packet,0o400,0)
    sealer=C["SEALER"]
    assert I["ref"](sealer["path"])==sealer
    return dict(plan=ref,seal=["sudo","-n",sealer["path"],ref["path"],"--plan-sha256",
                            ref["sha256"],"--self-sha256",sealer["sha256"]])


def runtime(stage,revision):
    checked_revision(revision)
    p,f=P["profiles"]()
    files=runtime_members(lambda path:source(path,revision))
    assert files["profile.json"]==P["encoded"](p) and files["preflight.json"]==P["encoded"](f)
    assert H["validate"]()==json.loads((OLD/"profile.json").read_bytes())
    assert H["BOOT"]==Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    result=plan(stage,S,files)
    out=dict(**result,revision=revision,members={k:SHA(data) for k,data in files.items()},
             profile=A["PROFILE"],preflight=A["PREFLIGHT"],prior=P["V5"],production_admitted=False,
             replay_launch_authorized=False,publication_authorized=False)
    return dict(prepared=I["save"](stage/"prepared.json",out,0o400,0),**result)


def main():
    assert __debug__ and os.geteuid()==0 and sys_flags()
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage",type=Path,required=True)
    parser.add_argument("--revision",required=True)
    args=parser.parse_args()
    print(json.dumps(runtime(args.stage,args.revision),sort_keys=True))


def sys_flags():
    import sys
    return sys.flags.isolated and sys.dont_write_bytecode


if __name__=="__main__":
    main()
