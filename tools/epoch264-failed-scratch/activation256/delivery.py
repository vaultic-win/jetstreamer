"""Pinned E256 build, report and owner joins shared by E264 proof and checker."""
from datetime import datetime
from io import BytesIO
from pathlib import Path
import hashlib
import json
import re
import subprocess

if not __debug__:
    raise RuntimeError("E264 selection requires assertions")
V=Path('/var/lib/jetstreamer')
D=Path('/home/ubuntu/.codex/diagnostics')
BASE='c00f4e7e9705cbda678fd9ec2130ee17ff33c16f'
PREVIOUS='34e5dca041e304b1cd86156b13f59461df7dcf13'
BUILD='942e723942b96ee09881835a1b1b261c1e42f555'
RESTORED='b5fd56094b681c47890fe541ced0861fbdd6b151'
UNION='horizon256-delivery-controls-v1002-dec12-v1'
KIT={role:V/(UNION+'-'+role) for role in ('native','fleet')}
ACCEPTED={'native':'c23e57028e8d4d24a57baf703de121d5c36d0ae17a9067fdacc95ef8bb7e9acf',
          'fleet':'08df3cb85bd248481b386fe61b623dc0ffca91cb7fda0bc054ad28cfe044554a'}
INPUTS={'native':'46e98178c9cc8cdf1e170bcf70465efd914a8231189835f47c2ea2e286bcc986',
        'fleet':'fe2bab9a889604ef91a57308f8c5e13bf1a771fd92e00ec23ea4c164a36a4fd4'}
DRAINS={'native':'5d93379d55b1169e51462bad6ba98daea02c553ecb2beb293adc991970bba3dc',
        'fleet':'7d89a008101fc469f7e58a74e98dfb80efaa681fd85b3ef55a9c09961b4aac4e'}
MAP_SHA={'native':'8539739cbbd02cb44cdf3207e09a51308123dc1d1b50e3a5ca18476895c7c9e2',
         'fleet':'ea8cd728842c3e3c533501eff834eb928b618936119d2df7cb6e8eea890d4973'}
COUNTS={'native':307,'fleet':680}
SELECTORS={'native':[127,'c2b16b5647bc27d09a548d01f4e74466d4ca237a0d87c0faf3fc50031a32c29a'],
           'fleet':[51,'4fb924745e02c374bcf3e85ad81422b93b6a9b340261f776e2b3a338a35e8573']}
TURNOVER=dict(path=str(V/'horizon212-91677935-parent-build-dec12-v1/verified-drain.json'),
              sha256='fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784')
PACKET=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/256-delivery-controls-v1002-dec12-v1/sealed-kits.json',
            sha256='6d17a7f7b3627cd749c9e194525ea9364497af1a80d9639266133ecc0b4e35e0')
RELEASE=dict(path=str(KIT['native']/'native-roster-release.json'),sha256='c0e732ddf5974c647971e51495a3a5c08973fb8bd8d1f3387e42a1ab96ec0634')
REGISTRY=dict(path=str(KIT['fleet']/'native-registry-tests.json'),sha256='27ca7a29131cc84b1607d11d11ddf848768011629822cafaba9b6e7673fd5603')
REGISTRY_NAMES='47ea4fd1410458b5523304a89521878521f263d9097719adb1944710b526964e'
PRIOR_REGISTRY=dict(path=str(V/'horizon212-91677935-controls-retained-v998-dec12-v1-fleet/native-registry-tests.json'),
                    sha256='a64c3c450c953888225d8efed200b9dc4d677355feff148710ab556bb4a4d7f1')
COLLECTOR=dict(path=str(V/'horizon212-91677935-controls-retained-v998-dec12-v1-collector/accepted-build.json'),
               sha256='c81ebca59a25c94c5865e98e3cd6c28eccd5fed114627279306c97101c93c6b1')
BINDINGS={k:dict(path=str(KIT[k]/'accepted-build.json'),sha256=v) for k,v in ACCEPTED.items()}
MINIMUM=1003
SCHEMA='foundation-264-e256-delivery-controls-activation-v1'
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


def packet_rows(rows,H):
    assert set(rows)==set(KIT)
    for k,item in rows.items():
        assert item['source_revision']==BUILD and item['published_revision']==RESTORED
        assert item['kit']==str(KIT[k]) and item['sealed'] is True
        assert item['unit']=='qa-foundation-'+KIT[k].name.removeprefix('horizon')+'.service'
        assert item['maximum_seconds']==(180 if k=='native' else 240)
        assert item['donor_acceptance']==H['pin'](V/(H['OLD']+k)/'accepted-build.json',H['PRIOR'][k])
        names=H['NEW_TESTS'] if k=='native' else set()
        assert len(item['additional_tests'])==len(names)
        assert {x['name'] for x in item['additional_tests']}==names
        assert all(x['ignored'] is False for x in item['additional_tests'])
        binding(item['seal'],KIT[k]/'deployment-seal-receipt.json')
        binding(item['plan'],Path(PACKET['path']).parent/k/'deployment-plan.json')


def complete_controls(bound,H):
    """Named metadata only. PID1, artifact bytes and current source are additional gates."""
    packet=bound(PACKET)
    packet_rows(packet,H)
    cfg={k+'_acceptance':r for k,r in BINDINGS.items()}
    H['check_pair'](cfg,bound)
    old,active={},{}
    for kind,row in packet.items():
        directory=KIT[kind]
        prior=bound(row['donor_acceptance'])
        assert prior['source_revision']==PREVIOUS
        old[kind]=prior
        seal=bound(row['seal'])
        assert seal['destination']==row['kit'] and seal['plan_sha256']==row['plan']['sha256']
        assert seal['sealer_sha256']=='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
        assert all(seal[k] is False for k in ('publication_authorized','replay_launch_authorized','r2_mutations','remote_mutations'))
        b=active[kind]=bound(BINDINGS[kind])
        transcript(kind,b)
        assert b['source_revision']==BUILD and b['publication_authorized'] is False and b['tests_passed'] is True
        assert b['inputs']==dict(path=str(directory/'sources.json'),sha256=INPUTS[kind])
        sources=bound(b['inputs'])
        assert sources['source_revision']==BUILD and all(sources['sources'][k]==v for k,v in b['source_hashes'].items())
        binding(b['launch'],directory/'launch.json')
        binding(b['admission'],directory/'admission.json')
        binding(b['native_build'],directory/'output/build.json')
        binary='horizon-native262-foundation-roster' if kind=='native' else 'jetstreamer-r2'
        binding(b['artifact'],directory/'output'/binary)
        launch,admission,result=map(bound,(b['launch'],b['admission'],b['native_build']))
        drain=bound(dict(path=str(directory/'verified-drain.json'),sha256=DRAINS[kind]))
        assert all(b[k]==v for k,v in result.items())
        assert b['admission']==launch['admission']==result['admission']
        assert admission['unit']==row['unit']==drain['unit']
        assert admission['source']==b['inputs'] and admission['publication_authorized'] is False
        assert b['launch']==drain['launch'] and b['native_build']==drain['build']
        assert launch['owner']['ControlGroup']=='/system.slice/'+row['unit'] and int(launch['owner']['MainPID'])>1
        assert H['digest'](b['invocation_id'],32)==launch['owner']['InvocationID']==drain['invocation_id']==result['invocation_id']
        assert b['pid1_success'] and b['pid1_success']==drain['pid1_success']
        assert drain['physically_drained'] is True and drain['publication_authorized'] is False
    old['collector']=bound(COLLECTOR)
    assert old['collector']['source_revision']==PREVIOUS and old['collector']['pid1_success']
    assert old['collector']['tests_passed'] is True and old['collector']['publication_authorized'] is False
    r=bound(RELEASE)
    assert r['schema']=='foundation-private-verification-roster-release-v1' and r['source_revision']==BUILD
    assert r['producer_admitted'] is r['publication_authorized'] is False
    assert r['build']==BINDINGS['native'] and r['roster']==active['native']['artifact']
    registry=bound(REGISTRY)
    assert active['fleet']['native_registry_test_prerequisite']==REGISTRY
    assert registry['native_acceptance']==r['build'] and registry['native_release']==RELEASE
    assert registry['native_launch']==active['native']['launch']
    assert registry['native_source_revision']==registry['source_revision']==BUILD
    assert registry['compiled_input_count']==307 and registry['fleet_test_execution_claimed'] is False
    names=registry['selectors']
    assert len(names)==len(set(names))==88 and digest(sorted(names))==REGISTRY_NAMES
    assert set(names)==set(bound(PRIOR_REGISTRY)['selectors'])|H['NEW_TESTS']
    assert set(names)<=set(active['native']['additional_exact_tests'])
    return old,active,registry


def sources(tree,tip,H,old,active):
    """Verify the E229 method's older 823 files plus the exact E256 literal relocation."""
    assert tree.is_absolute() and tree.resolve()==tree
    argv=['git','--no-replace-objects','-c','safe.directory='+str(tree),'-C',str(tree)]
    def command(*args,stdin=None):
        return subprocess.check_output([*argv,*args],input=stdin,timeout=120)
    def blobs(rev,expected):
        data=''.join(rev+':'+name+'\n' for name in sorted(expected)).encode()
        stream=BytesIO(command('cat-file','--batch',stdin=data))
        for name in sorted(expected):
            oid,kind,size=stream.readline().split()
            assert kind==b'blob' and sha(stream.read(int(size)))==expected[name],name
            assert stream.read(1)==b'\n'
        assert stream.read()==b''
    def union(group):
        values={}
        for row in group.values():
            for name,value in row['source_hashes'].items():
                assert '..' not in Path(name).parts and not Path(name).is_absolute() and '\n' not in name
                assert values.setdefault(name,value)==value
        return values
    H['digest'](tip,40)
    for parent,child in ((PREVIOUS,BUILD),(BUILD,RESTORED),(RESTORED,BASE),(BASE,tip)):
        command('merge-base','--is-ancestor',parent,child)
    prior,current=union(old),union(active)
    assert (len(prior),len(current))==(823,710)
    root,copy,actor=H['MODULE'],H['COPY'],H['ADDED']
    assert prior[root]==H['ORIGINAL'] and current[root]==H['PRIVATE']
    assert current[actor]==H['SOURCE'] and actor not in prior and copy not in current
    assert all(prior[n]==v for n,v in current.items() if n not in (root,actor))
    blobs(PREVIOUS,prior)
    blobs(BUILD,{**current,copy:H['PRIVATE']})
    blobs(tip,{**prior,copy:H['PRIVATE'],actor:H['SOURCE']})
    return dict(source_revision=BUILD,restored=RESTORED,original_path=root,compiled_path=copy,
                restored_sha256=prior[root],compiled_sha256=current[root],actor=actor,actor_sha256=current[actor],
                prior_inputs=len(prior),compiled_inputs=len(current))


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
    assert docs['admission']['qualification']['release']==RELEASE
    assert docs['admission']['qualification']['dispatcher']==bound(RELEASE)['roster']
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
                completion=cfg['delivery256'].get('completion'))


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
    assert selection['fleet_acceptance']==BINDINGS['fleet'] and selection['compiled_source_count']==710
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


def equivalence(H):
    return dict(source_revision=BUILD,restored=RESTORED,original_path=H['MODULE'],compiled_path=H['COPY'],
                restored_sha256=H['ORIGINAL'],compiled_sha256=H['PRIVATE'],actor=H['ADDED'],
                actor_sha256=H['SOURCE'],prior_inputs=823,compiled_inputs=710)


def activation(report,claim,H):
    paths(PACKET,RELEASE,BINDINGS['fleet'],report)
    claim_shape(claim)
    binding(claim['configuration'],Path(report['path']).parent/'reporting-config.json')
    assert type(claim['sampled_seconds']) in (float,int) and 0 < claim['sampled_seconds'] < 2**40
    assert set(claim)=={'claim','launch','admission','unit','iid','pid','process_start_ticks',
                        'live','configuration','sampled_seconds','completion'}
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
                  shared_revision=tip,fleet_acceptance=BINDINGS['fleet'],compiled_source_count=710,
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
    assert selection['compiled_source_count']==710 and selection['source_equivalence']==equivalence(H)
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


def previous_chain(C,prior,success):
    """Check the three E212 acceptances separately from the E256 pair."""
    for kind,build in prior.items():
        path=Path(build['launch']['path']).parent
        assert path==V/('horizon212-91677935-controls-retained-v998-dec12-v1-'+kind)
        binary={'native':'horizon-native262-foundation-roster','collector':'horizon266-overlap-compare',
                'fleet':'jetstreamer-r2'}[kind]
        assert C['ref'](path/'output'/binary)==build['artifact']
        assert build['launch']==C['ref'](path/'launch.json')
        assert build['native_build']==C['ref'](path/'output/build.json')
        launch=C['bound'](build['launch'])
        assert launch['admission']==C['ref'](path/'admission.json')
        ad=C['bound'](launch['admission'])
        result=C['bound'](build['native_build'])
        drain=C['bound'](C['ref'](path/'verified-drain.json'))
        unit=ad['unit']
        assert unit==drain['unit']=='qa-foundation-'+path.name.removeprefix('horizon')+'.service'
        assert drain['launch']==build['launch'] and drain['build']==build['native_build']
        assert drain['physically_drained'] is True and drain['publication_authorized'] is False
        owner=launch['owner']
        assert owner['ControlGroup']=='/system.slice/'+unit and int(owner['MainPID'])>1
        iid=build['invocation_id']
        assert iid==owner['InvocationID']==result['invocation_id']==drain['invocation_id']
        assert result['artifact']==build['artifact'] and result['admission']==launch['admission']
        assert drain['pid1_success']==build['pid1_success']
        if kind!='collector':
            assert build['admission']==launch['admission'] and build['inputs']==C['ref'](path/'sources.json')
            assert C['bound'](build['inputs'])['source_revision']==PREVIOUS
            for key in ('artifact','invocation_id','admission','additional_exact_tests','source_revision',
                        'source_hashes','per_depfile_source_hashes','publication_authorized','tests_passed'):
                assert result[key]==build[key],key
        assert build['additional_exact_tests']
        for selector,text in build['additional_exact_tests'].items():
            lines=text.splitlines()
            assert lines.count('running 1 test')==lines.count('test '+selector+' ... ok')==1
            passed=[v for v in lines if v.startswith('test result:')]
            assert len(passed)==1 and passed[0].startswith('test result: ok. 1 passed; 0 failed; 0 ignored;')
        success(unit,iid,build['pid1_success'],BOOT)
