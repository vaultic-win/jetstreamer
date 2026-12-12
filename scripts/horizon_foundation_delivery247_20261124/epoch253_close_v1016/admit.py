"""Price and launch only the isolated native collector build against a live fleet census."""
import fcntl,runpy,sys
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

V = Path("/var/lib/jetstreamer")
KIT = V/"horizon253-terminal-build-dec12-v1"
UNIT = "qa-foundation-253-terminal-build-dec12-v1.service"
RELEASE = V/"horizon-joint-264-229-v1012-dec12-v3-native/native-roster-release.json"
LOCK=V/"horizon-seven-publication-controller-v222/cycle.lock"
CPUS={20,21,22,23}
DURATION=180
RAM=4<<30
DISK=512<<20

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
    assert ref(RELEASE)["sha256"]=="849e62dbc868a737d73cfa2c35c1ec774a8d6bc5fd3f1e5543315bbc2a77f387"
    release=json.loads(RELEASE.read_bytes())
    assert ref(release["roster"]["path"])==release["roster"]
    assert __debug__ and os.geteuid()==0 and len(sys.argv)==3
    report=dict(path=sys.argv[1],sha256=sys.argv[2])
    assert ref(KIT/"joint_gate.py")["sha256"]=="201c364f4d6bf6529e4d6cb9121903d96e8f72ce200760a1e572e82325e555ee"
    gate=runpy.run_path(str(KIT/"joint_gate.py"))
    deadline=gate["window"](report,DURATION)
    source=ref(KIT/"sources.json")
    census_dir=V/('horizon262-foundation-roster-253-terminal-dec12-v1-compile-'+str(time.time_ns()))
    binding=json.loads(run(release['roster']['path'],str(census_dir),'--active-census-ready-226'))
    assert ref(binding['path'])==binding
    basis=json.loads(Path(binding['path']).read_bytes())
    with LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fit=gate["live"](basis,KIT,CPUS,RAM,DISK,report)
        assert gate["window"](report,DURATION)==deadline
        assert props(UNIT,["LoadState","ActiveState","Job"])==dict(LoadState="not-found",ActiveState="inactive",Job="")
        assert not (KIT/"admission.json").exists() and not list((KIT/"output").iterdir())
        admission=write(KIT/"admission.json",dict(unit=UNIT,actor=ref(KIT/"build.py"),source=source,roster_release=ref(RELEASE),
              census=binding,fit=fit,report=report,next_report=deadline,joint_gate=ref(KIT/"joint_gate.py"),duration_seconds=DURATION,private_tmpfs_bytes=1<<30,publication_authorized=False))
        opts=["AllowedCPUs=20-23","CPUAffinity=20-23","MemoryMax=4G","MemorySwapMax=0","TasksMax=96",
              f"RuntimeMaxSec={DURATION}","PrivateNetwork=yes","PrivateDevices=yes","NoNewPrivileges=yes","ProtectSystem=strict",
              "ProtectHome=read-only","CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE","Restart=no","KillMode=control-group","OOMPolicy=kill",
              "UMask=0077","TemporaryFileSystem=/tmp:size=1G,noswap,mode=1777",f"ReadWritePaths={KIT}/output",
              "LimitFSIZE=536870912","StandardOutput=journal","StandardError=journal"]
        run("systemd-run","--quiet","--service-type=exec","--unit="+UNIT,*("--property="+v for v in opts),"--","/usr/bin/python3","-IB",str(KIT/"build.py"))
        own=props(UNIT,["InvocationID","AllowedCPUs","MainPID","MemoryMax","MemorySwapMax","ControlGroup"])
        assert own["MemorySwapMax"]=="0" and int(own["MainPID"])>1 and own["InvocationID"] and own["AllowedCPUs"]=="20-23" and own["MemoryMax"]==str(RAM)
        print(json.dumps(write(KIT/"launch.json",dict(admission=admission,owner=own))))
if __name__=="__main__":
    main()
