"""Guarded copied-worker execution proof; sends no protocol frame or replay request."""
from pathlib import Path
import hashlib
import os
import stat
import subprocess
import time

WORKER_SHA='3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a'
PARENT_REVISION='33f58b33da722f31a93f22c752c714f33641bae3'
MAX_BYTES=32<<20
MAX_SECONDS=5
FIELDS=('device','inode','size','ctime_ns','mtime_ns','uid','gid','mode')


def identity(path):
    p=Path(path);m=p.lstat()
    assert p.resolve()==p and stat.S_ISREG(m.st_mode) and m.st_nlink==1
    return dict(device=m.st_dev,inode=m.st_ino,size=m.st_size,ctime_ns=m.st_ctime_ns,mtime_ns=m.st_mtime_ns,uid=m.st_uid,gid=m.st_gid,mode=stat.S_IMODE(m.st_mode))


def policy(profile):
    assert profile['unit']=='horizon-qualify-212-91692166-worker-eof-joint-dec13-v2.service'
    assert profile['run_root']=='/home/ubuntu/.jetstreamer-private/qualification-212-91692166-retained-v2'
    assert profile['replay_admitted'] is profile['publication_authorized'] is False
    source=profile['worker_binding'];route=profile['worker_execution_route']
    assert source['kind']=='worker' and source['sha256']==WORKER_SHA and source['uid']==0 and (source['gid'],source['mode']) in ((0,0o555),(1000,0o550),(1000,0o555))
    assert source['size']==8960000 and profile['worker']['sha256']==WORKER_SHA
    assert profile['parent']['revision']==PARENT_REVISION
    assert profile['parent']['historical_sha256']=='b703a57f4e7590065e8e7693290a747d73ee5b0ca52b420f7884e8d844eebaa6'
    assert profile['execution_directory']==str(Path(profile['run_root'])/'scratch/worker-execution-proof')
    assert source['path']==source['destination']==profile['worker']['path']==profile['parent']['worker']['path']
    assert source==profile['file_bindings'][-1]
    assert {k:source[k] for k in FIELDS}==profile['worker_source_identity']
    assert route==dict(method='hash-copy-then-exec',parent_revision=PARENT_REVISION,probe_directory=profile['execution_directory'],probe_protocol_frames=0,probe_maximum_seconds=MAX_SECONDS,probe_maximum_copy_bytes=MAX_BYTES,source_mount_noexec=True,runtime_copy_mode=source['mode']&~0o222)
    return source,route


def covering(mounts,path):
    p=Path(path)
    matches=[m for m in mounts if p==Path(m['target']) or Path(m['target']) in p.parents]
    assert matches
    return max(matches,key=lambda m:len(Path(m['target']).parts))


def copied_file(source,destination):
    expected={k:source[k] for k in FIELDS}
    assert identity(source['destination'])==expected
    fd=os.open(source['destination'],os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        before=os.fstat(fd)
        assert (before.st_dev,before.st_ino,before.st_size)==(source['device'],source['inode'],source['size'])
        digest=hashlib.sha256();remaining=source['size']
        target=os.open(destination,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        try:
            while remaining:
                data=os.read(fd,min(remaining,128<<10));assert data
                digest.update(data);remaining-=len(data)
                view=memoryview(data)
                while view:view=view[os.write(target,view):]
            assert not os.read(fd,1) and digest.hexdigest()==source['sha256']==WORKER_SHA
            assert identity(source['destination'])==expected
            os.fchmod(target,source['mode']&~0o222);os.fsync(target)
        finally:os.close(target)
    finally:os.close(fd)
    directory=os.open(Path(destination).parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(directory)
    finally:os.close(directory)
    copied=identity(destination)
    with Path(destination).open('rb') as stream:
        assert hashlib.file_digest(stream,'sha256').hexdigest()==digest.hexdigest()
    assert identity(destination)==copied
    assert copied['uid']==copied['gid']==1000 and copied['mode']==(source['mode']&~0o222) and copied['size']==source['size']
    assert (copied['device'],copied['inode'])!=(source['device'],source['inode'])
    return dict(path=str(destination),sha256=digest.hexdigest(),identity=copied)


def validate_receipt(proof,profile,plan_sha,invocation,pid):
    source,route=policy(profile)
    assert proof['schema']=='foundation-212-91692166-guarded-worker-copy-exec-v1'
    assert proof['unit']==profile['unit'] and proof['producer_invocation']==invocation and proof['producer_pid']==pid
    assert proof['runner_plan_sha256']==plan_sha and proof['worker_execution_route']==route
    assert proof['source_binding']==source and proof['source_mount_flags']==['ro','nosuid','nodev','noexec']
    copy=proof['copy'];meta=copy['identity']
    assert copy['path']==str(Path(route['probe_directory'])/'bound-worker/historical-worker')
    assert copy['sha256']==WORKER_SHA and meta['size']==source['size'] and meta['mode']==(source['mode']&~0o222)
    assert meta['uid']==meta['gid']==1000 and (meta['device'],meta['inode'])!=(source['device'],source['inode'])
    assert set(meta)==set(FIELDS) and all(type(meta[k]) is int for k in FIELDS)
    assert all(meta[k]>0 for k in ('inode','ctime_ns','mtime_ns')) and meta['device']==66305
    assert proof['child_executable_identity']==meta
    assert type(proof['child_pid']) is int and proof['child_pid']>0 and proof['child_pid']!=pid
    assert type(proof['child_start_ticks']) is int and proof['child_start_ticks']>0
    assert proof['child_parent_pid']==pid and proof['child_cgroup']==f'0::/system.slice/{profile["unit"]}'
    assert proof['child_mount_namespace']==proof['producer_mount_namespace']
    assert proof['child_capabilities']=={k:0 for k in ('CapInh','CapPrm','CapEff','CapBnd','CapAmb')}
    assert proof['child_uids']==proof['child_gids']==[1000]*4 and proof['child_groups']==[] and proof['child_no_new_privileges']==1
    mount=proof['copy_mount']
    assert mount['target']==str(Path(profile['run_root'])/'scratch') and mount['flags']==proof['copy_mount_flags']
    assert 'rw' in mount['super_flags'] and not {'ro','noexec'}&set(mount['super_flags'])
    assert mount['filesystem']=='ext4' and {'rw','nosuid','nodev'}<=set(mount['flags'])
    assert not {'ro','noexec'} & set(mount['flags']) and mount['mount_id']>0
    assert proof['stdin_bytes_sent']==0 and proof['initialize_request_sent'] is False and proof['replay_requested'] is False
    assert proof['returncode']==0 and proof['stdout_bytes']==proof['stderr_bytes']==0 and proof['child_reaped'] is True
    assert 0<=proof['elapsed_seconds']<=MAX_SECONDS and proof['guard_release']['sha256']
    assert proof['publication_authorized'] is False
    assert proof['parent_confirmation']==profile['parent']['confirmation'] and proof['source_candidate']==profile['parent']['source']


def artifact_fields(proof,meta,digest,streams):
    assert meta==proof['copy']['identity']==proof['child_executable_identity']
    assert digest==proof['copy']['sha256']==WORKER_SHA
    assert set(streams)=={'stdout','stderr'}
    for name,record in streams.items():
        assert record['size']==proof[name+'_bytes']==0
        assert record['uid']==record['gid']==1000 and record['mode']==0o600
        assert record['device']==meta['device']
    assert len({x['inode'] for x in [meta,*streams.values()]})==3


def verify_copy(root,proof):
    """Recheck the positive fixture's unprivileged copy after the service exits."""
    scratch=Path(root)/'scratch'
    folder=scratch/'worker-execution-proof'
    binary=folder/'bound-worker/historical-worker'
    assert proof['copy']['path']=='/home/ubuntu/.jetstreamer-private/qualification-212-91692166-retained-v2/scratch/worker-execution-proof/bound-worker/historical-worker'
    for directory,names in [(scratch,{'worker-execution-proof'}),
                            (folder,{'bound-worker','stdout','stderr'}),
                            (binary.parent,{'historical-worker'})]:
        info=directory.lstat()
        assert directory.resolve()==directory and stat.S_ISDIR(info.st_mode)
        assert (info.st_uid,info.st_gid,info.st_dev,stat.S_IMODE(info.st_mode))==(1000,1000,66305,0o700)
        assert {p.name for p in directory.iterdir()}==names
    meta=identity(binary)
    assert meta==proof['copy']['identity'] and meta['size']==8960000
    with os.fdopen(os.open(binary,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC),'rb') as stream:
        info=os.fstat(stream.fileno())
        assert (info.st_dev,info.st_ino,info.st_size)==(meta['device'],meta['inode'],meta['size'])
        observed=hashlib.file_digest(stream,'sha256').hexdigest()
    assert identity(binary)==meta
    streams={k:identity(folder/k) for k in ('stdout','stderr')}
    artifact_fields(proof,meta,observed,streams)
    return dict(identity=meta,sha256=observed,streams=streams)


def execute(profile,plan_sha,guard_release,mount_namespace):
    assert os.geteuid()==os.getegid()==1000 and __debug__
    source,route=policy(profile);start=time.monotonic()
    mount_namespace.assert_dropped_credentials(mount_namespace.parse_status(Path('/proc/self/status').read_text()))
    mount_namespace.exact_metadata(source)
    ns=mount_namespace.namespace_identity()
    mounts=mount_namespace.parse_mountinfo(Path('/proc/self/mountinfo').read_text())
    mount_namespace.file_mounts(profile['file_bindings'],mounts,True)
    directory=Path(route['probe_directory'])
    assert not directory.exists()
    directory.mkdir(mode=0o700)
    info=directory.lstat()
    assert directory.resolve()==directory and stat.S_ISDIR(info.st_mode)
    assert (info.st_uid,info.st_gid,stat.S_IMODE(info.st_mode))==(1000,1000,0o700)
    assert not list(directory.iterdir())
    (directory/'bound-worker').mkdir(mode=0o700)
    mount=covering(mounts,directory)
    assert mount['target']==str(Path(profile['run_root'])/'scratch') and mount['filesystem']=='ext4' and {'rw','nosuid','nodev'}<=set(mount['flags']) and not {'ro','noexec'} & set(mount['flags'])
    copied=copied_file(source,directory/'bound-worker/historical-worker')
    out_path=directory/'stdout';err_path=directory/'stderr';child=None
    with out_path.open('xb') as out,err_path.open('xb') as err:
        try:
            child=subprocess.Popen([copied['path']],stdin=subprocess.PIPE,stdout=out,stderr=err,close_fds=True)
            proc=Path('/proc')/str(child.pid)
            status=mount_namespace.parse_status((proc/'status').read_text())
            mount_namespace.assert_dropped_credentials(status)
            executable=(proc/'exe').stat();meta=copied['identity']
            assert (executable.st_dev,executable.st_ino,executable.st_size)==(meta['device'],meta['inode'],meta['size'])
            assert (proc/'cmdline').read_bytes()==os.fsencode(copied['path'])+b'\0'
            assert int(status['PPid'])==os.getpid() and (proc/'cgroup').read_text().strip()==f'0::/system.slice/{profile["unit"]}'
            assert mount_namespace.namespace_identity(proc/'ns/mnt')==ns
            child_pid=child.pid;child_ticks=int((proc/'stat').read_text().rsplit(') ',1)[1].split()[19])
            assert identity(copied['path'])==meta and identity(source['destination'])=={k:source[k] for k in FIELDS}
            assert int((proc/'stat').read_text().rsplit(') ',1)[1].split()[19])==child_ticks
            child.stdin.close();code=child.wait(timeout=max(0.01,MAX_SECONDS-(time.monotonic()-start)))
            assert code==0
        finally:
            if child is not None and child.poll() is None:child.kill();child.wait(timeout=2)
        out.flush();err.flush();os.fsync(out.fileno());os.fsync(err.fileno())
    assert identity(copied['path'])==copied['identity']
    assert mount_namespace.namespace_identity()==ns
    proof=dict(schema='foundation-212-91692166-guarded-worker-copy-exec-v1',parent_confirmation=profile['parent']['confirmation'],source_candidate=profile['parent']['source'],unit=profile['unit'],producer_invocation=os.environ['INVOCATION_ID'],producer_pid=os.getpid(),runner_plan_sha256=plan_sha,worker_execution_route=route,source_binding=source,source_mount_flags=['ro','nosuid','nodev','noexec'],copy=copied,child_executable_identity=copied['identity'],child_pid=child_pid,child_start_ticks=child_ticks,child_parent_pid=os.getpid(),child_cgroup=f'0::/system.slice/{profile["unit"]}',producer_mount_namespace=ns,child_mount_namespace=ns,child_capabilities={k:0 for k in mount_namespace.CAP_FIELDS},child_uids=[1000]*4,child_gids=[1000]*4,child_groups=[],child_no_new_privileges=1,copy_mount=mount,copy_mount_flags=mount['flags'],stdin_bytes_sent=0,initialize_request_sent=False,replay_requested=False,returncode=code,stdout_bytes=out_path.stat().st_size,stderr_bytes=err_path.stat().st_size,child_reaped=True,elapsed_seconds=time.monotonic()-start,guard_release=guard_release,publication_authorized=False)
    validate_receipt(proof,profile,plan_sha,os.environ['INVOCATION_ID'],os.getpid())
    return proof
