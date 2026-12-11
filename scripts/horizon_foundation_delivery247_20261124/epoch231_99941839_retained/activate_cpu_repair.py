"""Root-timed retention and resealing of unused metadata; never starts a service."""
import argparse,ctypes,errno,fcntl,hashlib,json,os,stat,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
STATE=Path('/var/lib/jetstreamer/horizon231-99941839-retained-runtime-dec11-v1')
VERIFY=Path('/var/lib/jetstreamer/horizon231-99941839-retained-private-verification-v1')
LOCK=Path('/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock')
UNITS=['horizon-qualify-checkpoint-continuation-231-99941839-retained-dec11-v1.service','horizon-231-99941839-retained-protective-dec11-v1.service','horizon-231-99941839-retained-protective-dec11-v1.timer','epoch231-99941839-retained-terminal-dec11-v1.service','foundation231-99941839-retained-startup-dec11-v1.scope','foundation-231-99941839-retained-verification-dispatch-v1.service','qa-foundation-231-99941839-retained-private-verification-v1.service','foundation-231-99941839-retained-verification-collect-v1.service']
def ref(p):return dict(path=str(p),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())
def bound(r):
 p=Path(r['path']);s=p.lstat();assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o222 and ref(p)==r
 return json.loads(p.read_bytes())
def identity(p):
 s=p.lstat();return dict(device=s.st_dev,inode=s.st_ino,bytes=s.st_size,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns,mode=stat.S_IMODE(s.st_mode))
def verify_directory(row,path):
 s=path.lstat();assert path.resolve()==path and stat.S_ISDIR(s.st_mode) and s.st_uid==0 and not s.st_mode&0o022
 assert (s.st_dev,s.st_ino)==(row['device'],row['inode']) and set(x.name for x in path.iterdir())==set(row['members'])
 for name,saved in row['members'].items():
  p=path/name;assert identity(p)=={k:v for k,v in saved.items() if k!='reference'}
  assert ref(p)['sha256']==saved['reference']['sha256']
def idle_units():
 rows={}
 for name in UNITS:
  raw=subprocess.check_output(['systemctl','show','--property=ActiveState,Job,MainPID,ControlPID,ControlGroup',name],text=True,timeout=20)
  row=dict(line.split('=',1) for line in raw.splitlines());assert row['ActiveState']=='inactive' and not row['Job'] and row.get('MainPID','0')=='0' and row.get('ControlPID','0')=='0' and not row.get('ControlGroup',''),(name,row)
  assert not (Path('/sys/fs/cgroup/system.slice')/name).exists(),name
  rows[name]=row
 return rows
def no_consumers(paths):
 prefixes=[str(p) for p in paths]
 def matches(s):return any(s==p or s.startswith(p+'/') or s.startswith(p+' (deleted)') for p in prefixes)
 for proc in Path('/proc').glob('[0-9]*'):
  try:
   for entry in [proc/'cwd',proc/'root',proc/'exe',*(proc/'fd').iterdir()]:
    try:target=os.readlink(entry)
    except FileNotFoundError:continue
    assert not matches(target),str(entry)
   for line in (proc/'maps').read_text().splitlines():
    fields=line.split(maxsplit=5)
    if len(fields)==6:assert not matches(fields[5]),str(proc/'maps')
   for line in (proc/'mountinfo').read_text().splitlines():
    fields=line.split();assert not matches(fields[3]) and not matches(fields[4]),str(proc/'mountinfo')
  except (FileNotFoundError,ProcessLookupError):continue

def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('plan',type=Path);a.add_argument('sha');a.add_argument('--revision',required=True);args=a.parse_args()
 assert os.geteuid()==0 and __debug__
 plan=bound(dict(path=str(args.plan),sha256=args.sha));assert plan['schema']=='foundation231-unused-admin6-metadata-transition-v1'
 assert [x['path'] for x in plan['directories']]==[str(STATE),str(VERIFY)]
 git=['git','-c','safe.directory='+str(HERE.parents[2]),'-C',str(HERE.parents[2])]
 subprocess.run([*git,'merge-base','--is-ancestor',args.revision,'origin/account-updates'],check=True)
 for name in ['activate_cpu_repair.py','prepare_cpu_repair.py']:
  source='scripts/horizon_foundation_delivery247_20261124/epoch231_99941839_retained/'+name
  assert subprocess.check_output([*git,'show',args.revision+':'+source])==(HERE/name).read_bytes()
 deployment=bound(plan['deployment_plan']);assert deployment['destination']==str(STATE)
 for member in deployment['members']:
  assert ref(member['source'])['sha256']==member['sha256']
  if member['name'].endswith('.py'):
   source='scripts/horizon_foundation_delivery247_20261124/epoch231_99941839_retained/'+member['name']
   assert subprocess.check_output([*git,'show',args.revision+':'+source])==Path(member['source']).read_bytes()
 assert ref(plan['sealer']['path'])==plan['sealer'];bound(plan['equivalence'])
 def save(name,data):
  path=args.plan.parent/name
  with path.open('x') as f:os.fchmod(f.fileno(),0o400);json.dump(data,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
  return ref(path)
 with LOCK.open('rb') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  idle=idle_units()
  for row in plan['directories']:
   assert not Path(row['retained_path']).exists();verify_directory(row,Path(row['path']))
  no_consumers([STATE,VERIFY]);assert idle_units()==idle
  libc=ctypes.CDLL(None,use_errno=True);rename=libc.renameat2;rename.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
  moves=[]
  for i,row in enumerate(plan['directories']):
   source=Path(row['path']);retained=Path(row['retained_path']);verify_directory(row,source)
   if rename(-100,os.fsencode(source),-100,os.fsencode(retained),1):raise OSError(ctypes.get_errno(),os.strerror(ctypes.get_errno()))
   fd=os.open(source.parent,os.O_DIRECTORY)
   try:os.fsync(fd)
   finally:os.close(fd)
   verify_directory(row,retained);moves.append(save(f'retention-step-{i}.json',dict(source=str(source),retained=str(retained),original_members_preserved=True,original_directory=row)))
  subprocess.run([plan['sealer']['path'],plan['deployment_plan']['path'],'--plan-sha256',plan['deployment_plan']['sha256'],'--self-sha256',plan['sealer']['sha256']],check=True,timeout=120)
  receipt=bound(ref(STATE/'deployment-seal-receipt.json'));assert receipt['plan_sha256']==plan['deployment_plan']['sha256']
  for member in deployment['members']:assert ref(STATE/member['name'])['sha256']==member['sha256']
  assert not VERIFY.exists()
  result=save('activation.json',dict(plan=ref(args.plan),retention_steps=moves,runtime_seal=ref(STATE/'deployment-seal-receipt.json'),original_metadata_preserved=True,verifier_package_retained_and_reinstallation_pending=True,source_revision=args.revision,compiler_started=False,namespace_repeated=False,replay_admitted=False,publication_authorized=False))
 print(json.dumps(result))
if __name__=='__main__':main()
