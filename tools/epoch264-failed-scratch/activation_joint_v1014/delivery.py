"""Current V3 controls and genuine monotonic delivery closures for numeric E264 proof."""
from datetime import datetime
from pathlib import Path
import hashlib,json,re,runpy,time

if not __debug__:
    raise RuntimeError('assertions required')
HERE=Path(__file__).resolve().parent
V=Path('/var/lib/jetstreamer')
D=Path('/home/ubuntu/.codex/diagnostics')
J=runpy.run_path(str(HERE/'paired_joint.py'))
REFS=json.loads((HERE/'bindings.json').read_bytes())
J['checked'](REFS)
RELEASE=REFS['release']
KIT=J['KIT']
BINDINGS={k:REFS[k] for k in ('native','fleet')}
ACCEPTED={k:v['sha256'] for k,v in BINDINGS.items()}
DRAINS={k:REFS[k+'_drain']['sha256'] for k in BINDINGS}
BUILD=J['PRIVATE']
RESTORED=J['RESTORED']
MINIMUM=1014
PACKET=REFS
SCHEMA='foundation-264-joint-v1014-controls-activation-v1'
BOOT='6d947943ee2d44eaa0b5bf86f46c9f1f'
REPLAY='horizon-qualify-256-singleton-v1.service'
UPLOADER='horizon-upload-256-current-reader-v1.service'
TURNOVER={'path':'/var/lib/jetstreamer/horizon212-91677935-parent-build-dec12-v1/verified-drain.json','sha256':'fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784'}
REG266={'path':'/var/lib/jetstreamer/horizon266-115161723-retained-disk-dec12-v1/cadence-registration.json','sha256':'1dc92be5f33265239b44b82cdcb34685a6cb77aa33f3ed5dda9616969cf054dc'}
PRODUCER266='horizon-qualify-266-115161723-retained-disk-v1.service'
WATCHER266='epoch266-115161723-retained-disk-terminal-v1.service'
GUARD266='horizon-266-115161723-retained-disk-protective-v1.service'
VERIFY266='horizon266-115161723-retained-private-verification-v1'
VERIFIERS266=('foundation-266-115161723-retained-verification-dispatch-v1.service','qa-foundation-266-115161723-retained-private-verification-v1.service','foundation-266-115161723-retained-verification-collect-v1.service')
ORIGINAL266={
'native':{'path':'/var/lib/jetstreamer/horizon266-115161723-controls-cpuquote-v1004-dec12-v2-native/accepted-build.json','sha256':'445efa307d51db9e05864331e1fe35ad1a83ba3231aa8dcc4aa8bb511d1062e5'},
'fleet':{'path':'/var/lib/jetstreamer/horizon266-115161723-controls-cpuquote-v1004-dec12-v2-fleet/accepted-build.json','sha256':'d5e78610ff3025ce550a8474e9da1ae696855b9ee3e9a51ec26ef400567dee0f'}}


def paths(packet,native,fleet,report):
    assert packet==REFS and native==RELEASE and fleet==BINDINGS['fleet']
    J['checked'](packet)
    binding(report,report['path'])
    p=Path(report['path'])
    m=re.fullmatch('horizon-foundation-seven-lane-v([1-9][0-9]*)',p.parent.name)
    assert p.parent.parent==D and p.name=='completion.json' and m and int(m[1])>=MINIMUM
    return m[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()

def digest(obj):
    return sha(json.dumps(obj,sort_keys=True,separators=(',',':')).encode())

def valid_digest(value):
    assert isinstance(value,str) and re.fullmatch('[a-f0-9]{64}',value) and int(value,16)

def binding(ref,path):
    assert set(ref)=={'path','sha256'} and ref['path']==str(path)
    valid_digest(ref['sha256'])

def report_claim(report,bound,H):
    version=paths(PACKET,RELEASE,BINDINGS['fleet'],report)
    root=Path(report['path']).parent
    completion=bound(report)
    assert completion['controls']==BINDINGS
    binding(completion['configuration'],root/'reporting-config.json')
    binding(completion['observer'],D/f'horizon-resume-observer-20261120-v{version}.json')
    binding(completion['fleet'],root/'fleet.json')
    cfg=bound(completion['configuration'])
    assert {key:cfg[key+'_acceptance'] for key in BINDINGS}==BINDINGS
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
    failure_ref=None
    if not row['live'] and docs['completion'] is None:
        failure_ref=failed_delivery(report,cfg,fleet,docs,bound)
    assert row['live']==(docs['completion'] is None and failure_ref is None)
    if docs['completion']:
        assert ';b='+BOOT+';' in docs['completion']['pid1_success']
    return dict(claim=cfg['delivery256']['claim'],launch=docs['claim']['evidence'][1],
                admission=docs['claim']['evidence'][0],unit=UPLOADER,iid=docs['claim']['invocation_id'],
                pid=docs['launch']['owner']['MainPID'],process_start_ticks=docs['launch']['process_start_ticks'],
                live=row['live'],configuration=completion['configuration'],sampled_seconds=sample,
                completion=cfg['delivery256'].get('completion'),failure=failure_ref,replay266=report266(report,completion,cfg,fleet,bound,H))

def claim_shape(c):
    for name,leaf in [('claim','pipeline-claim'),('launch','launch'),('admission','admission')]:
        binding(c[name],V/'horizon256-current-reader-delivery-v1'/(leaf+'.json'))
    assert c['unit']==UPLOADER and re.fullmatch('[0-9a-f]{32}',c['iid']) and int(c['iid'],16)
    assert c['pid'].isdecimal() and int(c['pid'])>1 and type(c['process_start_ticks']) is int and c['process_start_ticks']>0
    assert type(c['live']) is bool and c['live']==(c['completion'] is None and c['failure'] is None)
    assert c['completion'] is None or c['failure'] is None
    if c['failure'] is not None:
        assert c['failure']==FAILURE256
    if c['completion'] is not None:
        binding(c['completion'],V/'horizon256-current-reader-delivery-v1/completion.json')

def _original_same_delivery(prior,current):
    for packet in (prior,current):
        claim_shape(packet)
    for key in ('claim','launch','admission','unit','iid','pid','process_start_ticks'):
        assert prior[key]==current[key],key
    assert prior['sampled_seconds']<=current['sampled_seconds']
    if not prior['live']:
        assert prior['completion']==current['completion'] and prior['failure']==current['failure'] and not current['live']

def _original_bind_census(census,selection,fit):
    claim=selection['delivery256']
    claim_shape(claim)
    assert census['schema']=='foundation-active-capacity-census-v1' and census['completion']==selection['report']
    assert selection['release']==RELEASE and selection['build']==BINDINGS['native']
    assert selection['fleet_acceptance']==BINDINGS['fleet'] and selection['compiled_source_count']==852
    assert fit['cpus']==[18,19] and fit['siblings']==[82,83] and fit['registered_controller_227'] is None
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

def report266(report,completion,cfg,fleet,bound,H):
    assert cfg['live_diagnostics']['266']==REG266
    assert cfg['verification_states']['266']==str(V/VERIFY266)
    claim=bound(REG266);H['cpu_claim'](claim)
    assert claim['invocation_id']=='959a191fbefc4e09a9f068b90aeeb84a'
    release=bound(claim['dispatch_release'])
    assert release['native_builds']['roster']==ORIGINAL266['native'] and release['native_builds']['fleet']==ORIGINAL266['fleet']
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
        if not found and report==SUPPLEMENTED1014 and path==Path(CLOSED266['path']):
            found={CLOSED266['sha256']:CLOSED266}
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

def equivalence(H=None):
    return dict(source_revision=BUILD,restored=RESTORED,prior_inputs=836,compiled_inputs=852,
                native_inputs=322,collector_inputs=139,fleet_inputs=695,
                nine_distinct_histories_required=True,joint_refs=REFS)


def activation(report,claim,H):
    paths(REFS,RELEASE,BINDINGS['fleet'],report)
    claim_shape(claim);claim266_shape(claim['replay266'])
    binding(claim['configuration'],Path(report['path']).parent/'reporting-config.json')
    assert set(claim)=={'claim','launch','admission','unit','iid','pid','process_start_ticks','live','configuration','sampled_seconds','completion','failure','replay266'}
    return dict(schema=SCHEMA,revision=BUILD,reviewed_revision=RESTORED,release=RELEASE,
                acceptances=ACCEPTED,joint_refs=REFS,minimum_report_version=MINIMUM,
                complete_actual_builds=True,publication_authorized=False,accepted_report=report,
                delivery256=claim,source_equivalence=equivalence())


def validate(row,H):
    assert row==activation(row['accepted_report'],row['delivery256'],H)


def authenticate(C,H,Q,success,release_ref,report_ref,tip):
    paths(REFS,release_ref,BINDINGS['fleet'],report_ref)
    actual=J['controls'](REFS,tip,C['bound'],C['ref'],success,BOOT)
    assert actual['compiled_unique']==852 and len(actual['ledger'])==9
    deadline=J['report'](report_ref,REFS,C['bound'])
    claim=report_claim(report_ref,C['bound'],H)
    end=datetime.fromisoformat(deadline.replace('Z','+00:00')).timestamp()
    assert claim['sampled_seconds']<=time.time()<end==claim['sampled_seconds']+1800
    assert tip==C['tip']()
    selection=dict(release=RELEASE,artifact=actual['roster'],build=BINDINGS['native'],
        drain=REFS['native_drain'],report=report_ref,deadline=end,shared_revision=tip,
        fleet_acceptance=BINDINGS['fleet'],compiled_source_count=852,delivery256=claim,
        source_equivalence=equivalence(),joint_refs=REFS)
    return activation(report_ref,claim,H),selection


def historical(bound,H,selection,manifest):
    first=manifest['controls_activation'];validate(first,H)
    assert manifest['native_release']==first['release']
    assert first['delivery256']==report_claim(first['accepted_report'],bound,H)
    claim=report_claim(selection['report'],bound,H)
    same_delivery(first['delivery256'],claim)
    assert selection['delivery256']==claim and selection['release']==RELEASE
    assert selection['build']==BINDINGS['native'] and selection['fleet_acceptance']==BINDINGS['fleet']
    assert selection['compiled_source_count']==852 and selection['source_equivalence']==equivalence()
    assert selection['joint_refs']==REFS and selection['drain']==REFS['native_drain']
    assert selection['artifact']==bound(RELEASE)['roster']
    assert selection['deadline']==claim['sampled_seconds']+1800
    H['digest'](selection['shared_revision'],40)


def placement(C,success,release_ref,report_ref):
    H=runpy.run_path(str(C['KIT']/'claim.py'))
    _,selection=authenticate(C,H,None,success,release_ref,report_ref,C['tip']())
    historical(C['bound'],H,selection,C['config']())
    return selection


def fresh(C,census,selection,fit):
    bind_census(census,selection,fit)
    J['check_fit'](census,fit,selection['report'],C['bound'],{18,19},2<<30,512<<20)
    assert 0<=time.time()-census['recorded_unix_seconds']<90
    assert C['ref'](selection['report']['path'])==selection['report']
    assert selection['delivery256']['sampled_seconds']<=census['recorded_unix_seconds']
    assert min(fit['margins'].values())>=0


# Explicit immutable supplements to the already accepted v1014 observation.
# They do not alter its owner measurement or claim delivery/space was completed.
SUPPLEMENTED1014={'path':'/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1014/completion.json','sha256':'bf8aa68fbd768b528b92f2428d401908bf984d092d9011a9056dad555373c904'}
FAILURE256={'path':'/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/256-delivery-r2-failure-aa101df9-v1014-dec12-v1/failure.json','sha256':'536e9b6ead40e89c58bd985a2c4b9df94455b751d0caf3f6e7f8c1e533b5f969'}
CLOSED266={'path':'/var/lib/jetstreamer/horizon266-115161723-retained-private-verification-v1/verified-drain.json','sha256':'040ecd2d2f9ecf4c65ba9c1ab697b1dfe17d1cb0378d86ab79d397762ede1a47'}


def failed_delivery(report,cfg,fleet,docs,bound):
    ref=cfg.get('failure256')
    if ref is None:
        assert report==SUPPLEMENTED1014
        ref=FAILURE256
    assert ref==FAILURE256 and docs['completion'] is None
    row=bound(ref)
    assert row['schema']=='foundation-256-delivery-r2-failure-v1'
    assert row['pipeline_claim']==cfg['delivery256']['claim']
    assert row['admission']==docs['claim']['evidence'][0] and row['launch']==docs['claim']['evidence'][1]
    assert row['handoff']==docs['admission']['handoff']
    assert row['archive']==docs['admission']['archive'] and row['sidecar']==docs['admission']['sidecar']
    assert row['invocation_id']==docs['claim']['invocation_id']=='aa101df9e40c4467a671fe4e113de5f6'
    assert row['boot_id']==BOOT and type(row['exit_code']) is int and row['exit_code']==1
    assert row['physically_drained'] is row['identities_unchanged'] is row['full_playback_passed'] is True
    assert row['operation']=='CreateMultipartUpload' and row['error_code']=='AccessDenied' and row['remote_pair']=='missing'
    assert row['delivery_completed'] is row['publication_authorized'] is row['retirement_authorized'] is False
    assert row['delivery_receipts']==[] and ';b='+BOOT+';' in row['exit_cursor']
    own=row['owner']
    assert own['Id']==UPLOADER and own['InvocationID']==row['invocation_id']
    assert own['ActiveState']==own['SubState']=='failed' and own['Result']=='exit-code'
    assert own['MainPID']==own['ControlPID']=='0' and own['ControlGroup']==own['Job']==''
    assert own['ExecMainPID']==docs['launch']['owner']['MainPID'] and own['ExecMainStatus']=='1' and own['NRestarts']=='0'
    assert row['local_full_playback']['slots']==432000 and row['local_full_playback']['blocks']+row['local_full_playback']['skips']==432000
    sampled=fleet['unit_census'][UPLOADER]
    assert sampled['InvocationID']==own['InvocationID'] and sampled['ActiveState']=='failed'
    assert sampled['MainPID']=='0' and sampled['ControlGroup']==''
    remote=H_inventory(fleet)
    assert remote['state']=='missing'
    return ref


def H_inventory(fleet):
    H=runpy.run_path(str(HERE/'claim.py'))
    return H['inventory256'](fleet['inventory'])
