"""Exact private file-remount bootstrap. Importing this module has no side effects.

Only bootstrap() mutates mounts; callers must bind its source and the full scope.
It uses mount(2) with MS_BIND|MS_REMOUNT, never a filesystem-wide remount.
"""
from pathlib import Path
import ctypes
import os
import re
import stat

MS_RDONLY=1
MS_NOSUID=2
MS_NODEV=4
MS_NOEXEC=8
MS_REMOUNT=32
MS_BIND=4096
MS_REC=16384
MS_PRIVATE=1<<18
REMOUNT_FLAGS=MS_REMOUNT|MS_BIND|MS_RDONLY|MS_NOSUID|MS_NODEV|MS_NOEXEC
BOOTSTRAP_CAPS=(1<<2)|(1<<6)|(1<<7)|(1<<8)|(1<<21)
CAPABILITY_NAMES='CAP_DAC_READ_SEARCH CAP_SETGID CAP_SETUID CAP_SETPCAP CAP_SYS_ADMIN'
CAP_FIELDS=('CapInh','CapPrm','CapEff','CapBnd','CapAmb')
REQUIRED_FLAGS={'ro','nosuid','nodev','noexec'}
FIELD_NAMES=('device','inode','size','ctime_ns','mtime_ns','uid','gid','mode')
DESTINATIONS=('input/snapshot-114128536-8RAsqGL6Z5sW26dJebY1BCNGswogb6wGt4eDxZm3Xfh2.tar.zst', 'ledger/genesis.tar.bz2', 'index/epoch-263-slot-ranges.raw', 'index/epoch-264-slot-ranges.raw', 'ledger/compact-indexes/263/epoch-263-bafyreigxrmfqit5ucwl5kvsoqzxsy5cac2zythn24mqaszbyup7xb75erm-mainnet-slot-to-cid.index', 'ledger/compact-indexes/264/epoch-264-bafyreidjr3q2eqeytn3eyapobwzwrb6iw5tiu3ovsrc5akqblbysgzahgi-mainnet-cid-to-offset-and-size.index', 'ledger/compact-indexes/264/epoch-264-bafyreidjr3q2eqeytn3eyapobwzwrb6iw5tiu3ovsrc5akqblbysgzahgi-mainnet-slot-to-cid.index', 'ledger/historical-worker')



def namespace_identity(path='/proc/self/ns/mnt'):
    s=Path(path).stat()
    return dict(device=s.st_dev,inode=s.st_ino)


def assert_private_namespace(host,current,boot,actual_boot):
    assert set(host)==set(current)=={'device','inode'}
    assert all(type(v) is int and v>0 for v in [*host.values(),*current.values()])
    assert current!=host,'refusing a mount operation in the captured PID1 mount namespace'
    assert re.fullmatch('[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',boot)
    assert actual_boot==boot,'different boot from the launcher'


def parse_status(raw):
    return dict(line.split(':',1) for line in raw.splitlines() if ':' in line)


def assert_bootstrap_credentials(status):
    assert [int(x) for x in status['Uid'].split()]==[0]*4
    assert [int(x) for x in status['Gid'].split()]==[0]*4
    assert status['NoNewPrivs'].strip()=='1'
    for field in ('CapPrm','CapEff','CapBnd'):
        assert int(status[field],16)==BOOTSTRAP_CAPS,(field,status[field])
    for field in ('CapInh','CapAmb'):
        assert int(status[field],16)&~BOOTSTRAP_CAPS==0,(field,status[field])


def assert_dropped_credentials(status):
    assert [int(x) for x in status['Uid'].split()]==[1000]*4
    assert [int(x) for x in status['Gid'].split()]==[1000]*4
    assert status['Groups'].split()==[]
    assert all(int(status[k],16)==0 for k in CAP_FIELDS)
    assert status['NoNewPrivs'].strip()=='1'


def validate_bindings(rows,run):
    assert str(run).startswith('/') and '..' not in Path(run).parts
    assert len(rows)==8 and [r['kind'] for r in rows]==['bootstrap','genesis','raw-slot-range','raw-slot-range','slot-to-cid','cid-to-offset-and-size','slot-to-cid','worker']
    assert [r['destination'] for r in rows]==[str(Path(run)/p) for p in DESTINATIONS]
    assert len({r['path'] for r in rows})==8
    for r in rows:
        assert Path(r['path']).is_absolute() and '..' not in Path(r['path']).parts
        assert r['path']!=r['destination'] and not Path(r['path']).is_relative_to(run)
        assert all(type(r[k]) is int for k in FIELD_NAMES)
        import runpy
        check=runpy.run_path(str(Path(__file__).resolve().parent/'namespace_inputs.py'))
        check['validate_identity'](r,{k:r[k] for k in FIELD_NAMES})


def unescape(path):
    return re.sub(r'\\(040|011|012|134)',lambda m:chr(int(m[1],8)),path)


def parse_mountinfo(raw):
    result=[]
    for line in raw.splitlines():
        left,right=line.split(' - ',1);a=left.split();b=right.split()
        assert len(a)>=6 and len(b)>=3
        result.append(dict(mount_id=int(a[0]),parent_id=int(a[1]),device=a[2],root=unescape(a[3]),target=unescape(a[4]),flags=a[5].split(','),optional=a[6:],filesystem=b[0],source=unescape(b[1])))
    assert len({r['mount_id'] for r in result})==len(result)
    return result


def assert_private_propagation(mounts):
    assert not any(v.startswith(('shared:','master:','propagate_from:')) for row in mounts for v in row['optional'])


def file_mounts(rows,mounts,strict):
    chosen=[]
    for row in rows:
        matches=[m for m in mounts if m['target']==row['destination']]
        assert len(matches)==1,(row['destination'],'not one exact file mountpoint')
        m=matches[0]
        assert m['device']==f"{os.major(row['device'])}:{os.minor(row['device'])}"
        assert (REQUIRED_FLAGS if strict else {'ro','noexec'})<=set(m['flags'])
        chosen.append(m)
    assert len({m['mount_id'] for m in chosen})==8
    return chosen


def validate_remounts(before,after):
    assert len(before)==len(after)==8
    for old,new in zip(before,after):
        assert {k:v for k,v in old.items() if k not in ('flags','optional')}=={k:v for k,v in new.items() if k not in ('flags','optional')}
        assert REQUIRED_FLAGS<=set(new['flags'])


def metadata(path):
    p=Path(path);s=p.lstat()
    assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1,p
    return dict(device=s.st_dev,inode=s.st_ino,size=s.st_size,ctime_ns=s.st_ctime_ns,mtime_ns=s.st_mtime_ns,uid=s.st_uid,gid=s.st_gid,mode=stat.S_IMODE(s.st_mode))


def exact_metadata(row):
    actual=metadata(row['destination'])
    assert actual=={k:row[k] for k in FIELD_NAMES}
    return actual


def mount_call(target,flags,source=None):
    libc=ctypes.CDLL(None,use_errno=True)
    fn=libc.mount
    fn.argtypes=(ctypes.c_char_p,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_ulong,ctypes.c_void_p)
    fn.restype=ctypes.c_int
    if fn(None if source is None else os.fsencode(source),os.fsencode(target),None,flags,None):
        error=ctypes.get_errno()
        raise OSError(error,os.strerror(error),target)


def bootstrap(scope,run):
    assert __debug__
    assert_bootstrap_credentials(parse_status(Path('/proc/self/status').read_text()))
    ns=namespace_identity()
    assert_private_namespace(scope['host_mount_namespace'],ns,scope['boot_id'],Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    rows=[*scope['profile']['readonly_bindings'],scope['profile']['worker_binding']]
    validate_bindings(rows,run)
    identities=[exact_metadata(row) for row in rows]
    before=file_mounts(rows,parse_mountinfo(Path('/proc/self/mountinfo').read_text()),False)
    # A recursive propagation change applies only to this already private mount
    # namespace. No host mount can receive any following bind remount.
    mount_call('/',MS_REC|MS_PRIVATE)
    assert namespace_identity()==ns
    assert_private_propagation(parse_mountinfo(Path('/proc/self/mountinfo').read_text()))
    for row,identity in zip(rows,identities):
        assert exact_metadata(row)==identity
        mount_call(row['destination'],REMOUNT_FLAGS)
    mounts=parse_mountinfo(Path('/proc/self/mountinfo').read_text())
    assert_private_propagation(mounts)
    after=file_mounts(rows,mounts,True)
    validate_remounts(before,after)
    assert [exact_metadata(row) for row in rows]==identities and namespace_identity()==ns
    execution=exec_child_bootstrap(scope,run,ns) if scope['profile']['unit'].endswith('worker-eof-dec12-v3.service') else None
    assert file_mounts(rows,parse_mountinfo(Path('/proc/self/mountinfo').read_text()),True)==after
    return dict(exec_child=execution,schema='foundation-264-114149276-private-bind-remount-v1',host_mount_namespace=scope['host_mount_namespace'],private_mount_namespace=ns,boot_id=scope['boot_id'],before=before,after=after,identities=identities,remount_flags=REMOUNT_FLAGS,root_propagation_private=True)


def drop_argv(fixture,scope_hash):
    assert re.fullmatch('[0-9a-f]{64}',scope_hash)
    return ['/usr/bin/setpriv','--reuid=1000','--regid=1000','--clear-groups','--bounding-set=-all','--inh-caps=-all','--ambient-caps=-all','--no-new-privs','--','/usr/bin/python3','-IB',str(fixture),'inside',scope_hash]


def validate_proof(proof,scope,scope_hash,invocation,pid,current_namespace):
    assert proof['schema']=='foundation-264-114149276-private-bind-remount-v1'
    assert proof['scope_sha256']==scope_hash and proof['invocation']==invocation and proof['pid']==pid
    assert proof['host_mount_namespace']==scope['host_mount_namespace']
    assert proof['private_mount_namespace']==current_namespace and proof['boot_id']==scope['boot_id']
    assert_private_namespace(proof['host_mount_namespace'],current_namespace,scope['boot_id'],proof['boot_id'])
    assert proof['remount_flags']==REMOUNT_FLAGS and proof['root_propagation_private'] is True
    rows=[*scope['profile']['readonly_bindings'],scope['profile']['worker_binding']]
    validate_bindings(rows,scope['profile']['run_root'])
    assert proof['identities']==[{k:r[k] for k in FIELD_NAMES} for r in rows]
    file_mounts(rows,proof['before'],False)
    file_mounts(rows,proof['after'],True)
    assert_private_propagation(proof['after'])
    validate_remounts(proof['before'],proof['after'])
    if scope['profile']['unit'].endswith('worker-eof-dec12-v3.service'):
        validate_exec_child(proof['exec_child'],scope['profile'],current_namespace)
    else:assert proof.get('exec_child') is None


EXEC_REMOUNT_FLAGS=MS_BIND|MS_REMOUNT|MS_NOSUID|MS_NODEV

def covering_mount(mounts,path):
    path=Path(path)
    candidates=[r for r in mounts if Path(r['target'])==path or Path(r['target']) in path.parents]
    assert candidates
    return max(candidates,key=lambda r:len(Path(r['target']).parts))

def directory_identity(path):
    path=Path(path);info=path.lstat()
    assert path.resolve()==path and stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode)
    return dict(device=info.st_dev,inode=info.st_ino,uid=info.st_uid,gid=info.st_gid,mode=stat.S_IMODE(info.st_mode))

def validate_exec_child(proof,profile,namespace):
    root=Path(profile['run_root']);child=root/'scratch/worker-execution-proof'
    assert profile['worker_execution_route']['probe_directory']==str(child)
    assert proof['schema']=='foundation-264-114149276-private-exec-child-v3'
    assert proof['namespace']==namespace and proof['path']==str(child)
    assert proof['bind_flags']==MS_BIND and proof['remount_flags']==EXEC_REMOUNT_FLAGS
    before,after=proof['before_identity'],proof['after_identity']
    assert before==after and (after['uid'],after['gid'],after['mode'])==(1000,1000,0o700)
    assert type(after['inode']) is int and after['inode']>0
    parent=proof['parent_before'];post_parent=proof['parent_after'];mount=proof['child_mount']
    assert parent==post_parent and parent['target']==str(root/'scratch')
    assert {'rw','noexec'}<=set(parent['flags']) and parent['filesystem']=='ext4'
    assert proof['prior_covering']==parent
    assert mount['target']==str(child) and mount['mount_id']!=parent['mount_id']
    assert mount['parent_id']==parent['mount_id'] and mount['filesystem']=='ext4'
    assert mount['device']==parent['device']==f"{os.major(after['device'])}:{os.minor(after['device'])}"
    assert {'rw','nosuid','nodev'}<=set(mount['flags']) and not {'ro','noexec'}&set(mount['flags'])
    assert proof['child_previously_unmounted'] is True and proof['empty_before'] is True
    assert_private_propagation([mount,parent])

def exec_child_bootstrap(scope,run,namespace):
    assert namespace_identity()==namespace
    assert_private_namespace(scope['host_mount_namespace'],namespace,scope['boot_id'],Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    profile=scope['profile'];child=Path(run)/'scratch/worker-execution-proof';parent=child.parent
    assert profile['worker_execution_route']['probe_directory']==str(child)
    before=directory_identity(child);assert (before['uid'],before['gid'],before['mode'])==(1000,1000,0o700)
    assert not list(child.iterdir())
    mounts=parse_mountinfo(Path('/proc/self/mountinfo').read_text())
    assert_private_propagation(mounts)
    assert not any(row['target']==str(child) for row in mounts),'unexpected preexisting exec child mount'
    old=covering_mount(mounts,child);assert old['target']==str(parent) and {'rw','noexec'}<=set(old['flags'])
    # Deliberately create a separate mount before clearing NOEXEC. This must not
    # remount the scratch parent or any source inode, even if systemd folds paths.
    mount_call(child,MS_BIND,source=child)
    mounted=parse_mountinfo(Path('/proc/self/mountinfo').read_text())
    matches=[row for row in mounted if row['target']==str(child)];assert len(matches)==1
    assert matches[0]['mount_id']!=old['mount_id'] and directory_identity(child)==before
    mount_call(child,EXEC_REMOUNT_FLAGS)
    after=parse_mountinfo(Path('/proc/self/mountinfo').read_text());assert_private_propagation(after)
    matches=[row for row in after if row['target']==str(child)];assert len(matches)==1
    parent_after=covering_mount(after,parent)
    proof=dict(schema='foundation-264-114149276-private-exec-child-v3',namespace=namespace,path=str(child),
        bind_flags=MS_BIND,remount_flags=EXEC_REMOUNT_FLAGS,before_identity=before,after_identity=directory_identity(child),
        parent_before=old,parent_after=parent_after,prior_covering=old,child_mount=matches[0],
        child_previously_unmounted=True,empty_before=True)
    validate_exec_child(proof,profile,namespace)
    assert namespace_identity()==namespace
    return proof
