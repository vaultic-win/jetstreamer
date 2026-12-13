"""Price and launch only the isolated historical worker compiler against a live fleet census."""
import datetime,fcntl,re,runpy,sys
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

V = Path("/var/lib/jetstreamer")
KIT = V/"horizon227-98265248-worker-build-dec12-v1"
UNIT = "qa-foundation-227-98265248-worker-build-dec12-v1.service"
CONTROL=KIT/'controls'
LOCK=V/"horizon-seven-publication-controller-v222/cycle.lock"
CPUS={38,39,40,41}
DURATION=500
RAM=28<<30
DISK=320<<20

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

def mask(value):
    out=set()
    for item in value.strip().replace(" ",",").split(","):
        if item:
            left,_,right=item.partition("-");out.update(range(int(left),int(right or left)+1))
    return out

HERE=Path(__file__).resolve().parent
H=runpy.run_path(str((HERE if HERE==CONTROL else HERE.parent)/'history.py'))
Q=H['Q']
cpus=sorted(CPUS)


def validate_window(deadline,now):
    stamp=datetime.datetime.fromisoformat(deadline.replace('Z','+00:00')).timestamp()
    assert stamp-1800<=now and now+DURATION+180<stamp,'insufficient worker qualification and drain window'


def main():
    assert __debug__ and Path(__file__).resolve()==CONTROL/'admit.py' and os.geteuid()==0
    c=runpy.run_path(str(CONTROL/'contract.py'))
    assert (KIT,UNIT,CPUS,RAM,DISK,DURATION)==tuple(c[n] for n in ('KIT','UNIT','CPUS','RAM','DISK','DURATION'))
    source_gate=runpy.run_path(str(CONTROL/'source_gate.py'))['source_gate']
    m,checks,release=source_gate(CONTROL,host=True)
    if sys.argv[1:]==['check']:
        print(json.dumps(dict(binding=ref(CONTROL/'sources.json'),metadata_verified=True,compiler_started=False)));return
    assert len(sys.argv)==4 and sys.argv[1]=='run'
    report=dict(path=sys.argv[2],sha256=sys.argv[3])
    deadline=Q['report'](report,Q['ACCEPTED'],time.time())
    validate_window(deadline,time.time())
    live=runpy.run_path(str(CONTROL/'fit.py'))['live']
    census_dir=V/('horizon262-foundation-roster-227-98265248-worker-'+str(time.time_ns()))
    binding=json.loads(run(release['roster']['path'],str(census_dir),'--active-census-ready-226'))
    basis=Q['bound'](binding)
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert source_gate(CONTROL)==m
        fit=live(basis,KIT,CPUS,RAM,DISK,report)
        assert props(UNIT,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
        assert H['prefix']()==checks['prefix']
        validate_window(deadline,time.time())
        assert not (KIT/'admission.json').exists() and not list((KIT/'output').iterdir())
        admission=write(KIT/'admission.json',dict(unit=UNIT,actor=ref(CONTROL/'build.py'),source=ref(CONTROL/'sources.json'),roster_release=Q['RELEASE'],
            report_completion=report, prefix=checks["prefix"], qualified_controls=checks["qualified_controls"], cpus=cpus, source_revision=m["revision"], census=binding,fit=fit,duration_seconds=DURATION,private_tmpfs_bytes=c['TMPFS'],publication_authorized=False))
        opts=[f"AllowedCPUs={c['CPU_TEXT']}",f"CPUAffinity={c['CPU_TEXT']}",'MemoryMax=28G','MemorySwapMax=0','TasksMax=256',
              f'RuntimeMaxSec={DURATION}','PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','ProtectSystem=strict',
              'ProtectHome=read-only','CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE','Restart=no','KillMode=control-group','OOMPolicy=kill',
              'UMask=0077','TemporaryFileSystem=/tmp:size=8G,noswap,mode=1777',f'ReadWritePaths={KIT}/output',
              'LimitFSIZE=536870912','StandardOutput=journal','StandardError=journal']
        assert 0<=time.time()-basis['recorded_unix_seconds']<90
        validate_window(deadline,time.time())
        run('systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*('--property='+v for v in opts),'--','/usr/bin/python3','-IB',str(CONTROL/'build.py'))
        own=props(UNIT,['InvocationID','AllowedCPUs','MainPID','MemoryMax','MemorySwapMax','ControlGroup'])
        assert re.fullmatch('[0-9a-f]{32}',own['InvocationID']) and own['ControlGroup']=='/system.slice/'+UNIT
        assert mask(own['AllowedCPUs'])==CPUS and own['MemoryMax']==str(RAM) and own['MemorySwapMax']=='0' and int(own['MainPID'])>0
        print(json.dumps(write(KIT/'launch.json',dict(admission=admission,owner=own))))

if __name__=='__main__':main()
