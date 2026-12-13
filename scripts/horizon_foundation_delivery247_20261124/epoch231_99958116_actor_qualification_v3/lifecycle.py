"""Physical lifecycle primitives retained from the passed parent-view controller.

All operations require explicit calls by the root controller. No import actions.
"""
from pathlib import Path
import os,re,runpy,stat,time
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'production/contract.py'))
I=runpy.run_path(str(HERE/'operator_io.py'))
KIT=C['V']/'horizon231-99958116-production-actor-qualification-dec13-v3';UNIT=C['REHEARSAL_UNIT'];GUARD=C['REHEARSAL_GUARD'];TIMER=GUARD.removesuffix('.service')+'.timer'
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
        assert I['identity'](path)==before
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

def timer_window(minimum_usec=0):
    row=timer_active()
    escaped=''.join(c if c.isalnum() and c.isascii() else '_'+format(ord(c),'02x') for c in TIMER)
    argv=('/usr/bin/busctl','get-property','org.freedesktop.systemd1','/org/freedesktop/systemd1/unit/'+escaped,
          'org.freedesktop.systemd1.Timer','NextElapseUSecMonotonic')
    raw=I['run'](*argv);words=raw.split()
    assert len(words)==2 and words[0]=='t' and words[1].isdigit()
    deadline=int(words[1]);now=time.monotonic_ns()//1000
    assert deadline>0 and (minimum_usec==0 or minimum_usec<=deadline-now<=11_000_000)
    assert timer_active()==row
    return dict(row,next_elapse_monotonic_usec=deadline,observed_monotonic_usec=now,typed_deadline_query=list(argv),typed_deadline_reply=raw)


def held_terminal(ready):
    if not ready:return None
    row=I['props'](UNIT,['Id','LoadState','InvocationID','ActiveState','SubState','Result','MainPID','ControlPID',
                           'Job','ExecMainPID','ExecMainCode','ExecMainStatus','NRestarts'])
    expected=dict(Id=UNIT,LoadState='loaded',InvocationID=ready['invocation_id'],ActiveState='active',SubState='exited',
        Result='success',MainPID='0',ControlPID='0',Job='',ExecMainPID=str(ready['pid']),ExecMainCode='1',ExecMainStatus='2',NRestarts='0')
    return row if row==expected else None


def physical_close(ready,guard_started):
    # Keep the expected RemainAfterExit identity until exhaustive physical proof.
    # A terminal identity is never a substitute for the all-process scan.
    private=ready['private_mount_namespace'] if ready else None
    held=held_terminal(ready)
    deadline=ready.get('guard_deadline') if ready else None
    margin=False;before_stop_us=None;clock=None
    if held:
        rows=I['no_consumers'](C['ROOT'],C['STATE']/'images/jetstreamer-node',private)
        assert held_terminal(ready)==held,'retained terminal identity changed during full drain scan'
        clock=timer_window() if guard_started else None
        before_stop_us=time.monotonic_ns()//1000
        margin=bool(clock and deadline==clock['next_elapse_monotonic_usec'] and before_stop_us+2_000_000<deadline)
    else:
        rows=None
    if not I['closed'](UNIT):I['run']('systemctl','stop',UNIT,timeout=30)
    I['until'](lambda:I['closed'](UNIT),25)
    if rows is None:rows=I['no_consumers'](C['ROOT'],C['STATE']/'images/jetstreamer-node',private)
    drained_us=time.monotonic_ns()//1000
    timer=timer_active() if guard_started else None
    if guard_started:
        I['run']('systemctl','stop',TIMER,timeout=30)
        if not I['closed'](GUARD):I['run']('systemctl','stop',GUARD,timeout=30)
        I['until'](lambda:I['closed'](GUARD),25)
        assert I['props'](TIMER,['ActiveState','Job'])==dict(ActiveState='inactive',Job='')
    retired_us=time.monotonic_ns()//1000
    I['no_consumers'](C['ROOT'],C['STATE']/'images/jetstreamer-node',private)
    return dict(rows=rows,producer_drained_monotonic_usec=drained_us,protection_retired_monotonic_usec=retired_us,
                armed_at_producer_drain=timer,retained_terminal=held,guard_cadence_usec=10_000_000,
                actual_guard_deadline_usec=deadline,final_stop_margin_usec=2_000_000,
                final_stop_started_monotonic_usec=before_stop_us,pre_stop_timer=clock,
                deadline_satisfied=bool(held and margin and drained_us<=retired_us<deadline))


def guard_start(plan):
    argv=[C['GUARD']['path'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',C['GUARD']['sha256']]
    I['run'](*argv,'--validate-plan-only')
    properties=dict(Type='exec',User='0',Group='0',AllowedCPUs='26',CPUAffinity='26',MemoryMax=str(1<<30),MemorySwapMax='0',RuntimeMaxSec='20',TimeoutStopSec='20',KillMode='control-group',Restart='no',UMask='0077',LimitCORE='0')
    I['run']('systemd-run','--quiet','--unit='+GUARD,'--on-active=1s','--on-unit-inactive=10s','--timer-property=AccuracySec=100ms','--timer-property=RandomizedDelaySec=0',*['--property='+k+'='+v for k,v in properties.items()],'--',*argv,timeout=30)
