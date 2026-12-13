"""Make an independent private Cargo image at the operator's chosen gap between cache writers."""
import ctypes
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
Q = M['Q']
WRITER = M['WRITER']
SCOPE = M['SCOPE']


def original_evidence(d,products,tools):
    C=tools['custody']
    image=M['SEED_IMAGE'];original=C['metadata'](image)
    evidence=original|dict(filesystem_uuid=M['SEED_UUID'])
    WRITER['image_fields'](evidence,d)
    C['no_consumers'](original)
    R=tools['cargo_readback']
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


def seed(report, revision, worker_ref, selection):
    assert __debug__ and os.geteuid()==0 and HERE==M['OPERATOR']/M['REL']
    tools=M['seed_tools']()
    C=tools['custody']
    scope_iid=M['active_scope'](SCOPE,M['COPY_SECONDS'])
    ref,bound=M['ref'],M['bound']
    tip=Q['origin']()
    sources=M['sources'](tip,revision)
    qualified,release=Q['controls'](tip,selection)
    deadline=Q['report'](report,qualified['accepted'],time.time())
    M['clock'](deadline,M['COPY_SECONDS'],time.time())
    recipe=json.loads(M['resource']('worker-recipe.json').read_bytes())
    worker=M['worker_binding'](worker_ref,recipe)
    d,products,prior,binding=M['lineage'](live=True)
    folder=M['V']/('horizon262-foundation-roster-229-99001853-cache-copy-'+str(time.time_ns()))
    census_ref=json.loads(M['run'](release['roster']['path'],folder,'--active-census-ready-226'))
    census=bound(census_ref)
    original=M['SEED_IMAGE'];destination=M['IMAGE'];directory=destination.parent
    with M['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert not directory.exists() and not directory.is_symlink()
        fitter=runpy.run_path(str(M['SUPPORT']/'fit.py'))
        fit=fitter['live'](census,M['V'],M['CPUS'],1<<30,M['IMAGE_BYTES']+(16<<20),report)
        M['clock'](deadline,M['COPY_SECONDS'],time.time())
        os.sched_setaffinity(0,M['CPUS'])
        assert os.sched_getaffinity(0)==M['CPUS']
        assert M['worker_binding'](worker_ref,recipe)==worker
        proof,readback=original_evidence(d,products,tools)
        assert WRITER['image_fields'](proof,d) and readback==WRITER['INVENTORY']
        staging=Path(tempfile.mkdtemp(prefix='.'+directory.name+'.staging-',dir=directory.parent))
        clone=staging/destination.name
        with clone.open('xb') as out:os.fchmod(out.fileno(),0o600)
        subprocess.run(['/usr/bin/cp','--sparse=always','--reflink=never','--',str(original),str(clone)],check=True,timeout=90)
        with clone.open('rb') as out:os.fsync(out.fileno())
        source_sha=ref(original)['sha256'];copy_sha=ref(clone)['sha256']
        assert source_sha==copy_sha and int(source_sha,16) and C['metadata'](original)|dict(filesystem_uuid=M['SEED_UUID'])==proof
        C['no_consumers'](proof)
        clone_before=C['metadata'](clone)
        assert clone_before['inode']!=proof['inode'] and clone_before['bytes']==proof['bytes']
        assert clone_before['device']==proof['device'] and clone_before['links']==1
        assert M['run']('blkid','-p','-s','UUID','-o','value',clone)==M['SEED_UUID']
        C['no_consumers'](clone_before)
        assert C['metadata'](clone)==clone_before
        subprocess.run(['/usr/sbin/tune2fs','-U',M['IMAGE_UUID'],str(clone)],check=True,timeout=90)
        with clone.open('rb') as out:os.fsync(out.fileno())
        checked=subprocess.check_output(['/usr/sbin/e2fsck','-fn',str(clone)],stderr=subprocess.STDOUT,text=True,timeout=90)
        result_image=C['metadata'](clone)
        assert result_image['bytes']==proof['bytes'] and result_image['inode']!=proof['inode']
        assert M['run']('blkid','-p','-s','UUID','-o','value',clone)==M['IMAGE_UUID']
        consumers=C['no_consumers'](result_image)
        C['no_consumers'](proof)
        assert C['metadata'](original)|dict(filesystem_uuid=M['SEED_UUID'])==proof
        assert C['metadata'](clone)==result_image and result_image['inode']==clone_before['inode']
        assert ref(original)['sha256']==source_sha
        C['no_consumers'](proof)
        assert C['metadata'](original)|dict(filesystem_uuid=M['SEED_UUID'])==proof
        result=dict(schema='foundation-229-99001853-retained-private-cache-copy-v1',scope=SCOPE,scope_iid=scope_iid,
            authority=M['CACHE_DONOR'],prior_copy=M['PRIOR_COPY'],seed_seal=ref(M['SEED_TOOLS']/'deployment-seal-receipt.json'),
            worker_binding=worker,operator_revision=revision,operator_sources=sources,qualified_controls=qualified,selected_pair=selection,
            protocol_binding_sha256=M['PROTOCOL_SHA'],
            cache_writer=ref(HERE/'cache_writer.py'),writer_custody=d['original_target_custody'],cache_readback=readback,
            donor=M['CACHE_DONOR'],donor_invocation=d['invocation'],
            compiler_donor=M['COMPILER_DONOR'],boot_id=d['boot_id'],original_image=proof,image=result_image|dict(path=str(destination),filesystem_uuid=M['IMAGE_UUID']),
            original_sha256=source_sha,clone_sha256_before_uuid_change=copy_sha,report=report,native_census=census_ref,release=qualified['release'],fit=fit,
            unmounted_filesystem_check=checked,consumer_check=consumers,replay_admitted=False,publication_authorized=False,
            seed_actor=ref(__file__),capture_actor=ref(M['SEED_TOOLS']/'custody.py'),capture_common=ref(HERE/'common.py'))
        M['recorded_copy'](result,d,prior)
        assert M['active_scope'](SCOPE,M['COPY_SECONDS'])==scope_iid
        assert os.sched_getaffinity(0)==M['CPUS']
        M['save'](staging/'custody.json',result)
        libc=ctypes.CDLL(None,use_errno=True)
        if libc.renameat2(-100,os.fsencode(staging),-100,os.fsencode(directory),1):
            err=ctypes.get_errno()
            raise OSError(err,os.strerror(err),directory)
        fd=os.open(directory.parent,os.O_DIRECTORY|os.O_RDONLY)
        try:os.fsync(fd)
        finally:os.close(fd)
        print(json.dumps(ref(directory/'custody.json')))

if __name__=='__main__':
    assert len(sys.argv)==5
    seed(dict(path=sys.argv[1],sha256=sys.argv[2]),sys.argv[3],
         dict(path=str(M['WORKER_KIT']/'worker-drain.json'),sha256=sys.argv[4]), M['selection'](sys.argv[5:]))
