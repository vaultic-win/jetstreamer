"""Prepare one private prerequisite. No service calls to start or change units."""
from pathlib import Path
import argparse
import json
import os
import runpy

HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE/'inputs.py'))
C,N,A,M,G,S=(X[k] for k in ('C','N','A','M','G','S'))
TREE=HERE.parents[2]
VIEW,REHEARSAL=C['PHASES']
SEALER=C['ref'](C['V']/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment',C['SEALER_SHA'])


def controller(phase):
    assert phase in C['PHASES']
    return 'foundation231-99958116-'+phase+'-controller-retry-dec13-v2.scope'


def command(phase,request):
    kit=C['KITS'][phase]
    C['exact'](request,kit/'request.json')
    return ['sudo','-n','--preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND','systemd-run','--scope','--quiet',
            '--unit='+controller(phase),'--property=MemoryMax=512M',
            '--property=MemorySwapMax=0','--','/usr/bin/python3','-IB',str(kit/'qualify.py'),request['sha256']]


def seal_command(plan,gid=0):
    assert gid in (0,1000)
    return ['/usr/bin/setpriv','--regid',str(gid),'--clear-groups','--',SEALER['path'],plan['path'],
            '--plan-sha256',plan['sha256'],'--self-sha256',SEALER['sha256']]


def member(n,path,digest,mode=0o444):
    assert Path(n).name==n and Path(path).is_absolute() and M['digest'](digest)
    return dict(name=n,source=str(path),sha256=digest,mode=mode)


def plan(dest,rows):
    assert len({r['name'] for r in rows})==len(rows)
    return dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(dest),members=rows)


def image(p):
    assert p['node']==C['NODE']
    return plan(C['STATE']/'images',[member('jetstreamer-node',p['node_copy_source']['path'],C['NODE_SHA'],0o555)])


def metadata(hashes,p,source):
    profile=C['ref'](C['STATE']/'profile.json',C['sha'](C['encode'](p)))
    rejection=C['ref'](C['STATE']/'source-contract.json',C['sha'](C['encode'](source)))
    img=C['ref'](C['STATE']/'image-plan.json',C['sha'](C['encode'](image(p))))
    actors={k:hashes[k] for k in C['ACTOR_FILES']}
    return dict(profile=profile,rejection_source=rejection,image_plan=img,production_sources=actors)


def seal_fields(doc,dest,members):
    assert doc['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert doc['destination']==str(dest) and doc['sealer_sha256']==SEALER['sha256']
    assert all(doc[k] is False for k in ('publication_authorized','replay_launch_authorized','r2_mutations','remote_mutations'))
    assert len(doc['members'])==len(members)
    assert {row['name']:row['sha256'] for row in doc['members']}==members
    assert all(row['bytes']>0 and row['mode']==('0555' if row['name']=='jetstreamer-node' else '0444')
               for row in doc['members'])


def seals(dest,members):
    ref=M['ref'](dest/'deployment-seal-receipt.json')
    doc=M['bound'](ref)
    seal_fields(doc,dest,members)
    for row in doc['members']:
        path=dest/row['name']
        assert M['ref'](path)['sha256']==row['sha256']
        meta=M['identity'](path)
        assert meta['size']==row['bytes'] and meta['mode']==int(row['mode'],8)
    return ref


def runtime(r,p,source):
    assert M['bound'](r['profile'])==p and M['bound'](r['rejection_source'])==source
    assert M['bound'](r['image_plan'])==image(p)
    return dict(metadata=seals(C['STATE'],{Path(r[k]['path']).name:r[k]['sha256'] for k in ('profile','rejection_source','image_plan')}),
                production=seals(C['ACTORS'],r['production_sources']))


def check_node(r,p):
    image_seal=seals(C['STATE']/'images',{'jetstreamer-node':C['NODE_SHA']})
    assert M['bound'](image_seal)['plan_sha256']==r['image_plan']['sha256']
    node=N['node_view'](p,dict(C['NODE'],kind='node-exec',destination=C['NODE']['path'],**M['identity'](C['NODE']['path'])))
    return node,image_seal


def prior(r,p,source):
    if r['phase']==VIEW:
        assert r['parent_view'] is None and not os.path.lexists(C['STATE']/'images')
        return None
    assert r['phase']==REHEARSAL
    node,img=check_node(r,p)
    E=runpy.run_path(str(HERE/'evidence.py'))
    result=E['check'](C['exact'](r['parent_view'],C['VIEW']/'verified-drain.json'),VIEW,r,p,node)
    assert result['image_seal']==img and result['runtime_seals']==runtime(r,p,source)
    assert result['rejection_source']==r['rejection_source']
    assert result['parent_view'] is None
    assert result['controller_seal']==seals(C['VIEW'],r['operator_hashes']|{'request.json':result['request']['sha256']})
    for name,iid,cursor in [(result['unit'],result['invocation_id'],result['producer_pid1']['__CURSOR']),
                            (result['guard_unit'],result['guard_invocation'],result['initial_guard_pid1']['__CURSOR'])]:
        M['closed'](name,iid,cursor,C['BOOT'])
    for name in (controller(VIEW),C['VIEW_GUARD'].removesuffix('.service')+'.timer'):
        assert M['props'](name,['ActiveState','Job'])==dict(ActiveState='inactive',Job='')
        if name==controller(VIEW):
            assert M['props'](name,['ControlGroup'])==dict(ControlGroup='')
        assert not os.path.lexists(Path('/sys/fs/cgroup/system.slice')/name)
    retained=result['retained_root']
    X['Q']['empty'](C['VIEW']/'consumed-fixture-root',[retained['device'],retained['inode']])
    return node


def model(phase,tree,rev,report,negative,eof,view,context):
    assert phase in C['PHASES'] and (phase==VIEW)==(view is None)
    hashes,tip=X['provenance'](tree,rev)
    q,common,j,_,witness=context
    p,layout=X['prerequisites'](C['CONFIRMED'],negative,eof)
    X['check_prior'](layout,context,negative,eof)
    source=S['from_git'](tree,C['CONFIRMED'])
    C['rejection'](source,p)
    assert M['ref'](SEALER['path'])==SEALER
    tools=X['helper_paths'](tree,context) if phase==REHEARSAL else {}
    helpers={name:C['sha'](path.read_bytes()) for name,path in tools.items()}
    assert not set(hashes)&set(helpers)
    request=dict(schema='foundation-231-99958116-retry-guarded-exec-request-v2',phase=phase,
                 source_tree=str(tree),revision=rev,operator_hashes=hashes,helpers=helpers,
                 history=A['HISTORY']['validate'](),parent_confirmation=C['CONFIRMED'],scope_confirmation=C['EVIDENCE'],
                 negative=negative,eof=eof,parent_view=view,release=q['RELEASE'],active_controls=j['BUILDS'],
                 admission_controller=witness,report=report,prerequisite_hashes=X['PREREQUISITES'],
                 budget=C['budget'](phase),publication_authorized=False,replay_admitted=False,
                 **metadata(hashes,p,source))
    prior(request,p,source)
    pair=A['review'](report,tree,tip,context)
    return request,p,layout,source,tools,tip,pair


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase',choices=C['PHASES'],required=True)
    parser.add_argument('--negative-sha',required=True)
    parser.add_argument('--eof-sha',required=True)
    parser.add_argument('--view-sha')
    parser.add_argument('--report',nargs=2,required=True)
    parser.add_argument('--revision',required=True)
    parser.add_argument('--stage',type=Path,required=True)
    args=parser.parse_args()
    assert __debug__ and X['CHECKOUT'] and os.geteuid()==0
    phase=args.phase
    stage=args.stage
    kit=C['KITS'][phase]
    assert stage.is_absolute() and stage.resolve()==stage and not os.path.lexists(stage)
    assert stage.parent.is_dir() and not stage.is_relative_to(TREE) and not stage.is_relative_to(C['ROOT'])
    assert not os.path.lexists(kit) and not os.path.lexists(C['ROOT'])
    if phase==VIEW:
        assert not os.path.lexists(C['STATE'])
    report=dict(zip(('path','sha256'),args.report))
    context=A['qualified_helpers'](C['TRANSITION'])
    negative=C['ref'](C['NEGATIVE']/'verified-drain.json',args.negative_sha)
    eof=C['ref'](C['EOF']/'verified-drain.json',args.eof_sha)
    view=C['ref'](C['VIEW']/'verified-drain.json',args.view_sha) if args.view_sha else None
    r,p,layout,source,tools,tip,pair=model(phase,TREE,args.revision,report,negative,eof,view,context)
    stage.mkdir(mode=0o700)
    plans=[]
    def add(label,dest,members):
        file=M['save'](stage/(label+'-seal-plan.json'),plan(dest,members),0o444)
        plans.append(dict(destination=str(dest),plan=file,argv=['sudo','-n',*seal_command(file)]))
    paths=X['paths'](TREE)
    if phase==VIEW:
        rows=[]
        for field,doc in (('profile',p),('rejection_source',source),('image_plan',image(p))):
            name=Path(r[field]['path']).name
            file=M['save'](stage/name,doc,0o444)
            assert file['sha256']==r[field]['sha256']
            rows.append(member(name,file['path'],file['sha256']))
        add('runtime',C['STATE'],rows)
        add('actors',C['ACTORS'],[member(n,paths[n],v) for n,v in r['production_sources'].items()])
    pending=M['save'](stage/'request.json',r,0o444)
    request=C['ref'](kit/'request.json',pending['sha256'])
    rows=[member(n,path,r['operator_hashes'][n]) for n,path in paths.items()]
    rows.extend(member(n,path,r['helpers'][n]) for n,path in tools.items())
    rows.append(member('request.json',pending['path'],pending['sha256']))
    add('controller',kit,rows)
    prepared=dict(schema='foundation-231-99958116-retry-exec-stage-v2',phase=phase,plans=plans,request=request,
                  run=command(phase,request),profile=r['profile'],source_tip=tip,report=report,deadline=pair['deadline'],
                  parent_confirmation=C['CONFIRMED'],scope_confirmation=C['EVIDENCE'],negative=negative,eof=eof,
                  parent_view=view,budget=r['budget'],image_sealed_only_inside_fresh_view_fit=True,
                  report_headroom=90,service_started=False,fit_performed=False,replay_admitted=False,publication_authorized=False)
    print(json.dumps(M['save'](stage/'prepared.json',prepared,0o400)))


if __name__=='__main__':
    main()
