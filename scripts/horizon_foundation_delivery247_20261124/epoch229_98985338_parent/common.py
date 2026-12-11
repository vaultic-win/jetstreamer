"""Exact metadata binding for the inherited parent compiler; no admission on import."""
import datetime, hashlib, json, os, re, subprocess, runpy
from pathlib import Path
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon229-98985338-parent-build-dec11-v1'
CONTROL=KIT/'controls'
UNIT='qa-foundation-229-98985338-parent-build-dec11-v1.service'
REPO=Path('/home/ubuntu/.jetstreamer-private/foundation229-bank-98985338-source-dec11')
REV='2df46606496105da1c9e6da995632724a04314c5'
WORKER_KIT=V/'horizon229-98985338-worker-build-dec11-v1'
IMAGE=V/'horizon230-99641735-parent-cargo-dec10-v1/target.raw'
DONOR=V/'horizon212-91649763-parent-build-dec11-v1'
DONOR_IID='7cd36e4823a947ed890097f1efacc1f9'
LOCK=V/'horizon-seven-publication-controller-v222/cycle.lock'
COMMON=V/'horizon212-91635541-private-verification-v1/dispatch-v2.py'
COMMON_SHA='c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
FEATURE='epoch229-hourly-window-98986209-bank98985338-qualification'
WORKER_FEATURE='epoch229-hourly-window-98986209-bank98985338'
FEATURES=['epoch229-hourly-transaction-demotion-qualification', 'epoch229-hourly-window-98986209-bank98979572-qualification', 'epoch229-hourly-window-98986209-bank98981869-qualification', 'epoch229-hourly-window-98986209-bank98984299-qualification', 'epoch229-hourly-window-98986209-bank98985338-qualification']
MEMORY=28<<30
IMAGE_BYTES=12<<30
EVIDENCE=256<<20
MAXIMUM=1200
CUSTODY_ALLOWANCE=180
EXPECTED_WORKER_IID='5f9b28e292ff4d2a88e2c0ef24a6c9a7'
EXPECTED_WORKER_LAUNCH={'path': '/var/lib/jetstreamer/horizon229-98985338-worker-build-dec11-v1/launch.json', 'sha256': '0f33657d8dfccbf1932b44138ce8a1cd6feb710bf6e6f8a22ea05e0a0eeb8b6a'}
EXPECTED_WORKER_RECIPE_SHA='048b38ff2024ce4327c3b5ddd0e0739a02a3307e6668e8fc6ebc8d16796d3d95'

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
    assert d['schema']=='foundation-229-98985338-candidate-worker-drain-v2'
    for k in ('producer_cgroup_drained','compiler_private_work_tmpfs_drained','retained_output_tmpfs_drained','final_stdio_fixture_checked_retained_executable'):
        assert d[k] is True,k
    assert d['publication_authorized'] is d['replay_admitted'] is False
    iid=d['invocation_id'];assert re.fullmatch('[a-f0-9]{32}',iid) and iid==EXPECTED_WORKER_IID
    assert launch['owner']['InvocationID']==rec['invocation_id']==iid
    assert d['admission']['sha256']==launch['admission']['sha256']==rec['admission_sha256']
    assert rec['source']==admit['source_revision']==recipe['commit']==REV
    assert rec['features']==[recipe['feature']]==[WORKER_FEATURE]
    assert rec['worker_sha256']==d['worker']['sha256'] and re.fullmatch('[a-f0-9]{64}',rec['worker_sha256']) and rec['worker_sha256']!='0'*64
    assert rec['native_tests_sha256']==d['test_transcript']['sha256'] and rec['native_tests_passed']==16
    assert rec['schema']=='foundation-epoch229-98985338-historical-worker-build-v2'
    assert rec['native_test_selectors']==recipe['test_selectors'] and recipe['test_count']==16
    assert [r['argv'] for r in rec['command_results']]==recipe['argv']
    assert all(r['exit_code']==0 and r['index']==i and r['scope']==recipe['command_scopes'][i] for i,r in enumerate(rec['command_results']))
    assert rec['candidate_build_sha256']==rec['worker_sha256']
    assert runpy.run_path(str(Path(__file__).resolve().parent/'artifact_custody.py'))['validate_worker_receipt'](rec,recipe)
    assert d['retained_production_artifact']==rec['production_artifact'] and d['stdio_artifact']==rec['stdio_artifact'] and d['cargo_companion']==rec['cargo_companion']
    assert rec['dependency_test_overlay']==recipe['dependency_test_overlay']
    assert rec['backend']=='solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate'
    assert rec['publication_authorized'] is False and rec['toolchain']=='rustc 1.51.0 (2fd73fabe 2021-03-23)'
    assert admit['unit']=='qa-foundation-229-98985338-worker-build-dec11-v1.service'
    assert admit['maximum_seconds']==1000 and admit['memory_max_bytes']==24<<30
    assert admit['no_swap'] is True and admit['replay_admitted'] is admit['publication_authorized'] is False
    assert launch['owner']['MemoryMax']==str(24<<30) and launch['owner']['MemorySwapMax']=='0'
    tests=[v[v.index('--')-1] for v in recipe['argv'] if v[1]=='test']
    assert tests==recipe['test_selectors']
    assert len(tests)==len(set(tests))==16 and tests[-1]=='worker_remains_alive_across_framed_requests'
    for name in tests:assert text.splitlines().count('test '+name+' ... ok')==1,name
    assert text.count('test result: ok. 1 passed; 0 failed')==16
    return tests

def worker_binding(drain_ref,recipe=None):
    assert Path(drain_ref['path'])==WORKER_KIT/'worker-drain.json'
    d=bound(drain_ref)
    assert d['launch']==EXPECTED_WORKER_LAUNCH==ref(WORKER_KIT/'launch.json')
    assert ref(WORKER_KIT/'controls/recipe.json')['sha256']==EXPECTED_WORKER_RECIPE_SHA
    rec=bound(d['receipt']);launch=bound(d['launch']);admit=bound(d['admission'])
    recipe=read(CONTROL/'worker-recipe.json') if recipe is None else recipe;text=file(d['test_transcript']).read_text()
    tests=worker_fields(d,rec,launch,admit,recipe,text)
    worker=file(d['worker']);assert worker==WORKER_KIT/'handback/jetstreamer-historical-worker-v1-6-20'
    assert rec['worker_bytes']==worker.stat().st_size
    bound(d['sealed_custody']);bound(d['postexit_fit']);file(d['compiler_log'])
    boot=admit['boot_id'];assert boot==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    success(admit['unit'],d['invocation_id'],d['pid1_success_cursor'],boot)
    assert not Path('/run/foundation229-cold-worker-handoff-98985338-dec11-v1/payload').is_mount()
    return dict(schema='foundation-229-98985338-parent-worker-binding-v1',worker=d['worker'],worker_drain=drain_ref,
        worker_receipt=d['receipt'],worker_admission=d['admission'],worker_launch=d['launch'],native_tests=tests,
        feature=WORKER_FEATURE,worker_revision=REV,unit=admit['unit'],worker_invocation=d['invocation_id'],
        sixteen_native_fixtures_passed=True,pid1_success_verified=True,mount_drained=True,cgroup_drained=True,
        publication_authorized=False,replay_admitted=False)
