"""Price and launch only the isolated namespace helper build against a live fleet census."""
import fcntl,runpy,sys
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

V = Path("/var/lib/jetstreamer")
KIT = V/"horizon229-98994104-bank98989675-namespace-build-dec12-v1"
UNIT = "qa-foundation-229-98994104-bank98989675-namespace-build-dec12-v1.service"
LOCK=V/"horizon-seven-publication-controller-v222/cycle.lock"
CPUS={0,1,2,3}
DURATION=120
RAM=1<<30
DISK=128<<20

def run(*cmd):
    return subprocess.check_output(cmd,text=True,timeout=100).strip()

def ref(p):
    p=Path(p)
    with p.open("rb") as f:
        return {"path":str(p),"sha256":hashlib.file_digest(f,"sha256").hexdigest()}

def write(path,obj):
    with path.open("x") as f:
        os.fchmod(f.fileno(),0o400);json.dump(obj,f,indent=2,sort_keys=True);f.write("\n");f.flush();os.fsync(f.fileno())
    return ref(path)

def props(name,keys):
    return dict(x.split("=",1) for x in run("systemctl","show","--property="+",".join(keys),name).splitlines())

def main():
    assert __debug__ and os.geteuid()==0 and Path(__file__).resolve()==KIT/'admit.py'
    source=ref(KIT/"sources.json")
    seal=json.loads((KIT/'deployment-seal-receipt.json').read_bytes())
    assert seal['destination']==str(KIT)
    for member in seal['members']:
        assert ref(KIT/member['name'])['sha256']==member['sha256']
    metadata=json.loads((KIT/"sources.json").read_bytes())
    sr=metadata["control_selection"]
    if len(sys.argv) == 3:
        sr=dict(path=sys.argv[1],sha256=sys.argv[2])
    else:
        assert len(sys.argv) == 1
    selected=json.loads(run("/usr/bin/python3","-IB",str(KIT/"selection.py"),"check",sr["path"],sr["sha256"]))
    release_ref=selected["release"]
    release=json.loads(Path(release_ref["path"]).read_bytes())
    assert ref(release_ref["path"]) == release_ref and ref(release["roster"]["path"]) == release["roster"]
    assert time.time()+DURATION+90 < selected["deadline_unix"]
    tree=Path(metadata["source_checkout"])
    git=["git","--no-replace-objects","-c","safe.directory="+str(tree),"-C",str(tree)]
    for revision in metadata["required_commits"]:
        subprocess.run([*git,"merge-base","--is-ancestor",revision,"origin/account-updates"],check=True)
    tip=run(*git,"rev-parse","origin/account-updates")
    for name,digest in metadata["source_hashes"].items():
        assert ref(tree/name)["sha256"]==digest
        assert hashlib.sha256(subprocess.check_output([*git,"show",tip+":"+name])).hexdigest()==digest
    assert metadata["kit"]==str(KIT) and metadata["unit"]==UNIT
    census_dir=V/('horizon262-foundation-roster-229-98989675-namespace-compile-'+str(time.time_ns()))
    binding=json.loads(run(release['roster']['path'],str(census_dir),'--active-census-ready-226'))
    assert binding['path']==str(census_dir/'roster.json') and ref(binding['path'])==binding
    basis=json.loads(Path(binding['path']).read_bytes())
    with LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fit=runpy.run_path(str(KIT/'selection.py'))['live'](basis,KIT,RAM,DISK,selected)
        assert fit['cpus']==sorted(CPUS) and ref(sr['path'])==sr and ref(binding['path'])==binding
        assert time.time()+DURATION+90 < selected["deadline_unix"]
        assert props(UNIT,["LoadState","ActiveState","Job"])==dict(LoadState="not-found",ActiveState="inactive",Job="")
        assert not (KIT/"admission.json").exists() and not list((KIT/"output").iterdir())
        admission=write(KIT/"admission.json",dict(unit=UNIT,actor=ref(KIT/"build.py"),source=source,roster_release=release_ref,control_selection=sr,
              census=binding,fit=fit,duration_seconds=DURATION,private_tmpfs_bytes=1<<30,publication_authorized=False))
        opts=["AllowedCPUs=0-3","CPUAffinity=0-3","MemoryMax=1G","MemorySwapMax=0","TasksMax=96",
              f"RuntimeMaxSec={DURATION}","PrivateNetwork=yes","PrivateDevices=yes","NoNewPrivileges=yes","ProtectSystem=strict",
              "ProtectHome=read-only","CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE CAP_SYS_ADMIN CAP_NET_ADMIN","Restart=no","KillMode=control-group","OOMPolicy=kill",
              "UMask=0077","TemporaryFileSystem=/tmp:size=1G,noswap,mode=1777",f"ReadWritePaths={KIT}/output",
              "LimitFSIZE=536870912","StandardOutput=journal","StandardError=journal"]
        run("systemd-run","--quiet","--service-type=exec","--unit="+UNIT,*("--property="+v for v in opts),"--","/usr/bin/python3","-IB",str(KIT/"build.py"))
        own=props(UNIT,["InvocationID","AllowedCPUs","MainPID","MemoryMax","MemorySwapMax","ControlGroup"])
        assert own["InvocationID"] and own["AllowedCPUs"]=="0-3" and own["MemoryMax"]==str(RAM)
        print(json.dumps(write(KIT/"launch.json",dict(admission=admission,owner=own))))
if __name__=="__main__":
    main()
