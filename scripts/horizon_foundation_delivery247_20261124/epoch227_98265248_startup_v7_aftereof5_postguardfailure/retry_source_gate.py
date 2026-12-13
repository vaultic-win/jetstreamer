"""Validate the exact E212 triple while keeping the old E264 verifier independent."""
import hashlib
import json
import re
from pathlib import Path

if not __debug__:
    raise SystemExit("Assertions must be enabled")

V = Path('/var/lib/jetstreamer')
AUDIT = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
DONOR_DIR = AUDIT/'212-91692166-joint-controls-dec13-v1'
DONOR_PREFIX = 'horizon212-91692166-joint-controls-dec13-v1-'
BASE_DIR = AUDIT/'212-91692166-joint-controls-dec13-v2'
PREFIX = 'horizon212-91692166-joint-controls-dec13-v2-'
ROLES = ('native', 'collector', 'fleet')
NAMES = {'native':'horizon-native262-foundation-roster', 'collector':'horizon266-overlap-compare', 'fleet':'jetstreamer-r2'}
DEPFILES = {'collector':'compiled_depfiles', 'native':'per_depfile_source_hashes', 'fleet':'per_depfile_source_hashes'}
LIB = 'libhorizon_singleton211_launch.d'
SEALER = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
COLLECTOR = '6f773fc0a7d934ae7f93a3dd0dcd1bea1dbaad13617c3594146dcb6288e23a35'
DONOR = 'c96711c4c9c7372f0f43097ada11f3c6334fabb1'
RESTORED_DONOR = 'a55c2ee29b5f03c9b65cca917fd5e31aabe2d3cf'
ACTOR = 'scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_after212_dispatch_v2/dispatch.py'
ACTOR_SHA = 'a4661020177da9634f6e648485c1b485e54afd6de03b9bf91039ce0721227cb8'
V1_ACTOR = ACTOR.replace('dispatch_v2/', 'dispatch_v1/')
V1_ACTOR_SHA = '1cffec7d9df25a3fca6958e353b35cd328009da54e3089b8dd1200d057266d68'
PREVIOUS_ACTOR = V1_ACTOR.replace('after212', 'after253')
WORKER = 'scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/verify_private.py'
KEYS = {'native','collector','fleet','drains','registry','roster_release','source_policy','prepared','sealed','contract','donor_controls'}
SCHEMA = 'foundation-212-91692166-joint-qualified-controls-v2'
PRIVATE = '179b28a3591c21442e273c7aae15e14e0b5d82cb'
RESTORED = '473d07d417cc0bced88bbd88f734cbc1c786dc14'
POLICY_SHA = '6bcfc7c40dce4477864260eb70481da7c2c994d50d9ec13af183d22273abbe62'


def hex_id(value, length):
    assert isinstance(value,str) and re.fullmatch('[0-9a-f]{'+str(length)+'}',value) and int(value,16)
    return value


def pin(path, sha):
    return dict(path=str(path), sha256=hex_id(sha,64))


def exact(ref, path):
    assert ref == pin(path,ref['sha256'])
    return ref


def merge(maps):
    union = {}
    for mapping in maps.values():
        for name,digest in mapping.items():
            assert union.setdefault(name,digest) == digest, name
    return union


def kit(role):
    assert role in ROLES
    return V/(PREFIX+role)


def unit(role):
    return 'qa-foundation-'+kit(role).name.removeprefix('horizon')+'.service'


def passed(text, name):
    lines = text.splitlines()
    assert lines.count('running 1 test') == 1 and lines.count('test '+name+' ... ok') == 1
    assert sum(line.startswith('test result: ok. 1 passed; 0 failed; 0 ignored;') for line in lines) == 1
    assert 'FAILED' not in text


def accept(role, proof, source, launch, native_build, cursor):
    """Keep the original collector's public shape. Rebuild it from the actual compiler output."""
    assert role in ROLES and proof['publication_authorized'] is False
    assert cursor.startswith('s=') and hex_id(proof['invocation_id'],32)
    if role != 'collector':
        assert proof['inputs'] == source and proof['tests_passed'] is True
        assert 'test result: ok.' in proof['suite'] and '0 failed;' in proof['suite']
        assert 'FAILED' not in proof['suite'] and 'running 0 tests' not in proof['suite']
        assert {'launch','native_build','pid1_success'}.isdisjoint(proof)
        return dict(proof,launch=launch,native_build=native_build,pid1_success=cursor)
    assert proof['schema'] == 'foundation-epoch230-266-adjacent-terminal-build-v1'
    assert proof['compiled_checkout'] == proof['final_checkout'] and proof['source_manifest'] == source
    assert proof['input_count'] == len(proof['source_inputs']) and proof['producer_admitted'] is False
    outputs = proof['tests']
    assert len(outputs) == 1 + len(proof['additional_exact_tests'])
    assert all('test result: ok.' in t and '0 failed;' in t and 'running 0 tests' not in t
               and 'FAILED' not in t for t in outputs)
    assert set(proof['additional_exact_tests'].values()) <= set(outputs)
    assert len(set(outputs)) == len(outputs)
    return dict(schema='foundation-epoch230-joint-native-build-acceptance-v1',
                invocation_id=proof['invocation_id'], tests_passed=True, source_revision=proof['compiled_checkout'],
                native_build=native_build, artifact=proof['artifact'], source_hashes=proof['source_inputs'],
                retained_tests=outputs, additional_exact_tests=proof['additional_exact_tests'],
                compiled_depfiles=proof['per_depfile_source_inputs'], launch=launch,
                pid1_success=cursor, publication_authorized=False)


def receipt(role, ref, body, drain_ref, read, directory, expected_revision):
    """Authenticate the compiler, six launch fields, PID 1 result, and artifact binding."""
    exact(ref,directory/'accepted-build.json')
    drain = read(exact(drain_ref,directory/'verified-drain.json'))
    launch = read(exact(body['launch'],directory/'launch.json'))
    admitted = read(exact(launch['admission'],directory/'admission.json'))
    proof = read(exact(body['native_build'],directory/'output/build.json'))
    iid = hex_id(body['invocation_id'],32)
    name = 'qa-foundation-'+directory.name.removeprefix('horizon')+'.service'
    owner = launch['owner']
    assert int(owner['MainPID'])>1 and owner['MainPID']==str(int(owner['MainPID']))
    assert owner == dict(AllowedCPUs='8-11',ControlGroup='/system.slice/'+name,InvocationID=iid,
                         MainPID=owner['MainPID'],MemoryMax=str(6<<30),MemorySwapMax='0')
    assert drain == dict(unit=name,invocation_id=iid,launch=body['launch'],build=body['native_build'],
                         pid1_success=body['pid1_success'],physically_drained=True,publication_authorized=False)
    assert admitted['unit']==name and admitted['publication_authorized'] is False
    assert admitted['duration_seconds']==(240 if role=='fleet' else 180) and admitted['private_tmpfs_bytes']==1<<30
    fit = admitted['fit']
    assert fit['ram_bytes']==6<<30 and fit['persistent_bytes']==128<<20
    assert fit['cpus']==[8,9,10,11] and fit['siblings']==[72,73,74,75]
    exact(admitted['actor'],directory/'build.py')
    exact(admitted['source'],directory/'sources.json')
    exact(body['artifact'],directory/'output'/NAMES[role])
    assert proof['admission']==launch['admission'] and proof['invocation_id']==iid
    assert body == accept(role,proof,admitted['source'],body['launch'],body['native_build'],body['pid1_success'])
    assert body['source_revision']==expected_revision
    assert body['source_hashes']==merge(body[DEPFILES[role]])
    for key,text in body['additional_exact_tests'].items():
        passed(text,key)
    return admitted,proof


def fields(role, row, body, donor):
    assert row['source_revision']==body['source_revision'] and body['pid1_success'].startswith('s=')
    assert body['tests_passed'] is True and body['publication_authorized'] is False
    assert body[DEPFILES[role]]==row['compiled_depfiles']
    assert body['source_hashes']==merge(row['compiled_depfiles'])
    assert body['artifact']['sha256'] != donor['artifact']['sha256'] and body['invocation_id'] != donor['invocation_id']
    exact(body['artifact'],kit(role)/'output'/NAMES[role])
    required = {r['name'] for r in row['additional_tests']}
    assert len(required)==len(row['additional_tests'])>0 and required.isdisjoint(donor['additional_exact_tests'])
    expected = donor['additional_exact_tests'].keys() | required
    assert body['additional_exact_tests'].keys()==expected
    for name,text in body['additional_exact_tests'].items():
        passed(text,name)
    if role != 'collector':
        hashes = body['source_hashes']
        assert hashes[ACTOR]==ACTOR_SHA
        assert hashes[V1_ACTOR]==donor['source_hashes'][V1_ACTOR]==V1_ACTOR_SHA
        assert hashes[PREVIOUS_ACTOR]==donor['source_hashes'][PREVIOUS_ACTOR]=='3da170ace9234311274ff240791b1e937539149cf35d85e6087e8168bdba1fe3'
        assert hashes[WORKER]==donor['source_hashes'][WORKER]=='4e1baa7c910abebea31a758caa90d1d82ce62089edc88218aceeb254fcabe2dd'


def source_manifest(role, body, admitted, proof, read):
    spec = read(admitted['source'])
    if role == 'collector':
        assert spec['revision']==body['source_revision'] and spec['commands']==proof['commands']
        source = spec['source_paths']
    else:
        assert spec['source_revision']==body['source_revision']
        source = spec['sources']
    assert len(spec['commands'])==(5 if role=='collector' else 3)
    assert len(spec['dependency_hashes'])==(56 if role=='collector' else 34)
    assert body['source_hashes'].items()<=source.items()


def registry(old, donor, native_ref, native, release_ref, rows):
    assert old['source_revision']==old['native_source_revision']==DONOR
    assert old['native_acceptance']==donor['native'] and old['native_release']==donor['roster_release']
    assert old['compiled_input_count']==360 and old['fleet_test_execution_claimed'] is False
    assert len(old['selectors'])==len(set(old['selectors']))==224
    extra = [item['name'] for item in rows]
    assert extra and not set(old['selectors']).intersection(extra) and len(set(extra))==len(extra)
    names = old['selectors']+extra
    for name in names:
        passed(native['additional_exact_tests'][name],name)
    exact(native_ref,kit('native')/'accepted-build.json')
    exact(release_ref,kit('native')/'native-roster-release.json')
    revision = native['source_revision']
    return dict(old,source_revision=revision,native_source_revision=revision,native_acceptance=native_ref,
                native_launch=native['launch'],native_release=release_ref,selectors=names,
                compiled_input_count=len(native['source_hashes']))


def seal(role, row, sealed, read):
    directory=kit(role)
    assert sealed==dict(row,seal=exact(sealed['seal'],directory/'deployment-seal-receipt.json'),sealed=True)
    receipt=read(sealed['seal'])
    plan=read(exact(row['plan'],BASE_DIR/role/'deployment-plan.json'))
    assert plan['destination']==receipt['destination']==str(directory)==row['kit']
    assert plan['schema']=='jetstreamer-sealed-deployment-plan-v1' and receipt['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert receipt['plan_sha256']==row['plan']['sha256'] and receipt['sealer_sha256']==SEALER
    assert all(receipt[k] is False for k in ('remote_mutations','r2_mutations','publication_authorized','replay_launch_authorized'))
    members={item['name']:item for item in receipt['members']}
    assert members.keys()=={'admit.py','build.py','sources.json','qualified_release.py','incident.py',
                            'source_proof.py','epoch227.py','account_controller.py','staged253.py','joint.py',
                            'metadata.py','dispatch.py','source_gate.py','transition_runner.py',
                            'transition.py','fit.py','pricing.py'}
    assert len(members)==len(plan['members'])==len(receipt['members'])
    assert members.keys()=={item['name'] for item in plan['members']}
    for item in plan['members']:
        name=item['name']
        assert item['mode']==0o444 and item['source']==str(BASE_DIR/role/name)
        assert members[name]==dict(item,mode='0444',bytes=members[name]['bytes']) and members[name]['bytes']>0
    return {k:pin(directory/k,v['sha256']) for k,v in members.items()}


def exact_sources(policy, builds, git, tip):
    """Map private input hashes to their published aliases, retaining the entire earlier union."""
    base,private,restored=(hex_id(policy[k],40) for k in ('base','private','restored'))
    assert (private,restored)==(PRIVATE,RESTORED)
    hex_id(tip,40)
    for a,b in ((base,private),(private,restored)):
        assert git('show','-s','--format=%P',b).decode().strip()==a
    git('merge-base','--is-ancestor',restored,tip)
    compiled=merge({k:v['source_hashes'] for k,v in builds.items()})
    assert len(compiled)==policy['compiled_unique']
    paths=policy['published']
    aliases=policy['aliases']
    assert aliases.keys()<=compiled.keys()
    for path,digest in compiled.items():
        alias=aliases.get(path,path)
        assert digest==paths[alias],path
        assert hashlib.sha256(git('show',private+':'+path)).hexdigest()==digest,path
    # A changed public file is never excused by an unchanged private alias.
    for path,digest in paths.items():
        assert hashlib.sha256(git('show',tip+':'+path)).hexdigest()==digest,path
    names=sorted(paths)
    for i in range(0,len(names),32):
        assert not git('diff','--name-only','--no-renames',restored,tip,'--',*names[i:i+32])
    return dict(base=base,private=private,restored=restored,checked_tip=tip,compiled_unique=len(compiled),
                published_paths=len(paths),publication_authorized=False)


def digest(value):
    return hashlib.sha256((json.dumps(value,sort_keys=True,indent=2)+'\n').encode()).hexdigest()


def static_rows(rows):
    # The earlier fleet result is a separately checked immutable reference. It
    # does not influence any compiler input, alias, recipe, service, or test.
    return {role:{k:v for k,v in row.items() if k!='donor_acceptance'} for role,row in rows.items()}


PRIOR_REF=pin(DONOR_DIR/'qualified-controls.json','d61e435c657f5e401d17c63ccd50aa9764eafa5c601c292fc81ea1f7e42bce5b')
PRIOR_RELEASE=pin(V/(DONOR_PREFIX+'native')/'native-roster-release.json','af52b5eb955845a490b5da4caa568fcb69b987986f26c2e0eacea0ac579a96bd')


def donors(reference, policy, read):
    """Authenticate the three original PID 1 receipts and their immutable compiler inputs."""
    assert reference==PRIOR_REF
    controls=read(reference)
    scope=controls['scope_bindings']
    assert controls==dict(schema='foundation-212-91692166-joint-qualified-controls-v1',private=DONOR,
                          restored=RESTORED_DONOR,scope_bindings=scope,admission_issued=False,publication_authorized=False)
    assert set(scope)==KEYS and set(scope['drains'])==set(ROLES)
    assert scope['roster_release']==policy['admission_release']==PRIOR_RELEASE
    old=read(exact(scope['source_policy'],DONOR_DIR/'source-policy.json'))
    assert old['private']==DONOR and old['restored']==RESTORED_DONOR
    assert old['published'].items()<=policy['published'].items()
    assert old['staged']==policy['staged'] and old['worker_collector']==policy['worker_collector']
    assert len(old['published'])==989 and old['compiled_unique']==909
    prepared=read(exact(scope['prepared'],DONOR_DIR/'prepared-kits.json'))
    sealed=read(exact(scope['sealed'],DONOR_DIR/'sealed-kits.json'))
    assert digest(static_rows(prepared))==old['static_rows_sha256']
    contract=read(exact(scope['contract'],DONOR_DIR/'contract.json'))
    assert contract['source_policy']==scope['source_policy'] and contract['prepared']==scope['prepared']
    assert contract['donor_controls']==scope['donor_controls']
    history,results={},{}
    counts={'native':(360,263),'collector':(164,390),'fleet':(730,77)}
    for role in ROLES:
        folder=V/(DONOR_PREFIX+role)
        row=prepared[role]
        assert sealed[role]==dict(row,seal=exact(sealed[role]['seal'],folder/'deployment-seal-receipt.json'),sealed=True)
        current=read(exact(scope[role],folder/'accepted-build.json'))
        admitted,proof=receipt(role,scope[role],current,scope['drains'][role],read,folder,DONOR)
        source_manifest(role,current,admitted,proof,read)
        assert admitted['roster_release']==row['admission_release']==old['admission_release']
        for key in ('actor','source'):
            assert admitted[key]==policy['prior_recipes'][role][key]
        assert current[DEPFILES[role]]==row['compiled_depfiles']
        assert (len(current['source_hashes']),len(current['additional_exact_tests']))==counts[role]
        assert row['donor_acceptance']==contract['history'][role]['acceptance']
        prior=read(row['donor_acceptance'])
        assert set(current['additional_exact_tests'])==prior['additional_exact_tests'].keys()|{r['name'] for r in row['additional_tests']}
        assert current['artifact']['sha256']!=prior['artifact']['sha256']
        history[role]=dict(acceptance=scope[role],drain=scope['drains'][role])
        results[role]=current
    n,f=results['native'],results['fleet']
    assert len({r['invocation_id'] for r in results.values()})==3
    assert n['per_depfile_source_hashes'][LIB]==f['per_depfile_source_hashes'][LIB]
    assert read(PRIOR_RELEASE)==dict(schema='foundation-private-verification-roster-release-v1',
        build=scope['native'],roster=n['artifact'],source_revision=DONOR,producer_admitted=False,publication_authorized=False)
    assert f['native_registry_test_prerequisite']==scope['registry']
    registry=read(exact(scope['registry'],V/(DONOR_PREFIX+'fleet')/'native-registry-tests.json'))
    assert registry['native_launch']==n['launch'] and registry['native_release']==PRIOR_RELEASE
    assert registry['native_acceptance']==scope['native'] and registry['source_revision']==DONOR
    assert len(set(registry['selectors']))==len(registry['selectors'])==224
    assert set(registry['selectors'])<=n['additional_exact_tests'].keys()
    return history,scope,results


def validate_controls(bindings, read, git, tip):
    """Shared E212/E264 API. The caller independently authenticates each file read."""
    assert set(bindings)==KEYS and set(bindings['drains'])==set(ROLES)
    assert bindings['source_policy']==pin(BASE_DIR/'source-policy.json',POLICY_SHA)
    policy=read(bindings['source_policy'])
    assert policy['schema']=='foundation-212-91692166-joint-source-policy-v2'
    assert policy['private']==PRIVATE and policy['restored']==RESTORED
    prepared=read(exact(bindings['prepared'],BASE_DIR/'prepared-kits.json'))
    sealed=read(exact(bindings['sealed'],BASE_DIR/'sealed-kits.json'))
    contract=read(exact(bindings['contract'],BASE_DIR/'contract.json'))
    assert set(prepared)==set(sealed)==set(ROLES)
    assert contract['schema']=='foundation-212-91692166-joint-controls-contract-v2'
    assert contract['source_policy']==bindings['source_policy'] and contract['prepared']==bindings['prepared']
    assert digest(static_rows(prepared))==policy['static_rows_sha256']
    assert contract['donor_controls']==bindings['donor_controls']
    assert contract['compiler_started'] is contract['publication_authorized'] is False
    for key in ('base','private','restored'):
        assert contract[key]==policy[key]
    git('merge-base','--is-ancestor',RESTORED,hex_id(contract['tip'],40))
    git('merge-base','--is-ancestor',contract['tip'],hex_id(tip,40))
    previous,prior,accepted=donors(bindings['donor_controls'],policy,read)
    assert previous==contract['history']
    builds={role:read(bindings[role]) for role in ROLES}
    seen=set()
    for role,body in builds.items():
        row=prepared[role]
        history=previous[role]
        assert row['donor_acceptance']==history['acceptance']
        assert row['source_revision']==PRIVATE and row['published_revision']==RESTORED
        assert row['unit']==unit(role) and row['admission_release']==policy['admission_release']
        donor=accepted[role]
        members=seal(role,row,sealed[role],read)
        fields(role,row,body,donor)
        admitted,proof=receipt(role,bindings[role],body,bindings['drains'][role],read,kit(role),PRIVATE)
        assert admitted['actor']==members['build.py'] and admitted['source']==members['sources.json']
        assert admitted['roster_release']==row['admission_release']
        assert admitted['deployment_plan']==row['plan']
        assert admitted['controls']['qualified']==PRIOR_REF
        assert admitted['control_pair']['report']==admitted['completed_report']
        assert admitted['control_pair']['activation']==admitted['controls']
        assert admitted['control_pair']['scope_bindings']==prior
        assert admitted['control_pair']['failed_invocation']=='bcb86734f1ec4934bb6cd2bdb0bdc839'
        active=admitted['fit']['activation']['staged253']
        assert admitted['controls']['staged']==active
        assert {k:v for k,v in active.items() if k!='completion'}==policy['staged']
        if 'completion' in active:
            completed=read(exact(active['completion'],Path(active['claim']['path']).parent/'completion.json'))
            assert completed['schema']=='foundation-epoch253-staged-delivery-completion-v1'
            assert completed['epoch']==253 and completed['invocation_id']=='c3bb745e256642c9a1d7aa581ce7c88f'
            assert completed['physically_drained'] is True and completed['pid1_success'] and completed['readback']
            assert completed['local_retirement_authorized'] is completed['publication_authorized'] is False
        source_manifest(role,body,admitted,proof,read)
        seen.update((body['invocation_id'],donor['invocation_id']))
    assert len(seen)==6
    native,fleet=builds['native'],builds['fleet']
    assert native['per_depfile_source_hashes'][LIB]==fleet['per_depfile_source_hashes'][LIB]
    release=read(exact(bindings['roster_release'],kit('native')/'native-roster-release.json'))
    assert release==dict(schema='foundation-private-verification-roster-release-v1',build=bindings['native'],
                         roster=native['artifact'],source_revision=PRIVATE,producer_admitted=False,publication_authorized=False)
    assert fleet['native_registry_test_prerequisite']==bindings['registry']
    reg=read(exact(bindings['registry'],kit('fleet')/'native-registry-tests.json'))
    assert reg==registry(read(prior['registry']),prior,bindings['native'],native,
                         bindings['roster_release'],prepared['native']['additional_tests'])
    proof=exact_sources(policy,builds,git,tip)
    return dict(builds=builds,release=release,proof=dict(proof,registry=bindings['registry']))


def verify(scope, builds, release, read, git, tip):
    assert scope['private']==PRIVATE and scope['published']==RESTORED
    assert scope['actor']['sha256']==ACTOR_SHA and scope['worker_collector']['sha256']==COLLECTOR
    assert scope['collector']!=scope['worker_collector']
    expected=validate_controls({name:scope[name] for name in KEYS},read,git,tip)
    assert expected['builds']==builds and expected['release']==release
    return expected['proof']
