"""Exact bindings for a future epoch 212 Cargo compiler; importing performs no admission."""
import datetime, hashlib, json, os, re, subprocess, runpy
from pathlib import Path
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon212-91692166-parent-build-dec13-v2'
CONTROL=KIT/'controls'
UNIT='qa-foundation-212-91692166-parent-build-dec13-v2.service'
HERE=Path(__file__).resolve().parent
SETTINGS=HERE/'runtime-settings.json'
CONFIG=json.loads(SETTINGS.read_bytes()) if SETTINGS.exists() else {}
REPO=Path(CONFIG['checkout']) if CONFIG else HERE.parents[2]
REV=CONFIG.get('revision')
SEED_IMAGE=V/'horizon212-91671049-cargo-clone-dec12-v1/target.raw'
IMAGE=V/'horizon212-91692166-cargo-clone-dec13-v2/target.raw'
SEED_UUID='2ec1357b-d0b1-4310-8558-abca28cb2272'
IMAGE_UUID='0504a8e4-6f7a-5595-b455-8568b796a3ef'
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
SOURCE=CONFIG.get('source_packet')
PREFIX=dict(path=str(V/'horizon212-91685157-retained-private-verification-v1/verified-drain.json'),
            sha256='5c96c79b0ec78cbd8762ce16e9fff17d8d68147d98a7babce76cee2092a21c7b')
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
    assert guard['minimum_snapshot_slot']<=source['bootstrap_slot']<source['first_slot']<=source['last_slot']<guard['maximum_slot_exclusive']

def worker_binding(acceptance=None):
    contract=runpy.run_path(str(HERE/'evidence.py'))
    if acceptance is None:acceptance=CONFIG['source_acceptance']
    correction=contract['verify'](acceptance,bound,file)
    if CONFIG:
        assert correction['candidate']==SOURCE and acceptance==CONFIG['source_acceptance']
    source=bound(correction['candidate'])
    worker_fields(bound(CAPABILITY),source)
    assert file(WORKER).stat().st_size==8960000
    assert source['held_bootstrap']==CUSTODY and bound(CUSTODY)
    assert bound(source['held_bank'])
    return dict(schema='foundation-212-91692166-retained-worker-binding-v1',
        worker=WORKER,capability=CAPABILITY,source=correction['candidate'],correction=correction,
        bootstrap_custody=CUSTODY,prefix=PREFIX,worker_rebuilt=False,runtime_namespace_preflight_pending=True,
        cold_bank_pending=True,publication_authorized=False,replay_admitted=False)

def validator_sources(correction,tip):
    """Rebind the accepted, drained validator from both stages at the current source tip."""
    q=runpy.run_path(str(HERE/'qualified_release.py'))
    driver=q['D']
    e=runpy.run_path(str(HERE/'evidence.py'))
    assert correction['validator']==e['VALIDATOR'] and correction['validator_sha256']==e['VALIDATOR_SHA']
    mapping={e['VALIDATOR']:e['VALIDATOR_SHA']}
    driver.exact(e['VALIDATOR_COMMIT'],mapping)
    mapping[e['QUALIFICATION']+'recipe.json']=e['VALIDATOR_RECIPE_SHA']
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    for stage,revision in [('static_acceptance','validator_revision'),('acceptance','close_revision')]:
        accepted=bound(correction[stage])
        assert accepted['source_revision']==correction[revision]
        assert accepted['source_sha256']==correction['validator_sha256']
        driver.git('merge-base','--is-ancestor',e['VALIDATOR_COMMIT'],correction[revision])
        driver.git('merge-base','--is-ancestor',correction[revision],tip)
        spec=bound(accepted['source'])
        names={'contract.py','common.py','fit.py','build.py','admit.py','prepare.py','qualify.py','v4_contract.py'}
        assert set(spec['operator_hashes'])==names
        for name,digest in spec['operator_hashes'].items():
            file(dict(path=str(Path(accepted['source']['path']).parent/name),sha256=digest))
            key=e['QUALIFICATION']+name
            assert mapping.setdefault(key,digest)==digest
        driver.exact(correction[revision],mapping)
        success(accepted['unit'],accepted['invocation_id'],accepted['pid1_success'],boot)
    driver.exact(tip,mapping)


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
    assert recipe['tests']==contract['TESTS'][:17] and recipe['ignored_tests']==contract['IGNORED'][:4]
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
    result=recorded_copy(c,donor_ref,d)
    q=runpy.run_path(str(HERE/'qualified_release.py'))
    old=c['qualified_controls']
    links=q['references'](old)
    assert old==q['source_proof'](old['checked_source'],links,bound,ref,success)
    # Historical copies retain the exact pair, report and custody even after cadence expiry.
    completion=bound(c['report'])
    assert INCIDENT['report_incident'](completion,bound)==c['interrupted_parent']
    observer=bound(completion['observer'])
    q['report_fields'](c['report'],links,completion,observer,bound(completion['fleet']),bound(completion['configuration']),bound(q['PLAN']),
                       q['timestamp'](observer['recorded_at_utc']))
    q['D'].git('merge-base','--is-ancestor',c['qualified_controls']['checked_source'],'origin/account-updates')
    census=bound(c['native_census'])
    assert census['completion']==c['report']
    runpy.run_path(str(HERE/'fit.py'))['check_fit'](census,c['fit'],c['report'],1<<30,IMAGE_BYTES+(16<<20))
    return result

def recorded_copy(c,donor_ref,d):
    assert c['schema']=='foundation-212-91692166-private-cache-copy-v2'
    assert c['scope']=='foundation212-91692166-cache-copy-v2.scope'
    assert c['interrupted_parent']==retry_history()
    assert c['parent_predecessor']==LAST_PARENT
    assert c['correction']==worker_binding(c['correction']['acceptance'])['correction']
    assert re.fullmatch('[a-f0-9]{32}',c['scope_iid']) and int(c['scope_iid'],16)
    writer=runpy.run_path(str(HERE/'cache_writer.py'))
    assert c['cache_writer']==dict(path=str(REPO/'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_retry_v2/cache_writer.py'),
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
    INCIDENT['independent'](clone,c['scope_iid'],c['interrupted_parent'])
    for image in (original,clone):
        assert (image['mode'],image['uid'],image['gid'],image['links'],image['bytes'])==(0o100600,0,0,1,IMAGE_BYTES)
        assert 0<image['allocated_bytes']<=IMAGE_BYTES and image['mtime_ns']>0 and image['ctime_ns']>0
    assert c['original_sha256']==c['clone_sha256_before_uuid_change']
    assert re.fullmatch('[0-9a-f]{64}',c['original_sha256']) and int(c['original_sha256'],16)
    assert c['fit']['cpus']==sorted(CPUS) and c['fit']['siblings']==[84,85] and min(c['fit']['margins'].values())>=0
    assert c['fit']['persistent_bytes']==IMAGE_BYTES+(16<<20) and c['fit']['ram_bytes']==1<<30
    runpy.run_path(str(HERE/'fit.py'))['check_controller'](c['fit']['registered_controller_227'])
    assert c['release']==runpy.run_path(str(HERE/'qualified_release.py'))['references'](c['qualified_controls'])['release']
    assert c['unmounted_filesystem_check'] and c['consumer_check']['matching_consumers']==c['consumer_check']['loops']==0
    assert c['publication_authorized'] is c['replay_admitted'] is False
    return c


# Separate the most recent parent qualification from the old Cargo seed's two writers.
LAST_PARENT=dict(path=str(V/'horizon212-91685157-parent-build-dec12-v1/verified-drain.json'),
                 sha256='6c0f8679ef01d64362a6f5146e48492a60edd6a000be78da9da4479f4b1c8abe')
LAST_SHA='0ca9d54a664e14f952919204e94f0587d654e557c8cb9ba27af5a3791f486d4c'


def previous_metadata(read):
    d=read(LAST_PARENT)
    qualified=read(dict(path=str(Path(LAST_PARENT['path']).with_name('qualification.json')),
                        sha256='bb528739faa3b9c545a0ba6b195067f8b6b237ed3f5ee9a47df39451966e919d'))
    assert qualified['schema']=='foundation-212-91685157-parent-confirmation-v1'
    assert qualified['verified_drain']==LAST_PARENT and qualified['parent']==d['parent']
    assert qualified['verified_prefix']==d['verified_prefix']
    assert qualified['copy_pid1_success']==d['copy_pid1_success'] and qualified['readback_pid1_success']
    assert qualified['publication_authorized'] is qualified['replay_admitted'] is False
    assert d['unit']=='qa-foundation-212-91685157-parent-build-dec12-v1.service'
    assert d['schema']=='foundation-212-91685157-parent-verified-drain-v1'
    assert d['source_revision']=='1a4654620ee1be8a5e1ba1470328d5c0a778e616'
    assert d['invocation']=='f682b6d47247489c80a7091bcb5fae17'
    assert d['compiler_donor']==COMPILER_DONOR and d['cache_donor']==CACHE_DONOR
    assert d['worker']==WORKER and d['parent']['sha256']==LAST_SHA
    assert d['source_manifest']['sha256']=='760a18a8299d4e91a0f9894fe1abbc56a9b189a90141e75dc0e43957b9c18a8d'
    assert d['tests_passed'] is d['cgroup_drained'] is d['mount_drained'] is True
    assert d['publication_authorized'] is d['replay_admitted'] is False
    assert d['clean_ext4_check'] and d['cargo_artifact_readback']['all_declared_files_verified'] is True
    assert d['locked_registry_packages']==1171 and d['native_directory_watches']
    admission=read(d['admission']);build=read(d['build']);launch=read(d['launch'])
    assert admission['revision']==build['revision']==d['source_revision']
    assert admission['source_manifest']==d['source_manifest']==read(d['source'])['source_manifest']
    assert launch['admission']==d['admission'] and admission['unit']==d['unit']
    assert launch['owner']['InvocationID']==build['invocation']==d['invocation']
    assert build['tests']==d['tests'] and build['worker']==admission['worker']==WORKER and build['parent']==d['parent']
    assert build['effective_node_features']==d['effective_node_features']==FEATURES
    old=read(dict(path=str(Path(LAST_PARENT['path']).parent/'controls/recipe.json'),
                  sha256='332e56a34b059050cc630daf7e297e403a1c3cec327fd305cd1569d769fd18dd'))
    contract=runpy.run_path(str(HERE/'contract.py'))
    assert old['argv']==contract['commands']()==build['cargo_commands']
    assert old['tests']==contract['TESTS'][:22] and old['ignored_tests']==contract['IGNORED'][:6]
    assert set(d['tests'])==set(old['tests']) and len(d['test_transcripts'])==22
    for name,record in zip(old['tests'],d['test_transcripts'],strict=True):
        transcript=read(record)
        assert transcript['invocation']==d['invocation'] and transcript['exit_code']==0
        assert transcript['stdout']+transcript['stderr']==d['tests'][name]
        exact_test(d['tests'][name],name)
        assert transcript['argv']==['/work/'+build['test_harness']['image_relative_path'],name,
              '--exact','--test-threads=1']+(['--ignored'] if name in old['ignored_tests'] else [])
    assert old['source_census']==d['source_packet']
    assert d['source_packet']['sha256']=='b1667651de1bff6945cb1e583d6c65eeb7fa62fbbbab389e2d38c0dacf3a4d10'
    assert read(d['worker_binding'])['worker']==WORKER
    return d


def previous_parent():
    d=previous_metadata(bound)
    assert d['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    success(d['unit'],d['invocation'],d['pid1_success_cursor'],d['boot_id'])
    file(d['parent'])
    return d


INCIDENT=runpy.run_path(str(HERE/'incident.py'))
def retry_history():
    proof=INCIDENT['history'](bound)
    assert proof['boot']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    INCIDENT['absent'](proof,props)
    return proof

SCOPE='foundation212-91692166-cache-copy-v2.scope'
VERIFY_SCOPE='foundation212-91692166-parent-readback-v2.scope'
COPY_SECONDS=360
CUSTODY_REF=IMAGE.parent/'custody.json'


def active_scope(unit,seconds):
    assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+unit
    cg=Path('/sys/fs/cgroup/system.slice')/unit
    assert (cg/'memory.max').read_text().strip()==str(1<<30)
    assert (cg/'memory.swap.max').read_text().strip()=='0'
    state=props(unit,['ActiveState','InvocationID','ControlGroup','RuntimeMaxUSec','AllowedCPUs'])
    assert state['ActiveState']=='active' and state['ControlGroup']=='/system.slice/'+unit
    # The shared fitter rejects every pinned contender, including the caller. Pin only after it succeeds.
    assert not state.get('AllowedCPUs')
    assert state['RuntimeMaxUSec'] in {str(seconds)+'s',str(seconds//60)+'min'},state
    assert re.fullmatch('[0-9a-f]{32}',state['InvocationID']) and int(state['InvocationID'],16)
    return state['InvocationID']

def scope_exit(unit,iid,boot):
    assert unit in (SCOPE,VERIFY_SCOPE) and re.fullmatch('[a-f0-9]{32}',iid) and int(iid,16)
    assert props(unit,['ActiveState','ControlGroup','Job'])==dict(ActiveState='inactive',ControlGroup='',Job='')
    assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
    events=[json.loads(line) for line in run('journalctl','-b','-u',unit,'-o','json','--no-pager').splitlines()]
    successes=[e for e in events if e.get('_PID')=='1' and e.get('_UID')=='0' and e.get('UNIT')==unit
        and e.get('INVOCATION_ID')==iid and e.get('MESSAGE','').endswith('Deactivated successfully.')]
    assert len(successes)==1 and successes[0]['_BOOT_ID']==boot.replace('-','')
    return successes[0]['__CURSOR']



def copied(custody):
    assert custody['path']==str(CUSTODY_REF)
    c=bound(custody)
    assert c['scope']==SCOPE
    assert c['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    return scope_exit(SCOPE,c['scope_iid'],c['boot_id'])


def scope_budget(deadline,seconds,now):
    stamp=datetime.datetime.fromisoformat(deadline.replace('Z','+00:00')).timestamp()
    assert now+seconds<stamp,'insufficient time before the next reporting window'
