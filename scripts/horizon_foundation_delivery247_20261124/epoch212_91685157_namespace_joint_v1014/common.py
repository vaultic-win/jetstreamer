"""Exact E212 namespace contract; all host actions are explicit runtime calls."""
from pathlib import Path
import hashlib,json,os,re,runpy,stat,subprocess,time
HERE=Path(__file__).resolve().parent;V=Path('/var/lib/jetstreamer')
G=runpy.run_path(str(HERE/'parent_gate.py'))
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-212-91685157-retained-v1')
UNIT='horizon-qualify-212-91685157-retained-disk-v1.service'
KITS={phase:V/('horizon212-91685157-'+phase+'-joint-dec12-v1') for phase in ('workerless','worker-eof')}
UNITS={phase:'horizon-qualify-212-91685157-'+phase+'-joint-dec12-v1.service' for phase in KITS}
CPU=20
GUARD_CPU=21
CPUS={CPU,GUARD_CPU}
SIBLINGS={i+64 for i in CPUS}
MEMORY=(3<<30)+(512<<20)
DISK=512<<20
EVIDENCE=64<<20
LAYOUT_SHA='4e9f8edfeab134e978c955681ae58ba7fc3a244f87e4e566548c0354fb22dd1f'
GUARD={'path': '/var/lib/jetstreamer/horizon229-98947168-scratch96-guard-v1/guard', 'sha256': '12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9'}
FIELDS=('device','inode','size','mtime_ns','ctime_ns','uid','gid','mode')
def encode(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(s,n=64):return isinstance(s,str) and re.fullmatch('[a-f0-9]{'+str(n)+'}',s) and int(s,16)>0
def ref(p):
 p=Path(p)
 before=identity(p)
 assert before['uid']==0 and not before['mode']&0o222 and before['size']<=512<<20
 with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC),'rb') as stream:
  fd=os.fstat(stream.fileno())
  assert (fd.st_dev,fd.st_ino,fd.st_size)==(before['device'],before['inode'],before['size'])
  digest=hashlib.file_digest(stream,'sha256').hexdigest()
 assert identity(p)==before
 return dict(path=str(p),sha256=digest)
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
 # Publish only fully-written metadata, including the readable guard release.
 import ctypes
 temp=p.with_name(p.name+'.pending')
 assert not os.path.lexists(p)
 with temp.open('xb') as f:
  st=os.fstat(f.fileno())
  if (st.st_uid,st.st_gid)!=(0,1000):
   os.fchown(f.fileno(),0,1000)
  os.fchmod(f.fileno(),mode);f.write(b);f.flush();os.fsync(f.fileno())
 libc=ctypes.CDLL(None,use_errno=True)
 if libc.renameat2(-100,os.fsencode(temp),-100,os.fsencode(p),1):
  code=ctypes.get_errno()
  raise OSError(code,os.strerror(code),p)
 fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
 return dict(path=str(p),sha256=sha(b))
def run(*args,timeout=100):return subprocess.check_output([str(x) for x in args],text=True,timeout=timeout).strip()
def props(unit,keys):return dict(x.split('=',1) for x in run('systemctl','show','-p',','.join(keys),unit).splitlines())
def closed(unit,iid,cursor,boot):
 assert props(unit,['ActiveState','MainPID','ControlPID','ControlGroup','Job'])==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
 assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
 e=json.loads(run('journalctl','-b','--cursor',cursor,'-n','1','-o','json','--no-pager'))
 assert e['__CURSOR']==cursor and e['_UID']=='0' and e['_PID']=='1' and e['UNIT']==unit and e['INVOCATION_ID']==iid and e['_BOOT_ID']==boot.replace('-','')
 assert e['MESSAGE'].endswith('Deactivated successfully.');return e


def parent(r,drain,reader=bound):
    return G['validate'](r,drain,reader)

def check_v3_roster(basis):
    # The V3 native cannot price the corrected live 264 startup3 owner.
    assert 'horizon-qualify-264-114149276-retained-disk-v3.service' not in basis['owners']
    assert 'epoch264-114149276-retained-disk-terminal-v3.service' not in basis['owners']
    assert basis.get('active_hourly_264_registration') is None and '264' not in basis['periodic_guards']


def controls(references,report,tree):
 q=runpy.run_path(str(HERE/'qualified_release.py'))
 result=q['validate'](references,report,tree,bound,ref,closed)
 from datetime import datetime
 assert time.time()+150<datetime.fromisoformat(result['deadline'].replace('Z','+00:00')).timestamp()
 return result

def descriptor():
    package=(HERE/'layout.json').read_bytes()
    assert sha(package)==LAYOUT_SHA
    return json.loads(package)


def layout(phase,accepted,worker_identity):
    assert phase in KITS and accepted['revision']==G['REV']
    assert accepted['source']==G['SOURCE'] and accepted['verified_prefix']==G['PREFIX']
    assert accepted['worker']==G['WORKER'] and accepted['worker_bytes']==8960000
    assert accepted['exact']==22 and accepted['ignored']==6 and accepted['historical_sha256']==G['HISTORICAL_SHA']
    assert all(type(worker_identity[k]) is int for k in FIELDS)
    assert all(worker_identity[k]>0 for k in ('device','inode','mtime_ns','ctime_ns'))
    assert worker_identity['size']==8960000 and worker_identity['uid']==0
    assert worker_identity['mode'] in (0o550,0o555) and worker_identity['gid'] in (0,1000)
    assert worker_identity['mode']&0o005==0o005 or worker_identity['gid']==1000
    assert set(worker_identity)==set(FIELDS)
    kit=KITS[phase]
    raw=descriptor()
    names=raw['checkpoints']
    alias=dict(original=names,copy=dict(path=str(kit/'epoch-hashes.txt'),sha256=names['sha256']),
               destination=str(ROOT/'metadata/epoch-hashes.txt'))
    probe=str(ROOT/'scratch/worker-execution-proof')
    route=dict(method='hash-copy-then-exec',parent_revision=G['REV'],probe_directory=probe,probe_protocol_frames=0,
               probe_maximum_seconds=5,probe_maximum_copy_bytes=32<<20,source_mount_noexec=True,
               runtime_copy_mode=worker_identity['mode']&~0o222)
    # The parent and fixture execute a hash-checked private copy, never the held source.
    node=dict(path=str(KITS['workerless']/'node'),sha256=accepted['node']['sha256'])
    return dict(schema='foundation-212-91685157-namespace-layout-v1',phase=phase,root=str(ROOT),run_root=str(ROOT),
        kit=str(kit),unit=UNITS[phase],parent=accepted,node=node,worker=G['WORKER'],guard=GUARD,worker_bytes=8960000,
        cpu=CPU,guard_cpu=GUARD_CPU,excluded_siblings=sorted(SIBLINGS),scratch_fstype='ext4',
        worker_source_identity=worker_identity,worker_execution_route=route,execution_directory=probe,
        metadata_aliases=[alias],argv=[node['path'],*raw['argv_after_node']],environment=raw['environment'],
        bindings=raw['held'],replay_admitted=False,publication_authorized=False)


def fixture_unit(phase,unit,kit):
 assert phase in KITS and Path(kit)==KITS[phase]
 assert unit==UNITS[phase]=='horizon-qualify-212-91685157-'+phase+'-joint-dec12-v1.service'
 assert unit!=UNIT and re.fullmatch(r'horizon-qualify-[A-Za-z0-9@_.-]+\.service',unit)
 return unit

def guard_plan(phase,unit,kit,invocation,minimum):
 fixture_unit(phase,unit,kit)
 assert digest(invocation,32) and type(minimum) is int and minimum>0
 return dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',unit=unit,invocation_id=invocation,
  filesystem='/home/ubuntu',minimum_free_bytes=minimum,worker_root=str(ROOT),
  maximum_root_physical_bytes=64<<20,maximum_worker_vmas=3500000,receipt_directory=str(KITS[phase]/'guard'))

def layout_fields(d):
    fixture_unit(d['phase'],d['unit'],d['kit'])
    wanted=layout(d['phase'],d['parent'],d['worker_source_identity'])
    assert {k:v for k,v in d.items() if k not in ('file_bindings','worker_binding')}==wanted
    if 'file_bindings' in d or 'worker_binding' in d:
        files=d['file_bindings']
        assert len(files)==6 and files[:4]==d['bindings']
        [alias]=d['metadata_aliases']
        assert files[4]==dict(kind='metadata',path=alias['copy']['path'],destination=alias['destination'],
            sha256=alias['copy']['sha256'],**{k:files[4][k] for k in FIELDS})
        assert (files[4]['uid'],files[4]['gid'],files[4]['mode'])==(0,0,0o444)
        assert files[5]==d['worker_binding']==dict(kind='worker',destination=d['worker']['path'],
                                                  **d['worker'],**d['worker_source_identity'])
    return d


def held(d):
    layout_fields(d)
    for row in d['bindings']:
        assert identity(row['path'])=={k:row[k] for k in FIELDS}
    assert identity(d['worker']['path'])==d['worker_source_identity']
    assert ref(d['worker']['path'])==d['worker']
    assert ref(d['parent']['node']['path'])==d['parent']['node']
    assert identity(d['parent']['node']['path'])['mode']==0o500
    for alias in d['metadata_aliases']:
        assert ref(alias['original']['path'])==alias['original']
    # Earlier archive/manifest remain in original custody. No archive scan.
    prefix=bound(G['PREFIX'])
    for kind in ('archive','manifest'):
        old=prefix[kind]
        now=identity(old['path'])
        assert old['identity']==dict(device=now['device'],inode=now['inode'],bytes=now['size'],
                                  ctime_ns=now['ctime_ns'],mtime_ns=now['mtime_ns'])
        assert (now['uid'],now['gid'],now['mode'])==(1000,1000,0o600)
    return True

MEMBERS=['common.py','parent_gate.py','contract.py','fixture.py','qualify.py','guard_proof.py',
    'mount_namespace.py','worker_exec_probe.py','receipts.py','qualified_release.py','fit.py',
    'account_controller.py','paired_joint.py','cpu266.py','delivery_pair.py','controls266.py',
    'layout.json','epoch-hashes.txt']
