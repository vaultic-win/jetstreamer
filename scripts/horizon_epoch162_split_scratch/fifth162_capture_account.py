"""Census and reserve the exact already-armed fifth 162 terminal collector."""
from pathlib import Path
import hashlib
import json
import os
import re
import stat
import subprocess

RT = Path('/var/lib/jetstreamer/horizon_runtime_data')
F = RT/'epoch162-fifth-replay-20261128-v3'
D = F/'fifth-exit-capture-v1'
UNIT = 'horizon-capture-162-fifth-exit-20261128-v1.service'
PRODUCER = 'horizon-qualify-162-fifth-replay-20261128-v3.service'
IID = '6d470ad4f6ed423792da4b4008f10c8c'
PRODUCER_IID = 'd9549a048bdc4673947294053acf3826'
GROUP = '/horizonaudit.slice/'+UNIT
PID, TICKS = 1797006, 425266610
PARENT, PARENT_TICKS = 1724230, 424871647
RAM, HOME, CPU = 64<<20, 2<<20, 50_000
FIELDS = 'Id,InvocationID,ActiveState,SubState,MainPID,ControlPID,ControlGroup,MemoryMax,MemorySwapMax,CPUQuotaPerSecUSec,Job'
ARM = dict(path=str(D/'ARMED.json'),sha256='bad3f576549546651cffd9d3cd2f1fc5a0c91896240cf2fbac5b2883c75377c8')
BOOK = dict(path=str(D/'BOOKING_1795906001349756110.json'),sha256='5f359c0b904a68904689d693e4e7889febfc191aee8329f61e4b7705a3730ee2')
BOUND = dict(path=str(D/'NATIVE_WATCHER_BOUND.json'),sha256='6faa03f6d01ed6d8c219078bab014f19c348b29afb51b5359844d35351878007')
PREFLIGHT = dict(path=str(D/'PREFLIGHT.json'),sha256='1892bb009a8e3584e3d2027c2c1266547fb062fffb23ba3de208bc35cd56e4bc')
HELD = dict(path=str(F/'split-v1/HELD_OWNER.json'),sha256='b76fb538e49a85004c26ebffd8a9b89ebf14a0b294d9e332cef18762b38394bf')
OPERATOR = dict(path=str(F/'FIFTH_EXIT_OPERATOR_V1.json'),sha256='2914ed432a8eab36e441b185e9a0a26c8a10ac5b6fc5270a44b627d0ae69eecb')


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def frozen(path, wanted=None):
    p = Path(path)
    s = p.lstat()
    need(p.resolve(strict=True)==p and stat.S_ISREG(s.st_mode) and s.st_uid==0 and not s.st_mode&0o222 and s.st_nlink==1,
         'foreign fifth capture evidence '+str(p))
    data = p.read_bytes()
    ref = dict(path=str(p),sha256=hashlib.sha256(data).hexdigest())
    need(wanted is None or ref==wanted, 'changed fifth capture evidence '+str(p))
    return data,ref


def read(ref):
    return json.loads(frozen(ref['path'],ref)[0])


def state():
    arm,book,bound,check,who,op = map(read,(ARM,BOOK,BOUND,PREFLIGHT,HELD,OPERATOR))
    seal = read(op['package'])
    prog = F/'fifth-exit-operator-v1/capture.py'
    need(len(seal['members'])==1 and seal['destination']==str(prog.parent)
         and frozen(prog)[1]['sha256']==seal['members'][0]['sha256']==op['source']['sha256']
         and bound['armed']==ARM and bound['booking']==BOOK and bound['preflight']==PREFLIGHT
         and check['foreign_start_ticks_refused'] and check['native']['bindings']==arm['bindings'] and arm['actor']==who
         and arm['bindings']['booking']==BOOK and arm['bindings']['held']==HELD and arm['bindings']['exit_operator']==OPERATOR
         and arm['unit_reference_held'] and arm['pidfd_bound'] and arm['watcher_invocation']==bound['native']['InvocationID']==IID
         and book['fits'] and book['watcher']==dict(ram=RAM,cpu=CPU,home=HOME) and book['intended_unit']==UNIT
         and who['producer_invocation_id']==PRODUCER_IID and who['producer_unit']==PRODUCER and who['producer_pid']==PARENT
         and who['start_ticks']==PARENT_TICKS and who['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
         'different fifth capture contract')
    group = Path('/sys/fs/cgroup'+GROUP)
    q = subprocess.run(['/usr/bin/systemctl','show','--all',UNIT,'-p',FIELDS],capture_output=True,text=True,timeout=15)
    native = dict(l.split('=',1) for l in q.stdout.splitlines())
    need(q.returncode in (0,4) and native['Id']==UNIT and set(native)==set(FIELDS.split(',')), 'incomplete fifth capture manager')
    proof = dict(unit=UNIT,invocation=IID,producer=HELD,armed=ARM,booking=BOOK,operator=OPERATOR,preflight=PREFLIGHT)
    end = None
    if (D/'PID1_EXIT.json').exists():
        raw,end = frozen(D/'PID1_EXIT.json')
        data = json.loads(raw)
        last = data['properties']
        need(data['armed']==ARM and data['actor']==who and data['bindings']==arm['bindings'] and last['Id']==PRODUCER and
             last['InvocationID']==PRODUCER_IID and last['ExecMainPID']==str(PARENT) and last['MainPID']==last['ControlPID']=='0'
             and last['ExecMainStartTimestampMonotonic']==arm['native']['ExecMainStartTimestampMonotonic']
             and int(last['ExecMainExitTimestampMonotonic'])>int(last['ExecMainStartTimestampMonotonic']) and
             last['ActiveState'] in ('inactive','failed'), 'foreign captured fifth exit')
    if native['ActiveState'] in ('failed','inactive'):
        need(end and not group.exists() and native['MainPID']==native['ControlPID']=='0' and not native['Job']
             and native['InvocationID'] in ('',IID), 'fifth collector disappeared without its native exit')
        return dict(proof,phase='drained',terminal=end,native_active=False)
    need(native['ActiveState']=='active' and native['SubState']=='running' and native['InvocationID']==IID and native['MainPID']==str(PID)
         and native['ControlGroup']==GROUP and native['ControlPID']=='0' and not native['Job'] and native['MemoryMax']==str(RAM)
         and native['MemorySwapMax']=='0' and native['CPUQuotaPerSecUSec']=='50ms', 'foreign active fifth capture')
    proc = Path('/proc')/str(PID)
    need((proc/'cgroup').read_text().strip()=='0::'+GROUP and int((proc/'stat').read_text().rsplit(') ',1)[1].split()[19])==TICKS
         and (proc/'cmdline').read_bytes().split(b'\0')==[os.fsencode(s) for s in ('/usr/bin/python3','-IB',prog,'capture',BOOK['path'],'')]
         and (group/'memory.max').read_text().strip()==str(RAM) and (group/'memory.swap.max').read_text().strip()=='0'
         and (group/'cpu.max').read_text().split()==['5000','100000'] and str(PID) in (group/'cgroup.procs').read_text().split(),
         'different fifth capture cgroup, command or process')
    if end:
        return dict(proof,phase='collecting',terminal=end,native_active=True)
    descriptors = [f for f in (proc/'fd').iterdir() if str(f.readlink())=='anon_inode:[pidfd]']
    need(len(descriptors)==1 and re.search(r'^Pid:\s*'+str(PARENT)+r'$',(proc/'fdinfo'/descriptors[0].name).read_text(),re.M)
         and (Path('/proc')/str(PARENT)/'cgroup').read_text().strip()=='0::/system.slice/'+PRODUCER
         and int((Path('/proc')/str(PARENT)/'stat').read_text().rsplit(') ',1)[1].split()[19])==PARENT_TICKS,
         'fifth recorder lacks the pinned producer pidfd')
    return dict(proof,phase='observing',terminal=None,native_active=True)


def audit(core, group_name):
    core.need(group_name==UNIT,'foreign fifth recorder audit unit')
    row = state()
    core.need(row['native_active'],'fifth recorder group disappeared')
    return row


def charge(whole, earlier):
    row = state()
    need((earlier==row if earlier else row['phase']=='drained') and 'fifth162_exit_recorder' not in whole
         and whole['fifth_162_third_accounting']['owner']['invocation_id']==PRODUCER_IID, 'fifth recorder changed across roster')
    prior = whole['third143_exit_recorder']
    available_cpu = prior['remaining_donor_cpu_micros']
    # Retain the full small booking through custody and drain. Expose the remainder to existing auxiliary callers.
    remaining = available_cpu-CPU
    whole['required_home'] += HOME
    whole['required_ram'] += RAM
    whole['home_margin'] = min(whole['home_margin']-HOME,whole['available_home']-whole['required_home'])
    whole['ram_margin'] = min(whole['ram_margin']-RAM,whole['available_ram']-whole['required_ram'])
    whole['third143_exit_recorder'] = dict(prior, remaining_donor_cpu_micros=remaining)
    whole['fifth162_exit_recorder'] = dict(row,home=HOME,ram=RAM,cpu=CPU,remaining_donor_cpu_micros=remaining,
                                         previous_donor_cpu_micros=available_cpu,resource_credit_bytes=0)
    whole['fits'] = whole['fits'] and min(remaining,whole['home_margin'],whole['ram_margin'])>=0
    return whole
