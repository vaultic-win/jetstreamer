"""Metadata policy for the independent noexec and guarded EOF qualifications.

Import is inert. Runtime callers explicitly choose identity, Git and PID1 checks.
No future source acceptance is synthesized by this module.
"""
import copy,hashlib,json,re,runpy,stat,subprocess,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
V=Path('/var/lib/jetstreamer')
NEGATIVE=V/'horizon266-115161723-retained-workerless-dec12-v2'
POSITIVE=V/'horizon266-115161723-retained-worker-eof-dec12-v2'
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-266-115161723-retained-v2')
EOF_ROOT=Path(str(ROOT)+'-worker-eof')
UNITS={'workerless':'horizon-qualify-266-115161723-retained-namespace-dec12-v2.service',
       'eof':'horizon-qualify-266-115161723-retained-worker-eof-dec12-v2.service'}
RELEASE=dict(path=str(V/'horizon212-91677935-controls-retained-v998-dec12-v1-native/native-roster-release.json'),sha256='4c596a0306e2abaf71e4c2d53db242b8486fd348f0537d98221d602f2eb02111')
FLEET=dict(path=str(V/'horizon212-91677935-controls-retained-v998-dec12-v1-fleet/accepted-build.json'),sha256='0c653b674e8d7b8c2f54e1b8482087207cb264dee101092f3ea50f675cd25d0d')
SOURCE_METADATA=V/'horizon266-115161723-source-metadata-dec12-v1'
FAILURE=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/266-next-115161723/namespace-v1002-dec12-v1/failed-drain.json',sha256='9aa6b5f8f455aa9ebe13dc2f3bef528e820fa4045023b24ff04a8d6b04db4c4d')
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
    actual,data=reference(r['path']);assert actual==r;return json.loads(data)
def metadata(path):
    p=Path(path);s=p.lstat();assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1
    return dict(device=s.st_dev,inode=s.st_ino,size=s.st_size,ctime_ns=s.st_ctime_ns,mtime_ns=s.st_mtime_ns,uid=s.st_uid,gid=s.st_gid,mode=stat.S_IMODE(s.st_mode))
def validate_identity(expected,actual):
    assert all(type(expected[k]) is int and expected[k]==actual[k] for k in FIELDS)
    assert actual['uid']==0 and not actual['mode']&0o222
def validate_mount(expected,actual,flags):validate_identity(expected,actual);assert FLAGS<=set(flags)
def failure_metadata(binding,read=bound):
    assert binding['prior_failure']==FAILURE
    d=read(FAILURE);assert d['schema']=='foundation-266-115161723-namespace-failed-drain-v1'
    assert d['namespace_qualified'] is d['expected_eacces_reached'] is d['worker_started'] is d['publication_authorized'] is False
    for role,iid,active,result,status in [('producer','37e8a93e80c94e75885c7a2f0949bf1c','failed','exit-code','1'),('guard','8db79012064548eebc606ea0856d6873','inactive','success','0')]:
        row=d[role];p=row['properties'];assert row['drained'] is True and row['invocation_id']==iid
        assert p['MainPID']==p['ControlPID']=='0' and p['ControlGroup']==p['Job']==''
        assert (p['ActiveState'],p['Result'],p['ExecMainStatus'])==(active,result,status)
        assert any(e['_PID']=='1' and e['INVOCATION_ID']==iid and (e.get('UNIT_RESULT')=='exit-code' if role=='producer' else e['MESSAGE'].endswith('Deactivated successfully.')) for e in row['pid1'])
    original=V/'horizon266-115161723-retained-workerless-dec12-v1'
    docs={}
    for name in ('release.json','scope.json','bootstrap-proof/remount.json','stderr'):
        r=d['evidence'][name];assert r['path']==str(original/name)
        actual,raw=reference(r['path'],immutable=False);assert actual==r
        docs[name]=raw.decode() if name=='stderr' else json.loads(raw)
    release=docs['release.json'];scope=docs['scope.json'];remount=docs['bootstrap-proof/remount.json']
    assert release['ready']['invocation']==d['producer']['invocation_id']==remount['invocation']
    assert release['ready']['scope_sha256']==d['evidence']['scope.json']['sha256']==remount['scope_sha256']
    assert release['ready']['remount_proof']==d['evidence']['bootstrap-proof/remount.json'] and release['ready']['privileges_dropped'] is True
    assert scope['profile']['source_acceptance']==binding['acceptance'] and scope['profile']['source']==binding['candidate']
    assert 'PermissionError: [Errno 13] Permission denied:' in docs['stderr'] and d['guard_sample']['path'] in docs['stderr']
    assert release['guard_sample']==d['guard_sample']
    actual,raw=reference(d['guard_sample']['path'],immutable=False);assert actual==d['guard_sample'];sample=json.loads(raw)
    assert sample['producer_invocation_id']==d['producer']['invocation_id'] and sample['guard_invocation_id']==d['guard']['invocation_id']
    assert sample['producer_stop_enabled'] and sample['trip_reason'] is None and sample['workers']==[]
    return FAILURE
def sealed_source_metadata(original,read=bound):
    # Native source validation preserves the original paths. Validate those exact
    # bytes and the independently Rust-sealed copy without rewriting provenance.
    assert Path(original['path']).parent==Path('/home/ubuntu/.jetstreamer-private/266-successor-v998-evidence-dec12')
    name=Path(original['path']).name;assert name in ('source-prospect.json','closure-binding-draft.json')
    actual,data=reference(original['path'],immutable=False);assert actual==original
    seal=read(reference(SOURCE_METADATA/'deployment-seal-receipt.json')[0])
    assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1' and seal['destination']==str(SOURCE_METADATA)
    assert seal['sealer_sha256']=='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
    assert all(seal[k] is False for k in ('publication_authorized','replay_launch_authorized','r2_mutations','remote_mutations'))
    matches=[r for r in seal['members'] if r['name']==name]
    assert len(matches)==1 and matches[0]['sha256']==original['sha256']
    copied=read(dict(path=str(SOURCE_METADATA/name),sha256=original['sha256']))
    assert json.loads(data)==copied
    return copied
def phase_profile(plan,phase,probe_ref):
    assert phase in UNITS and plan['source_acceptance_pending'] is False
    assert plan['namespace_qualified'] is plan['copied_worker_eof_qualified'] is plan['production_admitted'] is plan['publication_authorized'] is False
    d=copy.deepcopy(plan['profile']);old=Path(d['run_root']);assert old==Path('/home/ubuntu/.jetstreamer-private/qualification-266-115161723-retained-v1')
    run=ROOT if phase=='workerless' else EOF_ROOT
    for row in [*d['readonly_bindings'],d['worker_binding']]:row['destination']=str(run/Path(row['destination']).relative_to(old))
    d['run_root']=str(run);d['unit']=UNITS[phase]
    d['environment']={k:v.replace(str(old),str(run)) for k,v in d['environment'].items()}
    d['argv']=[x.replace(str(old),str(run)) for x in d['argv']]
    d['checkpoint_names']=dict(d['checkpoint_names'],path=str((NEGATIVE if phase=='workerless' else POSITIVE)/'epoch-hashes.txt'))
    d['argv'][5]='--epoch-hashes='+d['checkpoint_names']['path']
    assert len(d['readonly_bindings'])==5 and d['worker_binding']['destination']==str(run/'ledger/historical-worker')
    assert [c['slot'] for c in d['checkpoint_chain']]==[115133733,115139016,115143762,115150480,115155416]
    assert d['last_slot']==115161723 and d['argv'][6]=='--qualification-end-slot=115161723'
    d['worker_execution_route']=copy.deepcopy(plan['worker_execution_route'])
    route=d['worker_execution_route'];route['probe_directory']=str(run/'scratch/worker-execution-proof');route['probe_helper']=probe_ref
    d['source_revision']=route['parent_revision']
    route.pop('proposed_probe_helper',None);route.pop('source_probe_helper',None)
    d['production_admitted']=False;d['publication_authorized']=False
    return d
def validate_bound_source(binding,plan,read=bound,dependencies=HERE):
    assert binding['schema']=='foundation-266-115161723-namespace-source-binding-v2'
    assert digest_ok(binding['source_sha256']) and re.fullmatch('[a-f0-9]{40}',binding['source_revision'])
    a=read(binding['acceptance']);b=read(a['build']);launch=read(a['launch']);candidate=read(binding['candidate'])
    n=runpy.run_path(str(dependencies/'namespace_plan.py'))
    expected=n['bind_source'](read(binding['base_plan']),binding['acceptance'],a,a['build'],b,launch,binding['candidate'],candidate,binding['source_sha256'],binding['source_revision'])
    assert plan==expected and plan['profile']['source']==binding['candidate']
    assert b['command_results'][-1]['stdout']==b['actual_source_validation_output']
    assert re.fullmatch('[a-f0-9]{32}',b['invocation_id']) and int(b['invocation_id'],16)>0
    closure=runpy.run_path(str(dependencies/'bind_closure.py'))
    refs,docs,contract=closure['load']();actual=closure['validate'](refs,docs,contract)
    assert sealed_source_metadata(candidate['closure_binding'],read)==actual
    prospect=sealed_source_metadata(candidate['source_inputs'],read)
    assert prospect['closure_binding']==candidate['closure_binding'] and prospect['checkpoint_chain']==candidate['checkpoint_chain']
    assert candidate['checkpoint_chain']==plan['profile']['checkpoint_chain']
    assert candidate['overlap']['positions']==21683 and candidate['overlap']['all_ten_checkpoint_fields_required'] is True
    assert candidate['cursor_policy']['normalize'] is candidate['cursor_policy']['historical_delta_may_be_applied'] is False
    return candidate
def validate_negative(drain,scope,result,source,negative_ref):
    assert negative_ref['path']==str(NEGATIVE/'verified-drain.json') and digest_ok(negative_ref['sha256'])
    assert drain['schema']=='foundation-266-115161723-workerless-namespace-drain-v2'
    assert drain['fixture_drained'] is drain['namespace_preflight_passed'] is drain['privileges_dropped'] is True
    assert drain['worker_started'] is drain['copied_worker_eof_qualified'] is drain['production_admitted'] is drain['publication_authorized'] is False
    assert drain['source_acceptance']==source['acceptance'] and drain['source_candidate']==source['candidate']
    assert drain['prior_failure']==scope['prior_failure']==source['prior_failure']==FAILURE
    assert scope['schema']=='foundation-266-115161723-workerless-namespace-v2' and scope['profile']['source']==source['candidate']
    assert scope['profile']['run_root']==str(ROOT) and scope['profile']['unit']==UNITS['workerless']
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
    report=binding['controls']['report'];match=re.fullmatch(r'/home/ubuntu/\.codex/diagnostics/horizon-foundation-seven-lane-v([0-9]+)/completion.json',report['path'])
    assert match and int(match[1])>=1002 and digest_ok(report['sha256'])
    c=runpy.run_path(str(dependencies/'control_pair.py'));refs,docs=c['load_pair']('future',RELEASE,FLEET,reader)
    timing=c['report'](report,'future',refs,docs,reader)
    return refs,docs,timing
def authenticate_controls(binding):
    refs,docs,timing=control_metadata(binding)
    common=V/'horizon212-91635541-private-verification-v1/dispatch-v2.py'
    r,_=reference(common);assert r['sha256']=='c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
    h=runpy.run_path(str(common));boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    def success(unit,iid,cursor):
        h['drained'](unit);assert h['clean_success'](unit,iid,boot)==cursor
    c=runpy.run_path(str(HERE/'control_pair.py'))
    result=c['authenticate']('future',RELEASE,FLEET,binding['controls']['report'],Path(binding['namespace_worktree']),success)
    assert result['timing']==timing and timing['start_unix_seconds']<=time.time()<timing['deadline_unix_seconds']-150
    return result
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
    source='tools/horizon257-source-profile/src/bin/epoch266_115161723_retained_source.rs'
    for revision in (binding['source_revision'],'origin/account-updates'):
        assert hashlib.sha256(subprocess.check_output(git+['show',revision+':'+source])).hexdigest()==binding['source_sha256']

SOURCE_MEMBERS={'fixture.py','namespace_inputs.py','mount_namespace.py','worker_exec_probe.py','guard_proof.py','permission_plan.py','namespace_plan.py','bind_closure.py','contract.json','control_pair.py','control-contract.json'}
DATA_MEMBERS={'base-plan.json','namespace-plan.json','source-binding.json','epoch-hashes.txt','actor-access-plan.json'}
def validate_seal(manifest,seal,kit,phase):
    assert manifest['schema']=='foundation-266-115161723-namespace-package-v2' and manifest['phase']==phase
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
    failure_metadata(binding)
    control_metadata(binding)
    d=phase_profile(plan,phase,reference(kit/'worker_exec_probe.py')[0])
    access=runpy.run_path(str(kit/'permission_plan.py'))['plan'](d,kit)
    assert bound(reference(kit/'actor-access-plan.json')[0])==access
    assert reference(kit/'epoch-hashes.txt')[0]==d['checkpoint_names']
    return binding,plan,d
