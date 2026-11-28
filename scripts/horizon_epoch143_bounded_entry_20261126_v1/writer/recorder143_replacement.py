"""Transfer the enrolled passive recorder to a second unit for the same epoch 143 producer."""
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import sys
import time

ROOT = Path('/var/lib/jetstreamer/horizon_runtime_data')
BASE = ROOT/'epoch143-third-hourly-20261128-v1'
RETRY = BASE/'guard-retry-v2'
OLD = RETRY/'terminal-capture-v1'
OUT = RETRY/'terminal-capture-v2'
DEPLOY = RETRY/'recorder-replacement-v2'
SCRIPT = DEPLOY/'recorder143_replacement.py'
WATCH = ROOT/'epoch143-first-hourly-20261127-v1/terminal-capture-tools-v1/epoch141-hourly-exit.py'
PRODUCER = 'horizon-qualify-143-third-hourly-20261128-v1.service'
PRIOR = 'horizon-capture-143-third-hourly-exit-20261128-v1.service'
UNIT = 'horizon-capture-143-third-hourly-exit-20261128-v2.service'
IID = '41c5ecff798649b58ca2c8a2fdd9971e'
PID = 1506191
TICKS = 423563821
START = '4235638232065'
CAPS = dict(memory=48 << 20, home=1 << 20, cpu=50_000)
LOCK = Path('/run/horizon-epoch171-to136-g1.operation.lock')
PROPS = ('MemoryMax=48M', 'MemorySwapMax=0', 'CPUQuota=5%', 'TasksMax=16', 'Restart=no',
         'RuntimeMaxSec=8h', 'PrivateTmp=yes', 'PrivateNetwork=yes', 'ProtectSystem=strict',
         'ProtectHome=read-only', 'NoNewPrivileges=yes', 'UMask=0077', 'ReadWritePaths='+str(OUT))
COMMAND = ['/usr/bin/python3', '-IB', str(SCRIPT), 'capture']


def pin(path, digest):
    return dict(path=str(path), sha256=digest)


ARM = pin(OLD/'ARMED.json', '6f27b37b1b39ccbc1ca1381053a8679586d40da9324bfea52c201af53e882bec')
STOP = pin(OLD/'PASSIVE_COLLECTOR_STOPPED_FOR_V54.json', '52bfe0190fa5cb497d24961527b24e74027b736ee281a33a7b3445f0f9948740')
BOOK = pin(OLD/'CAPTURE_PRICE_1795894323696444605.json', '29d8110689af1dbe2254c3f9a744644e87f38b794801404dcd0f6da5c1396682')
ACTOR = pin(RETRY/'HELD_OWNER.json', 'cc467f425f1cfa66eeb8eb1e0762a869ec8d90dc7a6fb298b077d6a6a34bfb65')
WATCHER = pin(WATCH, 'c3fcbcecd064601335b3b50638f9b9b2bae70eab73ce87339acac934c273eafb')
SUPPORT = pin(WATCH.with_name('epoch140-accept-suffix.py'), '4a2312f417cfdaaad8da47bef77ef33b158f7ae62628ad269c76ff5ee0d4a4d2')
CONTRACT = pin(BASE/'contract-v2/LAUNCH_PROFILE.json', '3fa9a2627b30442c69cec0c7741bc4bc9a7b57a02dee33927eec2832418b0d0e')


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def reference(path):
    path = Path(path)
    s = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and
         s.st_uid == 0 and not s.st_mode & 0o222, 'unsealed epoch 143 recorder input '+str(path))
    with path.open('rb') as src:
        digest = hashlib.file_digest(src, 'sha256').hexdigest()
    return pin(path, digest)


def load(binding):
    path = Path(binding['path'])
    need(reference(path) == binding, 'changed epoch 143 recorder input '+str(path))
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == binding['sha256'], 'unstable recorder input')
    return json.loads(raw)


def scope():
    return dict(schema='horizon-143-third-replacement-exit-scope-v2', interval=3, last_slot=61_801_662,
                producer=PRODUCER, invocation=IID, pid=PID, start_ticks=TICKS, monotonic_start=START,
                actor=ACTOR, contract=CONTRACT, previous_unit=PRIOR, previous_arm=ARM, previous_stop=STOP,
                paid=BOOK, retired_invocation='c5cf46ede61a4aa5b4ff051a8f49bffd', watcher=WATCHER,
                support=SUPPORT, unit=UNIT, destination=str(OUT), command=COMMAND, properties=list(PROPS),
                allocation=CAPS, read_only_observation=True, publication_authorized=False)


def frozen():
    binding = reference(DEPLOY/'SCOPE.json')
    need(load(binding) == scope(), 'different replacement recorder contract')
    receipt = reference(DEPLOY/'deployment-seal-receipt.json')
    seal = load(receipt)
    members = {m['name']: m['sha256'] for m in seal['members']}
    here = Path(__file__).read_bytes()
    need(seal['destination'] == str(DEPLOY) and not seal['publication_authorized'] and
         members['SCOPE.json'] == binding['sha256'] and
         members[SCRIPT.name] == reference(SCRIPT)['sha256'] == hashlib.sha256(here).hexdigest() and
         reference(WATCH) == WATCHER and reference(Path(SUPPORT['path'])) == SUPPORT,
         'different enrolled or deployed watcher source')
    return binding, receipt


def system(unit, keys):
    q = subprocess.run(['/usr/bin/systemctl', 'show', '--all', unit, '-p', ','.join(keys)],
                       capture_output=True, text=True, timeout=15)
    props = dict(line.split('=', 1) for line in q.stdout.splitlines())
    need(q.returncode in (0,4) and set(props) == set(keys) and props['Id'] == unit, 'incomplete native state '+unit)
    return props


def retired(prior):
    closure = load(STOP)
    old = load(ARM)
    who = old['actor']
    need(not prior['active'] and prior['unit'] == PRIOR and prior['armed'] == ARM and prior['booking'] == BOOK and
         all(prior[k] == v for k, v in CAPS.items()) and
         closure['armed'] == ARM and closure['producer_mutated'] is False and closure['producer'] == closure['producer_after']
         and closure['producer']['InvocationID'] == IID and closure['collector']['Id'] == PRIOR
         and closure['collector']['InvocationID'] == prior['invocation'] == old['watcher_invocation']
         == 'c5cf46ede61a4aa5b4ff051a8f49bffd' and closure['collector_after']['MainPID'] == '0'
         and closure['collector_after']['ActiveState'] == 'inactive' and not closure['collector_after']['ControlGroup']
         and old['bindings']['booking'] == BOOK and old['bindings']['actor'] == ACTOR and load(ACTOR) == who
         and (who['unit'], who['producer_invocation_id'], who['producer_pid'], who['start_ticks']) ==
             (PRODUCER,IID,PID,TICKS) and who['contract'] == CONTRACT and old['native']['ExecMainStartTimestampMonotonic'] == START
         and not (Path('/sys/fs/cgroup/system.slice')/PRIOR).exists(),
         'original recorder, charge or producer changed')
    for name in (PRIOR, UNIT):
        timer = system(name.removesuffix('.service')+'.timer', ('Id','ActiveState','Job','Triggers'))
        need(timer['ActiveState'] == 'inactive' and not timer['Job'] and not timer['Triggers'], 'unexpected recorder timer')
    return old


def command_state():
    return system(UNIT, ('Id','ActiveState','SubState','MainPID','ControlPID','ControlGroup','InvocationID',
                         'Job','MemoryMax','MemorySwapMax','CPUQuotaPerSecUSec','TasksMax','Restart','RuntimeMaxUSec'))


def identity(pid):
    directory = Path('/proc')/str(pid)
    return int((directory/'stat').read_text().rsplit(') ',1)[1].split()[19]), (directory/'cgroup').read_text().strip()


def check_process(state):
    pid = int(state['MainPID'])
    group_name = '/system.slice/'+UNIT
    group = Path('/sys/fs/cgroup'+group_name)
    need(pid > 1 and state['ActiveState'] == 'active' and state['SubState'] == 'running' and state['ControlPID'] == '0'
         and state['ControlGroup'] == group_name and not state['Job'] and re.fullmatch('[0-9a-f]{32}',state['InvocationID'])
         and tuple(state[k] for k in ('MemoryMax','MemorySwapMax','CPUQuotaPerSecUSec','TasksMax','Restart','RuntimeMaxUSec'))
         == (str(CAPS['memory']),'0','50ms','16','no','8h'), 'unexpected replacement recorder state or limits')
    proc = Path('/proc')/str(pid)
    before = identity(pid)
    need(before[1] == '0::'+group_name and [os.fsdecode(arg) for arg in (proc/'cmdline').read_bytes().split(b'\0')[:-1]] == COMMAND
         and (proc/'exe').samefile('/usr/bin/python3') and str(pid) in (group/'cgroup.procs').read_text().split()
         and (group/'memory.max').read_text().strip() == str(CAPS['memory']) and (group/'memory.swap.max').read_text().strip() == '0'
         and (group/'memory.swap.current').read_text().strip() == '0' and (group/'pids.max').read_text().strip() == '16'
         and (group/'cpu.max').read_text().split() == ['5000','100000'], 'different native recorder process, argv or cgroup')
    return proc, before


def read_intent(scope_ref, seal):
    ref = reference(OUT/'INTENT.json')
    intent = load(ref)
    need(intent['scope'] == scope_ref and intent['operator'] == seal and intent['prior_arm'] == ARM
         and intent['prior_stop'] == STOP and intent['unit'] == UNIT and intent['actor'] == ACTOR
         and intent['command'] == COMMAND and intent['properties'] == list(PROPS) and not intent['publication_authorized']
         and intent['boot_id'] == Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
         'different passive recorder intent')
    booking = load(intent['booking'])
    need(booking['fits'] and booking['unit'] == UNIT and booking['paid'] == BOOK and booking['scope'] == scope_ref
         and booking['single_reservation'] == CAPS and booking['operator'] == seal and not booking['additional_resource_credit']
         and Path(intent['booking']['path']).parent == OUT and Path(booking['roster']['path']).parent == OUT
         and reference(Path(booking['roster']['path'])) == booking['roster']
         and booking['home_after'] >= 0 and booking['ram_after'] >= 0 and booking['cpu_after'] >= 0
         and booking['guard']['invocation_id'] == IID and booking['guard']['plan'] == load(ACTOR)['guard_plan'],
         'different replacement recorder admission')
    return ref, intent


def bindings(old, scope_ref, seal, intent_ref, intent):
    return dict(old['bindings'], previous_arm=ARM, previous_stop=STOP, replacement_scope=scope_ref,
                replacement_operator=seal, replacement_intent=intent_ref, booking=intent['booking'])


def requested(ref, intent):
    record = reference(OUT/'START_REQUESTED.json')
    data = load(record)
    need(data['intent'] == ref and data['unit'] == UNIT and data['provider'] == load(intent['booking'])['provider']
         and min(data['home_after'], data['ram_after']) >= 0, 'unexpected native start request')
    return record


def checked_proof(proof, old, bound, invocation):
    actual = proof['native']
    need(proof['schema'] == 'horizon-143-first-hourly-native-exit-armed-v1' and proof['actor'] == old['actor']
         and proof['bindings'] == bound and proof['pidfd_bound'] is True and proof['unit_reference_held'] is True
         and proof['publication_authorized'] is False and proof['watcher_invocation'] == invocation
         and actual['InvocationID'] == IID and actual['Id'] == PRODUCER and actual['ActiveState'] == 'active'
         and actual['MainPID'] == actual['ExecMainPID'] == str(PID) and actual['ExecMainStartTimestampMonotonic'] == START
         and actual['RuntimeMaxUSec'] == '8h' and actual['CollectMode'] == 'inactive', 'foreign recorder proof')


def validate_terminal(end, arm_ref, old, bound):
    native = end['properties']
    need(end['schema'] == 'horizon-143-first-hourly-native-exit-v1' and end['actor'] == old['actor']
         and end['bindings'] == bound and end['armed'] == arm_ref and end['publication_authorized'] is False
         and native['Id'] == PRODUCER and native['InvocationID'] == IID and native['ExecMainPID'] == str(PID)
         and native['MainPID'] == native['ControlPID'] == '0' and native['ActiveState'] in ('failed','inactive')
         and native['ExecMainStartTimestampMonotonic'] == START and int(native['ExecMainExitTimestampMonotonic']) > int(START)
         and int(native['ExecMainCode']) > 0, 'bad native terminal identity')
    return native


def status(owner, prior):
    """Use with the existing recorder_status(owner) result; charge_recorder still runs exactly once."""
    old = retired(prior)
    scope_ref, seal = frozen()
    state = command_state()
    answer = dict(prior, unit=UNIT, previous_unit=PRIOR, previous_arm=ARM, scope=scope_ref, operator=seal,
                  active=False, invocation=None, armed=None, phase='standby')
    idle = state['ActiveState'] in ('inactive','failed')
    if idle:
        need(state['MainPID'] == state['ControlPID'] == '0' and not state['ControlGroup'] and not state['Job']
             and not (Path('/sys/fs/cgroup/system.slice')/UNIT).exists(), 'replacement recorder still draining')
    if not os.path.lexists(OUT/'INTENT.json'):
        need(idle and all(not os.path.lexists(OUT/p) for p in ('PREFLIGHT.json','ARMED.json','PID1_EXIT.json')),
             'replacement recorder lacks its booking')
        return answer
    intref, intent = read_intent(scope_ref, seal)
    bound = bindings(old,scope_ref,seal,intref,intent)
    answer.update(intent=intref, replacement_booking=intent['booking'], phase='booked')
    arm_path = OUT/'ARMED.json'
    preflight = OUT/'PREFLIGHT.json'
    iid = None
    if os.path.lexists(arm_path):
        arm_ref, first = reference(arm_path), reference(preflight)
        armed = load(arm_ref)
        iid = armed['watcher_invocation']
        need(re.fullmatch('[0-9a-f]{32}', iid) and iid != old['watcher_invocation'], 'wrong replacement invocation')
        checked_proof(load(first),old,bound,iid)
        checked_proof(armed,old,dict(bound,preflight=first),iid)
        answer.update(armed=arm_ref,preflight=first,invocation=iid)
    if os.path.lexists(OUT/'PID1_EXIT.json'):
        end_ref = reference(OUT/'PID1_EXIT.json')
        native = validate_terminal(load(end_ref),answer['armed'],old,dict(bound,preflight=answer['preflight']))
        answer.update(terminal=end_ref,producer_result=native['Result'],phase='terminal')
        if idle:
            return answer
    if idle:
        need(not iid, 'replacement recorder disappeared before native exit')
        return answer
    proc, before = check_process(state)
    pid = int(state['MainPID'])
    need(iid is None or iid == state['InvocationID'], 'reused replacement unit')
    requested(intref,intent)
    fds = [] if not iid or answer['phase'] == 'terminal' else [
        fd for fd in (proc/'fd').iterdir() if str(fd.readlink()) == 'anon_inode:[pidfd]']
    if answer['phase'] == 'terminal':
        need(iid == state['InvocationID'], 'foreign recorder after exit')
    elif owner and owner['iid'] == IID and owner['actor'] == ACTOR and owner['phase'] == 'released':
        need(identity(PID) == (TICKS,'0::/system.slice/'+PRODUCER), 'foreign producer PID')
        if iid:
            need(len(fds) == 1 and re.search(r'^Pid:\s*'+str(PID)+r'$',(proc/'fdinfo'/fds[0].name).read_text(),re.M)
                 and (Path('/sys/fs/cgroup'+state['ControlGroup'])/'cgroup.procs').read_text().split() == [str(pid)],
                 'recorder lacks its own unique pinned producer pidfd')
        else:
            need(time.monotonic()-before[0]/os.sysconf('SC_CLK_TCK') < 35, 'native recorder did not attach on time')
        answer['phase'] = 'observing' if iid else 'preflight'
    else:
        # During PID1 exit the sealed watcher retains its unit reference for at most ten seconds.
        native = system(PRODUCER, ('Id','InvocationID','ExecMainPID','ExecMainStartTimestampMonotonic','ExecMainExitTimestampMonotonic'))
        end = int(native['ExecMainExitTimestampMonotonic'])
        need(iid and native['InvocationID'] == IID and native['ExecMainPID'] == str(PID)
             and native['ExecMainStartTimestampMonotonic'] == START and int(START) < end
             and 0 <= time.monotonic()-end/1e6 < 12 and len(fds) == 1
             and re.search(r'^Pid:\s*-1$',(proc/'fdinfo'/fds[0].name).read_text(),re.M),
             'unproven observer after producer exit')
        answer['phase'] = 'settling'
    need(before == identity(pid), 'replacement PID changed during census')
    return dict(answer,active=True,pid=pid,start_ticks=before[0],target_pid=PID,invocation=state['InvocationID'])


def capture():
    """Enter only through the exact capped replacement service and the priced root-owned intent."""
    scope_ref, seal = frozen()
    ref, record = read_intent(scope_ref,seal)
    requested(ref,record)
    state = command_state()
    check_process(state)
    need(os.geteuid() == 0 and state['MainPID'] == str(os.getpid()) and state['InvocationID'] == os.environ['INVOCATION_ID']
         and identity(PID) == (TICKS,'0::/system.slice/'+PRODUCER) and not os.path.lexists(OUT/'ARMED.json'),
         'wrong capture process or actor')
    old = load(ARM)
    w = runpy.run_path(str(WATCH))
    w['suffix'].AUTHORITY = OUT
    expected = dict(RuntimeMaxUSec='8h',ExecMainStartTimestampMonotonic=START)
    initial = bindings(old,scope_ref,seal,ref,record)
    check = w['capture'](PRODUCER,old['actor'],initial,expected,OUT,'check',epoch=143)
    checked_proof(check,old,initial,state['InvocationID'])
    w['suffix'].persist(OUT/'PREFLIGHT.json',check)
    bound = dict(initial,preflight=reference(OUT/'PREFLIGHT.json'))
    result = w['capture'](PRODUCER,old['actor'],bound,expected,OUT,'capture',epoch=143)
    validate_terminal(result,reference(OUT/'ARMED.json'),old,bound)


if __name__ == '__main__':
    need(sys.argv[1:] == ['capture'], 'expected capture')
    capture()
