"""Prepare a separate E212-bound checker only upon authenticating both control chains."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/'activation.py'))
P=A['P']
K=P['KIT'].with_name(P['KIT'].name.removesuffix('v2')+'v3')
C,TREE,one=P['C'],P['TREE'],P['one']
FILES=('activation.py','prepare.py','test_source.py','README.md')
OLD_UNIT='qa-foundation-264-114149276-original-shard-ledger-check-dec12-v2.service'
NEW_UNIT=OLD_UNIT.replace('-v2.service','-v3.service')


def render(members,activation):
    A['validate'](activation)
    old=A['OLD']
    out=dict(members)
    # Keep authority.py and checked.rs bound to the actual v2 dry evidence.
    for n in ('driver.rs','scan.rs'):
        out[n]=one(out[n],OLD_UNIT,NEW_UNIT)
    out['driver.rs']=one(out['driver.rs'],str(P['KIT']),str(K))
    c=one(out['common.py'],P['KIT'].name,K.name)
    c=one(c,"+'-dec12-v2.service'","+'-dec12-v3.service'")
    c=one(c,old['UNION']+'-native',A['UNION']+'-native')
    c=one(c,old['RELEASE']['sha256'],activation['release']['sha256'])
    c=one(c,old['INPUTS']['native'],activation['inputs']['native'])
    out['common.py']=one(c,old['REVISION'],activation['revision'])
    out['qualified_release.py']=A['qualified_source']((old['BASE']/'qualified_release.py').read_text(),activation)
    place=out['placement.py']
    before=place[place.index("    if Q['REVISION']"):place.index("    check = lambda")]
    out['placement.py']=one(place,before,
        "    assert Q['REVISION'] == "+repr(activation['revision'])+" and int(match[1]) >= "+str(A['MINIMUM'])+"\n")
    for name,text in out.items():
        if name.endswith('.py'):ast.parse(text,filename=name)
    return out


def recipe(members,previous,out,activation,bound):
    baseline=P['compiler_recipe'](members,previous,bound)
    common={}
    exec(out['common.py'],common)
    assert common['KIT']==K and common['unit']('check')==NEW_UNIT
    assert common['unit']('build')==NEW_UNIT.replace('-check-','-build-')
    assert common['BASE_RELEASE']==activation['release']['sha256']
    assert common['BASE_INPUTS']==activation['inputs']['native'] and common['BASE_REV']==activation['revision']
    assert common['CPUS']=={20,21} and common['RAM']==2<<30 and common['DISK']==512<<20
    result=common['compiler_vectors'](bound(previous['compiler_donor']))
    assert result==json.loads(json.dumps(baseline).replace(str(P['KIT']),str(K)))
    assert len(result['tests'])==23 and len(result['commands'])==25
    return result


def prepare(stage,seal,dry_ref,build_ref,packet,native,fleet,report):
    assert __debug__ and os.geteuid()==0 and stage.is_absolute()
    assert stage.parent.resolve(strict=True)==stage.parent and not stage.exists() and not K.exists()
    git=C['git']
    head=git(TREE,'rev-parse','HEAD').decode().strip()
    tip=C['tip']()
    git(TREE,'merge-base','--is-ancestor',head,tip)
    assert not git(TREE,'status','--porcelain')
    previous,paths,original=P['donor_sources'](dry_ref,build_ref)
    helper=C['read_module'](C['COMMON'],C['COMMON_SHA'])
    for ref in (dry_ref,build_ref):
        done=C['bound'](ref)
        helper['success'](done['unit'],done['invocation_id'],done['pid1_success']['__CURSOR'],done['boot_id'])
    for folder,names in [(HERE,FILES),(P['HERE'],P['FILES'])]:
        for name in names:
            path=folder/name
            paths[str(path.relative_to(TREE))]=C['sha'](path)
    for name,h in paths.items():
        assert C['sha'](TREE/name)==h and hashlib.sha256(git(TREE,'show',tip+':'+name)).hexdigest()==h,name
    activation=A['authenticate'](C,packet,native,fleet,report,head,tip)
    members=render(original,activation)
    commands=recipe(original,previous,members,activation,C['bound'])
    for row in (commands['compiler'],*commands['dependencies'].values()):
        assert C['ref'](row['path'])==row
    stage.mkdir(mode=0o700)
    for name,body in members.items():
        with (stage/name).open('x') as f:
            os.fchmod(f.fileno(),0o400)
            f.write(body)
            f.flush()
            os.fsync(f.fileno())
    manifest=C['write'](stage/'manifest.json',dict(schema='foundation-264-original-checked-shards-build-v1',
        source_revision=head,published_tip=tip,source_hashes=paths,member_hashes={n:C['sha'](stage/n) for n in members},
        original_compiler_acceptance=previous['original_compiler_acceptance'],previous_reviewer_acceptance=build_ref,
        accepted_dry_proof=dry_ref,reference_e230_check=P['REFERENCE_CHECK'],original_manifest=previous['original_manifest'],
        compiler_donor=previous['compiler_donor'],recipe=commands,disposition_authorized=False,bytes_retired=0,
        publication_authorized=False,native_release=native,controls_activation=activation,
        dry_controls_activation=previous['controls_activation'],compiler_release=P['A']['TURNOVER'],
        dry_source_revision=previous['source_revision']))
    plan=C['write'](stage/'plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(K),
        members=[dict(name=n,source=str(stage/n),sha256=C['sha'](stage/n),mode=0o444) for n in (*members,'manifest.json')]))
    if seal:
        deploy=runpy.run_path(str(P['QUAL']/'prepare.py'))
        assert C['sha'](deploy['SEALER'])==deploy['SEALER_SHA']=='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
        subprocess.run([deploy['SEALER'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',deploy['SEALER_SHA']],check=True)
        (K/'control').mkdir(mode=0o700)
        (K/'output').mkdir(mode=0o700)
    print(json.dumps(dict(manifest=manifest,plan=plan,kit=str(K),sealed=seal)))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--stage',type=Path,required=True)
    cli.add_argument('--seal',action='store_true')
    names=('dry-proof','dry-build','compiler-packet','native-release','fleet-acceptance','completed-report')
    for name in names:
        cli.add_argument('--'+name,nargs=2,metavar=('PATH','SHA256'),required=True)
    args=cli.parse_args()
    pairs=[dict(zip(('path','sha256'),getattr(args,key.replace('-','_')),strict=True)) for key in names]
    prepare(args.stage,args.seal,*pairs)
