"""Review source or seal an unused V3 operator. The failed V2 remains untouched."""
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


def source(rev):
    assert git('rev-parse','HEAD').decode().strip()==rev
    git('merge-base','--is-ancestor',F['ORIGIN'],rev)
    kit,named,cat,r=PRE['metadata'](git)
    assert r==rev and C['digest'](kit['catalog.json'])==C['EXPECTED_CATALOG']
    for name,h in named.items():
        assert C['digest'](git('show',F['ORIGIN']+':'+name))==h
    old=cat['roles']['worker']
    assert len(old['argv'])==16 and len(old['tests'])==19 and old['source_manifest']['files']==175
    assert old['unit']==F['UNIT']!=C['unit']('worker') and old['revision']==C['BUILD']
    assert str(T['TRACE'])==PRE['E']['TRACE_ROOT'] and PRE['E']['SYNT']==T['EXPECTED']
    T['keyset'](kit['signed-review.json'])
    assert T['SIZE']+cat['work_tmpfs_included']<=C['SERVICE_RAM']
    for path in [*(HERE/n for n in sorted(C['CONTROL_NAMES']|{'prepare.py','test_worker.py','README.md'})),
                 *(C['PREVIOUS']/n for n in ('window.py','timed.py','fit.py','role229.py','contract.py','peer229.py'))]:
        name=str(path.relative_to(HERE.parents[2]))
        data=git('show',rev+':'+name)
        assert path.read_bytes()==data and name not in named
        named[name]=C['digest'](data)
        if path.parent!=HERE:assert data==git('show',F['ORIGIN']+':'+name)
        if path.suffix=='.py':compile(data,name,'exec')
    return named,old


def main():
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=('review','seal'))
    p.add_argument('--revision',required=True)
    p.add_argument('--stage',type=Path)
    a=p.parse_args()
    rev=a.revision
    named,old=source(rev)
    members={n:named[C['PREFIX']+n] for n in C['CONTROL_NAMES']}
    review=dict(revision=rev,members=members,catalog=C['EXPECTED_CATALOG'],sources=old['source_manifest'],
        tests=old['tests'],commands=old['argv'],old_unit=old['unit'],new_unit=C['unit']('worker'),previous_failure=F['REFS'],
        service_ram=C['SERVICE_RAM'],trace_mount=T['TMPFS'],trace_bytes=640,worker_started=False,**C['POLICY'])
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
    binding=dict(schema='foundation-e230-stock-worker-binding-v3',members=members,catalog=C['EXPECTED_CATALOG'],
        evidence=original['evidence'],source_files=named,operator_revision=rev,published_tip=tip,policy=C['POLICY'],
        original=dict(binding=b,seal=s),prerequisites=req,trace_tmpfs=T['TMPFS'],test_only=True)
    I['mkdir'](stage)
    save=lambda name,body:I['save'](stage/name,body,0o400,0)
    items=[]
    for name in sorted(set(members)|{'binding.json'}):
        body=binding if name=='binding.json' else git('show',rev+':'+C['PREFIX']+name)
        row=save(name,body)
        items.append(dict(name=name,source=row['path'],sha256=row['sha256'],mode=0o444))
    plan=save('deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',
                                         destination=str(C['CONTROL']),members=items))
    I['mkdir'](C['ROOT'],mode=0o755)
    subprocess.run([sealer,plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',C['SEALER_HASH']],check=True)
    deployed=runpy.run_path(str(C['CONTROL']/'admit.py'))
    accepted,r,z=deployed['C']['envelope'](C['CONTROL'],I,live=False)
    assert binding==accepted and I['read'](z)['plan_sha256']==plan['sha256']
    assert deployed['properties']()==actor['properties']()
    print(json.dumps(save('prepared.json',dict(review=review,binding=r,plan=plan,seal=z,admission_issued=False))))


if __name__=='__main__':main()
