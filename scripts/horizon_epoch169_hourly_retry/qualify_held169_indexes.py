"""Run the sealed third gate as the replay UID with its actual immutable compact-index projections."""
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import checkpoint169_third_operator as op
from checkpoint169_registration import frozen, need, read, shared
from following_prepare import git, save
from qualify_projection_seed import run as qualify_seed

UNIT='horizon-169-third-held-index-fixture.service'
CAP=192<<20
HOME_BUDGET=8<<20


def inside(stage, *, package=op.OP, unit=UNIT):
    os.umask(0o077)
    need(os.geteuid()==0 and not os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt')
         and Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+unit,'not in the private disposable unit')
    api=runpy.run_path(str(package/'layout.py'))
    rows=api['sources']()
    result=qualify_seed(package,Path('/tmp'),sealed_repair=True)
    save(stage/'SEED.json',result)
    indexes=[r for r in rows if 'compact-indexes' in Path(r['readonly_view']).parts]
    need(len(indexes)==3,'missing compact-index projections')
    private=api['PRIVATE']
    attrs=private.stat()
    run=api['RUN']
    tmp=Path('/tmp')
    # Mount sources remain open across masking the host's private tree in this namespace.
    files=[os.open(r['source'],os.O_RDONLY|os.O_CLOEXEC) for r in indexes]
    gate=os.open(api['GATE'],os.O_RDONLY|os.O_CLOEXEC)
    def mount(*args, fds=()):
        subprocess.run(['/usr/bin/mount','--no-canonicalize',*args],check=True,pass_fds=fds,stdout=subprocess.DEVNULL)
    mount('-t','tmpfs','-o',f'size=4M,noswap,uid={attrs.st_uid},gid={attrs.st_gid},mode={attrs.st_mode&0o777:o}','tmpfs',str(private))
    run.mkdir(mode=0o755)
    api['prepare_image'].__globals__['PRIVATE']=tmp
    tmp_image=tmp/'backing'
    tmp_image.mkdir()
    image=tmp_image/'fixture.ext4'
    api['prepare_image'](tmp_image,image,[Path(r['readonly_view']).relative_to(run) for r in indexes],size=112<<20)
    mount('-o','loop,ro,noload,nosuid,nodev',str(image),str(run))
    for r,fd in zip(indexes,files,strict=True):
        mount('--bind',f'/proc/self/fd/{fd}',r['readonly_view'],fds=(fd,))
        mount('-o','remount,bind,ro,nosuid,nodev',r['readonly_view'])
        os.close(fd)
    executable=tmp/'hold'
    executable.touch()
    mount('--bind',f'/proc/self/fd/{gate}',str(executable),fds=(gate,))
    mount('-o','remount,bind,ro,nosuid,nodev',str(executable))
    os.close(gate)
    # The producer gets the actual UID, GID and umask and only its own scoped binary can run.
    os.setgroups([])
    os.setresgid(1003,1003,1003)
    os.setresuid(1001,1001,1001)
    os.execv(executable,[str(executable),'--qualify-held-indexes'])


def qualify():
    _,directory,pin,_,owner,_,_=shared.current()
    model=runpy.run_path(str(directory/'capacity.py'))['whole_roster']()
    native=model['base_169']['native']
    loan=native['adjacent_169_effective_cap']
    need(model['package']==pin and model['writer']==owner and loan['selected'] and loan['producer_max']==48<<30
         and loan['guard_max']==1<<30 and not loan['resource_credit_bytes'] and not model['resource_credit_bytes']
         and all(r['epoch']!=169 for r in native['observed_actors']) and op.history()
         and model['private_verification167'] and model['publication168_allocation'] and model['fifth_162_retry_accounting']
         and model['third_hourly_143_accounting'] and model['original_172_accounting']['retained_home_cap']==288<<30
         and model['next_hourly170_accounting']['scope'], 'occupied or incomplete shared roster')
    for key,iid in [(op.first.original.ACCOUNT,op.first.IID),(op.first.ACCOUNT,op.gate.IID)]:
        r=model[key+'_accounting']
        need(r['phase']=='terminal' and r['owner']['invocation_id']==iid and r['charged'] and not r['resident_bytes']
             and r['additional_home']==(4<<30)+(64<<20) and not r['additional_ram'],'missing predecessor custody')
    l=SimpleNamespace(**runpy.run_path(str(op.OP/'layout.py')))
    pids=[l.manager(n) for n in (UNIT,l.UNIT,l.TIMER,l.TIMER.replace('.timer','.service'))]
    need(all(p['ActiveState'] in ('failed','inactive') and not p['Job'] and not p.get('ControlGroup') for p in pids)
         and not os.path.lexists(l.DATA) and not os.path.lexists(l.RUN) and not os.path.lexists(l.ALLOW.parent),
         'live 169 production or fixture path')
    stage=op.NEW/f'held-index-fixture-{time.time_ns()}'
    st=os.statvfs(op.NEW);free=st.f_bavail*st.f_frsize
    home_margin=min(model['home_margin'],free-model['required_home'])-HOME_BUDGET
    ram_margin=model['available_ram']-(model['required_ram']-loan['producer_max']+CAP+(64<<20))
    need(min(home_margin,ram_margin)>=0,'disposable held-index check lacks a whole-roster fit')
    stage.mkdir(mode=0o700)
    claim=save(stage/'BOOKING.json',dict(fleet=model['fleet'],whole=model,price=pin,writer=owner,
               one_idle_169_allocation=loan,retained_170_recorder=dict(cpu_micros=150000,ram=64<<20),
               unit=UNIT,cpu_micros=500000,ram=CAP,home_budget=HOME_BUDGET,home_margin=home_margin,ram_margin=ram_margin))
    evidence,guard,plan,pid1=observe_fixture(l,stage,UNIT,Path(__file__).resolve(),op.OP/'held169_outcome.py')
    seed=frozen(stage/'SEED.json')
    actual,=read(seed)['cases']
    need(actual['exit']==0 and actual['producer_uid']==1001 and actual['producer_gid']==1003 and actual['projections']==3
         and len(evidence['indexes'])==3 and not os.path.lexists(l.RUN) and not os.path.lexists(l.DATA) and not os.path.lexists(l.ALLOW.parent),
         'different producer identity, missing bound index, or fixture exposed production paths')
    return save(op.NEW/'HELD_INDEX_ACCESS.json',dict(interface=frozen(op.INTERFACE_FILE),native=op.GUARD_PROOF,
                booking=claim,helper=frozen(op.OP/'held169_outcome.py'),seed=seed,baseline=op.SOURCE2,actual=evidence,guard=guard,
                guard_plan=plan,pid1=pid1,fixture_unit=UNIT,production_unit=l.UNIT,production_started=False))


def observe_fixture(l,stage,unit,driver,control,*,inside_action="inside",cpu_quota=50):
    props=['Type=exec','MemoryMax=192M','MemorySwapMax=0',f'CPUQuota={cpu_quota}%','TasksMax=32','Restart=no','RuntimeMaxSec=120',
           'ProtectHome=read-only','ProtectSystem=strict','PrivateMounts=yes','PrivateNetwork=yes','LimitCORE=0','NoNewPrivileges=yes',
           'TemporaryFileSystem=/tmp:rw,exec,noswap,nosuid,nodev,size=124M,mode=1777','ReadWritePaths='+str(stage)]
    args=['/usr/bin/systemd-run','--quiet','--unit='+unit]+['--property='+v for v in props]
    subprocess.run([*args,'--','/usr/bin/python3','-IB',str(driver),inside_action,str(stage)],check=True)
    initial=l.manager(unit); proc=int(initial['MainPID']); iid=initial['InvocationID'];deadline=time.monotonic()+70
    sampled=False
    try:
        while time.monotonic()<deadline:
            actor=l.manager(unit)
            need(actor['InvocationID']==iid and actor['MainPID']==str(proc) and actor['ActiveState']=='active','fixture exited before it held the indexes')
            if Path(f'/proc/{proc}/exe').samefile(l.GATE):
                evidence=runpy.run_path(str(control))['held_indexes'](l,proc,l.sources(),unit,iid)
                sampled=True
                break
            time.sleep(.18)
        need(sampled,'no bound gate descriptors')
        floor=l.fixture_guard_floor() if hasattr(l,'fixture_guard_floor') else l.MIN_FLOOR
        plan=save(stage/'PLAN.json',l.guard_plan(iid,floor))
        args=[str(l.GUARD),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',l.GUARD_SHA,'--validate-plan-only']
        guard=json.loads(subprocess.check_output(args))
        need(guard['validated'] and not guard['replay_launch_authorized'] and guard['resource_samples_taken']==0,'different guard CLI')
        while time.monotonic()<deadline and (Path('/sys/fs/cgroup/system.slice')/unit).exists():
            time.sleep(.2)
        pid1=json.loads(subprocess.check_output(['/usr/bin/journalctl','-qo','json','--no-pager','_PID=1','_UID=0',
                        'UNIT='+unit,'INVOCATION_ID='+iid,'MESSAGE_ID=7ad2d189f7e94e70a38c781354912448']))
        need(pid1['UNIT']==unit and not (Path('/sys/fs/cgroup/system.slice')/unit).exists(),'fixture failed to drain')
    finally:
        current=l.manager(unit)
        if current['ActiveState']=='active' and current['InvocationID']==iid and current['MainPID']==str(proc):
            subprocess.run(['systemctl','stop',unit],check=True)
    return evidence,guard,plan,pid1


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='inside':
        inside(Path(sys.argv[2]))
    else:
        need(len(sys.argv)==1 and os.geteuid()==0 and __debug__,'run as root')
        os.umask(0o077)
        repo=HERE.parents[1]
        head=git(repo,'rev-parse','HEAD').decode().strip()
        git(repo,'merge-base','--is-ancestor',head,'origin/account-updates')
        need(git(repo,'show',head+':'+str(Path(__file__).resolve().relative_to(repo)))==Path(__file__).read_bytes(),'unpublished held fixture')
        with shared.LOCK.open('rb') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            print(json.dumps(qualify()),flush=True)
