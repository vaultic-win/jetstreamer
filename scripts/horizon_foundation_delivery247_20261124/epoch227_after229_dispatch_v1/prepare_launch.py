"""Prepare an immutable supervisor from actual E227 native, collector and fleet acceptances."""
import argparse
import json
import os
from pathlib import Path
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'controls.py'))
L=C['L']
SEALER=Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
DEPLOYED=L['DEPLOYED']


def validate_prerequisites(profile,previous):
    assert profile['predecessor_launch']==previous['launch']
    assert profile['previous_recovery']['original_strict_unit_succeeded'] is False
    assert profile['predecessor_strict_original_failure']==previous['original_failure']
    for key,old in [('predecessor_terminal','terminal'),('predecessor_strict_recovery','strict'),
                    ('predecessor_strict_drain','strict_drain'),('predecessor_strict_overlap','strict_result'),
                    ('predecessor_strict_collector','collector_closure'),('predecessor_verification','full'),
                    ('predecessor_poh_drain','full_drain')]:
        assert profile[key]==previous[old]
    assert previous['terminal_raw_next_write_version']==112232703399
    assert previous['original_unit_succeeded'] is False


def production_plan(ctx,acceptances,release):
    builds,drains=C['review_builds'](ctx['overlay'],ctx['revision'],ctx['tip'],ctx['runtime'],
                                    ctx['previous'],acceptances,release)
    runtime=ctx['runtime']
    profile=L['bound'](runtime['profile'])
    previous=L['bound'](profile['previous_recovery']['predecessor'])
    validate_prerequisites(profile,previous)
    for kind,drain in drains.items():
        unit=drain['unit']
        values=L['props'](unit,['ActiveState','MainPID','ControlPID','ControlGroup','Job'])
        assert values==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
        assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
        assert drain['invocation_id']==builds[kind]['invocation_id']
    for item in (L['LEGACY'],L['FIT']):
        L['check'](item)
    for name,h in L['AUX'].items():
        L['check'](C['record'](L['FIT_ROOT']/name,h))
    L['no_producer']()
    assert not (L['STATE']/'controller-launch.json').exists()
    assert not os.path.lexists(DEPLOYED)
    def actor(name):
        return C['record'](DEPLOYED/name,C['SHA']((HERE/name).read_bytes()))
    plan=dict(schema=L['SCHEMA']+'-first-launch-plan-v1',source_revision=ctx['revision'],
        base=ctx['base'],restored=ctx['restored'],tracked_tip=ctx['tip'],source_overlay=ctx['overlay'],
        launcher=actor('launch.py'),source_gate=actor('source_proof.py'),projector=actor('account_controller.py'),prior_controls=ctx['previous'],
        source_report=ctx['source_report'],runtime_seconds=L['DURATION'],accepted_controls=acceptances,
        native_release=release,roster=builds['native']['artifact'],collector=builds['collector']['artifact'],fleet=builds['fleet']['artifact'],
        required_tests=ctx['overlay']['selectors'],control_drains=drains,fitter=L['FIT'],legacy_launcher=L['LEGACY'],
        predecessor_manifest=profile['predecessor_manifest'],predecessor_terminal=previous['terminal'],
        predecessor_full_poh=previous['full'],predecessor_poh_drain=previous['full_drain'],
        predecessor_strict_original_failure=previous['original_failure'],predecessor_strict_recovery=previous['strict'],
        predecessor_strict_drain=previous['strict_drain'],predecessor_strict_collector=previous['collector_closure'],
        previous_strict_timeout_retained=True,raw_cursors_only=True,new_worker_bank_observed=False,
        same_worker_bootstrap_check_required=True,separate_bank_probe_required=False,replay_admitted=False,
        independent_verification_installed=False,publication_authorized=False,**runtime)
    L['plan_fields'](plan)
    return plan


def prepare(stage,plan,seal):
    assert stage.is_absolute() and stage.parent.resolve(strict=True)==stage.parent and not os.path.lexists(stage)
    assert not stage.is_relative_to(C['REPO']) and not stage.is_relative_to(DEPLOYED)
    stage.mkdir(mode=0o700)
    members=[]
    for key in ('launcher','projector','source_gate'):
        name=Path(plan[key]['path']).name
        path=stage/name
        with path.open('xb') as stream:
            os.fchmod(stream.fileno(),0o400)
            stream.write((HERE/name).read_bytes())
            stream.flush();os.fsync(stream.fileno())
        assert L['ref'](path)['sha256']==plan[key]['sha256']
        members.append(dict(name=name,source=str(path),sha256=plan[key]['sha256'],mode=0o444))
    plan_ref=L['document'](stage/'launch-plan.json',plan)
    members.append(dict(name='launch-plan.json',source=plan_ref['path'],sha256=plan_ref['sha256'],mode=0o444))
    deployment=L['document'](stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',
        destination=str(DEPLOYED),members=members))
    receipt=None
    if seal:
        L['check'](C['record'](SEALER,SEALER_SHA))
        subprocess.run([str(SEALER),deployment['path'],'--plan-sha256',deployment['sha256'],
                        '--self-sha256',SEALER_SHA],timeout=120,check=True)
        receipt=L['ref'](DEPLOYED/'deployment-seal-receipt.json')
        sealed=L['bound'](receipt)
        assert sealed['plan_sha256']==deployment['sha256'] and sealed['destination']==str(DEPLOYED)
        assert sealed['sealer_sha256']==SEALER_SHA and sealed['publication_authorized'] is False
        assert {m['name']:m['sha256'] for m in sealed['members']}=={m['name']:m['sha256'] for m in members}
        for item in members:L['check'](C['record'](DEPLOYED/item['name'],item['sha256']))
    command=['sudo','-n','/usr/bin/python3','-IB',str(DEPLOYED/'launch.py')]
    output=L['document'](stage/'prepared.json',dict(schema=L['SCHEMA']+'-launcher-prepared-v1',
        source_revision=plan['source_revision'],plan=C['record'](DEPLOYED/'launch-plan.json',plan_ref['sha256']),
        deployment=deployment,sealed=seal,seal=receipt,check=command+['check',plan_ref['sha256']],
        command=command+['admit',plan_ref['sha256']],new_census=False,producer_started=False,
        admission_issued=False,publication_authorized=False))
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    C['cli'](parser)
    parser.add_argument('--native-release',nargs=2,required=True,metavar=('PATH','SHA256'))
    parser.add_argument('--collector',nargs=2,required=True,metavar=('PATH','SHA256'))
    parser.add_argument('--fleet',nargs=2,required=True,metavar=('PATH','SHA256'))
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--seal',action='store_true')
    args=parser.parse_args()
    assert __debug__ and os.geteuid()==0
    os.umask(0o077)
    ctx=C['context'](args)
    release=C['record'](*args.native_release)
    controls=dict(native=L['bound'](release)['build'],collector=C['record'](*args.collector),fleet=C['record'](*args.fleet))
    plan=production_plan(ctx,controls,release)
    print(json.dumps(prepare(args.stage,plan,args.seal)),flush=True)


if __name__=='__main__':
    main()
