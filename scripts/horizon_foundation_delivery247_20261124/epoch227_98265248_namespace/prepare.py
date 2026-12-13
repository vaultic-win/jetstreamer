"""Stage the E227 retained namespace only after both genuine native build exits."""
import argparse
import json
import os
from pathlib import Path
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
S=runpy.run_path(str(HERE/'selection.py'))
C=S['C']
KIT=C['KIT']
ref=C['ref']


def put(path,raw):
    with path.open('xb') as stream:
        os.fchmod(stream.fileno(),0o400)
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return ref(path)


def write(path,value):
    return put(path,(json.dumps(value,sort_keys=True,indent=2)+'\n').encode())


def make(revision,stage,parent,worker,seal):
    assert __debug__ and os.geteuid()==0 and HERE.relative_to(REPO)==S['SOURCE_PATH']
    assert stage.is_absolute() and stage.resolve()==stage and not os.path.lexists(stage)
    assert not stage.is_relative_to(REPO) and not stage.is_relative_to(C['BASE'])
    for p in (KIT,C['ROOT'],C['RUN'],C['EOF']):
        assert not os.path.lexists(p)
    q=S['root_gate']()
    hist=runpy.run_path(str(C['CONTROL']/'history.py'))
    hist['checkout'](REPO,revision)
    tip=q['origin']()
    sources=S['published'](revision,tip,q,HERE)
    assert q['git']('show',revision+':'+str(S['SOURCE_PATH']/'prepare.py'))==Path(__file__).read_bytes()
    pr=C['pin'](C['PARENT']/'verified-drain.json',parent)
    wr=C['pin'](C['WORKER']/'accepted-build.json',worker)
    d,w,cap,seals=S['parent_inputs'](pr,wr,q)
    staging=dict(schema='foundation-227-98265248-namespace-controls-v1',revision=revision,
        namespace_source_files=sources,compiler_seals=seals,parent_verified_drain=pr,
        worker_acceptance=wr,worker_ledger=w['source_manifest'],worker_bytes=Path(w['artifact']['path']).stat().st_size,
        runner=C['pin'](KIT/'fixture.py',ref(HERE/'fixture.py')['sha256']),native_release=C['NATIVE'],
        fit_helper=C['FIT'],held_input_donor=C['PREVIOUS_SCOPE'],qualified_after=None,
        publication_authorized=False,replay_admitted=False)
    scope=C['scope_document'](staging,d,cap,C['held_rows']())
    C['scope_fields'](scope,staging,d,cap)
    stage.mkdir(mode=0o700)
    staged={n:put(stage/n,(HERE/n).read_bytes()) for n in sorted(S['RUNTIME_NAMES'])}
    staged['source.json']=write(stage/'source.json',staging)
    staged['prospective-inputs.json']=write(stage/'prospective-inputs.json',scope)
    members=[dict(name=n,source=p['path'],sha256=p['sha256'],mode=0o444) for n,p in staged.items()]
    for n,row in [('node',d['parent']),('worker',d['worker'])]:
        members.append(dict(name=n,source=row['path'],sha256=row['sha256'],mode=0o555))
    plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),members=members)
    prf=write(stage/'deployment-plan.json',plan)
    receipt=q['seal'](plan,prf) if seal else None
    return write(stage/'prepared.json',dict(plan=prf,seal=receipt,source=C['pin'](KIT/'source.json',staged['source.json']['sha256']),
                  worker_acceptance=wr,parent_drain=pr,replay_admitted=False,fixture_started=False,publication_authorized=False))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('revision');p.add_argument('stage',type=Path)
    p.add_argument('--parent',required=True);p.add_argument('--worker',required=True)
    p.add_argument('--seal',action='store_true')
    print(json.dumps(make(**vars(p.parse_args()))))
