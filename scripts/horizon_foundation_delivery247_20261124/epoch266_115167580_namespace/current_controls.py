"""Exact 5a69/E253 admission adapter. Called only by the operator's sealed launcher."""
from copy import deepcopy
from datetime import datetime
from pathlib import Path
import re
import runpy
import time
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
ROLES=('native','fleet')
RELEASE5=dict(path='/var/lib/jetstreamer/horizon264-114149276-memory-controls-v1015-dec12-v1-native/native-roster-release.json',sha256='9fb8fd767d0a539dfdae700b62b121e7762bc5cf47bef1bd8f098da8c269e1bf')
SOURCES={'current_joint.py':'102ab629c6b80a484788e5044f78cd3864641ebbcbca99a0762b6e412127adaf',
         'current_delivery253.py':'5ef0e331fdb3c01325d63bfd8eba4bd2f6b95df6971c0c0d7c43d6a94c8d3887',
         'current_post253.py':'06e9fe67d3ce715d4f8b3cf4524a1a62519f075a099b6788d05042f1fbaf9780'}

def modules(C):
    for name,h in SOURCES.items():assert C['sha'](HERE/name)==h,name
    return (runpy.run_path(str(HERE/'current_joint.py')),
            runpy.run_path(str(HERE/'current_delivery253.py')),
            SimpleNamespace(**runpy.run_path(str(HERE/'current_post253.py'))))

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

def selections(C,release_ref,report_ref):
    J,D,P=modules(C)
    complete=C['bound'](report_ref);cfg=C['bound'](complete['configuration'])
    observer=C['bound'](complete['observer']);fleet=C['bound'](complete['fleet'])
    start,end=report_fields(report_ref,complete,cfg,observer,fleet,time.time())
    spec=J['shape'](C['bound'](cfg['joint_control']))
    assert 'charges' in spec
    before=deepcopy(cfg['joint_review']);reviewed=deepcopy(cfg)
    J['review'](reviewed,C['ref'],C['bound'])
    current=reviewed['joint_review'];tip=C['tip']()
    # The source verifier must prove every compiled path at the actual current tip.
    assert current['tip']==tip and {k:v for k,v in current.items() if k!='tip'}=={k:v for k,v in before.items() if k!='tip'}
    assert 'upload_controls253' in spec, 'qualified E253 control generation required'
    branch='upload_controls253'
    active=current[branch]
    assert active['release']==release_ref and active['builds']==complete['controls']
    assert active['builds']=={k:J['active_build'](spec,k) for k in ROLES}
    if branch=='charges':assert release_ref==RELEASE5 and active['private']=='5a69ae127541567f81aa8a94d69ead1d8c061b3b'
    else:assert active['private']=='07acf786e60b46e32edc11dde81a2fd270dcbd55' and active['published']=='555d1b661570cb773ce16be5d45c8c95a5d638ee'
    rr=C['bound'](release_ref);b=C['bound'](active['builds']['native'])
    assert rr['build']==active['builds']['native'] and rr['roster']==b['artifact']==C['ref'](b['artifact']['path'])
    close=C['bound'](D['CLOSED253']);P.committed(close,close['terminal']['journal_evidence'])
    assert close['terminal']['archive']['identity']['length']==186952238666
    assert close['terminal']['terminal_bank']['slot']==109727999
    assert close['terminal']['terminal_bank']['last_blockhash']==D['END_BYTES']
    assert close['publication_authorized'] is False
    docs=D['checked'](P,cfg,C['bound'])
    if docs is not None:assert branch=='upload_controls253'
    assert tip==C['tip']() and C['ref'](report_ref['path'])==report_ref
    return dict(release=release_ref,artifact=rr['roster'],build=active['builds']['native'],
        drain=active['drains']['native'],report=report_ref,deadline=end,shared_revision=tip,
        fleet_acceptance=active['builds']['fleet'],compiled_source_count=len(set(b['source_hashes'])|set(C['bound'](active['builds']['fleet'])['source_hashes'])),
        current_controls=dict(schema='foundation-266-115167580-namespace-current-controls-v1',route=branch,
            configuration=complete['configuration'],sampled_seconds=start,joint_control=cfg['joint_control'],
            reviewed=current,closed253=D['CLOSED253'],delivery253=cfg.get('delivery253'),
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

def phase229(C,census,cfg):
    """Use explicit current evidence; a full drain never implies strict completion."""
    J,_,_=modules(C);r=J['ROUTES']['229'];owners=census['owners']
    original=original229(C['bound'](TERMINAL229),C['bound'](ADMISSION229),C['bound'](LAUNCH229))
    assert cfg['live_diagnostics']['229']==C['bound'](TERMINAL229)['launch']
    if r['units'][0] in owners:
        live=owners[r['units'][0]]['systemd']
        assert all(live[k]==v for k,v in original.items())
        assert census['verification_handoffs'][r['units'][0]]==ADMISSION229
    evidence=cfg.get('evidence_additions',{}).get('229',[])
    def exact(path,required):
        found={v['sha256']:v for v in evidence if v['path']==str(path)}
        assert len(found)<=1
        if required:assert len(found)==1,str(path)
        return next(iter(found.values())) if found else None
    full_ref=exact(r['verify']/'verified-drain.json',False)
    strict_ref=exact(r['state']/'strict-overlap-verified-drain.json',False)
    assert not strict_ref or full_ref
    result=dict(full=full_ref,strict=strict_ref)
    if full_ref:
        full=C['bound'](full_ref);completed=C['bound'](full['completion'])
        terminal=completed['terminal'];claim=C['bound'](cfg['live_diagnostics']['229'])
        lane={};proofs={}
        J['verified229'](claim,terminal,r['verify'],full,completed,proofs,lane,C['ref'],C['bound'])
        assert proofs.get('strict_overlap_drain')==strict_ref
        for unit in r['units'][:3]:assert unit not in owners
    if strict_ref:assert r['units'][-1] not in owners
    if r['units'][-1] in owners:
        assert full_ref and not strict_ref
        row=owners[r['units'][-1]]['systemd']
        launch_ref=exact(r['state']/'strict-launch.json',True);launch=C['bound'](launch_ref)
        assert launch['owner']['InvocationID']==row['InvocationID']
        assert launch['owner']['Id']==row['Id']==r['units'][-1]
        plan=C['bound'](launch['plan'])
        assert plan['drain']==full_ref and plan['completion']==C['bound'](full_ref)['completion']
    return result

def fresh(C,census,selection,fit):
    current_selection(C,selection)
    cfg=C['bound'](selection['current_controls']['configuration'])
    J,D,P=modules(C)
    owners=census['owners']
    quantitative=runpy.run_path(str(HERE/'current_capacity.py'))
    quantitative['check_fit'](census,fit,selection['report'],C['bound'],{60,61},3<<30,144<<20)
    assert not census['checkpoint_227_controllers'] and fit['registered_controller_227'] is None
    assert 0<=time.time()-census['recorded_unix_seconds']<90
    assert selection['current_controls']['sampled_seconds']<=census['recorded_unix_seconds']<selection['deadline']
    assert P.UNIT not in owners and '253' not in census['periodic_guards']
    docs=D['checked'](P,cfg,C['bound'])
    if D['UNIT'] in owners:
        assert docs is not None and docs['completion'] is None
        live=owners[D['UNIT']]['systemd'];saved=docs['launch']['owner']
        for key in ('InvocationID','MainPID','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup'):assert live[key]==saved[key]
        assert live['AllowedCPUs']=='48-51' and live['MemoryMax']==str(32<<30)
    elif docs is not None:
        assert docs['completion'] is not None,'inactive delivery requires genuine completion or separately qualified failure'
    assert D['EXCLUDED'] not in owners
    phase229(C,census,cfg)
    assert C['ref'](selection['report']['path'])==selection['report']
