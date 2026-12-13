"""Review the corrected E264 pair and prepare static kits after the original triple drains."""
from pathlib import Path
import argparse
import json
import os
import re
import runpy

HERE=Path(__file__).resolve().parent
K=runpy.run_path(str(HERE/'compiler_plan.py'))
O=runpy.run_path(str(K['ORIGINAL']/'operators.py'))
GATE=HERE.with_name('epoch264_114156709_membership_v2')
C=K['C']
git,blobs=O['git'],O['blobs']
sha,encode,pin=K['sha'],K['encode'],K['pin']
BASE,TREE,ROLES=K['AUDIT'],K['TREE'],K['ROLES']
PRIOR=pin(K['PLAN'],'87693284b7e4fbcf57bdf61c7ef0f03b025af0891eed55acb78edaae78e3905e')
REVISIONS=('26575f05128e3ef4df687677256a372072ca12c0','9b8cb171edcbdacb66ece9ee041805ba7198d6fd','9d98a12c8c8f265944308b18154538ae3c030e5b')
ROOTS=('tools/horizon257-source-profile','tools/singleton211-launch','jetstreamer-r2/src',
    'jetstreamer-horizon-observe/src','scripts/horizon_foundation_delivery247_20261124',
    'tools/horizon266-overlap-compare','jetstreamer-node/src/epoch227_checkpoint')
CORRECTED={K['N']+'.rs':'5370e8c3b325047e4962029f8a1f5903775ad4d211457060d50cefcb223a807d',
           K['N']+'/focused.rs':'febd39c823fc077d37090d6bf88b08e8a21a4a919e92d93cb9cd1309634a2483',
           K['ACTOR']:'4e1baa7c910abebea31a758caa90d1d82ce62089edc88218aceeb254fcabe2dd'}


def inputs(revision):
    return set(git('ls-tree','-r','--name-only',revision,'--',*ROOTS).decode().splitlines())


def delta(left,right):
    return {name:status for status,name in (row.split('\t') for row in
        git('diff','--name-status','--no-renames',left,right).decode().splitlines())}


def source(base,private,restored,tip,package=GATE):
    assert (base,private,restored)==REVISIONS
    for rev in (base,private,restored,tip):
        assert re.fullmatch('[a-f0-9]{40}',rev)
    assert git('show','-s','--format=%P',private).decode().strip()==base
    assert git('show','-s','--format=%P',restored).decode().strip()==private
    git('merge-base','--is-ancestor',K['RESTORED'],base)
    git('merge-base','--is-ancestor',restored,tip)
    bridge=runpy.run_path(str(package/'render.py'))
    actual,overlay=bridge['render']()
    assert overlay['schema']=='foundation-264-114156709-membership-source-overlay-v2'
    assert overlay['donor']==K['DONOR'] and overlay['restored_donor']==K['RESTORED']
    assert overlay['compiled'] is overlay['admission_issued'] is False
    assert overlay['original_collector_unchanged'] is True and overlay['corrected_registry']==199
    assert overlay['exact_counts']==dict(native=238,collector=381,fleet=75)
    assert overlay['source_counts']==dict(native=353,collector=159,fleet=723)
    assert set(overlay['changes'])==K['CHANGED']==CORRECTED.keys()
    names=overlay['paths']
    assert len(names)==len(actual)==18 and len(overlay['retained_aliases'])==17
    assert delta(base,private)==dict.fromkeys(names,'M')
    actor=K['ACTOR']
    assert delta(base,restored)=={names[actor]['compiled_copy']:'A'}
    assert blobs(tip,[actor])==blobs(K['DONOR'],[actor])=={actor:K['ORIGINAL_ACTOR']}
    assert blobs(base,[names[n]['compiled_copy'] for n in K['CHANGED']-{actor}])=={
        names[n]['compiled_copy']:CORRECTED[n] for n in K['CHANGED']-{actor}}
    assert blobs(private,names)=={n:sha(b.encode()) for n,b in actual.items()}
    assert blobs(private,K['CHANGED'])==CORRECTED
    public={item['compiled_copy']:item['compiled_sha256'] for item in names.values()}
    assert len(public)==18 and public==blobs(tip,public)
    assert blobs(tip,overlay['retained_aliases'])==overlay['retained_aliases']
    for path in ('render.py','roster_tests.rs.in','focused_tests.rs.in','actor_gate.py.in'):
        entry=str(package.relative_to(package.parents[2])/path)
        assert (package/path).read_bytes()==git('show',tip+':'+entry)
    return dict(overlay,base=base,private=private,restored=restored)


def checkout(private):
    assert git('rev-parse','HEAD',root=TREE).decode().strip()==private
    assert not git('status','--porcelain','--untracked-files=all',root=TREE)


def prior_fields(plan,old,prepared,read):
    assert plan['schema']=='foundation-264-114156709-controls-plan-v1'
    assert plan['base']==old['base'] and plan['source_revision']==old['private'] and plan['restored']==old['restored']
    assert plan['source_overlay']==old['source_overlay'] and plan['profile']==old['profile']
    assert plan['native_release']==K['LEGACY_RELEASE']
    assert plan['replay_admitted'] is plan['publication_authorized'] is False
    refs=plan['control_drains']
    assert set(refs)==set(plan['accepted_controls'])==set(K['ALL'])
    assert refs['native']==dict(acceptance=K['NATIVE'],drain=K['DRAIN'])
    iids=set()
    for r,pair in refs.items():
        kit=K['K']['kit'](r)
        assert pair==dict(acceptance=plan['accepted_controls'][r],drain=pin(kit/'verified-drain.json',pair['drain']['sha256']))
        assert pair['acceptance']==pin(kit/'accepted-build.json',pair['acceptance']['sha256'])
        donor,drain=read(pair['acceptance']),read(pair['drain'])
        assert drain['physically_drained'] is donor['tests_passed'] is True
        assert drain['publication_authorized'] is donor['publication_authorized'] is False
        assert donor['invocation_id']==drain['invocation_id'] and donor['pid1_success']==drain['pid1_success']
        assert donor['launch']==drain['launch'] and donor['native_build']==drain['build']
        assert drain['unit']==prepared[r]['unit'] and donor['source_revision']==K['DONOR']
        assert donor['artifact']==plan['roster' if r=='native' else r]
        deps=donor['compiled_depfiles' if r=='collector' else 'per_depfile_source_hashes']
        assert deps==prepared[r]['compiled_depfiles'] and K['merge'](deps)==donor['source_hashes']
        assert len(donor['additional_exact_tests'])==K['COUNTS'][r][1]
        assert donor['invocation_id'] not in iids and donor['pid1_success']
        iids.add(donor['invocation_id'])
    return refs


def materialize(role,sealed,accepted,mapping,private,restored,overlay):
    descriptor=K['donor_files'](role,sealed)
    tests=K['tests'](role,overlay)
    expected=K['expected_maps'](role,sealed['compiled_depfiles'],mapping)
    bundle=K['build'](role,descriptor,private,mapping,tests)
    kit=K['kit'](role)
    deployment=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(kit),
        members=[dict(name=n,source=str(BASE/role/n),sha256=sha(b),mode=0o444) for n,b in bundle.items()])
    bundle['deployment-plan.json']=encode(deployment)
    row=dict(kit=str(kit),unit=K['unit'](role),worktree=str(TREE),source_revision=private,published_revision=restored,
        admission_release=K['RELEASE'],donor_acceptance=accepted,additional_tests=tests,
        maximum_seconds=240 if role=='fleet' else 180,cpus=[8,9,10,11],siblings=[72,73,74,75],
        memory_bytes=6<<30,evidence_bytes=128<<20,plan=pin(BASE/role/'deployment-plan.json',sha(bundle['deployment-plan.json'])),
        compiled_depfiles=expected)
    return row,bundle


def generate(base,private,restored,tip,original_ref):
    assert original_ref==PRIOR
    overlay=source(base,private,restored,tip)
    checkout(private)
    original,prior,sealed=K['prior']()
    history=prior_fields(C['bound'](original_ref),original,prior,C['bound'])
    assert blobs(tip,original['source_overlay']['retained'])==original['source_overlay']['retained']
    tracked=inputs(private)
    selected={r:tracked|json.loads(K['donor_files'](r,sealed[r])['sources.json'])['sources'].keys() for r in ROLES}
    mapping=blobs(private,set.union(*selected.values()))
    prepared,values={},{}
    for role in ROLES:
        row,bundle=materialize(role,sealed[role],history[role]['acceptance'],
            {n:mapping[n] for n in selected[role]},private,restored,overlay)
        prepared[role]=row
        values.update({role+'/'+n:b for n,b in bundle.items()})
    shared='libhorizon_singleton211_launch.d'
    assert prepared['native']['compiled_depfiles'][shared]==prepared['fleet']['compiled_depfiles'][shared]
    collector=K['merge'](prior['collector']['compiled_depfiles'])
    assert not K['CHANGED'].intersection(collector) and blobs(private,collector)==collector
    contract=dict(schema='foundation-264-114156709-membership-controls-contract-v3',base=base,private=private,
        restored=restored,tip=tip,source_overlay=overlay,history=history,profile=original['profile'],
        prior_plan=original_ref,prior_manifests=K['PINS'],compiler_started=False,publication_authorized=False)
    values['prepared-kits.json']=encode(prepared)
    values['contract.json']=encode(contract)
    return values,dict(aggregate_sha256=sha(encode({n:sha(b) for n,b in values.items()})),
        prepared=pin(BASE/'prepared-kits.json',sha(values['prepared-kits.json'])),
        contract=pin(BASE/'contract.json',sha(values['contract.json'])),
        roles={r:dict(source_inputs=len(K['merge'](row['compiled_depfiles'])),additional_tests=len(row['additional_tests']))
            for r,row in prepared.items()},compiler_started=False,publication_authorized=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('review','prepare'))
    for name in ('base','private','restored','prior-plan-sha'):
        p.add_argument('--'+name,required=True)
    p.add_argument('--aggregate-sha')
    a=p.parse_args()
    assert __debug__ and os.geteuid()==0
    tip=git('rev-parse','origin/account-updates').decode().strip()
    values,result=generate(a.base,a.private,a.restored,tip,pin(K['PLAN'],a.prior_plan_sha))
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
