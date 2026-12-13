"""Exact 5a69/E253 admission adapter. Called only by the operator's sealed launcher."""
from copy import deepcopy
from datetime import datetime
from pathlib import Path
import re
import runpy
import time
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
ROLES=('native','collector','fleet')
RELEASE5=dict(path='/var/lib/jetstreamer/horizon264-114149276-memory-controls-v1015-dec12-v1-native/native-roster-release.json',sha256='9fb8fd767d0a539dfdae700b62b121e7762bc5cf47bef1bd8f098da8c269e1bf')
SOURCES={'current_joint.py':'102ab629c6b80a484788e5044f78cd3864641ebbcbca99a0762b6e412127adaf',
         'current_delivery253.py':'5ef0e331fdb3c01325d63bfd8eba4bd2f6b95df6971c0c0d7c43d6a94c8d3887',
         'current_post253.py':'06e9fe67d3ce715d4f8b3cf4524a1a62519f075a099b6788d05042f1fbaf9780'}

AUDIT=Path("/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g")
def approved(C, name, digest):
    p=AUDIT/name
    st=p.lstat()
    assert st.st_uid==0 and st.st_nlink==1 and not st.st_mode&0o222 and p.resolve(strict=True)==p
    assert C['sha'](p)==digest
    return runpy.run_path(str(p))
def modules(C):
    for name,h in SOURCES.items():assert C['sha'](HERE/name)==h,name
    return (approved(C,'reporting-joint-delivery253-after212a.py','8c19be7ed46a68f0a1b6658ef4c9b96e6d7925ba216b55641f950b221ad204b1'),
            runpy.run_path(str(HERE/'current_delivery253.py')),
            SimpleNamespace(**runpy.run_path(str(HERE/'current_post253.py'))))

def delivery_view(C,cfg):
    R=approved(C,'reporting-retained212a.py','44fcb612964f9fdda08a76a6037fb38a204e2427d188aa8938c0fb5fe2942876')
    return R['previous'](cfg)
def stamp(value):return datetime.fromisoformat(value.replace('Z','+00:00')).timestamp()

def report_fields(reference,completion,cfg,observer,fleet,now):
    root=Path(reference['path']).parent
    m=re.fullmatch(r'horizon-foundation-seven-lane-v([1-9][0-9]*)',root.name)
    assert root.parent==Path('/home/ubuntu/.codex/diagnostics') and m and int(m[1])>=1018
    assert Path(reference['path'])==root/'completion.json'
    assert completion['configuration']['path']==str(root/'reporting-config.json')
    assert completion['fleet']['path']==str(root/'fleet.json')
    assert completion['observer']['path']==str(root.parent/f'horizon-resume-observer-20261120-v{m[1]}.json')
    assert completion['controls']=={k:cfg[k+'_acceptance'] for k in ROLES}
    assert (fleet['first_epoch'],fleet['last_epoch'])==(201,300)
    assert (fleet['observer_receipt'],fleet['observer_sha256'])==(completion['observer']['path'],completion['observer']['sha256'])
    assert fleet['sampled_at_utc']==observer['recorded_at_utc']
    cadence=observer['cadence'];start=stamp(fleet['sampled_at_utc'])
    assert cadence['observation_reason']=='routine' and cadence['routine_minimum_interval_enforced'] is True
    assert cadence['minimum_interval_seconds']==1800
    end=stamp(cadence['next_routine_observation_not_before_utc'])
    assert start<=now<end==start+1800
    return start,end

def checked_control_count(C,current,active,branch):
    compiled = set()
    for reference in [*active['builds'].values(),current['startup']['builds']['collector']]:
        compiled.update(C['bound'](reference)['source_hashes'])
    assert len(compiled)==(854 if branch=='upload_controls253' else 853)
    return len(compiled)

def selections(C,release_ref,report_ref):
    J,D,P=modules(C)
    complete=C['bound'](report_ref);cfg=C['bound'](complete['configuration'])
    observer=C['bound'](complete['observer']);fleet=C['bound'](complete['fleet'])
    start,end=report_fields(report_ref,complete,cfg,observer,fleet,time.time())
    spec=J['shape'](C['bound'](cfg['joint_control']))
    assert 'charges' in spec
    R=approved(C,'reporting-retained212a.py','44fcb612964f9fdda08a76a6037fb38a204e2427d188aa8938c0fb5fe2942876')
    assert R['registered'](cfg) and R['selected'](cfg)==R['BUILDS']
    assert complete['controls']=={k:R['BUILDS'][k] for k in ROLES}
    assert cfg['retained212']['admission_controls253']==R['PAIR']
    assert cfg['after212_dispatch230']['verified_installation']['sha256']=='ee81a856a0c9e415ae644bb9490896bbe5dae2eb3716a01ca6af79e2f06302de'
    before=deepcopy(cfg['joint_review'])
    R['configure'](cfg,before['tip'],C['ref'],C['bound'])
    R['gate'](C['bound'](dict(path=fleet['plan'],sha256=fleet['plan_sha256'])),cfg)
    # Reconstruct the earlier E253 admission context while the accepted cut
    # and its newer E212 observer identities remain immutable.
    reviewed=deepcopy(R['previous'](cfg,registration=True))
    base=J['historical'](C['bound'])
    assert reviewed['live_diagnostics']['212']==base['live_diagnostics']['212']
    reviewed['verification_states']['212']=base['verification_states']['212']
    reviewed.pop('retained212')
    J['review'](reviewed,C['ref'],C['bound'])
    current=reviewed['joint_review'];tip=C['tip']()
    # The source verifier must prove every compiled path at the actual current tip.
    assert current['tip']==tip and {k:v for k,v in current.items() if k!='tip'}=={k:v for k,v in before.items() if k!='tip'}
    assert 'upload_controls253' in spec, 'qualified E253 control generation required'
    branch='upload_controls253'
    active=current[branch]
    assert active['release']==release_ref and active['builds']==R['PAIR']
    assert active['builds']=={k:J['active_build'](spec,k) for k in R['PAIR']}
    if branch=='charges':assert release_ref==RELEASE5 and active['private']=='5a69ae127541567f81aa8a94d69ead1d8c061b3b'
    else:assert active['private']=='07acf786e60b46e32edc11dde81a2fd270dcbd55' and active['published']=='555d1b661570cb773ce16be5d45c8c95a5d638ee'
    rr=C['bound'](release_ref);b=C['bound'](active['builds']['native'])
    assert rr['build']==active['builds']['native'] and rr['roster']==b['artifact']==C['ref'](b['artifact']['path'])
    close=C['bound'](D['CLOSED253']);P.committed(close,close['terminal']['journal_evidence'])
    assert close['terminal']['archive']['identity']['length']==186952238666
    assert close['terminal']['terminal_bank']['slot']==109727999
    assert close['terminal']['terminal_bank']['last_blockhash']==D['END_BYTES']
    assert close['publication_authorized'] is False
    docs=D['checked'](P,delivery_view(C,cfg),C['bound'])
    if docs is not None:assert branch=='upload_controls253'
    assert tip==C['tip']() and C['ref'](report_ref['path'])==report_ref
    phase=accepted229(C,complete,fleet,cfg)
    return dict(release=release_ref,artifact=rr['roster'],build=active['builds']['native'],
        drain=active['drains']['native'],report=report_ref,deadline=end,shared_revision=tip,
        fleet_acceptance=active['builds']['fleet'],compiled_source_count=checked_control_count(C,current,active,branch),
        current_controls=dict(schema='foundation-231-99958116-exec-view-current-controls-v1',route=branch,
            configuration=complete['configuration'],sampled_seconds=start,joint_control=cfg['joint_control'],
            reviewed=current,closed253=D['CLOSED253'],delivery253=cfg.get('delivery253'),closed229=phase,
            closure_authorizes_retirement=False),publication_authorized=False)

def current_selection(C,selection):
    actual=selections(C,selection['release'],selection['report'])
    assert actual==selection
    return actual

ROOT229=Path('/var/lib/jetstreamer/horizon229-98994104-bank98989675-disk-v1')
VERIFY229=Path('/var/lib/jetstreamer/horizon229-98994104-bank98989675-private-verification-v1')
TERMINAL229=dict(path=str(ROOT229/'terminal.json'),sha256='ed3a41713e4633fd2e50f35352c9422870d8bb287944d7456179fac7475d58d4')
ADMISSION229=dict(path=str(VERIFY229/'admission.json'),sha256='61edc04cf7e6f7458da3dfed45b4841903ca5cf9438f78a280f9c44fb5cb1804')
LAUNCH229=dict(path=str(VERIFY229/'launch.json'),sha256='2fb5c0e52679c783edfabb5b7effec25612c46ed69a6c848e4384de95ddb8b79')

def original229(t,a,l):
    assert t['epoch']==229 and t['last_slot']==98994104 and t['first_slot']==98978469
    assert t['invocation_id']=='4e443ceac5174d4c891b2501ceae5f84'
    assert t['state']=='checkpoint-verified' and t['failure'] is None
    assert t['producer_drained'] is t['guard_drained'] is True and t['publication_authorized'] is False
    assert t['guard']['InvocationID']=='81a804f0c5854ecbb4b735f7aaf5f8d0'
    assert t['guard']['Result']=='exit-code' and t['guard']['ExecMainStatus']=='1'
    assert t['guard']['MainPID']==t['guard']['ControlPID']=='0' and t['guard']['ControlGroup']==t['guard']['Job']==''
    assert l['terminal']==a['terminal']==a['closure']['terminal']==TERMINAL229
    assert l['admission']==ADMISSION229 and l['owner']['InvocationID']=='108ccdc5787343da9f968ada1337cbb8'
    assert l['owner']['Id']=='qa-foundation-229-98994104-bank98989675-private-verification-v1.service'
    assert l['owner']['AllowedCPUs']=='0-1' and l['owner']['MemoryMax']==str(5<<30) and l['owner']['MemorySwapMax']=='0'
    assert a['dispatch']==dict(path=str(VERIFY229/'dispatch-110b41afbc3f4532961d9113b5098531.json'),sha256='09eb5a73eaad32177ece5440b6a9045651cb1eab25d2b7be3be6fc0141e4911d')
    assert a['publication_authorized'] is False
    return l['owner']

FULL229=dict(path=str(VERIFY229/'verified-drain.json'),sha256='f8ca3c1c459f52c2317d327f615c0a71ccfc019c48341c16914e59e8d95b24a4')
STRICT229=dict(path=str(ROOT229/'strict-overlap-verified-drain.json'),sha256='ebb47b67bf3c61c0d6cec9bfd10d491ee9891823275fda9ab8547bd8acdc349e')
LIVE_CUT='cfac1dfd0a5091f670f6db01792caf0c37ec6e30ef2f4f373fe8df597699e2cd'

def handoff229(fleet,plan,launch,required):
    """v1018 tracked the comparator before it drained. Later reports bind its completion."""
    gate=plan['gates']['229']
    evidence=gate['evidence']
    assert gate['state']=='blocked-qualification' and not any(x['epoch']==229 for x in fleet['active'])
    for receipt in required:
        assert receipt in evidence
        assert all(r==receipt for r in evidence if r['path']==receipt['path'])
    unit=launch['owner']['Id']
    assert unit in plan['tracked_units']
    row=fleet['unit_census'][unit]
    if fleet['plan_sha256']==LIVE_CUT:
        assert row['ActiveState']=='active' and row['SubState']=='running'
        assert all(row[k]==launch['owner'][k] for k in ('Id','InvocationID','MainPID','ControlGroup'))
    else:
        assert row['ActiveState']=='inactive' and STRICT229 in evidence

def accepted229(C,completion,fleet,cfg):
    J,_,_=modules(C)
    original229(C['bound'](TERMINAL229),C['bound'](ADMISSION229),C['bound'](LAUNCH229))
    registration=cfg['live_diagnostics']['229']
    assert registration==C['bound'](TERMINAL229)['launch']
    plan_ref=dict(path=fleet['plan'],sha256=fleet['plan_sha256'])
    assert Path(plan_ref['path'])==Path(completion['fleet']['path']).with_name('fleet-plan.json')
    plan=C['bound'](plan_ref)
    assert plan['observer']==completion['observer'] and plan['output']==completion['fleet']['path']
    full=C['bound'](FULL229);strict=C['bound'](STRICT229)
    assert strict['launch']['sha256']=='534ab66bd93b6c7b2c4e066edbe8e9b6324f17c073b90eba98793c369074f5c1'
    launch=C['bound'](strict['launch'])
    assert launch['owner']['InvocationID']=='b04c4ec5093448b9a0eb6862a26a7250'
    proofs={}
    J['verified229'](C['bound'](registration),TERMINAL229,VERIFY229,full,C['bound'](full['completion']),proofs,{},C['ref'],C['bound'])
    assert proofs['strict_overlap_drain']==STRICT229
    handoff229(fleet,plan,launch,[registration,TERMINAL229,LAUNCH229,full['completion'],FULL229,launch['plan'],strict['launch']])
    return dict(plan=plan_ref,full=FULL229,strict=STRICT229)

def phase229(C,census,cfg):
    J,_,_=modules(C)
    r=J['ROUTES']['229']
    assert all(unit not in census['owners'] and unit not in census['verification_handoffs'] for unit in r['units'])
    assert '229' not in census['periodic_guards'] and not census.get('active_hourly_229_registration')
    assert C['bound'](STRICT229)['strict_overlap_verified'] is True
    assert C['bound'](TERMINAL229)['launch']==cfg['live_diagnostics']['229']

def fresh(C,census,selection,fit):
    current_selection(C,selection)
    cfg=C['bound'](selection['current_controls']['configuration'])
    J,D,P=modules(C)
    owners=census['owners']
    quantitative=runpy.run_path(str(HERE/'current_capacity.py'))
    quantitative['check_fit'](census,fit,selection['report'],C['bound'],{16,26},(3<<30)+(512<<20),512<<20)
    assert not census['checkpoint_227_controllers'] and fit['registered_controller_227'] is None
    assert 0<=time.time()-census['recorded_unix_seconds']<90
    assert selection['current_controls']['sampled_seconds']<=census['recorded_unix_seconds']<selection['deadline']
    assert P.UNIT not in owners and '253' not in census['periodic_guards']
    docs=D['checked'](P,delivery_view(C,cfg),C['bound'])
    if D['UNIT'] in owners:
        assert docs is not None and docs['completion'] is None
        live=owners[D['UNIT']]['systemd'];saved=docs['launch']['owner']
        for key in ('InvocationID','MainPID','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup'):assert live[key]==saved[key]
        assert live['AllowedCPUs']=='48-51' and live['MemoryMax']==str(32<<30)
    elif docs is not None:
        assert docs['completion'] is not None,'inactive delivery requires genuine completion or separately qualified failure'
    assert D['EXCLUDED'] not in owners
    assert '264' not in census['periodic_guards'] and not census.get('active_hourly_264_registration')
    phase229(C,census,cfg)
    assert C['ref'](selection['report']['path'])==selection['report']
