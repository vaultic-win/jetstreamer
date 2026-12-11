"""Exact bindings for a future epoch 212 Cargo compiler; importing performs no admission."""
import datetime, hashlib, json, os, re, subprocess, runpy
from pathlib import Path
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon212-91664048-parent-build-dec11-v1'
CONTROL=KIT/'controls'
UNIT='qa-foundation-212-91664048-parent-build-dec11-v1.service'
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
CPUS={38,39}
FEATURES=[]
WORKER={'path':str(V/'horizon-focused-212-complete-span-store8-ca2e38b-v1/jetstreamer-historical-worker-v1-6-16-store8'),'sha256':'3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a'}
CAPABILITY={'path':str(V/'horizon-focused-212-complete-span-store8-ca2e38b-v1/epoch212-complete-span-capability.json'),'sha256':'92402ba7e3f68a3be8e1ebe0d049a5de2d9d4cc6941fafc18c3a9d5eff102e37'}
SOURCE={'path':str(V/'horizon212-91664048-retained-source-inputs-v1/source-prospect.json'),'sha256':'55beec7127bd357e0e1815fbfec2a5e972680ee7d387e0b2383db23e23699b88'}
CUSTODY={'path':str(V/'horizon212-91635541-successor-bootstrap-intake-v1/custody.json'),'sha256':'005a6e74a24acde7abf899cd697fa741e7bbf0fe9f65c362f3202a73ca8ac12b'}
DONOR_CONTRACT=json.loads((HERE/'cache-donor-contract.json').read_bytes())
DONOR_FEATURES=DONOR_CONTRACT['features']
DONOR_TESTS=DONOR_CONTRACT['tests']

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
    return dict(schema='foundation-212-91664048-retained-worker-binding-v1',worker=WORKER,capability=CAPABILITY,source=SOURCE,bootstrap_custody=CUSTODY,
        worker_rebuilt=False,runtime_namespace_preflight_pending=True,cold_bank_pending=True,publication_authorized=False,replay_admitted=False)

def donor_fields(d,launch,admission,build):
    c=DONOR_CONTRACT
    assert c['schema']=='foundation-212-parent-accepted227-cache-donor-v1'
    assert d['schema']=='foundation-227-98249569-parent-verified-drain-v1'
    for key in ('unit','invocation','source_revision','parent','build','source','source_manifest','admission','launch','original_target_custody'):
        assert d[key]==c[key],key
    iid=d['invocation'];assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    assert launch['owner']['InvocationID']==build['invocation']==iid
    assert launch['admission']==d['admission'] and admission['unit']==d['unit']
    assert d['cgroup_drained'] is d['mount_drained'] is d['tests_passed'] is True
    assert d['publication_authorized'] is d['replay_admitted'] is False
    assert admission['target_image']==str(IMAGE) and d['image_filesystem_uuid']==IMAGE_UUID
    assert d['original_target_custody']==admission['target_custody']
    assert d['source_revision']==admission['revision']==build['revision'] and d['parent']==build['parent']
    assert d['effective_node_features']==build['effective_node_features']==c['features']==DONOR_FEATURES
    assert d['tests']==build['tests'] and set(d['tests'])==set(c['tests']) and len(d['tests'])==15
    assert build['cargo_commands']==c['argv'] and set(build['cargo_commands'])=={'release','test'}
    assert build['source']==d['source'] and build['worker']==d['worker']==admission['worker']
    assert d['worker_binding']==admission['worker_binding']
    harness=build['test_harness'];assert re.fullmatch(r'target/release/deps/jetstreamer_node-[0-9a-f]{16}',harness['image_relative_path'])
    assert re.fullmatch('[0-9a-f]{64}',harness['sha256']) and int(harness['sha256'],16)
    for name,text in build['tests'].items():exact_test(text,name)
    proof=d['cargo_artifact_readback'];assert proof==c['artifact_readback'] and proof['all_declared_files_verified'] is True
    assert proof['unique_final_paths']>900 and d['locked_registry_packages']==1171
    assert proof['harness_image_path']==harness['image_relative_path'] and proof['parent_image_path']=='target/release/jetstreamer-node'
    for kind in ('release','test'):
        assert build['artifacts'][kind]['manifest']==proof[kind]['manifest']
        assert build['artifacts'][kind]['cargo_stream_sha256']==proof[kind]['cargo_stream_sha256']
        assert build['artifacts'][kind]['cargo_stream_image_path']==f'epoch227-{iid}-{kind}.jsonl'
    assert d.get('retained_protocol_dependency') is c['retained_protocol_dependency'] is None
    assert 0<d['target_image_postexit_allocated_bytes']<IMAGE_BYTES
    assert d['native_registered_checkout_inputs'] and d['native_directory_watches'] and d['native_git_watches']

def donor_test_run_fields(name,record,build):
    assert name in DONOR_TESTS and record['invocation']==build['invocation'] and record['exit_code']==0
    expected=['/work/'+build['test_harness']['image_relative_path'],name,'--exact','--test-threads=1']
    if name in DONOR_CONTRACT['ignored_tests']:expected.append('--ignored')
    assert record['argv']==expected and record['stdout']+record['stderr']==build['tests'][name]
    exact_test(record['stdout']+record['stderr'],name)

def donor_binding(reference):
    assert reference==DONOR_CONTRACT['donor'],'only the actual accepted227 parent is the cache donor'
    d=bound(reference);launch=bound(d['launch']);admission=bound(d['admission']);build=bound(d['build'])
    donor_fields(d,launch,admission,build)
    source=bound(d['source']);group=bound(d['source_manifest'])
    assert source['invocation']==d['invocation'] and source['revision']==group['source_revision']==d['source_revision']
    assert source['features']==DONOR_FEATURES and source['source_manifest']==d['source_manifest'] and source['worker_binding']==d['worker_binding']
    for name,r in DONOR_CONTRACT['test_runs'].items():donor_test_run_fields(name,bound(r),build)
    for kind in ('release','test'):bound(build['artifacts'][kind]['manifest'])
    file(d['parent']);bound(d['original_target_custody']);bound(d['worker_binding'])
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip();assert d['boot_id']==boot
    success(d['unit'],d['invocation'],d['pid1_success_cursor'],boot)
    return d

def released_fields(c,donor_ref,d):
    assert c['schema']=='foundation-212-parent-cache-release-custody-v1' and c['donor']==donor_ref
    assert c['boot_id']==d['boot_id'] and c['donor_invocation']==d['invocation']
    assert c['direct_consumers']==c['current_loop_devices']==0 and c['replay_admitted'] is False
    image=c['image'];assert image['path']==str(IMAGE) and image['filesystem_uuid']==IMAGE_UUID
    assert (image['device'],image['inode'],image['bytes'],image['mode'],image['uid'],image['gid'],image['links'])==(66305,6275088,IMAGE_BYTES,0o100600,0,0,1)
    assert image['allocated_bytes']==d['target_image_postexit_allocated_bytes'] and image['mtime_ns']>0 and image['ctime_ns']>0
    assert c['consumer_check']['matching_consumers']==c['consumer_check']['loops']==0 and c['unmounted_filesystem_check']
    for name in ('capture_actor','capture_common'):
        assert re.fullmatch('[0-9a-f]{64}',c[name]['sha256']) and c[name]['sha256']!='0'*64
