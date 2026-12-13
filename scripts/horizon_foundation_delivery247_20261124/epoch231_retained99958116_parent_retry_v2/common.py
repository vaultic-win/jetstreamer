"""Exact metadata binding for the inherited parent compiler; no admission on import."""
import datetime, hashlib, json, os, re, subprocess, runpy
from pathlib import Path
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon231-99958116-retained-parent-build-dec13-v2'
CONTROL=KIT/'controls'
UNIT='qa-foundation-231-99958116-retained-parent-build-dec13-v2.service'
HERE=Path(__file__).resolve().parent
SETTINGS=HERE/'runtime-settings.json'
CONFIG=json.loads(SETTINGS.read_bytes()) if SETTINGS.exists() else {}
REPO=Path(CONFIG['checkout']) if CONFIG else HERE.parents[2]
REV=CONFIG.get('revision')
SEED_IMAGE=V/'horizon231-99958116-parent-cargo-clone-dec12-v1/target.raw'
SEED_UUID='78c3d779-e1af-4344-90be-2b63bcb359a9'
CLONE=V/'horizon231-99958116-parent-cargo-clone-dec13-v2'
IMAGE=CLONE/'target.raw'
IMAGE_UUID='8c3cbb60-03db-4cd2-bcda-98ea0941a805'
LOCK=V/'horizon-seven-publication-controller-v222/cycle.lock'
COMMON=V/'horizon212-91635541-private-verification-v1/dispatch-v2.py'
COMMON_SHA='c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
FEATURE='epoch231-retained-99958116-diagnostic'
WORKER_FEATURE='epoch231-retained-99958116'
FEATURES=['epoch231-adjacent-99849803-diagnostic', 'epoch231-adjacent-99857650-diagnostic', 'epoch231-adjacent-99865367-diagnostic', 'epoch231-adjacent-99873490-diagnostic', 'epoch231-adjacent-99881173-diagnostic', 'epoch231-checkpoint-continuation-diagnostic', 'epoch231-hourly-checkpoint-diagnostic', 'epoch231-retained-99958116-diagnostic']
MEMORY=28<<30
IMAGE_BYTES=12<<30
EVIDENCE=256<<20
MAXIMUM=900
CUSTODY_ALLOWANCE=180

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
def report_window(reference,release):
    path=Path(reference['path']);root=Path('/home/ubuntu/.codex/diagnostics')
    version=re.fullmatch(r'horizon-foundation-seven-lane-v([0-9]+)',path.parent.name)
    assert version and int(version[1])>=1045 and path.name=='completion.json' and path.parent.parent==root
    completion=bound(reference);observer=bound(completion['observer']);fleet=bound(completion['fleet'])
    assert completion['observer']['path']==str(root/('horizon-resume-observer-20261120-v'+version[1]+'.json'))
    assert completion['fleet']['path']==str(path.with_name('fleet.json'))
    assert completion['controls']['native']==bound(release)['build']
    assert (fleet['observer_receipt'],fleet['observer_sha256'])==(completion['observer']['path'],completion['observer']['sha256'])
    assert fleet['sampled_at_utc']==observer['recorded_at_utc'] and (fleet['first_epoch'],fleet['last_epoch'])==(201,300)
    cadence=observer['cadence'];assert cadence['minimum_interval_seconds']==1800 and cadence['routine_minimum_interval_enforced']
    parse=lambda t:datetime.datetime.fromisoformat(t.replace('Z','+00:00')).timestamp()
    assert parse(cadence['next_routine_observation_not_before_utc'])==parse(observer['recorded_at_utc'])+1800
    return cadence['next_routine_observation_not_before_utc']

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
    assert event['__CURSOR']==cursor and event['_PID']=='1' and event['INVOCATION_ID']==iid and event['UNIT']==unit
    assert event['_BOOT_ID']==boot.replace('-','') and event['MESSAGE'].endswith('Deactivated successfully.')
    return event

def worker_fields(d,rec,launch,admit,recipe,text,expected_worker):
    assert d['schema']=='foundation-231-99958116-candidate-worker-drain-v1'
    for k in ('producer_cgroup_drained','compiler_private_work_tmpfs_drained','retained_output_tmpfs_drained','final_stdio_fixture_checked_retained_executable'):
        assert d[k] is True,k
    assert d['publication_authorized'] is d['replay_admitted'] is d['parent_started'] is False
    iid=d['invocation_id'];assert re.fullmatch('[a-f0-9]{32}',iid) and iid!='0'*32
    assert launch['owner']['InvocationID']==rec['invocation_id']==iid
    assert d['admission']['sha256']==launch['admission']['sha256']==rec['admission_sha256']
    assert rec['source']==admit['source_revision']==recipe['commit']
    assert rec['features']==[recipe['feature']]==[WORKER_FEATURE]
    assert expected_worker==d['worker'] and rec['worker_sha256']==expected_worker['sha256']
    assert re.fullmatch('[a-f0-9]{64}',rec['worker_sha256']) and rec['worker_sha256']!='0'*64
    assert rec['native_tests_sha256']==d['test_transcript']['sha256'] and rec['native_tests_passed']==4
    assert rec['schema']=='foundation-epoch231-99958116-historical-worker-build-v1'
    contract=runpy.run_path(str(HERE/'worker_contract.py'));contract['validate_recipe'](recipe)
    assert rec['native_test_selectors']==recipe['test_selectors'] and recipe['test_count']==4
    assert len(rec['command_results'])==5 and [r['argv'] for r in rec['command_results']]==recipe['argv']
    assert all(r['exit_code']==0 and r['index']==i and r['scope']==recipe['command_scopes'][i] for i,r in enumerate(rec['command_results']))
    assert rec['candidate_build_sha256']==rec['worker_sha256']
    assert runpy.run_path(str(HERE/'worker_artifact_custody.py'))['validate_worker_receipt'](rec,recipe)
    assert d['retained_production_artifact']==rec['production_artifact'] and d['stdio_artifact']==rec['stdio_artifact'] and d['cargo_companion']==rec['cargo_companion']
    assert 'dependency_test_overlay' not in rec and 'dependency_test_overlay' not in recipe
    assert rec['backend']=='solana-v1.6.20-epoch231-checkpoint-continuation-candidate'
    assert rec['publication_authorized'] is False and rec['toolchain']=='rustc 1.51.0 (2fd73fabe 2021-03-23)'
    assert re.fullmatch(r'qa-foundation-231-99958116-retained-worker-build-dec12-v[1-9][0-9]*\.service',admit['unit'])
    assert admit['maximum_seconds']==1000 and admit['memory_max_bytes']==24<<30
    assert admit['no_swap'] is True and admit['replay_admitted'] is admit['publication_authorized'] is False
    assert launch['owner']['MemoryMax']==str(24<<30) and launch['owner']['MemorySwapMax']=='0'
    contract['validate_transcript'](text,recipe)
    return recipe['test_selectors']

def worker_binding(drain_ref,worker_ref,recipe_ref):
    workerkit=Path(drain_ref['path']).parent
    assert workerkit.parent==V and re.fullmatch(r'horizon231-99958116-retained-worker-build-dec12-v[1-9][0-9]*',workerkit.name)
    assert Path(drain_ref['path'])==workerkit/'worker-drain.json'
    assert Path(recipe_ref['path'])==workerkit/'controls/recipe.json'
    assert drain_ref['sha256']=='cf80c6e73d2ba20ca28cfcf6355759a270d87165d1faa29b5b7d7852ff46174b'
    assert recipe_ref['sha256']=='dbccf108ae0ddf129675f76dd7618039c421c59aa89f3206608e3dbe2dca12b5'
    assert worker_ref['sha256']=='f6dff44a8b211a9f0e4e892e6c8b42d2be7c40be617e1773b56c134554fb8773'
    d=bound(drain_ref);assert d['launch']==ref(workerkit/'launch.json')
    rec=bound(d['receipt']);launch=bound(d['launch']);admit=bound(d['admission']);recipe=bound(recipe_ref)
    text=file(d['test_transcript']).read_text()
    tests=worker_fields(d,rec,launch,admit,recipe,text,worker_ref)
    worker=file(worker_ref);assert worker==workerkit/'handback/jetstreamer-historical-worker-v1-6-20'
    assert rec['worker_bytes']==worker.stat().st_size
    bound(d['sealed_custody']);bound(d['postexit_fit']);file(d['compiler_log'])
    boot=admit['boot_id'];assert boot==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    success(admit['unit'],d['invocation_id'],d['pid1_success_cursor'],boot)
    state=Path(launch['admission']['path']).parent
    assert state.parent==Path('/run') and re.fullmatch(r'foundation231-retained-worker-handoff-99958116-dec12-v[1-9][0-9]*',state.name)
    assert Path(launch['admission']['path']).name=='admission.json' and not (state/'payload').is_mount()
    return dict(schema='foundation-231-99958116-parent-worker-binding-v1',worker=worker_ref,worker_drain=drain_ref,worker_recipe=recipe_ref,
        worker_receipt=d['receipt'],worker_admission=d['admission'],worker_launch=d['launch'],native_tests=tests,
        feature=WORKER_FEATURE,worker_revision=rec['source'],unit=admit['unit'],worker_invocation=d['invocation_id'],
        four_native_fixtures_passed=True,pid1_success_verified=True,mount_drained=True,cgroup_drained=True,
        publication_authorized=False,replay_admitted=False)

def exact_test(text,name):
    lines=text.splitlines()
    assert lines.count('running 1 test')==1 and lines.count('test '+name+' ... ok')==1
    results=[x for x in lines if x.startswith('test result:')]
    assert len(results)==1 and results[0].startswith('test result: ok. 1 passed; 0 failed; 0 ignored;')

def donor_binding(r):
    return runpy.run_path(str(HERE/'donor.py'))['inspect_donor'](r,globals())

def clone_fields(c,donor_ref,d,copy,launch,admission):
    assert c['schema']=='foundation-231-99958116-cache-clone-v1' and c['donor']==donor_ref
    assert c['donor_invocation']==d['invocation'] and c['boot_id']==d['boot_id']
    assert c['original_image']['path']==str(SEED_IMAGE) and c['original_image']['filesystem_uuid']==SEED_UUID
    assert c['image']['path']==str(IMAGE) and c['image']['filesystem_uuid']==IMAGE_UUID
    assert c['image']['device']==c['original_image']['device'] and c['image']['inode']!=c['original_image']['inode']
    assert c['original_image']['allocated_bytes']==d['target_image_postexit_allocated_bytes']
    assert c['original_sha256']==c['clone_sha256_before_uuid_change'] and re.fullmatch('[a-f0-9]{64}',c['original_sha256'])
    for image in (c['image'],c['original_image']):
        assert image['bytes']==IMAGE_BYTES and image['uid']==image['gid']==0 and image['links']==1 and image['mode']==0o100600
    assert c['image']['filesystem_uuid']!=c['original_image']['filesystem_uuid']
    assert c['current_loop_devices']==c['direct_consumers']==0 and c['consumer_check']['matching_consumers']==0
    assert c['requires_complete_cargo_readback'] is True and c['replay_admitted'] is c['publication_authorized'] is False
    assert c['declared_cache_products']['files_checked']>=1981 and c['declared_cache_products']['before_uuid']==c['declared_cache_products']['after_uuid']
    assert c['unmounted_filesystem_check'] and c['copy_cgroup_drained'] is True
    assert c['copy']['path']==str(CLONE/'copy.json') and c['launch']['path']==str(CLONE/'launch.json')
    assert c['admission']==copy['admission']==launch['admission'] and c['admission']['path']==str(CLONE/'admission.json')
    assert c['invocation_id']==copy['invocation_id']==launch['owner']['InvocationID']
    assert admission['unit']=='qa-foundation-231-99958116-parent-cargo-clone-dec13-v2.service'
    assert admission['donor']==copy['donor']==donor_ref and admission['native_release']=={
        'path':'/var/lib/jetstreamer/horizon266-115174703-joint-controls-dec13-v2-native/native-roster-release.json',
        'sha256':'151a600843db6137593ce1b69bdaa5d623f3a2f81670412c936c4f258588ed30'}
    assert admission['boot_id']==c['boot_id'] and admission['cpus']==[16,17] and admission['memory']==1<<30 and admission['swap']==0
    assert admission['seed']=={k:v for k,v in c['original_image'].items() if k!='filesystem_uuid'}
    for key in ('image','original_image','original_sha256','clone_sha256_before_uuid_change','declared_cache_products','unmounted_filesystem_check'):
        assert c[key]==copy[key],key
    return True

def released_fields(c,donor_ref,d):
    copy=bound(c['copy']);launch=bound(c['launch']);admission=bound(c['admission'])
    clone_fields(c,donor_ref,d,copy,launch,admission)
    assert c['capture_common']['sha256']==ref(HERE/'common.py')['sha256']
    assert c['capture_actor']['sha256']==ref(HERE/'clone.py')['sha256']
    success(admission['unit'],c['invocation_id'],c['copy_pid1_success'],c['boot_id'])
    return True
