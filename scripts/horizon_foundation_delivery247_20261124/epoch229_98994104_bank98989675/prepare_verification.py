"""Seal a separate verification release; preserve the running producer and its release."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess

V = Path('/var/lib/jetstreamer')
RUNTIME = V / 'horizon229-98994104-bank98989675-disk-v1'
STATE = V / 'horizon229-98994104-bank98989675-private-verification-v1'
SOURCE = 'scripts/horizon_foundation_delivery247_20261124/epoch229_98994104_bank98989675/verify_private.py'
WATCHER = 'epoch229-98994104-bank98989675-disk-terminal-v1.service'
DISPATCH = 'foundation-229-98994104-bank98989675-verification-dispatch-v1.service'
COLLECT = 'foundation-229-98994104-bank98989675-verification-collect-v1.service'
PRODUCER = 'horizon-qualify-229-98994104-bank98989675-disk-v1.service'
SEALER = V / 'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'


def render(scope_sha):
    assert re.fullmatch('[0-9a-f]{64}',scope_sha)
    common = '''[Service]
Type=exec
AllowedCPUs=7
CPUAffinity=7
MemoryMax=1G
MemorySwapMax=0
TasksMax=64
RuntimeMaxSec=180
PrivateNetwork=yes
NoNewPrivileges=yes
UMask=0077
KillMode=control-group
Restart=no
'''
    return {
        DISPATCH: f'[Unit]\nDescription=Admit independent causal epoch 229 PoH after terminal drain\nAfter={WATCHER}\n'+common+
            f'ExecStart=/usr/bin/python3 -IB {STATE}/verify-private.py dispatch {scope_sha}\n',
        COLLECT: '[Unit]\nDescription=Collect independent causal epoch 229 PoH after verifier drain\n'+common+
            f'ExecStart=/usr/bin/python3 -IB {STATE}/verify-private.py collect\n',
        'terminal-onsuccess.conf': f'[Unit]\nOnSuccess={DISPATCH}\n',
    }


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ('roster','collector','fleet'):
        cli.add_argument('--'+key,required=True,type=Path)
    cli.add_argument('--revision',required=True)
    cli.add_argument('--registration-sha',required=True)
    cli.add_argument('--producer-release-sha',required=True)
    cli.add_argument('--stage',required=True,type=Path)
    args=cli.parse_args()
    assert __debug__ and os.geteuid()==0 and re.fullmatch('[0-9a-f]{40}',args.revision)
    launcher=RUNTIME/'launch.py'
    assert hashlib.sha256(launcher.read_bytes()).hexdigest()=='6e2f09911d20ffcc1e90caff0a7b8462ff50e333cd0974fb5a0c945fb4dc0e43'
    h=runpy.run_path(str(launcher))['common']()
    tip=h['git']('rev-parse','origin/account-updates').decode().strip()
    own_source='scripts/horizon_foundation_delivery247_20261124/epoch229_98994104_bank98989675/prepare_verification.py'
    assert h['git']('show',tip+':'+own_source)==Path(__file__).read_bytes()
    h['git']('merge-base','--is-ancestor',args.revision,tip)
    actor=h['git']('show',args.revision+':'+SOURCE)
    assert actor==h['git']('show',tip+':'+SOURCE)
    registration=h['reference'](RUNTIME/'cadence-registration.json')
    assert registration['sha256']==args.registration_sha and re.fullmatch('[0-9a-f]{64}',args.producer_release_sha)
    launch=h['bound'](registration)
    assert launch['unit']==PRODUCER and re.fullmatch('[0-9a-f]{32}',launch['invocation_id'])
    assert launch['profile']==h['reference'](RUNTIME/'profile.json')
    receipts={};images={}
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    revisions=set()
    for label in ('roster','collector','fleet'):
        proof=h['reference'](getattr(args,label));b=h['bound'](proof)
        assert b['tests_passed'] and b['publication_authorized'] is False and b['source_hashes']
        assert b['artifact']==h['reference'](b['artifact']['path'])
        h['git']('merge-base','--is-ancestor',b['source_revision'],tip)
        gate_path=Path(__file__).resolve().parent.parent/'epoch230_99698428_retained_v3/source_gate.py'
        assert hashlib.sha256(gate_path.read_bytes()).hexdigest()=='0dd7b67eedaf55dfa358a65938f14e6e787484f0e2198a3fcc92a370c14132c1'
        assert gate_path.read_bytes()==h['git']('show',tip+':scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_retained_v3/source_gate.py')
        assert gate_path.read_bytes()==h['git']('show',args.revision+':scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_retained_v3/source_gate.py')
        registered=runpy.run_path(str(gate_path))['verify'](label,b,args.revision,tip)
        assert registered==b['source_revision']
        if label=='collector':
            module='scripts/horizon_foundation_delivery247_20261124/epoch229_'
            for number,ordinal in (('98989414','fifth'),('98989676','sixth')):
                for suffix in ('_closure.rs','_discriminator.rs','-source-fixture.json'):
                    assert module+number+'_candidate/'+ordinal+suffix in b['source_hashes']
                assert 'tools/horizon266-overlap-compare/src/terminal/'+ordinal+'-terminal-policy-fixture.json' in b['source_hashes']
            assert 'tools/horizon266-overlap-compare/src/terminal/hourly229_sixth_causal.rs' in b['source_hashes']
            assert 'tools/horizon266-overlap-compare/src/terminal/hourly229_98994104_sixth.rs' in b['source_hashes']
        else:
            for key in ('scripts/horizon_foundation_delivery247_20261124/epoch229_98994104_bank98989675/verify_private.py','tools/singleton211-launch/src/native262/foundation_roster/sixth229_98994104.rs','tools/singleton211-launch/src/native262/foundation_roster/strict229_sixth.rs'):
                assert key in b['source_hashes'],key
        required={'roster':'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs',
            'collector':'tools/horizon266-overlap-compare/src/terminal/causal229_sixth_poh.rs',
            'fleet':'jetstreamer-r2/src/fleet/focused_foundation.rs'}[label]
        assert required in b['source_hashes']
        if label in ('roster','fleet'):
            assert b['source_hashes'][SOURCE]==hashlib.sha256(actor).hexdigest()
        build_launch=h['bound'](b['launch']);unit=h['bound'](build_launch['admission'])['unit'];iid=build_launch['owner']['InvocationID']
        h['drained'](unit)
        assert b['pid1_success']==h['clean_success'](unit,iid,boot.replace('-',''))
        receipts[label]=proof;images[label]=b['artifact'];revisions.add(registered)
    assert len(revisions)==1
    assert not STATE.exists() and args.stage.is_absolute() and not args.stage.exists()
    args.stage.mkdir(mode=0o700)
    def write(name,data):
        p=args.stage/name
        with p.open('xb') as f:
            os.fchmod(f.fileno(),0o400);f.write(data);f.flush();os.fsync(f.fileno())
        return p
    def encode(body):return (json.dumps(body,indent=2,sort_keys=True)+'\n').encode()
    actor_source=write('verify-private.py',actor)
    release=dict(schema='foundation-epoch229-sixth-98994104-verification-release-v1',source_revision=args.revision,
        boot_id=boot,publication_authorized=False,registration=registration,producer_invocation=launch['invocation_id'],
        producer_release={'path':str(RUNTIME/f'dispatch-release-{args.producer_release_sha}.json'),'sha256':args.producer_release_sha},
        native_builds=receipts,roster=images['roster'],collector=images['collector'],fleet=images['fleet'])
    h['bound'](release['producer_release'])
    release_source=write('verification-release.json',encode(release))
    release_ref={'path':str(STATE/'verification-release.json'),'sha256':hashlib.sha256(release_source.read_bytes()).hexdigest()}
    reader_build=h['bound']({'path':str(V/'horizon296-current-reader-build-v1/output/build.json'),
        'sha256':'54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff'})
    scope=dict(schema='foundation-epoch229-98994104-private-verification-scope-v1',
        actor={'path':str(STATE/'verify-private.py'),'sha256':hashlib.sha256(actor).hexdigest()},
        actor_source=SOURCE,actor_revision=args.revision,producer=PRODUCER,reader=reader_build['artifacts']['verify_archive'],
        guarded_replay_profile=h['reference'](RUNTIME/'profile.json'),roster_release=release_ref,
        verification_roster=receipts['roster'],verifier_cpus=[0,1],handback_unit=DISPATCH,
        collection_unit=COLLECT,publication_authorized=False)
    scope_source=write('dispatch-scope.json',encode(scope))
    scope_sha=hashlib.sha256(scope_source.read_bytes()).hexdigest()
    rendered=render(scope_sha)
    members=[actor_source,release_source,scope_source]+[write(name,body.encode()) for name,body in rendered.items()]
    plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(STATE),
        members=[dict(name=p.name,source=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),mode=0o400) for p in members])
    plan_source=write('deployment-plan.json',encode(plan))
    assert hashlib.sha256(SEALER.read_bytes()).hexdigest()==SEALER_SHA
    subprocess.run([str(SEALER),str(plan_source),'--plan-sha256',hashlib.sha256(plan_source.read_bytes()).hexdigest(),
        '--self-sha256',SEALER_SHA],check=True)
    v=runpy.run_path(str(STATE/'verify-private.py'))
    assert v['verification_roster'](release,scope['actor'])==images['roster']
    actual_plan=v['plan']()
    assert actual_plan['reader']==scope['reader']
    subprocess.run(['systemd-analyze','verify',str(STATE/DISPATCH),str(STATE/COLLECT)],
        env=dict(os.environ,SYSTEMD_UNIT_PATH=f'{STATE}:/run/systemd/system:/usr/lib/systemd/system'),check=True,timeout=30)
    result=h['publish'](STATE/'prepared.json',dict(release=release_ref,scope=h['reference'](STATE/'dispatch-scope.json'),
        source_check=actual_plan,registration=registration,units_installed=False,automatic_full_poh_installed=False,
        requires_root_timed_installation=True,producer_release_unchanged=True,publication_authorized=False))
    print(json.dumps(result))


if __name__=='__main__':main()
