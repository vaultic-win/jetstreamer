"""Closed V2 refusal and V3 controller ordering. Imports do not observe the host."""
from pathlib import Path
import os
import runpy

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))
G=M['G']
AUDIT=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
FOLDER=AUDIT/'231-workerless-admission-v1047-dec13-v1'
V2=M['V']/'horizon231-99958116-workerless-retry-dec13-v2'
V2_UNIT='horizon-qualify-231-99958116-workerless-retry-dec13-v2.service'
V2_SCOPE='foundation231-99958116-workerless-controller-retry-dec13-v2.scope'
V2_IID='052a17121f5d41f4954b3ff7147d819f'
V2_REV='7f86284a53d0043597bcf8a56080a923d0f24ac3'
V2_PLAN='acc466f38e2dd2a68aa292914018d256f1b8b80130ae4907fbf51105f3355a1d'


def pin(path,digest):
    assert M['digest'](digest)
    return dict(path=str(path),sha256=digest)


OLD_REPORT=pin('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1047/completion.json',
               'e6c04b37cc6ec84d4e94e8b6944790d98ab7a471bdb948df5e0d90f11e5f6ae3')
OLD_ROSTER=pin(M['V']/'horizon262-foundation-roster-231-99958116-retry-workerless-1797169338288587442/roster.json',
               'ef7d4f1e566f2b9ea3e28d1e6d7bf949c32c925537dbfd80ac7d77b58e457825')
FAILED=pin(FOLDER/'failure.json','79ed3dd581d12613eb39af5eda6105bbb9ec0459ac2749d4324ef56a284a33b3')
PID1=pin(FOLDER/'pid1.json','3993fcffc46464718825289108e1e1eba88c86bb3be911c6af86473863b2b913')
REQUEST=pin(V2/'request.json','5f62d2f4ec75b1992206877197df2987fdc0cb9b728bc1a96863fa99eaef90eb')
SEAL=pin(V2/'deployment-seal-receipt.json','500fda1fde5244a19642d8cc8b28870e51bbd4a45ceea249424d5ce39588ddbd')
ACTOR=pin(V2/'qualify.py','c6a856af030ede8c48c017f9d4a9507e0900517fb021b4b229191339f9e5069f')
FITTER=pin(M['V']/'horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py',
           'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')
PARENT=pin(G['PARENT']/'qualified-parent.json','59180ae3e1a6f3e90323aaae5ad565f1b4901a61eb38b547c8f2dd4ec764b379')
DRAIN=pin(G['PARENT']/'verified-drain.json','d2938556e495fd423053240bcea943ce2243e6ddaeb1de87f7273ffe1252d7c8')
COMPANION=pin(AUDIT/'231-99958116-confirm-scope-v1047-v2.py','2e5636476ef329b2667ae1377cff7627491f736f7dfcdaa7a4f582eb2998427b')
BINDING=dict(schema='foundation-231-99958116-retry-v3-closed-controller-refusal-v1',
             failure=FAILED,controller_pid1=PID1,request=REQUEST,seal=SEAL,original_operator=ACTOR,
             qualified_parent=PARENT,parent_drain=DRAIN,original_confirmation=G['CONFIRM_SOURCE'],
             typed_scope_confirmation=COMPANION,fixture_admitted=False,
             prior_census_reused=False,prior_assets_reused=False,publication_authorized=False)


def parent_fields(parent):
    assert parent['confirmation']==PARENT and parent['drain']==DRAIN
    assert parent['compiler_invocation']=='6c19f5aef65544bd97c3d9ef6b4d7398'
    assert parent['readback_invocation']=='cf5294821c744bbd8d80e12cdff02265'
    assert parent['confirmation_source']==G['CONFIRM_SOURCE']
    assert parent['admission_controller']['transition']['sha256']=='b5bb99bbb392ce9b5c5d22e8dbbe0921d8bd4e354a6d02beae20257404946573'
    assert parent['node']==pin(G['PARENT']/'output/jetstreamer-node','b981d69a5ac573c8545d8c6e05b4dfdd13cf52d9dea6a8ca2055021de73dfb00')


def validate(reader=M['bound']):
    failure,events,request,seal=(reader(ref) for ref in (FAILED,PID1,REQUEST,SEAL))
    assert failure['schema']=='foundation-231-workerless-qualification-admission-refusal-v2'
    assert failure['unit']==V2_SCOPE and failure['invocation_id']==V2_IID and failure['boot']==G['BOOT']
    assert failure['actor']==V2_UNIT and failure['guard']==V2_UNIT.replace('.service','-guard.service')
    assert failure['controller_exit']==1 and failure['physical_scope_drained'] is True
    assert failure['stage']=='admission.price before fit.json'
    assert failure['reported_assertion']=='AssertionError: /proc/2711026/task/2711026'
    assert failure['fitter']==FITTER and failure['operator']==ACTOR and failure['controller_pid1']==PID1
    assert failure['seal']==SEAL and failure['request']==REQUEST and failure['roster']==OLD_ROSTER
    for key in ('actor_started','guard_started','worker_started','fit_written','scope_written','root_created',
                'fixture_admitted','replay_admitted','publication_authorized'):
        assert failure[key] is False
    assert len(events)==3
    for event in events:
        assert event['_UID']=='0' and event['_PID']=='1'
        assert event['INVOCATION_ID']==V2_IID and event['UNIT']==V2_SCOPE
        assert event['_BOOT_ID']==G['BOOT'].replace('-','')
    assert events[0]['MESSAGE'].startswith('Started '+V2_SCOPE)
    assert events[0]['MESSAGE'].endswith(ACTOR['path']+' '+REQUEST['sha256']+'.')
    assert events[1]['MESSAGE']==V2_SCOPE+': Deactivated successfully.'
    assert request['schema']=='foundation-231-99958116-retry-namespace-request-v1'
    assert request['phase']=='workerless' and request['revision']==V2_REV
    assert request['report']==failure['report']==OLD_REPORT
    assert request['parent_confirmation']==failure['qualified_parent']==PARENT
    assert request['release']['sha256']==G['ACCEPTED_RELEASE']
    assert request['negative'] is request['qualified_inputs'] is None
    assert request['replay_admitted'] is request['publication_authorized'] is False
    layout=request['layout']
    parent_fields(layout['parent'])
    assert layout['unit']==V2_UNIT and layout['kit']==str(V2) and layout['root']==str(M['ROOT'])
    assert layout['production_unit']==M['UNIT'] and layout['production_state']==str(M['STATE'])
    assert request['operator_hashes']['qualify.py']==ACTOR['sha256']
    assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1' and seal['destination']==str(V2)
    assert seal['plan_sha256']==V2_PLAN and seal['sealer_sha256']=='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
    assert all(seal[k] is False for k in ('publication_authorized','replay_launch_authorized','r2_mutations','remote_mutations'))
    expected=dict(request['operator_hashes'],**{'request.json':REQUEST['sha256']})
    for alias in layout['metadata_aliases']:
        path=Path(alias['copy']['path'])
        assert path.parent==V2
        expected[path.name]=alias['copy']['sha256']
    assert len(expected)==len(seal['members'])==29
    assert {row['name']:row['sha256'] for row in seal['members']}==expected
    assert all(row['mode']=='0444' and row['bytes']>0 for row in seal['members'])
    return BINDING


def runtime():
    """Check original generation and scratch absence before staging and inside the admission lock."""
    assert M['ref'](COMPANION['path'])==COMPANION and M['ref'](FITTER['path'])==FITTER
    seal=M['bound'](SEAL)
    for row in seal['members']:
        p=V2/row['name']
        assert M['identity'](p)['mode']==0o444 and M['ref'](p)['sha256']==row['sha256']
    for leaf in ('fit.json','scope.json','verified-drain.json','release.json','guard','observer','images',
                 'bootstrap-proof','guard-proof-readable','guard-plan.json','stdout','stderr','consumed-fixture-root'):
        assert not os.path.lexists(V2/leaf)
    assert not os.path.lexists(M['V']/'horizon231-99958116-worker-eof-retry-dec13-v2')
    assert not os.path.lexists(M['ROOT'])
    for name in (V2_UNIT,V2_UNIT.replace('workerless','worker-eof')):
        for unit in (name,name.replace('.service','-guard.service')):
            assert M['props'](unit,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
            assert not os.path.lexists(Path('/sys/fs/cgroup/system.slice')/unit)
    for unit in (V2_SCOPE,V2_SCOPE.replace('workerless','worker-eof')):
        assert M['props'](unit,['ActiveState','ControlGroup','Job'])==dict(ActiveState='inactive',ControlGroup='',Job='')
        assert not os.path.lexists(Path('/sys/fs/cgroup/system.slice')/unit)


def report_fields(pair,report):
    assert pair['report']==report and type(pair['version']) is int and pair['version']>=1048
    assert report['path']!=OLD_REPORT['path'] and report['sha256']!=OLD_REPORT['sha256']


def unrestricted(get=os.sched_getaffinity,count=os.cpu_count):
    actual=get(0)
    assert actual==set(range(128)) and len(actual)==count(), 'full host controller affinity required before fit'
    return actual


def placement_fields(record,fit):
    assert fit['cpus']==[16,17] and fit['siblings']==[80,81]
    assert fit['ram_bytes']==M['RAM'] and fit['persistent_bytes']==M['DISK']
    assert min(fit['margins'].values())>=0
    assert record==dict(schema='foundation-231-99958116-post-fit-controller-placement-v3',
        unrestricted_before_and_after_fit=list(range(128)),controller_after_fit=[16,17],
        controller_ram_bytes=512<<20,swap_bytes=0,fitter=FITTER,fit_without_exclusions=True)


def fit_then_pin(price,get=os.sched_getaffinity,set_mask=os.sched_setaffinity,count=os.cpu_count):
    """Call the complete, unmodified owner, SMT, memory and disk checks first."""
    before=unrestricted(get,count)
    fit=price()
    assert unrestricted(get,count)==before
    record=dict(schema='foundation-231-99958116-post-fit-controller-placement-v3',
        unrestricted_before_and_after_fit=sorted(before),controller_after_fit=sorted(M['CPUS']),
        controller_ram_bytes=512<<20,swap_bytes=0,fitter=FITTER,fit_without_exclusions=True)
    placement_fields(record,fit)
    set_mask(0,M['CPUS'])
    assert get(0)==M['CPUS']
    return fit,record
