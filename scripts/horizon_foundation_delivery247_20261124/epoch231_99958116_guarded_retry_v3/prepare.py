"""Stage one isolated E231 prerequisite. No deployment, fit, service or replay."""
from pathlib import Path
import argparse
import json
import os
import runpy

HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
A=runpy.run_path(str(HERE/'admission.py'))
M=A['M']
SEALER=M['V']/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'


def command(phase,digest,negative):
    assert phase in M['KITS'] and M['digest'](digest)
    unit='foundation231-99958116-'+phase+'-controller-retry-dec13-v3.scope'
    cmd=['sudo','-n','--preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND','systemd-run','--quiet','--scope','--unit='+unit,
         '--property=MemoryMax=512M','--property=MemorySwapMax=0',
         '--','/usr/bin/python3','-IB',str(M['KITS'][phase]/'qualify.py'),digest]
    if phase=='worker-eof':
        M['G']['exact'](negative,M['ASSETS']/'verified-drain.json')
        cmd.append(negative['sha256'])
    else:
        assert negative is None
    return cmd


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase',choices=tuple(M['KITS']),required=True)
    parser.add_argument('--parent-sha',required=True)
    parser.add_argument('--transition-sha',required=True)
    parser.add_argument('--negative-sha')
    parser.add_argument('--report',nargs=2,required=True)
    parser.add_argument('--revision',required=True)
    parser.add_argument('--stage',type=Path,required=True)
    args=parser.parse_args()
    assert __debug__ and os.geteuid()==0 and M['CHECKOUT']
    kit=M['KITS'][args.phase]
    assert not os.path.lexists(kit)
    stage=args.stage
    assert stage.is_absolute() and stage.resolve()==stage and not os.path.lexists(stage)
    assert stage.parent.is_dir() and not stage.is_relative_to(M['ROOT'])
    assert not stage.is_relative_to(TREE)
    hashes,tip=A['published'](TREE,args.revision)
    report=dict(zip(('path','sha256'),args.report))
    context=A['qualified_helpers'](args.transition_sha)
    q,common,j,_,witness=context
    history=A['HISTORY']['validate']()
    repair=A['REPAIR']['validate']()
    A['REPAIR']['runtime']()
    parent=dict(path=str(M['G']['PARENT']/'qualified-parent.json'),sha256=args.parent_sha)
    accepted=M['parent'](parent)
    A['approved_admissions'](accepted,context)
    A['REPAIR']['parent_fields'](accepted)
    A['parent_closed'](accepted)
    neg=None
    if args.negative_sha is not None:
        neg=dict(path=str(M['ASSETS']/'verified-drain.json'),sha256=args.negative_sha)
    inputs=A['predecessor'](args.phase,neg,parent)
    layout=M['layout_fields'](M['layout'](args.phase,accepted))
    M['held'](layout)
    if inputs is not None:
        assert inputs==M['bound_views'](layout)['file_bindings']
    assert M['bound'](M['DONOR'])==M['donor_layout'](M['DONOR'])
    assert M['ref'](SEALER)['sha256']==SEALER_SHA
    pair=A['review'](report,TREE,tip,context)
    request=dict(schema='foundation-231-99958116-retry-namespace-request-v3',phase=args.phase,layout=layout,
                 history=history,recovery=repair,negative=neg,qualified_inputs=inputs,parent_confirmation=parent,
                 revision=args.revision,source_tree=str(TREE),operator_hashes=hashes,report=report,
                 release=q['RELEASE'],active_controls=j['BUILDS'],parent_controls=A['PINS'],admission_controller=witness,
                 replay_admitted=False,publication_authorized=False)
    stage.mkdir(mode=0o700)
    members=[dict(name=name,source=str(path),mode=0o444,sha256=hashes[name]) for name,path in sorted(A['paths'](TREE).items())]
    rr=M['save'](stage/'request.json',request,0o444)
    members.append(dict(name='request.json',source=rr['path'],mode=0o444,sha256=rr['sha256']))
    if args.phase=='workerless':
        for alias in layout['metadata_aliases']:
            raw=M['stable'](alias['original']['path'])
            assert M['sha'](raw)==alias['copy']['sha256']
            name=Path(alias['copy']['path']).name
            copy=M['save'](stage/name,raw,0o444)
            members.append(dict(name=name,source=copy['path'],sha256=copy['sha256'],mode=0o444))
    assert len({m['name'] for m in members})==len(members)
    plan=M['save'](stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',
                                                   destination=str(kit),members=members),0o444)
    summary=dict(schema='foundation-231-retry-prerequisite-stage-v3',recovery=repair,controller_affinity='unrestricted-through-complete-fit-then-16-17',deployment_plan=plan,request=rr,
                 seal=['sudo','-n',str(SEALER),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',SEALER_SHA],
                 run=command(args.phase,rr['sha256'],neg),report=report,deadline=pair['deadline'],
                 cpus=[16,17],siblings=[80,81],ram_bytes=M['RAM'],home_bytes=M['DISK'],
                 service_seconds=M['WALL'],report_headroom=M['RESERVE'],kit=str(kit),phase=args.phase,
                 parent_confirmation=parent,negative=neg,fit_performed=False,service_started=False,
                 production_authorized=False,publication_authorized=False)
    print(json.dumps(M['save'](stage/'prepared.json',summary,0o400)))


if __name__=='__main__':
    main()
