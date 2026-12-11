"""Retain the exact failed receipt, then rerun the qualified Rust terminal collector."""
from pathlib import Path
import argparse
import ctypes
import hashlib
import json
import os
import re
import runpy
import stat
import subprocess
import time

V = Path('/var/lib/jetstreamer')
KIT = V/'horizon229-fourth-terminal-schema-recovery-dec11-v1'
STATE = V/'horizon229-98986209-bank98985338-disk-v1'
ROOT = Path('/home/ubuntu/.jetstreamer-private/qualification-229-98986209-bank98985338-disk-v1')
VERIFY = V/'horizon229-98986209-fourth-causal-private-verification-v1'
FAILED = STATE/'terminal.json'
RETAINED = STATE/'terminal-rejected-entry-offset-dec11-v1.json'
UNIT = 'qa-foundation-229-fourth-terminal-schema-recovery-dec11-v1.service'
PRODUCER = 'horizon-qualify-229-98986209-bank98985338-disk-v1.service'
WATCHER = 'epoch229-98986209-bank98985338-disk-terminal-v1.service'
GUARD = 'horizon-229-98986209-bank98985338-disk-protective-v1'
DISPATCH = 'foundation-229-98986209-fourth-causal-verification-dispatch-v1.service'
VERIFIER = 'qa-foundation-229-98986209-fourth-causal-private-verification-v1.service'
COLLECT = 'foundation-229-98986209-fourth-causal-verification-collect-v1.service'
IID = '3e8d70912987480bb7e8efec980faea3'
REGISTRATION = '93169fb8d8cf57af46d42819997134e73a06424c4aa891b32592cbaa987f3589'
FAILURE = '27a6b3b0f2f5f26878c428f4e269c44813cd7881dea6c0e5a48f1da9f8ad95a9'
BUILD = V/'horizon229-98985338-terminal-schema-collector-build-dec11-v1/accepted-build.json'
BUILD_SHA = '13bfb64f5807f52fb0ef97668b89c97e0170468e00ca201f7eb0255dd18930d0'
NATIVE = V/'horizon229-98985338-controls-native-build-dec11-v1/native-roster-release.json'
NATIVE_SHA = '79c8dbe6fdb642f2a68fcdd3442139b22ba865d801efa302312f538015ca222a'
FITTER = V/'horizon229-98985338-terminal-schema-collector-build-dec11-v1/admit.py'
COMMON = V/'horizon230-99665644-stock-disk-v1/launch.py'
MONITOR = 'monitor-hourly229-98986209-bank98985338-disk-terminal'
CHECK = 'check-fourth229-poh-terminal'
CPU = {25}
RAM = 2 << 30
CONTROLLER_RAM = 512 << 20
DISK = 64 << 20
DURATION = 180


def ref(path):
    path = Path(path)
    with path.open('rb') as stream:
        return dict(path=str(path), sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def identity(path):
    st = Path(path).lstat()
    assert stat.S_ISREG(st.st_mode) and Path(path).resolve() == Path(path)
    return dict(device=st.st_dev, inode=st.st_ino, bytes=st.st_size, uid=st.st_uid,
                gid=st.st_gid, mode=st.st_mode, nlink=st.st_nlink,
                mtime_ns=st.st_mtime_ns, ctime_ns=st.st_ctime_ns)


def bound(binding):
    assert ref(binding['path']) == binding, binding['path']
    return json.loads(Path(binding['path']).read_bytes())


def publish(path, body):
    # Qualified attempt-transition lifecycle: exclusive create, immutable mode,
    # file fsync followed by containing directory fsync.
    with Path(path).open('xb') as stream:
        os.fchmod(stream.fileno(), 0o400)
        stream.write((json.dumps(body, indent=2, sort_keys=True)+'\n').encode())
        stream.flush()
        os.fsync(stream.fileno())
    fsync_dir(Path(path).parent)
    return ref(path)


def fsync_dir(path):
    fd = os.open(path, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def rename_noreplace(source, target):
    libc = ctypes.CDLL(None, use_errno=True)
    fn = libc.renameat2
    fn.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    fn.restype = ctypes.c_int
    if fn(-100, os.fsencode(source), -100, os.fsencode(target), 1):
        raise OSError(ctypes.get_errno(), os.strerror(ctypes.get_errno()), str(source))
    fsync_dir(Path(source).parent)
    if Path(source).parent != Path(target).parent:
        fsync_dir(Path(target).parent)


def helper(plan):
    assert ref(COMMON) == plan['common']
    return runpy.run_path(str(COMMON))['common']()


def closed_policy(unit, row, expected_iid):
    assert row['LoadState'] in ('loaded', 'not-found'), (unit, row)
    assert row['ActiveState'] in ('inactive', 'failed'), (unit, row)
    assert row.get('MainPID', '0') == row.get('ControlPID', '0') == '0', (unit, row)
    assert not row.get('ControlGroup', '') and not row['Job'], (unit, row)
    assert row.get('InvocationID', '') in ('', expected_iid), (unit, row)


def closed(plan, include_recovery=True):
    h = helper(plan)
    keys = 'LoadState,ActiveState,MainPID,ControlPID,ControlGroup,Job,InvocationID'
    rows = {}
    expected = dict(plan['closed_invocations'])
    if include_recovery:
        expected[UNIT] = ''
    for unit, iid in expected.items():
        row = h['props'](unit, keys)
        closed_policy(unit, row, iid)
        assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists(), unit
        rows[unit] = row
    boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-', '')
    assert boot == plan['boot_id']
    success = {u: h['clean_success'](u, plan['closed_invocations'][u], boot)
               for u in (PRODUCER, WATCHER)}
    for name in ('admission.json', 'launch.json', 'completion.json', 'verified-drain.json'):
        assert not (VERIFY/name).exists(), name
    return dict(units=rows, pid1_success=success)


def evidence_policy(plan):
    assert plan['schema'] == 'foundation-229-terminal-schema-recovery-plan-v1'
    assert plan['producer_invocation'] == IID and plan['registration_sha256'] == REGISTRATION
    assert plan['failed_terminal']['path'] == str(FAILED) and plan['failed_terminal']['sha256'] == FAILURE
    assert plan['retained_terminal'] == str(RETAINED)
    assert plan['collector_acceptance'] == dict(path=str(BUILD), sha256=BUILD_SHA)
    assert plan['native_release'] == dict(path=str(NATIVE), sha256=NATIVE_SHA)
    assert plan['publication_authorized'] is False and plan['full_poh_verified'] is False
    rows = plan['evidence']['retained_gate_files']
    assert len(rows) == 27 and len({r['reference']['path'] for r in rows}) == 27
    assert plan['evidence']['archive']['path'] == str(ROOT/'output/epoch-229-slots-98978469-98986209.jet')


def unchanged(plan, retained=False):
    evidence_policy(plan)
    for row in plan['evidence']['retained_gate_files']:
        p = Path(row['reference']['path'])
        expected = row['identity']
        if p == FAILED and retained:
            p = RETAINED
            actual = identity(p)
            # A rename changes ctime; its exact before/after values live in the
            # retention ledger. Every other inode/content field must survive.
            assert {k:v for k,v in actual.items() if k != 'ctime_ns'} == {k:v for k,v in expected.items() if k != 'ctime_ns'}
        else:
            assert identity(p) == expected, p
        assert ref(p)['sha256'] == row['reference']['sha256'], p
    archive = plan['evidence']['archive']
    assert identity(archive['path']) == archive['identity']
    failed = bound(dict(path=str(RETAINED if retained else FAILED), sha256=FAILURE))
    assert failed['failure'] == 'changed causal signature, fee, status or vote entry'
    assert failed['state'] == 'failed-needs-repair' and failed['invocation_id'] == IID
    assert failed['launch'] == dict(path=str(STATE/'cadence-registration.json'), sha256=REGISTRATION)
    assert failed['producer_drained'] and failed['guard_drained'] and not failed['publication_authorized']


def consumer_path(value, targets):
    value = value.removesuffix(' (deleted)')
    return any(value == t or value.startswith(t+'/') for t in targets)


def no_consumers(plan, targets=None):
    # Reused exhaustive /proc + mountnamespace + loop lifecycle from the
    # qualified failed-attempt retention operator; never read payload bytes.
    targets = [str(ROOT), str(STATE)] if targets is None else targets
    seen = set()
    checked = 0
    for process in Path('/proc').iterdir():
        if not process.name.isdigit():
            continue
        try:
            ns = (process/'ns/mnt').stat().st_ino
            if ns not in seen:
                for line in (process/'mountinfo').read_text().splitlines():
                    fields = line.split()
                    assert not any(consumer_path(fields[i], targets) for i in (3,4)), ('mount-consumer', process.name)
                seen.add(ns)
            for name in ('cwd', 'root', 'exe'):
                assert not consumer_path(os.readlink(process/name), targets), ('process-consumer', process.name, name)
            for fd in (process/'fd').iterdir():
                try:
                    target = os.readlink(fd)
                except FileNotFoundError:
                    continue
                assert not consumer_path(target, targets), ('fd-consumer', process.name, fd.name)
            for line in (process/'maps').read_text().splitlines():
                parts = line.split(None, 5)
                if len(parts) == 6:
                    assert not consumer_path(parts[5], targets), ('mapped-consumer', process.name)
            checked += 1
        except (FileNotFoundError, ProcessLookupError):
            continue
    for path in Path('/sys/block').glob('loop*/loop/backing_file'):
        assert not consumer_path('/'+path.read_text().strip().lstrip('/'), targets), path
    return dict(processes_checked=checked, mount_namespaces_checked=len(seen), matching_consumers=[])


def qualified(plan):
    build = bound(plan['collector_acceptance'])
    assert build['tests_passed'] is True and build['artifact'] == plan['collector']
    assert ref(build['artifact']['path']) == build['artifact']
    assert build['source_revision'] == '354274254372c859fbaae75c21ebd1e4d09adc96'
    assert len(build['additional_exact_tests']) == 87
    for name, output in build['additional_exact_tests'].items():
        assert '1 passed; 0 failed; 0 ignored' in output and 'test '+name+' ... ok' in output
    b = bound(build['native_build'])
    launch = bound(build['launch'])
    assert b['admission'] == launch['admission'] and b['invocation_id'] == launch['owner']['InvocationID']
    h = helper(plan)
    admission = bound(launch['admission'])
    h['drained'](admission['unit'])
    assert h['clean_success'](admission['unit'], b['invocation_id'], plan['boot_id']) == build['pid1_success']
    repo = Path(plan['source_worktree'])
    git = ['git', '-c', 'safe.directory='+str(repo), '-C', str(repo)]
    tip = subprocess.check_output([*git, 'rev-parse', 'origin/account-updates'], text=True).strip()
    subprocess.run([*git, 'merge-base', '--is-ancestor', build['source_revision'], tip], check=True)
    subprocess.run([*git, 'merge-base', '--is-ancestor', plan['source_revision'], tip], check=True)
    for path, digest in build['source_hashes'].items():
        assert hashlib.sha256(subprocess.check_output([*git, 'show', tip+':'+path])).hexdigest() == digest, path
    for name in ('recover.py', 'worker.py', 'verifier_transition.py'):
        assert hashlib.sha256(subprocess.check_output([*git, 'show', tip+':'+plan['source_directory']+'/'+name])).hexdigest() == ref(KIT/name)['sha256'], name
    return build


def load_plan(digest):
    assert os.geteuid() == 0 and __debug__
    p = bound(dict(path=str(KIT/'plan.json'), sha256=digest))
    evidence_policy(p)
    assert p['actor_sha256'] == ref(KIT/'recover.py')['sha256']
    assert p['worker_sha256'] == ref(KIT/'worker.py')['sha256']
    assert ref(FITTER) == p['fitter'] and ref(NATIVE) == p['native_release']
    return p


def prior_recovery(plan):
    prior = bound(plan['prior_recovery_plan'])
    retention = bound(plan['prior_retention'])
    monitor = bound(plan['prior_monitor'])
    assert prior['schema'] == 'foundation-229-terminal-entry-offset-recovery-plan-v1'
    assert retention['original'] == plan['failed_terminal'] and retention['retained'] == ref(RETAINED)
    assert retention['inode_preserved'] and retention['contents_preserved']
    assert retention['after'] == identity(RETAINED)
    assert monitor['invocation_id'] == '40b937168a324e7290ac5a25c184758a' and monitor['returncode'] == 0
    assert monitor['argv'][1:] == [MONITOR, REGISTRATION]
    assert json.loads(monitor['stdout'])['terminal'] == plan['corrected_terminal'] == ref(FAILED)
    return plan['prior_retention']


def run(digest):
    p = load_plan(digest)
    qualified(p)
    unchanged(p, retained=True)
    retention = prior_recovery(p)
    closed(p)
    assert not (KIT/'output/admission.json').exists()
    h = helper(p)
    native = bound(p['native_release'])
    assert ref(native['roster']['path']) == native['roster']
    folder = V/('horizon262-foundation-roster-229-terminal-recovery-'+str(time.time_ns()))
    census_ref = json.loads(subprocess.check_output([native['roster']['path'], str(folder), '--active-census-ready-226'], timeout=100))
    assert census_ref == ref(folder/'roster.json')
    census = bound(census_ref)
    fit = runpy.run_path(str(FITTER))['live']
    with h['cycle_lock']():
        units = closed(p)
        unchanged(p, retained=True)
        consumers = no_consumers(p)
        budget = fit(census, KIT, CPU, RAM+CONTROLLER_RAM, DISK)
        unchanged(p, retained=True)
        assert closed(p) == units and prior_recovery(p) == retention
        intent = publish(KIT/'output/admission.json', dict(schema='foundation-229-terminal-recovery-intent-v1',
            plan=ref(KIT/'plan.json'), collector=p['collector'], collector_acceptance=p['collector_acceptance'],
            failed_terminal=p['failed_terminal'], before=identity(FAILED), units=units, no_consumers=consumers,
            census=census_ref, fit=budget, recovery_unit=UNIT, publication_authorized=False))
        readonly = {r['reference']['path'] for r in p['evidence']['retained_gate_files'] if r['reference']['path'] != str(FAILED)}
        # The canonical runtime directory is root0555. Match the qualified
        # protected-binder contract: permit receipt creation while read-only
        # binding every existing runtime member, including retained failure.
        readonly.update(str(path) for path in STATE.iterdir())
        assert str(RETAINED) in readonly and str(FAILED) in readonly
        opts = ['AllowedCPUs=25', 'CPUAffinity=25', 'MemoryMax=2G', 'MemorySwapMax=0', 'TasksMax=96',
                'RuntimeMaxSec=180', 'TimeoutStopSec=10', 'KillMode=control-group', 'OOMPolicy=kill', 'Restart=no',
                'PrivateNetwork=yes', 'NoNewPrivileges=yes', 'ProtectSystem=strict', 'ProtectHome=read-only',
                'CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_DAC_OVERRIDE', 'UMask=0077', 'LimitFSIZE=67108864',
                f'ReadWritePaths={KIT}/output', 'ReadOnlyPaths='+' '.join(sorted(readonly))]
        subprocess.run(['systemd-run', '--quiet', '--service-type=exec', '--unit='+UNIT,
            *('--property='+x for x in opts), '--', '/usr/bin/python3', '-IB', str(KIT/'worker.py'), digest], check=True)
        own = h['props'](UNIT, 'InvocationID,MainPID,AllowedCPUs,MemoryMax,MemorySwapMax,ControlGroup')
        assert re.fullmatch('[0-9a-f]{32}', own['InvocationID']) and own['AllowedCPUs'] == '25'
        launch = publish(KIT/'output/launch.json', dict(admission=intent, retention=retention, owner=own))
    deadline = time.monotonic()+DURATION+15
    while h['props'](UNIT, 'ActiveState')['ActiveState'] in ('active', 'activating', 'deactivating'):
        assert time.monotonic() < deadline
        time.sleep(1)
    h['drained'](UNIT)
    cursor = h['clean_success'](UNIT, own['InvocationID'], p['boot_id'])
    result = bound(ref(KIT/'output/result.json'))
    assert result['invocation_id'] == own['InvocationID'] and result['admission'] == intent
    assert result['terminal'] == ref(FAILED) and result['semantic_check']['sha256'] == ref(KIT/'output/semantic-check.json')['sha256']
    unchanged(p, retained=True)
    closed(p, include_recovery=False)
    receipt = publish(KIT/'output/verified-drain.json', dict(schema='foundation-229-terminal-schema-correction-v1',
        launch=launch, retention=retention, prior_monitor=p['prior_monitor'], prior_recovery_plan=p['prior_recovery_plan'], plan=ref(KIT/'plan.json'), invocation_id=own['InvocationID'],
        pid1_success=cursor, cgroup_drained=True, failed_terminal=p['failed_terminal'], retained_terminal=ref(RETAINED),
        corrected_terminal=ref(FAILED), semantic_check=result['semantic_check'], collector=p['collector'],
        collector_acceptance=p['collector_acceptance'], diagnostic=p['evidence']['tuple_diagnostic'],
        diagnostic_drain=p['evidence']['tuple_diagnostic_drain'], original_registration_unchanged=True,
        original_watcher_unchanged=True, archive_identity_unchanged=True, independent_full_poh_verified=False,
        publication_authorized=False))
    print(json.dumps(receipt), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['run'])
    parser.add_argument('plan_sha256')
    args = parser.parse_args()
    run(args.plan_sha256)
