"""Price and launch only the isolated native collector build against a live fleet census."""
import fcntl,runpy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

V = Path("/var/lib/jetstreamer")
KIT = V/"horizon229-98994104-namespace-build-dec12-v1"
UNIT = "qa-foundation-229-98994104-namespace-build-dec12-v1.service"
RELEASE = V/"horizon212-264-266-corrective-native-build-dec12-v1/native-roster-release.json"
LOCK=V/"horizon-seven-publication-controller-v222/cycle.lock"
CPUS={38,39}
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

def live(census,kit,cpu,ram,disk):
    helper=V/'horizon229-98994104-worker-build-dec12-v1/controls/fit.py'
    assert ref(helper)['sha256']=='f95673d2762a6e4e9c3f42dc447b686578739a60183a92599b84638c88ede420'
    return runpy.run_path(str(helper))['live'](census,kit,cpu,ram,disk)

def main():
    assert ref(RELEASE)["sha256"]=="f68f2f1e571c92634e232f990469570f02c0435e485d2443cbe5c61d0c285e16"
    release=json.loads(RELEASE.read_bytes())
    assert ref(release["roster"]["path"])==release["roster"]
    source=ref(KIT/"sources.json")
    metadata=json.loads((KIT/"sources.json").read_bytes())
    assert ref(metadata["report_completion"]["path"])==metadata["report_completion"]
    import datetime
    assert time.time()+DURATION+30 < datetime.datetime.fromisoformat(metadata["next_routine_not_before_utc"]).timestamp()
    tree=Path(metadata["source_checkout"])
    git=["git","-c","safe.directory="+str(tree),"-C",str(tree)]
    for revision in metadata["required_commits"]:
        subprocess.run([*git,"merge-base","--is-ancestor",revision,"origin/account-updates"],check=True)
    tip=run(*git,"rev-parse","origin/account-updates")
    for name,digest in metadata["source_hashes"].items():
        assert ref(tree/name)["sha256"]==digest
        assert hashlib.sha256(subprocess.check_output([*git,"show",tip+":"+name])).hexdigest()==digest
    assert metadata["kit"]==str(KIT) and metadata["unit"]==UNIT
    census_dir=V/('horizon262-foundation-roster-229-98994104-namespace-compile-'+str(time.time_ns()))
    binding=json.loads(run(release['roster']['path'],str(census_dir),'--active-census-ready-226'))
    assert ref(binding['path'])==binding
    basis=json.loads(Path(binding['path']).read_bytes())
    with LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fit=live(basis,KIT,CPUS,RAM,DISK)
        assert time.time()+DURATION+30 < datetime.datetime.fromisoformat(metadata["next_routine_not_before_utc"]).timestamp()
        assert props(UNIT,["LoadState","ActiveState","Job"])==dict(LoadState="not-found",ActiveState="inactive",Job="")
        assert not (KIT/"admission.json").exists() and not list((KIT/"output").iterdir())
        admission=write(KIT/"admission.json",dict(unit=UNIT,actor=ref(KIT/"build.py"),source=source,roster_release=ref(RELEASE),
              census=binding,fit=fit,duration_seconds=DURATION,private_tmpfs_bytes=1<<30,publication_authorized=False))
        opts=["AllowedCPUs=38-39","CPUAffinity=38-39","MemoryMax=1G","MemorySwapMax=0","TasksMax=96",
              f"RuntimeMaxSec={DURATION}","PrivateNetwork=yes","PrivateDevices=yes","NoNewPrivileges=yes","ProtectSystem=strict",
              "ProtectHome=read-only","CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE CAP_SYS_ADMIN CAP_NET_ADMIN","Restart=no","KillMode=control-group","OOMPolicy=kill",
              "UMask=0077","TemporaryFileSystem=/tmp:size=1G,noswap,mode=1777",f"ReadWritePaths={KIT}/output",
              "LimitFSIZE=536870912","StandardOutput=journal","StandardError=journal"]
        run("systemd-run","--quiet","--service-type=exec","--unit="+UNIT,*("--property="+v for v in opts),"--","/usr/bin/python3","-IB",str(KIT/"build.py"))
        own=props(UNIT,["InvocationID","AllowedCPUs","MainPID","MemoryMax","MemorySwapMax","ControlGroup"])
        assert own["InvocationID"] and own["AllowedCPUs"]=="38-39" and own["MemoryMax"]==str(RAM)
        print(json.dumps(write(KIT/"launch.json",dict(admission=admission,owner=own))))
if __name__=="__main__":
    main()
