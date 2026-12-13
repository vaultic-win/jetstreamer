"""Validate a single producer-private view of the new E227 host directory.

The original host directory is only opened with O_PATH. All reads and writes
of fixture data by the launcher address the distinct V2 backing directory.
"""
import ctypes
import os
from pathlib import Path
import runpy
import stat
import struct

HERE=Path(__file__).resolve().parent
H=runpy.run_path(str((HERE if (HERE/'history.py').is_file() else HERE.parent/'epoch227_98265248_guard_after253')/'history.py'))
M=runpy.run_path(str(HERE/'mount_namespace.py'))
VISIBLE=H['VISIBLE']
HOST=VISIBLE.with_name('qualification-227-v1625-retained-98265248-v3')
RUN=HOST.with_name(HOST.name+'-worker-eof')
KIT=H['V']/'horizon227-98265248-retained-workerless-dec13-v3'
EOF=H['V']/'horizon227-98265248-retained-worker-eof-dec13-v3'
DIRS=('','state','output')
STATE_INODE=81835249
FIELDS=('device','inode','birth')
MOUNT=('mount_id','unique_mount_id')


def backing_target(destination):
    """Only the four destination files under the compiled ledger use this translation."""
    dst=Path(destination)
    assert '..' not in dst.parts and str(dst)==str(destination)
    assert dst.is_relative_to(VISIBLE/'ledger') and dst!=VISIBLE/'ledger'
    return HOST/dst.relative_to(VISIBLE)


def _fd_pin(fd):
    s=os.fstat(fd)
    assert stat.S_ISDIR(s.st_mode)
    fields=dict(device=s.st_dev,inode=s.st_ino)
    statx=ctypes.CDLL(None,use_errno=True).statx
    statx.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_uint,ctypes.c_void_p)
    for mask,k in zip((0x1000,0x4000),MOUNT,strict=True):
        # Linux statx, AT_EMPTY_PATH against a pinned O_PATH directory descriptor.
        data=ctypes.create_string_buffer(256)
        if statx(fd,b'',0x1000,0x0fff|mask,data):
            err=ctypes.get_errno()
            raise OSError(err,os.strerror(err))
        assert struct.unpack_from('=I',data)[0]&(0x0900|mask)==0x0900|mask
        assert struct.unpack_from('=Q',data,32)[0]==s.st_ino
        birth=list(struct.unpack_from('=qI',data,80))
        assert birth[0]>0 and 0<=birth[1]<10**9 and fields.setdefault('birth',birth)==birth
        fields[k]=struct.unpack_from('=Q',data,144)[0]
        assert fields[k]>0
    return fields


def directories(base,proc=None):
    base=Path(base)
    assert base in (HOST,VISIBLE)
    if proc is None:
        assert base.resolve(strict=True)==base
    else:
        assert type(proc) is int and proc>1 and base==VISIBLE
        base=Path('/proc',str(proc),'root')/base.relative_to('/')
    flags=os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW
    fd=os.open(base,flags)
    try:
        result={'':_fd_pin(fd)}
        for key in DIRS[1:]:
            leaf=os.open(key,flags,dir_fd=fd)
            try:
                result[key]=_fd_pin(leaf)
            finally:
                os.close(leaf)
        return result
    finally:
        os.close(fd)


def same_mount(dirs):
    assert set(dirs)==set(DIRS)
    assert len({d['inode'] for d in dirs.values()})==3
    assert all(d['device']==H['ORIGINAL']['device'] for d in dirs.values())
    assert all(len({d[key] for d in dirs.values()})==1 for key in MOUNT)
    for pin in dirs.values():
        assert set(pin)==set(FIELDS+MOUNT)
        assert all(type(pin[k]) is int and pin[k]>0 for k in ('device','inode',*MOUNT))
        assert len(pin['birth'])==2 and all(type(v) is int for v in pin['birth'])
        assert pin['birth'][0]>0 and 0<=pin['birth'][1]<10**9


def original_fields(dirs):
    same_mount(dirs)
    for name,k in (('','ORIGINAL'),('output','OUTPUT')):
        assert H[k].items()<=dirs[name].items()
    assert dirs['state']['inode']==STATE_INODE
    return dirs


def check_original():
    return original_fields(directories(VISIBLE))


def covering(mounts,path):
    path=Path(path)
    valid=[row for row in mounts if path.is_relative_to(row['target'])]
    depth=max(len(Path(row['target']).parts) for row in valid)
    found,=[row for row in valid if len(Path(row['target']).parts)==depth]
    return found


def mount_source(row,target):
    assert row['filesystem']=='ext4'
    dev=H['ORIGINAL']['device']
    assert row['device']==f'{os.major(dev)}:{os.minor(dev)}'
    root=Path(row['root'])
    assert root.is_absolute() and '..' not in root.parts
    return root/target.relative_to(row['target'])


def baseline_fields(value):
    assert value['visible']==str(VISIBLE) and value['backing']==str(HOST)
    old=original_fields(value['original_host'])
    fresh=value['backing_host']
    same_mount(fresh)
    assert {v['inode'] for v in old.values()}.isdisjoint(v['inode'] for v in fresh.values())
    assert all(old[''][k]==fresh[''][k] for k in MOUNT)
    row=value['host_mount']
    assert row['mount_id']==fresh['']['mount_id'] and 'rw' in row['flags']
    assert mount_source(row,HOST)!=mount_source(row,VISIBLE)
    assert str(mount_source(row,HOST))==value['source']
    assert set(value['host_namespace'])=={'device','inode'}
    return value


def baseline():
    ns=M['namespace_identity']()
    assert ns==M['namespace_identity']('/proc/1/ns/mnt')
    mts=M['parse_mountinfo'](Path('/proc/self/mountinfo').read_text())
    assert not any(Path(v['target']).is_relative_to(p) for v in mts for p in (HOST,VISIBLE))
    row=covering(mts,HOST)
    assert row==covering(mts,VISIBLE)
    return baseline_fields(dict(visible=str(VISIBLE),backing=str(HOST),original_host=check_original(),
        backing_host=directories(HOST),source=str(mount_source(row,HOST)),
        host_mount=row,host_namespace=ns))


def compare(anchor,dirs,ns,mounts):
    """Cross-check descriptors, superblock source and the producer's private mount table."""
    baseline_fields(anchor)
    assert set(ns)==set(anchor['host_namespace']) and ns!=anchor['host_namespace']
    assert all(type(v) is int and v>0 for v in ns.values())
    fresh=anchor['backing_host']
    same_mount(dirs)
    for name in DIRS:
        assert all(dirs[name][k]==fresh[name][k] for k in FIELDS)
        assert all(dirs[name][k]!=fresh[name][k] for k in MOUNT)
    alias,=[v for v in mounts if v['target']==str(VISIBLE)]
    assert alias['mount_id']==dirs['']['mount_id']
    assert alias['root']==anchor['source'] and mount_source(alias,VISIBLE)==Path(anchor['source'])
    assert alias['source']==anchor['host_mount']['source']
    assert {'rw','noexec'}<=set(alias['flags']) and 'ro' not in alias['flags']
    assert not any(v.startswith(('shared:','master:','propagate_from:')) for v in alias['optional'])
    assert all(covering(mounts,VISIBLE/sub)==alias for sub in DIRS)
    readonly=covering(mounts,HOST)
    assert 'ro' in readonly['flags'] and 'rw' not in readonly['flags']
    assert mount_source(readonly,HOST)==Path(anchor['source'])
    assert readonly['source']==alias['source']
    for row in mounts:
        if row==alias:
            continue
        if Path(row['target']).is_relative_to(HOST) or (
                row['device']==alias['device'] and Path(row['root']).is_relative_to(anchor['source'])):
            assert 'ro' in row['flags'] and 'rw' not in row['flags']
    return dict(visible_descriptors=dirs,mount_namespace=ns,alias=alias,readonly_backing=readonly)


def observe(anchor,proc=None):
    process=Path('/proc',str(proc) if proc else 'self')
    ns=M['namespace_identity'](process/'ns/mnt')
    table=M['parse_mountinfo']((process/'mountinfo').read_text())
    M['assert_private_propagation'](table)
    proof=compare(anchor,directories(VISIBLE,proc),ns,table)
    assert ns==M['namespace_identity'](process/'ns/mnt')
    return proof


def replay(anchor,proof):
    """Recheck the two retained rows after the transient namespace has drained."""
    assert proof==compare(anchor,proof['visible_descriptors'],proof['mount_namespace'],
                          [proof['alias'],proof['readonly_backing']])
    return True


def retain(path,target,before):
    """Preserve only this fixture's new V2 directory by no-replace rename."""
    assert (path,target) in ((HOST,KIT/'consumed-fixture-root'),(RUN,EOF/'consumed-fixture-root'))
    assert path.resolve(strict=True)==path and target.parent.resolve(strict=True)==target.parent
    assert not os.path.lexists(target) and os.path.samestat(path.stat(),before)
    prior=check_original()
    libc=ctypes.CDLL(None,use_errno=True)
    if libc.renameat2(-100,os.fsencode(path),-100,os.fsencode(target),1):
        err=ctypes.get_errno()
        raise OSError(err,os.strerror(err),str(path))
    for root in (path.parent,target.parent):
        fd=os.open(root,os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    assert os.path.samestat(before,target.stat()) and not os.path.lexists(path)
    assert check_original()==prior


def held_fields(expected,proof):
    keys=('device','inode','size','mtime_ns','ctime_ns')
    assert len(expected)==len(proof)==7
    assert len({(r['device'],r['inode']) for r in expected})==7
    assert len({r['mount']['mount_id'] for r in proof})==7
    for row,item in zip(expected,proof,strict=True):
        assert item['identity']=={k:row[k] for k in keys}
        mount=item['mount']
        assert mount['target']==row['destination']
        assert mount['device']==f"{os.major(row['device'])}:{os.minor(row['device'])}"
        assert {'ro','noexec'}<=set(mount['flags']) and 'rw' not in mount['flags']
    return True


def observe_held(rows,proc):
    assert type(proc) is int and proc>1
    process=Path('/proc',str(proc))
    ns=M['namespace_identity'](process/'ns/mnt')
    table=M['parse_mountinfo']((process/'mountinfo').read_text())
    M['assert_private_propagation'](table)
    proof=[]
    for row in rows:
        dst=Path(row['destination'])
        mt=covering(table,dst)
        fd=os.open(process/'root'/dst.relative_to('/'),os.O_PATH|os.O_CLOEXEC|os.O_NOFOLLOW)
        try:
            st=os.fstat(fd)
            assert stat.S_ISREG(st.st_mode) and st.st_nlink==1
            info=Path('/proc/self/fdinfo',str(fd)).read_text().splitlines()
            mid,=[int(line.split()[1]) for line in info if line.startswith('mnt_id:')]
            assert mid==mt['mount_id']
            proof.append(dict(mount=mt,identity=dict(device=st.st_dev,inode=st.st_ino,
                size=st.st_size,mtime_ns=st.st_mtime_ns,ctime_ns=st.st_ctime_ns)))
        finally:
            os.close(fd)
    assert ns==M['namespace_identity'](process/'ns/mnt') and held_fields(rows,proof)
    return proof
