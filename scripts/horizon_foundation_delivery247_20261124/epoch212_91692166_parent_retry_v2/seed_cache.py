"""Make an independent private Cargo image at the operator's chosen gap between cache writers."""
import ctypes
import datetime
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
M = runpy.run_path(str(HERE/'common.py'))
Q = runpy.run_path(str(HERE/'qualified_release.py'))
C = runpy.run_path(str(HERE/'custody.py'))
WRITER = runpy.run_path(str(HERE/'cache_writer.py'))
SCOPE = 'foundation212-91692166-cache-copy-v2.scope'

PRIOR_SCOPE = 'foundation212-91685157-cache-copy-v3.scope'


def previous_copy_drained(state, cgroup_present):
    assert state in [dict(ActiveState=s, ControlGroup='', Job='') for s in ('inactive','failed')],state
    assert cgroup_present is False


def check_previous_copy():
    state=M['props'](PRIOR_SCOPE,['ActiveState','ControlGroup','Job'])
    previous_copy_drained(state,(Path('/sys/fs/cgroup/system.slice')/PRIOR_SCOPE).exists())


def confirm_scope():
    assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+SCOPE
    cg=Path('/sys/fs/cgroup/system.slice')/SCOPE
    assert (cg/'memory.max').read_text().strip()==str(1<<30)
    assert (cg/'memory.swap.max').read_text().strip()=='0'


def original_evidence(d,products):
    image=M['SEED_IMAGE'];original=C['metadata'](image)
    evidence=original|dict(filesystem_uuid=M['SEED_UUID'])
    WRITER['image_fields'](evidence,d)
    C['no_consumers'](original)
    R=runpy.run_path(str(HERE/'cargo_readback.py'))
    with image.open('rb') as inp:
        stat=os.fstat(inp.fileno())
        assert (stat.st_dev,stat.st_ino)==(original['device'],original['inode'])
        rd=R['Readback'](inp.fileno())
        opts={'pass_fds':(inp.fileno(),)}
        uuid=subprocess.check_output(['blkid','-p','-s','UUID','-o','value',rd.image],text=True,**opts).strip()
        assert uuid==M['SEED_UUID']==d['image_filesystem_uuid']
        subprocess.run(['/usr/sbin/e2fsck','-fn',rd.image],check=True,timeout=90,
                       stdout=subprocess.PIPE,stderr=subprocess.STDOUT,**opts)
        summary=WRITER['readback'](products,rd)
    assert C['metadata'](image)==original
    C['no_consumers'](original)
    return evidence,summary


def seed(report, revision, links, acceptance):
    assert __debug__ and os.geteuid()==0
    confirm_scope()
    interrupted=M['retry_history']()
    check_previous_copy()
    scope_iid=M['active_scope'](SCOPE,M['COPY_SECONDS'])
    repo=HERE.parents[2];git=['git','-c','safe.directory='+str(repo),'-C',str(repo)]
    def g(*args):return subprocess.check_output([*git,*args]).strip()
    assert g('rev-parse','HEAD').decode()==revision and not g('status','--porcelain','--untracked-files=all')
    assert Q['origin']()==g('rev-parse','origin/account-updates').decode()
    g('merge-base','--is-ancestor',revision,'origin/account-updates')
    for path in HERE.iterdir():
        assert path.is_file() and subprocess.check_output([*git,'show','origin/account-updates:'+str(path.relative_to(repo))])==path.read_bytes()
    ref,bound,success=M['ref'],M['bound'],M['success']
    release_ref=links['release']
    controls=Q['current_sources'](repo,links,bound,ref,success)
    release=Q['candidate'](links,bound)
    deadline=Q['report'](report,links,bound)
    before=datetime.datetime.fromisoformat(deadline.replace('Z','+00:00')).timestamp()
    assert time.time()+360<before
    M['previous_parent']()
    wb=M['worker_binding'](acceptance)
    M['validator_sources'](wb['correction'],controls['checked_source'])
    d,products=WRITER['checked'](M['CACHE_DONOR'])
    protocol=runpy.run_path(str(HERE/'retained_protocol.py'))
    protocol['from_metadata'](M['CACHE_DONOR'],d,bound)
    assert Q['origin']()==controls['checked_source']
    folder=M['V']/('horizon262-foundation-roster-212-91692166-retry-v2-cache-copy-'+str(time.time_ns()))
    census_ref=json.loads(M['run'](release['roster']['path'],folder,'--active-census-ready-226'))
    census=bound(census_ref)
    original=M['SEED_IMAGE'];destination=M['IMAGE'];directory=destination.parent
    with M['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        check_previous_copy()
        assert M['retry_history']()==interrupted
        assert not directory.exists() and not directory.is_symlink()
        fitter=runpy.run_path(str(HERE/'fit.py'))
        fit=fitter['live'](census,M['V'],M['CPUS'],1<<30,M['IMAGE_BYTES']+(16<<20),links,report)
        assert time.time()+360<before
        os.sched_setaffinity(0,M['CPUS'])
        assert os.sched_getaffinity(0)==M['CPUS']
        proof,readback=original_evidence(d,products)
        staging=Path(tempfile.mkdtemp(prefix='.'+directory.name+'.staging-',dir=directory.parent))
        clone=staging/destination.name
        try:
            with clone.open('xb') as out:os.fchmod(out.fileno(),0o600)
            subprocess.run(['/usr/bin/cp','--sparse=always','--reflink=never','--',str(original),str(clone)],check=True,timeout=90)
            with clone.open('rb') as out:os.fsync(out.fileno())
            source_sha=ref(original)['sha256'];copy_sha=ref(clone)['sha256']
            assert source_sha==copy_sha and C['metadata'](original)|dict(filesystem_uuid=M['SEED_UUID'])==proof
            C['no_consumers'](proof)
            subprocess.run(['/usr/sbin/tune2fs','-U',M['IMAGE_UUID'],str(clone)],check=True,timeout=90)
            with clone.open('rb') as out:os.fsync(out.fileno())
            checked=subprocess.check_output(['/usr/sbin/e2fsck','-fn',str(clone)],stderr=subprocess.STDOUT,text=True,timeout=90)
            result_image=C['metadata'](clone)
            assert M['run']('blkid','-p','-s','UUID','-o','value',clone)==M['IMAGE_UUID']
            consumers=C['no_consumers'](result_image)
            C['no_consumers'](proof)
            assert C['metadata'](original)|dict(filesystem_uuid=M['SEED_UUID'])==proof
            assert C['metadata'](clone)==result_image
            result=dict(schema='foundation-212-91692166-private-cache-copy-v2',scope=SCOPE,scope_iid=scope_iid,
                interrupted_parent=interrupted,protocol_binding_sha256=protocol['BINDING_SHA'],
                cache_writer=ref(HERE/'cache_writer.py'),writer_custody=d['original_target_custody'],cache_readback=readback,
                donor=M['CACHE_DONOR'],donor_invocation=d['invocation'],
                parent_predecessor=M['LAST_PARENT'],qualified_controls=controls,correction=wb['correction'],
                compiler_donor=M['COMPILER_DONOR'],boot_id=d['boot_id'],original_image=proof,image=result_image|dict(path=str(destination),filesystem_uuid=M['IMAGE_UUID']),
                original_sha256=source_sha,clone_sha256_before_uuid_change=copy_sha,report=report,native_census=census_ref,release=release_ref,fit=fit,
                unmounted_filesystem_check=checked,consumer_check=consumers,replay_admitted=False,publication_authorized=False,
                seed_actor=ref(__file__),capture_actor=ref(HERE/'custody.py'),capture_common=ref(HERE/'common.py'))
            M['released_fields'](result,M['CACHE_DONOR'],d)
            assert M['active_scope'](SCOPE,M['COPY_SECONDS'])==scope_iid
            M['save'](staging/'custody.json',result)
            libc=ctypes.CDLL(None,use_errno=True)
            if libc.renameat2(-100,os.fsencode(staging),-100,os.fsencode(directory),1):
                err=ctypes.get_errno()
                raise OSError(err,os.strerror(err),directory)
            fd=os.open(directory.parent,os.O_DIRECTORY|os.O_RDONLY)
            try:os.fsync(fd)
            finally:os.close(fd)
            print(json.dumps(ref(directory/'custody.json')))
        finally:
            if staging.is_dir():
                (staging/'custody.json').unlink(missing_ok=True)
                clone.unlink(missing_ok=True)
                staging.rmdir()



if __name__=='__main__':
    if len(sys.argv)!=6:
        raise SystemExit('usage: seed_cache.py REPORT REPORT_SHA PARENT_COMMIT SOURCE_CLOSE_ACCEPTANCE ACCEPTANCE_SHA')
    seed(dict(path=sys.argv[1],sha256=sys.argv[2]),sys.argv[3],Q['LINKS'],dict(path=sys.argv[4],sha256=sys.argv[5]))
