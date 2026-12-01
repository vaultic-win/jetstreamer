"""Verify the completed 227 private checkpoint from its exact launch and drain."""
from datetime import datetime,timezone
from pathlib import Path
import fcntl
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import time

base=Path('/var/lib/jetstreamer')
state=base/'horizon227-checkpoint-98095759-production-v1'
work=base/'horizon227-checkpoint-98095759-private-verification-v1'
peer229=base/'horizon229-98947168-scratch96-production-v1'
reader=base/'horizon-public-images-foundation-226-ab7cf5af-v1/verify_archive'
booking=base/'horizon262-foundation-roster-demotion229-scratch96-launch-20261201T153621Z/roster.json'
control=base/'horizon-seven-publication-controller-v222/cycle.lock'
diagnostics=Path('/home/ubuntu/.codex/diagnostics')
producer='horizon-qualify-227-v1625-checkpoint-98095759-v1.service'
guard='horizon-227-checkpoint-98095759-protective-v1'
supervisor='qa-227-checkpoint-98095759-controller-v1.service'
service='epoch227-98095759-private-verification-v1.service'
reader_stack_bytes='67108864'
watch=service.removesuffix('.service')+'.path'
invocation='92b8bd7835be4dcbbb37211dc8b57597'
anchor='FwjV7At7SUUpNynvxka4otenHTc9jKY91z8pLdeuv5Z1'
first,last=98064000,98095759
end_hash='AdAcNtC3uKsXqCi4DR9wwtmJoFEewsV5nXGVoBGPpdKZ'
accounts='4R7SEkHXa1ZZxmureWFc6cTYUwY8fD7m1cMvWfU7zwyg'
cpu_set={18,19}
siblings={18,19,82,83}
memory=4<<30
disk=64<<20
success='7ad2d189f7e94e70a38c781354912448'

def run(*args):
    return subprocess.check_output(args,text=True,timeout=15)
def unit(name,*fields):
    return dict(row.split('=',1) for row in run('systemctl','show',name,'-p',','.join(fields)).splitlines())
def bound(path,digest=None,*,owner_writable=False,read_json=False):
    info=path.lstat()
    assert path.resolve(strict=True)==path and stat.S_ISREG(info.st_mode)
    assert info.st_uid==0 and info.st_nlink==1 and not info.st_mode & (0o022 if owner_writable else 0o222),path
    with path.open('rb') as f:
        data=f.read() if read_json else None
        value=hashlib.sha256(data).hexdigest() if read_json else hashlib.file_digest(f,'sha256').hexdigest()
        after=os.fstat(f.fileno())
    assert os.path.samestat(info,after) and info.st_ctime_ns==after.st_ctime_ns
    assert digest is None or value==digest,path
    if read_json:
        return json.loads(data)
    return {'path':str(path),'sha256':value}
def checked(ref,*,owner_writable=False):
    p=Path(ref['path'])
    return bound(p,ref['sha256'],owner_writable=owner_writable,read_json=True)
def exact(path,digest=None):
    return bound(path,digest,read_json=True)
def save(path,row):
    with path.open('x') as f:
        json.dump(row,f,indent=2,sort_keys=True);f.write('\n');f.flush()
        os.fchmod(f.fileno(),0o400);os.fsync(f.fileno())
    fd=os.open(path.parent,os.O_DIRECTORY);os.fsync(fd);os.close(fd)
    return bound(path)
def drain(name):
    row=unit(name,'ActiveState','MainPID','ControlGroup','Job')
    assert row=={'ActiveState':'inactive','MainPID':'0','ControlGroup':'','Job':''},(name,row)
    assert not Path('/sys/fs/cgroup/system.slice',name).exists()
    return row
def drained_timer(name):
    row=unit(name,'ActiveState','Job')
    assert row=={'ActiveState':'inactive','Job':''},(name,row)
    return row
def process_ticks(pid):
    return int(Path('/proc',pid,'stat').read_text().rsplit(') ',1)[1].split()[19])

def fit(launched, preview):
    booking_ref=bound(booking,'5a8aac7c7db6f2a871aa3f6b05288fe51ab6b1ba41c595566436c9f47a4c3033')
    original=checked(booking_ref)
    prefix='horizon-foundation-seven-lane-v'
    sample=max((p for p in diagnostics.glob(prefix+'*/completion.json') if p.parent.name.removeprefix(prefix).isdigit()),
               key=lambda p:int(p.parent.name.removeprefix(prefix)))
    sample_ref=bound(sample)
    fleet_ref=checked(sample_ref)['fleet']
    assert Path(fleet_ref['path'])==sample.parent/'fleet.json'
    fleet=checked(fleet_ref,owner_writable=True)
    assert (fleet['first_epoch'],fleet['last_epoch'])==(201,300)
    assert 0<=time.time()-fleet['recorded_unix_seconds']<=1800
    accepted={owner['Id']:owner for r in fleet['active'] if (owner:=r.get('producer') or r.get('unit'))}
    replay229=exact(peer229/'cadence-registration.json','1c30ac14059f8543a7563c6f1345f8bb892ac55db21b1266ee38719e11db2c59')
    unit229=replay229['unit']
    control229='qa-229-hourly-98947168-scratch96-controller-v1.service'
    closed229=(peer229/'terminal.json').is_file()
    if closed229:
        ended=exact(peer229/'terminal.json')
        assert ended['invocation_id']==replay229['invocation_id'] and ended['guard_drained']
        for peer in (unit229,control229,'horizon-229-hourly-transaction-demotion-98947168-scratch96-protective-v1.service'):
            drain(peer)
        drained_timer('horizon-229-hourly-transaction-demotion-98947168-scratch96-protective-v1.timer')
    expected=set(original['owners'])
    if not closed229: expected.add(unit229)
    if not preview:
        expected.remove(producer)
        accepted.pop(producer,None)
    if closed229:
        accepted.pop(unit229,None)
    assert set(accepted)==expected,sorted(set(accepted)^expected)
    fields=('Id','ActiveState','InvocationID','MainPID','ControlGroup','AllowedCPUs','MemoryMax','MemorySwapMax','MemoryCurrent')
    owners={}
    growth=0
    for name,row in accepted.items():
        current=unit(name,*fields)
        assert current['ActiveState']=='active' and current['MemorySwapMax']=='0'
        assert all(current[k]==row[k] for k in fields[:5]),name
        if name in original['owners']:
            old=original['owners'][name]
            assert all(current[k]==old['systemd'][k] for k in ('Id','InvocationID','MainPID','ControlGroup','AllowedCPUs','MemoryMax')),name
            assert old['process_start_ticks']==process_ticks(current['MainPID'])
            growth+=max(0,old['memory_current_bytes']-int(current['MemoryCurrent']))
        else:
            assert current['InvocationID']==replay229['invocation_id'] and current['MemoryMax']==str(128<<30)
        owners[name]=current
    support={}
    if preview:
        support[supervisor]='888e4a1b21924298b4d7f4d92fbf7433'
    if not closed229:
        support[control229]='a41fe7f31e8f42b980253a2b1396d59c'
    for name,iid in support.items():
        current=unit(name,*fields)
        assert current['ActiveState']=='active' and current['InvocationID']==iid
        assert current['MemoryMax']==str(512<<20) and current['MemorySwapMax']=='0'
        owners[name]=current
    timers={g['timer']:g['timer_invocation_id'] for g in original['periodic_guards'].values()}
    if not preview:
        del timers[guard+'.timer']
    if not closed229:
        start=checked(replay229['startup_release'])
        timers[start['timer']['Id']]=start['timer']['InvocationID']
    for name,iid in timers.items():
        assert unit(name,'ActiveState','InvocationID')=={'ActiveState':'active','InvocationID':iid},name
    raw=run('systemctl','list-units','--type=service','--state=running,activating','--plain','--no-legend','--no-pager')
    actors={r.split()[0] for r in raw.splitlines() if r.startswith(('horizon-','foundation-','archive-','jetstreamer-','qa-'))}
    assert actors-{name.removesuffix('.timer')+'.service' for name in timers}==set(owners),(actors,set(owners))
    other=unit('epoch229-98947168-private-verification-v1.service','ActiveState','InvocationID','MemoryMax','MemorySwapMax')
    overlap=0
    if other['ActiveState'] in ('active','activating'):
        proof=exact(peer229.parent/'horizon229-98947168-scratch96-overlap-tools-v1/verification/admission.json')
        assert proof['invocation']==other['InvocationID'] and proof['private']
        assert other['MemoryMax']==str(3<<30) and other['MemorySwapMax']=='0'
        overlap=3<<30
    for core in cpu_set:
        assert Path(f'/sys/devices/system/cpu/cpu{core}/topology/thread_siblings_list').read_text().strip()==f'{core},{core+64}'
    for task in Path('/proc').glob('[0-9]*/task/[0-9]*'):
        try:
            if not (task/'cmdline').read_bytes(): continue
            mask=os.sched_getaffinity(int(task.name))
            if len(mask)==os.cpu_count() or mask.isdisjoint(siblings): continue
            assert not preview and f'/system.slice/{service}' in (task/'cgroup').read_text().splitlines()[0],task
        except (FileNotFoundError,ProcessLookupError):
            pass
    cap=original['capacity']
    avail=int(re.search(r'^MemAvailable:\s+(\d+) kB$',Path('/proc/meminfo').read_text(),re.M)[1])*1024
    fs=os.statvfs('/home/ubuntu')
    margins={'hard_ram_bytes':cap['host_total_memory_bytes']-cap['required_hard_memory_bytes']-memory-overlap,
             'remaining_ram_bytes':avail-cap['required_remaining_memory_bytes']-growth-memory-overlap,
             'protected_home_bytes':fs.f_bavail*fs.f_frsize-cap['required_disk_bytes']-disk}
    assert min(margins.values())>=0,margins
    return {'accepted_sample':sample_ref,'conserved_capacity':booking_ref,'owners':owners,'guard_timers':timers,
            'margins':margins,'retained_all_prior_reservations':True,'concurrent_verification_bytes':overlap}

assert os.geteuid()==0 and __debug__
os.umask(0o077)
launch_ref=bound(state/'launch.json','fc45f4e63cceef3dcbc46120f68cbe6b73b50f910b098e87bacc8cc37aa62200')
launched=checked(launch_ref)
assert launched['unit']==producer and launched['invocation_id']==invocation
src=exact(base/'horizon227-checkpoint-98095759-source-v1/source.json')
edge=src['independently_finalized']
prev=checked(edge['98063999'])['result']
next_=checked(edge['98064000'])['result']
ending=checked(edge['98095759'])['result']
assert prev['blockhash']==next_['previousBlockhash']==anchor and next_['parentSlot']==first-1
assert ending['blockhash']==src['ending_checkpoint']['last_blockhash']==end_hash
assert src['ending_checkpoint']['accounts_hash']==accounts
reader_ref=bound(reader,'90219d1039c9ece9d9ac04ba3b611f6719bb41ce66e676e0ca3a56c19e6f5230')
output_path,=(Path(s.removeprefix('--horizon-output=')) for s in launched['argv'] if s.startswith('--horizon-output='))
if sys.argv[1:]==['--check-pending']:
    assert not (state/'terminal.json').exists() and not (work/'admission.json').exists()
    assert unit(producer,'InvocationID','MainPID','ActiveState')=={
        'InvocationID':invocation,'MainPID':str(launched['main_pid']),'ActiveState':'active'}
    print(json.dumps({'terminal':str(state/'terminal.json'),'preview':fit(launched,True)['margins']}))
    sys.exit(0)
assert sys.argv[1:]==[]
assert Path('/proc/self/cgroup').read_text().strip()==f'0::/system.slice/{service}'
iid=os.environ['INVOCATION_ID']
assert os.environ['RUST_MIN_STACK']==reader_stack_bytes
assert unit(service,'InvocationID','MemoryMax','MemorySwapMax','AllowedCPUs')=={
    'InvocationID':iid,'MemoryMax':str(memory),'MemorySwapMax':'0','AllowedCPUs':'18-19'}
run('systemctl','stop',watch)
terminal_ref=bound(state/'terminal.json');terminal=checked(terminal_ref)
assert terminal['launch']==launch_ref and terminal['invocation_id']==invocation
assert terminal['producer_drained'] and terminal['guard_drained'] and not terminal['publication_authorized']
if not terminal['terminal_checkpoint_verified'] or terminal['protective_stop'] is not None:
    print(json.dumps(save(work/'blocked.json',{'terminal':terminal_ref,'publication_authorized':False})))
    sys.exit(1)
assert terminal['exit_status']==0 and terminal['terminal_blockhash']==end_hash and terminal['terminal_accounts_hash']==accounts
limit=time.monotonic()+25
while unit(supervisor,'ActiveState')['ActiveState']!='inactive' and time.monotonic()<=limit:
    time.sleep(0.25)
closed={name:drain(name) for name in (producer,supervisor,guard+'.service')}
closed[guard+'.timer']=drained_timer(guard+'.timer')
events=run('journalctl','-b','--no-pager','-o','json','_PID=1','_UID=0',
           f'UNIT={producer}',f'INVOCATION_ID={invocation}',f'MESSAGE_ID={success}')
event,=map(json.loads,events.splitlines())
assert event['UNIT']==producer and event['INVOCATION_ID']==invocation
archive=bound(output_path,terminal['private_output']['sha256'])
assert archive==terminal['private_output'] and 0<output_path.stat().st_size<=12<<30
argv=[str(reader),str(output_path),'--full','--anchor',str(first-1),anchor,'--expected-terminal',str(last),end_hash,'--threads','1']
with control.open('rb') as lock:
    deadline=time.monotonic()+45
    while True:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            break
        except BlockingIOError:
            if time.monotonic()>=deadline:
                raise
            time.sleep(0.5)
    placement=fit(launched,False)
    admission=save(work/'admission.json',{'phase':'227-private-poh','invocation':iid,'archive':archive,
        'terminal':terminal_ref,'reader':reader_ref,'argv':argv,'fit':placement,'publication_authorized':False})
log=work/'full-poh.log'
with log.open('xb') as f:
    proc=subprocess.run(argv,stdout=f,stderr=subprocess.STDOUT,timeout=1700)
    f.flush();os.fchmod(f.fileno(),0o400);os.fsync(f.fileno())
assert proc.returncode==0
out=log.read_text()
assert re.search(r'^  slot frames visited:\s+31,760$',out,re.M)
assert re.search(r'^  PoH recompute: [0-9,]+ OK, 0 mismatched$',out,re.M)
assert f'CANONICAL TERMINAL OK: expected slot={last} blockhash={end_hash}' in out
assert bound(output_path)==archive and bound(state/'terminal.json')==terminal_ref
print(json.dumps(save(work/'verification.json',dict(schema='foundation-epoch227-98095759-private-full-poh-v1',
    recorded_at_utc=datetime.now(timezone.utc).isoformat(),epoch=227,invocation_id=iid,replay_invocation=invocation,
    predecessor_launch=launch_ref,terminal=terminal_ref,archive=archive,reader=reader_ref,log=bound(log),
    admission=admission,drained=closed,pid1=event,slots=[first,last],positions=last-first+1,
    full_poh_verified=True,terminal_blockhash=end_hash,publication_authorized=False))))
