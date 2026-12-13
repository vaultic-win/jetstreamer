"""Prepare the endpoint-specific worker stage from revision-bound Git objects."""
from pathlib import Path
import argparse,json,os,runpy,subprocess
HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE.parent/'history.py'))
Q=H['Q']
C=runpy.run_path(str(HERE/'contract.py'))


def rows():
    listing=H['git']('ls-tree','-rz',H['REV'],'--',*C['SCOPE']).decode().split('\0')[:-1]
    result=[]
    for line in listing:
        meta,name=line.split('\t',1)
        mode,kind,oid=meta.split()
        assert mode in ('100644','100755') and kind=='blob'
        raw=H['git']('cat-file','blob',oid)
        result.append(dict(file=name,git=oid,mode=mode,bytes=len(raw),sha256=H['sha'](raw)))
    assert len(result)==146 and any(r['file']=='historical-runtime/v1_6_25/Cargo.lock' for r in result)
    return result


def prepare(revision,stage,seal):
    assert __debug__ and os.geteuid()==0
    assert HERE==H['OP']/H['FOLDER']/'worker'
    kit=C['KIT'];control=kit/'controls'
    assert stage.is_absolute() and stage.resolve()==stage and not os.path.lexists(stage)
    assert not any(stage.is_relative_to(t) for t in (H['OP'],H['TREE'],kit))
    manifest=rows()
    checks,_=H['qualification'](Q['origin'](),revision,manifest)
    sources=H['stage_files']('worker',stage,control,checks['operator_sources'])
    plan=Q['ref'](sources['qualification-plan.json'])
    assert plan['sha256']==C['PLAN_SHA']
    worker=C['validate_plan'](json.loads(sources['qualification-plan.json'].read_bytes()))
    prior=json.loads(sources['prior-worker-plan.json'].read_bytes())
    runpy.run_path(str(HERE/'source_gate.py'))['donor_checks'](Q['bound'](H['WORKER']),prior)
    assert (prior['worker']['toolchain'],prior['worker']['solana'])==(worker['toolchain'],worker['solana'])
    stage.mkdir(mode=0o700)
    checked=C['write'](stage/'worker-sources.json',manifest)
    scope=dict(path=str(control/'worker-sources.json'),sha256=checked['sha256'],files=len(manifest),bytes=sum(r['bytes'] for r in manifest))
    m=dict(schema='foundation-227-98265248-worker-kit-v1',tree=str(H['TREE']),revision=H['REV'],
        operator_revision=revision,operators=checks['operator_sources'],prefix=checks['prefix'],source_manifest=scope,
        commands=C['vectors'](),toolchain=worker['toolchain'],solana=worker['solana'],
        candidate_budget=dict(cpus=sorted(C['CPUS']),siblings=sorted(i+64 for i in C['CPUS']),
            ram=C['RAM'],swap=0,tmpfs_within_ram=C['TMPFS'],persistent=C['DISK'],seconds=C['DURATION']),
        acceptances=Q['ACCEPTED'],native_release=Q['RELEASE'],qualified_controls=checks['qualified_controls'],
        current_availability_proven=False,compiler_started=False,replay_admitted=False,publication_authorized=False)
    C['write'](stage/'sources.json',m)
    sources.update({k:stage/k for k in ('sources.json','worker-sources.json')})
    members=[dict(name=n,source=str(src),sha256=Q['ref'](src)['sha256'],mode=0o444) for n,src in sorted(sources.items())]
    deployment=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(control),members=members)
    C['write'](stage/'deployment-plan.json',deployment)
    result=H['deploy'](deployment,stage,seal)
    if seal:
        subprocess.run(['/usr/bin/python3','-IB',str(control/'admit.py'),'check'],check=True)
    return dict(sealed=seal,deployment_plan=result,source_manifest=scope,compiler_started=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('revision')
    parser.add_argument('stage',type=Path)
    parser.add_argument('--seal',action='store_true')
    print(json.dumps(prepare(**vars(parser.parse_args()))))
