"""Admit only this helper compiler using the qualified current fitter and exact227 supplement."""
import fcntl,hashlib,json,os,runpy,subprocess,time
from pathlib import Path
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon212-91677935-runtime-build-dec12-v1'
UNIT='qa-foundation-212-91677935-runtime-build-dec12-v1.service'
FIT=Path('/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py')
FIT_SHA='e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'
SUPPLEMENT=Path('/var/lib/jetstreamer/horizon229-98989414-controls-fifth-v995-dec12-v2-native/account_controller.py')
SUPPLEMENT_SHA='2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994'
BINDING=Path('/var/lib/jetstreamer/horizon266-115155416-controls-union-v989-dec12-v1-native/account_controller.py')
BINDING_SHA='8a3e00b47adfa83aa0bc4db34fca1c0c8898bef5b53cda0104ff813d296e60ab'
LOCK=V/'horizon-seven-publication-controller-v222/cycle.lock'
CPUS={20,21}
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
 for p,s in [(FIT,FIT_SHA),(SUPPLEMENT,SUPPLEMENT_SHA),(BINDING,BINDING_SHA)]:
  m=p.lstat();assert p.resolve()==p and m.st_uid==0 and m.st_nlink==1 and not m.st_mode&0o222 and ref(p)['sha256']==s
 return runpy.run_path(str(FIT)),runpy.run_path(str(SUPPLEMENT))
def no_controller(census,supplement):
 assert census["checkpoint_227_controllers"]==[] and supplement["CONTROLLER"] not in census["owners"]
 projected,witness=supplement["projected"](census)
 assert projected is census and witness is None
 return projected
def live(census,kit,cpu,ram,disk):
 fitter,supplement=dependencies()
 assert (kit,cpu,ram,disk)==(KIT,CPUS,RAM,DISK)
 projected=no_controller(census,supplement)
 fitter['live'].__globals__['KIT']=FIT.parent
 fit=fitter['live'](projected,kit,cpu,ram,disk)
 assert no_controller(census,supplement) is projected
 assert fit['owners']==sorted(census['owners']) and fit['cpus']==[20,21] and fit['siblings']==[84,85]
 assert (fit['ram_bytes'],fit['persistent_bytes'])==(RAM,DISK)
 return dict(fit,supplemental_controller227=None)

def main():
 assert os.geteuid()==0 and Path(__file__).resolve()==KIT/'admit.py'
 source_gate=runpy.run_path(str(KIT/'source_gate.py'))['source_gate']
 source_gate(KIT);dependencies()
 release_ref=json.loads((KIT/'sources.json').read_bytes())['current_native_release']
 release_path=Path(release_ref['path']);assert ref(release_path)==release_ref
 release=json.loads(release_path.read_bytes());assert ref(release['roster']['path'])==release['roster']
 source=ref(KIT/'sources.json')
 folder=V/('horizon262-foundation-roster-212-91677935-runtime-helper-compile-'+str(time.time_ns()))
 binding=json.loads(run(release['roster']['path'],str(folder),'--active-census-ready-226'))
 assert binding==ref(folder/'roster.json')
 basis=json.loads((folder/'roster.json').read_bytes())
 with LOCK.open('rb') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  source_gate(KIT)
  fit=live(basis,KIT,CPUS,RAM,DISK)
  assert props(UNIT,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
  assert not (KIT/'admission.json').exists() and not list((KIT/'output').iterdir())
  admission=write(KIT/'admission.json',dict(unit=UNIT,actor=ref(KIT/'build.py'),source=source,roster_release=release_ref,
      census=binding,fit=fit,duration_seconds=DURATION,private_tmpfs_bytes=1<<30,publication_authorized=False))
  opts=['AllowedCPUs=20-21','CPUAffinity=20-21','MemoryMax=1G','MemorySwapMax=0','TasksMax=96',
      f'RuntimeMaxSec={DURATION}','PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','ProtectSystem=strict',
      'ProtectHome=read-only','CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE','Restart=no','KillMode=control-group','OOMPolicy=kill',
      'UMask=0077','TemporaryFileSystem=/tmp:size=1G,noswap,mode=1777',f'ReadWritePaths={KIT}/output',
      'LimitFSIZE=536870912','StandardOutput=journal','StandardError=journal']
  assert no_controller(basis,dependencies()[1]) is basis
  run('systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*('--property='+v for v in opts),'--','/usr/bin/python3','-IB',str(KIT/'build.py'))
  owner=props(UNIT,['InvocationID','AllowedCPUs','MainPID','MemoryMax','MemorySwapMax','ControlGroup'])
  assert owner['InvocationID'] and owner['AllowedCPUs']=='20-21' and owner['MemoryMax']==str(RAM)
  print(json.dumps(write(KIT/'launch.json',dict(admission=admission,owner=owner))))
if __name__=='__main__':main()
