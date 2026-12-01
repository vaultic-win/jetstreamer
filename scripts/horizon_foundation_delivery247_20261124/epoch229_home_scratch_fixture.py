"""Qualify the existing whole-tree guard on Foundation's disk-backed replay layout."""

import errno
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import time


BASE = Path('/var/lib/jetstreamer')
STATE = BASE / 'horizon229-98955115-home-scratch-fixture-v2'
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-229-98955115-home-scratch-fixture-v2')
UNIT = 'horizon-qualify-229-hourly-98955115-home-scratch-fixture-v2.service'
GUARD = BASE / 'horizon229-98947168-scratch96-guard-v1/guard'
GUARD_SHA = '12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9'
CAP = 4 << 20
PROJECTION = 12 << 20


def run(*argv, timeout=25):
    return subprocess.check_output(argv, text=True, timeout=timeout)


def props(unit, fields):
    return dict(row.split('=', 1) for row in run('systemctl', 'show', unit, '-p', fields).splitlines())


def ref(path):
    with path.open('rb') as stream:
        checksum = hashlib.file_digest(stream, 'sha256').hexdigest()
    return {'path': str(path), 'sha256': checksum}


def publish(path, value, mode=0o400):
    pending = path.with_name(path.name + '.pending')
    with pending.open('x') as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write('\n')
        stream.flush()
        os.fchmod(stream.fileno(), mode)
        os.fsync(stream.fileno())
    os.link(pending, path)
    pending.unlink()
    directory = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    return ref(path)


def allocate(path, count, mode=0o600):
    with path.open('xb') as stream:
        os.posix_fallocate(stream.fileno(), 0, count)
        os.fchmod(stream.fileno(), mode)
        os.fsync(stream.fileno())
    assert path.stat().st_blocks * 512 >= count


def wait(predicate, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if value := predicate():
            return value
        time.sleep(0.15)
    raise TimeoutError('missing fixture receipt or protected worker')


def child():
    assert os.geteuid() == 1000 and os.sched_getaffinity(0) == {0}
    inv = os.environ['INVOCATION_ID']
    assert len(inv) == 32
    assert Path('/proc/self/cgroup').read_text().strip() == f'0::/system.slice/{UNIT}'
    projection = ROOT / 'ledger/input'
    assert projection.stat().st_size == PROJECTION
    denied_paths = (projection, Path('/tmp/epoch229-fixture-side-write'), Path('/var/tmp/epoch229-fixture-side-write'))
    for candidate in denied_paths:
        try:
            fd = os.open(candidate, os.O_WRONLY if candidate == projection else os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except OSError as exc:
            assert exc.errno in (errno.EACCES, errno.EROFS), candidate
        else:
            os.close(fd)
            raise RuntimeError(f'write unexpectedly succeeded at {candidate}')
    allocate(ROOT / 'scratch/initial', 256 << 10)
    ready = publish(ROOT / 'scratch/ready.json', {'invocation': inv, 'pid': os.getpid(),
                    'namespace': Path('/proc/self/ns/mnt').stat().st_ino}, 0o444)
    token = STATE / f'release-{inv}.json'
    wait(token.is_file, 18)
    token_stat = token.lstat()
    assert token_stat.st_uid == 0 and not token_stat.st_mode & 0o222 and token_stat.st_nlink == 1
    release = json.loads(token.read_bytes())
    assert release['invocation'] == inv and release['ready'] == ready
    exe = ROOT / 'ledger/historical-worker'
    # The host's coreutils sleep rejects execution under the guard's worker name.
    os.execv(exe, [str(exe), '-IB', '-c', 'import time; time.sleep(80)'])


def sample(plan, stage):
    unit = f'epoch229-home-scratch-fixture-guard-{stage}-v2'
    output = run('systemd-run', '--quiet', '--wait', '--pipe', '--collect', f'--unit={unit}',
                 '--property=AllowedCPUs=11', '--property=MemoryMax=256M', '--property=MemorySwapMax=0',
                 '--property=RuntimeMaxSec=20', str(GUARD), plan['path'], '--plan-sha256', plan['sha256'],
                 '--self-sha256', GUARD_SHA, timeout=26)
    row = json.loads(output)
    invocation = row['guard_invocation_id']
    evidence = STATE / 'guard-receipts' / f'sample-{invocation}.json'
    assert json.loads(evidence.read_bytes()) == row
    assert row['guard_sha256'] == GUARD_SHA and row['plan_sha256'] == plan['sha256']
    assert row['producer_stop_enabled'] and row['maximum_root_physical_bytes'] == CAP
    return ref(evidence), row


def fixture(fit_path):
    assert os.geteuid() == 0 and ref(GUARD)['sha256'] == GUARD_SHA
    assert not ROOT.exists() and not (STATE / 'acceptance.json').exists()
    fit = json.loads(fit_path.read_bytes())
    assert fit['schema'] == 'foundation-epoch229-home-scratch-fixture-fit-v1'
    assert 0 <= time.time() - fit['recorded_unix_seconds'] < 90 and fit['admitted'] is True
    assert fit['producer_cpus'] == [0] and fit['guard_cpus'] == [11]
    this = Path(__file__).resolve(strict=True)
    assert fit['fixture_source'] == ref(this)
    assert props(UNIT, 'LoadState,ActiveState') == {'LoadState': 'not-found', 'ActiveState': 'inactive'}
    ROOT.mkdir(mode=0o700)
    os.chown(ROOT, 1000, 1000)
    for name in ('ledger', 'scratch'):
        child_path = ROOT / name
        child_path.mkdir(mode=0o700)
        os.chown(child_path, 1000, 1000)
    for name in ('input', 'historical-worker'):
        (ROOT / 'ledger' / name).touch(mode=0o444, exist_ok=False)
    data = STATE / 'projection.bin'
    inert = STATE / 'inert'
    allocate(data, PROJECTION, 0o444)
    shutil.copyfile(sys.executable, inert)
    inert.chmod(0o555)
    receipts = STATE / 'guard-receipts'
    receipts.mkdir(mode=0o700)
    launch = ['systemd-run', '--unit', UNIT, '--uid=1000', '--gid=1000', '--service-type=exec',
              '--property=AllowedCPUs=0', '--property=MemoryMax=512M', '--property=MemorySwapMax=0',
              '--property=RuntimeMaxSec=85', '--property=KillMode=control-group', '--property=LimitFSIZE=16M',
              '--property=ProtectSystem=strict', '--property=ProtectHome=read-only', '--property=PrivateNetwork=yes',
              '--property=PrivateTmp=yes', '--property=PrivateDevices=yes', '--property=ProtectControlGroups=yes',
              '--property=NoNewPrivileges=yes', '--property=ReadOnlyPaths=/tmp /var/tmp',
              f'--property=ReadWritePaths={ROOT}', f'--property=BindReadOnlyPaths={data}:{ROOT}/ledger/input',
              f'--property=BindReadOnlyPaths={inert}:{ROOT}/ledger/historical-worker',
              '/usr/bin/python3', '-IB', str(this), '--child']
    run(*launch)
    try:
        ready_path = ROOT / 'scratch/ready.json'
        wait(ready_path.is_file, 8)
        origin = ref(ready_path)
        ready = json.loads(ready_path.read_bytes())
        holder = props(UNIT, 'ActiveState,InvocationID,MainPID,ControlGroup,AllowedCPUs,MemoryMax,MemorySwapMax')
        assert holder == {'ActiveState': 'active', 'InvocationID': ready['invocation'], 'MainPID': str(ready['pid']),
                          'ControlGroup': f'/system.slice/{UNIT}', 'AllowedCPUs': '0',
                          'MemoryMax': str(512 << 20), 'MemorySwapMax': '0'}
        proc = Path('/proc', holder['MainPID'])
        assert proc.joinpath('ns/mnt').stat().st_ino == ready['namespace']
        visible = proc / 'root' / ROOT.relative_to('/')
        assert (visible / 'scratch').samefile(ROOT / 'scratch')
        assert (visible / 'ledger/input').samefile(data)
        assert not (ROOT / 'ledger/input').samefile(data) and (ROOT / 'ledger/input').stat().st_blocks == 0
        mounts = {parts[4]: parts[5].split(',') for parts in (row.split() for row in proc.joinpath('mountinfo').read_text().splitlines())}
        assert 'ro' in mounts[str(ROOT / 'ledger/input')] and 'rw' not in mounts[str(ROOT / 'ledger/input')]
        plan = publish(STATE / 'guard-plan.json', {
            'schema': 'jetstreamer-horizon-standalone-guard-plan-v1', 'unit': UNIT,
            'invocation_id': ready['invocation'], 'filesystem': '/home/ubuntu',
            'minimum_free_bytes': fit['guard_floor_bytes'], 'worker_root': str(ROOT),
            'maximum_worker_vmas': 3_500_000, 'maximum_root_physical_bytes': CAP,
            'receipt_directory': str(receipts),
        })
        before_ref, before = sample(plan, 'held')
        assert before['producer_invocation_id'] == ready['invocation'] and before['trip_reason'] is None
        assert before['workers'] == []
        observation = before['root_physical_observation']
        assert (256 << 10) <= observation['conservative_physical_bytes'] < CAP
        token = publish(STATE / f'release-{ready["invocation"]}.json', {
            'invocation': ready['invocation'], 'ready': origin, 'guard_sample': before_ref,
        }, 0o444)
        wait(lambda: proc.joinpath('exe').readlink() == ROOT / 'ledger/historical-worker', 8)
        live_ref, live = sample(plan, 'worker')
        assert live['producer_invocation_id'] == ready['invocation'] and live['trip_reason'] is None
        assert len(live['workers']) == 1 and live['workers'][0][0] == ready['pid'] and live['workers'][0][1] > 0
        allocate(ROOT / 'scratch/lane-growth', 6 << 20)
        stop_ref, stopped = sample(plan, 'over-cap')
        assert stopped['producer_invocation_id'] == ready['invocation'] and stopped['trip_reason'] == 'root-physical-budget'
        assert stopped['root_physical_observation']['conservative_physical_bytes'] >= 6 << 20
        assert props(UNIT, 'ActiveState,MainPID,ControlGroup,Job') == {
            'ActiveState': 'inactive', 'MainPID': '0', 'ControlGroup': '', 'Job': '',
        }
        assert not Path('/sys/fs/cgroup/system.slice', UNIT).exists()
        closed = receipts / 'stop-completion.json'
        assert json.loads(closed.read_bytes())['producer_invocation_id'] == ready['invocation']
        return publish(STATE / 'acceptance.json', {
            'schema': 'foundation-epoch229-home-scratch-guard-qualification-v1',
            'fixture_admission': ref(fit_path), 'producer': holder, 'root_device': ROOT.stat().st_dev,
            'readonly_projection': ref(data), 'guard': ref(GUARD), 'guard_plan': plan,
            'held_sample': before_ref, 'release': token, 'protected_worker_sample': live_ref,
            'over_cap_sample': stop_ref, 'stop_completion': ref(closed), 'fixture_drained': True,
            'physical_projection_excluded': True, 'other_tmp_writes_refused': True,
            'historical_worker_started': False, 'production_admitted': False, 'publication_authorized': False,
        })
    finally:
        if props(UNIT, 'ActiveState')['ActiveState'] in ('active', 'activating', 'deactivating'):
            run('systemctl', 'stop', UNIT)


if __name__ == '__main__':
    assert __debug__
    if sys.argv[1:] == ['--child']:
        child()
    else:
        assert len(sys.argv) == 2
        print(json.dumps(fixture(Path(sys.argv[1]))))
