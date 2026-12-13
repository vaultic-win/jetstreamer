"""Exact bindings for the retained epoch 227 Cargo compiler; importing performs no admission."""
import datetime, hashlib, json, os, re, subprocess, runpy
from pathlib import Path
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon227-98265248-parent-build-dec12-v1'
CONTROL=KIT/'controls'
UNIT='qa-foundation-227-98265248-parent-build-dec12-v1.service'
HERE=Path(__file__).resolve().parent
SETTINGS=HERE/'runtime-settings.json'
CONFIG=json.loads(SETTINGS.read_bytes()) if SETTINGS.exists() else {}
REPO=Path('/home/ubuntu/.jetstreamer-private/foundation227-core-98265248-v1022-dec12')
REV='95ed5df146e3eb9f8309b7d61ef773392c31d46c'
OP=Path('/home/ubuntu/.jetstreamer-private/foundation227-parent-worker-v1022-dec12')
FOLDER=OP/'scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_parent_worker/compiler'
CPUS={38,39,40,41}
COPY_SCOPE='foundation227-98265248-cache-copy-v3.scope'
CACHE_DONOR={'path':str(V/'horizon227-98257605-parent-build-dec12-v1/verified-drain.json'),'sha256':'71911aa342ac22ffbee746409c510d1d6fab27b0a0a84f76dc9d397d905a53fd'}
COMPILER_DONOR=CACHE_DONOR
SEED_IMAGE=V/'horizon230-99641735-parent-cargo-dec10-v1/target.raw'
SEED_UUID='482cfde7-ae3e-4b37-944d-d392fc8819ed'
IMAGE=V/'horizon227-98265248-cargo-clone-dec12-v1/target.raw'
IMAGE_UUID='987d4e08-c2e5-52bd-9ac5-bfe40e4f6f21'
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
NATIVE_RELEASE={'path':str(V/'horizon266-115167580-controls-v1020-dec12-v1-native/native-roster-release.json'),'sha256':'894c4c99dd33a66fdc932a989fe7a4cf4cebde3d35bdbae155fe2b798f64f76e'}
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
    known=FOLDER/'worker/contract.py'
    assert ref(known)['sha256']==ref(wk/'controls/contract.py')['sha256']
    wc=runpy.run_path(str(wk/'controls/contract.py'))
    assert w['source_revision']==REV and w['feature']==FEATURES[-1]
    assert w['independent_validator']['path']==str(wk/'controls/verify-drain.py')
    assert w['independent_validator']['sha256']==ref(FOLDER/'worker/verify-drain.py')['sha256']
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
    packet=HERE/'source-preparation.json' if HERE==CONTROL else FOLDER/'source-preparation.json'
    C['source_fields'](SOURCE,json.loads(packet.read_bytes()))
    for name in ('checkpoint_names','predecessor_segment'):file(C['TEMPLATE'][name])
    assert ref(FOLDER/'worker/contract.py')['sha256']==ref(wk/'controls/contract.py')['sha256']
    assert b['artifact']['sha256']==w['production_before_tests']==w['production_after_tests']
    assert w['publication_authorized'] is w['replay_admitted'] is False
    assert sm['revision']==REV and sm['tree']==str(REPO) and sm['native_release']==NATIVE_RELEASE
    assert a['roster_release']==NATIVE_RELEASE and a['cpus']==sorted(CPUS)
    assert a['prefix']==sm['prefix']
    assert w['dependencies']==b['dependencies'] and b['dependencies']['sha256']=='6dd644bdee38a7601a694cd533c4d3c9f05accfd3cc868b247bae90e16331494'
    bound(b['dependencies'])
    return dict(schema='foundation-227-98265248-retained-worker-binding-v1',worker=worker,worker_acceptance=acceptance,
        source=SOURCE,worker_source_manifest=w['source_manifest'],bootstrap_custody=CUSTODY,checkpoint_names=C['TEMPLATE']['checkpoint_names'],
        predecessor_segment=C['TEMPLATE']['predecessor_segment'],worker_rebuilt=False,publication_authorized=False,replay_admitted=False)

def donor_binding(r):
    return runpy.run_path(str(HERE/'donor.py'))['inspect_donor'](r,globals())

def writer_proof(previous):
    module=runpy.run_path(str(HERE/'donor.py'))
    _,_,proof=module['writer'](globals(),previous)
    return dict(proof,all_declared_files_verified=True)

def released_fields(c,donor_ref,d):
    assert c['schema']=='foundation-227-98265248-private-cache-copy-v1'
    assert c['scope']==COPY_SCOPE and c['affinity_applied_after_fit'] is True
    assert re.fullmatch('[a-f0-9]{32}',c['scope_iid']) and int(c['scope_iid'],16)
    assert c['donor']==donor_ref==CACHE_DONOR and c['donor_invocation']==d['invocation']
    assert c['boot_id']==d['boot_id'] and c['compiler_donor']==COMPILER_DONOR
    original=c['original_image'];clone=c['image']
    assert (original['path'],original['device'],original['inode'],original['filesystem_uuid'])==(str(SEED_IMAGE),66305,6275088,SEED_UUID)
    assert d['target_image_postexit_allocated_bytes']==5576830976
    assert original==dict(runpy.run_path(str(HERE/'donor.py'))['WRITER_IMAGE'],filesystem_uuid=SEED_UUID)
    assert c['writer_readback']==writer_proof(d)
    assert clone['path']==str(IMAGE) and clone['device']==original['device'] and clone['inode']!=original['inode']
    assert clone['filesystem_uuid']==IMAGE_UUID and IMAGE_UUID!=SEED_UUID
    for image in (original,clone):
        assert (image['mode'],image['uid'],image['gid'],image['links'],image['bytes'])==(0o100600,0,0,1,IMAGE_BYTES)
        assert 0<image['allocated_bytes']<=IMAGE_BYTES and image['mtime_ns']>0 and image['ctime_ns']>0
    assert c['boot_id']==current_boot()
    assert c['fresh_uuid'] is True and c['source_revision']==REV
    assert c['release']==NATIVE_RELEASE and c['original_image']['allocated_bytes']==5688086528
    assert c['capture_actor']['sha256']==ref(HERE/'custody.py')['sha256']
    assert c['capture_common']['sha256']==ref(HERE/'common.py')['sha256']
    assert c['seed_actor']==ref(FOLDER/'parent/seed_cache.py')
    assert c['donor_readback']==d['cargo_artifact_readback']
    assert c['original_sha256']==c['clone_sha256_before_uuid_change']
    assert re.fullmatch('[0-9a-f]{64}',c['original_sha256']) and int(c['original_sha256'],16)
    assert c['fit']['cpus']==sorted(CPUS) and c['fit']['siblings']==[102,103,104,105] and min(c['fit']['margins'].values())>=0
    assert c['fit']['persistent_bytes']>=IMAGE_BYTES and c['fit']['ram_bytes']>=1<<30
    assert c['unmounted_filesystem_check'] and c['consumer_check']['matching_consumers']==c['consumer_check']['loops']==0
    assert c['publication_authorized'] is c['replay_admitted'] is False
    return c

def current_boot():
    return Path('/proc/sys/kernel/random/boot_id').read_text().strip()


def copy_exit(record):
    assert record['scope']==COPY_SCOPE and record['boot_id']==current_boot()
    iid=record['scope_iid']
    assert re.fullmatch('[a-f0-9]{32}',iid) and int(iid,16)
    assert props(COPY_SCOPE,['ActiveState','ControlGroup','Job'])==dict(ActiveState='inactive',ControlGroup='',Job='')
    assert not (Path('/sys/fs/cgroup/system.slice')/COPY_SCOPE).exists()
    events=[json.loads(line) for line in run('journalctl','-b','-u',COPY_SCOPE,'-o','json','--no-pager').splitlines()]
    successes=[e for e in events if e.get('_PID')=='1' and e.get('_UID')=='0' and e.get('UNIT')==COPY_SCOPE
        and e.get('INVOCATION_ID')==iid and e.get('MESSAGE','').endswith('Deactivated successfully.')]
    assert len(successes)==1 and successes[0]['_BOOT_ID']==record['boot_id'].replace('-','')
    assert successes[0]['__CURSOR']
    return successes[0]['__CURSOR']
