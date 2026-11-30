"""Arm bounded PID1 completion handlers on the running fifth epoch 143 producer without restarting it."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1]/'horizon_epoch170_checkpoint_suffix')]
import fifth143_terminal_event as impl
from following_prepare import git,need,read,reference,save,seal
from closed_successor import persist

BASE=impl.BASE; OUT=impl.OUTPUT; PACKAGE=impl.PACKAGE; UNIT=impl.UNIT; IID=impl.IID
DS=Path('/run/systemd/system')
LOCK=Path('/run/horizon-epoch171-to136-g1.operation.lock')
ACTIVE=dict(path=str(BASE/'HELD_OWNER.json'),sha256='388709a8c9d0090cdb537d99a4e3178cdd10adc697bb28843250b48a9fa1966e')
PROGRESS=dict(path=str(BASE/'FIRST_PROTECTED_PROGRESS.json'),sha256='299df3dd769685539ae2691d01919f9291a8ecf5f00b08b6dd013534c741b041')
MODES=('success','failure')
HANDLERS={mode:f'horizon-capture-143-fifth-{mode}-{IID[:12]}.service' for mode in MODES}
FIELDS=('Id','InvocationID','MainPID','ExecMainStartTimestampMonotonic','ActiveState','SubState','NRestarts','Job','ControlGroup')


def props(unit, fields):
    out=subprocess.check_output(['systemctl','show','--all','-p',','.join(fields),'--',unit],text=True,timeout=30)
    return dict(s.split('=',1) for s in out.splitlines())


def command(*args):
    subprocess.run(args,check=True,timeout=50)


def operator_source():
    repo=HERE.parents[2]
    paths=[str((HERE/n).relative_to(repo)) for n in ('arm_fifth143_terminal.py','fifth143_terminal_event.py')]
    rev=git(repo,'log','-1','--format=%H','HEAD','--',*paths).decode().strip()
    git(repo,'merge-base','--is-ancestor',rev,'origin/account-updates')
    for name in paths:
        need(git(repo,'show',rev+':'+name)==(repo/name).read_bytes(),'unpublished closure program')
    return rev


def snapshot():
    actor=impl.read(ACTIVE); progress=impl.read(PROGRESS)
    producer=props(UNIT,FIELDS); timer=props('horizon-guard-143-fifth-hourly-20261129-v1.timer',
                       ('Id','InvocationID','ActiveState','BindsTo','Job'))
    pid=int(producer['MainPID']); proc=Path('/proc')/str(pid)
    need(pid==actor['producer_pid'] and producer['InvocationID']==actor['producer_invocation_id']==IID
         and producer['ActiveState']=='active' and producer['SubState']=='running' and not producer['Job']
         and producer['NRestarts']=='0' and timer['InvocationID']==actor['guard_timer_invocation_id']
         and timer['ActiveState']=='active' and timer['BindsTo']==UNIT and not timer['Job']
         and not (BASE/'guard-receipts/stop-intent.json').exists() and
         (BASE/'barrier/allow').read_text()==IID and actor['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
         and int((proc/'stat').read_text().rsplit(') ',1)[1].split()[19])==actor['start_ticks']
         and progress['producer_invocation_id']==IID and progress['held_owner']==ACTIVE and progress['transactions']>0,
         'fifth producer, first protected transactions or protection changed')
    return producer,timer


def scope(rev):
    actor=impl.read(ACTIVE); progress=impl.read(PROGRESS)
    guard=impl.read(actor['guard_plan'])
    post=impl.ref(BASE/'POST_GUARD_SCREEN.json'); paid=impl.read(post)
    prior=paid['third143_exit_recorder']
    operator=impl.read(impl.read(actor['contract'])['operator'])
    helper=BASE/'operator-v1/fifth143_guard.py'
    need(impl.ref(helper)['sha256']==next(m['sha256'] for m in operator['members'] if m['name']==helper.name),
         'different guard telemetry reader')
    telemetry=runpy.run_path(str(helper))
    for key in ('guard_before','guard_after'):
        pin=progress[key]['receipt']
        _,sample,_=telemetry['sample'](BASE/'guard-receipts',Path(pin['path']),pin)
        telemetry['check'](sample,IID,actor['producer_pid'],actor['guard_plan'],guard['minimum_free_bytes'])
    telemetry['latest'](actor,guard)
    need(paid['fits'] and paid['fifth_hourly_143_accounting']['phase']=='held' and
         paid['fifth_hourly_143_accounting']['owner']['iid']==IID and
         (prior['active'],prior['memory'],prior['cpu'],prior['home'])==(False,48<<20,50_000,1<<20)
         and guard['invocation_id']==IID and guard['unit']==UNIT,'wrong observer ceiling or protective samples')
    pins=dict(actor=ACTIVE,progress=PROGRESS,postguard=post,contract=actor['contract'],guard=actor['guard_plan'],
              permit=impl.ref(BASE/'barrier/allow'))
    return dict(source=rev,unit=UNIT,invocation=IID,handlers=HANDLERS,bindings=pins,terminal_only=True,
                maximum_ram=48<<20,cpu_micros=50000,maximum_home=1<<20,additional_active_processes=0,
                archive_publication_authorized=False)


def definition(mode):
    return (f'[Unit]\nDescription=Capture the private epoch 143 {mode} from PID1\n'
            '[Service]\nType=oneshot\nRestart=no\nMemoryMax=48M\nMemorySwapMax=0\nCPUQuota=5%\n'
            'TasksMax=8\nTimeoutStartSec=30s\nPrivateNetwork=yes\nPrivateTmp=yes\n'
            'ProtectSystem=strict\nProtectHome=read-only\nNoNewPrivileges=yes\nUMask=0077\n'
            f'ReadWritePaths={OUT}\nExecStart=/usr/bin/python3 -IB {PACKAGE}/fifth143_terminal_event.py {mode}\n').encode()


def install(path,data):
    if path.exists():
        need(path.read_bytes()==data and path.lstat().st_uid==0 and path.resolve()==path,'different hook file')
        return False
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        os.fchmod(f.fileno(),0o644);f.write(data);f.flush();os.fsync(f.fileno())
    try:os.link(f.name,path)
    finally:os.unlink(f.name)
    return True


def arm():
    need(os.geteuid()==0 and __debug__,'requires privileged native closure registration')
    os.umask(0o077)
    rev=operator_source()
    static=scope(rev)
    source=BASE/'terminal-hook-source-v1'
    for d in (source,OUT):
        d.mkdir(mode=0o700,exist_ok=True)
        need(d.resolve(strict=True)==d and d.lstat().st_uid==0,'different closure directory')
    pin=save(source/'SCOPE.json',static)
    persist(source/'fifth143_terminal_event.py',(HERE/'fifth143_terminal_event.py').read_bytes())
    members={'SCOPE.json':(Path(pin['path']),0o444),'fifth143_terminal_event.py':(source/'fifth143_terminal_event.py',0o444)}
    for mode in MODES:
        name=HANDLERS[mode];persist(source/name,definition(mode));members[name]=(source/name,0o444)
    hook=f'[Unit]\nOnSuccess={HANDLERS["success"]}\nOnFailure={HANDLERS["failure"]}\n'.encode()
    persist(source/'70-fifth-terminal.conf',hook);members['70-fifth-terminal.conf']=(source/'70-fifth-terminal.conf',0o444)
    sealpin=seal(PACKAGE,members,source/'PLAN.json')
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        before=snapshot()
        pend=props(UNIT,('OnSuccess','OnFailure'))
        expected=dict(OnSuccess=HANDLERS['success'],OnFailure=HANDLERS['failure'])
        need(pend==dict(OnSuccess='',OnFailure='') or pend==expected,'foreign existing terminal handler')
        created=[];drop=DS/(UNIT+'.d');drop.mkdir(mode=0o755,exist_ok=True)
        need(drop.resolve()==drop and drop.lstat().st_uid==0,'indirect unit supplement directory')
        try:
            for mode in MODES:
                p=DS/HANDLERS[mode]
                if install(p,definition(mode)):created.append(p)
            p=drop/'70-fifth-terminal.conf'
            if install(p,hook):created.append(p)
            if pend!=expected:command('systemctl','daemon-reload')
            need(props(UNIT,('OnSuccess','OnFailure'))==expected and before==snapshot(),'native producer or guard changed during registration')
            handlers={}
            for mode,name in HANDLERS.items():
                state=props(name,('Id','LoadState','FragmentPath','ActiveState','MainPID','Job','MemoryMax','MemorySwapMax','CPUQuotaPerSecUSec','ExecStart'))
                need(state['Id']==name and state['LoadState']=='loaded' and state['ActiveState']=='inactive' and not state['Job']
                     and state['MainPID']=='0' and state['FragmentPath']==str(DS/name) and state['MemoryMax']==str(48<<20)
                     and state['MemorySwapMax']=='0' and state['CPUQuotaPerSecUSec']=='50ms'
                     and str(PACKAGE/'fifth143_terminal_event.py')+' '+mode in state['ExecStart'],'different handler or caps')
                handlers[mode]=state
            result=dict(schema='horizon-143-fifth-native-terminal-hooks-v1',operator=sealpin,source=rev,
                        producer=before[0],guard_timer=before[1],bindings=static['bindings'],
                        hooks=expected,handlers=handlers,producer_restarted=False,archive_publication_authorized=False)
            return save(OUT/'ARMED.json',result)
        except BaseException:
            if created:
                for path in reversed(created):path.unlink()
                command('systemctl','daemon-reload')
            raise


if __name__=='__main__':
    print(json.dumps(arm(),sort_keys=True),flush=True)
