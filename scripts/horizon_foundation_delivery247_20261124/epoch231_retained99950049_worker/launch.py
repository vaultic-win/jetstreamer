"""Admit only the pinned historical worker compiler; no parent or replay action."""
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

V = Path('/var/lib/jetstreamer')
KIT = V/'horizon231-99950049-retained-worker-build-dec12-v1'
CONTROL = KIT/'controls'
STATE = Path('/run/foundation231-retained-worker-handoff-99950049-dec12-v1')
UNIT = 'qa-foundation-231-99950049-retained-worker-build-dec12-v1.service'
REPO = Path('/home/ubuntu/.jetstreamer-private/foundation231-runtime99950049-dec12')
SOURCE_BASE = '681cb008b59da9967f5f0f072911ff5f82be3bee'
LOCK = V/'horizon-seven-publication-controller-v222/cycle.lock'
COMMON = V/'horizon212-91635541-private-verification-v1/dispatch-v2.py'
COMMON_SHA = 'c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
MEMORY = 24 << 30
HANDBACK = 64 << 20
EVIDENCE = 64 << 20

HERE = Path(__file__).resolve().parent
RELEASE_SOURCE = (HERE if HERE == CONTROL else HERE.parent/'epoch227_98257605_parent')/'qualified_release.py'
Q = runpy.run_path(str(RELEASE_SOURCE))

def success(unit, iid, cursor, boot):
    h = common()
    h['drained'](unit)
    assert h['clean_success'](unit,iid,boot.replace('-','')) == cursor

def ref(p):
    p = Path(p)
    with p.open('rb') as f:
        return dict(path=str(p), sha256=hashlib.file_digest(f, 'sha256').hexdigest())

def bound(r):
    p = Path(r['path'])
    s = p.lstat()
    assert p.is_file() and not p.is_symlink() and s.st_uid == 0 and s.st_mode & 0o222 == 0
    assert ref(p) == r
    return json.loads(p.read_bytes())

def run(*argv):
    return subprocess.check_output(argv, text=True, timeout=120).strip()

def props(unit, names):
    return dict(row.split('=', 1) for row in run('systemctl', 'show', '-p', ','.join(names), unit).splitlines())

def save(path, body, readable=False):
    with path.open('x') as f:
        os.fchown(f.fileno(), 0, 1000 if readable else 0)
        os.fchmod(f.fileno(), 0o440 if readable else 0o400)
        json.dump(body, f, sort_keys=True, indent=2)
        f.write('\n'); f.flush(); os.fsync(f.fileno())
    fd = os.open(path.parent, os.O_DIRECTORY | os.O_RDONLY)
    os.fsync(fd); os.close(fd)
    return ref(path)

def common():
    assert ref(COMMON)['sha256'] == COMMON_SHA
    return runpy.run_path(str(COMMON))

def check():
    assert __debug__ and os.geteuid() == 0
    assert Path(__file__).resolve() == CONTROL/'launch.py'
    binding = bound(ref(CONTROL/'roster-binding.json'))
    assert binding['schema'] == 'foundation-231-retained-worker-compiler-roster-binding-v1'
    revision = binding['worker_revision']
    assert binding['source_base_revision'] == SOURCE_BASE and binding['compiler_started'] is False
    for name, item in binding['controls'].items():
        assert Path(item['path']) == CONTROL/name and ref(CONTROL/name) == item
    expected = {'qualified_release.py','artifact_custody.py', 'test_contract.py', 'build.py', 'source.py', 'recipe.json', 'worker-sources.json', 'fit.py', 'auxiliary.py', 'prepare-230.py', 'launch.py', 'finish.py'}
    assert set(binding['controls']) == expected
    release = Q['native'](binding['release'],bound,ref,success)
    build = bound(release['build'])
    launch = bound(build['launch'])
    assert release['roster'] == build['artifact'] == ref(release['roster']['path'])
    assert build['tests_passed'] is True and build['publication_authorized'] is False
    assert build['source_revision'] == release['source_revision']
    assert build['invocation_id'] == launch['owner']['InvocationID']
    h = common()
    build_unit = bound(launch['admission'])['unit']
    h['drained'](build_unit)
    cursor = h['clean_success'](build_unit, build['invocation_id'], Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-', ''))
    assert cursor == build['pid1_success']
    git = ['git', '-c', 'safe.directory='+str(REPO), '-C', str(REPO)]
    assert run(*git, 'ls-remote', 'origin', 'refs/heads/account-updates').split()[0] == run(*git, 'rev-parse', 'origin/account-updates')
    run(*git, 'merge-base', '--is-ancestor', SOURCE_BASE, revision)
    run(*git, 'merge-base', '--is-ancestor', revision, 'origin/account-updates')
    for path, digest in build['source_hashes'].items():
        data = subprocess.check_output([*git, 'show', 'origin/account-updates:'+path])
        assert hashlib.sha256(data).hexdigest() == digest, path
    for path, digest in binding['operator_sources'].items():
        data = subprocess.check_output([*git, 'show', 'origin/account-updates:'+path])
        assert hashlib.sha256(data).hexdigest() == digest, path
    recipe = bound(binding['controls']['recipe.json'])
    assert recipe['commit'] == revision
    contract = runpy.run_path(str(CONTROL/'test_contract.py'))
    contract['validate_recipe'](recipe)
    contract['validate_sources'](REPO, revision, CONTROL/'worker-sources.json', recipe)
    contract['validate_sources'](REPO, 'origin/account-updates', CONTROL/'worker-sources.json', recipe)
    for donor in recipe['historical_donor'].values():
        assert ref(donor['path'])==donor
    assert 'worker_remains_alive_across_framed_requests' in recipe['argv'][-1]
    for tool in recipe['toolchain'].values():
        assert ref(tool['path'])['sha256'] == tool['sha256']
    return binding, release

def check_window(binding, now):
    deadline = datetime.datetime.fromisoformat(binding['next_routine_not_before_utc'].replace('Z', '+00:00')).timestamp()
    # 1000 seconds compiler maximum (historical231 donor took 612.505 seconds) plus a separate 180 second custody allowance.
    assert deadline-1800 <= now and now + 1180 < deadline, 'insufficient window before next routine observation'

def main():
    assert sys.argv[1:] in (['check'], ['run']) or (len(sys.argv)==4 and sys.argv[1]=='run')
    binding, release = check()
    if sys.argv[1] == 'check':
        print(json.dumps(dict(binding=ref(CONTROL/'roster-binding.json'), metadata_checks_passed=True, census_started=False)))
        return
    report = dict(path=sys.argv[2],sha256=sys.argv[3]) if len(sys.argv)==4 else binding['report_completion']
    deadline = Q['report'](report,binding['release'],bound,ref,success,lambda b:Q['current_sources'](REPO,b))
    binding = binding | dict(report_completion=report,next_routine_not_before_utc=deadline)
    check_window(binding, time.time())
    assert props(UNIT, ['LoadState', 'ActiveState', 'Job', 'MainPID']) == dict(LoadState='not-found', ActiveState='inactive', Job='', MainPID='0')
    assert not STATE.exists() and not (KIT/'launch.json').exists()
    folder = V/('horizon262-foundation-roster-231-99950049-worker-'+str(time.time_ns()))
    census_ref = json.loads(run(release['roster']['path'], str(folder), '--active-census-ready-226'))
    census = bound(census_ref)
    fitter = runpy.run_path(str(CONTROL/'fit.py'))
    with LOCK.open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        # Handback RAM is charged separately even though most pages belong to the compiler cgroup.
        fit = fitter['live'](census, KIT, {38, 39}, MEMORY+HANDBACK, EVIDENCE)
        assert Q['report'](report,binding['release'],bound,ref,success)==deadline
        check_window(binding, time.time())
        assert props(UNIT, ['LoadState', 'ActiveState', 'Job', 'MainPID']) == dict(LoadState='not-found', ActiveState='inactive', Job='', MainPID='0')
        assert not STATE.exists() and not (KIT/'launch.json').exists()
        STATE.mkdir(mode=0o750); os.chown(STATE, 0, 1000)
        payload = STATE/'payload'; payload.mkdir(mode=0o700)
        run('mount', '-t', 'tmpfs', '-o', 'size=64M,noswap,nodev,nosuid,uid=1000,gid=1000,mode=0700', 'foundation231-99950049-worker-handoff', str(payload))
        assert payload.is_mount() and int(run('findmnt', '-T', str(payload), '-b', '-n', '-o', 'SIZE')) == HANDBACK
        admission = save(STATE/'admission.json', dict(schema='foundation-231-99950049-worker-admission-v1', unit=UNIT,
            utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
            actor=binding['controls']['build.py'], controls=binding['controls'], source_revision=binding['worker_revision'],
            binding=ref(CONTROL/'roster-binding.json'), report_completion=report, roster_release=binding['release'], next_routine_not_before_utc=deadline, native_census=census_ref, fit=fit,
            memory_max_bytes=MEMORY, handback_ram_additional_bytes=HANDBACK, evidence_bytes=EVIDENCE,
            private_tmpfs_bytes_included=8<<30, maximum_seconds=1000, no_swap=True, publication_authorized=False, replay_admitted=False), True)
        opts = ['User=ubuntu', 'Group=ubuntu', 'AllowedCPUs=38-39', 'CPUAffinity=38-39', 'MemoryMax=24G', 'MemorySwapMax=0',
            'TasksMax=160', 'RuntimeMaxSec=1000', 'UMask=0077', 'NoNewPrivileges=yes', 'ProtectSystem=strict',
            'ProtectHome=read-only', 'PrivateNetwork=yes', 'PrivateDevices=yes', 'CapabilityBoundingSet=', 'Restart=no',
            'KillMode=control-group', 'OOMPolicy=kill', 'RestrictSUIDSGID=yes', 'LimitFSIZE=2147483648',
            'TemporaryFileSystem=/work:size=8G,noswap,nodev,nosuid,mode=0700,uid=1000,gid=1000',
            'ReadWritePaths='+str(payload), 'StandardOutput=append:'+str(STATE/'build.log'), 'StandardError=append:'+str(STATE/'build.log')]
        run('systemd-run', '--quiet', '--service-type=exec', '--unit='+UNIT, *['--property='+p for p in opts],
            '--setenv=FOUNDATION_BUILD_ADMISSION_SHA256='+admission['sha256'], '--', '/usr/bin/python3', '-IB', str(CONTROL/'build.py'))
        owner = props(UNIT, ['Id', 'ActiveState', 'MainPID', 'InvocationID', 'ControlGroup', 'AllowedCPUs', 'MemoryMax', 'MemorySwapMax'])
        assert int(owner['MainPID']) > 0 and owner['ActiveState'] == 'active' and owner['AllowedCPUs'] == '38-39'
        assert owner['MemoryMax'] == str(MEMORY) and owner['MemorySwapMax'] == '0'
        print(json.dumps(save(KIT/'launch.json', dict(schema='foundation-231-99950049-worker-launch-v1',
            admission=admission, owner=owner, properties=opts, publication_authorized=False))))

if __name__ == '__main__':
    main()
