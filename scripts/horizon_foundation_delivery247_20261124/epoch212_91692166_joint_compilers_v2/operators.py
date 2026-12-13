"""Reproduce the complete E212 compiler input set before any admission or staging."""
import argparse
import json
import os
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
K=runpy.run_path(str(HERE/'compiler_plan.py'))
S,P,B,Q,C=(K[n] for n in ('S','P','B','Q','C'))
BASE,TREE,ROLES=K['AUDIT'],K['TREE'],K['ROLES']
STAGED=K['STAGED']
pin,sha,encode=K['pin'],K['sha'],K['encode']
git,blobs=P['git'],P['blobs']
PRODUCTION=K['PRODUCTION']
METADATA=runpy.run_path(str(PRODUCTION/'prepare_deployment.py'))['EXPECTED_METADATA']
REVISIONS=('c2afeb100fc24ff89c89975760e6475a85f0b426',S['PRIVATE'],S['RESTORED'])
READER=runpy.run_path(str(K['CONTROL']/'metadata.py'))


def source(base,private,restored,tip):
    assert (base,private,restored)==REVISIONS
    for rev in (*REVISIONS,tip):
        S['hex_id'](rev,40)
    assert git('show','-s','--format=%P',private).decode().strip()==base
    assert git('show','-s','--format=%P',restored).decode().strip()==private
    git('merge-base','--is-ancestor',K['PARENT'],base)
    git('merge-base','--is-ancestor',restored,tip)
    assert not P['L']['delta'](base,restored)
    renderer=runpy.run_path(str(PRODUCTION/'render.py'))
    files,overlay=renderer['render']()
    assert json.loads((PRODUCTION/'overlay.json').read_bytes())==overlay
    assert overlay['schema']=='foundation-212-91692166-production-overlay-v2'
    assert overlay['compiled'] is overlay['admission_issued'] is False
    assert overlay['donor']==S['DONOR'] and overlay['restored_donor']==S['RESTORED_DONOR']
    assert set(overlay['changed'])==K['CHANGED'] and len(overlay['retained_aliases'])==22
    assert json.loads((PRODUCTION/'basis.json').read_bytes())['metadata_pins']==METADATA
    policy=json.loads((PRODUCTION/'source-policy.json').read_bytes())
    assert policy['paths']==overlay['paths'] and len(policy['retained'])==989
    canonical={n:row['compiled_sha256'] for n,row in overlay['paths'].items()}
    aliases={row['compiled_copy']:row['compiled_sha256'] for row in overlay['paths'].values()}
    altered={n for n,row in overlay['paths'].items() if n!=row['compiled_copy']}
    assert len(aliases)==24 and len(altered)==18
    assert P['L']['delta'](base,private)==dict.fromkeys(altered,'M')
    assert {n:sha(v.encode()) for n,v in files.items()}==canonical==blobs(private,canonical)
    visible=K['merge']({'aliases':aliases,'historical':policy['retained']})
    for rev in (base,restored,tip):
        assert blobs(rev,visible)==visible
    assert blobs(base,altered)==blobs(tip,altered)
    assert blobs(private,[S['ACTOR']])=={S['ACTOR']:S['ACTOR_SHA']}
    static={path.relative_to(REPO).as_posix():sha(path.read_bytes()) for path in (
        *[K['GATE']/name for name in ('dispatch.py','render.py','route.rs.in','route-test.rs.in','selectors.json')],
        *[PRODUCTION/name for name in ('render.py','selectors.json','overlay.json','basis.json',
          'source-policy.json','lineage.rs','verify_private.py','verified_prefix.rs','source_policy.py',
          'retry.py','generation.py','asset_loader.py.in','disk_startup.py','worker_exec_probe.py',
          'account_controller_v1.py','account_controller.py','prepare_deployment.py')])}
    assert static==blobs(private,static)==blobs(tip,static)
    assert static[K['D']+'account_controller.py']==K['PROJECTOR']
    assert git('rev-parse','HEAD',root=TREE).decode().strip()==private
    assert not git('status','--porcelain','--untracked-files=all',root=TREE)
    for role in ROLES:
        selectors=K['selectors'](role,overlay['selectors'][role])
        assert len(selectors)+K['OLD_COUNTS'][role][1]==K['COUNTS'][role][1]
        assert sum(t['ignored'] for t in selectors)==(2 if role=='collector' else 1)
    return overlay,policy['retained']


def recipes():
    """Read the sealed donor manifest and actor only after exact V1 plan validation."""
    read=READER['bound']
    prior=read(S['PRIOR_REF'])['scope_bindings']
    rows=read(prior['prepared'])
    sealed=read(prior['sealed'])
    policy=read(prior['source_policy'])
    assert S['digest'](S['static_rows'](rows))==policy['static_rows_sha256']
    assert prior['roster_release']==S['PRIOR_RELEASE']
    files,d,maps={},{},{}
    for role,row in rows.items():
        original=K['OLD']['S']
        refs=original['seal'](role,row,sealed[role],read)
        files[role]={}
        for name in ('build.py','sources.json'):
            path=Path(refs[name]['path'])
            before=path.lstat()
            assert path.parent==original['kit'](role) and path.resolve(strict=True)==path
            assert before.st_uid==before.st_gid==0 and before.st_nlink==1
            assert before.st_mode&0o7777==0o444 and before.st_size<=16<<20
            raw=path.read_bytes()
            assert READER['fingerprint'](before)==READER['fingerprint'](path.lstat())
            assert sha(raw)==refs[name]['sha256']
            files[role][name]=raw
        d[role]=row['compiled_depfiles']
        maps[role]=K['merge'](d[role])
        assert len(maps[role])==K['OLD_COUNTS'][role][0]
        assert row['worktree']==str(K['OLD']['TREE']) and row['source_revision']==S['DONOR']
    assert set(files)==set(ROLES)
    return files,d,maps,policy['published']


def selection(files,private):
    tracked=P['L']['inputs'](private)
    sources={role:json.loads(spec['sources.json'])[K['layout'](role)[0]] for role,spec in files.items()}
    current=blobs(private,tracked|set().union(*(set(x) for x in sources.values())))
    mappings={}
    for role,old in sources.items():
        assert {n for n,v in old.items() if v!=current[n]}==K['CHANGED']
        assert K['ADDITIONS'].isdisjoint(old) and K['ADDITIONS']<=tracked
        mappings[role]={n:current[n] for n in tracked|old.keys()}
    return mappings


def materialize(role,prior,files,revision,mapping,overlay):
    expected=K['expected_maps'](role,prior,mapping,overlay)
    tests=K['selectors'](role,overlay['selectors'][role])
    bundle=K['build'](role,files[role],revision,mapping,tests,expected)
    assert set(bundle)==K['FILES']
    folder=K['kit'](role)
    plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(folder),
        members=[dict(name=n,source=str(BASE/role/n),sha256=sha(b),mode=0o444) for n,b in bundle.items()])
    bundle['deployment-plan.json']=encode(plan)
    row=dict(kit=str(folder),unit=K['unit'](role),worktree=str(TREE),source_revision=revision,
        published_revision=REVISIONS[2],admission_release=K['RELEASE'],
        additional_tests=tests,maximum_seconds=240 if role=='fleet' else 180,
        cpus=[8,9,10,11],siblings=[72,73,74,75],memory_bytes=6<<30,evidence_bytes=128<<20,
        plan=pin(BASE/role/'deployment-plan.json',sha(bundle['deployment-plan.json'])),compiled_depfiles=expected)
    return row,bundle


def static(base,private,restored,tip):
    """Pure source/recipe model. No put, service, CLI admission, or uncompleted receipt access."""
    overlay,public=source(base,private,restored,tip)
    files,prior,old,retained=recipes()
    assert retained==public
    inputs=selection(files,private)
    values,rows={},{}
    for role in ROLES:
        rows[role],bundle=materialize(role,prior[role],files,private,inputs[role],overlay)
        values.update({role+'/'+name:data for name,data in bundle.items()})
    maps={role:K['merge'](row['compiled_depfiles']) for role,row in rows.items()}
    assert rows['native']['compiled_depfiles'][S['LIB']]==rows['fleet']['compiled_depfiles'][S['LIB']]
    compiled,published,aliases=K['public_inputs'](old,maps,overlay,retained)
    assert blobs(private,compiled)==compiled and blobs(restored,published)==blobs(tip,published)==published
    prior_recipes={r:{key:pin(K['OLD']['kit'](r)/name,sha(files[r][name])) for key,name in (
                  ('source','sources.json'),('actor','build.py'))} for r in ROLES}
    original=dict(acceptance=B['ORIGINAL']['collector'],drain=B['ORIGINAL']['collector_drain'])
    policy=dict(schema='foundation-212-91692166-joint-source-policy-v2',base=base,private=private,restored=restored,
        aliases=aliases,published=published,compiled_unique=len(compiled),static_rows_sha256=S['digest'](rows),
        worker_collector=original,prior_recipes=prior_recipes,admission_release=K['RELEASE'],
        staged=STAGED,metadata=METADATA,publication_authorized=False,admission_issued=False)
    values['source-policy.json']=encode(policy)
    return rows,values,policy,files


def material_controls(donor_ref,policy,files,reader):
    history,scope,donors=S['donors'](donor_ref,policy,reader)
    assert set(history)==set(scope['drains'])==set(donors)==set(files)==set(ROLES)
    assert scope['roster_release']==K['RELEASE']
    for role,donor in donors.items():
        assert history[role]['acceptance']==scope[role] and history[role]['drain']==scope['drains'][role]
        manifest=reader(policy['prior_recipes'][role]['source'])
        assert manifest==json.loads(files[role]['sources.json'])
        assert donor['source_hashes'].items()<=manifest[K['layout'](role)[0]].items()
    return history


def policy_reference(policy):
    return pin(BASE/'source-policy.json',S['digest'](policy))


def generate(base,private,restored,tip,donor_ref):
    rows,values,policy,files=static(base,private,restored,tip)
    ref=policy_reference(policy)
    assert ref['sha256']==S['POLICY_SHA'] and private==S['PRIVATE'] and restored==S['RESTORED']
    history=material_controls(donor_ref,policy,files,C['bound'])
    prepared={role:dict(row,donor_acceptance=history[role]['acceptance']) for role,row in rows.items()}
    assert S['static_rows'](prepared)==rows
    values['prepared-kits.json']=encode(prepared)
    plan=pin(BASE/'prepared-kits.json',sha(values['prepared-kits.json']))
    contract=dict(schema='foundation-212-91692166-joint-controls-contract-v2',base=base,private=private,
        restored=restored,tip=tip,history=history,source_policy=ref,donor_controls=donor_ref,prepared=plan,
        staged=STAGED,compiler_started=False,publication_authorized=False)
    values['contract.json']=encode(contract)
    return values,dict(aggregate_sha256=sha(encode({name:sha(b) for name,b in values.items()})),source_policy=ref,
        prepared=plan,contract=pin(BASE/'contract.json',sha(values['contract.json'])),
        roles={role:dict(source_inputs=len(K['merge'](r['compiled_depfiles'])),additional_tests=len(r['additional_tests']))
               for role,r in rows.items()},compiled_unique=policy['compiled_unique'],published_paths=len(policy['published']),
        compiler_started=False,publication_authorized=False)


def operators(tip):
    files={path.relative_to(REPO).as_posix():sha(path.read_bytes()) for path in [
        *[HERE/name for name in ('compiler_plan.py','operators.py','qualify.py','admit.py.in')],
        *[K['GATE']/name for name in ('dispatch.py','source_gate.py','transition_runner.py','account_controller.py','account_controller_v1.py')]]}
    for name in ('metadata.py','joint.py','recipe.json','admit.py'):
        path=K['CONTROL']/name
        files[path.relative_to(REPO).as_posix()]=sha(path.read_bytes())
    assert files==blobs(tip,files)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('review','prepare'))
    for name in ('base','private','restored','claim253','donor-controls-sha'):
        p.add_argument('--'+name,required=True)
    p.add_argument('--staged253',nargs=6,required=True)
    p.add_argument('--aggregate-sha')
    args=p.parse_args(argv)
    assert __debug__ and os.geteuid()==0
    assert K['PRIOR']['controls'](args.staged253,args.claim253)['staged']==STAGED
    donor=pin(S['DONOR_DIR']/'qualified-controls.json',args.donor_controls_sha)
    tip=git('rev-parse','origin/account-updates').decode().strip()
    operators(tip)
    values,result=generate(args.base,args.private,args.restored,tip,donor)
    assert git('rev-parse','origin/account-updates').decode().strip()==tip
    if args.mode=='prepare':
        assert args.aggregate_sha==result['aggregate_sha256'] and not os.path.lexists(BASE)
        BASE.mkdir(mode=0o700)
        for role in ROLES:
            (BASE/role).mkdir(mode=0o700)
        for name,data in values.items():
            P['O']['put'](BASE/name,data)
    print(json.dumps(result,sort_keys=True))


if __name__=='__main__':
    main()
