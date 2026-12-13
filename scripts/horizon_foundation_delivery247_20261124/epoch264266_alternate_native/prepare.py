"""Review or prepare exactly one private source-only kit. Never executes the compiler or source."""
from pathlib import Path
import argparse
import ast
import json
import os
import runpy

HERE = Path(__file__).resolve().parent
H = runpy.run_path(str(HERE/'runtime.py'))
C = H['C']


def render(spec, stage):
    kit = C['KITS'][spec['mode']]
    members = {name:C['stable'](H['member'](name),1<<20) for name in H['MEMBERS']}
    for name, body in members.items():
        if name.endswith('.py'):ast.parse(body,filename=name)
    assert spec['members'] == {n:C['digest'](b) for n,b in members.items()}
    members['sources.json'] = H['encoded'](spec)
    plan = dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(kit),members=[
        dict(name=n,source=str(stage/n),sha256=C['digest'](b),mode=0o444) for n,b in members.items()])
    members['deployment-plan.json'] = H['encoded'](plan)
    plan_sha = C['digest'](members['deployment-plan.json'])
    body = f'''"""One explicit seal of an unused private source metadata kit."""
from pathlib import Path
import hashlib,json,os,subprocess
def main():
    kit = Path({str(kit)!r})
    plan = Path({str(stage/'deployment-plan.json')!r})
    sealer = Path({str(H['SEALER'])!r})
    assert __debug__ and os.geteuid()==0 and not os.path.lexists(kit)
    assert hashlib.sha256(sealer.read_bytes()).hexdigest()=={H['SEALER_SHA']!r}
    assert hashlib.sha256(plan.read_bytes()).hexdigest()=={plan_sha!r}
    subprocess.run([str(sealer),str(plan),'--plan-sha256',{plan_sha!r},'--self-sha256',{H['SEALER_SHA']!r}],check=True)
    receipt=json.loads((kit/'deployment-seal-receipt.json').read_bytes())
    assert receipt['plan_sha256']=={plan_sha!r} and receipt['sealer_sha256']=={H['SEALER_SHA']!r}
    (kit/'output').mkdir(mode=0o700)
    print(json.dumps(dict(kit=str(kit),plan_sha256={plan_sha!r},source_qualified=False,compiler_started=False)))
if __name__=='__main__':
    main()
'''
    ast.parse(body)
    members['seal.py'] = body.encode()
    return members, dict(mode=spec['mode'],kit=str(kit),unit=spec['unit'],plan_sha256=plan_sha,
        files={n:C['digest'](b) for n,b in members.items()},report=spec['report'],capture=spec['capture'],
        source_qualified=False,compiler_started=False,replay_admitted=False,publication_authorized=False)


def spec_for(tree, mode, report, revision, compiler, finality_plans):
    assert mode in C['KITS'] and (mode in ('264','266')) == bool(compiler)
    assert set(finality_plans)==(set() if mode=='build' else {mode})
    assert HERE == tree/H['PACKAGE']
    assert tree.resolve(strict=True)==tree
    return dict(schema='foundation-264266-alternate-compare-spec-v1',mode=mode,tree=str(tree),
        finality_plans=finality_plans,revision=revision,unit=C['UNITS'][mode],cpus=[60,61] if mode=='266' else [30,31],seconds=120,disk=128<<20,tmpfs=128<<20,
        ram=1<<30,report=report,
        members={name:H['reference'](H['member'](name))['sha256'] for name in H['MEMBERS']},
        compiler_acceptance=None if compiler is None else dict(path=str(C['BUILD']/'accepted-build.json'),sha256=compiler),
        recipes=C['recipes'](tree),capture=C['rpc_review'](tree)[1],source_qualified=False,
        replay_admitted=False,publication_authorized=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('review','prepare'))
    p.add_argument('mode',choices=tuple(C['KITS']))
    p.add_argument('--report',nargs=2,required=True,metavar=('PATH','SHA'))
    p.add_argument('--revision',required=True)
    p.add_argument('--stage',required=True,type=Path)
    p.add_argument('--compiler-sha')
    p.add_argument('--finality-plans',nargs=2,metavar=('PATH','SHA'))
    a = p.parse_args()
    assert __debug__ and os.geteuid()==0 and a.stage.is_absolute()
    assert a.stage.parent==Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
    assert not os.path.lexists(a.stage) and a.stage.parent.resolve(strict=True)==a.stage.parent
    assert not os.path.lexists(C['KITS'][a.mode])
    assert bool(a.finality_plans)==(a.mode!='build')
    spec = spec_for(HERE.parents[2],a.mode,dict(path=a.report[0],sha256=a.report[1]),a.revision,a.compiler_sha,{} if a.mode=='build' else C['plans'](HERE.parents[2],dict(path=a.finality_plans[0],sha256=a.finality_plans[1])))
    H['publication'](spec)
    H['prior'](spec)
    pricing = runpy.run_path(str(HERE/'fit.py'))
    evidence = pricing['report'](spec['report'],H['bound'])
    fleet=H['bound'](evidence['fleet'])
    assert [r['state'] for r in fleet['inventory']['entries'] if r['epoch']==(266 if a.mode=='266' else 264)]==['missing']
    pricing['C']['window'](evidence['deadline'],pricing['time'].time())
    members,review = render(spec,a.stage)
    if a.action=='prepare':
        a.stage.mkdir(mode=0o700)
        for name, payload in members.items():
            H['put'](a.stage/name,payload)
        H['put'](a.stage/'prepared.json',review)
    print(json.dumps(review,sort_keys=True))


if __name__=='__main__':
    main()
