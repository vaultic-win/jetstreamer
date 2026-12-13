"""Root-authenticated readable copy of a private guard sample.

The guard directory remains root-only. Only create() mutates new fixture
metadata; all validators are inert. Original and copy identities are rechecked
by the root controller after the producer has drained.
"""
import hashlib,json,os,re,stat
from pathlib import Path
FIELDS=('device','inode','size','mtime_ns','ctime_ns','uid','gid','mode')
def identity(p):
    p=Path(p);s=p.lstat()
    assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size<=1<<20
    return dict(device=s.st_dev,inode=s.st_ino,size=s.st_size,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns,uid=s.st_uid,gid=s.st_gid,mode=stat.S_IMODE(s.st_mode))
def stable_bytes(p):
    before=identity(p);raw=Path(p).read_bytes();assert identity(p)==before
    return raw,before
def reference(p,raw):return dict(path=str(p),sha256=hashlib.sha256(raw).hexdigest())
def directory(p,mode,uid,gid):
    p=Path(p);s=p.lstat();assert p.resolve()==p and stat.S_ISDIR(s.st_mode)
    assert (s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode))==(uid,gid,mode)
def validate_sample(sample,ready,unit,plan_ref,guard_ref):
    assert unit=='horizon-qualify-227-98265248-retained-worker-eof-dec13-v5.service'
    assert sample['schema']=='jetstreamer-horizon-standalone-guard-sample-v1'
    assert sample['producer_invocation_id']==sample['producer']['invocation_id']==ready['invocation']
    assert sample['producer']['pid']==ready['pid'] and sample['producer']['cgroup']=='/system.slice/'+unit
    assert sample['plan']==plan_ref['path'] and sample['plan_sha256']==plan_ref['sha256'] and sample['guard_sha256']==guard_ref['sha256']
    assert sample['producer_stop_enabled'] is True and sample['trip_reason'] is None and sample['workers']==[]
    assert sample['root_physical_observation']['exceeds_budget'] is False
    assert sample['root_physical_observation_error'] is sample['worker_observation_error'] is None
    assert sample['r2_mutations'] is sample['remote_mutations'] is sample['scratch_deleted'] is False
    assert re.fullmatch('[a-f0-9]{32}',sample['guard_invocation_id']) and int(sample['guard_invocation_id'],16)
    assert re.fullmatch('[a-f0-9]{32}',ready['invocation']) and int(ready['invocation'],16)
    assert sample['guard_invocation_id']!=ready['invocation']
    assert type(sample['recorded_unix_seconds']) is int and sample['recorded_unix_seconds']>0
def copy_bytes(original,destination):
    """Small metadata I/O core, also exercised in an isolated offline UID test."""
    assert os.geteuid()==0
    raw,before=stable_bytes(original);assert (before['uid'],before['gid'],before['mode'])==(0,0,0o600)
    fd=os.open(original,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        s=os.fstat(fd);assert (s.st_dev,s.st_ino,s.st_size)==(before['device'],before['inode'],before['size'])
        os.fchmod(fd,0o400);os.fsync(fd)
    finally:os.close(fd)
    after_raw,after=stable_bytes(original);assert after_raw==raw
    assert all(before[k]==after[k] for k in FIELDS if k not in ('mode','ctime_ns')) and after['mode']==0o400
    directory(Path(original).parent,0o700,0,0)
    directory(Path(destination).parent,0o2750,0,1000)
    fd=os.open(destination,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o440)
    try:
        os.fchown(fd,0,1000);os.fchmod(fd,0o440)
        view=memoryview(raw)
        while view:
            n=os.write(fd,view);assert n>0;view=view[n:]
        os.fsync(fd)
    finally:os.close(fd)
    parent=os.open(Path(destination).parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(parent)
    finally:os.close(parent)
    copied,meta=stable_bytes(destination);assert copied==raw and identity(original)==after
    assert (meta['uid'],meta['gid'],meta['mode'])==(0,1000,0o440)
    assert (meta['device'],meta['inode'])!=(after['device'],after['inode'])
    return dict(original=reference(original,raw),original_identity=after,original_before_freeze=before,readable=reference(destination,raw),readable_identity=meta)
def validate_transport(proof,kit,ready,scope_sha):
    assert kit==Path('/var/lib/jetstreamer/horizon227-98265248-retained-worker-eof-dec13-v5')
    assert proof['schema']=='foundation-227-98265248-readable-guard-proof-v1'
    assert proof['scope_sha256']==ready['scope_sha256']==scope_sha and proof['producer_invocation']==ready['invocation'] and proof['producer_pid']==ready['pid']
    original=Path(proof['original']['path']);assert original.parent==kit/'guard' and re.fullmatch('sample-[a-f0-9]{32}\\.json',original.name)
    assert proof['readable']['path']==str(kit/'guard-proof-readable/sample.json')
    assert proof['original']['sha256']==proof['readable']['sha256'] and re.fullmatch('[a-f0-9]{64}',proof['original']['sha256'])
    old,new,copy=proof['original_before_freeze'],proof['original_identity'],proof['readable_identity']
    assert (old['uid'],old['gid'],old['mode'])==(0,0,0o600)
    assert (new['uid'],new['gid'],new['mode'])==(0,0,0o400)
    assert all(old[k]==new[k] for k in FIELDS if k not in ('mode','ctime_ns'))
    assert (copy['uid'],copy['gid'],copy['mode'])==(0,1000,0o440) and copy['size']==new['size']
    assert (copy['device'],copy['inode'])!=(new['device'],new['inode'])
    assert proof['original_directory_unchanged'] is True and proof['publication_authorized'] is False
def create(original,kit,ready,scope_sha,unit,plan_ref,guard_ref):
    assert kit==Path('/var/lib/jetstreamer/horizon227-98265248-retained-worker-eof-dec13-v5')
    assert Path(original).parent==kit/'guard'
    raw,_=stable_bytes(original);sample=json.loads(raw);validate_sample(sample,ready,unit,plan_ref,guard_ref)
    assert original.name=='sample-'+sample['guard_invocation_id']+'.json'
    data=copy_bytes(original,kit/'guard-proof-readable/sample.json')
    proof=dict(data,schema='foundation-227-98265248-readable-guard-proof-v1',scope_sha256=scope_sha,producer_invocation=ready['invocation'],producer_pid=ready['pid'],original_directory_unchanged=True,publication_authorized=False)
    validate_transport(proof,kit,ready,scope_sha);return proof
def readable(proof,kit,ready,scope_sha,unit,plan_ref,guard_ref):
    validate_transport(proof,kit,ready,scope_sha)
    directory(kit/'guard-proof-readable',0o2750,0,1000)
    raw,meta=stable_bytes(proof['readable']['path'])
    assert meta==proof['readable_identity'] and reference(proof['readable']['path'],raw)==proof['readable']
    sample=json.loads(raw);validate_sample(sample,ready,unit,plan_ref,guard_ref);return sample
def recheck(proof,kit,ready,scope_sha,unit,plan_ref,guard_ref):
    assert os.geteuid()==0
    sample=readable(proof,kit,ready,scope_sha,unit,plan_ref,guard_ref)
    directory(kit/'guard',0o700,0,0)
    raw,meta=stable_bytes(proof['original']['path'])
    assert meta==proof['original_identity'] and reference(proof['original']['path'],raw)==proof['original']
    assert json.loads(raw)==sample
    return True
