"""Prepare an inert check-only generation from the accepted v3 review and v2 classifier sources."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
QUAL=HERE.parent/'qualification'
C=runpy.run_path(str(QUAL/'common.py'))
A=runpy.run_path(str(HERE/'authority.py'))
OLD=A['OLD']
KIT=Path('/var/lib/jetstreamer/horizon230-99689371-original-shard-ledger-dec12-v1')
TESTS=('checked::check_tests::refuses_disposition_or_other_generation_in_check_review','checked::check_tests::ext4_immutable_metadata_only_checked_store_roundtrip')
FILES=('prepare.py','authority.py','checked.rs','test_check.py','README.md')

def one(s,old,new):
    if s.count(old)!=1:raise ValueError(old)
    return s.replace(old,new)

def prefix(s,a,b):
    return s[s.index(a):s.index(b,s.index(a))]

def render(members,store_src,consumer_src):
    assert hashlib.sha256(store_src.encode()).hexdigest()=='84f6b6f82be11fbcc84d6400a3c39930af630ca7acb080b54b2953aeadc84caa'
    assert hashlib.sha256(consumer_src.encode()).hexdigest()=='2d29b7abad988047471af048a566a87c2e82808f5830365350f2eab1c0db2b6a'
    out={}
    for n,s in members.items():
        s=s.replace(OLD.name,KIT.name).replace('epoch230-reference-review','epoch230-shard-ledger-check').replace('epoch230_reference_review','epoch230_shard_ledger_check')
        s=s.replace("original-reference-'+phase+'-dec12-v3.service","original-shard-ledger-'+phase+'-dec12-v1.service")
        s=s.replace('original-reference-proof-dec12-v3.service','original-shard-ledger-check-dec12-v1.service')
        s=s.replace("'proof'","'check'").replace('"proof"','"check"').replace('proof-plan.json','check-plan.json').replace('control/proof/','control/check/')
        s=s.replace('proof_plan','check_plan').replace('dry_review','checked_evidence')
        s=s.replace('foundation-230-original-dry-reference-evidence-v1','foundation-230-original-checked-shards-v1')
        out[n]=s
    out['authority.py']=(HERE/'authority.py').read_text()
    c=out['common.py'].replace('foundation-230-original-reference-review-build-v1','foundation-230-original-checked-shards-build-v1');c=one(c,'PHASES = ',f'TESTS += {TESTS!r}\nSOURCES += ("checked.rs",)\nCONTROLS += ("authority.py",)\nPHASES = ')
    out['common.py']=c
    ad=one(out['admit.py'],"    a=ap.parse_args();","    ap.add_argument('--check-authorities',nargs=2)\n    a=ap.parse_args();")
    ad=one(ad,"        assert a.review_inputs,","        assert a.check_authorities\n        assert a.review_inputs,")
    ad=one(ad,"    else:\n        assert a.review_inputs is None","        review.update(C['runpy'].run_path(str(kit/'authority.py'))['verify'](C,row(a.check_authorities),review))\n    else:\n        assert a.review_inputs is a.check_authorities is None")
    ad=one(ad,"            options.remove('PrivateDevices=yes')",f'''            writable='ReadWritePaths='+str(out)
            options[options.index(writable)]=writable+' '+{str(A['OUT'])!r}
            options.remove('PrivateDevices=yes')''')
    out['admit.py']=ad
    out['main.rs']=one(out['main.rs'],'mod driver;','mod checked;\nmod driver;')
    # Use the exact v2 metadata store, owner review and stable small-evidence readers.
    # Stop the source slice before the first quarantine or disposition function.
    code=prefix(store_src,'use super::*;','fn sha(')
    code+=prefix(consumer_src,'fn time()', 'fn mentions(')
    code+=prefix(consumer_src,'fn read_limit(', 'fn staged_walk(')
    code+=prefix(consumer_src,'pub(super) fn operator_review(', 'fn inactive(')
    out['checked.rs']=code.replace('const BATCH: usize = 1024;','').replace('const MAX_LEDGER: u64 = 384 << 20;','')+(HERE/'checked.rs').read_text()
    d=out['driver.rs'];d=one(d,'    let indices = scopes.keys()', '    checked::base(&plan,boot,&scopes)?;\n    let indices = scopes.keys()')
    d=one(d,'        let l = checked_classification(i, expected)?;','        checked::authority(&plan,i,expected)?;\n        let l = checked_classification(i, expected)?;')
    d=one(d,'''    for (&i, expected) in &scopes {
        checked_classification(i, expected)?;
    }''','''    let mut pending=checked::Pending::new();
    for (&i, expected) in &scopes {
        let ledger=checked_classification(i,expected)?;
        pending.add(i,checked::authority(&plan,i,expected)?,&ledger,expected)?;
    }''')
    marker='    println!(\n        "{}",\n        json!({"schema":"foundation-230-original-checked-shards-v1"'
    d=one(d,marker,'    let checked_ledgers=pending.persist(&plan,&scopes)?;\n'+marker+',"checked_ledgers":checked_ledgers,"accepted_dry_proof":plan["accepted_dry_proof"]')
    out['driver.rs']=d
    f=out['finish.py'];needle="        assert set(data['classification_results'])=="
    f=one(f,needle,'''        assert data['accepted_dry_proof']==C['runpy'].run_path(str(kit/'authority.py'))['DRY']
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

def donor_sources():
    dry=A['prior'](C)
    manifest_ref=dry['manifest']
    assert manifest_ref==dict(path=str(OLD/'manifest.json'),sha256='01e11906906ddc6d54f3a1f72372f7506afc292394e0e9335b71ff0f11d4d05a')
    manifest=C['bound'](manifest_ref)
    assert manifest['source_revision']=='0702e4954c5e7bde508bfc59462dbffc045d138a'
    assert dry['artifact']['sha256']=='fceb53b2a20eea90c4abc88e027c638c7391953b0b66e3596540ba93f64e8328'
    expected=('main.rs','evidence.rs','driver.rs','scan.rs','kernel_view.rs','common.py','actor.py','admit.py','finish.py','inputs.py')
    assert set(manifest['member_hashes'])==set(expected)
    def body(path,digest):
        data=path.read_bytes()
        assert hashlib.sha256(data).hexdigest()==digest,path
        return data.decode()
    members={name:body(OLD/name,manifest['member_hashes'][name]) for name in expected}
    paths=dict(manifest['source_hashes'])
    accepted=C['bound'](manifest['original_compiler_acceptance'])
    assert accepted['manifest']==manifest['original_manifest']
    original=C['bound'](accepted['manifest'])
    src=[]
    for name in ('retire.rs','consumers.rs'):
        path=HERE.parent/'src'/name
        digest=original['member_hashes'][name]
        src.append(body(path,digest));paths[str(path.relative_to(TREE))]=digest
    return manifest,paths,render(members,*src)

def compiler_recipe(out,previous):
    env={}
    exec(compile(out['common.py'],'common.py','exec'),env)
    assert env['KIT']==KIT and tuple(env['TESTS'])==tuple(previous['recipe']['tests'])+TESTS
    assert env['unit']('check')=='qa-foundation-230-99689371-original-shard-ledger-check-dec12-v1.service'
    assert len(env['SOURCES'])==6 and len(env['CONTROLS'])==6 and set(out)==set(env['SOURCES']+env['CONTROLS'])
    recipe=env['compiler_vectors'](C['bound'](previous['compiler_donor']))
    prior=previous['recipe']
    assert recipe['compiler']==prior['compiler'] and recipe['dependencies']==prior['dependencies'] and len(recipe['dependencies'])==6
    def renamed(cmd):
        return [arg.replace(str(OLD),str(KIT)).replace('epoch230-reference-review','epoch230-shard-ledger-check').replace('epoch230_reference_review','epoch230_shard_ledger_check') for arg in cmd]
    cmds=recipe['commands']
    assert cmds[:len(prior['commands'])-1]==[renamed(cmd) for cmd in prior['commands'][:-1]]
    assert cmds[-1]==renamed(prior['commands'][-1])
    assert cmds[-3:-1]==[[str(KIT/'output/build/native-tests'),'--exact',test,'--test-threads=1'] for test in TESTS]
    assert len(cmds)==len(prior['commands'])+2
    return recipe

def materialize(stage,seal):
    assert __debug__ and os.geteuid()==0 and stage.is_absolute() and stage.parent.resolve(strict=True)==stage.parent
    assert not stage.exists() and not KIT.exists()
    git=C['git'];tip=C['tip']();head=git(TREE,'rev-parse','HEAD').decode().strip()
    git(TREE,'merge-base','--is-ancestor',head,tip)
    assert not git(TREE,'status','--porcelain')
    previous,paths,out=donor_sources()
    for name in FILES:
        p=HERE/name;paths[str(p.relative_to(TREE))]=C['sha'](p)
    for p,h in paths.items():
        assert hashlib.sha256(git(TREE,'show',tip+':'+p)).hexdigest()==h,p
    recipe=compiler_recipe(out,previous)
    for row in (recipe['compiler'],*recipe['dependencies'].values()):
        assert C['ref'](row['path'])==row
    stage.mkdir(mode=0o700)
    for name,body in out.items():
        with (stage/name).open('x') as f:
            os.fchmod(f.fileno(),0o400);f.write(body);f.flush();os.fsync(f.fileno())
    members=[stage/n for n in out]
    manifest=C['write'](stage/'manifest.json',dict(schema='foundation-230-original-checked-shards-build-v1',source_revision=head,
        published_tip=tip,source_hashes=paths,member_hashes={p.name:C['sha'](p) for p in members},
        original_compiler_acceptance=previous['original_compiler_acceptance'],previous_reviewer_acceptance=A['DRY_BUILD'],
        accepted_dry_proof=A['DRY'],original_manifest=previous['original_manifest'],compiler_donor=previous['compiler_donor'],
        recipe=recipe,disposition_authorized=False,bytes_retired=0))
    members.append(stage/'manifest.json')
    plan=C['write'](stage/'plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),
        members=[dict(name=p.name,source=str(p),sha256=C['sha'](p),mode=0o444) for p in members]))
    if seal:
        deploy=runpy.run_path(str(QUAL/'prepare.py'))
        assert C['sha'](deploy['SEALER'])==deploy['SEALER_SHA']=='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
        subprocess.run([deploy['SEALER'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',deploy['SEALER_SHA']],check=True)
        (KIT/'control').mkdir(mode=0o700);(KIT/'output').mkdir(mode=0o700)
    print(json.dumps(dict(manifest=manifest,plan=plan,kit=str(KIT),sealed=seal)))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',required=True,type=Path)
    parser.add_argument('--seal',action='store_true')
    args=parser.parse_args()
    materialize(args.stage,args.seal)
