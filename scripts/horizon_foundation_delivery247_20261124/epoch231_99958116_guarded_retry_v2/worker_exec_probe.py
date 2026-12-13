"""Guarded copied-worker execution proof; sends no protocol frame or replay request."""
from pathlib import Path
import hashlib
import os
import stat
import subprocess
import time

WORKER_SHA='f6dff44a8b211a9f0e4e892e6c8b42d2be7c40be617e1773b56c134554fb8773'
PARENT_REVISION='4826f26fad5f61c30ce99925ff0ea6eaa35c0fab'
MAX_BYTES=32<<20
MAX_SECONDS=5
FIELDS=('device','inode','size','ctime_ns','mtime_ns','uid','gid','mode')


def identity(path):
    p=Path(path);m=p.lstat()
    assert p.resolve()==p and stat.S_ISREG(m.st_mode) and m.st_nlink==1
    return dict(device=m.st_dev,inode=m.st_ino,size=m.st_size,ctime_ns=m.st_ctime_ns,mtime_ns=m.st_mtime_ns,uid=m.st_uid,gid=m.st_gid,mode=stat.S_IMODE(m.st_mode))


def policy(profile):
    assert profile['unit']=='horizon-qualify-231-99958116-worker-eof-retry-dec13-v2.service'
    assert profile['run_root']=='/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99958116-retained-dec13-v2'
    assert profile['replay_admitted'] is profile['publication_authorized'] is False
    source=profile['worker_binding'];route=profile['worker_execution_route']
    assert source['kind']=='worker' and source['sha256']==WORKER_SHA and source['mode']==0o555 and source['uid']==0 and source['gid']==1000
    assert source['path']==source['destination']==profile['worker']['path']==profile['environment']['JETSTREAMER_HISTORICAL_WORKER_EPOCH231_CONTINUATION']
    assert source==profile['file_bindings'][-1]
    assert profile['execution_directory']==str(Path(profile['run_root'])/'scratch/worker-execution-proof')
    assert source['size']==8972784 and profile['worker']['sha256']==WORKER_SHA
    assert profile['parent']['revision']==PARENT_REVISION
    assert route==dict(method='hash-copy-then-exec',parent_revision=PARENT_REVISION,probe_directory=profile['execution_directory'],probe_protocol_frames=0,probe_maximum_seconds=MAX_SECONDS,probe_maximum_copy_bytes=MAX_BYTES,source_mount_noexec=True,runtime_copy_mode=0o555)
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
                while view:
                    count=os.write(target,view)
                    assert count>0
                    view=view[count:]
            assert not os.read(fd,1) and digest.hexdigest()==source['sha256']==WORKER_SHA
            assert identity(source['destination'])==expected
            os.fchmod(target,source['mode']&~0o222);os.fsync(target)
        finally:os.close(target)
    finally:os.close(fd)
    directory=os.open(Path(destination).parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(directory)
    finally:os.close(directory)
    copied=identity(destination)
    assert copied['uid']==copied['gid']==1000 and copied['mode']==0o555 and copied['size']==source['size']
    assert (copied['device'],copied['inode'])!=(source['device'],source['inode'])
    return dict(path=str(destination),sha256=digest.hexdigest(),identity=copied)


def validate_receipt(proof,profile,plan_sha,invocation,pid):
    source,route=policy(profile)
    assert proof['schema']=='foundation-231-99958116-guarded-worker-copy-exec-v1'
    assert proof['unit']==profile['unit'] and proof['producer_invocation']==invocation and proof['producer_pid']==pid
    assert proof['runner_plan_sha256']==plan_sha and proof['worker_execution_route']==route
    assert proof['source_binding']==source and proof['source_mount_flags']==['ro','nosuid','nodev','noexec']
    copy=proof['copy'];meta=copy['identity']
    assert copy['path']==str(Path(route['probe_directory'])/'bound-worker/historical-worker')
    assert copy['sha256']==proof['copy_readback_sha256']==WORKER_SHA and meta['size']==source['size'] and meta['mode']==0o555
    assert meta['uid']==meta['gid']==1000 and (meta['device'],meta['inode'])!=(source['device'],source['inode'])
    assert proof['child_executable_identity']==meta
    assert type(proof['child_pid']) is int and proof['child_pid']>0 and proof['child_pid']!=pid
    assert type(proof['child_start_ticks']) is int and proof['child_start_ticks']>0
    validate_attestation(proof['child_exec_attestation'],copy['path'],proof['child_start_ticks'])
    assert proof['child_parent_pid']==pid and proof['child_cgroup']==f'0::/system.slice/{profile["unit"]}'
    assert proof['child_mount_namespace']==proof['producer_mount_namespace']
    assert proof['child_capabilities']=={k:0 for k in ('CapInh','CapPrm','CapEff','CapBnd','CapAmb')}
    assert proof['child_uids']==proof['child_gids']==[1000]*4 and proof['child_groups']==[] and proof['child_no_new_privileges']==1
    mount=proof['copy_mount']
    assert mount['target']==str(Path(profile['run_root'])/'scratch') and mount['flags']==proof['copy_mount_flags']
    assert 'noswap' in mount['super_flags']
    assert 'rw' in mount['super_flags'] and not {'ro','noexec'}&set(mount['super_flags'])
    assert mount['filesystem']=='tmpfs' and {'rw','nosuid','nodev'}<=set(mount['flags'])
    assert mount['device']==f"{os.major(meta['device'])}:{os.minor(meta['device'])}"
    assert not {'ro','noexec'} & set(mount['flags']) and mount['mount_id']>0
    assert proof['stdin_bytes_sent']==0 and proof['initialize_request_sent'] is False and proof['replay_requested'] is False
    assert proof['returncode']==0 and proof['stdout_bytes']==proof['stderr_bytes']==0 and proof['child_reaped'] is True
    assert 0<=proof['elapsed_seconds']<=MAX_SECONDS and proof['guard_release']['sha256']
    assert proof['publication_authorized'] is False
    assert proof['parent_confirmation']==profile['parent']['confirmation'] and proof['source_candidate']==profile['parent']['source']



def await_exact_exec(sample, expected, deadline, clock=time.monotonic, pause=time.sleep):
    """Only an empty exec-transition argv can wait; foreign nonempty argv rejects."""
    empty=0;matched=[];ticks=None
    while clock()<deadline:
        observation=sample()
        assert observation['alive'] is True and observation['start_ticks']>0
        if ticks is None:ticks=observation['start_ticks']
        assert observation['start_ticks']==ticks, 'child identity changed during exec attestation'
        argv=observation['cmdline']
        assert argv in (b'',expected), 'foreign child argv bytes='+str(len(argv))+' sha256='+hashlib.sha256(argv).hexdigest()
        if argv:
            matched.append(dict(start_ticks=ticks,cmdline_bytes=len(argv),cmdline_sha256=hashlib.sha256(argv).hexdigest()))
            if len(matched)==2:
                return dict(schema='foundation-231-exact-child-exec-attestation-v1',empty_argv_observations=empty,matched_observations=matched,child_start_ticks=ticks)
        else:
            empty+=1;matched=[]
            assert empty<=256, 'child argv never initialized'
        pause(.005)
    raise TimeoutError('exact child exec attestation exceeded original EOF deadline')


def child_sample(child,proc,copied,profile,mount_namespace,namespace):
    assert child.poll() is None, 'worker exited before exact exec attestation'
    before=(proc/'stat').read_text().rsplit(') ',1)[1].split()
    assert before[0] not in ('Z','X')
    status=mount_namespace.parse_status((proc/'status').read_text())
    mount_namespace.assert_dropped_credentials(status)
    executable=(proc/'exe').stat();meta=copied['identity']
    assert (executable.st_dev,executable.st_ino,executable.st_size)==(meta['device'],meta['inode'],meta['size'])
    argv=(proc/'cmdline').read_bytes()
    assert int(status['PPid'])==os.getpid() and (proc/'cgroup').read_text().strip()==f'0::/system.slice/{profile["unit"]}'
    assert mount_namespace.namespace_identity(proc/'ns/mnt')==namespace
    after=(proc/'stat').read_text().rsplit(') ',1)[1].split()
    assert after[0] not in ('Z','X') and before[19]==after[19]
    assert child.poll() is None, 'worker exited during exact exec attestation'
    return dict(alive=True,start_ticks=int(after[19]),cmdline=argv)


def validate_attestation(proof,path,ticks):
    assert set(proof)=={'schema','empty_argv_observations','matched_observations','child_start_ticks'}
    assert proof['schema']=='foundation-231-exact-child-exec-attestation-v1'
    assert type(proof['empty_argv_observations']) is int and 0<=proof['empty_argv_observations']<=256
    assert type(proof['child_start_ticks']) is int and proof['child_start_ticks']==ticks>0
    expected=os.fsencode(path)+bytes([0])
    assert proof['matched_observations']==[dict(start_ticks=ticks,cmdline_bytes=len(expected),cmdline_sha256=hashlib.sha256(expected).hexdigest())]*2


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
    assert mount['target']==str(Path(profile['run_root'])/'scratch') and mount['filesystem']=='tmpfs' and {'rw','nosuid'}<=set(mount['flags']) and not {'ro','noexec'} & set(mount['flags'])
    copied=copied_file(source,directory/'bound-worker/historical-worker')
    out_path=directory/'stdout';err_path=directory/'stderr';child=None
    with out_path.open('xb') as out,err_path.open('xb') as err:
        try:
            child=subprocess.Popen([copied['path']],stdin=subprocess.PIPE,stdout=out,stderr=err,close_fds=True)
            proc=Path('/proc')/str(child.pid)
            attestation=await_exact_exec(lambda:child_sample(child,proc,copied,profile,mount_namespace,ns),os.fsencode(copied['path'])+bytes([0]),start+MAX_SECONDS)
            child_pid=child.pid;child_ticks=attestation['child_start_ticks']
            child.stdin.close();code=child.wait(timeout=max(0.01,MAX_SECONDS-(time.monotonic()-start)))
            assert code==0
        finally:
            if child is not None and child.poll() is None:child.kill();child.wait(timeout=2)
        out.flush();err.flush();os.fsync(out.fileno());os.fsync(err.fileno())
    proof=dict(schema='foundation-231-99958116-guarded-worker-copy-exec-v1',parent_confirmation=profile['parent']['confirmation'],source_candidate=profile['parent']['source'],unit=profile['unit'],producer_invocation=os.environ['INVOCATION_ID'],producer_pid=os.getpid(),runner_plan_sha256=plan_sha,worker_execution_route=route,source_binding=source,source_mount_flags=['ro','nosuid','nodev','noexec'],copy=copied,child_executable_identity=copied['identity'],child_pid=child_pid,child_start_ticks=child_ticks,child_exec_attestation=attestation,child_parent_pid=os.getpid(),child_cgroup=f'0::/system.slice/{profile["unit"]}',producer_mount_namespace=ns,child_mount_namespace=ns,child_capabilities={k:0 for k in mount_namespace.CAP_FIELDS},child_uids=[1000]*4,child_gids=[1000]*4,child_groups=[],child_no_new_privileges=1,copy_mount=mount,copy_mount_flags=mount['flags'],stdin_bytes_sent=0,initialize_request_sent=False,replay_requested=False,returncode=code,stdout_bytes=out_path.stat().st_size,stderr_bytes=err_path.stat().st_size,child_reaped=True,elapsed_seconds=time.monotonic()-start,guard_release=guard_release,publication_authorized=False)
    assert identity(copied['path'])==copied['identity']
    with Path(copied['path']).open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==WORKER_SHA
    assert identity(copied['path'])==copied['identity'] and mount_namespace.namespace_identity()==ns
    proof.update(copy_readback_sha256=WORKER_SHA,elapsed_seconds=time.monotonic()-start)
    validate_receipt(proof,profile,plan_sha,os.environ['INVOCATION_ID'],os.getpid())
    return proof
