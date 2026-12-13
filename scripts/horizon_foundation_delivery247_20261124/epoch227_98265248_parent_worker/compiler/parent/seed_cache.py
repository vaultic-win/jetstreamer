"""Make an independent private Cargo image at the operator's chosen gap between cache writers."""
import ctypes
import datetime
import fcntl
import json
import os
import re
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
M = runpy.run_path(str(HERE/'common.py'))
H = runpy.run_path(str(HERE.parent/'history.py'))
Q = H['Q']
C = runpy.run_path(str(HERE/'custody.py'))
SCOPE = M['COPY_SCOPE']


def scope_fields(unit,affinity,pinned):
    assert unit['ActiveState']=='active' and unit['ControlGroup']=='/system.slice/'+SCOPE
    assert not unit.get('AllowedCPUs')
    assert int(unit['MemoryMax'])==1<<30 and unit['MemorySwapMax']=='0'
    assert unit['RuntimeMaxUSec'] in ('5min','300s','5min 0s')
    iid=unit['InvocationID']
    assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    # A pinned caller is itself a contested owner in the accepted full fit.
    # Enter with the entire host mask, then pin this process and its children.
    if pinned:
        assert affinity==M['CPUS']
    else:
        assert len(affinity)==os.cpu_count() and M['CPUS']<=affinity
    return iid


def confirm_scope(pinned=False):
    assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+SCOPE
    cg=Path('/sys/fs/cgroup/system.slice')/SCOPE
    assert (cg/'memory.max').read_text().strip()==str(1<<30)
    assert (cg/'memory.swap.max').read_text().strip()=='0'
    unit=M['props'](SCOPE,['ActiveState','InvocationID','ControlGroup','RuntimeMaxUSec','AllowedCPUs','MemoryMax','MemorySwapMax'])
    return scope_fields(unit,os.sched_getaffinity(0),pinned)


def original_evidence(d):
    image=M['SEED_IMAGE'];original=C['metadata'](image)
    assert (original['device'],original['inode'],original['bytes'],original['mode'],original['uid'],original['gid'],original['links'])==(66305,6275088,M['IMAGE_BYTES'],0o100600,0,0,1)
    assert original['allocated_bytes']==d['target_image_postexit_allocated_bytes']==5576830976
    C['no_consumers'](original)
    uuid=M['run']('blkid','-p','-s','UUID','-o','value',image)
    assert uuid==M['SEED_UUID']==d['image_filesystem_uuid']
    # Confirm the last owner's actual release/test streams and Cargo products inside this image.
    R=runpy.run_path(str(HERE/'cargo_readback.py'));build=M['bound'](d['build'])
    subprocess.run(['/usr/sbin/e2fsck','-fn',str(image)],check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
    with image.open('rb') as inp:
        assert C['is_image_stat'](os.fstat(inp.fileno()),original)
        rd=R['Readback'](inp.fileno())
        proof=R['artifact_readback'](build,rd,d['invocation'],previous=True)
        assert proof==d['cargo_artifact_readback'] and proof['unique_final_paths']==1981
        assert rd.sha(Path('sealed-native/librocksdb.a'))==M['C']['TEMPLATE']['static_rocksdb']['sha256']
        for item in build['artifacts'].values():
            assert rd.sha(Path(item['cargo_stream_image_path']))==item['cargo_stream_sha256']
        assert rd.sha(Path('target/release/jetstreamer-node'))==d['parent']['sha256']
        assert rd.sha(Path(build['test_harness']['image_relative_path']))==build['test_harness']['sha256']
    assert C['metadata'](image)==original
    C['no_consumers'](original)
    return original|dict(filesystem_uuid=uuid)


def seed(report, revision, release_ref):
    assert __debug__ and os.geteuid()==0
    scope_iid=confirm_scope()
    assert HERE==M['FOLDER']/'parent' and release_ref==M['NATIVE_RELEASE']==Q['RELEASE']
    ref,bound=M['ref'],M['bound']
    tip=Q['origin']()
    checks,release=H['qualification'](tip,revision,[])
    deadline=Q['report'](report,Q['ACCEPTED'],time.time())
    before=datetime.datetime.fromisoformat(deadline.replace('Z','+00:00')).timestamp()
    assert time.time()+360<before
    d=M['donor_binding'](M['CACHE_DONOR'])
    folder=M['V']/('horizon262-foundation-roster-227-98265248-cache-copy-'+str(time.time_ns()))
    census_ref=json.loads(M['run'](release['roster']['path'],folder,'--active-census-ready-226'))
    census=bound(census_ref)
    original=M['SEED_IMAGE'];destination=M['IMAGE'];directory=destination.parent
    with M['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert not directory.exists() and not directory.is_symlink()
        fitter=runpy.run_path(str(HERE.parent/'fit.py'))
        assert confirm_scope()==scope_iid
        fit=fitter['live'](census,M['V'],M['CPUS'],1<<30,M['IMAGE_BYTES']+(16<<20),report)
        assert time.time()+360<before
        os.sched_setaffinity(0,M['CPUS'])
        assert confirm_scope(pinned=True)==scope_iid
        proof=original_evidence(d)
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
            assert C['metadata'](original)|dict(filesystem_uuid=M['SEED_UUID'])==proof
            C['no_consumers'](proof)
            assert C['metadata'](clone)==result_image
            assert time.time()+60<before
            assert confirm_scope(pinned=True)==scope_iid
            result=dict(scope=SCOPE,scope_iid=scope_iid,affinity_applied_after_fit=True,schema='foundation-227-98265248-private-cache-copy-v1',donor=M['CACHE_DONOR'],donor_invocation=d['invocation'],
                operator_revision=revision,source_revision=M['REV'],qualified_controls=checks['qualified_controls'],
                donor_readback=d['cargo_artifact_readback'],prefix=checks['prefix'],fresh_uuid=True,compiler_donor=M['COMPILER_DONOR'],boot_id=d['boot_id'],original_image=proof,image=result_image|dict(path=str(destination),filesystem_uuid=M['IMAGE_UUID']),
                original_sha256=source_sha,clone_sha256_before_uuid_change=copy_sha,report=report,native_census=census_ref,release=release_ref,fit=fit,
                unmounted_filesystem_check=checked,consumer_check=consumers,replay_admitted=False,publication_authorized=False,
                seed_actor=ref(__file__),capture_actor=ref(HERE/'custody.py'),capture_common=ref(HERE/'common.py'))
            M['released_fields'](result,M['CACHE_DONOR'],d)
            M['save'](staging/'custody.json',result)
            libc=ctypes.CDLL(None,use_errno=True)
            if libc.renameat2(-100,os.fsencode(staging),-100,os.fsencode(directory),1):
                err=ctypes.get_errno()
                raise OSError(err,os.strerror(err),directory)
            fd=os.open(directory.parent,os.O_DIRECTORY|os.O_RDONLY)
            try:os.fsync(fd)
            finally:os.close(fd)
            print(json.dumps(ref(directory/'custody.json')))
        except BaseException:
            # Keep any failed independent copy in its original staging directory.
            print('independent staging retained:',staging,file=sys.stderr)
            raise


if __name__=='__main__':
    assert len(sys.argv)==6
    seed(dict(path=sys.argv[1],sha256=sys.argv[2]),sys.argv[3],dict(path=sys.argv[4],sha256=sys.argv[5]))
