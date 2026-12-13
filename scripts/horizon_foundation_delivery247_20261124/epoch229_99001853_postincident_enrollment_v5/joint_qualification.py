"""Exact dependency, test, deployment, admission and PID 1 gate for the E231 and E229 triple."""
from hashlib import sha256
from pathlib import Path
import json
import runpy

if not __debug__:raise RuntimeError('Assertions required')
HERE=Path(__file__).resolve().parent
if 'P' not in globals():
    P=runpy.run_path(str(HERE.with_name('epoch227_98265248_combined_controls_v1')/'qualification.py'))
D=P['D']
PIN,exact,merge,ROLES,DEPFILES,LIB=(D[k] for k in ('pin','exact','merge','ROLES','DEPFILES','LIB'))
sha=lambda data:sha256(data).hexdigest()
encode=P['encode']
V=Path('/var/lib/jetstreamer')
AUDIT=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
BASE=AUDIT/'229-99001853-joint-controls-after227-dec13-v5b'
PREFIX='horizon229-99001853-joint-controls-after227-dec13-v5b-'
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation229-99001853-production-after227-private-dec13-v5b-root')
KIT_SCHEMA='foundation-229-99001853-after227-joint-controls-contract-v5'
SCHEMA='foundation-229-99001853-after227-qualified-controls-v5'
POLICY='foundation-229-99001853-after231-source-policy-v5'
KEYS=P['KEYS']|{'retained227_controls'}
PREVIOUS=('37bd5a1c3447f12e3bb20b0a7eefe9d75e80256b','59ae57f4e689415471f171ed5345bc65149a3c19',
          'dcc50c16cf295830353815d39f7df87e8bf0f66e')
COUNTS={'native':(387,336),'collector':(179,460),'fleet':(756,92)}
UNIQUE=947
PUBLISHED=1070
PREFLIGHT=PIN(V/'horizon231-99958116-retained-runtime-dec13-v2/preflight.json','65fb085f2bc9eae936fa420fc0b9d6be322392e548bdc3c151d4de870bc64e2f')
ACTOR=PIN(V/'horizon231-99958116-actor-rehearsal-retry-dec13-v3/accepted-actor.json','3070b24df3896994e3b025f4e2f1d54ce5013264153fe8f16ea4794476431d42')
NAME='scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment_dec13/verify_private.py'


ALIAS=NAME.removesuffix('.py')+'_after231_retained229_v5_dec13.py'
ORIGINAL='b58af55bd1a23e9e59a3af3cb26de4ad4dd2b19b4f96b982cff87405e473b5cc'
NAME227='scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_after231_229_dec13/dispatch.py'
EXTRA227=dict(name='native262::foundation_roster::verification_handoff::tests::retained227_after231_229_preserves_both_original_workers_and_collectors',ignored=False)
NAME229='scripts/horizon_foundation_delivery247_20261124/epoch229_99001853_postincident_enrollment_v5/verify_private.py'
PARENT229=PIN(V/'horizon229-99001853-parent-rehearsal-dec13-v5/verified-drain.json','72fe87e62f71f024260a3975f8c1a6c4b2a484ff7b8848cd58563751671aa2d9')
PREFLIGHT229=PIN(V/'horizon229-99001853-retained-disk-v5/preflight.json','4e8dc9038c1e041eb8747d8d68f5a86b9ad956069ac736a76e7c7ce6b330aff4')
PROFILE229=PIN(V/'horizon229-99001853-retained-disk-v5/profile.json','19c7f6f5d6b8cab3aecf8ec1f3e3910b1d0789d9addd7fbabdb41d5afcae86c1')
QUAL227=PIN(P['BASE']/'qualified-controls.json','e3baf50458624ce00e8838360167de9850d8b00cf88c8d9492088515436dd01d')


ENTRY=AUDIT/'229-99001853-joint-controls-after227-dec13-v5'
FAILURE=dict(path=str(ENTRY/'failed-native-f7adeb38/failure.json'),
             sha256='ee7fab95fe3b2db2dceaca9f0681b624b21e43adf5d5f9c3a9bd059241d67a55')
BASE_REV='50de01e35ac90eed793326b102e9767fd48a934f'
PRIVATE_REV='624db48629b5c878ec88e8c446ce28f48d895694'
RESTORED_REV='ef72a040f8242e2cd9f5e42e5f7deedcfff88b67'
ROOT='tools/singleton211-launch/src/native262/foundation_roster/'
FIXES={
    91656907:'f6cbfe98646a1ca0fb11c82715e44001b01463b163672a9705f23f268f2871a6',
    91664048:'187a46ae07d2d948fd26725ccd1b2c66806b16a70affb6608b3ada2c078a53f2',
    91671049:'33e97eeee22fb15d22ecb1a3c66922fbc64a2bc60e0876f0c665765803473181',
    91677935:'90c3b929bec96cb85ed901f53dd6434c2e8dc7f5fbb6a440813955a3f16e5c48',
}
REPAIRS={ROOT+f'retained212_{n}.rs':dict(compiled_copy=ROOT+f'retained212_{n}_after227_retained231_retry_dec13_v3.rs',
                                        compiled_sha256=value) for n,value in FIXES.items()}
UNION_TESTS=[f'native262::foundation_roster::retained212_{n}::tests::retained_212_{n}_preserves_terminal_control_union_and_envelope'
             for n in FIXES]
# These four intermediate sources have no active compiled paths. Their entire
# original manifest remains authenticated independently of both live actors.
SUPPLEMENTAL={
   ROOT+'focused_after227_retained231_dec13_v2.rs',
   ROOT+'verification_handoff_after227_retained231_dec13_v2.rs',
   'tools/horizon266-overlap-compare/src/main_retained230_next_after227_retained231_dec13_v2.rs',
   'tools/horizon266-overlap-compare/src/terminal_retained230_next_after227_retained231_dec13_v2.rs',
}


def failed_attempt(read):
    failure=read(FAILURE)
    assert failure['invocation_id']=='f7adeb3863ca4c17ae3fd1c9a44abd0b'
    assert failure['physically_drained'] is failure['output_empty'] is True
    assert failure['manager']['Result']=='exit-code' and failure['manager']['ExecMainStatus']=='1'
    assert failure['tests']==UNION_TESTS
    assert failure['original_contract']==PIN(ENTRY/'contract.json','f94962dee959259af0bb0e16485d9f558ec2331d6e071e51aff2eefaeecfc15f')
    assert read(failure['launch'])['admission']==failure['admission']
    prior=read(failure['original_contract'])
    assert prior['private']=='8c002170ef25cc08639374c1ed1056ad5a5938e2'
    return prior


def control_union(policy,overlay,prior,read):
    original=failed_attempt(read)
    assert policy['failed_attempt']==FAILURE
    assert (policy['base'],policy['private'],policy['restored'])==(BASE_REV,PRIVATE_REV,RESTORED_REV)
    assert policy['supplemental_published'].keys()==SUPPLEMENTAL
    assert SUPPLEMENTAL.isdisjoint(policy['published'])
    combined=policy['published']|policy['supplemental_published']
    old=read(original['source_policy'])
    assert len(combined)==1074 and old['published'].items()<=combined.items()
    assert prior['published'].items()<=policy['published'].items()
    assert policy['aliases']==dict(old['aliases'],**{p:r['compiled_copy'] for p,r in REPAIRS.items()})
    for p,row in REPAIRS.items():
        assert row==overlay['paths'][p] and policy['published'][row['compiled_copy']]==row['compiled_sha256']
    assert overlay==dict(original['overlay'],paths=original['overlay']['paths']|REPAIRS)


def kit(role):
    assert role in ROLES
    return V/(PREFIX+role)


def previous(qualified_ref,read):
    assert qualified_ref==QUAL227
    record=read(exact(qualified_ref,P['BASE']/'qualified-controls.json'))
    x=record['scope_bindings']
    assert set(x)==P['KEYS']
    assert record==dict(schema='foundation-227-98265248-after256-qualified-controls-v1',private=PREVIOUS[1],
                        restored=PREVIOUS[2],scope_bindings=x,admission_issued=False,publication_authorized=False)
    policy=read(exact(x['source_policy'],P['BASE']/'source-policy.json'))
    assert tuple(policy[k] for k in ('base','private','restored'))==PREVIOUS
    assert policy['compiled_unique']==936 and len(policy['published'])==1043
    c=read(exact(x['contract'],P['BASE']/'contract.json'))
    assert c['schema']==P['SCHEMA'] and c['source_policy']==x['source_policy']
    return x,c,policy


def published(policy,builds,git,tip):
    assert policy['schema']==POLICY
    assert policy['publication_authorized'] is policy['admission_issued'] is False
    assert policy['compiled_unique']==UNIQUE and len(policy['published'])==PUBLISHED
    base,private,restored=[D['hex_id'](policy[name],40) for name in ('base','private','restored')]
    D['hex_id'](tip,40)
    assert len({base,private,restored})==3
    git('merge-base','--is-ancestor',PREVIOUS[2],base)
    for prior,current in ((base,private),(private,restored)):
        assert git('show','-s','--format=%P',current).decode().strip()==prior
    git('merge-base','--is-ancestor',restored,tip)
    compiled=merge({role:b['source_hashes'] for role,b in builds.items()})
    aliases=policy['aliases']
    assert len(compiled)==UNIQUE and aliases.keys()<=compiled.keys()
    assert len(set(aliases.values()))==len(aliases) and all(k!=v for k,v in aliases.items())
    for p,h in compiled.items():
        assert h==policy['published'][aliases.get(p,p)]==sha(git('show',private+':'+p))
    assert policy['supplemental_published'].keys()==SUPPLEMENTAL
    for p,h in (policy['published']|policy['supplemental_published']).items():
        assert str(Path(p))==p and not Path(p).is_absolute() and '..' not in Path(p).parts
        assert h==sha(git('show',restored+':'+p))==sha(git('show',tip+':'+p))
    return dict(base=base,private=private,restored=restored,checked_tip=tip,compiled_unique=UNIQUE,
                published_paths=PUBLISHED,publication_authorized=False)


def sealed_members(role,row,sealed,read):
    # Reuse the authentic previous validator in an isolated namespace.
    from types import FunctionType
    f=P['sealed_members']
    local=dict(f.__globals__,kit=kit,BASE=BASE)
    return FunctionType(f.__code__,local)(role,row,sealed,read)


def activation(b):
    old=b['prior']
    return dict(staged253=old['prior']['activation']['staged'],recovery256=old['qualified'],shipment256=old['claim'],
                retained227=b['activation']['qualified'],registration227=b['activation']['registration'],
                installation227=b['activation']['installation'])


def role_fields(role,row,body,donor,preceding,admitted,proof,spec,contract):
    assert row==contract['roles'][role] and row['source_revision']==body['source_revision']==contract['private']
    assert row['compiled_depfiles']==body[DEPFILES[role]] and body['source_hashes']==merge(row['compiled_depfiles'])
    assert (len(body['source_hashes']),len(body['additional_exact_tests']))==COUNTS[role]
    assert set(row['member_hashes'])>=set(contract['controller_sources'])
    assert contract['controller_sources'].items()<=row['member_hashes'].items()
    assert spec==row['source_manifest'] and sha(encode(spec))==admitted['source']['sha256']
    env=P['expected_environment'](contract)
    assert env.items()<=spec['additional_env'].items() and proof['additional_env']==spec['additional_env']
    for prior in (donor,preceding):
        assert body['invocation_id']!=prior['invocation_id'] and body['artifact']['sha256']!=prior['artifact']['sha256']
        assert prior['additional_exact_tests'].keys()<=body['additional_exact_tests'].keys()
    required=dict(row['required_tests'])
    assert len(required)==len(row['required_tests']) and all(type(v) is bool for v in required.values())
    assert required=={x['name']:x['ignored'] for x in contract['overlay']['selectors'][role]}
    assert required.keys().isdisjoint(donor['additional_exact_tests'])
    extra={t['name'] for t in contract['overlay']['additional_joint'][role]}
    assert body['additional_exact_tests'].keys()==extra|preceding['additional_exact_tests'].keys()
    assert body['additional_exact_tests'].keys()==required.keys()|donor['additional_exact_tests'].keys()
    for name,text in body['additional_exact_tests'].items():
        D['passed'](text,name)
    for path,digest in preceding['source_hashes'].items():
        if path not in contract['changed_after227']:
            assert body['source_hashes'][path]==digest
    assert admitted['deployment_plan']==row['plan'] and admitted['private_tmpfs_included_in_memory_max'] is True
    pair=admitted['control_pair']
    b=contract['compiler_controls']
    assert admitted['controls']==pair['activation']==b and pair['report']==admitted['completed_report']
    assert pair['scope_bindings']==contract['previous_scope_bindings']
    assert pair['review']['qualified']==b['activation']['qualified']
    assert pair['scope_bindings']['roster_release']==admitted['roster_release']==contract['admission_release']
    assert pair['scope_bindings']['fleet']==admitted['fleet_acceptance']
    assert pair['completion253']==b['prior']['prior']['activation']['staged']['completion']
    assert pair['delivery256']['claim']==b['prior']['claim'] and pair['publication_authorized'] is False
    assert admitted['fit']['activation']==activation(b)
    assert pair['delivery256']['owner']['Id'] in admitted['fit']['owners']
    assert pair['review']['claim']['unit'] in admitted['fit']['owners']
    controller='qa-227-checkpoint-98265248-retained-controller-v7.service'
    assert admitted['fit']['registered_controller_227']['owner']['ControlGroup']=='/system.slice/'+controller
    assert controller in admitted['fit']['owners']
    if role=='native':
        for selector in UNION_TESTS:
            assert ('test '+selector+' ... ok') in proof['suite'].splitlines()
    assert set(pair['peer_states'])=={'212','266'}
    for e,state in pair['peer_states'].items():
        assert state['phase'] in ('replay','verifier','verified')
        assert state['registration']==pair['previous']['active'+e]['registration']
    return body


def registry(old,prior,native,acceptance,release,revision,overlay):
    assert old['native_acceptance']==prior['native'] and old['native_release']==prior['roster_release']
    assert old['source_revision']==old['native_source_revision']==PREVIOUS[1]
    assert old['compiled_input_count']==380 and old['fleet_test_execution_claimed'] is False
    assert native['source_revision']==revision and len(native['source_hashes'])==COUNTS['native'][0]
    extra=[item['name'] for item in overlay['additional_joint']['native']]
    assert len(set(extra))==len(extra)==COUNTS['native'][1]-P['COUNTS']['native'][1]
    assert set(extra).isdisjoint(old['selectors'])
    names=old['selectors']+extra
    for name in names:D['passed'](native['additional_exact_tests'][name],name)
    return dict(old,source_revision=revision,native_source_revision=revision,
                native_acceptance=exact(acceptance,kit('native')/'accepted-build.json'),
                native_launch=native['launch'],native_release=exact(release,kit('native')/'native-roster-release.json'),
                selectors=names,compiled_input_count=len(native['source_hashes']))


def validate_controls(bindings,read,git,tip,expected_contract):
    assert set(bindings)==KEYS and set(bindings['drains'])==set(ROLES)
    assert bindings['contract']==exact(expected_contract,BASE/'contract.json')
    c=read(expected_contract)
    assert c['schema']==KIT_SCHEMA and c['production_admitted'] is c['publication_authorized'] is False
    assert c['preflight']==PREFLIGHT and c['production_actor_qualification']==ACTOR
    assert c['preflight229']==PREFLIGHT229 and c['parent229']==PARENT229 and c['profile229']==PROFILE229
    pre=read(PREFLIGHT229)
    assert pre['profile']==PROFILE229 and pre['parent_rehearsal']==PARENT229 and pre['replay_admitted'] is False
    assert read(PROFILE229)['parent_rehearsal']==PARENT229
    assert read(PREFLIGHT)['production_namespace_qualification']==ACTOR
    overlay=c['overlay']
    assert overlay['paths'][NAME]['compiled_copy']==ALIAS and overlay['paths'][NAME229]['compiled_copy']==NAME229
    assert overlay['preflight_229_sha256']==PREFLIGHT229['sha256']
    for k in ROLES:
        extra=overlay['additional_231'][k]+overlay['additional_229'][k]+overlay['additional_peers'][k]
        assert extra==overlay['additional_joint'][k] and len(extra)==COUNTS[k][1]-P['COUNTS'][k][1]
        assert len({t['name'] for t in extra})==len(extra)
    assert c['retained227_controls']==bindings['retained227_controls']==c['compiler_controls']['activation']['qualified']
    before,before_contract,prior_policy=previous(bindings['retained227_controls'],read)
    prior=P['validate_controls'](before,read,git,tip,before['contract'])
    assert c['previous_scope_bindings']==before and prior['contract']==before_contract
    assert c['delivery256_controls']==bindings['delivery256_controls']==before['delivery256_controls']
    assert c['donor_controls']==bindings['donor_controls']==before['donor_controls']==P['DONOR']
    assert c['admission_release']==before['roster_release']
    donor_bindings=read(P['DONOR'])['scope_bindings']
    assert c['qualification_inputs']==before_contract['qualification_inputs']
    assert c['new_compiler_environment']==before_contract['new_compiler_environment']
    assert c['source_policy']==bindings['source_policy'] and c['prepared']==bindings['prepared']
    policy=read(exact(bindings['source_policy'],BASE/'source-policy.json'))
    assert prior_policy['published'].items()<=policy['published'].items()
    control_union(policy,overlay,prior_policy,read)
    assert all(policy[k]==c[k] for k in ('base','private','restored'))
    roles=read(exact(bindings['prepared'],BASE/'prepared-kits.json'))
    seals=read(exact(bindings['sealed'],BASE/'sealed-kits.json'))
    assert roles==c['roles'] and set(roles)==set(seals)==set(ROLES)
    builds={}
    for role in ROLES:
        row=roles[role]
        members=sealed_members(role,row,seals[role],read)
        original=before_contract['roles'][role]
        spec=row['source_manifest']
        assert c['compiler_inverse'][role]==dict(previous=original['member_hashes']['build.py'],
             candidate=members['build.py']['sha256'],inverse_equal=True,commands=len(spec['commands']),
             dependencies=len(spec['dependency_hashes']),unit=row['unit'],kit=str(kit(role)))
        assert row['kit']==str(kit(role)) and row['unit']=='qa-foundation-'+kit(role).name.removeprefix('horizon')+'.service'
        assert row['required_tests'][:len(original['required_tests'])]==original['required_tests']
        src='source_paths' if role=='collector' else 'sources'
        oldspec=original['source_manifest']
        assert spec['dependency_hashes']==oldspec['dependency_hashes'] and spec['additional_env']==oldspec['additional_env']
        assert len(oldspec[src])==6189 and oldspec[src].keys()<=spec[src].keys()
        oldtree='/home/ubuntu/.jetstreamer-private/foundation227-98265248-production-after256-private-dec13-v1'
        assert [[v.replace(str(TREE),oldtree) for v in cmd] for cmd in spec['commands']]==oldspec['commands']
        accepted=read(exact(bindings[role],kit(role)/'accepted-build.json'))
        a,proof=D['receipt'](role,bindings[role],accepted,bindings['drains'][role],read,kit(role),policy['private'])
        assert a['actor']==members['build.py'] and a['source']==members['sources.json']
        D['source_manifest'](role,accepted,a,proof,read)
        builds[role]=role_fields(role,row,accepted,read(donor_bindings[role]),prior['builds'][role],a,proof,read(a['source']),c)
    assert len({b['invocation_id'] for b in builds.values()})==3
    assert roles['native']['source_manifest']['sources']==roles['collector']['source_manifest']['source_paths']
    assert roles['native']['source_manifest']['sources']==roles['fleet']['source_manifest']['sources']
    assert builds['native'][DEPFILES['native']][LIB]==builds['fleet'][DEPFILES['fleet']][LIB]
    assert policy['aliases'][NAME]==ALIAS and policy['published'][NAME]==ORIGINAL
    assert overlay['additional_peers']==dict(native=[EXTRA227],collector=[],fleet=[])
    for actor,label in ((NAME,ALIAS),(NAME229,NAME229),(NAME227,NAME227)):
        value=builds['native']['source_hashes'][actor]
        assert value==builds['fleet']['source_hashes'][actor]==policy['published'][label]
        assert actor not in builds['collector']['source_hashes']
        assert overlay['paths'][actor]==dict(compiled_copy=label,compiled_sha256=value)
    assert ORIGINAL!=policy['published'][ALIAS]
    release=read(exact(bindings['roster_release'],kit('native')/'native-roster-release.json'))
    assert release==dict(schema='foundation-private-verification-roster-release-v1',build=bindings['native'],
                         roster=builds['native']['artifact'],source_revision=policy['private'],
                         producer_admitted=False,publication_authorized=False)
    tests=read(exact(bindings['registry'],kit('fleet')/'native-registry-tests.json'))
    assert tests==registry(read(before['registry']),before,builds['native'],bindings['native'],
                          bindings['roster_release'],policy['private'],c['overlay'])
    assert builds['fleet']['native_registry_test_prerequisite']==bindings['registry']
    return dict(builds=builds,release=release,proof=published(policy,builds,git,tip),contract=c,prior=prior['proof'])
