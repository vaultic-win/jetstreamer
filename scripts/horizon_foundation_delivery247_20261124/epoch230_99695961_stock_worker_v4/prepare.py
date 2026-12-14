"""Validate the V3 operator and generate only the new fixture and worker package."""
from pathlib import Path
import argparse,json,os,runpy,subprocess

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
OLD=C['ACTIVE']
F=C['F']
T=C['T']
PRE=runpy.run_path(str(OLD/'prepare.py'))
I=PRE['I']
git=lambda *a,raw=None:C['git'](*a,raw=raw,repo=HERE.parents[2])


V3=runpy.run_path(str(C['V3']/'prepare.py'))
AFTER=HERE.with_name('epoch230_99695961_stock_after227_v1066')
PR=runpy.run_path(str(AFTER/'pricing.py'))
PRIOR_SHA='9d203353967e18c713898fb290dd6b8ce561a3c536e90fa17ce3aedfdc1426fd'


def generated():
    legacy={n:(C['PREVIOUS']/n).read_bytes() for n in ('fit.py','role229.py','peer229.py')}
    kit=PR['pricing'](legacy,PR['PLACEMENT'].read_bytes(),PR['PEER'].read_bytes(),(AFTER/'phase227.py').read_bytes())
    kit['peer229.py']=legacy['peer229.py']
    kit.update({n:(C['V3']/n).read_bytes() for n in ('trace.py','failure.py')})
    assert {n:C['digest'](v) for n,v in kit.items()}==C['GENERATED']
    for n,v in kit.items():compile(v,n,'exec')
    return kit


def source(rev):
    named,old=V3['source'](rev)
    assert len(named)==47 and C['digest'](C['encode'](named))==PRIOR_SHA
    assert old['unit']==F['UNIT']!=C['X']['UNIT'] and len(old['tests'])==19
    paths=[*(HERE/n for n in sorted(C['DIRECT']|{'prepare.py','test_worker.py','README.md'})),
           AFTER/'pricing.py',AFTER/'phase227.py',PR['PLACEMENT'],PR['PEER']]
    for p in paths:
        n=str(p.relative_to(HERE.parents[2]))
        raw=git('show',rev+':'+n)
        assert n not in named and raw==p.read_bytes()
        if n.endswith('.py'):compile(raw,n,'exec')
        named[n]=C['digest'](raw)
    kit={n:(HERE/n).read_bytes() for n in C['DIRECT']}|generated()
    assert set(kit)==C['CONTROL_NAMES']
    return named,old,kit


def main():
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=('review','seal'))
    p.add_argument('--revision',required=True)
    p.add_argument('--stage',type=Path)
    a=p.parse_args()
    rev=a.revision
    named,old,kit=source(rev)
    members={n:C['digest'](raw) for n,raw in kit.items()}
    review=dict(revision=rev,members=members,operator_sources=named,catalog=C['EXPECTED_CATALOG'],sources=old['source_manifest'],
        tests=old['tests'],commands=old['argv'],old_unit=old['unit'],new_unit=C['unit']('worker'),previous_failure=F['REFS'],
        previous_refusal=C['X']['DRAIN'],isolation=C['ISO']['OPTIONS'],fixture=C['unit']('fixture'),
        fixture_seconds=C['duration']('fixture'),worker_seconds=C['duration']('worker'),service_ram=C['SERVICE_RAM'],trace_mount=T['TMPFS'],trace_bytes=640,worker_started=False,**C['POLICY'])
    if a.action=='review':
        assert a.stage is None
        print(json.dumps(review,sort_keys=True))
        return
    assert os.getuid()==os.geteuid()==0 and not git('status','--porcelain')
    stage=a.stage
    assert stage and stage.is_absolute() and stage.parent==C['AUDIT'] and not os.path.lexists(stage)
    assert not os.path.lexists(C['ROOT'])
    tip=C['publication'](rev,named)
    original,b,s=C['original'](I)
    req=C['before'](I,live=False)
    assert original['evidence']==PRE['E']['actual'](I['read'])
    assert original['catalog']==review['catalog']
    assert C['manifest'](lambda p:I['read'](I['ref'](p)))['roles']['worker']==old
    actor=runpy.run_path(str(HERE/'admit.py'))
    actor['P']['ROLE']['static'](I,actor['P'])
    sealer=C['SEALER']
    assert I['ref'](sealer)==C['pin'](sealer,C['SEALER_HASH'])
    binding=dict(schema='foundation-e230-stock-worker-binding-v4',previous_refusal=C['X']['DRAIN'],
        isolation=C['ISO']['OPTIONS'],members=members,catalog=C['EXPECTED_CATALOG'],
        evidence=original['evidence'],source_files=named,operator_revision=rev,published_tip=tip,policy=C['POLICY'],
        original=dict(binding=b,seal=s),prerequisites=req,trace_tmpfs=T['TMPFS'],test_only=True)
    I['mkdir'](stage)
    save=lambda name,body:I['save'](stage/name,body,0o400,0)
    items=[]
    for name in sorted(set(members)|{'binding.json'}):
        body=binding if name=='binding.json' else kit[name]
        row=save(name,body)
        items.append(dict(name=name,source=row['path'],sha256=row['sha256'],mode=0o444))
    plan=save('deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',
                                         destination=str(C['CONTROL']),members=items))
    I['mkdir'](C['ROOT'],mode=0o755)
    subprocess.run([sealer,plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',C['SEALER_HASH']],check=True)
    deployed=runpy.run_path(str(C['CONTROL']/'admit.py'))
    accepted,r,z=deployed['C']['envelope'](C['CONTROL'],I,live=False)
    assert binding==accepted and I['read'](z)['plan_sha256']==plan['sha256']
    for role in C['ROLES']:
        assert deployed['properties'](role)==actor['properties'](role)
        for phase in actor['PHASES']:
            q=deployed['pricing'](phase,role)
            assert q['C']['LIMIT']==C['duration'](role) and q['C']['ROOT']==C['ROOT']
    print(json.dumps(save('prepared.json',dict(review=review,binding=r,plan=plan,seal=z,admission_issued=False))))


if __name__=='__main__':main()
