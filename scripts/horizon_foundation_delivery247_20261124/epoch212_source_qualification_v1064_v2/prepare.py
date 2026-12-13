"""Render or prepare one private E212 comparison kit. No compiler or comparison execution."""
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
        ast.parse(body,filename=name)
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
        compiler_acceptance=spec['compiler_acceptance'],gcs=spec['gcs'],prior_comparison=C['PINS'],failed_build_v1=C['FAILED_BUILD_V1'],
        headers=spec['headers'],original_failure=C['FAILURES'],prior_diagnostic=C['DIAGNOSTIC'],alternate=spec['alternate'],
        source_qualified=False,compiler_started=False,replay_admitted=False,publication_authorized=False)


def spec_for(tree,mode,report,revision,compiler_sha,gcs):
    assert mode in C['KITS'] and HERE==tree/H['PACKAGE'] and tree.resolve(strict=True)==tree
    if mode=='build':
        assert compiler_sha is gcs is None
        compiler=None
    else:
        compiler=C['pin'](C['BUILD']/'accepted-build.json',compiler_sha)
        C['authenticate'](tree,gcs)
    headers=C['DIAGNOSTIC']['headers']
    alternate=C['alternate_review'](C['PINS']['retrieval'],C['PINS']['owner'])
    C['closed'](tree,alternate)
    rpc,capture=C['rpc_review'](tree)
    summary=C['header_review'](headers,rpc)[0]['summary']
    spec=dict(schema='foundation-e212-reader-policy-spec-v2',mode=mode,tree=str(tree),
        revision=revision,unit=C['UNITS'][mode],cpus=[20,21],seconds=120,disk=128<<20,
        ram=1<<30 if mode=='build' else 512<<20,report=report,
        compiler_acceptance=compiler,gcs=gcs,prior_comparison=C['PINS'],failed_build_v1=C['FAILED_BUILD_V1'],
        original_failure=C['FAILURES'],headers=headers,header_observations=summary,
        members={name:H['reference'](H['member'](name))['sha256'] for name in H['MEMBERS']},
        prior_diagnostic=C['DIAGNOSTIC'],alternate=alternate,recipes=C['recipes'](tree,alternate),capture=capture,source_qualified=False,
        replay_admitted=False,publication_authorized=False)
    C['failed_v1'](spec)
    return spec


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('review','prepare'))
    p.add_argument('mode',choices=tuple(C['KITS']))
    p.add_argument('--report',nargs=2,required=True,metavar=('PATH','SHA'))
    p.add_argument('--revision',required=True)
    p.add_argument('--stage',required=True,type=Path)
    p.add_argument('--compiler-sha')
    p.add_argument('--retrieval-sha')
    p.add_argument('--gcs-not-before-unix',type=int)
    a = p.parse_args()
    assert __debug__ and os.geteuid()==0 and a.stage.is_absolute()
    assert a.stage.parent==Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
    assert not os.path.lexists(a.stage) and a.stage.parent.resolve(strict=True)==a.stage.parent
    assert not os.path.lexists(C['KITS'][a.mode])
    if a.mode=='build':
        assert a.compiler_sha is a.retrieval_sha is a.gcs_not_before_unix is None
        gcs=None
    else:
        assert all((a.compiler_sha,a.retrieval_sha,a.gcs_not_before_unix))
        gcs=dict(receipt=C['pin'](C['PRIOR']['RPC_ROOT']/'retrieval.json',a.retrieval_sha),
                 not_before_unix=a.gcs_not_before_unix)
    spec=spec_for(HERE.parents[2],a.mode,C['pin'](*a.report),a.revision,a.compiler_sha,gcs)
    H['publication'](spec)
    H['prior'](spec)
    pricing = runpy.run_path(str(HERE/'fit.py'))
    evidence = pricing['report'](spec['report'],H['bound'])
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
