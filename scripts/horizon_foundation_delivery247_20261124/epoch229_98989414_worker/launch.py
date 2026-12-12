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
KIT = V/'horizon229-98994104-bank98989414-worker-build-dec12-v1'
CONTROL = KIT/'controls'
STATE = Path('/run/foundation229-cold-worker-handoff-98994104-bank98989414-dec12-v1')
UNIT = 'qa-foundation-229-98994104-bank98989414-worker-build-dec12-v1.service'
REPO = Path('/home/ubuntu/.jetstreamer-private/foundation229-bank98989414-discriminator-dec12')
REV = '71f2e43b1d3a1759828bef17e2ea881203dd3596'
LOCK = V/'horizon-seven-publication-controller-v222/cycle.lock'
COMMON = V/'horizon212-91635541-private-verification-v1/dispatch-v2.py'
COMMON_SHA = 'c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
MEMORY = 24 << 30
HANDBACK = 64 << 20
EVIDENCE = 64 << 20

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

def static():
    assert __debug__ and os.geteuid()==0 and Path(__file__).resolve()==CONTROL/'launch.py'
    binding=bound(ref(CONTROL/'static-binding.json'))
    assert binding['worker_revision']==REV and binding['compile_admitted'] is False
    names={'artifact_custody.py','test_contract.py','runtime-test-workspace.toml','runtime-test.Cargo.lock','build.py','source.py','recipe.json','worker-sources.json','fit.py','launch.py','finish.py'}
    assert set(binding['controls'])==names
    for name,item in binding['controls'].items():
        assert ref(CONTROL/name)==item and (CONTROL/name).lstat().st_uid==0 and not (CONTROL/name).lstat().st_mode&0o222
    recipe=bound(binding['controls']['recipe.json'])
    assert recipe['commit']==REV
    runpy.run_path(str(CONTROL/'test_contract.py'))['validate_recipe'](recipe)
    for tool in recipe['toolchain'].values():assert ref(tool['path'])['sha256']==tool['sha256']
    return binding

def validated_window(report_ref):
    p=Path(report_ref['path']);diag=Path('/home/ubuntu/.codex/diagnostics')
    import re
    v=re.fullmatch('horizon-foundation-seven-lane-v([0-9]+)',p.parent.name)
    assert p.resolve()==p and p.parent.parent==diag and p.name=='completion.json' and v and int(v[1])>=985
    c=bound(report_ref)
    assert c['observer']['path']==str(diag/f'horizon-resume-observer-20261120-v{v[1]}.json') and c['fleet']['path']==str(p.parent/'fleet.json')
    obs=bound(c['observer']);fleet=bound(c['fleet']);cad=obs['cadence']
    assert cad['observation_reason']=='routine' and cad['routine_minimum_interval_enforced'] and cad['minimum_interval_seconds']==1800
    assert fleet['first_epoch']==201 and fleet['last_epoch']==300 and fleet['observer_receipt']==c['observer']['path'] and fleet['observer_sha256']==c['observer']['sha256']
    assert fleet['sampled_at_utc']==obs['recorded_at_utc']
    ts=lambda v:datetime.datetime.fromisoformat(v.replace('Z','+00:00')).timestamp()
    assert ts(cad['next_routine_observation_not_before_utc'])==ts(obs['recorded_at_utc'])+1800 and ts(obs['recorded_at_utc'])<=time.time()
    return cad['next_routine_observation_not_before_utc']

def check(report_ref):
    binding=static();binding['next_routine_not_before_utc']=validated_window(report_ref)
    h=common();boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    parent_ref=binding['parent_212_drain'];parent=bound(parent_ref)
    assert parent['unit']=='qa-foundation-212-91671049-parent-build-dec12-v1.service'
    assert parent['cgroup_drained'] and parent['mount_drained'] and parent['tests_passed']
    h['drained'](parent['unit'])
    assert parent['pid1_success_cursor']==h['clean_success'](parent['unit'],parent['invocation'],boot)
    git=['git','-c','safe.directory='+str(REPO),'-C',str(REPO)]
    tip=run(*git,'rev-parse','origin/account-updates')
    assert run('runuser','-u','ubuntu','--','git','-C','/home/ubuntu/workspace/jetstreamer','ls-remote','origin','refs/heads/account-updates').split()==[tip,'refs/heads/account-updates']
    for base in [REV,binding['operator_revision'],binding['roster_revision']]:run(*git,'merge-base','--is-ancestor',base,tip)
    sources=dict(binding['operator_sources']);refs={};kits=bound(binding['shared_preparation'])
    for kind in ('native','collector','fleet'):
        kp=V/f'horizon231-99950049-controls-dec12-v3-{kind}';row=kits[kind];assert row['kit']==str(kp)
        proof=ref(kp/'accepted-build.json');b=bound(proof);dr=bound(ref(kp/'verified-drain.json'));launch=bound(b['launch']);admit=bound(launch['admission'])
        assert b['tests_passed'] and b['publication_authorized'] is False and b['source_hashes']
        assert b['source_revision']==row['source_revision']==binding['roster_revision']
        assert b['launch']==dr['launch']==ref(kp/'launch.json') and launch['admission']==ref(kp/'admission.json')
        assert dr['physically_drained'] and dr['unit']==admit['unit']==row['unit'] and dr['invocation_id']==launch['owner']['InvocationID']
        assert b['artifact']==ref(b['artifact']['path']) and b['native_build']==dr['build']==ref(kp/'output/build.json')
        h['drained'](dr['unit']);assert dr['pid1_success']==b['pid1_success']==h['clean_success'](dr['unit'],dr['invocation_id'],boot)
        for test in row['additional_tests']:
            assert 'test '+test['name']+' ... ok' in b['additional_exact_tests'][test['name']].splitlines()
        refs[kind]=proof
        for path,digest in b['source_hashes'].items():assert sources.setdefault(path,digest)==digest
    for path,digest in sources.items():
        data=subprocess.check_output([*git,'show',tip+':'+path])
        assert hashlib.sha256(data).hexdigest()==digest,path
    release_ref=ref(V/'horizon231-99950049-controls-dec12-v3-native/native-roster-release.json')
    release=bound(release_ref);assert release['build']==refs['native'] and release['roster']==bound(refs['native'])['artifact']
    binding.update(accepted_controls=refs,native_release=release_ref,published_revision=tip)
    return binding,release

def check_window(binding, now):
    deadline = datetime.datetime.fromisoformat(binding['next_routine_not_before_utc'].replace('Z', '+00:00')).timestamp()
    # 1200 seconds compiler maximum (952.650328s measured predecessor with two fewer feature graphs) plus a separate 180 second custody allowance.
    assert now + 1380 < deadline, 'insufficient window before next routine observation'

def main():
    if sys.argv[1:]==['static-check']:
        static();print(json.dumps(dict(controls=ref(CONTROL/'static-binding.json'),static_checks_passed=True)));return
    assert len(sys.argv)==4 and sys.argv[1] in ('check','run')
    report_ref=dict(path=sys.argv[2],sha256=sys.argv[3]);binding,release=check(report_ref)
    check_window(binding,time.time())
    if sys.argv[1] == 'check':
        print(json.dumps(dict(binding=ref(CONTROL/'static-binding.json'), metadata_checks_passed=True, census_started=False)))
        return
    check_window(binding, time.time())
    assert props(UNIT, ['LoadState', 'ActiveState', 'Job', 'MainPID']) == dict(LoadState='not-found', ActiveState='inactive', Job='', MainPID='0')
    assert not STATE.exists() and not (KIT/'launch.json').exists()
    folder = V/('horizon262-foundation-roster-229-98994104-bank98989414-worker-'+str(time.time_ns()))
    census_ref = json.loads(run(release['roster']['path'], str(folder), '--active-census-ready-226'))
    census = bound(census_ref)
    fitter = runpy.run_path(str(CONTROL/'fit.py'))
    with LOCK.open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        # Handback RAM is charged separately even though most pages belong to the compiler cgroup.
        fit = fitter['live'](census, KIT, {20, 21}, MEMORY+HANDBACK, EVIDENCE)
        check_window(binding, time.time())
        assert props(UNIT, ['LoadState', 'ActiveState', 'Job', 'MainPID']) == dict(LoadState='not-found', ActiveState='inactive', Job='', MainPID='0')
        assert not STATE.exists() and not (KIT/'launch.json').exists()
        STATE.mkdir(mode=0o750); os.chown(STATE, 0, 1000)
        payload = STATE/'payload'; payload.mkdir(mode=0o700)
        run('mount', '-t', 'tmpfs', '-o', 'size=64M,noswap,nodev,nosuid,uid=1000,gid=1000,mode=0700', 'foundation229-98994104-bank98989414-worker-handoff', str(payload))
        assert payload.is_mount() and int(run('findmnt', '-T', str(payload), '-b', '-n', '-o', 'SIZE')) == HANDBACK
        admission = save(STATE/'admission.json', dict(schema='foundation-229-98994104-bank98989414-worker-admission-v1', unit=UNIT,
            utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
            actor=binding['controls']['build.py'], controls=binding['controls'], source_revision=REV,
            binding=ref(CONTROL/'static-binding.json'), report_completion=report_ref,accepted_controls=binding['accepted_controls'],native_release=binding['native_release'],published_revision=binding['published_revision'],native_census=census_ref, fit=fit,
            memory_max_bytes=MEMORY, handback_ram_additional_bytes=HANDBACK, evidence_bytes=EVIDENCE,
            private_tmpfs_bytes_included=8<<30, maximum_seconds=1200, no_swap=True, publication_authorized=False, replay_admitted=False), True)
        opts = ['User=ubuntu', 'Group=ubuntu', 'AllowedCPUs=20-21', 'CPUAffinity=20-21', 'MemoryMax=24G', 'MemorySwapMax=0',
            'TasksMax=160', 'RuntimeMaxSec=1200', 'UMask=0077', 'NoNewPrivileges=yes', 'ProtectSystem=strict',
            'ProtectHome=read-only', 'PrivateNetwork=yes', 'PrivateDevices=yes', 'CapabilityBoundingSet=', 'Restart=no',
            'KillMode=control-group', 'OOMPolicy=kill', 'RestrictSUIDSGID=yes', 'LimitFSIZE=2147483648',
            'TemporaryFileSystem=/work:size=8G,noswap,nodev,nosuid,mode=0700,uid=1000,gid=1000',
            'ReadWritePaths='+str(payload), 'StandardOutput=append:'+str(STATE/'build.log'), 'StandardError=append:'+str(STATE/'build.log')]
        run('systemd-run', '--quiet', '--service-type=exec', '--unit='+UNIT, *['--property='+p for p in opts],
            '--setenv=FOUNDATION_BUILD_ADMISSION_SHA256='+admission['sha256'], '--', '/usr/bin/python3', '-IB', str(CONTROL/'build.py'))
        owner = props(UNIT, ['Id', 'ActiveState', 'MainPID', 'InvocationID', 'ControlGroup', 'AllowedCPUs', 'MemoryMax', 'MemorySwapMax'])
        assert int(owner['MainPID']) > 0 and owner['ActiveState'] == 'active' and owner['AllowedCPUs'] == '20-21'
        assert owner['MemoryMax'] == str(MEMORY) and owner['MemorySwapMax'] == '0'
        print(json.dumps(save(KIT/'launch.json', dict(schema='foundation-229-98994104-bank98989414-worker-launch-v1',
            admission=admission, report_completion=report_ref, owner=owner, properties=opts, publication_authorized=False))))

if __name__ == '__main__':
    main()
