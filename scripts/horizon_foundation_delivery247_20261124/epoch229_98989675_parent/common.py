"""Exact metadata binding for the inherited parent compiler; no admission on import."""
import datetime, hashlib, json, os, re, subprocess, runpy
from pathlib import Path
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon229-98994104-bank98989675-parent-build-dec12-v1'
CONTROL=KIT/'controls'
UNIT='qa-foundation-229-98994104-bank98989675-parent-build-dec12-v1.service'
REPO=Path('/home/ubuntu/.jetstreamer-private/foundation229-sixth-core-v1000-dec12')
REV='2c41352a89e42f26d0ee0a344e36763aa760de70'
WORKER_KIT=V/'horizon229-98994104-bank98989675-worker-build-dec12-v1'
HERE=Path(__file__).resolve().parent
Q=runpy.run_path(str(HERE/'qualification.py'))
OPERATOR=Path('/home/ubuntu/.jetstreamer-private/foundation229-sixth-parent-v1000-dec12')
REL='scripts/horizon_foundation_delivery247_20261124/epoch229_98989675_parent'
PARENT_212=V/'horizon212-91677935-parent-build-dec12-v1'
PARENT_RECEIPT=dict(path=str(PARENT_212/'verified-drain.json'),sha256='fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784')
SEED_TOOLS=PARENT_212/'controls'
SEED_SEAL='d72ea284c2132b0c197d698da979046184b604dae9471a56717931ad77e9968b'
CACHE_DONOR=dict(path=str(V/'horizon229-98994104-bank98989414-parent-build-dec12-v1/verified-drain.json'),
    sha256='ec69df4629eea15065e32d10aa36dd413bdd0d8a00c673c14a685dfde5633b07')
COMPILER_DONOR=dict(path=str(V/'horizon212-91671049-parent-build-dec12-v1/verified-drain.json'),
    sha256='51743b214d4ba6875680c7cca146be29f28635690bc4c1c2721732bb7387fe44')
SEED_IMAGE=V/'horizon212-91671049-cargo-clone-dec12-v1/target.raw'
SEED_UUID='2ec1357b-d0b1-4310-8558-abca28cb2272'
SEED_SHA='ea64407003ee79d4da2cb81c33fde1ee47eae6c6685d7a2b3930a105d5608a89'
IMAGE=V/'horizon229-98994104-bank98989675-cargo-clone-dec12-v1/target.raw'
IMAGE_UUID='18b83d44-9ccc-56d0-b61a-3904f54390b8'
SCOPE='foundation229-98994104-bank98989675-cache-copy-v1.scope'
CPUS={0,1,2,3}
LOCK=V/'horizon-seven-publication-controller-v222/cycle.lock'
COMMON=V/'horizon212-91635541-private-verification-v1/dispatch-v2.py'
COMMON_SHA='c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
FEATURE='epoch229-hourly-window-98994104-bank98989675-qualification'
WORKER_FEATURE='epoch229-hourly-window-98994104-bank98989675'
FEATURES=['epoch229-hourly-transaction-demotion-qualification', 'epoch229-hourly-window-98986209-bank98979572-qualification', 'epoch229-hourly-window-98986209-bank98981869-qualification', 'epoch229-hourly-window-98986209-bank98984299-qualification', 'epoch229-hourly-window-98986209-bank98985338-qualification', 'epoch229-hourly-window-98994104-retained-qualification', 'epoch229-hourly-window-98994104-bank98989414-qualification', 'epoch229-hourly-window-98994104-bank98989675-qualification']
MEMORY=28<<30
IMAGE_BYTES=12<<30
EVIDENCE=256<<20
MAXIMUM=1200
CUSTODY_ALLOWANCE=180
EXPECTED_WORKER_RECIPE_SHA='977fd4db3796fe8394f643fd63973effe3f24578166901c3a7d2539cdad1ab06'


ref,file,bound=Q['ref'],Q['file'],Q['bound']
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
    assert event['__CURSOR']==cursor and event['_PID']=='1' and event['_UID']=='0' and event['UNIT']==unit and event['INVOCATION_ID']==iid
    assert event['_BOOT_ID']==boot.replace('-','') and event['MESSAGE'].endswith('Deactivated successfully.')
    return event

def worker_fields(d,rec,launch,admit,recipe,text):
    assert d['schema']=='foundation-229-98994104-bank98989675-candidate-worker-drain-v1'
    for k in ('producer_cgroup_drained','compiler_private_work_tmpfs_drained','retained_output_tmpfs_drained','final_stdio_fixture_checked_retained_executable'):
        assert d[k] is True,k
    assert d['publication_authorized'] is d['replay_admitted'] is False
    iid=d['invocation_id'];assert re.fullmatch('[a-f0-9]{32}',iid) and iid!='0'*32
    assert launch['owner']['InvocationID']==rec['invocation_id']==iid
    assert d['admission']['sha256']==launch['admission']['sha256']==rec['admission_sha256']
    assert rec['source']==admit['source_revision']==recipe['commit']==REV
    assert rec['verified_source_files']==291 and rec['cache']==recipe['locked_cache']
    assert rec['used_registry_archives'] and set(rec['used_registry_archives'])<=set(rec['checked_registry_archives'])
    assert rec['worker_sha256']!='ffe83e7cb65aef5e615f88925824a89600f12c660836e56c489edcde03ecd3ac'
    assert admit['cpus']==[0,1,2,3] and launch['owner']['AllowedCPUs']=='0-3'
    assert admit['fit']['cpus']==admit['cpus'] and admit['fit']['siblings']==[64,65,66,67]
    assert rec['features']==[recipe['feature']]==[WORKER_FEATURE]
    assert rec['worker_sha256']==d['worker']['sha256'] and re.fullmatch('[a-f0-9]{64}',rec['worker_sha256']) and rec['worker_sha256']!='0'*64
    assert rec['native_tests_sha256']==d['test_transcript']['sha256'] and rec['native_tests_passed']==25
    assert rec['schema']=='foundation-epoch229-98994104-bank98989675-historical-worker-build-v1'
    assert rec['native_test_selectors']==recipe['test_selectors'] and recipe['test_count']==25
    assert [r['argv'] for r in rec['command_results']]==recipe['argv']
    assert all(r['exit_code']==0 and r['index']==i and r['scope']==recipe['command_scopes'][i] for i,r in enumerate(rec['command_results']))
    assert rec['candidate_build_sha256']==rec['worker_sha256']
    assert runpy.run_path(str(Path(__file__).resolve().parent/'artifact_custody.py'))['validate_worker_receipt'](rec,recipe)
    assert d['retained_production_artifact']==rec['production_artifact'] and d['stdio_artifact']==rec['stdio_artifact'] and d['cargo_companion']==rec['cargo_companion']
    assert rec['dependency_test_overlay']==recipe['dependency_test_overlay']
    assert rec['backend']=='solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate'
    assert rec['publication_authorized'] is False and rec['toolchain']=='rustc 1.51.0 (2fd73fabe 2021-03-23)'
    assert admit['unit']=='qa-foundation-229-98994104-bank98989675-worker-build-dec12-v1.service'
    assert admit['maximum_seconds']==1440 and admit['memory_max_bytes']==24<<30
    assert admit['no_swap'] is True and admit['replay_admitted'] is admit['publication_authorized'] is False
    assert launch['owner']['MemoryMax']==str(24<<30) and launch['owner']['MemorySwapMax']=='0'
    tests=[v[v.index('--')-1] for v in recipe['argv'] if v[1]=='test']
    assert tests==recipe['test_selectors']
    assert len(tests)==len(set(tests))==25 and tests[-1]=='worker_remains_alive_across_framed_requests'
    for name in tests:assert text.splitlines().count('test '+name+' ... ok')==1,name
    assert text.count('test result: ok. 1 passed; 0 failed')==25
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
    assert Q['sealed'](WORKER_KIT/'handback')==d['sealed_custody']
    assert d['receipt']==ref(WORKER_KIT/'handback/worker.json') and d['test_transcript']==ref(WORKER_KIT/'handback/native-tests.txt')
    assert d['admission']==ref(WORKER_KIT/'handback/admission.json') and d['compiler_log']==ref(WORKER_KIT/'handback/build.log')
    assert d['postexit_fit']==ref(WORKER_KIT/'postexit-custody-admission.json')
    post=bound(d['postexit_fit'])
    assert post['compiler_drained'] and post['still_charged_handback_bytes']==64<<20 and not post['publication_authorized']
    assert post['fit']['cpus']==sorted(CPUS) and post['fit']['siblings']==[64,65,66,67]
    assert post['qualified_controls']['accepted']==admit['accepted_controls']
    assert post['qualified_controls']['release']==admit['native_release']
    assert launch['owner']['ControlGroup']=='/system.slice/'+admit['unit']
    assert d['parent_started'] is False
    assert Q['sealed'](WORKER_KIT/'controls')
    for name in ('artifact_custody.py','qualification.py','bridge.json','fit.py'):
        assert ref(WORKER_KIT/'controls'/name)['sha256']==ref(HERE/name)['sha256']
    assert admit['binding']==ref(WORKER_KIT/'controls/static-binding.json')
    assert admit['actor']==ref(WORKER_KIT/'controls/build.py')
    assert bound(admit['binding'])['controls']==admit['controls']
    boot=admit['boot_id'];assert boot==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    success(admit['unit'],d['invocation_id'],d['pid1_success_cursor'],boot)
    assert not Path('/run/foundation229-cold-worker-handoff-98994104-bank98989675-dec12-v1/payload').is_mount()
    return dict(schema='foundation-229-98994104-bank98989675-parent-worker-binding-v1',worker=d['worker'],worker_drain=drain_ref,
        worker_receipt=d['receipt'],worker_admission=d['admission'],worker_launch=d['launch'],native_tests=tests,
        feature=WORKER_FEATURE,worker_revision=REV,unit=admit['unit'],worker_invocation=d['invocation_id'],
        twenty_five_native_fixtures_passed=True,pid1_success_verified=True,mount_drained=True,cgroup_drained=True,
        publication_authorized=False,replay_admitted=False)


# The last accepted read of the original, not a request to reuse the E212 clone.
PRIOR_COPY=dict(path=str(PARENT_212/'target-custody.json'),sha256='7203af1539e4b89a396d3c3ad7c245002685823135abd23e5e3089f7ab145a98')
OLD_NODE='011da09f533e176dfec9dbd8fd98926f06c595ab49a162cf46034f4998ee16d6'
VERIFY_SCOPE='foundation229-98994104-bank98989675-parent-readback-v1.scope'
CUSTODY_REF=IMAGE.parent/'custody.json'
COPY_SECONDS=360
RECIPE_SHA='dd704870f4bea00ed6288826662f09bca67f984f35eb7cd6dadb5260bbf895da'
SOURCES_SHA='7b7a7d725ed9b9eb41786d78647b230effa037397d9ca62789e5b992498fa76c'
FIFTH='3d1f3e98d2c8f293fa6c68479449b9eada256ade737a0365ceb216125618b294'
SIXTH='d7ebd620c441eef735036e209fbbe004a0c35ca3b5e5fa2c14b4c7e62295751f'

def selection(args):
    assert len(args) in (0,4)
    if args:return [dict(path=args[0],sha256=args[1]),dict(path=args[2],sha256=args[3])]

def clock(deadline,seconds,now):
    assert now+seconds<datetime.datetime.fromisoformat(deadline.replace('Z','+00:00')).timestamp()

def git_at(repo,*args):
    return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(repo),'-C',str(repo),*args],
        env=os.environ|{'GIT_OPTIONAL_LOCKS':'0'},timeout=120)

def ensure_checkout(repo,revision):
    assert repo.resolve(strict=True)==repo and re.fullmatch('[0-9a-f]{40}',revision)
    assert git_at(repo,'rev-parse','HEAD').decode().strip()==revision
    assert not git_at(repo,'status','--porcelain','--untracked-files=all')

def operator_files():
    root=OPERATOR/REL
    assert root.resolve()==root
    paths=sorted(root.iterdir())+[root.parent/'epoch229_98989414_candidate/fifth-source-fixture.json',
                                root.parent/'epoch229_98989676_candidate/sixth-source-fixture.json']
    assert ref(paths[-2])['sha256']==FIFTH and ref(paths[-1])['sha256']==SIXTH
    return {str(p.relative_to(OPERATOR)):ref(p)['sha256'] for p in paths}

def sources(tip,revision,declared=None):
    ensure_checkout(OPERATOR,revision)
    ensure_checkout(REPO,REV)
    operator=operator_files()
    if declared is not None:assert declared==operator
    assert operator[REL+'/recipe.json']==RECIPE_SHA and operator[REL+'/parent-sources.json']==SOURCES_SHA
    assert operator[REL+'/worker-recipe.json']==EXPECTED_WORKER_RECIPE_SHA
    ledger=json.loads((HERE/'parent-sources.json').read_bytes());rows=ledger['parent_sources']
    assert ledger['source_revision']==REV and len(rows)==765
    Q['provenance'](tip,revision,operator,rows)
    for row in rows:
        p=REPO/row['file'];data=os.readlink(p).encode() if p.is_symlink() else p.read_bytes()
        assert len(data)==row['bytes'] and Q['sha'](data)==row['sha256'],p
    return operator

def seed_tools():
    seal=Q['sealed'](SEED_TOOLS)
    assert seal['sha256']==SEED_SEAL
    return {name:runpy.run_path(str(SEED_TOOLS/(name+'.py'))) for name in
        ('cache_writer','retained_protocol','cargo_readback','custody')}

def lineage(live=False):
    tools=seed_tools()
    writer=tools['cache_writer']
    parent=bound(PARENT_RECEIPT)
    assert parent['original_target_custody']==PRIOR_COPY
    assert parent['cgroup_drained'] is parent['mount_drained'] is parent['tests_passed'] is True
    if live:
        success(parent['unit'],parent['invocation'],parent['pid1_success_cursor'],parent['boot_id'])
        donor,products=writer['checked'](CACHE_DONOR)
    else:
        donor,products=writer['metadata'](CACHE_DONOR,bound(COMPILER_DONOR),bound)
    prior=bound(PRIOR_COPY)
    assert prior['boot_id']==parent['boot_id']==donor['boot_id']
    assert prior['donor']==CACHE_DONOR and prior['compiler_donor']==COMPILER_DONOR
    assert donor['parent']['sha256']==OLD_NODE and donor['invocation']==prior['donor_invocation']
    assert prior['cache_readback']==writer['inventory'](products)
    assert writer['image_fields'](prior['original_image'],donor)
    assert prior['original_sha256']==prior['clone_sha256_before_uuid_change']==SEED_SHA
    binding=tools['retained_protocol']['from_metadata'](CACHE_DONOR,donor,bound)
    assert binding==read(SEED_TOOLS/'protocol-cache-binding.json')
    assert prior['protocol_binding_sha256']==tools['retained_protocol']['BINDING_SHA']
    return donor,products,prior,binding

def recorded_copy(c,d,prior):
    assert c['schema']=='foundation-229-98994104-bank98989675-private-cache-copy-v1'
    assert c['scope']==SCOPE and c['operator_revision'] and re.fullmatch('[0-9a-f]{32}',c['scope_iid']) and int(c['scope_iid'],16)
    assert c['cache_writer']==ref(SEED_TOOLS/'cache_writer.py')
    assert c['capture_actor']==ref(SEED_TOOLS/'custody.py')
    assert c['seed_seal']==ref(SEED_TOOLS/'deployment-seal-receipt.json') and c['seed_seal']['sha256']==SEED_SEAL
    assert c['seed_actor']==ref(OPERATOR/REL/'seed_cache.py') and c['capture_common']==ref(OPERATOR/REL/'common.py')
    assert c['prior_copy']==PRIOR_COPY and c['authority']==PARENT_RECEIPT
    assert c['protocol_binding_sha256']==prior['protocol_binding_sha256']
    assert c['writer_custody']==d['original_target_custody']
    assert c['cache_readback']==prior['cache_readback']
    assert c['donor']==CACHE_DONOR and c['donor_invocation']==d['invocation']
    assert c['boot_id']==d['boot_id'] and c['compiler_donor']==COMPILER_DONOR
    original=c['original_image'];clone=c['image']
    assert original==prior['original_image'] and original['path']==str(SEED_IMAGE)
    assert clone['path']==str(IMAGE) and clone['device']==original['device'] and clone['inode']>0
    assert clone['inode'] not in (original['inode'],prior['image']['inode'])
    assert clone['filesystem_uuid']==IMAGE_UUID and IMAGE_UUID not in (SEED_UUID,prior['image']['filesystem_uuid'])
    for image in (original,clone):
        assert (image['mode'],image['uid'],image['gid'],image['links'],image['bytes'])==(0o100600,0,0,1,IMAGE_BYTES)
        assert 0<image['allocated_bytes']<=IMAGE_BYTES and image['mtime_ns']>0 and image['ctime_ns']>0
    assert c['original_sha256']==c['clone_sha256_before_uuid_change']==SEED_SHA
    assert c['fit']['cpus']==sorted(CPUS) and c['fit']['siblings']==[64,65,66,67] and min(c['fit']['margins'].values())>=0
    assert c['fit']['persistent_bytes']==IMAGE_BYTES+(16<<20) and c['fit']['ram_bytes']==1<<30
    assert 'registered_controller_227' in c['fit']
    assert c['release']==c['qualified_controls']['release']
    assert c['qualified_controls']['checked_prior_inputs']==823
    assert c['unmounted_filesystem_check'] and c['consumer_check']['matching_consumers']==c['consumer_check']['loops']==0
    assert c['publication_authorized'] is c['replay_admitted'] is False
    return c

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

def copied(reference):
    assert reference['path']==str(CUSTODY_REF)
    donor,_,prior,_=lineage(live=True)
    c=recorded_copy(bound(reference),donor,prior)
    assert c['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    return c,scope_exit(SCOPE,c['scope_iid'],c['boot_id'])

def scope_exit(unit,iid,boot):
    assert unit in (SCOPE,VERIFY_SCOPE) and re.fullmatch('[a-f0-9]{32}',iid) and int(iid,16)
    assert props(unit,['ActiveState','ControlGroup','Job'])==dict(ActiveState='inactive',ControlGroup='',Job='')
    assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
    events=[json.loads(line) for line in run('journalctl','-b','-u',unit,'-o','json','--no-pager').splitlines()]
    successes=[e for e in events if e.get('_PID')=='1' and e.get('_UID')=='0' and e.get('UNIT')==unit
        and e.get('INVOCATION_ID')==iid and e.get('MESSAGE','').endswith('Deactivated successfully.')]
    assert len(successes)==1 and successes[0]['_BOOT_ID']==boot.replace('-','')
    return successes[0]['__CURSOR']


DONOR_MANIFEST=dict(path=str(Path(CACHE_DONOR['path']).parent/'controls/compiler-manifest.json'),
    sha256='ba9a87cc29b1a9992213188cc38218478e4b69030c1e08165e7c1ca2c2a6a39c')

def recipe_fields(recipe,donor):
    previous=donor['exact_compiler_recipe']['parent']
    assert recipe['commit']==REV and recipe['cwd']==str(REPO) and recipe['feature']==FEATURE
    assert recipe['resolved_features']==FEATURES==previous['resolved_features']+[FEATURE]
    assert recipe['argv']==[[FEATURE if arg==previous['feature'] else arg for arg in row] for row in previous['argv']]
    assert len(recipe['argv'])==4
    for key in ('environment','toolchain','static_rocksdb','link_wrapper'):
        assert recipe[key]==previous[key]
    assert recipe['cargo_lock']==previous['cargo_lock']|{'path':str(REPO/'Cargo.lock')}
    assert set(recipe['late_bound_environment'])=={'JETSTREAMER_EPOCH229_98989675_WORKER_SHA256'}
    p=recipe['proposal']
    assert (p['wall_seconds'],p['postexit_verification_allowance_seconds'])==(MAXIMUM,CUSTODY_ALLOWANCE)
    assert (p['logical_cpu_ids'],p['physical_siblings'],p['cargo_jobs'])==(sorted(CPUS),[64,65,66,67],2)
    assert (p['cgroup_bytes'],p['swap_bytes'],p['private_ext4_hard_cap'],p['tmpfs_bytes_included'],p['home_handback_limit'])==(MEMORY,0,IMAGE_BYTES,8<<30,EVIDENCE)
    assert recipe['post_build']['expected_slots']==[98978468,98978469,98979572,98994104]
    assert recipe['post_build']['capability_schema']=='foundation-epoch229-retained-98994104-bank98989675-parent-capability-v1'
    assert recipe['post_build']['capability_arg']=='--epoch229-retained-98994104-bank98989675-capability'
    return recipe

def validate_credentials(c,worker,revision,operator):
    assert c['worker_binding']==worker and c['operator_revision']==revision and c['operator_sources']==operator
    proof,_=Q['controls'](c['qualified_controls']['published_tip'],c['selected_pair'])
    assert c['qualified_controls']==proof
    completion=bound(c['report'])
    stamp=datetime.datetime.fromisoformat(bound(completion['observer'])['recorded_at_utc'].replace('Z','+00:00')).timestamp()
    Q['report'](c['report'],proof['accepted'],stamp)
    assert bound(c['native_census'])
