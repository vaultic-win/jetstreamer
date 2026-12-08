"""Qualify the private disk-backed epoch 229 startup with an inert payload."""
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

COMPILE = Path('/var/lib/jetstreamer/horizon229-98977566-trace-compiler-v1/controls/compiler-control.py')
BASE = COMPILE.parents[2]
KIT = Path(__file__).resolve().parent
OPS = runpy.run_path(str(COMPILE))
RUN, SHOW, REF, BOUND, SEAL = (OPS[item] for item in ('run', 'show', 'ref', 'bound', 'seal'))
FIXTURE_SHA = '660f951995e3a961550c86fb149e77db1a7972e086e25ba02b002582d1cf2626'


def wait_for(path, timeout=15):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        if path.is_file():
            return path
        time.sleep(0.05)
    raise TimeoutError(str(path))


def load_runner(path):
    spec = importlib.util.spec_from_file_location('native_trace_fixture', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fit(roster, candidate, owners, guards, support):
    cpus = set(candidate['cpus'])
    physical = cpus | {cpu + 64 for cpu in cpus}
    cpu_set = OPS['cpu_set']
    for row in [*owners.values(), *guards.values(), *(entry['owner'] for entry in support.values())]:
        assert not cpu_set(row['AllowedCPUs']) & physical, row
    for cpu in cpus:
        topology = Path(f'/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list').read_text().strip()
        assert topology == f'{cpu},{cpu + 64}'
    for task in Path('/proc').glob('[0-9]*/task/[0-9]*'):
        try:
            mask = os.sched_getaffinity(int(task.name))
            assert len(mask) == os.cpu_count() or not mask & physical or not (task / 'cmdline').read_bytes(), task
        except (FileNotFoundError, ProcessLookupError):
            pass
    cap = roster['capacity']
    assert cap['fits'] and cap['protected_226_suffix_state'] == 'verified-closed' and not roster['admission_issued']
    assert cap['candidate_disk_bytes'] == cap['candidate_total_memory_bytes'] == 0
    assert cap['live_guard_floor_bytes'] == cap['guard_floor_bytes']
    resource_fs = os.statvfs(BASE)
    disk = min(cap['available_disk_bytes'], resource_fs.f_bavail * resource_fs.f_frsize)
    ram = int(re.search(r'^MemAvailable:\s+(\d+)', Path('/proc/meminfo').read_text(), re.M)[1]) * 1024
    space = cap['required_disk_bytes'] + candidate['home_bytes'] + sum(r['disk_bytes'] for r in support.values())
    memory = candidate['ram_bytes'] + sum(r['ram_bytes'] for r in support.values())
    margin = dict(home_bytes=disk-space, hard_ram_bytes=cap['host_total_memory_bytes']-cap['required_hard_memory_bytes']-memory,
                  live_ram_bytes=min(cap['available_memory_bytes'],ram)-cap['required_remaining_memory_bytes']-memory)
    assert min(margin.values()) >= 0, margin
    return margin, space


def stop_and_prove(unit, timer, service):
    active = [owner for owner in (timer, service, unit)
              if SHOW(owner, 'ActiveState')['ActiveState'] not in {'inactive', 'failed'}]
    if active:
        RUN('systemctl', 'stop', *active)
    assert SHOW(timer, 'ActiveState,Job') == dict(ActiveState='inactive', Job='')
    result = {}
    for actor in (unit, service):
        state = SHOW(actor, 'ActiveState,ControlGroup,Job,MainPID')
        assert state == dict(ActiveState='inactive', ControlGroup='', Job='', MainPID='0'), (actor, state)
        assert not (Path('/sys/fs/cgroup/system.slice') / actor).exists()
        result[actor] = state
    return result


def receipt(path, uid=1000):
    st = path.lstat()
    if st.st_uid == uid:
        os.chown(path,0,0)
        path.chmod(0o400)
    return REF(path)


def installed_copy(source, dest, digest, mode):
    assert REF(source)['sha256'] == digest
    with dest.open('xb') as out:
        out.write(source.read_bytes());out.flush()
        os.fchmod(out.fileno(),mode);os.fsync(out.fileno())
    assert REF(dest)['sha256'] == digest


def exercise(spec, admission_ref, floor):
    unit, timer = spec['unit'], spec['timer']
    service = timer.removesuffix('.timer') + '.service'
    root, state = Path(spec['private_root']), Path(spec['fixture_state'])
    assert all(SHOW(name,'LoadState')['LoadState']=='not-found' for name in (unit,timer,service))
    assert root.stat().st_dev == BASE.stat().st_dev
    tools = state/'tools';tools.mkdir(mode=0o755);tools.chmod(0o755)
    for name,item in spec['installed_tools'].items():
        installed_copy(Path(item['source']), tools/name, item['sha256'], 0o444)
    artifact = spec['inert']
    installed_copy(Path(artifact['source']),Path(artifact['target']),artifact['sha256'],0o555)
    plan = spec['runner_plan']
    plan['minimum_free_bytes'] = floor
    row, = plan['readonly_inputs'];source,target = Path(row['source']), Path(row['target'])
    with source.open('xb') as out:out.write(b'229');os.fchmod(out.fileno(),0o444)
    state_file = source.stat()
    row['stamp'] = [state_file.st_dev,state_file.st_ino,state_file.st_size,state_file.st_mtime_ns,state_file.st_ctime_ns]
    row['sha256'] = REF(source)['sha256']
    with target.open('xb') as out:os.fchmod(out.fileno(),0o444)
    runner = tools/'trace-disk-startup.py'
    code = load_runner(runner)
    assert code.scope(plan) == (root, state, timer)
    plan_ref = SEAL(state/'runner-plan.json',plan,0o444)
    ready_path = root/'receipts/startup-ready.json'
    executed = root/'receipts/inert-executed.json'
    options = [f'--property={p}' for p in spec['producer_properties']]
    started = False
    try:
        args = spec['producer_argv'][:-1]+[plan_ref['sha256']]
        RUN('systemd-run','--quiet','--service-type=exec',f'--unit={unit}',*options,'--',*args)
        started = True
        wait_for(ready_path)
        identity = code.native.producer_identity(unit)
        invocation = identity['producer_invocation_id']
        ready = json.loads(ready_path.read_bytes())
        assert not executed.exists() and not (root/'receipts/startup-consumed.json').exists()
        assert ready['producer_invocation_id'] == invocation and ready['main_pid'] == identity['main_pid']
        token = state/'startup'/invocation;token.mkdir(mode=0o755);token.chmod(0o755)
        guard = plan['guard'];assert REF(guard['path']) == guard
        gp = SEAL(state/'guard-plan.json',dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',unit=unit,
                   invocation_id=invocation,filesystem='/home/ubuntu',minimum_free_bytes=floor,worker_root=str(root),
                   maximum_worker_vmas=3_500_000,maximum_root_physical_bytes=spec['fixture_guard_tree_bytes'],
                   receipt_directory=str(state/'guard-receipts')))
        guard_opts = [f'--property={p}' for p in spec['guard_properties']]
        RUN('systemd-run','--quiet','--unit='+service,'--on-active=1s','--on-unit-inactive=5s',
            '--timer-property=AccuracySec=100ms',*guard_opts,'--',guard['path'],gp['path'],
            '--plan-sha256',gp['sha256'],'--self-sha256',guard['sha256'])
        release = code.issue(Path(plan_ref['path']),plan_ref['sha256'])
        observed = json.loads(wait_for(executed).read_bytes())
        consumed_path = root/'receipts/startup-consumed.json'
        consumed = json.loads(consumed_path.read_bytes())
        assert observed['invocation_id'] == invocation and observed['producer_pid'] == identity['main_pid']
        assert observed['consumed'] == consumed and consumed['sample'] == release['published_sample']
        until = time.monotonic() + 3
        while SHOW(unit,'ActiveState')['ActiveState'] == 'active' and time.monotonic() < until:
            time.sleep(0.05)
        terminal = SHOW(unit,'ActiveState,Result,ExecMainStatus,MainPID,ControlGroup,Job')
        assert terminal == dict(ActiveState='inactive',Result='success',ExecMainStatus='0',MainPID='0',ControlGroup='',Job=''), terminal
        journal = json.loads(RUN('journalctl','-b','--no-pager','-n','1','-o','json','_PID=1','_UID=0',
                          f'UNIT={unit}',f'INVOCATION_ID={invocation}','MESSAGE_ID=7ad2d189f7e94e70a38c781354912448'))
        assert journal['UNIT'] == unit and journal['INVOCATION_ID'] == invocation
    finally:
        if started:
            drained = stop_and_prove(unit,timer,service)
    assert all((target.stat().st_size==0, source.read_bytes()==b'229'))
    evidence = {path.name:receipt(path) for path in (ready_path,consumed_path,executed)}
    return SEAL(state/'acceptance.json',dict(schema='foundation-epoch229-98977566-disk-startup-fixture-acceptance-v1',
                  admission=admission_ref,runner=REF(runner),plan=plan_ref,projection_source=REF(source),
                  invocation=invocation,release=release,pid1_success_cursor=journal['__CURSOR'],evidence=evidence,
                  drained=drained,private_trace_started=False,publication_authorized=False))


def main():
    assert os.geteuid() == 0 and __debug__ and len(sys.argv) >= 3 and sys.argv[3:] in ([], ['--parallel-preparation'])
    parallel = bool(sys.argv[3:])
    os.umask(0o077)
    release_ref=dict(path=sys.argv[1],sha256=sys.argv[2]);release=BOUND(release_ref)
    OPS['checked_observer_release'](release)
    assert all(REF(release[name]['path']) == release[name] for name in ('cadence_entry','roster'))
    definition=KIT/'trace-disk-fixture-draft.json'
    assert REF(definition)['sha256'] == FIXTURE_SHA
    spec=json.loads(definition.read_bytes())
    state=Path(spec['fixture_state']);root=Path(spec['private_root'])
    lock=KIT/'parallel-fixture.lock' if parallel else OPS['CONTROL']/'cycle.lock'
    if not parallel:
        expected=OPS['window'](release,110)
        out=BASE/f'horizon262-foundation-roster-229-98977566-disk-fixture-{time.time_ns()}'
        census=json.loads(RUN(release['roster']['path'],out,'--active-census',timeout=75))
        assert census == REF(out/'roster.json')
        roster=BOUND(census)
    with lock.open('ab' if parallel else 'rb') as l:
        fcntl.flock(l,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if parallel:
            roster,owners,guards,support,sample=OPS['parallel_preparation'](release)
            census=None
        else:
            assert OPS['window'](release,110) == expected and 0 <= time.time()-roster['recorded_unix_seconds'] < 90
            owners,guards,support=OPS['current_owners'](roster,include_trace_compiler=True)
            sample=None
        headroom,floor=fit(roster,spec['candidate_charge'],owners,guards,support)
        assert not state.exists() and not root.exists()
        state.mkdir(mode=0o755);state.chmod(0o755)
        (state/'startup').mkdir(mode=0o755);(state/'startup').chmod(0o755)
        (state/'guard-receipts').mkdir(mode=0o700)
        root.mkdir(mode=0o700);os.chown(root,1000,1000)
        for leaf in ('ledger','receipts'):
            member=root/leaf;member.mkdir(mode=0o700);os.chown(member,1000,1000)
        admission=SEAL(state/'admission.json',dict(schema='foundation-epoch229-98977566-inert-fixture-admission-v1',
                      census=census,parallel_census=sample,release=release_ref,support=support,owners=owners,guards=guards,
                      margins=headroom,cap=spec['candidate_charge'],replay_admitted=False,publication_authorized=False))
        result=exercise(spec,admission,floor)
    print(json.dumps(result,sort_keys=True))


if __name__ == '__main__':
    main()
