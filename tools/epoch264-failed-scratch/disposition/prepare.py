"""Prepare the published, source-bound transaction generator for separate operator qualification."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'render.py'));C=R['C'];KIT=R['KIT'];OLD=R['OLD']
TREE=HERE.parents[2]
FILES=('render.py','prepare.py','entry.rs','sandbox.rs','transaction.rs','fixture.rs','decision.py','test_source.py','README.md','identity_tests.rs','LEDGER-CONTRACT.md','current_controls.py','current_joint.py','current_capacity.py','current_delivery253.py','current_post253.py','test_current.py')
def recipe(out,m):
    co={};exec(compile(out['common.py'],'common.py','exec'),co)
    prev=m['recipe'];r=co['compiler_vectors'](C['bound'](m['compiler_donor']))
    assert r['compiler']==prev['compiler'] and r['dependencies']==prev['dependencies'] and len(r['dependencies'])==6
    assert r['tests']==prev['tests']+list(R['TESTS'])
    assert set(out)==set(co['SOURCES']+co['CONTROLS'])
    def rename(cmd):
        return [s.replace(str(OLD),str(KIT)).replace('epoch264-shard-ledger-check','epoch264-shard-disposition').replace('epoch264_shard_ledger_check','epoch264_shard_disposition') for s in cmd]
    assert r['commands'][:len(prev['commands'])-1]==[rename(x) for x in prev['commands'][:-1]] and r['commands'][-1]==rename(prev['commands'][-1])
    for test,argv in zip(R['TESTS'],r['commands'][len(prev['commands'])-1:-1],strict=True):
        assert argv==[str(KIT/'output/build/native-tests'),'--exact',test,'--test-threads=1']+(['--ignored'] if test=='transaction::disposable_batch_recovery' else [])
    return r

def prepare(stage,seal):
    assert __debug__ and os.geteuid()==0 and stage.is_absolute() and stage.parent.resolve(strict=True)==stage.parent
    assert not stage.exists() and not KIT.exists()
    head=C['git'](TREE,'rev-parse','HEAD').decode().strip();tip=C['tip']()
    C['git'](TREE,'merge-base','--is-ancestor',head,tip);assert not C['git'](TREE,'status','--porcelain')
    m,out=R['render']();r=recipe(out,m);paths=dict(m['source_hashes'])
    for n in FILES:
        p=HERE/n;paths[str(p.relative_to(TREE))]=C['sha'](p)
    raw_source=HERE.parents[1]/'epoch230-failed-scratch/src/retire.rs'
    paths[str(raw_source.relative_to(TREE))]=C['sha'](raw_source)
    for n,h in paths.items():assert hashlib.sha256(C['git'](TREE,'show',tip+':'+n)).hexdigest()==h,n
    for row in (r['compiler'],*r['dependencies'].values()):assert C['ref'](row['path'])==row
    stage.mkdir(mode=0o700)
    for n,s in out.items():
        with (stage/n).open('x') as f:os.fchmod(f.fileno(),0o400);f.write(s);f.flush();os.fsync(f.fileno())
    members=[stage/n for n in out]
    manifest=C['write'](stage/'manifest.json',dict(m, schema='foundation-264-original-shard-disposition-build-v1',source_revision=head,published_tip=tip,
        original_compiler_acceptance=m['original_compiler_acceptance'],checked_build=R['D']['BUILD'],checked_acceptance=R['D']['CHECK'],
        source_hashes=paths,member_hashes={p.name:C['sha'](p) for p in members},compiler_donor=m['compiler_donor'],recipe=r,
        disposition_authorized=False,publication_authorized=False))
    members.append(stage/'manifest.json')
    plan=C['write'](stage/'plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),
        members=[dict(name=p.name,source=str(p),sha256=C['sha'](p),mode=0o444) for p in members]))
    if seal:
        deploy=runpy.run_path(str(HERE.parents[1]/'epoch230-failed-scratch/qualification/prepare.py'))
        assert C['sha'](deploy['SEALER'])==deploy['SEALER_SHA']=='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
        subprocess.run([deploy['SEALER'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',deploy['SEALER_SHA']],check=True)
        (KIT/'control').mkdir(mode=0o700);(KIT/'output').mkdir(mode=0o700)
    print(json.dumps(dict(manifest=manifest,plan=plan,kit=str(KIT),sealed=seal)))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--stage',required=True,type=Path);ap.add_argument('--seal',action='store_true')
    a=ap.parse_args();prepare(a.stage,a.seal)
