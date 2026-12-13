"""Prepare a fresh V4 private-view qualification package only."""
import argparse
import json
import os
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
A=runpy.run_path(str(HERE/'admission.py'))
C,H,I,KIT=(A[k] for k in ('C','H','I','KIT'))


def command(sha):
    return ['sudo','-n','--preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND','systemd-run','--scope','--quiet',
            '--unit='+C['CONTROLLER'],'--property=MemoryMax=512M','--property=MemorySwapMax=0','--',
            '/usr/bin/python3','-IB',str(KIT/'qualify.py'),C['exact'](sha)]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision',required=True)
    parser.add_argument('--report',nargs=2,required=True)
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--completion253')
    parser.add_argument('--recovery256',nargs=3,metavar=('QUALIFIED_SHA','SWITCH212_SHA','SWITCH266_SHA'))
    parser.add_argument('--shipment256')
    args=parser.parse_args()
    if args.shipment256 is not None and (args.recovery256 is None or args.completion253 is None):
        parser.error('--shipment256 requires --recovery256 and --completion253')
    assert C['CHECKOUT'] and os.geteuid()==0 and __debug__
    stage=args.stage
    assert stage.is_absolute() and stage.resolve()==stage and stage.parent.is_dir()
    assert not os.path.lexists(stage) and not any(stage.is_relative_to(r) for r in (
        ROOT,KIT,C['HOST'],C['TRACE'],C['STATE'],C['VISIBLE'],H['OLD_TRACE'],H['OLD_STATE']))
    assert not any(os.path.lexists(x) for x in (KIT,C['HOST'],C['TRACE'],C['STATE']))
    assert A['trusted'](C['SEALER']['path'])==C['SEALER']
    hashes,bridge,tip=A['published'](ROOT,args.revision)
    C['refusal'](I['read'])
    history=H['summary']()
    profile=H['validate']()
    C['held'](profile)
    old=C['old_host']()
    report=C['at'](*args.report)
    j=A['helpers'](args.recovery256 is not None)
    activation=A['binding'](j,I['read'],args.completion253,args.recovery256,args.shipment256)
    pair=A['review'](j,report,ROOT,activation)
    assert tip==pair['original']['checked_source']
    request=dict(schema='foundation-229-postincident-view-request-v4',prior_refusal=C['REFUSAL'],
                 history=history,profile=C['layout'](profile),
                 old_host=old,policy=C['policy'](),revision=args.revision,source_tree=str(ROOT),bridge=bridge,
                 operator_hashes=hashes,report=report,control_activation=activation,
                 release=pair['scope_bindings']['roster_release'],production_authorized=False,
                 publication_authorized=False)
    A['selected'](request,I['read'])
    stage.mkdir(mode=0o700)
    rr=C['record'](stage/'request.json',request,0o444)
    members=[dict(name=k,source=str(v),sha256=hashes[k],mode=0o444) for k,v in sorted(A['source_set'](ROOT).items())]
    members.append(dict(name='request.json',source=rr['path'],sha256=rr['sha256'],mode=0o444))
    plan=C['record'](stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',
                     destination=str(KIT),members=members),0o444)
    seal=['sudo','-n',C['SEALER']['path'],plan['path'],'--plan-sha256',plan['sha256'],
          '--self-sha256',C['SEALER']['sha256']]
    summary=dict(schema='foundation-229-postincident-view-prepared-v4',request=rr,deployment_plan=plan,seal=seal,
                 run=command(rr['sha256']),report=report,deadline=pair['deadline'],policy=C['policy'](),
                 history=history,source_tip=tip,fit_performed=False,service_started=False)
    print(json.dumps(C['record'](stage/'prepared.json',summary,0o400)))


if __name__=='__main__':
    main()
