"""Bind the complete E264 activation and E227 history to an E212 compiler generation."""
from pathlib import Path
import hashlib,json
import re
import runpy
import subprocess
import time

HERE=Path(__file__).resolve().parent
Q=runpy.run_path(str(HERE/'epoch227.py'))
D=Q['D']
pin=Q['pin']
timestamp=Q['timestamp']
V=Q['VAR']
ROLES=('native','collector','fleet')
KEYS=(*ROLES,'release',*[r+'_drain' for r in ROLES],'plan','handoff','registration')
BASE='26575f05128e3ef4df687677256a372072ca12c0'
PRIVATE='9b8cb171edcbdacb66ece9ee041805ba7198d6fd'
RESTORED='9d98a12c8c8f265944308b18154538ae3c030e5b'
DONOR='ca2f33677d20add4bfa7078834d1251d1aec7707'
DONOR_RESTORED='30a5134deb67e1504bfa009a3577687717b51eea'
ORIGINAL={r:V/('horizon264-114156709-controls-dec13-v1-'+r) for r in ROLES}
KITS={r:V/('horizon264-114156709-membership-controls-dec13-v3-'+r) for r in ('native','fleet')}
KITS['collector']=ORIGINAL['collector']
STATE=V/'horizon264-114156709-retained-disk-v1'
PRIOR=pin(STATE/'controls-plan.json','87693284b7e4fbcf57bdf61c7ef0f03b025af0891eed55acb78edaae78e3905e')
REGISTRATION=STATE/'cadence-registration.json'
OPERATOR=V/'horizon264-114156709-membership-incident-recovery-dec13-v2'
PLAN=OPERATOR/'controls-plan.json'
HANDOFF=OPERATOR/'qualified-controls-handoff.json'
UNIT='horizon-qualify-264-114156709-retained-disk-v1.service'
PROFILE=pin(STATE/'profile.json','32181df1e7e5ede8e8734421e221769acbe049bff10d9e5fec01b56ae09ba8e0')
ACTORS={'source_gate.py':'e80923465f08e7f87b9eaebcfd30ba158f2421517060e5a16b3e8093acb5184a',
        'peer_transition.py':'2ac2470d1a67870b34480ebf430db88116a64cd828af1bcce82924f72df84019',
        'peer_policy.py':'540e26b28e86b8c823f3ca8782a09f8d58d5c540679a885e1ba407d7c684b2e3',
        'peer_dispatch.py':'60ff92d85a5bb9f3e2894383f0a901b585579324308349b47c51433724dcd2ed',
        'peer227_dispatch.py':'de1f1a0702be4db629f5827b56c74e767e26b5f38e88eae5dff52154fa37c967',
        'account_controller.py':Q['PAIRS']['account_controller.py'][1]}
COUNTS={'native':(353,238),'collector':(159,381),'fleet':(723,75)}


COLLECTOR={'collector':'6f773fc0a7d934ae7f93a3dd0dcd1bea1dbaad13617c3594146dcb6288e23a35',
           'collector_drain':'cc82865cbba91d0fd52b2b4f7a674804d08bdcb59d1618c478256c65d898f0b8'}
SUPERSEDED={
    '31311105a3617028f02ca9f8e94525ab968c3793b57f5fc8c35db9b6b4009543',
    '40565f68689dec0c1c4fa1890a77745c8e0438874cb659257163233a678ca846',
    '8f3fdad6da629a50f85a2c5be02162dcc8cfc34666c568e73314e51b185ac762',
    'c09191a34bdec54ac9b6d20d5d0f069c83fdc3b5258f44b1aa9b9f22ed74a0fa',
    '64ebf987c3aed7c2fd10136b294642f25b78c5c963a8ba17280500c3f7dd0d36',
    '25c2c3d0ad8377cebe5a787cd26933a19123737b1b61854ebb5d19036b3aca27',
    'd4def48b88bec2db51ebfce9a9b062277bdb8f3de053f25f53d95b7b7ca89fa8',
    'db5222bc4add8d7fa9d3af38f1af5a3c153db96ae4a0f55de8c468628412e3fa',
    '93dfb658e3cdcd4219d413240737800c9dde02e6b85eeb890bc67128cbc9f71a',
    '48b942d264f34113a5dd648f60b0ae0fecd476a1d4860a38538e29b4aad2ab76',PRIOR['sha256']}
PREVIOUS_PAIR={'native': {'path': '/var/lib/jetstreamer/horizon264-114156709-membership-controls-dec13-v2-native/accepted-build.json', 'sha256': '25c2c3d0ad8377cebe5a787cd26933a19123737b1b61854ebb5d19036b3aca27'}, 'native_drain': {'path': '/var/lib/jetstreamer/horizon264-114156709-membership-controls-dec13-v2-native/verified-drain.json', 'sha256': 'db5222bc4add8d7fa9d3af38f1af5a3c153db96ae4a0f55de8c468628412e3fa'}, 'fleet': {'path': '/var/lib/jetstreamer/horizon264-114156709-membership-controls-dec13-v2-fleet/accepted-build.json', 'sha256': '93dfb658e3cdcd4219d413240737800c9dde02e6b85eeb890bc67128cbc9f71a'}, 'fleet_drain': {'path': '/var/lib/jetstreamer/horizon264-114156709-membership-controls-dec13-v2-fleet/verified-drain.json', 'sha256': '48b942d264f34113a5dd648f60b0ae0fecd476a1d4860a38538e29b4aad2ab76'}, 'release': {'path': '/var/lib/jetstreamer/horizon264-114156709-membership-controls-dec13-v2-native/native-roster-release.json', 'sha256': 'd4def48b88bec2db51ebfce9a9b062277bdb8f3de053f25f53d95b7b7ca89fa8'}, 'registry': {'path': '/var/lib/jetstreamer/horizon264-114156709-membership-controls-dec13-v2-fleet/native-registry-tests.json', 'sha256': '27672ec4a4773db64c7922176ee12d7a859218f4945d293d67b24f030bf1a9c2'}}
OVERLAY_SHA='618213cc1a019767545ecac16e65b7ba0e0e0209927019b5fab51a555a1d1c70'
ORIGINAL_ACTOR='7ea3a935d5ad841e46dcd797b8cb007e49dfd764c89c51fe1ab3b849ead370be'


CONTROLS=('71e9ec5e5a2c412860201a789e09621f9590663bc9b0ff52ce992c5f799b2ec5',
          '6f773fc0a7d934ae7f93a3dd0dcd1bea1dbaad13617c3594146dcb6288e23a35',
          '34aec553a4ec614ba754c7e49a2e7750b9e7d40b6ea9aad2ca582566ee912cdf',
          'd2085f883a7ff7e1a43b0da110c2dae917a970c8df8c407ed3553a26d46e386f',
          'aefbd82e976e331e7b512a3381a8fc3663d1b4c9a50f6895c7cc65f58bb05d07',
          'cc82865cbba91d0fd52b2b4f7a674804d08bdcb59d1618c478256c65d898f0b8',
          'd55bd15b5c585ed7219529ba0a32da76673bca4182450cf00f37906ded6281a6',
          '39c210c6b64f2684e50e051e2abb05c0b1439376b8cdefaacc70eed8b9839c82',
          '24ae7b88a937feb746c1226a723f74ad866e4144935c4d818d94b8ef1f3acdac',
          '0888d74a6cee9410198e675257cbba6754d9394f6f0606358df79be720ea4536')


def arguments(*digests):
    assert len(digests)==len(set(digests))==len(KEYS)
    assert digests==CONTROLS
    values=dict(zip(KEYS,digests,strict=True))
    legacy={k:x['sha256'] for k,x in Q['LINKS'].items()}
    assert COLLECTOR.items()<=values.items() and not SUPERSEDED.intersection(digests)
    assert not set(values.values()).intersection(legacy.values())
    result={r:pin(KITS[r]/'accepted-build.json',values[r]) for r in ROLES}
    result['release']=pin(KITS['native']/'native-roster-release.json',values['release'])
    for r in ROLES:
        result[r+'_drain']=pin(KITS[r]/'verified-drain.json',values[r+'_drain'])
    for key,path in [('plan',PLAN),('handoff',HANDOFF),('registration',REGISTRATION)]:
        result[key]=pin(path,values[key])
    return result


def checked(refs):
    assert refs==arguments(*(refs[k]['sha256'] for k in KEYS))
    return refs


PARENT,PAIRS,CONTROLLER,REPLAYS,origin,source,module,OBSERVATIONS=(Q[key] for key in (
    'PARENT','PAIRS','CONTROLLER','REPLAYS','origin','source','module','OBSERVATIONS'))
INCIDENT=runpy.run_path(str(HERE/'incident.py'))
PACKAGE='scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/'
ACTIVATION='scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_membership_v2/'
ALIAS=PACKAGE+'verify_private_membership_v4.py'
OPERATOR_DIGESTS={
    'launch.py':'26e71b725648a414daaecc1593f9af93d066c7c86e18a1e543e7c4692110bba9',
    'policy.py':'6b83bb4c5134f0daeb37f30c1875f3458cafd614b72e3f56ae5076db7da9dd9f',
    'finish.py':'451141ce246a92e3b879ebadd783860d42638afd3a98ba2e838ef1cd7fa97406',
    'prepare_verification.py':'5e08bc1e1a2cd4d8bd9d39f015d0458d4a81cd2d96ccdcbd26a9ce4de3e5c512',
    'source_gate.py':'6c452b91145e51d1b12bf001a9d5df9638ff26d53521f3be4d1208befbd4ada6'}
VERIFY=V/'horizon264-114156709-retained-private-verification-v1'
TERMINAL='epoch264-114156709-retained-disk-terminal-v1.service'
DISPATCH='foundation-264-114156709-retained-verification-dispatch-v1.service'
COLLECT='foundation-264-114156709-retained-verification-collect-v1.service'
PREFLIGHT=pin(STATE/'preflight.json','98c0e8d83820885bc3bb997390318ccb876c9868188f60044af2b104640a7bfc')
STARTUP=pin(STATE/'assets/disk_startup.py','b68987471270c0c96f30b65f93b7a5655aed6d3772b862bb5924c3f87e739082')
VERIFY_ACTOR=pin(VERIFY/'verify-private.py','4e1baa7c910abebea31a758caa90d1d82ce62089edc88218aceeb254fcabe2dd')
SEALER='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
PRIOR_CUT=pin(OBSERVATIONS/'horizon-foundation-seven-lane-v1035/completion.json',
        '8895dd125c800443a09d02c63600baeb48f58a10b63e58f34d37c20b58460e17')


def builds(refs):
    return {r:refs[r] for r in ROLES}


def selected(refs):
    return dict(builds=builds(refs),release=refs['release'],plan=refs['plan'],
        base=BASE,revision=PRIVATE,restored=RESTORED,dispatches={},closed={},
        handoff=refs['handoff'],registration=refs['registration'])


def candidate(refs,bound):
    checked(refs)
    release=bound(refs['release'])
    assert release==dict(schema='foundation-private-verification-roster-release-v1',build=refs['native'],
        roster=bound(refs['native'])['artifact'],source_revision=PRIVATE,producer_admitted=False,
        publication_authorized=False)
    return release


def references(proof):
    refs=dict(proof['controls'],release=proof['release'],**{k+'_drain':v for k,v in proof['drains'].items()},
        **{k:proof[k] for k in ('plan','handoff','registration')})
    checked(refs)
    assert set(proof['controls'])==set(proof['drains'])==set(ROLES)
    assert (proof['base'],proof['private'],proof['restored'])==(BASE,PRIVATE,RESTORED)
    assert (proof['compiled_unique'],proof['published_paths'],proof['aliases'])==(898,967,18)
    assert re.fullmatch('[a-f0-9]{40}',proof['checked_source'])
    assert proof['publication_authorized'] is False
    assert Q['references'](dict(proof['previous'],checked_source=proof['checked_source']))==Q['LINKS']
    assert 'checked_source' not in proof['previous']
    assert proof['incident']==INCIDENT['INCIDENT'] and proof['guard_drain']==INCIDENT['GUARDS']
    return refs


def plan_fields(plan,refs):
    checked(refs)
    assert plan['schema']=='foundation-264-114156709-membership-controls-plan-v2'
    assert plan['prior_plan']==PRIOR and plan['superseded_controls']==PREVIOUS_PAIR
    assert plan['source_gate']==pin(OPERATOR/'source_gate.py',OPERATOR_DIGESTS['source_gate.py'])
    assert plan['projector']==pin(STATE/'account_controller.py',ACTORS['account_controller.py'])
    assert (plan['base'],plan['source_revision'],plan['restored'])==(BASE,PRIVATE,RESTORED)
    assert plan['accepted_controls']==builds(refs) and plan['native_release']==refs['release']
    assert plan['control_drains']=={r:dict(acceptance=refs[r],drain=refs[r+'_drain']) for r in ROLES}
    assert plan['profile']==PROFILE and plan['publication_authorized'] is plan['replay_admitted'] is False
    overlay=plan['source_overlay']
    assert hashlib.sha256(json.dumps(overlay,sort_keys=True,separators=(',',':')).encode()).hexdigest()==OVERLAY_SHA
    assert len(overlay['paths'])==18 and len(overlay['retained_aliases'])==17
    assert overlay['paths'][PACKAGE+'verify_private.py']==dict(compiled_copy=ALIAS,compiled_sha256=VERIFY_ACTOR['sha256'])
    return overlay


def prior_fields(prior,plan):
    assert prior['schema']=='foundation-264-114156709-controls-plan-v1'
    assert prior['source_revision']==DONOR and prior['restored']==DONOR_RESTORED
    overlay=prior['source_overlay']
    assert hashlib.sha256(json.dumps(overlay,sort_keys=True,separators=(',',':')).encode()).hexdigest()=='72a460f882d55fe4485aa582506f524928057326de06e80dd12d7ea4789cbadc'
    assert len(overlay['paths'])==17 and len(overlay['retained'])==76
    assert prior['profile']==plan['profile'] and prior['projector']==plan['projector']
    assert prior['collector']==plan['collector']
    assert prior['accepted_controls']['collector']==plan['accepted_controls']['collector']
    assert prior['control_drains']['collector']==plan['control_drains']['collector']
    assert prior['publication_authorized'] is prior['replay_admitted'] is False
    return overlay


def registration_fields(reg):
    assert reg['unit']==UNIT and reg['profile']==PROFILE
    assert (reg['kind'],reg['epoch'])==('epoch264-private-114156709-retained-disk-window',264)
    assert (reg['bootstrap_slot'],reg['first_replay_slot'],reg['target_slot'],reg['terminal_slot'])==(114128536,114128537,114156709,114156709)
    assert reg['remote_mutations'] is reg['r2_mutations'] is reg['canonical_epoch_publication_authorized'] is False
    assert reg['launched'] is reg['entry_replay_requested'] is True
    assert re.fullmatch('[0-9a-f]{32}',reg['invocation_id']) and int(reg['invocation_id'],16)
    assert reg['schema']=='jetstreamer-historical-performance-launch-receipt-v1'
    assert reg['run_root']=='/home/ubuntu/.jetstreamer-private/qualification-264-114156709-retained-v1'
    assert type(reg['main_pid']) is int and reg['main_pid']>1
    assert type(reg['process_start_ticks']) is int and reg['process_start_ticks']>0


def qualified_next(plan,refs,reader,success,boot,selectors):
    compiled={}
    previous_plan=reader(PRIOR)
    prior_fields(previous_plan,plan)
    invocations={reader(previous_plan['accepted_controls'][role])['invocation_id'] for role in ('native','fleet')}
    assert len(invocations)==2
    for role,(paths,count) in COUNTS.items():
        accepted=reader(refs[role])
        assert plan['accepted_controls'][role]==refs[role]
        assert accepted['tests_passed'] is True and accepted['publication_authorized'] is False
        assert accepted['source_revision']==(DONOR if role=='collector' else PRIVATE)
        assert len(accepted['additional_exact_tests'])==count
        if role!='collector':
            old=reader(previous_plan['accepted_controls'][role])
            assert old['source_revision']==DONOR and old['source_hashes'].keys()==accepted['source_hashes'].keys()
            changed={path for path,digest in old['source_hashes'].items() if accepted['source_hashes'][path]!=digest}
            assert changed==set(plan['source_overlay']['changes'])
            required=set(old['additional_exact_tests'])|(set(selectors) if role=='native' else set())
            assert required==set(accepted['additional_exact_tests'])
            for path in changed:
                assert accepted['source_hashes'][path]==plan['source_overlay']['paths'][path]['compiled_sha256']
        assert len(accepted['source_hashes'])==paths
        review=plan['control_drains'][role]
        assert review==dict(acceptance=refs[role],drain=refs[role+'_drain'])
        drain=reader(review['drain'])
        assert drain['physically_drained'] is True and drain['publication_authorized'] is False
        launch=reader(accepted['launch'])
        assert launch['owner']['InvocationID']==accepted['invocation_id']==drain['invocation_id']
        assert accepted['invocation_id'] not in invocations and drain['build']==accepted['native_build']
        invocations.add(accepted['invocation_id'])
        assert drain['launch']==accepted['launch'] and drain['pid1_success']==accepted['pid1_success']
        unit=reader(launch['admission'])['unit']
        assert unit==drain['unit']=='qa-foundation-'+KITS[role].name.removeprefix('horizon')+'.service'
        success(unit,accepted['invocation_id'],accepted['pid1_success'],boot)
        D.merge(compiled,accepted['source_hashes'])
    assert len(compiled)==898
    native=reader(refs['native'])
    fleet=reader(refs['fleet'])
    lib='libhorizon_singleton211_launch.d'
    assert native['per_depfile_source_hashes'][lib]==fleet['per_depfile_source_hashes'][lib]
    previous=reader(reader(previous_plan['accepted_controls']['fleet'])['native_registry_test_prerequisite'])
    assert previous['native_acceptance']==previous_plan['accepted_controls']['native']
    assert previous['native_release']==previous_plan['native_release']
    registry=fleet['native_registry_test_prerequisite']
    assert registry==pin(KITS['fleet']/'native-registry-tests.json',registry['sha256'])
    assert selectors==plan['source_overlay']['required_tests']
    required=previous['selectors']+selectors
    assert len(previous['selectors'])==195 and len(required)==len(set(required))==199
    assert set(required)<=native['additional_exact_tests'].keys()
    assert reader(registry)==dict(previous,source_revision=PRIVATE,native_source_revision=PRIVATE,
        native_acceptance=refs['native'],native_launch=native['launch'],native_release=refs['release'],
        selectors=required,compiled_input_count=353,fleet_test_execution_claimed=False)
    assert len(invocations)==5
    return registry


def stage264(census,expected,reader):
    # FIRST_HOURLY populates the registration dynamically from the live replay.
    active=census.get('active_hourly_264_registration')
    service=census['owners'].get(UNIT)
    assert service is not None and active is not None
    assert active==expected and expected
    row=reader(active)
    registration_fields(row)
    manager=service['systemd']
    assert manager['Id']==UNIT and manager['ActiveState']=='active'
    assert manager['ControlGroup']=='/system.slice/'+UNIT
    assert manager['InvocationID']==row['invocation_id'] and manager['MainPID']==str(row['main_pid'])
    assert service['process_start_ticks']==row['process_start_ticks']


def failed_peers(refs,event):
    assert set(event['epochs'])=={'212','227','229','231','253'}
    assert event['all_interrupted_drained'] is True and event['verification_accepted'] is False
    assert event['guard_drain']==INCIDENT['GUARDS'] and event['boot_id']==INCIDENT['BOOT']
    assert event['publication_authorized'] is False and event['reclaimed_bytes']==0
    return dict(schema='foundation-264-114156709-failed-peer-absence-v1',
        incident=INCIDENT['INCIDENT'],guard_drain=INCIDENT['GUARDS'],controls_plan=refs['plan'],
        controls=builds(refs),retained_registrations={e:r['registration'] for e,r in event['epochs'].items()},
        peer_completion_credit=False,verification_accepted=False,reclaimed_bytes=0,publication_authorized=False)


def seal_fields(seal,directory,members):
    assert seal['destination']==str(directory) and seal['sealer_sha256']==SEALER
    assert seal['publication_authorized'] is seal['replay_launch_authorized'] is False
    assert len(members)==len(seal['members'])
    assert {m['name']:m['sha256'] for m in seal['members']}==members


def activation_fields(refs,plan,read,ref):
    handoff=read(refs['handoff'])
    assert handoff['schema']=='foundation-264-114156709-membership-incident-recovery-handoff-v2'
    assert handoff['corrected_controls_restored']==RESTORED and handoff['original_controls_plan']==PRIOR
    assert handoff['publication_authorized'] is handoff['producer_admitted'] is False
    revision=handoff['source_revision']
    assert revision==plan['operator_revision']
    assert re.fullmatch('[0-9a-f]{40}',revision) and revision not in (BASE,PRIVATE,RESTORED)
    rr=handoff['release']
    assert rr==pin(STATE/f"dispatch-release-{rr['sha256']}.json",rr['sha256'])
    release=read(rr)
    assert release['boot_id']==INCIDENT['BOOT'] and release['operator_revision']==revision
    assert release['schema']=='foundation-epoch264-114156709-retained-dispatch-release-v1'
    assert release['publication_authorized'] is release['admission_issued'] is False
    assert handoff['controls_plan']==release['controls_plan']==refs['plan']
    assert handoff['peer_bindings']==release['peer_bindings']==failed_peers(refs,read(INCIDENT['INCIDENT']))
    assert release['native_builds']==dict(roster=refs['native'],collector=refs['collector'],fleet=refs['fleet'])
    assert release['roster']==plan['roster'] and release['fleet']==plan['fleet']
    assert release['retained264_114156709']==dict(collector=plan['collector'],profile=PROFILE,preflight=PREFLIGHT,
        startup=STARTUP,launcher=pin(OPERATOR/'launch.py',OPERATOR_DIGESTS['launch.py']))
    check=handoff['check']
    assert check['startup_scope_verified'] is True and check['mounts']==7
    assert check['admission_issued'] is check['worker_started'] is False
    assert check['rejected_changed_inputs']==['unit','profile','minimum_free_bytes','maximum_root_physical_bytes','node_sha256','argv']
    installation,scope,sealed=(handoff[k] for k in ('installation','scope','verification_seal'))
    assert (installation,scope,sealed)==tuple(ref(VERIFY/n) for n in (
        'installation.json','dispatch-scope.json','deployment-seal-receipt.json'))
    control=read(scope)
    assert control['schema']=='foundation-epoch264-114156709-private-verification-scope-v1'
    assert control['actor']==VERIFY_ACTOR==ref(VERIFY/'verify-private.py')
    assert control['actor_revision']==revision and control['actor_source']==ALIAS
    assert control['guarded_replay_profile']==PROFILE and control['roster_release']==rr
    assert control['producer']==UNIT and control['verification_roster']==refs['native']
    assert control['handback_unit']==DISPATCH and control['collection_unit']==COLLECT
    assert control['publication_authorized'] is False
    assert control['phases']==dict(full_poh=dict(positions=28173,blocks=26800,skips=1373),
                                   strict_overlap=dict(positions=20740,blocks=19700,skips=1040))
    units={n:ref(VERIFY/n) for n in (DISPATCH,COLLECT)}
    assert read(installation)==dict(scope=scope,actor=VERIFY_ACTOR,units=units,source_revision=revision,
                                    publication_authorized=False,admission_issued=False)
    assert (control['runtime_seconds'],control['memory_bytes'],control['verifier_cpus'])==(11100,16<<30,[28,29])
    local=ref(VERIFY/'source_gate.py')
    assert local==pin(VERIFY/'source_gate.py',OPERATOR_DIGESTS['source_gate.py'])
    seal_fields(read(sealed),VERIFY,{Path(v['path']).name:v['sha256'] for v in (scope,VERIFY_ACTOR,local,*units.values())})
    operator_seal=ref(OPERATOR/'deployment-seal-receipt.json')
    seal_fields(read(operator_seal),OPERATOR,OPERATOR_DIGESTS)
    for name,digest in OPERATOR_DIGESTS.items():
        assert ref(OPERATOR/name)==pin(OPERATOR/name,digest)
    watcher=ref(STATE/'terminal-watcher.json')
    observed=read(watcher)
    assert observed['schema']=='foundation-epoch264-hourly-terminal-watcher-v1'
    assert observed['unit']==TERMINAL and observed['registration']==refs['registration']
    assert observed['artifact']==plan['collector'] and observed['private_verification_installed']==installation
    assert observed['publication_authorized'] is False
    owner=observed['watcher']
    assert owner['ActiveState']=='active' and owner['OnSuccess']==DISPATCH
    assert owner['AllowedCPUs']=='35' and owner['MemoryMax']==str(2<<30) and owner['MemorySwapMax']=='0'
    reg=read(refs['registration'])
    registration_fields(reg)
    assert re.fullmatch('[0-9a-f]{32}',owner['InvocationID']) and int(owner['InvocationID'],16)
    assert owner['InvocationID']!=reg['invocation_id'] and int(owner['MainPID'])>1
    assert reg['admission']==ref(STATE/'admission.json')
    admission=read(reg['admission'])
    assert admission['schema']=='foundation-epoch264-focused-admission-v1'
    assert admission['admitted'] is True and admission['publication_authorized'] is False
    assert admission['profile']==PROFILE and admission['preflight']==PREFLIGHT
    assert (admission['epoch'],admission['first_slot'],admission['last_slot'])==(264,114128537,114156709)
    quote=read(admission['roster'])
    prior=quote['completion']
    assert prior==PRIOR_CUT
    assert quote['capacity']['candidate_total_memory_bytes']==(163<<30)+(512<<20)
    old=read(prior)
    assert old['controls']==Q['BUILDS'] and quote['fleet']==old['fleet'] and quote['observer']==old['observer']
    assert admission['fit']['postcut_incident']==dict(incident=INCIDENT['INCIDENT'],postcut_completion=prior,
        postcut_observer=old['observer'],postcut_fleet=old['fleet'],peer_completion_credit=False)
    assert admission['fit']['controller227'] is None
    INCIDENT['census_absent'](quote)
    return dict(operator_revision=revision,operator_seal=operator_seal,installation=installation,
                scope=scope,producer_release=rr,watcher=watcher,postcut=prior)


def published(overlay,records,original):
    private={}
    for role in ROLES:
        D.merge(private,records[role]['source_hashes'])
    assert len(private)==898
    public=dict(original['retained'])
    D.merge(public,overlay['retained_aliases'])
    D.merge(public,{PACKAGE+'verify_private.py':ORIGINAL_ACTOR})
    for name,digest in private.items():
        dest=overlay['paths'].get(name,{}).get('compiled_copy',name)
        D.merge(public,{dest:digest})
    assert len(public)==967 and public[ALIAS]==VERIFY_ACTOR['sha256']
    return public


def source_proof(tip,refs,bound,ref,success):
    checked(refs)
    previous=Q['source_proof'](tip,Q['LINKS'],bound,ref,success)
    assert previous.pop('checked_source')==tip
    D.git('merge-base','--is-ancestor',RESTORED,tip)
    for name,digest in ACTORS.items():
        assert ref(STATE/name)==pin(STATE/name,digest)
    for name,digest in OPERATOR_DIGESTS.items():
        assert ref(OPERATOR/name)==pin(OPERATOR/name,digest)
    gate=runpy.run_path(str(OPERATOR/'source_gate.py'))
    plan=gate['controls'](refs['plan'],bound,ref)
    overlay=plan_fields(plan,refs)
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert boot==INCIDENT['BOOT']
    registry=qualified_next(plan,refs,bound,success,boot,gate['SELECTORS'])
    assert candidate(refs,bound)['roster']==plan['roster']
    assert ref(STATE/'preflight.json')==PREFLIGHT and ref(STATE/'profile.json')==PROFILE
    details=activation_fields(refs,plan,bound,ref)
    revision=details['operator_revision']
    D.git('merge-base','--is-ancestor',RESTORED,revision)
    D.git('merge-base','--is-ancestor',revision,tip)
    actors={ACTIVATION+k:v for k,v in OPERATOR_DIGESTS.items()}
    D.exact(revision,actors)
    D.exact(tip,actors)
    D.exact(tip,published(overlay,{r:bound(refs[r]) for r in ROLES},prior_fields(bound(PRIOR),plan)))
    proof=dict(private=PRIVATE,base=BASE,restored=RESTORED,checked_source=tip,registry=registry,
        controls=builds(refs),drains={r:refs[r+'_drain'] for r in ROLES},release=refs['release'],
        plan=refs['plan'],handoff=refs['handoff'],registration=refs['registration'],activation=details,
        previous=previous,aliases=18,compiled_unique=898,published_paths=967,incident=INCIDENT['INCIDENT'],
        guard_drain=INCIDENT['GUARDS'],publication_authorized=False)
    assert references(proof)==refs
    return proof

def current_sources(repo,refs,bound,ref,success):
    tip=origin()
    assert subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(repo),
                  '-C',str(repo),'rev-parse','refs/remotes/origin/account-updates^{commit}']).decode().strip()==tip
    proof=source_proof(tip,refs,bound,ref,success)
    assert origin()==tip
    return proof


def owner_fields(reference,registration,fleet,observer,staged_row=None):
    registration_fields(registration)
    assert reference==pin(REGISTRATION,reference['sha256'])
    rows=list(fleet['active'])
    if staged_row is not None:
        assert staged_row['epoch']==253 and staged_row['phase']=='upload-readback'
        rows.remove(staged_row)
    item,=rows
    assert item['epoch']==264
    assert reference==pin(item['launch_receipt'],item['launch_receipt_sha256'])
    row=item['producer']
    assert row==fleet['unit_census'][UNIT]
    assert row['Id']==UNIT and row['InvocationID']==registration['invocation_id']
    assert row['MainPID']==str(registration['main_pid'])
    assert row['ActiveState']=='active' and row['SubState']=='running' and row['NRestarts']=='0'
    observed,=[s for s in observer['diagnostic_replays'] if s['range']=='264-264']
    assert observed['producer_unit']==UNIT and observed['expected_producer_invocation_id']==registration['invocation_id']
    assert observed['status']=='observed'


def report_fields(reference,refs,completion,observer,fleet,config,read,now,top=None,staged_row=None,closed264=None):
    checked(refs)
    path=Path(reference['path'])
    assert reference==pin(path,reference['sha256'])
    match=re.fullmatch(r'horizon-foundation-seven-lane-v([1-9][0-9]+)',path.parent.name)
    assert path.parent.parent==OBSERVATIONS and path.name=='completion.json' and match and int(match[1])>=1036
    assert completion['controls']==(top or builds(refs))=={key:config[key+'_acceptance'] for key in ROLES}
    assert completion['configuration']['path']==str(path.with_name('reporting-config.json'))
    assert completion['observer']['path']==str(OBSERVATIONS/f'horizon-resume-observer-20261120-v{match[1]}.json')
    assert completion['fleet']['path']==str(path.with_name('fleet.json'))
    assert (fleet['observer_receipt'],fleet['observer_sha256'])==(completion['observer']['path'],completion['observer']['sha256'])
    assert (fleet['first_epoch'],fleet['last_epoch'])==(201,300)
    assert fleet['sampled_at_utc']==observer['recorded_at_utc'] and fleet['publication_authorized'] is False
    prior=config['after229_dispatches']
    old_plan=read(Q['PLAN'])
    assert prior['builds']==prior['activation']['builds']==old_plan['prior_controls']['builds']
    assert prior['review']['release']==old_plan['prior_controls']['release']
    assert prior['review']['build']=='137005b5d119a094697f2d06bbfde1a354d8e09f'
    assert prior['review']['restored']=='8302d1af7ccecca5f2a3a4a92916a0bcd73bd287'
    old=config['after227_controls']
    assert old['builds']==Q['BUILDS'] and old['release']==Q['RELEASE']
    assert old['overlay']==old_plan['source_overlay'] and old['registration']==Q['REGISTRATION']
    assert config['after227_dispatches']==Q['PEERS'] and config['after227_evidence']['activation']['installation']==Q['INSTALL']
    plan=read(refs['plan'])
    overlay=plan_fields(plan,refs)
    assert config['after264_controls']==dict(builds=builds(refs),release=refs['release'],registration=refs['registration'],overlay=overlay)
    assert config['after264_dispatches']=={} and config['live_diagnostics']['264']==refs['registration']
    assert config['verification_states']['264']==str(VERIFY)
    meta=config['after264_evidence']
    assert meta['activation']==selected(refs)
    review=meta['review']
    assert (review['plan'],review['release'],review['builds'])==(refs['plan'],refs['release'],builds(refs))
    assert (review['build'],review['restored'],review['boot'])==(PRIVATE,RESTORED,INCIDENT['BOOT'])
    assert review['controls']==plan['control_drains'] and review['overlay']==overlay
    assert (review['compiled_paths'],review['published_paths'])==(898,967)
    history=review['prior_controls']
    middle=review['intermediate_controls']
    assert middle['revision']=='d01c3b54032e4b3391e9e57e9e9d99bb15ad79ad'
    assert middle['operator_released'] is middle['producer_credit'] is False
    assert PREVIOUS_PAIR.items()<=middle['receipts'].items()
    assert history['plan']==PRIOR and review['operator_revision']==plan['operator_revision']
    original=read(PRIOR)
    assert history['overlay']==prior_fields(original,plan)
    assert history['controls']==original['control_drains'] and history['builds']==original['accepted_controls']
    assert history['release']==original['native_release'] and history['build']==DONOR and history['restored']==DONOR_RESTORED
    assert (history['compiled_paths'],history['published_paths'])==(898,964)
    assert review['registry']==read(refs['fleet'])['native_registry_test_prerequisite']
    assert review['artifacts']=={k:plan['roster' if k=='native' else k] for k in ROLES}
    assert set(meta['receipts'])=={'264'}
    record=meta['receipts']['264']
    handoff=read(refs['handoff'])
    assert handoff['peer_bindings']==failed_peers(refs,read(INCIDENT['INCIDENT']))
    assert handoff['controls_plan']==refs['plan'] and record['handoff']==refs['handoff']
    assert record['epoch']=='264' and record['registration']==refs['registration']
    assert record['profile']==PROFILE and record['preflight']==PREFLIGHT and record['producer_release']==handoff['release']
    assert record['installation']==handoff['installation'] and record['scope']==record['worker_scope']==handoff['scope']
    assert record['operator_revision']==handoff['source_revision'] and record['watcher']==pin(STATE/'terminal-watcher.json',record['watcher']['sha256'])
    assert read(record['watcher'])['registration']==refs['registration']
    assert all(r in record['evidence'] and r in config['evidence_additions']['264'] for r in (
        refs['handoff'],refs['registration'],record['watcher'],INCIDENT['INCIDENT'],INCIDENT['GUARDS']))
    if closed264 is None:
        owner_fields(refs['registration'],read(refs['registration']),fleet,observer,staged_row)
    else:
        assert int(match[1])>=1044
        helper=runpy.run_path(str(HERE/'post264.py'))
        assert closed264==helper['report_owner'](refs['registration'],read(refs['registration']),fleet,observer,config,read,staged_row)
    cadence=observer['cadence']
    assert cadence['observation_reason']=='routine' and cadence['routine_minimum_interval_enforced'] is True
    assert cadence['minimum_interval_seconds']==1800
    start=timestamp(observer['recorded_at_utc'])
    deadline=cadence['next_routine_observation_not_before_utc']
    assert timestamp('2026-12-13T07:25:54Z')<=start<=now<timestamp(deadline)==start+1800
    return deadline


def report(reference,links,bound,at=None):
    completion=bound(reference)
    INCIDENT['report_incident'](completion,bound,links['registration'])
    return report_fields(reference,links,completion,bound(completion['observer']),bound(completion['fleet']),
                         bound(completion['configuration']),bound,time.time() if at is None else at)


def validate(references,report_ref,tree,bound,ref,success):
    deadline=report(report_ref,references,bound)
    controls=current_sources(tree,references,bound,ref,success)
    release=candidate(references,bound)
    assert release['roster']==ref(release['roster']['path'])
    return dict(controls,report=report_ref,roster=release['roster'],deadline=deadline)


def proof_fields(proof,refs,report_ref,reader):
    completion=reader(report_ref)
    when=timestamp(reader(completion['observer'])['recorded_at_utc'])
    deadline=report(report_ref,refs,reader,when)
    assert proof['report']==report_ref and proof['deadline']==deadline
    assert references(proof)==refs
    assert proof['roster']==candidate(refs,reader)['roster']
    return activation_proof(proof,refs,report_ref,reader)


def activation_proof(proof,refs,report_ref,reader):
    completion=reader(report_ref)
    assert references(proof)==refs
    assert proof['registry']==reader(refs['fleet'])['native_registry_test_prerequisite']
    handoff=reader(refs['handoff'])
    active=proof['activation']
    assert active['scope']==handoff['scope'] and active['producer_release']==handoff['release']
    assert active['installation']==handoff['installation'] and active['operator_revision']==handoff['source_revision']
    assert active['postcut']==PRIOR_CUT
    assert active['watcher']==reader(completion['configuration'])['after264_evidence']['receipts']['264']['watcher']
    assert reader(active['watcher'])['registration']==refs['registration']
    return True


def check_fit(census,fit,report_ref,bound,cpus,ram,disk):
    completion=bound(report_ref)
    config=bound(completion['configuration'])
    expected=config['after264_controls']['registration']
    assert expected==arguments(*CONTROLS)['registration']
    stage264(census,expected,bound)
    return runpy.run_path(str(HERE/'reconcile.py'))['reconcile'](census,fit,report_ref,bound,cpus,ram,disk)
