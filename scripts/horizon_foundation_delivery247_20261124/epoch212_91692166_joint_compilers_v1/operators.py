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
PRIOR_TIP='f44e292cc0673908ec8aa481c5780fe49b2d2060'
PRIOR_PREPARED='16e6845a5957ae506a9d8f52ee18d3eaf17a9a042430960b12006dde6e42910c'
PRIOR_CONTRACT='fbf1a9d4dbeef0638b074cc328a835aac0de037d440324649a3cfb812162ae67'
METADATA={"prospective-inputs.json":"9a9e8cadf205f6e81a28f179dd8de7ce55b00c610a3aaab342f631c2c1f9fc90","recorded-extent.json":"beda539061ad693f738e8af42ead78b645d86648b61b5c6a844d25fc0da6acbc","compiled-source.json":"e472bc403656b9c293db49aac77176961e2f40fb5d90089fff09f595ffff4557","profile.json":"4d09c3bbb8f2334102dcdcf4930365d0372f80d1b042707178f0740b949301f8","preflight.json":"58037abbb1d3b7261ab9ee843c27ff8221b4fec96ac763dde013467503d17d61"}
PRODUCTION=K['PRODUCTION']
REVISIONS=('3f318d4e10eac40161b37c24cf7cbe0d3bdeb61a', 'c96711c4c9c7372f0f43097ada11f3c6334fabb1', 'a55c2ee29b5f03c9b65cca917fd5e31aabe2d3cf')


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
    assert overlay['schema']=='foundation-212-91692166-production-overlay-v1'
    assert overlay['compiled'] is overlay['admission_issued'] is False
    assert overlay['donor']==S['AFTER253'] and overlay['restored_donor']==P['S']['RESTORED']
    assert set(overlay['changed'])==K['CHANGED'] and len(overlay['retained_aliases'])==20
    assert renderer['PINS']==METADATA
    policy=json.loads((PRODUCTION/'source-policy.json').read_bytes())
    assert policy['paths']==overlay['paths'] and len(policy['retained'])==973
    canonical={n:row['compiled_sha256'] for n,row in overlay['paths'].items()}
    aliases={row['compiled_copy']:row['compiled_sha256'] for row in overlay['paths'].values()}
    altered={n for n,row in overlay['paths'].items() if n!=row['compiled_copy']}
    assert len(aliases)==22 and len(altered)==18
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
          'native.rs.in','collector.rs.in','account_controller.py','prepare_deployment.py')])}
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
    """Reproduce prior descriptors at their own original source revision."""
    previous,review=P['generate'](*P['REVISIONS'],PRIOR_TIP,P['PAIR'])
    assert review['prepared']==pin(P['BASE']/'prepared-kits.json',PRIOR_PREPARED)
    assert review['contract']==pin(P['BASE']/'contract.json',PRIOR_CONTRACT)
    rows=json.loads(previous['prepared-kits.json'])
    files={role:{name:previous[role+'/'+name] for name in K['FILES']} for role in P['ROLES']}
    files['collector'],old=K['original_collector']()
    prior={role:row['compiled_depfiles'] for role,row in rows.items()}
    prior['collector']=old['compiled_depfiles']
    maps={role:K['merge'](d) for role,d in prior.items()}
    _,retained=P['public_inputs'](maps,C['bound'])
    return files,prior,maps,retained


def selection(files,private):
    tracked=P['L']['inputs'](private)
    sources={role:json.loads(spec['sources.json'])[K['layout'](role)[0]] for role,spec in files.items()}
    current=blobs(private,tracked|set().union(*(set(x) for x in sources.values())))
    mappings={}
    for role,old in sources.items():
        # These two audit helpers were corrected after 14a09 was frozen. They
        # occur only in broad source coverage, never in a compiled depfile.
        correction={str(Path(S['PREVIOUS_ACTOR']).with_name(name)) for name in ('source_gate.py','test_transition.py')}
        changed=K['CHANGED']|({S['WORKER']} if role=='collector' else correction)
        assert blobs(K['PRIOR']['OWNER_FIX'],correction)=={n:current[n] for n in correction}
        assert {n for n,v in old.items() if v!=current[n]}==changed
        assert K['ADDITIONS'].isdisjoint(old) and K['ADDITIONS']<=tracked
        mappings[role]={n:current[n] for n in tracked|old.keys()}
    return mappings


def materialize(role,prior,files,revision,mapping,overlay):
    expected=K['expected_maps'](role,prior,mapping,overlay)
    tests=K['selectors'](role,overlay['selectors'][role])
    admitter=files[K['base_role'](role)]['admit.py']
    bundle=K['build'](role,files[role],admitter,revision,mapping,tests,expected)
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
    prior_recipes={r:{key:pin(K['PRIOR']['kit'](r)/name,sha(files[r][name])) for key,name in (
                  ('source','sources.json'),('actor','build.py'))} for r in P['ROLES']}
    original=dict(acceptance=B['ORIGINAL']['collector'],drain=B['ORIGINAL']['collector_drain'])
    policy=dict(schema='foundation-212-91692166-joint-source-policy-v1',base=base,private=private,restored=restored,
        aliases=aliases,published=published,compiled_unique=len(compiled),static_rows_sha256=S['digest'](rows),
        worker_collector=original,prior_recipes=prior_recipes,admission_release=K['RELEASE'],
        staged=STAGED,metadata=METADATA,publication_authorized=False,admission_issued=False)
    values['source-policy.json']=encode(policy)
    return rows,values,policy,files


def material_controls(donor_ref,policy,files,reader):
    """Only this phase requires the complete genuine 355/725 pair and all recorded drains."""
    history,prior,donors=S['donors'](donor_ref,policy,reader)
    earlier=P['S']
    for role in P['ROLES']:
        old=reader(STAGED[role]);actual=donors[role]
        earlier['fields'](role,actual,old,'next')
        reference=prior[role]
        def read(ref):
            if ref==actual['inputs']:
                assert ref==policy['prior_recipes'][role]['source']
                return json.loads(files[role]['sources.json'])
            return reader(ref)
        earlier['chain'](role,reference,actual,prior['drains'][role],earlier['PREFIX'],read)
    earlier['registry'](prior,{r:donors[r] for r in P['ROLES']},reader(prior['roster_release']),reader)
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
    contract=dict(schema='foundation-212-91692166-joint-controls-contract-v1',base=base,private=private,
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
        *[HERE/name for name in ('compiler_plan.py','operators.py','qualify.py')],
        *[K['GATE']/name for name in ('dispatch.py','source_gate.py','transition.py')]]}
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
