"""Exact E231 namespace contract; all host actions are explicit runtime calls."""
from pathlib import Path
import hashlib,json,os,re,runpy,stat,subprocess,time
HERE=Path(__file__).resolve().parent;V=Path('/var/lib/jetstreamer')
PACKAGE='epoch231_99958116_guarded_retry_v2'
PAST='epoch231_99958116_namespace_joint_v1014_eof_v6'
PARENT_PACKAGE='epoch231_retained99958116_parent_retry_v2'
ACTOR='epoch231_99958116_actor_qualification_v3'
CHECKOUT=HERE.name==PACKAGE
OLD=HERE.with_name(PAST) if CHECKOUT else HERE
MOUNT_SHA='158b4f3833c87439e74e26f83181788e874cbe89372c5197fec75f369feaf340'
G=runpy.run_path(str(HERE/'parent_gate.py'))
ROOT=Path('/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99958116-retained-dec13-v2')
UNIT='horizon-qualify-checkpoint-continuation-231-99958116-retained-dec13-v2.service'
KITS={phase:V/('horizon231-99958116-'+phase+'-retry-dec13-v2') for phase in ('workerless','worker-eof')}
UNITS={phase:'horizon-qualify-231-99958116-'+phase+'-retry-dec13-v2'+'.service' for phase in KITS}
ASSETS=KITS['workerless']
STATE=V/'horizon231-99958116-retained-runtime-dec13-v2'
RAM=(3<<30)+(512<<20)
DISK=512<<20
WALL=90
RESERVE=90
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
def publish_once(p,x,owner):
 import ctypes
 assert os.geteuid()==owner and owner in (0,1000)
 p=Path(p);tmp=p.with_name('.'+p.name+'.new')
 raw=encode(x)
 with tmp.open('xb') as f:
  if owner==0:os.fchown(f.fileno(),0,1000)
  os.fchmod(f.fileno(),0o440 if owner==0 else 0o400)
  f.write(raw);f.flush();os.fsync(f.fileno())
 libc=ctypes.CDLL(None,use_errno=True)
 if libc.renameat2(-100,os.fsencode(tmp),-100,os.fsencode(p),1):
  code=ctypes.get_errno()
  raise OSError(code,os.strerror(code))
 fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
 return dict(path=str(p),sha256=sha(raw))

def run(*args,timeout=100):return subprocess.check_output([str(x) for x in args],text=True,timeout=timeout).strip()
def props(unit,keys):return dict(x.split('=',1) for x in run('systemctl','show','-p',','.join(keys),unit).splitlines())
def closed(unit,iid,cursor,boot):
 assert props(unit,['ActiveState','MainPID','ControlPID','ControlGroup','Job'])==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
 assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
 e=json.loads(run('journalctl','-b','--cursor',cursor,'-n','1','-o','json','--no-pager'))
 assert e['__CURSOR']==cursor and e['_PID']=='1' and e['UNIT']==unit and e['INVOCATION_ID']==iid and e['_BOOT_ID']==boot.replace('-','')
 assert e['MESSAGE'].endswith('Deactivated successfully.');return e

def parent(r,reader=bound):return G['validate'](r,reader)
def metadata_refs():
 raw=(OLD/'compiled-metadata.json').read_bytes()
 assert sha(raw)=='1df3c76ff2028a2bd72e6a13e64c5700e614f7ddaa670653fa01eaab25df8eae'
 return json.loads(raw)
def environment():
 return dict(CLOUDSDK_CONFIG=str(ROOT/'scratch/isolated-empty-gcloud'),JETSTREAMER_ALLOW_CANDIDATE_RUNTIME='1',
             JETSTREAMER_HISTORICAL_WORKER_EPOCH231_CONTINUATION=str(ASSETS/'images/jetstreamer-historical-worker-v1-6-20'),
             MALLOC_ARENA_MAX='2',RAYON_NUM_THREADS='4',RUST_MIN_STACK='67108864',TMPDIR=str(ROOT/'scratch'),TOKIO_WORKER_THREADS='2')
def donor_layout(reference):
 raw=(OLD/'donor-layout.json').read_bytes()
 assert reference==DONOR and sha(raw)==DONOR['sha256']
 return json.loads(raw)
def layout(phase,accepted,reader=donor_layout):
 assert phase in KITS;kit=KITS[phase];old=reader(DONOR);indices=[]
 for row in old['indices']:
  row=dict(row);row['target']=row['target'].replace('checkpoint-continuation-231-99950049-retained-dec12-v1',ROOT.name);indices.append(row)
 refs=metadata_refs();assert refs['source']==G['SOURCE']
 return dict(schema='foundation-231-99958116-retry-namespace-layout-v1',phase=phase,environment=environment(),production_unit=UNIT,production_state=str(STATE),root=str(ROOT),run_root=str(ROOT),kit=str(kit),unit=UNITS[phase],parent=accepted,
  indices=indices,snapshot=old['snapshot'],metadata=refs,metadata_aliases=[dict(name=k,original=v,copy=dict(path=str(ASSETS/('metadata-'+k+'.input')),sha256=v['sha256'])) for k,v in sorted(refs.items())],
  node=dict(path=str(ASSETS/'images/jetstreamer-node'),sha256=accepted['node']['sha256']),worker=dict(path=str(ASSETS/'images/jetstreamer-historical-worker-v1-6-20'),sha256=G['WORKER']['sha256']),
  guard=GUARD,cpu=CPU,guard_cpu=GUARD_CPU,excluded_siblings=sorted(SIBLINGS),scratch_bytes=SCRATCH,worker_bytes=8972784,
  execution_directory=str(ROOT/'scratch/worker-execution-proof'),worker_execution_route=dict(method='hash-copy-then-exec',parent_revision=G['REVISION'],probe_directory=str(ROOT/'scratch/worker-execution-proof'),probe_protocol_frames=0,probe_maximum_seconds=5,probe_maximum_copy_bytes=32<<20,source_mount_noexec=True,runtime_copy_mode=0o555),replay_admitted=False,publication_authorized=False)
def fixture_unit(phase,unit,kit):
 assert phase in KITS and Path(kit)==KITS[phase]
 assert unit==UNITS[phase]=='horizon-qualify-231-99958116-'+phase+'-retry-dec13-v2'+'.service'
 assert unit!=UNIT and re.fullmatch(r'horizon-qualify-[A-Za-z0-9@_.-]+\.service',unit)
 return unit

def guard_plan(phase,unit,kit,invocation,minimum):
 fixture_unit(phase,unit,kit)
 assert digest(invocation,32) and type(minimum) is int and minimum>0
 return dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',unit=unit,invocation_id=invocation,
  filesystem='/home/ubuntu',minimum_free_bytes=minimum,worker_root=str(ROOT),
  maximum_root_physical_bytes=64<<20,maximum_worker_vmas=3500000,receipt_directory=str(KITS[phase]/'guard'))

def layout_fields(d):
 phase=d['phase']
 assert phase in KITS
 a=d['parent']
 assert a['admission_controller']['actor']==dict(path=str(G['OPERATOR']/'parent_operator.py'),sha256=G['OPERATOR_SHA'])
 assert a['admission_controller']['original_binding']==G['BINDING']
 assert a['admission_controller']['original_seal']==G['PREVIOUS_SEAL']
 assert a['admission_controller']['clone']==a['clone']==G['CUSTODY']
 assert a['admission_controller']['verified264']['reconciliation']['sha256']==G['RECONCILIATION']
 assert a['revision']==G['REVISION'] and a['source']==G['SOURCE'] and a['worker']==G['WORKER']
 G['exact'](a['confirmation'],G['PARENT']/'qualified-parent.json')
 G['exact'](a['node'],G['PARENT']/'output/jetstreamer-node')
 assert a['node']['sha256']!='fbb854ac96633712478a19bbfdecc9d7ed6a1d89ad906f4f8761c840cdd1c987'
 assert a['parent_copy_source']==dict(file='jetstreamer-node/src/historical.rs',sha256='b703a57f4e7590065e8e7693290a747d73ee5b0ca52b420f7884e8d844eebaa6')
 assert {k:v for k,v in d.items() if k not in ('file_bindings','worker_binding')}==layout(phase,a)
 assert ('file_bindings' in d)==('worker_binding' in d)
 fixture_unit(phase,d['unit'],d['kit'])
 if 'file_bindings' in d:
  rows=d['file_bindings']
  assert len(rows)==18 and d['worker_binding']==rows[-1]
  assert len({(r['device'],r['inode']) for r in rows})==len(rows)
  for row,base in zip(rows,sources(d),strict=True):
   assert {k:v for k,v in row.items() if k not in FIELDS}==base
   assert all(type(row[k]) is int for k in FIELDS)
   assert row['uid']==0 and not row['mode']&0o222 and row['size']>0
  for row,expected in zip(rows[:4],[*d['indices'],d['snapshot']],strict=True):
   meta=expected['identity']
   assert all(row[k]==meta[k] for k in ('device','inode','mtime_ns','ctime_ns'))
   assert row['size']==meta['bytes']
   if row['kind']=='snapshot':
    assert (row['gid'],row['mode'])==(1000,0o440)
   else:
    assert row['mode']==meta['mode']==0o444 and row['gid']==0
  for row in rows[4:-2]:
   assert (row['kind'],row['gid'],row['mode'])==('metadata',0,0o444)
  for row in rows[-2:]:
   assert row['mode']==0o555 and row['gid']==1000 and row['size']<=128<<20
  assert rows[-1]['size']==d['worker_bytes']
 return d

def sources(d):
 rows=[dict(kind='index',path=row['source'],destination=row['target']) for row in d['indices']]
 rows.append(dict(kind='snapshot',path=d['snapshot']['target'],destination=d['snapshot']['target']))
 rows.extend(dict(kind='metadata',path=x['copy']['path'],destination=x['original']['path']) for x in d['metadata_aliases'])
 rows.extend(dict(kind=k,path=d[k]['path'],destination=d[k]['path'],sha256=d[k]['sha256']) for k in ('node','worker'))
 assert len(rows)==18 and len({r['destination'] for r in rows})==18
 return rows

def bound_views(d):
 rows=[dict(r,**identity(r['path'])) for r in sources(d)]
 return layout_fields(dict(d,file_bindings=rows,worker_binding=rows[-1]))

def held(d):
 for r in [*d['indices'],d['snapshot']]:
  source=r.get('source',r['target']);now=identity(source);old=r['identity']
  assert all(now[k]==old[k] for k in ('device','inode','mtime_ns','ctime_ns')) and now['size']==old['bytes']
  assert now['uid']==0 and now['mode']&0o222==0
  if 'mode' in old:assert now['mode']==old['mode']
