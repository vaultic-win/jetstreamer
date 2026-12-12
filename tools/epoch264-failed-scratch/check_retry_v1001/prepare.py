"""Generate the E264 v4 checker only from two authenticated v3 acceptances."""
import ast
import hashlib
import json
import os
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
R = runpy.run_path(str(HERE.parent/'review_retry_v1001/prepare.py'))
A = runpy.run_path(str(HERE/'authority.py'))
P, F, PAIR, C, TREE = (R[n] for n in ('P','F','A','C','TREE'))
OLD = R['K']
assert OLD == A['OLD']
KIT = OLD.parent/'horizon264-114149276-original-shard-ledger-dec12-v4'
ONE_MORE = 'checked::v3_tests::v3_refuses_the_stopped_generation_and_foreign_build'
TESTS = (*P['TESTS'],ONE_MORE)
FILES = ('authority.py','prepare.py','v3.rs','test_source.py','README.md')
one, prefix, STORE_SHA, CONSUMER_SHA = (P[n] for n in ('one','prefix','STORE_SHA','CONSUMER_SHA'))


def native_tail(dry_ref,build_ref,pins):
    tail = (P['HERE']/'checked.rs').read_text()
    assert hashlib.sha256(tail.encode()).hexdigest() == 'caac74d95c1e46d5cefec08818ddd5ea964cf321f88659391e9cf16bca25db19'
    tail = tail.replace(str(P['OLD']),str(OLD))
    tail = tail.replace('original-reference-{phase}-dec12-v2.service','original-reference-{phase}-dec12-v3.service')
    tail = one(tail, '    dry_values(&a, &b, boot, scopes)', '    v3_bindings(&a, &b)?;\n    dry_values(&a, &b, boot, scopes)')
    # The earlier selector name remains part of the required test union.
    tail = one(tail,'changed v2 compiler or dry proof lineage','changed v3 compiler or dry proof lineage')
    tail = one(tail,A['BAD_BUILD'],build_ref['sha256'])
    for ref,name in [(P['A']['MANIFEST_REF'],'manifest'),(P['A']['ARTIFACT'],'artifact')]:
        assert tail.count(ref['sha256']) == 2 and ref['sha256'] != pins[name]['sha256']
        tail = tail.replace(ref['sha256'],pins[name]['sha256'])
    ext = (HERE/'v3.rs').read_text()
    for var,val in [('@PROOF_IID@',pins['proof_iid']),('@BUILD_IID@',pins['build_iid']),
                    ('@ACTUAL_MANIFEST@',pins['manifest']['sha256']),('@ACTUAL_ARTIFACT@',pins['artifact']['sha256'])]:
        assert ext.count(var)==2
        ext=ext.replace(var,val)
    tail = one(tail,'@ACTUAL_E264_DRY_SHA@',dry_ref['sha256'])
    tail = one(tail,'@ACTUAL_E264_DRY_BUILD_SHA@',build_ref['sha256'])
    return tail+'\n'+ext


def pins_ok(dry_ref,build_ref,pins):
    A['reference'](dry_ref,'proof')
    A['reference'](build_ref,'build')
    assert dry_ref['sha256'] != build_ref['sha256']
    for name,path in [('manifest',OLD/'manifest.json'),('artifact',OLD/'output/build/epoch264-reference-review')]:
        PAIR['binding'](pins[name],path)
    PAIR['binding'](pins['native'],PAIR['KIT']['native']/'native-roster-release.json')
    assert set(pins['acceptances']) == {'native','fleet'}
    for d in pins['acceptances'].values():
        PAIR['valid_digest'](d)
    assert pins['proof_iid'] != pins['build_iid']
    for key in ('proof_iid','build_iid'):
        iid=pins[key]
        assert A['re'].fullmatch('[0-9a-f]{32}',iid) and int(iid,16) and iid not in A['PRIOR_IIDS']


def render(members,store_src,consumer_src,dry_ref,build_ref,pins):
    pins_ok(dry_ref,build_ref,pins)
    assert hashlib.sha256(store_src.encode()).hexdigest()==STORE_SHA
    assert hashlib.sha256(consumer_src.encode()).hexdigest()==CONSUMER_SHA
    out={}
    for n,s in members.items():
        if n=='failure.py':
            out[n]=s
            continue
        s=s.replace(OLD.name,KIT.name).replace('epoch264-reference-review','epoch264-shard-ledger-check').replace('epoch264_reference_review','epoch264_shard_ledger_check')
        s=s.replace("original-reference-'+phase+'-dec12-v3.service","original-shard-ledger-'+phase+'-dec12-v4.service")
        s=s.replace('original-reference-proof-dec12-v3.service','original-shard-ledger-check-dec12-v4.service')
        s=s.replace("'proof'","'check'").replace('"proof"','"check"').replace('proof-plan.json','check-plan.json').replace('control/proof/','control/check/')
        s=s.replace('proof_plan','check_plan').replace('dry_review','checked_evidence')
        s=s.replace('foundation-264-original-dry-reference-evidence-v1','foundation-264-original-checked-shards-v1')
        out[n]=s
    out['authority.py']=(HERE/'authority.py').read_text()
    out['authority.py']=one(out['authority.py'],'DRY=None','DRY='+repr(dry_ref))
    out['authority.py']=one(out['authority.py'],'DRY_BUILD=None','DRY_BUILD='+repr(build_ref))
    out['authority.py']=one(out['authority.py'],'DRY_BINDINGS=None','DRY_BINDINGS='+repr(pins))
    c=out['common.py'].replace('foundation-264-original-reference-review-build-v1','foundation-264-original-checked-shards-build-v1');c=one(c,'PHASES = ',f'TESTS += {TESTS!r}\nSOURCES += ("checked.rs",)\nCONTROLS += ("authority.py",)\nPHASES = ')
    out['common.py']=c
    ad=one(out['admit.py'],"    a=ap.parse_args();","    ap.add_argument('--check-authorities',nargs=2)\n    a=ap.parse_args();")
    ad=one(ad,"duration=240 if phase=='build' else 780","duration=240")
    ad=one(ad,"        assert a.review_inputs,","        assert a.check_authorities\n        assert a.review_inputs,")
    ad=one(ad,"    else:\n        assert a.review_inputs is None","        review.update(C['runpy'].run_path(str(kit/'authority.py'))['verify'](C,row(a.check_authorities),review))\n    else:\n        assert a.review_inputs is a.check_authorities is None")
    ad=one(ad,"            options.remove('PrivateDevices=yes')",f'''            writable='ReadWritePaths='+str(out)
            options[options.index(writable)]=writable+' '+{str(A['OUT'])!r}
            options.remove('PrivateDevices=yes')''')
    out['admit.py']=one(ad,'proof requires actual review inputs','check requires actual review inputs')
    out['main.rs']=one(out['main.rs'],'mod driver;','mod checked;\nmod driver;')
    # Use the exact v2 metadata store, owner review and stable small-evidence readers.
    # Stop the source slice before the first quarantine or disposition function.
    code=prefix(store_src,'use super::*;','fn sha(')
    code+=prefix(consumer_src,'fn time()', 'fn mentions(')
    code+=prefix(consumer_src,'fn read_limit(', 'fn staged_walk(')
    # Retain only the numeric-scope review; the donor's unpacked branch is excluded.
    review=prefix(consumer_src,'pub(super) fn operator_review(', '    if i == 4 {')+'    Ok(())\n}\n'
    review=review.replace('foundation-230-original-failed-scratch-review-v1','foundation-264-original-failed-scratch-review-v1')
    code+=review
    tail=native_tail(dry_ref,build_ref,pins)
    out['checked.rs']=code.replace('const BATCH: usize = 1024;','').replace('const MAX_LEDGER: u64 = 384 << 20;','')+tail
    d=out['driver.rs'];d=one(d,'    let indices = scopes.keys()', '    checked::base(&plan,boot,&scopes)?;\n    let indices = scopes.keys()')
    d=one(d,'        let l = checked_classification(i, expected)?;','        checked::authority(&plan,i,expected)?;\n        let l = checked_classification(i, expected)?;')
    d=one(d,'''    for (&i, expected) in &scopes {
        checked_classification(i, expected)?;
    }''','''    let mut pending=checked::Pending::new();
    for (&i, expected) in &scopes {
        let ledger=checked_classification(i,expected)?;
        pending.add(i,checked::authority(&plan,i,expected)?,&ledger,expected)?;
    }''')
    marker='    println!(\n        "{}",\n        json!({"schema":"foundation-264-original-checked-shards-v1"'
    d=one(d,marker,'    let checked_ledgers=pending.persist(&plan,&scopes)?;\n'+marker+',"checked_ledgers":checked_ledgers,"accepted_dry_proof":plan["accepted_dry_proof"],"accepted_dry_build":plan["accepted_dry_build"]')
    out['driver.rs']=d
    f=out['finish.py'];needle="        assert set(data['classification_results'])=="
    f=one(f,needle,'''        assert data['accepted_dry_proof']==C['runpy'].run_path(str(kit/'authority.py'))['DRY']
        assert data['accepted_dry_build']==C['runpy'].run_path(str(kit/'authority.py'))['DRY_BUILD']
        assert set(data['checked_ledgers'])==set(map(str,range(4)))
        for shard,row in data['checked_ledgers'].items():
            ledger=Path(row['ledger']['path']);identity=ledger.stat()
            assert ledger.resolve(strict=True)==ledger and ledger==Path(C['runpy'].run_path(str(kit/'authority.py'))['OUT'])/f'scope-{shard}-ledger.json'
            assert identity.st_uid==identity.st_gid==0 and identity.st_nlink==1 and identity.st_mode&0o7777==0o400
            assert identity.st_size==row['ledger_bytes'] and identity.st_dev==row['ledger_device'] and identity.st_ino==row['ledger_inode']
            assert identity.st_ctime_ns==row['ledger_ctime_ns'] and identity.st_mtime_ns==row['ledger_mtime_ns']
            check_ref=row['check']
            assert Path(check_ref['path'])==ledger.parent/('scope-'+shard+'-check-'+row['check_review']['sha256']+'.json')
            check=C['bound'](check_ref)
            for k in ('candidate_files','leaf_allocated_bytes'):
                assert check[k]==row[k]==data['classification_results'][shard][k]
            assert check['sha256']==row['ledger']['sha256']==data['classification_results'][shard]['ledger_sha256']
            assert check['retired_bytes']==0 and check['iid']==data['failed_invocation'] and check['scope']==row['scope']
            assert row['check_review']==C['bound'](plan)['scope_reviews'][shard] and row['check_review']['sha256']==check['review_sha256']
'''+needle)
    out['finish.py']=f
    for n,s in out.items():
        if n.endswith('.py'):ast.parse(s)
    return out


def compiler_recipe(out,previous,bound):
    env={}
    exec(compile(out['common.py'],'common.py','exec'),env)
    assert env['KIT']==KIT and env['PHASES']==('build','check')
    assert env['unit']('check')=='qa-foundation-264-114149276-original-shard-ledger-check-dec12-v4.service'
    assert len(env['SOURCES'])==7 and len(env['CONTROLS'])==10 and set(out)==set(env['SOURCES']+env['CONTROLS'])
    assert env['CPUS']=={0,1} and env['BASE_RELEASE']==previous['native_release']['sha256']
    assert env['PROJECT_SHA']=='2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994'
    assert env['FITTER_SHA']=='e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'
    recipe=env['compiler_vectors'](bound(previous['compiler_donor']))
    prior=previous['recipe']
    assert recipe['compiler']==prior['compiler'] and recipe['dependencies']==prior['dependencies'] and len(recipe['dependencies'])==6
    def renamed(cmd):
        return [arg.replace(str(OLD),str(KIT)).replace('epoch264-reference-review','epoch264-shard-ledger-check').replace('epoch264_reference_review','epoch264_shard_ledger_check') for arg in cmd]
    assert recipe['tests']==prior['tests']+list(TESTS) and len(recipe['tests'])==len(set(recipe['tests']))==24
    assert recipe['commands']==[*(renamed(cmd) for cmd in prior['commands'][:-1]),
        *[[str(KIT/'output/build/native-tests'),'--exact',t,'--test-threads=1'] for t in TESTS],renamed(prior['commands'][-1])]
    return recipe


def pair_matches(earlier,current):
    # A later report may cover the exact same completed control pair.
    def normalized(pair):
        PAIR['validate'](pair)
        return json.dumps({k:v for k,v in pair.items() if k!='accepted_report'},sort_keys=True)
    assert normalized(earlier)==normalized(current)


def dry_generation(prior,old,history,manifest):
    assert manifest['source_hashes']==R['source_paths'](prior)
    assert manifest['prior_failure']==history and manifest['prior_proof_reused'] is False
    assert manifest['disposition_authorized'] is manifest['publication_authorized'] is False and manifest['bytes_retired']==0
    assert manifest['prior_reference_build']==F['ref']('build') and manifest['prior_reference_manifest']==F['ref']('manifest')
    for field in ('original_compiler_acceptance','original_manifest','compiler_donor','reference_reviewer_proof','reference_reviewer_build'):
        assert manifest[field]==prior[field]
    activation=manifest['controls_activation']
    assert manifest['native_release']==activation['release']
    expected=R['package'](old,activation)
    assert manifest['member_hashes']=={k:hashlib.sha256(v.encode()).hexdigest() for k,v in expected.items()}
    return expected


def prepare(stage,seal,dry_ref,build_ref,packet,native,fleet,report):
    assert __debug__ and os.geteuid()==0
    PAIR['paths'](packet,native,fleet,report)
    history=F['closed'](C)
    head,tip=R['ancestry']()
    proof=A['prior'](C,dry_ref,build_ref)
    build=C['bound'](build_ref)
    manifest=C['bound'](proof['manifest'])
    pins=A['bindings'](proof,build,manifest)
    C['git'](TREE,'merge-base','--is-ancestor',pins['revision'],head)
    old_build,prior,old=R['previous']()
    members=dry_generation(prior,old,history,manifest)
    assert manifest['preserved_prior_members']==R['links'](old_build,prior)
    for name,body in members.items():
        path=OLD/name
        assert F['stamp'](path.lstat())[2]==0o444 and path.resolve(strict=True)==path and path.read_bytes()==body.encode()
    assert R['recipe'](members,prior,manifest['controls_activation'],C['bound'])==manifest['recipe']
    helper=C['read_module'](C['COMMON'],C['COMMON_SHA'])
    for done in (proof,build):
        helper['success'](done['unit'],done['invocation_id'],done['pid1_success']['__CURSOR'],done['boot_id'])
    activation=PAIR['authenticate'](C,packet,native,fleet,report,head,tip)
    pair_matches(activation,manifest['controls_activation'])
    paths=dict(manifest['source_hashes'])
    for name in FILES:
        p=HERE/name
        paths[str(p.relative_to(TREE))]=C['sha'](p)
    reference=P['reference_checker']()
    shared=[]
    for name,digest in [('retire.rs',STORE_SHA),('consumers.rs',CONSUMER_SHA)]:
        p=HERE.parents[1]/'epoch230-failed-scratch/src'/name
        key=str(p.relative_to(TREE))
        assert reference['source_hashes'][key]==C['sha'](p)==digest
        paths[key]=digest
        shared.append(p.read_text())
    out=render(members,*shared,dry_ref,build_ref,pins)
    recipe=compiler_recipe(out,manifest,C['bound'])
    R['verify_paths'](paths,tip,recipe)
    fields=dict(schema='foundation-264-original-checked-shards-build-v1',
        source_revision=head,published_tip=tip,source_hashes=paths,recipe=recipe,
        original_compiler_acceptance=manifest['original_compiler_acceptance'],original_manifest=manifest['original_manifest'],
        compiler_donor=manifest['compiler_donor'],previous_reviewer_acceptance=build_ref,accepted_dry_proof=dry_ref,
        dry_source_revision=manifest['source_revision'],dry_v3_bindings=pins,
        reference_e230_check=P['REFERENCE_CHECK'],native_release=native,controls_activation=activation,
        dry_controls_activation=manifest['controls_activation'],compiler_release=A['TURNOVER'],
        prior_failure=history,prior_proof_reused=False,publication_authorized=False,disposition_authorized=False,bytes_retired=0)
    assert F['closed'](C)==history and A['prior'](C,dry_ref,build_ref)==proof
    print(json.dumps(R['deploy'](stage,seal,KIT,out,fields)))


if __name__=='__main__':
    prepare(*R['arguments'](('dry-proof','dry-build')))
