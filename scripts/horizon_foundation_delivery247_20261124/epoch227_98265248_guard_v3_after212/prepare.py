"""Generate the exact guard artifacts and seal only after an approved aggregate."""
from pathlib import Path
import argparse
import ast
import hashlib
import json
import os
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'common.py'))
ROOT=HERE.parents[2]
for key in ('KIT','SEALER','SEALER_SHA','PREPARED','METHOD','BUDGET','PREREQS',
            'pin','ref','bound','sha','encode','save','source_confirmation'):
    globals()[key]=C[key]


def render(root,revision,activation):
    assert HERE==root/C['SCRIPT']
    C['prior']()
    C['envelope'](BUDGET,bound(PREREQS))
    publication=source_confirmation(root,revision)
    files=C['generated'](root,revision)
    files.update({name:(HERE/name).read_bytes() for name in PREPARED})
    bridge=C['BRIDGE']['inputs'](C['git'],root,C['CPUS'])
    assert {k:sha(v) for k,v in bridge.items()}==publication['bridge']
    assert not files.keys() & bridge.keys()
    files.update(bridge)
    for name,body in files.items():
        if name.endswith('.py'):
            ast.parse(body)
    files['controls-binding.json']=encode(dict(schema='foundation-227-v3-joint-controls-binding-v1',activation=activation,release=bound(activation['qualified'])['scope_bindings']['roster_release']))
    files['source-publication.json']=encode(publication)
    pub=pin(KIT/'source-publication.json',sha(files['source-publication.json']))
    files['compiler-recipe.json']=encode(C['recipe'](root,revision,pub))
    return files


def summary(files):
    result={name:sha(body) for name,body in files.items()}
    assert len(result)==len(C['SEALED'])+8
    return dict(sha256=sha(encode(result)),files=result,
        compiler_started=False,current_resource_fit_performed=False,production_admitted=False,publication_authorized=False)


def seal(stage,files):
    assert stage.is_absolute() and stage.resolve()==stage and not os.path.lexists(stage)
    assert not stage.is_relative_to(ROOT) and not stage.is_relative_to(KIT)
    assert not os.path.lexists(KIT)
    assert ref(SEALER)==pin(SEALER,SEALER_SHA)
    stage.mkdir(mode=0o700)
    members=[]
    for name,data in sorted(files.items()):
        assert Path(name).name==name
        item=save(stage/name,data)
        assert item['sha256']==sha(data)
        members.append(dict(name=name,source=item['path'],sha256=item['sha256'],mode=0o444))
    plan=save(stage/'deployment-plan.json',encode(dict(schema='jetstreamer-sealed-deployment-plan-v1',
        destination=str(KIT),members=members)))
    subprocess.run([str(SEALER),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',SEALER_SHA],
                   check=True,timeout=120)
    sealed=ref(KIT/'deployment-seal-receipt.json')
    receipt=bound(sealed)
    assert receipt['plan_sha256']==plan['sha256'] and receipt['destination']==str(KIT)
    assert receipt['sealer_sha256']==SEALER_SHA
    assert receipt['publication_authorized'] is receipt['replay_launch_authorized'] is False
    assert {row['name']:row['sha256'] for row in receipt['members']}==summary(files)['files']
    for name,data in files.items():
        path=KIT/name
        assert path.lstat().st_mode&0o7777==0o444 and path.lstat().st_nlink==1 and path.lstat().st_uid==0
        assert ref(path)==pin(path,sha(data))
    (KIT/'output').mkdir(mode=0o700)
    actor=runpy.run_path(str(KIT/'qualify.py'))
    recipe,_,_=actor['setup']()
    assert recipe==json.loads(files['compiler-recipe.json'])
    assert not (KIT/'admission.json').exists() and not (KIT/'launch.json').exists()
    result=dict(summary(files),seal=sealed,plan=plan,unit=C['UNIT'],selected_tests=C['TESTS'],
                control=ref(KIT/'qualify.py'),recipe=ref(KIT/'compiler-recipe.json'),
                current_report_required=True,root_admission_required=True)
    return save(stage/'prepared.json',encode(result))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('review','seal'))
    cli.add_argument('--revision',required=True)
    cli.add_argument('--aggregate')
    cli.add_argument('--stage',type=Path)
    for key in ('qualified','dispatch','handoff','registration'):cli.add_argument('--'+key,required=True)
    cli.add_argument('--completion253')
    a=cli.parse_args()
    assert __debug__ and os.geteuid()==0 and (a.action=='seal')==bool(a.aggregate)==bool(a.stage)
    j=runpy.run_path(str(HERE/'joint.py'))
    activation=j['arguments'](a.qualified,a.dispatch,a.handoff,a.registration,a.completion253)
    files=render(ROOT,a.revision,activation)
    proof=summary(files)
    if a.action=='seal':
        assert proof['sha256']==a.aggregate
        proof['sealed_controls']=seal(a.stage,files)
    print(json.dumps(proof,sort_keys=True),flush=True)

if __name__=='__main__':
    main()
