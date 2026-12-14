"""Render and check both additive stock-parent routes entirely in memory. Seal only on explicit action."""
from pathlib import Path
import argparse
import json
import os
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
PRIOR=HERE.with_name('epoch230_99695961_stock_parent_v1062')
V3=HERE.with_name('epoch230_99695961_stock_parent_after_v3')
Q=runpy.run_path(str(V3/'prepare.py'))
D=runpy.run_path(str(HERE/'derive.py'))
P,B=D['P'],D['B']
H=Q['H']
git,encode,digest,I=(Q[k] for k in ('git','encode','digest','I'))
MODES={'pair':B['SERIES'],'readback':B['READ']}


def successor(series,prior):
    oldC,rev,files,existing,old=prior
    assert H['digest'](files)==B['OLD_SOURCE']
    new=D['variant'](Q,existing,series)
    name=HERE/'contract.py'
    C={'__file__':str(name),'__name__':'<source review>'}
    exec(compile(new['contract.py'],str(name),'exec'),C)
    template=HERE.with_name('epoch212_91677935_parent')/'recipe-template.json'
    cat=C['catalogue'](template.read_bytes(),json.loads(new['parent-sources.json']),new['epoch-hashes.txt'])
    assert C['ROLES']==(('compiler','readback') if series==B['SERIES'] else ('readback',))
    assert C['IMAGE']==oldC['IMAGE'] and C['ACCEPTANCE']==oldC['ACCEPTANCE']
    assert cat==old|dict(units=old['units']|{r:C['unit'](r) for r in C['ROLES']})
    assert C['probes'](cat)==oldC['probes'](old)
    assert H['digest'](cat)==C['EXPECTED']==B['CATALOG'][series]
    new['catalog.json']=encode(cat)
    return C,rev,dict(files),new,cat


def metadata(series):
    C,rev,files,kit,cat=successor(series,Q['metadata']())
    paths=[P['PLACEMENT'],P['PEER']]+[HERE/n for n in ('prepare.py','derive.py','bridge.py',
           'phase227.py','pricing.py','test_phase.py','test_parent.py','README.md')]
    for p in paths:
        name=str(p.relative_to(HERE.parents[2]))
        raw=git('show',rev+':'+name)
        assert raw==p.read_bytes() and name not in files
        if p.name in ('phase227.py','bridge.py'):assert raw==kit[p.name]
        files[name]=digest(raw)
    return C,rev,files,kit,cat


def main():
    args=argparse.ArgumentParser()
    args.add_argument('action',choices=('review','seal'))
    args.add_argument('mode',choices=MODES)
    args.add_argument('--revision',required=True)
    args.add_argument('--compiler',help='Required only to seal readback after the original V3 compiler')
    args.add_argument('--stage',type=Path)
    a=args.parse_args()
    series=MODES[a.mode]
    C,rev,files,kit,cat=metadata(series)
    assert a.revision==rev
    members={n:digest(data) for n,data in kit.items()}
    summary=dict(operator=rev,operator_sources=files,private_source=C['BUILD'],catalog=C['EXPECTED'],
        members=members,scope=cat['source'],tests=cat['tests'],probes=C['probes'](cat),vectors=cat['argv'],
        limits=cat['limits'],old_catalog=H['NEW_CATALOG'],old_clone=C['pin'](H['CLONE'],B['CLONE_SHA']),
        worker=str(H['ACCEPTANCE']),worker_role=H['WORKER_ROLE'],issuable_roles=list(C['ROLES']),
        mode=a.mode,series=series,actor_started=False,**C['POLICY'])
    if a.action=='review':
        assert a.stage is None and a.compiler is None
        print(json.dumps(summary,sort_keys=True))
        return
    assert os.getuid()==os.geteuid()==0 and bool(a.compiler)==(a.mode=='readback')
    stage=a.stage
    assert stage and stage.is_absolute() and stage.parent==C['AUDIT'] and not os.path.lexists(stage)
    assert not os.path.lexists(C['ROOT']) and not git('status','--porcelain')
    tip=C['publication_check'](rev,files)
    assert C['checkout'](json.loads(kit['parent-sources.json']),cat)
    lineage=H['lineage'](I,C)
    actor=runpy.run_path(str(H['WORKER']/'controls/admit.py'))
    active=actor['C']
    assert active['envelope'](active['CONTROL'],I,live=False)==H['worker_controls'](I,C)
    actor['P']['ROLE']['static'](I,actor['P'])
    cache=runpy.run_path(str(PRIOR/'cache.py'))
    donor=cache['metadata'](I['read'])
    assert donor==H['prior_controls'](I,C)[0]['donor']
    assert I['ref'](C['SEALER'])==C['pin'](C['SEALER'],C['SEALER_HASH'])
    previous=B['previous'](I,C,C['pin'](B['OLD_ACCEPTED'],a.compiler) if a.compiler else None)
    binding=dict(schema='foundation-e230-stock-parent-after227-v4',series=series,previous_compiler=previous,
                 operator_revision=rev,source_files=files,catalog=C['EXPECTED'],members=members,
                 policy=C['POLICY'],published_tip=tip,donor=donor,donor_custody=C['OLD_CUSTODY'],
                 worker_binding=C['WORKER_BINDING'],worker_seal=C['WORKER_SEAL'],lineage=lineage)
    kit['binding.json']=encode(binding)
    I['mkdir'](stage)
    save=lambda name,x:I['save'](stage/name,x,0o400,0)
    items=[]
    for name,data in sorted(kit.items()):
        f=save(name,data)
        items.append(dict(name=name,source=f['path'],sha256=f['sha256'],mode=0o555 if name=='parent-link.py' else 0o444))
    plan=save('deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',
        destination=str(C['CONTROL']),members=items))
    I['mkdir'](C['ROOT'],mode=0o755)
    subprocess.run([C['SEALER'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',C['SEALER_HASH']],check=True)
    actual,ref,seal=C['envelope'](I)
    assert actual==binding and I['read'](seal)['plan_sha256']==plan['sha256']
    deployed=runpy.run_path(str(C['CONTROL']/'admit.py'))
    assert deployed['ROLES']==C['ROLES'] and deployed['C']['IMAGE']==C['IMAGE']
    assert deployed['P']['POST']['SWITCH']==deployed['P']['TRANSITION']
    print(json.dumps(save('prepared.json',dict(summary=summary,binding=ref,seal=seal,plan=plan,**C['POLICY']))))


if __name__=='__main__':main()
