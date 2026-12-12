"""Metadata policy for the independent noexec and guarded EOF qualifications.

Import is inert. Runtime callers explicitly choose identity, Git and PID1 checks.
No future source acceptance is synthesized by this module.
"""
import copy,hashlib,json,re,runpy,stat,subprocess,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
V=Path('/var/lib/jetstreamer')
NEGATIVE=V/'horizon266-115167580-retained-workerless-dec12-v1'
POSITIVE=V/'horizon266-115167580-retained-worker-eof-dec12-v1'
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-266-115167580-retained-v1')
EOF_ROOT=Path(str(ROOT)+'-worker-eof')
UNITS={'workerless':'horizon-qualify-266-115167580-retained-namespace-dec12-v1.service',
       'eof':'horizon-qualify-266-115167580-retained-worker-eof-dec12-v1.service'}
RELEASE=dict(path=str(V/'horizon253-delivery-controls-v1017-dec12-v1-native/native-roster-release.json'),sha256='fe94056e8fc800869cbe84a0c8fea64aebd1bf8b55066179237f73c094cb43ca')
FLEET=dict(path=str(V/'horizon253-delivery-controls-v1017-dec12-v1-fleet/accepted-build.json'),sha256='1d32a67345e1214d2f2367e40a20964f44eda44e95fa183ea183f4ebaa7d8f3f')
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
    if original:assert Path(r['path']).lstat().st_uid==0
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
def source_metadata(original,read=bound):
    assert original in [CONTRACT['prospect'],CONTRACT['closure']]
    actual,raw=reference(original['path'],immutable=False);assert actual==original
    # Native acceptance preserves these original root-controlled worktree paths.
    # There is no invented seal or copied source acceptance in this generation.
    return json.loads(raw)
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
    assert [c['slot'] for c in d['checkpoint_chain']]==[115133733,115139016,115143762,115150480,115155416,115161723]
    assert d['last_slot']==115167580 and d['argv'][6]=='--qualification-end-slot=115167580'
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
    assert binding['schema']=='foundation-266-115167580-namespace-source-binding-v1'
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
    assert drain['schema']=='foundation-266-115167580-workerless-namespace-drain-v1'
    assert drain['fixture_drained'] is drain['namespace_preflight_passed'] is drain['privileges_dropped'] is True
    assert drain['worker_started'] is drain['copied_worker_eof_qualified'] is drain['production_admitted'] is drain['publication_authorized'] is False
    assert drain['source_acceptance']==source['acceptance'] and drain['source_candidate']==source['candidate']
    assert drain['historical_failure']==scope['historical_failure']==source['historical_failure']==FAILURE
    assert scope['schema']=='foundation-266-115167580-workerless-namespace-v1' and scope['profile']['source']==source['candidate']
    assert scope['profile']['run_root']==str(ROOT) and scope['profile']['unit']==UNITS['workerless']
    assert profile_digest(scope['profile'])==source['profile_sha256']['workerless']
    assert result['scope']==drain['fixture_scope']['sha256'] and result['invocation']==drain['producer']['InvocationID']
    assert result['exit']==1 and result['worker_started'] is False and result['kernel_worker_execve_errno']=='EACCES'
    assert result['privileges_dropped'] is result['worker_exec_mount_noexec'] is True
    assert result['remount_proof']==drain['remount_proof']
    assert result['bound_worker_source_sha256']==scope['profile']['worker']['sha256']
    assert drain['pid1_success_cursor'].startswith('s=') and re.fullmatch('[a-f0-9]{32}',drain['producer']['InvocationID'])
    assert drain['negative_fixture'] is None
    return negative_ref
def negative_receipt(digest,binding,read=bound):
    assert digest_ok(digest);r=dict(path=str(NEGATIVE/'verified-drain.json'),sha256=digest)
    d=read(r);scope=read(d['fixture_scope']);result=validate_negative(d,scope,read(d['stdout']),binding,r)
    release=read(reference(NEGATIVE/'release.json')[0])
    assert release['guard_copy']==d['guard_copy'] and release['guard_plan']==d['guard_plan'] and release['guard_sample']==d['guard_sample']
    helper=runpy.run_path(str(HERE/'guard_proof.py'))
    helper['recheck'](d['guard_copy'],NEGATIVE,release['ready'],d['fixture_scope']['sha256'],scope['profile']['unit'],d['guard_plan'],scope['profile']['guard'])
    return result
def control_metadata(binding,reader=bound,dependencies=HERE):
    assert binding['controls']['release']==RELEASE and binding['controls']['fleet']==FLEET
    report=binding['controls']['report'];m=re.fullmatch(r'/home/ubuntu/\.codex/diagnostics/horizon-foundation-seven-lane-v([0-9]+)/completion.json',report['path'])
    assert m and int(m[1])>=1018 and digest_ok(report['sha256'])
    release=reader(RELEASE);native=reader(release['build']);fleet=reader(FLEET)
    assert release['source_revision']==native['source_revision']==fleet['source_revision']=='07acf786e60b46e32edc11dde81a2fd270dcbd55'
    assert release['build']==dict(path=str(V/'horizon253-delivery-controls-v1017-dec12-v1-native/accepted-build.json'),sha256='95490918cdd2fc6b94ac9e9db46def67815c0f2e67e38d467a1bc6c306b1dae7')
    assert release['roster']==native['artifact'] and len(native['source_hashes'])==324 and len(fleet['source_hashes'])==697
    for doc,n in [(native,182),(fleet,62)]:
        assert doc['tests_passed'] is True and doc['publication_authorized'] is False and len(doc['additional_exact_tests'])==n
        for name,out in doc['additional_exact_tests'].items():
            assert out.splitlines().count('running 1 test')==out.splitlines().count('test '+name+' ... ok')==1
            assert sum(line.startswith('test result: ok. 1 passed; 0 failed; 0 ignored;') for line in out.splitlines())==1
    return dict(release=RELEASE,native=release['build'],fleet=FLEET,report=report,live_authenticated=False)
def file_reference(path):
    # Runtime artifact/source reference: stream binaries without the small-JSON cap.
    p=Path(path);a=p.lstat();assert p.resolve()==p and stat.S_ISREG(a.st_mode) and a.st_nlink==1
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    z=p.lstat();assert (a.st_dev,a.st_ino,a.st_size,a.st_ctime_ns,a.st_mtime_ns)==(z.st_dev,z.st_ino,z.st_size,z.st_ctime_ns,z.st_mtime_ns)
    return dict(path=str(p),sha256=h)
def control_callbacks(binding):
    tree=Path(binding['namespace_worktree']);git=['git','--no-replace-objects','-c','safe.directory='+str(tree),'-C',str(tree)]
    def tip():
        return subprocess.check_output(git+['rev-parse','origin/account-updates'],text=True).strip()
    return dict(ref=file_reference,bound=bound,sha=lambda p:file_reference(p)['sha256'],tip=tip)
def authenticate_controls(binding):
    control_metadata(binding)
    C=control_callbacks(binding);a=runpy.run_path(str(HERE/'current_controls.py'))
    selected=a['selections'](C,RELEASE,binding['controls']['report'])
    assert selected['fleet_acceptance']==FLEET
    assert selected['current_controls']['route']=='upload_controls253'
    assert time.time()<selected['deadline']-150
    return selected
def fresh_controls(binding,selected,census,fit):
    runpy.run_path(str(HERE/'current_controls.py'))['fresh'](control_callbacks(binding),census,selected,fit)
    assert time.time()<selected['deadline']-150

def published_package(binding,files):
    tree=Path(binding['namespace_worktree']);rev=binding['namespace_revision']
    assert tree.is_absolute() and re.fullmatch('[a-f0-9]{40}',rev)
    git=['git','--no-replace-objects','-c','safe.directory='+str(tree),'-C',str(tree)]
    subprocess.run(git+['merge-base','--is-ancestor',rev,'origin/account-updates'],check=True)
    for name,item in files.items():
        assert Path(name).name==name and not Path(item['source_path']).is_absolute() and '..' not in Path(item['source_path']).parts
        assert hashlib.sha256(subprocess.check_output(git+['show',rev+':'+item['source_path']])).hexdigest()==item['sha256']
        assert hashlib.sha256(subprocess.check_output(git+['show','origin/account-updates:'+item['source_path']])).hexdigest()==item['sha256']
        assert reference(HERE/name)[0]['sha256']==item['sha256']
    source='tools/horizon257-source-profile/src/bin/epoch266_115167580_retained_source.rs'
    for revision in (binding['source_revision'],binding['build_revision'],'origin/account-updates'):
        assert hashlib.sha256(subprocess.check_output(git+['show',revision+':'+source])).hexdigest()==binding['source_sha256']

SOURCE_MEMBERS={'fixture.py','namespace_inputs.py','mount_namespace.py','worker_exec_probe.py','guard_proof.py','permission_plan.py','namespace_plan.py','contract.json','current_controls.py','current_capacity.py','current_joint.py','current_delivery253.py','current_post253.py'}
DATA_MEMBERS={'namespace-plan.json','source-binding.json','epoch-hashes.txt','actor-access-plan.json'}
def validate_seal(manifest,seal,kit,phase):
    assert manifest['schema']=='foundation-266-115167580-namespace-package-v1' and manifest['phase']==phase
    assert manifest['destination']==str(kit) and manifest['production_admitted'] is manifest['publication_authorized'] is False
    assert set(manifest['source_members'])==SOURCE_MEMBERS and set(manifest['data_members'])==DATA_MEMBERS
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
