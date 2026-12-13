"""Admission requires actual drained controls and the precise E256 build and public histories."""
from pathlib import Path
import hashlib
import json
import re

V=Path('/var/lib/jetstreamer')
AUDIT=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
BASE_DIR=AUDIT/'256-delivery-recovery-dec13-v1'
PREFIX='horizon256-delivery-recovery-dec13-v1-'
ROLES=('helper','native','fleet')
NAMES={'helper':'epoch256-r2-write-preflight','native':'horizon-native262-foundation-roster','fleet':'jetstreamer-r2'}
DEPFILES={r:'per_depfile_source_hashes' for r in ROLES}
SEALER='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
BASE='f9dd1caaefdb086f809309dffc9673f65756de8b'
PRIVATE='a29b3e1d9bdaa54666c4baba34406fe5bc829d18'
RESTORED='4c18ac8ac05e7401ae41c09ec21d42f371b50f59'
DONOR='193fab2bed0e012df625708740d1bcf4f7509e97'
DONOR_DIR=AUDIT/'266-115174703-joint-controls-dec13-v2'
HREV='cf4a6e82b2078e879ffc714d9b8c546d1fc13e06'
MANIFEST='tools/epoch256-guarded-write-preflight/qualification.json'
MANIFEST_SHA='5345a3e69b853c8f67c789916db5718aa80b3b4ab02d47afb871b9133231b67b'
HELPER=V/'horizon256-r2-write-preflight-dec13-v1'
SCHEMA='foundation-256-recovery-delivery-qualified-controls-v1'
KEYS={'native','collector','fleet','drains','registry','roster_release','source_policy','prepared','sealed','donor_controls','helper','access'}
LIB='libhorizon_singleton211_launch.d'
CPUS=[52,53,54,55]
SIBLINGS=[116,117,118,119]
RAM=6<<30
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation256-delivery-private-dec13-v1')
HTREE=TREE.with_name('foundation256-write-probe-private-dec13-v1')
PUBLIC='scripts/horizon_foundation_delivery247_20261124/epoch256_delivery_recovery_v1/'
NATIVE='tools/singleton211-launch/src/native262/foundation_roster'
CHANGED={NATIVE+'.rs',NATIVE+'/verification_handoff.rs'}
ADDED={NATIVE+'/publication256_recovery_v1.rs',PUBLIC+'dispatch212.py',PUBLIC+'dispatch266.py'}
ALIAS={NATIVE+'.rs':NATIVE+'_publication256_recovery_v1.rs',
       NATIVE+'/verification_handoff.rs':NATIVE+'/verification_handoff_after256_recovery_dec13_v1.rs'}
COUNTS={'native':(374,305),'fleet':(744,84),'helper':(3,16),'collector':(173,405)}
def seconds(role):return 240 if role=='fleet' else 180
def evidence(role):return (512 if role=='helper' else 128)<<20
def revision(role):return HREV if role=='helper' else PRIVATE
def checkout(role):return HTREE if role=='helper' else TREE
def digest(value):return hashlib.sha256((json.dumps(value,sort_keys=True,indent=2)+'\n').encode()).hexdigest()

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
    assert proof['inputs']==source and proof['tests_passed'] is True
    assert 'test result: ok.' in proof['suite'] and '0 failed;' in proof['suite']
    assert 'FAILED' not in proof['suite'] and 'running 0 tests' not in proof['suite']
    assert {'launch','native_build','pid1_success'}.isdisjoint(proof)
    return dict(proof,launch=launch,native_build=native_build,pid1_success=cursor)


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
    assert owner == dict(AllowedCPUs='52-55',ControlGroup='/system.slice/'+name,InvocationID=iid,
                         MainPID=owner['MainPID'],MemoryMax=str(6<<30),MemorySwapMax='0')
    assert drain == dict(unit=name,invocation_id=iid,launch=body['launch'],build=body['native_build'],
                         pid1_success=body['pid1_success'],physically_drained=True,publication_authorized=False)
    assert admitted['unit']==name and admitted['publication_authorized'] is False
    assert admitted['duration_seconds']==(240 if role=='fleet' else 180) and admitted['private_tmpfs_bytes']==1<<30
    fit = admitted['fit']
    assert fit['ram_bytes']==6<<30 and fit['persistent_bytes']==evidence(role)
    assert fit['cpus']==CPUS and fit['siblings']==SIBLINGS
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


def registry(old, donor, native_ref, native, release_ref, rows):
    assert old['source_revision']==old['native_source_revision']==DONOR
    assert old['native_acceptance']==donor['native'] and old['native_release']==donor['roster_release']
    assert old['compiled_input_count']==371 and old['fleet_test_execution_claimed'] is False
    assert len(old['selectors'])==len(set(old['selectors']))==243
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
    assert set(members)==set(row['members']) and {'build.py','sources.json','admit.py'}<=set(members)
    assert len(members)==len(plan['members'])==len(receipt['members'])
    assert members.keys()=={item['name'] for item in plan['members']}
    for item in plan['members']:
        name=item['name']
        assert item['sha256']==row['members'][name]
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



PRIOR_REF=pin(DONOR_DIR/'qualified-controls.json','6036d43ed74675502f1399205855e5a37b81cff37fb19e128ff54bc00c31f76a')
PRIOR_RELEASE=pin(V/'horizon266-115174703-joint-controls-dec13-v2-native/native-roster-release.json','151a600843db6137593ce1b69bdaa5d623f3a2f81670412c936c4f258588ed30')
PRIOR_HELPER=pin(V/'horizon253-r2-write-preflight-dec12-v1/accepted-build.json','bc403f274212dce054867f4b600082d779994c2800775e774f5998e927121d44')
PRIOR_POLICY=pin(DONOR_DIR/'source-policy.json','9077668c61db15df4e5db3afb71cdc8e64c9bcecfd3bf6149b9bfbdb67375f88')
POLICY_SHA='2bc6b2b4328fe5b0fe99d13a33030c6dd32d86606c5ee2b38c2fb4d59041c27f'

def previous(read):
    doc=read(PRIOR_REF)
    b=doc['scope_bindings']
    assert doc==dict(schema='foundation-266-115174703-joint-qualified-controls-v1',scope_bindings=b,
        private=DONOR,restored='5b70ef935b43296a983d3e21f98e9f81ea5971ed',admission_issued=False,publication_authorized=False)
    assert b['roster_release']==PRIOR_RELEASE and b['source_policy']==PRIOR_POLICY
    return b


def compare(role,new,old,extra):
    before=old['per_depfile_source_hashes']
    assert new.keys()==before.keys()
    assert set(extra)==ADDED|CHANGED
    for dep,entries in before.items():
        additions=extra if CHANGED.intersection(entries) else {}
        if additions:
            assert CHANGED<=entries.keys() and ADDED.isdisjoint(entries)
            assert all(entries[k]!=extra[k] for k in CHANGED)
        assert new[dep]==dict(entries,**additions),dep
    assert len(merge(new))==COUNTS[role][0]


def fields(role,row,body,donor):
    assert row['source_revision']==body['source_revision']==revision(role)
    assert row['kit']==str(kit(role)) and row['unit']==unit(role)
    assert row['worktree']==str(checkout(role))
    assert row['published_revision']==RESTORED and row['admission_release']==PRIOR_RELEASE
    assert row['cpus']==CPUS and row['siblings']==SIBLINGS and row['memory_bytes']==RAM
    assert row['evidence_bytes']==evidence(role) and row['maximum_seconds']==seconds(role)
    assert body['tests_passed'] is True and body['publication_authorized'] is False
    assert body['per_depfile_source_hashes']==row['compiled_depfiles']
    assert body['source_hashes']==merge(row['compiled_depfiles'])
    assert body['invocation_id']!=donor['invocation_id']
    exact(body['artifact'],kit(role)/'output'/NAMES[role])
    assert body['artifact']['sha256']!=donor['artifact']['sha256']
    additions={r['name'] for r in row['additional_tests']}
    assert len(additions)==len(row['additional_tests'])=={'native':23,'fleet':0,'helper':16}[role]
    required=set() if role=='helper' else set(donor['additional_exact_tests'])
    assert additions.isdisjoint(required)
    assert set(body['additional_exact_tests'])==required|additions
    assert (len(body['source_hashes']),len(body['additional_exact_tests']))==COUNTS[role]
    if role!='helper':
        compare(role,body['per_depfile_source_hashes'],donor,{n:body['source_hashes'][n] for n in ADDED|CHANGED})
    for name,text in body['additional_exact_tests'].items():
        passed(text,name)


def helper_proof(b,proof,original,read):
    target=read(exact(b['access'],HELPER/'accepted-build.json'))
    assert target['compiler_acceptance']==b['helper'] and target['source_hashes']==original['source_hashes']
    assert target['invocation_id']==original['invocation_id']
    actor=exact(target['artifact'],HELPER/NAMES['helper'])
    assert actor['sha256']==original['artifact']['sha256'] and target['publication_authorized'] is False
    install=read(exact(target['installation'],HELPER/'deployment-seal-receipt.json'))
    assert install['destination']==str(HELPER) and install['sealer_sha256']==SEALER
    assert install['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert len(install['members'])==1
    member=install['members'][0]
    assert member==dict(name=NAMES['helper'],mode='0555',sha256=actor['sha256'],bytes=member['bytes'],
                        source=original['artifact']['path'])
    assert 0<member['bytes']<=512<<20
    assert all(install[k] is False for k in ('remote_mutations','r2_mutations','replay_launch_authorized','publication_authorized'))
    deployment=read(exact(target['build'],HELPER/'output/build.json'))
    assert deployment==dict(proof,schema='foundation-epoch256-deployed-write-helper-build-v1',artifact=actor,
        build_output=original['native_build'],compiler_acceptance=b['helper'],installation=target['installation'])
    assert target==dict(original,schema='foundation-epoch256-write-helper-acceptance-v1',artifact=actor,
        build=target['build'],drain=target['drain'],compiler_acceptance=b['helper'],installation=target['installation'])
    assert read(exact(target['drain'],HELPER/'verified-drain.json'))==dict(read(b['drains']['helper']),
        build=target['build'],compiler_drain=b['drains']['helper'])


def validate_controls(b,read,git,tip):
    assert set(b)==KEYS and b['donor_controls']==PRIOR_REF
    donor=previous(read)
    assert b['collector']==donor['collector'] and b['drains']['collector']==donor['drains']['collector']
    collector=read(b['collector'])
    assert collector['source_revision']==DONOR and collector['tests_passed'] is True
    assert (len(collector['source_hashes']),len(collector['additional_exact_tests']))==COUNTS['collector']
    old=read(PRIOR_POLICY)
    assert b['source_policy']==pin(BASE_DIR/'source-policy.json',POLICY_SHA)
    policy=read(b['source_policy'])
    assert policy['base']==BASE and policy['donor']==PRIOR_REF and policy['publication_authorized'] is False
    assert policy['admission_issued'] is False and policy['aliases']==dict(old['aliases'],**ALIAS)
    assert old['published'].items()<=policy['published'].items()
    assert set(policy['published'])-set(old['published'])==ADDED|set(ALIAS.values())
    assert len(policy['published'])==1027 and policy['compiled_unique']==929
    prepared=read(exact(b['prepared'],BASE_DIR/'prepared-kits.json'))
    sealed=read(exact(b['sealed'],BASE_DIR/'sealed-kits.json'))
    assert set(prepared)==set(sealed)==set(ROLES)
    assert set(b['drains'])==set(ROLES)|{'collector'}
    assert digest(prepared)==policy['static_rows_sha256']
    builds={'collector':collector}
    for role,row in prepared.items():
        files=seal(role,row,sealed[role],read)
        result=read(b[role])
        admitted,proof=receipt(role,b[role],result,b['drains'][role],read,kit(role),revision(role))
        assert admitted['source']==files['sources.json'] and admitted['actor']==files['build.py']
        assert admitted['deployment_plan']==row['plan'] and admitted['roster_release']==PRIOR_RELEASE
        assert admitted['fleet_acceptance']==donor['fleet']
        assert admitted['control_pair']['scope_bindings']==donor
        assert admitted['control_pair']['report']==admitted['completed_report']
        spec=read(admitted['source'])
        assert len(spec['commands'])==(2 if role=='helper' else 3)
        assert len(spec['dependency_hashes'])==(9 if role=='helper' else 34)
        assert spec['source_revision']==revision(role) and result['source_hashes'].items()<=spec['sources'].items()
        prev=PRIOR_HELPER if role=='helper' else donor[role]
        assert row['donor_acceptance']==prev
        fields(role,row,result,read(prev))
        if role=='helper':
            assert proof['manifest_sha256']==MANIFEST_SHA and proof['source_hashes']==spec['sources']
            assert proof['schema']=='foundation-epoch256-write-helper-build-v1'
            assert spec['manifest']==pin(HTREE/MANIFEST,MANIFEST_SHA)
            helper_proof(b,proof,result,read)
            for rev in (HREV,PRIVATE,tip):
                for path,sha in {**spec['sources'],MANIFEST:MANIFEST_SHA}.items():
                    assert hashlib.sha256(git('show',rev+':'+path)).hexdigest()==sha
        else:
            builds[role]=result
    release=read(exact(b['roster_release'],kit('native')/'native-roster-release.json'))
    assert release==dict(schema='foundation-private-verification-roster-release-v1',
        roster=builds['native']['artifact'],build=b['native'],source_revision=PRIVATE,
        producer_admitted=False,publication_authorized=False)
    assert builds['fleet']['native_registry_test_prerequisite']==b['registry']
    assert read(exact(b['registry'],kit('fleet')/'native-registry-tests.json'))==registry(
        read(donor['registry']),donor,b['native'],builds['native'],b['roster_release'],prepared['native']['additional_tests'])
    assert builds['native']['per_depfile_source_hashes'][LIB]==builds['fleet']['per_depfile_source_hashes'][LIB]
    proof=exact_sources(policy,builds,git,tip)
    return dict(builds=builds,release=release,proof=proof)


def verify(scope, builds, release, read, git, tip):
    assert scope['private']==PRIVATE and scope['restored']==scope['published']==RESTORED
    binding={k:scope[k] for k in KEYS}
    assert scope['qualified']==pin(BASE_DIR/'qualified-controls.json',scope['qualified']['sha256'])
    assert read(scope['qualified'])==dict(schema=SCHEMA,scope_bindings=binding,
        private=PRIVATE,restored=RESTORED,publication_authorized=False,admission_issued=False)
    review=validate_controls(binding,read,git,tip)
    assert review['builds']==builds and review['release']==release
    return review['proof']
