"""Start the next epoch 227 controller after the verified predecessor drains."""

import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time


BASE = Path('/var/lib/jetstreamer')
RELEASE = BASE / 'horizon227-checkpoint-98103492-fleet-v1/acceptance.json'
WORK = BASE / 'horizon227-checkpoint-98103492-dispatch-v1'
STATE = BASE / 'horizon227-checkpoint-98103492-production-v1'
VERIFY = BASE / 'horizon227-checkpoint-98095759-private-verification-v1/verification.json'
PREVIOUS = 'horizon-qualify-227-v1625-checkpoint-98095759-v1.service'
PRODUCER = 'horizon-qualify-227-v1625-checkpoint-98103492-v1.service'
CONTROLLER = 'qa-227-checkpoint-98103492-controller-v1.service'
EVENT_SERVICE = 'epoch227-98103492-dispatch-v1.service'
WATCH = 'epoch227-98103492-dispatch-v1.path'
VERIFIER = 'epoch227-98095759-private-verification-v1.service'
VERIFY_WATCH = 'epoch227-98095759-private-verification-v1.path'
CADENCE = 'foundation-publication-cadence-v222.service'
PRED_INVOCATION = '92b8bd7835be4dcbbb37211dc8b57597'


def run(*argv, timeout=15):
    return subprocess.check_output(argv, text=True, timeout=timeout)


def props(unit, *fields):
    return dict(line.split('=', 1) for line in run('systemctl', 'show', unit, '-p', ','.join(fields)).splitlines())


def bound(path, expected=None, document=False):
    before = path.lstat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(before.st_mode), path
    assert before.st_uid == 0 and before.st_nlink == 1 and not before.st_mode & 0o222, path
    with path.open('rb') as stream:
        raw = stream.read() if document else None
        digest = hashlib.sha256(raw).hexdigest() if document else hashlib.file_digest(stream, 'sha256').hexdigest()
        after = os.fstat(stream.fileno())
    assert os.path.samestat(before, after) and before.st_ctime_ns == after.st_ctime_ns, path
    assert expected is None or digest == expected, path
    reference = {'path': str(path), 'sha256': digest}
    return (reference, json.loads(raw)) if document else reference


def wait_for_drain(unit, seconds):
    deadline = time.monotonic() + seconds
    while True:
        values = props(unit, 'ActiveState', 'MainPID', 'ControlGroup', 'Job', 'Result')
        if values['ActiveState'] in ('inactive', 'failed'):
            assert values['MainPID'] == '0' and not values['ControlGroup'] and not values['Job'], unit
            return values
        assert time.monotonic() < deadline, unit
        time.sleep(0.5)


def save(value):
    path = WORK / 'dispatch.json'
    with path.open('x') as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write('\n')
        stream.flush()
        os.fchmod(stream.fileno(), 0o400)
        os.fsync(stream.fileno())
    directory = os.open(WORK, os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    return bound(path)


def main():
    assert os.geteuid() == 0 and __debug__
    assert sys.argv[1:] in ([], ['--check-pending'])
    os.umask(0o077)
    release, row = bound(RELEASE, document=True)
    assert row['schema'] == 'foundation-epoch227-98103492-fleet-release-v1'
    assert row['admission_authorized'] is False and row['publication_authorized'] is False
    for item in ('launcher', 'roster', 'cycle', 'profile_preparation'):
        reference = row[item]
        assert bound(Path(reference['path']), reference['sha256']) == reference
    assert row['cycle']['path'] in props(CADENCE, 'ExecStart')['ExecStart']
    assert not (WORK / 'dispatch.json').exists()
    assert props(CONTROLLER, 'LoadState', 'ActiveState') == {'LoadState': 'not-found', 'ActiveState': 'inactive'}
    assert props(PRODUCER, 'LoadState', 'ActiveState') == {'LoadState': 'not-found', 'ActiveState': 'inactive'}
    if sys.argv[1:] == ['--check-pending']:
        assert not VERIFY.exists() and not STATE.exists()
        assert props(PREVIOUS, 'ActiveState', 'InvocationID') == {'ActiveState': 'active', 'InvocationID': PRED_INVOCATION}
        assert props(VERIFY_WATCH, 'ActiveState', 'SubState') == {'ActiveState': 'active', 'SubState': 'waiting'}
        print(json.dumps({'release': release, 'waits_for': str(VERIFY), 'predecessor': PRED_INVOCATION}))
        return

    invocation = os.environ['INVOCATION_ID']
    assert props(EVENT_SERVICE, 'InvocationID')['InvocationID'] == invocation
    run('systemctl', 'stop', WATCH)
    verification, result = bound(VERIFY, document=True)
    assert result['schema'] == 'foundation-epoch227-98095759-private-full-poh-v1'
    assert result['replay_invocation'] == PRED_INVOCATION and result['slots'] == [98_064_000, 98_095_759]
    assert result['positions'] == 31_760 and result['full_poh_verified'] and not result['publication_authorized']
    assert wait_for_drain(VERIFIER, 30)['Result'] == 'success'
    verify_invocation = result['invocation_id']
    events = run('journalctl', '-b', '--no-pager', '-o', 'json', '_PID=1', '_UID=0',
                 f'UNIT={VERIFIER}', f'INVOCATION_ID={verify_invocation}',
                 'MESSAGE_ID=7ad2d189f7e94e70a38c781354912448')
    event, = map(json.loads, events.splitlines())
    assert event['UNIT'] == VERIFIER and event['INVOCATION_ID'] == verify_invocation
    wait_for_drain(CADENCE, 90)
    launcher = row['launcher']['path']
    if not STATE.exists():
        run('/usr/bin/python3', '-IB', launcher, '--prepare-successor', timeout=90)
    profile = bound(STATE / 'profile.json', row['profile_preparation']['sha256'])
    run('systemd-run', '--unit', CONTROLLER, '--service-type=exec', '--property=AllowedCPUs=8',
        '--property=MemoryMax=512M', '--property=MemorySwapMax=0', '--property=OOMPolicy=kill',
        '--property=RuntimeMaxSec=6h5min', '--property=LimitCORE=0', '/usr/bin/python3', '-IB',
        launcher, '--launch-successor', row['roster']['path'])
    owner = props(CONTROLLER, 'ActiveState', 'InvocationID', 'MainPID')
    assert owner['ActiveState'] == 'active' and owner['InvocationID'] and int(owner['MainPID']) > 0
    print(json.dumps(save({'schema': 'foundation-epoch227-98103492-dispatch-v1', 'invocation': invocation,
        'release': release, 'verified_predecessor': verification, 'profile': profile, 'controller': owner,
        'publication_authorized': False})))


if __name__ == '__main__':
    main()
