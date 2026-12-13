"""Exact metadata binding for the inherited parent compiler; no admission on import."""
import datetime, hashlib, json, os, re, subprocess, runpy
from pathlib import Path
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon229-99001853-retained-parent-build-dec12-v2'
CONTROL=KIT/'controls'
UNIT='qa-foundation-229-99001853-retained-parent-build-dec12-v2.service'
REPO=Path('/home/ubuntu/.jetstreamer-private/foundation229-core-99001853-v1019-dec12')
REV='020072ed000f238993ace34744ea21f4d6ef6195'
WORKER_KIT=V/'horizon229-99001853-retained-worker-build-dec12-v2'
HERE=Path(__file__).resolve().parent
SUPPORT=HERE if HERE==CONTROL else HERE.parent
Q=runpy.run_path(str(SUPPORT/'qualification.py'))
OPERATOR=Q['REPO']
REL=Q['REL']+'/compiler/parent'
FILES=Q['expected_files']('parent')
WORK=Q['WORK']
WRITER=runpy.run_path(str(HERE/'cache_writer.py'))
def resource(name):
    return HERE/name if HERE==CONTROL else OPERATOR/FILES[name]
PARENT_212=V/'horizon212-91677935-parent-build-dec12-v1'
PARENT_RECEIPT=dict(path=str(PARENT_212/'verified-drain.json'),sha256='fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784')
SEED_TOOLS=PARENT_212/'controls'
SEED_SEAL='d72ea284c2132b0c197d698da979046184b604dae9471a56717931ad77e9968b'
FIFTH_DONOR=dict(path=str(V/'horizon229-98994104-bank98989414-parent-build-dec12-v1/verified-drain.json'),
    sha256='ec69df4629eea15065e32d10aa36dd413bdd0d8a00c673c14a685dfde5633b07')
COMPILER_DONOR=dict(path=str(V/'horizon212-91671049-parent-build-dec12-v1/verified-drain.json'),
    sha256='51743b214d4ba6875680c7cca146be29f28635690bc4c1c2721732bb7387fe44')
ANCESTOR_IMAGE=V/'horizon212-91671049-cargo-clone-dec12-v1/target.raw'
ANCESTOR_UUID='2ec1357b-d0b1-4310-8558-abca28cb2272'
ANCESTOR_SHA='ea64407003ee79d4da2cb81c33fde1ee47eae6c6685d7a2b3930a105d5608a89'
IMAGE=V/'horizon229-99001853-retained-cargo-clone-dec12-v2/target.raw'
IMAGE_UUID='c66ce392-5732-5184-8091-15b3cd7c5e35'
SCOPE='foundation229-99001853-retained-cache-copy-v2.scope'
CPUS={0,1,2,3}
LOCK=V/'horizon-seven-publication-controller-v222/cycle.lock'
COMMON=V/'horizon212-91635541-private-verification-v1/dispatch-v2.py'
COMMON_SHA='c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
FEATURE='epoch229-hourly-window-99001853-retained-qualification'
WORKER_FEATURE='epoch229-hourly-window-99001853-retained'
FEATURES=['epoch229-hourly-transaction-demotion-qualification', 'epoch229-hourly-window-98986209-bank98979572-qualification', 'epoch229-hourly-window-98986209-bank98981869-qualification', 'epoch229-hourly-window-98986209-bank98984299-qualification', 'epoch229-hourly-window-98986209-bank98985338-qualification', 'epoch229-hourly-window-98994104-retained-qualification', 'epoch229-hourly-window-98994104-bank98989414-qualification', 'epoch229-hourly-window-98994104-bank98989675-qualification', 'epoch229-hourly-window-99001853-retained-qualification']
MEMORY=28<<30
IMAGE_BYTES=12<<30
EVIDENCE=256<<20
MAXIMUM=1200
CUSTODY_ALLOWANCE=180
EXPECTED_WORKER_RECIPE_SHA='bffdd4a81fecc35f23b8727f72765fa63d00171f83d73d0606e884a4168f6ee1'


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
    assert d['schema']=='foundation-229-99001853-retained-candidate-worker-drain-v1'
    for k in ('producer_cgroup_drained','compiler_private_work_tmpfs_drained','retained_output_tmpfs_drained','final_stdio_fixture_checked_retained_executable'):
        assert d[k] is True,k
    assert d['publication_authorized'] is d['replay_admitted'] is False
    iid=d['invocation_id'];assert re.fullmatch('[a-f0-9]{32}',iid) and iid!='0'*32
    assert launch['owner']['InvocationID']==rec['invocation_id']==iid
    assert d['admission']['sha256']==launch['admission']['sha256']==rec['admission_sha256']
    assert rec['source']==admit['source_revision']==recipe['commit']==REV
    assert rec['verified_source_files']==291 and rec['cache']==recipe['locked_cache']
    assert rec['used_registry_archives'] and set(rec['used_registry_archives'])<=set(rec['checked_registry_archives'])
    assert rec['worker_sha256']!='ff32a25d30901ff55e6b51715da87ed5b88f92996f6eabc196076de3aa40d63f'
    assert admit['cpus']==[0,1,2,3] and launch['owner']['AllowedCPUs']=='0-3'
    assert admit['fit']['cpus']==admit['cpus'] and admit['fit']['siblings']==[64,65,66,67]
    assert rec['features']==[recipe['feature']]==[WORKER_FEATURE]
    assert rec['worker_sha256']==d['worker']['sha256'] and re.fullmatch('[a-f0-9]{64}',rec['worker_sha256']) and rec['worker_sha256']!='0'*64
    assert rec['native_tests_sha256']==d['test_transcript']['sha256'] and rec['native_tests_passed']==26
    assert rec['schema']=='foundation-epoch229-99001853-retained-historical-worker-build-v1'
    assert rec['native_test_selectors']==recipe['test_selectors'] and recipe['test_count']==26
    assert [r['argv'] for r in rec['command_results']]==recipe['argv']
    assert all(r['exit_code']==0 and r['index']==i and r['scope']==recipe['command_scopes'][i] for i,r in enumerate(rec['command_results']))
    assert rec['candidate_build_sha256']==rec['worker_sha256']
    assert runpy.run_path(str(resource('artifact_custody.py')))['validate_worker_receipt'](rec,recipe)
    assert d['retained_production_artifact']==rec['production_artifact'] and d['stdio_artifact']==rec['stdio_artifact'] and d['cargo_companion']==rec['cargo_companion']
    assert rec['dependency_test_overlay']==recipe['dependency_test_overlay']
    assert rec['backend']=='solana-v1.6.20-epoch229-hourly-transaction-demotion-candidate'
    assert rec['publication_authorized'] is False and rec['toolchain']=='rustc 1.51.0 (2fd73fabe 2021-03-23)'
    assert admit['unit']=='qa-foundation-229-99001853-retained-worker-build-dec12-v2.service'
    assert admit['maximum_seconds']==1440 and admit['memory_max_bytes']==24<<30
    assert admit['no_swap'] is True and admit['replay_admitted'] is admit['publication_authorized'] is False
    assert launch['owner']['MemoryMax']==str(24<<30) and launch['owner']['MemorySwapMax']=='0'
    tests=[v[v.index('--')-1] for v in recipe['argv'] if v[1]=='test']
    assert tests==recipe['test_selectors']
    assert len(tests)==len(set(tests))==26 and tests[-1]=='worker_remains_alive_across_framed_requests'
    for name in tests:assert text.splitlines().count('test '+name+' ... ok')==1,name
    assert text.count('test result: ok. 1 passed; 0 failed')==26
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
    assert post['qualified_controls']['accepted']==admit['accepted_controls']==Q['ACCEPTED']
    assert post['admission_report']==admit['report_completion']==launch['report_completion']
    assert bound(post['native_census'])['completion']==post['report_completion']
    assert bound(admit['native_census'])['completion']==admit['report_completion']
    assert post['qualified_controls']['release']==admit['native_release']
    assert launch['owner']['ControlGroup']=='/system.slice/'+admit['unit']
    assert d['parent_started'] is False
    assert Q['sealed'](WORKER_KIT/'controls')
    for name in ('artifact_custody.py','qualification.py','bridge.json','fit.py','current_capacity.py','dispatch230.py','account_controller.py'):
        assert ref(WORKER_KIT/'controls'/name)['sha256']==ref(resource(name))['sha256']
    assert admit['binding']==ref(WORKER_KIT/'controls/static-binding.json')
    assert admit['actor']==ref(WORKER_KIT/'controls/build.py')
    assert bound(admit['binding'])['controls']==admit['controls']
    boot=admit['boot_id'];assert boot==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    success(admit['unit'],d['invocation_id'],d['pid1_success_cursor'],boot)
    assert not Path('/run/foundation229-cold-worker-handoff-99001853-retained-dec12-v2/payload').is_mount()
    return dict(schema='foundation-229-99001853-retained-parent-worker-binding-v1',worker=d['worker'],worker_drain=drain_ref,
        worker_receipt=d['receipt'],worker_admission=d['admission'],worker_launch=d['launch'],native_tests=tests,
        feature=WORKER_FEATURE,worker_revision=REV,unit=admit['unit'],worker_invocation=d['invocation_id'],
        twenty_six_native_fixtures_passed=True,pid1_success_verified=True,mount_drained=True,cgroup_drained=True,
        publication_authorized=False,replay_admitted=False)


# The last accepted read of the original, not a request to reuse the E212 clone.
ANCESTOR_COPY=dict(path=str(PARENT_212/'target-custody.json'),sha256='7203af1539e4b89a396d3c3ad7c245002685823135abd23e5e3089f7ab145a98')
OLD_NODE='e14fca500f99ab8b238aed3268c846f845b597313d30259c46b1309391497c27'
VERIFY_SCOPE='foundation229-99001853-retained-parent-readback-v2.scope'
CUSTODY_REF=IMAGE.parent/'custody.json'
COPY_SECONDS=360
RECIPE_SHA='86262049bd1a998938939a1a315c0ac96e3e09b3fd826e3613e13d999cf11861'
SOURCES_SHA='e5106476f8ec57ae11380b75be4960418615a818d655b36b34388c3caea50b35'
FIFTH='3d1f3e98d2c8f293fa6c68479449b9eada256ade737a0365ceb216125618b294'
SIXTH='d7ebd620c441eef735036e209fbbe004a0c35ca3b5e5fa2c14b4c7e62295751f'

def selection(args):
    assert not args, "Use the exact E264/E266 generation including the earlier E212 and E230 routes"
    return None

def clock(deadline,seconds,now):
    assert now+seconds<datetime.datetime.fromisoformat(deadline.replace('Z','+00:00')).timestamp()

def git_at(repo,*args):
    prefix=['/usr/sbin/runuser','-u','ubuntu','--'] if os.geteuid()==0 else []
    return subprocess.check_output([*prefix,'/usr/bin/git','--no-replace-objects','-c','safe.directory='+str(repo),'-C',str(repo),*args],
        env=os.environ|{'GIT_OPTIONAL_LOCKS':'0'},timeout=120)

def ensure_checkout(repo,revision):
    assert repo.resolve(strict=True)==repo and re.fullmatch('[0-9a-f]{40}',revision)
    assert git_at(repo,'rev-parse','HEAD').decode().strip()==revision
    assert not git_at(repo,'status','--porcelain','--untracked-files=all')

def operator_files():
    return Q['operator_files']()

def sources(tip,revision,declared=None):
    ensure_checkout(OPERATOR,revision)
    ensure_checkout(REPO,REV)
    operator=operator_files()
    if declared is not None:assert declared==operator
    assert operator[FILES['recipe.json']]==RECIPE_SHA and operator[FILES['parent-sources.json']]==SOURCES_SHA
    assert operator[FILES['worker-recipe.json']]==EXPECTED_WORKER_RECIPE_SHA
    ledger=json.loads(resource('parent-sources.json').read_bytes());rows=ledger['parent_sources']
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

def inherited(tools,live=False):
    writer=tools['cache_writer']
    parent=bound(PARENT_RECEIPT)
    assert parent['original_target_custody']==ANCESTOR_COPY
    assert parent['cgroup_drained'] is parent['mount_drained'] is parent['tests_passed'] is True
    if live:
        success(parent['unit'],parent['invocation'],parent['pid1_success_cursor'],parent['boot_id'])
        donor,products=writer['checked'](FIFTH_DONOR)
    else:
        donor,products=writer['metadata'](FIFTH_DONOR,bound(COMPILER_DONOR),bound)
    prior=bound(ANCESTOR_COPY)
    assert prior['boot_id']==parent['boot_id']==donor['boot_id']
    assert prior['donor']==FIFTH_DONOR and prior['compiler_donor']==COMPILER_DONOR
    assert donor['parent']['sha256']=='011da09f533e176dfec9dbd8fd98926f06c595ab49a162cf46034f4998ee16d6' and donor['invocation']==prior['donor_invocation']
    assert prior['cache_readback']==writer['inventory'](products)
    assert writer['image_fields'](prior['original_image'],donor)
    assert prior['original_sha256']==prior['clone_sha256_before_uuid_change']==ANCESTOR_SHA
    binding=tools['retained_protocol']['from_metadata'](FIFTH_DONOR,donor,bound)
    if live:assert binding==read(SEED_TOOLS/'protocol-cache-binding.json')
    assert binding==bound(INCOMING)
    assert prior['protocol_binding_sha256']==tools['retained_protocol']['BINDING_SHA']
    return donor,products,prior,binding

CACHE_DONOR=WRITER['DRAIN']
SEED_IMAGE=WRITER['IMAGE']
SEED_UUID=WRITER['UUID']
PRIOR_COPY=Q['pin'](SEED_IMAGE.with_name('custody.json'),'c29786a38f9892ea9a6f270a65742bd859bb355e2a574ce48e342d1b9c939bb6')
INCOMING=Q['pin'](WRITER['KIT']/'controls/protocol-cache-binding.json','dab7a907db125c1c6c69d145e89daeffbaaa879e986929cab87684cdc670d59c')
PROTOCOL_SHA='31f88742f61ca2ec1ac6f652ea9f62ec178ca32d531d0fbaaa24e81e0f95811a'


def latest(inherited_files,inherited_binding):
    assert bound(INCOMING)==inherited_binding
    d,products,protocol=WRITER['metadata'](bound,inherited_files,inherited_binding)
    prior=bound(PRIOR_COPY)
    assert d['released_copy']==PRIOR_COPY and d['parent']['sha256']==OLD_NODE
    assert prior['donor']==FIFTH_DONOR and prior['compiler_donor']==COMPILER_DONOR
    assert prior['prior_copy']==ANCESTOR_COPY and prior['authority']==PARENT_RECEIPT
    assert prior['seed_seal']==Q['pin'](SEED_TOOLS/'deployment-seal-receipt.json',SEED_SEAL)
    assert prior['cache_readback']['map_sha256']==WRITER['ORIGINAL']
    assert prior['protocol_binding_sha256']==WRITER['digest'](inherited_binding)
    assert Q['sha']((json.dumps(protocol,indent=2,sort_keys=True)+'\n').encode())==PROTOCOL_SHA
    return d,products,prior,protocol


def lineage(live=False):
    tools=seed_tools()
    _,files,_,old=inherited(tools,live)
    assert old==read(SEED_TOOLS/'protocol-cache-binding.json')
    d,products,prior,protocol=latest(files,old)
    if live:
        assert d['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
        for name in ('parent','worker','independent_verifier','source_watch_helper','retained_protocol_helper'):
            file(d[name])
        success(WRITER['UNIT'],WRITER['IID'],d['pid1_success_cursor'],d['boot_id'])
        confirmed=bound(WRITER['CONFIRMED'])
        assert scope_exit(WRITER['POST_SCOPE'],'d10a4afe7feb46ab9f9b3a87ef4884cb',d['boot_id'])==confirmed['readback_pid1_success_cursor']
    return d,products,prior,protocol


def recorded_copy(c,d,prior):
    assert c['capture_actor']==ref(SEED_TOOLS/'custody.py')
    assert c['seed_seal']==ref(SEED_TOOLS/'deployment-seal-receipt.json')
    return copy_fields(c,d,prior)


def copy_fields(c,d,prior):
    assert c['schema']=='foundation-229-99001853-retained-private-cache-copy-v1'
    assert c['scope']==SCOPE and c['operator_revision'] and re.fullmatch('[0-9a-f]{32}',c['scope_iid']) and int(c['scope_iid'],16)
    assert c['cache_writer']==ref(OPERATOR/REL/'cache_writer.py')
    assert c['capture_actor']==prior['capture_actor']==Q['pin'](SEED_TOOLS/'custody.py','db2859a3c1f130168a9a0ac7ff87dabfcc8629a22fe29d8c900080357042ba38')
    assert c['seed_seal']==prior['seed_seal'] and c['seed_seal']['sha256']==SEED_SEAL
    assert c['seed_actor']==ref(OPERATOR/REL/'seed_cache.py') and c['capture_common']==ref(OPERATOR/REL/'common.py')
    assert c['prior_copy']==PRIOR_COPY and c['authority']==CACHE_DONOR
    assert c['protocol_binding_sha256']==PROTOCOL_SHA
    assert c['writer_custody']==d['original_target_custody']
    assert c['cache_readback']==WRITER['INVENTORY']
    assert c['donor']==CACHE_DONOR and c['donor_invocation']==d['invocation']
    assert c['boot_id']==d['boot_id'] and c['compiler_donor']==COMPILER_DONOR
    original=c['original_image'];clone=c['image']
    assert WRITER['image_fields'](original,d) and original['path']==str(SEED_IMAGE)
    assert clone['path']==str(IMAGE) and clone['device']==original['device'] and clone['inode']>0
    assert clone['inode'] not in (original['inode'],prior['original_image']['inode'])
    assert clone['filesystem_uuid']==IMAGE_UUID and IMAGE_UUID not in (SEED_UUID,prior['original_image']['filesystem_uuid'])
    for image in (original,clone):
        assert (image['mode'],image['uid'],image['gid'],image['links'],image['bytes'])==(0o100600,0,0,1,IMAGE_BYTES)
        assert 0<image['allocated_bytes']<=IMAGE_BYTES and image['mtime_ns']>0 and image['ctime_ns']>0
    assert c['original_sha256']==c['clone_sha256_before_uuid_change']
    assert re.fullmatch('[0-9a-f]{64}',c['original_sha256']) and int(c['original_sha256'],16)
    assert c['fit']['cpus']==sorted(CPUS) and c['fit']['siblings']==[64,65,66,67] and min(c['fit']['margins'].values())>=0
    assert c['fit']['persistent_bytes']==IMAGE_BYTES+(16<<20) and c['fit']['ram_bytes']==1<<30
    assert 'registered_controller_227' in c['fit']
    assert c['release']==c['qualified_controls']['release']==Q['RELEASE']
    assert c['qualified_controls']['accepted']==Q['ACCEPTED']
    assert c['qualified_controls']['previous_controls']==Q['PRIOR_ACCEPTED']
    assert c['qualified_controls']['previous_release']==Q['PRIOR_RELEASE']
    assert c['qualified_controls']['dispatch_only']==Q['DISPATCH_ONLY']
    assert c['qualified_controls']['after212_installation']==Q['INSTALL']
    assert c['selected_pair'] is None
    assert c['qualified_controls']['checked_prior_inputs']==871 and c['qualified_controls']['checked_published_inputs']==928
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
    assert unit in (SCOPE,VERIFY_SCOPE,WRITER['POST_SCOPE']) and re.fullmatch('[a-f0-9]{32}',iid) and int(iid,16)
    assert props(unit,['ActiveState','ControlGroup','Job'])==dict(ActiveState='inactive',ControlGroup='',Job='')
    assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
    events=[json.loads(line) for line in run('journalctl','-b','-u',unit,'-o','json','--no-pager').splitlines()]
    successes=[e for e in events if e.get('_PID')=='1' and e.get('_UID')=='0' and e.get('UNIT')==unit
        and e.get('INVOCATION_ID')==iid and e.get('MESSAGE','').endswith('Deactivated successfully.')]
    assert len(successes)==1 and successes[0]['_BOOT_ID']==boot.replace('-','')
    return successes[0]['__CURSOR']


DONOR_MANIFEST=dict(path=str(Path(CACHE_DONOR['path']).parent/'controls/compiler-manifest.json'),
    sha256='dd7c56e51409443487c68f902a0fc7a293a292d1f590b7af4afcdb8e4280175e')

def recipe_fields(recipe,donor):
    previous=donor['exact_compiler_recipe']['parent']
    assert recipe['commit']==REV and recipe['cwd']==str(REPO) and recipe['feature']==FEATURE
    assert recipe['resolved_features']==FEATURES==previous['resolved_features']+[FEATURE]
    assert recipe['argv'][:4]==[[FEATURE if arg==previous['feature'] else arg for arg in row] for row in previous['argv']]
    assert len(recipe['argv'])==6
    selectors=('retained_99001853_checks_both_checkpoints_in_order_and_all_ten_fields',
               'retained_99001853_binds_the_longer_range_and_rejects_previous_generation')
    template=recipe['argv'][1]
    i=template.index('--')+1
    assert recipe['argv'][4:]==[template[:i]+['called_program_demotion::tests::'+n]+template[i+1:] for n in selectors]
    for key in ('environment','toolchain','static_rocksdb','link_wrapper'):
        assert recipe[key]==previous[key]
    assert recipe['cargo_lock']==previous['cargo_lock']|{'path':str(REPO/'Cargo.lock')}
    assert set(recipe['late_bound_environment'])=={'JETSTREAMER_EPOCH229_99001853_WORKER_SHA256'}
    p=recipe['proposal']
    assert (p['wall_seconds'],p['postexit_verification_allowance_seconds'])==(MAXIMUM,CUSTODY_ALLOWANCE)
    assert (p['logical_cpu_ids'],p['physical_siblings'],p['cargo_jobs'])==(sorted(CPUS),[64,65,66,67],2)
    assert (p['cgroup_bytes'],p['swap_bytes'],p['private_ext4_hard_cap'],p['tmpfs_bytes_included'],p['home_handback_limit'])==(MEMORY,0,IMAGE_BYTES,8<<30,EVIDENCE)
    assert recipe['post_build']['expected_slots']==[98978468,98978469,98979572,99001853]
    assert recipe['post_build']['capability_schema']=='foundation-epoch229-retained-99001853-parent-capability-v1'
    assert recipe['post_build']['capability_arg']=='--epoch229-retained-99001853-capability'
    return recipe

def validate_credentials(c,worker,revision,operator):
    assert c['worker_binding']==worker and c['operator_revision']==revision and c['operator_sources']==operator
    proof,_=Q['controls'](c['qualified_controls']['published_tip'],c['selected_pair'])
    assert c['qualified_controls']==proof
    completion=bound(c['report'])
    stamp=datetime.datetime.fromisoformat(bound(completion['observer'])['recorded_at_utc'].replace('Z','+00:00')).timestamp()
    Q['report'](c['report'],proof['accepted'],stamp)
    assert bound(c['native_census'])
