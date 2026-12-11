"""Admit only this helper compiler using the qualified current fitter and exact227 supplement."""
import fcntl,hashlib,json,os,runpy,subprocess,time
from pathlib import Path
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon212-91664048-runtime-build-dec11-v1'
UNIT='qa-foundation-212-91664048-runtime-build-dec11-v1.service'
RELEASE=V/'horizon231-99941839-strict-controls-native-build-dec11-v1/native-roster-release.json'
RELEASE_SHA='e9bd0b669a420e87fe3ed34d417c0e4e5b778dcbc474068018eeef1344b3dba8'
FIT=V/'horizon212-91664048-parent-build-dec11-v1/controls/fit.py'
FIT_SHA='39546edfbe3dfe302ea15ead2224a0e4c3d93dd14148fcf8b508a1101c4ef49a'
SUPPLEMENT=FIT.with_name('controller227.py')
SUPPLEMENT_SHA='4ee54cd92488be4c8fcab99d087c3e81b3abb1366c123ef5715da3e7c6bd07cf'
BINDING=FIT.with_name('controller227-binding.json')
BINDING_SHA='2820d8759ce28c14c9e85a8127236991d83099f981b33dcde952fd11911059ff'
LOCK=V/'horizon-seven-publication-controller-v222/cycle.lock'
CPUS={40,41}
DURATION=120
RAM=1<<30
DISK=128<<20

def run(*cmd):return subprocess.check_output(cmd,text=True,timeout=100).strip()
def ref(p):
 p=Path(p)
 with p.open('rb') as f:return {'path':str(p),'sha256':hashlib.file_digest(f,'sha256').hexdigest()}
def write(path,obj):
 with path.open('x') as f:
  os.fchmod(f.fileno(),0o400);json.dump(obj,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 return ref(path)
def props(name,keys):return dict(x.split('=',1) for x in run('systemctl','show','--property='+','.join(keys),name).splitlines())
def dependencies():
 for p,s in [(RELEASE,RELEASE_SHA),(FIT,FIT_SHA),(SUPPLEMENT,SUPPLEMENT_SHA),(BINDING,BINDING_SHA)]:
  m=p.lstat();assert p.resolve()==p and m.st_uid==0 and m.st_nlink==1 and not m.st_mode&0o222 and ref(p)['sha256']==s
 return runpy.run_path(str(FIT)),runpy.run_path(str(SUPPLEMENT))
def live(census,kit,cpu,ram,disk):
 fitter,supplement=dependencies()
 projected,witness=supplement['projected'](census)
 assert projected['capacity']==census['capacity']
 fit=fitter['live'](projected,kit,cpu,ram,disk)
 supplement['recheck'](witness)
 fit['supplemental_controller227']=witness
 return fit

def main():
 assert os.geteuid()==0 and Path(__file__).resolve()==KIT/'admit.py'
 source_gate=runpy.run_path(str(KIT/'source_gate.py'))['source_gate']
 source_gate(KIT);dependencies()
 release=json.loads(RELEASE.read_bytes());assert ref(release['roster']['path'])==release['roster']
 source=ref(KIT/'sources.json')
 folder=V/('horizon262-foundation-roster-212-91664048-runtime-helper-compile-'+str(time.time_ns()))
 binding=json.loads(run(release['roster']['path'],str(folder),'--active-census-ready-226'))
 assert binding==ref(folder/'roster.json')
 basis=json.loads((folder/'roster.json').read_bytes())
 with LOCK.open('rb') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  source_gate(KIT)
  fit=live(basis,KIT,CPUS,RAM,DISK)
  assert props(UNIT,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
  assert not (KIT/'admission.json').exists() and not list((KIT/'output').iterdir())
  admission=write(KIT/'admission.json',dict(unit=UNIT,actor=ref(KIT/'build.py'),source=source,roster_release=ref(RELEASE),
      census=binding,fit=fit,duration_seconds=DURATION,private_tmpfs_bytes=1<<30,publication_authorized=False))
  opts=['AllowedCPUs=40-41','CPUAffinity=40-41','MemoryMax=1G','MemorySwapMax=0','TasksMax=96',
      f'RuntimeMaxSec={DURATION}','PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','ProtectSystem=strict',
      'ProtectHome=read-only','CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE','Restart=no','KillMode=control-group','OOMPolicy=kill',
      'UMask=0077','TemporaryFileSystem=/tmp:size=1G,noswap,mode=1777',f'ReadWritePaths={KIT}/output',
      'LimitFSIZE=536870912','StandardOutput=journal','StandardError=journal']
  runpy.run_path(str(SUPPLEMENT))['recheck'](fit['supplemental_controller227'])
  run('systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*('--property='+v for v in opts),'--','/usr/bin/python3','-IB',str(KIT/'build.py'))
  owner=props(UNIT,['InvocationID','AllowedCPUs','MainPID','MemoryMax','MemorySwapMax','ControlGroup'])
  assert owner['InvocationID'] and owner['AllowedCPUs']=='40-41' and owner['MemoryMax']==str(RAM)
  print(json.dumps(write(KIT/'launch.json',dict(admission=admission,owner=owner))))
if __name__=='__main__':main()
