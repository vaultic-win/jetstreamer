"""Prepare receipt-bound 227 PoH/strict packages after actual shared qualification.

No census or service admission. --seal is an explicit metadata-only operation;
installation is a separate root-owned action after review of the prepared result.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
A=runpy.run_path(str(HERE/'verify_private.py'))
SEALER=Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
NATIVE_TEST='native262::foundation_roster::verification_handoff::tests::retained227_98257605_verification_and_strict_owners_are_sequential_and_exact'
COLLECTOR_PREFIX='checkpoint227_overlap::retained98257605::tests::'
COLLECTOR_TESTS=[COLLECTOR_PREFIX+x for x in (
 'retained_98257605_plan_rejects_foreign_launch_and_incomplete_receipts',
 'retained_98257605_checks_every_checkpoint_field_and_rejects_missing_rows',
 'retained_98257605_rejects_any_raw_boundary_or_event_translation',
 'retained_98257605_pid1_requires_recorded_boot_iid_and_unique_success',
 'retained_98257605_proof_drain_binds_exact_counts_invocations_and_cursor',
 'retained_98257605_terminal_and_verifier_owner_refuse_foreign_receipts',
 'retained_98257605_log_requires_all_five_prior_checkpoints_and_exact_terminal',
 'retained_98257605_manifests_keep_complete_prior_and_raw_cursor_lineage',
 'retained_98257605_semantic_comparison_rejects_transaction_or_event_order_drift')]


def git(*args):
    return subprocess.check_output(['git','-c','safe.directory='+str(REPO),'-C',str(REPO),*args],timeout=100)


def test_passed(accepted,selector):
    text=accepted['additional_exact_tests'][selector]
    assert 'running 1 test' in text and f'test {selector} ... ok' in text
    assert '1 passed; 0 failed; 0 ignored;' in text


def combined_compiler(kind,reference,accepted,launch,iid,unit,drain):
    """Bind the 264 combined control compiler to its own qualified artifact and drain."""
    assert kind in ('native','collector','fleet')
    kit=Path('/var/lib/jetstreamer')/f'horizon264-114149276-controls-dec12-v2-{kind}'
    assert Path(reference['path'])==kit/'accepted-build.json'
    assert unit==drain['unit']==f'qa-foundation-264-114149276-controls-dec12-v2-{kind}.service'
    assert Path(accepted['launch']['path'])==kit/'launch.json' and accepted['launch']==drain['launch']
    assert Path(launch['admission']['path'])==kit/'admission.json'
    assert Path(accepted['native_build']['path'])==kit/'output/build.json' and accepted['native_build']==drain['build']
    assert drain['invocation_id']==iid and drain['physically_drained'] is True
    assert drain['pid1_success']==accepted['pid1_success'] and drain['publication_authorized'] is False


def accepted_control(kind,reference,selectors):
    accepted=A['bound'](reference)
    assert accepted['tests_passed'] is True and accepted['publication_authorized'] is False
    assert re.fullmatch('[0-9a-f]{40}',accepted['source_revision'])
    for selector in selectors:test_passed(accepted,selector)
    assert A['ref'](accepted['artifact']['path'])==accepted['artifact']
    launch=A['bound'](accepted['launch']);admission=A['bound'](launch['admission']);owner=launch['owner']
    unit=admission['unit'];iid=owner['InvocationID']
    assert re.fullmatch('[0-9a-f]{32}',iid) and unit.endswith('.service')
    if Path(reference['path']).parent.name.startswith('horizon264-114149276-controls-dec12-v2-') or 'build' not in unit:
        drain_ref=A['ref'](Path(reference['path']).with_name('verified-drain.json'))
        combined_compiler(kind,reference,accepted,launch,iid,unit,A['bound'](drain_ref))
    assert owner['ControlGroup']=='/system.slice/'+unit and int(owner['MainPID'])>0
    if 'invocation_id' in accepted:assert accepted['invocation_id']==iid
    if 'admission' in accepted:assert accepted['admission']==launch['admission']
    assert admission['publication_authorized'] is False
    boot=re.search(r'(?:^|;)b=([0-9a-f]{32})(?:;|$)',accepted['pid1_success']).group(1)
    success=A['pid1_success'](unit,iid,boot)
    assert success['__CURSOR']==accepted['pid1_success']
    A['helper']()['drained'](unit)
    tip=git('rev-parse','origin/account-updates').decode().strip()
    git('merge-base','--is-ancestor',accepted['source_revision'],tip)
    for path,digest in accepted['source_hashes'].items():
        relative=Path(path);assert not relative.is_absolute() and '..' not in relative.parts
        assert hashlib.sha256(git('show',tip+':'+path)).hexdigest()==digest,path
        assert hashlib.sha256((REPO/path).read_bytes()).hexdigest()==digest,path
    return accepted,dict(acceptance=reference,unit=unit,invocation_id=iid,boot_id=boot,
        pid1_success_cursor=accepted['pid1_success'],drained=True,cgroup_gone=True)


def render_units(p,scope_sha):
    assert re.fullmatch('[0-9a-f]{64}',scope_sha)
    actor=p['state']/'verify-private.py'
    common='''[Service]
Type=exec
AllowedCPUs=27
CPUAffinity=27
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
'''
    common+='ProtectSystem=strict\nProtectHome=read-only\nReadOnlyPaths='+' '.join(A['protected_members'](p))+'\n'
    dispatch='[Unit]\nDescription=Admit the exact retained227 '+p['name']+' worker after predecessor drain\n'+common+'ReadWritePaths=/var/lib/jetstreamer\n'+f'ExecStart=/usr/bin/python3 -IB {actor} dispatch {scope_sha}\n'
    after='OnSuccess='+A['phase']('strict')['dispatch']+'\n' if p['name']=='poh' else ''
    collect='[Unit]\nDescription=Seal retained227 '+p['name']+' success after actual worker drain\n'+after+common+f"ReadWritePaths={p['state']}\n"+f'ExecStart=/usr/bin/python3 -IB {actor} collect\n'
    return {p['dispatch']:dispatch,p['collect']:collect}


def make_scope(p,actor_sha,release_ref,release,boot):
    scope=dict(schema='foundation-epoch227-98257605-verification-scope-v1',phase=p['name'],
        actor=dict(path=str(p['state']/'verify-private.py'),sha256=actor_sha),actor_source=A['SOURCE'],
        producer=A['PRODUCER'],controller=A['CONTROLLER'],controller_invocation=A['CONTROLLER_IID'],
        producer_launch=A['LAUNCH'],producer_boot_id=boot,guarded_replay_profile=A['PROFILE'],
        verification_release=release_ref,verification_roster=release['accepted_controls']['native'],
        reader=release['reader'] if p['name']=='poh' else release['comparator'],handback_unit=p['dispatch'],
        worker_unit=p['unit'],collection_unit=p['collect'],verifier_cpus=[28,29],admin_cpu=27,
        memory_bytes=A['RAM'],evidence_bytes=A['EVIDENCE'],timeout_seconds=p['timeout'],
        normalization_authorized=False,publication_authorized=False)
    A['scope_fields'](scope,p)
    return scope


def immutable_source(path,raw):
    return A['immutable_bytes'](path,raw)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('native-release','collector','fleet'):parser.add_argument('--'+name,nargs=2,required=True,metavar=('PATH','SHA256'))
    parser.add_argument('--fleet-selector',required=True)
    parser.add_argument('--revision',required=True)
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--seal',action='store_true')
    args=parser.parse_args();assert os.geteuid()==0 and __debug__
    assert git('rev-parse','HEAD').decode().strip()==args.revision
    git('merge-base','--is-ancestor',args.revision,'origin/account-updates')
    for name in ('verify_private.py','prepare_verification.py','install_verification.py','test_verification.py'):
        path=HERE/name;relative=str(path.relative_to(REPO))
        assert git('show',args.revision+':'+relative)==path.read_bytes()
        assert git('show','origin/account-updates:'+relative)==path.read_bytes()
    native_ref=dict(zip(('path','sha256'),args.native_release));native_release=A['bound'](native_ref)
    assert native_release['schema']=='foundation-private-verification-roster-release-v1'
    assert native_release['producer_admitted'] is native_release['publication_authorized'] is False
    refs=dict(native=native_release['build'],collector=dict(zip(('path','sha256'),args.collector)),fleet=dict(zip(('path','sha256'),args.fleet)))
    selectors=dict(native=[NATIVE_TEST],collector=COLLECTOR_TESTS,fleet=[args.fleet_selector])
    controls={};drains={}
    for kind in refs:controls[kind],drains[kind]=accepted_control(kind,refs[kind],selectors[kind])
    assert native_release['roster']==controls['native']['artifact']
    actor_sha=A['file_sha'](HERE/'verify_private.py')
    for kind in ('native','fleet'):assert controls[kind]['source_hashes'][A['SOURCE']]==actor_sha
    A['launch_inputs']()
    # Capture a single exact PID1 Started event to bind the replay's actual boot.
    rows=A['run']('/usr/bin/journalctl','--no-pager','-o','json','_PID=1','_UID=0',f"UNIT={A['PRODUCER']}",
        f"INVOCATION_ID={A['INVOCATION']}",'MESSAGE_ID=39f53479d3a045ac8e11786248231fbf').splitlines()
    assert len(rows)==1;started=json.loads(rows[0]);boot=started['_BOOT_ID']
    A['pid1_fields'](started,A['PRODUCER'],A['INVOCATION'],boot,'39f53479d3a045ac8e11786248231fbf')
    reader=A['reader_plan']()
    assert args.stage.is_absolute() and args.stage.resolve()==args.stage and not args.stage.exists() and not args.stage.is_relative_to(REPO)
    assert all(not A['phase'](name)['state'].exists() for name in ('poh','strict'))
    args.stage.mkdir(mode=0o700)
    start_ref=immutable_source(args.stage/'producer-start.jsonl',(json.dumps(started,sort_keys=True)+'\n').encode())
    release=dict(schema='foundation-epoch227-98257605-verification-release-v1',source_revision=args.revision,
        launch=A['LAUNCH'],profile=A['PROFILE'],producer_boot_id=boot,
        producer_start=dict(path=str(A['POH']/'producer-start.jsonl'),sha256=start_ref['sha256']),
        actor_sha256=actor_sha,native_release=native_ref,accepted_controls=refs,actual_compiler_drains=drains,
        required_tests=selectors,roster=native_release['roster'],comparator=controls['collector']['artifact'],
        fleet=controls['fleet']['artifact'],reader=reader['reader'],reader_qualification=reader,
        fitter=A['FIT'],helper=A['HELPER'],launch_unchanged=True,publication_authorized=False)
    staged_release=A['immutable'](args.stage/'verification-release.json',release)
    release_ref=dict(path=str(A['POH']/'verification-release.json'),sha256=staged_release['sha256'])
    deployments={};scopes={};unit_refs={}
    for name in ('poh','strict'):
        p=A['phase'](name);stage=args.stage/name;stage.mkdir(mode=0o700)
        immutable_source(stage/'verify-private.py',(HERE/'verify_private.py').read_bytes())
        scope=make_scope(p,actor_sha,release_ref,release,boot);scope_staged=A['immutable'](stage/'dispatch-scope.json',scope)
        scopes[name]=dict(path=str(p['state']/'dispatch-scope.json'),sha256=scope_staged['sha256'])
        members=[('verify-private.py',0o444),('dispatch-scope.json',0o444)]
        for unit,body in render_units(p,scopes[name]['sha256']).items():
            reference=immutable_source(stage/unit,body.encode());members.append((unit,0o444));unit_refs[unit]=dict(path=str(p['state']/unit),sha256=reference['sha256'])
        if name=='poh':
            for file,raw in [('verification-release.json',(args.stage/'verification-release.json').read_bytes()),
                ('producer-start.jsonl',(args.stage/'producer-start.jsonl').read_bytes()),
                ('install_verification.py',(HERE/'install_verification.py').read_bytes()),
                ('controller-handoff.conf',('[Unit]\nOnSuccess='+p['dispatch']+'\n').encode())]:
                immutable_source(stage/file,raw);members.append((file,0o444))
        deployments[name]=A['immutable'](stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(p['state']),
            members=[dict(name=file,source=str(stage/file),sha256=A['file_sha'](stage/file),mode=mode) for file,mode in members]))
    # Validate the complete exit chain together, with both directories in the
    # unit lookup path. This reads templates only and never loads or starts them.
    unit_paths=[str(args.stage/name/unit) for name in ('poh','strict')
                for unit in render_units(A['phase'](name),scopes[name]['sha256'])]
    subprocess.run(['/usr/bin/systemd-analyze','verify',*unit_paths],
        env=dict(os.environ,SYSTEMD_UNIT_PATH=f"{args.stage/'poh'}:{args.stage/'strict'}:/usr/lib/systemd/system"),
        check=True,timeout=30)
    if args.seal:
        assert A['ref'](SEALER)['sha256']==SEALER_SHA
        for plan in deployments.values():subprocess.run([str(SEALER),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',SEALER_SHA],check=True)
    prepared=A['immutable'](args.stage/'prepared.json',dict(schema='foundation-epoch227-98257605-verification-prepared-v1',
        source_revision=args.revision,verification_release=release_ref,scopes=scopes,deployments=deployments,units=unit_refs,
        installer=dict(path=str(A['POH']/'install_verification.py'),sha256=A['file_sha'](HERE/'install_verification.py')),
        sealed=args.seal,installed=False,admitted=False,publication_authorized=False))
    print(json.dumps(dict(prepared=prepared,command=['sudo','-n','systemd-run','--scope','--quiet','--unit=foundation227-98257605-verification-install-v1.scope','--property=MemoryMax=512M','--property=MemorySwapMax=0','--','/usr/bin/python3','-IB',str(A['POH']/'install_verification.py'),prepared['path'],prepared['sha256']])))


if __name__=='__main__':main()
