"""Admit and supervise one private epoch 227 hourly checkpoint replay."""

import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time


BASE = Path('/var/lib/jetstreamer')
ASSETS = BASE / 'horizon227-checkpoint-98095759-runtime-assets-v1'
STATE = BASE / 'horizon227-checkpoint-98095759-production-v1'
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98095759-v1')
UNIT = 'horizon-qualify-227-v1625-checkpoint-98095759-v1.service'
GUARD = 'horizon-227-checkpoint-98095759-protective-v1'
CONTROL = 'qa-227-checkpoint-98095759-controller-v1.service'
LOCK = BASE / 'horizon-seven-publication-controller-v222/cycle.lock'
DURATION = 21600
SCRATCH = 112 << 30
MEMORY = 160 << 30
HOME = (12 << 30) + (80 << 20)
END = 98_095_759
ACCOUNTS = '4R7SEkHXa1ZZxmureWFc6cTYUwY8fD7m1cMvWfU7zwyg'
BLOCKHASH = 'AdAcNtC3uKsXqCi4DR9wwtmJoFEewsV5nXGVoBGPpdKZ'
ARTIFACT = ROOT / f'output/epoch-227-through-{END}.jet'
LOG = STATE / 'replay.log'
HELPER_SHA256 = 'b4f0e7c56b97a9e0c2fd95436d4476f707856b0e303e3f83878ed04e27b5c4e9'
SYSTEMD_SUCCESS = '7ad2d189f7e94e70a38c781354912448'
SOURCE = {
    'path': str(BASE / 'horizon227-checkpoint-98095759-source-v1/source.json'),
    'sha256': 'e3c128bd52e1ed92ffc86800678c0500bafa8f6121848ea703a5c7a2c054554f',
}
FIXTURE = BASE / 'horizon227-checkpoint-98095759-startup-fixture-v1/startup-fixture.json'
PREVIOUS_INDEXES = {
    'path': str(BASE / 'horizon227-split-runtime-assets-v1/envelope/qualification.json'),
    'sha256': '34eafbbc280c78ae68319ecbc7f5f5a222669d6ac9ffc195dfa1c104d120eaae',
}


def helpers():
    path = ASSETS / 'fixture_support.py'
    meta = path.lstat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(meta.st_mode)
    assert meta.st_uid == 0 and not meta.st_mode & 0o222
    assert hashlib.sha256(path.read_bytes()).hexdigest() == HELPER_SHA256
    spec = importlib.util.spec_from_file_location('split227_mount', path)
    shared = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(shared)
    assert (shared.ROOT, shared.UNIT, shared.SCRATCH, shared.HOME) == (ROOT, UNIT, SCRATCH, HOME)
    shared.STATE = STATE
    shared.GUARD = GUARD
    return shared


def immutable(path):
    meta = path.lstat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(meta.st_mode)
    assert meta.st_uid == 0 and meta.st_nlink == 1 and not meta.st_mode & 0o222
    return shared.ref(path)


def check_ref(reference):
    assert immutable(Path(reference['path'])) == reference
    return shared.read(reference)


def stamp(path):
    item = path.stat()
    return [item.st_dev, item.st_ino, item.st_size, item.st_ctime_ns, item.st_mtime_ns]


def index_projections():
    previous = check_ref(PREVIOUS_INDEXES)
    assert previous['writable_directory_uid'] == 1000
    inputs = []
    for row in previous['read_only_projections']:
        original, old_target = map(Path, (row['source'], row['destination']))
        key = 'ledger/compact-indexes'
        relative = old_target.relative_to(Path(previous['configuration']['run_root']) / key)
        assert original.resolve(strict=True) == original and row['read_only'] is True
        assert original.stat().st_uid == 1000 and original.stat().st_nlink == 1
        binding = [row[k] for k in ('device', 'inode', 'bytes', 'ctime_ns', 'mtime_ns')]
        assert stamp(original) == binding, original
        inputs.append({'source': str(original), 'target': str(ROOT / key / relative), 'stamp': binding})
    assert len(inputs) == 3
    return inputs


def prepare():
    source = check_ref(SOURCE)
    assert source['epoch'] == 227 and source['ending_checkpoint']['accounts_hash'] == ACCOUNTS
    fixture = check_ref(immutable(FIXTURE))
    parent_plan = immutable(ASSETS / 'parent-acceptance.json')
    parent = check_ref(parent_plan)
    capability = immutable(ASSETS / 'capability.json')
    selected = check_ref(capability)
    node = immutable(ASSETS / 'jetstreamer-node')
    worker = immutable(Path(selected['worker_path']))
    guard_plan = immutable(ASSETS / 'guard-acceptance.json')
    guard = immutable(ASSETS / 'guard')
    runner = immutable(ASSETS / 'epoch227_checkpoint_startup.py')
    issuer = immutable(ASSETS / 'epoch227_split_startup.py')
    assert node['sha256'] == parent['node']['sha256'] and capability['sha256'] == parent['capability']['sha256']
    assert worker['sha256'] == selected['worker_sha256']
    assert guard == check_ref(guard_plan)['guard'] == fixture['guard']
    assert fixture['fixture_drained'] and fixture['runner_sha256'] == runner['sha256']
    assert fixture['issuer_sha256'] == issuer['sha256'] and not fixture['actual_historical_worker_started']
    assert not selected['worker_started'] and not selected['publication_authorized']
    assert [selected[key] for key in ('bootstrap_slot', 'first_archive_slot', 'terminal_slot')] == [98063464, 98064000, END]
    assert [selected[key] for key in ('terminal_accounts_hash', 'terminal_blockhash')] == [ACCOUNTS, BLOCKHASH]
    checkpoints = immutable(BASE / 'horizon227-checkpoint-98095759-runtime-inputs-v1/epoch-hashes.txt')
    assert checkpoints['sha256'] == source['checkpoint_names']['sha256']
    bootstrap = Path(source['bootstrap']['path'])
    bootstrap_stamp = stamp(bootstrap)
    assert immutable(bootstrap)['sha256'] == source['bootstrap']['sha256'] and stamp(bootstrap) == bootstrap_stamp
    assert bootstrap_stamp[2] == source['bootstrap']['bytes']
    inputs = index_projections()
    genesis = Path('/home/ubuntu/.jetstreamer-private/bounded-resource-227-v1625-split-v1/ledger/genesis.tar.bz2')
    assert genesis.stat().st_size == 20144 and genesis.resolve(strict=True) == genesis
    genesis_copy = immutable(ASSETS / 'genesis.tar.bz2')
    assert genesis_copy['sha256'] == shared.ref(genesis)['sha256']
    STATE.mkdir(mode=0o755)
    STATE.chmod(0o755)
    (STATE / 'startup').mkdir(mode=0o755)
    (STATE / 'startup').chmod(0o755)
    (STATE / 'guard-receipts').mkdir(mode=0o700)
    return shared.document(STATE / 'profile.json', {
        'schema': 'foundation-epoch227-checkpoint-98095759-profile-v1', 'epoch': 227,
        'unit': UNIT, 'run_root': str(ROOT), 'argv': [node['path'], *selected['argv']],
        'bootstrap_slot': 98063464, 'first_replay_slot': 98063465, 'first_archive_slot': 98064000,
        'terminal_slot': END, 'node': node, 'worker': worker, 'guard': guard, 'runner': runner, 'issuer': issuer,
        'parent_acceptance': parent_plan, 'capability': capability, 'guard_acceptance': guard_plan,
        'startup_fixture': immutable(FIXTURE), 'source': SOURCE, 'checkpoint_names': checkpoints,
        'inputs': inputs, 'genesis': genesis_copy, 'bootstrap_stamp': bootstrap_stamp,
        'publication_authorized': False,
    })


def settings(profile):
    properties = [
        'Type=exec', 'User=1000', 'Group=1000', 'UMask=0077', 'Restart=no', 'KillMode=control-group',
        'AllowedCPUs=24-31', 'CPUAffinity=24-31', 'CPUQuota=800%', 'TasksMax=512',
        f'MemoryMax={MEMORY}', 'MemorySwapMax=0', 'OOMPolicy=kill', 'OOMScoreAdjust=1000',
        f'RuntimeMaxSec={DURATION}', 'TimeoutStopSec=60', 'ProtectSystem=strict', 'ProtectHome=read-only',
        'ProtectControlGroups=yes', 'PrivateTmp=yes', 'NoNewPrivileges=yes', 'LimitCORE=0', f'LimitFSIZE={SCRATCH}',
        'RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6', 'CapabilityBoundingSet=',
        'UnsetEnvironment=HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY HORIZON_PUBLIC_BASE_URL '
        'JETSTREAMER_ROOT_COHORT_RESUME_RUN JETSTREAMER_EXPORT_HANDOFF_SNAPSHOT_DIR JETSTREAMER_LOAD_FROM_DIR '
        'JETSTREAMER_COMPACT_INDEX_BASE_URL JETSTREAMER_ARCHIVE_BASE JETSTREAMER_HTTP_BASE_URL',
        f'ReadWritePaths={ROOT}', f'WorkingDirectory={ROOT}', f'StandardOutput=append:{LOG}', 'StandardError=inherit',
        f'ReadOnlyPaths={ROOT}/ledger/compact-indexes',
        f'TemporaryFileSystem={ROOT}/scratch:rw,size={SCRATCH},nr_inodes=1048576,mode=0700,uid=1000,gid=1000,nosuid,nodev,exec,noswap',
    ]
    properties.extend(f'BindReadOnlyPaths={row["source"]}:{row["target"]}' for row in profile['inputs'])
    environment = {
        'RUST_LOG': 'info', 'RUST_MIN_STACK': '134217728', 'JETSTREAMER_NETWORK': 'mainnet',
        'JETSTREAMER_RIPGET_THREADS': '1', 'JETSTREAMER_ALLOW_CANDIDATE_RUNTIME': '1',
        'JETSTREAMER_CLEAR_ACCOUNTS_ON_START': '1', 'JETSTREAMER_ENFORCE_ARCHIVE_HASH': '1',
        'JETSTREAMER_PRUNE_EPOCH_SNAPSHOTS': '0', 'JETSTREAMER_SKIP_SNAPSHOT_VERIFY': '0',
        'JETSTREAMER_VERIFY_SNAPSHOTS': '1', 'JETSTREAMER_FORCE_LEGACY_INDEX': '1',
        'JETSTREAMER_PRIVATE_RUN_ROOT': str(ROOT / 'state'), 'TMPDIR': str(ROOT / 'scratch'),
        'JETSTREAMER_HISTORICAL_WORKER_V1_6_25': profile['worker']['path'],
        'SOLANA_RAYON_THREADS': '8', 'RAYON_NUM_THREADS': '8', 'JETSTREAMER_HISTORICAL_POH_THREADS': '8',
        'TOKIO_WORKER_THREADS': '8', 'JETSTREAMER_REPLAY_THREADS': '8', 'MALLOC_ARENA_MAX': '2',
    }
    return [f'--property={value}' for value in properties] + [f'--setenv={key}={value}' for key,value in environment.items()]


def verify_peers(roster):
    assert 0 <= time.time() - roster['recorded_unix_seconds'] <= 120
    space = os.statvfs(ROOT.parent)
    assert space.f_bavail * space.f_frsize >= roster['capacity']['required_disk_bytes']
    keys = 'Id,ActiveState,SubState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax'
    for unit, booking in roster['owners'].items():
        assert all(value == booking['systemd'][key] for key, value in shared.props(unit, keys).items()), unit
    for guard in roster['periodic_guards'].values():
        assert shared.props(guard['timer'], 'ActiveState,InvocationID,Unit') == {
            'ActiveState': 'active', 'InvocationID': guard['timer_invocation_id'], 'Unit': guard['unit'],
        }


def make_tree(profile):
    ROOT.mkdir(mode=0o700)
    os.chown(ROOT, 1000, 1000)
    for leaf in ('scratch', 'output', 'receipts', 'state', 'ledger', 'ledger/compact-indexes',
                 'ledger/compact-indexes/226', 'ledger/compact-indexes/227'):
        directory = ROOT / leaf
        directory.mkdir(mode=0o700)
        os.chown(directory, 1000, 1000)
    for item in profile['inputs']:
        Path(item['target']).touch(mode=0o444, exist_ok=False)
    shared.publish(ROOT / 'ledger/genesis.tar.bz2', Path(profile['genesis']['path']).read_bytes(), 0o444)
    with LOG.open('xb') as stream:
        os.fchmod(stream.fileno(), 0o400)


def verify_mounts(proc, profile):
    rows = {line.split()[4]: line.split()[5].split(',') for line in (proc / 'mountinfo').read_text().splitlines()}
    for item in profile['inputs']:
        dest = item['target']
        assert 'ro' in rows[dest] and 'rw' not in rows[dest]
        assert stamp(proc / 'root' / dest.lstrip('/')) == item['stamp']


def stop_guard():
    shared.run('systemctl', 'stop', GUARD + '.timer')
    return shared.wait(shared.guard_drained, 25, '227 guard did not drain')


def finish(child, launch_ref, identity):
    exit_status = child.wait(timeout=DURATION + 120)
    group = '/sys/fs/cgroup/system.slice/' + UNIT
    assert not Path(group).exists()
    assert shared.props(UNIT, 'MainPID,ControlGroup,Job') == {'MainPID':'0', 'ControlGroup':'', 'Job':''}
    drained = stop_guard()
    invocation = identity['producer_invocation_id']
    pid1 = subprocess.check_output([
        'journalctl', '-b', '--no-pager', '-o', 'json', '_PID=1', '_UID=0',
        f'UNIT={UNIT}', f'INVOCATION_ID={invocation}',
    ], timeout=20)
    assert pid1
    proof = shared.publish(STATE / 'pid1.jsonl', pid1)
    clean = any(json.loads(row).get('MESSAGE_ID') == SYSTEMD_SUCCESS for row in pid1.splitlines())
    stop = STATE / 'guard-receipts/stop-completion.json'
    protective_stop = immutable(stop) if stop.exists() else None
    checkpoint = False
    marker = re.compile(rf'historical checkpoint slot={END} .*accounts_hash={ACCOUNTS} last_blockhash={BLOCKHASH} .*complete=true')
    with LOG.open() as stream:
        checkpoint = any(marker.search(line) for line in stream)
    output = None
    if ARTIFACT.exists():
        assert ARTIFACT.resolve(strict=True) == ARTIFACT and ARTIFACT.stat().st_nlink == 1
        os.chown(ARTIFACT.parent, 0, 0)
        ARTIFACT.parent.chmod(0o500)
        os.chown(ARTIFACT, 0, 0)
        ARTIFACT.chmod(0o400)
        output = immutable(ARTIFACT)
    passed = clean and exit_status == 0 and protective_stop is None and checkpoint and output is not None
    return shared.document(STATE / 'terminal.json', {
        'schema': 'foundation-epoch227-checkpoint-98095759-terminal-v1', 'epoch': 227, 'unit': UNIT,
        'invocation_id': invocation, 'launch': launch_ref, 'producer_drained': True, 'guard_drained': True,
        'guard_drain': drained, 'exit_status': exit_status, 'terminal_checkpoint_verified': passed,
        'terminal_accounts_hash': ACCOUNTS if passed else None, 'terminal_blockhash': BLOCKHASH if passed else None,
        'protective_stop': protective_stop, 'pid1': proof, 'private_output': output, 'replay_log': immutable(LOG),
        'publication_authorized': False,
    })


def record_first_progress(child, launch_ref, invocation, initial_guard):
    pattern = re.compile(r'progress slot (\d+)/98095759\b')
    prior = None
    with LOG.open() as stream:
        while child.poll() is None:
            line = stream.readline()
            if not line:
                time.sleep(1)
                continue
            found = pattern.search(line)
            if not found:
                continue
            slot = int(found[1])
            if not 98_063_465 <= slot <= END:
                continue
            if prior is None:
                prior = slot
            elif slot > prior:
                if shared.props(UNIT, 'InvocationID')['InvocationID'] != invocation:
                    return None
                if shared.props(GUARD + '.timer', 'ActiveState')['ActiveState'] != 'active':
                    return None
                return shared.document(STATE / 'first-protected-progress.json', {
                    'schema': 'foundation-epoch227-checkpoint-98095759-first-progress-v1',
                    'epoch': 227, 'invocation_id': invocation, 'launch': launch_ref,
                    'initial_guard': initial_guard, 'first_slot': prior, 'second_slot': slot,
                    'publication_authorized': False,
                })
    return None


def launch(native):
    own = shared.props(CONTROL, 'InvocationID,MainPID,AllowedCPUs,MemoryMax,MemorySwapMax')
    assert own == {'InvocationID': os.environ['INVOCATION_ID'], 'MainPID': str(os.getpid()),
                   'AllowedCPUs': '8', 'MemoryMax': '536870912', 'MemorySwapMax': '0'}
    profile_ref = immutable(STATE / 'profile.json')
    profile = shared.read(profile_ref)
    for key in ('node', 'worker', 'guard', 'runner', 'issuer', 'checkpoint_names', 'genesis'):
        assert immutable(Path(profile[key]['path'])) == profile[key], key
    issuer = shared.load_issuer(profile)
    assert index_projections() == profile['inputs']
    assert stamp(Path(check_ref(SOURCE)['bootstrap']['path'])) == profile['bootstrap_stamp']
    quote_dir = BASE / ('horizon262-foundation-roster-227-98095759-launch-' + time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
    shared.run(str(native), str(quote_dir), '--checkpoint227-98095759-quote', profile_ref['path'], profile_ref['sha256'])
    roster_ref = immutable(quote_dir / 'roster.json')
    roster = shared.read(roster_ref)
    with LOCK.open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        quote = roster['epoch227_checkpoint_quote']
        assert roster['schema'] == 'foundation-epoch227-checkpoint-98095759-roster-v1' and roster['capacity']['fits']
        assert quote['unit'] == UNIT and quote['run_root'] == str(ROOT)
        floor = roster['capacity']['guard_floor_bytes']
        assert quote['minimum_free_bytes'] == floor
        assert roster['capacity']['candidate_total_memory_bytes'] == MEMORY + (1 << 30) + (512 << 20)
        assert roster['capacity']['candidate_disk_bytes'] == HOME + (16 << 20)
        verify_peers(roster)
        make_tree(profile)
        plan = shared.document(STATE / 'runner-plan.json', {
            'schema':'foundation-epoch227-checkpoint-98095759-startup-v1', 'unit': UNIT, 'run_root': str(ROOT),
            'startup_seconds': 90, 'argv': profile['argv'], 'node_sha256': profile['node']['sha256'],
            'minimum_free_bytes': floor, 'guard_plan_path': str(STATE / 'guard-plan.json'),
            'guard_sha256': profile['guard']['sha256'], 'release_root': str(STATE / 'startup'),
        }, 0o444)
        child = subprocess.Popen(['systemd-run', '--quiet', '--wait', f'--unit={UNIT}', *settings(profile),
                                  '/usr/bin/python3', '-IB', profile['runner']['path'], plan['path'], plan['sha256']])
        timer = False
        try:
            shared.wait((ROOT / 'receipts/startup-ready.json').is_file, 14, '227 startup readiness missing')
            identity = issuer.producer_identity(UNIT)
            invocation, pid = identity['producer_invocation_id'], identity['main_pid']
            proc = Path('/proc') / str(pid)
            verify_mounts(proc, profile)
            guard = shared.guard_plan(proc, identity, floor)
            destination = STATE / 'startup' / invocation
            destination.mkdir(mode=0o755)
            destination.chmod(0o755)
            shared.run('systemd-run','--quiet',f'--unit={GUARD}','--on-active=150ms','--on-unit-inactive=8s',
                       '--timer-property=AccuracySec=100ms','--property=Type=oneshot','--property=AllowedCPUs=10',
                       '--property=MemoryMax=1G','--property=MemorySwapMax=0','--property=RuntimeMaxSec=20',
                       '--property=StartLimitIntervalSec=0',profile['guard']['path'],guard['path'],
                       '--plan-sha256',guard['sha256'],'--self-sha256',profile['guard']['sha256'])
            timer = True
            verify_peers(roster)
            release = issuer.issue(guard, profile['guard'], profile['runner'], plan, GUARD + '.timer', STATE / 'startup')
            assert release['producer'] == identity
            release_ref = shared.document(STATE / 'startup-release.json', {**release, 'guard_plan': guard})

            def protected_worker():
                status = child.poll()
                if status is not None:
                    raise RuntimeError(f'227 node exited with status {status} before its protected worker started. See {LOG}')
                return shared.worker_sample(invocation, guard, issuer, profile)

            sample = shared.wait(protected_worker, 85, '227 guard did not observe the build-pinned worker')
            assert proc.joinpath('cmdline').read_bytes() == b''.join(os.fsencode(arg)+b'\0' for arg in profile['argv'])
            info = LOG.stat()
            launch_ref = shared.document(STATE / 'launch.json', {
                'schema':'foundation-epoch227-checkpoint-98095759-launch-v1', 'epoch':227, 'unit':UNIT, 'run_root':str(ROOT),
                'invocation_id':invocation, 'main_pid':pid, 'process_start_ticks':identity['main_pid_start_ticks'],
                'roster':roster_ref, 'profile':profile_ref, 'executable':profile['node'], 'argv':profile['argv'],
                'startup_release':release_ref, 'guard_plan':guard, 'active_guard':sample,
                'append_log':{'path':str(LOG), 'device':info.st_dev, 'inode':info.st_ino},
                'publication_authorized':False,
            })
            print(json.dumps(launch_ref), flush=True)
        except BaseException:
            shared.run('systemctl', 'stop', UNIT)
            child.wait(timeout=90)
            if timer:
                stop_guard()
            raise
    try:
        progress = record_first_progress(child, launch_ref, invocation, sample)
        if progress:
            print(json.dumps(progress), flush=True)
    finally:
        print(json.dumps(finish(child, launch_ref, identity)), flush=True)


if __name__ == '__main__':
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    shared = helpers()
    if sys.argv[1:] == ['--prepare']:
        print(json.dumps(prepare()))
    elif len(sys.argv) == 3 and sys.argv[1] == '--launch':
        launch(Path(sys.argv[2]))
    else:
        raise SystemExit('usage: epoch227_checkpoint_launch.py --prepare | --launch NATIVE_ROSTER')
