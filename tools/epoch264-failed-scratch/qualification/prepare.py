"""Materialize immutable build inputs after source integration. This step starts no unit."""
import argparse,json,os,runpy,subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'common.py'))
TREE=HERE.parents[2]
SEALER=C['V']/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--stage',type=Path,required=True)
    a.add_argument('--seal',action='store_true')
    args=a.parse_args()
    assert os.geteuid()==0 and __debug__
    git,sha,ref,bound=C['git'],C['sha'],C['ref'],C['bound']
    tip=C['tip']();head=git(TREE,'rev-parse','HEAD').decode().strip()
    git(TREE,'merge-base','--is-ancestor','f1bf31d69f89dbeebc4a622b864753834eee02cc',head)
    git(TREE,'merge-base','--is-ancestor',head,tip)
    assert not git(TREE,'status','--porcelain')
    sources=[HERE.parent/'src'/n for n in C['SOURCES']]
    members=[*sources,*(HERE/n for n in C['CONTROLS'])]
    package=[*members,HERE/'prepare.py',HERE/'test_metadata.py',HERE/'README.md',
             HERE.parent/'Cargo.lock',HERE.parent/'Cargo.toml',HERE.parent/'README.md',HERE.parent/'topology.json']
    paths={str(p.relative_to(TREE)):sha(p) for p in package}
    for rel,digest in paths.items():
        assert C['hashlib'].sha256(git(TREE,'show',tip+':'+rel)).hexdigest()==digest
    base=bound(dict(path=str(C['DONOR']/'native-roster-release.json'),sha256=C['BASE_RELEASE']))
    build=bound(base['build'])
    inputs=dict(path=str(C['DONOR']/'sources.json'),sha256=C['BASE_INPUTS'])
    assert build['inputs']==inputs and base['roster']==build['artifact'] and build['source_revision']==C['BASE_REV']
    donor=bound(inputs)
    recipe=C['compiler_vectors'](donor)
    for row in (recipe['compiler'],*recipe['dependencies'].values()):
        assert ref(row['path'])==row
    kit=C['KIT'];stage=args.stage
    assert stage.is_absolute() and not kit.exists() and stage.parent.resolve(strict=True)==stage.parent
    stage.mkdir(mode=0o700)
    manifest=C['write'](stage/'manifest.json',dict(schema='foundation-264-failed-scratch-source-qualification-v1',source_revision=head,
        published_tip=tip,source_hashes=paths,member_hashes={p.name:sha(p) for p in members},compiler_donor=inputs,
        baseline_release=dict(path=str(C['DONOR']/'native-roster-release.json'),sha256=C['BASE_RELEASE']),recipe=recipe,
        compilation_started=False,original_disposition_authorized=False))
    plan=C['write'](stage/'plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(kit),
        members=[dict(name=p.name,source=str(p),sha256=sha(p),mode=0o444) for p in [*members,stage/'manifest.json']]))
    if args.seal:
        assert sha(SEALER)==SEALER_SHA
        subprocess.run([SEALER,plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',SEALER_SHA],check=True)
        (kit/'output').mkdir(mode=0o700);(kit/'control').mkdir(mode=0o700)
    print(json.dumps(dict(manifest=manifest,plan=plan,kit=str(kit),sealed=args.seal,source_revision=head)))

if __name__=='__main__':main()
