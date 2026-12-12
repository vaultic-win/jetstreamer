"""Exact metadata binding for the inherited parent compiler; no admission on import."""
import datetime, hashlib, json, os, re, subprocess, runpy
from pathlib import Path
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon229-98994104-bank98989414-parent-build-dec12-v1'
CONTROL=KIT/'controls'
UNIT='qa-foundation-229-98994104-bank98989414-parent-build-dec12-v1.service'
REPO=Path('/home/ubuntu/.jetstreamer-private/foundation229-bank98989414-parent-source-dec12')
REV='71f2e43b1d3a1759828bef17e2ea881203dd3596'
WORKER_KIT=V/'horizon229-98994104-bank98989414-worker-build-dec12-v1'
IMAGE=V/'horizon212-91671049-cargo-clone-dec12-v1/target.raw'
DONOR=V/'horizon212-91671049-parent-build-dec12-v1'
DONOR_IID='94d88448274e4c1c9e4046e550b0449f'
LOCK=V/'horizon-seven-publication-controller-v222/cycle.lock'
COMMON=V/'horizon212-91635541-private-verification-v1/dispatch-v2.py'
COMMON_SHA='c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
FEATURE='epoch229-hourly-window-98994104-bank98989414-qualification'
WORKER_FEATURE='epoch229-hourly-window-98994104-bank98989414'
FEATURES=['epoch229-hourly-transaction-demotion-qualification', 'epoch229-hourly-window-98986209-bank98979572-qualification', 'epoch229-hourly-window-98986209-bank98981869-qualification', 'epoch229-hourly-window-98986209-bank98984299-qualification', 'epoch229-hourly-window-98986209-bank98985338-qualification', 'epoch229-hourly-window-98994104-retained-qualification', 'epoch229-hourly-window-98994104-bank98989414-qualification']
MEMORY=28<<30
IMAGE_BYTES=12<<30
EVIDENCE=256<<20
MAXIMUM=1200
CUSTODY_ALLOWANCE=180
EXPECTED_WORKER_RECIPE_SHA='7b9842e909aa25ab9be158876dfb07cd74963d068edff6375ad2b272a469de8b'

def ref(p):
    p=Path(p)
    with p.open('rb') as f:
        before=os.fstat(f.fileno());sha=hashlib.file_digest(f,'sha256').hexdigest();after=os.fstat(f.fileno())
    for key in ('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns'):
        assert getattr(before,key)==getattr(after,key)==getattr(p.lstat(),key),p
    return dict(path=str(p),sha256=sha)
def file(r):
    p=Path(r['path']);s=p.lstat()
    assert p.resolve(strict=True)==p and p.is_file() and s.st_uid==0 and not s.st_mode&0o222,p
    assert ref(p)['sha256']==r['sha256'],p
    return p
def bound(r):return json.loads(file(r).read_bytes())
def read(p):return bound(ref(p))
def run(*args):return subprocess.check_output([str(a) for a in args],text=True,timeout=120).strip()
def props(unit,keys):return dict(x.split('=',1) for x in run('systemctl','show','-p',','.join(keys),unit).splitlines())
def save(p,d):
    with p.open('x') as f:
        os.fchmod(f.fileno(),0o400);json.dump(d,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    fd=os.open(p.parent,os.O_DIRECTORY|os.O_RDONLY);os.fsync(fd);os.close(fd)
    return ref(p)
def check_window(binding,now):
    deadline=datetime.datetime.fromisoformat(binding['next_routine_not_before_utc'].replace('Z','+00:00')).timestamp()
    assert binding['maximum_seconds']==MAXIMUM and now+MAXIMUM+CUSTODY_ALLOWANCE<deadline,'insufficient parent compiler and verification window'
def no_unit(unit):
    d=props(unit,['ActiveState','MainPID','ControlPID','ControlGroup','Job'])
    assert d==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job=''),d
    assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
def success(unit,iid,cursor,boot):
    assert re.fullmatch('[0-9a-f]{32}',iid) and iid!='0'*32
    no_unit(unit)
    event=json.loads(run('journalctl','-b','--cursor',cursor,'-n','1','-o','json','--no-pager'))
    assert event['__CURSOR']==cursor and event['_PID']=='1' and event['INVOCATION_ID']==iid
    assert event['_BOOT_ID']==boot.replace('-','') and event['MESSAGE'].endswith('Deactivated successfully.')
    return event

def worker_fields(d,rec,launch,admit,recipe,text):
    assert d['schema']=='foundation-229-98994104-bank98989414-candidate-worker-drain-v1'
    for k in ('producer_cgroup_drained','compiler_private_work_tmpfs_drained','retained_output_tmpfs_drained','final_stdio_fixture_checked_retained_executable'):
        assert d[k] is True,k
    assert d['publication_authorized'] is d['replay_admitted'] is False
    iid=d['invocation_id'];assert re.fullmatch('[a-f0-9]{32}',iid) and iid!='0'*32
    assert launch['owner']['InvocationID']==rec['invocation_id']==iid
    assert d['admission']['sha256']==launch['admission']['sha256']==rec['admission_sha256']
    assert rec['source']==admit['source_revision']==recipe['commit']==REV
    assert rec['features']==[recipe['feature']]==[WORKER_FEATURE]
    assert rec['worker_sha256']==d['worker']['sha256'] and re.fullmatch('[a-f0-9]{64}',rec['worker_sha256']) and rec['worker_sha256']!='0'*64
    assert rec['native_tests_sha256']==d['test_transcript']['sha256'] and rec['native_tests_passed']==20
    assert rec['schema']=='foundation-epoch229-98994104-bank98989414-historical-worker-build-v1'
    assert rec['native_test_selectors']==recipe['test_selectors'] and recipe['test_count']==20
    assert [r['argv'] for r in rec['command_results']]==recipe['argv']
    assert all(r['exit_code']==0 and r['index']==i and r['scope']==recipe['command_scopes'][i] for i,r in enumerate(rec['command_results']))
    assert rec['candidate_build_sha256']==rec['worker_sha256']
    assert runpy.run_path(str(Path(__file__).resolve().parent/'artifact_custody.py'))['validate_worker_receipt'](rec,recipe)
    assert d['retained_production_artifact']==rec['production_artifact'] and d['stdio_artifact']==rec['stdio_artifact'] and d['cargo_companion']==rec['cargo_companion']
    assert rec['dependency_test_overlay']==recipe['dependency_test_overlay']
    assert rec['backend']=='solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate'
    assert rec['publication_authorized'] is False and rec['toolchain']=='rustc 1.51.0 (2fd73fabe 2021-03-23)'
    assert admit['unit']=='qa-foundation-229-98994104-bank98989414-worker-build-dec12-v1.service'
    assert admit['maximum_seconds']==1200 and admit['memory_max_bytes']==24<<30
    assert admit['no_swap'] is True and admit['replay_admitted'] is admit['publication_authorized'] is False
    assert launch['owner']['MemoryMax']==str(24<<30) and launch['owner']['MemorySwapMax']=='0'
    tests=[v[v.index('--')-1] for v in recipe['argv'] if v[1]=='test']
    assert tests==recipe['test_selectors']
    assert len(tests)==len(set(tests))==20 and tests[-1]=='worker_remains_alive_across_framed_requests'
    for name in tests:assert text.splitlines().count('test '+name+' ... ok')==1,name
    assert text.count('test result: ok. 1 passed; 0 failed')==20
    return tests

def worker_binding(drain_ref,recipe=None):
    assert Path(drain_ref['path'])==WORKER_KIT/'worker-drain.json'
    d=bound(drain_ref)
    assert d['launch']==ref(WORKER_KIT/'launch.json')
    assert ref(WORKER_KIT/'controls/recipe.json')['sha256']==EXPECTED_WORKER_RECIPE_SHA
    rec=bound(d['receipt']);launch=bound(d['launch']);admit=bound(d['admission'])
    recipe=read(CONTROL/'worker-recipe.json') if recipe is None else recipe;text=file(d['test_transcript']).read_text()
    tests=worker_fields(d,rec,launch,admit,recipe,text)
    worker=file(d['worker']);assert worker==WORKER_KIT/'handback/jetstreamer-historical-worker-v1-6-20'
    assert rec['worker_bytes']==worker.stat().st_size
    bound(d['sealed_custody']);bound(d['postexit_fit']);file(d['compiler_log'])
    boot=admit['boot_id'];assert boot==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    success(admit['unit'],d['invocation_id'],d['pid1_success_cursor'],boot)
    assert not Path('/run/foundation229-cold-worker-handoff-98994104-bank98989414-dec12-v1/payload').is_mount()
    return dict(schema='foundation-229-98994104-bank98989414-parent-worker-binding-v1',worker=d['worker'],worker_drain=drain_ref,
        worker_receipt=d['receipt'],worker_admission=d['admission'],worker_launch=d['launch'],native_tests=tests,
        feature=WORKER_FEATURE,worker_revision=REV,unit=admit['unit'],worker_invocation=d['invocation_id'],
        twenty_native_fixtures_passed=True,pid1_success_verified=True,mount_drained=True,cgroup_drained=True,
        publication_authorized=False,replay_admitted=False)

RELEASE=V/'horizon231-99950049-controls-dec12-v3-native/native-roster-release.json'
WORKER_LAUNCHER=WORKER_KIT/'controls/launch.py'
PREVIOUS_BUILD=V/'horizon231-99950049-controls-dec12-v3-native/accepted-build.json'
PREVIOUS_PREP=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-99950049-consumer-kits-dec12-v3/prepared-kits.json')

def routine_deadline(report):
    assert ref(WORKER_LAUNCHER)['sha256']=='d46984e233a1710647e1d9fdbc590f27842b88d86e3291d5e2da57ab005bb303'
    return runpy.run_path(str(WORKER_LAUNCHER))['validated_window'](report)

def qualified_roster(release_ref, preparation):
    release=bound(release_ref)
    assert release['schema']=='foundation-private-verification-roster-release-v1'
    assert release['publication_authorized'] is release['producer_admitted'] is False
    git=['git','-c','safe.directory='+str(REPO),'-C',str(REPO)]
    tip=run(*git,'rev-parse','origin/account-updates')
    actual=run('runuser','-u','ubuntu','--','git','-C','/home/ubuntu/workspace/jetstreamer','ls-remote','origin','refs/heads/account-updates')
    assert actual.split()==[tip,'refs/heads/account-updates']
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert ref(PREVIOUS_BUILD)['sha256']=='013c275d674c13dba45808ff02b5f92b9a9e22c8f886dbf0639d119a782243d5'
    assert ref(PREVIOUS_PREP)['sha256']=='105655914c351f95f12319bd5adb1e9ff42a84f25189ef39d26b627642e02fe1'
    previous=read(PREVIOUS_BUILD);prior=read(PREVIOUS_PREP);kits=bound(preparation)
    for rev in (REV,release['source_revision']):run(*git,'merge-base','--is-ancestor',rev,tip)
    run(*git,'merge-base','--is-ancestor',previous['source_revision'],release['source_revision'])
    if release_ref['path']==str(RELEASE):
        assert release_ref['sha256']=='2115a0f08931ee65ec51d384b292b3f8136a2330c499e15cfc02f22c3819c1b2' and preparation==ref(PREVIOUS_PREP)
    digests={};receipts={}
    for kind in ('native','collector','fleet'):
        row=kits[kind];kit=Path(row['kit']);assert kit.parent==V and kit.resolve()==kit
        if kind=='native':assert release_ref['path']==str(kit/'native-roster-release.json')
        proof=ref(kit/'accepted-build.json');build=bound(proof)
        drain=read(kit/'verified-drain.json');launch=bound(build['launch']);admit=bound(launch['admission'])
        assert build['tests_passed'] and build['publication_authorized'] is False and build['source_hashes']
        assert build['artifact']==ref(build['artifact']['path']) and Path(build['artifact']['path']).parent==kit/'output'
        assert build['source_revision']==row['source_revision']==release['source_revision']
        assert build['launch']==drain['launch']==ref(kit/'launch.json') and launch['admission']==ref(kit/'admission.json')
        assert build['native_build']==drain['build']==ref(kit/'output/build.json')
        assert drain['physically_drained'] and drain['unit']==row['unit']==admit['unit'] and drain['invocation_id']==launch['owner']['InvocationID']
        assert drain['pid1_success']==build['pid1_success']
        success(drain['unit'],drain['invocation_id'],drain['pid1_success'],boot)
        selectors={test['name'] for test in row['additional_tests']}
        assert {test['name'] for test in prior[kind]['additional_tests']}<=selectors
        for name in selectors:assert 'test '+name+' ... ok' in build['additional_exact_tests'][name].splitlines(),name
        for path,sha in build['source_hashes'].items():assert digests.setdefault(path,sha)==sha,path
        receipts[kind]=proof
    assert release['build']==receipts['native'] and release['roster']==bound(receipts['native'])['artifact']
    for path,sha in digests.items():
        assert hashlib.sha256(subprocess.check_output([*git,'show',tip+':'+path])).hexdigest()==sha,path
    return dict(accepted=receipts,published_tip=tip,release=release_ref,preparation=preparation),release
