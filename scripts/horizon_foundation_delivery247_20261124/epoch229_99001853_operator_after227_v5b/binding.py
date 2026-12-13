"""Bind an additive E229 V5b operator to its own seal and the unchanged V5 runtime."""
from pathlib import Path
import hashlib
import json
import os
import re
import stat

OPERATOR=Path('/var/lib/jetstreamer/horizon229-99001853-operator-after227-dec13-v5b')
STATE=Path('/var/lib/jetstreamer/horizon229-99001853-retained-disk-v5')
AUDIT=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/229-99001853-joint-controls-after227-dec13-v5b')
QUALIFIED=AUDIT.with_name(AUDIT.name.removesuffix('b'))/'qualified-controls.json'
PREFIX='horizon229-99001853-joint-controls-after227-dec13-v5b-'
SCOPE_SHA='ac07e87762550219fd26e99dd6b8f7a49ae9c098098ddffbc642be9fa75dc1b0'
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
MEMBERS={'startup.py','strict_prefix.py','placement.py','binding.py','scope.json'}


def checked(reference,mode=None):
    assert set(reference)=={'path','sha256'} and re.fullmatch('[a-f0-9]{64}',reference['sha256'])
    p=Path(reference['path'])
    assert p.is_absolute() and p.resolve(strict=True)==p
    before=p.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid==before.st_gid==0
    assert stat.S_IMODE(before.st_mode) in ({mode} if mode is not None else {0o400,0o444})
    assert 0<before.st_size<=32<<20
    with p.open('rb') as f:
        raw=f.read((32<<20)+1)
        opened=os.fstat(f.fileno())
    after=p.lstat()
    fields=('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns','st_uid','st_gid','st_mode','st_nlink')
    assert all(getattr(before,k)==getattr(opened,k)==getattr(after,k) for k in fields)
    assert len(raw)==before.st_size and hashlib.sha256(raw).hexdigest()==reference['sha256']
    return raw


def seal_fields(seal,destination,names):
    assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert seal['destination']==str(destination) and seal['sealer_sha256']==SEALER_SHA
    assert all(seal[k] is False for k in ('publication_authorized','replay_launch_authorized','remote_mutations','r2_mutations'))
    rows=seal['members']
    assert len(rows)==len(names) and {r['name'] for r in rows}==set(names)
    assert all(r['mode']=='0444' and 0<r['bytes']<=32<<20 for r in rows)
    return {r['name']:dict(path=str(destination/r['name']),sha256=r['sha256']) for r in rows}


def check(seal_sha,entrypoint):
    assert __debug__ and os.geteuid()==0 and Path(__file__)==OPERATOR/'binding.py'
    assert entrypoint in (OPERATOR/'startup.py',OPERATOR/'strict_prefix.py')
    own=dict(path=str(OPERATOR/'deployment-seal-receipt.json'),sha256=seal_sha)
    receipt=json.loads(checked(own))
    members=seal_fields(receipt,OPERATOR,MEMBERS)
    bodies={name:checked(r,0o444) for name,r in members.items()}
    assert all(len(bodies[r['name']])==r['bytes'] for r in receipt['members'])
    assert members['scope.json']['sha256']==SCOPE_SHA
    scope=json.loads(bodies['scope.json'])
    assert scope['schema']=='foundation-229-v5b-operator-scope-v1'
    assert scope['operator']==str(OPERATOR) and scope['runtime']==str(STATE)
    assert scope['audit']==str(AUDIT) and scope['qualified']==str(QUALIFIED)
    assert scope['replacement_native']==str(STATE.parent/(PREFIX+'native'))
    assert scope['control_issuer_unchanged'] is scope['startup_operator_replaced'] is scope['runtime_launcher_preserved'] is True and scope['runtime_resealed'] is False
    assert all(scope[k] is False for k in ('producer_started','verifier_started','guard_started','admission_issued','publication_authorized'))
    original=json.loads(checked(scope['runtime_seal']))
    runtime=seal_fields(original,STATE,scope['runtime_members'])
    assert len(runtime)==14
    for row in original['members']:
        name=row['name'];record=scope['runtime_members'][name]
        assert record==dict(sha256=row['sha256'],bytes=row['bytes'])
        assert len(checked(runtime[name],0o444))==row['bytes']
    return dict(operator_seal=own,operator_scope=members['scope.json'],runtime_seal=scope['runtime_seal'],
                members=members,runtime_members=runtime,scope=scope,admission_issued=False,publication_authorized=False)


def release_fields(release,qualified,contract):
    assert release['qualified_controls']==dict(path=str(QUALIFIED),sha256=release['qualified_controls']['sha256'])
    scope=qualified['scope_bindings']
    assert release['contract']==scope['contract']==dict(path=str(AUDIT/'contract.json'),sha256=scope['contract']['sha256'])
    assert release['compiler_controls']==contract['compiler_controls']
    assert release['source_revision']==qualified['private']==contract['private']
    assert qualified['restored']==contract['restored']
    assert release['native_builds']=={public:scope[role] for public,role in [('roster','native'),('collector','collector'),('fleet','fleet')]}
    for role in ('native','collector','fleet'):
        root=STATE.parent/(PREFIX+role)
        assert scope[role]==dict(path=str(root/'accepted-build.json'),sha256=scope[role]['sha256'])
        assert scope['drains'][role]==dict(path=str(root/'verified-drain.json'),sha256=scope['drains'][role]['sha256'])
        assert contract['roles'][role]['kit']==str(root)
    assert release['native_release']==scope['roster_release']==dict(path=str(STATE.parent/(PREFIX+'native')/'native-roster-release.json'),sha256=scope['roster_release']['sha256'])
    assert release['roster']['path']==str(STATE.parent/(PREFIX+'native')/'output/horizon-native262-foundation-roster')
    assert scope['source_policy']==contract['source_policy']==dict(path=str(AUDIT/'source-policy.json'),sha256=scope['source_policy']['sha256'])
    assert release['source_policy']['sha256']==scope['source_policy']['sha256']
    assert all(v['publication_authorized'] is False for v in (release,qualified,contract))
    return True


def authority(proof,revision):
    assert re.fullmatch('[a-f0-9]{40}',revision)
    assert set(proof['members'])==MEMBERS and proof['operator_scope']==proof['members']['scope.json']
    assert proof['operator_scope']['sha256']==SCOPE_SHA
    body=dict(schema='foundation-229-v5b-actual-operator-authority-v1',operator_revision=revision,
              operator_seal=proof['operator_seal'],operator_scope=proof['operator_scope'],
              launcher=proof['members']['startup.py'],strict_operator=proof['members']['strict_prefix.py'],
              placement=proof['members']['placement.py'],binding=proof['members']['binding.py'],
              retained_launcher=proof['runtime_members']['launch.py'],runtime_seal=proof['runtime_seal'],
              runtime_changed=False,compiled_actors_changed=False,admission_issued=False,publication_authorized=False)
    raw=(json.dumps(body,sort_keys=True,indent=2)+'\n').encode()
    return dict(body,proof_sha256=hashlib.sha256(raw).hexdigest())


def validate_release(release,proof):
    assert proof['operator_scope']['sha256']==SCOPE_SHA and proof['scope']['replacement_native']==str(STATE.parent/(PREFIX+'native'))
    assert release['runtime_seal']==proof['runtime_seal']
    assert release['startup_operator']==authority(proof,release['operator_revision'])
    enrolled=release['retained229_99001853_v5']
    for key,name in [('launcher','launch.py'),('actor','actor.py'),('profile','profile.json'),('preflight','preflight.json')]:
        assert enrolled[key]==proof['runtime_members'][name]
    qualified=json.loads(checked(release['qualified_controls']))
    contract=json.loads(checked(release['contract']))
    release_fields(release,qualified,contract)
    # The original placement/source gate still performs the complete compiled-source,
    # successful-test, PID 1 drain, retained-owner and current-capacity checks.
    return True
