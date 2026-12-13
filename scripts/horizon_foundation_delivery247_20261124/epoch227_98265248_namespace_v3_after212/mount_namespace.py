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
DESTINATIONS=('ledger/genesis.tar.bz2', 'ledger/snapshot-98217355-GMLRDt8rv3XhPHMeYmPq1d2pvHR3sKHz7MRfig37v9Wx.tar.zst', 'epoch-hashes.txt', 'ledger/compact-indexes/226/epoch-226-bafyreiaa2colf7plaec6jvs7jciicjlb7dsnlcbx54lmtmatupa36zqwoy-mainnet-slot-to-cid.index', 'ledger/compact-indexes/227/epoch-227-bafyreieendgdc5an6f6khgbkagbtvxmuzgrtthxiwatpytxivqadtph36q-mainnet-cid-to-offset-and-size.index', 'ledger/compact-indexes/227/epoch-227-bafyreieendgdc5an6f6khgbkagbtvxmuzgrtthxiwatpytxivqadtph36q-mainnet-slot-to-cid.index', 'predecessor-segment.json', 'ledger/historical-worker')
PATHS=('/var/lib/jetstreamer/horizon227-checkpoint-98095759-runtime-assets-v1/genesis.tar.bz2', '/home/ubuntu/.jetstreamer-private/epoch227-98217355-single-copy-bootstrap-intake-v1/snapshot-98217355-GMLRDt8rv3XhPHMeYmPq1d2pvHR3sKHz7MRfig37v9Wx.tar.zst', '/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-runtime-inputs-v1/epoch-hashes.txt', '/home/ubuntu/.jetstreamer-private/bounded-resource-227-v1625-d01adb19-selection-v2/ledger/compact-indexes/226/epoch-226-bafyreiaa2colf7plaec6jvs7jciicjlb7dsnlcbx54lmtmatupa36zqwoy-mainnet-slot-to-cid.index', '/home/ubuntu/.jetstreamer-private/bounded-resource-227-v1625-d01adb19-selection-v2/ledger/compact-indexes/227/epoch-227-bafyreieendgdc5an6f6khgbkagbtvxmuzgrtthxiwatpytxivqadtph36q-mainnet-cid-to-offset-and-size.index', '/home/ubuntu/.jetstreamer-private/bounded-resource-227-v1625-d01adb19-selection-v2/ledger/compact-indexes/227/epoch-227-bafyreieendgdc5an6f6khgbkagbtvxmuzgrtthxiwatpytxivqadtph36q-mainnet-slot-to-cid.index', '/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-runtime-inputs-v1/predecessor-segment.json', '/var/lib/jetstreamer/horizon227-98265248-retained-workerless-dec13-v1/worker')
KINDS=('genesis', 'bootstrap', 'checkpoint_names', 'index', 'index', 'index', 'predecessor_manifest', 'historical_worker')
# Five immutable stamps match the earlier namespace. The three retained index
# files were 0600 owned by 1000. They must be immutable inside this namespace.
CUSTODY=((0,0,0o444),(0,1000,0o440),None,(1000,1000,0o600),(1000,1000,0o600),(1000,1000,0o600),None,(0,0,0o555))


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
    assert str(run)=='/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v3-worker-eof'
    assert len(rows)==8 and tuple(r['kind'] for r in rows)==KINDS
    assert tuple(r['path'] for r in rows)==PATHS
    for row,expected in zip(rows,CUSTODY,strict=True):
        observed=(row['uid'],row['gid'],row['mode'])
        if expected is None:
            assert row['kind'] in ('checkpoint_names','predecessor_manifest')
            assert observed in ((0,0,0o444),(0,1000,0o440))
        else:
            assert observed==expected
    assert len({(r['device'],r['inode']) for r in rows})==8
    assert [r['destination'] for r in rows]==[str(Path(run)/p) for p in DESTINATIONS]
    assert len({r['path'] for r in rows})==8
    for r in rows:
        assert Path(r['path']).is_absolute() and '..' not in Path(r['path']).parts
        assert r['path']!=r['destination'] and not Path(r['path']).is_relative_to(run)
        assert all(type(r[k]) is int for k in FIELD_NAMES)
        assert all(r[k]>0 for k in ('device','inode','size'))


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


def mount_call(target,flags):
    libc=ctypes.CDLL(None,use_errno=True)
    fn=libc.mount
    fn.argtypes=(ctypes.c_char_p,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_ulong,ctypes.c_void_p)
    fn.restype=ctypes.c_int
    if fn(None,os.fsencode(target),None,flags,None):
        error=ctypes.get_errno()
        raise OSError(error,os.strerror(error),target)



def private_root(host,boot):
    """Make propagation private only after proving this is not PID 1's namespace."""
    assert_bootstrap_credentials(parse_status(Path('/proc/self/status').read_text()))
    ns=namespace_identity()
    assert_private_namespace(host,ns,boot,Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    assert namespace_identity('/proc/1/ns/mnt')==host
    mount_call('/',MS_REC|MS_PRIVATE)
    assert namespace_identity()==ns
    table=parse_mountinfo(Path('/proc/self/mountinfo').read_text())
    assert_private_propagation(table)
    return dict(schema='foundation-227-private-root-propagation-v1',host_mount_namespace=host,
                private_mount_namespace=ns,boot_id=boot,root_flags=MS_REC|MS_PRIVATE,
                root_propagation_private=True,mounts=table)


def validate_private_root(proof,ns):
    assert proof['schema']=='foundation-227-private-root-propagation-v1'
    assert_private_namespace(proof['host_mount_namespace'],ns,proof['boot_id'],proof['boot_id'])
    assert proof['private_mount_namespace']==ns and proof['root_flags']==MS_REC|MS_PRIVATE
    assert proof['root_propagation_private'] is True
    assert proof['mounts'] and any(r['target']=='/' for r in proof['mounts'])
    assert_private_propagation(proof['mounts'])
    return True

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
    return dict(schema='foundation-227-98265248-private-bind-remount-v1',host_mount_namespace=scope['host_mount_namespace'],private_mount_namespace=ns,boot_id=scope['boot_id'],before=before,after=after,identities=identities,remount_flags=REMOUNT_FLAGS,root_propagation_private=True)


def drop_argv(fixture,scope_hash):
    assert re.fullmatch('[0-9a-f]{64}',scope_hash)
    return ['/usr/bin/setpriv','--reuid=1000','--regid=1000','--clear-groups','--bounding-set=-all','--inh-caps=-all','--ambient-caps=-all','--no-new-privs','--','/usr/bin/python3','-IB',str(fixture),'inside',scope_hash]


def validate_proof(proof,scope,scope_hash,invocation,pid,current_namespace):
    assert proof['schema']=='foundation-227-98265248-private-bind-remount-v1'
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
