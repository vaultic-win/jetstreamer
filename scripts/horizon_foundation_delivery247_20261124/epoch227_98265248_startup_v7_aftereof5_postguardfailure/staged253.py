"""Verify staged E253 controls without changing the original E264 admission or E212 parent."""
from pathlib import Path
import re
import hashlib
import runpy
import time

HERE=Path(__file__).resolve().parent
Q=runpy.run_path(str(HERE/'qualified_release.py'))
D=Q['D']
pin=Q['pin']
V=Q['V']
I=Q['INCIDENT']
ORIGINAL=Q['arguments'](*Q['CONTROLS'])
BASE='f02589a53a2e79c8c2256eb74829df27c1c53e2a'
PRIVATE='3059499cd61d3c9e7cfbf2a0d111b0f59496d714'
RESTORED='cb0683afdea385845ad10a6348c067f9ed79ddae'
ROOT='tools/singleton211-launch/src/native262/foundation_roster'
MODULE=ROOT+'.rs'
ALIAS=ROOT+'_publication253_staged_v3.rs'
LEAF=ROOT+'/publication253_staged_v3.rs'
MODULE_SHA='a4f51ecb0ebcf67e8a72b98aceaf08bbb57d9e7a2cfa1faf858941926a60771c'
LEAF_SHA='552ff234a90ec6f732a58fd2fc2253d50a0320bb4a39e68d62c5640f10d5f629'
ROLES=('native','fleet')
KITS={k:V/('horizon253-staged-controls-dec13-v3-'+k) for k in ROLES}
STATE=V/'horizon253-staged-reader-delivery-dec13-v2'
UNIT='horizon-upload-253-staged-reader-dec13-v2.service'
NAMES=('native','fleet','release','native_drain','fleet_drain','registry')
PATHS=(*(KITS[k]/'accepted-build.json' for k in ROLES),KITS['native']/'native-roster-release.json',
       *(KITS[k]/'verified-drain.json' for k in ROLES),KITS['fleet']/'native-registry-tests.json')
COUNTS={'native':(354,256),'fleet':(724,75)}
ARTIFACT={'native':'horizon-native262-foundation-roster','fleet':'jetstreamer-r2'}
SELECTORS=['native262::foundation_roster::publication253_staged_v3::tests::exact_sync',
 'native262::foundation_roster::publication253_staged_v3::tests::exact_reader',
 'native262::foundation_roster::publication253_staged_v3::tests::committed_only',
 'native262::foundation_roster::publication253_staged_v3::tests::correct_sample',
 'native262::foundation_roster::publication253_staged_v3::tests::publisher_only',
 'native262::foundation_roster::publication253_staged_v3::tests::staged_only',
 'native262::foundation_roster::publication253_staged_v3::tests::exact_capacity',
 'native262::foundation_roster::publication253_staged_v3::tests::matched_playback',
 'native262::foundation_roster::publication253_staged_v3::tests::whole_readback',
 'native262::foundation_roster::publication253_staged_v3::tests::current_build',
 'native262::foundation_roster::publication253_staged_v3::tests::private_frame_rejects_wrong_origins_or_key_shapes',
 'native262::foundation_roster::publication253_staged_v3::tests::same_frame_handshake_is_directional',
 'native262::foundation_roster::publication253_staged_v3::tests::service_identity_requires_exact_sandbox',
 'native262::foundation_roster::publication253_staged_v3::tests::reader_login_and_trial',
 'native262::foundation_roster::publication253_staged_v3::tests::retained_history_rejects_swapped_invocations_and_foreign_archive',
 'native262::foundation_roster::publication253_staged_v3::tests::retained_history_matches_actual_sealed_metadata',
 'native262::foundation_roster::publication253_staged_v3::tests::staged_dispatch_exposes_no_create_abort_or_legacy_route',
 'native262::foundation_roster::publication253_staged_v3::tests::frame_errors_never_disclose_supplied_secrets']
LIB='libhorizon_singleton211_launch.d'


COPY=pin(V/'horizon253-staged-incident-dec13-v1/incident.json',I['INCIDENT']['sha256'])
COPY_SEAL=pin(Path(COPY['path']).with_name('deployment-seal-receipt.json'),
    '0fc16e8a890c1cd5203b69f076a5f43145065fc7a274fe08f2b5dd5ff5281b89')
AUDIT=Path(I['INCIDENT']['path']).parents[1]/'253-staged-controls-dec13-v3'
PREPARED=pin(AUDIT/'prepared-kits.json','a7388db0c690796d81c92f7f4399b2893f07f89a0c64cd6c7c54ef2815bc9b9a')
SEALED=pin(AUDIT/'sealed-kits.json','8ea95c9140384dcee4532b2ff342042dc5a954cc40e13218ea741f0e37415de1')
FAILED=pin(AUDIT.parent/'253-staged-controls-dec13-v2/failed-native.json',
    '7c2d6c94102dee3a7a8f566e27ffe0791eaedff493ffce20d8fd5b1c3f95e8c8')


def incident_fields(reader):
    assert reader(COPY)==reader(I['INCIDENT'])
    seal=reader(COPY_SEAL)
    assert seal['destination']==str(Path(COPY['path']).parent)
    assert seal['sealer_sha256']==Q['SEALER']
    assert seal['plan_sha256']=='94e01d0a340d38c124f38880fba774f61c6aaf95c2926ae192354a2a04a1952b'
    assert seal['members']==[dict(source=I['INCIDENT']['path'],name='incident.json',bytes=63134,
        mode='0400',sha256=COPY['sha256'])]
    assert seal['publication_authorized'] is seal['replay_launch_authorized'] is False
    failed=reader(FAILED)
    assert failed['iid']=='a866e429c29e432cb28ee28d571d1546'
    assert failed['accepted'] is failed['fleet_started'] is failed['delivery_started'] is False
    assert failed['reason']=='sealed namespace' and failed['physically_drained'] is True
    return failed['iid']


def arguments(original,values=None,claim=None,completion=None):
    Q['checked'](original)
    if values is None:
        assert claim is completion is None
        return original
    assert len(values)==len(set(values))==len(NAMES)
    assert not set(values).intersection(Q['CONTROLS']) and not set(values).intersection(Q['SUPERSEDED'])
    selected={k:pin(p,v) for k,p,v in zip(NAMES,PATHS,values,strict=True)}
    if claim is not None:
        selected['claim']=pin(STATE/'pipeline-claim.json',claim)
    if completion is not None:
        assert claim
        selected['completion']=pin(STATE/'completion.json',completion)
    return dict(original,staged=selected)


def checked(refs):
    if 'staged' not in refs:
        return Q['checked'](refs)
    pair=refs['staged']
    assert refs==arguments(ORIGINAL,[pair[n]['sha256'] for n in NAMES],
        pair.get('claim',{}).get('sha256'),pair.get('completion',{}).get('sha256'))
    return refs


def current(refs):
    checked(refs)
    return refs.get('staged',refs)


def expected(pair):
    return dict(native=pair['native'],collector=ORIGINAL['collector'],fleet=pair['fleet'])


def scalar(s,n):
    assert isinstance(s,str) and re.fullmatch('[0-9a-f]{'+str(n)+'}',s) and int(s,16)
    return s


def path(ref,where):
    assert ref==pin(where,ref['sha256'])
    return ref


def compiled(role,donor,record):
    # Every old depfile remains exact except the private roster and its new included module.
    assert role in ROLES and record['source_revision']==PRIVATE and donor['source_revision']==Q['PRIVATE']
    assert record['tests_passed'] is True and record['publication_authorized'] is False
    assert '0 failed;' in record['suite'] and 'FAILED' not in record['suite']
    prior=donor['per_depfile_source_hashes']
    extended={k:v|{MODULE:MODULE_SHA,LEAF:LEAF_SHA} if MODULE in v else v for k,v in prior.items()}
    assert {k for k,v in prior.items() if MODULE in v}==({LIB,'roster-tests.d'} if role=='native' else {LIB})
    assert record['per_depfile_source_hashes']==extended
    private={}
    for inputs in extended.values():
        D.merge(private,inputs)
    assert record['source_hashes']==private
    assert private==donor['source_hashes']|{MODULE:MODULE_SHA,LEAF:LEAF_SHA}
    tests=record['additional_exact_tests']
    assert set(tests)==set(donor['additional_exact_tests'])|(set(SELECTORS) if role=='native' else set())
    assert (len(private),len(tests))==COUNTS[role]
    for name,output in tests.items():
        assert output.splitlines().count('running 1 test')==1
        assert output.splitlines().count('test '+name+' ... ok')==1
        assert '1 passed; 0 failed; 0 ignored' in output and 'FAILED' not in output
    return private


def receipt(role,pair,record,reader,success):
    kit=KITS[role]
    unit='qa-foundation-'+kit.name.removeprefix('horizon')+'.service'
    path(record['artifact'],kit/'output'/ARTIFACT[role])
    path(record['native_build'],kit/'output/build.json')
    path(record['inputs'],kit/'sources.json')
    launch=reader(path(record['launch'],kit/'launch.json'))
    assert launch['admission']==record['admission']
    admitted=reader(path(launch['admission'],kit/'admission.json'))
    assert admitted['unit']==unit and admitted['roster_release']==ORIGINAL['release']
    assert admitted['publication_authorized'] is False
    assert admitted['source']==record['inputs'] and path(admitted['actor'],kit/'build.py')
    assert admitted['private_tmpfs_bytes']==1<<30
    assert admitted['duration_seconds']==(180 if role=='native' else 240)
    owner=launch['owner']
    assert owner['AllowedCPUs']=='8-11' and owner['MemoryMax']==str(6<<30) and owner['MemorySwapMax']=='0'
    assert owner['ControlGroup']=='/system.slice/'+unit and int(owner['MainPID'])>1
    iid=scalar(record['invocation_id'],32)
    cursor=record['pid1_success']
    assert cursor.startswith('s=') and owner['InvocationID']==iid
    assert reader(pair[role+'_drain'])==dict(unit=unit,invocation_id=iid,launch=record['launch'],
        build=record['native_build'],pid1_success=cursor,physically_drained=True,publication_authorized=False)
    if success:
        success(unit,iid,cursor,I['BOOT'])
    return iid


def published(original,prior,records,new):
    public=Q['published'](Q['plan_fields'](original,ORIGINAL),records,Q['prior_fields'](prior,original))
    assert len(public)==967 and ALIAS not in public and LEAF not in public
    private={}
    for role in ROLES:
        D.merge(private,compiled(role,records[role],new[role]))
    D.merge(private,records['collector']['source_hashes'])
    assert len(private)==899
    overlay=original['source_overlay']['paths']
    for name,digest in private.items():
        dest=ALIAS if name==MODULE else overlay.get(name,{}).get('compiled_copy',name)
        D.merge(public,{dest:digest})
    assert len(public)==969 and public[ALIAS]==MODULE_SHA and public[LEAF]==LEAF_SHA
    assert public[MODULE]!=MODULE_SHA
    return private,public


def sealed253(role,record,reader):
    kit=KITS[role]
    definition=reader(PREPARED)[role]
    sealed=reader(SEALED)[role]
    seal=path(sealed['seal'],kit/'deployment-seal-receipt.json')
    assert sealed==dict(definition,sealed=True,seal=seal)
    assert definition['unit']=='qa-foundation-'+kit.name.removeprefix('horizon')+'.service'
    assert definition['kit']==str(kit) and definition['published_revision']==RESTORED
    assert definition['source_revision']==record['source_revision']==PRIVATE
    assert definition['donor_acceptance']==ORIGINAL[role] and definition['admission_release']==ORIGINAL['release']
    assert definition['compiled_depfiles']==record['per_depfile_source_hashes']
    assert definition['cpus']==[8,9,10,11] and definition['siblings']==[72,73,74,75]
    assert definition['memory_bytes']==6<<30 and definition['evidence_bytes']==128<<20
    assert definition['maximum_seconds']==(180 if role=='native' else 240)
    tests=definition['additional_tests']
    assert [r['name'] for r in tests]==(SELECTORS if role=='native' else [])
    assert [r['name'] for r in tests if r['ignored']]==(SELECTORS[15:16] if role=='native' else [])
    return seal


def controls253(pair,reader,success=None,tip=None,ref=None):
    original=reader(ORIGINAL['plan'])
    records={role:reader(ORIGINAL[role]) for role in Q['ROLES']}
    new={role:reader(pair[role]) for role in ROLES}
    private,public=published(original,reader(Q['PRIOR']),records,new)
    iids={x['invocation_id'] for x in records.values()}
    assert len(iids)==3
    iids.add(incident_fields(reader))
    for role,record in new.items():
        sealed253(role,record,reader)
        iid=receipt(role,pair,record,reader,success)
        assert record['artifact']['sha256']!=records[role]['artifact']['sha256']
        assert iid not in iids
        iids.add(iid)
        if ref:
            assert ref(record['artifact']['path'])==record['artifact']
    a,b=new['native'],new['fleet']
    assert a['per_depfile_source_hashes'][LIB]==b['per_depfile_source_hashes'][LIB]
    assert reader(pair['release'])==dict(schema='foundation-private-verification-roster-release-v1',
        build=pair['native'],roster=a['artifact'],source_revision=PRIVATE,producer_admitted=False,
        publication_authorized=False)
    assert b['native_registry_test_prerequisite']==pair['registry']
    before=reader(records['fleet']['native_registry_test_prerequisite'])
    assert before['native_acceptance']==ORIGINAL['native'] and before['native_release']==ORIGINAL['release']
    required=before['selectors']+SELECTORS
    assert len(set(required))==len(required)==217 and set(required)<=a['additional_exact_tests'].keys()
    assert before['fleet_test_execution_claimed'] is False
    assert reader(pair['registry'])==dict(before,source_revision=PRIVATE,native_source_revision=PRIVATE,
        native_acceptance=pair['native'],native_launch=a['launch'],native_release=pair['release'],
        selectors=required,compiled_input_count=354)
    if tip:
        assert D.git('show','-s','--format=%P',PRIVATE).decode().strip()==BASE
        assert D.git('show','-s','--format=%P',RESTORED).decode().strip()==PRIVATE
        D.git('merge-base','--is-ancestor',RESTORED,tip)
        D.exact(PRIVATE,private)
        D.exact(RESTORED,public)
        D.exact(tip,public)
    return dict(controls=expected(pair),release=pair['release'],registry=pair['registry'],
        drains={r:pair[r+'_drain'] for r in ROLES},base=BASE,private=PRIVATE,restored=RESTORED,
        compiled_unique=len(private),published_paths=len(public),aliases=19,
        roster=a['artifact'],fleet=b['artifact'],sealed_incident=COPY,prior_failure=FAILED,
        prepared=PREPARED,sealed=SEALED,
        publication_authorized=False)


LAUNCH_EXEC='61790aa83770c10eb2268f03f65a3f78b8b2a6cf05ebf7d69aa34324c7a86522'
RELOAD_EXEC='5ef6a648b631bcb747fd0c92b6841b3a876674a7e4dc2ab5b056a50a1cb0d498'
LAUNCH_IID='c3bb745e256642c9a1d7aa581ce7c88f'
DISPATCHER='/var/lib/jetstreamer/horizon253-staged-controls-dec13-v3-native/output/horizon-native262-foundation-roster'
BOOKED='8d5a0cbe865f83843a7f31691b845d62c96f50ff382d67b631143faf97185b00'


def same_exec(actual,record):
    # The v1040 runtime view lost only PID1's embedded status suffix. Require
    # both complete fingerprints and the exact executable and submitted argv.
    before,after=record['ExecStart'],actual['ExecStart']
    assert record['MainPID']==actual['MainPID']=='1571588'
    assert record['InvocationID']==actual['InvocationID']==LAUNCH_IID
    assert hashlib.sha256(before.encode()).hexdigest()==LAUNCH_EXEC
    prefix='{ path='+DISPATCHER+' ; argv[]='+DISPATCHER+' --delivery253-staged-exec '+BOOKED+' ; ignore_errors=no ; '
    assert before.startswith(prefix) and after.startswith(prefix)
    if before!=after:
        assert hashlib.sha256(after.encode()).hexdigest()==RELOAD_EXEC
        assert after==before.replace('start_time=[Sun 2026-12-13 08:12:34 UTC]', 'start_time=[n/a]').replace('pid=1571588 ;','pid=0 ;')


def owner(actual,record,sampled=False):
    # Live systemd fields used here are the intersection of fleet and roster owner views.
    keys=('Id','InvocationID','MainPID','ControlGroup','ActiveState','SubState',
        'NRestarts','LoadState','Result')
    if not sampled:
        keys+=('AllowedCPUs','MemoryMax','MemorySwapMax')
    assert all(actual[k]==record[k] for k in keys)
    same_exec(actual,record)
    assert actual['Id']==UNIT and actual['ControlGroup']=='/system.slice/'+UNIT
    assert int(actual['MainPID'])>1 and actual['ActiveState']=='active' and actual['SubState']=='running'
    assert actual['NRestarts']=='0' and record['AllowedCPUs']=='48-51'
    assert record['MemoryMax']==str(32<<30) and record['MemorySwapMax']=='0'
    assert record['RuntimeMaxUSec']=='1d'


def delivery(pair,read):
    if 'claim' not in pair:
        assert 'completion' not in pair
        return None
    item=read(path(pair['claim'],STATE/'pipeline-claim.json'))
    booked,started=item['evidence']
    launch=read(path(started,STATE/'launch.json'))
    a=read(path(booked,STATE/'admission.json'))
    assert launch['schema']=='foundation-epoch253-staged-delivery-launch-v1'
    assert launch['admission']==booked and launch['argv']==a['argv']
    assert type(launch['process_start_ticks']) is int and launch['process_start_ticks']==28016816
    row=launch['owner']
    owner(row,row)
    iid=scalar(row['InvocationID'],32)
    assert item==dict(epoch=253,unit=UNIT,invocation_id=iid,phase='upload-readback',
        expected_exec_start=row['ExecStart'],evidence=[booked,started])
    assert a['schema']=='foundation-epoch253-staged-delivery-admission-v1' and a['epoch']==253 and a['unit']==UNIT
    assert a['ordinary_sync_admitted'] is True and a['archive_copy_bytes']==0
    assert a['archive_mutation_authorized'] is a['probe_create_authorized'] is a['retirement_authorized'] is False
    assert a['archive']['sha256']=='ad63c4e9ea49582709e43445ede92642e987771771f0c36f529456e7cb8d7ba8'
    assert a['archive']['identity']['length']==186952238666
    assert (a['cpus'],a['runtime'],a['memory'],a['evidence'])==('48-51',86400,32<<30,1<<30)
    h=a['retained_history']
    prior=read(I['INCIDENT'])['epochs']['253']
    assert h['schema']=='foundation-epoch253-staged-history-v2'
    assert h['prior_original_invocation']==prior['original_iid'] and h['prior_failed_invocation']==prior['replacement_iid']
    assert iid not in (prior['original_iid'],prior['replacement_iid'])
    assert h['evidence']['claim']==prior['registration'] and h['evidence']['incident']==I['INCIDENT']
    assert h['previous_owner_preserved'] is h['fresh_remote_readback_required'] is True
    assert h['sealed_incident']==COPY and h['incident_original_preserved'] is True
    assert h['new_owner_admitted'] is h['previous_delivery_completed'] is h['publication_authorized'] is False
    qual=a['qualification']
    assert qual==read(path(a['qualification_binding'],Path(a['census']['path']).with_name('qualification.json')))
    assert all(qual[k]==pair[k] for k in ('native','fleet','release'))
    assert qual['dispatcher']==read(pair['release'])['roster'] and qual['build_revision']==PRIVATE
    assert qual['overlay']==ALIAS and qual['overlay_sha256']==MODULE_SHA and qual['publication_authorized'] is False
    assert qual['reader_plan']==a['reader_plan']==pin(V/'horizon253-current-reader-preparation-v1/epoch-253-plan.json',
        '47d75c9a4178b0b606f317d8efd7682d54fc1bbfd48a04e8d1b240935d402dca')
    assert qual['uploader']==pin(V/'horizon296-publication-linked-build-v3/output/jetstreamer-r2',
        'b6206be8ae39dbc9fa0a8e2a8834d37e334adea3493dc3b079b267769b483254')
    assert 'argv[]={path} --delivery253-staged-exec {digest} ;'.format(
        path=qual['dispatcher']['path'],digest=booked['sha256']) in row['ExecStart']
    path(launch['reader_preflight'],STATE/'identity/proof.json')
    if 'completion' in pair:
        done=read(path(pair['completion'],STATE/'completion.json'))
        assert done['schema']=='foundation-epoch253-staged-delivery-completion-v1'
        assert done['epoch']==253 and done['launch']==started and done['invocation_id']==iid
        assert done['physically_drained'] is True and done['pid1_success'] and done['readback']
        assert done['local_retirement_authorized'] is done['publication_authorized'] is False
    return launch


def stage253(census,refs,reader):
    checked(refs)
    pair=refs.get('staged',{})
    launch=delivery(pair,reader)
    actual=census['owners'].get(UNIT)
    I['census_absent'](census)
    if launch is None or 'completion' in pair:
        assert actual is None
        return
    owner(actual['systemd'],launch['owner'])
    assert actual['process_start_ticks']==launch['process_start_ticks']
    # Staged capacity is already in protected space. The legacy evidence field belongs only to V1.
    cap=census['capacity']
    floor=cap['guard_floor_bytes']+cap['remaining_guard_growth_bytes']+cap['verification_handoff_disk_bytes']
    assert cap['required_disk_bytes']>=cap['protected_existing_disk_bytes']>=floor+(1<<30)
    assert cap['required_hard_memory_bytes']>=32<<30
    assert cap['disk_margin_bytes']==cap['available_disk_bytes']-cap['required_disk_bytes']
    assert 0<=actual['memory_current_bytes']<=32<<30


def sample(fleet,pair,reader):
    staged=[r for r in fleet['active'] if r['epoch']==253]
    if not staged:
        return None
    row,=staged
    launch=delivery(pair,reader)
    assert launch and row['phase']=='upload-readback' and row['ordinary_replay_claim'] is False
    assert row['expected_invocation_id']==launch['owner']['InvocationID']
    assert row['unit']==fleet['unit_census'][UNIT]
    assert row['live'] is True and row['grants_launch_or_publication_authority'] is False
    assert row['evidence']==reader(pair['claim'])['evidence'] and row in fleet['pipelines']
    owner(row['unit'],launch['owner'],sampled=True)
    return row


def report(reference,refs,reader,at=None):
    checked(refs)
    if 'staged' not in refs:
        return Q['report'](reference,refs,reader,at)
    pair=refs['staged']
    completion=reader(reference)
    if completion['controls']==Q['builds'](ORIGINAL):
        # E264 was sampled before the E253 build. The fresh roster still uses the staged-aware pair.
        return Q['report'](reference,ORIGINAL,reader,at)
    assert completion['controls']==expected(pair)
    config=reader(completion['configuration'])
    fleet=reader(completion['fleet'])
    row=sample(fleet,pair,reader)
    configured253(config,pair,row,reader)
    I['report_incident'](completion,reader,ORIGINAL['registration'],row)
    return Q['report_fields'](reference,ORIGINAL,completion,reader(completion['observer']),fleet,
        config,reader,time.time() if at is None else at,expected(pair),row)


def validate(refs,report_ref,tree,reader,ref,success):
    checked(refs)
    if 'staged' not in refs:
        return Q['validate'](refs,report_ref,tree,reader,ref,success)
    deadline=report(report_ref,refs,reader)
    old=Q['current_sources'](tree,ORIGINAL,reader,ref,success)
    pair=refs['staged']
    proof=controls253(pair,reader,success,old['checked_source'],ref)
    assert Q['origin']()==old['checked_source']
    delivery(pair,reader)
    return dict(proof,report=report_ref,deadline=deadline,original=old,staged=pair,
        checked_source=old['checked_source'])


def proof_fields(proof,refs,report_ref,reader):
    checked(refs)
    if 'staged' not in refs:
        return Q['proof_fields'](proof,refs,report_ref,reader)
    pair=refs['staged']
    when=Q['timestamp'](reader(reader(report_ref)['observer'])['recorded_at_utc'])
    deadline=report(report_ref,refs,reader,when)
    before=proof['original']
    assert Q['references'](before)==ORIGINAL
    Q['activation_proof'](before,ORIGINAL,report_ref,reader)
    assert proof==dict(controls253(pair,reader),report=report_ref,deadline=deadline,
        original=before,staged=pair,checked_source=before['checked_source'])
    return True


def check_fit(census,fit,report_ref,reader,cpus,ram,disk,refs):
    stage253(census,refs,reader)
    return Q['check_fit'](census,fit,report_ref,reader,cpus,ram,disk)


def configured253(config,pair,row,reader):
    """The sampled generation can precede a newly admitted or completed staged owner."""
    prior=reader(I['INCIDENT'])['epochs']['253']['registration']
    assert config['delivery253']=={'claim':prior}
    packet=config['staged_controls253']
    selected=packet['activation']
    shipment=selected['shipment']
    assert selected==dict(builds=expected(pair),release=pair['release'],base=BASE,private=PRIVATE,
        restored=RESTORED,shipment=shipment)
    if shipment:
        assert shipment==config['staged_delivery253']
        assert shipment['claim']==pair['claim']
        if shipment.get('completion'):
            assert shipment['completion']==pair['completion'] and row is None
            assert set(shipment)=={'claim','completion','deletion'}
            deletion=shipment['deletion']
            name=Path(deletion['path'])
            assert name.is_relative_to(AUDIT.parents[1]) and '..' not in name.parts
            path(deletion,name)
        else:
            assert set(shipment)=={'claim'} and row is not None
    else:
        assert row is None and not config.get('staged_delivery253')
    review=packet['review']
    assert review['builds']==expected(pair) and review['release']==pair['release']
    assert review['revision']==PRIVATE and review['alias']==ALIAS and review['alias_sha256']==MODULE_SHA
    assert review['dispatcher']==reader(pair['release'])['roster']
    assert review['prior_controls']==expected(ORIGINAL) and review['prior_release']==ORIGINAL['release']
    assert review['tip']==config['after264_evidence']['review']['tip'] and scalar(review['tip'],40)
    assert review['prior_registration']==ORIGINAL['registration'] and review['boot_id']==I['BOOT']
    assert set(review['controls'])==set(ROLES)
    receipts=review['receipts']
    assert len(receipts)==8 and receipts[:1]==[PREPARED] and receipts[2:5]==[I['INCIDENT'],COPY,COPY_SEAL]
    assert receipts[-1]==pair['registry']
    assert receipts[1]==SEALED
    assert all(r in config['evidence_additions']['253'] for r in receipts)
    prepared=reader(PREPARED)
    sealed=reader(receipts[1])
    for k in ROLES:
        kit=KITS[k]
        record=reader(pair[k])
        c=review['controls'][k]
        assert c==dict(acceptance=pair[k],drain=pair[k+'_drain'],build=record['native_build'],
            launch=record['launch'],admission=record['admission'],seal=path(c['seal'],kit/'deployment-seal-receipt.json'))
        assert sealed[k]==dict(prepared[k],seal=c['seal'],sealed=True)
        assert prepared[k]['plan'] in receipts[5:7] and path(prepared[k]['plan'],AUDIT/k/'deployment-plan.json')
        assert prepared[k]['compiled_depfiles']==record['per_depfile_source_hashes']
        assert all(r in config['evidence_additions']['253'] for r in c.values())
