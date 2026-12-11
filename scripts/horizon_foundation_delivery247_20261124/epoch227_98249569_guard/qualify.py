"""Root-timed guard compilation. No operation occurs on import."""
import argparse,fcntl,hashlib,json,os,re,runpy,subprocess,time
from pathlib import Path
KIT=Path('/var/lib/jetstreamer/horizon227-checkpoint-98249569-retained-guard-build-dec11-v1')
UNIT='qa-foundation-227-98249569-retained-guard-build-dec11-v1.service'
RELEASE=Path('/var/lib/jetstreamer/horizon212-91656907-retained-controls-native-build-dec11-v1/native-roster-release.json')
RELEASE_SHA='009ac42302cca23517a324c93da0d7524b4c8b4946f2fa230cd2127bd7d4a386'
NATIVE_SHA='c0bb6a69285a84fd53cd11c4fac31c750e7d604857ece4665e9ed02ec44bfd21'
FIT_SHA='66f0a62c3313def70084243f61e61f14c4992291e48d97edaa3a31a714734b4e'
LOCK=Path('/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock')
CPUS={28,29};RAM=4<<30;DISK=128<<20;DURATION=180;TMP=512<<20
SUCCESS='7ad2d189f7e94e70a38c781354912448'
EMPTY=dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')

def ref(p):
 p=Path(p)
 with p.open('rb') as f:return dict(path=str(p),sha256=hashlib.file_digest(f,'sha256').hexdigest())
def bound(r):
 p=Path(r['path']);s=p.lstat();assert p.resolve()==p and p.is_file() and s.st_uid==0 and not s.st_mode&0o222 and s.st_nlink==1
 assert ref(p)==r
 return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x') as f:
  os.fchmod(f.fileno(),0o400);json.dump(v,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY);os.fsync(fd);os.close(fd)
 return ref(p)
def run(*argv):return subprocess.check_output(argv,text=True,timeout=100).strip()
def props(unit,keys):return dict(v.split('=',1) for v in run('systemctl','show','--property='+','.join(keys),unit).splitlines())
def setup():
 seal=bound(ref(KIT/'deployment-seal-receipt.json'));assert seal['destination']==str(KIT)
 for m in seal['members']:assert ref(KIT/m['name'])['sha256']==m['sha256']
 assert ref(KIT/'fit.py')['sha256']==FIT_SHA
 fit=runpy.run_path(str(KIT/'fit.py'));fit['live'].__globals__['KIT']=KIT
 recipe=bound(ref(KIT/'compiler-recipe.json'));root=Path(recipe['checkout']);rev=recipe['source_revision'];git=['git','-c','safe.directory='+str(root),'-C',str(root)]
 assert run(*git,'rev-parse','HEAD')==rev and not run(*git,'status','--porcelain','--untracked-files=all')
 subprocess.run([*git,'merge-base','--is-ancestor',rev,'origin/account-updates'],check=True)
 proof=bound(ref(KIT/'source-publication.json'));assert proof['source_revision']==rev and proof['remote_contained'] is True
 payload=runpy.run_path(str(KIT/'build.py'));payload['verify_inputs'](recipe)
 release=bound(dict(path=str(RELEASE),sha256=RELEASE_SHA));assert release['roster']['sha256']==NATIVE_SHA and ref(release['roster']['path'])==release['roster']
 assert ref(release['build']['path'])==release['build']
 return recipe,fit,release

def launch():
 recipe,fit,release=setup()
 assert not (KIT/'admission.json').exists() and not (KIT/'launch.json').exists() and not list((KIT/'output').iterdir())
 folder=Path('/var/lib/jetstreamer')/('horizon262-foundation-roster-227-98249569-guard-compiler-'+str(time.time_ns()))
 census=json.loads(run(release['roster']['path'],str(folder),'--active-census-ready-226'));basis=bound(census)
 with LOCK.open('rb') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  priced=fit['live'](basis,KIT,CPUS,RAM,DISK)
  assert props(UNIT,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
  assert not (KIT/'admission.json').exists() and not list((KIT/'output').iterdir())
  opts=['AllowedCPUs=28-29','CPUAffinity=28-29','MemoryMax=4G','MemorySwapMax=0','TasksMax=96',f'RuntimeMaxSec={DURATION}',
   'PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only',
   'CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE','Restart=no','KillMode=control-group','OOMPolicy=kill','UMask=0077',
   'TemporaryFileSystem=/tmp:size=512M,noswap,mode=1777',f'ReadWritePaths={KIT}/output','LimitFSIZE=67108864','StandardOutput=journal','StandardError=journal']
  argv=['systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*('--property='+v for v in opts),'--','/usr/bin/python3','-IB',str(KIT/'build.py')]
  admission=write(KIT/'admission.json',dict(schema='foundation-227-98249569-guard-build-admission-v1',unit=UNIT,actor=ref(KIT/'build.py'),recipe=ref(KIT/'compiler-recipe.json'),
   roster_release=ref(RELEASE),census=census,fit=priced,duration_seconds=DURATION,private_tmpfs_bytes=TMP,tmpfs_included_in_ram=True,argv=argv,source_publication=ref(KIT/'source-publication.json'),publication_authorized=False))
  run(*argv)
  owner=props(UNIT,['InvocationID','AllowedCPUs','MainPID','MemoryMax','MemorySwapMax','ControlGroup'])
  assert re.fullmatch('[0-9a-f]{32}',owner['InvocationID']) and owner['AllowedCPUs']=='28-29' and owner['MemoryMax']==str(RAM) and owner['MemorySwapMax']=='0'
  print(json.dumps(write(KIT/'launch.json',dict(admission=admission,owner=owner,boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')))),flush=True)

def collect():
 recipe,_,_=setup();lref=ref(KIT/'launch.json');launch=bound(lref);iid=launch['owner']['InvocationID']
 deadline=time.monotonic()+DURATION+30
 while props(UNIT,['ActiveState'])['ActiveState'] in ('active','activating','deactivating'):
  assert time.monotonic()<deadline;time.sleep(1)
 manager=props(UNIT,list(EMPTY));physical=not (Path('/sys/fs/cgroup/system.slice')/UNIT).exists()
 journal=run('journalctl','-b','--no-pager','-o','json','_PID=1','_UID=0','UNIT='+UNIT,'INVOCATION_ID='+iid)
 rows=[json.loads(line) for line in journal.splitlines() if line];success=[r for r in rows if r.get('MESSAGE_ID')==SUCCESS and r.get('_BOOT_ID')==launch['boot_id']]
 evidence=write(KIT/'verified-drain.json',dict(schema='foundation-227-98249569-guard-build-drain-v1',launch=lref,invocation_id=iid,manager=manager,cgroup_gone=physical,pid1_events=rows,pid1_success=success[-1]['__CURSOR'] if success else None,production_admitted=False))
 assert manager==EMPTY and physical and success,(manager,physical,success)
 result=bound(ref(KIT/'output/build.json'));assert result['tests_passed'] is True and result['invocation_id']==iid and result['admission']==launch['admission']
 assert result['recipe']==ref(KIT/'compiler-recipe.json') and result['source_revision']==recipe['source_revision'] and result['guard']==ref(KIT/'output/guard')
 assert [v['argv'] for v in result['selected_tests']]==recipe['selected_test_commands']
 accepted=result|dict(schema='foundation-227-98249569-guard-build-accepted-v1',build=ref(KIT/'output/build.json'),launch=lref,verified_drain=evidence,pid1_success_cursor=success[-1]['__CURSOR'],inv=iid,cgroup_drained=True,source_publication=ref(KIT/'source-publication.json'))
 print(json.dumps(write(KIT/'accepted-build.json',accepted)),flush=True)

def main():
 cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('action',choices=['run','collect']);args=cli.parse_args();assert __debug__ and os.geteuid()==0
 if args.action=='run':launch()
 collect()
if __name__=='__main__':main()
