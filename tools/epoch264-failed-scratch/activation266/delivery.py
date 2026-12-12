"""Pinned E266 CPU controls and E256/E266 lifecycle joins for E264 proof and checker."""
from datetime import datetime
from io import BytesIO
from pathlib import Path
import hashlib
import json
import re
import subprocess
import stat

if not __debug__:
    raise RuntimeError("E264 selection requires assertions")
V=Path('/var/lib/jetstreamer')
D=Path('/home/ubuntu/.codex/diagnostics')
BASE='3ff0969e0dac897765f4673e6d13fd9b2415e73a'
PREVIOUS='2aff9ff02acea8985b1e385402c757bffba634d4'
BUILD='89edde9223b8ed44ae03bbde8abeebc907d99fcf'
RESTORED='b47db3371b050db77234799b50048669f68208fb'
UNION='horizon266-115161723-controls-cpuquote-v1004-dec12-v2'
KIT={role:V/(UNION+'-'+role) for role in ('native','fleet')}
ACCEPTED={'native': '445efa307d51db9e05864331e1fe35ad1a83ba3231aa8dcc4aa8bb511d1062e5', 'fleet': 'd5e78610ff3025ce550a8474e9da1ae696855b9ee3e9a51ec26ef400567dee0f'}
INPUTS={'native': '9154d910688176a385e2d2efde97c62276d551047e93321cb065998eb4b306f9', 'fleet': '4ae35ae0c610f50b2a4c4e27f9b36b44733ee715ea66abd675c868e58495c591'}
DRAINS={'native': '5e074a6aac132446e3fe33929a4300deed997ffea7057178e00a1d5a49261462', 'fleet': 'ccded9e94655c3957f95980432fb402c8cf70efd23d2cddaa372c7028de2c82b'}
MAP_SHA={'native': '9851ac10a1a895570efc0597fd748cfe179e4c1eb3f91c14ff5c822fcf87af9e', 'fleet': 'b4c9017c6459c6717b6b4abce008c43da6d8e6336c11abcccb3ddf90ef5dd51a'}
COUNTS={'native': 311, 'fleet': 684}
SELECTORS={'native': [138, 'a46ef99cda1fba0196224f75d6b98969936107cd2e1875b8e412fccc0809a66e'], 'fleet': [53, 'a7ce50533f221ba7dfaae0142ddf0c1e81bdc5112712424a94415ce2805d0e3d']}
TURNOVER=dict(path=str(V/'horizon212-91677935-parent-build-dec12-v1/verified-drain.json'),
              sha256='fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784')
PACKET={'path': '/home/ubuntu/.jetstreamer-private/266-cpuquote-v1004-review-dec12/compiler-kits-89edde922/sealed-kits.json', 'sha256': '261ddbda866c0a7170848c72c4aee8df649b31a1216cbf3e35bd7fea578858b3'}
RELEASE={'path': '/var/lib/jetstreamer/horizon266-115161723-controls-cpuquote-v1004-dec12-v2-native/native-roster-release.json', 'sha256': '97a3460776bbe4b171455acdea6c797fa50338f2e807eb07d8b34b7be4f0def3'}
REGISTRY={'path': '/var/lib/jetstreamer/horizon266-115161723-controls-cpuquote-v1004-dec12-v2-fleet/native-registry-tests.json', 'sha256': 'e322117f1bdbee3d5da121cd1fb5ae3bdb3745e405eaca28c8b8f41a3327c3d7'}
REGISTRY_NAMES='80df55c0c48fd71df7aba286ecedf8dcef38cb9678c38ef0b77b0c828248af0f'
PRIOR_REGISTRY=dict(path=str(V/'horizon212-91677935-controls-retained-v998-dec12-v1-fleet/native-registry-tests.json'),
                    sha256='a64c3c450c953888225d8efed200b9dc4d677355feff148710ab556bb4a4d7f1')
COLLECTOR=dict(path=str(V/'horizon212-91677935-controls-retained-v998-dec12-v1-collector/accepted-build.json'),
               sha256='c81ebca59a25c94c5865e98e3cd6c28eccd5fed114627279306c97101c93c6b1')
BINDINGS={k:dict(path=str(KIT[k]/'accepted-build.json'),sha256=v) for k,v in ACCEPTED.items()}
MINIMUM=1007
SCHEMA='foundation-264-e266-cpu-controls-activation-v1'
BOOT='6d947943ee2d44eaa0b5bf86f46c9f1f'
REPLAY='horizon-qualify-256-singleton-v1.service'
UPLOADER='horizon-upload-256-current-reader-v1.service'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(obj):
    return sha(json.dumps(obj,sort_keys=True,separators=(',',':')).encode())


def valid_digest(value):
    assert isinstance(value,str) and re.fullmatch('[a-f0-9]{64}',value) and int(value,16)


def binding(ref,path):
    assert set(ref)=={'path','sha256'} and ref['path']==str(path)
    valid_digest(ref['sha256'])


def paths(packet,native,fleet,report):
    assert packet==PACKET and native==RELEASE and fleet==BINDINGS['fleet']
    binding(report,report['path'])
    p=Path(report['path'])
    match=re.fullmatch('horizon-foundation-seven-lane-v([1-9][0-9]*)',p.parent.name)
    assert p.parent.parent==D and p.name=='completion.json' and match and int(match[1])>=MINIMUM
    assert p==D/p.parent.name/'completion.json'
    return match[1]


def transcript(kind,b):
    tests=b['additional_exact_tests']
    assert [len(tests),digest(sorted(tests))]==SELECTORS[kind]
    for name,out in tests.items():
        lines=out.splitlines()
        assert lines.count('running 1 test')==lines.count('test '+name+' ... ok')==1,name
        results=[l for l in lines if l.startswith('test result:')]
        assert len(results)==1 and results[0].startswith('test result: ok. 1 passed; 0 failed; 0 ignored;'),name
    assert len(b['source_hashes'])==COUNTS[kind] and digest(b['source_hashes'])==MAP_SHA[kind]


def report_claim(report,bound,H):
    version=paths(PACKET,RELEASE,BINDINGS['fleet'],report)
    root=Path(report['path']).parent
    completion=bound(report)
    assert completion['controls']==BINDINGS
    binding(completion['configuration'],root/'reporting-config.json')
    binding(completion['observer'],D/f'horizon-resume-observer-20261120-v{version}.json')
    binding(completion['fleet'],root/'fleet.json')
    cfg=bound(completion['configuration'])
    assert {key:cfg[key+'_acceptance'] for key in KIT}==BINDINGS
    docs=H['checked'](cfg,bound)
    # The E256 uploader retains the authentic earlier admission; the report uses the current pair.
    assert docs['claim']['invocation_id']=='aa101df9e40c4467a671fe4e113de5f6'
    assert docs['claim']['unit']==UPLOADER
    fleet=bound(completion['fleet'])
    observer=bound(completion['observer'])
    assert fleet['observer_receipt']==completion['observer']['path'] and fleet['observer_sha256']==completion['observer']['sha256']
    assert fleet['sampled_at_utc']==observer['recorded_at_utc']
    cadence=observer['cadence']
    assert cadence['observation_reason']=='routine' and cadence['minimum_interval_seconds']==1800
    assert cadence['routine_minimum_interval_enforced'] is True
    stamp=lambda t:datetime.fromisoformat(t.replace('Z','+00:00')).timestamp()
    sample=stamp(fleet['sampled_at_utc'])
    assert stamp(cadence['next_routine_observation_not_before_utc'])==sample+1800
    assert docs['launch']['started_seconds']<=sample
    row=H['reconcile'](fleet,docs)
    assert type(row['live']) is bool
    assert row['live']==(docs['completion'] is None), 'a closed uploader requires its genuine Rust completion'
    if docs['completion']:
        assert ';b='+BOOT+';' in docs['completion']['pid1_success']
    return dict(claim=cfg['delivery256']['claim'],launch=docs['claim']['evidence'][1],
                admission=docs['claim']['evidence'][0],unit=UPLOADER,iid=docs['claim']['invocation_id'],
                pid=docs['launch']['owner']['MainPID'],process_start_ticks=docs['launch']['process_start_ticks'],
                live=row['live'],configuration=completion['configuration'],sampled_seconds=sample,
                completion=cfg['delivery256'].get('completion'),replay266=report266(report,completion,cfg,fleet,bound,H))


def claim_shape(c):
    for name,leaf in [('claim','pipeline-claim'),('launch','launch'),('admission','admission')]:
        binding(c[name],V/'horizon256-current-reader-delivery-v1'/(leaf+'.json'))
    assert c['unit']==UPLOADER and re.fullmatch('[0-9a-f]{32}',c['iid']) and int(c['iid'],16)
    assert c['pid'].isdecimal() and int(c['pid'])>1 and type(c['process_start_ticks']) is int and c['process_start_ticks']>0
    assert type(c['live']) is bool and c['live']==(c['completion'] is None)
    if not c['live']:
        binding(c['completion'],V/'horizon256-current-reader-delivery-v1/completion.json')


def same_delivery(prior,current):
    for packet in (prior,current):
        claim_shape(packet)
    for key in ('claim','launch','admission','unit','iid','pid','process_start_ticks'):
        assert prior[key]==current[key],key
    assert prior['sampled_seconds']<=current['sampled_seconds']
    if not prior['live']:
        assert prior['completion']==current['completion']


def bind_census(census,selection,fit):
    claim=selection['delivery256']
    claim_shape(claim)
    assert census['schema']=='foundation-active-capacity-census-v1' and census['completion']==selection['report']
    assert selection['release']==RELEASE and selection['build']==BINDINGS['native']
    assert selection['fleet_acceptance']==BINDINGS['fleet'] and selection['compiled_source_count']==714
    assert fit['cpus']==[4,5] and fit['siblings']==[68,69] and fit['registered_controller_227'] is None
    assert fit['owners']==sorted(census['owners']) and REPLAY not in census['owners']
    assert REPLAY not in fit['auxiliary']
    if claim['live']:
        row=census['owners'][UPLOADER]
        unit=row['systemd']
        assert unit['Id']==UPLOADER and unit['InvocationID']==claim['iid'] and unit['MainPID']==claim['pid']
        assert row['process_start_ticks']==claim['process_start_ticks']
        assert unit['ActiveState']=='active' and unit['SubState']=='running'
        assert unit['AllowedCPUs']=='48-51' and unit['MemoryMax']==str(32<<30) and unit['MemorySwapMax']=='0'
        assert unit['ControlGroup']=='/system.slice/'+UPLOADER
        if UPLOADER in fit['auxiliary']:
            assert fit['auxiliary'][UPLOADER]['InvocationID']==claim['iid']
    else:
        assert UPLOADER not in census['owners'] and UPLOADER not in fit['auxiliary']


def activation(report,claim,H):
    paths(PACKET,RELEASE,BINDINGS['fleet'],report)
    claim_shape(claim)
    claim266_shape(claim['replay266'])
    binding(claim['configuration'],Path(report['path']).parent/'reporting-config.json')
    assert type(claim['sampled_seconds']) in (float,int) and 0 < claim['sampled_seconds'] < 2**40
    assert set(claim)=={'claim','launch','admission','unit','iid','pid','process_start_ticks',
                        'live','configuration','sampled_seconds','completion','replay266'}
    return dict(schema=SCHEMA,union=UNION,revision=BUILD,reviewed_revision=RESTORED,release=RELEASE,
                acceptances=ACCEPTED,inputs=INPUTS,drains=DRAINS,selectors=SELECTORS,
                registry=REGISTRY,registry_selectors=REGISTRY_NAMES,source_counts=COUNTS,source_maps=MAP_SHA,
                packet=PACKET,minimum_report_version=MINIMUM,complete_actual_builds=True,
                publication_authorized=False,accepted_report=report,delivery256=claim,
                source_equivalence=equivalence(H))


def validate(row,H):
    expected=activation(row['accepted_report'],row['delivery256'],H)
    assert digest(row)==digest(expected)


def authenticate(C,H,Q,success,release_ref,report_ref,tip):
    """Used only by root during preparation or a new admission."""
    import time
    paths(PACKET,release_ref,BINDINGS['fleet'],report_ref)
    bound,ref=C['bound'],C['ref']
    prior,actual,_=complete_controls(bound,H)
    previous_chain(C,prior,success)
    assert Q['REVISION']==BUILD and Q['RELEASE']==RELEASE
    release=Q['native'](release_ref,bound,ref,success)
    deadline=Q['report'](report_ref,release_ref,bound,ref,success)
    verified=sources(C['PUBLISHED'],tip,H,prior,actual)
    assert verified==equivalence(H)
    claim=report_claim(report_ref,bound,H)
    result=activation(report_ref,claim,H)
    end=datetime.fromisoformat(deadline.replace('Z','+00:00')).timestamp()
    assert claim['sampled_seconds']<=time.time()<end==claim['sampled_seconds']+1800
    assert tip==C['tip']()
    selected=dict(release=RELEASE,artifact=release['roster'],build=BINDINGS['native'],
                  drain=ref(KIT['native']/'verified-drain.json'),report=report_ref,deadline=end,
                  shared_revision=tip,fleet_acceptance=BINDINGS['fleet'],compiled_source_count=714,
                  delivery256=claim,source_equivalence=verified)
    return result,selected


def historical(bound,H,selection,manifest):
    """Rebind a historical admission without inferring any current owner."""
    first=manifest['controls_activation']
    validate(first,H)
    assert manifest['native_release']==first['release']
    assert first['delivery256']==report_claim(first['accepted_report'],bound,H)
    claim=report_claim(selection['report'],bound,H)
    same_delivery(first['delivery256'],claim)
    assert selection['delivery256']==claim
    assert selection['release']==RELEASE and selection['build']==BINDINGS['native']
    assert selection['fleet_acceptance']==BINDINGS['fleet']
    assert selection['compiled_source_count']==714 and selection['source_equivalence']==equivalence(H)
    assert selection['drain']==dict(path=str(KIT['native']/'verified-drain.json'),sha256=DRAINS['native'])
    assert selection['artifact']==bound(RELEASE)['roster']
    assert selection['deadline']==claim['sampled_seconds']+1800
    H['digest'](selection['shared_revision'],40)


def placement(C,success,release_ref,report_ref):
    import runpy
    helpers=lambda n:runpy.run_path(str(C['KIT']/n))
    H,Q=helpers('claim.py'),helpers('qualified_release.py')
    _,selection=authenticate(C,H,Q,success,release_ref,report_ref,C['tip']())
    historical(C['bound'],H,selection,C['config']())
    return selection


def fresh(C,census,selection,fit):
    import time
    bind_census(census,selection,fit)
    assert 0<=time.time()-census['recorded_unix_seconds']<90
    assert C['ref'](selection['report']['path'])==selection['report']
    assert selection['delivery256']['sampled_seconds']<=census['recorded_unix_seconds']
    assert set(fit['guards'])=={entry['unit'] for entry in census['periodic_guards'].values()}
    assert fit['ram_bytes']==2<<30 and fit['persistent_bytes']==512<<20
    assert min(fit['margins'].values())>=0


MODULES={'pair256.py': ('scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_delivery_transition/delivery_pair.py', '3b2c53713f0f9ea7fe310e1e770109b2b9c0a52f894ba2a91dbf93ddf7341553'), 'pair266.py': ('scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_to_266/controls266.py', '0ce393b83c18dab69f730133db36da884a9a20f2d0ac2947eee95c3502d02723'), 'pair_cpu.py': ('scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_to_266_cpu/cpu266.py', 'f9cf790ffa189ab74b94d7e4ea92ff37f67a254ee65852374b062335997b2d45')}

def draft_plan(ref,kind):
    """Hash-pinned root-owned draft; the immutable seal independently binds it."""
    p=Path(PACKET['path']).parent/kind/'deployment-plan.json'
    binding(ref,p)
    before=p.lstat()
    assert p.resolve(strict=True)==p and before.st_uid==0 and before.st_nlink==1
    assert stat.S_ISREG(before.st_mode) and 0<before.st_size<4<<20 and not before.st_mode&0o022
    raw=p.read_bytes();after=p.lstat()
    stamp=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    assert stamp(before)==stamp(after) and sha(raw)==ref['sha256']
    return json.loads(raw)


# Override only the current control/report join. Historical proof/scanning is unchanged.
def modules(bound=None):
    import runpy
    from types import SimpleNamespace
    here=Path(__file__).resolve().parent
    result=[]
    for name,(source,expected) in MODULES.items():
        path=here/name if (here/name).is_file() else here.parents[2]/source
        raw=path.read_bytes();assert sha(raw)==expected,name
        env=runpy.run_path(str(path))
        if name=='pair256.py' and bound is not None:
            env['bound'].__globals__['bound']=bound;env['bound']=bound
        result.append(SimpleNamespace(**env))
    return result


def complete_controls(bound,H):
    Q,N,X=modules(bound)
    refs=X.arguments(ACCEPTED['native'],ACCEPTED['fleet'],RELEASE['sha256'])
    tip=Q.git('rev-parse','origin/account-updates').decode().strip()
    proof=X.controls(Q,N,tip,refs)
    assert proof['cpu_correction']['restored_inputs']==836 and len(proof['ledger'])==9
    packet=bound(PACKET)
    assert packet['schema']=='foundation266-cpuquote-sealed-compiler-kits-v2' and not packet['compiler_started']
    assert packet['review']['build_revision']==BUILD and set(packet['roles'])=={'native','fleet'}
    actual={role:bound(BINDINGS[role]) for role in KIT}
    for kind,b in actual.items():
        transcript(kind,b);row=packet['roles'][kind]
        assert row['kit']==str(KIT[kind]) and row['unit']=='qa-foundation-'+KIT[kind].name.removeprefix('horizon')+'.service'
        assert row['maximum_seconds']==(180 if kind=='native' else 240)
        seal=bound(row['seal']);plan=draft_plan(row['plan'],kind)
        assert seal['destination']==row['kit']==plan['destination'] and seal['plan_sha256']==row['plan']['sha256']
        assert {m['name']:m['sha256'] for m in seal['members']}=={m['name']:m['sha256'] for m in plan['members']}
        assert b['inputs']==dict(path=str(KIT[kind]/'sources.json'),sha256=INPUTS[kind])
        assert proof['ledger'][kind]['drain']==dict(path=str(KIT[kind]/'verified-drain.json'),sha256=DRAINS[kind])
    return proof,actual,bound(REGISTRY)


def sources(tree,tip,H,prior,active):
    Q,N,X=modules()
    assert X.source(Q,N,tip)==prior['cpu_correction']
    Q.git('merge-base','--is-ancestor',BASE,tip)
    assert all(active[k]==Q.bound(BINDINGS[k]) for k in KIT)
    return equivalence(H)


def equivalence(H):
    return dict(source_revision=BUILD,restored=RESTORED,prior_inputs=836,compiled_inputs=714,
                native_inputs=311,fleet_inputs=684,canonical_changes={
                 'tools/singleton211-launch/src/native262/foundation_roster.rs':'tools/singleton211-launch/src/native262/foundation_roster_cpuquote266_115161723_v2.rs',
                 'tools/singleton211-launch/src/native262/foundation_roster/disk230.rs':'tools/singleton211-launch/src/native262/foundation_roster/disk230_cpuquote266_115161723_v2.rs'},
                nine_distinct_histories_required=True)


def previous_chain(C,prior,success):
    assert len(prior['ledger'])==9
    for row in prior['ledger'].values():
        b=C['bound'](row['accepted']);d=C['bound'](row['drain']);a=C['bound'](C['bound'](b['launch'])['admission'])
        assert d['invocation_id']==b['invocation_id']==row['owner'] and d['physically_drained']
        assert C['ref'](b['artifact']['path'])==b['artifact']==row['artifact']
        assert d['pid1_success']==b['pid1_success']
        success(a['unit'],b['invocation_id'],b['pid1_success'],BOOT)


REG266=dict(path=str(V/'horizon266-115161723-retained-disk-dec12-v1/cadence-registration.json'),sha256='1dc92be5f33265239b44b82cdcb34685a6cb77aa33f3ed5dda9616969cf054dc')
PRODUCER266='horizon-qualify-266-115161723-retained-disk-v1.service'
WATCHER266='epoch266-115161723-retained-disk-terminal-v1.service'
GUARD266='horizon-266-115161723-retained-disk-protective-v1.service'
VERIFY266='horizon266-115161723-retained-private-verification-v1'
VERIFIERS266=('foundation-266-115161723-retained-verification-dispatch-v1.service','qa-foundation-266-115161723-retained-private-verification-v1.service','foundation-266-115161723-retained-verification-collect-v1.service')


def report266(report,completion,cfg,fleet,bound,H):
    assert cfg['live_diagnostics']['266']==REG266
    assert cfg['verification_states']['266']==str(V/VERIFY266)
    claim=bound(REG266);H['cpu_claim'](claim)
    assert claim['invocation_id']=='959a191fbefc4e09a9f068b90aeeb84a'
    release=bound(claim['dispatch_release'])
    assert release['native_builds']['roster']==BINDINGS['native'] and release['native_builds']['fleet']==BINDINGS['fleet']
    assert claim['private_verification_installed']==release['retained_verification']['scope']
    aliases={PRODUCER266,WATCHER266,GUARD266,*VERIFIERS266}
    rows=[r for r in fleet['diagnostics'] if r['epoch']==266]
    assert len(rows)==1;row=rows[0]
    assert row['launch_receipt']==REG266['path'] and row['launch_receipt_sha256']==REG266['sha256'] and row['launch_invocation_id']==claim['invocation_id']
    assert type(row['live']) is bool and row['unit']['Id']==PRODUCER266
    common=dict(registration=REG266,invocation_id=claim['invocation_id'],pid=str(claim['main_pid']),process_start_ticks=claim['process_start_ticks'],dispatch_release=claim['dispatch_release'],scope=claim['private_verification_installed'])
    if row['live']:
        assert row['unit']['InvocationID']==claim['invocation_id'] and row['unit']['MainPID']==str(claim['main_pid']) and row['unit']['ActiveState']=='active'
        return dict(common,state='replay',terminal=None,completion=None,verification_owners={})
    evidence=cfg['evidence_additions']['266']
    def one(path):
        found={r['sha256']:r for r in evidence if r['path']==str(path)}
        assert len(found)==1,str(path);return next(iter(found.values()))
    terminal=one(Path(REG266['path']).with_name('terminal.json'));t=bound(terminal)
    assert t['launch']==REG266 and t['invocation_id']==claim['invocation_id'] and t['last_slot']==115161723 and t['state']=='checkpoint-verified'
    assert t['producer_drained'] is t['guard_drained'] is True and t['publication_authorized'] is False
    assert t['schema']=='foundation-epoch266-115161723-retained-disk-terminal-v1' and t['epoch']==266 and t['unit']==PRODUCER266
    assert t['failure'] is None and t['recorded_positions']==27990 and t['boot_id']==BOOT
    assert t['producer']['InvocationID']==claim['invocation_id'] and t['producer']['Result']=='success' and t['producer']['ExecMainStatus']=='0'
    for key,name in [('producer',PRODUCER266),('guard',GUARD266)]:
        unit=t[key];assert unit['Id']==name and unit['ActiveState'] in ('inactive','failed') and unit['MainPID']==unit['ControlPID']=='0' and unit['ControlGroup']==unit['Job']==''
    timer=t['timer'];assert timer['Id']==GUARD266.removesuffix('.service')+'.timer' and timer['ActiveState']=='inactive' and timer['InvocationID']==timer['Job']==''
    binding(t['pid1_exit'],Path(REG266['path']).parent/'exit/pid1-exit.json')
    exited=bound(t['pid1_exit'])
    assert exited['launch']==REG266 and exited['producer_invocation']==claim['invocation_id'] and exited['boot_id']==BOOT and exited['properties']==t['producer']

    current={name:row['InvocationID'] for name,row in fleet['unit_census'].items() if name in VERIFIERS266 and row['ActiveState']=='active'}
    for name in {PRODUCER266}|({WATCHER266,GUARD266}&fleet['unit_census'].keys()):
        unit=fleet['unit_census'][name];assert unit['ActiveState'] in ('inactive','failed') and unit['MainPID']=='0' and unit['ControlGroup']==''
    if current:
        assert all(re.fullmatch('[a-f0-9]{32}',iid) and int(iid,16) for iid in current.values())
        return dict(common,state='verification',terminal=terminal,completion=None,verification_owners=current)
    dr=one(V/VERIFY266/'verified-drain.json');drain=bound(dr);done=bound(drain['completion'])
    assert done['terminal']==terminal and done['producer_invocation']==claim['invocation_id']
    assert done['full_poh_verified'] is done['strict_overlap_verified'] is True
    assert (done['positions'],done['blocks'],done['skipped_slots'])==(27990,22400,5590)
    assert drain['publication_authorized'] is done['publication_authorized'] is False
    assert done['schema']=='foundation-epoch266-115161723-independent-private-full-and-overlap-v1' and done['overlap_positions']==21683
    binding(drain['completion'],V/VERIFY266/'completion.json')
    assert drain['verifier_invocation']==done['verifier_invocation'] and drain['launch']==done['launch']
    assert drain['guarded_producer_closed'] is True and ';b='+BOOT+';' in drain['pid1_success_cursor']
    binding(done['full_poh'],V/VERIFY266/'poh-completion.json')
    binding(done['strict_overlap'],V/VERIFY266/'strict-overlap.json')
    poh=bound(done['full_poh']);overlap=bound(done['strict_overlap'])
    assert poh['schema']=='foundation-epoch266-115161723-independent-private-poh-v1'
    for key in ('launch','terminal','verifier_invocation','producer_invocation','reader','archive','manifest','stdout','stderr','positions','blocks','skipped_slots','full_poh_verified','publication_authorized'):
        assert key in done and done[key]==poh[key]
    assert overlap['schema']=='foundation-epoch266-115161723-strict-retained-overlap-v1'
    assert overlap['successor']==terminal and overlap['successor_full_poh']==done['full_poh'] and overlap['successor_invocation']==claim['invocation_id']
    assert overlap['strict_overlap_accepted'] is True and overlap['publication_authorized'] is False
    assert (overlap['positions'],overlap['blocks'],overlap['skipped_slots'])==(21683,17200,4483)
    for name in VERIFIERS266:
        unit=fleet['unit_census'][name]
        assert unit['ActiveState'] in ('inactive','failed') and unit['MainPID']=='0' and unit['ControlGroup']==''
    return dict(common,state='closed',terminal=terminal,completion=dr,verification_owners={})


_original_same_delivery=same_delivery
_original_bind_census=bind_census

def same_delivery(prior,current):
    _original_same_delivery(prior,current)
    a,b=prior['replay266'],current['replay266']
    claim266_shape(a);claim266_shape(b)
    for k in ('registration','invocation_id','pid','process_start_ticks','dispatch_release','scope'):assert a[k]==b[k],k
    order={'replay':0,'verification':1,'closed':2};assert order[a['state']]<=order[b['state']]
    if a['terminal'] is not None:assert a['terminal']==b['terminal']
    if a['completion'] is not None:assert a['completion']==b['completion']


def bind_census(census,selection,fit):
    _original_bind_census(census,selection,fit)
    claim=selection['delivery256']['replay266'];claim266_shape(claim)
    owners=census['owners'];active=claim['state']=='replay'
    assert (PRODUCER266 in owners)==(WATCHER266 in owners)==active
    guard=census['periodic_guards'].get('266');reg=census.get('active_hourly_266_registration')
    assert (guard is not None)==(reg is not None)==active
    assert sum(g['unit']==GUARD266 for g in census['periodic_guards'].values())==int(active)
    if active:
        assert reg==claim['registration'] and not set(owners)&set(VERIFIERS266)
        assert guard['unit']==GUARD266 and guard['maximum_root_physical_bytes']==160<<30
        assert guard['timer']==GUARD266.removesuffix('.service')+'.timer'
        for unit,cpus,ram in [(PRODUCER266,'56-61',192<<30),(WATCHER266,'63',2<<30)]:
            row=owners[unit];system=row['systemd'];assert system['Id']==unit and system['AllowedCPUs']==cpus and system['MemoryMax']==str(ram) and system['MemorySwapMax']=='0'
            assert system['ActiveState']=='active' and system['ControlGroup']=='/system.slice/'+unit
            if unit==PRODUCER266:
                assert system['InvocationID']==claim['invocation_id'] and system['MainPID']==claim['pid'] and row['process_start_ticks']==claim['process_start_ticks']
                for k in ('Id','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup','InvocationID','MainPID'):assert guard['producer'][k]==system[k]
    else:
        actual={name:owners[name]['systemd']['InvocationID'] for name in VERIFIERS266 if name in owners}
        assert actual==claim['verification_owners']
    assert not set(fit['auxiliary'])&{PRODUCER266,WATCHER266,*VERIFIERS266}
    cap=census['capacity'];assert cap['fits'] and cap['protected_226_suffix_state']=='verified-closed'
    assert cap['candidate_total_memory_bytes']==cap['candidate_disk_bytes']==0
    reserve=cap['combined_host_and_periodic_memory_reserve_bytes'];hard=growth=reserve
    for name,row in owners.items():
        system=row['systemd'];maximum=int(system['MemoryMax']);used=row['memory_current_bytes']
        assert system['Id']==name and system['MemorySwapMax']=='0' and 0<=used<=maximum
        hard+=maximum;growth+=maximum-used
    assert hard==cap['required_hard_memory_bytes'] and growth==cap['required_remaining_memory_bytes']
    extra=fit['held_and_auxiliary_ram_bytes']
    assert extra==sum(r['application_ram_bytes'] for n,r in fit['held_mounts'].items() if not r['active'] or n not in fit['owners'])
    assert fit['margins']['hard_ram']==cap['host_total_memory_bytes']-hard-(2<<30)-extra
    assert 0<=fit['margins']['available_ram']<=cap['available_memory_bytes']-growth-(2<<30)-extra
    assert 0<=fit['margins']['disk']<=cap['available_disk_bytes']-cap['required_disk_bytes']-(512<<20)


def claim266_shape(c):
    assert set(c)=={'registration','invocation_id','pid','process_start_ticks','dispatch_release','scope','state','terminal','completion','verification_owners'}
    assert c['registration']==REG266 and c['invocation_id']=='959a191fbefc4e09a9f068b90aeeb84a'
    assert isinstance(c['pid'],str) and c['pid'].isdecimal() and int(c['pid'])>1
    assert type(c['process_start_ticks']) is int and c['process_start_ticks']>0
    for key in ('dispatch_release','scope'):binding(c[key],c[key]['path'])
    assert c['state'] in ('replay','verification','closed')
    assert (c['terminal'] is None)==(c['state']=='replay')
    assert (c['completion'] is not None)==(c['state']=='closed')
    assert bool(c['verification_owners'])==(c['state']=='verification')
    assert set(c['verification_owners'])<=set(VERIFIERS266)
    for iid in c['verification_owners'].values():assert re.fullmatch('[a-f0-9]{32}',iid) and int(iid,16)
    if c['terminal'] is not None:binding(c['terminal'],Path(REG266['path']).with_name('terminal.json'))
    if c['completion'] is not None:binding(c['completion'],V/VERIFY266/'verified-drain.json')
