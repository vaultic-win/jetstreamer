"""Review or materialize the epoch 253 native and fleet compiler kits from published source."""
from pathlib import Path
import argparse
import json
import os
import re
import runpy

HERE=Path(__file__).resolve().parent
K=runpy.run_path(str(HERE/'compiler_plan.py'))
O=runpy.run_path(str(K['ORIGINAL']/'operators.py'))
L=runpy.run_path(str(K['DONOR_DIR']/'operators.py'))
GATE=HERE.with_name('epoch253_staged_delivery_v3')
C,Q=K['C'],K['Q']
git,blobs=O['git'],O['blobs']
sha,encode,pin=K['sha'],K['encode'],K['pin']
BASE,TREE,ROLES=K['AUDIT'],K['TREE'],K['ROLES']
PRIOR=K['PLAN']
REVISIONS=('f02589a53a2e79c8c2256eb74829df27c1c53e2a','3059499cd61d3c9e7cfbf2a0d111b0f59496d714',
           'cb0683afdea385845ad10a6348c067f9ed79ddae')
SELECTORS=GATE/'selectors.json'


INCIDENT=Q['INCIDENT']['INCIDENT']
SEALED_INCIDENT=pin(K['V']/'horizon253-staged-incident-dec13-v1/incident.json',INCIDENT['sha256'])
INCIDENT_SEAL=pin(Path(SEALED_INCIDENT['path']).with_name('deployment-seal-receipt.json'),
    '0fc16e8a890c1cd5203b69f076a5f43145065fc7a274fe08f2b5dd5ff5281b89')
FAILED_KIT=K['V']/'horizon253-staged-controls-dec13-v2-native'
FAILED_LAUNCH=pin(FAILED_KIT/'launch.json','04d4d5f866d78ea22d6cc6ffe5a112f1b6079c7180bfff0c83533d5359c463e4')
FAILED_SEAL=pin(FAILED_KIT/'deployment-seal-receipt.json','3b21bf77e4ea07f1e5d324136d5c27cedcbe490a392070364fc27f39d8f17060')


FAILED=pin(BASE.parent/'253-staged-controls-dec13-v2/failed-native.json',
    '7c2d6c94102dee3a7a8f566e27ffe0791eaedff493ffce20d8fd5b1c3f95e8c8')


def history_fields(read):
    seal=read(INCIDENT_SEAL)
    assert seal['destination']==str(Path(SEALED_INCIDENT['path']).parent)
    assert seal['sealer_sha256']==K['SEALER_SHA']
    assert seal['plan_sha256']=='94e01d0a340d38c124f38880fba774f61c6aaf95c2926ae192354a2a04a1952b'
    assert seal['members']==[dict(source=INCIDENT['path'],name='incident.json',sha256=INCIDENT['sha256'],
                                  bytes=63134,mode='0400')]
    assert seal['publication_authorized'] is seal['replay_launch_authorized'] is False
    assert read(SEALED_INCIDENT)==read(INCIDENT)
    failed=read(FAILED_LAUNCH)
    assert failed['owner']['InvocationID']=='a866e429c29e432cb28ee28d571d1546'
    assert failed['admission']==pin(FAILED_KIT/'admission.json',
        'ff791e58cedbfba0f08f8e4aa9f68cde7f925bc73a0533f3741c6153ed4e3644')
    admission=read(failed['admission'])
    assert admission['unit']=='qa-foundation-253-staged-controls-dec13-v2-native.service'
    assert admission['roster_release']==K['RELEASE']
    incident=read(FAILED)
    assert incident['schema']=='foundation-253-staged-controls-failed-native-v2'
    assert incident['launch']==FAILED_LAUNCH and incident['admission']==failed['admission']
    assert incident['iid']==failed['owner']['InvocationID'] and incident['unit']==admission['unit']
    assert incident['test']=='native262::foundation_roster::publication253_staged_v2::tests::retained_history_matches_actual_sealed_metadata'
    assert incident['reason']=='sealed namespace' and incident['boot_id']==Q['INCIDENT']['BOOT']
    assert incident['physically_drained'] is True
    assert incident['accepted'] is incident['fleet_started'] is incident['delivery_started'] is incident['publication_authorized'] is False
    m=incident['manager']
    assert m['InvocationID']==incident['iid'] and m['ExecMainStatus']=='1' and m['Result']=='exit-code'
    assert m['ControlGroup']==m['Job']=='' and m['MainPID']==m['ControlPID']=='0'
    old=read(FAILED_SEAL)
    assert old['destination']==str(FAILED_KIT) and old['sealer_sha256']==K['SEALER_SHA']
    assert K['kit']('native')!=FAILED_KIT
    return dict(original=INCIDENT,copy=SEALED_INCIDENT,seal=INCIDENT_SEAL,prior_launch=FAILED_LAUNCH,
        prior_seal=FAILED_SEAL,prior_failure=FAILED,prior_compiler_success_claimed=False)


def source(base,private,restored,tip):
    assert (base,private,restored)==REVISIONS
    assert re.fullmatch('[0-9a-f]{40}',tip)
    assert git('show','-s','--format=%P',private).decode().strip()==base
    assert git('show','-s','--format=%P',restored).decode().strip()==private
    for name in ('render.py','donor-overlay.json','publication253_staged_v3.rs','selectors.json','qualification-contract.json'):
        item=GATE/name
        path=str(item.relative_to(HERE.parents[2]))
        assert git('show',base+':'+path)==item.read_bytes()==git('show',tip+':'+path)
    bridge=runpy.run_path(str(GATE/'render.py'))
    overlay=bridge['source'](base,private,restored,tip)
    assert overlay['schema']=='foundation-253-staged-delivery-source-overlay-v3'
    assert overlay['donor']==K['DONOR'] and overlay['donor_plan']==PRIOR
    assert overlay['original_collector_unchanged'] is True
    assert overlay['compiled'] is overlay['admission_issued'] is False
    assert overlay['changed']==[K['MODULE']] and overlay['added']==[K['LEAF']]
    assert len(overlay['paths'])==19 and len(overlay['retained_aliases'])==18
    assert overlay['paths'][K['MODULE']]['compiled_copy']==K['ALIAS']
    assert overlay['paths'][K['LEAF']]['compiled_copy']==K['LEAF']
    assert L['delta'](base,private)==dict.fromkeys(overlay['paths'],'M')|{K['LEAF']:'A'}
    assert L['delta'](base,restored)=={K['LEAF']:'A',K['ALIAS']:'A'}
    wanted=json.loads((GATE/'qualification-contract.json').read_bytes())
    assert wanted['additional_exact_tests']==overlay['selectors']==json.loads(SELECTORS.read_bytes())
    assert wanted['donor_private']==K['DONOR'] and wanted['namespace']+'-'==K['PREFIX']
    assert wanted['registry_selectors']==217 and wanted['collector_sha256']==K['LINKS']['collector']['sha256']
    for r in ROLES:
        assert wanted['donor_'+r]==K['LINKS'][r]
        assert (wanted['compiled_inputs'][r],wanted['exact_tests'][r])==K['COUNTS'][r]
    # Neither the failed generation's sources nor the historical E264 aliases can move.
    for n in (K['LEAF'].replace('_v3.rs','_v2.rs'),K['ALIAS'].replace('_v3.rs','_v2.rs')):
        assert git('show',tip+':'+n)==git('show','589daffa050e02b71d752899a50e6a3a7175b340:'+n)
    return overlay


def checkout(private):
    assert git('rev-parse','HEAD',root=TREE).decode().strip()==private
    assert not git('status','--porcelain','--untracked-files=all',root=TREE)


def prior_fields(plan,old,prepared,read):
    links=K['LINKS']
    assert Q['plan_fields'](plan,links)==old['source_overlay']
    donor=read(Q['PRIOR'])
    assert Q['prior_fields'](donor,plan)
    assert old['history']==donor['control_drains']
    assert Q['candidate'](links,read)['roster']==plan['roster']
    refs=plan['control_drains']
    invocations=set()
    for role,pair in refs.items():
        record,drain=read(pair['acceptance']),read(pair['drain'])
        launch=read(record['launch'])
        admission=read(launch['admission'])
        assert drain['physically_drained'] is record['tests_passed'] is True
        assert drain['publication_authorized'] is record['publication_authorized'] is False
        assert record['invocation_id']==drain['invocation_id']==launch['owner']['InvocationID']
        assert record['pid1_success']==drain['pid1_success'] and drain['pid1_success']
        assert record['launch']==drain['launch'] and record['native_build']==drain['build']
        assert drain['unit']==admission['unit']=='qa-foundation-'+Q['KITS'][role].name.removeprefix('horizon')+'.service'
        assert record['artifact']==plan['roster' if role=='native' else role]
        assert record['source_revision']==(Q['DONOR'] if role=='collector' else K['DONOR'])
        deps=record['compiled_depfiles' if role=='collector' else 'per_depfile_source_hashes']
        assert K['merge'](deps)==record['source_hashes']
        if role in ROLES:
            assert deps==prepared[role]['compiled_depfiles'] and admission['roster_release']==K['L']['RELEASE']
        assert (len(record['source_hashes']),len(record['additional_exact_tests']))==Q['COUNTS'][role]
        assert record['invocation_id'] not in invocations
        invocations.add(record['invocation_id'])
    return refs


def public_inputs(contract,prior,maps,read):
    assert set(maps)==set(K['ALL'])
    history=prior['control_drains']
    records={r:read(pair['acceptance']) for r,pair in history.items()}
    old=Q['prior_fields'](read(Q['PRIOR']),prior)
    published=Q['published'](Q['plan_fields'](prior,K['LINKS']),records,old)
    assert len(published)==967 and K['LEAF'] not in published and K['ALIAS'] not in published
    assert maps['collector']==records['collector']['source_hashes']
    overlay=contract['source_overlay']
    previous=prior['source_overlay']['paths']
    assert overlay['retained_aliases']=={v['compiled_copy']:v['compiled_sha256'] for v in previous.values()}
    private=K['merge'](maps)
    assert len(private)==899
    for path,digest in private.items():
        row=overlay['paths'].get(path)
        if row:
            assert row['compiled_sha256']==digest
            path=row['compiled_copy']
        assert published.setdefault(path,digest)==digest
    assert len(published)==969
    assert published[K['ALIAS']]==private[K['MODULE']] and published[K['LEAF']]==private[K['LEAF']]
    return private,published


def current_paths(contract,prior,maps,tip,read):
    """A later tip may add files. No reviewed original or alias may change."""
    git('merge-base','--is-ancestor',contract['tip'],tip)
    checked=source(contract['base'],contract['private'],contract['restored'],tip)
    assert checked==contract['source_overlay']|dict(checked_tip=tip)
    private,public=public_inputs(contract,prior,maps,read)
    assert blobs(contract['private'],private)==private
    assert blobs(tip,public)==public
    return len(private),len(public)


def materialize(role,sealed,accepted,mapping,private,restored,overlay):
    descriptor=K['donor_files'](role,sealed)
    tests=K['tests'](role,overlay)
    expected=K['expected_maps'](role,sealed['compiled_depfiles'],mapping)
    bundle=K['build'](role,descriptor,private,mapping,tests,expected)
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
    incident=history_fields(C['bound'])
    original,prior,sealed=K['prior']()
    history=prior_fields(C['bound'](original_ref),original,prior,C['bound'])
    tracked=L['inputs'](private)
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
    collector=C['bound'](history['collector']['acceptance'])['source_hashes']
    assert not {K['MODULE'],K['LEAF']} & collector.keys() and blobs(private,collector)==collector
    contract=dict(schema='foundation-253-staged-controls-contract-v3',base=base,private=private,
        restored=restored,tip=tip,source_overlay=overlay,history=history,incident=incident,parent_seal=K['PARENT_SEAL'],
        prior_plan=original_ref,prior_manifests=K['PINS'],compiler_started=False,publication_authorized=False)
    maps={r:K['merge'](prepared[r]['compiled_depfiles']) for r in ROLES}
    canonical,public=public_inputs(contract,C['bound'](original_ref),maps|dict(collector=collector),C['bound'])
    assert blobs(private,canonical)==canonical and blobs(tip,public)==public
    values['prepared-kits.json']=encode(prepared)
    values['contract.json']=encode(contract)
    return values,dict(aggregate_sha256=sha(encode({n:sha(b) for n,b in values.items()})),
        prepared=pin(BASE/'prepared-kits.json',sha(values['prepared-kits.json'])),
        contract=pin(BASE/'contract.json',sha(values['contract.json'])),
        roles={r:dict(source_inputs=len(K['merge'](row['compiled_depfiles'])),additional_tests=len(row['additional_tests']))
            for r,row in prepared.items()},compiler_started=False,publication_authorized=False)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('review','prepare'))
    for name in ('base','private','restored','prior-plan-sha'):
        p.add_argument('--'+name,required=True)
    p.add_argument('--aggregate-sha')
    a=p.parse_args(argv)
    assert __debug__ and os.geteuid()==0
    tip=git('rev-parse','origin/account-updates').decode().strip()
    prior=pin(K['PLAN']['path'],a.prior_plan_sha)
    assert prior==PRIOR
    values,result=generate(a.base,a.private,a.restored,tip,prior)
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
