"""Exact bindings for a future epoch 212 Cargo compiler; importing performs no admission."""
import datetime, hashlib, json, os, re, subprocess, runpy
from pathlib import Path
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon212-91671049-parent-build-dec12-v1'
CONTROL=KIT/'controls'
UNIT='qa-foundation-212-91671049-parent-build-dec12-v1.service'
HERE=Path(__file__).resolve().parent
SETTINGS=HERE/'runtime-settings.json'
CONFIG=json.loads(SETTINGS.read_bytes()) if SETTINGS.exists() else {}
REPO=Path(CONFIG['checkout']) if CONFIG else HERE.parents[2]
REV=CONFIG.get('revision')
SEED_IMAGE=V/'horizon230-99641735-parent-cargo-dec10-v1/target.raw'
IMAGE=V/'horizon212-91671049-cargo-clone-dec12-v1/target.raw'
SEED_UUID='482cfde7-ae3e-4b37-944d-d392fc8819ed'
IMAGE_UUID='2ec1357b-d0b1-4310-8558-abca28cb2272'
LOCK=V/'horizon-seven-publication-controller-v222/cycle.lock'
MEMORY=28<<30
IMAGE_BYTES=12<<30
EVIDENCE=256<<20
MAXIMUM=1200
CUSTODY_ALLOWANCE=180
CPUS={2,3}
FEATURES=[]
WORKER={'path':str(V/'horizon-focused-212-complete-span-store8-ca2e38b-v1/jetstreamer-historical-worker-v1-6-16-store8'),'sha256':'3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a'}
CAPABILITY={'path':str(V/'horizon-focused-212-complete-span-store8-ca2e38b-v1/epoch212-complete-span-capability.json'),'sha256':'92402ba7e3f68a3be8e1ebe0d049a5de2d9d4cc6941fafc18c3a9d5eff102e37'}
SOURCE={'path':str(V/'horizon212-91671049-retained-source-inputs-v1/source-prospect.json'),'sha256':'43795134029e03af5e14b118a6c809c1d21ec5411df26db6c832d67a904976aa'}
CUSTODY={'path':str(V/'horizon212-91635541-successor-bootstrap-intake-v1/custody.json'),'sha256':'005a6e74a24acde7abf899cd697fa741e7bbf0fe9f65c362f3202a73ca8ac12b'}
CACHE_DONOR=dict(path=str(V/'horizon227-98257605-parent-build-dec12-v1/verified-drain.json'),sha256='71911aa342ac22ffbee746409c510d1d6fab27b0a0a84f76dc9d397d905a53fd')
COMPILER_DONOR=dict(path=str(V/'horizon212-91664048-parent-build-dec11-v1/verified-drain.json'),sha256='75db864c2bf6b274583cd7f759d755ae35ab330158eed6d2b798d18f0c7921c4')
HELPER_SHA256={
    'auxiliary.py':'4cc7a5270da267975e7a938479dba63d4589fede5acfa975938088821b35033c',
    'prepare-230.py':'3a1f7daf31e85c835652791035b5ddc6d2d540b2bf8a2ecfa580d17e3b7e6609'}
def helper_bytes(name,body):
    assert name in HELPER_SHA256 and hashlib.sha256(body).hexdigest()==HELPER_SHA256[name],('qualified helper bytes changed',name)
    return True
def helper_contract(directory):
    for name in HELPER_SHA256:helper_bytes(name,(Path(directory)/name).read_bytes())
    return True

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
    assert binding['maximum_seconds']==MAXIMUM and now+MAXIMUM+CUSTODY_ALLOWANCE<deadline,'insufficient compiler and independent verification window'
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

def worker_fields(capability,source):
    assert capability['schema']=='jetstreamer-private-configured-complete-span-capability-v1' and capability['epoch']==212
    assert capability['package']['worker_sha256']==WORKER['sha256']
    guard=capability['worker_internal_guard']
    assert guard['source_commit']=='6a66ae69306852c3f39272f5c7b6da8ef0284e0d' and guard['source_sha256']=='ce6a9c39e54a8e294ac8a71984faf1439ebef36931b6015065467a9cdc7b6458'
    assert (guard['minimum_snapshot_slot'],guard['minimum_entry_slot'],guard['maximum_slot_exclusive'])==(86831488,86831489,92448000)
    runpy.run_path(str(HERE/'contract.py'))['source_fields'](SOURCE,source)

def worker_binding():
    capability=bound(CAPABILITY);source=bound(SOURCE);worker_fields(capability,source)
    p=file(WORKER);assert p.stat().st_size==8960000
    # The custody receipt is metadata only here; the payload is neither opened nor rehashed.
    bound(CUSTODY)
    return dict(schema='foundation-212-91671049-retained-worker-binding-v1',worker=WORKER,capability=CAPABILITY,source=SOURCE,bootstrap_custody=CUSTODY,
        worker_rebuilt=False,runtime_namespace_preflight_pending=True,cold_bank_pending=True,publication_authorized=False,replay_admitted=False)

def donor_binding(reference):
    assert reference==CACHE_DONOR
    shared=runpy.run_path(str(HERE/'donor.py'))
    ctx=dict(bound=bound,file=file,IMAGE=SEED_IMAGE,IMAGE_UUID=SEED_UUID,IMAGE_BYTES=IMAGE_BYTES,success=success,exact_test=exact_test)
    return shared['inspect_donor'](reference,ctx)


def checked_compiler_donor():
    d=bound(COMPILER_DONOR)
    assert d['unit']=='qa-foundation-212-91664048-parent-build-dec11-v1.service'
    assert d['schema']=='foundation-212-91664048-parent-verified-drain-v1'
    assert d['tests_passed'] is d['cgroup_drained'] is d['mount_drained'] is True
    assert d['publication_authorized'] is d['replay_admitted'] is False
    build=bound(d['build']);a=bound(d['admission']);launch=bound(d['launch'])
    assert launch['admission']==d['admission'] and launch['owner']['InvocationID']==build['invocation']==d['invocation']
    assert a['unit']==d['unit'] and d['worker']==build['worker']==a['worker']==WORKER
    assert d['source_revision']==a['revision']==build['revision'] and d['parent']==build['parent']
    assert d['source']==build['source'] and d['source_manifest']==a['source_manifest']
    recipe=read(Path(COMPILER_DONOR['path']).parent/'controls/recipe.json')
    assert build['cargo_commands']==recipe['argv'] and d['tests']==build['tests']
    assert set(d['tests'])==set(recipe['tests']) and len(d['tests'])==15 and len(recipe['ignored_tests'])==3
    for name,transcript in d['tests'].items():exact_test(transcript,name)
    assert d['cargo_artifact_readback']['all_declared_files_verified'] is True
    assert d['locked_registry_packages']==1171 and d['probes']==build['probes']
    assert bound(d['source_manifest'])['source_revision']==d['source_revision']
    assert d['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    success(d['unit'],d['invocation'],d['pid1_success_cursor'],d['boot_id'])
    return d

def released_fields(c,donor_ref,d):
    assert c['schema']=='foundation-212-91671049-private-cache-copy-v1'
    assert c['donor']==donor_ref==CACHE_DONOR and c['donor_invocation']==d['invocation']
    assert c['boot_id']==d['boot_id'] and c['compiler_donor']==COMPILER_DONOR
    original=c['original_image'];clone=c['image']
    assert (original['path'],original['device'],original['inode'],original['filesystem_uuid'])==(str(SEED_IMAGE),66305,6275088,SEED_UUID)
    assert original['allocated_bytes']==d['target_image_postexit_allocated_bytes']
    assert clone['path']==str(IMAGE) and clone['device']==original['device'] and clone['inode']!=original['inode']
    assert clone['filesystem_uuid']==IMAGE_UUID and IMAGE_UUID!=SEED_UUID
    for image in (original,clone):
        assert (image['mode'],image['uid'],image['gid'],image['links'],image['bytes'])==(0o100600,0,0,1,IMAGE_BYTES)
        assert 0<image['allocated_bytes']<=IMAGE_BYTES and image['mtime_ns']>0 and image['ctime_ns']>0
    assert c['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert c['original_sha256']==c['clone_sha256_before_uuid_change']
    assert re.fullmatch('[0-9a-f]{64}',c['original_sha256']) and int(c['original_sha256'],16)
    assert c['fit']['cpus']==sorted(CPUS) and c['fit']['siblings']==[66,67] and min(c['fit']['margins'].values())>=0
    assert c['fit']['persistent_bytes']>=IMAGE_BYTES and c['fit']['ram_bytes']>=1<<30
    assert c['unmounted_filesystem_check'] and c['consumer_check']['matching_consumers']==c['consumer_check']['loops']==0
    assert c['publication_authorized'] is c['replay_admitted'] is False
    return c
