"""Render inert bounded kits after exact report/cohort receipt joins; never compile or launch."""
from pathlib import Path
import argparse,ast,copy,hashlib,json,os,re,runpy
HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE/'common.py'));C=H['C']
RECIPE_SHA='cdb5b839d4425d80a48accf09c8a029f03384a9ccba99c558f40fcff3bc85a2e'
SEALER=C['V']/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
FILES=('contract.py','common.py','fit.py','build.py','admit.py','prepare.py','qualify.py','v4_contract.py')

def encode(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()

def source_recipe(tree,mode,compiler=None,closure=None,request=None):
    raw=(HERE/'recipe.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==RECIPE_SHA
    recipe=json.loads(raw);assert recipe['source']['sha256']==C['SOURCE_SHA']
    if mode=='compile':
        assert request and H['bound'](request)['schema']=='foundation-212-91692166-static-request-v1'
        commands=copy.deepcopy(recipe['commands'])
        for command in commands:
            command['argv']=[str(Path(tree)/C['SOURCE']) if v==recipe['source']['path'] else v.replace('/var/lib/jetstreamer/horizon264-114156709-retained-v3-source-build-dec13-v1',str(C['KIT'])) for v in command['argv']]
        commands.append(dict(phase='actual-static-source-validation',argv=[str(C['KIT']/'output/source'),'prepare',request['path'],request['sha256'],str(C['KIT']/'output')]))
        assert commands[1]['required_passed']==len(commands[1]['required_selectors'])==8
        return dict(commands=commands,dependencies=recipe['dependencies'],rustc=recipe['rustc'])
    assert mode=='close' and compiler and closure
    assert compiler['mode']=='compile' and compiler['tests_passed'] is compiler['metadata_qualification_succeeded'] is True
    assert compiler['normal_test_count']==8 and compiler['source_sha256']==C['SOURCE_SHA']
    assert compiler['physically_drained'] is True and compiler['pid1_success'].startswith('s=')
    assert compiler['artifact']['path']==str(C['KIT']/'output/source') and compiler['proposal']['path']==str(C['KIT']/'output/static-source.json')
    return dict(commands=[dict(phase='actual-closure-validation',argv=[compiler['artifact']['path'],'close',compiler['proposal']['path'],compiler['proposal']['sha256'],closure['path'],closure['sha256'],str(C['CLOSE']/'output/source-candidate.json')])])


def render(spec,stage,read=H['bound']):
    proof=C['cohort'](spec,read)
    kit=C['KIT'] if spec['mode']=='compile' else C['CLOSE']
    assert set(spec['operator_hashes'])==set(FILES)
    for name,digest in spec['operator_hashes'].items():assert H['sha'](HERE/name)==digest
    values={name:(HERE/name).read_bytes() for name in FILES}
    for name,body in values.items():ast.parse(body,filename=name)
    values['sources.json']=encode(spec)
    plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(kit),members=[
        dict(name=n,source=str(stage/n),sha256=hashlib.sha256(b).hexdigest(),mode=0o444) for n,b in values.items()])
    values['deployment-plan.json']=encode(plan)
    plan_sha=hashlib.sha256(values['deployment-plan.json']).hexdigest()
    seal=f'''"""Explicit root-only seal; does not launch a service."""
from pathlib import Path
import hashlib,json,os,subprocess
STAGE=Path({str(stage)!r});KIT=Path({str(kit)!r});PLAN={plan_sha!r}
SEALER=Path({str(SEALER)!r});SHA={SEALER_SHA!r}
def main():
 assert os.geteuid()==0 and __debug__ and not os.path.lexists(KIT)
 assert hashlib.sha256(SEALER.read_bytes()).hexdigest()==SHA
 p=STAGE/'deployment-plan.json';assert hashlib.sha256(p.read_bytes()).hexdigest()==PLAN
 subprocess.run([str(SEALER),str(p),'--plan-sha256',PLAN,'--self-sha256',SHA],check=True)
 receipt=json.loads((KIT/'deployment-seal-receipt.json').read_bytes())
 assert receipt['plan_sha256']==PLAN and receipt['sealer_sha256']==SHA
 (KIT/'output').mkdir(mode=0o700)
 print(json.dumps(dict(kit=str(KIT),plan_sha256=PLAN,compiler_started=False)))
if __name__=='__main__':main()
'''
    ast.parse(seal);values['seal.py']=seal.encode()
    return values,dict(schema='foundation-212-91692166-source-preparation-v1',kit=str(kit),plan_sha256=plan_sha,
        files={n:hashlib.sha256(b).hexdigest() for n,b in values.items()},report=spec['report'],
        dispatch_release=spec['dispatch_release'],mode=spec['mode'],compiler_started=False,replay_admitted=False,publication_authorized=False)


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cohort',choices=['v4','e229'],required=True)
    p.add_argument('--source-request',nargs=2,metavar=('PATH','SHA256'))
    p.add_argument('action',choices=['review','prepare']);p.add_argument('--mode',choices=['compile','close'],required=True)
    for name in ('report','dispatch-release','native-release'):
        p.add_argument('--'+name,nargs=2,metavar=('PATH','SHA256'),required=True)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--registration231',nargs=2,metavar=('PATH','SHA256'))
    group.add_argument('--absent231',action='store_true')
    p.add_argument('--source-tree',type=Path,required=True);p.add_argument('--published-revision',required=True)
    p.add_argument('--cpus',type=int,nargs=2,required=True);p.add_argument('--stage',type=Path,required=True)
    p.add_argument('--compiler-acceptance',nargs=2);p.add_argument('--closure-references',nargs=2)
    return p

def main():
    a=parser().parse_args();assert os.geteuid()==0 and __debug__
    assert a.stage.is_absolute() and not os.path.lexists(a.stage) and a.stage.parent.resolve()==a.stage.parent
    assert re.fullmatch('[a-f0-9]{40}',a.published_revision)
    assert (a.mode=='close')==bool(a.compiler_acceptance)==bool(a.closure_references)
    spec=dict(schema='foundation-212-91692166-source-qualification-inputs-v1',cohort=a.cohort,mode=a.mode,source_tree=str(a.source_tree),published_revision=a.published_revision,
        cpus=C['selected_cpus'](a.cpus),ram_bytes=(1<<30) if a.mode=='compile' else (512<<20),persistent_bytes=128<<20,duration_seconds=120,
        operator_hashes={name:H['sha'](HERE/name) for name in FILES},publication_authorized=False)
    for key in ('report','dispatch_release','native_release'):spec[key]=C['pin'](*getattr(a,key))
    spec['registration231']=C['pin'](*a.registration231) if a.registration231 else None
    spec['denial231']=C['DENIAL'] if a.absent231 else None
    if a.mode=='close':
        spec['compiler_acceptance']=C['pin'](*a.compiler_acceptance);spec['closure_references']=C['pin'](*a.closure_references)
        accepted=H['bound'](spec['compiler_acceptance'])
        assert spec['compiler_acceptance']['path']==str(C['KIT']/'accepted-build.json')
        spec['static_source']=accepted['proposal']
        closure=H['bound'](spec['closure_references'])
        assert closure['schema']=='foundation-212-91692166-closure-references-v1' and closure['prepared']==accepted['proposal']
        spec['recipe']=source_recipe(a.source_tree,a.mode,accepted,spec['closure_references'])
    else:
        assert a.source_request
        spec['source_request']=C['pin'](*a.source_request)
        spec['recipe']=source_recipe(a.source_tree,a.mode,request=spec['source_request'])
    H['publication'](spec,False)
    values,review=render(spec,a.stage)
    if a.action=='prepare':
        a.stage.mkdir(mode=0o700)
        for name,body in values.items():H['put'](a.stage/name,body)
        H['put'](a.stage/'prepared.json',review)
    print(json.dumps(review,sort_keys=True))

if __name__=='__main__':main()
