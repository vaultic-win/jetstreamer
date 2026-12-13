"""Prepare the V3 rehearsal in new directories and retain the entire V2 chain."""
from pathlib import Path
import argparse
import json
import os
import runpy
import time

HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE/'inputs.py'))
C,N,A,M,G,S,P2=(X[k] for k in ('C','N','A','M','G','S','P2'))
J=runpy.run_path(str(HERE/'admission_v3.py'))
TREE=HERE.parents[2]
VIEW,REHEARSAL=C['PHASES']
KIT=C['REHEARSAL']
SEALER,member,plan,seal_command,seals,seal_fields,image,check_node=(P2[k] for k in
    ('SEALER','member','plan','seal_command','seals','seal_fields','image','check_node'))


def controller(phase):
    assert phase==REHEARSAL
    return 'foundation231-99958116-actor-rehearsal-controller-retry-dec13-v3.scope'


def command(request):
    C['exact'](request,KIT/'request.json')
    return ['sudo','-n','--preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND','systemd-run','--scope','--quiet',
            '--unit='+controller(REHEARSAL),'--property=MemoryMax=512M','--property=MemorySwapMax=0',
            '--','/usr/bin/python3','-IB',str(KIT/'qualify.py'),request['sha256']]


def runtime(r,p,source):
    assert M['bound'](r['profile'])==p and M['bound'](r['rejection_source'])==source
    assert M['bound'](r['image_plan'])==image(p)
    return dict(metadata=seals(C['STATE'],{Path(r[k]['path']).name:r[k]['sha256'] for k in ('profile','rejection_source','image_plan')}),
                production=seals(C['ACTORS'],r['production_sources']))


def model(tree,rev,report,activation,context):
    hashes,tip=X['provenance'](tree,rev)
    p,layout,node,original,view,old,compiled=X['historical'](tree)
    X['X2']['check_prior'](layout,context,C['NEGATIVE_DRAIN'],C['EOF_DRAIN'])
    X['closed'](view,old,original,p,node)
    source=S['from_git'](tree,C['CONFIRMED'])
    assert M['ref'](SEALER['path'])==SEALER
    tools=J['helpers'](tree,context,original,rev,tip)
    helpers={name:C['sha'](path.read_bytes()) for name,path in tools.items()}
    assert not set(hashes)&set(helpers) and len(hashes)==13
    actors={k:hashes[k] for k in C['ACTOR_FILES']}
    j=J['module']()
    b=j['checked'](activation)
    assert b==J['binding'](j,b['prior']['activation']['staged'].get('completion',{}).get('sha256'),
                           None if b['claim'] is None else b['claim']['sha256'])
    witness=context[-1]
    assert witness==original['admission_controller']
    request=dict(schema='foundation-231-99958116-retry-guarded-exec-request-v3',phase=REHEARSAL,
                 source_tree=str(tree),revision=rev,operator_hashes=hashes,helpers=helpers,
                 history=A['HISTORY']['validate'](),parent_confirmation=C['CONFIRMED'],scope_confirmation=C['EVIDENCE'],
                 negative=C['NEGATIVE_DRAIN'],eof=C['EOF_DRAIN'],parent_view=C['VIEW_VERIFIED'],release=j['RELEASE'],
                 active_controls=j['BUILDS'],activation=activation,admission_controller=witness,report=report,
                 previous_actor=C['ORIGINAL_ACCEPTED'],parent_route=compiled,prerequisite_hashes=X['PREREQUISITES'],
                 budget=C['budget'](REHEARSAL),publication_authorized=False,replay_admitted=False,
                 production_sources=actors,profile=C['PROFILE'],rejection_source=C['PARSER'],image_plan=original['image_plan'])
    pair=J['review'](j,report,tree,tip,b)
    assert pair['peer264']['closed']==witness['verified264']
    return request,p,layout,source,tools,tip,pair


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report',nargs=2,required=True)
    parser.add_argument('--completion253')
    parser.add_argument('--shipment256')
    parser.add_argument('--revision',required=True)
    parser.add_argument('--stage',type=Path,required=True)
    args=parser.parse_args()
    assert __debug__ and X['CHECKOUT'] and os.geteuid()==0
    stage=args.stage
    assert stage.is_absolute() and stage.resolve()==stage and not os.path.lexists(stage)
    assert stage.parent.is_dir() and not stage.is_relative_to(TREE) and not stage.is_relative_to(C['ROOT'])
    assert not any(os.path.lexists(path) for path in (KIT,C['ACTORS'],C['ROOT'],C['STATE']/'admitted'))
    report=dict(zip(('path','sha256'),args.report))
    context=A['qualified_helpers'](C['TRANSITION'])
    binding=J['binding'](J['module'](),args.completion253,args.shipment256)
    r,p,layout,source,tools,tip,pair=model(TREE,args.revision,report,binding,context)
    stage.mkdir(mode=0o700)
    plans=[]
    def add(label,dest,members):
        file=M['save'](stage/(label+'-seal-plan.json'),plan(dest,members),0o444)
        plans.append(dict(destination=str(dest),plan=file,argv=['sudo','-n',*seal_command(file)]))
    paths=X['paths'](TREE)
    add('actors',C['ACTORS'],[member(n,paths[n],v) for n,v in r['production_sources'].items()])
    pending=M['save'](stage/'request.json',r,0o444)
    request=C['ref'](KIT/'request.json',pending['sha256'])
    rows=[member(n,path,r['operator_hashes'][n]) for n,path in paths.items()]
    rows.extend(member(n,path,r['helpers'][n]) for n,path in tools.items())
    rows.append(member('request.json',pending['path'],pending['sha256']))
    add('controller',KIT,rows)
    A['window'](pair,time.time())
    prepared=dict(schema='foundation-231-99958116-retry-exec-stage-v3',phase=REHEARSAL,plans=plans,request=request,
                  run=command(request),profile=r['profile'],source_tip=tip,report=report,deadline=pair['deadline'],
                  parent_confirmation=C['CONFIRMED'],scope_confirmation=C['EVIDENCE'],negative=r['negative'],eof=r['eof'],
                  previous_actor=r['previous_actor'],parent_route=r['parent_route'],release=r['release'],
                  parent_view=r['parent_view'],budget=r['budget'],image_unchanged=True,report_headroom=90,
                  service_started=False,fit_performed=False,replay_admitted=False,publication_authorized=False)
    print(json.dumps(M['save'](stage/'prepared.json',prepared,0o400)))


if __name__=='__main__':
    main()
