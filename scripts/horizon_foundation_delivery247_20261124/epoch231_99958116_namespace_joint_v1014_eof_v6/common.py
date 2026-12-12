"""Exact E231 namespace contract; all host actions are explicit runtime calls."""
from pathlib import Path
import hashlib,json,os,re,runpy,stat,subprocess,time
HERE=Path(__file__).resolve().parent;V=Path('/var/lib/jetstreamer')
G=runpy.run_path(str(HERE/'parent_gate.py'))
ROOT=Path('/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99958116-retained-dec12-v1')
UNIT='horizon-qualify-checkpoint-continuation-231-99958116-retained-dec12-v1.service'
KITS={phase:V/('horizon231-99958116-'+phase+'-joint-dec12-'+('v5' if phase=='workerless' else 'v6')) for phase in ('workerless','worker-eof')}
UNITS={phase:'horizon-qualify-231-99958116-'+phase+'-joint-dec12-'+('v5' if phase=='workerless' else 'v6')+'.service' for phase in KITS}
CPU=16;GUARD_CPU=17;CPUS={16,17};SIBLINGS={80,81};SCRATCH=96<<30
DONOR=dict(path=str(V/'horizon231-99950049-retained-namespace-dec12-v1/layout.json'),sha256='cc0e86b15ce814d66dd56ef46ab87d0afc030955e4cde371904e9b0a0033b013')
GUARD=dict(path=str(V/'horizon229-98947168-scratch96-guard-v1/guard'),sha256='12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9')
FIELDS=('device','inode','size','mtime_ns','ctime_ns','uid','gid','mode')
def encode(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(s,n=64):return isinstance(s,str) and re.fullmatch('[a-f0-9]{'+str(n)+'}',s) and int(s,16)>0
def ref(p):
 p=Path(p);return dict(path=str(p),sha256=sha(stable(p,512<<20)))
def identity(p):
 p=Path(p);s=p.lstat();assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1
 return dict(device=s.st_dev,inode=s.st_ino,size=s.st_size,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns,uid=s.st_uid,gid=s.st_gid,mode=stat.S_IMODE(s.st_mode))
def stable(p,limit=32<<20):
 p=Path(p);before=identity(p);assert before['uid']==0 and not before['mode']&0o222 and before['size']<=limit
 raw=p.read_bytes();assert len(raw)==before['size'] and identity(p)==before;return raw
def bound(r):
 assert set(r)=={'path','sha256'} and digest(r['sha256']);raw=stable(r['path']);assert sha(raw)==r['sha256'];return json.loads(raw)
def save(p,x,mode=0o440):
 p=Path(p);b=x if isinstance(x,bytes) else encode(x)
 with p.open('xb') as f:os.fchown(f.fileno(),0,1000);os.fchmod(f.fileno(),mode);f.write(b);f.flush();os.fsync(f.fileno())
 fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY);os.fsync(fd);os.close(fd)
 return dict(path=str(p),sha256=sha(b))
def run(*args,timeout=100):return subprocess.check_output([str(x) for x in args],text=True,timeout=timeout).strip()
def props(unit,keys):return dict(x.split('=',1) for x in run('systemctl','show','-p',','.join(keys),unit).splitlines())
def closed(unit,iid,cursor,boot):
 assert props(unit,['ActiveState','MainPID','ControlPID','ControlGroup','Job'])==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
 assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
 e=json.loads(run('journalctl','-b','--cursor',cursor,'-n','1','-o','json','--no-pager'))
 assert e['__CURSOR']==cursor and e['_PID']=='1' and e['UNIT']==unit and e['INVOCATION_ID']==iid and e['_BOOT_ID']==boot.replace('-','')
 assert e['MESSAGE'].endswith('Deactivated successfully.');return e

def parent(r,reader=bound):return G['validate'](r,reader)
def controls(references,report,tree):
 q=runpy.run_path(str(HERE/'qualified_release.py'))
 result=q['validate'](references,report,tree,bound,ref,closed)
 from datetime import datetime
 assert time.time()+150<datetime.fromisoformat(result['deadline'].replace('Z','+00:00')).timestamp()
 return result
def metadata_refs():return json.loads((HERE/'compiled-metadata.json').read_bytes())
def layout(phase,accepted,reader=bound):
 assert phase in KITS;kit=KITS[phase];old=reader(DONOR);indices=[]
 for row in old['indices']:
  row=dict(row);row['target']=row['target'].replace('checkpoint-continuation-231-99950049-retained-dec12-v1',ROOT.name);indices.append(row)
 refs=metadata_refs();assert refs['source']==G['SOURCE']
 return dict(schema='foundation-231-99958116-namespace-layout-v1',phase=phase,root=str(ROOT),run_root=str(ROOT),kit=str(kit),unit=UNITS[phase],parent=accepted,
  indices=indices,snapshot=old['snapshot'],metadata=refs,metadata_aliases=[dict(name=k,original=v,copy=dict(path=str(kit/('metadata-'+k+'.input')),sha256=v['sha256'])) for k,v in sorted(refs.items())],
  node=dict(path=str(kit/'images/jetstreamer-node'),sha256=accepted['node']['sha256']),worker=dict(path=str(kit/'images/jetstreamer-historical-worker-v1-6-20'),sha256=G['WORKER']['sha256']),
  guard=GUARD,cpu=CPU,guard_cpu=GUARD_CPU,excluded_siblings=sorted(SIBLINGS),scratch_bytes=SCRATCH,worker_bytes=8972784,
  execution_directory=str(ROOT/'scratch/worker-execution-proof'),worker_execution_route=dict(method='hash-copy-then-exec',parent_revision=G['REVISION'],probe_directory=str(ROOT/'scratch/worker-execution-proof'),probe_protocol_frames=0,probe_maximum_seconds=5,probe_maximum_copy_bytes=32<<20,source_mount_noexec=True,runtime_copy_mode=0o555),replay_admitted=False,publication_authorized=False)
def fixture_unit(phase,unit,kit):
 assert phase in KITS and Path(kit)==KITS[phase]
 assert unit==UNITS[phase]=='horizon-qualify-231-99958116-'+phase+'-joint-dec12-'+('v5' if phase=='workerless' else 'v6')+'.service'
 assert unit!=UNIT and re.fullmatch(r'horizon-qualify-[A-Za-z0-9@_.-]+\.service',unit)
 return unit

def guard_plan(phase,unit,kit,invocation,minimum):
 fixture_unit(phase,unit,kit)
 assert digest(invocation,32) and type(minimum) is int and minimum>0
 return dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',unit=unit,invocation_id=invocation,
  filesystem='/home/ubuntu',minimum_free_bytes=minimum,worker_root=str(ROOT),
  maximum_root_physical_bytes=64<<20,maximum_worker_vmas=3500000,receipt_directory=str(KITS[phase]/'guard'))

def layout_fields(d):
 assert d['schema']=='foundation-231-99958116-namespace-layout-v1' and d['root']==str(ROOT)
 phase=d['phase'];assert phase in KITS and d['kit']==str(KITS[phase]) and d['unit']==UNITS[phase]
 assert d['cpu']==CPU and d['guard_cpu']==GUARD_CPU and d['excluded_siblings']==sorted(SIBLINGS)
 assert d['scratch_bytes']==SCRATCH and d['worker_bytes']==8972784
 assert d['metadata']==metadata_refs() and d['parent']['source']==G['SOURCE'] and d['parent']['worker']==G['WORKER']
 assert d['worker']==dict(path=str(KITS[phase]/'images/jetstreamer-historical-worker-v1-6-20'),sha256=G['WORKER']['sha256'])
 assert d['node']==dict(path=str(KITS[phase]/'images/jetstreamer-node'),sha256=d['parent']['node']['sha256'])
 assert d['guard']==GUARD and d['replay_admitted'] is d['publication_authorized'] is False
 assert len(d['indices'])==3 and len({r['source'] for r in d['indices']})==3
 raw=(HERE/'donor-layout.json').read_bytes();assert sha(raw)==DONOR['sha256'];donor=json.loads(raw)
 expected=[dict(row,target=row['target'].replace('checkpoint-continuation-231-99950049-retained-dec12-v1',ROOT.name)) for row in donor['indices']]
 assert d['indices']==expected and d['snapshot']==donor['snapshot']
 assert all(Path(r['target']).is_relative_to(ROOT/'ledger/compact-indexes') and '..' not in Path(r['target']).parts for r in d['indices'])
 assert d['snapshot']['identity']['sha256']=='4070b0b5ec5c388c505b7d126988c2ca5fe8a0aa7abc1156ebe88a80fd570fd1' and d['snapshot']['identity']['bytes']==10205180990
 assert d['snapshot']['target']==d['snapshot']['identity']['path']
 assert d['metadata_aliases']==[dict(name=k,original=v,copy=dict(path=str(KITS[phase]/('metadata-'+k+'.input')),sha256=v['sha256'])) for k,v in sorted(d['metadata'].items())]
 return d

def held(d):
 for r in [*d['indices'],d['snapshot']]:
  source=r.get('source',r['target']);now=identity(source);old=r['identity']
  assert all(now[k]==old[k] for k in ('device','inode','mtime_ns','ctime_ns')) and now['size']==old['bytes']
  assert now['uid']==0 and now['mode']&0o222==0
  if 'mode' in old:assert now['mode']==old['mode']
