"""Price and launch only the isolated native collector build against a live fleet census."""
import datetime,fcntl,re,runpy,sys
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

V = Path("/var/lib/jetstreamer")
KIT = V/"horizon227-98257605-worker-build-dec12-v1"
UNIT = "qa-foundation-227-98257605-worker-build-dec12-v1.service"
RELEASE = V/"horizon212-264-266-corrective-native-build-dec12-v1/native-roster-release.json"
LOCK=V/"horizon-seven-publication-controller-v222/cycle.lock"
CPUS={28,29,30,31}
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

FITTER = V/'horizon229-98994104-worker-build-dec12-v1/controls/fit.py'
STRICT = V/'horizon227-98249569-private-overlap-v1/verified-drain.json'
REPORTS = Path('/home/ubuntu/.codex/diagnostics')

def live(census,kit,cpu,ram,disk):
    assert ref(FITTER)['sha256']=='f95673d2762a6e4e9c3f42dc447b686578739a60183a92599b84638c88ede420'
    return runpy.run_path(str(FITTER))['live'](census,kit,cpu,ram,disk)

def validate_window(stamp,deadline,now):
    assert deadline-stamp==1800
    assert stamp<=now and now+DURATION+180<deadline, 'insufficient compiler and drain window'

def check_window(report,read,now):
    path=Path(report['path'])
    assert path.name=='completion.json' and path.parent.parent==REPORTS
    version=re.fullmatch(r'horizon-foundation-seven-lane-v([0-9]+)',path.parent.name)
    assert version and int(version[1])>=977
    result=read(report)
    release=read(ref(RELEASE))
    assert result['controls']['native']==release['build']
    assert result['observer']['path']==str(REPORTS/('horizon-resume-observer-20261120-v'+version[1]+'.json'))
    assert result['fleet']['path']==str(path.with_name('fleet.json'))
    observation=read(result['observer']);fleet=read(result['fleet'])
    assert (fleet['observer_receipt'],fleet['observer_sha256'])==(result['observer']['path'],result['observer']['sha256'])
    assert fleet['sampled_at_utc']==observation['recorded_at_utc'] and (fleet['first_epoch'],fleet['last_epoch'])==(201,300)
    cadence=observation['cadence']
    assert cadence['minimum_interval_seconds']==1800 and cadence['routine_minimum_interval_enforced'] is True
    def utc(text):return datetime.datetime.fromisoformat(text.replace('Z','+00:00')).timestamp()
    validate_window(utc(fleet['sampled_at_utc']),utc(cadence['next_routine_observation_not_before_utc']),now)

def strict_gate(read):
    r={'path':str(STRICT),'sha256':'1557edfbe36d19ca2146a6831ae3b9cbd3da03db3d16cae6f027c7c892dbfcbf'}
    d=read(r);c=read(d['completion'])
    assert d['verifier_drained'] and d['guarded_producer_closed'] and d['pid1_success_cursor']
    assert d['verifier_invocation']==c['verifier_invocation'] and d['launch']==c['launch']
    assert c['verified'] and c['strict_overlap_verified'] and c['full_poh_verified'] and c['overlap_positions']==24300
    assert c['full_poh']['drain']['sha256']=='84ca266003d5913ade9bef90736e56b19868dd7514cc72aeaa1261ecd7899c4c'
    read(c['full_poh']['drain'])
    return r

def main():
    assert __debug__ and Path(__file__).resolve()==KIT/'admit.py' and os.geteuid()==0
    c=runpy.run_path(str(KIT/'contract.py'))
    assert (KIT,UNIT,CPUS,RAM,DISK,DURATION)==tuple(c[n] for n in ('KIT','UNIT','CPUS','RAM','DISK','DURATION'))
    source_gate=runpy.run_path(str(KIT/'source_gate.py'))['source_gate'];source_gate(KIT)
    assert ref(RELEASE)['sha256']=='f68f2f1e571c92634e232f990469570f02c0435e485d2443cbe5c61d0c285e16'
    release=json.loads(RELEASE.read_bytes());assert ref(release['roster']['path'])==release['roster']
    assert len(sys.argv)==3
    report=dict(path=sys.argv[1],sha256=sys.argv[2])
    strict=strict_gate(c['bound']);check_window(report,c['bound'],time.time())
    census_dir=V/('horizon262-foundation-roster-227-98257605-worker-'+str(time.time_ns()))
    binding=json.loads(run(release['roster']['path'],str(census_dir),'--active-census-ready-226'))
    assert ref(binding['path'])==binding;basis=json.loads(Path(binding['path']).read_bytes())
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        source_gate(KIT);fit=live(basis,KIT,CPUS,RAM,DISK)
        assert props(UNIT,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
        check_window(report,c['bound'],time.time());assert strict_gate(c['bound'])==strict
        assert not (KIT/'admission.json').exists() and not (KIT/'output').exists()
        (KIT/'output').mkdir(mode=0o700)
        admission=write(KIT/'admission.json',dict(unit=UNIT,actor=ref(KIT/'build.py'),source=ref(KIT/'sources.json'),roster_release=ref(RELEASE),
            report_completion=report, strict_drain=strict, census=binding,fit=fit,duration_seconds=DURATION,private_tmpfs_bytes=c['TMPFS'],publication_authorized=False))
        opts=[f"AllowedCPUs={c['CPU_TEXT']}",f"CPUAffinity={c['CPU_TEXT']}",'MemoryMax=28G','MemorySwapMax=0','TasksMax=256',
              f'RuntimeMaxSec={DURATION}','PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','ProtectSystem=strict',
              'ProtectHome=read-only','CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE','Restart=no','KillMode=control-group','OOMPolicy=kill',
              'UMask=0077','TemporaryFileSystem=/tmp:size=8G,noswap,mode=1777',f'ReadWritePaths={KIT}/output',
              'LimitFSIZE=536870912','StandardOutput=journal','StandardError=journal']
        run('systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*('--property='+v for v in opts),'--','/usr/bin/python3','-IB',str(KIT/'build.py'))
        own=props(UNIT,['InvocationID','AllowedCPUs','MainPID','MemoryMax','MemorySwapMax','ControlGroup'])
        assert own['InvocationID'] and mask(own['AllowedCPUs'])==CPUS and own['MemoryMax']==str(RAM) and own['MemorySwapMax']=='0' and int(own['MainPID'])>0
        print(json.dumps(write(KIT/'launch.json',dict(admission=admission,owner=own))))

if __name__=='__main__':main()
