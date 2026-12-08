"""Bind the linked compiler to the qualified 229 geometry and current route pins."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path('/var/lib/jetstreamer')
KIT=Path(__file__).resolve().parent
TREE=KIT/'tree'
BASE=ROOT/'horizon227-98233224-retained-linked-controls-v4/recipe.json'
SCOPE=ROOT/'horizon229-98977566-trace-compiler-v1/disk-trace-runtime-preparation-v2.json'
SOURCE_FILES=('tools/singleton211-launch/src/native262/foundation_roster.rs',
              'tools/singleton211-launch/src/native262/foundation_roster/demotion229.rs',
              'jetstreamer-r2/src/fleet/demotion229.rs')
NODE_INCLUDE_FILES={'jetstreamer-node/src/archive_checksum.rs', 'jetstreamer-node/src/segment_manifest.rs',
                    'jetstreamer-node/src/segment_progress.rs'}


def sha(path):
    with Path(path).open('rb') as item:
        return hashlib.file_digest(item,'sha256').hexdigest()


def git(*args):
    return subprocess.check_output(['/usr/bin/git','-c',f'safe.directory={TREE}','-C',str(TREE),*args],text=True).strip()


def current_compiler_recipe(previous):
    current_roster=Path(previous['roster']['path'])
    if BASE.parent in current_roster.parents:
        return BASE
    profile=current_roster.parent.parent/'recipe.json'
    assert profile.resolve()==profile and profile.stat().st_uid==0 and not profile.stat().st_mode&0o222
    return profile


def main():
    assert __debug__ and len(sys.argv)==3
    p=Path(sys.argv[1]);assert sha(p)==sys.argv[2]
    accepted=json.loads(p.read_bytes());assert accepted['publication_authorized'] is False
    assert sha(accepted['roster']['path'])==accepted['roster']['sha256']
    template=json.loads(BASE.read_bytes())
    live_recipe=current_compiler_recipe(accepted)
    current=json.loads(live_recipe.read_bytes())
    scope=json.loads(SCOPE.read_bytes());assert scope['resources']['terminal_cpu']==9
    branch=git('rev-parse','HEAD');assert not git('--no-optional-locks','status','--porcelain')
    old_tree=template['tree'];new_tree=str(TREE)
    recipe=dict(template)
    recipe['commands']=[[arg.replace(old_tree,new_tree) for arg in row] for row in template['commands']]
    env={key:value.replace(old_tree,new_tree) for key,value in template['env'].items()}
    env.update({key:value for key,value in current['env'].items() if key.startswith('JETSTREAMER_EPOCH')})
    prefix='JETSTREAMER_EPOCH229_TRACE98977566_'
    env.update({prefix+'SCOPE_SHA256':sha(SCOPE),prefix+'NODE_SHA256':scope['node']['sha256'],
                prefix+'WORKER_SHA256':scope['worker']['sha256'],'JETSTREAMER_BUILD_REVISION':branch})
    root264=ROOT/'horizon264-114079612-retained-split-v2'
    if (root264/'profile.json').is_file() and (root264/'preflight.json').is_file():
        profile=root264/'profile.json';preflight=root264/'preflight.json'
        pre=json.loads(preflight.read_bytes());body=json.loads(profile.read_bytes())
        assert pre['profile']==dict(path=str(profile),sha256=sha(profile))
        assert body['native_cli_qualified'] and not body['replay_admitted']
        env.update(JETSTREAMER_EPOCH264_114079612_OOM_RETRY_PROFILE_SHA256=sha(profile),
                   JETSTREAMER_EPOCH264_114079612_OOM_RETRY_PREFLIGHT_SHA256=sha(preflight))
    recipe.update(schema='foundation-epoch229-98977566-trace-linked-controls-recipe-v1',revision=branch,
                  tree=new_tree,qualified_profile=dict(path=str(SCOPE),sha256=sha(SCOPE)),profile_env=prefix+'SCOPE_SHA256',
                  env=env,template_recipe_sha256=sha(BASE),live_recipe_sha256=sha(live_recipe))
    source_paths=template['source'].keys()|current['source'].keys()|NODE_INCLUDE_FILES
    recipe['source']={path:sha(TREE/path) for path in sorted(source_paths)}
    recipe['required_sources']=sorted(set(template['required_sources'])|set(current['required_sources'])|set(SOURCE_FILES))
    assert set(recipe['required_sources'])<=recipe['source'].keys()
    print(json.dumps(recipe,indent=2,sort_keys=True))


if __name__=='__main__':
    main()
