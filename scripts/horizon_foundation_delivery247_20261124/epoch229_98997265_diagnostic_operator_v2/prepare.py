"""Prepare a metadata-only actor deployment after actual compiler acceptance."""
from pathlib import Path
import argparse,ast,json,os,runpy
HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE/'runtime.py'));C=H['C'];E=H['E']
CHAIN=runpy.run_path(str(HERE/'chain.py'))
P=runpy.run_path(str(HERE/'fit.py'))


def spec_for(tree,revision,report,compiler):
    assert HERE==tree/H['PACKAGE']
    return dict(schema='foundation-229-98997265-ab-operator-spec-v1',tree=str(tree),revision=revision,
        phase='A+B',unit=C['unit']('capture'),report=H['F']['ref'](report),compiler_acceptance=compiler['acceptance'],
        artifact=compiler['artifact'],compiled_source_revision=compiler['source_revision'],compiler_binding=compiler,
        members={n:H['ref'](H['member'](n))['sha256'] for n in H['MEMBERS']},
        original_formatter_sha256=H['ref'](HERE.with_name('epoch229_98997265_diagnostic_ab')/'prepare.py')['sha256'],
        source_qualified=False,replay_authorized=False,publication_authorized=False)


def render(spec,stage):
    members={n:H['member'](n).read_bytes() for n in H['MEMBERS']}
    assert spec['members']=={n:E['digest'](b) for n,b in members.items()}
    for n,b in members.items():
        if n.endswith('.py'):ast.parse(b,filename=n)
    members['sources.json']=H['encoded'](spec)
    rows=[dict(name=n,source=str(stage/n),sha256=E['digest'](b),mode=0o444) for n,b in members.items()]
    rows.append(dict(name='diagnostic-ab',source=spec['artifact']['path'],sha256=spec['artifact']['sha256'],mode=0o555))
    plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(C['CONTROL']),members=rows)
    members['deployment-plan.json']=H['encoded'](plan);sha=E['digest'](members['deployment-plan.json'])
    script=f"""from pathlib import Path
import hashlib,json,os,runpy,subprocess
assert __debug__ and os.geteuid()==0
stage=Path({str(stage)!r});kit=Path({str(C['CONTROL'])!r})
assert not os.path.lexists(kit)
plan=stage/'deployment-plan.json'
assert hashlib.sha256(plan.read_bytes()).hexdigest()=={sha!r}
spec=json.loads((stage/'sources.json').read_bytes())
assert hashlib.sha256((stage/'sources.json').read_bytes()).hexdigest()=={E['digest'](members['sources.json'])!r}
p=Path(spec['tree'])/{str(H['PACKAGE'])!r}
for n,s in spec['members'].items():
    src=Path(spec['tree'])/({str(H['PACKAGE'].parent)!r}+'/'+{H['SHARED']!r}[n][0]) if n in {H['SHARED']!r} else p/n
    assert hashlib.sha256(src.read_bytes()).hexdigest()==s
h=runpy.run_path(str(p/'runtime.py'));h['publication'](spec,True)
c=runpy.run_path(str(p/'chain.py'))['inspect'](spec['compiler_acceptance'])
assert c['artifact']==spec['artifact'] and c['physically_drained'] is True
sealer=Path({str(H['SEALER'])!r})
assert hashlib.sha256(sealer.read_bytes()).hexdigest()=={H['SEALER_SHA']!r}
subprocess.run([str(sealer),str(plan),'--plan-sha256',{sha!r},'--self-sha256',{H['SEALER_SHA']!r}],check=True)
r=json.loads((kit/'deployment-seal-receipt.json').read_bytes())
assert r['plan_sha256']=={sha!r} and r['sealer_sha256']=={H['SEALER_SHA']!r}
(kit/'output').mkdir(mode=0o700)
print(json.dumps(dict(kit=str(kit),deployment_plan_sha256={sha!r},actor_started=False)))
"""
    ast.parse(script);members['seal.py']=script.encode()
    return members,dict(kit=str(C['CONTROL']),deployment_plan_sha256=sha,files={n:E['digest'](b) for n,b in members.items()},
        compiler_acceptance=spec['compiler_acceptance'],artifact=spec['artifact'],actor_started=False)


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('action',choices=('review','prepare'));a.add_argument('--report',nargs=2,required=True)
    a.add_argument('--compiler-acceptance-sha',required=True);a.add_argument('--revision',required=True)
    a.add_argument('--stage',type=Path,required=True);args=a.parse_args()
    assert __debug__ and os.getuid()==os.geteuid()==0
    assert args.stage.is_absolute() and args.stage.parent==Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
    assert args.stage.parent.resolve(strict=True)==args.stage.parent and not os.path.lexists(args.stage)
    assert not os.path.lexists(C['CONTROL'])
    compiler=CHAIN['inspect'](C['pin'](E['BUILD']/'accepted-build.json',args.compiler_acceptance_sha))
    report=C['pin'](*args.report);P['report'](report,runpy.run_path(str(H['member']('operator_io.py')))['read'])
    spec=spec_for(HERE.parents[2],args.revision,report,compiler)
    H['publication'](spec,True)
    files,result=render(spec,args.stage)
    if args.action=='prepare':
        args.stage.mkdir(mode=0o700)
        for n,b in files.items():H['put'](args.stage/n,b)
    print(json.dumps(result,sort_keys=True))


if __name__=='__main__':main()
