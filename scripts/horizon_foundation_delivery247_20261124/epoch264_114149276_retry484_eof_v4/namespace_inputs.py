"""Metadata policy for the independent noexec and guarded EOF qualifications.

Import is inert. Runtime callers explicitly choose identity, Git and PID1 checks.
No future source acceptance is synthesized by this module.
"""
import copy,hashlib,json,re,runpy,stat,subprocess,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
V=Path('/var/lib/jetstreamer')
NEGATIVE=V/'horizon264-114149276-retained-workerless-dec12-v3'
POSITIVE=V/'horizon264-114149276-retained-worker-eof-dec12-v4'
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v2-fixture-v3')
EOF_ROOT=Path(str(ROOT).replace('fixture-v3','fixture-v4')+'-worker-eof')
UNITS={'workerless':'horizon-qualify-264-114149276-retained-namespace-dec12-v3.service',
       'eof':'horizon-qualify-264-114149276-retained-worker-eof-dec12-v4.service'}
RELEASE=dict(path=str(V/'horizon266-115161723-controls-cpuquote-v1004-dec12-v2-native/native-roster-release.json'),sha256='97a3460776bbe4b171455acdea6c797fa50338f2e807eb07d8b34b7be4f0def3')
FLEET=dict(path=str(V/'horizon266-115161723-controls-cpuquote-v1004-dec12-v2-fleet/accepted-build.json'),sha256='d5e78610ff3025ce550a8474e9da1ae696855b9ee3e9a51ec26ef400567dee0f')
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
def validate_cli_layout(profile,directories):
    run=Path(profile['run_root'])
    assert profile['environment']['JETSTREAMER_PRIVATE_RUN_ROOT']==str(run/'state')
    assert profile['argv'][2]==str(run/'ledger')
    expected=[str(run),*[str(run/n) for n in ('ledger','state','scratch','output','observer')]]
    assert set(directories)==set(expected)
    for path in expected:
        meta=directories[path]
        assert meta['directory'] is True and meta['symlink'] is False
        assert meta['uid']==meta['gid']==1000 and meta['mode']==0o700
        assert meta['device']==directories[str(run)]['device']
    return directories

def cli_layout(profile):
    run=Path(profile['run_root']);out={}
    for path in [run,*[run/n for n in ('ledger','state','scratch','output','observer')]]:
        meta=path.lstat();assert path.resolve()==path
        out[str(path)]=dict(directory=stat.S_ISDIR(meta.st_mode),symlink=stat.S_ISLNK(meta.st_mode),uid=meta.st_uid,gid=meta.st_gid,mode=stat.S_IMODE(meta.st_mode),device=meta.st_dev,inode=meta.st_ino)
    return validate_cli_layout(profile,out)

def source_policy():return runpy.run_path(str(HERE/'source_policy.py'))
def validate_identity(expected,actual):
    assert all(type(expected[k]) is int and expected[k]==actual[k] for k in FIELDS)
    original=source_policy()['data']('original-plan.json',source_policy()['ORIGINAL_SHA'])
    matches=[r for r in original['read_only_source_bindings'] if r['path']==expected['path']]
    if matches:
        assert len(matches)==1
        assert {k:v for k,v in expected.items() if k!='destination'}=={k:v for k,v in matches[0].items() if k!='destination'}
    else:
        assert expected['path']==original['worker']['path'] and expected['sha256']==original['worker']['sha256']
        assert expected['kind']=='worker' and actual['uid']==actual['gid']==0 and actual['mode']==0o555 and actual['size']==6511712

def validate_mount(expected,actual,flags):validate_identity(expected,actual);assert FLAGS<=set(flags)
def phase_profile(plan,phase,probe_ref):
    assert phase==plan['phase'] and phase in UNITS
    assert plan['namespace_qualified'] is plan['copied_worker_eof_qualified'] is plan['production_admitted'] is plan['publication_authorized'] is False
    d=copy.deepcopy(plan['profile']);run=ROOT if phase=='workerless' else EOF_ROOT;kit=NEGATIVE if phase=='workerless' else POSITIVE
    assert d['run_root']==str(run) and d['unit']==UNITS[phase]
    assert d['checkpoint_names']['path']==str(kit/'epoch-hashes.txt')
    assert d['worker_execution_route']['probe_helper']==probe_ref
    assert len(d['readonly_bindings'])==7 and d['last_slot']==114149276
    assert [c['slot'] for c in d['checkpoint_chain']]==[114128536,114135306,114141852]
    assert d['argv'][6]=='--qualification-end-slot=114149276'
    return d

def validate_bound_source(binding,plan,read=bound,dependencies=HERE):
    assert binding['schema']=='foundation-264-114149276-namespace-source-binding-v1'
    failure=runpy.run_path(str(HERE/'failure_policy.py'))
    assert binding['prior_namespace_failure']==plan['prior_namespace_failure']==failure['FAILURE']
    failure['validate'](read(failure['FAILURE']))
    assert binding['prior_eof_failure']==plan['prior_eof_failure']==failure['EOF_FAILURE']
    assert binding['negative_fixture']==plan['negative_fixture']==failure['NEGATIVE']
    failure['validate_eof'](read(failure['EOF_FAILURE']))
    policy=source_policy();original=read(binding['original'])
    assert binding['original']==policy['data']('contract.json')['original']
    policy['validate_source'](original,read);policy['parent_metadata'](original,read)
    policy['validate_budget'](policy['data']('budget484.json'))
    failure=runpy.run_path(str(dependencies/'retry_policy.py'))
    assert plan['retry_after']==failure['resource_failure']()
    assert binding['acceptance']==original['source_acceptance'] and binding['candidate']==original['source']
    phase=plan['phase'];kit=NEGATIVE if phase=='workerless' else POSITIVE;run=ROOT if phase=='workerless' else EOF_ROOT
    expected=policy['profile'](original,plan['worker_identity'],phase,kit,run,plan['profile']['slot_ranges'],plan['profile']['worker_execution_route']['probe_helper'],read)
    assert plan['profile']==expected
    assert plan['inside_access']==runpy.run_path(str(HERE/'permission_plan.py'))['plan'](expected,kit)
    assert read(plan['profile']['slot_ranges'])==policy['manifest_for'](original,run,read)
    assert plan['production_assignment']==dict(producer_cpus=list(range(28,34)),guard_cpu=34,terminal_cpu=35,excluded_siblings=list(range(92,100)),tree_cap_bytes=484<<30,sampling_bytes=10<<30,receipt_bytes=128<<20,placement_home_bytes=530562678784,run_root=str(policy['PRODUCTION']),fresh_fit_required=True)
    return read(binding['candidate'])

def validate_negative(drain,scope,result,source,negative_ref):
    assert negative_ref['path']==str(NEGATIVE/'verified-drain.json') and digest_ok(negative_ref['sha256'])
    assert drain['schema']=='foundation-264-114149276-workerless-namespace-drain-v1'
    assert drain['fixture_drained'] is drain['namespace_preflight_passed'] is drain['privileges_dropped'] is True
    assert drain['worker_started'] is drain['copied_worker_eof_qualified'] is drain['production_admitted'] is drain['publication_authorized'] is False
    assert drain['source_acceptance']==source['acceptance'] and drain['source_candidate']==source['candidate']
    assert scope['schema']=='foundation-264-114149276-workerless-namespace-v1' and scope['profile']['source']==source['candidate']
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
    d=read(r);return validate_negative(d,read(d['fixture_scope']),read(d['stdout']),binding,r)
def control_metadata(binding,reader=bound,dependencies=HERE):
    assert binding['controls']['release']==RELEASE and binding['controls']['fleet']==FLEET
    report=binding['controls']['report'];match=re.fullmatch(r'/home/ubuntu/\.codex/diagnostics/horizon-foundation-seven-lane-v([0-9]+)/completion.json',report['path'])
    assert match and int(match[1])>=1007 and digest_ok(report['sha256'])
    release=reader(RELEASE);completion=reader(report)
    assert completion['controls']==dict(native=release['build'],fleet=FLEET) or (completion['controls']['native']==release['build'] and completion['controls']['fleet']==FLEET)
    assert release['build']['sha256']=='445efa307d51db9e05864331e1fe35ad1a83ba3231aa8dcc4aa8bb511d1062e5'
    from datetime import datetime
    q=runpy.run_path(str(dependencies/'qualified_release.py'))
    for kind,reference in [('native',release['build']),('fleet',FLEET)]:
        build=reader(reference)
        assert build['source_revision']==q['REVISION'] and build['tests_passed'] is True and build['publication_authorized'] is False
        q['checked_selectors'](kind,build)
    observer=reader(completion['observer']);fleet=reader(completion['fleet'])
    assert completion['observer']['path']==str(Path(report['path']).parent.parent/('horizon-resume-observer-20261120-v'+match[1]+'.json'))
    assert completion['fleet']['path']==str(Path(report['path']).with_name('fleet.json'))
    assert (fleet['observer_receipt'],fleet['observer_sha256'])==(completion['observer']['path'],completion['observer']['sha256'])
    assert fleet['sampled_at_utc']==observer['recorded_at_utc'] and (fleet['first_epoch'],fleet['last_epoch'])==(201,300)
    cadence=observer['cadence'];assert cadence['minimum_interval_seconds']==1800 and cadence['routine_minimum_interval_enforced'] is True
    before=datetime.fromisoformat(observer['recorded_at_utc'].replace('Z','+00:00')).timestamp()
    after=datetime.fromisoformat(cadence['next_routine_observation_not_before_utc'].replace('Z','+00:00')).timestamp()
    assert after-before==1800
    return report

def authenticate_controls(binding):
    from datetime import datetime
    report=control_metadata(binding)
    common=V/'horizon212-91635541-private-verification-v1/dispatch-v2.py'
    r,_=reference(common);assert r['sha256']=='c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
    h=runpy.run_path(str(common));q=runpy.run_path(str(HERE/'qualified_release.py'))
    def ref(p):
        p=Path(p);a=p.lstat();assert p.resolve()==p and stat.S_ISREG(a.st_mode) and a.st_uid==0 and not a.st_mode&0o222
        with p.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
        assert p.lstat()==a
        return dict(path=str(p),sha256=digest)
    def success(unit,iid,cursor,boot):
        h['drained'](unit);assert h['clean_success'](unit,iid,boot.replace('-',''))==cursor
    release=q['native'](RELEASE,bound,ref,success)
    q['current_sources'](Path(binding['namespace_worktree']),bound(release['build']))
    deadline=q['report'](report,RELEASE,bound,ref,success,lambda b:q['current_sources'](Path(binding['namespace_worktree']),b))
    end=datetime.fromisoformat(deadline.replace('Z','+00:00')).timestamp()
    assert end-1800<=time.time()<end-150
    return dict(release=RELEASE,fleet=FLEET,report=report,next_routine_not_before_utc=deadline)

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
    source='tools/horizon257-source-profile/src/bin/epoch264_114149276_retained_source.rs'
    candidate=bound(binding['candidate']);accepted=bound(binding['acceptance'])
    assert accepted['source_revision']==binding['source_revision']
    for revision in (binding['source_revision'],'origin/account-updates'):
        assert hashlib.sha256(subprocess.check_output(git+['show',revision+':'+source])).hexdigest()==binding['source_sha256']

SOURCE_MEMBERS={'fixture.py','namespace_inputs.py','mount_namespace.py','guard_proof.py','permission_plan.py','failure_policy.py','worker_exec_probe.py','source_policy.py','retry_policy.py','qualified_release.py','pair256.py','pair266.py','pair_cpu.py','fit.py','contract.json','original-plan.json','budget484.json','budget-basis.json'}
DATA_MEMBERS={'namespace-plan.json','source-binding.json','epoch-hashes.txt','slot-ranges.json'}
def validate_seal(manifest,seal,kit,phase):
    assert manifest['schema']=='foundation-264-114149276-namespace-package-v1' and manifest['phase']==phase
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
    control_metadata(binding)
    d=phase_profile(plan,phase,reference(kit/'worker_exec_probe.py')[0])
    assert reference(kit/'epoch-hashes.txt')[0]==d['checkpoint_names']
    return binding,plan,d
