"""Exact V6 private scratch mount, then irreversible privilege drop to the guarded runner.

Importing is inert. Only mount_private() performs the one private mount syscall.
No host-namespace operation, remount, unmount, payload copy or child worker occurs.
"""
from pathlib import Path
import ctypes,hashlib,json,os,re,stat,sys
V=Path('/var/lib/jetstreamer')
HOST=Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v6')
VISIBLE=HOST.with_name('qualification-227-v1625-retained-98265248-v1')
SCRATCH=VISIBLE/'scratch'
TOOLS=V/'horizon227-checkpoint-98265248-retained-fixture-tools-v6-eof5-postscratchfailure'
FIXTURE=V/'horizon227-checkpoint-98265248-retained-startup-fixture-v6'
STATE=V/'horizon227-checkpoint-98265248-retained-production-v6'
UNIT='horizon-qualify-227-v1625-checkpoint-retained-98265248-v6.service'
CAPS=(1<<2)|(1<<6)|(1<<7)|(1<<8)|(1<<21)
CAP_NAMES='CAP_DAC_READ_SEARCH CAP_SETGID CAP_SETUID CAP_SETPCAP CAP_SYS_ADMIN'
CAP_FIELDS=('CapInh','CapPrm','CapEff','CapBnd','CapAmb')
FLAGS=2|4
SOURCE='foundation-227-v6-private-scratch'
SIZE=160<<30
OPTIONS=f'size={SIZE},nr_inodes=1048576,mode=0700,uid=1000,gid=1000,noswap'

def ref_fields(value,path):
 assert value==dict(path=str(path),sha256=value['sha256'])
 assert re.fullmatch('[0-9a-f]{64}',value['sha256']) and int(value['sha256'],16)
 return value

def plan(layout_ref,layout,runner,runner_plan,bootstrap,boot_id,purpose):
 state=FIXTURE if purpose=='inert' else STATE
 body=dict(schema='foundation-227-v6-private-scratch-bootstrap-v1',purpose=purpose,unit=UNIT,
  host=str(HOST),visible=str(VISIBLE),layout=layout_ref,alias_anchor=layout['alias_anchor'],inputs=layout['inputs'],
  runner=runner,runner_plan=runner_plan,bootstrap=bootstrap,boot_id=boot_id,
  scratch=dict(target=str(SCRATCH),source=SOURCE,filesystem='tmpfs',flags=FLAGS,options=OPTIONS),
  publication_authorized=False)
 validate_plan(body,state/'scratch-bootstrap-plan.json')
 return body

def validate_plan(body,path):
 assert set(body)=={'schema','purpose','unit','host','visible','layout','alias_anchor','inputs','runner','runner_plan','bootstrap','boot_id','scratch','publication_authorized'}
 assert body['schema']=='foundation-227-v6-private-scratch-bootstrap-v1' and body['purpose'] in ('inert','production')
 state=FIXTURE if body['purpose']=='inert' else STATE
 assert Path(path)==state/'scratch-bootstrap-plan.json' and body['unit']==UNIT
 assert body['host']==str(HOST) and body['visible']==str(VISIBLE) and body['publication_authorized'] is False
 assert body['alias_anchor']['backing']==str(HOST) and body['alias_anchor']['visible']==str(VISIBLE)
 ns=body['alias_anchor']['host_namespace'];assert set(ns)=={'device','inode'} and all(type(v) is int and v>0 for v in ns.values())
 assert len(body['inputs'])==len({r['target'] for r in body['inputs']})==7
 assert re.fullmatch('[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',body['boot_id'])
 assert body['scratch']==dict(target=str(SCRATCH),source=SOURCE,filesystem='tmpfs',flags=FLAGS,options=OPTIONS)
 ref_fields(body['layout'],FIXTURE/'fixture-layout.json')
 ref_fields(body['runner'],TOOLS/'epoch227_checkpoint_startup.py')
 ref_fields(body['runner_plan'],state/'runner-plan.json')
 ref_fields(body['bootstrap'],TOOLS/'scratch_bootstrap.py')

def parse(raw):
 def unescape(s):return re.sub(r'\\(040|011|012|134)',lambda m:chr(int(m[1],8)),s)
 rows=[]
 for line in raw.splitlines():
  a,b=line.split(' - ',1);a=a.split();b=b.split();assert len(a)>=6 and len(b)>=3
  rows.append(dict(mount_id=int(a[0]),parent_id=int(a[1]),device=a[2],root=unescape(a[3]),target=unescape(a[4]),
   flags=a[5].split(','),optional=a[6:],filesystem=b[0],source=unescape(b[1])))
 assert rows and len({r['mount_id'] for r in rows})==len(rows)
 return rows

def covering(rows,path):
 found=[r for r in rows if Path(path).is_relative_to(r['target'])]
 depth=max(len(Path(r['target']).parts) for r in found)
 row,=[r for r in found if len(Path(r['target']).parts)==depth]
 return row

def table(body,rows,mounted):
 anchor=body['alias_anchor'];alias,=[r for r in rows if r['target']==str(VISIBLE)]
 assert alias['root']==anchor['source']==str(HOST) and alias['device']=='259:1' and alias['filesystem']=='ext4'
 assert {'rw','noexec'}<=set(alias['flags']) and 'ro' not in alias['flags']
 assert alias['source']==anchor['host_mount']['source']
 backing=covering(rows,HOST)
 assert backing['source']==alias['source'] and backing['device']==alias['device']
 assert Path(backing['root'])/HOST.relative_to(backing['target'])==HOST
 assert {'ro','noexec'}<=set(backing['flags']) and 'rw' not in backing['flags']
 for child in ('state','output'):assert covering(rows,VISIBLE/child)==alias
 targets={r['target'] for r in body['inputs']}
 for target in targets|{str(VISIBLE/'ledger/compact-indexes')}:
  row,=[r for r in rows if r['target']==target]
  assert {'ro','noexec'}<=set(row['flags']) and 'rw' not in row['flags']
 scratch=[r for r in rows if r['target']==str(SCRATCH)]
 if mounted:
  scratch,=scratch
  assert scratch['filesystem']=='tmpfs' and scratch['root']=='/' and scratch['source']==SOURCE
  assert scratch['device']!=alias['device'] and {'rw','nosuid','nodev'}<=set(scratch['flags'])
  assert not {'ro','noexec'}&set(scratch['flags']) and scratch['parent_id']==alias['mount_id']
  assert sum(r['device']==scratch['device'] for r in rows)==1,'secondary scratch alias'
 else:
  assert not scratch and covering(rows,SCRATCH)==alias,'pre-existing or hidden scratch mount'
 for row in rows:
  assert not any(f.startswith(('shared:','master:','propagate_from:')) for f in row['optional'])
  assert all(Path(row[k]).is_absolute() and '..' not in Path(row[k]).parts for k in ('target','root'))
  if row==alias or (mounted and row==scratch):continue
  if Path(row['target']).is_relative_to(VISIBLE):
   assert row['target'] in targets|{str(VISIBLE/'ledger/compact-indexes')}
   assert {'ro','noexec'}<=set(row['flags']) and 'rw' not in row['flags']
  if Path(row['target']).is_relative_to(HOST) or (row['device']==alias['device'] and Path(row['root']).is_relative_to(HOST)):
   assert {'ro','noexec'}<=set(row['flags']) and 'rw' not in row['flags']
 return True

def credentials(status,dropped):
 uid=1000 if dropped else 0
 assert all([int(v) for v in status[k].split()]==[uid]*4 for k in ('Uid','Gid'))
 assert status['NoNewPrivs'].strip()=='1'
 if dropped:
  assert status['Groups'].split()==[] and all(int(status[k],16)==0 for k in CAP_FIELDS)
 else:
  assert all(int(status[k],16)==CAPS for k in ('CapPrm','CapEff','CapBnd'))
  assert all(int(status[k],16)&~CAPS==0 for k in ('CapInh','CapAmb'))

def bytes_bound(reference):
 p=Path(reference['path']);before=p.lstat()
 def identity(m):return (m.st_dev,m.st_ino,m.st_size,m.st_uid,m.st_mode,m.st_nlink,m.st_ctime_ns,m.st_mtime_ns)
 assert p.resolve(strict=True)==p and stat.S_ISREG(before.st_mode) and before.st_uid==0
 assert before.st_nlink==1 and not before.st_mode&0o222 and before.st_size<1<<20
 with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC),'rb') as f:
  assert identity(os.fstat(f.fileno()))==identity(before);raw=f.read((1<<20)+1)
  assert identity(os.fstat(f.fileno()))==identity(p.lstat())==identity(before)
 assert len(raw)==before.st_size and hashlib.sha256(raw).hexdigest()==reference['sha256']
 return raw

def namespace(path):
 s=Path(path).stat();return dict(device=s.st_dev,inode=s.st_ino)

def runtime(body,dropped):
 credentials(dict(line.split(':',1) for line in Path('/proc/self/status').read_text().splitlines() if ':' in line),dropped)
 assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==body['boot_id']
 assert Path('/proc/self/cgroup').read_text()=='0::/system.slice/'+UNIT+'\n'
 assert re.fullmatch('[0-9a-f]{32}',os.environ['INVOCATION_ID']) and int(os.environ['INVOCATION_ID'],16)
 current=namespace('/proc/self/ns/mnt');host=body['alias_anchor']['host_namespace']
 assert current!=host
 assert Path(__file__).resolve()==TOOLS/'scratch_bootstrap.py'
 bytes_bound(body['bootstrap']);bytes_bound(body['runner'])
 runner=json.loads(bytes_bound(body['runner_plan']))
 assert runner['unit']==UNIT and runner['run_root']==str(VISIBLE) and runner['startup_seconds']==90
 for key,name in (('', ''),('state','state'),('output','output')):
  s=(VISIBLE/name).stat();p=body['alias_anchor']['backing_host'][key]
  assert (s.st_dev,s.st_ino)==(p['device'],p['inode']) and stat.S_ISDIR(s.st_mode)
 table(body,parse(Path('/proc/self/mountinfo').read_text()),dropped)
 return current

def mount_private(body):
 before=runtime(body,False)
 layout=json.loads(bytes_bound(body['layout']))
 assert layout['alias_anchor']==body['alias_anchor'] and layout['inputs']==body['inputs']
 assert not list(SCRATCH.iterdir()) and not SCRATCH.is_symlink()
 raw_before=Path('/proc/self/mountinfo').read_text();rows_before=parse(raw_before)
 libc=ctypes.CDLL(None,use_errno=True);mount=libc.mount
 mount.argtypes=(ctypes.c_char_p,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_ulong,ctypes.c_char_p);mount.restype=ctypes.c_int
 if mount(SOURCE.encode(),os.fsencode(SCRATCH),b'tmpfs',FLAGS,OPTIONS.encode()):
  error=ctypes.get_errno();raise OSError(error,os.strerror(error),str(SCRATCH))
 assert namespace('/proc/self/ns/mnt')==before
 rows_after=parse(Path('/proc/self/mountinfo').read_text())
 assert [r for r in rows_after if r['target']!=str(SCRATCH)]==rows_before
 table(body,rows_after,True)
 s=SCRATCH.stat();assert (s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode))==(1000,1000,0o700)
 assert not list(SCRATCH.iterdir())

def drop_argv(path,digest):
 return ['/usr/bin/setpriv','--reuid=1000','--regid=1000','--clear-groups','--bounding-set=-all',
  '--inh-caps=-all','--ambient-caps=-all','--no-new-privs','--','/usr/bin/python3','-IB',str(TOOLS/'scratch_bootstrap.py'),'dropped',str(path),digest]

def main(args):
 assert __debug__ and len(args)==3 and args[0] in ('mount','dropped')
 action,path,digest=args;ref=ref_fields(dict(path=path,sha256=digest),Path(path));body=json.loads(bytes_bound(ref));validate_plan(body,path)
 if action=='mount':
  mount_private(body);argv=drop_argv(path,digest);os.execv(argv[0],argv)
 runtime(body,True)
 argv=['/usr/bin/python3','-IB',body['runner']['path'],body['runner_plan']['path'],body['runner_plan']['sha256']]
 os.execv(argv[0],argv)

if __name__=='__main__':main(sys.argv[1:])
