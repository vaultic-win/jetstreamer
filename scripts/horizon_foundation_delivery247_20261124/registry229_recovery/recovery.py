"""One-shot complete-owner recovery for the missing third229 registry entry.

This is NOT a generic native census. Accepted v941 supplies identity bindings only.
Every availability, owner, process, guard, mount and affinity check runs afresh at
root execution. Full live tree caps and hard memory caps deliberately upper-bound
remaining growth. No inactive epoch allocation enters this recovery fit.
"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import time

LOCK = Path('/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock')
PREFIXES = ('horizon-', 'foundation-', 'qa-', 'jetstreamer-', 'archive-', 'epoch', 'checkpoint-', 'gent-foundation')
SCHEMA = 'foundation-registry229-one-shot-recovery-plan-v1'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(*args):
    return subprocess.check_output(args, text=True, timeout=100).strip()


def props(unit, fields):
    return dict(x.split('=', 1) for x in run('/usr/bin/systemctl', 'show', unit,
                '--property=' + ','.join(fields)).splitlines())


def mask(value):
    found = set()
    for item in value.replace(' ', ',').split(','):
        if item:
            left, _, right = item.partition('-')
            found.update(range(int(left), int(right or left) + 1))
    return found


def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def reference(path):
    return {'path': str(path), 'sha256': digest(path)}


def bound(ref, immutable=False):
    path = Path(ref['path'])
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_uid == 0,
            'not a single root-owned regular binding: ' + str(path))
    require(not before.st_mode & (0o222 if immutable else 0o022), 'writable binding: ' + str(path))
    require(path.resolve(strict=True) == path, 'symlink binding: ' + str(path))
    for parent in path.parents:
        st = parent.lstat()
        require(stat.S_ISDIR(st.st_mode) and st.st_uid in (0, 1000) and not st.st_mode & 0o022,
                'untrusted ancestor: ' + str(parent))
    for name, actual in [('uid', before.st_uid), ('gid', before.st_gid), ('mode', stat.S_IMODE(before.st_mode)), ('size', before.st_size)]:
        if name in ref:
            require(ref[name] == actual, name + ' changed: ' + str(path))
    raw = path.read_bytes()
    after = path.lstat()
    require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) ==
            (after.st_dev, after.st_ino, len(raw), after.st_mtime_ns, after.st_ctime_ns), 'binding changed while read')
    require(hashlib.sha256(raw).hexdigest() == ref['sha256'], 'binding digest mismatch: ' + str(path))
    return raw


def document(ref, immutable=False):
    return json.loads(bound(ref, immutable))


def stable_props(actual, expected):
    require(actual == expected, 'owner envelope drift: ' + str((actual, expected)))
    require(actual['ActiveState'] == 'active' and int(actual['MainPID']) > 0,
            'owner not active')
    require(re.fullmatch('[0-9a-f]{32}', actual['InvocationID']) is not None, 'invalid owner IID')
    require(actual['ControlGroup'] == '/system.slice/' + actual['Id'], 'foreign owner cgroup')
    require(actual['MemorySwapMax'] == '0' and 0 < int(actual['MemoryMax']) < (1 << 60), 'unbounded memory')


def ticks(pid):
    return int(Path(f'/proc/{pid}/stat').read_text().rsplit(') ', 1)[1].split()[19])


def process(pid, start, image, cgroup, argv=None, environment=None, executable=None, canonical_inode=False):
    path = Path('/proc') / str(pid)
    require(ticks(pid) == start and start > 0, 'process start identity changed')
    require((path/'cgroup').read_text().strip() == '0::' + cgroup, 'process cgroup changed')
    exe = os.readlink(path/'exe')
    if executable is not None:
        require(exe == executable, 'executable path changed')
    require(digest(path/'exe') == image['sha256'], 'process image changed')
    if canonical_inode:
        bound(image, True)
        require(os.path.samefile(path/'exe', image['path']), 'mapped image inode differs from sealed artifact')
    if argv is not None:
        require((path/'cmdline').read_bytes().rstrip(b'\0').split(b'\0') == [x.encode() for x in argv], 'process argv changed')
    if environment is not None:
        env = dict(item.split(b'=', 1) for item in (path/'environ').read_bytes().split(b'\0') if b'=' in item)
        require(all(env.get(k.encode()) == str(v).encode() for k, v in environment.items()), 'profile environment changed')
    require(ticks(pid) == start and (path/'cgroup').read_text().strip() == '0::' + cgroup,
            'process changed during executable validation')
    return {'pid': pid, 'start_ticks': start, 'executable': exe, 'image_sha256': image['sha256']}


def readonly_mounts(pid, bindings):
    table = {}
    for line in Path(f'/proc/{pid}/mountinfo').read_text().splitlines():
        fields = line.split()
        table[fields[4]] = set(fields[5].split(','))
    result = []
    for row in bindings:
        src = Path(row['path'])
        dst = Path(f'/proc/{pid}/root') / row['destination'].lstrip('/')
        a, b = src.stat(), dst.stat()
        require(stat.S_ISREG(a.st_mode) and not a.st_mode & 0o022, 'input write custody changed')
        expected = (row['device'], row['inode'], row.get('size', row.get('bytes')), row['mtime_ns'], row['ctime_ns'])
        require((a.st_dev, a.st_ino, a.st_size, a.st_mtime_ns, a.st_ctime_ns) == expected, 'held input identity changed')
        require(os.path.samestat(a, b) and b.st_size == a.st_size, 'input projection changed')
        for key, value in [('uid',a.st_uid),('gid',a.st_gid),('mode',stat.S_IMODE(a.st_mode))]:
            if key in row:
                require(row[key] == value, 'held input custody mode changed')
        require('ro' in table.get(row['destination'], set()), 'input no longer read-only mounted')
        result.append({'path': str(src), 'destination': row['destination'], 'device': a.st_dev, 'inode': a.st_ino})
    return result


def guard_value(sample, row, now):
    require(sample['schema'] == 'jetstreamer-horizon-standalone-guard-sample-v1', 'guard schema')
    require(0 <= now - sample['recorded_unix_seconds'] <= row['maximum_guard_age_seconds'], 'stale guard sample')
    require(sample['plan_sha256'] == row['guard_plan']['sha256'] and sample['plan'] == row['guard_plan']['path'], 'guard plan drift')
    require(sample['guard_sha256'] == row['guard']['sha256'], 'guard image drift')
    require(sample['producer_invocation_id'] == row['owner']['InvocationID'], 'guard producer IID drift')
    require(sample['producer']['pid'] == int(row['owner']['MainPID']) and
            sample['producer']['cgroup'] == row['owner']['ControlGroup'], 'guard producer drift')
    require(sample['producer_stop_enabled'] and sample['trip_reason'] is None, 'guard tripped or disabled')
    require(sample['maximum_worker_vmas'] == row['maximum_worker_vmas'] and sample.get('target_handoff_error') is None and sample.get('canary_target_error') is None, 'guard VMA or handoff error')
    require(sample['worker_observation_error'] is None and sample['root_physical_observation_error'] is None, 'guard measurement failed')
    require(sample['maximum_root_physical_bytes'] == row['tree_cap'] and sample['minimum_free_bytes'] == row['floor'], 'guard cap/floor drift')
    require(sample['root_physical_observation']['conservative_physical_bytes'] <= row['tree_cap'], 'tree cap exceeded')
    require(len(sample['workers']) == 1 and sample['workers'][0][0] == row['worker_pid'] and sample['workers'][0][1] <= row['maximum_worker_vmas'], 'guard worker identity changed')
    require(re.fullmatch('[0-9a-f]{32}', sample['guard_invocation_id']) is not None, 'invalid guard IID')


def completed_guard(unit, iid):
    raw = run('/usr/bin/journalctl', '-b', '--no-pager', '-o', 'json', '_PID=1', '_UID=0',
              'UNIT=' + unit, 'INVOCATION_ID=' + iid, 'MESSAGE_ID=7ad2d189f7e94e70a38c781354912448')
    events = [json.loads(line) for line in raw.splitlines()]
    require(len(events) == 1 and events[0]['MESSAGE'] == f'{unit}: Deactivated successfully.', 'guard has no PID1 success')
    return events[0].get('__CURSOR')


def guard(row, reserve):
    gp = document(row['guard_plan'])
    require(gp['unit'] == row['unit'] and gp['invocation_id'] == row['owner']['InvocationID'] and
            gp['worker_root'] == row['root'] and gp['maximum_root_physical_bytes'] == row['tree_cap'] and
            gp['minimum_free_bytes'] == row['floor'], 'guard plan semantic mismatch')
    bound(row['guard'], True)
    timer = props(row['guard_timer'], ['ActiveState', 'InvocationID', 'Unit'])
    require(timer == {'ActiveState': 'active', 'InvocationID': row['guard_timer_iid'], 'Unit': row['guard_unit']}, 'guard timer drift')
    limits = props(row['guard_unit'], ['Id', 'LoadState', 'AllowedCPUs', 'MemoryMax', 'MemorySwapMax', 'ExecStart'])
    require(limits['Id'] == row['guard_unit'] and limits['LoadState'] == 'loaded' and limits['AllowedCPUs'] == row['guard_cpu'] and
            limits['MemoryMax'] == str(1 << 30) and limits['MemorySwapMax'] == '0', 'guard envelope drift')
    expected = '{ path=%s ; argv[]=%s %s --plan-sha256 %s --self-sha256 %s ; ignore_errors=no' % (row['guard']['path'], row['guard']['path'], row['guard_plan']['path'], row['guard_plan']['sha256'], row['guard']['sha256'])
    require(limits['ExecStart'].split(' ; start_time=', 1)[0] == expected, 'guard command changed')
    clear_cpu(reserve, mask(limits['AllowedCPUs']))
    candidates = sorted(Path(gp['receipt_directory']).glob('sample-*.json'), key=lambda p: p.stat().st_mtime_ns, reverse=True)
    require(candidates, 'no guard samples')
    # One current sample; no waiting, polling or silent fallback to an old success.
    path = candidates[0]
    sample_ref = reference(path)
    sample = document(sample_ref)
    guard_value(sample, row, time.time())
    cursor = completed_guard(row['guard_unit'], sample['guard_invocation_id'])
    return {'sample': sample_ref, 'recorded_unix_seconds': sample['recorded_unix_seconds'], 'timer': timer, 'limits': limits, 'completion_cursor': cursor}


def running():
    lines = run('/usr/bin/systemctl', 'list-units', '--type=service', '--state=running,activating', '--no-legend', '--plain', '--no-pager').splitlines()
    return {line.split()[0] for line in lines if line.startswith(PREFIXES)}


def owner_set(actual, owners, guards, auxiliaries):
    require(actual - guards == owners | auxiliaries, 'unknown or missing campaign owner: ' + str((actual - guards) ^ (owners | auxiliaries)))


def resource_fit(plan, memory, disk_available, held, owner_caps):
    # Full live hard caps and full tree caps are conservative upper bounds. Existing
    # occupancy is NOT credited: no expensive scratch scan or stale lower bound.
    ram = sum(owner_caps) + len(plan['producers']) * (1 << 30) + held + plan['host_reserve_bytes'] + plan['memory_bytes']
    disk = sum(r['tree_cap'] + r['sampling_bytes'] + r['receipt_bytes'] for r in plan['producers']) + max(r['floor'] for r in plan['producers']) + plan['disk_bytes']
    margins = {'hard_ram': memory['MemTotal'] - ram, 'available_ram': memory['MemAvailable'] - ram, 'disk': disk_available - disk}
    require(min(margins.values()) >= 0, 'recovery resources do not fit: ' + str(margins))
    return {'required_hard_memory_bytes': ram, 'required_available_memory_bytes': ram, 'required_disk_bytes': disk, 'margins': margins,
            'basis': 'full currently live hard caps and whole tree caps plus live guard floor; no inactive reservations or historical availability'}


def topology(actual, reserve, online):
    require(actual == reserve and reserve <= online, 'SMT or online CPU change')


def clear_cpu(reserve, assigned):
    require(reserve.isdisjoint(assigned), 'CPU collision')


def exact_affinity(plan):
    cpu, reserve = set(plan['cpus']), set(plan['cpus'] + plan['siblings'])
    actual = set().union(*(mask(Path(f'/sys/devices/system/cpu/cpu{i}/topology/thread_siblings_list').read_text()) for i in cpu))
    topology(actual, reserve, mask(Path('/sys/devices/system/cpu/online').read_text()))
    for task in Path('/proc').glob('[0-9]*/task/[0-9]*'):
        try:
            affinity = os.sched_getaffinity(int(task.name))
            require(len(affinity) == os.cpu_count() or reserve.isdisjoint(affinity) or not (task/'cmdline').read_bytes(), 'pinned task CPU collision: ' + str(task))
        except (FileNotFoundError, ProcessLookupError):
            continue
    return reserve


def kernel_owner(actual, members):
    group = Path('/sys/fs/cgroup') / actual['ControlGroup'].lstrip('/')
    page = os.sysconf('SC_PAGESIZE')
    require(page > 0 and page & (page - 1) == 0, 'invalid page size')
    cap = int(actual['MemoryMax']) // page * page
    require((group/'memory.max').read_text().strip() == str(cap) and
            (group/'memory.swap.max').read_text().strip() == '0', 'effective cgroup memory cap drift')
    require(int((group/'memory.current').read_text()) <= cap, 'current cgroup usage exceeds cap')
    require(mask((group/'cpuset.cpus.effective').read_text()) == mask(actual['AllowedCPUs']), 'effective cgroup CPU drift')
    require(set(map(int, (group/'cgroup.procs').read_text().split())) == members, 'unexpected cgroup process')


def measure(plan):
    started = time.time()
    require(plan['schema'] == SCHEMA and plan['generic_census_accepted'] is False, 'wrong recovery plan schema')
    require(Path('/proc/sys/kernel/random/boot_id').read_text().strip() == plan['boot_id'], 'boot identity changed')
    require(set(r['epoch'] for r in plan['producers']) == {229, 253, 256}, 'recovery is exact three-epoch scope')
    for ref in plan['references'].values():
        bound(ref)
    for ref in plan['kit_files'].values():
        bound(ref, True)
    reserve = exact_affinity(plan)
    before = running()
    owners, guards, bindings = {}, {}, {}
    for row in plan['producers']:
        reg, profile = document(row['registration']), document(row['profile'])
        require(reg['invocation_id'] == row['owner']['InvocationID'] and reg['main_pid'] == int(row['owner']['MainPID']) and
                reg['unit'] == row['unit'] and reg['profile']['sha256'] == row['profile']['sha256'] and reg['run_root'] == row['root'], 'registration drift')
        for evidence in row['accepted_semantic_bindings'].values():
            bound(evidence)
        actual = props(row['unit'], list(row['owner']))
        stable_props(actual, row['owner'])
        clear_cpu(reserve, mask(actual['AllowedCPUs']))
        pid = int(actual['MainPID'])
        owners[row['unit']] = {'systemd': actual, 'node': process(pid, row['start_ticks'], row['node'], actual['ControlGroup'], profile['argv'], profile['environment'], row['node']['path'], canonical_inode=True),
                               'worker': process(row['worker_pid'], row['worker_start_ticks'], row['worker'], actual['ControlGroup'], executable=row['worker_executable'])}
        parent = Path(f"/proc/{row['worker_pid']}/stat").read_text().rsplit(') ', 1)[1].split()[1]
        require(int(parent) == pid, 'worker parent changed')
        kernel_owner(actual, {pid, row['worker_pid']})
        bindings[row['unit']] = readonly_mounts(pid, profile['readonly_bindings'])
        if row['epoch'] == 229:
            # Reuse the exact accepted read-only mount validator, not the launcher.
            # Its attest() performs no writes or chmods and checks noexec, ext4,
            # every writable directory, input inode, mount namespace and trace.
            layout_ref = profile['ext4_layout_helper']
            bound(layout_ref, True)
            attestation = runpy.run_path(layout_ref['path'])['attest'](profile, row['unit'], row['owner']['InvocationID'])
            startup = document(plan['references']['startup_release'])
            require(attestation == startup['disk_layout'], 'live mount layout differs from admitted startup namespace')
            backing = Path(row['root'])/'trace'
            alias = Path(f'/proc/{pid}/root') / profile['environment']['JETSTREAMER_EPOCH229_BANK_TRACE_DIR'].lstrip('/')
            require(os.path.samestat(backing.stat(), alias.stat()) and backing.stat().st_dev == plan['filesystem_device'], 'trace escapes guarded tree')
        guards[row['guard_unit']] = guard(row, reserve)
    watcher = plan['watcher'];watcher_receipt = document(watcher['receipt'])
    third = next(row for row in plan['producers'] if row['epoch'] == 229)
    require(watcher_receipt['unit'] == watcher['owner']['Id'] and watcher_receipt['artifact'] == watcher['artifact'] and
            watcher_receipt['registration'] == {k:third['registration'][k] for k in ['path','sha256']} and
            all(watcher['owner'][k] == v for k,v in watcher_receipt['watcher'].items()), 'watcher receipt semantic drift')
    actual = props(watcher['owner']['Id'], list(watcher['owner']))
    stable_props(actual, watcher['owner']);clear_cpu(reserve, mask(actual['AllowedCPUs']))
    owners[actual['Id']] = {'systemd': actual, 'process': process(int(actual['MainPID']), watcher['start_ticks'], watcher['artifact'], actual['ControlGroup'], argv=watcher['argv'], executable=watcher['artifact']['path'], canonical_inode=True)}
    kernel_owner(actual, {int(actual['MainPID'])})
    auxiliary = runpy.run_path(plan['kit_files']['auxiliary.py']['path'])['receivers']()
    direct = runpy.run_path(plan['kit_files']['prepare-230.py']['path'])['direct_266_owners']()
    # This one-shot recovery does not broaden to an unreviewed concurrent transfer.
    require(not direct and not any(r['active'] for r in auxiliary.values()), 'active auxiliary transfer needs a new reviewed recovery scope')
    held = sum(r['application_ram_bytes'] for r in auxiliary.values())
    owner_set(before, set(owners), set(guards), set())
    require(os.stat(plan['filesystem']).st_dev == Path(plan['kit']).stat().st_dev == plan['filesystem_device'], 'filesystem device changed')
    require(run('/usr/bin/findmnt', '-n', '-T', plan['filesystem'], '-o', 'FSTYPE') == 'ext4', 'filesystem type changed')
    fs = os.statvfs(plan['filesystem'])
    mem = {k.rstrip(':'): int(v) * 1024 for k, v, *unit in (line.split() for line in Path('/proc/meminfo').read_text().splitlines())}
    fit = resource_fit(plan, mem, fs.f_bavail * fs.f_frsize, held, [int(x['systemd']['MemoryMax']) for x in owners.values()])
    for unit, saved in owners.items():
        stable_props(props(unit, list(saved['systemd'])), saved['systemd'])
        for key in ['node', 'worker', 'process']:
            if key in saved:
                p = saved[key];require(ticks(p['pid']) == p['start_ticks'], 'process changed at end of fit')
    for row in plan['producers']:
        require(props(row['guard_timer'], ['ActiveState', 'InvocationID', 'Unit']) == guards[row['guard_unit']]['timer'], 'guard timer changed during fit')
        require(time.time() - guards[row['guard_unit']]['recorded_unix_seconds'] <= row['maximum_guard_age_seconds'], 'guard expired during fit')
    require(runpy.run_path(plan['kit_files']['auxiliary.py']['path'])['receivers']() == auxiliary and
            runpy.run_path(plan['kit_files']['prepare-230.py']['path'])['direct_266_owners']() == direct, 'held input custody changed')
    owner_set(running(), set(owners), set(guards), set())
    require(time.time() - started < 90, 'recovery fit too old')
    return {'schema': 'foundation-registry229-explicit-recovery-fit-v1', 'generic_census_accepted': False,
            'recorded_unix_seconds': time.time(), 'boot_id': plan['boot_id'], 'owners': owners, 'guards': guards,
            'held_mounts': auxiliary, 'held_ram_bytes': held, 'readonly_bindings': bindings, 'resources': fit,
            'running': sorted(before), 'publication_authorized': False, 'replay_launch_authorized': False}


def write(path, value):
    data = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o400)
    with os.fdopen(fd, 'wb') as f:
        f.write(data);f.flush();os.fsync(f.fileno())
    d = os.open(Path(path).parent, os.O_RDONLY | os.O_DIRECTORY)
    try: os.fsync(d)
    finally: os.close(d)
    return reference(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['check', 'launch'])
    parser.add_argument('plan');parser.add_argument('plan_sha256')
    parser.add_argument('--self-sha256', required=True)
    args = parser.parse_args()
    require(os.geteuid() == 0 and __debug__, 'root with assertions required')
    self_ref = {'path': str(Path(__file__).resolve()), 'sha256': args.self_sha256}
    bound(self_ref, True)
    plan_ref = {'path': args.plan, 'sha256': args.plan_sha256}
    plan = document(plan_ref, True)
    kit = Path(plan['kit']);unit = plan['unit']
    require(kit == Path('/var/lib/jetstreamer/horizon229-registry-recovery-native-build-dec11-v1') and
            unit == 'qa-foundation-229-registry-recovery-native-build-dec11-v1.service', 'not the one-shot native repair kit')
    require(plan['cpus'] == [30,31] and plan['siblings'] == [94,95] and plan['memory_bytes'] == 6<<30 and
            plan['disk_bytes'] == 128<<20 and plan['duration_seconds'] == 180 and plan['private_tmpfs_bytes'] == 1<<30, 'compiler envelope changed')
    with LOCK.open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require(props(unit, ['LoadState','ActiveState','Job']) == {'LoadState':'not-found','ActiveState':'inactive','Job':''}, 'recovery unit already used')
        fit = measure(plan)
        if args.action == 'check':
            print(json.dumps(write(kit / ('recovery-check-' + str(time.time_ns()) + '.json'), {'plan':plan_ref,'actor':self_ref,'fit':fit,'admission_issued':False})))
            return
        require(not (kit/'admission.json').exists() and not list((kit/'output').iterdir()), 'used recovery output')
        admission = write(kit/'admission.json', {'schema':'foundation-registry229-explicit-recovery-admission-v1','unit':unit,
                          'actor':reference(kit/'build.py'),'source':reference(kit/'sources.json'),'recovery_actor':self_ref,'plan':plan_ref,
                          'fit':fit,'duration_seconds':180,'private_tmpfs_bytes':1<<30,'generic_census_accepted':False,'publication_authorized':False})
        opts=['AllowedCPUs=30-31','CPUAffinity=30-31','MemoryMax=6G','MemorySwapMax=0','TasksMax=96','RuntimeMaxSec=180',
              'PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only',
              'CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE','Restart=no','KillMode=control-group','OOMPolicy=kill','UMask=0077',
              'TemporaryFileSystem=/tmp:size=1G,noswap,mode=1777','ReadWritePaths='+str(kit/'output'),'LimitFSIZE=536870912','StandardOutput=journal','StandardError=journal']
        run('/usr/bin/systemd-run','--quiet','--service-type=exec','--unit='+unit,*('--property='+v for v in opts),'--','/usr/bin/python3','-IB',str(kit/'build.py'))
        own=props(unit,['InvocationID','AllowedCPUs','MainPID','MemoryMax','MemorySwapMax','ControlGroup'])
        require(re.fullmatch('[0-9a-f]{32}',own['InvocationID']) is not None and own['AllowedCPUs']=='30-31' and own['MemoryMax']==str(6<<30) and own['MemorySwapMax']=='0','compiler envelope mismatch')
        print(json.dumps(write(kit/'launch.json',{'admission':admission,'owner':own,'generic_census_accepted':False})))


if __name__ == '__main__':
    main()
