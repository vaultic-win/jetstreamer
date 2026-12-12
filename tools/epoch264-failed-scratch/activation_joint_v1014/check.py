"""Build the v8 ledger checker only after two genuine v7 acceptances."""
import ast
import hashlib
import json
import os
from pathlib import Path
import runpy

if not __debug__:
    raise RuntimeError('E264 checker requires assertions')
HERE=Path(__file__).resolve().parent
OP=runpy.run_path(str(HERE/'proof.py'))
R,F,C,TREE,OLD,KIT,D,H,one=(OP[n] for n in ('R','F','C','TREE','K','CHECK','D','H','one'))
PREVIOUS=HERE.parent/'check_retry_v1001'
PRODUCER_SHA='af3b5a9ebafd8aae33ebe2b76cd76df003994dddda50b1d0036587029e648744'
AUTHORITY_SHA='db6721454b0a305afa1093b7c8374893968f9e2bc7bb0f6b7329e6f0b9d61973'


def authority():
    """Keep every prior invocation and staging gate, and join each historical claim."""
    src=(PREVIOUS/'authority.py').read_text()
    assert D['sha'](src.encode())==AUTHORITY_SHA
    for left,right in [('completed v3 phases','completed v7 phases'),(str(R['K']),str(OLD)),
                       ('{name}-dec12-v3.service','{name}-dec12-v7.service'),("AllowedCPUs='0-1'","AllowedCPUs='18-19'"),
                       ('==[0,1]','==[18,19]'),('==[64,65]','==[82,83]'),("['compiled_source_count']==709","['compiled_source_count']==852"),
                       ('int(match[1])>=1001','int(match[1])>=1014'),("['minimum_report_version']==1001","['minimum_report_version']==1014"),
                       ('dry_v3_bindings','dry_v7_bindings')]:
        src=one(src,left,right)
    src=one(src,'def invocation(C,row,m):','def invocation(C,row,m,helpers):')
    src=one(src,'    return ad,result',"""    D,H=helpers
    D['historical'](C['bound'],H,s,m)
    D['bind_census'](C['bound'](ad['census']),s,ad['fit'])
    return ad,result""")
    src=one(src,'def prior(C,dry,build):',"""def prior(C,dry,build,helpers=None):
    if helpers is None:
        C['config']()
        helpers=tuple(runpy.run_path(str(C['KIT']/p)) for p in ('delivery.py','claim.py'))""")
    src=one(src,'    ad,result=invocation(C,a,manifest);_,previous=invocation(C,b,manifest)',
                """    ad,result=invocation(C,a,manifest,helpers)
    _,previous=invocation(C,b,manifest,helpers)
    helpers[0]['same_delivery'](previous['selection']['delivery256'],ad['selection']['delivery256'])""")
    src=one(src,"    sources=staging['inventory']", """    assert owner['completion']==staging['current_report']
    for name,record in owner['owners'].items():
        assert staging['owner_invocations'][name]==record['systemd']['InvocationID']
    sources=staging['inventory']""")
    return src


A=OP['functions'](authority(),'authority.py')
assert OLD==A['OLD'] and D['TURNOVER']==A['TURNOVER']
P=R['P']
FILES=('check.py','test_check.py')
one_more='checked::v3_tests::v3_refuses_the_stopped_generation_and_foreign_build'
TESTS=(*P['TESTS'],one_more)


def renderer():
    """Version the pinned, reviewed checker renderer without touching the donor."""
    src=(PREVIOUS/'prepare.py').read_text()
    assert D['sha'](src.encode())==PRODUCER_SHA
    src=src[src.index('def native_tail('):src.index('def pair_matches(')]
    for left,right in [('original-reference-{phase}-dec12-v3.service','original-reference-{phase}-dec12-v7.service'),
                       ("original-reference-'+phase+'-dec12-v3.service","original-reference-'+phase+'-dec12-v7.service"),
                       ('original-reference-proof-dec12-v3.service','original-reference-proof-dec12-v7.service'),
                       ("original-shard-ledger-'+phase+'-dec12-v4.service","original-shard-ledger-'+phase+'-dec12-v8.service"),
                       ('changed v3 compiler','changed v7 compiler'),
                       ("if n=='failure.py':","if n in ('failure.py','delivery.py','claim.py','pair256.py','pair266.py','pair_cpu.py','paired_joint.py','cpu266.py','delivery_pair.py','controls266.py','bindings.json'):"),
                       ("(HERE/'authority.py').read_text()", "authority()"),
                       ("(HERE/'v3.rs').read_text()", "(HERE/'v3.rs').read_text().replace(str(R['K']),str(OLD))"),
                       ("len(env['CONTROLS'])==10","len(env['CONTROLS'])==20"),("env['CPUS']=={0,1}","env['CPUS']=={18,19}")]:
        src=one(src,left,right)
    assert src.count('original-shard-ledger-check-dec12-v4.service')==2
    src=src.replace('original-shard-ledger-check-dec12-v4.service','original-shard-ledger-check-dec12-v8.service')
    src=one(src,"    assert pins['proof_iid'] != pins['build_iid']",
                """    assert pins['native']==PAIR['RELEASE'] and pins['acceptances']==PAIR['ACCEPTED']
    assert pins['proof_iid'] != pins['build_iid']""")
    env=dict(HERE=PREVIOUS,OLD=OLD,KIT=KIT,R=R,P=P,A=A,PAIR=D,TESTS=TESTS,authority=authority,
             one=one,ast=ast,hashlib=hashlib,prefix=P['prefix'],STORE_SHA=P['STORE_SHA'],CONSUMER_SHA=P['CONSUMER_SHA'])
    exec(compile(src,'checker-renderer.py','exec'),env)
    return env


G=renderer()


def dry_generation(prior,old,manifest):
    assert manifest['schema']=='foundation-264-original-reference-review-build-v1'
    assert manifest['source_hashes']==OP['source_paths'](prior)
    for key,value in OP['identity'](prior).items():
        assert manifest[key]==value,key
    first=manifest['controls_activation']
    D['validate'](first,H)
    assert first['delivery256']==D['report_claim'](first['accepted_report'],C['bound'],H)
    expected=OP['package'](old)
    assert manifest['member_hashes']=={k:D['sha'](v.encode()) for k,v in expected.items()}
    assert manifest['recipe']==OP['recipe'](expected,prior,C['bound'])
    for name,body in expected.items():
        path=OLD/name
        assert F['stamp'](path.lstat())[2]==0o444 and path.resolve(strict=True)==path and path.read_bytes()==body.encode()
    return expected


def prepare(stage,seal,dry_ref,build_ref,packet,native,fleet,report):
    assert __debug__ and os.geteuid()==0
    D['paths'](packet,native,fleet,report)
    head,tip=R['ancestry']()
    prior,old=OP['retained']()
    proof=A['prior'](C,dry_ref,build_ref,(D,H))
    build=C['bound'](build_ref)
    manifest=C['bound'](proof['manifest'])
    pins=A['bindings'](proof,build,manifest)
    C['git'](TREE,'merge-base','--is-ancestor',pins['revision'],head)
    members=dry_generation(prior,old,manifest)
    helper=C['read_module'](C['COMMON'],C['COMMON_SHA'])
    for done in (proof,build):
        helper['success'](done['unit'],done['invocation_id'],done['pid1_success']['__CURSOR'],done['boot_id'])
    activation=OP['authenticate'](members,packet,native,fleet,report,head,tip)
    selected=C['bound'](proof['result'])['selection']
    D['same_delivery'](selected['delivery256'],activation['delivery256'])
    paths=dict(manifest['source_hashes'])
    for path in [*(HERE/n for n in FILES),*(PREVIOUS/n for n in ('prepare.py','v3.rs','authority.py'))]:
        paths[str(path.relative_to(TREE))]=C['sha'](path)
    reference=P['reference_checker']()
    shared=[]
    for name,digest in [('retire.rs',G['STORE_SHA']),('consumers.rs',G['CONSUMER_SHA'])]:
        path=HERE.parents[1]/'epoch230-failed-scratch/src'/name
        key=str(path.relative_to(TREE))
        assert reference['source_hashes'][key]==C['sha'](path)==digest
        paths[key]=digest
        shared.append(path.read_text())
    out=G['render'](members,*shared,dry_ref,build_ref,pins)
    recipe=G['compiler_recipe'](out,manifest,C['bound'])
    R['verify_paths'](paths,tip,recipe)
    fields=dict(schema='foundation-264-original-checked-shards-build-v1',
        source_revision=head,published_tip=tip,source_hashes=paths,recipe=recipe,
        previous_reviewer_acceptance=build_ref,accepted_dry_proof=dry_ref,
        dry_source_revision=manifest['source_revision'],dry_v7_bindings=pins,
        reference_e230_check=P['REFERENCE_CHECK'],controls_activation=activation,
        dry_controls_activation=manifest['controls_activation'],**OP['identity'](prior))
    assert C['tip']()==tip and F['closed'](C)==prior['prior_failure']
    assert A['prior'](C,dry_ref,build_ref,(D,H))==proof
    print(json.dumps(R['deploy'](stage,seal,KIT,out,fields)))


if __name__=='__main__':
    prepare(*OP['arguments'](('dry-proof','dry-build')))
