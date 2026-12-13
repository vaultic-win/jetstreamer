"""Prepare an operator-reviewed, metadata-only V4 seal. No producer operation here."""
import argparse
import json
import os
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
S=runpy.run_path(str(HERE/'selection.py'))
C,L,P=(S[k] for k in ('C','lineage','publication'))
KIT=C['KIT']
ref=C['ref']


def put(path,raw):
    with path.open('xb') as stream:
        os.fchmod(stream.fileno(),0o400)
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return ref(path)


def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()


def make(revision,activation):
    assert __debug__ and os.geteuid()==0 and HERE.relative_to(REPO)==P['NEW']
    for p in (KIT,C['HOST'],C['RUN'],C['EOF']):
        assert not os.path.lexists(p)
    S['alias']['check_original']()
    q=S['root_gate']()
    hist=runpy.run_path(str(C['CONTROL']/'history.py'))
    hist['checkout'](REPO,revision)
    tip=q['origin']()
    sources=P['published'](revision,tip,q,HERE)
    code=Path(__file__).read_bytes()
    for rev in (revision,tip):
        assert q['git']('show',rev+':'+str(P['NEW']/'prepare.py'))==code
    pr,wr=L['PARENT'],C['WORKER_ACCEPTANCE']
    d,w,cap,seals=S['parent_inputs'](pr,wr,q)
    failure=runpy.run_path(str(HERE/'failure.py'))['check'](C['bound'])
    release=C['bound'](activation['qualified'])['scope_bindings']['roster_release']
    assert release['path']==str(C['NATIVE_PATH'])
    staging=dict(schema='foundation-227-98265248-namespace-controls-v4',revision=revision,checkout=str(REPO),
        namespace_source_files=sources,compiler_seals=seals,parent_verified_drain=pr,
        worker_acceptance=wr,worker_ledger=w['source_manifest'],worker_bytes=Path(w['artifact']['path']).stat().st_size,
        runner=C['pin'](KIT/'fixture.py',ref(HERE/'fixture.py')['sha256']),native_release=release,controls_binding=activation,failed_v2=failure,failed_v3=runpy.run_path(str(HERE/'failure_v3.py'))['check'](C['bound']),
        fit_helper=C['FIT'],held_input_donor=C['PREVIOUS_SCOPE'],qualified_after=None,
        prior=L['prior'](C['bound']),guard_qualification=L['guard'](C['bound']),
        publication_authorized=False,replay_admitted=False)
    scope=C['scope_document'](staging,d,cap,C['held_rows']())
    C['scope_fields'](scope,staging,d,cap)
    assert L['preserved'](staging,scope,C['bound'])
    files=P['render']({path:(REPO/path).read_bytes() for path in P['sources']()})
    assert {n:P['digest'](v) for n,v in files.items()}==sources['deployed']
    files.update({'source.json':encode(staging),'prospective-inputs.json':encode(scope),
        'controls-binding.json':encode(dict(schema='foundation-227-v3-joint-controls-binding-v1',activation=activation,release=release))})
    return files,q


def summary(files):
    hashes={k:P['digest'](v) for k,v in files.items()}
    return dict(aggregate=P['digest'](encode(hashes)),members=hashes,
        source=C['pin'](KIT/'source.json',hashes['source.json']),prospective=C['pin'](KIT/'prospective-inputs.json',hashes['prospective-inputs.json']),
        parent_drain=L['PARENT'],worker_acceptance=C['WORKER_ACCEPTANCE'],guard_acceptance=json.loads(files['source.json'])['guard_qualification']['acceptance'],
        replay_admitted=False,fixture_started=False,publication_authorized=False)


def seal(q,stage,files,aggregate):
    manifest=summary(files)
    assert manifest['aggregate']==aggregate
    assert stage.is_absolute() and stage.resolve()==stage and not os.path.lexists(stage)
    assert not stage.is_relative_to(REPO) and not stage.is_relative_to(C['BASE'])
    assert stage.parent==L['H']['P'] and stage.name=='227-retained-98265248-namespace-after253-dec13-v4'
    stage.mkdir(mode=0o700)
    staged={n:put(stage/n,raw) for n,raw in sorted(files.items())}
    members=[dict(name=n,source=p['path'],sha256=p['sha256'],mode=0o444) for n,p in staged.items()]
    plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),members=members)
    prf=put(stage/'deployment-plan.json',encode(plan))
    receipt=q['seal'](plan,prf)
    assert q['sealed'](KIT)==receipt
    assert C['bound'](manifest['source'])==json.loads(files['source.json'])
    assert set(S['publication']['sources']())==set(P['sources']())
    return put(stage/'prepared.json',encode(dict(manifest,plan=prf,seal=receipt)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['review','seal'])
    p.add_argument('--revision',required=True)
    p.add_argument('--aggregate')
    p.add_argument('--stage',type=Path)
    for key in ('qualified','dispatch','handoff'):p.add_argument('--'+key,required=True)
    p.add_argument('--completion253')
    args=p.parse_args()
    assert (args.action=='seal')==bool(args.aggregate)==bool(args.stage)
    j=runpy.run_path(str(HERE/'joint.py'))
    activation=j['arguments'](args.qualified,args.dispatch,args.handoff,args.completion253)
    files,q=make(args.revision,activation)
    result=summary(files)
    if args.action=='seal':
        result['prepared']=seal(q,args.stage,files,args.aggregate)
    print(json.dumps(result,sort_keys=True))
