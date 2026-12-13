"""Validate source bytes or seal a separate, shorter controller. Never runs the worker."""
from pathlib import Path
import argparse,os,runpy,subprocess,json
HERE=Path(__file__).resolve().parent
W=runpy.run_path(str(HERE/'window.py'))
DAY=HERE.with_name(W['OLD'])
C=runpy.run_path(str(DAY/'contract.py'))
E=runpy.run_path(str(DAY/'evidence.py'))
I=runpy.run_path(str(DAY.with_name('epoch231_99958116_launcher_v4')/'operator_io.py'))
git=lambda *a:C['git'](*a,repo=HERE.parents[2])


def metadata(rev):
    assert git('rev-parse','HEAD').decode().strip()==rev
    assert W['worker_source']()==DAY
    files={}
    for name in ('prepare.py','window.py','timed.py','test_window.py','README.md'):
        rel=W['PREFIX']+name
        body=git('show',rev+':'+rel)
        assert body==(HERE/name).read_bytes()
        if name.endswith('.py'):compile(body,rel,'exec')
        files[rel]=C['digest'](body)
    return files


def main():
    p=argparse.ArgumentParser()
    p.add_argument('operation',choices=['review','seal'])
    p.add_argument('--revision',required=True)
    p.add_argument('--stage',type=Path)
    args=p.parse_args()
    rev=args.revision
    files=metadata(rev)
    if args.operation=='review':
        assert args.stage is None
        print(json.dumps(dict(files=files,seconds=W['LIMIT'],custody=W['CUSTODY'],worker_started=False)))
        return
    assert os.geteuid()==os.getuid()==0 and not git('status','--porcelain')
    dest=W['DEST']
    stage=args.stage
    assert stage and stage.parent==C['AUDIT'] and not os.path.lexists(stage) and not os.path.lexists(dest)
    assert not os.path.lexists(C['state']('worker'))
    sealed=runpy.run_path(str(W['WORKER']/'contract.py'))
    b,r,s=W['original'](I,sealed)
    assert E['actual'](I['read'])==b['evidence']
    tip=C['publication'](rev,files)
    git('merge-base','--is-ancestor',W['OP'],tip)
    timings=W['evidence'](I['read'],E['CLOSED'])
    doc=dict(schema='foundation-e230-worker-clock-v1',sources=files,source_revision=rev,published_tip=tip,
        worker_binding=r,worker_seal=s,timings=timings,policy=C['POLICY'],catalog_maximum_seconds=1440,
        runtime_max_seconds=W['LIMIT'],custody_seconds=W['CUSTODY'])
    sealer=C['SEALER']
    assert I['ref'](sealer)==C['pin'](sealer,C['SEALER_HASH'])
    I['mkdir'](stage)
    save=lambda name,obj:I['save'](stage/name,obj,0o400,0)
    members=[]
    for name in ('window.py','timed.py','clock.json'):
        data=doc if name=='clock.json' else git('show',rev+':'+W['PREFIX']+name)
        f=save(name,data)
        if name!='clock.json':assert f['sha256']==files[W['PREFIX']+name]
        members.append(dict(name=name,source=f['path'],sha256=f['sha256'],mode=0o444))
    plan=save('deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',
                                         destination=str(dest),members=members))
    subprocess.run([sealer,plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',C['SEALER_HASH']],check=True)
    actor=runpy.run_path(str(dest/'timed.py'))
    proof=actor['W']['verified'](I,actor['C'],actor['E'])
    assert doc==I['read'](proof['clock']) and I['read'](proof['seal'])['plan_sha256']==plan['sha256']
    print(json.dumps(save('prepared.json',dict(proof=proof,plan=plan,actor=I['ref'](dest/'timed.py'),worker_started=False))))


if __name__=='__main__':main()
