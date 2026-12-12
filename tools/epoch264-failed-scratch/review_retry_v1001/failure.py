"""The exact historical veto and E229 drain. No host identity query on import."""
import hashlib
import json
import os
from pathlib import Path
import stat

V = Path('/var/lib/jetstreamer')
OLD = V/'horizon264-114149276-original-reference-review-dec12-v2'
JOB = 'qa-foundation-264-114149276-original-reference-proof-dec12-v2.service'
IID = 'd3c669cf9cd04a60855e04287dd84b8c'
BOOT = '6d947943ee2d44eaa0b5bf86f46c9f1f'
PRODUCER = 'c5853b1f687442e3a5a812c4a9e09010'
DISPATCH = '3ac9c90db690467e816848e259da95db'
STDERR = b'Error: incomplete census /proc/3070544\n\nCaused by:\n    process command references original /proc/3070544\n'
# Each row pins an original small file, including the actual descriptor metadata.
# The tuple is path, SHA-256, device, inode, mode, bytes, mtime_ns and ctime_ns.
PINS = {
    'failure': ('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-readonly-proof-failure-dec12-v2/failure.json',
        '1f0a40f654ba232025f8afc5edd1e850e1fd752038e2c5d3df0d57113fbe97a6', 66305, 71042078, 0o400, 3113, 1797079277700720476, 1797079277700720476),
    'journal': ('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-readonly-proof-failure-dec12-v2/proof-journal.json',
        '812909f53170efd9f74c971f5ceea463c6ba845a4e1545e4a68a4b7878560199', 66305, 71042076, 0o400, 29552, 1797079277699441183, 1797079277699441183),
    'waiter': ('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-readonly-proof-failure-dec12-v2/waiter.json',
        '854d2187da83faa437e0102addd88cdb4d21508c52ed55d9665123eb9ee13380', 66305, 71042077, 0o400, 4682, 1797079277700572955, 1797079277700572955),
    'capture': ('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/229-98989676-failure-dec12-v1/capture.json',
        'b4f7f36742791fe1e75559c24bbb9e4daf76af8327f4184d3019403fe6c6e0b2', 66305, 70803140, 0o400, 50372, 1797078909601984688, 1797078909601984688),
    'terminal': ('/var/lib/jetstreamer/horizon229-98994104-bank98989414-disk-v1/terminal.json',
        '41b539c8bc280657e1ed8286e6c5cb4e43c50fa982da2654c591520708922831', 66305, 69242887, 0o400, 6779, 1797078384048377349, 1797078384048377349),
    'registration': ('/var/lib/jetstreamer/horizon229-98994104-bank98989414-disk-v1/cadence-registration.json',
        '0660587026ff84102de350566e72c2ea91766444ab5376324f884a5f3350b6e8', 66305, 68800690, 0o400, 3122, 1797072686259361764, 1797072686260300235),
    'exit': ('/var/lib/jetstreamer/horizon229-98994104-bank98989414-disk-v1/exit/pid1-exit.json',
        '401d1a3f39877c4aabd6d950fde09f7b33619eca4216f1d00e80652d1ea89b90', 66305, 69242883, 0o400, 992, 1797078384011377242, 1797078384011377242),
    'manifest': ('/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v2/manifest.json',
        '698e2c3163410f115784ec9e917b2f7bc56101f9d56a425f9a106d27e880fb83', 66305, 70526905, 0o444, 40829, 1797076955656261879, 1797076955656261879),
    'build': ('/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v2/control/build/accepted.json',
        '959ee308d61d2a86e1dfc2cbae5231b078d045b0d69ee1ef2acc1f66a561e111', 66305, 70528744, 0o400, 4267, 1797077038395830017, 1797077038395830017),
    'launch': ('/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v2/control/proof/launch.json',
        '0b868520a6a5c4e09250bb4f7ddd5b367c3536ab2d623bfc6a075ea7d9e4280b', 66305, 70528722, 0o400, 847, 1797078791720075244, 1797078791720075244),
    'admission': ('/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v2/control/proof/admission.json',
        'aa63e42c6402c3583eab9aabce33fdc5eb91520b8bb3eacd70cf6e8bf24a0f40', 66305, 70528715, 0o400, 4887, 1797078791664923212, 1797078791664923212),
    'release': ('/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v2/control/proof/release.json',
        'df50ef7b6e402bcf955fdaa1c601fbf1a0e992f7b2a14e4832db03585e427605', 66305, 70528724, 0o400, 276, 1797078791720319952, 1797078791720319952),
    'plan': ('/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v2/control/proof/proof-plan.json',
        '33297dd2c6c610c5a9194264f40de38faa61b4b7fc6f9440488dae6185600716', 66305, 70528719, 0o400, 2649, 1797078791665419428, 1797078791665419428),
    'stdout': ('/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v2/output/proof/00.stdout',
        'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 66305, 70528728, 0o400, 0, 1797078791750575426, 1797078816320647756),
    'stderr': ('/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v2/output/proof/00.stderr',
        '462de4d0f71ded8e8eb4e7ba23fead8cdff36a434a99031b4cd1ed9e3b68a00a', 66305, 70528729, 0o400, 105, 1797078816319647754, 1797078816321647759),
}


def ref(name):
    return dict(path=PINS[name][0], sha256=PINS[name][1])


def stamp(s):
    assert stat.S_ISREG(s.st_mode) and s.st_uid == s.st_gid == 0 and s.st_nlink == 1
    return s.st_dev, s.st_ino, stat.S_IMODE(s.st_mode), s.st_size, s.st_mtime_ns, s.st_ctime_ns


def read(name):
    p = Path(PINS[name][0])
    fixed = PINS[name][2:]
    assert p.resolve(strict=True) == p and stamp(p.lstat()) == fixed
    fd = os.open(p, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as stream:
        assert stamp(os.fstat(fd)) == fixed
        data = stream.read(fixed[3]+1)
        assert len(data) == fixed[3] and stamp(os.fstat(fd)) == stamp(p.lstat()) == fixed
    assert p.resolve(strict=True) == p and hashlib.sha256(data).hexdigest() == PINS[name][1]
    return data if name in ('stdout', 'stderr') else json.loads(data)


def drained(row, state):
    assert row['ActiveState'] == state and row['ControlGroup'] == ''
    assert row['MainPID'] == row['ControlPID'] == '0' and not row.get('Job')
    if state == 'failed':
        assert row['Result'] == 'exit-code' and row['ExecMainStatus'] == '1'


def validate(rows):
    assert rows.keys() == PINS.keys()
    f, a, launch, plan = (rows[n] for n in ('failure', 'admission', 'launch', 'plan'))
    assert f['schema'] == 'foundation-264-v2-readonly-proof-stop-v1'
    assert f['bytes_retired'] == a['reported_bytes_retired'] == 0
    assert f['proof_accepted'] is f['publication_authorized'] is a['publication_authorized'] is False
    assert f['drained'] is True and f['unit'] == f['final']['Id'] == a['unit'] == launch['unit'] == JOB
    assert f['invocation_id'] == f['final']['InvocationID'] == launch['owner']['InvocationID'] == IID
    assert launch['owner']['MainPID'] == '3070493' and launch['owner']['ControlGroup'] == '/system.slice/'+JOB
    assert a['phase'] == launch['phase'] == 'proof' and a['selection']['compiled_source_count'] == 704
    assert a['acceptance'] == ref('build') and a['manifest'] == rows['build']['manifest'] == ref('manifest')
    assert a['selection']['release'] == rows['manifest']['native_release']
    assert rows['manifest']['prior_proof_reused'] is False
    assert rows['build']['boot_id'].replace('-', '') == BOOT
    assert a['fit']['cpus'] == [20,21] and a['fit']['siblings'] == [84,85]
    assert a['compiler_release'] == rows['build']['compiler_release'] and a['duration_seconds'] == 780
    assert f['journal'] == ref('journal') and f['coordinator_pid_evidence'] == ref('waiter')
    for n in ('launch', 'admission', 'plan', 'release', 'stdout', 'stderr'):
        assert f[n] == ref(n)
    assert launch['proof_plan'] == ref('plan') and launch['admission'] == plan['admission'] == ref('admission')
    assert rows['release'] == dict(launch=ref('launch'), invocation_id=IID)
    assert [v['shard'] for v in plan['classifications']] == [0,1,2,3]
    assert plan['classifier_build'] == rows['manifest']['original_compiler_acceptance']
    assert rows['stdout'] == b'' and rows['stderr'] == STDERR
    drained(f['final'], 'failed')
    journal = rows['journal']
    assert all(row['_BOOT_ID'] == BOOT for row in journal+rows['waiter'])
    assert all(row['_PID'] == '3070544' for row in rows['waiter'])
    assert any(str(OLD/'finish.py')+' proof' in row['MESSAGE'] for row in rows['waiter'])
    assert f['coordinator_command_reference'] == 'U264J=foundation-264-114149276-retained-verification-dispatch-v1.service'
    assert any(r['_PID'] == '3070493' and r.get('_SYSTEMD_INVOCATION_ID') == IID and
               r['MESSAGE'].strip() == 'process command references original /proc/3070544' for r in journal)
    assert any(r['_PID'] == '1' and r.get('INVOCATION_ID') == IID and
               r['MESSAGE'] == JOB+": Failed with result 'exit-code'." for r in journal)
    c, t, registration, exit_row = (rows[n] for n in ('capture', 'terminal', 'registration', 'exit'))
    assert c['terminal'] == ref('terminal') and c['registration'] == t['launch'] == exit_row['launch'] == ref('registration')
    assert t['pid1_exit'] == ref('exit') and t['producer'] == exit_row['properties']
    assert c['epoch'] == t['epoch'] == registration['epoch'] == 229
    assert c['boot_id'] == t['boot_id'] == exit_row['boot_id'] == BOOT
    assert c['invocation_id'] == t['invocation_id'] == registration['invocation_id'] == exit_row['producer_invocation'] == PRODUCER
    assert t['state'] == 'failed-needs-repair' and t['private_output'] is None
    assert t['guard_drained'] is t['producer_drained'] is True
    assert c['failed_slot'] == 98989676 and c['admitted_target'] == t['last_slot'] == 98994104
    assert c['publication_authorized'] is t['publication_authorized'] is c['verification_launched'] is c['verified_coverage'] is False
    assert registration['unit'] == c['producer']['Id'] == t['unit'] == t['producer']['Id']
    assert registration['main_pid'] == t['producer_pid'] == exit_row['producer_pid'] == 2941189
    assert all(t['producer'][key] == val for key,val in c['producer'].items())
    assert t['producer']['InvocationID'] == PRODUCER and c['dispatcher']['InvocationID'] == DISPATCH
    for failed in (t['producer'], c['producer'], c['dispatcher']):
        drained(failed, 'failed')
    drained(t['guard'], 'inactive')
    assert t['timer']['ActiveState'] == 'inactive' and not t['timer']['Job']
    return dict(v2_proof_invocation=IID, failed_proof=ref('failure'), stopped_e229=ref('capture'),
                terminal=ref('terminal'), compiler=ref('build'), proof_accepted=False,
                protected={n:list(pin) for n,pin in PINS.items()}, bytes_retired=0,
                replay_authorized=False, disposition_authorized=False, publication_authorized=False)


def evidence():
    return validate({n:read(n) for n in PINS})


def closed(C):
    # Invoked only by root preparation and admissions. Keep failed units intact.
    history = evidence()
    assert Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-', '') == BOOT
    for p in (OLD/'control/proof/accepted.json', OLD/'output/proof/result.json'):
        assert not os.path.lexists(p)
    rows = [read('failure')['final'], read('capture')['producer'], read('capture')['dispatcher'], read('terminal')['guard']]
    for row in rows:
        unit = row['Id']
        current = C['props'](unit, ['ActiveState','MainPID','ControlPID','Job','ControlGroup',
                                    'InvocationID','Result','ExecMainStatus','LoadState'])
        if current['ActiveState'] == 'failed':
            assert row['ActiveState'] == 'failed' and current['InvocationID'] == row['InvocationID']
            drained(current, 'failed')
        else:
            drained(current, 'inactive')
            assert current['LoadState'] == 'not-found' and not current.get('InvocationID')
        assert not os.path.lexists(Path('/sys/fs/cgroup/system.slice')/unit)
    timer = read('terminal')['timer']['Id']
    assert C['props'](timer,['ActiveState','Job']) == dict(ActiveState='inactive', Job='')
    return history
