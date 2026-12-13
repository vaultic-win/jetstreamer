"""Keep the exact guard until consumer, mount and producer drain are proven."""
from pathlib import Path
import ctypes
import os
import re
import runpy
import stat
import time

T=runpy.run_path(str(Path(__file__).resolve().with_name('operator.py')))
C,I,KIT,UNIT,GUARD,TIMER=(T[k] for k in ('C','I','STATE','UNIT','GUARD','TIMER'))
def empty_layout(p):
    """Only the nine previously created, non-mounted, empty paths are usable."""
    root=C['ROOT']
    dirs={root,*(root/t for t in ('ledger','scratch','ledger/compact-indexes',
                                'ledger/compact-indexes/230','ledger/compact-indexes/231'))}
    files={Path(r['destination']) for r in p['readonly_bindings']
           if Path(r['destination']).is_relative_to(root)}
    assert len(files)==3
    identities={}
    for path in sorted(dirs|files):
        x=path.lstat()
        assert path.resolve(strict=True)==path and x.st_dev==root.parent.stat().st_dev
        if path in dirs:
            assert stat.S_ISDIR(x.st_mode) and (x.st_uid,x.st_gid,stat.S_IMODE(x.st_mode))==(1000,1000,0o700)
            assert set(path.iterdir())=={c for c in dirs|files if c.parent==path}
        else:
            assert stat.S_ISREG(x.st_mode) and (x.st_size,x.st_nlink,x.st_uid,x.st_gid,stat.S_IMODE(x.st_mode))==(0,1,0,0,0o400)
        identities[str(path)]=(x.st_dev,x.st_ino,x.st_ctime_ns)
    return identities

def timer_active():
    row=I['props'](TIMER,['Id','ActiveState','Unit','InvocationID'])
    assert row['Id']==TIMER and row['ActiveState']=='active' and row['Unit']==GUARD and re.fullmatch('[0-9a-f]{32}',row['InvocationID'])
    return row

def timer_window(minimum_usec=0):
    row=timer_active()
    escaped=''.join(c if c.isalnum() and c.isascii() else '_'+format(ord(c),'02x') for c in TIMER)
    argv=('/usr/bin/busctl','get-property','org.freedesktop.systemd1','/org/freedesktop/systemd1/unit/'+escaped,
          'org.freedesktop.systemd1.Timer','NextElapseUSecMonotonic')
    raw=I['run'](*argv);words=raw.split()
    assert len(words)==2 and words[0]=='t' and words[1].isdigit()
    deadline=int(words[1]);now=time.monotonic_ns()//1000
    assert deadline>0 and (minimum_usec==0 or minimum_usec<=deadline-now<=3_100_000)
    assert timer_active()==row
    return dict(row,next_elapse_monotonic_usec=deadline,observed_monotonic_usec=now,typed_deadline_query=list(argv),typed_deadline_reply=raw)


def freeze_guard(path):
    """Remove owner write access only on this kit's completed guard record."""
    assert path.parent==KIT/'guard' and re.fullmatch('sample-[0-9a-f]{32}[.]json',path.name)
    assert path.parent.resolve(strict=True)==path.parent
    directory=path.parent.stat()
    assert (directory.st_uid,directory.st_gid,stat.S_IMODE(directory.st_mode))==(0,0,0o700)
    before=I['identity'](path)
    assert (before['uid'],before['gid'])==(0,0) and before['mode'] in (0o400,0o600)
    assert 0<before['size']<=1<<20
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    try:
        st=os.fstat(fd)
        assert (st.st_dev,st.st_ino)==(before['device'],before['inode']) and I['identity'](path)==before
        ref=I['ref'](path)
        iid=path.stem.removeprefix('sample-')
        I['success'](GUARD,iid,C['BOOT'])
        assert I['closed'](GUARD) and I['identity'](path)==before
        if before['mode']==0o600:
            os.fchmod(fd,0o400)
            os.fsync(fd)
        final=I['identity'](path)
        assert final['mode']==0o400 and all(final[k]==before[k] for k in before if k not in ('ctime_ns','mode'))
        assert I['ref'](path)==ref
    finally:
        os.close(fd)
    sample=I['read'](ref)
    assert path.name=='sample-'+sample['guard_invocation_id']+'.json'
    return ref,sample

def first_guard():
    files=sorted((KIT/'guard').glob('sample-*.json'))
    if not files or not I['closed'](GUARD):return None
    assert len(files)==1,'unexpected extra guard before first release'
    return freeze_guard(files[0])

def physical_close(ready,armed):
    # Never stop a new invocation that happens to reuse the name.
    if not I['closed'](UNIT):
        assert ready and ready['unit']==UNIT
        owner=I['props'](UNIT,['Id','InvocationID','ControlGroup'])
        assert owner==dict(Id=UNIT,InvocationID=ready['invocation_id'],ControlGroup='/system.slice/'+UNIT)
        I['run']('systemctl','stop',UNIT,timeout=30)
    I['until'](lambda:I['closed'](UNIT),25)
    private=ready['private_mount_namespace'] if ready else None
    before=I['no_consumers'](C['ROOT'],C['NODE']['path'],private)
    drained=time.monotonic_ns()//1000
    if armed:
        assert timer_active()==armed
        I['run']('systemctl','stop',TIMER,timeout=30)
        if not I['closed'](GUARD):
            plan=I['ref'](KIT/'guard-plan.json')
            command=I['props'](GUARD,['ExecStart'])['ExecStart']
            assert plan['sha256'] in command and C['GUARD']['sha256'] in command
            I['run']('systemctl','stop',GUARD,timeout=30)
        I['until'](lambda:I['closed'](GUARD),25)
    assert I['props'](TIMER,['ActiveState','Job'])==dict(ActiveState='inactive',Job='')
    assert I['closed'](GUARD) and I['closed'](UNIT)
    after=I['no_consumers'](C['ROOT'],C['NODE']['path'],private)
    return dict(rows=before,after_guard=after,producer_drained_monotonic_usec=drained,
                protection_retired_monotonic_usec=time.monotonic_ns()//1000,armed_at_producer_drain=armed)


def publish_token(scope,ready,plan,sample_ref,sample,armed):
    completed=I['props'](GUARD,['Id','InvocationID','Result','ExecMainStatus','MainPID','ActiveState'])
    timer=timer_window(1_500_000)
    assert all(timer[k]==v for k,v in armed.items())
    data={}
    for key,ref in [('sample',sample_ref),('plan',plan)]:
        path=Path(ref['path'])
        data[key]=I['save'](KIT/'guard-proof-readable'/(key+'.json'),path.read_bytes())
        assert data[key]['sha256']==ref['sha256'] and I['ref'](path)==ref
    token=T['guard_token'](scope,ready,plan,I['read'](plan),sample_ref,sample,completed,timer,
                            data['sample'],data['plan'],time.monotonic_ns()//1000)
    dest=KIT/'tokens'/ready['invocation_id']
    I['mkdir'](dest,0,1000,0o750)
    temp=I['save'](dest/'guard-admission.pending',token)
    current=timer_window(1_000_000)
    assert all(current[k]==v for k,v in armed.items())
    assert current['next_elapse_monotonic_usec']==token['next_guard_monotonic_usec']
    assert I['props'](GUARD,list(completed))==completed
    assert time.monotonic_ns()//1000<token['next_guard_monotonic_usec']-750_000
    target=dest/'guard-admission.json'
    libc=ctypes.CDLL(None,use_errno=True)
    if libc.renameat2(-100,os.fsencode(temp['path']),-100,os.fsencode(target),1):
        error=ctypes.get_errno()
        raise OSError(error,os.strerror(error))
    fd=os.open(dest,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    return C['ref'](target,temp['sha256'])


def guard_start(plan):
    argv=[C['GUARD']['path'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',C['GUARD']['sha256']]
    I['run'](*argv,'--validate-plan-only')
    properties=dict(Type='exec',User='0',Group='0',AllowedCPUs='26',CPUAffinity='26',MemoryMax=str(1<<30),MemorySwapMax='0',RuntimeMaxSec='20',TimeoutStopSec='20',KillMode='control-group',Restart='no',UMask='0077',LimitCORE='0')
    I['run']('systemd-run','--quiet','--unit='+GUARD,'--on-active=1s','--on-unit-inactive=3s','--timer-property=AccuracySec=100ms','--timer-property=RandomizedDelaySec=0',*['--property='+k+'='+v for k,v in properties.items()],'--',*argv,timeout=30)
