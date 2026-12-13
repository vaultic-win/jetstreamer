"""Run only inside an exact controller kit. No import-time system operations."""
from pathlib import Path
import os
import re
import runpy
import stat
import time

KIT=Path(__file__).resolve().parent
X=runpy.run_path(str(KIT/'inputs.py'))
C,I,M=X['C'],X['I'],X['M']
PHASE=next((k for k in C['PHASES'] if KIT==C['KITS'][k]),None)
UNIT=C['UNITS'].get(PHASE)
GUARD=C['GUARDS'].get(PHASE)
TIMER=GUARD.removesuffix('.service')+'.timer' if GUARD else None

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


def guard_start(plan,phase):
    assert KIT==C['KITS'][phase] and GUARD==C['GUARDS'][phase]
    argv=[C['GUARD']['path'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',C['GUARD']['sha256']]
    I['run'](*argv,'--validate-plan-only')
    properties=dict(Type='exec',User='0',Group='0',AllowedCPUs=str(C['budget'](phase)['guard_cpu']),CPUAffinity=str(C['budget'](phase)['guard_cpu']),MemoryMax=str(1<<30),MemorySwapMax='0',RuntimeMaxSec='20',TimeoutStopSec='20',KillMode='control-group',Restart='no',UMask='0077',LimitCORE='0')
    I['run']('systemd-run','--quiet','--unit='+GUARD,'--on-active=1s','--on-unit-inactive=10s','--timer-property=AccuracySec=100ms','--timer-property=RandomizedDelaySec=0',*['--property='+k+'='+v for k,v in properties.items()],'--',*argv,timeout=30)


def closure_policy(closure,iid,pid,phase):
    UNIT,GUARD=C['UNITS'][phase],C['GUARDS'][phase]
    assert closure['deadline_satisfied'] is True and closure['guard_cadence_usec']==10_000_000
    assert closure['final_stop_margin_usec']==2_000_000
    assert closure['final_stop_started_monotonic_usec']+2_000_000<closure['actual_guard_deadline_usec']
    assert closure['final_stop_started_monotonic_usec']<=closure['producer_drained_monotonic_usec']<=closure['protection_retired_monotonic_usec']<closure['actual_guard_deadline_usec']
    assert closure['pre_stop_timer']['next_elapse_monotonic_usec']==closure['actual_guard_deadline_usec']
    assert closure['pre_stop_timer']['typed_deadline_reply']=='t '+str(closure['actual_guard_deadline_usec'])
    assert all(not v for v in closure['rows'].values())
    held=closure['retained_terminal']
    assert held==dict(Id=UNIT,LoadState='loaded',InvocationID=iid,ActiveState='active',SubState='exited',Result='success',
        MainPID='0',ControlPID='0',Job='',ExecMainPID=str(pid),ExecMainCode='1',ExecMainStatus='2',NRestarts='0')
    timer=closure['armed_at_producer_drain']
    assert timer['Id']==GUARD.removesuffix('.service')+'.timer' and timer['ActiveState']=='active' and timer['Unit']==GUARD
    assert re.fullmatch('[0-9a-f]{32}',timer['InvocationID'])
    assert all(closure['pre_stop_timer'][k]==v for k,v in timer.items())



def physical_close(ready,armed):
    """Hold exited PID 1 identity and protection throughout real consumer closure."""
    assert PHASE and ready['unit']==UNIT and re.fullmatch('[a-f0-9]{32}',ready['invocation_id'])
    private=ready['private_mount_namespace']
    held=held_terminal(ready)
    deadline=ready.get('guard_deadline')
    rows=None
    timer=None
    margin=False
    stopped=None
    if held:
        rows=I['no_consumers'](C['ROOT'],C['NODE']['path'],private)
        assert held_terminal(ready)==held
        timer=timer_window() if armed else None
        stopped=time.monotonic_ns()//1000
        margin=bool(timer and timer['InvocationID']==armed['InvocationID'] and
                    deadline==timer['next_elapse_monotonic_usec'] and stopped+2_000_000<deadline)
    if not I['closed'](UNIT):
        assert I['props'](UNIT,['InvocationID'])==dict(InvocationID=ready['invocation_id'])
        I['run']('systemctl','stop',UNIT,timeout=30)
    I['until'](lambda:I['closed'](UNIT),25)
    if rows is None:
        rows=I['no_consumers'](C['ROOT'],C['NODE']['path'],private)
    drained=time.monotonic_ns()//1000
    live=timer_active() if armed else None
    if armed:
        assert live==armed
        I['run']('systemctl','stop',TIMER,timeout=30)
        # Do not issue a stop against a potentially different guard invocation.
        I['until'](lambda:I['closed'](GUARD),25)
        assert I['props'](TIMER,['ActiveState','Job'])==dict(ActiveState='inactive',Job='')
    retired=time.monotonic_ns()//1000
    end=I['no_consumers'](C['ROOT'],C['NODE']['path'],private)
    return dict(rows=rows,after_guard=end,producer_drained_monotonic_usec=drained,
                protection_retired_monotonic_usec=retired,armed_at_producer_drain=live,retained_terminal=held,
                guard_cadence_usec=10_000_000,actual_guard_deadline_usec=deadline,final_stop_margin_usec=2_000_000,
                final_stop_started_monotonic_usec=stopped,pre_stop_timer=timer,
                deadline_satisfied=bool(held and margin and drained<=retired<deadline))
