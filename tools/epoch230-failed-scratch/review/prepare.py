"""Build a source deployment plan from the actual accepted classifier and a published review revision."""
import argparse
import hashlib
import json
import os
import runpy
import subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'render.py'))
I=runpy.run_path(str(HERE/'inputs.py'))
Q=HERE.parent/'qualification'
C=runpy.run_path(str(Q/'common.py'))
BASE=R['BASE']
KIT=R['KIT']
TREE=HERE.parents[2]

def materialize(stage,acceptance,seal):
    assert __debug__ and os.geteuid()==0 and stage.is_absolute() and stage.parent.resolve(strict=True)==stage.parent
    assert not stage.exists() and not KIT.exists()
    git=C['git'];tip=C['tip']();head=git(TREE,'rev-parse','HEAD').decode().strip()
    git(TREE,'merge-base','--is-ancestor',head,tip)
    assert not git(TREE,'status','--porcelain')
    build,base=I['original'](C,acceptance)
    previous=C['bound'](R['V2_REVIEW_BUILD'])
    assert previous['unit']=='qa-foundation-230-99689371-original-reference-build-dec12-v2.service'
    assert previous['tests_passed']==list(R['NATIVE_TESTS'][:-len(R['NAMESPACE_TESTS'])])
    assert previous['phase']=='build' and previous['pid1_success']['INVOCATION_ID']==previous['invocation_id']
    assert previous['physical_drain']==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
    helper=C['read_module'](C['COMMON'],C['COMMON_SHA'])
    helper['success'](build['unit'],build['invocation_id'],build['pid1_success']['__CURSOR'],build['boot_id'])
    donor={};paths={}
    for name,h in R['DONOR_HASHES'].items():
        p=(Q if name.endswith('.py') else HERE.parent/'src')/name
        src=p.read_bytes();donor[name]=src
        assert C['sha'](BASE/name)==h==base['member_hashes'][name]==hashlib.sha256(src).hexdigest()
        paths[str(p.relative_to(TREE))]=h
    for name in ['render.py','prepare.py','compose.py','owners.py','inputs.py','driver.rs','scan.rs','kernel_view.rs','test_source.py','test_accepted_v2.py','README.md']:
        p=HERE/name;paths[str(p.relative_to(TREE))]=C['sha'](p)
    for p,h in paths.items():
        assert hashlib.sha256(git(TREE,'show',tip+':'+p)).hexdigest()==h
    out=R['render'](donor)
    stage.mkdir(mode=0o700)
    for name,body in out.items():
        p=stage/name
        with p.open('x') as f:
            os.fchmod(f.fileno(),0o400);f.write(body);f.flush();os.fsync(f.fileno())
    mod=runpy.run_path(str(stage/'common.py'))
    assert mod['KIT']==KIT and mod['TESTS']==R['NATIVE_TESTS'] and mod['CPUS']=={32,33}
    recipe=mod['compiler_vectors'](C['bound'](base['compiler_donor']))
    assert recipe['compiler']==base['recipe']['compiler'] and recipe['dependencies']==base['recipe']['dependencies']
    assert len(recipe['dependencies'])==6
    for row in (recipe['compiler'],*recipe['dependencies'].values()):
        assert C['ref'](row['path'])==row
    members=[stage/n for n in out]
    manifest=C['write'](stage/'manifest.json',dict(schema='foundation-230-original-reference-review-build-v1',source_revision=head,
        published_tip=tip,source_hashes=paths,member_hashes={p.name:C['sha'](p) for p in members},
        original_compiler_acceptance=acceptance,previous_reviewer_acceptance=R['V2_REVIEW_BUILD'],original_manifest=build['manifest'],compiler_donor=base['compiler_donor'],
        recipe=recipe,disposition_authorized=False,bytes_retired=0))
    members.append(stage/'manifest.json')
    plan=C['write'](stage/'plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),
        members=[dict(name=p.name,source=str(p),sha256=C['sha'](p),mode=0o444) for p in members]))
    if seal:
        deploy=runpy.run_path(str(Q/'prepare.py'))
        assert C['sha'](deploy['SEALER'])==deploy['SEALER_SHA']=='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
        subprocess.run([deploy['SEALER'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',deploy['SEALER_SHA']],check=True)
        (KIT/'control').mkdir(mode=0o700);(KIT/'output').mkdir(mode=0o700)
    print(json.dumps(dict(manifest=manifest,plan=plan,kit=str(KIT),sealed=seal)))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',required=True,type=Path)
    parser.add_argument('--classifier-acceptance',required=True,nargs=2)
    parser.add_argument('--seal',action='store_true')
    args=parser.parse_args()
    materialize(args.stage,dict(zip(('path','sha256'),args.classifier_acceptance,strict=True)),args.seal)
