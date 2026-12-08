"""Admit and close the prepared epoch 229 offline compiler phases."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time

BASE = Path('/var/lib/jetstreamer')
STATE = BASE / 'horizon229-98977566-trace-compiler-v1'
CONTROLS = STATE / 'controls'
CONTROL = BASE / 'horizon-seven-publication-controller-v222'
CADENCE = 'foundation-publication-cadence-v222.service'
TIMER = 'foundation-publication-cadence-v222.timer'
TIMER_ID = 'cc1f707a14444b70a3e0b19c134c044f'
OWNER_FIELDS = 'Id,ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax'
RELATED = ('epoch', 'qa-', 'horizon-', 'foundation-', 'archive-', 'jetstreamer-', 'gent-foundation', 'checkpoint-foundation-')
PEER227 = BASE / 'horizon227-98233224-retained-linked-controls-v4'
OWN_CPUS = {24, 25, 88, 89}
RESERVED227_MEMORY = (161 << 30) + (512 << 20)
PREPARATION_SHA = '8ef97478dddea567f93382e8fa5c25f69b5de5f2b316cb08a5bd4ce9f8d81aae'
DISK_POLICY_REV = 'e1b9f9c26991fb8d1116e27f2b009203b1821020'


class Waiting(Exception):
    """An operating condition has not cleared yet."""


def run(*args, timeout=30):
    return subprocess.check_output(args, text=True, timeout=timeout).strip()


def show(unit, fields=OWNER_FIELDS):
    return dict(line.split('=', 1) for line in run('systemctl', 'show', unit, '-p', fields).splitlines())


def ref(path):
    path = Path(path)
    with path.open('rb') as stream:
        return dict(path=str(path), sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def bound(reference):
    path = Path(reference['path'])
    st = path.lstat()
    assert path.resolve() == path and st.st_uid == 0 and stat.S_ISREG(st.st_mode) and not st.st_mode & 0o222
    assert ref(path) == reference, path
    return json.loads(path.read_bytes())


def checked_observer_release(release):
    proof = bound(release['qualification'])
    assert release['publication_authorized'] is False
    if proof.get('schema') == 'foundation-v856-native-recovery-qualification-v1':
        current = release
        while current['schema'] != 'foundation-v856-native-recovery-release-v1':
            previous = bound(current['previous_release'])
            assert all(current[key] == previous[key] for key in ('qualification', 'roster', 'fleet', 'build_drain'))
            assert current['previous_binding'] == previous['binding']
            current = previous
        assert proof['same_cutoff_recovered'] is True and proof['admission_issued'] is False
        assert all(proof[key] == release[key] for key in ('roster', 'fleet', 'build_drain'))
        reference = proof['accepted_fleet']
        path = Path(reference['path'])
        st = path.lstat()
        assert path.resolve() == path and st.st_uid == 0 and stat.S_ISREG(st.st_mode) and not st.st_mode & 0o022
        raw = path.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == reference['sha256']
        recovered = json.loads(raw)
        assert (recovered['first_epoch'], recovered['last_epoch']) == (201, 300)
        assert recovered['observer_sha256'] == proof['observer']['sha256']
    else:
        assert proof['same_cutoff_equivalent'] is True
    return proof


def seal(path, document, mode=0o400, group=None):
    # Link a completed temporary file into place without replacing an existing receipt.
    tmp = path.with_name(f'.{path.name}.{time.time_ns()}')
    try:
        with tmp.open('x') as stream:
            json.dump(document, stream, sort_keys=True, indent=2)
            stream.write('\n'); stream.flush()
            if group is not None:
                os.fchown(stream.fileno(), -1, group)
            os.fchmod(stream.fileno(), mode); os.fsync(stream.fileno())
        os.link(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    parent_fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(parent_fd)
    finally:
        os.close(parent_fd)
    return ref(path)


def phase_spec(phase):
    manifest = bound({'path': str(CONTROLS / 'builds.json'), 'sha256': PREPARATION_SHA})
    assert manifest['schema'] == 'foundation-epoch229-98977566-trace-build-preparation-v1'
    spec = manifest['phases'][phase]
    for name, sha in spec['admission']['controls'].items():
        local = CONTROLS / name
        item = local.lstat()
        assert item.st_uid == 0 and not item.st_mode & 0o222 and stat.S_ISREG(item.st_mode)
        assert ref(local)['sha256'] == sha
    return spec


def window(release, runtime):
    service = show(CADENCE, 'ActiveState,InvocationID,ExecStart,Job,Result')
    if not (service['ActiveState'] == 'inactive' and not service['Job'] and service['Result'] == 'success'):
        raise Waiting('the standing publication observation is still open')
    if release['cadence_entry']['path'] + ' run ;' not in service['ExecStart']:
        raise Waiting('the requested native release is different from the installed cadence')
    assert show(TIMER, 'ActiveState,InvocationID,Unit') == dict(ActiveState='active', InvocationID=TIMER_ID, Unit=CADENCE)
    info = run('busctl', 'get-property', 'org.freedesktop.systemd1',
               '/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer',
               'org.freedesktop.systemd1.Timer', 'NextElapseUSecMonotonic')
    deadline = int(info.split()[1])
    if deadline == (1 << 64) - 1 or deadline / 1e6 - time.monotonic() <= runtime + 65:
        raise Waiting('the compiler runtime and closure cushion exceed the next cadence window')
    return service['InvocationID'], deadline


def parallel_preparation(release):
    """Take a fresh census without the shared cadence lock for disjoint prep only."""
    checked_observer_release(release)
    basis = bound(ref(BASE / 'horizon266-115114663-linked-controls-v1/admission.json'))
    native = basis['observed_prior_roster']
    roster = bound(native)
    cap = roster['capacity']
    assert cap['inherited_non_guard_disk_bytes'] == 0 and cap['protected_226_suffix_state'] == 'verified-closed'
    cadence = show(CADENCE, OWNER_FIELDS + ',ExecStart,Job,Result')
    assert (cadence['ActiveState'], cadence['Result'], cadence['AllowedCPUs']) == ('activating', 'success', '6')
    assert cadence['Job'] and release['cadence_entry']['path'] + ' run ;' in cadence['ExecStart']
    assert (cadence['MemoryMax'], cadence['MemorySwapMax']) == (str(1 << 30), '0')
    assert show(TIMER, 'ActiveState,InvocationID,Unit') == dict(ActiveState='active', InvocationID=TIMER_ID, Unit=CADENCE)
    owners, guards, support = current_owners(roster, parallel_cadence=cadence)
    check_cpu(owners, guards, support)
    allocations = {}
    for name,item in (owners | {name: row['owner'] for name,row in support.items()}).items():
        cgroup = Path('/sys/fs/cgroup') / item['ControlGroup'].lstrip('/')
        assert (cgroup/'memory.max').read_text().strip() == item['MemoryMax']
        assert (cgroup/'memory.swap.max').read_text().strip() == '0' and show(name) == item
        if name in owners:
            allocations[name] = int((cgroup/'memory.current').read_text())
    survivor, = roster['periodic_guards'].values()
    guard = show(survivor['unit'], 'AllowedCPUs,MemoryMax,MemorySwapMax')
    assert guard == dict(AllowedCPUs='10', MemoryMax=str(1 << 30), MemorySwapMax='0')
    plan = bound(survivor['plan'])
    receipts = Path(plan['receipt_directory'])
    readings = sorted(receipts.glob('sample-*.json'), key=lambda path: path.stat().st_mtime_ns, reverse=True)
    for path in readings[:4]:
        raw = path.read_bytes()
        reading = json.loads(raw)
        if reading['producer_invocation_id'] == survivor['producer']['InvocationID'] and reading['plan_sha256'] == survivor['plan']['sha256']:
            assert 0 <= time.time()-reading['recorded_unix_seconds'] <= 30 and reading['trip_reason'] is None
            assert reading['minimum_free_bytes'] == survivor['minimum_free_bytes']
            assert reading['maximum_root_physical_bytes'] == survivor['maximum_root_physical_bytes']
            break
    else:
        raise Waiting('no fresh epoch 227 guard sample for the exact producer and plan')
    growth = max(0, reading['maximum_root_physical_bytes'] - reading['root_physical_observation']['conservative_physical_bytes'])
    assert BASE.stat().st_dev == roster['filesystem_device']
    fs = os.statvfs(BASE)
    mem = {words[0][:-1]: int(words[1])*1024 for row in Path('/proc/meminfo').read_text().splitlines()
           if (words := row.split())[0] in ('MemTotal:', 'MemAvailable:')}
    assert mem['MemTotal'] == cap['host_total_memory_bytes']
    reserve = cap['combined_host_and_periodic_memory_reserve_bytes']
    guard_ram = int(guard['MemoryMax'])
    live_hard = sum(int(row['MemoryMax']) for row in owners.values())
    live_growth = sum(max(0, int(owners[name]['MemoryMax'])-used) for name, used in allocations.items())
    disk_required = max(cap['required_disk_bytes'], growth+reading['minimum_free_bytes']+(256 << 20))
    fresh = roster | {'recorded_unix_seconds': int(time.time()), 'capacity': cap | {
        'available_disk_bytes': fs.f_bavail*fs.f_frsize, 'available_memory_bytes': mem['MemAvailable'],
        'required_disk_bytes': disk_required, 'required_hard_memory_bytes': reserve+guard_ram+live_hard,
        'required_remaining_memory_bytes': reserve+guard_ram+live_growth,
    }}
    assert show(CADENCE, OWNER_FIELDS + ',ExecStart,Job,Result') == cadence
    assert current_owners(fresh, parallel_cadence=cadence) == (owners, guards, support)
    evidence = dict(previous_roster=native, cadence=cadence, owners=owners, guards=guards, support=support,
                    protected_guard=survivor['plan'], guard_sample=dict(path=str(path), sha256=hashlib.sha256(raw).hexdigest()),
                    owner_memory_current_bytes=allocations, capacity=fresh['capacity'], publication_authorized=False)
    return fresh, owners, guards, support, evidence


def cpu_set(value):
    result = set()
    for word in value.replace(',', ' ').split():
        first, _, last = word.partition('-')
        result.update(range(int(first), int(last or first) + 1))
    return result


def current_owners(roster, include_trace_compiler=False, parallel_cadence=None):
    owners = {}
    for unit, row in roster['owners'].items():
        act = show(unit)
        if any(act[k] != row['systemd'][k] for k in OWNER_FIELDS.split(',')):
            raise Waiting(f'{unit} changed after the native census')
        owners[unit] = act
    guards = {}
    for data in roster['periodic_guards'].values():
        guard_unit = data['unit']
        if show(data['timer'], 'ActiveState,InvocationID,Unit') != dict(
                ActiveState='active', InvocationID=data['timer_invocation_id'], Unit=guard_unit):
            raise Waiting(f'{guard_unit} changed after the native census')
        guards[guard_unit] = show(guard_unit, 'AllowedCPUs')
    live = {line.split()[0] for line in run('systemctl', 'list-units', '--type=service',
            '--state=running,activating', '--plain', '--no-legend', '--no-pager').splitlines()
            if line.startswith(RELATED)}
    support = {}
    extra = live - owners.keys() - guards.keys()
    linked227 = 'qa-foundation-227-98233224-retained-linked-controls-v4.service'
    controller227 = 'qa-227-checkpoint-98233224-retained-controller-v1.service'
    for unit in sorted(extra):
        if unit == CADENCE and parallel_cadence is not None:
            act = show(unit)
            assert all(act[key] == parallel_cadence[key] for key in act)
            support[unit] = dict(owner=act, disk_bytes=64 << 20, ram_bytes=1 << 30)
            continue
        if unit == linked227:
            launch = bound(ref(PEER227 / 'launch.json'))
            admission = bound(launch['admission'])
            assert (admission['cpus'], admission['memory_bytes'], admission['home_bytes']) == (
                [12, 13], 28 << 30, 256 << 20)
            cpu, ram, disk = '12-13', 28 << 30, 256 << 20
        elif unit == controller227:
            path = BASE / 'horizon227-checkpoint-98233224-retained-production-v1/controller-launch.json'
            launch = bound(ref(path))
            assert launch['unit'] == unit and launch['publication_authorized'] is False
            assert bound(launch['fit'])['publication_authorized'] is False
            cpu, ram, disk = '8', 512 << 20, 16 << 20
        elif unit == 'qa-foundation-264-114079612-retained-oom-linked-controls-v1.service':
            kit264 = BASE / 'horizon264-114079612-oom-linked-controls-v1'
            launch = bound(ref(kit264 / 'launch.json'))
            assert launch['schema'] == 'foundation-epoch264-oom-linked-controls-launch-v1'
            assert Path(launch['admission']['path']) == kit264 / 'admission.json'
            admission = bound(launch['admission'])
            assert admission['replay_admitted'] is admission['publication_authorized'] is False
            assert (admission['cpus'], admission['memory_bytes'], admission['home_bytes']) == (
                [40, 41, 42, 43], 28 << 30, 512 << 20)
            cpu, ram, disk = '40-43', 28 << 30, 512 << 20
        elif unit in ('qa-foundation-266-115114663-linked-controls-v1.service',
                      'qa-foundation-266-115114663-linked-controls-v2.service'):
            kit266 = BASE / ('horizon266-115114663-linked-controls-' + unit.removesuffix('.service').rsplit('-',1)[-1])
            launch = bound(ref(kit266 / 'launch.json'))
            assert Path(launch['admission']['path']) == kit266 / 'admission.json'
            admission = bound(launch['admission'])
            assert admission['replay_admitted'] is admission['publication_authorized'] is False
            memory = admission.get('memory_bytes', admission.get('hard_ram_bytes'))
            assert (admission['cpus'], memory, admission['home_bytes']) == ([12, 13], 28 << 30, 256 << 20)
            cpu, ram, disk = '12-13', 28 << 30, 256 << 20
        elif unit == 'qa-foundation-266-115114663-keeper-node-build-v1.service':
            kit266 = BASE / 'horizon266-115114663-keeper-node-build-v1'
            launch = bound(ref(kit266 / 'launch.json'))
            admission = bound(launch['admission'])
            assert launch['publication_authorized'] is False
            assert admission['replay_admitted'] is admission['publication_authorized'] is False
            assert (admission['cpus'], admission['hard_ram_bytes'], admission['home_bytes']) == (
                [40, 41], 28 << 30, 512 << 20)
            assert ref(admission['builder']['path']) == admission['builder']
            cpu, ram, disk = '40-41', 28 << 30, 512 << 20
        elif include_trace_compiler and unit in {f'qa-foundation-229-98977566-trace-{p}-build-v1.service' for p in ('worker', 'parent')}:
            phase = 'worker' if '-worker-build-' in unit else 'parent'
            launch = bound(ref(STATE / f'{phase}-launch.json'))
            admission = bound(launch['admission'])
            assert admission['unit'] == unit and admission['phase'] == phase
            assert admission['replay_admitted'] is admission['publication_authorized'] is False
            assert admission['cpus'] == [24, 25] and admission['memory_bytes'] == 24 << 30
            cpu, ram, disk = '24-25', admission['memory_bytes'], admission['handback_bytes']
        else:
            raise Waiting(f'live support awaits exact roster binding: {unit}')
        act = show(unit)
        assert act == launch['owner'], unit
        assert (act['AllowedCPUs'], act['MemoryMax'], act['MemorySwapMax']) == (cpu, str(ram), '0')
        support[unit] = dict(owner=act, disk_bytes=disk, ram_bytes=ram)
    return owners, guards, support


def check_cpu(owners, guards, support):
    for row in [*owners.values(), *guards.values(), *(data['owner'] for data in support.values())]:
        if cpu_set(row['AllowedCPUs']) & OWN_CPUS:
            raise Waiting(f"compiler CPU conflict: {row.get('Id', row)}")
    for cpu in (24, 25):
        file = Path(f'/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list')
        assert cpu_set(file.read_text()) == {cpu, cpu + 64}
    for task in Path('/proc').glob('[0-9]*/task/[0-9]*'):
        try:
            mask = os.sched_getaffinity(int(task.name))
            if len(mask) != os.cpu_count() and mask & OWN_CPUS and (task / 'cmdline').read_bytes():
                raise Waiting(f'{task} holds a compiler CPU or physical sibling')
        except (ProcessLookupError, FileNotFoundError):
            pass


def fit(roster, spec, owners, support, phase):
    cap = roster['capacity']
    assert not roster['admission_issued'] and not roster['publication_authorized']
    assert cap['candidate_disk_bytes'] == cap['candidate_total_memory_bytes'] == 0
    if cap['protected_226_suffix_state'] != 'verified-closed':
        assert cap['protected_226_suffix_state'] == 'outside-quote'
        assert cap['pending_suffix226_disk_bytes'] == cap['pending_suffix226_memory_bytes'] == 0
        assert all(roster[key] is None for key in ('active_delivery_226_claim', 'active_suffix_226_registration',
                   'active_assembly_226_registration', 'active_verification_226_launch', 'active_holding_226_launch'))
        fleet_ref = roster['fleet']
        assert ref(fleet_ref['path']) == fleet_ref
        fleet = json.loads(Path(fleet_ref['path']).read_bytes())
        [pair] = [row for row in fleet['inventory']['entries'] if row['epoch'] == 226]
        assert pair['state'] == 'ready-pair' and pair['sidecar_sha256'] == pair['archive_metadata_sha256']
    live_floor = max((g['minimum_free_bytes'] for g in roster['periodic_guards'].values()), default=0)
    if 'live_guard_floor_bytes' in cap:
        assert cap['guard_floor_bytes'] == cap['live_guard_floor_bytes'] == live_floor
        committed_disk = cap['required_disk_bytes']
    else:
        # Equivalent to the new active-only formula on a candidate-free census.
        committed_disk = (cap['required_disk_bytes'] - cap['guard_floor_bytes'] + live_floor
                          - cap['inherited_non_guard_disk_bytes'] - cap['pending_suffix226_disk_bytes'])
    assert committed_disk >= live_floor
    resource_dir = Path(spec['handback'])
    assert resource_dir.stat().st_dev == roster['filesystem_device']
    fs = os.statvfs(resource_dir)
    mem = int(re.search(r'^MemAvailable:\s+(\d+)', Path('/proc/meminfo').read_text(), re.M)[1]) * 1024
    disk = min(cap['available_disk_bytes'], fs.f_bavail * fs.f_frsize)
    a227_is_live = any(unit.startswith('horizon-qualify-227') for unit in owners)
    ram_protection_227 = 0 if a227_is_live else RESERVED227_MEMORY
    candidate = spec['admission']
    home = candidate['handback_bytes'] + ((256 << 20) if phase == 'worker' else 0)
    ram = candidate['memory_bytes'] + ram_protection_227 + sum(row['ram_bytes'] for row in support.values())
    actual = dict(home=disk - committed_disk - home - sum(row['disk_bytes'] for row in support.values()),
                  hard_ram=cap['host_total_memory_bytes'] - cap['required_hard_memory_bytes'] - ram,
                  live_ram=min(cap['available_memory_bytes'], mem) - cap['required_remaining_memory_bytes'] - ram)
    return dict(margins=actual, live_guard_floor_bytes=live_floor, committed_home_bytes=committed_disk,
                peak_handback_bytes=home, future_227_ram_bytes=ram_protection_227, policy_commit=DISK_POLICY_REV)


def guard264_closed():
    unit = 'horizon-qualify-264-114079612-retained-split-v1.service'
    control = show(unit, 'ActiveState,MainPID,Job,Result')
    assert control == dict(ActiveState='failed', MainPID='0', Job='', Result='oom-kill'), control
    if show('horizon-264-114079612-retained-split-protective-v1.timer', 'ActiveState')['ActiveState'] != 'inactive':
        raise Waiting('epoch 264 guard still owns its active floor while the watcher drains')
    assert not (Path('/sys/fs/cgroup/system.slice') / unit).exists()
    assert show('epoch264-114079612-retained-split-terminal-v1.service', 'ActiveState')['ActiveState'] in {'inactive', 'failed'}
    reference = ref(BASE / 'horizon264-114079612-retained-split-v1/exit/pid1-exit.json')
    proof = bound(reference)
    assert proof['properties']['Id'] == unit and proof['properties']['Result'] == 'oom-kill'
    assert proof['producer_invocation'] == show(unit, 'InvocationID')['InvocationID']
    return reference


def parent_inputs():
    drain_ref = ref(STATE / 'worker-drain.json')
    drain = bound(drain_ref)
    assert drain['compiler_drained'] is True and drain['phase'] == 'worker'
    return {'worker_sha256': drain['worker_sha256'], 'worker_receipt_sha256': drain['worker_receipt_sha256'],
            'worker_drain_sha256': drain_ref['sha256']}


def quote_or_launch(action, phase, spec, release_ref):
    release = bound(release_ref)
    assert release['publication_authorized'] is False
    assert bound(release['qualification'])['same_cutoff_equivalent'] is True
    for key in ('cadence_entry', 'roster'):
        assert ref(release[key]['path']) == release[key]
    runtime = int(next(x for x in spec['properties'] if x.startswith('RuntimeMaxSec=')).split('=')[1])
    prior = window(release, runtime)
    guard264 = guard264_closed()
    out = BASE / f'horizon262-foundation-roster-229-98977566-{phase}-{time.time_ns()}'
    census_ref = json.loads(run(release['roster']['path'], out, '--active-census', timeout=75))
    assert census_ref == ref(out / 'roster.json')
    roster = bound(census_ref)
    completion = Path(roster['completion']['path'])
    version = completion.parent.name.removeprefix('horizon-foundation-seven-lane-v')
    assert completion.parent.parent == Path('/home/ubuntu/.codex/diagnostics') and completion.name == 'completion.json'
    if not version.isdecimal() or int(version) < 854:
        raise Waiting('native census has not accepted standing observation v854')
    accepted = bound(roster['completion'])
    assert accepted['observer'] == roster['observer'] and accepted['fleet'] == roster['fleet']
    if phase == 'parent':
        bindings = parent_inputs()
    else:
        bindings = {}
    with (CONTROL / 'cycle.lock').open('rb') as clock_lock:
        fcntl.flock(clock_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if window(release, runtime) != prior or not 0 <= time.time() - roster['recorded_unix_seconds'] < 90:
            raise Waiting('observation or native census moved before admission')
        owners, guards, support = current_owners(roster)
        check_cpu(owners, guards, support)
        quote = fit(roster, spec, owners, support, phase)
        proposal = spec['admission'] | bindings | quote | dict(
            census=census_ref, release=release_ref, cadence_invocation_id=prior[0], next_cutoff_monotonic_usec=prior[1],
            owners=owners, guards=guards, support=support, closed264_exit=guard264,
            admission_issued=action == 'admit', runtime_seconds=runtime)
        if action == 'quote':
            return proposal
        if min(quote['margins'].values()) < 0:
            raise Waiting(f"compiler fit is negative: {quote['margins']}")
        assert show(spec['unit'], 'LoadState,ActiveState,Job') == dict(
            LoadState='not-found', ActiveState='inactive', Job='')
        assert not any(Path(spec['handback']).iterdir())
        if current_owners(roster) != (owners, guards, support):
            raise Waiting('a native owner changed before starting the compiler')
        admission = seal(STATE / f'{phase}-admission.json', proposal, 0o444)
        options = spec['properties'] + ['TasksMax=256', 'StandardOutput=journal', 'StandardError=inherit']
        argv = spec['argv']
        run('systemd-run', '--quiet', '--service-type=exec', '--unit=' + spec['unit'],
            '--setenv=FOUNDATION_BUILD_ADMISSION_SHA256=' + admission['sha256'],
            *(f'--property={prop}' for prop in options), '--', *argv)
        owner = show(spec['unit'])
        assert owner['ActiveState'] == 'active' and int(owner['MainPID']) > 1, owner
        assert owner['ControlGroup'] == '/system.slice/' + spec['unit']
        assert (owner['AllowedCPUs'], owner['MemoryMax'], owner['MemorySwapMax']) == ('24-25', str(24 << 30), '0')
        assert 'argv[]=' + ' '.join(argv) + ' ;' in show(spec['unit'], 'ExecStart')['ExecStart']
        return seal(STATE / f'{phase}-launch.json', dict(admission=admission, owner=owner))


def finish(phase, spec):
    drain_path = STATE / f'{phase}-drain.json'
    launch_ref = ref(STATE / f'{phase}-launch.json')
    if drain_path.exists():
        existing = ref(drain_path)
        drain = bound(existing)
        assert drain['phase'] == phase and drain['compiler_drained'] is True and drain['launch'] == launch_ref
        assert all(ref(item['path']) == item for item in drain['handback'].values())
        return existing
    launch = bound(launch_ref)
    admission = bound(launch['admission'])
    assert admission['phase'] == phase and admission['unit'] == spec['unit']
    unit = spec['unit']; invocation = launch['owner']['InvocationID']
    manager = show(unit, 'ActiveState,ControlGroup,ExecMainStatus,MainPID,Result,Job')
    if manager['ActiveState'] in {'active', 'activating', 'deactivating'}:
        raise Waiting('the bound compiler invocation is still active')
    assert manager == dict(ActiveState='inactive', ControlGroup='', ExecMainStatus='0', MainPID='0', Result='success', Job=''), manager
    assert not (Path('/sys/fs/cgroup/system.slice') / unit).exists()
    journal = json.loads(run('journalctl', '-b', '--no-pager', '-n', '1', '-o', 'json', '_PID=1', '_UID=0',
                             f'UNIT={unit}', f'INVOCATION_ID={invocation}',
                             'MESSAGE_ID=7ad2d189f7e94e70a38c781354912448', timeout=15))
    assert (journal['UNIT'], journal['INVOCATION_ID']) == (unit, invocation)
    handback = Path(spec['handback'])
    receipt_path = handback / f'{phase}.json'
    receipt = json.loads(receipt_path.read_bytes())
    assert receipt['source'] == spec['revision'] and receipt['invocation_id'] == invocation
    assert receipt['admission_sha256'] == launch['admission']['sha256'] and receipt['publication_authorized'] is False
    image = handback / ('jetstreamer-historical-worker-v1-6-20' if phase == 'worker' else 'jetstreamer-node')
    if phase == 'worker':
        assert receipt['native_tests_passed'] == 5
        assert ref(handback / 'native-tests.txt')['sha256'] == receipt['native_tests_sha256']
    else:
        assert receipt['replay_started'] is False and len(receipt['native_tests']) == 3
        assert receipt['worker_sha256'] == admission['worker_sha256']
        assert ref(handback / 'capability.json')['sha256'] == receipt['capability_sha256']
        for index, test in enumerate(receipt['native_tests']):
            assert ref(handback / f'native-test-{index}.txt')['sha256'] == test['transcript_sha256']
    assert ref(image)['sha256'] == receipt[f'{phase}_sha256']
    files = list(handback.iterdir())
    assert sum(item.lstat().st_blocks * 512 for item in files) <= spec['admission']['handback_bytes']
    for path in files:
        st = path.lstat()
        assert stat.S_ISREG(st.st_mode) and st.st_uid in {0, 1000} and st.st_nlink == 1, path
    for path in files:
        os.chown(path, 0, 0)
        path.chmod(0o555 if path == image else 0o444)
    os.chown(handback, 0, 0)
    handback.chmod(0o555)
    return seal(drain_path, dict(
        schema='foundation-epoch229-98977566-trace-compiler-drain-v1', phase=phase, invocation_id=invocation,
        compiler_drained=True, pid1_success_cursor=journal['__CURSOR'], launch=launch_ref,
        **{f'{phase}_sha256': ref(image)['sha256'], f'{phase}_receipt_sha256': ref(receipt_path)['sha256']},
        handback={p.name:ref(p) for p in files}, publication_authorized=False, replay_admitted=False),
        mode=0o440 if phase == 'worker' else 0o400, group=1000 if phase == 'worker' else None)


def main():
    assert __debug__ and os.geteuid() == 0 and Path(__file__).resolve().parent == CONTROLS
    action, phase, *args = sys.argv[1:]
    assert phase in {'worker', 'parent'}
    assert (action in {'quote', 'admit'} and len(args) == 2) or (action == 'finish' and not args)
    os.umask(0o077)
    spec = phase_spec(phase)
    with (STATE / 'compiler-controller.lock').open('ab') as local_lock:
        try:
            fcntl.flock(local_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            value = finish(phase, spec) if action == 'finish' else quote_or_launch(action, phase, spec, dict(zip(('path','sha256'), args)))
        except (BlockingIOError, Waiting) as reason:
            value = dict(waiting=str(reason), admission_issued=False)
    print(json.dumps(value, sort_keys=True))


if __name__ == '__main__':
    main()
