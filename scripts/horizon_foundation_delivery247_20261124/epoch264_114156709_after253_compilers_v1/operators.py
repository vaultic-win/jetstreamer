"""Reproduce the genuine staged E253 pair before preparing the E264 dispatch compiler kits."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy

HERE=Path(__file__).resolve().parent
K=runpy.run_path(str(HERE/'compiler_plan.py'))
G,B,S,Q,C=(K[k] for k in ('G','B','S','Q','C'))
O,L=G['O'],G['L']
git,blobs=O['git'],O['blobs']
pin,sha,encode=K['pin'],K['sha'],K['encode']
BASE,TREE,ROLES=K['AUDIT'],K['TREE'],K['ROLES']
REVISIONS=K['REVISIONS']
GATE=K['GATE']
PAIR=K['PAIR']
REPO=HERE.parents[2]


def source(base,private,restored,tip):
    assert (base,private,restored)==REVISIONS and re.fullmatch('[0-9a-f]{40}',tip)
    assert git('show','-s','--format=%P',private).decode().strip()==base
    assert git('show','-s','--format=%P',restored).decode().strip()==private
    for a,b in ((restored,K['ROOT_REVISION']),(K['ROOT_REVISION'],K['OWNER_FIX']),(K['OWNER_FIX'],tip)):
        git('merge-base','--is-ancestor',a,b)
    # The post-qualification owner fix is an operator-only change. No actor changes.
    for file in ('dispatch.py','render.py','source_gate.py','transition.py','qualification-contract.json',
                 'route.rs.in','route-test.rs.in','selectors.json'):
        item=GATE/file
        name=item.relative_to(REPO).as_posix()
        frozen=K['OWNER_FIX'] if file=='source_gate.py' else K['ROOT_REVISION']
        assert item.read_bytes()==git('show',frozen+':'+name)==git('show',tip+':'+name),name
    for name,data in K['helpers']().items():
        path=(K['BRIDGE']/name).relative_to(REPO).as_posix()
        assert data==git('show',K['OWNER_FIX']+':'+path)==git('show',tip+':'+path)
    bridge=runpy.run_path(str(GATE/'render.py'))
    overlay=bridge['source'](base,private,restored,tip)
    assert overlay['schema']=='foundation-264-after253-dispatch-source-overlay-v1'
    assert overlay['donor']==B['PRIVATE'] and overlay['restored_donor']==B['RESTORED']
    assert overlay['paths']==S['OVERLAY'] and len(overlay['paths'])==20
    assert overlay['changed']==[S['ROUTE']] and overlay['added']==[S['ACTOR']]
    assert overlay['compiled'] is overlay['admission_issued'] is False and overlay['collector_unchanged'] is True
    assert len(overlay['retained_aliases'])==19
    assert L['delta'](base,private)==dict.fromkeys(set(overlay['paths'])-{S['ACTOR'],B['LEAF']},'M')
    assert not L['delta'](base,restored)
    wanted=json.loads((GATE/'qualification-contract.json').read_bytes())
    assert wanted['schema']=='foundation-264-after253-dispatch-qualification-contract-v1'
    assert wanted['private_checkout']==str(TREE) and wanted['kit_prefix']==K['PREFIX']
    assert tuple(wanted[n] for n in ('base','private','restored'))==REVISIONS
    assert wanted['staged_private']==B['PRIVATE'] and wanted['staged_restored']==B['RESTORED']
    assert wanted['new_selectors']==overlay['selectors']
    assert wanted['exact_test_counts']==dict(native=258,fleet=75,registry=219)
    assert wanted['source_counts']==dict(native=355,fleet=725,collector=159,unique=900,published=973)
    assert wanted['compiler_envelope']==dict(cpus=[8,9,10,11],siblings=[72,73,74,75],
        maximum_seconds=dict(native=180,fleet=240),memory_bytes=6<<30,persistent_bytes=128<<20,private_tmpfs_bytes=1<<30)
    return overlay


def checkout(private):
    assert git('rev-parse','HEAD',root=TREE).decode().strip()==private
    assert not git('status','--porcelain','--untracked-files=all',root=TREE)


def reproduced_reader(values,read):
    # Reconstitute both immutable sources.json objects from the reviewed recipes.
    replicas={str(B['KITS'][r]/'sources.json'):values[r+'/sources.json'] for r in ROLES}
    def reader(ref):
        if ref['path'] not in replicas:
            return read(ref)
        data=replicas[ref['path']]
        assert ref==pin(ref['path'],sha(data))
        return json.loads(data)
    return reader


def staged(tip,read):
    proof=B['controls253'](PAIR,read,tip=tip)
    launch=B['delivery'](PAIR,read)
    assert launch['owner']['InvocationID']=='c3bb745e256642c9a1d7aa581ce7c88f'
    values,review=G['generate'](*G['REVISIONS'],K['STAGED_TIP'],G['PRIOR'])
    assert review['prepared']==B['PREPARED'] and review['contract']==K['CONTRACT']
    for k,ref in [('prepared-kits',B['PREPARED']),('contract',K['CONTRACT'])]:
        assert json.loads(values[k+'.json'])==read(ref)
    reader=reproduced_reader(values,read)
    sealed=read(B['SEALED'])
    for role in ROLES:
        row=sealed[role]
        assert row['plan']==pin(B['AUDIT']/role/'deployment-plan.json',sha(values[role+'/deployment-plan.json']))
        body=read(PAIR[role])
        S['fields'](role,body,read(B['ORIGINAL'][role]),'staged')
        S['chain'](role,PAIR[role],body,PAIR[role+'_drain'],S['STAGED'],reader)
        assert body['inputs']==pin(B['KITS'][role]/'sources.json',sha(values[role+'/sources.json']))
        assert read(body['admission'])['actor']==pin(B['KITS'][role]/'build.py',sha(values[role+'/build.py']))
        assert body['per_depfile_source_hashes']==row['compiled_depfiles']
    return values,proof,sealed


def public_inputs(maps,read):
    assert set(maps)==set(Q['ROLES'])
    records={k:read(B['ORIGINAL'][k]) for k in Q['ROLES']}
    assert maps['collector']==records['collector']['source_hashes'] and len(maps['collector'])==159
    old={k:read(PAIR[k]) for k in ROLES}
    before,retained=B['published'](read(B['ORIGINAL']['plan']),read(Q['PRIOR']),records,old)
    for role,row in old.items():
        expected=S['maps'](row['per_depfile_source_hashes'],'next')
        assert maps[role]==K['merge'](expected)
    compiled=K['merge'](maps)
    assert len(compiled)==900 and compiled.keys()-before.keys()=={S['ACTOR']}
    assert {k for k in before if before[k]!=compiled[k]}=={S['ROUTE']}
    public=S['published']({r:dict(source_hashes=maps[r]) for r in ROLES})
    assert len(public)==973 and retained.items()<=public.items()
    assert compiled[S['ORIGINAL']]==Q['VERIFY_ACTOR']['sha256']
    return compiled,public


def current_paths(contract,maps,tip,read):
    git('merge-base','--is-ancestor',contract['tip'],tip)
    assert source(*REVISIONS,tip)==dict(contract['source_overlay'],checked_tip=tip)
    private,public=public_inputs(maps,read)
    assert blobs(S['PRIVATE'],private)==private
    assert blobs(tip,public)==public
    return len(private),len(public)


def materialize(role,prior,donor,mapping,overlay):
    original={n:prior[role+'/'+n] for n in K['P']['FILES']}
    expected=K['expected_maps'](role,donor['compiled_depfiles'],mapping)
    tests=K['tests'](role,overlay)
    bundle=K['build'](role,original,mapping,tests,expected)
    assert set(bundle)==K['FILES']
    kit=K['kit'](role)
    plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(kit),
        members=[dict(name=n,source=str(BASE/role/n),sha256=sha(b),mode=0o444) for n,b in bundle.items()])
    bundle['deployment-plan.json']=encode(plan)
    row=dict(kit=str(kit),unit=K['unit'](role),worktree=str(TREE),source_revision=S['PRIVATE'],
        published_revision=S['RESTORED'],admission_release=PAIR['release'],donor_acceptance=PAIR[role],
        additional_tests=tests,maximum_seconds=240 if role=='fleet' else 180,
        cpus=[8,9,10,11],siblings=[72,73,74,75],memory_bytes=6<<30,evidence_bytes=128<<20,
        plan=pin(BASE/role/'deployment-plan.json',sha(bundle['deployment-plan.json'])),compiled_depfiles=expected)
    return row,bundle


def generate(base,private,restored,tip,staged_pair):
    assert staged_pair==PAIR
    overlay=source(base,private,restored,tip)
    checkout(private)
    read=C['bound']
    prior,proof,sealed=staged(tip,read)
    tracked=L['inputs'](private)
    selection={r:tracked|json.loads(prior[r+'/sources.json'])['sources'].keys() for r in ROLES}
    mapping=blobs(private,set.union(*selection.values()))
    values,prepared={},{}
    for role in ROLES:
        row,bundle=materialize(role,prior,sealed[role],{n:mapping[n] for n in selection[role]},overlay)
        prepared[role]=row
        values.update({role+'/'+n:data for n,data in bundle.items()})
    assert prepared['native']['compiled_depfiles'][B['LIB']]==prepared['fleet']['compiled_depfiles'][B['LIB']]
    maps={r:K['merge'](row['compiled_depfiles']) for r,row in prepared.items()}
    maps['collector']=read(B['ORIGINAL']['collector'])['source_hashes']
    compiled,public=public_inputs(maps,read)
    assert blobs(private,compiled)==compiled and blobs(tip,public)==public
    history={k:dict(acceptance=K['LINKS'][k],drain=K['LINKS'][k+'_drain']) for k in Q['ROLES']}
    contract=dict(schema='foundation-264-114156709-after253-controls-contract-v1',base=base,private=private,
        restored=restored,tip=tip,source_overlay=overlay,history=history,staged=PAIR,controls253=proof,
        original_plan=B['ORIGINAL']['plan'],prior_contract=K['CONTRACT'],prior_prepared=B['PREPARED'],
        prior_sealed=B['SEALED'],collector_unchanged=True,compiler_started=False,publication_authorized=False)
    values['prepared-kits.json']=encode(prepared)
    values['contract.json']=encode(contract)
    return values,dict(aggregate_sha256=sha(encode({n:sha(b) for n,b in values.items()})),
        prepared=pin(BASE/'prepared-kits.json',sha(values['prepared-kits.json'])),
        contract=pin(BASE/'contract.json',sha(values['contract.json'])),
        roles={r:dict(source_inputs=len(maps[r]),additional_tests=len(row['additional_tests']))
            for r,row in prepared.items()},compiled_unique=len(compiled),published_paths=len(public),
        compiler_started=False,publication_authorized=False)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('review','prepare'))
    for name in ('base','private','restored','claim253'):
        p.add_argument('--'+name,required=True)
    p.add_argument('--staged253',nargs=6,required=True)
    p.add_argument('--aggregate-sha')
    a=p.parse_args(argv)
    assert __debug__ and os.geteuid()==0
    staged_pair=K['controls'](a.staged253,a.claim253)['staged']
    tip=git('rev-parse','origin/account-updates').decode().strip()
    for name in ('operators.py','compiler_plan.py','qualify.py'):
        assert git('show',tip+':'+(HERE/name).relative_to(REPO).as_posix())==(HERE/name).read_bytes()
    values,result=generate(a.base,a.private,a.restored,tip,staged_pair)
    if a.mode=='prepare':
        assert a.aggregate_sha==result['aggregate_sha256'] and not os.path.lexists(BASE)
        BASE.mkdir(mode=0o700)
        for role in ROLES:
            (BASE/role).mkdir(mode=0o700)
        for name,data in values.items():
            O['put'](BASE/name,data)
    print(json.dumps(result,sort_keys=True))


if __name__=='__main__':
    main()
