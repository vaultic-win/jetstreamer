"""Produce and, when requested, Rust-seal a separate strict recovery generation.

Only the E231 v989 Rust comparator executes the retained-prefix algorithm.
Every current control, the historical build tree and all comparator inputs
are checked against their own immutable records.
"""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
A = runpy.run_path(str(HERE/'verify_private.py'))
P = A['phase']('strict')
STATE = P['state']
V = A['V']
SEALER = V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
INSTALL = 'foundation231-99950049-strict-recovery-install-v1.scope'
REGISTRY = 'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs'
DIR = Path(A['SOURCE']).parent
FILES = ('verify_private.py','prepare.py','install.py','accept.py','review_retained.py','test_recovery.py','recovery-selectors.json')


def compiler_chain(kind,packet,reference,accepted,launch,admission,drain,revision):
    kit=Path(packet['kit'])
    assert kit.parent==V and kit.name.endswith('-'+kind) and kit.name.startswith('horizon')
    assert packet['source_revision']==accepted['source_revision']==revision
    assert reference['path']==str(kit/'accepted-build.json')
    assert accepted['tests_passed'] is True and accepted['publication_authorized'] is False
    assert Path(accepted['artifact']['path']).parent==kit/'output'
    unit=packet['unit'];owner=launch['owner'];iid=owner['InvocationID']
    assert re.fullmatch('qa-foundation-[a-zA-Z0-9-]+-'+kind+r'\.service',unit)
    assert re.fullmatch('[0-9a-f]{32}',iid) and int(owner['MainPID'])>0
    assert unit==admission['unit']==drain['unit']
    assert owner['ControlGroup']=='/system.slice/'+unit
    assert drain['invocation_id']==iid and drain['physically_drained'] is True
    assert drain['publication_authorized'] is admission['publication_authorized'] is False
    assert accepted['launch']==drain['launch'] and accepted['launch']['path']==str(kit/'launch.json')
    assert launch['admission']['path']==str(kit/'admission.json')
    assert accepted['native_build']==drain['build'] and drain['build']['path']==str(kit/'output/build.json')
    assert drain['pid1_success']==accepted['pid1_success']
    if 'invocation_id' in accepted:assert accepted['invocation_id']==iid
    if 'admission' in accepted:assert accepted['admission']==launch['admission']
    boot=re.search(r'(?:^|;)b=([0-9a-f]{32})(?:;|$)',drain['pid1_success']).group(1)
    for test in packet['additional_tests']:A['test_passed'](accepted,test['name'])
    return dict(acceptance=reference,unit=unit,invocation_id=iid,boot_id=boot,
                pid1_success_cursor=drain['pid1_success'],drained=True,cgroup_gone=True)


def registry_prerequisites(gate,prior,accepted,revision):
    assert gate['source_revision']==gate['native_source_revision']==revision
    assert gate['fleet_test_execution_claimed'] is False
    assert gate['compiled_input_count']==len(accepted['source_hashes'])
    required=set(prior['selectors'])|{A['NATIVE_TEST']}
    assert required<=set(gate['selectors']) and len(gate['selectors'])==len(set(gate['selectors']))
    for name in gate['selectors']:A['test_passed'](accepted,name)


def controls(packet_ref,native_ref,fleet_ref):
    packet=A['bound'](packet_ref);native=A['bound'](native_ref)
    assert set(packet) in ({"native","fleet"},{"native","collector","fleet"})
    assert native['schema']=='foundation-private-verification-roster-release-v1'
    assert native['producer_admitted'] is native['publication_authorized'] is False
    assert native_ref['path']==str(Path(packet['native']['kit'])/'native-roster-release.json')
    refs=dict(native=native['build'],fleet=fleet_ref)
    records={};builds={}
    for kind,reference in refs.items():
        kit=Path(packet[kind]['kit'])
        assert packet[kind]['sealed'] is True
        assert packet[kind]['seal']==A['ref'](kit/'deployment-seal-receipt.json')
        sealing=A['bound'](packet[kind]['seal'])
        assert sealing['destination']==str(kit) and sealing['plan_sha256']==packet[kind]['plan']['sha256']
        accepted=A['bound'](reference);launch=A['bound'](accepted['launch'])
        admission=A['bound'](launch['admission'])
        drain_ref=A['ref'](kit/'verified-drain.json');drain=A['bound'](drain_ref)
        proof=compiler_chain(kind,packet[kind],reference,accepted,launch,admission,drain,native['source_revision'])
        assert accepted['native_build']==A['ref'](kit/'output/build.json')
        built=A['bound'](accepted['native_build'])
        assert built['artifact']==accepted['artifact'] and built['invocation_id']==proof['invocation_id']
        assert built['admission']==launch['admission'] and built['publication_authorized'] is False
        assert built['source_hashes']==accepted['source_hashes']
        assert built['additional_exact_tests']==accepted['additional_exact_tests']
        assert accepted['artifact']==A['ref'](accepted['artifact']['path'])
        event=A['pid1_success'](proof['unit'],proof['invocation_id'],proof['boot_id'])
        assert event['__CURSOR']==proof['pid1_success_cursor']
        A['helper']()['drained'](proof['unit'])
        for path in accepted['source_hashes']:
            assert path and not Path(path).is_absolute() and '..' not in Path(path).parts
            assert A['file_sha'](REPO/path)==accepted['source_hashes'][path],path
        records[kind]=proof|dict(drain=drain_ref)
        builds[kind]=accepted
    assert native['roster']==builds['native']['artifact']
    actor=A['file_sha'](HERE/'verify_private.py')
    for kind in ('native','fleet'):
        assert builds[kind]['source_hashes'][A['SOURCE']]==actor
        assert builds[kind]['source_hashes'][REGISTRY]==A['file_sha'](REPO/REGISTRY)
    A['test_passed'](builds['native'],A['NATIVE_TEST'])
    prerequisite=builds['fleet']['native_registry_test_prerequisite']
    assert prerequisite==A['ref'](Path(packet['fleet']['kit'])/'native-registry-tests.json')
    gate=A['bound'](prerequisite)
    assert gate['native_acceptance']==refs['native'] and gate['native_release']==native_ref
    assert gate['native_source_revision']==native['source_revision']
    assert gate['native_launch']==builds['native']['launch']
    baseline=A['bound'](A['BASE_ACCEPTED']['fleet'])
    prior=A['bound'](baseline['native_registry_test_prerequisite'])
    registry_prerequisites(gate,prior,builds['native'],native['source_revision'])
    return native,refs,records,builds


def scope_for(release_ref,release):
    scope=dict(schema='foundation-epoch231-99950049-strict-recovery-scope-v1',phase='strict',
        actor=dict(path=str(STATE/'verify-private.py'),sha256=release['actor_sha256']),actor_source=A['SOURCE'],
        producer=A['PRODUCER'],watcher=A['WATCHER'],
        producer_launch=A['LAUNCH'],producer_boot_id=release['producer_boot_id'],guarded_replay_profile=A['PROFILE'],
        verification_release=release_ref,verification_roster=release['accepted_controls']['native'],
        reader=A['COMPARATOR'],handback_unit=P['dispatch'],worker_unit=P['unit'],collection_unit=P['collect'],
        verifier_cpus=sorted(A["CPUS"]),admin_cpu=A["ADMIN_CPU"],memory_bytes=A['RAM'],evidence_bytes=A['EVIDENCE'],
        timeout_seconds=P['timeout'],comparison_timeout_seconds=P['timeout']-90,
        terminal=A['FINAL'],full_poh=A['FULL'],full_poh_invocation=A['FAILED_IID'],
        original_launch=A['ORIGINAL'],original_unit_succeeded=False,repeat_full_poh=False,failed_invocation=A['FAILED_IID'],failure=A['FAILURE'],
        normalization_authorized=False,publication_authorized=False,replay_authorized=False)
    A['scope_fields'](scope,P)
    return scope


def render(scope_sha):
    assert re.fullmatch('[0-9a-f]{64}',scope_sha)
    common="""[Service]
Type=exec
AllowedCPUs=44
CPUAffinity=44
MemoryMax=1G
MemorySwapMax=0
TasksMax=64
RuntimeMaxSec=240
PrivateNetwork=yes
NoNewPrivileges=yes
UMask=0077
KillMode=control-group
Restart=no
LimitFSIZE=64M
CapabilityBoundingSet=CAP_DAC_OVERRIDE
AmbientCapabilities=CAP_DAC_OVERRIDE
ProtectSystem=strict
ProtectHome=read-only
"""
    common+='ReadOnlyPaths='+' '.join(A['protected_members'](P))+'\n'
    cmd=f'ExecStart=/usr/bin/python3 -IB {STATE}/verify-private.py '
    # Retain only the native roster writer's parent as a broad writable path
    # during dispatch. Explicitly protect all the original E231 evidence.
    originals=[A['OLD'],A['PRODUCTION'],A['PRIOR_STATE']]
    dispatch=common+'ReadOnlyPaths='+' '.join(map(str,originals))+'\n'
    return {
        P['dispatch']:'[Unit]\nDescription=Admit epoch 231 strict recovery\n'+dispatch+
            f'ReadWritePaths={V}\n'+cmd+'dispatch '+scope_sha+'\n',
        P['collect']:'[Unit]\nDescription=Collect epoch 231 strict recovery after success\n'+common+
            f'ReadWritePaths={STATE}\n'+cmd+'collect\n',
    }


def source_tip():
    tip=A['git']('rev-parse','origin/account-updates').decode().strip()
    def git(*args):
        return subprocess.check_output(['/usr/bin/git','-c','safe.directory='+str(REPO),'-C',str(REPO),*args],timeout=60)
    revision=git('rev-parse','HEAD').decode().strip()
    git('merge-base','--is-ancestor',revision,tip)
    assert git('rev-parse','origin/account-updates').decode().strip()==tip
    for name in FILES:
        key=str(DIR/name)
        assert git('show',revision+':'+key)==(HERE/name).read_bytes()==git('show',tip+':'+key)
    return revision,tip


def make_release(refs):
    operator,tip=source_tip()
    native,accepted,drains,builds=controls(**refs)
    A['git']('merge-base','--is-ancestor',native['source_revision'],operator)
    old=A['bound'](A['OLD_RELEASE'])
    assert old['boot_id'].replace('-','')==A['BOOT_ID']
    released=dict(schema='foundation-epoch231-99950049-strict-recovery-release-v1',
        source_revision=native['source_revision'],operator_revision=operator,profile=A['PROFILE'],
        launch=A['LAUNCH'],prior_release=A['OLD_RELEASE'],producer_boot_id=A['BOOT_ID'],
        original_launch=A['ORIGINAL'],accepted_controls=accepted,actual_compiler_drains=drains,
        actor_sha256=A['file_sha'](HERE/'verify_private.py'),registry_sha256=A['file_sha'](REPO/REGISTRY),
        native_release=refs['native_ref'],compiler_packet=refs['packet_ref'],roster=native['roster'],
        comparator=A['COMPARATOR'],comparator_acceptance=old['native_builds']['collector'],
        reader_build_drain=A['READER_DRAIN'],reader_source_equivalence=A['READER_SOURCE'],
        reader=A['READER'],reader_build=A['READER_BUILD'],fleet=builds['fleet']['artifact'],
        full_poh=A['FULL'],terminal=A['FINAL'],failure=A['FAILURE'],fitter=A['FIT'],projector=A['PROJECTOR'],
        helper=A['HELPER'],repeat_full_poh=False,replay_authorized=False,normalization_authorized=False,publication_authorized=False)
    released['source_equivalence']=A['verify_sources'](released,tip)
    A['history']()
    return released


def main():
    assert __debug__ and os.geteuid()==0
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('packet','native','fleet'):
        parser.add_argument('--'+name,nargs=2,required=True,metavar=('PATH','SHA256'))
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--seal',action='store_true')
    args=parser.parse_args()
    refs={k+'_ref':dict(zip(('path','sha256'),getattr(args,k))) for k in ('packet','native','fleet')}
    stage=args.stage
    assert stage.is_absolute() and stage.resolve()==stage and not stage.exists() and not stage.is_relative_to(REPO)
    assert not STATE.exists() and not STATE.is_symlink()
    release=make_release(refs)
    stage.mkdir(mode=0o700)
    def internal(reference):
        return dict(path=str(STATE/Path(reference['path']).name),sha256=reference['sha256'])
    release_ref=internal(A['immutable'](stage/'verification-release.json',release))
    scope=scope_for(release_ref,release)
    scope_ref=internal(A['immutable'](stage/'dispatch-scope.json',scope))
    units={name:internal(A['immutable_bytes'](stage/name,body.encode())) for name,body in render(scope_ref['sha256']).items()}
    A['immutable_bytes'](stage/'verify-private.py',(HERE/'verify_private.py').read_bytes())
    assert internal(A['ref'](stage/'verify-private.py'))==scope['actor']
    names={Path(x).name for x in A['protected_members'](P)}-{'deployment-seal-receipt.json','SHA256SUMS'}
    members=[dict(name=name,source=str(stage/name),mode=0o444,sha256=A['file_sha'](stage/name)) for name in sorted(names)]
    plan=A['immutable'](stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',
        destination=str(STATE),members=members))
    subprocess.run(['/usr/bin/systemd-analyze','verify',*(str(stage/name) for name in units)],
        env=dict(os.environ,SYSTEMD_UNIT_PATH=f'{stage}:/usr/lib/systemd/system'),check=True,timeout=30)
    if args.seal:
        assert A['ref'](SEALER)['sha256']==SEALER_SHA
        subprocess.run([str(SEALER),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',SEALER_SHA],check=True)
        assert {p.name for p in STATE.iterdir()}=={Path(x).name for x in A['protected_members'](P)}
        assert all(A['ref'](STATE/m['name'])['sha256']==m['sha256'] for m in members)
        seal=A['bound'](A['ref'](STATE/'deployment-seal-receipt.json'))
        assert seal['plan_sha256']==plan['sha256'] and seal['destination']==str(STATE)
        actor=runpy.run_path(str(STATE/'verify-private.py'))
        assert actor['load_scope'](P,scope_ref['sha256'])==(scope_ref,scope,release)
    prepared=A['immutable'](stage/'prepared.json',dict(schema='foundation-epoch231-strict-recovery-prepared-v1',
        plan=plan,compiler_references=refs,verification_release=release_ref,scope=scope_ref,units=units,
        actor=scope['actor'],operator_revision=release['operator_revision'],sealed=args.seal,
        installation_performed=False,worker_started=False,publication_authorized=False))
    print(json.dumps(dict(prepared=prepared,install_after_seal=['sudo','-n','systemd-run','--scope','--quiet',
        '--unit='+INSTALL,'--property=MemoryMax=512M','--property=MemorySwapMax=0','--','/usr/bin/python3','-IB',
        str(HERE/'install.py'),prepared['path'],prepared['sha256']])))


if __name__=='__main__':main()
