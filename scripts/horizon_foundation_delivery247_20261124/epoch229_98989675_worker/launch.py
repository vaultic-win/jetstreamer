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
KIT = V/'horizon229-98994104-bank98989675-worker-build-dec12-v1'
CONTROL = KIT/'controls'
STATE = Path('/run/foundation229-cold-worker-handoff-98994104-bank98989675-dec12-v1')
UNIT = 'qa-foundation-229-98994104-bank98989675-worker-build-dec12-v1.service'
REPO = Path('/home/ubuntu/.jetstreamer-private/foundation229-sixth-qualification-v1000-dec12')
REV = '2c41352a89e42f26d0ee0a344e36763aa760de70'
LOCK = V/'horizon-seven-publication-controller-v222/cycle.lock'
COMMON = V/'horizon212-91635541-private-verification-v1/dispatch-v2.py'
COMMON_SHA = 'c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
MEMORY = 24 << 30
HANDBACK = 64 << 20
EVIDENCE = 64 << 20

Q=runpy.run_path(str(Path(__file__).resolve().with_name('qualification.py')))
ref,bound=Q['ref'],Q['bound']
MEMBERS={'artifact_custody.py','test_contract.py','runtime-test-workspace.toml','runtime-test.Cargo.lock',
         'build.py','source.py','recipe.json','worker-sources.json','fit.py','launch.py','finish.py','qualification.py','bridge.json'}
PARENT212=dict(path=str(V/'horizon212-91677935-parent-build-dec12-v1/verified-drain.json'),
               sha256='fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784')
DONOR=dict(path=str(V/'horizon229-98994104-bank98989414-worker-build-dec12-v1/worker-drain.json'),
           sha256='adb59d9ec659c63407038b630a6ae7af1729763f887c53761ca8070ad1a7583f')
OLD_WORKER='ffe83e7cb65aef5e615f88925824a89600f12c660836e56c489edcde03ecd3ac'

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
    assert binding['schema']=='foundation-229-sixth-compiler-static-controls-v1'
    assert binding['parent_212_drain']==PARENT212 and binding['donor']==DONOR
    assert binding['cpus']==[0,1,2,3] and binding['physical_cpus']==[0,1,2,3,64,65,66,67]
    assert binding['runtime_limit']==1440 and binding['custody_window']==180 and binding['memory']==MEMORY
    assert binding['handback_bytes']==HANDBACK and binding['evidence_bytes']==EVIDENCE
    assert binding['native_release']==Q['RELEASE'] and binding['accepted_controls']==Q['ACCEPTED']
    assert binding['publication_authorized'] is False and set(binding['controls'])==MEMBERS
    Q['sealed'](CONTROL)
    assert {p.name for p in CONTROL.iterdir()}==MEMBERS|{'static-binding.json','SHA256SUMS','deployment-seal-receipt.json'}
    for name,item in binding['controls'].items():
        assert item['sha256']==binding['operator_sources'][Q['REL']+'/'+name]
        assert ref(CONTROL/name)==item and (CONTROL/name).lstat().st_uid==0 and not (CONTROL/name).lstat().st_mode&0o222
    recipe=bound(binding['controls']['recipe.json'])
    assert recipe['commit']==REV
    runpy.run_path(str(CONTROL/'test_contract.py'))['validate_recipe'](recipe)
    for tool in recipe['toolchain'].values():assert ref(tool['path'])['sha256']==tool['sha256']
    return binding

def check(report_ref,selection=None):
    binding=static()
    h=common()
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    p=bound(PARENT212)
    assert p['unit']=='qa-foundation-212-91677935-parent-build-dec12-v1.service'
    assert p['invocation']=='9d0f55b3fa68404fa74c79f81e2d3e9b' and p['boot_id'].replace('-','')==boot
    assert p['cgroup_drained'] is p['mount_drained'] is p['tests_passed'] is True
    Q['physical_success'](p['unit'],p['invocation'],p['pid1_success_cursor'])
    donor=bound(DONOR)
    assert donor['producer_cgroup_drained'] is donor['retained_output_tmpfs_drained'] is True
    assert donor['worker']['sha256']==OLD_WORKER and donor['final_stdio_fixture_checked_retained_executable']
    assert bound(donor['receipt'])['native_tests_passed']==20
    Q['physical_success'](bound(donor['admission'])['unit'],donor['invocation_id'],donor['pid1_success_cursor'])
    tip=Q['origin']()
    Q['provenance'](tip,binding['operator_revision'],binding['operator_sources'],bound(binding['controls']['worker-sources.json']))
    verified,release=Q['controls'](tip,selection)
    binding.update(accepted_controls=verified['accepted'],native_release=verified['release'],
        published_revision=tip,qualified_controls=verified,selected_pair=selection,
        next_routine_not_before_utc=Q['report'](report_ref,verified['accepted'],time.time()))
    return binding,release

def check_window(binding, now):
    deadline = datetime.datetime.fromisoformat(binding['next_routine_not_before_utc'].replace('Z', '+00:00')).timestamp()
    # 1440 seconds compiler maximum (1110.411874s measured predecessor with two fewer feature graphs) plus a separate 180 second custody allowance.
    assert now + 1620 < deadline, 'insufficient window before next routine observation'

def main():
    if sys.argv[1:]==['static-check']:
        static();print(json.dumps(dict(controls=ref(CONTROL/'static-binding.json'),static_checks_passed=True)));return
    assert len(sys.argv) in (4,8) and sys.argv[1] in ('check','run')
    report_ref=dict(path=sys.argv[2],sha256=sys.argv[3])
    selection=[dict(path=sys.argv[i],sha256=sys.argv[i+1]) for i in (4,6)] if len(sys.argv)==8 else None
    binding,release=check(report_ref,selection)
    check_window(binding,time.time())
    if sys.argv[1] == 'check':
        print(json.dumps(dict(binding=ref(CONTROL/'static-binding.json'), metadata_checks_passed=True, census_started=False)))
        return
    check_window(binding, time.time())
    assert props(UNIT, ['LoadState', 'ActiveState', 'Job', 'MainPID']) == dict(LoadState='not-found', ActiveState='inactive', Job='', MainPID='0')
    assert not os.path.lexists(STATE) and not (KIT/'launch.json').exists()
    folder = V/('horizon262-foundation-roster-229-98994104-bank98989675-worker-'+str(time.time_ns()))
    census_ref = json.loads(run(release['roster']['path'], str(folder), '--active-census-ready-226'))
    census = bound(census_ref)
    fitter = runpy.run_path(str(CONTROL/'fit.py'))
    with LOCK.open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        # Handback RAM is charged separately even though most pages belong to the compiler cgroup.
        fit = fitter['live'](census, KIT, {0,1,2,3}, MEMORY+HANDBACK, EVIDENCE)
        check_window(binding, time.time())
        assert props(UNIT, ['LoadState', 'ActiveState', 'Job', 'MainPID']) == dict(LoadState='not-found', ActiveState='inactive', Job='', MainPID='0')
        assert not os.path.lexists(STATE) and not (KIT/'launch.json').exists()
        STATE.mkdir(mode=0o750); os.chown(STATE, 0, 1000)
        payload = STATE/'payload'; payload.mkdir(mode=0o700)
        run('mount', '-t', 'tmpfs', '-o', 'size=64M,noswap,nodev,nosuid,uid=1000,gid=1000,mode=0700', 'foundation229-98994104-bank98989675-worker-handoff', str(payload))
        assert payload.is_mount() and int(run('findmnt', '-T', str(payload), '-b', '-n', '-o', 'SIZE')) == HANDBACK
        admission = save(STATE/'admission.json', dict(schema='foundation-229-98994104-bank98989675-worker-admission-v1', unit=UNIT,
            utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
            actor=binding['controls']['build.py'], controls=binding['controls'], source_revision=REV,
            qualified_controls=binding['qualified_controls'], selected_pair=selection, cpus=[0,1,2,3],
            binding=ref(CONTROL/'static-binding.json'), report_completion=report_ref,accepted_controls=binding['accepted_controls'],native_release=binding['native_release'],published_revision=binding['published_revision'],native_census=census_ref, fit=fit,
            memory_max_bytes=MEMORY, handback_ram_additional_bytes=HANDBACK, evidence_bytes=EVIDENCE,
            private_tmpfs_bytes_included=8<<30, maximum_seconds=1440, no_swap=True, publication_authorized=False, replay_admitted=False), True)
        opts = ['User=ubuntu', 'Group=ubuntu', 'AllowedCPUs=0-3', 'CPUAffinity=0-3', 'MemoryMax=24G', 'MemorySwapMax=0',
            'TasksMax=160', 'RuntimeMaxSec=1440', 'UMask=0077', 'NoNewPrivileges=yes', 'ProtectSystem=strict',
            'ProtectHome=read-only', 'PrivateNetwork=yes', 'PrivateDevices=yes', 'CapabilityBoundingSet=', 'Restart=no',
            'KillMode=control-group', 'OOMPolicy=kill', 'RestrictSUIDSGID=yes', 'LimitFSIZE=2147483648',
            'TemporaryFileSystem=/work:size=8G,noswap,nodev,nosuid,mode=0700,uid=1000,gid=1000',
            'ReadWritePaths='+str(payload), 'StandardOutput=append:'+str(STATE/'build.log'), 'StandardError=append:'+str(STATE/'build.log')]
        check_window(binding,time.time())
        assert 0<=time.time()-census['recorded_unix_seconds']<90
        run('systemd-run', '--quiet', '--service-type=exec', '--unit='+UNIT, *['--property='+p for p in opts],
            '--setenv=FOUNDATION_BUILD_ADMISSION_SHA256='+admission['sha256'], '--', '/usr/bin/python3', '-IB', str(CONTROL/'build.py'))
        owner = props(UNIT, ['Id', 'ActiveState', 'MainPID', 'InvocationID', 'ControlGroup', 'AllowedCPUs', 'MemoryMax', 'MemorySwapMax'])
        assert int(owner['MainPID']) > 0 and owner['ActiveState'] == 'active' and owner['AllowedCPUs'] == '0-3'
        assert owner['Id']==UNIT and owner['ControlGroup']=='/system.slice/'+UNIT and len(owner['InvocationID'])==32
        assert owner['MemoryMax'] == str(MEMORY) and owner['MemorySwapMax'] == '0'
        print(json.dumps(save(KIT/'launch.json', dict(schema='foundation-229-98994104-bank98989675-worker-launch-v1',
            admission=admission, report_completion=report_ref, selected_pair=selection, owner=owner, properties=opts, publication_authorized=False))))

if __name__ == '__main__':
    main()
