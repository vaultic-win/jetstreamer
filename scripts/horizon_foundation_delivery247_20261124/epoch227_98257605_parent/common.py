"""Exact bindings for the retained epoch 227 Cargo compiler; importing performs no admission."""
import datetime, hashlib, json, os, re, subprocess, runpy
from pathlib import Path
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon227-98257605-parent-build-dec12-v1'
CONTROL=KIT/'controls'
UNIT='qa-foundation-227-98257605-parent-build-dec12-v1.service'
HERE=Path(__file__).resolve().parent
SETTINGS=HERE/'runtime-settings.json'
CONFIG=json.loads(SETTINGS.read_bytes()) if SETTINGS.exists() else {}
REPO=Path(CONFIG['checkout']) if CONFIG else HERE.parents[2]
REV=CONFIG.get('revision')
IMAGE=V/'horizon230-99641735-parent-cargo-dec10-v1/target.raw'
IMAGE_UUID='482cfde7-ae3e-4b37-944d-d392fc8819ed'
LOCK=V/'horizon-seven-publication-controller-v222/cycle.lock'
MEMORY=28<<30
IMAGE_BYTES=12<<30
EVIDENCE=256<<20
MAXIMUM=1200
CUSTODY_ALLOWANCE=180
C=runpy.run_path(str(HERE/'contract.py'))
FEATURES=C['FEATURES']
WORKER=CONFIG.get('worker')
WORKER_ACCEPTANCE=CONFIG.get('worker_acceptance')
SOURCE=C['SOURCE']
CUSTODY={'path':str(V/'horizon227-98217355-successor-bootstrap-intake-v1/custody.json'),'sha256':'8a3d43005012bfc84486c020a5e0679a57c41ffeed51d832b43f15faaf15f9f2'}
NATIVE_RELEASE={'path':str(V/'horizon212-264-266-corrective-native-build-dec12-v1/native-roster-release.json'),'sha256':'f68f2f1e571c92634e232f990469570f02c0435e485d2443cbe5c61d0c285e16'}
def ref(p):
    p=Path(p)
    with p.open('rb') as f:
        before=os.fstat(f.fileno());sha=hashlib.file_digest(f,'sha256').hexdigest();after=os.fstat(f.fileno())
    for k in ('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns'):
        assert getattr(before,k)==getattr(after,k)==getattr(p.lstat(),k),p
    return {'path':str(p),'sha256':sha}
def file(r):
    p=Path(r['path']);s=p.lstat()
    assert p.resolve(strict=True)==p and p.is_file() and s.st_uid==0 and not s.st_mode&0o222 and s.st_nlink==1,p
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
def report_window(reference):
    path=Path(reference['path']);root=Path('/home/ubuntu/.codex/diagnostics')
    version=re.fullmatch(r'horizon-foundation-seven-lane-v([0-9]+)',path.parent.name)
    assert version and int(version[1])>=977 and path.name=='completion.json' and path.parent.parent==root
    completion=bound(reference);observer=bound(completion['observer']);fleet=bound(completion['fleet'])
    assert completion['observer']['path']==str(root/('horizon-resume-observer-20261120-v'+version[1]+'.json'))
    assert completion['fleet']['path']==str(path.with_name('fleet.json'))
    assert completion['controls']['native']==bound(NATIVE_RELEASE)['build']
    assert (fleet['observer_receipt'],fleet['observer_sha256'])==(completion['observer']['path'],completion['observer']['sha256'])
    assert fleet['sampled_at_utc']==observer['recorded_at_utc'] and (fleet['first_epoch'],fleet['last_epoch'])==(201,300)
    cadence=observer['cadence'];assert cadence['minimum_interval_seconds']==1800 and cadence['routine_minimum_interval_enforced']
    parse=lambda t:datetime.datetime.fromisoformat(t.replace('Z','+00:00')).timestamp()
    assert parse(cadence['next_routine_observation_not_before_utc'])==parse(observer['recorded_at_utc'])+1800
    return cadence['next_routine_observation_not_before_utc']

def check_window(binding,now):
    deadline=datetime.datetime.fromisoformat(binding['next_routine_not_before_utc'].replace('Z','+00:00')).timestamp()
    assert binding['maximum_seconds']==MAXIMUM and deadline-1800<=now and now+MAXIMUM+CUSTODY_ALLOWANCE<deadline,'insufficient compiler and independent verification window'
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

def exact_test(text,name):
    lines=text.splitlines()
    assert lines.count('running 1 test')==1 and lines.count('test '+name+' ... ok')==1
    results=[x for x in lines if x.startswith('test result:')]
    assert len(results)==1 and results[0].startswith('test result: ok. 1 passed; 0 failed; 0 ignored;')

def worker_binding(acceptance=None):
    acceptance=acceptance or WORKER_ACCEPTANCE
    assert acceptance['path']==C['TEMPLATE']['worker_acceptance']['path']
    w=bound(acceptance);worker=w['artifact']
    assert worker['path']==C['TEMPLATE']['worker']['path'] and file(worker)
    if CONFIG:assert (worker,acceptance)==(WORKER,WORKER_ACCEPTANCE)
    wk=Path(acceptance['path']).parent
    known=REPO/'scripts/horizon_foundation_delivery247_20261124/epoch227_98257605_worker/contract.py'
    assert ref(known)['sha256']==ref(wk/'contract.py')['sha256']
    wc=runpy.run_path(str(wk/'contract.py'))
    b=bound(w['build']);l=bound(w['launch']);a=bound(w['admission'])
    assert w['cgroup_drained'] is w['private_mount_namespace_drained'] is True
    assert w['artifact']==b['artifact'] and w['invocation_id']==b['invocation_id']==l['owner']['InvocationID']
    assert w['admission']==l['admission'] and a['unit']==wc['UNIT'] and w['source_manifest']==b['source_manifest']
    sm=bound(a['source']);wc['validate_build'](sm,b,w['admission'],w['invocation_id'])
    assert w['commands']==b['commands'] and w['tests_passed']==b['tests_passed']==10
    assert w['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    success(a['unit'],w['invocation_id'],w['pid1_success'],w['boot_id'])
    file(w['independent_validator']);bound(CUSTODY)
    for row in bound(w['source_manifest']):
        p=REPO/row['file'];raw=os.readlink(p).encode() if p.is_symlink() else p.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==row['sha256'] and len(raw)==row['bytes'],p
    C['source_fields'](SOURCE,json.loads((HERE/'source-preparation.json').read_bytes()))
    for name in ('checkpoint_names','predecessor_segment'):file(C['TEMPLATE'][name])
    return dict(schema='foundation-227-98257605-retained-worker-binding-v1',worker=worker,worker_acceptance=acceptance,
        source=SOURCE,worker_source_manifest=w['source_manifest'],bootstrap_custody=CUSTODY,checkpoint_names=C['TEMPLATE']['checkpoint_names'],
        predecessor_segment=C['TEMPLATE']['predecessor_segment'],worker_rebuilt=False,publication_authorized=False,replay_admitted=False)

def donor_binding(r):
    return runpy.run_path(str(HERE/'donor.py'))['inspect_donor'](r,globals())

def released_fields(c,donor_ref,d):
    assert c['schema']=='foundation-227-98257605-cache-custody-v1' and c['donor']==donor_ref
    assert c['donor_invocation']==d['invocation'] and c['boot_id']==d['boot_id']
    assert c['image']['filesystem_uuid']==d['image_filesystem_uuid']==IMAGE_UUID
    assert c['image']['allocated_bytes']==d['target_image_postexit_allocated_bytes']
    assert c['current_loop_devices']==c['direct_consumers']==0 and c['consumer_check']['matching_consumers']==0
    assert c['requires_complete_cargo_readback'] is True and c['replay_admitted'] is False
    assert c['unmounted_filesystem_check'] and c['capture_common']['sha256']==ref(HERE/'common.py')['sha256']
    assert c['capture_actor']['sha256']==ref(HERE/'custody.py')['sha256']
