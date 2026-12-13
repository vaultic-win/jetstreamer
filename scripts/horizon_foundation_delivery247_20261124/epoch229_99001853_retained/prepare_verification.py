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
RUNTIME = V / 'horizon229-99001853-retained-disk-v1'
STATE = V / 'horizon229-99001853-retained-private-verification-v1'
SOURCE = 'scripts/horizon_foundation_delivery247_20261124/epoch229_99001853_retained/verify_private.py'
WATCHER = 'epoch229-99001853-retained-disk-terminal-v1.service'
DISPATCH = 'foundation-229-99001853-retained-verification-dispatch-v1.service'
COLLECT = 'foundation-229-99001853-retained-verification-collect-v1.service'
PRODUCER = 'horizon-qualify-229-99001853-retained-disk-v1.service'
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
    cli.add_argument('--after229-dispatches',nargs=4,required=True)
    cli.add_argument('--registration-sha',required=True)
    cli.add_argument('--producer-release-sha',required=True)
    cli.add_argument('--stage',required=True,type=Path)
    args=cli.parse_args()
    assert __debug__ and os.geteuid()==0 and re.fullmatch('[0-9a-f]{40}',args.revision)
    binder=Path(__file__).resolve().with_name("seal_dispatch.py")
    assert hashlib.sha256(binder.read_bytes()).hexdigest()=="d54d57b3687a01e88320becfbfc9373d65adff5eb44ef7fb2b8ae50af1da06b5"
    binding=runpy.run_path(str(binder))
    producer, v, h=binding["qualified"](args)
    assert binding["sha"](v["encoded"](producer))==args.producer_release_sha
    tip=h['git']('rev-parse','origin/account-updates').decode().strip()
    own_source='scripts/horizon_foundation_delivery247_20261124/epoch229_99001853_retained/prepare_verification.py'
    assert h['git']('show',tip+':'+own_source)==h['git']('show',args.revision+':'+own_source)==Path(__file__).read_bytes()
    h['git']('merge-base','--is-ancestor',args.revision,tip)
    actor=h['git']('show',args.revision+':'+SOURCE)
    assert actor==h['git']('show',tip+':'+SOURCE)
    registration=h['reference'](RUNTIME/'cadence-registration.json')
    assert registration['sha256']==args.registration_sha and re.fullmatch('[0-9a-f]{64}',args.producer_release_sha)
    launch=h['bound'](registration)
    assert launch['unit']==PRODUCER and re.fullmatch('[0-9a-f]{32}',launch['invocation_id'])
    assert launch['profile']==h['reference'](RUNTIME/'profile.json')
    assert launch["profile"] == producer["retained229_99001853"]["profile"]
    assert actor==Path(__file__).resolve().with_name("verify_private.py").read_bytes()
    receipts=producer["native_builds"]
    images=dict(roster=producer["roster"],collector=producer["retained229_99001853"]["collector"],fleet=producer["fleet"])
    watcher=h["bound"](h["reference"](RUNTIME/"terminal-watcher.json"))
    assert watcher["unit"]==WATCHER and watcher["registration"]==registration
    assert watcher["artifact"]==images["collector"] and watcher["publication_authorized"] is False
    boot=producer["boot_id"]
    assert not STATE.exists() and args.stage.is_absolute() and not args.stage.exists()
    args.stage.mkdir(mode=0o700)
    def write(name,data):
        p=args.stage/name
        with p.open('xb') as f:
            os.fchmod(f.fileno(),0o400);f.write(data);f.flush();os.fsync(f.fileno())
        return p
    def encode(body):return (json.dumps(body,indent=2,sort_keys=True)+'\n').encode()
    actor_source=write('verify-private.py',actor)
    release=dict(schema='foundation-epoch229-retained-99001853-verification-release-v1',source_revision=args.revision,
        boot_id=boot,publication_authorized=False,registration=registration,producer_invocation=launch['invocation_id'],
        producer_release={'path':str(RUNTIME/f'dispatch-release-{args.producer_release_sha}.json'),'sha256':args.producer_release_sha},
        native_builds=receipts,roster=images['roster'],collector=images['collector'],fleet=images['fleet'])
    assert h['bound'](release['producer_release']) == producer
    release_source=write('verification-release.json',encode(release))
    release_ref={'path':str(STATE/'verification-release.json'),'sha256':hashlib.sha256(release_source.read_bytes()).hexdigest()}
    reader_build=h['bound']({'path':str(V/'horizon296-current-reader-build-v1/output/build.json'),
        'sha256':'54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff'})
    scope=dict(schema='foundation-epoch229-99001853-private-verification-scope-v1',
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
