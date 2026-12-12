"""Exact bindings for a future epoch 212 Cargo compiler; importing performs no admission."""
import datetime, hashlib, json, os, re, subprocess, runpy
from pathlib import Path
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon212-91677935-parent-build-dec12-v1'
CONTROL=KIT/'controls'
UNIT='qa-foundation-212-91677935-parent-build-dec12-v1.service'
HERE=Path(__file__).resolve().parent
SETTINGS=HERE/'runtime-settings.json'
CONFIG=json.loads(SETTINGS.read_bytes()) if SETTINGS.exists() else {}
REPO=Path(CONFIG['checkout']) if CONFIG else HERE.parents[2]
REV=CONFIG.get('revision')
SEED_IMAGE=V/'horizon212-91671049-cargo-clone-dec12-v1/target.raw'
IMAGE=V/'horizon212-91677935-cargo-clone-dec12-v1/target.raw'
SEED_UUID='2ec1357b-d0b1-4310-8558-abca28cb2272'
IMAGE_UUID='bfeb0591-954e-5648-943a-fca31df0a30b'
LOCK=V/'horizon-seven-publication-controller-v222/cycle.lock'
MEMORY=28<<30
IMAGE_BYTES=12<<30
EVIDENCE=256<<20
MAXIMUM=1200
CUSTODY_ALLOWANCE=180
CPUS={20,21}
FEATURES=[]
WORKER={'path':str(V/'horizon-focused-212-complete-span-store8-ca2e38b-v1/jetstreamer-historical-worker-v1-6-16-store8'),'sha256':'3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a'}
CAPABILITY={'path':str(V/'horizon-focused-212-complete-span-store8-ca2e38b-v1/epoch212-complete-span-capability.json'),'sha256':'92402ba7e3f68a3be8e1ebe0d049a5de2d9d4cc6941fafc18c3a9d5eff102e37'}
SOURCE={'path': '/home/ubuntu/.jetstreamer-private/epoch212-91677935-source-dec12-v1/source.json', 'sha256': 'ba6c93761a3ba46c80b179f89060eb69da12790a6131b7ad6d9cdf70bf7e1f34'}
PREFIX={'path':'/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-91677935-prefix-dec12-v1.json','sha256':'db09c41a2245fe07aaf6debdf0c3e1f6f58fdfaa1b587eb0cbd178f14602043d'}
CUSTODY={'path':str(V/'horizon212-91635541-successor-bootstrap-intake-v1/custody.json'),'sha256':'005a6e74a24acde7abf899cd697fa741e7bbf0fe9f65c362f3202a73ca8ac12b'}
COMPILER_DONOR=dict(path=str(V/'horizon212-91671049-parent-build-dec12-v1/verified-drain.json'),sha256='51743b214d4ba6875680c7cca146be29f28635690bc4c1c2721732bb7387fe44')
CACHE_DONOR=dict(path=str(V/'horizon229-98994104-bank98989414-parent-build-dec12-v1/verified-drain.json'),sha256='ec69df4629eea15065e32d10aa36dd413bdd0d8a00c673c14a685dfde5633b07')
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
    prefix=bound(PREFIX)
    runpy.run_path(str(HERE/'contract.py'))['prefix_fields'](source,prefix)
    for key in ('terminal','full','strict'): bound(prefix[key])
    prior=bound(dict(path=str(V/'horizon212-91671049-retained-private-verification-v1/verified-drain.json'),
                     sha256=prefix['drain_sha256']))
    assert prior['guarded_producer_closed'] is True
    combined=bound(prior['completion'])
    assert combined['terminal']==prefix['terminal'] and combined['full_poh']==prefix['full']
    assert combined['strict_overlap']==prefix['strict'] and combined['producer_invocation']==source['prefix_invocation']
    assert combined['archive']==prefix['archive'] and combined['manifest']==prefix['manifest']
    assert combined['full_poh_verified'] is combined['strict_overlap_verified'] is True
    assert combined['verifier_invocation']==prior['verifier_invocation']
    assert bound(source['held_bank']) and source['held_bootstrap']==CUSTODY
    return dict(schema='foundation-212-91677935-retained-worker-binding-v1',worker=WORKER,capability=CAPABILITY,source=SOURCE,bootstrap_custody=CUSTODY,prefix=PREFIX,
        worker_rebuilt=False,runtime_namespace_preflight_pending=True,cold_bank_pending=True,publication_authorized=False,replay_admitted=False)

def donor_binding(reference):
    assert reference==CACHE_DONOR
    return runpy.run_path(str(HERE/'cache_writer.py'))['checked'](reference)[0]


def checked_compiler_donor():
    d=bound(COMPILER_DONOR)
    assert d['unit']=='qa-foundation-212-91671049-parent-build-dec12-v1.service'
    assert d['schema']=='foundation-212-91671049-parent-verified-drain-v1'
    assert d['source_revision']=='800c2b69b1c3165a5d3dc380551c31c5f2bd27cd' and d['invocation']=='94d88448274e4c1c9e4046e550b0449f'
    assert d['tests_passed'] is d['cgroup_drained'] is d['mount_drained'] is True
    assert d['publication_authorized'] is d['replay_admitted'] is False
    build=bound(d['build']);a=bound(d['admission']);launch=bound(d['launch'])
    assert launch['admission']==d['admission'] and launch['owner']['InvocationID']==build['invocation']==d['invocation']
    assert a['unit']==d['unit'] and d['worker']==build['worker']==a['worker']==WORKER
    assert d['source_revision']==a['revision']==build['revision'] and d['parent']==build['parent']
    assert d['source']==build['source'] and d['source_manifest']==a['source_manifest']
    recipe=read(Path(COMPILER_DONOR['path']).parent/'controls/recipe.json')
    assert build['cargo_commands']==recipe['argv'] and d['tests']==build['tests']
    assert set(d['tests'])==set(recipe['tests']) and len(d['tests'])==17 and len(recipe['ignored_tests'])==4
    for name,transcript in d['tests'].items():exact_test(transcript,name)
    assert d['cargo_artifact_readback']['all_declared_files_verified'] is True
    contract=runpy.run_path(str(HERE/'contract.py'))
    assert recipe['argv']==contract['commands']()
    assert recipe['tests']==contract['TESTS'][:-2] and recipe['ignored_tests']==contract['IGNORED'][:-1]
    assert d['original_target_custody']==a['target_custody'] and a['target_image']==str(SEED_IMAGE)
    custody=bound(d['original_target_custody']);image=custody['image']
    assert image['path']==str(SEED_IMAGE) and image['filesystem_uuid']==d['image_filesystem_uuid']==SEED_UUID
    assert (image['device'],image['inode'],image['bytes'])==(66305,4084181,IMAGE_BYTES)
    assert d['target_image_postexit_allocated_bytes']==5605908480 and d['clean_ext4_check']
    assert d['native_registered_checkout_inputs'] and d['native_directory_watches']
    assert d['effective_node_features']==build['effective_node_features']==FEATURES
    assert d['parent']['sha256']=='08ef44f6e750aea0bacfa1934f2adb144ffb683b876ea8622160295914c59d9b'
    assert d['worker_binding']==a['worker_binding'] and d['source_manifest']==bound(d['source'])['source_manifest']
    assert bound(d['worker_binding'])['worker']==WORKER
    file(d['parent']);file(d['worker'])
    assert d['locked_registry_packages']==1171 and d['probes']==build['probes']
    assert bound(d['source_manifest'])['source_revision']==d['source_revision']
    assert d['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    success(d['unit'],d['invocation'],d['pid1_success_cursor'],d['boot_id'])
    return d

def released_fields(c,donor_ref,d):
    assert c['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    return recorded_copy(c,donor_ref,d)

def recorded_copy(c,donor_ref,d):
    assert c['schema']=='foundation-212-91677935-private-cache-copy-v2'
    assert c['scope']=='foundation212-91677935-cache-copy-v2.scope'
    writer=runpy.run_path(str(HERE/'cache_writer.py'))
    assert c['cache_writer']==dict(path=str(REPO/'scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_parent/cache_writer.py'),
                                   sha256=ref(HERE/'cache_writer.py')['sha256'])
    assert c['protocol_binding_sha256']==runpy.run_path(str(HERE/'retained_protocol.py'))['BINDING_SHA']
    assert c['writer_custody']==d['original_target_custody']
    assert c['cache_readback']==writer['EXPECTED_READBACK']
    writer['image_fields'](c['original_image'],d)
    assert c['donor']==donor_ref==CACHE_DONOR and c['donor_invocation']==d['invocation']
    assert c['boot_id']==d['boot_id'] and c['compiler_donor']==COMPILER_DONOR
    original=c['original_image'];clone=c['image']
    assert (original['path'],original['device'],original['inode'],original['filesystem_uuid'])==(str(SEED_IMAGE),66305,4084181,SEED_UUID)
    assert original['allocated_bytes']==d['target_image_postexit_allocated_bytes']
    assert clone['path']==str(IMAGE) and clone['device']==original['device'] and clone['inode']!=original['inode']
    assert clone['filesystem_uuid']==IMAGE_UUID and IMAGE_UUID!=SEED_UUID
    for image in (original,clone):
        assert (image['mode'],image['uid'],image['gid'],image['links'],image['bytes'])==(0o100600,0,0,1,IMAGE_BYTES)
        assert 0<image['allocated_bytes']<=IMAGE_BYTES and image['mtime_ns']>0 and image['ctime_ns']>0
    assert c['original_sha256']==c['clone_sha256_before_uuid_change']
    assert re.fullmatch('[0-9a-f]{64}',c['original_sha256']) and int(c['original_sha256'],16)
    assert c['fit']['cpus']==sorted(CPUS) and c['fit']['siblings']==[84,85] and min(c['fit']['margins'].values())>=0
    assert c['fit']['persistent_bytes']==IMAGE_BYTES+(16<<20) and c['fit']['ram_bytes']==1<<30
    assert c['fit']['registered_controller_227'] is None
    assert c['release']==runpy.run_path(str(HERE/'qualified_release.py'))['RELEASE']
    assert c['unmounted_filesystem_check'] and c['consumer_check']['matching_consumers']==c['consumer_check']['loops']==0
    assert c['publication_authorized'] is c['replay_admitted'] is False
    return c
