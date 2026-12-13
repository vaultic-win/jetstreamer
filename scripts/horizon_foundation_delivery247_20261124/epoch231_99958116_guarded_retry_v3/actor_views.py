"""Shared E231 input, scratch and drop constraints for the replacement actor."""
import os
from pathlib import Path
import stat

ROOT = Path('/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99958116-retained-dec13-v2')
SCRATCH = ROOT/'scratch'
TMPFS = f'{SCRATCH}:rw,size=96G,noswap,nosuid,nodev,exec,mode=0700,uid=1000,gid=1000'
MOUNT_SHA = '158b4f3833c87439e74e26f83181788e874cbe89372c5197fec75f369feaf340'
WORKER = '/var/lib/jetstreamer/horizon231-99958116-workerless-retry-dec13-v3/images/jetstreamer-historical-worker-v1-6-20'
WORKER_SHA = 'f6dff44a8b211a9f0e4e892e6c8b42d2be7c40be617e1773b56c134554fb8773'


def scratch_policy(row,size):
    assert row['target']==str(SCRATCH) and row['filesystem']=='tmpfs'
    assert {'rw','nosuid','nodev'}<=set(row['flags']) and not {'ro','noexec'}&set(row['flags'])
    assert {'rw','noswap'}<=set(row['super_flags']) and not {'ro','noexec'}&set(row['super_flags'])
    assert not any(v.startswith(('shared:','master:','propagate_from:')) for v in row['optional'])
    assert size==96<<30 and row['mount_id']>0
    return row


def scratch(mounts,empty):
    rows=[r for r in mounts if r['target']==str(SCRATCH)]
    assert len(rows)==1
    assert not any(Path(r['target']).is_relative_to(SCRATCH) and r['target']!=str(SCRATCH) for r in mounts)
    s=SCRATCH.lstat()
    assert SCRATCH.resolve()==SCRATCH and stat.S_ISDIR(s.st_mode)
    assert (s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode))==(1000,1000,0o700)
    v=os.statvfs(SCRATCH)
    assert not v.f_flag & (os.ST_RDONLY|os.ST_NOEXEC)
    if empty:
        assert not list(SCRATCH.iterdir())
    return scratch_policy(rows[0],v.f_blocks*v.f_frsize)


def check_views(rows,environment,h,empty=True):
    """Check the exact 18 retained sources after dropping privileges, before any child."""
    h['assert_dropped_credentials'](h['parse_status'](Path('/proc/self/status').read_text()))
    assert len(rows)==18 and [r['kind'] for r in rows]==['index']*3+['snapshot']+['metadata']*12+['node','worker']
    assert rows[-1]['destination']==rows[-1]['path']==environment['JETSTREAMER_HISTORICAL_WORKER_EPOCH231_CONTINUATION']==WORKER
    assert rows[-1]['sha256']==WORKER_SHA and rows[-1]['mode']==0o555
    assert environment['TMPDIR']==str(SCRATCH) and all(os.getenv(k)==v for k,v in environment.items())
    mounts=h['parse_mountinfo'](Path('/proc/self/mountinfo').read_text())
    h['assert_private_propagation'](mounts)
    h['file_mounts'](rows,mounts,True)
    for r in rows:
        h['exact_metadata'](r)
        flags=os.statvfs(r['destination']).f_flag
        assert flags&os.ST_NOEXEC and flags&os.ST_RDONLY
        fd=os.open(r['destination'],os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            actual=os.fstat(fd)
            assert (actual.st_dev,actual.st_ino,actual.st_size)==(r['device'],r['inode'],r['size'])
        finally:
            os.close(fd)
    return scratch(mounts,empty)
