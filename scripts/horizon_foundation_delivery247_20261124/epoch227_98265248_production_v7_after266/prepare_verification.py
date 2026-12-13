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
def render_units(p,scope_sha):
    assert re.fullmatch('[0-9a-f]{64}',scope_sha)
    actor=p['state']/'verify-private.py'
    common='''[Service]
Type=exec
AllowedCPUs=45
CPUAffinity=45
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
    scope=dict(schema='foundation-epoch227-98265248-verification-scope-v7',phase=p['name'],
        actor=dict(path=str(p['state']/'verify-private.py'),sha256=actor_sha),actor_source=A['SOURCE'],
        producer=A['PRODUCER'],controller=A['CONTROLLER'],controller_invocation=A['CONTROLLER_IID'],
        producer_launch=A['LAUNCH'],producer_boot_id=boot,guarded_replay_profile=A['PROFILE'],
        verification_release=release_ref,verification_roster=release['accepted_controls']['native'],
        reader=release['reader'] if p['name']=='poh' else release['comparator'],handback_unit=p['dispatch'],
        worker_unit=p['unit'],collection_unit=p['collect'],verifier_cpus=[38,39],admin_cpu=45,
        memory_bytes=A['RAM'],evidence_bytes=A['EVIDENCE'],timeout_seconds=p['timeout'],
        normalization_authorized=False,publication_authorized=False)
    A['scope_fields'](scope,p)
    return scope


def immutable_source(path,raw):
    return A['immutable_bytes'](path,raw)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--seal',action='store_true')
    parser.add_argument('--launch-sha',required=True)
    args=parser.parse_args();assert os.geteuid()==0 and __debug__
    A.update(A['bind_launch'](args.launch_sha))
    launch=A['bound'](A['LAUNCH'])
    plan=A['controls'](launch['launch_plan'])
    native_ref=plan['native_release']
    native_release=A['bound'](native_ref)
    refs=plan['accepted_controls']
    controls={key:A['bound'](item) for key,item in refs.items()}
    selectors=plan['required_tests'];drains=plan['control_drains']
    args.revision=plan['source_revision']
    for name in ('verify_private.py','prepare_verification.py','install_verification.py'):
        path=HERE/name
        assert A['git']('show','origin/account-updates:'+str(path.relative_to(REPO)))==path.read_bytes()
    for row in drains.values():A['helper']()['drained'](row['unit'])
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
    release=dict(schema='foundation-epoch227-98265248-verification-release-v7',source_revision=args.revision,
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
    prepared=A['immutable'](args.stage/'prepared.json',dict(schema='foundation-epoch227-98265248-verification-prepared-v7',
        source_revision=args.revision,verification_release=release_ref,scopes=scopes,deployments=deployments,units=unit_refs,
        installer=dict(path=str(A['POH']/'install_verification.py'),sha256=A['file_sha'](HERE/'install_verification.py')),
        sealed=args.seal,installed=False,admitted=False,publication_authorized=False))
    print(json.dumps(dict(prepared=prepared,command=['sudo','-n','systemd-run','--scope','--quiet','--unit=foundation227-98265248-verification-install-v7.scope','--property=MemoryMax=512M','--property=MemorySwapMax=0','--','/usr/bin/python3','-IB',str(A['POH']/'install_verification.py'),prepared['path'],prepared['sha256']])))


if __name__=='__main__':main()
