"""Bind actual accepted controls and the actual startup profile; never admit replay."""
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
L=runpy.run_path(str(HERE/'launch.py'))
SEALER=Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
NATIVE_TEST='native262::foundation_roster::checkpoint227::retained98257605::tests::retained_98257605_revalidates_actual_namespace_startup_and_profile'


def accepted_fields(accepted,selector):
    assert accepted['tests_passed'] is True and accepted['publication_authorized'] is False
    assert re.fullmatch('[0-9a-f]{32}',accepted['invocation_id']) and accepted['pid1_success']
    assert re.fullmatch('[0-9a-f]{40}',accepted['source_revision'])
    assert '98257605' in selector and '::tests::' in selector
    text=accepted['additional_exact_tests'][selector]
    assert 'running 1 test' in text and 'test '+selector+' ... ok' in text
    assert '1 passed; 0 failed; 0 ignored;' in text
    assert accepted['source_hashes'] and all(re.fullmatch('[0-9a-f]{64}',v) for v in accepted['source_hashes'].values())
    assert re.fullmatch('[0-9a-f]{64}',accepted['artifact']['sha256'])



def compiler_identity(accepted,launch,admission):
    iid=accepted['invocation_id'];owner=launch['owner']
    assert owner['InvocationID']==iid and int(owner['MainPID'])>0
    unit=admission['unit'];assert unit.endswith('.service') and 'build' in unit
    assert owner['ControlGroup']=='/system.slice/'+unit
    assert accepted['admission']==launch['admission']
    assert admission['publication_authorized'] is False
    return unit,iid


def accepted_control(reference,selector,git):
    accepted=L['bound'](reference);accepted_fields(accepted,selector)
    assert L['ref'](accepted['artifact']['path'])==accepted['artifact']
    launch=L['bound'](accepted['launch'])
    admission=L['bound'](launch['admission'])
    unit,iid=compiler_identity(accepted,launch,admission)
    fields=L['props'](unit,['ActiveState','MainPID','ControlPID','ControlGroup','Job'])
    assert fields==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
    assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
    for name,digest in accepted['source_hashes'].items():
        path=Path(name);assert not path.is_absolute() and '..' not in path.parts
        assert hashlib.sha256(git('show','HEAD:'+name)).hexdigest()==digest
        assert hashlib.sha256((REPO/path).read_bytes()).hexdigest()==digest
    return accepted,dict(acceptance=reference,invocation_id=iid,pid1_success=accepted['pid1_success'],unit=unit,manager=fields,cgroup_gone=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native-release',nargs=2,required=True,metavar=('PATH','SHA256'))
    parser.add_argument('--fleet',nargs=2,required=True,metavar=('PATH','SHA256'))
    parser.add_argument('--fleet-selector',required=True)
    parser.add_argument('--revision',required=True)
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--seal',action='store_true')
    args=parser.parse_args();assert os.geteuid()==0 and __debug__
    def git(*tail):return subprocess.check_output(['git','-c','safe.directory='+str(REPO),'-C',str(REPO),*tail])
    assert git('rev-parse','HEAD').decode().strip()==args.revision
    git('merge-base','--is-ancestor',args.revision,'origin/account-updates')
    for name in ('launch.py','prepare_launch.py','test_launch.py'):
        path=HERE/name;assert git('show',args.revision+':'+str(path.relative_to(REPO)))==path.read_bytes()
    native_ref=dict(zip(('path','sha256'),args.native_release));release=L['bound'](native_ref)
    assert release['schema']=='foundation-private-verification-roster-release-v1'
    assert release['producer_admitted'] is release['publication_authorized'] is False
    fleet_ref=dict(zip(('path','sha256'),args.fleet))
    native,native_drain=accepted_control(release['build'],NATIVE_TEST,git)
    fleet,fleet_drain=accepted_control(fleet_ref,args.fleet_selector,git)
    assert native['artifact']==release['roster'] and release['source_revision']==native['source_revision']
    profile=L['bound'](L['PROFILE']);L['profile_fields'](profile)
    fixture=L['bound'](L['STARTUP'])
    assert fixture['fixture_drained'] is fixture['original_run_root_reusable'] is True
    assert fixture['actual_historical_worker_started'] is False and fixture['readonly_input_count']==7
    assert fixture['producer_pid1_success_cursor'] and fixture['guard']==profile['guard']
    assert fixture['runner_sha256']==profile['runner']['sha256'] and fixture['issuer_sha256']==profile['issuer']['sha256']
    manifest=L['bound'](profile['predecessor_manifest'])
    source=L['bound'](profile['source'])
    assert manifest['bootstrap']==source['observed_retained_checkpoints']['98217355']
    assert manifest['terminal']==source['observed_retained_checkpoints']['98249569']
    assert manifest['emitted_raw_write_versions']=={'start':112109474228,'end':112208418753}
    previous=L['bound'](profile['predecessor_verification']);drain=L['bound'](profile['predecessor_poh_drain'])
    terminal=L['bound'](previous['terminal'])
    assert previous['manifest']['sha256']==profile['predecessor_manifest']['sha256']
    assert previous['full_poh_verified'] is previous['verified'] is True
    assert (previous['positions'],previous['blocks'])==(32214,30300)
    assert drain['completion']==profile['predecessor_verification'] and drain['pid1_success_cursor']
    assert drain['verifier_invocation']==previous['verifier_invocation'] and re.fullmatch('[0-9a-f]{32}',previous['verifier_invocation'])
    assert terminal['producer_drained'] is terminal['guard_drained'] is terminal['terminal_checkpoint_verified'] is True
    assert terminal['exit_status']==0 and terminal['protective_stop'] is None
    assert terminal['launch']==profile['predecessor_launch'] and terminal['invocation_id']==previous['producer_invocation']
    assert terminal['publication_authorized'] is previous['publication_authorized'] is False
    assets=L['bound'](L['ref'](L['TOOLS']/'asset-bindings.json'))
    dependencies={}
    for name in ('startup-controller.py','fixture_support.py','epoch227_checkpoint_startup.py','epoch227_split_startup.py','fit.py','auxiliary.py','prepare-230.py','contract.py'):
        binding=L['ref'](L['TOOLS']/name);assert binding['sha256']==assets[name];dependencies[name]=binding
    assert dependencies['fit.py']['sha256']==L['FIT']['sha256']
    assert L['ref'](L['FIT']['path'])==L['FIT'] and L['ref'](L['LEGACY']['path'])==L['LEGACY']
    assert not L['DEPLOYED'].exists()
    assert args.stage.is_absolute() and not args.stage.exists() and not args.stage.is_relative_to(REPO)
    args.stage.mkdir(mode=0o700)
    launch_sha=L['ref'](HERE/'launch.py')['sha256']
    plan=dict(schema=L['SCHEMA']+'-first-launch-plan-v1',source_revision=args.revision,
        launcher=dict(path=str(L['DEPLOYED']/'launch.py'),sha256=launch_sha),profile=L['PROFILE'],startup_fixture=L['STARTUP'],
        accepted_controls=dict(native=release['build'],fleet=fleet_ref),native_release=native_ref,roster=release['roster'],fleet=fleet['artifact'],
        required_tests=dict(native=NATIVE_TEST,fleet=args.fleet_selector),control_drains=dict(native=native_drain,fleet=fleet_drain),
        fitter=L['FIT'],legacy_launcher=L['LEGACY'],dependencies=dependencies,
        predecessor_manifest=profile['predecessor_manifest'],predecessor_terminal=previous['terminal'],predecessor_full_poh=profile['predecessor_verification'],
        predecessor_poh_drain=profile['predecessor_poh_drain'],held_bootstrap_custody=source['evidence']['held_bootstrap_custody'],
        prior_cold_bank_reference_verified=True,new_worker_bank_observed=False,same_worker_bootstrap_check_required=True,separate_bank_probe_required=False,
        replay_admitted=False,publication_authorized=False)
    L['plan_fields'](plan)
    plan_ref=L['document'](args.stage/'launch-plan.json',plan)
    staged=args.stage/'launch.py'
    with staged.open('xb') as stream:
        os.fchmod(stream.fileno(),0o400);stream.write((HERE/'launch.py').read_bytes());stream.flush();os.fsync(stream.fileno())
    deployment=L['document'](args.stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(L['DEPLOYED']),members=[
        dict(name='launch.py',source=str(staged),sha256=launch_sha,mode=0o444),
        dict(name='launch-plan.json',source=plan_ref['path'],sha256=plan_ref['sha256'],mode=0o444)]))
    if args.seal:
        assert L['ref'](SEALER)['sha256']==SEALER_SHA
        subprocess.run([str(SEALER),deployment['path'],'--plan-sha256',deployment['sha256'],'--self-sha256',SEALER_SHA],check=True)
    command=['sudo','-n','/usr/bin/python3','-IB',str(L['DEPLOYED']/'launch.py'),'admit',plan_ref['sha256']]
    output=L['document'](args.stage/'prepared.json',dict(schema=L['SCHEMA']+'-launcher-prepared-v1',source_revision=args.revision,
        plan=dict(path=str(L['DEPLOYED']/'launch-plan.json'),sha256=plan_ref['sha256']),deployment=deployment,sealed=args.seal,
        command=command,new_census=False,producer_started=False,admission_issued=False,publication_authorized=False))
    print(json.dumps(output),flush=True)


if __name__=='__main__':main()
