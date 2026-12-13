"""Metadata policy for the independent noexec and guarded EOF qualifications.

Import is inert. Runtime callers explicitly choose identity, Git and PID1 checks.
No future source acceptance is synthesized by this module.
"""
import copy,hashlib,json,re,runpy,stat,subprocess,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
V=Path('/var/lib/jetstreamer')
NEGATIVE=V/'horizon266-115174703-retained-workerless-dec13-v1'
POSITIVE=V/'horizon266-115174703-retained-worker-eof-dec13-v1'
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-266-115174703-retained-v1')
EOF_ROOT=Path(str(ROOT)+'-worker-eof')
UNITS={'workerless':'horizon-qualify-266-115174703-retained-namespace-dec13-v1.service',
       'eof':'horizon-qualify-266-115174703-retained-worker-eof-dec13-v1.service'}
GATE=runpy.run_path(str(HERE/'admission_gate.py'))
N=runpy.run_path(str(HERE/'namespace_plan.py'))
CONTRACT=N['CONTRACT']
FAILURE=CONTRACT['historical_failure']
FIELDS=('device','inode','size','mtime_ns','ctime_ns','uid','gid','mode')
FLAGS={'ro','nosuid','nodev','noexec'}
def digest_ok(s):return isinstance(s,str) and re.fullmatch('[a-f0-9]{64}',s) is not None and int(s,16)>0
def reference(path,immutable=True):
    p=Path(path);a=p.lstat();assert p.resolve()==p and stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_size<=32<<20
    if immutable:assert a.st_uid==0 and not a.st_mode&0o222
    b=p.read_bytes();z=p.lstat();assert (a.st_dev,a.st_ino,a.st_size,a.st_ctime_ns,a.st_mtime_ns)==(z.st_dev,z.st_ino,z.st_size,z.st_ctime_ns,z.st_mtime_ns)
    return dict(path=str(p),sha256=hashlib.sha256(b).hexdigest()),b
def bound(r):
    assert set(r)=={'path','sha256'} and digest_ok(r['sha256'])
    original=r in [CONTRACT['prospect'],CONTRACT['closure']]
    actual,data=reference(r['path'],immutable=not original);assert actual==r
    if original:
        meta=Path(r['path']).lstat()
        assert meta.st_uid==meta.st_gid==1000 and not meta.st_mode&0o002
    return json.loads(data)
def metadata(path):
    p=Path(path);s=p.lstat();assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1
    return dict(device=s.st_dev,inode=s.st_ino,size=s.st_size,ctime_ns=s.st_ctime_ns,mtime_ns=s.st_mtime_ns,uid=s.st_uid,gid=s.st_gid,mode=stat.S_IMODE(s.st_mode))
def validate_identity(expected,actual):
    assert all(type(expected[k]) is int and expected[k]==actual[k] for k in FIELDS)
    assert actual['uid']==0 and not actual['mode']&0o222
def validate_mount(expected,actual,flags):validate_identity(expected,actual);assert FLAGS<=set(flags)
def historical_metadata(binding,read=bound):
    assert binding['historical_failure']==FAILURE
    return N['prior_history'](read)
def phase_profile(plan,phase,probe_ref):
    assert phase in UNITS and plan['source_acceptance_pending'] is False
    assert plan['namespace_qualified'] is plan['copied_worker_eof_qualified'] is plan['production_admitted'] is plan['publication_authorized'] is False
    d=copy.deepcopy(plan['profile']);old=Path(d['run_root']);assert old==ROOT
    run=ROOT if phase=='workerless' else EOF_ROOT
    for row in [*d['readonly_bindings'],d['worker_binding']]:row['destination']=str(run/Path(row['destination']).relative_to(old))
    d['run_root']=str(run);d['unit']=UNITS[phase]
    d['environment']={k:v.replace(str(old),str(run)) for k,v in d['environment'].items()}
    d['argv']=[x.replace(str(old),str(run)) for x in d['argv']]
    d['checkpoint_names']=dict(d['checkpoint_names'],path=str((NEGATIVE if phase=='workerless' else POSITIVE)/'epoch-hashes.txt'))
    d['argv'][5]='--epoch-hashes='+d['checkpoint_names']['path']
    assert len(d['readonly_bindings'])==5 and d['worker_binding']['destination']==str(run/'ledger/historical-worker')
    assert [c['slot'] for c in d['checkpoint_chain']]==[115133733,115139016,115143762,115150480,115155416,115161723,115167580]
    assert d['last_slot']==115174703 and d['argv'][6]=='--qualification-end-slot=115174703'
    d['worker_execution_route']=copy.deepcopy(plan['profile']['worker_execution_route'])
    route=d['worker_execution_route'];route['probe_directory']=str(run/'scratch/worker-execution-proof');route['probe_helper']=probe_ref
    d['source_revision']=route['parent_revision']
    route.pop('proposed_probe_helper',None);route.pop('source_probe_helper',None)
    d['production_admitted']=False;d['publication_authorized']=False
    return d
def profile_digest(profile):
    return hashlib.sha256((json.dumps(profile,indent=2,sort_keys=True)+'\n').encode()).hexdigest()
def profile_digests(plan):
    return {phase:profile_digest(phase_profile(plan,phase,dict(path=str(kit/'worker_exec_probe.py'),sha256=CONTRACT['adapted_helpers']['worker_exec_probe.py']))) for phase,kit in [('workerless',NEGATIVE),('eof',POSITIVE)]}
def validate_bound_source(binding,plan,read=bound,dependencies=HERE):
    assert binding['schema']=='foundation-266-115174703-namespace-source-binding-v1'
    assert binding['acceptance']==CONTRACT['acceptance'] and binding['candidate']==CONTRACT['candidate']
    assert binding['source_sha256']==CONTRACT['rust_sha256'] and binding['source_revision']==CONTRACT['source_revision']
    assert binding['build_revision']==CONTRACT['build_revision'] and binding['source_contract_sha256']==reference(dependencies/'contract.json',immutable=False)[0]['sha256']
    assert plan==N['build_plan'](read)
    assert plan['profile']['source']==binding['candidate'] and plan['source_acceptance_pending'] is False
    assert binding['historical_namespace']==N['prior_history'](read)
    assert binding['profile_sha256']==profile_digests(plan)
    return read(binding['candidate'])
def validate_negative(drain,scope,result,source,negative_ref):
    assert negative_ref['path']==str(NEGATIVE/'verified-drain.json') and digest_ok(negative_ref['sha256'])
    assert drain['schema']=='foundation-266-115174703-workerless-namespace-drain-v1'
    assert drain['fixture_drained'] is drain['namespace_preflight_passed'] is drain['privileges_dropped'] is True
    assert drain['worker_started'] is drain['copied_worker_eof_qualified'] is drain['production_admitted'] is drain['publication_authorized'] is False
    assert drain['source_acceptance']==source['acceptance'] and drain['source_candidate']==source['candidate']
    assert drain['historical_failure']==scope['historical_failure']==source['historical_failure']==FAILURE
    assert scope['schema']=='foundation-266-115174703-workerless-namespace-v1' and scope['profile']['source']==source['candidate']
    assert scope['profile']['run_root']==str(ROOT) and scope['profile']['unit']==UNITS['workerless']
    assert profile_digest(scope['profile'])==source['profile_sha256']['workerless']
    assert result['scope']==drain['fixture_scope']['sha256'] and result['invocation']==drain['producer']['InvocationID']
    assert result['exit']==1 and result['worker_started'] is False and result['kernel_worker_execve_errno']=='EACCES'
    assert result['privileges_dropped'] is result['worker_exec_mount_noexec'] is True
    assert result['remount_proof']==drain['remount_proof']
    assert result['bound_worker_source_sha256']==scope['profile']['worker']['sha256']
    assert drain['pid1_success_cursor'].startswith('s=') and re.fullmatch('[a-f0-9]{32}',drain['producer']['InvocationID'])
    assert scope.get('negative_fixture') is None and drain['negative_fixture'] is None
    return negative_ref
def negative_receipt(digest,binding,read=bound):
    assert digest_ok(digest);r=dict(path=str(NEGATIVE/'verified-drain.json'),sha256=digest)
    d=read(r);scope=read(d['fixture_scope']);result=validate_negative(d,scope,read(d['stdout']),binding,r)
    release=read(reference(NEGATIVE/'release.json')[0])
    assert release['guard_copy']==d['guard_copy'] and release['guard_plan']==d['guard_plan'] and release['guard_sample']==d['guard_sample']
    helper=runpy.run_path(str(HERE/'guard_proof.py'))
    helper['recheck'](d['guard_copy'],NEGATIVE,release['ready'],d['fixture_scope']['sha256'],scope['profile']['unit'],d['guard_plan'],scope['profile']['guard'])
    fit=read(d['fit'])
    assert d['fit']['path']==str(NEGATIVE/'fit.json') and fit['release']==CONTRACT['release']
    assert (fit['memory'],fit['disk'])==(3<<30,144<<20)
    assert fit['held_ram_fit']['cpus']==[60,61] and fit['held_ram_fit']['siblings']==[124,125]
    assert fit['qualified_controls']['scope_bindings']['native']==CONTRACT['native']
    assert d['fixture_scope']['path']==str(NEGATIVE/'scope.json') and d['stdout']['path']==str(NEGATIVE/'stdout')
    assert d['remount_proof']==reference(NEGATIVE/'bootstrap-proof/remount.json')[0]
    assert d['runner']==reference(NEGATIVE/'fixture.py')[0] and d['mount_helper']==reference(NEGATIVE/'mount_namespace.py')[0]
    a=GATE['ops']()
    a['success'](UNITS['workerless'],d['producer']['InvocationID'],d['pid1_success_cursor'],scope['boot_id'])
    a['success'](UNITS['workerless'].replace('.service','-guard.service'),d['guard_invocation'],d['guard_success_cursor'],scope['boot_id'])
    return result
def control_metadata(binding):
    selected=binding['controls']
    assert selected==GATE['request'](selected['report'],selected['completion253'])
    return dict(selected,live_authenticated=False)

def published_package(binding,files):
    tree=Path(binding['namespace_worktree']);rev=binding['namespace_revision']
    assert tree.is_absolute() and re.fullmatch('[a-f0-9]{40}',rev)
    git=['git','--no-replace-objects','-c','safe.directory='+str(tree),'-C',str(tree)]
    subprocess.run(git+['merge-base','--is-ancestor',rev,'origin/account-updates'],check=True)
    GATE['operator_members'](files)
    for name,item in files.items():
        assert Path(name).name==name and not Path(item['source_path']).is_absolute() and '..' not in Path(item['source_path']).parts
        assert hashlib.sha256(subprocess.check_output(git+['show',rev+':'+item['source_path']])).hexdigest()==item['sha256']
        assert hashlib.sha256(subprocess.check_output(git+['show','origin/account-updates:'+item['source_path']])).hexdigest()==item['sha256']
        assert reference(HERE/name)[0]['sha256']==item['sha256']
    source='tools/horizon257-source-profile/src/bin/epoch266_115174703_retained_source.rs'
    for revision in (binding['source_revision'],binding['build_revision'],rev,'origin/account-updates'):
        assert hashlib.sha256(subprocess.check_output(git+['show',revision+':'+source])).hexdigest()==binding['source_sha256']

SOURCE_MEMBERS={'fixture.py','namespace_inputs.py','mount_namespace.py','worker_exec_probe.py','guard_proof.py','permission_plan.py','namespace_plan.py','contract.json','admission_gate.py'}|set(CONTRACT['control_sources'])
DATA_MEMBERS={'namespace-plan.json','source-binding.json','epoch-hashes.txt','actor-access-plan.json'}
def validate_seal(manifest,seal,kit,phase):
    assert manifest['schema']=='foundation-266-115174703-namespace-package-v1' and manifest['phase']==phase
    assert manifest['destination']==str(kit) and manifest['production_admitted'] is manifest['publication_authorized'] is False
    assert set(manifest['source_members'])==SOURCE_MEMBERS and set(manifest['data_members'])==DATA_MEMBERS
    GATE['operator_members'](manifest['source_members'])
    rows=seal['members'];expected={**{n:i['sha256'] for n,i in manifest['source_members'].items()},**manifest['data_members']}
    assert len(rows)==len(expected)+1 and {r['name'] for r in rows}==set(expected)|{'package.json'}
    for row in rows:
        assert row['mode']=='0444' and row['bytes']>0 and digest_ok(row['sha256'])
        if row['name']!='package.json':assert row['sha256']==expected[row['name']]
    return expected
def package(kit,phase):
    assert kit==(NEGATIVE if phase=='workerless' else POSITIVE) and HERE==kit
    manifest=bound(reference(kit/'package.json')[0])
    seal=bound(reference(kit/'deployment-seal-receipt.json')[0])
    assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1' and seal['destination']==str(kit)
    assert seal['sealer_sha256']=='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
    assert all(seal[k] is False for k in ['publication_authorized','replay_launch_authorized','r2_mutations','remote_mutations'])
    validate_seal(manifest,seal,kit,phase)
    for row in seal['members']:assert reference(kit/row['name'])[0]['sha256']==row['sha256']
    binding=bound(reference(kit/'source-binding.json')[0]);plan=bound(reference(kit/'namespace-plan.json')[0])
    published_package(binding,manifest['source_members'])
    validate_bound_source(binding,plan)
    historical_metadata(binding)
    control_metadata(binding)
    d=phase_profile(plan,phase,reference(kit/'worker_exec_probe.py')[0])
    access=runpy.run_path(str(kit/'permission_plan.py'))['plan'](d,kit)
    assert bound(reference(kit/'actor-access-plan.json')[0])==access
    assert reference(kit/'epoch-hashes.txt')[0]==d['checkpoint_names']
    return binding,plan,d
